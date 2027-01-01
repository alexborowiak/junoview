# ruff: noqa: F811
"""A file is where the reader left it, in Chromium.

* A logbook keeps the line in the middle of the window over a pane beside
  it, a window made narrower, a look at Home and another file.
* A board comes back to its own place and zoom, also straight from another
  board.
* The notes page stays where it is when a note is pinned, archived, deleted
  or undone, and when it is come back to.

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
    notes,
    press,
    rect,
    scroll,
    show,
    talk,
)

# the paragraph at the middle of the stage, and how far down the stage it is
READING = """() => {
  const v=document.querySelector('.deck-stage').getBoundingClientRect(),
    y=v.top+v.height/2;
  const p=[...document.querySelectorAll('#deck-stage .lb-tx p')].find(p=>{
    const r=p.getBoundingClientRect();return r.top<=y&&r.bottom>y;});
  return p?p.textContent.slice(0,8):'';}"""


def test_a_logbook_keeps_the_line_being_read(app):
    pg = app([logbook("Diary"), talk("Talk")])
    show(pg, "Diary", ".lb-tx")
    assert scroll(pg, "#deck-stage", 2600) > 2000
    was = pg.evaluate(READING)
    assert was.startswith("Line"), was
    # a window made narrower, and as it was
    pg.set_viewport_size({"width": 960, "height": 800})
    pg.wait_for_timeout(900)
    narrow = pg.evaluate(READING)
    pg.set_viewport_size({"width": 1366, "height": 800})
    pg.wait_for_timeout(900)
    assert [narrow, pg.evaluate(READING)] == [was, was]
    # the pane beside the pages put away, which gives them its room
    w = rect(pg, "#deck-stage")[2]
    press(pg, ".dock-shut")
    pg.wait_for_timeout(700)
    assert rect(pg, "#deck-stage")[2] > w + 50
    assert pg.evaluate(READING) == was
    # Home, another file, and back
    home(pg)
    show(pg, "Talk")
    show(pg, "Diary", ".lb-tx")
    assert pg.evaluate(READING) == was
    # its file came with no pages: those its words are laid out on are kept,
    # with nothing to undo, and Home counts them
    pages = pg.evaluate("SemApp.deckPres().slides.length")
    assert pages > 3
    assert pg.is_disabled("#dc-undo")
    home(pg)
    assert f"{pages} pages" in pg.evaluate(
        "[...document.querySelectorAll('#welcome-all .recent-i')]"
        ".find(r=>r.textContent.includes('Diary')).textContent")


AT = """() => {const r=document.querySelector('#deck-stage .slide')
  .getBoundingClientRect();return [r.x,r.y,r.width].map(Math.round);}"""


def test_a_board_comes_back_to_its_own_place(app):
    pg = app([board("Ideas"), board("Plans"), talk("Talk")])
    show(pg, "Ideas")
    pg.mouse.move(700, 430)
    pg.mouse.wheel(180, 120)
    pg.keyboard.down("Control")
    pg.mouse.wheel(0, -120)
    pg.keyboard.up("Control")
    pg.wait_for_timeout(700)
    ideas = pg.evaluate(AT)
    show(pg, "Talk")
    show(pg, "Ideas")
    assert pg.evaluate(AT) == pytest.approx(ideas, abs=2)
    # from one board to another, each has its own
    show(pg, "Plans")
    plans = pg.evaluate(AT)
    assert plans != pytest.approx(ideas, abs=2)
    pg.mouse.move(700, 430)
    pg.mouse.wheel(-90, 40)
    pg.wait_for_timeout(500)
    plans = pg.evaluate(AT)
    show(pg, "Ideas")
    assert pg.evaluate(AT) == pytest.approx(ideas, abs=2)
    show(pg, "Plans")
    assert pg.evaluate(AT) == pytest.approx(plans, abs=2)


TOP = "document.querySelector('.jn-main').scrollTop"
# a note well inside the window: its id, its middle and its tick
NOTE = """() => {const c=[...document.querySelectorAll('.jn-card')].filter(c=>{
    const r=c.getBoundingClientRect();return r.top>230&&r.bottom<740;})[1],
  r=c.getBoundingClientRect(),t=c.querySelector('.jn-tick')
    .getBoundingClientRect();
  return {id:c.dataset.id,at:[r.x+r.width/2,r.y+r.height/2],
    tick:[t.x+t.width/2,t.y+t.height/2]};}"""


def test_the_notes_page_stays_where_it_is(app):
    pg = app([notes("Notes"), talk("Talk")])
    show(pg, "Notes", ".jn-card")
    was = scroll(pg, ".jn-main", 900)
    assert was > 500
    for key in ("f", "e", "Delete"):        # pinned, archived, deleted
        n = pg.evaluate(NOTE)
        pg.mouse.move(*n["at"])
        pg.wait_for_timeout(150)
        pg.mouse.click(*n["tick"])
        pg.wait_for_timeout(250)
        pg.keyboard.press(key)
        pg.wait_for_timeout(700)
        assert pg.evaluate(TOP) == pytest.approx(was, abs=3), key
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
    for _ in range(3):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(450)
        assert pg.evaluate(TOP) == pytest.approx(was, abs=3), "undo"
    show(pg, "Talk")
    show(pg, "Notes", ".jn-card")
    assert pg.evaluate(TOP) == pytest.approx(was, abs=3)
    # and from Home
    home(pg)
    press(pg, "#welcome-all .recent-i[data-file='Notes']")
    pg.wait_for_selector(".jn-card")
    pg.wait_for_timeout(900)
    assert pg.evaluate(TOP) == pytest.approx(was, abs=3)
