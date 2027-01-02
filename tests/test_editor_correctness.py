"""Editor correctness: the structure that keeps a class of bugs out.

The editor used to decide things by hand at each site (one show() call per
control, one floatMenu() call per menu), so forgetting one was silent and
permanent. Where a test pins a table or a check rather than a symptom, that
is the point.
"""

from __future__ import annotations


def test_every_contextual_control_is_governed(out):
    """showFmt used ~150 hand-written show() calls with nothing tying a
    control to the kinds it applies to. Four dropdowns were added to the
    markup and none got a line, so Ends and Route -- arrow properties --
    appeared on a triangle, permanently and silently.
    """
    assert "var FMT_KINDS={" in out and "var FMT_MANUAL=" in out
    # arrow-only things really are arrow-only
    assert "'#fmt-headwrap':'arrow'," in out
    assert "'#fmt-bendwrap':'arrow'," in out
    # shape-only things really are shape-only (and a shape's with words in
    # it)
    assert "'#fmt-fillwrap':'rect shaped'," in out
    assert "'#fmt-shapewrap':'rect shaped'," in out
    # and the table actually drives visibility
    assert "Object.keys(FMT_KINDS).forEach(function(id){" in out
    # a control governed by neither table now says so, loudly
    assert "governed by nothing in " in out


def test_every_contextual_control_can_be_hidden_again(out):
    """The deselect sweep hides only ids that fmtGovernedSet() names, so a
    control shown by showFmt but absent from both tables is shown once and
    never hidden. Its group then stays occupied, tabHasContent('object')
    stays true, the Object tab never leaves the strip, and the fall-back that
    returns you to the tab you came from cannot fire (deselecting would leave
    you on Object with #et-fmt hidden, a blank ribbon row).

    The test above checks that a control is shown by a table. This one
    checks it can be put away. Whole-token matching, not `in`: a new
    `#fmt-line` must not count as governed because `#fmt-linewrap` is
    listed.
    """
    import re

    from junoview import assets

    html = assets.deck_html()
    bar = html[html.index('id="et-fmt"'):]
    bar = bar[:bar.index("</div>", bar.index('id="et-fmt"'))]

    tables = out[out.index("var FMT_KINDS={"):out.index("function fmtGovernedSet")]
    named = set(re.findall(r"#([a-z0-9-]+)", tables))

    # every id inside the format bar, in markup order, with its ancestors
    ids = re.findall(r'id="(fmt-[a-z0-9-]+)"', bar)
    ungoverned = []
    for i in ids:
        if i in named:
            continue
        # ...or governed by an ancestor: the outermost governed element is
        # what the sweep hides, and it takes its children with it
        at = bar.index(f'id="{i}"')
        before = bar[:at]
        # (from the ancestor's own opening tag, or a wrapper's first child
        # would not count as inside it)
        tags = {a: before.rfind("<", 0, before.index(f'id="{a}"'))
                for a in re.findall(r'id="(fmt-[a-z0-9-]+)"', before)}
        if any(a in named and before.count("</span>", t) < before.count("<span", t)
               for a, t in tags.items()):
            continue
        ungoverned.append(i)

    assert not ungoverned, (
        "these format-bar controls are in neither FMT_KINDS nor FMT_MANUAL, "
        "so the deselect sweep cannot reach them and the contextual tab "
        f"they sit on will never empty: {ungoverned}")
    # and the one that caused it stays named
    assert "#fmt-hist " in out


def test_a_folded_group_is_judged_by_what_is_in_the_drawer(out):
    """rbnFoldGroup moves a group's whole .rbn-row into a `hidden`
    .rbn-foldmenu and leaves a tile behind. The emptiness pass must not
    count that tile (an ungoverned, always-visible <button>) as content, or
    once the window is narrow enough for the ladder to fold the object
    group, every control on it could be hidden and the group would still
    have one visible child and stay on screen.

    Both halves are needed. Skipping only the tile would make a folded group
    with real content read as empty (its controls are inside a hidden menu)
    and be taken off the row altogether.
    """
    assert "        if(n.classList.contains('rbn-foldwrap')" in out
    assert "           ||n.classList.contains('rbn-foldbtn')) continue;" in out
    assert "          if(n.hidden&&!n.classList.contains('rbn-foldmenu')){" in out


def test_a_poster_is_offered_animation(out):
    """A poster's slides animate as any others do."""
    assert "vaB.hidden" not in out
    assert "A poster has no clicks" not in out


def test_lines_and_arrows_are_drawn_in_page_coordinates(out):
    """Converting arrows from <line> to <path> (to support curves) kept the
    coordinates as percentages. <line> accepts x1="20%"; path data has no
    units, so "M20 50" meant 20px,50px and every line and arrow collapsed
    into a stub in the top-left corner.
    """
    assert "function arrowPath(e,a,W,H){" in out
    assert "var x1=e.x1/100*W,y1=e.y1/100*H,x2=e.x2/100*W,y2=e.y2/100*H;" in out
    # the curve offset is a percentage too, so it scales the same way
    assert "var bow=cv/100*Math.min(W,H);" in out
    # and the caller passes the layer's real size
    assert "var d=arrowPath(ends,a,lrA.width,lrA.height);" in out


def test_dropdowns_are_not_clipped_by_the_ribbon(out):
    """overflow:hidden on the ribbon (added to kill a sideways scrollbar)
    also clipped every menu that opens downward -- the Shape menu looked
    like it was rendering behind the canvas. Clipping sideways only fixes
    every menu at once, including ones added later; the alternative was
    remembering floatMenu() at nine separate call sites.
    """
    import re

    assert "overflow-x:clip;overflow-y:visible;}" in out
    ribbon = out.split(".edit-tools.ribbon{display:flex")[1].split("}")[0]
    # strip the comment that *explains* the old overflow:hidden before
    # asserting the declaration itself is gone
    ribbon = re.sub(r"/\*.*?\*/", "", ribbon, flags=re.S)
    assert "overflow:hidden" not in ribbon


def test_an_editor_opens_on_a_blank_page(out):
    """With no slide, every layout button must not silently do nothing
    because its handler bails when there is nothing to apply a layout to. The
    editor opens on a blank page instead of "No slides yet".
    """
    assert "if(!s&&mode==='edit'){" in out
    assert "pres.slides.push(emptySlide());" in out
    # and clicking a layout with no page makes one rather than no-opping
    assert "if(!pres.slides||!pres.slides.length){" in out


def test_blank_is_the_first_layout_for_both_families(out):
    """Blank carries no poster flag, so the family filter dropped it from
    posters entirely -- there was no way to ask for an empty page. It is
    also the most basic choice there is, so it leads.
    """
    assert "return !!l.poster===isPoster&&l.id!=='blank';" in out
    assert "if(blank) list=[blank].concat(list);" in out


def test_menus_are_clamped_onto_the_screen(out):
    """The 442px Layouts catalogue never called floatMenu, so opened from a
    toolbar standing on the right-hand edge it ran straight off the
    screen. floatMenu itself only clamped horizontally.
    """
    # the open goes through the one overlay owner
    assert "overlayShow(lb,lm);floatMenu(lb,lm);" in out
    assert "var mh=menu.offsetHeight||0,below=window.innerHeight-r.bottom-12" in out
    # above the button when the whole menu fits only there
    assert ("var down=below>=mh||below>=above||(below>=240&&above-44<mh);"
            in out)
    assert "menu.style.maxHeight=Math.floor(room)+'px'" in out


def test_swap_to_notebooks_goes_to_the_notebooks(out):
    """It ran setUIMode('create'), landing you in the presentation builder
    -- slide layouts, slide strip and all -- which is not what the label
    said and is meaningless for a poster.
    """
    assert "if(mode==='edit') closeDeck();" in out
    # scoped to #dc-edit's own handler. Unscoped, this would ban the string
    # anywhere in the deck, but the QAT legitimately writes "if(mode==='edit')
    # setUIMode('create'); else closeDeck();" for the Escape ladder.
    edit = out[out.index("  var editBtn=$('#dc-edit');"):]
    edit = edit[:edit.index("var cxBtn=$('#et-cancel');")]
    assert "if(mode==='edit') closeDeck();" in edit
    assert "if(mode==='edit') setUIMode('create');" not in edit


def test_a_deck_keeps_its_strip_and_a_poster_does_not(out):
    """A poster can have more than one page (a second draft, a variant for
    another venue), but that is not worth a permanent strip down the side of
    a page that big. A deck is a sequence and you steer it by seeing the
    sequence, so its strip is there by default.

    One button, two mechanisms, because the defaults are opposite: a deck's
    strip is docked and on, so Slides toggles a class and the list never
    leaves the panel; a poster's versions are rare enough to be worth no
    permanent width, so they stay in the floating pane. A deck opens with its
    thumbnails docked and the button pressed; a poster opens with the panel
    gone and Versions opening the pane instead.
    """
    assert 'id="vw-versions"' in out
    # the column survives everywhere: it holds Notebooks, File and Save. A
    # poster hides only the film (deck-only), and putting the strip away
    # hides only the thumbnails.
    assert ".deck.editing.poster-page .deck-create{display:none" not in out
    assert ".deck.editing.strip-off .dc-film{display:none!important;}" in out
    assert ".deck.editing .dc-controls{display:none;}" in out
    # the button opens and closes the column, on a poster too, and the
    # class is written in one place
    assert "showVerpane" not in out
    assert out.count("toggle('strip-off'") == 1
    assert "cl.toggle('strip-off',!has||" in out
    assert "function syncStripBtn(){" in out
    # File and Save ride the top bar for both kinds while editing
    assert "if(!pageOf().poster) return;" not in out


def test_every_slide_goes_out(out):
    """A poster's slides are slides, so they all go out, as a deck's do."""
    assert "function outputSlides(withHidden){" in out
    assert "if(!pageOf().poster||all.length<2) return all;" not in out
    # (each page by its slide's own place, ent.i)
    assert "ents.forEach(function(ent){" in out
    # the ents list is hoisted to map slide-jump targets first
    assert "slides:ents.map(function(ent,oi){" in out
    assert "var ents=outputSlides();" in out
    assert "function outputNote(){" not in out


def test_print_decisions_survive_being_saved(out):
    """Both whitelists rebuild from a fixed key list, so any field they do
    not name is dropped. Crop marks, slide numbers and the page background
    are print decisions the editor lets you make and must keep across a
    reload and a project save.
    """
    assert "if(p.cropMarks) out.cropMarks=1;" in out


