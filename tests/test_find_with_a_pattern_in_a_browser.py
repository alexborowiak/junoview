"""Find & replace with Pattern ticked: what is typed is a regular expression,
and $1 in Replace with is what its first brackets found.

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

COUNT = "document.getElementById('find-count').textContent"


def _find(pg, what, pattern=True):
    pg.keyboard.press("Control+f")
    pg.wait_for_function("!document.getElementById('find-pop').hidden",
                         timeout=5000)
    if pg.evaluate("document.getElementById('find-regex').checked") != pattern:
        pg.click("#find-regex")
    pg.fill("#find-q", what)
    time.sleep(0.4)


def test_a_pattern_finds_and_what_its_brackets_found_can_be_put_back(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("The colour and the color of 12 km and 7 km.", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.type(" Bold 30 km here.", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.press("Enter")
    pg.keyboard.type("A second line with colour.", delay=0)
    time.sleep(0.8)
    # without Pattern the same words are only themselves
    _find(pg, "colou?r", pattern=False)
    assert pg.evaluate(COUNT) == "no matches"
    _find(pg, "colou?r")
    assert pg.evaluate(COUNT).endswith("of 3")
    # words that are no pattern say so, and find nothing
    pg.fill("#find-q", "colou(r")
    time.sleep(0.4)
    assert pg.evaluate(COUNT) == "not a pattern"
    # $1 is what the first brackets found; the bold run stays bold
    pg.fill("#find-q", "([0-9]+) km")
    pg.fill("#find-r", "$1 kilometres")
    time.sleep(0.4)
    assert pg.evaluate(COUNT).endswith("of 3")
    pg.click("#find-repall")
    time.sleep(0.8)
    text = _deck(pg, "p.flow.text")
    assert text.split("\n")[0] == ("The colour and the color of 12 kilometres "
                                   "and 7 kilometres. Bold 30 kilometres here.")
    assert "<b> Bold 30 kilometres here.</b>" in _deck(pg, "p.flow.html")
    # a pattern never joins two paragraphs
    pg.fill("#find-q", "here\\.\\s+A second")
    time.sleep(0.4)
    assert pg.evaluate(COUNT) == "no matches"
    # ...and its ^ is the start of a paragraph
    pg.fill("#find-q", "^A second")
    time.sleep(0.4)
    assert pg.evaluate(COUNT).endswith("of 1")
    pg.fill("#find-q", "^second")
    time.sleep(0.4)
    assert pg.evaluate(COUNT) == "no matches"
