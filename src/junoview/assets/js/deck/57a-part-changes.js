/* 57a-part-changes.js: what changed in a linked presentation, slide by
   slide: in the talk that shows it, in its own file or in both, and the two
   put together. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. What a linked presentation is: 57-parts.js. */
  /* ---- What a linked slide is compared by ----
     The link keeps a mark for each slide, as the talk and the slide's own
     file last agreed on it (`sig`: "/" and a mark, for each). A slide with
     another mark here was changed here, and one with another mark in its
     file was changed there.
     A mark is the slide's id, what is on the slide and each setting it has
     ("s1:hash~hide.hash"), so that a slide hidden in the talk still shows
     what its file has on it. It is taken of the slide as a file gives it
     back, whatever order its keys are in. */
  /* How a slide is shown and played. The talk can say so for itself: what
     is on the slide comes from its file all the same. (`lbl`: its label and
     those of the objects on it, which a reference gives them.) */
  var PART_OWN=('hide opt trans tdur adv advb advc goal notes narr comments '
    +'bg bgp border lbl').split(' ');
  /* What two copies may differ in without being different. Of an object:
     the names the editor gives, the lock a read-only copy has (partText),
     and the link names (lid) and links (lnk) of the talk, which draws them
     to a part's objects; counting those as edits would stop the part's
     updates. Of the slide: which section and master it is filed under here
     (a master is compared by what it looks like) and the talk's custom
     shows it is in. */
  var PART_KEYS_OFF={oid:1,lock:1,lkLock:1,lid:1,lnk:1,cap:1,lbl:1},
    PART_SLIDE_OFF={sid:1,sec:1,lk:1,mast:1,cuts:1};
  /* session only: the mark of a slide as it stands here, by what it says as
     it stands, so a slide is read back once */
  var partMarks={};
  function partHash(str){
    var h=0x811c9dc5,i;
    for(i=0;i<str.length;i++){
      h^=str.charCodeAt(i);
      h=Math.imul(h,0x01000193)>>>0;
    }
    return h.toString(36)+'.'+str.length.toString(36);
  }
  /* A picture's text is long and in a slide's mark each time that is made:
     its own hash is kept, by the text, for the session */
  var partLong=new Map();
  function partLongOf(x){
    var h=partLong.get(x);
    if(!h) partLong.set(x,h='#'+partHash(x));
    return h;
  }
  function partText(v){
    return JSON.stringify(v,function(k,x){
      if(PART_KEYS_OFF[k]===1) return undefined;
      if(typeof x==='string'&&x.length>4000) return partLongOf(x);
      /* the same set whether or not it wears a part's id */
      if((k==='cmp'||k==='cmp2')&&typeof x==='string')
        return x.replace(/^.*~/,'');
      if(typeof histBare==='function') x=histBare(x);
      if(!x||typeof x!=='object'||Array.isArray(x)) return x;
      var o={},own=x.lkLock?(x.lkLock==='pos'?'pos':0):x.lock;
      Object.keys(x).sort().forEach(function(n){o[n]=x[n];});
      if(own) o['lock.']=own;       /* the lock it has in its own file */
      return o;
    })||'';
  }
  function partLabels(s){
    return [s.lbl||''].concat((s.annots||[]).map(function(a){
      return (a&&a.lbl)||'';}));
  }
  function partMark(s,m){
    var on={},own={},l=partLabels(s);
    Object.keys(s).forEach(function(k){
      if(!PART_SLIDE_OFF[k]) (PART_OWN.indexOf(k)<0?on:own)[k]=s[k];});
    if(l.join('')) own.lbl=l; else delete own.lbl;
    return partHash(partText([on,m?partMastBody(m):null]))
      +Object.keys(own).sort()
      .map(function(k){return '~'+k+'.'+partHash(partText(own[k]));}).join('');
  }
  /* ...of a slide and its master as a file gives them back, where what the
     reader leaves out (an empty list, notes with nothing in them) is no
     change. (As they stand where the reader is not there: a test lifts this
     alone.) */
  function partMarkRead(s,m){
    var d={slides:[deep(s)]};
    if(m){d.masters={};d.masters[s.mast]=deep(m);}
    try{d=normPres(d);}catch(e){return partMark(s,m);}
    return partMark(d.slides[0]||s,m&&(d.masters||{})[s.mast]||m);
  }
  /* a mark for each of the slides, with the masters they wear; `live`: as
     they stand here, and not as read from a file */
  function partSigs(slides,masters,live){
    return (slides||[]).map(function(s){
      var m=(s.mast&&(masters||{})[s.mast])||null,k=partMark(s,m);
      if(!live) partMarks[k]=k;
      else if(!partMarks[k]) partMarks[k]=partMarkRead(s,m);
      return (/^[\w.-]{1,60}$/.test(s.sid||'')?s.sid:'')+':'+partMarks[k];
    });
  }
  function partSig(slides,masters,live){
    return partSigOf(partSigs(slides,masters,live));}
  function partSigOf(marks){return '/'+marks.join('/');}
  /* the marks in a link's record; null: it has none */
  function partSigRead(sig){
    return sig&&sig.charAt(0)==='/'
      ?(sig.length>1?sig.slice(1).split('/'):[]):null;}
  function partBare(mark){return mark.slice(mark.indexOf(':')+1);}
  function partIdsOf(mark){
    return mark.slice(0,mark.indexOf(':')).split(',').filter(Boolean);}
  /* The start of a mark for a slide that has these, here and there: the ids
     in them. A file that was made without ids is given some where it is
     opened, and other ones in the talk. */
  function partIdsBoth(){
    return [].concat.apply([],[].map.call(arguments,partIdsOf))
      .filter(function(x,i,l){return l.indexOf(x)===i;}).join()+':';}
  /* the same slides, whatever the two call them */
  function partSame(a,b){
    return !!a&&!!b&&a.length===b.length&&a.every(function(m,i){
      return partBare(m)===partBare(b[i]);});
  }
  /* ...and their marks, with the ids of both */
  function partBoth(a,b){
    return a.map(function(m,i){return partIdsBoth(m,b[i])+partBare(m);});}
  /* A link made by an older build has one hash for all its slides, with
     their keys in the order they came in. */
  function partSigOne(slides,masters){
    var m=masters||{},off=/^(oid|sid|lock|lkLock|sec|lk|mast|lid|lnk)$/;
    return partHash(JSON.stringify(slides.map(function(s){
      return [s,s.mast&&m[s.mast]?partMastBody(m[s.mast]):null];
    }),function(k,v){
      if(off.test(k)) return undefined;
      if((k==='cmp'||k==='cmp2')&&typeof v==='string')
        return v.replace(/^.*~/,'');
      return v;
    }));
  }
  /* ...which for the slides here is that of the copies they were made from:
     their keys, in the order of their fresh copies' */
  function partOrdered(mine,look){
    var t=partTwins(look.now,look.me);
    return mine.map(function(s,i){
      var o={};
      Object.keys(look.fresh[t[i]]||{}).concat(Object.keys(s))
        .forEach(function(k){if(k in s) o[k]=s[k];});
      return o;
    });
  }
  /* The marks the talk and the file last agreed on, or null where nothing
     says. With one hash for all (partSigOne), the side that still has it is
     as both were. */
  function partAgreed(id,look,mine){
    var sig=(partSent(id)||partLink(id)).sig;
    if(!sig||sig.charAt(0)==='/') return partSigRead(sig);
    if(partSigOne(partOrdered(mine,look),pres.masters)===sig) return look.me;
    return partSigOne(look.fresh,look.src.masters)===sig?look.now:null;
  }
  function partAgree(id,marks){
    var w=partSent(id),sig=partSigOf(marks);
    partLink(id).sig=sig;
    if(w) w.sig=sig;
  }
  /* ---- The two put together ---- */
  function partHalves(m,i){
    var l=partBare(m).split('~'),h={i:i,t:-1,ids:partIdsOf(m),on:l[0],own:{}};
    l.slice(1).forEach(function(x){
      var d=x.indexOf('.');h.own[x.slice(0,d)]=x.slice(d+1);});
    return h;
  }
  /* Which of `O`'s slides each of `L`'s is (`t`): the one of its id, else one
     with the same on it, those in order first. Where the two share no id
     (partIdsBoth), as many slides on each side between two that are known are
     those, one for one, and so are as many left over. Two lists that have ids
     and nothing the same on them are other slides altogether. */
  function partWhich(O,L){
    var by=Object.create(null),used={},ids=0,io=0,il=0,left,rest,same;
    function is(h,t){h.t=t;used[t]=1;}
    function on(h){return h.on;}
    function free(h){return !used[h.t];}
    function open(h){return h.t<0;}
    function named(l){return l.some(function(h){return h.ids.length>0;});}
    function pair(l,r){
      l=l.filter(free);r=r.filter(open);
      if(l.length===r.length) r.forEach(function(h,i){is(h,l[i].t);});
    }
    O.forEach(function(h){h.ids.forEach(function(x){
      if(by[x]==null) by[x]=h.t;});});
    L.forEach(function(h){h.ids.forEach(function(x){
      if(h.t<0&&by[x]!=null&&!used[by[x]]){is(h,by[x]);ids++;}});});
    left=O.filter(free);rest=L.filter(open);
    same=mgLcs(left.map(on),rest.map(on));
    same.forEach(function(p){is(rest[p[1]],left[p[0]].t);});
    rest.filter(open).forEach(function(h){
      var o=left.filter(function(x){return free(x)&&x.on===h.on;})[0];
      if(o) is(h,o.t);});
    if(ids||!same.length&&named(O)&&named(L)) return;
    same.concat([[left.length,rest.length]]).forEach(function(p){
      pair(left.slice(io,p[0]),rest.slice(il,p[1]));
      io=p[0]+1;il=p[1]+1;});
    pair(left,rest);
  }
  /* for each slide of the marks `me`, the place in `now` of its other copy,
     or -1 */
  function partTwins(now,me){
    var O=now.map(partHalves),L=me.map(partHalves);
    O.forEach(function(h){h.t=h.i;});
    partWhich(O,L);
    return L.map(function(h){return h.t;});
  }
  /* `l` with what only `m` has, each after the one before it there */
  function partWeave(l,m){
    l=l.slice();
    m.forEach(function(t,i){
      if(l.indexOf(t)>=0) return;
      for(var k=-1,j=i-1;j>=0&&k<0;j--) k=l.indexOf(m[j]);
      l.splice(k+1,0,t);
    });
    return l;
  }
  /* PURE. The slides `a` (here) and `b` (in their file), both from `o` (as
     last agreed): lists of marks. What one side changed is as that side has
     it, slide by slide: what is on a slide, each setting it has, whether it
     is there and in what order. What both changed is as it is here, and
     counted (`clash`). Returns the slides, [{a, b, from, own}]: which of the
     two what is on it is taken from, and the settings (`own`) taken from its
     file; the marks agreed on from now on (`was`); and how much came in from
     the file (`came`). Where that would leave no slide, all stay. */
  function partMix(o,a,b){
    /* the same on both sides is what they agree on */
    if(partSame(a,b)) o=partBoth(a,b);
    var O=o.map(partHalves),A=a.map(partHalves),B=b.map(partHalves),
      n=O.length,rows={},out={put:[],was:[],came:0,clash:0};
    O.forEach(function(h){h.t=h.i;});
    partWhich(O,A);partWhich(O,B);
    A.forEach(function(h){if(h.t<0) h.t=n++;});
    B.forEach(function(h){
      if(h.t>=0) return;
      /* one put in on both sides, or made the same on both, is one slide */
      var g=A.filter(function(x){return !has(B,x.t)&&(x.on===h.on
        ||x.t>=O.length&&x.ids[0]&&x.ids[0]===h.ids[0]);})[0];
      h.t=g?g.t:n++;
    });
    function has(L,t){return L.filter(function(h){return h.t===t;})[0]||null;}
    function val(h,k){return (h&&h.own[k])||'';}
    /* whether a slide gone from the other side is worth keeping: something
       was changed on it, or said of it */
    function said(h,x){
      return h.on!==x.on||['notes','narr','comments'].some(function(k){
        return val(h,k)&&val(h,k)!==val(x,k);});
    }
    function settle(t){
      var x=O[t]||null,y=has(A,t),z=has(B,t),own={},
        r={a:y?y.i:-1,b:z?z.i:-1,from:y?'a':'b',own:[],here:!!y,
          was:x?partIdsBoth(o[t],y?a[y.i]:'',z?b[z.i]:'')+partBare(o[t]):''};
      if(!y&&x){
        if(said(z,x)) out.clash++;
      } else if(!z&&x){
        if(said(y,x)) out.clash++;
        else {out.came++;r.here=false;r.was='';}
      } else if(!y){
        out.came++;r.here=true;r.was=b[z.i];
      } else if(z){
        var same=y.on===z.on;
        if(!same&&x&&x.on===y.on) r.from='b';
        else if(!same&&!(x&&x.on===z.on)) out.clash++;
        PART_OWN.forEach(function(k){
          var w=val(x,k),u=val(y,k),v=val(z,k);
          if(u===v) w=v;
          else if(x&&u===w){r.own.push(k);w=v;}
          else if(!x||v!==w) out.clash++;
          if(w) own[k]=w;
        });
        if(r.from==='b'||r.own.length) out.came++;
        r.was=!x&&!same?'':partIdsBoth(a[y.i],b[z.i])
          +(same||r.from==='b'?z.on:x.on)
          +Object.keys(own).sort().map(function(k){
            return '~'+k+'.'+own[k];}).join('');
      }
      return r;
    }
    function ts(L){return L.map(function(h){return h.t;});}
    /* the order in L of the slides that all three have */
    function order(L){
      return ts(L).filter(function(t){
        return O[t]&&has(A,t)&&has(B,t);}).join();}
    var ma=order(A)!==order(O),mb=order(B)!==order(O),
      both=ma&&mb&&order(A)!==order(B);
    if(both) out.clash++;
    if(mb&&!ma) out.came++;
    partWeave(ts(mb&&!ma?B:A),ts(mb&&!ma?A:B)).forEach(function(t){
      rows[t]=settle(t);
      if(rows[t].here) out.put.push(rows[t]);
    });
    partWeave(ts(both?O:B),ts(O)).forEach(function(t){
      if(rows[t]&&rows[t].was) out.was.push(rows[t].was);});
    return out.put.length?out:{put:A.map(function(h){
      return {a:h.i,b:-1,from:'a',own:[],here:true,was:''};}),
      was:o,came:0,clash:1};
  }
  /* ---- What a slide takes over from its other copy ---- */
  /* fn(o, a) for each object of `to` and its copy on `from`: the one of its
     id, else the one in its place that is no other object's */
  function partPairs(from,to,fn){
    var l=from.annots||[],ids={};
    (to.annots||[]).forEach(function(a){if(a&&a.oid) ids[a.oid]=1;});
    (to.annots||[]).forEach(function(a,j){
      var o=a&&(l.filter(function(x){return x&&x.oid&&x.oid===a.oid;})[0]
        ||(l[j]&&!ids[l[j].oid]&&l[j]));
      if(o&&o.k===a.k) fn(o,a);
    });
  }
  /* the names for and links to an object that its copy is without */
  function partLinked(o,a){
    if(o.lid) a.lid=o.lid;
    if(Array.isArray(o.lnk)&&o.lnk.length) a.lnk=deep(o.lnk);
    if(o.cap&&!a.cap) a.cap=o.cap;
  }
  /* the talk's custom shows a slide of the part's is in, and its links to
     what is on it, go over to its fresh copy */
  function partCarry(old,s){
    if(old.cuts) s.cuts=deep(old.cuts);
    partPairs(old,s,partLinked);
  }
  /* the setting `k` of the slide `s` is that of its copy `o` */
  function partSet(k,o,s){
    if(o[k]==null) delete s[k]; else s[k]=deep(o[k]);
    if(k==='lbl') partPairs(o,s,function(x,a){
      if(x.lbl) a.lbl=x.lbl; else delete a.lbl;});
  }
  /* the slides `mix` (partMix) says, of those here and their fresh copies */
  function partPut(mix,mine,fresh){
    return mix.put.map(function(r){
      var b=r.from==='b',s=b?fresh[r.b]:mine[r.a],o=b?mine[r.a]:fresh[r.b];
      if(!o) return s;
      if(b) partCarry(o,s);
      PART_OWN.forEach(function(k){
        if((r.own.indexOf(k)>=0)!==b) partSet(k,o,s);});
      return s;
    });
  }
