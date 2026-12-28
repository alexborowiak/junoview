"""The editing affordances a poster needs before anyone trusts it in print.

Everything here answers a specific way a real poster goes wrong: a typo that
nothing flagged, an item copied nowhere because there was no clipboard, edges
that never quite agreed, whitespace that was almost even, a figure that
printed soft. String pins against the built page; the behaviour was verified
out-of-band in a headless browser -- spellcheck reported ``true`` on canvas
text, a copy/paste took a poster from 20 items to 21, the pre-print check
found "inside the margin" on a real placement, and crop marks grew the
exported sheet to 851x1199mm while the page stayed exactly A0.
"""

from __future__ import annotations


def test_items_drag_from_their_body_not_a_handle(out):
    """Text boxes are moved by dragging their body, not a handle.

    Click to select and drag, double-click to type. There is no six-dot
    handle, which also sat on top of the artwork being judged.
    """
    assert "function mkHandle" not in out
    assert "an-handle'" not in out          # nothing builds one any more
    assert "el.contentEditable='false';" in out
    assert "el.addEventListener('dblclick'" in out
    # everything drags from its body; only a box being typed in does not
    assert "if(!item.classList.contains('an-editing'))" in out
    assert ".deck.editing .an-text,.deck.editing .an-title{cursor:move;}" in out


def test_the_top_bar_names_what_it_belongs_to(out):
    """Buttons with a void beside them read as floating chrome. For a
    poster this is also the only place the name appears, since the panel
    that normally carries it is hidden.
    """
    assert 'id="deck-title"' in out
    assert "ti.textContent=(mode==='edit'&&pres&&pres.name)?pres.name:'';" in out
    # openDeck calls status() before the mode is set, so it runs again
    assert "if(!creating) renderSlide();\n    /* the bar's title" in out


def test_text_scales_with_the_page_at_every_zoom(out):
    """Text is a percentage of the page height, worked out from the layer
    when the annotations render. Zooming must re-render them, or text keeps
    its old size and overflows its box. There is no hard 9px floor, or at a
    small zoom the text would stop shrinking while its box carried on.
    """
    assert "return Math.max(0.5,h*(size||2.6)/100)+'px';" in out
    assert "Math.max(9,h*(size||2.6)/100)" not in out
    # resizing the page re-renders what is sized from it, including
    # playback, because line weight is page-relative too. The guard is
    # unconditional: 16:9 playback letterboxes as well, and the presented
    # canvas takes the window's shape, so every mode re-renders. The page's
    # size is in the stamp, so a resize re-renders in every mode.
    assert "if(s0&&l0&&l0._zoomStamp!==zoomStamp(slideEl,s0)){" in out
    assert "return [slideEl.style.width,slideEl.style.height,mode," in out
    assert "if(mode==='edit') paintSel(l0);" in out


