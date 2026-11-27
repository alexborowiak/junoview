# ruff: noqa: F811
"""The Clip pane's trim bar, in a browser.

The bar shows the part that plays between two grips and the poster frame's
mark. Dragging a grip with the mouse trims the clip (to the tenth, never
start past end) and the number fields follow; the end dragged to the end of
the clip means "to the end"; the arrow keys move a grip a tenth, Shift a
second.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

POSTER = SQUARE
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "video", "x": 10, "y": 10, "w": 40, "h": 30, "name": "clip",
     "dur": 20, "trim": {"s": 2, "e": 12}, "poster": POSTER,
     "posterT": 5}]}]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")


def _open_pane(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer .an-item[data-idx=\"1\"]')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('fmt-media').click()")
    pg.wait_for_selector("#md-trim-track", state="visible")
    pg.wait_for_timeout(200)


def _grip(pg, which):
    return pg.evaluate(
        "(w=>{const r=document.getElementById('md-trim-'+w)"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})",
        which)


def _at(pg, f):
    """The point a fraction `f` along the track."""
    return pg.evaluate(
        "(f=>{const r=document.getElementById('md-trim-track')"
        ".getBoundingClientRect();return [r.x+r.width*f,r.y+r.height/2]})",
        f)


def _drag(pg, frm, to):
    pg.mouse.move(*frm)
    pg.mouse.down()
    pg.mouse.move((frm[0] + to[0]) / 2, frm[1], steps=4)
    pg.mouse.move(*to, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(300)


def test_the_bar_shows_what_plays_and_the_poster(open_deck):
    pg = open_deck(DECK)
    _open_pane(pg)
    got = pg.evaluate("""(()=>{const g=id=>document.getElementById(id);
      return [g('md-trim-kept').style.left,g('md-trim-kept').style.width,
        g('md-trim-poster').hidden,g('md-trim-poster').style.left,
        g('md-trim-say').textContent];})()""")
    assert got == ["10%", "50%", False, "25%",
                   "0:02.0 to 0:12.0, 10 s of 20 s plays"]
    shot = os.environ.get("JV_SHOT")
    if shot:
        pg.screenshot(path=shot)


def test_drag_the_grips_to_trim(open_deck):
    pg = open_deck(DECK)
    _open_pane(pg)
    _drag(pg, _grip(pg, "s"), _at(pg, 0.3))
    assert pg.evaluate(SLIDES + "[0].annots[1].trim") == {"s": 6, "e": 12}
    assert pg.evaluate("document.getElementById('md-start').value") == "6.0"
    # the start never passes the end: it stops a tenth before it
    _drag(pg, _grip(pg, "s"), _at(pg, 0.9))
    assert pg.evaluate(SLIDES + "[0].annots[1].trim") == {"s": 11.9, "e": 12}
    # the two grips on one spot: pulled left, it is the start that comes
    _drag(pg, _grip(pg, "s"), _at(pg, 0.1))
    # the end dragged to the end of the clip is "to the end"
    _drag(pg, _grip(pg, "e"), _at(pg, 1.0))
    t = pg.evaluate(SLIDES + "[0].annots[1].trim")
    assert t["s"] == 2 and not t.get("e")
    # (the field reads the clip's own end, as it does for any untrimmed end)
    assert pg.evaluate("document.getElementById('md-end').value") == "20.0"


def test_the_arrow_keys_move_a_grip(open_deck):
    pg = open_deck(DECK)
    _open_pane(pg)
    pg.evaluate("document.getElementById('md-trim-e').focus()")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(200)
    assert pg.evaluate(SLIDES + "[0].annots[1].trim.e") == 11.9
    pg.keyboard.press("Shift+ArrowLeft")
    pg.wait_for_timeout(200)
    assert pg.evaluate(SLIDES + "[0].annots[1].trim.e") == 10.9
    # the keys stayed with the grip: the slide's objects did not move
    assert pg.evaluate(SLIDES + "[0].annots[1].x") == 10
    assert pg.evaluate("document.activeElement.id") == "md-trim-e"
