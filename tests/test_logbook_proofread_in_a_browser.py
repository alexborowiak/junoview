"""Proofread in a real browser: Review › Proofread reads a logbook's words,
lists what it found by kind, tints the words in the text, goes to them,
changes them and ignores them.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

P1 = ("The sea surface temperature (SST) has risen. In order to test this, we "
      "utilise a very large data set of the the ocean, and ENSO matters. TODO "
      "check the numbers.")
P2 = ("The dataset was organized by colour , as shown in Fig. 3 and Figure 4 "
      "and Figure 5. The color of the map follows the the Arctic and the "
      "arctic ice in the Arctic, and Arctic sea ice.")

KINDS = """() => [...document.querySelectorAll('#proofpane .proof-kind')]
  .map(s=>s.dataset.kind+':'+s.querySelector('.proof-kn').textContent)"""

PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>p.textContent)"""

TINTS = "() => [...CSS.highlights.keys()].filter(k=>k.indexOf('lb-proof-')===0)"


def _press(pg, kind, button, nth=0):
    """Press a button of the nth card of a kind, as a mouse does."""
    pg.evaluate("""([kind,button,nth]) => document.querySelectorAll(
      '#proofpane .proof-kind[data-kind='+kind+'] '+button)[nth].click()""",
                [kind, button, nth])


