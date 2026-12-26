# ruff: noqa: F811
"""A chart has handles, and its "linked to its table" row works.

drawChart gives a chart the resize and rotate handles every other object
has, so a chart need not be sized by typing W and H. The chart's right-click
row is "Refresh from its table", the chart pane's verb.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "chart", "ct": "bar", "x": 10, "y": 10, "w": 30, "h": 30,
     "cats": ["A", "B"], "series": [{"name": "S", "ys": [1, 2]}]}]}]
MODEL = "(i=>SemApp.deckPres().slides[0].annots[i])"


def test_the_right_click_row_is_a_real_verb():
    out = assets.deck_js()
    assert "row('Linked to its table','',function(){}," not in out
    assert "window.SemDeckChart.refreshNow(ca);" in out
    assert "refreshNow:chartRefreshNow," in out


def test_a_selected_chart_has_handles_and_a_corner_resizes_it(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _click(pg, 1)
    item = ".annot-layer .an-item[data-idx=\"1\"]"
    assert pg.evaluate(f"document.querySelectorAll('{item} .an-resize')"
                       ".length") == 8
    assert pg.evaluate(f"!!document.querySelector('{item} .an-rotate')")
    se = pg.evaluate(f"(r=>[r.x+r.width/2,r.y+r.height/2])(document."
                     f"querySelector('{item} .an-rs-se')"
                     f".getBoundingClientRect())")
    pg.mouse.move(*se)
    pg.mouse.down()
    pg.mouse.move(se[0] + 80, se[1] + 40, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    a = pg.evaluate(MODEL + "(1)")
    assert a["w"] > 30 and a["h"] > 30, a


def test_what_is_typed_in_its_pane_stays_and_it_goes_where_the_hand_goes(
        open_deck):
    """The press on the slide is what ends the typing, and that draws the
    slide again under it."""
    pg = open_deck(DECK)
    _blank(pg)

    def typed(words):
        _click(pg, 1)
        if pg.evaluate("document.getElementById('chartpane').hidden"):
            pg.evaluate("document.getElementById('fmt-chart').click()")
        pg.wait_for_timeout(300)
        pg.click("#chartpane .cp-text >> nth=0")
        pg.keyboard.press("End")
        pg.keyboard.type(words)
    typed("Sales")
    x, y, w = pg.evaluate("""()=>{const e=document.querySelector(
      '.annot-layer .an-item[data-idx="1"]'),r=e.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2,
        e.closest('.annot-layer').getBoundingClientRect().width]}""")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 100, y + 60, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    a = pg.evaluate(MODEL + "(1)")
    assert a["title"] == "Sales"
    assert a["x"] == pytest.approx(10 + 1e4 / w, abs=1.5), a["x"]
    # and with a press beside the page, which closes the pane
    typed(" by year")
    x, y = pg.evaluate("(r=>[r.x-8,r.y+40])(document.querySelector("
                       "'#deck-stage .annot-layer').getBoundingClientRect())")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('chartpane').hidden")
    assert pg.evaluate(MODEL + "(1)")["title"] == "Sales by year"
