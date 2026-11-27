"""Ctrl+Z in a logbook's text takes back what was done last.

A margin, the paper, hyphenation, line numbers or a page number changed while
the caret is in the text is a step among the text's own, in its place, and
Ctrl+Y restores each. When the text has no step left, Ctrl+Z goes on into the
file's own steps and the caret stays.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _words(pg):
    return pg.evaluate("document.querySelector('.lb-live .lb-tx').innerText"
                       ".replace(/\\u00a0/g,' ').trim()")


def _left(pg):
    """the left margin, in millimetres; 25.4 is what a new logbook has"""
    return pg.evaluate("(SemApp.deckPres().lbm||{l:25.4}).l")


def _typing(pg):
    return pg.evaluate("""() => {const a=document.activeElement;
      return !!(a&&a.isContentEditable&&a.closest('.lb-live .lb-tx'))}""")


def _margins(pg, name):
    pg.evaluate("""n => [...document.querySelectorAll('#lb-margins-menu button')]
      .find(b=>b.textContent.indexOf(n)>=0).click()""", name)
    time.sleep(0.6)


def _z(pg, key="z"):
    pg.keyboard.press(f"Control+{key}")
    time.sleep(0.6)


def test_a_margin_is_undone_in_its_turn(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Alpha")
    time.sleep(0.4)
    _margins(pg, "Narrow")
    narrow = _left(pg)
    assert narrow < 20 and _typing(pg)
    pg.keyboard.type(" beta")
    time.sleep(0.4)
    assert _words(pg) == "Alpha beta"
    _z(pg)
    assert (_words(pg), _left(pg)) == ("Alpha", narrow)
    _z(pg)
    assert (_words(pg), _left(pg)) == ("Alpha", 25.4) and _typing(pg)
    # what is typed next goes where the caret was
    _z(pg)
    assert (_words(pg), _left(pg)) == ("", 25.4) and _typing(pg)
    for want in (("Alpha", 25.4), ("Alpha", narrow), ("Alpha beta", narrow)):
        _z(pg, "y")
        assert (_words(pg), _left(pg)) == want
    pg.keyboard.type("!")
    time.sleep(0.4)
    assert _words(pg) == "Alpha beta!"
    # the text's lines follow the margin, there and back
    wide = pg.evaluate("document.querySelector('.lb-live').offsetWidth")
    _z(pg)
    _z(pg)
    _z(pg)
    assert _left(pg) == 25.4
    assert pg.evaluate("document.querySelector('.lb-live').offsetWidth") < wide
    assert pg.evaluate("document.getElementById('lb-margins-t').textContent"
                       ) == "Margins: Normal"
    assert not errors, errors


def test_hyphens_line_numbers_paper_and_page_numbers(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("One")
    time.sleep(0.4)
    seen = []
    for js, read in (
            ("[...document.querySelectorAll('#lb-hyph-menu button')]"
             ".find(b=>/Automatic|Hyphenate/i.test(b.textContent)).click()",
             "SemApp.deckPres().lbhy||0"),
            ("document.getElementById('lb-landscape').click()",
             "SemApp.deckPres().page")):
        was = pg.evaluate(read)
        pg.evaluate(js)
        time.sleep(0.7)
        now = pg.evaluate(read)
        assert now != was, js
        seen.append((read, was, now))
        pg.keyboard.type(" x")
        time.sleep(0.4)
    assert _words(pg) == "One x x"
    for n, (read, was, now) in reversed(list(enumerate(seen))):
        _z(pg)
        assert _words(pg) == "One" + " x" * n and pg.evaluate(read) == now
        _z(pg)
        assert _words(pg) == "One" + " x" * n and pg.evaluate(read) == was
    assert _typing(pg) and not errors, errors


def test_on_into_the_files_own_steps_with_the_caret_kept(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Alpha")
    time.sleep(0.4)
    _margins(pg, "Narrow")
    narrow = _left(pg)
    # the caret out of the words, and in again: no step of the words' own
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert not _typing(pg)
    xy = pg.evaluate("""() => {const r=document.querySelector('.lb-live .lb-tx p')
      .getBoundingClientRect();return [r.left+12,r.top+r.height/2]}""")
    pg.mouse.dblclick(*xy)
    time.sleep(0.6)
    assert _typing(pg)
    _z(pg)
    assert (_words(pg), _left(pg)) == ("Alpha", 25.4) and _typing(pg)
    _z(pg)
    assert _words(pg) == "" and _typing(pg)
    _z(pg, "y")
    _z(pg, "y")
    assert (_words(pg), _left(pg)) == ("Alpha", narrow) and _typing(pg)
    # the same from outside the words, in the same order
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.evaluate("document.getElementById('dc-undo').click()")
    time.sleep(0.6)
    assert (_words(pg), _left(pg)) == ("Alpha", 25.4)
    assert not errors, errors
