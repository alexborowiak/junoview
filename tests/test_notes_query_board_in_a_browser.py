"""A notes list as a board, with "this note" and "is not".

A person's note holds a list of the tasks whose Assignee is that person, as a
board: its columns are Status's choices, the person's tasks in them and no
one else's, kept up to date as a task moves; a second list, the tasks whose
Status is not Done. The list's Change asks Is not and Columns by.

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


BOARD = "t=task&p=who&v=this%20note&w=board"
OPEN = "t=task&p=status&v=Done&x=1"


def test_a_board_of_a_persons_tasks(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""([p,b,o])=>SemApp.notesDo(p,[
      {k:'put',note:{id:'sam',title:'Sam Lee',type:'person',
        text:'Notes list\\nNotes list',
        html:'<p><a data-nq="'+b+'">Notes list</a></p>'
          +'<p><a data-nq="'+o+'">Notes list</a></p>',
        made:1,at:1}},
      {k:'put',note:{id:'t1',title:'Run model',text:'',type:'task',
        props:{status:'To do',who:'sam'},made:1,at:1}},
      {k:'put',note:{id:'t2',title:'Draft methods',text:'',type:'task',
        props:{status:'Done',who:'sam'},made:1,at:1}},
      {k:'put',note:{id:'t3',title:'Not hers',text:'',type:'task',
        props:{status:'To do',who:'other'},made:1,at:1}}])""", [PAGE, BOARD, OPEN])
    time.sleep(.8)
    card = "#deck-notes .jn-card[data-id=sam]"
    cols = f"""(()=>[...document.querySelectorAll('{card} .jn-nq-board .jn-nq-col')]
      .map(k=>[k.querySelector('.jn-nq-colt').textContent,
        [...k.querySelectorAll('.jn-nq-ct')].map(e=>e.textContent)]))()"""
    got = dict(pg.evaluate(cols))
    assert got["To do"] == ["Run model"] and got["Done"] == ["Draft methods"]
    assert "Not hers" not in str(got)
    # the second list: Status is not Done -- Sam's note is a person, the
    # list every task not done
    lists = pg.evaluate(f"""[...document.querySelectorAll('{card} .jn-nq')]
      .map(b=>b.querySelector('.jn-nq-say').textContent)""")
    assert "whose Status is not Done" in lists[1], lists
    # kept up to date: the task moved to Done
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'set',ids:['t1'],"
                "f:{props:{status:'Done',who:'sam'}}}])", PAGE)
    time.sleep(.8)
    got = dict(pg.evaluate(cols))
    assert sorted(got["Done"]) == ["Draft methods", "Run model"]
    assert not got.get("To do")
    # Change asks Is not and Columns by
    pg.evaluate(f"document.querySelector('{card} .jn-title').click()")
    time.sleep(.8)
    pg.evaluate("document.querySelector('.jn-modal .jn-nq .jn-nq-ch').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    labels = pg.evaluate("[...document.querySelectorAll('#ask-rows label, #ask-rows "
                         ".ask-lab, #ask-rows span')].map(e=>e.textContent.trim())"
                         ".filter(Boolean)")
    assert any("Is not" in x for x in labels), labels
    assert any("Columns by" in x for x in labels), labels
    assert not errors, errors
    ctx.close()
