# ruff: noqa: F811
"""An export has the words being typed, in a browser.

An export asked for while the caret is still in the words (from code, or
with Ctrl+P) must include what was just typed, not the text as of the
last pause in typing. Checked for a text box on a slide and for a
logbook, across the standalone page (its pages and the deck inside it),
the printed pages, the .pptx, the .docx and the scrolling page.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 60, "text": "Box", "size": 5}]}]
LOG = {"name": "lb", "kind": "logbook",
       "flow": {"k": "text", "text": "Page"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6}]}]}


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": as_presentations([
            {"name": "talk", "slides": DECK}, LOG]),
        "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                              accept_downloads=True)
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');window.print=()=>{};}"
        "catch(e){}")
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.wait_for_timeout(700)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    # (what the app would write to the Downloads folder, kept here instead)
    page.evaluate("""()=>{const api=SemApp.api;window.__sent=[];
      SemApp.api=function(p,b){if(p!=='/api/export')
        return api.apply(this,arguments);
        window.__sent.push(b.b64);
        return Promise.resolve({ok:true,name:b.name,path:'x'});};}""")
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def _sent(pg, n):
    """The n-th file handed over, unzipped."""
    pg.wait_for_function("n=>window.__sent.length>=n", arg=n, timeout=20000)
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(
        pg.evaluate("n=>window.__sent[n-1]", n))))


def _type(pg, name, words):
    """Words typed at the end of the box (or the logbook), the caret left in
    them and nothing settled: the model has not heard of them."""
    pg.evaluate(f"SemApp.deckChoose('{name}')")
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(900)
    xy = pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-stage .slide .an-tx').getBoundingClientRect();
      return [r.x+20,r.y+r.height/2];}""")
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(400)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(words, delay=0)
    assert pg.evaluate("document.activeElement.isContentEditable")
    assert words not in pg.evaluate("JSON.stringify(SemApp.deckPres())")


def test_a_slides_exports(pg, tmp_path):
    _type(pg, "talk", "alpha")
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    page = Path(dl.value.path()).read_text(encoding="utf-8")
    assert "Boxalpha" in page.split('id="print-root"')[1].split("<script")[0]
    assert page.count("Boxalpha") >= 2            # and in the deck inside it
    _type(pg, "talk", "beta")
    words = pg.evaluate("""()=>{const r=window.SemDeckPrint();
      const t=r.textContent;r.remove();
      document.body.classList.remove('printing');return t;}""")
    assert "alphabeta" in words
    _type(pg, "talk", "gamma")
    pg.evaluate("document.getElementById('mi-pptx').click()")
    assert "alphabetagamma" in _sent(pg, 1).read(
        "ppt/slides/slide1.xml").decode()


def test_a_logbooks_exports(pg, tmp_path):
    _type(pg, "lb", "alpha")
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    page = Path(dl.value.path()).read_text(encoding="utf-8")
    assert "Pagealpha" in page.split('id="print-root"')[1].split("<script")[0]
    _type(pg, "lb", "beta")
    pg.evaluate("document.getElementById('mi-docx').click()")
    assert "alphabeta" in _sent(pg, 1).read("word/document.xml").decode()
