"""Undo stays with its file, with real keys in a real Chromium.

A file opened again from its row in File control, by a double-click in a
project's list, or by leaving its tab and coming back keeps its undo steps,
so Ctrl+Z works. This holds in a project and out of one, for slides and for
a logbook's text. A tab closed discards the steps, and a file changed while
it was away begins afresh.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import answer_name, center, click
from test_folders_in_a_browser import (  # noqa: F401
    _on_page,
    _open_from_page,
    page,
    site,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

def _n(pg):
    return pg.evaluate("SemApp.deckPres().slides.length")


def _undo_on(pg):
    return pg.evaluate("!document.getElementById('dc-undo').disabled")


def _key(pg, key):
    pg.evaluate("document.getElementById('deck-stage').focus()")
    pg.keyboard.press(key)
    time.sleep(0.6)


def _tab(pg, name):
    click(pg, "#top-tabstrip .top-pres-tab", 0, name)
    time.sleep(0.8)


def _intro(pg):
    """the project's Intro open, with one slide added; Methods open too"""
    _on_page(pg)
    _open_from_page(pg, "Climate - Methods")
    click(pg, "#sht-contents")
    _on_page(pg)
    _open_from_page(pg)
    assert _n(pg) == 4
    _key(pg, "Control+m")
    assert _n(pg) == 5 and _undo_on(pg)


def _double(pg, name):
    # over the slide editor the Files pane is tucked away until its edge
    # tab is hovered
    t = center(pg, "#filespane-tab")
    if t and t[2] > 0:
        pg.mouse.move(t[0], t[1], steps=2)
        time.sleep(0.3)
    at = center(pg, "#pjt-list .pjt-row", 0, name)
    assert at and at[2] > 0, name
    pg.mouse.move(at[0], at[1], steps=3)
    pg.mouse.dblclick(at[0], at[1])


def _control(pg):
    click(pg, "#sht-contents")
    _on_page(pg)


@pytest.mark.parametrize("way", ["own tab", "list", "File control",
                                 "another tab", "Home"])
def test_a_project_file_come_back_to_keeps_its_steps(page, way):  # noqa: F811
    pg = page
    _intro(pg)
    if way == "own tab":
        _tab(pg, "Intro")
    elif way == "list":
        _double(pg, "Intro")
    elif way == "File control":
        _control(pg)
        _open_from_page(pg)
    elif way == "another tab":
        _tab(pg, "Methods")
        assert pg.evaluate("SemApp.deckState().name") == "Climate - Methods"
        assert not _undo_on(pg)          # Methods has no steps of its own
        _tab(pg, "Intro")
    else:
        pg.evaluate("SemApp.goHome(true)")
        time.sleep(0.6)
        # (it comes back by itself; the project opens around it)
        pg.evaluate("SemApp.deckChoose('Climate - Intro')")
        time.sleep(0.8)
        assert _undo_on(pg)
        click(pg, "#qat-proj")
    time.sleep(0.8)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Intro"
    _key(pg, "Control+z")
    assert _n(pg) == 4, way
    # and the step undone is still there to redo, after the same trip
    _tab(pg, "Methods")
    _tab(pg, "Intro")
    _key(pg, "Control+y")
    assert _n(pg) == 5, way


def test_a_presentation_in_no_project_keeps_its_steps(page):  # noqa: F811
    pg = page
    for name in ("AGU 2026", "Course overview"):
        pg.evaluate(f"SemApp.deckChoose('{name}')")
        time.sleep(1.0)
    _key(pg, "Control+m")
    assert _n(pg) == 25
    _tab(pg, "AGU 2026")
    _key(pg, "Control+m")
    _tab(pg, "Course overview")
    # each has its own steps, not the other's
    _key(pg, "Control+z")
    assert _n(pg) == 24 and not _undo_on(pg)
    _tab(pg, "AGU 2026")
    n = _n(pg)
    _key(pg, "Control+z")
    assert _n(pg) == n - 1 and not _undo_on(pg)
    # opened again by name while it is on screen
    _key(pg, "Control+m")
    pg.evaluate("SemApp.deckChoose('AGU 2026')")
    time.sleep(0.8)
    _key(pg, "Control+z")
    assert _n(pg) == n - 1


