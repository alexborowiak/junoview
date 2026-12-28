/* 54c-thumb-rail.js: the thumbnails along the bottom while the slides run
   across. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- The thumbnails along the bottom ----
     Across, the slides run off both sides of the view and the strip down
     the left is a column again, so a row of small slides along the foot
     of the view is the map that runs the same way. One builder serves both
     scrolls, the editor's Scroll view (54b) and the scrolling page (54),
     each giving it its pages and what a click on one does.

     Kept up by default, in the layout: the page is fitted to the room left
     above it. With its pin off the row waits below the view and comes up
     when the pointer reaches the bottom edge (a strip a few pixels tall,
     as the sheet tabs' auto-hide has), or while the keyboard is in it, and
     goes a moment after the pointer leaves. View's Thumbnail row turns it
     off.

     Where the sheet tabs hide themselves too, the bottom edge is one edge:
     the strip that raises the tabs raises the thumbnails above them, and
     pointing at either keeps both up (shtPeek, 57c). Kept up, the row
     stops short of a pane docked on the right, as the page does.

     A thumbnail is the strip's own drawing (miniDiagram), drawn only once
     it scrolls near the row's view and again only when its slide, or what
     every slide wears, has changed (svSig, the scroll view's own test). A
     section's or a part's name heads its run in a talk that has more than
     one. The row is one Tab stop, as the sheet tabs are: Left and Right go
     along it, Home and End to its ends, Enter goes to the slide, and
     Escape goes back to the page. */
  var RAIL_H=54;                  /* a thumbnail's height: --svr-th-h */
  var svRail=null;
  function railMake(host,before){
    var el=document.createElement('div');
    el.className='sv-rail';el.hidden=true;
    el.setAttribute('role','group');el.setAttribute('aria-label','Slides');
    var list=document.createElement('div');list.className='svr-list';
    var pin=document.createElement('button');
    pin.type='button';pin.className='dbtn svr-pin';
    pin.setAttribute('aria-pressed','false');
    pin.innerHTML=bic('pin')+' Keep shown';
    pin.title='Keep the thumbnails on screen';
    el.appendChild(list);el.appendChild(pin);
    var hot=document.createElement('div');
    hot.className='sv-rail-hot';hot.hidden=true;
    hot.setAttribute('aria-hidden','true');
    host.insertBefore(el,before||null);
    host.insertBefore(hot,before||null);
    var rail={el:el,list:list,pin:pin,hot:hot,items:[],at:-1,sig:'',
      pick:null,peekT:null,paintF:0,host:host};
    list.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('.svr-th');
      if(!b||!rail.pick) return;
      e.stopPropagation();
      rail.pick(+b.dataset.at);
    });
    /* a press on the row is the row's: no marquee starts behind it */
    el.addEventListener('mousedown',function(e){e.stopPropagation();});
    list.addEventListener('keydown',function(e){railKey(rail,e);});
    /* a wheel turned over it goes along it */
    list.addEventListener('wheel',function(e){
      if(list.scrollWidth<=list.clientWidth||e.ctrlKey||e.metaKey
         ||Math.abs(e.deltaX)>=Math.abs(e.deltaY)) return;
      list.scrollLeft+=e.deltaMode===1?e.deltaY*40:e.deltaY;
      e.preventDefault();
    },{passive:false});
    list.addEventListener('scroll',function(){railPaintSoon(rail);},
      {passive:true});
    pin.addEventListener('click',function(e){
      e.stopPropagation();
      lsSet(SCROLL_RAIL_KEEP_KEY,scrollRailKeep()?'0':'1',true);
      railKeepChanged();
    });
    function peekOn(){railPeek(rail,true);}
    function peekOff(){railPeek(rail,false);}
    hot.addEventListener('mouseenter',peekOn);
    hot.addEventListener('mouseleave',peekOff);
    el.addEventListener('mouseenter',peekOn);
    el.addEventListener('mouseleave',peekOff);
    el.addEventListener('focusin',function(e){
      if(e.target&&e.target.matches&&e.target.matches(':focus-visible'))
        peekOn();
    });
    el.addEventListener('focusout',peekOff);
    return rail;
  }
  /* the row's own: up while pointed at or the keyboard is in it, down a
     moment after (the sheet bar's 700 ms) */
  function railHeld(rail){
    return !!rail&&!rail.el.hidden&&(rail.el.matches(':hover')
      ||!!rail.el.querySelector(':focus-visible'));
  }
  function railPeekSet(rail,on){
    if(!rail) return;
    clearTimeout(rail.peekT);
    if(on){rail.el.classList.add('peek');railPaintSoon(rail);return;}
    rail.peekT=setTimeout(function(){
      var bar=$('#deck-sheets');
      var held=railHeld(rail)||(rail===svRail
        &&deckEl.classList.contains('sheets-auto')&&!!bar
        &&bar.matches(':hover'));
      if(held){railPeekSet(rail,false);return;}
      rail.el.classList.remove('peek');
    },700);
  }
  function railPeek(rail,on){
    railPeekSet(rail,on);
    /* the editor's, with the sheet tabs hidden as well: one bottom edge */
    if(on&&rail===svRail&&deckEl.classList.contains('sheets-auto'))
      dockFly('bottom','openpane',false);
  }
  /* the pages, as a row: `items` are {k: the slide, s: it, num: its number
     on screen, run: its run's key, name and colour}. Drawn again only when
     the row would change; the mark moves on its own */
  function railFill(rail,items,at){
    var pg=pageOf(),W=Math.max(24,Math.round(RAIL_H*pg.aw/pg.ah));
    var runs={},nr=0;
    items.forEach(function(it){
      if(it.run&&!runs[it.run.key]){runs[it.run.key]=1;nr++;}});
    var sig=JSON.stringify([W,nr>1,items.map(function(it){
      return [it.k,it.num,it.hid?1:0,it.s.page||0,
        it.run?[it.run.key,it.run.name,it.run.color]:0];})]);
    if(sig!==rail.sig){
      rail.sig=sig;rail.at=-1;
      var keep=rail.list.scrollLeft;
      rail.list.textContent='';
      rail.list.style.setProperty('--svr-th-w',W+'px');
      var last=null;
      rail.items=items.map(function(it,i){
        if(nr>1&&it.run&&it.run.key!==last){
          var h=document.createElement('span');h.className='svr-run';
          h.textContent=it.run.name||'';h.title=it.run.name||'';
          if(it.run.color) h.style.setProperty('--run-c',it.run.color);
          rail.list.appendChild(h);
        }
        last=it.run?it.run.key:null;
        var b=document.createElement('button');
        b.type='button';b.className='svr-th'+(it.hid?' hid':'');
        /* as wide as this slide's own page */
        var pgI=pageOf(it.s);
        b.style.setProperty('--svr-th-w',
          Math.max(24,Math.round(RAIL_H*pgI.aw/pgI.ah))+'px');
        b.dataset.at=String(i);b.tabIndex=-1;
        var t='';
        try{t=slideHeading(it.s)||slideTitle(it.s)||'';}catch(err){t='';}
        b.setAttribute('aria-label','Slide '+it.num+(t?': '+t:''));
        b.title=it.num+(t?'  '+t:'');
        var ph=document.createElement('span');
        ph.className='mini-diagram free svr-mini';
        if(typeof pageBgOf==='function') ph.style.background=pageBgOf(it.s);
        b.appendChild(ph);
        var n=document.createElement('b');n.className='svr-n';
        n.textContent=String(it.num);
        b.appendChild(n);
        rail.list.appendChild(b);
        return {k:it.k,s:it.s,b:b,sig:''};
      });
      rail.list.scrollLeft=keep;
    }
    railMark(rail,at);
    railPaintSoon(rail);
  }
  /* the one you are on: lit, the row's Tab stop, and in the row's view
     (the row scrolls; the page never does for it) */
  function railMark(rail,at){
    if(!rail||!rail.items.length) return;
    at=Math.max(0,Math.min(rail.items.length-1,at));
    var was=rail.items[rail.at],it=rail.items[at];
    var had=!!(was&&was.b===document.activeElement);
    if(was&&was!==it){
      was.b.classList.remove('on');was.b.tabIndex=-1;
      was.b.removeAttribute('aria-current');
    }
    it.b.classList.add('on');it.b.tabIndex=0;
    it.b.setAttribute('aria-current','true');
    rail.at=at;
    if(had&&was!==it) try{it.b.focus({preventScroll:true});}catch(e){}
    railInView(rail,it.b);
  }
  function railInView(rail,b){
    var l=rail.list,x=b.offsetLeft,w=b.offsetWidth;
    if(x>=l.scrollLeft&&x+w<=l.scrollLeft+l.clientWidth) return;
    l.scrollLeft=Math.max(0,x-(l.clientWidth-w)/2);
  }
  /* the row's keys: along it, never the slides behind it (the editor's
     own Left and Right step those) */
  function railKey(rail,e){
    var b=e.target.closest&&e.target.closest('.svr-th');
    if(!b||e.ctrlKey||e.metaKey||e.altKey) return;
    var i=+b.dataset.at,to=-1,k=e.key;
    if(k==='ArrowLeft'||k==='ArrowUp') to=Math.max(0,i-1);
    else if(k==='ArrowRight'||k==='ArrowDown')
      to=Math.min(rail.items.length-1,i+1);
    else if(k==='Home') to=0;
    else if(k==='End') to=rail.items.length-1;
    else if(k==='Escape'){
      if(rail===svRail) try{stage.focus({preventScroll:true});}catch(err){}
      else return;
    }
    else if(k==='Enter'||k===' '){
      e.preventDefault();e.stopPropagation();
      if(rail.pick) rail.pick(i);
      return;
    }
    else return;
    e.preventDefault();e.stopPropagation();
    if(to<0) return;
    var nb=rail.items[to].b;
    b.tabIndex=-1;nb.tabIndex=0;
    try{nb.focus({preventScroll:true});}catch(err){nb.focus();}
    railInView(rail,nb);
  }
  /* the thumbnails near the row's view, drawn: a frame's worth at a time */
  function railPaintSoon(rail){
    if(!rail||rail.paintF) return;
    rail.paintF=requestAnimationFrame(function(){
      rail.paintF=0;
      if(railPaint(rail,8)) railPaintSoon(rail);
    });
  }
  function railPaint(rail,limit){
    if(!rail||rail.el.hidden||!rail.el.isConnected||!pres) return 0;
    var r=rail.list.getBoundingClientRect(),reach=300,done=0;
    if(!r.width) return 0;
    var deck=svDeckSig(),pg=pageOf();
    var W=Math.max(24,Math.round(RAIL_H*pg.aw/pg.ah));
    rail.items.some(function(it){
      var b=it.b.getBoundingClientRect();
      if(b.right<r.left-reach||b.left>r.right+reach) return false;
      var sig=svSig(it.k,deck)+'|'+W;
      if(it.sig===sig) return false;
      var keep={paint:paintSlide,h:miniHNow},m=null;
      miniHNow=RAIL_H;
      try{m=miniDiagram(it.s);}
      catch(err){m=document.createElement('span');m.className='mini-diagram free';}
      finally{paintSlide=keep.paint;miniHNow=keep.h;}
      m.classList.add('svr-mini');
      m.setAttribute('aria-hidden','true');
      it.b.replaceChild(m,it.b.firstChild);
      it.sig=sig;
      done++;
      return done>=limit;
    });
    return done;
  }
  /* shown, kept up, or waiting below: from the settings, on its frame --
     the deck (editor) or the scrolling page. True when what the layout
     holds has changed, so the page wants fitting again */
  function railState(rail,on,frame){
    if(!rail) return false;
    var keep=on&&scrollRailKeep(),was=rail.el.hidden?'':
      (rail.el.classList.contains('kept')?'kept':'auto');
    rail.el.hidden=!on;
    rail.hot.hidden=!on||keep;
    rail.el.classList.toggle('kept',keep);
    rail.el.classList.toggle('auto',on&&!keep);
    rail.pin.setAttribute('aria-pressed',keep?'true':'false');
    if(!on){clearTimeout(rail.peekT);rail.el.classList.remove('peek');}
    if(frame) frame.classList.toggle('svr-kept',keep);
    var now=on?(keep?'kept':'auto'):'';
    return (now==='kept')!==(was==='kept');
  }
  /* ---- the editor's row: Scroll view, across (54b) -------------------- */
  /* the column's pages (svShown: a slide's versions are one page), each
     with its run, named as the sheet tabs name them: a section or a part
     by its name, the talk's own slides by the talk's */
  function svRailItems(){
    var talk=(typeof partOwnBase==='function')?partOwnBase():(pres.name||'');
    var runOf=[],own=0;
    sectionRuns().forEach(function(r){
      if(!r.id) own++;
      var run={key:r.id||(':'+own),
        name:r.id?r.name:(own===1?talk:talk+' ('+own+')'),
        color:(r.id&&typeof sectionColorFor==='function')
          ?(sectionColorFor(pres.slides[r.at]||{sec:r.id})||''):''};
      for(var k=r.at;k<r.at+r.n;k++) runOf[k]=run;
    });
    return svShown().map(function(k,i){
      return {k:k,s:pres.slides[k],num:i+1,run:runOf[k]||null,
        hid:typeof slideSkipped==='function'&&slideSkipped(k)};
    });
  }
  /* the Thumbnails panel, up along the bottom: it is that row already */
  function svFilmFoot(){
    return dockSide('film')==='bottom'&&dockHas('film')
      &&!deckEl.classList.contains('strip-off');
  }
  function svRailOn(){
    return !!svRail&&svActive()&&scrollAcross()&&scrollRailOn()
      &&!svFilmFoot();
  }
  /* svAfterRender's, every render: true when the page wants a new fit */
  function svRailSync(){
    if(!svRail) return false;
    var on=svRailOn(),moved=railState(svRail,on,deckEl);
    deckEl.classList.toggle('svr-on',on);
    if(!on) return moved;
    var items=svRailItems(),at=0;
    items.forEach(function(it,i){if(it.k===cur) at=i;});
    railFill(svRail,items,at);
    return moved;
  }
  /* the pin, or the Thumbnails tile: both rows follow, and the page has
     the room it is given */
  function railKeepChanged(){
    if(svRail&&svRailSync()) applyZoom();
    if(typeof scrollShowDirShow==='function'&&scrollShowEl){
      scrollShowDirShow();scrollShowFit();scrollShowCount();
    }
    if(typeof svSyncBtns==='function') svSyncBtns();
  }
  /* ---- the scrolling page's row (54) ----------------------------------- */
  function railShowFor(frame,rail){
    if(!rail) return;
    var on=scrollAcross()&&scrollRailOn();
    railState(rail,on,frame);
    /* ...and, as in the editor, they are the row's scrollbar */
    frame.classList.toggle('svr-on',on);
    if(on) railPaintSoon(rail);
  }
  function railBoot(){
    var wrap=$('#deck-stagewrap');
    if(!wrap) return;
    svRail=railMake(wrap,$('#deck-next'));
    svRail.el.id='sv-rail';svRail.hot.id='sv-rail-hot';
    svRail.pick=function(i){
      var it=svRail.items[i];
      if(!it||!pres.slides[it.k]) return;
      /* the page is brought into view (svReveal) and the slide selected as
         a thumbnail click selects it */
      if(it.k!==cur) go(it.k);
      var layer=stage.querySelector('.annot-layer');
      if(layer) selectAnnot(layer,null);
      slidePicked=true;
    };
  }
