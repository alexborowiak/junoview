"""Three more entrances, motion that keeps going, highlight builds and two
more page turns.

Driven in Chromium: Typewriter on the title typed "Southern He" 150ms after
the click and finished whole; Float put .an-move-bob on the item in the show
and nothing on it in the editor.
"""

from __future__ import annotations

from junoview.notebook.deck_schema import ANNOT_COMMON


def test_the_effect_table_has_the_three_new_ways_in(out):
    assert "['slide','Fly in','L'],['turn','Page turn','P']," in out
    assert "['type','Typewriter','T']];" in out
    # each has a literal icon (the icon contract scans for these)
    for t, ic in (("slide", "flyin"), ("turn", "pageturn"),
                  ("type", "typewriter")):
        assert f"if(t==='{t}') return bic('{ic}');" in out, t
    # the keyframes obey the two rules: individual properties, no `to`
    assert "@keyframes anIn-slide{from{opacity:0;translate:-60px 0}}" in out
    assert "@keyframes anIn-turn{from{opacity:.2;scale:.05 1}}" in out
    # the pane names an effect off the same table, with no list of its own
    assert "      var w='';SEQ_FX.forEach(function(f){if(f[0]===t) w=f[1];});" in out


def test_the_typewriter_types_in_place_and_puts_every_word_back(out):
    assert "  function typeInto(el,part){" in out
    assert "  function typeStop(){" in out
    # the model is never split: text nodes are emptied and refilled
    assert "document.createTreeWalker(root,NodeFilter.SHOW_TEXT)" in out
    assert "    typeRun.nodes.forEach(function(n){n.node.textContent=n.text;});" in out
    # a pace you can watch (30 a second), bounded at four seconds
    assert "  var TYPE_TICK=33,TYPE_MAX_MS=4000,TYPE_MIN_MS=1200;" in out
    assert ("    var per=Math.max(1,Math.ceil(total/(TYPE_MAX_MS/TYPE_TICK))),"
            "shown=0;") in out
    # words only -- on anything else it plays as a fade
    assert "            atype=(atype==='type'&&ba.k!=='text')?'fade':atype;" in out
    assert ("            if(atype==='type'&&typeof typeInto==='function'\n"
            "               &&!(typeof storyPaint!=='undefined'&&storyPaint))\n"
            "              typeInto(el,(typeof textBy==='function'&&textBy(ba)\n"
            "                &&(!ba.anim.hl||ba.anim.hl===2))?Math.max(0,firstAt)\n"
            "                :undefined);") in out
    # each later bullet types on its own click; whichever piece arrives with
    # the box types first, not always bullet one
    assert "              if(jp===sp&&(firstAt<0||j<firstAt)) firstAt=j;" in out
    assert "                typeInto(el,j);" in out
    # a stale run is stopped when the element leaves the page
    assert "      if(!el.isConnected){typeStop();return;}" in out


def test_motion_keeps_going(out):
    # every movement is on the shelf, built from the panel's own MOTIONS list
    # beside the four markup tiles, so the button always has a readout
    assert "  var MOTION_FX=[['','None']];" in out
    assert "    MOTIONS.forEach(function(m){MOTION_FX.push([m[0],m[1],m[4]]);});" in out
    assert ("        b.type='button';b.className='fx-tile';"
            "b.id='anim-move-'+pr[0];") in out
    for cid in ("anim-move-none", "anim-move-wobble", "anim-move-bob",
                "anim-move-pulse"):
        assert f'id="{cid}"' in out, cid
    # the Animation panel's Configure tab is its way in; the group stays in
    # the page (data-tab="panel" is no tab) for ribbon layouts
    assert '<span class="rbn-grp rbn-motion rbn-compact" data-tab="panel"' \
        in out
    # Motion is rung 4; Leaves early keeps rung 3
    assert ".rbn-motion{order:4;}" in out
    # the class goes on in a pass of its own, in the editor too
    assert "    if(s.annots&&s.annots.some(function(a){" in out
    assert "          el.classList.add('an-move-'+ma.motion);" in out
    # and the numbers on it
    assert "          if(typeof motionPaint==='function') motionPaint(el,ma);" \
        in out
    # infinite keyframes on individual properties, so a rotation survives;
    # the amplitude is a number the keyframe multiplies by
    assert ("@keyframes an-wobble{0%,100%{rotate:calc(-2.5deg * "
            "var(--mo-amp,1))}") in out
    assert ".an-move-bob{animation:an-bob 2.6s ease-in-out infinite;}" in out
    # written down
    assert "motion" in ANNOT_COMMON
    # booted from the boot sequence, never mid-file
    assert "  motionBoot();" in out


def test_highlight_lights_a_piece_instead_of_hiding_the_rest(out):
    assert 'id="anim-by-hl"' in out
    # a box with no entrance gets one on the way
    assert "        var an=ensureAnim(s,a,no);if(!an.by) an.by='para';" in out
    assert "        else if(highlight) an.hl=1; else delete an.hl;" in out
    # whole-box takes the highlight with it: no pieces, nothing to light
    assert ("        else if(a.anim){delete a.anim.by;delete a.anim.hl;"
            "delete a.anim.parts;}") in out
    # the renderer keeps every piece visible and marks the current one,
    # except Appear + highlight, which hides what is to come
    assert ("              pe.style.visibility=(wait&&(!hl||hlIn))"
            "?'hidden':'';") in out
    assert "                pe.classList.toggle('an-hl',jp===revealCount-1);" in out
    assert "                pe.classList.toggle('an-hl-wait',wait);" in out
    # the highlight is configured by the lit piece's look and the rest's
    assert ("                pe.classList.toggle('an-hl-rest',"
            "jp!==revealCount-1);") in out
    # keyed on the attribute alone, so the pane's sample shares it
    assert '[data-hlrest="blur"] .an-part.an-hl-rest{filter:blur(2.5px);' in out
    # the colour and the size are the box's own variables; the accent the
    # audience sees is the deck's (--sl-accent), not the editor's scheme
    assert ".an-part.an-hl{color:var(--hl-col,var(--sl-accent,#39a9c0));" in out
    # unit and behaviour are separate strips. The mode has three choices, so
    # it takes the standard three-choice width; the two-tile width ran
    # Highlight only under the next section
    assert ".strip-frame>#anim-textmode-strip.trans-strip{" not in out
    assert ("#rbn-shelf-body .strip-frame>.fx-strip.fx-strip{"
            "width:max-content;") in out


