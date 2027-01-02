"""File control of a project, by mouse and keyboard, in Chromium against the
real app: the folder just made is the one picked, and New makes files where
the picked row is; the list is a tree to the arrow keys; a name already taken
is said in the question, which keeps what was typed; a file keeps its ending
when it is renamed; and a copy is the one picked. Opt-in like every Chromium
check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str, **kw) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40,
             "text": name}]}], **kw}


def _file(fid: str, path: str, kind: str, text: str | None = None) -> dict:
    return {"id": fid, "path": path, "type": kind, "size": 9,
            **({"text": text} if text is not None else {"w": 4, "h": 3})}


OWN = {"Talk": "", "Methods": "", "Inside": "Figures", "Deep": "Figures/Raw"}
THESIS = {"name": "Thesis", "kind": "binder", "slides": [], "at": "",
          "dirs": ["Figures", "Figures/Raw", "Zeta"],
          "files": [_file("fpic", "plot.png", "image/png"),
                    _file("fbib", "refs.bib", "text/x-bibtex", "% none\n"),
                    _file("ftxt", "Figures/read me.txt", "text/plain", "hi")],
          "members": [{"deck": "Thesis - " + n, "own": 1,
                       **({"loc": at} if at else {})}
                      for n, at in OWN.items()]}
RECORDS = [_talk("Thesis - " + n) for n in OWN] + [
    THESIS, _talk("Alone"), _talk("Second"),
    {"name": "Paper", "kind": "binder", "slides": [], "at": "", "dirs": [],
     "files": [], "members": []}]

#: The rows of the list: how deep, the name, "*" for the one picked.
ROWS = """()=>[...document.querySelectorAll('#deck-folder .fdp-files>[data-key]')]
  .map(r=>(r.classList.contains('is-sel')?'*':'')
    +'>'.repeat(+r.dataset.depth||0)+(r.dataset.nm
      ||(r.dataset.path||r.dataset.key).split('/').pop()))"""
#: The question on screen: its heading, its box, what is selected there and
#: what it says under the box.
ASKED = """()=>{const d=document.getElementById('ask-dlg'),
  i=document.getElementById('ask-in');
  return !d||d.hidden?null:[document.getElementById('ask-t').textContent,
    i.value,i.value.slice(i.selectionStart,i.selectionEnd),
    document.getElementById('ask-note').textContent];}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Thesis", width=1300,
             wait="#deck-folder .fdp-row") as page:
        yield page


def _row(pg, name: str, button: str = "left"):
    """A press on the row called ``name``."""
    at = pg.evaluate("""n=>{const r=[...document.querySelectorAll(
      '#deck-folder .fdp-files>[data-key]')].find(r=>(r.dataset.nm
        ||(r.dataset.path||r.dataset.key).split('/').pop())===n);
      if(!r) return null;r.scrollIntoView({block:'nearest'});
      const b=r.getBoundingClientRect();
      return [b.left+b.width/2,b.top+b.height/2];}""", name)
    assert at, f"no row {name}: {pg.evaluate(ROWS)}"
    pg.mouse.click(*at, button=button)
    pg.wait_for_timeout(200)


def _picked(pg) -> list[str]:
    return [r.lstrip("*>") for r in pg.evaluate(ROWS) if r[0] == "*"]


def _keys(pg, keys: str) -> list[str]:
    for k in keys.split():
        pg.keyboard.press(k)
        pg.wait_for_timeout(120)
    return _picked(pg)


def _answer(pg, text: str, wait: int = 500):
    """What the question says once ``text`` is typed in place of what is
    selected in it and Enter pressed: None when it has closed."""
    pg.keyboard.type(text)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(wait)
    return pg.evaluate(ASKED)


def _menu(pg, words: str, of: str = ".pj-menu"):
    """A press on the row of the open menu that says ``words``."""
    pg.locator(f"{of} button", has_text=words).first.click()
    pg.wait_for_timeout(300)


def _project(pg, name: str = "Thesis") -> dict:
    """The project's record, as the app keeps it."""
    return json.loads(pg.evaluate("n=>SemApp.deckRecord(n)", name))


def test_what_is_made_goes_where_the_picked_row_is(pg):
    # beside a file picked in the list
    _row(pg, "Inside")
    pg.click("#fc-new-pres")
    pg.wait_for_timeout(300)
    asked = pg.evaluate(ASKED)
    assert "Figures" in asked[0], asked
    pg.keyboard.press("Escape")
    # a folder just made is the row picked, and no longer the file before it
    _row(pg, "Zeta")
    pg.click("#fc-new-folder")
    pg.wait_for_timeout(300)
    assert pg.evaluate(ASKED)[0] == "New folder in “Zeta”"
    assert _answer(pg, "Beta") is None
    assert _picked(pg) == ["Beta"]
    assert _keys(pg, "F2") == ["Beta"]
    assert pg.evaluate(ASKED)[0] == "Rename the folder “Beta”"
    pg.keyboard.press("Escape")
    # and once Undo has taken it back it is no place for a file
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert "Beta" not in str(pg.evaluate(ROWS))
    pg.click("#fc-new-folder")
    pg.wait_for_timeout(300)
    assert pg.evaluate(ASKED)[0] == "New folder"
    pg.keyboard.press("Escape")


