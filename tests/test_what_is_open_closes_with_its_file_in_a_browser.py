"""What is open over a file goes with it, in Chromium against the real app:

* a note left open is kept, and is not left over the next file, the show or a
  notes page whose tab was closed;
* the notes' other windows go the same way (a picture seen whole, Go to a
  note, Edit labels, Edit types, Edit views, a drawing), a name half typed and
  a drawing half drawn kept;
* a menu of the ribbon goes as another tab is pressed;
* History goes with Back, and nothing of the first file is put in the next;
* nothing stands over a show started with F5: not Contents, the slide
  sorter, All text, Help, Interactive guides, or Find & replace;
* Find & replace, worked beside the page, goes on with the next file and is
  gone at Home.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str, *words: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": f"t{i}", "x": 4, "y": 6, "w": 40,
             "text": w}]} for i, w in enumerate(words)]}


DOT = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAA"
       "AADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
NOTES = {"name": "Notes", "kind": "notes", "labels": ["alpha"],
         "cards": [{"id": "k1", "title": "First", "text": "Some words",
                    "labels": ["alpha"], "made": 5, "at": 5,
                    "pics": [{"id": "p1", "src": DOT, "w": 8, "h": 6}]}],
         "slides": [{"layout": "blank", "panes": []}]}
RECORDS = [_talk("talk", "One", "Two", "Three"), _talk("other", "Else"),
           NOTES]

#: What stands over the page: dialogs, menus, sheets and the app's windows.
UP = """()=>[...document.querySelectorAll('[role=dialog],[role=menu],.sh-menu,'
 +'.aa-dlg,.deck-overview,.deck-history,.deck-design,.deck-parts,.find-pop,'
 +'.jn-modal,.gdl,.helpdlg')].filter(e=>{const c=getComputedStyle(e);
   return e.offsetWidth&&c.visibility!=='hidden'&&c.position!=='static';})
 .map(e=>e.id||e.className)"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _button(pg, text: str) -> None:
    """a real press on the button that says `text`, on whichever tab of the
    ribbon it is"""
    for tab in [""] + pg.evaluate(
            "()=>[...document.querySelectorAll('.rbn-tab')]"
            ".filter(e=>e.offsetWidth).map(e=>e.id)"):
        if tab:
            pg.evaluate("i=>document.getElementById(i).click()", tab)
            pg.wait_for_timeout(200)
        at = pg.evaluate("""t=>{const e=[...document.querySelectorAll('button')]
          .find(e=>e.offsetWidth&&!e.disabled
            &&e.textContent.replace(/\\s+/g,' ').trim()===t);
          if(!e) return null;const r=e.getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""", text)
        if at:
            pg.mouse.click(*at)
            pg.wait_for_timeout(500)
            return
    raise AssertionError(f"no button says {text}")


def _tab(pg, name: str, close: bool = False) -> None:
    """a real press on a file's tab, or on its ×"""
    x, y = pg.evaluate("""([n,x])=>{const t=[...document.querySelectorAll(
      '.top-pres-tab')].find(e=>e.offsetWidth&&e.textContent.trim()
        .indexOf(n)===0),b=x?t.querySelector('.tab-b'):t,
      r=b.getBoundingClientRect();
      return [r.left+(x?r.width/2:24),r.top+r.height/2];}""", [name, close])
    pg.mouse.click(x, y)
    pg.wait_for_timeout(700)


def _file(pg) -> str:
    return pg.evaluate("()=>SemApp.deckPres().name")


def _open(pg, name: str) -> None:
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_timeout(600)


def _show(pg) -> bool:
    return pg.evaluate("()=>{const d=document.getElementById('deck');"
                       "return !d.hidden&&!d.classList.contains('editing');}")


def _notes(tmp_path) -> str:
    recs = json.loads((tmp_path / "junoview_project.json").read_text("utf-8"))
    return json.dumps(next(r for r in recs["presentations"]
                           if r["name"] == "Notes")["cards"])


@pytest.mark.parametrize("how", ["another tab", "Back", "its tab closed"])
def test_a_note_left_open_is_kept_and_goes(browser, tmp_path, how):
    with app(browser, tmp_path, RECORDS) as pg:
        _open(pg, "Notes")
        pg.evaluate("()=>document.querySelector('.jn-card').click()")
        pg.wait_for_timeout(400)
        assert "jn-modal" in pg.evaluate(UP)
        pg.evaluate("()=>document.querySelector('.jn-modal .jn-ed-body')"
                    ".focus()")
        pg.keyboard.type("zebra")
        if how == "Back":
            pg.evaluate("()=>history.back()")
            pg.wait_for_timeout(900)
        else:
            _tab(pg, "Notes" if how == "its tab closed" else "talk",
                 how == "its tab closed")
        assert "jn-modal" not in pg.evaluate(UP)
        if how == "its tab closed":
            # what was typed is asked about, as any change is
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(900)
            assert "zebra" in _notes(tmp_path)
        _open(pg, "Notes")
        assert "zebra" in pg.evaluate(
            "()=>document.getElementById('deck-notes').textContent")
        pg.keyboard.press("Control+s")
        pg.wait_for_timeout(700)
        assert "zebra" in _notes(tmp_path)


#: The notes' other windows: the button of the ribbon that opens each, or none.
WINDOWS = {"a picture": "", "Go to a note": "", "Edit labels": "jn-labels",
           "Edit types": "jn-types-edit", "Edit views": "jn-view-edit",
           "a new drawing": "jn-new-draw", "a drawing": "jn-ins-draw"}