def test_a_flip_book_page_can_turn_or_push(out):
    assert "    ['turn','Page turn'],['push','Push']];" in out
    assert 'id="anim-flip-turn"' in out and 'id="anim-flip-push"' in out
    assert "@keyframes fturn-push{from{transform:translateX(100%);}" in out
    assert "  transform:perspective(900px) rotateY(-85deg);}" in out


def test_a_focus_is_a_click_of_its_own(out):
    """A focus is a peer of `anim`, like the exit: it claims a stop, plays on
    that one stop, and the next click puts the slide back. Three effects, one
    ribbon strip, a section in the Configure panel with the click it goes on,
    a row in the Order tab, and Remove all clears it."""
    assert "  function animFocus(a){" in out
    assert "  function animFocusing(s,a){" in out
    assert "    return revealCount===sp+1;" in out
    # the model: at + fx, fx one of the three
    assert "  var FOCUS_FX=[" in out
    for fx in ("['spot','Blur the rest',", "['zoom','Zoom in',", "['lens','Magnify',"):
        assert fx in out
    # a claim on a stop, and the next free order counts it
    assert "      if(f&&!(f.at in seen)) seen[f.at]=1;\n" in out
    assert "      var f=animFocus(a); if(f&&f.at>mx) mx=f.at;" in out
    # painted by the reveal pass on its stop; the stage zoom settles after
    assert "          focusPaint(layer,el,ba);" in out
    assert "    if(typeof focusSettle==='function') focusSettle(layer);" in out
    # the three paints. A later click may clear focus before the queued
    # frame runs.
    assert "&&layer.getAttribute('data-focus')==='spot')" in out
    assert "          layer.classList.add('an-spotlit');" in out
    assert "&&layer.getAttribute('data-focus')==='zoom')" in out
    assert "          stage.style.transform=tf;" in out
    assert "      c.classList.add('an-lens');" in out
    # the ribbon strip, four wide; explicit Preview, caption wears the click
    assert 'id="anim-focus-strip"' in out
    for k in ("none", "spot", "zoom", "lens"):
        assert f'id="anim-focus-{k}"' in out
    assert ".strip-frame>#anim-focus-strip.trans-strip{" in out
    assert "      say.textContent=f?('on click '+(((sp==null?st:sp)|0)+1)):'';" in out
    assert "  function focusPreview(fx){" in out
    # the panel's section and its when-rows; the Order tab's row; Remove all
    assert "    cfgHead(host,'on a later click');" in out
    assert "    cfgChip(row,bic('locate'),'On a click of its own',own," in out
    # the Order tab lists a focus as a row of the click it is on, named like
    # any other row; its tag says Run the code
    assert "        return (FOCUS_FX.filter(function(p){" in out
    assert ("      var f=animFocus(a); if(f) put(steps.map[f.at],"
            "{i:i,k:'focus'});") in out
    assert "        if(animFocus(a)){delete a.focus;nf++;}" in out
    # the show's CSS: the rest soften, the stage moves, the lens floats
    assert ".annot-layer.an-spotlit .an-item:not(.an-spot):not(.an-lens){" in out
    assert ".deck-stage{transition:transform .55s cubic-bezier(.2,.7,.2,1);}" in out
    assert ".an-item.an-lens{pointer-events:none;z-index:30;opacity:0;" in out
    assert "  focusBoot();                /* focus, on its click */" in out


def test_a_figure_arrives_panel_by_panel(out):
    """A grid of covers in the page's colour over a figure or a picture, one
    lifted per click. The model is never cut: the covers are drawn at render
    time like the text pieces, and every panel is a click on the one plan."""
    assert "  function panelsOf(a){" in out
    assert "    if(a.k!=='cell'&&a.k!=='image') return null;" in out
    assert ("    var m=/^([1-6])x([1-6])$/.exec("
            "String(a.anim.grid||'2x1'));") in out
    assert "  function pieceCount(a){" in out
    assert "  function panelCovers(el,a,bg){" in out
    assert "  function panelPaint(el,a,s,st,plan,editing,storyK){" in out
    # the plan counts panels the way it counts bullets, through pieceClaims,
    # which asks pieceCount
    assert "    var n=(typeof pieceCount==='function')?pieceCount(a)" in out
    assert "    var pst=pieceSteps(slideBuildSteps(s),a);" in out
    # painted in the editor (faint, numbered) and in the show (lifted per click)
    assert ("          if(typeof panelPaint==='function') "
            "panelPaint(el,ba,s,st,plan,true,storyK);") in out
    assert ("          if(typeof panelPaint==='function') "
            "panelPaint(el,ba,s,st,plan,false,null);") in out
    assert "      var covered=(!editing&&mode==='view'&&jp>=revealCount)" in out
    # the strip of grids beside the text strip, the panel's chips and sliders
    assert 'id="anim-panels-strip"' in out
    assert ("    var PANEL_GRIDS=[['1x1','Whole figure',"
            "'On one click, all of it'],") in out
    assert "      if(pf) pf.hidden=armed||!st.fig;" in out
    assert ("      if(lab) lab.textContent=st.fig?"
            "'Panel sequence':'Text sequence';") in out
    assert ("        cfgRange(host,'Across',g.c,1,6,1,"
            "function(v){return String(v);},") in out
    # the Order tab names the panels and the story strip counts them; a panel
    # is a row of its own, on the click it is on
    assert ("        return 'Panel '+(cl.j+1)+' of '+(g?g.c*g.r:'?')"
            "+', '") in out
    assert ("            arr.push(words[j]?('\\u2022 '+words[j])\n"
            "              :('panel '+(j+1)+' of '+annotLabel(a)));") in out
    # the CSS: covers down in the show, outlines in the editor
    assert ".an-cover.on{display:flex;}" in out
    assert (".an-cover.an-cover-edit{display:flex;"
            "background:transparent!important;") in out


