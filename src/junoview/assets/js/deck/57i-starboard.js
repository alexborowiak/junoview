/* 57i-starboard.js: a starboard, one endless board.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Starboards ----
     One slide, no edges. A starboard is a deck of one slide; its page
     (16:9) is the frame every position is measured against: the unit, not
     a boundary. Objects sit anywhere around it (percentages below 0 and
     past 100 are legal; see DECK-FORMAT, Geometry). Every tool of the
     slide editor works on it.

     The view is a plane. The stage stops scrolling and stops centring: the
     slide is placed by a translation (sbX, sbY, the frame's top left in
     the stage) and sized by the editor's zoom (deckZoom, a multiple of the
     frame fitted to the window, 5% to 800% here). The wheel pans (Shift
     for across, a trackpad both ways); Ctrl+wheel and pinch zoom on the
     pointer, as the editor's zoom always does (zoomGlide); a drag with the
     middle button, with Space held, or with Pan pressed moves the board.
     Its colour, grid and star are the board's own look.

     Presses off the frame. The slide's annotation layer is the frame's
     size; a press beyond it would land on the stage. In a starboard the
     stage hands such a press to the layer, so drawing, the marquee, the
     right-click menu and the quick menu work anywhere on the board, and
     pctPoint does not clamp.

     The starting point (`sbv`, {x, y, w} in the frame's percent, the
     frame itself when absent) is where the board opens, where its show
     starts, and where Starting point (Home) glides back to. Set starting
     point keeps the view you are looking at. In the editor it is a star
     and nothing else, never printed.

     No animation. The Animation tab, transitions, New slide, layouts and
     page size are not on its ribbon (57g); a show of a board has no
     clicks to step (slideBuildSteps), and in it the board pans and zooms
     the same way, Home going back to the start.

     The whole board goes out. A PDF, the standalone page and the .pptx
     are one page the size of everything on the board (sbExtent); a
     thumbnail is the starting point. */
  var sbX=0,sbY=0,sbPan=false,sbSpace=false,sbDrag=null;
  var sbEditView=null;            /* the editor's view, kept over a show */
  var sbExportPg=null;            /* the whole board's page, while exporting */
  var SB_ZMIN=0.05,SB_ZMAX=8;
  function sbOn(){return isStarboard()&&!!pres&&!deckEl.hidden;}
  function sbStart(){
    var v=pres&&pres.sbv;
    return (v&&isFinite(v.x)&&isFinite(v.y)&&v.w>0)?v:{x:0,y:0,w:100};
  }
  /* the stage's room: its content box */
  function sbRoom(){
    var r=stage.getBoundingClientRect();
    return {l:r.left,t:r.top,w:stage.clientWidth||r.width,
      h:stage.clientHeight||r.height};
  }
  /* sizeSlideTo, for a board: no centring, the plane's translation */
  /* the room and the frame the last placing saw: a window made bigger
     or smaller keeps what was in the middle of it in the middle */
  var sbLast=null;
  function sbPlace(slideEl){
    if(!isStarboard()||!slideEl) return;
    var rw=stage.clientWidth,rh=stage.clientHeight;
    var w=parseFloat(slideEl.style.width)||0,h=parseFloat(slideEl.style.height)||0;
    /* only for the window: a zoom (a glide, Starting point) places the
       board itself, and a room that changed in the same moment is not a
       reason to move it again */
    if(sbLast&&sbLast.pres===pres&&sbLast.z===deckZoom&&sbLast.w&&sbLast.h
       &&w&&h&&(Math.abs(sbLast.rw-rw)>0.5||Math.abs(sbLast.rh-rh)>0.5)){
      var fx=(sbLast.rw/2-sbX)/sbLast.w,fy=(sbLast.rh/2-sbY)/sbLast.h;
      sbX=rw/2-fx*w;sbY=rh/2-fy*h;
    }
    sbLast={pres:pres,rw:rw,rh:rh,w:w,h:h,z:deckZoom};
    slideEl.style.margin='0';
    slideEl.style.position='absolute';
    slideEl.style.left='0';slideEl.style.top='0';
    slideEl.style.transform='translate('+sbX.toFixed(2)+'px,'
      +sbY.toFixed(2)+'px)';
    sbGrid(slideEl);
  }
  function sbApplyPos(){
    var sl=stage.querySelector('.slide');
    if(sl) sbPlace(sl);
    if(typeof syncGuides==='function') syncGuides();
  }
  /* ---- The board's look ----
     Home > Look, kept with the board (`sbl`), and one step for Ctrl+Z:
       Background  the page colour menu (60-saving), the board's whole
                   colour.
       Grid        none (what a board has until one is picked), dots,
                   lines or graph paper; its spacing, strength and colour,
                   and whether the show has it too.
       Star        the starting point's star: on or off, its size, its
                   colour, where it stands, and whether the show has it.
     `Use for new starboards`, at the foot of each, makes the board on
     screen's look the one a new board starts with (per browser).
     `sbl`: grid ('dots', 'lines', 'graph'), gs (spacing, 0.5 or 2), go
     (strength, 1-100), gc (colour; absent follows the ground), ge (1: not
     in the show); so (1: no star), sz ('s', 'l'), sc (colour), sp ('tl':
     the top left of the starting view, not its middle), sv (1: in the
     show too). */
  var SB_GRIDS=[['','None'],['dots','Dots'],['lines','Lines'],
    ['graph','Graph paper']];
  var SB_LOOK_KEY='junoview:starboard-look';
  function sbLook(){return (pres&&pres.sbl)||{};}
  /* one part of the look; '' , 0 and false are the plain one */
  function sbLookPut(k,v,quiet){
    var l=pres.sbl||{};
    if(v) l[k]=v; else delete l[k];
    if(Object.keys(l).length) pres.sbl=l; else delete pres.sbl;
    if(!quiet) markDirty();
    sbApplyPos();sbStartPaint();
  }
  var sbPvBg='';                  /* a ground under the pointer (bgPv) */
  function sbPvOn(v){sbPvBg=v;sbApplyPos();}
  function sbPvOff(){sbPvBg='';sbApplyPos();}
  function sbBgNow(){return sbPvBg||pageBgOf(pres.slides[0]);}
  /* a colour and how strongly it shows, as rgba */
  function sbInk(c,pct){
    var q=parseColor(tokVal(c)||c)||{r:255,g:255,b:255,a:1};
    return 'rgba('+q.r+','+q.g+','+q.b+','+(pct/100).toFixed(3)+')';
  }
  function sbGridStrength(l){return l.go||(l.gc?45:l.grid==='dots'?28:16);}
  /* the grid's layers at spacing `step`, its corner at x, y */
  function sbGridLayers(l,light,step,x,y){
    if(!l.grid) return '';
    var ink=sbInk(l.gc||(light?'#000000':'#ffffff'),sbGridStrength(l));
    function at(s){
      return ' '+(x%s).toFixed(2)+'px '+(y%s).toFixed(2)+'px/'+s.toFixed(2)
        +'px '+s.toFixed(2)+'px';
    }
    if(l.grid==='dots')
      return 'radial-gradient(circle,'+ink+' 1.1px,transparent 1.6px)'
        +at(step);
    function both(s){
      return 'linear-gradient(to right,'+ink+' 1px,transparent 1px)'+at(s)
        +',linear-gradient(to bottom,'+ink+' 1px,transparent 1px)'+at(s);
    }
    return l.grid==='graph'?both(step*5)+','+both(step):both(step);
  }
  /* the board's ground and its grid, which moves with the board and keeps
     its spacing in the board's own units. The stage's own background, not
     variables on it: every object on the board inherits a variable, and
     this runs each frame of a pan. */
  function sbGrid(slideEl){
    var w=parseFloat(slideEl.style.width)||0,l=sbLook();
    var step=sbGridStep(l,w);
    var bg=sbBgNow();
    var g=(mode==='view'&&l.ge)?'':sbGridLayers(l,pageIsLight(bg),step,sbX,sbY);
    stage.style.background=(g?g+',':'')+bg;
  }
  /* the frame's size at zoom z: the editor's own fit (pageFit, the room
     sizeSlideTo measured, its breathing room taken off), so a view worked
     out here is the view the page is then drawn at */
  function sbFrameAt(z){
    var pg=pageOf(),rm=sbRoom(),f;
    if(pageRoom) f=pageFit(pg,1);
    else{
      var gap=(mode==='edit')?16:0,w0=Math.min(rm.w-gap,(rm.h-gap)*pg.aw/pg.ah);
      f=[w0,w0*pg.ah/pg.aw];
    }
    return {w:f[0]*(z||1),h:f[1]*(z||1)};
  }
  /* what the window shows, in the frame's percent */
  function sbViewRect(){
    var sl=stage.querySelector('.slide');
    if(!sl) return {x:0,y:0,w:100,h:100};
    var r=sl.getBoundingClientRect(),s=stage.getBoundingClientRect();
    if(!r.width||!r.height) return {x:0,y:0,w:100,h:100};
    return {x:(s.left-r.left)/r.width*100,y:(s.top-r.top)/r.height*100,
      w:s.width/r.width*100,h:s.height/r.height*100};
  }
  /* the view that shows a rectangle of the frame (percent), whole and
     centred: {z, x, y} */
  function sbViewFor(rc){
    var f1=sbFrameAt(1),rm=sbRoom(),gap=(mode==='edit')?16:0;
    var z=Math.min((rm.w-gap)/(rc.w/100*f1.w),(rm.h-gap)/(rc.h/100*f1.h));
    z=Math.max(SB_ZMIN,Math.min(SB_ZMAX,z));
    var fw=f1.w*z,fh=f1.h*z;
    return {z:z,x:rm.w/2-(rc.x+rc.w/2)/100*fw,y:rm.h/2-(rc.y+rc.h/2)/100*fh};
  }
  var sbGlideF=0;
  function sbGlideTo(v,instant){
    cancelAnimationFrame(sbGlideF);sbGlideF=0;
    if(zoomFrame){cancelAnimationFrame(zoomFrame);zoomFrame=0;}
    var z0=deckZoom||1,x0=sbX,y0=sbY,t0=performance.now(),D=420;
    var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
    function at(k){
      /* the frame's corner, interpolated where the zoom is: log in z */
      var z=Math.exp(Math.log(z0)+(Math.log(v.z)-Math.log(z0))*k);
      sbX=x0+(v.x-x0)*k;sbY=y0+(v.y-y0)*k;
      setZoom(z);
    }
    if(instant||reduce){at(1);return;}
    function step(){
      var k=Math.min(1,(performance.now()-t0)/D);
      var e=k<0.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
      at(e);
      if(k<1) sbGlideF=requestAnimationFrame(step); else sbGlideF=0;
    }
    sbGlideF=requestAnimationFrame(step);
  }
  function sbGoStart(instant){
    var st=sbStart();
    sbGlideTo(sbViewFor({x:st.x,y:st.y,w:st.w,h:st.w}),instant);
  }
  /* everything on the board, in the frame's percent, with a margin */
  function sbExtent(pad){
    var s=pres.slides[0],b=null;
    function add(l,t,r,bt){
      if(!isFinite(l)||!isFinite(t)||!isFinite(r)||!isFinite(bt)) return;
      if(!b) b={l:l,t:t,r:r,b:bt};
      else{b.l=Math.min(b.l,l);b.t=Math.min(b.t,t);
        b.r=Math.max(b.r,r);b.b=Math.max(b.b,bt);}
    }
    var lay=stage.querySelector('.annot-layer');
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(!a||a.hide||(a.priv&&!privShown())) return;
      if(a.k==='arrow'||a.k==='line'){
        add(Math.min(a.x1,a.x2),Math.min(a.y1,a.y2),
          Math.max(a.x1,a.x2),Math.max(a.y1,a.y2));
        /* its corners are pairs, [x, y]: read as {x, y} they were never
           counted, and a bent line was cut off at the page's edge */
        (a.mid||[]).forEach(function(m){if(m) add(m[0],m[1],m[0],m[1]);});
        return;
      }
      var r=null;
      if(lay&&mode==='edit'&&typeof annotRectPct==='function'){
        try{r=annotRectPct(lay,s,i);}catch(e){r=null;}
      }
      if(r&&isFinite(r.l)) add(r.l,r.t,r.r,r.b);
      else if(a.w>0){
        var ap=anchorPos(a,a.w,a.h||0);
        add(ap.x,ap.y,ap.x+a.w,ap.y+(a.h||a.fh||6));
      }
    });
    if(!b) b={l:0,t:0,r:100,b:100};
    var p=(pad==null?4:pad);
    var w=b.r-b.l,h=b.b-b.t,mx=Math.max(w,h*16/9)*p/100;
    return {x:b.l-mx,y:b.t-mx*9/16,w:w+2*mx,h:h+2*mx*9/16};
  }
  function sbFitAll(){
    var e=sbExtent(6);
    sbGlideTo(sbViewFor(e));
  }
  function sbSetStart(){
    var v=sbViewRect();
    /* the view's own shape is the window's; the start keeps the frame's,
       fitted inside what you see */
    var w=Math.min(v.w,v.h);
    var cx=v.x+v.w/2,cy=v.y+v.h/2;
    pres.sbv={x:+(cx-w/2).toFixed(3),y:+(cy-w/2).toFixed(3),w:+w.toFixed(3)};
    markDirty();
    sbStartPaint();
    toast('The board now starts here: Starting point (Home) comes back to it',5000);
  }
  /* The starting star. A star stands in the middle of the starting view:
     one size on screen however far the board is zoomed, gone while an
     object lies over it, and dragged, it takes the starting point with it
     (the view keeps its size). There are no words on the board. */
  var SB_STAR_PX={s:16,l:40};
  /* where the star stands, in the frame's percent */
  function sbStarAt(){
    var st=sbStart(),tl=sbLook().sp==='tl';
    return {x:st.x+(tl?0:st.w/2),y:st.y+(tl?0:st.w/2)};
  }
  function sbStartPaint(){
    var sl=stage.querySelector('.slide');
    if(!sl) return;
    var old=sl.querySelector('.sb-star');
    if(old) old.remove();
    var l=sbLook();
    if(!isStarboard()||l.so||(mode!=='edit'&&!(mode==='view'&&l.sv))) return;
    var at=sbStarAt(),d=document.createElement('span');
    d.className='sb-star'+(l.sp==='tl'?' sb-star-tl':'');
    d.style.left=at.x+'%';d.style.top=at.y+'%';
    d.style.setProperty('--sb-star',(SB_STAR_PX[l.sz]||24)+'px');
    if(l.sc) d.style.color=tokVal(l.sc);
    d.innerHTML=bic('star');
    if(mode==='edit') d.title='Where the board starts. Drag to move it';
    else d.setAttribute('aria-hidden','true');
    sl.appendChild(d);
    sbStarCover();
    sbStarSoon();
  }
  /* an object over the star marks the place by itself. Asked again once
     the page has been laid out, when an edit is made and when a press
     ends: a box is typed in, moved and resized with nothing drawn again */
  var sbStarF=0;
  function sbStarSoon(){
    if(sbStarF||!isStarboard()) return;
    sbStarF=requestAnimationFrame(function(){
      sbStarF=0;
      if(isStarboard()) sbStarCover();
    });
  }
  function sbStarCover(){
    var d=stage.querySelector('.sb-star');
    if(!d) return;
    var r=d.getBoundingClientRect(),cover=false;
    $$('.annot-layer .an-item',stage).forEach(function(n){
      if(cover) return;
      var q=n.getBoundingClientRect();
      if(q.width&&q.height&&q.left<r.right&&q.right>r.left
         &&q.top<r.bottom&&q.bottom>r.top) cover=true;
    });
    d.classList.toggle('sb-star-under',cover);
  }
  /* a press on the star: the starting point goes where it is dragged */
  function sbStarDrag(e){
    var star=stage.querySelector('.sb-star'),sl=stage.querySelector('.slide');
    if(!star||!sl) return;
    e.preventDefault();e.stopPropagation();
    if(e.stopImmediatePropagation) e.stopImmediatePropagation();
    var r=sl.getBoundingClientRect(),from=sbStarAt(),at=from,moved=false;
    deckEl.classList.add('sb-star-drag');
    function mv(ev){
      if(Math.abs(ev.clientX-e.clientX)+Math.abs(ev.clientY-e.clientY)>3)
        moved=true;
      if(!moved) return;
      at={x:from.x+(ev.clientX-e.clientX)/r.width*100,
        y:from.y+(ev.clientY-e.clientY)/r.height*100};
      star.style.left=at.x+'%';star.style.top=at.y+'%';
    }
    function up(){
      document.removeEventListener('mousemove',mv,true);
      document.removeEventListener('mouseup',up,true);
      deckEl.classList.remove('sb-star-drag');
      if(!moved) return;
      var st=sbStart(),tl=sbLook().sp==='tl';
      pres.sbv={x:+(at.x-(tl?0:st.w/2)).toFixed(3),
        y:+(at.y-(tl?0:st.w/2)).toFixed(3),w:+(+st.w).toFixed(3)};
      markDirty();
      sbStartPaint();
    }
    document.addEventListener('mousemove',mv,true);
    document.addEventListener('mouseup',up,true);
  }
  /* renderSlide's end */
  function sbAfterRender(){
    if(!isStarboard()) return;
    var sl=stage.querySelector('.slide');
    if(sl) sbPlace(sl);
    sbStartPaint();
    sbPanSync();
  }
  /* ---- arriving, and the show ----------------------------------------- */
  var sbArrived=null;
  function sbKindIn(on){
    deckEl.classList.toggle('sb-pan',on&&sbPan);
    if(!on){
      sbPvBg='';
      stage.style.background='';
      return;
    }
    /* a board opens on its starting point, once per deck opened */
    if(sbArrived!==pres){
      sbArrived=pres;
      sbX=0;sbY=0;
      sbKnowAll();
      setTimeout(function(){if(isStarboard()) sbGoStart(true);},0);
    }
  }
  /* a show starts at the starting point; the editor's view comes back */
  function sbModeChanged(){
    if(!isStarboard()) return;
    if(mode==='view'){
      sbEditView={z:deckZoom||1,x:sbX,y:sbY};
      setTimeout(function(){if(isStarboard()&&mode==='view') sbGoStart(true);},0);
    } else if(sbEditView){
      var v=sbEditView;sbEditView=null;
      setTimeout(function(){if(isStarboard()) sbGlideTo(v,true);},0);
    }
  }
  /* ---- panning and zooming ---------------------------------------------- */
  function sbPanSync(){
    var b=$('#sb-pan');
    if(b) b.setAttribute('aria-pressed',String(!!sbPan));
    deckEl.classList.toggle('sb-pan',isStarboard()&&sbPan);
  }
  function sbWheel(e){
    if(!sbOn()) return;
    if(e.ctrlKey||e.metaKey) return;   /* the editor's zoom (05) */
    if(e.target.closest&&e.target.closest('.an-tx[contenteditable="true"],'
      +'.an-codebox,.an-cell .cell-scroll,textarea,select,.sh-menu,.dc-menu'))
      return;
    e.preventDefault();
    var k=e.deltaMode===1?16:e.deltaMode===2?stage.clientHeight:1;
    var dx=e.deltaX*k,dy=e.deltaY*k;
    if(e.shiftKey&&!dx){dx=dy;dy=0;}
    sbX-=dx;sbY-=dy;
    sbApplyPos();
  }
  /* the show's zoom: Ctrl+wheel there too */
  function sbShowWheel(e){
    if(!sbOn()||mode!=='view') return;
    e.preventDefault();
    if(e.ctrlKey||e.metaKey){
      zoomGlide(zoomNow()*Math.exp(-Math.max(-70,Math.min(70,e.deltaY))*0.002),
        e.clientX,e.clientY);
      return;
    }
    sbWheel(e);
  }
  function sbDragStart(e){
    sbDrag={x:e.clientX,y:e.clientY,sx:sbX,sy:sbY,moved:false};
    deckEl.classList.add('sb-panning');
    e.preventDefault();e.stopPropagation();
    if(e.stopImmediatePropagation) e.stopImmediatePropagation();
    function mv(ev){
      if(!sbDrag) return;
      var dx=ev.clientX-sbDrag.x,dy=ev.clientY-sbDrag.y;
      if(Math.abs(dx)+Math.abs(dy)>2) sbDrag.moved=true;
      sbX=sbDrag.sx+dx;sbY=sbDrag.sy+dy;
      sbApplyPos();
    }
    function up(){
      document.removeEventListener('mousemove',mv,true);
      document.removeEventListener('mouseup',up,true);
      deckEl.classList.remove('sb-panning');
      var was=sbDrag;sbDrag=null;
      /* a drag that moved the board is not a click on what is under it */
      if(was&&was.moved){
        var eat=function(ce){ce.stopPropagation();ce.preventDefault();
          document.removeEventListener('click',eat,true);};
        document.addEventListener('click',eat,true);
        setTimeout(function(){document.removeEventListener('click',eat,true);},0);
      }
    }
    document.addEventListener('mousemove',mv,true);
    document.addEventListener('mouseup',up,true);
  }
  /* a press on the board: a pan, or the layer's own press where the
     frame is not */
  function sbPress(e){
    if(!sbOn()) return;
    var inItem=e.target.closest&&e.target.closest('.an-item,.an-endpt,'
      +'.an-resize,.an-rot,.an-adj,.an-flipbar,.an-svgtop *');
    if(e.button===1||(e.button===0&&(sbSpace||sbPan||(mode==='view'&&!inItem)))){
      sbDragStart(e);
      return;
    }
    if(mode!=='edit'||e.button!==0&&e.button!==2) return;
    if(inItem) return;
    var layer=stage.querySelector('.annot-layer');
    if(!layer) return;
    var t=e.target;
    /* the star is dragged with nothing to draw in the hand; with a tool
       there, a press on it draws, as one anywhere does */
    if(e.button===0&&tool==='select'&&t.closest&&t.closest('.sb-star')){
      sbStarDrag(e);return;}
    if(!sbBeyond(t)) return;
    e.preventDefault();e.stopPropagation();
    if(e.stopImmediatePropagation) e.stopImmediatePropagation();
    layer.dispatchEvent(new MouseEvent(e.type,{bubbles:true,cancelable:true,
      view:window,clientX:e.clientX,clientY:e.clientY,screenX:e.screenX,
      screenY:e.screenY,button:e.button,buttons:e.buttons,detail:e.detail,
      shiftKey:e.shiftKey,ctrlKey:e.ctrlKey,altKey:e.altKey,
      metaKey:e.metaKey}));
  }
  /* not on an object: the stage, the frame, or the star */
  function sbBeyond(t){
    return t===stage||(t.classList&&t.classList.contains('slide'))
      ||!!(t.closest&&t.closest('.sb-star'));
  }
  function sbForward(e){
    if(!sbOn()||mode!=='edit') return;
    var t=e.target;
    if(!sbBeyond(t)) return;
    var layer=stage.querySelector('.annot-layer');
    if(!layer) return;
    e.preventDefault();e.stopPropagation();
    if(e.stopImmediatePropagation) e.stopImmediatePropagation();
    layer.dispatchEvent(new MouseEvent(e.type,{bubbles:true,cancelable:true,
      view:window,clientX:e.clientX,clientY:e.clientY,button:e.button,
      buttons:e.buttons,detail:e.detail,shiftKey:e.shiftKey,
      ctrlKey:e.ctrlKey,altKey:e.altKey,metaKey:e.metaKey}));
  }
  /* the keys: Space to pan while held, Home to the start, and in the
     show the arrows move the board and + and - zoom */
  function sbKey(e){
    if(!sbOn()) return;
    var ed=e.target&&(e.target.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/
      .test(e.target.tagName||''));
    if(ed) return;
    /* A key pressed in a dialog over the board is the dialog's. This
       listener hears a key in capture on the document, before the dialog's
       button does and before the body stops the key for the dialog
       (60-saving dlgKeysBoot), so it must ask: a key the dialogs' shared
       listener has noted as a dialog's own, or one pressed anywhere in a
       dialog, is not the board's. Otherwise Home on Done would send the
       board back to its start, and Space would pan instead of pressing
       Done. */
    if(dlgOwnKey(e)||(e.target&&e.target.closest
       &&e.target.closest('[role="dialog"]'))) return;
    if(e.key===' '&&mode==='edit'&&!e.ctrlKey&&!e.metaKey){
      if(!sbSpace){sbSpace=true;deckEl.classList.add('sb-space');}
      e.preventDefault();e.stopPropagation();
      return;
    }
    if(e.key==='Home'&&!e.ctrlKey){
      e.preventDefault();e.stopPropagation();sbGoStart();return;
    }
    if(mode!=='view') return;
    var step=Math.max(40,stage.clientHeight*0.12),h=true;
    if(e.key==='ArrowLeft') sbX+=step;
    else if(e.key==='ArrowRight') sbX-=step;
    else if(e.key==='ArrowUp') sbY+=step;
    else if(e.key==='ArrowDown') sbY-=step;
    else if(e.key==='+'||e.key==='='){var r=stage.getBoundingClientRect();
      zoomGlide(zoomNow()*1.25,r.left+r.width/2,r.top+r.height/2);}
    else if(e.key==='-'){var r2=stage.getBoundingClientRect();
      zoomGlide(zoomNow()/1.25,r2.left+r2.width/2,r2.top+r2.height/2);}
    else if(e.key==='End'||e.key==='0') sbFitAll();
    else h=false;
    if(h){e.preventDefault();e.stopPropagation();sbApplyPos();}
  }
  function sbKeyUp(e){
    if(e.key===' '&&sbSpace){sbSpace=false;deckEl.classList.remove('sb-space');}
  }
  /* zoomAt, for the plane: the point under the pointer stays put by the
     translation, not by a scroll */
  function sbZoomAt(z,cx,cy){
    var sl=stage.querySelector('.slide');
    if(!sl){setZoom(z);return;}
    var fx=zoomFX,fy=zoomFY;
    zoomAnchored=true;
    try{setZoom(z);}finally{zoomAnchored=false;}
    var nr=sl.getBoundingClientRect();
    sbX+=cx-(nr.left+fx*nr.width);
    sbY+=cy-(nr.top+fy*nr.height);
    sbApplyPos();
  }
  /* ---- The look's menus (Home > Look) --------------------------------- */
  /* what normPres keeps of a saved look (and the one new boards start
     with): no variable of this part, normPres runs before they are set */
  function sbNormLook(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    var o={},n=Math.round(+v.go);
    if(v.grid==='dots'||v.grid==='lines'||v.grid==='graph') o.grid=v.grid;
    if(v.gs===0.5||v.gs===2) o.gs=v.gs;
    if(n>=1&&n<=100) o.go=n;
    ['gc','sc'].forEach(function(k){
      if(typeof v[k]==='string'&&v[k]&&v[k].length<=80) o[k]=v[k];});
    ['ge','so','sv'].forEach(function(k){if(v[k]) o[k]=1;});
    if(v.sz==='s'||v.sz==='l') o.sz=v.sz;
    if(v.sp==='tl') o.sp='tl';
    return Object.keys(o).length?o:null;
  }
  /* the look new boards start with, and what this board's would be */
  function sbLookSaved(){
    var v=null;
    try{v=JSON.parse(lsGet(SB_LOOK_KEY)||'null');}catch(e){}
    if(!v||typeof v!=='object') return null;
    return {sbl:sbNormLook(v.sbl),
      page:typeof v.page==='string'&&v.page.length<=200?v.page:''};
  }
  function sbLookHere(){
    var t=pres.tokens&&pres.tokens.c&&pres.tokens.c.page;
    return {sbl:sbNormLook(pres.sbl),
      page:tokVal((pres.slides[0]||{}).bg||'')||t||''};
  }
  function sbLookSame(a,b){
    return JSON.stringify(a&&a.sbl||null)===JSON.stringify(b&&b.sbl||null)
      &&((a&&a.page)||'')===((b&&b.page)||'');
  }
  /* a new board, dressed (57g, 57v: every door that makes one) */
  function sbDress(d){
    var v=sbLookSaved();
    if(!v) return d;
    if(v.sbl) d.sbl=v.sbl;
    if(v.page) d.tokens={c:{page:v.page}};
    return d;
  }
  function sbLookFoot(m){
    var here=sbLookHere(),was=sbLookSaved(),plain={sbl:null,page:''};
    var on=sbLookSame(here,was||plain);
    var b=document.createElement('button');
    b.type='button';b.className='dbtn sb-foot';
    b.innerHTML=bic('star')+' ';
    b.appendChild(document.createTextNode(on?'New starboards look like this'
      :'Use for new starboards'));
    b.disabled=on;
    b.title=on?'A new starboard starts with this background, grid and star'
      :'A new starboard will start with this background, grid and star';
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(sbLookSame(here,plain)) try{localStorage.removeItem(SB_LOOK_KEY);}catch(x){}
      else lsSet(SB_LOOK_KEY,JSON.stringify(here));
      toast('New starboards start with this background, grid and star');
      var f=m.querySelector('.sb-foot');
      if(f) f.replaceWith(sbLookFoot(m));
    });
    m.appendChild(b);
    return b;
  }
  function sbHead(m,t,more){
    var h=document.createElement('div');
    h.className='hd-lab sw-sec'+(more?' bg-sec2':'');h.textContent=t;
    m.appendChild(h);
  }
  /* a small picture of each choice: the grid's kind, the star's size */
  function sbPic(draw){
    var sv=document.createElementNS('http://www.w3.org/2000/svg','svg');
    sv.setAttribute('viewBox','0 0 40 28');sv.setAttribute('width','40');
    sv.setAttribute('height','28');sv.setAttribute('class','bg-frame-ic');
    sv.setAttribute('aria-hidden','true');
    function el(tag,at){
      var n=document.createElementNS('http://www.w3.org/2000/svg',tag);
      Object.keys(at).forEach(function(k){n.setAttribute(k,String(at[k]));});
      sv.appendChild(n);
    }
    el('rect',{x:1.5,y:1.5,width:37,height:25,rx:3,fill:'none',
      stroke:'currentColor','stroke-width':1,opacity:.45});
    draw(el);
    return sv;
  }
  function sbGridPic(k){
    return sbPic(function(el){
      var x,y;
      if(k==='dots') for(x=8;x<38;x+=8) for(y=6;y<26;y+=8)
        el('circle',{cx:x,cy:y,r:1.3,fill:'currentColor'});
      if(k==='lines') [10,20,30].forEach(function(v){
        el('path',{d:'M'+v+' 2V26',stroke:'currentColor','stroke-width':.8});});
      if(k==='lines') [8,14,20].forEach(function(v){
        el('path',{d:'M2 '+v+'H38',stroke:'currentColor','stroke-width':.8});});
      if(k==='graph'){
        for(x=6;x<38;x+=4) el('path',{d:'M'+x+' 2V26',stroke:'currentColor',
          'stroke-width':(x-2)%12===0?1.3:.45,opacity:(x-2)%12===0?1:.6});
        for(y=6;y<26;y+=4) el('path',{d:'M2 '+y+'H38',stroke:'currentColor',
          'stroke-width':(y-2)%12===0?1.3:.45,opacity:(y-2)%12===0?1:.6});
      }
    });
  }
  /* pick one of a few: [value, words, picture] */
  function sbPick(m,label,opts,cur,put){
    var ws=document.createElement('div');
    ws.className='bg-ws sb-ws';ws.setAttribute('role','group');
    ws.setAttribute('aria-label',label);
    ws.style.gridTemplateColumns='repeat('+opts.length+',minmax(0,1fr))';
    opts.forEach(function(o){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn bg-w';
      b.dataset.v=String(o[0]);
      b.setAttribute('aria-pressed',String(String(o[0])===String(cur||'')));
      if(o[2]) b.appendChild(o[2]);
      var t=document.createElement('span');t.textContent=o[1];
      b.appendChild(t);
      b.addEventListener('click',function(e){e.stopPropagation();put(o[0]);});
      ws.appendChild(b);
    });
    m.appendChild(ws);
  }
  function sbTick(m,words,on,put){
    var l=document.createElement('label'),i=document.createElement('input');
    l.className='sb-tick';i.type='checkbox';i.checked=!!on;
    i.addEventListener('change',function(){put(i.checked);});
    l.appendChild(i);l.appendChild(document.createTextNode(' '+words));
    l.addEventListener('click',function(e){e.stopPropagation();});
    m.appendChild(l);
  }
  /* Auto, the deck's and the standard colours, and any other */
  function sbColours(m,key,auto,autoSay){
    var now=sbLook()[key]||'';
    var au=document.createElement('button');
    au.type='button';au.className='dbtn bg-auto-row sb-auto';
    au.setAttribute('aria-pressed',String(!now));
    au.innerHTML='<span class="bg-auto-sw"></span><span class="bg-auto-t">'
      +'<b>Auto</b> </span>';
    au.firstChild.style.background=auto;
    au.lastChild.appendChild(document.createTextNode(autoSay));
    au.addEventListener('click',function(e){
      e.stopPropagation();sbLookPut(key,'');sbMenuAgain(m);});
    m.appendChild(au);
    bgColourRows(m,now,false);
    var w=document.createElement('label');
    w.className='sb-well';
    w.appendChild(document.createTextNode('Any other colour'));
    var inp=document.createElement('input');
    inp.type='color';inp.className='sb-col';
    inp.value=toHex(parseColor(tokVal(now)||auto)||{r:255,g:255,b:255,a:1});
    inp.addEventListener('click',function(e){e.stopPropagation();});
    inp.addEventListener('input',function(){sbLookPut(key,inp.value,true);});
    inp.addEventListener('cancel',function(){sbLookPut(key,now,true);});
    inp.addEventListener('change',function(){
      sbLookPut(key,inp.value);sbMenuAgain(m);});
    w.appendChild(inp);
    m.appendChild(w);
  }
  function sbMenuAgain(m){
    var top=m.scrollTop;
    if(m.id==='sb-grid-menu') sbGridMenu(null,m);
    else if(m.id==='sb-star-menu') sbStarMenu(null,m);
    m.scrollTop=top;
  }
  /* press again, or build again in place (`again`, the menu itself) */
  function sbMenu(btn,again,id,label){
    if(again){again.innerHTML='';return again;}
    var m=bgMenuEl(id,label);
    if(!m.hidden){overlayHide(m);return null;}
    m.innerHTML='';
    return m;
  }
  function sbGridMenu(btn,again){
    var m=sbMenu(btn,again,'sb-grid-menu','Grid'); if(!m) return;
    var l=sbLook(),light=pageIsLight(sbBgNow());
    function put(k,v){sbLookPut(k,v);sbMenuAgain(m);}
    sbHead(m,'Grid');
    sbPick(m,'Grid',SB_GRIDS.map(function(g){
      return [g[0],g[1],sbGridPic(g[0])];}),l.grid,function(v){put('grid',v);});
    if(l.grid){
      sbHead(m,'Spacing',true);
      sbPick(m,'Spacing',[[0.5,'Close'],['','Normal'],[2,'Wide']],l.gs,
        function(v){put('gs',v);});
      sbHead(m,'Strength',true);
      var row=document.createElement('label');row.className='sb-range';
      var r=document.createElement('input'),o=document.createElement('span');
      r.type='range';r.min='4';r.max='100';r.step='1';
      r.value=String(sbGridStrength(l));
      r.setAttribute('aria-label','How strongly the grid shows');
      o.textContent=r.value+'%';
      r.addEventListener('input',function(){
        o.textContent=r.value+'%';sbLookPut('go',+r.value,true);});
      r.addEventListener('change',function(){sbLookPut('go',+r.value);sbMenuAgain(m);});
      row.addEventListener('click',function(e){e.stopPropagation();});
      row.appendChild(r);row.appendChild(o);m.appendChild(row);
      sbHead(m,'Grid colour',true);
      sbColours(m,'gc',light?'#000000':'#ffffff',
        light?'dark, on a light background':'light, on a dark background');
      sbTick(m,'Show the grid while presenting',!l.ge,
        function(v){put('ge',v?'':1);});
    }
    sbLookFoot(m);
    if(btn) bgShow(btn,m);
  }
  function sbStarMenu(btn,again){
    var m=sbMenu(btn,again,'sb-star-menu','Starting star'); if(!m) return;
    var l=sbLook();
    function put(k,v){sbLookPut(k,v);sbMenuAgain(m);}
    sbHead(m,'Starting star');
    sbTick(m,'Show the star',!l.so,function(v){put('so',v?'':1);});
    if(!l.so){
      sbTick(m,'Show the star while presenting',!!l.sv,
        function(v){put('sv',v?1:'');});
      sbHead(m,'Size',true);
      sbPick(m,'Size',[['s','Small'],['','Medium'],['l','Large']],l.sz,
        function(v){put('sz',v);});
      sbHead(m,'Where it stands',true);
      sbPick(m,'Where it stands',[['','Middle of the starting view'],
        ['tl','Top left of the starting view']],l.sp,function(v){put('sp',v);});
      sbHead(m,'Star colour',true);
      sbColours(m,'sc',sbStarAuto(),'the app\u2019s colour');
    }
    sbLookFoot(m);
    if(btn) bgShow(btn,m);
  }
  function sbStarAuto(){
    return getComputedStyle(deckEl).getPropertyValue('--cyan').trim()||'#39a9c0';
  }
  function sbLookBoot(){
    var b=$('#sb-bg'),g=$('#sb-grid'),s=$('#sb-star');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();bgColourMenu(b);});
    if(g) g.addEventListener('click',function(e){
      e.stopPropagation();sbGridMenu(g);});
    if(s) s.addEventListener('click',function(e){
      e.stopPropagation();sbStarMenu(s);});
    /* a swatch in either menu is that menu's colour */
    deckEl.addEventListener('click',function(e){
      var m=e.target.closest&&e.target.closest('#sb-grid-menu,#sb-star-menu');
      var w=m&&e.target.closest('.sw,.sw-rc');
      if(!w) return;
      e.stopPropagation();
      var c=w.dataset.c||'';
      if(c&&c.charAt(0)!=='@') pushRecentColor(c);
      sbLookPut(m.id==='sb-grid-menu'?'gc':'sc',c);
      sbMenuAgain(m);
    });
  }
  /* ---- new things land where you are looking -------------------------
     A door that adds an object puts it where it would go on a slide --
     the middle of the frame, mostly. On a board the frame can be far off
     screen, so a new object that would arrive out of sight is brought to
     the middle of the view (markDirty, before the history step). */
  var sbKnownOf=new WeakMap();
  function sbKnownSet(){
    var k=sbKnownOf.get(pres);
    if(!k){k=new Set();sbKnownOf.set(pres,k);}
    return k;
  }
  /* by the objects' ids, which an undo, a redo and a reload keep: only
     an object never seen on this board is new */
  function sbKnowAll(){
    var s=pres&&pres.slides&&pres.slides[0],k=sbKnownSet();
    if(!s) return;
    ensureOids(s);
    (s.annots||[]).forEach(function(a){if(a&&a.oid) k.add(a.oid);});
  }
  function sbAdopt(){
    if(!isStarboard()||mode!=='edit') return;
    var s=pres.slides[0],k=sbKnownSet();
    if(!s) return;
    ensureOids(s);
    var fresh=(s.annots||[]).filter(function(a){
      return a&&a.oid&&!k.has(a.oid);});
    fresh.forEach(function(a){k.add(a.oid);});
    if(!fresh.length) return;
    var v=sbViewRect(),b=null;
    fresh.forEach(function(a){
      var l,t,r,bt;
      if(a.k==='arrow'||a.k==='line'){l=Math.min(a.x1,a.x2);t=Math.min(a.y1,a.y2);
        r=Math.max(a.x1,a.x2);bt=Math.max(a.y1,a.y2);}
      else{l=a.x;t=a.y;r=a.x+(a.w||8);bt=a.y+(a.h||a.fh||6);}
      if(!isFinite(l)||!isFinite(t)) return;
      if(!b) b={l:l,t:t,r:r,b:bt};
      else{b.l=Math.min(b.l,l);b.t=Math.min(b.t,t);
        b.r=Math.max(b.r,r);b.b=Math.max(b.b,bt);}
    });
    if(!b) return;
    if(b.r>v.x&&b.l<v.x+v.w&&b.b>v.y&&b.t<v.y+v.h) return;
    var dx=(v.x+v.w/2)-(b.l+b.r)/2,dy=(v.y+v.h/2)-(b.t+b.b)/2;
    fresh.forEach(function(a){
      if(a.k==='arrow'||a.k==='line'){
        a.x1+=dx;a.x2+=dx;a.y1+=dy;a.y2+=dy;
        (a.mid||[]).forEach(function(m){if(m){m[0]+=dx;m[1]+=dy;}});
      } else {
        if(isFinite(a.x)) a.x+=dx;
        if(isFinite(a.y)) a.y+=dy;
      }
    });
    setTimeout(function(){if(isStarboard()&&mode==='edit') renderSlide();},0);
  }
  /* ---- the whole board, exported ------------------------------------- */
  /* a page the size of everything on it; mm from the frame's */
  function sbExportPage(){
    var e=sbExtent(3),pg=pageById(pres.page||'16x9');
    var mmW=pg.mm[0]*e.w/100,mmH=pg.mm[1]*e.h/100;
    return {id:'sb-board',label:'Board',aw:mmW,ah:mmH,mm:[mmW,mmH],ext:e};
  }
  /* the page the board opens on, the size of its frame */
  function sbStartPage(){
    var st=sbStart(),pg=pageById(pres.page||'16x9');
    /* a 16:9 page is 1280 by 720 pixels exactly, as its sheet is */
    var mm=pg.id==='16x9'?[1280/96*25.4,720/96*25.4]:pg.mm;
    return {id:'sb-start',label:'Starting view',aw:pg.aw,ah:pg.ah,mm:mm,
      ext:{x:st.x,y:st.y,w:st.w,h:st.w}};
  }
  /* ---- The grid on a page ----
     The grid is drawn on the stage, under the board, so an exported page
     would have none. Every page the board is printed on has it: the PDF,
     the standalone page, a picture, and the .pptx as its slide's
     background (one square of it repeated), unless the board keeps its
     grid out of the show (`ge`). */
  function sbGridOut(){
    var l=sbLook();
    return (isStarboard()&&l.grid&&!l.ge)?l:null;
  }
  function sbGridStep(l,w){
    var step=Math.max(6,w/24*(l.gs||1)),least=l.grid==='dots'?14:18;
    while(step<least) step*=2;
    return step;
  }
  function sbPageGrid(root){
    var l=sbGridOut(),s=pres.slides[0];
    if(!l) return;
    $$('.print-page',root).forEach(function(pg){
      var sl=pg.querySelector('.slide');
      if(!sl) return;
      var bg=pageBgOf(s);
      var g=sbGridLayers(l,pageIsLight(bg),sbGridStep(l,sl.offsetWidth||1280),
        sl.offsetLeft,sl.offsetTop);
      if(g) pg.style.setProperty('background',g+','+bg,'important');
      pg.setAttribute('data-jv-grid',g);
    });
  }
  /* the square the .pptx repeats: {src, px, size, x, y}, its size and the
     place of its first corner in shares of the page's width. null with no
     grid, or a ground that is not one colour. */
  function sbPptxGrid(){
    var l=sbGridOut(),pgx=sbExportPg||sbExportPage(),e=pgx.ext,
      bg=pageBgOf(pres.slides[0]),cv=document.createElement('canvas');
    if(!l||!e||/gradient|url\(/i.test(String(bg))) return null;
    var fw=pageById(pres.page||'16x9').mm[0]/25.4*96,step=sbGridStep(l,fw),
      n=l.grid==='graph'?5:1,N=Math.round(step*n*4),k=N/(step*n),
      x=cv.getContext('2d'),i,
      ink=sbInk(l.gc||(pageIsLight(bg)?'#000000':'#ffffff'),sbGridStrength(l));
    cv.width=cv.height=N;
    x.fillStyle=tokVal(bg)||bg;x.fillRect(0,0,N,N);
    x.fillStyle=ink;
    if(l.grid==='dots'){
      var c=N/2,gr=x.createRadialGradient(c,c,0,c,c,1.6*k);
      gr.addColorStop(0,ink);gr.addColorStop(1.1/1.6,ink);
      gr.addColorStop(1,sbInk(l.gc||(pageIsLight(bg)?'#000000':'#ffffff'),0));
      x.fillStyle=gr;x.fillRect(0,0,N,N);
    } else {
      for(i=0;i<n;i++){
        x.fillRect(i*step*k,0,k,N);x.fillRect(0,i*step*k,N,k);
      }
      if(n>1){x.fillRect(0,0,k,N);x.fillRect(0,0,N,k);}
    }
    /* the frame is e.w percent of the page, and so many pixels of its own */
    var frame=100/e.w,ratio=pgx.mm[1]/pgx.mm[0];
    return {src:cv.toDataURL('image/png'),px:N,size:step*n/fw*frame,
      x:-e.x/e.w,y:-e.y/e.h*ratio};
  }
  /* the slide inside an exported page: the frame where it lies in the
     board's extent, so the page shows everything round it */
  function sbExportPlace(slideEl){
    if(!isStarboard()) return;
    var e=(sbExportPg||sbExportPage()).ext;
    slideEl.style.position='absolute';
    slideEl.style.left=(-e.x/e.w*100)+'%';
    slideEl.style.top=(-e.y/e.h*100)+'%';
    slideEl.style.width=(100/e.w*100)+'%';
    slideEl.style.height=(100/e.h*100)+'%';
    slideEl.style.right='auto';slideEl.style.bottom='auto';
    /* the board's colour is the whole page's, not the frame's */
    var bg=pageBgOf(pres.slides[0]);
    slideEl.style.setProperty('background','transparent','important');
    if(slideEl.parentNode) slideEl.parentNode.style.setProperty('background',bg,'important');
  }
  /* a .pptx item, measured against the board instead of the frame */
  function sbPptxRemap(items){
    var e=(sbExportPg||sbExportPage()).ext;
    function X(v){return (v-e.x)/e.w*100;}
    function Y(v){return (v-e.y)/e.h*100;}
    var kh=100/e.h;
    items.forEach(function(it){
      if(isFinite(it.x)) it.x=X(it.x);
      if(isFinite(it.y)) it.y=Y(it.y);
      if(isFinite(it.w)) it.w=it.w*100/e.w;
      if(isFinite(it.h)) it.h=it.h*kh;
      if(isFinite(it.x1)) it.x1=X(it.x1);
      if(isFinite(it.x2)) it.x2=X(it.x2);
      if(isFinite(it.y1)) it.y1=Y(it.y1);
      if(isFinite(it.y2)) it.y2=Y(it.y2);
      if(isFinite(it.sizePct)) it.sizePct=it.sizePct*kh;
      if(isFinite(it.swPct)) it.swPct=it.swPct*kh;
      else if(it.t==='rect'||it.t==='line'||it.t==='draw') it.swPct=0.41667*kh;
      (it.paras||[]).forEach(function(p){
        if(isFinite(p.sizePct)) p.sizePct=p.sizePct*kh;
        (p.runs||[]).forEach(function(r){
          if(isFinite(r.sizePct)) r.sizePct=r.sizePct*kh;});
      });
    });
    return items;
  }
  /* ---- wired once ------------------------------------------------------ */
  function sbBoot(){
    stage.addEventListener('wheel',function(e){
      if(!sbOn()) return;
      if(mode==='view') sbShowWheel(e); else sbWheel(e);
    },{passive:false});
    stage.addEventListener('mousedown',sbPress,true);
    document.addEventListener('mouseup',sbStarSoon);
    document.addEventListener('focusout',sbStarSoon);
    stage.addEventListener('contextmenu',sbForward,true);
    stage.addEventListener('dblclick',sbForward,true);
    document.addEventListener('keydown',sbKey,true);
    document.addEventListener('keyup',sbKeyUp,true);
    window.addEventListener('blur',function(){
      sbSpace=false;deckEl.classList.remove('sb-space');});
    var go=$('#sb-start-go');
    if(go) go.addEventListener('click',function(){sbGoStart();});
    var set=$('#sb-start-set');
    if(set) set.addEventListener('click',sbSetStart);
    var fit=$('#sb-fit');
    if(fit) fit.addEventListener('click',sbFitAll);
    var pan=$('#sb-pan');
    if(pan) pan.addEventListener('click',function(){
      sbPan=!sbPan;sbPanSync();});
    sbLookBoot();
  }
