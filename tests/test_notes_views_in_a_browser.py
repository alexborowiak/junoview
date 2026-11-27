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


SIDE = """[...document.querySelectorAll('#deck-notes .jn-nav-view')]
  .map(b=>[b.querySelector('.jn-nav-t').textContent,
    b.getAttribute('aria-pressed')==='true'])"""


def test_a_view_saved_opened_renamed_and_deleted(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""p=>SemApp.notesDo(p,['To do','Done'].map((s,i)=>({k:'put',
      note:{id:'t'+i,title:'Task '+i,text:'',type:'task',props:{status:s},
      made:1,at:1}})))""", PAGE)
    time.sleep(.5)
    assert pg.evaluate(SIDE) == []
    # a board of the tasks: Board, and Filter > Type > Task
    _press(pg, "#deck-notes .fdp-viewb[data-view=board]")
    _tab(pg, "home")
    _press(pg, "#jn-f-type")
    pg.evaluate("[...document.querySelectorAll('.jn-filtmenu button')]"
                ".find(b=>b.textContent.trim()==='Task').click()")
    time.sleep(.5)
    # Save view, by the name it suggests
    _press(pg, "#jn-f-save")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    assert pg.evaluate("document.getElementById('ask-in').value") == "Task board"
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    assert pg.evaluate(SIDE) == [["Task board", True]]
    # another view: not it
    _press(pg, "#deck-notes .fdp-viewb[data-view=grid]")
    _press(pg, "#jn-f-clear")
    assert pg.evaluate(SIDE) == [["Task board", False]]
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-kb')")
    # a press on it: the board of tasks again
    _press(pg, "#deck-notes .jn-nav-view")
    assert pg.evaluate(SIDE) == [["Task board", True]]
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-kb')")
    assert pg.evaluate("document.getElementById('jn-f-type')"
                       ".getAttribute('aria-pressed')") == "true"
    # its right-click menu
    pg.evaluate("""(()=>{const b=document.querySelector('#deck-notes .jn-nav-view');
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
    assert pg.evaluate(SIDE) == []
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert [r[0] for r in pg.evaluate(SIDE)] == ["Sprint board"]
    assert not errors, errors
    ctx.close()
