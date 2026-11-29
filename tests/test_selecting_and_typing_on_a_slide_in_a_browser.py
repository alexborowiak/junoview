"""A slide's selection box and its text boxes, used the way a person uses
them, in a real Chromium.

* A drag begun on the dark beside the slide draws its box from where the
  press was, not pinned to the slide's edge, so something that touches the
  edge or hangs over it (a picture bled to the edge, an object parked
  beside the slide) can be inside it. A thing is taken when the box is all
  the way round it.
* A character typed with one text box selected is that box's first letter,
  not a plain key of the editor: "My talk title" typed at a title just
  clicked must write the text, not switch the guides, rulers and grid.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

SLIDE = """() => {const r=document.querySelector('#deck-stage .slide')
  .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}"""

BAND = """() => {const b=document.querySelector('.an-marquee');
  if(!b) return null;const r=b.getBoundingClientRect();
  return [Math.round(r.left),Math.round(r.top),Math.round(r.right),
    Math.round(r.bottom)];}"""

PICKED = """() => [...document.querySelectorAll(
  '#deck-stage .slide .an-item.sel')].map(e=>+e.dataset.idx)"""

TOGGLES = """() => ['vw-rulers','vw-grid','vw-guides'].map(
  i=>document.getElementById(i).getAttribute('aria-pressed'))"""


def _new_talk(pg, annots):
    """A blank presentation whose first slide holds `annots`."""
    pg.evaluate("SemApp.deckNew()")
    time.sleep(1.5)
    pg.keyboard.press("Enter")       # the question a new file asks: Create
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    # ...drawn by going to a second slide and back
    pg.evaluate("""(an) => {const p=SemApp.deckPres();
      p.slides[0].layout='blank';p.slides[0].annots=an;
      p.slides.push({layout:'blank',panes:[],annots:[]});}""", annots)
    pg.evaluate("SemApp.deckGo(1)")
    time.sleep(0.6)
    pg.evaluate("SemApp.deckGo(0)")
    time.sleep(0.8)


def test_the_selection_box_starts_where_the_press_was_off_the_slide(page):
    pg, _ctx, _errors = page
    # one box touching the slide's left edge, one hanging over the top
    _new_talk(pg, [
        {"k": "text", "x": 0, "y": 30, "w": 30, "h": 12, "text": "At the edge"},
        {"k": "text", "x": 40, "y": -2, "w": 30, "h": 12, "text": "Over the top"},
        {"k": "text", "x": 50, "y": 60, "w": 30, "h": 12, "text": "Inside"}])
    left, top, right, bottom = pg.evaluate(SLIDE)
    assert left > 12 and top > 30, "room beside the slide to press on"
    x0, y0 = left - 10, top - 24     # above the box that hangs over the top
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    pg.mouse.move(x0 + 80, y0 + 80, steps=5)
    pg.mouse.move(right - 20, bottom - 20, steps=8)
    time.sleep(0.2)
    band = pg.evaluate(BAND)
    assert band, "a selection box is being drawn"
    assert abs(band[0] - x0) <= 2 and abs(band[1] - y0) <= 2, (
        "the box starts where the press was, off the slide", band, x0, y0)
    pg.mouse.up()
    time.sleep(0.4)
    assert sorted(pg.evaluate(PICKED)) == [0, 1, 2], (
        "the boxes at and over the edge are inside it too")
    # ...and one drawn back out past the edge
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    pg.mouse.move(left + (right - left) * 0.36, top + (bottom - top) * 0.5)
    pg.mouse.down()
    pg.mouse.move(left + 40, top + 100, steps=5)
    pg.mouse.move(left - 12, top + (bottom - top) * 0.2, steps=6)
    time.sleep(0.2)
    band = pg.evaluate(BAND)
    assert band and band[0] < left - 8, ("it follows the pointer out", band)
    pg.mouse.up()
    time.sleep(0.4)
    assert pg.evaluate(PICKED) == [0], pg.evaluate(PICKED)


def test_typing_with_a_text_box_selected_types_in_the_box(page):
    pg, _ctx, _errors = page
    _new_talk(pg, [
        {"k": "text", "x": 10, "y": 20, "w": 60, "h": 12, "text": "Sea ice"},
        {"k": "rect", "x": 10, "y": 60, "w": 20, "h": 20},
        {"k": "arrow", "x1": 50, "y1": 70, "x2": 80, "y2": 70}])
    before = pg.evaluate(TOGGLES)
    c = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .slide .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)
    assert pg.evaluate(PICKED) == [0]
    assert not pg.evaluate("document.activeElement.isContentEditable"), (
        "one click selects the box; it is not open yet")
    pg.keyboard.type(" grows hard", delay=0)      # r, g, h among the letters
    time.sleep(0.5)
    assert pg.evaluate("document.activeElement.isContentEditable")
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots[0].text") == (
        "Sea ice grows hard")
    assert pg.evaluate(TOGGLES) == before, "no ruler, grid or guide switched"
    # a rectangle takes words as a text box does: a letter typed with it
    # selected is typed in it (it is a text box that wears the shape from
    # then on), and no ruler is switched
    c = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .slide .an-item[data-idx="1"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)
    assert pg.evaluate(PICKED) == [1]
    pg.keyboard.press("r")
    time.sleep(0.5)
    assert pg.evaluate("document.activeElement.isContentEditable")
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    shape = pg.evaluate("SemApp.deckPres().slides[0].annots[1]")
    assert (shape["k"], shape["text"], bool(shape["shape"])) == (
        "text", "r", True), shape
    assert pg.evaluate(TOGGLES) == before, "no ruler switched from a shape"
    # an arrow takes no words: R is still Rulers there
    c = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .slide .an-item[data-idx="2"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)
    assert pg.evaluate(PICKED) == [2]
    pg.keyboard.press("r")
    time.sleep(0.4)
    after = pg.evaluate(TOGGLES)
    assert after[0] != before[0], "R with an arrow selected is Rulers"
    pg.keyboard.press("r")
    time.sleep(0.3)
    # Delete with the text box selected still deletes the box
    c = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .slide .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+4];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)
    pg.keyboard.press("Delete")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.map(a=>a.text"
                       "||a.k)") == ["r", "arrow"]
