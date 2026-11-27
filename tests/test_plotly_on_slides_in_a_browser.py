# ruff: noqa: F811
"""A notebook's Plotly figure on a slide, in a browser.

The whole figure is in its frame whatever the frame's size, with the frame
as its shape, in the editor, the strip and the show. This holds for a figure
that fixes its own size, and for one the graphics card draws, which keeps
its points. A .pptx and a Word file have the figure as a picture.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``); needs the network, for Plotly itself.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import struct
import threading
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server import routes
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_more_shapes_in_a_browser import _bytes

PLOTLY = "https://cdn.plot.ly/plotly-2.35.2.min.js"

LINES = [{"type": "scatter", "x": [1, 2, 3, 4], "y": [2, 4, 3, 5],
          "name": "North"},
         {"type": "bar", "x": [1, 2, 3, 4], "y": [1, 2, 1, 3], "name": "South"}]
MANY = [{"type": "scattergl", "mode": "markers", "x": list(range(60)),
         "y": [i % 7 for i in range(60)],
         "marker": {"color": "#d6281f", "size": 14}}]


def _code(cid, data, **layout):
    return {"cell_type": "code", "execution_count": 1, "metadata": {},
            "id": cid, "source": f"#| id: {cid}\n#| title: {cid}\nplot()",
            "outputs": [{"output_type": "display_data", "metadata": {}, "data": {
                "application/vnd.plotly.v1+json": {
                    "data": data, "layout": {"title": {"text": cid}, **layout}}}}]}


NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    _code("heat", LINES), _code("fixed", LINES, width=600, height=400),
    _code("many", MANY)]}


def _cell(ref, x, y, w, h, **k):
    return {"k": "cell", "x": x, "y": y, "w": w, "h": h, "ref": f"nb::{ref}",
            **k}


DECK = [{"layout": "blank", "sid": "s0", "annots": [
            _cell("heat", 3, 4, 45, 44, part="figure"),
            _cell("heat", 52, 4, 25, 30, part="figure"),
            _cell("fixed", 3, 52, 60, 44, part="figure"),
            _cell("heat", 68, 52, 28, 44)]},
        {"layout": "blank", "sid": "s1", "bg": "#ffffff", "annots": [
            _cell("many", 10, 10, 60, 70, part="figure")]}]

LOG = {"name": "lb", "kind": "logbook",
       "flow": {"k": "text", "text": "Words"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6}, _cell("heat", 15, 30, 50, 30,
                                            part="figure", wrap="tb")]}]}


@pytest.fixture(scope="module", autouse=True)
def reached():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")
    try:
        urllib.request.urlopen(PLOTLY, timeout=20).close()
    except OSError:
        pytest.skip("Plotly cannot be reached")


@pytest.fixture
def open_deck(browser, tmp_path):
    made = []

    def go(*decks, nb=NB, name="talk"):
        (tmp_path / "nb.ipynb").write_text(json.dumps(nb), encoding="utf-8")
        (tmp_path / _PROJECT_FILE).write_text(json.dumps({
            "presentations": as_presentations(list(decks)),
            "open": [str(tmp_path / "nb.ipynb")],
            "recent": [str(tmp_path / "nb.ipynb")]}), encoding="utf-8")
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                                  accept_downloads=True)
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
        page.wait_for_function("window.SemApp && SemApp.deckLoad",
                               timeout=60000)
        page.evaluate("SemApp.deckLoad()")
        page.wait_for_function("typeof SemApp.deckChoose==='function'",
                               timeout=60000)
        page.evaluate(f"SemApp.deckChoose({json.dumps(name)})")
        page.wait_for_selector(".annot-layer .an-item", timeout=20000)
        page.wait_for_function("window.Plotly&&document.querySelector("
                               "'.annot-layer .plot-fit')", timeout=40000)
        page.wait_for_timeout(1500)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


# every frame's box, and the drawing in it, in the window's pixels
LOOK = """(sel) => [...document.querySelectorAll(sel+' .an-cell')].map(c=>{
  const r=c.getBoundingClientRect(),m=c.querySelector('svg.main-svg');
  if(!m) return null;
  const q=m.getBoundingClientRect();
  return {w:r.width,h:r.height,sw:q.width,sh:q.height,
    inside:q.left>=r.left-1.5&&q.right<=r.right+1.5&&q.top>=r.top-1.5
      &&q.bottom<=r.bottom+1.5,
    title:(c.querySelector('.gtitle')||{}).textContent||'',
    legend:[...c.querySelectorAll('.legendtext')].map(t=>t.textContent)
      .join()}})"""


def test_the_whole_figure_is_in_its_frame(open_deck):
    pg = open_deck({"name": "talk", "slides": DECK})
    # the notebook's own figure is wider than any of the frames
    wide = pg.evaluate("""()=>+document.querySelector(
      '.annot-layer .main-svg').getAttribute('width')""")
    assert wide > 600
    for sel in (".annot-layer", "#film-list .film-row[data-idx='0']"):
        got = [x for x in pg.evaluate(LOOK, sel) if x]
        assert got, sel
        for x in got:
            assert x["inside"], (sel, x)
            # the frame is the figure's shape, with no band beside it
            if "film" not in sel:
                assert abs(x["w"] / x["h"] - x["sw"] / x["sh"]) < 0.06, (sel, x)
            assert x["legend"] == "North,South" and x["title"], (sel, x)
    fixed = pg.evaluate(LOOK, ".annot-layer")[2]
    assert abs(fixed["w"] / fixed["h"] - 1.5) < 0.02
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"])
                               / "plotly-slide.png"))
    pg.keyboard.press("F5")
    pg.wait_for_timeout(2500)
    for x in pg.evaluate(LOOK, ".annot-layer"):
        assert x["inside"] and x["w"] > 250, x
    pg.keyboard.press("Escape")


def _red(pg, sel):
    """how much of what is on screen there is the points' red"""
    r = pg.evaluate("""s=>{const r=document.querySelector(s)
      .getBoundingClientRect();return [r.x,r.y,r.width,r.height]}""", sel)
    png = pg.screenshot(clip=dict(zip(("x", "y", "width", "height"), r,
                                      strict=True)))
    return pg.evaluate("""async b=>{const i=new Image();
      i.src='data:image/png;base64,'+b;await i.decode();
      const c=document.createElement('canvas');c.width=i.width;c.height=i.height;
      const g=c.getContext('2d');g.drawImage(i,0,0);
      const d=g.getImageData(0,0,c.width,c.height).data;let n=0;
      for(let k=0;k<d.length;k+=4)
        if(d[k]>170&&d[k+1]<90&&d[k+2]<90) n++;
      return n}""", base64.b64encode(png).decode())


