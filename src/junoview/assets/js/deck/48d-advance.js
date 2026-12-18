/* 48d-advance.js: slides that move on by themselves, and a show that runs
   by itself.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Timed advance, and a show that runs by itself ----
     A slide (Animation > Slide timing) can move on by itself a number of
     seconds after its last click (`adv`), take each of its clicks by
     itself that many seconds after the one before (`advb`), and ignore
     mouse presses (`advc`, as PowerPoint's On Mouse Click unticked; keys
     still advance). An object's own After previous is asked first.
     A show can run by itself (Present > Run by itself, `pres.auto`):
     every slide moves on after the show's time (`s`, ten seconds by
     default) unless it sets its own, with `b` between clicks (three
     seconds), and the last slide is followed by the first. Any key, press
     or pointer movement from someone at the screen takes over: the times
     stop, input does what it normally does, and twenty seconds after they
     stop the show runs by itself again. Nothing is drawn on the slide to
     say this: the presenter window counts down, and the Talk panel says
     whether the times are running (S).

     There is still one timer (50 autoArm): a slide's time is the last of
     its waits. This file holds what the timer waits for (advWait), what
     holds it (advHeld) and what it must not talk over (advBusy). */
  /* seconds as they are kept: tenths, up to an hour; 0 for none. normPres
     calls the two of these as the file is read, so they use no `var` */
  function advSec(v){
    v=+v;
    if(!isFinite(v)||!(v>0)) return 0;
    return Math.max(0.1,Math.min(3600,Math.round(v*10)/10));
  }
  function advAutoNorm(a){
    if(!a||typeof a!=='object'||Array.isArray(a)) return null;
    var o={};
    if(a.on) o.on=1;
    if(advSec(a.s)) o.s=advSec(a.s);
    if(advSec(a.b)) o.b=advSec(a.b);
    return Object.keys(o).length?o:null;
  }
  var ADV_S=10,ADV_B=3,ADV_HOLD=20000;
  /* the Talk panel's answer for this show, over the deck's; null is the
     deck's */
  var advTalk=null;
  /* what the one timer is waiting for: {run, left, due}; stopped by S, or
     by somebody at the screen */
  var advNow=null,advStopped=false,advHands=false,advHandsT=0,advPt=null,
    advFresh=false;
  function advLoops(){
    return advTalk!=null?advTalk:!!(pres&&pres.auto&&pres.auto.on);}
  function advAutoS(){return advSec(pres&&pres.auto&&pres.auto.s)||ADV_S;}
  function advAutoB(){return advSec(pres&&pres.auto&&pres.auto.b)||ADV_B;}
  /* the seconds the step after `stop` clicks waits, 0 for a click of
     yours: a build's own wait, the slide's, the show's. `loops`: whether
     the show runs by itself (an export asks the deck). */
  function advWait(s,stop,loops){
    if(!s) return 0;
    if(loops===undefined) loops=advLoops();
    if(stop<slideStops(s)){
      var v=(typeof autoAfter==='function')?autoAfter(s,stop):0;
      return v||advSec(s.advb)||(loops?advAutoB():0);
    }
    return advSec(s.adv)||(loops?advAutoS():0);
  }
  /* every wait of a slide: [seconds before click 1, ..., before moving on] */
  function advWaits(s,loops){
    var out=[],n=slideStops(s);
    for(var k=0;k<=n;k++) out.push(advWait(s,k,loops));
    return out;
  }
  function advTimed(){
    return advLoops()||(pres.slides||[]).some(function(s){
      return s&&!s.hide&&(advSec(s.adv)||advSec(s.advb));});
  }
  /* ---- the timer, held and let go --------------------------------------- */
  function advHeld(){
    return advStopped||advHands||!!presPauseAt
      ||(typeof talkBlackEl!=='undefined'&&!!talkBlackEl);
  }
  function advGo(run,ms){
    advNow={run:run,left:ms,due:0};
    if(!advHeld()) advStart();
  }
  function advStart(){
    if(!advNow||autoT) return;
    advNow.due=performance.now()+advNow.left;
    autoT=setTimeout(advNow.run,advNow.left);
  }
  function advOff(){advNow=null;}
  /* what holds the timer has changed */
  function advHold(){
    if(advHeld()){
      if(advNow&&autoT){
        clearTimeout(autoT);autoT=null;
        advNow.left=Math.max(50,advNow.due-performance.now());advNow.due=0;
      }
    } else advStart();
    advSync();
  }
  /* not yet: something on the slide is still speaking */
  function advAgain(ms){
    if(!advNow) return;
    advNow.left=ms;
    if(!advHeld()) advStart();
  }
  /* A slide is not advanced from under its narration or a playing clip. A
     recorded narration leads its own slide, a slide with no clicks is
     heard out, and so is a clip that is playing (not one that loops). The
     map of the slides and the spotlight wait for whoever opened them. */
  function advBusy(last){
    if(typeof narrRun!=='undefined'&&narrRun&&narrRun.s===pres.slides[cur]) return true;
    if($('#deck-overview')||spotEl) return true;
    if(!last) return false;
    if(typeof narrAudio!=='undefined'&&narrAudio&&narrAudio.currentSrc
       &&!narrAudio.paused&&!narrAudio.ended) return true;
    var an=(pres.slides[cur]||{}).annots||[];
    return $$('video,audio',stage).some(function(v){
      if(v.paused||v.ended) return false;
      var it=v.closest('.an-item[data-idx]'),a=it&&an[+it.dataset.idx];
      return !(a&&a.loop)&&!v.loop;
    });
  }
  /* a step taken another way -- a figure of a flip book, back a click: a
     timed slide's time starts again. (An After previous alone does not: the
     click just taken back would come again by itself.) */
  function advStepped(){
    var s=pres.slides[cur];
    if(mode==='view'&&s&&(advLoops()||advSec(s.adv)||advSec(s.advb))) autoArm();
  }
  /* what the presenter window says: '' when nothing is timed */
  function advSay(){
    if(mode!=='view'||!advNow) return '';
    var s=pres.slides[cur],last=!s||revealCount>=slideStops(s);
    if(advHeld()) return 'timing paused';
    var left=Math.max(0,Math.ceil((advNow.due-performance.now())/1000));
    return (last?'moves on in ':'next click in ')
      +(left>=60?Math.floor(left/60)+':'+('0'+left%60).slice(-2):left+' s');
  }
  /* ---- somebody at the screen ------------------------------------------- */
  function advHand(e){
    if(mode!=='view'||deckEl.hidden||!advLoops()) return;
    if(e.type==='pointermove'){
      /* a pointer that is where it was has not been moved: the browser says
         so whenever the page under it changes */
      var was=advPt;
      advPt=[e.screenX,e.screenY];
      if(!was||Math.abs(e.screenX-was[0])+Math.abs(e.screenY-was[1])<3) return;
    }
    advTouched();
  }
  function advTouched(){
    if(mode!=='view'||!advLoops()) return;
    var had=advHands;
    advHands=true;
    clearTimeout(advHandsT);
    advHandsT=setTimeout(function(){advHands=false;advHold();},ADV_HOLD);
    if(!had) advHold();
  }
  function advStopToggle(){
    if(!advTimed()) return false;
    advStopped=!advStopped;
    /* the times are wanted now, not when whoever pressed S has gone */
    if(!advStopped){advHands=false;clearTimeout(advHandsT);}
    advHold();
    return true;
  }
  /* ---- the end of the show is its start ---------------------------------- */
  function advLoop(){
    if(mode!=='view'||!advLoops()) return false;
    /* a project's show: back to the first of its files */
    if(typeof folderPlay!=='undefined'&&folderPlay){
      folderPlay.i=-1;
      return folderPlayOn(1)===true;
    }
    var first=nextShown(-1,1);
    if(first<0) return false;
    advFresh=true;
    try{
      if(first!==cur) go(first);
      else {
        /* a show of one slide: the slide again, from its start */
        revealCount=0;
        if(typeof mediaForget==='function') mediaForget();
        renderSlide();
        if(typeof narrSlideChanged==='function') narrSlideChanged();
        presenterSync();autoArm();
      }
    } finally {advFresh=false;}
    return true;
  }
  /* ---- the show starts and ends ------------------------------------------ */
  var advWake=null;
  /* a screen nobody is at must not go dark on its own */
  function advAwake(on){
    if(!on){
      if(advWake){try{advWake.release();}catch(e){}}
      advWake=null;
      return;
    }
    if(advWake||!navigator.wakeLock||document.visibilityState!=='visible') return;
    try{
      navigator.wakeLock.request('screen').then(function(w){
        if(mode!=='view'||!advTimed()){try{w.release();}catch(e){}return;}
        advWake=w;
        w.addEventListener('release',function(){if(advWake===w) advWake=null;});
      },function(){});
    }catch(e){}
  }
  function advShowStart(){
    advTalk=null;advStopped=false;advHands=false;advPt=null;
    clearTimeout(advHandsT);
    setTimeout(autoArm,0);
    if(advTimed()) advAwake(true);
    advSync();
  }
  function advShowStop(){
    autoStop();
    clearTimeout(advHandsT);
    advTalk=null;advStopped=false;advHands=false;advPt=null;
    advAwake(false);
  }
  /* a press of the mouse does not move this slide on -- its clicks it
     still takes */
  function advNoClick(){
    var s=pres.slides[cur];
    return !!(s&&s.advc)&&revealCount>=slideStops(s);
  }
  /* ---- setting it: Animation > Slide timing ------------------------------ */
  function advSet(k,v){
    var s=(pres.slides||[])[cur]; if(!s) return;
    if(v) s[k]=v; else delete s[k];
    markDirty();
    advRibbonSync();
    if(mode==='view') autoArm();
  }
  /* this slide's three answers, on other slides too */
  function advGive(idxs){
    var s=(pres.slides||[])[cur]; if(!s||!idxs.length) return;
    idxs.forEach(function(i){
      var o=pres.slides[i]; if(!o) return;
      ['adv','advb','advc'].forEach(function(k){
        if(s[k]) o[k]=s[k]; else delete o[k];});
    });
    markDirty();advRibbonSync();
    toast((idxs.length===1?'That slide has':idxs.length+' slides have')
      +' this slide\u2019s times. Ctrl+Z undoes the change');
  }
  function advScopeMenu(btn){
    var m=document.createElement('div');
    m.className='sh-menu match-menu';m.id='adv-scope-menu';
    function row(icon,label,fn){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';b.innerHTML=bic(icon)+' ';
      b.appendChild(document.createTextNode(label));
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      m.appendChild(b);
    }
    menuHead(m,'give this slide\u2019s times to');
    row('together','Every slide',function(){advGive(transAllIdxs());});
    sectionRuns().filter(function(r){return r.id;}).forEach(function(r){
      row('film',r.name,function(){
        var ix=[];
        for(var i=r.at;i<r.at+r.n;i++) ix.push(i);
        advGive(ix);
      });
    });
    row('scope','Choose slides',function(){
      transScopeDlg('',{what:'Each of them takes this slide\u2019s times.',
        count:function(n){return n+' slide'+(n===1?'':'s')
          +' will take this slide\u2019s times';},
        give:advGive});
    });
    overlayMount(btn,m);
  }
  function advShow(v){return v?String(v):'';}
  function advRibbonSync(){
    var s=(pres&&pres.slides||[])[cur];
    var a=$('#adv-s'),b=$('#adv-b'),c=$('#adv-click');
    if(a&&document.activeElement!==a) a.value=advShow(s&&advSec(s.adv));
    if(b&&document.activeElement!==b) b.value=advShow(s&&advSec(s.advb));
    var n=s?slideStops(s):0;
    if(b){
      b.disabled=!n;
      var w=b.closest('.anim-delaywrap');
      if(w) w.title=n?'Seconds between clicks when they play by themselves. Empty: '
        +'wait for a click'
        :'Nothing on this slide waits for a click';
    }
    if(c) c.setAttribute('aria-pressed',(!(s&&s.advc)).toString());
    advSync();
  }
  /* ---- Run by itself, its two doors and the Talk panel ------------------- */
  function advAutoPut(p){
    var a=advAutoNorm(pres.auto)||{};
    Object.keys(p).forEach(function(k){
      if(p[k]) a[k]=p[k]; else delete a[k];});
    if(a.s===ADV_S) delete a.s;
    if(a.b===ADV_B) delete a.b;
    a=advAutoNorm(a);
    if(a) pres.auto=a; else delete pres.auto;
    markDirty();advSync();
  }
  function advAutoToggle(){
    var on=!(pres.auto&&pres.auto.on);
    advAutoPut({on:on?1:0});
    /* a setting for the show, not the start of one */
    toast(on?(mode==='view'?'The show runs by itself, round and round, '
        +'until Esc':'When you present, the show runs by itself, round '
        +'and round, until Esc')
      :'The show waits for you');
    if(mode==='view'){advTalk=null;autoArm();advAwake(advTimed());}
  }
  /* once through, in seconds, as it would run now */
  function advOnce(){
    var t=0;
    shownSlides().forEach(function(i){
      advWaits(pres.slides[i],true).forEach(function(w){t+=w;});
      var n=pres.slides[i].narr;
      if(n&&n.dur>0) t+=Math.max(0,+n.dur
        -advWaits(pres.slides[i],true).reduce(function(x,y){return x+y;},0));
    });
    return Math.round(t);
  }
  function advClock(t){
    return t<60?t+' s':Math.floor(t/60)+' min'+(t%60?' '+(t%60)+' s':'');}
  function advAutoMenu(){
    var m=$('#pr-loop-menu'); if(!m) return;
    var s=$('#pr-loop-s'),b=$('#pr-loop-b'),t=$('#pr-loop-once');
    if(s) s.value=String(advAutoS());
    if(b) b.value=String(advAutoB());
    if(t) t.textContent='Once through takes '+advClock(advOnce());
  }
  function advSync(){
    var on=!!(pres&&pres.auto&&pres.auto.on);
    var p=$('#pr-loop');
    if(p) p.setAttribute('aria-pressed',on.toString());
    var l=$('#pl-auto');
    if(l) l.innerHTML=bic('reload')+' <span>Run by itself: '+(on?'on':'off')+'</span>';
    var tk=$('#talk-auto');
    if(tk){
      var loops=advLoops();
      tk.setAttribute('aria-pressed',loops.toString());
      var st=tk.querySelector('.tk-state');
      if(st) st.textContent=loops?'On':'Off';
    }
    var row=$('#tk-hold'),h=$('#talk-hold');
    if(row) row.hidden=!(mode==='view'&&advTimed());
    if(h){
      h.setAttribute('aria-pressed',advStopped.toString());
      var hs=h.querySelector('.tk-state');
      if(hs) hs.textContent=advStopped?'Paused':'Running';
    }
  }
  function advBoot(){
    [['#adv-s','adv'],['#adv-b','advb']].forEach(function(p){
      var i=$(p[0]); if(!i) return;
      i.addEventListener('change',function(){advSet(p[1],advSec(i.value));});
      i.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'||e.key==='Escape'){e.preventDefault();i.blur();}
      });
    });
    onBtn('#adv-click',function(){
      var s=(pres.slides||[])[cur]; if(!s) return;
      advSet('advc',s.advc?0:1);
    });
    var sc=$('#adv-scope');
    if(sc) sc.addEventListener('click',function(e){
      e.stopPropagation();advScopeMenu(sc);});
    onBtn('#pr-loop',advAutoToggle);
    var pl=$('#pl-auto');
    if(pl) pl.addEventListener('click',function(e){
      e.stopPropagation();overlayHide($('#play-menu'));advAutoToggle();});
    var wired=wireMenuToggle('pr-loopwrap','pr-loop-caret','pr-loop-menu');
    if(wired) wired.btn.addEventListener('click',advAutoMenu);
    [['#pr-loop-s','s'],['#pr-loop-b','b']].forEach(function(p){
      var i=$(p[0]); if(!i) return;
      i.addEventListener('click',function(e){e.stopPropagation();});
      i.addEventListener('change',function(){
        var o={};o[p[1]]=advSec(i.value);advAutoPut(o);advAutoMenu();});
      i.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();i.blur();}
      });
    });
    advRibbonSync();
  }
  /* the show's own: its panel, and the hands at the screen -- for a show
     that was opened straight into, with no editor behind it */
  function advShowBoot(){
    /* the Talk panel: for this show only */
    onBtn('#talk-auto',function(){
      advTalk=!advLoops();
      advHands=false;clearTimeout(advHandsT);
      autoArm();advAwake(advTimed());advSync();presenterSync();
    });
    onBtn('#talk-hold',function(){advStopToggle();});
    ['pointermove','pointerdown','keydown','wheel'].forEach(function(k){
      document.addEventListener(k,advHand,{capture:true,passive:true});});
    document.addEventListener('visibilitychange',function(){
      if(mode==='view'&&document.visibilityState==='visible'&&advTimed())
        advAwake(true);
    });
  }