def test_insert_groups_by_what_a_tool_does(out):
    """Source order is the layout once the rows fill across, so things you
    place share the top row and things you draw share the bottom one. That
    is how Line and Arrow, the same tool with and without a head, end up
    beside each other.
    """
    # the clusters are groups under their own headings: pictures, media,
    # then notebooks and notes, each placing a thing of a known kind;
    # Write words in one of three notations; Draw with an armed tool.
    # Membership and order are pinned, since they are what the eye
    # reads.
    def group(label):
        i = out.index(f">{label}</span>")
        j = out.rindex('<span class="rbn-grp', 0, i)
        return out[j:i]
    place_g = group("Pictures") + group("Media") \
        + group("Notebooks and notes")
    write_g, draw_g = group("Write"), group("Draw")
    # no Chart; the text kinds are a strip; Cancel has a group
    for cid in ("et-image", "et-pimage", "et-flip"):
        assert f'id="{cid}"' in group("Pictures"), cid
    for cid in ("et-media", "et-web"):
        assert f'id="{cid}"' in group("Media"), cid
    for cid in ("et-cell", "et-runcode", "et-notes"):
        assert f'id="{cid}"' in group("Notebooks and notes"), cid
    # (Table is typed content, so it is in Write with the rest)
    assert 'id="et-table"' not in place_g
    assert 'id="ins-chart"' not in out
    # (QR and Table are typed content and belong in Write)
    for cid in ("tx-strip", "dc-maths", "dc-md", "et-table"):
        assert f'id="{cid}"' in write_g, cid
    for cid in ("dc-line", "et-arrow", "dc-draw"):
        assert f'id="{cid}"' in draw_g, cid
    # ...and the shapes are a strip of their own
    assert 'id="shape-strip"' in group("Shapes")
    assert 'id="et-cancel"' in group("Drawing")
    assert out.index(">Pictures</span>") < out.index(">Media</span>") \
        < out.index(">Notebooks and notes</span>") \
        < out.index(">Write</span>") \
        < out.index(">Shapes</span>") < out.index(">Draw</span>")
    # pictures first, notebooks last
    place = [out.index('id="et-image"'), out.index('id="et-media"'),
             out.index('data-tool="cell"')]
    draw = [out.index('id="shape-strip"'), out.index('id="dc-line"'),
            out.index('data-tool="arrow"'), out.index('id="dc-draw"')]
    assert place == sorted(place), "the placing tools are out of order"
    assert draw == sorted(draw), "the drawing tools are out of order"
    assert max(place) < min(draw), "placing and drawing tools are interleaved"
    # Draw comes after Arrow, not between Line and Arrow: the side rail
    # pairs from source order, and putting Draw there would split the
    # Line+Arrow pair.
    # Objects is a way of looking at the page, so it lives in the View
    # group. This is asserted by containment, because View precedes Insert
    # in the markup and is moved after it by CSS order, so source position
    # says nothing about where it appears.
    view = out.split('class="rbn-grp rbn-fixed rbn-view"')[1].split(
        ">View</span>")[0]
    assert 'id="objects-btn"' in view


def test_a_poster_has_what_a_deck_has(out):
    """A poster is a deck with big pages, so the strip, the counter and the
    arrows are all there.
    """
    assert ".deck.poster-page .dc-film" not in out
    assert ".deck.poster-page .deck-count" not in out
    assert ".deck.poster-page .deck-arrow" not in out
    # the group is Background on a slide and on a page alike
    assert "if(slideLab) slideLab.textContent='Background';" in out
    assert "if(nums) nums.hidden=!!pg.poster;" not in out
    # there is no auto-build to gain pages through, since it replaced the
    # whole deck to lay the notebook out again
    assert "#mi-auto-figs" not in out
    # all of it keyed on the page, so switching back to 16:9 restores it
    assert "deckEl.classList.toggle('poster-page',!!pg.poster);" in out


def test_spellcheck_is_on_for_editable_text(out):
    """Spellcheck is on for editable text only, so a typo cannot reach a
    printed A0 poster unflagged while Present and every export stay free of
    squiggles.
    """
    assert "el.spellcheck=true;" in out
    assert "el.spellcheck=false" not in out
    # the canvas must not suppress the native menu that carries spelling
    # suggestions while the caret is in text or a table cell
    menu = out[out.index("    function menuAt(ev){"):
               out.index("    layer.addEventListener('contextmenu',menuAt);")]
    assert "ev.target.closest(" in menu
    assert ('[contenteditable="true"],'
            '[contenteditable="plaintext-only"]') in menu
    assert menu.index("[contenteditable=") < menu.index("ev.preventDefault();")


def test_copy_cut_paste_including_images_from_the_clipboard(out):
    """Ctrl+D duplicates in place, which cannot carry an item to another
    poster and cannot bring anything in. Paste rides the real paste event
    so a screenshot or logo on the system clipboard lands on the page.
    """
    assert "function copySel" in out and "function cutSel" in out
    assert "function pasteBuf" in out and "function pasteImageFile" in out
    assert "document.addEventListener('paste'" in out
    assert "items[i].type.indexOf('image/')===0" in out
    # a pasted group is its own NEW group, rather than joining the source
    # or falling apart into unrelated items
    assert "var copies=independentCopies(clipBuf,s,clipGrpMeta);" in out
    assert "delete cp.grp;" not in out
    # typing into a text box must still paste text, not an annotation. A
    # picture pasted while typing goes on the slide, so the caret case
    # returns only when there is no picture; the words typed so far are
    # their own Undo step
    assert "    if(e.target.isContentEditable){" in out
    assert ("      if(!pic) return;\n      e.preventDefault();\n"
            "      histSettle();\n      try{e.target.blur();}") in out