def test_the_grid_has_lines_in_both_directions(out):
    """"Margin & grid" works out a row pitch and draws horizontal rules with
    it as well as vertical ones, so things can be lined up down the page as
    well as across it. On a 16:9 page: 6 shaded columns, 11 vertical rules, 5
    horizontal rules and the margin box, all inside the page's own border.
    """
    assert "class=\"pgrid-rule\"" in out
    assert "class=\"pgrid-vrule\"" in out
    assert ".pgrid-rule{position:absolute;height:0;" in out
    assert ".pgrid-vrule{position:absolute;width:0;" in out
    # the row pitch it already computed is what the rows are drawn at, so
    # the cells come out square
    assert "for(i=1;i<g.rows;i++){" in out
    assert "+(g.m.y+i*g.rowH)" in out
    # rules go between cells: the margin box already draws the outer edge
    assert "for(i=1;i<GRID_COLS;i++){" in out


def test_placing_something_returns_you_to_select(out):
    """Line, QR and Image are not data-tool buttons, so they do not touch the
    armed tool. They place an item and hand it to you selected, which must
    leave the canvas in select mode: arm Arrow, click Line, and the next
    click on the page must not drag out an arrow. The shape, text and cell
    paths do the same.
    """
    assert out.count("setTool('select');") >= 6


def test_controls_that_cannot_act_say_so(out):
    """selRects drops arrows (no box to resize), locked and hidden items,
    so "Same size" was offered for two selected arrows and then silently
    did nothing. Arrange shares a menu with single-item actions, so it
    stays reachable and explains itself instead.
    """
    # it asks for the size-only reading, because that is what the verb
    # behind it uses. Gated on the plain selRects, two position-locked boxes
    # would hide the control while sameSize could resize them. Counted
    # rather than measured: selRectCount applies selRects' own filters
    # without a forced layout per item.
    assert "show('#fmt-samewrap',selRectCount(true)>=2);" in out
    assert "function needTwo(items,what){" in out
    # lining up takes one object too (it lines up with the page, alignFrame),
    # so alignSel asks for something, not for two
    assert "var bb=alignFrame(items);" in out
    assert "if(needTwo(items,'push together')) return;" in out
    assert "Select at least three objects to space them out evenly" in out


def test_the_hint_names_the_slide(out):
    # a board's hint says the board, a logbook's or notes page's the page
    assert "var pw=pk==='starboard'?'the board':pk?'the page':'the slide';" \
        in out
    # the text hint now names the armed type ("draw a Heading 1 box") --
    # the pw half, which is what this test is about, is unchanged
    assert "'Drag on '+pw+' to draw a'" in out
    assert "' box, or click for one that sizes itself')" in out
    assert "Click on the slide to place a text box" not in out
    assert "Drag on the slide to draw a text box" not in out


def test_no_control_truncates_its_own_label(out):
    """Hiding a word behind an ellipsis is the same fault as hiding the
    button. The save-destination button is a bare chevron, so it has nothing
    left to clip anyway.
    """
    assert "max-width:230px;overflow:hidden;\n  text-overflow:ellipsis" not in out
    target = out.split(".dbtn.dc-target{")[1].split("}")[0]
    assert "text-overflow" not in target


def test_line_weight_scales_with_the_page_like_text_does(out):
    """Every dimension on a page is page-relative: x/y/w/h are percentages
    and text is a percentage of page height resolved at render time. Line
    weight must be too: a.sw is scaled against the page, not sent out as CSS
    pixels, so a line keeps its ratio to the text when the page is zoomed
    (the text-to-line ratio is 7.4 at 393px, 768px and 2872px).
    """
    assert "var SW_REF_H=720;" in out
    assert "var SW_DEFAULT=3;" in out
    assert "function strokePx(a,layer){" in out
    # every site that draws ink resolves through it
    assert "ln.setAttribute('stroke-width',swPx);" in out
    assert "r.style.borderWidth=strokePx(a,layer)+'px';" in out
    assert "drawShapeSvg(shp,col,strokePx(a,layer),a,i,layer)" in out
    assert "(a.sw||3)+'px'" not in out
    # a dash is measured in the same units as the stroke it dashes, so it
    # scales too -- 9px gaps on a stroke shrunk to 0.5px read as dots
    assert "function dashPx(a,layer){" in out
    assert "var dsh=dashPx(a,layer);" in out
    # the arrowhead clamp keeps reading the STORED weight: markerUnits
    # defaults to strokeWidth, so the head already scales for free, and
    # clamping on pixels would make the head/line ratio vary with zoom
    assert "hs.mul*Math.max(0.55,Math.min(2.2,sw/3))" in out
    # the default is named, so the creation sites cannot drift from it.
    # Comma-anchored: swOf's own ternary ends `?a.sw:SW_DEFAULT` and would
    # otherwise be counted as another site. The sites are rect, line, arrow,
    # the freehand stroke (which wears the pen's thickness, penStroke), a
    # diagram's attached arrows, and a collection's shape made a slide's.
    assert out.count(",sw:SW_DEFAULT") == 6
    assert "sw:3" not in out


def test_chrome_does_not_scale_but_never_loses_the_ink(out):
    """The invisible path you grab an arrow by is UI, not artwork, so its
    16px stays screen-measured -- scaled with the page it would leave a
    2px target on a zoomed-out poster. But the ink can now be wider than
    16px on a big page, so the target takes whichever is larger.
    Measured: 16px at fit and at 0.5x, 22px once the ink reached 11.95px.
    """
    assert "hit.setAttribute('stroke-width',Math.max(16,swPx+10));" in out


def test_opacity_is_a_colour_property_not_an_animation(out):
    """Opacity is in the Colour group, not beside Animate: it is a permanent
    property of the object (how solid the ink is), not a playback build. A
    poster, which has no builds, then has no group holding one slider: with
    Animate hidden and opacity moved, the group empties and
    syncRibbonGroups hides it.
    """
    colour = out.split('<span class="rbn-lab">Box &amp; shadow</span>')[0]
    assert colour.rsplit('class="rbn-grp"', 1)[-1].count('id="fmt-opwrap"') == 1
    assert "fxLab.textContent=pg.poster?'Opacity':'Effects';" not in out
    # ...and the whole Effects group went with it: its last resident was a
    # second door to the Animations pane (see the pane test)
    assert ">Effects</span>" not in out


def test_the_animation_pane_does_not_need_a_selection(out):
    """The build order for a slide is reachable without selecting anything.
    The animation pane is a sibling of Objects and Versions in the same
    shell, opened from the View group with nothing selected, so you can see
    what a slide animates without first finding an animated item. Animate
    opens it too: one pane, two entry points, because the build order is a
    property of the slide and the effect chooser is a property of the
    selection.

    Opened with nothing selected it lists every build; three animated items
    give three numbered rows; reordering from the pane reorders the build;
    deselecting leaves the pane open and the list intact while the ribbon
    returns to its resting groups.
    """
    assert 'class="selpane animpane" id="animpane"' in out
    assert 'id="animpane-body"' in out
    assert 'id="vw-anim"' in out
    # the dropdown is gone, wrapper and all
    assert 'id="fmt-animwrap"' not in out
    # one entry point. View's Animations and an "Animate" button in Effects
    # would be the same pane under different groups and names, pressed at
    # once. The pane's effect chooser already tracks the selection, which is
    # everything a second button would add.
    assert 'id="fmt-anim"' not in out
    assert "var vbtn=$('#vw-anim'),pane=$('#animpane');" in out
    # the pane outlives the selection, so it is told when one goes away
    assert "function animPaneSync" in out or "animPaneSync=function()" in out
    # this guards what, not how many: every moment when the pane's answer
    # about the slide can change underneath it must sync, so assert the
    # moments
    assert "animPaneSync();animRibbonSync();" in out       # selection
    i = out.index("function seqEnd(commitIt){")
    assert "animPaneSync();" in out[i:out.index("function seqHit(", i)]
    # the tiles act on the selection through setType, whose commit() calls
    # the pane's own render, and the whole-slide builds go through the same
    # commit
    assert "function galApply(type){" not in out
    assert "function commit(s){markDirty();rerender();render();" in out
    assert out.count("animPaneSync();") >= 2


def test_no_pane_covers_the_toolbar(out):
    """The panes live inside the stage wrap, which also holds the ribbon, so
    the ribbon is outside the stage wrap, so a pane in its dock can start
    at the wrap's own top. In side mode the toolbar is a column on the right
    and a pane docked there steps aside for it; one docked on the left has
    nothing to clear.
    """
    assert (".deck .selpane:not(.pane-loose,.fp-pop){top:0;right:0;") in out
    assert (".deck.rbn-side .selpane:not(.pane-loose,.dock-left)"
            "{right:var(--rbn-side-w);}") in out


def test_an_unknown_tool_name_can_never_arm_the_editor(out):
    """The QR button carried the generic `et` class with no data-tool, so the
    shared wiring ran setTool(undefined) and left the editor in a state no
    code handles. The button is gone; the guard that prevents that whole
    family of bug stays, and is what this pins.
    """
    assert "var TOOLS={select:1,text:1,arrow:1,rect:1,line:1,cell:1,draw:1," in out
    assert "    table:1,flip:1,guide:1,code:1,html:1,runcode:1};" in out
    assert "if(!TOOLS[t]) t='select';" in out
    # and no trace of the door, its handler or its icon is left behind
    for gone in ('id="dc-qr"', "qrMatrix", "QR_M_TAB", "SemDeckQr",
                 'data-ic="qr"'):
        assert gone not in out, gone


def test_weight_is_a_menu_of_drawn_thicknesses_not_a_cycle(out):
    """Weight is a menu of drawn thicknesses, not a button that cycles and
    reports the result in a tooltip afterwards.

    It is Word's own ladder, each rung drawn at its thickness and labelled in
    printed points. Points, not the stored number: `a.sw` means "pixels on a
    720px-tall page", which cannot be laid against a ruler. The ladder is
    defined in points and converted against the page you are on at pick time,
    because the same weight prints heavier on an A0 than on a slide.
    """
    assert "function swMm(a,pg){" in out
    assert "var SW_PT=[0.25,0.5,0.75,1,1.5,2.25,3,4.5,6];" in out
    assert "function ptToSw(pt,pg){" in out
    assert "return pt/PT_MM*SW_REF_H/(pg.mm[1]||191);" in out
    # the cycling button is gone, wrapper and all
    assert "a.sw=cur_>=5?2:(cur_>=3.5?5:3.5);" not in out
    assert "'#fmt-line':'arrow rect'," not in out
    # tables are in the weight menu: a table's rules are a stroke like any
    # other and scale with the page the same way
    assert "'#fmt-swwrap':'arrow rect draw table shaped'," in out
    # the millimetre reading stays in the tooltip and in preflight, which
    # is the only part of the app that speaks in real millimetres
    assert "'mm on this page ('+swPt(a).toFixed(2)" in out
    assert "Line may not print ('+mmw.toFixed(2)+'mm)" in out


