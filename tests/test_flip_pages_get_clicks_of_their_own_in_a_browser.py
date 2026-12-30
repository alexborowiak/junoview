# ruff: noqa: F811
"""A flip book's page turns are rows of the Animation pane's list and move
like any other, so another animation can go between two pages."""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    open_deck,
)

FRAMES = [{"src": WIDE}, {"src": SQUARE}, {"src": WIDE}]
SLIDE = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 2, "y": 2, "w": 6, "h": 6, "src": SQUARE},
    {"k": "text", "x": 60, "y": 10, "w": 30, "h": 8, "text": "First",
     "anim": {"type": "appear", "order": 0}},
    {"k": "flip", "x": 10, "y": 20, "w": 40, "h": 40, "fid": "a",
     "frames": FRAMES, "anim": {"type": "appear", "order": 1}},
    {"k": "text", "x": 60, "y": 40, "w": 30, "h": 8, "text": "Last",
     "anim": {"type": "appear", "order": 2}},
]}]

ROWS = """()=>[...document.querySelectorAll('#animpane-body .anim-step')]
  .map(r=>r.textContent.replace(/\\s+/g,' ').trim())"""


def _press(pg, row_has, label):
    pg.evaluate("""([has,lab])=>{const r=[...document.querySelectorAll(
      '#animpane-body .anim-step')].find(x=>x.textContent.includes(has));
      const b=[...r.querySelectorAll('button')].find(
        x=>x.textContent.trim()===lab);
      if(!b) throw new Error('no '+lab+' on '+r.textContent);
      b.click();}""", [row_has, label])
    pg.wait_for_timeout(400)


def test_a_page_moves_past_another_click_and_back_to_its_book(open_deck):
    pg = open_deck(SLIDE)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_selector("#animpane-body .anim-step")
    # the pages follow the book's click as a run; each says it is the next
    rows = pg.evaluate(ROWS)
    assert any("Next" in r for r in rows), rows
    # every turn is a row of the list, with the moves every click has
    assert any(r.startswith("4") and "Picture 3" in r and "Earlier" in r
               for r in rows), rows
    # the last page goes after "Last": the two clicks swap
    _press(pg, "Picture 3", "↓ Later")
    annots = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert annots[2]["pgAt"] == [2, 4], annots[2]
    assert annots[3]["anim"]["order"] == 3
    # and back to a run after the book
    _press(pg, "Picture 2", "↺ Pages back together")
    assert "pgAt" not in pg.evaluate("SemApp.deckPres().slides[0].annots[2]")


SQUARE_NOW = """()=>{const f=document.querySelector('.an-flip .an-flipimg');
  return !!f&&f.naturalWidth>0&&f.naturalWidth<f.naturalHeight*1.5;}"""


def test_a_show_turns_each_page_on_its_own_click(open_deck):
    """First, the book, page 2, Last, page 3: Last arrives between the
    two page turns."""
    slide = [dict(SLIDE[0], annots=[dict(a) for a in SLIDE[0]["annots"]])]
    slide[0]["annots"][2]["pgAt"] = [2, 4]
    slide[0]["annots"][3]["anim"] = {"type": "appear", "order": 3}
    pg = open_deck(slide)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1200)
    seen = []
    for _ in range(5):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
        seen.append(pg.evaluate(SQUARE_NOW))
    # page 2 (the square figure) on the third click, still up on the fourth
    # (Last arriving), and page 3 (wide again) on the fifth
    assert seen[2:] == [True, True, False], seen


SIZE_NOW = """()=>{const f=document.querySelector(
  '#deck-stage .an-flip .an-flipimg');
  return f?(f.naturalWidth<f.naturalHeight*1.5?'square':'wide'):null;}"""
END = {"layout": "blank", "sid": "s1", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 40, "text": "The next slide"}]}


def _presses(pg, n):
    """what page the book is on, now and after each of n clicks"""
    got = [pg.evaluate(SIZE_NOW)]
    for _ in range(n):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(400)
        got.append(pg.evaluate(SIZE_NOW))
    return got


def test_with_the_animations_skipped_the_pages_still_turn(open_deck):
    """there are no clicks for the pages to have then, so they are turned
    one after another, as in a book that was never split"""
    s = [dict(SLIDE[0], annots=[dict(a) for a in SLIDE[0]["annots"]]), END]
    s[0]["annots"][2]["pgAt"] = [2, 4]
    s[0]["annots"][3]["anim"] = {"type": "appear", "order": 3}
    pg = open_deck(s)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1000)
    pg.keyboard.press("a")
    pg.wait_for_timeout(400)
    assert _presses(pg, 3) == ["wide", "square", "wide", None]


def test_a_book_that_leaves_turns_its_pages_first(open_deck):
    """one there from the start, that goes on a click: its pages come before
    that click, in the show and in the pane"""
    s = [dict(SLIDE[0], annots=[dict(a) for a in SLIDE[0]["annots"]]), END]
    s[0]["annots"][2] = {k: v for k, v in s[0]["annots"][2].items()
                         if k != "anim"} | {"out": 2}
    s[0]["annots"][3].pop("anim")
    pg = open_deck(s)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_selector("#animpane-body .anim-step")
    rows = pg.evaluate(ROWS)
    assert [r[0] for r in rows] == ["1", "2", "3", "4"], rows
    assert "Picture 2" in rows[1] and "Picture 3" in rows[2], rows
    # the first page has nowhere earlier to go but before First, and the
    # last none later: the book is gone after it
    _press(pg, "Picture 2", "↑ Earlier")
    assert pg.evaluate("SemApp.deckPres().slides[0].annots[2].pgAt") == [0, 2]
    _press(pg, "Picture 2", "↺ Pages back together")
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1000)
    # First, two pages, the click it fades on, and then the next slide
    assert _presses(pg, 5) == ["wide", "wide", "square", "wide", "wide", None]