def _written(pg):
    _new_logbook(pg)
    pg.keyboard.type("Chapter one", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type(P1, delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type(P2, delay=0)
    time.sleep(1.0)
    pg.evaluate("document.getElementById('lb-proof').click()")
    pg.wait_for_function("document.querySelectorAll("
                         "'#proofpane .proof-kind').length>0", timeout=5000)


def test_proofread_lists_what_it_found_and_goes_to_the_words(page):
    pg, _ctx, _errors = page
    _written(pg)
    # passive voice starts switched off
    assert pg.evaluate(KINDS) == ["todo:1", "rep:2", "space:1", "two:5",
                                  "abbr:2", "wordy:2", "vague:1"]
    assert pg.evaluate("document.getElementById('lb-proof')"
                       ".getAttribute('aria-pressed')") == "true"
    # the words are tinted in the text, and nothing was added to them
    assert len(pg.evaluate(TINTS)) == 7
    assert pg.evaluate("""() => !document.querySelector(
      '.lb-body.lb-live .lb-tx mark, .lb-body.lb-live .lb-tx [class*=proof]')""")
    assert _deck(pg, "p.flow.text.split('\\n').length") == 3
    # the pane's count is the ribbon's
    assert pg.evaluate("""() => document.querySelector('.proof-num b')
      .textContent+' words'===document.getElementById('lb-count-t').textContent""")
    # a press on a row selects its words in the text
    _press(pg, "two", ".proof-go", 3)
    time.sleep(0.5)
    assert pg.evaluate("String(getSelection())") == "color"
    assert pg.evaluate("""() => document.activeElement===document.querySelector(
      '.lb-body.lb-live .lb-tx')""")
    # the Checks menu switches a kind on and off, in this browser
    pg.evaluate("document.getElementById('proof-kinds').click()")
    time.sleep(0.3)
    pg.evaluate("""() => [...document.querySelectorAll('#proof-kinds-menu .dc-mi')]
      .find(b=>b.dataset.kind==='passive').click()""")
    time.sleep(0.5)
    assert pg.evaluate(KINDS)[-1] == "passive:1"
    assert pg.evaluate("localStorage.getItem('jv-lbproof-off')") == "[]"
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    assert pg.evaluate("document.getElementById('proof-kinds-menu').hidden")
    assert not pg.evaluate("document.getElementById('proofpane').hidden")
    # another pane takes its place: the tints go with it
    pg.evaluate("document.getElementById('lb-cmpane').click()")
    time.sleep(0.5)
    assert pg.evaluate("document.getElementById('proofpane').hidden")
    assert pg.evaluate(TINTS) == []


def test_a_change_is_one_step_of_undo_and_so_is_change_all(page):
    pg, _ctx, _errors = page
    _written(pg)
    before = pg.evaluate(PARAS)
    _press(pg, "rep", ".proof-fix")
    time.sleep(1.2)
    assert "set of the ocean" in pg.evaluate(PARAS)[1]
    assert "set of the ocean" in _deck(pg, "p.flow.text")
    assert pg.evaluate(KINDS)[1] == "rep:1"
    pg.keyboard.press("Control+z")
    time.sleep(1.2)
    assert pg.evaluate(PARAS) == before and pg.evaluate(KINDS)[1] == "rep:2"
    # every way of writing made the one used most, in one step
    _press(pg, "two", ".proof-all")
    time.sleep(1.5)
    assert pg.evaluate(PARAS)[2] == (
        "The data set was organised by colour , as shown in Figure 3 and "
        "Figure 4 and Figure 5. The colour of the map follows the the Arctic "
        "and the Arctic ice in the Arctic, and Arctic sea ice.")
    assert not [k for k in pg.evaluate(KINDS) if k.startswith("two")]
    pg.keyboard.press("Control+z")
    time.sleep(1.2)
    assert pg.evaluate(PARAS) == before


def test_ignore_is_kept_with_the_file_and_taken_back(page):
    pg, _ctx, _errors = page
    _written(pg)
    pg.evaluate("""() => [...document.querySelectorAll('#proofpane .proof-card')]
      .find(c=>c.querySelector('.proof-w').textContent==='ENSO')
      .querySelector('.proof-ok').click()""")
    time.sleep(0.5)
    assert _deck(pg, "p.lbok") == ["abbr:never:ENSO"]
    assert "abbr:1" in pg.evaluate(KINDS)
    said = pg.evaluate("document.querySelector('.proof-ignored')"
                       ".firstChild.textContent")
    assert said == "1 finding is ignored in this logbook"
    pg.evaluate("document.querySelector('.proof-ignored .cmt-link').click()")
    time.sleep(0.5)
    assert _deck(pg, "p.lbok||null") is None
    assert "abbr:2" in pg.evaluate(KINDS)


def test_a_change_is_a_tracked_change_while_changes_are_tracked(page):
    pg, _ctx, _errors = page
    _written(pg)
    pg.evaluate("document.getElementById('lb-track').click()")
    time.sleep(0.3)
    _press(pg, "wordy", ".proof-fix")
    time.sleep(1.2)
    html = pg.evaluate("""() => document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[1].innerHTML""")
    assert ">In order to</del><ins" in html and ">To</ins> test this" in html


def test_a_finding_in_another_section_is_gone_to_and_typing_is_followed(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for ch in ("One", "Two"):
        pg.keyboard.type("Chapter " + ch, delay=0)
        pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
        pg.keyboard.press("End")
        pg.keyboard.press("Enter")
        pg.keyboard.type(f"Words of chapter {ch} and and more words here.",
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.0)
    pg.evaluate("document.getElementById('lb-sech1').click()")
    time.sleep(1.5)
    assert _deck(pg, "Object.keys(p.flows||{}).length") == 2
    pg.evaluate("document.getElementById('lb-proof').click()")
    time.sleep(1.0)
    assert pg.evaluate(KINDS) == ["rep:2"]
    assert pg.evaluate("SemApp.deckState().slide") == 0
    # the second one is in the other section: its page, its words selected
    _press(pg, "rep", ".proof-go", 1)
    time.sleep(1.0)
    assert pg.evaluate("SemApp.deckState().slide") == 1
    assert pg.evaluate("String(getSelection())") == "and and"
    _press(pg, "rep", ".proof-fix", 1)
    time.sleep(1.5)
    texts = _deck(pg, "Object.values(p.flows).map(f=>f.text)")
    assert sorted(t.count("and and") for t in texts) == [0, 1]
    # words typed are read a moment later
    pg.keyboard.press("End")
    pg.keyboard.type(" This is is new.", delay=0)
    pg.wait_for_function("""() => [...document.querySelectorAll(
      '#proofpane .proof-w')].some(e=>e.textContent==='is is')""",
                         timeout=6000)
