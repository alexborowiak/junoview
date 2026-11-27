"""A link in a notebook's cell never takes Junoview away, in a browser.

An address in a note's words or in an output opens in a tab of its own; a
link to a heading goes to the heading, through a folded section too; a
link to a notebook beside this one opens that notebook; a link to any
other file says it is beside the notebook; and an address still on this
page is as it was when the press is over.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import http.server
import json
import os
import threading

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _md(*lines):
    return {"cell_type": "markdown", "metadata": {}, "source": "\n".join(lines)}


NB = {"cells": [
    _md("# Salinity", "",
        "Read [the paper](https://example.org/paper), or go to",
        "[the results](#Results-and-discussion), [the method](#method),",
        "[nowhere](#not-a-heading), [the data](data/salt.csv) or",
        "[the other notebook](other.ipynb).", "",
        "Write to [us](mailto:nobody@example.org)."),
    _md("## Method", "", *["A line of the method.\n"] * 30),
    {"cell_type": "code", "execution_count": 1, "metadata": {},
     "source": "table", "outputs": [
         {"output_type": "execute_result", "execution_count": 1,
          "metadata": {}, "data": {
              "text/html": "<table><tr><td><a href='https://example.org/t'>"
                           "a table's link</a></td></tr></table>",
              "text/plain": "table"}}]},
    _md("## Results and discussion", "", *["A line of the results.\n"] * 30),
], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}

OTHER = {"cells": [_md("# The other notebook")], "metadata": {}, "nbformat": 4,
         "nbformat_minor": 5}

# what the press would do: the link's target while the press is heard, and
# whether anything answered it, with the page's own move stopped
PRESS = """(words) => {
  const a=[...document.querySelectorAll('.nbshell:not([hidden]) .cardbody a')]
    .find(x=>x.textContent===words);
  let got=null;
  const see=e=>{got=[a.getAttribute('target'),e.defaultPrevented];
    e.preventDefault();};
  window.addEventListener('click',see);
  a.click();
  window.removeEventListener('click',see);
  return got;
}"""


@pytest.fixture()
def reader(tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    from junoview.server.routes import _make_handler
    from junoview.server.state import _AppState

    (tmp_path / "salt.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    (tmp_path / "other.ipynb").write_text(json.dumps(OTHER), encoding="utf-8")
    state = _AppState(tmp_path)
    state.note_open(tmp_path / "salt.ipynb")
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                            _make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_api.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:   # no browser installed for playwright
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1300, "height": 760})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        pg = ctx.new_page()
        pg.route("https://cdn.jsdelivr.net/**",
                 lambda r: r.fulfill(status=404, body=b""))
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/?t={state.token}")
        pg.wait_for_selector(".nbshell:not([hidden]) .cardbody a")
        pg.wait_for_timeout(500)
        yield pg
        browser.close()
        assert not errors, errors
    httpd.shutdown()


def _seen(pg, sel, words):
    """the part of the page with those words is on the screen"""
    return pg.evaluate("""([sel,words]) => [...document.querySelectorAll(
      '.nbshell:not([hidden]) '+sel)].some(h=>{const r=h.getBoundingClientRect();
      return h.textContent.trim()===words&&r.height>0&&r.top>=0
        &&r.top<innerHeight})""", [sel, words])


def test_an_address_opens_in_a_tab_of_its_own(reader):
    pg = reader
    assert pg.evaluate(PRESS, "the paper") == ["_blank", False]
    assert pg.evaluate(PRESS, "a table's link") == ["_blank", False]
    # the link is as it was, so no copy of the card carries a target
    pg.wait_for_timeout(50)
    assert pg.evaluate("document.querySelectorAll('.cardbody a[target]')"
                       ".length") == 0
    # an e-mail address leaves the page where it is, as it did
    assert pg.evaluate(PRESS, "us") == [None, False]


def test_a_heading_is_gone_to(reader):
    pg = reader
    at = pg.evaluate("location.hash")
    assert not _seen(pg, ".sectionhead h2", "Results and discussion")
    assert pg.evaluate(PRESS, "the results")[1] is True
    pg.wait_for_timeout(900)
    assert _seen(pg, ".sectionhead h2", "Results and discussion")
    # GitHub's way of writing one, and through a folded section
    pg.evaluate("""[...document.querySelectorAll('.sectionhead')].find(h=>
      h.textContent.includes('Method')).closest('.section')
      .querySelector('.sec-chev').click()""")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.querySelector('.section.sec-collapsed')")
    assert pg.evaluate(PRESS, "the method")[1] is True
    pg.wait_for_timeout(900)
    assert not pg.evaluate("!!document.querySelector('.section.sec-collapsed')")
    assert _seen(pg, ".sectionhead h2", "Method")
    # a heading that is not there is said, and the address has not moved
    assert pg.evaluate(PRESS, "nowhere")[1] is True
    assert "not-a-heading" in pg.inner_text("#doc-toast")
    assert pg.evaluate("location.hash") == at


def test_a_file_beside_the_notebook(reader):
    pg = reader
    assert pg.evaluate(PRESS, "the data")[1] is True
    assert "data/salt.csv" in pg.inner_text("#doc-toast")
    assert pg.evaluate("window.SemApp.order.length") == 1
    assert pg.evaluate(PRESS, "the other notebook")[1] is True
    pg.wait_for_function("window.SemApp.order.length===2")
    pg.wait_for_function("document.querySelector('.nbshell:not([hidden])')"
                         ".textContent.includes('The other notebook')")
    # and once it is open the link goes to its tab
    first = pg.evaluate("window.SemApp.order[0]")
    pg.evaluate(f"window.SemApp.activate({json.dumps(first)})")
    pg.wait_for_timeout(300)
    assert pg.evaluate(PRESS, "the other notebook")[1] is True
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.SemApp.order.length") == 2
    assert pg.evaluate("window.SemApp.active") != first
