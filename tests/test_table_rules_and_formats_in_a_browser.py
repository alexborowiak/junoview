# ruff: noqa: F811
"""A table column's formats and colour rules, in a browser.

Driven through the Columns pane: Percent reads 0.25 as 25%; a two-colour
scale paints low to high; Between with the text colour colours the words; a
column of words gets Contains, and Bold makes the matching cells bold.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17.78, "src": SQUARE},
    {"k": "table", "x": 8, "y": 10, "w": 60, "h": 40, "grid": 1, "thead": 1,
     "rows": [["Site", "Share", "Count"], ["North", "0.25", "10"],
              ["South failed", "0.5", "20"], ["East", "0.75", "40"]]}]}]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")


def _pane(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer .an-item[data-idx=\"1\"]')"
                     ".getBoundingClientRect();return [r.x+r.width-6,r.y+6]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('fmt-table').click()")
    pg.wait_for_selector("#tablepane-body .tp-btn", state="visible")


def _btn(pg, words, nth=0):
    pg.evaluate("""([w,n])=>{const b=Array.from(document.querySelectorAll(
      '#tablepane-body .tp-btn')).filter(x=>x.textContent.trim()===w)[n];
      b.click();}""", [words, nth])
    pg.wait_for_timeout(250)


def _cells(pg, col):
    return pg.evaluate("""c=>Array.from(document.querySelectorAll(
      '#deck-stage .an-item[data-idx="1"] td[data-c="'+c+'"]')).map(td=>[
      td.textContent.trim(),td.style.background,td.style.color,
      td.style.fontWeight])""", col)


def test_formats_and_rules_through_the_columns_pane(open_deck):
    pg = open_deck(DECK)
    _pane(pg)
    # column 2, Share: Percent
    _btn(pg, "Share")
    _btn(pg, "Percent")
    assert [c[0] for c in _cells(pg, 1)] == ["25%", "50%", "75%"]
    # a two-colour scale, low to high
    _btn(pg, "Two colours")
    rule = pg.evaluate(SLIDES + "[0].annots[1].rules[1]")
    assert rule["kind"] == "scale2" and rule["color2"] == "#f0a848"
    bgs = [c[1] for c in _cells(pg, 1)]
    assert bgs[0] != bgs[2] and all(b.startswith("rgb(") for b in bgs)
    # column 3, Count: Between 15 and 50, in the text colour
    _btn(pg, "Count")
    _btn(pg, "Between")
    pg.evaluate("""(()=>{const f=Array.from(document.querySelectorAll(
      '#tablepane-body .tp-in'));const a=f.find(i=>i.placeholder==='from'),
      b=f.find(i=>i.placeholder==='to');a.value='15';
      a.dispatchEvent(new Event('change'));})()""")
    pg.wait_for_timeout(250)
    pg.evaluate("""(()=>{const b=Array.from(document.querySelectorAll(
      '#tablepane-body .tp-in')).find(i=>i.placeholder==='to');b.value='50';
      b.dispatchEvent(new Event('change'));})()""")
    pg.wait_for_timeout(250)
    _btn(pg, "Text colour")
    rule = pg.evaluate(SLIDES + "[0].annots[1].rules[2]")
    assert (rule["kind"], rule["at"], rule["to"], rule["fx"]) == (
        "between", "15", "50", "ink")
    c3 = _cells(pg, 2)
    assert c3[0][2] == "" or c3[0][2] != c3[1][2]   # 10 is not in it
    assert c3[1][2] and c3[2][2] and not c3[1][1]  # 20 and 40, words only
    # column 1, Site (words): Contains "failed", in bold
    _btn(pg, "Site")
    _btn(pg, "Contains")
    pg.evaluate("""(()=>{const i=document.querySelector('#tablepane-body
      .tp-in.tp-wide');i.value='failed';i.dispatchEvent(new Event('change'));
      })()""".replace("\n      .tp-in", " .tp-in"))
    pg.wait_for_timeout(250)
    _btn(pg, "Bold")
    c1 = _cells(pg, 0)
    assert c1[1][3] == "700" and c1[0][3] in ("", "400")
    shot = os.environ.get("JV_SHOT")
    if shot:
        pg.screenshot(path=shot)
