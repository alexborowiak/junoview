"""Two people in one live presentation: what one does never moves, undoes or
spoils what the other is doing.

Undo takes back this page's own changes and leaves the other person's; it
reaches them at once; the slide on screen and what is selected on it are
followed when a slide or an object is added or deleted before them; a drag
is finished on the page it began on; and a change that sets something for
the first time arrives as the change it is.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

import test_live_typing_in_a_browser as typing
from test_live_typing_in_a_browser import (  # noqa: F401
    _centre,
    _join,
    _open_box,
    _room,
    browser,
    server,
)

DECK = {"name": "talk", "slides": [
    {"sid": f"s{k}", "layout": "blank", "annots": [
        {"oid": f"o{k}{j}", "k": "text", "x": 8, "y": 10 + 30 * j, "w": 40,
         "text": f"S{k} box {j}"} for j in range(3)]} for k in range(4)]}

WORDS = ("()=>SemApp.deckPres().slides.map(s=>s.annots.map("
         "a=>a.text))")
PLACES = ("()=>Object.fromEntries(SemApp.deckPres().slides.flatMap("
          "s=>s.annots.map(a=>[a.oid,[a.x,a.y]])))")
SELECTED = ("()=>[...document.querySelectorAll('.an-item.selected,"
            ".an-item.sel')].map(e=>SemApp.deckPres().slides["
            "SemLiveInfo().cur].annots[+e.dataset.idx].text)")
# the slide drawn on the page (an object's text ends in its layer's number)
SHOWN = ("()=>document.querySelector(\".an-item[data-idx='0']\")"
         ".textContent.trim().slice(0,8)")


@pytest.fixture
def two(server, browser, monkeypatch):      # noqa: F811
    monkeypatch.setattr(typing, "DECK", DECK)
    _, room, iid, _ = _room(server)
    a_ctx, a, a_errs = _join(browser, server, room, iid, "Ann")
    b_ctx, b, b_errs = _join(browser, server, room, iid, "Bo")
    yield a, b
    a_ctx.close()
    b_ctx.close()
    assert not a_errs and not b_errs, (a_errs, b_errs)


def _go(pg, i):
    pg.evaluate(f"SemApp.deckGo({i})")
    pg.wait_for_timeout(250)


def _click(pg, i):
    pg.mouse.click(*_centre(pg, f".an-item[data-idx='{i}']"))
    pg.wait_for_timeout(200)


def _nudge(pg, key="ArrowDown"):
    pg.keyboard.press(key)
    pg.wait_for_timeout(900)          # a pause, which makes it a step


def _has(pg, slide, box, words):
    pg.wait_for_function(
        "([s,b,w])=>{const x=SemApp.deckPres().slides[s];"
        "return !!x&&!!x.annots[b]&&x.annots[b].text===w}",
        arg=[slide, box, words], timeout=5000)


def _type(pg, i, words):
    _open_box(pg, i)
    pg.keyboard.type(words, delay=20)
    pg.mouse.click(1300, 780)


def test_undo_takes_back_my_change_and_leaves_theirs(two):
    a, b = two
    _click(a, 0)
    _nudge(a)
    assert a.evaluate(PLACES)["o00"][1] > 10
    _type(b, 1, " by Bo")
    _has(a, 0, 1, "S0 box 1 by Bo")
    _click(a, 0)
    a.keyboard.press("Control+z")
    a.wait_for_timeout(600)
    # my move is back, his words are still there, for both of us
    for pg in (a, b):
        pg.wait_for_function("()=>SemApp.deckPres().slides[0].annots[0].y"
                             "===10", timeout=4000)
        assert pg.evaluate(WORDS)[0][1] == "S0 box 1 by Bo"
    a.keyboard.press("Control+y")
    a.wait_for_timeout(600)
    for pg in (a, b):
        pg.wait_for_function("()=>SemApp.deckPres().slides[0].annots[0].y"
                             ">10", timeout=4000)
        assert pg.evaluate(WORDS)[0][1] == "S0 box 1 by Bo"


def test_undo_passes_over_a_step_someone_else_made_nothing_of(two):
    """My second change was to a box he has deleted since: the first Undo
    goes on to the change before it, rather than do nothing."""
    a, b = two
    _click(a, 0)
    _nudge(a)
    _click(a, 2)
    _nudge(a)
    a.wait_for_timeout(300)
    _click(b, 2)
    b.keyboard.press("Delete")
    a.wait_for_function("()=>SemApp.deckPres().slides[0].annots.length===2",
                        timeout=4000)
    a.mouse.click(1300, 780)
    a.keyboard.press("Control+z")
    a.wait_for_timeout(500)
    assert a.evaluate(PLACES)["o00"] == [8, 10]
    assert len(a.evaluate(WORDS)[0]) == 2


def test_a_slide_added_above_leaves_my_edits_on_my_slide(two):
    a, b = two
    _go(a, 2)
    _click(a, 1)
    _go(b, 0)
    b.keyboard.press("Control+m")
    a.wait_for_function("()=>SemApp.deckPres().slides.length===5",
                        timeout=4000)
    a.wait_for_timeout(200)
    was = a.evaluate(PLACES)
    assert a.evaluate(SELECTED) == ["S2 box 1"]
    _nudge(a)
    now = a.evaluate(PLACES)
    assert now["o21"][1] > was["o21"][1]
    assert {k for k in now if now[k] != was[k]} == {"o21"}
    assert a.evaluate(SHOWN) == "S2 box 0"


def test_the_slide_i_am_on_deleted_says_so_and_shows_the_next(two):
    a, b = two
    _go(a, 1)
    _click(a, 0)
    _go(b, 1)
    b.click(".film-row[data-idx='1']")
    b.keyboard.press("Delete")
    a.wait_for_function("()=>SemApp.deckPres().slides.length===3",
                        timeout=4000)
    a.wait_for_timeout(300)
    assert a.evaluate(SHOWN) == "S2 box 0"
    assert a.evaluate(SELECTED) == []
    assert a.evaluate("document.querySelector('#deck-toast').textContent") \
        == "Bo deleted the slide you were on"


def test_an_object_deleted_below_mine_keeps_my_selection(two):
    a, b = two
    _click(a, 2)
    # his change takes the first box away: mine is another number now
    _click(b, 0)
    b.keyboard.press("Delete")
    a.wait_for_function("()=>SemApp.deckPres().slides[0].annots.length===2",
                        timeout=4000)
    a.wait_for_timeout(200)
    assert a.evaluate(SELECTED) == ["S0 box 2"]
    was = a.evaluate(PLACES)
    _nudge(a)
    now = a.evaluate(PLACES)
    assert {k for k in now if now[k] != was[k]} == {"o02"}


def test_a_drag_ends_where_it_was_let_go_while_the_other_types(two):
    a, b = two
    _open_box(b, 2)
    _click(a, 0)
    x, y = _centre(a, ".an-item[data-idx='0']")
    w = a.evaluate("document.querySelector('.annot-layer')"
                   ".getBoundingClientRect().width")
    a.mouse.move(x, y)
    a.mouse.down()
    for k in range(1, 11):
        a.mouse.move(x + 20 * k, y)
        b.keyboard.type("z")
        b.wait_for_timeout(60)
    a.mouse.up()
    a.wait_for_timeout(900)
    at = a.evaluate(PLACES)["o00"]
    assert abs(at[0] - (8 + 200 / w * 100)) < 2, at
    assert abs(at[1] - 10) < 2, at
    # and what he typed meanwhile is here now
    _has(a, 0, 2, "S0 box 2" + "z" * 10)


def test_a_first_setting_arrives_as_a_change(two):
    """Bold, a page size, a colour: what was not set before. My undo steps
    and my selection are still there after it."""
    a, b = two
    _click(a, 0)
    _nudge(a)
    b.evaluate("document.querySelector('.rbn-tab[data-tab=design]').click()")
    b.wait_for_timeout(200)
    b.evaluate("document.querySelector('#page-strip .page-tile"
               "[data-page=\"4x3\"]').click()")
    a.wait_for_function("()=>SemApp.deckPres().page==='4x3'", timeout=4000)
    a.wait_for_timeout(200)
    r = a.evaluate("()=>{const r=document.querySelector('.deck-stage .slide')"
                   ".getBoundingClientRect();return r.width/r.height}")
    assert abs(r - 4 / 3) < 0.02
    assert a.evaluate(SELECTED) == ["S0 box 0"]
    a.keyboard.press("Control+z")
    a.wait_for_timeout(400)
    assert a.evaluate(PLACES)["o00"] == [8, 10]
    assert a.evaluate("SemApp.deckPres().page") == "4x3"
