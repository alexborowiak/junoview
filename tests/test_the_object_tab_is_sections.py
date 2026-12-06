"""Style and Object are sections that answer one question each.

Style holds Font, Paragraph and Line & shape; Object holds placement,
provenance, appearance and reuse. A single Object group holding the locks,
number boxes, crop, caption, flip book's figures, picture source, opacity
slider and clone buttons would leave nothing in it related to anything
else. A folded group still opens on its own name with its controls inside.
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


def test_history_has_a_section_of_its_own():
    """In Arrange it read as a fifth way to move something."""
    html = assets.deck_html()
    assert ('<span class="rbn-grp rbn-nofold" data-tab="object" '
            'data-fold-ic="history">') in html
    # Object info beside it, in a group called Info
    hist = _ids(_row(html, "Info"))
    assert hist == ["fmt-info", "fmt-hist"], hist
    assert "fmt-hist" not in _ids(_row(html, "Arrange"))


def test_the_grab_bag_became_focused_sections():
    html = assets.deck_html()
    for ic, lab, cls in (("rulers", "Size &amp; position", ""),
                         ("flipbook", "Flip book", "rbn-fliptools"),
                         ("cellcard", "Picture", "rbn-picture"),
                         ("tree", "Source", "rbn-sources"),
                         ("objects", "Box &amp; shadow", "rbn-appearance"),
                         ("group", "Reuse", "rbn-clones rbn-nofold")):
        classes = "rbn-grp" + (" " + cls if cls else "")
        # the narrow name says exactly what this small group holds, so it is
        # on Style; the rest are what it is and where it sits
        tab = "style" if lab == "Box &amp; shadow" else "object"
        assert re.search(
            rf'<span class="{classes}" data-tab="{tab}"\s+'
            rf'data-fold-ic="{ic}">', html), ic
        assert f'<span class="rbn-lab">{lab}</span>' in html, lab
    place, src, flip, pic, appearance, reuse = (_ids(_row(html, x)) for x in
        ("Size &amp; position", "Source", "Flip book", "Picture",
         "Box &amp; shadow", "Reuse"))
    # where it sits on the page, plus its angle and a line's length. One
    # grid: W H over X Y, the angle over Rotate, with the locks, Flip and
    # the angle first
    assert place == ["fmt-geogrid", "fmt-lock", "fmt-lockar",
                     "fmt-rotwrap", "fmt-rot", "fmt-rot-menu",
                     "fmt-geom-ang", "fmt-geo-len", "rb-len", "rb-rot",
                     "rb-rot-dn", "rb-rot-up",
                     "fmt-geom-wh", "rb-w", "rb-h",
                     "fmt-geom-xy", "rb-x", "rb-y"], place
    # where it came from is permanently visible and independent of the
    # picture-decoration group, which is allowed to fold on a laptop
    for cid in ("fmt-path", "fmt-imgrefresh", "fmt-srcwrap"):
        assert cid in src, cid
    for cid in ("fmt-caption", "fmt-parts"):
        assert cid in pic, cid
    assert flip == ["fmt-flip-pages", "fmt-flip-own",
                    "fmt-flip-sides"]
    assert _ids(_row(html, "Insert")) == ["fmt-figures", "fmt-flip-imgs",
                                          "fmt-flip-proj"]
    assert "fmt-cropwrap" not in pic   # Crop is Style's
    # appearance and reuse are separate jobs, so neither makes the other
    # look like a stray control in a half-full column.
    # a shadow is appearance too, beside opacity
    # the box's Box style and Text box first, then opacity and shadow
    assert appearance[appearance.index("fmt-opcell"):] == [
        "fmt-opcell", "fmt-opwrap", "fmt-op", "fmt-opval",
        "fmt-shdwrap", "fmt-shd", "fmt-shd-menu",
        "fmt-blendwrap", "fmt-blend", "fmt-blend-menu"]
    assert "fmt-fillcolwrap" in appearance and "fmt-boxwrap" in appearance
    # Add a clone and Link are split buttons, then Unlink, then the link
    # graph, the link lines and the snip tool. Match is a split too, and the
    # lines, the scissors and the graph are the rows of Link's caret
    assert reuse == ["fmt-matchwrap", "fmt-match", "fmt-match-caret",
                     "fmt-dup", "fmt-cmp-addwrap", "fmt-cmp-add", "fmt-cmp-add-caret",
                     "fmt-cmp-linkwrap", "fmt-cmp-link", "fmt-cmp-link-caret",
                     "fmt-cmp-link-menu", "fmt-lnk-colours", "fmt-lnk-lines",
                     "fmt-lnk-snip",
                     "fmt-lnk-graph", "fmt-cmp-find", "fmt-cmp-unlink"]


def test_every_format_control_still_has_exactly_one_home():
    """Splitting the contextual surface is a move, not a copy."""
    html = assets.deck_html()
    seen: dict[str, str] = {}
    for lab in ("Arrange", "Info", "Insert", "Flip book",
                "Text &amp; colour",
                "Paragraph", "Line &amp; shape", "Size &amp; position",
                "Source", "Picture", "Box &amp; shadow",
                "Text style",
                "Reuse",
                "Table"):
        for cid in _ids(_row(html, lab)):
            assert cid not in seen, (cid, seen.get(cid), lab)
            seen[cid] = lab
    # and nothing was dropped on the way
    for cid in ("fmt-lock", "fmt-lockar", "rb-x", "rb-y", "rb-w", "rb-h",
                "fmt-caption", "fmt-imgrefresh", "rb-rot",
                "rb-len",
                "fmt-figures", "fmt-src", "fmt-op", "fmt-cmp-add",
                "fmt-cmp-find", "fmt-parts", "fmt-hist"):
        assert cid in seen, cid


def test_a_folded_group_is_named_by_its_own_label(out):
    """A folded group must still say which focused job it opens."""
    # the climb picks the rightmost group that may fold (ribbonFitClimb),
    # and the row is brought to that state through rbnFoldGroup, whose door
    # wears the group's own label
    assert "        :(cand.length?cand[cand.length-1]:null);" in out
    assert "      else if(want&&!is) rbnFoldGroup(g);" in out
    assert "    var name=rbnFoldName(g);" in out
    # a group may name its door itself (Code > More), else its label
    assert ("    return g.getAttribute('data-fold-name')||rbnGroupName(g)"
            "||'More';") in out
