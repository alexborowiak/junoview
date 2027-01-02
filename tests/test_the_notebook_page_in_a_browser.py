"""What a reader does on a notebook's page, in a browser.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

import pytest

from app_browser_helpers import chromium
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_text
from junoview.render.page import render_html


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _md(text, nid):
    return {"cell_type": "markdown", "id": nid, "metadata": {},
            "source": text}


def _code(text, nid, *outputs):
    return {"cell_type": "code", "id": nid, "metadata": {},
            "execution_count": 1, "source": text, "outputs": list(outputs)}


def _nb(*cells):
    return parse_notebook({"cells": list(cells), "metadata": {},
                           "nbformat": 4, "nbformat_minor": 5})


def _printed(text):
    return {"output_type": "stream", "name": "stdout", "text": text}


@pytest.fixture()
def page(browser, tmp_path):
    """Opens a document's own page, saved as a file."""
    made = []

    def show(doc, **ctx):
        f = tmp_path / f"p{len(made)}.html"
        f.write_text(render_html(doc), encoding="utf-8")
        c = browser.new_context(**{"viewport": {"width": 1280, "height": 720},
                                   **ctx})
        made.append(c)
        c.route(re.compile("^https?:"), lambda rt: rt.abort())
        pg = c.new_page()
        pg.goto(f.as_uri(), wait_until="load")
        pg.wait_for_timeout(300)
        return pg

    yield show
    for c in made:
        c.close()


#: whether each cell's code can be read
OPEN = """()=>[...document.querySelectorAll('.card .codewrap')].map(w=>{
  const r=w.querySelector('pre').getBoundingClientRect();
  return document.elementsFromPoint(r.x+r.width/2,r.y+r.height/2)
    .some(e=>w.querySelector('pre').contains(e));})"""


def test_code_asked_for_is_open_while_the_rest_is_folded(page):
    pg = page(_nb(_code("#| code: show\nprint('a')", "a", _printed("a\n")),
                  _code("print('b')", "b", _printed("b\n"))))
    # Off takes it away like any other, and Fold brings it back open
    for state, shown in (("Fold", [True, False]), ("Off", [False, False]),
                         ("On", [True, True]), ("Fold", [True, False])):
        for _ in range(3):
            if pg.inner_text("#tv-code .tvstate") == state:
                break
            pg.click("#tv-code")
        pg.wait_for_timeout(300)
        assert pg.evaluate(OPEN) == shown, state


def test_a_file_is_not_told_to_be_run(page):
    for name, text, says in (("a.md", "Words alone.", None),
                             ("a.md", "", "This file is empty."),
                             ("a.md", "# Only a heading", None),
                             ("a.tex", "Words alone.", None)):
        pg = page(doc_from_text(name, text))
        said = pg.evaluate("[...document.querySelectorAll('.content *')]"
                           ".filter(e=>!e.children.length&&e.offsetHeight)"
                           ".map(e=>e.textContent).join(' ')")
        assert "has not been run" not in said, name
        assert (says or "") in said, name
        assert says or "is empty" not in said, name


#: where a cell of the page, a card or one of Raw's, has its head
AT = """a=>{const c=[...document.querySelectorAll(
  '.content .card[data-anchor],.rawview .rawcell[data-anchor]')].find(c=>
    c.dataset.anchor===a&&c.getClientRects().length);
  return c&&Math.round(c.getBoundingClientRect().top);}"""


def test_raw_and_tree_give_back_the_cell_being_read(page):
    """Raw's cells are of other heights than the cards, so a place on the
    one page is another cell's on the other."""
    pg = page(_nb(*[_code("\n".join(f"v{i}_{k} = {k}" for k in range(1 + i))
                          + f"\nprint({i})", f"c{i}", _printed(f"{i}\n" * 9))
                    for i in range(14)]))
    pg.evaluate("""()=>{document.querySelector(
      '.card[data-anchor="cell:c9"]').scrollIntoView({block:'start',
      behavior:'instant'});scrollBy({top:-200,behavior:'instant'});}""")
    pg.wait_for_timeout(300)
    was = pg.evaluate(AT, "cell:c9")
    assert was > 150
    for ids in (["view-raw"], ["view-tree", "view-tree"],
                ["view-tree", "view-raw"], ["view-raw"]):
        for i in ids:
            pg.evaluate("i=>document.getElementById(i).click()", i)
            pg.wait_for_timeout(1100)
        assert abs(pg.evaluate(AT, "cell:c9") - was) < 3, ids
