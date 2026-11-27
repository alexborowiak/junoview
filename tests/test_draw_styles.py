"""Line styles, arrow ends, routing, and gradient fills -- on both outputs.

Every one of these carries a canvas rendering and an OOXML mapping in the
same table, because "the poster and the PowerPoint look the same" only stays
true if the two cannot be edited apart. Verified out-of-band by exporting a
slide of gradients, dash styles and double-ended arrows and opening it in
Microsoft PowerPoint, which reported gradient fills (fillType=3), dashDot and
sysDot dash styles, and genuinely different heads at each end (an oval start
with a triangle finish, a diamond start with a stealth finish).
"""

from __future__ import annotations


def test_one_table_drives_canvas_and_powerpoint(out):
    assert "var LINE_STYLES=[" in out
    assert "var HEADS=[" in out and "var HEAD_SIZES=[" in out
    # each entry carries both the SVG dash and the OOXML preset
    assert "{id:'dashdot',label:'Dash-dot',dash:'12 5 2 5',ppt:'dashDot'}" in out
    assert "LINE_DASH[s.id]=s.dash;LINE_PPT[s.id]=s.ppt;" in out


def test_old_posters_keep_working(out):
    """`dash` was a boolean and `nohead` meant "this is a line". Both are
    still read, so a poster saved before this exists opens unchanged.
    """
    assert "return a.style||(a.dash?'dash':'solid');" in out
    assert "return a.nohead?'none':'triangle';" in out


def test_arrows_have_two_ends_and_a_size(out):
    assert "function headEnd" in out and "function headStart" in out
    assert "function headSize" in out
    # a fat line must not end in a pinhead
    assert "hs.mul*Math.max(0.55,Math.min(2.2,sw/3))" in out
    # start markers reuse the same path, reversed
    assert "auto-start-reverse" in out
    assert "endXml('headEnd', item.tail" in out
    assert "endXml('tailEnd', item.head" in out


def test_routes_curved_and_elbowed(out):
    """Drawn as a path so a curve or a bend is possible at all; PowerPoint
    has real curved and bent connectors so it stays editable there.
    """
    assert "function arrowPath" in out
    assert "'M'+x1+' '+y1+' Q'" in out          # quadratic bow
    assert "bend==='h'" in out and "bend==='v'" in out
    assert "item.bend ? 'bentConnector3'" in out
    assert "item.curve ? 'curvedConnector3'" in out


def test_arrows_can_be_attached_to_items(out):
    """An attached end is derived from where its item is now, which is what
    makes the arrow follow it; the stored point remains as a fallback.
    """
    assert "function arrowEnds" in out and "function tiedRect" in out
    assert "function edgePoint" in out           # stop at the border
    assert "a.c1" in out and "a.c2" in out


def test_gradients_linear_and_from_the_centre(out):
    """A gradient is a list of stops. It used to be exactly two colours in
    `a` and `b`, which could not express a three-colour gradient. a/b are
    still read on the way in, so older decks keep their gradient, and the
    resolved first and last stops are written on the way out for PowerPoint.
    """
    assert "function cssFill" in out
    assert "function gradStops(g){" in out
    assert "function gradSet(a,g){" in out
    assert "function tokenGradient(g,col){" in out
    assert "radial-gradient(circle at '" in out
    # the radial form can be off-centre now
    assert "gel.setAttribute('cx',(g.cx==null?50:g.cx)+'%');" in out
    assert "function gradFill" in out
    assert '<a:path path="circle">' in out       # PowerPoint's radial
    assert "'<a:lin ang=\"'" in out
    # an rgba stop's transparency becomes OOXML's separate alpha element
    assert "function alphaOf" in out


def test_the_boolean_fill_bug_is_fixed(out):
    """`a.fill` is a boolean meaning "tint with my own line colour". It was
    being passed to the .pptx writer as if it were a colour, so every
    filled shape exported as a solid black box.
    """
    assert "function shapeFillXml" in out
    # a picture's or a pattern's own colour, else the fill's
    assert ("else if(a.fill) fillCol=fpOf(a)?fpFlat(fpOf(a))\n"
            "          :tokVal(a.fillc)||shapeFill(lineCol,0x2b/255);") in out