def test_the_line_menus_draw_the_option_instead_of_naming_it(out):
    """"Dash-dot" is a word you decode into a picture. For a dash pattern, an
    arrowhead or a route the picture is the answer, so every row draws the
    real thing (the renderer's own dash array, the renderer's own head path)
    and keeps its full name in the tooltip. A glyph stands for a thing and
    must be learned; a preview is the thing. The buttons that open these
    menus stay worded.

    Style has 5 options, weight 9, ends 18 in three labelled rows, route 5.
    Every one is drawn, has a title and shows no word on screen, and the
    selection's current value is marked in each.
    """
    for fn in ("function styleIcon(id){", "function weightIcon(pt){",
               "function headIcon(id,atStart){",
               "function headSizeIcon(z){", "function routeIcon(d){"):
        assert fn in out, fn
    # the previews are built from the same tables the renderer draws from
    assert "strokeLine(3,8,107,8,2.4,LINE_DASH[id]||'')" in out
    assert "p.setAttribute('d',h.path);" in out
    # Start, End and Arrow size are three short strips on the row
    assert "wireMenuToggle('fmt-tailwrap','fmt-tail','fmt-tail-menu')" in out
    assert "wireMenuToggle('fmt-headwrap','fmt-head','fmt-head-menu')" in out
    assert "wireMenuToggle('fmt-hszwrap','fmt-hsz','fmt-hsz-menu')" in out
    assert "'End: '+h.label" not in out
    assert "'Curved the other way'],['h','Elbow: across then down'" not in out
    # ...and every option says which one you are on
    assert "function syncLineMenus(a){" in out
    assert ('.sh-opt[aria-pressed="true"]{'
            'background:color-mix(in srgb,var(--accent) 20%,transparent);'
            in out)
    # the open/close wiring is shared rather than copied
    assert "function wireMenuToggle(wrapId,btnId,menuId){" in out
    assert out.count(
        "if(menu.hidden){overlayShow(btn,menu);floatMenu(btn,menu);}") == 1


def test_powerpoint_export_survives_a_line_on_the_page(out):
    """`arrowEnds(layer,s,a,0)` sits inside pptxItems, which has no `layer`
    parameter and no `layer` in scope. Reading an undeclared identifier
    throws, so exporting any deck or poster containing a single line or
    arrow would produce no file, and no message either because the throw
    escapes before the toast.
    """
    # the third argument is the slide's look (slideLook), not one ink for
    # the deck
    assert "function pptxItems(s,note,look,layer){" in out
    assert ("var lay=(ent.i===cur&&!presAway)\n"
            "          ?stage.querySelector('.annot-layer'):null;") in out
    assert "pptxItems(ent.s,note,look,lay)" in out
    # ...and the layer is genuinely optional, since only the slide on
    # screen has one
    assert "var el=layer?layer.querySelector(" in out


def test_exported_line_weight_is_a_real_physical_size(out):
    """pptx.js multiplies by 12700 EMU, which is one point, and deck.js
    was handing it canvas pixels -- so every exported line came out 1.33x
    too fat, and a rect and a line disagreed on the default (2 vs 3) into
    the bargain. Weight now crosses the seam as a percentage of page
    height, the same currency runProps already uses for text size.
    """
    assert "function lineWidthEmu(item, page, fallbackPct) {" in out
    assert "pct / 100 * page.hPt * 12700" in out
    assert "(item.sw || 2) * 12700" not in out
    assert "(item.sw || 3) * 12700" not in out
    assert "swPct:swOf(a)/SW_REF_H*100" in out


def test_the_document_actions_are_in_one_thin_bar_across_the_top(out):
    """Undo and redo live in one thin bar across the top, PowerPoint's shape:
    File, Save, undo/redo, the presentation's name, Find, the save readout,
    zoom and Present. This may be a row above the tools, which the ribbon
    itself may not be, because it replaces chrome rather than adding it, and
    nothing in it changes with the selection, so no tab can take it away.

    The bar is split the way PowerPoint splits it: the title row keeps the
    name (or the open tabs), Save, the readout and undo/redo, with the
    command search in the middle; File and Present lead and close the
    ribbon's tab strip under it, as PowerPoint's File and Present sit on its
    tab row.
    """
    # the left column is the thumbnails alone
    assert 'id="dc-nbs"' not in out
    # markup order is the bar's order
    qat = out.split('class="deck-qat"')[1].split('class="rbn-tabs"')[0]
    for cid in ('id="qat-name"', 'id="deck-status"', 'id="rbn-search"'):
        assert cid in qat, cid
    # back and forward sit beside the zoom, on the tab row
    zb = out.split('id="deck-zoombar"')[1].split('id="zoom-out"')[0]
    assert 'id="dc-undo"' in zb and 'id="dc-redo"' in zb
    strip = out.split('class="rbn-tabs"')[1].split('class="edit-tools')[0]
    # Save is down beside Present
    for cid in ('id="dc-file"', 'id="dc-play"', 'id="dc-save"'):
        assert cid in strip and cid not in qat, cid
    assert 'id="hm-find"' not in strip and 'id="hm-find"' not in qat
    assert strip.index('id="dc-file"') < strip.index('class="rbn-tabset"')
    # zoom is not here. It is in the tab strip, where Ribbon layouts stands:
    # floating over the canvas it ate the page on a laptop. The strip is on
    # every tab and costs no height of its own.
    assert 'id="zoom-val"' not in qat
    assert 'class="deck-zoombar" id="deck-zoombar"' in strip
    assert ".deck.editing .deck-zoombar{display:inline-flex;}" in out
    assert ".deck-zoombar{position:absolute" not in out
    assert ".deck.pane-open .deck-zoombar" not in out
    # ...and .dc-head, which used to hold them in the column, is gone
    assert 'class="dc-head"' not in out
    # exactly one bar occupies row 1: .deck-qat while editing or building,
    # .deck-top while presenting, never both
    assert "if(dt) dt.hidden=editing;" in out
    assert "if(qat) qat.hidden=!editing;" in out
    assert ".deck-top,.deck-qat{grid-column:1/-1;grid-row:1;}" in out


def test_the_toolbar_hint_says_nothing_in_the_resting_state(out):
    """"Click an item to select; drag to move; Del removes" must not sit in
    the middle of the toolbar permanently, captioning the obvious.

    A hint earns its place by describing a mode you have just entered and
    cannot otherwise see: an armed drawing tool looks identical to no tool
    apart from the cursor. Describing the default state is clutter, so select
    mode says nothing.
    """
    assert "Click an item to select; drag to move; Del removes" not in out
    # the armed-tool hints stay: they are the ones doing work, and they
    # say drag now, because every insert tool draws itself out
    assert "'Drag on '+pw+' to draw a line. Hold Ctrl" in out
    # the text hint carries the armed type's name but still says drag and
    # still goes through pw
    assert "'Drag on '+pw+' to draw a'" in out
    assert "' box, or click for one that sizes itself')" in out


def test_an_armed_tool_has_a_visible_way_out(out):
    """Escape de-arms a tool (deck.js), but an armed tool looks identical to
    no tool except for the cursor, so picking Line or Shape and changing
    your mind must not leave you stuck.

    Cancel sits with the tools, not in #et-hint: the hint is the first thing
    fitEditRibbon drops when the ribbon is tight, and the way out must never
    be droppable. It is hidden while nothing is armed, so it costs no width in
    the resting state.
    """
    assert 'id="et-cancel"' in out
    assert "if(cx) cx.hidden=(t==='select');" in out
    assert "cxBtn.addEventListener('click',function(){setTool('select');});" in out
    # pressing an armed tool again is the second way out, and the one most
    # people try first
    assert "setTool(tool===b.dataset.tool?'select':b.dataset.tool);" in out
    # it is worded, like every other control
    assert "Cancel</button>" in out


def test_view_and_output_became_one_group(out):
    """Guides and Objects change what you see while working; Print check and
    Present are about the finished thing. Present is in the bar across the
    top (it must survive every tab), which would leave Output as a heading
    over one button, so the two groups are one. Checking the page before it
    goes out is a way of looking at it, like every other control in View.
    """
    # ...on a View tab of its own
    assert 'class="rbn-grp rbn-fixed rbn-view" data-tab="view"' in out
    assert 'class="rbn-grp rbn-out"' not in out
    assert ">Output</span>" not in out
    view = out.split('class="rbn-grp rbn-fixed rbn-view"')[1].split(
        ">Views</span>")[0]
    assert 'id="vw-menuwrap"' not in view
    # View is five groups and Window; each says what its tools are
    tab = out.split('class="rbn-grp rbn-fixed rbn-view"')[1].split(
        ">Window</span>")[0]
    guides = tab.split('class="rbn-grp rbn-vguides"')[1].split(
        ">Guides</span>")[0]
    panels = tab.split('class="rbn-grp rbn-vpanels"')[1].split(
        ">Panels</span>")[0]
    check = tab.split('class="rbn-grp rbn-vcheck"')[1].split(
        ">Check</span>")[0]
    assert 'id="vw-rulers"' in guides and 'id="objects-btn"' in panels
    # Full screen is in View's Window group with Auto-hide, for a calmer tab
    # row
    assert 'id="vw-full"' not in view
    win = out.split('class="rbn-grp rbn-window" data-tab="view"')[1].split(
        ">Window</span>")[0]
    assert 'id="vw-full"' in win
    assert 'id="vw-check"' in check
    assert 'id="dc-play"' not in tab