def test_points_the_graphics_card_draws_are_there(open_deck):
    pg = open_deck({"name": "talk", "slides": DECK})
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_function("document.querySelector('.annot-layer .an-cell img')",
                         timeout=30000)
    pg.wait_for_timeout(600)
    assert _red(pg, ".annot-layer .an-cell") > 500
    # an edit draws the slide again: at once, with no empty figure between
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(500)
    pg.evaluate("SemApp.deckGo(1)")
    assert pg.evaluate("!!document.querySelector('.annot-layer .an-cell img')")


def _png_size(b: bytes):
    assert b[:4] == b"\x89PNG"
    return struct.unpack(">II", b[16:24])


def test_powerpoint_has_the_figures(open_deck):
    pg = open_deck({"name": "talk", "slides": DECK})
    z = zipfile.ZipFile(io.BytesIO(_bytes(pg)))
    pics = [n for n in z.namelist() if re.match(r"ppt/media/.*\.png$", n)]
    sizes = {_png_size(z.read(n)) for n in pics}
    assert (1800, 1200) in sizes                     # the fixed one, three times
    one = z.read("ppt/slides/slide1.xml").decode("utf-8")
    two = z.read("ppt/slides/slide2.xml").decode("utf-8")
    assert one.count("<p:pic>") == 4 and two.count("<p:pic>") == 1
    # each is the figure's shape, not stretched to the frame that was drawn
    exts = [(int(a), int(b)) for a, b in re.findall(
        r"<p:pic>.*?<a:ext cx=\"(\d+)\" cy=\"(\d+)\"/>", one, re.S)]
    ratios = sorted(round(w / h, 1) for w, h in exts)
    assert ratios[0] == 1.5 and all(r > 2 for r in ratios[1:]), ratios


def test_a_word_file_has_the_figure(open_deck):
    pg = open_deck(LOG, name="lb")
    pg.wait_for_selector(".lb-body.lb-live", timeout=20000)
    pg.evaluate("document.getElementById('mi-docx').click()")
    out, made = routes.export_folder(), []           # (tests/conftest.py)
    for _ in range(80):
        made = list(out.glob("*.docx"))
        if made and made[0].stat().st_size:
            break
        pg.wait_for_timeout(250)
    z = zipfile.ZipFile(made[0])
    pics = [n for n in z.namelist() if n.startswith("word/media/")]
    assert len(pics) == 1
    w, h = _png_size(z.read(pics[0]))
    cx, cy = map(int, re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', z.read(
        "word/document.xml").decode("utf-8")).groups())
    assert abs(cx / cy - w / h) < 0.05