def test_a_clone_can_be_added_with_nothing_selected(out):
    """Add a clone needs a clone selected, and on another slide there is
    none: Images > Place > Clone lists the sets and puts one here."""
    assert 'id="et-clone"' in out
    assert "  function cmpPickMenu(btn){" in out
    assert "  function cmpDoorSync(){" in out
    assert "        var k=cmpPlace(c.id,null,cur,null,false);" in out
    # greyed until a set exists; wakes with the first set and on every render
    assert ("    cmpDoorSync();   /* the Clone... entry wakes with the "
            "first set */") in out
    assert ("      if(mode==='edit'&&typeof cmpDoorSync==='function') "
            "cmpDoorSync();") in out
    # the ribbon layouts keep it beside the flip book
    assert "'et-flip','et-clone'" in out
    # Home: Save version last; the flip book's doors say what they add
    assert ".rbn-vers{order:9;}" in out
    assert ' Notebook figure</button>' in out


def test_the_editor_asks_its_own_questions(out):
    """The editor asks its own questions. One dialog on the .aa-dlg shell
    replaces the browser's native prompt(), and the word prompt( appears
    nowhere in the deck's code but its comment."""
    assert "  function askText(o,cb){" in out
    assert 'id="ask-dlg"' in out and 'id="ask-in"' in out and 'id="ask-area"' in out
    # its keys are its own even over a menu: window capture, before the
    # overlay owner's document capture
    assert ("    window.addEventListener('keydown',function(e){"
            "\n      if(dlg.hidden) return;") in out
    # the old box is gone from the editor: every prompt( left in deck.js
    # is inside a comment
    from junoview import assets
    deck = assets.deck_js()
    body = "\n".join(ln for ln in deck.split("\n")
                     if not ln.lstrip().startswith(("*", "/*", "//")))
    assert "prompt(" not in body
    # the layout's word is the ribbon's, not "arrangement"
    assert "Call this arrangement" not in out
    assert "label:'Call this layout'" in out


def test_presenter_view_from_inside_the_show_and_late_from_the_presenter(out):
    """The presenter window can be opened from inside the show, and the
    presenter view has Running late."""
    assert 'id="talk-presenter"' in out
    assert "    if(k==='n'||k==='N'){" in out
    assert "      if(typeof openPresenter==='function') openPresenter();" in out
    assert "+'<button class=\"jvp-b\" id=\"jvp-late\" aria-pressed=\"false\">'" in out
    assert "    else if(msg.do==='late'){" in out
    assert "      lb2.textContent=lateOn?'Running late: on':'Running late';" in out


def test_which_version_is_a_chooser_on_the_present_tab(out):
    """The Present tab has a compact version chooser, one tile per version,
    built from the same list as the Play menu; one sync redraws both."""
    assert 'id="pr-version-strip"' in out and 'id="pr-newversion"' in out
    assert ".rbn-version{order:2;}" in out
    assert "    function versionStripSync(){" in out
    assert "    cutsSync=function(){syncCuts();versionStripSync();};" in out
    # the stub is declared before the menu's sub-IIFE assigns it
    assert out.index("  var cutsSync=function(){};") < out.index(
        "    cutsSync=function(){syncCuts();versionStripSync();};")
    # renameCut and renderFilm redraw both doors
    assert "    cutsSync();" in out
    assert "    if(typeof cutsSync==='function') cutsSync();" in out


def test_a_master_is_chosen_from_swatches_and_pressed_runs(out):
    """The master panel picks a background from swatches and chooses
    Furniture / Corner from a list, rather than typing a hex into a prompt
    or cycling by clicking a row."""
    assert "        bgChips(chips,m.bg||'',function(v){" in out
    assert "        opt(run,'None',!m.cmp,'Nothing behind the slides'," in out
    assert "          none.textContent='Clone an object to use it here';" in out
    assert "          lab3.textContent='where it sits';" in out
    assert "Click to cycle through the deck" not in out


def test_background_is_on_the_row_with_the_colour_menu(out):
    """Background is on the row: Page colour (the colour menu every box has),
    Border, and Apply to with a range."""
    assert '<span class="rbn-grp rbn-slide" data-tab="design"' in out
    assert 'id="bg-colour-btn"' in out and 'id="bg-border-btn"' in out
    assert 'id="bg-scope"' in out and 'id="bg-range"' in out
    assert 'data-sc="this"' in out and 'data-sc="range"' in out
    assert "  function bgSync(){" in out
    assert ("      if(mode==='edit'&&typeof bgSync==='function') bgSync();") in out
    # the menu is the colour menu's: recent, deck, standard, the picker
    assert "    bgColourRows(m,own,true);" in out
    assert "    cpMountInline(m,'for');" in out
    # a range is typed as an export's is
    assert "var inp=$('#bg-range'),rg=exportRangeParse(inp?inp.value:'');" in out
    # the border's colours say their names
    assert "  var BG_BORDER_COLS=[['#39a9c0','Teal'],['#ff6b57','Coral']," in out
    assert "Use on all slides</button>" not in out
    assert 'id="bg-run-this"' not in out and 'id="bg-push"' not in out


def test_the_type_and_colour_model_after_the_second_pass(out):
    """The styles model: heading, type and colour behaviour."""
    # a heading-styled box wears the deck's Heading text colour
    assert "             &&isHeadingStyle(a.style))?' an-head':'');" in out
    assert ".an-text.an-head{color:var(--tk-heading,#f0f6fa);}" in out
    # the resolver's defaults follow the page
    assert "  function tokDefaults(){" in out
    assert "    var dd=tokDefaults();" in out
    # the quiet greys are the role
    assert "    caption:{label:'Caption',    size:1.7, i:1, color:'@quiet'}" in out
    assert "      :{x:50,y:58,size:2.6,color:'@quiet'};" in out
    assert "color:'#9aa8b4'" not in out and "color:'#7f93a4'" not in out
    # a renamed built-in keeps its name through +, Bigger, a set and an update
    assert ("            over.label=d.label;   "
            "/* the name you gave it stays */") in out
    assert "      over.label=d.label;" in out
    assert "      if(STYLE_DEFAULTS[k]) o.label=styleDef(k).label;" in out
    # Save as ... style, on the row, goes through the one promoter
    assert "      promoteStyleFromBox(a,true);" in out
    # the colour inputs show what a deck colour resolves to
    assert ("      ci.value=(v&&v!=='none'&&/^#[0-9a-f]{6}$/i.test(rv))"
            "?rv:fallback;") in out
    # the check resolves the page's ink through the resolver
    assert "  function stdInk(){\n    return tokVal('@ink');\n  }" in out
    assert "    var a=rgbOf(tokVal(c1)),b=rgbOf(tokVal(c2));" in out
    assert ("        if(inner.mode===stdInk()) delete a.color; "
            "else a.color=inner.mode;}") in out