@pytest.mark.parametrize("on_row", [False, True])
def test_the_list_is_a_tree_to_the_keys(pg, on_row):
    _row(pg, "Inside")
    if on_row:
        pg.evaluate("document.querySelector('#deck-folder .is-sel .ct-go')"
                    ".focus()")
    shown = len(pg.evaluate(ROWS))
    # a file's Left is its folder; then it shuts, and opens again
    assert _keys(pg, "ArrowLeft") == ["Figures"]
    assert _keys(pg, "ArrowLeft") == ["Figures"]
    assert len(pg.evaluate(ROWS)) == shown - 4
    assert _keys(pg, "ArrowRight") == ["Figures"]
    assert len(pg.evaluate(ROWS)) == shown
    # Enter on a folder does what a click on it does
    assert _keys(pg, "Enter") == ["Figures"]
    assert len(pg.evaluate(ROWS)) == shown - 4
    assert _keys(pg, "Enter ArrowDown") == ["Raw"]
    assert len(pg.evaluate(ROWS)) == shown
    assert _keys(pg, "End") == ["g:images"]
    assert pg.evaluate(ROWS)[-1] == "*g:images"
    assert _keys(pg, "Home") == ["Figures"]
    if on_row:
        assert pg.evaluate("!!document.activeElement.closest("
                           "'#deck-folder .is-sel')")


def test_a_taken_name_is_said_in_the_question(pg):
    # a folder, whatever the capitals; its own name may change its capitals
    _row(pg, "Zeta")
    _keys(pg, "F2")
    assert _answer(pg, "figures")[1:] == [
        "figures", "", "There is a folder called “figures” already"]
    pg.keyboard.press("Control+a")
    assert _answer(pg, "zeta") is None
    assert _project(pg)["dirs"] == ["Figures", "Figures/Raw", "zeta"]
    # a file of the project
    _row(pg, "plot.png")
    _keys(pg, "F2")
    pg.keyboard.press("Control+a")
    assert _answer(pg, "Refs.bib")[3] \
        == "There is a file called “Refs.bib” already"
    pg.keyboard.press("Escape")
    # a photo album
    for name, said in (("Maps", None),
                       ("maps", "There is a photo album called “maps” "
                                "already")):
        pg.click("#fc-new-album")
        pg.wait_for_timeout(300)
        got = _answer(pg, name)
        assert (got and got[3]) == said, got
        pg.keyboard.press("Escape")
    # the files and the projects of Home
    pg.click("#ot-home")
    pg.wait_for_timeout(700)
    for name in ("Alone", "Thesis"):
        pg.locator(".recent-i", has_text=name).first.click(button="right")
        _menu(pg, "Rename", ".tm-menu")
        assert _answer(pg, "Second")[1:] == [
            "Second", "", "There is already a file called “Second”"], name
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)


def test_a_file_keeps_its_ending(pg):
    _row(pg, "refs.bib")
    _keys(pg, "F2")
    assert pg.evaluate(ASKED)[:3] == ["Rename “refs.bib”", "refs.bib", "refs"]
    assert _answer(pg, "library") is None
    # the ending typed over with the rest comes back
    _row(pg, "plot.png")
    _keys(pg, "F2")
    pg.keyboard.press("Control+a")
    assert _answer(pg, "Fig 1.2") is None
    assert [(f["path"], f["type"]) for f in _project(pg)["files"]][:2] == [
        ("Fig 1.2.png", "image/png"), ("library.bib", "text/x-bibtex")]


def test_a_copy_is_the_one_picked(pg):
    for name, copy in (("Talk", "Talk copy"), ("refs.bib", "refs 2.bib")):
        _row(pg, name, "right")
        _menu(pg, "Duplicate here")
        pg.wait_for_timeout(300)
        assert _picked(pg) == [copy]
        _keys(pg, "F2")
        assert pg.evaluate(ASKED)[0] == f"Rename “{copy}”"
        pg.keyboard.press("Escape")


def test_a_move_done_again_says_the_same(pg):
    """Undo of a move leaves the name free where the file had gone, so Redo
    does not call the file by another."""
    _row(pg, "refs.bib", "right")
    _menu(pg, "Move to project")
    _menu(pg, "Paper")
    said = pg.inner_text("#deck-toast")
    assert said == "Moved “refs.bib” to the project “Paper” Undo"
    for keys, there in (("Control+z", []), ("Control+y", ["refs.bib"])) * 2:
        _keys(pg, keys)
        pg.wait_for_timeout(300)
        assert [f["path"] for f in _project(pg, "Paper").get("files", [])
                ] == there
    assert pg.inner_text("#deck-toast") == said


def test_a_phones_width_has_every_name_and_button(pg):
    """At 375 px, Large icons ran past the window's edge, and with the
    details shown no file had a name."""
    pg.set_viewport_size({"width": 375, "height": 780})
    pg.wait_for_timeout(400)
    past = """()=>[...document.querySelectorAll('#deck-folder button')]
      .filter(b=>b.getClientRects().length
        &&b.getBoundingClientRect().right>innerWidth).map(b=>b.textContent)"""
    cut = """()=>[...document.querySelectorAll('#deck-folder .ct-nm')]
      .filter(n=>n.getBoundingClientRect().width<8
        ||n.scrollWidth>n.clientWidth+1).map(n=>n.textContent)"""
    assert pg.evaluate(past) == []
    assert pg.evaluate(cut) == []
    pg.click("#deck-folder .fdp-detbtn")
    pg.wait_for_timeout(300)
    assert pg.evaluate(past) == []
    assert pg.evaluate(cut) == []
