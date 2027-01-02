"""Focus in a real browser: View › Focus dims every word but the paragraph
or the sentence being written, and can keep the typing line at one height.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from junoview import assets
from test_logbook_word_features_in_a_browser import (
    _caret_at,
    _deck,
    _new_logbook,
)

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARA = ("The ocean takes up most of the extra heat trapped by greenhouse "
        "gases. How it moves that heat around decides where the warming "
        "shows. The models must get this right. ")

# the words left lit: what lies between the two dimmed ranges
LIT = """() => {const h=CSS.highlights.get('lb-focus');
  if(!h) return null;const rs=[...h];const mid=document.createRange();
  mid.setStart(rs[0].endContainer,rs[0].endOffset);
  mid.setEnd(rs[1].startContainer,rs[1].startOffset);return String(mid);}"""

CARET_AT = """() => {const s=getSelection(),r=s.getRangeAt(0),
  c=r.getClientRects()[0]||r.getBoundingClientRect(),
  st=document.getElementById('deck-stage').getBoundingClientRect();
  return (c.top+c.height/2-st.top)/st.height;}"""


def _pick(pg, what):
    pg.evaluate("document.getElementById('lb-focus').click()")
    time.sleep(0.3)
    pg.evaluate("""(what) => (what==='tw'?document.getElementById('lb-focus-tw')
      :[...document.querySelectorAll('#lb-focus-menu .dc-mi')]
        .find(b=>b.dataset.focus===what)).click()""", what)
    time.sleep(0.4)


def _written(pg):
    _new_logbook(pg)
    pg.keyboard.type("Ocean heat", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    for _ in range(3):
        pg.keyboard.type(PARA, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(0.8)


def test_the_part_and_the_door():
    parts = assets.DECK_PARTS
    assert parts[parts.index("57q3-logbook-proof") + 1] == "57q4-logbook-focus"
    html = assets.deck_html()
    assert 'id="lb-focus"' in html and 'id="lb-focus-menu"' in html
    assert "lbFocusBoot();" in assets.load("js/deck/99-boot.js")
    assert "::highlight(lb-focus){" in assets.deck_css()


@browser
def test_focus_lights_the_paragraph_or_the_sentence_being_written(page):
    pg, _ctx, _errors = page
    _written(pg)
    assert pg.evaluate(LIT) is None
    _pick(pg, "para")
    _caret_at(pg, 2, 90)
    time.sleep(0.4)
    assert pg.evaluate(LIT) == PARA
    assert pg.evaluate("document.getElementById('lb-focus')"
                       ".getAttribute('aria-pressed')") == "true"
    _pick(pg, "sent")
    time.sleep(0.3)
    assert pg.evaluate(LIT) == ("How it moves that heat around decides where "
                                "the warming shows.")
    # the sentence just finished stays lit until the next has its first letter
    pg.keyboard.press("End")
    time.sleep(0.3)
    assert pg.evaluate(LIT) == "The models must get this right."
    pg.keyboard.type("A new one", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(LIT) == "A new one"
    # a habit of the person's, kept in this browser; nothing in the words
    assert pg.evaluate("localStorage.getItem('jv-lbfocus')") == "sent"
    time.sleep(1.2)
    after = _deck(pg, "p.flow.html||p.flow.text")
    assert "A new one" in after
    assert "lb-focus" not in after and "<mark" not in after
    assert pg.evaluate("""() => !document.querySelector(
      '.lb-body.lb-live .lb-tx [class*=focus]')""")
    # Ctrl+Z undoes the typing, not the dimming
    pg.keyboard.press("Control+z")
    time.sleep(0.6)
    assert pg.evaluate("localStorage.getItem('jv-lbfocus')") == "sent"
    _pick(pg, "")
    assert pg.evaluate(LIT) is None
    assert pg.evaluate("document.getElementById('lb-focus')"
                       ".getAttribute('aria-pressed')") == "false"


@browser
def test_the_typing_line_is_kept_at_one_height(page):
    pg, _ctx, _errors = page
    _written(pg)
    _caret_at(pg, 3, 0)
    pg.keyboard.press("End")
    for _ in range(16):
        pg.keyboard.press("Enter")
        pg.keyboard.type("Another line of words here.", delay=0)
    time.sleep(0.8)
    low = pg.evaluate(CARET_AT)
    assert low > 0.6, low       # as it always was: the caret works its way down
    _pick(pg, "tw")
    assert pg.evaluate("localStorage.getItem('jv-lbfocus-tw')") == "1"
    for _ in range(3):
        pg.keyboard.press("Enter")
        pg.keyboard.type("Another line of words here.", delay=0)
    time.sleep(0.6)
    assert abs(pg.evaluate(CARET_AT) - 0.42) < 0.03
    top = pg.evaluate("document.getElementById('deck-stage').scrollTop")
    # a press of the mouse does not move the page
    box = pg.evaluate("""() => {const st=document.getElementById('deck-stage')
      .getBoundingClientRect();const p=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx > p')].find(p=>{
        const r=p.getBoundingClientRect();
        return r.top>st.top+40&&r.top<st.top+st.height*0.3;});
      const r=p.getBoundingClientRect();return [r.left+30,r.top+8];}""")
    pg.mouse.click(box[0], box[1])
    time.sleep(0.5)
    assert pg.evaluate("document.getElementById('deck-stage').scrollTop") == top
    # an arrow key does
    pg.keyboard.press("ArrowDown")
    time.sleep(0.5)
    assert abs(pg.evaluate(CARET_AT) - 0.42) < 0.03
    _pick(pg, "tw")
    assert pg.evaluate("localStorage.getItem('jv-lbfocus-tw')") == ""


@browser
def test_it_is_kept_there_to_the_foot_and_over_the_page(page):
    """There is room under the last page for its last lines to come up, and
    the line that starts a new page is put there again."""
    pg, _ctx, _errors = page
    pages = "SemApp.deckPres().slides.length"
    room = """()=>{const s=document.getElementById('deck-stage');
      return s.scrollHeight/s.clientHeight;}"""

    def line(wait):
        pg.keyboard.press("Enter")
        pg.keyboard.type("Another line of words here.", delay=0)
        time.sleep(wait)
    _written(pg)
    _caret_at(pg, 3, 0)
    pg.keyboard.press("End")
    _pick(pg, "tw")
    for _ in range(18):
        line(0.05)
    assert pg.evaluate(pages) == 1
    after = 0
    for n in range(20):
        line(1)
        at = pg.evaluate(CARET_AT)
        assert abs(at - 0.42) < 0.03, (n, pg.evaluate(pages), at)
        after += pg.evaluate(pages) == 2
        if after == 3:
            break
    assert after == 3
    tall = pg.evaluate(room)
    _pick(pg, "tw")
    assert pg.evaluate(room) < tall - 0.4
