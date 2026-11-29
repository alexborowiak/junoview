"""A question gives a logbook its caret back.

A question asked while words are being typed (the name of a checkpoint)
takes the keys. Answered or cancelled, it gives them back to the running
text, the caret where it was: the next key is a letter. Before, the keys
were left nowhere, and the letters typed next were the editor's own keys
(R rulers, G grid, H guides). A question asked from a panel that is over
the page leaves the keys with the panel.

Driven in a real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from junoview import assets
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TEXT = "document.querySelector('.lb-body.lb-live .lb-tx').innerText"
TOGGLES = """() => ['vw-rulers','vw-grid','vw-guides'].map(
  i=>document.getElementById(i).getAttribute('aria-pressed'))"""
ASKING = "!document.getElementById('ask-dlg').hidden"
IN_TEXT = ("document.activeElement.classList.contains('lb-tx')"
           "&&document.activeElement.isContentEditable")


def test_the_question_hands_the_keys_back_only_when_it_has_closed():
    js = assets.deck_js()
    done = js[js.index("    function done(v,why){"):]
    done = done[:done.index("\n    }\n")]
    # after the answer has been acted on, and not when it asked another
    assert done.index("if(f) f(v,why||'');") < done.index(
        "if(dlg.hidden&&typeof lbCaretBack==='function') lbCaretBack();")


def _press(pg, words):
    """A button of the ribbon, by its words."""
    pg.evaluate("""(w) => {[...document.querySelectorAll('#edit-tools button')]
      .find(b=>b.getClientRects().length&&b.textContent.trim().indexOf(w)===0)
      .click();}""", words)


def _ask(pg):
    pg.wait_for_function(ASKING, timeout=8000)
    time.sleep(0.3)


@browser
def test_a_question_gives_a_logbook_its_caret_back(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sailed in May.", delay=0)
    time.sleep(0.6)
    before = pg.evaluate(TOGGLES)
    pg.evaluate("document.querySelector('.rbn-tabs [data-tab=lbreview]')"
                ".click()")
    time.sleep(0.4)
    # answered: the words have the keys again, r, g, h and b among them
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.type("First draft", delay=0)
    pg.keyboard.press("Enter")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    assert pg.evaluate(IN_TEXT)
    pg.keyboard.type(" The big ship rolled hard.", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(TEXT).rstrip().endswith(
        "We sailed in May. The big ship rolled hard.")
    assert pg.evaluate(TOGGLES) == before, "no ruler, grid or guide switched"
    # cancelled: the same
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    pg.keyboard.type(" Twice.", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(TEXT).rstrip().endswith("rolled hard. Twice.")
    # the caret is where it was, not at the end of the text
    _caret_at(pg, 0, 7)
    time.sleep(0.3)
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.type("Second draft", delay=0)
    pg.keyboard.press("Enter")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    pg.keyboard.type(" used", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(
        "document.querySelector('.lb-body.lb-live .lb-tx p').textContent"
    ) == "Methods used"
    # a question asked from History, which is over the page, leaves the
    # keys with History
    _press(pg, "History")
    pg.wait_for_function("!!document.querySelector('#deck-history .dh-h2t')",
                         timeout=10000)
    time.sleep(0.5)
    pg.evaluate("""() => {[...document.querySelectorAll(
      '#deck-history button')].find(b=>b.textContent.trim()
        .indexOf('Save a checkpoint')===0).click();}""")
    _ask(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    assert pg.evaluate("!!document.getElementById('deck-history')")
    assert not pg.evaluate(IN_TEXT)
    assert not errors, errors
