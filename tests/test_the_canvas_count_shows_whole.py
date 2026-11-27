"""The canvas head's count shows whole or not at all.

On the canvas the collection's count ("30 items from
example_climate_analysis") takes the room the head row leaves, cut with an
ellipsis. The count is its own part, and on the canvas it shows whole or
not at all (an empty first item holds the line, so a count that no longer
fits wraps to a second line the box clips); what it is from is still cut
with an ellipsis where the count fits. The outline, open in just that case,
says the count itself. The feed's head is unchanged.

Checked at 1280, 1366, 1440 and 1920, with the outline and without: every
case shows "30 items" whole or nothing, the head the same height as
before. tests/test_collection_canvas_in_a_browser.py drives the same in
Chromium (opt-in).
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets


def test_the_count_is_its_own_part():
    js = assets.load("js/deck/64-collections.js")
    render = lift_fn(js, "colRender")
    assert "sn.className='col-n';" in render
    assert "sf.className='col-from';" in render
    # the words are what they were: "30 items from nb", or "empty"
    assert "(items.length+' item'+(items.length===1?'':'s')):'empty';" \
        in render
    assert "sf.textContent=' from '+nsrc.join(', ');" in render


def test_on_the_canvas_a_count_that_does_not_fit_is_not_drawn():
    css = assets.load("css/app.css")
    sub = re.search(r"\.col-head-c \.tracetab-sub\{([^}]*)\}", css).group(1)
    # one line high, and what wraps past it clipped
    for d in ("display:flex", "flex-wrap:wrap", "height:1.4em",
              "line-height:1.4em", "overflow:hidden",
              "align-content:flex-start"):
        assert d in sub, d
    # never cut with an ellipsis itself: the count never shrinks...
    assert "text-overflow" not in sub
    assert re.search(r"\.col-head-c \.col-n\{flex:none;white-space:nowrap;\}",
                     css)
    # ...after an empty item a line high, so it wraps instead
    assert re.search(r"\.col-head-c \.tracetab-sub::before\{content:'';"
                     r"flex:none;width:0;height:1\.4em;\}", css)
    # what it is from is the part an ellipsis cuts
    frm = re.search(r"\.col-head-c \.col-from\{([^}]*)\}", css).group(1)
    assert "min-width:0" in frm and "text-overflow:ellipsis" in frm