def test_emptying_a_poster_warns_and_has_an_exact_undo_snapshot(out):
    """A normal object deletion stays quick; removing the whole poster,
    or its page, must cross one shared warning and snapshot boundary.
    """
    assert "function posterWipeGuard(verb,what,needed,go)" in out
    assert "posterSelWipes(s,idxs)" in out
    assert "posterWipeGuard('Cut','everything from this poster'" in out
    assert "posterWipeGuard('Delete','everything from this poster'" in out
    assert "posterWipeGuard('Delete','this poster page'" in out
    assert "posterWipeGuard('Cut','this poster page'" in out
    delete = out.split("  function deleteSel(){", 1)[1] \
        .split("\n  function capHasOne", 1)[0]
    assert delete.index("histSettle();") < delete.index("s.annots.splice(i,1)")
    slide = out.split("  function delSlide(i){", 1)[1] \
        .split("\n  function ", 1)[0]
    assert slide.index("histSettle();") < slide.index("pres.slides.splice(i,1)")


def test_align_and_distribute_measure_the_visual_rect(out):
    """Row and Grid re-arrange into a formation; aligning leaves items
    where they are and makes one edge agree. Equal gaps, not equal
    centres -- with different-sized items it is the whitespace the eye
    measures.
    """
    assert "function alignSel" in out and "function distributeSel" in out
    for edge in ("left", "right", "hcenter", "top", "bottom", "vmiddle"):
        assert f"edge==='{edge}'" in out, edge
    assert "var gap=(span-sum)/(items.length-1);" in out
    assert 'wireFloatDropdown(\'fmt-alignwrap\'' in out
    assert 'id="fmt-align-menu"' in out


def test_centring_on_the_page_says_on_the_page(out):
    """Three rows centre on the page, and two above them align to each
    other. The row's tooltip is its label, so the label is the only place
    the difference is said: "Centre across" beside "Align centres (side to
    side)" would read as the same action."""
    for key, label in (("p:hcenter", "Centre on page left to right"),
                       ("p:vmiddle", "Centre on page top to bottom"),
                       ("p:both", "Centre on page both ways")):
        assert f"['{key}','{label}']" in out, key
    assert "'Centre across'" not in out and "'Centre down'" not in out


def test_equal_gap_guides_while_dragging(out):
    """Only items on the same band count as neighbours, and an edge snap
    beats a gap snap: agreeing with a line is a stronger intention than
    matching a distance.
    """
    assert "function bestGap" in out and "function gapCands" in out
    assert "function drawGapMarks" in out
    assert "var overlap=horiz?(r.b>bb.t&&r.t<bb.b):(r.r>bb.l&&r.l<bb.r);" in out
    assert "if(!bx){" in out and "if(!by){" in out


def test_custom_guides_belong_to_the_presentation(out):
    """Dragged off a ruler, dropped back on it to delete, and saved with
    the poster -- a guide you had to redraw every session is a chore.
    """
    assert "function customGuides" in out and "function startGuideDrag" in out
    # written through one builder, because a guide drag rewrites
    # pres.guides live on every mousemove -- a drag that forgot a
    # field would quietly delete every guide of the kind it forgot
    # (T4's guide boxes nearly were born that way)
    assert "function liveGuides(g){" in out
    assert "if(pres) pres.guides=liveGuides(cg);" in out
    assert "var gone=v==null||v<0||v>100;" in out
    assert "if(gone){cg[axis].splice(idx,1);}" in out
    # the ruler bars take clicks; the rest of the overlay stays transparent
    assert ".ruler{position:absolute;" in out and "pointer-events:auto;}" in out


def test_fonts_come_from_one_table(out):
    """The picker, the canvas CSS and the .pptx writer all read the same
    list, so they cannot drift; an unlisted value is a family you typed
    and passes through to both the browser and PowerPoint.
    """
    assert "var FONTS=[" in out
    assert "function fontCss" in out and "function fontPpt" in out
    assert "FONTS.forEach(function(f){FONTMAP[f.id]=f.css;" in out
    for fam in ("Arial", "Helvetica", "Georgia", "Garamond", "Verdana"):
        assert fam in out, fam
    assert "value=\"__custom\"" in out
    # the pptx writer agrees: a box with no face takes the deck's
    assert "font:fontPpt(a.font||look.font)" in out


