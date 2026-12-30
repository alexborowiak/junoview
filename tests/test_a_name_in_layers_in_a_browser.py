"""Naming an object in Layers, and filing it, in Chromium against the real app.

A double-click on a name opens a box to type it in. The first press selects
the object, which brings the tools for it up over the list: the list moves
down, and the second press is on another row, or on Duplicate or More. It is
still about the name that was pressed first. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

SLIDE = {"layout": "blank", "panes": [], "annots": [
    {"k": "text", "oid": "a", "x": 4, "y": 6, "w": 40, "text": "One"},
    {"k": "text", "oid": "b", "x": 4, "y": 20, "w": 40, "text": "Two",
     "anim": {"type": "fade", "order": 0}},
    {"k": "text", "oid": "c", "x": 4, "y": 34, "w": 40, "text": "Three"},
    {"k": "text", "oid": "d", "x": 4, "y": 48, "w": 40, "text": "Four"}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _twice(pg, words: str, *, key: str = "") -> bool:
    """a double-click on the row that says `words`, with nothing selected
    before it; whether a box is open for its name"""
    pg.evaluate("()=>SemApp.deckChoose('talk')")
    pg.wait_for_timeout(400)
    at = pg.evaluate("""w=>{const r=[...document.querySelectorAll(
      '#selpane-list .sp-t')].find(t=>t.textContent.indexOf(w)>=0)
      .getBoundingClientRect();return [r.left+10,r.top+6];}""", words)
    if key:
        pg.keyboard.down(key)
    pg.mouse.dblclick(*at)
    if key:
        pg.keyboard.up(key)
    pg.wait_for_timeout(300)
    return pg.evaluate("()=>document.activeElement.className") == "sp-rename"


def _names(pg) -> list:
    return pg.evaluate("()=>SemApp.deckPres().slides[0].annots.map("
                       "a=>a.name||'')")


def _let_go(pg) -> None:
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.evaluate("()=>document.querySelectorAll("
                       "'#selpane-list .sp-row.sel').length") == 0


def test_twice_on_a_name_opens_a_box_for_that_name(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "slides": [SLIDE]}]) as pg:
        pg.evaluate("()=>document.getElementById('objects-btn').click()")
        pg.wait_for_timeout(300)
        # the list is topmost first: a row in the middle, then the first one,
        # over which the tools for a selection come up
        assert _twice(pg, "Two")
        pg.keyboard.type("Middle")
        pg.keyboard.press("Enter")
        assert _names(pg) == ["", "Middle", "", ""]
        _let_go(pg)
        assert _twice(pg, "Four")
        pg.keyboard.type("Top")
        pg.keyboard.press("Enter")
        assert _names(pg) == ["", "Middle", "", "Top"]
        # with the object already selected nothing moves, and it is the same
        assert _twice(pg, "Top")
        pg.keyboard.type("Never")
        pg.keyboard.press("Escape")
        assert _names(pg) == ["", "Middle", "", "Top"]
        assert _twice(pg, "Top")
        pg.keyboard.press("Control+a")
        pg.keyboard.press("Backspace")
        pg.keyboard.press("Enter")
        assert _names(pg) == ["", "Middle", "", ""]
        # each was one step
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        assert _names(pg) == ["", "Middle", "", "Top"]


def test_code_in_a_folder_and_code_collapsed(browser, tmp_path):
    """each says one thing: code filed in a folder is still shown whole, and
    collapsing code puts it in no folder"""
    code = {"k": "code", "oid": "p", "x": 4, "y": 62, "w": 40, "size": 2,
            "lang": "python", "text": "import math\nmath.pi"}
    slide = {**SLIDE, "annots": [code, *SLIDE["annots"]]}
    with app(browser, tmp_path, [{"name": "talk", "slides": [slide]}]) as pg:
        pg.evaluate("()=>document.getElementById('objects-btn').click()")

        def says() -> list:
            pg.wait_for_timeout(300)
            return pg.evaluate("""()=>[
              [...document.querySelectorAll('#selpane-list .sp-gname')].map(
                e=>e.textContent),
              document.querySelector('.annot-layer .an-code-pre').innerText
                .indexOf('math.pi')>=0]""")

        def tool(words: str) -> None:
            pg.click(f"#selpane-list .sp-tools button:has-text('{words}')")

        def collapse() -> None:
            pg.evaluate("()=>document.getElementById('cb-fold').click()")

        pg.click(".annot-layer .an-item[data-idx='0']")
        assert says() == [[], True]
        collapse()
        assert says() == [[], False]
        collapse()
        tool("New folder")
        pg.fill("#ask-dlg input", "Python")
        pg.click("#ask-ok")
        assert says() == [["Python"], True]
        # both at once, and each on its own again
        collapse()
        assert says() == [["Python"], False]
        tool("Out of folder")
        assert says() == [[], False]
        pg.keyboard.press("Control+z")
        assert says() == [["Python"], False]
        collapse()
        assert says() == [["Python"], True]


def test_ctrl_twice_takes_a_row_in_and_out(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "slides": [SLIDE]}]) as pg:
        pg.evaluate("()=>document.getElementById('objects-btn').click()")
        pg.wait_for_timeout(300)
        assert not _twice(pg, "Two", key="Control")
        assert pg.evaluate("()=>document.querySelectorAll('.sp-rename')"
                           ".length") == 0