def test_zoom_is_a_view_control_and_the_page_strip_is_a_page_control(out):
    """Zoom is a View control and the page strip is a page control. Zoom
    changes how big the page looks and nothing about the document or what
    prints, like Guides and Objects, and unlike Page size. The strip is the
    set this page belongs to, the same subject as Layouts and Page size.
    """
    slide = out.split('class="rbn-grp rbn-slide"')[1].split(
        ">Background</span>")[0]   # on the row
    view = out.split('class="rbn-grp rbn-fixed rbn-view"')[1].split(
        ">View</span>")[0]
    # the strip's toggle is in View: it opens and closes a strip in the
    # window; the page is unchanged
    assert 'id="vw-versions"' in view and 'id="vw-versions"' not in slide
    # zoom is in the tab strip, not View: it is the one control you reach
    # for on every tab, and a control a tab can take away cannot be relied
    # on. It is still not a page property.
    assert 'id="zoom-val"' not in view and 'id="zoom-val"' not in slide
    assert 'id="zoom-val"' in out.split('class="deck-zoombar"')[1]
    # View cannot stand down for a selection: an object list is at its most
    # useful when an object is selected
    assert 'rbn-standby rbn-view' not in out
    # the readout renames itself, so it is held to the longest label it can
    # hold -- in characters, so it survives every density rung
    assert ("#zoom-val{min-width:calc(9ch + 2 * var(--rbn-btn-px) + 2px);\n"
            "  justify-content:center;}") in out


def test_side_toolbar_headings_sit_above_their_section(out):
    """A section heading belongs above its section in a vertical list --
    that is how every sidebar reads. Below stays right for the horizontal
    ribbon, where it sits under the group as PowerPoint's does.
    """
    assert ".deck.rbn-side .rbn-lab{order:-1;" in out
    # ...and the order is not reset in side mode, so View/Output fall last
    assert ".deck.rbn-side .rbn-view{border-left:none;}" in out
    assert ".deck.rbn-side .rbn-view{order:0" not in out


def test_rulers_follow_the_slide_when_the_stage_moves(out):
    """Rulers are drawn at the slide's current position, so anything that
    moves the slide must redraw them. The ribbon's observer cannot see the
    docked panel opening, closing or being dragged wider -- and that is
    exactly the slide case, where the panel appears after the rulers are
    first placed and strands them to the left of the page they measure.
    Watching the stage catches all of it. Measured after the fix: 0px
    misalignment before and after a stage resize.
    """
    assert "}).observe(stage);" in out
    assert "if(!deckEl.hidden) syncGuides();" in out


def test_a_shape_can_be_given_a_fill_colour(out):
    """The outline always worked; the fill could not be set by anything in
    the app. Three independent faults stacked: the fill swatches were
    gated to text, so hidden for a shape; the swatch handler had no shape
    branch and wrote a.bg/a.bgc, which no shape renderer reads; and "Solid
    colour…" just copied the outline. A green triangle with a red outline
    was not constructible. Verified after the fix: fill=#39a9c0 with
    stroke=#ff6b57 on the same triangle.
    """
    assert "var showBg=plainText||noteCell||kind==='rect';" in out
    # the mutation writes the fields drawShapeSvg/cssFill read. It lives in
    # fillMut(): presets, recent chips, the picker and the hover preview all
    # share the one implementation
    assert "function fillMut(c){return function(a){" in out
    assert "      a.fill=1;a.fillc=c;\n" in out
    # the custom "+" chip too (a gradient's selected stop takes
    # Apply, as it takes a swatch)
    assert ("else if(isShp(a)){ if(a.grad) fillMut(str)(a); "
            "else {a.fill=1;a.fillc=str;delete a.grad;delete a.fp;} }") in out
    # and the picker prefills from the shape's own fill (from the
    # selected stop of a gradient)
    assert ("if(isShp(a)) return a.grad?gradStops(a.grad)"
            "[gradSelIdx(a)].c") in out
    # two Fill buttons would otherwise both read "Fill". A text box's reads
    # "Box style", beside "Text style", since they hold more than colours.
    assert "((kind==='rect')?'Fill colour ▾':'Box colour ▾')" in out
    # ...and it keeps its icon while being renamed: textContent would wipe
    # the icon along with the old word on every pass
    assert "fcb.innerHTML=bic('fill')+' '" in out


def test_the_opacity_slider_makes_one_undo_entry(out):
    """A range fires one `input` per step, so a single drag pushed ~100
    undo entries and flushed every real edit out of the 50-slot history.
    fmtApply's `quiet` flag exists for exactly this; the crop steppers
    already used it and this control never did.
    """
    assert "if(pct>=100) delete a.op; else a.op=pct/100;},true);" in out
    assert "opRangeEl.addEventListener('change'" in out


def test_the_side_toolbar_actually_stands_up(out):
    """The horizontal ribbon is a fixed-height row of two-row grids. None
    of that survives being stood on its end, so side mode must undo each
    piece -- the height, the row grid, the clipping and View's pinned
    right margin. It undid none of them, so the toggle did nothing.
    """
    side = out.split(".deck.rbn-side .edit-tools.ribbon{")[1].split("}")[0]
    assert "height:auto" in side
    assert "overflow-y:auto" in side
    assert ".deck.rbn-side .rbn-row{display:flex;flex-flow:row wrap;" in out
    # the vertical group divider goes, but not the order: View and Output
    # still sort last, which is the bottom of a column
    assert ".deck.rbn-side .rbn-view{border-left:none;}" in out
    # File-over-Save is a two-row stack only where there are two rows
    assert ".deck.rbn-side .rbn-stack{flex-direction:row;}" in out
    # and it says what it does
    assert "Toolbar on the right" in out
    assert "Toolbar down the side" not in out


def test_the_side_rail_packs_two_up_rather_than_one_per_line(out):
    """Stood on its end, the rail would put one control on every line and
    read as a list of rows. flex-wrap pairs them with nothing measured: a
    control keeps its natural width, two share a line when both fit, a long
    one takes the line to itself. flex-shrink stays 0, because squeezing a
    button truncates a word, which no rung of this toolbar may do.

    On an A0 portrait at 1400x900 this is 12 lines (File 2, Page 3, Insert 4,
    View 2, Output 1).
    """
    assert ".deck.rbn-side .rbn-row{display:flex;flex-flow:row wrap;" in out
    # ...and no wider than its words: a line of the rail is not filled
    assert ".deck.rbn-side .rbn-row>*{flex:0 0 auto;}" in out
    # a cell stays whole wherever it lands -- but must not claim a whole
    # line, which is what pushed undo/redo onto one of their own
    assert ".deck.rbn-side .rbn-cell{height:auto;}" in out
    # scoped to the side rail: the home view's welcome-drop has a full-width
    # row of its own, a different element in a different sheet
    _rail = out[out.index(".deck.rbn-side .rbn-row{"):]
    assert "flex:1 0 100%" not in _rail[:2000]
    # one width for the rail, so the stage, rulers, arrow and Objects pane
    # cannot drift apart
    assert ".deck.rbn-side{--rbn-side-w:226px;}" in out
    assert ".deck.rbn-side .rulers{right:var(--rbn-side-w);}" in out


def test_undo_and_redo_are_one_cell(out):
    """Undo and redo are the same decision in two directions, so they travel
    as one, like the zoom stepper ("whose minus and plus must never end up
    on different rows"). In the side rail's wrapping flow, undo must not close
    one line and redo open the next, alone and stretched the full width of
    the rail.

    The wrapper moves between the panel head and the ribbon with the
    buttons, so it has to answer to both heights.
    """
    row = out.split('<span class="rbn-cell')
    assert any('id="dc-undo"' in part and 'id="dc-redo"' in part
               for part in row[1:]), "undo and redo are not in one cell"
    # the pair travels no further than the top bar, which sizes it once
    assert ".deck-qat .rbn-cell{height:var(--rbn-btn-h);gap:3px;}" in out


def test_the_save_readout_lives_under_save(out):
    """The save readout sits inline in the top bar, so its renames cannot
    move any ribbon control by construction.
    """
    # the readout is inline in the top bar, capped in characters so a long
    # filename cannot reach the controls beside it. It is a block container,
    # or the ellipsis it asks for never fires: an inline-flex's bare text is
    # an anonymous flex item, so 26ch of "autosaved to <file> · 12:41" would
    # be sliced off mid-glyph rather than ellipsised. It takes the ribbon's
    # button height, like every control on the bar.
    assert (".deck-qat .deck-status{display:inline-block;"
            "height:var(--rbn-btn-h);\n  line-height:var(--rbn-btn-h);") in out
    # the display above outranks the base :empty rule, so the empty pill
    # has to be hidden again or it draws as a bare stub
    # The readout reserves a fixed slot so autosave state changes do not
    # shove Save and the neighbouring controls around; fitQat may still
    # remove it deliberately at its compact rung.
    assert ".deck-qat .deck-status:empty{visibility:hidden;}" in out
    assert "var st=$('#deck-status'),bar=$('#edit-tools');" not in out


def test_a_two_row_cell_is_counted_as_two(out):
    """--rbn-cols is "half the visible controls, rounded up", which assumes
    every control is one cell. A .rbn-stack spans both rows, so a File group
    of the File/Save stack plus undo/redo would ask for one column to hold
    three cells and push undo/redo into an implicit third row, over the
    group's own label. A two-row cell is counted as two.
    """
    assert "           &&(c.classList.contains('rbn-stack')" in out
    assert "              ||c.classList.contains('rbn-tall'))){" in out
    assert "          n+=2;last=null;flushPairs();return;" in out
    # ...but not a cell: it is one track high by rule, so `rbn-tall` on one
    # would reserve a row nothing could fill (see
    # test_a_cell_never_claims_both_rows in test_ribbon_metrics.py)
    assert "        if(!c.classList.contains('rbn-cell')" in out


def test_ribbon_group_columns_are_counted_before_every_fit(out):
    """--rbn-cols is a count of what is showing right now, so it goes stale
    the moment anything reveals a control without re-running it.
    applyPage() un-hides #vw-versions ("Slides" / "Versions") after
    syncRibbonGroups has counted, so View would be sized for two controls
    and the third would land in an implicit third grid row, printing over
    the group's label.

    Owning the count in one function that fitEditRibbon calls first makes it
    self-healing, and means the density rungs are judged against the row
    that is actually on screen.
    """
    assert "function sizeRibbonGroups(list){" in out
    # syncRibbonGroups delegates rather than keeping its own copy
    assert "sizeRibbonGroups();" in out
    # ...and the fit re-counts before it measures anything: every group
    # whose controls changed since it was last counted
    fit = out.split("function fitEditRibbon(){")[1].split("function syncViewBtns")[0]
    assert fit.index("if(size.length) sizeRibbonGroups(size);") \
        < fit.index("bar.scrollWidth")
    assert fit.index("ribbonFitPrepare(ctx);") < fit.index("fin=ribbonFitClimb(ctx);")


