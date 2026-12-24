"""A table's totals in a logbook: a cell that is the sum, the average or
the count of the numbers above it, and follows them. What a total says is
a function over the words of the cells above it, run here; the table is
driven in a real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from helpers_js import js_engine, lift_fn
from junoview import assets
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

POUND, MINUS = chr(163), chr(0x2212)


def _run(expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # how a cell's words are read as a number is the sorter's rule (57n2),
    # lifted out of the part that needs a page; the totals only declare
    script = (lift_fn(assets.load("js/deck/57n2-logbook-table-look.js"),
                      "lbTblNum")
              + "\n" + assets.load("js/deck/57n7-logbook-table-totals.js")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def _calc(kind: str, cells: list[str]) -> str:
    return _run("lbSumCalc(" + json.dumps(kind) + "," + json.dumps(cells)
                + ")")


def test_a_total_is_written_as_the_numbers_above_it_are():
    money = [POUND + "1,200.50", POUND + "800.25", "", "n/a", POUND + "99.25"]
    assert _calc("sum", money) == POUND + "2,100.00"
    assert _calc("max", money) == POUND + "1,200.50"
    assert _calc("min", money) == POUND + "99.25"
    assert _calc("count", money) == "3"
    # an average has one more place than its numbers, unless it comes out even
    assert _calc("mean", ["1", "2"]) == "1.5"
    assert _calc("mean", ["1", "2", "3"]) == "2"
    assert _calc("mean", ["1", "2", "2"]) == "1.7"
    # tenths add up as tenths
    assert _calc("sum", ["0.1", "0.2"]) == "0.3"
    # a unit every number has is the total's; a unit only some have is not
    assert _calc("sum", ["12 km", "8 km"]) == "20 km"
    assert _calc("sum", ["40%", "35%"]) == "75%"
    assert _calc("sum", ["12 km", "8 m"]) == "20"
    assert _calc("sum", [POUND + "5", "$5"]) == "10"
    # a minus sign, as typed or as typeset
    assert _calc("sum", ["-5", MINUS + "2.5", "10"]) == "2.5"
    assert _calc("sum", [POUND + "5", "-" + POUND + "8"]) == "-" + POUND + "3"


def test_no_numbers_above_is_no_total():
    assert _calc("sum", ["", "none", "to follow"]) == ""
    assert _calc("mean", []) == ""
    assert _calc("count", ["a", "b"]) == "0"
    assert _run("[lbSumKind('sum'),lbSumKind('median'),lbSumKind('')]") \
        == ["sum", "", ""]


def test_the_part_its_door_and_the_cell_that_says_so():
    assert "57n7-logbook-table-totals" in assets.DECK_PARTS
    deck = assets.load("html/deck.html")
    assert 'class="dbtn rbn-sm lb-tbl-tool" id="lb-tb-total" hidden' in deck
    # a cell's span keeps `data-sum` through the one way words are let in
    assert "o['data-sum']=v;" in assets.load("js/deck/20-notes-and-tables.js")
    assert "if(txc&&lbSumSync(txc)) lbSettleSoon(0);" in assets.load(
        "js/deck/57h-logbook.js")


CELLS = """() => [...document.querySelectorAll(
  '.lb-body.lb-live .lb-tx p[data-tbl]')].map(p=>
  [...p.querySelectorAll(':scope > span[data-td]')].map(c=>
    c.textContent.replace(/\\u200b/g,'')
    +(c.hasAttribute('data-sum')?' <'+c.getAttribute('data-sum')+'>':'')))"""

IN_CELL = """([r,c]) => {const p=document.querySelectorAll(
  '.lb-body.lb-live .lb-tx p[data-tbl]')[r],
  e=p.querySelectorAll(':scope > span[data-td]')[c],
  tx=document.querySelector('.lb-body.lb-live .lb-tx');
  const rg=document.createRange();rg.selectNodeContents(e);
  const last=e.lastChild;if(last&&last.nodeName==='BR') rg.setEndBefore(last);
  rg.collapse(false);tx.focus();
  const s=getSelection();s.removeAllRanges();s.addRange(rg);}"""


def _total(pg, kind):
    pg.evaluate("document.getElementById('lb-tb-total').click()")
    time.sleep(0.4)
    pg.evaluate("(k) => document.querySelector("
                "'.lb-tblsum [data-sum=\"'+k+'\"]').click()", kind)
    time.sleep(0.8)


@browser
def test_a_total_follows_the_numbers_above_it(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Costs", delay=0)
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("[...document.querySelectorAll('.lb-tblg-c')].find(c=>"
                "c.dataset.r==='5'&&c.dataset.c==='2').click()")
    time.sleep(0.8)
    for word in ("Item", "Cost", "Fuel", POUND + "1,200.50", "Crew",
                 POUND + "800.25", "Food", POUND + "99.25", "Total"):
        pg.keyboard.type(word, delay=0)
        pg.keyboard.press("Tab")
    time.sleep(0.6)
    _total(pg, "sum")
    assert pg.evaluate(CELLS)[4] == ["Total", POUND + "2,100.00 <sum>"]
    assert pg.evaluate("document.getElementById('deck-toast').textContent") \
        == ("Sum of the 3 numbers above: " + POUND + "2,100.00. It follows "
            "them as they change")
    # the header row is no number of the column, and the saved words say
    # which cell is the total
    assert 'data-sum="sum"' in _deck(pg, "p.flow.html")
    assert _deck(pg, "p.flow.text").rstrip("\n").split("\n")[-1] \
        == "Total\t" + POUND + "2,100.00"
    # a number above is changed: the total is, too
    pg.evaluate(IN_CELL, [2, 1])
    for _ in range(7):
        pg.keyboard.press("Backspace")
    pg.keyboard.type(POUND + "1,000.00", delay=0)
    time.sleep(1.2)
    assert pg.evaluate(CELLS)[4] == ["Total", POUND + "2,299.75 <sum>"]
    # ...in the words the file keeps as on the page
    kept = _deck(pg, "p.flow.text").rstrip(chr(10)).split(chr(10))[-1]
    assert kept == "Total" + chr(9) + POUND + "2,299.75"
    # a row put in above it is counted as soon as it has a number
    pg.evaluate(IN_CELL, [3, 1])
    pg.evaluate("document.querySelector('.lb-tbl-tool[data-op=row-below]')"
                ".click()")
    time.sleep(0.6)
    pg.keyboard.type(POUND + "0.25", delay=0)
    time.sleep(1.2)
    assert pg.evaluate(CELLS)[5] == ["Total", POUND + "2,300.00 <sum>"]
    # the average instead, from the same menu
    pg.evaluate(IN_CELL, [5, 1])
    _total(pg, "count")
    assert pg.evaluate(CELLS)[5] == ["Total", "4 <count>"]
    # typed over, the cell is an ordinary cell again
    pg.evaluate(IN_CELL, [5, 1])
    pg.keyboard.type("0", delay=0)
    time.sleep(1.2)
    assert pg.evaluate(CELLS)[5] == ["Total", "40"]
    assert "data-sum" not in _deck(pg, "p.flow.html")
    assert not errors, errors


@browser
def test_a_subtotal_is_not_counted_in_the_total_under_it(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("[...document.querySelectorAll('.lb-tblg-c')].find(c=>"
                "c.dataset.r==='6'&&c.dataset.c==='1').click()")
    time.sleep(0.8)
    for word in ("Days", "2", "3"):
        pg.keyboard.type(word, delay=0)
        pg.keyboard.press("Tab")
    time.sleep(0.4)
    _total(pg, "sum")                      # a subtotal: 5
    pg.evaluate(IN_CELL, [4, 0])
    pg.keyboard.type("10", delay=0)
    pg.evaluate(IN_CELL, [5, 0])
    time.sleep(0.4)
    _total(pg, "sum")                      # the total: 2 + 3 + 10
    cells = [r[0] for r in pg.evaluate(CELLS)]
    assert cells == ["Days", "2", "3", "5 <sum>", "10", "15 <sum>"]
    assert not errors, errors


@browser
def test_a_row_of_totals_stays_at_the_foot_when_the_table_is_sorted(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("[...document.querySelectorAll('.lb-tblg-c')].find(c=>"
                "c.dataset.r==='5'&&c.dataset.c==='2').click()")
    time.sleep(0.8)
    for word in ("Item", "Days", "Fuel", "7", "Crew", "30", "Food", "12",
                 "Total"):
        pg.keyboard.type(word, delay=0)
        pg.keyboard.press("Tab")
    time.sleep(0.4)
    _total(pg, "sum")
    pg.evaluate(IN_CELL, [1, 0])
    pg.evaluate("document.getElementById('lb-tb-sort-az').click()")
    time.sleep(0.8)
    assert pg.evaluate(CELLS) == [["Item", "Days"], ["Crew", "30"],
                                  ["Food", "12"], ["Fuel", "7"],
                                  ["Total", "49 <sum>"]]
    # by the numbers, largest first: the total is not one of them
    pg.evaluate(IN_CELL, [1, 1])
    pg.evaluate("document.getElementById('lb-tb-sort-za').click()")
    time.sleep(0.8)
    assert [r[1] for r in pg.evaluate(CELLS)] == ["Days", "30", "12", "7",
                                                  "49 <sum>"]
    assert not errors, errors
