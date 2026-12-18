/* 07-ribbon-layouts.js: many arrangements of the one ribbon: the
   catalogue, the engine that applies one, and the gallery you pick from.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Many arrangements, one ribbon ----
     A layout is a complete re-assignment of every control into tabs and
     groups. There are several, switched from a gallery.

     1. The markup is still the truth. "Default" is a restoration, not a
        catalogue entry: every atom's original home is snapshotted once,
        before anything moves, by recording each container's full child
        order, so putting it back reproduces the markup exactly.

     2. Nothing is duplicated. Applying a layout moves the real controls.
        There is one Bold button; a layout's own copy of each control would
        mean two elements with one id and two sets of handlers.

     3. A layout declares its own tabs, including how many (some have one,
        some four), so `TABS` and the tab strip are built from the layout.
        The strip's clicks are delegated, so generated tabs work like
        markup ones.

     4. A layout declares where a selection sends you. showFmt cannot
        assume `home`, because a layout may put the format groups on a tab
        called "Object". The layout names that tab, so the tools for the
        selected thing stay in one named place.

     5. Labels are not touched. Buttons keep their names; only group
        labels are the layout's to choose.

     6. It composes with the per-button customiser: a layout decides which
        group a control is in, and the customiser still hides and reorders
        within a group. Its preferences are keyed per layout.

     The catalogue is at the bottom of this file. It is data only: a layout
     may not contain logic. */
  var RIBBON_LAYOUT_KEY='jv-ribbon-layout';   /* not +SCOPE, like the customiser's key */
  var rbnLayoutId=null;
  var RBN_HOME=null;

  /* An atom: the outermost id-bearing thing inside a group that is not the
     group's own label. This goes deeper than `ribbonControls`, which takes
     the direct children of `.rbn-row`. `ribbonControls` must stay shallow
     because it re-appends to the row, and reaching into the `.rbn-col`
     stacks of Line & shape would flatten them on the first reorder. Atoms
     must go deep because a layout may move a stacked control elsewhere. A
     `.sh-drop` wrapper is one atom although it holds a button and a menu:
     moving the button out from under its menu would leave the popup
     positioned against nothing. */
  function rbnAtoms(g){
    var out=[],lab=g.querySelector('.rbn-lab');
    (function walk(node){
      [].slice.call((node&&node.children)||[]).forEach(function(el){
        if(el===lab) return;
        if(el.id){out.push(el);return;}
        walk(el);
      });
    })(g.querySelector('.rbn-row')||g);
    return out;
  }
  /* every atom on the ribbon right now, by id */
  function rbnAllAtoms(){
    var bar=$('#edit-tools'),out={};
    if(!bar) return out;
    $$('.rbn-grp',bar).forEach(function(g){
      rbnAtoms(g).forEach(function(el){out[el.id]=el;});
    });
    return out;
  }
  /* The snapshot. Taken once, before the first layout is applied, and
     recorded as "these containers had exactly these children, in this
     order" — which is restorable exactly, unlike a list of moves. */
  function rbnHome(){
    if(RBN_HOME) return RBN_HOME;
    var bar=$('#edit-tools'); if(!bar) return null;
    var groups=$$('.rbn-grp',bar);
    var holders=[],parents=[];
    function hold(p){
      if(!p||parents.indexOf(p)>=0) return;
      parents.push(p);
      holders.push({el:p,kids:[].slice.call(p.children)});
    }
    groups.forEach(function(g){
      hold(g.parentNode);
      rbnAtoms(g).forEach(function(el){hold(el.parentNode);});
    });
    RBN_HOME={
      holders:holders,
      tabs:TABS.slice(),
      /* The tab set is a container, and the snapshot has to reach into it.
         The four markup tabs are wrapped in <span class="rbn-tabset"
         role="tablist"> so the layouts chooser beside them does not read
         as a fifth tab. Snapshotting only the strip's element children
         would capture the span, not the buttons, and restore would then
         remove every .rbn-tab (a descendant query) and append back a set
         that no longer contained them. applyRibbonLayout runs at boot, so
         the deck would come up with no tabs. */
      strip:(function(){
        var s=$('#rbn-tabs');
        return s?{el:s,kids:[].slice.call(s.children)}:null;
      })(),
      tabset:(function(){
        var s=$('.rbn-tabset');
        return s?{el:s,kids:[].slice.call(s.children)}:null;
      })(),
      groupTabs:groups.map(function(g){
        return {el:g,tab:g.getAttribute('data-tab')};}),
    };
    return RBN_HOME;
  }
  /* put the markup back, exactly */
  function rbnRestoreHome(){
    var h=rbnHome(); if(!h) return;
    var bar=$('#edit-tools');
    if(bar) $$('.rbn-lay',bar).forEach(function(g){g.remove();});
    h.holders.forEach(function(x){
      x.kids.forEach(function(k){x.el.appendChild(k);});
    });
    h.groupTabs.forEach(function(x){
      if(x.tab) x.el.setAttribute('data-tab',x.tab);
    });
    if(h.strip){
      /* Generated layouts build their own tab buttons. Remove those before
         the saved markup is appended, or custom -> Default leaves both sets
         in the strip (including duplicate ids). Non-tab children are the
         permanent layout chooser, hint, spring and fold button; appending
         their saved nodes restores their exact order. */
      $$('.rbn-tab',h.strip.el).forEach(function(b){b.remove();});
      h.strip.kids.forEach(function(k){h.strip.el.appendChild(k);});
    }
    /* the markup tabs go back inside the tablist, not just into the
       strip. The removal above is a descendant query, so it also empties
       the tabset; without this the four tabs are gone for the session. */
    if(h.tabset){
      h.tabset.kids.forEach(function(k){h.tabset.el.appendChild(k);});
    }
    TABS=h.tabs.slice();
  }
  /* The families, and why the gallery needs them at all. Eighteen cards
     were a page you could read; a hundred are a wall. A family is the
     one word that says what a card is for before you read it — and it
     is also the honest answer to "why are there five of these that look
     the same": because they are a family whose members differ by one
     decision, which is a thing that was asked for by name. */
  var RBN_FAMILIES=[
    ['default','Default'],
    ['familiar','Like other programs'],
    ['principles','Grouped by task'],
    ['web','Like web apps'],
    ['radical','Different ways']
  ];
  function rbnFamilyLabel(k){
    var hit='Other';
    RBN_FAMILIES.forEach(function(f){if(f[0]===k) hit=f[1];});
    return hit;
  }
  function rbnLayouts(){
    return [{id:'default',name:'Default',
      blurb:'',
      selTab:'object',fromMarkup:true,family:'default',
      tabs:[{id:'home',label:'Home'},{id:'images',label:'Insert'},
            {id:'text',label:'Text'},
            /* a logbook's three */
            {id:'lblayout',label:'Layout'},{id:'lbrefs',label:'References'},
            {id:'lbreview',label:'Review'},
            {id:'design',label:'Design'},
            /* the binder's own, while File control is up (no Parts tab:
               its three are Home's Sections) */
            {id:'folder',label:'File control'},
            {id:'animation',label:'Animation'},
            {id:'view',label:'View'},{id:'present',label:'Present'},
            {id:'code',label:'Code'},   /* always present */
            {id:'lbtable',label:'Table'},   /* a logbook's */
            {id:'object',label:'Object'},{id:'style',label:'Style'}],
      groups:[]}].concat(RIBBON_LAYOUTS||[]);
  }
  function rbnLayoutById(id){
    var hit=null;
    rbnLayouts().forEach(function(l){if(l.id===id) hit=l;});
    return hit;
  }
  function rbnCurrentId(){
    if(rbnLayoutId===null){
      var s='';
      try{s=localStorage.getItem(RIBBON_LAYOUT_KEY)||'';}catch(e){}
      if(s&&!rbnLayoutById(s)){
        /* the catalogue was cut to nine: a stored id from the old
           catalogue lands on Default, reported once */
        try{localStorage.removeItem(RIBBON_LAYOUT_KEY);}catch(e){}
        setTimeout(function(){
          if(typeof toast==='function')
            toast('That ribbon layout no longer exists. Using '
              +'Default.');},600);
        s='';
      }
      rbnLayoutId=s||'default';
    }
    return rbnLayoutId;
  }
  /* where a selection sends you; read by showFmt, which must not care
     which layout is on */
  function ribbonSelTab(){
    var l=rbnLayoutById(rbnCurrentId());
    var t=(l&&l.selTab)||'home';
    return TABS.indexOf(t)>=0?t:TABS[0];
  }
  function syncRibbonLayoutDoor(){
    var b=$('#rbn-layouts'); if(!b) return;
    var lay=rbnLayoutById(rbnCurrentId());
    var name=(lay&&lay.name)||'Default';
    b.title='Rearrange the ribbon. Current: '+name;
    b.setAttribute('aria-label','Ribbon layouts. Current: '+name);
  }
  /* the below-the-floor toast is shown once a session. The row clips on
     every refit below the floor (each resize step, each selection), and a
     toast on each would be a nag. */
  var rbnClipTold=false;
  function rbnOverflowNotice(bar,quiet){
    var clipped=!!(bar&&!deckEl.classList.contains('rbn-side')
      &&bar.clientWidth&&bar.scrollWidth>bar.clientWidth+1);
    /* A gallery sits above the deck's stacking context, so a deck toast
       would be hidden behind it. When the chooser is open, put the remedy
       in the chooser itself. */
    var note=$('#rbn-gal-warn');
    if(note) note.hidden=!clipped;
    /* with no gallery open, show a toast: the same sentence as the
       gallery's warning, with the same button. applyRibbonLayout asks for
       quiet because it says it in its own words. */
    /* not on a phone-wide window: the side toolbar would take the room
       the slide has left, and the row there scrolls sideways instead */
    if(clipped&&!note&&!quiet&&!rbnClipTold&&window.innerWidth>=700
       &&typeof toastUndo==='function'){
      rbnClipTold=true;
      toastUndo('Ribbon wider than the window',
        'Use Side toolbar',function(){
          var side=$('#vw-side'); if(side) side.click();});
    }
    return clipped;
  }
  function initRibbonLayoutDoor(){
    var b=$('#rbn-layouts'); if(!b) return;
    b.addEventListener('click',function(e){
      e.stopPropagation();
      /* close the File menu first: the gallery is a surface of its own,
         not something File holds open */
      var fm=$('#dc-menu'); if(fm&&!fm.hidden) overlayHide(fm);
      /* A folded ribbon has no measured bottom, so unfold it before the
         gallery positions itself beneath the arrangement being previewed. */
      if(typeof ribbonFolded==='function'&&ribbonFolded())
        setRibbonFold(false);
      openRibbonGallery();
    });
    syncRibbonLayoutDoor();
  }
  /* the tab strip, built from whichever layout is on. The markup's own
     buttons carry tooltips worth keeping, so Default gets them back
     verbatim rather than regenerated. */
  function rbnBuildTabs(lay){
    var strip=$('#rbn-tabs'); if(!strip) return;
    $$('.rbn-tab',strip).forEach(function(b){b.remove();});
    /* into the tabset, so a generated layout's tabs sit inside the
       tablist as the markup ones do. Built as siblings of it they would
       leave role="tablist" wrapping nothing. */
    var set=$('.rbn-tabset',strip)||strip;
    var before=(set===strip)?strip.firstChild:null;
    lay.tabs.forEach(function(t){
      var b=document.createElement('button');
      b.className='rbn-tab';b.type='button';
      b.id='rbn-tab-'+t.id;
      b.setAttribute('role','tab');
      b.dataset.tab=t.id;
      b.setAttribute('aria-selected','false');
      b.textContent=t.label;
      if(t.title) b.title=t.title;
      if(before) set.insertBefore(b,before); else set.appendChild(b);
    });
  }
  function rbnMakeGroup(lay,g){
    var el=document.createElement('span');
    /* the layout's id in the class, so ribbonGroupId gives each generated
       group a name of its own. `rbn-lay` is listed in RBN_GENERIC, or
       every group would answer to it and one group's saved order would be
       applied to all of them. Namespaced by layout too, so tidying one
       layout leaves the others alone. */
    el.className='rbn-grp rbn-lay rbn-lg-'+lay.id+'-'+g.id;
    el.setAttribute('data-tab',g.tab);
    var row=document.createElement('span');
    row.className='rbn-row';
    el.appendChild(row);
    var lab=document.createElement('span');
    lab.className='rbn-lab';
    lab.textContent=g.label;
    el.appendChild(lab);
    return el;
  }
  /* A control inside a window. The catalogue names Bold, but Bold lives
     inside the Font window, and the window is the atom. A name the ribbon
     no longer carries at the top level resolves to the window holding it,
     and the window lands where the layout put the first of its members:
     Font where Bold went, Paragraph where Bullets went, Line where Style
     went. A layout written before the windows still places every control
     it names. */
  function rbnResolve(cid,atoms){
    if(atoms[cid]) return atoms[cid];
    var el=document.getElementById(cid);
    /* a strip lives in its frame with its Show-all button; the frame is
       what moves */
    /* and a segmented run: a layout that names fmt-bold moves the B I U
       run it sits in, not one letter out of it */
    var w=(el&&el.closest)?el.closest('.opt-drop,.strip-frame,.rbn-cell'):null;
    return (w&&atoms[w.id])||null;
  }
  /* What a layout did not say. A control the catalogue has not heard of
     (one added later) must still land somewhere findable, so every layout
     names one group as the place strays go. Dropping it silently would
     make a button vanish when the layout changes. */
  function rbnRestGroup(lay){
    var hit=null;
    (lay.groups||[]).forEach(function(g){if(!hit&&g.rest) hit=g;});
    return hit||(lay.groups||[])[0]||null;
  }
  function applyRibbonLayout(id,quiet){
    var bar=$('#edit-tools'); if(!bar) return;
    rbnHome();                       /* snapshot before the first move */
    /* a folded group has its row inside a popover; the snapshot's holders
       are the rows themselves, so unfold before moving */
    if(typeof rbnUnfoldAll==='function') rbnUnfoldAll();
    var lay=rbnLayoutById(id)||rbnLayoutById('default');
    rbnRestoreHome();                /* always start from the markup */
    rbnLayoutId=lay.id;
    try{
      if(lay.id==='default') localStorage.removeItem(RIBBON_LAYOUT_KEY);
      else localStorage.setItem(RIBBON_LAYOUT_KEY,lay.id);
    }catch(e){}
    if(!lay.fromMarkup){
      rbnBuildTabs(lay);
      TABS=lay.tabs.map(function(t){return t.id;});
      var atoms=rbnAllAtoms(),used={},host=rbnHome().holders[0].el;
      var made={};
      (lay.groups||[]).forEach(function(g){
        var el=rbnMakeGroup(lay,g);
        made[g.id]=el;
        host.appendChild(el);
        var row=el.querySelector('.rbn-row');
        (g.items||[]).forEach(function(cid){
          var a=rbnResolve(cid,atoms);
          if(!a||used[a.id]) return;
          used[a.id]=1;
          row.appendChild(a);
        });
      });
      var rest=rbnRestGroup(lay);
      var restRow=rest&&made[rest.id]
        ?made[rest.id].querySelector('.rbn-row'):null;
      if(restRow) Object.keys(atoms).forEach(function(cid){
        if(!used[cid]) restRow.appendChild(atoms[cid]);
      });
    }
    rbnFmtOrder();           /* the groups hold what they hold now */
    /* a logbook's groups on Word's tabs, in the ribbon as it ships */
    if(typeof kindTabs==='function') kindTabs();
    /* the tab you were on may not exist in this layout */
    if(TABS.indexOf(activeTab())<0){
      curTab=TABS[0];
      try{lsSet(tabKey(),curTab);}catch(e){}
    }
    applyRibbonPrefs();      /* the customiser's hiding and ordering, on top */
    /* a tile placed among small two-row buttons is one of them */
    if(typeof arDoorShape==='function') arDoorShape();
    /* go through showFmt, not straight to syncRibbonGroups. It recomputes
       the contextual controls' visibility for the current selection.
       Without it a control that had never been through showFmt keeps its
       markup state, an all-contextual group looks occupied, and the tab
       that should be dropped stays in the strip until something is
       clicked. showFmt ends by calling syncRibbonGroups itself. */
    if(typeof showFmt==='function') showFmt();
    else syncRibbonGroups();
    syncRibbonLayoutDoor();
    /* The fit ladder has deliberately exhausted every non-destructive
       rung at this point. Some experimental layouts put so many controls
       in one group that the horizontal ribbon still cannot fit; say so
       and name the existing remedy instead of clipping buttons silently. */
    var clipped=rbnOverflowNotice(bar,true);
    if(clipped&&!$('#rbn-gal-warn')&&window.innerWidth>=700)
      toastUndo('Ribbon wider than the window','Use Side toolbar',
        function(){var side=$('#vw-side'); if(side) side.click();});
    else if(!quiet) toast('Ribbon layout: '+lay.name);
  }
  /* What a layout missed, for the tests to read. Reports; changes
     nothing — the same split validate_deck makes against the loader. */
  function ribbonLayoutAudit(id){
    var lay=rbnLayoutById(id);
    if(!lay) return {ok:false,why:'no such layout'};
    var atoms=rbnAllAtoms(),seen={},dup=[],unknown=[];
    (lay.groups||[]).forEach(function(g){
      (g.items||[]).forEach(function(cid){
        var r=rbnResolve(cid,atoms);
        /* a member of a window is placed by its window: naming two of
           them is not naming one control twice */
        if(r&&r.id!==cid){seen[r.id]=1;return;}
        if(seen[cid]) dup.push(cid);
        seen[cid]=1;
        if(!r) unknown.push(cid);
      });
    });
    var missing=Object.keys(atoms).filter(function(cid){
      return !seen[cid];});
    var rests=(lay.groups||[]).filter(function(g){return !!g.rest;});
    return {ok:!dup.length&&!unknown.length&&rests.length===1,
      id:lay.id,dup:dup,unknown:unknown,missing:missing,
      rests:rests.length,groups:(lay.groups||[]).length,
      tabs:(lay.tabs||[]).length};
  }

  /* ---- The gallery -----------------------------------------------------
     Sixteen names in a menu tells you nothing: the thing you are choosing
     between is an arrangement, so the card shows the arrangement — every
     tab, and the groups on it. And picking one applies it and leaves the
     gallery open, because the ask was to flick through a pile and see
     what works, and a chooser that closes on every choice turns that into
     sixteen round trips. */
  function rbnGalleryClose(){
    var ov=$('#rbn-gallery');
    if(ov) ov.remove();
    window.removeEventListener('resize',rbnGalleryPlace);
    document.removeEventListener('keydown',rbnGalleryKey,true);
  }
  /* Escape, and why the decision has to be made here. A filter with a word
     still in it is a state the user can be stuck in, so the first Escape
     empties the box and only the second closes the panel. A keydown
     handler on the input would never run: this listener is on document in
     the capture phase, so it sees the key first and stops it. */
  function rbnGalleryKey(e){
    var ov=$('#rbn-gallery'); if(!ov) return;
    if(e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();
    var fi=ov.querySelector('#rbn-gal-find');
    if(fi&&fi.value){fi.value='';rbnGalleryFill();fi.focus();return;}
    rbnGalleryClose();
  }
  /* the panel must not cover the ribbon. Other overlays take the whole
     screen, but here the thing being chosen is the ribbon, so the panel
     starts below the row. It is measured, and measured again after every
     apply because a layout changes the ribbon's height. */
  function rbnGalleryPlace(){
    var ov=$('#rbn-gallery'),bar=$('#edit-tools');
    if(!ov||!bar) return;
    var side=deckEl.classList.contains('rbn-side');
    var anchor=side?$('#rbn-tabs'):bar;
    var r=(anchor||bar).getBoundingClientRect();
    ov.style.top=Math.max(0,Math.round(r.bottom))+'px';
    var br=bar.getBoundingClientRect();
    ov.style.right=side
      ?Math.max(0,Math.round(window.innerWidth-br.left))+'px':'0px';
  }
  /* the words a card answers to when you type in the filter: its name,
     what it is for, its family, and the labels of the tabs and groups it
     would give you — because "which one puts Crop somewhere sensible" is
     what somebody scrolling a hundred cards is actually asking. */
  function rbnCardWords(lay){
    var w=[lay.name,lay.blurb||'',rbnFamilyLabel(lay.family||'')];
    (lay.tabs||[]).forEach(function(t){w.push(t.label);});
    (lay.groups||[]).forEach(function(g){w.push(g.label);});
    return w.join(' ').toLowerCase();
  }
  function rbnGalleryFill(){
    var ov=$('#rbn-gallery'); if(!ov) return;
    var host=ov.querySelector('#rbn-gal-list');
    host.innerHTML='';
    var now=rbnCurrentId();
    var fi=ov.querySelector('#rbn-gal-find');
    var qy=((fi&&fi.value)||'').trim().toLowerCase();
    var all=rbnLayouts();
    var shown=all.filter(function(lay){
      return !qy||rbnCardWords(lay).indexOf(qy)>=0;});
    var cnt=ov.querySelector('#rbn-gal-count');
    if(cnt) cnt.textContent=qy?(shown.length+' of '+all.length)
      :(all.length+' layouts');
    if(!shown.length){
      var none=document.createElement('div');
      none.className='rbn-gnone';
      none.textContent='No layout matches that.';
      host.appendChild(none);
      return;
    }
    /* headed by family, in the order RBN_FAMILIES lists them, so the
       conventional ones come before the experiments however the
       catalogue itself happens to be sorted */
    var order=RBN_FAMILIES.map(function(f){return f[0];});
    var seen={};
    shown.forEach(function(l){seen[l.family||'radical']=1;});
    var fams=order.filter(function(k){return seen[k];});
    Object.keys(seen).forEach(function(k){
      if(order.indexOf(k)<0) fams.push(k);});
    fams.forEach(function(fam){
      var mine=shown.filter(function(l){
        return (l.family||'radical')===fam;});
      if(!mine.length) return;
      /* a family stands beside the next when there is room (deck.css
         .rbn-gfamw), as wide as its cards: one family of one or two cards
         to a row would leave most of the window empty */
      var w=document.createElement('div');
      w.className='rbn-gfamw';
      w.style.flex=mine.length+' 1 '+(mine.length*260-10)+'px';
      host.appendChild(w);
      var h=document.createElement('div');
      h.className='rbn-gfam';
      h.textContent=rbnFamilyLabel(fam);
      w.appendChild(h);
      var grid=document.createElement('div');
      grid.className='rbn-ggrid';
      w.appendChild(grid);
      mine.forEach(function(lay){rbnCard(grid,lay,now);});
    });
  }
  /* Default's card lists the tabs this file can have: a logbook's own
     only on a logbook, File control only in a project */
  function rbnTabFits(id){
    if(/^lb(layout|review|table)$/.test(id))
      return typeof isLogbook==='function'&&!!isLogbook();
    if(id==='folder') return tabHasContent('folder');
    return true;
  }
  /* One card. Split out of the fill loop when the gallery grew family
     headings: the cards are built into a per-family grid now, not into
     one flat list. */
  function rbnCard(host,lay,now){
    var card=document.createElement('button');
    card.className='rbn-card'+(lay.id===now?' on':'');
    card.type='button';
    var h=document.createElement('span');
    h.className='rbn-cname';h.textContent=lay.name;
    card.appendChild(h);
    var b=document.createElement('span');
    b.className='rbn-cblurb';b.textContent=lay.blurb||'';
    card.appendChild(b);
    var prev=document.createElement('span');
    prev.className='rbn-cprev';
    (lay.tabs||[]).forEach(function(t){
      if(lay.fromMarkup&&!rbnTabFits(t.id)) return;
      var trow=document.createElement('span');
      trow.className='rbn-ctab';
      var tl=document.createElement('span');
      tl.className='rbn-ctabl';tl.textContent=t.label;
      trow.appendChild(tl);
      /* Default's groups live in the markup, not in the catalogue, so its
         tabs show alone with no per-group chip */
      var gs=(lay.groups||[]).filter(function(g){return g.tab===t.id;});
      gs.forEach(function(g){
        var c=document.createElement('span');
        c.className='rbn-cgrp';c.textContent=g.label;
        c.title=(g.items||[]).length+' control'
          +((g.items||[]).length===1?'':'s');
        trow.appendChild(c);
      });
      prev.appendChild(trow);
    });
    card.appendChild(prev);
    card.addEventListener('click',function(){
      applyRibbonLayout(lay.id,true);
      rbnGalleryFill();
      rbnGalleryPlace();
    });
    host.appendChild(card);
  }
  function openRibbonGallery(){
    rbnGalleryClose();
    var ov=document.createElement('div');
    ov.className='rbn-gallery';ov.id='rbn-gallery';
    ov.innerHTML='<div class="rbn-gh">'
      +'<span class="rbn-gt">Ribbon layouts</span>'
      +'<span class="rbn-gcount" id="rbn-gal-count"></span>'
      +'<span class="deck-spring"></span>'
      +'<input class="rbn-gfind" id="rbn-gal-find" type="search" '
      +'placeholder="Filter\u2026" aria-label="Filter the layouts">'
      +'<button class="dbtn" id="rbn-gal-close">'+bic('exit')
      +' Done</button></div>'
      +'<div class="rbn-gwarn" id="rbn-gal-warn" role="status" hidden>'
      +'<span><b>This ribbon layout is wider than the window.</b> The '
      +'right-hand toolbar shows every control.</span>'
      +'<button class="dbtn" id="rbn-gal-side">'+bic('dockright')
      +' Use Side toolbar</button></div>'
      +'<div class="rbn-gal" id="rbn-gal-list"></div>';
    /* how the gallery works, behind its title's "?" (the one qBtn in this
       file; the gallery is a full-screen overlay, not the ribbon) */
    var gt=ov.querySelector('.rbn-gt');
    if(gt) gt.parentNode.insertBefore(qBtn('Click a layout to try it; '
      +'this stays open. Every layout has the same buttons, and Default '
      +'restores the original.','Ribbon layouts'),gt.nextSibling);
    document.body.appendChild(ov);
    ov.querySelector('#rbn-gal-close')
      .addEventListener('click',rbnGalleryClose);
    ov.querySelector('#rbn-gal-side').addEventListener('click',function(){
      /* In the layouts that need this remedy, #vw-side itself can be one
         of the clipped controls. Its existing handler owns persistence,
         aria state, fitting and zoom, so this is a reachable second door. */
      var side=$('#vw-side'); if(side) side.click();
    });
    var gfind=ov.querySelector('#rbn-gal-find');
    gfind.addEventListener('input',rbnGalleryFill);
    /* the deck's own shortcuts must not fire while you are typing a
       filter — `g` toggles the grid, `r` the rulers. Escape is not
       decided here; it cannot be. See rbnGalleryKey. */
    gfind.addEventListener('keydown',function(e){e.stopPropagation();});
    rbnGalleryFill();
    rbnGalleryPlace();
    /* the listeners below are attached here: Escape closes the gallery
       (see rbnGalleryKey) and the panel re-places itself on resize. The
       IIFE is strict, so an undeclared name here would throw a
       ReferenceError and stop both. */
    rbnOverflowNotice($('#edit-tools'));
    window.addEventListener('resize',rbnGalleryPlace);
    document.addEventListener('keydown',rbnGalleryKey,true);
  }

  /* ---- The catalogue ---------------------------------------------------
     Data only. Each entry: an id, a name for the menu, a blurb saying
     who it is for, the tab the selection sends you to, the tabs, and the
     groups with the ids they hold. One group per layout carries
     `rest:true` — where a control this list has never heard of lands. */
  var RIBBON_LAYOUTS=[

  /* ---- The catalogue ----
     Default plus eight layouts, each a genuinely different, coherent way
     of working: the familiar slide-editor conventions (Familiar ribbon),
     the scope taxonomy (Deck, slide, object), the notebook-first workflow
     (Sources tab), frequency (Everyday first), the poster maker (Poster
     first), the board-tool feel (Canvas rail), density (Everything in one
     row) and simplicity (Ten things, then More). A layout can re-home
     controls and change where selecting an object lands, so the catalogue
     is kept small: users should not end up with wildly different
     interfaces. A stored id that is no longer here lands on Default
     (rbnCurrentId). Add to a layout only what its own taxonomy
     demands. */

    {id:'familiar-office-ribbon',
     name:'Familiar ribbon',
     blurb:'PowerPoint-style tabs',
     family:'familiar',
     selTab:'home',
     tabs:[{id:'home',label:'Home'},{id:'insert',label:'Insert'},{id:'design',label:'Design'},{id:'animate',label:'Animate'}],
     groups:[
      /* strays are not folded into this group; they have a group of their
         own at the end of Home */
      {id:'of-slides',label:'Slides',tab:'home',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide']},
      {id:'of-font',label:'Font',tab:'home',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-txcolwrap','fmt-txquick','fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'of-para',label:'Paragraph',tab:'home',
       items:['fmt-bullets','fmt-numbers','fmt-outdent','fmt-indent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'of-draw',label:'Drawing',tab:'home',
       items:['fmt-shapewrap','fmt-radcell','fmt-adjwrap','fmt-fillwrap','fmt-fillcolwrap','fmt-bgquick',
         'fmt-opwrap','fmt-shdwrap','fmt-blendwrap','fmt-stylewrap','fmt-swwrap','fmt-tailwrap','fmt-headwrap','fmt-hszwrap',
         'fmt-bendwrap']},
      {id:'of-pic',label:'Picture',tab:'home',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-imgrefresh','fmt-imglink',
         'fmt-revert','fmt-lockver','fmt-locate','fmt-prov',
         'fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','fmt-parts','et-cell']},
      {id:'of-tbl',label:'Table',tab:'home',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'of-arrange',label:'Arrange',tab:'home',
       items:['fmt-dup','fmt-group','fmt-ungroup','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v',
         'fmt-front','fmt-back','fmt-forward','fmt-backward',
         'fmt-rotwrap','fmt-rotl','fmt-rotr','fmt-arline','fmt-argrid',
         'fmt-samewrap','fmt-mergewrap','fmt-pinwrap']},
      {id:'of-text',label:'Text',tab:'insert',
       items:['tx-strip','dc-maths','dc-md','dc-code','dc-html']},
      {id:'of-illus',label:'Illustrations',tab:'insert',
       items:['et-image','et-media','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','dc-draw','et-table',
         'et-flip','et-clone','et-arrow','et-cancel']},
      {id:'of-furn',label:'Header & footer',tab:'insert',
       items:['dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'of-setup',label:'Slide setup',tab:'design',
       items:['page-strip-frame','lay-drop','dsg-tidy','bg-drop']},
      {id:'of-type',label:'Type',tab:'design',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'of-view',label:'View',tab:'design',
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-full',
         'vw-side','vw-check','vw-morewrap']},
      {id:'of-panes',label:'Panes',tab:'design',
       items:['objects-btn','notes-btn','comments-btn','vw-versions']},
      {id:'of-fx',label:'Effects',tab:'animate',
       items:['anim-strip-frame']},
      {id:'of-seq',label:'Sequence',tab:'animate',
       items:['anim-stagger','anim-together','anim-rule']},
      {id:'of-time',label:'Animations',tab:'animate',
       items:['vw-anim','anim-clear']},
      {id:'of-rest',label:'Everything else',tab:'home',rest:1,items:[]},
     ]},
    {id:'scope-deck-slide-object',
     name:'Presentation, slide, object',
     blurb:'Tabs by what a button changes',
     family:'principles',
     selTab:'object',
     tabs:[{id:'deck',label:'Deck'},{id:'slide',label:'Slide'},{id:'object',label:'Object'}],
     groups:[
      {id:'dk-page',label:'Page setup',tab:'deck',
       items:['page-strip-frame','bg-drop']},
      {id:'dk-furn',label:'Header & footer',tab:'deck',
       items:['dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'dk-type',label:'Text styles',tab:'deck',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'dk-view',label:'View',tab:'deck',rest:1,
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-full',
         'vw-side','vw-morewrap']},
      {id:'dk-panes',label:'Review',tab:'deck',
       items:['vw-versions','notes-btn','comments-btn','vw-check']},
      {id:'sl-slides',label:'Slides',tab:'slide',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide','lay-drop','dsg-tidy']},
      {id:'sl-insert',label:'Insert',tab:'slide',
       items:['tx-strip','et-image','et-media','dc-maths','dc-md','dc-code','dc-html']},
      {id:'sl-draw',label:'Draw',tab:'slide',
       items:['shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','dc-draw','et-table','et-flip','et-clone',
         'et-arrow','et-cancel']},
      {id:'sl-anim',label:'Build order',tab:'slide',
       items:['vw-anim','anim-strip-frame','anim-stagger','anim-together','anim-rule','anim-clear']},
      {id:'ob-arrange',label:'Arrange',tab:'object',
       items:['objects-btn','fmt-dup','fmt-group','fmt-ungroup',
         'fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v','fmt-samewrap','fmt-mergewrap','fmt-pinwrap','fmt-arline','fmt-argrid',
         'fmt-front','fmt-back','fmt-forward','fmt-backward',
         'fmt-rotwrap','fmt-rotl','fmt-rotr']},
      {id:'ob-text',label:'Text',tab:'object',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'ob-para',label:'Paragraph',tab:'object',
       items:['fmt-bullets','fmt-numbers','fmt-indent','fmt-outdent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'ob-colour',label:'Colour',tab:'object',
       items:['fmt-txcolwrap','fmt-txquick','fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'ob-line',label:'Line and shape',tab:'object',
       items:['fmt-stylewrap','fmt-swwrap','fmt-tailwrap','fmt-headwrap','fmt-hszwrap',
         'fmt-bendwrap','fmt-fillwrap','fmt-shapewrap','fmt-radcell','fmt-adjwrap']},
      {id:'ob-source',label:'Figure source',tab:'object',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-lockver','fmt-imgrefresh','fmt-imglink','fmt-replace',
         'fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-locate','fmt-prov','fmt-revert',
         'fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','fmt-parts','et-cell']},
      {id:'ob-table',label:'Table',tab:'object',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
     ]},
    {id:'sources-own-tab',
     name:'Sources tab',
     blurb:'A tab for notebook sources',
     family:'principles',
     selTab:'format',
     tabs:[{id:'slides',label:'Slides'},{id:'sources',label:'Sources'},{id:'format',label:'Format'},{id:'deck',label:'Deck'}],
     groups:[
      {id:'s1-slides',label:'Slides',tab:'slides',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide','lay-drop','dsg-tidy']},
      {id:'s1-anim',label:'Animate',tab:'slides',
       items:['vw-anim','anim-strip-frame','anim-stagger','anim-together','anim-rule','anim-clear']},
      {id:'s1-view',label:'View',tab:'slides',rest:1,
       items:['vw-full','vw-side','vw-morewrap','notes-btn','comments-btn']},
      {id:'s1-link',label:'Notebook link',tab:'sources',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-locate','fmt-prov','fmt-replace',
         'fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-lockver','et-cell']},
      {id:'s1-fresh',label:'Freshness',tab:'sources',
       items:['fmt-imgrefresh','fmt-imglink','fmt-revert','vw-versions',
         'vw-check']},
      {id:'s1-frame',label:'Frame',tab:'sources',
       items:['et-image','et-media','fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar',
         'fmt-parts']},
      {id:'s1-typed',label:'Typed content',tab:'sources',
       items:['tx-strip','dc-maths','dc-md','dc-code','dc-html']},
      {id:'s1-drawn',label:'Drawn content',tab:'sources',
       items:['shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','dc-draw','et-table','et-flip','et-clone',
         'et-arrow','et-cancel']},
      {id:'s1-guides',label:'Guides and layers',tab:'format',
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox',
         'objects-btn']},
      {id:'s1-text',label:'Text',tab:'format',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'s1-para',label:'Paragraph',tab:'format',
       items:['fmt-bullets','fmt-numbers','fmt-outdent','fmt-indent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'s1-colour',label:'Colour',tab:'format',
       items:['fmt-txcolwrap','fmt-txquick','fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'s1-lineshape',label:'Line and shape',tab:'format',
       items:['fmt-stylewrap','fmt-swwrap','fmt-tailwrap','fmt-headwrap','fmt-hszwrap',
         'fmt-bendwrap','fmt-fillwrap','fmt-shapewrap','fmt-radcell','fmt-adjwrap']},
      {id:'s1-arrange',label:'Arrange',tab:'format',
       items:['fmt-dup','fmt-group','fmt-ungroup','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v',
         'fmt-front','fmt-back','fmt-forward','fmt-backward',
         'fmt-rotwrap','fmt-rotl','fmt-rotr','fmt-arline','fmt-argrid',
         'fmt-samewrap','fmt-mergewrap','fmt-pinwrap']},
      {id:'s1-table',label:'Table',tab:'format',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'s1-page',label:'Page',tab:'deck',
       items:['page-strip-frame','bg-drop']},
      {id:'s1-type',label:'Type',tab:'deck',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'s1-furn',label:'Header & footer',tab:'deck',
       items:['dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
     ]},
    {id:'density-everyday-first',
     name:'Everyday first',
     blurb:'15 everyday buttons, the rest in a drawer',
     family:'principles',
     selTab:'format',
     tabs:[{id:'start',label:'Everyday'},{id:'format',label:'Format'},{id:'more',label:'Everything else'}],
     groups:[
      {id:'day-slides',label:'Slides',tab:'start',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-delslide','hm-laywrap',
         'vw-versions']},
      {id:'day-insert',label:'Insert',tab:'start',
       items:['tx-strip','et-image','et-media','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','et-table',
         'et-flip','et-clone','et-arrow','et-cancel']},
      {id:'day-look',label:'Presentation look',tab:'start',
       items:['lay-drop','dsg-tidy','bg-drop','dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit']},
      {id:'day-show',label:'Present',tab:'start',
       items:['vw-full','notes-btn','comments-btn']},
      {id:'day-text',label:'Text',tab:'format',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit','fmt-bullets','fmt-numbers',
         'fmt-outdent','fmt-indent','fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'day-colour',label:'Colour and fill',tab:'format',
       items:['fmt-txcolwrap','fmt-txquick','fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'day-line-shape',label:'Line and shape',tab:'format',
       items:['fmt-shapewrap','fmt-radcell','fmt-adjwrap','fmt-stylewrap','fmt-swwrap',
         'fmt-tailwrap','fmt-headwrap','fmt-hszwrap','fmt-bendwrap','fmt-fillwrap']},
      {id:'day-arrange',label:'Arrange',tab:'format',
       items:['fmt-dup','fmt-group','fmt-ungroup','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v',
         'fmt-front','fmt-back','fmt-forward','fmt-backward',
         'fmt-rotwrap','fmt-rotl','fmt-rotr','fmt-arline','fmt-argrid',
         'fmt-samewrap','fmt-mergewrap','fmt-pinwrap']},
      {id:'day-sources',label:'Frames and sources',tab:'format',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-locate',
         'fmt-prov','fmt-imgrefresh','fmt-imglink','fmt-revert','fmt-lockver',
         'fmt-parts','fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','et-cell']},
      {id:'day-table',label:'Table',tab:'format',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'day-anim',label:'Animation',tab:'format',
       items:['vw-anim','anim-strip-frame','anim-stagger','anim-together','anim-rule','anim-clear']},
      {id:'day-page',label:'Page, header & footer',tab:'more',
       items:['page-strip-frame','dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'day-deck-styling',label:'Presentation styling',tab:'more',
       items:['dsg-scale-down','dsg-scale-up','dsg-restyle','dsg-design-btn','dsg-std',
         'hm-match']},
      {id:'day-maths',label:'Other inserts',tab:'more',
       items:['dc-maths','dc-md','dc-code','dc-html','dc-draw']},
      {id:'day-workspace',label:'Workspace',tab:'more',
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-side',
         'vw-check','objects-btn','vw-morewrap']},
      /* strays go in a group of their own, not in Workspace */
      {id:'day-rest',label:'Everything else',tab:'more',rest:1,items:[]},
     ]},
    {id:'journey-poster-first',
     name:'Poster first',
     blurb:'For one-page posters: guides and Review lead',
     family:'principles',
     selTab:'content',
     tabs:[{id:'page',label:'Page'},{id:'content',label:'Content'},{id:'talk',label:'Talk'}],
     groups:[
      {id:'j3-page',label:'Page',tab:'page',
       items:['page-strip-frame','bg-drop','lay-drop','dsg-tidy']},
      {id:'j3-furniture',label:'Header & footer',tab:'page',
       items:['dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'j3-type',label:'Type',tab:'page',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'j3-guides',label:'Workspace',tab:'page',rest:1,
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-side',
         'vw-morewrap','objects-btn']},
      {id:'j3-proof',label:'Proof and versions',tab:'page',
       items:['vw-check','vw-versions']},
      {id:'j3-insert',label:'Insert',tab:'content',
       items:['tx-strip','et-image','et-media','dc-maths','dc-md','dc-code','dc-html','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line',
         'dc-draw','et-table','et-flip','et-clone','et-arrow','et-cancel']},
      {id:'j3-figures',label:'Figure source',tab:'content',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-imgrefresh','fmt-imglink',
         'fmt-locate','fmt-prov','fmt-revert','fmt-lockver','et-cell']},
      {id:'j3-text',label:'Text',tab:'content',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'j3-para',label:'Paragraph',tab:'content',
       items:['fmt-bullets','fmt-numbers','fmt-outdent','fmt-indent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'j3-fill',label:'Colour and line',tab:'content',
       items:['fmt-txcolwrap','fmt-txquick','fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap',
         'fmt-fillwrap','fmt-stylewrap','fmt-swwrap','fmt-tailwrap','fmt-headwrap','fmt-hszwrap',
         'fmt-bendwrap','fmt-shapewrap','fmt-radcell','fmt-adjwrap']},
      {id:'j3-arrange',label:'Arrange',tab:'content',
       items:['fmt-dup','fmt-group','fmt-ungroup','fmt-parts',
         'fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v',
         'fmt-front','fmt-back','fmt-forward','fmt-backward','fmt-rotwrap','fmt-rotl',
         'fmt-rotr','fmt-arline','fmt-argrid','fmt-samewrap','fmt-mergewrap','fmt-pinwrap']},
      {id:'j3-table',label:'Table',tab:'content',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'j3-slides',label:'Slides',tab:'talk',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide']},
      {id:'j3-buildorder',label:'Build order',tab:'talk',
       items:['vw-anim','anim-stagger','anim-together','anim-rule','anim-clear']},
      {id:'j3-effects',label:'Effects',tab:'talk',
       items:['anim-strip-frame']},
      {id:'j3-delivery',label:'Delivery',tab:'talk',
       items:['notes-btn','comments-btn','vw-full']},
     ]},
    {id:'density-one-row',
     name:'Everything in one row',
     blurb:'No tabs, one row',
     family:'principles',
     selTab:'all',
     tabs:[{id:'all',label:'All tools'}],
     groups:[
      {id:'one-slides',label:'Slides',tab:'all',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide','lay-drop','dsg-tidy','page-strip-frame','bg-drop','dc-wmark',
         'dc-head','dc-foot','dc-nums','dc-pzlabel','vw-versions']},
      {id:'one-insert',label:'Insert and sources',tab:'all',
       items:['tx-strip','et-image','et-media','dc-maths','dc-md','dc-code','dc-html','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line',
         'dc-draw','fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref','fmt-locate',
         'fmt-prov','fmt-imgrefresh','fmt-imglink','fmt-revert','fmt-lockver',
         'fmt-parts','fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','et-cell',
         'et-table','et-flip','et-clone','et-arrow','et-cancel']},
      {id:'one-text',label:'Text',tab:'all',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std','fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-font',
         'fmt-szwrap','fmt-smaller','fmt-bigger','fmt-bold',
         'fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear','fmt-eqedit','fmt-eqnum','fmt-mdedit',
         'fmt-bullets','fmt-numbers','fmt-outdent','fmt-indent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'one-shape',label:'Shape and colour',tab:'all',
       items:['fmt-shapewrap','fmt-radcell','fmt-adjwrap','fmt-stylewrap','fmt-swwrap',
         'fmt-tailwrap','fmt-headwrap','fmt-hszwrap','fmt-bendwrap','fmt-fillwrap','fmt-txcolwrap','fmt-txquick',
         'fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'one-arrange',label:'Arrange',tab:'all',
       items:['fmt-dup','fmt-group','fmt-ungroup','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v',
         'fmt-front','fmt-back','fmt-forward','fmt-backward',
         'fmt-rotwrap','fmt-rotl','fmt-rotr','fmt-arline','fmt-argrid',
         'fmt-samewrap','fmt-mergewrap','fmt-pinwrap']},
      {id:'one-table',label:'Table',tab:'all',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'one-view',label:'Animate and view',tab:'all',rest:1,
       items:['vw-anim','anim-strip-frame',
         'anim-stagger','anim-together','anim-rule','anim-clear','vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers',
         'vw-grid','vw-guides','vw-guidebox','vw-full','vw-side',
         'vw-check','objects-btn','notes-btn','comments-btn','vw-morewrap']},
     ]},
    {id:'web-canvas-rail',
     name:'Canvas rail',
     blurb:'Whiteboard-style tool rail',
     family:'web',
     selTab:'mi-sel',
     tabs:[{id:'mi-rail',label:'Tools'},{id:'mi-sel',label:'Selection'},{id:'mi-board',label:'Board'}],
     groups:[
      {id:'mi-create',label:'Create',tab:'mi-rail',rest:1,
       items:['tx-strip','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','et-arrow','dc-draw',
         'et-cancel']},
      {id:'mi-place',label:'Place',tab:'mi-rail',
       items:['et-cell','et-image','et-media','et-table','et-flip','et-clone','dc-maths','dc-md','dc-code','dc-html',
         'dc-md']},
      {id:'mi-frames',label:'Frames',tab:'mi-rail',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-laywrap','hm-match',
         'hm-delslide']},
      {id:'mi-bub-text',label:'Text',tab:'mi-sel',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'mi-bub-para',label:'Lists',tab:'mi-sel',
       items:['fmt-bullets','fmt-numbers','fmt-outdent','fmt-indent',
         'fmt-lhwrap','fmt-parawrap','fmt-boxwrap']},
      {id:'mi-bub-colour',label:'Colour',tab:'mi-sel',
       items:['fmt-txcolwrap','fmt-txquick','fmt-fillcolwrap','fmt-bgquick','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'mi-bub-style',label:'Style',tab:'mi-sel',
       items:['fmt-stylewrap','fmt-fillwrap','fmt-swwrap',
         'fmt-tailwrap','fmt-headwrap','fmt-hszwrap','fmt-bendwrap','fmt-shapewrap','fmt-radcell','fmt-adjwrap']},
      {id:'mi-bub-order',label:'Order',tab:'mi-sel',
       items:['fmt-front','fmt-forward','fmt-backward','fmt-back',
         'fmt-group','fmt-ungroup','fmt-dup']},
      {id:'mi-bub-place',label:'Position',tab:'mi-sel',
       items:['fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v','fmt-arline','fmt-argrid',
         'fmt-samewrap','fmt-mergewrap','fmt-pinwrap','fmt-rotwrap','fmt-rotl','fmt-rotr']},
      {id:'mi-bub-fig',label:'Figure',tab:'mi-sel',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-imgrefresh','fmt-imglink','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref',
         'fmt-locate','fmt-prov','fmt-revert','fmt-lockver',
         'fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','fmt-parts']},
      {id:'mi-bub-tbl',label:'Table',tab:'mi-sel',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'mi-canvas',label:'Canvas',tab:'mi-board',
       items:['lay-drop','dsg-tidy','page-strip-frame','bg-drop','vw-versions']},
      {id:'mi-furn',label:'Furniture',tab:'mi-board',
       items:['dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'mi-type',label:'Type',tab:'mi-board',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'mi-view',label:'View',tab:'mi-board',
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-full',
         'vw-side','vw-check','vw-morewrap']},
      {id:'mi-panes',label:'Panes',tab:'mi-board',
       items:['objects-btn','notes-btn','comments-btn']},
      {id:'mi-play',label:'Play',tab:'mi-board',
       items:['vw-anim','anim-strip-frame','anim-stagger','anim-together','anim-rule','anim-clear']},
     ]},
    {id:'radical-ten-then-more',
     name:'Ten things, then More',
     blurb:'Ten buttons, the rest under More',
     family:'radical',
     selTab:'tt-fmt',
     tabs:[{id:'tt-start',label:'Start'},{id:'tt-fmt',label:'Format'},{id:'tt-more',label:'More'}],
     groups:[
      {id:'tt-slides',label:'Slides',tab:'tt-start',
       items:['hm-newslide','hm-dupslidewrap','hm-version','hm-main','hm-delslide']},
      {id:'tt-add',label:'Add',tab:'tt-start',
       items:['et-cell','tx-strip','et-image','et-media']},
      {id:'tt-look',label:'Look',tab:'tt-start',
       items:['lay-drop','dsg-tidy','bg-drop']},
      {id:'tt-show',label:'Show',tab:'tt-start',
       items:['vw-full','notes-btn','comments-btn']},
      {id:'tt-text',label:'Text',tab:'tt-fmt',
       items:['fmt-font','fmt-szwrap','fmt-smaller','fmt-bigger',
         'fmt-bold','fmt-ital','fmt-under','fmt-strike','fmt-casewrap','fmt-clear',
         'fmt-txcolwrap','fmt-txquick','fmt-stylewrap-tx','fmt-tfxwrap','lb-tfxwrap','fmt-bullets',
         'fmt-numbers','fmt-indent','fmt-outdent','fmt-lhwrap',
         'fmt-parawrap','fmt-boxwrap','fmt-eqedit','fmt-eqnum','fmt-mdedit']},
      {id:'tt-col',label:'Colour',tab:'tt-fmt',
       items:['fmt-fillcolwrap','fmt-bgquick','fmt-fillwrap','fmt-opwrap','fmt-shdwrap','fmt-blendwrap']},
      {id:'tt-place',label:'Place',tab:'tt-fmt',
       items:['fmt-dup','fmt-alignwrap',
         'al-left','al-top','al-hcenter','al-vmiddle','al-right','al-bottom',
         'al-gaps-h','al-gaps-v','fmt-front','fmt-back',
         'fmt-group','fmt-ungroup','fmt-samewrap','fmt-mergewrap','fmt-pinwrap','fmt-forward',
         'fmt-backward','fmt-rotwrap','fmt-rotl','fmt-rotr','fmt-arline',
         'fmt-argrid']},
      {id:'tt-fig',label:'Figure',tab:'tt-fmt',
       items:['fmt-figures','fmt-flip-imgs','fmt-flip-proj','fmt-flip-pages','fmt-flip-own','fmt-imgrefresh','fmt-imglink','fmt-replace','fmt-caption','fmt-alt','fmt-captie','fmt-capnum','fmt-capuntie','fmt-capref',
         'fmt-locate','fmt-prov','fmt-revert','fmt-lockver',
         'fmt-tablewrap','fmt-chartwrap','fmt-mediawrap','fmt-cropwrap','fmt-picwrap','fmt-lockar','fmt-parts']},
      {id:'tt-tbl',label:'Table',tab:'tt-fmt',
       items:['fmt-tbl-rowplus','fmt-tbl-rowminus','fmt-tbl-colplus',
         'fmt-tbl-colminus','fmt-tbl-merge','fmt-tbl-splitwrap',
         'fmt-tbl-fillwrap','fmt-tbl-stylewrap','fmt-tbl-head',
         'fmt-tbl-grid']},
      {id:'tt-shape',label:'Shape',tab:'tt-fmt',
       items:['fmt-shapewrap','fmt-radcell','fmt-adjwrap','fmt-stylewrap','fmt-swwrap',
         'fmt-tailwrap','fmt-headwrap','fmt-hszwrap','fmt-bendwrap']},
      {id:'tt-ins',label:'Insert',tab:'tt-more',
       items:['et-table','et-flip','et-clone','shape-all','shape-strip-frame','icon-strip-frame','dc-diagram','dc-line','et-arrow',
         'dc-draw','dc-maths','dc-md','dc-code','dc-html','et-cancel']},
      {id:'tt-lay',label:'Slides',tab:'tt-more',
       items:['hm-laywrap','hm-match']},
      {id:'tt-page',label:'Page',tab:'tt-more',
       items:['page-strip-frame','dc-wmark','dc-head','dc-foot','dc-nums','dc-pzlabel']},
      {id:'tt-type',label:'Type',tab:'tt-more',
       items:['dsg-sets','dsg-cites','dsg-stylewrap','dsg-tokens','dsg-layout','tx-autocorrect','tx-link','tx-ref','dsg-kit','dsg-scale-down','dsg-scale-up',
         'dsg-restyle','dsg-design-btn','dsg-std']},
      {id:'tt-anim',label:'Animate',tab:'tt-more',
       items:['vw-anim','anim-strip-frame','anim-stagger','anim-together','anim-rule','anim-clear']},
      {id:'tt-rest',label:'The rest',tab:'tt-more',rest:1,
       items:['vw-sorter','vw-scroll','vw-scroll-lines','vw-scroll-dir','vw-scroll-rail','vw-rulers','vw-grid','vw-guides','vw-guidebox','vw-side',
         'vw-morewrap','objects-btn','vw-check','vw-versions']},
     ]}
  ];
