"""Ctrl+S, Ctrl+P and F5 wherever the keyboard is, in Chromium against the
real app:

* from the words of a box, a cell of a table, a code box, the slide's notes
  and an object's name, what is typed is in the file, the slides are printed
  and the show starts;
* in a logbook and on a notes page the first two do the same, and after the
  notes are printed the keyboard is where it was;
* the Quick note over Home and a collection's page, where the editor is out
  of sight, are saved by Ctrl+S too;
* Ctrl+S saves from every box of the ribbon, its menus and its panes;
* Ctrl+F in the note beside a slide opens the slides' Find & replace.

None of them reaches the browser, whose own would save the web page, print
the window and load the app again. Which keys they are is in the plain twin
of this file. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium

TALK = {"name": "talk", "slides": [{"layout": "blank", "panes": [], "annots": [
    {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40, "text": "Words"},
    {"k": "table", "oid": "tb", "x": 50, "y": 6, "w": 40,
     "rows": [["Name", "N"], ["x", "1"]], "thead": 1},
    {"k": "code", "oid": "co", "x": 4, "y": 40, "w": 40, "h": 30,
     "lang": "python", "text": "x = 2"},
    {"k": "text", "oid": "s", "shape": "ellipse", "x": 60, "y": 45, "w": 24,
     "fh": 20, "text": "A shape", "fill": 1}]}]}
OTHER = {"name": "other", "slides": [{"layout": "blank", "panes": [],
                                      "annots": []}]}
PAPER = {"name": "paper", "kind": "logbook", "page": "a4p",
         "flow": {"k": "text", "text": "Title\nWords",
                  "html": '<p data-st="title">Title</p><p>Words</p>'},
         "slides": [{"layout": "blank", "panes": [], "sid": "p1", "annots": [
             {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 0,
              "fh": 82.9, "text": ""}]}]}
NOTES = {"name": "Notes", "kind": "notes",
         "cards": [{"id": "k1", "title": "First", "text": "Some words",
                    "made": 5, "at": 5}],
         "slides": [{"layout": "blank", "panes": []}]}
THINGS = {"name": "things", "kind": "collection", "slides": [],
          "items": [{"id": "a", "k": "note", "md": "A thought"}]}
RECORDS = [TALK, OTHER, PAPER, NOTES, THINGS]

#: Whether the last key was taken from the browser, and what was printed.
HEAR = """window.__printed=0;window.print=()=>{
  (window.top||window).__printed++;};
window.addEventListener('keydown',e=>setTimeout(()=>{
  window.__taken=e.defaultPrevented;},0),true);"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _in_file(pg, tmp_path, word: str) -> bool:
    for _ in range(30):
        if word in (tmp_path / "junoview_project.json").read_text("utf-8"):
            return True
        pg.wait_for_timeout(100)
    return False


def _press(pg, key: str) -> bool:
    """the key, and whether the browser was kept from it"""
    pg.evaluate("()=>{window.__taken=null;}")
    pg.keyboard.press(key)
    pg.wait_for_timeout(500)
    return pg.evaluate("()=>window.__taken") is True


def _show(pg) -> bool:
    return pg.evaluate("()=>{const d=document.getElementById('deck');"
                       "return !d.hidden&&!d.classList.contains('editing');}")


def _twice(pg, sel: str) -> None:
    """a double-click near the start of what `sel` finds first"""
    x, y = pg.evaluate("""s=>{const e=[...document.querySelectorAll(s)]
      .find(e=>e.offsetWidth),r=e.getBoundingClientRect();
      return [r.left+Math.min(r.width/2,14),r.top+Math.min(r.height/2,9)];}""",
                       sel)
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)


def _layers(pg) -> None:
    pg.evaluate("()=>{if(document.getElementById('selpane').hidden)"
                "document.getElementById('objects-btn').click();}")
    pg.wait_for_timeout(300)
    _twice(pg, "#selpane-list .sp-row:nth-child(2) .sp-t")


def _notes(pg) -> None:
    pg.evaluate("()=>window.SemDeckNotes()")
    pg.wait_for_timeout(300)


PLACES = {
    "a box's words": lambda pg: _twice(pg, '.an-item[data-idx="0"] .an-tx'),
    "a cell": lambda pg: _twice(pg, '.an-item[data-idx="1"] tr:last-child td'),
    "code": lambda pg: _twice(pg, '.an-item[data-idx="2"] pre'),
    "the slide's notes": _notes,
    "a name in Layers": _layers,
}


@pytest.mark.parametrize("place", PLACES)
def test_from_what_is_typed_on_a_slide(browser, tmp_path, place):
    with app(browser, tmp_path, RECORDS, init=HEAR) as pg:
        go = PLACES[place]
        go(pg)
        pg.keyboard.type("zebra")
        assert "zebra" not in (tmp_path / "junoview_project.json"
                               ).read_text("utf-8")
        assert _press(pg, "Control+s")
        assert _in_file(pg, tmp_path, "zebra")
        go(pg)
        assert _press(pg, "Control+p")
        assert pg.evaluate("()=>window.__printed") == 1
        go(pg)
        assert _press(pg, "F5")
        assert _show(pg)
        assert pg.evaluate("()=>SemApp.deckPres().slides[0].annots.length"
                           ) == 4


