/* 48o-film-pane.js: an animated drawing's pane: played, changed, written.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An animated drawing's pane ----
     Beside the slide while a drawing is selected: played through and
     stopped at a moment, a slider for each value its code offers (48k), how
     it plays in the show, and the code itself, folded away until asked for.

     A slider runs the code as it moves, in JavaScript, and what is on the
     slide follows; let go, it is run in full and kept, as one step of undo.
     Python is slower, and runs when the slider is let go. One that is on
     the slide itself (48t) comes here too, whether or not the pane is
     open. */
  var fpnUI=null,         /* what the pane is showing: {oid, ...its parts} */
    fpnDraft=null,        /* the code while a slider is moved: {oid, src} */
    fpnCode=false,        /* its code is open */
    fpnJob=null,          /* the run going on, {oid, a, s, set, keep} */
    fpnNext=null,         /* and the one after it: the latest asked for */
    fpnSaid=null;         /* what the last run said, {oid, ok, busy, t} */
  function fpnShown(){var p=$('#flmpane');return !!p&&!p.hidden;}
  /* the drawing that is selected */
  function fpnSel(){
    if(mode!=='edit'||!pres||typeof selAnnot!=='number') return null;
    var s=pres.slides[cur],a=s&&(s.annots||[])[selAnnot];
    if(!isFilm(a)) return null;
    if(!a.oid) ensureOids(s);
    return {s:s,i:selAnnot,a:a,f:a.film};
  }
  /* open it: `play`, and it plays; `code`, with its code */
  function fpnOpen(play,code){
    if(code) fpnCode=true;
    paneShow('flmpane');
    fpnRender(true);
    if(play) fpnPlay(0);
  }
  function fpnClose(){
    if(!fpnShown()) return;
    fpnFlush();
    paneHide('flmpane');
    fpnRender();
  }
  /* what has been typed and not yet kept */
  function fpnFlush(){
    var ta=$('#flmpane .scr-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
  }
  /* after every change of selection, and every undo */
  function fpnSync(){if(fpnUI||fpnShown()) fpnRender();}
  function fpnRender(force){
    var pane=$('#flmpane'),body=$('#flmpane-body');
    if(!pane||!body) return;
    if(pane.hidden){fpnUI=null;flmTryStop();return;}
    var t=fpnSel();
    if(!t){
      flmTryStop();
      if(fpnUI&&!fpnUI.oid&&!force) return;
      fpnUI={oid:''};
      pane.classList.remove('code');
      body.innerHTML='';
      body.appendChild(mmdEl('p','scr-note','Select an animated drawing on '
        +'the slide to play it and change it, or add one.'));
      var add=scrBtn('drawing','Add a drawing','Pick an animated drawing',
        function(){fpkOpen();});
      add.disabled=!pres||!pres.slides[cur];
      body.appendChild(add);
      return;
    }
    if(!fpnUI||fpnUI.oid!==t.a.oid||fpnUI.lang!==t.f.lang||force){
      if(flmTry&&flmTry.oid!==t.a.oid) flmTryStop();
      fpnBuild(body,t);
    }
    fpnFill(t);
  }

  /* ---- Built once for a drawing ---- */
  function fpnHead(host,words){
    var h=mmdEl('div','cdm-h',words);
    host.appendChild(h);
    return h;
  }
  function fpnBuild(body,t){
    var u=fpnUI={oid:t.a.oid,lang:t.f.lang};
    body.innerHTML='';
    /* its name, and another in its place */
    var top=mmdEl('div','fpn-top');
    u.name=mmdEl('span','fpn-name');
    top.appendChild(u.name);
    top.appendChild(scrBtn('swap','Change\u2026','Pick another drawing',function(){
        var x=fpnSel();
        if(x) fpkOpen({over:x.a});}));
    body.appendChild(top);
    /* played, and stopped at a moment */
    var pl=mmdEl('div','fpn-play');
    u.play=scrBtn('play','Play','Play the drawing on the slide',function(){
      if(fpnMoving()) fpnPause(); else fpnPlay();});
    u.play.classList.add('fpn-go');
    u.time=mmdEl('input','fpn-time');
    u.time.type='range';u.time.min=0;u.time.max=1;u.time.step=0.001;
    u.time.setAttribute('aria-label','Moment');
    u.time.addEventListener('input',function(){fpnAt(+u.time.value);});
    u.secs=mmdEl('span','fpn-secs');
    pl.appendChild(u.play);pl.appendChild(u.time);pl.appendChild(u.secs);
    body.appendChild(pl);
    u.still=scrBtn('image','Use this moment as the picture','Show this in thumbnails, PDFs and on paper',fpnStill);
    body.appendChild(u.still);
    /* what of it can be changed */
    u.knobsH=fpnHead(body,'Settings');
    u.knobs=mmdEl('div','kn-rows');
    body.appendChild(u.knobs);
    u.bad=mmdEl('p','fpn-bad');
    body.appendChild(u.bad);
    /* ...and which of it from the slide itself (48t) */
    u.sl=mmdEl('div','fpn-sl');
    fpnHead(u.sl,'Sliders on the slide');
    u.slRows=mmdEl('div','kn-rows');
    u.sl.appendChild(u.slRows);
    u.sl.appendChild(mmdEl('p','scr-note','Settings ticked here can be '
      +'changed while presenting'));
    body.appendChild(u.sl);
    u.shape=mmdEl('div','fpn-shape');
    u.shape.appendChild(mmdEl('p','scr-note','The box has another shape now, '
      +'and the drawing is stretched to it.'));
    u.shape.appendChild(scrBtn('reload','Redraw to fit','Draw again at the '
      +'box’s shape',function(){
        var x=fpnSel();
        if(x) fpnRun(x,{},true);}));
    body.appendChild(u.shape);
    /* how it plays */
    fpnHead(body,'Timing');
    var how=mmdEl('div','kn-rows');
    body.appendChild(how);
    u.dur=knobRow(how,{name:'dur',kind:'number',label:'Seconds',lo:1,
      hi:Math.max(30,flmOpt(t.f).dur),step:0.5,value:flmOpt(t.f).dur},fpnDur);
    u.rep=fpnPick(how,'Plays',[['0','Over and over'],['1','Once'],['2','Twice'],
      ['3','3 times'],['5','5 times'],['10','10 times']],function(v){
        fpnSet('rep',+v);});
    u.back=knobRow(how,{name:'back',kind:'tick',label:'There and back',
      value:!!t.f.back},function(v){fpnSet('back',v?1:0);});
    u.hold=fpnPick(how,'Starts',[['0','When the drawing appears'],['1','On a click']],
      function(v){fpnSet('hold',+v);});
    u.stops=mmdEl('p','scr-note');
    body.appendChild(u.stops);
    var acts=mmdEl('div','scr-acts');
    u.full=scrBtn('expand','Fill the slide','Put the drawing behind everything '
      +'on the slide',fpnFull);
    acts.appendChild(u.full);
    acts.appendChild(scrBtn('download','Save as GIF','Save a moving picture to use elsewhere',function(){
        var x=fpnSel();
        if(x) flmGifSave(x.a,x.s);}));
    body.appendChild(acts);
    /* its code */
    u.fold=mmdEl('button','fpn-fold');
    u.fold.innerHTML='<span class="fpn-chev" aria-hidden="true"></span>'
      +'<span>Its code</span>';
    u.fold.addEventListener('click',function(){
      fpnCode=!fpnCode;
      if(!fpnCode) fpnFlush();
      fpnFold();
      if(fpnCode) u.fold.scrollIntoView();
    });
    body.appendChild(u.fold);
    u.code=mmdEl('div','fpn-code');
    body.appendChild(u.code);
    fpnFold();
  }
  /* a row with a list to pick from; hands back what shows another value */
  function fpnPick(host,label,opts,fn){
    var row=mmdEl('div','kn-row'),id='kn'+(++knobRow.n),
      lab=mmdEl('label','kn-lab',label),el=mmdEl('select','kn-sel');
    lab.htmlFor=el.id=id;
    opts.forEach(function(o){
      var x=mmdEl('option','',o[1]);x.value=o[0];el.appendChild(x);});
    el.addEventListener('change',function(){fn(el.value);});
    row.appendChild(lab);row.appendChild(el);host.appendChild(row);
    return function(v,words){
      v=String(v);
      if(!opts.some(function(o){return o[0]===v;})){
        var x=el.querySelector('option[data-own]')||mmdEl('option');
        x.setAttribute('data-own','1');
        x.value=v;x.textContent=words||v+' times';el.appendChild(x);}
      el.value=v;
    };
  }

  /* ---- Its code ---- */
  function fpnFold(){
    var u=fpnUI,t=fpnSel(),pane=$('#flmpane');
    u.fold.setAttribute('aria-expanded',String(fpnCode));
    u.code.hidden=!fpnCode;
    if(pane.classList.contains('code')!==fpnCode){
      pane.classList.toggle('code',fpnCode);
      syncPaneDock();
    }
    if(!fpnCode||!t){u.code.innerHTML='';u.ta=null;return;}
    if(u.ta) return;
    u.code.innerHTML='';
    var bar=mmdEl('div','scr-acts');
    u.langs=mmdEl('div','cdm-lang');
    u.langs.setAttribute('role','group');
    u.langs.setAttribute('aria-label','Language');
    [['javascript','JavaScript'],['python','Python']].forEach(function(l){
      cfgChip(u.langs,'',l[1],t.f.lang===l[0],l[0]==='python'
          ?'Downloads Python the first time (about 7 MB)':'',
        function(){fpnLang(l[0]);});});
    bar.appendChild(u.langs);
    bar.appendChild(mmdEl('span','deck-spring'));
    u.reset=scrBtn('reset','Put the code back','Go back to the original code',fpnReset);
    bar.appendChild(u.reset);
    u.run=scrBtn('play','Run','Run the code (Shift+Enter)',function(){
      if(fpnJob){fpnNext=null;fpnJob.run.stop();return;}
      fpnRunCode();});
    u.run.classList.add('scr-run');
    bar.appendChild(u.run);
    u.code.appendChild(bar);
    var ed=scrTextarea({value:t.f.src,lang:t.f.lang,
      label:'The drawing\u2019s code, '+(t.f.lang==='python'?'Python'
        :'JavaScript'),
      hint:t.f.lang==='python'?'def draw(t, o):\n    circle(0, 0, 3 * t)'
        :'function draw(t, o) {\n  circle(0, 0, 3 * t);\n}',
      keep:function(v){
        var x=fpnSel();
        if(!x||x.a.oid!==u.oid) return false;
        x.f.src=v;
        fpnFill(x);
        return true;
      },
      key:function(e,ta){cdmLang=t.f.lang;cdmKey(e,ta,fpnRunCode,fpnFlush);}});
    u.ta=ed.querySelector('.scr-ta');
    u.code.appendChild(ed);
    u.out=mmdEl('div','scr-out');u.out.setAttribute('role','status');
    u.code.appendChild(u.out);
    fpnWords(u.code,t.f.lang,u.ta);
    fpnSay();
  }
  /* what it can draw with: pressed, one is typed where the caret is */
  function fpnWords(host,lang,ta){
    var d=mmdEl('details','fpn-words'),sm=mmdEl('summary','',
      'What the code can draw with');
    d.appendChild(sm);
    var p=mmdEl('p','cdm-ref');
    p.innerHTML='<code>draw(t, o)</code> draws one moment: <code>t</code> '
      +'goes from 0 at the start to 1 at the end. <code>o</code> has '
      +'<code>time</code> and <code>dur</code> in seconds, and '
      +'<code>aspect</code>, the box\u2019s width over its height. A value '
      +'at the top with a comment such as <code>'
      +(lang==='python'?'# 1 to 9, dots':'// 1 to 9, dots')
      +'</code> is a slider above.';
    d.appendChild(p);
    var g=mmdEl('div','fpn-ref');
    FLM_WORDS.forEach(function(w){
      var c=w[lang==='python'?1:0],b=mmdEl('button','fpn-word',c);
      b.title='Put this where you are typing';
      /* the caret stays where it was */
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){
        ta.focus();
        document.execCommand('insertText',false,c);});
      g.appendChild(b);g.appendChild(mmdEl('span','',w[2]));
    });
    d.appendChild(g);
    host.appendChild(d);
  }
  /* the other language. A drawing of the gallery is written in both, its
     sliders where they are; anything else stays as it was typed. */
  function fpnLang(lang){
    fpnFlush();
    var t=fpnSel();
    if(!t||t.f.lang===lang) return;
    var e=flmEgOf(t.f),
      src=e&&knobsCarry(t.f.src,t.f.lang,flmEgSrc(e,lang),lang);
    histSettle();
    if(e&&Array.isArray(t.a.sliders))
      t.a.sliders=sldRename(t.a.sliders,t.f.src,t.f.lang,src,lang);
    t.f.lang=cdmLang=lang;
    if(e) t.f.src=src;
    markDirty();
    fpnSaid=e?null:{oid:t.a.oid,ok:false,t:'The code is as it was typed. '
      +'Write it in '+(lang==='python'?'Python':'JavaScript')+', then Run.'};
    fpnRender(true);
  }
  function fpnReset(){
    var t=fpnSel(),e=t&&flmEg(t.f.eg);
    if(!e) return;
    fpnFlush();
    histSettle();
    fpnRun(t,{src:flmEgSrc(e,t.f.lang)},true);
  }
  function fpnRunCode(){
    fpnFlush();
    var t=fpnSel();
    if(t) fpnRun(t,{},true);
  }

  /* ---- Shown as it is ---- */
  function fpnFill(t){
    var u=fpnUI,f=t.f,o=flmOpt(f),e=flmEg(f.eg),
      D=fpnDraft&&fpnDraft.oid===t.a.oid?fpnDraft.src:null,src=D==null?f.src:D;
    u.name.textContent=flmCalled(t.a);
    /* what plays is what is kept, unless a slider is being moved */
    if(flmTry&&flmTry.oid===t.a.oid&&D==null&&flmTry.d!==f.d+'|'+f.pal){
      flmTry.m=fpnFilm(t);flmTry.d=f.d+'|'+f.pal;
      flmTryShow();
    } else if(flmTry&&flmTry.oid===t.a.oid&&D==null){
      flmTry.m.dur=o.dur;flmTry.m.rep=o.rep;flmTry.m.back=o.back;
    }
    var ks=knobRows(u.knobs,src,f.lang,fpnKnob);
    u.knobsH.hidden=u.knobs.hidden=!ks.length;
    u.sl.hidden=isLogbook()||!sldTicks(u.slRows,t.a);
    if(!u.durAt) u.dur(o.dur);
    u.rep(o.rep);u.back(!!o.back);u.hold(f.hold?1:0);
    var own=(Array.isArray(f.stops)?f.stops:[]).filter(function(v){
      return v>0;}).length;
    u.stops.hidden=!own;
    u.stops.textContent='It stops '+(own===1?'once':own+' times')+' on the '
      +'way, and goes on at the next click.';
    u.shape.hidden=Math.abs(flmAspect(t.a,t.s)*o.h/10000-1)<0.03;
    var pg=pageOf(t.s);
    u.full.hidden=isLogbook()||isStarboard()
      ||t.a.w>=99.5&&t.a.h>=99.5&&pg.aw>0;
    if(u.ta){
      if(document.activeElement!==u.ta&&u.ta.value!==f.src){
        /* undone, or a slider: the words follow */
        fpnCodeAgain(t);
        return;
      }
      u.reset.hidden=!e||!!flmEgOf(f);
    }
    fpnClock();
    fpnSay();
  }
  function fpnCodeAgain(t){
    fpnUI.ta=null;
    fpnFold();
    fpnFill(t);
  }
  /* what a run said: in the code's box, or under the sliders while the
     code is folded away and something went wrong */
  function fpnSay(){
    var u=fpnUI;
    if(!u||!u.oid) return;
    var S=fpnSaid&&fpnSaid.oid===u.oid?fpnSaid:null,busy=!!(S&&S.busy);
    u.bad.hidden=!S||(busy?!S.t||S.quick:S.ok)||fpnCode;
    u.bad.textContent=S&&S.t||'';
    u.bad.classList.toggle('busy',busy);
    if(!u.ta) return;
    u.run.innerHTML=bic(busy&&!S.quick?'stop':'play')+' '
      +(busy&&!S.quick?'Stop':'Run');
    u.run.classList.toggle('busy',busy&&!S.quick);
    u.out.hidden=!S||!S.t||!!S.quick;
    u.out.className='scr-out'+(busy?' busy':S&&!S.ok?' bad':'');
    u.out.innerHTML='';
    if(S&&S.t) u.out.appendChild(mmdEl('pre','scr-out-tx',S.t));
    if(fpnCode&&S&&S.t&&!busy&&!S.seen){
      S.seen=1;
      u.out.scrollIntoView({block:'nearest'});
    }
  }

  /* ---- Played on the slide ---- */
  function fpnFilm(t){return flmPlays(t.f,t.s);}
  function fpnMoving(){
    var T=flmTry,r=T&&T.run;
    return !!(r&&T.m&&r.at==null&&!flmShow().where(T.m,r,performance.now()).over);
  }
  /* where it stands now, 0 to 1 */
  function fpnK(t){
    var T=flmTry;
    return T&&T.m&&T.oid===t.a.oid
      ?flmShow().where(T.m,T.run,performance.now()).k:flmOpt(t.f).still;
  }
  function fpnTake(t){
    if(!flmTry||flmTry.oid!==t.a.oid){
      flmTryStop();
      flmTry={oid:t.a.oid,m:fpnFilm(t),d:t.f.d+'|'+t.f.pal,run:null};
    }
    return !!flmTry.m;
  }
  /* from where it stands, or from `k` */
  function fpnPlay(k){
    var t=fpnSel();
    if(!t) return;
    if(k==null) k=flmTry&&flmTry.oid===t.a.oid?fpnK(t):0;
    if(!fpnTake(t)) return;
    if(k>=0.999) k=0;
    flmTry.run={part:-1,t0:performance.now()-k*flmTry.m.dur*1000};
    flmTryShow();
    fpnTick();
  }
  function fpnPause(){
    var t=fpnSel();
    if(t) fpnAt(fpnK(t));
  }
  function fpnAt(k){
    var t=fpnSel();
    if(!t||!fpnTake(t)) return;
    flmTry.run={part:-1,t0:0,at:k};
    flmTryShow();
    fpnClock();
  }
  /* the clock and its slider, while it moves */
  var fpnTicking=false;
  function fpnTick(){
    if(fpnTicking) return;
    fpnTicking=true;
    requestAnimationFrame(function turn(){
      fpnClock();
      if(fpnShown()&&fpnMoving()) requestAnimationFrame(turn);
      else {fpnTicking=false;fpnClock();}
    });
  }
  function fpnClock(){
    var t=fpnSel(),u=fpnUI;
    if(!t||!u||u.oid!==t.a.oid) return;
    var k=fpnK(t),d=flmTry&&flmTry.oid===u.oid&&flmTry.m?flmTry.m.dur
      :flmOpt(t.f).dur,go=fpnMoving();
    if(document.activeElement!==u.time||go) u.time.value=k;
    u.time.setAttribute('aria-valuetext',(k*d).toFixed(1)+' seconds');
    u.secs.textContent=(k*d).toFixed(1)+' of '+(+d.toFixed(1))+' s';
    if(u.playing!==go){
      u.playing=go;
      u.play.innerHTML=bic(go?'pause':'play')+' '+(go?'Pause':'Play');
    }
    u.still.disabled=Math.abs(k-flmOpt(t.f).still)<0.0015;
  }
  function fpnStill(){
    var t=fpnSel();
    if(!t) return;
    var k=fpnK(t);
    fpnAt(k);
    histSettle();
    t.f.still=+k.toFixed(4);
    flmDrawStill(t.a,t.s);
    fpnKept(t);
    toast('Picture set to this moment');
  }

  /* ---- Changed ---- */
  /* something of it was changed and is to be kept */
  function fpnKept(t){
    markDirty();
    renderSlide();
    if(typeof renderFilm==='function') renderFilm();
    if(fpnSel()&&fpnSel().a===t.a) fpnFill(fpnSel());
  }
  /* how it plays: nothing to run */
  function fpnSet(k,v){
    var t=fpnSel();
    if(!t) return;
    histSettle();
    if(v||k==='rep') t.f[k]=v; else delete t.f[k];
    fpnKept(t);
    if(k!=='hold') fpnPlay(0);
  }
  function fpnDur(v,done){
    var t=fpnSel();
    if(!t) return;
    fpnUI.durAt=done?0:v;
    if(!done){
      if(flmTry&&flmTry.oid===t.a.oid&&flmTry.m){
        var k=fpnK(t);
        flmTry.m.dur=v;
        if(flmTry.run.at==null) flmTry.run={part:-1,
          t0:performance.now()-k*v*1000};
      }
      fpnClock();
      return;
    }
    if(v===flmOpt(t.f).dur) return;
    histSettle();
    fpnRun(t,{dur:v},true);
  }
  /* a slider of its own */
  function fpnKnob(name,v,done){
    var t=fpnSel();
    if(!t) return;
    if(!fpnDraft||fpnDraft.oid!==t.a.oid){
      histSettle();fpnDraft={oid:t.a.oid,src:t.f.src};}
    fpnDraft.src=knobSet(fpnDraft.src,t.f.lang,name,v);
    sldShow(t.a);
    if(done&&fpnDraft.src===t.f.src&&!fpnJob){fpnDraft=null;return;}
    if(done||t.f.lang!=='python') fpnRun(t,{src:fpnDraft.src},done);
  }
  function fpnFull(){
    var t=fpnSel();
    if(!t) return;
    if(lockedAll(t.a)||pinned(t.a)){toast('The drawing is locked. Unlock it first');
      return;}
    var s=t.s,a=t.a;
    histSettle();
    ['anch','win','crop','rot','stretch'].forEach(function(k){delete a[k];});
    a.x=0;a.y=0;a.w=100;a.h=100;
    fpnRun(t,{},true,function(){
      var was=s.annots,i=was.indexOf(a);
      if(i<1) return;
      s.annots=zOrder(was,[i],false,false);
      retieAfter(s,was);
      selSet=[0];selAnnot=0;
    });
  }

  /* ---- Run ----
     One at a time, and the latest asked for next, so a slider that is
     dragged is never behind by more than one. `set` is what of the film is
     other than it is; `keep`, and the answer is kept; `then` is done with
     the picture before it is. */
  function fpnRun(t,set,keep,then){
    /* one that is to be kept is not lost to one that is only a look */
    if(fpnNext&&fpnNext.keep&&fpnNext.oid===t.a.oid){
      var w=fpnNext;
      Object.keys(w.set).forEach(function(k){
        if(set[k]===undefined) set[k]=w.set[k];});
      keep=true;then=then||w.then;
    }
    fpnNext={oid:t.a.oid,s:t.s,set:set,keep:keep,then:then};
    if(!fpnJob) fpnStep();
  }
  /* the drawing a run is of, if it is still there: an undo has put another
     object in its place */
  function fpnOf(J){
    var i=pres?pres.slides.indexOf(J.s):-1,s=i>=0?J.s:pres&&pres.slides[cur],
      a=((s&&s.annots)||[]).filter(function(x){return x&&x.oid===J.oid;})[0];
    return a&&isFilm(a)?{s:s,a:a,f:a.film}:null;
  }
  function fpnStep(){
    var J=fpnJob=fpnNext,t;
    fpnNext=null;
    if(!J) return;
    t=fpnOf(J);
    if(!t){fpnJob=null;fpnStep();return;}
    var f=t.f,dur=J.set.dur||flmOpt(f).dur,src=J.set.src;
    if(src==null) src=f.src;
    J.src=src;
    J.run=flmRun({lang:f.lang,src:src,dur:dur,aspect:flmAspect(t.a,t.s),
      count:J.keep?0:flmLook(dur)},
      function(words){
        if(fpnJob!==J) return;
        fpnSaid={oid:J.oid,busy:true,quick:!J.keep,t:words};
        fpnSay();
      });
    fpnSaid={oid:J.oid,busy:true,quick:!J.keep,
      t:f.lang==='python'?'Starting Python\u2026':'Drawing\u2026'};
    fpnSay();
    J.run.done.then(function(r){fpnGot(J,r);},function(e){
      fpnGot(J,{raw:null,said:String(e&&e.message||e)});});
  }
  function fpnGot(J,r){
    fpnJob=null;
    var t=fpnOf(J),here=fpnSel(),sel=!!here&&here.a.oid===J.oid,
      on=sel&&!!fpnUI&&fpnUI.oid===J.oid,
      draft=!!fpnDraft&&fpnDraft.oid===J.oid;
    if(t&&J.keep){
      var big=false,was=t.f.src;
      if(r.raw){
        if(J.then) J.then();
        big=!flmPut(t.a,r.raw,J.set,t.s);
        if(big) flmTooBig();
      } else if(J.set.src!=null) t.f.src=J.set.src;
      if(draft&&!fpnNext) fpnDraft=null;
      if(r.raw&&!big||t.f.src!==was){
        markDirty();
        if(t.s===pres.slides[cur]) renderSlide();
        if(typeof renderFilm==='function') renderFilm();
      }
    } else if(t&&sel&&r.raw&&draft){
      /* a slider on its way: what it would be */
      if(fpnTake(t)&&flmTry.m){
        var m=flmTry.m;
        flmTry.m={F:r.raw.f,s:r.raw.s,h:r.raw.h,dur:m.dur,rep:m.rep,
          back:m.back,stops:[],still:m.still,
          pal:flmKit().inks(r.raw.s,flmPal(t.s))};
        flmTry.d='';
        if(!flmTry.run) flmTry.run={part:-1,t0:0,at:m.still};
        flmTryShow();
      }
    }
    if(!r.stopped||!fpnNext) fpnSaid={oid:J.oid,ok:!!r.raw,quick:false,
      t:r.said||(r.raw?'Done. What it drew is kept with the presentation, '
        +'so showing it runs no code.':'')};
    if(!J.keep&&r.raw) fpnSaid.t='';
    if(on&&fpnSel()) fpnFill(fpnSel());
    if(on&&J.keep&&r.raw&&!J.set.src&&!J.set.dur) fpnPlay(0);
    /* with no pane open what is on the slide is the picture again */
    if(!on&&J.keep&&!fpnNext&&!fpnShown()) flmTryStop();
    fpnStep();
  }

  /* ---- Doors ----
     The Insert and Animation tabs' tiles, the Object tab's button, a
     double-click. */
  function filmBoot(){
    ['#et-film','#anim-film'].forEach(function(id){
      var b=$(id);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();fpkOpen();});
    });
    var f=$('#fmt-film'),c=$('#flmpane-close');
    if(f) f.addEventListener('click',function(e){
      e.stopPropagation();
      if(fpnShown()) fpnClose(); else fpnOpen(true);});
    if(c) c.addEventListener('click',fpnClose);
    stage.addEventListener('dblclick',function(e){
      if(mode!=='edit'||tool!=='select'||cropMode) return;
      var t=e.target,el=t&&t.closest&&t.closest('.an-item.an-image[data-idx]');
      if(!el||t.closest('.an-resize,.an-rotate,.an-rotz')) return;
      if(flmEdit(+el.getAttribute('data-idx'))){
        e.preventDefault();e.stopPropagation();
      }
    });
  }
  function flmCalled(a){
    var e=flmEg(a.film.eg);
    return a.name||(e?e[1]:'Animated drawing');
  }
  /* in the Animation panel: what it is, and the way to its own pane */
  function cfgFilm(host,a){
    if(!isFilm(a)) return;
    var o=flmOpt(a.film),row,b;
    cfgHead(host,'animated drawing');
    cfgNote(host,flmCalled(a)+'. '+(+o.dur.toFixed(1))+' second'
      +(o.dur===1?'':'s')+(o.rep===1?', once'
        :o.rep?', '+o.rep+' times':', again and again')+'.');
    row=cfgRow(host,'cfg-acts');
    b=row.appendChild(mmdEl('button','anim-mini','Play and change'));
    b.type='button';b.title='Change this drawing';
    b.addEventListener('click',function(e){
      e.stopPropagation();flmEdit(selAnnot);});
  }
  /* double-click, Enter, F2, the right-click menu */
  function flmEdit(i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!isFilm(a)||lockedAll(a)) return false;
    if(selAnnot!==i){
      var l=stage.querySelector('.annot-layer');
      if(l) selectAnnot(l,i);
    }
    fpnOpen(true);
    return true;
  }
