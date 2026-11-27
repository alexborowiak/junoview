# ruff: noqa: F811
"""A starboard's PDF, standalone page and .pptx have its grid, in a browser.

The grid is drawn on the stage, under the board. Driven with each kind of
grid: the printed page (made into a PDF by the browser and looked at), the
standalone page and the .pptx, whose slide background is one square of the
grid, repeated from the board's own corner. Also covered: the grid kept out
of the show, no grid, and a .pptx's board keeping its ground when it is
opened here again.

With ``JUNOVIEW_SHOT_DIR`` set the PDF, the .pptx and a picture of the board
are left there.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

BOARD = {"name": "board", "kind": "starboard", "sbl": {"grid": "dots"},
         "slides": [{"layout": "blank", "sid": "b0", "bg": "#f7f4ec", "annots": [
             {"k": "text", "x": 30, "y": 40, "w": 30, "text": "Centre",
              "size": 5},
             {"k": "rect", "x": -60, "y": -20, "w": 30, "h": 30, "fill": 1,
              "fillc": "#2a9d6f", "color": "#ffffff", "sw": 3}]}]}


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": as_presentations([BOARD]), "open": [],
        "recent": []}), encoding="utf-8")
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
    page.evaluate("SemApp.deckChoose('board')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(1200)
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


def _look(pg, look):
    pg.evaluate("""l=>{const p=SemApp.deckPres();
      if(l) p.sbl=l; else delete p.sbl;SemApp.deckGo(0);}""", look)
    pg.wait_for_timeout(300)


def _printed(pg):
    """The page the PDF is of: its background's layers."""
    return pg.evaluate("""()=>{const r=window.SemDeckPrintRoot();
      const p=r.querySelector('.print-page');
      const o=getComputedStyle(p).backgroundImage;r.remove();return o;}""")


def test_a_printed_page_has_no_entrance(pg):
    """The PDF is made as soon as the pages are there: the slide's entrance
    (from nothing, .28 s) was under way, and the PDF pale."""
    got = pg.evaluate("""()=>{const r=window.SemDeckPrint();
      const s=r.querySelector('.print-page .slide'),c=getComputedStyle(s);
      const o=[c.animationName,c.opacity,s.getAnimations().length];
      r.remove();document.body.classList.remove('printing');return o;}""")
    assert got == ["none", "1", 0]


def _pptx(pg):
    n = pg.evaluate("window.__sent.length") + 1
    pg.evaluate("document.getElementById('mi-pptx').click()")
    pg.wait_for_function("n=>window.__sent.length>=n", arg=n, timeout=20000)
    return base64.b64decode(pg.evaluate("n=>window.__sent[n-1]", n))


def _bg(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return re.search(r"<p:bg>.*?</p:bg>",
                     z.read("ppt/slides/slide1.xml").decode())[0], z


@pytest.mark.parametrize("grid", ["dots", "lines", "graph"])
def test_the_grid_is_in_every_export(pg, tmp_path, grid):
    _look(pg, {"grid": grid})
    here = re.findall(r"(radial|linear)-gradient", _printed(pg))
    assert here == {"dots": ["radial"], "lines": ["linear"] * 2,
                    "graph": ["linear"] * 4}[grid]
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_text(encoding="utf-8")
    assert "data-jv-grid=" in html
    p2 = pg.context.new_page()
    f = tmp_path / "board.html"
    f.write_text(html, encoding="utf-8")
    p2.goto(f.as_uri())
    p2.wait_for_timeout(600)
    assert "gradient" in p2.evaluate(
        "getComputedStyle(document.querySelector('.print-page'))"
        ".backgroundImage")
    p2.close()
    data = _pptx(pg)
    bg, z = _bg(data)
    tile = re.search(r'<a:tile tx="(\d+)" ty="(\d+)" sx="(\d+)" sy="(\d+)" '
                     r'flip="none" algn="tl"/>', bg)
    assert tile and '<a:blip r:embed="' in bg, bg
    rid = re.search(r'r:embed="(\w+)"', bg)[1]
    rels = z.read("ppt/slides/_rels/slide1.xml.rels").decode()
    name = re.search(rf'Id="{rid}"[^>]*Target="\.\./media/([^"]+)"', rels)
    name = name or re.search(
        rf'Target="\.\./media/([^"]+)"[^>]*Id="{rid}"', rels)
    png = z.read(f"ppt/media/{name[1]}")
    px = int.from_bytes(png[16:20], "big")
    # one square of it: a 24th of the frame, five of them on graph paper
    pres = z.read("ppt/presentation.xml").decode()
    wide = int(re.search(r'<p:sldSz cx="(\d+)"', pres)[1])
    frame = 1280 * 9525
    cell = int(tile[3]) / 100000 * px * 9525
    assert abs(cell - frame / 24 * (5 if grid == "graph" else 1)) < cell * 0.003
    assert wide > frame
    # its ground comes back (the grid itself has no place in a slide)
    spec = read_pptx(data, "board.pptx")["spec"]
    got = spec["slides"][0].get("bg") or spec.get("bg")
    assert str(got).lower().lstrip("#") == "f7f4ec", (spec.get("bg"), got)
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        out = Path(os.environ["JUNOVIEW_SHOT_DIR"])
        (out / f"board-{grid}.pptx").write_bytes(data)
        pg.evaluate("""()=>{const r=window.SemDeckPrintRoot();
          document.body.classList.add('printing');}""")
        cdp = pg.context.new_cdp_session(pg)
        pdf = cdp.send("Page.printToPDF", {"printBackground": True,
                                           "preferCSSPageSize": True})
        (out / f"board-{grid}.pdf").write_bytes(base64.b64decode(pdf["data"]))


def test_no_grid_where_the_board_has_none_in_the_show(pg):
    for look in ({"grid": "lines", "ge": 1}, None):
        _look(pg, look)
        assert "gradient" not in _printed(pg)
        bg, _ = _bg(_pptx(pg))
        assert "<a:tile" not in bg and "F7F4EC" in bg.upper()
