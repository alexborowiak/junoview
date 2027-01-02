"""The pages of a project that are not decks (a text file, references, a
picture) and the References page over the editor, in Chromium against the
real app: each has an address, so a reload and Back come to it; what is typed
on a text file's page is in a save made a moment later, and in a reload; and
References goes back to the very page it was opened from. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
from urllib.parse import unquote

import pytest

from app_browser_helpers import app, chromium

BIB = "@article{doe2019,title={Ice},author={Doe, J.},year={2019}}\n"


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": f"t{i}", "x": 4, "y": 6, "w": 40,
             "text": f"{name} {i}"}]} for i in (1, 2)]}


RECORDS = [_talk("Thesis - Talk"), {
    "name": "Thesis", "kind": "binder", "slides": [], "at": "", "dirs": [],
    "members": [{"deck": "Thesis - Talk", "own": 1}],
    "files": [{"id": "ftxt", "path": "notes.txt", "type": "text/plain",
               "size": 5, "text": "hello"},
              {"id": "fbib", "path": "refs.bib", "type": "text/x-bibtex",
               "size": len(BIB), "text": BIB}]}]

#: Where the editor is: the address, the page or deck up, the slide.
AT = """()=>[location.hash,
  document.getElementById('deck-folder')?'File control'
    :SemApp.projPage()||(SemApp.deckState()||{}).name||'',
  SemApp.projOn()]"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Thesis", width=1300,
             wait="#deck-folder .fdp-row") as page:
        page.home = tmp_path
        yield page


def _at(pg) -> tuple[str, str, str]:
    h, up, proj = pg.evaluate(AT)
    return unquote(h), up, proj


def _open(pg, key: str):
    """A file opened from File control by a double-click."""
    pg.locator(f'#deck-folder .fdp-files>[data-key="{key}"]').dblclick()
    pg.wait_for_timeout(800)


def _ready(pg):
    """The page loaded again, and the editor with it."""
    pg.reload()
    pg.wait_for_function("window.SemApp&&typeof SemApp.projPage==='function'"
                         "&&!!SemApp.deckState()", timeout=60000)
    pg.wait_for_timeout(1200)


def _typed(pg, words: str):
    pg.click("#pfp-src")
    pg.keyboard.press("Control+End")
    pg.keyboard.type(words)


def _kept(pg, where: str) -> str:
    """notes.txt, as the app has it or as the folder's file does."""
    if where == "app":
        rec = json.loads(pg.evaluate("SemApp.deckRecord('Thesis')"))
    else:
        text = (pg.home / "junoview_project.json").read_text("utf-8")
        rec = next(r for r in json.loads(text)["presentations"]
                   if r.get("kind") == "binder")
    return next(f["text"] for f in rec["files"] if f["id"] == "ftxt")


def test_words_just_typed_are_saved_and_survive_a_reload(pg):
    _open(pg, "f:ftxt")
    _typed(pg, " one")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(900)
    assert _kept(pg, "file") == "hello one"
    _typed(pg, " two")
    _ready(pg)
    assert _kept(pg, "app") == "hello one two"
    # the page is the one that was up, with its words
    assert _at(pg)[1] == "f:ftxt"
    assert pg.input_value("#pfp-src") == "hello one two"


def test_words_go_to_their_own_file(pg):
    """A word typed in one file and the next in another, both within the
    moment a file's words wait."""
    _open(pg, "f:fbib")
    pg.click("#sht-contents")
    pg.wait_for_timeout(300)
    _open(pg, "f:ftxt")
    _typed(pg, " here")
    pg.click('#sht-tabs .sht-tab[data-key="f:fbib"]')
    _typed(pg, "% there")
    pg.wait_for_timeout(900)
    rec = json.loads(pg.evaluate("SemApp.deckRecord('Thesis')"))
    assert [f["text"] for f in rec["files"]] == ["hello here",
                                                 BIB + "% there"]


def test_a_page_has_an_address(pg):
    start = pg.evaluate("history.length")
    _open(pg, "f:fbib")
    assert _at(pg) == ("#/pres/Thesis/files/f:fbib", "f:fbib", "Thesis")
    _ready(pg)
    assert _at(pg) == ("#/pres/Thesis/files/f:fbib", "f:fbib", "Thesis")
    # one step of the history, however often it is loaded
    assert pg.evaluate("history.length") == start + 1
    pg.evaluate("history.back()")
    pg.wait_for_timeout(900)
    assert _at(pg) == ("#/pres/Thesis/files", "File control", "Thesis")
    pg.evaluate("history.forward()")
    pg.wait_for_timeout(900)
    assert _at(pg)[1] == "f:fbib"


def test_file_control_comes_back_once_over_what_it_was_up_over(pg):
    _open(pg, "f:ftxt")
    pg.click("#sht-contents")
    pg.wait_for_timeout(300)
    there = _at(pg)
    assert there == ("#/pres/Thesis/files/f:ftxt", "File control", "Thesis")
    steps = pg.evaluate("history.length")
    _ready(pg)
    assert _at(pg) == there
    assert pg.evaluate("history.length") == steps
    # a file opened after the reload is the one Forward goes to, with
    # nothing over it
    _open(pg, "d:Thesis - Talk")
    there = _at(pg)
    assert there == ("#/pres/Thesis - Talk/s1", "Thesis - Talk", "Thesis")
    pg.evaluate("history.back()")
    pg.wait_for_timeout(900)
    assert _at(pg)[1] == "f:ftxt"
    pg.evaluate("history.forward()")
    pg.wait_for_timeout(900)
    assert _at(pg) == there


def test_references_goes_back_to_where_it_was_opened(pg):
    # from the references file's own page
    _open(pg, "f:fbib")
    there = _at(pg)
    pg.locator("#deck-pfile button", has_text="All references").click()
    pg.wait_for_selector("#refs-page:not([hidden]) .rf-row")
    pg.click("#rf-close")
    pg.wait_for_timeout(1000)
    assert _at(pg) == there
    # from the second slide of a talk, by File's own row
    pg.click("#sht-contents")
    pg.wait_for_timeout(300)
    _open(pg, "d:Thesis - Talk")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(300)
    there = _at(pg)
    assert there == ("#/pres/Thesis - Talk/s2", "Thesis - Talk", "Thesis")
    steps = pg.evaluate("history.length")
    pg.click("#dc-file")
    pg.click("#dc-menu .jv-rf-page")
    pg.wait_for_selector("#refs-page:not([hidden])")
    assert pg.evaluate("history.length") == steps + 1
    pg.evaluate("history.back()")
    pg.wait_for_timeout(1000)
    assert _at(pg) == there
    pg.evaluate("history.forward()")
    pg.wait_for_selector("#refs-page:not([hidden])")
    pg.click("#rf-close")
    pg.wait_for_timeout(1000)
    assert _at(pg) == there
    # its tab, once the editor is back over it, opens it again
    pg.click("#dc-file")
    pg.click("#dc-menu .jv-rf-page")
    pg.wait_for_selector("#refs-page:not([hidden])")
    pg.locator("#top-tabstrip .top-pres-main").first.click()
    pg.wait_for_selector("#deck-folder")
    pg.click("#ot-refs")
    pg.wait_for_selector("#refs-page:not([hidden])", timeout=5000)
