/* 57z-tab-look.js: another file's page, drawn for a look.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- What a look at a tab shows ----
     app.js (LOOKING at another TAB) hears the mouse rest on a tab and puts
     a box over the page; this draws the tab's file in it. It is drawn,
     never opened: `pres` is another deck only inside lkPaint, for as long
     as one page takes to draw, as the Open dialog's previews do it, and
     the page is fillPrintPage's (what a PDF of that slide would be).
     Nothing in the box can be pressed (inert), and it goes with the look.
       presentation  its slides, from the one you left, one under the next
       logbook       its pages, the same way
       starboard     the board at its starting point, its own background
       notes         its notes page (59b's board)
       project       its files' first pages
       picture, references, text, All images   the project's own page of it
       a section's or a part's tab   its slides in this presentation
       collection    its feed, raised by app.js as a notebook is ({stem}) */
  function lkWhat(s){
    if(s.k==='sh'){
      var t=shtTabFor(s.id);
      if(!t) return null;
      if(t.project) return t.deck?{name:t.deck}:{file:t.key};
      if(t.member) return t.missing?null:{name:t.deck};
      return {run:t};
    }
    if(s.k==='pf') return {file:s.id};
    return {name:s.id};
  }
  /* on screen now, so there is nothing to look at */
  function lkHere(s){
    var w=lkWhat(s);
    if(!w) return true;
    /* a collection's feed on screen is its tab's page: a look at it would
       lie over itself and stay lit beside the next file opened */
    if(deckEl.hidden&&w.name&&typeof colKey==='function'
       &&(window.SemApp||{}).active===colKey(w.name)
       &&!document.body.classList.contains('welcoming')) return true;
    if(deckEl.hidden) return false;
    if(w.run) return !!w.run.on;
    if($('#deck-folder')) return false;   /* File control is over the file */
    if(w.file) return projPageKey===w.file;
    if(projPageKey) return false;
    var bn=binderOn();
    return pres.name===w.name||(!projOn()&&!!bn&&bn===w.name);
  }
  function lkEl(cls,host){
    var d=document.createElement('div');d.className=cls;
    if(host) host.appendChild(d);
    return d;
  }
  /* one page of deck `d`, drawn as an export draws it, and every variable
     that drawing reads put back. It is drawn at its own size and zoomed
     after: what drawing measures (the height its words are a share of, the
     room a box has) is measured on the screen, zoom and all. */
  function lkPaint(d,s,k,page,nat){
    var kp=pres,m=mode,rc=revealCount,c=cur,sa=selAnnot,ss=selSet,ff=flipForce,
      ps=paintSlide,pa=printAll,z=page.style.zoom;
    var ok=true;
    page.style.zoom='';
    try{
      pres=d;mode='view';revealCount=99999;cur=k;selAnnot=null;selSet=[];
      var bk=slideBook(s);
      flipForce=bk?(bk.at||0):null;printAll=1;
      fillPrintPage(page,s,k,pageOf(s),nat[1]);
    }catch(err){
      ok=false;
      if(window.console&&console.error)
        console.error('Junoview: slide '+(k+1)+' could not be drawn',err);
    }finally{
      pres=kp;mode=m;revealCount=rc;cur=c;selAnnot=sa;selSet=ss;flipForce=ff;
      paintSlide=ps;printAll=pa;page.style.zoom=z;
    }
    $$('[id]:not(svg,svg *),[contenteditable]',page).forEach(function(n){
      n.removeAttribute('id');n.removeAttribute('contenteditable');});
    $$('.sel,.grpsel',page).forEach(function(n){
      n.classList.remove('sel','grpsel','an-grouped');});
    $$('.an-grpframe',page).forEach(function(n){n.remove();});
    $$('video,audio',page).forEach(function(md){
      try{md.pause();}catch(e){}
      md.removeAttribute('autoplay');md.muted=true;});
    /* its arrows are drawn again when a figure has been fitted, after this
       returns: against its own deck (svArrowsSoon) */
    $$('.annot-layer',page).forEach(function(l){l._lookPres=d;});
    if(typeset) typeset(page);
    return ok;
  }
  /* something read of another deck: `pres` is `d` while `fn` runs */
  function lkWith(d,fn){
    var kp=pres,ps=paintSlide;
    try{pres=d;return fn();}
    finally{pres=kp;paintSlide=ps;}
  }
  /* slides `from` to `to`, one under the next, the box scrolled to `at`.
     Each is drawn as it comes near: the one you see first, now. `after`:
     told of each page once it is drawn */
  function lkSlides(host,d,at,from,to,after){
    var slides=d.slides||[];
    from=Math.max(0,from||0);to=Math.min(slides.length,to==null?slides.length:to);
    if(to<=from) return null;
    var paper=lkWith(d,function(){return isLogbook();});
    host.classList.add('tab-look-slides');
    var W=host.clientWidth,H=host.clientHeight,pad=paper?22:18;
    var todo=[],first=null;
    for(var k=from;k<to;k++){
      var s=slides[k],g=lkWith(d,function(){
        return {nat:svPageSize(s),bg:pageBgOf(s)};});
      var ar=g.nat[0]/g.nat[1];
      /* a page read down the window; a slide whole in it */
      var w=paper||ar<0.9?Math.min(W-2*pad,900)
        :Math.min(W-2*pad,(H-2*pad)*ar);
      var slot=lkEl('sv-pic lk-pic',host);
      slot.style.width=w.toFixed(1)+'px';
      slot.style.height=(w/ar).toFixed(1)+'px';
      slot.style.setProperty('--page-bg',g.bg);
      slot.style.background=g.bg;
      if(pageIsLight(g.bg)) slot.classList.add('page-light');
      todo.push({el:slot,s:s,k:k,nat:g.nat,w:w});
      if(k===at) first=slot;
    }
    first=first||todo[0].el;
    function paint(x){
      if(x.done||!x.el.isConnected) return;
      x.done=true;
      var pg=lkEl('print-page',x.el);
      pg.style.width=x.nat[0]+'px';pg.style.height=x.nat[1]+'px';
      pg.style.zoom=(x.w/x.nat[0]).toFixed(4);
      lkPaint(d,x.s,x.k,pg,x.nat);
      if(after) after(pg);
    }
    host.scrollTop=first.offsetTop-pad;
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(!e.isIntersecting) return;
        io.unobserve(e.target);
        todo.forEach(function(x){if(x.el===e.target) paint(x);});
      });
    },{root:host,rootMargin:'400px 0px'});
    todo.forEach(function(x){
      if(x.el===first) paint(x); else io.observe(x.el);});
    return {scroll:host,end:function(){io.disconnect();}};
  }
  /* a board at its starting point: the frame placed so that view fills the
     box, the board's own ground and grid under it */
  function lkBoard(host,d){
    var s=d.slides[0];
    var W=host.clientWidth,H=host.clientHeight;
    var g=lkWith(d,function(){
      var l=d.sbl||{},bg=pageBgOf(s);
      return {nat:svPageSize(s),st:sbStart(),bg:bg,l:l,
        light:pageIsLight(bg)};
    });
    var ar=g.nat[0]/g.nat[1],fw=Math.min((W-16)/(g.st.w/100),
      (H-16)*ar/(g.st.w/100));
    var x=W/2-(g.st.x+g.st.w/2)/100*fw,y=H/2-(g.st.y+g.st.w/2)/100*fw/ar;
    var step=Math.max(6,fw/24*(g.l.gs||1));
    while(step<18) step*=2;
    host.classList.add('tab-look-board');
    host.style.background=lkWith(d,function(){
      var q=sbGridLayers(g.l,g.light,step,x,y);
      return (q?q+',':'')+g.bg;});
    var slot=lkEl('sv-pic lk-board'+(g.light?' page-light':''),host);
    slot.style.setProperty('--page-bg',g.bg);
    slot.style.left=x.toFixed(1)+'px';slot.style.top=y.toFixed(1)+'px';
    slot.style.width=fw.toFixed(1)+'px';slot.style.height=(fw/ar).toFixed(1)+'px';
    var pg=lkEl('print-page',slot);
    pg.style.width=g.nat[0]+'px';pg.style.height=g.nat[1]+'px';
    pg.style.zoom=(fw/g.nat[0]).toFixed(4);
    lkPaint(d,s,0,pg,g.nat);
    /* the ground and the grid are the box's, so the frame draws neither */
    $$('.slide',pg).forEach(function(n){
      n.style.setProperty('background','transparent','important');});
    return {scroll:host};
  }
  /* a notes page as it stands: the board, with nothing to write in */
  function lkNotes(host,name){
    host.classList.add('tab-look-notes');
    var h=lkEl('deck-notes',host);
    jnBoard(h,{kind:'page',pages:function(){return [name];}});
    return {scroll:h.querySelector('.jn-main')||h,
      end:function(){h.innerHTML='';}};
  }
  /* a project's picture, references, text or list of pictures: the page
     its tab opens */
  function lkFile(host,bn,key){
    if(!bn) return null;
    host.classList.add('tab-look-file');
    var ov=lkEl('deck-parts deck-pfile',host),col=lkEl('ct-col pfp-col',ov);
    if(key==='g:images') projImagesPage(col,bn);
    else if(key.indexOf('a:')===0){
      if(!albGet(bn,key.slice(2))) return null;
      projImagesPage(col,bn,key.slice(2));
    } else {
      var f=projFile(bn,key.slice(2));
      if(!f) return null;
      var k=projKindOf(f);
      if(k==='image') projImagePage(col,bn,f);
      else if(k==='bib') projBibPage(col,bn,f);
      else projTextPage(col,bn,f);
    }
    /* the page that is open may be under the look, with the same ids */
    $$('[id]',ov).forEach(function(n){n.removeAttribute('id');});
    return {scroll:ov};
  }
  function lkProject(host,d){
    host.classList.add('tab-look-project');
    var h=lkEl('lk-project',host),t=lkEl('lk-project-t',h);
    t.textContent=d.name;
    binderPreviewInto(h,d);
    return {scroll:host};
  }
  function lkLook(s,host){
    var w=lkWhat(s);
    if(!w) return null;
    if(w.file) return lkFile(host,projOn(),w.file);
    if(w.run){
      var off=(shtAt[pres.name]||{})[w.run.key]||0;
      return lkSlides(host,pres,w.run.at+Math.max(0,Math.min(w.run.n-1,off)),
        w.run.at,w.run.at+w.run.n);
    }
    /* what was typed and not yet put in the model is not what is looked
       at: the file on screen is only ever looked at from another page,
       where nothing is being typed */
    var d=presentationByName(w.name);
    if(!d) return null;
    if(isColPres(d)){
      var A=window.SemApp||{},stem=colKey(w.name);
      return A.shells&&A.shells[stem]?{stem:stem}:null;
    }
    if(isViewPres(d)) return null;
    if(d.kind==='binder') return lkProject(host,d);
    if(d.kind==='notes') return lkNotes(host,w.name);
    if(!(d.slides||[]).length) return null;
    if(d.kind==='starboard') return lkBoard(host,d);
    return lkSlides(host,d,openSlideOf(w.name,d.slides.length));
  }
  function tabLookBoot(){
    APP.deckLook=lkLook;
    APP.deckLookHere=lkHere;
    /* the switch on View > Window follows the one in the tab's menu */
    var b=$('#vw-tablook');
    function sync(){
      if(b) b.setAttribute('aria-pressed',
        String(!APP.tabLookOn||APP.tabLookOn()));
      if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
    }
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      if(APP.tabLookSet) APP.tabLookSet(!APP.tabLookOn());
    });
    document.addEventListener('sem:tablook',sync);
    if(b) b.setAttribute('aria-pressed',
      String(!APP.tabLookOn||APP.tabLookOn()));
    /* Tab size, beside it: the tabs along the top and the bottom */
    var ts=$('#vw-tabsize');
    var TS=[['s','Small'],['m','Medium'],['l','Large']];
    function tsSync(){
      var v=APP.tabSize?APP.tabSize():'m';
      doorVal('#vw-tabsize',(TS.filter(function(x){return x[0]===v;})[0]
        ||TS[1])[1]);
    }
    if(ts) ts.addEventListener('click',function(e){
      e.stopPropagation();
      var m=document.createElement('div');m.className='sh-menu sht-menu';
      menuHead(m,'Tab size, top and bottom');
      var now=APP.tabSize?APP.tabSize():'m';
      TS.forEach(function(x){
        var r=pjtMenuRow(m,'',x[1],function(){
          if(APP.tabSizeSet) APP.tabSizeSet(x[0]);},
          'Change the look of the tabs');
        r.setAttribute('aria-checked',String(x[0]===now));
        r.setAttribute('role','menuitemradio');
      });
      pjtMenuAt(m,null,ts);
    });
    document.addEventListener('sem:tabsize',function(){
      tsSync();
      if(typeof shtFit==='function') shtFit();
      if(typeof scheduleQatFit==='function') scheduleQatFit();
    });
    tsSync();
  }
