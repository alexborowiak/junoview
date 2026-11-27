"""Number headings and Track changes are steps Ctrl+Z takes back.

`lbhn` and `lbtrack` must be in the undo snapshot, so that pressing either
switch makes one step. Driven in a real browser on a logbook of two pages:
each switch is one step, back and forward, the button shows the state, the
headings on every page follow, and text typed earlier is kept.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the headings' numbers, page by page (the live page or a page's picture)
HNO = """() => [...document.querySelectorAll('#deck-stage .lb-body')].map(b=>
  [...b.querySelectorAll('p[data-hno]')].map(p=>p.getAttribute('data-hno'))
  .join(' '))"""


def _pressed(pg, i):
    return pg.evaluate(f"document.getElementById('{i}')"
                       ".getAttribute('aria-pressed')")


def _press(pg, i):
    pg.evaluate(f"document.getElementById('{i}').click()")
    time.sleep(0.9)


def _heading(pg, words):
    pg.keyboard.type(words, delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)


def test_each_switch_is_one_step_back_and_forward(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    _heading(pg, "Methods")
    pg.keyboard.type("Words of the first page. " * 30, delay=0)
    pg.keyboard.press("Control+Enter")          # the next page
    pg.wait_for_timeout(400)
    _heading(pg, "Results")
    pg.keyboard.type("Last words", delay=0)
    time.sleep(1.5)
    words = _deck(pg, "p.flow.text")
    assert words.rstrip().endswith("Last words")

    _press(pg, "lb-hnum")
    assert _deck(pg, "p.lbhn") == 1 and _pressed(pg, "lb-hnum") == "true"
    assert any(pg.evaluate(HNO))
    pg.keyboard.press("Control+z")
    time.sleep(1.0)
    assert _deck(pg, "p.lbhn||0") == 0
    assert _pressed(pg, "lb-hnum") == "false"
    assert not any(pg.evaluate(HNO))
    assert _deck(pg, "p.flow.text") == words     # nothing else went back
    pg.keyboard.press("Control+y")
    time.sleep(1.0)
    assert _deck(pg, "p.lbhn") == 1 and _pressed(pg, "lb-hnum") == "true"
    assert any(pg.evaluate(HNO))
    assert _deck(pg, "p.flow.text") == words

    _press(pg, "lb-track")
    assert _deck(pg, "p.lbtrack") == 1 and _pressed(pg, "lb-track") == "true"
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert _deck(pg, "p.lbtrack||0") == 0
    assert _pressed(pg, "lb-track") == "false"
    assert _deck(pg, "p.lbhn") == 1              # the step before it stays
    assert _deck(pg, "p.flow.text") == words
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert _deck(pg, "p.lbtrack") == 1 and _pressed(pg, "lb-track") == "true"
    # and the two go back in order
    for _ in range(2):
        pg.keyboard.press("Control+z")
        time.sleep(0.8)
    assert _deck(pg, "[p.lbhn||0,p.lbtrack||0]") == [0, 0]
    assert _deck(pg, "p.flow.text") == words


@pytest.mark.parametrize("key", ["lb-hnum", "lb-track"])
def test_words_typed_round_a_switch_are_steps_of_their_own(page, key):
    pg, ctx, _ = page
    mark = {"lb-hnum": "lbhn", "lb-track": "lbtrack"}[key]
    _new_logbook(pg)
    _heading(pg, "Methods")
    pg.keyboard.type("Before", delay=0)           # no pause: not a step yet
    _press(pg, key)
    assert _deck(pg, f"p.{mark}") == 1
    pg.keyboard.press("Control+End")
    pg.keyboard.type(" and after", delay=0)
    time.sleep(2.0)
    assert _deck(pg, "p.flow.text").rstrip().endswith("Before and after")
    seen = []
    for _ in range(14):
        pg.keyboard.press("Control+z")
        time.sleep(0.5)
        seen.append([_deck(pg, f"p.{mark}||0"), _deck(
            pg, "p.flow.text").replace("\n", "|").strip("|").strip()])
        if seen[-1][0] == 0:
            break
    # the words after the switch went first; the words before it are there
    assert seen[-1] == [0, "Methods|Before"], seen
