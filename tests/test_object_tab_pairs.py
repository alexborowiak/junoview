"""The Object tab is paired on purpose, and tooltips are in plain words.

Buttons inside buttons are avoided, and each control's name and description
say what it does.
"""

from __future__ import annotations

import re

from junoview import assets


def _row(html: str, label: str) -> str:
    fmt = html.index('<span class="et-fmt" id="et-fmt" hidden>')
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    row = html.rfind('<span class="rbn-row">', fmt, lab)
    return html[row:lab]


def _ids(row: str) -> list[str]:
    return re.findall(r'\bid="([a-z0-9-]+)"', row)


def test_font_and_paragraph_are_two_groups_with_deliberate_pairs():
    """Font and Paragraph are two groups: how the letters look is Font; how
    the block is set is Paragraph. The colour doors are a group of their
    own, Colour, each over its swatches.

    Each quick run is paired with its own button (Text, its colours, Fill,
    its colours), rather than both buttons together and both runs after them.
    Adjacency is the label, so the order is what the test has to hold."""
    html = assets.deck_html()
    font = _ids(_row(html, "Font"))
    # face, Case + Clear, B I U, size
    order = ["fmt-font", "fmt-caseclear", "tx-run-style", "fmt-sizecell"]
    at = [font.index(i) for i in order]
    assert at == sorted(at), order
    # Colour: each door then its run, so the grid stands it over the run
    colour = _ids(_row(html, "Colour"))
    order = ["fmt-txcolwrap", "fmt-txquick", "fmt-highlightwrap",
             "fmt-hlquick", "fmt-fillcolwrap", "fmt-bgquick"]
    at = [colour.index(i) for i in order]
    assert at == sorted(at), order
    # ...and neither run carries a caption any more
    assert '<span class="cell-lab">Text</span>' not in html
    assert '<span class="cell-lab">Fill</span>' not in html
    para = _ids(_row(html, "Paragraph"))
    # lists, their levels, alignment, Spacing, then Paragraph
    order2 = ["fmt-bullets", "fmt-numbers", "tx-list-levels",
              "tx-run-align", "fmt-lhwrap", "fmt-parawrap"]
    at2 = [para.index(i) for i in order2]
    assert at2 == sorted(at2), order2
    row = _row(html, "Font")
    style = row[row.index('id="tx-run-style"'):row.index('id="fmt-sizecell"')]
    for cid in ("fmt-bold", "fmt-ital", "fmt-under", "fmt-strike"):
        assert f'id="{cid}"' in style, cid
    prow = _row(html, "Paragraph")
    align = prow[prow.index('id="tx-run-align"'):prow.index('id="fmt-lhwrap"')]
    for cid in ("fmt-al-left", "fmt-al-center", "fmt-al-right"):
        assert f'id="{cid}"' in align, cid