def test_preflight_composes_signals_that_already_existed(out):
    """The dpi judgement, the margin, the page bounds and the page
    background were all already known. What was missing was one place
    that asks them all at once.
    """
    assert "function preflight" in out
    assert "function contrast" in out and "function relLum" in out
    assert "runs off the page" in out
    assert "is inside the margin" in out
    assert "Text is hard to read" in out
    assert "Empty frame" in out
    assert "figDpiList(slideEl).forEach" in out
    assert 'id="vw-check"' in out and 'id="preflight"' in out
    # 4.5:1 is the WCAG AA threshold
    assert "cr<4.5" in out


def test_crop_marks_grow_the_sheet_not_the_page(out):
    """An A0 poster must stay 841x1189mm whether or not trim marks are
    asked for; the marks need somewhere to live, so the sheet grows.
    """
    assert "BLEED_MM=5" in out
    assert ":(p.mm[0]+2*bleed)+'mm '+(p.mm[1]+2*bleed)+'mm'};" in out
    assert "+'@media print{@page{size:'+sh1.size+';'" in out
    assert 'id="mi-crop"' in out and "pres.cropMarks" in out
    assert "cropmark cm-" in out
    # always black: an instruction to a machine, not part of the design
    assert ".cropmark::before,.cropmark::after{content:\"\";" in out


def test_a_guide_box_is_never_an_annotation(out):
    """TASKS T4. A guide LINE answers "is this edge where I said"; a guide
    BOX answers "does this belong in this area at all" -- a title band, a
    figure well, the column a poster's text must stay inside.

    The load-bearing part is that a guide is not an annotation. It forks
    off before startDraw, whose whole job is building s.annots entries,
    so there is nothing in the document model to remember to exclude: a
    guide cannot reach a render, a PDF, a .pptx or a saved standalone
    page through somebody forgetting a filter. The CSS says the rest.
    """
    assert "function startGuideBox(layer,p0){" in out
    assert "if(tool==='guide'){\n        startGuideBox(layer," in out
    assert "table:1,flip:1,guide:1,code:1,html:1,runcode:1};" in out
    # nothing about a guide is an annot kind
    assert "k:'guide'" not in out
    # ...and the exclusions it inherits by living in .cguides
    assert ".deck:not(.editing) .cguides{display:none;}" in out
    assert "@media print{.pgrid,.rulers,.cguides{display:none!important;}}" \
        in out
    assert "#print-root .cguides{display:none!important;}" in out


def test_a_guide_box_is_click_through_except_at_its_edges(out):
    """A guide box is mostly empty middle. One clickable rectangle would
    swallow every click on the canvas underneath it -- which, for a box
    drawn round the figure well, is most of the page. Edge strips,
    corners and the move grip listen; nothing else does.
    """
    assert ".cg-box{position:absolute;pointer-events:none;" in out
    assert ".cg-edge{position:absolute;pointer-events:auto;}" in out
    assert ".cg-corner{position:absolute;pointer-events:auto;" in out
    # the grip sits above the top edge, never over the area you are
    # laying out inside -- that middle has to go on taking clicks
    assert ".cg-grip{position:absolute;pointer-events:auto;cursor:move;" in out
    assert "left:50%;margin-left:-9px;top:-11px;" in out
    assert "var GB_SIDES=['t','r','b','l'],GB_CORNERS=['tl','tr','bl','br'];" \
        in out


