"""The slide/poster editor: its ribbon and the objects you manipulate on the
canvas. Ribbon side: one wrapping flow with a stable group order, the format
bar's object controls, and the crop picker / animation build order it hosts.
Canvas side: snap-to-align guides while dragging, resize from any corner
with free rotation, multi-select arrange, the objects pane
(hide-while-editing, lock), shapes and rich text formatting, images with
crop-to-shape and grouping, per-cell colour and the professional colour
picker, frame chrome that appears only on selection, figure frames hugging
their plot, overflow clipping, undo/redo, PDF export, arrow-nudge, and the
hardening fixes from the adversarial review.
"""

from __future__ import annotations

import re

from helpers_js import effects_js, run_json
from junoview.notebook.presentations import as_presentations


def test_deck_builder_controls_and_frame_parts(out):
    """The deck builder ships a play control, a film strip and a layout row.

    Decluttered builder: no repeated name label, no verbose hints -- the
    controls live in ``dc-controls`` instead. A frame can show a cell's
    code / figure / output part, and split.
    """
    assert 'id="dc-play"' in out and 'id="film-list"' in out
    assert 'id="layout-row"' in out and "buildSlideEditor" in out
    # decluttered builder: no repeated name label, no verbose hints
    assert "dc-controls" in out
    # a frame can show a cell's code / figure / output part, and split
    assert "framePart" in out and "cellFacets" in out
    assert "buildPartChooser" in out and "splitFrame" in out


def test_presentation_opens_in_editor_with_one_mode_toggle(out):
    """builder workflow: a presentation opens in the slide EDITOR by
    default.  The "+ Notebook cell" tool (now a plain tool, not a cyan
    bigcell), the "+ Shapes" dropdown and Present were relocated into the
    slide tool bar.  One mode toggle (dc-edit) swaps slide-editor <->
    notebook view; the old separate "et-notebook" button, "Done" and the
    "Back to slide" pill are gone.
    """
    assert out.count("openDeck('edit')") >= 2
    # the "+ Notebook cell" tool (now a plain tool, not a cyan bigcell), the
    # "+ Shapes" dropdown, and Present relocated into the slide tool bar
    assert 'data-tool="cell"' in out and "From notebook" in out
    assert "et-bigcell" not in out
    # the shapes are a strip of tiles
    assert 'id="shape-strip"' in out and "var SHAPE_LIST" in out
    # One mode toggle (dc-edit) swaps slide-editor <-> notebook view; the old
    # separate "et-notebook" button, "Done" and the "Back to slide" pill are
    # gone
    assert "Swap to notebooks" in out and "Edit slides" in out
    assert 'id="et-notebook"' not in out
    assert 'id="et-done"' not in out and 'id="slide-return"' not in out


def test_snap_to_align_while_dragging(out):
    """Snap to align: dragging or resizing snaps edges and centres to the
    canvas and other objects, with dashed guide lines; Alt disables;
    aspect-locked figures snap width and let height follow the plot ratio
    """
    assert "function snapTargets" in out and "function bestSnap" in out
    assert "function drawSnapGuides" in out and "ev.altKey" in out
    assert ".snapline.snap-v" in out and ".snapline.snap-h" in out


def test_objects_pane_lists_hides_and_locks(out):
    """OBJECTS PANE (layers v1): list every object, hide-while-editing, lock
    """
    assert 'id="selpane"' in out and 'id="objects-btn"' in out
    # hidden is hidden everywhere, so the guard has no "while editing"
    # condition
    assert "function renderSelPane" in out and "      if(a.hide) return;" in out
    assert "an-locked" in out and ".sp-row" in out


def test_slide_object_resize_rotate_and_arrange(out):
    """resize from any corner (opposite corner anchored) + a free-rotation
    grip above the item (Shift snaps to 15°).

    multi-select arrange: Row / Grid, and "Same size" matching the
    first/last-selected (or largest/smallest) item
    """
    assert "an-rs-nw" in out and "an-rs-sw" in out \
        and "t.dataset.corner" in out
    assert "function startRotate" in out and "an-rotate" in out
    assert 'id="fmt-arline"' in out and 'id="fmt-argrid"' in out
    assert "function arrangeRow" in out and "function arrangeGrid" in out
    assert "function sameSize" in out and 'id="fmt-same-menu"' in out


def test_shapes_and_rich_slide_object_formatting(out):
    """Shapes render as SVG paths (star/cloud/...) or glyphs (!/?); box +
    ellipse stay CSS.  The rich slide editor keeps precise pt size,
    alignment, underline/strike, a continuous opacity slider (not fixed
    steps), and per-deck slide numbers.
    """
    assert "var SHAPE_PATHS" in out and "function drawShapeSvg" in out
    assert ".an-rect.an-svgshape" in out and "an-shape-svg" in out
    assert 'id="fmt-op"' in out and 'id="fmt-rotl"' in out
    # rich slide editor: precise pt size, alignment, underline/strike, a
    # continuous opacity slider (not fixed steps), and per-deck slide numbers
    assert 'id="fmt-size"' in out and 'id="fmt-para"' in out
    assert 'id="fmt-under"' in out and 'id="fmt-strike"' in out
    assert 'id="fmt-op"' in out and 'type="range"' in out
    # the numbers toggle is Design's one button
    assert 'id="dc-nums"' in out and "slide-pageno" in out
    assert 'id="mi-nums"' not in out


def test_images_crop_grouping_rich_text_and_build_animations(out):
    """images + crop-to-shape (images and notebook cells), group / ungroup
    with multi-select, rich text that recolours just the highlighted run,
    and build animations (reveal on click).
    """
    assert 'id="et-image"' in out and 'id="img-file"' in out
    assert "function applyCrop" in out and "var CROP_CLIP" in out
    assert 'id="fmt-crop"' in out and "an-image" in out
    # group / ungroup with multi-select
    assert 'id="fmt-group"' in out and 'id="fmt-ungroup"' in out
    assert "function groupMembers" in out and "function paintSel" in out
    # rich text: recolour just the highlighted run
    assert "function colorSelection" in out and "function sanitizeRich" in out
    # build animations (reveal on click)
    assert 'id="vw-anim"' in out and "function slideBuildIdx" in out


def test_cell_colour_and_professional_colour_picker(out):
    """A markdown cell frame carries its own text + background colour, and
    the colour picker is professional: hex / rgb / rgba + alpha + custom
    swatches.
    """
    assert "function applyCellColor" in out and "--nb-tx" in out
    # the swatch handlers go through textMut/fillMut (shared with the
    # recent chips and the hover preview)
    assert "if(a.k==='cell') a.txcol=c;" in out
    assert "if(a.k==='cell'){a.bgcol=c;}" in out
    # professional colour picker: hex / rgb / rgba + alpha. It is a section
    # of each colour menu rather than a popup behind a rainbow chip.
    assert 'id="color-pop"' in out and 'id="cp-hex"' in out
    assert 'id="cp-rgb"' in out and 'id="cp-alpha"' in out
    assert 'id="sw-custom"' not in out and 'id="swbg-custom"' not in out
    assert "function parseColor" in out and "function openColorPop" in out
    assert "function cpMountInline(menu,target){" in out


def test_edit_frame_chrome_appears_only_when_selected(out):
    """slide-editor declutter: an unselected edit frame is transparent +
    borderless and its chrome (border/title/Replace/parts) returns only
    when selected.

    Object controls (Replace + code/figure/output part-picker) now live in
    the ribbon, not floating on the frame; a placed figure is just the
    figure.  Locate in notebook jumps to the frame's source card.
    """
    assert (".deck.editing .an-cell{cursor:move;background:none;"
            "border-color:transparent" in out)
    assert ".deck.editing .an-cell.sel .an-cellbtn{display:block" in out
    assert ".deck.editing .an-cell.sel .cellparts" in out
    # Object controls (Replace + code/figure/output part-picker) now live
    # in the ribbon, not floating on the frame; a placed figure is just
    # the figure
    assert 'id="fmt-parts"' in out and "rbn-partslot" in out
    # ribbon Object group: Locate in notebook jumps to the frame's source
    # card
    assert 'id="fmt-locate"' in out and "#fmt-locate" in out


def test_figure_frame_hugs_its_plot(out):
    """A figure frame hugs its plot.

    The frame element fits the image's contained rect with no inner
    padding and no title header, so the selection outline sits exactly on
    the plot.
    """
    assert "function fitFigFrame" in out and "an-figonly" in out
    assert "function figFit" in out
    assert ".an-cell.an-figonly .figframe{padding:0;}" in out
    assert ".an-cell.an-figonly .cardbody{padding:0;}" in out


def test_overflow_clipping_and_placeholder_chrome(out):
    """Thumbnails clip, the tree canvas never clips, placeholders overlay.

    A figure dragged past the slide edge can't bleed into the next
    thumbnail; the tree canvas sizes to its widest lane so centered lanes
    never clip left; the empty placeholder keeps its dashed box while the
    header is an overlay (out of flow) so selecting a frame doesn't
    reflow the figure.
    """
    # thumbnail slide surfaces clip overflow (a figure dragged past the
    # slide edge can't bleed into the next thumbnail)
    assert "margin:0;width:100%;overflow:hidden" in out
    # tree canvas sizes to its widest lane so centered lanes never clip
    # left
    assert "width:max-content" in out
    # the empty placeholder keeps its dashed box; the header is an overlay
    # (out of flow) so selecting a frame doesn't reflow the figure
    assert (".deck.editing .an-cell.empty{background:"
            "color-mix(in srgb,var(--chrome-1,#0e1926) 60%,transparent)"
            in out)
    assert ".deck.editing .an-cell.sel .an-cellhead" in out
    assert ".pane.filled .an-cellhead{position:absolute" in out


def test_editor_hardening_from_adversarial_review(out):
    """Fixes that came out of the adversarial review of the editor batch.

    Each assert pins one crash/corruption class that was found there.
    """
    assert "an-prebuild" in out and "@keyframes anIn-fade" in out
    # hardening from the adversarial review of the editor batch:
    # - rich-text sanitiser parses inertly (template) + re-walks unwrapped
    #   nodes
    assert "createElement('template')" in out and "tpl.content" in out
    # - Crop/Animate menus float (position:fixed) out of the format-bar
    #   overflow
    assert "function floatMenu" in out and "menu.style.position='fixed'" in out
    # - the slide-numbers preference survives normalisation/reload
    assert "out.showNums=1" in out
    # - selection never carries across slides (no phantom group
    #   moves/crashes)
    assert "selAnnot=null;selSet=[];refresh()" in out
    assert "if(cur===prev){autoArm();return;}" in out
    # - formatting applies to the whole selection; text-align actually
    #   positions
    assert "targets=selSet.filter" in out and "flex:1;}" in out


def test_launch_polish_undo_pdf_nudge_and_tour_text(out):
    """launch-polish batch: undo/redo, PDF export, arrow-nudge, bigger
    tour text.
    """
    assert 'id="dc-undo"' in out and 'id="dc-redo"' in out
    assert "function undo(){" in out and "function histPush()" in out
    assert 'id="mi-pdf"' in out and "function printDeck" in out \
        and "print-page" in out
    assert "function nudgeSel" in out
    assert ".tour-text{font-size:15.5px" in out


def test_ribbon_is_one_flow_with_stable_group_order(out):
    """Ribbon declutter: one flow (static and format groups share the row),
    no Select/Delete group (Esc deselects, Del removes), Animate merged into
    an Effects group, and common groups (Arrange, Effects) first so buttons
    do not jump between selection types. The ribbon part-picker pills dress
    like the other ribbon buttons.

    The row does not wrap: groups fragmenting across rows read as clutter.
    """
    assert ".rbn-static{display:contents;}" in out
    assert ".et-fmt{display:contents;}" in out
    # hidden format groups leave the layout: reserving their rows as
    # visibility:hidden would leave a permanent dead band
    assert ".et-fmt[hidden]{display:none;}" in out
    # the stage still re-fits when the ribbon's box changes; that observer
    # now also drives the density ladder, so it is asserted by behaviour
    # rather than by its exact source text
    assert "new ResizeObserver(function(){" in out
    assert "fitEditRibbon();applyZoom();" in out
    assert 'id="et-del"' not in out and 'data-tool="select"' not in out
    # the Effects group is gone: opacity is in Colour, and the one door to
    # the Animations pane is View's
    assert ">Effects</span>" not in out and 'id="vw-anim"' in out
    assert out.index('id="fmt-front"') < out.index('id="fmt-txlab"')
    # the ribbon part-picker pills dress like the other ribbon buttons
    assert "#fmt-parts .cellpartbtn{" in out


def test_poster_editing_ergonomics_pinch_zoom_escape_and_placement(out):
    """Poster editing: pinch zooms the page, the hidden rail keeps a way
    back, and create-mode clicks fill frames.

    A trackpad pinch arrives as ctrl+wheel: a non-passive listener on the
    stage calls preventDefault on the browser zoom and rescales the page
    around the cursor (rect-anchored, so margin:auto centring and the
    .zoomed overflow flip are handled by measurement, not arithmetic). The
    rail's reveal tab and auto-hide peek sit above the deck editor
    (z-index 130 > 100) so the side bar cannot be lost. And with no frame
    armed, a clicked card takes the first empty frame in reading order
    instead of toasting on every click.
    """
    assert "stage.addEventListener('wheel',function(e){" in out
    assert "zoomGlide(zoomNow()*Math.exp(-d*0.002),e.clientX,e.clientY);" in out
    assert "stage.scrollLeft+=(nr.left+fx*nr.width)-cx;" in out
    assert "},{passive:false});" in out
    assert (".presrail-show{position:fixed;left:0;bottom:20px;"
            "z-index:130;" in out)
    assert "body.prrail-auto.prrail-peek .presrail{z-index:130;}" in out
    assert "if(best) target=best;" in out
    assert "Every frame is full" in out


def test_format_bar_carries_the_object_controls(out):
    """The format bar ships font, list, shape, duplicate, bring-to-front,
    the picker bar and Replace -- and tooltips on a light-theme app top.
    """
    assert 'id="fmt-font"' in out and "body.light .apptop" in out
    assert "apptip" in out
    assert 'id="fmt-parawrap"' in out and 'id="fmt-shape"' in out
    assert 'id="fmt-dup"' in out and 'id="fmt-front"' in out
    assert 'id="pickbar"' in out and 'id="fmt-replace"' in out


def test_ribbon_groups_crop_picker_and_animation_build_order(out):
    """PowerPoint-style ribbon plus the crop/animate tools it hosts.

    The ribbon has labelled groups and colour swatches for arrows/shapes;
    crop is a visual shape picker (icons) and a cropped figure fills its
    frame; animations get an "Appear" effect + a build-order pane (items
    can share a build so they appear together).
    """
    # PowerPoint-style ribbon: labelled groups; colour swatches for
    # arrows/shapes
    assert "edit-tools ribbon" in out and 'class="rbn-grp"' in out
    assert 'class="rbn-lab"' in out and "function syncRibbonGroups" in out
    assert "colourable=isText||kind==='arrow'||kind==='rect'" in out
    # crop is a visual shape picker (icons) + a cropped figure fills its
    # frame; animations get an "Appear" effect + a build-order pane (items
    # can share a build so they appear together)
    assert "function cropIcon" in out and "an-cropped" in out
    assert "function slideBuildSteps" in out and "function animSeq" in out
    # the pane carries no effect buttons of its own; the ribbon's Effect
    # strip is the one chooser
    assert "anim-pane" in out and "anim-effb" not in out
    assert "{id:'appear',a:'Appear'," in out
    assert "{id:'fade',a:'Fade'," in out


def test_page_size_preset_and_zoom(out):
    """PAGE size / POSTER: a per-presentation preset (16:9, 4:3, A4-A0) --
    one builder for slides and posters; zoom while editing; the preset
    survives JS normPres and the Python save path; PDF exports at size
    """
    assert "var PAGE_PRESETS" in out and 'id="page-strip"' in out
    assert "--page-ar" in out and "function applyZoom" in out
    assert 'id="zoom-in"' in out and 'id="zoom-out"' in out
    assert "out.page=p.page" in out
    assert as_presentations([{"name": "po", "page": "a0p",
                               "slides": []}])[0]["page"] == "a0p"
    assert "page" not in as_presentations([{"name": "s", "slides": []}])[0]
    assert ".deck.editing .deck-stage.zoomed{overflow:auto" in out


def test_objects_pane_groups_are_folders_with_names_and_colours(out):
    """The Objects pane has organising tools: create folders, group things,
    rename groups, change group colour, duplicate.

    Grouped items render under a folder row: a colour chip (click cycles a
    fixed palette), a name (double-click or the pencil renames), and a
    whole-group duplicate. Group metadata lives in s.grpmeta and is copied
    by normPres, because a slide field not listed there silently dies on
    the next load.
    """
    assert "function grpMeta(s,g){" in out
    assert "function dupAnnots(idxs){" in out
    assert "var GRP_COLORS=" in out
    assert "if(s.grpmeta) o.grpmeta=deep(s.grpmeta);" in out
    assert "f.className='sp-folder';" in out
    assert "if(m2.name) m2.name+=' copy';" in out
    # pane rows multi-select so Group is reachable from the pane
    assert "selectAnnot(l,i,ev.ctrlKey||ev.metaKey);" in out


def test_slides_have_their_own_background_and_border(out):
    """File > Page background stays presentation-wide; the Background menu
    in the Slide group sets this slide's colour and an inset border.

    The border is sized in the same 720-page currency as line weight so it
    scales with the page, and both fields go into the print root and the
    .pptx.
    """
    assert 'id="bg-colour-btn"' in out and 'id="bg-scope"' in out
    # slide > master > deck: the slide's colour still wins
    # The last fallback is the deck's own Page background token, not a
    # literal, so changing it in Theme colours takes effect. Its default is
    # this colour, so nothing moves by default.
    # One resolver for the page's colour: the token is the store, and a
    # saved pres.pageBg is absorbed into it by normPres
    assert "  function deckPageBg(){return tokVal('@page');}" in out
    assert "    return tokVal((s&&s.bg)||mbg||'@page');" in out
    assert "    var bg=pageBgOf(s0);" in out
    assert "if(typeof s.bg==='string'&&s.bg) o.bg=s.bg;" in out
    assert "if(s.border) o.border=deep(s.border);" in out
    assert "(bd.w||4)/SW_REF_H*h" in out
    # .pptx wants one colour, and a gradient background has none, so the
    # export takes its first stop
    # the export inherits the master's bg too
    assert ("return {bg:bgSolid(tokVal(ent.s.bg)\n"
            "            ||(mm3&&tokVal(mm3.bg))||bg),items:its,") in out
    # renderSlide re-applies, so walking the deck repaints each slide's own
    assert ("applyPageBg();          "
            "/* this slide may carry its own background */") in out


def test_panes_dock_beside_the_page_and_are_draggable_and_remembered(out):
    """Objects / Animations / Versions / Print check share one shell that
    drags by its header, resizes by its native corner grip, and remembers
    where you put it (localStorage jv-panes), restored on the next open.

    The shell docks rather than floating over the page. Every one of these
    is a list you consult while working on the thing underneath, so
    covering that thing would be backwards. The stage gives up the width
    and sizeSlideTo re-fits the page into what is left, so the slide gets
    smaller and stays wholly visible.

    There is no Notebooks pane: the notebook list lives at the top of the
    left column, on screen the whole time.
    """
    assert 'id="nbspane"' not in out
    assert 'id="dc-nbs-menu"' not in out
    assert "function wirePane(pane){" in out
    assert "var PANE_KEY='jv-panes';" in out
    for pid in ("'selpane'", "'animpane'", "'preflight'"):
        assert pid in out
    assert ".selpane{resize:both;overflow:hidden;" in out
    # docking: one width variable drives the pane and the stage's padding,
    # so they can never disagree
    # 272 because a row is a dot, a name, an eye, a lock and a build number,
    # and at 232 the name gave way
    assert ".deck{--pane-w:272px;}" in out
    assert (".deck.pane-open .deck-stage{"
            "padding-right:calc(var(--pane-w) + 40px);}") in out
    assert "function syncPaneDock(){" in out


def test_everyday_panes_have_a_real_side_dock(out):
    """Edge tabs recover minimized or auto-hidden panes."""
    assert 'class="pane-tabs" id="pane-tabs"' in out
    for pane in ("selpane", "notespane", "linkpane"):
        assert f'data-pane="{pane}"' in out
    assert 'data-pane-pop="selpane"' in out
    assert 'data-pane-auto="notespane"' in out
    assert 'data-pane-pop="linkpane"' in out
    assert "function paneTabsBoot(){" in out
    assert "paneTabsBoot();" in out
    assert ".deck.pane-open .pane-tabs{right:var(--pane-w);}" in out
    # watched, not trusted to the call sites: the panes are opened from
    # several places and one forgetting to dock would put a pane back over
    # the page
    assert "attributeFilter:['hidden']" in out
    # Moved and resized are different states. The ResizeObserver fires the
    # moment a pane is first shown, so treating them alike would record an
    # x/y for every pane, mark it "moved" on the next load and stop it ever
    # docking again. Only a drag sets `moved`.
    assert "paneSave(id,{moved:1,x:pane.offsetLeft,y:pane.offsetTop," in out
    assert "if(box.moved){" in out
    # and the strip reserved is the width the pane actually has, since it
    # is resizable
    assert "Math.round(docked.offsetWidth||232)+'px'," in out


def test_linked_copies_are_a_persistent_side_pane_not_ribbon_tiles(out):
    assert 'id="linkpane"' in out
    assert 'data-linktab="create"' in out
    assert 'data-linktab="copies"' in out
    assert "function renderLinkPane(){" in out
    assert "function cmpPaneUseSelection(){" in out
    assert "function cmpPaneAdd(){" in out
    assert "show('#fmt-cmp-addwrap',isNum&&selCount>=1);" in out
    assert "show('#fmt-cmp-find',false);" in out
    # a count of the other copies, never "no others yet"
    assert "others===1?'One clone':(others+' clones')" in out
    assert ":'no others yet')" not in out


def test_cell_content_scales_with_the_page(out):
    """A placed notebook cell's body is zoomed by a.ts x pageScale, the same
    720-reference currency as text and line weight, so zooming does not
    change its size relative to the poster or slide. Print/export layers
    measure about 720px, so exports are unaffected."""
    assert "var kz=pageScale(layer)||1;" in out
    assert "b.style.zoom=(a.ts||1)*kz;" in out
    assert "vb.style.zoom=(a.ts||1)*kz;" in out
    assert "ch.style.zoom=kz;" in out
    # exactly one unscaled site survives: the builder panel's slot
    # preview, which is a thumbnail, not the zoomable canvas
    assert out.count("if(a.ts) b.style.zoom=a.ts;") == 1


def test_rail_has_one_new_button_and_per_row_delete(out):
    """The rail has one "+ New..." menu rather than four "+ New ..."
    buttons, and every rail row has a hover-delete with a confirm. The
    original buttons stay hidden so their handlers keep working; the menu
    rows click them.

    The rail lists what is open now, so its x closes the row the way a
    notebook tab's does; the confirmed delete stays behind File > Delete
    presentation (deletePresByName). The .pr-del class and its hover rule
    are unchanged.
    """
    assert 'id="pr-newbtn"' in out and 'id="pr-newmenu"' in out
    for f in ("pr-new", "pr-newpost", "pr-newview", "pr-newfold"):
        assert '<button class="pr-btn" hidden id="' + f + '"' in out
    assert "function deletePresByName(nm,shown){" in out
    assert "del.className=top?'tab-b':'pr-del';" in out
    assert "  function askDeleteDeck(nm,go){" in out
    assert ".pr-item:hover .pr-del,.pr-item.current .pr-del" in out


