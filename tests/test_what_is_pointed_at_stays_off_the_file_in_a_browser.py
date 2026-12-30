"""A colour or an option under the pointer is on the page and not in the file,
in a real Chromium.

Pointing at a swatch, or at a drawn option such as a line's weight, shows it
on the selected object, and leaving shows what is there. The file has only
what was chosen, all the while: a save with the pointer on a swatch writes the
object's own colour, and an object moved by the arrow keys with the pointer
still on the colour just clicked stays where it was moved to.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium, need_browser

BOX, ARROW, WORDS = 0, 1, 2
TALK = [{"name": "talk", "slides": [
    {"layout": "blank", "panes": [], "sid": "s1", "annots": [
        {"k": "rect", "oid": "box", "x": 10, "y": 12, "w": 20, "h": 20,
         "color": "#39a9c0", "sw": 2},
        {"k": "arrow", "oid": "line", "x1": 45, "y1": 20, "x2": 80, "y2": 25,
         "color": "#ff6b57", "sw": 2},
        {"k": "text", "oid": "words", "x": 20, "y": 60, "w": 40, "h": 16,
         "text": "Hello", "size": 5}]}]}]
#: object `i` as the file has it now
MODEL = "i=>JSON.parse(JSON.stringify(SemApp.deckPres().slides[0].annots[i]))"
INK = ("()=>getComputedStyle(document.querySelector('#deck-stage .annot-layer"
       " .an-item[data-idx=\"2\"] .an-tx')).color")
WEIGHT = ("()=>parseFloat(getComputedStyle(document.querySelector("
          "'#deck-stage .annot-layer .an-arrow-line')).strokeWidth)")
MIDDLE = """s=>{const e=document.querySelector(s);
  e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2];}"""
AWAY = (1200, 780)


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


@pytest.fixture()
def pg(browser, tmp_path):
    with app(browser, tmp_path, TALK, width=1700, height=900) as page:
        page.folder = tmp_path
        yield page


def _at(pg, selector: str) -> None:
    """The pointer comes to the middle of it."""
    pg.mouse.move(*pg.evaluate(MIDDLE, selector))
    pg.wait_for_timeout(250)


def _away(pg) -> None:
    pg.mouse.move(*AWAY)
    pg.wait_for_timeout(300)


def _pick(pg, i: int) -> None:
    """Object `i` selected, and the Style tab up."""
    pg.mouse.click(*pg.evaluate(
        MIDDLE, f'#deck-stage .annot-layer .an-item[data-idx="{i}"],'
        f'#deck-stage .annot-layer .an-arrow-hit[data-idx="{i}"]'))
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('rbn-tab-style').click()")
    pg.wait_for_timeout(300)


def _swatch(ref: str) -> str:
    return f'#fmt-txquick .qk-sw[data-c="{ref}"]'


def _press(pg, key: str, times: int = 1) -> None:
    for _ in range(times):
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(200)


def _saved(pg, i: int) -> dict:
    """Object `i` as the last save wrote it."""
    text = (pg.folder / "junoview_project.json").read_text(encoding="utf-8")
    return json.loads(text)["presentations"][0]["slides"][0]["annots"][i]


def test_an_object_moved_with_the_pointer_on_a_colour_stays_moved(pg):
    _pick(pg, WORDS)
    x = pg.evaluate(MODEL, WORDS)["x"]
    pg.mouse.click(*pg.evaluate(MIDDLE, _swatch("@warm")))
    pg.wait_for_timeout(300)
    _press(pg, "ArrowRight", 3)
    moved = pg.evaluate(MODEL, WORDS)
    assert moved["x"] > x and moved["color"] == "@warm"
    _away(pg)
    assert pg.evaluate(MODEL, WORDS) == moved
    # pointed at only: the colour goes, the move stays
    warm = pg.evaluate(INK)
    _at(pg, _swatch("@calm"))
    assert pg.evaluate(INK) != warm
    _press(pg, "ArrowRight", 2)
    _away(pg)
    after = pg.evaluate(MODEL, WORDS)
    assert after["x"] > moved["x"] and after["color"] == "@warm"
    assert pg.evaluate(INK) == warm


def test_a_save_has_no_colour_that_was_only_pointed_at(pg):
    _pick(pg, WORDS)
    own = pg.evaluate(INK)
    _press(pg, "ArrowRight")          # something to save
    _at(pg, _swatch("@warm"))
    assert pg.evaluate(INK) != own    # on the page
    assert not pg.evaluate(MODEL, WORDS).get("color")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1200)
    here = pg.evaluate(MODEL, WORDS)
    assert _saved(pg, WORDS)["x"] == here["x"]
    assert not _saved(pg, WORDS).get("color")
    _away(pg)
    assert pg.evaluate(INK) == own and pg.evaluate(MODEL, WORDS) == here


def test_undo_with_the_pointer_still_on_the_colour(pg):
    """The page shows what Undo went back to, not the swatch under the
    pointer."""
    _pick(pg, WORDS)
    own, was = pg.evaluate(INK), pg.evaluate(MODEL, WORDS)
    pg.mouse.click(*pg.evaluate(MIDDLE, _swatch("@warm")))
    pg.wait_for_timeout(300)
    assert pg.evaluate(INK) != own
    _press(pg, "Control+z")
    assert pg.evaluate(MODEL, WORDS) == was and pg.evaluate(INK) == own


def test_a_drawn_option_is_tried_on_the_page_alone(pg):
    _pick(pg, ARROW)
    was, thin = pg.evaluate(MODEL, ARROW), pg.evaluate(WEIGHT)
    option = '#fmt-sw-menu .sh-opt[data-opt-key="sw:6"]'
    pg.click("#fmt-sw")
    pg.wait_for_timeout(300)
    _at(pg, option)
    assert pg.evaluate(WEIGHT) > thin * 2
    assert pg.evaluate(MODEL, ARROW) == was
    _away(pg)
    assert pg.evaluate(WEIGHT) == thin
    # a click keeps it, and it is one step
    pg.mouse.click(*pg.evaluate(MIDDLE, option))
    pg.wait_for_timeout(300)
    assert pg.evaluate(MODEL, ARROW)["sw"] > was["sw"]
    assert pg.evaluate(WEIGHT) > thin * 2
    _press(pg, "Control+z")
    assert pg.evaluate(MODEL, ARROW) == was and pg.evaluate(WEIGHT) == thin


def test_a_shape_is_tried_on_the_page_alone(pg):
    _pick(pg, BOX)
    was = pg.evaluate(MODEL, BOX)
    drawn = ("()=>document.querySelector('#deck-stage .annot-layer "
             ".an-item[data-idx=\"0\"]').outerHTML")
    square = pg.evaluate(drawn)
    pg.click("#fmt-shape")
    pg.wait_for_timeout(300)
    _at(pg, '#fmt-shape-menu .sh-opt[data-opt-key="sp:ellipse"]')
    assert pg.evaluate(drawn) != square
    assert pg.evaluate(MODEL, BOX) == was
    _press(pg, "Escape")              # the menu closed under the pointer
    assert pg.evaluate(drawn) == square
    assert pg.evaluate(MODEL, BOX) == was
