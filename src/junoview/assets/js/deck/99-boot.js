/* 99-boot.js: the boot sequence. Last by filename and by design:
   everything above only declares. Part of the deck editor's single IIFE
   (see 00-page.js); it does not parse on its own. */
  /* ================= The boot sequence =================
     Every piece of load-time work whose order matters runs from here,
     after every declaration and every `var` initialiser above. Never call
     any of it mid-file, and never add a sub-IIFE that executes logic at
     load: function declarations hoist but `var` initialisers do not, and
     a throw during load silently kills the rest of this IIFE (no
     handlers, no exports, no deck, and no test notices). For example, a
     mid-file loadPresentation(last) ran histReset() -> syncCustomTypes()
     -> Object.keys(STYLE_DEFAULTS) thousands of lines before
     STYLE_DEFAULTS was assigned, and the TypeError killed everything
     below it. These calls keep the relative order they had when they were
     scattered mid-file.
     Some code still runs mid-file. The older parts keep 51 executing
     sub-IIFEs and a few hundred bare wiring statements (onBtn(...),
     menuAction(...), a listener on a node the markup guarantees). None of
     them reads a `var` declared later, every id they look up is one
     tests/test_js_contract.py proves exists, and every lookup at the
     IIFE's own level is guarded. So what remains mid-file only wires;
     anything that decides (reads a store, walks the deck's markup,
     measures) belongs here. test_js_contract.py ratchets the sub-IIFE
     count so it can fall and never climb, and refuses a top-level lookup
     used unguarded (an addEventListener straight off `$`). */
  /* Editor controls are wired on first entry, so notebook-only visits do
     not build galleries or lay out a hidden editor. They are also wired
     at idle before that, once the editor is loaded: wiring them on the
     first open was a third of that open's one long task. The editor is
     only loaded when a deck is wanted (app.js jvDeck: a button pointed
     at, Home, a deck open in this tab), so it is wanted here too. The
     same steps run in the same order, a few at a time while the page is
     idle (editorToolsIdle, from the boot sequence below). An open that
     comes first runs whatever is left. None of the steps measures
     anything as it runs (their geometry is read in the handlers they
     wire), so the editor being hidden while they run changes nothing. */
  var EDITOR_TOOLS=[function(){
    renderLayoutPicker();
    kitBoot();                  /* brand kits */
    tplBoot();                  /* templates */
    initRibbonLayoutDoor();
    rbnReadoutBoot();           /* folded buttons show their choice */
    rbnShelfBoot();             /* and open into the ribbon's shelf */
    ribbonSlideBoot();          /* a window too narrow for the row */
    ribbonPressBoot();          /* a fold pop-up being worked in stays */
    rbnTileLines();             /* each tile wide enough for two lines */
  },function(){
    animBoot();
    animCfgBoot();              /* the Animation panel */
    mopBoot();                  /* motion paths */
    cdmBoot();                  /* movement written as code */
    ptoBoot();                  /* pointing something out */
    chsBoot();                  /* a chart's steps */
    animRuleBoot();             /* one rule for many slides */
    seqBoot();       /* the sequencing mode's bar */
    galBoot();       /* the effect gallery's button */
  },function(){
    txStripBoot();              /* the kinds of text box, as tiles */
    shapeStripBoot();           /* the shapes, as tiles */
    iconStripBoot();            /* the icons, as tiles */
    rotDegBoot();               /* Rotate's typed angle */
    arrangeHeadsBoot();         /* Arrange's three headings */
    alignRowBoot();             /* the Align group on the row */
    weightBoot();               /* a weight in points of your own */
    picResetBoot();             /* Reset picture, in Corrections */
    shpBoot();                  /* a shape's words and handles */
    shbBoot();                  /* Merge shapes, on the Object tab */
    diagramBoot();              /* Diagram, and its dialog */
    mermaidBoot();              /* a diagram typed as text */
    filmBoot();                 /* animated drawings */
    imgPaneBoot();
    quickSwatchBoot();          /* the deck's six colours, on the row */
  },function(){
    miniBoot();                 /* formatting beside highlighted words */
    wordStyleRowBoot();         /* Word style on the ribbon */
    ribbonHighlightBoot();      /* highlight beside text colour */
    holdRepeatBoot();           /* hold A+ or A- to keep sizing */
    caretSaysBoot();            /* the ribbon says what the caret is in */
    keysBackBoot();             /* a pressed button gives the keys back */
    caseClearBoot();            /* Clear formatting and Change case */
    acBoot();                   /* AutoCorrect's switch */
    linkBoot();                 /* Link has a button, and Ctrl+K */
    clipBoot();                 /* Clipboard, first on Home */
    cmdSearchBoot();            /* search the commands, Alt+Q */
    ohOverviewBoot();           /* History of this object, full screen */
    layoutBuilderBoot();        /* layouts of your own */
    listGalleryBoot();          /* kinds of bullet and numbering */
    styleKinBoot();             /* the type's Save and Apply to all */
    homeDoorsBoot();            /* Notes and Optional on Home */
    cloneDoorsBoot();           /* clones, on the Object tab */
    lnkBoot();                  /* link lines, graph and snip */
  },function(){
    transRibbonBoot();          /* how a slide arrives */
    tfxBoot();                  /* text effects */
    twpBoot();                  /* words in a shape */
    advBoot();                  /* its times, and Run by itself */
    flipFxBoot();               /* how a flip book's page turns */
    motionBoot();               /* wobble / float / pulse */
    webBoot();                  /* a live web page on a slide */
    camBoot();                  /* Insert > Camera */
    prmBoot();                  /* the show's Phone remote */
    codeBoot();                 /* the Code tab's controls */
    cwBoot();                   /* a code walkthrough's pane */
    htmlBoot();                 /* a box of HTML on a slide */
    scriptsBoot();              /* the presentation's scripts */
    storyBoot();                /* the animation story */
    animOutBoot();              /* Disappear, on the Animation tab */
  },function(){
    versionDoorsBoot();         /* History and Checkpoint, on Home */
    whereBoot();                /* "Slide 3 of 14", atop the slides */
    chartBoot();                /* the Chart pane's button */
    penBoot();                  /* Freehand's colour and thickness */
    tablePaneBoot();            /* the Table pane's button */
    fmtPaneBoot();              /* the Format panel */
    citeBoot();                 /* the Citations pane's button */
    spActionsBoot();            /* the Layers pane's Actions popover */
    docksBoot();                /* the panels round the slide, their tabs */
    stripMoreBoot();            /* every strip's Show-all button */
    presentTabBoot();           /* the Present tab and Layers on Home */
    hohBoot();                  /* handouts to fill in */
    lecBoot();                  /* a lecture's ink */
    optPanelBoot();             /* every options window's button */
    geoWatchBoot();             /* X/Y/W/H filled when they come into sight */
  },function(){
    /* The saved-layout rows walk real markup, so they belong in boot.
       Restore the layout before the per-button preferences: the layout
       decides each control's group, then preferences order and hide it
       there. The second preferences pass also covers the default
       layout. */
    initReuseDoors();
    rsBoot();   /* Reuse slides */
    figStyleBoot();   /* Matplotlib style, Plotly template */
    applyRibbonLayout(rbnCurrentId(),true);
    applyRibbonPrefs();
  }];
  /* how many have run; every one of them, for what asks (64b) */
  var editorToolsAt=0,editorToolsReady=false;
  function initEditorTools(){
    if(editorToolsReady) return;
    editorToolsReady=true;
    while(editorToolsAt<EDITOR_TOOLS.length) EDITOR_TOOLS[editorToolsAt++]();
  }
  /* a chunk or two per idle moment, never inside a frame's work: the
     chunks are short, the layout's restore last and a task of its own;
     what an open has already run is not run again */
  function editorToolsIdle(){
    if(editorToolsReady) return;
    var ric=window.requestIdleCallback
      ||function(f){return setTimeout(function(){
        f({timeRemaining:function(){return 8;}});},50);};
    ric(function(d){
      /* a step that throws is reported as it always was, and the rest
         still come at the next idle moment */
      try{
        do{
          if(editorToolsReady) return;
          if(editorToolsAt>=EDITOR_TOOLS.length-1) editorToolsReady=true;
          EDITOR_TOOLS[editorToolsAt++]();
        } while(d.timeRemaining()>6);
      } finally {editorToolsIdle();}
    },{timeout:4000});
  }
  /* the one dialog, for the notebook side too (app.js jvTell and jvAsk):
     no native alert, confirm or prompt anywhere */
  /* the notebook's Copy says what it put on the clipboard */
  window.SemDeckCellCopied=cellCopied;
  window.SemAsk=askText;
  window.SemAskYes=askYes;
  window.SemAskTell=askTell;
  projectPresRead();          /* the project's saved files */
  initShellRegistry();        /* every notebook the page carries */
  nbDoorsBoot();              /* the notebook buttons, with no notebook open */
  winSeedBoot();              /* a window opened for one file: its own tabs */
  initFirstPresentation();    /* the presentation the page opens with */
  /* app.js paints the welcome before this file loads; redraw it now the
     SemApp.deck* hooks and the registry can answer its questions */
  if(APP.refreshChrome) APP.refreshChrome();
  renderAutosaveItem();
  renderSaveBtn();
  /* belt and braces: initFirstPresentation already synced the custom
     types (via histReset, or explicitly on its default branch), so this
     second pass is an idempotent no-op. It re-asserts the invariant that
     the registry must be synced by the time boot finishes, whatever path
     loaded the presentation. */
  syncCustomTypes();
  status();
  initPresenterControls();
  /* app.js owns the one horizontal strip; this registers presentation
     tabs beside its notebook tabs whenever either list is rebuilt. */
  APP.renderPresentationTabs=renderTopPresTabs;
  renderPresTabs();
  /* the ribbon's auto-hide: its button and pointer listeners only. The
     remembered STATE is applied on first entry to edit mode, beside the
     ribbon fold's restore -- nothing here has geometry to measure yet. */
  initRibbonAuto();
  initRibbonDense();          /* Compact: the class, and its switch */
  initRibbonNames();          /* a group's name for the keyboard */
  talkToolsBoot();            /* laser, magnifier, black screen */
  presBarBoot();              /* the presenting bar folds away */
  scrollShowBoot();           /* the scrolling version */
  scrollViewBoot();           /* the slides one under the next while building them */
  railBoot();                 /* the thumbnails along the bottom while they run across */
  pptxImportBoot();           /* .pptx import: File, launcher, drop */
  presentationHubBoot();      /* Home + presenting drawer, one library */
  tabRowBoot();               /* New and Open beside the tabs */
  colBoot();                  /* Collections: New, Collect showing */
  cpsBoot();                  /* a collection as a presentation, and back */
  commentsBoot();             /* Comments: the pane, its button, Ctrl+Alt+M */
  narrationBoot();            /* Record narration, and its switch in the Talk panel */
  tvBoot();                   /* the talk as a video */
  partsBoot();                /* the Parts view's buttons */
  projectListBoot();          /* every presentation, beside the editor */
  shtBoot();                  /* the sheet tabs along the editor's foot */
  binderBoot();               /* binders: the strip's rows */
  folderBoot();               /* folders: Home's hooks */
  visitBoot();                /* a shared project's Copy and Home */
  saveEverythingBoot();       /* Save everything, and its .zip opened */
  shareLinkBoot();            /* a link to a file online, made and followed */
  projectsBoot();             /* projects: the file tree and its tabs */
  winBoot();                  /* one project in two windows */
  tabLookBoot();              /* a look at another tab, on hover */
  projSrcBoot();              /* a project file's source, drops, notebook figures */
  pzBoot();                   /* the Combine tab of the ribbon */
  kindTagBoot();              /* what each kind of deck leaves off the ribbon */
  kindInsertBoot();           /* a logbook's Text box and Equation on Insert */
  lbBoot();                   /* a logbook's buttons */
  lbSecBoot();                /* its sections */
  lbSpBoot();                 /* a section's own page, and columns */
  lbHfBoot();                 /* its header and footer */
  lbFnBoot();                 /* its footnotes */
  lbEnBoot();                 /* its endnotes */
  lbAbbrBoot();               /* its list of abbreviations */
  lbTblBoot();                /* its tables in the text */
  lbSumBoot();                /* a table's totals */
  lbBmBoot();                 /* its bookmarks */
  lbInlineBoot();             /* its pictures in line */
  lbCiteBoot();               /* its citations and references */
  picBoot();                  /* Insert > Image's pop-up and From files */
  allTextBoot();              /* the Text tab's All text and All images */
  citeUiBoot();               /* References > Add source, Insert citation, Import .bib */
  rpBoot();                   /* the References pane, New .bib file and Export .bib */
  refBoot();                  /* \ref and Insert reference */
  lbReviewBoot();             /* its comments on words, tracked changes */
  lbMergeBoot();              /* Merge a branch, from git */
  lbProofBoot();              /* Proofread */
  valBoot();                  /* named values */
  lbWcBoot();                 /* its word count and word limit */
  lbFocusBoot();              /* Focus: the words being written, lit */
  lbDocxInBoot();             /* a Word file opened as a logbook */
  pdfInBoot();                /* the pages of a PDF */
  lbAutoBoot();               /* a logbook on Auto follows the app's theme as it changes */
  bgBoot();                   /* Design > Background: Page colour, Border, Apply to */
  sbBoot();                   /* a starboard's plane and buttons */
  jnBoot();                   /* notes pages, the Notes pane, reminders */
  jnLinksBoot();              /* notes linked to notes, the graph */
  splitBoot();                /* Split: one presentation into several */
  fszBoot();                  /* File size: what the file weighs */
  spBoot();                   /* a slide as a picture */
  pdfFileBoot();              /* a PDF file written here */
  omBoot();                   /* equations as Office maths */
  fillsBoot();                /* picture and pattern fills, blending */
  advShowBoot();              /* a show that runs by itself */
  vsMoveBoot();               /* an older version's saved versions, moved over while the page is quiet */
  mediaBoot();                /* video and audio: Insert, pane, drop */
  autoDeckBoot();             /* slides from the notebook viewer */
  rlBoot();                   /* the global references and the References page: Home's tab draws it, the editor never entered */
  /* F5, Save and Print are the file's, not the browser's; first, as any
     below may keep a key */
  fileKeysBoot();
  cpWellBoot();               /* every colour well opens the picker; before the two below, as its Escape is first */
  overlayBoot();              /* the one outside-click + Escape closer for every transient menu */
  sheetBoot();                /* a press outside a work view's sheet closes it */
  keyBoot();                  /* Tab stays in the window that is in front */
  dlgKeysBoot();             /* every dialog: Esc cancels, Enter the verb */
  touchBoot();                /* a finger or a pen moves, sizes, turns */
  /* The saved decks' copies (10-decks.js). From here on a reader that
     needs one fetches them if they have not come yet (the two buttons
     below can open a deck), and otherwise they are fetched when the page
     is idle. IndexedDB's own copies are read back after the project's. */
  embBootDone=true;
  embSettled.then(embRehydrate);
  if(!embLoaded)
    (window.requestIdleCallback||function(f){return setTimeout(f,300);})(
      function(){embFetch();},{timeout:2000});
  liveBoot();                 /* a live share link */
  gdBoot();                   /* interactive guides: a sign at the next
                                 thing to click */
  learnBoot();                /* the site's own presentations, by address */
  handoffBoot();              /* a saved file's Open in Junoview; runs
                                 before the route, whose hash it clears */
  /* both IIFEs + their route hooks are now wired — restore the URL's view
     (a no-op where this file came after the page: app.js applied it) */
  if(window.SemApp&&window.SemApp.applyInitialRoute)
    window.SemApp.applyInitialRoute();
  /* the editor's tools, at idle from here on (EDITOR_TOOLS) */
  editorToolsIdle();
  /* Last: the editor is up. In the local app this file may arrive well
     after the page (app.js jvDeck: on first use, or at idle), and what
     waited for it -- a held click, an address, a message for its dialog
     -- goes now. Every hook it exports is in place by this line. */
  if(window.SemApp&&window.SemApp.deckBooted) window.SemApp.deckBooted();
})();