def test_the_notebook_block_is_gone_from_above_the_thumbnails(out):
    """The notebook block above the thumbnails is gone: the back-to-notebooks
    button, the notebook list and refresh-all (handled by the update
    button) are not there. Everything above the thumbnails is height the
    thumbnails do not get.
    """
    assert 'id="dc-nbs"' not in out
    assert "function buildNbsInto" not in out
    assert "setTimeout(renderNbsMenu,600);" not in out
    assert "mb.innerHTML=bic('menu')+' More';" not in out
    assert "acts2.className='sh-menu nbs-more-menu';" not in out
    assert ".dc-nbs-body{" not in out and ".dc-nbrow{" not in out
    assert "var NBS_FOLD_KEY" not in out
    # the way in to a notebook is still where you ask for a figure
    assert "        if(!(APP.order&&APP.order.length)){" in out
    assert "          if(tb){toast('Open a notebook to pick a figure from');" in out
    # the lock trio kept its words and its app-only treatment, one per
    # row in the Update menu -- which is a LIST, not .sh-menu's grid
    for label in ("Lock all figures", "Unlock all", "Load locked versions"):
        assert label in out
    assert '<div class="sh-menu upd-menu" id="hm-upd-menu" hidden></div>' in out
    assert ".sh-menu.upd-menu{display:block;width:250px;padding:5px;}" in out
    assert (".upd-menu .dbtn{display:flex;width:100%;text-align:left;\n"
            "  white-space:normal;margin-top:3px;}") in out


def test_browser_saves_offer_a_way_out(out):
    """The "autosaved to browser" readout is itself clickable and titled,
    and opens the save-to-file picker. One helper is called from both status
    branches, because the manual web-save branch returns early.
    """
    assert "function markSaveClickable(el){" in out
    # one call for each readout that is a way to Save: the file-waiting
    # readout, a browser-kept deck untouched since it was opened ("saved to
    # browser"), and a collection edited away from its own tab and not yet
    # in the project file ("unsaved"). The "click to reopen" readout marks
    # itself, being a read and not a save.
    assert out.count("markSaveClickable(el);") == 5
    # clicking saves: a thing that says "autosaved" invites saving, not a
    # destination dialog
    assert "var sb=$('#dc-save'); if(sb) sb.click();" in out


def test_the_ribbon_is_tabbed(out):
    """The ribbon is split into tabs, because one ribbon could not hold the
    editor: every control added a density rung, so the row spent its life
    at the tight end of the ladder.

    A tab is a filter, nothing more: each group declares its data-tab and
    everything off-tab leaves the row entirely (display:none, so it costs
    nothing in the width fitEditRibbon measures). The density ladder is
    unchanged underneath; with fewer groups in the row it rarely has to
    fire.

    Style and Object split selection-driven controls into appearance and
    structure. They appear with a selection and leave again when they have
    no controls to offer, so clicking a thing does not take Home over and
    change its contents.
    """
    assert 'class="rbn-tabs" id="rbn-tabs"' in out
    # The page-level tabs, plus a contextual tab so an ordinary selection
    # does not rewrite Home. Animation is its own tab because a build is
    # given to a full slide, the opposite moment from Insert. View holds
    # the page-looking tools, while Home holds the layout system. Insert is
    # two tabs, Images and Text; Style separates visual treatment from the
    # selected object's structure.
    for t in ("home", "images", "text", "design", "animation", "view",
              "style", "object"):
        assert f'id="rbn-tab-{t}"' in out, t
        assert f"'{t}'" in out
    assert 'id="rbn-tab-insert"' not in out
    # ...and a talk of several presentations has a tab
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in out
    # Object keeps source, picture and structural operations; Style keeps
    # the three appearance groups. Object also shows what the clones share
    # while a clone is selected, and a code box's text size and box, as a
    # text box's are.
    assert len(re.findall(
        r'class="rbn-grp[^\"]*" data-tab="object"', out
    )) == 11  # Shape; a selected flip book gains Insert and Flip book
    assert len(re.findall(
        r'class="rbn-grp[^\"]*" data-tab="style"', out
    )) == 7   # Crop, Corrections and the zooms (no code
    #           groups); Text style and Colour are groups of their own
    assert 'class="rbn-grp rbn-fontgrp" data-tab="style"' in out
    assert 'class="rbn-grp rbn-paragrp" data-tab="style"' in out
    assert 'class="rbn-grp rbn-tbl" data-tab="object"' in out
    assert 'id="rbn-tab-animate"' not in out
    # a browser remembering one of the retired tabs lands on its new host
    assert "if(t==='animate') t='animation';" in out
    assert "function setTab(t,transient){" in out
    assert "function applyTab(){" in out
    # the filter runs before anything measures the row. That ordering is
    # the invariant, not the position in the function. The emptiness pass
    # runs ahead of it, because whether a group is empty does not depend on
    # which tab is showing, and the tab decisions need that answer first.
    i = out.index("function syncRibbonGroups(){")
    # bounded by the next function definition, not by a byte count, so a
    # comment added inside the body cannot push applyTab() past a fixed
    # window and fail an ordering test for an unrelated reason
    block = out[i:out.index("function sizeRibbonGroups(list){", i)]
    assert "applyTab();" in block
    assert block.index("applyTab();") < block.index("sizeRibbonGroups();")
    # a poster has no build, so the whole Animate group stands down there,
    # including the gallery's button (a slide-wide control too) and the two
    # Order buttons on the ribbon: a poster has nothing to sequence
    # the strip's frame (the atom a layout moves), and every other
    # Animation group's frame with it, so the tab leaves the strip
    # the chosen tab is remembered per project
    assert "function tabKey(){return 'jv-deck-tab:'+SCOPE;}" in out


def test_bullets_are_a_real_list_model(out):
    """a.list must not draw a <ul> from a.text's newlines while a.html, the
    rich version of the same box, sits untouched underneath. Turning
    bullets off would fall back to that stale a.html and make the list
    vanish.

    There is one content field. a.list says 'bullet' or 'number' and the
    items live in a.html as bare <li>s, so switching markers rewrites no
    content; setListStyle converts on the way in and on the way out. ul/ol/
    li are in RICH_TAGS, which lets bold inside a bullet and a nested
    sub-level survive the round trip.
    """
    # still one content field: the box's paragraphs, each with its level
    # and marker, read from any shape ever stored (parasFrom) and written
    # back canonical (parasStore). The box-wide a.list is an older deck's
    # way of saying it, read and then taken off.
    assert "function listOf(a){" in out
    assert "function parasFrom(a,t,h){" in out
    assert "function parasStore(a,n,ps){" in out
    assert "ul:1,ol:1,li:1" in out   # (sup/sub follow)
    # `li` belongs here too: an older deck's box-wide list stores bare
    # <li>s, and a pasted list arrives as ul/ol/li
    # (the link on words follows)
    assert "'span[style],font,b,strong,i,em,u,s,ul,ol,li,sup,sub,a')};" in out
    # a legacy deck stored a.list as the boolean 1
    assert ("var v=a&&a.list?(a.list===true||a.list===1?'bullet'"
            ":a.list):0;") in out
    # a kind this build does not know falls back to its family rather than
    # to no list at all
    assert "if(v&&!listKind(v)) v=(v==='number')?'number':'bullet';" in out
    # an older box-wide list's items are read inside their list, as the
    # slide drew them
    assert "h='<'+tg+' data-list=\"'+lst+'\">'+h+'</'+tg+'>';" in out
    # Tab moves the paragraph(s) a level, bullet or not, and never leaves
    # the box
    assert "paraEdit(el,ps,function(p){paraLevel(p,e.shiftKey?-1:1);});" \
        in out


def test_find_and_replace_searches_the_model(out):
    """A browser find can only see the one slide that happens to be
    rendered. So Ctrl+F searches the model: every text box, list item,
    title, subtitle and table cell on every slide.

    A placed notebook card is deliberately not searchable: its words belong
    to the notebook, and rewriting them here would put the slide and its
    source out of step with no way to tell.
    """
    assert 'class="find-pop" id="find-pop"' in out
    assert "function replaceAll(){" in out
    assert "if(window.SemDeckFind) window.SemDeckFind();" in out
    # landing on a hit goes to its slide and selects the item, so you can
    # see what you are about to change
    assert "if(cur!==h.f.si){cur=h.f.si;refresh();}" in out
    # an empty match must never loop forever
    assert "if(!m[0].length) re.lastIndex++;" in out
    # a table contributes one writable field per cell. The closure writes
    # only that cell, and the hit says exactly where it came from.
    fields = out[out.index("function fields(){"):
                 out.index("function rx(){")]
    assert "if(a.k==='table'){" in fields
    assert "tableNormalise(a);" in fields
    assert "a.rows.forEach(function(row,r){" in fields
    assert "row.forEach(function(_,c){" in fields
    assert "+(r+1)+', column '+(c+1)" in fields
    assert "set:function(v){a.rows[r][c]=v;}" in fields


def test_tables_are_a_real_item_kind(out):
    """A table is rows of plain strings plus a handful of switches, not
    HTML, because rows-of-strings is the shape every export already knows
    how to walk and a table you can only fill by typing HTML is not usable.

    The header row is a flag rather than a separate field, so turning it on
    or off moves no data. Column widths live in a.cols and are dragged, not
    typed. The rules use a.sw, the same page-relative stroke currency every
    other item uses, because a fixed 1px hairline vanishes on an A0 poster
    and is a fence at 10% zoom.
    """
    assert 'data-tool="table"' in out
    assert "function drawTable(layer,s,a,i,editing,place){" in out
    assert "function tableNormalise(a){" in out
    # and where: under or beside a picked cell, the end without one
    assert "function tableGrow(a,what,by,at){" in out
    assert "function startTableEdit(layer,s,a,idx,td,ri,ci){" in out
    assert "function startColDrag(layer,s,a,idx,at,ev0){" in out
    # Tab along, Enter down -- the two moves that make a table usable
    # without reaching for the mouse between every cell
    assert "if(e.key==='Tab'){e.preventDefault();" in out
    # rules scale with the page like every other stroke
    assert "host.style.setProperty('--tbl-sw',strokePx(a,layer)" in out
    # it reaches every output: thumbnails, and a REAL pptx table
    assert "var bt=miniBox(d,a,'is-tbl');" in out
    assert "function tableShape(item, id, page) {" in out
    assert "} else if (item.t === 'table') {" in out


def test_page_furniture_is_deck_level_not_an_item(out):
    """A watermark, a header and a footer are one piece of content repeated
    on every page, like slide numbers. They live on `pres`, are painted
    after the annots, and so are not items you can select, drag or delete by
    accident.

    There is one painter, called by renderSlide for the canvas and by
    buildPrintRoot for PDF / standalone HTML; a second copy would let an
    export and the screen drift apart.
    """
    assert "function paintFurniture(slideEl,idx){" in out
    assert out.count("paintFurniture(slideEl,") >= 2
    assert "function furnText(txt,idx){" in out
    # sized in percent of page height, resolved to px. Left as a CSS
    # percentage it resolved against the parent's font size instead, so a
    # 12% watermark came out under 2px and was invisible (found live)
    assert "if(!ph) ph=slideEl.getBoundingClientRect().height||720;" in out
    assert "wm.style.fontSize=px(w.size,12);" in out
    # behind the content, never over it
    assert "slideEl.insertBefore(wm,slideEl.firstChild);" in out
    # and it survives a save. `tokens` is in the list for the same reason:
    # a deck that has forgotten what "@accent" means renders the fallback
    # instead
    assert ("['wmark','head','foot','styles','tokens',\n"
            "     'components','cuts','guides','masters','bib','bibg',"
            "'cite','slot','scale']\n"
            "      .forEach(function(k){") in out


def test_equations_reuse_the_text_box_and_mathjax(out):
    """No new item kind: MathJax is on every page and renderSlide already
    typesets the finished slide, so a text box whose words are "$$ ... $$"
    is typeset, and moves, colours, scales, exports and animates like any
    other text box.

    What it adds is re-typesetting: the annot layer is rebuilt on every
    change, so the rendered maths would otherwise be thrown away as soon as
    anything was touched. It is gated on the slide actually carrying maths,
    because typesetting a whole layer on every mousemove of a drag would be
    a real cost for nothing.
    """
    assert 'id="dc-maths"' in out
    # the gate is one named predicate, so the question it asks can be
    # widened in one place. It is slideHasMaths because a title slide keeps
    # its LaTeX somewhere s.annots cannot see it
    assert ("if(slideHasMaths(s)){\n"
            "      if(prior) changed.forEach(function(el){typeset(el);});\n"
            "      else typeset(layer);") in out
    # there is a real editor in front of it, with a preview and symbols, so
    # you can tell whether what you typed is valid
    assert 'id="eq-dlg"' in out
    assert "var EQ_PAL=[" in out
    for grp in ("'Structures'", "'Greek'", "'Operators & relations'",
                "'Arrows & accents'", "'Ready-made'"):
        assert grp in out, grp
    # a template lands the caret in the first empty brace, or every insert
    # is followed by arrowing back through the closing one
    assert "var hole=txt.indexOf('{}');" in out
    # MathJax comes from a CDN, so on a locked-down network there is no
    # renderer at all. A blank preview would read as "your LaTeX is wrong"
    # rather than "nothing here can draw it", so the preview says what is
    # missing and when it comes back
    assert "No preview: the maths renderer did not load" in out
    # and an existing equation goes back to the editor it came from
    assert 'id="fmt-eqedit"' in out
    assert "function isMaths(a){" in out


def test_named_text_styles_and_apply_to_all_headings(out):
    """A named look a box wears rather than a pile of properties it carries.
    The box records a.style; the numbers come from pres.styles, so
    restyling every heading is one edit to one object instead of a hunt
    through every slide.

    applyStyleTo writes the properties rather than resolving them at render
    time, deliberately: every export, the pptx converter and the thumbnails
    already read a.size / a.b / a.color, and teaching all five about styles
    would be five places to get it wrong.
    """
    assert "var STYLE_DEFAULTS={" in out
    assert "var HEADING_STYLES=['title','h1','h2','h3'];" in out
    assert "function applyStyleTo(a,id){" in out
    assert "function restyleDeck(ids){" in out
    assert 'id="fmt-style-menu-tx"' in out
    # the size scale is a real scale, ~1.3x a step
    for key in ("title:", "h1:", "h2:", "h3:", "body:", "caption:"):
        assert key in out, key
    # size is what makes a heading level a level, so "apply to all
    # headings" must not flatten it, nor write it, which would pin a
    # poster's headings to the 16:9 ladder
    assert "d4.size=(deckStyles()[id]||{}).size||STYLE_DEFAULTS[id].size;" \
        not in out
    assert "          d4.label=styleDef(id).label;" \
        in out


def test_marquee_and_independent_layer_groups(out):
    """Mousedown on nothing deselects and starts a marquee, so several items
    can be selected without shift-clicking each one.

    The whole object must be in the band. The canvas outside the page can
    start it and an edge scrolls.

    A Layers group is organizational. Its members always select one at a
    time; the group row is the explicit select-all button.
    """
    assert "function startMarquee(layer,s,ev0){" in out
    assert "band.className='an-marquee';" in out
    assert "if(dx<MARQUEE_PX&&dy<MARQUEE_PX) return;" in out
    assert "} else startMarquee(layer,s,ev);" in out
    assert "if(ev.target!==stage||ev.button!==0" in out
    assert "if(q.l<l||q.r>r||q.t<t||q.b>b) return;" in out
    # the marquee press is the one press the browser would otherwise get to
    # act on, so a drag to pick three items would paint a native text
    # selection over every box it crosses. Sliced, because
    # ev0.preventDefault() appears in five other drags.
    _mq = out[out.index("function startMarquee(layer,s,ev0){"):][:1800]
    assert "ev0.preventDefault();" in _mq
    assert "if(ae&&ae.isContentEditable&&layer.contains(ae)) ae.blur();" in _mq
    # ...and a mouseup that never arrives (released outside the window)
    # must not leave the band live, growing over the whole slide
    assert "if(!ev.buttons){mu();return;}" in out
    # there was no Ctrl+A at all, so it fell through to the BROWSER's
    # Select All: the whole document blue and no object selected
    assert "else if((e.ctrlKey||e.metaKey)&&(e.key==='a'||e.key==='A')){" in out
    assert "Select everything on the slide" in out
    # ctrl joins shift as an additive modifier -- half the world reaches
    # for it first and it did nothing at all before
    assert "if((ev.shiftKey||ev.ctrlKey||ev.metaKey)&&typeof idx==='number')" \
        in out
    # no group-entry mode: a member is always itself
    assert "var inGroup=null;" in out
    assert "function groupMembers(s,idx){\n    return [idx];" in out
    assert "inGroup=a2.grp;" not in out


def test_stacking_order_acts_on_the_whole_selection(out):
    """There is no z property: order in s.annots is order on the page, so
    every one of these is an array move. Each acts on the whole selection,
    so bringing a group to the front brings every member.

    One step moves each past its own neighbour (zOrder, run in
    test_turned_boxes_and_lines.py).
    """
    assert "function zReorder(front,step){" in out
    assert "s.annots=zOrder(before,idxs,front,step);" in out
    # the selection is a set of indices, so it has to be rebuilt after
    assert "selSet=moved;selAnnot=moved[moved.length-1];" in out


def test_spotlight_zooms_one_item_during_playback(out):
    """Spotlight: during playback, an item can be shown full screen.

    A click on the slide already advances the build, and a talk runs on
    that gesture, so it cannot be overloaded. A plain click still advances;
    Alt+click spotlights, and Z spotlights whatever the pointer is over,
    which can be used from a lectern with a clicker in one hand.

    It is a FLIP: the item is cloned, placed exactly over the original, and
    then transformed to the centre, so it grows out of where it was and the
    original never moves.
    """
    assert "function spotlight(item){" in out
    assert "function spotTarget(ev){" in out
    assert "if(e.altKey){" in out
    assert "&&mode==='view'){" in out
    # never shrink something already big -- a spotlight that makes the
    # figure smaller is a bug wearing a feature's clothes
    assert "k=Math.max(1,k);" in out
    # the clone is a picture, not a control
    assert "clone.classList.remove('sel','grpsel','an-prebuild','an-ingrp');" \
        in out


def test_the_fill_panel_is_drawn_not_worded(out):
    """The fill panel is a set of drawn chips you pick by looking, not
    worded rows. "Gradient - linear" says nothing about which way it runs,
    and gradients from different directions with multiple colours could not
    be expressed at all.

    Every chip is drawn with the shape's own colours, so the preview is the
    answer rather than an illustration of one. The panel also absorbs the
    fill colour swatches, so there is one place to set a fill rather than a
    "Fill" and a "Fill colour" two groups apart.
    """
    assert "function fillSwatch(kind,opt,base){" in out
    assert "var GRAD_DIRS=[" in out
    assert "var GRAD_PRESETS=[" in out
    assert "function stopsFrom(cols){" in out
    # eight linear directions plus a radial
    # named as drawn: the first stop runs from the top at 90, as on the
    # screen
    for ang in ("[0,'Left to right']", "[90,'Top to bottom']",
                "[270,'Bottom to top']"):
        assert ang in out, ang
    assert "'From the centre'" in out
    # multi-stop ramps
    assert "['Ocean',   ['#39a9c0','#1e6f9e','#123a63'], null]" in out
    # changing a colour must not silently change the KIND of fill (item
    # 62C: it colours the SELECTED stop, and 'none' makes that stop clear)
    assert "st[i]={o:st[i].o,c:cc};" in out


def test_match_another_slides_layout(out):
    """Match other slide: make slide 7 sit exactly like slide 3, without
    duplicating the slide and replacing its contents, which would lose the
    contents already there.

    It matches by kind in reading order, and a text box's kind is its named
    style when it has one, so a Heading 1 matches a Heading 1 and not just
    any text. Nothing is added and nothing is deleted; only geometry and
    styling travel.
    """
    assert "function matchSlide(fromIdx,toIdx){" in out
    assert "function matchKey(a){" in out
    assert "if(a.k==='text') return 'text:'+(a.style||'body');" in out
    assert "var MATCH_PROPS=[" in out
    assert 'id="hm-match"' in out
    # run out of models? reuse the last, so three bullets here all take
    # the styling of the one bullet there
    assert "var m=from[Math.min(n,from.length-1)].a;" in out
    # and it says so when there was nothing to match
    assert "toast('Nothing on those slides matched');" in out


def test_arrange_is_thorough(out):
    """Arrange is thorough. Aligning to the page is the one people reach for
    and could not previously express: aligning centres a block on its own
    average, not on the page.
    """
    assert "function centreOnPage(how){" in out
    assert "function closeGaps(axis){" in out
    assert "function flipSel(axis){" in out
    assert "function turnSel(deg){" in out
    # flipping mirrors real geometry, not just position
    assert "        a.pts=flipPts(a.pts);" in out
    # match sizes takes the biggest: matching down usually crops something
    assert "if(mode==='w'||mode==='h'||mode==='both'){" in out


def test_layers_can_be_renamed(out):
    """Layers can be renamed. Twelve rows saying "Shape - box" cannot be
    navigated. Groups already work as folders with names of their own; this
    extends that to individual items. Clearing the name puts the
    kind-derived one back rather than leaving a blank row.
    """
    assert "if(a.name) return a.name;" in out
    assert 'inp.className=\'sp-rename\';' in out
    assert "if(v) a3.name=v; else delete a3.name;" in out


def test_no_group_is_a_heading_over_one_button(out):
    """No group is a heading over one or two buttons. Each tab has groups of
    at least four controls, and every tab still fits. Home has View (6) and
    Slides (5), Insert has Animate (4) and Insert (10), Design has Slide
    (4), Page furniture (4) and Type (4).

    Two of the fixes added real features rather than shuffling buttons.
    """
    # Output folded into View
    assert 'class="rbn-grp rbn-out"' not in out
    # Animate gained the two builds anyone actually wants
    assert 'id="anim-stagger"' in out and 'id="anim-together"' in out
    assert "function orderedIdx(s2){" in out
    # Home carries the deck-level system: it changes text, colours and
    # other objects, so it is not merely an insertion choice.
    assert 'class="rbn-grp rbn-type rbn-stylesys" data-tab="home"' in out
    assert 'id="dsg-styles"' in out
    assert "function scaleStyles(k){" in out
    # `scope` is an array of slide indexes, or null/omitted for the whole
    # deck: the Apply dialog restyles a chosen run of slides through the
    # same walker rather than a second one. Callers that pass no scope still
    # pass one argument.
    # `keep`: what a box said for itself, given back
    assert "function restyleAll(ids,scope,keep){" in out


