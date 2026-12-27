/* 48g3-moves-pane.js: the pane a move is picked, set and written in.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Moves pane ----
     For an object with no move, or when another is asked for, the gallery
     (48g2), moving. For one that has a move: its name, Play and a slider
     through it, a slider for each value its code offers (48k), when and how
     it plays, and the code itself, folded away until asked for. Built again
     only when it is about something else, never under the caret.

     The pane also holds the code of a chart's, an equation's or a shape's
     steps (47e), when it was opened for that (chcOn). */
  var cdmUI=null,        /* what is shown: {key, ...its parts} */
    cdmWant='',          /* the gallery was asked for: change | new */
    cdmCode=false,       /* the code is open */
    cdmDrag=false;       /* a slider is on its way */
  function cdmPane(){return $('#cdmpane');}
  /* what has been typed and not yet kept */
  function cdmFlush(){
    var ta=$('#cdmpane .scr-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
  }
  /* the pane, for the moves or for the code of some steps; the tile that
     has it open is the one that is lit */
  function cdmShowAs(steps){
    if(!cdmPane()) return;
    cdmFlush();
    chcOn=steps;cdmWant='';
    PANE_BTN.cdmpane=steps?'#anim-steps':'#anim-code';
    paneShow('cdmpane');
    cdmRender(true);
  }
  function cdmOpen(){
    var t=mopSel(),had=cdmSel(t); if(!t) return;
    /* its move is the one looked at, if a path of its was */
    if(had) mopAt[t.a.oid]=had.j;
    cdmShowAs(false);
    mopSync();
  }
  function cdmClose(){
    var p=cdmPane(); if(!p||p.hidden) return;
    cdmFlush();
    paneHide('cdmpane');
    cdmRender();
  }
  /* the ribbon's button and the pane, after every change of selection */
  function cdmSync(t,can){
    var b=$('#anim-code');
    if(b){
      b.disabled=!can;
      b.title=can?'Make it bounce, swing, roll, fall or fly apart: pick a '
        +'move, set it with sliders, or write your own in JavaScript or '
        +'Python'
        :(t?'This is locked, or goes where something else goes'
          :'Select something on the slide first');
    }
    cdmRender();
  }
  function cdmRender(force){
    var pane=cdmPane(),body=$('#cdmpane-body');
    if(!pane||!body) return;
    if(pane.hidden){cdmUI=null;return;}
    var t=mopSel(),steps=chcOn&&!!chcSel(t),can=!!t&&!chcOn&&mopMovable(t.a);
    var had=can?cdmSel(t):null;
    /* the gallery was asked for about something else */
    if(cdmWant&&(!had||cdmUI&&cdmUI.on&&cdmUI.on!==t.a.oid)) cdmWant='';
    var key=!t?'none'+chcOn:JSON.stringify([chcOn,steps?'steps':!can?'no'
      :had&&!cdmWant?'set':'pick',t.idxs.map(function(i){
        return t.s.annots[i].oid;}),
      had?had.j:'',steps?[t.a.gen&&t.a.gen.lang,!!t.a.gen]
        :had?had.p.lang:'']);
    pane.querySelector('.selpane-h span').textContent=chcOn?'Steps as code'
      :'Moves';
    var wide=steps||!!had&&!cdmWant&&cdmCode;
    if(pane.classList.contains('code')!==wide){
      pane.classList.toggle('code',wide);
      syncPaneDock();
    }
    if(steps){
      var ta=body.querySelector('.scr-ta'),mine=chcKeyOf(t.a);
      var sig=JSON.stringify([key,t.a.gen&&t.a.gen.src]);
      if(!force&&cdmUI&&(cdmUI.key===sig||ta&&ta===document.activeElement
         &&ta.__cdmFor===mine)) return;
      cdmUI={key:sig};
      body.innerHTML='';
      chcRender(body,t);
      return;
    }
    if(!force&&cdmUI&&cdmUI.key===key){
      if(cdmUI.fill) cdmUI.fill(t,had);
      return;
    }
    cdmUI={key:key,on:t?t.a.oid:''};
    body.innerHTML='';
    if(!t||!can){
      body.appendChild(mmdEl('p','scr-note',chcOn
        ?'Select one chart, equation or shape on the slide to write what it '
          +'turns into.'
        :!t?'Select something on the slide, then pick how it moves.'
        :'This stays where it is: it is locked, or it is attached to '
          +'something else.'));
      return;
    }
    if(had&&!cdmWant) cdmBuildSet(body,t,had);
    else cdmBuildPick(body,t,had);
  }
  /* who it is for */
  function cdmWho(t,n){
    return itemLabel(t.s,t.i)+(n>1?' and '+(n-1)+' more':'');}

  /* ---- Picking one ---- */
  function cdmBuildPick(body,t,had){
    var u=cdmUI,n=t.idxs.filter(function(i){
      return mopMovable(t.s.annots[i]);}).length,fresh=cdmWant==='new';
    if(had&&!fresh) n=Math.max(n,cdmFor(t).on.length);
    var top=mmdEl('div','fpn-top');
    top.appendChild(mmdEl('span','fpn-name',
      had?(fresh?'Then another move':'Another move instead')
        :'Pick a move for '+cdmWho(t,n)));
    if(had) top.appendChild(scrBtn('undo','Back','Back to the move it has',
      function(){cdmWant='';cdmRender(true);}));
    body.appendChild(top);
    /* those for several come first when several are selected */
    var sorts=cdmSorts();
    if(n>1) sorts.unshift(sorts.pop());
    u.tiles=[];
    sorts.forEach(function(k){
      var list=CDM_EG.filter(function(g){return g[2]===k;}),
        many=!!list[0][5].many&&n<2;
      body.appendChild(mmdEl('div','cdm-h',k));
      if(many) body.appendChild(mmdEl('p','scr-note','These are for two '
        +'objects or more: hold Shift and click to select several.'));
      var g=mmdEl('div','cdm-eg');
      list.forEach(function(e){
        var b=mmdEl('button','mv-tile'),cv=mmdEl('canvas'),
          x={e:e,el:b,cv:cv,k:-1,seen:true,t0:0};
        cv.setAttribute('aria-hidden','true');
        b.appendChild(cv);b.appendChild(mmdEl('span','mv-name',e[1]));
        b.title=e[6];b.disabled=many;b.dataset.eg=e[0];
        var on=!!had&&!fresh&&had.p.eg===e[0];
        b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));
        b.addEventListener('click',function(){cdmPicked(e,fresh);});
        ['pointerenter','focus'].forEach(function(w){
          b.addEventListener(w,function(){u.over=x;movGo();});});
        ['pointerleave','blur'].forEach(function(w){
          b.addEventListener(w,function(){if(u.over===x) u.over=null;});});
        b._x=x;g.appendChild(b);u.tiles.push(x);
      });
      body.appendChild(g);
    });
    body.appendChild(mmdEl('div','cdm-h','Or write it'));
    body.appendChild(scrBtn('code','Write your own','A few lines of '
      +'JavaScript or Python that say where it is at each moment',function(){
        cdmCode=true;
        cdmPicked(cdmEg('own'),fresh);}));
    u.io=new IntersectionObserver(function(es){
      es.forEach(function(q){q.target._x.seen=q.isIntersecting;});
      movGo();
    },{root:body});
    u.tiles.forEach(function(x){u.io.observe(x.el);});
    var pal=mmdPal(t.s);
    u.inks=[pal.accent,pal.warm,pal.page];
    body.style.setProperty('--mv-page',pageBgOf(t.s)||pal.page);
    var on=body.querySelector('.mv-tile.on');
    body.scrollTop=0;
    if(on) on.scrollIntoView({block:'center'});
    movPreviews().then(function(pv){u.pv=pv;if(cdmUI===u) movGo();});
  }
  function cdmPicked(e,fresh){
    cdmWant='';
    cdmTake(e,fresh);
    cdmRender();
    $('#cdmpane-body').scrollTop=0;
    /* one's own is there to be written */
    if(!e[2]&&cdmUI&&cdmUI.fold) cdmUI.fold.scrollIntoView();
  }
  /* The pictures in view, thirty times a second for as long as the gallery
     is there. With less motion asked for, only the one pointed at moves. */
  var movGoing=false;
  function movGo(){
    if(movGoing) return;
    movGoing=true;
    var next=0;
    requestAnimationFrame(function turn(now){
      var u=cdmUI;
      if(!u||!u.tiles||!u.pv||cdmPane().hidden){movGoing=false;return;}
      if(now>=next){
        next=now+30;
        u.tiles.forEach(function(x){
          if(x.seen) movTile(u,x,now,!motionOK()&&u.over!==x);});
      }
      requestAnimationFrame(turn);
    });
  }
  function movTile(u,x,now,still){
    var pv=u.pv[x.e[0]],w=x.cv.clientWidth,k;
    if(!pv||!w) return;
    if(!x.t0) x.t0=now;
    k=still?(x.e[5].in||x.e[2]===cdmSorts().pop()?0.6:0.3):movK(x.e,now-x.t0);
    var dpr=Math.min(2,window.devicePixelRatio||1),W=Math.round(w*dpr),
      H=Math.round(W*9/16);
    if(x.cv.width!==W){x.cv.width=W;x.cv.height=H;x.k=-1;}
    if(k===x.k) return;
    x.k=k;
    movPaint(x.cv.getContext('2d'),W,H,pv,k,u.inks);
  }

  /* ---- Setting it ---- */
  function cdmBuildSet(body,t,had){
    var u=cdmUI;
    u.code=null;
    /* what it is, and another in its place */
    var top=mmdEl('div','fpn-top');
    u.name=mmdEl('span','fpn-name');
    top.appendChild(u.name);
    top.appendChild(scrBtn('swap','Change\u2026','Pick another move in '
      +'place of this one',function(){cdmFlush();cdmWant='change';
        mopPreviewStop();cdmRender(true);}));
    body.appendChild(top);
    u.what=mmdEl('p','scr-note');
    body.appendChild(u.what);
    u.which=mmdEl('div','cdm-lang');
    u.which.setAttribute('role','group');
    u.which.setAttribute('aria-label','Its moves');
    body.appendChild(u.which);
    /* gone through, and stopped at a moment */
    var pl=mmdEl('div','fpn-play');
    u.play=scrBtn('play','Play','Play it here on the slide',function(){
      if(cdmMoving()) mopPreviewStop(); else cdmPlay(0);
      cdmClock();});
    u.play.classList.add('fpn-go');
    u.time=mmdEl('input','fpn-time');
    u.time.type='range';u.time.min=0;u.time.max=1;u.time.step=0.001;
    u.time.setAttribute('aria-label','Moment');
    u.time.addEventListener('input',function(){cdmPlay(+u.time.value,true);});
    u.secs=mmdEl('span','fpn-secs');
    [u.play,u.time,u.secs].forEach(function(e){pl.appendChild(e);});
    body.appendChild(pl);
    /* what of it can be changed */
    u.knobsH=mmdEl('div','cdm-h','Change it');
    body.appendChild(u.knobsH);
    u.knobs=mmdEl('div','kn-rows');
    body.appendChild(u.knobs);
    u.bad=mmdEl('p','fpn-bad');
    u.bad.setAttribute('role','status');
    body.appendChild(u.bad);
    cdmBuildHow(body,u);
    var acts=mmdEl('div','scr-acts');
    acts.appendChild(scrBtn('plus','Then another move','One more, on a click '
      +'after this one',function(){cdmFlush();cdmWant='new';
        mopPreviewStop();cdmRender(true);}));
    acts.appendChild(scrBtn('trash','Take it off','The object stays on the '
      +'slide, where it is',cdmOff));
    body.appendChild(acts);
    /* its code */
    u.fold=mmdEl('button','fpn-fold');
    u.fold.innerHTML='<span class="fpn-chev" aria-hidden="true"></span>'
      +'<span>Its code</span>';
    u.fold.addEventListener('click',function(){
      if(cdmCode) cdmFlush();
      cdmCode=!cdmCode;
      cdmRender();
      if(cdmCode) u.fold.scrollIntoView();
    });
    body.appendChild(u.fold);
    u.codeBox=mmdEl('div','fpn-code');
    body.appendChild(u.codeBox);
    u.fill=function(t,had){cdmFill(u,t,had);};
    cdmFill(u,t,had);
  }
  /* what is set here is set on the move that is shown, whichever of the
     object's paths was looked at last */
  function cdmSets(fn){
    return function(v,done){
      var t=mopSel(),had=cdmSel(t);
      if(!had||done===false) return;
      mopAt[t.a.oid]=had.j;
      fn(v);
    };
  }
  /* when it plays, and how: a row each */
  function cdmBuildHow(body,u){
    body.appendChild(mmdEl('div','cdm-h','How it plays'));
    var how=mmdEl('div','kn-rows');
    body.appendChild(how);
    u.start=fpnPick(how,'Starts',[['click','On click'],
      ['with','With previous'],['after','After previous']],
      cdmSets(function(v){mopStartSet(v,1);}));
    u.waitRow=knobRow(how,{name:'wait',kind:'number',label:'Seconds after it',
      lo:0.1,hi:10,step:0.1,value:1},
      cdmSets(function(v){mopStartSet('after',v);}));
    u.wait=how.lastElementChild;
    u.dur=knobRow(how,{name:'dur',kind:'number',label:'Seconds',lo:0.2,
      hi:20,step:0.1,value:2},cdmSets(cdmDur));
    u.gapRow=knobRow(how,{name:'gap',kind:'number',
      label:'Each after the one before',lo:0,hi:2,step:0.05,value:0},
      cdmSets(cdmGap));
    u.gap=how.lastElementChild;
    u.rep=fpnPick(how,'Plays',MOP_REP,cdmSets(function(v){
      mopSet1('rep',+v);cdmPlay(0);}));
    u.back=knobRow(how,{name:'back',kind:'tick',label:'There and back',
      value:false},cdmSets(function(v){
        mopSet1('back',v?1:0);cdmPlay(0);}));
  }
  /* shown as it is */
  function cdmFill(u,t,had){
    var p=had.p,e=cdmEg(p.eg)||cdmIs(p.src,p.lang),o=mopOpt(p),
      all=cdmFor(t).on.length,st;
    u.p=p;
    u.name.textContent=e&&e[2]?e[1]:'Your own move';
    u.what.textContent=cdmWho(t,all)+(e&&e[2]?'. '+e[6]+'.':'.');
    var mine=animPaths(t.a).filter(cdmIsMove);
    u.which.hidden=mine.length<2;
    u.which.textContent='';
    if(mine.length>1) mine.forEach(function(q){
      cfgChip(u.which,'',mopSay(t.s,q.p),q.j===had.j,'Set this one',
        function(){cdmFlush();mopLookAt(q.j);});});
    cdmLang=p.lang==='python'?'python':'javascript';
    var ks=knobRows(u.knobs,p.src,cdmLang,cdmKnob);
    u.knobsH.hidden=u.knobs.hidden=!ks.length;
    var at={s:t.s,idxs:t.idxs,a:t.a,i:t.i,list:t.list,p:p,j:had.j};
    st=mopStart(at);
    u.start(st.mode);
    u.wait.hidden=st.mode!=='after';
    u.waitRow(st.after||1);
    u.dur(o.dur);
    /* those made for several have their own idea of who is when */
    var gap=cdmGapOf(t);
    u.gap.hidden=all<2||!gap&&!!e&&!!e[5].many;
    u.gapRow(gap);
    u.rep(o.rep);u.back(o.back);
    u.fold.setAttribute('aria-expanded',String(cdmCode));
    u.codeBox.hidden=!cdmCode;
    if(!cdmCode){u.codeBox.innerHTML='';u.ta=null;}
    else if(!u.ta||u.ta.value!==p.src&&u.ta!==document.activeElement)
      cdmBuildCode(u,t,p);
    else if(u.reset) u.reset.hidden=!e||!!cdmIs(p.src,p.lang);
    cdmPaintOut();
    cdmClock();
  }
  /* seconds from one of them to the next: the least there is between two */
  function cdmGapOf(t){
    var ds=cdmFind(cdmFor(t)).map(function(o){return mopOpt(o.p).dl;})
      .sort(function(x,y){return x-y;});
    return ds.length<2?0:+((ds[ds.length-1]-ds[0])/(ds.length-1)).toFixed(3);
  }
  function cdmGap(v){
    var t=mopSel(),w=t&&cdmFor(t),on=w?cdmFind(w):[];
    if(on.length<2) return;
    histSettle();
    cdmBoxes(t.s,on).forEach(function(r,n){on[n].r=r;});
    cdmRow(on,mopAsp(t.s)).forEach(function(o,n){
      mopPut(o.p,'dl',Math.min(60,Math.round(v*n*100)/100));});
    mopCommit();
    cdmPlay(0);
  }
  /* other seconds: worked out again, since the code may ask how long it
     has */
  function cdmDur(v){
    var t=mopSel(); if(!t||!cdmSel(t)) return;
    histSettle();
    var w=cdmFor(t);
    cdmFind(w).forEach(function(o){mopPut(o.p,'dur',mopNum(v,2,0.1,60));});
    cdmAsk(w);
  }
  /* A slider of its own. JavaScript follows it while it moves, and the
     path on the slide with it; let go, it is kept as one step of undo and
     plays. Python is run when it is let go. */
  function cdmKnob(name,v,done){
    var t=mopSel(),had=cdmSel(t); if(!had) return;
    if(!cdmDrag){histSettle();cdmDrag=true;}
    var w=cdmFor(t),src=knobSet(had.p.src,had.p.lang,name,v),was=had.p.src;
    cdmFind(w).forEach(function(o){if(o.p.src===was) o.p.src=src;});
    if(done) cdmDrag=false;
    if(done||had.p.lang!=='python') cdmAsk(w,!done);
  }

  /* ---- Its code ---- */
  /* the other language: a move of the gallery is written in both, its
     sliders where they are, and anything else stays as it was typed */
  function cdmLangSet(lang){
    cdmFlush();
    cdmLang=lang;
    var t=mopSel(),had=cdmSel(t);
    if(!had||had.p.lang===lang){cdmRender(true);return;}
    var g=cdmIs(had.p.src,had.p.lang),src=g&&cdmEgSrc(g,lang);
    if(g) knobsOf(had.p.src,had.p.lang).forEach(function(k){
      src=knobSet(src,lang,k.name,k.value);});
    histSettle();
    cdmFind(cdmFor(t)).forEach(function(o){
      o.p.lang=lang;
      if(g) o.p.src=src;});
    markDirty();
    cdmRender(true);
  }
  function cdmBuildCode(u,t,p){
    var w=cdmFor(t),mine=t.a.oid+':'+cdmSel(t).j,py=cdmLang==='python';
    u.codeBox.innerHTML='';
    var bar=mmdEl('div','scr-acts');
    cdmLangs(bar,cdmLangSet);
    bar.appendChild(mmdEl('span','deck-spring'));
    var e=cdmEg(p.eg);
    u.reset=scrBtn('reset','Put its code back','The code this move came with, '
      +'in place of what is here',function(){
        cdmFlush();histSettle();
        var src=cdmEgSrc(e,cdmLang);
        cdmFind(w).forEach(function(o){o.p.src=src;});
        u.ta=null;
        cdmAsk(w);});
    u.reset.hidden=!e||!!cdmIs(p.src,p.lang);
    bar.appendChild(u.reset);
    var run=scrBtn('play','Run','Run the code and play the move '
      +'(Shift+Enter while typing in it)',function(){
      if(cdmBusy(w)) cdmStop(); else{cdmFlush();cdmRun(w);}});
    run.classList.add('scr-run');
    bar.appendChild(run);
    u.codeBox.appendChild(bar);
    var ed=scrTextarea({value:p.src,lang:cdmLang,
      label:'How it moves, '+(py?'Python':'JavaScript')+' code',
      hint:py?'def frame(t, o):\n    return dict(x=20 * t)'
        :'function frame(t, o) {\n  return { x: 20 * t };\n}',
      keep:function(v){
        var on=cdmFind(w);
        on.forEach(function(o){o.p.src=v;});
        return on.length>0;
      },
      key:function(ev,box){cdmKey(ev,box,function(){cdmRun(w);});}});
    u.ta=ed.querySelector('.scr-ta');
    u.ta.__cdmFor=mine;
    u.codeBox.appendChild(ed);
    var out=mmdEl('div','scr-out');
    out.setAttribute('role','status');
    u.codeBox.appendChild(out);
    var ref=mmdEl('p','cdm-ref');
    ref.innerHTML='<code>frame(t, o)</code> says where the object is as '
      +'<code>t</code> goes from 0 to 1. Return any of <code>x</code> and '
      +'<code>y</code> (percent of the slide, from its own place), '
      +'<code>turn</code> (degrees), <code>scale</code>, '
      +'<code>scaleX</code>, <code>scaleY</code> and <code>opacity</code>. '
      +'<code>o</code> has its box (<code>x y w h</code>), '
      +'<code>time</code> and <code>dur</code> in seconds, and '
      +'<code>aspect</code>, the slide\u2019s width over its height. When '
      +'several move together, this is number <code>i</code> of '
      +'<code>n</code>, counted from the left, and <code>all</code> has every '
      +'one\u2019s box. A value at the top with a comment such as <code>'
      +(py?'# 5 to 80, how high':'// 5 to 80, how high')
      +'</code> is a slider above.';
    u.codeBox.appendChild(ref);
  }
  function cdmBusy(w){
    var J=cdmJob;
    return !!(J&&J.busy&&String(J.w.on)===String(w.on));
  }
  /* the language, as two chips */
  function cdmLangs(body,set){
    var lg=mmdEl('div','cdm-lang');
    lg.setAttribute('role','group');lg.setAttribute('aria-label','Language');
    [['javascript','JavaScript'],['python','Python']].forEach(function(l){
      cfgChip(lg,'',l[1],cdmLang===l[0],l[0]==='python'
        ?'Python is downloaded the first time it runs (about 7 MB)':'',
        function(){set(l[0]);});});
    body.appendChild(lg);
  }
  function cdmKey(e,ta,go,flush){
    flush=flush||cdmFlush;
    var mod=e.ctrlKey||e.metaKey;
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();ta.blur();return;}
    if(mod&&!e.altKey&&(e.key==='s'||e.key==='S')){
      e.preventDefault();e.stopPropagation();flush();
      var sb=$('#dc-save'); if(sb) sb.click();
      return;
    }
    keysHeld(e);
    if(e.key==='Enter'&&(e.shiftKey||mod)&&!e.altKey){
      e.preventDefault();flush();go();return;}
    scrTypeKey(e,ta,cdmLang);
  }
  /* What the last run said, when it was this object's: under its code, or
     under the sliders while the code is folded away and it went wrong */
  function cdmPaintOut(){
    var t=mopSel(),u=cdmUI,J=cdmJob;
    if(chcOn||!cdmSel(t)||!u||!u.bad) return;
    if(J&&String(J.w.on)!==String(cdmFor(t).on)) J=null;
    u.bad.hidden=!J||cdmCode||(J.busy?J.lang!=='python':J.ok);
    u.bad.textContent=J&&J.t||'';
    u.bad.classList.toggle('busy',!!J&&J.busy);
    cdmShow(J&&(J.look&&(J.busy||J.ok))?null:J);
  }
  /* a run {busy, ok, t} in the pane, or null for none */
  function cdmShow(J){
    var body=$('#cdmpane-body'),out=body&&body.querySelector('.scr-out');
    if(!out) return;
    var run=body.querySelector('.scr-run'),busy=!!J&&J.busy;
    if(run){
      run.innerHTML=bic(busy?'stop':'play')+' '+(busy?'Stop':'Run');
      run.classList.toggle('busy',busy);
    }
    out.hidden=!J;
    out.className='scr-out'+(busy?' busy':(J&&!J.ok?' bad':''));
    out.innerHTML='';
    if(!J) return;
    out.appendChild(mmdEl('pre','scr-out-tx',J.t));
  }

  /* ---- Played on the slide ----
     Everything that makes the move goes through it from `k`, 0 to 1 of the
     way; with `hold`, it stands there. One that goes on until the slide
     ends goes on until it is stopped. */
  function cdmPlay(k,hold){
    var t=mopSel(),had=cdmSel(t),layer=stage&&stage.querySelector('.annot-layer');
    mopPreviewStop();
    if(!had||!layer) return;
    var asp=mopAsp(t.s),W=layer.clientWidth,H=layer.clientHeight,once=1,end=0,
      runs=[];
    cdmFind(cdmFor(t)).slice(0,60).forEach(function(o){
      /* one alone is played from how the object is edited */
      var first=animPaths(o.a)[0],m=mopSpec(o.p,asp,[0,0],
        mopTrBase(o.a,first?first.j:o.j));
      once=Math.max(once,m.w+m.d*(m.b?2:1));
      end=Math.max(end,mopLen(m));
      $$('.an-item[data-idx="'+o.i+'"],.an-arrow-line[data-idx="'+o.i+'"]',
        layer).forEach(function(el){runs.push({el:el,m:m});});
    });
    runs.forEach(function(r){
      try{
        r.an=mopMove(r.el,r.m,W,H,0);
        r.an.effect.updateTiming({fill:'both'});
        if(hold) r.an.pause();
        r.an.currentTime=k*once;
        r.el.classList.add('mop-going');
        mopRuns.push(r);
      }catch(e){}
    });
    if(!mopRuns.length) return;
    mopRuns.once=once;mopRuns.hold=!!hold;
    if(!hold&&isFinite(end))
      mopRunT=setTimeout(mopPreviewStop,end-k*once+700);
    cdmTick();
  }
  function cdmMoving(){return mopRuns.length>0&&!mopRuns.hold;}
  /* the clock and its slider, while it moves */
  var cdmTicking=false;
  function cdmTick(){
    if(cdmTicking) return;
    cdmTicking=true;
    requestAnimationFrame(function turn(){
      cdmClock();
      if(cdmUI&&cdmUI.time&&cdmMoving()) requestAnimationFrame(turn);
      else cdmTicking=false;
    });
  }
  function cdmClock(){
    var u=cdmUI; if(!u||!u.time||!u.p) return;
    var o=mopOpt(u.p),r=mopRuns[0],go=cdmMoving(),
      once=r&&mopRuns.once||(o.dl+o.dur*(o.back?2:1))*1000,at=0;
    if(r) try{at=+r.an.currentTime||0;}catch(e){}
    var k=at/once;
    if(k>1) k=o.rep===1?1:k%1;
    if(document.activeElement!==u.time||go) u.time.value=k;
    u.time.setAttribute('aria-valuetext',(k*once/1000).toFixed(1)+' seconds');
    u.secs.textContent=(k*once/1000).toFixed(1)+' of '
      +(+(once/1000).toFixed(1))+' s';
    if(u.playing!==go){
      u.playing=go;
      u.play.innerHTML=bic(go?'stop':'play')+' '+(go?'Stop':'Play');
    }
  }
  function cdmBoot(){
    var b=$('#anim-code'),c=$('#cdmpane-close');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var p=cdmPane();
      if(p&&!p.hidden&&!chcOn) cdmClose(); else cdmOpen();
    });
    if(c) c.addEventListener('click',cdmClose);
  }