def test_selection_and_object_after_the_second_pass(out):
    """Selection and Object-tab behaviour."""
    # a typed X/Y/W/H is a committed edit, so a place-linked set follows. It
    # is committed once when the field is left, and only if typing wrote
    # something (geoCommit)
    assert ("    /* a committed edit, like the end of a drag: markDirty pushe"
            "s the") in out
    assert "    el.addEventListener('blur',geoCommit);" in out
    # a duplicate of a place-linked clone is a free object
    assert "        delete cp.cmp;delete cp.ci;delete cp.cinst;freed++;}" in out
    # one answer for the whole selection: B/I/U/S and the lock
    assert "  function setFromPrimary(key){" in out
    assert "    var pin=!(a0&&lockMode(a0)==='pos');" in out
    # the ribbon's lock readout follows the menu and the pane
    assert "    showFmt();" in out
    assert "showFmt();   /* refreshes the ribbon's readout */" in out
    # a hidden thing is not selected
    assert "      if(flag==='hide'&&a2.hide&&selSet.indexOf(i)>=0){" in out
    # Escape ends a text edit, and leaves no words lit
    assert "          sgE.removeAllRanges();\n        el.blur();return;}" in out
    # a contextual tab keeps you; the way back is the tab you chose
    assert ("    if(wantTab&&!ctxNow&&activeTab()!==tabCarriedTo) "
            "tabBeforeSel=activeTab();") in out
    assert "      if(activeTab()===ctxTab&&tabHasContent(ctxTab)) wantTab='';" in out


def test_overlays_and_escape_after_the_second_pass(out):
    """Escape reaches the thing that is open, and every transient surface is
    on the one owner."""
    # a modal dialog takes Escape before the ladder steps; the open box of
    # those three kinds is found by escDlgUp from the boxes themselves, not
    # by a page-wide selector
    assert "      var dlgUp=escDlgUp();" in out
    assert "escDlgs=$$('.aa-dlg,.eq-dlg,.ts-dlg');" in out
    # a context menu's Escape is in capture, like the overlay owner's
    assert "      document.addEventListener('keydown',esc,true);" in out
    # picks close through the owner
    assert "      overlayHide(menu);" in out
    # a Fill chip's pick (No fill, Tint, Solid) closes through the owner; a
    # gradient chip keeps the menu open, drawn again in place so the stops
    # show
    assert ("        e.stopPropagation();fn();\n"
            "        if(keep&&cpDoors.fill) cpDoors.fill.redraw(") in out
    assert "        else overlayHide(menu);});" in out
    # the audience drawer and the find pop are on the stack
    assert "      overlayShow($('#deck-pres-open')||null,d);" in out
    assert "overlayShow($('#rbn-search-in')||null,pop);" in out
    # the theme menu closes the deck's menus first, and keeps its Escape
    assert "      window.SemApp.deckOverlayCloseAll();" in out
    assert "  window.SemApp.deckOverlayCloseAll=function(){" in out
    # the map's find field clears before the map closes
    assert "      if(fi&&document.activeElement===fi&&fi.value){" in out


def test_saving_and_export_after_the_second_pass(out):
    """Saving and export."""
    # the readout says where this deck's last write went, in the app too
    assert "  var saveWhere='';" in out
    assert "    if(saveWhere) return saveWhere;" in out
    assert "      if(saveKind==='manual'&&saveStamp){" in out
    assert "    saveStamp=null;saveKind='';saveWhere='';" in out
    # a browser-kept deck is not a draft; the tooltips follow the target,
    # judged by the deck's own home, not the one on screen (draftOk: whether
    # a draft loads, asked once per draft written)
    assert "      draft:draftOk(name)&&w.kind!=='browser'&&w.kind!=='file'," in out
    assert "  function targetPhrase(){" in out
    assert "    if(typeof renderAutosaveItem==='function') renderAutosaveItem();" in out
    # Discard reverts or asks; Delete asks; reopen always reopens
    assert "has no saved copy to go back " in out
    assert "  function fileRestore(txt,forName,force){" in out
    assert "          if(!fileRestore(txt,nm,true)){" in out
    # the .pptx says the page's words and the numbers; the tallies count sources
    assert "        var _pg=textPage(a,_pn<0?0:_pn);" in out
    assert "          :figSubst(_pg.t,a,note.figs);" in out
    assert "        flipForce=ent.f;" in out
    # Markdown and rich boxes travel as runs; a link is named
    assert "    if(note.links) lost.push(note.links+' link'" in out
    assert "  function pptxParasFromHtml(html,pre){" in out
    assert "            ti.paras=paras;" in out


def test_the_frame_after_the_second_pass(out):
    """The frame: popovers and the title row."""
    # a folded door's popover fits the window and its row wraps
    assert "  max-width:calc(100vw - 16px);box-sizing:border-box;}" in out
    assert ".rbn-foldmenu .rbn-row{height:auto;display:flex;flex-wrap:wrap;" in out
    # the strays of a layout have a group of their own
    assert "      {id:'of-rest',label:'Everything else',tab:'home',rest:1," in out
    assert "      {id:'day-rest',label:'Everything else',tab:'more',rest:1," in out
    assert "      {id:'of-slides',label:'Slides',tab:'home',\n" in out
    # a version row says why it exists, once
    assert "          var kind=v.why||'';" in out
    # the tour scrolls to its target, picks the visible selector, counts
    # the steps it will show
    assert "  function tourEl(step){" in out
    assert "  function tourVisible(){" in out
    assert "        try{tel.scrollIntoView({block:'center'});}catch(err){}" in out
    # New is a row of File (the title row's first button) rather than of the
    # tab row, and in the side panel while the files are a list; the first
    # visible one wins
    assert "    {sel:'#app-file,#pr-newbtn',title:'Build presentations'," in out