def test_builds_follow_reading_order_not_array_order(out):
    """The array is the order things were drawn in, which is not a sequence:
    drawing the bottom caption first would animate it first. Builds follow
    reading order, so three boxes drawn bottom-up still build top to bottom.
    """
    assert "function orderedIdx(s2){" in out
    # arrows have no x/y of their own; they are ordered by their topmost
    # endpoint like everything else
    assert ("var ay=(p2.a.k==='arrow')?"
            "Math.min(p2.a.y1,p2.a.y2):(p2.a.y||0);") in out
    # a 4% band counts as "the same line", so a row of items reads across
    assert "return Math.abs(ay-by)>4?(ay-by):(ax-bx);" in out


def test_paste_has_three_placement_modes(out):
    """TASKS T1. One buffer, three questions about where it lands:

    ``auto`` (Ctrl+V) lands in the same place, nudged clear of anything
    already exactly there. ``place`` (Ctrl+Shift+V) uses
    the source's coordinates exactly, same slide included, and never
    cascades, so pasting into ten slides gives ten identical positions.
    ``here`` (Ctrl+Alt+V, or the right-click menu) centres the whole set
    on a point, keeping its internal arrangement.
    """
    assert "function pasteBuf(how,at,linked){" in out
    # 'place' takes neither the nudge nor the cascade
    assert "} else if(how!=='place'){" in out
    # what was copied keeps its own coordinates, however often it is pasted
    assert "while(dx<90&&pasteCovers(s,dx)) dx+=3;" in out
    assert "clipBuf=clipBuf.map(" not in out
    # 'here' moves the set, not each item, and stays on the page
    assert "function clipBox(buf){" in out
    assert "dx=pt.x-(box.l+box.r)/2;dy=pt.y-(box.t+box.b)/2;" in out
    assert "if(box.l+dx<0) dx=-box.l;" in out
    # the pointer is recorded in client coordinates on the mousemove that
    # already runs there, and converted only when a paste asks
    assert "lastCanvasXY={x:e.clientX,y:e.clientY};" in out
    assert "function pointerPct(){" in out
    # both shortcuts sit before the plain-paste branch, which matches
    # 'v' and 'V' alike and would otherwise swallow them
    vkey = "\n              &&(e.key==='v'||e.key==='V')){"
    place = out.index("&&e.shiftKey" + vkey)
    here = out.index("&&e.altKey" + vkey)
    plain = out.index("/* Not preventDefaulted: the native paste event stays the primar"
                      "y path")
    assert place < plain and here < plain


def test_paste_here_is_reachable_from_where_you_clicked(out):
    """"Paste here" needs a point, and a right-click is the only door
    that has one -- so the canvas grew a context menu, built from the
    film strip's helpers so there is one menu idiom in the file.

    The click point is frozen when the menu opens: by the time the row
    is clicked the pointer is over the menu, not the page.
    """
    assert "function openCanvasMenu(layer,s,ev,dry){" in out
    assert "var at=pctPoint(layer,ev);" in out
    assert "row('Paste here','Ctrl+Alt+V',function(){pasteBuf('here',at);}," in out
    assert "openCanvasMenu(layer,s,ev);" in out
    assert "function repeatSelection(scope){" in out
    assert "row('All other slides'" in out
    assert "row('Every slide in this section'" in out
    assert "row('A slide range'" in out
    assert "function promoteStyleFromBox(a,restamp,quiet){" in out
    assert "row('Use this look for new boxes'" in out
    # the one Apply dialog has one name everywhere, naming the type
    # ("Make every Caption box match this")
    assert "row('Make every '+typeLabel(typeKeyOf(fa),false,fa)" in out
    assert "Apply this look to other objects" not in out
    assert "row('New style based on '+styleDef(fa.style).label" in out
    # a right-click picks but never drags; otherwise the menu would open on
    # top of a move gesture this handler had already started
    assert ('if(ev.button===2\n           '
            "&&!(t.classList&&t.classList.contains('an-endpt'))){") in out
    # ... except on a bend corner, where right-click removes it
    assert "if(ev.altKey||ev.button===2){" in out


def test_editing_can_trace_objects_from_other_slides(out):
    """The View tab exposes a non-interactive cross-slide tracing layer.

    It is deliberately an outline aid rather than another editable canvas;
    faint copies make dense repeated layouts easier to compare, and Overlay
    options chooses which slides and what.
    """
    assert 'id="vw-other-slides"' in out
    assert 'id="vw-other-opts"' in out and 'id="vw-other-panel"' in out
    assert 'id="vw-other-fill"' not in out
    assert "function syncOtherSlideGhosts(){" in out
    assert "function toggleOtherSlides(){" in out
    assert "function ovlPanelOpen(){" in out
    assert "function toggleOtherSlideFills(){" not in out
    assert "className='deck-ghost-slide'" in out
    assert ".deck-ghost-layer{position:absolute;inset:0;z-index:2;" in out
    assert ".deck-ghost-slide.is-content{opacity:.14;" in out


def test_a_pasted_arrow_brings_its_corners_and_drops_dead_ties(out):
    """An arrow's bend corners and its attached endpoints are both stored
    apart from x1/y1/x2/y2, and paste moved neither.

    The corners simply stayed behind at the original's coordinates. The
    ties are worse: ``c1``/``c2`` hold an index into the slide they came
    from, so pasting onto another slide tied the arrow to whatever
    happened to sit at that number. They are re-pointed at the pasted
    copy when it is in the same set, kept when the original is still on
    this slide, and dropped otherwise.
    """
    assert "if(Array.isArray(cp.mid)) cp.mid=cp.mid.map(function(m){" in out
    assert "clipIdx.forEach(function(src,n){remap[src]=first+n;});" in out
    assert "return (clipFrom===cur&&clipDeck===pres.name)?c:null;" in out
    assert "if(t1) cp.c1=t1; else delete cp.c1;" in out


def test_every_object_copy_gets_independent_relationship_identities(out):
    """Deep-copying the object is not enough: several stored ids mean that
    two objects are the same figure, caption pair or component instance.
    Keeping any of them would make editing the original reach into its
    apparent copy.

    One two-pass helper owns those rules for clone and paste. Every figure
    receives a fresh deck-wide id; a copied caption follows that new figure
    only when both were copied, and otherwise becomes ordinary text.
    Component members retain cmp/ci but share one fresh cinst per copied
    source instance. The second pass is what makes caption-before-figure
    array order safe.
    """
    assert "function independentCopies(srcs,s,sourceMeta){" in out
    clone = out[out.index("function cloneAnnots(idxs,dx,dy,bare){"):
                out.index("function duplicateSel(bare){")]
    paste = out[out.index("function pasteBuf(how,at,linked){"):
                out.index("/* an image on the system clipboard")]
    assert "independentCopies(srcs,s,s.grpmeta)" in clone
    assert "independentCopies(clipBuf,s,clipGrpMeta)" in paste
    assert "cp.cap=figId();" in out
    assert "capMap['f'+oldCap]=cp.cap;" in out
    assert "if(freshCap) cp.capOf=freshCap;" in out
    assert "else delete cp.capOf; /* its figure was not copied */" in out
    assert "var ik='i'+(cp.cmp||'')+'|'+cp.cinst;" in out
    assert "if(instMap[ik]==null) instMap[ik]=nextCinst();" in out
    assert "cp.cinst=instMap['i'+(cp.cmp||'')+'|'+cp.cinst];" in out


def test_copying_one_group_member_pastes_one_independent_object(out):
    """Copy remembers group metadata at copy time, not by looking through
    clipFrom later, after slides may have moved or disappeared. Each paste
    rebuilds a group only when the whole group was copied. A copy of one
    member drops grp before it reaches the clipboard.

    The Objects pane's Duplicate rides the same single mapping as every
    other clone. Remapping a whole-group clone a second time after
    cloneAnnots had done it would leave an orphan grpmeta entry.
    """
    assert "var clipBuf=[],clipGrpMeta={},pendingPaste=null;" in out
    assert "clipGrpMeta={};" in out
    assert "clipGrpMeta[a.grp]=deep(s.grpmeta[a.grp]);" in out
    assert "var gk='g'+cp.grp;" in out
    assert "if(gmap[gk]==null) gmap[gk]=gnext++;" in out
    assert "if(cp.grp!=null) cp.grp=gmap['g'+cp.grp];" in out
    assert "var old=gk.slice(1),m=sourceMeta&&sourceMeta[old];" in out
    assert "s.grpmeta[gmap[gk]]=m2;" in out
    assert "&&idxs.indexOf(j)<0;})) delete a.grp;" in out
    pane_dup = out[out.index("function dupAnnots(idxs){"):
                   out.index("/* ---- panes can be dragged by the header and resized by"
                             " the corner;")]
    assert "cloneAnnots(mkWith(s,idxs),2,2)" in pane_dup
    assert "nextGrp(" not in pane_dup


def test_duplicating_clones_the_whole_selection(out):
    """``duplicateSel`` acts on the whole selection, so Ctrl+D on a
    five-item selection duplicates all five.

    A clone is an independent copy; linked instances are a separate verb.
    Groups survive as new groups: clone two members of a group of five and
    the pair still moves as one. Fully locked items are skipped, because an
    unlocked twin dropped on top of an unclickable original is a puzzle,
    not a duplicate. A position-locked item clones happily, and the copy is
    a free item.
    """
    assert "function cloneAnnots(idxs,dx,dy,bare){" in out
    assert "var made=cloneAnnots(idxs,CLONE_OFF,CLONE_OFF,bare);" in out
    # one new group id per source group, allocated before any push --
    # nextGrp reads the max off s.annots and would repeat itself
    assert "if(gmap[gk]==null) gmap[gk]=gnext++;" in out
    assert "var a=s.annots[i];return a&&!lockedAll(a);" in out
    # a stray stays a stray; a duplicate does not sail off the corner
    assert "function cloneShift(v,d){" in out
    assert "return (d>0&&n>96&&(v||0)<=96)?96:n;" in out
    # the pane's Duplicate rides the same clone rather than its own copy
    assert "var added=cloneAnnots(mkWith(s,idxs),2,2);" in out


def test_alt_drag_drags_a_clone(out):
    """TASKS T2. Alt-drag makes the copies in place and drags those, so
    the originals stay put and the rest of startMove needs to know
    nothing about it.

    Alt already meant "ignore snapping" mid-drag. In a clone drag it does
    not: Alt was pressed to say "copy", and it has to be held all the way
    -- so a clone drag would otherwise be the one drag with no guides.
    """
    assert "var clones=cloneAnnots(pick,0,0);" in out
    assert "idx=clones[k>=0?k:0];" in out
    assert "if(cloning||!ev.altKey){" in out
    # quiet: the mouseup at the end of the gesture takes the one undo
    # entry, so undo puts back the state before the clone and its move
    assert "markDirty(true);\n        renderAnnots(layer,s);" in out
    # selecting a batch cannot be a loop of selectAnnot(...,true): that
    # TOGGLES, so members sharing a group come straight back out
    assert "function selectMany(layer,idxs){" in out
    assert "selectMany(layer,clones);" in out


def test_locking_comes_in_two_strengths(out):
    """TASKS T3. One boolean meant one lock, and it was the heavy one:
    off the canvas entirely. A figure frame usually wants the other one
    -- the plot must not wander, and you still need to resize it.

    ``lockMode`` is the only reader of the raw flag, so a third mode
    would be a change in one place. Everything else asks ``pinned`` (the
    movement question) or ``lockedAll`` (the reachability one); getting
    those two the wrong way round is the bug the split exists to make
    hard. Saved decks carry ``lock:1``, which reads as the full lock.
    """
    assert "function lockMode(a){" in out
    assert "return a.lock==='pos'?'pos':'all';" in out
    assert "function lockedAll(a){return lockMode(a)==='all';}" in out
    assert "function pinned(a){return !!lockMode(a);}" in out
    # movement: both locks pin
    assert "return m&&!pinned(m)&&!stays(m);" in out
    assert ("dropTiedCaptions(s,selIdxs().filter(function(i){\n"
            "        return s.annots[i]&&!pinned(s.annots[i]);}));") in out
    assert "if(!a||a.k!=='arrow'||pinned(a)) return;" in out
    # reachability: only the full lock takes it away, and only the full
    # lock gets pointer-events:none
    assert "if(lockedAll(a)) return;" in out
    assert "el.classList.add(lm==='all'?'an-locked':'an-pinned');" in out
    assert ".deck.editing .an-pinned{cursor:default;}" in out
    # nothing reads the raw flag any more. The three writers (the
    # pane's cycle, the menu's setLockSel, and lockMode itself) are
    # the only places `.lock` appears -- these were the reader forms.
    for reader in ("a.lock||", "a.lock?", "if(a.lock)",
                   "&&!m.lock", "a.hide||a.lock"):
        assert reader not in out, reader
    # lockMode's own guard is the one surviving read of the flag
    # (`!a.lockver` is a different flag -- figure version locks)
    assert out.count("!a.lock)") == 1


def test_a_locked_object_is_not_lost_to_the_marquee(out):
    """TASKS T3. A lock means "not by accident", not "never again" -- but
    a fully locked item was reachable through the Objects pane and
    nowhere else, which is a long way round to a background frame you
    locked months ago. Alt sweeps them up; Shift and Ctrl are taken (they
    add to the selection) and Alt means nothing else on empty canvas.
    """
    assert "var takeLocked=ev0.altKey;" in out
    assert "if(lockedAll(a)&&!takeLocked) return;" in out


def test_the_lock_is_set_in_words_as_well_as_by_icon(out):
    """The pane's button cycles three states in a quarter of the row's
    width, which is the only way it fits; nobody discovers the
    position-only lock that way. The right-click menu names all three and
    marks the one the selection is in -- or none of them, when a mixed
    selection is in more than one.
    """
    assert "function setLockSel(mode){" in out
    assert "var lmNow=lms.every(function(x){return x===lms[0];})" in out
    assert "if(lmNow===o[0]) b.classList.add('on');" in out
    # the pane button: three states, and a tooltip naming the state it is
    # in as well as what the click does next
    assert "function cycleLock(i){" in out
    assert "if(m==='') a2.lock='pos';" in out
    assert "lk.innerHTML=bic(lm==='pos'?'pin':'lock');" in out
    assert "'Fully locked. Click to unlock';" in out
    # the middle state reads as a different thing, not a dimmer full lock
    assert ".sp-act.on.half{color:var(--amber);}" in out


def test_selecting_by_what_things_are(out):
    """TASKS T5. A criterion is one named question about an object,
    answered off a reference object -- key 'font', value 'georgia'.
    Keeping it a value rather than a closure is the design: find &
    replace (T6) runs the identical question over every slide while the
    selection here runs it over one, and neither owns the question.

    `type` is not re-invented. typeKeyOf / typeLabel already answer "what
    kind of thing is this" for the Apply dialog, in the deck's own
    vocabulary -- including styles you invented yourself, read live out
    of the registry.
    """
    assert "var SELECT_CRIT=[" in out
    assert "function critRead(key,a){" in out
    assert "function annotsBy(sl,key,val){" in out
    # the type row rides on the existing vocabulary rather than a second
    # copy of it
    assert "['type',function(a){return typeKeyOf(a)||null;}," in out
    assert "return 'Every '+typeLabel(v,false,a);}]," in out
    # a typeface now turns into WORDS as well as css and pptx
    assert "function fontLabel(v){" in out
    assert "FONTLAB[f.id]=f.label;});" in out
    # sizes read in the pt the Styles menu prints (the page's own)
    assert "return 'Everything at '+Math.round(sizePt(v))+' pt';}]," in out


def test_select_by_counts_what_it_will_actually_take(out):
    """The count in a row and the set the row selects come from the same
    function, so "Every Caption (4)" always selects exactly four.

    Hidden objects are out -- they are not on the page you are looking
    at. Fully locked ones are out too, the same rule the marquee follows
    (T3); position-locked ones are ordinary, as everywhere else. And a
    row that would select only the object you already have is not
    offered at all.
    """
    assert "if(!a||a.hide||lockedAll(a)) return;" in out
    assert "var hit=annotsBy(s2,c[0],v);\n      if(hit.length<2) return;" \
        in out
    assert "out.push({key:c[0],val:v,n:hit.length,idxs:hit," in out
    # selecting a batch reuses T2's selectMany, which does not toggle
    assert "selectMany(stage.querySelector('.annot-layer'),hit);" in out


def test_select_by_has_two_doors_and_neither_costs_ribbon_width(out):
    """The canvas menu lists the rows inline: it is already a menu, and
    burying them a level deeper would cost a click for nothing. The Arrange
    menu has one row that opens the same list: that menu is shown for every
    kind of item, and the ribbon has no width for a button of its own. That
    row is Match's, with every other "everything like this one" verb, and
    Arrange only lines things up.
    """
    assert "function openSelectByMenu(anchor,ev){" in out
    assert "['s:by','Select all like this']]" not in out
    # named for what it selects, and where
    assert "row('Select objects like this on this slide','Select objects " \
        "of the same kind, style or colour'," in out
    assert "'objects',function(){openSelectByMenu(btn);});" in out
    assert ("?'select on the board':isLogbook()?'select on this page'\n"
            "            :'select on this slide');") in out
    # a long menu scrolls vertically and never horizontally; it is three
    # word columns at about the same width
    assert (".canvas-menu{display:grid;grid-template-columns:repeat(3,"
            "minmax(0,1fr));" in out)
    assert "overflow-y:auto;overflow-x:hidden;}" in out
    for label in ("Bring to front", "Bring forward", "Send backward",
                  "Send to back"):
        assert f"row('{label}'" in out
    assert "'2 objects':1,'arrange':1,'link':1" in out
    assert "function arrangeMenuSync(){" in out
    assert "var hide=many&&(n<(three?3:2));" in out
    assert "if(b.hidden!==hide) b.hidden=hide;" in out


def test_find_and_replace_has_a_formatting_half(out):
    """TASKS T6. Text replace answers "every 'SST' becomes 'sea surface
    temperature'"; this answers "every 18pt Georgia heading becomes 20pt
    Inter". Same verb, different material, so they share one popover
    rather than growing a second door somewhere else.

    Find reuses T5's criteria table rather than duplicating it, and is
    seeded by example off the selected object -- describing a look in
    the abstract is a form nobody fills in correctly.
    """
    assert 'id="find-m-text"' in out and 'id="find-m-fmt"' in out
    assert 'id="find-fmt"' in out
    # the text half hides by attribute, so no CSS had to be restructured
    assert '<div class="find-row" data-fmode="text">' in out
    assert "$$('#find-pop [data-fmode]').forEach(function(el){" in out
    # the criteria come from T5's table, not a second copy
    assert "SELECT_CRIT.forEach(function(c,n){" in out
    assert "function critsMatch(a,crit){" in out
    # ...and an empty criteria set matches nothing on purpose
    assert "if(!a||!crit||!crit.length) return false;" in out
    # the non-modal half follows real canvas selection changes, including
    # deselection, through the same showFmt convergence point.
    show = out[out.index("function showFmt(){"):
               out.index("function syncRibbonGroups(){")]
    assert show.index("window.SemDeckFindSync()") < show.index("if(!a){")
    # Slide navigation has several paths that deliberately skip showFmt,
    # so renderSlide carries the same guarded synchronization seam.
    render = out[out.index("function renderSlide(buildOnly)"):
                 out.index("/* ---------- free annotations:")]
    assert (render.index("syncInspectorPanes();") <
            render.index("window.SemDeckFindSync()"))
    assert "window.SemDeckFindSync=fmtSync;" in out
    # showFmt also runs on hover previews and continuous resize. Remembering
    # the actual object keeps those rerenders from wiping checked rows, and
    # still notices replacement at the same slide/index.
    assert "var fmtPanel=$('#find-fmt'),mode='text',fmtBuiltFor=null;" in out
    assert "?((s2.annots||[])[selAnnot]||null):null;" in out
    assert "fmtBuiltFor=ref;" in out
    assert "if(mode!=='fmt') return;" in out
    assert "if(fmtRef()===fmtBuiltFor) return;" in out
    # Tidy's duplicate fixer bypasses both selection entry points and
    # explicitly converges. Blank editors do not remove an object on blur,
    # so there is no second index-remapping deletion path.
    tidy = out[out.index("function tidyRow(f){"):
                   out.index("function renderTidyPane(){")]
    assert tidy.index("paintSel(l);") < tidy.index("showFmt();")
    assert "Empty text box removed" not in out


def test_a_formatting_sweep_is_not_the_selection_rule(out):
    """The two look alike and must not be merged. annotsBy answers "what
    can I select", so it leaves hidden objects out -- you cannot select
    what is not on the page. A sweep is a different question: ``hide``
    means "hidden while EDITING, still shown when presenting", so an
    object skipped by the sweep would keep the old typeface through the
    whole talk. Fully locked objects stay out of both: a lock is an
    explicit "not this one".
    """
    assert "function sweep(crit,scope){" in out
    assert "if(!a||lockedAll(a)) return;\n          if(critsMatch(a,crit))" \
        in out
    # the selection rule still drops hidden items
    assert "if(!a||a.hide||lockedAll(a)) return;" in out


def test_a_formatting_sweep_says_what_it_will_do_first(out):
    """A deck-wide rewrite that just happens is a deck-wide rewrite you
    cannot check. The count is live, the button will not fire without
    both something to match and something to change, and a field that
    means nothing for what was matched is not written at all -- a `size`
    on a shape would be a junk key every export then has to ignore.
    """
    # ("on 3 slides"; "on 3 pages" in a logbook)
    assert "+' on '+ns+' '+spWord()+(ns===1?'':'s')" in out
    assert "go.disabled=!hitn.length||!edits().length;" in out
    assert "if(c.kinds.indexOf(h.a.k)<0) return;" in out
    assert "var FMT_CHANGES=[" in out
    # one markDirty for the whole sweep, so one undo takes it back
    assert "markDirty();refresh();\n        toast('Changed '+n+' object'" \
        in out


def test_an_equal_gap_snap_shows_both_gaps_and_the_measurement(out):
    """TASKS T7. Snapping to neighbouring edges and centres was already
    here, and so was equal-gap detection -- but only half of it showed.
    The comment over gapCands promised to "mark both" and the code kept
    a gap as a bare NUMBER, so the pair it was measured between was
    already lost by the time anything got drawn. One amber bar on its
    own only ever said "something snapped".

    A gap now travels with the two neighbours it was measured between,
    both gaps are marked -- the one being made solid, the one it matched
    faint, because that one is evidence rather than an instruction --
    and each carries the distance in the millimetres the rulers speak.
    A percentage means nothing to anyone laying out an A0 poster.
    """
    assert "if(g>0.2) gaps.push({g:g," in out
    assert "best={d:d1,gap:g,from:r,side:'after',src:gp};" in out
    assert "function gapMm(v,horiz){" in out
    assert "return (mm<10?Math.round(mm*10)/10:Math.round(mm))+' mm';" in out
    # both marks are pushed, and the reference one is flagged
    assert "if(gx.src) gapMarks.push({horiz:true,at:gx.src.at," in out
    assert "if(gy.src) gapMarks.push({horiz:false,at:gy.src.at," in out
    assert "el.className='snapgap'+(m.ref?' snapgap-ref':'');" in out
    assert ".snapgap.snapgap-ref{background:#f0a84826;border-style:dashed;" \
        in out


