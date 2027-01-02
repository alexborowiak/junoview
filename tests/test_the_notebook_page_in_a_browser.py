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
