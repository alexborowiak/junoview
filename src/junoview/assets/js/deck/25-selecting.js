/* 25-selecting.js: what belongs to what, locks, snapping, the marquee and the canvas menu.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Which control belongs to which kind of item ----
     One table, checked for completeness at the bottom of showFmt.

     The alternative, a hand-written show() line per control, lets a control
     that is added to the markup without a line show for everything
     selected, forever, and nothing complains ("Ends" and "Route", both
     arrow properties, once appeared on a triangle this way). A control that
     is not in this table and not handled explicitly now throws in the
     console instead.

     '*' means every kind; otherwise the value is a space-separated list. */
  var FMT_KINDS={
    /* ('shaped' is a shape with words in it: a text box whose outline and
       fill are a shape's) */
    '#fmt-stylewrap':'arrow rect draw shaped', /* dashes apply to any stroke */
    /* a table's rules are a stroke like any other, so the same weight menu
       sets how heavy they are */
    '#fmt-swwrap':'arrow rect draw table shaped',
    '#fmt-headwrap':'arrow',          /* arrowheads: a shape has no ends */
    '#fmt-tailwrap':'arrow','#fmt-hszwrap':'arrow','#fmt-bendpts':'arrow',
    '#fmt-bendwrap':'arrow',          /* straight/curved/elbow: ditto */
    '#fmt-fillwrap':'rect shaped',    /* fill + gradients: shapes only */
    '#fmt-shapewrap':'rect shaped',
    '#fmt-cropwrap':'image cell',
    '#fmt-picwrap':'image cell flip', /* picture corrections */
    '#fmt-zoomcall':'image',          /* a window onto the picture */
    '#fmt-linkzoom':'image cell',     /* pictures that zoom together */
    '#fmt-weburl':'web',              /* the page's address */
    '#fmt-webpage':'web',             /* zoom, its picture */
    '#fmt-mediawrap':'video',         /* trim, poster, switches */
    '#fmt-chartwrap':'chart',         /* the Chart pane's button */
    '#fmt-tablewrap':'table',         /* the Table pane's button */
    '#fmt-figures':'flip',
    /* the book's other three buttons, on the row beside the tile */
    '#fmt-flip-imgs':'flip','#fmt-flip-proj':'flip','#fmt-flip-pages':'flip',
    '#fmt-flip-own':'flip',
    /* the Code tab's Style and Language are there with nothing selected,
       for the next code box */
    /* any code box folds. Typing in the show is the presentation's, on the
       Code tab with nothing selected. */
    '#cb-fold':'code',
    /* its walkthrough */
    '#cb-walk':'code','#anim-walk':'code'
  };
  /* controls whose visibility depends on more than the kind (how many are
     selected, what a placed cell contains).
     Listed so the completeness check knows they are deliberate. */
  var FMT_MANUAL=('#fmt-geom-xy #fmt-geom-wh #fmt-lhwrap '
    /* the grid Size & position's numbers and Rotate sit in */
    +'#fmt-geogrid '
    /* Run for a language that runs, Clear when there is output; Run as
       animation only for code that runs. Run all, Clear all output,
       Restart, Share variables, the Data folder and the Run button are the
       presentation's, never hidden with the selection, and governed by
       nothing here. */
    +'#cb-run #cb-clear #cb-runclick #cb-exe '
    /* Collapse output, for code that runs */
    +'#cb-foldout '
    /* the angle beside them, and a line's length */
    +'#fmt-geom-ang #fmt-geo-len '
    +'#fmt-sup #fmt-sub '   /* shown for text by hand, beside Bold */
    /* Change case (a button and its menu) and Clear formatting */
    +'#fmt-casewrap #fmt-case-btn #fmt-case-menu #fmt-clear '
    +'#fmt-tfxwrap #fmt-tfx '
    +'#lb-tfxwrap #lb-tfx '
    /* a shape's own values (shpAdjShow) */
    +'#fmt-radcell #fmt-adjwrap #fmt-adj '
    +'#fmt-caseclear '   /* the cell they share, empty when both are */
    /* the four windows of options: a wrapper, its button, the rows the
       Paragraph one builds, and the Weight heading that carries the printed
       thickness. The wrappers are the atoms a ribbon layout moves; the
       buttons are what showFmt shows. */
    +'#fmt-fontwrap #fmt-font-btn #fmt-para-ind #fmt-para-lvl '
    +'#fmt-al-left #fmt-al-center #fmt-al-right #fmt-al-justify '
    +'#fmt-para-curve '
    +'#fmt-srcwrap #fmt-src '
    /* the Object group's provenance row: where it came from, re-read it,
       keep it in place */
    +'#fmt-path #fmt-lock #fmt-match #fmt-cmp-find '
    /* Match is a split button, as Add a clone is */
    +'#fmt-matchwrap #fmt-match-caret '
    /* Add a clone and Link are split buttons, Unlink a tile */
    +'#fmt-cmp-addwrap #fmt-cmp-add #fmt-cmp-add-caret '
    +'#fmt-cmp-link #fmt-cmp-unlink #fmt-info '
    /* Link is a split button too; the lines, the scissors and the graph are
       its caret's rows */
    +'#fmt-cmp-linkwrap #fmt-cmp-link-caret #fmt-cmp-link-menu '
    /* the link graph, the link lines and the snip tool */
    +'#fmt-lnk-graph #fmt-lnk-colours #fmt-lnk-lines #fmt-lnk-snip '
    /* what the clones share, shown by cmpLinkBarSync */
    +'#fmt-lk-content #fmt-lk-text #fmt-lk-fill #fmt-lk-size '
    +'#fmt-lk-place #fmt-lk-turn #fmt-lk-crop #fmt-lk-anim '
    /* The history tile. #fmt-hist (what this object has been through) is
       shown by showFmt, so it must appear in one of the two tables, or the
       deselect sweep, which only reaches ids in fmtGovernedSet(), could
       never hide it again. Its group would stay occupied after the first
       selection, so tabHasContent('object') would stay true, the Object tab
       would never leave the strip, and the fall-back to the previous tab
       would never fire, leaving an empty ribbon row. */
    +'#fmt-hist '
    /* hidden by the governed #fmt-cropwrap, listed only so the
       completeness audit below stops flagging it -- exactly as the
       bullets and numbers carets above are */
    +'#fmt-crop-caret '

    /* the two children of the governed #fmt-stylewrap-tx wrapper: their
       visibility is the wrapper's, listed so the completeness audit below
       does not flag them on every first selection */
    +'#fmt-eqedit #fmt-eqnum #fmt-mdedit '
    +'#fmt-stylewrap-tx #fmt-style-tx #fmt-style-menu-tx '
    /* the type's Save and Apply to all (a split), and the run of the four
       alignments */
    +'#fmt-stylesave #fmt-styleallwrap #fmt-styleall #fmt-styleall-caret '
    +'#fmt-styleall-menu #tx-run-align #tx-list-levels '
    +'#fmt-tbl-rowplus #fmt-tbl-rowminus #fmt-tbl-colplus '
    +'#fmt-tbl-colminus #fmt-tbl-head #fmt-tbl-grid '
    +'#fmt-tbl-merge #fmt-tbl-splitwrap #fmt-tbl-split #fmt-tbl-fillwrap '
    +'#fmt-tbl-fill #fmt-tbl-stylewrap #fmt-tbl-style '
    +'#fmt-forward #fmt-backward '
    +'#fmt-bullets #fmt-numbers #fmt-indent #fmt-outdent '
    /* the split wrappers and their carets: the wrapper has to be
     governed or the deselect sweep hides the caret, and a hidden
     caret collapses the whole control through the :has() rule */
    +'#fmt-bulletswrap #fmt-bullets-caret #fmt-bullets-menu '
    +'#fmt-numberswrap #fmt-numbers-caret #fmt-numbers-menu '
    +'#fmt-dup #fmt-group #fmt-ungroup #fmt-front #fmt-back '
    +'#fmt-shdwrap #fmt-rotl #fmt-rotr #fmt-rotwrap #fmt-arline #fmt-argrid #fmt-samewrap '
    +'#fmt-mergewrap '   /* Merge shapes, from two shapes (35b) */
    +'#fmt-alignwrap #fmt-opwrap #fmt-blendwrap #fmt-blend #fmt-blend-menu #fmt-txcol-btn '
    /* the wrappers around the two colour dropdowns. They have ids so a
       ribbon layout can move a button and its swatch menu as one thing,
       which makes them controls; a control on this bar has to be governed
       or it shows for everything, forever. */
    +'#fmt-txcolwrap #fmt-fillcolwrap #fmt-highlightwrap #fmt-hlquick '
    +'#fmt-fillcol-btn #fmt-txlab #fmt-bglab #fmt-szwrap #fmt-smaller '
    +'#fmt-sizecell #fmt-txquick #fmt-bgquick #fmt-lh-btn #fmt-opcell '
    +'#fmt-bigger #fmt-bold #fmt-ital #fmt-under #fmt-strike #fmt-font '
    +'#fmt-parawrap #fmt-boxwrap '
    +'#fmt-mmd '   /* a Mermaid diagram's text */
    +'#fmt-film '  /* an animated drawing's pane */
    +'#fmt-replace #fmt-locate #fmt-revert #fmt-lockver #fmt-parts '
    +'#fmt-caption #fmt-alt #fmt-prov #fmt-lockar '
    /* a caption's other verbs, and Pinned to */
    +'#fmt-captie #fmt-capnum #fmt-capuntie #fmt-capref #fmt-pinwrap '
    +'#fmt-crop #fmt-same #fmt-style #fmt-sw #fmt-head #fmt-bend '
    +'#fmt-tail #fmt-hsz '
    +'#fmt-fillstyle #fmt-shape '
    +'#fmt-align-btn #fmt-para #fmt-size #fmt-op '
    +'#fmt-opval #fmt-imgrefresh #fmt-imglink').split(' ');

  /* Whether a control of the table is about this object. It answers for what
     a control changes as well as for when it shows: Dashed, pressed for a
     shape with a heading and a picture also selected, is the shape's. */
  function fmtFits(id,a){
    var ks=(FMT_KINDS[id]||'*').split(' ');
    return ks[0]==='*'||ks.indexOf(a.k)>=0
      ||(ks.indexOf('shaped')>=0&&isShapeText(a));
  }
  /* The same for the words' controls. They show for a text box, a title and
     a subtitle (which have no `k`); of the rest, a table has a size, an
     alignment and a line spacing of its own, and a code box a size. */
  var WORD_KEYS={table:{size:1,align:1,lh:1},code:{size:1}};
  function wordsTake(a,key){
    var k=a&&(a.k||'text');
    return k==='text'||!!(WORD_KEYS[k]&&WORD_KEYS[k][key]);
  }
  /* What `at` reads off every selected thing that takes `key`, when they all
     agree; '' when they differ. A button of the words (Bold, Left, List)
     shows, and its press inverts, what all of them have, so a mix is not
     lit and a press makes it uniform. */
  function selWord(key,at){
    var s=pres.slides[cur],vs=(selSet.length>1?selIdxs():[selAnnot])
      .map(function(i){return annotByIdx(s,i);})
      .filter(function(a){return a&&wordsTake(a,key);}).map(at);
    return vs.length&&vs.every(function(v){return v===vs[0];})?vs[0]:'';
  }
  function selHave(key){
    return !!selWord(key,function(a){return !!a[key]||wordsAll(a,key);});
  }
  /* The marks words can carry themselves, by the box's own key for the same
     look: typed bold, or bold in the PowerPoint file they came from. */
  var WORD_MARK={b:'b,strong',i:'i,em',u:'u',strike:'s,strike,del'};
  function wordMarked(h,key){
    var q=WORD_MARK[key];
    return !!h&&!!q&&new RegExp('<(?:'+q.replace(/,/g,'|')+')[ >]','i').test(h);
  }
  /* every word of a box marked so, by marks of their own */
  function wordsAll(a,key){
    var ps=(a&&a.k==='text'&&!a.md)?textPages(a):[];
    function own(p){return wordMarked(p.h,key);}
    return ps.some(own)&&ps.every(function(p){
      if(!own(p)) return !p.t.trim();
      var t=document.createElement('template');t.innerHTML=p.h;
      return txNodesIn(t.content).every(function(n){
        var up=n.parentNode;
        return !n.nodeValue.trim()
          ||!!(up.closest&&up.closest(WORD_MARK[key]));});
    });
  }
  /* a paragraph's words without that mark. What else the mark's own tag
     holds, a marker pen's colour, stays on the words. */
  function wordUnmark(h,key){
    if(!wordMarked(h,key)) return h;
    var t=document.createElement('template');t.innerHTML=h;
    $$(WORD_MARK[key],t.content).forEach(function(n){
      var to=n.parentNode,at=n;
      if(n.attributes.length){
        to=document.createElement('span');at=null;
        [].slice.call(n.attributes).forEach(function(v){
          to.setAttribute(v.name,v.value);});
        n.parentNode.insertBefore(to,n);
      }
      while(n.firstChild) to.insertBefore(n.firstChild,at);
      n.remove();
    });
    return sanitizeRich(t.innerHTML).html;
  }
  /* every contextual control, in one list: the two tables that govern
     them */
  function fmtAllIds(){
    return Object.keys(FMT_KINDS).concat(FMT_MANUAL);
  }
  function fmtGovernedSet(){
    var g={};
    fmtAllIds().forEach(function(id){g[id]=1;});
    return g;
  }
  /* Inspectors are about the current primary selection, not the object
     that happened to be selected when their door was opened. Keep this
     beside showFmt because every canvas selection path already converges
     here, including deselection and title/subtitle pseudo-items. */
  var inspectorSig='';
  /* the tab a selection carried you away from, for the way back */
  var tabBeforeSel='';
  /* ...and the tab it carried you to (setTab keeps it: a tab you click
     yourself clears it). A contextual tab empties when the selection goes
     and the fall-back takes you back; the Code tab never empties, so
     deselecting asks this instead. */
  var tabCarriedTo='';
  /* the selection showFmt last carried the ribbon for. showFmt runs again
     on every re-render of the same selection (a colour hover's live
     preview, every fmtApply); if each run decided the tab afresh, a shape
     walked over to Style would be pulled back to Object by the first
     swatch hovered. The tab follows a new selection only. */
  var fmtSelSig='';
  /* an undo selected this and left the tab alone (histRestore): a click on
     it brings its tools, as a click on anything else does */
  var undoHeldTab=false;
  function syncInspectorPanes(force){
    /* the numbers pane is an inspector too, and a cheap one: four value
       writes, and an immediate return when it is closed. It sits above the
       signature gate on purpose: the gate exists to stop 24-snapshot
       history walks during a slider preview, and this does no walking. */
    if(typeof sizePaneSync==='function') sizePaneSync();
    if(typeof mediaPaneSync==='function') mediaPaneSync();
    /* the Comments pane's "New comment on ..." follows the selection and
       the slide */
    if(typeof cmtRender==='function') cmtRender();
    /* the Scripts pane names this presentation's scripts (it skips itself
       unless they changed, and never redraws under the caret) */
    if(typeof scrRender==='function') scrRender();
    if(typeof chartPaneSync==='function') chartPaneSync();
    if(typeof stpPaneSync==='function') stpPaneSync();
    if(typeof fpnSync==='function') fpnSync();
    if(typeof cwPaneSync==='function') cwPaneSync();
    if(typeof tablePaneSync==='function') tablePaneSync();
    var hp=$('#objhist');
    var pp=$('#provpane');
    var histOpen=!!hp&&!hp.hidden,provOpen=!!pp&&!pp.hidden;
    if(!histOpen&&!provOpen){inspectorSig='';return;}
    var s=pres.slides[cur];
    /* Both panes describe the primary item, just like the ribbon. Group
       expansion belongs to bulk verbs, not to an inspector's subject. */
    var a=s&&typeof selAnnot==='number'&&(s.annots||[])[selAnnot];
    if(histOpen&&a) ensureOids(s);
    var sig=(histOpen?'h':'')+(provOpen?'p':'')+'|'+cur+'|'
      +(a?(histOpen?a.oid:(a.ref||a.k)):'none');
    /* showFmt also runs during continuous previews. Walking 24 whole-deck
       history snapshots for every slider input would make an open pane
       turn a smooth gesture into a crawl; markDirty owns edit refreshes. */
    if(!force&&sig===inspectorSig) return;
    inspectorSig=sig;
    if(histOpen){
      ohOid=a?a.oid:null;
      renderObjHist();
    }
    if(provOpen) renderProvPane();
  }
  function showFmt(){
    if(typeof miniSoon==='function') miniSoon();
    if(typeof sbSeeSel==='function') sbSeeSel();
    if(typeof sevSync==='function') sevSync();
    var bar=$('#et-fmt'); if(!bar) return;
    var et=$('#edit-tools');
    var s=pres.slides[cur];
    var a=(s&&selAnnot!==null)?annotByIdx(s,selAnnot):null;
    /* a logbook's running text has no Object tab: it is the page */
    deckEl.classList.toggle('lb-flowsel',!!(a&&a.flow&&isLogbook()));
    /* a logbook's Wrap text, for what is selected, before the groups are
       judged */
    if(typeof lbWrapSync==='function') lbWrapSync();
    syncInspectorPanes();
    var lp=$('#linkpane');
    if(lp&&!lp.hidden&&typeof renderLinkPane==='function') renderLinkPane();
    if(window.SemDeckFindSync) window.SemDeckFindSync();
    if(!a){
      bar.hidden=true;
      fmtSelSig='';
      /* ...and every contextual control, one at a time. A ribbon layout may
         put any of them in a group of its own, and a control that relied on
         an ancestor for its hiding would then sit there visible with
         nothing selected and keep its whole group on screen, so a tab that
         should be empty would stay in the strip. Hiding them individually
         makes the rule a fact about the control rather than about where it
         sits.
         Only the outermost governed element, though. A button inside a
         governed wrapper is hidden by the wrapper, and the wrapper is what
         the selection branch shows again; hiding the button as well would
         leave it hidden for good, because nothing ever shows it. The
         outermost governed elements are exactly the atoms a ribbon layout
         moves. */
      var gov=fmtGovernedSet();
      fmtAllIds().forEach(function(id){
        var el=$(id); if(!el) return;
        var p=el.parentNode,inner=false;
        while(p&&p!==document){
          if(p.id&&gov['#'+p.id]){inner=true;break;}
          p=p.parentNode;
        }
        if(!inner) el.hidden=true;
      });
      /* a pressed Match stays on screen with nothing selected, since slides
         may change before the object to match is clicked */
      if(typeof matchBtnSync==='function') matchBtnSync();
      /* the row's Align buttons are for what is selected: none now */
      if(typeof alignRowSync==='function') alignRowSync(0);
      /* Link is also a canvas picker: while a pick is under way it stays,
         pressed, with nothing selected (42 lnkPickSync) */
      if(typeof lnkPickSync==='function') lnkPickSync();
      /* (the format host holds Link, so it is not hidden with the rest) */
      bar.hidden=false;
      /* a window that was open was about the selection that has just gone;
         an empty window standing open would be wrong */
      if(typeof optPanelsClose==='function') optPanelsClose();
      if(et) et.classList.remove('fmt-open');
      /* The way back from a tab that stays. The selection carried you to
         Code; Code no longer empties when it goes, so the empty-tab
         fall-back in syncRibbonGroups never fires for it. Go back to the
         tab you left, as Style and Object do. */
      if(tabCarriedTo&&activeTab()===tabCarriedTo&&tabBeforeSel
         &&TABS.indexOf(tabBeforeSel)>=0){
        curTab=tabBeforeSel;lsSet(tabKey(),curTab);
        tabBeforeSel='';
      }
      tabCarriedTo='';
      /* the presentation's own code switches, with nothing selected */
      if(typeof cbDeckSync==='function') cbDeckSync();
      /* the pane outlives the selection — it is the SLIDE's build order —
         so it has to be told the selection went away, or its effect
         chooser keeps offering the last item's effect to nothing */
      animPaneSync();animRibbonSync();
      /* a note's words being typed in have a text box's controls for their
         words (59b jnTxFmt) */
      if(typeof jnTxFmt==='function') jnTxFmt();
      syncRibbonGroups();
      return;
    }
    /* The tab follows the selection. By default it opens Object for every
       selected thing except code; other ribbon layouts name their own
       target. Clicking a figure while on another tab still has to reveal
       its tools instead of leaving them on a tab you cannot see.
       Not while a drawing tool is armed: placing five shapes in a row must
       not pull you off Insert after each one. */
    /* ...and which tab that is belongs to the layout: `home` is the
       markup's answer, and a layout that calls its format tab "Object"
       would otherwise send you to a tab that does not exist */
    var kind=(selAnnot==='t'||selAnnot==='s')?'text':a.k;
    var selT=(typeof ribbonSelTab==='function')?ribbonSelTab():'home';
    /* Object, whatever was clicked, but text. Clicking a line must not take
       you off the line's tab; that is handled below: standing on Style, you
       stay on Style. */
    /* A text box, and a slide's own title or subtitle, open Style, the tab
       of their font and paragraphs, which is called Text while one is
       selected (a logbook's running text holds the tab where it is, below).
       Where the Text tab of text to add is on the strip too, it is Text
       box: no two tabs share a name. */
    var txSel=kind==='text'&&!(typeof isLogbook==='function'&&isLogbook()
      &&selAnnot!=='t'&&selAnnot!=='s');
    if(txSel&&selT==='object'&&TABS.indexOf('style')>=0) selT='style';
    var stTab=$('#rbn-tab-style'),txTab=$('#rbn-tab-text');
    var stName=kind!=='text'?'Style':(txTab&&!txTab.hidden?'Text box':'Text');
    if(stTab&&stTab.textContent!==stName){
      if(!stTab.dataset.tip) stTab.dataset.tip=stTab.title;
      stTab.textContent=stName;
      stTab.title=stName!=='Style'?'Font, paragraph, text styles, line, opacity and shadow'
        :stTab.dataset.tip;
    }
    /* a code box goes to its own tab, where a layout has one; several
       things selected, one of them code, stay on Object */
    if(kind==='code'&&TABS.indexOf('code')>=0&&(selSet||[]).length<2)
      selT='code';
    var selSig=cur+'|'+String(selAnnot)+'|'
      +(selSet||[]).map(String).join(',');
    var freshSel=(selSig!==fmtSelSig);
    fmtSelSig=selSig;
    if(freshSel&&!justDrew) undoHeldTab=false;
    /* Decided here, done at the end. If the switch happened here, before
       any control had been revealed, a format tab a layout gives its own
       would still be empty, and the empty-tab fallback in syncRibbonGroups
       would bounce straight off it so the selection appeared to do
       nothing. Deciding now and switching after the controls exist keeps
       both rules. */
    /* An open pane is an open workflow. The Timeline pane's empty state
       says "Select an item first", and doing exactly that would pull the
       ribbon from Insert to Object, away from the controls just opened.
       With any inspector pane open, selection still reveals the contextual
       groups (showFmt below) but does not steal the tab; with none open,
       the switch behaves as usual. */
    var hold=PANE_IDS.some(function(pid){
      var el=$('#'+pid); return el&&!el.hidden;})
      ||(typeof animGalleryOpen==='function'&&animGalleryOpen())
      /* the Animation tab carries the selection's own effect tiles:
         clicking a thing while standing there is how you pick what to
         animate, and being carried off to Object would take the tiles away
         in the same click */
      ||activeTab()==='animation'
      /* and Present, whose Hide in handouts is used the same way (an object
         picked, then the button, then the next), so every click would
         otherwise carry the ribbon off to Object */
      ||activeTab()==='present';
    /* a logbook's running text is the page you write on, not an object you
       picked: typing in it leaves the ribbon on its tab (Home has its
       styles); its text tools are a click away on Style */
    var aLb=(typeof isLogbook==='function'&&isLogbook())
      ?annotByIdx(pres.slides[cur],selAnnot):null;
    if(aLb&&aLb.flow) hold=true;
    /* ...and it has no Object tab to stand on (that tab is off the row for
       the running text). A picture put in, or clicked, carries the ribbon
       to Object, and going back to the words would hold it there with no
       tab lit in the row. Go back to the tab you left, as deselecting
       does. */
    var lbBack='';
    if(aLb&&aLb.flow&&activeTab()==='object'){
      lbBack=(tabBeforeSel&&tabBeforeSel!=='object'&&tabBeforeSel!=='style'
        &&TABS.indexOf(tabBeforeSel)>=0)?tabBeforeSel:'home';
      tabBeforeSel='';
    }
    var wantTab=(freshSel&&activeTab()!==selT&&tool==='select'&&!justDrew
      &&!hold)?selT:'';
    /* Standing on a contextual tab, stay. Clicking a text box from Object
       would pull the ribbon to Style, and clicking a figure from Style
       would pull it to Object, and each move would overwrite the way back
       with the tab just left. A contextual tab that still has content for
       the new selection keeps you; the tab you chose is the one
       remembered. */
    var ctxNow=(activeTab()==='style'||activeTab()==='object');
    var ctxTab=activeTab();
    /* Remember where you were. The selection carries you to Object; when it
       goes, syncRibbonGroups brings you back to the tab you left rather
       than to Home. */
    /* not from a tab the selection itself carried you to (Code, which
       stays): the way back is still the one you chose */
    if(wantTab&&!ctxNow&&activeTab()!==tabCarriedTo) tabBeforeSel=activeTab();
    justDrew=false;
    /* a table is not a text box, but its words take the same size, font and
       alignment controls a text box does */
    var isTbl=(kind==='table');
    bar.hidden=false;
    /* the contextual groups replace the Insert group instead of adding a
       third toolbar row, so the canvas does not shrink when something is
       selected */
    if(et) et.classList.add('fmt-open');
    function show(id,on,pressed){
      var el=$(id); if(!el) return;
      el.hidden=!on;
      if(on&&pressed!==undefined)
        el.setAttribute('aria-pressed',pressed.toString());
    }
    /* cellText = a resizable text-ish cell (A-/A+ content zoom applies to any
       non-figure cell). noteCell = a markdown note specifically — only its
       rendered .note carries a colour, so only it gets the colour swatches. */
    var cellText=false,noteCell=false;
    if(kind==='cell'&&a.ref){
      var ci=resolveRef(a.ref);
      cellText=!!ci&&ci.kind!=='figure'&&ci.kind!=='diagnostic';
      noteCell=!!ci&&ci.kind==='note';
    }
    var isText=(kind==='text');
    var isNum=(typeof selAnnot==='number');
    /* the colour swatches drive a.color for text / arrows / shapes, and a.txcol
       for a markdown note — but not images or figure/code cells */
    /* the same set the colour button (hasInk, below) shows for: a table and
       a pen stroke would otherwise get a Colour button that opened on
       headings over nothing, every swatch hidden */
    var colourable=isText||kind==='arrow'||kind==='rect'||noteCell
      ||isTbl||kind==='draw';
    $$('.sw:not(.swbg)',bar).forEach(function(sw){
      /* the Box style menu's deck colours are a fill's or a border's, and a
         code box has both (Code > Style) */
      if(sw.closest('#fmt-fillcol-menu')){
        sw.hidden=!(colourable||showBg||kind==='code');return;}
      sw.hidden=!colourable;
      var cur_=(kind==='cell')?(a.txcol||'')
        :(tblBlockInk(a)||a.color||defaultColor(kind,a));
      sw.setAttribute('aria-pressed',(cur_===sw.dataset.c).toString());
    });
    var noBorder=$('#fmt-noborder');
    if(noBorder) noBorder.hidden=kind!=='rect';
    show('#fmt-smaller',isText||cellText||isTbl);
    show('#fmt-bigger',isText||cellText||isTbl);
    var fontSel=$('#fmt-font');
    if(fontSel){
      fontSel.hidden=!isText;
      if(isText){
        var fv=a.font||'sans';
        /* a typed family is not one of the listed options — show it as
           its own entry rather than silently reading back as "Sans" */
        var ex=fontSel.querySelector('option[data-typed]');
        if(ex) ex.remove();
        /* (unless it is already there, among the recent faces) */
        var listed=[].some.call(fontSel.options,function(o){
          return o.value===fv;});
        if(!FONTMAP[fv]&&!listed){
          fontSel.insertAdjacentHTML('afterbegin',
            '<option data-typed="1" value="'
            +esc(fv).replace(/"/g,'&quot;')+'">'+esc(fv)
            +'</option>');
        }
        fontSel.value=fv;
        /* the closed list wears the face it names, too */
        fontSel.style.fontFamily=fontCss(fv)||'';
      }
    }
    var liveText=activeTextEditable();
    var liveRun=liveText&&selectionAtEditable(liveText);
    show('#fmt-bold',isText,
      liveRun?document.queryCommandState('bold'):selHave('b'));
    show('#fmt-ital',isText,
      liveRun?document.queryCommandState('italic'):selHave('i'));
    show('#fmt-under',isText,
      liveRun?document.queryCommandState('underline'):selHave('u'));
    show('#fmt-strike',isText,
      liveRun?document.queryCommandState('strikeThrough'):selHave('strike'));
    /* characters, so words only: a text box's own */
    show('#fmt-sup',isText,
      !!liveRun&&document.queryCommandState('superscript'));
    show('#fmt-sub',isText,
      !!liveRun&&document.queryCommandState('subscript'));
    /* words too: a text box, a title, a subtitle */
    show('#fmt-casewrap',isText);
    show('#fmt-case-btn',isText);
    show('#fmt-clear',isText);
    show('#fmt-caseclear',isText);   /* the cell they share */
    show('#fmt-tfxwrap',isText);
    show('#fmt-tfx',isText);
    show('#lb-tfxwrap',isText);      /* a logbook's, in its Font */
    show('#lb-tfx',isText);
    show('#fmt-szwrap',isText||isTbl);
    /* the size cell is on the row now that the Font window is gone */
    show('#fmt-sizecell',isText||cellText||isTbl);
    /* named styles are for text boxes: a title/subtitle pseudo-item is
       already the deck's title style by definition */
    show('#fmt-stylewrap-tx',isText&&isNum);
    /* the Styles button names the style this box wears; otherwise, after
       picking Heading 2, it would still read "Styles" and the choice would
       only be visible by reopening the menu */
    /* ...and the button is that name, a full box like the typeface's; Save
       and Apply to all name it too */
    show('#fmt-stylesave',isText&&isNum);
    /* Apply style for a box that wears a style: a plain box has none to
       give (Save style makes one) */
    var kin=isText&&isNum&&typeof styleKin==='function'?styleKin(a):null,
      worn=!!(kin&&kin.id);
    show('#fmt-styleallwrap',worn);
    show('#fmt-styleall',worn);
    show('#fmt-styleall-caret',worn);
    if(isText&&isNum&&typeof styleKinSync==='function') styleKinSync(a);
    /* spacing applies to any run of words, including a table's */
    show('#fmt-lhwrap',(isText||isTbl)&&isNum);
    show('#fmt-eqedit',isMaths(a)&&isNum);
    show('#fmt-eqnum',refIsEq(a)&&isNum);
    if(refIsEq(a)&&isNum) eqnoSync();
    /* a markdown box's face is the rendering, so the way in is the editor
       rather than the caret */
    show('#fmt-mdedit',!!(a&&a.k==='text'&&a.md)&&isNum);
    var szIn=$('#fmt-size');
    /* in real points on this page (sizePt): a fixed multiplier is right for
       a 7.5-inch slide alone, and A0 body text would read 14 pt */
    if(szIn&&(isText||isTbl)&&document.activeElement!==szIn){
      var dp=selPts();
      if(dp) ptFieldShow(szIn,dp);
      else szIn.value=ptShow(sizePt(a.size||(isTbl?2.2:2.6)));
    }
    /* The buttons of the windows. Each shows when anything inside it would;
       syncOptDoors below is the safety net that hides one whose contents
       all stood down. The Paragraph window opens for a table too, because a
       table's words take spacing. */
    show('#fmt-lh-btn',(isText||isTbl)&&isNum);
    show('#fmt-font-btn',isText||cellText||isTbl);
    /* the box indent and curve are a text box's own; a table's words take
       spacing, which is its own button. List levels are directly on the
       row. */
    show('#fmt-parawrap',isText&&isNum);
    show('#fmt-boxwrap',isText&&isNum);
    show('#fmt-para',(isText||isTbl)&&isNum);
    /* bullets / numbering / indent. The two list buttons show which list
       is on, which the old menu line could not; indent and outdent only
       appear once there is a list to move a bullet inside. */
    /* the kind every paragraph with words shares (boxListKind): a list is
       the paragraphs' now, not a flag on the box */
    var lst=isText?selWord('list',boxListKind):'';
    /* pressed when any kind of that family is on, and the gallery marks
       which one */
    /* the split wrappers are controls too, so they need a rule of
       their own or the deselect sweep hides them for good */
    show('#fmt-bulletswrap',isText&&isNum);
    show('#fmt-numberswrap',isText&&isNum);
    show('#fmt-bullets',isText&&isNum,!!lst&&!listIsOrdered(lst));
    show('#fmt-numbers',isText&&isNum,!!lst&&listIsOrdered(lst));
    if(typeof listGallerySync==='function') listGallerySync(lst);
    /* Keep these visible for every text box: they move the paragraph(s) the
       caret is in, a bullet or a plain line, or, with the box selected,
       every paragraph in it. */
    show('#fmt-indent',isText&&isNum);
    show('#fmt-outdent',isText&&isNum);
    /* their cell too, or its border stands on the row by itself */
    show('#tx-list-levels',isText&&isNum);
    /* the three alignments, in the row and showing which is on */
    var alg=isText?selWord('align',function(x){
      return x.align||'left';}):'';
    show('#fmt-al-left',isText&&isNum,alg==='left');
    show('#fmt-al-center',isText&&isNum,alg==='center');
    show('#fmt-al-right',isText&&isNum,alg==='right');
    /* and Justify, PowerPoint's fourth, in the Paragraph window */
    show('#fmt-al-justify',isText&&isNum,alg==='justify');
    /* their run is governed too, or an empty tab keeps it on the strip */
    show('#tx-run-align',isText&&isNum);
    /* the Code tab's two controls that depend on more than the kind, and
       the values its controls show (53b-code-box.js) */
    show('#cb-run',isNum&&kind==='code'&&cbRunnable(a));
    /* there for all code that runs, greyed with nothing to clear, so the
       pairs beside Run keep their places */
    show('#cb-clear',isNum&&kind==='code'&&cbExe(a));
    var cbClr=$('#cb-clear'),
      cbNone=!(isNum&&kind==='code'&&!!a.out&&typeof a.out==='object');
    if(cbClr&&cbClr.disabled!==cbNone) cbClr.disabled=cbNone;
    /* Text > Code text is display-only. The Runnable switch is a way out of
       a runnable object, never a way to turn ordinary text code executable;
       runnable code has its own Objects tool. The presentation's controls
       stay on Code, selection or none. */
    show('#cb-exe',isNum&&kind==='code'&&cbExe(a));
    show('#cb-runclick',isNum&&kind==='code'&&cbRunnable(a));
    /* beside Run, Walkthrough; alone (code that does not run), its group is
       called what it is */
    var cbRl=$('.rbn-cb-run>.rbn-lab'),
      cbRw=(isNum&&kind==='code'&&!cbExe(a))?'Animation':'Run';
    if(cbRl&&cbRl.textContent!==cbRw) cbRl.textContent=cbRw;
    show('#cb-foldout',isNum&&kind==='code'&&cbExe(a));
    if(typeof cbDeckSync==='function') cbDeckSync();
    if(kind==='code'&&isNum) cbTabSync(a);
    /* the kind-driven controls, all from one table */
    Object.keys(FMT_KINDS).forEach(function(id){
      show(id,isNum&&fmtFits(id,a));
    });
    shpAdjShow(a,show,isNum);
    /* what this weight will actually print. It goes in the tooltip, never
       the label: a label whose width changed with the selected item would
       make the ribbon's required width depend on what you clicked, and
       the fit ladder has no rung left to absorb that. */
    var lnBtn=$('#fmt-sw'),swW=$('#fmt-swwrap');
    if(lnBtn&&isNum&&swW&&!swW.hidden){
      var mmw=swMm(a);
      var swSay=(mmw<1?mmw.toFixed(2):mmw.toFixed(1))
        +'mm on this page ('+swPt(a).toFixed(2).replace(/\.?0+$/,'')+'pt)';
      lnBtn.title='Line thickness — '+swSay;
    }
    /* every drawn menu shows which option the selection is on */
    if(isNum) syncLineMenus(a);
    if(typeof arrangeMenuSync==='function') arrangeMenuSync();
    animPaneSync();animRibbonSync();
    show('#fmt-opwrap',true);
    var opR=$('#fmt-op'),opV=$('#fmt-opval');
    var opPct=Math.round((a.op==null?1:a.op)*100);
    if(opR) opR.value=opPct;
    /* the readout is a number you can type into, never rewritten under the
       caret */
    if(opV&&document.activeElement!==opV) opV.value=String(opPct);
    show('#fmt-dup',isNum);
    var nSel=selSet.filter(function(i){return typeof i==='number';}).length;
    /* a selection that already is one group is offered Ungroup alone, not
       Group and Ungroup side by side */
    show('#fmt-group',nSel>=2&&!selIsOneGroup());
    show('#fmt-ungroup',isNum&&selGroups().length>0);
    /* Bring to front and Send to back are buttons, since being menu-only
       made them read as missing. The one-step pair stays in the menu: it is
       the rarer of the two and the row has to stay within its width. */
    show('#fmt-front',isNum);
    show('#fmt-back',isNum);
    show('#fmt-forward',false);
    show('#fmt-backward',false);
    show('#fmt-arline',false);
    show('#fmt-argrid',false);
    show('#fmt-rotl',false);
    show('#fmt-rotr',false);
    show('#fmt-rotwrap',isNum);
    /* ...its flip rows standing down for what cannot be mirrored */
    if(typeof rotMenuSync==='function') rotMenuSync();
    /* count what can actually be resized, not what is selected. selRects
       drops arrows (no box), locked and hidden items, so two selected
       arrows would offer "Same size" and then do nothing. */
    /* selRects(TRUE), the same size-only reading sameSize itself uses. If
       gated on the plain selRects, which counts `pinned` items out,
       selecting two position-locked boxes would hide the control, and the
       four modes behind it would be unreachable in exactly the case the
       verb handles. A gate stricter than its own verb hides a feature. */
    /* ...counted, not measured (selRectCount) */
    show('#fmt-samewrap',selRectCount(true)>=2);
    /* Merge shapes, once two of the picked things are shapes */
    show('#fmt-mergewrap',typeof shbPicked==='function'&&shbPicked().length>=2);
    /* the menu now covers single-item actions (order, rotate) too */
    show('#fmt-alignwrap',isNum);
    var plainText=isText&&typeof selAnnot==='number';
    /* A shape gets the fill swatches too, so a triangle's body can be given
       a colour by a control in the app: the outline is Colour (a.color,
       the stroke), and the fill popup needs a shape branch. */
    var showBg=plainText||noteCell||kind==='rect';
    show('#fmt-txlab',true);   /* every control names the row */
    show('#fmt-bglab',showBg);
    /* the popup buttons mirror what their menus can act on, and the label
       names the part it recolours: "Colour" next to "Fill" leaves it unclear
       which one is the outline */
    /* not a flip book either: nothing renders a.color for one (applyCommon
       writes opacity and rotation and stops), so the button would do
       nothing */
    var hasInk=isText||isTbl||noteCell||kind==='arrow'||kind==='rect'
      ||kind==='draw';
    show('#fmt-txcol-btn',hasInk);
    show('#fmt-txquick',hasInk);
    show('#fmt-highlightwrap',isText);
    show('#fmt-hlquick',isText);
    var tcb=$('#fmt-txcol-btn');
    /* innerHTML, not textContent: this button is renamed for whatever is
       selected, and textContent would delete the icon with the old word
       every time */
    /* named for what it colours. An arrow would otherwise have two buttons
       reading "Line ▾" far apart (this one for its colour and Line &
       shape's for dash, weight and ends), and a shape's sat in a group
       captioned "Font". */
    /* an icon (a shape drawn as its own lines, a.shape 'ic-...') has no
       border: the colour is its lines */
    var isIcon=kind==='rect'&&typeof lineIcon==='function'
      &&!!lineIcon(a.shape);
    if(tcb) tcb.innerHTML=bic('palette')+' '
      /* in the Colour group, beside Highlight and Box colour */
      +((isText||kind==='cell')?'Text colour ▾'
      :isIcon?'Icon colour ▾'
      :kind==='rect'?'Border colour ▾'
      :(kind==='arrow'||kind==='draw')?'Line colour ▾':'Colour ▾');
    if(tcb) tcb.title=(isText||kind==='cell')
      ?'Every colour for the words \u2014 and this '
        +(isLogbook()?'logbook':'deck')+'\u2019s own colours, which '
        +(isLogbook()?'everything':'every box')+' using one follows'
      :isIcon?'Every colour for this icon’s lines'
      :kind==='rect'?'Every colour for this shape\u2019s outline'
      :(kind==='arrow'||kind==='draw')?'Every colour for this line'
      :'Every colour for the table\u2019s words and rules';
    /* after the button has its name, which the swatches under it say too */
    if(typeof quickSwatchSync==='function') quickSwatchSync();
    /* a shape has one Fill control and it is the panel in Line & shape;
       this button stays for text boxes and cell frames, which have a
       background colour but no fill style */
    show('#fmt-fillcol-btn',showBg&&kind!=='rect');
    show('#fmt-bgquick',showBg&&kind!=='rect');
    /* the opacity slider wears its name now, so the caption goes with the
       slider rather than standing on its own */
    /* ...except where Box style holds it. A text box's and a placed note's
       opacity is the last section of Box style, so it is not on the row a
       second time. Everything with no Box style button (a picture, a shape,
       a chart) keeps it here. */
    var opw=$('#fmt-opwrap');
    show('#fmt-opcell',!!opw&&!opw.hidden&&!(plainText||noteCell));
    /* a shadow, for anything that can cast one; the row that is on is
       marked */
    var shdIx=selIdxs().filter(function(i){
      var x=(pres.slides[cur].annots||[])[i];
      return typeof i==='number'&&x&&SHADOWABLE[x.k];});
    show('#fmt-shdwrap',shdIx.length>0);
    /* a text box's row has no room for it; its Blend is in Box style, with
       its opacity */
    show('#fmt-blendwrap',isNum&&!(a.k==='text'&&!isShapeText(a)));
    var blB=$('#fmt-blend');
    if(blB) blB.classList.toggle('on',!!blendOf(a));
    if(shdIx.length){
      /* a shadow with its own numbers presses the preset whose numbers they
         are, colour aside (a red Hard presses Hard); numbers of no preset
         press none of the four */
      var shV=(pres.slides[cur].annots||[])[shdIx[0]].shadow;
      var shNow=!shV?'none':typeof shV==='string'?shV
        :(shadowMatch(shadowNums({shadow:shV}))||'custom');
      $$('#fmt-shd-menu [data-shd]').forEach(function(o){
        o.setAttribute('aria-pressed',
          o.getAttribute('data-shd')===shNow?'true':'false');});
      shadowOptsSync();   /* the colour, and the block built once */
    }
    /* a shape now has two Fill buttons — this one picks the colour, the
       one in Line & shape picks none/solid/gradient. Say which is which. */
    var fcb=$('#fmt-fillcol-btn');
    if(fcb) fcb.innerHTML=bic('fill')+' '
      +((kind==='rect')?'Fill colour ▾':'Box colour ▾');
    /* the wrapper around each colour dropdown shows exactly when its button
       does. Read from the button rather than restated, so the rule for when
       Colour appears stays in one place. It must come after the two show()
       calls above: read first, it would copy the button's state from the
       previous selection (or from the markup's `hidden` on the first), and
       the Colour group would be one selection behind. */
    ['txcol','fillcol'].forEach(function(k){
      var cb=$('#fmt-'+k+'-btn'),cw=$('#fmt-'+k+'wrap');
      if(cb&&cw) cw.hidden=cb.hidden;
    });
    $$('.swbg',bar).forEach(function(sw){
      sw.hidden=!(showBg||kind==='code');
      /* read back from the field the item's renderer actually uses, or
         the wrong swatch lights up */
      var cur_;
      if(kind==='cell') cur_=(a.bgcol||'');
      else if(isShp(a))
        cur_=a.grad?'':(!a.fill?'none':(a.fillc||''));
      else cur_=((a.bg===0)?'none':(a.bgc||'#0e1926'));
      sw.setAttribute('aria-pressed',(cur_===sw.dataset.c).toString());
    });
    /* the Table group, the only place row and column counts live */
    ['#fmt-tbl-rowplus','#fmt-tbl-rowminus','#fmt-tbl-colplus',
     '#fmt-tbl-colminus'].forEach(function(id){show(id,isTbl);});
    show('#fmt-tbl-head',isTbl,isTbl&&!!a.thead);
    show('#fmt-tbl-grid',isTbl,isTbl&&a.grid!==0);
    /* merge and split, a cell's fill, the look. Merge says how many cells
       it would join; the buttons stay up with nothing picked (their menus
       say to click a cell), so they never jump about */
    ['#fmt-tbl-merge','#fmt-tbl-splitwrap','#fmt-tbl-split',
     '#fmt-tbl-fillwrap','#fmt-tbl-fill','#fmt-tbl-stylewrap',
     '#fmt-tbl-style'].forEach(function(id){show(id,isTbl);});
    var tpk=isTbl?tblPick(a):null,tmg=$('#fmt-tbl-merge');
    if(tmg&&isTbl) tmg.title=(tpk&&!tpk.one)
      ?('Merge these '+tpk.n+' cells into one')
      :'Merge cells: click one, then Shift+click another';
    show('#fmt-replace',kind==='cell');
    show('#fmt-mmd',isNum&&isMmd(a));
    show('#fmt-film',isNum&&isFilm(a));
    show('#fmt-locate',kind==='cell'&&!!a.ref);
    /* for anything that came out of a notebook, which means a flip book as
       well as a placed cell. Beside Source, which opens the same pane for
       the same objects, it is not shown twice; a layout that moves it to
       a group of its own keeps it. */
    var provB=$('#fmt-prov');
    show('#fmt-prov',isNum&&!!provRef(a)
      &&!(provB&&provB.closest&&provB.closest('#fmt-srcwrap')));
    /* Size, shape and position, for anything that is a box. An arrow is two
       endpoints and has neither; it has a length and an angle instead, so a
       scale bar can be made exactly 50 mm. */
    var hasBox=isNum&&kind!=='arrow';
    /* in line with a logbook's words, the words place it and nothing is in
       front of it: no position, pin or order of its own */
    var inLine=isNum&&a.wrap==='inline'&&isLogbook();
    if(inLine) show('#fmt-alignwrap',false);
    show('#fmt-geom-xy',hasBox&&!inLine);show('#fmt-geom-wh',hasBox);
    /* the angle, beside them. The Size & position pane that once held it
       is gone, so its numbers are here. */
    show('#fmt-geom-ang',isNum);
    show('#fmt-geo-len',isNum&&kind==='arrow');
    /* the grid that holds them (and Rotate) stands only while one of them
       does there (a ribbon layout may have moved them), or it would keep an
       empty column */
    var geoG=$('#fmt-geogrid');
    if(geoG){
      var geoOn=['#fmt-lock','#fmt-lockar','#fmt-geom-wh','#fmt-geom-xy',
        '#fmt-geom-ang','#fmt-rotwrap'].some(function(id){
        var e=$(id);return e&&!e.hidden&&geoG.contains(e);});
      if(geoG.hidden!==!geoOn) geoG.hidden=!geoOn;
    }
    /* a text box that grows with its words has no shape to keep: its height
       is its words', and the lock would only slide the box up the page as
       it widened. One that keeps a height (a.fh) has one. The padlock is
       always the closed one; pressed says whether it is on, as on every
       other toggle. */
    var arOn=hasBox&&!(kind==='text'&&!a.fh);
    show('#fmt-lockar',arOn,arOn&&arHeld(a));
    /* the angle runs under Lock position and Flip when no second lock stands
       there (deck.css .rbn-geogrid) */
    if(geoG){
      geoG.classList.toggle('geo-onelock',!arOn);
      var rotW=$('#fmt-rotwrap');
      geoG.classList.toggle('geo-noflip',!rotW||rotW.hidden);
    }
    /* One button, two states, like #fmt-revert above. A figure without a
       caption gets "Caption"; one with a caption gets "Untie caption", which
       would otherwise have no entry but a right-click row. */
    var figSel=isNum&&capTarget(a);   /* a chart or a table too */
    show('#fmt-caption',figSel);
    /* the right-click menu's caption rows and Pinned to, shown on exactly
       the selections that menu offers them for */
    (function(){
      var cs=selIdxs(),an=(pres.slides[cur]&&pres.slides[cur].annots)||[];
      var tie=false;
      if(cs.length===2){
        var c0=an[cs[0]],c1=an[cs[1]];
        tie=(capTarget(c0)&&c1&&c1.k==='text'&&!c1.capOf)
          ||(capTarget(c1)&&c0&&c0.k==='text'&&!c0.capOf);
      }
      var one=(cs.length===1)?an[cs[0]]:null;
      show('#fmt-captie',tie);
      show('#fmt-capnum',!!(one&&one.k==='text'&&one.capOf
        &&String(one.text||'').indexOf('{fig}')<0));
      show('#fmt-capuntie',!!(one&&one.capOf));
      show('#fmt-capref',!!(one&&one.k==='text'&&!one.capOf));
      show('#fmt-pinwrap',!!(one&&one.k!=='arrow')&&!inLine);
      var pb=$('#fmt-pin');
      if(pb&&one&&one.k!=='arrow'){
        var nowA=one.anch&&ANCHORS[one.anch];
        pb.innerHTML=bic('pin')+(nowA?' Pinned: '+ANCHORS[one.anch][0]
          .toLowerCase():' Pinned')+' \u25be';
      }
    })();
    /* alt text, for every picture in the selection; the tooltip says
       whether it has been written */
    var altIx=altSelIdxs();
    show('#fmt-alt',altIx.length>0);
    if(altIx.length){
      var ab=$('#fmt-alt'),a0=(pres.slides[cur].annots||[])[altIx[0]];
      var altN=altIx.filter(function(i){
        var x=pres.slides[cur].annots[i];return x.alt||x.dec;}).length;
      if(ab) ab.title=(altIx.length>1?altN+' of '+altIx.length
          +' have alt text. '
        :a0&&a0.dec?'Marked decorative — a screen reader '
          +'skips it. '
        :(a0&&a0.alt)?'Alt text: “'+String(a0.alt).slice(0,80)
          +(String(a0.alt).length>80?'…':'')+'”. '
        :'No alt text yet. ')
        +'Say what this shows, for somebody who cannot see it; empty '
        +'marks it decorative';
    }
    if(figSel){
      var cb=$('#fmt-caption'),capF=capFigs(),
        hasCap=capF.every(function(i){return capHasOne(s.annots[i]);});
      if(cb){
        /* Remove caption, not Untie caption: untying would leave the words
           behind as a loose box to hunt down */
        cb.innerHTML=hasCap?(bic('exit')+' Remove caption')
          :(bic('caption')+' Caption');
        cb.title=capF.length>1?(hasCap
            ?'Delete the captions (Ctrl+Z undoes)'
            :'Add a numbered caption to each figure')
          :hasCap?'Delete the caption (Ctrl+Z undoes)'
          :'Add a numbered caption that follows the figure';
      }
    }
    var lockedV=(kind==='cell')&&!!(a.lockver&&a.lockver.commit);
    var frozen=(kind==='cell')&&frozenFrames.has(a);
    var hasPrev=(kind==='cell')&&!!a.ref
      &&!!frameSnapsPrev[normRef(a.ref)];
    show('#fmt-revert',(frozen||hasPrev)&&!lockedV);
    if((frozen||hasPrev)&&!lockedV){
      var rvb=$('#fmt-revert');
      if(rvb) rvb.innerHTML=frozen
        ?(bic('reload')+' Live figure')
        :(bic('reset')+' Previous figure');
    }
    /* Locking pins a figure to its notebook's git commit, which needs the
       local server to talk to git, so it only works in the app build. It is
       shown and disabled elsewhere rather than hidden, since a missing
       button reads as a removed feature, and the tooltip says what would
       make it work. */
    var isCellRef=(kind==='cell')&&!!a.ref;
    /* and in the web build, a figure from a GitHub notebook */
    var canLock=isCellRef&&(APP.mode==='app'||(APP.mode==='web'
      &&verGh(nbPathFor(splitRef(normRef(a.ref)||String(a.ref))[0]))));
    show('#fmt-lockver',isCellRef);
    var lvb=$('#fmt-lockver');
    if(lvb&&isCellRef){
      lvb.disabled=!canLock;
      lvb.innerHTML=lockedV
        ?(bic('unlock')+' Unlock figure')
        :(bic('lock')+' Lock figure');
      lvb.title=canLock
        ?('Pin the figure to its notebook’s current git commit')
        :(APP.mode==='web'
          ?'Web app: works for notebooks opened from GitHub'
          :'Needs the Junoview app and git');
    }
    /* #fmt-cropwrap: visibility from FMT_KINDS. */
    /* the code/figure/output part-picker (+ split) — moved off the frame
       into the ribbon's Object group */
    /* only for a picture that actually knows where it came from —
       otherwise it is a button that can only ever fail */
    var ir=$('#fmt-imgrefresh');
    if(ir){
      var anyLinked=false,anyAddr=false;
      selIdxs().forEach(function(i){
        var xa=(s&&s.annots||[])[i];
        if(xa&&xa.k==='image'&&xa.fkey) anyLinked=true;
        /* a path or an address re-reads too */
        if(xa&&xa.k==='image'&&typeof picAddr==='function'&&picAddr(xa))
          anyAddr=true;});
      ir.hidden=!(anyLinked||anyAddr);
      ir.innerHTML=bic('reload')+(anyLinked&&!anyAddr
        ?' Refresh from file':' Refresh from path');
    }
    /* Link only: the size saving, as a switch you can see */
    var lk=$('#fmt-imglink');
    if(lk){
      var lkOn=kind==='image'&&isNum&&typeof picAddr==='function'
        &&!!picAddr(a);
      lk.hidden=!lkOn;
      if(lkOn) lk.setAttribute('aria-pressed',
        (picState(a)==='link').toString());
    }
    /* where it came from, on the row: a picture's file, a figure's
       notebook; and the lock that keeps a thing in place */
    var pth=$('#fmt-path');
    if(pth){
      var from='',none='';
      if(kind==='image'){
        from=(typeof picAddr==='function'&&picAddr(a))
          ||a.fname||a.psrc||'';
        /* a picture tied to a file of the project: the file's path */
        if(!from&&a.pf&&typeof projPicProject==='function'){
          var pfBn=projPicProject(),pfF=pfBn&&projFile(pfBn,a.pf);
          if(pfF) from=pfF.path;
        }
        /* said even when there is none. A pasted picture has no path, and a
           vanishing row would read as "the tab does not show paths" rather
           than "this one has none". */
        if(!from) from='pasted or dropped',none='no file behind it';
        if(isMmd(a)){from='Mermaid text';none='';}
        if(isFilm(a)){from='its code';none='';}
      }
      else if(isNum&&provRef(a)){
        var pref=provRef(a),ci2=resolveRef(pref),po=provOf(a);
        var ff=(kind==='flip')?(flipFrames(a)[a.at||0]||{}):{};
        from=a.nbpath||ff.nbpath
          ||(ci2&&(ci2.nbpath||ci2.stem||ci2.nb))
          ||(po&&po.saved&&po.saved.nbpath)||String(pref);
      }
      pth.hidden=!from;
      if(from){
        /* the file's name first, then its folder. Eliding the middle of the
           path and cutting it at the 170px cell would remove the part worth
           reading. The whole path is still on hover, and still the first
           thing on the tab. */
        var fs=String(from),cut=Math.max(fs.lastIndexOf('/'),
          fs.lastIndexOf('\\'));
        var fbase=(cut>=0&&cut<fs.length-1)?fs.slice(cut+1):fs;
        var fdir=(cut>=0&&cut<fs.length-1)?fs.slice(0,cut):'';
        pth.innerHTML='<span>From</span><span><b></b><i></i></span>';
        pth.querySelector('b').textContent=fbase;
        pth.querySelector('i').textContent=fdir?((typeof midElide==='function')
          ?midElide(fdir,40):fdir):none;
        pth.title='From '+from+(none?': '+none:'');
      }
    }
    /* the flip book's own-object button names the page showing and which
       way it goes; a book with no pages has none to offer */
    var fo=$('#fmt-flip-own');
    if(fo&&kind==='flip'){
      var pgAt=a.at||0,pgF=flipFrames(a)[pgAt];
      fo.hidden=!pgF;
      if(pgF){
        fo.innerHTML=bic(pgF.own?'link':'width')+'<span>'
          +(pgF.own?'Back in book':'Resize page')+'</span>';
        fo.title=pgF.own
          ?('Make page '+(pgAt+1)+' the same size as the other pages again')
          :('Let page '+(pgAt+1)+' have its own size');
      }
    }
    /* pressed for the position lock only. A fully locked item (reached
       through Alt-marquee or Layers) would show "[on]" with the position-lock
       words and a click that did nothing. The button is disabled and says
       where the full lock comes off. */
    show('#fmt-lock',isNum,isNum&&lockMode(a)==='pos');
    var lkB=$('#fmt-lock');
    if(lkB&&isNum){
      var full=lockedAll(a);
      lkB.disabled=full;
      if(!lkB.dataset.title0) lkB.dataset.title0=lkB.title;
      lkB.title=full?('Fully locked. Unlock from the right-click menu or Layers pane'):lkB.dataset.title0;
    }
    /* Object info already includes the same complete history. The old
       button stays in the markup for stored ribbon customisations, but does
       not spend permanent ribbon width on a duplicate route. */
    show('#fmt-hist',false);
    show('#fmt-info',isNum);   /* everything about it, in one place */
    /* making a set of clones, and finding the ones that exist */
    var selCount=selIdxs().length;
    var cmpOn=!!(a&&a.cmp&&a.cinst);
    show('#fmt-match',isNum&&selCount>=1);
    show('#fmt-matchwrap',isNum&&selCount>=1);
    show('#fmt-match-caret',isNum&&selCount>=1);
    if(typeof matchBtnSync==='function') matchBtnSync();
    /* Add a clone clones whatever is selected (a set is made first when
       there is none); Link joins two or more objects that are not in a set
       yet; Unlink lets a clone or linked object go */
    /* Link takes objects that are linked already (a link is an arrow, and
       an object can have any number of them), and the lines, the graph and
       the snip tool show while there is anything to draw a line for */
    var lnkOn=isNum&&typeof lnkIsLinked==='function'
      &&selIdxs().some(function(i){
        return lnkIsLinked((s&&s.annots||[])[i]);});
    var lnkAny=isNum&&typeof lnkAnyInDeck==='function'&&lnkAnyInDeck();
    /* the permanent pane is best for carrying a source between slides, but
       one selected object still needs a direct route. The main half adds;
       the caret chooses its exact links. */
    show('#fmt-cmp-addwrap',isNum&&selCount>=1);
    show('#fmt-cmp-add',isNum&&selCount>=1);
    show('#fmt-cmp-add-caret',isNum&&selCount>=1);
    /* Link stands even before a selection: press it, then pick two. One
       selected becomes the first object; two or more keep the full property
       pop-up. Its caret still holds the link-view controls. */
    show('#fmt-cmp-linkwrap',true);
    show('#fmt-cmp-link',true);
    show('#fmt-cmp-link-caret',true);
    if(typeof lnkPickSync==='function') lnkPickSync();
    show('#fmt-cmp-find',false);
    show('#fmt-cmp-unlink',cmpOn||lnkOn);
    show('#fmt-lnk-graph',isNum&&selCount===1&&(cmpOn||lnkOn));
    show('#fmt-lnk-colours',isNum);
    show('#fmt-lnk-lines',isNum);
    show('#fmt-lnk-snip',isNum);
    ['#fmt-lnk-colours','#fmt-lnk-lines','#fmt-lnk-snip'].forEach(function(id){
      var lb=$(id); if(!lb) return;
      lb.disabled=!lnkAny;
      if(!lb.dataset.tip) lb.dataset.tip=lb.title;
      lb.title=lnkAny?lb.dataset.tip
        :'Nothing linked yet: select two objects, then Link';});
    if(typeof lnkBarSync==='function') lnkBarSync();
    var cf=$('#fmt-cmp-find');
    if(cf&&cmpOn&&typeof cmpInstances==='function'){
      var cn=cmpInstances(a.cmp).length;
      var cdf=(typeof cmpStore==='function')&&cmpStore()[a.cmp];
      /* a linked object counts the others it is linked to */
      cf.innerHTML=bic('locate')+' '+(cdf&&cdf.loose
        ?('Linked to ('+(cn-1)+')'):('Its clones ('+cn+')'));
    }
    /* Their properties are the same rows as Link, in the Links pane. */
    if(typeof cmpLinkBarSync==='function') cmpLinkBarSync(null);
    /* the Source window's button: anything that came from somewhere (a
       placed cell, a picture that knows its file, or anything with a
       provenance to show) */
    var srcOn=(kind==='cell')||(isNum&&!!provRef(a))||!!(ir&&!ir.hidden);
    show('#fmt-srcwrap',srcOn);
    show('#fmt-src',srcOn);
    var partsSlot=$('#fmt-parts');
    if(partsSlot){
      partsSlot.innerHTML='';
      var pcr=(kind==='cell'&&typeof selAnnot==='number')
        ?buildPartChooser(s,selAnnot):null;
      if(pcr) partsSlot.appendChild(pcr);
      partsSlot.hidden=!pcr;
    }
    /* the frames pane follows the selection: select a flip book and it
       shows that one's figures; select a caption instead and its "tie to"
       row wakes up for whatever is selected. Only when the pane is
       actually open — this runs on every click on the canvas. */
    if(typeof renderFlipPane==='function'){
      var fpEl=$('#flippane');
      if(fpEl&&!fpEl.hidden){
        selIdxs().forEach(function(i){
          var xf=(s&&s.annots||[])[i];
          if(xf&&xf.k==='flip') flipPaneIdx=i;});
        renderFlipPane();
      }
    }
    /* Completeness. Every #fmt-* control in the contextual bar must be
       governed by FMT_KINDS or listed in FMT_MANUAL. Without this, a
       control added to the markup and forgotten here shows for every kind
       of item, silently and forever — precisely what happened with Ends
       and Route on a shape. Console-only: it is a wiring mistake for
       whoever adds the control, not a user-facing failure. */
    if(!showFmt._checked){
      showFmt._checked=true;
      var governed={};
      Object.keys(FMT_KINDS).forEach(function(k){governed[k]=1;});
      FMT_MANUAL.forEach(function(k){governed[k]=1;});
      var stray=[];
      $$('[id^="fmt-"]',bar).forEach(function(el){
        if(/-menu$/.test(el.id)) return;          /* menu bodies */
        if(governed['#'+el.id]) return;
        /* A control inside a governed wrapper is governed. The deselect sweep
           above already reasons this way (a button inside a governed
           wrapper is hidden by the wrapper), and this check must agree, or
           it warns on every first selection (#fmt-chart, #fmt-media and
           #fmt-table are each inside a wrapper FMT_KINDS maps) and hides the
           real stray it exists for. */
        for(var p=el.parentNode;p&&p!==bar;p=p.parentNode)
          if(p.id&&governed['#'+p.id]) return;
        stray.push('#'+el.id);
      });
      if(stray.length&&window.console&&console.warn)
        console.warn('deck: ribbon controls governed by nothing in '
          +'showFmt, so they will show for every selection: '
          +stray.join(', '));
    }
    /* the windows: doors over empty rooms go, headings over empty rows
       go, and an open window is redrawn for what is selected now */
    syncOptDoors();
    if(typeof optPanelsSync==='function') optPanelsSync();
    fxSyncAll();   /* every slider shows what is selected now */
    /* the X/Y/W/H cells were hidden when syncInspectorPanes ran above;
       fill them now, before the fit below measures them */
    if(typeof geoPay==='function') geoPay();
    /* ...and now the tab, with the controls that justify it in place.
       setTab re-runs syncRibbonGroups itself, so this is one call or the
       other, never both. */
    if(wantTab&&ctxNow){
      /* the contextual tab keeps you if it still has content for what is
         selected now. The groups are judged first (with the way back kept
         safe from the empty-tab fallback), and only an emptied tab hands
         over to the other contextual one. */
      var keep=tabBeforeSel;
      syncRibbonGroups();
      tabBeforeSel=keep;
      if(activeTab()===ctxTab&&tabHasContent(ctxTab)) wantTab='';
    }
    if(lbBack&&TABS.indexOf(lbBack)>=0){setTab(lbBack);return;}
    if(wantTab) setTab(wantTab,true); else syncRibbonGroups();
  }
  /* ---- Options windows ----
     A window's button shows when anything inside it would. showFmt decides
     this for each control, and this sweep is the safety net: a heading over
     a row with nothing showing is hidden with the row, and a window's
     button is hidden when the window has nothing showing, closing the
     window if it was open. A section (.opt-sec) counts as content while it
     is shown: showFmt governs those by kind, and their rows are built on
     open. */
  function optAlive(c,stop){
    var n=c;
    while(n&&n!==stop){if(n.hidden) return false;n=n.parentNode;}
    return true;
  }
  function syncOptDoors(){
    $$('#edit-tools .opt-drop').forEach(function(w){
      if(w.dataset.flat) return;
      var door=null,panel=null;
      [].slice.call(w.children).forEach(function(c){
        if(!door&&c.classList.contains('dbtn')) door=c;
        if(!panel&&c.classList.contains('opt-panel')) panel=c;
      });
      if(!door||!panel) return;
      $$('.opt-row',panel).forEach(function(r){
        var any=$$('button,input,select',r).some(function(c){
          return optAlive(c,r);});
        r.hidden=!any;
        var lab=r.previousElementSibling;
        if(lab&&lab.classList.contains('hd-lab')) lab.hidden=!any;
      });
      /* A window whose rows are built when it opens is not empty just
         because it is closed. showFmt alone decides these. */
      if(panel.dataset.built) return;
      var any=$$('button,input,select',panel).some(function(c){
        return !c.classList.contains('opt-sec-btn')&&optAlive(c,panel);})
        ||$$('.opt-sec',panel).some(function(sc){return optAlive(sc,panel);});
      if(any) return;
      door.hidden=true;w.hidden=true;
      if(!panel.hidden&&typeof overlayHide==='function') overlayHide(panel);
    });
  }
  /* hide a ribbon group whose controls are all hidden, and drop the divider
     before the first visible group — so the format ribbon stays tidy */
  function syncRibbonGroups(){
    if(typeof clipSync==='function') clipSync();
    /* the whole ribbon, not just the contextual half: a static group can
       empty out too (Notebooks has nothing to offer a poster with no
       placed cells yet) and an empty group that still drew its label and
       divider read as a missing feature */
    var bar=$('#edit-tools'); if(!bar) return;
    /* Work out what is visible first, then apply the tab filter. Whether a
       group is empty depends on its controls, not on which tab is showing.
       `data-off` still goes on before anything measures the row. */
    $$('.rbn-grp',bar).forEach(function(g){
      /* The provenance readout counts as content too: a pasted picture has
         no refresh button or Source button, but its group must stay
         visible to show that line. */
      var SEL='button,input,select,.sh-drop,.fmt-path';
      var vis=false,kids=[].slice.call(g.querySelectorAll(SEL));
      /* A shelved group's row is not inside it. rbnShelfOpen moves the
         whole .rbn-row into the ribbon's shelf, so a group whose options
         are open would otherwise look empty (this pass skips its button)
         and be hidden. Its controls still belong to it wherever they
         sit. */
      var shelved=(typeof rbnFoldRow==='function')?rbnFoldRow(g):null;
      if(shelved&&!g.contains(shelved))
        kids=kids.concat([].slice.call(shelved.querySelectorAll(SEL)));
      else shelved=null;
      for(var i=0;i<kids.length;i++){
        var n=kids[i],blocked=false;
        /* ...and the walk up stops at whichever host it came from */
        var stop=g.contains(n)?g:shelved;
        /* A fold button is not content, and neither is the drawer it
           opens. rbnFoldGroup moves the group's whole .rbn-row into a
           `hidden` .rbn-foldmenu and leaves a tile behind. The tile is a
           visible <button> nothing governs, so a folded group would always
           read as occupied and its tab could never leave the strip. The
           drawer's `hidden` is skipped for the opposite reason: otherwise
           a folded group with real content would read as empty and be
           removed from the row. A control one click away is still on the
           ribbon. */
        if(n.classList.contains('rbn-foldwrap')
           ||n.classList.contains('rbn-foldbtn')) continue;
        /* A strip's arrows are not content either. Back / Next / Show all
           are chrome around a row of tiles (rbnFoldReadout skips them
           too); counted, they kept the Effect group visible on a poster's
           ribbon with its tiles hidden. */
        if(n.closest&&n.closest('.strip-nav')) continue;
        while(n&&n!==stop){
          if(n.hidden&&!n.classList.contains('rbn-foldmenu')){
            blocked=true;break;}
          /* a control the deck's kind has no use for */
          if(typeof kindHides==='function'&&kindHides(n)){
            blocked=true;break;}
          n=n.parentNode;
        }
        if(!blocked){vis=true;break;}
      }
      if(vis&&typeof kindHides==='function'&&kindHides(g)) vis=false;
      if(g.hidden!==!vis) g.hidden=!vis;   /* a same-value write is still a mutation */
    });
    /* A contextual tab, and what happens when its reason goes away. A
       ribbon layout may put every object control on a tab of its own —
       PowerPoint's "Picture Format" is the same idea — and such a tab is
       empty until something is selected. An empty tab you can still
       click reads as broken, so the strip drops it; and being left
       standing on one when you deselect would show you a blank row, so
       the ribbon falls back to the first tab that has anything, which is
       what every application with contextual tabs does. */
    if(!tabHasContent(activeTab())){
      var to='';
      /* go back to the tab the selection came from if it still has
         content, otherwise to the first tab with content */
      if(tabBeforeSel&&tabHasContent(tabBeforeSel)) to=tabBeforeSel;
      TABS.forEach(function(t){if(!to&&tabHasContent(t)) to=t;});
      tabBeforeSel='';
      if(to&&to!==activeTab()){curTab=to;lsSet(tabKey(),to);}
    }
    applyTab();
    /* A row on the shelf belongs to one group on one tab. If that group
       has gone away, give the row back before anything measures it. */
    if(typeof rbnShelfSync==='function') rbnShelfSync();
    /* `rbn-first` is no longer stamped on the leading visible group:
       the dividers are a border-right on the group and `:last-child`
       handles the end of the row. */
    sizeRibbonGroups();
    /* Groups appearing or leaving change the width the row needs, so the
       density is re-judged on every selection change. */
    fitEditRibbon();
  }
  /* How many columns each group needs to fill two rows across: half its
     visible controls, rounded up. This counts what is showing right now,
     so it goes stale when something reveals a control without re-running
     it (applyPage() un-hides #vw-versions after the count, for example).
     fitEditRibbon calls it too, so any path that re-fits the ribbon
     re-counts first. */
  /* Whether this cell can be widened to its column without looking wrong.
     A plain button or a dropdown wrapper can (both are one label in one
     box). A joined run, a strip or a fixed tile cannot. */
  function rbnCanFit(c){
    if(c.classList.contains('sh-drop')
       ||c.classList.contains('dc-menuwrap')) return true;
    return c.classList.contains('dbtn')
      &&!c.classList.contains('big-tile');
  }
  /* `list`: only these groups are re-counted, namely those whose controls
     changed since the last count. Every other caller counts the whole
     row. */
  function sizeRibbonGroups(list){
    var bar=$('#edit-tools'); if(!bar) return;
    (list||$$('.rbn-grp',bar)).forEach(function(g){
      var row=g.querySelector('.rbn-row'); if(!row) return;
      var n=0,last=null,buf=[],pairs=[];
      /* Cells fill down, then across, so consecutive single cells pair off
         into columns and a spanning control resets the pairing (it takes
         the next whole column for itself). */
      function flushPairs(){
        while(buf.length>=2) pairs.push([buf.shift(),buf.shift()]);
        buf.length=0;
      }
      /* The classes are worked out first and written once at the end.
         Removing rbn-odd/rbn-fit from every cell and putting most of them
         back restyled each cell on every refit. */
      var kids=[].slice.call(row.children);
      kids.forEach(function(c){
        /* `.rbn-hid` hides a control in a customised ribbon layout
           (applyRibbonPrefs; deck.css makes it display:none!important).
           It is not the `hidden` attribute, so it must be checked
           separately or the count and its parity are wrong. */
        if(c.hidden||c.classList.contains('rbn-hid')) return;
        /* Skip controls the deck's kind has no use for (data-nokinds, such
           as a logbook's Header and Footer), or a lone Watermark would be
           counted as one of five. */
        if(typeof kindHides==='function'&&kindHides(c)) return;
        /* A run with nothing showing in it is not a cell. B I U can be
           hidden for a line, and counting its empty box made the Colour
           group "odd", which put the swatches in a second column. */
        if(c.classList.contains('rbn-cell')&&c.children.length
           &&![].some.call(c.children,function(k){return !k.hidden;})) return;
        /* a control that spans both rows is worth two cells, or a group
           made of nothing but stacks asks for half the columns it needs
           and pushes the overflow into an implicit third row */
        /* A cell is one track high (.rbn-cell is --rbn-track, .rbn-seg is
           --rbn-btn-h), so `rbn-tall` on one would reserve a column for a
           26px control and leave the row under it empty. It is counted as
           the one cell it is, and the grid below is told the same. */
        if(!c.classList.contains('rbn-cell')
           &&(c.classList.contains('rbn-stack')
              ||c.classList.contains('rbn-big')
              ||c.classList.contains('rbn-tall'))){
          n+=2;last=null;flushPairs();return;
        }
        /* a wrapper counts as the one cell it contributes */
        if(c.classList.contains('sh-drop')||c.classList.contains('dc-menuwrap')){
          var b=c.querySelector('.dbtn');
          if(b&&!b.hidden){n++;last=c;buf.push(c);}
          return;
        }
        n+=1;last=c;buf.push(c);
      });
      /* [data-oddfirst]: of an odd count it is the first, the one that
         matters most, that stands tall (a notes page's Show) */
      if(row.hasAttribute('data-oddfirst')&&buf.length%2) last=buf.shift();
      flushPairs();
      /* --rbn-cols is not set: no stylesheet reads it. Placement is
         grid-auto-flow:column against two 30px tracks, and `n` is used
         for the parity below. */
      /* Both halves of a column share its width, but only where widening
         is not absurd. A joined run is as wide as all of its segments, so
         a pair holding a plain button is left alone and the markup gives
         such runs a column of their own. */
      var fit=[];
      pairs.forEach(function(p){
        if(rbnCanFit(p[0])&&rbnCanFit(p[1])) fit.push(p[0],p[1]);
      });
      /* ...and the odd one out fills the band rather than hanging at
         the top of it with a hole underneath */
      var odd=(n%2===1&&last)?last:null;
      kids.forEach(function(c){
        c.classList.toggle('rbn-fit',fit.indexOf(c)>=0);
        c.classList.toggle('rbn-odd',c===odd);
      });
      /* A group holding one small button is shown as a tile. Left alone
         it would hang in the middle of an empty band (deck.css
         .rbn-lone). */
      var lone=!!(n===1&&last&&rbnCanFit(last));
      if(g.classList.contains('rbn-lone')!==lone)
        g.classList.toggle('rbn-lone',lone);
    });
  }
  /* A drawn menu option that is only pointed at applies as a preview
     (30-format-bar.js, drawnOpt): no history entry and no dirty mark, as
     for a held Trim stepper. */
  var fmtPreview=false;
  function fmtApply(fn,quiet){
    quiet=quiet||fmtPreview;
    var s=pres.slides[cur]; if(!s) return;
    /* The text being typed gets its own history entry before the format
       changes the box, so the first Ctrl+Z after Bold undoes the bold and
       not the whole sentence (see histSettle). */
    if(!quiet) histSettle();
    /* apply to every selected item (a group or shift-multi-select), not just
       the primary — otherwise formatting a multi-selection silently changes
       only one item and collapses the selection */
    var targets=selSet.filter(function(i){return typeof i==='number';});
    if(targets.length){
      targets.forEach(function(i){if(s.annots[i]) fn(s.annots[i]);});
    } else {
      var a=annotByIdx(s,selAnnot); if(!a) return;
      fn(a);
    }
    /* quiet = live preview inside a continuous gesture (a held Trim
       stepper, a typed value): redraw but push no history. The end of the
       gesture commits one undo entry, so keystrokes do not evict real
       edits from the 50-slot stack. */
    if(!quiet) markDirty();
    var l=stage.querySelector('.annot-layer');
    if(!l) return;
    renderAnnots(l,s);
    if(targets.length>1){        /* keep the multi-selection alive */
      selSet=targets.slice();paintSel(l);
      showFmt();
    } else selectAnnot(l,selAnnot);
  }
  /* ...to the selected objects the control `id` is about */
  function fmtApplyTo(id,fn,quiet){
    fmtApply(function(a){if(fmtFits(id,a)) fn(a);},quiet);
  }
  function pctPoint(layer,ev){
    /* a board has no edge to pin the pointer to */
    if(typeof isStarboard==='function'&&isStarboard())
      return pctPointFree(layer,ev);
    var r=layer.getBoundingClientRect();
    return {x:Math.max(0,Math.min(100,(ev.clientX-r.left)/r.width*100)),
            y:Math.max(0,Math.min(100,(ev.clientY-r.top)/r.height*100))};
  }
  /* The same point as pctPoint, but unclamped, for moving. pctPoint pins
     the pointer to the page, which is right for drawing a new box but
     would stop a drag from carrying an object past the page edge. The
     layer spills while editing and the stage grows scrollbars, so objects
     can be parked beside the slide. Playback and every export clip to the
     page, so a parked object is not in the show until it is dragged
     back. */
  function pctPointFree(layer,ev){
    var r=layer.getBoundingClientRect();
    return {x:(ev.clientX-r.left)/(r.width||1)*100,
            y:(ev.clientY-r.top)/(r.height||1)*100};
  }
  /* v kept between lo and hi, which puts a new thing on the page. A board
     has no edges to keep one inside: it goes where it was put. */
  function pageKeep(v,lo,hi){
    return typeof isStarboard==='function'&&isStarboard()?v
      :Math.max(lo,Math.min(hi,v));
  }
  /* ---- Locks -----------------------------------------------------------
     Two locks, because there are two different things people mean by the
     word:

       'all'  fully locked. The item cannot be clicked, dragged, resized,
              typed into or nudged on the canvas at all -- the Objects
              pane, and an Alt-marquee, are its remaining doors. This is
              the lock that already existed, and every saved deck carries
              it as `lock:1`.
       'pos'  position locked. Pinned where it is, and otherwise entirely
              yours: select it, resize it, restyle it, type in it. This
              is what a figure frame usually wants -- the plot must not
              wander, and you still need to make it bigger.

     `lockMode` is the only reader of the raw flag; everything else asks
     one of the two questions below, so a third mode would be a change in
     one place. `pinned` is the movement question and `lockedAll` the
     reachability one -- getting those two the wrong way round is exactly
     the bug this section exists to make hard. */
  function lockMode(a){
    if(!a||!a.lock) return '';
    return a.lock==='pos'?'pos':'all';
  }
  function lockedAll(a){return lockMode(a)==='all';}
  function pinned(a){return !!lockMode(a);}
  var LOCK_LABEL={'':'Not locked','pos':'Position locked',
    all:'Fully locked'};
  /* ---- snap-to-align: while dragging or resizing, edges and centers
     snap to the canvas (edges + middle) and to every other object's
     edges + centers, with dashed guide lines. Hold Alt to disable --
     except in an Alt-drag clone, where Alt already means "copy" and you
     have to keep holding it (see startMove's `cloning`). ---- */
  /* 6px was too tight to feel: on a poster zoomed to fit, a 6px window is
     a couple of real millimetres and the snap kept slipping past you */
  var SNAP_PX=9;
  function annotMeasured(a,el){
    return !!el&&(a.w==null||a.h==null||a.k==='text'||a.k==='code'
      ||el.classList.contains('an-figonly'));
  }
  function annotRectPct(layer,s,i){
    var a=(s.annots||[])[i]; if(!a) return null;
    if(a.k==='arrow'){
      /* the box round its points: both ends, where they are drawn, and
         every corner dragged into it, so a bent line lines up by what is
         seen */
      var e=lineDrawn(layer,s,a,i);
      var r0={l:Math.min(e.x1,e.x2),r:Math.max(e.x1,e.x2),
              t:Math.min(e.y1,e.y2),b:Math.max(e.y1,e.y2)};
      (Array.isArray(a.mid)?a.mid:[]).forEach(function(m){
        r0.l=Math.min(r0.l,m[0]);r0.r=Math.max(r0.r,m[0]);
        r0.t=Math.min(r0.t,m[1]);r0.b=Math.max(r0.b,m[1]);});
      return r0;
    }
    /* No layer is a legitimate caller: the .pptx export walks every slide,
       and only the one on screen has a rendered layer to measure. Without
       one we fall through to the stored box, which is the same fallback
       an attached endpoint already uses when its target goes away. */
    var el=layer?layer.querySelector('.an-item[data-idx="'+i+'"]'):null;
    /* auto-sized items (text) and aspect-fitted figure frames answer with
       their rendered rect — snapping must align to the visible plot, not
       a letterboxed stored box */
    /* ...and a text box that keeps a height (fh): resizing it changes
       a.fh, never a.h, so a.h would go stale and arrows attached to a
       diagram step would stay on the old outline */
    var keepsH=a.k==='text'&&a.fh>0;
    /* ...and a code box, which grows with its lines and never draws a
       stored h. A clone writes one, which would stop above the output of
       runnable code that ran later. */
    /* ...and every text box. It draws as tall as its words whatever a.h
       says, and a link or clone that carries Size writes one, so a link
       line would stop at a height nothing is drawn at. */
    if(annotMeasured(a,el)){
      var lr=layer.getBoundingClientRect();
      if(lr.width&&lr.height){
        var er=el.getBoundingClientRect();
        return {l:(er.left-lr.left)/lr.width*100,
                r:(er.right-lr.left)/lr.width*100,
                t:(er.top-lr.top)/lr.height*100,
                b:(er.bottom-lr.top)/lr.height*100};
      }
    }
    /* with no layer (the .pptx, an off-screen slide) its height is fh,
       as the canvas and the .pptx both draw it */
    if(keepsH&&a.w!=null){
      var fp=anchorPos(a,a.w,+a.fh);
      return {l:fp.x,r:fp.x+a.w,t:fp.y,b:fp.y+(+a.fh)};
    }
    if(a.w==null||a.h==null) return null;
    var ap=anchorPos(a,a.w,a.h);
    return {l:ap.x,r:ap.x+a.w,t:ap.y,b:ap.y+a.h};
  }
  /* The part of an object that shows. A trim held as insets (a.crop t, r,
     b, l: being trimmed, or set from the crop menu's numbers) hides the
     rest of the frame, which may run far past the page, so whether the
     object is off the page is judged by the part kept. A shape crop
     ignores insets, and a drawn outline is judged by its frame. */
  function annotSeenPct(layer,s,i){
    var r=annotRectPct(layer,s,i),a=(s.annots||[])[i],c=a&&a.crop;
    if(!r||!c||c.path||c.shape) return r;
    var w=r.r-r.l,h=r.b-r.t;
    return {l:r.l+w*(+c.l||0)/100,r:r.r-w*(+c.r||0)/100,
            t:r.t+h*(+c.t||0)/100,b:r.b-h*(+c.b||0)/100};
  }
  /* ---- A turned object has two boxes ----
     annotRectPct returns what is drawn. For a text box (its height is its
     words) and a fitted figure that is the element's outline on the page,
     which for a turned one is the box round it. For the rest it is the
     stored box, which a turn does not change. Both readings are needed
     and must not be mixed up. The size and position fields and the resize
     handles work on the object's own box: a text box turned 90 degrees
     is as wide as its words, not as its thickness. Alignment works on the
     visible outline. The turn is about the box's middle (applyCommon: a
     rotate() at the default transform-origin), so the middle of the
     outline is the middle of the box, and a layout size (offsetWidth) is
     the box's own. */
  function turnOf(a){
    var r=(a&&a.k!=='arrow')?(+a.rot||0):0;
    return ((r%360)+360)%360;
  }
  /* the object's own box, unturned, in page percent */
  function annotBoxPct(layer,s,i){
    var a=(s.annots||[])[i],r=annotRectPct(layer,s,i);
    if(!a||!r||!turnOf(a)||!layer) return r;
    var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
    var lw=layer.clientWidth,lh=layer.clientHeight;
    if(!el||!lw||!lh||!el.offsetWidth) return r;
    /* a text box's width is its own number; a layout size is whole
       pixels */
    var w=(a.k==='text'&&a.w!=null)?+a.w:el.offsetWidth/lw*100;
    var h=el.offsetHeight/lh*100;
    var cx=(r.l+r.r)/2,cy=(r.t+r.b)/2;
    return {l:cx-w/2,r:cx+w/2,t:cy-h/2,b:cy+h/2};
  }
  /* the outline a box turned by `deg` draws, about its middle -- worked
     in millimetres, because a percent across and a percent down are
     different lengths on every page but a square one */
  function turnedBounds(b,deg,pg){
    if(!b||!deg) return b;
    pg=pg||pageOf();
    var W=pg.mm[0]||1,H=pg.mm[1]||1,t=deg*Math.PI/180;
    var c=Math.abs(Math.cos(t)),sn=Math.abs(Math.sin(t));
    var w=(b.r-b.l)/100*W,h=(b.b-b.t)/100*H;
    var bw=(w*c+h*sn)/W*100,bh=(w*sn+h*c)/H*100;
    var cx=(b.l+b.r)/2,cy=(b.t+b.b)/2;
    return {l:cx-bw/2,r:cx+bw/2,t:cy-bh/2,b:cy+bh/2};
  }
  /* the outline object `i` draws on the page, turned as it is */
  function annotTurnedPct(layer,s,i){
    return turnedBounds(annotBoxPct(layer,s,i),turnOf((s.annots||[])[i]));
  }
  /* a drag across the page, as a drag along a box turned by `deg`: the
     same movement turned back. W and H are the page's two lengths in
     any one unit (pixels of the layer), since the axes differ. */
  function dragInBox(dx,dy,deg,W,H){
    if(!deg) return {x:dx,y:dy};
    var t=deg*Math.PI/180,c=Math.cos(t),sn=Math.sin(t);
    var px=dx*W/100,py=dy*H/100;
    return {x:(px*c+py*sn)/W*100,y:(-px*sn+py*c)/H*100};
  }
  /* where a turned box's top left goes when its size changes from `o` to
     `n` (both {x,y,w,h}, worked out in the box's own axes as if it were
     straight): its middle moves by the change, turned the way the box
     is, so the edge or corner it is held by stays still on the page */
  function heldCorner(o,n,deg,W,H){
    if(!deg) return {x:n.x,y:n.y};
    var t=deg*Math.PI/180,c=Math.cos(t),sn=Math.sin(t);
    var mx=((n.x+n.w/2)-(o.x+o.w/2))*W/100;
    var my=((n.y+n.h/2)-(o.y+o.h/2))*H/100;
    var vx=mx*c-my*sn,vy=mx*sn+my*c;
    return {x:o.x+o.w/2+vx/W*100-n.w/2,y:o.y+o.h/2+vy/H*100-n.h/2};
  }
  function snapTargets(layer,s,skip){
    var xs=[0,50,100],ys=[0,50,100];
    (s.annots||[]).forEach(function(a,i){
      /* (nothing lines up with a mark drawn by hand on something) */
      if(skip.indexOf(i)>=0||a.hide||mkOf(a)) return;
      var r=annotRectPct(layer,s,i);
      if(!r) return;
      xs.push(r.l,(r.l+r.r)/2,r.r);
      ys.push(r.t,(r.t+r.b)/2,r.b);
    });
    /* the margin box and grid columns are snap lines too — a visible
       guide you cannot snap to would be worse than none */
    var g=guideTargets();
    xs=xs.concat(g.xs);ys=ys.concat(g.ys);
    /* guides dragged off the rulers, and only while they are shown: an
       invisible guide that still pulls items onto itself would be worse */
    var cg=guidesShown()?customGuides():{x:[],y:[],b:[]};
    xs=xs.concat(cg.x);ys=ys.concat(cg.y);
    /* a guide box contributes its edges and its middles: lining things up
       with one is the entire reason for drawing it */
    cg.b.forEach(function(v){
      xs.push(v[0],v[0]+v[2]/2,v[0]+v[2]);
      ys.push(v[1],v[1]+v[3]/2,v[1]+v[3]);
    });
    return {xs:xs,ys:ys};
  }
  /* ---- equal-gap detection -------------------------------------------
     Alignment gets you edges that agree; what still reads as sloppy is
     uneven whitespace. While dragging, look for a position where the gap
     to a neighbour matches a gap that already exists between two other
     items on the same band, and mark both. */
  function gapCands(layer,s,skip,bb,horiz){
    var boxes=[];
    (s.annots||[]).forEach(function(a,i){
      if(skip.indexOf(i)>=0||!a||a.hide||a.k==='arrow'||mkOf(a)) return;
      var r=annotRectPct(layer,s,i); if(!r) return;
      /* only items on the same band count: a figure three columns over
         is not "next to" anything */
      var overlap=horiz?(r.b>bb.t&&r.t<bb.b):(r.r>bb.l&&r.l<bb.r);
      if(overlap) boxes.push(r);
    });
    boxes.sort(function(p,q){return horiz?(p.l-q.l):(p.t-q.t);});
    /* A gap is measured between two particular neighbours, and showing
       what a match matched needs both, so the pair travels with the
       value and not just the number. */
    var gaps=[];
    for(var i=1;i<boxes.length;i++){
      var p=boxes[i-1],q=boxes[i];
      var g=horiz?(q.l-p.r):(q.t-p.b);
      if(g>0.2) gaps.push({g:g,
        a:horiz?p.r:p.b, b:horiz?q.l:q.t,
        at:horiz?(Math.max(p.t,q.t)+Math.min(p.b,q.b))/2
                :(Math.max(p.l,q.l)+Math.min(p.r,q.r))/2});
    }
    return {boxes:boxes,gaps:gaps};
  }
  /* returns a delta that makes one of the dragged item's gaps equal to an
     existing gap, plus the pair of gaps to draw */
  function bestGap(layer,s,skip,bb,horiz,thr){
    var c=gapCands(layer,s,skip,bb,horiz);
    if(!c.gaps.length||!c.boxes.length) return null;
    var lo=horiz?bb.l:bb.t,hi=horiz?bb.r:bb.b;
    var best=null;
    c.boxes.forEach(function(r){
      var before=horiz?r.r:r.b,after=horiz?r.l:r.t;
      c.gaps.forEach(function(gp){
        var g=gp.g;
        /* place the dragged box a distance g after this one... */
        var d1=(before+g)-lo;
        if(Math.abs(d1)<=thr&&(!best||Math.abs(d1)<Math.abs(best.d)))
          best={d:d1,gap:g,from:r,side:'after',src:gp};
        /* ...or a distance g before it */
        var d2=(after-g)-hi;
        if(Math.abs(d2)<=thr&&(!best||Math.abs(d2)<Math.abs(best.d)))
          best={d:d2,gap:g,from:r,side:'before',src:gp};
      });
    });
    return best;
  }
  /* Page percent <-> millimetres, both directions. The model stores
     percent so a deck survives a page-shape change; every number a person
     reads or types is millimetres (rulers, gap badges, print). `horiz`
     picks which side of the page the percentage is of: x and w are
     percentages of the width, y and h of the height. */
  function pctMm(v,horiz){
    var pg=pageOf();
    return v/100*((horiz?pg.mm[0]:pg.mm[1])||0);
  }
  function mmPct(v,horiz){
    var pg=pageOf(),m=(horiz?pg.mm[0]:pg.mm[1])||0;
    return m?(v/m*100):0;
  }
  /* a distance across the page, in the millimetres the rulers speak.
     A percentage means nothing to anyone laying out an A0 poster, and
     the badge exists precisely so the number can be read (T7). */
  function gapMm(v,horiz){
    var mm=Math.abs(pctMm(v,horiz));
    return (mm<10?Math.round(mm*10)/10:Math.round(mm))+' mm';
  }
  function drawGapMarks(layer,marks){
    $$('.snapgap,.snapgap-lab',layer).forEach(function(n){n.remove();});
    marks.forEach(function(m){
      var lo=Math.min(m.a,m.b),hi=Math.max(m.a,m.b);
      var el=document.createElement('div');
      /* the gap you are making is solid; the one it matched is drawn
         faint, because it is evidence rather than an instruction */
      el.className='snapgap'+(m.ref?' snapgap-ref':'');
      if(m.horiz){
        el.style.left=lo+'%';el.style.width=(hi-lo)+'%';
        el.style.top=(m.at-0.35)+'%';el.style.height='0.7%';
      } else {
        el.style.top=lo+'%';el.style.height=(hi-lo)+'%';
        el.style.left=(m.at-0.35)+'%';el.style.width='0.7%';
      }
      layer.appendChild(el);
      /* The badge. A bar says "these two distances agree"; the number
         says what the distance is, which is the question you were
         actually asking when you started dragging (T7). It reuses
         .dragtag, which was styled for exactly this kind of readout and
         then never wired to anything. */
      var lab=document.createElement('div');
      lab.className='dragtag snapgap-lab'+(m.ref?' snapgap-lab-ref':'');
      lab.textContent=gapMm(hi-lo,m.horiz);
      if(m.horiz){
        lab.style.left=((lo+hi)/2)+'%';
        lab.style.top=m.at+'%';
      } else {
        lab.style.left=m.at+'%';
        lab.style.top=((lo+hi)/2)+'%';
      }
      layer.appendChild(lab);
    });
  }
  function bestSnap(cands,vals,thr){
    var best=null;
    for(var i=0;i<vals.length;i++) for(var j=0;j<cands.length;j++){
      var d=cands[j]-vals[i];
      if(Math.abs(d)<=thr&&(!best||Math.abs(d)<Math.abs(best.d)))
        best={d:d,at:cands[j]};
    }
    return best;
  }
  function snapThr(layer){
    var r=layer.getBoundingClientRect();
    return {x:r.width?SNAP_PX/r.width*100:1,
            y:r.height?SNAP_PX/r.height*100:1};
  }
  /* a snap onto the PAGE's own edge or centre says something different
     from a snap onto another item, so the two are coloured apart */
  function isPageLine(v){
    return v===0||v===50||v===100;
  }
  function drawSnapGuides(layer,sx,sy){
    $$('.snapline',layer).forEach(function(n){n.remove();});
    if(sx!=null){
      var v=document.createElement('div');
      v.className='snapline snap-v'+(isPageLine(sx)?' snap-page':'');
      v.style.left=sx+'%';
      layer.appendChild(v);
    }
    if(sy!=null){
      var h=document.createElement('div');
      h.className='snapline snap-h'+(isPageLine(sy)?' snap-page':'');
      h.style.top=sy+'%';
      layer.appendChild(h);
    }
  }
  function clearSnapGuides(layer){
    /* .snapgap-lab is named explicitly: the badge carries `dragtag` and
       `snapgap-lab`, neither of which is `.snapgap`, and the renderAnnots
       at the end of a drag is guarded by `if(movedAny)`. */
    $$('.snapline,.snapgap,.snapgap-lab',layer)
      .forEach(function(n){n.remove();});
  }
  /* ---- A drag in hand ----
     Every drag that moves, sizes, turns or draws something hears the
     pointer through dragHold. While the button is down the keys are the
     drag's: Escape puts back what it was doing (`back`) and lets go, and no
     other command changes the slide under it, since an undo would swap the
     objects it is holding. Shift, Alt and Ctrl are read from the pointer's
     own events. A button let go where the page did not hear of it gives the
     keys back at the next move. Returns what stops the listening. */
  function dragHold(mm,mu,back){
    var held=true;
    function off(){
      document.removeEventListener('mousemove',go);
      document.removeEventListener('mouseup',end);
      window.removeEventListener('keydown',key,true);
    }
    function go(ev){held=!!ev.buttons;mm(ev);}
    function end(ev){off();mu(ev);}
    function key(e){
      if(!held||/^(Shift|Alt|AltGraph|Control|Meta)$/.test(e.key)) return;
      e.preventDefault();e.stopImmediatePropagation();
      if(e.key==='Escape'){off();back();}
    }
    document.addEventListener('mousemove',go);
    document.addEventListener('mouseup',end);
    window.addEventListener('keydown',key,true);
    return off;
  }
  /* an object put back as it was, in place (the panes and the selection hold
     it by reference), its keys in the order they were: a step of undo is a
     comparison of the stored words */
  function dragPut(a,was){
    if(!a||!was) return;
    Object.keys(a).forEach(function(k){delete a[k];});
    Object.assign(a,deep(was));
  }
  /* ...and drawn so. A draft that fell due during the drag holds the slide
     as it was in the air, so it is written again. */
  function dragUndone(layer,s){
    clearSnapGuides(layer);
    renderAnnots(layer,s);paintSel(layer);
    if(typeof mopPaint==='function') mopPaint();
    if(typeof sizePaneSync==='function') sizePaneSync();
    if(deckEdited()) markDirty(true);
  }
  function startMove(layer,s,idx,ev0){
    ev0.preventDefault();
    /* a logbook's running text stays in its column: a drag over it is a
       highlight */
    function stays(m){return !!m.flow&&isLogbook();}
    var on=annotByIdx(s,idx);
    if(on&&stays(on)){lbDragShut(ev0);return;}
    /* Alt-drag clones. The copies are made in place and they are what
       travels, so the originals stay where they were and the rest of this
       function needs to know nothing about it. Alt also turns snapping
       off mid-drag (see `mm`), but not during a clone drag, where Alt
       means "copy" and has to stay held. */
    var cloning=false,cloneIdx=null,selWas=selIdxs().slice();
    if(ev0.altKey&&typeof idx==='number'){
      var pick=selIdxs();
      if(pick.indexOf(idx)<0) pick=[idx];
      /* (each with the marks on it) */
      pick=mkWith(s,pick.filter(function(i){
        var m=(s.annots||[])[i];return m&&!lockedAll(m);}));
      var clones=cloneAnnots(pick,0,0);
      if(clones.length){
        cloning=true;cloneIdx=clones.slice();
        /* quiet: the mouseup at the end of this gesture takes the one
           undo entry, and it should undo the clone and its move together
           -- they are one gesture */
        markDirty(true);
        renderAnnots(layer,s);
        var k=pick.indexOf(idx);
        idx=clones[k>=0?k:0];
        selectMany(layer,clones);
      }
    }
    var a=annotByIdx(s,idx); if(!a) return;
    var start=pctPointFree(layer,ev0);
    /* drag the whole current selection (group / multi-select) together —
       pinned members stay put, under either lock */
    var movers=selSet.filter(function(i){return typeof i==='number';});
    if(typeof idx==='number'&&movers.indexOf(idx)<0) movers=[idx];
    movers=movers.filter(function(i){
      var m=(s.annots||[])[i];return m&&!pinned(m)&&!stays(m);});
    /* a mark is taken along by what it is on (mkFollow) */
    movers=mkFree(s,movers);
    var origs={};
    movers.forEach(function(i){
      origs[i]=deep((s.annots||[])[i]);});
    /* a snapshot of each mover's tied caption, for the same reason the
       movers themselves are snapshotted: the drag is computed from the
       original position every mousemove, never incrementally */
    var capOrig={};
    movers.forEach(function(i){
      var m=(s.annots||[])[i];
      if(!m||!m.cap) return;
      var ci=capOfFig(s,m);
      /* a position lock is about position, and every direct mover honours
         it, so a pinned item must not be dragged along here either */
      if(ci>=0&&movers.indexOf(ci)<0&&!pinned(s.annots[ci]))
        capOrig[i]={a:s.annots[ci],o:deep(s.annots[ci])};
    });
    var single=(typeof idx!=='number')?deep(a):null;
    var thr=snapThr(layer);
    var targets=snapTargets(layer,s,movers);
    /* snap by the union bounding box of everything being dragged
       (hidden members travel along but contribute no snap geometry) */
    var origBB=null;
    movers.forEach(function(i){
      var m=(s.annots||[])[i];
      if(!m||m.hide) return;
      var r=annotRectPct(layer,s,i); if(!r) return;
      origBB=origBB?{l:Math.min(origBB.l,r.l),r:Math.max(origBB.r,r.r),
        t:Math.min(origBB.t,r.t),b:Math.max(origBB.b,r.b)}:r;
    });
    var gapMarks=[];
    /* Gesture path. A drag does not rebuild the annotation layer on each
       mousemove, because renderAnnots re-clones every placed card
       (multi-MB figure bodies). Instead the existing nodes' inline
       left/top move, and their children (text, captions, handles, the
       selection outline, a frame's fitted geometry) ride along. Only the
       arrows are redrawn, because an attached endpoint is derived from
       where its target sits. The one real renderAnnots runs on
       mouseup. */
    function drawnAt(i){
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      return el&&{el:el,l:parseFloat(el.style.left)||0,
                  t:parseFloat(el.style.top)||0};
    }
    function slideTo(me,dx,dy){
      if(!me) return;
      me.el.style.left=(me.l+dx)+'%';me.el.style.top=(me.t+dy)+'%';
    }
    var movedEls={};
    movers.forEach(function(i){
      var m=(s.annots||[])[i];
      if(!m||m.k==='arrow') return;   /* arrows redraw as strokes below */
      movedEls[i]=drawnAt(i);
      if(capOrig[i]) capOrig[i].me=drawnAt(s.annots.indexOf(capOrig[i].a));
    });
    var singleEl=null;
    if(single){
      var tEl=layer.querySelector('div.an-item[data-idx="'+idx+'"]');
      if(tEl) singleEl={el:tEl,l:parseFloat(tEl.style.left)||0,
                        t:parseFloat(tEl.style.top)||0};
    }
    var anyArrow=(s.annots||[]).some(function(m){
      return m&&m.k==='arrow';});
    var movedAny=false;
    function mm(ev){
      /* a press is a click until the pointer has gone 5px: a hand's slip
         while clicking into words is not a move (and a snap would make
         it a jump) */
      if(!movedAny&&Math.abs(ev.clientX-ev0.clientX)<5
         &&Math.abs(ev.clientY-ev0.clientY)<5) return;
      /* the selection's frame would stay behind; mouseup redraws it */
      if(!movedAny) $$('.an-selframe',layer).forEach(function(f){f.remove();});
      movedAny=true;
      var p=pctPointFree(layer,ev);
      var dx=p.x-start.x,dy=p.y-start.y;
      var sx=null,sy=null;
      /* Cleared on every move, like sx/sy. If it were reset only inside
         the branch that fills it, pressing Alt part-way through a drag
         (which skips that branch) would leave stale marks on the page and
         drawGapMarks would keep redrawing them. */
      gapMarks=[];
      if(cloning||!ev.altKey){
        if(single){       /* a title item positions by its center */
          var bx0=bestSnap(targets.xs,[single.x+dx],thr.x);
          var by0=bestSnap(targets.ys,[single.y+dy],thr.y);
          if(bx0){dx+=bx0.d;sx=bx0.at;}
          if(by0){dy+=by0.d;sy=by0.at;}
        } else if(origBB){
          var bb={l:origBB.l+dx,r:origBB.r+dx,
                  t:origBB.t+dy,b:origBB.b+dy};
          var bx=bestSnap(targets.xs,[bb.l,(bb.l+bb.r)/2,bb.r],thr.x);
          var by=bestSnap(targets.ys,[bb.t,(bb.t+bb.b)/2,bb.b],thr.y);
          if(bx){dx+=bx.d;sx=bx.at;}
          if(by){dy+=by.d;sy=by.at;}
          /* an edge snap wins over an equal-gap snap on the same axis:
             agreeing with a line is a stronger intention than matching a
             distance */
          if(!bx){
            var gx=bestGap(layer,s,movers,bb,true,thr.x);
            if(gx){
              dx+=gx.d;
              var nb={l:bb.l+gx.d,r:bb.r+gx.d};
              var mid=(bb.t+bb.b)/2;
              gapMarks.push({horiz:true,at:mid,
                a:gx.side==='after'?gx.from.r:nb.r,
                b:gx.side==='after'?nb.l:gx.from.l});
              /* ...and the gap it matched. Two bars carrying the same
                 number is the whole message; one bar on its own only
                 ever said "something snapped" (T7) */
              if(gx.src) gapMarks.push({horiz:true,at:gx.src.at,
                a:gx.src.a,b:gx.src.b,ref:1});
            }
          }
          if(!by){
            var gy=bestGap(layer,s,movers,bb,false,thr.y);
            if(gy){
              dy+=gy.d;
              var nby={t:bb.t+gy.d,b:bb.b+gy.d};
              var midx=(bb.l+bb.r)/2;
              if(gy.src) gapMarks.push({horiz:false,at:gy.src.at,
                a:gy.src.a,b:gy.src.b,ref:1});
              gapMarks.push({horiz:false,at:midx,
                a:gy.side==='after'?gy.from.b:nby.b,
                b:gy.side==='after'?nby.t:gy.from.t});
            }
          }
        }
      }
      /* Shift held keeps the move straight across or straight down, as
         in PowerPoint: the lesser way the pointer went is dropped, with
         its snap */
      if(ev.shiftKey){
        var acr=Math.abs(ev.clientX-ev0.clientX)
          >=Math.abs(ev.clientY-ev0.clientY);
        if(acr){dy=0;sy=null;} else {dx=0;sx=null;}
        gapMarks=gapMarks.filter(function(g){return g.horiz===acr;});
      }
      if(single){
        a.x=single.x+dx;a.y=single.y+dy;
        if(singleEl){
          singleEl.el.style.left=(singleEl.l+dx)+'%';
          singleEl.el.style.top=(singleEl.t+dy)+'%';
        }
      }
      else movers.forEach(function(i){
        var m=(s.annots||[])[i],o=origs[i];
        if(!m||!o) return;
        if(m.k==='arrow'){
          /* an end on what it is joined to goes with that */
          if(!endHeld(s,m,1)){m.x1=o.x1+dx;m.y1=o.y1+dy;}
          if(!endHeld(s,m,2)){m.x2=o.x2+dx;m.y2=o.y2+dy;}
          if(Array.isArray(o.mid)) m.mid=o.mid.map(function(q){
            return [q[0]+dx,q[1]+dy];});
        } else if(m.anch){
          var op=anchorPos(o,o.w,o.h);
          anchorSet(m,op.x+dx,op.y+dy,o.w,o.h);
        } else {m.x=o.x+dx;m.y=o.y+dy;}
        /* the drag writes absolute positions from a snapshot rather
           than going through shiftAnnot, so the caption hook has to be
           repeated here — and it moves by the same delta from its own
           snapshot, or a caption would creep on every mousemove */
        if(m.cap&&capOrig[i]){
          var cc=capOrig[i];
          if(cc.a.anch){
            var cp=anchorPos(cc.o,cc.o.w,cc.o.h);
            anchorSet(cc.a,cp.x+dx,cp.y+dy,cc.o.w,cc.o.h);
          } else {cc.a.x=cc.o.x+dx;cc.a.y=cc.o.y+dy;}
          slideTo(cc.me,dx,dy);
        }
        slideTo(movedEls[i],dx,dy);
      });
      /* live: the selection is not changing mid-move (redrawArrows) */
      if(anyArrow) redrawArrows(layer,s,true);
      mkFollow(layer,s);
      if(typeof mopPaint==='function') mopPaint();   /* its path moves too */
      drawSnapGuides(layer,sx,sy);
      drawGapMarks(layer,gapMarks);
    }
    /* the copies of an Alt or Ctrl drag taken away again and the selection
       restored. They were made quietly, so nothing comes off the undo
       stack. */
    function noCopy(){
      var ann=s.annots||[];
      cloneIdx.slice().sort(function(p,q){return q-p;})
        .forEach(function(ci){ann.splice(ci,1);});
      renderAnnots(layer,s);
      if(selWas.length) selectMany(layer,selWas);
      else {selAnnot=null;selSet=[];paintSel(layer);showFmt();}
      markDirty(true);
    }
    function back(){
      if(cloning&&cloneIdx&&cloneIdx.length){
        clearSnapGuides(layer);noCopy();return;}
      if(!movedAny) return;
      if(single) dragPut(a,single);
      movers.forEach(function(i){
        dragPut(s.annots[i],origs[i]);
        if(capOrig[i]) dragPut(capOrig[i].a,capOrig[i].o);});
      dragUndone(layer,s);
    }
    function mu(){
      clearSnapGuides(layer);
      /* An Alt-click that never moved is not a copy. The clone is made on
         mousedown so that the copy is what travels, but a click would
         leave an exact-overlap duplicate on top of its original. */
      if(cloning&&!movedAny&&cloneIdx&&cloneIdx.length){noCopy();return;}
      /* a logbook's picture in line goes where it was let go in the
         words, onto whichever page that is (57o) */
      if(movedAny&&movers.length===1&&typeof lbObjDrop==='function'
         &&lbObjDrop(layer,s,movers[0],origs[movers[0]])) return;
      /* let go over another slide's page in the scroll view: it goes to
         that slide (54b svCarry), one step of undo with the move */
      if(movedAny&&movers.length&&typeof svCarry==='function'
         &&svCarry(layer,s,movers)){markDirty();return;}
      /* a line held at both ends has not moved, and is told why */
      if(movedAny&&movers.length&&movers.every(function(i){
        return lineHeld(s,s.annots[i]);})){
        renderAnnots(layer,s);paintSel(layer);histAdoptIds();
        toast(LINE_HELD);
        return;
      }
      /* the one rebuild per gesture (a moveless click keeps the old
         no-render path, so double-click-to-type is undisturbed) */
      if(movedAny){renderAnnots(layer,s);paintSel(layer);}
      /* A click that never moved changes nothing, so it is not recorded as
         an edit: no unsaved indicator, draft write, undo snapshot,
         thumbnail redraw or autosave. The selection's own path keeps the
         panes in step (selectAnnot), and histAdoptIds keeps the names undo
         uses to find the selection. */
      if(movedAny) markDirty(); else histAdoptIds();
    }
    dragHold(mm,mu,back);
  }
  /* Ctrl+drag copies, as in PowerPoint (and as Alt+drag does here), and
     Shift+drag moves straight. A press with either key held is a click
     that adds the object or takes it away until the pointer travels 4px;
     then the selection, this object with it, is dragged: with Ctrl the
     copy startMove's Alt clone makes, with Shift the things themselves. A
     locked object is only ever the click. */
  function keyDragArm(layer,s,idx,ev){
    var a=(s.annots||[])[idx];
    if(!a||lockedAll(a)||ev.button!==0) return false;
    ev.preventDefault();
    var x0=ev.clientX,y0=ev.clientY;
    function off(){
      document.removeEventListener('mousemove',mv,true);
      document.removeEventListener('mouseup',up,true);
    }
    function mv(e){
      if(Math.abs(e.clientX-x0)<4&&Math.abs(e.clientY-y0)<4) return;
      off();
      if(selSet.indexOf(idx)<0) selectAnnot(layer,idx,true);
      startMove(layer,s,idx,{altKey:ev.ctrlKey||ev.metaKey,
        clientX:x0,clientY:y0,preventDefault:function(){}});
    }
    function up(){off();selectAnnot(layer,idx,true);}
    document.addEventListener('mousemove',mv,true);
    document.addEventListener('mouseup',up,true);
    return true;
  }
  function startResize(layer,s,idx,ev0,corner){
    ev0.preventDefault();ev0.stopPropagation();
    var a=annotByIdx(s,idx);
    if(!a||typeof idx!=='number') return;
    /* A tied caption keeps the figure's width. It is the one dimension a
       caption shares with its figure, and the only one, because a
       caption's height is its words. */
    var cap0=capHold(layer,s,idx);
    var was=deep(a);
    corner=corner||'se';
    var east=corner.indexOf('e')>=0,west=corner.indexOf('w')>=0;
    var south=corner.indexOf('s')>=0,north=corner.indexOf('n')>=0;
    var start=pctPoint(layer,ev0);
    var el=layer.querySelector('.an-item[data-idx="'+idx+'"]');
    var lr=layer.getBoundingClientRect();
    var er=el?el.getBoundingClientRect():null;
    /* A text box that keeps a height (the fit line a.fh: words at its
       middle or foot, or shrinking to fit) has that height moved by the
       vertical handles. A box that grows with its words starts keeping
       one when the top or bottom handle takes it, from the height it has;
       its corners still change only its width. */
    var fh0=(a.k==='text'&&a.fh)?+a.fh:0;
    var fhNew=!fh0&&a.k==='text'&&(corner==='n'||corner==='s');
    if(fhNew&&er&&lr.height) fh0=er.height/lr.height*100;
    /* a box whose height the handles move, and the fit line's floor: not
       one that grows with its lines (text, code: autoTall), unless it is
       a text box keeping a height */
    var hBox=!autoTall(a)||fh0>0;
    /* A turned box is dragged along its own axes. A text box turned 90
       degrees has its right-hand handle at the bottom, so the pointer's
       movement is turned back into the box's axes (dragInBox), its size
       is its own layout size (not the outline round it), and the side it
       is held by stays still on the page (heldCorner). */
    var tdeg=turnOf(a);
    var lcw=layer.clientWidth,lch=layer.clientHeight;
    var ew=(tdeg&&el&&el.offsetWidth&&lcw)?el.offsetWidth/lcw*100
      :(er?er.width/lr.width*100:10);
    var eh=(tdeg&&el&&el.offsetHeight&&lch)?el.offsetHeight/lch*100
      :(er?er.height/lr.height*100:10);
    var ow=a.w||ew;
    var oh=fh0||(a.k==='text'?eh:(a.h||eh));
    var origin=anchorPos(a,ow,oh),ox=origin.x,oy=origin.y;
    /* A one-axis handle. Nothing below writes to the untouched axis; only
       an aspect lock may move it, centred, so the item grows evenly on
       both sides. */
    var axisX=(east||west)&&!(north||south);
    var axisY=(north||south)&&!(east||west);
    /* A corner keeps the box's shape, as most resizes want, except for a
       box of words (text, code, a table), whose shape is its words'. A
       side handle changes only its own axis unless the aspect-lock switch
       is on. Shift is the momentary opposite either way. */
    var boxRatio=(oh>0&&lr.height&&lr.width)
      ?((ow*lr.width)/(oh*lr.height)):0;
    var atCorner=!axisX&&!axisY&&!autoTall(a)&&a.k!=='table';
    /* the corners keep the shape only while the lock is on (arHeld);
       an explicit lock holds the side handles too */
    var baseRatio=(a.lockar||(atCorner&&arHeld(a)))?boxRatio:0;
    var canFree=!!baseRatio;
    /* A picture resized freely takes the box's shape from then on
       (a.stretch), as the handle's tooltip says. One still drawn in its own
       shape inside a box of another (the bands either side) starts from
       the picture as it is seen, so the first move never jumps; a press
       that never moves changes nothing. */
    /* (a flip book's pages likewise: its box resized freely stretches
       every page to it) */
    var picFree=(a.k==='image'||a.k==='flip')&&!a.lockar&&!a.stretch
      &&!a.crop&&!(a.win&&a.win.w>0);
    var picSeen=(picFree&&!tdeg)?picDrawnPct(el,lr):null;
    /* whether the last move was free: only then does a picture stretch */
    var wentFree=false;
    var thr=snapThr(layer);
    var targets=snapTargets(layer,s,[idx]);
    /* The same gesture path startMove uses: sync the existing element's
       inline box from the model instead of rebuilding the layer on every
       mousemove. Shapes and freehand scale via their viewBox, a fitted
       figure via its 100%-sized <img>, and attached arrows are redrawn
       because their endpoints derive from this box. The one real
       renderAnnots runs on mouseup. */
    var anyArrow=(s.annots||[]).some(function(m){
      return m&&m.k==='arrow';});
    var movedAny=false;
    /* The minimum size is a few screen pixels (6), not a percentage of the
       slide, so small marks such as a dot on a map can be drawn. */
    var mnX=lr.width?600/lr.width:0.5,mnY=lr.height?600/lr.height:0.5;
    /* a fit line is never under 3% of the page */
    var mnH=fh0?Math.max(3,mnY):mnY;
    /* never under its words, which are what it would go back to */
    var fhFloor=fhNew?fh0:0;
    if(fhNew) mnH=Math.max(mnH,fh0);
    function mm(ev){
      if(!movedAny&&picSeen){
        ox=picSeen.x;oy=picSeen.y;ow=picSeen.w;oh=picSeen.h;
        boxRatio=(ow*lr.width)/(oh*lr.height);
        if(baseRatio) baseRatio=boxRatio;
      }
      movedAny=true;
      var p=pctPoint(layer,ev);
      var dx=p.x-start.x,dy=p.y-start.y;
      if(tdeg){
        var q=dragInBox(dx,dy,tdeg,lr.width,lr.height);dx=q.x;dy=q.y;}
      /* Shift is the momentary opposite of the lock in force, so it can be
         decided mid-gesture */
      var ratio=baseRatio
        ?((canFree&&ev.shiftKey)?0:baseRatio)
        :(ev.shiftKey?boxRatio:0);
      /* a text box that grows with its words has no shape to keep: its
         height is its words', so holding a ratio would only slide it up
         the page as it widens */
      if(!hBox) ratio=0;
      wentFree=!ratio;
      /* the dragged corner moves; the opposite corner stays anchored */
      var nx=ox,ny=oy,nw=ow,nh=oh;
      if(east) nw=Math.max(mnX,ow+dx);
      if(west){nw=Math.max(mnX,ow-dx);nx=ox+(ow-nw);}
      if(hBox){
        if(south) nh=Math.max(mnH,oh+dy);
        if(north){nh=Math.max(mnH,oh-dy);ny=oy+(oh-nh);}
      }
      var sx=null,sy=null;
      /* a turned box's edges cross the page's lines, so it does not snap */
      if(!ev.altKey&&!tdeg){
        /* the moving edges snap; an aspect-locked figure snaps its width
           and lets the height follow the plot's ratio. A guide only shows
           when the snap actually landed (the size floor can cancel it). */
        /* Only the axis being dragged snaps. A side handle makes east and
           west both false, and the else arm would then slide the left edge
           sideways during a purely vertical drag. */
        if(east||west){
          var bx=bestSnap(targets.xs,[east?nx+nw:nx],thr.x);
          if(bx){
            if(east){if(nw+bx.d>=mnX){nw+=bx.d;sx=bx.at;}}
            else if(nw-bx.d>=mnX){nx+=bx.d;nw-=bx.d;sx=bx.at;}
          }
        }
        /* an aspect-locked drag snaps the axis that leads and lets the
           other follow: width for a corner or a side handle, height when
           the gesture is vertical-only */
        if(hBox&&(north||south)&&(!ratio||axisY)){
          var by=bestSnap(targets.ys,[south?ny+nh:ny],thr.y);
          if(by){
            if(south){if(nh+by.d>=mnH){nh+=by.d;sy=by.at;}}
            else if(nh-by.d>=mnH){ny+=by.d;nh-=by.d;sy=by.at;}
          }
        }
      }
      if(ratio&&lr.height&&lr.width){
        if(axisY&&hBox){
          /* dragged by a top or bottom edge: the height leads and the
             width follows. Computing nh from an unchanged nw would leave an
             aspect-locked figure unmoved. The width grows on both sides,
             because a side handle names no horizontal edge to anchor. */
          nw=nh*(lr.height*ratio/lr.width);
          nx=ox+(ow-nw)/2;
        } else {
          nh=nw*(lr.width/(lr.height*ratio));
          if(axisX) ny=oy+(oh-nh)/2;   /* ditto, vertically */
          else if(north) ny=oy+oh-nh;  /* keep the bottom edge anchored */
        }
      }
      /* worked out as if the box were straight; turned, the side it is
         held by is kept where it is on the page */
      if(tdeg){
        /* a box that grows with its words is as tall as they wrap at the
           new width, so it is laid out and measured first, or a turned box
           slides along its length by half of every line gained or lost */
        var nhSeen=hBox?nh:oh;
        if(!hBox&&el&&lch){
          el.style.width=nw+'%';el.style.maxWidth='none';
          if(el.offsetHeight) nhSeen=el.offsetHeight/lch*100;
        }
        var hc=heldCorner({x:ox,y:oy,w:ow,h:oh},
          {x:nx,y:ny,w:nw,h:nhSeen},tdeg,lr.width,lr.height);
        nx=hc.x;ny=hc.y;
      }
      a.w=nw;
      if(!autoTall(a)) a.h=nh;
      /* a box that keeps a height keeps it as its fit line, including the
         height a lock or Shift works out, so a locked box widens without
         sliding */
      else if(fh0){
        a.fh=Math.round(nh*100)/100;
        if(el) el.style.minHeight=a.fh+'%';
      }
      anchorSet(a,nx,ny,nw,nh);
      if(el){
        var live=anchorPos(a,nw,nh);
        el.style.left=live.x+'%';el.style.top=live.y+'%';
        if(a.w!=null){el.style.width=a.w+'%';
          if(a.k==='text') el.style.maxWidth='none';}
        if(a.h!=null&&!autoTall(a)) el.style.height=a.h+'%';
        shpLive(layer,s,a,el);   /* a shape is drawn for its box */
      }
      if(anyArrow) redrawArrows(layer,s);
      mkFollow(layer,s);
      drawSnapGuides(layer,sx,sy);
      /* the numbers move with the drag, so the readout is right for the
         whole gesture and not just after mouseup */
      if(typeof sizePaneSync==='function') sizePaneSync();
    }
    function mu(){
      clearSnapGuides(layer);
      /* a press on a handle that went nowhere changes nothing */
      if(!movedAny){histAdoptIds();return;}
      /* dragged no taller than its words, it goes on growing */
      if(fhFloor&&a.fh<=Math.round(fhFloor*100)/100+0.01){
        delete a.fh;
        if(el) el.style.minHeight='';
      }
      /* the caption takes the figure's new width at the end of the
         gesture, not on every mousemove: one commit, and no reflow of its
         words sixty times a second */
      if(picFree&&wentFree) a.stretch=1;
      /* the one rebuild per gesture */
      renderAnnots(layer,s);
      capsFollow(layer,s,[cap0]);
      selectAnnot(layer,idx);
      markDirty();
    }
    dragHold(mm,mu,function(){
      if(!movedAny) return;
      dragPut(a,was);dragUndone(layer,s);});
  }
  /* where a picture drawn in its own shape sits in its box (`el`), in
     page percent of the layer rect `lr`; null before it has loaded */
  /* Whether an object's shape is held: the aspect lock, on or off as the
     button says. A picture, a notebook figure or a flip book starts held
     (a.lockar absent) and is let go with lockar:0; anything else starts
     free. */
  var AR_HELD_KINDS={image:1,cell:1,flip:1};
  function arHeld(a){
    if(!a||a.lockar===0) return false;
    return !!a.lockar||!!AR_HELD_KINDS[a.k];
  }
  function picDrawnPct(el,lr){
    var img=el&&el.querySelector('.an-imgel');
    if(!img||!img.naturalWidth||!img.naturalHeight||!lr.width||!lr.height)
      return null;
    var r=el.getBoundingClientRect();
    var k=Math.min(r.width/img.naturalWidth,r.height/img.naturalHeight);
    var w=img.naturalWidth*k,h=img.naturalHeight*k;
    if(!(w>0&&h>0)) return null;
    return {x:(r.left+(r.width-w)/2-lr.left)/lr.width*100,
      y:(r.top+(r.height-h)/2-lr.top)/lr.height*100,
      w:w/lr.width*100,h:h/lr.height*100};
  }
  /* called from the resize gesture's own commit */
  function capFollowResize(capA,capO,figO,fig){
    if(!capA||!capO||!figO||!fig) return;
    var w0=figO.w,w1=fig.w;
    if(!(w0>0)||!(w1>0)) return;
    /* the caption's left tracks the figure's left, and its width the
       figure's width. Its own y is left alone: a caption sits under its
       figure, and where "under" is depends on how tall the caption is,
       which is its words' business. */
    var f0=anchorPos(figO,w0,figO.h),f1=anchorPos(fig,w1,fig.h);
    var c0=anchorPos(capO,capO.w,capO.h);
    var cw=capO.w?capO.w*(w1/w0):capO.w;
    if(capO.w) capA.w=cw;
    /* A position lock is about position, as for the Arrange verbs: a
       pinned caption still takes its figure's width and stays where it
       was put. */
    if(pinned(capA)) return;
    anchorSet(capA,c0.x+(f1.x-f0.x),c0.y,cw,capO.h);
  }
  /* rel (a corner zone): the item turns by as much as the pointer has
     turned about its centre since the press, from the angle it had. The
     grip above it points the item at the pointer. */
  function startRotate(layer,s,idx,ev0,rel){
    ev0.preventDefault();ev0.stopPropagation();
    var a=annotByIdx(s,idx);
    if(!a) return;
    function about(ev){
      var el=layer.querySelector('.an-item[data-idx="'+idx+'"]');
      if(!el) return null;
      /* the visual centre is rotation-invariant, so measuring the live
         bounding box keeps the pivot stable while the item spins */
      var r=el.getBoundingClientRect();
      return Math.atan2(ev.clientY-(r.top+r.height/2),
                        ev.clientX-(r.left+r.width/2))*180/Math.PI;
    }
    var from=rel?about(ev0):null,rot0=+a.rot||0,was=deep(a),moved=false;
    var held=capHold(layer,s,idx);
    function mm(ev){
      var p=about(ev); if(p==null) return;
      moved=true;
      var ang=rel&&from!=null?rot0+(p-from):p+90;
      if(ev.shiftKey) ang=Math.round(ang/15)*15;
      ang=((ang%360)+360)%360;
      if(ang>180) ang-=360;
      /* a small magnetic dead-zone so items land exactly straight */
      [0,90,-90,180,-180].forEach(function(v){
        if(Math.abs(ang-v)<=1) ang=(v===-180)?180:v;});
      a.rot=Math.round(ang*10)/10||0;
      renderAnnots(layer,s);paintSel(layer);
    }
    function mu(){
      if(!moved) return;
      if(!a.rot) delete a.rot;
      if(held) capsFollow(layer,s,[held]);
      markDirty();
      if(held) paintSel(layer);
    }
    dragHold(mm,mu,function(){
      if(moved){dragPut(a,was);dragUndone(layer,s);}});
  }
  /* ---- The selection's frame ----
     A selection of several objects (a marquee, Shift+clicks, the Layers
     group header, Ctrl+G) has no per-object handles, because .grpsel
     hides each member's. It wears one frame round all of it, with the
     eight handles and the turning grip a single object has, and they act
     on the whole selection:
     - A corner scales everything about the opposite corner, keeping
       proportions (Shift: freely), and the text with it. A side stretches
       one way and the text keeps its size.
     - The grip turns everything about the frame's middle: each object is
       carried round and turned by the same angle, a line by its points.
       Shift snaps to 15 degrees.
     Pinned objects (either lock) stay where they are, as in a drag.
     The class is an-grpframe, so every path that clears the single
     object's frame (exports, the scroll view's pages, paintSel) clears
     this one too. */
  function selFrameIdxs(s){
    return selSet.filter(function(i){
      var a=(typeof i==='number')&&(s.annots||[])[i];
      return a&&!a.hide;});
  }
  function selFrameBox(layer,s,idxs){
    var u=null;
    idxs.forEach(function(i){
      var r=annotTurnedPct(layer,s,i); if(!r) return;
      u=u?{l:Math.min(u.l,r.l),t:Math.min(u.t,r.t),
        r:Math.max(u.r,r.r),b:Math.max(u.b,r.b)}:{l:r.l,t:r.t,r:r.r,b:r.b};
    });
    return u;
  }
  function selFramePaint(layer){
    if(mode!=='edit'||!layer||!stage||!stage.contains(layer)) return;
    var s=pres.slides[cur]; if(!s) return;
    var idxs=selFrameIdxs(s);
    if(idxs.length<2) return;
    if(!idxs.some(function(i){return !pinned(s.annots[i]);})) return;
    var u=selFrameBox(layer,s,idxs); if(!u) return;
    var fr=document.createElement('div');
    fr.className='an-grpframe an-selframe';
    fr.style.left=u.l+'%';fr.style.top=u.t+'%';
    fr.style.width=Math.max(0,u.r-u.l)+'%';
    fr.style.height=Math.max(0,u.b-u.t)+'%';
    ['nw','n','ne','e','se','s','sw','w'].forEach(function(c){
      var h=document.createElement('span');
      h.className='an-resize an-rs-'+c;h.dataset.corner=c;
      h.title=(c.length===2?'Scale the '+idxs.length+' selected together'
        +' (Shift: freely)':'Stretch the '+idxs.length+' selected together');
      h.addEventListener('mousedown',function(ev){
        if(ev.button!==0) return;
        startSelScale(layer,s,c,ev);});
      fr.appendChild(h);
    });
    var g=document.createElement('span');
    g.className='an-rotate';
    g.title='Turn the '+idxs.length+' selected together (Shift: 15\u00b0 steps)';
    g.addEventListener('mousedown',function(ev){
      if(ev.button!==0) return;
      startSelTurn(layer,s,ev);});
    fr.appendChild(g);
    layer.appendChild(fr);
  }
  /* A figure's tied caption, as both stand before the figure is resized;
     null when it has none, or when the caption is one of `also`, which the
     gesture moves itself. */
  function capHold(layer,s,i,also){
    var f=(s.annots||[])[i],ci=(f&&f.cap)?capOfFig(s,f):-1;
    if(ci<0||(also&&also.indexOf(ci)>=0)) return null;
    return {i:i,a:s.annots[ci],o:deep(s.annots[ci]),fig:deep(f),
      figR:annotTurnedPct(layer,s,i),capR:annotTurnedPct(layer,s,ci)};
  }
  /* ...and after, the slide drawn again: each held caption takes its
     figure's new width, and keeps the gap it had under (or over) the
     figure, which a new height or a turn moves */
  function capsFollow(layer,s,holds){
    holds=holds.filter(Boolean);
    if(!holds.length) return;
    var moved=false;
    holds.forEach(function(h){
      capFollowResize(h.a,h.o,h.fig,s.annots[h.i]);});
    renderAnnots(layer,s);
    holds.forEach(function(h){
      if(!h.capR||!h.figR||pinned(h.a)) return;
      var r=annotTurnedPct(layer,s,h.i);
      var dy=!r?0:h.capR.t>=h.figR.b-1?r.b-h.figR.b
        :h.capR.b<=h.figR.t+1?r.t-h.figR.t:0;
      if(Math.abs(dy)<=0.01) return;
      var q=anchorPos(h.a,h.a.w,h.a.h);
      anchorSet(h.a,q.x,q.y+dy,h.a.w,h.a.h);
      moved=true;
    });
    if(moved) renderAnnots(layer,s);
  }
  /* what a gesture on the frame moves: the unpinned, with each one's
     place as it started (every move is computed from it, never added up) */
  function selFrameStart(layer,s){
    var idxs=mkFree(s,selFrameIdxs(s).filter(function(i){
      return !pinned(s.annots[i]);}));
    var U=selFrameBox(layer,s,selFrameIdxs(s));
    if(!idxs.length||!U) return null;
    var o={},r={};
    idxs.forEach(function(i){
      o[i]=deep(s.annots[i]);r[i]=annotRectPct(layer,s,i);});
    return {idxs:idxs,U:U,o:o,r:r};
  }
  function selFrameEnd(layer,s,moved){
    if(moved) markDirty();
    renderAnnots(layer,s);paintSel(layer);
    if(typeof sizePaneSync==='function') sizePaneSync();
  }
  function selFrameBack(layer,s,st){
    st.idxs.forEach(function(i){dragPut(s.annots[i],st.o[i]);});
    dragUndone(layer,s);
  }
  function startSelScale(layer,s,corner,ev0){
    ev0.preventDefault();ev0.stopPropagation();
    var st=selFrameStart(layer,s); if(!st) return;
    var U=st.U,mx=/[ew]/.test(corner),my=/[ns]/.test(corner);
    var fx=/w/.test(corner)?U.r:U.l,hx=/w/.test(corner)?U.l:U.r;
    var fy=/n/.test(corner)?U.b:U.t,hy=/n/.test(corner)?U.t:U.b;
    var moved=false;
    /* a figure's tied caption that is not selected itself follows the
       figure, as when the figure is resized alone */
    var caps=st.idxs.map(function(i){return capHold(layer,s,i,st.idxs);});
    function sc(v,f,k){return f+(v-f)*k;}
    function mm(ev){
      var p=pctPointFree(layer,ev);
      var kx=mx&&Math.abs(hx-fx)>0.01?(p.x-fx)/(hx-fx):1;
      var ky=my&&Math.abs(hy-fy)>0.01?(p.y-fy)/(hy-fy):1;
      if(mx&&my&&!ev.shiftKey) kx=ky=Math.max(kx,ky);
      kx=Math.max(0.05,kx);ky=Math.max(0.05,ky);
      var even=Math.abs(kx-ky)<1e-9;
      moved=true;
      st.idxs.forEach(function(i){
        var m=s.annots[i],o=st.o[i];
        if(!m||!o) return;
        if(m.k==='arrow'){
          m.x1=sc(o.x1,fx,kx);m.x2=sc(o.x2,fx,kx);
          m.y1=sc(o.y1,fy,ky);m.y2=sc(o.y2,fy,ky);
          if(Array.isArray(o.mid)) m.mid=o.mid.map(function(q){
            return [sc(q[0],fx,kx),sc(q[1],fy,ky)].concat(q.slice(2));});
          if(even&&o.sw) m.sw=Math.max(0.5,Math.round(o.sw*kx*10)/10);
          return;
        }
        var tl=anchorPos(o,o.w,o.h);
        if(o.w!=null) m.w=o.w*kx;
        if(o.h!=null) m.h=o.h*ky;
        if(o.fh) m.fh=o.fh*ky;
        /* the words follow a scale, never a stretch */
        var sz=o.k==='code'?cbSize(o):o.size;
        if(even&&typeof sz==='number') m.size=Math.round(sz*kx*100)/100;
        anchorSet(m,sc(tl.x,fx,kx),sc(tl.y,fy,ky),m.w,m.h);
      });
      renderAnnots(layer,s);paintSel(layer);
    }
    function mu(){
      if(moved) capsFollow(layer,s,caps);
      selFrameEnd(layer,s,moved);
    }
    dragHold(mm,mu,function(){selFrameBack(layer,s,st);});
  }
  function startSelTurn(layer,s,ev0){
    ev0.preventDefault();ev0.stopPropagation();
    var st=selFrameStart(layer,s); if(!st) return;
    var LR=layer.getBoundingClientRect();
    var W=LR.width||1,H=LR.height||1;
    var cx=(st.U.l+st.U.r)/2,cy=(st.U.t+st.U.b)/2;
    function ang(ev){
      return Math.atan2(ev.clientY-(LR.top+cy*H/100),
        ev.clientX-(LR.left+cx*W/100))*180/Math.PI;}
    /* turned in pixels -- a page is not square, and a percent is not
       the same length both ways */
    function turn(x,y,d){
      var rad=d*Math.PI/180,c=Math.cos(rad),n=Math.sin(rad);
      var px=(x-cx)*W/100,py=(y-cy)*H/100;
      return [cx+(px*c-py*n)*100/W,cy+(px*n+py*c)*100/H];
    }
    var a0=ang(ev0),moved=false;
    var caps=st.idxs.map(function(i){return capHold(layer,s,i,st.idxs);});
    function mm(ev){
      var d=ang(ev)-a0;
      if(ev.shiftKey) d=Math.round(d/15)*15;
      moved=true;
      st.idxs.forEach(function(i){
        var m=s.annots[i],o=st.o[i],r=st.r[i];
        if(!m||!o) return;
        if(m.k==='arrow'){
          var p1=turn(o.x1,o.y1,d),p2=turn(o.x2,o.y2,d);
          m.x1=p1[0];m.y1=p1[1];m.x2=p2[0];m.y2=p2[1];
          if(Array.isArray(o.mid)) m.mid=o.mid.map(function(q){
            return turn(q[0],q[1],d).concat(q.slice(2));});
          return;
        }
        if(!r) return;
        /* the drawn middle is where it turns about; the stored corner
           keeps its distance from that middle */
        var tl=anchorPos(o,o.w,o.h);
        var mxp=(r.l+r.r)/2,myp=(r.t+r.b)/2,nc=turn(mxp,myp,d);
        anchorSet(m,tl.x+nc[0]-mxp,tl.y+nc[1]-myp,o.w,o.h);
        var rot=(+o.rot||0)+d;
        rot=((rot%360)+360)%360; if(rot>180) rot-=360;
        rot=Math.round(rot*10)/10;
        if(rot) m.rot=rot; else delete m.rot;
      });
      renderAnnots(layer,s);paintSel(layer);
    }
    function mu(){
      if(moved) capsFollow(layer,s,caps);
      selFrameEnd(layer,s,moved);
    }
    dragHold(mm,mu,function(){selFrameBack(layer,s,st);});
  }
  /* A tool armed from the keyboard is put down from it: Enter on the
     tool's own button again drops one in the middle of the slide at its
     usual size, as PowerPoint inserts from the keyboard (the same as a
     click on the slide, startDraw). A mouse press on the armed button
     still puts the tool away. Lines need a drag, so they are not here. */
  var TOOL_MIDDLE={text:1,rect:1,table:1,code:1,runcode:1,html:1,cell:1};
  function toolPlaceMiddle(f){
    if(!f||!f.getAttribute||!TOOL_MIDDLE[tool]) return false;
    if(f.getAttribute('aria-pressed')!=='true') return false;
    var own=f.dataset.tool===tool
      ||(tool==='rect'&&f.classList.contains('shape-tile'))
      ||(tool==='text'&&f.classList.contains('tx-tile'));
    if(!own) return false;
    return toolPutDown();
  }
  /* the armed tool's object, in the middle of the slide: also where a word
     typed with a text tool in hand begins (the key then lands in the new
     box, which has the caret) */
  function toolPutDown(){
    var layer=stage.querySelector('.annot-layer'),s=pres.slides[cur];
    if(!layer||!s) return false;
    startDraw(layer,s,tool,toolSpot(layer,s),null);
    document.dispatchEvent(new MouseEvent('mouseup'));
    return true;
  }
  /* The middle of the slide, or the first room under what is there: a
     subtitle after a title goes below it, not over it. Empty panels and
     anything the size of the page are not in the way. */
  function toolSpot(layer,s){
    var txt=tool==='text',x=txt?40:50,y=45,up=txt?1:9,dn=txt?9:9;
    var st=txt&&typeof pendingStyle==='string'&&pendingStyle;
    /* a title or a subtitle has the slide's width, as it is centred */
    var wide=st==='title'||st==='subtitle';
    var bs=(s.annots||[]).map(function(a,i){
      return (a.k==='arrow'||(a.k==='cell'&&!a.ref)||a.hide)?null
        :annotRectPct(layer,s,i);
    }).filter(function(r){return r&&!(r.r-r.l>70&&r.b-r.t>70);});
    var l=wide?10:(txt?x:x-9),r=wide?90:(txt?x+20:x+9);
    for(var n=0;n<12;n++){
      var hit=bs.filter(function(b){
        return b.l<r&&b.r>l&&b.t<y+dn&&b.b>y-up;})[0];
      if(!hit) break;
      y=hit.b+up+1;
    }
    if(y>88) y=45;
    return wide?{x:10,y:y,w:80}:{x:x,y:y};
  }
  /* Where a new picture or chart goes: the middle of the slide, or the
     place nearest it that covers nothing, a little smaller if that is
     what it takes. Where there is no such place, the middle. */
  function roomSpot(w,h){
    var mid={x:Math.max(2,50-w/2),y:Math.max(2,50-h/2),w:w,h:h};
    var layer=stage.querySelector('.annot-layer'),s=pres.slides[cur];
    /* a logbook's page and a board have places of their own */
    if(!layer||!s||(pres&&pres.kind)) return mid;
    var bs=(s.annots||[]).map(function(a,i){
      return (a.k==='arrow'||(a.k==='cell'&&!a.ref)||a.hide)?null
        :annotRectPct(layer,s,i);
    }).filter(function(r){return r&&!(r.r-r.l>70&&r.b-r.t>70);});
    var best=null,far=1e9,cx=50,cy=50,w0=w,h0=h;
    function look(x,y){
      if(x<2||y<2||x+w>98||y+h>98) return;
      /* under what is there before over it */
      var up=cy-h/2-y;
      var d=(up>0?2:1)*Math.abs(up)+1.5*Math.abs(x+w/2-cx);
      if(d>=far||bs.some(function(b){
        return b.l<x+w+1&&b.r>x-1&&b.t<y+h+1&&b.b>y-1;})) return;
      far=d;best={x:x,y:y,w:w,h:h};
    }
    [1,0.85,0.7,0.55].forEach(function(k){
      if(best) return;
      w=w0*k;h=h0*k;
      for(var dx=0;dx<50;dx+=4) for(var dy=0;dy<50;dy+=1)
        [[1,1],[1,-1],[-1,1],[-1,-1]].forEach(function(g){
          look(cx-w/2+g[0]*dx,cy-h/2+g[1]*dy);});
    });
    return best||mid;
  }
  /* Where words put in at a set place go: there, or the clear place
     nearest the middle when something is there already. On a full slide,
     a step down from what has the place, so one is not hidden under the
     other. h is a guess at how tall the words will be. */
  function freeSpot(x,y,w,h){
    var layer=stage.querySelector('.annot-layer'),s=pres.slides[cur];
    var at={x:x,y:y};
    if(!layer||!s||(pres&&pres.kind)) return at;
    var bs=(s.annots||[]).map(function(a,i){
      return (a.k==='arrow'||(a.k==='cell'&&!a.ref)||a.hide||a.ph)?null
        :annotRectPct(layer,s,i);}).filter(Boolean);
    function taken(p){
      return bs.some(function(b){
        return b.l<p.x+w&&b.r>p.x&&b.t<p.y+h&&b.b>p.y;});
    }
    if(!taken(at)) return at;
    var r=roomSpot(w,h);
    if(r.w===w&&!taken(r)) return {x:r.x,y:r.y};
    while(at.y<80&&bs.some(function(b){
      return Math.abs(b.l-at.x)<1.5&&Math.abs(b.t-at.y)<1.5;}))
      at={x:at.x+2,y:at.y+4};
    return at;
  }
  /* that guess: lines of words in a box w wide */
  function wordsTall(t,w){
    return Math.min(70,4+4.5*String(t||'').split('\n').reduce(function(n,ln){
      return n+Math.max(1,Math.ceil(ln.length/(w*1.1)));},0));
  }
  function startDraw(layer,s,kind,p0,ev0){
    /* the eraser rubs out; it draws nothing */
    if(kind==='draw'&&penGet().b==='eraser'){penErase(layer,s,p0);return;}
    /* A line is an arrow with no head, so it keeps k:'arrow' and inherits
       endpoint dragging, attachment, routing, dashes, the Objects pane and
       the PowerPoint connector export. `nohead` is used rather than
       head:'none' because headEnd and both label functions read that
       field to say "Line" instead of "Arrow". It is drawn by dragging
       like the shapes, and it uses a theme-aware divider colour. */
    /* Nothing is stamped on a new object. Shapes, arrows, lines and
       drawings are born colourless and wear defaultLine: coral or the
       page's grey on a deck nobody recoloured, and the deck's Lines and
       edges colour once it has one. Stamping a colour at creation would
       stop later themes from reaching them. A colour picked from the
       swatches is still the object's own. */
    if(kind==='rect'&&typeof shapeUsed==='function')
      shapeUsed(pendingShape);   /* recently used shapes lead the gallery */
    var newIcon=kind==='rect'&&typeof lineIcon==='function'
      &&!!lineIcon(pendingShape);
    /* a bracket, a brace or an arc is a line: born with no fill */
    var newLine=kind==='rect'&&!!SHP_LINES[pendingShape];
    var a=(kind==='rect')
      ?{k:'rect',x:p0.x,y:p0.y,w:0,h:0,sw:SW_DEFAULT,
        shape:(pendingShape!=='rect'?pendingShape:undefined),
        /* a new ordinary shape is a solid theme shape, not an empty
           frame. Line icons stay lines. */
        color:newIcon?undefined:'@accent',
        fill:(newIcon||newLine)?undefined:1,
        fillc:(newIcon||newLine)?undefined:'@accent',
        /* an icon keeps its proportions when it is resized */
        lockar:newIcon?1:undefined}
      :(kind==='draw')
      ?penStroke({k:'draw',x:p0.x,y:p0.y,w:0,h:0,pts:[[0,0]]})
      :(kind==='cell')
      ?{k:'cell',x:p0.x,y:p0.y,w:0,h:0,ref:null}
      /* born EMPTY and already carrying its own id: the id is what every
         binding on the slide points at, so it has to exist from the
         first moment the box does */
      :(kind==='flip')
      ?{k:'flip',x:p0.x,y:p0.y,w:0,h:0,fid:flipId(),frames:[],at:0}
      :(kind==='text')
      /* colour comes from the page theme. Born empty and unboxed: no
         placeholder text and no background. A box left empty stays, its
         outline showing in the editor alone. */
      ?textBorn(p0)
      /* A table is rows of plain strings plus a handful of switches. It is
         not HTML, because every export already knows how to walk rows of
         strings. The header row is a flag rather than a separate field, so
         turning it on or off never moves a cell of data. */
      :(kind==='table')
      ?{k:'table',x:p0.x,y:p0.y,w:0,h:0,size:bornSize('small',2.2),thead:1,grid:1,
        sw:1,rows:[['','',''],['','',''],['','','']]}
      /* A code box is placed like a table: where you click, or as wide as
         you drag. It has no height of its own (autoTall). */
      :(kind==='code')
      ?(function(){var c=cbMake('',cbRecent(CB_LANG_KEY)||'python');
        c.x=p0.x;c.y=p0.y;return c;})()
      /* Runnable code is a code box that runs (`run`), in Python or
         JavaScript (whichever was run last), placed the same way. */
      :(kind==='runcode')
      ?(function(){var c=cbMakeRun('');c.x=p0.x;c.y=p0.y;return c;})()
      /* An HTML box is placed the same way, where you click or as big as
         you drag. It keeps the size it is given in both directions (its
         HTML is laid out inside it), so the drag sets its height as well
         as its width. */
      :(kind==='html')
      ?{k:'html',x:p0.x,y:p0.y,w:0,h:0,html:''}
      :(kind==='line')
      ?{k:'arrow',x1:p0.x,y1:p0.y,x2:p0.x,y2:p0.y,nohead:1,sw:SW_DEFAULT}
      :{k:'arrow',x1:p0.x,y1:p0.y,x2:p0.x,y2:p0.y,sw:SW_DEFAULT};
    var boxed=(a.k==='rect'||a.k==='cell'||a.k==='text'
      ||a.k==='table'||a.k==='flip'||a.k==='code'||a.k==='html');
    /* a code box is born with its usual width; it starts at none, so a
       click is still judged a click below, and gets that width back */
    var codeW=a.k==='code'?a.w:0;
    if(a.k==='code'){a.w=0;a.h=0;}
    /* an icon is drawn square, as PowerPoint inserts one */
    var square=(a.k==='rect'&&!!a.lockar);
    s.annots=s.annots||[];
    /* a line started on another's end starts joined to it */
    var startQ=(a.k==='arrow')?lineEndNear(layer,s,-1,p0.x,p0.y):null;
    if(startQ){a.x1=a.x2=startQ.x;a.y1=a.y2=startQ.y;
      a.c1={i:startQ.i,end:startQ.end};}
    /* ...and one started on a shape or a text box is tied to it */
    else if(a.k==='arrow'&&!(ev0&&ev0.altKey)){
      var tie0=lineTieAt(layer,s,-1,p0.x,p0.y);
      if(tie0>=0) a.c1={i:tie0};
    }
    var endQ=null;
    s.annots.push(a);
    var idx=s.annots.length-1;
    /* the raw trail, in page percentages, for a freehand stroke */
    var raw=(kind==='draw')?[[p0.x,p0.y]]:null;
    /* and a stylus's pressure at each of its points */
    var prs=raw?[penPressNow()]:null;
    /* Fold the trail into a box plus 0..1 points. A stroke drawn dead
       straight has no extent on one axis, which would divide by zero and
       leave a box too thin to grab, so each axis gets a floor and the
       points centre themselves in it. */
    function foldTrail(){
      var xs=raw.map(function(q){return q[0];});
      var ys=raw.map(function(q){return q[1];});
      var x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs);
      var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
      var w=x1-x0,h=y1-y0,MIN=1.5;
      if(w<MIN){x0-=(MIN-w)/2;w=MIN;}
      if(h<MIN){y0-=(MIN-h)/2;h=MIN;}
      a.x=x0;a.y=y0;a.w=w;a.h=h;
      a.pts=raw.map(function(q){
        return [(q[0]-x0)/w,(q[1]-y0)/h];});
    }
    function mm(ev){
      var p=pctPoint(layer,ev);
      if(raw){
        /* thin the trail: a mousemove every pixel would store thousands
           of points into the document and the undo stack */
        var last=raw[raw.length-1];
        if(Math.abs(p.x-last[0])+Math.abs(p.y-last[1])>=0.35){
          raw.push([p.x,p.y]);prs.push(penPressNow());}
        foldTrail();
      } else if(square){
        /* square on the screen, so the side is the longer drag in
           pixels, turned back into each axis's own percentage */
        var lq=layer.getBoundingClientRect();
        var dxp=(p.x-p0.x)/100*lq.width,dyp=(p.y-p0.y)/100*lq.height;
        var side=Math.max(Math.abs(dxp),Math.abs(dyp));
        a.w=lq.width?side/lq.width*100:0;a.h=lq.height?side/lq.height*100:0;
        a.x=dxp<0?p0.x-a.w:p0.x;a.y=dyp<0?p0.y-a.h:p0.y;
      } else if(boxed){
        a.x=Math.min(p0.x,p.x);a.y=Math.min(p0.y,p.y);
        a.w=Math.abs(p.x-p0.x);a.h=Math.abs(p.y-p0.y);
      } else {
        /* a line is drawn the way its end is dragged */
        endQ=lineEndAt(layer,s,idx,a,'2',ev);
        a.x2=endQ.x;a.y2=endQ.y;
        /* drawn tied while it is over a shape, so its end shows where it
           will meet that shape */
        if(endQ.tie!=null) a.c2={i:endQ.tie}; else delete a.c2;
        if(endQ.join) drawSnapGuides(layer,endQ.x,endQ.y);
        else clearSnapGuides(layer);
      }
      renderAnnots(layer,s);
    }
    /* Escape: nothing was drawn. The pen stays in hand for the next stroke,
       any other tool is put down. */
    function back(){
      var at=s.annots.indexOf(a);
      if(at>=0) s.annots.splice(at,1);
      if(!raw) setTool('select');
      dragUndone(layer,s);
    }
    function mu(){
      /* smoothed as it is kept, along with its pressure */
      if(raw&&raw.length>2){
        var pk=penGet();
        if(pk.sm>0){
          raw=penSmooth(raw,pk.sm*2);
          prs=penSmoothN(prs,pk.sm*2);
        }
        foldTrail();
        var pw=penPressures(prs);
        if(pw) a.pw=pw; else delete a.pw;
      }
      if(a.k==='arrow'){
        clearSnapGuides(layer);
        if(endQ) lineEndLet(layer,s,idx,a,'2',endQ);
        /* a line drawn from inside a shape to another place inside it is
           a mark on that shape, not a link from it (lineTieAt) */
        if(a.c1&&a.c1.end==null){
          var r1=annotRectPct(layer,s,a.c1.i);
          if(!r1||(a.x2>=r1.l&&a.x2<=r1.r&&a.y2>=r1.t&&a.y2<=r1.b)
             ||(a.c2&&a.c2.end==null&&a.c2.i===a.c1.i)) delete a.c1;
        }
      }
      /* the item about to be selected is one you just drew, so the tab
         must not follow the selection this time — otherwise placing five
         shapes in a row throws you off Insert after every one */
      justDrew=true;
      /* A click is under 4 screen pixels of travel, the usual click-or-drag
         line, so a small dot drawn on purpose is not discarded as a stray
         click. */
      var lr=layer.getBoundingClientRect();
      var cx=lr.width?400/lr.width:1.5,cy=lr.height?400/lr.height:1.5;
      var tiny=raw?(raw.length<3)
        :boxed?(a.w<cx&&a.h<cy)
        :(Math.abs(a.x2-a.x1)<cx&&Math.abs(a.y2-a.y1)<cy);
      /* A click is still a click. Dragging sets the size; clicking asks
         for the usual size, which is quicker when the size does not
         matter yet. A line or arrow with no drag is still discarded,
         because there is no sensible default length or way for one. */
      if(tiny&&a.k==='draw'){
        s.annots.splice(idx,1);      /* a stray click is not a drawing */
      } else if(tiny&&a.k==='table'){
        a.x=pageKeep(p0.x,0,54);a.y=pageKeep(p0.y,0,72);a.w=44;a.h=24;
      } else if(tiny&&a.k==='code'){
        /* a click: the usual width, starting where you clicked, kept on
           the page */
        a.w=codeW;a.x=pageKeep(p0.x,2,98-a.w);a.y=p0.y;
        delete a.h;
      } else if(a.k==='code'){
        a.w=Math.max(a.w,12);delete a.h;   /* the drag gave its width */
      } else if(tiny&&a.k==='html'){
        /* a click: the usual size, from where you clicked, kept on the
           page */
        a.w=HB_W;a.h=HB_H+5;
        a.x=pageKeep(p0.x,2,98-a.w);
        a.y=pageKeep(p0.y,2,98-a.h);
      } else if(a.k==='html'){
        a.w=Math.max(a.w,10);a.h=Math.max(a.h,6);   /* the drag's size */
      } else if(tiny&&a.k==='cell'){
        a.x=pageKeep(p0.x,0,64);a.y=pageKeep(p0.y,0,64);a.w=34;a.h=30;
      } else if(tiny&&a.k==='text'){
        delete a.w;delete a.h;          /* auto-size to its own words */
        if(p0.w) a.w=p0.w;
      } else if(tiny&&a.k==='rect'){
        /* a shape or an icon has a usual size, as in PowerPoint: a click
           drops one, square, a seventh of the slide tall, centred where
           you clicked */
        a.h=14;a.w=lr.width?a.h*lr.height/lr.width:a.h;
        a.x=pageKeep(p0.x-a.w/2,0,100-a.w);
        a.y=pageKeep(p0.y-a.h/2,0,100-a.h);
      } else if(tiny) s.annots.splice(idx,1);
      /* Freehand stays on for the next stroke until Esc, so writing a
         word by hand does not need a trip to the ribbon for each
         letter. */
      var keep=(a.k==='draw');
      if(keep&&!tiny) penSession.push(a);   /* kept for Join strokes */
      markDirty();
      if(!keep) setTool('select');
      /* A shape put down from the Shapes shelf closes the shelf, as
         PowerPoint's gallery shuts after a pick. Kept, the wish would
         reopen it on every deselect and move the slide each time. */
      var shG=rbnShelfFor||rbnShelfWant;
      if(a.k==='rect'&&shG&&shG.classList.contains('rbn-shapes')){
        if(rbnShelfFor===shG){rbnShelfDismiss();rbnShelfRefit();}
        else rbnShelfWant=null;
      }
      renderAnnots(layer,s);
      if(!keep&&(!tiny||boxed)){
        selectAnnot(layer,idx);
        if(a.k==='text') focusText(layer,idx);
        if(a.k==='table') tableTypeIn(layer,idx);
        /* ...and a code box opens ready to type, as a text box does */
        if(a.k==='code'){
          codeEditOpen(layer,idx);
          toast(cbExe(a)
            ?(cbLangName(a.lang)+' code box: Shift+Enter runs it')
            :(cbLangName(a.lang)+' code box: language and colours are on the Code tab'));
        }
        /* ...and an HTML box opens its source */
        if(a.k==='html'){
          hbEditOpen(layer,idx);
          toast('Type HTML, then press Esc to show it');
        }
        /* The tile says "From notebook", so the frame goes there. With a
           notebook open the picker opens at once; Escape or Cancel returns
           to the frame, whose caption still offers the other sources (a
           picture, the clipboard, a link). */
        if(a.k==='cell'&&!a.ref&&APP.order&&APP.order.length
           &&typeof startPick==='function')
          setTimeout(function(){startPick(idx);},0);
      }
    }
    dragHold(mm,mu,back);
  }
  /* put the caret in a fresh text box with its placeholder selected, so
     the first thing you type replaces "Text" */
  function focusText(layer,idx){
    var tx=layer.querySelector('.an-item[data-idx="'+idx+'"] .an-tx');
    if(!tx) return;
    if(tx._beginEdit) tx._beginEdit();   /* make it editable first */
    tx.focus({preventScroll:true});      /* keep the view in place */
    try{
      var rng=document.createRange();
      rng.selectNodeContents(tx);
      var sl=window.getSelection();
      sl.removeAllRanges();sl.addRange(rng);
    }catch(e){}
  }
  function distToSeg(px,py,x1,y1,x2,y2){
    var dx=x2-x1,dy=y2-y1;
    var L2=dx*dx+dy*dy;
    var u=L2?((px-x1)*dx+(py-y1)*dy)/L2:0;
    u=Math.max(0,Math.min(1,u));
    return Math.hypot(px-(x1+u*dx),py-(y1+u*dy));
  }
  /* Where a line's end goes. Ctrl (or Shift, as in PowerPoint) turns the
     line about its other end to the nearest 45 degrees, measured in
     millimetres because a page's percentages are not square. Otherwise
     an end within a few pixels of another line's end lands on it and,
     when released there, stays joined to it. Alt, as on every other
     drag, leaves it exactly where the pointer is. */
  var LINE_JOIN_PX=10;
  function lineSnap45(x0,y0,x,y){
    var pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    var dx=(x-x0)/100*W,dy=(y-y0)/100*H,L=Math.sqrt(dx*dx+dy*dy);
    if(!L) return {x:x,y:y};
    var q=Math.PI/4,t=Math.round(Math.atan2(dy,dx)/q)*q;
    return {x:x0+Math.round(Math.cos(t)*1e9)/1e9*L/W*100,
            y:y0+Math.round(Math.sin(t)*1e9)/1e9*L/H*100};
  }
  function lineEndNear(layer,s,skip,x,y){
    var r=layer.getBoundingClientRect(),best=null,bd=LINE_JOIN_PX;
    (s.annots||[]).forEach(function(b,i){
      if(i===skip||!b||b.k!=='arrow'||b.hide) return;
      var e=arrowEnds(layer,s,b,i);
      ['1','2'].forEach(function(w){
        var d=Math.sqrt(Math.pow((e['x'+w]-x)/100*r.width,2)
          +Math.pow((e['y'+w]-y)/100*r.height,2));
        if(d<bd){bd=d;best={i:i,end:w,x:e['x'+w],y:e['y'+w]};}
      });
    });
    return best;
  }
  /* the point this end turns about: its neighbour along the line */
  function lineFar(a,ep){
    var m=arrowMids(a);
    if(m.length){
      var q=(ep==='1')?m[0]:m[m.length-1];
      return {x:q[0],y:q[1]};
    }
    return ep==='1'?{x:a.x2,y:a.y2}:{x:a.x1,y:a.y1};
  }
  function lineEndAt(layer,s,idx,a,ep,ev){
    var p=pctPoint(layer,ev);
    if(ev.ctrlKey||ev.metaKey||ev.shiftKey){
      var f=lineFar(a,ep);
      return lineSnap45(f.x,f.y,p.x,p.y);
    }
    var n=ev.altKey?null:lineEndNear(layer,s,idx,p.x,p.y);
    if(n) return {x:n.x,y:n.y,join:n};
    var oe=ep==='1'?'2':'1';
    var ti=ev.altKey?-1:lineTieAt(layer,s,idx,p.x,p.y,a['x'+oe],a['y'+oe]);
    /* never to the item the other end is tied to: a line from a box to
       itself has nowhere to go */
    var oc=a['c'+oe];
    if(ti>=0&&!(oc&&oc.end==null&&oc.i===ti)) return {x:p.x,y:p.y,tie:ti};
    return {x:p.x,y:p.y};
  }
  /* The shape or text box under a line's end. The end ties to it
     (a.c1/a.c2 = {i}, 10 arrowEnds) and follows it from then on, as a
     diagram's arrows do; Alt leaves it free. Not a picture or a figure:
     an arrow drawn into one points at a place in it, and rides with it as
     it is (35 tips). The topmost wins. Nor one that holds the line's
     other end (ox,oy) as well, as a panel does an arrow drawn on it, or
     one that is locked in place, which a background is. */
  function lineTieAt(layer,s,skip,x,y,ox,oy){
    var an=s.annots||[];
    function inR(r,px,py){
      return px>=r.l&&px<=r.r&&py>=r.t&&py<=r.b;}
    for(var i=an.length-1;i>=0;i--){
      var t=an[i];
      if(i===skip||!t||t.hide||(t.k!=='rect'&&t.k!=='text')) continue;
      var r=annotRectPct(layer,s,i);
      if(!r||!inR(r,x,y)) continue;
      if(pinned(t)||(ox!=null&&inR(r,ox,oy))) return -1;
      return i;
    }
    return -1;
  }
  /* let go: joined, unless that end is joined to this line already,
     which would be a ring with nothing to stand on */
  function lineEndLet(layer,s,idx,a,ep,q){
    delete a['c'+ep];
    if(q&&q.tie!=null){a['c'+ep]={i:q.tie};return;}
    var n=q&&q.join; if(!n) return;
    var t=(s.annots||[])[n.i],back=t&&t['c'+n.end];
    if(back&&back.i===idx) return;
    a['c'+ep]={i:n.i,end:n.end};
  }
  function startEndpoint(layer,s,idx,ep,ev0){
    ev0.preventDefault();
    var a=(s.annots||[])[idx];
    if(!a||a.k!=='arrow'||pinned(a)) return;
    var q=null,was=deep(a);
    function mm(ev){
      /* a held end is the pointer's, until it is let go; the other is
         where it is drawn */
      delete a['c'+ep];
      lineSettle(s,a);
      q=lineEndAt(layer,s,idx,a,ep,ev);
      a['x'+ep]=q.x;a['y'+ep]=q.y;
      if(q.tie!=null) a['c'+ep]={i:q.tie};
      renderAnnots(layer,s);selectAnnot(layer,idx);
      if(q.join) drawSnapGuides(layer,q.x,q.y);
      else clearSnapGuides(layer);
    }
    function mu(){
      clearSnapGuides(layer);
      if(!q) return;
      lineEndLet(layer,s,idx,a,ep,q);
      markDirty();
    }
    dragHold(mm,mu,function(){
      if(q){dragPut(a,was);dragUndone(layer,s);}});
  }
  /* drag one corner. Deliberately the same snapping every other drag
     gets, so a corner lines up with the things around it. */
  function startMidPoint(layer,s,idx,mi,ev0,was){
    ev0.preventDefault();ev0.stopPropagation();
    var a=annotByIdx(s,idx),went=!!was;
    if(!a||!Array.isArray(a.mid)||!a.mid[mi]) return;
    was=was||deep(a);
    var thr=snapThr(layer);
    var targets=snapTargets(layer,s,[idx]);
    function mm(ev){
      var p=pctPoint(layer,ev);
      var x=p.x,y=p.y,sx=null,sy=null;
      if(!ev.altKey){
        var bx=bestSnap(targets.xs,[x],thr.x);
        if(bx){x+=bx.d;sx=bx.at;}
        var by=bestSnap(targets.ys,[y],thr.y);
        if(by){y+=by.d;sy=by.at;}
      }
      a.mid[mi]=[x,y];went=true;
      renderAnnots(layer,s);selectAnnot(layer,idx);
      drawSnapGuides(layer,sx,sy);
    }
    function mu(){
      clearSnapGuides(layer);
      if(went) markDirty();
    }
    dragHold(mm,mu,function(){
      if(went){dragPut(a,was);dragUndone(layer,s);}});
  }
  function arrowAt(layer,s,ev){
    if(!s.annots) return -1;
    var r=layer.getBoundingClientRect();
    var px=ev.clientX-r.left,py=ev.clientY-r.top;
    var best=-1,bestD=12;
    s.annots.forEach(function(a,i){
      if(a.k!=='arrow'||lockedAll(a)||a.hide) return;
      /* Hit-test the line as drawn, not the chord between its ends: the
         straight x1,y1 -> x2,y2 finds a curved or bent arrow where it is
         not drawn and misses it where it is. The rendered grab path has
         the real shape and a width that is its tolerance. A later arrow
         (drawn on top) wins a tie. */
      var hp=layer.querySelector('.an-arrow-hit[data-idx="'+i+'"]');
      if(hp&&typeof hp.isPointInStroke==='function'&&window.DOMPoint){
        var inS=null;
        try{inS=hp.isPointInStroke(new DOMPoint(px,py));}catch(e){}
        if(inS!==null){if(inS){best=i;bestD=0;}return;}
      }
      var d=distToSeg(px,py,
        a.x1/100*r.width,a.y1/100*r.height,
        a.x2/100*r.width,a.y2/100*r.height);
      if(d<bestD){bestD=d;best=i;}
    });
    return best;
  }
  /* ---- Clicking again to reach what is underneath ----
     When a picture sits over a shape, or a box over a background panel,
     the top one takes every click. A separate click on what is already
     selected (not the start of a drag, not the second half of a
     double-click, which types) selects the next object down at that
     point, the next click the one below that, and round to the top again.
     A group you have not stepped into counts as one object. The action
     waits out a double-click's second press, and any press on an object
     in the meantime cancels it. */
  var ctTimer=0,ctHinted=false,ctLast=null;
  function clickThroughArm(layer,idx,ev0){
    if(ev0.button!==0||ev0.detail>1) return;
    var x0=ev0.clientX,y0=ev0.clientY;
    function up(ev){
      document.removeEventListener('mouseup',up,true);
      if(Math.abs(ev.clientX-x0)>3||Math.abs(ev.clientY-y0)>3) return;
      ctTimer=setTimeout(function(){
        ctTimer=0;clickThroughNext(layer,idx,x0,y0);},300);
    }
    document.addEventListener('mouseup',up,true);
  }
  /* The box's own editor, found again after mouseup: a move of a pixel
     re-renders the layer and the element pressed is gone. */
  function textEditorIn(item){
    if(!item) return null;
    if(item._beginEdit) return item;
    var all=item.querySelectorAll('*');
    for(var i=0;i<all.length;i++) if(all[i]._beginEdit) return all[i];
    return null;
  }
  function textClickArm(layer,s,idx,item,ev0){
    /* Detail 2 is the second press of a double-click. If the first press
       selected this box, it must still enter the editor so the browser can
       apply its normal word selection on the following dblclick event. */
    if(ev0.button!==0||ev0.detail>2||ev0.altKey) return false;
    if(item.classList.contains('an-editing')) return false;
    if(!(selSet.length===1&&selSet[0]===idx)) return false;
    var a=(typeof idx==='number')?(s.annots||[])[idx]:null;
    if(typeof idx==='number'){
      if(!a||a.k!=='text'||a.bib||a.arc) return false;
      if(a.note) return false;   /* a double-click opens the note */
      if(typeof isMaths==='function'&&isMaths(a)) return false;
    }
    if(!textEditorIn(item)) return false;
    var x0=ev0.clientX,y0=ev0.clientY;
    function up(ev){
      document.removeEventListener('mouseup',up,true);
      if(Math.abs(ev.clientX-x0)>3||Math.abs(ev.clientY-y0)>3) return;
      /* after the move's own mouseup, which may have drawn the box anew */
      setTimeout(function(){
        if(mode!=='edit'||tool!=='select'||selAnnot!==idx) return;
        var it=layer.querySelector('.an-item[data-idx="'+idx+'"]');
        var tx=textEditorIn(it);
        if(!tx||tx.isContentEditable) return;
        tx._beginEdit();
        try{
          var r=document.caretRangeFromPoint
            ?document.caretRangeFromPoint(x0,y0):null;
          if(r&&tx.contains(r.startContainer)){
            var sel=window.getSelection();
            sel.removeAllRanges();sel.addRange(r);
          }
        }catch(err){}
      },0);
    }
    document.addEventListener('mouseup',up,true);
    return true;
  }
  function clickThroughNext(layer,idx,x,y){
    var s=pres.slides[cur];
    if(!s||mode!=='edit'||!layer||!document.body.contains(layer)) return;
    if(selSet.indexOf(idx)<0) return;       /* the selection moved on */
    function unit(i){
      return 'i:'+i;
    }
    var units=[],seen={};
    (document.elementsFromPoint?document.elementsFromPoint(x,y):[])
      .forEach(function(e){
        var it=e.closest&&e.closest('.an-item');
        if(!it||!layer.contains(it)) return;
        /* a logbook's running text is the page, not an object to click
           down to under a picture */
        if(it.classList.contains('lb-body')) return;
        var raw=it.getAttribute('data-idx'); if(raw==null) return;
        var i=(raw==='t'||raw==='s')?raw:+raw;
        var k=unit(i); if(seen[k]) return;
        seen[k]=1;units.push(i);
      });
    if(units.length<2) return;
    var at=-1,mine=unit(idx);
    units.forEach(function(u,k){if(unit(u)===mine) at=k;});
    var next=units[(at+1)%units.length];
    if(unit(next)===mine) return;
    selectAnnot(layer,next,false);
    ctLast={x:x,y:y,idx:next};
    if(!ctHinted){
      ctHinted=true;
      toast('Selected the object underneath. Click again for the one below '
        +'it',5000);
    }
  }
  /* ---- Touch and pen ----
     Every canvas gesture (select, move, resize, rotate, draw, an arrow's
     ends, the drag box) is written against mouse events: mousedown on the
     layer, then mousemove and mouseup on the document. A pen sends those
     only sometimes and a finger drag never does (the browser scrolls
     instead). So a finger or pen on the editing canvas is translated:
     pointerdown becomes a mousedown on what was touched, each pointermove
     a mousemove on what is under it, pointerup the mouseup, and
     preventDefault on pointerdown stops the browser adding its own
     copies. A second finger is ignored while the first is down. Two taps
     in the same place are a double-click (which starts typing in a box),
     and a touch held still is the right-click menu. While presenting, a
     horizontal swipe is the next or previous step. pointerType 'mouse' is
     never bridged. */
  var touchId=null;
  function touchFire(target,type,src,buttons){
    if(!target||!target.dispatchEvent) return;
    target.dispatchEvent(new MouseEvent(type,{bubbles:true,cancelable:true,
      view:window,clientX:src.clientX,clientY:src.clientY,
      screenX:src.screenX,screenY:src.screenY,button:0,
      buttons:buttons,shiftKey:!!src.shiftKey,ctrlKey:!!src.ctrlKey,
      altKey:!!src.altKey,metaKey:!!src.metaKey,
      detail:type==='dblclick'?2:1}));
  }
  function touchBoot(){
    if(!stage||typeof PointerEvent!=='function') return;
    var lastTap=null,holdT=0;
    stage.addEventListener('pointerdown',function(e){
      if(e.pointerType==='mouse'||!e.isPrimary) return;
      if(mode==='view'){touchSwipe(e);return;}
      if(mode!=='edit') return;
      var t=e.target;
      if(!t||!t.closest||!t.closest('.annot-layer')) return;
      /* typing in a box: the caret is the browser's to place */
      if(t.closest('[contenteditable="true"]')) return;
      if(touchId!==null) return;
      touchId=e.pointerId;
      e.preventDefault();
      var x0=e.clientX,y0=e.clientY,moved=false;
      touchFire(t,'mousedown',e,1);
      /* held still for 600 ms: the right-click menu */
      clearTimeout(holdT);
      holdT=setTimeout(function(){
        if(moved||touchId===null) return;
        var tg=document.elementFromPoint(x0,y0)||t;
        touchFire(document,'mouseup',{clientX:x0,clientY:y0,
          screenX:e.screenX,screenY:e.screenY},0);
        tg.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
          cancelable:true,view:window,clientX:x0,clientY:y0,button:2}));
        end();
        touchHeld();
      },600);
      function mv(ev){
        if(ev.pointerId!==touchId) return;
        ev.preventDefault();
        if(Math.abs(ev.clientX-x0)>4||Math.abs(ev.clientY-y0)>4){
          moved=true;clearTimeout(holdT);}
        var tg=document.elementFromPoint(ev.clientX,ev.clientY)||document;
        touchFire(tg,'mousemove',ev,1);
      }
      function up(ev){
        if(ev.pointerId!==touchId) return;
        clearTimeout(holdT);
        touchFire(document,'mouseup',ev,0);
        end();
        if(ev.type==='pointercancel') return;
        /* two taps in one place are a double-click */
        var now=Date.now();
        if(!moved&&lastTap&&now-lastTap.t<400
           &&Math.abs(ev.clientX-lastTap.x)<24
           &&Math.abs(ev.clientY-lastTap.y)<24){
          var tg=document.elementFromPoint(ev.clientX,ev.clientY)||t;
          touchFire(tg,'dblclick',ev,0);
          lastTap=null;
        } else lastTap=moved?null:{t:now,x:ev.clientX,y:ev.clientY};
      }
      function end(){
        touchId=null;
        document.removeEventListener('pointermove',mv,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
      }
      document.addEventListener('pointermove',mv,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    });
  }
  /* the finger lifting after a hold sends a click of its own, which would
     shut the menu the hold opened */
  function touchHeld(){
    function eat(ev){ev.preventDefault();ev.stopImmediatePropagation();off();}
    function off(){window.removeEventListener('click',eat,true);}
    function up(){
      document.removeEventListener('pointerup',up,true);
      document.removeEventListener('pointercancel',up,true);
      setTimeout(off,300);
    }
    window.addEventListener('click',eat,true);
    document.addEventListener('pointerup',up,true);
    document.addEventListener('pointercancel',up,true);
  }
  /* presenting: a quick sideways swipe is the next or the last step */
  function touchSwipe(e){
    if(e.pointerType!=='touch') return;
    var x0=e.clientX,y0=e.clientY,t0=Date.now();
    function up(ev){
      document.removeEventListener('pointerup',up,true);
      if(ev.pointerId!==e.pointerId||mode!=='view') return;
      var dx=ev.clientX-x0,dy=ev.clientY-y0;
      if(Date.now()-t0>700||Math.abs(dx)<60||Math.abs(dx)<Math.abs(dy)*1.5)
        return;
      if(dx<0) advance(); else backStep();
    }
    document.addEventListener('pointerup',up,true);
  }
  /* ---- Marquee: drag a box on empty canvas to select what it encloses ----
     It starts in the canvas around the page too, scrolls a zoomed canvas
     at its edge, and selects only objects wholly inside it. Hold Shift or
     Ctrl to add to the selection. A drag under the threshold is just a
     click. */
  var MARQUEE_PX=4;
  function startMarquee(layer,s,ev0){
    /* Marquee presses must call preventDefault, like the other drag
       starters (startMove, startResize, startRotate, startEndpoint,
       startMidPoint). The handler's own ev.preventDefault comes after the
       select-tool block, so without it the browser starts a native text
       selection that drags across every text box, table and notebook card
       the band crosses. preventDefault also stops the browser moving
       focus, and an on-canvas edit commits on blur (see editableText), so
       the caret is blurred deliberately first. */
    var ae=document.activeElement;
    if(ae&&ae.isContentEditable&&layer.contains(ae)) ae.blur();
    ev0.preventDefault();
    var add=ev0.shiftKey||ev0.ctrlKey||ev0.metaKey;
    /* Hold Alt to sweep up fully locked items too. A lock means "not by
       accident", and the Objects pane would otherwise be the only way back
       to a locked background frame. Shift and Ctrl add to the selection,
       so Alt is used. Position-locked items are selected and restyled like
       any other; they just do not move. */
    var takeLocked=ev0.altKey;
    if(!add) leaveGroup(null);
    var base=add?selSet.filter(function(i){return typeof i==='number';}):[];
    /* The band starts where the press was, including off the slide. Both
       corners are the pointer's own, not pinned to the page (pctPoint),
       so the band can go round anything that touches the edge or hangs
       over it (a picture bled to the edge, an object parked beside the
       slide). An object is taken only when the band is all the way round
       it. */
    var p0=pctPointFree(layer,ev0);
    var band=null,moved=false,lastEv=null,scrollX=0,scrollY=0,scrollFrame=0;
    /* nothing moves while the band is drawn: each box is measured once */
    var boxes=null;
    function selectAt(ev){
      /* A mouseup outside the window never arrives. If the button is
         released over the browser chrome or off-screen, `mu` would not run
         and the band would keep growing with the button up, rewriting
         selSet on every move until the next click fired the stale `mu`.
         ev.buttons is 0 once nothing is held, which tells a live drag from
         a dead one. `mu` is a hoisted declaration, so calling it from here
         is fine. */
      var p=pctPointFree(layer,ev);
      if(!moved){
        var dx=Math.abs(p.x-p0.x)*layer.clientWidth/100;
        var dy=Math.abs(p.y-p0.y)*layer.clientHeight/100;
        if(dx<MARQUEE_PX&&dy<MARQUEE_PX) return;
        moved=true;
        band=document.createElement('div');
        band.className='an-marquee';
        layer.appendChild(band);
      }
      var l=Math.min(p0.x,p.x),t=Math.min(p0.y,p.y);
      var r=Math.max(p0.x,p.x),b=Math.max(p0.y,p.y);
      band.style.left=l+'%';band.style.top=t+'%';
      band.style.width=(r-l)+'%';band.style.height=(b-t)+'%';
      var hit=base.slice();
      if(!boxes) boxes=(s.annots||[]).map(function(a,i){
        return a&&!a.hide?annotRectPct(layer,s,i):null;});
      (s.annots||[]).forEach(function(a,i){
        /* hidden items are never on the table; fully locked ones are on
           it only when Alt asked for them */
        if(!a||a.hide) return;
        if(lockedAll(a)&&!takeLocked) return;
        var q=boxes[i]; if(!q) return;
        if(q.l<l||q.r>r||q.t<t||q.b>b) return;
        groupMembers(s,i).forEach(function(j){
          if(hit.indexOf(j)<0) hit.push(j);});
      });
      selSet=hit;
      selAnnot=hit.length?hit[hit.length-1]:null;
      paintSel(layer);
    }
    function scrollTick(){
      scrollFrame=0;
      if(!moved||(!scrollX&&!scrollY)||!lastEv) return;
      stage.scrollBy(scrollX,scrollY);
      selectAt(lastEv);
      scrollFrame=requestAnimationFrame(scrollTick);
    }
    function mm(ev){
      if(!ev.buttons){mu();return;}
      lastEv=ev;selectAt(ev);
      if(!moved) return;
      var sr=stage.getBoundingClientRect(),edge=32;
      scrollX=ev.clientX<sr.left+edge?-18:ev.clientX>sr.right-edge?18:0;
      scrollY=ev.clientY<sr.top+edge?-18:ev.clientY>sr.bottom-edge?18:0;
      if((scrollX||scrollY)&&!scrollFrame)
        scrollFrame=requestAnimationFrame(scrollTick);
    }
    /* Escape: what was selected when it began */
    function back(){
      if(scrollFrame) cancelAnimationFrame(scrollFrame);
      if(band) band.remove();
      if(base.length) selectMany(layer,base); else selectAnnot(layer,null);
    }
    function mu(){
      off();
      if(scrollFrame) cancelAnimationFrame(scrollFrame);
      if(band) band.remove();
      if(!moved){
        /* a plain click on empty canvas: clear, unless you were adding */
        if(!add) selectAnnot(layer,null);
        return;
      }
      /* commit through the normal path so the ribbon and the Layers
         pane follow */
      lastSelSig='';
      showFmt();renderSelPane();
    }
    var off=dragHold(mm,mu,back);
  }
  /* Empty means decorative, and the prompt says so, so that "skipped" and
     "carries nothing" do not look the same. Cancel changes nothing, which
     is what Escape means here. */
  /* The prompt takes a URL or a slide number. A slide number is resolved
     to that slide's `sid` here, once, while the number still means what
     the author meant, so the stored link survives later reorders. */
  /* Where a typed link goes, with one reading for an object and for
     words. A slide's number is a jump held by sid; anything else must be
     an address mdHref allows, and a bare www.example.org or
     example.org/page is taken to mean https, as PowerPoint does. Returns
     null for empty (remove the link) and {err} for something unusable. */
  function linkTarget(got){
    got=String(got||'').trim();
    if(!got) return null;
    var n=got.match(/^(?:(?:slide|page)\s*)?(\d+)$/i);
    if(n){
      var idx=slideAtNumber(+n[1]);
      if(idx<0)
        return {err:'There is no '+(isLogbook()?'page ':'slide ')+n[1]};
      ensureSids();
      return {to:'slide',sid:pres.slides[idx].sid};
    }
    if(/^[^\s@\/:]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+$/i.test(got)) got='mailto:'+got;
    else if(/^(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:[\/?#]\S*)?$/i.test(got))
      got='https://'+got;
    var h=mdHref(got);
    if(!h||h.charAt(0)==='#')
      return {err:'Type a web address, an email address or a '
        +(isLogbook()?'page':'slide')+' number'};
    return {to:'url',href:h};
  }
  /* a linked slide as the question shows it: empty when it is gone */
  function linkSlideSay(sid){
    var i=linkSlideIdx(sid);
    return i<0?'':(isLogbook()?'page ':'slide ')+slideNo(i);
  }
  /* the link question's answer, refused while the question is still up */
  function linkCheck(v){var t=linkTarget(v);return (t&&t.err)||'';}
  var LINK_LABEL='A link (https://\u2026 or mailto:\u2026), or a slide\u2019s '
    +'number, like 7';
  /* `i` is an item's index, or 't' / 's' for a title slide's two lines,
     which carry a link the same way (applyCommon marks them) */
  function setObjLink(i){
    var a=annotByIdx(pres.slides[cur],i); if(!a) return;
    /* a link that runs a script is shown as nothing to edit here: typing
       an address or a slide replaces it, empty removes it */
    var was=a.link?(a.link.to==='url'?a.link.href
      :a.link.to==='slide'?linkSlideSay(a.link.sid):''):'';
    askText({title:'Link this object',
      label:isLogbook()?LINK_LABEL.replace('a slide\u2019s number','a page number')
        :LINK_LABEL,value:was,placeholder:'https://\u2026 or 7',
      check:linkCheck,
      note:'Empty removes the link',ok:'Link'},function(got){
    if(got===null) return;
    var t=linkTarget(got);
    if(!t){delete a.link;markDirty();renderSlide();
      toast('Link removed');return;}
    if(t.err){toast(t.err);return;}
    a.link=t;
    markDirty();renderSlide();
    toast('Linked to '+linkLabel(a.link));
    });
  }
  /* ---- Linked words ----
     Highlighted words become an <a> in the box's rich text: href for a web
     address, data-sid for a slide (the two the sanitizer keeps). The
     question takes the focus, and a box that loses focus stops being
     edited, so the highlight is kept as character offsets and restored in
     the box's editor (whichever element holds it by then) when the answer
     comes. The browser's own createLink / unlink does the cutting, and
     richSelectionEdit the committing. */
  function wordLinkAt(el){
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount) return null;
    var n=sel.getRangeAt(0).commonAncestorContainer;
    if(n&&n.nodeType===3) n=n.parentNode;
    var a=(n&&n.closest)?n.closest('a'):null;
    return (a&&el.contains(a))?a:null;
  }
  function linkWords(el){
    var sel=window.getSelection();
    var inA=wordLinkAt(el);
    /* a bare caret inside a link means that link's words */
    if(sel.isCollapsed&&inA){
      var r0=document.createRange();r0.selectNodeContents(inA);
      sel.removeAllRanges();sel.addRange(r0);
    }
    if(sel.isCollapsed) return false;
    var item=el.closest?el.closest('.an-item[data-idx]'):null;
    var idx=item?item.getAttribute('data-idx'):null;
    var at=caretAt(el),words=sel.toString();
    var was='';
    if(inA) was=inA.getAttribute('data-sid')
      ?linkSlideSay(inA.getAttribute('data-sid'))
      :(inA.getAttribute('href')||'');
    function again(){
      var layer=stage.querySelector('.annot-layer');
      var nt=(layer&&idx!=null)?layer.querySelector('.an-item[data-idx="'
        +idx+'"] .an-tx'):null;
      if(!nt) return null;
      if(nt._beginEdit) nt._beginEdit();
      nt.focus();caretPut(nt,at);
      return nt;
    }
    if(el.classList.contains('lb-tx')){
      lbLinkAsk(words,inA,function(t){
        if(t===undefined) again(); else linkPut(t);});
      return true;
    }
    askText({title:'Link these words',
      what:'\u201c'+words.slice(0,60)+(words.length>60?'\u2026':'')
        +'” opens the page or slide when clicked while presenting.',
      label:LINK_LABEL,value:was,placeholder:'https://\u2026 or 7',
      check:linkCheck,
      note:'Empty removes the link',ok:'Link'},function(got){
      if(got===null){again();return;}
      linkPut(linkTarget(got));
    });
    return true;
    function linkPut(t){
      if(t&&t.err){toast(t.err);again();return;}
      if(!again()) return;
      var mark='https://jv-link.invalid/'+Date.now().toString(36);
      richSelectionEdit(function(){
        var ed=activeTextEditable();
        if(!t){try{document.execCommand('unlink',false,null);}catch(e){}
          return;}
        try{document.execCommand('createLink',false,t.href||mark);}
        catch(e){}
        if((t.sid||t.place)&&ed) $$('a',ed).forEach(function(x){
          if(x.getAttribute('href')!==mark) return;
          x.removeAttribute('href');
          if(t.place) x.setAttribute('data-to',t.place);
          else x.setAttribute('data-sid',t.sid);});
      });
      toast(t?('Linked to '+(t.place?lbToLabel(t.place):linkLabel(t))):'Link removed');
    }
  }
  /* The single entry point for linking: the Text tile, Ctrl+K and the mini
     toolbar. Links the highlighted words if any (or the caret's link),
     otherwise the one selected object. Returns false when there is
     nothing to link. */
  function linkNow(){
    var el=activeTextEditable(),sel=window.getSelection();
    if(el&&sel&&sel.rangeCount&&el.contains(sel.anchorNode)
       &&(!sel.isCollapsed||wordLinkAt(el))) return linkWords(el);
    /* a logbook's caret links its word, never the whole logbook
       (20 lbCaretWord) */
    var cw=lbCaretWord();
    if(cw==='none'){toast('Highlight the words to link');return true;}
    if(cw==='word') return linkWords(el);
    if(selAnnot==='t'||selAnnot==='s'){setObjLink(selAnnot);return true;}
    var ids=selIdxs();
    if(ids.length===1){setObjLink(ids[0]);return true;}
    if(ids.length>1){
      toast('Select one object or some words to link');
      return true;
    }
    return false;
  }
  function linkBoot(){
    var b=$('#tx-link');
    if(b){
      b.addEventListener('mousedown',function(e){
        if(activeTextEditable()) e.preventDefault();});
      b.addEventListener('click',function(){
        if(!linkNow()) toast('Select something to link first');
      });
    }
    /* in the editor a click on linked words selects and types, never
       follows: the anchor would otherwise take this window with it. The
       same goes for a link in a placed cell (a table's, a repr's), which
       a press to pick the cell lands on */
    stage.addEventListener('click',function(e){
      if(mode!=='edit') return;
      var a=e.target.closest&&e.target.closest('.an-tx a,.an-cell a');
      if(a) e.preventDefault();
    },true);
    /* the rail's Find owns Ctrl+K until there is something to link */
    window.SemDeckLinkable=function(){
      return !deckEl.hidden&&mode==='edit'
        &&(selAnnot!==null||selIdxs().length>0);
    };
  }
  /* What alt text applies to: a picture, a figure from a notebook, a flip
     book, a clip or a chart, whatever a screen reader would otherwise
     announce as an unlabelled image */
  function altable(a){
    return !!a&&(isFigure(a)||a.k==='chart');
  }
  function altSelIdxs(){
    var an=(pres.slides[cur]&&pres.slides[cur].annots)||[];
    return selIdxs().filter(function(i){
      return typeof i==='number'&&altable(an[i]);});
  }
  var altBtn=$('#fmt-alt');
  if(altBtn) altBtn.addEventListener('click',function(e){
    e.stopPropagation();
    var ix=altSelIdxs();
    if(ix.length) setAltText(ix);
  });
  /* Several at once: one set of words goes on all of them. Where they do
     not say the same now, the box starts empty and says so, and left empty
     it changes none of them. */
  function setAltText(idxs,draft){
    var ans=(pres.slides[cur].annots||[]),many=idxs.length>1;
    var first=ans[idxs[0]]||{};
    function words(a){return !a||a.dec?'':(a.alt||'');}
    var differ=many&&idxs.some(function(i){
      return words(ans[i])!==words(first)
        ||!(ans[i]||{}).dec!==!first.dec;});
    var was=differ?'':words(first);
    /* none yet: draft one from what the object says about itself */
    if(!many&&!was&&!first.dec&&draft==null&&typeof altDraft==='function')
      draft=altDraft(first,pres.slides[cur]);
    var drafted=!was&&!!draft;
    var charts=idxs.every(function(i){return (ans[i]||{}).k==='chart';});
    askText({title:many?'What these '+idxs.length
          +(charts?' charts':' pictures')+' show'
        :charts?'What this chart shows':'What this picture shows',
      what:'Read out to people who cannot see '+(many?'them.':'it.')
        +(differ?' Each has its own words now; what you type here '
          +'replaces them on all '+idxs.length+'.':'')
        +(drafted?' Drafted from its labels: check it.':''),
      label:'Alt text',value:was||draft||'',multi:true,ok:'Set',
      note:(differ?'Leave empty to keep each one\u2019s own words.'
        :many?'Leave empty to mark all '+idxs.length+' decorative.'
        :'Leave empty to mark it decorative.')+' Ctrl+Enter sets it.'},
    function(got){
    if(got===null) return;
    got=got.trim();
    if(!got&&differ) return;
    idxs.forEach(function(i){
      var a=ans[i]; if(!a) return;
      if(got){delete a.dec;a.alt=got;}
      else {delete a.alt;a.dec=1;}
    });
    markDirty();renderSlide();
    toast(got?'Alt text set':'Marked decorative \u2014 a screen reader '
      +'will skip '+(idxs.length===1?'it':'them'));
    });
  }
  /* Repeat on other slides. This is deliberately a copy, not a linked
     component, so the object can be edited independently afterwards. The
     three scopes cover the useful readings of "all", and the range prompt
     avoids needing a separate slide picker. */
  function repeatSelection(scope){
    var source=pres.slides[cur],srcs=(source&&source.annots||[]);
    var from=mkWith(source,selIdxs().filter(function(i){
      return srcs[i]&&!lockedAll(srcs[i]);}));
    var lay=stage.querySelector('.annot-layer');
    var picked=from.map(function(i){
      return lineDrawn(lay,source,srcs[i],i);});
    if(!picked.length){toast('Select an unlocked object first');return;}
    var targets=[],i;
    if(scope==='all'){
      for(i=0;i<(pres.slides||[]).length;i++) if(i!==cur) targets.push(i);
    } else if(scope==='section'){
      var sec=source&&source.sec||'';
      for(i=0;i<(pres.slides||[]).length;i++)
        if(i!==cur&&(pres.slides[i].sec||'')===sec) targets.push(i);
    } else {
      /* the editor's own question; the copy happens in its answer */
      askText({title:'Repeat on which slides?',label:'Slide numbers',
        value:'1-'+slideCount(),ok:'Repeat',note:'Such as 2-5, 8, 11.'},
      function(raw){
        if(raw===null) return;
        var p=cmpParseSlides(raw,slideCount());
        if(p.bad.length||!p.idx.length){
          toast(p.bad.length?('Not a slide number: \u201c'+p.bad[0]+'\u201d. '
            +'Type numbers like 2-5, 8')
            :'No slide between 1 and '+slideCount()+' in that');
          return;
        }
        repeatOnto(p.idx.filter(function(si){return si!==cur;}));
      });
      return;
    }
    repeatOnto(targets);
    function repeatOnto(targets){
    if(!targets.length){toast('No other slides there');return;}
    var n=0;
    targets.forEach(function(ti){
      var target=pres.slides[ti];
      var copies=independentCopies(picked,target,source.grpmeta);
      var base=(target.annots||[]).length;
      animAnew(target,copies);
      copies.forEach(function(cp){
        /* a line's end is joined to the copy of what it was joined to;
           what else has that number there is another thing */
        if(cp.k==='arrow') ['c1','c2'].forEach(function(c){
          var at=cp[c]?from.indexOf(cp[c].i):-1;
          if(at>=0) cp[c]=tieAt(cp[c],base+at); else delete cp[c];
        });
        target.annots=target.annots||[];target.annots.push(cp);n++;
      });
    });
    if(!n) return;
    markDirty();refresh();renderFilm();
    /* counted per slide: one object put on two slides is one object */
    var per=Math.round(n/targets.length);
    toast((per===1?'A copy':per+' objects')+' added to '+targets.length
      +' slide'+(targets.length===1?'':'s')+'. Each copy can be changed '
      +'on its own');
    }
  }
  /* ---- The canvas right-click menu ----
     Paste has three variants (plain, in place, here), too many for one
     ribbon verb. A right-click is also the only entry point that knows
     where you clicked, which "Paste here" needs, so the click point is
     captured when the menu opens and handed to pasteBuf rather than read
     from the live pointer, which by then is over the menu. Built from the
     film strip's helpers (menuHead / floatAt), so this file has one
     context-menu idiom. */
  /* One flag, set on every selected item, as setLockSel does. */
  function setPrivSel(on){
    var s2=pres.slides[cur]; if(!s2) return;
    var n=selIdxs().filter(function(i){return !!(s2.annots||[])[i];}).length;
    mkWith(s2,selIdxs()).forEach(function(i){
      var a=(s2.annots||[])[i]; if(!a) return;
      if(on) a.priv=1; else delete a.priv;
    });
    if(!n) return;
    markDirty();renderSlide();presenterSync&&presenterSync();
    toast(on?(n===1?'Only you will see this object while presenting'
        :(n+' objects: only you will see them while presenting'))
      :(n===1?'Back on the slide for everyone'
        :(n+' items are back on the slide for everyone')));
  }
  /* dry builds the same menu and returns it unshown, so the command
     search can list its rows (58-command-search.js) */
  function openCanvasMenu(layer,s,ev,dry){
    var old=$('#canvas-menu'); if(old&&!dry) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu canvas-menu';m.id='canvas-menu';
    /* the click, in page percentages, frozen at open time; the middle of the
       page for a menu opened from the Layers pane */
    var at=ev.target&&ev.target.closest&&ev.target.closest('.sp-row')
      ?{x:50,y:50}:pctPoint(layer,ev);
    function row(label,keys,fn,title,icon,host){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      /* the icon is trusted bic() markup; the LABEL stays a text node */
      if(icon) b.innerHTML=bic(icon)+' ';
      b.appendChild(document.createTextNode(label));
      if(keys){
        var k=document.createElement('kbd');
        k.textContent=keys;b.appendChild(k);
      }
      if(title) b.title=title;
      b.addEventListener('click',function(e){
        e.stopPropagation();m.remove();fn();});
      (host||m).appendChild(b);
      return b;
    }
    var n=selIdxs().length;
    if(n){
      /* several things: what they are, and what they share, come first
         (26-several-selected.js). Several cells picked in a table are
         such things, and the table's own rows follow theirs. */
      var cells=n===1&&!dry?tblBlock():null;
      if(cells) sevCells(m,row,cells);
      else if(n===1) menuHead(m,'this object').setAttribute('data-sel','');
      else sevTop(m,{row:row,group:groupRows,order:orderRows},dry);
      if(!cells) objectRows();
      /* a table's rows and columns, as Object > Table has them (its
         buttons are pressed, so the picked cell says where) */
      var tbA=n===1?annotByIdx(pres.slides[cur],selIdxs()[0]):null;
      if(tbA&&tbA.k==='table') tableRowsOf(tbA);
      /* stacking is a common context action: both absolute moves and the
         one-step pair are on the menu */
      /* a linked note's own rows */
      if(typeof jnObjRows==='function') jnObjRows(m,row);
      if(n===1){menuHead(m,'arrange');groupRows();orderRows();}
      /* drawings joined into one, or one taken apart into its strokes */
      var drw=selIdxs().filter(function(i){
        var x=(pres.slides[cur].annots||[])[i];return x&&x.k==='draw';});
      if(drw.length>1){
        menuHead(m,'drawing');
        row('Join into one drawing','',function(){
          var sj=pres.slides[cur],at=penJoin(sj,drw);
          if(at<0) return;
          renderSlide();
          var lj=stage.querySelector('.annot-layer');
          if(lj) selectAnnot(lj,at);
          toast('Joined '+drw.length+' drawings into one');},
          'Join the strokes into one drawing','group');
      } else if(drw.length===1){
        var d1=(pres.slides[cur].annots||[])[drw[0]];
        if(d1&&Array.isArray(d1.more)&&d1.more.length){
          menuHead(m,'drawing');
          row('Split into strokes','',function(){
            var n2=penSplit(pres.slides[cur],drw[0]);
            if(n2){renderSlide();toast('Split into '+n2+' drawings');}},
            'Each stroke a drawing of its own again','ungroup');
        }
      }
      /* (a board and a logbook have no other slides) */
      if(!presKind(pres)&&(dry||pres.slides.length>1)){
        menuHead(m,'repeat on slides');
        row('All other slides','',function(){repeatSelection('all');},
          'Copy this selection to every other slide; each copy is independent',
          'copy');
        if(dry||pres.slides[cur].sec)
          row('Every slide in this section','',function(){repeatSelection('section');},
          'Copy this selection to the other slides in the current section',
          'copy');
        row('A slide range','',function(){repeatSelection('range');},
          'Copy this selection to a numbered range of slides','copy');
      }
      /* Alt text is on the right-click menu and nowhere else. The ribbon
         never wraps, so a control that applies to one kind of object
         belongs on the menu that already knows what was clicked. Offered
         only when the selection contains a picture. */
      var altSel=altSelIdxs();   /* every kind a picture can be */
      /* make the picture smaller, for the pictures selected */
      var smSel=selIdxs().filter(function(i){
        var a=(pres.slides[cur].annots||[])[i];return a&&a.k==='image';});
      if(smSel.length){
        menuHead(m,'file size');
        row(smSel.length>1?'Make the pictures smaller':'Make the picture smaller',
          '',function(){picSmallAsk('sel');},
          'Drop cropped parts, fit resolution, store as WebP; shows the saving first','image');
      }
      /* a picture of a project: Save to folder or photo album, and its
         notes as its caption (57y2) */
      if(typeof picKeepRows==='function') picKeepRows(m,row);
      /* Link. Any object can be linked, so no kind test is needed, but like
         Alt text it lives on the menu that knows what was clicked rather
         than on the ribbon. */
      if(selIdxs().length===1){
        var lk0=(pres.slides[cur].annots||[])[selIdxs()[0]];
        menuHead(m,'web link');
        row(lk0&&lk0.link?'Change the web link':'Add a web link',
          '',function(){setObjLink(selIdxs()[0]);},
          'In the show, a click opens a web page or slide','link');
        if(lk0&&lk0.link)
          row('Remove the web link','',function(){
            delete lk0.link;markDirty();renderSlide();
            toast('Link removed');},null,'unlink');
      }
      /* the equation editor, from the menu that knows what was clicked;
         the double-click opens the same editor */
      if(selIdxs().length===1){
        var eq0=(pres.slides[cur].annots||[])[selIdxs()[0]];
        if(eq0&&typeof isMaths==='function'&&isMaths(eq0)){
          menuHead(m,'equation');
          row('Edit the equation','',function(){
            if(window.SemDeckEquation) window.SemDeckEquation(selIdxs()[0]);},
            'Open the equation editor (or double-click)','maths');
          chsRow(eq0,row);
        }
        if(eq0&&refIsEq(eq0)){
          if(!isMaths(eq0)) menuHead(m,'equation');
          var eqOn=eqNumbered({s:pres.slides[cur],idx:[selIdxs()[0]]});
          row(eqOn?'Take the number off':'Number the equation','',eqNumberDo,
            eqOn?'Remove the equation’s number':'Number it so a cross-reference can point to it','numbers');
        }
      }
      /* a Mermaid diagram's text, and a code box that holds one */
      if(selIdxs().length===1) (function(){
        var mi=selIdxs()[0],ma=(pres.slides[cur].annots||[])[mi];
        if(isMmd(ma)){
          menuHead(m,'diagram');
          row('Edit the diagram','',function(){mmdEdit(mi);},
            'Edit the Mermaid text (or double-click)','diagram');
          row('Text as a code box','',function(){mmdToCode(mi);},
            'Show the Mermaid text as a code box below',
            'code');
        } else if(isFilm(ma)){
          menuHead(m,'drawing');
          row('Play and change it','',function(){flmEdit(mi);},
            'Open its sliders and its code (or double-click)','drawing');
          row('Another drawing','',function(){fpkOpen({over:ma});},
            'Put another drawing in place of this one','swap');
          row('Save as GIF','',function(){flmGifSave(ma,pres.slides[cur]);},
            'A moving picture for a message, a web page or another program',
            'download');
        } else if(ma&&ma.k==='code'&&mmdLooks(ma.text)){
          menuHead(m,'diagram');
          row('Draw as a diagram','',function(){mmdFromCode(mi);},
            'Replace the code box with the drawn diagram','diagram');
        }
        if(ma&&ma.k==='code'&&!isLogbook()&&!isStarboard()){
          menuHead(m,'code');
          row('Walkthrough','',function(){cwPane(true);},
            'Highlight a few lines per click, with notes below','stagger');
        }
      })();
      if(altSel.length){
        var one0=(pres.slides[cur].annots||[])[altSel[0]];
        menuHead(m,'what it shows');
        row(altSel.length>1?'Alt text'
          :one0&&one0.dec?'Alt text \u2014 marked decorative'
          :((one0&&one0.alt)?'Alt text \u2014 written':'Alt text'),
          '',function(){setAltText(altSel);},
          'Describe the picture; leave empty if decorative',
          'caption');
      }
      /* A figure and its caption. Two objects selected, one a figure and
         one a text box, is unambiguously "tie these", so the row appears
         exactly then. */
      var capSel=selIdxs();
      var capAn=(pres.slides[cur].annots||[]);
      if(capSel.length===2){
        var f0=capAn[capSel[0]],f1=capAn[capSel[1]];
        var figI=capTarget(f0)?capSel[0]:(capTarget(f1)?capSel[1]:-1);
        var txI=(f0&&f0.k==='text')?capSel[0]
          :((f1&&f1.k==='text')?capSel[1]:-1);
        if(figI>=0&&txI>=0&&figI!==txI){
          menuHead(m,'figure');
          row('Attach as caption','',function(){
            if(tieCaption(figI,txI))
              toast('Caption attached. Its figure number updates when slides '
                +'move');},
            'It moves and resizes with the figure','link');
        }
      } else if(capSel.length===1){
        var one=capAn[capSel[0]];
        /* Add a caption, rather than only tying two existing objects. This
           gives a single picture a "caption this" command. */
        var capped=!!one&&(capHasOne(one)||!!one.capOf);
        if(one&&capTarget(one)&&!capped){
          menuHead(m,'figure');
          row('Add a caption','',function(){addCaption(capSel[0]);},
            'A numbered caption box under it','caption');
        }
        if(capped){
          menuHead(m,'figure');
          if(one.capOf&&String(one.text||'').indexOf('{fig}')<0)
            row('Add the figure number','',
            function(){numberCaption(capSel[0]);},
            'Puts “Figure N” in front of the caption. The number updates '
              +'when slides move',
            'numbers');
          row(one.capOf?'Detach this caption'
            :'Detach this figure’s caption','',
            function(){
              if(untieCaption(capSel[0]))
                toast('Caption detached');},
            null,'unlink');
        }
        /* a reference from any text box to a figure. One row opens Insert
           reference, which lists the figures and tables of every file in
           the project by number and words, and writes an \autoref to the
           label so the number follows it anywhere */
        if(one&&one.k==='text'&&!one.capOf){
          var anyFig=refIndex().list.some(function(t){
            return (t.kind==='figure'||t.kind==='table'||t.kind==='listing')&&t.n;});
          if(anyFig){
            menuHead(m,'refer to a figure');
            row('Insert a reference to a figure\u2026','',function(){
              refDlgOpen(null,{only:'figtab',idx:capSel[0]});},
              'A figure or a table of any file in the project, by number and '
              +'caption; the reference keeps up as the figure or table moves',
              'locate');
          }
        }
      }
      /* Pages, on the box that would carry them. Offered for one text box
         at a time: a page is a fact about this box, and adding one to
         several selected boxes at once could not be undone in your head.
         The words "page" and "flip book" are ones the product already
         uses. */
      if(selIdxs().length===1){
        var pgI=selIdxs()[0];
        var pgA=(pres.slides[cur].annots||[])[pgI];
        if(pgA&&pgA.k==='text'&&typeof textAddPage==='function'){
          var np=textPages(pgA).length;
          menuHead(m,'flip book');
          row(np>1?('Add a page \u2014 '+np+' so far'):'Add a page','',
            function(){
              var at=textAddPage(pgI);
              renderSlide();renderFilm();
              if(at!=null) toast('Page '+(at+1)
                +' added');
            },
            'Another page of text; a click turns the pages',
            'flipbook');
          /* ...and, once the box walks with a flip book, which figure this
             page belongs to. Two rows rather than a list of every figure:
             the model stores a change, so a page only needs "the next
             figure starts here" and "no it does not". */
          if(np>1&&pgA.fb){
            var pgBk=flipById(pres.slides[cur],pgA.fb);
            var pgN=pgBk?flipFrames(pgBk).length:0;
            if(pgN>1){
              var pgAt=Math.max(0,Math.min(np-1,pgA.at||0));
              var figs=pageFigs(pres.slides[cur],pgBk,pgA);
              var here=figs[pgAt]||0;
              var own=textPageFig(pgA,pgAt);
              if(here<pgN-1) row('Figure '+(here+2)+' starts on this page','',
                function(){
                  textPageFigSet(pgA,pgAt,here+1);
                  renderSlide();renderFilm();
                  toast('Page '+(pgAt+1)+' onwards goes with figure '
                    +(here+2));
                },
                'This page and later ones go with the next figure','flipbook');
              if(own!=null&&pgAt>0) row('Keep this page with the one '
                +'before','',
                function(){
                  textPageFigSet(pgA,pgAt,null);
                  renderSlide();renderFilm();
                  toast('Page '+(pgAt+1)+' follows the page before it');
                },
                'Join this page to the previous page’s figure','undo');
            }
          }
          if(np>1) row('Remove this page','',
            function(){
              textDropPage(pgI,pgA.at||0);
              renderSlide();renderFilm();
              toast('Page removed');
            },
            'Remove this page (page one stays)','trash');
        }
      }
      /* Shows with which figure: the tie, offered from the thing being
         tied. Tying text to a flip book's page offers "Just this figure",
         "This figure and every one after" and "...and every one before".
         It starts from the text, so you do not have to select the book,
         open its pane and then select your text. `showFlipPane` sets which
         book the pane is about and never touches the selection, so one
         click lands on the tie control with your item already named. */
      /* The same section for a chart's series. A chart's series step like
         a flip book's pages, so the same section applies: one head, one
         row per stepper. */
      if(selIdxs().length){
        var tieS=pres.slides[cur];
        var tieBooks=[],tieCharts=[];
        ((tieS&&tieS.annots)||[]).forEach(function(x,xi){
          if(!x) return;
          if(x.k==='flip'&&flipFrames(x).length){tieBooks.push(xi);return;}
          /* only a chart that actually STEPS. On one that arrives whole
             there is no moment to tie to, and a row that cannot mean
             anything is worse than no row -- the rule the figure rows
             above already follow. */
          if(x.k==='chart'&&x.anim&&x.anim.by==='series'
            &&window.SemDeckChart.seriesCount(x)) tieCharts.push(xi);
        });
        var tieMine=selIdxs().filter(function(i){
          var x=(tieS.annots||[])[i];return x&&x.k!=='flip';});
        if((tieBooks.length||tieCharts.length)&&tieMine.length)
          menuHead(m,'shows with');
        if(tieBooks.length&&tieMine.length
          &&typeof showFlipPane==='function'){
          tieBooks.forEach(function(bi){
            var bk=(tieS.annots||[])[bi];
            var one=tieMine.length===1?(tieS.annots||[])[tieMine[0]]:null;
            var tied=one&&one.fb===bk.fid&&one.fbf!=null;
            var lab=tied
              ?('\u2713 Shows with figure '+((one.fbf|0)+1)
                +' of '+(annotLabel(bk)||'the flip book'))
              :('Show with a figure of '
                +(annotLabel(bk)||'the flip book'));
            row(lab,'',function(){showFlipPane(true,bi);},
              'Pick its figure and when it shows',
              'flipbook');
          });
        }
        /* Pair them all up at once. Offered above the one-at-a-time rows,
           because with several things selected it is almost always what
           you meant; the rows below still do one object, and this does the
           walk. Both readings of "tied" are offered ("just this one at a
           time" is a walk-through, "and everything before it" builds a
           list up as you go), because which one applies depends on the
           talk, not the slide. */
        (function(){
          if(tieMine.length<2) return;
          var books=tieBooks.concat(tieCharts);
          books.forEach(function(bi){
            var bk2=(tieS.annots||[])[bi];
            var w=walkPairs(tieS,bi,tieMine);
            if(!w||!w.n) return;
            var what=(w.kind==='flip')?'figure':'series';
            /* "series" is already its own plural; "2 seriess" is the
               kind of thing that makes a good feature look unfinished */
            var whats=(w.kind==='flip')
              ?('figure'+(w.slots.length===1?'':'s')):'series';
            [['only','one at a time',
              'Each one shows only beside its own '+what+' \u2014 a '
              +'walk-through'],
             ['from','building up',
              'Each one arrives with its '+what+' and stays, so the '
              +'list builds up as you go']].forEach(function(md){
              row('Pair '+w.n+' up with the '+w.slots.length+' '
                +whats+' of '
                +(annotLabel(bk2)||'it')+' \u2014 '+md[1],'',
                function(){walkApply(bi,tieMine,md[0]);},
                md[2]+'. In reading order, top to bottom'
                +(w.words.length>w.n
                  ?(' \u2014 '+(w.words.length-w.n)+' would be left over')
                  :''),
                w.kind==='flip'?'flipbook':'plots');
            });
          });
        })();
        tieCharts.forEach(function(ci){
          /* a chart cannot be tied to its own series */
          var mine2=tieMine.filter(function(i){return i!==ci;});
          if(!mine2.length) return;
          var ca=(tieS.annots||[])[ci];
          var one2=mine2.length===1?(tieS.annots||[])[mine2[0]]:null;
          var t2=(one2&&one2.tie&&one2.tie.to==='series'
            &&one2.tie.id===ca.oid)?one2.tie:null;
          var lab2=t2
            ?('✓ Shows with “'+t2.at+'” in '
              +(annotLabel(ca)||'the chart'))
            :('Show with a series of '
              +(annotLabel(ca)||'the chart'));
          row(lab2,'',function(){
            window.SemDeckChart.tieDlg(ci,mine2,ev);},
            'Pick its series and when it shows','plots');
        });
      }
      /* Replacing one thing with another. Two objects selected is exactly
         that request, so it is answered in one click: the first goes on
         the same click the second arrives on. It is not limited to
         images: a table replaced by its chart, or one paragraph by
         another, is the same move. The order is the selection order, and
         the label says which is which. */
      var swapN=selIdxs();
      if(swapN.length===2){
        var sA=(pres.slides[cur].annots||[])[swapN[0]];
        var sB=(pres.slides[cur].annots||[])[swapN[1]];
        if(sA&&sB){
          menuHead(m,'one replaces the other');
          [[0,1],[1,0]].forEach(function(pair){
            var gone=(pres.slides[cur].annots||[])[swapN[pair[0]]];
            var comes=(pres.slides[cur].annots||[])[swapN[pair[1]]];
            row('Replace \u201c'+String(annotLabel(gone)).slice(0,18)
              +'\u201d with \u201c'+String(annotLabel(comes)).slice(0,18)
              +'\u201d','',function(){
              var s5=pres.slides[cur];
              /* the incoming object needs a click of its own; the
                 outgoing one leaves on that same click. If it already
                 has one, that is the click -- re-running this must not
                 push the swap one further along every time.
                 The outgoing object is left exactly as it was. On a
                 slide with nothing else built that means "simply there,
                 until it goes", which is what a swap looks like when you
                 describe it out loud, and it costs no extra click. */
              if(!comes.anim)
                comes.anim={type:'fade',order:nextAnimOrder(s5)};
              if(comes.anim&&gone.anim
                &&(gone.anim.order||0)>=(comes.anim.order||0)){
                comes.anim.order=nextAnimOrder(s5);
                delete comes.anim.parts;
              }
              animOutPut(gone,comes.anim.order||0);
              markDirty();renderSlide();renderFilm();
              if(typeof animPaneSync==='function') animPaneSync();
              if(typeof renderSelPane==='function') renderSelPane();
              toast('One click: \u201c'
                +String(annotLabel(gone)).slice(0,18)+'\u201d goes, '
                +'\u201c'+String(annotLabel(comes)).slice(0,18)
                +'\u201d arrives');
            },'Swap them over on one click','exit');
          });
        }
      }
      /* Appear and Disappear, offered on the object itself: a click of its
         own at the end, or back to being there throughout. The Animation
         tab has the rest: how it arrives, and leaving beside another
         arrival. A board and a logbook have no clicks. */
      if(swapN.length===1&&!presKind(pres)){
        var dA=(pres.slides[cur].annots||[])[swapN[0]];
        if(dA&&!dA.hide){
          var dGone=animOut(dA)!=null;
          menuHead(m,'animation');
          row(dA.anim?'There from the start':'Appear on a click','',
            function(){
              var on=!dA.anim;
              animSetType(on?'appear':'none');
              if(typeof animPaneSync==='function') animPaneSync();
              toast('\u201c'+String(annotLabel(dA)).slice(0,18)+'\u201d '
                +(on?'appears on its own click'
                  :'is on the slide from the start'));
            },dA.anim?'Take its arrival off; it shows with the slide'
              :'It arrives on its own click, after everything so far','stagger');
          row(dGone?'Stay on the slide':'Disappear on a click','',function(){
            var s6=pres.slides[cur];
            if(animOut(dA)!=null) animStays(dA);
            else animOutPut(dA,nextAnimOrder(s6));
            markDirty();repaintAnimation();
            if(typeof animRibbonSync==='function') animRibbonSync();
            if(typeof animPaneSync==='function') animPaneSync();
            toast(animOut(dA)!=null
              ?('\u201c'+String(annotLabel(dA)).slice(0,18)+'\u201d '
                +'disappears on its own click')
              :('\u201c'+String(annotLabel(dA)).slice(0,18)+'\u201d '
                +'stays on the slide'));
          },dGone?'Keep it on the slide to the end'
            :'It leaves on its own click, after everything so far','exit');
          row('Point it out\u2026','',function(){ptoOpen(null);},
            'Circle it, underline it, light it up, zoom in on it or make it '
            +'move, on a click','pointout');
          /* (a chart's and an equation's are with their other rows) */
          if(stpHas(dA)&&!isMaths(dA)) chsRow(dA,row);
        }
      }
      /* Pinned to which corner. Offered for one object at a time: an
         anchor is a fact about that item, and setting nine at once could
         not be undone in your head. */
      if(selIdxs().length===1){
        var anI=selIdxs()[0];
        var anA=(pres.slides[cur].annots||[])[anI];
        /* (a board's page never changes shape: nothing to pin to) */
        if(anA&&anA.k!=='arrow'
           &&!(typeof isStarboard==='function'&&isStarboard())){
          menuHead(m,'pinned to');
          var nowAn=anA.anch||'';
          row('Top left, not pinned','',
            function(){setAnchor(anI,'');},
            'Not pinned: measured from the top left')
            .classList.toggle('on',!nowAn);
          ['tl','tc','tr','cl','c','cr','bl','bc','br']
            .forEach(function(k){
              if(k==='tl') return;   /* same as no anchor */
              row(ANCHORS[k][0],'',function(){setAnchor(anI,k);},
                'Keeps its distance from here if the page size changes')
                .classList.toggle('on',nowAn===k);
            });
        }
      }
      /* Charts. A selected chart edits here; a selected table (or a frame
         showing a table card) can become one. */
      (function(){
        var ci=selIdxs();
        if(ci.length!==1) return;
        var ca=(pres.slides[cur].annots||[])[ci[0]];
        if(!ca) return;
        if(ca.k==='chart'){
          menuHead(m,'chart');
          /* the step of it that is on the slide (47c) */
          var cv=chsView(ca);
          /* sixteen types are a gallery, not a list of rows */
          row('Chart type','',function(){
            chartGalleryPop(ev,chartKindKey(cv),function(k){
              chartSetKind(cv,k);chsWrite(cv);markDirty();renderSlide();
              chartPaneSync(true);});},
            'Every type of chart, as a picture. This one is '
            +chartKindName(cv).toLowerCase()+'.','plots');
          /* the one bar that was clicked, picked out of the rest */
          var cm=chartMarkAt(cv,pres.slides[cur],ev);
          if(cm){
            var cw=chartMarkWord(chartKind(cv)),
              cc=(cv.series[cm.si]||{}).cols;
            row('Colour this '+cw,'',function(){
              chartMarkPick(cv,cm.si,cm.c,ev);},
              '\u201c'+cm.c+'\u201d in a colour of its own','palette');
            if(cc&&cc[cm.c]) row('Its colour as the rest','',function(){
              chartMarkSet(cv,cm.si,cm.c,'');chsWrite(cv);
              markDirty();renderSlide();chartPaneSync(true);},
              'Back to the colour it would have','undo');
          }
          row('Edit numbers','',function(){
            window.SemDeckChart.dataDlg(ci[0]);},
            'The chart’s numbers. Editing them unlinks it from its table.','pen');
          /* everything else a chart can be asked */
          row('Chart options','',function(){
            window.SemDeckChart.pane(true);},
            'Axes, labels, trend lines and series colours',
            'plots');
          /* what it turns into, a click at a time */
          chsRow(ca,row);
          /* asked of what is drawn, so the row says what it does for a
             chart that has no legend by itself */
          var caN=chartShownSeries(cv).length,caL=chartLegendOn(cv,caN);
          row(caL?'Hide the legend':'Show the legend','',
            function(){
              chartLegendSet(cv,caN,caL?'':'bottom');
              chsWrite(cv);
              markDirty();renderSlide();chartPaneSync(true);},null,'eye');
          /* One click for the slow reveal. Assigning a build number to
             each series by hand is tedious, so the default order is the
             one the data is already in, and the order painter is the
             escape hatch when it is not. */
          (function(){
            var ns=window.SemDeckChart.seriesCount(ca);
            if(!ns) return;
            var on=!!(ca.anim&&ca.anim.by==='series');
            row(on?'\u2713 Reveal series one at a time'
                  :'Reveal series one at a time','',
              function(){
                if(on){
                  if(ca.anim) delete ca.anim.by;
                } else {
                  if(!ca.anim) ca.anim={type:'fade',
                    order:nextAnimOrder(pres.slides[cur])};
                  ca.anim.by='series';
                }
                markDirty();renderSlide();renderFilm();
                if(typeof animRibbonSync==='function') animRibbonSync();
                toast(on?'The whole chart arrives on one click'
                  :('Axes first, then '+ns+' series \u2014 '
                    +(ns+1)+' clicks'));
              },
              'Axes first, then one series per click','stagger');
          })();
          /* re-reads the numbers from the table, as the chart pane's
             button does */
          if(ca.ref) row('Refresh from its table','',function(){
              window.SemDeckChart.refreshNow(ca);},
            'Re-read the linked table; position, type and colours stay','link');
        } else if(window.SemDeckChart.dataOf(ca)){
          menuHead(m,'chart');
          row('Turn into a chart','',function(){
            var data=window.SemDeckChart.dataOf(ca);
            if(!data){toast('Could not read numbers out of this '
              +'table');return;}
            var na=window.SemDeckChart.place(data,{
              x:Math.min(64,(ca.x||10)+6),y:Math.min(60,(ca.y||10)+6),
              ref:ca.k==='cell'?ca.ref:null});
            if(!na) return;
            var lc=stage.querySelector('.annot-layer');
            if(lc) selectAnnot(lc,pres.slides[cur].annots.indexOf(na));
            toast('Chart added. Right-click it to change its type');},
            'A linked bar chart: first row is series, first column categories','plots');
        }
      })();
      /* Components. The rows differ by what you are pointing at: a
         plain selection can become one; an instance can push its look
         to the definition or leave it. */
      var cSel=selIdxs();
      var cA=(pres.slides[cur].annots||[])[cSel[cSel.length-1]];
      var cInst=(cA&&cA.cmp&&cA.cinst)?cA:null;
      menuHead(m,'clones');
      if(cInst){
        var cDef=cmpStore()[cInst.cmp];
        var cN=cmpInstances(cInst.cmp).length;
        /* the ribbon's button, here too: the row clones, and the next row
           is its caret */
        row('Add a clone','',function(){cmpCloneNow();},
          'Another one, where the last one went','plus');
        row('Clone options\u2026','',function(){cmpAddMenu(null);},
          'What clones share and where they go','menu');
        row((cDef&&cDef.name)?('Push this look to \u201c'
          +cDef.name+'\u201d'):'Push this look to its clones','',
          function(){
            var k=stpBareFor(function(){
              return cmpPush(cInst.cmp,cur,cInst.cinst);});
            toast(k?(k+' other clone'+(k===1?'':'s')+' updated')
              :'Saved. There are no other clones yet.');},
          cN<2?'There are no other clones yet'
          :((cN===2?'The other clone takes'
            :('The other '+(cN-1)+' clones take'))
          +' this look and layout; their words and figures stay.'));
        /* Where else is this? The section can push a look to every other
           instance and cut this one loose from them, so it also shows
           that they exist and how many. */
        row('Its clones',String(cN),
          function(){cmpInstMenu(cInst.cmp);},
          'List every clone; pick one to go to it','locate');
        /* the same word as the ribbon's */
        row('Unlink','',function(){cmpUnlinkSel();},
          'Make this an ordinary object; other clones stay','unlink');
      } else if(cSel.length){
        row('Add a clone of '
          +(cSel.length===1?'this object'
            :('these '+cSel.length+' objects')),'',
          function(){cmpCloneNow();},
          'Change one and they all change','group');
      }
      /* different objects, linked or not, and the links' own rows: the
         graph, the lines, Unlink */
      var lSel=cSel.length===1?(pres.slides[cur].annots||[])[cSel[0]]:null;
      var lOn=!!lSel&&lnkIsLinked(lSel);
      if(cSel.length>=2||lOn||cInst) menuHead(m,'links');
      if(cSel.length>=2)
        row('Link these '+cSel.length+' objects\u2026','',
          function(){cmpLinkPop(null);},
          'Choose what to match and which object to match to','link');
      if(lOn||cInst)
        row('Link graph','',function(){lnkGraphOpen(null);},
          'Everything linked to this object, directly or not','tree');
      if(lOn||cInst){
        row(lnkLinesOn?'Hide link lines':'Show link lines','',
          function(){lnkLinesSet(!lnkLinesOn);},
          'An arrow for each link on this slide','route');
        row(lnkAllOn?'Hide all links':'Show all links','',
          function(){lnkAllSet(!lnkAllOn);},
          'Arrows for every link on this slide','route');
      }
      if(lOn&&!cInst)
        row('Unlink','',function(){cmpUnlinkSel();},
          'Remove every link this object has; it keeps its current look',
          'unlink');
      if(selIdxs().length===1){
        var fa=(pres.slides[cur].annots||[])[selIdxs()[0]];
        if(fa&&fa.k==='text'){
          /* the Paragraph window's three AutoFit answers, in the same
             words as the row */
          menuHead(m,'autofit');
          var fNow=(!fa.fh||fa.fit==='grow')?'g':(fa.fit==='shrink'?'s':'x');
          [['g','Grow the box','The box grows with its words'],
           ['s','Shrink the words','The box keeps its height; words shrink, never past readable'],
           ['x','Fixed box','The box keeps its height; extra words overflow']]
            .forEach(function(p){
              row(p[1],'',function(){paraApply('f:'+p[0]);},p[2])
                .classList.toggle('on',fNow===p[0]);
            });
          if(fa.style&&styleDef(fa.style)){
            menuHead(m,'default style');
            row('Use this look for new boxes','',function(){
              if(promoteStyleFromBox(fa,false))
                toast('New '+styleDef(fa.style).label
                  +' boxes will use this look');
            },'Save this box’s typography and colours as the default for '
              +styleDef(fa.style).label+'; existing boxes stay as they are',
              'styles');
            /* the Apply dialog's name for it */
            row('Make every '+typeLabel(typeKeyOf(fa),false,fa)
              +' match this','',function(){
              if(typeof window.SemDeckApplyDlg==='function')
                window.SemDeckApplyDlg();
            },'Pick all slides, a section or some slides',
              'inherit');
            row('New style based on '+styleDef(fa.style).label,'',function(){
              var base=fa.style,p=styleDef(base);
              askText({title:'New style based on '+p.label,
                label:'Name',value:'',ok:'Save',
                note:'Changes to '+p.label+' still reach this style'},function(nm){
              if(nm===null) return;
              nm=String(nm).trim();
              if(!nm){toast('The style needs a name');return;}
              var v=addVariant(nm,base);
              if(!v){toast('Could not make that style');return;}
              var delta=variantDeltaFrom(fa,base,null);
              if(Object.keys(delta).length) deckStyles()[v.id]=delta;
              applyStyleTo(fa,v.id);
              markDirty();refresh();
              toast('Saved “'+nm+'” as a variation of '+p.label);
              });
            },'Save as a named look based on the current style','plus');
          }
        }
      }
      if(selIdxs().length===1){
        var pvA=(pres.slides[cur].annots||[])[selIdxs()[0]];
        if(pvA&&pvA.k==='cell'&&pvA.ref){
          row('Where this came from','',showProvPane,
            'Its notebook, cell, lineage and whether it is up to date',
            'tree');
        }
      }
      if(n===1) row('History of this object','',showObjHist,
        'Its past states, with a button to restore each','history');
      /* Match objects. Same three verbs as matchMenuAt, armed directly:
         armMatch validates the selection itself and says what it
         needs. */
      /* the two ways a look goes, in the Match menu's words */
      menuHead(m,'match');
      row('Copy this look to the next object','',
        function(){armMatch('to');},
        'Next object you click takes this look','swap');
      row('Copy the next object’s look to this','',
        function(){armMatch('from');},
        'Take the look of the next object you click','swap');
      if(n>=2)
        row('Arrange these like a group you click','',
          function(){armMatch('layout');},
          'Then click a group to copy its positions and spacing','group');
      /* The Apply dialog, for everything that is not text. It handles
         shapes, frames, arrows and tables, but its only entry was the Text
         Styles menu. Text keeps that entry; this one appears for the
         rest. */
      if(n===1){
        var apA=(pres.slides[cur].annots||[])[selIdxs()[0]];
        if(apA&&apA.k!=='text')
          row('Make every '+typeLabel(typeKeyOf(apA),false,apA)
            +' match this','',function(){
            if(typeof window.SemDeckApplyDlg==='function')
              window.SemDeckApplyDlg();},
            'Choose what and which slides','inherit');
      }
      /* Select by what things are. Inline rather than behind a submenu,
         because each row shows how many it will take. */
      var sby=selectByRows();
      if(sby.length){
        menuHead(m,(typeof isStarboard==='function'&&isStarboard())
          ?'select on the board':isLogbook()?'select on this page'
            :'select on this slide');
        sby.forEach(function(r){
          row(r.label,String(r.n),function(){selectBy(r.key,r.val);});
        });
      }
      /* the lock, in words. The pane's button cycles the same three
         states in a quarter of the space; here they are named, which is
         how anyone finds out the position-only one exists at all. */
      var lms=selIdxs().map(function(i){
        return lockMode((pres.slides[cur].annots||[])[i]);});
      var lmNow=lms.every(function(x){return x===lms[0];})?lms[0]:null;
      menuHead(m,'lock');
      [['','Not locked',null,null],
       ['pos','Lock position',
        'Fixed in place; can still be selected and styled','pin'],
       ['all','Lock fully',
        'Cannot be clicked. Unlock from Layers, or Alt+drag to select it','lock']]
        .forEach(function(o){
          var b=row(o[1],'',function(){setLockSel(o[0]);},o[2],o[3]);
          if(lmNow===o[0]) b.classList.add('on');
        });
    }
    /* Placing a component never needs a selection (definitions are
       deck-wide and the click point is the menu's own), so these rows live
       here, where an empty canvas can reach them too. */
    /* the deck's word for these is clones; the ribbon has the same entry
       (Object > Clone) */
    var cAll=cmpList();
    if(cAll.length){
      menuHead(m,'add a clone of');
      cAll.forEach(function(c){
        row('\u201c'+c.name+'\u201d',String(c.n),function(){
          var k=cmpPlace(c.id,at);
          if(k) toast('A clone of \u201c'+c.name+'\u201d is on this slide');},
          'A clone of this set, here');
      });
    }
    /* Who sees this. Beside `lock`, because both answer "what can be done
       to this object" rather than "what does it look like". */
    if(selIdxs().length){
      var pvs=selIdxs().map(function(i){
        return !!((pres.slides[cur].annots||[])[i]||{}).priv;});
      var allPriv=pvs.every(function(x){return x;});
      menuHead(m,'who sees it');
      var pb=row(allPriv?'\u2713 Only me':'Only me','',function(){
        setPrivSel(!allPriv);},
        'Only on your screen and presenter view; never in the show, a PDF or .pptx','eye');
      if(allPriv) pb.classList.add('on');
      /* and what a handout shows of it */
      var hhs=hohSel().map(hohOf),hh1=hhs.length&&hhs.every(function(k){
        return k&&k===hhs[0];})?hhs[0]:'';
      var hb=row(hh1?'\u2713 In handouts: '+hohSay(hh1):'Hide in handouts','',
        function(){hohOpen($('#pr-hoh'),ev);},
        'In handouts: an empty box, left out, or blanks','blanks');
      if(hh1) hb.classList.add('on');
    }
    /* the slide's sequence: always offered, because reading order is a
       property of the slide, not of a selection */
    /* a board is one page, with no master behind it */
    var bOne=typeof isStarboard==='function'&&isStarboard();
    menuHead(m,bOne?'board':'slide');
    row(bOne?'Order on the board':'Order on this slide','',function(){
      if(window.SemDeckReadingOrder) window.SemDeckReadingOrder();},
      'The order things are numbered and revealed in','stagger');
    if(!bOne) row((function(){
      var mm=(typeof mastOf==='function')
        &&mastOf(pres.slides[cur]);
      return 'Master: '+((mm&&mm.name)||'none');
    })(),'',function(){
      if(window.SemDeckMasters) window.SemDeckMasters();},
      'Background and objects behind this slide, for one slide, a section or all slides',
      'inherit');
    if(mgCan()) mgMenuRow(function(label,fn,title,icon){
      row(label,'',fn,title,icon);},cur);
    /* the gallery, here; the type picked is placed where the click was,
       with sample numbers to type over */
    row('Insert a chart','',function(){
      window.SemDeckChart.insert(ev,
        {x:Math.max(2,Math.min(64,(at.x||40)-16)),
         y:Math.max(2,Math.min(58,(at.y||35)-17))});},
      'Pick a type and replace the sample numbers','plots');
    var cgm=customGuides();
    /* with nothing selected the links section above never ran, and that
       is when you ask to see them all */
    if(!n&&lnkAnyInDeck()){
      menuHead(m,'links');
      row(lnkAllOn?'Hide all links':'Show all links','',
        function(){lnkAllSet(!lnkAllOn);},
        'Arrows for every link on this slide','route');
    }
    menuHead(m,'guides');
    row('Draw a guide box','B',armGuideBox,
        'A layout box that snaps; never printed or shown','frame');
    /* A guide line where you clicked. Dragging one off a ruler is still
       the quick way, but the rulers exist only while Rulers is on. */
    row('Vertical guide here','',function(){addGuideLine('x',at.x);},
        'A vertical guide line here','vline');
    row('Horizontal guide here','',function(){addGuideLine('y',at.y);},
        'A horizontal guide line here','hline');
    /* Shown or hidden, which is not drawn or deleted. Offered only once
       there is something to hide. */
    if(cgm.b.length||cgm.x.length||cgm.y.length){
      var gShown=guidesShown();
      var gvb=row(gShown?'\u2713 Show your guides':'Show your guides','H',
        function(){showCustomGuides(!gShown);},
        'Hidden guides do not snap; they are not deleted',
        'guides');
      if(gShown) gvb.classList.add('on');
      /* Locked is the other half: shown and snapping, but out of reach of
         a stray drag. The glyph reports the state as well as the tick
         does. */
      var gLocked=guidesLocked();
      var glb=row(gLocked?'\u2713 Lock your guides':'Lock your guides','L',
        toggleGuideLock,
        'Guides still snap but cannot be dragged',
        gLocked?'lock':'unlock');
      if(gLocked) glb.classList.add('on');
    }
    if(typeof gbPickedHere==='function'&&gbPickedHere()>=0)
      row('Delete this guide box','Del',gbDeletePicked,
        'Remove this guide box','exit');
    if(cgm.b.length)
      row('Clear the '+cgm.b.length+' guide box'
        +(cgm.b.length===1?'':'es'),'',function(){clearGuides(true);});
    if(cgm.x.length||cgm.y.length)
      row('Clear every guide','',function(){clearGuides(false);},
        'The boxes and the lines dragged off the rulers');
    if(n) pasteRows();
    /* a comment on what was clicked, or on the spot */
    if(typeof cmtMenuRows==='function') cmtMenuRows(m,row,at);
    if(!n) cmPageFirst(m);
    /* A logbook is a document, not a slide, so the animation, copies on
       other slides, flip book, slide (its order and master), presenter and
       guide sections are not offered; who sees an object stays for one
       already marked. A picture in line with the words is placed by them. */
    if(typeof isLogbook==='function'&&isLogbook()){
      var lbOut=['repeat on slides','flip book','animation','slide','guides'],
        lbSel=selIdxs().map(function(i){
          return (pres.slides[cur].annots||[])[i]||{};});
      if(!lbSel.some(function(a){return a.priv||hohOf(a);}))
        lbOut.push('who sees it');
      if(lbSel.some(function(a){return a.wrap==='inline';}))
        lbOut.push('pinned to','arrange');
      $$('.hd-lab',m).forEach(function(h){
        var name=(h.textContent||'').trim().toLowerCase();
        if(lbOut.indexOf(name)<0) return;
        var nx=h.nextSibling;
        while(nx&&!(nx.classList&&nx.classList.contains('hd-lab'))){
          var go=nx;nx=nx.nextSibling;go.remove();}
        h.remove();
      });
    }
    /* on the bare page, guides and comments stay in sight too; on several
       things, and on text boxes, the rarer sections fold (CM_TX_FOLD) */
    var txOnly=n&&selIdxs().every(function(i){
      var ta=(pres.slides[cur].annots||[])[i];return ta&&ta.k==='text';});
    cmPasteUp(m);
    cmFold(m,n?null:{'guides':1,'review':1},
      (txOnly||n>1)?CM_TX_FOLD:null);
    if(dry){m.removeAttribute('id');return m;}
    floatAt(m,ev);
    if(m._sync) sevSync();
    function objectRows(){
      row('Duplicate','Ctrl+D',duplicateSel,
        'A separate copy beside this one (or Alt+drag)','copy');
      /* Offered only when something in the selection has a source to
         drop. On three text boxes it would be a second Duplicate with a
         longer name. Like the figure and caption rows below, it appears
         exactly when it applies. hasContext and stripContext are one list,
         in the clones section of 30-format-bar.js. */
      if(selIdxs().some(function(i){
        return hasContext((pres.slides[cur].annots||[])[i]);}))
        row('Duplicate without the notebook link','Ctrl+Shift+D',function(){
          duplicateSel(1);},
          'This copy will not update from the notebook','unlink');
      row('Cut','Ctrl+X',function(){
        cutSel();},'','cut');
      row('Copy','Ctrl+C',function(){
        var c=copySel();
        if(c) toast(c+' item'+(c===1?'':'s')+' copied');},'','copy');
      lookRows();
      row('Delete','Del',deleteSel,null,'exit');
    }
    /* the look on its own, as PowerPoint's Ctrl+Shift+C / V */
    function lookRows(){
      row('Copy look','Ctrl+Shift+C',function(){
        if(copyLook()) toast('Look copied. Select a target and press Ctrl+Shift+V');},
        'Copy typeface, size, colours, fill and line','palette');
      /* Ctrl+Shift+V pastes whichever was copied last, a look or an
         object, so only that row shows the chord */
      if(lookBuf)
        row('Paste look',lookStamp>objStamp?'Ctrl+Shift+V':'',function(){
          var nl=pasteLook();
          if(nl) toast('Look pasted onto '+nl+' object'+(nl===1?'':'s')
            +' \u2014 Ctrl+Z undoes it');},
          'The look you copied, on everything selected','palette');
    }
    function tableRowsOf(a){
      var p=tblPick(a);
      menuHead(m,'table');
      /* (Remove takes every row or column the picked cells are in) */
      function many(k,lo,hi){
        var c=p?p[hi]-p[lo]+1:1;
        return 'Remove '+(c>1?c+' '+k+'s':k);}
      [['#fmt-tbl-rowplus','Add row','plus'],
       ['#fmt-tbl-colplus','Add column','plus'],
       ['#fmt-tbl-rowminus',many('row','r0','r1'),'minus'],
       ['#fmt-tbl-colminus',many('column','c0','c1'),'minus']]
        .forEach(function(t){
          var tb=$(t[0]);
          if(tb&&!tb.disabled) row(t[1],'',function(){tb.click();},
            tb.title||'',t[2]);
        });
      if(p&&!cells){
        row('Fill this cell','',function(){
          tblFillMenu(menuSpot(ev.clientX,ev.clientY));},
          'A colour, a picture or a pattern behind its words','palette');
        if(tableMergeAt(a,p.r0,p.c0)) row('Unmerge the cell','',function(){
          tblApply(function(t){tableUnmerge(t,p.r0,p.c0);});},
          'Back into the cells it was made of','table');
      }
      /* what each column holds, and everything that follows */
      row('Columns','',function(){window.SemDeckTable.pane(true);},
        'Column type, alignment, decimals, units, footer and colours',
        'table');
      if(cells){
        row('Duplicate the table','',duplicateSel,
          'A separate copy beside this one (Ctrl+D)','copy');
        lookRows();
        row('Delete the table','',deleteSel,null,'exit');
      }
    }
    function groupRows(){
      var grps=selIdxs().map(function(i){
        return ((pres.slides[cur].annots||[])[i]||{}).grp;});
      if(n>1&&(grps[0]==null||grps.some(function(g){return g!==grps[0];})))
        row('Group','Ctrl+G',groupSel,'Keep these together in Layers','group');
      if(grps.some(function(g){return g!=null;}))
        row('Ungroup','',ungroupSel,'Make them separate objects again',
          'unlink');
    }
    /* `host`: the row of the menu for several things they share */
    function orderRows(host){
      row('Bring to front','',function(){zReorder(true,false);},
        'Put the selection in front of everything else on this slide','front',
        host);
      row('Bring forward',host?'':'Ctrl+]',function(){zReorder(true,true);},
        'Move the selection forward by one place (Ctrl+])','forward',host);
      row('Send backward',host?'':'Ctrl+[',function(){zReorder(false,true);},
        'Move the selection backward by one place (Ctrl+[)','backward',host);
      row('Send to back','',function(){zReorder(false,false);},
        'Put the selection behind everything else on this slide','back',host);
    }
    function pasteRows(){
      menuHead(m,'paste');
      if(cellClip){
        /* the notebook figure copied last, in this page */
        var cw=(cellClip.kind==='figure'||!cellClip.kind)?'figure':'cell';
        /* (and when it cannot be placed, it says why, as Ctrl+V does) */
        row('Paste '+cw,'Ctrl+V',function(){
          if(!pasteCellClip(cellClip)) cellNotHere(cellClip,false);},
          cellClip.title||cellClip.ref);
        row('Paste '+cw+' here','Ctrl+Alt+V',
          function(){if(!pasteCellClip(cellClip,'here',at))
            cellNotHere(cellClip,false);},
          'Centred on the point you right-clicked','paste');
      } else if(!clipBuf.length){
        /* No object of a slide's copied here: this goes through Home's
           Paste, which asks the clipboard, so a picture or words copied in
           any program are what lands. It is never greyed: what another
           program copied is not known until it is asked for. */
        row('Paste','Ctrl+V',function(){clipBtn('paste');},
          lastTextCopy?'The words you copied, in a new text box'
            :'A picture or words you copied, from any program','paste');
      } else {
        row('Paste','Ctrl+V',function(){pasteBuf('auto');},
          'Beside the original here, same place on other slides; without links',
          'paste');
        /* greyed, not removed, so the row stays where you expect it */
        var pl=row('Paste with links','',
          function(){pasteBuf('auto',null,true);},
          'Keeps the original’s links',
          'link');
        if(!clipLinked()){
          pl.disabled=true;pl.title='What you copied has no links';}
        row('Paste in place',lookBuf&&lookStamp>objStamp?'':'Ctrl+Shift+V',
          function(){pasteBuf('place');},
          'In the exact place it was copied from','paste');
        row('Paste here','Ctrl+Alt+V',function(){pasteBuf('here',at);},
          'Centred on the point you right-clicked','paste');
      }
    }
    /* The bare page's menu is for putting things on it: Paste first, then
       the boxes (body, headings, image, flip book), then the things that
       are drawn (shapes, icons, line, arrow, draw), then guides and
       comments. A text box is placed where you right-clicked, ready to
       type in; the rest are the ribbon's own buttons. */
    function addRows(){
      menuHead(m,'add to this '+(isStarboard()?'board':'slide'));
      [['body','Body'],['h1','Heading 1'],['h2','Heading 2'],
       ['h3','Heading 3']].forEach(function(p){
        row(p[1],'',function(){cmAddText(p[0],at);},
          'A '+p[1]+' box here, ready to type in','text');
      });
      row('Image','',function(){var b=$('#et-image'); if(b) b.click();},
        'A picture from this computer (or paste one)','image');
      row('Flip book','',function(){setTool('flip');},
        'Drag a box that steps through several figures','flipbook');
      menuHead(m,'shapes and lines');
      row('Shapes','',function(){cmGallery('shape',ev);},
        'Pick a shape, then drag on the slide','shapes');
      row('Icons','',function(){cmGallery('icon',ev);},
        'Pick an icon, then click or drag on the slide','smile');
      row('Line','',function(){setTool('line');},
        'Then drag on the slide; drop an end on an item to attach it',
        'hline');
      row('Arrow','',function(){setTool('arrow');},
        'Then drag on the slide; an end dropped on an item follows it',
        'arrow');
      row('Draw','',function(){setTool('draw');},
        'Then hold the mouse down and draw freehand','pen');
    }
    /* the page's own sections lead; everything else follows them (and
       folds behind More) */
    function cmPageFirst(menu){
      var top=menu.firstChild;
      var mark=document.createElement('div');
      menu.insertBefore(mark,top);
      var tmp=document.createElement('div');
      var hold=m;m=tmp;pasteRows();addRows();m=hold;
      while(tmp.firstChild) menu.insertBefore(tmp.firstChild,mark);
      /* the guides and the comments come next, ahead of the rest */
      var heads=$$('.hd-lab',menu);
      ['guides','review'].forEach(function(name){
        heads.forEach(function(h){
          if((h.textContent||'').trim().toLowerCase()!==name) return;
          var blk=[h],nx=h.nextSibling;
          while(nx&&!(nx.classList&&nx.classList.contains('hd-lab'))){
            blk.push(nx);nx=nx.nextSibling;}
          blk.forEach(function(k){menu.insertBefore(k,mark);});
        });
      });
      mark.remove();
    }
  }
  /* ---- The quick menu ----
     Right-click puts things on the slide; a double-click on the bare page
     is for getting somewhere: the objects the right-click menu does not
     offer, this slide's design, the panes and view switches, and the show.
     Every row presses the ribbon's own button, so each does exactly what
     that button does, and a button this kind of file has put away has no
     row (kindDoor). It looks and is placed like the right-click menu,
     and takes that menu's place. */
  function openQuickMenu(layer,s,ev){
    var old=$('#canvas-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu canvas-menu quick-menu';m.id='canvas-menu';
    var at=pctPoint(layer,ev);
    /* where the rows go: the menu, then the fold behind More */
    var box=m;
    function door(id){
      var d=kindDoor(id);
      return d?function(){d.click();}:null;
    }
    function row(label,keys,fn,title,icon){
      if(!fn) return null;
      var b=document.createElement('button');
      b.className='dbtn vw-opt';b.type='button';
      if(icon) b.innerHTML=bic(icon)+' ';
      b.appendChild(document.createTextNode(label));
      if(keys){var k=document.createElement('kbd');k.textContent=keys;
        b.appendChild(k);}
      if(title) b.title=title;
      b.addEventListener('click',function(e){
        e.stopPropagation();m.remove();fn();});
      box.appendChild(b);
      return b;
    }
    /* A double-click is for putting things on the page: a text box, a
       picture and what was copied lead, and the rest folds behind More */
    menuHead(m,'insert');
    row('Text box','',function(){cmAddText('body',at);},
      'A box here, ready to type in','text').setAttribute('data-types','');
    row('Image','',door('#et-image'),'A picture from this computer','image');
    /* what was copied, centred where the double-click was */
    row('Paste','Ctrl+V',function(){
      if(cellClip){
        if(!pasteCellClip(cellClip,'here',at)) cellNotHere(cellClip,false);}
      else if(clipBuf.length) pasteBuf('here',at);
      else clipBtn('paste');},
      'What you copied, here','paste');
    row('Chart','',function(){
      if(window.SemDeckChart) window.SemDeckChart.insert(ev,
        {x:Math.max(2,Math.min(64,(at.x||40)-16)),
         y:Math.max(2,Math.min(58,(at.y||35)-17))});},
      'Pick a type of chart: sample numbers to replace, here','plots');
    row('Table','',door('#et-table'),'Then drag where it goes','table');
    row('Equation','',door('#dc-maths'),'A LaTeX equation','maths');
    row('Runnable code','',door('#et-runcode'),
      'Python, JavaScript or R that runs here','code');
    row('Web page','',door('#et-web'),'A live web page, here','link');
    row('Video / audio','',door('#et-media'),'A clip from this computer',
      'film');
    var more=document.createElement('div');
    more.className='cm-more';more.hidden=true;
    box=more;
    var board=presKind(pres)==='starboard';
    menuHead(box,'this '+(board?'board':'slide'));
    row('New slide','',door('#hm-newslide'),'A new slide after this one',
      'plus');
    row('Duplicate slide','',door('#hm-dupslide-copy'),
      'An independent copy after this one','copy');
    row('Layout','',door('#lay-btn'),'Change this slide\u2019s layout',
      'layouts');
    row('Layout ideas','',door('#hm-lay-ideas'),
      'Tidier arrangements of what is here','grid');
    row('Slide master','',door('#dsg-masters'),
      'A background, logo or footer shared by many slides','inherit');
    /* (the order things are revealed in is a presentation's) */
    row('Order on this slide','',presKind(pres)?null:function(){
      if(window.SemDeckReadingOrder) window.SemDeckReadingOrder();},
      'The order things are numbered and revealed in','stagger');
    row('Set starting point','',board?door('#sb-start-set'):null,
      'Open and present the board from this view','pin');
    menuHead(box,'show');
    row('Layers','',door('#hm-layers'),'Every object here','objects');
    row('Speaker notes','',door('#hm-notes'),'Speaker notes and timing','doc');
    row('Comments','',door('#comments-btn'),'Comments on this file',
      'comment');
    row('History','',door('#hm-history'),'Earlier versions of this file',
      'history');
    row('Grid','G',door('#vw-grid'),'The layout grid','grid');
    row('Guides','H',door('#vw-guides'),'The guides you placed','guides');
    row('Rulers','R',door('#vw-rulers'),'Rulers along the edges','rulers');
    row('Slide sorter','',door('#vw-sorter'),'Every slide at once','sorter');
    menuHead(box,'go');
    row(board?'Present':'Present from here','',door('#dc-play'),
      'Start the show here','present');
    row('Find','Ctrl+F',function(){
      if(window.SemDeckFind) window.SemDeckFind();},
      'Find and replace words','find');
    row('Search commands','Alt+Q',function(){
      var q=$('#rbn-search-in'); if(q){q.focus();q.select();}},
      'Type what you want to do','find');
    /* a heading with no row left under it goes with them */
    $$('.hd-lab',m).concat($$('.hd-lab',more)).forEach(function(h){
      var nx=h.nextElementSibling;
      if(!nx||nx.classList.contains('hd-lab')) h.parentNode.removeChild(h);
    });
    cmMoreRow(m,more,'panes, views and the show');
    cmFill(m);
    floatAt(m,ev);
  }
  /* a text box of one type, placed at the right-click, auto-sized and with
     the caret in it: the same box a click with the Text tile armed makes
     there */
  function cmAddText(id,at){
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    if(!s||!layer) return;
    var keep=pendingStyle;
    pendingStyle=id;
    var a=textBorn({x:pageKeep(at.x||10,1,80),y:pageKeep(at.y||10,1,90)});
    pendingStyle=keep;
    delete a.w;delete a.h;            /* auto-size to its own words */
    s.annots=s.annots||[];
    s.annots.push(a);
    var idx=s.annots.length-1;
    justDrew=true;
    markDirty();
    layer=stage.querySelector('.annot-layer')||layer;
    renderAnnots(layer,s);
    selectAnnot(layer,idx);
    focusText(layer,idx);
  }
  /* the ribbon's Shapes or Icons gallery, opened as its Show all window
     and moved to where the right-click was */
  function cmGallery(kind,ev){
    var b=$('#'+kind+'-strip-more'); if(!b) return;
    b.click();
    var p=$('#'+kind+'-strip-all');
    if(!p||p.hidden) return;
    var pw=p.offsetWidth,ph=p.offsetHeight;
    p.style.left=Math.max(8,Math.min(ev.clientX,
      window.innerWidth-pw-8))+'px';
    p.style.top=Math.max(8,Math.min(ev.clientY,
      window.innerHeight-ph-8))+'px';
  }
  /* Paste beside Cut and Copy. When the menu opens on a selection, the
     Paste rows move up to follow the first section's; on the empty canvas
     they are near the top already. */
  function cmPasteUp(m){
    var heads=$$('.hd-lab',m),ph=null;
    heads.forEach(function(h){
      if((h.textContent||'').trim().toLowerCase()==='paste') ph=h;});
    if(!ph||heads[0]===ph||!heads[0].hasAttribute('data-sel')) return;
    /* The rows join the first section, the selection's own, after Copy and
       Delete, and the Paste heading goes. */
    var block=[],n=ph.nextSibling;
    while(n&&!(n.classList&&n.classList.contains('hd-lab'))){
      block.push(n);n=n.nextSibling;}
    var to=heads.filter(function(h){return h!==ph;})[1]||null;
    ph.remove();
    block.forEach(function(k){m.insertBefore(k,to);});
  }
  /* The fold. The immediate actions stay in sight; every section past
     the everyday ones folds behind one "More" row that says how many rows
     it holds. The rows keep their handlers. Menus small enough to read
     whole never fold, but the bare page's does: its order, master, chart
     and clone rows go behind More. */
  /* 'shows with' stays in sight on a picture or a shape: it exists to make
     the tie discoverable. */
  /* 'animation' is kept for the same reason: its one row, Disappear, is
     there because the verb is hard to find on the tab */
  /* 'table' is kept: its rows and columns are what its menu is for */
  var CM_KEEP={'this object':1,'2 objects':1,'arrange':1,'link':1,'links':1,
    'what it shows':1,'figure':1,'refer to a figure':1,'paste':1,
    'chart':1,'shows with':1,'repeat on slides':1,
    'diagram':1,'code':1,'table':1,'equation':1,
    'linked note':1,
    'this slide':1,'this section':1,'animation':1,
    /* the bare page's two, which only it has */
    'add to this slide':1,'add to this board':1,'shapes and lines':1,
    /* Join and Split are the drawing's only menu verbs */
    'drawing':1};
  /* A text box is right-clicked to cut, copy, paste, stack or link it, so
     its menu leads with those: its pages ('flip book'), copies on other
     slides, Disappear, the ties to a flip book and its default look fold
     behind More, which keeps every row. */
  var CM_TX_FOLD={'flip book':1,'repeat on slides':1,'animation':1,
    'shows with':1,'default style':1};
  function cmFold(m,keep,fold){
    m.setAttribute('role','menu');
    /* (the controls in a named run are buttons, not rows of the menu) */
    var rows=$$('button',m).filter(function(b){return !b.closest('.cm-set');});
    rows.forEach(function(b){b.setAttribute('role','menuitem');});
    if(rows.length<=12){cmFill(m);return;}
    var more=document.createElement('div');
    more.className='cm-more';more.hidden=true;
    var folding=false,kids=[].slice.call(m.children);
    kids.forEach(function(k){
      if(k.classList&&k.classList.contains('hd-lab')){
        var t=(k.textContent||'').trim().toLowerCase();
        /* Repeat and make-default are right-click workflows, so on other
           objects they stay in sight. */
        folding=(fold&&fold[t])||(!CM_KEEP[t]&&!(keep&&keep[t])
          &&t!=='default style'
          &&!k.hasAttribute('data-sel')
          &&!/^slide \d+$/.test(t)&&!/^version \d+ of slide \d+$/.test(t)
          &&!/^\d+ slides$/.test(t)
          &&t!=='this page');
      }
      if(folding) more.appendChild(k);
    });
    cmMoreRow(m,more,(fold?'pages, repeat on slides, animation, ':'')
      +'pinning, clones, matching, who sees it, order, master, chart, guides');
    cmFill(m);
  }
  /* Every row of a section fills the menu's width. The three columns are
     six, two to a row's cell, so a section's last row of one takes the
     whole width and a last row of two shares it. Run before the menu is
     on the page, so it goes by the rows' classes: a heading, More and its
     fold are whole rows and end a section. In a phone's width a row is two
     cells: a third of it does not hold a row's words and its keys. */
  function cmFill(g){
    var run=[],two=window.innerWidth<=480;
    function end(){
      var r=run.length%(two?2:3);
      run.forEach(function(k){k.style.gridColumn=two?'span 3':'span 2';});
      if(r===1) run[run.length-1].style.gridColumn='span 6';
      if(r===2) run.slice(-2).forEach(function(k){
        k.style.gridColumn='span 3';});
      run=[];
    }
    g.style.gridTemplateColumns='repeat(6,minmax(0,1fr))';
    [].slice.call(g.children).forEach(function(k){
      var cl=k.classList,fold=cl.contains('cm-more');
      /* (the fold is shut, and its rows are laid out all the same) */
      if(!fold&&(k.hidden||k.style.display==='none')) return;
      if(fold||cl.contains('hd-lab')||cl.contains('cm-moret')
         ||/-1/.test(k.style.gridColumn)){
        end();
        if(fold) cmFill(k);
        return;
      }
      run.push(k);
    });
    end();
  }
  /* the More row and the fold it opens, at the foot of a menu */
  function cmMoreRow(m,more,what){
    var n=more.querySelectorAll('button').length;
    if(!n) return;
    var t2=document.createElement('button');
    t2.className='dbtn vw-opt cm-moret';t2.type='button';
    t2.setAttribute('aria-expanded','false');
    t2.setAttribute('role','menuitem');
    t2.innerHTML=(bic('menu')||'')+' More \u25be';
    t2.title=n+' more: '+what;
    t2.addEventListener('click',function(e){
      e.stopPropagation();
      more.hidden=!more.hidden;
      t2.setAttribute('aria-expanded',(!more.hidden).toString());
      cmRefit(m,more.hidden?null:t2);
    });
    m.appendChild(t2);m.appendChild(more);
  }
  /* The fold opens downwards and the screen does not grow. floatAt clamps
     the menu to the window when it opens, measured folded, so the rows
     behind More would extend it past the bottom edge, where nothing can be
     clicked or scrolled to. Re-clamp after the fold changes, and bring the
     fold's first rows into view inside the menu's own scroll. */
  function cmRefit(m,at){
    /* the fold opening is the menu growing: the whole height it needs, up
       to the window's, not the strip it opened in */
    menuFitUp(m);
    if(at) m.scrollTop=Math.max(0,at.offsetTop-6);
  }
  function setLockSel(mode){
    var s=pres.slides[cur]; if(!s||!s.annots) return;
    var idxs=selIdxs();
    if(!idxs.length) return;
    idxs.forEach(function(i){
      var a=s.annots[i]; if(!a) return;
      if(mode==='pos') a.lock='pos';
      else if(mode==='all') a.lock=1;
      else delete a.lock;
    });
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);paintSel(l);}
    showFmt();   /* the ribbon's Lock in place reads the new state */
    toast(LOCK_LABEL[mode]+(idxs.length===1?''
      :' — '+idxs.length+' items'));
  }
  /* The grip of a selected object under a point, whatever is drawn over
     it: a resize grip first, then the rotate grip, then a corner's rotate
     zone (the widest, outside the corner grip) */
  function gripUnder(layer,x,y){
    var kinds='.an-adj .an-resize .an-rotate .an-rotz'.split(' ');
    for(var k=0;k<kinds.length;k++){
      var gs=$$('.an-item.sel '+kinds[k],layer);
      for(var n=0;n<gs.length;n++){
        var r=gs[n].getBoundingClientRect();
        if(!r.width||!r.height) continue;
        if(x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom) return gs[n];
      }
    }
    return null;
  }
  /* is this point inside the frame round several selected things? */
  function inSelFrame(layer,ev){
    var f=layer.querySelector('.an-selframe'),
      r=f&&f.getBoundingClientRect();
    return !!r&&ev.clientX>=r.left&&ev.clientX<=r.right
      &&ev.clientY>=r.top&&ev.clientY<=r.bottom;
  }
  /* A press on the page ends the typing in a pane, and what was typed can
     draw the slide again. The press is then for the page there is now: true
     when it has been given to it. */
  function pressAgain(layer,ev){
    if(layer.isConnected) return false;
    ev.preventDefault();ev.stopImmediatePropagation();
    var t=document.elementFromPoint(ev.clientX,ev.clientY);
    if(t&&stage.contains(t)) t.dispatchEvent(new MouseEvent(ev.type,ev));
    return true;
  }
  function wireEditor(layer,s){
    /* the canvas around the page is useful starting room for a marquee.
       The layer handles presses on the page; this one handles only its
       padding. */
    if(stage&&!stage._marqueeOutside){
      stage._marqueeOutside=1;
      stage.addEventListener('mousedown',function(ev){
        if(ev.target!==stage||ev.button!==0||mode!=='edit'||tool!=='select')
          return;
        var l=stage.querySelector('.annot-layer'),sl=pres.slides[cur];
        if(l&&sl) startMarquee(l,sl,ev);
      });
    }
    /* Editable words keep the browser's native menu: it owns spelling
       suggestions and corrections. A right-click on a corner takes it
       out; anywhere else on the canvas opens our object menu. */
    function menuAt(ev){
      if(ev.target&&ev.target.closest&&ev.target.closest(
        '[contenteditable="true"],[contenteditable="plaintext-only"]')) return;
      if(ev.target&&ev.target.classList
         &&ev.target.classList.contains('an-mid')){ev.preventDefault();return;}
      if(mode!=='edit'||tool!=='select') return;
      ev.preventDefault();
      tblPickAt(ev);
      openCanvasMenu(layer,s,ev);
    }
    layer.addEventListener('contextmenu',menuAt);
    /* MathJax puts a menu of its own on every equation. On a slide the one
       that is wanted is the object's. */
    layer.addEventListener('contextmenu',function(ev){
      var t=ev.target;
      if(!t||!t.closest||!t.closest('mjx-container')) return;
      ev.stopPropagation();
      menuAt(ev);
    },true);
    layer.addEventListener('mousedown',function(ev){
      if(mode!=='edit') return;
      var t=ev.target;
      /* The keyboard follows the click. Every canvas gesture calls
         preventDefault on its mousedown, which also stops the browser
         moving focus, so after pressing a ribbon button and then clicking
         an object, Enter would press that button again and Tab would walk
         the ribbon. A click on the page hands the keys to the page. A box
         being typed in keeps them, but only for a press on that box. This
         is the one place a press closes the box being typed in (a text
         box, a code box or an HTML box's source, each editor inside its
         .an-item), and a press on the bare page closes it too (the marquee
         starts below this). */
      var fa=document.activeElement;
      /* Shift+click adds an object; it never extends the browser's text
         selection. A shift-press is the browser's "select from the last
         caret to here", which would highlight every word between two
         boxes. Only a shift-press inside the box being typed in keeps the
         browser's meaning, which is extending the words. */
      if(ev.shiftKey&&ev.button===0){
        var inEd=!!(fa&&fa.isContentEditable&&t&&fa.contains(t));
        if(!inEd){
          ev.preventDefault();
          try{
            var gsel=window.getSelection();
            if(gsel&&gsel.rangeCount) gsel.removeAllRanges();
          }catch(e0){}
        }
      }
      if(fa&&fa!==document.body&&fa.blur){
        var faItem=layer.contains(fa)&&fa.closest?fa.closest('.an-item'):null;
        if(!layer.contains(fa)
           ||(faItem&&!(t&&t.closest&&t.closest('.an-item')===faItem)))
          fa.blur();
        if(pressAgain(layer,ev)) return;
      }
      /* While a match is armed the canvas is a picker, not an editor: the
         next thing pressed is the object meant. This is handled at the top
         of the one handler that owns canvas mousedown, so no second code
         path decides what a click means. */
      /* Sequencing uses the same entry as matching: while a mode is armed
         the canvas is a picker, and one handler decides what a click
         means. Shift is read here, off the event, because a modifier is a
         property of the click, not a state to keep in step. */
      if(typeof seqOn==='function'&&seqOn()){
        var st=(t.closest&&t.closest('.an-item[data-idx]'));
        if(st){
          ev.preventDefault();ev.stopPropagation();
          seqHit(+st.getAttribute('data-idx'),!!ev.shiftKey);
        }
        return;
      }
      if(matchArm){
        var mt=(t.closest&&t.closest('.an-item[data-idx]'));
        if(mt){
          ev.preventDefault();ev.stopPropagation();
          matchHit(+mt.getAttribute('data-idx'));
        }
        return;
      }
      if(typeof lnkPickOn==='function'&&lnkPickOn()){
        var lt=(t.closest&&t.closest('.an-item[data-idx]'));
        if(lt){
          ev.preventDefault();ev.stopPropagation();
          lnkPickHit(+lt.getAttribute('data-idx'));
        }
        return;
      }
      var item=(t.closest&&t.closest('.an-item'))
        ||(t.getAttribute&&t.classList
           &&t.classList.contains('an-item')?t:null);
      if(tool==='select'){
        /* A right-click picks and never drags. The menu that follows acts
           on the selection, so the click must be able to change it, but
           the select/move/marquee ladder must not run on button 2, or the
           menu would open on top of a drag in progress. The exception is a
           bend corner, where right-click removes it and the endpoint
           branch below owns the gesture. */
        if(ev.button===2
           &&!(t.classList&&t.classList.contains('an-endpt'))){
          var rraw=item&&item.getAttribute('data-idx');
          if(rraw!=null){
            var ridx=(rraw==='t'||rraw==='s')?rraw:+rraw;
            if(selIdxs().indexOf(ridx)<0) selectAnnot(layer,ridx,false);
          }
          /* a right-click on the bare page lets go of the selection, as a
             left click does, so the menu is the page's own (Paste, Add,
             Shapes) and not the last object's. Inside the frame round
             several selected things it is still on those. */
          else if((!/(^|\s)an-/.test(String(t.className||''))
                  ||t===layer)&&!inSelFrame(layer,ev))
            selectAnnot(layer,null);
          return;
        }
        /* endpoint handles first, then resize handles, then arrows
           (they render on top, so they win the click even over a
           frame), then the item */
        if(t.classList&&t.classList.contains('an-endpt')){
          var idxE=+t.getAttribute('data-idx');
          selectAnnot(layer,idxE);
          /* the faint handle halfway along a segment creates a corner and
             then drags it, so adding and placing are one gesture */
          if(t.hasAttribute('data-addat')){
            var at=+t.getAttribute('data-addat');
            var aA=annotByIdx(s,idxE);
            if(aA){
              var mids=arrowMids(aA).slice();
              var pA=pctPoint(layer,ev);
              mids.splice(at,0,[pA.x,pA.y]);
              /* one gesture, so one step: stored when it is let go */
              var wasA=deep(aA);
              aA.mid=mids;
              renderAnnots(layer,s);selectAnnot(layer,idxE);
              startMidPoint(layer,s,idxE,at,ev,wasA);
            }
            return;
          }
          if(t.hasAttribute('data-mid')){
            var mi2=+t.getAttribute('data-mid');
            /* Alt+click takes a corner out; so does a right-click, which
               is what a vector editor has trained everyone to try */
            if(ev.altKey||ev.button===2){
              var aR=annotByIdx(s,idxE);
              if(aR&&Array.isArray(aR.mid)){
                aR.mid.splice(mi2,1);
                if(!aR.mid.length) delete aR.mid;
                markDirty();renderAnnots(layer,s);selectAnnot(layer,idxE);
              }
              return;
            }
            startMidPoint(layer,s,idxE,mi2,ev);
            return;
          }
          startEndpoint(layer,s,idxE,
            t.getAttribute('data-ep'),ev);
          return;
        }
        /* a shape's own handles */
        if(item&&t.classList&&t.classList.contains('an-adj')){
          var idxA=+item.getAttribute('data-idx');
          selectAnnot(layer,idxA);
          shpStartAdj(layer,s,idxA,+t.dataset.adj,ev);
          return;
        }
        if(item&&t.classList&&t.classList.contains('an-resize')){
          var rawR=item.getAttribute('data-idx');
          var idxR=(rawR==='t'||rawR==='s')?rawR:+rawR;
          selectAnnot(layer,idxR);
          startResize(layer,s,idxR,ev,t.dataset.corner);
          return;
        }
        if(item&&t.classList&&(t.classList.contains('an-rotate')
           ||t.classList.contains('an-rotz'))){
          var rawRo=item.getAttribute('data-idx');
          var idxRo=(rawRo==='t'||rawRo==='s')?rawRo:+rawRo;
          selectAnnot(layer,idxRo);
          startRotate(layer,s,idxRo,ev,t.classList.contains('an-rotz'));
          return;
        }
        var ai=arrowAt(layer,s,ev);
        if(ai>=0){
          /* Shift and Ctrl/Cmd mean what they do on any other object
             (below) */
          if(ev.shiftKey||ev.ctrlKey||ev.metaKey){
            if(!keyDragArm(layer,s,ai,ev)) selectAnnot(layer,ai,true);
            return;
          }
          if(selSet.indexOf(ai)<0) selectAnnot(layer,ai,false);
          else {selAnnot=ai;paintSel(layer);showFmt();}
          startMove(layer,s,ai,ev);
          return;
        }
        if(item){
          var raw=item.getAttribute('data-idx');
          var idx=(raw==='t'||raw==='s')?raw:+raw;
          /* a click with Shift or Ctrl/Cmd adds and removes; a drag moves
             straight or copies (keyDragArm) */
          if((ev.shiftKey||ev.ctrlKey||ev.metaKey)&&typeof idx==='number'){
            /* Shift+click on a cell of the table that is already the
               selection stretches its cell pick (the cell's own click does
               that). It does not remove the table from the selection or
               start the browser's text selection. */
            if(ev.shiftKey&&selAnnot===idx&&selSet.length<=1
               &&t.closest&&t.closest('.an-table [data-r]')){
              ev.preventDefault();return;
            }
            if(keyDragArm(layer,s,idx,ev)) return;
            selectAnnot(layer,idx,true);return;
          }
          /* a second, separate click on what is already selected (and only
             that) reaches the object underneath it; see clickThroughArm */
          if(ctTimer){clearTimeout(ctTimer);ctTimer=0;}
          /* ...and a click at the same spot as the last one that reached
             underneath carries on from that object: the top one would
             otherwise take the click back and the third never came */
          if(ctLast&&selSet.indexOf(idx)<0&&selSet.indexOf(ctLast.idx)>=0
             &&Math.abs(ev.clientX-ctLast.x)<=4
             &&Math.abs(ev.clientY-ctLast.y)<=4){
            var ctIt=layer.querySelector('.an-item[data-idx="'
              +ctLast.idx+'"]');
            if(ctIt){idx=ctLast.idx;item=ctIt;}
          }
          /* One click on a selected text box types in it. A still click on
             the box that is already the whole selection puts the caret
             where you clicked; a drag still moves it and a double-click
             still selects a word. It wins over the click-through to the
             object underneath, which every other object keeps. */
          if(!textClickArm(layer,s,idx,item,ev)
             &&selSet.indexOf(idx)>=0
             &&selSet.length===groupMembers(s,idx).length
             &&!item.classList.contains('an-editing'))
            clickThroughArm(layer,idx,ev);
          /* clicking an item already in a multi-selection keeps the set and
             drags the whole group */
          if(selSet.indexOf(idx)<0) selectAnnot(layer,idx,false);
          else {
            selAnnot=idx;if(undoHeldTab) fmtSelSig='';
            paintSel(layer);showFmt();}
          /* every item drags from its body, text included. The only thing
             that does not is a box you are actually typing in. */
          if(!item.classList.contains('an-editing'))
            startMove(layer,s,idx,ev);
        } else startMarquee(layer,s,ev);
        return;
      }
      ev.preventDefault();
      /* A guide is not an annotation, so it forks off here rather than
         inside startDraw, whose whole job is building s.annots entries. A
         guide that never becomes one cannot leak into a render or an
         export later (see the guide-boxes section). */
      if(tool==='guide'){
        startGuideBox(layer,pctPoint(layer,ev));
        return;
      }
      /* Every insert tool draws the same way: you drag out the shape you
         want. */
      if(tool!=='select') startDraw(layer,s,tool,pctPoint(layer,ev),ev);
    });
    /* The selected object's grips win the press. The grips are drawn
       wherever the selected object is, but a press would otherwise go to
       whatever is on top at that point (a label, a link line's tag,
       another box's Run or output, a frame the selection sits inside). So,
       before anything on the slide sees it (capture), a press inside a
       grip of the selected object starts that grip's drag, whatever is
       drawn over it. A press on the object's own grip is left to the
       ladder below, which does the same. */
    layer.addEventListener('mousedown',function(ev){
      if(mode!=='edit'||tool!=='select'||ev.button!==0) return;
      if(matchArm||(typeof seqOn==='function'&&seqOn())
         ||(typeof lnkPickOn==='function'&&lnkPickOn())
         ||(typeof lnkSnipOn!=='undefined'&&lnkSnipOn)) return;
      var t=ev.target,g=gripUnder(layer,ev.clientX,ev.clientY);
      if(!g||t===g) return;
      if(t&&t.classList&&(t.classList.contains('an-endpt')
         ||t.classList.contains('an-resize')
         ||t.classList.contains('an-adj')
         ||t.classList.contains('an-rotate')
         ||t.classList.contains('an-rotz'))) return;
      var item=g.closest('.an-item'); if(!item) return;
      /* the object's own buttons and fields (a code box's label, its Run)
         keep their presses */
      if(t&&item.contains(t)&&t.closest
         &&t.closest('button,select,input,textarea,a,[contenteditable="true"]'))
        return;
      ev.preventDefault();ev.stopPropagation();
      var fa=document.activeElement;
      if(fa&&fa!==document.body&&fa.blur&&!item.contains(fa)) fa.blur();
      if(pressAgain(layer,ev)) return;
      var raw=item.getAttribute('data-idx');
      var idx=(raw==='t'||raw==='s')?raw:+raw;
      var corner=g.dataset.corner,rotz=g.classList.contains('an-rotz');
      var resize=g.classList.contains('an-resize');
      var adj=g.classList.contains('an-adj')?+g.dataset.adj:-1;
      selectAnnot(layer,idx);
      if(adj>=0) shpStartAdj(layer,s,idx,adj,ev);
      else if(resize) startResize(layer,s,idx,ev,corner);
      else startRotate(layer,s,idx,ev,rotz);
    },true);
    /* a double-click on a line shows its points to bend */
    layer.addEventListener('dblclick',function(ev){
      if(mode==='edit'&&tool==='select'&&!(ev.target&&ev.target.classList
         &&ev.target.classList.contains('an-endpt'))){
        var li=arrowAt(layer,s,ev);
        if(li>=0){ev.preventDefault();ev.stopPropagation();
          lineBendToggle(li);return;}
        /* on the bare page, the quick menu */
        var on=ev.target&&ev.target.closest&&ev.target.closest(
          '.an-item,.an-arrow-line,.an-lnk,.an-cmpchip,.an-linkpills');
        /* on a mark, what it is and when it comes */
        if(on&&on.classList.contains('an-mark')){
          ev.preventDefault();ev.stopPropagation();ptoOpen(null);return;}
        /* on an empty panel, what can fill it, as a click on its words
           does */
        var pk=on&&!(ev.target.closest&&ev.target.closest('.an-cellpick'))
          &&on.querySelector('.an-cellpick');
        if(pk){ev.preventDefault();ev.stopPropagation();pk.click();return;}
        /* a double-click on a shape types in it */
        if(on&&on.classList.contains('an-rect')&&!(ev.target.classList
           &&/\ban-(adj|resize|rotate|rotz)\b/.test(ev.target.className))){
          if(shpOpen(layer,+on.getAttribute('data-idx'))){
            ev.preventDefault();ev.stopPropagation();return;}
        }
        if(!on){ev.preventDefault();ev.stopPropagation();
          openQuickMenu(layer,s,ev);}
      }
    });
  }
  /* every tool that exists. Anything else is no tool. */
  var TOOLS={select:1,text:1,arrow:1,rect:1,line:1,cell:1,draw:1,
    table:1,flip:1,guide:1,code:1,html:1,runcode:1};
  function setTool(t){
    /* An unknown tool falls back to 'select'. Without this, a button with
       the generic `et` class and no data-tool ran setTool(undefined),
       leaving the editor in a state no code handles (Cancel showing, a
       `tool-undefined` class, an empty hint, clicks doing nothing), and
       that wiring ran after the handler's own setTool('select'), so the
       state survived a successful insert. */
    if(!TOOLS[t]) t='select';
    tool=t;
    /* arming the guide-box tool with your own guides hidden would draw a
       box you could not see. Here rather than in each of the three doors
       onto it, so the generic `.et` wiring is covered too. */
    if(t==='guide') showCustomGuides(true);
    /* a tool armed from outside an open ribbon shelf (Icons, Shapes)
       closes it, or the shelf sits under the tool's own controls */
    if(t!=='select'&&rbnShelfFor){
      var shb=$('#rbn-shelf-body');
      if(!(shb&&shb.querySelector('[data-tool="'+t+'"]'))) rbnShelfDismiss();
    }
    $$('#edit-tools .et').forEach(function(b){
      b.setAttribute('aria-pressed',(b.dataset.tool===t).toString());});
    /* the armed shape's tile lights */
    if(typeof shapeStripSync==='function') shapeStripSync();
    if(typeof iconStripSync==='function') iconStripSync();
    var l=stage.querySelector('.annot-layer');
    /* Set the tool's class and only that: the layer wears more (an-spill,
       so what is past the page's edge is seen while editing; has-blend;
       an-spotlit), and writing className would remove those. */
    if(l){
      [].slice.call(l.classList).forEach(function(c){
        if(c.indexOf('tool-')===0) l.classList.remove(c);});
      l.classList.add('tool-'+t);
    }
    /* The way out, shown exactly when there is something to get out of.
       Escape de-arms a tool, but an armed tool otherwise looks the same
       as no tool except for the cursor. It sits beside the tools rather
       than in the hint, because the hint is the first thing the fit
       ladder drops and the exit must never be droppable. */
    var cx=$('#et-cancel');
    if(cx) cx.hidden=(t==='select');
    if(t!=='select'&&cropMode){
      cropModeOff();                     /* the frame takes the trim */
      if(l&&pres.slides[cur]) renderAnnots(l,pres.slides[cur]);
    }
    var hint=$('#et-hint'),hintWas=hint?hint.textContent:'';
    /* what the tool draws on, in the open file's own word */
    var pk=presKind(pres);
    var pw=pk==='starboard'?'the board':pk?'the page':'the slide';
    if(hint) hint.textContent=
      t==='text'?('Drag on '+pw+' to draw a'
        +(pendingStyle&&styleDef(pendingStyle)
          ?' '+styleDef(pendingStyle).label:' text')
        +' box, or click for one that sizes itself')
      :t==='arrow'?'Drag on '+pw+' to draw an arrow. Hold Ctrl for steps '
        +'of 45\u00b0'
      :t==='rect'?(function(){
        /* the shape's own label, with its article ("draw a lbrace" would be
           wrong) */
        var nm='shape';
        nm=shpNameOf(pendingShape).toLowerCase();
        var li=(typeof lineIcon==='function')?lineIcon(pendingShape):null;
        if(li) nm=String(li[1]).toLowerCase()+' icon';
        if(pendingShape==='rect') nm='rectangle';
        return 'Drag on '+pw+' to draw '+(/^[aeiou]/.test(nm)?'an ':'a ')+nm;
      })()
      :t==='draw'?'Draw freehand on '+pw+' until Esc'
      :t==='line'?'Drag on '+pw+' to draw a line. Hold Ctrl for steps of '
        +'45\u00b0'
      :t==='cell'?'Drag on '+pw+' to draw a figure box, then click a notebook figure'
      :t==='flip'?('Drag on '+pw+' to draw a flip book')
      :t==='code'?'Click on '+pw+' where the code box goes, or drag to '
        +'set its width'
      :t==='runcode'?'Click on '+pw+' where the code goes, or drag to '
        +'set its width'
      :t==='html'?'Click on '+pw+' where the HTML box goes, or drag to '
        +'set its size'
      :t==='table'?'Drag on '+pw+' to draw a table (or click for a 3\u00d73). '
        +'Double-click a cell to type'
      :t==='guide'?'Drag on '+pw+' to draw a guide box; it is never printed or shown'
      /* Nothing in the resting state. A hint earns its place by describing
         a mode you have just entered and cannot see; describing the
         default state would be a caption on the obvious. */
      :'';
    /* the row the hint is in is fitted with it, not a frame after it:
       for that frame a hint with no room would push Save and Present
       out of the window (a mode switch fits once, at its end) */
    if(hint&&hint.textContent!==hintWas&&!modeSwitching&&!deckEl.hidden
       &&typeof fitTabStrip==='function') fitTabStrip();
    /* The drawing group: the mode's name over a short hint, and Cancel
       under them, in a group that exists only while a tool is armed. The
       long hint above is the first thing the fit ladder drops; this one is
       two lines the group can afford. */
    var stc=$('#et-status');
    if(stc){
      /* Freehand's pen controls say what is on; the words would repeat
         the pressed Draw button */
      stc.hidden=(t==='select'||t==='draw');
      var word={text:'Text box',arrow:'Arrow',rect:'Shape',line:'Line',
        cell:'From notebook',flip:'Flip book',table:'Table',code:'Code box',
        runcode:'Runnable code',
        html:'HTML box',guide:'Guide box',draw:'Freehand'}[t]||t;
      if(t==='text'&&pendingStyle&&styleDef(pendingStyle))
        word=styleDef(pendingStyle).label+' box';
      if(t==='rect'&&pendingShape!=='rect'){
        word=shpNameOf(pendingShape);
        if(/^ic-/.test(pendingShape)) word='Icon';
      }
      var how=(t==='text'||t==='cell'||t==='table'||t==='code'
        ||t==='runcode'||t==='html')
        ?'Drag, or click'
        :'Drag on '+pw;
      var drawing='<span><b>Drawing: '+esc(word)+'</b></span>'
        +'<span>'+esc(how)+'</span>';
      /* only when it changes: every Escape re-arms select, and the same
         words written again would still make the ribbon's fit re-read */
      if(stc.innerHTML!==drawing) stc.innerHTML=drawing;
    }
    if(typeof txStripSync==='function') txStripSync();
    /* The drawing group follows the tab that armed the tool. Insert,
       Images and Text can all arm one, and a group whose Cancel is on
       another tab is a trap. */
    var cg=$('.rbn-grp.rbn-cancel',$('#edit-tools')||deckEl);   /* the ribbon's */
    if(cg&&t!=='select'&&typeof activeTab==='function'){
      var at=activeTab();
      if(at==='images'||at==='text'||at==='code') cg.setAttribute('data-tab',at);
    }
    penSync();   /* the pen shows while Freehand is on */
    drawingPlace(t);
    /* the group appeared or went, so the row is re-judged */
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
  }
  /* ---- Where the armed tool's name and Cancel stand ----
     While a tool other than Freehand is armed, its name and Cancel stand
     in the tab strip in the place of the long hint, which becomes their
     tooltip. There they cost the ribbon no room, so arming a tool never
     folds or unfolds a group. Where the strip has no room for them
     either, or the ribbon stands on its side, they stay in the ribbon's
     Drawing group, which then makes its room as any group does. Freehand
     keeps them in the ribbon beside its pen. The nodes are moved, never
     copied, and only from the Drawing group of the ribbon as it ships: a
     ribbon layout that put Cancel in a group of its own keeps it there. */
  var drawHome=null;
  function drawingPlace(t){
    var slot=$('#et-armed'),strip=$('#rbn-tabs');
    var stc=$('#et-status'),cx=$('#et-cancel');
    if(!slot||!strip||!stc||!cx) return;
    function home(){
      var r=drawHome.row;drawHome=null;
      r.insertBefore(stc,r.firstChild);r.appendChild(cx);
    }
    var up=t!=='select'&&t!=='draw'&&!strip.hidden&&strip.clientWidth>0
      &&!deckEl.classList.contains('rbn-side');
    if(up&&!drawHome){
      var row=cx.parentNode;
      if(row&&stc.parentNode===row&&row.closest&&row.closest('.rbn-cancel')){
        drawHome={row:row};
        slot.appendChild(stc);slot.appendChild(cx);
      }
    } else if(!up&&drawHome) home();
    slot.hidden=!drawHome;
    strip.classList.toggle('rt-armed',!!drawHome);
    strip.classList.remove('rt-armed-short');
    var hint=$('#et-hint');
    stc.title=drawHome&&hint?hint.textContent:'';
    if(!drawHome||typeof fitTabStrip!=='function') return;
    fitTabStrip();
    /* short of room: Cancel alone, before the tabs' words would shrink
       (the armed tile is pressed, so it still says what is armed) */
    if(strip.classList.contains('rt-c2')){
      strip.classList.add('rt-armed-short');fitTabStrip();}
    /* no room in the strip either: back into the ribbon's group */
    if(strip.classList.contains('rt-scroll')){
      home();
      slot.hidden=true;stc.title='';
      strip.classList.remove('rt-armed','rt-armed-short');
      fitTabStrip();
    }
  }
  /* ---- The pen ----
     While Freehand is on, the ribbon's Drawing group holds the pen: a
     colour well and a thickness (Thin, Medium, Thick, Marker), kept in
     this browser for next time. Freehand stays on until Esc. A stroke is
     drawn in them; with no colour chosen it wears the theme's accent (a
     token, so a theme chosen later reaches it) at Medium. Each stroke is
     an ordinary drawing, recoloured or thickened afterwards like any
     other. */
  var PEN_KEY='jv-pen',PEN_SW=[3,6,10,18];
  function penGet(){
    var o={};
    try{o=JSON.parse(lsGet(PEN_KEY)||'{}')||{};}catch(e){o={};}
    return {c:(typeof o.c==='string'&&/^#[0-9a-f]{6}$/i.test(o.c))?o.c:'',
      sw:PEN_SW.indexOf(+o.sw)>=0?+o.sw:6,
      /* the brush, and how much a stroke is smoothed */
      b:['pen','pencil','marker','hl','eraser'].indexOf(o.b)>=0?o.b:'pen',
      sm:[0,1,2].indexOf(+o.sm)>=0?+o.sm:1};
  }
  function penSet(p){lsSet(PEN_KEY,JSON.stringify(p),true);}
  function penStroke(a){
    var p=penGet();
    a.sw=p.sw;
    a.color=p.c||'@accent';
    if(p.b!=='pen'&&p.b!=='eraser') a.brush=p.b;
    return a;
  }
  function penSync(){
    var box=$('#pen-ctl'); if(!box) return;
    var was=box.hidden;
    box.hidden=(tool!=='draw');
    if(deckEl) deckEl.classList.toggle('pen-erasing',
      !box.hidden&&penGet().b==='eraser');
    if(box.hidden) return;
    /* Freehand turned on: a new run of strokes to join */
    if(was) penSession=[];
    var p=penGet(),ci=$('#pen-col'),si=$('#pen-sw');
    var hex=p.c||String((typeof tokVal==='function'&&tokVal('@accent'))||'');
    if(ci&&/^#[0-9a-f]{6}$/i.test(hex)) ci.value=hex;
    if(si) si.value=String(p.sw);
    var bi=$('#pen-brush'),mi=$('#pen-sm');
    if(bi) bi.value=p.b;
    if(mi) mi.value=String(p.sm);
  }
  function penBoot(){
    var ci=$('#pen-col'),si=$('#pen-sw'),bi=$('#pen-brush'),mi=$('#pen-sm');
    function keep(){
      var p=penGet();
      if(ci&&/^#[0-9a-f]{6}$/i.test(ci.value)) p.c=ci.value;
      if(si&&PEN_SW.indexOf(+si.value)>=0) p.sw=+si.value;
      if(bi&&PEN_BR.indexOf(bi.value)>=0) p.b=bi.value;
      if(mi&&[0,1,2].indexOf(+mi.value)>=0) p.sm=+mi.value;
      penSet(p);
      if(deckEl) deckEl.classList.toggle('pen-erasing',
        tool==='draw'&&p.b==='eraser');
    }
    if(ci){ci.addEventListener('input',keep);ci.addEventListener('change',keep);}
    if(si) si.addEventListener('change',keep);
    if(bi) bi.addEventListener('change',keep);
    if(mi) mi.addEventListener('change',keep);
    var jb=$('#pen-join');
    if(jb) jb.addEventListener('click',function(e){
      e.stopPropagation();penJoinSession();});
    /* a stylus's pressure, read as the pointer moves (mouse events carry
       none); a mouse or a finger reports none */
    ['pointerdown','pointermove'].forEach(function(t){
      document.addEventListener(t,function(e){
        penPress=(e.pointerType==='pen'&&e.pressure>0)?e.pressure:null;},true);
    });
  }
  /* ---- Brushes, eraser and Join (10-decks.js draws them) ----
     The pen's brush (`b`: pen, pencil, marker, highlighter, or the eraser,
     which draws nothing) and smoothing (`sm`: off, some, more) are kept
     with its colour and thickness. A stroke takes the stylus's pressure at
     each point when it varies, and is smoothed as it is kept. The eraser
     rubs out each stroke it touches while dragged (a stroke of a joined
     drawing on its own) as one undo step. Join makes several drawings one
     (`more`): Join strokes in the pen's controls takes the strokes drawn
     since Freehand was turned on, and the right-click menu joins the
     selected drawings or splits a joined drawing back into its
     strokes. */
  var PEN_BR=['pen','pencil','marker','hl','eraser'];
  var penPress=null,penSession=[];
  function penPressNow(){return penPress;}
  /* PURE: a moving average n points either side, the ends kept where
     they were drawn */
  function penSmooth(pts,n){
    if(!n||pts.length<3) return pts.slice();
    return pts.map(function(q,i){
      if(i===0||i===pts.length-1) return q.slice();
      var k=Math.min(n,i,pts.length-1-i),sx=0,sy=0,c=0;
      for(var j=i-k;j<=i+k;j++){sx+=pts[j][0];sy+=pts[j][1];c++;}
      return [sx/c,sy/c];
    });
  }
  function penSmoothN(vals,n){
    var pts=penSmooth(vals.map(function(v){return [v==null?NaN:v,0];}),n);
    return pts.map(function(q){return isFinite(q[0])?q[0]:null;});
  }
  /* PURE: the pressures worth keeping -- only a stylus's, only when they
     vary -- each 0..1 to two places, or null */
  function penPressures(prs){
    var got=(prs||[]).filter(function(v){return typeof v==='number'&&isFinite(v);});
    if(got.length<2||got.length<prs.length*0.6) return null;
    var lo=Math.min.apply(null,got),hi=Math.max.apply(null,got);
    if(hi-lo<0.05) return null;
    return prs.map(function(v){
      v=(typeof v==='number'&&isFinite(v))?v:0.5;
      return Math.round(Math.max(0,Math.min(1,v))*100)/100;});
  }
  /* PURE: each stroke of these drawings on the page, then all of them in
     one box as one drawing: {x, y, w, h, pts, pw?, more?}. The first
     drawing's look is the drawing's. */
  function penJoinGeom(list){
    var strokes=[];
    list.forEach(function(a){
      drawStrokes(a).forEach(function(st){
        strokes.push({pts:st.pts.map(function(q){
          return [a.x+q[0]*a.w,a.y+q[1]*a.h];}),pw:st.pw});});
    });
    var xs=[],ys=[];
    strokes.forEach(function(st){st.pts.forEach(function(q){
      xs.push(q[0]);ys.push(q[1]);});});
    var x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs);
    var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
    /* a straight stroke gets a floor, centred in it, as foldTrail does */
    var w=x1-x0,h=y1-y0;
    if(w<1.5){x0-=(1.5-w)/2;w=1.5;}
    if(h<1.5){y0-=(1.5-h)/2;h=1.5;}
    var r=function(n){return Math.round(n*10000)/10000;};
    var out=strokes.map(function(st){
      var o={pts:st.pts.map(function(q){return [r((q[0]-x0)/w),r((q[1]-y0)/h)];})};
      if(Array.isArray(st.pw)&&st.pw.length===st.pts.length) o.pw=st.pw.slice();
      return o;
    });
    var g={x:x0,y:y0,w:w,h:h,pts:out[0].pts};
    if(out[0].pw) g.pw=out[0].pw;
    if(out.length>1) g.more=out.slice(1);
    return g;
  }
  /* PURE: a joined drawing's strokes, each a drawing of its own box */
  function penSplitGeom(a){
    return drawStrokes(a).map(function(st){
      var g=penJoinGeom([{x:a.x,y:a.y,w:a.w,h:a.h,pts:st.pts,pw:st.pw}]);
      return g;
    });
  }
  /* the drawings at idxs as one, where the lowest of them was */
  function penJoin(s,idxs){
    var list=idxs.map(function(i){return s.annots[i];})
      .filter(function(a){return a&&a.k==='draw';});
    if(list.length<2) return -1;
    if(list.some(function(a){return +a.rot;})){
      toast('Turn the drawing back to 0° to join it');
      return -1;
    }
    var before=s.annots.slice(),ends=tiedEnds(s);
    var at=Math.min.apply(null,list.map(function(a){return s.annots.indexOf(a);}));
    var g=penJoinGeom(list),first=list[0];
    var j=deep(first);
    delete j.pw;delete j.more;delete j.id;
    ['x','y','w','h','pts','pw','more'].forEach(function(k){
      if(g[k]!==undefined) j[k]=g[k];});
    s.annots=s.annots.filter(function(a){return list.indexOf(a)<0;});
    s.annots.splice(at,0,j);
    retieAfter(s,before,ends);
    markDirty();
    return at;
  }
  function penJoinSession(){
    var s=pres.slides[cur]; if(!s) return;
    var idxs=penSession.map(function(a){return (s.annots||[]).indexOf(a);})
      .filter(function(i){return i>=0;});
    if(idxs.length<2){toast('Draw two strokes or more, then Join strokes');return;}
    var at=penJoin(s,idxs);
    if(at<0) return;
    penSession=[s.annots[at]];
    renderSlide();
    toast('Joined '+idxs.length+' strokes into one drawing');
  }
  function penSplit(s,i){
    var a=s.annots[i];
    if(!a||a.k!=='draw'||!Array.isArray(a.more)||!a.more.length) return 0;
    var before=s.annots.slice(),ends=tiedEnds(s);
    var parts=penSplitGeom(a).map(function(g,n){
      var o=deep(a);delete o.more;delete o.pw;delete o.id;
      if(n){delete o.oid;delete o.lid;}   /* one object, one id */
      ['x','y','w','h','pts','pw'].forEach(function(k){
        if(g[k]!==undefined) o[k]=g[k];});
      return o;
    });
    s.annots.splice.apply(s.annots,[i,1].concat(parts));
    retieAfter(s,before,ends);
    markDirty();
    return parts.length;
  }
  /* PURE: a stroke (screen points) passes within r of (x, y) -- along
     its segments, not only at its points */
  function penNear(P,x,y,r){
    if(P.length===1){var ox=P[0][0]-x,oy=P[0][1]-y;return ox*ox+oy*oy<=r*r;}
    for(var i=0;i<P.length-1;i++){
      var ax=P[i][0],ay=P[i][1],vx=P[i+1][0]-ax,vy=P[i+1][1]-ay;
      var L=vx*vx+vy*vy,t=L?((x-ax)*vx+(y-ay)*vy)/L:0;
      t=Math.max(0,Math.min(1,t));
      var ex=ax+t*vx-x,ey=ay+t*vy-y;
      if(ex*ex+ey*ey<=r*r) return true;
    }
    return false;
  }
  /* the eraser, dragged: each stroke within reach goes */
  function penErase(layer,s,p0){
    var before=(s.annots||[]).slice(),ends=tiedEnds(s),gone=0;
    var was=before.map(function(a){return a&&a.k==='draw'?deep(a):null;});
    var R=10;   /* screen pixels of reach */
    function rubAt(p){
      var lr=layer.getBoundingClientRect();
      if(!lr.width||!lr.height) return;
      var px=p.x/100*lr.width,py=p.y/100*lr.height,hit=false;
      for(var i=s.annots.length-1;i>=0;i--){
        var a=s.annots[i];
        if(!a||a.k!=='draw'||a.hide||lockedAll(a)) continue;
        var bx=a.x/100*lr.width,by=a.y/100*lr.height;
        var bw=a.w/100*lr.width,bh=a.h/100*lr.height;
        /* a turned drawing: the pointer turned back about its middle */
        var qx=px,qy=py;
        if(+a.rot){
          var cx=bx+bw/2,cy=by+bh/2,t=-(+a.rot)*Math.PI/180;
          var dx=px-cx,dy=py-cy;
          qx=cx+dx*Math.cos(t)-dy*Math.sin(t);qy=cy+dx*Math.sin(t)+dy*Math.cos(t);
        }
        if(qx<bx-R||qx>bx+bw+R||qy<by-R||qy>by+bh+R) continue;
        var sts=drawStrokes(a),hitJ=-1;
        for(var j=0;j<sts.length&&hitJ<0;j++)
          if(penNear(sts[j].pts.map(function(q){
            return [bx+q[0]*bw,by+q[1]*bh];}),qx,qy,R)) hitJ=j;
        if(hitJ<0) continue;
        if(sts.length===1) s.annots.splice(i,1);
        else if(hitJ===0){
          var nx=a.more.shift();a.pts=nx.pts;
          if(nx.pw) a.pw=nx.pw; else delete a.pw;
          if(!a.more.length) delete a.more;
        } else {
          a.more.splice(hitJ-1,1);
          if(!a.more.length) delete a.more;
        }
        gone++;hit=true;
      }
      if(hit) renderAnnots(layer,s);
    }
    rubAt(p0);
    var lastP=p0;
    /* a quick drag reports points far apart: the eraser goes along the
       whole way between them, a step at a time */
    function mm(ev){
      var p=pctPoint(layer,ev),lr=layer.getBoundingClientRect();
      var dx=(p.x-lastP.x)/100*lr.width,dy=(p.y-lastP.y)/100*lr.height;
      var n=Math.max(1,Math.ceil(Math.sqrt(dx*dx+dy*dy)/(R/2)));
      for(var k=1;k<=n;k++)
        rubAt({x:lastP.x+(p.x-lastP.x)*k/n,y:lastP.y+(p.y-lastP.y)*k/n});
      lastP=p;
    }
    function mu(){
      if(!gone) return;
      retieAfter(s,before,ends);
      markDirty();
      renderAnnots(layer,s);
    }
    dragHold(mm,mu,function(){
      before.forEach(function(a,i){dragPut(a,was[i]);});
      s.annots.splice.apply(s.annots,[0,s.annots.length].concat(before));
      dragUndone(layer,s);
    });
  }
  /* ---- Arrows tied by index follow a reorder ----
     An attached end is c1/c2 = {i}, an index into s.annots, so anything
     that removes or restacks items would move every tie after it onto the
     wrong box. Every such change takes the old array (the same objects)
     and calls retieAfter: a tie follows its box to its new index, and a
     tie whose box has gone lets go where it was last drawn (tiedEnds, read
     before the change). */
  /* the same tie at another index: a joined end keeps which end */
  function tieAt(c,n){return c.end?{i:n,end:c.end}:{i:n};}
  function tiedEnds(s){
    /* only the slide on screen is measured there; any other one is worked
       out from what it stores */
    var l=stage&&s===pres.slides[cur]
      ?stage.querySelector('.annot-layer'):null,out=[];
    (s.annots||[]).forEach(function(a,i){
      if(a&&a.k==='arrow'&&(a.c1||a.c2)) out[i]=arrowEnds(l,s,a,i);});
    return out;
  }
  /* A line attached to an object just hidden stays where it was drawn
     (`ends`, from before): a hidden object has no edge to stand on. Shown
     again, the object holds the line's end as before. */
  function tiesStay(s,ends){
    ends.forEach(function(e,i){
      var a=s.annots[i];
      ['1','2'].forEach(function(w){
        if(!a||!a['c'+w]||endHeld(s,a,+w)) return;
        a['x'+w]=e['x'+w];a['y'+w]=e['y'+w];
      });
    });
  }
  function retieAfter(s,before,ends){
    var now=s.annots||[];
    var to=before.map(function(a){return now.indexOf(a);});
    before.forEach(function(a,oi){
      if(!a||a.k!=='arrow'||to[oi]<0) return;
      ['1','2'].forEach(function(w){
        var c=a['c'+w]; if(!c||typeof c.i!=='number') return;
        var n=to[c.i];
        if(n!=null&&n>=0){a['c'+w]=tieAt(c,n);return;}
        var e=ends&&ends[oi];
        if(e){a['x'+w]=e['x'+w];a['y'+w]=e['y'+w];}
        delete a['c'+w];
      });
    });
  }
  /* A poster is usually the whole deliverable on one page, so warn at the
     catastrophe boundary, not for every deletion: when the selected
     removable items would leave no removable item behind. `go` may run now
     or after the shared question, so Cut can wait to touch either
     clipboard until the question is answered. */
  function posterWipeGuard(verb,what,needed,go){
    if(!needed||!pageOf().poster){go();return;}
    askYes({title:verb+' '+what+'?',
      what:'This removes the whole poster in one action.',
      note:'Undo brings it back.',ok:verb,cancel:'Keep poster',danger:true},
      function(y){if(y===true) go();});
  }
  function posterSelWipes(s,idxs){
    if(!pageOf().poster) return false;
    var gone={};
    idxs.forEach(function(i){
      if(!lockedAll((s.annots||[])[i])) gone[i]=1;});
    return (s.annots||[]).some(function(a){return a&&!lockedAll(a);})
      &&(s.annots||[]).every(function(a,i){return !a||lockedAll(a)||gone[i];});
  }
  function deleteSel(){
    var skipGuard=!!arguments[0];
    var s=pres.slides[cur];
    if(!s||!s.annots) return;
    var idxs=selIdxs();
    if(!idxs.length) return;
    /* A fully locked item is not deletable. Lock fully takes an item off
       the canvas (no clicking, dragging or typing) and every other bulk
       verb already checks lockedAll (duplicate, arrange, align, the
       PowerPoint export). Delete must too, because a locked item can still
       end up in a selection (Alt+marquee sweeps up fully locked items, and
       the Objects pane can select one) and a delete cannot be taken back
       by looking at it. */
    /* a logbook page's running text is the page, not an object on it:
       Delete never takes it (its words are deleted by typing) */
    idxs=idxs.filter(function(i){
      var a0=(s.annots||[])[i];return !(a0&&a0.flow&&isLogbook());});
    if(!idxs.length) return;
    var kept=idxs.filter(function(i){
      return !lockedAll((s.annots||[])[i]);});
    var held=idxs.length-kept.length;
    kept=mkWith(s,kept);          /* the marks on it go with it */
    if(!kept.length){
      toast(held===1?'That item is fully locked — unlock it first'
        :'Those '+held+' items are fully locked — unlock them first');
      return;
    }
    if(!skipGuard&&posterSelWipes(s,kept)){
      posterWipeGuard('Delete','everything from this poster',true,
        function(){deleteSel(true);});
      return;
    }
    /* Flush words and take the exact pre-delete snapshot first. A cut
       that empties a poster must never depend on a later repaint to
       become an undo entry. */
    histSettle();
    /* A caption whose figure has gone is untied here, so the review lint
       does not have to report it. The caption stays (it is an ordinary
       text box and its words are the author's); it just stops claiming to
       belong to something that is not there. */
    var untied=0,fmapDel=null;
    kept.forEach(function(i){
      var f=(s.annots||[])[i];
      if(!f||!f.cap) return;
      var ci=capOfFig(s,f);
      if(ci<0||kept.indexOf(ci)>=0) return;
      var c=s.annots[ci];
      /* Freeze the number it was showing. `{fig}` means "the number of the
         figure I am tied to", so once that figure goes the token has
         nothing to say, and an untied box still holding one would render
         '[not a caption]'. The words it was showing are the words it
         keeps. */
      fmapDel=fmapDel||figNumbers();
      var hitDel=fmapDel[f.cap];
      if(hitDel){
        var nDel=String(hitDel.n);
        c.text=String(c.text||'').replace(/\{fig\}/g,nDel);
        if(c.html) c.html=String(c.html).replace(/\{fig\}/g,nDel);
      }
      delete c.capOf;
      untied++;
    });
    var before=s.annots.slice(),ends=tiedEnds(s);
    kept.sort(function(x,y){return y-x;}).forEach(function(i){
      if(i>=0&&i<s.annots.length) s.annots.splice(i,1);});
    retieAfter(s,before,ends);
    if(!s.annots.length) delete s.annots;
    selAnnot=null;selSet=[];markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l) renderAnnots(l,s);
    showFmt();
    /* say what was not deleted, or a mixed selection looks like Delete
       half-worked for no reason */
    if(held) toast(held+' fully locked item'+(held===1?'':'s')+' kept');
    else if(untied) toast(untied+' caption'+(untied===1?'':'s')
      +' detached. The text is still there');
  }
  /* the selected objects a caption can go under */
  function capFigs(){
    var an=pres.slides[cur].annots||[];
    return selIdxs().filter(function(i){return an[i]&&capTarget(an[i]);});
  }
  /* does this figure already have a caption on this slide */
  function capHasOne(a){
    var s=pres.slides[cur];
    return !!(a&&a.cap&&s&&capOfFig(s,a)>=0);
  }
  /* a new caption box for figure `i` of the slide: under it, at its width,
     numbered */
  function captionBox(s2,i){
    var f=s2.annots[i];
    if(!f.cap) f.cap=figId();   /* a chart or table's first caption */
    var l=stage.querySelector('.annot-layer');
    var r=l?annotRectPct(l,s2,i):null;
    var x=r?r.l:(f.x||10);
    var y=(r?r.b:((f.y||10)+(f.h||20)))+1;
    var w=r?(r.r-r.l):(f.w||40);
    var bd=isStarboard();          /* (no edge to keep it inside) */
    var nc={k:'text',x:bd?x:Math.max(0,x),y:bd?y:Math.min(96,y),
      w:Math.max(6,w),size:1.8,bg:0,style:'caption',
      text:capWord(f)+' {fig}. '};
    /* It wears the caption style, not a look of its own, so Save as
       Caption style changes every caption, including the next one made.
       The style has no ground of its own unless one was saved. */
    applyStyleTo(nc,'caption');
    if(nc.bg==null) nc.bg=0;
    return nc;
  }
  /* Several figures at once: a caption for each that has none or, when they
     all have one, every one taken away. One undo step, and what was
     selected stays so. */
  function captionSeveral(figs){
    var s=pres.slides[cur],an=s.annots;
    var held=selIdxs().map(function(i){return an[i];});
    var bare=figs.filter(function(i){return !capHasOne(an[i]);});
    histSettle();
    bare.forEach(function(i){
      var c=captionBox(s,i);c.capOf=an[i].cap;an.push(c);});
    if(!bare.length){
      var before=an.slice(),ends=tiedEnds(s);
      figs.map(function(i){return an[capOfFig(s,an[i])];})
        .forEach(function(c){an.splice(an.indexOf(c),1);});
      retieAfter(s,before,ends);
    }
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){
      renderAnnots(l,s);
      selectMany(l,held.map(function(a){return an.indexOf(a);})
        .filter(function(i){return i>=0;}));
    }
    toast(bare.length?bare.length+' caption'+(bare.length===1?'':'s')+' added'
      :figs.length+' captions removed. Ctrl+Z puts them back');
  }
  /* Makes the caption box, puts it under the figure, ties it and leaves the
     caret in it. */
  function addCaption(i){
    var s2=pres.slides[cur];
    var f=s2&&(s2.annots||[])[i];
    if(!f||!capTarget(f)) return 0;
    s2.annots.push(captionBox(s2,i));
    var ci=s2.annots.length-1;
    tieCaption(i,ci);
    var l2=stage.querySelector('.annot-layer');
    if(l2){
      selectAnnot(l2,ci);focusText(l2,ci);
      /* after the figure's number, which typing must not replace */
      var ct=activeTextEditable(),sl2=window.getSelection();
      if(ct&&sl2){
        sl2.selectAllChildren(ct);
        sl2.collapseToEnd();
      }
    }
    /* (a logbook's caption is typed where the message would lie) */
    if(!isLogbook()) toast('Caption added');
    return 1;
  }
  function groupSel(){
    var s=pres.slides[cur]; if(!s||!s.annots) return;
    var idxs=selSet.filter(function(i){return typeof i==='number';});
    if(idxs.length<2) return;
    var gid=nextGrp(s);
    idxs.forEach(function(i){if(s.annots[i]) s.annots[i].grp=gid;});
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectMany(l,idxs);}
    /* a group looks identical to a plain multi-selection, so say that it
       happened, and that its members still move on their own */
    toast(idxs.length+' objects grouped in Layers. Each still moves on its '
      +'own; click the group in Layers to move them together',5000);
  }
  /* the groups with a selected object in them, by number */
  function selGroups(){
    var s=pres.slides[cur],out=[];
    selIdxs().forEach(function(i){
      var a=(s&&s.annots||[])[i];
      if(a&&a.grp!=null&&out.indexOf(a.grp)<0) out.push(a.grp);});
    return out;
  }
  /* every group a selected object is in; what was selected stays so */
  function ungroupSel(){
    var s=pres.slides[cur],gs=selGroups(),ng=0;
    if(!gs.length) return;
    s.annots.forEach(function(x){
      if(x&&gs.indexOf(x.grp)>=0){delete x.grp;ng++;}});
    if(s.grpmeta) gs.forEach(function(g){delete s.grpmeta[g];});
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectMany(l,selIdxs());}
    toast('Ungrouped '+ng+' objects');
  }
