/* 64c-canvas-play.js: a canvas collection plays its boxes in one at a
   time in reading order, and the view can follow each one. Part of the
   deck editor's single IIFE (see 00-page.js); it does not parse on its
   own. */
  /* ---- Playing the canvas ----
     Animates the canvas, with an option for the view to follow the
     animations (it travels to each box as it arrives). It moves on by a
     click, or by itself as a choice. There is one entrance for the whole
     canvas, taken from the deck's own. Follow glides at the current zoom.
     It plays in place, in the collection's tab.

     What plays. Every box on show (boxes hidden by the Filters aside), in
     the order of `items`: the reading order, which the outline and a made
     presentation share. Where the boxes sit has nothing to do with it.
     Play hides every box and brings in the first. A click on empty
     canvas, Space, the right or down arrow, Page Down or Next brings in
     the next. The left or up arrow, Page Up, Backspace or Back takes the
     last away again. Home empties the canvas, End or Show all shows every
     box, and Esc or Stop ends it with every box back. By itself (`st`
     'after') the next comes `w` seconds after the last has arrived, and
     the keys still step it. A row of the outline brings in every box up
     to its own.

     Nothing moves. A box yet to come is only not drawn (visibility, by a
     class on the view and one on each box that has come, col-playing and
     col-got in app.css). Neither is a change the change watcher looks at
     (colChanged leaves a box's own attributes alone, and the view is not
     in the plane), so a box keeps its place and height and is measured as
     before. While it plays a box is not pressed, dragged, sized or
     nudged (the gestures ask colPlaying), but the canvas still pans,
     scrolls and zooms, and what is in a box that has come still answers
     (a figure's hover, Show code).

     The entrance is the deck's. A box coming in wears the deck's own
     entrance class for its length (an-anim-fade, -rise, -zoom, -slide,
     -turn: deck.css, on every page), named as the effect gallery names
     them (SEQ_FX, fxIcon) and timed by the table the movements read
     (MO_IN). Appear is no animation. Reduced motion is the deck's answer
     too (motionOK): no entrance (deck.css's guard cuts the class as
     well) and the view jumps instead of gliding.

     Follow travels to each box as it comes, through the one way anything
     shows an item (colBringIntoView, SemCollect.show): the box goes to
     the middle of the view at the current zoom, and plays in once the
     view has got there (scrollend, or a second at most).

     What is saved is how it plays: the collection's `play` (colPlayNorm,
     64-collections.js; presentations.py _collection_play). Each change is
     an undo step kept quietly, drawing nothing again (colSaveQuiet;
     histState carries it). Where it has got to belongs to this tab alone
     (sh._colPlay), and a canvas drawn again while it plays (an undo, the
     Filters) carries on from there (colPlayDrawn). Leaving the tab, a
     deck opening over it or the feed being drawn instead ends it.

     A box's own entrance is read where colPlayFxOf reads the canvas's (an
     item's `anim`), and anything else that plays boxes in can step
     through colPlayStep, which knows nothing of the page. */
  /* ---- Full screen and speaker notes ----
     A box on the canvas keeps what the speaker says while it is on screen
     (it.say), written from Speaker notes on its bar. While the canvas
     plays, the row has Notes (a panel at the foot of the view with the
     notes of the box that came in last, kept up as it plays and
     remembered in this browser) and Full screen (the collection's tab
     filling the display). Esc leaves full screen first, as a show's
     does, and Stop leaves it too. */
  var COL_SAY_KEY='jv-colplay-notes';
  function colSayDoor(bar,model,it){
    var b=colBtn(bic('comment'),'Speaker notes','What you say while this '
      +'box is on screen, as it plays',function(){
        var x=colItemNow(model.name,it.id); if(!x) return;
        askText({multi:true,title:'Speaker notes',
          label:'What you say while this box is on screen',
          value:x.it.say||'',ok:'Keep',okIc:'tick'},function(v){
          /* the box stays picked, as it was when its bar was used */
          setTimeout(function(){
            var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(model.name)];
            var g=sh&&sh._cv&&sh._cv.boxes[it.id];
            if(g&&g.isConnected) try{g.focus({preventScroll:true});}
              catch(e){g.focus();}
          },0);
          if(v===null) return;
          var y=colItemNow(model.name,it.id); if(!y) return;
          colItemSet(y.m,it.id,function(o){
            var t=String(v).slice(0,4000);
            if(/\S/.test(t)) o.say=t; else delete o.say;});
          b.setAttribute('aria-pressed',/\S/.test(String(v))?'true':'false');
        });
      },'col-say');
    b.setAttribute('aria-pressed',it.say?'true':'false');
    bar.appendChild(b);
  }
  function colSayOn(){return lsGet(COL_SAY_KEY)==='1';}
  /* the panel, with the notes of the box that came in last */
  function colSayPaint(sh){
    var P=sh&&sh._colPlay,cv=sh&&sh._cv;
    var el=sh&&sh.el.querySelector(':scope>.col-saybox');
    if(!P||!cv||!colSayOn()){if(el) el.remove();return;}
    if(!el){
      el=document.createElement('aside');el.className='col-saybox';
      el.setAttribute('aria-live','polite');
      sh.el.appendChild(el);
    }
    var id=P.seq.length?P.seq[P.seq.length-1]:null;
    var it=id?colItemById(cv.model,id):null;
    var h=document.createElement('div');h.className='col-saybox-h';
    h.textContent=it?('Speaker notes, '+colTitleOf(it,true)):'Speaker notes';
    var t=document.createElement('div');t.className='col-saybox-t';
    t.textContent=(it&&it.say)||(it?'No speaker notes for this box.'
      :'The speaker notes of each box show here as it comes in.');
    if(!(it&&it.say)) t.classList.add('none');
    el.innerHTML='';el.appendChild(h);el.appendChild(t);
  }
  function colFullOn(sh){return !!sh&&document.fullscreenElement===sh.el;}
  function colFullToggle(sh){
    if(colFullOn(sh)){
      if(document.exitFullscreen) document.exitFullscreen().catch(function(){});
      return;
    }
    if(sh.el.requestFullscreen) sh.el.requestFullscreen().catch(function(e){
      colToast('Full screen was not allowed: '+String(e&&e.message||e));});
  }
  function colFullPaint(){
    var sh=colPlaySh;
    var b=sh&&sh.el.querySelector('.col-tools .col-pk-full');
    if(b) b.setAttribute('aria-pressed',colFullOn(sh)?'true':'false');
  }
  /* the shell playing now: one at a time, the collection on screen */
  var colPlaySh=null;
  /* how a canvas plays, its defaults filled in */
  function colPlayOpt(model){
    var p=model&&model.play||{},d=colPlayDef();
    return {fx:p.fx||d.fx,st:p.st==='after'?'after':d.st,
      w:colFin(p.w)?p.w:d.w,follow:p.follow?1:0};
  }
  function colPlaying(sh){return !!(sh&&sh._colPlay);}
  /* the entrance a box comes in with: its own (Animate on its bar), else
     the canvas's */
  function colPlayFxOf(cv,it){return colAnimOf(cv,it);}
  /* The boxes that have left (out: "it leaves when the next box comes"):
     of those that have come, in `seq`, each one asked to leave that has a
     box come after it. Pure, like the step (the JS-engine test runs it). */
  function colPlayGoneOf(seq,outs){
    var left=[];
    seq.forEach(function(id,i){if(outs[id]&&i<seq.length-1) left.push(id);});
    return left;
  }
  /* ...and the canvas wears it: col-left, whose fade is the deck's own
     exit (app.css, an-out from deck.css) */
  function colPlayLeave(cv,seq){
    var outs={};
    cv.model.items.forEach(function(it){if(it.out) outs[it.id]=1;});
    var left={};
    colPlayGoneOf(seq,outs).forEach(function(id){left[id]=1;});
    Object.keys(cv.boxes).forEach(function(id){
      var g=cv.boxes[id],on=!!left[id];
      if(g.classList.contains('col-left')!==on){
        g.classList.toggle('col-left',on);
        if(on) colMoveOff(g);
      }
    });
  }
  /* the boxes that play, in the reading order: every one on show */
  function colPlayOrder(cv){
    var out=[];
    cv.model.items.forEach(function(it){
      var g=cv.boxes[it.id];
      if(g&&!g.classList.contains('col-gone')) out.push(it.id);});
    return out;
  }
  /* The step, knowing nothing of the page (the JS-engine test runs it):
     `order` the ids that play, `seq` the ids come so far in the order
     they came, `k` what was pressed ('next', 'back', 'all', 'none', or
     'to' box `id`). Back takes away the last that came of those on show;
     one the Filters hide keeps its place in `seq`, so it is there again
     when they show it. Returns the new seq, what to show at once (`add`),
     what to take away (`drop`) and the one box that comes in (`arrive`) */
  function colPlayStep(order,seq,k,id){
    var s=seq.slice(),add=[],drop=[],arrive=null,i;
    function has(x){return s.indexOf(x)>=0;}
    if(k==='next'){
      for(i=0;i<order.length;i++) if(!has(order[i])){arrive=order[i];break;}
      if(arrive) s.push(arrive);
    } else if(k==='back'){
      for(i=s.length-1;i>=0;i--) if(order.indexOf(s[i])>=0){
        drop.push(s[i]);s.splice(i,1);break;}
    } else if(k==='all'){
      order.forEach(function(x){if(!has(x)){add.push(x);s.push(x);}});
    } else if(k==='none'){
      drop=s;s=[];
    } else if(k==='to'&&order.indexOf(id)>=0&&!has(id)){
      for(i=0;i<order.length&&order[i]!==id;i++)
        if(!has(order[i])){add.push(order[i]);s.push(order[i]);}
      arrive=id;s.push(id);
    }
    var n=0;
    order.forEach(function(x){if(s.indexOf(x)>=0) n++;});
    return {seq:s,add:add,drop:drop,arrive:arrive,n:n,of:order.length};
  }
  /* ---- the doors: Play, and Play options (on the canvas's row) ---- */
  function colPlayDoors(tools,sh,now){
    var p=colBtn(bic('play'),'Play','The boxes come in one by one, in '
      +'reading order',now(function(cv){colPlayStart(cv.sh);}),'col-play');
    p.setAttribute('data-fold','5');
    tools.appendChild(p);
    var o=colBtn(bic('appear'),'Play options','How each box comes in, '
      +'and when',function(b){colPlayMenu(b,sh);},'col-play-o');
    o.setAttribute('aria-haspopup','menu');
    o.setAttribute('data-short','Options');o.setAttribute('data-fold','2');
    tools.appendChild(o);
  }
  /* ---- starting and stopping ---- */
  function colPlayStart(sh){
    var cv=sh&&sh._cv; if(!cv) return;
    if(!colPlayOrder(cv).length){colToast('Nothing to play yet.');return;}
    colNudgeFlushAll();colMenuClose();
    if(colPlaySh&&colPlaySh!==sh) colPlayStop(colPlaySh);
    sh._colPlay={seq:[],pend:null,tm:0};
    colPlaySh=sh;
    colPlayListen(true);
    cv.view.classList.add('col-playing');
    /* the header's Full screen stands aside while a canvas plays (app.css) */
    document.body.classList.add('col-play-on');
    colPlayBar(sh);
    colPlayGo(sh,'next');
    var nx=sh.el.querySelector('.col-tools .col-pk-next');
    if(nx) try{nx.focus({preventScroll:true});}catch(e){}
  }
  function colPlayStop(sh){
    var P=sh&&sh._colPlay; if(!P) return;
    colPlayCancel(P);
    sh._colPlay=null;
    if(colPlaySh===sh){colPlaySh=null;colPlayListen(false);
      document.body.classList.remove('col-play-on');}
    var cv=sh._cv;
    if(cv){
      cv.view.classList.remove('col-playing');
      Object.keys(cv.boxes).forEach(function(id){
        var g=cv.boxes[id];
        g.classList.remove('col-got','col-left');colPlayUnfx(g);
        colMoveOff(g);});
    }
    colPlayUnbar(sh);
    /* the notes go, and full screen ends with the play */
    var sb=sh.el.querySelector(':scope>.col-saybox'); if(sb) sb.remove();
    if(colFullOn(sh)&&document.exitFullscreen)
      document.exitFullscreen().catch(function(){});
  }
  /* a box on its way is let go: its timers and its wait for the view */
  function colPlayCancel(P){
    clearTimeout(P.tm);P.tm=0;
    var d=P.pend; P.pend=null;
    if(d){clearTimeout(d.t);if(d.v) d.v.removeEventListener('scrollend',d.go);}
  }
  /* the collection's tab is the one on screen, with no deck over it */
  function colPlayOnScreen(sh){
    var A=window.SemApp||{},cv=sh._cv;
    return !!(cv&&cv.view.isConnected&&!sh.el.hidden&&deckEl.hidden
      &&A.active===colKey(cv.name));
  }
  /* ---- a step ---- */
  function colPlayGo(sh,k,id){
    var P=sh&&sh._colPlay,cv=sh&&sh._cv; if(!P||!cv) return;
    /* one still on its way lands now, with no entrance: the next is the
       one to look at */
    if(P.pend) P.pend.land(false);
    colPlayCancel(P);
    var r=colPlayStep(colPlayOrder(cv),P.seq,k,id);
    P.seq=r.seq;
    r.drop.forEach(function(x){
      var g=cv.boxes[x];
      if(g){g.classList.remove('col-got');colPlayUnfx(g);colMoveOff(g);}});
    r.add.forEach(function(x){
      var g=cv.boxes[x]; if(!g) return;
      g.classList.add('col-got');
      colPlayMove(g,colItemById(cv.model,x));});
    colPlayLeave(cv,r.seq);
    if(r.arrive) colPlayArrive(sh,r.arrive,k==='to');
    else {
      /* back with Follow on, the view goes back to the last box showing;
         an outline row whose box has come, to that box */
      var o=colPlayOpt(cv.model),ord=colPlayOrder(cv),to=null;
      if(k==='back'&&o.follow)
        r.seq.forEach(function(x){if(ord.indexOf(x)>=0) to=x;});
      if(k==='to'&&id&&r.seq.indexOf(id)>=0) to=id;
      if(to) colBringIntoView(cv.name,to,{quiet:true,instant:!motionOK()});
      colPlayArm(sh,0);   /* by itself, it carries on from here */
    }
    colPlayCount(sh,r);
  }
  /* box `id` comes in: the view travels to it first when it follows (or
     when the outline asked, `go`), and it plays in once the view is there */
  function colPlayArrive(sh,id,go){
    var P=sh._colPlay,cv=sh._cv;
    var o=colPlayOpt(cv.model),calm=!motionOK();
    var it=colItemById(cv.model,id);
    var d={id:id,t:0,v:null,done:false};
    d.land=function(fx){
      if(d.done) return;
      d.done=true;
      if(P.pend===d) colPlayCancel(P);
      var g=cv.boxes[id]; if(!g||sh._cv!==cv) return;
      g.classList.add('col-got');
      var sec=fx&&!calm?colPlayFx(g,colPlayFxOf(cv,it),it):0;
      if(!sec) colPlayMove(g,it);
      colPlayArm(sh,sec);
    };
    d.go=function(){d.land(true);};
    P.pend=d;
    if(!(o.follow||go)){d.land(true);return;}
    if(!(it&&it.box)){cv.want=id;d.land(true);return;}
    var v=cv.view;
    colBringIntoView(cv.name,id,{quiet:true,instant:calm});
    /* where it is going (colScrollTo has it), within what the view can
       scroll: already there, it plays in now */
    var mx=Math.max(0,v.scrollWidth-v.clientWidth),
      my=Math.max(0,v.scrollHeight-v.clientHeight);
    var tl=Math.min(mx,cv.sx*cv.z),tt=Math.min(my,cv.sy*cv.z);
    if(calm||(Math.abs(v.scrollLeft-tl)<2&&Math.abs(v.scrollTop-tt)<2)){
      d.land(true);return;}
    d.v=v;v.addEventListener('scrollend',d.go);
    d.t=setTimeout(d.go,1000);
  }
  /* the deck's entrance on box `g`, for its length: how many seconds.
     Typewriter types a text box's or a note's words, as the deck types a
     text box's (typeInto); on anything else it is a fade, as in the deck.
     The item's movement starts once it is in (colPlayMove). */
  function colPlayFx(g,fx,it){
    colPlayUnfx(g);
    if(fx==='type'){
      var face=it&&(it.k==='text'?g.querySelector('.col-face')
        :it.k==='note'?g.querySelector('.col-note .note'):null);
      if(face&&motionOK()) return colPlayType(g,face,it);
      fx='fade';
    }
    var e=MO_IN[fx]; if(!e) return 0;   /* Appear: there at once */
    var c='an-anim-'+fx;
    g.classList.add(c);g.__jvPlayFx=c;
    function off(ev){
      if(ev&&ev.target!==g) return;   /* a card's own animation ending */
      g.removeEventListener('animationend',off);
      if(g.__jvPlayFx===c){colPlayUnfx(g);colPlayMove(g,it);}
    }
    g.addEventListener('animationend',off);
    setTimeout(off,e[1]*1000+150);
    return e[1];
  }
  function colPlayUnfx(g){
    if(g.__jvTypeT){
      /* typing let go: its words whole, its height its own again */
      clearTimeout(g.__jvTypeT);g.__jvTypeT=0;
      if(typeRun&&g.contains(typeRun.el)) typeStop();
      colHoldOff(g);
    }
    if(!g.__jvPlayFx) return;
    g.classList.remove(g.__jvPlayFx);g.__jvPlayFx=null;
  }
  /* the words typed out in place. The box keeps the height it has while
     its words go and come back (held, as a dragged box's place is: no
     style of its own written, so nothing is owed a measuring) -- nothing
     moves. How long the deck's own typing takes (TYPE_MAX_MS and the
     rest), in seconds */
  function colPlayType(g,face,it){
    var n=(face.textContent||'').length;
    if(!n) return 0;
    colHold(g,{minHeight:g.offsetHeight+'px'});
    typeInto(face);
    var per=Math.max(1,Math.ceil(n/(TYPE_MAX_MS/TYPE_TICK)));
    var tick=Math.max(TYPE_TICK,Math.min(70,Math.round(TYPE_MIN_MS/n)));
    var ms=Math.ceil(n/per)*tick;
    g.__jvTypeT=setTimeout(function(){
      g.__jvTypeT=0;colHoldOff(g);colPlayMove(g,it);},ms+120);
    return ms/1000;
  }
  /* a box's own movement, the deck's (an-move-*, deck.css; its
     reduced-motion guard holds here too), for as long as it is in while
     the canvas plays */
  function colPlayMove(g,it){
    if(!it||!it.motion||!motionOK()||g.__jvMove) return;
    if(!g.classList.contains('col-got')||g.classList.contains('col-left'))
      return;
    if(!g.parentNode||!g.closest('.col-view.col-playing')) return;
    g.classList.add('an-move-'+it.motion);g.__jvMove='an-move-'+it.motion;
  }
  /* by itself, the next comes `w` seconds after this one has arrived
     (`sec`, its entrance) -- never in a tab that is not on screen */
  function colPlayArm(sh,sec){
    var P=sh._colPlay,cv=sh._cv; if(!P||!cv) return;
    clearTimeout(P.tm);P.tm=0;
    var o=colPlayOpt(cv.model);
    if(o.st!=='after') return;
    var r=colPlayStep(colPlayOrder(cv),P.seq,'');
    if(r.n>=r.of) return;
    P.tm=setTimeout(function(){
      P.tm=0;
      if(sh._colPlay!==P) return;
      if(!colPlayOnScreen(sh)){colPlayStop(sh);return;}
      colPlayGo(sh,'next');
    },(sec+o.w)*1000);
  }
  /* ---- drawn again while it plays ---- */
  function colPlayDrawn(sh,cv){
    var P=sh._colPlay; if(!P) return;
    if(!cv){colPlayStop(sh);return;}
    /* a box on its way is in `seq` already: it shows with the rest */
    colPlayCancel(P);
    cv.view.classList.add('col-playing');
    P.seq.forEach(function(id){
      var g=cv.boxes[id]; if(g) g.classList.add('col-got');});
    /* what had left stays gone, and what moved moves on */
    colPlayLeave(cv,P.seq);
    P.seq.forEach(function(id){
      var g=cv.boxes[id]; if(g) colPlayMove(g,colItemById(cv.model,id));});
    colPlayBar(sh);
    colPlayArm(sh,0);
  }
  /* a click on empty canvas brings in the next (a drag that pans is not
     a click: the view eats it, colCanvasWire) -- a box yet to come is not
     drawn, so a click where it will be is on the canvas too */
  function colPlayWire(cv){
    cv.view.addEventListener('click',function(e){
      var sh=cv.sh;
      if(!colPlaying(sh)||sh._cv!==cv) return;
      var t=e.target;
      if(t===cv.view||t===cv.space||t===cv.plane
         ||(t.classList&&t.classList.contains('col-sec')))
        colPlayGo(sh,'next');
    });
  }
  /* ---- The keys while it plays (on the document, in capture, only then):
     with the keyboard on the collection's tab or nowhere, not in a field,
     not with a menu up. Space and Enter on a button press the button. */
  var colPlayKeysOn=false;
  function colPlayListen(on){
    if(on===colPlayKeysOn) return;
    colPlayKeysOn=on;
    var f=on?'addEventListener':'removeEventListener';
    document[f]('keydown',colPlayKey,true);
    document[f]('sem:activate',colPlayLeft);
    document[f]('fullscreenchange',colFullPaint);
  }
  function colPlayLeft(){
    var sh=colPlaySh;
    if(sh&&!colPlayOnScreen(sh)) colPlayStop(sh);
  }
  function colPlayKey(e){
    var sh=colPlaySh; if(!sh||!sh._colPlay) return;
    if(e.ctrlKey||e.metaKey||e.altKey||colMenuEl) return;
    if(!colPlayOnScreen(sh)){colPlayStop(sh);return;}
    if(sh._cv.g) return;   /* a pan held: Esc lets it go (colCanvasWire) */
    var t=e.target||{},tag=(t.tagName||'').toLowerCase();
    if(t!==document.body&&!(sh.el.contains&&sh.el.contains(t))) return;
    if(tag==='input'||tag==='textarea'||tag==='select'
       ||t.isContentEditable) return;
    var k=e.key,btn=/^(button|a|summary)$/.test(tag);
    /* a button last pressed by the mouse (Full screen) does not keep
       Space: Space shows the next box; one reached by Tab presses it */
    if(btn){try{btn=t.matches(':focus-visible');}catch(x){}}
    var step={ArrowRight:'next',ArrowDown:'next',PageDown:'next',
      ArrowLeft:'back',ArrowUp:'back',PageUp:'back',Backspace:'back',
      Home:'none',End:'all'}[k];
    if(k===' '&&!btn) step='next';
    if(k==='Escape') step='stop';
    if(!step) return;
    e.preventDefault();e.stopPropagation();
    if(step==='stop') colPlayEnd(sh); else colPlayGo(sh,step);
  }
  /* Stop: every box back, and the keyboard on Play again */
  function colPlayEnd(sh){
    var row=sh.el.querySelector('.col-head .col-tools');
    var had=!!(row&&row.contains(document.activeElement));
    colPlayStop(sh);
    var p=row&&row.querySelector('.col-play');
    if(p&&(had||document.activeElement===document.body))
      try{p.focus({preventScroll:true});}catch(e){}
  }
  /* ---- The row while it plays: the zoom and Fit all stay (data-play=
     "keep"), every other door stands aside (col-pk-off: a class, which
     the row's fit reads, so it measures again -- ctFit), and the play's
     own doors come in, ranked to fold last */
  function colPlayBar(sh){
    var row=sh.el.querySelector('.col-head .col-tools'); if(!row) return;
    var cv=sh._cv;
    if(!row.querySelector('.col-pk')){
      [].forEach.call(row.children,function(c){
        if(c.dataset.play!=='keep'&&!c.classList.contains('ct-more'))
          c.classList.add('col-pk-off');});
      var more=row.querySelector(':scope>.ct-more');
      var add=function(el,fold){
        el.classList.add('col-pk');
        if(fold) el.setAttribute('data-fold',fold);
        row.insertBefore(el,more);
      };
      add(colBtn(bic('prev'),'Back','Back one box (←)',
        function(){colPlayGo(sh,'back');},'col-pk-back'),'7');
      var n=document.createElement('span');
      n.className='col-pk-n';n.setAttribute('role','status');
      n.setAttribute('aria-live','polite');
      add(n);
      add(colBtn(bic('next'),'Next','The next box comes in (→ or Space)',
        function(){colPlayGo(sh,'next');},'col-pk-next'),'8');
      var f=colBtn(bic('route'),'Follow','The view travels to each box as '
        +'it comes',function(){
          var c=sh._cv; if(!c) return;
          colPlaySet(c.model,'follow',colPlayOpt(c.model).follow?0:1);
          colPlaySync(sh);},'col-pk-follow');
      add(f,'5');
      add(colBtn(bic('eye'),'Show all','Every box, now (End)',
        function(){colPlayGo(sh,'all');},'col-pk-all'),'4');
      /* the speaker notes, and the whole display */
      var nb=colBtn(bic('comment'),'Speaker notes','The speaker notes of the box '
        +'that came in last',function(){
          lsSet(COL_SAY_KEY,colSayOn()?'':'1',true);
          nb.setAttribute('aria-pressed',colSayOn()?'true':'false');
          colSayPaint(sh);},'col-pk-notes');
      nb.setAttribute('aria-pressed',colSayOn()?'true':'false');
      add(nb,'3');
      add(colBtn(bic('expand'),'Full screen','The canvas fills the display '
        +'(Esc leaves full screen)',function(){colFullToggle(sh);},
        'col-pk-full'),'6');
      add(colBtn(bic('stop'),'Stop','Every box back, and editing again '
        +'(Esc)',function(){colPlayEnd(sh);},'col-pk-stop'),'9');
    }
    colPlaySync(sh);
    if(cv) colPlayCount(sh);
  }
  function colPlayUnbar(sh){
    var row=sh.el.querySelector('.col-head .col-tools'); if(!row) return;
    $$('.col-pk',row).forEach(function(el){el.remove();});
    $$('.col-pk-off',row).forEach(function(el){
      el.classList.remove('col-pk-off');});
  }
  /* "3 of 12", and Back and Next at the ends */
  function colPlayCount(sh,r){
    var P=sh._colPlay,cv=sh._cv; if(!P||!cv) return;
    r=r||colPlayStep(colPlayOrder(cv),P.seq,'');
    var row=sh.el.querySelector('.col-head .col-tools'); if(!row) return;
    var n=row.querySelector('.col-pk-n');
    var t=r.n+' of '+r.of;
    if(n&&n.textContent!==t){n.textContent=t;
      n.title=r.n+' of the '+r.of+' boxes have appeared';}
    function dis(q,v){
      var b=row.querySelector(q); if(!b) return;
      var s=v?'true':'false';
      if(b.getAttribute('aria-disabled')!==s) b.setAttribute('aria-disabled',s);
    }
    dis('.col-pk-back',r.n<=0);
    dis('.col-pk-next',r.n>=r.of);
    colSayPaint(sh);
  }
  /* what the row and an open Play options say, from the model now (an
     undo may have changed it) */
  function colPlaySync(sh){
    var cv=sh&&sh._cv; if(!cv) return;
    colPlayFollowPaint(sh,colPlayOpt(cv.model));
    if(colMenuEl&&colMenuEl._play===sh&&colMenuEl._sync) colMenuEl._sync();
  }
  /* the row's own Follow, pressed as the canvas has it */
  function colPlayFollowPaint(sh,o){
    var f=sh.el.querySelector('.col-tools .col-pk-follow'); if(!f) return;
    var v=o.follow?'true':'false';
    if(f.getAttribute('aria-pressed')!==v) f.setAttribute('aria-pressed',v);
  }
  /* one change of how it plays: kept, one undo step, nothing drawn again */
  function colPlaySet(model,k,v){
    var p=deep(model.play||{});p[k]=v;
    var n=colPlayNorm(p);
    if(JSON.stringify(n)===JSON.stringify(model.play||null)) return;
    if(n) model.play=n; else delete model.play;
    colSaveQuiet(model,true);
  }
  /* ---- Play OPTIONS: the entrance, a click or by itself, and Follow. Each
     choice is kept as it is made, and the menu stays up for the next */
  function colPlayMenu(anchor,sh){
    var again=colMenuEl&&colMenuEl._for===anchor;
    colMenuClose();
    if(again||!sh._cv) return;
    /* a door folded into More opens under More, not at the window's
       corner (ctAnchor, 64b) */
    var r=(typeof ctAnchor==='function'?ctAnchor(anchor):anchor)
      .getBoundingClientRect();
    var m=document.createElement('div');
    m.className='col-menu col-pmenu';m.setAttribute('role','menu');
    m.setAttribute('aria-label','Play options');
    m._for=anchor;m._play=sh;
    var rows=[];
    function head(t){
      var h=document.createElement('div');h.className='col-menu-h';
      h.textContent=t;m.appendChild(h);
    }
    function row(icon,word,role,on,pick,into){
      var b=document.createElement('button');
      b.type='button';b.className='col-menu-row';b.setAttribute('role',role);
      b.innerHTML=icon+'<span></span><i class="col-pm-ck">'+bic('tick')+'</i>';
      b.querySelector('span').textContent=word;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var cv=sh._cv; if(!cv) return;
        pick(cv.model);m._sync();
      });
      rows.push([b,on]);(into||m).appendChild(b);
      return b;
    }
    /* the six entrances two to a row, as the effect gallery shows them in
       tiles: the menu fits under its door on a 600px laptop */
    head('Each box comes in');
    var fxs=document.createElement('div');fxs.className='col-pm-fx';
    m.appendChild(fxs);
    colPlayFxs().forEach(function(fx){
      var w=fx;SEQ_FX.forEach(function(f){if(f[0]===fx) w=f[1];});
      row(fxIcon(fx),w,'menuitemradio',function(o){return o.fx===fx;},
        function(md){colPlaySet(md,'fx',fx);},fxs);
    });
    head('The next box');
    row(bic('next'),'On a click','menuitemradio',
      function(o){return o.st!=='after';},
      function(md){colPlaySet(md,'st','click');});
    row(bic('clock'),'By itself','menuitemradio',
      function(o){return o.st==='after';},
      function(md){colPlaySet(md,'st','after');});
    var lab=document.createElement('label');lab.className='col-pm-w';
    lab.innerHTML='<span>Seconds apart</span>';
    var inp=document.createElement('input');
    inp.type='number';inp.min='0.2';inp.max='20';inp.step='0.1';
    inp.setAttribute('aria-label','Seconds between boxes, by itself');
    inp.addEventListener('change',function(){
      var cv=sh._cv,v=parseFloat(inp.value); if(!cv) return;
      if(isFinite(v)) colPlaySet(cv.model,'w',v);
      m._sync();
    });
    lab.appendChild(inp);m.appendChild(lab);
    head('The view');
    row(bic('route'),'Follow each box','menuitemcheckbox',
      function(o){return !!o.follow;},
      function(md){colPlaySet(md,'follow',colPlayOpt(md).follow?0:1);});
    if(!motionOK()){
      var q=document.createElement('div');q.className='col-pm-calm';
      q.textContent='Animations are off because this computer is set to '
        +'reduce motion.';
      m.appendChild(q);
    }
    m._sync=function(){
      var cv=sh._cv; if(!cv) return;
      var o=colPlayOpt(cv.model);
      rows.forEach(function(x){
        var v=x[1](o)?'true':'false';
        if(x[0].getAttribute('aria-checked')!==v)
          x[0].setAttribute('aria-checked',v);
      });
      if(document.activeElement!==inp) inp.value=String(o.w);
      lab.classList.toggle('col-pm-off',o.st!=='after');
      colPlayFollowPaint(sh,o);
    };
    document.body.appendChild(m);
    colMenuEl=m;
    m._sync();
    m.style.maxHeight='none';   /* measured whole, then given its room */
    var mh=m.offsetHeight,mw=m.offsetWidth;
    var top=r.bottom+4,room=window.innerHeight-8-top;
    /* under its door, all the room there is (the menus' 60vh would hide
       Follow at 600px tall); above it only where there is more */
    if(mh>room&&r.top-12>room){top=Math.max(8,r.top-4-mh);room=r.top-12;}
    if(mh>room){top=Math.max(8,window.innerHeight-8-mh);
      room=window.innerHeight-16;}
    m.style.maxHeight=Math.max(160,Math.round(room))+'px';
    m.style.top=Math.round(top)+'px';
    m.style.left=Math.round(Math.max(6,Math.min(r.left,
      window.innerWidth-mw-6)))+'px';
    var first=m.querySelector('[aria-checked="true"]')
      ||m.querySelector('.col-menu-row');
    if(first) try{first.focus({preventScroll:true});}catch(e){first.focus();}
  }
  /* ---- SemCollect.play: the canvas of collection `name`, played from
     a script (and the browser tests) -- where it has got to */
  function colPlayDo(name,k,id){
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(name)];
    if(!sh) return null;
    if(k==='start') colPlayStart(sh);
    else if(k==='stop') colPlayEnd(sh);
    else if(k&&k!=='state') colPlayGo(sh,k,id);
    var P=sh._colPlay,cv=sh._cv;
    if(!P||!cv) return {on:false};
    var r=colPlayStep(colPlayOrder(cv),P.seq,'');
    return {on:true,seq:P.seq.slice(),n:r.n,of:r.of,
      pend:P.pend?P.pend.id:null,opt:colPlayOpt(cv.model)};
  }