def test_the_gap_badge_reuses_the_readout_style_that_was_never_wired(out):
    """.dragtag was styled for exactly this kind of live readout --
    mono, small, dark pill -- and then nothing in deck.js ever used it.
    The badge is that style, finally connected to something, rather than
    a second one that would drift away from it.
    """
    assert "lab.className='dragtag snapgap-lab'" in out
    assert ".snapgap-lab{transform:translate(-50%,-50%);" in out
    # cleared with the bars at the end of the gesture, not left behind.
    # This asserts clearSnapGuides, the end-of-gesture cleanup, not
    # drawGapMarks's own wipe at the top of a redraw, which is a different
    # function and would not fail if the real cleanup regressed.
    assert ("$$('.snapline,.snapgap,.snapgap-lab',layer)\n"
            "      .forEach(function(n){n.remove();});") in out
    # ...and the marks are dropped on every mousemove, beside sx/sy,
    # rather than only on the branch that fills them: Alt suppresses
    # snapping by skipping that branch, and a frozen bar would be
    # redrawn at stale coordinates for the rest of the drag
    assert ("var sx=null,sy=null;") in out


def test_matching_a_layout_copies_the_pattern_not_the_look(out):
    """TASKS T8. A third question, which none of its three neighbours
    answers: Match slide copies a whole slide's arrangement item for
    item, Match object copies one object's properties, Arrangements
    apply a saved slide's shape.

    This copies the pattern -- the axis a group runs along, the edge or
    centre its members agree on, the median of its gaps, and where the
    run starts. Nothing about size or colour travels, and the counts
    need not match, which is what lets "these three" be laid out like
    "those four".
    """
    assert "function readPattern(layer,s,idxs){" in out
    assert "function applyPattern(layer,s,idxs,pat){" in out
    # the axis is whichever way the reference actually runs
    assert "var horiz=patSpread(cx)>=patSpread(cy);" in out
    # the alignment rule is whichever edge they disagree about least
    assert "var align=(sn<=sm&&sn<=sf)?'near':((sf<=sm)?'far':'mid');" in out
    # the median gap: one odd gap in a row of five is a mistake being
    # copied, not a rhythm
    assert "var gap=gaps[Math.floor(gaps.length/2)];" in out
    # the cross-axis position is not copied -- it is recomputed from
    # where the targets already are, by the reference's rule
    assert "function patCross(rs,pat){" in out


def test_a_layout_match_moves_by_deltas_and_respects_pins(out):
    """An auto-sized text box and an aspect-fitted figure frame both
    answer annotRectPct with their rendered rect, which is not a.x/a.y.
    Moving by the difference is the only arithmetic that is right for
    every kind -- the same reason snapping works on the bounding box.

    shiftAnnot is that move, factored out of nudgeSel: a line has no
    x/y, it is two endpoints plus any corners dragged into it, and every
    caller that wrote the box version by hand had to remember that.
    """
    assert "function shiftAnnot(a,dx,dy){" in out
    assert "shiftAnnot(x.a,pat.horiz?da:dc,pat.horiz?dc:da);" in out
    # nudgeSel now goes through the same one
    assert ("idxs.forEach(function(i){shiftAnnot(s.annots[i],dx,dy);});"
            in out)
    # a pinned object is not moved by this either
    assert "      return b&&!pinned(b)&&!lineHeld(s,b);}))" in out


def test_a_slide_wide_object_is_not_part_of_every_row(out):
    """The reference group is the run the object you clicked belongs to.
    "Shares its band" alone would let the empty cell frame a new slide
    starts with, which spans most of the page, join every row on the slide
    and drag the run's start 92px left of where the row visibly begins.

    A member has to overlap generously across the run, and sit beside it
    rather than over it along the run. A background rectangle fails the
    second test, which is the one that matters.
    """
    assert "function bandMates(layer,s,idx,horiz){" in out
    assert "if(!(ext>0&&ov>=ext*0.5)) return;" in out
    assert "if(al>alen*0.5) return;" in out
    assert "var row=bandMates(layer,s,idx,true);" in out
    # armed and reported through the existing match bar, not a new one
    assert "if(dir==='layout'&&idxs.length<2){" in out
    # named for what it does, on Match and Arrange
    assert "row('Arrange these like a group you click','Then click a " \
        "group to copy its positions and spacing'" in out


def test_tidy_up_reports_before_it_rearranges(out):
    """TASKS T9. A third question in the same pane shell: preflight asks
    whether this page survives a printer, standardise asks whether the
    deck agrees with itself, this asks whether the page is sloppy --
    everything individually fine and collectively looking like nobody
    was paying attention.

    Report first is the whole feature. Nothing moves until a button is
    pressed, and each button moves one finding's worth of things. A
    cleanup that rearranged the page the moment you asked it to look is
    a cleanup nobody dares run twice.
    """
    assert 'id="tidypane"' in out and 'id="tidypane-list"' in out
    assert "function tidyFindings(){" in out
    assert "function showTidyPane(){" in out
    assert 'id="dsg-tidy"' in out
    tidy = out[out.index('id="dsg-tidy"'):]
    tidy = tidy[:tidy.index("</button>")]
    assert '<svg class="bic"' in tidy and "Tidy page" in tidy
    assert "if(open) open.addEventListener('click',showTidyPane);" in out
    assert "['o:tidyup','Tidy up this page" not in out
    # every fix is attached to its own row's button
    assert "act.addEventListener('click',function(){\n      var n=f.fix()" \
        in out
    # it joins the panes that share the corner and the remembered geometry;
    # every pane is wired from PANE_IDS, the one list
    assert ("  PANE_IDS.forEach(function(id){"
            "wirePane(document.getElementById(id));});") in out


def test_the_tidy_tolerances_are_named_and_argued(out):
    """The tolerances are the design. Below near an edge is already
    aligned as far as anyone can see and "fixing" it is noise; above
    apart it is a decision rather than a slip, and reporting it would be
    second-guessing the layout. Between them is the band where someone
    meant to line things up and missed, which is the whole population
    this feature is for.
    """
    assert "var TIDY_NEAR=0.12, TIDY_APART=1.6;" in out
    assert "var TIDY_GAP_REL=0.28;" in out
    assert "return sp>TIDY_NEAR&&sp<=TIDY_APART;" in out
    # one physical near-miss shows up on left/centre/right at once when
    # the widths match -- report it once, on the tightest edge
    assert "if(seen[sig]&&seen[sig].sp<=sp) return;" in out
    # a pinned object is not moved by anything else, so it is not
    # offered here either -- that would be a button that lies
    assert "      if(pinned(a)) return;\n      var r=annotRectPct(layer,s,i);" \
        in out


def test_tidy_finds_three_kinds_of_sloppy(out):
    """Near-misalignment, gaps that wobble, and the same object pasted
    twice. Geometry alone cannot identify a duplicate -- two equal-sized
    swatches side by side are a design, not a mistake -- so the content
    has to agree too.

    Spacing evenly keeps the outer two where they are: distributing
    between them is what "even" means, and moving the ends would slide
    the whole run somewhere nobody asked for.
    """
    assert "function tidySig(a){" in out
    assert "if(tidySig(A.a)!==tidySig(B.a)) continue;" in out
    assert "head:'Two copies of '+annotLabel(A.a)," in out
    assert "var inner=rs2.slice(1,-1);" in out
    assert "var g=(hi-lo-span)/(inner.length+1);" in out
    # a negative gap means they overlap -- that is not a spacing problem
    assert "if(gaps.some(function(g){return g<0;})) return;" in out


def test_per_object_history_is_derived_from_the_undo_stack(out):
    """The history is derived, not recorded. undoStack holds a full snapshot
    of the deck at every step, so an object's past is those snapshots read
    through the object's identity. There is no second log to keep in step,
    nothing to forget to record, and no way for the timeline to claim
    something Ctrl+Z would disagree with. It costs nothing until the pane
    is opened.
    """
    assert "function objHistory(oid){" in out
    assert "var snaps=undoStack.slice(-OH_DEPTH).concat([histState()]);" \
        in out
    # consecutive identical states collapse: an edit elsewhere on the
    # slide is not a state of this object
    assert "if(out.length&&out[out.length-1].sig===sig) return;" in out
    # and the walk is bounded, because each entry is a whole deck
    assert "var OH_DEPTH=24;" in out


def test_restoring_a_past_state_is_an_edit_not_a_rewind(out):
    """The second half of the design note, and the half the task asked
    to have settled: how per-object undo interacts with the global undo
    stack. It does not interact with it at all.

    Restoring writes the old state onto the object as it stands now and
    takes one ordinary undo entry. Nothing is popped off the global
    stack, so the conflict the task worried about cannot arise -- the
    two mechanisms never touch the same data. Ctrl+Z afterwards undoes
    the restore itself.
    """
    assert "function ohRestore(past){" in out
    assert "s.annots[at]=deep(past);" in out
    assert "markDirty();" in out
    # identity and stacking order both survive the restore: the array
    # position is the z-order, so a restore must not send it to the front
    assert "var keep=s.annots[at].oid;" in out
    assert "s.annots[at].oid=keep;" in out


def test_object_identity_is_lazy_and_self_healing(out):
    """An index is not identity: an insert or a delete shifts everything
    after it. Objects carry an oid, minted by ensureOids on first sight
    rather than at the dozen places an annot can be born -- one funnel,
    idempotent, called from renderAnnots which every slide render passes
    through.

    It re-mints a duplicate, which is what a copied annot arrives with,
    instead of asking every copy site to remember to strip one.
    """
    assert "function ensureOids(s){" in out
    assert "if(!a.oid||seen[a.oid]) a.oid=mintOid();" in out
    assert "function renderAnnots(layer,s,incremental){" in out
    assert ("ensureOids(s);") in out
    # a schematic, not a render: rendering a historical state would mean
    # running renderAnnots against a slide that does not exist
    assert "function ohThumb(a){" in out
    assert "function ohChanges(prev,now){" in out
    assert "if(!prev) return 'created';" in out


def test_object_inspectors_follow_the_live_selection(out):
    """An open inspector is a live view, not a snapshot taken when it was
    opened. History follows selection and edits; provenance follows
    selection. Closed panes keep the potentially expensive work
    demand-driven.
    """
    assert 'id="objhist-rerun"' in out
    assert "syncInspectorPanes(true);" in out
    assert "function syncInspectorPanes(force){" in out
    assert "if(histOpen&&a) ensureOids(s);" in out
    assert "if(provOpen) renderProvPane();" in out
    assert "if(!force&&sig===inspectorSig) return;" in out
    # Deselecting is not deletion, and must not inherit the last subject.
    assert "ohOid=a?a.oid:null;" in out
    assert "Select an object to see its recent history." in out
    # Both inspectors use the primary selection, including for groups;
    # neither guesses that the last expanded group member was clicked.
    assert out.count("typeof selAnnot==='number'&&(s") >= 2
    # Slide changes bypass showFmt, so renderSlide owns that invalidation.
    assert "renderNotesPane(); /* ...and the notes, which are per slide */\n" in out
    # the Images pane follows the slide too
    assert "      var ip=$('#imgpane'); if(ip&&!ip.hidden) renderImgPane();}" in out
    assert "    /* Slide navigation clears the selection" in out
    # An edit changes the history's live 'now' state without a selection
    # event, so markDirty has its own open-pane refresh.
    assert "if(!quiet&&ohp&&!ohp.hidden) renderObjHist();" in out
    # Opening one subject inspector closes the other; exclusivity belongs
    # to the overlay owner, not a per-feature list
    assert "paneShow('objhist');" in out


def test_a_ribbon_of_your_own(out):
    """Customising the ribbon.

    What is customisable: individual controls, within the group they
    already live in, never between tabs. A tab is a promise about where
    things are (the tools for the thing you just clicked are in one named
    place you can go back to), and a layout that could break that promise
    would make every other piece of guidance wrong.

    Where it is remembered: an unscoped key. Every other preference here is
    +SCOPE (per project, per notebook bundle), but a ribbon layout is a
    fact about the person, and one deck should not know where you keep
    Bold. The same argument makes matchPick session-local.
    """
    assert "var RIBBON_KEY='jv-ribbon';        /* Not +SCOPE — see above */" \
        in out
    assert "function applyRibbonPrefs(){" in out
    assert "function openRibbonCustomise(){" in out
    # right-click the ribbon: where every application of this shape puts
    # it, and it costs the row no width -- which matters most here
    assert "bar.addEventListener('contextmenu',function(e){" in out
    # the picker shows the tab you are looking at; the applier walks all
    assert "function ribbonGroupsHere(){" in out
    assert "ribbonGroupsHere().forEach(function(g){" in out
    assert "ribbonGroups().forEach(function(g){" in out


def test_hiding_a_ribbon_button_composes_with_showFmt(out):
    """`hidden` is owned by showFmt and FMT_KINDS, which turn controls on
    and off by KIND. A customiser writing the same attribute would fight
    it on every click and whoever wrote last would win.

    .rbn-hid is display:none, so the two compose -- a control appears
    when its kind allows it and you have not put it away -- and it costs
    the fit ladder nothing, because display:none takes no width. Hiding
    genuinely buys room rather than only looking like it.
    """
    assert "#edit-tools .rbn-hid{display:none!important;}" in out
    assert "el.classList.toggle('rbn-hid',hid.indexOf(el.id)>=0);" in out
    # the invariants hold by construction: nothing changes a label, and
    # the row is re-fitted after every change
    assert "if(typeof fitEditRibbon==='function') fitEditRibbon();" in out
    # applied once, from the tail, never mid-file. Asserted as an order
    # rather than as adjacent lines: initReuseDoors sits between them, and
    # belongs in the boot sequence for the same reason (it walks the deck's
    # markup).
    # First editor entry performs this boot. Wiring must still precede
    # layout restoration, which must still precede per-button preferences.
    # The steps are EDITOR_TOOLS, run in order at idle or on first entry
    # (initEditorTools, editorToolsIdle)
    _boot = out.split("var EDITOR_TOOLS=[", 1)[1].split("}];", 1)[0]
    assert _boot.index("initRibbonLayoutDoor();") < _boot.index("applyRibbonLayout(")
    assert _boot.index("initReuseDoors();") < _boot.index("applyRibbonLayout(")
    assert _boot.index("applyRibbonLayout(") < _boot.index("applyRibbonPrefs();")


def test_each_ribbon_group_is_keyed_by_its_own_name(out):
    """Matching the first `rbn-*` class found `rbn-grp` on every group, so
    all of them would answer to one id and a single group's saved order
    would be applied to the whole ribbon. The generic classes are excluded,
    and groups with no distinguishing class of their own fall back to their
    visible label, which is unique across the row.
    """
    # `rbn-lay` is in the list because it is worn by every group a layout
    # generates; leaving it out would make all of them answer to one id
    assert "var RBN_GENERIC={'rbn-grp':1,'rbn-fixed':1," in out
    assert "'rbn-lab':1," in out and "'rbn-lay':1};" in out
    assert "if(!hit&&c.indexOf('rbn-')===0&&!RBN_GENERIC[c]) hit=c;});" in out
    # an unknown id in a saved list is skipped, so a control added by a
    # later version keeps its place instead of vanishing
    assert "if(byId[id]) row.appendChild(byId[id]);});" in out


def test_inline_maths_survives_a_rebuild_of_the_layer(out):
    """LaTeX in deck text boxes is typeset by MathJax, with inlineMath
    ['$','$'] configured in mathjax.html. The re-typeset gate in
    renderAnnots must ask whether the box contains maths, not whether it is
    an equation, or a hand-typed $\\alpha$ inside an ordinary sentence
    would typeset once and be thrown away by every rebuild of the annot
    layer (every drag, edit and selection change).

    There are two predicates, because they are two questions: isMaths gates
    the equation editor (the whole box is one formula); hasMaths gates the
    typeset (there is maths in here somewhere).
    """
    assert "function hasMaths(a){" in out
    assert ("if(slideHasMaths(s)){\n"
            "      if(prior) changed.forEach(function(el){typeset(el);});\n"
            "      else typeset(layer);") in out
    # kept cheap: renderAnnots runs on every mousemove of a drag, so the
    # no-maths case must cost two indexOfs and no regex
    assert ("if(!src||(src.indexOf('$')<0&&src.indexOf('\\\\')<0)) "
            "return false;") in out
    assert "return hasMathsStr((t.indexOf('$')>=0)?t:h);" in out
    # a lone $ in prose must not drag the layer through MathJax; the one
    # rule, texFind, says what is a formula
    assert "    return texFind(src).length>0;" in out
    # a title slide keeps its words outside s.annots, so the whole-slide
    # question has to ask about those too or every rebuild eats them
    assert "function slideHasMaths(s){" in out
    assert ("return s.layout==='title'\n"
            "      &&(hasMathsStr(s.title||'')||hasMathsStr(s.sub||''));") \
        in out
    # ...and isMaths keeps its own, stricter question
    assert "show('#fmt-eqedit',isMaths(a)&&isNum);" in out


def test_maths_typesets_the_moment_you_click_away(out):
    """Committing a text box writes into the element in place, so
    renderAnnots, which carries the gate, never runs. The commit therefore
    typesets the box itself, or maths typed into a box would stay raw "$x$"
    until something else rebuilt the layer.

    While the box is being edited the maths is deliberately left raw under
    the caret; the typeset belongs at the commit. That requires the raw
    source to be what is under the caret: with MathJax having replaced the
    text node with its own markup, opening a typeset box for editing would
    put the caret among rendered glyphs, and the commit would read those
    back as the new source.
    """
    assert "?hasMathsStr((idx==='t'?(s2&&s2.title):(s2&&s2.sub))||'')\n" \
        "         :hasMaths(a2)) typeset(layer);" in out
    # The guard must not be gated on `!rich`, on the premise that a rich
    # box "never carries maths": the annot call site passes
    # !a.md, so rich is TRUE for every text box that is not markdown,
    # the equation editor's own box included. Titles pass no rich
    # argument, which is why only they were ever protected.
    #
    # So the question is asked of what the box holds, not of a flag,
    # and a rich box gets its stored markup back through the sanitiser
    # rather than only its plain string.
    assert "function restoreSource(){" in out
    # a linked note's words are the note's: the note opens, and the box is
    # not typed in at all
    assert ("if(typeof jnEditsNote==='function'&&jnEditsNote(idx)) return;\n"
            "      restoreSource();") in out
    assert "if(el.classList.contains('an-md')){" in out
    # and a box holding a figure or citation token opens as tokens
    assert "if(!el.querySelector('mjx-container')&&!hasTok) return;" in out
    assert "var h=getHtml&&getHtml();" in out
    assert "if(h){el.innerHTML=sanitizeRich(h).html;tfxRuns(el);}" in out
    assert "if(raw) el.textContent=raw;" in out
    # and the seventh argument that carries a box's own markup in (the
    # eighth is its paragraphs, drawn again markers and all)
    assert ("function editableText(layer,el,getVal,setVal,idx,rich,getHtml,"
            "getParas){") in out
    assert "el.innerHTML='';parasDraw(el,getParas());" in out
    # (a logbook's column draws its own things over the words again)
    assert "if(el._redress) el._redress();" in out
    # the editor's accessors point at the current page; the closures are
    # what make paging cost the in-place editor nothing
    assert "i,!a.md,function(){return textPage(a,_pi).h;}," in out
    assert "function(){return parasOf(a,_pi);});" in out
    # the OLD gate is gone: leaving it would silently re-break this
    assert "||(!rich&&el.querySelector('mjx-container')))){" not in out


def test_a_token_is_a_reference_not_a_copy(out):
    """A style set says what a heading looks like; tokens say what the deck
    is made of. They differ in one way.

    applyStyleTo bakes: it writes size, weight and colour onto every box
    wearing a style, because five renderers read a.size. The cost is that
    changing a definition later means re-stamping, and anything that
    drifted is overwritten or left behind. A token is a reference: the item
    stores '@accent', the value lives in one place, and changing it changes
    everything wearing it because none of them held a copy to go stale.
    """
    assert "var TOKENS_DEFAULT={" in out
    assert "function tokVal(v){" in out
    assert "function tokRef(v){" in out
    # the colour's name, without a shade after a ~
    assert "if(typeof v!=='string'||v.charAt(0)!=='@') return '';" in out
    assert "return i>0?v.slice(1,i):v.slice(1);" in out
    # the resolver is an identity for anything that is not a reference,
    # which is what makes it safe to thread through a renderer this size
    assert "    var k=tokRef(v);\n    if(!k) return v;" in out
    # threaded at the points where a stored colour becomes a rendered one.
    # A stroke's colour is resolved in one place for every renderer
    assert "    return (c&&tokVal(c))||defaultLine(a,s);" in out
    # as solid as its background's opacity says
    assert ("if(a.fillc) return k===1?tokVal(a.fillc)"
            ":colFade(tokVal(a.fillc),k);") in out
    assert "if(a.color) host.style.color=tokVal(a.color);" in out
    # Title and ordinary text are separate renderer branches. Both are
    # paint boundaries, so neither may hand an '@accent' string to CSS.
    assert "if(p.color) d.style.color=tokVal(p.color);" in out
    assert "if(a.color) d2.style.color=tokVal(a.color);" in out


def test_tokens_resolve_in_previews_gradients_and_every_full_slide(out):
    """Every way of looking at the deck must ask the same reference
    resolver, including the film strip, object history and style specimens,
    not just the large editable canvas.

    Gradient resolution returns a copy: an export may resolve ``@accent``
    for a consumer, but must never bake that colour back into the source
    model, or the cascade is gone after the first export.
    """
    assert "function tokenGradient(g,col){" in out
    assert "var out=deep(g),fallback=tokVal(col)||'#39a9c0';" in out
    assert "cp.c=tokVal(st.c)||fallback;" in out
    assert "var st=tokenGradient(g,col).stops.map(function(s2){" in out
    assert "var g=tokenGradient(a.grad,col);" in out

    mini = out[out.index("function miniText("):
               out.index("function syncStripBtn(){",
                         out.index("function miniText("))]
    assert "t.style.color=tokVal(a.color);" in mini
    assert "t.style.background=tokVal(a.bgc);" in mini
    assert "p.setAttribute('stroke',strokeCol(a,s));" in mini

    history = out[out.index("function ohThumb(a){"):
                  out.index("var ohOid=null")]
    assert "d.style.color=tokVal(a.color);" in history
    assert "d.style.background=tokVal(a.bgc);" in history
    assert "d.style.background=cssFill(a,col);" in history

    # Style definitions can themselves retain a token reference. Every
    # specimen menu paints through tokVal instead of displaying nothing.
    assert out.count("style.color=tokVal(") >= 8

    attach = out[out.index("function attachAnnots(slideEl,s){"):
                 out.index("function flushTextEdits(){")]
    assert attach.index("slideContext(slideEl,s);") < attach.index(
        "renderAnnots(layer,s);")
    # The full-slide seam covers the stage, playback, presenter/notes
    # previews, PDF and standalone HTML. Guide rendering does not own it.
    # slideContext is that seam (the tokens and the page's lighting)
    assert out.count("slideContext(slideEl,s);") == 1
    assert "if(mode==='edit') renderTokenSwatches();" in out


