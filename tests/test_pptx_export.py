"""PowerPoint export: the OOXML writer and the deck's translation into it.

A ``.pptx`` is a ZIP of XML parts, and both halves are written from scratch
in ``assets/js/pptx.js`` so the export stays dependency-free like everything
else here. These are string pins against the built page (the suite executes
no JS); the writer itself was verified out-of-band by generating a real A0
poster in a headless browser, unpacking it with :mod:`zipfile`, and opening
it in Microsoft PowerPoint over COM — which reported the right page size,
7 pictures and 9 editable text boxes, and rendered them correctly.
"""

from __future__ import annotations


def test_the_writer_ships_and_is_self_contained(out):
    """The whole OOXML + ZIP implementation is inline in the page. Nothing
    is fetched: an export has to work from a file:// page with no network,
    which is exactly how a shared single-file export is opened.
    """
    assert "window.JunoPptx" in out
    # a stored-entry ZIP, written by hand: local header, central dir, EOCD
    assert "0x04034B50" in out and "0x02014B50" in out and "0x06054B50" in out
    assert "CRC_TABLE" in out and "0xEDB88320" in out
    # the parts PowerPoint refuses to open a file without
    assert "[Content_Types].xml" in out
    assert "ppt/presentation.xml" in out
    assert "ppt/slideMasters/slideMaster1.xml" in out
    assert "ppt/slideLayouts/slideLayout1.xml" in out
    assert "ppt/theme/theme1.xml" in out
    # no CDN, no import: the file is the whole implementation
    assert "cdn." not in out.split("window.JunoPptx")[1][:9000]


def test_page_size_and_font_size_are_derived_from_the_real_page(out):
    """OOXML measures in EMU (36000/mm) and hundredths of a point. Slide
    coordinates arrive as percentages, which is how Junoview stores them,
    so an A0 poster and a 16:9 slide use one code path at two scales.
    """
    assert "EMU_PER_MM = 36000" in out
    assert "PT_PER_MM = 72 / 25.4" in out
    assert "'<p:sldSz cx=\"' + page.wEmu + '\" cy=\"' + page.hEmu + '\"/>'" in out
    # font size is a percentage of slide height, matching fontPx() in deck.js
    assert "(item.sizePct || 2.6) / 100 * page.hPt" in out


def test_text_becomes_editable_shapes_not_a_picture(out):
    """The point of exporting shapes rather than an image of each slide:
    the text is still text in PowerPoint. Pictures, boxes and arrows get
    their native equivalents too.
    """
    assert "txBox=\"1\"" in out          # a real text box
    assert "<p:pic>" in out              # pictures
    assert "<p:cxnSp>" in out            # lines/arrows are connectors
    # dash presets and arrow ends are emitted through helpers, so the tag
    # names arrive as arguments rather than as literals at the write site
    assert "a:prstDash" in out
    assert "function endXml" in out
    assert "endXml('headEnd'" in out and "endXml('tailEnd'" in out
    assert "SHAPE_GEOM" in out           # rect/ellipse/diamond/…


def test_menu_entry_and_test_hook(out):
    assert 'id="mi-pptx"' in out
    assert "menuAction('#mi-pptx',function(){exportDeckPptx();});" in out
    assert "window.SemDeckPptx=exportDeckPptx;" in out
    assert "'.pptx'" in out


def test_what_cannot_convert_is_reported_not_silently_dropped(out):
    """A frame showing a table has no PowerPoint equivalent, and neither
    does a hand-drawn crop outline. Both are counted and named in the
    toast, and the count the caller sees is the sum of what the deck could
    not turn into an item and what the writer could not write. Reporting
    only one would read as "nothing was lost".

    Rectangular trims and preset outlines are carried, so only a freehand
    path is counted as lost.
    """
    assert "note.skipped++" in out and "if(a.crop&&a.crop.path)" in out
    # the message names what is actually left (code and tables come across).
    # It is named before the export ("Export .pptx?", count plus result)
    # and counted again in the toast
    assert ("    if(note.skipped) lost.push(note.skipped+' figure'\n"
            "      +(note.skipped===1?'':'s')+' that cannot be drawn in "
            "PowerPoint (left out)');") in out
    # ...with the ones the writer could not write
    assert ("    var left=note.skipped+out.skipped;\n"
            "    if(left) tail.push(left+' figure'+(left===1?'':'s')"
            "+' left out');") in out
    assert "    if(tail.length) msg+=' ('+tail.join(', ')+')';" in out
    assert "skipped:note.skipped+out.skipped" in out
    assert ("    if(note.cropped) lost.push(note.cropped+' crop outline'\n"
            "      +(note.cropped===1?'':'s')+' (trim kept)');") in out


