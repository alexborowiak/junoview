/* 57q5-logbook-merge.js: merging a logbook from a git branch.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Merge a branch ----
     Review › Merge a branch, in the Junoview app when the folder it started
     in is a git repository. The logbook as another branch has it comes
     into the one on screen. The server reads the project file on that
     branch and where the two branches parted (git merge-base and git
     cat-file, server/vcs.py); nothing is written to git and nothing is
     committed.

     The words merge a paragraph at a time, three ways (lbMerge3, over the
     slide merge's mgDiff3): a place only one side changed takes that
     side, a place both changed alike is kept once, and a place both
     changed differently is a conflict. A conflict shows both versions one
     after the other as tracked changes: this logbook's version deleted,
     the branch's put in, so Accept takes the branch's and Reject keeps
     this one's (57q). Each section merges with the same section there;
     where the two divide the logbook differently, its words merge as one
     list with the section breaks in it (lbMergeList). Objects
     on the pages merge by oid, comments by id, and the logbook's other
     keys (notes, versions, styles, sources) key by key. One Ctrl+Z takes
     the merge back. */

  /* Three lists of lines merged: the paragraphs where the branches
     parted (`o`, null when they share no version), here (`a`) and on the
     branch (`b`). {out:[{s, i, c}], n}: each entry is line i of this side
     (s 'a') or of the branch's (s 'b'); c is '' for a line the merge
     keeps, 'a' or 'b' for the two versions of a place both changed; n is
     how many such places. */
  function lbMerge3(o,a,b){
    var out=[],n=0;
    function put(s,r,c){for(var k=r[0];k<r[1];k++) out.push({s:s,i:k,c:c});}
    mgDiff3(o,a,b).forEach(function(ch){
      if(ch.st==='both'||ch.st==='diff'){n++;put('a',ch.a,'a');put('b',ch.b,'b');}
      else if(ch.st==='theirs') put('b',ch.b,'');
      else put('a',ch.a,'');
    });
    return {out:out,n:n};
  }
  /* a list of things with a name of their own (a script's or a style's
     `id`, a value's `n`) as a map of them by it, in their order; null for
     any other list, and for what is none */
  function lbMergeNamed(l){
    var m={};
    return Array.isArray(l)&&l.every(function(x){
      var k=x&&typeof x==='object'&&(x.id||x.n);
      if(typeof k!=='string') return false;
      m['k'+k]=x;return true;
    })?m:null;
  }
  /* Keys merged one by one: a key only the branch changed takes the
     branch's value (or goes, when the branch took it away), and one
     changed here keeps this one. Where both changed a map (an object of
     keys), its keys are merged the same way, one level in, and so are the
     things of a list by their names; a list of words is what either side
     added without what either took away. A brand kit is one thing. `o`
     null: nothing in common, so what only one side has comes in. */
  function lbMergeKeys(o,a,b,flat){
    o=o||{};
    var out={},ks=[],seen={};
    function has(x,k){return !!x&&Object.prototype.hasOwnProperty.call(x,k);}
    function map(v){return !!v&&typeof v==='object'&&!Array.isArray(v);}
    [a,b,o].forEach(function(x){
      Object.keys(x||{}).forEach(function(k){
        if(!seen[k]){seen[k]=1;ks.push(k);}});
    });
    ks.forEach(function(k){
      var ov=has(o,k)?o[k]:undefined,av=has(a,k)?a[k]:undefined,
        bv=has(b,k)?b[k]:undefined,v=av;
      if(mgSame(av,ov)) v=bv;
      else if(!flat&&!mgSame(bv,ov)&&k!=='kit'){
        var la=lbMergeNamed(av),lb=la&&lbMergeNamed(bv);
        if(map(av)&&map(bv)&&(ov===undefined||map(ov)))
          v=lbMergeKeys(ov,av,bv,true);
        else if(lb){
          la=lbMergeKeys(lbMergeNamed(ov),la,lb,true);
          v=Object.keys(la).map(function(x){return la[x];});
        }
        else if(mfStrings(av)&&mfStrings(bv))
          v=mfSet(mfStrings(ov)?ov:null,av,bv);
      }
      if(v!==undefined) out[k]=v;
    });
    return out;
  }

  /* the logbook's keys that merge key by key: each is in the undo
     snapshot (histState), so one Ctrl+Z puts them back with the words.
     (Not `bibg`, copies of sources, which every save writes afresh.)
     Every key a logbook keeps is here, merged with the words, or its own
     here: where it is filed, the folder its code reads. */
  var LB_MERGE_KEYS=['lbfn','lbver','lbpn','lbsp','lbm','lbeo','lbhy','lblang',
    'lbln','eqno','lbhn','lbfont','lbok','lbwc','lbtrack','vals','sections',
    'cite','bib','bibg','styles','scale','types','tokens','tstyles','kit',
    'components','masters','guides','head','foot','wmark','page','live',
    'scripts','cbIso','cbLive','cbShowRun','cbBtnOff','cbBtnOut','notes',
    'pad'];
  /* the sections of a logbook held as data, in order, by their key ('' is
     the part before any section; a logbook not yet laid out on pages is
     that part alone) */
  function lbMergeSecs(p){
    var out=[];
    ((p&&p.slides)||[]).forEach(function(s){
      var k=(s&&s.sec)||'';
      if(out.indexOf(k)<0) out.push(k);
    });
    if(p&&!out.length) out.push('');
    return out;
  }
  /* a section's paragraphs in a logbook held as data; null when it has
     no such section. Read through parasFrom, so the branch's words pass
     the sanitizer as any stored words do */
  function lbMergeParas(p,key){
    if(!p||lbMergeSecs(p).indexOf(key)<0) return null;
    var fl=key?(p.flows||{})[key]:p.flow;
    if(!fl||typeof fl!=='object') return [];
    return parasFrom(fl,fl.text||'',fl.html||'');
  }
  /* Where the branches divide the logbook differently, its words are merged
     as one list, each section's start an entry of its own: {sec: id}. The
     first section's start is left out unless another side has that section
     (`known`): a logbook's beginning is given an id only once the logbook is
     divided. `paras(id)` is a section's paragraphs. */
  function lbMergeList(keys,known,paras){
    var out=[];
    keys.forEach(function(k,i){
      if(i||(k&&known(k))) out.push({sec:k});
      out=out.concat(paras(k)||[]);
    });
    return out;
  }
  function lbMergeLine(e){return e.sec!=null?'\u0001'+e.sec:mgParaLine(e);}
  /* Three such lists merged as lbMerge3 merges lines: {out: [{p, c}], n}.
     Only words are a conflict. In a place a side changed, its sections'
     starts are put back among the merged words after as many of them as
     they followed there. */
  function lbMergeLists(O,A,B){
    var out=[],n=0;
    function same(x,y){
      return x.map(lbMergeLine).join('\u0002')===y.map(lbMergeLine).join('\u0002');}
    function put(l,c){return l.map(function(p){return {p:p,c:c};});}
    function part(L,r){
      var w=[],s=[];
      L.slice(r[0],r[1]).forEach(function(e){
        if(e.sec!=null) s.push([e,w.length]); else w.push(e);});
      return {w:w,s:s};
    }
    mgDiff3(O?O.map(lbMergeLine):null,A.map(lbMergeLine),B.map(lbMergeLine))
      .forEach(function(ch){
        if(ch.st!=='both'&&ch.st!=='diff'){
          out=out.concat(ch.st==='theirs'?put(B.slice(ch.b[0],ch.b[1]),'')
            :put(A.slice(ch.a[0],ch.a[1]),''));
          return;
        }
        var a=part(A,ch.a),b=part(B,ch.b),o=O&&part(O,ch.o),mine=o&&same(o.w,a.w),
          clash=!mine&&!same(a.w,b.w)&&!(o&&same(o.w,b.w)),starts=[];
        var w=clash?put(a.w,'a').concat(put(b.w,'b')):put(mine?b.w:a.w,'');
        if(clash) n++;
        [[a,0],[b,clash?a.w.length:0]].forEach(function(q){
          q[0].s.forEach(function(s){
            starts.push([s[0],!s[1]?0:s[1]===q[0].w.length?w.length
              :Math.min(q[1]+s[1],w.length)]);});});
        for(var i=0;i<=w.length;i++){
          starts.forEach(function(s){if(s[1]===i) out.push({p:s[0],c:''});});
          if(w[i]) out.push(w[i]);
        }
      });
    return {out:out,n:n};
  }
  /* ...and the merged list cut into sections again: [{id, ps}]. `first` is
     the id of the words before any start. A section starts once, and two
     starts with no words between them are one. */
  function lbMergeCut(list,first){
    var out=[],starts={},used={};
    list.forEach(function(e){if(e.sec!=null) starts[e.sec]=1;});
    list.forEach(function(e){
      var l=out[out.length-1];
      if(e.sec!=null){
        if(!used[e.sec]&&!(l&&!l.ps.length)){
          used[e.sec]=1;out.push({id:e.sec,ps:[]});}
        return;
      }
      if(!l) out.push(l={id:starts[first]?secId():first,ps:[]});
      l.ps.push(e);
    });
    return out;
  }
  /* The sections of a merge put in this logbook, in order, each with its
     words and its pages. A section only the branch has takes the pages it
     has there: this logbook's own where they are the same page, else a copy
     without what this logbook has already, or took away. The pages of a
     section that is gone follow the section before it. */
  function lbMergePut(base,theirs,secs){
    var mine={},by={},all=[],host=secs[0].id,LS=[['annots','oid'],['comments','id']];
    var have=LS.map(function(q){
      return [lbMergeThings(pres,q[0],q[1]),lbMergeThings(base,q[0],q[1])];});
    secs.forEach(function(r){by[r.id]=[];});
    lbSecList().forEach(function(r){
      if(by[r.id]) host=r.id;
      pres.slides.slice(r.at,r.at+r.n).forEach(function(s){
        by[host].push(s);
        if(s.sid) mine[s.sid]=host;
      });
    });
    secs.forEach(function(r){
      if(by[r.id].length) return;
      ((theirs&&theirs.slides)||[]).forEach(function(s){
        if(!s||(s.sec||'')!==r.id) return;
        var at=s.sid&&mine[s.sid],l=by[at];
        if(l){
          var i=l.map(function(x){return x.sid;}).indexOf(s.sid);
          by[r.id].push(l.splice(i,1)[0]);
          return;
        }
        s=deep(s);
        LS.forEach(function(q,n){
          if(Array.isArray(s[q[0]])) s[q[0]]=s[q[0]].filter(function(x){
            return x&&(x.flow||!(have[n][0][x[q[1]]]||have[n][1][x[q[1]]]));});
        });
        by[r.id].push(s);
      });
    });
    secs.forEach(function(r){
      if(!by[r.id].length) by[r.id].push(lbPageNew(r.id));
      by[r.id].forEach(function(s){
        if(r.id) s.sec=r.id; else delete s.sec;
        all.push(s);
      });
    });
    pres.slides=all;
    cur=Math.max(0,Math.min(cur,all.length-1));
    Object.keys(pres.flows||{}).forEach(function(k){
      if(!by[k]) delete pres.flows[k];});
    secs.forEach(function(r){lbSecStore(r.id,r.ps);});
  }
  /* one version of a place both changed, as a tracked change: this
     logbook's deleted ('d'), the branch's put in ('i'). A table's row or a
     picture's line is marked whole; words are marked as words, so Accept
     and Reject settle them as they settle any change */
  function lbMergeMark(p,kind){
    p.rc=lbTrkStamp(kind);
    if(p.tbl||p.obj||!paraPlain(p.h).replace(/\u200b/g,'')) return p;
    var tag=kind==='i'?'ins':'del',o=lbMark(tag).outerHTML;
    p.h=o.slice(0,o.length-tag.length-3)+p.h+'</'+tag+'>';
    return p;
  }
  /* what a list on the pages holds, by id ('annots' by oid, 'comments' by
     id), and where: {id: {a, sec, at}}, `at` the page within its section.
     The running text's own boxes are the layout's, not objects. */
  function lbMergeThings(p,list,idk){
    var out={},run={};
    ((p&&p.slides)||[]).forEach(function(s){
      var key=(s&&s.sec)||'';
      run[key]=run[key]==null?0:run[key]+1;
      var l=s&&s[list];
      (Array.isArray(l)?l:[]).forEach(function(x){
        if(x&&x[idk]&&!x.flow&&!out[x[idk]])
          out[x[idk]]={a:x,sec:key,at:run[key]};
      });
    });
    return out;
  }
  /* merge one such list into the logbook on screen; returns how many
     things changed */
  function lbMergeThingsIn(base,theirs,list,idk){
    var O=lbMergeThings(base,list,idk),A=lbMergeThings(pres,list,idk),
      B=lbMergeThings(theirs,list,idk),n=0;
    function vals(M){
      var o={};Object.keys(M).forEach(function(k){o[k]=M[k].a;});return o;}
    var got=lbMergeKeys(base?vals(O):null,vals(A),vals(B));
    (pres.slides||[]).forEach(function(s){
      var l=s[list];
      if(!Array.isArray(l)) return;
      for(var i=l.length-1;i>=0;i--){
        var x=l[i],id=x&&x[idk];
        if(!id||!A[id]||A[id].a!==x) continue;
        if(!Object.prototype.hasOwnProperty.call(got,id)){l.splice(i,1);n++;}
        else if(!mgSame(got[id],x)){l[i]=deep(got[id]);n++;}
      }
    });
    /* new on the branch: on the page it is on there, within its section */
    Object.keys(got).forEach(function(id){
      if(A[id]||!B[id]) return;
      var r=lbRunOf(B[id].sec),sl=pres.slides;
      /* (the beginning may go by another id there) */
      if(!r.n&&B[id].sec===lbMergeSecs(theirs)[0])
        r=lbRunOf(lbMergeSecs(pres)[0]);
      var k=r.n?r.at+Math.min(B[id].at,r.n-1):sl.length-1,s=sl[k];
      if(!s) return;
      if(!Array.isArray(s[list])) s[list]=[];
      s[list].push(deep(got[id]));
      n++;
    });
    return n;
  }
  /* Merge `theirs` (the logbook on the branch) into the one on screen,
     `base` being where they parted. Returns {changed, conflicts}. */
  function lbMergeApply(base,theirs){
    var keys=lbSecList().map(function(r){return r.id;});
    /* what is being typed is settled first, as a step of its own */
    var ours={};
    keys.forEach(function(k){ours[k]=lbSecParas(k);});
    var conflicts=0,changed=0,there=lbMergeSecs(theirs),had=lbMergeSecs(base);
    function put(p,c){
      if(p.sec!=null) return p;
      p=paraNew(p,p.h);
      return c?lbMergeMark(p,c==='a'?'d':'i'):p;
    }
    var apart=keys.join(' ')!==there.join(' ');
    if(apart){
      var A1=lbMergeList(keys,function(k){
          return there.indexOf(k)>=0||had.indexOf(k)>=0;},
          function(k){return ours[k];}),
        B1=lbMergeList(there,function(k){
          return keys.indexOf(k)>=0||had.indexOf(k)>=0;},
          function(k){return lbMergeParas(theirs,k);}),
        O1=base?lbMergeList(had,function(k){
          return keys.indexOf(k)>=0||there.indexOf(k)>=0;},
          function(k){return lbMergeParas(base,k);}):null,
        r1=lbMergeLists(O1,A1,B1);
      if(r1.out.length!==A1.length||r1.out.some(function(e,i){
        return e.c||e.p!==A1[i];})){
        lbMergePut(base,theirs,lbMergeCut(r1.out.map(function(e){
          return put(e.p,e.c);}),keys[0]));
        conflicts+=r1.n;changed++;
      }
    } else keys.forEach(function(k){
      var B=lbMergeParas(theirs,k);
      var A=ours[k],O=lbMergeParas(base,k);
      var r=lbMerge3(O?O.map(mgParaLine):null,A.map(mgParaLine),
        B.map(mgParaLine));
      var same=r.out.length===A.length&&r.out.every(function(e,i){
        return e.s==='a'&&e.i===i&&!e.c;});
      if(same) return;
      lbSecStore(k,r.out.map(function(e){
        return put(e.s==='a'?A[e.i]:B[e.i],e.c);}));
      conflicts+=r.n;changed++;
    });
    changed+=lbMergeThingsIn(base,theirs,'annots','oid');
    changed+=lbMergeThingsIn(base,theirs,'comments','id');
    /* the rest, key by key */
    /* (what goes by section, for the beginning under this side's id for it) */
    var now=lbMergeSecs(pres);
    function pick(p){
      var o={},f=p&&lbMergeSecs(p)[0];
      LB_MERGE_KEYS.forEach(function(k){if(p&&p[k]!=null) o[k]=p[k];});
      if(p&&now.indexOf(f)<0) ['lbpn','lbsp'].forEach(function(k){
        if(!o[k]||!o[k][f]||o[k][now[0]]) return;
        o[k]=deep(o[k]);o[k][now[0]]=o[k][f];delete o[k][f];
      });
      return o;
    }
    var got=lbMergeKeys(base?pick(base):null,pick(pres),pick(theirs));
    /* (a section that stays keeps its name) */
    now.forEach(function(k){
      var nm=(pres.sections||{})[k];
      if(!nm||(got.sections||{})[k]) return;
      got.sections=got.sections||{};got.sections[k]=nm;
    });
    LB_MERGE_KEYS.forEach(function(k){
      var has=Object.prototype.hasOwnProperty.call(got,k);
      if(has&&!mgSame(got[k],pres[k])){pres[k]=deep(got[k]);changed++;}
      else if(!has&&pres[k]!=null){delete pres[k];changed++;}
    });
    if(changed){
      now.forEach(function(k){lbObjGather(k,lbMergeParas(pres,k)||[]);});
      ['lbpn','lbsp'].forEach(function(k){
        Object.keys(pres[k]||{}).forEach(function(id){
          if(now.indexOf(id)<0) delete pres[k][id];});});
      normSections();
      lbEnsure();
      lbCache={};
      lbRelayoutAll();
    }
    return {changed:changed,conflicts:conflicts};
  }
  /* Review › Merge a branch: which branch, then the merge */
  function lbMergeOpen(){
    if(!isLogbook()) return;
    if(APP.mode!=='app'){
      toast('Merging a branch needs the Junoview app, which reads the '
        +'branch with git',6000);
      return;
    }
    var name=pres.name;
    APP.api('/api/gitbranches',{}).then(function(g){
      if(!g||!g.repo){
        toast('The folder Junoview started in is not a git repository, so '
          +'there is no branch to merge',7000);
        return;
      }
      var brs=g.branches||[];
      if(!brs.length){
        toast('This repository has no other branch to merge',5000);return;}
      askText({title:'Merge a branch into this logbook',
        what:'What changed on the branch comes in. Where both changed the '
          +'same words, both versions show: Accept takes the branch’s, '
          +'Reject keeps this one. Nothing is committed.',
        rows:[{k:'br',label:'Branch',type:'select',value:brs[0],
          options:brs.map(function(b){return [b,b];})}],
        ok:'Merge',okIc:'merge'},function(v){
        if(!v||!v.br) return;
        var br=String(v.br);
        APP.api('/api/gitmerge',{name:name,branch:br}).then(function(j){
          if(!pres||pres.name!==name||!isLogbook()) return;
          if(!j||!j.theirs){
            toast('Branch '+br+' has no logbook called “'+name
              +'” in junoview_project.json',7000);
            return;
          }
          return Promise.all([j.base?mgDeckOf(j.base):null,
            mgDeckOf(j.theirs)]);
        }).then(function(two){
          if(!two||!pres||pres.name!==name||!isLogbook()) return;
          var r=lbMergeApply(two[0],two[1]);
          /* the column was settled into the model: it is drawn again
             from it either way */
          if(!r.changed){
            refresh();
            toast('Nothing to merge: this logbook already has what '+br
              +' has',5000);
            return;
          }
          markDirty();refresh();
          lbReviewSync();
          toast(r.conflicts
            ?r.conflicts+' place'+(r.conflicts===1?'':'s')
              +' changed on both: pick one with Accept or Reject'
            :'Merged '+br+' into this logbook',8000);
        }).catch(function(e){
          toast('Merge failed: '+((e&&e.message)||e),6000);});
      });
    }).catch(function(e){
      toast('Merge failed: '+((e&&e.message)||e),6000);});
  }
  function lbMergeBoot(){
    var b=$('#lb-merge');
    if(!b) return;
    b.addEventListener('click',lbMergeOpen);
    /* the branch is read with git, by the local app: anywhere else the
       group is for no kind of file (57g kindHides) */
    if(APP.mode!=='app') [b,b.closest('.rbn-grp')].forEach(function(e){
      if(e) e.setAttribute('data-kinds','none');});
  }