def test_each_guide_box_handle_resizes_its_own_side(out):
    """Each guide box handle names the coordinates it owns in ``data-side``,
    and 'l' has to rewrite x and w together, or dragging the left edge
    would walk the right one along with it.
    """
    assert "function startGuideBoxResize(ev,i,side){" in out
    assert "var west=side.indexOf('l')>=0,east=side.indexOf('r')>=0;" in out
    assert "if(west){b[0]=o[0]+dx;b[2]=o[2]-dx;}" in out
    assert "if(north){b[1]=o[1]+dy;b[3]=o[3]-dy;}" in out
    # the cursor says which way each one goes -- one cursor:move on all
    # four was the tell that all four did the same thing
    assert ".cg-e-t{left:0;right:0;top:-4px;height:8px;cursor:ns-resize;}" \
        in out
    assert ".cg-c-tl{left:-5px;top:-5px;cursor:nwse-resize;}" in out
    # ...and moving still exists: the grip is the door, Alt/Shift the
    # shortcut, and the dispatcher is the one place that decides
    assert "if(sd==='move'||e.altKey||e.shiftKey) startGuideBoxMove(e,gi);" \
        in out
    assert "else startGuideBoxResize(e,gi,sd);" in out
    # a side pulled through its opposite must not reach the model as a
    # negative width -- it would draw nothing and snap to the wrong line
    assert "function gbNorm(b){" in out
    assert "if(w<0){x+=w;w=-w;}" in out
    # pulled shut is the same as drawn too small: gone, not un-grabbable
    assert ("if(b[2]<GBOX_MIN||b[3]<GBOX_MIN){cg.b.splice(i,1);gbPick(-1);}"
            in out)


def test_a_guide_box_says_how_big_it_is_while_you_drag_it(out):
    """A guide box on a poster is a physical area -- "the figure well is
    380mm across" -- and that number was only knowable by drawing the box
    and then measuring it against the ruler.
    """
    assert "function gbTip(i,b,kind){" in out
    # the page's own millimetres, the units the rulers already speak
    assert "var mm=pageOf().mm;" in out.split("function gbTip(")[1][:600]
    # size while resizing, position while moving
    assert "gbTip(i,cg.b[i],'pos');" in out
    # live only: four permanent labels would shout over the layout
    assert "function gbTipClear(){" in out
    assert ".cg-tip{position:absolute;left:2px;top:2px;pointer-events:none;" \
        in out


def test_a_guide_box_snaps_and_puts_the_tool_back(out):
    """Lining things up with a guide is the entire reason for drawing one,
    so its edges and its middles join the snap targets.

    The tool disarms itself after one box: a guide is furniture you put
    down, not a mode to live in, and a tool that stays armed is a tool
    that gets left armed.
    """
    assert "xs.push(v[0],v[0]+v[2]/2,v[0]+v[2]);" in out
    assert "ys.push(v[1],v[1]+v[3]/2,v[1]+v[3]);" in out
    assert "setCustomGuides(cg);drawCustomGuides(slideEl);gbTipClear();\n" \
        "      /* one box, then back to selecting." in out
    # a drag under the threshold was a click, and leaves nothing behind
    assert "if(box[2]<GBOX_MIN||box[3]<GBOX_MIN) cg.b.splice(idx,1);" in out
    # dropped with its middle off the page: the line guides' delete
    # gesture, not a second one to learn
    assert "if(cx<0||cx>100||cy<0||cy>100){cg.b.splice(i,1);gbPick(-1);}" in out
    # there are four entry points, and the ribbon button is the one anybody
    # finds: the ruler corner lives inside #rulers, so it does not exist
    # unless Rulers are on
    assert 'id="vw-guidebox"' in out and 'data-tool="guide"' in out
    assert "function armGuideBox(){" in out
    assert "if(mode==='edit') setTool('guide');" in out
    assert "if(rc) rc.addEventListener('click',armGuideBox);" in out
    assert "row('Draw a guide box','B',function(){armGuideBox();}," in out
    assert "function clearGuides(boxesOnly){" in out


def test_clearing_every_guide_asks_first_and_is_undoable(out):
    """Clearing every guide asks first and is undoable. A single
    unconfirmed click must not take every guide, and guides must be in the
    undo snapshot. Both are needed.
    """
    # undo reaches them: recorded...
    assert "guides:pres.guides||null," in out
    # ...and restored, in the same array as every other deck-level key.
    # 'layouts' is here because histState snapshots it, and without a
    # restore a custom slide layout could not be undone. pageBg is not in
    # the list: the page colour rides in tokens.
    assert ("'guides','masters','layouts','page',"
            "'cropMarks','live',\n     'scale']\n      .forEach(function(k){") in out
    # the guide layer caches the signature it last drew, so an undo has
    # to ask it again or the restored model is invisible
    assert "if(typeof syncGuides==='function') syncGuides();" in out
    # the question is asked above one guide, not for a click you can simply
    # repeat, and in the editor's own dialog
    assert "    if(n>1){\n      askYes({title:'Clear '+n+' guides?'," in out
    assert "          +' Ctrl+Z brings them back.',\n" in out