def test_the_small_ends_of_the_second_pass(out):
    """Small fixes in the editor."""
    # [7] Bring to front / Send to back at the end says so
    assert "      toast(front?'Already in front of everything on this page'" in out
    # a Layers group is organisation, never geometry
    assert "      if(a.grp!=null&&inGroup!==a.grp){" not in out
    assert "    toast(idxs.length+' objects grouped in Layers. Each still " \
        "moves on its '" in out
    assert "    toast('Ungrouped '+ng+' objects');" in out
    assert "  function selIsOneGroup(){" in out
    assert "    return false;" in out
    assert "    show('#fmt-group',nSel>=2&&!selIsOneGroup());" in out
    assert ".deck.editing .an-grpframe{" not in out
    # [30] a fully locked item's lock button is disabled and says where
    #      the lock comes off; Duplicate says why not
    assert "    show('#fmt-lock',isNum,isNum&&lockMode(a)==='pos');" in out
    assert "      lkB.disabled=full;" in out
    assert "      if(held) toast(held===1?'That item is fully locked" in out
    # [14] the thin bar: one height, the cheap rung first, no geometry
    #      transition under the fitter, the bar's children watched
    assert (".deck-qat .dbtn,.deck-qat .qat-name,.deck-qat .qat-nameedit{\n"
            "  height:var(--rbn-btn-h);box-sizing:border-box;") in out
    assert ".deck-qat.qat-c1 .qat-short{display:inline;}" in out
    assert ".deck-qat.qat-c2 .deck-status{display:none;}" in out
    assert ".deck-qat.qat-c1 .deck-status{display:none;}" not in out
    assert (".deck-qat .dbtn,.deck .edit-tools .dbtn{\n"
            "  transition-property:border-color,color,background-color,"
            "box-shadow;}") in out
    assert "        [].forEach.call(qb.children,function(c){qro.observe(c);});" in out
    assert "        document.fonts.addEventListener('loadingdone',function(e){" in out
    assert "      if(typeof fitQat==='function') requestAnimationFrame(fitQat);" in out
    # [22] the download says how it is opened
    assert "    toast('Downloaded '+a.download+mediaLostSay(pres));" in out
    assert "Keep it next to the .ipynb and it loads itself" not in out
    # [43] the standalone page carries the equation fonts it used
    assert "  function inlineFontUrls(css){" in out
    # (the page's CSS is read as text first -- linked sheets included,
    # since the app serves its stylesheets as files)
    assert ("      pageCssText(document.head).then(inlineFontUrls)"
            ".then(function(fo){") in out
    assert "        if(f.status==='loaded'||f.status==='loading'){" in out
    assert "?'HTML saved \\u2014 equations need a network the first time'" in out


def test_a_deck_named_after_itself_loads_beside_its_notebook(tmp_path):
    """A download is named after the deck, so the loader must find
    <deck>.junoview.html beside the notebook, not only
    <notebook>.junoview.html, to keep the file's promise that it loads
    itself when kept next to its notebook."""
    import json

    from junoview.notebook.loader import load_doc

    def wrap(name):
        return ('<!doctype html><html><body>'
                '<script type="application/json" id="junoview-data">'
                + json.dumps({"junoview": 1, "presentations": [
                    {"name": name, "slides": []}]})
                + '</script></body></html>')

    nb = tmp_path / "analysis.ipynb"
    nb.write_text(json.dumps({"cells": [
        {"cell_type": "code", "source": "x=1", "outputs": []}]}),
        encoding="utf-8")
    (tmp_path / "Lab meeting.junoview.html").write_text(
        wrap("Lab meeting"), encoding="utf-8")
    (tmp_path / "Poster.junoview.html").write_text(
        wrap("Poster"), encoding="utf-8")
    # another notebook's stem-named deck is that notebook's, not ours
    (tmp_path / "other.ipynb").write_text(nb.read_text(encoding="utf-8"),
                                          encoding="utf-8")
    (tmp_path / "other.junoview.html").write_text(
        wrap("other's deck"), encoding="utf-8")
    # a stray broken file must not stop the notebook opening
    (tmp_path / "broken.junoview.html").write_text(
        "<html>no data block</html>", encoding="utf-8")
    names = [p["name"] for p in load_doc(nb).presentations]
    assert names == ["Lab meeting", "Poster"]
    # the stem-named sidecar still wins outright when it exists
    (tmp_path / "analysis.junoview.html").write_text(
        wrap("mine"), encoding="utf-8")
    assert [p["name"] for p in load_doc(nb).presentations] == ["mine"]


def test_the_page_furniture_has_an_editor(out):
    """Header, footer and watermark carry size, colour, alignment, angle and
    "not on the first slide" in the model, read by paintFurniture, and the
    editor asks for each of them; the ribbon button reads as a toggle only
    where it can be toggled."""
    # askText grew a small form and a third button
    assert "  function askRowsBuild(host,rows){" in out
    assert "  function askRowsRead(){" in out
    assert '<div class="ask-rows" id="ask-rows" hidden></div>' in out
    assert '<button class="dbtn" id="ask-alt" type="button" hidden></button>' in out
    assert "      e.stopPropagation();done(null,'alt');});" in out
    assert "      if(f) f(v,why||'');" in out
    # the furniture editor asks for every field the painter reads; the
    # points are the page's own (sizePt)
    assert "  function FURN_PT(){return sizePt(1);}" in out
    assert "      {k:'pt',label:'Size',type:'number'," in out
    assert "      rows.push({k:'op',label:'Opacity',type:'range'," in out
    assert "      rows.push({k:'rot',label:'Angle',type:'number'," in out
    assert "      rows.push({k:'align',label:'Aligned',type:'select'," in out
    assert ("    if(!isW) rows.push({k:'skipFirst',"
            "label:'Not on the first slide',") in out
    assert "      ok:on?'Change it':'Add it',alt:on?'Turn it off':''}," in out
    assert "        if(v.skipFirst) o2.skipFirst=1; else delete o2.skipFirst;" in out
    # the painter still reads what the editor writes
    assert "      if(v.skipFirst&&idx===0) return;" in out
    assert "      if(v.align) el.style.textAlign=v.align;" in out
    assert "        +(w.rot==null?-28:w.rot)+'deg)';" in out


