"""Saved views of a notes page, in the browser.

A board of tasks filtered to the Task type, saved from Home's Filter by the
name it suggests; it is down the side under Views, pressed while it is what
is shown; another view, then a press on it brings it all back. Edit views
renames it and deletes it, and Ctrl+Z brings it back; its right-click menu
has Open, Rename, Update and Delete.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE, _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


def _press(pg, sel):
    pg.evaluate("s => document.querySelector(s).click()", sel)
    time.sleep(.5)


def _tab(pg, t):
    pg.evaluate("t => document.querySelector('#rbn-tabs .rbn-tab[data-tab='"
                "+JSON.stringify(t)+']').click()", t)
    time.sleep(.35)


def _views(pg):
    """Home's Views: each view and whether it is the one shown."""
    _tab(pg, "home")
    _press(pg, "#jn-f-views")
    got = pg.evaluate("""[...document.querySelectorAll('.jn-viewsmenu [data-view]')]
      .map(b=>[b.textContent.trim(),b.classList.contains('on')])""")
    pg.keyboard.press("Escape")
    time.sleep(.3)
    return got


def test_a_view_saved_opened_renamed_and_deleted(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""p=>SemApp.notesDo(p,['To do','Done'].map((s,i)=>({k:'put',
      note:{id:'t'+i,title:'Task '+i,text:'',type:'task',props:{status:s},
      made:1,at:1}})))""", PAGE)
    time.sleep(.5)
    assert _views(pg) == []
    # a board of the tasks: Board, and Filter > Type > Task
    _press(pg, "#jn-views [data-view=board]")
    _tab(pg, "home")
    _press(pg, "#jn-f-type")
    pg.evaluate("[...document.querySelectorAll('.jn-filtmenu button')]"
                ".find(b=>b.textContent.trim()==='Task').click()")
    time.sleep(.5)
    # Save view, on View, by the name it suggests
    _press(pg, "#jn-view-save")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    assert pg.evaluate("document.getElementById('ask-in').value") == "Task board"
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    assert _views(pg) == [["Task board", True]]
    # another view: not it
    _press(pg, "#jn-views [data-view=grid]")
    _press(pg, "#jn-f-clear")
    assert _views(pg) == [["Task board", False]]
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-kb')")
    # a press on it: the board of tasks again
    _press(pg, "#jn-f-views")
    _press(pg, ".jn-viewsmenu [data-view]")
    assert _views(pg) == [["Task board", True]]
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-kb')")
    assert pg.evaluate("document.getElementById('jn-f-type')"
                       ".getAttribute('aria-pressed')") == "true"
    # its right-click menu
    _press(pg, "#jn-f-views")
    pg.evaluate("""(()=>{const b=document.querySelector('.jn-viewsmenu [data-view]');
      const r=b.getBoundingClientRect();b.dispatchEvent(new MouseEvent('contextmenu',
      {bubbles:true,clientX:r.left+20,clientY:r.top+8}));})()""")
    time.sleep(.4)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-viewmenu2 button')]"
                       ".map(b=>b.textContent.trim())")
    assert rows == ["Open", "Rename", "Update to what is shown", "Delete"], rows
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # Edit views: renamed where it stands, then deleted, and Ctrl+Z
    _tab(pg, "view")
    _press(pg, "#jn-view-edit")
    pg.evaluate("""(()=>{const i=document.querySelector('.jn-views-row input');
      i.value='Sprint board';i.dispatchEvent(new Event('change'));})()""")
    time.sleep(.4)
    _press(pg, ".jn-views-row .jn-views-del")
    assert pg.evaluate("document.querySelectorAll('.jn-views-row').length") == 0
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert _views(pg) == []
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert [r[0] for r in _views(pg)] == ["Sprint board"]
    assert not errors, errors
    ctx.close()
