"""The poster output path.

Page background and light pages, standalone HTML export, print-resolution
warnings, the crop-trim UI, and a self-contained vector QR generator.
These are string pins against the built page (the suite executes no JS).
The QR encoder itself was verified by machine-decoding its rendered
matrices with OpenCV across versions 1-10.
"""

from __future__ import annotations


def test_page_background_and_light_pages(out):
    """pres.pageBg drives --page-bg; a light colour flips .page-light,
    which recolours the DEFAULT chrome (never explicit per-item colours).
    New posters start white — they exist to be printed — and the chosen
    background rides into the print/export path instead of the app navy.
    """
    assert "function applyPageBg" in out and "function pageIsLight" in out
    # born white through the page token, the one store
    assert "pres={name:name,slides:[s],page:'a0p',scale:posterScale()" in out
    assert "tokens:{c:{page:'#ffffff'}}};" in out
    # the swatches are built from PAGE_BGS rather than written into the
    # markup, so the two background menus cannot drift apart and the
    # colours live in one place.
    # Page background is not in the File menu: File is where you open, save
    # and export, and how the deck looks is Design. It is in the Background
    # dropdown beside the per-slide override, so the two can be seen against
    # each other.
    assert 'id="mi-pagebg"' not in out
    assert 'id="bg-colour-btn"' in out
    assert "var PAGE_BGS=[" in out
    assert "function bgChips(host,current,onPick,withAuto){" in out
    # a gradient has no single colour to measure, so each entry declares
    # whether it is light instead of pageIsLight guessing
    assert "if(PAGE_BG_LIGHT.hasOwnProperty(v)) return PAGE_BG_LIGHT[v];" \
        in out
    assert "function bgSolid(bg){" in out
    assert ".deck .deck-stage .slide{background:var(--page-bg,transparent);}" in out
    assert ".page-light .an-text{" in out
    # the light page's defaults are the fallback of the deck tokens
    assert ".page-light .an-cell{background:var(--tk-surface,#fff);" in out
    # the export carries the page's own background
    assert "'.print-page,.print-page .slide{background:'+bg" in out


def test_standalone_html_export(out):
    """File > Export standalone HTML: one self-contained file anyone can
    open without Junoview — inline styles, data-URI figures, arrow-key
    paging, and the same @page rules so Ctrl+P prints at page size.
    """
    assert "function buildPrintRoot" in out
    assert "function exportDeckHtml" in out
    assert 'id="mi-html"' in out
    assert "menuAction('#mi-html',function(){exportDeckHtml();});" in out
    assert "#print-root{position:static!important" in out
    # the print path still exists and shares the same page builder
    assert "window.SemDeckPrint=printDeck;" in out


def test_poster_figures_get_a_print_resolution_warning(out):
    """A raster figure that would print under 150dpi at its poster size is
    listed by the pre-print check, and Object info says its dpi. SVG
    figures are vector and never flagged. Nothing is drawn on the slide.
    """
    assert "function figDpiOf" in out and "function figDpiList" in out
    assert "/^data:image\\/svg/i" in out
    assert "if(!dpi||dpi>=150) return;" in out
    assert "dpi-warn" not in out and "checkFigDpi" not in out


def test_crop_menu_gained_the_rectangular_trim_ui(out):
    """The t/r/b/l inset always existed in the model — this pins its UI:
    four steppers in the crop menu, live on the selection, plus Reset.
    """
    assert "row.className='crop-inset';" in out
    assert "menuHead(menu,'Trim the edges (%)');" in out
    assert "if(v) a.crop[p[0]]=v; else delete a.crop[p[0]];" in out
    assert ".crop-inset input{" in out


def test_line_is_drawn_like_a_shape(out):
    """Line is a tool, dragged out like a shape, not a canned horizontal
    rule dropped on click.

    It is still an arrow with no head (a.nohead), so endpoint drags,
    attachment, colour, width, dash, lock, the Objects pane and the
    PowerPoint connector export all work. The deck toolbar's insert buttons
    carry SVG icons in the app ribbon's 16-grid stroke style.
    """
    assert 'id="dc-line" data-tool="line"' in out
    # the old insert-immediately handler is gone, not merely bypassed: left
    # in place it would fire alongside the generic .et wiring, so one click
    # would both arm the tool and drop a ready-made rule
    assert "s.annots.push({k:'arrow',x1:20,y1:50,x2:80,y2:50,nohead:1," not in out
    # every insert tool goes through startDraw, cells and text boxes
    # included, so there is no list of "the ones that are drawn" to fall out
    # of date
    assert ("if(tool!=='select') "
            "startDraw(layer,s,tool,pctPoint(layer,ev),ev);") in out
    assert "tool==='rect'||tool==='arrow'||tool==='line'" not in out
    assert "?{k:'arrow',x1:p0.x,y1:p0.y,x2:p0.x,y2:p0.y,nohead:1," in out
    # heads are a choice of shapes; `nohead` is still what makes a Line a
    # line, read through headEnd() rather than a marker-end test at the draw
    # site
    assert "return a.nohead?'none':'triangle';" in out
    assert "a.nohead?'Line':'Arrow'" in out
    # a line on a light page defaults dark, and vice versa. It is decided
    # when drawn (defaultLine), not stamped at creation, so a page or theme
    # chosen later reaches it
    assert "return pageIsLight(pg)?'#44525c':'#8aa0b0';" in out
    assert "color:pageIsLight(deckPageBg())?'#44525c':'#8aa0b0'" not in out
    # every <i data-ic> token was substituted into an inline SVG
    assert "<i data-ic=" not in out
    assert ".dbtn .bic{display:inline-block;" in out