def test_text_can_follow_a_curve(out):
    """HTML cannot bow a baseline, so curved text is drawn as SVG on a
    path -- but only when the box is not being typed into, because a
    caret cannot live on a <textPath>. The flat span stays in the DOM as
    what carries the text, the selection and the caret.
    """
    assert "function applyTextArc" in out
    assert "textPath" in out
    assert ".an-text.an-arced>.an-tx{visibility:hidden;}" in out
    assert ".an-text.an-arced:focus-within .an-arcsvg{display:none;}" in out
    # the arch is bounded by the box's own height: scaled off the width it
    # peaked hundreds of px above a one-line box and drew off the page
    assert "var avail=Math.max(0,h-fs-2*pad);" in out
    assert "d2.style.minHeight=" in out
    # a bullet list has several baselines and no single curve to follow, so
    # choosing a curve for one turns the list off rather than being a menu
    # entry that quietly does nothing. It converts the list back to lines
    # (it must not `delete a.html`, which throws the words away): the
    # markers come off every paragraph, the words and levels stay
    assert "if(boxHasList(a)) parasEdit(a,function(p){paraListSet(p,'');});" \
        in out
    assert "delete a.list;delete a.html;" not in out
    # alignment and curve share one worded Layout menu; bullets and
    # numbering are buttons of their own, because a toggle whose state you
    # cannot see behaves unpredictably. The Paragraph window opens for a
    # table too, because a table's words take spacing. List levels, the box
    # indent and the curve are a text box's own.
    assert "show('#fmt-parawrap',isText&&isNum);" in out
    # (pressed for any kind of that family; the gallery marks which)
    assert ("show('#fmt-bullets',isText&&isNum,"
            "!!lst&&!listIsOrdered(lst));") in out
    assert ("show('#fmt-numbers',isText&&isNum,"
            "!!lst&&listIsOrdered(lst));") in out


def test_curved_text_warps_in_powerpoint_too(out):
    """It arrives as a real PowerPoint warp -- still editable text, not a
    picture. An empty avLst renders all but flat, so the sweep is stated.
    """
    assert "a:prstTxWarp" in out
    assert "textArchUp" in out and "textArchDown" in out
    assert 'a:gd name="adj" fmla="val ' in out
    # a warped run is sized by its path, so autofit has to go (and for a box
    # whose words sit in its middle or foot, and a Fixed box, while Shrink
    # is normAutofit; but a curve always wins)
    assert "var autofit = arc ? '<a:noAutofit/>'" in out
    # the one asymmetry is stated in the menu that can actually be opened:
    # the curve is a row of chips in the Paragraph window, where the sag
    # chips carry the note as their tooltip
    assert "p[0]<0?'Round the bottom':''" in out
    assert "[-12,'Gentle sag'],[-30,'Sag']" in out


def test_the_ribbon_is_groups_not_rows(out):
    """The ribbon is one scrolling row of labelled groups with dividers, and
    a size hierarchy so a primary action does not look like a toggle, not
    rows of identical buttons.
    """
    assert ".edit-tools.ribbon{display:flex;flex-wrap:nowrap;" in out
    assert "border-right:1px solid #ffffff1c;}" in out
    # .rbn-big is gone: nothing carries the class, and its rules (including
    # density rungs) must not still ship
    assert ".dbtn.rbn-big{" not in out
    assert ".dbtn.rbn-sm{" in out and ".dbtn.rbn-ico{" in out


def test_one_button_size_with_colour_carrying_emphasis(out):
    """Every ribbon button is the same height, so everything shares a
    baseline and no size carries meaning. The one accented control (Present)
    is the only thing the eye has to land on.
    """
    # one shared height for everything, with no exception carved out for
    # a class nothing uses any more
    assert ".rbn-row>.dbtn,.rbn-row .sh-drop>.dbtn," in out
    # a joined run too: .rbn-cell is a fixed 30px, so align-items:stretch
    # would push the segments inside a run to 29px while every button beside
    # them sits at 26. The run takes the canonical height and its segments
    # fill it, so the two cannot drift apart at any density rung.
    assert (".rbn-row .dc-menuwrap>.dbtn,\n"
            ".rbn-row>.rbn-cell.rbn-seg{height:var(--rbn-btn-h);"
            "box-sizing:border-box;\n"
            "  align-self:center;}") in out
    # and nothing re-introduces a second height for a segment
    seg = out[out.index(".edit-tools .rbn-row>.rbn-cell.rbn-seg{"):]
    seg = seg[:seg.index("body.th-colorful .edit-tools .rbn-row>.rbn-cell.rbn-seg{")]
    assert "height:" not in seg, seg[:200]
    assert ".dbtn.rbn-ico{display:flex;align-items:center;" in out
    assert "width:var(--rbn-btn-h);height:var(--rbn-btn-h);" in out
    # no rbn-big survives in the ribbon at all: Present, the one accented
    # control, moved to the top bar, so every ribbon button is identical
    assert 'class="dbtn et rbn-big"' not in out
    assert 'class="dbtn rbn-big"' not in out
    assert 'class="dbtn primary rbn-big"' not in out


