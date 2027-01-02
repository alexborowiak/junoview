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


def test_a_step_that_changed_nothing_takes_no_press_of_undo(page):
    """Contents pressed again on an up-to-date list writes the same lines
    over: one Ctrl+Z still takes the list away."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Ice", delay=0)
    pg.keyboard.press("Control+Alt+1")
    time.sleep(0.5)
    words = ("() => [...document.querySelectorAll('.lb-live .lb-tx > *')]"
             ".map(p => p.textContent)")
    for _ in range(2):
        pg.evaluate("document.getElementById('lb-toc').click()")
        time.sleep(0.5)
    assert len(pg.evaluate(words)) == 3
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    assert pg.evaluate(words) == ["Ice"]
    pg.keyboard.press("Control+y")
    time.sleep(0.4)
    assert len(pg.evaluate(words)) == 3


def test_a_size_set_in_one_section_is_paged_for_in_the_others(page):
    """The running text has one size: made bigger from the second section,
    the first needs more pages, and has them."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for k in range(30):
        pg.keyboard.type(f"Line {k}", delay=0)
        pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(0.6)
    pages = """() => {const s = SemApp.deckPres().slides;
      return s.filter(x => (x.sec || '') === (s[0].sec || '')).length;}"""
    before = pg.evaluate(pages)
    pg.keyboard.press("Escape")     # none being typed: the whole text
    time.sleep(0.3)
    for _ in range(8):
        pg.evaluate("document.getElementById('fmt-bigger').click()")
        time.sleep(0.1)
    time.sleep(0.8)
    assert pg.evaluate(pages) > before


def _html(pg):
    return pg.evaluate("""() => [...document
      .querySelectorAll('.lb-live .lb-tx > *')].map(p => [
        p.dataset.st || '', p.textContent, [...p.querySelectorAll('span')]
          .filter(s => s.style.fontSize).map(s => s.textContent),
        !!p.querySelector('b')])""")


def _press_id(pg, id_):
    x, y = pg.evaluate("""i => {const r = document.getElementById(i)
      .getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height / 2];}""", id_)
    pg.mouse.click(x, y)
    time.sleep(0.3)


def test_clear_with_only_a_caret_clears_its_line(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.press("Control+Alt+1")
    pg.keyboard.type("Head", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.press("Control+b")
    pg.keyboard.type("one", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("two", delay=0)
    time.sleep(0.4)
    size = "() => SemApp.deckPres().slides[0].annots[0].size"
    was = pg.evaluate(size)
    _press_id(pg, "fmt-clear")
    assert _html(pg) == [["h1", "Head", [], False], ["", "one", [], True],
                         ["", "two", [], False]]
    assert pg.evaluate(size) == was


def test_typing_goes_on_after_a_word_is_sized_from_the_caret(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("ice one", delay=0)
    pg.keyboard.press("ArrowLeft")      # in the word: it is the word's
    _press_id(pg, "fmt-bigger")
    _press_id(pg, "fmt-bigger")
    pg.keyboard.press("End")
    pg.keyboard.type(" two", delay=0)
    assert _html(pg) == [["", "ice one two", ["one two"], False]]


def test_a_size_at_a_words_end_is_for_what_is_typed_next(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("ice one", delay=0)
    _press_id(pg, "fmt-bigger")
    _press_id(pg, "fmt-bigger")
    pg.keyboard.type(" two", delay=0)
    assert _html(pg) == [["", "ice one two", [" two"], False]]


def test_a_size_set_between_words_is_for_the_words_typed_next(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("ice", delay=0)
    pg.keyboard.press("Enter")
    _press_id(pg, "fmt-size")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("20", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.3)
    pg.keyboard.type("Wide", delay=0)
    assert _html(pg) == [["", "ice", [], False],
                         ["", "Wide", ["Wide"], False]]
    assert pg.evaluate("document.getElementById('fmt-size').value") == "20"


def test_a_colour_with_only_a_caret_is_its_words_not_the_logbooks(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("ice one", delay=0)
    swatch = """w => {const b = [...document.querySelectorAll(w + ' button')]
      .filter(x => x.offsetWidth)[1];b.dispatchEvent(new MouseEvent(
        'mousedown', {bubbles: true, cancelable: true}));b.click();}"""
    pg.keyboard.press("ArrowLeft")      # in the word: it is the word's
    pg.evaluate(swatch, "#fmt-txquick")
    pg.keyboard.press("End")
    pg.keyboard.type(" two ", delay=0)
    pg.evaluate(swatch, "#fmt-hlquick")
    pg.keyboard.type("lit", delay=0)
    got = pg.evaluate("""() => {const t = document
      .querySelector('.lb-live .lb-tx');
      return [[...t.querySelectorAll('span')].filter(s => s.style.color)
        .map(s => s.textContent).join(''), [...t.querySelectorAll('[data-hl]')]
        .map(s => s.textContent),
        SemApp.deckPres().slides[0].annots[0].color || '']}""")
    assert got == ["one two lit", ["lit"], ""]
