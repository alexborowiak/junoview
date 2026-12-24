"""History reads a logbook's words. Two versions of a logbook are compared
as their paragraphs, and a rewritten paragraph word by word; before, a
logbook whose words had changed was told "no difference". The comparing is
a function over paragraphs, run here; the History panel is driven in a
real browser (JUNOVIEW_BROWSER_TESTS=1).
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
from helpers_js import js_engine
from junoview import assets
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _run(expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # the part only declares, and the comparing calls nothing outside it
    script = (assets.load("js/deck/46e-history-words.js")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


OLD = ["Methods",
       "We sailed in May and June of 2019, on two ships. The sea was calm.",
       "Samples were taken daily at noon.",
       "A paragraph to go.",
       "Last one."]
NEW = ["Methods",
       "A new opening paragraph.",
       "We sailed in May and July of 2019, on three ships. The sea was calm. "
       "It rained twice.",
       "Samples were taken daily at noon.",
       "Last one."]


def _rows(a: list[str], b: list[str]):
    return _run("(function(){function P(x){return x.map(function(t,i){"
                "return {t:t,i:i};});}var rows=hwParas(P(" + json.dumps(a)
                + "),P(" + json.dumps(b) + "));return [rows,hwCount(rows),"
                "hwSay(hwCount(rows))];})()")


def test_paragraphs_are_paired_and_a_rewritten_one_read_word_by_word():
    rows, count, say = _rows(OLD, NEW)
    assert [(r["k"], r.get("at")) for r in rows] == [
        ("=", 0), ("+", 1), ("~", 2), ("=", 3), ("-", None), ("=", 4)]
    assert rows[1]["t"] == "A new opening paragraph."
    assert rows[4]["t"] == "A paragraph to go."
    assert rows[2]["runs"] == [
        ["=", "We sailed in May and "], ["-", "June"], ["+", "July"],
        ["=", " of 2019, on "], ["-", "two"], ["+", "three"],
        ["=", " ships. The sea was calm."], ["+", " It rained twice."]]
    assert count == {"ins": 9, "del": 6, "look": 0}
    assert say == "9 words put in, 6 taken out"


def test_the_same_words_are_no_difference_and_all_new_is_all_put_in():
    rows, count, say = _rows(OLD, OLD)
    assert {r["k"] for r in rows} == {"="} and say == ""
    rows, count, say = _rows([], ["One paragraph of five words."])
    assert [r["k"] for r in rows] == ["+"] and say == "5 words put in"
    rows, count, say = _rows(["Gone now."], [])
    assert [r["k"] for r in rows] == ["-"] and say == "2 words taken out"
    # a paragraph that shares nothing with the one in its place is taken
    # out and another put in, not one rewritten
    rows, count, say = _rows(["The sea was calm all day."],
                             ["Budgets are due on Friday."])
    assert [r["k"] for r in rows] == ["+", "-"]


def test_the_same_words_with_another_look_are_said():
    rows, count, say = _run(
        "(function(){var rows=hwParas([{t:'One',i:0,f:'a'},{t:'Two',i:1,"
        "f:'a'}],[{t:'One',i:0,f:'a'},{t:'Two',i:1,f:'b'}]);"
        "return [rows,hwCount(rows),hwSay(hwCount(rows))];})()")
    assert [r["look"] for r in rows] == [0, 1]
    assert count == {"ins": 0, "del": 0, "look": 1}
    assert say == "the look of 1 paragraph changed"


def test_the_longest_shared_run_and_its_guard():
    assert _run("hwLcs('abcde'.split(''),'xbdey'.split(''))") \
        == [[1, 1], [3, 2], [4, 3]]
    # more pairs than the guard allows: the two ends are still matched
    got = _run("(function(){HW_BIG=4;var a='start a b c d e end'.split(' '),"
               "b='start v w x y z end'.split(' ');return hwLcs(a,b);})()")
    assert got == [[0, 0], [6, 6]]


def test_the_part_and_where_history_asks_it():
    assert "46e-history-words" in assets.DECK_PARTS
    hist = assets.load("js/deck/46-history.js")
    assert "wd=lbk?hwDiff(older,newer):null,wsay=wd?hwSay(wd):''," in hist
    assert "wb.textContent='Words';" in hist


HEAD = "document.querySelector('#deck-history .dh-h2t').textContent"
TABS = """() => [...document.querySelectorAll('#deck-history .dh-tab')]
  .map(b=>b.textContent+(b.getAttribute('aria-pressed')==='true'?'*':''))"""
WORDS = """() => [...document.querySelectorAll('#deck-history .dh-chlist > *')]
  .map(e=>e.classList.contains('hw-same')?'('+e.textContent+')'
    :[...e.childNodes].filter(n=>!(n.classList&&n.classList.contains('hw-go')))
      .map(n=>n.nodeName==='INS'?'[+'+n.textContent+']'
        :n.nodeName==='DEL'?'[-'+n.textContent+']':n.textContent).join('')
      .trim())"""


def _press(pg, words):
    """A button of the ribbon, by its words."""
    pg.evaluate("""(w) => [...document.querySelectorAll('#edit-tools button')]
      .find(b=>b.getClientRects().length&&b.textContent.trim().indexOf(w)===0)
      .click()""", words)


@browser
def test_history_says_what_changed_in_a_logbooks_words(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sailed in May, on two ships. The sea was calm.",
                     delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Samples were taken daily at noon.", delay=0)
    time.sleep(0.8)
    pg.evaluate("document.querySelector('.rbn-tabs [data-tab=lbreview]')"
                ".click()")
    time.sleep(0.4)
    _press(pg, "Checkpoint")
    time.sleep(1.0)
    pg.keyboard.type("First draft", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(1.0)
    # the words change: a sentence more, and a paragraph more
    _caret_at(pg, 1, 49)
    pg.keyboard.type(" It rained twice.", delay=0)
    _caret_at(pg, 2, 33)
    pg.keyboard.press("Enter")
    pg.keyboard.type("They were read on shore.", delay=0)
    time.sleep(1.0)
    _press(pg, "History")
    pg.wait_for_function("!!document.querySelector('#deck-history .dh-h2t')",
                         timeout=10000)
    time.sleep(0.6)
    assert pg.evaluate(HEAD) == "First draft " + chr(8594) \
        + " now: 8 words put in"
    assert pg.evaluate(TABS) == ["Words*", "By page", "By type", "Pictures"]
    assert pg.evaluate(WORDS) == [
        "(1 paragraph the same)",
        "We sailed in May, on two ships. The sea was calm.[+ It rained "
        "twice.]",
        "(1 paragraph the same)",
        "[+They were read on shore.]"]
    # the other readings are a press away, and Words comes back
    pg.evaluate("[...document.querySelectorAll('#deck-history .dh-tab')]"
                ".find(b=>b.textContent==='By type').click()")
    time.sleep(0.6)
    assert pg.evaluate(TABS) == ["Words", "By page", "By type*", "Pictures"]
    pg.evaluate("[...document.querySelectorAll('#deck-history .dh-tab')]"
                ".find(b=>b.textContent==='Words').click()")
    time.sleep(0.6)
    # Go to: History closes with the caret at that paragraph
    pg.evaluate("document.querySelectorAll('#deck-history .hw-go')[1].click()")
    time.sleep(0.8)
    assert pg.evaluate("!document.getElementById('deck-history')")
    assert pg.evaluate("""() => {const s=getSelection(),tx=document
      .querySelector('.lb-body.lb-live .lb-tx');let n=s.anchorNode;
      while(n&&n.parentNode!==tx) n=n.parentNode;
      return n?n.textContent:'';}""") == "They were read on shore."
    assert not errors, errors