def _window(pg, which: str) -> None:
    if which in ("a picture", "a drawing"):
        pg.evaluate("()=>document.querySelector('.jn-card').click()")
        pg.wait_for_timeout(400)
    if which == "a picture":
        pg.evaluate("()=>document.querySelector('.jn-modal img').click()")
    elif which == "Go to a note":
        pg.keyboard.press("Alt+Shift+O")
    else:
        pg.evaluate("i=>document.getElementById(i).click()", WINDOWS[which])
    pg.wait_for_timeout(400)
    assert [x for x in pg.evaluate(UP) if x != "deck"], which


@pytest.mark.parametrize("how", ["another file", "Back"])
def test_the_notes_other_windows_go_too(browser, tmp_path, how):
    with app(browser, tmp_path, RECORDS) as pg:
        for which in WINDOWS:
            _open(pg, "talk")
            _open(pg, "Notes")
            _window(pg, which)
            if how == "Back":
                pg.evaluate("()=>history.back()")
                pg.wait_for_timeout(900)
            else:
                _open(pg, "talk")
            assert _file(pg) == "talk"
            assert pg.evaluate(UP) == [], which


def test_a_name_half_typed_and_a_drawing_are_kept(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _open(pg, "Notes")
        _window(pg, "Edit labels")
        pg.evaluate("()=>{const i=document.querySelector("
                    "'.jn-labs-list input');i.focus();i.select();}")
        pg.keyboard.type("beta")
        _tab(pg, "talk")
        _open(pg, "Notes")
        assert pg.evaluate("()=>{const p=SemApp.deckPres();"
                           "return [p.labels,p.cards[0].labels];}"
                           ) == [["beta"], ["beta"]]
        for which in ("a drawing", "a new drawing"):
            _window(pg, which)
            x, y = pg.evaluate("()=>{const r=document.querySelector("
                               "'.jn-dr-cv').getBoundingClientRect();return ["
                               "r.left+r.width/2,r.top+r.height/2];}")
            pg.mouse.move(x - 80, y)
            pg.mouse.down()
            pg.mouse.move(x + 80, y + 40, steps=6)
            pg.mouse.up()
            pg.evaluate("()=>history.back()")
            pg.wait_for_timeout(1200)
            assert _file(pg) == "talk"
            _open(pg, "Notes")
        cards = pg.evaluate("()=>SemApp.deckPres().cards.map("
                            "c=>[c.title,(c.pics||[]).length])")
        assert cards == [["", 1], ["First", 2]]
        pg.keyboard.press("Control+s")
        pg.wait_for_timeout(700)
        assert _notes(tmp_path).count('"src"') == 3


def test_a_note_beside_a_slide_is_not_over_the_show(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        pg.evaluate("()=>document.getElementById('et-notes').click()")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>document.querySelector('#jnpane .jn-card').click()")
        pg.wait_for_timeout(500)
        assert "jn-modal" in pg.evaluate(UP)
        pg.keyboard.press("F5")
        pg.wait_for_timeout(700)
        assert _show(pg)
        assert pg.evaluate(UP) == []


def test_a_menu_goes_as_another_tab_is_pressed(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _open(pg, "other")
        _open(pg, "talk")
        _button(pg, "Change layout ▾")
        assert pg.evaluate(UP)
        _tab(pg, "other")
        assert _file(pg) == "other"
        assert pg.evaluate(UP) == []


def test_history_goes_with_back(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _open(pg, "other")
        _open(pg, "talk")
        _button(pg, "History")
        assert "deck-history" in pg.evaluate(UP)
        pg.evaluate("()=>history.back()")
        pg.wait_for_timeout(1000)
        assert _file(pg) == "other"
        assert pg.evaluate(UP) == []
        assert pg.evaluate("()=>SemApp.deckPres().slides.map("
                           "s=>s.annots[0].text)") == ["Else"]


@pytest.mark.parametrize("door", [
    "Contents", "Slide sorter", "All text", "Interactive guides", "History",
    "F1", "Control+f"])
def test_nothing_stands_over_a_show(browser, tmp_path, door):
    with app(browser, tmp_path, RECORDS) as pg:
        if door == "Contents":
            pg.evaluate("()=>document.getElementById('film-contents').click()")
        elif door in ("F1", "Control+f"):
            pg.keyboard.press(door)
        else:
            _button(pg, door)
        pg.wait_for_timeout(500)
        assert pg.evaluate(UP), door
        pg.keyboard.press("F5")
        pg.wait_for_timeout(800)
        assert _show(pg)
        assert pg.evaluate(UP) == []
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(500)
        assert not _show(pg), "the first Esc ends the show"


def test_find_goes_on_with_the_next_file(browser, tmp_path):
    where = ("()=>[document.querySelector('#find-pop .find-count')"
             ".textContent,SemApp.deckState().slide]")
    with app(browser, tmp_path, [
            _talk("talk", "One", "Two pears", "A pear", "Pear"),
            _talk("other", "Pears", "Pear")]) as pg:
        _open(pg, "other")
        pg.keyboard.press("Control+f")
        pg.wait_for_timeout(400)
        pg.keyboard.type("pear")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        assert pg.evaluate(where) == ["1 of 2", 0]
        _tab(pg, "talk")
        assert _file(pg) == "talk"
        assert "find-pop" in pg.evaluate(UP)
        # its own matches, from the first one
        pg.evaluate("()=>document.getElementById('find-q').focus()")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        assert pg.evaluate(where) == ["1 of 3", 1]
        # (and backwards from the last)
        _open(pg, "other")
        _open(pg, "talk")
        pg.evaluate("()=>document.getElementById('find-q').focus()")
        pg.keyboard.press("Shift+Enter")
        pg.wait_for_timeout(300)
        assert pg.evaluate(where) == ["3 of 3", 3]
        pg.evaluate("()=>document.getElementById('ot-home').click()")
        pg.wait_for_timeout(500)
        _open(pg, "talk")
        assert "find-pop" not in pg.evaluate(UP)