def test_two_small_doors_wear_their_choice(out):
    """Change layout and Styles are pick-one controls that show the pick, and
    the typeface select is on the same surface as the rest of its group."""
    assert "  function doorVal(sel,word,title){" in out
    assert "    doorVal('#lay-btn',(function(){" in out
    assert ("      var on=$('#layout-menu-grid .lay[aria-pressed=\"true\"]"
            " .lay-lb');") in out
    # the Styles button is the type itself, a full box, so it names the type
    # rather than wearing a readout
    assert "    var word=sd?sd.label:(a.capOf?'Caption':'Plain');" in out
    assert (".dbtn.rbn-sm>.rbn-foldval,.dbtn.etm>.rbn-foldval{"
            "display:inline-block;") in out
    assert (".deck.erc-tight .dbtn.rbn-sm>.rbn-foldval,\n"
            ".deck.erc-tight .dbtn.etm>.rbn-foldval{max-width:56px;}") in out
    assert "select#fmt-font{background:var(--btn-bg,#ffffff0a);" in out
    assert "select#fmt-font{background:var(--chrome-2,#16273a);" not in out


def test_the_style_system_after_the_first_pass(out):
    """The ideas cards draw text at their own scale, the table's Colour, Fill
    and Face are editable, and the rail lists every style once."""
    # [106] a card is drawn at its own scale, and its text boxes show
    assert "      var mh=miniHNow;miniHNow=H;" in out
    assert "      try{mini=miniDiagram(prev);}finally{miniHNow=mh;}" in out
    assert ".li-card .mini-tx{outline:1px solid #ffffff2e;outline-offset:1px;" in out
    assert "['airy','Airy','with wide gaps']" in out
    assert "airyly" not in out
    # [78] the three cells write
    assert "  function dgColCell(r,key,isFill){" in out
    assert "  function dgFaceCell(r){" in out
    assert "        cell(dgFaceCell(r),'dgt-face-c');" in out
    # each kind's own fields, by the format bar's writers
    assert ("      if(hasInk) cell(can.ink?dgColCell(r,'color',false):null,"
            "'dgt-swc');") in out
    assert ("      if(hasFill) cell(can.fill?dgColCell(r,'bgc',true):null,"
            "'dgt-swc');") in out
    assert "      (isFill?fillMut(ci.value):textMut(ci.value,inkOf(a)))(a);" in out
    assert "      if(sel.value) r.a.font=sel.value; else delete r.a.font;" in out
    assert "    'Colour':'88px','Fill':'74px'};" in out
    # [77] one row per style; the note under it
    assert "  function dgOddNote(id,d,ov,r){" in out
    assert ".dg-cnt.dg-rownote{margin:-3px 7px 4px;" in out
    assert ".dg-cnt.dg-rownote .dg-cnt-fix{flex:none;width:auto;" in out


def test_the_animation_model_after_the_third_pass(out):
    """The animation model."""
    # [23] a hidden item never transitions, so nothing flashes on a click
    assert (".deck:not(.editing) .annot-layer .an-item.an-prebuild"
            "{transition:none;}") in out
    # [30] blur the rest dims the arrow's visible stroke
    assert ".annot-layer.an-spotlit .an-arrow-line:not(.an-spot){" in out
    # [24] a Story thumbnail never zooms the stage; the strip watches
    #      the DOM, not the stage's style; leaving the editor closes it
    assert ("    if(typeof storyPaint!=='undefined'&&storyPaint"
            "&&f.fx==='zoom') return;") in out
    # Content edits invalidate previews; playback/selection classes do not.
    assert "if(typeof storyInvalidate==='function') storyInvalidate();" in out
    assert "storyObs=new MutationObserver" not in out
    assert "       &&typeof storyShow==='function') storyShow(false);" in out
    # [25] a focus alone is enough for the reveal pass
    assert "        ||(typeof animFocus==='function'&&animFocus(a)));})){" in out
    # [26] every exit and focus claims its click; a focus before the
    #      entrance is none; an entrance moves such a focus after it
    assert "      if(a.anim&&(a.anim.order||0)>mx) mx=a.anim.order||0;" in out
    assert "    if(a.anim&&f.at<(a.anim.order||0)) return null;" in out
    assert "            a.focus.at=nextAnimOrder(s);" in out
    # the Order tab is in stop order: it walks the list of clicks, so an exit
    # is a row on the click it is on
    assert "      tl.forEach(function(claims,c){" in out
    assert "      var o=animOut(a); if(o!=null) put(steps.map[o],{i:i,k:'out'});" in out
    # [28] the mode's letters stay out of text fields
    assert "  function seqInField(e){" in out
    assert "    if(!seqArm||seqInField(e)) return;" in out
    # [29] the zoom comes off before the next slide is built
    assert "      stage.style.transition='none';stage.style.transform='';" in out


def test_the_highlight_has_a_colour_and_a_size_and_a_door(out):
    """The highlight option of the bullet-by-bullet animation has a colour, a
    size, and a visible way in (the Configure tab)."""
    # the two facts, painted as variables the CSS reads
    assert ("              el.style.setProperty('--hl-col',"
            "tokVal(ba.anim.hlcol||'@accent'));") in out
    # the accent the audience sees is the deck's (--sl-accent), not the
    # editor's scheme
    assert ".an-part.an-hl{color:var(--hl-col,var(--sl-accent,#39a9c0));" in out
    assert "  scale:var(--hl-scale,1.04);" in out
    # the pane: a sample, the deck colours, any colour, a size
    assert "  function cfgHlColour(host,a){" in out
    assert "  function cfgHlPreview(host,a){" in out
    assert "        cfgHead(host,'the lit bullet — a sample');" in out
    assert "          cfgRange(host,'Bigger by',sz,100,150,1," in out
    assert ("  var HL_TOKENS=[['@accent','Accent'],['@warm','Warm'],"
            "['@lift','Lift'],") in out
    # the door opens itself when Highlight goes on
    assert "        if(typeof paneShow==='function') paneShow('animpane');" in out
    assert "        if(typeof animTabSet==='function') animTabSet('cfg');" in out
    assert "Highlight on. Change it in the Animation pane, under Configure');" in out


