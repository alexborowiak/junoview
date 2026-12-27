/* 54-scroll-show.js: the scrolling version of a presentation.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The scrolling version of a presentation ----
     Every slide, fully built, one under the other, in an overlay you
     scroll: the same pages the PDF and the standalone export are made of
     (buildPrintRoot), scaled to the window's width. Each page's animated
     objects are held back until the page first scrolls into view, then
     play their entrance in build order, a beat apart, and stay. Scrolling
     back up replays nothing: a page is animated once.

     Nothing is stored; this is a way of showing the deck, not a property
     of it. Esc closes it and the arrow keys step a page. */
  var scrollShowEl=null,scrollShowIo=null,scrollShowKey=null;
  var scrollShowRail=null;
  var SCROLL_STAGGER=0.18;
  /* ---- The show's clicks, played as you scroll ----
     The page is built with the show's frames (printFrames: each slide
     painted by the show's renderer at every stop, as the standalone
     page's player shows them). A slide that has clicks plays them one
     after another the first time it comes into view: bullets arrive one
     by one, a focus is the point on its click, an exit leaves, a flip book
     turns. Each click waits for the one before it to finish. It ends where
     the show ends and stays there; scrolling back replays nothing. A slide
     with no clicks, and a flip book printed as several pages, play simple
     entrances instead. With reduced motion the last frame shows at once. */
  var scrollShowFrames={},scrollShowTimers=[];
  var SCROLL_BEAT_MIN=0.5,SCROLL_BEAT_GAP=0.25,SCROLL_BEAT_MAX=6;
  /* PURE. How long to wait on a click before the next: the longest
     entrance, exit or focus on it (its delay and its length, seconds,
     as CSS gives them), a short gap after it, never under a beat and
     never so long a page seems stuck. */
  function scrollBeat(times){
    var mx=0;
    (times||[]).forEach(function(t){if(t>mx) mx=t;});
    return Math.min(SCROLL_BEAT_MAX,Math.max(SCROLL_BEAT_MIN,mx)+SCROLL_BEAT_GAP);
  }
  function scrollCssSecs(v){
    var f=String(v||'').split(',')[0].trim(),n=parseFloat(f);
    if(!isFinite(n)) return 0;
    return /ms$/.test(f)?n/1000:n;
  }
  /* the frames, out of the root and kept by slide: [frame at click 0,
     at click 1, ...] for every slide the show clicks through */
  function scrollFramesTake(root){
    scrollShowFrames={};
    var box=root.querySelector('#jv-frames');
    if(!box) return;
    $$('.jv-frame',box).forEach(function(f){
      var si=f.getAttribute('data-jv-s'),k=+f.getAttribute('data-jv-k')||0;
      (scrollShowFrames[si]||(scrollShowFrames[si]=[]))[k]=f;
    });
    box.remove();
  }
  /* the page's slide becomes frame k's: what the room sees then */
  function scrollFrameShow(page,f){
    var mine=page.querySelector(':scope>.slide');
    var theirs=f&&f.querySelector(':scope>.slide');
    if(!mine||!theirs) return null;
    var c=theirs.cloneNode(true);
    mine.parentNode.replaceChild(c,mine);
    return c;
  }
  function scrollFramesArm(page,fr){
    page.dataset.frames='1';
    scrollFrameShow(page,fr[0]);
    page.dataset.armed='1';
  }
  function scrollFramesPlay(page){
    var fr=scrollShowFrames[page.getAttribute('data-jv-s')]||[];
    if(!motionOK()){
      var end=scrollFrameShow(page,fr[fr.length-1]);
      if(end){fxFinish(end);focusOver(end);}
      return;
    }
    var k=0,going=[],films=typeof flmScroll==='function'
      ?flmScroll(page,{}):null,filmFor=films?films.secs:0;
    function next(){
      k++;
      if(!scrollShowEl) return;
      var old=page.querySelector(':scope>.slide'),was=old&&focusWas(old);
      /* the last one is left whole, to be read */
      if(k>=fr.length){
        if(old&&focusOver(old)) focusGo(old,was,true);
        return;
      }
      var sl=scrollFrameShow(page,fr[k]);
      var times=[+fr[k].getAttribute('data-jv-l')||0];
      /* what is pointed out is looked at for a while */
      if(sl&&focusGo(sl,was).length) times.push(focusShown(sl)?2.2:0.8);
      if(sl) $$('[data-fx]',sl).forEach(function(el){fxer().go(el);});
      /* what moves along a path on this click, and what was still moving
         on the click before */
      if(sl&&typeof mopFrame==='function') times.push(mopFrame(sl,going));
      if(sl&&films) films=flmScroll(sl,films.on);
      if(sl) $$('[class*="an-anim-"]',sl).forEach(function(el){
        var cs=getComputedStyle(el);
        times.push(scrollCssSecs(cs.animationDelay)
          +scrollCssSecs(cs.animationDuration));
      });
      /* a drawing is seen to where it waits */
      scrollShowTimers.push(setTimeout(next,Math.max(scrollBeat(times),
        films?films.secs:0)*1000));
    }
    scrollShowTimers.push(setTimeout(next,
      Math.max(SCROLL_BEAT_MIN,filmFor)*1000));
  }
  /* ---- What sits between the slides ----
     Pages run edge to edge with a faint line between them, a strong one,
     none, or spaced cards with a gap and a shadow. The line is its own
     element between two pages, outside their zoom, so it is a real 1px (or
     2px) at every window width. It is drawn across the join in a
     see-through grey, so it reads on white slides and dark ones alike. A
     way of looking, like the scrolling page itself: remembered in this
     browser, never stored with the deck. */
  var SCROLL_SEP_KEY='junoview:deck:scrollsep';
  var SCROLL_SEPS=[['faint','Faint'],['strong','Strong'],
    ['none','None'],['gap','Spaced']];
  function scrollSepGet(){
    /* a logbook's pages are spaced, as paper is */
    if(typeof isLogbook==='function'&&isLogbook()) return 'gap';
    var v=lsGet(SCROLL_SEP_KEY)||'';
    for(var i=0;i<SCROLL_SEPS.length;i++)
      if(SCROLL_SEPS[i][0]===v) return v;
    return 'faint';
  }
  /* ---- Across, and the thumbnails along the bottom ----
     One setting for both scrolls, as the line between the slides is one
     choice for both: Down, or Across (View's Across tile, and the
     scrolling page's own pair). Across, a row of thumbnails runs along the
     bottom (54c-thumb-rail.js): hidden until you point at the bottom edge,
     kept up by its pin, or not there at all (View's Thumbnails tile). A
     way of looking: this browser's, never the deck's. */
  var SCROLL_DIR_KEY='junoview:deck:scrolldir';
  var SCROLL_RAIL_KEY='junoview:deck:scrollrail';
  var SCROLL_RAIL_KEEP_KEY='junoview:deck:scrollrail-keep';
  var scrollDirNow=null;
  /* read once and kept: every scroll, wheel and key asks */
  function scrollAcross(){
    /* a logbook's pages run down, as paper does */
    if(typeof isLogbook==='function'&&isLogbook()) return false;
    if(scrollDirNow===null) scrollDirNow=lsGet(SCROLL_DIR_KEY)==='across';
    return scrollDirNow;
  }
  function scrollAcrossSet(on){
    scrollDirNow=!!on;
    lsSet(SCROLL_DIR_KEY,on?'across':'',true);
  }
  function scrollRailOn(){return lsGet(SCROLL_RAIL_KEY)!=='off';}
  /* kept up unless its pin was turned off */
  function scrollRailKeep(){return lsGet(SCROLL_RAIL_KEEP_KEY)!=='0';}
  /* a vertical wheel along a row that runs across -- pure: how far to
     scroll it, or 0 to leave the wheel to the browser (a sideways swipe,
     Shift, a pinch, or a view that has height of its own to scroll) */
  function scrollWheelAlong(dx,dy,mode,mods,tallBy,wide){
    if(mods||Math.abs(dx)>=Math.abs(dy)||tallBy>1) return 0;
    return mode===1?dy*40:mode===2?dy*wide:dy;
  }
  function scrollSepShow(v){
    if(!scrollShowEl) return;
    scrollShowEl.setAttribute('data-sep',v);
    $$('.deck-scroll-sepb',scrollShowEl).forEach(function(b){
      b.setAttribute('aria-pressed',b.dataset.sep===v?'true':'false');});
  }
  function scrollSepSet(v){
    /* where you are stays where you are: the pages above you grow or
       lose their gaps, so hold the page in view and put it back */
    var body=scrollShowEl&&scrollShowEl.querySelector('.deck-scroll-body');
    var pages=scrollShowPages(),at=null,off=0;
    /* across, the page in the middle stays in the middle */
    if(body&&scrollShowIsAcross()){
      var ai=scrollShowAt(body,0);
      lsSet(SCROLL_SEP_KEY,v,true);
      scrollSepShow(v);
      scrollShowFit();
      scrollShowCentre(body,pages[ai]);
      scrollShowCount();
      return;
    }
    if(body){
      var top=body.scrollTop;
      pages.forEach(function(p){
        if(scrollShowPageTop(body,p)<=top+1) at=p;});
      if(at) off=top-scrollShowPageTop(body,at);
    }
    lsSet(SCROLL_SEP_KEY,v,true);
    scrollSepShow(v);
    scrollShowFit();
    if(body&&at) body.scrollTop=scrollShowPageTop(body,at)+off;
    scrollShowCount();
  }
  function scrollShowIsAcross(){
    return !!scrollShowEl&&scrollShowEl.getAttribute('data-dir')==='across';
  }
  /* the page the view is on: down, the last whose top is above a point
     `into` the view; across, the one nearest the middle */
  function scrollShowAt(body,into){
    var pages=scrollShowPages(),at=0;
    if(scrollShowIsAcross()){
      var r=body.getBoundingClientRect(),mid=r.left+r.width/2,best=1e9;
      pages.forEach(function(p,i){
        var b=p.getBoundingClientRect(),d=Math.abs(b.left+b.width/2-mid);
        if(d<best){best=d;at=i;}
      });
      return at;
    }
    var top=body.scrollTop+into;
    pages.forEach(function(p,i){if(scrollShowPageTop(body,p)<=top) at=i;});
    return at;
  }
  /* across: a page put in the middle of the view, at once */
  function scrollShowCentre(body,p){
    if(!body||!p) return;
    var r=body.getBoundingClientRect(),b=p.getBoundingClientRect();
    body.scrollLeft+=(b.left+b.width/2)-(r.left+r.width/2);
  }
  function scrollShowPages(){
    return scrollShowEl?$$('.print-page',scrollShowEl):[];
  }
  function scrollShowFit(){
    if(!scrollShowEl) return;
    var body=scrollShowEl.querySelector('.deck-scroll-body');
    var avail=(body?body.clientWidth:innerWidth)-48;
    /* across, a page is no taller than the view either */
    var ac=scrollShowIsAcross(),availH=(body?body.clientHeight:innerHeight)-48;
    scrollShowPages().forEach(function(p){
      var w=+p.dataset.pw||p.offsetWidth||1280;
      var h=+p.dataset.ph||p.offsetHeight||720;
      var z=Math.max(0.1,Math.min(1,avail/w));
      if(ac) z=Math.max(0.1,Math.min(z,availH/h));
      p.style.zoom=z.toFixed(4);
      /* the line above a page is as wide as the page is drawn; across, the
         line before it is as tall */
      var sep=p.previousElementSibling;
      if(sep&&sep.classList.contains('scroll-sep')){
        sep.style.width=ac?'':Math.round(w*z)+'px';
        sep.style.height=ac?Math.round(h*z)+'px':'';
      }
    });
  }
  function scrollShowArm(page,s){
    if(!s) return;
    /* the build ranks, so a page's things arrive a beat apart in the
       order the deck gives them */
    var orders=[];
    (s.annots||[]).forEach(function(a){
      if(a&&a.anim&&orders.indexOf(a.anim.order||0)<0)
        orders.push(a.anim.order||0);});
    orders.sort(function(x,y){return x-y;});
    var comes=page._comes=[];
    $$('.an-item[data-idx],.an-arrow-line[data-idx]',page).forEach(function(el){
      var raw=el.getAttribute('data-idx');
      if(raw==='t'||raw==='s') return;
      var a=(s.annots||[])[+raw];
      if(!a||!a.anim) return;
      var x=fxNow(a);
      if(x.t==='appear') return;             /* instant: nothing to hold */
      el.classList.add('an-prebuild','an-scrollin');
      comes.push({el:el,a:a,x:x,r:orders.indexOf(a.anim.order||0)});
    });
    page.dataset.armed=comes.length?'1':'';
  }
  function scrollShowPlay(page){
    if(page.dataset.played) return;
    page.dataset.played='1';
    if(page.dataset.frames){scrollFramesPlay(page);return;}
    if(!motionOK()){
      $$('.an-scrollin',page).forEach(function(el){
        el.classList.remove('an-prebuild','an-scrollin');});
      return;
    }
    if(typeof flmScroll==='function') flmScroll(page,{});
    (page._comes||[]).forEach(function(c){
      scrollShowTimers.push(setTimeout(function(){
        c.el.classList.remove('an-prebuild');
        if(!fxDef(c.x.t).js) fxWear(c.el,c.a,c.x);
        else if(!c.el.classList.contains('an-arrow-hit')) fxMark(c.el,c.x);
      },c.r*SCROLL_STAGGER*1000));
    });
  }
  /* A page's top measured in the body's scroll space. offsetTop is
     relative to the nearest positioned ancestor, which the scroll body is
     not, so it would include the bar above the body and "which page am I
     on" would run one page behind. */
  function scrollShowPageTop(body,p){
    return p.getBoundingClientRect().top-body.getBoundingClientRect().top
      +body.scrollTop;
  }
  function scrollShowCount(){
    if(!scrollShowEl) return;
    var body=scrollShowEl.querySelector('.deck-scroll-body');
    var out=scrollShowEl.querySelector('.deck-scroll-n');
    if(!body||!out) return;
    var pages=scrollShowPages(),at=scrollShowAt(body,body.clientHeight*0.35);
    out.textContent=(at+1)+' / '+pages.length;
    /* the thumbnails' mark follows */
    if(scrollShowRail&&typeof railMark==='function') railMark(scrollShowRail,at);
  }
  function scrollShowStep(d){
    if(!scrollShowEl) return;
    var body=scrollShowEl.querySelector('.deck-scroll-body');
    var pages=scrollShowPages(),at=scrollShowAt(body,10);
    var to=pages[Math.max(0,Math.min(pages.length-1,at+d))];
    if(to) to.scrollIntoView(scrollShowIsAcross()
      ?{behavior:'smooth',inline:'center',block:'nearest'}
      :{behavior:'smooth',block:'start'});
  }
  /* Down or Across, from the page's own bar; the page you are on stays
     the one you are on */
  function scrollShowDirSet(ac){
    if(!scrollShowEl) return;
    var body=scrollShowEl.querySelector('.deck-scroll-body');
    var at=body?scrollShowAt(body,10):0;
    scrollAcrossSet(ac);
    scrollShowDirShow();
    scrollShowFit();
    var p=scrollShowPages()[at];
    if(body&&p){
      if(ac){body.scrollTop=0;scrollShowCentre(body,p);}
      else {body.scrollLeft=0;body.scrollTop=scrollShowPageTop(body,p);}
    }
    scrollShowCount();
    if(typeof svSyncBtns==='function') svSyncBtns();
  }
  /* the bar's pair and the thumbnails, drawn from the setting */
  function scrollShowDirShow(){
    if(!scrollShowEl) return;
    var ac=scrollAcross();
    scrollShowEl.setAttribute('data-dir',ac?'across':'down');
    $$('.deck-scroll-dirb',scrollShowEl).forEach(function(b){
      b.setAttribute('aria-pressed',
        (b.dataset.dir==='across')===ac?'true':'false');});
    var tb=scrollShowEl.querySelector('.deck-scroll-railb');
    if(tb){
      tb.hidden=!ac;
      tb.setAttribute('aria-pressed',scrollRailOn()?'true':'false');
    }
    if(typeof railShowFor==='function') railShowFor(scrollShowEl,scrollShowRail);
  }
  function closeScrollShow(){
    if(!scrollShowEl) return;
    if(scrollShowIo){scrollShowIo.disconnect();scrollShowIo=null;}
    scrollShowTimers.forEach(clearTimeout);scrollShowTimers=[];
    scrollShowFrames={};
    scrollShowRail=null;
    if(scrollShowKey){
      document.removeEventListener('keydown',scrollShowKey,true);
      window.removeEventListener('resize',scrollShowFit);
      scrollShowKey=null;
    }
    scrollShowEl.remove();scrollShowEl=null;
    /* the keyboard goes back to the slide */
    if(mode==='edit'&&!deckEl.hidden) stage.focus({preventScroll:true});
  }
  function openScrollShow(){
    if(!(pres.slides||[]).length){toast('No slides yet');return;}
    closeScrollShow();
    flushTextEdits();
    var ents=outputSlides();
    /* with the show's frames, which the pages then play */
    var root=buildPrintRoot({frames:true,nolinks:1});
    scrollFramesTake(root);
    /* it is a scrolling page now, not the print root: the id goes so a
       later print or export builds its own without deleting this one */
    root.removeAttribute('id');
    /* Build the version the show would play. outputSlides is the export's
       list and never consults slideSkipped, so a rehearsal cut cannot trim
       a PDF. This is a way of playing, so a slide the strip marks "not
       shown" is not a page here either. The pages are dropped after the
       build so the explode-a-flip-book arithmetic is untouched. */
    if(typeof slideSkipped==='function'){
      var pgs=$$('.print-page',root),keep=[];
      ents.forEach(function(e,i){
        if(slideSkipped(e.i)){if(pgs[i]) pgs[i].remove();}
        else keep.push(e);});
      ents=keep;
    }
    /* every slide hidden, or not in this show: no page to scroll */
    if(!ents.length){
      root.remove();scrollShowFrames={};
      toast('Every slide is hidden');return;}
    root.classList.add('scroll-root');
    var ov=document.createElement('div');
    ov.className='deck-scroll';ov.id='deck-scroll';
    var bar=document.createElement('div');bar.className='deck-scroll-bar';
    var t=document.createElement('span');t.className='deck-scroll-t';
    t.textContent=t.title=pres.name||'presentation';
    var n=document.createElement('span');n.className='deck-scroll-n';
    var x=document.createElement('button');x.className='dbtn';
    x.innerHTML=bic('exit')+' Close';x.title='Esc';
    x.addEventListener('click',function(e){e.stopPropagation();closeScrollShow();});
    /* between the slides: four worded choices, one pressed */
    var sg=document.createElement('span');sg.className='deck-scroll-sep';
    sg.setAttribute('role','group');sg.setAttribute('aria-label','Between slides');
    var sgl=document.createElement('span');sgl.className='deck-scroll-seplab';
    sgl.textContent='Between slides';
    sg.appendChild(sgl);
    SCROLL_SEPS.forEach(function(o){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn deck-scroll-sepb';b.dataset.sep=o[0];
      b.innerHTML='<span class="deck-scroll-sw" aria-hidden="true"></span>'+o[1];
      b.addEventListener('click',function(e){
        e.stopPropagation();scrollSepSet(o[0]);});
      sg.appendChild(b);
    });
    /* which way it runs (two worded choices, one pressed) and, across, the
       thumbnails along the bottom */
    var dg=document.createElement('span');dg.className='deck-scroll-sep';
    dg.setAttribute('role','group');dg.setAttribute('aria-label','Scroll');
    [['down','scrollview','Down'],['across','scrollacross','Across']]
      .forEach(function(o){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn deck-scroll-sepb deck-scroll-dirb';
        b.dataset.dir=o[0];
        b.innerHTML=bic(o[1])+' '+o[2];
        b.addEventListener('click',function(e){
          e.stopPropagation();scrollShowDirSet(o[0]==='across');});
        dg.appendChild(b);
      });
    var rb=document.createElement('button');
    rb.type='button';rb.className='dbtn deck-scroll-sepb deck-scroll-railb';
    rb.innerHTML=bic('thumbrail')+' Thumbnails';
    rb.title='Thumbnails along the bottom';
    rb.addEventListener('click',function(e){
      e.stopPropagation();
      lsSet(SCROLL_RAIL_KEY,scrollRailOn()?'off':'',true);
      railKeepChanged();
    });
    dg.appendChild(rb);
    bar.appendChild(t);bar.appendChild(n);bar.appendChild(sg);bar.appendChild(dg);
    bar.appendChild(x);
    var body=document.createElement('div');body.className='deck-scroll-body';
    body.appendChild(root);
    ov.appendChild(bar);ov.appendChild(body);
    document.body.appendChild(ov);
    scrollShowEl=ov;
    scrollSepShow(scrollSepGet());
    var pages=scrollShowPages();
    /* the thumbnails, one per page; a click puts that page in the middle */
    if(typeof railMake==='function'){
      scrollShowRail=railMake(ov,null);
      scrollShowRail.pick=function(i){
        var p=scrollShowPages()[i];
        if(!p) return;
        if(scrollShowIsAcross()) scrollShowCentre(body,p);
        else body.scrollTop=scrollShowPageTop(body,p);
        scrollShowCount();
      };
    }
    pages.forEach(function(p,i){
      p.dataset.pw=String(p.offsetWidth||1280);
      p.dataset.ph=String(p.offsetHeight||720);
      /* a slide the show clicks through, on a page of its own, plays the
         show's frames; anything else gets simple entrances */
      var si=p.getAttribute('data-jv-s'),fr=scrollShowFrames[si];
      var once=ents.filter(function(e){return String(e.i)===si;}).length===1;
      if(fr&&fr.length>1&&once) scrollFramesArm(p,fr);
      else scrollShowArm(p,ents[i]&&ents[i].s);
      /* the line goes between this page and the one before */
      if(i){
        var sep=document.createElement('div');sep.className='scroll-sep';
        sep.setAttribute('aria-hidden','true');
        p.parentNode.insertBefore(sep,p);
      }
    });
    scrollShowDirShow();
    if(scrollShowRail) railFill(scrollShowRail,ents.map(function(en,i){
      return {k:en.i,s:en.s,num:(typeof slideNo==='function')?slideNo(en.i)
        :i+1,run:null,hid:false};}),0);
    scrollShowFit();
    /* across, a wheel turned the ordinary way goes along (54b's rule) */
    body.addEventListener('wheel',function(e){
      if(!scrollShowIsAcross()) return;
      var by=scrollWheelAlong(e.deltaX,e.deltaY,e.deltaMode,
        e.ctrlKey||e.metaKey||e.shiftKey||e.altKey,
        body.scrollHeight-body.clientHeight,body.clientWidth);
      if(!by) return;
      body.scrollLeft+=by;e.preventDefault();
    },{passive:false});
    if(window.IntersectionObserver){
      scrollShowIo=new IntersectionObserver(function(es){
        es.forEach(function(e){
          if(!e.isIntersecting) return;
          scrollShowPlay(e.target);
          scrollShowIo.unobserve(e.target);
        });
      },{root:body,threshold:0.3});
      pages.forEach(function(p){scrollShowIo.observe(p);});
    } else pages.forEach(scrollShowPlay);
    body.addEventListener('scroll',scrollShowCount);
    scrollShowCount();
    scrollShowKey=function(e){
      if(!scrollShowEl) return;
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();
        closeScrollShow();return;}
      /* the arrows a clicker sends step a page too, as the show does */
      if(e.key==='ArrowDown'||e.key==='PageDown'||e.key===' '
         ||e.key==='ArrowRight'){
        e.preventDefault();e.stopPropagation();scrollShowStep(1);}
      else if(e.key==='ArrowUp'||e.key==='PageUp'||e.key==='ArrowLeft'){
        e.preventDefault();e.stopPropagation();scrollShowStep(-1);}
      else if(e.key==='Home'||e.key==='End'){
        e.preventDefault();e.stopPropagation();
        scrollShowStep((e.key==='End'?1:-1)*scrollShowPages().length);}
      /* no other key is for the slide this page covers: Delete would take
         what is selected there. A save goes through */
      else if(!((e.ctrlKey||e.metaKey)&&/^s$/i.test(e.key))){
        if(e.key==='F5') e.preventDefault();
        e.stopPropagation();}
    };
    document.addEventListener('keydown',scrollShowKey,true);
    window.addEventListener('resize',scrollShowFit);
    x.focus();
  }
  function scrollShowBoot(){
    var row=$('#pl-scroll');
    if(row) row.addEventListener('click',function(e){
      e.stopPropagation();
      var pm=$('#play-menu'); if(pm&&!pm.hidden) overlayHide(pm);
      openScrollShow();
    });
  }
