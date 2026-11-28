"""A logbook's list of abbreviations in a real browser: References ›
Abbreviations makes the list from the text, keeps what is typed in it, and
brings it up to date; the Word file has it with a tab and a hanging indent.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import base64
import io
import os
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_endnotes_and_lists_in_a_browser import SAVED
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TEXT = ("The sea surface temperature (SST) has risen, and ENSO matters. "
        "CMIP6 (Coupled Model Intercomparison Project Phase 6) models show "
        "it, and so does the UK record in PDF. Global climate models (GCMs) "
        "agree with the SST record.")

LINES = """() => [...document.querySelectorAll(
  '.lb-body.lb-live .lb-tx > p[data-st^=abb]')].map(p=>
  [p.dataset.st,(p.querySelector('b')||{}).textContent||'',
   p.textContent.replace((p.querySelector('b')||{}).textContent||'','').trim()])"""

END_OF = """(i) => {const p=document.querySelectorAll(
  '.lb-body.lb-live .lb-tx > p')[i];const r=document.createRange();
  r.selectNodeContents(p);r.collapse(false);const s=getSelection();
  s.removeAllRanges();s.addRange(r);}"""


def _written(pg):
    _new_logbook(pg)
    pg.keyboard.type("Ocean heat", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type(TEXT, delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)


def test_the_list_is_made_from_the_text_and_kept_up_to_date(page):
    pg, _ctx, _errors = page
    _written(pg)
    pg.evaluate("document.getElementById('lb-abbr').click()")
    time.sleep(1.0)
    # A to Z; what everybody reads without help is not listed; the one the
    # text never spells out waits for its words
    assert pg.evaluate(LINES) == [
        ["abbh", "", "Abbreviations"],
        ["abb", "CMIP6", "Coupled Model Intercomparison Project Phase 6"],
        ["abb", "ENSO", ""],
        ["abb", "GCM", "Global climate models"],
        ["abb", "SST", "Sea surface temperature"]]
    # each line is the abbreviation and then its words, in two columns
    left = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx > p[data-st=abb]')].map(p=>{
        const r=document.createRange();r.selectNodeContents(p.lastChild);
        return Math.round(r.getBoundingClientRect().left
          -p.querySelector('b').getBoundingClientRect().left);})""")
    assert left[0] > 60 and left[0] == left[2] == left[3], left
    # typed beside one, and changed by hand beside another
    pg.evaluate(END_OF, 4)
    pg.keyboard.type("El Niño Southern Oscillation", delay=0)
    pg.evaluate(END_OF, 6)
    pg.keyboard.type(" (SST)", delay=0)
    # a new abbreviation in the text, and one no longer in it
    pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx > p')[1];
      const w=document.createTreeWalker(p,4);const t=w.nextNode();
      const at=t.nodeValue.indexOf(' Global climate models');
      const r=document.createRange();r.setStart(t,at);
      r.setEnd(t,t.nodeValue.length);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    pg.keyboard.type(" Ocean heat content (OHC) too, and OHC again.", delay=0)
    time.sleep(0.8)
    pg.evaluate("document.getElementById('lb-abbr').click()")
    time.sleep(1.0)
    assert pg.evaluate(LINES) == [
        ["abbh", "", "Abbreviations"],
        ["abb", "CMIP6", "Coupled Model Intercomparison Project Phase 6"],
        ["abb", "ENSO", "El Niño Southern Oscillation"],
        ["abb", "OHC", "Ocean heat content"],
        ["abb", "SST", "Sea surface temperature (SST)"]]
    # one list, however often the button is pressed
    assert _deck(pg, "(p.flow.html.match(/data-st=\"abbh\"/g)||[]).length") == 1
    # the update is one step of the text's undo
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert [ln[1] for ln in pg.evaluate(LINES)] == ["", "CMIP6", "ENSO",
                                                    "GCM", "SST"]


def test_the_list_is_not_proofread_and_is_counted_with_the_contents(page):
    pg, _ctx, _errors = page
    _written(pg)
    pg.evaluate("document.getElementById('lb-abbr').click()")
    time.sleep(1.0)
    pg.evaluate("document.getElementById('lb-proof').click()")
    time.sleep(1.0)
    found = pg.evaluate("""() => [...document.querySelectorAll(
      '#proofpane .proof-card')].map(c=>c.querySelector('.proof-w')
      .textContent+': '+c.querySelector('.proof-say').textContent)""")
    # the list's own lines are no second spelling out, and no use
    assert found == ["ENSO: Used once and never spelled out",
                     "CMIP6: Spelled out, then never used",
                     "GCMs: Spelled out, then never used"]
    pg.evaluate("document.getElementById('lb-count').click()")
    time.sleep(0.5)
    rows = pg.evaluate("""() => [...document.querySelectorAll(
      '#lb-count-menu .lb-wc-row')].map(r=>r.querySelector('.lb-wc-name')
      .textContent+' '+r.querySelector('.lb-wc-n').textContent)""")
    assert rows == ["Contents and lists 17"]


def test_the_word_file_has_the_list_in_two_columns(page):
    pg, _ctx, _errors = page
    _written(pg)
    pg.evaluate("document.getElementById('lb-abbr').click()")
    time.sleep(1.0)
    pg.evaluate(SAVED)
    pg.evaluate("document.getElementById('mi-docx').click()")
    pg.wait_for_function("!!window.__saved", timeout=20000)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(
        pg.evaluate("window.__saved.b64"))))
    doc = z.read("word/document.xml").decode()
    at = doc.index('<w:t xml:space="preserve">SST</w:t>')
    para = doc[doc.rindex("<w:p>", 0, at):doc.index("</w:p>", at)]
    # a tab stop, the words hung under it, and a tab after the abbreviation
    assert '<w:tab w:val="left" w:pos="' in para and "w:hanging=" in para
    assert "<w:b/>" in para and "<w:tab/>" in para
    assert "Sea surface temperature" in para
    assert doc.index(">Abbreviations</w:t>") < at