def test_an_image_resizes_the_picture_not_the_letterbox(out):
    """.an-imgel is object-fit:contain, so a free-form box that no longer
    matches the picture's shape would just grow a letterbox: dragging a wide
    photo downwards would make the selection outline taller while the photo
    stayed the same size.

    The visible Lock aspect ratio switch is authoritative. An unlocked
    picture stretches, a locked one holds its current box shape, and Shift
    momentarily does the opposite during either drag.
    """
    assert "var baseRatio=(a.lockar||(atCorner&&arHeld(a)))?boxRatio:0;" in out
    assert "} else if(a.k==='image'&&!a.crop&&el){" not in out
    # Shift is the momentary opposite of whatever lock is in force now, not
    # just a release for pictures
    assert "var ratio=baseRatio" in out
    assert "?((canFree&&ev.shiftKey)?0:baseRatio)" in out
    assert ":(ev.shiftKey?boxRatio:0);" in out
    # the snap ladder and the height derivation both follow the live
    # decision, not the one made at mousedown. A ratio-locked drag lets one
    # axis snap and the other follow: a side handle the one it owns, a
    # corner the width, or else the height (hBox: a box whose height the
    # handles move, which includes a text box keeping a height, a.fh).
    assert ("if(hBox&&(north||south)&&(!ratio||axisY||(diag&&sx===null))){"
            ) in out
    # the axis that leads depends on the handle: a side handle dragged
    # vertically has the height lead and the width follow
    assert "if(ratio&&lr.height&&lr.width){" in out
    assert "if(axisY&&hBox){" in out
    assert "nw=nh*(lr.height*ratio/lr.width);" in out
    # and the handle says what the switch currently means
    assert "?'Drag to resize (Shift to stretch)'" in out
    assert ":'Drag to resize (Shift to keep the shape)'" in out


def test_arrows_are_drawn_in_a_second_pass(out):
    """An attached endpoint is derived from where its target item is on the
    layer, and annotRectPct measures the rendered element for anything
    auto-sized (text) or aspect-fitted (a figure frame). An arrow drawn in
    the same pass as its target would measure an element not in the DOM yet
    whenever the target comes later in the array, and fall back to its stored
    coordinates, so arrows move on Present.

    Two passes make attachment order-independent. A figure frame settles into
    its fitted box asynchronously (fitFigFrame retries until the <img>
    reports a natural size), so a fit that actually moves the frame asks for
    the arrows alone to be redrawn. Arrows only: redrawing the figures from
    there would fit them again and never settle.
    """
    assert "function drawArrow(layer,s,a,i,svg,svgTop,defs,editing){" in out
    assert "function redrawArrows(layer,s,live,pic){" in out
    assert "if(a.k==='arrow'){_arrows.push(i);return;}" in out
    assert "if(moved) scheduleArrowRedraw(layer);" in out
    # z-order is unchanged: the visible strokes have always gone into
    # svgTop, which is appended last
    assert "layer.appendChild(svgTop);" in out
    # an arrow's visible stroke is not an .an-item, so the build pass
    # never reached it and an animated arrow sat on the slide from the
    # first frame
    assert "$$('.an-item[data-idx],.an-arrow-line[data-idx]',layer)" in out


def test_thumbnails_are_a_scale_model_of_the_slide(out):
    """miniDiagram must draw every kind of object, not only slideCells(), so a
    slide made of text, arrows, shapes or images does not show as an empty
    box and every slide in the strip look identical.

    miniDiagram draws every kind at its page percentage, and markDirty
    refreshes the current slide's thumbnail (the strip is otherwise only
    rebuilt by refresh()).

    Type and stroke get a floor, which is the opposite of the rule fontPx
    follows on the real page, deliberately: the page is the document and must
    stay true to itself, a thumbnail is an index and has to be legible.
    """
    assert "var MINI_H=66;      /* mirrors --mini-h in deck.css */" in out
    assert ".mini-diagram{--mini-h:66px;" in out
    assert "function miniText(d,a,txt,cls,centred,share){" in out
    assert "function miniBox(d,a,cls){" in out
    assert "function miniSw(a){" in out
    # arrows share one overlay in the page's own 0..100 space, so nothing
    # has to be measured in pixels
    assert "sv.setAttribute('preserveAspectRatio','none');" in out
    assert "function refreshThumb(i){" in out
    assert "    refreshThumb(cur);\n  }" in out
    # svg ids must be unique across the whole strip, not just one thumb
    assert "'m'+(miniSeq++)" in out


def test_animations_can_be_removed(out):
    """The None effect must not sit inside a pane you have to know to open,
    with an item selected, looking like any other effect rather than a
    removal. The effects are buttons on the Animate tab, showing which one is
    on, and Clear slide strips the whole slide in one press instead of item by
    item.
    """
    # the per-effect buttons are one gallery button, a strip of tiles in the
    # row itself: separate buttons would be hidden until something was
    # selected, and un-hidden by the very click that moved the ribbon off
    # their tab
    for bid in ("anim-strip",
                "anim-clear"):
        assert f'id="{bid}"' in out, bid
    # Animation is a tab of its own: two groups and seven controls, with the
    # pointing mode and the reading order in the ribbon rather than at the
    # foot of the pane. The gallery is tiles in the row and Whole slide is
    # one button.
    assert 'class="rbn-grp rbn-anim" data-tab="animation"' in out
    assert 'class="rbn-grp rbn-build rbn-compact" data-tab="animation"' in out
    # the pointing mode is "Set order", with its controls in the ribbon (it
    # writes the reading order too, so there is no Reading order button),
    # beside Layers, the timeline
    assert 'id="anim-seq"' in out and 'id="anim-layers"' in out
    assert 'id="anim-order"' not in out
    # the lit button is the way out as well as in
    assert "      if(seqOn()) seqEnd(true); else seqArmStart();" in out
    assert 'class="rbn-grp rbn-anim" data-tab="insert"' not in out
    assert "animRibbonSync=function(){" in out
    assert "revealCount=0;commit(s);" in out


def test_renaming_is_one_committed_action(out):
    """Renaming is one committed action. Three paths used to poke pres.name
    and #pres-name directly, but #pres-name lives in .dc-controls, which is
    display:none while editing, so File > Rename... would focus a 0x0 input
    and appear to do nothing. And the input must not rename on every
    keystroke, lsDel-ing the draft under each prefix (renaming "talk" to
    "talk2" would leave ghosts at "tal", "ta" and "t").

    renamePresentation() commits on Enter or blur and moves the work and not
    just the label: the browser draft, the project entry and the embedded
    copies, with a collision guard in front.
    """
    assert "function renamePresentation(nm,quiet){" in out
    # (nor a name whose file the browser has not answered for yet)
    assert "if(taken.indexOf(nm)>=0||draftUnread(nm)){" in out
    # The new draft must be durable before the only old copy is removed.
    rename = out[out.index("function renamePresentation(nm,quiet){"):
                 out.index("menuAction('#mi-del'")]
    # (the draft store keeps it whatever its size, so the old key is dropped
    # only once the new one holds the deck)
    assert "if(!draftSet(nm,JSON.stringify(moved),true)){" in rename
    assert rename.index("if(!draftSet(nm") < rename.index("draftDel(old);")
    assert rename.index("histRename(old,nm);") < rename.index("pres.name=nm;")
    # the per-keystroke handler is gone, and both doors call the one
    # implementation
    assert "if(old&&old!==pres.name) lsDel(PFX+old);" not in out
    assert "else startQatRename();" in out
    assert "qatName.addEventListener('click',startQatRename);" in out


def test_menu_surfaces_are_opaque(out):
    """--chrome-2 is the surface every menu, dialog, popup and input in the
    app sits on, and it must be opaque (not end in an alpha byte such as 44,
    27% opaque), or every one of them is see-through against whatever is
    behind it, worst on the theme picker, which opens over the ribbon.

    Every consumer that wants translucency mixes its own with color-mix. The
    theme menu computes to rgb(22, 39, 53) on dark and rgb(16, 20, 24) on
    high contrast.
    """
    assert "--chrome-2:#162735;" in out
    assert "#16273544" not in out
    assert "#16352b44" not in out


def test_high_contrast_re_inks_the_surfaces(out):
    """High contrast must re-ink the surfaces, not set only the accent and the
    button faces, which would leave it the ordinary dark theme with brighter
    outlines.
    """
    contrast = out.split("body.th-contrast{")[1].split("}", 1)[0]
    assert "--accent:#6fe3ff;" in contrast
    assert "--chrome:#000000;--chrome-0:#000000;" in contrast
    assert "--paper:#090b0d;--paper-2:#000000;" in contrast
    assert "body.th-contrast .rbn-tab{color:#c8dae6;}" in out
    # a group takes its tab's hue from data-tab, so there is no hand-kept
    # list of group classes to fall out of step, which would leave the
    # colourful theme half-applied
    for tab in ("home", "images", "text", "design", "animation", "view",
                "object"):
        assert f'body.th-colorful .rbn-grp[data-tab="{tab}"]' in out, tab
    for grp in ("rbn-slides", "rbn-furn", "rbn-anim", "rbn-build", "rbn-tbl",
                "rbn-write", "rbn-draw", "rbn-file", "rbn-nbs"):
        assert f"body.th-colorful .{grp}" not in out, grp


def test_fullscreen_takes_the_root_not_the_deck(out):
    """A fullscreen element paints its own subtree and nothing else, and half
    this app's overlays (#color-pop, #find-pop, .jv-scheme-menu and
    #pickbar) are siblings of .deck rather than children of it. Fullscreening
    .deck would make the theme picker, the colour picker, find & replace, the
    cell-pick bar and the playback spotlight invisible while it is on.

    .deck is position:fixed;inset:0 either way, so taking the root instead
    looks identical and stops swallowing the overlays.
    """
    assert "function fullTarget(){" in out
    assert "return document.documentElement;" in out
    assert "fullTarget().requestFullscreen()" in out
    assert "deckEl.requestFullscreen()" not in out