def test_edit_mode_is_minimal_file_moves_out_colours_in_popups(out):
    """Editing keeps the File controls in the top bar rather than a ribbon
    group, because they are document actions, not editing tools. The
    docked panel keeps only the slide strip, and disappears entirely for
    posters, which are one page and need no slides. The always-visible
    colour swatches are two popup buttons.
    """
    assert 'id="deck-topslot"' in out and 'id="deck-topright"' in out
    # the document actions live in the left column, for posters too
    assert "function fileToRibbon" not in out
    assert 'id="fmt-txcol-btn"' in out and 'id="fmt-fillcol-btn"' in out
    assert 'id="fmt-txcol-menu"' in out and 'id="fmt-fillcol-menu"' in out
    # a shape's fill colour is inside its Fill panel. This button stays for
    # text boxes and cell frames, which have a background colour but no
    # fill style.
    assert "show('#fmt-fillcol-btn',showBg&&kind!=='rect');" in out
    # picking a swatch closes its popup (rc = a recent-colour chip, which
    # also closes it), through the overlay owner. Every chip in there is a
    # colour.
    # While a gradient's stop is being coloured the menu stays open, drawn
    # again for the next stop; every other pick closes it
    assert "      if(rc||sw){\n" in out
    assert ("        if(mode==='fill'&&gradPrimary())\n"
            "          cpDoors.fill.redraw(") in out
    assert "        else overlayHide(menu);\n      }\n" in out


def test_freehand_drawing_is_a_first_class_stroke(out):
    """Freehand drawing is a first-class stroke.

    Stored the way a shape is, as a box in page percentages with the points
    normalised to 0..1 inside it, so move, resize, rotate, opacity, lock,
    hide, the Objects pane and the selection handles work on it through
    x/y/w/h alone.

    The points are joined by Catmull-Rom curves (as cubics), so a
    hand-drawn line reads as a curve rather than the polygon the mouse
    reported. The trail is thinned first, or a single stroke would push
    thousands of points into the document and the undo stack.

    It exports as a PowerPoint freeform (custGeom, lnTo points, no fill).
    """
    assert 'id="dc-draw" data-tool="draw"' in out
    assert ("var TOOLS={select:1,text:1,arrow:1,rect:1,line:1,cell:1,draw:1,\n"
            "    table:1,flip:1,guide:1,code:1,html:1,runcode:1};") in out
    assert "function drawPathD(pts,sharp){" in out
    assert "function drawFreeSvg(a,layer,s){" in out
    # normalised into its own box, with a floor on each axis so a dead
    # straight stroke neither divides by zero nor becomes ungrabbable
    assert "function foldTrail(){" in out
    assert "if(w<MIN){x0-=(MIN-w)/2;w=MIN;}" in out
    # the trail is thinned as it is collected
    assert "if(Math.abs(p.x-last[0])+Math.abs(p.y-last[1])>=0.35)" in out
    # a stroke takes stroke properties -- and only those. No arrowheads on
    # a scribble, no route: those stay arrow-only in the same table
    assert "'#fmt-stylewrap':'arrow rect draw shaped'," in out
    # tables are in the weight menu (a table's rules are a stroke too); the
    # style menu is shape-and-stroke only
    assert "'#fmt-swwrap':'arrow rect draw table shaped'," in out
    assert "'#fmt-headwrap':'arrow'," in out
    assert "'#fmt-bendwrap':'arrow'," in out
    # ...and it is judged by the print check like any other ink
    assert "if(a.k!=='arrow'&&a.k!=='rect'&&a.k!=='draw') return;" in out
    # the Objects pane names it
    assert "if(a.k==='draw') return 'Drawing';" in out
    # it survives PowerPoint as an editable freeform, not a picture
    assert "function drawShape(item, id, page) {" in out
    assert "<a:custGeom>" in out
    assert "'<a:lnTo>' + pt + '</a:lnTo>'" in out
    assert "} else if (item.t === 'draw') {" in out


def test_a_new_poster_opens_blank(out):
    """A new poster opens blank: no template applied, and not even the
    blank slide's full-page ghost frame, which stretched over an A0 sheet
    is one more thing the user did not put there. The templates are still
    one click away in Layouts.
    """
    body = out.split("function newPoster(){")[1].split("function ")[0]
    assert "applyLayout" not in body
    assert "s.annots=[];" in body


def test_the_save_readout_says_where(out):
    """The save readout says where the file was saved (browser, project or
    which file). whereSaved() is short and lower-case because it sits
    mid-sentence; targetLabel() stays as the menu heading.
    """
    assert "function whereSaved(){" in out
    assert "?((saveKind==='auto'?'autosaved to ':'saved to ')+whereSaved()" in out
    assert "el.textContent='saved to '+whereSaved()+', '+fmtT(saveStamp);" in out


