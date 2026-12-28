"""A logbook's word count in a real browser: the count on Review and at the
foot of the window, what it is made of, what it leaves out, and its limit.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import (
    _caret_at,
    _deck,
    _new_logbook,
)

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# 25 words
PARA = ("The ocean takes up most of the extra heat trapped by greenhouse "
        "gases, and how it moves that heat around decides where the warming "
        "shows. ")

LABELS = """() => [document.getElementById('lb-count-t').textContent,
  document.getElementById('sht-words-t').textContent,
  document.getElementById('sht-words').getAttribute('data-limit')||'']"""

MENU = """() => {const m=document.getElementById('lb-count-menu');
  if(!m) return null;
  const o={note:(m.querySelector('.lb-wc-note')||{}).textContent||'',
    say:m.querySelector('.lb-wc-say').textContent,rows:{},nums:{}};
  m.querySelectorAll('.proof-num').forEach(d=>{
    o.nums[d.firstChild.textContent]=d.lastChild.textContent;});
  m.querySelectorAll('.lb-wc-row').forEach(r=>{
    o.rows[r.querySelector('.lb-wc-name').textContent]=[
      r.querySelector('input[type=checkbox]').checked,
      r.querySelector('.lb-wc-n').textContent];});
  return o;}"""

TICK = """(name) => [...document.querySelectorAll('#lb-count-menu .lb-wc-row')]
  .find(r=>r.querySelector('.lb-wc-name').textContent===name)
  .querySelector('input[type=checkbox]').click()"""


def _limit(pg, row, value):
    """Type a limit into a row's box (None: the whole logbook's)."""
    pg.evaluate("""([row,value]) => {
      const m=document.getElementById('lb-count-menu');
      const i=row===null?m.querySelector('.lb-wc-limrow input')
        :[...m.querySelectorAll('.lb-wc-row')].find(r=>r.querySelector(
          '.lb-wc-name').textContent===row).querySelector('.lb-wc-lim');
      i.focus();i.value=value;
      i.dispatchEvent(new Event('change',{bubbles:true}));}""", [row, value])
    time.sleep(0.6)


def _paper(pg):
    _new_logbook(pg)
    pg.keyboard.type("Ocean heat uptake", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=title]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    for head, n in (("Abstract", 1), ("Introduction", 2), ("References", 2)):
        pg.keyboard.type(head, delay=0)
        pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
        pg.keyboard.press("End")
        pg.keyboard.press("Enter")
        pg.keyboard.type(PARA * n, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.2)


def test_the_count_says_what_it_is_made_of_and_leaves_a_heading_out(page):
    pg, _ctx, _errors = page
    _paper(pg)
    # on Review, and at the foot of the window whatever tab is on
    assert pg.evaluate(LABELS) == ["131 words", "131 words", ""]
    assert not pg.evaluate("document.getElementById('sht-words').hidden")
    pg.evaluate("document.getElementById('sht-words').click()")
    time.sleep(0.5)
    m = pg.evaluate(MENU)
    # (a logbook made today began the day at nothing)
    assert m["nums"] == {"Words": "131", "Pages": "1", "Characters": "737",
                         "Paragraphs": "7", "Without spaces": "610",
                         "Today": "+131 words"}
    assert m["rows"] == {"Before the first heading": [True, "3"],
                         "Abstract": [True, "26"],
                         "Introduction": [True, "51"],
                         "References": [True, "51"]}
    # (with no limit the row says what its box counts)
    assert m["say"] == "words" and m["note"] == ""
    # the menu is on screen, above the bar it was opened from
    box = pg.evaluate("""() => {const r=document.getElementById('lb-count-menu')
      .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}""")
    assert box[0] >= 0 and box[1] >= 0 and box[2] <= 1320 and box[3] <= 860
    pg.evaluate(TICK, "References")
    time.sleep(0.6)
    assert _deck(pg, "p.lbwc") == {"off": ["references"]}
    assert pg.evaluate(LABELS)[0] == "80 words"
    m = pg.evaluate(MENU)
    assert m["rows"]["References"] == [False, "51"]
    assert m["note"] == "131 words with everything counted"
    # Proofread's count is this one
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert pg.evaluate("!document.getElementById('lb-count-menu')")
    pg.evaluate("document.getElementById('lb-proof').click()")
    time.sleep(1.0)
    assert pg.evaluate("document.querySelector('.proof-num b').textContent") \
        == "80"


def test_a_limit_for_the_logbook_and_for_one_heading(page):
    pg, _ctx, _errors = page
    _paper(pg)
    pg.evaluate("document.getElementById('lb-count').click()")
    time.sleep(0.5)
    pg.evaluate(TICK, "References")
    time.sleep(0.5)
    _limit(pg, None, "100")
    assert pg.evaluate(LABELS) == ["80 / 100 words", "80 / 100 words", ""]
    assert pg.evaluate(MENU)["say"] == "20 words left"
    _limit(pg, None, "85")
    assert pg.evaluate(LABELS)[2] == "near"
    _limit(pg, None, "60")
    assert pg.evaluate(LABELS) == ["80 / 60 words", "80 / 60 words", "over"]
    assert pg.evaluate(MENU)["say"] == "20 words over the limit"
    _limit(pg, "Abstract", "20")
    assert _deck(pg, "p.lbwc") == {"n": 60, "off": ["references"],
                                   "lim": {"abstract": 20}}
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    # with a limit set, the Headings pane says each Heading 1's words
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.8)
    nav = pg.evaluate("""() => [...document.querySelectorAll('.lb-nav-i')]
      .map(b=>[b.firstChild.textContent,
        (b.querySelector('.lb-nav-n')||{}).textContent||'',
        !!b.querySelector('.lb-nav-n.lb-wc-over')])""")
    assert nav == [["Ocean heat uptake", "", False],
                   ["Abstract", "26 / 20", True],
                   ["Introduction", "51", False],
                   ["References", "not counted", False]]
    # typing moves the count
    _caret_at(pg, 4, 10)
    pg.keyboard.type("four more words here ", delay=0)
    pg.wait_for_function("document.getElementById('lb-count-t').textContent"
                         "==='84 / 60 words'", timeout=6000)
    # each change was a step of the file's undo
    for _ in range(8):
        pg.evaluate("document.getElementById('dc-undo').click()")
        time.sleep(0.3)
    assert _deck(pg, "p.lbwc||null") is None


def test_highlighted_words_are_counted_on_their_own(page):
    pg, _ctx, _errors = page
    _paper(pg)
    pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[2];const r=document.createRange();
      r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();
      s.addRange(r);}""")
    pg.wait_for_function("document.getElementById('lb-count-t').textContent"
                         "==='25 of 131 words'", timeout=4000)
    pg.evaluate("getSelection().collapseToEnd()")
    pg.wait_for_function("document.getElementById('lb-count-t').textContent"
                         "==='131 words'", timeout=4000)


