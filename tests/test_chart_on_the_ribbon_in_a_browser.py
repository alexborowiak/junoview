# ruff: noqa: F811
"""Objects > Chart, and command search finds it, in a browser.

The Objects tab has a Chart button beside Diagram. At common window widths
the tab still fits on one row (the button folds with its group, never wraps).
It opens the gallery of types. With nothing selected, the one picked is
placed with sample numbers, selected, with its numbers open to type over.
With a table selected it is a chart of that table's numbers, beside it.
Typing "chart" in command search finds it and opens the gallery.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "table", "x": 5, "y": 20, "w": 40,
     "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"]]}]}]

ROW = """(()=>{
  const grps=[...document.querySelectorAll('#edit-tools .rbn-grp[data-tab="images"]')]
    .filter(g=>g.getClientRects().length);
  const tops=new Set(grps.map(g=>Math.round(g.getBoundingClientRect().top)));
  const b=document.getElementById('dc-chart');
  const g=b.closest('.rbn-grp');
  return {tops:tops.size,shown:b.getClientRects().length>0,
    folded:g.classList.contains('rbn-folded'),
    words:b.textContent.trim(),icon:!!b.querySelector('svg,i')};
})()"""

@pytest.mark.parametrize("width", [1320, 1280, 1200, 1100])
def test_the_chart_button_sits_on_the_objects_row(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 800})
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(600)
    got = pg.evaluate(ROW)
    assert got["tops"] == 1, got           # never a second row
    assert got["shown"] or got["folded"], got
    assert got["words"] == "Chart" and got["icon"]


def _pick(pg, kind="bar"):
    pg.wait_for_selector("#chart-gallery .ck-tile")
    pg.click(f"#chart-gallery .ck-tile[data-kind='{kind}']")
    pg.wait_for_timeout(500)


ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def test_the_button_places_a_chart_and_opens_its_numbers(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(400)
    n0 = len(pg.evaluate(ANNOTS))
    pg.evaluate("document.getElementById('dc-chart').click()")
    _pick(pg)
    deck = pg.evaluate(ANNOTS)
    assert len(deck) == n0 + 1
    assert deck[-1]["k"] == "chart" and deck[-1]["cats"] == ["A", "B", "C"]
    assert pg.evaluate("!!document.getElementById('chart-data')"
                       "&&!document.getElementById('chart-data').hidden")
    assert pg.evaluate("document.querySelectorAll('.annot-layer .sel').length") \
        == 1
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    # with the table selected: a chart of its numbers, beside it, no dialog
    pg.evaluate("""(()=>{const t=[...document.querySelectorAll(
      '.annot-layer .an-item')].find(e=>e.querySelector('table'));
      const r=t.getBoundingClientRect();
      for(const k of ['mousedown','mouseup','click'])
        t.dispatchEvent(new MouseEvent(k,{bubbles:true,clientX:r.x+5,
          clientY:r.y+5}));})()""")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('dc-chart').click()")
    _pick(pg)
    deck = pg.evaluate(ANNOTS)
    assert deck[-1]["k"] == "chart"
    assert deck[-1]["cats"] == ["alpha", "beta"], deck[-1]
    assert deck[-1]["x"] == 11
    assert not pg.evaluate("!!document.getElementById('chart-data')"
                           "&&!document.getElementById('chart-data').hidden")


def test_command_search_finds_the_chart_and_runs_it(open_deck):
    pg = open_deck(DECK)
    pg.click("#rbn-search-in")
    pg.keyboard.type("chart")
    pg.wait_for_timeout(400)
    first = pg.evaluate("""(()=>{const r=document.querySelector(
      '#rbn-search-list [role=option],#rbn-search-list button,'
      +'#rbn-search-list li');return r?r.textContent:'';})()""")
    assert first.startswith("Chart"), first
    assert "Objects" in first
    pg.keyboard.press("Enter")
    _pick(pg)
    deck = pg.evaluate(ANNOTS)
    assert deck[-1]["k"] == "chart"
