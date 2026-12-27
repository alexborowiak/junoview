/* 65-narration.js: narration recorded per slide and played in the show.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Narration ----
     Like PowerPoint's Record Slide Show, for a talk that has to be given
     without the speaker. Present > Record narration... asks for the
     microphone and starts the show from this slide, and every slide shown
     is recorded as a take of its own, split exactly where the rehearsal
     clock splits (go()), so the time belongs to the slide being left. A
     slide passed through in under NARR_MIN seconds is not a take, and
     showing a slide again records it again, the later take winning. When
     the show ends the takes are offered, after the ink (one question at a
     time, as askText has one callback). Once kept, a take is a slide
     property, s.narr = {vkey, dur}: the bytes live in the deck's media
     store beside its video and audio clips, so every save that carries a
     clip carries a narration, and one Ctrl+Z takes them all back off.
     Escape keeps the takes (people leave a show with two presses of
     Escape, and the second must not throw away the recording); only
     Discard does.
     In the show a slide with narration speaks when it arrives (one
     player, outside the stage, which re-renders on every build) unless
     the Talk panel has narration off for this run. It never plays while a
     recording run is on, or the microphone would record it. The Notes
     pane plays or deletes a slide's take, and the strip marks it. Unlike
     rehearsal times, which stay on this computer, narration belongs to
     the deck and travels with it.
     A take made in the show also keeps when each click came,
     s.narr.clk = [[seconds, clicks shown], ...]: every click, forward or
     back, as the number of clicks on the slide after it, so a step back
     plays back as a step back. n0 is the number of clicks already shown
     when the take began (a slide stepped back into arrives built). Played,
     the recording runs the slide: each click comes when it came, timed
     off the voice itself (so the presenter's Pause holds both), and when
     the voice ends the show moves on. A clk list, even an empty one, is
     what says "this slide moves on by itself". A take with none (an older
     deck, or a slide recorded from the Notes pane with clicks of its
     own) speaks and waits. The presenter's own click, key or jump on a
     slide takes that slide back: its voice goes on, and nothing more
     happens by itself until the next slide arrives. The Talk panel's
     Recorded clicks switch turns the clicks and the moving on off for a
     talk, and leaves the voice. */
  var NARR_MIN=1.5;          /* seconds: shorter is a slide passed through */
  var narrRun=null;          /* the slide a recording is running */
  var narrClkOff=false;      /* the Talk panel's switch; survives runs */
  var narrSelf=0;            /* a step the show took by itself */
  var narrTaken=null;        /* the slide the presenter took back */
  var narrRec=null;          /* the recording run, while there is one */
  var narrAsked=null;        /* a run ended, its question not answered yet */
  var narrMute=false;        /* the Talk panel's switch; survives runs */
  var narrAudio=null;        /* the show's player: one, never in the stage */
  var narrPrev=null;         /* the Notes pane's player and what it holds */
  var narrPrevKey='';
  var narrBarEl=null,narrTick=0;
  function narrOf(s){
    return (s&&s.narr&&typeof s.narr.vkey==='string'&&s.narr.vkey)
      ?s.narr:null;
  }
  /* is there a recording that leaving the page would lose? */
  function narrHolding(){return !!(narrRec||narrOne||narrAsked);}
  function narrCan(){
    return !!(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia
      &&window.MediaRecorder);
  }
  /* the recorder's own kind (with its codec), and the plain kind the
     bytes are stored as: a data URI with ';codecs=' in it defeats every
     reader of the media store (dataUriBytes, the .pptx writer) */
  function narrMime(){
    var c=['audio/webm;codecs=opus','audio/webm','audio/mp4',
      'audio/ogg;codecs=opus'];
    for(var i=0;i<c.length;i++){
      try{if(MediaRecorder.isTypeSupported(c[i])) return c[i];}catch(e){}
    }
    return '';
  }
  function narrBase(m){return String(m||'audio/webm').split(';')[0];}
  /* ---- The door -------------------------------------------------------
     The microphone first, the show second: a permission prompt that
     came up over a full-screen show would take it out of full screen,
     and leaving full screen ends a show. */
  function narrRecord(){
    if(narrRec||narrOne||narrWait||mode==='view'||!pres.slides[cur]) return;
    if(!narrCan()){
      askTell({title:'Recording is not available here',
        what:'This browser cannot record.',
        note:'Try a current Chrome, Edge, Firefox or Safari.'});
      return;
    }
    narrWait=true;
    navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){
      narrWait=false;
      var mt=narrMime();
      narrRec={stream:stream,mime:mt,base:narrBase(mt),deck:pres,
        takes:new Map(),cur:null,paused:false,pending:[],seq:0,
        slideNo:0};
      var b=$('#dc-play');
      if(b) b.click(); else setUIMode('view');
      /* the show did not start (a deck with every slide hidden): put
         the microphone down again */
      if(mode!=='view') narrHalt();
    },function(err){
      narrWait=false;
      var denied=err&&(err.name==='NotAllowedError'
        ||err.name==='SecurityError');
      askTell({title:'No microphone',
        what:denied
          ?'The browser was not allowed to use the microphone, so '
            +'nothing was recorded.'
          :'No microphone found.',
        note:denied
          ?'Allow the microphone for this page, then try again.'
          :'Plug one in, then try again.'});
    });
  }
  /* ---- Takes ------------------------------------------------------------ */
  /* A take's clock begins when its recorder does. The first recorder a
     page makes takes up to a second to begin (its encoder is made then),
     and its `start` says when. Begun at start(), the clock put that
     slide's clicks a second after the words they were pressed at, and
     its voice ended that much before its take did. `t` is what holds the
     clock: t0, and where it has them a pause's start and the clicks so
     far, all on the old clock. */
  function narrClockFrom(mr,t){
    mr.onstart=function(){
      /* (said on screen: words spoken before this are not in the take) */
      t.live=true;
      if(t===narrOne) narrPaneSync(true); else narrBarSync();
      var late=performance.now()-t.t0;
      if(!(late>0)) return;
      t.t0+=late;
      if(t.pauseAt) t.pauseAt+=late;
      (t.clk||[]).forEach(function(c){
        c[0]=Math.max(0,Math.round((c[0]-late/1000)*10)/10);});
    };
  }
  function narrTakeStart(R,slide){
    if(!R||!slide) return;
    var mr;
    try{mr=R.mime?new MediaRecorder(R.stream,{mimeType:R.mime})
      :new MediaRecorder(R.stream);}
    catch(e){toast('The recording could not start — '+(e&&e.name||e));
      return;}
    var t={slide:slide,mr:mr,chunks:[],t0:performance.now(),off:0,
      pauseAt:0,seq:++R.seq,clk:[],n0:revealCount|0};
    mr.ondataavailable=function(e){if(e.data&&e.data.size) t.chunks.push(e.data);};
    t.done=new Promise(function(res){
      mr.onstop=function(){res();};
      mr.onerror=function(){res();};
    });
    R.cur=t;
    narrClockFrom(mr,t);
    try{mr.start();}catch(e){R.cur=null;return;}
    if(R.paused){try{mr.pause();}catch(e){}t.pauseAt=t.t0;}
    R.slideNo=pres.slides.indexOf(slide)+1;
  }
  /* close the take on screen. The recorder hands its last bytes over
     after stop(), so the take is kept from that promise -- against the
     slide object it began on, never `cur`, which has moved on by then */
  function narrTakeEnd(R){
    var t=R&&R.cur; if(!t) return;
    R.cur=null;
    var now=performance.now();
    var dur=((t.pauseAt||now)-t.t0-t.off)/1000;
    try{if(t.mr.state!=='inactive') t.mr.stop();}catch(e){}
    R.pending.push(t.done.then(function(){
      if(dur<NARR_MIN||!t.chunks.length) return;
      var blob=new Blob(t.chunks,{type:R.base});
      return readAsDataURL(blob).then(function(src){
        var had=R.takes.get(t.slide);
        if(had&&had.seq>t.seq) return;
        R.takes.set(t.slide,{seq:t.seq,dur:Math.round(dur*10)/10,
          clk:t.clk.slice(),n0:t.n0,
          rec:{src:src,mime:R.base,name:'Narration'}});
      });
    }).catch(function(){}));
  }
  /* a click on the slide being recorded: when, on the take's own clock (a
     pause stops it), and how many clicks the slide shows now */
  function narrClickRec(){
    var R=narrRec,t=R&&R.cur;
    if(!t||mode!=='view'||pres.slides[cur]!==t.slide) return;
    var sec=((t.pauseAt||performance.now())-t.t0-t.off)/1000;
    sec=Math.max(0,Math.round(sec*10)/10);
    var k=revealCount|0,last=t.clk[t.clk.length-1];
    if(last&&last[1]===k) return;
    t.clk.push([sec,k]);
  }
  /* every step the show takes on a slide -- advance, back, a jump to a
     figure or a page -- calls this once it has taken it */
  function narrStepped(){
    narrClickRec();
    /* the presenter's own step takes the slide back from its recording,
       even one taken before its voice began */
    if(!narrSelf){narrFollowStop();narrTaken=pres.slides[cur]||null;}
  }
  /* a step the show takes by itself (a timed build, a recording's
     clicks, the move on) is not the presenter taking over */
  function narrBy(fn){
    narrSelf++;
    try{fn();}finally{narrSelf--;}
  }
  /* ---- A recording runs its slide ---- */
  function narrRuns(n){return !!n&&Array.isArray(n.clk);}
  function narrDeckRuns(but){
    return (pres.slides||[]).some(function(sl){
      return sl!==but&&narrRuns(narrOf(sl));});
  }
  function narrFollowStop(){
    if(!narrRun) return;
    clearInterval(narrRun.tick);
    narrRun=null;
  }
  function narrSetStep(k){
    var s=pres.slides[cur]; if(!s||mode!=='view') return;
    k=Math.max(0,Math.min(slideStops(s),k|0));
    if(k===revealCount) return;
    narrBy(function(){
      revealCount=k;renderSlide(true);presenterSync();autoArm();
    });
  }
  function narrFollow(s,n){
    narrFollowStop();
    if(!narrRuns(n)||narrClkOff||narrMute||narrRec||narrTaken===s) return;
    var R=narrRun={s:s,n:n,i:0,tick:0};
    /* where the take began: a slide recorded after stepping back into it
       starts built */
    narrSetStep(n.n0|0);
    R.tick=setInterval(function(){narrFollowTick(R);},100);
  }
  /* timed off the voice, not the wall: Pause holds both, and a voice
     that started late does not leave its clicks early */
  function narrFollowTick(R){
    if(narrRun!==R) return;
    if(mode!=='view'||pres.slides[cur]!==R.s||!narrAudio){
      narrFollowStop();return;}
    var t=narrAudio.currentTime||0,c=R.n.clk;
    while(R.i<c.length&&c[R.i][0]<=t){narrSetStep(c[R.i][1]);R.i++;}
  }
  /* the voice has finished: what is left of its clicks, then on to the
     next slide, as the show went when it was recorded */
  function narrEnded(){
    var R=narrRun;
    if(!R||mode!=='view'||pres.slides[cur]!==R.s) return;
    var c=R.n.clk;
    while(R.i<c.length){narrSetStep(c[R.i][1]);R.i++;}
    narrFollowStop();
    narrBy(function(){
      var s=pres.slides[cur];
      if(s) narrSetStep(slideStops(s));
      advance();
    });
  }
  /* ---- The show ---------------------------------------------------------- */
  function narrShowStart(){
    var R=narrRec;
    if(R){
      R.deck=pres;
      narrTakeStart(R,pres.slides[cur]);
      narrBar(true);
      return;
    }
    narrPlay(pres.slides[cur]);
  }
  /* go(): the one place a slide changes in the show */
  function narrSlideChanged(){
    if(mode!=='view') return;
    var R=narrRec;
    if(R){narrTakeEnd(R);narrTakeStart(R,pres.slides[cur]);narrBarSync();
      return;}
    narrPlay(pres.slides[cur]);
  }
  function narrStopPlay(){
    narrFollowStop();
    if(!narrAudio) return;
    try{narrAudio.pause();}catch(e){}
    narrAudio.removeAttribute('src');
    try{narrAudio.load();}catch(e){}
  }
  function narrPlay(s){
    narrStopPlay();
    narrTaken=null;
    var n=narrOf(s);
    if(!n||narrMute||narrRec||mode!=='view') return;
    mediaGet(n.vkey).then(function(rec){
      /* still this slide, still the show, still wanted */
      if(!rec||mode!=='view'||pres.slides[cur]!==s||narrRec||narrMute)
        return;
      if(!narrAudio){narrAudio=new Audio();narrAudio.preload='auto';
        narrAudio.addEventListener('ended',narrEnded);}
      narrAudio.src=mediaBlobUrl(n.vkey);
      var p=narrAudio.play();
      /* and the clicks it was recorded with, once it speaks, since a
         voice the browser refused would leave its slide moving alone */
      if(p&&p.then) p.then(function(){
        if(pres.slides[cur]===s&&mode==='view') narrFollow(s,n);
      },function(){
        toast('Click the slide once to allow sound');
      });
      else narrFollow(s,n);
    });
  }
  /* the presenter's Pause pauses the take and the voice with the clock */
  function narrPause(on){
    var R=narrRec;
    if(R){
      if(on===R.paused) return;
      R.paused=on;
      var t=R.cur;
      if(t){
        if(on){try{t.mr.pause();}catch(e){}t.pauseAt=performance.now();}
        else {
          if(t.pauseAt) t.off+=performance.now()-t.pauseAt;
          t.pauseAt=0;
          try{t.mr.resume();}catch(e){}
        }
      }
      narrBarSync();
      return;
    }
    if(narrAudio&&narrAudio.src){
      if(on) narrAudio.pause();
      else {var p=narrAudio.play();if(p&&p.catch) p.catch(function(){});}
    }
  }
  /* the microphone down, now: what was recorded so far waits for the
     question; the page going away is the one end nothing survives */
  function narrHalt(){
    var R=narrRec; if(!R) return null;
    narrRec=null;
    narrTakeEnd(R);
    try{R.stream.getTracks().forEach(function(t){t.stop();});}catch(e){}
    narrBar(false);
    return R;
  }
  /* every end of a show: setUIMode's, and closeDeck's (Back, Home) */
  function narrShowStop(){
    narrStopPlay();
    var R=narrHalt(); if(!R) return;
    narrAsked=R;
    Promise.all(R.pending).then(function(){narrAsk(R);});
  }
  /* ---- Keep or discard ---- */
  function narrAsk(R){
    var takes=[];
    R.takes.forEach(function(v,s){takes.push([s,v]);});
    if(!takes.length){
      narrAsked=null;
      toast('Nothing was kept: record at least '+NARR_MIN
        +' seconds on a slide');
      return;
    }
    /* after the ink's question, never over it */
    var d=$('#ask-dlg');
    if(d&&!d.hidden){setTimeout(function(){narrAsk(R);},300);return;}
    var total=0,clicks=0;
    takes.forEach(function(t){total+=t[1].dur;
      clicks+=(t[1].clk||[]).length;});
    askYes({title:'Keep the narration?',
      what:takes.length+' slide'
        +(takes.length===1?'':'s')+', '+mediaClock(total)
        +(clicks?', '+clicks+' click'+(clicks===1?'':'s'):''),
      help:'Kept, the presentation plays itself with your voice and clicks. Ctrl+Z '
        +'undoes it.',
      ok:'Keep narration',alt:'Discard'},
      function(v){
        narrAsked=null;
        if(v==='alt'){toast('Narration discarded');return;}
        /* Keep, and Escape too: nothing recorded is lost to a key */
        narrKeep(R,takes);
      });
    var c=$('#ask-cancel'); if(c) c.hidden=true;
  }
  function narrKeep(R,takes){
    /* the deck it was recorded on, even when another is open now */
    var deck=R.deck||pres;
    var n=0;
    takes.forEach(function(t){
      var s=t[0],v=t[1];
      if((deck.slides||[]).indexOf(s)<0) return;
      var k=mediaKeyNew();
      mediaPut(k,v.rec);
      s.narr={vkey:k,dur:v.dur};
      /* and the clicks, so the slide runs itself when played */
      s.narr.clk=(v.clk||[]).slice();
      if(v.n0>0) s.narr.n0=v.n0;
      n++;
    });
    if(!n) return;
    if(deck!==pres){
      talkKeepInto(deck);
      toast('Narration kept on '+n+' slide'+(n===1?'':'s')+' of \u201c'
        +(deck.name||'untitled')+'\u201d');
      return;
    }
    markDirty();
    if(!deckEl.hidden&&mode!=='view'&&typeof renderFilm==='function')
      renderFilm();
    if(typeof renderNotesPane==='function') renderNotesPane();
    toast('Narration kept on '+n+' slide'+(n===1?'':'s'));
  }
  /* ---- The recording bar ----
     On the page, not the stage (which is rebuilt on every build), at the
     foot of the screen between the ink bar's corner and the slide count.
     It shows what is being recorded and for how long, with Pause and End
     show. Words and icons, as every button. */
  function narrBar(on){
    if(!on){
      if(narrBarEl) narrBarEl.hidden=true;
      clearInterval(narrTick);narrTick=0;
      document.body.classList.remove('jv-recording');
      return;
    }
    if(!narrBarEl){
      var b=document.createElement('div');
      b.className='jv-recbar';b.setAttribute('role','status');
      b.innerHTML='<span class="rec-dot" aria-hidden="true"></span>'
        +'<span class="rec-t"></span>';
      var pz=document.createElement('button');
      pz.type='button';pz.className='dbtn rec-pause';
      pz.addEventListener('click',function(e){
        e.stopPropagation();narrPause(!(narrRec&&narrRec.paused));});
      var end=document.createElement('button');
      end.type='button';end.className='dbtn rec-end';
      end.innerHTML=bic('stop')+' End show';
      end.title='End the show and choose whether to keep the narration';
      end.addEventListener('click',function(e){
        e.stopPropagation();
        var x=$('#deck-exit'); if(x) x.click();
        else setUIMode('edit');
      });
      [pz,end].forEach(function(x){
        x.addEventListener('mousedown',function(e){e.stopPropagation();});});
      b.appendChild(pz);b.appendChild(end);
      b.addEventListener('click',function(e){e.stopPropagation();});
      document.body.appendChild(b);
      narrBarEl=b;
    }
    narrBarEl.hidden=false;
    document.body.classList.add('jv-recording');
    clearInterval(narrTick);
    narrTick=setInterval(narrBarSync,500);
    narrBarSync();
  }
  function narrBarSync(){
    var R=narrRec,b=narrBarEl; if(!b||!R) return;
    var t=R.cur,sec=0;
    if(t) sec=((t.pauseAt||performance.now())-t.t0-t.off)/1000;
    var lab=b.querySelector('.rec-t');
    if(lab) lab.textContent=t&&!t.live&&!R.paused
      ?'Starting the microphone\u2026'
      :(R.paused?'Paused':'Recording')+', slide '
      +R.slideNo+', '+mediaClock(sec);
    b.classList.toggle('paused',!!R.paused);
    var pz=b.querySelector('.rec-pause');
    if(pz){
      pz.innerHTML=R.paused?bic('play')+' Resume':bic('pause')+' Pause';
      pz.title=R.paused?'Go on recording this slide':'Stop recording for '
        +'a moment; the slide is not changed';
    }
  }
  /* ---- The editor's side ------------------------------------------------
     The Notes pane's slide tab: this slide's take, to hear or to delete.
     Built only when the slide's take changes -- the pane is redrawn on
     every render, and a rebuilt player would stop what you are hearing. */
  /* One slide, recorded here. The Notes pane's Record this slide takes
     the microphone, records until Stop, and keeps the take as this
     slide's narration: the same s.narr a show run writes, as one undo
     step. */
  var narrOne=null,narrWait=false;   /* the browser asked, not answered yet */
  function narrOneStart(){
    var s=pres.slides[cur],deck=pres,at=cur;
    if(narrOne||narrRec||narrWait||!s) return;
    if(!narrCan()){toast('This browser cannot record');return;}
    ensureSids();          /* an undo is followed by the slide's id */
    narrWait=true;
    navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){
      narrWait=false;
      /* the slide left while the browser asked: nothing to record */
      if(mode==='view'||pres!==deck
         ||narrSlideOf(deck,s,at)!==pres.slides[cur]){
        stream.getTracks().forEach(function(t){t.stop();});return;}
      var mt=narrMime(),mr;
      try{mr=mt?new MediaRecorder(stream,{mimeType:mt}):new MediaRecorder(stream);}
      catch(e){stream.getTracks().forEach(function(t){t.stop();});
        toast('The recording could not start');return;}
      /* the take is its own: the last bytes arrive after Stop has cleared
         narrOne */
      var R=narrOne={s:s,at:at,deck:deck,stream:stream,mr:mr,chunks:[],
        t0:performance.now(),base:narrBase(mt)};
      mr.ondataavailable=function(e){if(e.data&&e.data.size) R.chunks.push(e.data);};
      narrClockFrom(mr,R);
      mr.start();
      R.tick=setInterval(narrOneTick,500);
      narrPaneSync(true);
    },function(){
      narrWait=false;
      toast('The browser was not allowed to use the microphone');});
  }
  /* a take's slide as its file has it now: an undo puts new slides in the
     place of the ones it knew */
  function narrSlideOf(deck,s,at){
    var l=deck.slides||[];
    if(l.indexOf(s)>=0) return s;
    return l.filter(function(x){return x&&x.sid&&x.sid===s.sid;})[0]
      /* (a step kept from before its slides had ids) */
      ||(l[at]&&!l[at].sid?l[at]:null);
  }
  /* Only its pane says that the microphone is on. With the pane closed, or
     a show started, the take ends there and is kept. */
  function narrOneTick(){
    var box=$('#np-narr');
    if(!box||!box.offsetWidth||mode==='view') narrOneStop(true);
    else narrPaneSync(true);
  }
  function narrOneStop(keep){
    var R=narrOne; if(!R) return;
    narrOne=null;clearInterval(R.tick);
    var dur=(performance.now()-R.t0)/1000;
    var done=new Promise(function(res){R.mr.onstop=res;R.mr.onerror=res;});
    try{if(R.mr.state!=='inactive') R.mr.stop();}catch(e){}
    done.then(function(){
      R.stream.getTracks().forEach(function(t){t.stop();});
      narrPaneSync(true);
      if(!keep) return;
      if(dur<NARR_MIN||!R.chunks.length){
        toast('Too short to keep \u2014 record for a little longer');return;}
      return readAsDataURL(new Blob(R.chunks,{type:R.base})).then(function(src){
        var s=narrSlideOf(R.deck,R.s,R.at);
        if(!s){toast('Narration not kept: its slide is deleted');return;}
        var k=mediaKeyNew();
        mediaPut(k,{src:src,mime:R.base,name:'Narration'});
        s.narr={vkey:k,dur:Math.round(dur*10)/10};
        var no='slide '+(R.deck.slides.indexOf(s)+1);
        /* another file is open by now */
        if(R.deck!==pres){
          talkKeepInto(R.deck);
          toast('Narration kept on '+no+' of \u201c'
            +(R.deck.name||'untitled')+'\u201d');
          return;
        }
        /* in a deck that presents itself, a slide with no clicks to
           record goes on when its voice ends, as the others do. One with
           clicks cannot have them recorded here, as there is no show to
           click in: it speaks and waits, and the toast says where its
           clicks are recorded. */
        var runs=narrDeckRuns(s),built=slideStops(s)>0;
        if(runs&&!built) s.narr.clk=[];
        markDirty();
        if(typeof renderFilm==='function') renderFilm();
        narrPaneSync(true);
        /* (its slide may have been left) */
        var at=pres.slides[cur]!==s?no:typeof isStarboard==='function'
          &&isStarboard()?'this board':'this slide';
        toast(runs&&built
          ?'Narration kept on '+at+', without clicks. Present › Narrate '
            +'records voice and clicks'
          :'Narration kept on '+at,
          runs&&built?6000:undefined);
      });
    });
  }
  function narrPaneSync(force){
    var box=$('#np-narr'); if(!box) return;
    var s=pres.slides[cur],n=narrOf(s);
    var key=n?n.vkey+'|'+n.dur:'';
    /* the slide left: the take ends, and is kept on its own slide */
    if(narrOne&&(narrOne.deck!==pres
       ||narrSlideOf(pres,narrOne.s,narrOne.at)!==s)) narrOneStop(true);
    if(!force&&!narrOne&&box.dataset.key===key&&box.childNodes.length) return;
    box.dataset.key=key;
    if(narrPrev){try{narrPrev.pause();}catch(e){}}
    narrPrevKey='';
    box.innerHTML='';
    var lab=document.createElement('span');lab.className='np-narr-lab';
    box.appendChild(lab);
    /* recording this slide now: how long, and Stop */
    if(narrOne){
      lab.innerHTML=!narrOne.live?bic('mic')+' Starting the microphone\u2026'
        :bic('mic')+' Recording, '
        +mediaClock((performance.now()-narrOne.t0)/1000);
      var st=document.createElement('button');
      st.type='button';st.className='dbtn primary np-narr-stop';
      st.innerHTML=bic('tick')+' Stop and keep';
      st.addEventListener('click',function(){narrOneStop(true);});
      var cx=document.createElement('button');
      cx.type='button';cx.className='dbtn np-narr-cancel';
      cx.innerHTML=bic('exit')+' Cancel';
      cx.addEventListener('click',function(){narrOneStop(false);});
      box.appendChild(st);box.appendChild(cx);
      return;
    }
    var rec=document.createElement('button');
    rec.type='button';rec.className='dbtn np-narr-rec';
    var unit=typeof isStarboard==='function'&&isStarboard()?'board':'slide';
    rec.innerHTML=bic('mic')+(n?' Record again':' Record this '+unit);
    rec.title='Record this '+unit+'\u2019s narration now, without running '
      +'the show; Stop keeps it';
    /* (the pane is not drawn again for a slide that reads the same, nor
       for an undo: its buttons ask which slide is on screen) */
    rec.addEventListener('click',narrOneStart);
    if(!n){
      lab.textContent='No narration';
      box.appendChild(rec);
      return;
    }
    lab.innerHTML=bic('mic')+' Narration, '+mediaClock(n.dur)
      +narrClkWords(n);
    lab.title=narrClkTitle(n);
    var play=document.createElement('button');
    play.type='button';play.className='dbtn np-narr-play';
    play.innerHTML=bic('play')+' Play';
    play.addEventListener('click',function(){narrPreview(n,play);});
    var del=document.createElement('button');
    del.type='button';del.className='dbtn np-narr-del';
    del.innerHTML=bic('exit')+' Delete';
    del.title='Take this slide’s narration off (Ctrl+Z puts it back)';
    del.addEventListener('click',function(){
      if(narrPrev){try{narrPrev.pause();}catch(e){}}
      if(pres.slides[cur]) delete pres.slides[cur].narr;
      markDirty();
      if(typeof renderFilm==='function') renderFilm();
      narrPaneSync();
      toast('Narration deleted — Ctrl+Z undoes');
    });
    box.appendChild(play);box.appendChild(rec);box.appendChild(del);
  }
  function narrPreview(n,btn){
    if(!narrPrev){narrPrev=new Audio();
      narrPrev.addEventListener('ended',function(){
        var b=$('#np-narr .np-narr-play');
        if(b) b.innerHTML=bic('play')+' Play';});}
    if(narrPrevKey===n.vkey&&!narrPrev.paused){
      narrPrev.pause();btn.innerHTML=bic('play')+' Play';return;}
    mediaGet(n.vkey).then(function(rec){
      if(!rec){toast('Not in this browser — open the saved file to hear '
        +'it');return;}
      if(narrPrevKey!==n.vkey){narrPrev.src=mediaBlobUrl(n.vkey);
        narrPrevKey=n.vkey;}
      var p=narrPrev.play(); if(p&&p.catch) p.catch(function(){});
      btn.innerHTML=bic('stop')+' Stop';
    });
  }
  /* what a slide's take does with its clicks, in the Notes pane and the
     strip's mark */
  function narrClkWords(n){
    if(!narrRuns(n)) return '';
    var c=n.clk.length;
    return c?', '+c+' click'+(c===1?'':'s'):', moves to the next slide by '
      +'itself';
  }
  function narrClkTitle(n){
    if(!narrRuns(n)) return 'Recorded without clicks: you click through the '
      +'slide yourself';
    return (n.clk.length?'Recorded with its clicks; the show moves on by itself'
      :'The show moves on when this recording ends')
      +'. Talk › Recorded clicks turns this off';
  }
  /* the Talk panel's switch: this run, and the ones after it, play no
     narration (a live talk given over a recorded one) */
  function narrTalkSync(){
    var b=$('#talk-narr'); if(!b) return;
    /* a talk with nothing recorded has no narration row */
    var nrow=b.closest('.tk-row');
    if(nrow) nrow.hidden=!(pres.slides||[]).some(function(sl){
      return !!narrOf(sl);});
    b.setAttribute('aria-pressed',narrMute?'true':'false');
    var st=b.querySelector('.tk-state');
    if(st) st.textContent=narrMute?'Off':'Playing';
    b.title=narrMute?'Narration is off. Press to play it'
      :'Narration plays. Press to give the talk yourself';
    /* the recorded clicks' switch, shown where a recording has them. With
       the voice off there is nothing for them to follow. */
    var row=$('#tk-nclk'),c=$('#talk-nclk');
    if(row) row.hidden=!narrDeckRuns(null);
    if(c){
      var off=narrClkOff||narrMute;
      c.setAttribute('aria-pressed',off?'true':'false');
      c.disabled=narrMute;
      var cs=c.querySelector('.tk-state');
      if(cs) cs.textContent=off?'Off':'Playing';
      c.title=narrMute?'Narration is off, so nothing moves by itself'
        :narrClkOff?'Your own clicks are used. Click to use the recorded clicks'
        :'Recorded clicks are used. Click to do the clicks yourself';
    }
  }
  function narrationBoot(){
    var r=$('#pr-narrate');
    if(r) r.addEventListener('click',function(e){
      e.stopPropagation();narrRecord();});
    var t=$('#talk-narr');
    if(t) t.addEventListener('click',function(e){
      e.stopPropagation();
      narrMute=!narrMute;
      if(narrMute) narrStopPlay(); else narrPlay(pres.slides[cur]);
      /* no toast: the button says Off or Playing */
      narrTalkSync();
    });
    /* the recorded clicks on or off; the voice goes on either way */
    var c=$('#talk-nclk');
    if(c) c.addEventListener('click',function(e){
      e.stopPropagation();
      narrClkOff=!narrClkOff;
      var s=pres.slides[cur],n=narrOf(s);
      if(narrClkOff) narrFollowStop();
      else if(mode==='view'&&n&&narrAudio&&!narrAudio.paused){
        /* on again mid-slide: the clicks still to come, from here */
        narrFollow(s,n);
        if(narrRun){
          var tm=narrAudio.currentTime||0;
          while(narrRun.i<n.clk.length&&n.clk[narrRun.i][0]<tm)
            narrRun.i++;
          narrSetStep(narrRun.i?n.clk[narrRun.i-1][1]:(n.n0|0));
        }
      }
      narrTalkSync();
    });
    narrTalkSync();
  }
