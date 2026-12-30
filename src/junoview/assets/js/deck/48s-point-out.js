/* 48s-point-out.js: pointing something out, in one pop-up.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Point out ----
     Something on the slide made the point of a click: a mark is drawn on it
     (48q), it is lit or moved in on (48r), or it moves where it stands
     (48g2). The pop-up here has all of them. Its first line says what is
     pointed out: all of an object, or some of its words, its cells or any
     part of it. The tiles say how, and each is tried on the slide as it is
     pointed at. Under them is what has been given already, with its
     settings.

     One of those is {k, refs: [{oid, j}]}. `k` is 'mk' for a mark, 'fc' for
     a focus and 'mv' for a move; a ref is the mark itself, or an object and
     which of its focuses or paths it is. Undo puts other objects in the
     place of a slide's, so what one is now is looked up every time (ptoSee).

     A part is {t, w}, {c} or {r}, as a mark has it.

     While it is open `pto` is {el, btn, sid, ids: the objects, part: which
     part of the one, had: the part the first line offers beside all of it,
     now: the one that is looked at, tiles}. */
  var pto=null;
  function ptoSame(a,b){return JSON.stringify(a)===JSON.stringify(b);}
  /* What is selected, to be pointed out: {s, idxs, mk}. Marks with nothing
     else selected (`mk`) stand for what they are on. */
  function ptoSel(){
    var s=pres&&pres.slides&&pres.slides[cur],all,mk,idxs;
    if(mode!=='edit'||!s||presKind(pres)) return null;
    all=selIdxs().filter(function(i){
      return typeof i==='number'&&s.annots[i]&&!s.annots[i].flow;});
    mk=all.filter(function(i){return mkHosts(s,s.annots[i]).length>0;});
    idxs=all.filter(function(i){return mk.indexOf(i)<0;});
    if(idxs.length) return {s:s,idxs:idxs,mk:[]};
    return mk.length?{s:s,idxs:mkHosts(s,s.annots[mk[0]]),mk:mk}:null;
  }
  /* Which of the characters `u` (mkUnits) are in a range, [from, to],
     without the spaces at its ends; null when there are none */
  function ptoRun(u,r){
    var a=-1,b=-1;
    u.forEach(function(q,i){
      var on=q.n.nodeType!==3?r.intersectsNode(q.n)
        :q.c==='\ufffc'?r.comparePoint(q.n,q.b)>=0&&r.comparePoint(q.n,q.a)<=0
        :r.comparePoint(q.n,q.a)>=0&&r.comparePoint(q.n,q.b)<=0;
      if(!on) return;
      if(a<0) a=i;
      b=i+1;
    });
    while(a>=0&&a<b&&/\s/.test(u[a].c)) a++;
    while(b>a&&/\s/.test(u[b-1].c)) b--;
    return b>a?[a,b]:null;
  }
  /* the words that are picked in the open text box, or the cells in the
     table, as a part */
  function ptoPicked(s,i){
    var a=s.annots[i],tx=activeTextEditable(),it=tx&&tx.closest('.an-item'),
      sel=window.getSelection(),u,at,p;
    if(a.k==='table'){
      p=tblPick(a);
      return p?{c:[p.r0,p.c0,p.r1,p.c1]}:null;
    }
    if(a.k!=='text'||a.maths||!it||it.getAttribute('data-idx')!==String(i)
      ||!sel||!sel.rangeCount||sel.isCollapsed) return null;
    u=mkUnits(tx);at=ptoRun(u,sel.getRangeAt(0));
    return at?{t:at,w:mkText(u).slice(at[0],Math.min(at[1],at[0]+60))}:null;
  }
  /* what a mark or a focus is on, as a part, or null for all of it */
  function ptoPartOf(m){
    return !m?null:m.t?{t:m.t.slice(),w:m.w||''}:m.c?{c:m.c.slice()}
      :m.r?{r:m.r.slice()}:null;
  }
  function ptoPutPart(m,p){
    ['t','w','k','c','r','p','b'].forEach(function(k){delete m[k];});
    Object.keys(p||{}).forEach(function(k){
      m[k]=Array.isArray(p[k])?p[k].slice():p[k];});
  }
  /* ---- in words ---- */
  function ptoPartSay(s,i,p){
    var a=s.annots[i],c=p.c,n,g,td;
    if(p.t) return '\u201c'+labelCut(p.w,24)+'\u201d';
    if(!c) return 'The part you picked';
    n=(c[2]-c[0]+1)*(c[3]-c[1]+1);
    g=tableMergeAt(a,c[0],c[1]);
    if(n>1&&!(g&&g.r===c[0]&&g.c===c[1]&&g.rs*g.cs===n))
      return 'The '+n+' cells';
    td=stage&&stage.querySelector('.annot-layer .an-item[data-idx="'+i
      +'"] [data-r="'+c[0]+'"][data-c="'+c[1]+'"]');
    return td&&/\S/.test(td.textContent)
      ?'The cell \u201c'+labelCut(td.textContent.trim(),18)+'\u201d'
      :'The empty cell';
  }
  function ptoAllSay(s,idxs){
    var a=s.annots[idxs[0]],n=idxs.length,w;
    if(n>1) return n===2?'Both objects':'All '+n+' objects';
    w=a.k==='text'?(a.maths?'equation':a.shape?'shape':'text box')
      :a.k==='image'?(a.film?'drawing':'picture')
      :{table:'table',chart:'chart',rect:'shape',draw:'drawing',
        code:'code box',arrow:'line',flip:'flip book',html:'HTML box'}[a.k];
    return w?'The whole '+w:'The whole object';
  }
  /* what a tile does, by what it is */
  function ptoDoes(k,id){
    return k==='mk'?mkDef(id)[3]
      :k==='fc'?FOCUS_FX.filter(function(p){return p[0]===id;})[0][2]
      :cdmEg(id)[6];}
  function ptoName(q){
    return q.k==='mk'?mkDef(q.id)[2]:q.k==='fc'?focusName({fx:q.id})
      :cdmEg(q.id)[1];}
  function ptoIcon(k,id){
    if(k==='mk') return ptoPic(id);
    if(k==='fc') return focusIcon(id);
    if(id==='pulse') return bic('pulse');
    if(id==='grow') return bic('zoom');
    if(id==='wobble') return bic('wobble');
    if(id==='shake') return bic('shake');
    if(id==='jump') return bic('jump');
    if(id==='spin') return bic('rotr');
    if(id==='flip') return bic('flipover');
    if(id==='blink') return bic('flicker');
    if(id==='heart') return bic('heart');
    if(id==='jelly') return bic('jelly');
    if(id==='tada') return bic('star');
    if(id==='pendulum') return bic('swing');
    if(id==='toss') return bic('toss');
    if(id==='dim') return bic('fade');
    return bic('moves');
  }
  /* a mark drawn small, on a bar that stands for a word */
  function ptoPic(f){
    var d=mkDraw(f,[{x:16,y:11.5,w:28,h:7}],{W:60,line:1,n:5}),
      col=tokVal(mkDef(f)[4]),hl=f==='hl';
    return '<svg class="pto-pic" viewBox="0 0 60 30" aria-hidden="true">'
      +'<rect x="16" y="11.5" width="28" height="7" rx="2.2"/>'
      +d.s.map(function(q){
        return '<path d="'+drawPathD(q.p.map(function(p){
          return [p[0]/100,p[1]/100];}))+'" stroke="'+col+'" stroke-width="'
          +(hl?Math.max(4,(d.t||9)*0.9):2.1)+'"'+(hl?' opacity=".6"':'')+'/>';
      }).join('')+'</svg>';
  }
  /* the click a stop is, as the badges on the slide count them; 0 for what
     is there from the start */
  function ptoClick(s,at){
    var st=slideBuildSteps(s).map[at],c=st==null?null:flipPlan(s).stop[st];
    return st==null?0:(c==null?st:c)+1;
  }
  /* ---- what there is already ---- */
  function ptoMoves(){
    return CDM_EG.filter(function(e){return e[2]==='On the spot';});}
  /* which of those a path is, '' for any other */
  function ptoMoveId(p){
    var e=p&&p.k==='code'&&!p.in&&(cdmEg(p.eg)||cdmIs(p.src,p.lang));
    return e&&e[2]==='On the spot'?e[0]:'';
  }
  /* Everything that points these objects out, in the order it comes, each as
     {k, refs, id, at, m: what says which part}. What was given to several
     together is one. */
  function ptoAll(s,idxs){
    var out=[],seen=[];
    function put(k,id,at,ref,m,i){
      var q=out.filter(function(x){
        return x.k===k&&x.id===id&&x.at===at&&x.on.indexOf(i)<0;})[0];
      if(!q) out.push(q={k:k,refs:[],id:id,at:at,m:m,on:[]});
      q.refs.push(ref);q.on.push(i);
    }
    idxs.forEach(function(i){
      var a=s.annots[i]; if(!a) return;
      mkOn(s,a).forEach(function(n){
        var x=s.annots[n];
        if(seen.indexOf(n)>=0) return;         /* one round several */
        seen.push(n);
        put('mk',x.mk.f,x.anim?x.anim.order||0:-1,{oid:x.oid},x.mk,i);
      });
      animFocuses(a).forEach(function(q){
        put('fc',q.f.fx,q.f.at,{oid:a.oid,j:q.j},q.f,i);});
      animPaths(a).forEach(function(q){
        var id=ptoMoveId(q.p);
        if(id) put('mv',id,q.p.at,{oid:a.oid,j:q.j},null,i);});
    });
    return out.sort(function(x,y){return x.at-y.at;});
  }
  /* One as it is now, or null: {k, id: '' for marks of different kinds, at:
     -1 for one that is there from the start, after, on: [{a, i, j, h: what
     holds its settings}]} */
  function ptoSee(s,q){
    var on=[];
    (s&&q?q.refs:[]).forEach(function(r){
      var a=annotByOid(s,r.oid),o={a:a,i:a?s.annots.indexOf(a):-1,j:r.j};
      if(!a) return;
      if(q.k==='mk'){
        if(!mkHosts(s,a).length) return;
        o.h=a.mk;o.id=a.mk.f;
        o.at=a.anim?a.anim.order||0:-1;o.after=a.anim&&a.anim.after;
      } else {
        o.h=q.k==='fc'?(animFocuses(a).filter(function(x){
          return x.j===r.j;})[0]||{}).f:(a.paths||[])[r.j];
        o.id=!o.h?'':q.k==='fc'?o.h.fx:ptoMoveId(o.h);
        if(!o.id) return;
        o.at=o.h.at;o.after=o.h.after;
      }
      on.push(o);
    });
    return on.length?{k:q.k,on:on,at:on[0].at,after:animAfterSec(on[0].after),
      id:on.every(function(o){return o.id===on[0].id;})?on[0].id:''}:null;
  }
  /* What the pop-up is about now: {s, idxs, part, q}. The one looked at says
     what it is on; a new one is on what the first line says. */
  function ptoView(){
    var u=pto,s=pres.slides[cur],q,idxs,part;
    if(!u||!s||s.sid!==u.sid) return null;
    q=ptoSee(s,u.now);
    if(q&&q.k==='mk'){
      idxs=[];
      q.on.forEach(function(o){mkHosts(s,o.a).forEach(function(i){
        if(idxs.indexOf(i)<0) idxs.push(i);});});
    } else idxs=u.ids.map(function(id){
      return s.annots.indexOf(annotByOid(s,id));})
      .filter(function(i){return i>=0;});
    if(!idxs.length) return null;
    part=!q?u.part:q.k==='mv'?null:ptoPartOf(q.on[0].h);
    return {s:s,idxs:idxs,part:idxs.length===1?part:null,q:q};
  }
  /* ---- giving it ---- */
  function ptoDone(){
    fxpDone();
    if(typeof renderSelPane==='function') renderSelPane();
  }
  /* marks as they would be drawn, on no slide yet. One that is changed into
     another keeps what it was given */
  function ptoMake(f,V){
    var was=V.q&&V.q.k==='mk'?V.q.on[0].a:null;
    return mkNew(f,Object.assign({s:V.s,idxs:V.idxs},V.part||{}))
      .map(function(a){
        if(!was) return a;
        var like=(was.mk.f==='hl')===(f==='hl');
        if(like&&was.color&&was.color!==mkDef(was.mk.f)[4]) a.color=was.color;
        if(like&&f!=='hl'&&was.sw) a.sw=was.sw;
        if(was.mk.d&&mkSides(f)) a.mk.d=was.mk.d;
        if(was.mk.stay) a.mk.stay=was.mk.stay; else delete a.mk.stay;
        return a;
      });
  }
  /* one taken off what has it */
  function ptoOff(s,q){
    if(q.k==='mk'){mkDrop(s,q.on.map(function(o){return o.a;}));return;}
    q.on.forEach(function(o){
      if(q.k==='fc'){focusDrop(o.a,o.j);return;}
      o.a.paths.splice(o.j,1);
      if(!o.a.paths.length) delete o.a.paths;
      delete mopAt[o.a.oid];
    });
  }
  function ptoSelect(s,list){
    selSet=list.map(function(a){return s.annots.indexOf(a);});
    selAnnot=selSet[0];
  }
  /* A tile pressed: one more, on a click of its own at the end (or before
     what it is on turns into its next step), or in the place of the one that
     is looked at, on its click. The one that is on plays again. */
  function ptoPick(k,id){
    var u=pto,V=ptoView(); if(!u||!V) return;
    var s=V.s,q=V.q,ready=u.ghost&&k==='mk'&&u.ghost.f===id?u.ghost.list:null;
    clearTimeout(u.h);
    ptoHush();
    if(q&&q.k===k&&q.id===id){ptoPlay();return;}
    histSettle();
    ensureOids(s);
    var on=V.idxs.map(function(i){return s.annots[i];}),refs=[],
      at=q&&q.at>=0?q.at:nextAnimOrder(s),after=q?q.after:0,
      stay=q&&q.k===k?q.on[0].h.stay:null,
      held=!!q&&q.k==='mk'&&selIdxs().indexOf(q.on[0].i)>=0;
    if(k==='mv'){ptoGive(s,cdmEg(id),on,q,at,after);return;}
    if(k==='mk') ready=ready||ptoMake(id,V);
    if(q) ptoOff(s,q);
    if(k==='mk') ready.forEach(function(a){
      if(q&&q.at<0) delete a.anim;
      else {a.anim.order=at;if(after) a.anim.after=after;}
      s.annots.push(a);
      refs.push({oid:a.oid});});
    else on.forEach(function(a){
      var f={at:at,fx:id};
      if(id==='run'&&!cbExe(a)) return;
      if(V.part&&id!=='run') ptoPutPart(f,V.part);
      if(after) f.after=after;
      if(stay!=null&&ptoStays('fc',id)) f.stay=stay;
      refs.push({oid:a.oid,j:focusAdd(a,f)});});
    if(!(q&&q.at>=0)) chsBefore(s,on.map(function(a){
      return s.annots.indexOf(a);}),function(x){
      var oid=s.annots[x.i].oid;
      return x.k===(k==='mk'?'in':'focus')&&refs.some(function(r){
        return r.oid===oid&&(k==='mk'||r.j===x.j);});});
    if(k==='mk'&&held) ptoSelect(s,ready);
    else if(!selSet.length) ptoSelect(s,on);
    u.now={k:k,refs:refs};
    ptoDone();
    ptoPlay();
    ptoSay();
  }
  /* a move, which its code has to be run for (cdmTake) */
  function ptoGive(s,e,on,q,at,after){
    var same=!!q&&q.k==='mv',u=pto;
    if(same) q.on.forEach(function(x){mopAt[x.a.oid]=x.j;});
    ptoSelect(s,on);
    cdmTake(e,!same,{at:q&&q.at>=0?at:null,after:after,lang:'javascript'});
    if(q&&!same) ptoOff(s,q);
    u.now={k:'mv',refs:on.filter(mopMovable).map(function(a){
      return {oid:a.oid,j:mopAt[a.oid]};})};
    ptoSync();
    ptoSay();
  }
  function ptoRemove(){
    var u=pto,V=ptoView(),on; if(!u||!V||!V.q) return;
    on=V.idxs.map(function(i){return V.s.annots[i];});
    ptoHush();histSettle();
    ptoOff(V.s,V.q);
    timelineWrite(V.s,timelineOf(V.s));
    if(!selSet.length) ptoSelect(V.s,on);
    u.now=null;
    ptoDone();
    ptoSay();
    if(!u.el.contains(document.activeElement)) u.tiles[0].b.focus();
  }
  /* what is pointed out is another part, or all of it: of the one looked at,
     or for the next */
  function ptoAim(p){
    var u=pto,V=ptoView(); if(!u||!V) return;
    u.part=p;
    if(p) u.had=p;
    ptoHush();
    if(!V.q||V.q.k==='mv'||V.q.id==='run'){u.now=null;ptoSync();return;}
    histSettle();
    V.q.on.forEach(function(o){ptoPutPart(o.h,p);});
    ptoDone();
    ptoPlay();
  }
  /* a setting of the one looked at */
  function ptoSet(fn,play){
    var V=ptoView(); if(!V||!V.q) return;
    ptoHush();
    V.q.on.forEach(fn);
    ptoDone();
    if(play) ptoPlay();
  }
  /* ---- when ---- */
  /* a click, by the first of what is on it */
  function ptoWith(s,c){
    var x=c[0],a=s.annots[x.i],mk=!!mkOf(a)&&x.k==='in',
      who=mk?mkName(s,a):labelCut(itemLabel(s,x.i),26);
    if(x.k==='p'&&textBy(a)) who='\u201c'+labelCut(textPieces(a)[x.j],22)
      +'\u201d';
    return (mk?'With '+who
      :x.k==='step'?'At step '+chsNo(a,chsAfterClick(a,x.j+1))+' of '+who
      :x.k==='in'||x.k==='p'?'When '+who+' arrives'
      :x.k==='focus'?'With '+focusName([].concat(a.focus)[x.j])+' on '+who
      :x.k==='out'?'As '+who+' leaves'
      :x.k==='page'?'As '+who+' turns a page':'As '+who+' moves')
      +(c.length>1?' and '+(c.length-1)+' more':'');
  }
  /* The clicks it can come on, [{say, on, set}], as fxpWhen has an exit's:
     one of its own, by itself after what is before it, or with something
     else, while what it is on is there. */
  function ptoWhen(s,q){
    var tl=timelineAll(s).tl,mk=q.k==='mk',now=-1,out,shared,arrives,
      me=q.on.map(function(o){
        return mk?{i:o.i,k:'in'}
          :{i:o.i,k:q.k==='fc'?'focus':'path',j:o.j};});
    function mine(x){return me.some(function(m){
      return m.i===x.i&&m.k===x.k&&(mk||m.j===x.j);});}
    function rest(c){return c.filter(function(x){return !mine(x);});}
    /* the list with this one on click c */
    function joined(l,c){
      return l.map(function(v,n){
        return n===c?rest(v).concat(me):rest(v);});}
    /* would it stay there? */
    function fits(c){
      var l=joined(tl,c);
      return ptoSame(tlFix(l),l.filter(function(v){return v.length;}))
        &&(q.k==='mv'?!l.slice(0,c+1).some(function(v){
            return v.some(function(x){
              return x.k==='out'&&q.on.some(function(o){return o.i===x.i;});});})
          :ptoSame(tlMarks(l,mkTies(s)),l.filter(function(v){
            return v.length;})));
    }
    function move(c){
      var l=timelineAll(s).tl,at;
      if(now<0){
        at=nextAnimOrder(s);
        q.on.forEach(function(o){o.a.anim={type:'draw',order:at};});
        if(c==null){
          chsBefore(s,[].concat.apply([],q.on.map(function(o){
            return mkHosts(s,o.a);})),mine);
          return;
        }
      }
      if(c==null){l=l.map(rest);l.splice(now+1,0,me);} else l=joined(l,c);
      timelineWrite(s,l.filter(function(v){return v.length;}));
      q.on.forEach(function(o){delete (mk?o.a.anim:o.h).after;});
    }
    tl.forEach(function(c,k){if(now<0&&c.some(mine)) now=k;});
    shared=now>=0&&rest(tl[now]).length>0;
    out=[{say:'On a click of its own',on:now>=0&&!shared&&!q.after,
        set:function(){
          if(now<0||shared) move(null); else stopAfterSet(s,q.at,0);}},
      {say:'After previous',on:now>=0&&!shared&&q.after>0,after:q.after||1,
        set:function(sec){
          if(now<0||shared) move(null);
          stopAfterSet(s,ptoSee(s,pto.now).at,animAfterSec(sec)||1);}}];
    tl.forEach(function(c,k){
      var l=rest(c);
      if(l.length&&(k===now||fits(k))) out.push({say:ptoWith(s,l),on:k===now,
        set:function(){move(k);}});});
    if(!mk) return out;
    /* a mark needs no click */
    arrives=q.on.some(function(o){return mkHosts(s,o.a).some(function(i){
      return !!s.annots[i].anim;});});
    if(now<0||!arrives) out.push({on:now<0,
      say:arrives?'As soon as that is there':'There from the start',
      set:function(){q.on.forEach(function(o){delete o.a.anim;});}});
    return out;
  }
  /* ---- trying it ---- */
  /* the one looked at, on the slide again */
  function ptoPlay(){
    var V=ptoView(),q=V&&V.q,asp;
    ptoHush();
    if(!q||q.id==='run') return;
    asp=mopAsp(V.s);
    if(q.k==='mk') fxTry(q.on.map(function(o){
      return {i:o.i,x:o.a.anim?fxNow(o.a,false)
        :{t:'draw',s:mkLong(o.a,asp)}};}));
    else if(q.k==='mv') mopTry(q.on.map(function(o){
      return {i:o.i,m:mopSpec(o.h,asp,[0,0],
        mopTrBase(o.a,animPaths(o.a)[0].j))};}));
    else ptoLight(q.on.map(function(o){return {i:o.i,f:o.h};}));
  }
  /* The tint over the part it is about stands down while that is lit or
     moved in on */
  function ptoLight(list){
    ptoShade(true);focusTry(list,ptoShade);}
  function ptoShade(off){
    var t=stage&&stage.querySelector('.slide>.pto-it');
    if(t) t.hidden=off===true;}
  /* what is being tried is put away */
  function ptoHush(){
    var g=pto&&pto.ghost;
    if(g){
      pto.ghost=null;
      g.els.forEach(function(e){fxer().stop(e);e.remove();});
    }
    fxTryStop();focusTryStop();mopPreviewStop();
    $$('.pto-away',stage).forEach(function(e){e.classList.remove('pto-away');});
    ptoShade();
  }
  /* The tile under the pointer, tried on the object if the pointer stays on
     it a moment. The mark it would take the place of is not seen
     meanwhile. */
  function ptoHover(q){
    var u=pto; if(!u) return;
    clearTimeout(u.h);
    ptoHush();
    u.over=q||null;
    if(q) u.h=setTimeout(function(){
      var V=pto===u&&ptoView(),layer=stage&&stage.querySelector('.annot-layer');
      if(!V||!layer) return;
      if(V.q&&V.q.k==='mk') V.q.on.forEach(function(o){
        var e=layer.querySelector('.an-item[data-idx="'+o.i+'"]');
        if(e) e.classList.add('pto-away');});
      if(q.k==='mk') u.ghost=ptoGhosts(q.id,V,layer);
      else if(q.k==='mv') cdmTry(cdmEg(q.id),V.idxs,function(){
        return pto===u&&u.over===q;});
      else if(q.id!=='run') ptoLight(V.idxs.map(function(i){
        var f={at:0,fx:q.id};
        if(V.part) ptoPutPart(f,V.part);
        return {i:i,f:f};}));
    },90);
  }
  /* marks drawn on the page and on no slide: {f, list, els} */
  function ptoGhosts(f,V,layer){
    var els=[],asp=mopAsp(V.s),list=ptoMake(f,V);
    list.forEach(function(a){
      var q=mkPlace(layer,V.s,a,false),d;
      if(!q||q.gone) return;
      mkTake(a,q);
      d=document.createElement('div');
      d.className='an-item an-rect an-svgshape an-draw pto-ghost';
      ['left','top','width','height'].forEach(function(k,n){
        d.style[k]=q.b[n]+'%';});
      if(a.rot) d.style.transform='rotate('+a.rot+'deg)';
      d.appendChild(drawFreeSvg(a,layer,V.s));
      layer.appendChild(d);els.push(d);
      fxer().play(d,{t:'draw',s:mkLong(a,asp),back:1});
    });
    return {f:f,list:list,els:els};
  }
  /* the words, cells or part it is about, on the slide */
  function ptoTint(V){
    var host=stage&&stage.querySelector(':scope>.slide'),
      layer=host&&host.querySelector('.annot-layer'),
      old=host&&host.querySelector(':scope>.pto-it'),B,d;
    if(old) old.remove();
    if(!layer||!V||!V.part) return;
    B=mkBoxes(layer,V.s,{k:'draw',mk:Object.assign({f:'box',
      on:V.s.annots[V.idxs[0]].oid},V.part)},false);
    if(!B||B.gone) return;
    d=document.createElement('div');d.className='pto-it';
    prtBoxes(d,B.R.map(function(q){
      return [q.x/B.W*100,q.y,q.w/B.W*100,q.h];}),B.turn,
      [(B.o.x+B.o.w/2)/B.W*100,B.o.y+B.o.h/2]);
    host.appendChild(d);
  }
  /* ---- the settings there are ---- */
  /* does it stay until a click? */
  function ptoStays(k,id){return k==='mk'||k==='fc'&&!/^(shine|run)$/.test(id);}
  var PTO_THICK=[['2.5','Thin'],['4','Medium'],['6.5','Thick']],
    PTO_THICK_HL=[['0.6','Thin'],['1','Medium'],['1.35','Thick']],
    PTO_SIDES=[['','Where there is room'],['l','Left'],['r','Right'],
      ['t','Above'],['b','Below']];
  function ptoThick(q){
    var a=q.on[0].a;
    return String(+(a.mk.f==='hl'?a.mk.z||1:+a.sw||3).toFixed(2));}
  /* the choices of a list, with the value there is when it is none of them */
  function ptoOpts(list,v,say){
    return list.some(function(o){return o[0]===v;})?list
      :list.concat([[v,say]]);}
  function ptoStayList(v){
    var l=[['1','Until the next click']],n;
    for(n=2;n<=Math.max(5,+v||0);n++) l.push([String(n),'For '+n+' clicks']);
    return l.concat([['0','To the end of the slide']]);
  }
  function ptoColour(q){
    return q.k==='mk'?q.on[0].a.color||mkDef(q.on[0].a.mk.f)[4]
      :q.on[0].h.color||'@lift';}
  function ptoColourSet(c){
    ptoSet(function(o){if(o.h===o.a.mk) o.a.color=c; else o.h.color=c;});
    pushRecentColor(c);
  }
  /* ---- the pop-up ---- */
  function ptoGone(u){
    if(pto!==u) return;
    clearTimeout(u.h);
    ptoHush();ptoTint(null);
    pto=null;
    miniSoon();
  }
  function ptoClose(){
    var u=pto; if(!u) return;
    ptoGone(u);overlayDrop(u.el);}
  /* From a button, or from nowhere: beside the object. `o`: {ids, part, had,
     now}, for one that is about something else than what is selected. */
  function ptoOpen(btn,o){
    var s=pres.slides[cur],T=o?null:ptoSel(),again=!!pto&&pto.btn===btn,
      u,q,ed,on;
    ptoClose();
    if(again&&!o||!T&&!o) return;
    ensureOids(s);
    u=Object.assign({btn:btn,sid:s.sid,ids:null,part:null,had:null,now:null,
      tiles:[]},o);
    if(T){
      u.ids=T.idxs.map(function(i){return s.annots[i].oid;});
      if(T.mk.length) u.now={k:'mk',refs:T.mk.map(function(i){
        return {oid:s.annots[i].oid};})};
      else if(T.idxs.length===1) u.part=ptoPicked(s,T.idxs[0]);
    }
    /* what is typed is kept, and the box drawn as it is shown */
    ed=document.activeElement;
    if(ed&&ed.isContentEditable){
      ed.blur();window.getSelection().removeAllRanges();}
    miniHide();
    q=ptoSee(s,u.now);
    u.had=(q&&q.k!=='mv'?ptoPartOf(q.on[0].h):null)||u.part||u.had;
    ptoBuild(u);
    pto=u;
    overlayMount(btn&&btn.getClientRects().length?btn:null,u.el);
    new MutationObserver(function(){if(u.el.hidden) ptoGone(u);})
      .observe(u.el,{attributes:true,attributeFilter:['hidden']});
    ptoSync();
    ptoPut(u);
    on=u.tiles.filter(function(t){return t.b.classList.contains('on');})[0]
      ||u.tiles[0];
    try{on.b.focus({preventScroll:true});}catch(e){}
    ptoSay();
  }
  /* Where it stands. What is under the tiles comes with the first one that
     is given, so there is room for that, and the tiles stay where they are:
     in a low window they are what scrolls. */
  function ptoPut(u){
    var V=ptoView(); if(!V) return;
    var b=u.btn&&u.btn.getClientRects().length?u.btn
      :stage.querySelector('.annot-layer .an-item[data-idx="'+V.idxs[0]+'"]')
        ||stage;
    fxpPlace(b,u.el,u.set.hidden?u.foot.hidden?160:115:0,V.idxs);
    u.el.style.maxHeight=Math.max(200,Math.floor(innerHeight
      -u.el.getBoundingClientRect().top-8))+'px';
  }
  /* the tiles fade at an edge that hides more of them */
  function ptoEdges(u){
    var l=u.list,t=l.scrollTop;
    l.classList.toggle('more-a',t>6);
    l.classList.toggle('more-b',t+l.clientHeight<l.scrollHeight-6);
  }
  function ptoBuild(u){
    function el(tag,cls,host,txt){
      var e=document.createElement(tag);e.className=cls;
      if(txt!=null) e.textContent=txt;
      if(host) host.appendChild(e);
      return e;
    }
    function button(host,name,html,tip,fn){
      var b=el('button','dbtn',host);
      b.type='button';b.id=name;b.innerHTML=html;if(tip) b.title=tip;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      return b;
    }
    /* a list and a number, each with its word before it */
    function pick(name,label,tip,fn){
      var w=el('label','fxp-dir',set,label),c=el('select','fp-tiesel',w);
      c.id=name;c.setAttribute('aria-label',tip);
      c.addEventListener('change',function(){fn(c.value);});
      w.inp=c;
      return w;
    }
    function number(name,label,tip,fn){
      var w=el('label','fxp-num',set,label),i=el('input','fmt-num',w);
      i.id=name;fxpNum(i,0.1,60,tip,fn);
      w.appendChild(document.createTextNode('s'));
      w.inp=i;
      return w;
    }
    var m=u.el=el('div','sh-menu fxp pto'),h,list,set,acts;
    m.id='pto-pop';m.setAttribute('role','dialog');
    m.setAttribute('aria-label','Point out');
    h=el('div','fxp-h',m);
    el('b','',h,'Point out');
    u.who=el('span','fxp-who',h);
    button(h,'pto-close',bic('exit')+' Close','',ptoClose)
      .classList.add('fxp-close');
    u.aim=el('div','cfg-chips pto-aim',m);
    u.aim.setAttribute('role','group');
    u.aim.setAttribute('aria-label','What is pointed out');
    /* how */
    list=u.list=el('div','fxp-list',m);
    function group(name,k,rows){
      var g=el('div','fxp-g',list),row;
      el('div','fxp-gh',g,name);
      row=el('div','fxp-row',g);
      rows.forEach(function(r){
        var b=el('button','fx-tile',row),q={b:b,k:k,id:r[0]},
          say=ptoDoes(k,r[0]);
        b.type='button';b.dataset.pto=k+'-'+r[0];
        b.innerHTML=ptoIcon(k,r[0])+'<span>'+esc(r[1])+'</span>';
        b.addEventListener('click',function(e){
          e.stopPropagation();ptoPick(k,r[0]);});
        b.addEventListener('pointerenter',function(e){
          ptoSay(say);
          if(e.pointerType==='mouse') ptoHover(q);});
        b.addEventListener('focus',function(){
          if(b.matches(':focus-visible')) ptoSay(say);});
        u.tiles.push(q);
      });
    }
    group('Draw on the object','mk',MARKS);
    group('Light up or zoom in','fc',
      ['shine','glow','spot','zoom','lens','run'].map(function(fx){
        return FOCUS_FX.filter(function(p){return p[0]===fx;})[0];}));
    group('Move the object','mv',ptoMoves());
    list.addEventListener('pointerleave',function(){ptoHover(null);ptoSay();});
    list.addEventListener('scroll',function(){ptoEdges(u);});
    new ResizeObserver(function(){ptoEdges(u);}).observe(list);
    m.addEventListener('keydown',function(e){
      fxpKeys(e,u.tiles,ptoHover);});
    u.say=el('div','fxp-say',m);
    /* what is on it already, and the one that is looked at */
    u.foot=el('div','pto-foot',m);
    u.on=el('div','cfg-chips pto-on',u.foot);
    u.on.setAttribute('role','group');
    u.on.setAttribute('aria-label','Marks on this object');
    set=u.set=el('div','pto-set',u.foot);
    u.when=pick('pto-when','When','When the mark appears',function(v){
      var V=ptoView(),w=V&&V.q&&ptoWhen(V.s,V.q)[+v];
      if(w){ptoHush();w.set();ptoDone();ptoSay();}});
    u.wait=number('pto-wait','Wait','Seconds after the animation before',
      function(v){
        var V=ptoView();
        if(V&&V.q){ptoWhen(V.s,V.q)[1].set(v);ptoDone();}});
    u.stay=pick('pto-stay','Stays','How long the mark stays',function(v){
      ptoSet(function(o){
        if(+v===(o.h===o.a.mk?0:1)) delete o.h.stay; else o.h.stay=+v;});});
    u.col=el('span','fxp-dir pto-col',set,'Colour');
    u.thick=pick('pto-thick','Line','How thick the line is',function(v){
      ptoSet(function(o){
        if(o.h.f!=='hl'){o.a.sw=+v;return;}
        if(+v===1) delete o.h.z; else o.h.z=+v;
        delete o.h.b;                          /* drawn afresh */
      });});
    u.side=pick('pto-side','Side','Which side of the object',function(v){
      ptoSet(function(o){
        if(v) o.h.d=v; else delete o.h.d;
        delete o.h.p;delete o.h.b;},true);});
    u.dur=number('pto-dur','Takes','How long the mark takes, in seconds',function(v){
      ptoSet(function(o){
        if(!o.h.fx) mopPut(o.h,'dur',+v||cdmEg(ptoMoveId(o.h))[3]);
        else if(!v||+v===0.8) delete o.h.dur;
        else o.h.dur=+v;},true);});
    u.rep=pick('pto-rep','Goes','How many times the mark plays',function(v){
      ptoSet(function(o){mopPut(o.h,'rep',+v);},true);});
    acts=el('span','pto-acts',set);
    u.more=button(acts,'pto-more',bic('adjust')+' Adjust\u2026',
      'Change the size or the code',function(){
        var V=ptoView(); if(!V||!V.q) return;
        ptoSelect(V.s,V.q.on.map(function(o){return o.a;}));
        V.q.on.forEach(function(o){mopAt[o.a.oid]=o.j;});
        ptoClose();
        repaintAnimation();animRibbonSync();cdmOpen();});
    u.back=button(acts,'pto-back',bic('undo')+' Put back',
      'Put the mark back where it first was',function(){
        ptoSet(function(o){delete o.h.p;delete o.h.b;},true);});
    u.play=button(acts,'pto-play',bic('play')+' Play',
      'Play the mark on the slide',ptoPlay);
    button(acts,'pto-off',bic('trash')+' Remove','',ptoRemove);
  }
  /* what the tile pointed at does, or the one that is on */
  function ptoSay(x){
    var u=pto,V=ptoView(),q=V&&V.q,n; if(!u) return;
    if(!x&&q&&q.id){
      n=ptoClick(V.s,q.at);
      x=ptoDoes(q.k,q.id)+(n?', on click '+n:'')
        +'. Press another mark to change to that mark.';
    }
    u.say.textContent=x||(q?'Marks of different kinds':fxpHint());
  }
  /* a line of choices drawn again, the keyboard where it was */
  function ptoRow(row,list){
    var sig=JSON.stringify(list.map(function(c){return [c.say,c.on,c.id];})),
      at=[].indexOf.call(row.children,document.activeElement);
    if(row._sig!==sig){
      row._sig=sig;row.innerHTML='';
      list.forEach(function(c){
        var b=cfgChip(row,c.ic||'',c.say,c.on,c.tip,function(){b._do();});
        if(c.id) b.id=c.id;});
      if(at>=0&&row.children.length)
        row.children[Math.min(at,row.children.length-1)].focus();
    }
    list.forEach(function(c,n){row.children[n]._do=c.fn;});
  }
  /* The ribbon's tile, and the pop-up brought up to what is selected. Every
     change comes through here (animRibbonSync), undo among them. */
  function ptoSync(){
    var b=$('#anim-point'),T=ptoSel(),l=[],w,V;
    prtSync();
    if(b){
      if(T) l=ptoAll(T.s,T.idxs).filter(function(q){
        return !T.mk.length||q.refs.some(function(r){
          return T.mk.some(function(i){
            return T.s.annots[i].oid===r.oid;});});});
      w=l.length>1?l.length+' marks':l.length?ptoName(l[0]):'';
      b.disabled=!T||seqOn();
      b.title=T?'Circle, underline or zoom in on the object, on a click'
        :'Select something on the slide first';
      b.setAttribute('aria-pressed',(!!w).toString());
      b.classList.toggle('has-val',!!w);
      $('#anim-point-say').textContent=w;$('#anim-point-say').hidden=!w;
    }
    if(!pto) return;
    V=ptoView();
    if(!V||mode!=='edit'){ptoClose();return;}
    if(!V.q) pto.now=null;
    ptoFill(pto,V);
    ptoTint(V);
  }
  function ptoFill(u,V){
    var s=V.s,q=V.q,one=V.idxs.length===1,a=s.annots[V.idxs[0]],part=V.part,
      what=[],on;
    u.who.textContent=labelCut(annotLabel(a),one?44:32)
      +(one?'':' and '+(V.idxs.length-1)+' more');
    /* what */
    if(part) u.had=part;
    if(u.had&&one) what.push({say:ptoPartSay(s,V.idxs[0],u.had),
      on:ptoSame(u.had,part),tip:'Only this',fn:function(){
        if(!ptoSame(u.had,(ptoView()||{}).part)) ptoAim(u.had);}});
    what.push({say:ptoAllSay(s,V.idxs),on:!part,tip:'The whole object',
      fn:function(){if((ptoView()||{}).part) ptoAim(null);}});
    if(one&&a.k!=='arrow') what.push({id:'pto-part',on:false,
      say:u.had?'Another part\u2026':'Just a part\u2026',
      tip:'Pick the part on the slide',fn:ptoPart});
    ptoRow(u.aim,what);
    u.aim.hidden=what.length<2;
    /* how */
    u.tiles.forEach(function(t){
      on=!!q&&q.k===t.k&&q.id===t.id;
      t.b.classList.toggle('on',on);
      t.b.setAttribute('aria-pressed',on.toString());
      t.b.hidden=t.k==='mv'?!!part||!V.idxs.some(function(i){
          return mopMovable(s.annots[i]);})
        :t.id==='run'&&(!!part||!V.idxs.some(function(i){
          return cbExe(s.annots[i]);}));
    });
    fxpTab(u.tiles);
    $$('.fxp-g',u.list).forEach(function(g){
      g.hidden=!g.querySelector('.fx-tile:not([hidden])');});
    /* what is on it already: on any of it, or on just this part */
    on=ptoAll(s,V.idxs).filter(function(x){
      return !part||q||x.m&&focusSame(x.m,part);});
    u.foot.hidden=!on.length;
    ptoRow(u.on,on.map(function(x){
      var n=ptoClick(s,x.at),w=x.m&&ptoPartOf(x.m),
        now=!!q&&x.k===q.k&&x.refs.some(function(r){
          return q.on.some(function(o){return o.a.oid===r.oid&&o.j===r.j;});});
      return {ic:ptoIcon(x.k,x.id),on:now,
        say:ptoName(x)+(!w?'':w.t?' on \u201c'+labelCut(w.w,14)+'\u201d'
          :w.c?' on cells':' on a part')+(n?', click '+n:''),
        tip:now?'The settings below are for this mark':'Show this mark',
        fn:function(){
          u.now={k:x.k,refs:x.refs};ptoSync();ptoPlay();ptoSay();}};
    }).concat(q?[{ic:bic('plus'),say:'Another',on:false,id:'pto-another',
      tip:'Add another on a separate click',fn:function(){
        u.part=V.part;u.now=null;ptoHush();ptoSync();ptoSay();}}]:[]));
    u.set.hidden=!q;
    if(q) ptoFillSet(u,s,q);
    ptoEdges(u);
  }
  /* the settings of the one that is looked at */
  function ptoFillSet(u,s,q){
    var h=q.on[0].h,mk=q.k==='mk',mv=q.k==='mv',w=ptoWhen(s,q),v;
    function list(e,has,opts,now){
      e.hidden=!has;
      if(has) arOpt(e.inp,opts(),now);
    }
    function num(e,has,now){
      e.hidden=!has;
      if(has&&document.activeElement!==e.inp) e.inp.value=now;
    }
    list(u.when,true,function(){return w.map(function(x,n){
      return [String(n),x.say];});},
      String(w.map(function(x){return x.on;}).indexOf(true)));
    num(u.wait,w[1].on,w[1].after);
    v=String(h.stay==null?(mk?0:1):+h.stay||0);
    list(u.stay,ptoStays(q.k,q.id)&&q.at>=0,
      function(){return ptoStayList(v);},v);
    u.col.hidden=!(mk||q.id==='glow');
    if(!u.col.hidden) ptoSwatches(u.col,q);
    list(u.thick,mk,function(){return ptoOpts(h.f==='hl'?PTO_THICK_HL
      :PTO_THICK,ptoThick(q),'Automatic');},mk&&ptoThick(q));
    list(u.side,mk&&mkSides(q.id),function(){return PTO_SIDES;},h.d||'');
    num(u.dur,mv||q.id==='zoom',mv?mopOpt(h).dur:focusSecs(h));
    v=mv&&String(mopOpt(h).rep);
    list(u.rep,mv,function(){return ptoOpts(MOP_REP,v,v+' times');},v);
    u.more.hidden=!mv;
    u.back.hidden=!(mk&&q.on.some(function(o){return o.h.p;}));
    u.play.hidden=q.id==='run';
  }
  /* a few colours, and all the others behind the last */
  function ptoSwatches(host,q){
    var now=ptoColour(q),hl=q.on[0].h.f==='hl',
      list=hl?HL_MARKS.map(function(m){return m[0];})
        :['@warm','@lift','@calm','@accent','@ink'],
      has=host.contains(document.activeElement),sig,more;
    if(list.indexOf(now)<0) list=[now].concat(list.slice(0,4));
    sig=JSON.stringify([list,now]);
    if(host._sig===sig) return;
    host._sig=sig;
    $$('button',host).forEach(function(b){b.remove();});
    list.forEach(function(c){
      var b=document.createElement('button'),
        m=HL_MARKS.filter(function(x){return x[0]===c;})[0];
      b.type='button';b.className='qk-sw'+(c===now?' on':'');
      b.dataset.c=c;b.style.background=tokVal(c);
      b.title=m?m[1]:colorLabel(c);b.setAttribute('aria-label',b.title);
      b.setAttribute('aria-pressed',(c===now).toString());
      b.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();ptoColourSet(c);});
      host.appendChild(b);
      if(has&&c===now) b.focus();
    });
    more=document.createElement('button');
    more.type='button';more.className='dbtn';more.id='pto-colours';
    more.innerHTML=bic('palette')+' More\u2026';
    more.title='Any other colour';
    more.setAttribute('aria-haspopup','true');
    more.addEventListener('click',function(e){
      e.preventDefault();e.stopPropagation();
      ptoHush();
      cpOpenFor(more,{head:'Colour',tokens:true,opaque:true,
        fallback:'#ff6b57',cur:function(){
          var V=ptoView();return V&&V.q?ptoColour(V.q):'';},
        put:ptoColourSet,pv:function(){}});});
    host.appendChild(more);
  }
  /* the pop-up steps aside while a part is picked (48s2), and is back with
     it */
  function ptoPart(){
    var u=pto,V=ptoView(); if(!u||!V) return;
    var keep={ids:u.ids,part:u.part,had:u.had,now:u.now},b=u.btn;
    function back(part){
      if(pres.slides[cur]!==V.s) return;
      /* the panel may have drawn its button again */
      ptoOpen(b&&!b.isConnected&&b.id?$('#'+b.id):b,keep);
      if(part&&pto) ptoAim(part);
    }
    ptoClose();
    if(!prtStart(V.s,V.idxs[0],back)) back(null);
  }
  function ptoBoot(){
    var b=$('#anim-point');
    prtBoot();
    if(!b) return;
    /* the words that are picked stay picked */
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){e.stopPropagation();ptoOpen(b);});
  }
  /* ---- in the Animation panel ---- */
  function cfgPoint(host,a){
    var T=ptoSel(),row,all,b; if(!T) return;
    cfgHead(host,'point it out, on a click');
    row=cfgRow(host);all=ptoAll(T.s,T.idxs);
    all.forEach(function(q){
      var n=ptoClick(T.s,q.at);
      cfgChip(row,ptoIcon(q.k,q.id),ptoName(q)+(n?', click '+n:''),true,
        'Open the settings',function(){
          ptoOpen($('#cfg-point'),{ids:T.idxs.map(function(i){
            return T.s.annots[i].oid;}),now:{k:q.k,refs:q.refs}});});
    });
    if(cbExe(a)&&!all.some(function(q){return q.id==='run';}))
      cfgChip(row,focusIcon('run'),'Run the code',false,ptoDoes('fc','run'),
        function(){
          histSettle();
          focusAdd(a,{at:nextAnimOrder(T.s),fx:'run'});ptoDone();});
    b=cfgChip(row,bic('pointout'),all.length?'Another\u2026'
      :'Point it out\u2026',false,'Circle, underline, light up or zoom in on '
        +'the object',function(){ptoOpen(b);});
    b.id='cfg-point';
    fxpHang(b,pto);
  }