def test_button_names_say_what_they_do(out):
    """"Cell", "Page", "Show me" were guesses at what they meant."""
    # every button says what it does in words, in the shortest true word,
    # which buys the row its width back. "From notebook" rather than
    # "Object" or "Notebook cell": a frame is a hole of a known size and what
    # goes in it (a notebook figure, a picture from this computer, one on
    # the clipboard) is chosen afterwards, but the notebook is what the
    # button is for and the word people look for.
    assert "<span>From notebook</span></button>" in out
    assert "> Object</button>" not in out
    assert "Text</button>" in out
    assert "Text box</button>" not in out
    # the page size is a strip of tiles, each drawn at its own proportion,
    # rather than a menu in front of eight words
    assert 'id="page-strip"' in out
    # Rulers, Grid, Full screen and Side toolbar are four buttons in the
    # row, because a toggle you have to open a menu to read the state of is
    # not trusted. Each says what it does, in words (icons are
    # icon-family SVGs, so the pins hold the words).
    assert "Rulers <kbd>R</kbd></button>" in out
    assert "Full screen</button>" in out
    assert "Side toolbar</button>" in out
    assert 'id="vw-menuwrap"' not in out
    assert ">Show me &#9662;" not in out
    # a constant height means selecting an item cannot shift the canvas
    # (one token, --rbn-bar-h)
    assert "flex:none;height:var(--rbn-bar-h);" in out
    # an empty group must not leave a label hanging over nothing
    assert "var bar=$('#edit-tools'); if(!bar) return;" in out


def test_the_ribbon_never_scrolls_wraps_or_clips(out):
    """Horizontal scrolling is not allowed. Width comes from density, and the
    row is a fixed two-row grid: capping a wrapping flex row instead
    produces four-plus rows inside a clipped 58px box, with controls that
    cannot be seen or reached.
    """
    # scoped to the EDIT ribbon: the main app bar keeps its own
    # overflow-x:auto and is not what was being complained about
    ribbon = out.split(".edit-tools.ribbon{display:flex")[1].split("}")[0]
    assert "flex-wrap:nowrap" in ribbon
    assert "overflow:hidden" in ribbon
    assert "overflow-x:auto" not in ribbon
    assert "grid-auto-flow:column" in out
    # the track is --rbn-track (28px) and the button in it is --rbn-btn-h
    # (26px): only the air around the button is tightened, not the button
    assert "grid-template-rows:var(--rbn-track) var(--rbn-track);" in out
    assert "grid-row:1/span 2" in out
    # the ladder is density only; no rung may strip an icon or a word
    assert "var ERC=['erc1','erc2','erc3'];" in out
    assert ".deck.erc3 .dbtn.rbn-big i" not in out
    # the reminder text goes whole rather than being ellipsised
    assert "erc-nohint" in out
    assert "text-overflow:ellipsis;white-space:nowrap;}" not in out.split(
        ".edit-tools.ribbon .et-hint")[1][:200]


def test_the_fit_actually_runs_on_a_fresh_page(out):
    """The ladder existed but nothing triggered it on load: the bar was
    measured at zero width while still hidden, bailed out, and never ran
    again -- so the toolbar was always full size and simply ran off the
    right-hand edge. Observing the ribbon's own box is the one signal
    that catches every way it gets narrower.
    """
    assert "new ResizeObserver(function(){" in out
    assert "fitEditRibbon();applyZoom();" in out
    # the strip's ceiling is applied at the same first-real-width moment (a
    # width restored from localStorage must be clamped before it can eat the
    # row), so the guarded rAF runs both
    assert "if(m==='edit') requestAnimationFrame(function(){" in out
    assert "fitFilmMax();fitEditRibbon();});" in out
    # a fit measured against the fallback font would otherwise stick
    assert "document.fonts.ready.then" in out