def test_a_crop_and_a_transition_are_handed_to_the_writer(out):
    """The deck half of crop and transition export. The writer's own half is
    checked against real bytes in tests/test_pptx_bytes.py; this is the
    wiring, which no ZIP can show is missing, since an item that never
    carries its crop simply exports as an uncropped picture.
    """
    # a path crop has no preset to become, so it is not sent. A window onto
    # the picture is sent beside it: its box is already the part kept
    assert "crop:(a.crop&&!a.crop.path)?a.crop" in out
    assert "          win:(a.win&&a.win.w>0&&a.win.h>0)" in out
    assert "cropShape:(a.crop&&!a.crop.path)?a.crop.shape:''" in out
    # transFor is the same answer present mode uses, and ent.i is the
    # SOURCE slide, which matters because a flip book explodes one slide
    # into several output slides, and only the first of them arrives as the
    # slide does
    assert "trans:ent.f?'':transFor(ent.i)" in out


def test_speaker_notes_are_handed_over_and_reported(out):
    """The Notes page is plain text, so sl.notes (what the Notes pane
    writes and the presenter console reads) goes across as it is. The toast
    says only that it is done. Notes are not a loss, so they are not on the
    list asked about before the export.
    """
    assert "notes:ent.s.notes||''" in out
    assert "    var msg='.pptx saved',tail=[];" in out
    assert "Speaker notes came across on " not in out


def test_prose_and_code_frames_still_come_across_as_text(out):
    """An empty slide is worse than imperfect text: a placed note or code
    cell has no figure to lift, but it is text, so it becomes a text box.
    A <pre> means the frame is really code (monospace); a bare inline
    <code> is prose with a code span and must not go monospace.
    """
    assert "function blockText" in out
    assert "node.querySelector('pre')" in out
    assert "isTable" in out              # tables are reported, not flattened
    assert "'Consolas'" in out


def test_text_extraction_survives_block_elements_and_maths(out):
    """textContent welds paragraphs together ("…reanalysiswould contain"),
    so innerText is used — which needs a genuinely rendered node, hence the
    off-screen mount. MathJax draws CHTML glyphs through CSS ::before, so
    an equation's characters come from its assistive MathML.
    """
    assert "position:absolute;left:-99999px" in out
    assert "visibility:hidden" not in out.split("function blockText")[1][:600]
    assert "mjx-assistive-mml" in out and "mjx-container" in out


def test_default_ink_follows_the_page_background(out):
    """PowerPoint has no CSS cascade, so "no colour set" has to be resolved
    at export time. Baking white would put white text on a white poster.

    It is resolved per slide, from the deck's own Body text via
    slideLook(s), not as one ink for the deck chosen from the deck's page.
    """
    assert "var look=slideLook(ent.s);" in out
    assert "var its=pptxItems(ent.s,note,look,lay);" in out
    assert "light:{ink:'#1b2733'" in out and "dark:{ink:'#ffffff'" in out
    assert "color:tokVal(a.color)||ink" in out


def test_design_tokens_are_resolved_before_the_pptx_writer(out):
    """The OOXML writer accepts concrete CSS colours, never Junoview's
    ``@name`` references. Every colour-bearing native item is resolved at
    this translation boundary, leaving the saved deck intact.
    """
    text = out[out.index("function pptxTextItem("):
               out.index("function pptxItems(")]
    assert "color:tokVal(a.color)||ink" in text
    assert "?tokVal(a.bgc):''" in text

    items = out[out.index("function pptxItems(s,note,look,layer){"):
                out.index("function exportDeckPptx(){")]
    # a colourless stroke is what the canvas draws (defaultLine)
    assert "var lineCol=strokeCol(a,s);" in items
    assert "var grad=tokenGradient(a.grad,lineCol);" in items
    assert ":tokVal(a.fillc)||shapeFill(lineCol," in items
    assert items.count("color:strokeCol(a,s)") == 2    # draw, line
    assert "color:tokVal(a.color)||ink" in items       # table
    for raw in ("color:a.color", "grad:a.grad", "fillCol=a.fillc"):
        assert raw not in items

    # The structural resolver clones first, resolves every stop and keeps
    # the two-stop projection consumed by pptx.js in sync with that list.
    grad = out[out.index("function tokenGradient(g,col){"):
               out.index("function gradCss(g,col){")]
    assert "var out=deep(g)" in grad
    assert "cp.c=tokVal(st.c)||fallback;" in grad
    assert "out.a=out.stops[0].c;" in grad
    assert "out.b=out.stops[out.stops.length-1].c;" in grad