def test_shared_colours_have_a_permanent_home_door(out):
    """A setting for the whole deck cannot require selecting an object
    merely to reveal its contextual Arrange menu. Its button stays on Home
    with the rest of the presentation-wide style system.
    """
    assert 'id="dsg-tokens"' in out
    tokens = out[out.index('id="dsg-tokens"'):]
    tokens = tokens[:tokens.index("</button>")]
    assert '<svg class="bic"' in tokens and "Theme colours" in tokens
    # the tooltip names the five colours the rows are
    assert "page, words, headings, boxes, lines" in tokens
    assert "var b=$('#dsg-tokens');" in out
    assert "openTokenPicker(this);" in out
    assert "['k:tokens','This deck" not in out
    assert "Theme colours" in out


def test_the_deck_registry_survives_a_save(out):
    """A deck that has forgotten what "@accent" means renders the
    built-in fallback instead -- the quiet save-and-reopen failure the
    normPres keep-list exists to prevent, and which has bitten this repo
    six times. Both sides carry it, and the schema-parity test has a
    sentinel for it.
    """
    assert ("['wmark','head','foot','styles','tokens',\n"
            "     'components','cuts','guides','masters','bib','bibg',"
            "'cite','slot','scale']\n"
            "      .forEach(function(k){") in out
    # undo reaches it too: a token change repaints every item that
    # references it, so it is an edit like any other
    assert "tokens:(pres.tokens&&Object.keys(pres.tokens).length)" in out
    # pageBg is not in the list: the page colour rides in tokens
    assert ("['wmark','head','foot','styles','tokens','components','cuts',\n"
            "     'guides','masters','layouts','page','cropMarks','live',") in out


def test_corner_and_gap_need_no_per_item_reference(out):
    """There is one radius and one gap for the deck, so they go onto the
    slide as CSS custom properties and every shape picks them up without
    storing anything. The literal in the stylesheet is the fallback for
    anything drawn outside a slide -- a thumbnail, a menu chip.
    """
    assert "slideEl.style.setProperty('--tk-rad',t.rad+'px');" in out
    assert "border-radius:var(--tk-rad,4px);" in out
    attach = out[out.index("function attachAnnots(slideEl,s){"):
                 out.index("function flushTextEdits(){")]
    # through slideContext, which also lights the page for itself
    assert "slideContext(slideEl,s);" in attach
    # the spacing token is the deck's rhythm, not a constant repeated in
    # three arrange verbs
    assert "?((bb.r-bb.l-sum)/(items.length-1)):tokens().gap;" in out
    assert "var GAP=tokens().gap/2;" in out


def test_the_token_swatches_are_wired_where_they_are_built(out):
    """The boot-time sweep takes one snapshot of $$('#et-fmt .sw...'),
    so a chip built afterwards is a swatch that looks right and does
    nothing. That is exactly what these did until a browser said so.
    """
    assert "function renderTokenSwatches(){" in out
    assert "if(isFill) applyFillColor('@'+k); else applyTextColor('@'+k);" \
        in out
    assert "b.setAttribute('data-c','@'+k);" in out


def test_shrink_to_fit_never_rewrites_the_size_you_chose(out):
    """What box does a text box overflow? It has none. `a.h` is not a text
    property: the renderer never reads it for one, sameSize excludes text
    from height, and APPLY_PROPS says a ticked Height on a heading would be
    a control that does nothing. Text auto-heights from its words.

    So the fit target is a separate, opt-in field: `a.fh`, the height you
    are asking the words to live within. It is not the box's height. The
    box still grows, which keeps the overflow visible instead of clipped.

    Shrinking is a render-time multiplier, never a rewrite of a.size:
    writing the size would bake it, fight the style system on the next
    Re-apply, and lose the original the moment the words got shorter.
    """
    assert "function fitTexts(layer,s,editing,kept){" in out
    assert "if(!a||a.k!=='text'||!a.fh) return;" in out
    assert "el.style.setProperty('--an-fit',k.toFixed(3));" in out
    # the talk's text multiplier and the per-type multiplier are in the same
    # calc, for the same reason: they scale what a.size asked for and none
    # writes it
    assert "* var(--an-fit,1) * var(--talk-text,1) * var(" in out
    # two passes, not a loop: wrapping is not linear in font size
    assert "var got2=el.scrollHeight||0;" in out
    # and a floor, because text shrunk past legibility is a different
    # problem being hidden rather than a fit
    assert "var FIT_MIN=0.62;" in out
    assert "var k=Math.max(FIT_MIN,want/got);" in out


def test_a_box_that_cannot_fit_is_not_labelled(out):
    """Past the floor the shrinking stops, and nothing marks the box. A
    dashed outline and "does not fit" label would fire on boxes that fit,
    worst on an imported .pptx, and an overrun is plain to see without
    them.
    """
    assert "an-overflowing" not in out
    assert 'content:"does not fit"' not in out
    # the toggle takes the height from what the box is now, which is the
    # only version of this anybody can predict. Paragraph's AutoFit row and
    # the right-click menu share paraApply('f:...')
    body = out.split("if(v.indexOf('f:')===0){")[1].split("return;\n    }")[0]
    assert "a.fh=rr?Math.round((rr.b-rr.t+0.5)*100)/100:12;" in body
    assert "function toggleFit(i){" not in out


def test_the_fit_pass_runs_at_the_text_commit_too(out):
    """Committing a text box writes into the element in place and never
    rebuilds the layer, so the fit pass must run at the commit too, or a box
    just filled past its fit height would be measured before the words
    arrived. The same applies to the typeset.
    """
    # asserted as an order, not as adjacent lines: the build pieces are put
    # back on between them, because nothing else re-renders this layer
    # after a commit. What matters is that the typeset and the re-fit both
    # happen, in that order.
    assert ":hasMaths(a2)) typeset(layer);" in out
    assert out.index(":hasMaths(a2)) typeset(layer);") < \
        out.index("fitTexts(layer,s2,true);")
    assert "fitTexts(layer,s2,true);" in out


def test_a_component_stores_the_look_and_never_the_content(out):
    """Which properties are the component and which are the instance?

    MATCH_PROPS is already "the geometry + look that travel; content never
    does", which is a component's contract. So the definition stores
    exactly MATCH_PROPS, and the per-instance overrides (text, image, which
    card a frame shows) are the fields MATCH_PROPS has always refused to
    copy.
    """
    assert "function cmpDefine(name,idxs,link,opts){" in out
    assert "var CMP_SKIP={anch:1,x:1,y:1,w:1,h:1,x1:1,y1:1,x2:1,y2:1,mid:1};" \
        in out
    # and the effects a look has gained since, each copied only while its
    # switch is on
    assert ("  var CMP_LOOK=MATCH_PROPS.filter(function(p){return !CMP_SKIP[p];})"
            "\n    .concat(['shadow','pfx','flipH','flipV']);") in out
    assert "      var it={k:a.k,props:cmpLookOf(a)};" in out
    # geometry is relative to the component's own box, so an instance can
    # be placed anywhere
    assert "it.rel={x:(x.r.l-bb.l)/W,y:(x.r.t-bb.t)/H," in out
    assert "function cmpPlaceOne(a,it,ox,oy,W,H){" in out


def test_an_instance_is_identified_by_three_fields(out):
    """cmp (which component), ci (which member) and cinst (which
    instance) -- three rather than one because all three questions get
    asked: is this a component, what should this member look like, and
    which copies move together.
    """
    assert "a.cmp=id;a.ci=n;a.cinst=inst;" in out
    assert "function cmpInstances(id){" in out
    assert "if(!a||a.cmp!==id||!a.cinst) return;" in out


def test_pushing_updates_every_other_instance_in_the_deck(out):
    """Updating is a re-stamp, and it is deliberate that local edits to
    an instance are lost by it. That is staying linked; a component
    whose instances quietly diverge is a component in name only. The
    escape hatch is Detach, one menu row away.

    The origin is the instance's own top-left corner, so an instance you
    dragged somewhere stays where you dragged it.
    """
    assert "function cmpPush(id,si,inst,quiet){" in out
    assert "function cmpSyncAll(id,skipSi,skipInst,quiet){" in out
    assert "function cmpDetach(si,inst){" in out
    assert "ox=Math.min(ox,a.k==='arrow'?Math.min(a.x1,a.x2):(a.x||0));" in out
    # a definition that gained or lost members takes its instances with
    # it: an instance quietly keeping an old member is not an instance
    assert "sl.annots.push(na);" in out
    assert "if(at>=0) sl.annots.splice(at,1);" in out
    # An earlier instance can splice a removed member and shift every
    # later index on the same slide. Each turn therefore resolves its
    # instance from the live array instead of cmpInstances' old idxs.
    sync = out[out.index("function cmpSyncAll(id,skipSi,skipInst,quiet){"):
               out.index("function cmpDetach(si,inst){")]
    assert "g.idxs.map" not in sync
    assert "(sl.annots||[]).forEach(function(a,i){" in sync
    assert "if(a&&a.cmp===id&&a.cinst===g.inst)" in sync


def test_the_component_library_is_deck_level_and_survives(out):
    """Losing it would leave every instance carrying a cmp id pointing at
    nothing: they would still draw, and would silently stop being linked.
    So it rides in normPres, the undo snapshot, the Python rebuild and
    DECK-FORMAT.md.
    """
    assert ("['wmark','head','foot','styles','tokens',\n"
            "     'components','cuts','guides','masters','bib','bibg',"
            "'cite','slot','scale']\n"
            "      .forEach(function(k){") in out
    assert "components:(pres.components&&Object.keys(pres.components).length)" \
        in out


def test_anchoring_is_resolved_at_render_and_never_baked(out):
    """Relative sizing is the whole coordinate system: everything is percent
    of the page, which is why one deck renders at 16:9 and on an A0 poster
    with no stored number changing.

    The two percentages are of different things, so the relationship
    between items does not survive a change of page shape. One anchor per
    item fixes the cases people hit. One anchor is deliberate: an anchor
    per axis is what a constraint solver grows out of.

    The stored numbers keep meaning "this far from my anchor"; the anchor
    is resolved at render. Rewriting x/y would bake the current page into
    the model, which is exactly what a reflow must not do.
    """
    assert "var ANCHORS={" in out
    assert "function anchorPos(a,w,h){" in out
    assert "function anchorSet(a,x,y,w,h){" in out
    # an identity for an item with no anchor -- which is every item in
    # every deck to date
    assert "if(!an||!ANCHORS[an]) return {x:a.x||0,y:a.y||0};" in out
    assert "if(!an||!ANCHORS[an]){a.x=x;a.y=y;return;}" in out
    # setting one must not MOVE the item
    assert "function setAnchor(i,an){" in out
    assert "anchorSet(a,absX,absY,w,h);" in out


def test_an_anchored_item_is_placed_from_what_it_measured(out):
    """The items that most want anchoring are exactly the ones whose
    size is not stored: an auto-height text box, an aspect-fitted figure
    frame, a box shrink-to-fit has just scaled. With a.h undefined the
    naive maths put their TOP at the bottom edge and pushed them off the
    page -- worse than not anchoring at all.

    So anchored items are placed twice: once from the stored numbers,
    and again from what they actually measured. Only the element is
    corrected; the model keeps saying "this far from my corner".
    """
    assert "function anchorFix(layer,s){" in out
    assert "var p=anchorPos(a,er.width/lr.width*100,er.height/lr.height*100);" \
        in out
    assert "el.style.left=p.x+'%';el.style.top=p.y+'%';" in out
    # before the arrows (an attached endpoint is derived from where its
    # target sits) and after the fit pass (which changes heights)
    assert "if(_anchorFixWanted) anchorFix(layer,s);\n    _arrows.forEach(" \
        in out
    # the alt text pass sits between them; it moves nothing
    assert out.index("fitTexts(layer,s,editing,kept);") < \
        out.index("/* ...and after the fit pass, which can change a box's height */")


def test_resize_keeps_anchored_items_in_page_coordinates(out):
    """An anchor changes what stored x/y mean, so resize must not treat them
    as a top-left point: the first mousemove would teleport a pinned item
    before changing its size. The gesture snapshots, snaps and preserves the
    opposite corner entirely in page space, then uses the anchor inverse
    once per move.

    Figure fitting and tied-caption following are part of the same gesture.
    Both must resolve their page positions too, or an anchored image jumps
    before the drag and a BR figure's stored negative delta sends its
    caption in the opposite direction.
    """
    resize = out[out.index("function startResize(layer,s,idx,ev0,corner){"):
                 out.index("function capFollowResize(")]
    assert "var origin=anchorPos(a,ow,oh),ox=origin.x,oy=origin.y;" in resize
    assert "var nx=ox,ny=oy,nw=ow,nh=oh;" in resize
    assert "bestSnap(targets.xs,[east?nx+nw:nx]" in resize
    assert "bestSnap(targets.ys,[south?ny+nh:ny]" in resize
    assert "anchorSet(a,nx,ny,nw,nh);" in resize
    assert "var live=anchorPos(a,nw,nh);" in resize
    assert "el.style.left=(a.x||0)" not in resize
    # resize does not silently fit a picture before obeying its switch
    assert "anchorSet(a,f.x,f.y,f.w,f.h);" not in resize
    # The asynchronous render-time fit uses the same page-space origin;
    # otherwise it can undo a correct resize a frame after mouseup.
    assert "var aw=a.w||34,ah=a.h||30,ap=anchorPos(a,aw,ah);" in out
    assert "return {x:ap.x+(fw-w2)/2/lw*100," in out
    caption = out[out.index("function capFollowResize("):
                  out.index("function startRotate(")]
    assert "var f0=anchorPos(figO,w0,figO.h)" in caption
    assert "anchorSet(capA,c0.x+(f1.x-f0.x),c0.y,cw,capO.h);" in caption


def test_stored_rect_fallback_resolves_an_anchor(out):
    """Snap targets and off-screen PowerPoint arrow attachments share
    annotRectPct's stored-box fallback. Returning raw anchor offsets made
    both consumers see a bottom-right object near the top-left.
    """
    rect = out[out.index("function annotRectPct(layer,s,i){"):
               out.index("function snapTargets(layer,s,skip){")]
    assert "var ap=anchorPos(a,a.w,a.h);" in rect
    assert "return {l:ap.x,r:ap.x+a.w,t:ap.y,b:ap.y+a.h};" in rect


def test_everything_that_moves_an_item_goes_through_one_inverse(out):
    """A drag, a nudge, an arrange and a snap all think in PAGE
    coordinates and must not have to know about anchors -- and a
    page-space delta is not a delta on the stored number, because moving
    right decreases "distance from the right edge". Going out to page
    coordinates and back is the only version that cannot get a sign
    wrong.
    """
    assert "      var ap=anchorPos(a,a.w,a.h);\n      anchorSet(a,ap.x+dx," \
        in out
    assert "anchorSet(m,op.x+dx,op.y+dy,o.w,o.h);" in out
    # by the move, onto the object's own corner (a turned box's outline has
    # another one)
    assert "    anchorSet(x.a,b.l+dx,b.t+dy,b.w,b.h);" in out


def test_a_caption_is_tied_to_its_figure_not_grouped_with_it(out):
    """A caption is linked to its figure, not grouped with it. Grouping makes
    several things move together, but it is the wrong model:

    * a group is symmetric and this relationship is not: the caption
      belongs to the figure, not the other way round;
    * matchKey / typeKeyOf bucket by kind for Match slide and the Apply
      dialog, and a caption must stay a caption there;
    * figures are numbered, so "the caption of figure N" has to be a
      question with an answer.

    So it is a tie: `capOf` on the caption, `cap` on the figure. There are
    two fields because both directions get asked, and neither should mean
    walking the slide.
    """
    assert "function figId(){" in out
    assert "function capOfFig(s,a){" in out
    assert "function figOfCap(s,a){" in out
    assert "function tieCaption(figIdx,capIdx){" in out
    assert "function untieCaption(i){" in out
    # one definition of what a figure is, so numbering and tying cannot
    # disagree about what counts
    assert "function isFigure(a){" in out
    assert "return a.k==='cell'&&partOf(a)==='figure';" in out


def test_the_caption_follows_through_the_one_mover(out):
    """The hook is in shiftAnnot, the single translate helper T8
    factored out, so every mover gets it for nothing: nudge, layout
    match, tidy-up, arrange. The drag path assigns absolutely from a
    snapshot rather than going through it, so it carries the same hook
    with its own snapshot -- or the caption would creep on every
    mousemove.
    """
    assert "if(a.cap&&!_capMoving){" in out
    assert "try{shiftAnnot(s2.annots[ci],dx,dy);}finally{_capMoving=0;}" in out
    assert "if(m.cap&&capOrig[i]){" in out
    assert "capOrig[i]={a:s.annots[ci],o:deep(s.annots[ci])};" in out


def test_a_caption_is_never_moved_twice(out):
    """Found in the browser: nudging a figure and its caption together
    moved the caption 53px for a 26px figure -- once as a member of the
    selection, and again by its figure's tie. startMove already guarded
    this by skipping captions already in `movers`; anything else that
    moves a set has to do the same, and doing it in one named place is
    what stops the next mover getting it wrong.
    """
    assert "function dropTiedCaptions(s,idxs){" in out
    assert "var idxs=dropTiedCaptions(s,selIdxs().filter(" in out
    assert "dropTiedCaptions(s,idxs.filter(function(i){" in out
    assert ("if(ci>=0&&movers.indexOf(ci)<0"
            "&&!pinned(s.annots[ci]))") in out


def test_the_caption_takes_the_figures_width_and_only_that(out):
    """Width is the one dimension a caption shares with its figure -- a
    caption wider or narrower than the thing it describes is the
    commonest way a figure block stops looking deliberate. Height is
    not: a caption's height is its words.

    Taken at the END of the gesture, so one commit and no reflowing the
    words sixty times a second.
    """
    assert "function capFollowResize(capA,capO,figO,fig){" in out
    assert "var cw=capO.w?capO.w*(w1/w0):capO.w;" in out
    assert "if(capO.w) capA.w=cw;" in out
    # resized alone or with others selected, by the same two calls
    assert "var cap0=capHold(layer,s,idx);" in out
    assert "return capHold(layer,s,i,st.idxs);" in out
    assert "capFollowResize(h.a,h.o,h.fig,s.annots[h.i]);" in out


def test_a_figure_number_is_never_stored(out):
    """A figure number is never stored.

    Stamping "Figure 7" into a caption's words is wrong everywhere, and
    silently, as soon as slide 9 is dragged above slide 4. So nothing here
    writes a number into any text: a caption says {fig}, a sentence says
    {fig:id}, and both are resolved at render, the way furnText resolves {n}
    and {N} for the header and footer.

    Deleting a figure renumbers the rest on the next repaint for free,
    because there is no number to go and update.
    """
    assert "function figNumbers(){" in out
    assert "function figSubst(txt,a,map,html){" in out
    # read off the page being shown, and never stored. A references box
    # draws the bibliography instead, so the ordinary path is the second
    # arm of the same expression
    assert "          :(a.bib?bibBoxText(a,editing):figSubst(_pg.t,a,_figMap));" in out
    # a reference to a figure that has gone says so, rather than rendering
    # a wrong number. The misses are said apart: a caption whose figure was
    # deleted or hidden, and a figure that is there but has no numbered
    # caption, which has no number to give
    assert "if(id) return figShown(id)?'[figure has no numbered caption]'" \
        in out
    assert "        :'[missing figure]';" in out
    assert "return key?'[figure not shown]':'[not a caption]';" in out
    # only changed captions need the map; share one lazy walk.
    assert "    var _figMap=null;" in out
    assert ("        if(!_figMap&&String(a.text||a.html||'').indexOf('{fig')>=0)\n"
            "          _figMap=figNumbers();") in out


def test_figure_numbers_read_the_same_order_as_builds(out):
    """The array is the order things were drawn in, which is nobody's
    idea of a sequence: draw the bottom caption first and it would
    animate first and be Figure 1. orderedIdx already solved that for
    build steps, so it is hoisted out of the animation pane it was
    written in and both use it -- two sweeps that agreed today would not
    agree forever.
    """
    # at top level now, not nested inside the animation IIFE
    assert "  function orderedIdx(s2){" in out
    assert "      orderedIdx(sl).forEach(function(i){" in out
    assert 'assert' not in out or True
    # a figure is one thing, defined once, so numbering and tying cannot
    # disagree about what counts
    assert "if(!isFigure(a)||a.hide) return;" in out


def test_the_tokens_can_be_inserted_as_well_as_typed(out):
    """Nobody guesses a syntax, and anyone who has learned it should not
    have to hunt for a menu. Both doors.
    """
    assert "function numberCaption(i){" in out
    # Figure or Table, by what the caption is tied to
    assert "a.text=word+t;" in out
    # a reference is \autoref{label} (the label is minted when the figure
    # has none); an old {fig:id} still reads its number. The caption row's
    # Refer and the right-click row both open Insert reference, which mints
    # the label and puts the token in
    assert "function refCaption(" not in out
    assert "refDlgOpen($('#fmt-capref'),{only:'figtab',idx:i,at:at});" in out
    assert "    var name=refMint(t);" in out
    assert r"    var tok='\\'+cmd+'\x7b'+name+'\x7d';" in out
    # the caret is noted as Refer is pressed, with the words before it
    assert "    refDlgNote();refAt=refCaret;refCaret=null;" in out
    # editing a box shows what is STORED: a caret inside a substituted
    # number would be a caret in text that does not exist
    assert "var showTx=(editing&&document.activeElement" in out


def test_a_frame_can_say_where_it_came_from(out):
    """The deck already holds what is needed to say where a figure came
    from: the frame names a card by anchor, chains.py computes the lineage
    at parse time, the trace view draws it, and the deck keeps a saved copy
    of every placed card. The provenance pane is the way from a frame on a
    slide to any of it.
    """
    assert 'id="provpane"' in out and 'id="provpane-list"' in out
    assert "function provOf(a){" in out
    assert "function renderProvPane(){" in out
    assert "function showProvPane(){" in out
    # the lineage comes from the chains the parser already computed
    assert "var group=p.it?lineageForItem(p.it.ns):null;" in out
    # and the trace door is the existing one, not a second drawing
    assert "if(window.SemTrace&&pr[0]) window.SemTrace.open(pr[0],pr[1]);" \
        in out
    # every pane is wired from PANE_IDS, the one list
    assert ("  PANE_IDS.forEach(function(id){"
            "wirePane(document.getElementById(id));});") in out


def test_staleness_is_answered_honestly_or_not_at_all(out):
    """There is no timestamp anywhere in this format -- not on a card,
    not on an embedded snapshot -- so "the notebook output is newer"
    cannot be answered by comparing dates, and inventing a date at save
    time would only record when the DECK was saved.

    What can be answered exactly is whether the live card and the deck's
    saved copy still say the same thing, which is the question that
    actually matters. Where the notebook is not open there is nothing to
    compare against, and it says so rather than guessing.
    """
    assert "function provState(p){" in out
    assert "if(!p.live) return 'nolive';" in out
    # the same thing, whatever MathJax recorded about when it typeset it:
    # the page typesets as it is read, so the order the equations were set
    # in, which MathJax writes into its markup, follows your scrolling and
    # is not a change to the figure
    assert "return sameCardHtml(a,b)?'same':'stale';" in out
    # compared in the shape the save path captures, not one rendering
    # against another -- and cloneBody falls back to the deck's own copy
    # when the notebook is shut, which would make everything look in step
    assert "function liveCardHtml(ref){" in out
    assert "if(!cardEl(ref)) return '';" in out