def test_undo_after_the_third_pass(out):
    """Undo history."""
    # [15] what is being typed is settled, as its own entry, before a
    #      format lands on the box
    assert "  function histSettle(){" in out
    assert "    if(typeof flushTextEdits==='function') flushTextEdits();" in out
    assert "    if(!quiet) histSettle();" in out
    assert "    histSettle();" in out
    assert "    histSettle();   /* as richSelectionEdit */" in out
    # [16] how the deck cites, its library and the slot choice are in
    #      the snapshot, and come back
    assert ("      cite:(pres.cite&&Object.keys(pres.cite).length)"
            "?pres.cite:null,") in out
    assert "    ['cite','bib','slot'].forEach(function(k){" in out
    # [17] undo jumps to the first slide that differs
    assert "  function histSlideSig(s){" in out
    assert ("      if(histSlideSig(was[si])!==histSlideSig(pres.slides[si]))"
            " jump=si;") in out
    # [18] the selection survives by oid, so the tab and the nudge keys do
    assert "    if(back.length){selSet=back;selAnnot=back[back.length-1];}" in out
    assert "    if(typeof renderSelPane==='function') renderSelPane();" in out


def test_the_round_trip_after_the_third_pass(out):
    """Round trips."""
    # [4] '' is an answer: Cut inside a section that fades survives
    assert "        if(typeof s.trans==='string') o.trans=s.trans;" in out
    assert "if(typeof s.trans==='string'&&s.trans) o.trans=s.trans;" not in out
    # [5] a #/pres route waits for the draft store, and is retried by it
    assert ("      routeWaits=false;") in out
    assert "        if(APP.draftsPending&&APP.draftsPending()){" in out
    assert "  APP.draftsPending=function(){return !draftsLoaded;};" in out
    assert "      if(typeof APP.tryRoute==='function') APP.tryRoute();" in out
    assert "    if(pres.name!==name||(source==='auto'&&!draftsLoaded)){" in out
    # ...and the URL names the slide on screen after New slide / Delete
    assert "    if(!deckEl.hidden) routeSync();" in out
    # [6] a browser-kept deck untouched since it was opened is saved
    assert "        el.textContent='saved to browser';" in out
    assert "  function deckEdited(){return !!(pres&&editedDecks[pres.name]);}" in out
    # the Transition tiles follow a section default the moment it changes
    assert "    if(typeof transRibbonSync==='function') transRibbonSync();" in out


def test_a_cut_inside_a_fading_section_survives_the_python_coercer():
    """The Python coercer keeps trans:'' too, so a deck saved beside its
    notebook does not fade again on the next load."""
    from junoview.notebook.presentations import as_presentations

    pres = as_presentations([{"name": "d", "slides": [
        {"layout": "blank", "sec": "s1", "trans": ""},
        {"layout": "blank", "sec": "s1", "trans": "fade"},
        {"layout": "blank"}]}])
    sl = pres[0]["slides"]
    assert sl[0]["trans"] == ""
    assert sl[1]["trans"] == "fade"
    assert "trans" not in sl[2]


def test_boot_and_wiring_after_the_third_pass(out):
    """Boot and wiring."""
    # a poster animates, so nothing stands down for one
    assert "    if(a&&pageOf&&pageOf().poster) a=null;" not in out
    # ...and a strip's arrows are chrome, not content
    assert "        if(n.closest&&n.closest('.strip-nav')) continue;" in out
    # [1] a ghost of another slide is drawn with nothing selected
    assert "      var before=mode,selWas=selAnnot,setWas=selSet;" in out
    # sl is the slide's deep copy, with its unasked-for kinds hidden
    assert "      var sl=deep(slides[si]),shows=0;" in out
    assert ("      try{mode='view';selAnnot=null;selSet=[];"
            "renderAnnots(gl,sl);}") in out
    assert "      finally{mode=before;selAnnot=selWas;selSet=setWas;}" in out
    # [2] the completeness check reasons the way the deselect sweep does
    assert "        for(var p=el.parentNode;p&&p!==bar;p=p.parentNode)" in out
    assert "          if(p.id&&governed['#'+p.id]) return;" in out
    # [3] the nine are guarded
    assert "  var presCur=$('#pres-current');" in out
    assert "  var prevBtn=$('#deck-prev'),nextBtn=$('#deck-next');" in out
    assert "  var presName=$('#pres-name');" in out