def test_the_tools_fold_away(out):
    """The ribbon is about 100px of a 700px laptop window, and there are long
    stretches (reading it back, rehearsing, nudging one thing into place)
    where the page matters and the tools do not, so the tools fold away.

    The tab strip always stays: it is one button high, it is how you get the
    tools back, and a bar that vanishes completely leaves no way to ask for
    it again. Double-click a tab or Ctrl+F1 toggles, as PowerPoint does.
    """
    assert 'id="rbn-fold"' in out
    assert "function setRibbonFold(on){" in out
    assert ".deck.rbn-fold>.edit-tools{display:none;}" in out
    # the strip survives
    assert ".deck.rbn-fold>.rbn-tabs" not in out
    # a folded bar has no width to measure, so the density ladder stops
    assert "if(deckEl.classList.contains('rbn-fold')) return;" in out
    # the button rule is scoped: unscoped, `.rbn-fold` also matched the
    # deck's own state class, so folding put padding on a fixed;inset:0
    # element and the stage came out smaller than before
    assert ".rbn-tabs .rbn-fold{align-self:center;" in out


def test_open_documents_are_one_list_tabs_or_the_side(out):
    """Open files and presentations are built into one vertical list and one
    ordinary top strip from the same source, but only one is on screen at a
    time: the top strip while they are tabs, the side panel while they are a
    list.
    """
    rail = out.split('class="presrail"')[1].split("</nav>")[0]
    assert 'id="tabstrip"' in rail
    assert 'id="pr-nblabel"' in rail
    assert 'id="open-tabs-row"' in out
    assert 'id="top-tabstrip"' in out
    assert "var tabstrip=$('#tabstrip'),topTabstrip=$('#top-tabstrip')," in out
    assert "if(APP.renderPresentationTabs) APP.renderPresentationTabs();" in out
    assert "function renderTopPresTabs(){" in out
    assert "APP.renderPresentationTabs=renderTopPresTabs;" in out
    assert "top.appendChild(presItem(nm,savedNames,editing,true));" in out
    assert "action.setAttribute('role','tab');" in out
    assert "action.setAttribute('aria-selected',selected?'true':'false');" in out
    assert "    var on=filesAt()==='top'&&(n>0||svTabOn()||rfTabOn());" in out
    assert "    if(openTabsRow) openTabsRow.hidden=!on;" in out
    assert ("body.files-top .presrail,body.files-top .presrail-show"
            "{display:none!important;}") in out
    assert ".presrail .tabstrip{display:flex;flex-direction:column;" in out
    # the tabs sit in the editor's own top bar while it is up, not in the
    # reader's header held up over it
    assert "body.slide-editing:has(#open-tabs-row" not in out
    assert '<span class="qat-tabs-at"></span>' in out
    assert "body.slide-editing .presrail,body.slide-editing .presrail-show" in out
    # the side label only appears when there is something to list
    assert "var nbl=$('#pr-nblabel'); if(nbl) nbl.hidden=!n;" in out


def test_the_equation_editor_is_real(out):
    """"Insert equation" opens an editor with a preview and symbols, not a
    text box containing "$$ E = mc^2 $$" with no way to tell whether what was
    typed is valid.

    There are 104 keys in 5 groups, 96 of them typeset as real symbols;
    clicking the fraction key inserts \\frac{}{} and leaves the caret at
    offset 6, inside the first brace.
    """
    assert 'id="eq-dlg"' in out
    assert "var EQ_PAL=[" in out
    # the KEYS are set in maths, not spelled in LaTeX -- the same
    # words-where-a-picture-belongs problem the fill menu had
    assert "b.className+=' eq-key-tex';" in out
    assert "MathJax.typesetPromise([pal])" in out
    # and a key says its symbol while the maths is not set, never its LaTeX
    assert "}).catch(function(){keys(eqUni);});" in out
    # MathJax fails two different ways and neither of them throws
    assert "var setOk=prev.querySelector('mjx-container');" in out
    assert "if(setOk&&!bad) return;" in out
    assert "That did not typeset" in out
    # says what is missing and when it comes back
    assert "No preview: the maths renderer did not load" in out


def test_locking_says_why_it_cannot(out):
    """Locking pins a figure to its notebook's git commit, which needs the
    local server to reach git, so it only works in the app build. Elsewhere it
    is shown and disabled with a tooltip saying what would make it work,
    rather than vanishing, which reads as a removed feature.
    """
    assert "var isCellRef=(kind==='cell')&&!!a.ref;" in out
    assert "show('#fmt-lockver',isCellRef);" in out
    assert "lvb.disabled=!canLock;" in out
    assert "'This needs the notebook to be in a git repository'" in out
    # ...and the same for Lock all / Unlock all, which live in the Home
    # Update menu
    assert "          b.disabled=!appMode;" in out
    assert "Needs the Junoview app (not a standalone export)" in out


def test_light_themes_re_ink_the_surfaces(out):
    """Light must re-ink --chrome-0..4, not leave them at their dark values
    and rely on a hand-written `body.light .thing{background:#fff}` rule per
    surface. Anything added without one would come out dark-on-light, and an
    override carrying an alpha byte would come out washed.
    """
    light = out.split("body.light{")[1].split("}", 1)[0]
    assert "--chrome:#eef2f6;--chrome-0:#f4f7fa;" in light
    assert "--chrome-ink:#16202b;" in light
    assert "--btn-bg:#ffffff;--btn-border:#b9c7d3;" in light
    assert "body.light.th-lforest{" in out
    # the two overrides that carried alpha
    assert "#fffffff5" not in out
    assert "#fffffff7" not in out
    # panels that hold controls are fully opaque; translucency is for
    # overlays, not for things you click
    assert ("z-index:60;background:var(--chrome-1);"
            "border:1px solid var(--chrome-line);") in out


def test_page_background_left_the_file_menu(out):
    """File is where you open, save and export things; how the deck looks is
    Design. Page background is in the Background dropdown, beside the
    per-slide override, so the two can be seen against each other (22 chips
    in that menu, none in File).
    """
    assert 'id="mi-pagebg"' not in out
    # the two rows sit on the shelf, one over the other. Page colour is on
    # the row, and Apply to says which slides.
    assert 'id="bg-colour-btn"' in out
    assert 'id="bg-scope"' in out


def test_the_save_destination_says_where_not_which_file(out):
    """The save destination says where, not which file: "This browser" or "A
    file on your computer...". The filename is the widest thing that could
    land in that bar, changes when you pick a different file, and answers a
    question nobody asked (is this going somewhere I will find it again?).
    The filename is in the tooltip.
    """
    # with a default folder set it names the folder, the one thing about
    # "where" that is worth the width
    assert "    if(saveTarget==='file')" in out
    assert "      return deckDirName?('Your '+deckDirName+' folder')" in out
    assert "        :'On this computer';" in out
    assert "return 'In this browser';" in out
    assert "return fileName||'a file (not chosen yet)';" not in out


def test_opening_a_file_keeps_saving_to_it(out):
    """Opening a .junoview must keep saving to that file, not import its
    contents and carry on saving to the browser.

    Where the File System Access API exists the app takes a real handle, so
    Save writes straight back. Where it does not, an <input type=file> gives
    contents but no handle, so the target still becomes "a file on your
    computer" and the first Save asks once.
    """
    assert "function openDeckFile(){" in out
    assert "if(window.showOpenFilePicker){" in out
    # (bound to the deck it opened)
    assert ("            bindFile(pres.name,h);\n"
            "            if(!fileName) fileName=f.name||'';") in out
    # the no-handle path still moves the destination off the browser
    assert "        bindFile(pres.name,null);\n        fileName=nm;" in out
    assert out.count("setTarget('file');") >= 3


def test_paste_lands_in_the_same_place_on_another_slide(out):
    """Copying and pasting from one slide to another pastes into the same
    location on the other slide. It is nudged only while it would lie
    exactly on its original or on an earlier copy.
    """
    assert "var clipFrom=-1;" in out
    assert "clipFrom=cur;" in out
    # still the rule Ctrl+V follows, now as one of pasteBuf's three
    # placement modes (see the paste-modes test in test_slide_editor)
    assert "while(dx<90&&pasteCovers(s,dx)) dx+=3;" in out


def test_off_page_items_can_be_reached(out):
    """An item dragged past the page edge must be reachable: the stage must
    not clip it, and must scroll even when the page is not bigger than the
    window.

    The layer stops clipping while editing, strays are outlined so it is
    obvious they are off the page, and the stage grows scrollbars only when
    something is actually out there.
    """
    assert ".annot-layer.an-spill{overflow:visible;}" in out
    assert ".deck.editing .deck-stage.spill{overflow:auto;}" in out
    assert "if(mode==='edit') layer.classList.add('an-spill');" in out
    assert "stage.classList.toggle('spill',spill);" in out
    assert "el.classList.toggle('an-offpage',out);" in out


def test_line_and_paragraph_spacing(out):
    """Line spacing is a multiple of the type size, as every word processor
    states it, so it means the same thing at every zoom and on every page
    size and needs no re-measuring. Paragraph spacing is the half nobody asks
    for until their bullets are touching.
    """
    assert "var LH_STEPS=[" in out
    assert "var PS_STEPS=[" in out
    assert 'id="fmt-lhwrap"' in out
    assert "if(a.lh) d2.style.lineHeight=a.lh;" in out
    # it travels with a named style and with Match slide. Pinned by
    # membership, not by sitting at the end of the array, which would break
    # whenever the list is extended without saying anything true about line
    # spacing.
    assert "'lh','pspace'," in out
    assert "if(d.lh) a.lh=d.lh; else delete a.lh;" in out


