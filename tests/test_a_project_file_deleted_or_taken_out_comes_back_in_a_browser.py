"""A project's file deleted, or taken out of the project, comes back with
Undo, in a real Chromium.

A file of the project opened by itself is asked about as the project's own
(File > Delete presentation): deleted, it leaves the project's list too, and
Undo puts both back with the file on screen. Take out of the project is one
step of the same Undo: a file of the project's own has the name it had
there again (or the one it was given since), one linked in is back in the
list, and one that is nowhere any more leaves no dead row.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import deck
from test_a_projects_file_opens_by_itself_in_a_browser import (
    AT,
    METHODS,
    _from_home,
    _home,
)
from test_projects_in_a_browser import click, page, site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

MINE = ["Climate - Intro", "Climate - Methods", "Climate - Results"]


def _members(pg, project="Climate"):
    return [m["deck"] for m in _rec(pg, project)["members"]]


def _rec(pg, project="Climate"):
    return json.loads(pg.evaluate("n=>SemApp.deckRecord(n)", project))


def _names(pg):
    return pg.evaluate("SemApp.deckNames().map(p=>p.name)")


def _undo(pg):
    """the toast's own button"""
    click(pg, "#deck-toast .toast-act", text="Undo")
    time.sleep(0.8)


def _ask(pg, answer):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    said = pg.evaluate("document.getElementById('ask-dlg').innerText")
    click(pg, "#ask-dlg button", text=answer)
    time.sleep(0.8)
    return said


def _control(pg, project="Climate"):
    """the project's File control, on screen"""
    pg.evaluate("n=>{if(SemApp.projOn()!==n) SemApp.deckOpen(n);}", project)
    pg.wait_for_function("n=>SemApp.projOn()===n", arg=project, timeout=8000)
    if not pg.evaluate("!!document.getElementById('deck-folder')"):
        pg.evaluate("document.getElementById('sht-contents').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=8000)
    time.sleep(0.4)


def _options(pg, name, what):
    """a row of File control's menu, pressed"""
    click(pg, f"#deck-folder .fdp-row[data-deck='{name}'] .fdp-more")
    time.sleep(0.3)
    click(pg, "#pjt-menu .vw-opt", text=what)
    time.sleep(0.8)


def test_deleted_by_itself_it_leaves_the_project_and_undo_opens_it(
        page):   # noqa: F811
    pg = page
    _home(pg)
    _from_home(pg, "pres", "Methods")
    assert pg.evaluate(AT)["project"] == ""
    slides = pg.evaluate("SemApp.deckPres().slides.length")
    pg.evaluate("document.getElementById('mi-del').click()")
    said = _ask(pg, "Delete")
    assert "Delete “Methods”?" in said and "Undo brings it back" in said, said
    assert METHODS not in _names(pg)
    assert _members(pg) == [MINE[0], MINE[2]]
    _undo(pg)
    assert METHODS in _names(pg)
    assert _members(pg) == MINE
    assert _rec(pg)["members"][1]["loc"] == "chapters"
    at = pg.evaluate(AT)
    assert at["file"] == METHODS, at
    assert pg.evaluate("SemApp.deckPres().slides.length") == slides


def test_kept_it_stays_as_it_is(page):   # noqa: F811
    pg = page
    _home(pg)
    _from_home(pg, "pres", "Methods")
    pg.evaluate("document.getElementById('mi-del').click()")
    _ask(pg, "Keep")
    assert pg.evaluate(AT)["file"] == METHODS
    assert _members(pg) == MINE


def test_taken_out_it_comes_back_under_its_name(page):   # noqa: F811
    pg = page
    _control(pg)
    _options(pg, METHODS, "Take out of the project")
    assert "Methods" in _names(pg) and METHODS not in _names(pg)
    assert _members(pg) == [MINE[0], MINE[2]]
    _undo(pg)
    assert METHODS in _names(pg) and "Methods" not in _names(pg)
    assert _members(pg) == MINE
    assert _rec(pg)["members"][1]["loc"] == "chapters"
    assert pg.evaluate("!!document.querySelector(\"#deck-folder .fdp-row"
                       "[data-deck='Climate - Methods']\")")
    # out again, and given another name since: that is the name it keeps
    _options(pg, METHODS, "Take out of the project")
    assert pg.evaluate("SemDeckRename('Methods','Approach',true)") is True
    _undo(pg)
    assert _members(pg) == [MINE[0], "Climate - Approach", MINE[2]]
    assert "Climate - Approach" in _names(pg)
    assert not {"Approach", "Methods", METHODS} & set(_names(pg))


def test_a_linked_file_taken_out_comes_back(page, tmp_path):   # noqa: F811
    pg = page
    shelf = {"name": "Shelf", "kind": "binder", "slides": [],
             "members": [{"deck": "Shelf - Plan", "own": 1},
                         {"deck": "Loose talk"}], "at": "Shelf - Plan"}
    f = tmp_path / "shelf.junoview"
    f.write_text(json.dumps({"junoview": 1, "presentations": [
        deck("Shelf - Plan", 1), shelf]}), encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    pg.wait_for_function("SemApp.deckNames().some(p=>p.name==='Shelf')",
                         timeout=15000)
    time.sleep(0.6)
    _control(pg, "Shelf")
    assert _members(pg, "Shelf") == ["Shelf - Plan", "Loose talk"]
    _options(pg, "Loose talk", "Take out of the project")
    assert _members(pg, "Shelf") == ["Shelf - Plan"]
    assert "Loose talk" in _names(pg)
    _undo(pg)
    assert _members(pg, "Shelf") == ["Shelf - Plan", "Loose talk"]
    assert not _rec(pg, "Shelf")["members"][1].get("own")


def test_one_that_is_nowhere_any_more_leaves_no_row(page):   # noqa: F811
    pg = page
    _control(pg)
    _options(pg, METHODS, "Take out of the project")
    pg.evaluate("SemDeckDelete('Methods')")
    time.sleep(0.4)
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert _members(pg) == [MINE[0], MINE[2]]
    assert not {"Methods", METHODS} & set(_names(pg))
