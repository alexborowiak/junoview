# ruff: noqa: F811
"""A flip book's arrows stay off the figure; Click sides has no buttons."""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    _blank,
    _click,
    open_deck,
)

FRAMES = [{"src": WIDE}, {"src": SQUARE}, {"src": WIDE}]
BOOKS = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 2, "y": 2, "w": 6, "h": 6, "src": SQUARE},
    {"k": "flip", "x": 10, "y": 10, "w": 40, "h": 40, "fid": "a",
     "frames": FRAMES},
    {"k": "flip", "x": 55, "y": 60, "w": 40, "h": 38, "fid": "b",
     "frames": FRAMES},
]}]

BAR = """(i=>{const f=document.querySelector(
  '.annot-layer .an-flip[data-idx="'+i+'"]'),b=f.querySelector('.an-flipbar');
  const r=f.getBoundingClientRect(),q=b.getBoundingClientRect();
  return {below:q.top>=r.bottom-0.5,above:q.bottom<=r.top+0.5};})"""
AT = "(i=>SemApp.deckPres().slides[0].annots[i].at||0)"


def _side(pg, i, frac):
    return pg.evaluate("""([i,f])=>{const r=document.querySelector(
      '.annot-layer .an-flip[data-idx="'+i+'"]').getBoundingClientRect();
      return [r.x+r.width*f,r.y+r.height/2];}""", [i, frac])


def test_the_arrows_sit_off_the_figure(open_deck):
    pg = open_deck(BOOKS)
    pg.wait_for_selector(".an-flipbar")
    assert pg.evaluate(BAR, 1) == {"below": True, "above": False}
    # at the foot of the slide there is no room below, so above
    assert pg.evaluate(BAR, 2) == {"below": False, "above": True}


def test_click_sides_turns_the_page_and_shows_no_buttons(open_deck):
    pg = open_deck(BOOKS)
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]')"
                ".click()")
    pg.wait_for_timeout(300)
    assert pg.inner_text("#fmt-flip-sides").strip() == "Click sides"
    pg.click("#fmt-flip-sides")
    pg.wait_for_timeout(400)
    book = pg.evaluate("SemApp.deckPres().slides[0].annots[1]")
    assert book.get("fside") == 1 and "fbtn" not in book
    assert pg.get_attribute("#fmt-flip-sides", "aria-pressed") == "true"
    assert pg.locator('.an-flip[data-idx="1"] .an-flipbar').count() == 0
    assert pg.locator('.an-flip[data-idx="1"] .an-flipnav').count() == 0

    # in the editor, a click on the selected book's right half turns it
    pg.mouse.move(*_side(pg, 1, 0.8))
    assert pg.evaluate("document.querySelector('.an-flip[data-idx=\"1\"]')"
                       ".style.cursor") == "e-resize"
    pg.mouse.click(*_side(pg, 1, 0.8))
    pg.wait_for_timeout(400)
    assert pg.evaluate(AT, 1) == 1
    pg.mouse.click(*_side(pg, 1, 0.2))
    pg.wait_for_timeout(400)
    assert pg.evaluate(AT, 1) == 0

    # the Pages pane's chooser reads the same setting
    pg.click("#fmt-flip-pages")
    pg.wait_for_timeout(300)
    assert pg.eval_on_selector("#fp-nav", "e=>e.value") == "side"

    # and in a show the halves step without advancing the slide
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1300)
    pg.mouse.click(*_side(pg, 1, 0.8))
    pg.wait_for_timeout(500)
    assert pg.evaluate(
        "document.querySelector('.an-flip[data-idx=\"1\"]')"
        ".classList.contains('an-flipside')")
    assert pg.evaluate("(()=>{const f=document.querySelector("
                       "'.an-flip[data-idx=\"1\"] .an-flipimg');"
                       "return f&&f.naturalWidth<f.naturalHeight*1.5})()")
