"""File › For review (.md) on a logbook: its running text written as
Markdown, and what Proofread finds as the list beside it. The escaping is a
function over plain text, called here; the export itself is driven in a
real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from junoview import assets
from test_logbook_word_features_in_a_browser import _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def test_words_are_escaped_and_maths_and_code_are_left_alone():
    from helpers_js import run_fn
    got = run_fn(assets.deck_js(), "lbMdEsc", [
        ["2 * 3 = 6"], ["$a*b$ and a*b"], ["`x*y` <b> and a < b"],
        ["$$\nx*y\n$$ then *"], ["plain words"],
        ["__init__ and a_b and _x_"]])
    if got is None:
        pytest.skip("no JS engine")
    assert got == ["2 \\* 3 = 6", "$a*b$ and a\\*b", "`x*y` \\<b> and a < b",
                   "$$\nx*y\n$$ then \\*", "plain words",
                   "\\_\\_init__ and a_b and \\_x_"]


def test_the_part_and_where_it_is_asked_for():
    parts = assets.DECK_PARTS
    assert parts[parts.index("57j4-word-effects") + 1] \
        == "57j5-logbook-markdown"
    review = assets.load("js/deck/50-review-and-overview.js")
    assert "isLogbook()) return lbMarkdown();" in review
    assert "isLogbook()) return lbReviewLints();" in review


def _end_of_text(pg):
    pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');const ps=tx.querySelectorAll(':scope > p');
      const r=document.createRange();r.selectNodeContents(ps[ps.length-1]);
      r.collapse(false);if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      const s=getSelection();s.removeAllRanges();s.addRange(r);tx.focus();}""")
    time.sleep(0.3)


WANT = """# Ocean heat uptake

## Introduction

The ocean takes up heat **quickly** and *deeply* [@smith2020], with \
2 \\* 3 = 6 and $a*b$ in it.[^1]

- first point
- second point

1. step one
2. step two

> A quoted line.
>
> And a second one.

TODO finish the the end.

| Name | Value \\| here |
| --- | --- |
| alpha | 1 |

[^1]: A note of five words.
"""


@browser
def test_a_logbook_is_written_as_the_document_it_is(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)

    def style(st):
        pg.evaluate("(st) => document.querySelector("
                    "'.lb-st[data-st=\"'+st+'\"]').click()", st)

    pg.keyboard.type("Ocean heat uptake", delay=0)
    style("title")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Introduction", delay=0)
    style("h1")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("The ocean takes up heat ", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.type("quickly", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.type(" and ", delay=0)
    pg.keyboard.press("Control+i")
    pg.keyboard.type("deeply", delay=0)
    pg.keyboard.press("Control+i")
    pg.keyboard.type(" [@smith2020], with 2 * 3 = 6 and $a*b$ in it.", delay=0)
    pg.evaluate("document.getElementById('lb-fn').click()")
    time.sleep(0.8)
    pg.keyboard.type("A note of five words.", delay=0)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    _end_of_text(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("- first point", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("second point", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("1. step one", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("step two", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("A quoted line.", delay=0)
    style("quote")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("And a second one.", delay=0)
    pg.keyboard.press("Enter")
    style("")       # Normal
    pg.keyboard.type("TODO finish the the end.", delay=0)
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("document.querySelectorAll('.lb-tblg-c')[11].click()")
    time.sleep(0.8)
    for cell in ("Name", "Value | here", "alpha"):
        pg.keyboard.type(cell, delay=0)
        pg.keyboard.press("Tab")
    pg.keyboard.type("1", delay=0)
    time.sleep(1.0)
    pg.evaluate("document.getElementById('mi-review').click()")
    pg.wait_for_function("!!document.getElementById('rv-text')", timeout=5000)
    assert pg.evaluate("document.getElementById('rv-text').value") == WANT
    # what Proofread finds is the list, the note to yourself first in weight
    lints = pg.evaluate("""() => [...document.querySelectorAll('.rv-lint')]
      .map(b=>[b.classList.contains('sev-err'),
        b.querySelector('.rv-lh').textContent,
        b.querySelector('.rv-lw').textContent])""")
    assert lints == [[True, "Left to finish: TODO", "A note to yourself"],
                     [False, "Repeated words: the the", "Twice in a row"]]
    assert pg.evaluate("document.querySelector('.rv-lhead').textContent") \
        == "2 things to look at, 1 serious"
    # a press on one goes to its words, with Proofread open beside them
    pg.evaluate("document.querySelectorAll('.rv-lint')[1].click()")
    time.sleep(1.0)
    assert pg.evaluate("String(getSelection())") == "the the"
    assert pg.evaluate("!document.getElementById('deck-review')")
    assert not pg.evaluate("document.getElementById('proofpane').hidden")


STYLES = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx > p')]
  .map(p=>[p.getAttribute('data-st')||'',p.textContent])"""


@browser
def test_markdowns_marks_typed_make_a_heading_and_a_quotation(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for typed in ("# Methods", "## Sampling", "### Sites", "> Said once.",
                  "#hashtag stays", "Plain # words"):
        pg.keyboard.type(typed, delay=0)
        pg.keyboard.press("Enter")
        # the line after a heading is Normal again; the one after a
        # quotation is still a quotation, until Normal is pressed
        if typed.startswith(">"):
            time.sleep(0.2)
            pg.evaluate("document.querySelector("
                        "'.lb-st[data-st=\"\"]').click()")
            time.sleep(0.2)
    time.sleep(0.6)
    assert pg.evaluate(STYLES)[:6] == [
        ["h1", "Methods"], ["h2", "Sampling"], ["h3", "Sites"],
        ["quote", "Said once."], ["", "#hashtag stays"], ["", "Plain # words"]]
    # the first Ctrl+Z puts back the marks that were typed
    pg.keyboard.type("# ", delay=0)
    time.sleep(0.3)
    assert pg.evaluate(STYLES)[-1] == ["h1", ""]
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    last = pg.evaluate(STYLES)[-1]
    assert last[0] == "" and last[1].replace("\xa0", " ") == "# "