def test_arrange_and_object_groups_pair_what_belongs_together():
    html = assets.deck_html()
    ids = _ids(_row(html, "Arrange"))
    assert ids[:3] == ["fmt-alignwrap", "fmt-align-btn", "fmt-align-menu"]
    assert "fmt-dup" not in ids  # Duplicate is Reuse's
    assert ids.index("fmt-front") < ids.index("fmt-back") < ids.index("fmt-group")
    # Source leads in its own permanent group. Picture decoration may
    # fold independently without taking provenance or the path with it.
    place = _ids(_row(html, "Size &amp; position"))
    # the locks, Flip and the angle come first, all in one grid: W H over X
    # Y, the angle over Rotate, and a line's length after W H
    order = ["fmt-geogrid", "fmt-lock", "fmt-lockar", "fmt-rotwrap",
             "fmt-geom-ang", "fmt-geom-wh", "fmt-geom-xy"]
    assert [place.index(i) for i in order] == sorted(place.index(i) for i in order)
    pic = _ids(_row(html, "Picture"))
    flip = _ids(_row(html, "Flip book"))
    # Crop, Corrections and the zooms are Style's
    assert pic.index("fmt-caption") < pic.index("fmt-alt")
    assert flip == ["fmt-flip-pages", "fmt-flip-own"]
    assert _ids(_row(html, "Insert")) == ["fmt-figures", "fmt-flip-imgs",
                                          "fmt-flip-proj"]
    assert "fmt-cropwrap" not in pic
    src = _ids(_row(html, "Source"))
    assert src.index("fmt-path") < src.index("fmt-imgrefresh") \
        < src.index("fmt-srcwrap")
    appearance = _ids(_row(html, "Box &amp; shadow"))
    reuse = _ids(_row(html, "Reuse"))
    # a shadow is appearance too, beside opacity, after the box's own Box
    # style and Text box
    tail = appearance[appearance.index("fmt-opcell"):]
    assert tail == ["fmt-opcell", "fmt-opwrap", "fmt-op", "fmt-opval",
                    "fmt-shdwrap", "fmt-shd", "fmt-shd-menu",
                    # and how it mixes with what is under it
                    "fmt-blendwrap", "fmt-blend", "fmt-blend-menu"]
    # (Box colour is in Colour, beside Text colour and Highlight)
    assert appearance[:2] == ["fmt-boxwrap", "fmt-box"]
    # Add a clone and Link are split buttons, then Unlink, then the link
    # graph, the link lines and the snip tool. Match is a split too, and the
    # lines, the scissors and the graph are the rows of Link's caret
    assert reuse == ["fmt-matchwrap", "fmt-match", "fmt-match-caret",
                     "fmt-dup", "fmt-cmp-addwrap", "fmt-cmp-add", "fmt-cmp-add-caret",
                     "fmt-cmp-linkwrap", "fmt-cmp-link", "fmt-cmp-link-caret",
                     "fmt-cmp-link-menu", "fmt-lnk-colours", "fmt-lnk-lines",
                     "fmt-lnk-snip",
                     "fmt-lnk-graph", "fmt-cmp-find", "fmt-cmp-unlink"]
    # nothing that moved was left behind in either focused group
    for gone in ("fmt-lock", "fmt-cropwrap", "fmt-figures", "fmt-srcwrap"):
        assert gone not in appearance and gone not in reuse, gone


def test_a_run_with_nothing_showing_takes_no_column(out):
    # the child combinator: the <b> inside a hidden button must not count as
    # something showing
    assert ".rbn-row>.rbn-cell:not(:has(>:not([hidden]))){display:none;}" in out
    assert ".edit-tools .dbtn.rbn-sm,.edit-tools .dbtn.etm,.edit-tools .fx-tile," in out


def test_no_tooltip_carries_a_developer_note():
    """A tooltip is for the person pressing the button. Dates, ticket codes,
    task codes and 'used to' belong in the commit message."""
    html = assets.deck_html()
    bad = []
    for m in re.finditer(r'title="([^"]*)"', html):
        t = m.group(1)
        note = r"\(20\d\d-|JVUX-|\bT1\d\d\b|\bT2\d\d\b|used to point|caught it"
        if re.search(note, t):
            bad.append(t[:80])
    assert not bad, bad


def test_the_palette_door_says_what_a_named_colour_is():
    html = assets.deck_html()
    i = html.index('id="dsg-tokens"')
    btn = html[i:html.index("</button>", i)]
    # This is the shared palette, not a whole presentation theme.
    assert "Theme colours" in btn and "&#9662;" not in btn
    # the count is left out of the sentence rather than kept true by hand:
    # page, box, heading and edge join the base colours so a colour theme can
    # say where each comes from
    assert "page, words, headings, boxes, lines" in btn
    assert "and extras" in btn
    js = assets.deck_js()
    # on the overlay stack, so Escape and an outside click close it
    assert "overlayShow(anchor,m);" in js
    assert "if(open){overlayHide(open);return;}" in js
    # the note names the five colours the rows are, and the heading's "?"
    # names them too; the extra colours get a heading and a note only when
    # one is worn, and the rest wait behind one button
    assert ("    menuHead(m,deckColWord().toLowerCase()).appendChild("
            "qBtn('The five colours every '") in js
    assert "        menuHead(m,'extra colours');" in js
    assert "None used yet." not in js
    assert ("        more.textContent=used.length?'More extra colours'"
            ":'Extra colours';") in js
    # ...and each row says what that colour is on
    assert "  function tokUses(k){" in js
    # the five base colours are told apart: they are what everything without
    # a colour of its own falls back to, never "not used yet"
    assert "      use.textContent=tokUsesLabel(u,base);" in js
    assert "    return bits.length?bits.join(', '):(base?'':'not used yet');" \
        in js
