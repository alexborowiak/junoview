# ruff: noqa: F811
"""A flip book's page turns can be clicks of their own in the Animation
pane's list, so another animation can go between two pages."""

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


def test_pages_split_into_clicks_and_move_between_others(open_deck):
    pg = open_deck(SLIDE)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_selector("#animpane-body .anim-step")
    # the pages follow the book's click as a run; each says it is the next
    rows = pg.evaluate(ROWS)
    assert any("Next" in r for r in rows), rows
    _press(pg, "Next", "✂ Own clicks")
    book = pg.evaluate("SemApp.deckPres().slides[0].annots[2]")
    assert book["pgAt"] == [2, 3], book
    # every turn is a row of the list now, with the moves every click has
    rows = pg.evaluate(ROWS)
    assert any(r.startswith("4") and "Page 3" in r and "Earlier" in r
               for r in rows), rows
    # the last page goes after "Last": the two clicks swap
    _press(pg, "Page 3", "↓ Later")
    annots = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert annots[2]["pgAt"] == [2, 4], annots[2]
    assert annots[3]["anim"]["order"] == 3
    # and back to a run after the book
    _press(pg, "Page 2", "↺ Back to book")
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
