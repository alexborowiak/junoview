"""First sentences: with its tick on, a logbook's Headings tab lists under
each heading the first sentence of every paragraph beneath it. What a first
sentence is runs here as a function; the pane is driven in a real browser
(JUNOVIEW_BROWSER_TESTS=1).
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
from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from test_logbook_word_features_in_a_browser import _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _first(texts: list[str]) -> list[str]:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    book = assets.load("js/deck/57h-logbook.js")
    # the rules only declare (where a sentence ends); the pane's own
    # function is lifted out of the part that needs a page
    script = (assets.load("js/deck/57q2-logbook-proof-rules.js") + "\n"
              + lift_var(book, "LB_FIRST_KEY") + "\n"
              + lift_fn(book, "lbFirstOf")
              + "\nconsole.log('@'+JSON.stringify(" + json.dumps(texts)
              + ".map(lbFirstOf)));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_a_first_sentence_ends_where_a_reader_ends_it():
    long = ("The ocean takes up most of the extra heat trapped by greenhouse "
            "gases and how it moves that heat around decides where the "
            "warming shows first and where it shows last")
    got = _first([
        "Smith et al. (2020) found it in Fig. 3 of the paper. Then more.",
        "  One   sentence only  ",
        "Is it so? It is.",
        long + ". A second sentence.",
        "", "   "])
    assert got[0] == "Smith et al. (2020) found it in Fig. 3 of the paper."
    assert got[1] == "One sentence only"
    assert got[2] == "Is it so?"
    # a long one is cut at a word, and says that it goes on
    assert got[3].endswith(chr(8230)) and len(got[3]) <= 111
    assert long.startswith(got[3][:-1]) and not got[3][:-1].endswith(" ")
    assert got[4] == "" and got[5] == ""


ROWS = """() => [...document.querySelectorAll('#lb-nav .lb-nav-list .lb-nav-i')]
  .map(b=>(b.classList.contains('lb-nav-p')?'  ':'')+b.textContent)"""


@browser
def test_the_headings_tab_lists_each_paragraphs_first_sentence(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    for head, words in (
            ("Methods", ["We sailed in May. The sea was calm.",
                         "Samples were taken daily, and kept cold."]),
            ("Results", ["The water was warmer than before. Much warmer."])):
        pg.keyboard.type(head, delay=0)
        pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
        pg.keyboard.press("End")
        pg.keyboard.press("Enter")
        for w in words:
            pg.keyboard.type(w, delay=0)
            pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.6)
    assert pg.evaluate(ROWS) == ["Methods", "Results"]
    # the tick is the Headings tab's own, and off to begin with
    tick = "document.querySelector('#lb-nav .lb-nav-first')"
    assert pg.evaluate(tick + ".checked") is False
    assert pg.evaluate(tick + ".closest('label').textContent.trim()") \
        == "First sentences"
    pg.evaluate(tick + ".click()")
    time.sleep(0.6)
    assert pg.evaluate(ROWS) == [
        "Methods", "  We sailed in May.",
        "  Samples were taken daily, and kept cold.",
        "Results", "  The water was warmer than before."]
    # a click on a sentence goes to its paragraph
    pg.evaluate("document.querySelectorAll('#lb-nav .lb-nav-p')[1].click()")
    time.sleep(0.6)
    assert pg.evaluate("""() => {const s=getSelection(),tx=document
      .querySelector('.lb-body.lb-live .lb-tx');let n=s.anchorNode;
      while(n&&n.parentNode!==tx) n=n.parentNode;
      return n?n.textContent:'';}""") \
        == "Samples were taken daily, and kept cold."
    # the list follows the words as they are written
    pg.keyboard.type("Then ", delay=0)
    time.sleep(1.5)
    assert pg.evaluate(ROWS)[2] \
        == "  Then Samples were taken daily, and kept cold."
    # the Pages tab has no such tick; the choice is kept
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=pages]')"
                ".click()")
    time.sleep(0.4)
    assert pg.evaluate("document.querySelector('#lb-nav .lb-nav-opt').hidden")
    assert pg.evaluate("localStorage.getItem('junoview:deck:lbnavfirst')") \
        == "on"
    assert not errors, errors
