/* 32-mini-toolbar.js: the everyday formatting, beside the words you
   highlighted. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- The mini toolbar ----
     PowerPoint floats bold, italic, size and colour beside a highlighted
     run, because the ribbon is a long way up from the words.

     1. Nothing is a second copy. Every button here presses the ribbon's
        own control (as the keyboard does) and reads its pressed state back
        from it, so the two cannot disagree about what bold is or whether
        it is on. The swatches call the ribbon swatches' own
        applyTextColor.
     2. Words, not only icons. B, I, U and S are the ribbon's own faces;
        the swatch run is the ribbon's run. A- and A+ size the highlighted
        words, in points (sizeSelection), not the whole box.
     3. Text colour is a button. It opens the ribbon's colour menu beside
        this bar, and a swatch under the pointer previews on the words, as
        the ribbon's do.
     4. Every control is as wide as what is in it, and the rows are shared
        out so that they come out about as long as each other: the typeface
        and the size, the letters, the paragraph and the bar's own, then
        Text colour, Highlight and Box colour, each with its name in
        front.
     5. It appears for a highlighted run in words being typed in -- a text
        box's, a logbook's, a note's -- and for nothing else: not a caret
        alone, a table cell or the speaker notes, and not a text box that
        is merely selected, where it would sit over the slide. It stays until the words are no longer selected (a press on
        it and a scroll leave it there). Escape, typing, or a click
        elsewhere put it away.
     6. It keeps the selection. Every control swallows its mousedown, as
        the ribbon's do (onBtn), or the click would take the focus and the
        run with it before the command could ask what was selected.
     MINI_BTNS lists the buttons; each entry is one ribbon control, never a
     new behaviour. */
  var MINI_BTNS=[
    ['#fmt-bold','B','Bold (Ctrl+B)','mini-b'],
    ['#fmt-ital','I','Italic (Ctrl+I)','mini-i'],
    ['#fmt-under','U','Underline (Ctrl+U)','mini-u'],
    ['#fmt-strike','S','Strikethrough','mini-s'],
    ['#fmt-sup','x\u00b2','Superscript (Ctrl+Shift+=)',''],
    ['#fmt-sub','x\u2082','Subscript (Ctrl+=)',''],
    ['#tx-link','Link','Link the highlighted words (Ctrl+K)','mini-link',
      'link'],
    ['#fmt-clear','Clear','Take the formatting off (Ctrl+Space)',
      'mini-clear','eraser'],
    ['#anim-point','Point out','Circle or underline these words on a click',
      'mini-point','pointout']
  ];
  var miniEl=null,miniPend=false;
  /* the words the bar is over are an editor's own (a note's) */
  var miniOwn=false;
  function miniLab(host,txt){
    var l=document.createElement('span');
    l.className='mini-lab';l.textContent=txt;host.appendChild(l);
  }
  function miniBuild(){
    if(miniEl) return miniEl;
    var m=document.createElement('div');
    m.className='mini-tb';m.id='mini-tb';m.hidden=true;
    m.setAttribute('role','toolbar');
    m.setAttribute('aria-label','Format the highlighted words');
    m.addEventListener('mousedown',function(e){
      /* the size box takes the keys; everything else keeps the run */
      if(e.target&&e.target.classList
         &&e.target.classList.contains('mini-szin')){
        e.stopPropagation();return;}
      e.preventDefault();e.stopPropagation();});
    function rowNew(){
      var r=document.createElement('div');r.className='mini-row';
      m.appendChild(r);
      return r;
    }
    var r1=rowNew(),r2=rowNew(),r3=rowNew();
    function btn(p,host){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn mini-btn '+(p[3]||'');
      b.innerHTML=(p[4]?bic(p[4])+' ':'')+esc(p[1]);
      b.title=p[2];b.dataset.for=p[0];
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var real=$(p[0]); if(!real||real.disabled) return;
        real.click();
        miniSync();
      });
      host.appendChild(b);
    }
    /* the highlighted words' size, in points */
    var sz=document.createElement('span');sz.className='mini-size';
    var dn=document.createElement('button');
    dn.type='button';dn.className='dbtn mini-szb';dn.textContent='A\u2212';
    dn.title='Make the words smaller';
    var inp=document.createElement('input');
    inp.type='number';inp.min='0.2';inp.max='999';inp.step='any';
    inp.className='mini-szin';inp.setAttribute('aria-label',
      'Size of the highlighted words, in points');
    inp.title='Text size, in points';
    var un=document.createElement('span');un.className='mini-unit';
    un.textContent='pt';
    var up=document.createElement('button');
    up.type='button';up.className='dbtn mini-szb';up.textContent='A+';
    up.title='Make the words bigger';
    /* as the ribbon has them: the size, then A- and A+ side by side */
    sz.appendChild(inp);sz.appendChild(un);
    sz.appendChild(dn);sz.appendChild(up);
    holdRepeat(dn);holdRepeat(up);   /* held, they keep sizing */
    /* The typed size. Typing takes the focus from the box, and a box that
       loses it is closed and drawn again, so the run is kept as character
       offsets and put back when Enter is pressed: the box is opened again,
       the same words highlighted, then sized. */
    var keep=null;
    /* (a second press in the box, to select its number, finds the words
       already let go: the run kept at the first press stands) */
    inp.addEventListener('mousedown',function(){
      var k=fontRunKeep();if(k) keep=k;});
    function typed(){
      var pt=parseFloat(inp.value);
      if(!(pt>0)) return;
      /* the whole box: the ribbon's size box does it */
      if(!keep){
        var rb=$('#fmt-size');
        if(rb){
          rb.value=String(pt);
          rb.dispatchEvent(new Event('change',{bubbles:true}));
        }
        return;
      }
      if(!fontRunPut(keep)) return;
      if(sizeSelection(pt)) miniSize();
    }
    inp.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'){e.preventDefault();typed();}
      if(e.key==='Escape'){e.preventDefault();miniHide();}
    });
    [[dn,-1],[up,1]].forEach(function(p){
      p[0].addEventListener('click',function(e){
        e.stopPropagation();
        /* the whole box: the ribbon's A- and A+ */
        if(!wordsHeld()){
          var rb=$(p[1]>0?'#fmt-bigger':'#fmt-smaller');
          if(rb) rb.click();
          miniSize();
          return;
        }
        var now=selRunPt(); if(!(now>0)) return;
        if(sizeSelection(ptStep(now,p[1]),p[1])) miniSize();
      });
    });
    /* Pin: this bar at once, without the bubble, from now on */
    var pin=document.createElement('button');
    pin.type='button';pin.className='dbtn mini-pin';
    pin.innerHTML=bic('pin')+' Pin';
    pin.title='Show this bar straight away when words are highlighted';
    pin.setAttribute('aria-pressed',String(miniPinned()));
    pin.addEventListener('click',function(e){
      e.stopPropagation();miniPinSet(!miniPinned());});
    var fsel=document.createElement('select');
    fsel.className='mini-font';
    fsel.setAttribute('aria-label','Typeface of the highlighted words');
    fsel.title='Font';
    var fKeep=null;
    fsel.addEventListener('mousedown',function(){fKeep=fontRunKeep();});
    fsel.addEventListener('keydown',function(e){keysHeld(e);
      if(e.key==='Escape'){e.preventDefault();miniHide();}});
    fsel.addEventListener('change',function(){
      var v=fsel.value,k=fKeep;fKeep=null;
      if(typeof pushRecentFont==='function') pushRecentFont(v);
      if(k&&fontRunPut(k)&&fontSelection(v)){miniFontSync();return;}
      var rb=$('#fmt-font');   /* no words kept: the whole box, as Font */
      if(rb){rb.value=v;rb.dispatchEvent(new Event('change',{bubbles:true}));}
    });
    r1.appendChild(fsel);r1.appendChild(sz);r1.appendChild(pin);
    MINI_BTNS.slice(0,8).forEach(function(p){btn(p,r2);});
    [['Outdent',true,'Ctrl+Alt+['],['Indent',false,'Ctrl+Alt+]']]
      .forEach(function(x){
        /* not mini-btn: miniSync greys a mini-btn with no ribbon control to
           mirror, and these have none */
        var b=document.createElement('button');
        b.type='button';b.className='dbtn mini-ind';
        b.innerHTML=bic(x[1]?'outdent':'indent')+' '+x[0];
        b.title=x[2];
        b.addEventListener('click',function(e){
          e.stopPropagation();listIndent(x[1]);});
        r3.appendChild(b);
      });
    btn(MINI_BTNS[8],r3);
    /* the rest of what there is to set, in the Format panel (30b). It has
       no row of its own: a bar one row taller stops fitting over the words
       near the top of a slide */
    var all=document.createElement('button');
    all.type='button';all.className='dbtn mini-all';
    all.innerHTML=bic('format')+' Format';
    all.title='Everything you can change about these words';
    all.addEventListener('click',function(e){
      e.stopPropagation();miniHide();fmtPaneOpen();});
    r3.appendChild(all);
    /* The colours, one row each and stacked: Text colour, Highlight and
       Box colour. Each is its name, the colours used most recently (filled
       by miniSwatches) and More for every other, so the three runs line up
       under one another. */
    function colourRow(lab,target,id,title){
      var g=rowNew();
      miniLab(g,lab);
      var sw=document.createElement('span');
      sw.className='mini-sw';sw.dataset.t=target;g.appendChild(sw);
      var door=document.createElement('button');
      door.type='button';door.className='dbtn mini-door';door.id=id;
      door.textContent='More ▾';door.title=title;
      door.setAttribute('aria-haspopup','true');
      door.setAttribute('aria-expanded','false');
      door.addEventListener('click',function(e){
        e.stopPropagation();
        var rr=miniRange(),box=(rr&&rr!=='keep')
          ?rr.getBoundingClientRect():null;
        cpDoorFromBar(door,target,function(menu){miniBeside(menu,box);});
      });
      g.appendChild(door);
      return g;
    }
    colourRow('Text colour','text','mini-txcol',
      'See every text colour');
    colourRow('Highlight','highlight','mini-highlight',
      'See every highlight colour');
    /* the box behind the words: a text box's own, not a logbook's or a
       note's, which have no box (miniSync) */
    colourRow('Box colour','fill','mini-boxcol',
      'See every box colour').classList
      .add('mini-boxrow');
    /* The deck's word styles (Emphasis, Term, Code) are the ribbon's Word
       style group, not a row here: the bar keeps to font, colour and
       paragraph. */
    /* in a logbook, the paragraph's style, there and nowhere else: the
       headings on one row, the others on another */
    var r4=rowNew(),r5=rowNew();
    [r4,r5].forEach(function(r){r.classList.add('mini-lbrow');r.hidden=true;});
    LB_STYLES.forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn mini-pst';b.dataset.st=p[0];
      b.textContent=p[1];
      b.setAttribute('aria-pressed','false');
      b.addEventListener('click',function(e){
        e.stopPropagation();lbStyle(p[0]);miniSync();});
      (/^h\d$/.test(p[0])?r5:r4).appendChild(b);
    });
    deckEl.appendChild(m);
    miniEl=m;
    return m;
  }
  /* the colour menu beside the bar, starting level with it and running
     down, on whichever side leaves the words in sight: a preview under the
     menu is no preview. With no room at either side it stays where
     floatMenu put it. */
  function miniBeside(menu,words){
    var b=miniEl.getBoundingClientRect();
    /* floatMenu held it to the room under its button: beside the bar there
       is all there is from the bar's top down */
    var held=menu.style.maxHeight,room=Math.floor(window.innerHeight-b.top-8);
    if(parseFloat(held)<room) menu.style.maxHeight=room+'px';
    var mw=menu.offsetWidth,mh=menu.offsetHeight;
    var top=Math.max(8,Math.min(b.top,window.innerHeight-mh-8));
    function covers(left){
      if(!words) return 0;
      return Math.max(0,Math.min(left+mw,words.right)
        -Math.max(left,words.left))
        *Math.max(0,Math.min(top+mh,words.bottom)
        -Math.max(top,words.top));
    }
    var best=null;
    [b.right+6,b.left-6-mw].forEach(function(left){
      if(left<8||left+mw>window.innerWidth-8) return;
      if(best===null||covers(left)<covers(best)) best=left;
    });
    if(best===null){menu.style.maxHeight=held;return;}
    menu.style.left=Math.round(best)+'px';
    menu.style.top=Math.round(top)+'px';
  }
  /* A run as character offsets into its box, and back (the typed size).
     In a box of paragraphs each end is kept as its paragraph and the place
     in it as well (`p`): an empty line has no characters, and counted by
     those alone a caret on one comes back at the end of the line above. */
  function runOffsets(el,r){
    var pre=document.createRange();pre.selectNodeContents(el);
    pre.setEnd(r.startContainer,r.startOffset);
    var s=pre.toString().length;
    var o={s:s,e:s+r.toString().length};
    var a=paraAt(el,r.startContainer,r.startOffset),
      b=paraAt(el,r.endContainer,r.endOffset),ps=a&&b?paraEls(el):null;
    if(ps) o.p=[ps.indexOf(a),lbOffIn(a,r.startContainer,r.startOffset),
      ps.indexOf(b),lbOffIn(b,r.endContainer,r.endOffset)];
    return o;
  }
  function runRange(el,o){
    var ps=o.p?paraEls(el):null;
    if(ps&&ps[o.p[0]]&&ps[o.p[2]]){
      var a=lbPoint(ps[o.p[0]],o.p[1]),b=lbPoint(ps[o.p[2]],o.p[3]),
        q=document.createRange();
      q.setStart(a[0],a[1]);q.setEnd(b[0],b[1]);
      return q;
    }
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null);
    var n,pos=0,r=document.createRange(),gotS=false;
    while((n=w.nextNode())){
      var len=n.nodeValue.length;
      /* (words that begin a line begin in it, not at the end of the line
         before) */
      if(!gotS&&(o.s<pos+len||(o.s>=o.e&&o.s<=pos+len))){
        r.setStart(n,o.s-pos);gotS=true;}
      if(gotS&&o.e<=pos+len){r.setEnd(n,o.e-pos);break;}
      pos+=len;
    }
    return gotS?r:null;
  }
  function runRestore(el,o){
    var r=runRange(el,o);
    if(!r) return false;
    var sel=window.getSelection();
    sel.removeAllRanges();sel.addRange(r);
    return true;
  }
  /* the highlighted words, kept across a press on a list or the size box
     (which takes the focus and closes the box), and put back. A box of the
     slide is found again by its place there; words of an editor's own (a
     note's, 20 txOwnA) are that editor's, which stays on the page. With
     `caret` a bare caret is kept as well, and typing goes on from it. */
  function fontRunKeep(caret){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||!sel||!sel.rangeCount||sel.isCollapsed&&!caret) return null;
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
    var k=null;
    if(txOwnA(el)) k={el:el,o:runOffsets(el,r)};
    else {
      var it=el.closest?el.closest('.an-item[data-idx]'):null;
      if(it) k={idx:it.getAttribute('data-idx'),o:runOffsets(el,r)};
    }
    if(k) setTimeout(function(){keptMark(k);},0);
    return k;
  }
  function keptBox(k){
    var nt=k.el;
    if(!nt){
      var layer=stage.querySelector('.annot-layer');
      nt=layer&&layer.querySelector('.an-item[data-idx="'+k.idx+'"] .an-tx');
    }
    return nt&&nt.isConnected?nt:null;
  }
  /* The kept words stay lit while a size or a typeface is typed or
     picked: the box lets go of its highlight as the focus leaves it, and
     words that went dark read as words no longer chosen. A CSS highlight,
     set after the box has been drawn again for the blur; it goes when the
     focus goes anywhere but the size boxes, the typeface lists and the
     search box. */
  function keptMark(k){
    if(!window.CSS||!CSS.highlights||typeof Highlight!=='function') return;
    var ae=document.activeElement;
    if(!ae||!ae.matches||!ae.matches(KEPT_FOR)) return;
    var nt=keptBox(k),r=nt&&runRange(nt,k.o);
    if(r) CSS.highlights.set('jv-kept',new Highlight(r));
  }
  var KEPT_FOR='.mini-szin,.mini-font,#fmt-size,#fmt-font,#rbn-search-in';
  function keptUnmark(){
    try{if(window.CSS&&CSS.highlights) CSS.highlights.delete('jv-kept');}
    catch(e){}
  }
  document.addEventListener('focusin',function(e){
    var t=e.target;
    if(!t||!t.matches||!t.matches(KEPT_FOR)) keptUnmark();
  });
  function fontRunPut(k){
    if(!k) return false;
    keptUnmark();
    var nt=keptBox(k);
    if(!nt) return false;
    /* (an editor of its own begins again as it takes the focus) */
    if(nt._beginEdit&&!k.el) nt._beginEdit();
    nt.focus();
    return runRestore(nt,k.o);
  }
  /* what the highlighted words are seen through: the slide's stage, or,
     for words of an editor's own, the part of the note that scrolls */
  function miniView(){
    var el=activeTextEditable();
    var own=el&&txOwnA(el)&&el.closest?(el.closest('.jn-ed-in')||el):null;
    return {own:!!own,box:(own||stage).getBoundingClientRect()};
  }
  /* the mini toolbar's typeface list, the ribbon's own faces */
  function miniFontSync(){
    var fs=miniEl&&miniEl.querySelector('.mini-font');
    if(!fs||document.activeElement===fs) return;
    var src=$('#fmt-font');
    if(src&&fs._from!==src.innerHTML){
      fs.innerHTML=src.innerHTML;fs._from=src.innerHTML;
      var cu=fs.querySelector('option[value="__custom"]'); if(cu) cu.remove();
    }
    var f=selRunFont();
    if(!fs.querySelector('option[value="'+String(f).replace(/"/g,'')+'"]')){
      var o=document.createElement('option');o.value=f;o.textContent=f;
      fs.appendChild(o);
    }
    fs.value=f;
  }
  /* the size box reads the highlighted words' size */
  function miniSize(){
    var inp=miniEl&&miniEl.querySelector('.mini-szin');
    if(!inp||document.activeElement===inp) return;
    ptFieldShow(inp,drawnPts());
  }
  /* the deck's quick colours, rebuilt each time the bar shows: the row
     is the deck's and changes with it */
  function miniSwatches(){
    if(!miniEl) return;
    var row=typeof quickRow==='function'?quickRow():[];
    $$('.mini-sw',miniEl).forEach(function(host){
      var t=host.dataset.t;
      host.innerHTML='';
      row.forEach(function(ref){
        var b=document.createElement('button');
        b.type='button';b.className='qk-sw mini-swb';
        b.style.background=tokVal(ref);
        b.title=(t==='text'?'Text colour: '
          :t==='highlight'?'Highlight: ':'Box colour: ')+colorLabel(ref);
        b.setAttribute('aria-label',b.title);
        b.addEventListener('click',function(e){
          e.stopPropagation();pvEnd(false);
          if(t==='text') applyTextColor(ref);
          else if(t==='highlight') applyHighlightColor(ref);
          else applyFillColor(ref);
          miniSync();});
        b.addEventListener('mouseenter',function(){
          if(t==='highlight') pvMark(tokVal(ref));
          else if(t==='text') pvColour('text',ref);
          else pvColour('fill',ref);});
        b.addEventListener('mouseleave',function(){pvEnd(false);cpPreview();});
        host.appendChild(b);
      });
    });
  }
  function miniSync(){
    if(!miniEl) return;
    miniFontSync();
    miniCsSync();
    /* a note's words link to other notes, by [[ (59e): the deck's Link,
       to a page or to a slide while presenting, is not theirs */
    var lk=miniEl.querySelector('.mini-link');
    if(lk) lk.hidden=miniOwn;
    /* (nothing comes on a click there) */
    var po=miniEl.querySelector('.mini-point');
    if(po) po.hidden=miniOwn||!!presKind(pres);
    var bx=miniEl.querySelector('.mini-boxrow');
    if(bx) bx.hidden=miniOwn||isLogbook();
    /* (a note has no panel, and one that is open needs no door) */
    var al=miniEl.querySelector('.mini-all');
    if(al) al.hidden=miniOwn||!$('#fmtpane')||miniPanelUp();
    $$('.mini-btn',miniEl).forEach(function(b){
      var real=$(b.dataset.for);
      b.disabled=!real||real.disabled;
      b.setAttribute('aria-pressed',
        (real&&real.getAttribute('aria-pressed')==='true')?'true':'false');
    });
  }
  /* Word style on the ribbon, beside Font: the bar's own verbs. A press
     keeps the highlighted words (no focus taken) */
  function wordStyleRowBoot(){
    $$('.rbn-cs',deckEl).forEach(function(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!wordStyleSelection(b.dataset.cs))
          toast('Highlight some words first',4000);
        miniCsSync();
      });
    });
    var ch=$('#ws-change');
    if(ch) ch.addEventListener('click',function(e){
      e.stopPropagation();
      var cs=selRunWordStyle();
      openDesignAt('ws:'+(cs||'em'));
    });
    document.addEventListener('selectionchange',function(){
      var cs=activeTextEditable()?selRunWordStyle():'';
      $$('.rbn-cs',deckEl).forEach(function(b){
        var on=String(b.dataset.cs===cs);
        if(b.getAttribute('aria-pressed')!==on) b.setAttribute('aria-pressed',on);
      });
    });
  }
  function miniCsSync(){
    if(!miniEl) return;
    /* a logbook's paragraph styles, and a note's (whose words are typed as
       a logbook's): the paragraph's pressed */
    var jt=typeof jnTxEl==='function'?jnTxEl():null;
    var lb=!!jt||(typeof isLogbook==='function'&&isLogbook());
    $$('.mini-lbrow',miniEl).forEach(function(r){r.hidden=!lb;});
    if(!lb) return;
    var tx=jt||lbEditor(),st=null;
    if(tx){
      var ps=paraTouched(tx,true);
      if(ps.length){
        st=ps[0].getAttribute('data-st')||'';
        if(!ps.every(function(p){return (p.getAttribute('data-st')||'')===st;}))
          st=null;
      }
    }
    $$('.mini-pst',miniEl).forEach(function(b){
      b.setAttribute('aria-pressed',String(st!==null&&b.dataset.st===st));});
  }
  /* ---- A bubble first ----
     Highlighted words bring up a small Format bubble at their end, and a
     text box selected or with a caret in it brings it up at the box's
     corner (in a logbook only highlighted words do, once the mouse is
     let go); the bar opens
     from it and stays open while the words stay highlighted or the caret
     stays in the box. Pin on
     the bar has it open at once instead, kept in this browser. With the
     Format panel open there is no bubble: the panel has all of it. */
  var MINI_PIN_KEY='jv-mini-pin',miniOpen=false,miniBub=null;
  /* A mouse button held down on a logbook's page: the bubble waits for its
     release, as Word's does. Shown under a drag it lies where the pointer
     goes next, and a drag over it highlights from far up the text. */
  var miniHeld=false;
  function miniPinned(){
    try{return localStorage.getItem(MINI_PIN_KEY)==='1';}catch(e){return false;}
  }
  function miniPinSet(on){
    try{
      if(on) localStorage.setItem(MINI_PIN_KEY,'1');
      else localStorage.removeItem(MINI_PIN_KEY);
    }catch(e){}
    var pb=miniEl&&miniEl.querySelector('.mini-pin');
    if(pb) pb.setAttribute('aria-pressed',String(!!on));
  }
  function miniPanelUp(){
    var p=$('#fmtpane');return !!p&&!!p.getClientRects().length;}
  function miniBubble(){
    if(miniBub) return miniBub;
    var b=document.createElement('button');
    b.type='button';b.className='dbtn mini-bubble';b.id='mini-bubble';
    b.hidden=true;
    b.innerHTML=bic('styles')+' Format';
    b.title='Change the font, size, colour and style';
    b.setAttribute('aria-label','Format the words');
    /* the press keeps the words highlighted */
    b.addEventListener('mousedown',function(e){
      e.preventDefault();e.stopPropagation();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      miniOpen=true;b.hidden=true;miniPlace();
    });
    deckEl.appendChild(b);
    miniBub=b;
    return b;
  }
  function miniHide(){
    /* (the ribbon's size and typeface boxes and the search box, while they
       have the focus, still hold the words) */
    var ae=document.activeElement;
    if(!ae||!ae.matches||!ae.matches(KEPT_FOR)
       ||(miniEl&&miniEl.contains(ae))) keptUnmark();
    if(miniEl&&!miniEl.hidden) miniEl.hidden=true;
    if(miniBub&&!miniBub.hidden) miniBub.hidden=true;
    miniOpen=false;
  }
  function miniRange(){
    if(mode!=='edit'||deckEl.hidden) return null;
    /* while its own size box is being typed in, it stays where it is */
    if(miniEl&&!miniEl.hidden&&miniEl.contains(document.activeElement))
      return 'keep';
    /* and while the colour menu is open: its Hex box takes the focus,
       which closes the box the bar sits over */
    if(miniEl&&!miniEl.hidden&&cpEl&&!cpEl.hidden) return 'keep';
    /* an object is about to be pointed at (Match, Paint style): the bar
       would lie over the ones beside this. So would it over a part that is
       to be picked, under the Point out pop-up, and over the slide while it
       is played. */
    if(miniHeld||matchArm||pto||prtArm||storyPlayRun) return null;
    var el=activeTextEditable(); if(!el) return miniBoxAlone();
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount) return null;
    /* a caret with nothing highlighted: the bar is the whole box's, and
       goes by the box's edges rather than the words' */
    if(sel.isCollapsed){
      /* (an editor of its own -- a note, a logbook's page -- has its own
         buttons, and the bar is there only for highlighted words; in a
         logbook it is for highlighted words alone, a text box's too) */
      if(!el.contains(sel.anchorNode)||txOwnA(el)||isLogbook()) return null;
      var box=el.closest('.an-item')||el;
      /* a logbook's page is the whole column: a bubble at its corner
         would float over the page for as long as it is being written */
      if(box.classList&&box.classList.contains('lb-body')) return null;
      return {getBoundingClientRect:function(){
          return box.getBoundingClientRect();},
        getClientRects:function(){return [box.getBoundingClientRect()];},
        endContainer:sel.focusNode,endOffset:sel.focusOffset};
    }
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
    /* (a picture's own line is a zero-width space, not words) */
    if(!String(r.toString()).split(String.fromCharCode(8203)).join('').trim())
      return null;
    return r;
  }
  /* one text box selected, not being typed in: the bar is the box's, and
     its buttons are the ribbon's, which act on the whole box. Not in a
     logbook, where the bar is for highlighted words alone. */
  function miniBoxAlone(){
    var s=pres.slides[cur];
    if(typeof selAnnot!=='number'||(selSet&&selSet.length>1)) return null;
    var a=s&&annotByIdx(s,selAnnot);
    if(!a||a.k!=='text'||a.md||isLogbook()) return null;
    var layer=stage.querySelector('.annot-layer');
    var it=layer&&layer.querySelector('.an-item[data-idx="'+selAnnot+'"]');
    if(!it) return null;
    var r=it.getBoundingClientRect();
    return {getBoundingClientRect:function(){return r;},
      getClientRects:function(){return [r];},endContainer:null,endOffset:0};
  }
  function miniPlace(){
    miniPend=false;
    var r=miniRange();
    if(r==='keep') return;
    if(!r){miniHide();return;}
    var rr=r.getBoundingClientRect();
    if(!rr.width&&!rr.height){miniHide();return;}
    var bub=!miniOpen&&!miniPinned();
    /* With all the text selected, words running past the view would put
       the bar over the tabs. It goes by the visible line nearest the end
       the selection was made towards (the end, for Select all). */
    var mv=miniView(),view=mv.box;
    miniOwn=mv.own;
    if(bub&&!miniOwn&&miniPanelUp()){miniHide();return;}
    /* nothing of it in view (a board moved, a slide zoomed in): no bar
       at the window's edge for it */
    if(rr.right<=view.left||rr.left>=view.right||rr.bottom<=view.top
       ||rr.top>=view.bottom){miniHide();return;}
    if(rr.top<view.top||rr.bottom>view.bottom){
      var vis=[].slice.call(r.getClientRects()).filter(function(x){
        return x.width&&x.bottom>view.top&&x.top<view.bottom;});
      if(vis.length){
        var sel=window.getSelection();
        var fwd=!sel||(sel.focusNode===r.endContainer
          &&sel.focusOffset===r.endOffset);
        rr=fwd?vis[vis.length-1]:vis[0];
      }
    }
    /* below the ribbon, and below what lies between it and the slide: the
       story's buttons are for the object the bar is over */
    var bar=$('#edit-tools');
    var floor=Math.max(bar?bar.getBoundingClientRect().bottom+4:0,
      mv.own?0:view.top);
    if(bub){
      /* the bubble, at the end of the highlighted words: above the line,
         or below it with no room above */
      if(miniEl&&!miniEl.hidden) miniEl.hidden=true;
      var bb=miniBubble();
      bb.hidden=false;
      var sel2=window.getSelection();
      var atEnd=!sel2||(sel2.focusNode===r.endContainer
        &&sel2.focusOffset===r.endOffset);
      var lines=[].slice.call(r.getClientRects()).filter(function(x){
        return x.width;});
      var ln=lines.length?(atEnd?lines[lines.length-1]:lines[0]):rr;
      if(ln.bottom<rr.top||ln.top>rr.bottom) ln=rr;
      var bw=bb.offsetWidth,bh=bb.offsetHeight;
      var bt=ln.top-bh-6;
      /* words over several lines: above their last line is on the words
         themselves, so it goes under that line */
      if(bt<floor||(ln.top>rr.top+4&&lines.length>1)) bt=ln.bottom+6;
      var bl=(atEnd?ln.right:ln.left)-bw/2;
      /* clear of the handle that turns the box, on a narrow one */
      var turn=stage.querySelector('.annot-layer .an-item.sel>.an-rotate');
      var tr=turn&&turn.getBoundingClientRect();
      if(tr&&tr.width&&bl<tr.right+4&&bl+bw>tr.left-4
         &&bt<tr.bottom+2&&bt+bh>tr.top-2) bl=tr.right+6;
      var edge0=mv.own?8:view.left+4;
      bl=Math.max(Math.max(8,edge0),Math.min(bl,window.innerWidth-bw-8));
      bt=Math.max(Math.max(8,floor),Math.min(bt,window.innerHeight-bh-8));
      bb.style.left=Math.round(bl)+'px';bb.style.top=Math.round(bt)+'px';
      return;
    }
    if(miniBub&&!miniBub.hidden) miniBub.hidden=true;
    var m=miniBuild();
    var wasHidden=m.hidden;
    if(wasHidden) miniSwatches();
    m.hidden=false;
    miniSync();miniSize();
    /* Open over the same box, which has not moved: the bar stays where it
       is. Words made bigger or smaller, or another run of the same box
       highlighted, would otherwise walk it about under the pointer. */
    var host=miniHost(),hr=host&&host.getBoundingClientRect();
    if(!wasHidden&&host&&m._host===host&&m._hx===Math.round(hr.left)
       &&m._hy===Math.round(hr.top)) return;
    m._host=host;
    m._hx=hr?Math.round(hr.left):null;m._hy=hr?Math.round(hr.top):null;
    var w=m.offsetWidth,h=m.offsetHeight;
    var top=rr.top-h-10;
    if(top<floor) top=rr.bottom+10;   /* no room above: below */
    var left=rr.left+rr.width/2-w/2;
    /* within the stage: over the thumbnails its left end would be under
       their resize handle, and a button there could not be pressed */
    var edge=mv.own?8:view.left+4;
    left=Math.max(Math.max(8,edge),Math.min(left,window.innerWidth-w-8));
    /* never over the ribbon, the tabs above it or the story */
    top=Math.max(Math.max(8,floor),Math.min(top,window.innerHeight-h-8));
    m.style.left=Math.round(left)+'px';m.style.top=Math.round(top)+'px';
  }
  /* the box the bar is over: the one being typed in, or the one selected */
  function miniHost(){
    var el=activeTextEditable();
    if(el) return (el.closest&&el.closest('.an-item'))||el;
    var layer=stage.querySelector('.annot-layer');
    return typeof selAnnot==='number'&&layer
      ?layer.querySelector('.an-item[data-idx="'+selAnnot+'"]'):null;
  }
  function miniSoon(){
    if(miniPend) return;
    miniPend=true;
    requestAnimationFrame(miniPlace);
  }
  function miniBoot(){
    document.addEventListener('selectionchange',miniSoon);
    /* anything that moves the words out from under it: it follows them,
       for as long as they are selected (the stage scrolling, or a note) */
    deckEl.addEventListener('scroll',miniSoon,true);
    window.addEventListener('resize',miniSoon);
    /* (an open menu takes Escape first: the words are still selected) */
    document.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&!overlayStack.length&&!e.defaultPrevented)
        miniHide();},true);
    document.addEventListener('mousedown',function(e){
      var t=e.target;
      if(!t||!t.closest||!t.closest('.annot-layer')) return;
      if(!activeTextEditable()) miniHide();
    },true);
    /* Shift or Ctrl held, the next press adds an object to the selection:
       the bar lets that press through to whatever lies under it */
    function aside(e){
      var on=!!(e.shiftKey||e.ctrlKey||e.metaKey)&&!activeTextEditable()
        &&!(miniEl&&miniEl.contains(document.activeElement));
      [miniEl,miniBub].forEach(function(b){
        if(b) b.classList.toggle('mini-aside',on);});
    }
    document.addEventListener('keydown',aside,true);
    document.addEventListener('keyup',aside,true);
    window.addEventListener('blur',aside);
    /* a press on a logbook's page holds the bar back until it is let go */
    document.addEventListener('mousedown',function(e){
      if(e.button!==0||!stage||!stage.contains(e.target)||!isLogbook()) return;
      miniHeld=true;miniHide();
    },true);
    function miniLetGo(e){
      if(!miniHeld||(e.type==='mousemove'&&(e.buttons&1))) return;
      miniHeld=false;miniSoon();
    }
    document.addEventListener('mouseup',miniLetGo,true);
    document.addEventListener('mousemove',miniLetGo,true);
    window.addEventListener('blur',miniLetGo);
  }