def test_a_logbook_keeps_its_words_steps(page):  # noqa: F811
    pg = page
    _on_page(pg)
    _open_from_page(pg)
    click(pg, "#sht-add")
    click(pg, "#sht-new-log")
    answer_name(pg)
    pg.wait_for_function("document.activeElement.classList"
                         ".contains('lb-tx')", timeout=5000)
    pg.keyboard.type("first words")
    time.sleep(1.5)                      # a pause is a step
    pg.keyboard.press("Enter")
    pg.keyboard.type("second line")
    time.sleep(1.5)
    _tab(pg, "Intro")
    _tab(pg, "Logbook")
    _key(pg, "Control+z")
    assert pg.evaluate("SemApp.deckPres().flow.text") == "first words"


def test_a_tab_closed_lets_its_steps_go(page):  # noqa: F811
    pg = page
    # a project's file: its tab closed with another beside it, and with
    # none (File control, "nothing open")
    _intro(pg)
    for _ in range(2):
        pg.evaluate("""()=>document.querySelector(
          '#top-tabstrip .top-pres-tab.current .tab-b').click()""")
        time.sleep(0.8)
        if pg.evaluate("SemApp.deckState().name") == "Climate - Methods" \
                and pg.evaluate("SemApp.projPage()") == "":
            continue
        break
    _on_page(pg)
    _open_from_page(pg)
    assert _n(pg) == 5 and not _undo_on(pg)
    _key(pg, "Control+m")
    pg.evaluate("""()=>document.querySelector(
      '#top-tabstrip .top-pres-tab.current .tab-b').click()""")
    time.sleep(0.8)
    _on_page(pg)
    _open_from_page(pg)
    assert _n(pg) == 6 and not _undo_on(pg)
    # ...and one in no project
    pg.evaluate("SemApp.deckChoose('AGU 2026')")
    time.sleep(1.0)
    _key(pg, "Control+m")
    assert _undo_on(pg)
    pg.evaluate("""()=>document.querySelector(
      '#top-tabstrip .top-pres-tab.current .tab-b').click()""")
    time.sleep(0.8)
    pg.evaluate("SemApp.deckChoose('AGU 2026')")
    time.sleep(1.0)
    assert not _undo_on(pg)


@pytest.mark.parametrize("shown", ["Intro", "Methods"])
def test_a_slide_moved_between_files_ends_their_steps(page, shown):  # noqa: F811
    """Each holds half of a move, whichever is on screen: undone there, the
    slide would be in both files, or in neither. The move is undone on File
    control, both at once."""
    pg = page
    _on_page(pg)
    for name in ("Methods", "Intro"):
        if pg.evaluate("!!document.querySelector('#deck-folder')"):
            _open_from_page(pg, "Climate - " + name)
        else:
            _double(pg, name)
            time.sleep(0.8)
        _key(pg, "Control+m")
        assert _undo_on(pg)
    _tab(pg, shown)
    assert _undo_on(pg)
    _control(pg)
    row = "#deck-folder .fdp-row[data-deck='Climate - %s'] "
    click(pg, row % "Intro" + ".ct-go")
    time.sleep(0.6)
    click(pg, "#fdp-pv .fdp-tile", 0)
    time.sleep(0.4)
    click(pg, "#deck-folder .fdp-pick button", text="Move to")
    click(pg, ".sh-menu .vw-opt", text="Methods")
    time.sleep(0.8)
    other = "Intro" if shown == "Methods" else "Methods"
    for name in (shown, other):
        _open_from_page(pg, "Climate - " + name)
        assert _n(pg) == {"Intro": 4, "Methods": 7}[name]
        assert not _undo_on(pg), name
        _control(pg)
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    _open_from_page(pg, "Climate - Intro")
    assert _n(pg) == 5