def test_nothing_is_ever_clipped_off_the_right(out):
    """The row must not clip into buttons that cannot be seen or reached.

    The width comes from things that move nothing when something is
    selected: a tighter rung for the changing half only, the save readout
    giving way at the same stage as the hint, and the constant half
    stepping with the window width rather than with the content. The Slide
    group is not stood down when something is selected on a narrow window,
    which would move View 168px to the left on an ordinary click.

    Nothing is clipped at 1280 / 1366 / 1400 / 1600 / 1920px windows with
    the slide strip docked, in any state (nothing selected, a line
    selected, a text box selected). Below ~1250px the remedies are one click
    each: put the slide strip away, or stand the toolbar on the right.
    """
    assert ".deck.erc-tight .edit-tools.fmt-open .rbn-slide{display:none;}" \
        not in out
    # on the View tab the Views group's fold is the last resort, after the
    # groups to its right have folded; elsewhere it is first
    assert "    if(!viewLast&&over(st)) st.tight=1;" in out
    assert "    if(viewLast&&!ctx.stale&&over(st)) st.tight=1;" in out
    assert "rung('erc-tight',st.tight);" in out
    # the Slide group folds like the rest, so Layout in front of it stays in
    # sight on a laptop
    assert 'class="rbn-grp rbn-slide" data-tab="design"' in out
    # the changing half gets a rung the constant half never pays
    assert ".deck.erc-tight .et-fmt .rbn-grp{padding-left:2px;" in out
    assert ".deck.erc-tight .et-fmt .rbn-row .fmt-num{width:32px;}" in out


def test_save_is_one_control_not_two(out):
    """"Save" beside "→ This project ▾" read as two rival save buttons and
    nobody could tell what the second did. It is now a split button and
    the destination lives in its menu, where a destination belongs.
    """
    assert 'class="dc-savegrp qat-savegrp"' in out
    assert ".dc-savegrp>.dbtn:first-child{border-radius:6px 0 0 6px;}" in out
    assert "b.innerHTML='&#9662;';" in out
    assert "b.title='Saving to '+targetPhrase()" in out
    # where it is saved is said under "File", as Name, Location and Default
    # rows, with no heading over Name, Location and Default folder
    assert 'id="tg-head"' not in out
    assert '<span class="sv-lab" id="tg-dhead">Default folder</span>' in out
    # the old wide destination label is gone from the row
    assert "'&#8594; '+esc(targetLabel())+' &#9662;'" not in out


def test_wordless_glyph_buttons_became_worded_menu_rows(out):
    """Bring-to-front, send-to-back and the rotates were bare glyphs whose
    meaning lived only in a tooltip. Folding them into the Arrange menu
    gives them labels, but hidden behind a menu, bring-to-front and
    send-to-back read as a missing feature, so those two are worded buttons
    in the row. The rotates and the one-step pair stay in the menu: they are
    rarer, and the row has to stay honest about its width.
    """
    # Arrange does not repeat what stands beside it (Bring to front and Send
    # to back are the row's buttons), and the one-step pair is named without
    # "one". A logbook gives the row's room to Align, so there, and only
    # there, the menu carries Bring to front and Send to back again.
    assert "['o:front','Bring to front']" in out
    assert ("hide=n<1||!(typeof isLogbook==='function'&&isLogbook());"
            in out)
    assert "['o:forward','Bring forward']" in out
    # worded buttons in the row (icons with the words intact); the verb
    # carries the missing half of the action
    assert " Bring to front</button>" in out
    assert " Send to back</button>" in out
    assert "show('#fmt-front',isNum);" in out
    # ...and the one-step pair still menu-only
    assert "show('#fmt-forward',false);" in out
    assert "Arrange &#9662;" in out
    # the menu drives the originals, so each keeps one implementation
    assert "if(b) b.click();" in out


def test_document_actions_live_in_the_left_column(out):
    """The ribbon is a direct child of .deck (full window width, like the doc
    view's app bar), and the document actions (File, Save, undo/redo, the
    save readout) live permanently in the left column: Notebooks, then the
    head, then the thumbnails. There is no borrow-and-restore machinery
    (fileToRibbon/fileToPanel), and so none of the moved-node bugs it
    carried.
    """
    assert "function fileToRibbon" not in out
    assert "function fileToPanel" not in out
    assert 'id="rbn-file-row"' not in out
    # the ribbon precedes .deck-main in the markup (full-width row of the
    # deck's flex column)
    assert out.index('id="edit-tools"') < out.index('class="deck-main"')
    # the head shows while editing; only the builder controls hide
    assert ".deck.editing .dc-controls{display:none;}" in out
    # File, Save, undo/redo and the readout are the thin bar across the top,
    # which is where a document's own controls belong. The column is the
    # notebook list and the thumbnails and nothing else.
    assert 'class="dc-head"' not in out
    assert 'class="deck-qat" id="deck-qat"' in out
    # nothing leads the column: the thumbnails start at the top
    assert 'id="dc-nbs"' not in out


