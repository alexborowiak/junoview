# ruff: noqa: F811
"""A text box's own settings have their own entry point, in a browser.

"Text box" (PowerPoint's name, Format Shape > Text Box) holds where the
words sit, AutoFit and columns. Paragraph keeps the level, the box's
indent and the curve. The Style tab still fits one row at 1300 CSS px.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 40, "html": "Some words"}]}]

HEADS = """(id)=>[...document.querySelectorAll('#'+id+' .hd-lab')]
  .filter(h=>!h.hidden).map(h=>h.textContent.trim().toLowerCase())"""

ROW = """(()=>{
  const grps=[...document.querySelectorAll('#edit-tools .rbn-grp')]
    .filter(g=>g.getClientRects().length);
  return new Set(grps.map(g=>Math.round(g.getBoundingClientRect().top))).size;
})()"""


def pick_text(pg):
    box = pg.evaluate("(()=>{const e=[...document.querySelectorAll("
                      "'.annot-layer .an-item')].find(e=>/Some words/"
                      ".test(e.textContent));const r=e.getBoundingClientRect();"
                      "return [r.x+r.width/2,r.y+r.height/2];})()")
    pg.mouse.click(box[0], box[1])
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('rbn-tab-style')&&"
                "document.getElementById('rbn-tab-style').click()")
    pg.wait_for_timeout(400)


def test_text_box_holds_the_box_settings(open_deck):
    pg = open_deck(DECK)
    pick_text(pg)
    assert pg.evaluate("!document.getElementById('fmt-boxwrap').hidden")
    pg.evaluate("document.getElementById('fmt-box').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(HEADS, "fmt-box-menu") == [
        "vertical alignment", "autofit", "columns"]
    # a pick works from its new place: middle, and the window stays open
    pg.evaluate("""[...document.querySelectorAll('#fmt-para-va button')]
      .find(b=>/middle/i.test(b.textContent)).click()""")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.getElementById('fmt-box-menu').hidden")
    assert pg.evaluate("""[...document.querySelectorAll('#fmt-para-va button')]
      .find(b=>/middle/i.test(b.textContent)).getAttribute('aria-pressed')"""
                       ) == "true"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.evaluate("document.getElementById('fmt-para').click()")
    pg.wait_for_timeout(300)
    heads = pg.evaluate(HEADS, "fmt-para-menu")
    assert "curve" in heads
    assert not {"vertical alignment", "autofit", "columns"} & set(heads)


@pytest.mark.parametrize("width", [1320, 1280, 1200, 1100])
def test_the_style_tab_still_fits_one_row(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 800})
    pg.wait_for_timeout(500)
    pick_text(pg)
    pg.wait_for_timeout(500)
    assert pg.evaluate(ROW) == 1
