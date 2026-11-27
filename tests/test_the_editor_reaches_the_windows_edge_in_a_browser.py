# ruff: noqa: F811
"""The editor reaches the window's right edge.

The root keeps a scrollbar's gutter at all times, so a notebook's page does
not shift when it grows a scrollbar (core.css). The editor is fixed over the
whole window and never scrolls the page, so the gutter would be an empty
strip down its right edge, beside the ribbon, the stage and the bottom bar.
While the editor is on screen the gutter goes (html.deck-on), as it does for
a collection's canvas and on Home.

A notes page in a project, with the project's files down the side and
without, at 1320, 1300, 1280, 1200 and 1100 px, dark and light: the page is
as wide as the window, the editor's right edge is the window's, and the last
15 px down the ribbon and the bottom bar are the editor's own. A talk in
the same project the same. Closed, the gutter is back for the notebook view
(Home has none of its own).

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from test_notes_rows_in_a_browser import _files, _page, browser, site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

EDGE = """(()=>{const d=document.getElementById('deck').getBoundingClientRect(),
  rb=document.getElementById('edit-tools').getBoundingClientRect(),
  bb=document.querySelector('.deck-sheets').getBoundingClientRect();
  return {win:innerWidth,body:Math.round(document.body.getBoundingClientRect()
    .width),deck:Math.round(d.right),ribbon:Math.round(rb.right),
    bar:Math.round(bb.right),sw:document.documentElement.scrollWidth,
    on:document.documentElement.classList.contains('deck-on'),
    rbY:Math.round(rb.top+rb.height/2),bbY:Math.round(bb.top+bb.height/2)};})()"""


def _check(pg, where, shots):
    got = pg.evaluate(EDGE)
    w = got["win"]
    assert got["on"], (where, got)
    assert got["body"] == w and got["sw"] == w, (where, got)
    assert got["deck"] == w and got["ribbon"] >= w - 1, (where, got)
    assert got["bar"] >= w - 1, (where, got)
    pg.screenshot(path=str(shots / f"{where}.png"))
    # what is under the last 15 px, down the ribbon and the bottom bar, is
    # the editor's own (the strip was the page behind it)
    for y in (got["rbY"], got["bbY"]):
        for x in (w - 12, w - 2):
            assert pg.evaluate("""([x,y])=>{const e=document.elementFromPoint(
              x,y);return !!e&&!!e.closest('#deck');}""", [x, y]), \
                (where, x, y)


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_editor_reaches_the_windows_right_edge(browser, site, tmp_path,
                                                   light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    for files in (True, False):
        _files(pg, files)
        for w in (1320, 1300, 1280, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.8)
            _check(pg, f"notes-{int(files)}-{w}", shots)
    # a talk in the project, the same
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.2)
    _files(pg, True)
    for w in (1300, 1100):
        pg.set_viewport_size({"width": w, "height": 820})
        time.sleep(.8)
        _check(pg, f"talk-{w}", shots)
    # closed: the gutter is back for the notebook view
    pg.evaluate("SemApp.deckClose()")
    time.sleep(1)
    assert not pg.evaluate(
        "document.documentElement.classList.contains('deck-on')")
    ctx.close()
    assert not errors, errors
