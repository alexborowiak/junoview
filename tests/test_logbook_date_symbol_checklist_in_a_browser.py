"""A logbook's Insert menu has Date & time, Symbol and Checklist.

Driven in a real Chromium: a date and a symbol typed in at the caret (one
Ctrl+Z each), an entry stamp as its own heading, and a checklist applied to
two paragraphs, ticked by clicking a box, and removed again.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time
from datetime import date

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>[p.textContent,p.getAttribute('data-st')||''])"""


def _menu_pick(pg, door, menu, pick_js):
    # the door is on the Insert tab, as a person reaches it
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-images'))")
    time.sleep(0.2)
    pg.evaluate(f"document.getElementById('{door}').dispatchEvent("
                "new MouseEvent('mousedown',{bubbles:true}))")
    pg.evaluate(f"document.getElementById('{door}').click()")
    pg.wait_for_selector(f"#{menu}", state="visible")
    pg.evaluate(pick_js)
    time.sleep(0.4)


def test_date_symbol_stamp_and_checklist(page):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Measured at noon")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Second line")
    time.sleep(0.3)
    # a date at the end of the first line
    _caret_at(pg, 0, len("Measured at noon"))
    pg.keyboard.type(" on ")
    _menu_pick(pg, "lb-date", "lb-date-menu",
               "document.querySelector('#lb-date-menu .dc-mi').click()")
    long = pg.evaluate("new Date().toLocaleDateString(undefined,{day:"
                       "'numeric',month:'long',year:'numeric'})")
    paras = pg.evaluate(PARAS)
    assert paras[0][0] == "Measured at noon on " + long, paras
    # a symbol
    _menu_pick(pg, "lb-symbol", "lb-symbol-menu",
               "[...document.querySelectorAll('#lb-symbol-menu .lb-sym')]"
               ".find(b=>b.textContent==='±').click()")
    assert pg.evaluate(PARAS)[0][0].endswith(long + "±")
    # Ctrl+Z takes the symbol back, alone
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    assert pg.evaluate(PARAS)[0][0].endswith(long)
    # the symbol is remembered as used lately
    pg.evaluate("document.getElementById('lb-symbol').click()")
    time.sleep(0.3)
    assert "used lately" in pg.evaluate(
        "document.getElementById('lb-symbol-menu').textContent").lower()
    pg.keyboard.press("Escape")
    # an entry stamp: a Heading 2 of its own, with today's date
    _caret_at(pg, 1, 0)
    _menu_pick(pg, "lb-date", "lb-date-menu",
               "[...document.querySelectorAll('#lb-date-menu .dc-mi')]"
               ".find(b=>/Entry heading/.test(b.textContent)).click()")
    paras = pg.evaluate(PARAS)
    stamp = [p for p in paras if p[1] == "h2"]
    assert stamp and str(date.today().year) in stamp[0][0], paras
    # the caret is on the empty line after the stamp: two items
    pg.keyboard.type("Buy reagents")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Book the microscope")
    time.sleep(0.3)
    # a checklist on the last two paragraphs
    n = len(pg.evaluate(PARAS))
    pg.evaluate("""() => {const ps=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p');const r=document.createRange();
      r.setStart(ps[ps.length-2],0);r.setEnd(ps[ps.length-1],
      ps[ps.length-1].childNodes.length);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-images'))")
    pg.evaluate("document.getElementById('lb-check').click()")
    time.sleep(0.4)
    paras = pg.evaluate(PARAS)
    assert all(p[0].startswith("☐ ") for p in paras[n - 2:]), paras
    # a click on a box ticks it
    xy = pg.evaluate("""() => {const p=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')].pop();const w=document.createTreeWalker(
      p,4);const t=w.nextNode();const r=document.createRange();
      r.setStart(t,0);r.setEnd(t,1);const b=r.getBoundingClientRect();
      return [b.left+b.width/2,b.top+b.height/2];}""")
    pg.mouse.click(*xy)
    time.sleep(0.4)
    assert pg.evaluate(PARAS)[-1][0].startswith("☑ ")
    # pressed again over boxed paragraphs, Checklist takes the boxes off
    _caret_at(pg, len(pg.evaluate(PARAS)) - 1, 3)
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-images'))")
    pg.evaluate("document.getElementById('lb-check').click()")
    time.sleep(0.4)
    assert not pg.evaluate(PARAS)[-1][0].startswith(("☐", "☑"))
    # an empty line takes a box too, and the words typed follow it
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-check').click()")
    time.sleep(0.4)
    pg.keyboard.type("Write it up")
    time.sleep(0.3)
    assert pg.evaluate(PARAS)[-1][0] == "☐ Write it up"
    # with the caret inside a line, it stays between the same letters
    for _ in range(2):
        pg.keyboard.press("ArrowLeft")
    pg.evaluate("document.getElementById('lb-check').click()")
    time.sleep(0.4)
    pg.keyboard.type("X")
    assert pg.evaluate(PARAS)[-1][0] == "Write it Xup"
    # a highlighted word stays highlighted
    pg.keyboard.press("Shift+ArrowRight")
    pg.keyboard.press("Shift+ArrowRight")
    pg.evaluate("document.getElementById('lb-check').click()")
    time.sleep(0.4)
    assert pg.evaluate("getSelection().toString()") == "up"
    # a tick leaves the caret past the box
    pg.keyboard.press("ArrowRight")
    pg.mouse.click(*pg.evaluate("""() => {
      const p=[...document.querySelectorAll('.lb-body.lb-live .lb-tx p')].pop();
      const t=document.createTreeWalker(p,4).nextNode();
      const r=document.createRange();r.setStart(t,0);r.setEnd(t,1);
      const b=r.getBoundingClientRect();
      return [b.left+b.width/2,b.top+b.height/2];}"""))
    time.sleep(0.4)
    pg.keyboard.type("Z")
    assert pg.evaluate(PARAS)[-1][0] == "☑ ZWrite it Xup"
