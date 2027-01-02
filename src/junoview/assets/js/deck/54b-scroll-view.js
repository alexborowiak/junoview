/* 54b-scroll-view.js: every slide one under the next while you build
   them. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- The scroll view ----
     View > Scroll view stacks every slide in the editor's stage, one under
     the next, so you scroll through the deck as you build it.

     The editor edits one slide: the selection, the ribbon, the panes, undo
     and the strip all read `cur` and the stage's one live page. So the
     slide you are on is the real page, in its place in the column, and
     every other slide is a picture of itself, drawn by the export's
     renderer (fillPrintPage) at the live page's size. Scroll, and the
     slide that settles in the middle of the view becomes the one you are
     on; click a picture and it becomes the current slide, with what you
     clicked selected. The picture and the live page are the same size, so
     the swap moves nothing.

     The live page stays the stage's first child (renderSlide builds it
     there, and the editor's many lookups take stage.querySelector('.slide')
     and '.annot-layer' to mean it). The pictures follow it in the DOM and
     are put in deck order by CSS `order`. A picture carries no ids and no
     contenteditable, and its page is inert: a picture of a control is
     never a second control. Its items keep data-idx, which its own arrows
     find their ends by; every lookup by data-idx is the live layer's.

     A picture is redrawn only when what it shows changed (its slide, its
     place, or the deck-wide things every slide wears) and only once it is
     near the view, so a long deck costs what is on screen.

     Between the slides: the scrolling page's choice, one setting for both
     (a faint line, a strong one, none, or spaced). Like that page, a way
     of looking: remembered in this browser, never stored with the deck.

     Across: the same column laid on its side, View's Across tile (the
     setting the scrolling page shares, 54-scroll-show.js). The pages run
     left to right, each as tall as the view, and the one that settles in
     the middle of the row is the one you edit. Everything above holds
     turned through a right angle (what is near the view, what is in the
     middle, where the page you are on is put back). Two things are the
     row's own: a wheel turned the ordinary way goes along it (unless a
     page zoomed taller than the view has its own height to scroll), and
     Left and Right with nothing selected step the slides as Up and Down
     do. A talk's keys between its parts stand aside for them: its Left
     and Right are Shift's here (partKeyStep, 57c). The thumbnails along
     the bottom belong to 54c; while they are there they are the row's
     scrollbar, and the stage keeps none of its own under them. */
  var SV_KEY='junoview:deck:scrollview';
  var svOn=false;
  var svSlots=[],svSeps=[];       /* by deck position */
  var svW=0,svH=0;                /* the live page's size, and every picture's */
  var svLastCur=-1,svFromScroll=false,svIgnoreUntil=0,svPointer=false;
  var svSettleT=null,svNearT=null,svFrame=0;
  var svCarried=false;            /* the pictures are scaled, by a zoom (00) */
  var svDeckSigAt=0,svDeckSigWas='',svDeckSigGen=-1,svDeckSigOf=null;
  /* What every page wears (presLook, 55) redraws them all when it
     changes, but for these: a logbook's words are their own section's
     (lbPicSig), the guides are the live page's, and a script, the ink of
     a lecture and the kit the colours came from are on no page */
  var SV_NOT={flow:1,flows:1,guides:1,scripts:1,lecs:1,kit:1};
  function svActive(){
    /* a logbook is always its pages one under the next, like paper; a
       board is never a column */
    if(typeof presKind==='function'){
      var k=presKind(pres);
      if(k==='starboard') return false;
      if(k==='logbook') return mode==='edit'&&!deckEl.hidden;
    }
    return svOn&&mode==='edit'&&!!pres&&!deckEl.hidden;
  }
  /* across, the column is a row */
  function svAcross(){return svActive()&&scrollAcross()&&!isLogbook();}
  /* the pages the column shows: one per slide, and a slide's versions
     are one page here as in the strip -- the one you are on, or the
     first */
  function svShown(){
    var out=[];
    /* one presentation at a time shows that presentation's pages */
    var ap=(typeof pzApartRun==='function')?pzApartRun():null;
    (pres.slides||[]).forEach(function(s,k){
      if(ap&&(k<ap.at||k>=ap.at+ap.n)) return;
      var r=altRun(k);
      if(!r){out.push(k);return;}
      var pick=(cur>=r.at&&cur<r.at+r.n)?cur:r.at;
      if(k===pick) out.push(k);
    });
    return out;
  }
  function svPageSize(s){
    var pg=pageOf(s);
    /* This is an on-screen picture, not the print sheet. Building an A0
       picture at 96dpi made every hidden preview 3179 x 4494 before it was
       shrunk to the stage: tens of MB of raster/compositor memory for one
       plain page, and much more once it held images. Keep the established
       1280px slide currency, preserving only the page's aspect ratio. PDF
       export still builds the physical paper dimensions in buildPrintRoot. */
    var edge=1280;
    return pg.aw>=pg.ah
      ?[edge,Math.round(edge*pg.ah/pg.aw)]
      :[Math.round(edge*pg.aw/pg.ah),edge];
  }
  function svDeckSig(){
    var now=Date.now();
    /* the 250 ms memo is for a scroll's run of passes. An edit or an undo
       (deckGen) or another deck is never answered from it: a deck-wide
       change -- Numbers, a theme, a style -- made within 250 ms of the
       last pass left every picture drawn the old way, for good */
    if(now-svDeckSigAt<250&&svDeckSigGen===deckGen&&svDeckSigOf===pres)
      return svDeckSigWas;
    numsFresh();
    try{svDeckSigWas=presLook(SV_NOT);}catch(e){svDeckSigWas=String(now);}
    svDeckSigAt=now;svDeckSigGen=deckGen;svDeckSigOf=pres;
    return svDeckSigWas;
  }
  function svSig(k,deck){
    var s=pres.slides[k];
    /* ...and what its figures are drawn from: the strip's own count of a
       notebook reloaded or closed, a kept copy arriving, a figure made
       live (filmRefGens, 55-sections-and-strip.js). None of these is an
       edit, so the slide's JSON alone would leave the old figure in the
       picture for good. */
    var g=(typeof filmRefGens==='function')?filmRefGens(s):'';
    /* a logbook page's words are its section's, not the slide's */
    if(typeof isLogbook==='function'&&isLogbook()) g+='|'+lbPicSig(k);
    try{
      var t=slideText(s);
      return k+'|'+t+'|'+g+'|'+slideNums(s,t)+'|'+svFurn(k)+'|'+deck;
    }catch(e){return '';}
  }
  /* page k's number, and its header, footer and watermark as they read
     there: a slide added, skipped or moved changes the others' */
  function svFurn(k){
    return (pres.showNums?(isLogbook()?lbPageNoOf(k).text:pzPageNo(k)):'')+'|'
      +furnText(JSON.stringify([pres.head||0,pres.foot||0,pres.wmark||0]),k)
      +'|'+(citeCfg().foot?citeFootFor(pres.slides[k]):'');
  }
  function svSlot(k){
    var sl=svSlots[k];
    if(sl) return sl;
    var el=document.createElement('div');
    el.className='sv-pic';el.dataset.si=String(k);
    el.setAttribute('aria-hidden','true');
    /* a press on a picture is a press on that slide; nothing behind the
       stage hears it (no marquee starts on the live page) */
    el.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      e.preventDefault();e.stopPropagation();
      svGoTo(+el.dataset.si,e.clientX,e.clientY);
    });
    el.addEventListener('mousedown',function(e){e.stopPropagation();});
    sl=svSlots[k]={el:el,sig:''};
    return sl;
  }
  function svSep(k){
    var e=svSeps[k];
    if(!e){
      e=svSeps[k]=document.createElement('div');
      e.className='sv-sep';e.setAttribute('aria-hidden','true');
    }
    return e;
  }
  /* a picture is the size its own page comes to in the stage; where every
     slide shares the page, that is the live page's size */
  function svFit(sl,k){
    var s=pres.slides[k];
    var z=(s&&pageRoom)?pageFit(pageOf(s),deckZoom||1):[svW,svH];
    sl.el.style.width=z[0]+'px';sl.el.style.height=z[1]+'px';
    var pg=sl.el.firstElementChild;
    if(!pg||!pg.dataset.pw) return;
    var k1=z[0]/(+pg.dataset.pw),k0=+pg.style.zoom;
    /* a zoom under way scales the picture as it was laid out (00, A zoom
       carries the page); it is laid out again when the zoom stops */
    if(zoomMoving&&k0){
      pg.style.transformOrigin='0 0';
      pg.style.transform='scale('+(k1/k0).toFixed(5)+')';
      return;
    }
    pg.style.zoom=k1.toFixed(4);
    if(pg.style.transform) pg.style.transform='';
  }
  /* a line as long as the join it marks: a page's width down the column,
     its height across the row */
  function svSepFit(e){
    var ac=scrollAcross();
    e.style.width=ac?'':svW+'px';
    e.style.height=ac?svH+'px':'';
  }
  /* ---- The place held ----
     Where the view is, as a page and how far down it: what stays where it
     is while the pages change size round it (a pane docks, the window is
     resized) and what a file left and come back to shows again. The line
     held is the one at the middle of the view or, while words are written
     and the caret is in view, the caret's. {k: the page, f: how far down
     it, o: how far down the view that is} */
  function svPlaceGet(){
    var live=svActive()&&stage.firstElementChild,ac=scrollAcross(),
      r=stage.getBoundingClientRect(),lo=ac?r.left:r.top,
      len=ac?r.width:r.height,at=lo+len/2,best=null,bd=1e9;
    if(!live||!len) return null;
    var ed=activeTextEditable(),sl=window.getSelection();
    if(!ac&&ed&&sl&&sl.rangeCount&&ed.contains(sl.focusNode)){
      var q=sl.getRangeAt(0).getClientRects()[0];
      if(q&&q.top>=r.top&&q.bottom<=r.bottom) at=q.top+q.height/2;
    }
    svShown().forEach(function(k){
      var el=k===cur?live:(svSlots[k]&&svSlots[k].el);
      if(!el||!el.isConnected) return;
      var b=el.getBoundingClientRect(),a=ac?b.left:b.top,
        z=ac?b.right:b.bottom,d=at<a?a-at:at>z?at-z:0;
      if(z>a&&d<bd){bd=d;best={k:k,f:(at-a)/(z-a),o:at-lo,cur:cur};}
    });
    return best;
  }
  function svPlacePut(p){
    var el=p&&(p.k===cur?stage.firstElementChild
      :(svSlots[p.k]&&svSlots[p.k].el));
    if(!el||!el.isConnected||!svActive()) return false;
    var ac=scrollAcross(),r=stage.getBoundingClientRect(),
      b=el.getBoundingClientRect(),
      o=Math.min(p.o,(ac?r.width:r.height)-30);
    svIgnoreUntil=performance.now()+250;
    if(ac) stage.scrollLeft+=b.left+p.f*b.width-(r.left+o);
    else stage.scrollTop+=b.top+p.f*b.height-(r.top+o);
    return true;
  }
  /* asked as the live page is about to be w by h: the place, when that
     moves the pages and no zoom is holding a place of its own (zoomAt) */
  function svHolds(w,h){
    if(!svW||zoomAnchored||!svActive()
       ||(Math.abs(w-svW)<0.5&&Math.abs(h-svH)<0.5)) return null;
    return svPlaceGet();
  }
  /* Where each file was left, by name, for the visit: a page of the column
     (svPlaceGet), or a board's view. Kept as the file goes off screen and
     put back once as it comes, when it comes on the page it was left on.
     viewCame: the file whose place was put back. */
  var viewWas={},viewDue=true,viewCame=null;
  function viewKeep(){
    if(!pres||!pres.name||mode!=='edit'||deckEl.hidden||viewDue) return;
    viewWas[pres.name]=isStarboard()?{sb:{x:sbX,y:sbY,z:deckZoom||1}}
      :svPlaceGet();
    viewDue=true;viewCame=null;
  }
  function viewBack(){
    if(!viewDue||!pres||!svActive()) return viewCame===pres;
    viewDue=false;
    var p=viewWas[pres.name];
    viewCame=p&&p.cur===cur&&svPlacePut(p)?pres:null;
    return !!viewCame;
  }
  /* sizeSlideTo, every time the live page is sized. `held`: svHolds */
  function svSize(w,h,held){
    if(!svActive()) return;
    var same=Math.abs(w-svW)<0.5&&Math.abs(h-svH)<0.5;
    /* (a zoom that has stopped: the pictures it carried are drawn) */
    if(same&&(zoomMoving||!svCarried)) return;
    svW=w;svH=h;svCarried=zoomMoving;
    svSlots.forEach(function(sl,k){if(sl) svFit(sl,k);});
    svSeps.forEach(function(e){if(e) svSepFit(e);});
    /* a zoom keeps its own place (zoomAt) */
    if(same||zoomAnchored) return;
    /* every page above changed height too: what was in view still is */
    if(held&&svPlacePut(held)) return;
    /* (the first time: the slide you are on, once the column has settled) */
    requestAnimationFrame(function(){
      var live=svActive()&&stage.firstElementChild;
      if(live&&viewCame!==pres) svReveal(live);
    });
  }
  /* one picture, drawn the way the export draws a page: view mode,
     fully built, nothing selected, the editor's own frame of a flip
     book -- and everything put back */
  function svPaint(k,deck){
    var sl=svSlots[k],s=pres.slides[k];
    if(!sl||!s||!sl.el.isConnected) return false;
    var sig=svSig(k,deck);
    if(sig&&sl.sig===sig) return false;
    var nat=svPageSize(s);
    sl.el.textContent='';
    var bg=pageBgOf(s);
    sl.el.style.setProperty('--page-bg',bg);
    /* lit for itself, as the live page is (applyPageBg) */
    sl.el.classList.toggle('page-light',pageIsLight(bg));
    var page=document.createElement('div');page.className='print-page';
    page.style.width=nat[0]+'px';page.style.height=nat[1]+'px';
    page.dataset.pw=String(nat[0]);
    page.setAttribute('inert','');
    sl.el.appendChild(page);
    var m=mode,rc=revealCount,c=cur,sa=selAnnot,ss=selSet,ff=flipForce;
    /* ...and the slide '@section' resolves against, which the picture's
       render sets to its own slide. Left there, the live page's section
       chip and colour would read the last picture's section. */
    var ps=paintSlide;
    mode='view';revealCount=99999;cur=k;selAnnot=null;selSet=[];
    /* each book on the page the editor shows it at (a.at), as the live
       page does. Drawn fully built, every flip book would turn to its last
       page, so the slide you had just left would change its book's picture
       (and shape) as it became a picture. */
    var bk=slideBook(s);
    flipForce=bk?(bk.at||0):null;printAll=1;
    /* a logbook's picture draws no running text, because the live page's
       column lies over it, unless it is another section's */
    lbPic={key:(typeof isLogbook==='function'&&isLogbook())
      ?lbKey(pres.slides[c]):null};
    try{fillPrintPage(page,s,k,pageOf(),nat[1]);}
    catch(err){
      if(window.console&&console.error)
        console.error('Junoview: slide '+(k+1)+' could not be drawn',err);
    }
    finally{
      mode=m;revealCount=rc;cur=c;selAnnot=sa;selSet=ss;flipForce=ff;
      printAll=0;paintSlide=ps;lbPic=0;
    }
    $$('[id]:not(svg,svg *),[contenteditable]',page).forEach(function(n){
      n.removeAttribute('id');n.removeAttribute('contenteditable');});
    $$('.sel,.grpsel',page).forEach(function(n){
      n.classList.remove('sel','grpsel','an-grouped');});
    $$('.an-grpframe',page).forEach(function(n){n.remove();});
    /* a clip in a picture is a still: it never plays, never speaks */
    $$('video,audio',page).forEach(function(md){
      try{md.pause();}catch(e){}
      md.removeAttribute('autoplay');md.muted=true;});
    svFit(sl,k);
    if(typeset) typeset(page);
    sl.sig=sig;
    return true;
  }
  /* a picture's own arrows, when a figure on it finishes fitting
     (scheduleArrowRedraw hands them here) */
  function svArrowsSoon(layer){
    clearTimeout(layer._svArrT);
    layer._svArrT=setTimeout(function(){
      var s=layer._paintSlide;
      if(!s||!layer.isConnected) return;
      var m=mode,sa=selAnnot,ss=selSet,kp=pres,ps=paintSlide;
      mode='view';selAnnot=null;selSet=[];paintSlide=s;
      if(layer._lookPres) pres=layer._lookPres;
      try{redrawArrows(layer,s,false,true);mkFollow(layer,s);}
      finally{mode=m;selAnnot=sa;selSet=ss;pres=kp;paintSlide=ps;}
    },0);
  }
  /* the pictures on screen now (urgent), or near it */
  function svPaintPass(near,limit){
    if(!svActive()) return 0;
    var deck=svDeckSig(),r=stage.getBoundingClientRect(),done=0;
    var ac=scrollAcross();
    var reach=near?Math.max(400,ac?r.width:r.height):0;
    svShown().some(function(k){
      if(k===cur) return false;
      var sl=svSlots[k]; if(!sl||!sl.el.isConnected) return false;
      var b=sl.el.getBoundingClientRect();
      if(ac?(b.right<r.left-reach||b.left>r.right+reach)
         :(b.bottom<r.top-reach||b.top>r.bottom+reach)) return false;
      if(svPaint(k,deck)) done++;
      return !!limit&&done>=limit;
    });
    return done;
  }
  function svNearSoon(){
    clearTimeout(svNearT);
    svNearT=setTimeout(function(){svPaintPass(true);},90);
  }
  /* the slide the click landed on becomes the one you edit, and the
     thing under the pointer is selected, as a click on the live page
     would have done */
  /* (returns the point, moved with the page: below) */
  function svGoTo(k,x,y){
    if(!pres.slides[k]) return null;
    /* The point goes with the page. A page partly out of the stage is
       brought into view as it becomes the one edited (svReveal), so it can
       move from under the pointer. Without this, a box pressed on a page
       near the stage's foot would not be selected, and words dropped on it
       would land on the page's empty part. The point is the same place on
       the page, wherever it now is. */
    var pc=(x!=null&&k!==cur&&svSlots[k])?svSlots[k].el:null,
      pr=pc&&pc.isConnected?pc.getBoundingClientRect():null;
    if(k!==cur){
      svFromScroll=true;
      try{go(k);}finally{svFromScroll=false;}
    }
    var layer=stage.querySelector('.annot-layer');
    var live=stage.querySelector('.slide.sv-live'),
      lr=(pr&&pr.width&&pr.height&&live)?live.getBoundingClientRect():null;
    if(lr&&lr.width&&lr.height){
      x=lr.left+(x-pr.left)*lr.width/pr.width;
      y=lr.top+(y-pr.top)*lr.height/pr.height;
    }
    if(!layer) return null;
    var hit=(x!=null)&&document.elementFromPoint(x,y);
    var it=hit&&hit.closest&&hit.closest('.an-item[data-idx]');
    var idx=it&&layer.contains(it)&&it.getAttribute('data-idx');
    /* nothing under the pointer (or a scroll): the slide is selected, as a
       thumbnail click selects it, so the ribbon leaves Style or Object for
       a selection that is gone */
    selectAnnot(layer,(idx&&/^\d+$/.test(idx))?+idx:null);
    return x!=null?{x:x,y:y}:null;
  }
  /* ---- An object dragged onto another page ----
     In the scroll view a page is no box its objects are kept in: what is
     let go with its middle over another slide's page goes to that slide,
     at the same place on the screen, and that slide becomes the one
     edited with it selected. Its tied caption goes with it; an arrow tied
     to something left behind lets go of it there. Returns whether it went
     (the drag's one undo step is the caller's markDirty). */
  function svCarry(layer,s,idxs){
    if(!svActive()||!layer||!s||!idxs||!idxs.length) return false;
    var lr=layer.getBoundingClientRect();
    if(!lr.width||!lr.height) return false;
    var bb=null;
    idxs.forEach(function(i){
      var r=annotRectPct(layer,s,i);
      if(!r) return;
      bb=bb?{l:Math.min(bb.l,r.l),t:Math.min(bb.t,r.t),r:Math.max(bb.r,r.r),
        b:Math.max(bb.b,r.b)}:{l:r.l,t:r.t,r:r.r,b:r.b};
    });
    if(!bb) return false;
    var cx=lr.left+(bb.l+bb.r)/2*lr.width/100,
      cy=lr.top+(bb.t+bb.b)/2*lr.height/100;
    /* still over its own page: it stays */
    if(cx>=lr.left&&cx<=lr.right&&cy>=lr.top&&cy<=lr.bottom) return false;
    var to=-1,tr=null;
    svSlots.forEach(function(sl,k){
      if(to>=0||k===cur||!sl||!sl.el||!sl.el.isConnected) return;
      var r=sl.el.getBoundingClientRect();
      if(r.width&&cx>=r.left&&cx<=r.right&&cy>=r.top&&cy<=r.bottom){
        to=k;tr=r;}
    });
    var dest=to>=0?pres.slides[to]:null;
    if(!dest) return false;
    /* the same place on the screen, in the other page's numbers */
    var kx=lr.width/tr.width,ky=lr.height/tr.height;
    function X(v){return Math.round(((lr.left+v*lr.width/100-tr.left)
      /tr.width*100)*1000)/1000;}
    function Y(v){return Math.round(((lr.top+v*lr.height/100-tr.top)
      /tr.height*100)*1000)/1000;}
    var take=idxs.slice();
    idxs.forEach(function(i){
      var ci=capOfFig(s,s.annots[i]);
      if(ci>=0&&take.indexOf(ci)<0) take.push(ci);
    });
    take=mkWith(s,take);
    take=take.filter(function(i){return !!s.annots[i];})
      .sort(function(p,q){return p-q;});
    var moving=take.map(function(i){return s.annots[i];});
    var before=s.annots.slice(),ends=tiedEnds(s);
    dest.annots=dest.annots||[];
    var base=dest.annots.length,at={};
    take.forEach(function(i,n){at[i]=base+n;});
    /* clicks of their own in that slide's build */
    animAnew(dest,moving);
    moving.forEach(function(a){
      if(a.k==='arrow'){
        a.x1=X(a.x1);a.y1=Y(a.y1);a.x2=X(a.x2);a.y2=Y(a.y2);
        if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){
          return [X(m[0]),Y(m[1])].concat(m.slice(2));});
        ['1','2'].forEach(function(w){
          var c=a['c'+w];
          if(!c||typeof c.i!=='number') return;
          if(at[c.i]!=null) a['c'+w]=tieAt(c,at[c.i]);
          else delete a['c'+w];
        });
      } else if(a.anch){
        var p=anchorPos(a,a.w,a.h);
        anchorSet(a,X(p.x),Y(p.y),a.w!=null?a.w*kx:a.w,a.h!=null?a.h*ky:a.h);
      } else {
        a.x=X(a.x);a.y=Y(a.y);
        if(typeof a.w==='number') a.w=a.w*kx;
        if(typeof a.h==='number') a.h=a.h*ky;
      }
      /* a group's look travels with its members */
      if(a.grp!=null&&s.grpmeta&&s.grpmeta[a.grp]){
        dest.grpmeta=dest.grpmeta||{};
        if(!dest.grpmeta[a.grp]) dest.grpmeta[a.grp]=deep(s.grpmeta[a.grp]);
      }
      dest.annots.push(a);
    });
    take.slice().reverse().forEach(function(i){s.annots.splice(i,1);});
    retieAfter(s,before,ends);
    var sel=moving.map(function(a,n){return base+n;});
    svGoTo(to);
    var nl=stage.querySelector('.annot-layer');
    if(nl&&typeof selectMany==='function') selectMany(nl,sel);
    return true;
  }
  /* bring the live page into view: centred if it fits, its top if not */
  function svReveal(el){
    var r=stage.getBoundingClientRect(),b=el.getBoundingClientRect();
    /* across, the same along the row */
    if(scrollAcross()){
      if(b.left>=r.left&&b.right<=r.right) return;
      var tx=(b.width<=r.width)
        ?stage.scrollLeft+(b.left-r.left)-(r.width-b.width)/2
        :stage.scrollLeft+(b.left-r.left)-18;
      svIgnoreUntil=performance.now()+250;
      stage.scrollLeft=Math.max(0,tx);
      return;
    }
    if(b.top>=r.top&&b.bottom<=r.bottom) return;
    var to=(b.height<=r.height)
      ?stage.scrollTop+(b.top-r.top)-(r.height-b.height)/2
      :stage.scrollTop+(b.top-r.top)-18;
    svIgnoreUntil=performance.now()+250;
    stage.scrollTop=Math.max(0,to);
  }
  /* renderSlide, every time, at its very end: the column around the
     page it has just built */
  function svAfterRender(top,left){
    var on=svActive();
    var was=stage.classList.contains('sv');
    deckEl.classList.toggle('scrollview',on);
    stage.classList.toggle('sv',on);
    if(!on){if(was||svSlots.length) svDrop();return;}
    stage.setAttribute('data-sep',scrollSepGet());
    /* which way it runs, and the thumbnails under it. Either changing is
       the stage changing shape: the page is measured again */
    var ac=scrollAcross()&&!isLogbook(),
      turned=(stage.getAttribute('data-dir')==='across')!==ac;
    if(ac) stage.setAttribute('data-dir','across');
    else stage.removeAttribute('data-dir');
    stage.toggleAttribute('data-bar',ac&&!svRailOn());
    if(typeof svRailSync==='function'&&svRailSync()) turned=true;
    var live=stage.firstElementChild;
    if(!live) return;
    live.classList.add('sv-live');
    /* the live page is lit for itself here; the deck carries no
       .page-light while the column is up (applyPageBg) */
    if(!was) applyPageBg();
    live.classList.toggle('page-light',
      pageIsLight(pageBgOf(pres.slides[cur])));
    var n=(pres.slides||[]).length;
    for(var k=n;k<svSlots.length;k++){
      if(svSlots[k]) svSlots[k].el.remove();
      if(svSeps[k]) svSeps[k].remove();
    }
    svSlots.length=Math.min(svSlots.length,n);
    svSeps.length=Math.min(svSeps.length,n);
    /* pages no longer shown (another presentation, one at a time) and the
       line above the first page leave the column */
    var shown=svShown(),isShown={};
    shown.forEach(function(k){isShown[k]=1;});
    svSlots.forEach(function(sl,k){
      if(sl&&!isShown[k]&&sl.el.parentNode) sl.el.remove();});
    svSeps.forEach(function(e,k){
      if(e&&(!isShown[k]||k===shown[0])&&e.parentNode) e.remove();});
    /* ...and where the next presentation begins, a band with its name */
    var pzAt={};
    if(typeof pzLinesOn==='function'&&pzLinesOn()){
      var rn=pzRunNames();
      sectionRuns().forEach(function(r){
        if(r.at>0) pzAt[r.at]=rn[r.at]||{name:r.name};});
    }
    shown.forEach(function(k,i){
      var el=live;
      if(k!==cur){
        var sl=svSlot(k);
        el=sl.el;
        stage.appendChild(el);
        if(svW) svFit(sl,k);
      }
      el.style.order=String(k*2);
      if(i){
        var sep=svSep(k),pz=pzAt[k];
        sep.style.order=String(k*2-1);
        if(sep.classList.contains('pz')!==!!pz) sep.classList.toggle('pz',!!pz);
        if(pz){
          sep.setAttribute('data-name',pz.name);
          if(pz.color) sep.style.setProperty('--pzl',pz.color);
          else sep.style.removeProperty('--pzl');
        } else sep.removeAttribute('data-name');
        if(svW) svSepFit(sep);
        stage.appendChild(sep);
      }
    });
    /* the stage just took the column's shape: measure the page again
       in it before anything is placed by its size */
    if(!was||turned) applyZoom();
    svIgnoreUntil=performance.now()+250;
    /* turned, the old way's place means nothing: start from the beginning
       and find the page you are on again */
    stage.scrollTop=turned?0:top;
    stage.scrollLeft=turned?0:(left||0);
    if(turned) svLastCur=-1;
    var moved=(cur!==svLastCur);
    svLastCur=cur;
    if(moved&&!svFromScroll) svReveal(live);
    if(viewDue) viewBack();
    svPaintPass(false);       /* what is on screen, now: no empty page */
    svNearSoon();             /* and what is next to it, in a moment */
    /* a logbook's column, now its pages are in place */
    if(typeof lbAfterRender==='function') lbAfterRender();
  }
  function svDrop(){
    svSlots.forEach(function(sl){if(sl) sl.el.remove();});
    svSeps.forEach(function(e){if(e) e.remove();});
    svSlots=[];svSeps=[];svLastCur=-1;svW=0;svH=0;
    stage.removeAttribute('data-sep');
    stage.removeAttribute('data-dir');stage.removeAttribute('data-bar');
    /* the thumbnails go with the row, and so does the room they held */
    if(typeof svRailSync==='function'&&svRailSync()) applyZoom();
    var live=stage.firstElementChild;
    if(live){
      live.classList.remove('sv-live','page-light');live.style.order='';}
    applyPageBg();             /* the deck is lit by the live page again */
  }
  /* scrolling: draw what comes into view a frame at a time, and when it
     settles, the slide in the middle is the one you are on */
  function svOnScroll(){
    if(!svActive()) return;
    if(!svFrame) svFrame=requestAnimationFrame(function(){
      svFrame=0;
      if(svPaintPass(false,1)) svOnScroll();
    });
    svNearSoon();
    if(performance.now()<svIgnoreUntil) return;
    clearTimeout(svSettleT);
    svSettleT=setTimeout(svSettle,160);
  }
  function svSettle(){
    svSettleT=null;
    if(!svActive()||svPointer) return;
    /* typing in a box: the slide stays yours until you leave it. In a
       logbook's words the page in the middle is the one you are on, the
       caret staying where it is (within its section: the words of another
       are another column) */
    var ae=document.activeElement,
      inLb=!!(ae&&isLogbook()&&ae.classList.contains('lb-tx'));
    if(ae&&ae.isContentEditable&&stage.contains(ae)&&!inLb) return;
    var r=stage.getBoundingClientRect(),mid=r.top+r.height/2;
    var at=-1,best=1e9,live=stage.firstElementChild,ac=scrollAcross();
    /* across, the middle of the row */
    if(ac) mid=r.left+r.width/2;
    svShown().forEach(function(k){
      var el=(k===cur)?live:(svSlots[k]&&svSlots[k].el);
      if(!el||!el.isConnected) return;
      var b=el.getBoundingClientRect(),lo=ac?b.left:b.top,hi=ac?b.right:b.bottom;
      var d=(mid<lo)?lo-mid:(mid>hi?mid-hi:0);
      if(d<best){best=d;at=k;}
    });
    if(at<0||at===cur) return;
    if(!inLb) svGoTo(at);
    else if(lbKey(pres.slides[at])===lbLiveKey()) lbGoPage(at,true);
  }
  /* the View tab's tiles, and the settings the scrolling page shares */
  var SV_SEP_TILE={faint:'Faint divider',strong:'Strong divider',
    none:'No divider',gap:'Gap, no divider'};
  function svSyncBtns(){
    var b=$('#vw-scroll'),l=$('#vw-scroll-lines'),t=$('#vw-scroll-lines-t');
    if(b) b.setAttribute('aria-pressed',svOn?'true':'false');
    if(l){
      var v=scrollSepGet(),name='Faint';
      SCROLL_SEPS.forEach(function(o){if(o[0]===v) name=o[1];});
      /* the scrolling page's one word sits under its "Between slides"
         label; the tile has no label, and "Faint" alone would name
         nothing */
      var word=SV_SEP_TILE[v]||name;
      /* there only while the slides scroll: a greyed tile is no choice */
      if(l.hidden===svOn){l.hidden=!svOn;rbnRegroupFor(l);}
      l.setAttribute('aria-label','Between slides: '+name);
      if(t&&t.textContent!==word) t.textContent=word;
    }
    /* Across says which way both scrolls run; Thumbnail row means something
       only across, and nothing while the Thumbnails panel is that row */
    var d=$('#vw-scroll-dir'),r=$('#vw-scroll-rail');
    if(d) d.setAttribute('aria-pressed',scrollAcross()?'true':'false');
    if(r){
      var row=scrollAcross()&&!svFilmFoot();
      if(r.hidden===row){r.hidden=!row;rbnRegroupFor(r);}
      r.setAttribute('aria-pressed',scrollRailOn()?'true':'false');
    }
  }
  function svToggle(){
    svOn=!svOn;
    lsSet(SV_KEY,svOn?'1':'',true);
    if(!svOn) svDrop();
    else stage.classList.add('sv');       /* measured in its column shape */
    svLastCur=-1;
    renderSlide();
    svSyncBtns();
  }
  /* Across. From Scroll view off it is one click to the slides in a row:
     the view comes on with it. Turning Across off leaves Scroll view on,
     down the column. */
  function svToggleDir(){
    var ac=!scrollAcross();
    scrollAcrossSet(ac);
    if(ac&&!svOn){svOn=true;lsSet(SV_KEY,'1',true);stage.classList.add('sv');}
    svLastCur=-1;
    if(!deckEl.hidden&&mode==='edit') renderSlide();
    svSyncBtns();
    /* a talk whose parts are on Left and Right: say where they went */
    if(ac&&svActive()&&typeof partKeysArrows==='function'&&partKeysArrows())
      toast('Hold Shift with ← or → to go between linked '
        +'presentations',6000);
  }
  function svToggleRail(){
    lsSet(SCROLL_RAIL_KEY,scrollRailOn()?'off':'',true);
    if(svActive()) renderSlide();
    if(typeof railKeepChanged==='function') railKeepChanged();
    svSyncBtns();
  }
  function svNextSep(){
    var v=scrollSepGet(),i=0;
    SCROLL_SEPS.forEach(function(o,j){if(o[0]===v) i=j;});
    var nx=SCROLL_SEPS[(i+1)%SCROLL_SEPS.length][0];
    lsSet(SCROLL_SEP_KEY,nx,true);
    if(svActive()){
      var live=stage.firstElementChild,ac=scrollAcross();
      var keep=live?live.getBoundingClientRect()[ac?'left':'top']:0;
      stage.setAttribute('data-sep',nx);
      /* the page you are on stays where it was on screen */
      if(live){
        svIgnoreUntil=performance.now()+250;
        if(ac) stage.scrollLeft+=live.getBoundingClientRect().left-keep;
        else stage.scrollTop+=live.getBoundingClientRect().top-keep;
      }
    }
    svSyncBtns();
  }
  /* a wheel along the row (scrollWheelAlong, 54). Something on a page that
     scrolls itself, such as a long table or a code cell, keeps the wheel
     it is turned over */
  function svWheel(e){
    if(!svAcross()) return;
    for(var n=e.target;n&&n!==stage&&n.nodeType===1;n=n.parentNode)
      if(n.scrollHeight>n.clientHeight+1
         &&/(auto|scroll)/.test(getComputedStyle(n).overflowY)) return;
    var by=scrollWheelAlong(e.deltaX,e.deltaY,e.deltaMode,
      e.ctrlKey||e.metaKey||e.shiftKey||e.altKey,
      stage.scrollHeight-stage.clientHeight,stage.clientWidth);
    if(!by) return;
    stage.scrollLeft+=by;
    e.preventDefault();
  }
  /* Left and Right with nothing selected, across: step a slide, as Up and
     Down do (55-sections-and-strip.js asks) */
  function svArrowStep(e){
    if(!svAcross()||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey) return 0;
    return e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
  }
  function scrollViewBoot(){
    svOn=lsGet(SV_KEY)==='1';
    var b=$('#vw-scroll'),l=$('#vw-scroll-lines');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();svToggle();});
    if(l) l.addEventListener('click',function(e){
      e.stopPropagation();svNextSep();});
    var d=$('#vw-scroll-dir'),r=$('#vw-scroll-rail');
    if(d) d.addEventListener('click',function(e){
      e.stopPropagation();svToggleDir();});
    if(r) r.addEventListener('click',function(e){
      e.stopPropagation();svToggleRail();});
    stage.addEventListener('wheel',svWheel,{passive:false});
    stage.addEventListener('scroll',svOnScroll,{passive:true});
    /* a drag on the live page is not a scroll to settle */
    stage.addEventListener('pointerdown',function(){svPointer=true;},true);
    window.addEventListener('pointerup',function(){svPointer=false;},true);
    window.addEventListener('pointercancel',function(){svPointer=false;},true);
    svSyncBtns();
  }
