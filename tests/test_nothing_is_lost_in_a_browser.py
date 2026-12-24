"""What was made, typed or deleted is kept, in a real Chromium.

A blank name is asked for again. A project's deleted files come back with
Undo, a picture with its bytes. One project's tabs stay its own. Words
being typed into a collection's note outlive a reload.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from test_projects_in_a_browser import (  # noqa: F401  (fixtures)
    click,
    page,
    site,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ASK = "!document.getElementById('ask-dlg').hidden"


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#deck-folder .fdp-row')]"
                       ".map(e=>e.innerText.split('\\n')[0].trim())")


def test_a_blank_name_is_asked_for_again(page):  # noqa: F811
    pg = page
    click(pg, "#sht-add")
    click(pg, "#sht-new-log")
    pg.wait_for_function(ASK, timeout=10000)
    pg.fill("#ask-in", "  ")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    assert pg.evaluate(ASK)
    assert "Type a name" in pg.inner_text("#ask-dlg")
    pg.fill("#ask-in", "Diary")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert not pg.evaluate(ASK)


def test_ticked_files_deleted_come_back_with_undo(page):  # noqa: F811
    pg = page
    click(pg, "#sht-contents")
    before = _rows(pg)
    click(pg, "#deck-folder .fdp-tick-all")
    pg.keyboard.press("Delete")
    pg.wait_for_function(ASK, timeout=10000)
    assert "Undo brings" in pg.inner_text("#ask-dlg")
    click(pg, "#ask-ok")
    time.sleep(0.8)
    assert len(_rows(pg)) < len(before)
    pg.keyboard.press("Control+z")
    time.sleep(1.2)
    assert _rows(pg) == before


def test_words_in_a_collection_note_outlive_a_reload(page):  # noqa: F811
    pg = page
    click(pg, "#ot-home")
    click(pg, "#welcome button", 0, "New")
    click(pg, "#welcome-newmenu button", 0, "Collection")
    pg.wait_for_function(ASK, timeout=10000)
    pg.fill("#ask-in", "Findings")
    pg.keyboard.press("Enter")
    time.sleep(1.2)
    click(pg, ".col-btn", 0, "Note")
    pg.keyboard.type("half a thought")
    pg.reload()
    pg.wait_for_function("document.querySelector('.col-note .note')",
                         timeout=60000)
    time.sleep(0.8)
    assert "half a thought" in pg.inner_text(".col-note .note")


def test_a_new_project_has_none_of_the_last_ones_tabs(page):  # noqa: F811
    pg = page
    pg.evaluate("window.showDirectoryPicker="
                "()=>navigator.storage.getDirectory()")
    pg.evaluate("SemApp.deckFolderNew()")
    pg.wait_for_function(ASK, timeout=10000)
    pg.fill("#ask-in", "Second")
    click(pg, "#ask-ok")
    pg.wait_for_function("SemApp.projOn()==='Second'", timeout=10000)
    time.sleep(0.8)
    assert pg.evaluate("[...document.querySelectorAll('#sht-tabs .sht-tab')]"
                       ".length") == 0
    assert pg.evaluate("SemApp.deckRecentNames().filter("
                       "p=>/^presentation/.test(p.name)).length") == 0
