"""A note open over a file, and the windows it opens, in Chromium against the
real app:

* Escape closes the note over a presentation, a logbook and a notes page,
  with the keyboard on the file's tab as with it in the note;
* a drawing opened from the note has its pens in sight, not under the
  ribbon, and Escape closes it and leaves the note, also when the button in
  hand was greyed out;
* after such a window, what is typed goes to the note, and not to the file;
* a Quick note over a notebook, or on Home, closes too.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

NOTES = {"name": "Notes", "kind": "notes",
         "cards": [{"id": "k1", "title": "First", "text": "Some words",
                    "made": 5, "at": 5}],
         "slides": [{"layout": "blank", "panes": []}]}
RECORDS = [
    {"name": "talk", "slides": [{"layout": "blank", "panes": [], "annots": [
        {"k": "text", "oid": "t1", "x": 4, "y": 6, "w": 40,
         "text": "A slide"}]}]},
    {"name": "paper", "kind": "logbook", "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "b1", "x": 10, "y": 8, "w": 80, "lb": 1,
             "text": "The words of a logbook."}]}]},
    NOTES]

WINDOWS = """()=>[...document.querySelectorAll('.jn-modal')].map(
  e=>e.getAttribute('aria-label'))"""
#: The words of the file on screen, a notes page's apart.
WORDS = """()=>JSON.stringify(SemApp.deckPres().slides.map(
  s=>(s.annots||[]).map(a=>a.text)))"""
#: The middle of a button by its words, and whether a press there gets it.
BUTTON = """([w,box])=>{const b=[...document.querySelectorAll(box+' button')]
  .find(e=>e.offsetWidth&&!e.disabled
    &&e.textContent.replace(/[▾\\s]+/g,' ').trim()===w);
  if(!b) return null;
  const r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
  return [x,y,b.contains(document.elementFromPoint(x,y))];}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _press(pg, words: str, box: str = ".jn-modal") -> None:
    x, y, there = pg.evaluate(BUTTON, [words, box])
    assert there, words + " is under something"
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)


def _escape(pg) -> list:
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    return pg.evaluate(WINDOWS)


def _note(pg, name: str) -> None:
    """The one note, opened over the file: from the page, or the pane."""
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_timeout(1000)
    if name != "Notes" and not pg.evaluate(
            "()=>!!document.querySelector('#jnpane .jn-card')?.offsetWidth"):
        pg.evaluate("()=>document.getElementById('et-notes').click()")
        pg.wait_for_timeout(500)
    pg.evaluate("s=>document.querySelector(s+' .jn-card').click()",
                "#deck-notes" if name == "Notes" else "#jnpane")
    pg.wait_for_timeout(400)
    assert pg.evaluate(WINDOWS) == ["Note"]


@pytest.mark.parametrize("name", ["talk", "paper", "Notes"])
def test_a_note_and_its_windows_close_one_by_one(browser, tmp_path, name):
    with app(browser, tmp_path, RECORDS) as pg:
        _note(pg, name)
        # the keyboard on the file's own tab, which changes no file
        x, y = pg.evaluate("""n=>{const r=[...document.querySelectorAll(
          '.top-pres-main')].find(e=>e.textContent.includes(n))
          .getBoundingClientRect();return [r.left+20,r.top+r.height/2];}""",
                           name)
        pg.mouse.click(x, y)
        pg.wait_for_timeout(300)
        assert pg.evaluate(WINDOWS) == ["Note"]
        assert _escape(pg) == []

        _note(pg, name)
        words = pg.evaluate(WORDS)
        _press(pg, "Add")
        _press(pg, "Drawing", "body")
        assert pg.evaluate(WINDOWS) == ["Note", "Drawing"]
        _press(pg, "Highlighter", ".jn-drawing")
        x, y = pg.evaluate("""()=>{const r=document.querySelector(
          '.jn-dr-cv').getBoundingClientRect();
          return [r.left+60,r.top+60];}""")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.mouse.move(x + 90, y + 30, steps=4)
        pg.mouse.up()
        # Undo greys itself out, and has the keyboard no more
        _press(pg, "Undo", ".jn-drawing")
        assert _escape(pg) == ["Note"]
        _press(pg, "Type")
        _press(pg, "Edit types", "body")
        assert pg.evaluate(WINDOWS) == ["Note", "Edit types"]
        assert _escape(pg) == ["Note"]
        # nothing has the keyboard now: what is typed is the note's
        pg.keyboard.type("Zq")
        pg.wait_for_timeout(200)
        assert pg.evaluate(WORDS) == words
        assert _escape(pg) == []
        text = pg.evaluate("""()=>document.querySelector(
          '#deck-notes .jn-card,#jnpane .jn-card').textContent""")
        assert "Zq" in text


def test_a_quick_note_closes_wherever_the_keyboard_is(browser, tmp_path):
    with app(browser, tmp_path, RECORDS + [
            {"name": "Things", "kind": "collection", "slides": [],
             "items": [{"id": "a", "k": "note", "md": "A thing"}]}]) as pg:
        for go in ("SemApp.goHome(true)", "SemApp.deckChoose('Things')"):
            pg.evaluate(go)
            pg.wait_for_timeout(900)
            pg.keyboard.press("Alt+Shift+N")
            pg.wait_for_timeout(400)
            assert pg.evaluate(WINDOWS) == ["Quick note"], go
            pg.evaluate("document.activeElement.blur()")
            assert _escape(pg) == [], go