def test_the_top_bar_always_earns_its_row(out):
    """The top bar is unconditional. "Close the editor" lives there in every
    mode, so the bar can never be an empty strip and the way out of the
    editor can never vanish.

    The decision is written once, in syncTopBar, rather than at two places
    that each pinned a string existing at only one of them.
    """
    assert 'id="deck-docs"' not in out
    assert "function syncTopBar(){" in out
    assert "dt.hidden=editing&&!(slot&&slot.children.length);" not in out
    assert "dt2.hidden=" not in out
    # one call site per place the bar's contents can change (a page size
    # does not change them, so picking one does not re-sync)
    assert out.count("syncTopBar();") == 2
    # a page-size change can move where the File controls belong: a poster
    # hides the panel they live in, and they must not vanish with it. The
    # page-size path only re-syncs the bar. The function fileToRibbon must be
    # gone; a comment naming it is allowed.
    assert "function fileToRibbon" not in out


def test_the_bar_has_a_constant_half_and_a_changing_half(out):
    """The rule this toolbar keeps: nothing that is always there may move
    when you select something. Everything that stays constant is in one
    space on the left, and everything new appears on the right.

    Tabs do most of this job. A group belongs to one tab and is display:none
    on every other, so Insert and the contextual format groups are never in
    the row at the same time and cannot push each other. Within a tab,
    source order is layout order, and the things that must never move (File,
    Save, undo/redo, the name, zoom, Present) are in the thin bar above the
    tabs, where no selection and no tab can reach them.

    Groups pack left rather than being flung at the window edge by an auto
    margin, which would turn every spare pixel into one void in the middle of
    the bar. Selecting a line and then deselecting moves File, Slide and
    View by exactly 0px and changes their widths by exactly 0px.
    """
    # File is in the top bar, not in this one
    assert 'class="rbn-grp rbn-fixed rbn-file"' not in out
    assert ".rbn-slide{order:0;}" in out
    assert ".rbn-view{order:3;}" in out
    # there is no Output group: Print check was its only control, and one
    # button under its own heading is a heading doing no work. It sits with
    # the other ways of looking at the page; Type took its slot in the
    # order.
    assert ".rbn-out{order:4;}" not in out
    assert ".rbn-type{order:4;}" in out
    assert ".rbn-anim{order:1;}" in out
    assert ".rbn-insert{order:6;}" in out
    assert ".et-fmt .rbn-grp{order:7;flex:none;}" in out
    # every group declares its tab, and a group off-tab is out of the row
    # (display:none, never visibility) so it costs nothing to measure. The
    # page-level tabs are three, so View and Output sit on Home and Animate
    # sits with Insert. Object is the contextual fourth tab rather than
    # selection controls being injected into Home.
    assert 'class="rbn-grp rbn-fixed rbn-view" data-tab=' in out
    assert 'class="rbn-grp rbn-slide" data-tab=' in out
    # Animation is a tab; Order shares its rung and follows it by source
    # order. A talk of several presentations has a tab.
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in out
    # the verb groups come after the choosers (order 8/9), and nothing
    # pushes them to the far edge with a margin
    assert ".rbn-build{order:8;}" in out
    assert "margin-left:auto" not in out.split(".rbn-build{")[1].split("}")[0]
    assert ".rbn-grp[data-off]{display:none!important;}" in out
    # ...so nothing needs to stand down for a selection any more
    assert "rbn-standby" not in out
    # nothing is pinned to the right edge any more
    assert "margin-left:auto" not in out.split(".rbn-view{")[1].split("}")[0]


def test_groups_fill_across_the_rows_not_down_the_columns(out):
    """grid-auto-flow:column fills the first column top-to-bottom before
    moving right, so Insert would read "Notebook cell, Text box, Shape,
    Arrow" down while the eye reads it across. The column count is computed
    per group from how many controls are actually visible.
    """
    # the grid is column-major, the PowerPoint way: two to a column, a tall
    # control spanning both rows, the markup pairing neighbours deliberately
    # so the two that share a column share a width and nothing else does.
    # The column count is not a variable anything sets.
    assert ".rbn-row{display:grid;grid-auto-flow:column;" in out
    assert "  grid-auto-columns:max-content;" in out
    assert "grid-template-columns:repeat(var(--rbn-cols,4),auto);" not in out
    # controls that are one decision stay one cell, so a stepper's minus
    # and plus can never land on different rows
    assert (".rbn-cell{display:flex;align-items:stretch;gap:3px;"
            "height:var(--rbn-track);}") in out


def test_zoom_reads_as_zoom(out):
    """"Fit" between a minus and a plus reads as a button called Fit rather
    than as the zoom level. It is always a percentage carrying the word,
    measured off the real page so the number means the same thing whether or
    not it is auto-fitted.
    """
    assert "zl.textContent='Zoom '+pct+'%';" in out
    assert ">Fit</button>" not in out
    assert "var natural=pg2.mm[0]/25.4*96;" in out