def test_anchored_boxes_export_at_their_page_position(out):
    """PowerPoint consumes absolute page percentages, while an anchored
    annotation stores offsets from an edge or the centre. Every editable
    box is resolved once at this boundary, using the same fallback size
    that will actually be written. This matters most for auto-height
    bottom-anchored text.
    """
    assert ("var PPTX_DIMS={text:[34,8],image:[30,24],rect:[20,14],"
            "draw:[10,10],") in out
    assert "table:[40,20],flip:[40,32],cell:[30,24],video:[40,22]};" in out
    assert "function pptxBox(a,centred){" in out
    assert "var w=a.w||d[0],h=a.h||d[1],p=anchorPos(a,w,h);" in out
    items = out[out.index("function pptxItems(s,note,look,layer){"):
                out.index("function exportDeckPptx(){")]
    # a text box that keeps its height is resolved at that height
    assert ("var box=(a.k==='arrow')?null:pptxBox((a.k==='text'&&a.fh>0)\n"
            "        ?Object.assign({},a,{h:a.fh}):a,false);") in items
    # every push resolves the box once, at this boundary. An icon is
    # narrowed to the square it is drawn in, still resolved from the same
    # box. A chart is made by chartSpecItem (a logbook's Word file asks it
    # too) and given its box here, and a picture and a notebook's figure take
    # the part of the frame their shape has (figBox), or all of it when they
    # are cropped. A camera goes as its words.
    assert items.count("x:box.x,y:box.y,w:box.w,h:box.h") == 7
    assert "['x','y','w','h'].forEach(function(k){cit[k]=box[k];});" in items
    assert "var ibox=box;" in items
    assert "x:ibox.x,y:ibox.y,w:ibox.w,h:ibox.h" in items
    assert "x:a.x,y:a.y" not in items


def test_pdf_export_says_it_prints_at_true_page_size(out):
    """The PDF path already handled posters correctly; what it lacked was
    anyone knowing. The menu now says so.
    """
    assert "<b>true size</b>" in out
    assert "841&#215;1189mm" in out or "841×1189mm" in out


def test_a_deck_equation_is_flattened_rather_than_shipped_as_latex(out):
    """A text box built by the Maths button must not go into the .pptx as
    the literal "$$ E = mc^2 $$", and the export's "Equations came across
    as plain text" warning must cover it, not only maths inside a notebook
    cell.

    It is flattened from the source rather than from the rendered MathJax
    that blockText lifts for cells: only the slide on screen has typeset
    output and this export is synchronous, so reading the DOM would give
    characters on one slide and raw LaTeX on the next.
    """
    assert "function mathsPlain(src,sure){" in out
    assert "function texPlain(src){" in out
    # both branches that carry deck words, not just one
    assert "var tp=mathsPlain(ti.text,!!a.maths);" in out
    assert "var mp=mathsPlain(val,false);" in out
    # text box and title count one each; a cell counts every equation in it
    # (display and inline alike); each formula of a box that has no Office
    # maths counts too
    assert out.count("note.maths++") == 3
    assert "note.maths+=node.querySelectorAll('mjx-container').length;" in out
    # ...and the export counts them before it runs, and its "?" says why
    assert ("    if(note.maths) lost.push(note.maths+' equation'\n"
            "      +(note.maths===1?'':'s')+' (as plain text)');") in out
    assert "help:'A .pptx has no live web pages" in out


def test_prose_dollars_are_not_mistaken_for_maths_by_the_export(out):
    """"It cost $5 and $10" is prose, and the export rewrites the words.
    The formulas are the ones the screen sets, by the one rule (texFind,
    and MathJax told the same), so "$5 and $10" is money there too. A box
    the Maths button built says so for itself.
    """
    assert "function texFind(src,sure){" in out
    assert "    var s=String(src||''),out='',at=0,fs=texFind(s,sure);" in out
    assert "function texish(" not in out