def test_the_ribbon_fit_after_the_third_pass(out):
    """Ribbon fit."""
    # the shelf is a grid row of its own, not a wrapped flex line: every
    # group is pinned to row one and the shelf spans row two (.shelf-open is
    # set with the shelf's `hidden`)
    assert (".deck:not(.rbn-side) .edit-tools.ribbon.shelf-open{\n"
            "  display:grid;grid-template-rows:var(--rbn-bar-h) auto;\n"
            "  grid-template-columns:repeat(63,max-content) minmax(0,1fr);") in out
    assert (".edit-tools.ribbon.shelf-open .rbn-grp{\n"
            "  grid-row:1;}") in out
    assert (".edit-tools.ribbon>.rbn-shelf:not([hidden]){\n"
            "  grid-row:2;grid-column:1/-1;contain:inline-size;min-width:0;}") in out
    assert ".rbn-shelf:not([hidden]){flex:1 0 100%;order:99;}" not in out
    #     ...and the fade that marks a row running off the edge is
    #     measured again at the end of every fit, not only at open
    assert "  function rbnShelfScrollSync(){" in out
    assert ("    sh.classList.toggle('can-scroll',"
            "body.scrollWidth>body.clientWidth+1);") in out
    assert ("    if(typeof rbnOverflowNotice==='function') "
            "rbnOverflowNotice(bar);\n    rbnShelfScrollSync();") in out
    # [8] below the floor the remedy is said, once a session, with the
    #     Side toolbar on the toast
    assert "  var rbnClipTold=false;" in out
    assert "  function rbnOverflowNotice(bar,quiet){" in out
    assert "    if(clipped&&!note&&!quiet&&!rbnClipTold" in out
    assert ("      toastUndo('Ribbon wider than the window',\n"
            "        'Use Side toolbar',function(){") in out
    assert "    var clipped=rbnOverflowNotice(bar,true);" in out
    # a poster hides nothing, so the page change has no groups to judge again
    assert ("    if(editing&&typeof syncRibbonGroups==='function') "
            "syncRibbonGroups();") in out
    #     belt and braces: a row whose every control is hidden is dead
    assert "      var dead=ctl.every(function(c){return c.disabled;});" in out
    assert "      var dead=ctl.length>0&&ctl.every(" not in out
    # [10] a door's readout has the door's own 76px at the tight rung,
    #      and the dead readout is a state that fits it
    assert (".deck.erc-tight .rbn-foldwrap .fx-tile.rbn-foldbtn>.rbn-foldval"
            "{max-width:76px;}") in out
    # the state says why; none of the three is longer than "no selection", so
    # each still fits the 76px
    assert "      if(dead) res.fin=why;" in out      # rbnReadoutCalc
    assert "    if(val.hidden!==!c.fin) val.hidden=!c.fin;" in out
    assert "      var why=own?own:!picked?'no selection'" in out
    assert "          :!picked?'select something on the slide first'" in out
    assert "    btn.setAttribute('data-title',btn.title);" in out
    # [11] a group's name is its caption's own words, less any readout
    assert "  function rbnGroupName(g){" in out
    assert "    $$('.rbn-foldval',src).forEach(function(v){v.remove();});" in out
    assert "    var name=rbnFoldName(g);" in out
    # a group may name its fold button itself (Code > More), else its label
    assert ("    return g.getAttribute('data-fold-name')||rbnGroupName(g)"
            "||'More';") in out
    assert "    if(nm) nm.textContent=rbnGroupName(g)||'Options';" in out
    assert "(lab&&lab.textContent.trim())||'More'" not in out
    # [12] a pressed control inside something hidden is not a choice, and
    #      a door over more than two choices says nothing
    assert "    function shown(c){" in out
    assert "      if(!shown(on)) return;" in out
    assert "    var txt=parts.length>2?'':parts.join(', ');" in out
    # [13] a tab change closes the shelf and keeps the wish; a group that
    #      left the document is forgotten; the stage is re-fitted either way
    assert "    if(!document.contains(g)){rbnShelfDismiss();return;}" in out
    assert ("    if(g.hidden||g.hasAttribute('data-off'))"
            "{rbnShelfWant=g;rbnShelfClose();}") in out
    assert "    var hadShelf=!!rbnShelfFor;" in out
    assert "    if(hadShelf!==!!rbnShelfFor) rbnShelfRefit();" in out


def test_undo_and_history_after_the_third_pass_19_to_22(out):
    """Undo and history."""
    # [19] a held arrow is one gesture, one entry: every press is quiet,
    #      settled on keyup or 300 ms after the last press, and Ctrl+Z
    #      inside those 300 ms settles first
    assert "  function nudgeSel(dx,dy,quiet){" in out
    assert ("    markDirty(!!quiet);\n"
            "    var l=stage.querySelector('.annot-layer');") in out
    assert ("                 e.key==='ArrowUp'?-st:e.key==='ArrowDown'"
            "?st:0,true);") in out
    assert "        nudgeArm();" in out
    assert "    nudgeT=setTimeout(nudgeSettle,300);" in out
    assert "    if(e.key&&e.key.indexOf('Arrow')===0) nudgeSettle();" in out
    assert out.count("    if(typeof nudgeSettle==='function') nudgeSettle();") == 2
    # [20] the newest version is read against the one before it only
    #      while the live deck is that version; the head row says
    #      "edited since" otherwise
    assert "  function histLiveIs(id){" in out
    assert "  function histLiveLabel(ov,ix){" in out
    assert "          ?(histLiveAtHead?', you are here'" in out
    assert "            :', edited since')" in out
    assert "      histLiveLabel(ov,ix);" in out
    assert "    histLiveAtHead=null;   /* read again next open */" in out
    assert ("      histLiveAtHead=true;   /* the deck is the checkpoint,"
            " just taken */") in out
    # ...and the live deck is compared in the form a version is stored in
    assert "      var then=got[0],now=histAgainst?got[1]:normPres(pres);" in out
    sig = out.split("  function slideSig(sl){")[1].split("\n  }")[0]
    assert "return k==='oid'?undefined:v;" in sig
    # [21] "so this is undoable" is true: the stack is kept across a
    #      whole-deck restore, and the head pointer moves with an undo
    restore = out[out.index("function histRestoreDeck(then"):
                  out.index("function openHistory(wantId){")]
    assert "histReset();" not in restore
    assert "    histSettle();\n    var headWas={h:histHead,br:histBranch};" in restore
    assert "      histMarkHead(headWas,{h:histHead,br:histBranch});" in restore
    assert "  var undoStack=[],redoStack=[],histSnap=null,histHeadMarks=[];" in out
    assert "    if(undoStack.length>50){undoStack.shift();histMarksShift();}" in out
    assert "      if(m.depth!==undoStack.length+1) return;" in out
    assert ("      if(m.emb) histEmbPut(m.emb.was,true); "
            "else histHeadTo(m.from);});") in out
    assert "      if(m.depth!==undoStack.length) return;" in out
    assert ("      if(m.emb) histEmbPut(m.emb.now,false); "
            "else histHeadTo(m.to);});") in out
    assert "    histSnap=histState();undoStack=[];redoStack=[];histHeadMarks=[];" in out
    # [22] the strip's Section button is one entry: a quiet creation,
    #      the name is the entry, an empty name commits the creation and
    #      Cancel takes it away
    assert "      newSection(cur,'New section',true);" in out
    assert "  function renameSection(id,then,ok){" in out
    assert "    if(then) then(!!v,cancelled);" in out
    assert ("          {renameSection(runs[i].id,function(named,cancelled){\n"
            "            if(cancelled) histRestore(histSnap);\n"
            "            else if(!named) markDirty();},'Add');break;}") in out
    # the row-menu section keeps its own single entry: it is the thumbnail's
    # Split, the name asked first, one markDirty after
    assert ("row('New section from here',function(){"
            "splitHere(i);},") in out
    assert ("    normSections();markDirty();refresh();\n"
            "    return pieces.length;") in out
