# ruff: noqa: F811
"""A box in a Layers group opens on a double-click like any other.

Layers groups are organisational: a member always selects, moves and
copies on its own, so `inGroup` is always empty. The double-click
handlers must not require stepping into the group first, or the words of
an inserted diagram (all of its boxes are grouped) could be opened only
with F2.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 30, "text": "First step", "grp": 7},
    {"k": "text", "x": 10, "y": 40, "w": 30, "text": "Second step",
     "grp": 7}]}]


def test_no_handler_waits_to_step_into_a_group():
    """Runs without a browser: nothing may wait on the empty inGroup."""
    from junoview import assets
    assert "inGroup!==" not in assets.deck_js()


def _dbl(pg, i):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(350)


def test_a_grouped_box_opens_for_typing_on_a_double_click(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _dbl(pg, 1)
    assert pg.evaluate("!!document.querySelector('.annot-layer "
                       ".an-item[data-idx=\"1\"].an-editing')")
    # and the other member of the same group, after leaving the first
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _blank(pg)
    _dbl(pg, 2)
    assert pg.evaluate("!!document.querySelector('.annot-layer "
                       ".an-item[data-idx=\"2\"].an-editing')")