def test_the_flattening_vocabulary_is_the_palette_the_app_offers(out):
    """What the equation palette offered to write is what the export
    undertakes to read back. Anything else keeps its command word,
    spelled without the backslash, which is still the name of what it is.
    """
    assert "var TEX_CHAR={" in out and "var TEX_SUP={" in out
    assert "var TEX_SUB={" in out
    # the structures no single run of text can otherwise express
    assert "?texOver(num,texPlain(g2[0]))" in out
    assert "out+=root+'\u221a('+(g?texPlain(g[0]):'')+')';" in out
    # a power lifts to real superscript characters where they exist, and
    # falls back to ^(...) where they do not -- never silently dropped
    assert "out+=(lifted!==null)?lifted:(c0+'('+inner+')');" in out
    # the space after a command word is LaTeX's delimiter, and is only
    # eaten when that is the only job it was doing
    assert "if(/^ [A-Za-z0-9]/.test(rest)) rest=rest.slice(1);" in out


def test_a_notebook_table_becomes_a_real_powerpoint_table(out):
    """A placed cell showing a table is exported as a real PowerPoint table,
    not counted as unconvertible. pptx.js has a table builder that
    tolerates the shape a scrape produces: a missing `cols` falls back to
    an equal split and a short row yields '' per cell.
    """
    assert "function scrapeTable(tbl){" in out
    # grid:1, or the rules vanish and a scraped table arrives as loose
    # text in a box
    assert "thead:!!tbl.querySelector('thead th, thead td'),grid:1," in out
    # the column count is read off row 0, so a short header would
    # truncate every row under it
    assert "while(r.length<n) r.push('');" in out
    # and it is still capped: past a point the frame is better as a
    # picture
    assert "var SCRAPE_ROWS=60, SCRAPE_COLS=20;" in out


def test_the_losses_are_named_before_the_file_is_written(out):
    """The losses are named before the file is written, not read out in a
    toast afterwards, when the file is already in the downloads folder. The
    same enumeration runs as a dry run first.
    """
    assert "function pptxLosses(orig){" in out
    assert "function pptxConfirmLosses(orig){" in out
    # it runs pptxItems, so it can never disagree with what the export
    # actually does
    losses = out[out.index("function pptxLosses(orig){"):
                 out.index("function pptxConfirmLosses(orig){")]
    # the tallies count source slides, never an exploded book's frames
    assert "pptxItems(s,note,slideLook(s),null);" in losses
    assert "note.skipped" in losses and "note.maths" in losses
    assert "note.cropped" in losses and "a.anim" in losses
    # nothing to lose means no dialog: the ordinary export stays one click
    assert "if(!lost.length) return Promise.resolve(true);" in out
    # it gates the export rather than only reporting (the answer arrives
    # from the editor's own dialog, so it is a promise), over the same
    # originals the build gets: a clip's bytes are among them, and without
    # them every clip would read as a loss. This runs after every code box
    # has run, so its output is current. Each step is about the
    # presentation the export began with (asNow).
    assert ("    return cbRunAllForExport().then(asNow(function(){return "
            "pptxOriginals();}))\n"
            "      .then(asNow(function(orig){\n"
            "        return pptxConfirmLosses(orig).then(asNow(function(go){\n"
            "          if(go) return onPaper(function(){"
            "return pptxBuildAndSave(orig);});") in out
    assert "var note={skipped:0,cropped:0,maths:0,exits:0," \
        "orig:orig||{},dry:1};" in losses


def test_a_list_box_leaves_as_bulleted_paragraphs(out):
    """A whole-box list keeps only its <li>s (the slide supplies the list
    around them), so the .pptx must not run every item into one unbulleted
    paragraph ("alphabeta"). A Tab sub-level beside the items must keep its
    level, and a rich box's hard line breaks must not become spaces.
    Driven: "- alpha / beta" gives two bullets; "- one / two / Tab sub"
    gives one, two, and sub at level 1; a four-line box with "1. " before
    its second line gives four paragraphs, only that one numbered."""
    # a box that is not Markdown leaves as its paragraphs: an older
    # box-wide list's items are read by parasFrom, which wraps them in
    # their list as the slide did, each at its own level with its own
    # marker. A Markdown box's lists are still walked from its HTML
    assert ("          var paras=a.md?pptxParasFromHtml(html,false)\n"
            "            :pptxParas(parasFrom(a,ti.text,html),a.pspace);") in out
    # a box with no markup goes as its lines with the maths flattened
    # first: a display formula over several lines is one match
    assert "var tp=mathsPlain(ti.text,!!a.maths);" in out
    assert ("        h='<'+tg+' data-list=\"'+lst+'\">'+h+'</'+tg+'>';") in out
    assert ("          if(c.nodeType===1&&/^(ul|ol)$/i.test(c.tagName)){\n"
            "            walk(c,s2,lvl+1);return;}") in out
    assert "var segs=pre?String(n.nodeValue).split('\\n'):[n.nodeValue];" \
        in out
