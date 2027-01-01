# ruff: noqa: F811
"""Fingers on the editor, and a phone's width, in Chromium.

* One finger scrolls a logbook and moves a board, which runs on after a
  flick; held and then drawn along, it is the selecting box. On an object it
  drags the object.
* Two fingers zoom and move a slide, a logbook and a board.
* At a phone's width a file opens to the whole width, and the button along
  the foot brings the thumbnails out over it; they go once one is chosen.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from workspace_browser_helpers import (  # noqa: F401
    app,
    board,
    browser,
    home,
    logbook,
    middle,
    rect,
    show,
    talk,
)


class Hand:
    """Fingers, sent as the screen sends them."""

    def __init__(self, pg):
        self.pg = pg
        self.cdp = pg.context.new_cdp_session(pg)

    def _put(self, kind, points):
        self.cdp.send("Input.dispatchTouchEvent", {
            "type": kind, "touchPoints": [
                {"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)]})

    def swipe(self, a, b, ms=300, n=12, hold=0):
        self._put("touchStart", [a])
        self.pg.wait_for_timeout(hold)
        for i in range(1, n + 1):
            self._put("touchMove", [(a[0] + (b[0] - a[0]) * i / n,
                                     a[1] + (b[1] - a[1]) * i / n)])
            self.pg.wait_for_timeout(ms / n)
        self._put("touchEnd", [])

    def pinch(self, at, d0, d1, to=None, n=12):
        """Two fingers `d0` apart about `at`, taken to `d1` apart about
        `to`."""
        to = to or at

        def two(k):
            x, y = (at[j] + (to[j] - at[j]) * k for j in (0, 1))
            d = (d0 + (d1 - d0) * k) / 2
            return [(x - d, y), (x + d, y)]
        self._put("touchStart", two(0)[:1])
        self._put("touchStart", two(0))
        for i in range(1, n + 1):
            self._put("touchMove", two(i / n))
            self.pg.wait_for_timeout(18)
        self._put("touchEnd", [])
        self.pg.wait_for_timeout(500)


def _tablet(app, *files):
    pg = app(list(files), w=820, h=1100, has_touch=True, is_mobile=True)
    return pg, Hand(pg)


TOP = "document.querySelector('#deck-stage').scrollTop"
PICKED = "document.querySelectorAll('.annot-layer .an-item.sel').length"


def test_one_finger_scrolls_a_logbook_and_two_zoom_it(app):
    pg, hand = _tablet(app, logbook("Diary"))
    show(pg, "Diary", ".lb-tx")
    hand.swipe((420, 850), (420, 450))
    pg.wait_for_timeout(700)
    assert pg.evaluate(TOP) > 300, "the pages did not follow the finger"
    w = rect(pg, "#deck-stage .lb-tx")[2]
    hand.pinch((420, 600), 160, 300)
    assert rect(pg, "#deck-stage .lb-tx")[2] > w * 1.4


def test_one_finger_moves_a_board_and_a_flick_runs_on(app):
    pg, hand = _tablet(app, board("Ideas"))
    show(pg, "Ideas")
    was = rect(pg, ".annot-layer .an-item")
    # slowly, on the blank: the board is where the finger left it
    hand.swipe((780, 1000), (680, 940), ms=700)
    pg.wait_for_timeout(500)
    now = rect(pg, ".annot-layer .an-item")
    assert now[0] - was[0] == pytest.approx(-100, abs=14)
    assert now[1] - was[1] == pytest.approx(-60, abs=14)
    assert pg.evaluate(PICKED) == 0
    hand.swipe((700, 1000), (500, 1000), ms=90, n=6)
    let_go = rect(pg, ".annot-layer .an-item")[0]
    pg.wait_for_timeout(1100)
    assert rect(pg, ".annot-layer .an-item")[0] < let_go - 25, \
        "it stopped dead under a flick"
    w = rect(pg, ".annot-layer .an-item")[2]
    hand.pinch((400, 600), 300, 150)
    assert rect(pg, ".annot-layer .an-item")[2] < w * .7


def test_a_finger_held_still_draws_the_selecting_box(app):
    pg, hand = _tablet(app, board("Ideas", 4))
    show(pg, "Ideas")
    hand.pinch((400, 600), 300, 120)
    boxes = [rect(pg, ".annot-layer .an-item", i) for i in range(4)]
    x = min(b[0] for b in boxes) - 15
    y = min(b[1] for b in boxes) - 15
    to = (max(b[0] + b[2] for b in boxes) + 15,
          max(b[1] + b[3] for b in boxes) + 15)
    hand.swipe((x, y), to, ms=500, hold=420)
    pg.wait_for_timeout(500)
    assert pg.evaluate(PICKED) == 4


def test_a_finger_on_an_object_drags_it(app):
    pg, hand = _tablet(app, talk("Talk"))
    show(pg, "Talk")
    x, y = middle(pg, ".annot-layer .an-item.an-rect")
    pg.touchscreen.tap(x, y)
    pg.wait_for_timeout(500)
    assert pg.evaluate(PICKED) == 1
    hand.swipe((x, y), (x - 90, y + 50), ms=450)
    pg.wait_for_timeout(500)
    nx, ny = middle(pg, ".annot-layer .an-item.an-rect")
    assert [nx - x, ny - y] == pytest.approx([-90, 50], abs=10)
    # and two fingers, which move no object, zoom the slide
    w = rect(pg, "#deck-stage .annot-layer")[2]
    hand.pinch((400, 600), 150, 320)
    assert rect(pg, "#deck-stage .annot-layer")[2] > w * 1.5


def test_a_phone_gives_the_file_its_whole_width(app):
    pg = app([talk("Talk"), logbook("Diary", 3, 3)], w=390, h=800,
             has_touch=True, is_mobile=True)
    show(pg, "Talk")
    x, _, w, _ = rect(pg, "#deck-stage")
    assert x <= 1 and w >= 388, (x, w)
    foot = middle(pg, "#sht-film")
    pg.touchscreen.tap(*foot)
    pg.wait_for_timeout(700)
    assert rect(pg, "#film-list .film-row"), "no thumbnails came out"
    # over the slide, which stays as it was
    assert rect(pg, "#deck-stage")[:3:2] == [x, w]
    pg.touchscreen.tap(*middle(pg, "#film-list .film-row", 2))
    pg.wait_for_timeout(900)
    assert pg.evaluate("SemApp.deckWhere().slide") == 2
    assert not pg.evaluate(
        "document.querySelector('.deck').classList.contains('film-peek')")
    # nothing of Home's is off the side
    pg.touchscreen.tap(50, 20)
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.documentElement.scrollWidth") <= 391
