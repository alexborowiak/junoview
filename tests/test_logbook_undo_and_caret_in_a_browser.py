"""A logbook in a real browser: a comment and the light on its words are one
step of undo, a section break undone comes back with its words, and leaving
a footer that was opened from the header puts the caret back in the words.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LIT = """() => [document.querySelectorAll('.lb-live .lb-tx [data-cm]').length,
  document.querySelectorAll('.lb-live .lb-tx .cm-gone').length,
  document.querySelector('.lb-live .lb-tx').innerText.trim()]"""


def _press(pg, id_):
    x, y = pg.evaluate("""i => {const r=document.getElementById(i)
      .getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""", id_)
    pg.mouse.click(x, y)
    time.sleep(0.6)


def test_a_comment_and_its_light_are_one_step(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Alpha beta", delay=0)
    time.sleep(0.4)
    pg.keyboard.press("Control+Home")
    pg.keyboard.press("Control+Shift+ArrowRight")
    pg.keyboard.press("Control+Alt+m")
    time.sleep(0.5)
    pg.keyboard.type("Why", delay=0)
    pg.keyboard.press("Control+Enter")
    time.sleep(0.5)
    assert pg.evaluate(LIT) == [1, 0, "Alpha beta"]
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    assert pg.evaluate(LIT) == [0, 0, "Alpha beta"]
    pg.keyboard.press("Control+y")
    time.sleep(0.4)
    assert pg.evaluate(LIT) == [1, 0, "Alpha beta"]
    assert not errors


def test_from_the_header_to_the_footer_and_back_to_the_words(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("First", delay=0)
    pg.keyboard.press("Home")
    pg.click("#rbn-tab-lblayout")
    time.sleep(0.4)
    _press(pg, "lb-head")
    pg.keyboard.type("Top", delay=0)
    _press(pg, "lb-foot")
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    pg.keyboard.type("The ", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(LIT)[2] == "The First"
    assert not errors


def test_a_section_break_undone_can_be_redone_with_its_words(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("One", delay=0)
    time.sleep(0.9)
    pg.click("#rbn-tab-lblayout")
    time.sleep(0.4)
    _press(pg, "lb-secbreak")
    pg.keyboard.type("Two", delay=0)
    time.sleep(0.9)
    assert pg.evaluate(LIT)[2] == "Two"
    for _ in range(8):
        pg.keyboard.press("Control+z")
        time.sleep(0.1)
    assert pg.evaluate(LIT)[2] == ""
    for _ in range(10):
        pg.keyboard.press("Control+y")
        time.sleep(0.1)
    time.sleep(0.4)
    assert "Two" in pg.evaluate(
        "[...document.querySelectorAll('.lb-tx')].map(e=>e.innerText)"
        ".join('|')")
    assert not errors