def test_updating_one_figure_leaves_its_geometry_alone(out):
    """Position, crop and size live on the annotation, and updating a
    figure does not touch the annotation, so they survive by construction
    rather than by being copied back and forth.

    The renderer never executes notebook code: the notebook is re-run by
    the user, and this takes what it wrote.
    """
    assert "function resyncFigure(a,ref){" in out
    # the capture is in embedCapture, which resyncFigure and the
    # place-a-figure path share: one snapshot format, and one place that
    # remembers to persist it
    assert "embStore(normRef(ref)||ref,e);" in out
    assert "    if(!embedCapture(p.ref,p.live)) return 0;" in out
    # the same record shape the save path writes -- one snapshot format
    assert "var cc=live.hasCode?cloneCode(ref):null;" in out
    assert "if(cc) e.code=cc.outerHTML;" in out


def test_a_picture_keeps_its_original_out_of_the_draft(out):
    """Crop is non-destructive: a.crop is a view transform in inset
    percentages over the whole picture. The shrink must be too: a pasted
    screenshot must not be re-encoded down with the original thrown away,
    or a crop into one corner exports at the resolution of the shrunken
    copy.

    Image payloads live inside `pres`, and markDirty stringifies `pres`
    into localStorage on every edit, which is why the original is kept
    elsewhere. Embedded card snapshots already live in IndexedDB; images do
    the same.
    """
    assert "var IMG_VIEW_EDGE=1600;" in out
    assert "function keepOriginal(a,dataUrl){" in out
    assert "function originalOf(a){" in out
    assert "function okeyNew(){" in out
    # one funnel: three doors insert a picture, and putting the original
    # aside in each of them is three chances to forget
    assert "function placeImage(src,ar,link,full,ask){" in out
    assert "if(full&&full!==src) keepOriginal(img,full);" in out
    # only when it really is bigger
    assert "if(payload!==fr.result) keepOriginal(na,fr.result);" in out


def test_the_export_gets_the_original_and_the_canvas_does_not(out):
    """A 6000px PNG drawn at 30% of a slide costs real time on every repaint
    for detail no screen can show. The exports are the consumers that want
    the full bytes, and they are already asynchronous for MathJax, so
    waiting on IndexedDB costs them nothing extra.

    afterTypeset is where the swap happens, so every path that turns a
    print root into a file must go through afterTypeset. printDeck must not
    go straight to window.print() after a fixed delay, or the PDF prints the
    display copies.
    """
    assert "function useOriginals(root){" in out
    assert "if(im.getAttribute('src')===o.src) im.src=full;});" in out
    assert "try{return useOriginals(root).then(go);}catch(e){}" in out
    # best-effort throughout: with no IndexedDB the picture still works,
    # it just has no original to fall back on -- which is what happened
    # to every image before this existed
    assert "}).catch(function(){return a.src||null;});" in out
    # ...and the PDF really does go through it now
    assert ("afterTypeset(root,function(){\n"
            "      hohPaint(root);\n"
            "      try{window.print();}catch(e){}") in out
    # a flip book's frames are pictures too -- the fourth door, and the
    # only one this was not asked about
    assert ("if(a.k==='flip'&&Array.isArray(a.frames)) "
            "a.frames.forEach(swap);") in out


def test_a_refreshed_picture_refreshes_its_original_too(out):
    """refreshLinkedImages must update a.okey along with a.src. Otherwise
    a.okey keeps naming the bytes of the file as first inserted, and every
    export that swaps originals in puts the old picture on the page, which
    is worse than a stale one.
    """
    assert "return shrinkDataUrl(src).then(function(small){" in out
    assert "return {full:src,small:small};});" in out
    assert "if(r.full&&r.full!==src) keepOriginal(e.a,r.full);" in out
    # a picture that no longer needs an original loses the stale key
    assert "else if(was) delete e.a.okey;" in out
    # Undo brings the picture before back, with the key of its original
    assert "idbDel(was)" not in out


def test_the_powerpoint_export_embeds_the_original(out):
    """A .pptx leaves this machine and is re-scaled by whoever opens it,
    so it is one of the two consumers that most wants the full bytes --
    and it was embedding a.src, the shrunk display copy.

    JunoPptx.build is synchronous and pptxItems with it, so the
    IndexedDB lookup happens once before the build and is handed down as
    a plain map rather than being awaited inside them.
    """
    assert "function pptxOriginals(){" in out
    # (fetched before the loss check too, which must see the same bytes)
    # after every code box has run
    assert ("return cbRunAllForExport().then(asNow(function(){return "
            "pptxOriginals();}))") in out
    # on paper: a logbook on Auto is white in the .pptx
    assert ("          if(go) return onPaper(function(){"
            "return pptxBuildAndSave(orig);});") in out
    assert "function pptxBuildAndSave(orig){" in out
    # One lookup, so no branch can forget it
    assert "function pptxSrc(note,src){" in out
    assert "return (note&&note.orig&&note.orig[src])||src;" in out
    # (crop/cropShape are in the same push; the src half is what this line
    # is for)
    # the bytes a slide shows, picSrc's
    assert "rot:a.rot,op:a.op,src:pptxSrc(note,pSrc)," in out
    assert "rot:a.rot,op:a.op,src:pptxSrc(note,fsrc)," in out


def test_a_flip_books_frames_keep_their_originals(out):
    """placeImage was factored out precisely because "putting the
    original aside in each door is three chances to forget". The flip
    book is the fourth door, and it forgot. A frame is not an
    annotation, so it carries its own okey and useOriginals walks
    frames.
    """
    assert "var small=shrinkImage(probe,rd.result);" in out
    assert "if(rd.result&&rd.result!==small)" in out
    assert "keepOriginal(got[i],rd.result);" in out


def test_the_figure_lint_is_honest_about_what_it_can_read(out):
    """The figure lint reads only what metadata allows, and that is narrow.

    A raster figure is a wall: a PNG of a matplotlib plot carries no font
    name, no point size and no margin. An SVG figure can be read, because
    its text nodes carry font-family and font-size as attributes. The one
    thing true of every figure is how big it is on the page. That is a fact
    about the deck, not metadata about the figure, and it is what makes a
    deck look careless.
    """
    assert "function figLint(){" in out
    assert "function figBoxes(){" in out
    assert "function figFonts(a){" in out
    # attributes, not computed style: these are detached clones and a
    # detached node has no computed font
    assert "var fam=t.getAttribute('font-family')" in out
    assert "var svg=body.querySelector&&body.querySelector('svg');" in out
    # the deck-wide question, in the pane that already asks it
    assert "function appendFigLint(list){" in out
    assert "menuHead(list,'figures across the '" in out


def test_the_typeface_finding_has_no_fix_button(out):
    """Fixing it means re-running the notebook with one rcParams. A
    button here would be a lie, so the finding carries none and says
    why -- and figRow simply does not draw one when there is no action.
    """
    assert "list:fams[fk[fk.length-1]],\n        act:null});" in out
    assert "if(f.act&&f.fix){" in out
    assert "+'notebook (matplotlib: rcParams).'," in out
    # ...and it says how many figures could even be asked
    assert "+read+' SVG figure'" in out


def test_size_and_zoom_findings_do_carry_fixes(out):
    """Both are facts about the DECK rather than about the notebook, so
    both are fixable from here. Scale keeps each figure's aspect by
    scaling h with w; zoom moves the odd ones onto the majority value.
    """
    assert "var FIG_SCALE_TOL=0.25;" in out
    assert "if(p.a.h) p.a.h=p.a.h*k;" in out
    assert "if(+z===1) delete p.a.ts; else p.a.ts=+z;});" in out


def test_a_fully_locked_object_cannot_be_deleted(out):
    """Lock fully takes an item off the canvas altogether: no clicking, no
    dragging, no typing. Delete must respect that. duplicateSel, the arrange
    verbs, the align sweep and the PowerPoint export all filter on
    lockedAll, and deleteSel must not splice every selected index.

    Both documented ways to hold a fully locked item in a selection lead to
    it: Alt+marquee sweeps up fully locked items too, and the Objects pane
    is the way back for an item you cannot click. Selecting one there to
    unlock it and pressing Delete meaning the other three must not delete
    the locked one too.

    One locked item alone refuses and says why; one locked plus one loose
    deletes the loose one and toasts "1 fully locked item kept".
    """
    assert "var kept=idxs.filter(function(i){" in out
    assert "return !lockedAll((s.annots||[])[i]);});" in out
    assert "var held=idxs.length-kept.length;" in out
    # refusing silently would read as "Delete is broken"
    assert "toast(held===1?'That item is fully locked" in out
    assert "if(held) toast(held+' fully locked item'" in out
    # and it is the KEPT list that gets spliced, not the original
    assert "kept.sort(function(x,y){return y-x;}).forEach(function(i){" in out


def test_the_panes_duplicate_keeps_the_whole_batch_selected(out):
    """Ctrl+D leaves every copy selected, and the Objects pane must do the
    same: selecting only the last copy would mean re-selecting the others
    before the copies could be moved anywhere.
    """
    pane_dup = out[out.index("function dupAnnots(idxs){"):]
    pane_dup = pane_dup[:pane_dup.index("renderSelPane();")]
    assert "selectMany(l,added);" in pane_dup
    assert "selectAnnot(l,added[added.length-1]);" not in pane_dup


def test_the_furniture_prompts_name_every_token_they_accept(out):
    """{sn}, {sN} and {sec} must be documented where they are needed. The
    Header and Footer prompts are where anyone is standing when they need
    them, so they name every token they accept, not four of them.
    """
    # every token is named in the prompts' shared "?", and the codes are
    # under the field of both
    assert "+'{n} this page, {N} the number of pages\\n{sn} / {sN} the page and '" \
        in out
    assert "+'page count within the section\\n{sec} the section\\u2019s name\\n\\n'" \
        in out
    assert out.count(",FURN_HELP);") == 2
    # ...and the ribbon tooltips, which are the other place you read before
    # clicking. The two tooltips word them alike, and name the date.
    assert out.count("{sn}/{sN} within the section,") == 2
    assert out.count("{name}, {date}, {n}/{N} page of total,") == 2


def test_the_figure_reference_list_can_actually_appear(out):
    """The list is built from figures that already have a `cap`, and `cap`
    is minted by figNumbers(), so figNumbers must run before the guard, not
    inside `if(figs.length)`. Otherwise, on a deck where nothing has been
    tied or numbered, no figure has a cap, the list is empty, the guard
    fails, figNumbers never runs, and the section can never appear.
    """
    menu = out[out.index("function openCanvasMenu(layer,s,ev,dry){"):]
    menu = menu[:menu.index("function deleteSel(){")]
    # the project's index answers whether anything is numbered (it reads
    # every file and mints nothing), and only a figure with a number counts.
    # One row then opens Insert reference, which lists every figure and
    # table of the project, not the first eight
    assert "var anyFig=refIndex().list.some(function(t){" in menu
    # and a listing (a code box with a numbered caption)
    assert ("return (t.kind==='figure'||t.kind==='table'||t.kind==='listing')"
            "&&t.n;});") in menu
    assert "figs.slice(0,8).forEach" not in menu
    assert "refDlgOpen(null,{only:'figtab',idx:capSel[0]});" in menu
    assert ".menu-scroll{max-height:210px;overflow-y:auto;" in out


def test_a_caption_is_something_you_add_not_only_something_you_tie(out):
    """A caption can be added, not only tied. The tie works between two
    objects that already exist, and only when exactly two are selected (one
    figure and one text box) from the canvas right-click. There must also
    be an answer to "caption this", which is one command on the picture in
    every other tool.
    """
    assert "function addCaption(i){" in out
    # at the figure's own width and position, measured not guessed
    assert "var r=l?annotRectPct(l,s2,i):null;" in out
    assert "      text:capWord(f)+' {fig}. '};" in out
    # in the Caption style, so Save as Caption style reaches the next
    # caption too
    assert "    applyStyleTo(nc,'caption');" in out
    assert "tieCaption(i,ci);" in out
    # a door on the canvas and one on the ribbon, and the ribbon one is
    # the same button in two states -- the #fmt-revert pattern
    assert "row('Add a caption','',function(){addCaption(capSel[0]);}," in out
    assert 'id="fmt-caption"' in out
    # the second state removes the caption; untying is the right-click
    # menu's
    assert "cb.innerHTML=hasCap?(bic('exit')+' Remove caption')" in out
    assert ":(bic('caption')+' Caption');" in out
    assert "show('#fmt-caption',figSel);" in out


def test_deleting_a_figure_unties_its_caption(out):
    """Deleting a figure unties its caption, which otherwise would be left
    claiming to belong to something that is not there. The caption stays.
    """
    assert "var untied=0,fmapDel=null;" in out
    assert "delete c.capOf;" in out
    assert "if(ci<0||kept.indexOf(ci)>=0) return;" in out
    # and it keeps the number the caption was showing: {fig} means "the
    # figure I am tied to", so once that figure is gone the token has
    # nothing left to say and would render where a number had been
    assert "fmapDel=fmapDel||figNumbers();" in out
    assert r"c.text=String(c.text||'').replace(/\{fig\}/g,nDel);" in out
    assert "+' detached. The text is still there');" in out


def test_the_caption_rows_carry_icons_like_their_neighbours(out):
    """Every caption row carries an icon, like its neighbours in the menu.
    """
    assert "'It moves and resizes with the figure','link');" in out
    assert "+'when slides move',\n" \
        "            'numbers');" in out
    assert "            null,'unlink');" in out
    # one row for every figure of the project (its words name the figure or
    # table)
    assert "+'caption; the reference keeps up as the figure or table moves',\n" \
        "              'locate');" in out


def test_inserting_a_figure_token_keeps_the_rich_runs(out):
    """Inserting a figure token must not `delete a.html`, the rich-text
    store, which would throw away every bold word and every colour in the
    box. a.html is rendered through figSubst exactly as a.text is, so the
    token can simply go in.
    """
    assert "function richPrefix(html,txt){" in out
    assert "function richSuffix(html,txt){" in out
    assert "if(a.html) a.html=richPrefix(a.html,word);" in out
    # a reference put at the end of a box goes in through Insert reference
    # (refInsertTok), keeping the runs the same way
    assert "if(a.html) a.html=richSuffix(a.html,add);" in out
    # inside the first element, not before it
    assert "return m?(s.slice(0,m[0].length)+txt+s.slice(m[0].length))" in out


def test_a_component_keeps_the_caption_tie(out):
    """cap/capOf are not in MATCH_PROPS and must not be, because they are
    deck-wide ids, not a look. A component made from a figure and its
    caption must still keep the tie.

    The definition records "member 3 is the caption of member 1"; each
    placement mints the pair fresh, because an id in a definition would
    give every instance the same one.
    """
    assert "if(fn!=null&&fn!==n) items[n].capOfIdx=fn;" in out
    assert "if(it.capOfIdx==null) return;" in out
    assert "if(!fa.cap) fa.cap=figId();" in out
    assert "ca.capOf=caps[it.capOfIdx];" in out
    # ...and the definition still does not carry the ids themselves
    assert "'cap'" not in out[out.index("var MATCH_PROPS=["):
                              out.index("var MATCH_PROPS=[") + 400]
    # "Push this look" re-derives the tie. cmpPush rebuilds def.items from
    # scratch, so it must carry the tie over, or the first push deletes it
    # and every instance placed afterwards renders '[not a caption]'.
    push = out.split("  function cmpPush(id,si,inst,quiet){")[1]
    push = push.split("    return cmpSyncAll(id,si,inst,quiet);")[0]
    assert "capOfIdx" in push, "cmpPush drops the figure-caption tie"
    assert "      if(fn!=null&&fn!==n&&def.items[n]) def.items[n].capOfIdx=fn;" in push


def test_the_figure_lint_reads_the_sizes_it_collects_and_knows_trims(out):
    """figFonts returns {fams, sizes}, and the lint must read `.sizes` to
    flag mismatched fonts and sizes. The deck also holds per-figure trim
    insets of its own, which need no metadata at all.
    """
    assert "var fams={},sizeSets={},read=0;" in out
    assert "var key=f.sizes.slice().sort().join('|');" in out
    assert "kind:'figsize'" in out
    assert "kind:'figtrim'" in out
    assert "return !!(c&&(c.t||c.r||c.b||c.l));});" in out
    # the trim check can fix itself when the odd ones are the trimmed few
    assert "o.forEach(function(p){delete p.a.crop;});" in out


def test_the_consistency_check_says_what_it_is_opened_for(out):
    """The consistency check is named for what it does. Its button, pane
    heading and count line must not call it "Standardise text" and count
    text boxes.
    """
    # the check's tile is not on the ribbon; its pane and overlay keep the
    # name, its hidden button keeps the words
    assert "<span>Fix mismatched text</span></button>" not in out
    # the pane and the overview wear the button's name
    assert '<span class="img-ov-t">Check consistency</span>' in out
    assert "Find things that should match but are formatted" in out
    # The count includes figures, while the list suppresses cards that
    # merely say something already matches...
    assert "var figs=figBoxes().length,fl=figLint().length;" in out
    # and it says what it compared when nothing differs: one quiet card per
    # group with the same specimen chips a finding has
    assert "menuHead(list,'compared, and they match');" in out
    assert "  function stdSpecimenInto(c,p){" in out
    assert "          row.className='std-find std-checked';" in out
    assert "var n=bad.length+fl;" in out
    assert "these already match" not in out


def test_an_empty_bullet_is_not_an_abandoned_box(out):
    """A blank text box is still intentional; a bullet is never an error."""
    assert "Empty text box removed" not in out
    # a box with a marker or a level is more than its lines
    assert "if(!String(a.text||'').trim()&&!boxHasList(a))" in out
    assert "  function boxHasList(a){" in out
    # Backspace at an empty bullet takes the marker off, not the box
    assert "if(p.list&&!p.lvl) paraListSet(p,''); else paraLevel(p,-1);" \
        in out


def test_double_click_selects_a_word_once_you_are_editing(out):
    """caretRangeFromPoint returns a collapsed range, so it must not run on
    a double-click fired inside a box already being edited. Otherwise it
    throws away the word the browser has just selected and leaves a bare
    caret, and word-select cannot work.

    Two and three clicks are the browser's own (word, then line); there is
    no native fourth, so "select everything in this box" is added.
    """
    assert "var wasEditing=el.isContentEditable;" in out
    assert "if(wasEditing) return;   /* let the browser select the word */" \
        in out
    assert "if(e.detail<4||!el.isContentEditable) return;" in out
    assert "r2.selectNodeContents(el);" in out


def test_a_centred_list_keeps_its_markers_with_its_words(out):
    """list-style-position defaults to `outside`, which pins every bullet
    to the fixed 1.15em gutter -- so a centred list had its words in the
    middle and its dots stranded at the left margin. Only the alignments
    where it is wrong: a left-aligned list wants its hanging indent.
    """
    assert "if(a.align==='center'||a.align==='right')" in out
    assert "d2.style.listStylePosition='inside';" in out


def test_bold_on_a_title_actually_shows(out):
    """The renderer writes font-weight onto the .an-title div, but the CSS
    weight sits on the inner .an-tx span, which is more specific for that
    element than anything inherited. So Bold must be applied to the span, or
    it changes the model and nothing on screen.

    There are three states on purpose: untouched keeps the designed 600, on
    is 700, off is a real 400. That is what makes the toggle a toggle.
    """
    assert ".an-title.t-main .an-tx{font-weight:var(--ttl-w,600);" in out
    assert "if(p.b!==undefined)" in out
    assert "d.style.setProperty('--ttl-w',p.b?'700':'400');" in out
    # the div's own weight stays: it is what the subtitle (no forced
    # span weight of its own) has always used, and it still works there
    assert "if(p.b) d.style.fontWeight='700';" in out


def test_an_object_has_eight_resize_handles(out):
    """Pictures can be resized on one axis as well as diagonally. mkResize
    emits the four corners and the four sides. A corner anchors the
    opposite corner; a side anchors the opposite edge and leaves the other
    axis alone.

    A text box gets six: it auto-heights from its words, which is why
    startResize guards every height write with !autoTall(a) (a text box,
    and a code box), so a top or bottom handle on one would be a control
    that cannot do anything.
    """
    assert "var sides=noH?['nw','ne','sw','se','e','w']" in out
    assert "      :['nw','ne','sw','se','n','e','s','w'];" in out
    # every text box has its vertical handles
    assert "if(editing){d2.appendChild(mkResize({c:'Drag to resize'}));" in out
    assert ".an-rs-n,.an-rs-s{left:50%;margin-left:-11px;" in out
    # a one-axis drag must not let the other axis move: with four
    # corners every handle moved both, so the snap else-arms were only
    # ever reached by a real west/north drag
    assert "var axisX=(east||west)&&!(north||south);" in out
    assert "var axisY=(north||south)&&!(east||west);" in out
    assert "if(east||west){" in out


def test_keep_shape_is_a_per_item_flag_with_shift_as_its_opposite(out):
    """"Where are all the options that I said, like keep square." Shift
    only ever released a picture's built-in ratio; it did not constrain
    anything else. It is now the momentary opposite of whatever is in
    force, and `a.lockar` is the durable answer.

    Per item, not a session mode: a logo must stay square forever while
    the text box beside it must not, and the flag has to travel in the
    deck file. It needs no deck-key plumbing -- normPres deep-copies
    annots wholesale -- but ANNOT_COMMON and DECK-FORMAT.md are a matched
    pair, so it is documented in both.
    """
    # the visible switch is authoritative for pictures too
    assert "var baseRatio=(a.lockar||(atCorner&&arHeld(a)))?boxRatio:0;" in out
    assert "var canFree=!!baseRatio;" in out
    assert "?((canFree&&ev.shiftKey)?0:baseRatio)" in out
    assert ":(ev.shiftKey?boxRatio:0);" in out
    assert 'id="fmt-lockar"' in out
    # not for a text box that grows with its words, which has no shape to
    # keep
    # pressed when the shape is held, a picture's by default (arHeld)
    assert "show('#fmt-lockar',arOn,arOn&&arHeld(a));" in out


def test_size_and_position_are_typeable_in_millimetres(out):
    """Width, height and position (x,y) are typeable. They are fields in a
    pane rather than a ribbon row: four number fields plus labels and units
    are a fixed width fitEditRibbon has no rung for, and the numbers have to
    be readable while you drag something at the far corner of an A0.

    Millimetres, because a percentage of an A0 means nothing to anyone. The
    model stays in page percent and the pane is a lens over it. Every write
    goes through anchorSet, or a pinned item would teleport.
    """
    # they are the Object tab's own fields, with the angle beside them;
    # there is no separate pane
    assert 'id="sizepane"' not in out and 'id="fmt-sizepos"' not in out
    for f in ("rb-w", "rb-h", "rb-x", "rb-y", "rb-rot", "rb-len"):
        assert f'id="{f}"' in out
    assert "function pctMm(v,horiz){" in out
    assert "function sizePaneSync(){" in out
    # it follows the selection, the drag, and any committed edit
    assert "if(typeof sizePaneSync==='function') sizePaneSync();" in out
    assert out.count("if(typeof sizePaneSync==='function') sizePaneSync();") >= 3


