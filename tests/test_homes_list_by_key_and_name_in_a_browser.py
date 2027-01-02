"""Home's list of files, by keyboard and by name, in Chromium against the real
app: the keyboard keeps its place when a file is renamed, deleted, pinned or
taken off the list; name order goes by the names the rows show; what was taken
off the list is found by Find, and is back once it is opened again. Opt-in
like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40,
             "text": name}]}]}


def _project(name: str, *files: str) -> list[dict]:
    own = [f"{name} - {f}" for f in files]
    return [_talk(n) for n in own] + [
        {"name": name, "kind": "binder", "slides": [], "at": "",
         "members": [{"deck": n, "own": 1} for n in own]}]


RECORDS = [_talk(f"Talk {i}") for i in range(1, 14)] + _project(
    "Thesis", "Talk") + _project("Paper", "Draft")

#: The names of the rows on screen.
ROWS = """()=>[...document.querySelectorAll('#welcome .recent-i')]
  .filter(r=>r.getClientRects().length)
  .map(r=>r.querySelector('.recent-nm').textContent)"""
#: What has the keyboard: the row's name, and which of its buttons.
AT = """()=>{const a=document.activeElement,r=a.closest('.recent-i');
  return r?[r.querySelector('.recent-nm').textContent,
    (/recent-(pin|bin|x)/.exec(a.className)||['row'])[0]]
    :[a.tagName+'#'+a.id,''];}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Talk 13") as page:
        page.click("#ot-home")
        page.wait_for_selector("#welcome-all .recent-i")
        yield page


def _find(pg, words: str) -> list[str]:
    pg.click("#wj-all-find")
    pg.keyboard.press("Control+A")
    pg.keyboard.type(words) if words else pg.keyboard.press("Backspace")
    pg.wait_for_timeout(250)
    return pg.evaluate(ROWS)


def _answer(pg, words: str = ""):
    """The question on screen, answered with its first button."""
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    if words:
        pg.keyboard.press("Control+A")
        pg.keyboard.type(words)
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#ask-dlg", state="hidden")
    pg.wait_for_timeout(300)


def test_the_keyboard_keeps_its_place_in_the_list(pg):
    """Every change makes the list again, and each left the keyboard on
    nothing: the next arrow key went nowhere."""
    assert _find(pg, "talk 1") == [
        "Talk 13", "Talk 1", "Talk 10", "Talk 11", "Talk 12"]
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate(AT) == ["Talk 1", "row"]
    # a new name: on the row that has it
    pg.keyboard.press("F2")
    _answer(pg, "Talk 1b")
    assert pg.evaluate(AT) == ["Talk 1b", "row"]
    # deleted: on the row now in its place
    pg.keyboard.press("Delete")
    _answer(pg)
    assert pg.evaluate(ROWS) == ["Talk 13", "Talk 10", "Talk 11", "Talk 12"]
    assert pg.evaluate(AT) == ["Talk 10", "row"]
    # its pin, pressed and pressed again where it is
    pg.keyboard.press("Tab")
    pg.keyboard.press("Enter")
    assert pg.evaluate(AT) == ["Talk 10", "recent-pin"]
    assert pg.evaluate("SemApp.deckRecentNames().filter(p=>p.pinned)"
                       ".map(p=>p.name)") == ["Talk 10"]
    pg.keyboard.press("Enter")
    assert pg.evaluate(AT) == ["Talk 10", "recent-pin"]
    # taken off the list by its cross: on the row now in its place
    _find(pg, "")
    rows = pg.evaluate(ROWS)
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Tab")
    pg.keyboard.press("Tab")
    assert pg.evaluate(AT) == [rows[0], "recent-x"]
    pg.keyboard.press("Enter")
    assert pg.evaluate(ROWS)[0] == rows[1]
    assert pg.evaluate(AT) == [rows[1], "row"]
    # a mouse's press moves no keyboard: the page is left as it is
    pg.click("#welcome-side-folder")
    pg.click("#welcome-folders .recent-i .recent-pin")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.activeElement===document.body")


def test_a_project_renamed_by_key_keeps_the_keyboard(pg):
    pg.click("#welcome-side-folder")
    assert pg.evaluate(ROWS) == ["Paper", "Thesis"]
    pg.focus("#welcome-folders .recent-i")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("F2")
    _answer(pg, "Article")
    assert pg.evaluate(ROWS) == ["Article", "Paper"]
    assert pg.evaluate(AT) == ["Article", "row"]


def test_name_order_goes_by_the_names_shown(pg):
    """A project's "Talk" is kept as "Thesis - Talk" and was sorted there,
    after every other Talk and the project itself."""
    pg.select_option("#wj-all-sort", "name")
    got = _find(pg, "t")
    assert got.index("Talk") < got.index("Talk 1") < got.index("Talk 2")
    assert got == sorted(got, key=lambda n: [
        (0, int(w), "") if w.isdigit() else (1, 0, w.lower())
        for w in n.split()])
    # the button's other state says what this order has first
    _find(pg, "")
    pg.click("#welcome-all-more")
    assert pg.inner_text("#welcome-all-more") == "Show the first 12"
    pg.select_option("#wj-all-sort", "")
    assert pg.inner_text("#welcome-all-more") == "Show the newest 12"


def test_what_was_taken_off_the_list_is_found_and_comes_back(pg):
    """A project taken off the list stayed off it when it was opened again,
    and Find said that no file had that name."""
    cross = "{} .recent-i:has(.recent-nm:text-is('{}')) .recent-x:not(.recent-bin)"
    pg.click("#welcome-side-folder")
    pg.click(cross.format("#welcome-folders", "Thesis"))
    assert pg.evaluate(ROWS) == ["Paper"]
    # the way back in the message, as a file's
    pg.click("#doc-toast button")
    assert sorted(pg.evaluate(ROWS)) == ["Paper", "Thesis"]
    pg.click(cross.format("#welcome-folders", "Thesis"))
    assert pg.evaluate(ROWS) == ["Paper"]
    pg.click("#welcome-side-all")
    assert "Thesis" not in pg.evaluate(ROWS)
    # a file, too; both are found by name, each with its way back
    pg.click(cross.format("#welcome-all", "Talk 13"))
    assert _find(pg, "talk 13") == ["Talk 13"]
    title = "q=>document.querySelector(q).title"
    assert pg.evaluate(title, cross.format("#welcome-all", "Talk 13")
                       .replace(":text-is('Talk 13')", "")) == (
        "Show “Talk 13” in this list again")
    # (and a project's files with it)
    assert _find(pg, "thesis") == ["Talk", "Thesis"]
    assert pg.evaluate("document.querySelector('#welcome-all "
                       "[data-project=Thesis] .recent-x').title") == (
        "Show “Thesis” in this list again")
    # opened again, the project is on the list again
    pg.click("#welcome-all [data-project=Thesis] .recent-sub")
    pg.wait_for_selector("#deck-folder .fdp-row")
    pg.click("#ot-home")
    pg.click("#welcome-side-folder")
    pg.wait_for_timeout(300)
    assert sorted(pg.evaluate(ROWS)) == ["Paper", "Thesis"]
