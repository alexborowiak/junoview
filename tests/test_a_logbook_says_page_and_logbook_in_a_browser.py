"""The controls a logbook shares with a presentation say "page" and
"logbook" there, and a presentation's own words are back when one is on
screen again; the Headings pane lists numbered headings with their numbers.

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

SAYS = """() => {const t=s=>{const e=document.querySelector(s);
  return [e.textContent.trim().replace(/\\s+/g,' '),
          e.title.replace(/\\s+/g,' ')];};
  return {colours:t('#dsg-tokens'),group:t('.rbn-deckwide>.rbn-lab')[0],
    tight:t('[data-tidy="tight"]')[1],history:t('#hm-history')[1],
    comments:t('#comments-btn')[1],search:t('#rbn-search-in')[1],
    home:t('#rbn-tab-home')[1],
    stage:document.getElementById('deck-stage').getAttribute('aria-label'),
    sheet:document.querySelector('#sht-tabs .sht-tab'),
    swatch:t('.qk-sw')[1]};}"""


def _found(pg, words):
    """the rows Search lists for these words"""
    pg.click("#rbn-search-in")
    pg.keyboard.press("Control+a")
    pg.keyboard.type(words, delay=0)
    time.sleep(0.4)
    rows = pg.evaluate("[...document.querySelectorAll("
                       "'#rbn-search-list > *')].map(r=>r.textContent)")
    pg.keyboard.press("Escape")
    # (off the box again: its tip is its title only while not pointed at)
    pg.mouse.move(700, 500)
    time.sleep(0.2)
    return rows


def test_a_logbooks_words_and_a_presentations_back_again(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words.", delay=0)
    time.sleep(0.5)
    got = pg.evaluate(SAYS)
    assert got["colours"][0] == "Logbook colours"
    assert "every page" in got["colours"][1] and "slide" not in got["colours"][1]
    assert got["group"] == "Whole logbook"
    assert got["tight"] == "Close up the gaps between what is on this page"
    assert "this logbook" in got["history"] and "one page" in got["history"]
    assert "this page" in got["comments"] and "talk" not in got["comments"]
    # the tips and names written as the editor runs, too
    assert "the logbook" in got["search"] and "slide" not in got["search"]
    assert "slide" not in got["home"] and "styles" in got["home"]
    assert got["stage"] == "Page"
    # a file of one run is its tab along the top: no second tab below
    assert got["sheet"] is None
    assert "this logbook" in got["swatch"] and "deck" not in got["swatch"]
    # Search lists a logbook's commands, and none a logbook has no use for
    assert any(r.startswith("Code block") for r in _found(pg, "code block"))
    assert not [r for r in _found(pg, "animation") if "Add animation" in r]
    # a presentation: its own words, as they were written
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    time.sleep(0.4)
    pg.keyboard.press("Enter")
    time.sleep(2.0)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.deckPres().kind||''") == ""
    got = pg.evaluate(SAYS)
    assert got["colours"][0] == "Theme colours"
    assert got["group"] == "Whole presentation"
    assert got["tight"] == "Close up the gaps between what is on this slide"
    assert "this presentation" in got["history"]
    assert "the slides" in got["search"] and "slides" in got["home"]
    assert got["stage"] == "Slide" and got["sheet"] is None
    assert "this deck" in got["swatch"]
    # ...and none of a logbook's own furniture
    assert pg.evaluate("document.getElementById('sht-words').hidden")
    assert not pg.evaluate("document.querySelector("
                           "'[data-kw0],[data-kt0],[data-ka0]')")
    # ...nor, in Search, a logbook's commands: its paragraph styles, its
    # page's margins and numbers. "indent" finds Indent first
    assert not [r for r in _found(pg, "heading") if "Home › Styles" in r]
    assert not [r for r in _found(pg, "page") if "Layout › Page" in r]
    assert _found(pg, "indent")[0].startswith("Indent")
    # a notes page: Search finds commands only, and says so; then a
    # logbook again says the logbook's words, not the notes page's
    pg.evaluate("document.getElementById('pr-newnotes').click()")
    time.sleep(2)
    pg.keyboard.press("Enter")       # the question a new file asks: Create
    time.sleep(0.4)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert pg.evaluate("SemApp.deckPres().kind") == "notes"
    assert "Notes are found with Search notes" in pg.evaluate(SAYS)["search"]
    _new_logbook(pg)
    assert "the logbook" in pg.evaluate(SAYS)["search"]


def test_numbered_headings_are_listed_with_their_numbers(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for head, st in (("Methods", "h1"), ("Sampling", "h2"), ("Results", "h1")):
        pg.keyboard.type(head, delay=0)
        pg.evaluate(f"document.querySelector('.lb-st[data-st={st}]').click()")
        pg.keyboard.press("End")
        pg.keyboard.press("Enter")
        pg.keyboard.type("Some words under it.", delay=0)
        pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.6)
    nav = "[...document.querySelectorAll('.lb-nav-i')].map(b=>b.textContent)"
    assert pg.evaluate(nav) == ["Methods", "Sampling", "Results"]
    pg.evaluate("document.getElementById('lb-hnum').click()")
    pg.wait_for_function("document.querySelector('.lb-nav-i').textContent"
                         ".indexOf('1')===0", timeout=5000)
    gap = chr(0x2002)       # an en space after the number, as on the page
    assert pg.evaluate(nav) == ["1" + gap + "Methods",
                                "1.1" + gap + "Sampling",
                                "2" + gap + "Results"]
    said = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert said == "Headings numbered 1, 1.1, 1.1.1"