def test_guides_can_be_hidden_without_being_deleted(out):
    """Guides can be hidden without being deleted.
    """
    # a view flag beside rulers and grid, defaulting on -- your own
    # guides are things you drew, not furniture you asked for
    assert ("var guides={rulers:false,grid:false,side:false,"
            "custom:true,lock:false};") in out
    assert "if('custom' in _g) guides.custom=!!_g.custom;}" in out
    assert "function guidesShown(){ return guides.custom!==false; }" in out
    # Both halves: hidden guides neither draw...
    assert "if(mode!=='edit'||!guidesShown()||guidesEmpty(cg)){" in out
    # ...nor snap. An invisible line that still pulls items onto itself
    # is worse than either state.
    assert "var cg=guidesShown()?customGuides():{x:[],y:[],b:[]};" in out
    # the same ribbon wiring Rulers and Grid use, and a key of its own
    assert 'id="vw-guides"' in out
    assert "if(cgv) cgv.setAttribute('aria-pressed',guidesShown()" in out
    # (a kind of file that put the button away has no key for it either)
    assert "var hb=kindDoor('#vw-guides'); if(hb) hb.click();" in out
    # arming the tool un-hides what it is about to draw -- once, in
    # setTool, so every door onto it is covered
    assert "if(t==='guide') showCustomGuides(true);" in out


def test_guides_can_be_locked_against_a_stray_drag(out):
    """Guides can be locked. A guide box drawn round a figure has its edge
    strips on the figure's own edges, so grabbing the figure would grab the
    guide, and hiding the guides also stops them snapping. Locked guides
    keep drawing and snapping and take no pointer.

    Like shown-or-hidden it is a way of looking at the page: a view flag
    beside the others, never in the undo snapshot.
    """
    assert "guides.lock=!!_g.lock;" in out
    assert "function guidesLocked(){ return !!guides.lock; }" in out
    assert "function toggleGuideLock(){" in out
    # the markup, the class and the signature that rebuilds on them
    assert "host.classList.toggle('cg-locked',locked);" in out
    assert "+(locked?'|L':'')+'|'+gbPickedHere();" in out
    assert "+(locked?'':GB_SIDES.map(function(sd){" in out
    # the lines have no handles to drop, so the press itself is refused,
    # and so does the CSS
    assert "      if(guidesLocked()) return;\n" in out
    assert ".cguides.cg-locked .cguide{pointer-events:none;}" in out
    # undo never hides, shows or locks anything
    assert "guides:guides.lock" not in out
    assert "guides:guides.custom" not in out
    # a key and a canvas-menu row, driving the one handler
    assert "(e.key==='l'||e.key==='L')){\n        e.preventDefault();\n" \
        "        if(kindDoor('#vw-guides')) toggleGuideLock();" in out
    assert ("cmOn(row('Lock your guides','L',function(){toggleGuideLock();},"
            in out)


def test_a_guide_line_can_be_laid_where_you_right_click(out):
    """A guide line can be laid where the canvas menu was opened. Guide
    lines could otherwise only be dragged off a ruler, which exists only
    while Rulers is on. The canvas menu goes through the same path every
    other guide uses: un-hide, then one undo step.
    """
    assert "function addGuideLine(axis,pct){" in out
    assert "    cg[axis].push(v);\n    showCustomGuides(true);\n"\
        "    setCustomGuides(cg);" in out
    assert "row('Vertical guide here','',function(){"\
        "addGuideLine('x',at.x);}," in out
    assert "row('Horizontal guide here','',function(){"\
        "addGuideLine('y',at.y);}," in out
    # a vertical rule gets its own glyph, not the horizontal one turned
    assert "'vline');" in out
    assert "<i data-ic=\"vline\"></i>" not in out   # built: now artwork
    assert "Vertical guide here" in out