def test_a_new_slide_is_empty_and_the_frame_asks_what_goes_in_it(out):
    """New slides do not default to a notebook cell, and the notebook cell
    is one "insert object" that can take a notebook, a local image or
    similar.

    Three parts. emptySlide() stamps nothing, so a new slide really is empty
    rather than showing a frame nobody asked for. The frame's own button
    names every source it can take, a path among them. And both roads a
    picture can arrive by honour the waiting frame: the clipboard row does
    not go through placeImage, so a single check in a single place would
    leave that row landing its picture in the middle of the slide while the
    frame sat empty and the unconsumed answer stayed armed.

    An empty slide does not say it is empty: no paragraph on the slide with
    a button under it. The buttons it would name are all on the ribbon above
    the slide.
    """
    assert "return {layout:'blank',panes:[],annots:[]};" in out
    assert "annots:[fullFrame(null)]" not in out
    assert "slide-emptyhint" not in out
    from junoview import assets
    css = assets.load("css/deck.css")
    assert ".slide-emptyhint" not in css
    assert "function openObjSrc(btn,idx){" in out
    for src in ("bic('cellcard')", "bic('image')", "bic('paste')",
                "bic('link')"):
        assert src in out
    # read once and cleared, at the funnels a picture can arrive by
    # (placeImage, pasteImageFile, and a project's paste)
    assert out.count("var into=takeObjInto();") == 2
    assert "    var into=ask?placeFrame(ask,s):takeObjInto();" in out


# ---------------------------------------------------------------------------
# paste: prose lands, and code detection has a canvas escape
# ---------------------------------------------------------------------------
#
# A pasted sentence becomes a plain text box, pasted code becomes a
# monospace highlighted box with a toast, and Ctrl+Shift+V with an empty
# internal buffer pastes the same code as a plain box.


def test_pasted_prose_becomes_a_text_box(out):
    """Plain text pasted on the canvas becomes a text box. This comes after
    the code branch, so code detection still gets first look."""
    # and where words dropped on the slide fell
    assert "function pasteTextBox(txt,keepType,htmlIn,at){" in out
    # with the clipboard's markup, so words of ours keep their look
    assert "e.preventDefault();pasteTextBox(mk,true,hk);" in out
    # the source spells the dash as a backslash-u escape, like its
    # siblings, so the pin must too (a raw string keeps it literal)
    assert (r"toast((at?'Text dropped':'Text pasted')+' \u2014 Ctrl+Z "
            r"undoes it');") in out


def test_words_dropped_on_any_page_go_in(out):
    """Words dropped on a page that is a picture of itself (a logbook's
    pages other than the one being typed in, the scroll view's slides) make
    it the page you are on and go in on it. On a logbook's page off its
    words they go beside the nearest line. On a board, anywhere, they are a
    box where they fell, which no edge keeps inside the frame. Driven in
    tests/test_words_dropped_on_any_page_in_a_browser.py."""
    # the page's own drop hands words to the box under them, after a
    # picture under the drop has become the page you are on
    assert "svGoTo(+pic.dataset.si,x,y);" in out
    assert "if(tx&&tx.__wdTake&&tx.__wdTake(e)) return true;" in out
    assert "room=isStarboard()?sr:r;" in out
    assert "return !!(lt&&lt.__wdTake&&lt.__wdTake(e));" in out
    assert "na.x=Math.round((sb?at.x:Math.max(0,Math.min(100-na.w,at.x)))*10)/10;" \
        in out
    # every box's drop is one function the page's drop can call too, and
    # off the words the caret goes beside the nearest line
    assert "el.__wdTake=function(e){" in out
    assert "var r=wordsDropAt(el,e.clientX,e.clientY);" in out
    assert "function wordsDropAt(el,x,y){" in out
    assert "if(dy*4+dx<bd){bd=dy*4+dx;best=b;bn=n;}" in out


def test_the_canvas_has_the_same_paste_plain_escape_the_box_has(out):
    """Inside a text box Ctrl+Shift+V always pasted plain; on the canvas
    the same keys meant 'paste in place' and, with nothing copied, just
    a toast -- so a wrong code detection left Ctrl+Z as the only exit.
    With the internal buffer EMPTY the keys now arm one plain paste and
    deliberately do not preventDefault: the native paste event is
    exactly what has to fire. Self-clearing, the pendingPaste pattern.
    """
    assert "function armPlainPaste(){" in out
    assert "var plainPasteT=null;" in out
    assert "armPlainPaste();\n          return;" in out
    assert "if(plainPasteT){" in out
    assert "if(mk){e.preventDefault();pasteTextBox(mk);}" in out
    # placed-paste behaviour with a full buffer is unchanged
    assert "pasteBuf('place');" in out


def test_a_pasted_heading_is_still_a_heading(out):
    """Copying and pasting something of type heading pastes it as a heading.

    The object clipboard already keeps the style. What loses it is copying
    the words with the caret inside the box: the deck keydown returns early
    on a contenteditable target, so copySel never runs, the object buffer
    never learns the box exists, and the next Ctrl+V on the canvas lands in
    pasteTextBox, which would mint a bare {k:text} with no style, size or
    weight. With the fix the paste keeps style h1, size 5, b 1.

    This applies only when the words on the clipboard are the ones we
    watched leave a box of ours, so a paste from another application still
    lands plain. It does not apply to the Ctrl+Shift+V escape, where
    "plain" has to mean plain: that is what the keepType argument is for."""
    assert "  var lastTextCopy=null;" in out
    assert "    function rememberTextCopy(txt){" in out
    # the words are the ones the copy wrote, a line a paragraph
    assert ("    el.addEventListener('copy',function(e){\n"
            "      rememberTextCopy(copyParas(e,false));});") in out
    assert ("    el.addEventListener('cut',function(e){\n"
            "      rememberTextCopy(copyParas(e,true));});") in out
    assert ("    var mem=(keepType&&lastTextCopy&&lastTextCopy.txt===src)"
            ) in out
    assert "      if(mem.style&&STYLE_DEFAULTS[mem.style]) na.style=mem.style;" in out
    # the plain-paste escape stays plain: no second argument there
    assert "if(mk){e.preventDefault();pasteTextBox(mk);}" in out


def test_the_code_toast_names_the_way_out(out):
    assert ("code pasted. Ctrl+Shift+V "
            "pastes plain text" in out.replace("'\n      +'", ""))
# ---------------------------------------------------------------------------
# an authorable reading order
# ---------------------------------------------------------------------------
#
# orderedIdx's top/left sweep is the default order, and many consumers use
# it: builds, figure numbers, flip matching, the review export and its
# heading. `sl.rord` (oids, first-to-last) overlays the sweep inside the one
# resolver, so every consumer follows an authored order without knowing it
# exists.
#
# Three boxes Alpha/Bravo/Charlie top-to-bottom read 1/2/3; two clicks of
# the up arrow on Charlie make it read first and the on-slide badges
# renumber to 2/3/1; "One by one" then deals builds Charlie=0, Alpha=1,
# Bravo=2. A box added after the order was set (top-most on the page) reads
# last; "Back to automatic" puts it first again and deletes rord; Esc closes
# the panel and the badges hide with no re-render; a full page reload
# brings the authored order back through normPres and the project file.


def test_the_authored_order_overlays_the_sweep_in_the_one_resolver(out):
    """rord resolves inside orderedIdx itself, so no consumer can
    drift; unlisted objects (added later) read last, in sweep order."""
    assert "var rord=s2.rord;" in out
    assert "if(!Array.isArray(rord)||!rord.length) return base;" in out
    assert ("return ranked.map(function(x){return x.i;}).concat(rest);"
            in out)


def test_the_reading_order_panel_writes_the_full_list_of_oids(out):
    """Every move writes the whole order (stale oids drop out), reset
    deletes the key, and oids are minted before any write."""
    assert "function openReadingOrder(){" in out
    assert "window.SemDeckReadingOrder=openReadingOrder;" in out
    assert ("s2.rord=ord.map(function(i){return s2.annots[i].oid;});"
            in out)
    assert "delete s2.rord;" in out
    # ensureOids runs before the panel offers a reorder at all
    fn = out[out.index("function openReadingOrder(){"):]
    assert fn.index("ensureOids(s);") < fn.index("rd-row")


def test_the_order_badges_are_gated_like_the_build_bubbles():
    """Built on every render, shown only while #rd-order is open. Cyan and
    top-right, so amber build numbers stay readable at the same time."""
    from junoview import assets

    js = assets.deck_js()
    assert "rb.className='an-readno';rb.textContent=rmap[+raw];" in js
    css = assets.deck_css()
    # a class the panel's maker and remover set, not a body:has()
    assert "body.rd-order-on .an-readno{display:flex;}" in css
    assert "document.body.classList.add('rd-order-on');" in js
    assert "document.body.classList.remove('rd-order-on');" in js


def test_reading_order_has_a_door_where_you_would_look(out):
    """The canvas right-click (order is a slide property, offered with
    or without a selection) and the Timeline pane (builds follow it)."""
    # named for what the panel is: the order on this slide
    ellipsis = "'Order on this slide',''"   # no "..."
    # (the pane has no copy of its own; the canvas menu keeps the button,
    # and the double-click quick menu has one too; a board's says "the
    # board")
    assert out.count(ellipsis) == 2, out.count(ellipsis)
    assert "menuHead(m,bOne?'board':'slide');" in out


def test_rord_is_schema_and_survives_the_python_rebuild():
    """The key is in SLIDE_KEYS (so validate_deck knows it) and the
    Python rebuild keeps it -- the parity test extracts normPres's kept
    keys automatically, so this pins the schema half."""
    from junoview.notebook.deck_schema import SLIDE_KEYS
    from junoview.notebook.presentations import as_presentations

    assert "rord" in SLIDE_KEYS
    out2 = as_presentations([{"name": "d", "slides": [
        {"layout": "blank", "panes": [],
         "annots": [{"k": "text", "x": 1, "y": 1, "oid": "oa"}],
         "rord": ["ob", "oa", 7, ""]}]}])
    # non-strings and empties pruned, order kept
    assert out2[0]["slides"][0]["rord"] == ["ob", "oa"]


def test_the_strips_ceiling_is_measured_from_content_not_from_its_box(out):
    """`ribbonMinW` must not measure the ribbon's floor with
    `bar.scrollWidth`. scrollWidth is floored at the element's own client
    width, so a bar with slack reports its box, never its content.

    The floor would then come back as (deck width - strip width), and
    fitFilmMax's `W - filmFloorW` would hand back exactly the strip's
    current width. The ceiling would equal the current width at every
    window size, so the resize handle could shrink the column and never
    widen it.

    The floor term is removed altogether: the ribbon spans the window above
    the strip, so the floor guards nothing, and a widened Animation tab
    would freeze the handle again.
    """
    # the measurement, and the term it fed, are gone
    assert "min=bar.scrollWidth;" not in out
    assert "function ribbonMinW(){" not in out
    assert "W-filmFloorW" not in out
    # the ceiling keeps its other two terms
    assert "var hi=Math.max(150,Math.min(900,Math.round(W*0.46)));" in out
    assert "deckEl.style.setProperty('--film-max',hi+'px');" in out


def test_a_shared_thumbnail_row_fits_the_column(out):
    """`.film-list .mini-diagram` must not be `width:100%` for every row.

    On the current row that is true: its `.film-label` turns column, so the
    thumbnail owns the width. On every other row the label is a horizontal
    flex line (number, thumbnail, title) where 100% cannot be kept. At
    `flex:none` the thumbnail would take the whole line, squeeze the title
    and the row controls to zero, overflow the row, and give `.film-list`
    (`overflow-y:auto`, so the x axis computes to `auto` too) a horizontal
    scrollbar inside a vertical list.
    """
    # the stacked row keeps the full width...
    assert ".film-list .film-row.current .mini-diagram{width:100%;" in out
    # ...and a shared row shrinks instead of overflowing
    assert ".film-list .film-row:not(.current) .mini-diagram{flex:1 1 auto;" \
        in out
    assert "min-width:0;width:auto;" in out
    # the blanket rule that could not tell the two apart is gone
    assert ".film-list .mini-diagram{width:100%;" not in out
    # a vertical list never scrolls sideways
    assert ".film-list{overflow-x:hidden;}" in out


def test_the_slide_column_and_the_ribbon_can_auto_hide(out):
    """The slide column and the ribbon can auto-hide. The document view's
    presentations panel already has auto-hide (#pr-auto); the deck editor's
    two big chrome surfaces match it: opt-in, off by default, remembered,
    revealed by reaching for the edge they left from. The column's manual
    hide (`strip-off`) drops the thumbnails while keeping the column's
    width, so it gives the slide nothing back.
    """
    # the deck's own state classes, one pair each
    assert ".deck.editing.film-auto{grid-template-columns:0 minmax(0,1fr);}" \
        in out
    assert ".deck.editing.rbn-auto{grid-template-rows:auto auto 0 " \
        "minmax(0,1fr);}" in out
    # the column travels rather than disappearing, so the stage gets the
    # width and the panel keeps a width to slide back in with
    assert "transform:translateX(-100%);" in out
    assert ".deck.editing.film-auto.film-peek>.deck-create{transform:none;}" \
        in out
    # an explicit fold beats a peek, exactly as the presenter bar does
    assert ".deck.editing.rbn-auto.rbn-peek:not(.rbn-fold)>.edit-tools" in out
    assert "if(ribbonFolded()) return;" in out
    # both remembered, in the deck's own SCOPE-keyed convention
    assert "FILMAUTOKEY" in out and "RBNAUTOKEY" in out
    # words plus icon, and the state is aria-pressed -- never a bare glyph
    assert "Auto-hide this column" in out
    assert 'id="rbn-auto"' in out
    assert "Auto-hide</button>" in out or "Auto-hide<" in out


def test_the_ribbons_auto_hide_cannot_move_the_strips_ceiling(out):
    """`fitEditRibbon` and `ribbonMinW` both bail on `rbn-fold` because a
    display:none bar measures zero, and ribbonMinW is what publishes
    `--film-max`. If the ribbon's auto-hide reused that display:none, every
    park and peek would re-publish the ceiling and the slide column would
    lurch wider and be shoved back.

    So the auto-hide is a transform, not a display change: the bar keeps
    its box and its measurements, and only its painted position moves.
    Parking and peeking the ribbon leaves --film-max unchanged.
    """
    i = out.index(".deck.editing.rbn-auto>.edit-tools")
    block = out[i:i + 240]
    assert "transform:translateY(-100%)" in block
    assert "display:none" not in block
    # the button is not the state class: .rbn-fold being both would put
    # padding on a position:fixed;inset:0 element. It is a View tile, and
    # nothing styles the state class as a button
    assert 'class="fx-tile view-tile rbn-tall" id="rbn-auto"' in out
    assert "\n.rbn-auto{" not in out and " .rbn-auto{" not in out


def test_the_editors_left_edge_keeps_the_live_rail_available(out):
    """The audience owns the left edge; the editor deliberately does not.

    The shared rail is live beside the editor, including for people who
    choose auto-hide, so the same logo and open-item list remains reachable
    without recreating a second drawer.
    """
    assert "prrail-peek" in out
    assert "e.clientX<=14" in out
    # the guard names the deck, and sits in the rail's own listener
    i = out.index("function initRailAuto(")
    block = out[i:i + 1400]
    assert "deck-open" in block and "slide-editing" in block


def test_the_resize_handle_can_be_seen_reached_and_clicked_past(out):
    """Three properties of the resize handle.

    (1) `.film-resize` is `position:fixed;top:0;bottom:0`, glued to the
    column's edge while `.deck-create` scrolls, but it would also be a 6px
    dead stripe straight up through the save bar and the tab row, moving
    with every drag. Those rows outrank it in their own bands.
    (2) It is painted at rest, so the feature can be found.
    (3) It has a role, a tab stop and keys, for a width the whole editor is
    laid out around.
    """
    # the chrome rows win their own pixels back
    assert ".deck-qat,.deck-top,.rbn-tabs{position:relative;z-index:131;}" in out
    # a grip you can see before you touch it
    assert ".film-resize::before{content:\"\";" in out
    assert (".film-resize:hover::before,"
            ".film-resize.on::before{background:#fff;}") in out
    # and a keyboard route that does not fall through to slide navigation
    assert 'role="separator"' in out
    assert 'aria-label="Slide column width"' in out
    assert "if(e.key==='ArrowLeft') step=-24;" in out
    assert "e.preventDefault();e.stopPropagation();" in out


def test_an_entrance_effect_plays_the_effect_it_names(out):
    """Entrance keyframes must not fight the inline style applyCommon
    writes.

    `transform:translateY(22px)` would replace a rotated item's inline
    rotate() for the animation's duration, so a rotated Rise or Zoom must
    not be swapped for a Fade. And `to{opacity:1}` would fight `a.op`, so a
    40%-opacity object would animate up to full and snap back at the end of
    every build. The individual `translate`/`scale` properties compose with
    `transform` instead of replacing it, and an omitted `to` keyframe means
    "the value this element already has".

    With an inline `rotate(30deg)` and `opacity:0.4`, the computed transform
    is the same rotate matrix at rest, mid-animation and after, `translate`
    runs 0 22px -> none, and opacity runs 0 -> 0.4, not 0 -> 1.
    """
    assert "@keyframes anIn-fade{from{opacity:0}}" in out
    assert ("@keyframes anIn-rise{from{opacity:0;\n"
            "  translate:var(--fx-nx,0px) var(--fx-ny,22px)}}") in out
    assert "@keyframes anIn-zoom{from{opacity:0;scale:.4}}" in out
    # the shorthand is what broke rotation; it must not come back
    assert "transform:translateY(22px)" not in out
    assert "transform:scale(.85)" not in out
    # ...nor may an entrance keyframe end at a literal opacity again.
    # Scoped to the keyframes: the rule is also NAMED in the comment
    # above them, and a test that forbids its own explanation teaches
    # people to delete the explanation.
    kf = out[out.index("@keyframes anIn-appear"):]
    kf = kf[:kf.index("@keyframes anOut-fall")]
    assert kf.count("@keyframes anIn-") > 15
    for end in re.findall(r"(?:\bto|100%)\{([^}]*)\}", kf):
        assert "opacity:1" not in end and "opacity:var" not in end, end
    # one that passes full strength on the way reads the object's own
    assert not re.search(r"[^-]opacity:1\b", kf.replace("opacity(1)", ""))
    assert "opacity:var(--fx-op,1)" in kf
    # a transform there ends in the object's own, so a turn it has stays
    for tf in re.findall(r"transform:([^;}]+)", kf):
        assert tf.rstrip().endswith("var(--fx-tf,translate(0))"), tf
    # and the substitution the shorthand forced is gone
    assert "atype='fade';" not in out


def test_clicking_an_effect_lights_that_effect(out):
    """`commit()` re-renders the slide, the pane and the film strip, and
    must also tell the ribbon, so clicking Fade lights Fade rather than
    leaving None lit until the object is selected again.

    Every change to an animation goes through commit(), so the sync belongs
    there and not at each of its seven callers.
    """
    assert ("function commit(s){markDirty();rerender();render();"
            in out)
    assert "if(typeof animRibbonSync==='function') animRibbonSync();}" in out


def test_reduced_motion_stops_the_entrance_effects_too(out):
    """Reduced motion clears slide transitions (deck.css's .slide guard),
    text transitions (core.css) and every entrance keyframe, so a reader who
    has asked the OS for less motion does not get each build flying in.

    Builds are deliberately not disabled. .an-prebuild still holds an item
    back and still releases it on the click, so the deck reveals in the same
    steps: it cuts instead of animating, which is what the preference asks
    for and no more.
    """
    # located by its content: the page carries three reduced-motion blocks
    # (core.css's transitions, the .slide guard, and this one)
    # the guard names the class prefix rather than a list that has to be
    # kept true by hand
    # a press that plays motion (Preview, Play from here) plays the motion
    # in full
    guard = (':is([class*="an-anim-"],[class*="an-move-"])'
             ":not(.an-pv,.an-mo-preview,\n"
             "    .story-play *,#anr-pv *){animation:none!important;}")
    assert guard in out
    i = out.index(guard)
    assert out.rindex("@media (prefers-reduced-motion:reduce){", 0, i) > 0
    # the guard sits with what it guards: after the ways in and the
    # movements, and before the next kind of thing
    assert out.index("@keyframes anIn-zoom") < i
    assert i < out.index("/* The build-order badge shown in the editor")
    # the staging class is untouched: the build still happens
    assert ".an-prebuild{opacity:0!important;" in out


def test_the_flip_book_tie_has_a_door_from_the_thing_being_tied(out):
    """Tying text to a flip book's page has three modes: "Just this
    figure", "This figure and every one after", "This figure and every one
    before". Its door starts from the selection: a `Figures...` button that
    appears only while the flip book itself is selected would run the flow
    backwards from the way anyone thinks about it (select the book, open its
    pane, and only then select your text).
    """
    assert "menuHead(m,'shows with');" in out
    # offered only when there is something to tie and a book to tie it to.
    # The sweep also collects stepping charts in the same pass, so this reads
    # the collection, not the shape of one line of it.
    sweep = "if(x.k==='flip'&&flipFrames(x).length)"
    assert sweep + "{tieBooks.push(xi);return;}" in out
    assert "if(tieBooks.length&&tieMine.length" in out
    # a flip book is not linked to itself
    assert "var x=(tieS.annots||[])[i];return x&&x.k!=='flip';});" in out
    # the row reflects the tie that already exists rather than lying
    assert "var tied=one&&one.fb===bk.fid&&one.fbf!=null;" in out
    # and it opens the existing control without disturbing the selection,
    # which is the whole reason one click is enough
    assert "row(lab,'',function(){showFlipPane(true,bi);}," in out


def test_the_three_tie_modes_keep_their_words(out):
    """The three tie-mode sentences are the vocabulary the "shows with" door
    leads to. "Cumulative or not" is exactly the distinction they draw, so
    their wording is pinned.
    """
    assert "var FLIP_MODES=[['only','Just this figure']," in out
    assert "['from','This figure and every one after']," in out
    assert "['until','This figure and every one before']];" in out


def test_the_slide_mark_counts_the_clicks_the_space_bar_will_take(out):
    """The slide mark counts the clicks the space bar will take. Surfaces
    must not re-derive the sequence from `slideBuildSteps` (anim-order
    builds only) while playback walks `flipPlan`, or a slide whose entire
    reveal is a six-figure flip book, or a chart built series by series,
    would be marked as having nothing on it.

    `slideStops` is the length of the plan playback actually uses. The tip
    names a button that exists ("Timeline" is retired).
    """
    assert "var nbuild=slideStops(s);" in out
    assert "' on this slide'" in out
    # (the tab is Animation now; the live mark says so too)
    assert "'\\nOpen Animation to see the order');" in out
    assert "Insert \u25b8 Animations" not in out
    # the weaker count, and the retired door, are both gone from the mark
    assert "var nbuild=slideBuildSteps(s).count;" not in out
    assert "Animate \u25b8 Timeline" not in out


