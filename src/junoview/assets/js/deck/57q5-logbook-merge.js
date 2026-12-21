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
     this one's (57q). Each section merges with the same section there; a
     section only the branch has comes in whole, with its pages. Objects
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
  /* Keys merged one by one: a key only the branch changed takes the
     branch's value (or goes, when the branch took it away), and one
     changed here keeps this one. Where both changed a map (an object of
     keys), its keys are merged the same way, one level in. `o` null:
     nothing in common, so what only one side has comes in. */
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
      else if(!flat&&map(av)&&map(bv)&&(ov===undefined||map(ov))
              &&!mgSame(bv,ov))
        v=lbMergeKeys(ov,av,bv,true);
      if(v!==undefined) out[k]=v;
    });
    return out;
  }

  /* the logbook's keys that merge key by key: each is in the undo
     snapshot (histState), so one Ctrl+Z puts them back with the words */
  var LB_MERGE_KEYS=['lbfn','lbver','lbpn','lbm','lbeo','lbhy','lblang',
    'lbln','eqno','lbhn','lbfont','lbok','lbwc','vals','sections','cite',
    'bib','styles','scale','types','tokens','tstyles','components',
    'masters','guides','head','foot','wmark','page'];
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
    var conflicts=0,changed=0;
    keys.forEach(function(k){
      var B=lbMergeParas(theirs,k);
      if(!B) return;                     /* not on the branch: kept */
      var A=ours[k],O=lbMergeParas(base,k);
      var r=lbMerge3(O?O.map(mgParaLine):null,A.map(mgParaLine),
        B.map(mgParaLine));
      var same=r.out.length===A.length&&r.out.every(function(e,i){
        return e.s==='a'&&e.i===i;});
      if(same) return;
      lbSecStore(k,r.out.map(function(e){
        var p=e.s==='a'?A[e.i]:B[e.i];
        p=paraNew(p,p.h);
        return e.c?lbMergeMark(p,e.c==='a'?'d':'i'):p;
      }));
      conflicts+=r.n;changed++;
    });
    /* a section only the branch has comes in whole, with its pages, after
       the last; one taken away here (it was there when they parted) stays
       away */
    var had=lbMergeSecs(base);
    lbMergeSecs(theirs).forEach(function(k){
      if(!k||keys.indexOf(k)>=0||had.indexOf(k)>=0) return;
      var pages=theirs.slides.filter(function(s){return s&&s.sec===k;});
      if(!pages.length) return;
      pages.forEach(function(s){pres.slides.push(deep(s));});
      lbFlowOf(k);
      pres.flows[k]=deep((theirs.flows||{})[k]||{k:'text',text:''});
      changed++;
    });
    changed+=lbMergeThingsIn(base,theirs,'annots','oid');
    changed+=lbMergeThingsIn(base,theirs,'comments','id');
    /* the rest, key by key */
    function pick(p){
      var o={};
      LB_MERGE_KEYS.forEach(function(k){if(p&&p[k]!=null) o[k]=p[k];});
      return o;
    }
    var got=lbMergeKeys(base?pick(base):null,pick(pres),pick(theirs));
    LB_MERGE_KEYS.forEach(function(k){
      var has=Object.prototype.hasOwnProperty.call(got,k);
      if(has&&!mgSame(got[k],pres[k])){pres[k]=deep(got[k]);changed++;}
      else if(!has&&pres[k]!=null){delete pres[k];changed++;}
    });
    if(changed) normSections();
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
          var r=lbMergeApply(j.base||null,j.theirs);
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