def test_typing_a_dash_makes_a_bullet(out):
    """Typing "- " makes a bullet. It fires only on a paragraph with no marker
    yet, so it can never eat a hyphen that was meant to stay (typing "- "
    produces a <ul> with one <li>).

    It acts on the paragraph in place. The box is not rebuilt, because that
    would empty the browser's undo and make Ctrl+Z do nothing: Ctrl+Z gives
    back "- " with the caret after it, and the editor that made the list
    keeps it.
    """
    h = out.split("    function autoList(e){")[1].split("\n    }\n")[0]
    assert "if(!p4||p4.hasAttribute('data-list')) return;" in h
    assert "renderAnnots(" not in h
    # An empty bullet is not an empty box: it keeps its marker and the
    # caret, where clearing it would delete the whole object.
    oe = out.split("    function openEmpty(){")[1].split("\n    }\n")[0]
    assert "if(getVal()) return;" in oe
    assert "var keep=first.cloneNode(false);" in oe
    # ...while a plain empty box opens with nothing in it, so it still wears
    # its "Type..." with the caret in it
    assert ("      if(!first||(!first.hasAttribute('data-list')\n"
            "                  &&!first.hasAttribute('data-lvl'))){\n"
            "        if(el.firstChild) el.innerHTML='';") in oe
    assert out.count("      openEmpty();") == 2
    # A box being typed in is never emptied or drawn again from the
    # file: its first words are not in the file until the commit that
    # follows the last key, and a double-click on a word just typed
    # opens the box again while it is open.
    assert oe.index("if(el.isContentEditable) return;") \
        < oe.index("if(!paraOn){")
    rs = out.split("    function restoreSource(){")[1].split(
        "\n    }\n")[0]
    assert rs.index("if(el.isContentEditable) return;") \
        < rs.index("if(el.classList.contains('an-md')){")


def test_requested_right_click_workflows_are_not_hidden_behind_more(out):
    """Putting an object on other slides, and using a text box's look for
    new boxes, each stand behind a row of their own name, not behind More."""
    one = out[out.index("var CM_ONE=["):out.index("var CM_SEVERAL=[")]
    more = one[one.index("{fly:'More'"):]
    assert "{fly:'Copy to other slides',ic:'copy',of:['repeat']}" in one
    assert "{fly:'Text box',ic:'text',of:['autofit','pages','style']}" in one
    assert "repeat" not in more and "'style'" not in more


def test_the_scratchpad(out):
    """The notes pane has three kinds of note: this slide, the whole talk,
    and a scratchpad that belongs to neither."""
    assert 'id="np-tabs"' in out
    assert 'id="notespane-deck"' in out
    assert 'id="notespane-pad"' in out
    assert "function padList(){" in out
    assert "function renderPad(){" in out
    # notes and the pad travel with the file
    assert "if(typeof p.notes==='string'&&p.notes) out.notes=p.notes;" in out
    assert "if(Array.isArray(p.pad)&&p.pad.length)" in out


def test_layer_folders_are_filing_not_grouping(out):
    """Layer folders are filing, not grouping.

    A folder is only a name on the items in it (layFolder). Selection,
    movement and formatting are unchanged, unlike a group, which moves and
    formats its items as one.
    """
    assert "function folderNames(s){" in out
    assert "if(s.annots[i]) layFolderPut(s.annots[i],nm);" in out
    # the tool's dashed-frame icon comes from SemIcons
    assert "quickTool('frame','New folder'" in out
    # an item filed in a folder must not also appear in the loose list
    assert "if(!ann[i]||(ann[i].grp==null&&!layFolder(ann[i])))" in out


def test_lines_can_be_bent_through_corners(out):
    """A line can be bent through corners the user places by hand.

    Corners win over the canned routes: once one is dragged in, "curved"
    and "elbowed" no longer describe the line. A freshly drawn arrow shows
    one add-handle per segment, and dragging it turns "M242 407 L970 5"
    into a curve through the new corner.
    """
    assert "function arrowMids(a){" in out
    assert "function startMidPoint(layer,s,idx,mi,ev0,was){" in out
    assert "ad.setAttribute('data-addat',sgi);" in out
    assert "h.setAttribute('data-mid',mi);" in out
    # the corners travel with the line
    assert "if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){" in out
    # selecting is not a re-render, so the handles need asking for
    assert "})) redrawArrows(layer,s);" in out


def test_undo_can_see_the_whole_presentation_not_just_its_slides(out):
    """Undo snapshots the whole presentation, not only its slides.

    ``scaleStyles()`` rewrites ``pres.styles`` as well as every text box,
    so a snapshot of the boxes alone leaves the definitions scaled after
    Ctrl+Z, and repeated scale/undo drifts the type size.

    Page size and page background are stored as percentages, so changing
    either leaves the slides identical. They must be in the snapshot, or
    histPush's "nothing changed" guard skips the undo entry.
    """
    assert "function histState(keys){" in out
    # the three that were missing
    assert "page:pres.page||null," in out
    assert "cropMarks:pres.cropMarks||0};" in out
    assert "?pres.styles:null," in out
    # restored as well as recorded: 'layouts' is in the snapshot, so making
    # or deleting a custom slide layout can be undone
    assert ("['wmark','head','foot','styles','tokens','components','cuts',\n"
            "     'guides','masters','layouts','page','cropMarks','live',") in out
    # 'live' is in the list: setRefLive mutates pres.live, and without it
    # the snapshot is identical and histPush's `st===histSnap` check drops
    # the undo entry
    assert "'cropMarks','live',\n     'scale']\n      .forEach(function(k){" in out
    # an empty styles object and no styles object are the same deck, or
    # merely reading a style records a phantom undo step
    assert "(pres.styles&&Object.keys(pres.styles).length)" in out
    # a restored page size is not repainted by refresh()
    assert "if(pageChanged) applyPage();" in out
    # the styles come back as definitions: restyling here would overwrite
    # the restored boxes with the restored definitions
    assert "restyleAll" not in out.split("function histRestore(")[1][:1200]
    # the talk's notes and the scratchpad are in it too, typed quietly and
    # a step when the box is left: a step for each key would push fifty
    # edits of the slides off the end of the stack
    assert "notes:pres.notes||undefined," in out
    assert "pad:(pres.pad&&pres.pad.length)?pres.pad:undefined," in out
    assert "function(){write(el.value);markDirty(true);});" in out


def test_match_slide_moves_a_line_which_has_no_x_y_w_h(out):
    """A line is stored as its two endpoints, not as a box.

    MATCH_PROPS must name the endpoint fields, because an arrow has no
    x/y/w/h: otherwise Match slide counts the arrow as moved and leaves it
    where it was.
    """
    assert "'x1','y1','x2','y2','mid','curve','bend'" in out
    # the heads and the line style travel too
    assert "'head','tail','nohead'," in out
    # ...but the ties do not: c1/c2 name items on the other slide, and an
    # attached end is placed from its tie, so copying one drags the arrow
    # onto a stranger
    assert "'c1'" not in out.split("var MATCH_PROPS=[")[1][:400]
    assert "'c2'" not in out.split("var MATCH_PROPS=[")[1][:400]
    # a freehand stroke's points are its content, never its layout
    assert "'pts'" not in out.split("var MATCH_PROPS=[")[1][:400]


def test_the_view_group_folds_rather_than_letting_the_row_clip(out):
    """The density ladder's last rung promised to drop a group "rather
    than let the row clip". It never dropped anything -- erc-tight only
    tightened padding -- so at 1366px with a text box selected the row ran
    66px over and Bold, Italic, Underline and Layout were clipped away.

    The bar is ``overflow-x:clip`` and must stay that way (a scroll
    container cuts off every downward dropdown at the ribbon's edge), so
    the fix is to fold, not to scroll and not to drop: seven buttons
    become one that opens them as a menu.
    """
    assert 'id="vw-morewrap"' in out and 'id="vw-more-menu"' in out
    assert "function foldViewGroup(on){" in out
    # folded exactly at the rung that is meant to fold it: ribbonFitApply
    # brings the row to that state
    assert ("rung('erc-tight',st.tight);\n    if(viewFolded!==!!st.tight){\n"
            "      foldViewGroup(!!st.tight);") in out
    # ...and the count of showing controls re-run, since seven just left
    assert "      if(vg.length) sizeRibbonGroups(vg);" in out
    # every rung is judged against the full row, or a bar folded at 1280px
    # would stay folded after the window is maximised: the spacing rungs
    # are states with View open and no group folded...
    assert "nostatus:k>=5?1:0,tight:0,F:[]});" in out
    # ...and bringing the row to one opens every group it does not fold
    assert "      if(is&&!want) rbnUnfoldGroup(g);" in out
    # the rows drive the real buttons, so each keeps its implementation
    assert "closeViewMenu();real.click();" in out
    # a row stands in for a toggle, so it has to show the toggle's state
    # (the tick every row that is on has)
    assert ("      if(real.getAttribute('aria-pressed')==='true'){\n"
            "        o.setAttribute('aria-pressed','true');") in out
    # unfolding must not reveal a control this page never had
    assert "viewWasHidden[p[0]]=b.hidden;b.hidden=true;" in out


def test_typed_text_reaches_the_model_without_a_blur(out):
    """On-canvas text is committed on more than `blur`.

    Blur alone is not enough. Ctrl+S while typing would open the browser's
    Save-page dialog. renderAnnots' ``layer.innerHTML=''`` removes the
    focused node, which fires no blur, so a slide change or notebook
    refresh loses the paragraph. Closing the tab loses it. And markDirty
    would not run, so the autosave would not cover the typing.
    """
    assert "function flushTextEdits(){" in out
    # a debounced commit while you type, so a crash costs a phrase
    assert "typeT=setTimeout(function(){commitNow(true);},900);" in out
    # ...which persists without an undo step, or a paragraph would evict
    # real slide edits from the 50-deep stack
    assert "function markDirty(quiet){" in out
    assert "if(!quiet) histPush();" in out
    # every path that persists, re-renders or tears down flushes first
    render = out.split("function renderAnnots(layer,s,incremental){", 1)[1]
    assert render.index("flushTextEdits();") < render.index(
        "if(!prior) layer.innerHTML='';")
    assert "flushTextEdits();   /* the words still in the DOM are part" in out
    assert "if((e.ctrlKey||e.metaKey)&&(e.key==='s'||e.key==='S'))" in out
    # a tab can close or be backgrounded without ever firing blur
    assert "window.addEventListener('pagehide',lastChance);" in out
    # table cells had the identical blur-only shape
    # (the flush commits only words that changed since the last one)
    assert "td.__jvFlush=flushCell;" in out
    assert "      writeCell();markDirty(true);" in out