def test_removing_animations_says_what_is_left(out):
    """Remove animations deletes `a.anim`. It must not claim "everything
    is on the slide from the start" on slides where a flip book still steps
    and a caption tied to figure 3 still waits for figure 3, since neither
    is an `a.anim`. Nor may the guard say "Nothing on this slide is
    animated" about a slide the space bar walks in five clicks.

    Both sentences count what remains, from the same plan. Deleting the
    flip book's frames is deliberately not done: this button is about the
    reveal, and a flip book is content.
    """
    # slideStops is the click count: an item hides while sp>=revealCount
    # and the largest sp is count-1, so no -1 is needed (otherwise a
    # two-page text box would take "0 clicks" while the strip said 1)
    assert "var left=slideStops(s);" in out
    # Remove all takes exits and movements too, and says so
    assert "'Nothing here is animated. The slide still takes '" in out
    assert "        if(animOut(a)!=null){animStays(a);nx++;}" in out
    assert "        if(a.motion){delete a.motion;delete a.mo;nm++;}" in out
    assert "' left, stepping the flip book')" in out
    # the claim survives only as the else-branch of the ternary, so it
    # is said only when nothing is in fact left. Asserted as the CODE
    # form rather than as a count: the comment above it quotes the old
    # unconditional sentence, and a test that forbids its own
    # explanation teaches people to delete the explanation.
    i = out.index("var clr=$('#anim-clear');")
    body = out[i:i + 3000]
    assert "(left?(' \u2014 '+left+' click'+(left===1?'':'s')" in body
    assert ":' \u2014 everything is on the slide from the start'));" \
        in body


def test_the_shows_with_section_is_not_folded_away(out):
    """The "shows with" section stays in sight on a picture or a shape: a
    foldable section would put the button behind another button. A text
    box's menu leads with the everyday rows and folds it with the pages.
    """
    assert "'chart':1,'shows with':1,'repeat on slides':1," in out
    assert "'shows with':1,'default style':1};" in out


def test_the_build_list_shows_every_stop_not_only_the_builds(out):
    """The build list shows every stop, not only the builds. The pane's list
    is headed "Build order -- each row is one click". A flip book's frames
    and a chart's series builds are clicks too (they are in the plan
    playback walks), so a slide whose entire reveal is a six-figure book
    must not say "Nothing animated on this slide yet" while the space bar
    takes five presses through it.

    flipPlan computes which stepper sits after which build and hands back
    `anch` and `tail`; the stops a build anchors are drawn under it. The
    list is read-only on purpose: a page's place in the sequence is decided
    by its place in its book, and a second way to reorder it here would be
    two truths about one order.

    A three-series chart shows one build row and three sub-rows (then
    control / then treatment / then baseline), the strip marks 4 clicks and
    the toast says "4 clicks".
    """
    assert ("return {count:n,stop:stop,base:base,anch:anch,tail:tail,"
            "synced:synced,\n      syncStops:syncStops};") in out
    # the anchored pages are looked up by the build's stop index
    # (steps.map[order]), which is how flipPlan keys them. Using the build
    # index would put a book's pages under nothing at all once a split text
    # box came before it.
    assert "      function stepperRows(ps){" in out
    # (the pane walks the list of clicks, whose index is the build step
    # flipPlan keys them by)
    assert "      tl.forEach(function(claims,c){" in out
    assert "        stepperRows(plan.anch[c]);" in out
    assert "      stepperRows(plan.tail);" in out
    # a chart contributes its series by name, a book its pages by figure.
    # A click reveals the series as extraStops counts them: a hidden one is
    # no click, and a pie's and a waterfall's are none
    assert "            chartSeriesNames(a).forEach(function(nm,k){" in out
    # (the page's own name, nothing more)
    assert "                :frameLabel(fr[w.k],w.k);" in out
    # every row carries the click the space bar counts
    assert ("              row(base+d,[[name,p.i]],fx,{sub:true,cur:cur2,\n"
            "                acts:pageActs(p.i,d-1),") in out   # a page moves
    assert "        var sp=plan.stop[c],no=((sp==null?c:sp)|0)+1;" in out


def test_a_chart_is_positioned_like_every_other_object(out):
    """A chart is positioned like every other object.

    Every annotation kind declares its own `position:absolute` (.an-table,
    .an-image, .an-flip...), so .an-chart needs it too. Without it the
    inline left/top drawChart writes are inert, so a chart renders at the
    slide's top-left however it was placed. And an unpositioned element
    stacks below the arrow hit-layer (an absolute <svg> covering the whole
    canvas), so the chart could not be clicked or selected and its whole
    right-click menu (Edit numbers, chart type, series build) would be
    unreachable.
    """
    # (nor is it clipped to its box: its handles, and the click it is on,
    # stand outside it)
    assert ".an-chart{position:absolute;}" in out


def test_the_animation_feature_answers_to_one_name(out):
    """The animation feature has one name. The ribbon group, the button
    inside it and the pane it opens should not be three different words,
    one of them a verb where the others are nouns. "Timeline" is retired,
    and no help text or ribbon layout may still send people to it.
    """
    # (the label was the Object tab's Animation group, which is gone; the
    # tab itself carries the name)
    assert 'id="rbn-tab-animation" role="tab"' in out
    assert '>Animation</button>' in out
    # the button and the pane it opens share the name for that list, named
    # for what it is, the way PowerPoint's is. It is a panel: the settings,
    # then the list of clicks
    assert "> Animation panel</button>" in out
    assert "<span>Animation</span>" in out
    assert "> Animations</button>" not in out
    # the retired word is gone from everything a user can read
    assert "label:'Timeline'" not in out


def test_you_can_say_the_order_by_pointing(out):
    """Pointing at objects sets the animation order: when you click it
    becomes the next thing that is animated, and with Shift held the clicked
    objects appear at the same time.

    It avoids the common complaint about animation panes, that ordering
    means dragging opaque blocks in a list that lags, silently fails and
    greys its own buttons out. Here the order is said on the objects, in the
    order you say it.

    Deliberately the same shape as matchArm: a state object, a class on the
    deck, a .pickbar, Escape to cancel, a running count naming Ctrl+Z. A
    third way to run a picking mode would be a third thing to learn.

    Gamma, alpha, shift-BETA gives "1 gamma" and "2 alpha * beta": three
    objects, two clicks.
    """
    assert "var seqArm=null;" in out
    assert "function seqArmStart(){" in out
    assert "function seqHit(i,together){" in out
    # shift shares the stop the last click took, and does not advance it
    assert "ord=seqArm.hits[seqArm.hits.length-1].o;" in out
    # the modifier is read off the event, not kept as a state to sync
    assert "seqHit(+st.getAttribute('data-idx'),!!ev.shiftKey);" in out
    # numbering starts after what the slide already has
    assert "base:nextAnimOrder(s)," in out
    # the whole run is one undo step: markDirty fires once, at Finish
    body = out[out.index("function seqEnd(commitIt){"):]
    body = body[:body.index("function seqHit(")]
    assert body.count("markDirty();") == 1
    # ...and Cancel puts the slide back exactly as it was
    assert "s.annots=JSON.parse(seqArm.before);" in out


def test_the_armed_slide_says_it_is_a_picker(out):
    """It is a mode, and a mode that does not announce itself is a usability
    fault. Every object advertises that it is clickable and the selection
    chrome goes away, because a resize handle is a claim about a click this
    mode does not make.
    """
    assert ".deck.seqing .annot-layer{cursor:cell;}" in out
    assert ".deck.seqing .an-item:hover{outline:2px solid var(--cyan);}" in out
    assert ".deck.seqing .an-resize,.deck.seqing .an-rotate," in out
    # the build numbers show while you are assigning them
    assert ".deck.seqing .an-buildno{display:flex;}" in out
    # Escape cancels rather than finishing -- the key that gets you out of
    # a mode must never be the key that commits it
    assert "if(!seqArm||e.key!=='Escape') return;" in out
    assert "seqEnd(false);" in out


def test_a_build_can_run_itself_after_a_pause(out):
    """Holding a digit while clicking sets the delay: "if you hold down 5 and
    click it appears five seconds after the last animation."

    This is the first thing that stores timing. `a.anim.after` is a number
    of seconds (in tenths); absent means wait for the space bar, so no
    existing deck changes.

    It is a property of the stop, not the object: two things arriving
    together cannot arrive at two different times, so the click writes the
    delay onto every item sharing that order.

    Hold 2, click, and the pane row reads "TWO * fade * +2s"; in Present one
    space press shows one and two seconds later two appears on its own.
    """
    # the digit is tracked, because a MouseEvent carries no digit
    assert "var seqDigit=0;" in out
    assert "if(e.key>='0'&&e.key<='9'){" in out
    # ...and swallowed, so it cannot also mean whatever else a digit means
    assert ("seqDigit=+e.key;e.preventDefault();"
            "e.stopImmediatePropagation();") in out
    # the delay lands on the whole stop, and 0 takes it back
    assert "if(delay) x.anim.after=delay; else delete x.anim.after;" in out
    # the pane says a stop runs itself, where the order is read, as the
    # row's effect tag ("Fade · after 2 s")
    assert ("      if(first&&a.anim.after) t+=', after '"
            "+animAfterSay(a.anim.after);") in out


def test_one_pending_self_advance_and_any_movement_cancels_it(out):
    """A stop that runs on a clock instead of a click is a different
    playback model, and it must never make a talk advance twice. So exactly
    one timer may be pending, and any other movement cancels it: a presenter
    reaching for the space bar, or jumping a slide, has taken control back.

    The first build on a slide is never automatic either. Something has to
    start the sequence, and a slide that began playing itself the moment it
    appeared would take the talk away from whoever is giving it.
    """
    assert "var autoT=null;" in out
    assert "function autoStop(){" in out
    # every mover cancels first
    body = out[out.index("function advance(){"):]
    assert body[:80].count("autoStop();") == 1
    back = out[out.index("function backStep(){"):]
    assert back[:80].count("autoStop();") == 1
    goo = out[out.index("function go(n){"):]
    assert "autoStop();" in goo[:400]
    # a delayed first build still starts counting on arrival
    assert "setTimeout(autoArm,0);" in out
    # and the wait is clamped, so a typo cannot park the talk forever (one
    # normaliser: tenths from 0.1 to 60)
    assert "return Math.max(0.1,Math.min(60,Math.round(v*10)/10));" in out
    assert "function see(v){v=animAfterSec(v);if(v>out) out=v;}" in out


def test_the_wait_reaches_powerpoint_as_after_previous(out):
    """PowerPoint has this idea (after-previous with a delay), so the wait
    survives the round trip instead of becoming a line in the loss report.

    It is written as PowerPoint writes it: the stop that runs itself is the
    next par inside the click before it, its first effect an afterEffect
    whose own delay is the wait. A group of its own (nodeType afterGroup) is
    read by PowerPoint as one more click.
    """
    assert "nodeType=\"afterGroup\"" not in out
    assert ("return entrance(an, i === 0 ? (waitMs ? 'afterEffect' : "
            "'clickEffect')") in out
    # the first build on a slide is never automatic: no click is open
    assert "var waitMs = grp ? Math.round(afterS * 1000) : 0;" in out
    # and the wait travels all the way from the deck to the writer, in
    # tenths of a second, not truncated to whole ones
    assert "after: +item.after || 0," in out
    assert ("if(a.anim.after) items[pq].after=animAfterSec(a.anim.after);"
            in out)


def test_the_sequencing_bar_is_named_and_shows_its_keys(out):
    """The sequencing mode has a name, the one its button uses, and the name
    sits first so the bar reads as one thing.

    Every effect is a button with its key printed on it, so sequencing in
    any effect does not mean going round a second time. A mode whose
    shortcuts are invisible has no shortcuts.
    """
    # the mode is the Animation panel's, where there is room for the whole
    # chooser
    assert 'class="rbn-grp rbn-seq"' not in out
    assert "  function cfgSeq(host){" in out
    assert "    cfgHead(host,'quick animate \\u2014 click things in order');" \
        in out
    # the chooser, its keys, and the state it drives
    seq = run_json(effects_js() + "console.log(JSON.stringify(SEQ_FX));")
    assert [f[:3] for f in seq[:4]] == [
        ["none", "From start", "N"], ["appear", "Appear", "A"],
        ["fade", "Fade", "F"], ["rise", "Float in", "U"]]
    # no letter belongs to two of them
    keys = [f[2] for f in seq if f[2]]
    assert len(keys) == len(set(keys)) >= 8
    assert "var seqType='fade';" in out
    assert ("      cfgChip(row,fxIcon(f[0]),f[1]+(f[2]?' ('+f[2]+')':''),"
            "seqType===f[0],") in out
    # the ones without a letter are all there, one press away
    assert "    var all=cfgChip(row,bic('grid'),'All effects\\u2026',false," in out
    # a letter picks an effect, a digit still sets the delay
    assert "for(var q=0;q<SEQ_FX.length;q++) if(k&&SEQ_FX[q][2]===k){" in out
    # ...and the click writes the chosen effect
    assert "else a.anim={type:seqType,order:ord};" in out
    assert "if(seqType==='none') animGoes(a);" in out


def test_the_sequencing_bar_paints_above_the_editor(out):
    """`.pickbar` is z-index 99, which is right for the notebook card picker:
    that bar appears when the deck is not covering the screen. `.deck` is
    fixed at 100, so the sequencing bar would render underneath the editor it
    describes, visible to the DOM at the right size and place but not on
    screen.

    `.matchbar` already solves this at 150 for the same reason, so this
    joins it rather than inventing a third number.
    """
    # the bar is retired: the controls are the Animation panel's, and both
    # paint where their container paints and need no z-index of their own
    assert ".seqbar{" not in out
    assert ".rbn-grp.rbn-seq{background:" not in out
    assert ".cfg-seqwhat{font-size:12px;" in out
    assert ".matchbar{position:fixed;top:0;left:0;right:0;z-index:150;}" in out


def test_rise_is_called_float_up(out):
    """The effect "rise" is displayed as "Float in". No mainstream deck tool ships an
    entrance called "Rise" (PowerPoint has Float In, Keynote Move In), and
    "Rise" names a direction while the icon for it (a box with an arrow
    beneath) reads as "align to top", a real command in the same ribbon.

    The stored token stays `rise`: DECK-FORMAT is a contract and only the
    word on screen changes.
    """
    # the word lives in the two places that show it, the gallery's cards
    # and the sequencing chooser, which share one list so they cannot drift
    # into two vocabularies
    assert "{id:'rise',a:'Float in',z:'Float away'," in out
    assert "Rise</button>" not in out
    # the token is untouched, so every existing deck still means what it
    # said. The gallery is the one place that names the effects.
    assert "['fmt-fx-rise','rise']" not in out


def test_the_effects_are_tiles_in_the_row(out):
    """The effects are laid in the row of the Animation tab, the way
    PowerPoint's are, so giving the selected thing an entrance is one click
    with nothing to open first.

    They are disabled with nothing selected, and the label says so. The
    whole-slide builds are the two worded buttons beside the strip.

    With nothing selected the five tiles are disabled and the label reads
    "Effect -- select something"; select a box on the Animation tab (the tab
    keeps the selection) and Fade is one click.
    """
    # (the strip sits in a frame, and the frame is the tall cell)
    assert 'id="anim-strip"' in out and 'class="fx-strip" id="anim-strip"' in out
    assert 'class="rbn-tall strip-frame" id="anim-strip-frame"' in out
    assert 'id="anim-effect"' not in out and 'id="anim-eff-menu"' not in out
    assert "var strip=$('#anim-strip'); if(!strip) return;" in out
    assert "b.className='fx-tile'+(on&&now===f[0]?' on':'');" in out
    assert "b.disabled=!on;" in out
    # the label has no instruction: the greyed tiles already say to select
    # something. It is named for what you do with it.
    assert "if(lab) lab.textContent='Add animation';" in out
    # one list feeds the strip and the Quick animate chooser, so the two
    # surfaces cannot drift into two vocabularies
    assert "SEQ_FX.forEach(function(f){" in out
    # the four stranded buttons stay gone
    for dead in ('id="anim-none"', 'id="anim-fade"', 'id="anim-rise"',
                 'id="anim-zoom"'):
        assert dead not in out, dead
    # a tall cell counts as two, like a stack, so the grid is one column
    assert ".rbn-row>.rbn-tall{grid-row:1/span 2;}" in out
    # the Animation tab keeps the selection: the tiles are what you
    # came for, and Object would take them away in the same click
    assert "||activeTab()==='animation'" in out
    # (and Present, whose Hide in handouts is used the same way)
    assert "||activeTab()==='present';" in out


def test_preview_is_the_show_s_own_playing(out):
    """Preview plays the slide over itself with the show's renderer, and an
    effect that is only tried runs on the real object, so what you see is
    what you get, and nothing is stored so there is nothing to undo. Both
    play in full whatever the computer asks of motion, since they were
    pressed for.
    """
    assert "function galPreview(){" in out
    pv = out[out.index("function galPreview(){"):]
    pv = pv[:pv.index("function galSync(){")]
    assert "matchMedia" not in pv and "motionOK" not in pv
    assert "storyClicksOf(s,selIdxs())" in pv and "storyPlay(l)" in pv
    pl = out[out.index("  function storyPlay(only){"):]
    pl = pl[:pl.index("run.t=setTimeout(step,only?")]
    assert pl.count("motionAsk(function(){") == 3
    assert "markDirty" not in pl
    tr = out[out.index("  function fxTry(list,then){"):]
    tr = tr[:tr.index("  function fxTryText(")]
    assert "matchMedia" not in tr and "motionOK" not in tr
    assert "markDirty" not in tr                # nothing is stored
    # giving an element the animation it has does nothing: off, reflow, on
    assert "void layer.offsetWidth;" in tr
    # animationend is not a safe cleanup, so a timer always runs
    assert "setTimeout(" in tr
    assert "e.stopPropagation();galPreview();" in out


def test_a_text_box_can_arrive_a_bullet_at_a_time(out):
    """Text boxes can arrive dot point by dot point, line by line, or
    sentence by sentence.

    A box is cut at render time into `[data-part]` runs; the words are never
    re-stored, so the editor, search, the .pptx writer and an older
    junoview all still see one box of text. The cut points come from the
    stored text (a list item, a line ended with Enter, a sentence), so the
    click count is the same at every zoom and page size.

    A wrapped line is deliberately not offered: it depends on the box width,
    so its click count would change when you dragged a resize handle, and a
    build you cannot rehearse against is worse than none.

    Three hard-broken lines, Bullet by bullet: the strip reads 3, and
    Present goes --- / +-- / ++- / +++ one press at a time.
    """
    assert "function textBy(a){" in out
    assert "function splitParts(el,by){" in out
    assert "['para','Bullet by bullet']" in out
    assert "['sent','Sentence by sentence']" in out
    # the split runs at render, never on the stored words
    assert "splitParts(tx2,textBy(a));" in out
    # ...and never under a live caret, or the wrappers land mid-typing
    assert "&&!(editing&&document.activeElement" in out
    # One counter: slideBuildSteps expands a cut box, and extraStops must
    # not count it again -- that made three bullets worth five clicks
    assert "/* A cut text box is not counted here. `slideBuildSteps` already" in out
    # each piece is read off the plan everything else uses, at the step
    # pieceSteps gives it (st+j for the old block)
    assert "            var vpst=pieceSteps(steps,ba);" in out
    assert "              var jb=vpst[j]; if(jb==null) jb=st+j;" in out
    assert "              var jp=plan.stop[jb];" in out

def test_an_exit_is_a_peer_of_the_entrance_not_a_field_inside_it(out):
    """`out` is the build order on which an object goes away, which is how
    one picture replaces another.

    It lives on the annot, not inside `anim`. The commonest swap is "this
    picture is simply there, and that one replaces it on the first click",
    and an object that is simply there has no `anim` at all to hang an exit
    off. With `out` inside `anim`, the swap verb would have to invent an
    entrance for the outgoing object, which pushes the whole thing onto a
    second click nobody asked for.
    """
    assert ("var o=a.k==='code'&&a.outfx&&a.outfx.at!=null?a.outfx.at:a.out;"
            in out)
    # an object that does arrive on a click cannot leave on it or before
    assert "if(a.anim&&o<=(a.anim.order||0)) return null;" in out
    # and an exit is asked as part of the one hide question, so a new
    # kind of stop cannot be added while an old one is forgotten
    assert "return flipShows(s,a)&&seriesShows(s,a)&&!animGone(s,a);" in out
    assert "return !!(a&&(a.fb||seriesTie(a)||animOut(a)!=null));" in out


def test_an_exit_claims_its_stop_so_the_slide_cannot_end_early(out):
    """Usually an exit lands on a build that already exists (the click the
    replacement arrives on) and changes no count at all. It matters for the
    last one: "goes on one more click at the end" has to be a click, or the
    slide would move on while the object was still sitting there.
    """
    assert "if(o!=null&&!(o in seen)) seen[o]=1;" in out
    # and asking twice for that must not hand out the same number twice
    assert "var o=animOut(a); if(o!=null&&o>mx) mx=o;" in out


def test_the_layers_pane_carries_the_build_column(out):
    """The animations also appear in the Layers pane, where you can hide
    layers and build animations.

    Layers is where you already are while you work, it lists everything on
    the slide, and it carries the one control that decides whether a thing
    is seen. A build is the same question asked about a moment, and
    answering both in one list makes a swap (this picture, then that one)
    something you can look at.
    """
    # the column, and the popover it opens
    assert "openStepMenu(idx,atEl)" in out
    assert "function spStepInfo(s,a)" in out
    # a tied object still arrives on somebody else's click, and the
    # column has to name it rather than showing a dot
    assert "if(out.n==null&&out.tie){" in out
    # the list read in playback order, which is the timeline
    assert "function spByStop(s)" in out
    assert "head:'on the slide to begin with'" in out


def test_replacing_one_object_with_another_is_one_verb(out):
    """Two objects selected is the shape of the question "make that one
    replace this one", so it is asked there and answered in a click, rather
    than leaving people to set an entrance on one, an exit on the other, and
    check the numbers match.
    """
    assert "menuHead(m,'one replaces the other');" in out
    assert "animOutPut(gone,comes.anim.order||0);" in out
    # re-running it must not push the swap one click further every time
    assert "comes.anim.order=nextAnimOrder(s5);" in out

def test_pairing_words_to_figures_is_one_command(out):
    """Five findings, five plots, one sentence each, in order, is the
    commonest shape a talk has, and tying them one at a time would be five
    trips through a menu with a chance to misnumber on each. One command
    does the walk.

    It uses reading order on both sides, through the same sweep the rest of
    the deck uses, so the pairing is the one you would have made by hand and
    re-running it gives the same answer.
    """
    assert "function walkPairs(s,bookIdx,idxs)" in out
    assert "function walkApply(bookIdx,idxs,m)" in out
    # the same sweep, not a second one
    assert "orderedIdx(s).forEach(function(i){" in out
    # one tie replaces the other rather than stacking two answers
    assert "delete a.tie; delete a.fb; delete a.fbf; delete a.fbm;" in out
    # never silently truncated: three sentences against five figures is
    # a real thing to do, and the toast has to say what was left over
    assert "left over with nothing to sit beside" in out
    # both readings offered rather than chosen for you
    assert "'one at a time'," in out
    assert "'building up'," in out


def test_a_series_is_its_own_plural(out):
    """The menu reads "Pair 2 up with the 2 series", not "2 seriess": a
    series is its own plural.
    """
    assert "?('figure'+(w.slots.length===1?'':'s')):'series';" in out