def test_find_from_the_note_beside_a_slide(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, init=HEAR) as pg:
        pg.keyboard.press("Alt+Shift+N")
        pg.wait_for_timeout(500)
        inside = "()=>!!document.activeElement.closest('#jnpane')"
        assert pg.evaluate(inside)
        pg.keyboard.type("zebra")
        assert _press(pg, "Control+f")
        assert not pg.evaluate(inside)
        assert pg.evaluate("()=>document.activeElement.id") == "find-q"
        # what was typed in the note is still there
        assert "zebra" in pg.evaluate(
            "()=>document.getElementById('jnpane').textContent")


def test_from_a_logbooks_words(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="paper", init=HEAR) as pg:
        x, y = pg.evaluate("""()=>{const e=[...document.querySelectorAll(
          '#deck-stage p')].find(e=>e.offsetWidth&&/Words/.test(e.textContent)),
          r=e.getBoundingClientRect();return [r.left+12,r.top+8];}""")
        pg.mouse.click(x, y)
        pg.wait_for_timeout(300)
        pg.keyboard.type("zebra")
        assert _press(pg, "Control+s")
        assert _in_file(pg, tmp_path, "zebra")
        assert _press(pg, "Control+p")
        assert pg.evaluate("()=>window.__printed") == 1
        assert not _show(pg)


def test_from_a_note_and_the_keyboard_comes_back(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Notes", wait=".jn-card",
             init=HEAR) as pg:
        pg.evaluate("()=>document.querySelector('.jn-card').focus()")
        assert _press(pg, "Control+p")
        pg.wait_for_timeout(600)
        assert pg.evaluate("()=>window.__printed") == 1
        assert pg.evaluate("()=>document.activeElement.className"
                           ).startswith("jn-card")
        pg.evaluate("()=>document.querySelector('.jn-take-in').click()")
        pg.wait_for_timeout(400)
        pg.keyboard.type("zebra")
        assert _press(pg, "Control+s")
        assert _in_file(pg, tmp_path, "zebra")
        assert pg.evaluate("()=>document.activeElement.isContentEditable"), (
            "the note stays open")


def test_the_quick_note_over_home(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, init=HEAR) as pg:
        pg.evaluate("()=>document.getElementById('ot-home').click()")
        pg.wait_for_timeout(400)
        pg.keyboard.press("Alt+Shift+N")
        pg.wait_for_timeout(600)
        pg.keyboard.type("zebra")
        assert _press(pg, "Control+s")
        assert _in_file(pg, tmp_path, "zebra")


def test_a_collections_words(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, init=HEAR) as pg:
        pg.evaluate("()=>SemApp.deckChoose('things')")
        pg.wait_for_timeout(900)
        _twice(pg, ".note")
        pg.keyboard.type("zebra")
        assert _press(pg, "Control+s")
        assert _in_file(pg, tmp_path, "zebra")
        assert pg.evaluate("()=>document.activeElement.tagName") == "TEXTAREA"


#: The boxes on screen that Ctrl+S has not been pressed in yet: which of them
#: did not save. Over a dialog the key does nothing, so its boxes are not
#: asked.
SWEEP = """()=>{const seen=window.__seen=window.__seen||new Set(),bad=[];
 let n=0;
 for(const e of document.querySelectorAll(
     'input,select,textarea,[contenteditable=true]')){
   const id=e.id||e.className+'|'+(e.getAttribute('aria-label')||e.title);
   if(!e.offsetWidth||e.disabled||seen.has(id)
      ||e.closest('.aa-dlg,.eq-dlg,.ts-dlg')) continue;
   e.focus({preventScroll:true});
   if(document.activeElement!==e) continue;
   seen.add(id);n++;
   const was=window.__saves,k=new KeyboardEvent('keydown',{key:'s',
     code:'KeyS',ctrlKey:true,bubbles:true,cancelable:true});
   e.dispatchEvent(k);
   if(!k.defaultPrevented||window.__saves===was) bad.push(id);
 }
 return [n,bad];}"""

MENUS = """()=>[...document.querySelectorAll('#edit-tools button')].filter(e=>
  e.offsetWidth&&!e.disabled&&!e.closest('[role=menu],.sh-menu')
  &&!/Present/.test(e.textContent)&&(e.getAttribute('aria-haspopup')
  ||/▾/.test(e.textContent)||e.getAttribute('aria-pressed')!==null))
  .map(e=>{const r=e.getBoundingClientRect();
    return [e.id+e.textContent.trim(),r.left+r.width/2,r.top+r.height/2];})"""


@pytest.mark.parametrize("name", ["talk", "paper"])
def test_ctrl_s_saves_from_every_box_of_the_ribbon(browser, tmp_path, name):
    with app(browser, tmp_path, RECORDS, name=name) as pg:
        pg.evaluate("""()=>{window.__saves=0;
          document.getElementById('dc-save').addEventListener('click',e=>{
            window.__saves++;e.stopImmediatePropagation();},true);}""")
        count, bad, done = 0, [], set()
        for tab in pg.evaluate("()=>[...document.querySelectorAll('.rbn-tab')]"
                               ".filter(e=>e.offsetWidth).map(e=>e.id)"):
            pg.evaluate("i=>document.getElementById(i).click()", tab)
            pg.wait_for_timeout(150)
            for key, x, y in [("", 0, 0)] + pg.evaluate(MENUS):
                if key in done or x >= 1290:
                    continue
                if key:
                    done.add(key)
                    pg.mouse.click(x, y)
                    pg.wait_for_timeout(120)
                n, not_saved = pg.evaluate(SWEEP)
                count += n
                bad += [f"{tab} > {key}: {b}" for b in not_saved]
                if key:
                    pg.keyboard.press("Escape")
        assert count > 30, count
        assert bad == [], json.dumps(bad, indent=1)
