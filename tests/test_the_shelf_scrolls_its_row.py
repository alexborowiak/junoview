"""The shelf's row scrolls; its frame stays put.

The Shapes group's twenty-two tiles are wider than any window. With
overflow on the shelf itself, its own name and its close button would
scroll away under the tiles, and a row that ran off the edge would give no
sign that it had.
"""

from __future__ import annotations


def test_only_the_row_moves(out):
    # no `order`, since the shelf is placed on its own grid row; 2px, not
    # 4px, top and bottom, because it is one slim line
    assert (".rbn-shelf{min-width:0;display:flex;\n"
            "  align-items:center;gap:9px;padding:2px 12px;") in out
    assert ("  overflow-x:auto;overflow-y:hidden;}") in out
    assert (".rbn-shelf-body{display:flex;align-items:center;"
            "flex:1 1 auto;min-width:0;") in out
    assert ".rbn-shelf-close{flex:none;align-self:center;}" in out
    # ...and no absolute positioning left over from when it was pinned
    assert ".rbn-shelf-close{position:absolute" not in out


def test_a_row_too_wide_says_so(out):
    assert ("    sh.classList.toggle('can-scroll',"
            "body.scrollWidth>body.clientWidth+1);") in out
    assert (".rbn-shelf.can-scroll .rbn-shelf-body{\n"
            "  mask-image:linear-gradient(90deg,#000 calc(100% - 28px),"
            "transparent);}") in out