def test_a_citation_a_footnote_a_table_and_a_text_box_are_parts(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("One two three four five [@smith2020] six seven.", delay=0)
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-fn').click()")
    time.sleep(0.8)
    pg.keyboard.type("A note of five words.", delay=0)
    time.sleep(0.4)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # a text box on the page, and a table's row after the words
    pg.evaluate("""() => {const p=SemApp.deckPres();p.slides[0].annots.push(
      {k:'text',x:60,y:70,w:30,h:8,text:'Box words here',size:1.3});}""")
    pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');const ps=tx.querySelectorAll(':scope > p');
      const r=document.createRange();r.selectNodeContents(ps[ps.length-1]);
      r.collapse(false);if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      const s=getSelection();s.removeAllRanges();s.addRange(r);tx.focus();}""")
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("document.querySelectorAll('.lb-tblg-c')[11].click()")
    time.sleep(0.8)
    pg.keyboard.type("alpha", delay=0)
    pg.keyboard.press("Tab")
    pg.keyboard.type("beta gamma", delay=0)
    pg.keyboard.press("Tab")
    pg.keyboard.type("delta", delay=0)
    time.sleep(1.2)
    pg.evaluate("document.getElementById('lb-count').click()")
    time.sleep(0.5)
    m = pg.evaluate(MENU)
    assert m["rows"] == {"Tables": [True, "4"], "Citations": [True, "1"],
                         "Footnotes and endnotes": [True, "5"],
                         "Captions and text boxes": [True, "3"]}
    assert m["nums"]["Words"] == "20"
    for name in ("Citations", "Footnotes and endnotes"):
        pg.evaluate(TICK, name)
        time.sleep(0.5)
    assert _deck(pg, "p.lbwc") == {"no": ["cite", "fn"]}
    m = pg.evaluate(MENU)
    assert m["nums"]["Words"] == "14"
    assert m["note"] == "20 words with everything counted"
    assert pg.evaluate(LABELS)[0] == "14 words"


AIM = """(value) => {const m=document.getElementById('lb-count-menu');
  const rows=m.querySelectorAll('.lb-wc-limrow'),i=rows[rows.length-1]
    .querySelector('input');
  i.focus();i.value=value;
  i.dispatchEvent(new Event('change',{bubbles:true}));}"""

DAY = """() => {const m=document.getElementById('lb-count-menu'),o={};
  m.querySelectorAll('.proof-num').forEach(d=>{
    o[d.firstChild.textContent]=d.lastChild.textContent;});
  const says=m.querySelectorAll('.lb-wc-say');
  return [o.Today,says[says.length-1].textContent,
    document.getElementById('sht-words-t').textContent,
    document.getElementById('lb-count-t').textContent];}"""


def test_the_words_written_today_and_an_aim_for_the_day(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("One two three.", delay=0)
    time.sleep(0.8)
    pg.evaluate("document.getElementById('sht-words').click()")
    time.sleep(0.5)
    assert pg.evaluate(DAY) == ["+3 words", "words", "3 words", "3 words"]
    # an aim: the foot of the window says how the day goes, the ribbon's
    # count stays as it was
    pg.evaluate(AIM, "5")
    time.sleep(0.6)
    assert pg.evaluate(DAY) == ["+3 words", "2 to go", "3 words, +3 today",
                                "3 words"]
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    _caret_at(pg, 0, 14)
    pg.keyboard.type(" Four five six.", delay=0)
    time.sleep(1.0)
    if pg.evaluate("!document.getElementById('lb-count-menu')"):
        pg.evaluate("document.getElementById('sht-words').click()")
        time.sleep(0.5)
    assert pg.evaluate(DAY) == ["+6 words", "Reached: 6 words today",
                                "6 words, +6 today", "6 words"]
    # the aim is the writer's, kept in the browser and not in the file
    assert pg.evaluate("localStorage.getItem('jv-lbday-aim')") == "5"
    assert _deck(pg, "JSON.stringify(p).indexOf('lbday')") == -1
    # another day begins at the count the logbook has (the day it was
    # counted from is kept in the browser and on the open logbook)
    pg.evaluate("""() => {const k='jv-lbday',o=JSON.parse(
      localStorage.getItem(k));for(const n in o) o[n].d='2000-1-1';
      localStorage.setItem(k,JSON.stringify(o));
      const d=SemApp.deckPres().__lbDay;if(d) d.d='2000-1-1';}""")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    _caret_at(pg, 0, 29)
    pg.keyboard.type(" Seven.", delay=0)
    time.sleep(1.0)
    if pg.evaluate("!document.getElementById('lb-count-menu')"):
        pg.evaluate("document.getElementById('sht-words').click()")
        time.sleep(0.5)
    got = pg.evaluate(DAY)
    assert got[0] in ("+0 words", "+1 word") and got[2].endswith(" today")
    assert not errors, errors
