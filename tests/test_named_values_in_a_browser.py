"""Named values in a real browser: References › Values names the
highlighted words, puts the value where the caret is, changes every place
at once and leaves the words behind when a value is removed; the Word file
and the Markdown say what a value says.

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

NAME = "{" * 2 + "n_ships" + "}" * 2

# each paragraph as it reads on the page, a value between angle brackets
SHOWN = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>{let t='';(function w(n){for(const c of n.childNodes){
    if(c.nodeType===3) t+=c.nodeValue;
    else if(c.classList&&c.classList.contains('lb-val'))
      t+='<'+getComputedStyle(c,'::after').content.replace(/^"|"$/g,'')+'>';
    else if(c.nodeType===1) w(c);}})(p);return t;})"""

CARDS = """() => [...document.querySelectorAll('#valpane-body .val-card')]
  .map(c=>[c.querySelector('.val-name').textContent,
    c.querySelector('.val-say').value,
    c.querySelector('.val-uses').textContent])"""

SELECT = """([i,a,b]) => {const p=document.querySelectorAll(
  '.lb-body.lb-live .lb-tx p')[i];const w=document.createTreeWalker(p,4);
  let n,off=0,sa,sb;while((n=w.nextNode())){const l=n.nodeValue.length;
    if(!sa&&a<=off+l) sa=[n,a-off];if(!sb&&b<=off+l){sb=[n,b-off];break;}
    off+=l;}
  const r=document.createRange();r.setStart(sa[0],sa[1]);r.setEnd(sb[0],sb[1]);
  const s=getSelection();s.removeAllRanges();s.addRange(r);}"""

END_OF = """(i) => {const tx=document.querySelector('.lb-body.lb-live .lb-tx'),
  p=tx.querySelectorAll('p')[i],r=document.createRange();
  r.selectNodeContents(p);r.collapse(false);tx.focus();
  const s=getSelection();s.removeAllRanges();s.addRange(r);}"""


def _named(pg):
    """A logbook of two paragraphs, the 42 of the first a value."""
    _new_logbook(pg)
    pg.keyboard.type("We sampled 42 ships in 2019.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Later, again.", delay=0)
    time.sleep(0.6)
    pg.evaluate(SELECT, [0, 11, 13])
    time.sleep(0.2)
    pg.evaluate("document.getElementById('lb-vals').click()")
    pg.wait_for_function("!document.getElementById('valpane').hidden",
                         timeout=5000)
    time.sleep(0.4)


def test_highlighted_words_are_named_put_again_and_changed_at_once(page):
    pg, _ctx, errors = page
    _named(pg)
    # the form offers the highlighted words, and says what Add will do
    assert pg.evaluate("document.querySelector('.val-new-v').value") == "42"
    assert pg.evaluate("document.querySelector('.val-note').textContent") \
        == "The highlighted words become the first place of the value."
    pg.fill(".val-new-n", "n ships")       # a space is an underscore
    pg.click(".val-add")
    time.sleep(0.8)
    assert pg.evaluate(CARDS) == [["n_ships", "42", "1 place"]]
    assert pg.evaluate(SHOWN) == ["We sampled <42> ships in 2019.",
                                  "Later, again."]
    # what is saved holds the name, not the number
    assert _deck(pg, "p.flow.text").split("\n")[0] \
        == "We sampled " + NAME + " ships in 2019."
    assert _deck(pg, "p.vals") == [{"n": "n_ships", "v": "42"}]
    # Put here, where the caret is
    pg.evaluate(END_OF, 1)
    pg.keyboard.type(" With ", delay=0)
    pg.click(".val-put")
    time.sleep(0.5)
    pg.keyboard.type(" ships.", delay=0)
    time.sleep(1.0)
    assert pg.evaluate(SHOWN)[1] == "Later, again. With <42> ships."
    assert pg.evaluate(CARDS) == [["n_ships", "42", "2 places"]]
    # changed once, both places change; the words count what a value says
    pg.fill(".val-say", "57 or so")
    pg.keyboard.press("Enter")
    time.sleep(1.0)
    assert pg.evaluate(SHOWN) == ["We sampled <57 or so> ships in 2019.",
                                  "Later, again. With <57 or so> ships."]
    assert pg.evaluate(
        "document.getElementById('sht-words-t').textContent") == "15 words"
    # Ctrl+Z in the words takes the change back, Ctrl+Y makes it again
    pg.evaluate(END_OF, 1)
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert pg.evaluate(SHOWN)[0] == "We sampled <42> ships in 2019."
    assert pg.evaluate(CARDS) == [["n_ships", "42", "2 places"]]
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert pg.evaluate(SHOWN)[0] == "We sampled <57 or so> ships in 2019."
    assert not errors, errors


