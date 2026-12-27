  /* ---- Animation: the effect, the build order, and the pane ----
     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Its body is animBoot(), called from the boot
     sequence with the rest: an executing sub-IIFE here would take the
     enclosing IIFE with it if it threw. The early `return` on missing
     markup is deliberate. ---- */
  var animPaneSync=function(){},animPaneClose=function(){};
  /* opened by arming Quick animate, which lives in it */
  var animPaneOpen=function(){};
  /* setType and its re-render live inside animBoot's closure, so the
     gallery, which boots separately, cannot reach them. They are
     published the same way the pane's syncs are, rather than duplicating
     the write. */
  var animSetType=function(){};
  var animSetHl=function(){};   /* the highlight's two choices */
  var animSetPanels=function(){};   /* a figure's grid of panels */
  var HL_FX=[['','Bigger & coloured'],['grow','Bigger'],['colour','Coloured']];
  var HL_REST=[['','Dimmed'],['blur','Blurred'],['plain','As they are']];
  var animRibbonSync=function(){};
  /* ---- Click things in the order they should appear ----
     Clicking an object makes it the next thing animated; holding Shift
     and clicking makes those animations appear at the same time.
     Ordering is done on the objects, in the order you say them, rather
     than by dragging blocks in a list.

     It has the same shape as matchArm (35-arranging.js): a state object,
     a class on the deck, a .pickbar, Escape to cancel, and a running
     count that names Ctrl+Z, so there is one way to run a picking mode.

     The whole session is one undo step. markDirty() is called once, at
     Finish, so Ctrl+Z takes back the sequence rather than the last click.
     The running count in the bar shows where you are while it is open,
     and "Undo the last one" is the fine-grained escape. */
  var seqArm=null;
  function seqOn(){return !!seqArm;}
  /* Which digit is down. A modifier that is a key rather than a
     mouse-button flag has to be tracked, because MouseEvent carries only
     shift/ctrl/alt/meta. It is held only while the mode is armed,
     cleared when it ends, and swallowed so a digit cannot also mean what
     it means elsewhere in the editor. */
  var seqDigit=0;
  /* The effect the next click gives, and the letter that picks it. Keys
     are the first letter of what is on screen wherever that is free: F
     fade, A appear, N none, G grow (zoom's word collides with the canvas
     magnifier), U float up. Every one is printed on its button, because
     a mode whose shortcuts are invisible has none. */
  var SEQ_FX=[['none','From start','N'],['appear','Appear','A'],
    ['fade','Fade','F'],['rise','Float up','U'],['zoom','Grow','G'],
    /* more ways in. Typewriter is for words: on anything else it plays as
       a fade. */
    ['slide','Fly in','L'],['turn','Page turn','P'],
    ['type','Typewriter','T']];
  /* ---- Motion that keeps going ----
     An entrance plays once. These loop for as long as the object is on
     the slide, in the show only. Stored as a.motion; the renderer puts
     one class on the item and the keyframes do the rest, so an exported
     page keeps it too. Reduced motion turns them off, as it does every
     keyframe. */
  /* Every movement is listed on the shelf. The four tiles in the markup
     keep their ids; the rest are built beside them from the same list the
     panel reads, so the two cannot disagree. */
  var MOTION_FX=[['','None']];
  function motionFxSync(){
    if(MOTION_FX.length>1||typeof MOTIONS==='undefined') return;
    MOTIONS.forEach(function(m){MOTION_FX.push([m[0],m[1],m[4]]);});
  }
  function motionId(v){return '#anim-move-'+(v||'none');}
  function motionItems(){
    var s=pres.slides[cur],out=[];
    selIdxs().forEach(function(i){
      var x=(s&&s.annots||[])[i]; if(x) out.push(x);});
    return out;
  }
  /* classes matching `re` taken off an element. Through the attribute: an
     arrow or a drawing is an <svg>, whose className is not a string */
  function clsCut(el,re){
    el.setAttribute('class',(el.getAttribute('class')||'')
      .replace(re,' ').replace(/\s+/g,' ').trim());
  }
  var motionPvT=null,motionPvEls=[];
  function motionPreviewStop(){
    if(motionPvT){clearTimeout(motionPvT);motionPvT=null;}
    motionPvEls.forEach(function(el){
      /* thirteen movements, so the class is found rather than listed;
         an-mo-preview is what lets it play while selected */
      clsCut(el,/\ban-move-[a-z]+\b/g);
      el.classList.remove('an-mo-preview');
      /* ...and the real one is painted back, if it has one */
      var s=pres.slides[cur],i=+el.getAttribute('data-idx');
      var a=(s&&s.annots||[])[i];
      if(a&&a.motion){
        el.classList.add('an-move-'+a.motion);
        if(typeof motionPaint==='function') motionPaint(el,a);
      } else el.style.animation='';
    });
    motionPvEls=[];
  }
  function motionPreview(v){
    motionPreviewStop();
    var layer=stage&&stage.querySelector('.annot-layer'); if(!layer) return;
    selIdxs().slice(0,8).forEach(function(i){
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var s2=pres.slides[cur],a2=(s2&&s2.annots||[])[i];
      var fx=v||(a2&&a2.motion);if(!fx) return;
      clsCut(el,/\ban-move-[a-z]+\b/g);
      el.classList.add('an-move-'+fx,'an-mo-preview');
      /* the object's own numbers, so a preview is what you will get */
      if(a2&&a2.motion===fx&&typeof motionPaint==='function')
        motionPaint(el,a2);
      else el.style.animation='';
      motionPvEls.push(el);
    });
    motionPvT=setTimeout(motionPreviewStop,2400);
  }
  function motionBoot(){
    motionFxSync();
    var strip=$('#anim-move-strip');
    MOTION_FX.forEach(function(pr){
      var b=$(motionId(pr[0]));
      if(!b&&strip&&pr[0]){
        b=document.createElement('button');
        b.type='button';b.className='fx-tile';b.id='anim-move-'+pr[0];
        b.disabled=true;b.setAttribute('aria-pressed','false');
        b.title=pr[2]||pr[1];
        b.innerHTML=(typeof moIcon==='function'?(moIcon(pr[0])||''):'')
          +'<span>'+esc(pr[1])+'</span>';
        strip.appendChild(b);
      }
      if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();motionPreviewStop();
        var items=motionItems(); if(!items.length) return;
        items.forEach(function(a){
          if(pr[0]) a.motion=pr[0]; else delete a.motion;});
        moCommit();
        if(typeof animRibbonSync==='function') animRibbonSync();
      });
    });
  }
  function motionSync(){
    motionFxSync();
    var items=motionItems(),on=items.length>0;
    var now=on?(items[0].motion||''):null;
    if(items.some(function(a){return (a.motion||'')!==now;})) now='mixed';
    var grp=$('#anim-move');
    var label=now==='mixed'?'Mixed':now===''?'Still':
      ((MOTION_FX.find(function(p){return p[0]===now;})||[])[1]||'');
    if(grp.getAttribute('data-say')!==label) grp.setAttribute('data-say',label);
    MOTION_FX.forEach(function(pr){
      var b=$(motionId(pr[0])); if(!b) return;
      b.disabled=!on;
      b.setAttribute('aria-pressed',(on&&now===pr[0]).toString());
    });
  }
  /* ---- The typewriter ----
     The words are already in the DOM (the model is never split); the
     effect empties every text node under the item and puts the
     characters back a few at a time, so bold runs, links and bullets
     type out in place. The time is bounded (TYPE_MAX_MS) however long the
     box is, and every text node is restored whole at the end, or at once
     if the item leaves the page. One run at a time: a re-render part way
     starts again from the newest state. */
  var typeRun=null;
  function typeStop(){
    if(!typeRun) return;
    clearInterval(typeRun.t);
    typeRun.nodes.forEach(function(n){n.node.textContent=n.text;});
    typeRun.el.classList.remove('an-typing');
    typeRun=null;
  }
  /* Typing runs at about thirty characters a second, and a long box
     speeds up so it never takes more than four seconds. `part` types one
     piece of a box built bullet by bullet (the piece whose click this
     is), not the whole box including the bullets still hidden. */
  var TYPE_TICK=33,TYPE_MAX_MS=4000,TYPE_MIN_MS=1200;
  function typeInto(el,part){
    typeStop();
    if(!el||!motionOK()) return;
    var host=el.querySelector('.an-tx')||el;
    var roots=(part==null)?[host]:$$('[data-part="'+part+'"]',host);
    var nodes=[];
    roots.forEach(function(root){
      var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
      var n;
      while((n=walker.nextNode())){
        if(!n.textContent) continue;
        /* a piece still to come is hidden; typing it types nothing */
        var pe=n.parentNode&&n.parentNode.closest
          ?n.parentNode.closest('[data-part]'):null;
        if(part==null&&pe&&pe.style.visibility==='hidden') continue;
        nodes.push({node:n,text:n.textContent,shown:0});
      }
    });
    var total=0;
    nodes.forEach(function(x){total+=x.text.length;});
    if(!total) return;
    nodes.forEach(function(x){x.node.textContent='';});
    var per=Math.max(1,Math.ceil(total/(TYPE_MAX_MS/TYPE_TICK))),shown=0;
    /* a short line slows down, so three words are still a typing */
    var tick=Math.max(TYPE_TICK,Math.min(70,Math.round(TYPE_MIN_MS/total)));
    el.classList.add('an-typing');
    typeRun={el:el,nodes:nodes,t:0};
    typeRun.t=setInterval(function(){
      if(!el.isConnected){typeStop();return;}
      shown+=per;
      var left=shown;
      nodes.forEach(function(x){
        var take=Math.max(0,Math.min(x.text.length,left));
        if(take!==x.shown){x.node.textContent=x.text.slice(0,take);x.shown=take;}
        left-=x.text.length;
      });
      if(shown>=total) typeStop();
    },tick);
  }
  /* ---- Focus, on its click ----
     Three ways to make one thing the point for one click. `spot` blurs
     and dims every other item on the layer; `zoom` scales the stage
     (which survives a re-render, so the zoom in and the zoom back both
     move) about the item and slides it to the middle; `lens` floats a
     scaled copy of the item over the page. All three are painted by the
     reveal pass on the focus's stop and undone by the next render, which
     is the next click. focusSettle clears a zoom the stage still wears
     once nothing is focusing. */
  function focusClear(){
    if(!stage) return;
    if(stage.style.transform){stage.style.transform='';}
  }
  function focusPaint(layer,el,a){
    var f=animFocus(a); if(!f||!layer||!el) return;
    /* A thumbnail is a still. The zoom branch below moves the global
       stage; painted from a Story thumbnail it would throw the editor's
       page far off screen, and the strip's observer, watching the stage's
       style, would re-render the strip forever. The lens and the spot are
       DOM on the layer, harmless in a still; the zoom is the stage's
       alone. */
    if(typeof storyPaint!=='undefined'&&storyPaint&&f.fx==='zoom') return;
    /* Run paints nothing: the code runs, and its output is what arrives
       (53c-code-run.js) */
    if(f.fx==='run'){if(a.k==='code') cbShowRun(a);return;}
    layer.setAttribute('data-focus',f.fx);
    if(f.fx==='spot'){
      el.classList.add('an-spot');
      /* a frame later, so the softening is a transition rather than a cut */
      requestAnimationFrame(function(){
        if(layer.isConnected&&el.parentNode===layer&&layer.getAttribute('data-focus')==='spot')
          layer.classList.add('an-spotlit');
      });
    } else if(f.fx==='zoom'){
      var sr=stage.getBoundingClientRect(),r=el.getBoundingClientRect();
      if(!sr.width||!r.width) return;
      /* the stage may already be zoomed from a re-render: measure the
         item where it would be unzoomed */
      var cur2=stage.style.transform;
      if(cur2){stage.style.transition='none';stage.style.transform='';
        sr=stage.getBoundingClientRect();r=el.getBoundingClientRect();
        void stage.offsetWidth;stage.style.transition='';}
      var cx=r.left+r.width/2-sr.left,cy=r.top+r.height/2-sr.top;
      var k=Math.min(3,0.78*sr.width/r.width,0.78*sr.height/r.height);
      k=Math.max(1.15,k);
      stage.style.transformOrigin=cx.toFixed(1)+'px '+cy.toFixed(1)+'px';
      var tf='translate('+(sr.width/2-cx).toFixed(1)+'px,'
        +(sr.height/2-cy).toFixed(1)+'px) scale('+k.toFixed(3)+')';
      if(cur2===tf){stage.style.transform=tf;return;}
      requestAnimationFrame(function(){
        /* A second click can settle focus before this frame runs. */
        if(layer.isConnected&&el.parentNode===layer&&layer.getAttribute('data-focus')==='zoom')
          stage.style.transform=tf;
      });
    } else if(f.fx==='lens'){
      var old=layer.querySelector('.an-lens'); if(old) old.remove();
      var c=el.cloneNode(true);
      c.classList.remove('sel','grpsel','an-prebuild','an-ingrp');
      c.classList.add('an-lens');
      c.removeAttribute('data-idx');
      $$('.an-resize,.an-handle,.an-rotate,.an-rotz,.an-adj,.an-buildno,.an-readno,'
        +'.an-cellbtn,.cellparts,.an-endpt',c).forEach(function(n){n.remove();});
      var lr=layer.getBoundingClientRect(),r2=el.getBoundingClientRect();
      if(!lr.width||!r2.width) return;
      var k2=Math.max(1.3,Math.min(2.4,0.8*lr.width/r2.width,
        0.8*lr.height/r2.height));
      var cx2=r2.left+r2.width/2-lr.left,cy2=r2.top+r2.height/2-lr.top;
      c.style.transformOrigin='center center';
      c.style.transform='translate('+(lr.width/2-cx2).toFixed(1)+'px,'
        +(lr.height/2-cy2).toFixed(1)+'px) scale('+k2.toFixed(3)+')';
      c.style.animation='';
      layer.appendChild(c);
      requestAnimationFrame(function(){
        if(c.parentNode===layer) c.classList.add('an-lens-in');
      });
    }
  }
  function focusSettle(layer){
    /* Lazy Story thumbnails are stills, never commands to the live stage. */
    if(typeof storyPaint!=='undefined'&&storyPaint) return;
    if(!layer||layer.getAttribute('data-focus')==='zoom') return;
    focusClear();
  }
  /* the ribbon strip: None / Blur the rest / Zoom in / Magnify, on the
     selection, with the shared Preview button for the real object */
  function focusItem(){
    var s=pres.slides[cur];
    if(typeof selAnnot!=='number') return null;
    return annotByIdx(s,selAnnot)||null;
  }
  var focusPvT=null,focusPvLayer=null;
  function focusPreviewStop(){
    if(focusPvT){clearTimeout(focusPvT);focusPvT=null;}
    var layer=focusPvLayer; focusPvLayer=null;
    if(layer){
      layer.classList.remove('an-spotlit');
      layer.removeAttribute('data-focus');
      $$('.an-spot',layer).forEach(function(n){n.classList.remove('an-spot');});
      var l=layer.querySelector('.an-lens'); if(l) l.remove();
    }
    focusClear();
  }
  function focusPreview(fx){
    focusPreviewStop();
    if(!fx) return;
    var a=focusItem(); if(!a) return;
    var layer=stage&&stage.querySelector('.annot-layer'); if(!layer) return;
    var el=layer.querySelector('.an-item[data-idx="'+selAnnot+'"]');
    if(!el) return;
    focusPvLayer=layer;
    focusPaint(layer,el,{focus:{at:0,fx:fx}});
    focusPvT=setTimeout(focusPreviewStop,1800);
  }
  function focusBoot(){
    var strip=$('#anim-focus-strip'); if(!strip) return;
    [['','none']].concat(FOCUS_FX).forEach(function(pr){
      var b=$('#anim-focus-'+(pr[0]||'none')); if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();focusPreviewStop();
        focusSet(pr[0]);
      });
    });
  }
  /* give every selected thing this focus, on a click of its own at the
     end (the exit's default); '' takes it away. A thing that already
     has one keeps its click. */
  function focusSet(fx){
    var s=pres.slides[cur]; if(!s) return;
    var n=0;
    selIdxs().forEach(function(i){
      var a=s.annots[i]; if(!a) return;
      var f=animFocus(a);
      if(!fx){if(f){delete a.focus;n++;}return;}
      /* Run the code goes to code boxes that run, not to a box of coloured
         code */
      if(fx==='run'&&!cbExe(a)) return;
      a.focus={at:f?f.at:nextAnimOrder(s),fx:fx};
      n++;
    });
    if(!n) return;
    markDirty();repaintAnimation();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
  }
  /* ...and when: on a click of its own, or on the click something
     else arrives -- the exit menu's own rows, for the panel */
  function focusWhenRows(host){
    var s=pres.slides[cur],a=focusItem(); if(!a) return;
    var f=animFocus(a); if(!f) return;
    function put(){
      markDirty();repaintAnimation();
      if(typeof animRibbonSync==='function') animRibbonSync();
      if(typeof animPaneSync==='function') animPaneSync();
    }
    var row=cfgRow(host);
    /* the clicks, bullets included, not only the builds */
    var ac=arrivalClicks(s,selAnnot,'focus');
    var own=!ac.list.some(function(x){return x.c===ac.now;});
    cfgChip(row,bic('locate'),'On a click of its own',own,
      'Adds one click to highlight this object',function(){
        if(!own){claimSet(s,ac.tl,selAnnot,'focus',null);put();}});
    ac.list.forEach(function(x){
      var who=x.who;
      if(who.length>26) who=who.slice(0,25)+'…';
      cfgChip(row,bic('together'),'When '+who+' arrives',ac.now===x.c,
        'Highlights on that object’s click',function(){
          claimSet(s,ac.tl,selAnnot,'focus',x.c);put();});
    });
  }
  function focusSync(){
    var a=focusItem();
    var strip=$('#anim-focus-strip'); if(!strip) return;
    var on=!!a,f=on?animFocus(a):null,now=f?f.fx:'';
    [['','none']].concat(FOCUS_FX).forEach(function(pr){
      var b=$('#anim-focus-'+(pr[0]||'none')); if(!b) return;
      /* Run the code is for a code box that runs */
      if(pr[0]==='run') b.hidden=!(a&&cbExe(a));
      b.disabled=!on;
      b.setAttribute('aria-pressed',(on&&now===pr[0]).toString());
    });
    var say=$('#anim-focus-say');
    if(say){
      var s=pres.slides[cur];
      var inf=(f&&typeof spStepInfo==='function')?spStepInfo(s,a):null;
      var bs=f?slideBuildSteps(s):null,st=(bs&&bs.map[f.at]);
      var sp=(st!=null)?flipPlan(s).stop[st]:null;
      say.textContent=f?('on click '+(((sp==null?st:sp)|0)+1)):'';
      say.hidden=!f;
    }
  }
  /* ---- Disappear, where animation is ----
     The exit also has a route in the pane's build column (a popover in
     the Layers pane). The verb and its choices are the pane's: one
     implementation, two routes. The button does the case you want most of
     the time. */
  function animOutItem(){
    var s=pres.slides[cur];
    if(typeof selAnnot!=='number') return null;
    return annotByIdx(s,selAnnot)||null;
  }
  function animOutBoot(){
    var b=$('#anim-out');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var s=pres.slides[cur],a=animOutItem(); if(!a) return;
      if(animOut(a)!=null) delete a.out;
      else a.out=nextAnimOrder(s);
      markDirty();repaintAnimation();
      /* refresh() does not re-run the ribbon's own sync -- that
         happens on a selection change, and this is not one, so the
         button reported the state it had before its own click */
      animRibbonSync();
      if(typeof animPaneSync==='function') animPaneSync();
    });
    var c=$('#anim-out-caret'),m=$('#anim-out-menu');
    if(c&&m) c.addEventListener('click',function(e){
      e.stopPropagation();
      if(!m.hidden){overlayHide(m);return;}
      animOutMenu(m);
      overlayShow(c,m);floatMenu(c,m);
    });
  }
  function animOutMenu(m){
    m.innerHTML='';
    var s=pres.slides[cur],a=animOutItem(); if(!a) return;
    var now=animOut(a);
    function row(txt,tip,ic,on,fn){
      var b=document.createElement('button');
      b.className='dbtn sh-opt';b.type='button';
      b.innerHTML=bic(ic)+' '+esc(txt);
      b.title=tip;
      b.setAttribute('aria-pressed',on?'true':'false');
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);fn();
        markDirty();repaintAnimation();animRibbonSync();
        if(typeof animPaneSync==='function') animPaneSync();
      });
      m.appendChild(b);
    }
    menuHead(m,'when this object leaves');
    row('Stays on the slide',
      'It does not leave until the slide changes','none',now==null,
      function(){delete a.out;});
    /* every click something arrives on, bullets included */
    var idx=selAnnot,ac=arrivalClicks(s,idx,'out'),hit=false;
    ac.list.forEach(function(x){
      if(ac.now===x.c) hit=true;
      row('Goes when '+x.who.slice(0,34)+' arrives',
        'On one click, that appears and this leaves','exit',ac.now===x.c,
        function(){claimSet(s,ac.tl,idx,'out',x.c);});
    });
    row('Goes on one more click at the end',
      'Leaves on a click of its own','exit',now!=null&&!hit,
      function(){claimSet(s,ac.tl,idx,'out',null);});
  }
  function animOutSync(){
    var wrap=$('#anim-outwrap'),say=$('#anim-out-say');
    var s=pres.slides[cur],a=animOutItem();
    /* Shown for anything selected: a thing that is on the slide from the
       start can still disappear partway through */
    var live=!!a;
    if(wrap) wrap.hidden=!live;
    if(say) say.hidden=!live;
    var b=$('#anim-out'),cr=$('#anim-out-caret');
    if(b) b.disabled=!a;
    if(cr) cr.disabled=!a;
    if(!a){
      if(b){b.setAttribute('aria-pressed','false');b.classList.add('has-val');}
      if(say) say.textContent='no selection';
      return;
    }
    var now=animOut(a);
    if(b) b.setAttribute('aria-pressed',(now!=null).toString());
    /* the readout is the tile's own second line, as a chooser wears its
       choice: "never", or the click it goes */
    if(say){
      var inf=(now!=null&&typeof spStepInfo==='function')
        ?spStepInfo(s,a):null;
      say.textContent=now==null?'never'
        :((inf&&inf.out!=null)?('on click '+inf.out):'on a click');
      say.hidden=false;
      if(b) b.classList.add('has-val');
    }
  }
  /* ---- A flip book's pages are animation ----
     Every figure after the first eats a click: extraStops counts them,
     flipPlan sequences them, and the Animations pane lists them under the
     book. a.fanim lets a page arrive rather than simply replace the one
     before. The renderer turns it into one CSS keyframe on the frame that
     changed, so it plays in the show and in an exported page alike. The
     words are SEQ_FX's, minus Appear: for a page turn "appear" and "none"
     are the same. */
  var FLIP_FX=[['','None'],['fade','Fade'],['rise','Float up'],
    ['zoom','Grow'],
    /* a page that turns, and one that pushes the last one out */
    ['turn','Page turn'],['push','Push']];
  function flipFxWord(v){
    var out='';
    FLIP_FX.forEach(function(p){if(p[0]===v) out=p[1];});
    return out;
  }
  function flipFxItem(){
    var s=pres.slides[cur],out=null;
    selIdxs().forEach(function(i){
      var x=(s&&s.annots||[])[i];
      if(!out&&x&&x.k==='flip') out=x;});
    return out;
  }
  function flipFxId(v){return '#anim-flip-'+(v||'none');}
  function flipFxBoot(){
    FLIP_FX.forEach(function(pr){
      var b=$(flipFxId(pr[0]));
      if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var a=flipFxItem(); if(!a) return;
        if(pr[0]) a.fanim=pr[0]; else delete a.fanim;
        markDirty();repaintAnimation();
        if(typeof animRibbonSync==='function') animRibbonSync();
        if(typeof animPaneSync==='function') animPaneSync();
      });
    });
  }
  function flipFxSync(){
    var run=$('#anim-flip-run'),say=$('#anim-flip-say');
    var a=flipFxItem();
    if(run) run.hidden=!a;
    if(say) say.hidden=!a;
    if(!a) return;
    var now=a.fanim||'';
    FLIP_FX.forEach(function(pr){
      var b=$(flipFxId(pr[0]));
      if(b) b.setAttribute('aria-pressed',(now===pr[0]).toString());
    });
    if(say){
      var n=flipFrames(a).length,clicks=Math.max(0,n-1);
      say.innerHTML='<span>In the show</span><span><b></b></span>';
      say.querySelector('b').textContent=n
        ?(n+' figure'+(n===1?'':'s')+', '+clicks+' click'
          +(clicks===1?'':'s'))
        :'no figures yet';
    }
  }
  var seqType='fade';
  /* ...and how much of a text box a click gives. The same four answers
     the Timing group has, with a letter each as the effects have, applied
     to every text box the mode clicks from then on. Whole box is an
     instruction: a box that arrived by bullet goes back to arriving
     whole. */
  var SEQ_BY=[['','Whole box','W','text'],['para','By bullet','B','indent'],
    ['sent','By sentence','S','spacing'],['hl','Highlight','H','star']];
  var seqBy='';
  /* ...but not inside a text field. Armed, the mode would take P, A, N
     and every digit typed into Notes, Find or the deck's name; the
     editor's own key handler has the same guard. */
  function seqInField(e){
    var t=e&&e.target; if(!t) return false;
    var tag=(t.tagName||'').toLowerCase();
    return tag==='input'||tag==='select'||tag==='textarea'||!!t.isContentEditable;
  }
  function seqKeyDown(e){
    if(!seqArm||seqInField(e)) return;
    /* A key the mode takes is taken. It prevents the default and stops
       the event, so the editor's own handler does not see it too (G would
       toggle the grid, and B would arm the guide-box tool, which then
       swallows the first click after the mode ends). The mode's letters
       are the mode's. */
    if(e.key>='0'&&e.key<='9'){
      seqDigit=+e.key;e.preventDefault();e.stopImmediatePropagation();
      seqSync();return;
    }
    var k=String(e.key||'').toUpperCase();
    for(var q=0;q<SEQ_FX.length;q++) if(SEQ_FX[q][2]===k){
      seqType=SEQ_FX[q][0];e.preventDefault();e.stopImmediatePropagation();
      seqSync();return;
    }
    for(var q2=0;q2<SEQ_BY.length;q2++) if(SEQ_BY[q2][2]===k){
      seqBy=SEQ_BY[q2][0];e.preventDefault();e.stopImmediatePropagation();
      seqSync();return;
    }
  }
  /* the mode's text-build choice, on one box */
  function seqApplyBy(a){
    if(!a||a.k!=='text'||!a.anim) return;
    if(seqBy==='hl'){a.anim.by='para';a.anim.hl=1;}
    else if(seqBy){a.anim.by=seqBy;delete a.anim.hl;}
    else {delete a.anim.by;delete a.anim.hl;}
  }
  function seqKeyUp(e){
    if(!seqArm||seqInField(e)) return;
    if(e.key>='0'&&e.key<='9'&&+e.key===seqDigit){seqDigit=0;seqSync();}
  }
  function seqArmStart(){
    var s=pres.slides[cur]; if(!s) return;
    /* the numbering starts after whatever the slide already has, so
       arming does not silently re-order builds you made earlier */
    seqArm={slide:cur,n:0,base:nextAnimOrder(s),hits:[],
      before:JSON.stringify(s.annots||[])};
    deckEl.classList.add('seqing');
    /* the controls are a group of the Animation tab, so the mode takes you
       there; a layout without that tab keeps you where you are and Escape
       still cancels */
    if(typeof setTab==='function') setTab('animation');
    seqDigit=0;
    document.addEventListener('keydown',seqKeyDown,true);
    document.addEventListener('keyup',seqKeyUp,true);
    seqSync();
  }
  function seqEnd(commitIt){
    if(!seqArm) return;
    var n=seqArm.n,hits=seqArm.hits.length,s=pres.slides[seqArm.slide];
    var hitList=seqArm.hits.slice();
    if(!commitIt&&s){
      /* Cancel puts the slide back exactly as it was: a mode that left
         half a sequence behind would be worse than no mode. */
      try{s.annots=JSON.parse(seqArm.before);}catch(e){}
    }
    seqArm=null;seqDigit=0;
    document.removeEventListener('keydown',seqKeyDown,true);
    document.removeEventListener('keyup',seqKeyUp,true);
    deckEl.classList.remove('seqing');
    seqSync();
    renderSlide();renderFilm();
    if(typeof animPaneSync==='function') animPaneSync();
    if(commitIt&&hits){
      /* The order you pointed is the order of the slide. The sequence you
         clicked is also `rord`, so figure numbers, One by one and the
         outline follow it. With the effect set to None it writes only the
         order, which is how you number things without animating them.
         Objects you did not click read last, in sweep order, as
         orderedIdx says. */
      if(s){
        ensureOids(s);
        var seen={},ro=[];
        hitList.forEach(function(h){
          var x=(s.annots||[])[h.i];
          if(x&&x.oid!=null&&!seen[x.oid]){seen[x.oid]=1;ro.push(x.oid);}
        });
        if(ro.length) s.rord=ro;
      }
      markDirty();
      /* Both numbers, because they part company on shift-click: `hits` is
         what you pointed at, `n` is how many clicks it takes. Saying only
         one reads as a miscount (three objects in two clicks reported as
         "2 things"). */
      toast(hits+(hits===1?' thing':' things')
        +(hits===n?'':(' in '+n+' click'+(n===1?'':'s')))
        +' in order \u2014 Ctrl+Z undoes the whole run');
    } else if(!commitIt&&hits){
      toast('Left as it was');
    }
  }
  /* one click: the next stop, or -- with shift -- the one just used */
  function seqHit(i,together){
    if(!seqArm) return;
    var s=pres.slides[seqArm.slide],a=(s&&s.annots||[])[i];
    if(!a) return;
    var ord;
    if(together&&seqArm.hits.length){
      ord=seqArm.hits[seqArm.hits.length-1].o;
    } else {
      ord=seqArm.base+seqArm.n;
      seqArm.n++;
    }
    /* the chosen effect, not a hardcoded fade. An object that already has
       one keeps its own only when the mode has not been told otherwise:
       picking an effect is an instruction. */
    /* pointing at a box says "this arrives now", as a block; any clicks
       its pieces had of their own were about another order */
    if(a.anim) {a.anim.order=ord;a.anim.type=seqType;delete a.anim.parts;}
    else a.anim={type:seqType,order:ord};
    if(seqType==='none') animGoes(a);
    seqApplyBy(a);
    /* The digit sets the delay: hold down 5 and click, and it appears five
       seconds after the last. 0 clears one, which takes a delay back
       without leaving the mode. It goes on the whole stop, not the object:
       a delay is a fact about when this click happens, and two objects
       arriving together cannot arrive at two different times. */
    if(!together){
      var delay=seqDigit;
      (s.annots||[]).forEach(function(x){
        if(x&&x.anim&&x.anim.order===ord){
          if(delay) x.anim.after=delay; else delete x.anim.after;
        }});
    }
    seqArm.hits.push({i:i,o:ord});
    repaintAnimation();
    seqSync();
  }
  function seqUndoOne(){
    if(!seqArm||!seqArm.hits.length) return;
    var h=seqArm.hits.pop();
    var s=pres.slides[seqArm.slide],a=(s&&s.annots||[])[h.i];
    if(a&&a.anim) animGoes(a);
    /* only step the counter back when that click had taken a NEW stop --
       a shift-click shared one and never advanced it */
    var still=seqArm.hits.some(function(x){return x.o===h.o;});
    if(!still&&seqArm.n) seqArm.n--;
    repaintAnimation();seqSync();
  }
  function seqSync(){
    /* The mode's own controls are the Animation panel's. Arming the mode
       opens the panel on its Order tab; cfgSeq (48b-motion.js) draws the
       count, the effect chooser and the three verbs there. The mode writes
       the order, so that is what you want to watch while you point. */
    var on=!!seqArm;
    var sqb=$('#anim-seq');   /* the button lights while the mode is armed */
    if(sqb) sqb.setAttribute('aria-pressed',on.toString());
    if(on&&typeof animPaneOpen==='function') animPaneOpen();
    if(on&&typeof animTabSet==='function') animTabSet('ord');
    if(typeof animCfgSync==='function') animCfgSync();
    /* the Timing group stands down while the mode is armed, and comes back
       with the selection when it ends */
    if(typeof animRibbonSync==='function') animRibbonSync();
    /* ...and so do the whole-slide shortcuts: they would fight the mode,
       and their group is the width the mode's own controls need */
    ['anim-stagger','anim-together','anim-clear'].forEach(function(id){
      var el=$('#'+id); if(el) el.hidden=on;});
    var arb=$('#anim-rule'); if(arb) arb.hidden=on;
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
  }
  /* ---- The effect gallery ----
     One route, never hidden, opening a row of cards. SEQ_FX is the same
     list the sequencing bar uses, so the two cannot drift into two
     vocabularies.
     Picking with nothing selected applies the effect to the whole slide,
     one build each in reading order, so the button always does something.
     The footer says which it will be before you click, because a large
     silent edit from one card would be worse than no shortcut. */
  /* the gallery is a strip of tiles in the row, so nothing is ever
     "open"; the Animation tab keeps the selection by name in showFmt
     instead */
  function animGalleryOpen(){return false;}
  /* Icons, named literally. bic() with a computed key works at runtime
     but is invisible to the icon contract, which scans for literal
     one-argument icon calls. Written out, the table is also the one place
     to read what a card looks like. */
  var FX_IC={none:'none',appear:'appear',fade:'fade',rise:'rise',
    zoom:'zoom',slide:'flyin',turn:'pageturn',type:'typewriter'};
  function fxIcon(t){
    if(t==='none') return bic('none');
    if(t==='appear') return bic('appear');
    if(t==='rise') return bic('rise');
    if(t==='zoom') return bic('zoom');
    if(t==='slide') return bic('flyin');
    if(t==='turn') return bic('pageturn');
    if(t==='type') return bic('typewriter');
    return bic('fade');
  }
  var galPvEls=[],galPvT=null;
  function galPreviewStop(){
    if(galPvT){clearTimeout(galPvT);galPvT=null;}
    galPvEls.forEach(function(el){
      el.classList.remove('an-pv','an-anim-fade','an-anim-rise','an-anim-zoom',
        'an-anim-slide','an-anim-turn','an-anim-type');
      el.style.animationDuration='';});
    galPvEls=[];
    typeStop();
  }
  /* the preview runs the real keyframe on the real object, so what you
     see is what you get. Nothing is stored, so there is nothing to undo.
     It plays in full whatever the computer asks of motion (an-pv, which
     the reduced-motion rule leaves alone). */
  function galPreview(type){
    galPreviewStop();
    if(type==='none'||type==='appear') return;
    var s=pres.slides[cur],layer=stage&&stage.querySelector('.annot-layer');
    if(!s||!layer) return;
    var idxs=selIdxs();
    if(!idxs.length) idxs=(s.annots||[]).map(function(_,i){return i;});
    var previews=[];
    idxs.slice(0,8).forEach(function(i){
      var a=(s.annots||[])[i]; if(!a||a.hide) return;
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var fx=type||(a.anim&&a.anim.type)||'none';
      if(fx==='none'||fx==='appear') return;
      el.classList.remove('an-anim-'+fx);
      previews.push({el:el,a:a,fx:fx});
    });
    /* Restart every selected entrance with one layout flush. */
    if(previews.length) void layer.offsetWidth;
    previews.forEach(function(p){
      /* at its own length, when it has one */
      var d=p.a.anim&&+p.a.anim.dur;
      if(d>0) p.el.style.animationDuration=Math.min(10,d)+'s';
      p.el.classList.add('an-pv','an-anim-'+p.fx);galPvEls.push(p.el);
      if(p.fx==='type'&&p.a.k==='text')
        motionAsk(function(){typeInto(p.el);});
    });
    /* animationend is not reliable enough to be the only cleanup */
    galPvT=setTimeout(galPreviewStop,
      previews.some(function(p){return p.fx==='type';})?2800:900);
    /* an entrance with a length of its own runs to its end */
    var longest=0;
    previews.forEach(function(p){
      var d=p.a.anim&&+p.a.anim.dur; if(d>longest) longest=Math.min(10,d);});
    if(longest*1000+300>900){
      clearTimeout(galPvT);
      galPvT=setTimeout(galPreviewStop,Math.max(longest*1000+300,
        previews.some(function(p){return p.fx==='type';})?2800:900));
    }
  }
  /* The strip: tiles in the ribbon's own row, icon over word, the one
     that is on lit. The buttons are reused so selection updates do not
     rebuild their markup or handlers. Disabled with nothing selected: an
     effect is a fact about a thing, and the whole-slide builds are the
     two worded buttons beside the strip. */
  function galSync(){
    var strip=$('#anim-strip'); if(!strip) return;
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    var on=!!a&&typeof selAnnot==='number';
    var now=(a&&a.anim)?(a.anim.type||'fade'):(a?'none':null);
    if(selIdxs().some(function(i){var x=s.annots[i];
      return x&&((x.anim?(x.anim.type||'fade'):'none')!==now);
    })) now='mixed';
    var grp=strip.closest('.strip-frame');
    var label=now==='mixed'?'Mixed':((SEQ_FX.find(function(f){
      return f[0]===now;})||[])[1]||'');
    if(grp.getAttribute('data-say')!==label) grp.setAttribute('data-say',label);
    var preview=$('#anim-preview');if(preview) preview.disabled=!on;
    SEQ_FX.forEach(function(f){
      var b=strip.querySelector('[data-effect="'+f[0]+'"]');
      var fresh=!b;
      if(fresh){b=document.createElement('button');b.dataset.effect=f[0];}
      b.className='fx-tile'+(on&&now===f[0]?' on':'');
      b.type='button';
      b.disabled=!on;
      b.setAttribute('aria-pressed',on&&now===f[0]?'true':'false');
      if(fresh) b.innerHTML=fxIcon(f[0])+'<span>'+f[1]+'</span>';
      b.title=on
        ?(f[0]==='none'?'No entrance \u2014 on the slide from the start'
          :f[0]==='appear'?'Appear instantly at its assigned step':f[1])
        :'Select something on the slide first';
      if(fresh) b.addEventListener('click',function(e){
        e.stopPropagation();galPreviewStop();
        if(!b.disabled) animSetType(f[0]);});
      if(fresh) strip.appendChild(b);
    });
    var lab=$('#anim-strip-lab');
    /* the noun says what this chooser changes; Start says when, beside
       it */
    if(lab) lab.textContent='Add animation';
  }
  function galBoot(){
    var strip=$('#anim-strip');
    if(!strip) return;
    galSync();
    var preview=$('#anim-preview');
    if(preview) preview.addEventListener('click',function(e){
      e.stopPropagation();galPreview();motionPreview();
      if(typeof mopPreview==='function') mopPreview();
      var a=focusItem();if(a&&animFocus(a)) focusPreview(a.focus.fx);
    });
    return;
    /* what follows is the popover's own wiring, kept only as the
       record of why the strip is not built through wireMenuToggle */
    var btn=null,menu=null;
    if(!btn||!menu) return;
    /* Wired here rather than through wireMenuToggle, which takes id
       strings and builds a selector from them; handed elements it throws a
       SyntaxError, and a throw in the boot sequence takes the rest of this
       IIFE with it. The gallery also has to redraw as it opens, since the
       ticked effect is a fact about the current selection, which is the
       other reason it does not share that helper. */
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(menu.hidden){galSync();overlayShow(btn,menu);floatMenu(btn,menu);}
      else overlayHide(menu);
    });
    menu.addEventListener('mouseleave',galPreviewStop);
  }
  function seqBoot(){
    /* the three verbs are the panel's buttons (cfgSeq); the key that gets
       you out stays here because it is a key */
    /* Escape cancels rather than finishing: the key that gets you out of
       a mode should never be the key that commits it. Capture, so an
       overlay's own Escape handler cannot swallow it first. */
    document.addEventListener('keydown',function(e){
      if(!seqArm||e.key!=='Escape') return;
      e.preventDefault();e.stopPropagation();
      seqEnd(false);
    },true);
  }
  function repaintAnimation(){
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    if(layer&&s&&mode==='edit'){
      renderAnnots(layer,s,true);paintSel(layer);
    } else renderSlide(true);
    syncFilmBuild(cur);
    if(typeof storyInvalidate==='function') storyInvalidate();
  }
  function animBoot(){
    var vbtn=$('#vw-anim'),pane=$('#animpane');
    var menu=$('#animpane-body'),cl=$('#animpane-close');
    if(!vbtn||!pane||!menu) return;
    menu.classList.add('anim-pane');
    function rerender(){
      repaintAnimation();
    }
    /* renumbering writes the list of clicks back: orders, per-piece
       clicks, exits and focuses together. Compacting anim.order alone
       could leave an exit naming whichever build now carried its old
       number. */
    function renumber(s){timelineWrite(s,timelineOf(s));}
    /* A flip book's run of pages, made into clicks of the list where the
       run was: straight after the click the book arrives on, or at the end
       for a book with no entrance (flipPlan's anch and tail) */
    function splitTl(s,i){
      var a=s.annots[i],n=a?Math.max(0,flipWalk(s,a).length-1):0;
      var tl=timelineOf(s),e=entryOf(tl,i),at=e?e.c+1:tl.length,add=[];
      for(var j=0;j<n;j++) add.push([{i:i,k:'page',j:j}]);
      tl.splice.apply(tl,[at,0].concat(add));
      return {tl:tl,at:at,n:n};
    }
    /* where the object first arrives: {c, x} into timelineOf, or null */
    function entryOf(tl,idx){
      for(var c=0;c<tl.length;c++) for(var x=0;x<tl[c].length;x++){
        var cl=tl[c][x];
        if(cl.i===idx&&(cl.k==='in'||cl.k==='p')) return {c:c,x:x};
      }
      return null;
    }
    function stepOf(s,idx){var e=entryOf(timelineOf(s),idx);return e?e.c:-1;}
    /* And the strip. The filmstrip's build mark is the only thing that
       says a slide is animated once the Timeline pane is shut, so it must
       be redrawn at once. Every change to an animation on this slide goes
       through here, which is why it belongs here rather than at each of
       the seven callers. */
    /* ...and animRibbonSync, or the ribbon keeps the old answer. `render`
       here is the pane's render; nothing on this path would tell the
       ribbon, so clicking Fade would leave None lit until the object was
       re-selected. Every change to an animation goes through here, so the
       sync belongs here and not at each caller. */
    function commit(s){markDirty();rerender();render();
      if(typeof animRibbonSync==='function') animRibbonSync();}
    animSetType=function(t){setType(t);};
    /* ---- Start, sequence, and what each text step does ----
       PowerPoint's Start box, on the model this deck already has: On
       click is a stop of its own; With previous is the pane's "Appear
       with previous" (mergeUp); After previous is a delay: the stop runs
       itself that many seconds after the one before, with no click. Every
       control is disabled until there is a selected build to time, and the
       group stands down while Quick animate has the row. This choice of
       when is separate from the text unit and from Reveal/Highlight,
       which are independent even though they share the animation
       model. */
    function setDelay(sec){
      sec=animAfterSec(sec);   /* tenths */
      var s=pres.slides[cur]; if(!s) return;
      var a=annotByIdx(s,selAnnot); if(!a||!a.anim) return;
      /* the whole stop carries it: two things arriving together cannot
         arrive at two different times (a path with them too) */
      stopAfterSet(s,a.anim.order||0,sec);
      commit(s);
    }
    function timingState(){
      var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
      var num=typeof selAnnot==='number';
      var on=!!a&&num&&!!a.anim&&!seqOn();
      /* `text` is "a text box is selected", whether or not it has an
         animation, so a box on None still shows the text tiles and the
         route to a bullet-by-bullet build is visible. The tiles show for
         any text box; picking one gives the box an entrance (setBy). */
      var fig=!!a&&num&&(a.k==='cell'||a.k==='image');
      /* hlin belongs in this answer too: timingSync calls .toString() on
         (st.text&&st.hlin), and for a text box with no entrance yet
         undefined would throw there, aborting showFmt and leaving the
         ribbon unfitted. */
      if(!on) return {on:false,text:!!a&&num&&a.k==='text',by:'',hl:false,
        hlin:false,fig:fig,grid:''};
      var tl=timelineOf(s),si=stepOf(s,selAnnot);
      var after=animAfterSec(a.anim.after),shared=false;
      /* who is on that click, pieces of other boxes included */
      var mates=[];
      if(si>=0) tl[si].forEach(function(cl){
        if(mates.indexOf(cl.i)<0) mates.push(cl.i);});
      if(mates.length>1){
        /* it joined an earlier thing's click if it is not the first
           of its stop in reading order */
        var first=null;
        orderedIdx(s).forEach(function(i){
          if(first===null&&mates.indexOf(i)>=0) first=i;});
        shared=(first!==selAnnot);
      }
      var pg=(typeof panelsOf==='function')?panelsOf(a):null;
      /* how its words arrive */
      var casc=(a.anim.casc==='word'||a.anim.casc==='letter')
        ?a.anim.casc:'';
      return {on:true,si:si,after:after,shared:shared,
        casc:casc,gap:casc?(cascGap(a)||CASC_GAP[casc]):0,
        typing:a.anim.type==='type',hlall:a.anim.hl===1||a.anim.hl===true,
        words:cascCount(a),
        mode:after?'after':(shared?'with':'click'),
        text:a.k==='text',
        by:(a.anim.by==='para'||a.anim.by==='sent')?a.anim.by:'',
        hl:!!a.anim.hl,hlin:a.anim.hl===2,
        fig:fig,grid:pg?(pg.c+'x'+pg.r):''};
    }
    /* the grids the strip offers: key, words, what it is */
    var PANEL_GRIDS=[['1x1','Whole figure','On one click, all of it'],
      ['2x1','2 across','Two panels, left then right'],
      ['3x1','3 across','Three panels, left to right'],
      ['4x1','4 across','Four panels, left to right'],
      ['1x2','2 down','Two panels, top then bottom'],
      ['1x3','3 down','Three panels, top to bottom'],
      ['2x2','2 \u00d7 2','Four panels: the top row, then the bottom'],
      ['3x2','3 \u00d7 2','Six panels: the top row, then the bottom'],
      ['2x3','2 \u00d7 3','Six panels, two to a row, top to bottom']];
    function panelId(k){return '#anim-panels-'+k.replace('x','by');}
    /* set on every selected figure; '1x1' takes the panels off. A figure
       with no entrance gets one, as a text box does for By bullet. */
    function setPanels(grid){
      var s=pres.slides[cur]; if(!s) return;
      var n=0,no=nextAnimOrder(s);
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||(a.k!=='cell'&&a.k!=='image')) return;
        if(grid&&grid!=='1x1'){
          var an=ensureAnim(s,a,no);an.by='panels';an.grid=grid;
        } else if(a.anim&&a.anim.by==='panels'){
          delete a.anim.by;delete a.anim.grid;
        } else return;
        n++;
      });
      if(!n) return;
      revealCount=0;commit(s);
    }
    animSetPanels=function(grid){setPanels(grid);};
    function panelsBoot(){
      var strip=$('#anim-panels-strip'); if(!strip) return;
      PANEL_GRIDS.forEach(function(pr){
        var b=$(panelId(pr[0]));
        if(!b){
          b=document.createElement('button');
          b.type='button';b.className='fx-tile';
          b.id=panelId(pr[0]).slice(1);
          b.disabled=true;b.setAttribute('aria-pressed','false');
          b.title=pr[2];
          b.innerHTML=panelIcon(pr[0])+'<span>'+esc(pr[1])+'</span>';
          strip.appendChild(b);
        }
        b.addEventListener('click',function(e){
          e.stopPropagation();setPanels(pr[0]);});
      });
    }
    /* the grid drawn small: a box of c x r cells */
    function panelIcon(k){
      var m=/^(\d)x(\d)$/.exec(k),c=m?+m[1]:1,r=m?+m[2]:1,cells='';
      for(var i=0;i<c*r;i++) cells+='<i></i>';
      return '<span class="panel-ico" style="grid-template-columns:repeat('
        +c+',1fr);grid-template-rows:repeat('+r+',1fr)">'+cells+'</span>';
    }
    panelsBoot();
    function timingSync(){
      var st=timingState(),armed=seqOn();
      var start=$('#anim-start'),by=$('#anim-by');
      if(start) start.hidden=armed;
      if(by) by.hidden=armed||!st.text;
      /* The timing group is for a thing that arrives. Its three sections
         are hidden until the selection has an entrance, so for something
         with no animation the tab shows the gallery and the verbs and
         nothing else. Pick an effect and Timing appears. */
      var stg=$('#anim-start-group');
      if(stg) stg.hidden=armed||!st.on;
      var sg=$('#anim-sequence-group'),mg=$('#anim-textmode-group');
      if(sg) sg.hidden=armed||!st.on||(!st.text&&!st.fig);
      if(mg) mg.hidden=armed||!st.on||!st.text;
      /* words and letters flow in: a text box that arrives */
      var cg=$('#anim-casc-group');
      if(cg) cg.hidden=armed||!st.on||!st.text;
      [['anim-casc-none',''],['anim-casc-word','word'],
       ['anim-casc-letter','letter']].forEach(function(p){
        var b=$('#'+p[0]); if(!b) return;
        b.disabled=!st.text||!st.on;
        b.setAttribute('aria-pressed',
          (!!st.on&&st.text&&(st.casc||'')===p[1]).toString());
      });
      var gc=$('#anim-gapcell'),gi=$('#anim-gap'),gs=$('#anim-gapsay');
      var flowing=!!st.on&&st.text&&!!st.casc;
      if(gc) gc.hidden=!flowing;
      if(gi&&flowing&&document.activeElement!==gi) gi.value=String(st.gap);
      /* what it comes to: "42 words · 4.9 s" */
      if(gs&&flowing){
        var nw=st.words||0;
        gs.textContent=nw+(st.casc==='word'?' word':' letter')
          +(nw===1?'':'s')+', '
          +(Math.max(0,nw-1)*st.gap).toFixed(1)+' s';
      }
      var cn=$('#anim-casc-note');
      if(cn){
        cn.hidden=!(st.on&&st.text&&(st.typing||st.hlall));
        cn.textContent=st.typing
          ?'The typewriter types letter by letter already'
          :(st.hlall?'Highlight only is all there from the start':'');
      }
      /* a figure or a picture arrives in panels, the way a text box
         arrives by bullet; the strip shows for either */
      var pf=$('#anim-panels');
      if(pf) pf.hidden=armed||!st.fig;
      PANEL_GRIDS.forEach(function(pr){
        var b=$(panelId(pr[0])); if(!b) return;
        b.disabled=!st.fig;
        b.setAttribute('aria-pressed',
          (st.fig&&(st.grid||'1x1')===pr[0]).toString());
      });
      [['anim-onclick','click'],['anim-withprev','with'],
       ['anim-afterprev','after']].forEach(function(p){
        var b=$('#'+p[0]); if(!b) return;
        /* nothing to be "with" on the first build */
        b.disabled=!st.on||(p[1]==='with'&&st.si<=0&&st.mode!=='with');
        b.setAttribute('aria-pressed',(st.on&&st.mode===p[1]).toString());
      });
      /* the cell, not just the wrap inside it. Beside two full-height
         tile strips the delay is a column of its own, so an inapplicable
         delay would spend 96px of the row on nothing, enough to fold this
         group away at 1600px. sizeRibbonGroups skips a hidden cell, so the
         column goes with it. */
      var dw=$('#anim-delaywrap'),di=$('#anim-delay'),dc=$('#anim-delaycell');
      if(dw) dw.hidden=!(st.on&&st.mode==='after');
      if(dc) dc.hidden=!(st.on&&st.mode==='after');
      if(di&&st.on&&st.mode==='after'&&document.activeElement!==di)
        di.value=st.after||1;
      /* live for any selected text box, animated or not: a box with no
         entrance is "whole box", and By bullet is the click that gives it
         one */
      [['anim-by-all',''],['anim-by-para','para'],
       ['anim-by-sent','sent']].forEach(function(p){
        var b=$('#'+p[0]); if(!b) return;
        b.disabled=!st.text;
        b.setAttribute('aria-pressed',
          (st.text&&st.by===p[1]).toString());
      });
      /* highlight is a way of arriving piece by piece, and can be the
         first click too; like setBy it brings the entrance and the bullet
         split with it */
      /* two highlights: all there from the start (hl 1), or each piece
         appearing already lit (hl 2) */
      var hb=$('#anim-by-hl');
      if(hb){
        hb.disabled=!st.text;
        hb.setAttribute('aria-pressed',
          (st.text&&st.hl&&!st.hlin).toString());
      }
      var hib=$('#anim-by-hlin');
      if(hib){
        hib.disabled=!st.text;
        hib.setAttribute('aria-pressed',(st.text&&st.hlin).toString());
      }
      var rb=$('#anim-by-reveal');
      if(rb){
        rb.disabled=!st.text;
        rb.setAttribute('aria-pressed',
          (st.text&&!!st.by&&!st.hl).toString());
      }
      /* the flip book that turns with each piece: offered only for a box
         built in pieces, on a slide that has a book with pages to turn */
      var sc=$('#anim-synccell'),ss=$('#anim-sync');
      if(sc&&ss){
        var s2=pres.slides[cur],a2=annotByIdx(s2,selAnnot);
        var books=(st.text&&st.by&&!armed)
          ?flipsOn(s2).filter(function(p){return flipFrames(p.a).length>1;})
          :[];
        sc.hidden=!books.length;
        if(books.length){
          var cur3=(a2&&a2.anim&&a2.anim.sync)||'';
          ss.innerHTML='';
          var o0=document.createElement('option');
          o0.value='';o0.textContent='nothing';ss.appendChild(o0);
          books.forEach(function(p){
            if(!p.a.fid) p.a.fid=flipId();
            var o=document.createElement('option');
            o.value=p.a.fid;
            o.textContent=itemLabel(s2,p.i)+' ('+flipFrames(p.a).length
              +' pages)';
            if(p.a.fid===cur3) o.selected=true;
            ss.appendChild(o);
          });
          if(!cur3) ss.value='';
        }
      }
      var lab=$('#anim-sequence-lab');
      if(lab) lab.textContent=st.fig?'Panel sequence':'Text sequence';
    }
    /* figure k with piece k. Set on every selected box built in pieces;
       '' takes it off. The book keeps whatever entrance it has. */
    function setSync(fid){
      var s=pres.slides[cur]; if(!s) return;
      var n=0;
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||a.k!=='text'||!a.anim||!textBy(a)) return;
        if(fid) a.anim.sync=fid; else delete a.anim.sync;
        n++;
      });
      if(!n) return;
      revealCount=0;commit(s);
    }
    var ssel=$('#anim-sync');
    if(ssel) ssel.addEventListener('change',function(){setSync(ssel.value);});
    var ocb=$('#anim-onclick');
    if(ocb) ocb.addEventListener('click',function(e){
      e.stopPropagation();
      var st=timingState(); if(!st.on) return;
      if(st.shared) splitOwn();
      if(st.after) setDelay(0);
    });
    var wpb=$('#anim-withprev');
    if(wpb) wpb.addEventListener('click',function(e){
      e.stopPropagation();
      var st=timingState(); if(!st.on||st.si<=0) return;
      if(st.after) setDelay(0);
      if(!st.shared) mergeUp();
    });
    var apb=$('#anim-afterprev');
    if(apb) apb.addEventListener('click',function(e){
      e.stopPropagation();
      var st=timingState(); if(!st.on) return;
      if(st.shared) splitOwn();
      var di=$('#anim-delay');
      setDelay(animAfterSec(parseFloat(di&&di.value))||1);
    });
    var din=$('#anim-delay');
    if(din){
      din.addEventListener('change',function(){
        var v=animAfterSec(parseFloat(din.value))||1;
        din.value=v;setDelay(v);});
      din.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();din.blur();}});
    }
    [['anim-by-all',''],['anim-by-para','para'],
     ['anim-by-sent','sent']].forEach(function(p){
      var b=$('#'+p[0]); if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();setBy(p[1]);});
    });
    /* ---- Highlight, don't hide ----
       Instead of text arriving one piece at a time, one piece is
       highlighted (larger, or a different colour) while all the text stays
       visible. The pieces and the stops are exactly Bullet-by-bullet's;
       only what a stop does changes: nothing is held back, the piece whose
       stop this is lights up and the rest sit quiet. */
    /* A box with no entrance gets one when a piece-wise build is asked of
       it: Appear, on a fresh stop, exactly what setType gives a first
       click on the Effect strip. Asking a plain box to arrive bullet by
       bullet is asking it to arrive. */
    function ensureAnim(s,a,no){
      if(!a.anim) a.anim={type:'appear',order:no};
      return a.anim;
    }
    /* How the lit bullet is lit, and what the rest do. Two facts on the
       box: `hlfx` is the lit piece (bigger and coloured, bigger, or
       coloured) and `hlrest` is every other piece (dimmed, blurred, or
       left as it is). The Configure panel sets them (animCfg). */
    animSetHl=function(key,val){
      var s=pres.slides[cur]; if(!s) return;
      var n=0;
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||a.k!=='text'||!a.anim||!a.anim.hl) return;
        if(val) a.anim[key]=val; else delete a.anim[key];
        n++;
      });
      if(!n) return;
      commit(s);
    };
    /* '' reveals, 'in' appears already lit, 'all' lights a piece of text
       that was all there from the start */
    function setTextMode(how){
      var s=pres.slides[cur]; if(!s) return;
      var n=0,no=nextAnimOrder(s),highlight=!!how;
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||a.k!=='text') return;
        var an=ensureAnim(s,a,no);if(!an.by) an.by='para';
        if(how==='in') an.hl=2;
        else if(highlight) an.hl=1; else delete an.hl;
        n++;
      });
      if(!n) return;
      revealCount=0;commit(s);
      /* Opens the pane on its Configure tab, where the colour, the size
         and what the other bullets do are set. */
      if(highlight){
        if(typeof paneShow==='function') paneShow('animpane');
        if(typeof animTabSet==='function') animTabSet('cfg');
        if(typeof animCfgSync==='function') animCfgSync();
        toast('Highlight on. Change it in the Animation pane, under Configure');
      }
    }
    var revealb=$('#anim-by-reveal');
    if(revealb) revealb.addEventListener('click',function(e){
      e.stopPropagation();setTextMode('');
    });
    var hlinb=$('#anim-by-hlin');
    if(hlinb) hlinb.addEventListener('click',function(e){
      e.stopPropagation();setTextMode('in');
    });
    var hlb=$('#anim-by-hl');
    if(hlb) hlb.addEventListener('click',function(e){
      e.stopPropagation();setTextMode('all');
    });
    /* How finely a text box arrives (17-text-builds.js). Beside setType
       because it is the same gesture on the same selection, and it resets
       revealCount for the same reason "One by one" does: the number of
       stops on this slide just changed under the cursor. */
    function setBy(by){
      var s=pres.slides[cur]; if(!s) return;
      var n=0,no=nextAnimOrder(s);
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||a.k!=='text') return;
        if(by==='para'||by==='sent'){
          var an=ensureAnim(s,a,no);
          /* bullets and sentences are different pieces, so clicks given to
             one kind mean nothing for the other */
          if(an.by!==by) delete an.parts;
          an.by=by;
        }
        else if(a.anim){delete a.anim.by;delete a.anim.hl;delete a.anim.parts;}  /* absent is "all at once" */
        else return;   /* no entrance and "whole box": nothing to change */
        n++;
      });
      if(!n) return;
      revealCount=0;commit(s);
    }
    /* Words flow in: 'word' or 'letter' on every selected text box; ''
       takes it off. A box with no entrance gets a Fade on a fresh click
       (the flow is how it arrives, so it has to arrive); a typewriter
       becomes a Fade (it types letters already), and Highlight only (all
       there from the start) becomes Reveal. */
    function setCasc(c){
      var s=pres.slides[cur]; if(!s) return;
      var n=0,no=nextAnimOrder(s);
      selIdxs().forEach(function(i){
        var a=s.annots[i];
        if(!a||a.k!=='text') return;
        if(c==='word'||c==='letter'){
          if(!a.anim) a.anim={type:'fade',order:no};
          if(a.anim.type==='type') a.anim.type='fade';
          if(a.anim.hl===1||a.anim.hl===true) delete a.anim.hl;
          /* a letter's gap is not a word's */
          if(a.anim.casc!==c) delete a.anim.gap;
          a.anim.casc=c;
        } else if(a.anim&&a.anim.casc){delete a.anim.casc;delete a.anim.gap;}
        else return;
        n++;
      });
      if(!n) return;
      commit(s);
    }
    function setCascGap(g){
      var s=pres.slides[cur]; if(!s) return;
      g=+g;
      if(!isFinite(g)||g<=0) return;
      g=Math.max(0.02,Math.min(1,Math.round(g*100)/100));
      var n=0;
      selIdxs().forEach(function(i){
        var a=s.annots[i],c=cascOf(a);
        if(!c) return;
        if(g===CASC_GAP[c]) delete a.anim.gap; else a.anim.gap=g;
        n++;
      });
      if(n) commit(s);
    }
    [['anim-casc-none',''],['anim-casc-word','word'],
     ['anim-casc-letter','letter']].forEach(function(p){
      var b=$('#'+p[0]); if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();setCasc(p[1]);});
    });
    var gin=$('#anim-gap');
    if(gin){
      gin.addEventListener('change',function(){setCascGap(gin.value);});
      gin.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();gin.blur();}});
    }
    function setType(type){
      var s=pres.slides[cur]; if(!s) return;
      var idxs=selIdxs();
      var no=nextAnimOrder(s);            /* new anims share one build step */
      idxs.forEach(function(i){var a=s.annots[i]; if(!a) return;
        if(type==='none') animGoes(a);
        else if(a.anim) a.anim.type=type;
        else {
          a.anim={type:type,order:no};
          /* a focus that would now sit before the entrance moves to a
             click of its own, after it */
          if(a.focus&&typeof a.focus.at==='number'&&a.focus.at<no)
            a.focus.at=nextAnimOrder(s);
        }});
      mopLate(s);
      commit(s);
    }
    /* Start's two answers, on the list of clicks: With previous puts the
       object's arrival on the click before; On click gives it a click of
       its own straight after the one it shared. A box in pieces moves its
       first piece and the rest follow where they were. */
    function mergeUp(){
      var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
      if(!a||!a.anim) return;
      var tl=timelineOf(s),e=entryOf(tl,selAnnot);
      if(!e||e.c<=0) return;
      timelineWrite(s,tlMove(tl,e.c,e.x,e.c-1,'with'));commit(s);
    }
    function splitOwn(){
      var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
      if(!a||!a.anim) return;
      var tl=timelineOf(s),e=entryOf(tl,selAnnot);
      if(!e) return;
      timelineWrite(s,tlMove(tl,e.c,e.x,e.c,'after'));commit(s);
    }
    /* ---- Every row moves, and every row can go ----
       Every row of the pane has Earlier and Later; the row where a thing
       arrives has Remove. Rows move in time, not through the text: a
       bullet's row walks among the other clicks and can land on a photo's,
       instead of trading words with the bullet beside it. The words stay
       where you typed them. */
    /* Remove takes the animation off and nothing else, and says what
       stayed. */
    function removeAnim(i){
      var s=pres.slides[cur],a=(s.annots||[])[i];
      if(!a||!a.anim) return;
      var name=itemLabel(s,i);
      animGoes(a);
      renumber(s);commit(s);
      toast('Animation removed \u2014 '+name+' is still on the slide');
    }
    /* ---- The pane is the list of clicks, and nothing else ----
       One numbered row per click, in the order the space bar takes them. A
       build row names what arrives, how, and on how many clicks; Earlier
       and Later move it. A flip book's pages are rows of their own,
       numbered with their click, and say that they follow the book. The
       controls live on the ribbon, once, not in the pane. */
    function fxWord(t){
      var w='';SEQ_FX.forEach(function(f){if(f[0]===t) w=f[1];});
      return w||'Fade';
    }
    function short(t,n){
      t=String(t||'').replace(/\s+/g,' ').trim();
      return t.length>n?(t.slice(0,n-1)+'\u2026'):t;
    }
    /* A row is one thing happening, not one build. A bullet on a click of
       its own is named by its own words, because the rest of its box may
       be three clicks away; an exit and a focus say what they do to
       whom. */
    function claimName(s,cl){
      var a=s.annots[cl.i];
      /* the page a split flip book turns to */
      if(cl.k==='page'){
        var pf=flipFrames(a)[cl.j+1];
        return pf?frameLabel(pf,cl.j+1):'Page '+(cl.j+2)+', '+itemLabel(s,cl.i);
      }
      if(cl.k==='p'){
        if(textBy(a)){
          var t=short(textPieces(a)[cl.j]||('Piece '+(cl.j+1)),40);
          /* the figure that turns with this piece, on its row */
          var sfb=a.anim.sync?flipById(s,a.anim.sync):null;
          var sfr=sfb?flipFrames(sfb):[];
          if(sfr[cl.j]) t+=', '+frameLabel(sfr[cl.j],cl.j);
          return '\u2022 '+t;
        }
        var g=panelsOf(a);   /* a figure's panels are its pieces */
        return 'Panel '+(cl.j+1)+' of '+(g?g.c*g.r:'?')+', '
          +itemLabel(s,cl.i);
      }
      /* an exit's and a focus's row is named like any other; the tag
         beside it says what happens, so the name does not say it twice */
      return itemLabel(s,cl.i);
    }
    function claimTag(s,cl,first){
      var a=s.annots[cl.i];
      if(cl.k==='page') return 'Next';
      if(cl.k==='out') return 'Disappear';
      if(cl.k==='focus'){
        var f=animFocus(a);
        return (FOCUS_FX.filter(function(p){
          return p[0]===(f&&f.fx);})[0]||[])[1]||'Focus';
      }
      if(cl.k==='path'){
        var mp=a.paths[cl.j],mw=animAfterSec(mp&&mp.after);
        return (mp&&mp.k==='code'?'Move: ':'Path: ')
          +mopName(mp).replace(/^./,function(c){
            return mp&&mp.k==='code'?c:c.toLowerCase();})
          +(mw?', after '+animAfterSay(mw):'');
      }
      var mv=first&&cdmIn(a),t=a.anim.hl?'Highlight'
        :(first?mv?'Move: '+cdmName(mv):fxWord(a.anim.type)
          :(textBy(a)==='sent'?'sentence':textBy(a)?'bullet':'panel'));
      if(first&&a.anim.after) t+=', after '+animAfterSay(a.anim.after);
      return t;
    }
    function render(){
      var s=pres.slides[cur];
      menu.innerHTML='';
      /* a row rebuilt under the pointer never hears its mouseleave */
      $$('.an-rowhot',stage).forEach(function(el){
        el.classList.remove('an-rowhot');});
      /* Quick animate sits at the head of the Order tab, not in the
         configuration one. It sets this list by pointing, so it belongs
         above the list it writes. */
      if(typeof seqOn==='function'&&seqOn()
         &&typeof cfgSeq==='function'){
        var qa=document.createElement('div');
        qa.className='anim-cfg anim-quick';
        menu.appendChild(qa);
        cfgSeq(qa);
      }
      var plan=flipPlan(s),tl=timelineOf(s);
      var total=plan.count;
      var h1=document.createElement('div');h1.className='anim-h';
      h1.textContent=total?(total+' click'+(total===1?'':'s')):'No clicks yet';
      menu.appendChild(h1);
      /* the one line that says how to read the list: the numbers are the
         ones on the slide's amber badges */
      if(total){
        var key=document.createElement('div');key.className='anim-key';
        key.textContent='Each number is a click, shown on its object.';
        menu.appendChild(key);
      }
      var list=document.createElement('div');list.className='anim-seq';
      /* the row being dragged: {kind:'claim', c, x} for anything on a
         click, {split, j} for page j+1 of a flip book's run */
      var drag=null;
      function rewrite(next){timelineWrite(s,next);commit(s);}
      /* one line per row: the number, the name, the effect word. Nothing
         that explains the row; the row is the explanation. */
      function row(clickNo,names,tag,opts){
        opts=opts||{};
        var r=document.createElement('div');
        r.className='anim-step'+(opts.sub?' anim-sub':'')+(opts.cur?' cur':'')
          +(opts.with?' anim-with':'');
        var n=document.createElement('span');
        n.className='anim-num'+(String(clickNo).length>2?' wide':'');
        n.textContent=clickNo;
        /* a second row on the same click says so on its number */
        if(opts.with) n.title='The same click as the row above';
        r.appendChild(n);
        var body=document.createElement('span');body.className='anim-body';
        names.forEach(function(p){
          var nm=document.createElement('button');nm.type='button';
          nm.className='anim-name';nm.textContent=p[0];nm.title=p[0];
          nm.addEventListener('click',function(e){e.stopPropagation();
            var l=stage.querySelector('.annot-layer');
            if(l) selectAnnot(l,p[1]);
            if(p[2]!=null) mopLookAt(p[2]);   /* the path it is */
            render();});
          body.appendChild(nm);
        });
        r.appendChild(body);
        if(tag){
          var d=document.createElement('span');d.className='anim-tag';
          d.textContent=tag;r.appendChild(d);
        }
        if(opts.acts) ctrls(r,opts.acts);
        /* pointing at a row lights its object on the slide */
        if(names[0]) rowLights(r,names[0][1]);
        /* Every row drags, any row onto any other: the top of a row puts
           it on a click of its own before that one, the bottom after it,
           and the middle onto it (the same click, which is how a photo
           joins the bullet it belongs to). A page still moves only through
           its own book. */
        if(opts.drag){
          r.draggable=true;
          r.addEventListener('dragstart',function(e){
            drag=opts.drag;r.classList.add('dragging');
            try{e.dataTransfer.effectAllowed='move';
              e.dataTransfer.setData('text/plain','step');}catch(err){}
          });
          r.addEventListener('dragend',function(){
            drag=null;r.classList.remove('dragging');clearDrop();});
          r.addEventListener('dragover',function(e){
            var how=dropHow(r,opts.drag,e); if(!how) return;
            e.preventDefault();e.dataTransfer.dropEffect='move';
            r.classList.toggle('drop-above',how==='before');
            r.classList.toggle('drop-below',how==='after');
            r.classList.toggle('drop-with',how==='with');
          });
          r.addEventListener('dragleave',function(){
            r.classList.remove('drop-above','drop-below','drop-with');});
          r.addEventListener('drop',function(e){
            var how=dropHow(r,opts.drag,e); if(!how) return;
            e.preventDefault();e.stopPropagation();
            var d=drag;drag=null;clearDrop();
            dropOn(d,opts.drag,how);
          });
        }
        list.appendChild(r);
        return r;
      }
      function rowLights(r,i){
        function lit(on){
          $$('.an-item[data-idx="'+i+'"],.an-arrow-line[data-idx="'+i+'"]',
            stage).forEach(function(el){el.classList.toggle('an-rowhot',on);});
        }
        r.addEventListener('mouseenter',function(){lit(true);});
        r.addEventListener('mouseleave',function(){lit(false);});
      }
      function clearDrop(){
        $$('.anim-step.drop-above,.anim-step.drop-below,.anim-step.drop-with',
          list).forEach(function(x){
          x.classList.remove('drop-above','drop-below','drop-with');});
      }
      /* where a drop on this row lands, or '' when it cannot land here */
      function dropHow(r,target,e){
        if(!drag||drag===target) return '';
        /* a page of a run has no click yet: it goes before or after a
           click, never onto one, and never within its own run */
        if(target.split!=null&&(drag.split===target.split)) return '';
        var bb=r.getBoundingClientRect();
        var f=(e.clientY-bb.top)/Math.max(1,bb.height);
        if(drag.split!=null||target.split!=null)
          return f<.5?'before':'after';
        return f<.3?'before':(f>.7?'after':'with');
      }
      function dropOn(d,t,how){
        if(d.split==null&&t.split==null){
          if(how==='with'&&d.c===t.c) return;
          rewrite(tlMove(tl,d.c,d.x,t.c,how));
          return;
        }
        /* a run's page is split out first, which shifts every click after
           the run down by its length */
        var sp=splitTl(s,d.split!=null?d.split:t.split);
        function at(o){
          if(o.split!=null) return {c:sp.at+o.j,x:0};
          return {c:o.c>=sp.at?o.c+sp.n:o.c,x:o.x};
        }
        var f=at(d),g=at(t);
        rewrite(tlMove(sp.tl,f.c,f.x,g.c,how));
      }
      /* Earlier and Later on a run's page: the run becomes clicks of the
         list, then the page steps past the click beside it */
      function pageActs(i,j){
        var sp=splitTl(s,i),c=sp.at+j;
        return [
          ['↑ Earlier','One step earlier',function(){
            rewrite(tlMoveClick(sp.tl,c,c-1,'before'));},c<=0],
          ['↓ Later','One step later',function(){
            rewrite(tlMoveClick(sp.tl,c,c+1,'after'));},c>=sp.tl.length-1]];
      }
      /* Earlier and Later stacked, the rest beside them: the same shape
         on every row that has them */
      function ctrls(r,acts){
        var ctr=document.createElement('span');ctr.className='anim-stepctr';
        var col=document.createElement('span');col.className='anim-updown';
        acts.forEach(function(m,i){
          var b=document.createElement('button');b.type='button';
          b.className='anim-mini';b.textContent=m[0];
          b.title=m[1];b.setAttribute('aria-label',m[1]);
          b.disabled=!!m[3];
          b.addEventListener('click',function(e){e.stopPropagation();m[2]();});
          (i<2?col:ctr).appendChild(b);
        });
        ctr.insertBefore(col,ctr.firstChild);
        r.appendChild(ctr);
      }
      /* Earlier and Later move one thing one step. Alone on its click, the
         click swaps with its neighbour; sharing a click, it steps out onto
         a click of its own just before or just after, so a bullet, a photo
         or an exit can each be walked anywhere with the arrows. */
      function moveActs(c,x){
        var alone=tl[c].length===1;
        return [
          ['\u2191 Earlier','One step earlier',function(){
            rewrite(alone?tlMoveClick(tl,c,c-1,'before')
              :tlMove(tl,c,x,c,'before'));},alone&&c<=0],
          ['\u2193 Later','One step later',function(){
            rewrite(alone?tlMoveClick(tl,c,c+1,'after')
              :tlMove(tl,c,x,c,'after'));},alone&&c>=tl.length-1]];
      }
      /* ...and one button that says whether it shares the click above */
      function joinAct(c,x){
        var me=tl[c][x];
        if(x>0&&me.k==='p') return ['\u2702 Own click',
          'Give each bullet its own click, in order',function(){rewrite(ownClicks(c,me.i));},false];
        if(x>0) return ['\u2702 Own click',
          'Give this a click of its own, straight after',
          function(){rewrite(tlMove(tl,c,x,c,'after'));},false];
        return ['\u21c8 With prev',
          'Put this on the click before, so they happen together',
          function(){rewrite(tlMove(tl,c,x,c-1,'with'));},c<=0];
      }
      /* A box's bullets that share click c, each on a click of its own
         straight after it in bullet order; the first stays on c */
      function ownClicks(c,i){
        var out=tl.map(function(k){return k.slice();});
        var mine=out[c].filter(function(q){return q.k==='p'&&q.i===i;})
          .sort(function(p,q){return p.j-q.j;});
        var rest=mine.slice(1);
        out[c]=out[c].filter(function(q){return rest.indexOf(q)<0;});
        out.splice.apply(out,[c+1,0].concat(rest.map(function(q){
          return [q];})));
        return out;
      }
      /* the stops a flip book, a chart or a paged text box takes after the
         click it arrives on, each on its own numbered row; `base` is what
         flipPlan says, so the numbers here are the ones the space bar
         counts */
      function stepperRows(ps){
        (ps||[]).forEach(function(p){
          var a=p.a,base=plan.base[p.i],cur2=(p.i===selAnnot);
          if(base==null) return;
          if(a.k==='flip'){
            var walk=flipWalk(s,a),fr=flipFrames(a);
            var fx='Next';   /* a page turn is the next page, nothing more */
            for(var d=1;d<walk.length;d++){
              var w=walk[d];
              var name=w.j?('Page '+(w.j+1)+' beside figure '+(w.k+1))
                :frameLabel(fr[w.k],w.k);
              /* a page moves between the clicks like any other row; its
                 place in the book is set in Configure pages */
              row(base+d,[[name,p.i]],fx,{sub:true,cur:cur2,
                acts:pageActs(p.i,d-1),drag:{split:p.i,j:d-1}});
            }
          } else if(a.k==='chart'){
            /* the series a click reveals, which a hidden one is not and a
               type with none has none of */
            chartSeriesNames(a).forEach(function(nm,k){
              if(k<chsLead(a))
                row(base+k+1,[[nm,p.i]],'series',{sub:true,cur:cur2});
            });
          } else if(a.k==='code'){
            /* a walkthrough's steps; the first may have no click */
            cwOf(a).forEach(function(st,k){
              var at=k-(a.walk.f?1:0);
              if(at>=0) row(base+at+1,[[cwSay(st),p.i]],'step',
                {sub:true,cur:cur2});
            });
          } else if(a.k==='text'){
            var pg=textPages(a);
            for(var t=1;t<pg.length;t++)
              row(base+t,[['Page '+(t+1),p.i]],'page',{sub:true,cur:cur2});
          } else if(a.film){
            /* where an animated drawing waits for a click */
            for(var fc=1;fc<=flmClicks(a);fc++)
              row(base+fc,[[itemLabel(s,p.i)+', '+flmSay(a,fc),p.i]],'drawing',
                {sub:true,cur:cur2});
          }
          /* and then what it turns into (47c) */
          for(var cs=1;cs<=chsClicks(a);cs++)
            row(base+chsLead(a)+cs,[[chsSay(a,chsAfterClick(a,cs)),p.i]],
              'step',{sub:true,cur:cur2});
        });
      }
      /* One row per thing that happens, in the order the space bar takes
         them. Everything on one click is listed together and wears that
         click's number; a flip book's pages follow the click the book
         arrives on, as flipPlan lays them out. */
      var seen={};
      tl.forEach(function(claims,c){
        var sp=plan.stop[c],no=((sp==null?c:sp)|0)+1;
        claims.forEach(function(cl,x){
          var a=s.annots[cl.i];
          var arrive=(cl.k==='in'||cl.k==='p');
          var first=arrive&&!seen[cl.i];
          if(arrive) seen[cl.i]=1;
          var acts=moveActs(c,x);
          acts.push(joinAct(c,x));
          /* Remove takes the animation off and nothing else, and sits on
             the row where the thing arrives; an exit's row says it stays
             instead, a focus's that there is none */
          /* every row's last button is Remove, and its tip says what
             stays ("None" and "Stays" read as states, not verbs) */
          if(cl.k==='out') acts.push(['\u2715 Remove',
            'Remove this click; the object stays to the end',
            function(){delete a.out;renumber(s);commit(s);},false]);
          else if(cl.k==='focus') acts.push(['\u2715 Remove',
            'Remove this click; the object stays as it is',
            function(){delete a.focus;renumber(s);commit(s);},false]);
          else if(cl.k==='path') acts.push(['\u2715 Remove',
            'Take this off \u2014 the object stays on the slide',
            function(){a.paths.splice(cl.j,1);
              if(!a.paths.length) delete a.paths;
              renumber(s);commit(s);},false]);
          else if(cl.k==='page') acts.push(['↺ Show all pages together again',
            'Put the pages back as a run straight after the book arrives',
            function(){delete a.pgAt;renumber(s);commit(s);},false]);
          else if(first) acts.push(['\u2715 Remove','Take the animation off \u2014 the object '
             +'stays on the slide',
             function(){removeAnim(cl.i);},false]);
          /* only a box's later pieces are its sub-rows; a run, a focus or
             an exit is a click of its own, and indented it would read as
             part of the row above (and push Remove onto a line of its
             own) */
          row(no,[[claimName(s,cl),cl.i,cl.k==='path'?cl.j:null]],
            claimTag(s,cl,first),
            {sub:cl.k==='p'&&!first,with:x>0,cur:cl.i===selAnnot,
             acts:acts,drag:{kind:'claim',c:c,x:x}});
        });
        stepperRows(plan.anch[c]);
      });
      /* anything that steps but carries no build of its own lands
         after every build, exactly as flipPlan lays it out */
      stepperRows(plan.tail);
      if(total) menu.appendChild(list);
      /* the thing you have selected, when it is not on the list yet, with
         the two ways onto it, so a box with bullets is one click from
         appearing bullet by bullet */
      var sa=(typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
      if(sa&&!sa.anim&&!sa.hide&&(sa.k!=='flip'||!flipFrames(sa).length)
         &&!animPaths(sa).length&&!chsClicks(sa)&&!flmClicks(sa)){
        var sr=document.createElement('div');
        sr.className='anim-step anim-off cur';
        var sn=document.createElement('span');
        sn.className='anim-num off';sn.textContent='\u2013';
        sr.appendChild(sn);
        var sb=document.createElement('span');sb.className='anim-body';
        var sl=document.createElement('span');sl.className='anim-name';
        sl.textContent=itemLabel(s,selAnnot);sb.appendChild(sl);
        sr.appendChild(sb);
        var sc=document.createElement('span');
        sc.className='anim-stepctr row';
        var acts=[['Appear',function(){setType('appear');}]];
        if(sa.k==='text'&&!isMaths(sa))
          acts.push(['By bullet',function(){setBy('para');}]);
        acts.forEach(function(m){
          var b=document.createElement('button');b.type='button';
          b.className='anim-mini';b.textContent=m[0];
          b.addEventListener('click',function(e){e.stopPropagation();
            m[1]();render();});
          sc.appendChild(b);});
        sr.appendChild(sc);
        menu.appendChild(sr);
      }
      /* (Quick animate, the order by pointing, is the Animation tab's
         #anim-seq: the pane is the list alone) */
    }
    /* The only way into the animation pane is View's Animations. The pane's
       effect chooser already follows the selection, so no separate Animate
       button is needed. */
    function set(open){
      if(open){
        paneShow('animpane');render();
        if(typeof animCfgSync==='function') animCfgSync();
        /* opening lands on Order, the list of clicks */
        if(typeof animTabSet==='function') animTabSet('ord');
      }
      else {
        /* Closing the pane also ends Quick animate, since its controls
           live in the pane. What was placed is kept, as with Finish. */
        if(seqOn()) seqEnd(true);
        paneHide('animpane');
      }
    }
    vbtn.addEventListener('click',function(e){
      e.stopPropagation();set(pane.hidden);});
    if(cl) cl.addEventListener('click',function(){set(false);});
    /* the effect chooser at the top tracks the selection, so an open pane
       has to follow it rather than showing whatever was picked last */
    animPaneSync=function(){
      if(pane.hidden) return;
      render();
      /* Configure's start chips copy the ribbon's buttons (cfgOn and
         disabled state), so those buttons must be brought up to date
         before animRibbonSync runs on a selection. */
      timingSync();animOutSync();
      /* the settings above the list follow the selection too */
      if(typeof animCfgSync==='function') animCfgSync();
    };
    animPaneClose=function(){set(false);};
    animPaneOpen=function(){set(true);};
    /* ---- Animate tab buttons ----
       The effects are ribbon buttons so the active one is visible. None
       removes an effect, and Clear slide strips every animation from the
       slide in one press. */
    /* ---- One-at-a-time builds ----
       Items are ordered by reading order, not array order, because the
       array order is just the order things were drawn in. */
    /* orderedIdx is at the top of the file: figure numbers use the same
       order, so a figure's number always matches its build order. */
    var stag=$('#anim-stagger');
    if(stag) stag.addEventListener('click',function(){
      var s2=pres.slides[cur]; if(!s2) return;
      var order=orderedIdx(s2);
      if(!order.length){toast('Nothing on this slide yet');return;}
      order.forEach(function(i,n){
        var a=s2.annots[i];
        a.anim={type:(a.anim&&a.anim.type)||'fade',order:n};
      });
      mopLate(s2);
      revealCount=0;commit(s2);
      toast(order.length===1?'1 object, 1 click'
        :order.length+' objects, one per click');
    });
    var tog=$('#anim-together');
    if(tog) tog.addEventListener('click',function(){
      var s2=pres.slides[cur]; if(!s2) return;
      var order=orderedIdx(s2);
      if(!order.length){toast('Nothing on this slide yet');return;}
      order.forEach(function(i){
        var a=s2.annots[i];
        a.anim={type:(a.anim&&a.anim.type)||'fade',order:0};
      });
      revealCount=0;commit(s2);
      toast('Everything appears on one click');
    });
    /* The pointing mode and the reading order, as ribbon buttons. They call
       the same functions as the rows at the foot of the pane. */
    var sqb=$('#anim-seq');
    if(sqb) sqb.addEventListener('click',function(e){
      e.stopPropagation();
      /* the same button starts and ends the mode */
      if(seqOn()) seqEnd(true); else seqArmStart();
    });
    /* the timeline is the Layers pane; this button drives Home's button so
       there is one pane and one implementation */
    var lyb=$('#anim-layers');
    if(lyb) lyb.addEventListener('click',function(e){
      e.stopPropagation();
      var ob=$('#objects-btn'); if(ob) ob.click();});
    var clr=$('#anim-clear');
    if(clr) clr.addEventListener('click',function(){
      var s=pres.slides[cur]; if(!s) return;
      /* Count what is left after removal, using the same plan playback
         uses. Deleting `a.anim` does not make everything static: a flip
         book still steps, and a caption tied to a figure still waits for
         it, because neither is an `a.anim`. The flip book's own frames are
         not deleted, since a flip book is content, not a reveal, and nor
         are the steps of a chart, an equation or a shape. */
      /* "Remove all" removes entrances, exits and movements. The flip
         book's pages stay, and the message names what actually remains. */
      var n=0,nx=0,nm=0,nf=0,np=0,nv=0,cs=0,what='';
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        if(chsClicks(a)||flmClicks(a)){
          var noun=flmClicks(a)?'drawing':chsNoun(a);
          what=!cs++||what===noun?noun:'object';}
        /* an entrance that is a move is counted as that */
        if(a.anim){if(!cdmIn(a)) n++;delete a.anim;}
        if(animOut(a)!=null){delete a.out;nx++;}
        if(a.motion){delete a.motion;delete a.mo;nm++;}
        if(animFocus(a)){delete a.focus;nf++;}
        if(Array.isArray(a.paths)){
          animPaths(a).forEach(function(o){
            if(o.p.k==='code') nv++; else np++;});
          delete a.paths;}
      });
      var left=slideStops(s);   /* the clicks still in the slide */
      var all=n+nx+nm+nf+np+nv;
      if(!all){
        toast(left
          ?('Nothing here is animated. The slide still takes '
            +left+' more click'+(left===1?'':'s')
            +(cs?' for the steps of its '+what+(cs===1?'':'s')
              :' for its flip book'))
          :'Nothing on this slide is animated');
        return;
      }
      revealCount=0;commit(s);
      var parts=[];
      if(n) parts.push(n+(n===1?' entrance':' entrances'));
      if(nx) parts.push(nx+(nx===1?' exit':' exits'));
      if(nm) parts.push(nm+(nm===1?' movement':' movements'));
      if(nf) parts.push(nf+(nf===1?' focus':' focuses'));
      if(nv) parts.push(nv+(nv===1?' move':' moves'));
      if(np) parts.push(np+(np===1?' motion path':' motion paths'));
      toast('Cleared '+parts.join(', ')
        +(left?(' — '+left+' click'+(left===1?'':'s')
                +(cs?' left, for the steps of its '+what+(cs===1?'':'s')
                  :' left, stepping the flip book'))
              :' — everything is on the slide from the start'));
    });
    /* the effect buttons act on the selection, so they show the selected
       item's effect and stand down when there is nothing selected */
    /* Timing and Disappear appear and disappear with the animation.
       syncRibbonGroups decides whether their groups are empty, and a
       selection runs it after this. Picking an effect is not a selection,
       so when a part that decides it has just shown or hidden, the groups
       are judged again once. */
    var ANIM_COMES_GOES=['#anim-start-group','#anim-sequence-group',
      '#anim-textmode-group','#anim-casc-group','#anim-outwrap',
      '#anim-mop-durcell','#anim-mop-waitcell','#anim-steps'],
      animJudging=false;
    function animShownSig(){
      return ANIM_COMES_GOES.map(function(id){
        var e=$(id);return e&&!e.hidden?'1':'0';}).join('');
    }
    animRibbonSync=function(){
      var sig0=animShownSig();
      animRibbonSyncNow();
      if(animShownSig()!==sig0&&!animJudging
         &&typeof syncRibbonGroups==='function'){
        animJudging=true;
        try{syncRibbonGroups();}finally{animJudging=false;}
      }
    };
    function animRibbonSyncNow(){
      timingSync();
      if(typeof storyActsSync==='function') storyActsSync();
      flipFxSync();
      animOutSync();
      motionSync();
      focusSync();
      if(typeof mopSync==='function') mopSync();
      if(typeof pictureSync==='function') pictureSync();
      /* The slide transition belongs to the slide, not the selection. This
         is the one sync every path calls (selection changes, slide changes
         and markDirty), so the ribbon's Cut / Fade / Move always match the
         current slide. */
      if(typeof transRibbonSync==='function') transRibbonSync();

      /* the gallery's icon and pressed card follow the selection */
      if(typeof galSync==='function'&&$('#anim-strip')) galSync();
      /* The Object tab no longer carries the effects or the by-bullet
         options. Entrances belong to the Animation tab. */
    }
  }
