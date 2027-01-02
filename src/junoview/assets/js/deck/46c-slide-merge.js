/* 46c-slide-merge.js holds merging one slide that differs between two
   branches: what is different, and making one slide from the two.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. The screen over this is 46d-merge-screen.js. */
  /* ---- One slide, from two branches ----
     A slide is read three ways: as the two branches have it, and as it
     was when they parted. That shows which branch changed what, down to
     one property of one object, and what both changed.

     The merge is done on the branch on screen. What is taken goes into
     the live presentation as one Ctrl+Z step; the other branch is a
     stored version and is only ever read.

     What they started from (mgBaseId) is the newest version both come
     from, and a slide once merged comes from the version it was merged
     from as well: a version made by a merge says so (`mg` on its entry:
     [{v, s}], the version and the slide's sid). So a choice made once is
     not asked again, only what was done since is different, and History
     draws the merge as a line from one branch to the other.

     Objects are paired by oid (mgPairs), as everything here that follows
     an object is; one with no oid on one side (a version from before oids
     existed) is paired by kind, content and position. */
  /* ---- which version is which ------------------------------------------- */
  function mgHas(o,k){return Object.prototype.hasOwnProperty.call(o,k);}
  /* every version `id` comes from for the slide `sid`, itself among them */
  function mgReach(ix,id,sid){
    var by={},out={},todo=[id];
    ix.forEach(function(e){by[e.id]=e;});
    while(todo.length){
      var x=todo.pop(),e=x&&by[x];
      if(!e||out[x]) continue;
      out[x]=e;
      if(e.p) todo.push(e.p);
      (Array.isArray(e.mg)?e.mg:[]).forEach(function(m){
        if(m&&m.s===sid) todo.push(m.v);});
    }
    return out;
  }
  /* the newest version both come from; '' when they share none */
  function mgBaseId(ix,a,b,sid){
    var A=mgReach(ix,a,sid),B=mgReach(ix,b,sid),best=null;
    Object.keys(A).forEach(function(id){
      if(B[id]&&(!best||(A[id].at||0)>(best.at||0))) best=A[id];});
    return best?best.id:'';
  }
  /* the branches of a history, newest version first: [{br, tip, list}], the
     branch the presentation is on first */
  function mgBranches(ix,on){
    var by={},out=[];
    ix.forEach(function(e){
      var br=e.br||'';
      if(!by[br]){by[br]={br:br,list:[]};out.push(by[br]);}
      by[br].list.push(e);
    });
    out.forEach(function(b){
      b.list.sort(function(x,y){return (y.at||0)-(x.at||0);});
      b.tip=b.list[0];
    });
    return out.sort(function(x,y){
      if((x.br===on)!==(y.br===on)) return x.br===on?-1:1;
      return (y.tip.at||0)-(x.tip.at||0);});
  }
  function mgBranchName(br){return br||'main';}

  /* ---- the same, or not --------------------------------------------------- */
  /* a number a rounding away is the same number; null is absent */
  function mgSame(a,b){
    if(a===b||(a==null&&b==null)) return true;
    if(typeof a==='number'&&typeof b==='number') return Math.abs(a-b)<0.02;
    if(!a||!b||typeof a!=='object'||typeof b!=='object') return false;
    if(Array.isArray(a)!==Array.isArray(b)) return false;
    if(Array.isArray(a))
      return a.length===b.length&&a.every(function(x,i){return mgSame(x,b[i]);});
    var ks={};
    Object.keys(a).concat(Object.keys(b)).forEach(function(k){ks[k]=1;});
    return Object.keys(ks).every(function(k){return mgSame(a[k],b[k]);});
  }
  /* what is the slide's place in its own file, never what it says */
  var MG_SLIDE_OWN={sid:1,sec:1,alt:1,lk:1,ci:1,cs:1,cp:1,annots:1,panes:1,
    bibAuto:1};
  function mgSlideSame(a,b){
    if(!a||!b) return !a===!b;
    var ks={};
    Object.keys(a).concat(Object.keys(b)).forEach(function(k){
      if(!MG_SLIDE_OWN[k]) ks[k]=1;});
    if(!Object.keys(ks).every(function(k){return mgSame(a[k],b[k]);}))
      return false;
    var A=a.annots||[],B=b.annots||[];
    return A.length===B.length&&A.every(function(x,i){
      return mgObjSame(x,B[i]);});
  }
  function mgObjSame(x,y){
    if(!x||!y) return !x===!y;
    return mgKeysSame(mgBare(x),mgBare(y));
  }
  /* An object as two versions of it are compared: a mark, and a focus on
     words, without what was worked out from what it is on (histBare, 10),
     which the size of a window can change. The words it is on are kept. */
  function mgBare(a){
    var o=histBare(a);
    if(o===a) return a;
    if(o.mk&&a.mk.w) o.mk.w=a.mk.w;
    [].concat(o.focus||[]).forEach(function(f,j){
      var w=([].concat(a.focus)[j]||{}).w;
      if(f&&w) f.w=w;});
    return o;
  }
  function mgKeysSame(x,y){
    var ks={};
    Object.keys(x).concat(Object.keys(y)).forEach(function(k){
      if(k!=='oid'&&k!=='lid') ks[k]=1;});
    return Object.keys(ks).every(function(k){return mgSame(x[k],y[k]);});
  }

  /* ---- the objects of three slides, paired ------------------------------- */
  function mgLike(x,y,xi,yi){
    if(!x||!y||x.k!==y.k) return 0;
    if(mgObjSame(x,y)) return 100;
    var n=0;
    var w=function(a){return String(a.src||a.ref||a.text||a.html||a.url
      ||(a.rows?JSON.stringify(a.rows):'')||'');};
    if(w(x)&&w(x)===w(y)) n+=5;
    if(Math.abs((x.x!=null?x.x:x.x1||0)-(y.x!=null?y.x:y.x1||0))<1
       &&Math.abs((x.y!=null?x.y:x.y1||0)-(y.y!=null?y.y:y.y1||0))<1) n+=3;
    if(xi===yi) n+=1;
    return n;
  }
  /* Y's index -> X's, by oid, then -- only where one of the two has none --
     by likeness, the likest pair first */
  function mgPairTwo(X,Y){
    var out={},usedX={},byX={};
    X.forEach(function(x,i){if(x&&x.oid&&!mgHas(byX,x.oid)) byX[x.oid]=i;});
    Y.forEach(function(y,j){
      if(!y||!y.oid||!mgHas(byX,y.oid)||usedX[byX[y.oid]]) return;
      out[j]=byX[y.oid];usedX[byX[y.oid]]=1;
    });
    var cand=[];
    Y.forEach(function(y,j){
      if(!y||mgHas(out,j)) return;
      X.forEach(function(x,i){
        if(!x||usedX[i]||(x.oid&&y.oid)) return;
        var n=mgLike(x,y,i,j);
        if(n>0) cand.push([n,i,j]);
      });
    });
    cand.sort(function(p,q){return q[0]-p[0];});
    cand.forEach(function(c){
      if(usedX[c[1]]||mgHas(out,c[2])) return;
      out[c[2]]=c[1];usedX[c[1]]=1;
    });
    return out;
  }
  /* [{b, m, t, bi, mi, ti}]: indices, -1 where that side has none. In this
     branch's order, what only the other has after the object it follows
     there. `B` null: they share no version. */
  function mgPairs(B,M,T){
    var rows=[],mRow={},tRow={};
    function row(bi,mi,ti){
      var r={bi:bi,mi:mi,ti:ti,b:bi<0?null:B[bi],m:mi<0?null:M[mi],
        t:ti<0?null:T[ti]};
      rows.push(r);
      if(mi>=0) mRow[mi]=r;
      if(ti>=0) tRow[ti]=r;
      return r;
    }
    var taken={};
    if(B){
      var mb=mgPairTwo(B,M),tb=mgPairTwo(B,T),bm={},bt={};
      Object.keys(mb).forEach(function(j){bm[mb[j]]=+j;});
      Object.keys(tb).forEach(function(j){bt[tb[j]]=+j;});
      B.forEach(function(x,i){
        if(!x||(!mgHas(bm,i)&&!mgHas(bt,i))) return;
        row(i,mgHas(bm,i)?bm[i]:-1,mgHas(bt,i)?bt[i]:-1);
      });
    }
    /* what neither started with: the same object when it has one name in
       both (put here by a merge) */
    var restM=[],restT=[];
    M.forEach(function(x,i){if(x&&!mRow[i]) restM.push(i);});
    T.forEach(function(x,i){if(x&&!tRow[i]) restT.push(i);});
    var mt=mgPairTwo(restM.map(function(i){return M[i];}),
      restT.map(function(i){return T[i];}));
    restT.forEach(function(ti,j){
      if(!mgHas(mt,j)) return;
      /* with a version in common, only a name makes two new objects one */
      if(B&&(M[restM[mt[j]]].oid!==T[ti].oid)) return;
      taken[restM[mt[j]]]=1;
      row(-1,restM[mt[j]],ti);
    });
    restM.forEach(function(mi){if(!taken[mi]) row(-1,mi,-1);});
    restT.forEach(function(ti){if(!tRow[ti]) row(-1,-1,ti);});
    /* the order they are read in */
    var out=[],put={};
    M.forEach(function(x,i){if(mRow[i]){out.push(mRow[i]);put[i]=1;}});
    T.forEach(function(x,i){
      var r=tRow[i];
      if(!r||r.mi>=0) return;
      var at=-1;
      for(var k=i-1;k>=0&&at<0;k--) if(tRow[k]) at=out.indexOf(tRow[k]);
      out.splice(at+1,0,r);
    });
    return out;
  }
  /* the name a pair goes by, on both sides and from one look to the next */
  function mgKey(r){
    var o=r.m||r.t||r.b;
    return (o&&o.oid)?o.oid:(r.mi>=0?'m'+r.mi:'t'+r.ti);
  }

  /* ---- what a property is ------------------------------------------------
     [group, unit]: the group is what a person chooses (the words, the place
     and size, the look, the animation, the links, the settings), the unit
     what two branches can both have changed without it being one change --
     its colour and its size of type are two. */
  var MG_PLACE={x:'place',y:'place',anch:'place',x1:'place',y1:'place',
    x2:'place',y2:'place',mid:'place',c1:'place',c2:'place',curve:'place',
    bend:'place',w:'size',h:'size',fh:'size',rot:'turn',flipH:'turn',
    flipV:'turn'};
  var MG_ANIM={anim:'in',out:'out',outfx:'out',after:'in',motion:'motion',
    mo:'motion',focus:'focus',paths:'path',tie:'in',pgAt:'page'};
  var MG_LINK={lnk:'lnk',link:'click',cmp:'clone',ci:'clone',cinst:'clone',
    cap:'cap',capOf:'cap',note:'note'};
  var MG_SET={name:'name',alt:'alt',dec:'dec',lock:'lock',lkLock:'lock',
    hide:'hide',priv:'priv',hoh:'hoh',lbl:'lbl',lockar:'lockar',grp:'grp',
    fold:'fold',wrap:'wrap',wside:'wrap',role:'slot',want:'slot',sync:'sync',
    fbtn:'book',fside:'book',fb:'book',fbf:'book',fbm:'book',
    cit:'made',cr:'made',cs:'made',ct:'made',cg:'made'};
  var MG_WORDS={text:1,html:1,pg:1,md:1,maths:1,bib:1,bibCont:1,bibN:1,ph:1};
  var MG_LOOKS={shape:'shape',adj:'shape',rings:'shape',pts:'shape',
    ncol:'cols',cgap:'cols',ins:'inset',nowrap:'nowrap',lcol:'textSpace',
    lsz:'textSpace',lstart:'textSpace',mar:'textSpace',tmar:'textSpace',
    mind:'textSpace',tab:'textSpace',eqn:'eqn',flow:'flow',
    va:'align',fit:'fit',tstyle:'table',
    band:'table',first:'table',grid:'table',ts:'table',thead:'table',
    lines:'table',line:'table',crop:'crop',
    rad:'corners',glow:'glow',soft:'softEdge',refl:'mirror',
    win:'crop',style:'style',bds:'border',cth:'colours',
    brush:'pen',filters:'picture'};
  var MG_OWN={k:1,oid:1,lid:1};
  function mgGroupOf(p,k,a){
    if(MG_OWN[p]) return null;
    /* the item of a collection it shows, under the name of a clone's number
       (`a`: the object it is on) */
    if(p==='ci'&&a&&typeof a.ci==='string') return ['set','made'];
    /* what a code box's code printed, under the name others have their exit */
    if(k==='code'&&p==='out') return ['words','result'];
    if(k==='code'&&/^fold/.test(p)) return ['look','folded'];
    if(k==='chart'&&(p==='ct'||p==='stack')) return ['look','type'];
    if(MG_PLACE[p]) return ['place',MG_PLACE[p]];
    if(MG_ANIM[p]) return ['anim',MG_ANIM[p]];
    /* (a chart's go with its numbers, which they are made from) */
    if(k!=='chart'&&(p==='states'||p==='gen')) return ['anim','step'];
    if(MG_LINK[p]) return ['links',MG_LINK[p]];
    if(MG_SET[p]) return ['set',MG_SET[p]];
    if(MG_LOOKS[p]) return ['look',MG_LOOKS[p]];
    if(k==='text'&&(MG_WORDS[p]||p==='list')) return ['words','words'];
    var g=cmpFineGroupOf(p,k);
    if(g) return ['look',g];
    if(k==='text'||k==='rect'||k==='arrow') return ['look','other'];
    return ['words','words'];
  }
  /* what the first group is called, by what the object is */
  var MG_WHAT={text:'Words',table:'Cells',chart:'Numbers',image:'Picture',
    video:'Clip',cell:'Figure',flip:'Figures',code:'Code',html:'HTML',
    web:'Web page',draw:'Drawing',rect:'Shape',arrow:'Line'};
  function mgGroupName(g,a){
    return g==='words'?mkOf(a)?'Mark':(MG_WHAT[a.k]||'Contents')
      :g==='place'?'Place and size'
      :g==='look'?'Look':g==='anim'?'Animation':g==='links'?'Links'
      :'Settings';
  }
  var MG_ORDER=['words','place','look','anim','links','set'];
  /* A tie names an object by its index, and a build its click by a number
     that moves when another build is put before it: compared, a tie is the
     object itself, and a build the place it has among the clicks all the
     sides have. A mark is as mgBare has it. `n`: one side of mgNames. */
  function mgTied(a,n,i){
    var o={},R=(n.rank&&n.rank[i])||{};
    a=mgBare(a);
    Object.keys(a).forEach(function(k){o[k]=a[k];});
    ['c1','c2'].forEach(function(k){
      var c=a[k];
      if(c&&typeof c.i==='number')
        o[k]={o:mgHas(n.pair,c.i)?n.pair[c.i]:'#'+c.i,end:c.end};
    });
    function at(k){return mgHas(R,k)?R[k]:'new';}
    if(a.anim&&typeof a.anim==='object'){
      o.anim=deep(a.anim);
      delete o.anim.parts;
      o.anim.order=at('in');
      Object.keys(R).forEach(function(k){
        if(k.charAt(0)==='p'&&k.charAt(1)===':') o.anim[k]=R[k];});
    }
    if(a.outfx&&a.outfx.at!=null){
      o.outfx=deep(a.outfx);o.outfx.at=at('out');
    } else if(typeof a.out==='number') o.out=at('out');
    if(a.focus&&typeof a.focus==='object'){
      o.focus=deep(a.focus);
      [].concat(o.focus).forEach(function(f,j){
        if(f&&typeof f==='object') f.at=at('focus:'+j);});}
    if(Array.isArray(a.paths)) o.paths=a.paths.map(function(p,j){
      var q=deep(p);q.at=at('path:'+j);return q;});
    if(Array.isArray(a.pgAt)) o.pgAt=a.pgAt.map(function(_,j){
      return at('page:'+j);});
    if(stepOrders(a).some(function(v){return v!=null;})){
      o.states=deep(a.states);
      chsGroups(a).forEach(function(g,j){o.states[g[0]].at=at('step:'+j);});
    }
    return o;
  }
  /* the same, its ties and its clicks read as above. Code only run again is
     the same code. */
  function mgAlike(r,x,y,names){
    if(!r[x]||!r[y]) return !r[x]===!r[y];
    function read(w){
      var o=mgTied(r[w],names[w],r[w+'i']);
      if(o.k==='code') delete o.out;
      return o;
    }
    return mgKeysSame(read(x),read(y));
  }
  /* unit -> {g, keys, b, m, t}: of one pair, every unit any side has */
  function mgUnits(r,names){
    var k=r.m.k,out={};
    var v={b:r.b?mgTied(r.b,names.b,r.bi):null,m:mgTied(r.m,names.m,r.mi),
      t:mgTied(r.t,names.t,r.ti)};
    ['b','m','t'].forEach(function(w){
      Object.keys(v[w]||{}).forEach(function(p){
        var g=mgGroupOf(p,k,v[w]);
        if(!g) return;
        var u=out[g[0]+'.'+g[1]]||(out[g[0]+'.'+g[1]]={g:g[0],u:g[1],keys:[]});
        if(u.keys.indexOf(p)<0) u.keys.push(p);
      });
    });
    Object.keys(out).forEach(function(id){
      var u=out[id];
      function same(x,y){
        return u.keys.every(function(p){return mgSame(x[p],y[p]);});}
      if(same(v.m,v.t)) u.st='same';
      else if(!v.b) u.st='diff';
      else if(same(v.b,v.m)) u.st='theirs';
      else if(same(v.b,v.t)) u.st='mine';
      else u.st='both';
    });
    /* What the code printed goes with the code it is of. Run again on both
       sides, with the same code, the result here stays. */
    var code=out['words.words'],res=out['words.result'];
    if(res&&code&&code.st!=='same'){
      code.keys=code.keys.concat(res.keys);
      delete out['words.result'];
    } else if(res&&res.st==='both') res.st='mine';
    return out;
  }