def test_a_guide_box_alone_still_gets_a_layer_to_draw_in(out):
    """A page with guide boxes and no guide lines still gets a layer to
    draw in.

    "Are there any guides at all" must be answered in one place.
    setCustomGuides counted boxes while drawCustomGuides counted only lines,
    so such a page tore its own .cguides layer down and drew nothing.
    """
    assert "function guidesEmpty(g){" in out
    assert "return !g.x.length&&!g.y.length&&!g.b.length;" in out
    assert "if(guidesEmpty(g)) delete pres.guides;" in out
    assert "if(mode!=='edit'||!guidesShown()||guidesEmpty(cg)){" in out
    # the old one-sided test is gone
    assert "(!cg.x.length&&!cg.y.length)" not in out


def test_your_guides_survive_being_re_opened(out):
    """normPres rebuilds the deck field by field, so a deck-level key it
    does not name does not survive. `guides` must be named in both
    histRestore's key list and normPres's, or a guide survives Ctrl+Z and
    the localStorage draft but vanishes when the deck is re-opened from the
    saved copy, the project file or a loaded JSON.

    tests/test_deck_schema_parity cannot catch this on its own, because it
    derives its expectation from normPres.
    """
    assert ("['wmark','head','foot','styles','tokens',\n"
            "     'components','cuts','guides','masters','bib','bibg',"
            "'cite','slot','scale']\n"
            "      .forEach(function(k){") in out


def test_the_slides_group_reads_in_the_order_asked_for(out):
    """The slides group reads New slide, Duplicate, Delete / Layouts,
    Match. Source order is the layout once the row wraps into columns, so
    Layouts sits under New slide and Match under Duplicate.
    """
    # the layouts are a group of their own beside Slides, so the four slide
    # verbs read New, Duplicate, Delete, Match
    order = [out.index('id="hm-newslide"'), out.index('id="hm-dupslide"'),
             out.index('id="hm-delslide"')]
    assert order == sorted(order), "the Slides group is out of order"
    # Match slide is in Apply to other slides, and that group is in Design,
    # where every layout verb lives
    i = out.index('id="hm-match"')
    assert 'data-tab="design"' in out[out.rfind('<span class="rbn-grp', 0, i):i]


def test_both_layout_doors_are_called_the_same_thing(out):
    """The two buttons onto the same picker, on two tabs, use one word.
    Design said "Layouts" and Home said "Layout", so they did not read as
    the same feature.
    """
    # the two SLIDE-layout doors, #lay-btn on Design and #hm-lay on Home.
    # (#fmt-para is also called "Layout" and is a different feature -- the
    # paragraph one -- so it is deliberately left alone.)
    lay = out[out.index('id="lay-btn"'):]
    # (Change layout: it changes this slide's; Home's tiles add one)
    assert "Change layout &#9662;" in lay[:lay.index("</button>")]
    # Home's button is the tiles themselves; a tile there makes a slide, so
    # the group is New slide
    assert 'id="layout-strip"' in out
    assert '<span class="rbn-lab">New slide</span>' in out
    assert 'id="hm-lay"' not in out


def test_cancel_is_last_so_arming_a_tool_shifts_nothing(out):
    """#et-cancel is a static node whose `hidden` bit is what changes.
    Placed between Line and Arrow, arming a tool would un-hide it and push
    every control after it along. At the end of the group, un-hiding
    appends. While a tool other than Freehand is armed, the mode's name and
    Cancel stand in the tab strip where they fit (drawingPlace), so the
    ribbon's groups do not refold.
    """
    # it is a group of its own, after Draw, with the mode's name and a
    # short hint over it, so it appears beside nothing and shifts nothing
    assert out.index('>Draw</span>') < out.index('id="et-status"') \
        < out.index('id="et-cancel"') < out.index('>Drawing</span>')
    assert "var stc=$('#et-status');" in out
    assert "stc.hidden=(t==='select'||t==='draw');" in out


def test_the_maths_palette_keys_are_big_enough_to_read(out):
    """The maths palette keys are big enough to read. At 11px in a 24px box
    a sigma and a summation sign look the same, and the keys exist so you
    can find a symbol by looking for it.
    """
    assert ".eq-key-tex{font-size:15.5px;padding:4px 8px;min-height:32px;" \
        in out
    assert "min-width:34px;background:var(--btn-bg,#ffffff0a);" in out
    assert ".tx-type-menu{min-width:248px;}" in out