def test_a_failed_browser_save_is_not_reported_as_a_save(out):
    """A failed browser save is reported as a failure.

    lsSet must not swallow QuotaExceededError: once a draft outgrows the
    ~5MB budget, Save must not toast "Kept in this browser" or the readout
    say "saved". In the browser and static builds that store is the
    presentation.
    """
    assert "function lsIsFull(){return lsFull;}" in out
    # and it names the fix as well as the failure
    assert ("      toast('Not saved: the browser is full. File \\u203a Download '"
            "\n        +'a copy',11000);") in out
    # ...and the readout outranks every other reading while it is true
    assert "el.textContent='Not saved';" in out
    # an image is the thing that fills it, so cap what can arrive
    assert "var IMG_MAX_EDGE=2400;" in out
    # the cap stays, with a second, smaller edge for the copy shown on the
    # page; the original is kept in IndexedDB
    assert "function shrinkImage(img,dataUrl,edge){" in out
    assert "var IMG_VIEW_EDGE=1600;" in out


def test_the_project_file_is_not_clobbered_by_a_second_window(out):
    """The project file is not overwritten by a second window.

    Every tab autosaves its whole view of every presentation shortly after
    each keystroke, so the client sends the revision it last saw and the
    server rejects a stale write.
    """
    assert "{presentations:body,rev:projectRev}" in out
    assert "if(e&&e.status===409&&e.data" in out
    # The merge keeps the click-time deck and takes everyone else's. It
    # must not rediscover pres.name after the request -- the user may have
    # renamed the live deck while the first write was in flight.
    assert "return !p||p.name!==savedName;});" in out
    assert "return p&&p.name===savedName;});" in out
    # api() has to carry the status and body, or there is nothing to merge
    assert "err.status=r.status;err.data=j;" in out


def test_a_rename_or_delete_does_not_strip_the_embedded_figures(out):
    """A rename or delete does not strip embedded figures.

    `projectPres` never carries `emb` (normPres absorbs it into the
    session store), so posting it raw would remove every embedded figure
    from junoview_project.json, and the refs-only autosave would undo
    each manual embed.
    """
    # one saveProject() helper owns the embedAssets save; rename and delete
    # (File menu and rail bins alike) go through it
    assert out.count("    var whole=embedAssets(") == 1
    assert "    var list=projectPres.map(shallowDeck);" in out
    # the conflict retry must not re-post projectPres either: it posts the
    # server's list with this window's change re-applied, because the
    # server's copy is the embedded form and projectPres is not
    assert ("          return projectApply(list,change);},"
            "e.data.presentations);") in out
    assert "        return APP.api('/api/save',{presentations:merged," in out
    assert "function saveProject(change){" in out
    # Every writer of projectPres goes through the one helper, and none
    # posts its own body. Each passes the change it is making, so a
    # revision conflict can re-apply it.
    assert out.count("saveProject();") == 0
    assert out.count("    saveProject({drop:nm});") == 1
    assert out.count("    saveProject({from:old,to:nm});") == 2
    # the idle consolidation that puts the figures back
    assert "function saveToProject(silent,embed){" in out
    # a deliberate Save embeds every deck, after merging in the decks the
    # file holds that this window would not write the same way
    assert ("    if(!silent) body=embedAssets(whole=merged.map(shallowDeck),"
            "{project:1});") in out
    # the merged decks are built and sent in slices
    assert "    var sliced=!!(silent&&embed&&embEnsure());" in out


def test_pdf_export_prints_the_ink(out):
    """Export PDF prints the ink.

    Chrome and Edge default "Background graphics" to off, and every colour
    in a deck is a CSS background, so a dark deck would print as white
    pages with white text.
    """
    assert "print-color-adjust:exact!important;" in out
    assert "-webkit-print-color-adjust:exact!important;" in out
    # the generated documents name their language
    assert "<!doctype html><html lang=\\\"en\\\"><head>" in out \
        or '<html lang="en"><head><meta charset="utf-8">' in out


def test_the_review_is_not_preflight(out):
    """The deck review is separate from preflight.

    `preflight` asks "will this print": per slide, physical (millimetres,
    dpi, contrast). The review asks "does it hold together": deck-wide and
    editorial, about words and figures. Merging them would mix unlike
    problems in one list.
    """
    assert "function deckReview(){" in out
    assert "function reviewLints(){" in out
    assert "function openReview(){" in out
    assert 'id="mi-review"' in out
    # and the panel says which list is which
    assert "is the other list" in out


def test_the_export_is_markdown_because_it_has_to_travel(out):
    """junoview is offline and stays offline; what travels is the words.
    Markdown because it pastes into anything, because a model reads
    structure out of it untold, and because a colleague can read it as
    it stands -- which is the difference between an export and a dump.
    """
    assert "L.push('# '+(pres.name||'Untitled presentation'));" in out
    assert "L.push('### '+slideNo(i)+'. '+(revHeading(sl)||'(untitled)'));" \
        in out
    assert "a.download=spBase('deck')+'.review.md';" in out
    # in reading order, not storage order
    assert "orderedIdx(sl).forEach(function(j){" in out


def test_it_says_where_each_figure_came_from(out):
    """The part no other export of a deck can do: a deck knows its
    figures by notebook anchor, so the review says "the toe map, from
    demo::toe_map" rather than "[image]". Reviewing a talk without
    knowing which figure is which is reviewing it with the pictures cut
    out.
    """
    assert "function revFigLine(sl,a,map){" in out
    assert "bits.push('from '+a.ref);" in out
    assert "bits.push('pasted in, not from a notebook');" in out
    # a table is "Table N" there, as its caption says
    assert "bits[0]=capWord(a)+' '+num+' \\u2014 '+bits[0];" in out \
        or "bits[0]=capWord(a)+' '+num+', '+bits[0];" in out


def test_a_private_item_does_not_travel_in_the_export(out):
    """A private item does not travel in the export.

    The body drops private items, and so does the heading: `filmText`
    names a slide by the first thing written on it, so a slide whose only
    text is an "only me" note must not be headed with that note.
    """
    assert "if(!a||a.hide||a.priv) return;" in out
    assert "function revHeading(sl){" in out
    i = out.index("function revHeading(sl){")
    assert "if(!a||a.hide||a.priv||a.capOf) return;" in out[i:i + 600]


def test_two_spellings_of_one_thing_looks_at_words_and_at_pairs(out):
    """Two spellings of one thing are found, as words and as pairs.

    "sea-level" is one token and "sea level" is two, so both forms are
    collected and normalised by dropping hyphens, spaces and case.

    Forms differing only in the case of the first letter are a sentence
    beginning, not an inconsistency, so "The"/"the" is not reported.

    There is no minimum count: a term said once each way is reported.
    """
    assert "function termKey(w){" in out
    assert "if(i+1<toks.length){" in out
    assert "if(termKey(pair).length>=6) surf(pair);" in out
    assert "return a!==b&&a.slice(1)!==b.slice(1);" in out


def test_each_lint_shows_what_it_counted(out):
    """A heuristic that will not show its working is one you cannot
    argue with. Every lint reports the numbers behind it: how many words
    and how many things on a dense slide, and how many times each
    spelling appeared.
    """
    assert "var DENSE_WORDS=55, DENSE_ITEMS=12;" in out
    # the count says thing or things
    assert "why:wc+' words, '+ic+' thing'+(ic===1?'':'s')+'.'" in out
    # and the title's "?" quotes the threshold the check uses, not a
    # number typed beside it (it said "about 60" while 55 triggered)
    assert "+'\\nAbove about '+DENSE_WORDS+' words a slide" in out
    assert "about 60 words" not in out
    assert "return '\\u201c'+f+'\\u201d \\u00d7'+surfaces[k][f];" in out \
        or "'” ×'+surfaces[k][f]" in out


def test_a_position_lock_does_not_excuse_an_item_from_a_resize(out):
    """A position lock does not excuse an item from a resize.

    selRects must not filter on pinned() for the size-only verbs, or
    "Match widths to the widest" silently skips position-locked items.
    """
    assert "function selRects(sizeOnly){" in out
    assert "if(sizeOnly?lockedAll(a):pinned(a)) return false;" in out
    # The size-only reading is for the verb and for the two gates that offer
    # it (the ribbon's and the right-click menu's), and for a flip, which
    # mirrors a position-locked item where it stands. Everything else keeps
    # the pinned filter. The gates must use it too, or the verb cannot be
    # reached when the selection is locked.
    assert "    var items=selRects(true);\n" in out
    assert "show('#fmt-samewrap',selRectCount(true)>=2);" in out
    assert "var items=selRects(),held=selRects(true).filter(" in out
    assert out.count("selRects(true)") == 2
    assert out.count("selRectCount(true)") == 2
    # the movement verbs must not have drifted onto it
    assert "selRects()" in out


def test_an_alt_click_that_never_moved_is_not_a_copy(out):
    """An Alt-click that never moved does not leave a copy.

    The clone is made on mousedown so that it is the copy that travels.
    If the gesture turns out to be a click, the exact-overlap duplicate
    must be removed: Ctrl+D offsets by CLONE_OFF so a copy is never
    invisible.
    """
    assert "var cloning=false,cloneIdx=null,selWas=selIdxs().slice();" in out
    assert "cloning=true;cloneIdx=clones.slice();" in out
    assert "if(cloning&&!movedAny&&cloneIdx&&cloneIdx.length){" in out
    # spliced from the back, or the second index is wrong by one
    assert ("cloneIdx.slice().sort(function(p,q){return q-p;})\n"
            "        .forEach(function(ci){ann.splice(ci,1);});") in out
    # the selection you had, back; and nothing to undo, because the
    # clone was made quietly in the first place
    assert "if(selWas.length) selectMany(layer,selWas);" in out
    assert ("if(cloning&&!movedAny&&cloneIdx&&cloneIdx.length)"
            "{noCopy();return;}") in out


def test_speaker_notes_cost_one_undo_entry_not_one_per_keystroke(out):
    """Speaker notes cost one undo entry, not one per keystroke.

    Per-slide notes live inside `slides`, so a markDirty that is not quiet
    stringifies every slide and pushes an undo entry per keystroke,
    filling the 50-entry stack. Both notes inputs must follow markDirty's
    quiet pattern.
    """
    # the overlay editor...
    assert ("if(ta.value.trim()) sl.notes=ta.value; else delete sl.notes;"
            in out)
    # ...and the pane, which is the same handler written twice
    assert "markDirty(true);presenterPush();" in out
    # the entry is taken when you leave: on close, on blur, and when the
    # editor walks to another slide
    assert "if(ov&&typeof histPush==='function') histPush();" in out
    assert ("ta.addEventListener('blur',function(){\n"
            "        if(notesT) notesDirty();\n"
            "        if(typeof histPush==='function') histPush();});") in out
