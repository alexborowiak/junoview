/* 30-format-bar.js: picking a card into a frame, and every control on the format bar.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Picking: click a notebook card into a cell frame ----
     A flip book is filled by picking several cards, so the mode stays open
     and counts them until Done. In the single-pick flow the first click is
     the answer. */
  var pickMulti=false,pickAdded=0;
  function syncPickbar(){
    var w=$('#pick-what'),d=$('#pick-done'),c=$('#pick-cancel');
    if(d) d.hidden=!pickMulti;
    /* "Cancel" would be wrong once a figure is in: pickAdd commits each
       frame as it is clicked, so there is nothing left to cancel and the
       button does what Done does. It says Stop instead. */
    if(c) c.textContent=(pickMulti&&pickAdded)?'Stop':'Cancel';
    if(!w) return;
    if(!pickMulti){
      w.innerHTML=bic('pin')+' Click a card to place it';
      return;
    }
    w.innerHTML=bic('pin')+' Click each figure you want in the flip '
      +'book, in order'
      +(pickAdded?('. <b>'+pickAdded+' added</b>'):'');
    if(d) d.textContent=pickAdded
      ?('Done, '+pickAdded+' figure'+(pickAdded===1?'':'s'))
      :'Done';
  }
  var pickTab='';
  function startPick(idx,multi){
    if(typeof idx!=='number') return;
    picking=idx;pickMulti=!!multi;pickAdded=0;
    pickTab=activeTab();   /* the tab Figures was pressed from */
    rbnGalleryClose();
    deckEl.hidden=true;
    /* the notebook under it comes back to life. The editor makes
       everything behind it inert (#docs among them) and only closeDeck
       lifted that, so the notebook a pick shows could not be clicked.
       endPick's openDeck puts the isolation back. */
    deckIsolate(false);
    document.body.classList.remove('deck-open');
    document.body.classList.remove('creating-docs');
    document.body.classList.remove('slide-editing');
    document.body.classList.add('picking');
    var pb=$('#pickbar'); if(pb) pb.hidden=false;
    syncPickbar();
  }
  /* one card added to the flip book being filled; the mode stays open */
  function pickAdd(ref){
    var s=pres.slides[cur],a=s&&(s.annots||[])[picking];
    if(!a||a.k!=='flip') return;
    a.frames=flipFrames(a).slice();
    a.frames.push({ref:refHere(ref)});
    /* land on the frame just added, so Done leaves you looking at it */
    a.at=a.frames.length-1;
    /* keep its pixels, like every other placement path: provRef reads the
       selected frame, which is the one just pushed */
    if(typeof embedIfAbsent==='function') embedIfAbsent(a);
    pickAdded++;markDirty(true);syncPickbar();
  }
  function endPick(ref){
    var idx=picking; picking=-1;
    var wasMulti=pickMulti; pickMulti=false;
    document.body.classList.remove('picking');
    var pb=$('#pickbar'); if(pb) pb.hidden=true;
    if(ref!==undefined&&idx>=0){
      var s=pres.slides[cur];
      var a=s&&(s.annots||[])[idx];
      /* the picker is a placement path too. There are four (this pair,
         pickAdd above and the strip's click-to-place), and all of them
         must capture the pixels. */
      if(a&&a.k==='cell'){
        a.ref=refHere(ref);
        if(typeof embedIfAbsent==='function') embedIfAbsent(a);
        markDirty();
      }
      else if(a&&a.k==='flip'){
        a.frames=flipFrames(a).slice();
        a.frames.push({ref:refHere(ref)});
        a.at=a.frames.length-1;
        if(typeof embedIfAbsent==='function') embedIfAbsent(a);
        markDirty();
      }
    }
    /* the frame Insert > Image > From notebook made for this pick, left
       empty by Escape or Cancel, is removed */
    if(ref===undefined&&idx>=0&&idx===picNbMade){
      var s0=pres.slides[cur],a0=s0&&(s0.annots||[])[idx];
      if(a0&&a0.k==='cell'&&!a0.ref){s0.annots.splice(idx,1);markDirty();idx=-1;}
    }
    picNbMade=-1;
    var placed=ref!==undefined&&idx>=0&&pres.slides[cur]
      &&(pres.slides[cur].annots||[])[idx];
    /* a multi-pick has been writing frames as it went with markDirty(true)
       — one history entry for the whole batch is recorded here, so Ctrl+Z
       undoes "I added six figures" rather than six separate steps */
    if(wasMulti&&pickAdded) markDirty();
    pickAdded=0;
    openDeck('edit',true);   /* resume the session, do not restart it */
    /* One ribbon fit for the way back. Selecting the frame carries the
       ribbon to Object and the pick's end carries it straight back to the
       tab the pick began on, and each move would fit the ribbon (the first
       visit to Object climbs every rung) for a tab that is gone before it
       paints. The tabs move as usual; the fit waits for where they end and
       is made once there. */
    ribbonFitHold=true;
    try{
      var l=stage.querySelector('.annot-layer');
      if(l&&idx>=0) selectAnnot(l,idx);
      if(wasMulti) renderFlipPane();
      /* Back on the tab you left. With the Pages pane open the selection
         does not carry the ribbon to Object (the pane holds it), and
         openDeck's redraw has already dropped it to Home, so Done on a flip
         book's Figures pick would land a tab away from the book. */
      if(pickTab&&pickTab!==activeTab()&&tabHasContent(pickTab))
        setTab(pickTab,true);
    } finally {
      ribbonFitRelease();
    }
    pickTab='';
    if(placed&&typeof figPlacedOld==='function') figPlacedOld(placed);
  }
  /* Escape ends a pick at the first press. It is heard on window, in
     capture, so it is the pick's before it is anyone else's; on document
     in the bubble phase, anything in the notebook that answers Escape
     first (an open menu, the find bar) would take several presses to get
     back to the slide. */
  window.addEventListener('keydown',function(e){
    if(picking<0||e.key!=='Escape') return;
    /* a dialog opened over the pick (How to use, Create slides, Open) is
       inner to it: its own Escape closes it first */
    if(document.querySelector('#helpdlg:not([hidden]),'
      +'#auto-slides-dialog:not([hidden]),#opendlg:not([hidden])')) return;
    e.preventDefault();e.stopImmediatePropagation();
    endPick();
  },true);
  /* A pick still running when the editor comes back by any other route
     (Home's Recent, New, Open, its tab, a route) is dropped. Left on, the
     editor would look normal and ignore every key but Escape. */
  function dropPick(){
    if(picking<0) return;
    var wasMulti=pickMulti;
    picking=-1;pickMulti=false;
    document.body.classList.remove('picking');
    var pb=$('#pickbar'); if(pb) pb.hidden=true;
    if(wasMulti&&pickAdded) markDirty();   /* the batch's one undo step */
    pickAdded=0;pickTab='';
  }
  document.addEventListener('click',function(e){
    if(picking<0) return;
    var t=e.target;
    if(!t||!t.closest) return;
    if(t.closest('.pickbar')) return;
    var shellEl=t.closest('.nbshell');
    if(!shellEl) return;
    var card=t.closest('.card');
    if(!card) return;
    if(t.closest('.codetoggle,.depchip,a')) return;
    e.preventDefault();e.stopPropagation();
    /* a Plot-trace tab's cards are clones — resolve to the real notebook */
    var pref=nsKey(shellEl.dataset.src||shellEl.dataset.nb,
      card.dataset.anchor);
    if(pickMulti) pickAdd(pref); else endPick(pref);
  },true);

  /* ---------- format bar wiring ---------- */
  /* the two colour popups: open on their buttons, close on outside
     click or on picking a swatch (custom keeps its own panel flow) */
  /* the two colour mutations, shared by the preset swatches, the recent
     chips, the custom picker and the hover preview — one implementation
     of "what does this colour mean for this kind of item" each */
  /* The part of an object the Colour button colours: the words of a text
     box, a table and a note, the line of a shape, an arrow and a drawing,
     nothing of a picture. With several selected the button is named for the
     primary's, and each of the others takes the colour on that same part:
     Text colour never recolours a shape's border. `part` says which when it
     is not the primary that does. */
  function inkOf(a){
    if(!a) return '';
    if(!a.k) return 'words';   /* a title, a subtitle */
    if(a.k==='rect'||a.k==='arrow'||a.k==='draw') return 'line';
    return dgCan(a).ink?'words':'';
  }
  function textMut(c,part){
    part=part||inkOf(annotByIdx(pres.slides[cur],selAnnot))||'words';
    var cells=tblBlock();
    return function(a){
      if(part==='line'&&isShapeText(a)) a.bdc=c;
      else if(inkOf(a)!==part) return;
      /* several cells picked in a table: their words */
      else if(cells&&cells.a===a) tblCells(a,cells.p).forEach(function(q){
        tableCellSet(a,'inks',q[0],q[1],c);});
      else if(a.k==='cell') a.txcol=c;
      else a.color=c;};}
  /* an icon is a shape drawn as lines: it has no fill and no border */
  function isIconShape(a){
    return isShp(a)&&typeof lineIcon==='function'&&!!lineIcon(a.shape);
  }
  /* what has a box to fill */
  function takesFill(a){
    return !!a&&(a.k==='code'
      ||(a.k!=='table'&&!isIconShape(a)&&!!dgCan(a).fill));
  }
  function fillMut(c){return function(a){
    if(a.k==='cell'){a.bgcol=c;}
    else if(a.k==='draw'){
      /* a drawn stroke has no fill to speak of — the swatch sets the
         ink, which is the only colour it has */
      if(c!=='none') a.color=c;
    }
    else if(isShp(a)){
      /* a shape's fill lives in a.fill/a.fillc — a.bg/a.bgc are the
         TEXT-box background and no shape renderer reads them. */
      /* A colour on a gradient recolours a stop, so changing a colour does
         not silently change the kind of fill. It recolours the selected
         stop (gradSelIdx), keeping the angle and the centre, and the
         transparent swatch makes that stop see-through. A shape that draws
         no gradient (a bracket, a glyph, a line icon) takes the colour as
         its fill. The swatch is "Transparent stop" only while the menu
         colours a stop (gradPrimary); titled "No fill", as when a solid
         shape is the primary of several, it takes every selected shape's
         fill away, gradients too. */
      if(a.grad&&gradDrawn(a)&&(c!=='none'||gradPrimary())){
        var g=deep(a.grad),st=gradStops(a.grad).map(deep),i=gradSelIdx(a),cc=c;
        if(c==='none'){
          var pc=parseColor(tokVal(st[i].c))||{r:0,g:0,b:0,a:1};
          cc=toStr({r:pc.r,g:pc.g,b:pc.b,a:0});
        }
        st[i]={o:st[i].o,c:cc};
        g.stops=st;gradSet(a,g);
        return;
      }
      delete a.fp;
      if(c==='none'){delete a.grad;a.fill=0;delete a.fillc;return;}
      delete a.grad;
      a.fill=1;a.fillc=c;
    }
    /* a code box's background; 'none' shows the slide through */
    else if(a.k==='code'){delete a.bg;a.bgc=c;}
    else if(c==='none'){a.bg=0;delete a.fp;}
    else{a.bg=1;a.bgc=c;delete a.fp;}};}
  function borderMut(c){return function(a){
    if(a.k==='text'||a.k==='code'){   /* a code box's, the same */
      a.bdc=c;
      if(c==='none') delete a.bw;
    } else if(a.k==='rect'){
      a.color=c;
      if(c==='none') delete a.sw;
    } else if((a.k==='arrow'||a.k==='draw')&&c!=='none') a.color=c;
  };}
  /* ---- Recent colours ----
     Every colour picked is recorded, by every path (a preset swatch, a
     deck colour, a recent chip, the custom picker), because the ribbon's
     quick colour row reads the history back. A deck reference (@accent) is
     stored as the reference, so a recent that is the deck's accent still
     follows the deck. */
  /* the faces used last, newest first, kept in this browser */
  var fontListRebuild=function(){};
  function recentFonts(){
    try{
      var a=JSON.parse(localStorage.getItem('jv-recent-fonts')||'[]');
      return Array.isArray(a)?a.filter(function(s){
        return typeof s==='string'&&s&&s!=='__custom';}).slice(0,4):[];
    }catch(e){return [];}
  }
  function pushRecentFont(id){
    if(typeof id!=='string'||!id||id==='__custom') return;
    var arr=recentFonts().filter(function(x){return x!==id;});
    arr.unshift(id);
    try{localStorage.setItem('jv-recent-fonts',
      JSON.stringify(arr.slice(0,4)));}catch(e){}
    fontListRebuild();
  }
  function recentColors(){
    try{
      var a=JSON.parse(localStorage.getItem('plotline-colors')||'[]');
      return Array.isArray(a)?a.filter(function(s){
        return typeof s==='string'&&s&&s!=='none';}):[];
    }catch(e){return [];}
  }
  function pushRecentColor(str){
    if(typeof str!=='string'||!str||str==='none') return;
    var arr=recentColors().filter(function(x){return x!==str;});
    arr.unshift(str);
    try{localStorage.setItem('plotline-colors',
      JSON.stringify(arr.slice(0,12)));}catch(e){}
    quickSwatchSync(true);
  }
  /* a colour as it is drawn, however it was written */
  function colDrawn(v){
    return String(tokVal(v)||'').replace(/\s/g,'').toLowerCase();}
  /* Each colour once: one of this file's colours, picked as itself and as
     its number, is one swatch, the one that follows the file. What draws
     nothing here (the section's colour, on a slide in no section) is left
     out. */
  function colsOnce(list){
    var own={},seen={};
    Object.keys(tokens().c).forEach(function(k){
      var d=colDrawn('@'+k);
      if(d&&!own[d]) own[d]='@'+k;});
    return list.map(function(v){
      return tokRef(v)?v:own[colDrawn(v)]||v;
    }).filter(function(v){
      var d=colDrawn(v),had=seen[d];
      seen[d]=1;
      return !!d&&!had;
    });
  }
  /* what a chip for a stored colour is called */
  function colorLabel(str){
    var k=tokRef(str),sh=tokShadeOf(str);
    return k?((TOKEN_LABELS[k]||k)+(sh?', '+tokShadeSay(sh):'')
      +', from this '+(kindWord(presKind(pres))||'presentation')
      +'’s colours'):String(str);
  }
  function applyTextColor(c){
    pushRecentColor(c);
    cpRunBack();
    if(colorSelection(c)) return;
    fmtApply(textMut(c));
  }
  /* a fill and a border go on the boxes among what is selected; one thing
     on its own takes whatever its button offers */
  function boxesOnly(f){
    var several=selIdxs().length>1;
    return function(a){if(!several||takesFill(a)) f(a);};
  }
  function applyFillColor(c){
    pushRecentColor(c);fmtApply(boxesOnly(fillMut(c)));}
  function applyBorderColor(c){
    if(c!=='none') pushRecentColor(c);
    fmtApply(boxesOnly(borderMut(c)));
  }
  function applyHighlightColor(c){
    cpRunBack();
    if(highlightSelection(c==='none'?'':c)||highlightBox(c==='none'?'':c)){
      if(c!=='none') pushRecentColor(c);
      if(typeof showFmt==='function') showFmt();
    } else toast('Highlight some words first');
  }
  /* The next code box's colours. Code > Style > Background and Border
     open this menu with no code box selected (cpCodeDoor), and what is
     picked is the style the next code box is made with: `put` takes it in
     place of the selection. Cleared when the menu closes. */
  var cpNext=null;   /* {a: the next box's style, put(mode, colour)} */
  function applyColourTarget(target,c){
    if(cpNext&&(target==='fill'||target==='border')){
      if(c!=='none') pushRecentColor(c);
      cpNext.put(target,c);return;
    }
    if(target==='text') applyTextColor(c);
    else if(target==='highlight') applyHighlightColor(c);
    else if(target==='border') applyBorderColor(c);
    else applyFillColor(c);
  }
  /* ---- Box style: the fill, the border and the opacity ----
     A text box's border is a.bdc (a colour, or 'none') and a.bw (its
     weight in pixels on a page 720 tall, as a code box's is). A border
     shows on a box with no fill as well, as on a caption. The opacity is
     the whole box's a.op, the same value the Appearance group's slider
     sets for everything else; for a text box and a placed note it is here
     and not there. Both are built each time the menu opens, after the fill
     picker. */
  var BORDER_W=[[1,'Thin'],[2,'Medium'],[4,'Thick']];
  function boxBorderNow(a){
    if(a.bdc) return a.bdc;
    return (a.bg===0)?'none':'';      /* '' is the deck's own edge */
  }
  /* `row`: a row of the block `menu` is, its label in front, in place of a
     block of its own under a heading */
  function opacityBlock(menu,a,label,field,tip,kinds,row){
    if(kinds.indexOf(a.k)<0) return;
    var ob=menu;
    if(!row){
      ob=document.createElement('div');ob.className='bx-block';
      var hd=document.createElement('div');hd.className='hd-lab sw-sec';
      hd.textContent=label;ob.appendChild(hd);
    }
    var r2=document.createElement('div');r2.className='bx-row bx-oprow';
    if(row){
      var rl=document.createElement('span');rl.className='bx-oplab';
      rl.textContent=row;r2.appendChild(rl);
    }
    var rg=document.createElement('input');
    rg.type='range';rg.min='0';rg.max='100';rg.step='1';
    rg.className='fmt-range';rg.setAttribute('aria-label','Opacity percent');
    var nb=document.createElement('input');
    nb.type='number';nb.min='0';nb.max='100';nb.step='1';
    nb.className='fmt-opval';nb.setAttribute('aria-label','Opacity, in percent');
    var pc=document.createElement('span');pc.className='fmt-unit';
    pc.textContent='%';
    var pct=Math.round((a[field]==null?1:a[field])*100);
    rg.value=String(pct);nb.value=String(pct);r2.title=tip;
    function put(v,commit){
      v=Math.max(0,Math.min(100,Math.round(+v)));
      if(!isFinite(v)) return;
      rg.value=String(v);
      if(document.activeElement!==nb) nb.value=String(v);
      fmtApply(function(x){
        if(kinds.indexOf(x.k)<0) return;
        if(v>=100) delete x[field]; else x[field]=v/100;},!commit);
    }
    rg.addEventListener('input',function(){put(rg.value,false);});
    rg.addEventListener('change',function(){fmtApply(function(){});});
    nb.addEventListener('keydown',function(e){
      keysHeld(e);if(e.key==='Enter'){e.preventDefault();nb.blur();}});
    nb.addEventListener('input',function(){
      if(nb.value!=='') put(nb.value,false);});
    nb.addEventListener('change',function(){fmtApply(function(){});});
    [rg,nb].forEach(function(el){
      el.addEventListener('click',function(e){e.stopPropagation();});});
    r2.appendChild(rg);r2.appendChild(nb);r2.appendChild(pc);
    ob.appendChild(r2);if(!row) menu.appendChild(ob);
  }
  /* ---- A number on a slider ----
     One row for every effect setting: its name, a range, the number typed,
     its unit. A drag, a held key or typing previews (quiet fmtApply: a
     redraw, no history) and ends as one undo step: on letting go, on the
     key coming up (or a moment after the last press, as for a nudge), on
     Enter, on leaving the field, and, whatever else happens, before the
     pointer can pick another object (fxSettle on a capture pointerdown).
     The range holds the model's own units; show/read convert for the
     field. Each row is built once by its owner and re-valued with sync()
     (fxSyncAll from showFmt), which never writes under the pointer, the
     held key or the caret. */
  var fxPending=null;          /* {row,put,v}: a preview in the model, not yet a step */
  var fxDrag=false,fxKey=false,fxKeyT=0;
  var fxSyncers=[];            /* [{el,fn}] re-valued by fxSyncAll */
  function fxSettle(){var p=fxPending;fxPending=null;if(p) p.put(p.v,true);}
  function fxOnSync(el,fn){fxSyncers.push({el:el,fn:fn});}
  function fxSyncAll(){
    fxSyncers=fxSyncers.filter(function(s){return s.el.isConnected;});
    fxSyncers.forEach(function(s){s.fn();});
  }
  /* The deck's keys are a bubble listener on the document
     (55-sections-and-strip.js) that ignores inputs only, so a focused
     chip, swatch or button in a menu would delete or nudge the selected
     object. Here those keys stop at the menu. A Ctrl, Cmd or Alt
     combination (Ctrl+Z, Ctrl+S), Escape and Tab go on, and nothing is
     prevented, so Enter and Space still press a button. */
  function fxKeyGuard(el){
    if(!el||el._fxKeys) return;
    el._fxKeys=true;
    el.addEventListener('keydown',function(e){
      if(e.ctrlKey||e.metaKey||e.altKey) return;
      var k=e.key||'';
      if(k==='Escape'||k==='Tab') return;
      if(k==='Delete'||k==='Backspace'||k==='Enter'||k==='Home'||k==='End'
         ||k.length===1||/^(Arrow|Page)/.test(k)) e.stopPropagation();
    });
  }
  function fxRange(host,o){
    var show=o.show||function(v){return v;};
    var read=o.read||function(n){return n;};
    var dig=o.digits||0;
    var row=document.createElement('div');
    row.className='fx-row'+(o.stack?' fx-stack':'');
    if(o.tip) row.title=o.tip;
    if(o.label){
      var lab=document.createElement('span');
      lab.className='fx-lab';lab.textContent=o.label;row.appendChild(lab);
    }
    var aria=o.aria||o.label||'';
    var range=document.createElement('input');
    range.type='range';range.className='fx-range';
    if(o.id) range.id=o.id;
    range.min=String(o.min);range.max=String(o.max);
    range.step=String(o.step||1);
    range.setAttribute('aria-label',aria);
    var num=document.createElement('input');
    num.type='number';num.className='fx-num';num.step='any';
    if(o.id) num.id=o.id+'-n';
    num.setAttribute('aria-label',aria+(o.words?', in '+o.words:''));
    var unit=document.createElement('span');
    unit.className='fx-unit';unit.setAttribute('aria-hidden','true');
    unit.textContent=o.unit||'';
    row.appendChild(range);row.appendChild(num);row.appendChild(unit);
    host.appendChild(row);
    function clamp(v){return Math.max(o.min,Math.min(o.max,v));}
    /* the field's number: shown units, `digits` decimals, no trailing 0 */
    function shown(v){return String(+(+show(v)).toFixed(dig));}
    function mine(){return !!fxPending&&fxPending.row===row;}
    function paint(v){
      if(!isFinite(v)) return;
      range.value=String(v);
      var t=shown(v);
      range.setAttribute('aria-valuetext',t+(o.words?' '+o.words:''));
      if(document.activeElement!==num) num.value=t;
    }
    /* a press anywhere outside the row settles the preview first, in
       capture: the canvas selects on pointerdown, before the focus moves */
    var armed=false;
    function disarm(){
      armed=false;document.removeEventListener('pointerdown',onPress,true);}
    function onPress(e){
      if(!mine()){disarm();return;}
      if(row.contains(e.target)) return;
      disarm();fxSettle();
    }
    function preview(v){
      if(!isFinite(v)) return;
      if(fxPending&&!mine()) fxSettle();
      fxPending={row:row,put:o.put,v:v};
      if(!armed){armed=true;document.addEventListener('pointerdown',onPress,true);}
      o.put(v,false);
    }
    /* a gesture starts: another row's preview is a step first; a colour
       pointed at in a Fill menu goes from the page, and the picker stops
       previewing */
    function begin(){
      if(fxPending&&!mine()) fxSettle();
      if(typeof pvEnd==='function') pvEnd(false);
      cpArmed=false;
    }
    range.addEventListener('pointerdown',function(){
      begin();
      fxDrag=true;
      var up=function(){
        fxDrag=false;
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',cancel,true);
      };
      var cancel=function(){up();fxSettle();};
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',cancel,true);
    });
    var NAV=/^(Arrow|Page)|^(Home|End)$/;
    function endKey(){
      fxKey=false;clearTimeout(fxKeyT);
      if(mine()) fxSettle();
    }
    range.addEventListener('keydown',function(e){
      if(e.ctrlKey||e.metaKey||e.altKey||!NAV.test(e.key||'')) return;
      begin();
      fxKey=true;
      /* the key coming up commits; this is for a keyup that never comes.
         A first press waits past the keyboard's repeat delay (half a
         second by default), or a held key would be two steps */
      clearTimeout(fxKeyT);fxKeyT=setTimeout(endKey,e.repeat?300:800);
    });
    range.addEventListener('keyup',function(e){
      if(NAV.test(e.key||'')) endKey();});
    range.addEventListener('input',function(){preview(clamp(+range.value));});
    range.addEventListener('change',function(){
      if(fxKey) return;            /* the key's own end commits */
      if(mine()) fxSettle();
    });
    /* Enter commits and the field keeps the focus, its number selected
       for the next one; with nothing being typed, Ctrl+Z, Ctrl+Y and
       Ctrl+Shift+Z are the deck's, as on the slider. If Enter blurred
       the field, the focus would fall to the page under a menu still
       open, and the next arrow key would move the object and Delete
       would delete it. */
    function showNow(){
      var v=o.get(); if(isFinite(v)) num.value=shown(v);
      num.select();
    }
    num.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'){
        e.preventDefault();
        if(mine()) fxSettle();
        showNow();
      } else if((e.ctrlKey||e.metaKey)&&!e.altKey&&!mine()
        &&/^[zy]$/i.test(e.key||'')){
        e.preventDefault();fxSettle();
        if(e.key==='y'||e.key==='Y'||e.shiftKey) redo(); else undo();
        showNow();
      }
    });
    num.addEventListener('input',function(){
      if(num.value===''||!isFinite(read(+num.value))) return;
      preview(clamp(read(+num.value)));
    });
    num.addEventListener('change',function(){
      if(mine()) fxSettle(); else paint(o.get());
    });
    /* an emptied or half-typed field shows the model again once left */
    num.addEventListener('blur',function(){
      var v=o.get(); if(isFinite(v)) num.value=shown(v);});
    [range,num].forEach(function(el){
      el.addEventListener('focusout',function(e){
        if(e.relatedTarget&&row.contains(e.relatedTarget)) return;
        if(mine()) fxSettle();
      });
      /* no further: a menu's own click handler (the Fill menu's
         cpPreview) must never see a slider */
      el.addEventListener('click',function(e){e.stopPropagation();});
    });
    function sync(){
      if(document.activeElement===range&&(fxDrag||fxKey)) return;
      paint(o.get());
    }
    fxOnSync(row,sync);
    var menu=row.closest('.sh-menu');
    fxKeyGuard(menu||host);
    /* the menu closing (Escape, a click off it) is the end of a preview */
    if(menu&&!menu._fxObs&&window.MutationObserver){
      menu._fxObs=new MutationObserver(function(){
        if(menu.hidden&&fxPending&&menu.contains(fxPending.row)) fxSettle();
      });
      menu._fxObs.observe(menu,{attributes:true,attributeFilter:['hidden']});
    }
    paint(o.get());
    return {row:row,range:range,num:num,sync:sync};
  }
  /* Code > Style > Background and Border use this: the colour menu text
     boxes have, on the Background or Border tab. `next` and `put` are the
     next code box's style and where a pick goes, when no code box is
     selected. */
  function cpCodeDoor(btn,mode,next,put){
    var d=cpDoors.fill; if(!d) return;
    if(!d.menu.hidden){overlayHide(d.menu);return;}
    if(next) next.k='code';
    /* (showFmt hides a menu's chips for what is selected; a code box,
       or the next one, has every one) */
    $$('.sw',d.menu).forEach(function(sw){sw.hidden=false;});
    var std=$('#fmt-bglab',d.menu); if(std) std.hidden=false;
    d.menu._cpHome=d.menu.parentNode;
    deckEl.appendChild(d.menu);
    d.open(btn,{mode:mode,a:next,put:put});
  }
  /* a code box's colours come from its theme until it is given its own:
     the way back to the theme's */
  function codeOwnBlock(menu,mode){
    var ob=document.createElement('div');ob.className='bx-block';
    var b=document.createElement('button');
    b.type='button';b.className='dbtn etm bx-own';
    b.innerHTML=bic('reload')+' ';
    b.appendChild(document.createTextNode(mode==='border'
      ?'The theme\u2019s own border':'The theme\u2019s own background'));
    b.title='Back to the theme’s colour';
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(cpNext) cpNext.put(mode,'');
      else fmtApply(function(x){
        if(x.k!=='code') return;
        if(mode==='border'){delete x.bdc;delete x.bw;}
        else{delete x.bgc;delete x.bg;}
      });
      overlayHide(menu);
    });
    ob.appendChild(b);
    menu.appendChild(ob);
  }
  function boxStyleBlocks(menu,mode){
    var s=pres.slides[cur],a=cpNext?cpNext.a:(s&&annotByIdx(s,selAnnot));
    if(!a) return;
    if(a.k==='code') codeOwnBlock(menu,mode);
    if(mode==='fill'&&isShp(a)){ gradStopsBlock(menu); shapeFillBlock(menu); }
    if(mode==='paint') fpFillBlock(menu,a);
    if(mode==='border'&&(a.k==='text'||a.k==='rect'||a.k==='code')){
      var bb=document.createElement('div');bb.className='bx-block';
      var row=document.createElement('label');row.className='bx-row';
      var rl=document.createElement('span');rl.textContent='Border weight';
      row.appendChild(rl);
      var w=document.createElement('select');
      w.className='etm bx-w';
      w.title='How thick the border is';
      BORDER_W.forEach(function(p){
        var o=document.createElement('option');
        o.value=String(p[0]);o.textContent=p[1];w.appendChild(o);});
      row.appendChild(w);
      function sync(){
        var x=cpNext?cpNext.a:annotByIdx(pres.slides[cur],selAnnot);
        if(!x) return;
        var bx=x.k==='text'||x.k==='code';
        var now=bx?boxBorderNow(x):(x.color||'');
        w.value=String((bx?x.bw:x.sw)>0?(bx?x.bw:x.sw):1);
        w.disabled=now==='none';
      }
      w.addEventListener('click',function(e){e.stopPropagation();});
      w.addEventListener('change',function(){
        var v=+w.value;
        if(cpNext){cpNext.put('bw',v);sync();return;}
        fmtApply(function(x){
          if(x.k==='text'||x.k==='code'){
            if(!x.bdc||x.bdc==='none') x.bdc='@line';
            if(v>1||isShapeText(x)) x.bw=v; else delete x.bw;
          } else if(x.k==='rect'){
            if(!x.color||x.color==='none') x.color='@line';
            if(v>1) x.sw=v; else delete x.sw;
          }
        });
        sync();
      });
      bb.appendChild(row);
      sync();
      menu.appendChild(bb);
      return;
    }
    if(mode!=='fill'&&mode!=='paint') return;
    /* One opacity section, a row each. Two sections, each a heading over a
       slider, made the Fill tab taller than the window, so it scrolled,
       and the scroll bar's width pushed the colour grid wider than the
       menu. */
    if(['text','cell','rect'].indexOf(a.k)<0) return;
    var ob=document.createElement('div');ob.className='bx-block bx-opblock';
    var hd=document.createElement('div');hd.className='hd-lab sw-sec';
    hd.textContent='Opacity';ob.appendChild(hd);
    if(!cpNext) blendPick(hd);
    opacityBlock(ob,a,'Background opacity','bgop',
      'How see-through the background is',
      ['text','cell','rect'],'Background');
    opacityBlock(ob,a,'Opacity of the whole object','op',
      'How see-through the whole object is',
      ['text','cell','rect'],'Whole object');
    menu.appendChild(ob);
  }
  /* ---- Live preview ----
     Pointing at a colour or a drawn option shows it on the page, and
     leaving draws the page as it is. The selected objects wear it only
     while they are drawn: they are as they were before anything else can
     run. So a key that moves one, a save or Undo while the pointer rests
     on a swatch never meets a colour nobody chose. ---- */
  var pvOn=false;   /* a preview is on the page */
  /* a copy that shares its strings: a picture's are megabytes */
  function pvCopy(v){
    if(!v||typeof v!=='object') return v;
    if(Array.isArray(v)) return v.map(pvCopy);
    var o={};
    Object.keys(v).forEach(function(k){o[k]=pvCopy(v[k]);});
    return o;
  }
  function pvAnnot(){
    var s=pres.slides[cur];
    return (s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
  }
  function pvRender(){
    var s=pres.slides[cur];
    var l=stage.querySelector('.annot-layer');
    if(!l||!s) return;
    renderAnnots(l,s);
    /* paintSel + showFmt, not selectAnnot. selectAnnot with no additive
       flag does `selSet=groupMembers(s,idx)`, which is [idx] for anything
       ungrouped, so merely hovering a swatch would collapse a
       multi-selection to one item. This is the pair fmtApply uses on its
       own targets.length>1 branch. */
    paintSel(l);
    showFmt();
  }
  /* `a` holds what `o` holds, in the same order */
  function pvPut(a,o){
    Object.keys(a).forEach(function(k){delete a[k];});
    Object.assign(a,o);
  }
  /* `fits`: the objects it is about, where that is not all of them */
  function pvShow(mut,fits){
    /* a highlighted run inside a text box is recoloured through the
       selection, which a hover must not disturb */
    if(!pvAnnot()||activeTextEditable()) return;
    var an=pres.slides[cur].annots;
    var on=selIdxs().map(function(i){return an[i];})
      .filter(function(a){return a&&(!fits||fits(a));});
    if(!on.length) return;
    var was=on.map(function(a){
      var o=Object.assign({},a);
      pvPut(a,pvCopy(a));
      return [a,o];});
    pvOn=true;
    try{
      on.forEach(function(a){mut(a);});
      pvRender();
    }finally{was.forEach(function(p){pvPut(p[0],p[1]);});}
  }
  /* silent=true when a real apply follows at once, which draws the page */
  function pvEnd(silent){
    pvLiveOff();
    if(!pvOn) return;
    pvOn=false;
    if(!silent) pvRender();
  }
  /* ---- The preview in a box being typed in ----
     pvShow draws the box again, and a redraw shuts it and loses the
     selection, so it stands down for an open box. Here nothing is drawn
     and nothing in the deck changes: a class goes on the live element and
     the colour in --pv.
     * pv-run-c, pv-run-b: ::selection wears the colour on the highlighted
       words, in place of the blue. ::highlight() does the same for a range
       with no selection, which is what is left once the Hex box has taken
       the focus and closed the box. Both are in deck.css.
     * pv-box: a caret and nothing highlighted, where a click colours the
       box's own words.
     * pv-fill: the Box style menu, on the box round the caret. */
  var pvLive=null;
  function pvLiveOff(){
    if(!pvLive) return;
    pvLive.el.classList.remove(pvLive.cls);
    pvLive.el.style.removeProperty('--pv');
    var off=pvLive.cls;
    pvLive=null;
    if(off==='pv-board') sbPvOff();   /* a board's ground */
    if(window.CSS&&CSS.highlights){
      CSS.highlights.delete('jv-pv-c');CSS.highlights.delete('jv-pv-b');}
  }
  function pvLiveOn(el,cls,col,range,name){
    pvLiveOff();
    el.style.setProperty('--pv',col);
    el.classList.add(cls);
    pvLive={el:el,cls:cls};
    if(range&&window.Highlight&&window.CSS&&CSS.highlights)
      CSS.highlights.set(name,new window.Highlight(range));
  }
  /* the highlighted words, live, or as the colour menu kept them. A caret it
     kept is none: in a box the preview is the box's (a click colours all of
     it), and in a logbook there is nothing to show. */
  function pvHighlighted(){
    var el=activeTextEditable();
    if(el&&selectionInside(el))
      return {el:el,r:window.getSelection().getRangeAt(0).cloneRange()};
    var nt=cpRunEl(),r=nt?runRange(nt,cpKeep.o):null;
    return r&&(!r.collapsed||edIsPage(nt))?{el:nt,r:r}:null;
  }
  /* what a swatch under the pointer would do. One door for every swatch:
     the menu, the row on the ribbon, the mini toolbar and the picker. */
  function pvColour(target,c){
    pvEnd(true);
    if(cpNext) return;   /* the next code box is not on the slide */
    var ed=activeTextEditable(),v=tokVal(c)||c;
    if(target==='highlight'){pvMark(c==='none'?'':v);return;}
    if(target==='text'){
      var w=pvHighlighted();
      if(w){pvLiveOn(w.el,'pv-run-c',v,w.r,'jv-pv-c');return;}
      if(ed){pvLiveOn(ed,'pv-box',v);return;}
    } else if(target==='fill'&&ed){
      var it=ed.closest('.an-item');
      if(it) pvLiveOn(it,'pv-fill',c==='none'?'transparent':v);
      return;
    }
    if(target==='for'){
      /* a field that is not an object's (the page's colour) says how it
         previews */
      if(cpFor){if(cpFor.pv) cpFor.pv(c); else pvShow(cpFor.mut(c));}
      return;
    }
    pvShow(target==='text'?textMut(c)
      :boxesOnly(target==='border'?borderMut(c):fillMut(c)));
  }
  /* the marker under the pointer, on the words a click would mark: the
     highlighted ones, or every word of a box that is only selected */
  function pvMark(col){
    pvEnd(true);
    if(!col) return;
    var w=pvHighlighted();
    if(!w){
      var l=stage.querySelector('.annot-layer');
      var nt=(!activeTextEditable()&&typeof selAnnot==='number'&&l)
        ?l.querySelector('.an-item[data-idx="'+selAnnot+'"] .an-tx'):null;
      if(!nt) return;
      var r=document.createRange();r.selectNodeContents(nt);
      w={el:nt,r:r};
    }
    pvLiveOn(w.el,'pv-run-b',col,w.r,'jv-pv-b');
  }
  /* the recent-colour chips, rebuilt from the picker's history each time
     a colour menu opens */
  function renderSwRecents(menu){
    var box=menu.querySelector('.sw-recrow');
    if(!box) return;
    var rec=colsOnce(recentColors()).slice(0,7);
    box.innerHTML='';
    box.hidden=!rec.length;
    if(!rec.length) return;
    var lab=document.createElement('span');
    lab.className='fmt-lab';lab.textContent='Recently used';
    lab.title='Colours you used recently';
    box.appendChild(lab);
    rec.forEach(function(str){
      var b=document.createElement('button');
      b.type='button';b.className='sw-rc';b.title=colorLabel(str);
      b.style.background=tokVal(str);
      b.dataset.c=str;
      box.appendChild(b);
    });
  }
  var cpDoors={};
  [['#fmt-txcol-btn','#fmt-txcol-menu','text'],
   ['#fmt-fillcol-btn','#fmt-fillcol-menu','fill']].forEach(function(pair){
    var btn=$(pair[0]),menu=$(pair[1]),target=pair[2];
    if(!btn||!menu) return;
    var mode=target;
    /* Keep the caret. Opening the menu must not blur the text box, or the
       picker inside it could only colour the whole box. */
    btn.addEventListener('mousedown',function(e){
      if(activeTextEditable()) e.preventDefault();});
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(!menu.hidden){overlayHide(menu);pvEnd(false);return;}
      open(btn);
    });
    /* from whichever button opened it (the mini toolbar has one, and a
       shape's Fill, whose own `btn` is hidden), and drawn again in the
       same place, by a tab (drawMode) or while a gradient is being edited
       (redraw). `lastPlace`: what the mini toolbar does to it after that,
       to put it beside the bar. */
    var lastAnchor=null,lastPlace=null;
    function putMenu(){
      floatMenu(lastAnchor||btn,menu);
      if(lastPlace) lastPlace(menu);
    }
    cpDoors[target]={menu:menu,open:open,redraw:redraw};
    /* a menu drawn again under a pointer that has not moved does
       not preview what the new layout put under it: the first colour
       picked brings the Recently used row in above the swatches, and the
       pointer, still on the swatch it pressed, was then over a deck
       colour -- which the stop wore, as a preview, till the pointer moved */
    var ptNow=null,ptStill=null;
    menu.addEventListener('mousemove',function(e){ptNow=[e.clientX,e.clientY];});
    menu.addEventListener('mouseover',function(e){
      if(!ptStill) return;
      if(e.clientX===ptStill[0]&&e.clientY===ptStill[1]){e.stopPropagation();return;}
      ptStill=null;
    },true);
    /* the menu drawn again for the selection as it is now, kept
       open, at the same scroll, and the focus on `focusSel` -- else where
       it was */
    function redraw(focusSel){
      var st=menu.scrollTop,ae=document.activeElement;
      var had=!!menu.querySelector('#fmt-grad-block');
      ptStill=ptNow;
      drawMode(cpNext?cpNext.a:annotByIdx(pres.slides[cur],selAnnot));
      menu.scrollTop=st;
      /* a gradient just made shows its stops. The block
         comes in at the top of the menu, and focusing the chip that made
         the gradient (low in the menu) scrolled the block out of sight:
         so the focus never scrolls (the scroll is kept, and what has the
         focus was under the pointer or the keys), and a block that was
         not there before is brought into view. (A chip's own redraw can
         come second, after the one the rows' sync makes as the gradient
         arrives: the scroll that one set is the scroll kept.) */
      var nb=had?null:menu.querySelector('#fmt-grad-block');
      var f=focusSel?menu.querySelector(focusSel):null;
      if(f) f.focus({preventScroll:true});
      else if(ae&&ae!==document.activeElement&&ae.isConnected
        &&menu.contains(ae)) ae.focus({preventScroll:true});
      if(nb){
        var dy=nb.getBoundingClientRect().top-menu.getBoundingClientRect().top;
        if(dy<0) menu.scrollTop=Math.max(0,menu.scrollTop+dy-6);
      }
    }
    function modesFor(a){
      if(target==='fill'&&a&&a.k==='code')
        return [['fill','Background'],['border','Border']];
      /* (and words of an editor's own, a note's: no box of the slide is
         selected for them) */
      if(target==='text'&&((a&&a.k==='text')||txOwnA(activeTextEditable())))
        return [['text','Text'],['highlight','Highlight']];
      /* a tab of its own, so that Fill is no taller */
      if(target==='fill'&&a&&(a.k==='text'||a.k==='rect'))
        return [['fill','Fill'],['border','Border']].concat(
          !cpNext&&(isShp(a)?gradDrawn(a):true)?[['paint','Picture or pattern']]:[]);
      return [[target,target==='text'?'Colour':'Fill']];
    }
    function modeTabs(a){
      var old=menu.querySelector('.sw-targets');if(old) old.remove();
      /* one target is no choice: no tab row, the heading names it */
      if(modesFor(a).length<2) return;
      var tabs=document.createElement('div');
      tabs.className='sw-targets'+(modesFor(a).length>2?' is-3':'');
      tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label',
        target==='text'?'Colour the text or its highlight'
          :'Colour the fill or border');
      modesFor(a).forEach(function(o){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn sw-target';b.textContent=o[1];
        b.setAttribute('role','tab');
        b.setAttribute('aria-selected',String(mode===o[0]));
        b.classList.toggle('on',mode===o[0]);
        b.addEventListener('mousedown',function(e){
          if(activeTextEditable()) e.preventDefault();});
        b.addEventListener('click',function(e){
          e.stopPropagation();mode=o[0];drawMode(a);});
        tabs.appendChild(b);
      });
      menu.insertBefore(tabs,menu.firstChild);
    }
    function drawMode(a){
      var modes=modesFor(a);
      if(!modes.some(function(o){return o[0]===mode;})) mode=modes[0][0];
      menu.dataset.colorTarget=mode==='paint'?'fill':mode;
      menu.classList.toggle('is-paint',mode==='paint');
      modeTabs(a);
      var hd=$(target==='text'?'#fmt-txcol-head':'#fmt-fill-head');
      var code=!!a&&a.k==='code';
      /* with a gradient, the colours colour the selected stop */
      var gp=mode==='fill'?gradPrimary():null;
      if(hd) hd.textContent=mode==='highlight'?'Highlight colour'
        :mode==='border'?'Border colour'
        :gp?'Colour of gradient stop '+(gradSelIdx(gp)+1)
        :mode==='fill'?(code?'Background colour':'Fill colour')
        /* the words the Colour button wears for this object */
        :(a&&a.k==='rect')?((typeof lineIcon==='function'&&lineIcon(a.shape))
          ?'Icon colour':'Border colour')
        :(a&&(a.k==='arrow'||a.k==='draw'))?'Line colour':'Text colour';
      var no=menu.querySelector('.sw.trans');
      if(no){
        no.hidden=(mode==='text');
        no.dataset.c='none';
        no.title=mode==='highlight'?'No highlight'
          :mode==='border'?'No border'
          :gp?'Transparent':'No fill';
        no.setAttribute('aria-label',no.title);
      }
      $$('.bx-block,.hl-block',menu).forEach(function(o){o.remove();});
      renderSwRecents(menu);
      cpMountInline(menu,mode==='paint'?'fill':mode);
      if(mode==='text'&&a&&a.k==='text')
        opacityBlock(menu,a,'Text opacity','txop',
          'How see-through the words are',['text']);
      if(target==='fill'){
        boxStyleBlocks(menu,mode);
        /* Fill style (none, tint, solid, the gradients and a gradient's
           stops) sits under the colours, over Any other fill. With the deck
           colours' shades the menu would run past a 750 px window and the
           gradients would be under its fold. The picker follows, and still
           colours the selected stop. */
        var fsb=menu.querySelector('.bx-block .fill-chip');
        fsb=fsb&&fsb.closest('.bx-block');
        if(fsb&&cpEl&&cpEl.parentNode===menu) menu.insertBefore(fsb,cpEl);
      }
      putMenu();
    }
    function open(anchor,opt){
      /* Code > Style's buttons say which tab, and with no code box
         selected whose style it is (cpNext) */
      cpNext=(opt&&opt.put)?{a:opt.a,put:opt.put}:null;
      if(opt&&opt.mode) mode=opt.mode;
      /* Text colour opens on the words' colour: a Highlight used before
         is not where the next pick lands */
      else if(target==='text') mode='text';
      else if(target==='fill'&&!cpNext){
        /* open on the tab of the fill the object has */
        var ps=pres.slides[cur],pa=ps&&annotByIdx(ps,selAnnot);
        if(fpOf(pa)) mode='paint'; else if(mode==='paint') mode='fill';
      }
      lastAnchor=anchor;lastPlace=(opt&&opt.place)||null;
      /* Delete and the arrows on a focused chip or swatch
         stop at the Fill menu whatever is selected -- not only once a
         gradient's rows, whose sliders install the guard, were built in it */
      if(target==='fill') fxKeyGuard(menu);
      var hs=pres.slides[cur],ha=cpNext?cpNext.a:(hs&&annotByIdx(hs,selAnnot));
      drawMode(ha);
      overlayShow(anchor,menu);    /* on the overlay stack */
      putMenu();
    }
    /* Capture phase: any click inside the menu ends the hover preview
       before a swatch's own apply handler runs, or the end of it would be
       a second drawing of what was applied */
    menu.addEventListener('click',function(){pvEnd(false);},true);
    menu.addEventListener('click',function(e){
      var rc=e.target.closest&&e.target.closest('.sw-rc');
      if(rc) applyColourTarget(mode,rc.dataset.c);
      var sw=e.target.closest&&e.target.closest('.sw');
      /* every chip in here is a colour; a gradient's stop takes the colour
         and the menu stays open for the next stop */
      if(rc||sw){
        /* (a recent colour's chip is made again by the redraw: the focus
           goes to the new one, or it fell to the page, where the next
           arrow moved the shape) */
        if(mode==='fill'&&gradPrimary())
          cpDoors.fill.redraw(rc?'.sw-rc[data-c="'+CSS.escape(rc.dataset.c)+'"]':null);
        else overlayHide(menu);
      }
      else cpPreview();       /* the capture above took it off */
    });
    menu.addEventListener('mouseover',function(e){
      var sw=e.target.closest&&e.target.closest('.sw,.sw-rc');
      if(!sw||sw.classList.contains('sw-custom')) return;
      var c=sw.dataset.c; if(c==null) return;
      if(mode==='highlight') pvMark(c==='none'?'':c);
      else pvColour(mode,c);
    });
    /* the colour being picked stays on the page with the pointer off the
       menu, which is where you look to judge it */
    menu.addEventListener('mouseleave',function(){pvEnd(false);cpPreview();});
    /* however the menu is closed, the hover preview is put back and the
       picker goes home, so the other menu can borrow it */
    new MutationObserver(function(){
      if(menu.hidden){pvEnd(false);cpUnmount();if(target==='fill') cpNext=null;}})
      .observe(menu,{attributes:true,attributeFilter:['hidden']});
  });
  $$('#et-fmt .sw:not(.swbg):not(.sw-custom)').forEach(function(sw){
    sw.addEventListener('mousedown',function(e){
      /* keep the caret/selection in the text box so we can recolour just
         the highlighted run instead of the whole box */
      if(activeTextEditable()) e.preventDefault();
    });
    sw.addEventListener('click',function(){
      var m=sw.closest('.sw-menu');
      applyColourTarget((m&&m.dataset.colorTarget)||'text',sw.dataset.c);
    });
  });
  function onFmt(id,fn){
    var b=$(id);
    if(b) b.addEventListener('click',function(){fmtApply(fn);});
  }
  /* (a cell's words are a multiple of its own type, with no points to
     read: that is what ts is) */
  function fmtStepSize(a,dir){
    if(a.k==='cell') a.ts=Math.max(0.5,Math.min(3,
      Math.round((a.ts||1)*(dir>0?1.15:1/1.15)*100)/100));
    else if(wordsTake(a,'size')) a.size=sizeClamp(ptSize(ptStep(
      sizePt(a.k==='code'?cbSize(a):a.size||(a.k==='table'?2.2:2.6)),dir)));
  }
  /* With words highlighted in the box being typed in, A- and A+ (and
     Ctrl+Shift+< / >) size those words, as the mini bar's do; otherwise
     the box. The press keeps the caret in the words. */
  [['#fmt-smaller',-1],['#fmt-bigger',1]].forEach(function(p){
    var b=$(p[0]); if(!b) return;
    b.addEventListener('mousedown',function(e){
      if(activeTextEditable()) e.preventDefault();});
    b.addEventListener('click',function(){
      /* a logbook's caret sizes its word (20 lbCaretWord) */
      if(lbCaretWord(true)==='none'){
        lbNextSet('size',sizePt(sizeClamp(ptSize(ptStep(selRunPt(),p[1])))));
        return;
      }
      if(wordsHeld()){
        var now=selRunPt();
        if(now>0&&sizeSelection(ptStep(now,p[1]),p[1])){
          if(typeof showFmt==='function') showFmt();
          return;
        }
      }
      var go=function(){fmtApply(function(a){fmtStepSize(a,p[1]);});};
      /* a logbook's caret stays where it was over the redraw (57h) */
      if(typeof isLogbook==='function'&&isLogbook()
         &&typeof lbKeeping==='function') lbKeeping(go);
      else go();
    });
  });
  /* ---- Line style, weight, arrow ends and route ----
     These four show the option instead of naming it. Each row draws the
     real thing (the same dash array the renderer uses, the same head path,
     the same relative weight) and keeps its name in the tooltip. A
     preview is the thing itself, where a word or a glyph has to be
     decoded. The buttons that open these menus stay worded. ---- */
  var SVG_=function(t){return document.createElementNS(SVGNS,t);};
  function svgBox(cls,vb,w,h){
    var s=SVG_('svg');
    s.setAttribute('class',cls);s.setAttribute('viewBox',vb);
    s.setAttribute('width',w);s.setAttribute('height',h);
    return s;
  }
  function strokeLine(x1,y1,x2,y2,w,dash){
    var l=SVG_('line');
    l.setAttribute('x1',x1);l.setAttribute('y1',y1);
    l.setAttribute('x2',x2);l.setAttribute('y2',y2);
    l.setAttribute('stroke','currentColor');
    l.setAttribute('stroke-width',w);
    l.setAttribute('stroke-linecap','round');
    if(dash) l.setAttribute('stroke-dasharray',dash);
    return l;
  }
  /* a 110x16 rule in the real dash array, so "dash-dot" is a dash and a
     dot rather than a hyphenated word */
  function styleIcon(id){
    var s=svgBox('ln-prev','0 0 110 16',110,16);
    s.appendChild(strokeLine(3,8,107,8,2.4,LINE_DASH[id]||''));
    return s;
  }
  /* ---- Weight, in printed points, the way Word lists it. The ladder is
     Word's own; what a point costs in stored units depends on the page,
     because weight here is page-relative like everything else, so the
     conversion happens at pick time against the page you are on. ---- */
  var SW_PT=[0.25,0.5,0.75,1,1.5,2.25,3,4.5,6];
  var PT_MM=2.834645;
  function ptToSw(pt,pg){
    pg=pg||pageOf();
    return pt/PT_MM*SW_REF_H/(pg.mm[1]||191);
  }
  function swPt(a,pg){return swMm(a,pg)*PT_MM;}
  /* as a thickness box shows it: the quarter point it is within a hair of
     (3 px on a 720 page is 2.256 pt), else to two places */
  function swShow(pt){
    var q=Math.round(pt*4)/4;
    return Math.abs(q-pt)<0.02&&q>0?q:Math.round(pt*100)/100;
  }
  /* the next half point up or down */
  function swStep(pt,dir){
    var n=dir>0?Math.floor(pt*2+1e-6)/2+0.5:Math.ceil(pt*2-1e-6)/2-0.5;
    return Math.max(0.25,Math.min(72,n));
  }
  /* ---- Text size in points ----
     a.size is a percent of the page's height, so type grows with the
     page; a point is a point. A fixed factor (size x 5.4, a 7.5-inch
     slide's 540 pt) is right only on 16:9 and 4:3, so the conversion is
     one pair, in both directions, against the page you are on. The .pptx
     export writes the true size (pptx.js: sizePct/100 x the page's height
     in points). The size box, the specimens, the tooltips and every "at
     about N pt" use this pair. */
  function pagePt(pg){
    pg=pg||pageOf();
    return (pg.mm[1]||191)/25.4*72;
  }
  function sizePt(size,pg){return (+size||0)/100*pagePt(pg);}
  function ptSize(pt,pg){return (+pt||0)/pagePt(pg)*100;}
  /* The smallest and largest text, in points on this page. A fixed floor
     of 1.2% of the page's height would be 29 pt on an A1 poster, so the
     limits are in points: the smallest step at the bottom, and 240 pt or
     44% of the page at the top. Every stepper and typed size takes these
     two. */
  function sizeMin(pg){return ptSize(0.2,pg);}
  function sizeMax(pg){return Math.max(ptSize(240,pg),44);}
  function sizeClamp(v,pg){return Math.max(sizeMin(pg),Math.min(sizeMax(pg),v));}
  /* A- and A+ step in round points. Each size has a next one up and down:
     steps of 1 from 5 to 50, 0.5 from 2 to 5, 0.2 below 2, and 2 above
     50. A size typed between two steps goes to the nearer step, and a
     boundary takes the step on the side being moved to: 5 goes up to 6
     and down to 4.5. Sizes are read as the size box shows them first
     (ptShow), or a size stored a rounding under 12, or 37.8 shown as 38,
     would go up to the size already on show and a press would change
     nothing. */
  function ptStep(pt,dir){
    var at=ptShow(pt);
    var s=dir>0?(at<2?0.2:at<5?0.5:at<50?1:2)
      :(at<=2?0.2:at<=5?0.5:at<=50?1:2);
    var n=dir>0?Math.floor(at/s+1e-6)+1:Math.ceil(at/s-1e-6)-1;
    return Math.round(Math.max(0.2,n*s)*10)/10;
  }
  /* What a size box shows: whole and half points, as sizes are given, and
     tenths under 5 pt, where the steps are. A size is kept as a share of
     the page's height, which is rarely either: a theme's 7% of a slide is
     37.8 pt, and reads 38. */
  function ptShow(pt){
    var t=Math.round(pt*10)/10;
    return t<5?t:Math.round(pt*2)/2;
  }
  function ptLabel(pt){return String(pt).replace(/\.?0+$/,'')+' pt';}
  function weightIcon(pt){
    var s=svgBox('ln-prev','0 0 110 16',110,16);
    s.appendChild(strokeLine(3,8,107,8,Math.max(0.8,pt*1.6),''));
    return s;
  }
  /* a stub of line carrying the real head path, pointing the way that end
     points, so Start and End are told apart by looking */
  function headIcon(id,atStart){
    var s=svgBox('hd-ico','0 0 32 16',32,16);
    var h=HEAD_BY[id];
    s.appendChild(strokeLine(atStart?11:2,8,atStart?30:21,8,1.8,''));
    if(h&&h.path){
      var g=SVG_('g');
      g.setAttribute('transform',atStart
        ?'translate(12,3) scale(-1,1)':'translate(20,3)');
      var p=SVG_('path');
      p.setAttribute('d',h.path);
      if(h.open){
        p.setAttribute('fill','none');
        p.setAttribute('stroke','currentColor');
        p.setAttribute('stroke-width','1.8');
      } else p.setAttribute('fill','currentColor');
      g.appendChild(p);s.appendChild(g);
    }
    return s;
  }
  /* the same triangle at each size, so "Small" and "Huge" are a
     comparison rather than two adjectives */
  function headSizeIcon(z){
    var s=svgBox('hd-ico','0 0 32 16',32,16);
    s.appendChild(strokeLine(2,8,20,8,1.8,''));
    var k=(HEADSZ_BY[z]||HEADSZ_BY.md).mul/6.5;
    var g=SVG_('g');
    g.setAttribute('transform','translate(20,8) scale('+k+') translate(0,-5)');
    var p=SVG_('path');
    p.setAttribute('d',HEAD_BY.triangle.path);
    p.setAttribute('fill','currentColor');
    g.appendChild(p);s.appendChild(g);
    return s;
  }
  /* the routes, drawn. "Curved the other way" was a sentence you had to
     mirror in your head; this is two pictures side by side. */
  var ROUTES=[
    {id:'straight',label:'Straight',d:'M4 24 L28 8'},
    {id:'curve',label:'Curved one way',d:'M4 24 Q4 8 28 8'},
    {id:'curve-',label:'Curved the other way',d:'M4 24 Q28 24 28 8'},
    {id:'h',label:'Elbow, across then down',d:'M4 8 L28 8 L28 24'},
    {id:'v',label:'Elbow, down then across',d:'M4 8 L4 24 L28 24'}];
  function routeIcon(d){
    var s=svgBox('bd-ico','0 0 32 32',32,32);
    var p=SVG_('path');
    p.setAttribute('d',d);p.setAttribute('fill','none');
    p.setAttribute('stroke','currentColor');
    p.setAttribute('stroke-width','2');
    p.setAttribute('stroke-linecap','round');
    p.setAttribute('stroke-linejoin','round');
    s.appendChild(p);
    return s;
  }
  /* one drawn, wordless-on-screen, fully-named-in-the-tooltip option */
  function drawnOpt(menu,btn,title,node,key,onPick){
    var o=document.createElement('button');
    o.className='sh-opt';o.title=title;
    o.setAttribute('aria-label',title);
    o.setAttribute('aria-pressed','false');
    o.dataset.optKey=key;
    o.appendChild(node);
    /* Pointing shows it on the selection; leaving, or the menu closing,
       shows what is there. A click keeps it. */
    o.addEventListener('mouseenter',function(){
      if(o.disabled) return;
      fmtPreview=true;
      try{onPick();}finally{fmtPreview=false;}
    });
    o.addEventListener('mouseleave',function(){pvEnd(false);});
    if(!menu._pvWatch&&window.MutationObserver){
      menu._pvWatch=new MutationObserver(function(){
        if(menu.hidden) pvEnd(false);});
      menu._pvWatch.observe(menu,{attributes:true,attributeFilter:['hidden']});
    }
    o.addEventListener('click',function(e){
      e.stopPropagation();pvEnd(true);onPick();
      overlayHide(menu);   /* through the overlay stack, so no dead entry is left on it */
    });
    menu.appendChild(o);
    return o;
  }
  function menuHead(menu,text){
    var h=document.createElement('div');
    h.className='hd-lab';h.textContent=text;menu.appendChild(h);
    /* a heading that is a file's name, in quotes, keeps the name as typed
       (headings are otherwise given a capital first letter) */
    if(/^“/.test(text)) h.classList.add('fdp-mh');
    return h;
  }
  /* a thin line between two groups of a menu's rows */
  function menuLine(menu){
    /* (one line between two groups, however many between them are empty) */
    var was=menu.lastElementChild;
    if(was&&was.classList.contains('cm-line')) return was;
    var d=document.createElement('div');
    d.className='cm-line';d.setAttribute('role','separator');
    menu.appendChild(d);
    return d;
  }
  function menuRow(menu,cls){
    var r=document.createElement('div');
    r.className='hd-row'+(cls?' '+cls:'');menu.appendChild(r);
    return r;
  }
  (function buildLineMenus(){
    var st=wireMenuToggle('fmt-stylewrap','fmt-style','fmt-style-menu');
    if(st) LINE_STYLES.forEach(function(s){
      drawnOpt(st.menu,st.btn,s.label,styleIcon(s.id),'ls:'+s.id,
        function(){fmtApplyTo('#fmt-stylewrap',function(a){
          shpLineSet(a,'style',s.id);});});
    });
    var sw=wireMenuToggle('fmt-swwrap','fmt-sw','fmt-sw-menu');
    if(sw) SW_PT.forEach(function(pt){
      var o=drawnOpt(sw.menu,sw.btn,ptLabel(pt)+' thick when printed',weightIcon(pt),'sw:'+pt,
        function(){fmtApplyTo('#fmt-swwrap',function(a){
          shpLineSet(a,'sw',ptToSw(pt));});});
      var v=document.createElement('span');
      v.className='sw-val';v.textContent=ptLabel(pt);
      o.appendChild(v);
    });
    /* Start, end and arrow size are three separate menus. One window held
       them all and covered the arrow being changed, so pointing at an
       option showed nothing. Each is a short strip under its button. */
    var tl=wireMenuToggle('fmt-tailwrap','fmt-tail','fmt-tail-menu');
    if(tl) HEADS.forEach(function(h){
      drawnOpt(tl.menu,tl.btn,h.label,headIcon(h.id,true),'s:'+h.id,
        function(){fmtApplyTo('#fmt-tailwrap',function(a){a.tail=h.id;});});
    });
    var hd=wireMenuToggle('fmt-headwrap','fmt-head','fmt-head-menu');
    if(hd) HEADS.forEach(function(h){
      drawnOpt(hd.menu,hd.btn,h.label,headIcon(h.id,false),'e:'+h.id,
        function(){fmtApplyTo('#fmt-headwrap',function(a){
          a.head=h.id;delete a.nohead;});});
    });
    var hz=wireMenuToggle('fmt-hszwrap','fmt-hsz','fmt-hsz-menu');
    if(hz) HEAD_SIZES.forEach(function(z){
      drawnOpt(hz.menu,hz.btn,z.label,headSizeIcon(z.id),'z:'+z.id,
        function(){fmtApplyTo('#fmt-hszwrap',function(a){
          a.hsz=z.id;delete a.hmul;});});
    });
    /* Change shape: the same shapes the Insert menu offers, drawn by the
       same shapeIcon. About a hundred and fifty of them, in groups with a
       box to find one, are made when the menu is first opened (before the
       toggle beside it shows and places it). */
    var spb=$('#fmt-shape'),spm=$('#fmt-shape-menu');
    if(spb&&spm) spb.addEventListener('click',function(){
      shpGalleryFill(spm,spb);
      syncLineMenus(annotByIdx(pres.slides[cur],selAnnot));
    });
    wireMenuToggle('fmt-shapewrap','fmt-shape','fmt-shape-menu');
    var bd=wireMenuToggle('fmt-bendwrap','fmt-bend','fmt-bend-menu');
    if(bd) ROUTES.forEach(function(r){
      drawnOpt(bd.menu,bd.btn,r.label,routeIcon(r.d),'bd:'+r.id,
        function(){fmtApplyTo('#fmt-bendwrap',function(a){
          if(r.id==='straight'){delete a.bend;delete a.curve;}
          else if(r.id==='curve'){delete a.bend;a.curve=14;}
          else if(r.id==='curve-'){delete a.bend;a.curve=-14;}
          else {a.bend=r.id;delete a.curve;}
        });});
    });
  })();
  /* A custom weight: Word's ladder stops at 6 pt, and a poster's arrows
     want 8 to 12. It is typed in points at the foot of Weight, wired from
     the boot sequence (99-boot.js); the ladder's nearest rung stays marked
     (syncLineMenus). The - and + are buttons that step half a point,
     because the browser's own arrows step from the box's minimum, 0.1. */
  function weightBoot(){
    var bb=$('#fmt-bendpts');
    if(bb) bb.addEventListener('click',function(e){
      e.stopPropagation();
      if(typeof selAnnot==='number') lineBendToggle(selAnnot);});
    var menu=$('#fmt-sw-menu'); if(!menu||$('#fmt-sw-pt')) return;
    var row=document.createElement('div');row.className='sw-own';
    function set(pt){fmtApplyTo('#fmt-swwrap',function(a){
      shpLineSet(a,'sw',ptToSw(pt));});}
    var inp=optNum(row,'Custom weight','pt','',0.25,72,'any','',set,
      'fmt-sw-pt');
    [['\u2212',-1,'Half a point thinner'],['+',1,'Half a point thicker']]
    .forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn sw-step';b.textContent=p[0];
      b.title=p[2];b.setAttribute('aria-label',p[2]);
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var n=swStep(parseFloat(inp.value)||1,p[1]);
        inp.value=String(n);set(n);
      });
      row.appendChild(b);
    });
    row.addEventListener('click',function(e){e.stopPropagation();});
    menu.appendChild(row);
  }
  /* which option the selection is on. Without it a drawn menu is a set of
     pictures with no answer to "and which one am I?" — the one thing the
     worded lists were no better at, and the reason a cycling Weight
     button felt like guessing. */
  function syncLineMenus(a){
    if(!a) return;
    var cur={};
    cur['ls:'+lineStyle(a)]=1;
    cur['s:'+headStart(a)]=1;
    cur['e:'+headEnd(a)]=1;
    cur['z:'+headSize(a).id]=1;
    cur['bd:'+(a.bend?a.bend:(a.curve>0?'curve'
      :(a.curve<0?'curve-':'straight')))]=1;
    cur['sp:'+shpNow(a.shape)]=1;   /* an older shape is this one */
    /* the nearest rung of the ladder, since a stored weight need not be
       exactly one of them (an older poster, or a page that has changed
       size since) */
    var pt=swPt(a),best=SW_PT[0];
    SW_PT.forEach(function(p){
      if(Math.abs(p-pt)<Math.abs(best-pt)) best=p;});
    cur['sw:'+best]=1;
    /* the typed weight says the exact one, never under the caret */
    var cw=$('#fmt-sw-pt');
    if(cw&&document.activeElement!==cw){
      var cv=String(swShow(pt));
      if(cw.value!==cv) cw.value=cv;
    }
    /* menu by menu: ids inside a selector list lose the browser's id fast
       path, and the list walks the whole page */
    ['fmt-style-menu','fmt-sw-menu','fmt-tail-menu','fmt-head-menu',
     'fmt-hsz-menu','fmt-bend-menu','fmt-shape-menu'].forEach(function(id){
      var m=document.getElementById(id); if(!m) return;
      $$('.sh-opt',m).forEach(function(o){
        o.setAttribute('aria-pressed',cur[o.dataset.optKey]?'true':'false');
      });
    });
    /* each menu button shows what it is set to */
    if(a.k==='arrow'){
      var bb=$('#fmt-bendpts');
      if(bb) bb.setAttribute('aria-pressed',String(lineBendFor===a));
      var rt=a.bend?a.bend:(a.curve>0?'curve':(a.curve<0?'curve-':'straight'));
      lineDoorIc('#fmt-tail','s:'+headStart(a),headIcon(headStart(a),true));
      lineDoorIc('#fmt-head','e:'+headEnd(a),headIcon(headEnd(a),false));
      lineDoorIc('#fmt-hsz','z:'+headSize(a).id,headSizeIcon(headSize(a).id));
      ROUTES.forEach(function(r){
        if(r.id===rt) lineDoorIc('#fmt-bend','bd:'+rt,routeIcon(r.d));});
    }
  }
  /* the one line showing its bend points (20-notes-and-tables.js) */
  var lineBendFor=null;
  function lineBendToggle(i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!a||a.k!=='arrow') return;
    lineBendFor=lineBendFor===a?null:a;
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,i);}
    if(lineBendFor) toast('Drag a point to bend the line. Alt+click removes it');
  }
  function lineDoorIc(id,key,node){
    var b=$(id),ic=b&&b.querySelector('.ln-ic');
    if(!ic||ic.dataset.k===key) return;
    ic.dataset.k=key;ic.innerHTML='';ic.appendChild(node);
  }
  /* ---- The fill panel ----
     A panel you pick from by looking. Every chip is drawn with the
     shape's own colours, so the preview is the answer rather than an
     illustration of one. The panel also holds the fill colour swatches,
     so a shape has exactly one Fill control with everything in it. */
  /* Named as drawn. The canvas runs the first stop from the top at 90
     (y points down, as on the screen and in PowerPoint), so the tooltips
     name the direction of the chip's own picture. */
  var GRAD_DIRS=[
    [0,'Left to right'],[45,'Top-left to bottom-right'],
    [90,'Top to bottom'],[135,'Top-right to bottom-left'],
    [180,'Right to left'],[225,'Bottom-right to top-left'],
    [270,'Bottom to top'],[315,'Bottom-left to top-right']];
  /* Ready-made ramps. Each is a list of stops, so three- and four-colour
     gradients are as ordinary as two-colour ones. */
  var GRAD_PRESETS=[
    ['Fade out',      null, [0,1]],
    ['Fade to dark',  ['#00000000','#000000cc'], null],
    ['Fade to white', ['#ffffff00','#ffffffdd'], null],
    ['Ocean',   ['#39a9c0','#1e6f9e','#123a63'], null],
    ['Sunset',  ['#f0a848','#e5484d','#7a2b6b'], null],
    ['Forest',  ['#8fd694','#41c493','#0f5c46'], null],
    ['Ember',   ['#ffd08a','#ff6b57','#8c1d2f'], null],
    ['Violet',  ['#c3a6ff','#7a52c0','#241a4d'], null],
    ['Steel',   ['#dbe6ee','#8aa0b0','#33424f'], null],
    ['Mono',    ['#ffffff','#9aa7b2','#1b2530'], null],
    ['Warm/cool',['#f0a848','#39a9c0'], null],
    ['Three-tone',['#39a9c0','#f0a848','#e5484d'], null]];
  /* a drawn swatch of a fill, as an inline SVG so it is crisp at any dpi
     and needs no image file */
  function fillSwatch(kind,opt,base){
    var w=34,h=22;
    var paint=tokVal(base)||'#39a9c0';
    var sv=svgBox('fillsw','0 0 '+w+' '+h,w,h);
    var uid='fsw'+(fillSwatch._n=(fillSwatch._n||0)+1);
    var r=SVG_('rect');
    r.setAttribute('x','0.5');r.setAttribute('y','0.5');
    r.setAttribute('width',w-1);r.setAttribute('height',h-1);
    r.setAttribute('rx','3');
    r.setAttribute('stroke','#ffffff30');
    if(kind==='none'){
      r.setAttribute('fill','none');
      sv.appendChild(r);
      /* the universal "nothing here": a diagonal through an empty box */
      var ln=SVG_('line');
      ln.setAttribute('x1','2');ln.setAttribute('y1',h-2);
      ln.setAttribute('x2',w-2);ln.setAttribute('y2','2');
      ln.setAttribute('stroke','#e5484d');ln.setAttribute('stroke-width','1.6');
      sv.appendChild(ln);
      return sv;
    }
    if(kind==='solid'||kind==='tint'){
      r.setAttribute('fill',kind==='tint'
        ?shapeFill(paint,0x2b/255):paint);
      sv.appendChild(r);return sv;
    }
    /* a gradient: build the paint server the same way drawShapeSvg does,
       so what you pick is exactly what you get */
    var defs=SVG_('defs');
    var g=tokenGradient(opt,paint);
    var gel=SVG_(g.type==='radial'?'radialGradient':'linearGradient');
    gel.setAttribute('id',uid);
    /* at the gradient's own centre, and along the line CSS
       draws on a box of this chip's shape. The chip's units are square
       (its viewBox is its own size), so the line is simply at the angle,
       corner to corner -- gradLine is for a viewBox stretched over a box */
    if(g.type==='radial'){
      gel.setAttribute('cx',(g.cx==null?50:g.cx)+'%');
      gel.setAttribute('cy',(g.cy==null?50:g.cy)+'%');
      gel.setAttribute('r','62%');
    } else {
      var ga=(+g.ang||0)*Math.PI/180,gc=Math.cos(ga),gs=Math.sin(ga);
      var gL=(Math.abs(w*gc)+Math.abs(h*gs))/2;
      gel.setAttribute('gradientUnits','userSpaceOnUse');
      gel.setAttribute('x1',String(w/2-gL*gc));
      gel.setAttribute('y1',String(h/2-gL*gs));
      gel.setAttribute('x2',String(w/2+gL*gc));
      gel.setAttribute('y2',String(h/2+gL*gs));
    }
    gradStops(g).forEach(function(st){
      var s2=SVG_('stop');
      s2.setAttribute('offset',st.o==null?0:st.o);
      s2.setAttribute('stop-color',st.c);
      gel.appendChild(s2);
    });
    defs.appendChild(gel);sv.appendChild(defs);
    r.setAttribute('fill','url(#'+uid+')');
    sv.appendChild(r);
    return sv;
  }
  /* evenly spaced stops from a list of colours */
  function stopsFrom(cols){
    var n=cols.length;
    return cols.map(function(c,i){
      return {o:n<2?0:(i/(n-1)),c:c};});
  }
  /* A shape's fill uses the same colour menu as its border. It opens the
     Fill colour menu (recents, standard colours, Any other fill, the eye
     dropper), and what only a shape's fill has (none, tint, solid and the
     gradients) follows in the block boxStyleBlocks adds. */
  var shapeFillBlock=function(){};
  (function(){
    var btn=$('#fmt-fillstyle'),menu=$('#fmt-fillcol-menu');
    if(!btn||!menu) return;
    function curA(){
      var s2=pres.slides[cur];return annotByIdx(s2,selAnnot);
    }
    function baseCol(){
      var a=curA();
      /* a colourless shape's outline is the deck's (defaultLine), and so
         is the colour a fill of it starts from */
      return (a&&(a.fillc||(a.grad&&gradStops(a.grad)[0].c)))
        ||shpLineCol(a);
    }
    /* `keep`: a gradient chip keeps the menu open and is drawn again in
       place, so the stops show at once and the focus stays on the chip
       (found again by data-fk). No fill, Tint and Solid close the menu. */
    function chip(node,label,on,fn,keep,fk){
      var b=document.createElement('button');
      b.className='fill-chip'+(on?' on':'');
      b.type='button';b.title=label;
      b.setAttribute('aria-pressed',on?'true':'false');
      if(fk) b.setAttribute('data-fk',fk);
      b.appendChild(node);
      b.addEventListener('click',function(e){
        e.stopPropagation();fn();
        if(keep&&cpDoors.fill) cpDoors.fill.redraw('.fill-chip[data-fk="'+fk+'"]');
        else overlayHide(menu);});
      return b;
    }
    function rowIn(host,word){
      var h=document.createElement('div');h.className='hd-lab sw-sec';
      h.textContent=word;host.appendChild(h);
      var r=document.createElement('div');r.className='fill-row';
      host.appendChild(r);
      return r;
    }
    shapeFillBlock=function(host){
      var a=curA(); if(!a) return;
      var base=baseCol();
      var bb=document.createElement('div');bb.className='bx-block';
      var r1=rowIn(bb,'Fill style');
      r1.appendChild(chip(fillSwatch('none',null,base),'No fill',
        !a.fill&&!a.grad,function(){
          fmtApplyTo('#fmt-fillwrap',function(x){
            x.fill=0;delete x.fillc;delete x.grad;delete x.fp;});},
        false,'none'));
      r1.appendChild(chip(fillSwatch('tint',null,base),
        'Tint of the outline colour',
        !!a.fill&&!a.grad&&!a.fillc&&!a.fp,function(){
          fmtApplyTo('#fmt-fillwrap',function(x){
            x.fill=1;delete x.fillc;delete x.grad;delete x.fp;});},
        false,'tint'));
      r1.appendChild(chip(fillSwatch('solid',null,base),'Solid '+base,
        !!a.fill&&!a.grad&&!!a.fillc&&!a.fp,function(){
          fmtApplyTo('#fmt-fillwrap',function(x){
            x.fill=1;x.fillc=x.fillc||shpLineCol(x);delete x.grad;delete x.fp;});},
        false,'solid'));
      /* open shapes, glyphs and line icons draw no gradient, so
         they are offered none of these rows. In the menu first: a slider
         row finds its menu as it is built (fxRange) */
      host.appendChild(bb);
      if(gradDrawn(a)) gradRows(bb,a,base);
    };
    /* The gradient rows. Each chip is drawn from the gradient its click
       writes. A direction or From the centre keeps a gradient's stops and
       centre and changes only which way it runs; a ready-made gradient
       keeps the way it runs and its centre and changes only the stops.
       With no gradient they make a two-stop gradient. Under the
       directions are sliders for the Angle of a linear gradient or the
       Centre of a radial one. */
    function gradRows(bb,a,base){
      var g0=a.grad||null;
      var two=[{o:0,c:base},{o:1,c:gradPartner(base)}];
      var cst=g0?gradStops(g0).map(deep):two;
      var lin=!!(g0&&g0.type!=='radial');
      var nAng=g0?(((+g0.ang||0)%360)+360)%360:0;
      function startFrom(x){
        var b2=x.fillc||shpLineCol(x);
        return [{o:0,c:b2},{o:1,c:gradPartner(b2)}];
      }
      var r3=rowIn(bb,'Gradient direction');
      var dirs=[];
      GRAD_DIRS.forEach(function(d){
        var g={type:'linear',ang:d[0],stops:cst};
        var ch=chip(fillSwatch('grad',g,base),d[1],lin&&nAng===d[0],function(){
          fmtApply(function(x){
            if(!gradDrawn(x)) return;
            if(x.grad){
              var gx=deep(x.grad);gx.type='linear';gx.ang=d[0];gradSet(x,gx);
            } else gradSet(x,{type:'linear',ang:d[0],stops:startFrom(x)});});},
          true,'dir-'+d[0]);
        ch._ang=d[0];dirs.push(ch);
        r3.appendChild(ch);
      });
      var gr={type:'radial',cx:g0?g0.cx:null,cy:g0?g0.cy:null,stops:cst};
      var rch=chip(fillSwatch('grad',gr,base),'From the centre',
        !!(g0&&g0.type==='radial'),function(){
          fmtApply(function(x){
            if(!gradDrawn(x)) return;
            if(x.grad){
              var gx=deep(x.grad);gx.type='radial';gradSet(x,gx);
            } else gradSet(x,{type:'radial',stops:startFrom(x)});});},
        true,'radial');
      r3.appendChild(rch);
      /* the pressed chip follows the slider in place: a redraw would take
         the focus off the slider after its first arrow press */
      function dirPress(v){
        var nv=(((+v||0)%360)+360)%360;
        dirs.forEach(function(ch){
          var on=nv===ch._ang;
          ch.classList.toggle('on',on);
          ch.setAttribute('aria-pressed',on?'true':'false');
        });
        rch.classList.remove('on');rch.setAttribute('aria-pressed','false');
      }
      function gradNow(){
        var x=curA();return (x&&x.grad&&gradDrawn(x))?x.grad:null;
      }
      /* after an undo, or any change from outside: the pressed chip follows
         the angle, and a gradient that came or went, or changed its kind,
         draws the rows again (no drag is running then) */
      fxOnSync(r3,function(){
        if(!r3.isConnected||menu.hidden) return;
        var g=gradNow(),l2=!!(g&&g.type!=='radial');
        if(!!g!==!!g0||l2!==lin){
          if(!gradDragging&&!fxDrag&&!fxKey&&cpDoors.fill) cpDoors.fill.redraw();
          return;
        }
        if(l2) dirPress(g.ang);
        else if(g){
          dirs.forEach(function(ch){
            ch.classList.remove('on');ch.setAttribute('aria-pressed','false');});
          rch.classList.add('on');rch.setAttribute('aria-pressed','true');
        }
      });
      function gradPut(fn,commit){
        fmtApply(function(x){
          if(!x.grad||!gradDrawn(x)) return;
          var gx=deep(x.grad);fn(gx);gradSet(x,gx);},!commit);
      }
      if(lin) fxRange(bb,{id:'fmt-grad-ang',label:'Angle',stack:true,
        aria:'Gradient angle',min:0,max:359,step:1,unit:'°',
        words:'degrees',
        tip:'Which way the gradient runs',
        get:function(){var g=gradNow();
          return g?(((+g.ang||0)%360)+360)%360:0;},
        put:function(v,commit){
          gradPut(function(gx){gx.ang=v;},commit);dirPress(v);}});
      else if(g0) [['cx','Centre from left','fmt-grad-cx',
          'Gradient centre from the left',
          'Where the middle of the gradient sits across the shape'],
        ['cy','Centre from top','fmt-grad-cy',
          'Gradient centre from the top',
          'Where the middle of the gradient sits down the shape']
      ].forEach(function(r){
        fxRange(bb,{id:r[2],label:r[1],stack:true,aria:r[3],
          min:0,max:100,step:1,unit:'%',words:'percent',tip:r[4],
          get:function(){var g=gradNow();
            return (g&&g[r[0]]!=null&&isFinite(+g[r[0]]))?+g[r[0]]:50;},
          put:function(v,commit){gradPut(function(gx){
            if(v===50) delete gx[r[0]]; else gx[r[0]]=v;},commit);}});
      });
      var r4=rowIn(bb,'Ready-made gradients');
      GRAD_PRESETS.forEach(function(pr){
        var cols=pr[1]||[base,gradPartner(base)];
        var g2=g0?deep(g0):{type:'linear',ang:270};
        delete g2.a;delete g2.b;
        g2.stops=stopsFrom(cols);
        r4.appendChild(chip(fillSwatch('grad',g2,base),pr[0],false,
          function(){
            fmtApply(function(x){
              if(!gradDrawn(x)) return;
              var cs=pr[1]||[(x.fillc||shpLineCol(x)),
                gradPartner(x.fillc||shpLineCol(x))];
              var gx=x.grad?deep(x.grad):{type:'linear',ang:270};
              gx.stops=stopsFrom(cs);
              gradSet(x,gx);});},
          true,'pre-'+pr[0]));
      });
    }
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(!menu.hidden){overlayHide(menu);pvEnd(false);return;}
      /* the menu's own wrapper is hidden on a shape (its door is Box
         style, a text box's): lent to this door while it is open, and
         cpUnmount sends it home */
      var w2=$('#fmt-fillwrap');
      if(menu.parentNode!==w2){menu._cpHome=menu.parentNode;w2.appendChild(menu);}
      cpDoors.fill.open(btn);
    });
  })();
  /* ---- The gradient's stops, at the top of Fill ----
     A bar painted with the gradient and a handle under it for each stop,
     straight above the colours that colour the selected one: click the
     bar to add a stop, drag a handle to move the stop, Add stop and
     Remove stop, and Position as a slider. The handles are radio buttons,
     so Tab reaches the selected stop and the arrow keys move between
     stops (the deck leaves an <input>'s keys alone). Built by drawMode
     with the menu; after that only painted (paint), never rebuilt under
     the pointer: a dragged handle keeps its node and its pointer capture
     as the stop passes another, and the handles are put back in order
     when the drag ends (reorder). Every gesture is one step for Ctrl+Z.
     The primary alone: with several shapes selected the swatches colour
     the first stop of each. */
  var gradDragging=false;
  function gradStopsBlock(menu){
    var a0=gradPrimary(); if(!a0) return;
    fxKeyGuard(menu);
    var block=document.createElement('div');
    block.className='bx-block grad-block';block.id='fmt-grad-block';
    var hd=document.createElement('div');hd.className='hd-lab sw-sec';
    hd.textContent='Gradient stops';block.appendChild(hd);
    /* in the menu first: the Position row finds its menu as it is built */
    var fh=$('#fmt-fill-head');
    menu.insertBefore(block,(fh&&fh.parentNode===menu)?fh:null);
    if(selSet.length>1){
      var one=document.createElement('div');one.className='grad-one';
      one.textContent='Select a single shape to edit gradient stops';
      block.appendChild(one);
      return;
    }
    var wrap=document.createElement('div');wrap.className='grad-stops';
    wrap.setAttribute('role','radiogroup');
    wrap.setAttribute('aria-label','Gradient stops');
    var bar=document.createElement('div');bar.className='grad-bar';
    wrap.appendChild(bar);block.appendChild(wrap);
    var row=document.createElement('div');row.className='bx-row';
    function btn(id,ic,word){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';b.id=id;
      b.innerHTML=bic(ic)+'<span>'+word+'</span>';
      row.appendChild(b);return b;
    }
    var add=btn('fmt-grad-add','plus','Add stop');
    var del=btn('fmt-grad-del','minus','Remove stop');
    block.appendChild(row);
    var drag=null;
    function radios(){return [].slice.call(wrap.querySelectorAll('.grad-stop'));}
    function clamp01(v){return Math.max(0,Math.min(1,+v||0));}
    /* the offset under the pointer, in whole percent */
    function offsetAt(e){
      var b=bar.getBoundingClientRect();
      return b.width?Math.round(clamp01((e.clientX-b.left)/b.width)*100)/100:null;
    }
    /* the colour the gradient already has at o, between its neighbours */
    function colourAt(st,o){
      var p=null,q=null;
      st.forEach(function(s){
        if(s.o<=o) p=s;
        if(s.o>=o&&!q) q=s;});
      p=p||q;q=q||p;
      return gradLerp(p.c,q.c,q.o>p.o?(o-p.o)/(q.o-p.o):0);
    }
    function again(){
      if(cpDoors.fill)
        cpDoors.fill.redraw('.grad-stop[data-i="'+gradSel.i+'"]');
    }
    /* the model onto the handles and the bar, the nodes kept: the checked
       handle is the selected stop, the others take the remaining stops in
       the order they stand */
    function paint(){
      var a=gradPrimary(); if(!a||!block.isConnected) return;
      var st=gradStops(a.grad),n=st.length,si=gradSelIdx(a),rs=radios();
      if(rs.length!==n) return;
      var on=rs.filter(function(r){return r.checked;})[0];
      if(!on){on=rs[Math.min(si,n-1)];on.checked=true;}
      var rest=[],k,ri=0;
      for(k=0;k<n;k++) if(k!==si) rest.push(k);
      var ord=st.map(function(s,i){return i;}).sort(function(p,q){
        return clamp01(st[p].o)-clamp01(st[q].o)||p-q;});
      var res=tokenGradient(a.grad,strokeCol(a,pres.slides[cur])).stops;
      rs.forEach(function(r){
        var i=r===on?si:rest[ri++],o=clamp01(st[i].o);
        r.dataset.i=String(i);
        r.style.left=(o*100)+'%';
        r.style.setProperty('--c',res[i].c);
        r.setAttribute('aria-label','Stop '+(ord.indexOf(i)+1)+' of '+n
          +', at '+Math.round(o*100)+'%, '+colorLabel(st[i].c));
      });
      bar.style.setProperty('--grad','linear-gradient(90deg, '
        +ord.map(function(i){return res[i].c+' '
          +Math.round(clamp01(st[i].o)*1000)/10+'%';}).join(', ')+')');
      var full=n>=GRAD_MAX,ten='A gradient holds at most ten stops';
      bar.classList.toggle('full',full);
      bar.title=full?ten:'Click the gradient bar to add a stop';
      add.disabled=full;
      add.title=full?ten:'Add a colour after the selected one';
      del.disabled=n<=2;
      del.title=n<=2?'A gradient needs at least two colours'
        :'Remove the selected colour';
      gradSeenNote(a);
    }
    /* the handles back in the stops' order, and the focus kept */
    function reorder(){
      var rs=radios(),f=rs.indexOf(document.activeElement)>=0;
      rs.sort(function(p,q){return (+p.dataset.i)-(+q.dataset.i);})
        .forEach(function(r){wrap.appendChild(r);});
      paint();
      if(f){var c=wrap.querySelector('.grad-stop:checked'); if(c) c.focus();}
    }
    function select(r){
      r.checked=true;
      gradSel={sig:cur+':'+selAnnot,i:+r.dataset.i};
      paint();pos.sync();cpRefill('fill');
    }
    function wire(r){
      r.addEventListener('change',function(){if(r.checked) select(r);});
      r.addEventListener('click',function(e){e.stopPropagation();});
      r.addEventListener('pointerdown',function(e){
        if(e.button!==0) return;
        fxSettle();pvEnd(false);cpArmed=false;
        select(r);
        try{r.setPointerCapture(e.pointerId);}catch(er){}
        drag={x:e.clientX,moved:false};gradDragging=true;
      });
      r.addEventListener('pointermove',function(e){
        if(!drag) return;
        if(!drag.moved&&Math.abs(e.clientX-drag.x)<=2) return;
        var o=offsetAt(e); if(o==null) return;
        drag.moved=true;
        gradEdit(function(st,i){st[i].o=o;},true);
        paint();
      });
      function end(){
        if(!drag) return;
        var mv=drag.moved;drag=null;gradDragging=false;
        if(mv){fmtApply(function(){});reorder();}
      }
      r.addEventListener('pointerup',end);
      r.addEventListener('pointercancel',end);
      r.addEventListener('lostpointercapture',end);
    }
    var st0=gradStops(a0.grad),si0=gradSelIdx(a0);
    st0.map(function(s,i){return i;}).sort(function(p,q){
      return clamp01(st0[p].o)-clamp01(st0[q].o)||p-q;}).forEach(function(i){
      var r=document.createElement('input');
      r.type='radio';r.name='fmt-grad-stop';r.className='grad-stop';
      r.dataset.i=String(i);r.checked=(i===si0);
      wire(r);wrap.appendChild(r);
    });
    /* a press on the bar itself adds a stop there; acted on at the click,
       so the bar drawn again is not under a press still going on */
    bar.addEventListener('pointerdown',function(e){
      if(e.target!==bar) return;
      fxSettle();pvEnd(false);cpArmed=false;
    });
    bar.addEventListener('click',function(e){
      e.stopPropagation();
      var a=gradPrimary(),o=offsetAt(e);
      if(e.target!==bar||!a||o==null||gradStops(a.grad).length>=GRAD_MAX) return;
      gradEdit(function(st){
        var nu={o:o,c:colourAt(st,o)};st.push(nu);return nu;});
      again();
    });
    add.addEventListener('click',function(e){
      e.stopPropagation();
      var a=gradPrimary();
      if(!a||gradStops(a.grad).length>=GRAD_MAX) return;
      gradEdit(function(st,i){
        var j=i<st.length-1?i+1:i-1,p=st[i],q=st[j];
        var nu={o:Math.round((clamp01(p.o)+clamp01(q.o))/2*100)/100,
          c:gradLerp(p.c,q.c,0.5)};
        st.push(nu);return nu;});
      again();
    });
    del.addEventListener('click',function(e){
      e.stopPropagation();
      var a=gradPrimary();
      if(!a||gradStops(a.grad).length<=2) return;
      gradEdit(function(st,i){st.splice(i,1);return st[Math.max(0,i-1)];});
      again();
    });
    var pos=fxRange(block,{id:'fmt-grad-pos',label:'Position',stack:true,
      aria:'Gradient stop position',min:0,max:100,step:1,unit:'%',
      words:'percent',
      tip:'Where this colour sits',
      get:function(){var a=gradPrimary();
        return a?Math.round(clamp01(gradStops(a.grad)[gradSelIdx(a)].o)*100):0;},
      put:function(v,commit){
        gradEdit(function(st,i){st[i].o=v/100;},!commit);
        paint();if(commit) reorder();}});
    /* after an undo, or any change from outside: painted again, or drawn
       again when the number of stops changed (or the gradient went) and
       no handle is being dragged, the focus kept on the selected stop */
    fxOnSync(block,function(){
      if(!block.isConnected||menu.hidden) return;
      var a=gradPrimary();
      /* (an undo that put a moved stop back: the same stop stays selected,
         not whichever stop came to stand at its index) */
      var moved=!!a&&!gradDragging&&gradFind(a);
      if(!a||gradStops(a.grad).length!==radios().length){
        if(gradDragging||!cpDoors.fill) return;
        var had=menu.contains(document.activeElement);
        cpDoors.fill.redraw(had&&a?'.grad-stop:checked':null);
        return;
      }
      paint();
      if(moved){
        reorder();pos.sync();
        if(!pvOn&&cpEl&&menu.contains(cpEl)) cpRefill('fill');
      }
      var n=gradSelIdx(a)+1,fh2=$('#fmt-fill-head'),ch=$('#cp-head');
      if(fh2) fh2.textContent='Colour of gradient stop '+n;
      if(ch&&cpTarget==='fill'&&menu.contains(cpEl))
        ch.textContent='Any other colour for gradient stop '+n;
    });
    paint();
  }
  /* ---- The Paragraph window ----
     Alignment, the list toggles, the whole-box indent, line and paragraph
     spacing, and the curve: every "how the words sit" answer under its
     own heading in one window, built on open so each row shows which
     answer is on. paraApply is the handler for these rows, and the model
     it writes is unchanged. The curve options are listed flat rather than
     nested, because a menu that opens a menu is worse than a slightly
     longer list. */
  /* left, centre and right, and Justify (PowerPoint's fourth: the .pptx
     export writes 'justify' and the importer reads it) */
  var ALIGNS=[['left','Left'],['center','Centre'],['right','Right'],
    ['justify','Justify']];
  var CURVES=[[0,'Straight'],[12,'Gentle arch'],[30,'Arch'],
    [55,'Strong arch'],[-12,'Gentle sag'],[-30,'Sag']];
  /* A text box's column count is a.ncol (a.cols is a table's list of
     column widths, and the two must never be mistaken for each other). The
     gap between columns is in em of the box's own type size, the same unit
     a.ind and a.pspace use, so it means the same on a 16:9 slide and an A0
     poster. a.cgap is stored only when it is not Normal. */
  var COL_GAP_DEF=1.5;
  var COL_GAPS=[[0.8,'Narrow'],[1.5,'Normal'],[3,'Wide']];
  function paraApply(v){
    /* Bullets and numbering are buttons in this window, not a line of a
       menu, so the state of a toggle is visible. */
    if(v.indexOf('a:')===0){
      var al=v.slice(2);
      /* in a logbook's running text, the paragraphs the caret is in, as a
         word processor aligns */
      if(typeof lbAlign==='function'&&lbAlign(al)) return;
      fmtApply(function(a){if(wordsTake(a,'align')) a.align=al;});
      return;
    }
    /* where the words sit. Middle or bottom needs a height to sit in, so
       the box keeps the height it has now (AutoFit's "stay this big"
       rule), and Top gives the words back their growing box */
    if(v.indexOf('v:')===0){
      var vv=v.slice(2),ly=stage.querySelector('.annot-layer'),
          s3=pres.slides[cur];
      fmtApply(function(a){
        if(a.k!=='text') return;
        if(vv==='t'){delete a.va;
          if(!a.fit&&!isShapeText(a)) delete a.fh;return;}
        if(!a.fh){
          var ix=(s3&&s3.annots||[]).indexOf(a);
          /* its own height, not a turned box's outline */
          var rr=(ly&&ix>=0)?annotBoxPct(ly,s3,ix):null;
          /* half a percent of room: a flex box lays its words out a
             pixel or two taller than a block one, and a fit line drawn
             exactly at the old height would call them overflowing */
          a.fh=rr?Math.round((rr.b-rr.t+0.5)*100)/100:12;
        }
        a.va=vv;
      });
      return;
    }
    if(v.indexOf('i:')===0){
      var out=v.slice(2)==='-';
      fmtApply(function(a){if(a.k==='text') boxIndent(a,out);});
      return;
    }
    /* AutoFit, PowerPoint's three answers to words that outgrow their
       box. Grow ('g') is the box growing with its words, which is every
       box with no a.fh. Shrink ('s') keeps the height the box has now and
       scales the drawn words into it (a.fit). Fixed ('x') keeps the
       height and lets the words run over, marked while you edit. Middle
       and bottom need a height to sit in, so Grow puts the words back at
       the top and says so. */
    if(v.indexOf('f:')===0){
      var ff=v.slice(2),ly2=stage.querySelector('.annot-layer'),
          s4=pres.slides[cur],unSat=false;
      fmtApply(function(a){
        if(a.k!=='text') return;
        /* a shape keeps its height and grows from it */
        if(isShapeText(a)){
          if(ff==='g') a.fit='grow';
          else if(ff==='s') a.fit='shrink';
          else delete a.fit;
          return;
        }
        if(ff==='g'){
          if(a.va){delete a.va;unSat=true;}
          delete a.fit;delete a.fh;return;
        }
        if(!a.fh){
          var ix=(s4&&s4.annots||[]).indexOf(a);
          var rr=(ly2&&ix>=0)?annotBoxPct(ly2,s4,ix):null;
          a.fh=rr?Math.round((rr.b-rr.t+0.5)*100)/100:12;
        }
        if(ff==='s') a.fit='shrink'; else delete a.fit;
      });
      if(unSat) toast('A growing box keeps words at the top',4000);
      return;
    }
    /* Text in columns: one, two or three. The words flow down the first
       and on into the next, and a box that grows with its words comes out
       as tall as its longest column. A curve has one baseline and no
       columns to flow into, so the two cannot both be on: columns
       straighten a curved box, and the toast says so. */
    if(v.indexOf('n:')===0){
      var nn=+v.slice(2),straightened=false;
      fmtApply(function(a){
        if(a.k!=='text') return;
        if(nn>1){
          a.ncol=nn;
          if(a.arc){delete a.arc;straightened=true;}
        } else {delete a.ncol;delete a.cgap;}
      });
      if(straightened) toast('Curve turned off: a box cannot have both columns and a curve',4000);
      return;
    }
    if(v.indexOf('g:')===0){
      var gg=+v.slice(2);
      fmtApply(function(a){
        if(a.k!=='text'||!(a.ncol>1)) return;
        if(gg===COL_GAP_DEF) delete a.cgap; else a.cgap=gg;
      });
      return;
    }
    var n=+v.slice(2),unColumned=false;
    fmtApply(function(a){
      if(a.k!=='text') return;
      if(!n){delete a.arc;return;}
      /* a list has several baselines and no single curve to follow, so
         curving one turns the list off rather than quietly doing nothing.
         The content is converted back to lines, not deleted. */
      if(boxHasList(a)) parasEdit(a,function(p){paraListSet(p,'');});
      /* columns cannot be on either: a curve is one line of words */
      if(a.ncol>1){delete a.ncol;delete a.cgap;unColumned=true;}
      a.arc=n;
    });
    if(unColumned) toast('Columns turned off: a box cannot have both columns and a curve',4000);
  }
  /* ---- Picture corrections ----
     PowerPoint's Corrections and Color: brightness, contrast, colour
     saturation and greyscale, kept in a.pfx as settings ({b, c, s, g}; a
     default is not stored) over a picture that is never altered, so Reset
     picture deletes one key. Drawn by picPaint as a CSS filter on the
     picture alone; a .pptx carries brightness, contrast and greyscale as
     the blip's own lum and grayscl. The three numbers are sliders:
     brightness and contrast from -100% to +100%, colour saturation from
     0% to 400%, each with its number to type. They are built once into
     the window (fxRange) and re-valued on every builder call:
     optPanelsSync re-runs this builder on every showFmt, and a quiet
     fmtApply runs showFmt, so a row rebuilt here would die under the
     pointer mid-drag. A drag, a held key or a typed number previews on
     the canvas and is one step for Ctrl+Z. */
  var picRows=null;            /* the three slider rows, built once */
  /* the stored form: whole numbers in range, defaults left out */
  function pfxTidy(p){
    ['b','c'].forEach(function(k){
      if(p[k]!=null) p[k]=Math.max(-100,Math.min(100,Math.round(+p[k]||0)));
      if(!p[k]) delete p[k];});
    if(p.s!=null) p.s=Math.max(0,Math.min(400,Math.round(+p.s)));
    if(p.s==null||p.s===100||!isFinite(p.s)) delete p.s;
    if(!p.g) delete p.g; else p.g=1;
    /* blur, sharpen, the two colours of a recolour, and the colour that is
       see-through with how near to it goes too */
    [['bl',60],['sh',100],['tt',100]].forEach(function(q){
      if(p[q[0]]==null) return;
      p[q[0]]=Math.max(0,Math.min(q[1],Math.round(+p[q[0]]||0)));
      if(!p[q[0]]) delete p[q[0]];});
    if(!(Array.isArray(p.du)&&p.du.length===2&&p.du.every(function(c){
      return typeof c==='string'&&c;}))) delete p.du;
    if(!(typeof p.tc==='string'&&/^#[0-9a-f]{6}$/i.test(p.tc))) delete p.tc;
    if(!p.tc) delete p.tt;
    return p;
  }
  /* `quiet`: a slider's preview -- a redraw with no history
     and no toast; the gesture's end calls again without it */
  function picApply(fn,say,quiet){
    fmtApply(function(a){
      if(a.k!=='image'&&a.k!=='flip'&&a.k!=='cell') return;
      var p=a.pfx?deep(a.pfx):{};
      fn(p);
      /* a preview keeps a default where it stands (0, or
         100 for colour saturation, drawn as nothing) and only the commit
         leaves it out. A key left out and put back mid-gesture came back
         last, and the undo stack, which compares the JSON, counted a
         gesture that ended where it began as a step. */
      if(quiet){
        var t=pfxTidy(deep(p));
        Object.keys(p).forEach(function(k){
          if(/^(du|tc)$/.test(k)){if(!(k in t)) delete p[k];return;}
          p[k]=(k in t)?t[k]:(k==='s'?100:0);});
        a.pfx=p;return;
      }
      pfxTidy(p);
      if(Object.keys(p).length) a.pfx=p; else delete a.pfx;
    },quiet);
    if(say&&!quiet) toast(say);
  }
  /* Reset picture, at the foot of Corrections (99-boot.js) */
  function picResetBoot(){
    var b=$('#fmt-pic-reset'); if(!b) return;
    b.addEventListener('click',function(e){
      e.stopPropagation();
      picApply(function(q){
        Object.keys(q).forEach(function(k){delete q[k];});},
        'Picture reset');});
  }
  function buildPicPanel(){
    var s2=pres.slides[cur],a=annotByIdx(s2,selAnnot); if(!a) return;
    var p=a.pfx||{};
    var hosts={b:$('#fmt-pic-b'),c:$('#fmt-pic-c'),s:$('#fmt-pic-s'),
      g:$('#fmt-pic-g')};
    var satTip='0% is grey, and 100% is as taken';
    /* what a row shows: the primary's corrections, read at sync time */
    function pfxNow(){
      var s3=pres.slides[cur],x=s3?annotByIdx(s3,selAnnot):null;
      return (x&&x.pfx)||{};
    }
    if(hosts.b&&hosts.c&&hosts.s&&!hosts.b.querySelector('.fx-row')){
      /* no label: the heading over each row names it */
      picRows=[
        fxRange(hosts.b,{id:'fmt-pic-bri',label:'',aria:'Brightness',
          min:-100,max:100,step:1,unit:'%',words:'percent',
          tip:'0 is as taken',
          get:function(){return pfxNow().b||0;},
          put:function(v,commit){
            picApply(function(q){q.b=v;},null,!commit);}}),
        fxRange(hosts.c,{id:'fmt-pic-con',label:'',aria:'Contrast',
          min:-100,max:100,step:1,unit:'%',words:'percent',
          tip:'0 is as taken',
          get:function(){return pfxNow().c||0;},
          put:function(v,commit){
            picApply(function(q){q.c=v;},null,!commit);}}),
        fxRange(hosts.s,{id:'fmt-pic-sat',label:'',aria:'Colour saturation',
          min:0,max:400,step:1,unit:'%',words:'percent',tip:satTip,
          get:function(){var q=pfxNow();return q.s==null?100:q.s;},
          put:function(v,commit){
            picApply(function(q){q.s=v;},null,!commit);}})];
    }
    /* syncOptDoors hides a row that is empty when it runs --
       before this builder, on the first showFmt -- and nothing showed the
       rows again, so the window opened empty */
    [hosts.b,hosts.c,hosts.s,hosts.g].forEach(function(h){optSection(h,true);});
    if(picRows) picRows.forEach(function(r){r.sync();});
    /* greyscale leaves no colour to saturate */
    var sat=picRows&&picRows[2];
    if(sat){
      var grey=!!(a.pfx&&a.pfx.g);
      sat.range.disabled=grey;sat.num.disabled=grey;
      sat.row.title=grey?'Turn Greyscale off to change the saturation':satTip;
    }
    if(hosts.g){
      var gc=hosts.g.querySelector('input');
      if(!gc){
        gc=document.createElement('input');gc.type='checkbox';
        gc.id='fmt-pic-grey';hosts.g.appendChild(gc);
        gc.addEventListener('change',function(){
          picApply(function(q){q.g=gc.checked?1:0;});});
      }
      gc.checked=!!p.g;
    }
    pfxPanel(a);
    /* at the foot, while there is something to put back */
    var rs=$('#fmt-pic-reset');
    if(rs){
      var had=rs===document.activeElement;
      rs.hidden=rs.disabled=!a.pfx;
      if(had&&rs.hidden){
        var g0=hosts.g&&hosts.g.querySelector('input');
        if(g0) g0.focus();
      }
    }
  }
  /* one of several answers, and it shows whether it is the one that
     is on. The window stays open after a pick; the rows are rebuilt
     by showFmt (optPanelsSync) so the mark moves at once. */
  function optChip(host,label,on,title,fn){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn opt-chip';b.textContent=label;
    if(title) b.title=title;
    b.setAttribute('aria-pressed',on?'true':'false');
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    host.appendChild(b);
    return b;
  }
  /* a section is a heading over a row; hiding one hides both */
  function optSection(row,on){
    if(!row) return;
    row.hidden=!on;
    var lab=row.previousElementSibling;
    if(lab&&lab.classList.contains('hd-lab')) lab.hidden=!on;
  }
  function buildParaPanel(){
    var s2=pres.slides[cur],a=annotByIdx(s2,selAnnot); if(!a) return;
    /* a table's WORDS take spacing; alignment, the box indent and the
       curve are a text box's own */
    var isTx=(a.k==='text');
    /* alignment and the two lists are buttons in the row; the window keeps
       what is set once */
    var ind=$('#fmt-para-ind'),cv=$('#fmt-para-curve'),
        vt=$('#fmt-para-va'),ft=$('#fmt-para-fit'),
        cl=$('#fmt-para-cols'),cg=$('#fmt-para-colgap');
    [ind,cv,vt,ft,cl,cg].forEach(function(h){
      if(!h) return;
      h.innerHTML='';optSection(h,isTx);
    });
    /* Justify, the alignment the row has no room for */
    optSection($('#fmt-para-al'),isTx);
    /* The line's level first, the box's indent second, each saying which
       it is. PowerPoint's Paragraph window indents the paragraphs you are
       in, whereas the box indent moves the whole box. The level row is
       Increase / Decrease List Level, the same as Tab and the ribbon's
       Indent; the box row stays, named for what it does, and keeps you
       typing. */
    var lvlRow=$('#fmt-para-lvl');
    if(lvlRow){lvlRow.innerHTML='';optSection(lvlRow,isTx);}
    if(isTx&&lvlRow){
      optChip(lvlRow,'Outdent',false,
        'Move out one level (Shift+Tab)',
        function(){listIndent(true);});
      optChip(lvlRow,'Indent',false,
        'Move in one level (Tab)',
        function(){listIndent(false);});
    }
    if(isTx&&ind&&cv){
      /* the whole-box indent is a stepper with its count between the
         steps, because a level is a number rather than a choice */
      var steps=Math.round((a.ind||0)/IND_STEP);
      optChip(ind,'Decrease',false,
        'Move every line out',
        function(){keepTyping(function(){paraApply('i:-');});}).disabled=!steps;
      var lvl=document.createElement('span');
      lvl.className='opt-val';
      lvl.textContent=steps?(steps+' step'+(steps===1?'':'s')):'None';
      ind.appendChild(lvl);
      optChip(ind,'Increase',false,
        'Move every line in',
        function(){keepTyping(function(){paraApply('i:+');});})
        .disabled=steps>=4;
      CURVES.forEach(function(p){
        optChip(cv,p[1],(a.arc||0)===p[0],
          p[0]<0?'Round the bottom':'',
          function(){paraApply('c:'+p[0]);});
      });
      if(vt) [['t','Top','The box grows, words at the top'],
        ['m','Middle','Fixed height, words in the middle'],
        ['b','Bottom','Fixed height, words at the bottom']].forEach(function(p){
        optChip(vt,p[1],((a.fh&&a.va)||'t')===p[0],p[2],
          function(){paraApply('v:'+p[0]);});
      });
      /* AutoFit */
      var fNow=(!a.fh||a.fit==='grow')?'g':(a.fit==='shrink'?'s':'x');
      if(ft) [['g','Grow the box','Make the box taller to fit its words'],
        ['s','Shrink the words','Make the words smaller to fit the box'],
        ['x','Fixed box','Let long words run over the edge']].forEach(function(p){
        optChip(ft,p[1],fNow===p[0],p[2],
          function(){paraApply('f:'+p[0]);});
      });
      /* how many columns, and, only once there are two, the gap between
         them */
      var nc=(a.ncol>1)?a.ncol:1;
      if(cl) [[1,'One'],[2,'Two'],[3,'Three']].forEach(function(p){
          optChip(cl,p[1],nc===p[0],
            a.arc&&p[0]>1?'Takes the curve off':'',
            function(){paraApply('n:'+p[0]);});
        });
      if(cg){
        optSection(cg,nc>1);
        var gap=(a.cgap!=null)?+a.cgap:COL_GAP_DEF;
        COL_GAPS.forEach(function(p){
          optChip(cg,p[1],gap===p[0],
            '',
            function(){paraApply('g:'+p[0]);});
        });
      }
    }
    buildSpacingRows();
  }
  /* ---- The colours last used, on the row ----
     Two runs, one for the words and one for the box. They show the user's
     colour history, which is the same list the colour menu shows under
     "Recently used", padded out with the deck's own colours so a deck just
     opened still leads with its own six and the row is never empty. A deck
     reference is stored as the reference, so one of these that is the
     accent still follows the deck. Six is the count: more always-visible
     circles would outshout the page. */
  var quickSwatchSync=function(){};
  function quickRow(){
    return colsOnce(recentColors().concat(
      Object.keys(tokens().c).map(function(k){return '@'+k;}))).slice(0,6);
  }
  function quickSwatchBoot(){
    var hosts=[['#fmt-txquick','text'],['#fmt-bgquick','fill'],
      ['#fmt-hlquick','highlight']]
      .map(function(p){return {el:$(p[0]),target:p[1]};})
      .filter(function(h){return !!h.el;});
    if(!hosts.length) return;
    function curColor(target){
      var s2=pres.slides[cur],a=annotByIdx(s2,selAnnot);
      if(!a||target==='highlight') return '';
      return (target==='text'?tblBlockInk(a)||a.color:(a.fillc||a.bgc))||'';
    }
    /* a swatch says what it colours, as the button over it does: the words,
       the line of an arrow, the border of a shape */
    var over={text:'#fmt-txcol-btn',fill:'#fmt-fillcol-btn'};
    function name(b,h){
      var o=over[h.target]&&$(over[h.target]);
      b.title=((o&&o.textContent.replace(/\u25be/g,'').trim())||'Highlight')
        +': '+colorLabel(b.dataset.c);
      b.setAttribute('aria-label',b.title);
    }
    var shown=[];
    function build(){
      var row=quickRow();
      /* A colour picked from the row is the newest, which would move it to
         the front and put another swatch, and its preview, under the
         pointer. The same colours keep the places they have. */
      if(row.length===shown.length&&row.every(function(r){
        return shown.indexOf(r)>=0;})) row=shown;
      shown=row;
      hosts.forEach(function(h){
        /* the caption stays; the swatches are rebuilt */
        $$('.qk-sw',h.el).forEach(function(o){o.remove();});
        row.forEach(function(ref){
          var b=document.createElement('button');
          b.type='button';b.className='qk-sw';
          b.dataset.c=ref;
          b.style.background=tokVal(ref);
          name(b,h);
          b.addEventListener('mousedown',function(e){
            /* keep the caret, so a highlighted run recolours */
            if(activeTextEditable()) e.preventDefault();
          });
          b.addEventListener('click',function(e){
            e.stopPropagation();pvEnd(false);
            if(h.target==='text') applyTextColor(ref);
            else if(h.target==='highlight') applyHighlightColor(tokVal(ref));
            else applyFillColor(ref);
          });
          b.addEventListener('mouseenter',function(){
            if(h.target==='highlight') pvMark(tokVal(ref));
            else pvColour(h.target,ref);
          });
          b.addEventListener('mouseleave',function(){pvEnd(false);});
          h.el.appendChild(b);
        });
      });
      mark();
    }
    function mark(){
      hosts.forEach(function(h){
        var now=colDrawn(curColor(h.target));
        $$('.qk-sw',h.el).forEach(function(b){
          var on=!!now&&now===colDrawn(b.dataset.c);
          b.classList.toggle('on',on);
          b.setAttribute('aria-pressed',on.toString());
          name(b,h);
        });
      });
    }
    quickSwatchSync=function(rebuild){
      if(rebuild) build(); else mark();
    };
    build();
  }
  /* ---- Windows of options ----
     A worded button on the ribbon opens a panel holding a cluster of
     related controls (the font, the paragraph, the line, the source). The
     real controls live inside, moved there in the markup rather than
     copied, so every handler and test keeps addressing the one element,
     and a ribbon layout moves the window as one atom (rbnResolve). The
     overlay owner (overlayShow) makes a window exclusive and closes it on
     Escape or a click away; a click inside keeps it open, so you can set
     bold, italic and a size in a row. data-close marks the windows whose
     rows are things you do and leave (Source), and those close as they
     act. Every button is wired here, from the boot sequence, so a window
     added to the markup needs no JS of its own. */
  function optBuilder(id){
    /* Text box's rows use Paragraph's builder too */
    if(id==='fmt-para-menu'||id==='fmt-box-menu') return buildParaPanel;
    if(id==='fmt-pic-menu') return buildPicPanel;
    /* spacing is its own button on the row, so it builds itself rather
       than riding on the Paragraph window */
    if(id==='fmt-lh-menu') return buildSpacingRows;
    if(id==='fmt-pin-menu') return buildPinRows;
    if(id==='fmt-case-menu') return buildCaseRows;
    return null;
  }
  function optKids(w){
    var door=null,panel=null;
    [].slice.call(w.children).forEach(function(c){
      if(!door&&c.classList.contains('dbtn')) door=c;
      if(!panel&&c.classList.contains('opt-panel')) panel=c;
    });
    return {door:door,panel:panel};
  }
  /* rebuild whatever window is open, so a pick inside it shows at once */
  /* the windows of options are the ribbon's own: asked there, not of the
     whole page on every selection */
  function optPanelsSync(){
    $$('.opt-panel',$('#edit-tools')||deckEl).forEach(function(p){
      if(p.hidden) return;
      var fn=optBuilder(p.id); if(fn) fn();
    });
  }
  function optPanelsClose(){
    $$('.opt-panel',$('#edit-tools')||deckEl).forEach(function(p){
      if(p.closest&&p.closest('.opt-drop[data-flat]')) return;
      if(!p.hidden) overlayHide(p);
    });
  }
  function optPanelBoot(){
    $$('.opt-drop').forEach(function(w){
      var k=optKids(w),door=k.door,panel=k.panel;
      if(!door||!panel) return;
      /* Source actions are deliberately visible beside the Source label;
         they are not a second menu of options hidden behind a button. */
      if(w.dataset.flat) return;
      door.addEventListener('click',function(e){
        e.stopPropagation();
        if(!panel.hidden){overlayHide(panel);return;}
        var fn=optBuilder(panel.id); if(fn) fn();
        overlayShow(door,panel);floatMenu(door,panel);
      });
      /* Capture, so a row that stops propagation still closes the
         window it sits in */
      if(panel.dataset.close) panel.addEventListener('click',function(e){
        var b=e.target.closest&&e.target.closest('button');
        if(b&&panel.contains(b)&&!b.disabled) overlayHide(panel);
      },true);
    });
  }
  /* ---- Line spacing ---------------------------------------------------
     A multiple of the type size, the way every word processor states it -
     so it means the same thing at every zoom and on every page size, and
     needs no re-measuring. Paragraph spacing is the half nobody asks for
     until their bullets are touching each other. */
  /* ---- Indentation ----------------------------------------------------
     Whole-box indent, in em of the box's own type size, stepped rather
     than typed \u2014 the same currency and the same shape as line and
     paragraph spacing beside it. Capped at four steps because a fifth
     leaves nothing to indent into on a slide. */
  var IND_STEP=2;
  function boxIndent(a,out){
    var v=(a.ind||0)+(out?-IND_STEP:IND_STEP);
    v=Math.max(0,Math.min(IND_STEP*4,v));
    if(v) a.ind=v; else delete a.ind;
  }
  var LH_STEPS=[[0,'Default'],[1,'Single'],[1.15,'1.15'],[1.5,'1\u00bd'],
    [2,'Double'],[2.5,'2\u00bd'],[3,'Triple']];
  var PS_STEPS=[[0,'None'],[0.25,'Small'],[0.5,'Medium'],[1,'Large'],
    [1.5,'Very large']];
  /* the two spacing rows, a section of the Paragraph window. Built with
     the window and rebuilt after every pick, so the chip that is on is the
     value the box has. #fmt-lhwrap keeps its id because showFmt governs it
     by kind: a table's words take spacing and a table has no Paragraph
     rows of its own. */
  /* Spacing is typed as well as picked. Line spacing takes a typed
     Multiple, 0.5 to 3; a paragraph's space before and after are typed in
     points, the unit PowerPoint and Word use, and kept in em of the box's
     own words (a.pspace, a.paft), like a.lh and a.ind, so they grow with
     the type on a bigger page. The presets name their points at this
     box's size. A field is never rebuilt under the caret: the window is
     rebuilt by showFmt (optPanelsSync), and a value is committed when the
     field is left. */
  function buildSpacingRows(){
    var menu=$('#fmt-lh-menu'); if(!menu) return;
    var fo=document.activeElement;
    if(fo&&fo.tagName==='INPUT'&&menu.contains(fo)) return;
    var s2=pres.slides[cur],a=annotByIdx(s2,selAnnot);
    menu.innerHTML='';
    var isTx=!!a&&a.k==='text';
    /* points per em of this box's words */
    var ptEm=sizePt((a&&a.size)||(a&&a.k==='table'?2.2:2.6));
    function ptOf(em){return Math.round((+em||0)*ptEm*10)/10;}
    function emOf(pt){return ptEm?Math.round(pt/ptEm*1000)/1000:0;}
    function setEm(k,v){
      fmtApply(function(x){
        if(!wordsTake(x,k)) return;
        if(v) x[k]=v; else delete x[k];});}
    menuHead(menu,'line spacing');
    var row=document.createElement('div');row.className='opt-row';
    LH_STEPS.forEach(function(st){
      optChip(row,st[1],((a&&a.lh)||0)===st[0],'',function(){
        setEm('lh',st[0]);});
    });
    menu.appendChild(row);
    var mr=document.createElement('div');mr.className='opt-row opt-nums';
    optNum(mr,'Multiple','',a&&a.lh?a.lh:'',0.5,3,0.05,
      '1 is single spacing',function(v){setEm('lh',v);},'fmt-lh-mult');
    menu.appendChild(mr);
    /* (a table's cells are a line each: it has a line spacing alone) */
    if(!isTx) return;
    menuHead(menu,'paragraph spacing');
    var prow=document.createElement('div');prow.className='opt-row';
    /* whole points at this box's size, so the box under them is as round */
    PS_STEPS.forEach(function(st){
      var pt=st[0]?Math.max(1,Math.round(ptOf(st[0]))):0,
        v=pt?emOf(pt):0,now=(a&&a.pspace)||0;
      optChip(prow,pt?(pt+' pt'):'None',now===v||now===st[0],
        '',
        function(){setEm('pspace',v);});
    });
    menu.appendChild(prow);
    var br=document.createElement('div');br.className='opt-row opt-nums';
    optNum(br,'Before','pt',a.pspace?ptOf(a.pspace):0,0,400,1,
      'Space above each paragraph',
      function(v){setEm('pspace',emOf(v));},'fmt-ps-bef');
    optNum(br,'After','pt',a.paft?ptOf(a.paft):0,0,400,1,
      'Space below each paragraph',
      function(v){setEm('paft',emOf(v));},'fmt-ps-aft');
    menu.appendChild(br);
  }
  /* a typed number in a window's section, committed on Enter or when it
     is left; the keys stay in the field */
  function optNum(host,label,unit,val,min,max,step,title,fn,id){
    var lab=document.createElement('label');lab.className='opt-num';
    if(title) lab.title=title;
    lab.appendChild(document.createTextNode(label+' '));
    var inp=document.createElement('input');
    inp.type='number';inp.min=String(min);inp.max=String(max);
    inp.step=String(step);inp.value=(val===''||val==null)?'':String(val);
    if(id) inp.id=id;
    inp.setAttribute('aria-label',label+(unit?' in '+unit:''));
    inp.addEventListener('click',function(e){e.stopPropagation();});
    inp.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'){e.preventDefault();inp.blur();}
    });
    inp.addEventListener('change',function(){
      var v=parseFloat(inp.value);
      if(!isFinite(v)) return;
      fn(Math.max(min,Math.min(max,v)));
    });
    lab.appendChild(inp);
    if(unit){
      var u=document.createElement('span');u.className='opt-unit';
      u.textContent=unit;lab.appendChild(u);
    }
    host.appendChild(lab);
    return inp;
  }
  /* ---- Bullets, numbering and indent ----
     Real buttons that show their own state, because a list is something
     you can see is on. Every one acts on paragraphs, as in PowerPoint.
     While typing: the paragraph(s) the caret or the selection is in,
     however the selection was dragged. With the box selected (not
     typing): every paragraph in it. They never use the browser's list
     commands, which make one bullet of every line from the caret down and
     nest <ul> in <ul>. They write the paragraphs' own level and marker
     (see the paragraph section in 20-notes-and-tables.js), so Tab moves a
     line and never the box. */
  /* run `fn(p)` on the paragraphs a command is about: the editor's, as
     one step of its undo and of the deck's, or every paragraph of every
     selected box. `pre(list)` sees them all first (the toggles decide
     on or off over the whole set). Returns 'ed', 'box', 'none' (a selected
     box it would not change) or '' (nothing to act on). */
  function paraCmd(fn,pre){
    var el=activeTextEditable();
    if(el){
      var ps=paraTouched(el);
      if(!ps.length) return '';
      var f=pre?pre(ps.map(paraAttrs)):fn;
      paraEdit(el,ps,f||fn,true);
      listButtonsSync(el);
      return 'ed';
    }
    var s0=pres.slides[cur],a0=annotByIdx(s0,selAnnot);
    if(!a0||a0.k!=='text'||a0.md) return '';
    /* run from the search box: the paragraphs the caret was in */
    var hint=(paraHint&&paraHint.a===a0&&Date.now()-paraHint.t<120000)
      ?paraHint:null;
    paraHint=null;
    function mine(a,i,pg){
      return !hint||(a===hint.a&&pg===hint.n&&hint.set.indexOf(i)>=0);}
    /* the decision is the primary box's, as the button shows it */
    var f2=fn;
    if(pre){
      var all=parasOf(a0,hint?hint.n:0).filter(function(p,i){
        return mine(a0,i,hint?hint.n:0);});
      f2=pre(all.length?all:[paraNew({},'')])||fn;
    }
    /* a command that would change no paragraph (Decrease at the first
       level) is not a step: no undo entry, and an older deck's box-wide
       list is not rewritten for nothing */
    function would(a){
      if(!a||a.k!=='text'||a.md||(hint&&a!==hint.a)) return false;
      return textPages(a).some(function(pg,n){
        var ps=parasFrom(a,pg.t,pg.h);
        if(!ps.length) ps=[paraNew({},'')];
        return ps.some(function(p,i){
          if(!mine(a,i,n)) return false;
          var was=paraKey(p);f2(p,i,n);return paraKey(p)!==was;});
      });
    }
    var tg=selSet.filter(function(i){return typeof i==='number';})
      .map(function(i){return s0.annots[i];});
    if(!(tg.length?tg:[a0]).some(would)) return 'none';
    fmtApply(function(a){
      if(hint&&a!==hint.a) return;
      parasEdit(a,function(p,i,pg){if(mine(a,i,pg)) f2(p,i,pg);});
    });
    return 'box';
  }
  function listApply(style){
    paraCmdL(null,function(list){return paraListToggle(list,style);});
  }
  /* a list command in a logbook's table is about the paragraphs of its
     cells, never the row */
  function paraCmdL(fn,pre){
    if(typeof lbTpCmd==='function'&&lbTpCmd(fn,pre)) return 'ed';
    return paraCmd(fn,pre);
  }
  /* the List and Numbered buttons, pressed for the paragraphs the caret
     is in, and the galleries' marks */
  var listSyncSig='';
  function listButtonsSync(el,quick){
    /* what each paragraph under the caret draws is on it already (data-k,
       paraDecorate's), so the box's other paragraphs are not read: that
       would walk the whole box on every caret move */
    var kinds=[],tk=el&&typeof lbTpKinds==='function'?lbTpKinds(el):null;
    if(tk) kinds=tk;   /* a cell's paragraph */
    else if(el) paraTouched(el,true).forEach(function(e){
      kinds.push(e.getAttribute('data-k')||'');});
    /* the same paragraphs' kinds as last time: nothing to redraw */
    var sig=kinds.join('|');
    if(quick&&sig===listSyncSig) return;
    listSyncSig=sig;
    var b=$('#fmt-bullets'),n=$('#fmt-numbers');
    var allB=kinds.length&&kinds.every(function(k){return k&&!listIsOrdered(k);});
    var allN=kinds.length&&kinds.every(function(k){return k&&listIsOrdered(k);});
    if(b) b.setAttribute('aria-pressed',(!!allB).toString());
    if(n) n.setAttribute('aria-pressed',(!!allN).toString());
    listGallerySync(kinds.length&&kinds.every(function(k){return k===kinds[0];})
      ?kinds[0]:'');
  }
  /* ---- What the caret is in ----
     While a box is typed in, the ribbon says what the words under the
     caret are, as PowerPoint's and Word's do: their list, size, typeface
     and alignment, and bold, italic, raised and the rest. The box's own
     answers are its first words' or all of them together: wrong on the
     line after a heading, and a logbook is one box. Once a frame as the
     caret moves, after a command on the words, and when the ribbon is
     filled from the box (showFmt). Written only where it changes. */
  var CARET_MARKS=[['fmt-bold','bold'],['fmt-ital','italic'],
    ['fmt-under','underline'],['fmt-strike','strikeThrough'],
    ['fmt-sup','superscript'],['fmt-sub','subscript']];
  function pressSay(id,on){
    var b=document.getElementById(id),v=String(!!on);
    if(b&&b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v);
  }
  function caretSays(el,quick){
    listButtonsSync(el,quick);
    var szb=$('#fmt-size');
    if(szb&&txBoxOf(el)&&document.activeElement!==szb)
      ptFieldShow(szb,drawnPts());
    if(!selectionAtEditable(el)) return;
    CARET_MARKS.forEach(function(x){
      function on(){return document.queryCommandState(x[1]);}
      /* (a note's semibold title asks at normal weight: 59b) */
      pressSay(x[0],typeof jnTitleWeigh==='function'?jnTitleWeigh(el,on):on());
    });
    fontFieldShow(selRunFont());
    var n=window.getSelection().getRangeAt(0).startContainer,
      al=getComputedStyle(n.nodeType===1?n:n.parentNode).textAlign;
    ALIGNS.forEach(function(p){
      pressSay('fmt-al-'+p[0],p[0]===(/^(center|right|justify)$/.test(al)
        ?al:'left'));});
  }
  var caretSaysPend=false;
  function caretSaysSoon(){
    if(caretSaysPend) return;
    caretSaysPend=true;
    requestAnimationFrame(function(){
      caretSaysPend=false;
      var el=activeTextEditable();
      if(el) caretSays(el,true); else listSyncSig='';
    });
  }
  function caretSaysBoot(){
    document.addEventListener('selectionchange',caretSaysSoon);
    document.addEventListener('dblclick',wordAlone,true);
    document.addEventListener('keydown',function(e){
      /* Ctrl+B, a style's key: the look of what is typed next changes and
         the caret does not move */
      if((e.ctrlKey||e.metaKey)&&activeTextEditable()) caretSaysSoon();
      if(!(e.ctrlKey||e.metaKey)||!e.altKey||e.shiftKey
        ||(e.code!=='BracketLeft'&&e.code!=='BracketRight')
        ||!activeTextEditable()) return;
      e.preventDefault();e.stopPropagation();
      listIndent(e.code==='BracketLeft');
    },true);
  }
  function selectionAtEditable(el){
    var s=window.getSelection();
    return !!(s&&s.rangeCount&&el.contains(s.anchorNode)
      &&el.contains(s.focusNode));
  }
  /* plain listeners, not onFmt: onFmt wraps its callback in fmtApply and
     hands it one annot, and both of these already drive fmtApply
     themselves (the list ones) or act on the live caret (the indent
     ones) */
  function onBtn(id,fn){
    var b=$(id);
    if(b){
      /* Keep an editing caret and its paragraph selection while a ribbon
         command is clicked; otherwise the button takes focus before its
         click handler can ask what text the user selected. */
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){e.preventDefault();fn();});
    }
  }
  /* ---- Table structure ----
     A picked cell (see the cell selection in 21-table-columns.js) says
     where to act: Add row goes under it, Add column to its right, and
     Remove takes its row or column away. With nothing picked they act on
     the end. The right-click menu also puts one above it or to its left
     (tblAddBefore). */
  function tblApply(fn){
    fmtApply(function(a){
      if(a.k!=='table') return;
      /* a cell being typed in is committed before the table changes
         shape: its pending write names a row and column, and after a
         Remove row those are another cell's */
      var ae=document.activeElement;
      if(ae&&ae.isContentEditable&&ae.closest&&ae.closest('.an-table'))
        ae.blur();
      fn(a);
    });
  }
  /* the one table these act on, and its pick */
  function tblCur(){
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
    return (a&&a.k==='table')?a:null;
  }
  function tblAt(a,what,low){
    var p=tblPick(a); if(!p) return null;
    return what==='row'?(low?p.r0:p.r1):(low?p.c0:p.c1);
  }
  function tblLines(a,what){
    var p=tblPick(a); if(!p) return null;
    var out=[],i;
    for(i=(what==='row'?p.r0:p.c0);i<=(what==='row'?p.r1:p.c1);i++)
      out.push(i);
    return out;
  }
  function tblAddBefore(what){
    tblApply(function(a){
      var at=tblAt(a,what,true); if(at==null) return;
      tableGrow(a,what,1,at-1);
      if(what==='row') tblSel.r0=tblSel.r1=at; else tblSel.c0=tblSel.c1=at;
    });
  }
  onBtn('#fmt-tbl-rowplus',function(){tblApply(function(a){
    var at=tblAt(a,'row',false);
    tableGrow(a,'row',1,at);
    if(at!=null&&tblSel){tblSel.r0=tblSel.r1=at+1;}});});
  onBtn('#fmt-tbl-rowminus',function(){tblApply(function(a){
    var ls=tblLines(a,'row');
    if(!ls) tableGrow(a,'row',-1);
    /* from the bottom, so each index still names the row it meant */
    else ls.reverse().forEach(function(r){
      if(tableRows(a).length>1) tableGrow(a,'row',-1,r);});
    tblSel=null;});});
  onBtn('#fmt-tbl-colplus',function(){tblApply(function(a){
    var at=tblAt(a,'col',false);
    tableGrow(a,'col',1,at);
    if(at!=null&&tblSel){tblSel.c0=tblSel.c1=at+1;}});});
  onBtn('#fmt-tbl-colminus',function(){tblApply(function(a){
    var ls=tblLines(a,'col');
    if(!ls) tableGrow(a,'col',-1);
    else ls.reverse().forEach(function(c){
      if((tableRows(a)[0]||[]).length>1) tableGrow(a,'col',-1,c);});
    tblSel=null;});});
  onBtn('#fmt-tbl-head',function(){tblApply(function(a){
    if(a.thead) delete a.thead; else a.thead=1;});});
  onBtn('#fmt-tbl-grid',function(){tblApply(function(a){
    if(a.grid===0) a.grid=1; else a.grid=0;});});
  /* ---- Merge, split, fill a cell, and the table's look ---------- */
  onBtn('#fmt-tbl-merge',function(){
    var a=tblCur(),p=tblPick(a);
    if(!a||!p||p.one){
      toast('Click a cell, then Shift+click another');
      return;
    }
    tblApply(function(t){
      if(t!==a) return;
      tableMerge(t,p.r0,p.c0,p.r1,p.c1);
      tblSel.r0=p.r0;tblSel.c0=p.c0;tblSel.r1=p.r0;tblSel.c1=p.c0;
    });
  });
  function tblSplitMenu(btn){
    var a=tblCur(),p=tblPick(a);
    var m=document.createElement('div');
    m.className='sh-menu tbl-menu';
    var merged=!!(a&&p&&tableMergeAt(a,p.r0,p.c0));
    function row(label,note,on,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt';
      /* the label says it; what it does is the tooltip */
      b.innerHTML='<span class="sa-t">'+esc(label)+'</span>';
      b.title=note;
      b.disabled=!on;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      m.appendChild(b);
    }
    var one=!!(p&&p.one);
    row('Unmerge','Split the joined cell back into cells',one&&merged,
      function(){tblApply(function(t){
        if(t===a) tableUnmerge(t,p.r0,p.c0);});});
    row('Into two columns','',one&&!merged,function(){tblApply(function(t){
        if(t===a) tableSplit(t,p.r0,p.c0,'col');});});
    row('Into two rows','',one&&!merged&&!(a&&a.thead&&p.r0===0),function(){
        tblApply(function(t){if(t===a) tableSplit(t,p.r0,p.c0,'row');});});
    if(!one){
      var n=document.createElement('div');n.className='tbl-note';
      n.textContent=p?'Choose one cell to split it.'
        :'Click a cell first.';
      m.appendChild(n);
    }
    overlayMount(btn,m);
  }
  var tblSplitB=$('#fmt-tbl-split');
  if(tblSplitB) tblSplitB.addEventListener('click',function(e){
    e.stopPropagation();tblSplitMenu(tblSplitB);});
  /* the deck's own colours first, so a filled cell follows a colour
     theme; then the ones you used last; then any colour at all */
  var TBL_FILLS=['@accent','@warm','@lift','@calm','@quiet','@surface',
    '@line'];
  function tblFillMenu(btn){
    var a=tblCur(),p=tblPick(a);
    var m=document.createElement('div');
    m.className='sh-menu tbl-menu tbl-fill-menu';
    menuHead(m,p?('fill '+(p.one?'this cell':'these cells'))
      :'click a cell first');
    function put(v){
      overlayDrop(m);
      if(!a||!p) return;
      tblApply(function(t){
        if(t===a) tblCells(t,p).forEach(function(q){
          tableFillSet(t,q[0],q[1],v);});
      });
      if(v&&v.charAt(0)!=='@') pushRecentColor(v);
    }
    var sw=document.createElement('div');sw.className='tbl-swatches';
    TBL_FILLS.concat(recentColors().filter(function(c){
      return TBL_FILLS.indexOf(c)<0;}).slice(0,7)).forEach(function(c){
      var b=document.createElement('button');
      b.type='button';b.className='tbl-sw';
      b.style.background=tokVal(c);b.title=colorLabel(c);
      b.setAttribute('aria-label',colorLabel(c));
      b.disabled=!p;
      b.addEventListener('click',function(e){e.stopPropagation();put(c);});
      sw.appendChild(b);
    });
    m.appendChild(sw);
    var foot=document.createElement('div');foot.className='tbl-fill-foot';
    var none=document.createElement('button');
    none.type='button';none.className='dbtn';none.textContent='No fill';
    none.disabled=!p;
    none.addEventListener('click',function(e){e.stopPropagation();put('');});
    var any=document.createElement('input');
    any.type='color';any.className='tbl-any';any.disabled=!p;
    any.title='Any other colour';any.value='#39a9c0';
    any.addEventListener('change',function(){put(any.value);});
    var al=document.createElement('label');al.className='tbl-anylab';
    al.appendChild(any);
    al.appendChild(document.createTextNode(' Other colour'));
    foot.appendChild(none);foot.appendChild(al);
    m.appendChild(foot);
    overlayMount(btn,m);
    /* or a picture, or a pattern */
    if(a&&p) tblFpBlock(m,a,p);
  }
  function tblFpBlock(m,a,p){
    var old=m.querySelector('.fp-block');if(old) old.remove();
    fpBlock(m,{id:'fmt-tfp',ink:'@accent',ground:'@surface',
      get:function(){var q=tblCells(a,p)[0];
        return q?fpCell(a,tableFillAt(a,q[0],q[1])):null;},
      put:function(fp,commit){
        fmtApply(function(t){
          if(t===a) fpTableSet(t,fp,tblCells(t,p));},!commit);},
      again:function(){tblFpBlock(m,a,p);}});
  }
  var tblFillB=$('#fmt-tbl-fill');
  if(tblFillB) tblFillB.addEventListener('click',function(e){
    e.stopPropagation();tblFillMenu(tblFillB);});
  /* the gallery: each look drawn as a small table in this deck's colours,
     then the three switches that decide where it lands */
  function tblStyleCard(a,id){
    var keep=a.tstyle,L;
    if(id) a.tstyle=id; else delete a.tstyle;
    try{L=tableLook(a,pres.slides[cur]);}
    finally{if(keep) a.tstyle=keep; else delete a.tstyle;}
    var t=document.createElement('span');t.className='tbl-prev';
    for(var r=0;r<4;r++){
      var tr=document.createElement('span');tr.className='tbl-prev-r';
      for(var c=0;c<3;c++){
        var td=document.createElement('span');td.className='tbl-prev-c';
        var o=tableCellLook({thead:1,band:a.band,first:a.first},L,r,c,r===0);
        if(o.bg) td.style.background=o.bg;
        if(r===0&&L.rule>1) td.style.borderBottomWidth='2px';
        tr.appendChild(td);
      }
      t.appendChild(tr);
    }
    return t;
  }
  function tblStyleMenu(btn){
    var a=tblCur(); if(!a) return;
    var m=document.createElement('div');
    m.className='sh-menu tbl-menu tbl-style-menu';
    menuHead(m,'table style');
    var g=document.createElement('div');g.className='tbl-gal';
    TBL_STYLES.forEach(function(st){
      var b=document.createElement('button');
      b.type='button';b.className='tbl-card';
      b.setAttribute('aria-pressed',((a.tstyle||'')===st[0]).toString());
      b.title=st[2];
      b.appendChild(tblStyleCard(a,st[0]));
      var l=document.createElement('span');l.className='tbl-card-l';
      l.textContent=st[1];b.appendChild(l);
      /* a pick closes the gallery, as a gallery does: the ribbon
         redraws under it, and a folded Table door closes with it */
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);
        tblApply(function(t){if(st[0]) t.tstyle=st[0]; else delete t.tstyle;});
      });
      g.appendChild(b);
    });
    m.appendChild(g);
    menuHead(m,'rows and columns');
    [['thead','Header row','The first row is the headings'],
     ['band','Banded rows','Shade every other row'],
     ['first','First column','The first column bold and tinted']].forEach(function(o){
      var lab=document.createElement('label');lab.className='tbl-opt';
      var ck=document.createElement('input');ck.type='checkbox';
      ck.checked=!!a[o[0]];
      ck.addEventListener('change',function(){
        overlayDrop(m);
        tblApply(function(t){if(ck.checked) t[o[0]]=1; else delete t[o[0]];});
      });
      lab.appendChild(ck);
      var tx=document.createElement('span');
      /* the name alone; what it does is the tooltip */
      tx.innerHTML='<b>'+esc(o[1])+'</b>';
      lab.title=o[2];
      lab.appendChild(tx);
      m.appendChild(lab);
    });
    overlayMount(btn,m);
  }
  var tblStyleB=$('#fmt-tbl-style');
  if(tblStyleB) tblStyleB.addEventListener('click',function(e){
    e.stopPropagation();tblStyleMenu(tblStyleB);});
  /* ---- the Styles menu ------------------------------------------------
     Picking a style stamps it. "Update from this one" is the other half
     and the reason a style registry is worth having at all: format one
     heading the way you want it, then push that look to every heading in
     the deck without touching them one at a time. */
  (function(){
    var menu=$('#fmt-style-menu-tx');
    if(!menu) return;
    function build(){
      menu.innerHTML='';
      var s2=pres.slides[cur],a=annotByIdx(s2,selAnnot);
      var curId=a&&a.style;
      menuHead(menu,'apply a style');
      var familyHost=menu;
      function styleRow(id,isVar){
        var d=styleDef(id);
        var b=document.createElement('button');
        b.className='dbtn vw-opt jv-styleopt'+(isVar?' jv-stylevar':'');
        b.setAttribute('aria-pressed',(curId===id).toString());
        var t=document.createElement('span');
        t.className='jv-stylename';
        t.textContent=d.label;
        /* The row is a specimen, set in the style it names, so you pick by
           looking. Two variations of one heading differ in exactly the
           things this row draws (colour, weight, slant, face, size), so the
           typeface is drawn too. */
        t.style.fontWeight=d.b?'700':'400';
        if(d.i) t.style.fontStyle='italic';
        if(d.font) t.style.fontFamily=d.font;
        t.style.fontSize=Math.max(11,Math.min(21,d.size*3.1))+'px';
        if(d.color) t.style.color=tokVal(d.color);
        specimenGround(t,d);
        b.appendChild(t);
        b.title=d.label+': '+Math.round(sizePt(d.size))+' pt, '
          +(d.font||'Sans')+(d.b?', bold':'')+(d.i?', italic':'')
          +(d.color?', '+tokVal(d.color):'');
        b.addEventListener('mouseenter',function(){
          pvEnd(true);pvShow(function(x){
            if(x.k==='text') applyStyleTo(x,id);});
        });
        b.addEventListener('mouseleave',function(){pvEnd(false);});
        b.addEventListener('click',function(e){
          e.stopPropagation();pvEnd(true);
          /* in a logbook's running text a style is the paragraph's (Title,
             Subtitle, Heading 1-3 by name; anything else Normal) */
          if(typeof lbEditor==='function'&&lbEditor()){
            var lbMap={title:'title',subtitle:'subtitle',h1:'h1',h2:'h2',
              h3:'h3',quote:'quote'};
            lbStyle(lbMap[id]||'');overlayHide(menu);return;
          }
          fmtApply(function(x){
            if(x.k==='text') applyStyleTo(x,id);});
          overlayHide(menu);
        });
        familyHost.appendChild(b);
      }
      /* A family reads as a family. Each parent is followed by its own
         variations, indented, and the flat list is what is left over, so
         a variation of Heading 1 does not sit after Caption with nothing
         saying what it varies. */
      /* The ready-made ones, drawn as specimens in the colours they would
         resolve to on this deck, under the heading they would vary. A
         preset that has already been made is not offered twice: its
         variation is listed above like any other. */
      function presetRows(base){
        PRESET_LOOKS.forEach(function(look){
          if(presetVariantOf(base,look)) return;
          if(look.id==='by-section'
             &&!(pres.sections&&Object.keys(pres.sections).length)) return;
          var b=document.createElement('button');
          b.className='dbtn vw-opt jv-styleopt jv-stylevar jv-preset';
          var t=document.createElement('span');
          t.className='jv-stylename';
          t.textContent=look.label;
          var d=styleDef(base)||{},dd=look.delta;
          t.style.fontWeight=(dd.b===0?0:(dd.b||d.b))?'700':'400';
          if(d.i) t.style.fontStyle='italic';
          if(d.font) t.style.fontFamily=d.font;
          t.style.fontSize=Math.max(11,Math.min(21,(d.size||2.6)*3.1))+'px';
          var col=tokVal(dd.color||d.color||'');
          if(col) t.style.color=col;
          specimenGround(t,{bg:dd.bg,bdc:dd.bdc});
          b.appendChild(t);
          b.title='Make “'+look.label+'” a style and use it here';
          b.addEventListener('click',function(e){
            e.stopPropagation();
            var vid=ensurePresetLook(base,look);
            if(!vid){toast('Could not make that variation');return;}
            fmtApply(function(x){if(x.k==='text') applyStyleTo(x,vid);});
            markDirty();renderSlide();showFmt();
            menu.hidden=true;
            toast('“'+look.label+'” added to '+(d.label||base),4000);
          });
          familyHost.appendChild(b);
        });
      }
      var listed={};
      styleOrder().forEach(function(id){
        if(listed[id]||parentOf(id)) return;
        listed[id]=1;
        var family=document.createElement('div');
        family.className='jv-style-family';
        var head=document.createElement('div');
        head.className='jv-style-family-head';
        family.appendChild(head);
        /* The main specimen is the main action: it previews on hover and
           applies on click, like every effect in Animation. */
        familyHost=head;styleRow(id,false);
        var children=document.createElement('div');
        children.className='jv-style-family-children';children.hidden=true;
        familyHost=children;
        variantsOf(id).forEach(function(v){
          if(listed[v]) return;
          listed[v]=1;styleRow(v,true);
        });
        if(isHeadingStyle(id)) presetRows(id);
        if(children.childElementCount){
          var expand=document.createElement('button');
          expand.type='button';expand.className='dbtn jv-style-expand';
          expand.setAttribute('aria-expanded','false');
          expand.innerHTML=bic('styles')+'<span>Looks</span>';
          expand.title='Show variations of '
            +((styleDef(id)||{}).label||id);
          expand.addEventListener('click',function(e){
            e.stopPropagation();
            var open=children.hidden;
            children.hidden=!open;
            expand.setAttribute('aria-expanded',open?'true':'false');
            expand.classList.toggle('on',open);
          });
          head.appendChild(expand);
          family.appendChild(children);
        }
        menu.appendChild(family);
      });
      familyHost=menu;
      styleOrder().forEach(function(id){
        if(listed[id]) return;      /* an orphaned variation, if any */
        listed[id]=1;styleRow(id,false);
      });
      /* The button that makes a variation. It is offered against the type
         the selected box already wears, which is the only time "a
         variation of Heading 1" means anything, and it starts from the
         box, so the look just built by hand becomes the variation. A
         variation records only what differs from its parent, so changing
         Heading 1 later still moves this one. */
      if(curId){
        var mkv=document.createElement('button');
        mkv.className='dbtn vw-opt';
        mkv.innerHTML=bic('plus')+' New style based on '
          +esc(styleDef(curId).label);
        mkv.title='Save this box’s look as a new style';
        mkv.addEventListener('click',function(e){
          e.stopPropagation();
          menu.hidden=true;
          var s5=pres.slides[cur],a5=annotByIdx(s5,selAnnot);
          if(!a5||!a5.style) return;
          var base=a5.style;
          askText({title:'New variation of '+styleDef(base).label,
            label:'Name',value:'',ok:'Save',
            note:'Changes to '+styleDef(base).label+' still reach the '
              +'variation'},function(nm){
          if(nm===null) return;
          nm=String(nm).trim();
          if(!nm){toast('A variation needs a name');return;}
          var v=addVariant(nm,base);
          if(!v){toast('Could not make that variation');return;}
          /* only the differences, read by the helper both entry points
             share */
          var p=styleDef(base);
          var o=variantDeltaFrom(a5,base,null);
          if(Object.keys(o).length) deckStyles()[v.id]=o;
          applyStyleTo(a5,v.id);
          markDirty();renderSlide();showFmt();
          toast('\u201c'+nm+'\u201d (a '+p.label+' variation)',6000);
          });
        });
        menu.appendChild(mkv);
      }
      menuHead(menu,'this '+(kindWord(presKind(pres))||'presentation'));
      /* "Update style from this box" is Save as ... style on the row,
         beside this button, so it is not offered twice */
      var all=document.createElement('button');
      all.className='dbtn vw-opt';
      all.innerHTML=bic('inherit')+' Apply to all headings';
      all.title='Copy this look to Title and Headings 1–3, keeping their sizes';
      all.addEventListener('click',function(e){
        e.stopPropagation();
        var s4=pres.slides[cur],a4=annotByIdx(s4,selAnnot);
        if(!a4){overlayHide(menu);return;}
        headingStyles().forEach(function(id){
          /* Not the variations. This flattens weight, slant, face and
             colour across every heading, which is exactly what a variation
             exists to differ in, so one press would erase every variation
             in the deck. Their parents are in this same list, and moving a
             parent moves its family. */
          if(parentOf(id)) return;
          var d4=deckStyles()[id]||{};
          /* Size is what makes a heading level a level, so it is the one
             thing this does not flatten, and it is not written either:
             writing the built-in size here would pin every heading on a
             poster to the 16:9 ladder, over the sheet's own scale. An
             override that has a size keeps it. */
          d4.label=styleDef(id).label;
          /* the box's ground and edge travel with its colour */
          var look4=styleFromBox(a4);
          ['b','i','font','color','bg','bdc'].forEach(function(k){
            if(look4[k]!==undefined) d4[k]=look4[k]; else delete d4[k];});
          deckStyles()[id]=d4;
        });
        restyleDeck(headingStyles());
        menu.hidden=true;
        toast('Every heading in this presentation now matches');
      });
      menu.appendChild(all);
      /* the same idea as the row above it, opened out: any type rather
         than the four headings, any property set rather than all of them,
         any slides rather than the whole deck. It is repeated here as well
         as in Arrange because this is where the one-click version lives,
         and that is where people will look for the fuller one. */
      var more=document.createElement('button');
      more.className='dbtn vw-opt';
      /* named for what it does, as the Match menu names it */
      var a6=annotByIdx(pres.slides[cur],selAnnot);
      var kind6=a6?typeLabel(typeKeyOf(a6),false,a6):'object of this kind';
      more.innerHTML=bic('inherit')+' '+esc('Make every '+kind6
        +' match this');
      more.title='Choose what is matched, and on which slides';
      more.addEventListener('click',function(e){
        e.stopPropagation();
        menu.hidden=true;
        if(typeof window.SemDeckApplyDlg==='function')
          window.SemDeckApplyDlg();
      });
      menu.appendChild(more);
    }
    /* walk the whole deck and re-stamp anything wearing these styles.
       This was a byte-for-byte copy of restyleAll with the "no ids means
       everything" branch removed; now that restyleAll takes a slide scope
       there is a real reason not to keep two of them drifting apart, so
       this is a name kept for its callers and nothing more. */
    function restyleDeck(ids){
      return restyleAll(ids,null);
    }
    var btn=$('#fmt-style-tx');
    if(btn) btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(!menu.hidden){overlayHide(menu);return;}
      build();
      overlayShow(btn,menu);       /* on the overlay stack */
      floatMenu(btn,menu);
    });
    menu.addEventListener('mouseleave',function(){pvEnd(false);});
  })();
  /* ---- The type, saved and applied, on the row ----
     "The type" is the style the box wears. A caption tied to a figure is
     a caption whatever it wears, so a tied caption with no style saves as
     the Caption style, and "all captions" is every box wearing Caption
     and every tied caption. A box wearing no style has no type to apply
     to others: its Save makes a new style from it.

     Save writes the box's look into the style (promoteStyleFromBox, the
     one promoter) and re-stamps every box wearing it; a new caption
     starts in it (addCaption). Apply to all copies the box's look (never
     its place, width or words) onto every box of the type on the slides
     asked for, as Match does, in one undo step. */
  var STYLE_LOOK=['size','font','b','i','u','strike','align','lh','pspace',
    'paft','ind','arc','color','bg','bgc','bdc','bw','op','shadow',
    'chs','tol','tsh','tgl','style'];
  function styleKin(a){
    if(!a||a.k!=='text') return null;
    var id=(a.style&&STYLE_DEFAULTS[a.style])?a.style:(a.capOf?'caption':'');
    if(!id) return {id:'',label:'',word:''};
    var d=styleDef(id)||{},cap=id==='caption';
    return {id:id,label:d.label||id,
      word:cap?'captions':((d.label||id)+' boxes'),
      one:cap?'caption':((d.label||id)+' box'),
      has:function(x){
        return !!x&&x.k==='text'&&(x.style===id||(cap&&!!x.capOf&&!x.style));}};
  }
  /* the row's three, named for the type the selected box is */
  function styleKinSync(a){
    var k=styleKin(a); if(!k) return;
    var tb=$('#fmt-style-tx'),nm=tb&&tb.querySelector('.fmt-typename');
    var sd=a.style?styleDef(a.style):null;
    var word=sd?sd.label:(a.capOf?'Caption':'Plain');
    if(nm&&nm.textContent!==word) nm.textContent=word;
    if(tb) tb.title=(sd?('This box uses the '+sd.label+' style'):
      a.capOf?'A caption with no style':
      'This box has no text style');
    var sv=$('#fmt-stylesave'),ap=$('#fmt-styleall'),ac=$('#fmt-styleall-caret');
    if(sv){
      var w1=sv.querySelector('.fmt-typeword');
      var t1=k.id?k.label:'a new';
      if(w1&&w1.textContent!==t1) w1.textContent=t1;
      sv.title=k.id
        ?'Change the '+k.label+' style to look like this box'
        :'Make a new text style from this box';
    }
    if(ap){
      var w2=ap.querySelector('.fmt-typeword');
      var t2=k.id?k.word:'boxes of this style';
      if(w2&&w2.textContent!==t2) w2.textContent=t2;
      ap.disabled=!k.id;
      ap.title=k.id
        ?'Give all '+k.word+' this look'
        :'This box has no style yet';
    }
    if(ac) ac.disabled=!k.id;
  }
  /* every box of the type on these slides takes this box's look */
  function styleApplyAll(scope,from,to){
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot),k=styleKin(a);
    if(!k||!k.id){toast('Select a text box that uses a text style first');
      return;}
    var n=0,N=(pres.slides||[]).length;
    (pres.slides||[]).forEach(function(sl,si){
      if((scope==='slide'&&si!==cur)||slideReadOnly(sl)) return;
      if(scope==='range'&&(slideNo(si)<from||slideNo(si)>to)) return;
      (sl.annots||[]).forEach(function(x){
        if(x===a||lockedAll(x)||!k.has(x)) return;
        STYLE_LOOK.forEach(function(p){matchProp(a,x,p);});
        if(x.k==='text') runSizesOff(x);
        n++;
      });
    });
    if(!n){
      toast('No other '+k.word+' '+(scope==='slide'?'on this slide'
        :scope==='range'?('on slides '+from+' to '+to)
        :'in this presentation'));
      return;
    }
    markDirty();refresh();
    toast(n+' '+(n===1?k.one:k.word)
      +' now look like this one'
      +(scope==='slide'?' on this slide':scope==='range'
        ?(' on slides '+from+'–'+to):(N>1?' across the '
        +'presentation':''))+'. Ctrl+Z undoes it',6000);
  }
  function styleKinCount(k,scope){
    var n=0,s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
    (pres.slides||[]).forEach(function(sl,si){
      if((scope==='slide'&&si!==cur)||slideReadOnly(sl)) return;
      (sl.annots||[]).forEach(function(x){
        if(x!==a&&!lockedAll(x)&&k.has(x)) n++;});
    });
    return n;
  }
  function styleSaveNow(){
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot),k=styleKin(a);
    if(!k){toast('Select a text box first');return;}
    if(k.id){
      if(!a.style) a.style=k.id;
      promoteStyleFromBox(a,true);
      toast('“'+k.label+'” saved for every box using it',5000);
      return;
    }
    askText({title:'New text style',label:'Name',value:'',
      ok:'Save',note:'The style copies the look of this text box'},
      function(nm){
      if(nm===null) return;
      nm=String(nm).trim();
      if(!nm){toast('A style needs a name');return;}
      var t=addCustomType(nm,'body');
      if(!t){toast('Could not make that style');return;}
      a.style=t.id;
      promoteStyleFromBox(a,true);
      toast('“'+nm+'” saved',6000);
    });
  }
  function styleKinBoot(){
    var sv=$('#fmt-stylesave'),ap=$('#fmt-styleall'),
      ac=$('#fmt-styleall-caret'),menu=$('#fmt-styleall-menu');
    if(sv) sv.addEventListener('click',function(e){
      e.stopPropagation();styleSaveNow();});
    if(ap) ap.addEventListener('click',function(e){
      e.stopPropagation();styleApplyAll('deck');});
    if(!ac||!menu) return;
    function build(){
      menu.innerHTML='';
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot),k=styleKin(a);
      if(!k||!k.id) return;
      var N=slideCount();
      menuHead(menu,'Give this look to the other '+k.word);
      /* only the choices that reach a box: no greyed rows */
      function row(txt,tip,fn,dis){
        if(dis) return;
        var b=document.createElement('button');
        b.type='button';b.className='dbtn vw-opt';b.textContent=txt;
        b.title=tip;
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(menu);fn();});
        menu.appendChild(b);
      }
      var nS=styleKinCount(k,'slide'),nD=styleKinCount(k,'deck');
      row('On this slide','The '+nS+' other '+(nS===1?k.one:k.word)
        +' on slide '+slideNo(cur),
        function(){styleApplyAll('slide');},!nS);
      row('On some slides','Choose which slides',function(){
          askText({title:'Apply to the '+k.word+' in a range of slides',
            what:'Every '+k.label+' box on these slides takes this box’s '
              +'look.',
            rows:[{k:'from',label:'From slide',type:'number',value:slideNo(cur),
                min:1,max:N,step:1},
              {k:'to',label:'To slide',type:'number',value:N,
                min:1,max:N,step:1}],ok:'Apply'},function(v){
            if(!v) return;
            var f=Math.max(1,Math.min(N,Math.round(+v.from||1)));
            var t=Math.max(1,Math.min(N,Math.round(+v.to||N)));
            if(t<f){var sw=f;f=t;t=sw;}
            styleApplyAll('range',f,t);
          });
        },N<2);
      row('In the whole presentation','The '+nD+' other '
        +(nD===1?k.one:k.word)+' on every slide',
        function(){styleApplyAll('deck');},!nD);
      if(!nD) menu.appendChild(pfEl('div','pfp-hint','No other '+k.word
        +' in this presentation yet'));
    }
    ac.addEventListener('click',function(e){
      e.stopPropagation();
      if(!menu.hidden){overlayHide(menu);return;}
      build();
      overlayShow(ac,menu);floatMenu(ac,menu);
    });
  }
  /* keep it where it is: the position lock, the same flag the Layers
     pane's pin sets, toggled from the row */
  onBtn('#fmt-lock',function(){
    /* One answer for the whole selection, read off the primary the way
       the button's own pressed state is. Toggling each item on its own
       would swap a mixed selection's locks. */
    var s0=pres.slides[cur],a0=annotByIdx(s0,selAnnot);
    var pin=!(a0&&lockMode(a0)==='pos');
    var full=0,n=0;
    fmtApply(function(a){
      /* a full lock is the pane's to take off: this button only ever
         pins or unpins the position */
      if(lockMode(a)==='all'){full++;return;}
      n++;
      if(pin) a.lock='pos'; else delete a.lock;});
    if(full&&!n) toast('Fully locked');
    else toast((pin?'Position locked':'Position unlocked')
      +(n>1?' for '+n+' objects':''));
  });
  /* the button applies the kind you last chose in its own gallery, so the
     second bullet list you make is the kind you wanted rather than a
     disc again */
  var lastBullet='bullet',lastNumber='number';
  onBtn('#fmt-bullets',function(){listApply(lastBullet);});
  onBtn('#fmt-numbers',function(){listApply(lastNumber);});
  /* the two galleries: every kind drawn as three lines with its own
     marker, from the one table the renderer reads */
  function listGalleryBoot(){
    /* the two doors are written out rather than looped: wireMenuToggle
       takes id strings and does $('#'+arg), and the contract test
       insists on seeing literals so an element can never be passed */
    var galleries=[
      {w:wireMenuToggle('fmt-bulletswrap','fmt-bullets-caret',
        'fmt-bullets-menu'),ord:0},
      {w:wireMenuToggle('fmt-numberswrap','fmt-numbers-caret',
        'fmt-numbers-menu'),ord:1}];
    galleries.forEach(function(g){
        var w=g.w;
        if(!w) return;
        LIST_KINDS.filter(function(k){return !!k[3]===!!g.ord;})
          .forEach(function(k){
            var o=document.createElement('button');
            o.className='sh-opt ls-opt';
            o.title=k[1];o.setAttribute('aria-label',k[1]);
            o.dataset.list=k[0];
            var prev=document.createElement('span');
            prev.className='ls-prev';
            [1,2,3].forEach(function(n){
              var row=document.createElement('span');
              row.className='ls-row';
              var m=document.createElement('span');
              m.className='ls-mark';m.textContent=listMarker(k[0],n);
              var bar=document.createElement('span');
              bar.className='ls-bar';
              row.appendChild(m);row.appendChild(bar);
              prev.appendChild(row);
            });
            o.appendChild(prev);
            var t=document.createElement('span');
            t.className='sh-opt-t';t.textContent=k[1];
            o.appendChild(t);
            o.addEventListener('click',function(e){
              e.stopPropagation();
              if(g.ord) lastNumber=k[0]; else lastBullet=k[0];
              /* picking a kind turns the list on as well, so a gallery
                 does not need the button pressed first. It acts on the
                 paragraphs the caret is in while you type (paraCmd);
                 restyling the whole box behind the editor's back would be
                 overwritten by the editor's own commit of the old
                 words. */
              paraCmdL(function(p){paraListSet(p,k[0]);});
              overlayHide(w.menu);
            });
            w.menu.appendChild(o);
          });
        /* PowerPoint's Bullets and Numbering..., at the foot of the
           gallery: the marker's colour and size, and for a numbered list
           where it starts */
        var more=document.createElement('button');
        more.type='button';more.className='dc-mi ls-more';
        more.textContent=g.ord?'Numbering options'
          :'Bullet options';
        more.title=g.ord?'Number colour, size and start':'Colour and size of the bullets';
        more.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(w.menu);
          listOptions(!!g.ord);
        });
        w.menu.appendChild(more);
        if(g.ord) listNumRows(w.menu);
      });
  }
  /* at the foot of the Numbered gallery, Word's three: the list the caret
     is in starts again, goes on from the list above, or starts at a
     number typed. They act on the paragraph the caret is in, so they ask
     for one */
  var LIST_NUMS=[['restart','Restart at 1'],
    ['continue','Continue the list above'],['at','Start at\u2026']];
  function listNumRows(menu){
    LIST_NUMS.forEach(function(k){
      var b=document.createElement('button');
      b.type='button';b.className='dc-mi ls-more ls-num';
      b.dataset.num=k[0];b.textContent=k[1];
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(menu);listNumDo(k[0]);});
      menu.appendChild(b);
    });
  }
  function listNumAt(el){
    var s=window.getSelection();
    if(!el||!s||!s.rangeCount) return -1;
    var r=s.getRangeAt(0),p=paraAt(el,r.startContainer,r.startOffset);
    return p?paraEls(el).indexOf(p):-1;
  }
  function listNumDo(how){
    var el=activeTextEditable(),at=listNumAt(el);
    if(at<0){toast('Put the caret in a numbered list first');return;}
    var all=paraEls(el).map(paraAttrs);
    if(!listRunOf(all,at)){toast('Put the caret in a numbered list first');return;}
    function put(n){
      var id='l'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
      var els=paraEls(el),set=listRenumber(els.map(paraAttrs),at,how,n,id);
      if(!set){toast('There is no numbered list above');return;}
      var ks=Object.keys(set).map(Number);
      paraEdit(el,ks.map(function(k){return els[k];}),function(p,i){
        var v=set[ks[i]];
        if(!v) return;
        p.ln=v.ln;p.start=v.start;
        if(v.list) p.list=v.list;
      });
      if(typeof lbSettleSoon==='function'&&isLogbook()) lbSettleSoon(0);
    }
    if(how!=='at'){put(0);return;}
    var now=parasMarks(all)[at].n,keep=keepTypingAt(el);
    askText({title:'Start numbering at',
      rows:[{k:'n',label:'Number of this paragraph',type:'number',
        value:now||1,min:1,max:999,step:1}],ok:'Start here'},function(v){
      keep(function(el2){
        el=el2;
        var n=v?Math.round(+v.n):0;
        if(n>=1&&n<=999) put(n);
        else if(v) toast('A number from 1 to 999');
      });
    });
  }
  /* a question closes the box being typed in: the box and the caret put
     back, then `fn` with the box's element */
  function keepTypingAt(el){
    var item=el.closest?el.closest('.an-item[data-idx]'):null;
    var idx=item?item.getAttribute('data-idx'):null,at=caretAt(el);
    var log=el.classList.contains('lb-tx');
    return function(fn){
      var nt=el;
      if(log) nt=lbEnsureEditor();
      else if(!el.isConnected||!el.isContentEditable){
        var layer=stage.querySelector('.annot-layer');
        nt=layer&&layer.querySelector('.an-item[data-idx="'+idx+'"] .an-tx');
        if(nt&&nt._beginEdit) nt._beginEdit();
      }
      if(!nt) return;
      nt.focus();caretPut(nt,at);fn(nt);
    };
  }
  /* One form for both galleries. It acts on every selected text box; one
     that is not a list yet becomes one of the gallery's kind, since "the
     bullets' colour" of a box with no bullets means "these bullets", as in
     PowerPoint. It acts on paragraphs, like the buttons: the ones the
     caret is in while you type (read before the form opens, since the
     form takes the focus and the editor closes behind it), or all of them
     with the box selected. The colour, the size and the start ride on
     each paragraph, so typing a plain line after the list, or taking one
     item out of it, does not take them off the rest. */
  var LIST_SIZES=[[0.75,'75% of the words'],[1,'The words\u2019 size'],
    [1.25,'125%'],[1.5,'150%']];
  function listOptions(ord){
    var s2=pres.slides[cur],a0=annotByIdx(s2,selAnnot);
    if(!a0||a0.k!=='text'||a0.md){toast('Select a text box first');return;}
    var n0=textAt(s2,a0); if(!(n0>0)) n0=0;
    var el=activeTextEditable(),only=null;
    if(el){
      var all=paraEls(el);
      only=paraTouched(el).map(function(e){return all.indexOf(e);});
    }
    var ps=parasOf(a0,n0),mk=parasMarks(ps);
    var at=-1;
    ps.forEach(function(p,i){
      if(at<0&&p.list&&listIsOrdered(p.list)===ord&&(!only||only.indexOf(i)>=0))
        at=i;});
    var p0=at>=0?ps[at]:paraNew(),num=at>=0?mk[at].n:1;
    var rows=[
      {k:'col',label:'Colour',type:'color',
       value:p0.lc?tokVal(p0.lc):'',clear:true,
       clearTitle:'The words\u2019 own colour'},
      {k:'sz',label:'Size',type:'select',value:String(p0.ls||1),
       options:LIST_SIZES.map(function(p){return [String(p[0]),p[1]];})}];
    if(ord) rows.push({k:'start',label:'Start at',type:'number',
      value:num||1,min:1,max:999,step:1});
    askText({title:ord?'Numbering':'Bullets',
      what:ord?('How the numbers look, and where they start'
        +(only?', for the paragraph'+(only.length===1?'':'s')
        +' you were in.':'.'))
        :(only?'For the paragraph'+(only.length===1?'':'s')
        +' you were in.':''),
      rows:rows,ok:'Apply'},function(v){
      if(!v) return;
      var fam=ord?(lastNumber||'number'):(lastBullet||'bullet');
      var sz=parseFloat(v.sz);
      var st=Math.max(1,Math.min(999,Math.round(+v.start||1)));
      fmtApply(function(a){
        if(only&&a!==a0) return;
        parasEdit(a,function(p,i,pg){
          if(only&&(pg!==n0||only.indexOf(i)<0)) return;
          if(!p.list||listIsOrdered(p.list)!==ord) paraListSet(p,fam);
          p.lc=v.col||'';
          p.ls=(sz&&sz!==1)?sz:0;
          /* a start of 1 where the numbers already start at 1 says
             nothing; anywhere else it is a restart */
          if(ord) p.start=(st===1&&num===1)?0:st;
        });
      });
    });
  }
  /* which kind is on, marked in whichever gallery owns it */
  function listGallerySync(lst){
    /* the two galleries are on the ribbon: asked there, not of the page
       with its notebooks */
    $$('.ls-opt',$('#edit-tools')||deckEl).forEach(function(o){
      /* written only where it changes: both the selection and the caret
         ask, and every tile rewritten each time was 10 ms at 4x */
      var v=(o.dataset.list===lst).toString();
      if(o.getAttribute('aria-pressed')!==v) o.setAttribute('aria-pressed',v);
    });
  }
  /* the four alignments, as buttons */
  ALIGNS.forEach(function(p){
    onBtn('#fmt-al-'+p[0],function(){
      keepTyping(function(){paraApply('a:'+p[0]);});});
  });
  /* An alignment made while typing leaves you typing. The box is redrawn
     by the change, so the caret would go with the old node and the next
     key (after Ctrl+E, say) would go nowhere. The caret's place is read as
     a character offset before, and put back in the new box after. */
  /* a title or a subtitle is typed in as plain text and is kept typing
     too (liveTextEditable); the offsets are caretAt / caretPut, shared
     with the case change */
  function keepTyping(fn){
    var el=liveTextEditable(),td=el?null:liveCell();
    if(td){cellKeep(td,fn);return;}
    if(!el){fn();return;}
    var item=el.closest?el.closest('.an-item[data-idx]'):null;
    var idx=item?item.getAttribute('data-idx'):null;
    var at=caretAt(el);
    fn();
    if(idx==null) return;
    var layer=stage.querySelector('.annot-layer');
    var nt=layer&&layer.querySelector('.an-item[data-idx="'+idx+'"] .an-tx');
    if(!nt||nt===el) return;
    if(nt._beginEdit) nt._beginEdit();
    nt.focus();
    caretPut(nt,at);
  }
  /* Increase / Decrease List Level, PowerPoint's names. They act on the
     paragraph(s) the caret or the selection is in (a bullet or a plain
     paragraph) or, with the box selected, every paragraph in it. At the
     first level Decrease does nothing and the bullet stays; taking the
     bullet off would split the list, restart the numbering and lose every
     marker's colour. */
  function listIndent(out){
    var low=true;
    var how=paraCmdL(function(p){paraLevel(p,out?-1:1);},function(list){
      low=list.every(function(p){return !p.lvl;});
      return null;});
    if(!how){
      toast('Select a text box first');
      return;
    }
    if(out&&low) toast(how==='ed'?'Already at the first level'
      :'Every paragraph is at the first level');
  }
  onBtn('#fmt-indent',function(){listIndent(false);});
  onBtn('#fmt-outdent',function(){listIndent(true);});
  /* the far end of a generated gradient: the same hue taken most of the
     way to transparent, which reads as a wash rather than a second
     colour you did not choose */
  /* the .pptx exporter speaks in two colours, so every gradient written
     here also carries its first and last stop in the old a/b fields */
  function gradSet(a,g){
    var st=gradStops(g);
    /* every offset in 0..1 and the stops in order, sorted in place and
       stably, so a stop dragged past another is still the same object (the
       editor follows it by identity) */
    st.forEach(function(s){
      var o=+s.o;s.o=isFinite(o)?Math.max(0,Math.min(1,o)):0;});
    st.sort(function(p,q){return p.o-q.o;});
    g.stops=st;
    g.a=st[0].c;g.b=st[st.length-1].c;
    a.fill=1;a.grad=g;
    delete a.fillc;delete a.fp;
  }
  /* ---- Which stop the fill menu's colours colour ----
     One stop of the primary's gradient is the selected one: the swatches,
     the deck colours, the recent colours, Any other colour, the eye
     dropper and the hover preview all colour that stop, and the stops
     block at the top of Fill selects it. It is remembered for the shape it
     was picked on (slide and index); any other shape, or several shapes at
     once, starts at the first stop. */
  var GRAD_MAX=10;                /* PowerPoint's own editor stops at ten */
  var gradSel={sig:'',i:0};       /* the stop the Fill menu's colours colour */
  /* the stop selected in each set of stops the stops
     block has shown, for one shape (sig), and the selected stop as last
     painted (last). An undo or a redo puts the stops back in another
     order, and the index gradSel keeps then named a stop nobody touched:
     gradFind finds the stop again from here. (Not the stops a drag passes
     through on the way: no undo or redo lands on those, and gradEdit keeps
     `last` with the dragged stop.) */
  var gradSeen={sig:'',n:0,m:Object.create(null),last:null};
  function gradSeenKey(st){
    return JSON.stringify(st.map(function(s){return [s.o,s.c];}));
  }
  function gradSeenNote(a){
    if(gradDragging) return;
    var sig=cur+':'+selAnnot,st=gradStops(a.grad),i=gradSelIdx(a),k=gradSeenKey(st);
    if(gradSeen.sig!==sig||gradSeen.n>400)
      gradSeen={sig:sig,n:0,m:Object.create(null),last:null};
    if(!(k in gradSeen.m)) gradSeen.n++;
    gradSeen.m[k]=i;
    gradSeen.last={o:st[i].o,c:st[i].c};
  }
  /* after a change from outside the block (an undo, a redo): when the
     stop that was selected is not the one at gradSel's index any more,
     the stop selected when these stops were last shown is selected again.
     True when the selection moved. */
  function gradFind(a){
    var sig=cur+':'+selAnnot,w=gradSeen.last;
    if(gradSeen.sig!==sig||!w) return false;
    var st=gradStops(a.grad),i=gradSelIdx(a),s=st[i];
    if(s&&s.o===w.o&&s.c===w.c) return false;
    var k=gradSeen.m[gradSeenKey(st)];
    if(k==null||k===i||k>=st.length) return false;
    gradSel={sig:sig,i:k};
    return true;
  }
  function gradSelIdx(a){
    var n=gradStops(a&&a.grad).length; if(!n) return 0;
    if(selSet.length>1) return 0;                 /* several shapes: the first stop */
    if(gradSel.sig!==cur+':'+selAnnot) return 0;
    return Math.max(0,Math.min(n-1,gradSel.i|0));
  }
  /* a shape that draws its gradient: not an open shape, a glyph or a line icon */
  function gradDrawn(a){
    return isShp(a)&&!SHAPE_OPEN[a.shape]&&!SHAPE_GLYPH[a.shape]
      &&!(typeof lineIcon==='function'&&lineIcon(a.shape));
  }
  /* the primary, when the Fill menu is colouring a gradient's stop; else null */
  function gradPrimary(){
    if(cpNext||!pres||!pres.slides) return null;
    var a=annotByIdx(pres.slides[cur],selAnnot);
    return (a&&a.grad&&gradDrawn(a))?a:null;
  }
  /* the colour between two stops at t: the same string when both are the
     same (a token stays a token), otherwise a literal colour. A colour
     that does not parse (the old 'transparent') is the other one at no
     opacity, which is what a browser draws between them. */
  function gradLerp(c1,c2,t){
    if(c1===c2) return c1;
    var p=parseColor(tokVal(c1)),q=parseColor(tokVal(c2));
    if(!p&&!q) return c1;
    if(!p) p={r:q.r,g:q.g,b:q.b,a:0};
    if(!q) q={r:p.r,g:p.g,b:p.b,a:0};
    t=Math.max(0,Math.min(1,+t||0));
    function m(u,v){return u+(v-u)*t;}
    return toStr({r:Math.round(m(p.r,q.r)),g:Math.round(m(p.g,q.g)),
      b:Math.round(m(p.b,q.b)),a:Math.round(m(p.a,q.a)*100)/100});
  }
  /* one edit of the primary's stops: fn(stops, i) changes the stops (in
     order, i the selected one) and may return the stop to select; sorted
     by gradSet, and gradSel follows the stop through the sort */
  function gradEdit(fn,quiet){
    var p=annotByIdx(pres.slides[cur],selAnnot);
    fmtApply(function(x){
      if(x!==p||!x.grad||!gradDrawn(x)) return;
      var g=deep(x.grad),st=gradStops(x.grad).map(deep),i=gradSelIdx(x),t=st[i];
      /* (old data may be out of order: "the next stop" is the next along) */
      st.sort(function(u,v){return (+u.o||0)-(+v.o||0);});
      i=st.indexOf(t);
      var pick=fn(st,i)||t;
      g.stops=st;gradSet(x,g);
      var k=st.indexOf(pick);
      gradSel={sig:cur+':'+selAnnot,i:k<0?Math.min(i,st.length-1):k};
      /* the block's own edit chose the stop: gradFind leaves it */
      if(gradSeen.sig===gradSel.sig){
        var sw=st[gradSel.i];gradSeen.last={o:sw.o,c:sw.c};}
    },quiet);
  }
  function gradPartner(col){
    var c=parseColor(tokVal(col));
    if(!c) return '#00000000';
    return 'rgba('+clamp255(c.r)+', '+clamp255(c.g)+', '+clamp255(c.b)
      +', 0.06)';
  }
  $$('#et-fmt .swbg:not(.sw-custom)').forEach(function(sw){
    sw.addEventListener('click',function(){
      var m=sw.closest('.sw-menu');
      applyColourTarget((m&&m.dataset.colorTarget)||'fill',sw.dataset.c);
    });
  });

  /* ---------- professional colour picker: hex / rgb / rgba + alpha + a
     recent-colours strip. Text swatches and the fill swatches each get a
     rainbow "＋" chip that opens it; any CSS colour string is accepted. ---- */
  var cpEl=$('#color-pop'), cpTarget='text', cpRGBA={r:57,g:169,b:192,a:1};
  /* The picker previews only once it has been moved. Mounting it seeds
     cpRGBA and syncs, and a sync that previewed would paint an item that
     has no colour of its own with the picker's fallback cyan and mark Cyan
     as its colour. */
  var cpArmed=false;
  /* where it lives when it is not part of a menu */
  var cpHome=cpEl?cpEl.parentNode:null;
  /* ---- The highlighted words outlive the picker ----
     A box that loses the focus is closed, so a click in Hex, RGB or the
     colour well closes the box under the picker. The live range kept here
     would then point into a box nobody is typing in, colorSelection would
     decline, and Apply would fall through to the whole box. So the words
     are kept as character offsets, which survive the box being closed and
     drawn again (the mini toolbar's typed size does this too), and the box
     is opened and the same words highlighted before anything is applied to
     them. */
  var cpKeep=null;   /* as fontRunKeep keeps them (32) */
  /* the colour well the picker is serving (cpWellOpen) */
  var cpWell=null;   /* {inp, was: its value, moved: an `input` went out} */
  function cpKeepRun(target){
    if(target!=='text'&&target!=='highlight'){cpKeep=null;return;}
    if(cpKeep) return;
    cpKeep=fontRunKeep(true);
  }
  function cpRunEl(){return cpKeep?keptBox(cpKeep):null;}
  /* true when the box is open with the kept words highlighted */
  function cpRunBack(){
    if(!cpKeep) return false;
    var live=activeTextEditable();
    if(live&&(selectionInside(live)||edIsPage(live))) return true;
    var nt=cpRunEl();
    if(!nt) return false;
    if(nt._beginEdit) nt._beginEdit();
    nt.focus();
    return runRestore(nt,cpKeep.o);
  }
  function clamp255(n){n=Math.round(+n||0);return n<0?0:n>255?255:n;}
  function hex2(n){return ('0'+clamp255(n).toString(16)).slice(-2);}
  function toHex(c){return '#'+hex2(c.r)+hex2(c.g)+hex2(c.b);}
  function toStr(c){
    return c.a>=1?toHex(c):('rgba('+clamp255(c.r)+', '+clamp255(c.g)+', '
      +clamp255(c.b)+', '+(Math.round(c.a*100)/100)+')');
  }
  /* faint fill tint of a shape's colour — parse first so translucent rgba()
     colours work, not just #rrggbb (a hex-suffix concat would corrupt them);
     `alpha` is the tint fraction of 255 (matches the old 0x26 / 0x2b). */
  function shapeFill(col,alpha){
    var c=parseColor(col); if(!c) return 'transparent';
    return 'rgba('+clamp255(c.r)+', '+clamp255(c.g)+', '+clamp255(c.b)+', '
      +(Math.round(c.a*alpha*1000)/1000)+')';
  }
  function parseColor(str){
    if(!str) return null;
    str=String(str).trim();
    var m=str.match(/^#([0-9a-f]{3,8})$/i);
    if(m){
      var h=m[1];
      if(h.length===3) h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
      else if(h.length===4) h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2]+h[3]+h[3];
      if(h.length===6||h.length===8) return {
        r:parseInt(h.slice(0,2),16),g:parseInt(h.slice(2,4),16),
        b:parseInt(h.slice(4,6),16),
        a:h.length===8?parseInt(h.slice(6,8),16)/255:1};
      return null;
    }
    m=str.match(/^rgba?\(([^)]+)\)$/i);
    if(m){
      var p=m[1].split(/[,\s/]+/).filter(Boolean);
      if(p.length>=3){var pa=parseFloat(p[3]);
        return {r:clamp255(parseFloat(p[0])),g:clamp255(parseFloat(p[1])),
          b:clamp255(parseFloat(p[2])),
          a:p.length>3?(isFinite(pa)?Math.max(0,Math.min(1,pa)):1):1};}
    }
    return null;
  }
  /* ---- The square and the rainbow ----
     The browser's colour well opens a window of its own over this menu and
     its Apply button, and takes the focus, which closes the box. These two
     draw in the page, so there is nothing to dismiss, Apply stays in
     reach, and a press on them takes no focus. Hue and saturation are held
     here, not worked out from the colour, because black has neither and a
     drag through it would lose them. */
  var cpHSV={h:190,s:0.7,v:0.75};
  function rgb2hsv(c){
    var r=c.r/255,g=c.g/255,b=c.b/255;
    var mx=Math.max(r,g,b),d=mx-Math.min(r,g,b),h=0;
    if(d){
      if(mx===r) h=((g-b)/d+6)%6;
      else if(mx===g) h=(b-r)/d+2;
      else h=(r-g)/d+4;
    }
    return {h:h*60,s:mx?d/mx:0,v:mx};
  }
  function hsv2rgb(h,s,v){
    function f(n){
      var k=(n+h/60)%6;
      return Math.round(255*v*(1-s*Math.max(0,Math.min(k,4-k,1))));
    }
    return {r:f(5),g:f(3),b:f(1)};
  }
  function cpPadDraw(){
    var pad=$('#cp-pad'),dot=$('#cp-pad-dot'),hd=$('#cp-hue-dot');
    if(!pad||!dot||!hd) return;
    pad.style.setProperty('--cp-h',String(Math.round(cpHSV.h)));
    dot.style.left=(cpHSV.s*100)+'%';
    dot.style.top=((1-cpHSV.v)*100)+'%';
    dot.style.background=toHex(cpRGBA);
    hd.style.left=(cpHSV.h/3.6)+'%';
  }
  function cpFromHSV(from){
    var c=hsv2rgb(cpHSV.h,cpHSV.s,cpHSV.v);
    cpRGBA={r:c.r,g:c.g,b:c.b,a:cpRGBA.a};
    cpSync(from);
  }
  /* a press and a drag, in fractions of the strip. Captured, so a drag
     that leaves the menu is still this drag and its release closes nothing */
  function cpDrag(el,fn){
    if(!el) return;
    el.addEventListener('mousedown',function(e){e.preventDefault();});
    el.addEventListener('pointerdown',function(e){
      if(e.button) return;
      e.preventDefault();e.stopPropagation();
      try{el.setPointerCapture(e.pointerId);}catch(err){}
      function at(ev){
        var r=el.getBoundingClientRect();
        fn(Math.max(0,Math.min(1,(ev.clientX-r.left)/(r.width||1))),
          Math.max(0,Math.min(1,(ev.clientY-r.top)/(r.height||1))));
      }
      function up(){
        el.removeEventListener('pointermove',at);
        el.removeEventListener('pointerup',up);
        el.removeEventListener('pointercancel',up);
      }
      el.addEventListener('pointermove',at);
      el.addEventListener('pointerup',up);
      el.addEventListener('pointercancel',up);
      at(e);
    });
  }
  /* ---- The eye dropper ----
     The same tool as the browser's own, on a button of the menu. The menu
     and the mini toolbar stand aside so everything under them can be
     picked, and the colour goes straight on what the menu colours, as
     PowerPoint's does; Escape brings the menu back with nothing
     changed. */
  function cpEyeDrop(){
    if(!window.EyeDropper) return;
    pvEnd(false);
    /* Chromium keeps the native picker open while the page receives wheel
       input. Route that wheel to the editor's scrolling canvas so a large
       poster is not frozen at the first viewport while sampling. */
    function wheel(e){
      if(!stage) return;
      var dx=e.deltaX,dy=e.deltaY;
      if(e.shiftKey&&!dx){dx=dy;dy=0;}
      stage.scrollBy(dx,dy);e.preventDefault();
    }
    function done(){document.body.classList.remove('cp-dropping');
      window.removeEventListener('wheel',wheel,true);}
    document.body.classList.add('cp-dropping');
    window.addEventListener('wheel',wheel,{capture:true,passive:false});
    var eye;
    try{eye=new window.EyeDropper();}catch(e){done();return;}
    eye.open().then(function(r){
      done();
      var c=parseColor(r&&r.sRGBHex);
      if(!c) return;
      cpRGBA={r:c.r,g:c.g,b:c.b,a:1};
      cpSync('drop');
      cpApply();
    }).catch(function(err){
      done();cpPreview();
      if(!err||err.name!=='AbortError')    /* Escape is not a failure */
        toast('The eye dropper could not open in this window');
    });
  }
  /* ---- An eye dropper in every browser ----
     The browser's own (window.EyeDropper) exists in Chrome and Edge. Where
     there is none, the page samples itself: a crosshair over everything, a
     swatch beside the pointer with the colour under it, a click takes it,
     Escape leaves with nothing changed. What is under the pointer is read
     as the page draws it: a picture, a chart or a clip by its pixel (one
     from another site cannot be read, and the one under it is), a shape by
     its fill or its line, words by their colour, anything else by its
     ground. It goes down the stack until something answers, the page
     itself last. */
  function cpSlideDrop(){
    pvEnd(false);
    var old=$('#cp-slidedrop'); if(old) old.remove();
    var ov=document.createElement('div');
    ov.className='cp-slidedrop';ov.id='cp-slidedrop';
    var chip=document.createElement('div');chip.className='cp-dropchip';
    chip.hidden=true;ov.appendChild(chip);
    var tip=document.createElement('div');tip.className='cp-droptip';
    tip.textContent='Click a colour on the slide, or press Esc to cancel';
    ov.appendChild(tip);
    document.body.appendChild(ov);
    document.body.classList.add('cp-dropping');
    function at(e){
      var c=cpDropAt(e.clientX,e.clientY,ov);
      chip.hidden=!c;
      if(!c) return;
      chip.style.left=(e.clientX+18)+'px';chip.style.top=(e.clientY+18)+'px';
      chip.style.setProperty('--cpc',toStr(c));
      chip.textContent=toHex(c);
    }
    function end(){
      ov.remove();document.body.classList.remove('cp-dropping');
      document.removeEventListener('keydown',key,true);
    }
    function key(e){
      if(e.key!=='Escape') return;
      e.preventDefault();e.stopPropagation();end();cpPreview();
    }
    ov.addEventListener('pointermove',at);
    ov.addEventListener('pointerdown',function(e){e.preventDefault();});
    ov.addEventListener('click',function(e){
      e.preventDefault();e.stopPropagation();
      var c=cpDropAt(e.clientX,e.clientY,ov);
      end();
      if(!c){cpPreview();return;}
      cpRGBA={r:c.r,g:c.g,b:c.b,a:1};
      cpSync('drop');
      cpApply();
    });
    /* a tall poster scrolls under it, as the browser's own lets it */
    ov.addEventListener('wheel',function(e){
      if(!stage) return;
      stage.scrollBy(e.deltaX,e.deltaY);e.preventDefault();
    },{passive:false});
    document.addEventListener('keydown',key,true);
  }
  /* the colour the eye sees there: a see-through fill is blended with
     whatever is under it, down to something solid */
  function cpDropAt(x,y,ov){
    var list=document.elementsFromPoint(x,y),acc=[0,0,0],rem=1,any=false;
    for(var i=0;i<list.length&&rem>0.01;i++){
      var el=list[i];
      if(el===ov||(ov&&ov.contains(el))) continue;
      var c=cpDropEl(el,x,y);
      if(c){
        var a=(c.a==null)?1:Math.max(0,Math.min(1,c.a));
        acc[0]+=c.r*a*rem;acc[1]+=c.g*a*rem;acc[2]+=c.b*a*rem;
        rem*=(1-a);any=true;
      }
      if(el===document.body||el===document.documentElement) break;
    }
    if(!any) return null;
    var k=1/Math.max(0.01,1-rem);
    return {r:Math.round(acc[0]*k),g:Math.round(acc[1]*k),
      b:Math.round(acc[2]*k),a:1};
  }
  function cpDropEl(el,x,y){
    var tag=el.tagName,cs=getComputedStyle(el);
    if(cs.visibility==='hidden'||cs.display==='none') return null;
    if(tag==='IMG'||tag==='CANVAS'||tag==='VIDEO'){
      var px=cpDropPixel(el,x,y,cs);
      if(px) return px;
    }
    /* An object on the slide: what is drawn inside it, which the hit test
       does not see (the editor gives a picture, a chart and a shape's
       outline no pointer events), topmost first */
    if(el.classList&&el.classList.contains('an-item')){
      var inner=cpDropInside(el,x,y);
      if(inner) return inner;
    }
    if(typeof SVGElement!=='undefined'&&el instanceof SVGElement
       &&tag.toLowerCase()!=='svg'){
      var f=cs.fill&&cs.fill!=='none'?parseColor(cs.fill):null;
      if(f&&f.a>0) return {r:f.r,g:f.g,b:f.b,a:1};
      var st=cs.stroke&&cs.stroke!=='none'?parseColor(cs.stroke):null;
      if(st&&st.a>0) return {r:st.r,g:st.g,b:st.b,a:1};
      return null;
    }
    for(var n=el.firstChild;n;n=n.nextSibling){
      if(n.nodeType===3&&n.nodeValue.trim()){
        var tc=parseColor(cs.color);
        if(tc&&tc.a>0) return {r:tc.r,g:tc.g,b:tc.b,a:1};
        break;
      }
    }
    var bg=parseColor(cs.backgroundColor);
    if(bg&&bg.a>0.02) return bg;   /* with its alpha: blended by cpDropAt */
    return null;
  }
  function cpDropInside(el,x,y){
    var kids=el.querySelectorAll(
      'img,canvas,video,path,rect,ellipse,circle,polygon,polyline,line');
    for(var i=kids.length-1;i>=0;i--){
      var k=kids[i],cs=getComputedStyle(k);
      if(cs.visibility==='hidden'||cs.display==='none') continue;
      var tg=k.tagName.toLowerCase();
      if(tg==='img'||tg==='canvas'||tg==='video'){
        var r=k.getBoundingClientRect();
        if(x<r.left||x>r.right||y<r.top||y>r.bottom) continue;
        var px=cpDropPixel(k,x,y,cs);
        if(px) return px;
        continue;
      }
      try{
        var m=k.getScreenCTM&&k.getScreenCTM(); if(!m) continue;
        var pt=new DOMPoint(x,y).matrixTransform(m.inverse());
        if(cs.fill&&cs.fill!=='none'&&k.isPointInFill&&k.isPointInFill(pt)){
          var f=parseColor(cs.fill);
          if(f&&f.a>0){
            var fo=(+cs.fillOpacity>=0?+cs.fillOpacity:1)*(+cs.opacity>=0?+cs.opacity:1);
            return {r:f.r,g:f.g,b:f.b,a:f.a*fo};
          }
        }
        if(cs.stroke&&cs.stroke!=='none'&&k.isPointInStroke
           &&k.isPointInStroke(pt)){
          var sk=parseColor(cs.stroke);
          if(sk&&sk.a>0) return {r:sk.r,g:sk.g,b:sk.b,a:1};
        }
      }catch(e){}
    }
    return null;
  }
  /* the pixel of a picture, a canvas or a clip under the point, drawn as
     the page draws it (object-fit contain, cover or fill); null for one
     another site will not let the page read, or a clear pixel */
  function cpDropPixel(el,x,y,cs){
    try{
      var r=el.getBoundingClientRect();
      if(!r.width||!r.height) return null;
      var W=Math.max(1,Math.round(r.width)),H=Math.max(1,Math.round(r.height));
      var cv=document.createElement('canvas');cv.width=W;cv.height=H;
      var g=cv.getContext('2d');
      var nw=el.naturalWidth||el.videoWidth||el.width||W,
        nh=el.naturalHeight||el.videoHeight||el.height||H;
      var fit=(cs&&cs.objectFit)||'fill',dw=W,dh=H;
      if(fit==='contain'||fit==='cover'||fit==='scale-down'){
        var sc=(fit==='cover')?Math.max(W/nw,H/nh):Math.min(W/nw,H/nh);
        if(fit==='scale-down') sc=Math.min(1,sc);
        dw=nw*sc;dh=nh*sc;
      } else if(fit==='none'){dw=nw;dh=nh;}
      g.drawImage(el,(W-dw)/2,(H-dh)/2,dw,dh);
      var d=g.getImageData(Math.min(W-1,Math.max(0,Math.round(x-r.left))),
        Math.min(H-1,Math.max(0,Math.round(y-r.top))),1,1).data;
      if(d[3]<16) return null;
      return {r:d[0],g:d[1],b:d[2],a:1};
    }catch(e){return null;}
  }
  function cpSync(from){
    if(from) cpArmed=true;
    /* a well has no opacity, nor a field with its own */
    if(cpWell||(cpTarget==='for'&&cpFor&&cpFor.opaque)) cpRGBA.a=1;
    if(from!=='pad'&&from!=='hue'){
      var hv=rgb2hsv(cpRGBA);
      cpHSV={h:hv.s?hv.h:cpHSV.h,s:hv.v?hv.s:cpHSV.s,v:hv.v};
    }
    cpPadDraw();
    var hx=$('#cp-hex'),rg=$('#cp-rgb'),
        al=$('#cp-alpha'),av=$('#cp-aval'),pv=$('#cp-preview');
    if(hx&&from!=='hex') hx.value=cpRGBA.a>=1?toHex(cpRGBA)
      :toHex(cpRGBA)+hex2(Math.round(cpRGBA.a*255));
    if(rg&&from!=='rgb') rg.value='rgba('+clamp255(cpRGBA.r)+', '
      +clamp255(cpRGBA.g)+', '+clamp255(cpRGBA.b)+', '
      +(Math.round(cpRGBA.a*100)/100)+')';
    if(al&&from!=='alpha') al.value=Math.round(cpRGBA.a*100);
    if(av) av.textContent=Math.round(cpRGBA.a*100)+'%';
    if(pv) pv.style.setProperty('--cpc',toStr(cpRGBA));
    if(hx) hx.classList.remove('bad');
    if(rg) rg.classList.remove('bad');
    cpPreview();
  }
  /* the picker previews LIVE on the selected item as the colour changes;
     Apply commits it, closing without applying puts it back */
  function cpPreview(){
    if(!cpEl||cpEl.hidden||!cpArmed) return;
    if(document.body.classList.contains('cp-dropping')) return;
    if(cpWell){cpWellPut();return;}
    if(cpTarget==='highlight') pvMark(toStr(cpRGBA));
    else pvColour(cpTarget,toStr(cpRGBA));
  }
  function cpRenderRecent(){
    var box=$('#cp-recent'); if(!box) return;
    box.innerHTML='';
    recentColors().forEach(function(str){
      var b=document.createElement('button');
      b.className='cp-rsw cp-sw-chk';b.type='button';
      b.title=colorLabel(str);
      b.style.setProperty('--cpc',tokVal(str));
      b.addEventListener('click',function(){
        var c=parseColor(tokVal(str)); if(c){cpRGBA=c;cpSync('recent');}});
      box.appendChild(b);
    });
  }
  function cpCurrentFor(target){
    if(target==='for') return cpFor?(tokVal(cpFor.cur()||'')||cpFor.fallback||null):null;
    var s=pres.slides[cur];
    var a=cpNext?cpNext.a:(s&&selAnnot!==null)?annotByIdx(s,selAnnot):null;
    if(!a) return null;
    if(target==='fill'){
      if(a.k==='cell') return a.bgcol||null;
      /* a shape prefills from its own fill, not the text-box background;
         With a gradient, from the selected stop. A stop that
         names no colour (the old 'transparent') is the stop beside it at
         no opacity, as the browser draws it -- not the picker's opaque
         cyan */
      if(isShp(a)&&a.grad){
        var gst=gradStops(a.grad),gi=gradSelIdx(a),gsc=gst[gi].c;
        if(!parseColor(tokVal(gsc)))
          return gradLerp(gsc,(gst[gi?gi-1:1]||gst[gi]).c,0);
      }
      if(isShp(a)) return a.grad?gradStops(a.grad)[gradSelIdx(a)].c:(a.fill?(a.fillc||(isShapeText(a)?a.bdc:a.color)||null):null);
      return a.bg===0?null:(a.bgc||null);
    }
    if(target==='border') return (a.k==='text'||a.k==='code')?(a.bdc||null)
      :(a.color||null);
    if(target==='highlight') return null;
    return a.k==='cell'?(a.txcol||null):(tblBlockInk(a)||a.color||null);
  }
  /* ---- The picker is a section of the menu ----
     Mounted into whichever colour menu is opening and taken back out when
     it closes, so one element serves both menus and the line panel's
     floating use, and hex, rgb and the transparency slider are not a
     second click behind a chip. */
  function cpMountInline(menu,target){
    if(!cpEl||!menu) return;
    cpWellEnd();        /* a menu reached from the keyboard over a well */
    cpTarget=target;
    cpKeepRun(target);
    var head=$('#cp-head');
    /* with a gradient, the picker colours the selected stop */
    var gp=target==='fill'?gradPrimary():null;
    if(head) head.textContent=gp?'Any other colour for gradient stop '+(gradSelIdx(gp)+1)
      :target==='fill'?'Any other fill'
      :target==='border'?'Any other border colour'
      :target==='highlight'?'Any other highlight':'Any other colour';
    /* the menu carries the recents across its top; a second copy in
       here would be the same row twice */
    var rc=$('#cp-recent'); if(rc) rc.hidden=true;
    var tkr=cpEl.querySelector('.cp-tokrow'); if(tkr) tkr.hidden=true; cpEl.classList.remove('cp-opaque');
    var c0=parseColor(tokVal(cpCurrentFor(target)))
      ||{r:57,g:169,b:192,a:1};
    cpRGBA={r:c0.r,g:c0.g,b:c0.b,a:c0.a};
    cpArmed=false;
    cpEl.classList.add('cp-inline');
    cpEl.style.left='';cpEl.style.top='';
    menu.appendChild(cpEl);
    cpEl.hidden=false;
    cpSync();
  }
  /* the mounted picker starts again from what `target` colours now (another
     gradient stop was selected). It is not mounted again: cpMountInline
     would move the picker to the end of the menu, under the blocks that
     follow it. The two headings name the stop. */
  function cpRefill(target){
    if(!cpEl) return;
    pvEnd(false);
    var c0=parseColor(tokVal(cpCurrentFor(target)))
      ||{r:57,g:169,b:192,a:1};
    cpRGBA={r:c0.r,g:c0.g,b:c0.b,a:c0.a};
    cpArmed=false;
    var gp=target==='fill'?gradPrimary():null,n=gp?gradSelIdx(gp)+1:0;
    var head=$('#cp-head');
    if(head&&gp&&cpTarget===target)
      head.textContent='Any other colour for gradient stop '+n;
    var fh=$('#fmt-fill-head');
    if(fh&&gp) fh.textContent='Colour of gradient stop '+n;
    cpSync();
  }
  function cpUnmount(){
    cpKeep=null;
    if(!cpEl||!cpEl.classList.contains('cp-inline')) return;
    var host=cpEl.parentNode;
    cpEl.hidden=true;
    cpEl.classList.remove('cp-inline');
    if(cpHome) cpHome.appendChild(cpEl);
    /* the mini toolbar's menu was lent to the deck */
    if(host&&host._cpHome){host._cpHome.appendChild(host);host._cpHome=null;}
  }
  /* ---- The colour menus, from outside the ribbon ----
     The same menus as the ribbon's, for the mini toolbar and the right-click
     menu. They live in the ribbon, which may be on another tab or folded, so
     one is lent to the deck while it is open from here. `place` puts it
     somewhere else than under `door`. */
  function cpDoorFromBar(door,mode,place){
    var d=(mode==='fill'||mode==='border')?cpDoors.fill:cpDoors.text;
    if(!d) return;
    if(!d.menu.hidden){overlayHide(d.menu);return;}
    d.menu._cpHome=d.menu.parentNode;
    deckEl.appendChild(d.menu);
    d.open(door,{mode:mode||'text',place:place});
  }
  /* Holding A+ or A- keeps sizing: after a pause the button clicks itself
     every so often until it is let go. The click the release would make
     is swallowed once it has repeated, or the last step would be doubled. */
  function holdRepeat(el){
    if(!el||el._hold) return;
    el._hold=1;
    var t=null,n=0;
    function stop(){clearTimeout(t);t=null;}
    el.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      stop();n=0;
      (function step(){
        t=setTimeout(function(){
          if(el.disabled||!el.isConnected){stop();return;}
          n++;el.click();step();
        },n?90:420);
      })();
    });
    ['pointerup','pointerleave','pointercancel','blur'].forEach(function(ev){
      el.addEventListener(ev,stop);});
    el.addEventListener('click',function(e){
      if(t===null&&n&&e.isTrusted){n=0;e.stopImmediatePropagation();
        e.preventDefault();}
    },true);
  }
  function holdRepeatBoot(){
    holdRepeat($('#fmt-bigger'));holdRepeat($('#fmt-smaller'));
  }
  /* The logbook keeps highlight next to the text colour door. */
  function ribbonHighlightBoot(){
    var ribbonHighlight=$('#fmt-highlight');
    if(!ribbonHighlight) return;
    ribbonHighlight.addEventListener('mousedown',function(e){
      if(activeTextEditable()) e.preventDefault();});
    ribbonHighlight.addEventListener('click',function(e){
      e.stopPropagation();cpDoorFromBar(ribbonHighlight,'highlight');});
  }
  function openColorPop(target,anchor,well){
    if(!cpEl) return;
    if(!well) cpWellEnd();
    /* never a section and a popup at once */
    cpUnmount();
    var rcf=$('#cp-recent'); if(rcf) rcf.hidden=false;
    cpTarget=target;
    cpKeepRun(target);
    var head=$('#cp-head');
    if(head) head.textContent=target==='for'?((cpFor&&cpFor.head)||'Custom colour')
      :target==='fill'?'Custom fill'
      :target==='border'?'Custom border colour'
      :target==='highlight'?'Custom highlight':'Custom colour';
    /* a field with an opacity of its own has no opacity row, and
       the Theme colours row is for a field that can hold a token */
    cpEl.classList.toggle('cp-opaque',target==='for'&&!!cpFor&&!!cpFor.opaque);
    var tkr=cpEl.querySelector('.cp-tokrow');
    if(tkr) tkr.hidden=!(target==='for'&&cpFor&&cpFor.tokens);
    var c0=parseColor(well?well.value:cpCurrentFor(target))
      ||{r:57,g:169,b:192,a:1};
    cpRGBA={r:c0.r,g:c0.g,b:c0.b,a:c0.a};
    cpArmed=false;
    cpRenderRecent();cpSync();
    /* on the overlay stack, inside the swatch menu that opened it: that
       menu stays open under it and both close on Escape, one layer at a
       time */
    overlayShow(anchor,cpEl);
    var r=anchor.getBoundingClientRect(),w=236;
    var ph=cpEl.getBoundingClientRect().height||300;
    var left=Math.max(8,Math.min(r.left,window.innerWidth-w-8));
    var top=r.bottom+8;
    if(top+ph>window.innerHeight-8) top=Math.max(8,r.top-ph-8);
    /* A field's picker stands beside the menu holding its button, level
       with the button, so the menu's other rows stay in view and in reach
       while a colour is chosen (the browser's colour window would cover
       the menu). Under the button only when the window has no room on
       either side. */
    var host=target==='for'&&anchor.closest?anchor.closest('.sh-menu'):null;
    if(host){
      var hr=host.getBoundingClientRect();
      var side=Math.max(8,Math.min(r.top,window.innerHeight-ph-8));
      if(hr.right+8+w<=window.innerWidth-8){left=hr.right+8;top=side;}
      else if(hr.left-8-w>=8){left=hr.left-8-w;top=side;}
    }
    cpEl.style.left=left+'px';cpEl.style.top=top+'px';
  }
  /* ---- The picker for any field ----
     #color-pop as a popup at a button, for a colour that is not a text,
     fill, border or highlight colour (a shadow's is the first). `o` says
     what the colour is for: head (the picker's heading), cur() (the colour
     as stored now), mut(c) (what a pick does to an object: for fmtApply,
     and for the preview through pvShow, so a close without Apply puts the
     colour back), tokens (a Theme colours row, for a field that can hold
     @name), opaque (no opacity row: the field has an opacity of its own)
     and fallback (the colour to start from when there is none). The menu
     holding the button stays open under the picker: Apply, a deck colour
     or Escape closes only the picker, and the focus goes back to the
     button. A browser colour well cannot do this: it is opaque only and
     cannot hold a token. */
  var cpFor=null;   /* {head, cur(), mut(c)->fn(a), tokens, opaque, fallback} */
  function cpOpenFor(anchor,o){
    if(!cpEl||!anchor||!o) return;
    o.anchor=anchor;
    cpFor=o;
    if(o.tokens){
      /* the deck's colours, as the colour menus show them
         (renderTokenSwatches): one chip a colour, by its name */
      var row=cpEl.querySelector('.cp-tokrow');
      if(!row){
        row=document.createElement('div');row.className='cp-tokrow';
        row.hidden=true;
        cpEl.insertBefore(row,$('#cp-recent'));
      }
      row.innerHTML='';
      var lab=document.createElement('span');
      lab.className='fmt-lab';lab.textContent=deckColWord();
      lab.title='Change these in Design \u203a '+deckColWord();
      row.appendChild(lab);
      var t=tokens(),seen={};
      Object.keys(t.c).forEach(function(k){
        var ck=String(t.c[k]).toLowerCase();
        if(seen[ck]) return;
        seen[ck]=1;
        var b=document.createElement('button');
        b.type='button';b.className='sw sw-tok cp-tok';
        b.setAttribute('data-c','@'+k);
        b.style.background=t.c[k];
        var nm=TOKEN_LABELS[k]||k;
        b.title=nm;
        b.setAttribute('aria-label',nm+' (shared colour)');
        b.addEventListener('click',function(e){
          e.stopPropagation();
          var f=cpFor; if(!f) return;
          pvEnd(true);
          if(f.put) f.put('@'+k); else fmtApply(f.mut('@'+k));
          pushRecentColor('@'+k);
          overlayHide(cpEl);
          if(f.anchor.isConnected) f.anchor.focus();
        });
        b.addEventListener('mouseenter',function(){
          if(!cpFor) return;
          pvEnd(true);
          if(cpFor.pv) cpFor.pv('@'+k); else pvShow(cpFor.mut('@'+k));});
        b.addEventListener('mouseleave',function(){pvEnd(false);cpPreview();});
        row.appendChild(b);
      });
    }
    openColorPop('for',anchor);
    fxKeyGuard(cpEl);
    var hx=$('#cp-hex'); if(hx){hx.focus();hx.select();}
  }
  /* ---- Every colour well opens the one picker ----
     The browser's colour window covers the menu, is hard to dismiss, and
     a click off it lands on whatever is underneath. No well was
     rewritten: a click on any <input type=color> is refused in capture,
     which stops the window, and #color-pop opens against that input. The
     input stays the control. Its square shows the colour and it hears what
     it always heard, so each well's own code still works:
     * `input` as the colour moves, with the input's value set first;
     * `input` and `change` on Apply, Enter or the eye dropper;
     * `cancel` on any other close, once the value is back, and only if an
       `input` went out. A colour that was not applied does not stay. A
       well whose `input` writes the deck says how to put that back
       (wellHold).
     It sits above everything a well can sit in (.cp-well, deck.css), with
     the window behind it covered by its own transparent ::before, the same
     trick as a sheet's dimming. A press there has #color-pop for a target
     from outside its box, and closes it and nothing else: a menu or dialog
     holding the well stays open and no control under the press is
     touched. Showing it from the click needs no delay: the overlay owner's
     outside-click keeps a menu whose button was the click. */
  function cpWellOpen(inp,anchor){
    if(!cpEl) return;
    cpWellEnd();
    cpEl.classList.add('cp-well');
    cpWell={inp:inp,was:inp.value,moved:false};
    openColorPop('well',anchor,inp);
    /* a well opened from the keyboard has to get into the picker */
    var hx=$('#cp-hex'); if(hx){hx.focus();hx.select();}
  }
  function cpWellPut(){
    var i=cpWell.inp,v=toHex(cpRGBA);
    if(i.value===v) return;
    i.value=v;cpWell.moved=true;
    i.dispatchEvent(new Event('input',{bubbles:true}));
  }
  /* the picker has closed, by any door */
  function cpWellEnd(){
    if(cpEl) cpEl.classList.remove('cp-well');
    var w=cpWell;cpWell=null;
    if(!w||!w.moved) return;
    w.inp.value=w.was;
    w.inp.dispatchEvent(new Event('cancel'));
  }
  function cpWellApply(){
    var w=cpWell;cpWell=null;     /* so the close puts nothing back */
    var v=toHex(cpRGBA);
    /* closed first: `change` may rebuild the surface round the well */
    overlayHide(cpEl);
    w.inp.value=v;
    w.inp.dispatchEvent(new Event('input',{bubbles:true}));
    w.inp.dispatchEvent(new Event('change',{bubbles:true}));
    pushRecentColor(v);
    if(w.inp.isConnected) w.inp.focus();
  }
  /* for a well whose `input` writes straight to the deck: those keys of `o`
     go back when the picker closes without Apply, and `redraw` shows it */
  function wellHold(inp,o,keys,redraw){
    function hold(){
      return keys.map(function(k){return [k,k in o,o[k]];});
    }
    var was=hold();
    inp.addEventListener('change',function(){was=hold();});
    inp.addEventListener('cancel',function(){
      was.forEach(function(w){
        if(w[1]) o[w[0]]=w[2]; else delete o[w[0]];});
      redraw();
    });
  }
  /* on the ::before, from outside the box */
  function cpOutside(e){
    if(!cpWell||e.target!==cpEl) return false;
    var r=cpEl.getBoundingClientRect();
    return e.clientX<r.left||e.clientX>r.right
      ||e.clientY<r.top||e.clientY>r.bottom;
  }
  function cpWellBoot(){
    if(!cpEl) return;
    document.addEventListener('click',function(e){
      var t=e.target;
      if(!t||t.tagName!=='INPUT'||t.type!=='color') return;
      e.preventDefault();
      cpWellOpen(t,t);
    },true);
    /* where the press began, as sheetOutside asks: words dragged out of Hex
       are let go on this and are not a click off */
    var off=false;
    cpEl.addEventListener('mousedown',function(e){
      off=cpOutside(e);
      if(off) e.preventDefault();
    });
    /* no further, in or off it: what closes on a click outside itself is
       on the document, and the surface holding the well is one of those */
    cpEl.addEventListener('click',function(e){
      /* not for a field's picker either, whose menu stays open under it:
         the overlay owner would find the click outside that menu and close
         it */
      if(!cpWell&&cpTarget!=='for') return;
      e.stopPropagation();
      if(off&&cpOutside(e)) overlayHide(cpEl);
    });
    /* window capture: the Design screen's Escape is on the document with
       the overlay owner's, and would close the screen as well */
    window.addEventListener('keydown',function(e){
      if(e.key!=='Escape'||!cpWell) return;
      e.preventDefault();e.stopImmediatePropagation();
      var i=cpWell.inp;
      overlayHide(cpEl);
      if(i.isConnected) i.focus();
    },true);
  }
  function cpApply(){
    pvEnd(true);
    if(cpWell){cpWellApply();return;}
    var str=toStr(cpRGBA);
    if(cpTarget==='for'){
      var f=cpFor;
      /* or put where the field says (the page's colour) */
      if(f){if(f.put) f.put(str); else fmtApply(f.mut(str));pushRecentColor(str);}
      /* mounted in a menu, the menu goes; a popup, the popup */
      var fhost=(cpEl&&cpEl.classList.contains('cp-inline'))?cpEl.parentNode:null;
      overlayHide(fhost||cpEl);
      if(f&&f.anchor&&f.anchor.isConnected) f.anchor.focus();
      return;
    }
    if(cpTarget==='text'){
      var did=false;
      /* the highlighted words, back in an open box, like the preset
         swatches do; else colour the whole box */
      if(cpRunBack()) try{did=colorSelection(str);}catch(e){did=false;}
      if(!did) fmtApply(textMut(str));
    } else if(cpTarget==='highlight'){
      cpRunBack();
      if(!(highlightSelection(str)||highlightBox(str))){
        toast('Highlight some words first');return;
      }
    } else if(cpNext&&(cpTarget==='fill'||cpTarget==='border'))
      cpNext.put(cpTarget,str);
    else if(cpTarget==='border') fmtApply(boxesOnly(borderMut(str)));
    /* Apply and the eye dropper colour a gradient's selected stop, as the
       swatches do, and do not turn it into a solid */
    else fmtApply(boxesOnly(function(a){
      if(a.k==='cell') a.bgcol=str;
      else if(isShp(a)){ if(a.grad) fillMut(str)(a); else {a.fill=1;a.fillc=str;delete a.grad;delete a.fp;} }
      else if(a.k==='code'){delete a.bg;a.bgc=str;}
      else {a.bg=1;a.bgc=str;delete a.fp;}}));
    pushRecentColor(str);
    /* mounted in a menu, Apply closes the menu -- hiding the section
       inside an open menu would leave a door standing over a hole.
       Not while a gradient's stops are being coloured */
    var host=(cpEl&&cpEl.classList.contains('cp-inline'))
      ?cpEl.parentNode:null;
    if(host&&cpTarget==='fill'&&gradPrimary()&&cpDoors.fill
       &&host===cpDoors.fill.menu){cpDoors.fill.redraw();return;}
    if(host) overlayHide(host); else if(cpEl) overlayHide(cpEl);
  }
  (function(){
    var hx=$('#cp-hex'),rg=$('#cp-rgb'),al=$('#cp-alpha'),eye=$('#cp-drop');
    cpDrag($('#cp-pad'),function(x,y){
      cpHSV.s=x;cpHSV.v=1-y;cpFromHSV('pad');});
    cpDrag($('#cp-hue'),function(x){
      cpHSV.h=Math.min(359.9,x*360);cpFromHSV('hue');});
    if(eye){
      /* the browser's own where there is one, the page's where not */
      eye.addEventListener('click',function(){
        if(window.EyeDropper) cpEyeDrop(); else cpSlideDrop();});
      if(!window.EyeDropper)
        eye.title='Pick a colour from the slide: click it. Esc to cancel';
    }
    /* typed, Enter is Apply */
    [hx,rg].forEach(function(inp){
      if(inp) inp.addEventListener('keydown',function(e){
        if(e.key!=='Enter') return;
        e.preventDefault();e.stopPropagation();cpApply();});
    });
    if(hx) hx.addEventListener('input',function(){
      var v=hx.value.trim(),c=parseColor(v);
      if(c){cpRGBA=c;cpSync('hex');} else hx.classList.toggle('bad',v!=='');});
    if(rg) rg.addEventListener('input',function(){
      var v=rg.value.trim(),c=parseColor(v);
      if(c){cpRGBA=c;cpSync('rgb');} else rg.classList.toggle('bad',v!=='');});
    if(al) al.addEventListener('input',function(){
      cpRGBA.a=(+al.value)/100;cpSync('alpha');});
    /* Apply ends the well's turn before the click reaches cpEl */
    var ap=$('#cp-apply'); if(ap) ap.addEventListener('click',function(e){
      if(cpWell||cpTarget==='for') e.stopPropagation();
      cpApply();});
    /* no rainbow "+" chips: the picker they opened is already the bottom
       of the menu they sat in */
    /* closed from outside (click away, Escape) or by its own buttons:
       either way the preview is put back */
    if(cpEl) new MutationObserver(function(){
      if(cpEl.hidden){
        pvEnd(false);cpWellEnd();
        /* the field's turn is over */
        cpFor=null;cpEl.classList.remove('cp-opaque');
        var tk=cpEl.querySelector('.cp-tokrow'); if(tk) tk.hidden=true;
      }
    }).observe(cpEl,{attributes:true,attributeFilter:['hidden']});
  })();
  var fontSelEl=$('#fmt-font');
  if(fontSelEl){
    /* the picker is built from FONTS so the list, the canvas and the
       .pptx writer can never drift apart */
    /* Keep the native select (it is keyboard friendly and genuinely
       expandable), but group the long face list so it reads as a picker
       rather than a flat wall of names. */
    var fontGroups=[['Common',['sans','serif','mono','system']],
      ['Sans serif',['arial','helvetica','calibri','verdana','tahoma',
        'trebuchet']],
      ['Serif',['times','georgia','cambria','garamond']],
      ['Handwritten',['hand']]];
    /* Each name in its own face, and the recently used ones first. Every
       option is drawn in the face it names (Chrome and Edge draw a list's
       options in their own font), and the faces last used head the list,
       as PowerPoint's Recently Used Fonts do, a typed family too. */
    /* esc() leaves quotes alone, and a typed family's CSS is quoted */
    var attr=function(t){return esc(t).replace(/"/g,'&quot;');};
    var fontOpt=function(id,label){
      return '<option value="'+attr(id)+'" style="font-family:'
        +attr(fontCss(id)||'inherit')+'">'+esc(label)+'</option>';
    };
    var buildFontList=function(){
      var rec=recentFonts();
      /* the brand kit's families head the list */
      var kf=((pres&&pres.kit&&pres.kit.fonts)||[]).map(function(f){
        return kitFontVal(f.name);}).filter(function(x,i,a){
          return x!=='sans'&&a.indexOf(x)===i;});
      fontSelEl.innerHTML=(kf.length?'<optgroup label="Brand kit">'
          +kf.map(function(id){return fontOpt(id,fontLabel(id));}).join('')
          +'</optgroup>':'')
        +(rec.length?'<optgroup label="Recently used">'
          +rec.map(function(id){return fontOpt(id,fontLabel(id));}).join('')
          +'</optgroup>':'')
        +fontGroups.map(function(g){
          var rows=FONTS.filter(function(f){return g[1].indexOf(f.id)>=0;})
            .map(function(f){return fontOpt(f.id,f.label);}).join('');
          return '<optgroup label="'+g[0]+'">'+rows+'</optgroup>';
        }).join('')+'<option value="__custom">Other font</option>';
    };
    fontListRebuild=buildFontList;
    buildFontList();
    /* with words highlighted, the face is theirs, as Bold is */
    var fontKeep=null;
    fontSelEl.addEventListener('mousedown',function(){fontKeep=fontRunKeep(true);});
    fontSelEl.addEventListener('change',function(){
      var v=this.value,fk=fontKeep;fontKeep=null;
      /* a logbook's caret takes its word's font (20 lbCaretWord) */
      var putOk=v!=='__custom'&&fk&&fontRunPut(fk);
      if(putOk&&lbCaretWord(true)==='none'){
        lbNextSet('font',v);pushRecentFont(v);return;}
      if(putOk&&fontSelection(v)){
        pushRecentFont(v);
        if(typeof miniSync==='function') miniSync();
        return;
      }
      if(v==='__custom'){
        askText({title:'Use a font by name',
          label:'Name of the font on this computer',
          placeholder:'Univers, Source Sans Pro',value:'',ok:'Use the font',
          note:'A computer without the font shows another one. PDFs keep '
            +'the font.'},function(typed){
        typed=(typed||'').trim();
        if(!typed){renderControls();return;}
        pushRecentFont(typed);
        fmtApply(function(a){if(wordsTake(a,'font')) a.font=typed;});
        });
        return;
      }
      pushRecentFont(v);
      fmtApply(function(a){
        if(!wordsTake(a,'font')) return;
        if(v==='sans') delete a.font; else a.font=v;
      });
    });
  }
  /* The highlighted words, if any. `a.b` is a fact about the box, so
     pressing Bold with a word selected would embolden the whole paragraph,
     while the browser's own Ctrl+B in the same box emboldens just the
     word. These controls ask the selection first, as the colour control
     does, then a caret in the words (runStyleCaret). With the box only
     selected they act on the box. */
  function onRun(id,cmd,fn){
    var b=$(id); if(!b) return;
    /* keep the caret in the box: a plain click blurs it first and the
       selection is gone before the handler runs. The colour menu uses the
       same guard. */
    b.addEventListener('mousedown',function(e){
      if(activeTextEditable()) e.preventDefault();});
    b.addEventListener('click',function(){
      /* and the words stay highlighted: the browser has drawn them, and a
         redraw would shut the box, as a colour never does */
      if(runStyleSelection(cmd)){
        if(typeof showFmt==='function') showFmt();
        return;
      }
      var s0=pres.slides[cur],a0=annotByIdx(s0,selAnnot);
      /* A logbook's running text is not a box. With no words highlighted,
         B, I and U would make every word of the selected box bold, and in
         a logbook the box selected is the running text, so its object
         would take b/i/u that nothing reads. There, as with Ctrl+B, the
         caret's next words take the look. */
      if(a0&&a0.flow){
        var lt=activeTextEditable(),sl=window.getSelection();
        if(lt&&sl&&sl.rangeCount&&lt.contains(sl.anchorNode)){
          try{document.execCommand('styleWithCSS',false,false);}catch(e){}
          try{document.execCommand(cmd,false,null);}catch(e){}
        }
        if(typeof showFmt==='function') showFmt();
        return;
      }
      /* a caret in a box's words: the word, or the next words typed */
      if(runStyleCaret(cmd)){
        if(typeof showFmt==='function') showFmt();
        return;
      }
      var key={bold:'b',italic:'i',underline:'u',strikeThrough:'strike'}[cmd];
      var on=!(key&&selHave(key));
      fmtApply(function(a){fn(a,on);});
    });
  }
  /* the target state is decided once (what the button shows, inverted), so
     a mixed selection is made uniform rather than every item flipping on
     its own. The words' own marks of that kind come off: the box says it
     for every word in it, so a second press leaves none of them bold. */
  function setFromPrimary(key){
    return function(a,on){
      if(!wordsTake(a,key)) return;
      if(textPages(a).some(function(p){return wordMarked(p.h,key);}))
        parasEdit(a,function(p){p.h=wordUnmark(p.h,key);});
      a[key]=on?1:0;};
  }
  onRun('#fmt-bold','bold',setFromPrimary('b'));
  onRun('#fmt-ital','italic',setFromPrimary('i'));
  onRun('#fmt-under','underline',setFromPrimary('u'));
  onRun('#fmt-strike','strikeThrough',setFromPrimary('strike'));
  /* superscript and subscript are about characters (a whole box raised
     above its own baseline means nothing): the highlighted ones, else the
     next typed at the caret; with neither they say what to do */
  [['#fmt-sup','superscript'],['#fmt-sub','subscript']].forEach(function(p){
    var b=$(p[0]); if(!b) return;
    b.addEventListener('mousedown',function(e){
      if(activeTextEditable()) e.preventDefault();});
    b.addEventListener('click',function(){
      if(runStyleSelection(p[1])){
        if(typeof showFmt==='function') showFmt();
        return;
      }
      var el=activeTextEditable(),sl=window.getSelection();
      if(el&&sl&&sl.isCollapsed&&el.contains(sl.anchorNode)){
        try{document.execCommand('styleWithCSS',false,false);}catch(e){}
        try{document.execCommand(p[1],false,null);}catch(e){}
        if(typeof showFmt==='function') showFmt();
        return;
      }
      toast('Highlight the characters to '
        +(p[1]==='superscript'?'raise':'lower')+' first');
    });
  });
  /* Clear formatting (Ctrl+Space) and the Change case menu, wired from the
     boot sequence. Both keep the caret on mousedown: a click would
     otherwise blur the highlighted words away before the eraser, or a row
     of the menu, could ask for them. */
  function caseClearBoot(){
    [$('#fmt-clear'),$('#fmt-case-btn')].forEach(function(x){
      if(x) x.addEventListener('mousedown',function(e){
        if(liveTextEditable()) e.preventDefault();});
    });
    var b=$('#fmt-clear');
    if(b) b.addEventListener('click',clearFormatting);
  }
  /* the highlighted words lose every look a run can carry and stay
     highlighted; with none highlighted, every selected box's words go
     back to the style it wears -- and a caret in the box is put back
     where it was */
  function clearFormatting(){
    if(clearCaretLine()||clearRunSelection()){
      if(typeof showFmt==='function') showFmt();
      return;
    }
    /* (a logbook's text and a notes page are not a box to clear whole) */
    if(isLogbook()&&(annotByIdx(pres.slides[cur],selAnnot)||{flow:1}).flow
       ||typeof isNotesPage==='function'&&isNotesPage()){
      toast('Click in the words to clear first');return;
    }
    var s=pres.slides[cur]; if(!s) return;
    keepTyping(function(){
      fmtApply(function(a){
        clearBoxLook(a,a===s.tprops?'t':a===s.sprops?'s':'');});
    });
    toast('Formatting cleared');
  }
  /* Only a caret, in a logbook's words or a note's: the line it is in goes
     back to Normal, as in Word; in a table, the cell's words */
  function clearCaretLine(){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!edIsPage(el)
       ||!sel||!sel.rangeCount||!sel.isCollapsed
       ||!el.contains(sel.anchorNode)) return false;
    var p=paraAt(el,sel.anchorNode,sel.anchorOffset);
    if(!p) return false;
    var n=sel.anchorNode.nodeType===1?sel.anchorNode:sel.anchorNode.parentNode,
      cell=n.closest('[data-td]'),box=cell&&p.contains(cell)?cell:p,
      was=edSelTxt(el);
    if(box.textContent){
      var r=document.createRange();r.selectNodeContents(box);
      sel.removeAllRanges();sel.addRange(r);
      clearRunSelection();
      if(was) edSelTxtPut(el,was);
    }
    if(!cell&&p.getAttribute('data-st')) lbStyle('');
    return true;
  }
  function buildCaseRows(){
    var menu=$('#fmt-case-menu'); if(!menu) return;
    menu.innerHTML='';
    CASE_MODES.forEach(function(m){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt case-opt';
      b.id='fmt-case-'+m[0];
      b.textContent=m[1];
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!applyCase(m[0])) toast('Select a text box or some words first');
      });
      menu.appendChild(b);
    });
    var k=document.createElement('div');k.className='case-key';
    k.textContent='Shift+F3 steps through the cases';
    menu.appendChild(k);
  }
  var opRangeEl=$('#fmt-op');
  /* A range fires one `input` per step, so a drag across the opacity
     slider would push about 100 undo entries and flush every real edit out
     of the 50-slot history. This uses fmtApply's `quiet` flag, as the crop
     steppers do: live-preview on input, commit one entry on change. */
  if(opRangeEl){
    opRangeEl.addEventListener('input',function(){
      var pct=Math.max(0,Math.min(100,+this.value));
      fmtApply(function(a){
        if(pct>=100) delete a.op; else a.op=pct/100;},true);
    });
    opRangeEl.addEventListener('change',function(){
      fmtApply(function(){});   /* end of gesture: one undo entry */
    });
  }
  /* ...and typed. The readout is the number: live as you type, one entry
     when it is left */
  var opNumEl=$('#fmt-opval');
  if(opNumEl&&opNumEl.tagName==='INPUT'){
    var opTyped=false;
    opNumEl.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'){e.preventDefault();opNumEl.blur();}
      else if(fileKey(e)) opNumEl.blur();
    });
    opNumEl.addEventListener('input',function(){
      var v=parseFloat(opNumEl.value); if(!isFinite(v)) return;
      var pct=Math.max(0,Math.min(100,v));
      if(opRangeEl) opRangeEl.value=pct;
      opTyped=true;
      fmtApply(function(a){
        if(pct>=100) delete a.op; else a.op=pct/100;},true);
    });
    opNumEl.addEventListener('blur',function(){
      if(!opTyped) return;
      opTyped=false;
      fmtApply(function(){});   /* one undo entry */
    });
  }
  var szInEl=$('#fmt-size'),szKeep=null,szWas='';
  /* the highlight is let go as the box takes the focus: kept here and put
     back for the words to take the size, as the pop-up's box does */
  if(szInEl) szInEl.addEventListener('mousedown',function(){
    var k=fontRunKeep(true);if(k) szKeep=k;});
  if(szInEl) szInEl.addEventListener('blur',function(){
    setTimeout(function(){szKeep=null;},0);});
  /* Escape: the size it said, and the keys back to the words */
  if(szInEl) szInEl.addEventListener('focus',function(){szWas=this.value;});
  if(szInEl) szInEl.addEventListener('keydown',function(e){
    if(e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();
    var k=szKeep;szKeep=null;
    this.value=szWas;
    if(!(k&&fontRunPut(k))) this.blur();
  });
  if(szInEl) szInEl.addEventListener('change',function(){
    var pt=+this.value;
    if(!(pt>0)) return;
    var k=szKeep;szKeep=null;
    var put=k&&fontRunPut(k);
    /* a logbook's caret sizes its word, or what is typed next */
    if(put&&lbCaretWord(true)==='none'){
      lbNextSet('size',sizePt(sizeClamp(ptSize(pt))));return;}
    if(put&&sizeSelection(pt)){
      if(typeof miniSize==='function') miniSize();
      return;
    }
    /* 0.2 pt to 240 pt, or 44% of the page's height (sizeClamp) */
    fmtApply(function(a){
      if(wordsTake(a,'size')) a.size=sizeClamp(ptSize(pt));});
  });
  onFmt('#fmt-rotl',function(a){
    a.rot=(((a.rot||0)-15)%360+360)%360;
    if(!a.rot) delete a.rot;});
  onFmt('#fmt-rotr',function(a){
    a.rot=(((a.rot||0)+15)%360+360)%360;
    if(!a.rot) delete a.rot;});
  /* ---- Clones ----
     A clone is an independent copy: it shares nothing with its source, and
     editing either one never touches the other. Copies that stay linked to
     a definition are a different feature.

     Two gestures, one function:
       Ctrl+D / the Copy button: clone the whole selection with a small
         offset, so the copies are visible instead of hidden exactly under
         their originals;
       Alt-drag: clone in place and drag the copies, leaving the originals
         where they were.

     Groups survive: cloning two members of a group of five gives a pair
     that still moves as one, in a new group, not two loose items and not
     all five. */
  var CLONE_OFF=3;      /* enough to see; small enough to still read as
                           "this, and its copy" */
  /* a duplicate that lands off the bottom-right corner would have to be
     looked for, but an item already out there stays where it was put
     (strays are a supported state, an-offpage) */
  function cloneShift(v,d){
    var n=(v||0)+d;
    return (d>0&&n>96&&(v||0)<=96)?96:n;
  }
  /* Deep-copy a batch and re-issue every identity that means "these
     objects belong together". A two-pass rewrite matters: the caption
     may precede its figure in the array, while its new capOf cannot be
     known until every copied figure has a fresh cap.

     `sourceMeta` is deliberately a snapshot for paste. Looking it up by
     clipFrom later would be wrong after the source slide was moved,
     deleted or its group renamed while the clipboard was still live. */
  function independentCopies(srcs,s,sourceMeta){
    var copies=srcs.map(function(a){return deep(a.stp?stpBare(a):a);});
    if(typeof mkCopies==='function') mkCopies(copies,s);
    var gnext=nextGrp(s),gmap={},capMap={},instMap={},lidMap={},fidMap={};
    copies.forEach(function(cp){
      /* a copied flip book is a book of its own: words tied to a page of
         it name it by fid */
      if(cp.k==='flip'&&cp.fid){
        var nf=flipId();
        fidMap['b'+cp.fid]=nf;cp.fid=nf;
      }
      /* A copy never takes the references. Its label stays only when
         nothing in the project holds those names any more: a cut pasted
         back keeps what refers to it, but a copy of something still there
         is a new thing with no label. */
      var held=function(l){return !(typeof refHeld==='function'&&!refHeld(l));};
      refStripEq(cp,held);   /* the copy of an equation is numbered */
      if(cp.lbl&&held(cp.lbl)) delete cp.lbl;
      if(cp.grp!=null){
        var gk='g'+cp.grp;
        if(gmap[gk]==null) gmap[gk]=gnext++;
      }
      if(cp.cap){
        var oldCap=cp.cap;
        cp.cap=figId();
        /* Existing corrupt decks may already have duplicate cap ids.
           The last figure owns the caption today (capOfFig), so keep
           that deterministic rule while making every copy independent. */
        capMap['f'+oldCap]=cp.cap;
      }
      if(cp.cinst){
        var ik='i'+(cp.cmp||'')+'|'+cp.cinst;
        if(instMap[ik]==null) instMap[ik]=nextCinst();
      }
      /* a copy of a matched object is a new object, not the one the links
         point at. A copy of one that matches matches too: the copy of its
         matched object when that was copied with it, as a caption's tie
         is. */
      if(cp.lid){
        var nl=(typeof lnkMint==='function')?lnkMint():null;
        if(nl) lidMap['l'+cp.lid]=nl;
        if(nl) cp.lid=nl; else delete cp.lid;
      }
    });
    /* pictures that zoom together are, copied together, a set of their own;
       one copied without the others zooms by itself */
    var sets={};
    copies.forEach(function(cp){
      if(cp.sync!=null)
        (sets['z'+cp.sync]=sets['z'+cp.sync]||[]).push(cp);});
    Object.keys(sets).forEach(function(k,n){
      sets[k].forEach(function(cp){
        if(sets[k].length>1) cp.sync=nextSync(s)+n; else delete cp.sync;});});
    copies.forEach(function(cp){
      if(cp.grp!=null) cp.grp=gmap['g'+cp.grp];
      if(cp.capOf){
        var freshCap=capMap['f'+cp.capOf];
        if(freshCap) cp.capOf=freshCap;
        else delete cp.capOf; /* its figure was not copied */
      }
      /* tied to the copy of its book; else to the book it was tied to,
         where that one is on this slide */
      if(cp.anim&&fidMap['b'+cp.anim.sync])
        cp.anim.sync=fidMap['b'+cp.anim.sync];
      if(cp.fb){
        if(fidMap['b'+cp.fb]) cp.fb=fidMap['b'+cp.fb];
        else if(!flipById(s,cp.fb)){delete cp.fb;delete cp.fbf;delete cp.fbm;}
      }
      if(cp.cinst)
        cp.cinst=instMap['i'+(cp.cmp||'')+'|'+cp.cinst];
      if(Array.isArray(cp.lnk))
        cp.lnk=cp.lnk.map(function(l){
          var to=l&&lidMap['l'+l.of];
          return to?{of:to,k:l.k}:l;});
    });
    /* a group keeps its name, or is a copy beside one that has it */
    var used={};
    (s.annots||[]).forEach(function(a){
      var g=a&&a.grp!=null&&(s.grpmeta||{})[a.grp];
      if(g&&g.name) used['n'+g.name]=1;});
    function nameFree(nm){
      var base=nm.replace(/ copy( \d+)?$/,'')+' copy',n=1;
      while(used['n'+nm]){nm=base+(n>1?' '+n:'');n++;}
      used['n'+nm]=1;
      return nm;
    }
    Object.keys(gmap).forEach(function(gk){
      var old=gk.slice(1),m=sourceMeta&&sourceMeta[old];
      if(!m) return;
      s.grpmeta=s.grpmeta||{};
      var m2=deep(m);
      if(m2.name) m2.name=nameFree(String(m2.name));
      s.grpmeta[gmap[gk]]=m2;
    });
    return copies;
  }
  /* ---- A copy with no source ----
     A plain duplicate of a figure frame is a second view of the same
     card: same notebook cell, same facet of it, same pinned commit. To aim
     the copy somewhere else you want the size, crop, border, caption tie
     and animation without the bindings, so a "duplicate without context"
     command empties the frame. An emptied frame is not a broken state: a
     cell with no ref draws the "Click to add from notebook" button.

     hasContext decides whether the command is offered: for what came from
     a notebook. stripContext takes the context away, and the file a
     picture was read from with it. They must agree, so they live together.

     Deliberately not stripped: a component instance (cmp/ci/cinst) keeps
     its link, because its content lives in the definition and cutting it
     would leave an empty husk. cap/capOf are ties between the copies and
     independentCopies has already re-keyed them. oid is re-minted by
     ensureOids when it collides. */
  function hasContext(a){
    if(!a) return false;
    if(a.k==='cell') return !!(a.ref||a.part||a.lockver);
    if(a.k==='flip') return (a.frames||[]).some(function(f){
      return !!(f&&f.ref);});
    return false;
  }
  function stripContext(cp){
    if(!cp) return cp;
    /* the notebook card, the facet of it this frame shows, and the
       commit it was pinned to */
    delete cp.ref;delete cp.part;delete cp.lockver;
    /* a picture's link back to the file it came from -- what Refresh
       follows, and the only thing fkey is for */
    delete cp.fkey;delete cp.fname;
    /* a flip book keeps its pictures. Its notebook pages become blank
       leaves, so the other pages keep their numbers and what is tied to
       them; with no picture in it, it is the empty book the Insert button
       makes */
    if(cp.k==='flip'&&hasContext(cp)){
      cp.frames=cp.frames.some(function(f){return f&&!f.ref;})
        ?cp.frames.map(function(f){
          return f&&f.ref?(f.label?{own:1,label:f.label}:{own:1}):f;}):[];
      if(!cp.frames.length) cp.at=0;
    }
    return cp;
  }
  function cloneAnnots(idxs,dx,dy,bare){
    var s=pres.slides[cur];
    if(!s||!s.annots) return [];
    var live=idxs.filter(function(i){
      return typeof i==='number'&&s.annots[i];});
    if(!live.length) return [];
    var first=s.annots.length,made=[];
    /* copying one member copies one object. A Layers group is kept only
       when the whole group was deliberately selected. */
    var srcs=live.map(function(i){
      var a=s.annots[i];
      if(a.grp==null||!(s.annots||[]).some(function(x,j){
        return x&&x.grp===a.grp&&live.indexOf(j)<0;})) return a;
      var one=deep(a);delete one.grp;return one;
    });
    var copies=independentCopies(srcs,s,s.grpmeta);
    if(bare) copies.forEach(stripContext);
    /* clicks of their own, rather than sharing the source's */
    animAnew(s,copies);
    copies.forEach(function(cp){
      if(cp.k==='arrow'){
        cp.x1+=dx;cp.y1+=dy;cp.x2+=dx;cp.y2+=dy;
        if(Array.isArray(cp.mid)) cp.mid=cp.mid.map(function(m){
          return [m[0]+dx,m[1]+dy];});
      } else {
        var x0=cp.x||0,y0=cp.y||0;
        cp.x=cloneShift(cp.x,dx);cp.y=cloneShift(cp.y,dy);
        if(cp.states) stpShift(cp,cp.x-x0,cp.y-y0);
      }
      s.annots.push(cp);made.push(s.annots.length-1);
    });
    live.forEach(function(i,n){chsLike(s,first+n,chsCur(s.annots[i]));});
    /* an attached arrow endpoint holds an index. Clone the arrow and its
       target together and the copy should point at the copy; clone the
       arrow alone and the original target is still on this slide, so its
       index is still good and the tie is left alone, unless the copy would
       then lie on its original (lineOffLine). */
    var remap={};
    live.forEach(function(src,n){remap[src]=first+n;});
    made.forEach(function(j){
      var cp=s.annots[j];
      if(!cp||cp.k!=='arrow') return;
      if(cp.c1&&remap[cp.c1.i]!=null) cp.c1=tieAt(cp.c1,remap[cp.c1.i]);
      if(cp.c2&&remap[cp.c2.i]!=null) cp.c2=tieAt(cp.c2,remap[cp.c2.i]);
      lineOffLine(s,j,dx,dy);
    });
    return made;
  }
  /* A copied line tied at both ends to what another line is tied to is
     drawn exactly over that line. It lets go of both ends instead and lies
     beside it. */
  function lineOffLine(s,j,dx,dy){
    var cp=s.annots[j],l=stage.querySelector('.annot-layer');
    function same(p,q){
      return !!p&&!!q&&p.i===q.i&&(p.end||0)===(q.end||0);}
    if(!l||!cp.c1||!cp.c2||!s.annots.some(function(a,i){
      return i!==j&&a&&a.k==='arrow'&&same(a.c1,cp.c1)&&same(a.c2,cp.c2);}))
      return;
    var e=arrowEnds(l,s,cp,j),by=0;
    function put(){
      cp.x1=e.x1+dx+by;cp.y1=e.y1+dy+by;cp.x2=e.x2+dx+by;cp.y2=e.y2+dy+by;
      /* 3% further on for each copy already there */
      return dx&&by<60&&s.annots.some(function(a){
        return a!==cp&&a&&a.k==='arrow'&&['x1','y1','x2','y2']
          .every(function(k){return Math.abs(a[k]-cp[k])<0.1;});});
    }
    delete cp.c1;delete cp.c2;
    while(put()) by+=3;
  }
  /* Ctrl+D on the copies it has just made puts the next as far from them as
     they are from what they were made of, as in PowerPoint: move the first
     copy where it should be and press again for a row of them. Anything else
     selected is copied a small step down and right. */
  var dupLast=null;   /* {s, from: the objects copied, made: their copies} */
  function dupStep(s,idxs){
    var d=dupLast,here={x:CLONE_OFF,y:CLONE_OFF};
    if(!d||d.s!==s||d.made.length!==idxs.length
       ||!idxs.every(function(i){return d.made.indexOf(s.annots[i])>=0;}))
      return here;
    var a=d.from[0],b=d.made[0],line=a.k==='arrow',
      x=line?b.x1-a.x1:b.x-a.x,y=line?b.y1-a.y1:b.y-a.y;
    return isFinite(x)&&isFinite(y)&&(x||y)?{x:x,y:y}:here;
  }
  function duplicateSel(bare){
    var s=pres.slides[cur]; if(!s||!s.annots) return;
    /* a fully locked item cannot even be clicked, so an unlocked twin
       dropped on top of it would be a puzzle rather than a duplicate. A
       pinned one clones happily: the copy is a free item. */
    var all=selIdxs();
    var idxs=mkWith(s,all.filter(function(i){
      var a=s.annots[i];return a&&!lockedAll(a);}));
    /* the same words Delete uses, not a silent no-op */
    if(!idxs.length){
      var held=all.filter(function(i){
        var a=s.annots[i];return a&&lockedAll(a);}).length;
      if(held) toast(held===1?'That object is locked. Unlock it first'
        :'Those '+held+' objects are locked. Unlock them first');
      return;
    }
    var st=dupStep(s,idxs),from=idxs.map(function(i){return s.annots[i];});
    var made=cloneAnnots(idxs,st.x,st.y,bare);
    if(!made.length) return;
    dupLast={s:s,from:from,made:made.map(function(i){return s.annots[i];})};
    /* A copy of a place-linked clone is a free object. The set shares one
       spot, so a second clone on the same slide would sit exactly on top
       of the first (cmpAddMenu refuses one for that reason). Without this,
       markDirty pushed the set's spot from the original and the copy
       snapped under it, leaving an invisible twin that every later edit
       synced. */
    var freed=0;
    made.forEach(function(j){
      var cp=s.annots[j];
      if(!cp||!cp.cmp) return;
      var def=cmpStore()[cp.cmp];
      if(def&&cmpHasPlace(def)){cmpUnmark(cp);freed++;}
    });
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectMany(l,made);}
    if(freed) toast('Copied. The copy is not a clone');
    /* Say so. A stripped picture looks identical to the original at the
       moment it lands -- only its Refresh link is gone -- so the one
       difference that matters is the one thing nobody can see. The
       stripped FRAME does go visibly empty, and the toast is what says
       that was on purpose rather than a figure that failed to load. */
    if(bare) toast(made.length===1
      ?'Copied. This copy will not update from the notebook'
      :made.length+' copied. These copies will not update from the notebook');
  }
  /* ---- copy / cut / paste ------------------------------------------
     Ctrl+D duplicates in place, which is not the same thing: it cannot
     carry an item to another poster, and it cannot bring anything in. The
     internal buffer keeps whole annotations (so a copied figure frame is
     still a live figure frame, not a picture of one), and a system-
     clipboard image pastes straight onto the page — which is how logos
     and screenshots actually arrive. */
  var clipBuf=[],clipGrpMeta={},pendingPaste=null;
  /* The newest copy wins, whoever made it. An object copied an hour ago
     must not outrank words copied a moment ago. clipMarked says the object
     copy reached the system clipboard, so words there that are not its
     marker came after it; wordsCopied is the same rule for a copy out of a
     box of ours. */
  var clipMarked=false;
  function wordsCopied(){
    clipBuf=[];clipGrpMeta={};cellClip=null;clipMarked=false;
    objStamp=++clipSeq;
  }
  /* The box the words on the OS clipboard came from. Copying with the
     caret inside a box never reaches copySel (the deck keydown bails on a
     contenteditable target), so the words go to the system clipboard and
     the object buffer never sees them. The next Ctrl+V on the canvas lands
     in pasteTextBox, which would mint a bare {k:'text'} and lose the type.
     One slot is enough: it only has to survive from the copy to the
     paste. */
  var lastTextCopy=null;   /* {txt, a, ps: the paragraphs copied} */
  function selectedIdxs(){
    var s=pres.slides[cur]; if(!s||!s.annots) return [];
    var out=selSet.filter(function(i){
      return typeof i==='number'&&s.annots[i];});
    if(!out.length&&typeof selAnnot==='number'&&s.annots[selAnnot])
      out=[selAnnot];
    return out;
  }
  /* which slide the clipboard came from: pasting onto a different slide
     lands in the same place, and pasting onto the same slide offsets, or
     the copy would hide exactly under its original */
  var clipFrom=-1;
  /* which annots the buffer came from, index-aligned with clipBuf: an
     attached arrow endpoint stores an index, so a paste has to be able
     to say "that one is in this set too" (see retie in pasteBuf) */
  var clipIdx=[];
  /* what a copied line is attached to outside the copies, by its own id:
     numbers change as objects are deleted or brought forward */
  var clipTie={};
  /* ---- A styled box takes the destination's style ----
     A style is baked onto the box that wears it (applyStyleTo), so a
     Heading 1 copied out of one deck would carry that deck's box, edge and
     font into a deck whose Heading 1 looks different. As in PowerPoint's
     "use destination theme", what the box wore because of its style is
     re-stamped from the deck it lands in, and only what the box said for
     itself (a field that differs from what its own deck's style would have
     baked) is kept. Within one deck nothing changes: the definitions are
     the same. */
  var clipDeck=null,clipOwn=[],clipTok=null,
    clipStep=[],              /* which of its steps each was at (47c) */
    clipNeed=null,            /* the sources and values they name */
    clipAlong=null,           /* the scripts and styles they use (55b) */
    clipFigs=null;            /* ...and their live links (liveNames) */
  /* and what a style holds besides (STYLE_MORE), so a box's own shadow or
     underline survives a theme or a paste as its colour does */
  var STYLE_BAKED=['size','b','i','font','color','align','lh','pspace',
    'bg','bgc','bdc'].concat(STYLE_MORE);
  /* what this box says for itself over its style: {field:[had,value]} */
  function styleOwnFields(a){
    if(!a||a.k!=='text'||!a.style||!styleDef(a.style)) return null;
    var ref={};applyStyleTo(ref,a.style);
    var own={};
    STYLE_BAKED.forEach(function(f){
      var had=Object.prototype.hasOwnProperty.call(a,f);
      if(JSON.stringify(had?a[f]:undefined)!==JSON.stringify(ref[f]))
        own[f]=[had,a[f]];
    });
    return own;
  }
  function restampStyle(cp,own){
    if(!own||!styleDef(cp.style)) return;
    applyStyleTo(cp,cp.style);
    Object.keys(own).forEach(function(f){
      if(own[f][0]) cp[f]=deep(own[f][1]); else delete cp[f];
    });
  }
  /* the pointer's last position over the stage, in client coordinates
     (recorded by the ruler-cursor handler, which costs nothing to do
     there). Null once it leaves, or before it has ever been there. */
  var lastCanvasXY=null;
  /* the pointer as a percentage of the page. Null when it is off the
     page, which is the case "Paste here" has to have an answer for. */
  function pointerPct(){
    var slideEl=stage&&stage.querySelector('.slide');
    if(!slideEl||!lastCanvasXY) return null;
    var r=slideEl.getBoundingClientRect();
    if(!r.width||!r.height) return null;
    var x=(lastCanvasXY.x-r.left)/r.width*100;
    var y=(lastCanvasXY.y-r.top)/r.height*100;
    if(!isStarboard()&&(x<0||x>100||y<0||y>100)) return null;
    return {x:x,y:y};
  }
  /* the clipboard set's own bounding box, from its STORED geometry --
     the items are not on the page, so there is nothing to measure with
     annotRectPct. A text box that sizes itself has no w/h and counts as
     its top-left corner, which is the point being placed anyway. */
  function clipBox(buf){
    var l=1e9,t=1e9,r=-1e9,b=-1e9;
    buf.forEach(function(a){
      var x1,y1,x2,y2;
      if(a.k==='arrow'){
        x1=Math.min(a.x1,a.x2);x2=Math.max(a.x1,a.x2);
        y1=Math.min(a.y1,a.y2);y2=Math.max(a.y1,a.y2);
      } else {
        var p=anchorPos(a,a.w,a.h);   /* (one pinned to a corner) */
        x1=p.x;y1=p.y;x2=x1+(a.w||0);y2=y1+(a.h||0);
      }
      if(x1<l) l=x1;
      if(y1<t) t=y1;
      if(x2>r) r=x2;
      if(y2>b) b=y2;
    });
    return (l>r||t>b)?null:{l:l,t:t,r:r,b:b};
  }
  /* ---- Copy a look, paste a look ----
     PowerPoint's Ctrl+Shift+C / Ctrl+Shift+V. The copying is the match
     machinery's (matchCopy over applyFieldsFor, the same fields "Copy this
     look to objects I click" carries), held in a buffer of its own.
     Ctrl+Shift+V is also Paste in place; it pastes a look only when a look
     was copied more recently than an object, so the chord means whatever
     was copied last. */
  var lookBuf=null,lookStamp=0,objStamp=0,clipSeq=0;
  /* what a look is, for Format painter and Paste look alike: the words'
     style and the fill and line, never Match's remembered ticks */
  var LOOK_WHAT=['text','fill'];
  function copyLook(){
    var s=pres.slides[cur]; if(!s) return false;
    var i=(typeof selAnnot==='number')?selAnnot:selectedIdxs()[0];
    var a=(s.annots||[])[i]; if(!a) return false;
    lookBuf=deep(a);lookStamp=++clipSeq;
    return true;
  }
  function pasteLookWanted(){
    return !!lookBuf&&lookStamp>objStamp&&selectedIdxs().length>0;
  }
  function pasteLook(){
    var s=pres.slides[cur]; if(!s||!lookBuf) return 0;
    var n=0;
    selectedIdxs().forEach(function(i){
      var to=(s.annots||[])[i];
      if(to&&matchCopy(lookBuf,to,matchFieldsFor(to.k,LOOK_WHAT))) n++;
    });
    if(n){markDirty();refresh();}
    return n;
  }
  /* the visible paintbrush is the direct gesture, not merely a clipboard
     command. It reuses Match's cross-slide picker and the same look fields
     as Copy/Paste look. */
  function paintBtnSync(){
    var b=$('#hm-copylook');if(!b) return;
    var on=!!(matchArm&&matchArm.what);
    b.classList.toggle('on',on);
    b.setAttribute('aria-pressed',String(on));
    var lb=$('#lb-paint');
    if(lb){lb.disabled=b.disabled;lb.classList.toggle('on',on);
      lb.setAttribute('aria-pressed',String(on));}
    b.title=on?'Click the object to change (Esc to stop)'
      :'Copy this object’s look to another';
  }
  /* ---- Paint style for words ----
     With words highlighted (or, in a logbook, a caret in a word: 20
     lbCaretWord), Paint style takes their look -- bold, italic, underline,
     strike, colour, size, font -- and gives it to the next words
     highlighted with the mouse, as Word's does. Esc puts it down. An
     object's look is formatPainter's, below. */
  var wordPaint=null;
  function wordPaintQ(c){
    function q(){try{return document.queryCommandState(c);}catch(e){return false;}}
    /* (a note's semibold title asks at normal weight: 59b) */
    return typeof jnTitleWeigh==='function'?jnTitleWeigh(activeTextEditable(),q):q();
  }
  function wordPaintCopy(){
    var el=activeTextEditable();
    if(!el||lbCaretWord()==='none'||!selectionInside(el)) return false;
    var r=window.getSelection().getRangeAt(0),n=r.startContainer;
    if(n.nodeType===3&&r.startOffset>=n.length&&n.nextSibling) n=n.nextSibling;
    if(n.nodeType===3) n=n.parentNode;
    var fe=n.closest?n.closest('[data-font]'):null,
      ce=n.closest?n.closest('[style*="color"]'):null,a=txBoxOf(el);
    wordPaint={b:wordPaintQ('bold'),i:wordPaintQ('italic'),
      u:wordPaintQ('underline'),s:wordPaintQ('strikeThrough'),
      color:ce&&el.contains(ce)?ce.style.color:'',
      ink:getComputedStyle(n).color,
      pt:typeof selRunPt==='function'?selRunPt():0,
      font:fe&&el.contains(fe)?fe.getAttribute('data-font')
        :((a&&a.font)||'sans')};
    return true;
  }
  function wordPaintSync(on){
    ['#hm-copylook','#lb-paint'].forEach(function(id){
      var b=$(id);
      if(b){b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));}
    });
  }
  function wordPaintOff(){
    if(!wordPaint) return;
    wordPaint=null;wordPaintSync(false);
    document.removeEventListener('mouseup',wordPaintUp,true);
    document.removeEventListener('keydown',wordPaintKey,true);
  }
  function wordPaintKey(e){
    if(e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();wordPaintOff();
  }
  function wordPaintUp(){
    setTimeout(function(){
      var w=wordPaint,el=activeTextEditable();
      if(!w||!el||!selectionInside(el)) return;
      wordPaintOff();
      wordPaintPut(w);
    },0);
  }
  function wordPaintPut(w){
    richSelectionEdit(function(){
      try{document.execCommand('styleWithCSS',false,false);}catch(e){}
      [['bold','b'],['italic','i'],['underline','u'],['strikeThrough','s']]
        .forEach(function(c){
          if(wordPaintQ(c[0])!==w[c[1]]){
            try{document.execCommand(c[0]);}catch(e){}
          }
        });
      var ink=w.color||w.ink;
      cssMark(function(){document.execCommand('foreColor',false,ink);});
      /* words the colour their line has already carry none of their own */
      var ed=activeTextEditable();
      if(!w.color&&ed) $$('[style*="color"]',ed).forEach(function(n){
        var p=n.closest('p')||ed;
        if(n!==p&&ed.contains(p)&&n.style.color===w.ink
           &&getComputedStyle(p).color===w.ink)
          n.style.removeProperty('color');
      });
    });
    if(w.pt>0) sizeSelection(w.pt);
    if(w.font) fontSelection(w.font);
    if(typeof showFmt==='function') showFmt();
  }
  function formatPainter(){
    if(wordPaint){wordPaintOff();return;}
    if(activeTextEditable()&&wordPaintCopy()){
      if(matchArm) cancelMatch();
      wordPaintSync(true);
      document.addEventListener('mouseup',wordPaintUp,true);
      document.addEventListener('keydown',wordPaintKey,true);
      toast('Highlight the words that should look like these. Esc stops',
        5000);
      return;
    }
    if(matchArm&&matchArm.what){cancelMatch();return;}
    if(matchArm) cancelMatch();
    if(!copyLook()){
      toast('Select the object whose formatting you want first');return;}
    /* its own choices, carried on the waiting match: saving them as
       Match's remembered ticks would wipe Size, Position and Multi-select
       from Match and change what Paste look did */
    armMatch('to',{what:LOOK_WHAT,multi:false});paintBtnSync();
  }
  /* ---- The clipboard group on Home ----
     The buttons do what the keys do. With a caret in a box they act on the
     words (the browser's own cut and copy, which a click is allowed to
     run); otherwise on the selected objects, and with nothing selected, on
     the slide, the same fall-through the keys have. Paste prefers
     Junoview's own copy, then the system clipboard, which a button has to
     ask for (navigator.clipboard.read) where a key press is handed it. */
  function clipBtn(which){
    if(typeof isNotesPage==='function'&&isNotesPage()&&which!=='look'){
      jnClip(which);return;}
    var ed=activeTextEditable();
    if(ed&&(which==='cut'||which==='copy')){
      try{document.execCommand(which);}catch(e){}
      return;
    }
    var nb=which==='copy'?tblBlockCopy():which==='cut'?tblBlockCut():0;
    if(nb){toast(cellsSay(nb,which==='cut'?'cut':'copied'));return;}
    if(which==='copy'){
      var nc=copySel();
      if(nc) toast(nc+' object'+(nc===1?'':'s')+' copied');
      else if(slideCopy(cur)) slideClipSaid('copied');
      return;
    }
    if(which==='cut'){
      var nx=cutSel();
      if(!nx) slideCut(cur);
      return;
    }
    if(which==='look'){
      formatPainter();
      return;
    }
    if(which==='pastelook'){
      if(!lookBuf){toast('Copy a look first');return;}
      var nl=pasteLook();
      toast(nl?('Look pasted onto '+nl+' object'+(nl===1?'':'s'))
        :'Select what should get the look');
      return;
    }
    if(which==='place'){
      if(!clipBuf.length){toast('Nothing copied in Junoview yet');return;}
      pasteBuf('place');
      toast('Pasted in place');
      return;
    }
    /* 'paste' and 'plain' */
    /* a figure goes on the slide, so a box being typed in closes first:
       its words are their own undo step, before the figure's */
    function closeBox(c){if(ed&&cellRefHere(c)) try{ed.blur();}catch(err){}}
    if(which==='paste'&&cellClip){
      closeBox(cellClip);
      if(pasteCellClip(cellClip)) return;
    }
    if(which==='paste'&&clipBuf.length){pasteBuf('auto');return;}
    if(which==='paste'&&!ed&&typeof slideClip!=='undefined'&&slideClip){
      if(slidePaste(cur)) slideClipSaid('pasted');
      return;}
    var cb=navigator.clipboard;
    function outside(){
      /* a clipboard the browser will not read still has our words */
      if(which==='paste'&&!ed&&lastTextCopy){
        pasteTextBox(lastTextCopy.txt,true);return;}
      toast('Press Ctrl+V to paste from outside',7000);
    }
    if(!cb){outside();return;}
    if(which==='paste'&&cb.read){
      cb.read().then(function(items){
        function holds(re){
          for(var i=0;i<items.length;i++){
            var t=(items[i].types||[]).filter(function(x){
              return re.test(x);})[0];
            if(t) return {it:items[i],t:t};
          }
          return null;
        }
        var pic=holds(/^image\//),web=holds(/^text\/html$/);
        return Promise.all([
          web?web.it.getType(web.t).then(function(b){return b.text();}):'',
          cb.readText()]).then(function(r){
            if(!pic||clipIsSheet(r[0],r[1])) return landText(r[1],r[0]);
            return pic.it.getType(pic.t).then(function(b){
              pasteClipboardImage({file:b});});
          });
      }).catch(function(){
        if(cb.readText) cb.readText().then(landText).catch(outside);
        else outside();
      });
      return;
    }
    if(cb.readText) cb.readText().then(landText).catch(outside);
    else outside();
    function landText(txt,html){
      txt=String(txt||'');
      if(!txt.trim()){toast('The clipboard is empty');return;}
      /* a notebook figure copied in another window */
      var cc=(which==='paste')?cellClipOf({getData:function(t){
        return t==='text/plain'?txt:'';}}):null;
      if(cc){closeBox(cc);if(!pasteCellClip(cc)) cellNotHere(cc,false);return;}
      if(which==='paste'&&(!ed||(ed.closest&&ed.closest('.an-table')))
         &&pasteCells(txt,html)) return;
      if(ed&&document.contains(ed)){
        ed.focus({preventScroll:true});
        try{document.execCommand('insertText',false,txt);}catch(e){}
        return;
      }
      if(which==='plain') pasteTextBox(txt);
      else if(mmdPaste(txt)) return;
      else if(looksLikeCode(txt)) pasteCodeBox(txt);
      else pasteTextBox(txt,true);
    }
  }
  function clipBoot(){
    onBtn('#hm-paste',function(){clipBtn('paste');});
    onBtn('#hm-cut',function(){clipBtn('cut');});
    onBtn('#hm-copy',function(){clipBtn('copy');});
    onBtn('#hm-copylook',function(){clipBtn('look');});
    onBtn('#lb-paint',function(){clipBtn('look');});
    wireMenuToggle('hm-pastewrap','hm-paste-caret','hm-paste-menu');
    [['#hm-paste-place','place'],['#hm-paste-plain','plain'],
     ['#hm-paste-look','pastelook']].forEach(function(p){
      var b=$(p[0]); if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide($('#hm-paste-menu'));
        clipBtn(p[1]);});
    });
  }
  /* greyed when there is nothing for them to act on, as PowerPoint's are */
  function clipSync(){
    var any=selectedIdxs().length>0||!!activeTextEditable()
      ||!!(pres&&pres.slides&&pres.slides[cur]);
    var obj=selectedIdxs().length>0;
    var painting=!!(matchArm&&matchArm.what);
    var c=$('#hm-cut'),k=$('#hm-copy'),l=$('#hm-copylook'),pl=$('#hm-paste-look');
    if(c) c.disabled=!any;
    if(k) k.disabled=!any;
    if(l) l.disabled=!obj&&!painting;
    if(pl) pl.disabled=!lookBuf;
    paintBtnSync();
  }
  function copySel(){
    var s=pres.slides[cur];
    var idxs=selectedIdxs(); if(!s||!idxs.length) return 0;
    idxs=mkWith(s,idxs);
    clipFrom=cur;              /* where it came from - see pasteBuf */
    clipIdx=idxs.slice();
    clipTie={};
    idxs.forEach(function(i){['c1','c2'].forEach(function(k){
      var c=s.annots[i][k],t=c&&s.annots[c.i];
      if(t&&t.oid) clipTie[c.i]=t.oid;});});
    cellClip=null;             /* the newest copy wins */
    objStamp=++clipSeq;        /* the newest copy decides Ctrl+Shift+V */
    clipStep=idxs.map(function(i){return chsCur(s.annots[i]);});
    var lay=stage.querySelector('.annot-layer');
    clipBuf=idxs.map(function(i){
      var a=deep(lineDrawn(lay,s,stpBare(s.annots[i]),i));
      if(a.grp!=null&&(s.annots||[]).some(function(x,j){
        return x&&x.grp===a.grp&&idxs.indexOf(j)<0;})) delete a.grp;
      return a;
    });
    clipDeck=pres.name;
    clipTok=deep((pres.tokens&&pres.tokens.c)||{});
    clipNeed=marksNeed(clipBuf);
    clipAlong=alongOf(pres,clipBuf);
    clipFigs=liveNames(pres,[{annots:clipBuf}]);
    clipOwn=clipBuf.map(styleOwnFields);
    clipGrpMeta={};
    clipBuf.forEach(function(a){
      if(a.grp!=null&&s.grpmeta&&s.grpmeta[a.grp])
        clipGrpMeta[a.grp]=deep(s.grpmeta[a.grp]);
    });
    /* Stamp the system clipboard so this copy outranks whatever image was
       on it. The paste listener checks the OS clipboard first, so one
       stale screenshot would shadow every internal copy. Best effort:
       Chromium allows it inside the Ctrl+C gesture, and where it fails the
       old ordering remains. */
    clipMarked=false;
    sysClipWrite(clipBuf);
    return clipBuf.length;
  }
  /* Puts one picture on the clipboard as if it had been copied off a
     slide: a picture of the project, from its Copy button (57w
     projPicCopy). Ctrl+V in any file of the project then pastes it, `pf`
     and all, tied to the project's file so the picture is kept once in the
     project. `ar` is its height over its width; it lands in the middle of
     the page. */
  function clipPutPicture(a,ar){
    var pg=pageOf(),k=(ar||0.75)*(pg.mm[0]/pg.mm[1]),w=30,h=w*k;
    if(!isFinite(h)||h<=0) h=24;
    if(h>80){h=80;w=h/k;}
    a.x=50-w/2;a.y=50-h/2;a.w=w;a.h=h;
    clipFrom=-1;clipIdx=[-1];
    cellClip=null;objStamp=++clipSeq;
    clipBuf=[a];clipDeck='';clipTok=null;
    clipOwn=clipBuf.map(styleOwnFields);
    clipGrpMeta={};
    clipMarked=false;
    sysClipWrite(clipBuf);
  }
  /* Several pictures on the clipboard at once (pictures ticked in File
     control): `list` holds {a, ar}. One paste puts them all on the slide,
     side by side in rows across the middle of the page. */
  function clipPutPictures(list){
    if(list.length===1){clipPutPicture(list[0].a,list[0].ar);return;}
    var pg=pageOf(),pk=pg.mm[0]/pg.mm[1],n=list.length;
    var cols=Math.ceil(Math.sqrt(n)),rows=Math.ceil(n/cols);
    var gap=2,cw=(92-gap*(cols-1))/cols,ch=(86-gap*(rows-1))/rows;
    list.forEach(function(o,i){
      var a=o.a,k=(o.ar||0.75)*pk,w=cw,h=w*k;
      if(h>ch){h=ch;w=h/k;}
      var c=i%cols,r=Math.floor(i/cols);
      a.x=4+c*(cw+gap)+(cw-w)/2;a.y=7+r*(ch+gap)+(ch-h)/2;a.w=w;a.h=h;
    });
    clipFrom=-1;clipIdx=list.map(function(){return -1;});
    cellClip=null;objStamp=++clipSeq;
    clipBuf=list.map(function(o){return o.a;});clipDeck='';clipTok=null;
    clipOwn=clipBuf.map(styleOwnFields);
    clipGrpMeta={};
    clipMarked=false;
    sysClipWrite(clipBuf);
  }
  /* What the system clipboard holds after a copy. It carries the thing
     itself, so pasting into a chat, a document or another program gives
     something useful: the words of a text box, the picture of a lone
     picture, the address of a linked one. The deck knows its own copy by
     the exact words it wrote (clipSig), so a stale screenshot still loses
     to a fresh copy, and a copy made elsewhere afterwards does not read as
     ours. */
  var clipSig='';
  function clipNorm(t){return String(t||'').replace(/\r/g,'').trim();}
  /* The words as they read: a number, a citation or a value in place of its
     mark. An empty box has none: its prompt is not the writer's. */
  function annotWords(a){
    if(!a||a.ph) return '';
    if(typeof a.text==='string') return figSubst(plainOf(a.text),a);
    if(typeof a.code==='string') return a.code;
    if(a.k==='table') return tblClip(a).txt;
    if(a.k==='image')
      return (a.psrc||(/^https?:/i.test(a.src||'')?a.src:'')||a.fname
        ||'Image');
    if(a.k==='cell') return a.ref?('Junoview figure '+a.ref):'';
    return '';
  }
  function annotHtml(a){
    var w=annotWords(a);
    if(a&&a.k==='image'&&/^(data:image\/|https?:)/i.test(a.src||''))
      return '<img src="'+String(a.src).replace(/"/g,'&quot;')+'" alt="'
        +w.replace(/[<>&"]/g,'')+'">';
    if(a&&a.k==='table') return tblClip(a).html;
    if(a&&a.k==='text'&&!a.ph&&a.html){
      var host=document.createElement('div');
      parasDraw(host,parasOf(a));
      [].forEach.call(host.children,function(q){
        if(q.hasAttribute('data-list')) q.style.display='list-item';});
      return figSubst(host.innerHTML,a,null,true);
    }
    return '<p>'+w.replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/\n/g,'<br>')+'</p>';
  }
  function pngOf(src){
    return fetch(src).then(function(r){return r.blob();}).then(function(b){
      if(b.type==='image/png') return b;
      return createImageBitmap(b).then(function(bm){
        var c=document.createElement('canvas');
        c.width=bm.width;c.height=bm.height;
        c.getContext('2d').drawImage(bm,0,0);
        return new Promise(function(ok,no){
          c.toBlob(function(x){x?ok(x):no();},'image/png');});
      });
    });
  }
  /* ---- Copied objects, pasted while typing ----
     Text boxes copied as objects go in among other words as their
     paragraphs: their look, and the marks that name a source or a value. A
     caption's own number goes in as it reads. Null when anything else was
     copied with them. */
  var clipParasMem=null;
  function clipParasOf(list){
    if(!list.length||!list.every(function(a){return a&&a.k==='text';}))
      return null;
    var ps=[];
    list.forEach(function(a){
      if(a.ph) return;
      parasOf(a).forEach(function(p){
        p=deep(p);
        if(a.capOf) p.h=p.h.replace(/\{fig\}/g,function(m){
          return figSubst(m,a);});
        ps.push(p);});
    });
    return ps.length?ps:null;
  }
  function clipParas(txt){
    return clipParasMem&&clipSig&&clipNorm(txt)===clipSig
      ?{ps:deep(clipParasMem),need:clipNeed}:null;
  }
  /* is this paste the objects last copied here? */
  function clipOurs(cd){return !!clipBuf.length&&clipMine(cd);}
  /* (a paste's own data, or its words) */
  function clipMine(cd){
    if(!clipSig||!cd) return false;
    var t=cd;
    if(typeof t!=='string') try{t=cd.getData('text/plain')||'';}
      catch(e){return false;}
    return clipNorm(t)===clipSig;
  }
  /* Copied here with no words in it (a chart, a slide of pictures): what
     the clipboard says is only the mark the copy is known by, which nobody
     wrote. Said, and nothing is pasted among words. `clipWrote` is the
     words as they read in the file they were copied in. */
  var clipBare=false,clipWrote='';
  function clipNoWords(cd){
    if(!clipBare||!clipMine(cd)) return false;
    toast('What you copied has no words to paste here');
    return true;
  }
  function clipBareStop(e){
    var t=e.target,cd=e.clipboardData;
    if(!t||!(t.isContentEditable||/^(INPUT|TEXTAREA)$/.test(t.tagName))
       ||(stage.contains(t)&&clipThings(cd))) return;
    if(clipNoWords(cd)){e.preventDefault();e.stopImmediatePropagation();}
  }
  /* More than words was copied (a chart, a table, a shape, a picture with
     its caption): it goes on the page, not into the box being typed in. A
     logbook's words take a table, and a picture on its own, themselves. A
     text box is words, whatever marks are on it. */
  function clipThings(cd){
    if(!clipOurs(cd)) return false;
    var lb=isLogbook();
    return mkApart(clipBuf).some(function(a){
      return !!a&&a.k!=='text'&&a.k!=='code'&&!(lb&&(a.k==='table'
        ||(a.k==='image'&&clipBuf.length===1)));});
  }
  /* What was copied here as a note holds it, the pictures apart from the
     words. Null for anything else on the clipboard. */
  function clipNote(cd){
    return !clipOurs(cd)?null:{pics:clipBuf.filter(function(a){
      return a&&a.k==='image'&&/^data:image\//i.test(a.src||'');})
      .map(function(a){return a.src;}),words:clipWrote};
  }
  /* the words of these, but for a picture's name */
  function clipWritten(list){
    return list.filter(function(a){return a&&a.k!=='image'&&a.k!=='cell';})
      .map(annotWords).filter(Boolean).join('\n\n');
  }
  /* a picture's name is said only when nothing else copied has words */
  function clipWordsOf(list){
    return clipWritten(list)
      ||list.map(annotWords).filter(Boolean).join('\n\n');
  }
  function sysClipWrite(list,words){
    list=mkApart(list);
    clipParasMem=words==null?clipParasOf(list):null;
    var plain=words!=null?words:clipWordsOf(list);
    var html=words!=null?('<p>'+words.replace(/&/g,'&amp;')
      .replace(/</g,'&lt;').replace(/\n/g,'<br>')+'</p>')
      :list.map(annotHtml).join('');
    clipBare=!plain;clipWrote=words!=null?words:clipWritten(list);
    if(!plain) plain='Junoview item';
    clipSig=clipNorm(plain);
    var cb=navigator.clipboard,one=list.length===1?list[0]:null;
    var pic=one&&one.k==='image'&&/^(data:image\/|https?:)/i.test(one.src||'')
      ?one.src:'';
    function textOnly(){
      if(cb&&cb.writeText)
        cb.writeText(plain).then(function(){clipMarked=true;})
          .catch(function(){});
    }
    try{
      if(!cb||!cb.write||typeof ClipboardItem==='undefined'){textOnly();return;}
      function put(extra){
        var d={'text/plain':new Blob([plain],{type:'text/plain'}),
          'text/html':new Blob([html],{type:'text/html'})};
        if(extra) d['image/png']=extra;
        return cb.write([new ClipboardItem(d)]);
      }
      /* the picture is fetched first and the write follows in the same
         turn only when it is quick; a failure falls back to words */
      (pic?pngOf(pic).catch(function(){return null;}):Promise.resolve(null))
        .then(put).then(function(){clipMarked=true;})
        .catch(textOnly);
    }catch(err){textOnly();}
  }
  function cutSel(){
    var s=pres.slides[cur],idxs=selectedIdxs();
    var n=s?idxs.length:0;
    if(!n) return 0;
    posterWipeGuard('Cut','everything from this poster',
      posterSelWipes(s,idxs),function(){
        /* settle before copying too: the clipboard and undo snapshot
           both get the last word still sitting in an editor */
        histSettle();
        var copied=copySel();
        if(copied){deleteSel(true);
          toast(copied+' object'+(copied===1?'':'s')+' cut');}
      });
    return n;
  }
  /* does what was copied, moved d% across (and d2% down, or the same), lie
     exactly on a thing of its kind on this slide? */
  function pasteCovers(s,d,d2){
    if(d2==null) d2=d;
    function at(x,y,by){return Math.abs((+x||0)-(+y||0)-by)<0.01;}
    var lay=stage.querySelector('.annot-layer');
    return clipBuf.some(function(c){
      return c&&s.annots.some(function(x,i){
        if(!x||x.k!==c.k) return false;
        x=lineDrawn(lay,s,x,i);
        if(c.k==='arrow') return at(x.x1,c.x1,d)&&at(x.y1,c.y1,d2)
          &&at(x.x2,c.x2,d)&&at(x.y2,c.y2,d2);
        var p=anchorPos(x,x.w,x.h),q=anchorPos(c,c.w,c.h);
        return at(p.x,q.x,d)&&at(p.y,q.y,d2);
      });
    });
  }
  /* What was copied comes from a part of a board that is out of sight, or
     from outside the page of a file that has one: the way from there to the
     middle of what is on screen (of the page), or null where the place it
     was copied from can be seen. */
  function pasteInView(b){
    var sb=isStarboard();
    if(!b||!(sb||clipDeck!==pres.name)) return null;
    var v=sb?sbViewRect():{x:0,y:0,w:100,h:100};
    if(b.r>=v.x&&b.l<=v.x+v.w&&b.b>=v.y&&b.t<=v.y+v.h) return null;
    return {x:v.x+v.w/2-(b.l+b.r)/2,y:v.y+v.h/2-(b.t+b.b)/2};
  }
  /* Where a paste lands. Three answers, because three different questions
     get asked of the same buffer:

       'auto'   Ctrl+V. The same place, nudged 3% at a time until it is
                clear of its original and of the copies pasted before it
                (pasteCovers); after a cut, or on another slide, nothing
                is in the way and it lands in the same place. Where that
                place is out of sight on a board, or off the page, it lands
                in the middle of what shows (pasteInView).
       'place'  Ctrl+Shift+V. The source's coordinates exactly, same slide
                included, so a caption or logo ends up in the identical
                spot on every slide. It never cascades.
       'here'   Ctrl+Alt+V, or the right-click menu, which is the only
                entry point that knows where you clicked. A multi-item copy
                keeps its own internal arrangement (the set moves, not each
                item on its own) and falls back to the middle of the page
                when the pointer is not over it.

     `at` is a point in page percentages; 'here' from the menu passes the
     click, the shortcut passes nothing and the live pointer is used. */
  function pasteBuf(how,at,linked){
    var s=pres.slides[cur];
    if(!s||!clipBuf.length) return 0;
    s.annots=s.annots||[];
    /* Pictures copied off a slide go into a selected flip book too. A
       picture copied on the canvas (Ctrl+C on it) travels in this buffer,
       and pasting it onto the book would otherwise drop a loose copy
       beside it, which then takes the selection. With a book selected and
       nothing but pictures copied, each is a page, the book turns to the
       last and stays selected for the next. A copy of anything else pastes
       as usual. */
    var fbi=(!how&&typeof flipSelIdx==='function')?flipSelIdx():null;
    var fbk=(fbi!==null)?s.annots[fbi]:null;
    if(fbk&&clipBuf.every(function(c){return c&&c.k==='image'&&c.src;})){
      fbk.frames=flipFrames(fbk).slice();
      clipBuf.forEach(function(c){
        var fr={src:c.src};
        if(c.okey) fr.okey=c.okey;   /* the original travels */
        if(c.pf) fr.pf=c.pf;
        /* a page is named after the file it came from */
        var nm=flipNameOf(c.fname||'');
        if(nm) fr.label=nm;
        fbk.frames.push(fr);
      });
      if(typeof projPicUntie==='function') projPicUntie([fbk]);
      fbk.at=fbk.frames.length-1;
      markDirty();renderSlide();
      if(typeof renderFlipPane==='function') renderFlipPane();
      toast(clipBuf.length>1
        ?(clipBuf.length+' pictures added to the flip book')
        :('Pasted as page '+fbk.frames.length+' of the flip book'));
      return clipBuf.length;
    }
    var first=s.annots.length;
    var dx=0,dy=0;
    if(how==='here'){
      var box=clipBox(clipBuf),pt=at||pointerPct()||{x:50,y:50};
      if(box){
        dx=pt.x-(box.l+box.r)/2;dy=pt.y-(box.t+box.b)/2;
        /* keep the set on the page: a paste you cannot see is a paste
           you will not find (a board has no edges to keep it inside) */
        if(!isStarboard()){
          if(box.l+dx<0) dx=-box.l;
          else if(box.r+dx>100) dx=100-box.r;
          if(box.t+dy<0) dy=-box.t;
          else if(box.b+dy>100) dy=100-box.b;
        }
      }
    } else if(how!=='place'){
      /* clear of what is there: 3% on from the original, and from each
         copy already pasted. Where nothing is under it (another slide, or
         the slide it was cut from) it keeps its place. */
      while(dx<90&&pasteCovers(s,dx)) dx+=3;
      dy=dx;
      var inV=pasteInView(clipBox(clipBuf));
      if(inV){
        dx=inV.x;dy=inV.y;
        for(var nd=0;nd<90&&pasteCovers(s,dx,dy);nd+=3){dx+=3;dy+=3;}
      }
    }
    /* an attached arrow endpoint (`c1`/`c2` = {i:index}) points into the
       annots of the slide it was copied from. Re-point it at the pasted
       COPY where that copy is in this same set; leave it alone when the
       original is still on this slide; drop it otherwise -- an index
       carried across slides silently ties the arrow to whatever happens
       to sit at that number over there. */
    var remap={};
    clipIdx.forEach(function(src,n){remap[src]=first+n;});
    function retie(c){
      if(!c||typeof c.i!=='number') return null;
      if(remap[c.i]!=null) return tieAt(c,remap[c.i]);
      if(clipTie[c.i]){
        var at=-1;
        s.annots.some(function(x,i){
          if(x&&x.oid===clipTie[c.i]) at=i;
          return at>=0;});
        return at>=0?tieAt(c,at):null;
      }
      return (clipFrom===cur&&clipDeck===pres.name)?c:null;
    }
    var copies=independentCopies(clipBuf,s,clipGrpMeta);
    var carried=clipLinked();
    /* A paste is a new object. A pasted box that stayed linked would send
       a change to the copy back along its links to the original and the
       other way round. A clone set is a kind of link here too: a pasted
       clone would stay in its set and follow it. */
    var otherDeck=clipDeck!==pres.name;
    if(otherDeck) linksLost(linksHere(copies,null,pres.slides));
    if(otherDeck&&clipTok) kitCarryColours(clipTok,pres,copies);
    if(otherDeck&&clipTok) needsPut(clipNeed);
    if(otherDeck&&clipTok) alongPut(clipAlong,pres,copies);
    if(otherDeck&&clipTok) liveLeft([{annots:copies}],clipFigs);
    if(linked) lnkPasteJoin(copies,clipBuf);
    else copies.forEach(function(cp){
      delete cp.lnk;delete cp.lid;
      cmpUnmark(cp);cpsUnlinkBox(cp);
    });
    /* a clone set is its own deck's (ids are c1, c2 everywhere), so Paste
       with links into another presentation keeps the links among the
       copies but not a set id that would join a stranger's set */
    if(linked&&otherDeck) copies.forEach(function(cp){
      cmpUnmark(cp);cpsUnlinkBox(cp);});
    animAnew(s,copies);
    copies.forEach(function(cp,n){
      if(otherDeck) restampStyle(cp,clipOwn[n]);
      if(cp.k==='arrow'){
        cp.x1+=dx;cp.y1+=dy;cp.x2+=dx;cp.y2+=dy;
        /* the bend corners travel with the line they belong to. They did
           not, so a pasted elbow arrow came out with its middle left
           behind at the original's coordinates (found while giving paste
           three modes; nudgeSel already moved them) */
        if(Array.isArray(cp.mid)) cp.mid=cp.mid.map(function(m){
          return [m[0]+dx,m[1]+dy];});
        var t1=retie(cp.c1),t2=retie(cp.c2);
        if(t1) cp.c1=t1; else delete cp.c1;
        if(t2) cp.c2=t2; else delete cp.c2;
      }
      else {
        /* one pinned to a corner is stored as its distance from it, and
           so is each of its steps */
        var at0=anchorPos(cp,cp.w,cp.h),x0=cp.x||0,y0=cp.y||0;
        anchorSet(cp,at0.x+dx,at0.y+dy,cp.w,cp.h);
        if(cp.states) stpShift(cp,cp.x-x0,cp.y-y0);
      }
      /* a picture tied to a file of a project stays tied in any file of
         that project; pasted anywhere else it is a picture of its own (the
         file it named is not there) */
      if(typeof projPicUntie==='function') projPicUntie([cp]);
      s.annots.push(cp);
    });
    copies.forEach(function(cp){
      if(cp.k==='arrow') lineOffLine(s,s.annots.indexOf(cp),dx,dy);});
    copies.forEach(function(cp,n){chsLike(s,first+n,clipStep[n]);});
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){
      renderAnnots(l,s);
      selectAnnot(l,first);
      for(var i=first+1;i<s.annots.length;i++) selectAnnot(l,i,true);
    }
    if(linked) toast('Pasted with links');
    else if(carried) toast('Pasted without links. Right-click › Paste with links keeps '
      +'them');
    return clipBuf.length;
  }
  /* whether what was copied holds a link for Paste with links to keep */
  function clipLinked(){
    /* read raw, not through lnkScan, which skips a link to an object that
       is gone: an object cut and not yet pasted is exactly that */
    function pointedAt(lid){
      return (pres.slides||[]).some(function(sl){
        return (sl.annots||[]).some(function(o){
          return o&&Array.isArray(o.lnk)&&o.lnk.some(function(l){
            return l&&l.of===lid;});});});
    }
    return clipBuf.some(function(a){
      if(!a) return false;
      if(a.cmp||(Array.isArray(a.lnk)&&a.lnk.length)) return true;
      return !!a.lid&&pointedAt(a.lid);
    });
  }
  /* an image on the system clipboard becomes an image item */
  /* Keep the picture out of the quota. An image annot carries its whole
     payload as a base64 data URI inside `pres`, and markDirty stringifies
     `pres` into localStorage on every edit, so two full-resolution
     screenshots on a poster would exhaust the ~5MB budget and every later
     edit would be discarded while the UI said "saved". Embedded card
     snapshots already live in IndexedDB (see the note by EMBED). This caps
     what can arrive in the meantime: nothing on a slide or an A0 poster
     needs more than ~2400px on its long edge, and the re-encode is
     typically a 5-10x saving with nothing visible lost. PNG stays PNG so a
     logo keeps its transparency, and a re-encode that comes out bigger is
     thrown away. */
  /* ---- The original, and the copy that goes on the page ----
     Crop is non-destructive: a.crop is a view transform in inset
     percentages over the whole picture, and cropCss renders it. Shrinking
     is the destructive step, so the original is kept: it goes to
     IndexedDB under an opaque key on the annotation (`a.okey`), and
     `a.src` keeps a display-sized copy. The draft that is stringified on
     every edit therefore carries the small one (which keeps the quota
     free), and the original is one async read away when an export wants
     it, so a crop into one corner exports at the original's resolution.

     A deck with no okey does no lookup, and a.src is used as is. */
  var IMG_MAX_EDGE=2400;
  /* what actually goes on the page. A 6000px PNG drawn at 30% of a
     slide costs real time on every repaint for detail no screen can
     show; the original is kept for the export, not for the canvas. */
  var IMG_VIEW_EDGE=1600;
  function okeyNew(){
    return 'img:'+Date.now().toString(36)
      +Math.random().toString(36).slice(2,8);
  }
  /* keep the full-resolution bytes out of `pres`, and remember where.
     Best-effort by design: with no IndexedDB the picture still works, it
     just has no original to fall back on (originalOf). The key goes on the
     picture at once, before the change is an undo step: put on when the
     store answers, it would be in no step, and Undo or Redo would leave
     the picture without its original. */
  function keepOriginal(a,dataUrl){
    if(!a||!dataUrl) return;
    a.okey=okeyNew();
    idbPut(a.okey,dataUrl).catch(function(){});
  }
  /* the original if there is one, else what is on the page. Async
     because IndexedDB is; every caller is an export, which is already
     asynchronous for MathJax. */
  function originalOf(a){
    if(!a) return Promise.resolve(null);
    if(!a.okey) return Promise.resolve(a.src||null);
    return idbGet(a.okey).then(function(v){
      return v||a.src||null;
    }).catch(function(){return a.src||null;});
  }
  function shrinkImage(img,dataUrl,edge){
    try{
      var lim=edge||IMG_MAX_EDGE;
      var w=img&&img.naturalWidth||0,h=img&&img.naturalHeight||0;
      if(!w||!h) return dataUrl;
      var big=Math.max(w,h);
      if(big<=lim) return dataUrl;
      var k=lim/big;
      var cv=document.createElement('canvas');
      cv.width=Math.max(1,Math.round(w*k));
      cv.height=Math.max(1,Math.round(h*k));
      var cx=cv.getContext('2d');
      if(!cx) return dataUrl;
      cx.drawImage(img,0,0,cv.width,cv.height);
      var isPng=/^data:image\/png/i.test(String(dataUrl||''));
      var out=isPng?cv.toDataURL('image/png')
        :cv.toDataURL('image/jpeg',0.9);
      return (out&&out.length<String(dataUrl||'').length)?out:dataUrl;
    }catch(e){return dataUrl;}
  }
  /* ---- Where things are dropped ----
     Pictures and clips (49) dropped on a slide or a board go where they were
     let go, each as it has been read and a step on from the one before. They
     are one step to undo and selected together (dropIn). On a logbook they go
     in line where they fell (57o lbObjDropNote), beside the page too. */
  var dropSpot=null;
  function dropNote(e){
    var s=pres.slides[cur],free=isStarboard()||isLogbook(),
      l=(!pres.kind||free)&&typeof e.clientX==='number'
        ?stage.querySelector('.annot-layer'):null;
    var p=l&&pctPointFree(l,e),d=dropSpot;
    /* beside the page is no place on it */
    if(!p||(!free&&(p.x<0||p.y<0||p.x>100||p.y>100))){
      dropSpot=null;return;}
    if(!(d&&d.s===s&&d.x===p.x&&d.y===p.y&&Date.now()-d.t<1500))
      dropSpot={s:s,x:p.x,y:p.y,n:0,left:0,got:[]};
    dropSpot.t=Date.now();dropSpot.left++;
  }
  /* The next one's place, {w,h} its size in percent; null when none was
     dropped here. A page keeps it from hanging over the edge. */
  function dropTake(w,h){
    var d=dropSpot;
    if(!d||d.s!==pres.slides[cur]||Date.now()-d.t>20000) return null;
    var x=d.x-w/2+3*d.n,y=d.y-h/2+5*d.n;
    if(!isStarboard()){
      x=Math.max(0,Math.min(100-w,x));y=Math.max(0,Math.min(100-h,y));}
    d.n++;
    return {x:x,y:y,w:w,h:h,drop:d,more:dropLess()};
  }
  /* one fewer to come (placed, or not a picture after all): are there
     others? The last one's leaving is what closes the drop. */
  function dropLess(){
    var d=dropSpot; if(!d) return false;
    if(--d.left>0) return true;
    dropSpot=null;
    return false;
  }
  /* A picture put on the page at `at`: drawn and selected, with those of the
     same drop that came before it. Quiet until the last, which makes the one
     step; "3 pictures added" is the caller's to say when this returns 3. In
     a logbook each goes in line as it comes: the first makes the step and
     the others join it. */
  function dropIn(at,s,a){
    var d=at&&at.drop,l=stage.querySelector('.annot-layer'),
      lb=!!d&&isLogbook();
    if(d) d.got.push(a);
    if(lb&&d.got.length>1){markDirty(true);histSnap=histState();}
    else markDirty(!lb&&!!(at&&at.more));
    if(l){
      renderAnnots(l,s);
      if(d&&!lb&&d.got.length>1) selectMany(l,d.got.map(function(x){
        return s.annots.indexOf(x);}).filter(function(i){return i>=0;}));
      else selectAnnot(l,s.annots.indexOf(a));
    }
    return d&&!at.more?d.got.length:1;
  }
  /* A page that is a picture of itself (a logbook's pages other than the one
     being typed in, the scroll view's slides) becomes the page you are on
     when something is dropped on it, as a press on it does (svGoTo). Returns
     the drop, at the same place on that page wherever it is now. A drop of
     several files asks once for each. */
  var dropSeen=null;
  function dropOnPage(e){
    if(dropSeen&&dropSeen.e===e) return dropSeen.at;
    var x=e.clientX,y=e.clientY,at=e,
      hit=document.elementFromPoint(x,y),
      pic=hit&&hit.closest&&hit.closest('.sv-pic');
    if(pic&&stage.contains(pic)&&pic.dataset.si){
      var mv=svGoTo(+pic.dataset.si,x,y);
      if(mv&&(mv.x!==x||mv.y!==y))
        at={clientX:mv.x,clientY:mv.y,dataTransfer:e.dataTransfer,
          target:e.target,
          preventDefault:function(){e.preventDefault();},
          stopPropagation:function(){e.stopPropagation();}};
    }
    dropSeen={e:e,at:at};
    setTimeout(function(){dropSeen=null;},0);
    return at;
  }
  /* the same landing used by paste, exposed so a drop can use it (app.js's
     window drop handler only takes notebooks and decks, so a PNG dropped
     on a slide would otherwise raise the "Drop .ipynb files" sheet and be
     discarded) */
  var flipDropFiles=[],flipDropBook=null,flipDropTimer=0;
  function flipDropFlush(){
    clearTimeout(flipDropTimer);flipDropTimer=0;
    var a=flipDropBook,list=flipDropFiles.slice();
    flipDropBook=null;flipDropFiles=[];
    if(!a||!list.length) return;
    flipAddFiles(a,list,function(n){
      toast(n+' picture'+(n===1?'':'s')+' dropped into the flip book');});
  }
  window.SemApp.deckDropImage=function(file,e){
    if(deckEl.hidden||mode!=='edit') return false;
    /* on a notes page it is a note */
    if(isNotesPage()) return !!(jnPageB&&jnPageB.addFiles([file]));
    /* never onto the slide hidden under File control or a project's page:
       those pages take their own drops (57y projDropTake) */
    if($('#deck-folder')||(typeof projPageKey!=='undefined'&&projPageKey))
      return false;
    var s=pres.slides[cur],bi=(typeof flipSelIdx==='function')?flipSelIdx():null;
    var book=(bi!==null&&s)?(s.annots||[])[bi]:null;
    if(book&&book.k==='flip'){
      /* app.js calls once per dropped file in the same event. A zero-delay
         queue keeps their order and makes the batch one undo step. */
      if(flipDropBook&&flipDropBook!==book) flipDropFlush();
      flipDropBook=book;flipDropFiles.push(file);
      clearTimeout(flipDropTimer);flipDropTimer=setTimeout(flipDropFlush,0);
      return true;
    }
    if(e){e=dropOnPage(e);s=pres.slides[cur];}
    /* dropped on an empty frame, the first picture fills it */
    var hit=e&&document.elementFromPoint(e.clientX,e.clientY),
      it=hit&&hit.closest&&hit.closest('.an-item[data-idx]');
    if(it&&stage.contains(it)) aimAtFrame((s.annots||[])[+it.dataset.idx]);
    /* in a logbook it goes in line where it was dropped (57o) */
    if(e&&typeof lbObjDropNote==='function') lbObjDropNote(e);
    /* and on a slide or a board where it was dropped */
    if(e) dropNote(e);
    return pasteImageFile(file);
  };
  /* A file of numbers or words dropped on a slide lands on it where it
     fell: a .csv or .tsv as a table (a chart of it one click away), a .md,
     .txt or .tex file as a text box. A notes page, a logbook and File
     control take files their own way. */
  var DROP_TEXT_RE=/\.(csv|tsv|md|markdown|txt|tex)$/i,DROP_ROWS=40;
  window.SemApp.deckDropText=function(file,e){
    if(deckEl.hidden||mode!=='edit'||!file
       ||!DROP_TEXT_RE.test(file.name||'')) return false;
    if(isNotesPage()||isLogbook()) return false;
    if($('#deck-folder')||(typeof projPageKey!=='undefined'&&projPageKey))
      return false;
    if(e) e=dropOnPage(e);
    var s=pres.slides[cur]; if(!s) return false;
    var l=stage.querySelector('.annot-layer'),r=l&&l.getBoundingClientRect(),
      at={x:10,y:15};
    if(r&&r.width&&e&&(isStarboard()||e.clientX>=r.left&&e.clientX<=r.right
       &&e.clientY>=r.top&&e.clientY<=r.bottom))
      at={x:pageKeep((e.clientX-r.left)/r.width*100,1,70),
        y:pageKeep((e.clientY-r.top)/r.height*100,1,80)};
    var ext=((/\.([a-z]+)$/i.exec(file.name)||['',''])[1]).toLowerCase();
    var rd=new FileReader();
    rd.onload=function(){
      if(pres.slides[cur]!==s) return;
      var t=String(rd.result||'').replace(/\r\n?/g,'\n').replace(/\s+$/,'');
      if(!t){toast(file.name+' is empty');return;}
      var a,n=0;
      if(ext==='csv'||ext==='tsv'){
        var rows=ext==='tsv'
          ?t.split('\n').map(function(ln){return ln.split('\t');})
          :chartCsvRows(t);
        n=rows.length;
        rows=rows.slice(0,DROP_ROWS);
        var nc=Math.min(12,Math.max.apply(null,rows.map(function(rw){
          return rw.length;})));
        rows=rows.map(function(rw){
          rw=rw.slice(0,nc);
          while(rw.length<nc) rw.push('');
          return rw;});
        a=tableOfRows(rows,at);
      } else {
        a=textBorn({x:at.x,y:at.y});
        a.w=isStarboard()?60:Math.min(60,95-at.x);
        a.text=t;
        if(ext==='md'||ext==='markdown') a.md=1;
      }
      s.annots=s.annots||[];
      s.annots.push(a);
      markDirty();renderSlide();
      var ly=stage.querySelector('.annot-layer');
      if(ly) selectAnnot(ly,s.annots.length-1);
      if(a.k!=='table'){toast(file.name+' is a text box on this slide');return;}
      var ch=chartFromRows(a.rows,'bar');
      toastActs(file.name+' is a table on this slide'
        +(n>DROP_ROWS?' (its first '+DROP_ROWS+' of '+n+' rows)':''),
        ch?[['Make a chart',function(){
          var i=s.annots.indexOf(a); if(i<0) return;
          s.annots[i]={k:'chart',ct:'bar',x:a.x,y:a.y,w:Math.max(a.w,40),
            h:Math.max(a.h,30),cats:ch.cats,series:ch.series};
          markDirty();renderSlide();
          var l3=stage.querySelector('.annot-layer');
          if(l3) selectAnnot(l3,i);
        }]]:[]);
    };
    rd.onerror=function(){toast(file.name+' could not be read');};
    rd.readAsText(file);
    return true;
  };
  /* words dropped on a slide, not on a box that takes them, become a text
     box where they fall, as words pasted there do (a notes page has its
     own handling of words) */
  window.SemApp.deckDropWords=function(e){
    if(deckEl.hidden||mode!=='edit'||tool!=='select') return false;
    if(isNotesPage()) return false;
    if($('#deck-folder')||(typeof projPageKey!=='undefined'&&projPageKey))
      return false;
    /* on the page under them: in its box there, or in a logbook's running
       text */
    e=dropOnPage(e);
    var x=e.clientX,y=e.clientY,hit=document.elementFromPoint(x,y);
    var it=hit&&hit.closest&&hit.closest('.an-item'),
      tx=it&&stage.contains(it)&&it.querySelector('.an-tx');
    if(tx&&tx.__wdTake&&tx.__wdTake(e)) return true;
    var l=stage.querySelector('.slide.sv-live .annot-layer')
      ||stage.querySelector('.annot-layer');
    var r=l&&l.getBoundingClientRect();
    /* a board has no edges: words dropped anywhere on it are a box there */
    var sr=stage.getBoundingClientRect(),
      room=isStarboard()?sr:r;
    if(!r||!r.width||x<room.left||x>room.right
       ||y<room.top||y>room.bottom) return false;
    /* on a logbook's page, off its words (a margin, the foot of the page),
       they go into the running text beside the nearest line, as Word puts
       them */
    if(isLogbook()){
      var lv=lbLive(),lt=lv&&lv.querySelector('.lb-tx');
      return !!(lt&&lt.__wdTake&&lt.__wdTake(e));
    }
    var dt=e.dataTransfer,t='',h='';
    try{t=dt.getData('text/plain')||'';h=dt.getData('text/html')||'';}
    catch(x2){}
    return pasteTextBox(t,true,h,{x:100*(x-r.left)/r.width,
      y:100*(y-r.top)/r.height});
  };
  function pasteImageFile(file,said){
    if(!file) return false;
    /* In a project, a picture pasted or dropped from this computer becomes
       a file of the project's images folder, under its own name, and goes
       on the slide tied to that file, unless the project holds the same
       picture already, which is used instead (57w projPasteTakes; File
       size's switch turns this off). */
    if(typeof projPasteTakes==='function'&&projPasteTakes(file,said))
      return true;
    var fname=pasteNameOf(file);
    var fr=new FileReader();
    fr.onload=function(){
      var s=pres.slides[cur]; if(!s) return;
      var img=new Image();
      img.onload=function(){
        /* land it at a sane size: 30% of the page width, keeping the
           image's own aspect so it is not squashed on arrival */
        var pg=pageOf();
        var w=30,h=w*(img.naturalHeight/img.naturalWidth)
          *(pg.mm[0]/pg.mm[1]);
        if(!isFinite(h)||h<=0) h=24;
        if(h>80){h=80;w=h*(img.naturalWidth/img.naturalHeight)
          *(pg.mm[1]/pg.mm[0]);}
        s.annots=s.annots||[];
        /* the display copy goes on the page; the full-resolution bytes go
           to IndexedDB so a crop can be exported at the resolution it was
           cropped from */
        var payload=shrinkImage(img,fr.result,IMG_VIEW_EDGE);
        /* A frame asked for this one. The object-frame menu's clipboard
           row lands here rather than in placeImage, so the waiting frame
           has to be honoured in both places. takeObjInto is read once and
           cleared either way, so an unconsumed answer cannot aim the next
           picture at a forgotten frame. */
        var into=takeObjInto();
        if(into){
          frameTake(into,payload,img.naturalHeight/img.naturalWidth,s);
          if(fname) into.fname=fname;
          if(payload!==fr.result) keepOriginal(into,fr.result);
          markDirty();setTool('select');
          var li=stage.querySelector('.annot-layer');
          if(li){renderAnnots(li,s);
            selectAnnot(li,(s.annots||[]).indexOf(into));}
          toast('Pasted into the frame');
          return;
        }
        var at=dropTake(w,h)||roomSpot(w,h);
        var na={k:'image',x:at.x,y:at.y,w:at.w,h:at.h,src:payload};
        /* the name the file had, where the browser gives one (a picture
           copied in a file manager, or dropped); a screenshot has none. A
           browser never gives a page the file's folder. */
        if(fname) na.fname=fname;
        s.annots.push(na);
        /* the original, kept aside. Only worth keeping when it is
           actually bigger than what went on the page — otherwise the
           display copy is the original and a second copy of it would be
           pure waste. */
        if(payload!==fr.result) keepOriginal(na,fr.result);
        var many=dropIn(at,s,na);
        picSmallNew(na);   /* File size's switch */
        /* a caller with more to say says it once the picture is in */
        if(said) said();
        else if(many>1) toast(many+' pictures added');
        else toast((fname?'“'+fname+'” ':'Picture ')
          +(at.drop?'added':'pasted'));
      };
      img.onerror=function(){
        /* the others of its drop are still one step */
        if(dropSpot&&!dropLess()) markDirty();
        toast('That picture could not be read');};
      img.src=fr.result;
    };
    fr.readAsDataURL(file);
    return true;
  }
  /* the name a pasted or dropped picture's file had, or '' where the
     browser made one up (a screenshot is "image.png") */
  function pasteNameOf(file){
    var n=String((file&&file.name)||'').trim();
    if(!n||/^(image|blob|unknown|clipboard)(\.[a-z0-9]{1,5})?$/i.test(n))
      return '';
    return n;
  }
  /* Code pasted onto the canvas with no box open to receive it. It uses
     the same detector and look as pasting into a box, and lands the way
     pasteImageFile lands a screenshot: push, markDirty, re-render, select,
     say so. It is centred on its own computed width and placed high,
     because code is usually the thing being talked about rather than the
     thing in the corner. */
  /* the ordinary half of pasting words: a text box, in the deck's default
     body face, centred the way the code box is. Without it, prose would
     fall off the end of the paste handler and Ctrl+V would appear
     broken. */
  /* the words of copied markup: a paragraph (p, li, heading, a div that
     is one) to a line and a <br> a line, white space as a page shows it
     (kept in a <pre>); an empty <p>, or a block that holds only a <br> (an
     editor's blank line), is an empty line. null when the markup cannot be
     read. */
  var PASTE_BLOCK={P:1,DIV:1,LI:1,H1:1,H2:1,H3:1,H4:1,H5:1,H6:1,PRE:1,
    BLOCKQUOTE:1,TR:1,TABLE:1,TBODY:1,THEAD:1,UL:1,OL:1,DL:1,DT:1,DD:1,
    SECTION:1,ARTICLE:1,HEADER:1,FOOTER:1,FIGURE:1,FIGCAPTION:1,
    ADDRESS:1,HR:1,MAIN:1,ASIDE:1,NAV:1};
  var PASTE_SKIP={SCRIPT:1,STYLE:1,TEMPLATE:1,HEAD:1,TITLE:1,META:1,
    LINK:1,NOSCRIPT:1};
  function pasteHtmlText(html){
    var body=null;
    try{body=new DOMParser().parseFromString(String(html),'text/html').body;}
    catch(e){return null;}
    if(!body) return null;
    var out=[],cur='';
    function flush(){
      var t=cur.replace(/[ \t\f\v ]+/g,' ').replace(/ *\n */g,'\n')
        .replace(/^\s+|\s+$/g,'');
      if(t) out.push(t);
      cur='';
    }
    function walk(n,pre){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){
          cur+=pre?c.nodeValue:c.nodeValue.replace(/\s+/g,' ');
        } else if(c.nodeType===1){
          var t=c.nodeName;
          if(PASTE_SKIP[t]) continue;
          if(t==='BR'){cur+='\n';continue;}
          if(!PASTE_BLOCK[t]){walk(c,pre);continue;}
          flush();
          var had=out.length;
          walk(c,pre||t==='PRE');
          flush();
          if(out.length===had&&(t==='P'||c.querySelector('br'))
             &&!c.querySelector('img,svg,table,video,canvas'))
            out.push('');
        }
      }
    }
    walk(body,false);flush();
    while(out.length&&out[0]==='') out.shift();
    while(out.length&&out[out.length-1]==='') out.pop();
    return out.length?out.join('\n'):null;
  }
  function pasteTextBox(txt,keepType,htmlIn,at){
    var s=pres.slides[cur];if(!s) return false;
    var src=String(txt).replace(/\r/g,'').trim();
    if(!src) return false;
    s.annots=s.annots||[];
    var na={k:'text',x:8,y:14,text:src,
      w:Math.max(24,Math.min(60,Math.round(src.length/3)))};
    /* Put it back the way it was copied, but only when the words on the
       clipboard are the ones we watched leave a box of ours. A paste from
       anywhere else still lands as a plain box, and the memory cannot
       dress up text it has never seen. keepType is false on
       Ctrl+Shift+V, which means "plain". */
    var mem=(keepType&&lastTextCopy&&lastTextCopy.txt===src)
      ?lastTextCopy.a:null;
    /* words of ours copied in another window keep their look */
    var ours=(!mem&&keepType&&htmlIn)?pasteOurs(htmlIn):'';
    /* and what they point at comes with them, in the same step */
    if(mem||ours) needsPut(mem?lastTextCopy.need:needsRead(htmlIn));
    if(ours){
      var pso=paraTrim(parasParse(ours,null));
      if(pso.length) textPageSet(na,0,parasText(pso),
        parasPlain(pso,na)?'':parasHtml(pso));
    }
    if(mem){
      if(mem.style&&STYLE_DEFAULTS[mem.style]) na.style=mem.style;
      /* the look is baked on as well as named, so applyStyleTo is not
         what is wanted here -- it would overwrite the copied size with
         the style default and drop the rest */
      ['size','b','i','u','strike','font','color','align','lh','pspace',
       'paft','bg','bgc','bdc','md','maths'].concat(TFX_KEYS).forEach(function(k){
        if(mem[k]!==undefined) na[k]=mem[k];});
      if(mem.w) na.w=mem.w;
      /* the words as they looked, not the box's colour: taking the source
         box's colour would lose the colours on its words, so an ink word
         from a box that held purple underneath would come out purple */
      if(lastTextCopy.ps&&lastTextCopy.ps.length){
        var ps0=deep(lastTextCopy.ps);
        linksHere(ps0,null,pres.slides);
        textPageSet(na,0,parasText(ps0),
          parasPlain(ps0,na)?'':parasHtml(ps0));
      }
    }
    /* One line a paragraph. Words copied from a page, a document or
       another program come as text/plain with a blank line between
       paragraphs, so two paragraphs would become a box with an empty line
       between them. Where the copy carries its markup, the lines are its
       paragraphs (an empty paragraph stays a line of its own), as long as
       they hold exactly the plain text's words. */
    if(!mem&&!ours&&htmlIn){
      var hl=pasteHtmlText(htmlIn);
      if(hl&&hl!==src&&hl.replace(/\s+/g,'')===src.replace(/\s+/g,'')){
        na.text=hl;
        na.w=Math.max(24,Math.min(60,Math.round(hl.length/3)));
      }
    }
    na.x=Math.max(4,50-na.w/2);
    if(!at){
      var spot=freeSpot(na.x,na.y,na.w,wordsTall(na.text,na.w));
      na.x=spot.x;na.y=spot.y;
    }
    /* words dropped begin where they fell, on the slide */
    if(at){
      /* (a board has no edges to keep it inside) */
      var sb=isStarboard();
      na.x=Math.round((sb?at.x:Math.max(0,Math.min(100-na.w,at.x)))*10)/10;
      na.y=Math.round((sb?at.y:Math.max(0,Math.min(92,at.y)))*10)/10;
    }
    s.annots.push(na);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    toast(at?'Text dropped':'Text pasted');
    return true;
  }
  /* Ctrl+Shift+V with nothing in the internal buffer means "paste the
     clipboard as plain text", the same one-key way out the in-box paste
     has, for the canvas, where a wrong code detection would otherwise
     leave Ctrl+Z as the only exit. Armed for one paste event and
     self-clearing, the pendingPaste pattern. */
  var plainPasteT=null;
  function armPlainPaste(){
    if(plainPasteT) clearTimeout(plainPasteT);
    plainPasteT=setTimeout(function(){plainPasteT=null;},300);
  }
  function pasteCodeBox(txt){
    var s=pres.slides[cur];if(!s) return false;
    var f=codeFence(txt);
    var src=(f?f.src:txt).replace(/\r/g,'').replace(/\s+$/,'');
    if(!src) return false;
    s.annots=s.annots||[];
    /* a code box, in the fence's language or the one it looks like */
    var na=cbMake(src,f?f.lang:'');
    /* code in a language that runs is pasted as code that runs, with its
       Run button and Shift+Enter, as Runnable code is */
    if(CB_RUNS[cbLangOr(na.lang).id]) na.run=1;
    var spot=freeSpot(na.x,14,na.w||30,wordsTall(src,60));
    na.x=spot.x;na.y=spot.y;
    s.annots.push(na);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    toast(cbLangName(na.lang)+' code pasted. Ctrl+Shift+V pastes plain text');
    return true;
  }
  /* Ctrl+Shift+V / Ctrl+Alt+V are preventDefaulted on keydown, but not
     every engine agrees that this stops the paste event — and one that
     still fires would run the plain paste on top of the placed one. The
     explicit modes raise this for a beat; the timer clears it in case
     the event never comes at all. */
  var pasteHandled=null;
  function tookPaste(){
    if(pasteHandled) clearTimeout(pasteHandled);
    pasteHandled=setTimeout(function(){pasteHandled=null;},300);
  }
  /* ---- The picture on the clipboard, however it got there ----
     Three ways a paste of a picture used to come to nothing, all handled
     by one reader and one placer:
     * the caret was in a text box, and the handler returned on
       isContentEditable, so the picture went to the box's own paste, which
       only knows words;
     * the builder screen (mode 'create') was ruled out by the same line;
     * the picture was copied as part of a page selection (a notebook
       output, a web page) and travels as text/html with an <img> in it,
       not as an image item. */
  function clipboardImage(e){
    var cd=e.clipboardData; if(!cd) return null;
    var items=cd.items||[];
    for(var i=0;i<items.length;i++){
      if(items[i].type&&items[i].type.indexOf('image/')===0){
        var f=items[i].getAsFile&&items[i].getAsFile();
        if(f) return {file:f};
      }
    }
    var files=cd.files||[];
    for(var j=0;j<files.length;j++)
      if(files[j].type&&files[j].type.indexOf('image/')===0)
        return {file:files[j]};
    var html='';
    try{html=cd.getData('text/html')||'';}catch(err){}
    var m=html&&html.match(/<img\b[^>]*\ssrc=["']([^"']+)["']/i);
    if(m&&/^(data:image\/|https?:\/\/)/i.test(m[1])) return {src:m[1]};
    return null;
  }
  /* A picture pasted onto a flip book is a page of it. With a book
     selected, the picture goes in as the last page and the book turns to
     it, the same way "+ Pictures..." adds one. With no book selected the
     picture lands on the slide. */
  function pasteIntoFlip(pic){
    var bi=(typeof flipSelIdx==='function')?flipSelIdx():null;
    if(bi===null) return false;
    var s=pres.slides[cur],bk=s&&(s.annots||[])[bi];
    if(!bk) return false;
    function said(n){
      toast(n?('Pasted as page '+flipFrames(bk).length+' of the flip '
        +'book'):'That image could not be read');
    }
    if(pic.file) flipAddFiles(bk,[pic.file],said);
    else {
      /* a data: picture and a web address alike are read and kept as a
         page; only a site that refuses the read leaves the page as its
         address */
      fetch(pic.src).then(function(r){return r.blob();})
        .then(function(b){flipAddFiles(bk,[b],said);})
        .catch(function(){
          if(/^data:/i.test(pic.src)){said(0);return;}
          bk.frames=flipFrames(bk).slice();
          bk.frames.push({src:pic.src});
          bk.at=bk.frames.length-1;
          markDirty();renderSlide();
          if(typeof renderFlipPane==='function') renderFlipPane();
          toast('Pasted as page '+flipFrames(bk).length+' (linked)',6000);
        });
    }
    return true;
  }
  function pasteClipboardImage(pic,said){
    if(!pic) return false;
    if(pasteIntoFlip(pic)) return true;
    aimAtFrame();
    if(pic.file) return pasteImageFile(pic.file,said);
    if(/^data:/i.test(pic.src)){
      fetch(pic.src).then(function(r){return r.blob();})
        .then(function(b){pasteImageFile(b,said);})
        .catch(function(){toast('That picture could not be read');});
      return true;
    }
    /* a picture at an address is read and kept, the way the Images tab's
       own address entry does */
    placeFromAddress(pic.src);
    return true;
  }
  /* ---- A notebook figure on the clipboard ----
     The notebook's Copy (app.js, on the figure's own bar) puts three
     things on the clipboard: words for anywhere else (the title, where
     the notebook lives, the code), HTML with the picture for a document,
     and CELL_MIME, the ref and the notebook's path as JSON. It never puts
     the figure's HTML there: anything on a clipboard may have come from
     any page, so what lands on a slide is resolved here, from this page's
     own open notebooks or its own kept copies, exactly as a pick or a
     click does. The text's `# junoview-cell:` line is the same marker for
     the paths that can only read text (Home > Paste asks
     navigator.clipboard, which never hands over a custom type). */
  var CELL_MIME='application/x-junoview-cell';
  var CELL_MARK=/^#[ \t]*junoview-cell:[ \t]*(\S.*?)[ \t]+@(\S*)[ \t]*$/m;
  /* what was copied, from anything with getData (a paste event's
     clipboardData, or a stand-in over plain text). Null when it is not
     one of ours. Pure: no page state, so a test can run it. */
  function cellClipOf(cd){
    if(!cd||typeof cd.getData!=='function') return null;
    var o=null,raw='';
    try{raw=cd.getData(CELL_MIME)||'';}catch(e){}
    if(raw){try{o=JSON.parse(raw);}catch(e){o=null;}}
    if(!o||typeof o!=='object'||typeof o.ref!=='string'){
      var txt='';
      try{txt=cd.getData('text/plain')||'';}catch(e){}
      var m=CELL_MARK.exec(txt);
      o=m?{ref:m[1],where:m[2]}:null;
    }
    if(!o) return null;
    var ref=String(o.ref),cut=ref.indexOf('::');
    if(cut<1||cut>=ref.length-2) return null;
    function str(v){return typeof v==='string'?v:'';}
    return {ref:ref,path:str(o.path),title:str(o.title),kind:str(o.kind),
      url:str(o.url),where:str(o.where)};
  }
  /* the ref as this page knows it, or null. Copied in another Junoview
     (another port, the Pages build) it is that app's ref, and a notebook
     here with the same name is not the same notebook. It is matched by
     path before the ref, because the stem half is a display name another
     window may have numbered differently. A kept copy in EMBED counts: it
     is the deck's own, and it is what a placed frame shows anyway. */
  function cellWhere(){return location.host+location.pathname;}
  function cellRefHere(c){
    if(!c) return null;
    if(c.where&&c.where!==cellWhere()) return null;
    var anchor=splitRef(c.ref)[1];
    if(c.path){
      for(var i=0;i<APP.order.length;i++){
        var st=APP.order[i],sh=APP.shells[st];
        if(sh&&sh.path===c.path&&ITEMS[nsKey(st,anchor)])
          return nsKey(st,anchor);
      }
      /* its notebook is not open, and another with the same name is:
         binding would show that one's figure */
      if(ITEMS[c.ref]) return null;
    }
    var it=resolveRef(c.ref);
    return it?it.ns:null;
  }
  /* the copy made in this page, for the doors that cannot read the
     clipboard without asking (the right-click menu, Home > Paste, the
     keydown fallback). The newest copy wins, as slideCopy's does: a
     notebook Copy empties the object buffer, and copySel / slideCopy
     clear this. */
  var cellClip=null;
  function cellCopied(o){
    var c=cellClipOf({getData:function(t){
      return t===CELL_MIME?JSON.stringify(o||{}):'';}});
    if(!c) return;
    cellClip=c;clipBuf=[];clipGrpMeta={};
    objStamp=++clipSeq;   /* and it outranks a look copied before it */
  }
  /* Placement, the fifth path (the others: endPick, pickAdd, the strip's
     click, autoSlides). A selected empty frame takes the figure, as a pick
     fills it; a selected flip book takes it as a page; otherwise a new
     frame, centred or at the point ('here'), nudged clear of an earlier
     paste of the same figure. embedIfAbsent keeps its pixels and its
     notebook's path, as every path must. */
  function pasteCellClip(c,how,at){
    var s=pres.slides[cur]; if(!s||!c) return false;
    var ref=cellRefHere(c); if(!ref) return false;
    s.annots=s.annots||[];
    var sel=(typeof selAnnot==='number')?s.annots[selAnnot]:null;
    var fbi=(typeof flipSelIdx==='function')?flipSelIdx():null;
    var a=null,idx=-1,to=refHere(ref);
    if(sel&&sel.k==='cell'&&!sel.ref){a=sel;a.ref=to;idx=selAnnot;}
    else if(fbi!==null&&s.annots[fbi]){
      a=s.annots[fbi];idx=fbi;
      a.frames=flipFrames(a).slice();
      a.frames.push({ref:to});
      a.at=a.frames.length-1;
    } else {
      var w=46,h=40,pt=(how==='here'&&(at||pointerPct()))||{x:50,y:50};
      var x=pageKeep(pt.x-w/2,0,100-w);
      var y=pageKeep(pt.y-h/2,0,100-h);
      if(how!=='here') s.annots.forEach(function(b){
        if(b&&b.k==='cell'&&b.ref&&refCell(b.ref)===refCell(ref)
           &&Math.abs(b.x-x)<0.5
           &&Math.abs(b.y-y)<0.5){x=Math.min(100-w,x+3);y=Math.min(100-h,y+3);}
      });
      a={k:'cell',x:x,y:y,w:w,h:h,ref:to};
      s.annots.push(a);idx=s.annots.length-1;
    }
    if(typeof embedIfAbsent==='function') embedIfAbsent(a);
    markDirty();
    if(a.k==='flip'){renderSlide();
      if(typeof renderFlipPane==='function') renderFlipPane();}
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,idx);}
    var nb=splitRef(ref)[0]||'the notebook';
    var said=(a.k==='flip'?('Pasted as page '+a.frames.length+' of the flip '
      +'book'):((c.kind==='figure'||!c.kind?'Figure':'Cell')
      +' pasted from '+nb));
    if(!ITEMS[ref]){
      /* placed from the deck's kept copy (the notebook is not open
         here): right, and it shows -- but say how to make it live */
      var op=cellOpenAct(c);
      var m=said+', from its saved copy. Open “'+cellName(c)+'” and it '
        +'follows the notebook';
      if(op) toastActs(m,[op]); else toast(m,7000);
      return true;
    }
    if(!(typeof figPlacedOld==='function'&&figPlacedOld(a)))
      toast(said+'. The figure follows the notebook',5000);
    return true;
  }
  /* the two places a paste event is not on the canvas: typing in a box (it
     closes first, as a picture does) and the builder screen (the editor
     opens) */
  function cellPasteFrom(e,cc,opening){
    if(!cc||!cellRefHere(cc)) return false;
    e.preventDefault();
    if(opening) setUIMode('edit');
    else {histSettle();try{e.target.blur();}catch(err){}}
    return pasteCellClip(cc);
  }
  /* the copy names a notebook this page does not have open: say so, and
     offer the one step that makes the next paste a live figure */
  function cellName(c){
    return (c.path||'').split(/[\\/]/).pop()||splitRef(c.ref)[0];
  }
  /* the one step that makes a paste live: open the notebook it names.
     The path came off a clipboard, so it is offered only as a notebook,
     only in the app, only on a click -- and the server's source gate
     still decides */
  function cellOpenAct(c){
    var away=!!(c.where&&c.where!==cellWhere());
    if(APP.mode!=='app'||away||!/\.ipynb$/i.test(c.path)
       ||/^https?:/i.test(c.path)||typeof APP.openPath!=='function')
      return null;
    return ['Open the notebook',function(){APP.openPath(c.path);}];
  }
  function cellNotHere(c,pictured){
    var away=!!(c.where&&c.where!==cellWhere());
    var msg=(pictured?'Pasted as a picture: ':'')
      +(away?'copied from another Junoview, so it cannot follow its notebook'
        :('“'+cellName(c)+'” is not open. Open it and paste again to keep it updated'))+'.';
    var op=cellOpenAct(c);
    if(op) toastActs(msg,[op]); else toast(msg,7000);
  }
  /* for a picture that came with a figure this page cannot place: the
     picture's own toast gives way to the explanation */
  function cellSaid(cc){
    return cc?function(){cellNotHere(cc,true);}:undefined;
  }
  document.addEventListener('paste',clipBareStop,true);
  document.addEventListener('paste',function(e){
    /* the Ctrl+V keydown armed a fallback in case this event never comes
       (some engines fire no paste on a non-editable focus) — it did, so
       disarm it before anything else or the item would paste twice */
    if(pendingPaste){clearTimeout(pendingPaste);pendingPaste=null;}
    if(pasteHandled){
      clearTimeout(pasteHandled);pasteHandled=null;
      e.preventDefault();return;
    }
    if(deckEl.hidden||mode==='view') return;
    var tag=(e.target.tagName||'').toLowerCase();
    if(tag==='input'||tag==='textarea') return;
    /* nothing is pasted onto a slide the Style system or All text is
       covering (words pasted into All text's boxes are that box's) */
    if(document.getElementById('deck-design')
       ||document.getElementById('deck-alltext')
       ||(!e.target.isContentEditable&&keySheet())) return;
    var pic=clipboardImage(e);
    var cc=cellClipOf(e.clipboardData);   /* before any picture */
    var mk='',hk='';
    try{
      mk=e.clipboardData?e.clipboardData.getData('text/plain')||'':'';
      hk=e.clipboardData?e.clipboardData.getData('text/html')||'':'';
    }catch(err){}
    /* a spreadsheet's cells come with a picture of themselves: the words
       are what was copied */
    if(clipIsSheet(hk,mk)) pic=null;
    if(e.target.isContentEditable){
      if(e.target.closest('.an-table')&&!plainPasteT&&!cc
         &&pasteCells(mk,hk)){
        e.preventDefault();return;
      }
      if(!plainPasteT&&stage.contains(e.target)&&clipThings(e.clipboardData)){
        e.preventDefault();
        /* the words just typed are their own Undo step, under this one */
        histSettle();
        if(!isLogbook()) try{e.target.blur();}catch(err){}
        pasteBuf('auto');return;
      }
      /* a picture pasted while typing goes on the slide, beside the box,
         the way PowerPoint does it; the box closes first so its words are
         committed. Words still go into the box. */
      if(cellPasteFrom(e,cc)) return;   /* and so does a figure */
      if(!pic) return;
      e.preventDefault();
      histSettle();
      try{e.target.blur();}catch(err){}
      pasteClipboardImage(pic,cellSaid(cc));
      return;
    }
    if(mode==='create'){
      /* the builder screen has no canvas to paste words onto, but a
         picture can open the editor and land on the current slide */
      if(cellPasteFrom(e,cc,true)) return;
      if(!pic) return;
      e.preventDefault();
      setUIMode('edit');
      pasteClipboardImage(pic,cellSaid(cc));
      return;
    }
    /* a fresh internal copy left its marker on the OS clipboard — prefer
       the internal buffer over a stale clipboard image (see copySel) */
    var ours=!!clipSig&&clipNorm(mk)===clipSig;
    if(clipBuf.length&&(ours||mk.indexOf('junoview/items')===0)){
      e.preventDefault();pasteBuf();return;
    }
    if(slideClip&&(ours||mk.indexOf('junoview/slide')===0)){
      e.preventDefault();if(slidePaste(cur)) slideClipSaid('pasted');
      return;
    }
    /* a notebook figure. Ctrl+Shift+V still means plain words; a notebook
       this page does not have falls back to the picture that came with
       it, and says so */
    if(cc){
      e.preventDefault();
      if(plainPasteT){
        clearTimeout(plainPasteT);plainPasteT=null;
        if(mk) pasteTextBox(mk);
        return;
      }
      if(pasteCellClip(cc)) return;
      if(pic) pasteClipboardImage(pic,cellSaid(cc));
      else cellNotHere(cc,false);
      return;
    }
    if(pic){e.preventDefault();pasteClipboardImage(pic);return;}
    if(clipBuf.length&&!(clipMarked&&mk)){
      e.preventDefault();pasteBuf();return;}
    if(slideClip&&!(clipMarked&&mk)){
      e.preventDefault();if(slidePaste(cur)) slideClipSaid('pasted');
      return;}
    /* Plain text on the clipboard with no box open would otherwise fall
       off the end of this handler and do nothing. This is deliberately
       after the internal buffer: a fresh internal copy must beat a stale
       OS clipboard, whether the stale thing is an image or text. So this
       fires only when there is nothing of ours to paste. `mk` is the plain
       text already read off the event for the marker test, so there is no
       second read and no navigator.clipboard permission prompt. */
    if(plainPasteT){
      clearTimeout(plainPasteT);plainPasteT=null;
      if(mk){e.preventDefault();pasteTextBox(mk);}
      return;
    }
    if(mk&&pasteCells(mk,hk)) e.preventDefault();
    else if(mk&&mmdPaste(mk)) e.preventDefault();
    else if(mk&&looksLikeCode(mk)){e.preventDefault();pasteCodeBox(mk);}
    /* and prose lands as an ordinary text box. This is after the code
       branch, so detection still gets first look. */
    else if(mk&&mk.trim()){
      e.preventDefault();pasteTextBox(mk,true,hk);
    }
  });

  /* nudge the selection with the arrow keys (Shift = bigger step) */
  /* Move one item by a delta. A line has no x/y: it is two endpoints and
     any corners dragged into it, so "move" is different for it. One
     function, so no caller has to remember that. `s` is its slide, where
     that is not the one on screen. */
  function shiftAnnot(a,dx,dy,s){
    if(!a||(!dx&&!dy)) return;
    s=s||pres.slides[cur];
    /* A tied caption travels with its figure. This is the one translate
       helper, so every mover gets it: nudge, layout match, tidy-up,
       arrange. `_capMoving` stops the two ping-ponging when a caller
       moves both. */
    if(a.cap&&!_capMoving){
      var ci=capOfFig(s,a);
      /* (one locked in place stays, as in a drag) */
      if(ci>=0&&!pinned(s.annots[ci])){
        _capMoving=1;
        try{shiftAnnot(s.annots[ci],dx,dy,s);}finally{_capMoving=0;}
      }
    }
    if(a.k==='arrow'){
      /* an end on what it is joined to goes with that */
      var on=!!s&&(s.annots||[]).indexOf(a)>=0;
      if(!(on&&endHeld(s,a,1))){a.x1+=dx;a.y1+=dy;}
      if(!(on&&endHeld(s,a,2))){a.x2+=dx;a.y2+=dy;}
      if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){
        return [m[0]+dx,m[1]+dy];});
    } else if(a.anch){
      /* an anchored item is stored as a distance from its corner, so a
         page-space delta is not a delta on the stored number (moving right
         decreases "distance from the right edge"). Going out to page
         coordinates and back cannot get a sign wrong. */
      var ap=anchorPos(a,a.w,a.h);
      anchorSet(a,ap.x+dx,ap.y+dy,a.w,a.h);
    } else {a.x=(a.x||0)+dx;a.y=(a.y||0)+dy;}
  }
  var _capMoving=0;
  /* A caption whose figure is also in the set must not be moved twice,
     once as a member and again by its figure's tie. startMove guards this
     by skipping captions already in `movers`; anything else that moves a
     set has to do the same, and doing it in one named place keeps the next
     mover from getting it wrong. */
  function dropTiedCaptions(s,idxs){
    if(!s||!s.annots) return idxs;
    var figs={};
    idxs.forEach(function(i){
      var a=s.annots[i];
      if(a&&a.cap) figs[a.cap]=1;});
    return idxs.filter(function(i){
      var a=s.annots[i];
      return !(a&&a.capOf&&figs[a.capOf]);});
  }
  /* One undo entry per gesture, as for the opacity slider above. A held
     arrow key repeats about thirty times a second, and a markDirty() on
     every repeat would push sixty entries in two seconds, evict every
     earlier edit from the 50-deep stack, and make one Ctrl+Z step back
     0.4%. Every press is a quiet preview; the entry lands once, when the
     key comes up, or 300 ms after the last press for a press whose keyup
     never arrives. histSnap still holds the deck from before the first
     press, so that one push records the whole run. undo()/redo() settle
     first, so Ctrl+Z inside the 300 ms undoes the nudge and not the edit
     before it. */
  var nudgeT=null;
  function nudgeSettle(){
    if(!nudgeT) return;
    clearTimeout(nudgeT);nudgeT=null;
    markDirty();
  }
  function nudgeArm(){
    clearTimeout(nudgeT);
    nudgeT=setTimeout(nudgeSettle,300);
  }
  /* An arrow key moves what is drawn, as a drag does. Re-rendering the
     whole slide on every press (thirty a second while the key is held)
     is slow and re-fits every figure on it. Instead the press moves the
     items already on the page by the same page-percent the model moved
     (startMove's gesture path), redraws the arrows, whose ends follow what
     they are tied to, moves a group's frame with its members, and marks a
     moved item that has left the page (paintAnnots' STRAYS): everything a
     render would have drawn differently for a move. Anything this cannot
     move exactly (a title or subtitle, an item with nothing drawn for it)
     takes the full render. `before` is every item's place before the model
     moved, so a tied caption that travelled with its figure moves on the
     page too. */
  function nudgeLight(s,l,before,dx,dy){
    var ann=s.annots||[],moved=[];
    for(var i=0;i<ann.length;i++){
      var a=ann[i]; if(!a) continue;
      if(nudgeSpot(a)===before[i]) continue;
      if(a.k==='arrow') continue;            /* redrawn below */
      var els=$$('div.an-item[data-idx="'+i+'"]',l);
      if(els.length!==1) return false;
      moved.push({i:i,el:els[0]});
    }
    moved.forEach(function(m){
      m.el.style.left=((parseFloat(m.el.style.left)||0)+dx)+'%';
      m.el.style.top=((parseFloat(m.el.style.top)||0)+dy)+'%';
    });
    /* A group's frame is drawn round its members as they now stand, not
       the old frame moved: a position-locked member stays where it is, so
       the union changes shape (paintSel; redrawArrows' live path already
       hands a group to it) */
    if(ann.some(function(m){return m&&m.k==='arrow';}))
      redrawArrows(l,s,true);
    else if(l.querySelector('.an-grpframe')) paintSel(l);
    if(typeof mkFollow==='function') mkFollow(l,s);
    if(mode==='edit'){
      miniSoon();                 /* the Format button goes with its box */
      moved.forEach(function(m){
        var r=annotSeenPct(l,s,m.i);
        if(r) m.el.classList.toggle('an-offpage',
          r.l<-1||r.t<-1||r.r>101||r.b>101);
      });
      /* the arrows' hit lines were just drawn afresh, unmarked: mark them
         from the model, as paintAnnots' strays pass does, or an arrow
         nudged off the page takes the stage's scrollbars with it */
      var spill=false;
      ann.forEach(function(a,i){
        if(!a||a.hide||a.k!=='arrow') return;
        var r=annotRectPct(l,s,i); if(!r) return;
        var out=(r.l<-1||r.t<-1||r.r>101||r.b>101);
        if(out) spill=true;
        $$('.an-item[data-idx="'+i+'"]',l).forEach(function(el){
          el.classList.toggle('an-offpage',out);});
      });
      stage.classList.toggle('spill',
        spill||!!l.querySelector('.an-item.an-offpage'));
      /* a comment's marker sits on its object's corner, so it travels with
         it (cmtMount is a no-op with none open) */
      if(typeof cmtMount==='function') cmtMount(l,s);
      /* ...and a script button's Run tag on its corner */
      if(typeof scrPinMount==='function') scrPinMount(l,s);
    }
    return true;
  }
  function nudgeSpot(a){
    return a.k==='arrow'
      ?[a.x1,a.y1,a.x2,a.y2,JSON.stringify(a.mid||null)].join(',')
      :[a.x,a.y,a.anch||''].join(',');
  }
  function nudgeSel(dx,dy,quiet){
    var s=pres.slides[cur]; if(!s) return;
    var before=null;
    if(selAnnot==='t'||selAnnot==='s'){
      var tp=titleProps(s,selAnnot);tp.x+=dx;tp.y+=dy;
    } else {
      if(!s.annots) return;
      /* what is locked in place is not nudged; a caption beside a figure
         that stays goes on its own */
      var idxs=dropTiedCaptions(s,selIdxs().filter(function(i){
        return s.annots[i]&&!pinned(s.annots[i]);}));
      if(typeof mkFree==='function') idxs=mkFree(s,idxs);
      if(!idxs.length) return;
      if(idxs.every(function(i){return lineHeld(s,s.annots[i]);})){
        toast(LINE_HELD);return;}
      if(quiet) before=s.annots.map(function(m){return m?nudgeSpot(m):'';});
      idxs.forEach(function(i){shiftAnnot(s.annots[i],dx,dy);});
    }
    markDirty(!!quiet);
    var l=stage.querySelector('.annot-layer');
    if(!l) return;
    if(before&&nudgeLight(s,l,before,dx,dy)) return;
    renderAnnots(l,s);paintSel(l);
  }
  var dupBtn=$('#fmt-dup');
  /* Wrapped, not passed straight through. duplicateSel takes a `bare` flag
     and a listener is handed the MouseEvent as its first argument, which
     is truthy, so the ribbon's Duplicate button would silently become the
     stripped duplicate. */
  if(dupBtn) dupBtn.addEventListener('click',function(){duplicateSel();});
  var grpBtn=$('#fmt-group');
  if(grpBtn) grpBtn.addEventListener('click',groupSel);
  var ungBtn=$('#fmt-ungroup');
  if(ungBtn) ungBtn.addEventListener('click',ungroupSel);
