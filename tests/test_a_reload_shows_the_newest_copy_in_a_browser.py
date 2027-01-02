"""What was changed a moment before a page was loaded again is on screen after
it, in Chromium against the real app. The browser's own store has the change
at once and the project file on disk only at the next autosave, so a file
opened by its address waits for the store: shown from the project file it
would be the older copy, and the next edit would be made to that. Opt-in like
every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": f"t{i}", "x": 4, "y": 6, "w": 40,
             "text": f"{name} {i}"}]} for i in (1, 2)]}


RECORDS = [_talk("Alpha"), _talk("Beta"), _talk("Thesis - Talk"), {
    "name": "Thesis", "kind": "binder", "slides": [], "at": "", "dirs": [],
    "members": [{"deck": "Thesis - Talk", "own": 1}],
    "files": [{"id": "ftxt", "path": "notes.txt", "type": "text/plain",
               "size": 5, "text": "hello"}]}]

ROWS = """()=>[...document.querySelectorAll(
  '#deck-folder .fdp-files>[data-key]')].map(r=>r.dataset.key)"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Beta", width=1300) as page:
        page.home = tmp_path
        yield page


def _on_disk(pg, name: str) -> dict:
    text = (pg.home / "junoview_project.json").read_text("utf-8")
    return next(r for r in json.loads(text)["presentations"]
                if r["name"] == name)


def _ready(pg):
    pg.wait_for_function("window.SemApp&&!!(SemApp.deckState"
                         "&&SemApp.deckState())", timeout=60000)
    pg.wait_for_timeout(1000)


def _words(pg) -> str:
    return pg.inner_text("#deck-stage .annot-layer .an-item").strip()


def _type(pg, words: str):
    pg.locator("#deck-stage .annot-layer .an-item").first.dblclick()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(words)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)


def test_a_presentation_opened_by_its_address(pg):
    """Edited in one window, and opened by its address in the next, with
    another file the last one shown."""
    _type(pg, " more")
    was = _on_disk(pg, "Beta")["slides"][0]["annots"][0]["text"]
    assert was == "Beta 1"      # autosave has still to come
    root = pg.url.split("#")[0]
    other = pg.context.new_page()
    other.goto(root + "#/pres/Alpha/s1")
    _ready(other)
    pg.close()
    other.close()
    page = other.context.new_page()
    page.goto(root + "#/pres/Beta/s1")
    _ready(page)
    assert _words(page) == "Beta 1 more"
    _type(page, " still")
    rec = json.loads(page.evaluate("SemApp.deckRecord('Beta')"))
    assert rec["slides"][0]["annots"][0]["text"] == "Beta 1 more still"


def test_a_project_loaded_again(pg):
    pg.evaluate("SemApp.deckFolderOpen('Thesis')")
    pg.wait_for_selector("#deck-folder .fdp-row")
    pg.click("#fc-new-folder")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.keyboard.type("Fresh")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    assert not _on_disk(pg, "Thesis").get("dirs")
    pg.reload()
    _ready(pg)
    assert pg.evaluate(ROWS) == ["p:Fresh", "f:ftxt", "d:Thesis - Talk"]
