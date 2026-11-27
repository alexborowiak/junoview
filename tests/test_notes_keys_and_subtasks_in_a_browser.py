"""A task's key, sub-tasks and progress, in the browser.

A task opened: its key by its type; two sub-tasks added by their titles, each
a task whose Parent is it, To do; one set Done in the list; the card then says
"Sub-tasks 1 of 2" and its key, a checklist's card says how many of its items
are ticked, and a search for the key finds the task.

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


def _notes(pg):
    return pg.evaluate(f"SemApp.notesOf('{PAGE}')")


def test_a_tasks_subtasks(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("""p=>SemApp.notesDo(p,[
      {k:'put',note:{id:'t0',title:'Draft methods',text:'',type:'task',
        props:{status:'In progress'},made:1,at:1}},
      {k:'put',note:{id:'c0',title:'Groceries',items:[{id:'i1',t:'Milk',c:1},
        {id:'i2',t:'Bread'},{id:'i3',t:'Tea',c:1}],made:1,at:1}}])""", PAGE)
    time.sleep(.5)
    num = {n["id"]: n for n in _notes(pg)}["t0"]["num"]
    key = f"TASK-{num}"
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=t0] .jn-title')"
                ".click()")
    time.sleep(.8)
    assert pg.evaluate("document.querySelector('#jn-modal .jn-type-row .jn-ckey')"
                       ".textContent") == key
    for title in ("Write the data section", "Check the units"):
        pg.evaluate("document.querySelector('#jn-modal .jn-sub-add input').focus()")
        pg.keyboard.type(title)
        pg.keyboard.press("Enter")
        time.sleep(.6)
    subs = [n for n in _notes(pg) if (n.get("props") or {}).get("parent") == "t0"]
    assert sorted(n["title"] for n in subs) == ["Check the units",
                                                "Write the data section"]
    assert all(n["type"] == "task" and n["props"]["status"] == "To do"
               for n in subs)
    assert pg.evaluate("document.querySelectorAll('#jn-modal .jn-sub').length") == 2
    # one Done from the list
    pg.evaluate("""(()=>{const r=[...document.querySelectorAll('#jn-modal .jn-sub')]
      .find(r=>/Check the units/.test(r.textContent));const s=r.querySelector('select');
      s.value='Done';s.dispatchEvent(new Event('change'));})()""")
    time.sleep(.6)
    done = [n for n in _notes(pg) if n.get("title") == "Check the units"][0]
    assert done["props"]["status"] == "Done"
    assert "1 of 2 done" in pg.evaluate(
        "document.querySelector('#jn-modal .jn-subs-h').textContent")
    pg.keyboard.press("Escape")
    time.sleep(.8)
    chips = """id=>[...document.querySelectorAll('#deck-notes .jn-card[data-id='+id+']'
      +' .jn-chips>*')].map(e=>e.textContent.trim())"""
    assert pg.evaluate(chips, "t0") == ["Sub-tasks 1 of 2", key]
    assert pg.evaluate(chips, "c0") == ["2 of 3"]
    # a search for the key finds the task
    pg.evaluate("""k=>{const i=document.querySelector('#deck-notes .jn-q input');
      i.value=k;i.dispatchEvent(new Event('input'));}""", key)
    time.sleep(.5)
    ids = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                      ".map(c=>c.dataset.id)")
    assert "t0" in ids and "c0" not in ids
    assert not errors, errors
    ctx.close()


def test_a_printed_task_says_its_fields(browser, site, tmp_path):
    """Design pass 20: File > PDF / print -- a task's type and key and its
    fields that say something, as its card has them."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("""p=>SemApp.notesDo(p,[{k:'put',note:{id:'t0',title:'Draft methods',
      text:'',type:'task',props:{status:'In progress',priority:'High'},
      made:1,at:1}}])""", PAGE)
    time.sleep(.5)
    num = {n["id"]: n for n in _notes(pg)}["t0"]["num"]
    # (the browser's print window not opened: its call is a stand-in)
    pg.evaluate("""(()=>{const o=Object.getOwnPropertyDescriptor(
      HTMLIFrameElement.prototype,'contentWindow');Object.defineProperty(
      HTMLIFrameElement.prototype,'contentWindow',{configurable:true,get(){
      const w=o.get.call(this);try{w.print=function(){};}catch(e){}return w;}});
      })()""")
    pg.evaluate("document.getElementById('mi-jn-print').click()")
    time.sleep(1.2)
    html = pg.evaluate("document.getElementById('jn-print').contentDocument"
                       ".body.innerHTML")
    for words in (f"TASK-{num}", "<dt>Status</dt><dd>In progress</dd>",
                  "<dt>Priority</dt><dd>High</dd>"):
        assert words in html, words
    assert not errors, errors
    ctx.close()
