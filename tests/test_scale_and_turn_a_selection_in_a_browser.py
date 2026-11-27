# ruff: noqa: F811
"""Several selected objects scale and turn as a whole, in a browser.

A selection of two or more (a group included) wears one frame with eight
handles and a turning grip:

- a corner scales every object about the opposite corner, keeping
  proportions, and the words' size with them;
- a side stretches one way and leaves the words' size alone;
- the grip carries every object round the frame's middle and turns each
  by the same angle (a line by its points);
- one object selected has no frame, and a member of a group still
  selects on its own.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "rect", "x": 10, "y": 20, "w": 20, "h": 20, "grp": 1},
    {"k": "rect", "x": 40, "y": 20, "w": 20, "h": 20, "grp": 1},
    {"k": "text", "x": 10, "y": 50, "w": 50, "size": 4, "html": "Label",
     "grp": 1},
    {"k": "arrow", "x1": 30, "y1": 30, "x2": 40, "y2": 30, "nohead": 1,
     "grp": 1},
    {"k": "image", "x": 75, "y": 70, "w": 10, "h": 17, "src": SQUARE}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def select_three(pg):
    """Click the first shape, then Shift+click the second and the words."""
    for n, i in enumerate([0, 1, 2]):
        box = pg.evaluate(
            "(()=>{const r=document.querySelector('.annot-layer "
            ".an-item[data-idx=\"IDX\"]').getBoundingClientRect();"
            "return [r.x+r.width/2,r.y+r.height/2];})()".replace("IDX", str(i)))
        if n:
            pg.keyboard.down("Shift")
        pg.mouse.click(box[0], box[1])
        if n:
            pg.keyboard.up("Shift")
        pg.wait_for_timeout(150)


def handle(pg, sel):
    return pg.evaluate(
        "(()=>{const h=document.querySelector('.an-selframe SEL');"
        "if(!h) return null;const r=h.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2];})()".replace("SEL", sel))


def drag(pg, a, b):
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    for k in range(1, 9):
        pg.mouse.move(a[0] + (b[0] - a[0]) * k / 8,
                      a[1] + (b[1] - a[1]) * k / 8)
    pg.mouse.up()
    pg.wait_for_timeout(400)


def test_one_member_selects_alone_and_has_no_frame(open_deck):
    pg = open_deck(DECK)
    select_three(pg)
    # three selected (each member on its own click): one frame
    assert pg.evaluate("document.querySelectorAll('.an-selframe').length") == 1
    assert pg.evaluate("document.querySelectorAll("
                       "'.an-selframe .an-resize').length") == 8
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    box = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                      ".an-item[data-idx=\"0\"]').getBoundingClientRect();"
                      "return [r.x+r.width/2,r.y+r.height/2];})()")
    pg.mouse.click(box[0], box[1])
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.querySelectorAll('.annot-layer .sel')"
                       ".length") == 1
    assert pg.evaluate("document.querySelectorAll('.an-selframe').length") == 0


def test_a_corner_scales_the_whole_selection(open_deck):
    pg = open_deck(DECK)
    select_three(pg)
    se = handle(pg, ".an-rs-se")
    nw = handle(pg, ".an-rs-nw")
    assert se and nw
    # halve it: drag the bottom-right corner halfway to the top-left
    drag(pg, se, ((se[0] + nw[0]) / 2, (se[1] + nw[1]) / 2))
    a = pg.evaluate(ANNOTS)
    # the top-left object stays anchored at the frame's corner; each
    # shape and the words are half the size; the gap is halved too
    assert a[0]["w"] == pytest.approx(10, abs=1.2)
    assert a[0]["h"] == pytest.approx(10, abs=1.2)
    assert a[1]["x"] - a[0]["x"] == pytest.approx(15, abs=1.5)
    assert a[2]["size"] == pytest.approx(2, abs=0.3)
    for k in ("x", "y", "w", "h"):                  # not selected, not moved
        assert a[4][k] == DECK[0]["annots"][4][k]
    # one undo puts it all back
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert pg.evaluate(ANNOTS)[0]["w"] == 20


def test_a_side_stretches_and_the_grip_turns(open_deck):
    pg = open_deck(DECK)
    select_three(pg)
    e = handle(pg, ".an-rs-e")
    drag(pg, e, (e[0] + 120, e[1]))
    a = pg.evaluate(ANNOTS)
    assert a[0]["w"] > 22 and a[0]["h"] == 20      # wider, not taller
    assert a[2]["size"] == 4                         # words unchanged
    g = handle(pg, ".an-rotate")
    frame = pg.evaluate("(()=>{const r=document.querySelector('.an-selframe')"
                        ".getBoundingClientRect();"
                        "return [r.x+r.width/2,r.y+r.height/2];})()")
    # a quarter turn clockwise: from above the middle to its right
    dist = frame[1] - g[1]
    pg.keyboard.down("Shift")
    drag(pg, g, (frame[0] + dist, frame[1]))
    pg.keyboard.up("Shift")
    a = pg.evaluate(ANNOTS)
    assert a[0].get("rot") == 90 and a[1].get("rot") == 90
    # the two shapes were side by side; now one is above the other
    c0 = (a[0]["x"] + a[0]["w"] / 2, a[0]["y"] + a[0]["h"] / 2)
    c1 = (a[1]["x"] + a[1]["w"] / 2, a[1]["y"] + a[1]["h"] / 2)
    assert abs(c1[1] - c0[1]) > abs(c1[0] - c0[0])
