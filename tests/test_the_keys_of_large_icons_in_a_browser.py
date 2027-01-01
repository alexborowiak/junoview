"""File control's Large icons by the keyboard, in Chromium against the real
app: the arrow keys go from tile to tile, Enter opens the folder or the file,
Backspace goes back up, and a key pressed on a button of the ribbon stays the
button's. In the list, Down and Up go from row to row. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

NAMES = [f"talk {i}" for i in range(1, 10)]


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40,
             "text": name}]}]}


PROJECT = {"name": "project", "kind": "binder", "slides": [],
           "at": "talk 1", "play": "one", "dirs": ["old"], "files": [],
           "members": [{"deck": n, "own": 1,
                        **({"loc": "old"} if n in NAMES[:2] else {})}
                       for n in NAMES]}

#: Which tile is picked, and whether the keyboard is on it.
AT = """()=>{const t=[...document.querySelectorAll('.fdp-icon.is-sel')];
  return t.length!==1?t.length:[
    t[0].querySelector('.fdp-icon-nm').textContent.trim(),
    document.activeElement===t[0]];}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _keys(pg, keys: str) -> object:
    for k in keys.split():
        pg.keyboard.press(k)
        pg.wait_for_timeout(200)
    return pg.evaluate(AT)


def _file_control(pg):
    pg.evaluate("()=>SemApp.deckChoose('project')")
    pg.wait_for_timeout(700)
    pg.evaluate("()=>[...document.querySelectorAll('button')].find("
                "b=>b.offsetWidth&&/^File control/.test("
                "b.textContent.trim())).click()")
    pg.wait_for_timeout(700)


def test_the_arrow_keys_go_from_tile_to_tile(browser, tmp_path):
    with app(browser, tmp_path, [_talk(n) for n in NAMES] + [PROJECT],
             name="talk 1", width=1300) as pg:
        _file_control(pg)
        pg.evaluate("()=>document.querySelector("
                    "'.fdp-viewb[data-view=icons]').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(AT) == 0
        # a folder first, then the files; six to a line
        assert _keys(pg, "ArrowDown") == ["old", True]
        assert _keys(pg, "ArrowRight ArrowRight") == ["talk 4", True]
        assert _keys(pg, "ArrowDown") == ["talk 9", True]
        assert _keys(pg, "ArrowUp") == ["talk 3", True]
        assert _keys(pg, "End") == ["talk 9", True]
        assert _keys(pg, "Home") == ["old", True]
        # into the folder, and out of it with the folder in hand
        assert _keys(pg, "Enter") == 0
        assert _keys(pg, "ArrowRight ArrowRight") == ["talk 2", True]
        assert _keys(pg, "Backspace ArrowRight") == ["talk 3", True]
        # a button's keys are its own
        pg.evaluate("()=>document.querySelector("
                    "'.fdp-viewb[data-view=icons]').focus()")
        assert _keys(pg, "ArrowRight") == ["talk 3", False]
        # and the file picked opens
        pg.evaluate("()=>document.querySelector('.fdp-icon.is-sel').focus()")
        _keys(pg, "ArrowRight Enter")
        pg.wait_for_timeout(600)
        assert pg.evaluate("()=>[!!document.getElementById('deck-folder'),"
                           "SemApp.deckPres().name]") == [False, "talk 4"]


def test_the_arrow_keys_go_from_row_to_row(browser, tmp_path):
    with app(browser, tmp_path, [_talk(n) for n in NAMES] + [PROJECT],
             name="talk 1", width=1300) as pg:
        _file_control(pg)
        seen = []
        for k in "Down Down Down Down Up Up Down".split():
            pg.keyboard.press("Arrow" + k)
            pg.wait_for_timeout(150)
            seen.append(pg.evaluate("""[...document.querySelectorAll(
              '#deck-folder .is-sel')].map(e=>e.dataset.key).join()"""))
        assert seen == ["p:old", "d:talk 1", "d:talk 2", "d:talk 3",
                        "d:talk 2", "d:talk 1", "d:talk 2"]
