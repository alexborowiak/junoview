"""A notebook in the local app, driven in Chromium: what you typed, hid or
looked for is where you left it.

Opt-in like the other browser checks (they need Playwright's Chromium): set
``JUNOVIEW_BROWSER_TESTS=1``.

1. The note window keeps its words through Escape and a click beside it;
   Cancel drops them.
2. A cell hidden by its eye while Find is open is still hidden once Find
   is closed.
3. "no output" in Which code opens the code of a cell that has none.
4. Find opens the box of the Tree that holds a match, and shuts it again.
5. Find opens over a presented notebook.
6. A note's own ``class="card"`` is not taken for a cell, and Find does not
   count the note's source, which is not shown.
7. A figure's module script runs, once.
8. The Filters and View rows fit the window at every width.
9. A note saved in a notebook whose cells have no ids is shown, and has
   none either.
"""

from __future__ import annotations

import contextlib
import json

import pytest

from junoview.server.state import _PROJECT_FILE
from test_reader_in_the_browser import _page, _serve, browser  # noqa: F401

CELLS = [
    {"cell_type": "markdown", "id": "h1", "source": "# Report"},
    {"cell_type": "markdown", "id": "frame",
     "source": '<div class="card"><p>Words in a frame</p></div>'},
    {"cell_type": "code", "id": "says", "source": "print(answer)",
     "outputs": [{"output_type": "stream", "name": "stdout",
                  "text": "forty two\n"}]},
    {"cell_type": "code", "id": "quiet", "source": "x = 1", "outputs": []},
    {"cell_type": "code", "id": "module", "source": "show()", "outputs": [
        {"output_type": "display_data", "data": {"text/html": (
            '<p id="ran">waiting</p><script type="module">'
            "document.getElementById('ran').textContent+=' ran';"
            "export {};</script>")}}]},
]
WIDTHS = (1300, 1000, 768, 600, 390)


@contextlib.contextmanager
def _app_on(browser, tmp_path, nb):  # noqa: F811
    f = tmp_path / "report.ipynb"
    f.write_text(json.dumps(nb), encoding="utf-8")
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": [], "open": [str(f)], "recent": [str(f)]}),
        encoding="utf-8")
    srv, url = _serve(tmp_path)
    try:
        yield {"b": browser, "url": url}
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    with _app_on(browser, tmp_path, {"cells": CELLS}) as a:
        yield a


def _card(cell: str) -> str:
    return ('.nbshell:not([hidden]) .content '
            f'.card[data-anchor="cell:{cell}"]')


def _press(pg, selector: str):
    pg.evaluate("s=>document.querySelector(s).click()", selector)
    pg.wait_for_timeout(300)


def _find(pg, words: str) -> str:
    pg.keyboard.press("Control+f")
    pg.wait_for_selector("#docfind:not([hidden])")
    pg.fill("#docfind-in", words)
    pg.wait_for_timeout(900)
    return pg.inner_text("#docfind-n")


def test_the_note_window_keeps_its_words(app):
    ctx, pg, errors = _page(app)

    def window(cell):
        _press(pg, _card(cell) + " .card-addnote")
        assert pg.is_visible("#note-dlg")
        return pg.input_value("#note-dlg-src")

    assert window("says") == ""
    pg.fill("#note-dlg-src", "A long note")
    pg.keyboard.press("Escape")
    assert pg.is_hidden("#note-dlg")
    assert window("says") == "A long note"
    pg.mouse.click(8, 400)
    assert pg.is_hidden("#note-dlg")
    assert window("quiet") == ""            # each cell has its own
    pg.keyboard.press("Escape")
    assert window("says") == "A long note"
    pg.click("#note-dlg-cancel")
    assert window("says") == ""
    ctx.close()
    assert errors == []