def test_a_name_typed_is_its_value_and_remove_leaves_the_words(page):
    pg, _ctx, errors = page
    _named(pg)
    pg.fill(".val-new-n", "n_ships")
    pg.click(".val-add")
    time.sleep(0.8)
    # the name typed in the words is the value as its last brace is typed;
    # a name no value has stays as it was typed, and so does one in maths
    pg.evaluate(END_OF, 1)
    pg.keyboard.type(" Of " + NAME + " and " + NAME.replace("n_ships", "none")
                     + ", $n=" + NAME + "$.", delay=0)
    time.sleep(1.2)
    shown = pg.evaluate(SHOWN)[1]
    assert shown.startswith("Later, again. Of <42> and "
                            + NAME.replace("n_ships", "none"))
    assert pg.evaluate("document.querySelectorAll("
                       "'.lb-body.lb-live .lb-tx .lb-val').length") == 2
    # the Markdown says what the value says
    pg.evaluate("document.getElementById('mi-review').click()")
    pg.wait_for_function("!!document.getElementById('rv-text')", timeout=5000)
    md = pg.evaluate("document.getElementById('rv-text').value")
    assert "We sampled 42 ships in 2019." in md
    assert "Later, again. Of 42 and " in md
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # ...and so does the Word file
    pg.evaluate(SAVED)
    pg.evaluate("document.getElementById('mi-docx').click()")
    pg.wait_for_function("!!window.__saved", timeout=20000)
    doc = zipfile.ZipFile(io.BytesIO(base64.b64decode(
        pg.evaluate("window.__saved.b64")))).read("word/document.xml").decode()
    assert "We sampled 42 ships in 2019." in doc and NAME not in doc.replace(
        "$n=" + NAME + "$", "")
    # Remove: the value leaves the list, its places keep its words
    if pg.evaluate("document.getElementById('valpane').hidden"):
        pg.evaluate("document.getElementById('lb-vals').click()")
        time.sleep(0.5)
    pg.click(".val-rm")
    time.sleep(1.0)
    assert pg.evaluate(CARDS) == []
    assert _deck(pg, "p.vals||null") is None
    assert _deck(pg, "p.flow.text").split("\n")[0] \
        == "We sampled 42 ships in 2019."
    assert pg.evaluate("document.querySelectorAll("
                       "'.lb-body.lb-live .lb-tx .lb-val').length") == 0
    assert pg.evaluate("document.getElementById('deck-toast').textContent") \
        == "“n_ships” removed. Its 2 places are now plain text"
    assert not errors, errors


def test_the_same_words_elsewhere_can_be_the_value_too(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("We sampled 42 ships in 2019.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("All 42 came back, of 142 that sailed in 42.5 days.",
                     delay=0)
    time.sleep(0.6)
    pg.evaluate(SELECT, [0, 11, 13])
    time.sleep(0.2)
    pg.evaluate("document.getElementById('lb-vals').click()")
    pg.wait_for_function("!document.getElementById('valpane').hidden",
                         timeout=5000)
    time.sleep(0.4)
    pg.fill(".val-new-n", "n_ships")
    pg.click(".val-add")
    time.sleep(0.8)
    # the other 42 that is a number of its own is offered, and only that
    toast = "document.getElementById('deck-toast')"
    assert pg.evaluate(toast + ".firstChild.nodeValue.trim()") \
        == "\u201c42\u201d is written in 1 other place"
    assert pg.evaluate(toast + ".querySelector('button').textContent") \
        == "Use the value there"
    pg.click("#deck-toast button")
    time.sleep(1.0)
    assert pg.evaluate(SHOWN) == [
        "We sampled <42> ships in 2019.",
        "All <42> came back, of 142 that sailed in 42.5 days."]
    assert pg.evaluate(CARDS) == [["n_ships", "42", "2 places"]]
    assert not errors, errors


def test_a_right_click_on_highlighted_words_opens_values_with_them(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("We sampled 42 ships in 2019.", delay=0)
    time.sleep(0.6)
    pg.evaluate(SELECT, [0, 11, 13])
    time.sleep(0.2)
    at = pg.evaluate("""() => {const r=getSelection().getRangeAt(0)
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    # Shift+right-click: a plain right-click on words is the browser's
    pg.keyboard.down("Shift")
    pg.mouse.click(at[0], at[1], button="right")
    pg.keyboard.up("Shift")
    pg.wait_for_function("!!document.getElementById('lb-menu')", timeout=5000)
    pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-b')]"
                ".find(b=>b.textContent.trim()==='Value').click()")
    pg.wait_for_function("!document.getElementById('valpane').hidden",
                         timeout=5000)
    time.sleep(0.4)
    assert pg.evaluate("document.querySelector('.val-new-v').value") == "42"
    assert pg.evaluate("document.getElementById('lb-vals')"
                       ".getAttribute('aria-pressed')") == "true"
    assert not errors, errors


def test_a_name_written_first_reads_as_its_value_and_find_opens(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("We sampled " + NAME + " ships.", delay=0)
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-vals').click()")
    time.sleep(0.4)
    pg.fill(".val-new-n", "n_ships")
    pg.fill(".val-new-v", "42")
    pg.click(".val-add")
    time.sleep(0.8)
    assert pg.evaluate(SHOWN) == ["We sampled <42> ships."]
    # the form is ready for another, and Ctrl+F there is Junoview's Find
    assert pg.evaluate("document.activeElement.className") \
        == "val-in val-new-n"
    pg.keyboard.press("Control+f")
    time.sleep(0.4)
    assert pg.evaluate("!document.getElementById('find-pop').hidden")
    assert not errors
