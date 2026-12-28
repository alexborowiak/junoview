"""Size & position fits the side rail.

Object's Size & position is one hand-placed grid (#fmt-geogrid): W H over
X Y in one column, the angle over Rotate in the next. That is 246px, and
the rail (ribbon at the side) has 201px inside its padding, so in the rail
the grid wraps like every other rail control: W H on a line, X Y under it
at the same left edge (the fields still line up), the angle and Rotate
paired on a third, and a line's Length and Angle on a line of their own
above Rotate. The horizontal ribbon keeps its grid. Driven in Chromium by
tests/test_ribbon_never_wraps_in_a_browser.py's [side] walk (opt-in).
"""

from __future__ import annotations

import re

from junoview import assets


def _rule(css: str, selector: str) -> str:
    # at the start of a line: the grid's own selector is the tail of the
    # rail's, which comes first in the file
    m = re.search(r"(?m)^" + re.escape(selector) + r"\{([^}]*)\}", css)
    assert m, f"no rule for {selector}"
    return m.group(1)


def test_in_the_rail_the_grid_wraps_a_line_wide():
    css = assets.deck_css()
    g = _rule(css, ".deck.rbn-side .rbn-row>.rbn-stack.rbn-geogrid")
    assert "display:flex;" in g and "flex-flow:row wrap;" in g
    # the basis is the rail's line: a wrapping flex item's auto basis is
    # its one-line width, which is the overflow all over again
    assert "flex:1 0 100%;" in g and "width:100%;" in g
    # a cell is as wide as it needs to be; it never shrinks, which would cut
    # a field
    assert "flex:0 0 auto;" in _rule(css, ".deck.rbn-side .rbn-geogrid>*")
    # Rotate is its own height in the rail, not the grid's 100% track
    assert "height:auto;" in _rule(
        css, ".deck.rbn-side .rbn-geogrid>.sh-drop:not([hidden])")


def test_the_horizontal_ribbon_keeps_its_grid():
    css = assets.deck_css()
    g = _rule(css, ".rbn-row>.rbn-stack.rbn-geogrid")
    assert "display:grid;" in g
    assert "grid-template-columns:auto auto auto auto;" in g
    # the rail's rule is one class more specific than the grid's, so it
    # wins there without !important and only there
    assert "!important" not in _rule(
        css, ".deck.rbn-side .rbn-row>.rbn-stack.rbn-geogrid")


def test_the_fields_and_rotate_keep_their_words():
    html = assets.deck_html()
    i = html.index('id="fmt-geogrid"')
    grid = html[i:html.index('<span class="rbn-lab">Size &amp; position',
                             i)]
    for letter in ("W", "H", "X", "Y", "Angle", "Length"):
        assert f"<span>{letter}</span>" in grid, letter
    # Flip stands where Rotate did; the angle has its own - and +
    assert '<i data-ic="swap"></i> Flip &#9662;' in grid
    assert 'id="rb-rot-up"' in grid and 'id="rb-rot-dn"' in grid
