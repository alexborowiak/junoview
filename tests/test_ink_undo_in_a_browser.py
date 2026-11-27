# ruff: noqa: F811
"""The show's ink has an undo, in a browser.

Ctrl+Z takes back the last stroke, rub-out or wipe, Ctrl+Y puts it
again, the ink bar has Undo, and the wipe's toast offers Undo. The deck
is never touched. Escape puts the tool down without ending the show: in
full screen the browser takes Escape to leave full screen, and the show
would end with it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]},
    {"layout": "blank", "sid": "s1", "annots": []}]

EDITING = "document.querySelector('.deck').classList.contains('editing')"
N = "document.querySelectorAll('#deck-stage svg.jv-ink path').length"


def stroke(pg, y):
    r = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                    ".slide').getBoundingClientRect();"
                    "return [r.x,r.y,r.width,r.height];})()")
    pg.mouse.move(r[0] + r[2] * 0.2, r[1] + r[3] * y)
    pg.mouse.down()
    for k in range(1, 6):
        pg.mouse.move(r[0] + r[2] * (0.2 + k * 0.05), r[1] + r[3] * y)
    pg.mouse.up()
    pg.wait_for_timeout(200)


def test_ctrl_z_takes_back_strokes_and_wipes(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    pg.keyboard.press("i")
    pg.wait_for_timeout(200)
    stroke(pg, 0.3)
    stroke(pg, 0.5)
    assert pg.evaluate(N) == 2
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(200)
    assert pg.evaluate(N) == 1
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(200)
    assert pg.evaluate(N) == 2
    # E wipes, and the toast's Undo brings both back
    pg.keyboard.press("e")
    pg.wait_for_timeout(200)
    assert pg.evaluate(N) == 0
    assert "wiped" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    pg.evaluate("document.querySelector('#deck-toast .toast-act').click()")
    pg.wait_for_timeout(200)
    assert pg.evaluate(N) == 2
    # the eraser's pass is one step; the bar's Undo takes it back
    pg.keyboard.press("x")
    pg.wait_for_timeout(200)
    stroke(pg, 0.3)
    assert pg.evaluate(N) == 1
    pg.evaluate("document.querySelector('.jv-inkbar [data-ink=\"undo\"]')"
                ".click()")
    pg.wait_for_timeout(200)
    assert pg.evaluate(N) == 2
    # with the ink put down, Ctrl+Z still means the ink, never the deck
    # Escape puts the eraser down and the show stays up, full screen or
    # not (Keyboard Lock); with the ink down, Ctrl+Z still means the ink,
    # never the deck
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(EDITING)
    assert not pg.evaluate("document.body.classList.contains('jv-inking')")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(N) == 1
    assert pg.evaluate("document.querySelectorAll('#deck-stage .an-image')"
                       ".length") == 1
    # and the next Escape ends the show, as it always did
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert pg.evaluate(EDITING)