def test_a_note_in_a_notebook_without_ids_is_shown(browser, tmp_path):  # noqa: F811
    cells = [{**c, "metadata": {}} for c in CELLS]
    for c in cells:
        del c["id"]
    nb = {"nbformat": 4, "nbformat_minor": 2, "metadata": {},
          "cells": cells}
    with _app_on(browser, tmp_path, nb) as app:
        ctx, pg, errors = _page(app)
        # after a code cell in the middle: the ones after it move down
        _press(pg, _card("p2") + " .card-addnote")
        pg.fill("#note-dlg-src", "Words of mine")
        pg.click("#note-dlg-save")
        new = '.nbshell:not([hidden]) .content .card[data-noteidx="3"]'
        pg.wait_for_selector(new + ".target-flash")
        assert "Words of mine" in pg.inner_text(new)
        ctx.close()
        assert errors == []
    kept = json.loads((tmp_path / "report.ipynb").read_text("utf-8"))
    assert kept["cells"][3] == {"cell_type": "markdown", "metadata": {},
                                "source": "Words of mine"}
    assert [c for c in kept["cells"] if c is not kept["cells"][3]] == cells


def test_a_cell_hidden_while_find_is_open_stays_hidden(app):
    ctx, pg, errors = _page(app)
    assert _find(pg, "forty") == "1 / 1"
    _press(pg, _card("says") + " .cell-eye")
    assert not pg.is_visible(_card("says"))
    pg.click("#docfind-in")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.is_hidden("#docfind")
    assert not pg.is_visible(_card("says"))
    ctx.close()
    assert errors == []


def test_no_output_opens_the_code_of_a_cell_without_one(app):
    ctx, pg, errors = _page(app)
    code = _card("quiet") + " .codewrap"
    assert pg.get_attribute(code, "data-open") is None
    pg.evaluate("()=>[...document.querySelectorAll('.ab-band button')].find("
                "b=>b.textContent.trim()==='Which code').click()")
    row = '#ck-filter-menu [data-t="nooutput"] .ckf-state'
    for _ in range(3):
        if pg.inner_text(row).strip() == "On":
            break
        _press(pg, row)
    assert pg.inner_text(row).strip() == "On"
    assert pg.get_attribute(code, "data-open") is not None
    # a cell with an output is not asked
    assert pg.get_attribute(_card("says") + " .codewrap", "data-open") is None
    ctx.close()
    assert errors == []


def test_find_opens_the_box_of_the_tree_that_holds_a_match(app):
    ctx, pg, errors = _page(app)
    pg.evaluate("window.SemView.tree()")
    pg.wait_for_timeout(600)
    assert _find(pg, "forty") == "1 / 1"
    assert pg.evaluate(
        "()=>[...document.querySelectorAll('.tree-node mark.jv-doc.on')]"
        ".filter(m=>m.getClientRects().length).length") == 1
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("()=>document.querySelectorAll("
                       "'.tree-node.expanded, mark.jv-doc').length") == 0
    ctx.close()
    assert errors == []


def test_find_opens_over_a_presented_notebook(app):
    ctx, pg, errors = _page(app)
    pg.click("#doc-present")
    pg.wait_for_timeout(1200)
    assert _find(pg, "forty") == "1 / 1"
    assert pg.evaluate(
        "()=>{const b=document.querySelector('#docfind'),"
        "r=b.getBoundingClientRect(),e=document.elementFromPoint("
        "r.x+r.width/2,r.y+r.height/2);return !!e&&b.contains(e);}")
    ctx.close()
    assert errors == []


def test_a_notes_own_frame_is_not_a_cell(app):
    ctx, pg, errors = _page(app)
    assert pg.is_visible(_card("frame") + " .card p")
    assert _find(pg, "words in a frame") == "1 / 1"
    ctx.close()
    assert errors == []


def test_a_module_script_runs_once(app):
    ctx, pg, errors = _page(app)
    pg.wait_for_timeout(600)
    assert pg.inner_text(_card("module") + " #ran") == "waiting ran"
    ctx.close()
    assert errors == []


def test_the_filters_and_view_rows_fit_the_window(app):
    ctx, pg, errors = _page(app)
    over = {}
    for width in WIDTHS:
        pg.set_viewport_size({"width": width, "height": 800})
        pg.wait_for_timeout(500)
        for tab in ("filters", "view"):
            pg.click(f"#ab-tab-{tab}")
            pg.wait_for_timeout(300)
            over[width, tab] = pg.evaluate(
                "()=>{const b=[...document.querySelectorAll('.ab-band')]"
                ".find(x=>x.getClientRects().length);"
                "return b.scrollWidth-b.clientWidth;}")
    assert not any(over.values()), over
    ctx.close()
    assert errors == []
