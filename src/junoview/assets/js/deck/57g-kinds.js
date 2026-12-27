/* 57g-kinds.js: three kinds of deck: presentations, logbooks and
   starboards, and the documents grouped with one.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A presentation, a logbook, a starboard ----
     All three are decks: one editor, one ribbon, one file, one save.
     `pres.kind` says which, and is absent for a presentation.
       A logbook (57h) is pages of running text: one text for the whole
         document, laid over its A4 pages as a word processor does,
         flowing from page to page and round the pictures on them.
       A starboard (57i) is one endless board: no slides, no animation,
         a plane you pan and zoom, and a starting point it opens on and
         presents from.
     The kind changes the editor's chrome: the slide strip, the Animation
     tab, transitions, layouts and New slide go away for both (a logbook
     makes its own pages; a board has one), and each gets the groups its
     work needs. kindApply runs from applyPage, which every render passes
     through, so the editor is always dressed for the deck on screen.
     Kinds also group. Adding a logbook or a starboard to a talk from the
     Combine tab puts it in the talk's group (`pres.group`, a list of
     names), and each opens as a tab of its own beside the talk, in its
     own mode. Presentations still go into a talk as parts; a logbook or a
     board cannot be slides, so it goes in beside them. */
  function presKind(p){
    var k=p&&p.kind;
    return (k==='logbook'||k==='starboard'||k==='notes')?k:'';
  }
  function isLogbook(p){return presKind(arguments.length?p:pres)==='logbook';}
  function isStarboard(p){return presKind(arguments.length?p:pres)==='starboard';}
  /* the words a listing says for one: "logbook", "N pages" */
  function kindWord(k){
    return k==='logbook'?'logbook':k==='starboard'?'starboard'
      :k==='notes'?'notes page':'';
  }
  /* What goes away. Tagged once at boot onto the groups and every control
     in them, so a control a ribbon layout (07) moves into a group of its
     own keeps the tag and still goes. kindHides answers for one element;
     syncRibbonGroups asks it as it asks `hidden`, so a group with nothing
     left is taken off the row and an empty tab off the strip. */
  var KIND_OFF={
    logbook:['.rbn-anim','.rbn-point','.rbn-exit','.rbn-mop','.rbn-chs','.rbn-film','.rbn-flipfx','.rbn-build','.rbn-story',
      '.rbn-adv',
      '#pl-auto',
      '.rbn-rule','.rbn-order','#anim-timing-group','.rbn-trans','.rbn-transpv',
      '.rbn-slides','.rbn-this','.rbn-layout','.rbn-version',
      '#mi-unlinked','#mi-pptx','#mi-pptx-some','#pz-new','#pz-add','#pz-split','#hm-tofile',
      /* a video is of a talk */
      '#mi-video',
      '#vw-versions','#vw-sorter','#vw-scroll','#vw-scroll-lines',
      '#vw-scroll-dir','#vw-scroll-rail','#hm-notes',
      /* Layout's Page has its own Size, beside Margins */
      '.rbn-pagesize'],
    starboard:['.rbn-anim','.rbn-point','.rbn-exit','.rbn-mop','.rbn-chs','.rbn-film','.rbn-flipfx','.rbn-build',
      '.rbn-story','.rbn-adv',
      '#pr-loopwrap','#pl-auto',
      '.rbn-rule','.rbn-order','#anim-timing-group','.rbn-trans','.rbn-transpv',
      '.rbn-slides','.rbn-this','.rbn-layout','.rbn-version',
      '.rbn-pagesize','#mi-unlinked','#pz-new','#pz-add','#pz-split','#hm-tofile',
      '#pz-settings',
      '#vw-versions','#vw-sorter','#vw-scroll','#vw-scroll-lines',
      '#vw-scroll-dir','#vw-scroll-rail','.rbn-vguides',
      /* a board has one page and no edge, so nothing about other slides,
         a page's border, its furniture or its thumbnails */
      '.rbn-apply','#bg-border-btn','#bg-scope','.rbn-furn','#dsg-layout',
      '.rbn-vover','#vw-film-side',
      '#cb-walk','.rbn-cwfx',   /* there are no clicks */
      /* Spacing lays a slide out in its page, which a board has not; a
         board's show always starts at its starting point (so no This
         slide beside From start), and nothing of it is hidden, optional
         (Running late skips those), a scrolling page of slides, a handout
         or some of its slides */
      '.rbn-spacing','#pr-here','#pl-here','#pr-hide','#hm-optional',
      '#pr-scroll','#pl-scroll','.rbn-handouts','#mi-pptx-some','#deck-late',
      /* nor a phone's Next and Back */
      '#deck-phone']};
  /* A logbook's ribbon follows Word's: Home is Clipboard, Font, Paragraph
     and Styles; Objects is Insert; Design, Layout, References, Review and
     View follow, in Word's order. Text, Combine, Present and Code are not
     there, nor anything about slides, decks, talks, layers or code. */
  KIND_OFF.logbook=KIND_OFF.logbook.concat([
    /* Home: the deck's style system, notebook sources, Layers */
    '.rbn-type','.rbn-static>.rbn-sources','.rbn-show',
    /* Text: text boxes of named types, Markdown, HTML, code text, deck
       text styles (Insert has Text box, Equation, Link and Table) */
    '.rbn-write','.rbn-decktype','.rbn-contents',
    /* Insert: what a presentation shows, not a document */
    '#et-web','#et-flip','#et-runcode','#et-camera',
    /* Design: the slides' layouts and a talk's furniture (a logbook has
       its own header and footer, on Layout); the watermark stays */
    '.rbn-apply','#dc-head','#dc-foot','#dc-nums','#dc-pzlabel',
    '#dsg-layout',
    /* View: link lines, overlays, slide checks, Layers and Notes */
    '.rbn-vlinks','.rbn-vover','.rbn-vcheck','#objects-btn','#notes-btn',
    '.rbn-vguides #vw-guides','.rbn-vguides #vw-guidebox',
    /* Combine, Present and Code: none of them */
    '.rbn-pzadd','.rbn-pzshow','.rbn-pzset','.rbn-pzsec','.rbn-play','.rbn-talk',
    /* ...nor a project's Present all files and Custom shows */
    '.rbn-folderplay',
    /* Object: matching, linked copies and links are a slide's. The room
       goes to Align and Size & position, which a document does use.
       Duplicate stays. */
    '#fmt-matchwrap','#fmt-cmp-addwrap','#fmt-cmp-linkwrap','.rbn-clonelinks',
    /* a logbook's word styles are in its Styles gallery */
    '.rbn-wordstyle',
    /* ...and From, which Object info's pop-up says as well; and Bring to
       front and Send to back on the row, which are in Arrange's menu */
    '.rbn-sources[data-tab="object"]','#fmt-front','#fmt-back',
    '#cb-walk','.rbn-cwfx',
    '.rbn-cb-cells','.rbn-cb-style','.rbn-cb-vars','.rbn-cb-files','.rbn-cb-opts',
    /* the Font group is Word's: no box styles, no box fill, no shadow */
    '#fmt-stylesave','#fmt-styleallwrap','#fmt-fillcolwrap','#fmt-bgquick',
    '.rbn-appearance',
    /* ...and Paragraph is Word's: a box's line spacing and its box-wide
       indent and curve are the running text's Layout tab here */
    '#fmt-lhwrap','#fmt-parawrap','#fmt-boxwrap',
    /* ...and a box's named text type is the Styles gallery's work */
    '#fmt-stylewrap-tx',
    /* the words of a document are the running text's, not a box's */
    '#fmt-tfxwrap',
    /* no show, so no ink; PDF / print is File's */
    '#pr-handouts','#pr-lecink',
    /* Spacing lays a slide's boxes out (a document's is on Layout), and
       there are no side tabs to put away; Views is ways to see slides */
    '.rbn-spacing','#vw-panetabs','.rbn-view']);
  /* A notes page has no slides, so nothing of the ribbon is for it but
     its own groups (kindHides and deck.css: the groups tagged for it, on
     Home, which it calls Notes), and File leaves out what needs a
     slide. */
  KIND_OFF.notes=['#mi-unlinked','#mi-tocol','#mi-colupd','#mi-pdf','#mi-pptx',
    '#mi-pptx-some','#mi-html','#mi-pic','#mi-pic-copy','#mi-pdffile','#mi-video',
    '#mi-review','#mi-crop','#mi-live','#rbn-layouts',
    /* Home has a logbook's Clipboard, Font and Paragraph for a note's
       words (JN_TEXT_GRPS), and none of what is a box's: its style, fill,
       shadow, line spacing, indent and effects, nor Paste in place and
       Copy look, which are for objects */
    '#fmt-stylesave','#fmt-styleallwrap','#fmt-fillcolwrap','#fmt-bgquick',
    '.rbn-appearance','#fmt-lhwrap','#fmt-parawrap','#fmt-boxwrap',
    '#fmt-stylewrap-tx','#fmt-tfxwrap','#lb-tfxwrap','#hm-copylook',
    '#hm-paste-place','#hm-paste-look'];
  /* the groups of the ribbon a notes page shares with a logbook's Home */
  var JN_TEXT_GRPS='.rbn-clip,.rbn-fontgrp,.rbn-colourgrp,.rbn-paragrp,'
    +'.rbn-typing';
  /* ...and what moves to another tab on a logbook: the Font and
     Paragraph groups to Home (Word's Home is the text's look), the
     Navigation pane to View, a table, a link and the Insert group's own
     extras to Insert, the page's size to Layout, versions and
     AutoCorrect to Review. Only in the ribbon as it ships: another
     layout says where everything goes itself. */
  var KIND_TABS={logbook:[['.rbn-fontgrp','home'],['.rbn-colourgrp','home'],
    ['.rbn-paragrp','home'],
    ['.rbn-lbnav','view'],['.rbn-lbtbl','images'],['.rbn-links','images'],
    ['.rbn-static>.rbn-vers','lbreview'],['.rbn-typing','lbreview'],
    ['.rbn-handouts','lbreview']]};
  /* a notes page's Home is a logbook's, with New first; AutoCorrect, which
     its notes have too, is on Insert, where there is room */
  KIND_TABS.notes=[['.rbn-fontgrp','home'],['.rbn-colourgrp','home'],
    ['.rbn-paragrp','home'],['.rbn-typing','images']];
  /* ...and which of those folds before the groups that were already
     there: on a logbook's Insert, Links (three buttons) before Text
     (six) */
  var KIND_FOLDFIRST={logbook:['.rbn-links']};
  /* Word's names for two of ours */
  var KIND_LABELS={logbook:{images:'Insert'}};
  /* a notes page's tabs are Home, Insert, Organise and View, as a
     logbook's ribbon has */
  KIND_LABELS.notes={images:'Insert'};
  /* what a tab says it holds when pointed at, for a notes page */
  var KIND_TIPS={notes:{
    home:'New notes, search, selecting and filtering; with a note open, its '
      +'pin, labels, date, type and words',
    images:'Pictures, drawings, checkboxes, fields, links, embeds, tags and lists',
    view:'Order, groups, table, saved views, calendar and backlinks'}};
  function kindTabs(){
    var bar=$('#edit-tools'); if(!bar) return;
    /* every group a kind moved goes home first */
    $$('.rbn-grp[data-tab0]',bar).forEach(function(g){
      g.setAttribute('data-tab',g.getAttribute('data-tab0'));
      g.removeAttribute('data-tab0');
    });
    $$('.rbn-grp.rbn-kindff',bar).forEach(function(g){
      g.classList.remove('rbn-kindff','rbn-foldfirst');});
    var k=presKind(pres);
    var dflt=(typeof rbnCurrentId!=='function')||rbnCurrentId()==='default';
    if(dflt) (KIND_TABS[k]||[]).forEach(function(m){
      $$(m[0],bar).forEach(function(g){
        if(!g.classList.contains('rbn-grp')) return;
        g.setAttribute('data-tab0',g.getAttribute('data-tab')||'');
        g.setAttribute('data-tab',m[1]);
      });
    });
    if(dflt) (KIND_FOLDFIRST[k]||[]).forEach(function(sel){
      $$(sel,bar).forEach(function(g){
        if(g.classList.contains('rbn-grp')&&!g.classList.contains('rbn-foldfirst'))
          g.classList.add('rbn-kindff','rbn-foldfirst');
      });
    });
    var labs=(dflt&&KIND_LABELS[k])||{};
    $$('#rbn-tabs .rbn-tab[data-tab]').forEach(function(b){
      var t=b.dataset.tab;
      if(labs[t]){
        if(!b.hasAttribute('data-lab0')) b.setAttribute('data-lab0',b.textContent);
        b.textContent=labs[t];
      } else if(b.hasAttribute('data-lab0')){
        b.textContent=b.getAttribute('data-lab0');
        b.removeAttribute('data-lab0');
      }
      var tip=(KIND_TIPS[k]||{})[t];
      if(tip){
        if(!b.hasAttribute('data-tip0')) b.setAttribute('data-tip0',kindTipNow(b));
        b.title=tip;
      } else if(b.hasAttribute('data-tip0')){
        b.title=b.getAttribute('data-tip0');
        b.removeAttribute('data-tip0');
      }
    });
    /* A logbook's ribbon has no Paragraph window, so Justify stands on
       the row with Left, Centre and Right, as Word's does; elsewhere it
       goes back into the window */
    var jb=$('#fmt-al-justify'),jRow=$('#tx-run-align'),jHome=$('#fmt-para-al');
    if(jb&&jRow&&jHome){
      var jTo=(k==='logbook'&&dflt)?jRow:jHome;
      if(jb.parentNode!==jTo){
        jTo.appendChild(jb);
        /* it carries the window's "not on a logbook" tag from boot, which
           does not hold on the row */
        if(jTo===jRow){
          jb.setAttribute('data-nokinds0',jb.getAttribute('data-nokinds')||'');
          jb.setAttribute('data-nokinds',(jb.getAttribute('data-nokinds')||'')
            .split(' ').filter(function(w){return w&&w!=='logbook';}).join(' '));
        } else if(jb.hasAttribute('data-nokinds0')){
          jb.setAttribute('data-nokinds',jb.getAttribute('data-nokinds0'));
          jb.removeAttribute('data-nokinds0');
        }
      }
    }
    /* a tab a kind does not have is not the one you stand on */
    if(typeof activeTab==='function'&&typeof applyTab==='function'){
      applyTab();
      if(typeof tabHasContent==='function'&&!tabHasContent(activeTab())){
        curTab=(k==='logbook'||k==='notes')?'home':TABS[0];applyTab();}
    }
  }
  /* ---- A logbook's words on the controls it shares ----
     A control a logbook shares with a presentation says "page" and
     "logbook" there, not "slide" and "deck": `w` its words, `tip` what it
     says when pointed at, `al` its name for a screen reader. `swap` is for
     tiles built as the editor boots, whose tips differ by that one word.
     The presentation's own words are kept on the control (data-kw0,
     data-kt0, data-ka0) and put back for the next presentation. */
  var KIND_SAYS={logbook:[
    ['#dsg-tokens',{w:'Logbook colours',tip:'The five colours of every page: page, '
      +'words, headings, boxes, lines'}],
    ['.rbn-deckwide>.rbn-lab',{w:'Whole logbook'}],
    ['[data-tidy="tight"]',{tip:'Close up the gaps between what is on this '
      +'page'}],
    ['[data-tidy="normal"]',{tip:'Space what is on this page evenly'}],
    ['[data-tidy="airy"]',{tip:'Spread what is on this page out, with wider '
      +'gaps'}],
    ['#hm-history',{tip:'Earlier versions of this logbook: restore one page '
      +'or the whole logbook'}],
    ['#comments-btn',{tip:'Comments on this page (Ctrl+Alt+M for a new one). Never '
      +'printed'}],
    ['#tx-link',{tip:'Link the selection to a web page, page, heading or bookmark '
      +'(Ctrl+K)'}],
    ['#rbn-search-in',{tip:'Search the commands, or the logbook’s words '
      +'(Alt+Q)'}],
    ['#rbn-search-adv',{tip:'Find and replace in the logbook: which pages, '
      +'match case, whole words'}],
    ['#rbn-tab-home',{tip:'The words: their font, size and colour, styles, '
      +'lists and alignment'}],
    ['#film-resize',{al:'Page column width',tip:'Drag to resize the page '
      +'thumbnails (or use the arrow keys)'}],
    ['#deck-stage',{al:'Page'}],
    ['#hm-lay-tidy',{al:'Arrange what is on this page'}],
    ['#et-media',{tip:'Add a video or audio clip from your computer'}],
    ['#icon-strip .icon-tile',{swap:1}],
    ['#tx-strip .fx-tile',{swap:1}]],
    /* a notes page has no slides for Search to read */
    notes:[['#rbn-search-in',{tip:'Search the commands (Alt+Q). Notes are '
      +'found with Search notes, on Home'}]],
    /* a board is one plane: its speaker notes are the board's */
    starboard:[['.rbn-deckwide>.rbn-lab',{w:'Whole starboard'}],
      ['#deck-stage',{al:'Starboard'}],
      ['#rbn-tab-home',{tip:'The starting point, background, grid and star, '
        +'copy and paste, and earlier versions'}],
      ['.rbn-decktype>.rbn-lab',{w:'Starboard text'}],
      ['#imgpane-all',{w:'Full screen',tip:'Every picture and figure, full '
        +'screen'}],
      ['.np-tab[data-np="slide"]',{w:'Board',
      tip:'What you want to say on this board'}],
      ['.np-tab[data-np="time"]',{tip:'How long the board and the talk '
        +'should take'}],
      ['#hm-history',{tip:'Earlier versions of this starboard, to look at or '
        +'restore'}],
      ['#mi-pic',{tip:'PNG or SVG of the board'}],
      ['#mi-pdffile',{tip:'A .pdf file made now, with no print window: the '
        +'board is a picture in it'}],
      ['#mi-video',{tip:'The board as a video file, with your narration as '
        +'the sound'}],
      ['#tx-link',{tip:'Link the words or object to a web page (Ctrl+K)'}],
      ['#cb-themeto',{tip:'Give this code style to other code boxes too'}],
      ['#mi-tocol',{tip:'A page of the board\u2019s figures and notes, linked '
        +'to it'}],
      ['#pr-talk,#pl-talk',{tip:'For the room you are in: bigger words, '
        +'narration on or off'}],
      ['#pr-start',{tip:'Show the board full screen (F5)'}],
      ['#pr-presenter',{tip:'A second window with your notes and a clock'}],
      ['#pr-timing',{tip:'How long the talk should take, and your rehearsal '
        +'times'}],
      ['#pr-trace',{tip:'Show the code trail under the board while '
        +'presenting'}],
      ['#pr-narrate',{tip:'Present, recording your voice'}],
      ['#pr-video',{tip:'Save the talk as a video file, with its '
        +'narration'}]]};
  /* ---- A board's and a logbook's words, for the tips not listed above ----
     A board is one plane: whatever a shared control says of this slide,
     these slides or the presentation is said of the board. A logbook's
     slides are its pages. Only words that point at the file on screen: "a
     new presentation" is one. */
  function kindTip(t,el){
    var bk=isLogbook();
    if(!t||!(bk||isStarboard())||!el||!el.closest) return t;
    /* (File's New and Open are the app's) */
    if(!el.closest('#deck')||el.closest('#dc-menu')) return t;
    if(bk) return t
      .replace(/\b(this|the|an?|that|each|every) slide\b/gi,'$1 page')
      .replace(/\b(these|the|all) slides\b/gi,'$1 pages')
      .replace(/\bwhen slides move\b/,'when pages move')
      .replace(/\b(this|the|whole) presentation\b/gi,'$1 logbook')
      .replace(/\b[Ee]very presentation has\b/,'every file has');
    return t
      .replace(/\b([Tt])h(?:ese|e) slides\b/g,'$1he board')
      .replace(/\b([Ee]ach|[Ee]very|[Aa]ll) slides?\b/g,function(m,w){
        return w.charAt(0)<'a'?'The board':'the board';})
      .replace(/\b(this|the|a) slide\b/gi,'$1 board')
      .replace(/\b(this|the|whole) presentation\b/gi,'$1 starboard')
      .replace(/\b[Ee]very presentation has\b/,'every file has');
  }
  if(window.SemApp) SemApp.deckTip=kindTip;
  /* the words a control says: its last run of text, after any icon */
  function kindWordNode(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,last=null;
    while((n=w.nextNode())) if(n.nodeValue.trim()) last=n;
    return last;
  }
  function kindSayWord(el,words){
    var n=kindWordNode(el);
    if(n) n.nodeValue=/^\s*/.exec(n.nodeValue)[0]+words;
  }
  /* a control's tip, which moves from title to data-tip once pointed at */
  function kindTipNow(e){
    return e.getAttribute('title')||e.getAttribute('data-tip')||'';}
  function kindSays(){
    $$('[data-kw0]',deckEl).forEach(function(e){
      kindSayWord(e,e.getAttribute('data-kw0'));e.removeAttribute('data-kw0');});
    $$('[data-kt0]',deckEl).forEach(function(e){
      e.title=e.getAttribute('data-kt0');e.removeAttribute('data-kt0');});
    $$('[data-ka0]',deckEl).forEach(function(e){
      e.setAttribute('aria-label',e.getAttribute('data-ka0'));
      e.removeAttribute('data-ka0');});
    (KIND_SAYS[presKind(pres)]||[]).forEach(function(s){
      $$(s[0],deckEl).forEach(function(e){
        var n=s[1].w?kindWordNode(e):null;
        if(n){
          e.setAttribute('data-kw0',n.nodeValue.trim());
          kindSayWord(e,s[1].w);
        }
        var had=kindTipNow(e);
        var tip=s[1].tip||(s[1].swap&&/\bslide\b/.test(had)
          ?had.replace(/\bslide\b/g,'page'):'');
        if(tip){e.setAttribute('data-kt0',had);e.title=tip;}
        if(s[1].al){
          e.setAttribute('data-ka0',e.getAttribute('aria-label')||'');
          e.setAttribute('aria-label',s[1].al);
        }
      });
    });
    /* the colours on the row name whose they are */
    quickSwatchSync(true);
  }
  /* Insert's own text box and equation on a logbook: they press the same
     controls as the Text tab's gallery and the Equation tile */
  function kindInsertBoot(){
    var tb=$('#lb-textbox');
    if(tb) tb.addEventListener('click',function(e){
      e.stopPropagation();
      var t=$('#tx-strip [data-tool="text"]');
      if(t) t.click();
      /* what is typed now is the box's, as on a slide, not the page's */
      var tx=tool==='text'&&lbEditor();
      if(tx){lbCaretNote();tx.blur();}
    });
    var eq=$('#lb-equation');
    if(eq) eq.addEventListener('click',function(e){
      e.stopPropagation();
      var m=$('#dc-maths');
      if(m) m.click();
    });
  }
  var KIND_CTL='button,input,select,.sh-drop,.fmt-path,.fx-strip,.strip-frame';
  function kindTagBoot(){
    Object.keys(KIND_OFF).forEach(function(k){
      KIND_OFF[k].forEach(function(sel){
        $$(sel,deckEl).forEach(function(g){
          [g].concat($$(KIND_CTL,g)).forEach(function(n){
            var v=(n.getAttribute('data-nokinds')||'').split(' ');
            if(v.indexOf(k)<0) v.push(k);
            n.setAttribute('data-nokinds',v.join(' ').trim());
          });
        });
      });
    });
    /* the new groups (deck.html) say which kind they are for; their
       controls carry it too, for the same reason */
    $$('[data-kinds]',deckEl).forEach(function(g){
      var v=g.getAttribute('data-kinds');
      $$(KIND_CTL,g).forEach(function(n){
        if(!n.hasAttribute('data-kinds')) n.setAttribute('data-kinds',v);});
    });
  }
  /* The File menu says what is on screen: "this presentation" and
     "Delete presentation" must not show over a logbook, nor the binder's
     own rows under the file's heading, and a binder's File control is not
     called "Contents". Applied as File opens. */
  function kindMenuWords(){
    if(!pres) return;
    var w=kindWord(presKind(pres))||'presentation';
    var bn=(typeof binderOn==='function')?binderOn():'';
    function say(id,t,attr){
      var e=document.getElementById(id);
      if(!e) return;
      if(attr){if(e.getAttribute(attr)!==t) e.setAttribute(attr,t);}
      else if(e.textContent!==t) e.textContent=t;
    }
    say('mi-this','this '+w);
    say('mi-del','Delete '+w);
    say('mi-dl','This '+w+' as one .junoview.html file','title');
    say('mi-review',presKind(pres)==='logbook'
      ?'Copy or save the logbook as Markdown, with what Proofread finds'
      :'Save the file’s words as Markdown','title');
    say('mi-live','Share this '+w+' through a live server: everyone with the link '
      +'sees each edit. '
      +'A prototype','title');
    say('mi-parts',bn?'File control':'Contents');
    var bh=document.getElementById('mi-binder-head');
    if(bh&&bh.hidden===!!bn) bh.hidden=!bn;
    if(bh&&bn) say('mi-binder-head','the project \u201c'+bn+'\u201d');
    var pn=document.getElementById('mi-projname');
    if(pn) pn.hidden=!bn;
    /* File control is the binder's page: under the binder's heading */
    var mp=document.getElementById('mi-parts');
    var at=bn?bh:document.getElementById('mi-rename');
    if(mp&&at&&mp.previousElementSibling!==at) at.after(mp);
    if(mp&&bn) mp.hidden=projUp()==='files';
  }
  /* the kind of what is on screen; a page of the project's own is of no
     file's kind */
  function kindHere(){
    return (typeof projUp==='function'&&projUp())?'project'
      :presKind(pres)||'deck';
  }
  function kindHides(n){
    if(!n||!n.getAttribute) return false;
    var k=kindHere();
    /* On a notes page the ribbon's other groups are put away whole
       (another ribbon layout's groups hold controls of every kind, so
       there each control is). */
    /* File control's own groups are the project's, whatever file is open,
       so they stay on a notes page */
    if(k==='notes'&&n.matches
       &&!n.closest('.rbn-fcnew,.rbn-fcfiles,.rbn-fcfolder,.rbn-fcset')
       &&!/^(fc-|pz-join$)/.test(n.id||'')){
      if(n.matches('.rbn-grp'))
        return !n.classList.contains('rbn-lay')&&!n.matches(JN_TEXT_GRPS)
          &&(n.getAttribute('data-kinds')||'').split(' ').indexOf('notes')<0;
      if(n.matches(KIND_CTL)&&n.closest('#edit-tools')
         &&!n.closest('[data-kinds~="notes"]')&&!n.closest(JN_TEXT_GRPS))
        return true;
    }
    var off=n.getAttribute('data-nokinds');
    if(off&&off.split(' ').indexOf(k)>=0) return true;
    var only=n.getAttribute('data-kinds');
    return !!only&&only.split(' ').indexOf(k)<0;
  }
  /* A key or a menu row that presses one of the ribbon's buttons asks
     this for it: a button this kind of file has put away (a board has no
     slides to add and no page to rule) is not pressed from anywhere else
     either. */
  function kindDoor(id){
    var b=$(id);
    return (b&&!kindHides(b))?b:null;
  }
  var kindWas=null;
  function kindApply(){
    var k=presKind(pres);
    valKind();
    if(k===kindWas){
      if(k==='logbook'&&typeof lbArrive==='function'&&lbArrived!==pres){
        /* one logbook after another: each at its own zoom */
        if(typeof lbZoomBack==='function'&&!lbZoomBack()){
          deckZoom=0;lbOpenZoom();}
        lbArrive();lbNavSync();}
      /* back on the same logbook (from Home, another tab): its caret too */
      else if(k==='logbook'&&typeof lbCaretArrive==='function') lbCaretArrive();
      return;
    }
    /* a logbook opens at its paper's width (57h lbOpenZoom); whatever
       comes after it fits its own page again */
    if(kindWas==='logbook'){
      deckZoom=0;
      if(typeof lbAutoZoom!=='undefined') lbAutoZoom=null;
    }
    kindWas=k;
    deckEl.classList.toggle('kind-logbook',k==='logbook');
    deckEl.classList.toggle('kind-starboard',k==='starboard');
    deckEl.classList.toggle('kind-notes',k==='notes'&&!projUp());
    deckEl.setAttribute('data-kind',k||'deck');
    /* Find & replace lies outside the editor's box: its Formatting is not
       a logbook's, and Go to is a logbook's only. Text is every kind's. */
    var fp=$('#find-pop'),ft=$('#find-m-text');
    if(fp) fp.setAttribute('data-kind',k||'deck');
    if(ft) ft.click();
    /* (a kind with no side tabs has Home's Layers tile) */
    if(typeof homeShowSync==='function') homeShowSync();
    kindStrip(k==='starboard'||k==='notes');
    kindTabs();
    kindSays();
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
    if(typeof syncStripBtn==='function') syncStripBtn();
    if(typeof lbKindIn==='function') lbKindIn(k==='logbook');
    if(typeof sbKindIn==='function') sbKindIn(k==='starboard');
    if(typeof jnKindIn==='function') jnKindIn(k==='notes');
  }
  /* markDirty, before the history step: a logbook's pages kept right, a
     board's new objects brought into view */
  function kindAfterEdit(quiet){
    var k=presKind(pres);
    if(k==='logbook'&&typeof lbAfterEdit==='function') lbAfterEdit();
    else if(k==='starboard'){
      if(!quiet&&typeof sbAdopt==='function') sbAdopt();
      if(typeof sbStarSoon==='function') sbStarSoon();
    }
  }
  /* the slide strip has nothing to show for a board: it has one page. A
     logbook's strip is its Navigation pane's Pages (57h), shown by that
     pane's own switch. The strip's own switch is left as it was for the
     presentations you go back to. */
  var kindStripHad=null;
  function kindStrip(on){
    if(on){
      if(kindStripHad===null)
        kindStripHad=deckEl.classList.contains('strip-off');
      deckEl.classList.add('strip-off');
    } else if(kindStripHad!==null){
      deckEl.classList.toggle('strip-off',kindStripHad);
      kindStripHad=null;
    }
  }
  /* ---- the New doors -------------------------------------------------- */
  /* `own`: the name of the file being named, which it may keep */
  function kindFreeName(stem,own){
    var n2=1,name=stem,has={};
    if(own&&own===stem) return own;
    /* ("Notes" and "notes" would read as one name) */
    draftNames().concat(rawOpenNames()).forEach(function(x){
      has[String(x).toLowerCase()]=1;});
    while(savedByName(name)||loadDraft(name)||draftUnread(name)
      ||has[name.toLowerCase()]){
      n2++;name=stem+'-'+n2;}
    return name;
  }
  /* The one question a new file asks, over the file itself: its name,
     what it starts as (and in which brand kit: a new logbook's, 57n; any
     other file's, 57g2 tplMore) and, until it has been answered once,
     where files are kept (nfWhere). Create keeps all three. Cancel makes
     no file: the one behind the question, which nobody has touched and
     nothing holds, goes, and what was on screen before it comes back
     (newFileDrop). A file already kept (one made in a project) stays as
     it stands. */
  var NEW_SAYS={deck:'New presentation',poster:'New poster',
    logbook:'New logbook',starboard:'New starboard',notes:'New notes page'};
  function newKindOf(){
    var k=presKind(pres);
    return k||(typeof tplKindOf==='function'?tplKindOf(pres):'deck');
  }
  /* Where the file is kept, as choices under the question. The one marked
     to begin with asks nothing more of someone who only wants to start:
     beside the notebooks where there are notebooks, else this browser,
     which says it is for now. Returns what reads the choice made. */
  function nfWhere(host){
    var opts=saveWhereOpts(),lab=document.createElement('div');
    lab.className='ask-lab nf-where-lab';lab.textContent='Keep it in';
    host.appendChild(lab);
    var g=document.createElement('div');g.className='nf-where';
    g.setAttribute('role','radiogroup');
    g.setAttribute('aria-label','Where this file is kept');
    var first=opts[0][0]==='project'?'project':'browser';
    opts.forEach(function(o){
      var l=document.createElement('label');
      l.className='nf-opt'+(o[0]==='browser'?' sa-warn':'');
      var r=document.createElement('input');
      r.type='radio';r.name='nf-where';r.value=o[0];r.checked=o[0]===first;
      var t=document.createElement('span');t.className='sa-t';
      t.textContent=o[1];
      var n=document.createElement('span');n.className='sa-n';
      n.textContent=o[2];
      l.appendChild(r);l.appendChild(t);l.appendChild(n);
      g.appendChild(l);
    });
    host.appendChild(g);
    return function(){
      var on=g.querySelector('input:checked');
      return on?on.value:first;
    };
  }
  /* A new file that is not made after all. Its tab, and its place among
     the recent ones, are all there is of it; the presentation that was on
     screen before it (60 deckLeaving notes it) is shown again, or the
     editor is left as its own close leaves it. Home, uncovered by that
     close, listed the file before it was forgotten, so it is listed
     again without it. */
  function newFileDrop(name,back,at){
    if(back&&back!==name&&presFacts(back)){
      choosePresentation(back);
      /* on the slide it was left at */
      if(at&&pres&&pres.name===back&&at<(pres.slides||[]).length) go(at);
    }
    else {
      closeDeck();
      /* a message said over it is still to be read */
      var t=$('#deck-toast');
      if(t&&!t.hidden) toastLift(t);
    }
    /* nor the copy its leaving kept */
    if(!savedByName(name)) draftDel(name);
    forgetRememberedPresentation(name);
    renderPresTabs();
    if(APP.homeLists) APP.homeLists();
  }
  function askNewFileName(tpl){
    var old=pres&&pres.name;
    if(!old) return;
    var back=deckLeft,backAt=deckLeftAt;
    /* what a new logbook starts as, or another file */
    var strip=isLogbook()?(tpl?function(h){lbTplStrip(h,!deckFresh());}:null)
      :typeof tplMore==='function'?tplMore():null;
    var where=null,asks=typeof saveWhereAsks==='function'&&saveWhereAsks();
    /* behind the question's "?": what a template is, and what each place
       to keep a file means */
    var kind=newKindOf(),help=[];
    if(strip&&(kind==='deck'||kind==='poster'))
      help.push('Start blank or from a template.\n\nA template’s faint words are '
        +'prompts: they go when you type and never show in the show or '
        +'exports.');
    if(asks) help.push('Keep it in: where this file, and the files made '
      +'after it, are saved.\n\n'+saveWhereHelp());
    /* named already (Home's New asks first, newAskFirst): what it starts
       as goes in, and the name is taken as Create takes it */
    if(typeof nfGiven!=='undefined'&&nfGiven){
      var g=nfGiven;nfGiven=null;
      if(g.t||g.kit){
        if(isLogbook()){if(g.t) lbTplApply(g.t,false);}
        else tplApply(g.t,kind,g.kit,false);
      }
      where=g.where?function(){return g.where;}:null;
      answer(g.name);
      return;
    }
    askText({title:NEW_SAYS[kind]||'New file',label:'Name',value:old,
      ok:'Create',help:help.join('\n\n'),
      /* a name that is taken is said in the question, which keeps what
         was typed and chosen */
      check:function(v){
        var n=String(v||'').trim();
        return (n&&n!==old&&(savedByName(n)||loadDraft(n)||draftUnread(n)))
          ?'There is already a file called \u201c'+n+'\u201d':'';},
      more:(strip||asks)?function(h){
        if(strip) strip(h);
        if(asks) where=nfWhere(h);
      }:null},answer);
    function answer(v,why){
      /* cancelled (another question taking this one's place is no answer) */
      if(v==null&&why!=='replaced'&&deckFresh()){
        newFileDrop(old,back,backAt);return;}
      var name=v&&String(v).trim();
      if(name&&name!==old){
        if(savedByName(name)||loadDraft(name)||draftUnread(name)){
          toast('There is already a file called “'+name+'”');
          askNewFileName(tpl);return;
        }
        /* naming a fresh document is no undo step */
        if(deckFresh()&&!draftGet(old)){
          pres.name=name;
          if(typeof renameOpenPresentation==='function')
            renameOpenPresentation(old,name);
          if(typeof renameRememberedPresentation==='function')
            renameRememberedPresentation(old,name);
          status();renderPresTabs();renderPresRow();renderFilm();
        } else renamePresByName(old,name);
      }
      /* (v null: a kept file's question cancelled, and nothing chosen) */
      if(where&&v!=null) saveWhereTake(where());
      /* Create keeps the file, typed in or not, and its address is its
         name from now on, so a refresh comes back to it */
      if(v!=null&&deckFresh()) deckMadeNew();
      /* a new file begins on Home, not on the tab the last one was left on */
      if(v!=null&&typeof setTab==='function') setTab('home');
      if(APP.updateHash) APP.updateHash();
      if(isLogbook()) lbCaretStart();
    }
  }
  /* ---- New from Home: the name first ----
     Home's New asks the name (what it starts as, and where files are kept
     until that has been answered once) before anything is made, as a
     project's New does: no tab of a "presentation" stands there while it
     is asked, and Cancel leaves Home as it was. Create makes the file by
     the editor's own New, named at once (nfGiven, askNewFileName). */
  var nfGiven=null;
  function newAskFirst(kind){
    if(['poster','logbook','starboard','notes'].indexOf(kind)<0) kind='deck';
    var first=kindFreeName(kind==='deck'?'presentation':kind);
    var pick={kind:kind,t:null,kit:null,name:function(t){
      return t?kindFreeName(t.stem||t.label):first;}};
    var strip=kind==='logbook'?function(h){lbTplStrip(h,false,false,pick);}
      :kind==='notes'?null:function(h){tplStrip(h,false,pick);};
    var where=null,asks=typeof saveWhereAsks==='function'&&saveWhereAsks();
    var help=[];
    if(kind==='deck'||kind==='poster')
      help.push('Start blank or from a template.\n\nA template’s faint words are '
        +'prompts: they go when you type and never show in the show or '
        +'exports.');
    if(asks) help.push('Keep it in: where this file, and the files made '
      +'after it, are saved.\n\n'+saveWhereHelp());
    askText({title:NEW_SAYS[kind]||'New file',label:'Name',value:first,
      ok:'Create',help:help.join('\n\n'),
      check:function(v){
        var n=String(v||'').trim();
        return (n&&(savedByName(n)||loadDraft(n)||draftUnread(n)))
          ?'There is already a file called \u201c'+n+'\u201d':'';},
      more:(strip||asks)?function(h){
        if(strip) strip(h);
        if(asks) where=nfWhere(h);
      }:null},
      function(v){
        var name=v==null?'':String(v).trim();
        if(!name) return;
        nfGiven={name:name,where:where?where():'',t:pick.t,kit:pick.kit};
        try{
          if(kind==='logbook') newLogbook();
          else if(kind==='starboard') newStarboard();
          else if(kind==='notes'&&typeof newNotes==='function') newNotes();
          else if(kind==='poster') newPoster();
          else newBlankPresentation();
        }finally{nfGiven=null;}
        if(APP.goHome) APP.goHome(false);
      });
  }
  /* like a new presentation: nothing persists until the first edit
     (deckFresh), and the first one asks where it is going to live */
  function newLogbook(){
    deckLeaving();
    /* no page colour of its own: Auto, the app's theme */
    pres={name:kindFreeName('logbook'),kind:'logbook',page:'a4p',
      foot:{text:'{n}',size:1.15,align:'center'},
      flow:{k:'text',text:''},slides:[]};
    pres.slides.push(lbPageNew());
    source='auto';cur=0;activePane=-1;
    openDeck('edit');
    askNewFileName(true);
  }
  function newStarboard(){
    deckLeaving();
    var s=emptySlide();
    tplWas='blank';
    pres=sbDress({name:kindFreeName('starboard'),kind:'starboard',slides:[s]});
    source='auto';cur=0;activePane=-1;
    openDeck('edit');
    askNewFileName();
  }
  /* ---- the listings --------------------------------------------------
     presentationKind / presentationIcon (50) and the reader's rows
     (app.js) ask a summary; these answer for the two new kinds first, so
     an A4 logbook is never called a poster. Literal bic() calls: the
     icon contract counts only those. */
  function kindIconOf(k){
    if(k==='logbook') return bic('logbook');
    if(k==='starboard') return bic('starboard');
    if(k==='notes') return bic('notes');
    return '';
  }
  /* "3 pages", "a board" -- what a row says under the name */
  function kindCount(k,n){
    if(k==='logbook') return n+' page'+(n===1?'':'s');
    if(k==='starboard') return 'board';
    if(k==='notes') return n+' note'+(n===1?'':'s');
    return '';
  }
  /* ---- The group ----
     A group is the talk (or logbook, or board) it was made from, and the
     names in its `group`. The binder machinery (57d) already shows
     separate documents side by side (sheet tabs, Left and Right, its tab
     lit while a member is on screen), so a group is read as a binder
     whose first member is the document itself (binderRec asks groupRec).
     It differs in where it is kept: on the document, not in a record of
     its own, so it has no name of its own to rename. */
  function groupOf(name){
    var d=(pres&&pres.name===name)?pres:(loadDraft(name)||savedByName(name));
    if(!d||d.kind==='binder'||d.kind==='collection'||d.kind==='view')
      return null;
    return Array.isArray(d.group)?d.group.slice():[];
  }
  function groupRec(name){
    var g=groupOf(name);
    if(!g||!g.length) return null;
    var members=[{deck:name}];
    g.forEach(function(d){if(d!==name) members.push({deck:d});});
    return {name:name,kind:'binder',slides:[],members:members,at:'',
      play:'one',group:1};
  }
  /* a change to a group: on the document on screen, or on one closed */
  function groupEdit(root,fn){
    if(pres&&pres.name===root){
      var g=Array.isArray(pres.group)?pres.group.slice():[];
      if(fn(g)===false) return false;
      if(g.length) pres.group=g; else delete pres.group;
      markDirty();
      shtWas='';
      if(typeof renderPresTabs==='function') renderPresTabs();
      return true;
    }
    var hit=closedDeckEdit(root,function(d){
      var g2=Array.isArray(d.group)?d.group.slice():[];
      if(fn(g2)===false) return false;
      if(g2.length) d.group=g2; else delete d.group;
      return true;
    });
    if(hit&&APP.mode==='app'&&typeof scheduleAutosave==='function')
      scheduleAutosave();
    shtWas='';
    return hit;
  }
  /* what a group can take: logbooks and starboards for a talk (a
     presentation goes into a talk as a part); anything that is a deck for
     a logbook or a board, but never a view, a collection, a binder, the
     root itself or one it holds */
  function groupCandidates(root){
    var have={},rk=presKind((pres&&pres.name===root)?pres
      :(loadDraft(root)||savedByName(root)));
    (groupOf(root)||[]).forEach(function(d){have[d]=1;});
    return libraryRows().filter(function(r){
      var f=presFacts(r.name)||{};
      if(have[r.name]||r.name===root||r.view||r.col||f.kind==='binder')
        return false;
      if(f.kind==='notes') return false;
      if(!rk) return f.kind==='logbook'||f.kind==='starboard';
      return true;
    });
  }
  function groupAdd(root,names){
    var added=0;
    groupEdit(root,function(g){
      names.forEach(function(n){
        if(n&&n!==root&&g.indexOf(n)<0){g.push(n);added++;}});
      if(!added) return false;
    });
    if(added){
      binderCtx={name:root};
      shtWas='';
      if(typeof renderFilm==='function') renderFilm();
      toast(added===1?'Added to the project: it has a tab of its own'
        :added+' added to the project, each with a tab of its own',4000);
    }
    return added;
  }
  function groupRemove(root,name){
    return groupEdit(root,function(g){
      var i=g.indexOf(name);
      if(i<0) return false;
      g.splice(i,1);
    });
  }
  /* binderEdit, for a group: the change made to it as a binder, written
     back as the document's list (its own name always first, never in it) */
  function groupEditAsBinder(root,fn){
    var done=false;
    groupEdit(root,function(g){
      var b={name:root,kind:'binder',slides:[],group:1,at:'',play:'one',
        members:[{deck:root}].concat(g.map(function(d){return {deck:d};}))};
      if(fn(b)===false) return false;
      g.length=0;
      b.members.forEach(function(m){
        if(m&&m.deck&&m.deck!==root&&g.indexOf(m.deck)<0) g.push(m.deck);});
      done=true;
    });
    if(done){
      if(typeof renderPresTabs==='function') renderPresTabs();
      if(!deckEl.hidden&&typeof renderFilm==='function') renderFilm();
    }
    return done;
  }
  /* a document opened on its own that has a group opens as the group */
  function groupCtxFor(name){
    var g=groupOf(name);
    binderCtx=(g&&g.length)?{name:name}:null;
  }
  /* The picker: every document the group can take, ticked and added in
     one go, in the shape of the binder's. Each row has its kind's icon
     and what it holds. New logbook and New starboard make one and put it
     in straight away. */
  function groupAddDialog(root){
    var old=$('#grp-dlg'); if(old) old.remove();
    var rk=presKind(pres&&pres.name===root?pres:null);
    var dlg=document.createElement('div');
    dlg.id='grp-dlg';dlg.className='deck-dlg grp-dlg';
    dlg.setAttribute('role','dialog');dlg.setAttribute('aria-modal','true');
    dlg.setAttribute('aria-labelledby','grp-dlg-h');
    var box=document.createElement('div');box.className='deck-dlg-box';
    var h=document.createElement('h3');h.id='grp-dlg-h';
    h.textContent='Add to “'+root+'”';
    var p=document.createElement('p');p.className='grp-say';
    p.textContent=rk
      ?'Presentations, logbooks and starboards open as tabs beside this one.'
      :'Logbooks and starboards open as tabs beside this presentation. Add '
        +'a presentation to make it part of this one.';
    var list=document.createElement('div');list.className='grp-list';
    var rows=groupCandidates(root);
    if(!rows.length){
      var none=document.createElement('p');none.className='grp-none';
      none.textContent=rk?'Nothing else to add yet.'
        :'No logbooks or starboards yet: make one below.';
      list.appendChild(none);
    }
    rows.forEach(function(r){
      var lab=document.createElement('label');lab.className='grp-row';
      var cb=document.createElement('input');cb.type='checkbox';
      cb.value=r.name;
      var ic=document.createElement('span');ic.className='grp-ic';
      ic.innerHTML=presentationIcon(r);
      var nm=document.createElement('span');nm.className='grp-nm';
      nm.textContent=r.name;
      var wd=document.createElement('span');wd.className='grp-wd';
      wd.textContent=deckRowWords(r);
      lab.appendChild(cb);lab.appendChild(ic);lab.appendChild(nm);
      lab.appendChild(wd);
      list.appendChild(lab);
    });
    var acts=document.createElement('div');acts.className='deck-dlg-acts';
    function btn(txt,icon,cls,fn){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn'+(cls?' '+cls:'');
      b.innerHTML=icon+' '+esc(txt);
      b.addEventListener('click',fn);
      acts.appendChild(b);
      return b;
    }
    function shut(){dlg.remove();document.removeEventListener('keydown',key,true);}
    function key(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();shut();}
      else if(!dlg.contains(e.target)) return;
      e.stopPropagation();
    }
    function makeNew(kind){
      flushTextEdits();
      var stem=root+' - '+(kind==='logbook'?'logbook':'starboard');
      var nm=binderFreeName(stem);
      var d=kind==='logbook'
        /* no page colour of its own: Auto, the theme's */
        ?{name:nm,kind:'logbook',page:'a4p',
          foot:{text:'{n}',size:1.15,align:'center'},
          flow:{k:'text',text:''},slides:[]}
        :sbDress({name:nm,kind:'starboard',slides:[emptySlide()]});
      if(kind==='logbook'){
        var keep=pres;pres=d;
        try{d.slides.push(lbPageNew());}finally{pres=keep;}
      }
      if(!draftSet(nm,JSON.stringify(d),true)) return;
      projectKeepNew(d);
      shut();
      groupAdd(root,[nm]);
      binderShow(nm);
    }
    btn('New logbook',bic('logbook'),'',function(){makeNew('logbook');});
    btn('New starboard',bic('starboard'),'',function(){makeNew('starboard');});
    var sp=document.createElement('span');sp.className='grp-sp';acts.appendChild(sp);
    btn('Cancel','', '',shut);
    var add=btn('Add',bic('plus'),'primary',function(){
      var picked=$$('input:checked',list).map(function(c){return c.value;});
      shut();
      if(picked.length) groupAdd(root,picked);
    });
    add.disabled=true;
    list.addEventListener('change',function(){
      add.disabled=!$$('input:checked',list).length;});
    box.appendChild(h);box.appendChild(p);box.appendChild(list);
    box.appendChild(acts);dlg.appendChild(box);
    dlg.addEventListener('mousedown',function(e){if(e.target===dlg) shut();});
    document.body.appendChild(dlg);
    document.addEventListener('keydown',key,true);
    var first=list.querySelector('input')||add;
    setTimeout(function(){try{first.focus();}catch(e){}},0);
  }
  /* the door: the Combine tab's Add to group, on the document on screen
     -- or on the group a member of it is showing */
  function groupAddHere(){
    var root=(typeof binderOn==='function'&&binderOn())||pres.name;
    var b=binderRec(root);
    if(b&&!b.group){binderAddDialog(root);return;}
    groupAddDialog(root);
  }
