# ruff: noqa: F811
"""A slide as a picture, in a browser: copied, PNG, SVG.

A deck with every kind of object on it, beside an open notebook with a
Plotly figure, an SVG, a PNG, a table and a note, is made into pictures and
the pictures are looked at:

* the PNG is the slide the show puts on the screen, pixel for pixel;
* the SVG is shapes and words (no foreignObject), and drawn on its own in
  the browser is the PNG;
* the dialog saves one file, or a .zip of a typed range; the clipboard gets
  a PNG; the strip's menu has both;
* the sizes are one, two and three times the slide's own, and a transparent
  picture has no background;
* a starboard is saved whole or as its starting view, and a logbook's page
  as it is on paper.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import json
import struct
import threading
import time
import zipfile
import zlib
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401


def _png(w, h, f) -> str:
    raw = b"".join(b"\0" + b"".join(bytes(f(x, y)) for x in range(w))
                   for y in range(h))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")).decode()


PIC = _png(80, 50, lambda x, y: (x * 3, y * 5, 200 if x // 10 % 2 else 40))
SVG = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 80'><style>"
       ".a{fill:#e07b39}</style><rect class='a' x='5' y='5' width='110' "
       "height='70' rx='10'/><circle cx='60' cy='40' r='25' fill='#1d6fa5'/>"
       "</svg>")
SVGURI = "data:image/svg+xml;base64," + base64.b64encode(SVG.encode()).decode()
PLOTLY = {"data": [{"type": "scatter", "x": [1, 2, 3], "y": [2, 4, 3]}],
          "layout": {"title": {"text": "Ocean heat"}}}


def _code(cid, data):
    return {"cell_type": "code", "execution_count": 1, "metadata": {},
            "id": cid, "source": f"#| id: {cid}\n#| title: {cid}\nplot()",
            "outputs": [{"output_type": "display_data", "metadata": {},
                         "data": data}]}


NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    _code("heat", {"application/vnd.plotly.v1+json": PLOTLY}),
    _code("svgfig", {"image/svg+xml": SVG}),
    _code("pngfig", {"image/png": PIC.split(",")[1]}),
    _code("frame", {"text/html": "<table class='dataframe'><tr><th>year</th>"
                    "</tr><tr><td>2001</td></tr></table>"})]}
DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 4, "w": 60, "text": "Words", "size": 6},
        {"k": "text", "x": 5, "y": 20, "w": 42, "size": 3,
         "text": "Plain bold italic",
         "html": "<p>Plain <b>bold</b> <i>italic</i> x<sup>2</sup> <span "
                 "style=\"color:#e07b39\">orange</span> words that run on to "
                 "a second line of the box</p>"},
        {"k": "text", "x": 5, "y": 42, "w": 42, "size": 3,
         "text": "One\nTwo\nThree",
         "html": "<p data-list=\"bullet\">One</p><p data-lvl=\"1\" "
                 "data-list=\"bullet\">Two</p><p data-list=\"number\">Three"
                 "</p>"},
        {"k": "rect", "x": 55, "y": 8, "w": 18, "h": 22, "fill": 1,
         "fillc": "#1d6fa5", "color": "#ffffff", "sw": 4,
         "grad": {"type": "linear", "ang": 30, "stops": [
             {"o": 0, "c": "#1d6fa5"}, {"o": 1, "c": "#e07b39"}]}},
        {"k": "rect", "shape": "star", "x": 78, "y": 8, "w": 16, "h": 24,
         "fill": 1, "fillc": "#e9c46a", "color": "#264653", "sw": 3},
        {"k": "arrow", "x1": 55, "y1": 40, "x2": 90, "y2": 55,
         "color": "#f2ad4b", "sw": 4},
        {"k": "draw", "x": 55, "y": 60, "w": 30, "h": 14, "color": "#ff9f1c",
         "sw": 4, "pts": [[0, 0.5], [0.3, 0.1], [0.6, 0.9], [1, 0.4]]},
        {"k": "text", "x": 5, "y": 80, "w": 40, "size": 3, "rot": -8,
         "bg": 1, "bgc": "#7c3aed", "op": 0.8, "text": "Turned"}]},
    {"layout": "blank", "sid": "s1", "bg": "#f7f4ec", "annots": [
        {"k": "image", "x": 4, "y": 6, "w": 26, "h": 30, "src": PIC},
        {"k": "image", "x": 36, "y": 6, "w": 26, "h": 30, "src": PIC,
         "crop": {"shape": "ellipse", "t": 0, "r": 0, "b": 0, "l": 0}},
        {"k": "image", "x": 68, "y": 6, "w": 26, "h": 30, "src": PIC,
         "crop": {"t": 10, "r": 20, "b": 10, "l": 5}, "shadow": "lift"},
        {"k": "image", "x": 4, "y": 48, "w": 26, "h": 30, "src": PIC,
         "rot": 15, "flipH": 1, "pfx": {"b": 20, "c": 30, "s": 0}},
        {"k": "image", "x": 36, "y": 48, "w": 26, "h": 30, "src": SVGURI}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "cell", "x": 3, "y": 4, "w": 45, "h": 44, "ref": "nb::heat",
         "part": "figure"},
        {"k": "cell", "x": 52, "y": 4, "w": 45, "h": 44, "ref": "nb::svgfig",
         "part": "figure"},
        {"k": "cell", "x": 3, "y": 52, "w": 30, "h": 44, "ref": "nb::pngfig",
         "part": "figure"},
        {"k": "cell", "x": 36, "y": 52, "w": 28, "h": 44,
         "ref": "nb::frame"}]},
    {"layout": "blank", "sid": "s3", "annots": [
        {"k": "table", "x": 4, "y": 4, "w": 44, "h": 40, "thead": 1,
         "grid": 1, "size": 2.3, "tstyle": "accent",
         "rows": [["Summer", "Days"], ["2016", "14"], ["2017", "9"]]},
        {"k": "chart", "x": 52, "y": 4, "w": 44, "h": 42, "ct": "bar",
         "cats": ["a", "b", "c"], "leg": 1,
         "series": [{"name": "One", "ys": [3, 5, 2]}]},
        {"k": "code", "x": 4, "y": 52, "w": 44, "h": 40, "lang": "python",
         "text": "for i in range(3):\n    print(i)\n"},
        {"k": "html", "x": 52, "y": 52, "w": 44, "h": 40,
         "html": "<div style='background:#264653;color:#fff;padding:12px'>"
                 "A block</div>"}]},
    {"layout": "blank", "sid": "s4", "annots": [
        {"k": "flip", "x": 4, "y": 6, "w": 40, "h": 60, "fid": "fb",
         "at": 1, "frames": [{"src": PIC}, {"src": SVGURI}]}]}]
BOARD = {"name": "board", "kind": "starboard", "sbl": {"grid": "dots"},
         "slides": [{"layout": "blank", "sid": "b0", "annots": [
             {"k": "text", "x": 30, "y": 40, "w": 30, "text": "Centre",
              "size": 5},
             {"k": "rect", "x": -60, "y": -20, "w": 30, "h": 30, "fill": 1,
              "fillc": "#2a9d6f", "color": "#ffffff", "sw": 3}]}]}

WORDS = ("Oceano\u00adgraphers characteristically demonstrate extra\u00ad"
         "ordi\u00adnarily compre\u00adhensive under\u00adstandings of the "
         "circulation. ")
LOG = {"name": "lb", "kind": "logbook", "lbhy": 1, "lblang": "en-GB",
       "flow": {"k": "text", "text": "x", "html":
                "<p data-st=\"h1\">Heading</p><p data-dc=\"d3\">" + WORDS * 4
                + "</p><p>" + WORDS * 60 + "</p><p data-dc=\"m2\">"
                + WORDS * 3 + "</p>"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6}]}]}


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / "nb.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": as_presentations([
            {"name": "talk", "slides": DECK}, BOARD, LOG]),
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
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.wait_for_timeout(700)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(1500)
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def _make(pg, opts: dict) -> list[bytes]:
    got = pg.evaluate("""async (o) => {
      const r = await window.SemDeckPicture(o), out = [];
      for (const b of r.blobs) {
        const u = new Uint8Array(await b.arrayBuffer());
        let s = '';
        for (let i = 0; i < u.length; i += 0x8000)
          s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
        out.push(btoa(s));
      }
      return out;}""", opts)
    return [base64.b64decode(x) for x in got]


def _size(png: bytes):
    return struct.unpack(">II", png[16:24])


def _differ(pg, a: bytes, b: bytes) -> dict:
    """Two PNGs compared by the browser: `thin` the share of pixels that are
    not the same, `blocks` how many 16-pixel squares are mostly different
    (an edge drawn softer is thin; a thing missing or moved is a block)."""
    return pg.evaluate("""async ([a, b]) => {
      const px = async (s) => {
        const bm = await createImageBitmap(await (await fetch(
          'data:image/png;base64,' + s)).blob());
        const c = new OffscreenCanvas(bm.width, bm.height);
        const x = c.getContext('2d');
        x.drawImage(bm, 0, 0);
        return [bm.width, bm.height, x.getImageData(0, 0, bm.width,
          bm.height).data];
      };
      const [w, h, p] = await px(a), [w2, h2, q] = await px(b);
      if (w !== w2 || h !== h2) return {size: [w, h, w2, h2]};
      const bw = Math.floor(w / 16), bh = Math.floor(h / 16);
      const bl = new Uint16Array(bw * bh);
      let n = 0;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const d = Math.max(Math.abs(p[i] - q[i]),
          Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2]));
        if (d > 60) {
          n++;
          const k = Math.floor(y / 16) * bw + Math.floor(x / 16);
          if (x < bw * 16 && y < bh * 16) bl[k]++;
        }
      }
      return {thin: n / (w * h), blocks: bl.filter(v => v > 128).length};
    }""", [base64.b64encode(a).decode(), base64.b64encode(b).decode()])


def test_the_png_is_the_slide_the_show_puts_on_the_screen(pg):
    pngs = _make(pg, {"as": "png", "k": 1, "range": [0, 1, 2, 3]})
    assert [_size(p) for p in pngs] == [(1280, 720)] * 4
    # (the editor and the show keep no scrollbar room, so a window as wide
    # as the slide holds it at 0, 0)
    pg.set_viewport_size({"width": 1280, "height": 720})
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(1500)
    for i, p in enumerate(pngs):
        box = pg.evaluate("""() => {const r=document.querySelector(
          '#deck-stage .slide').getBoundingClientRect();
          return [r.left,r.top,r.width,r.height];}""")
        assert box == [0, 0, 1280, 720]
        pg.mouse.move(640, 700)
        pg.wait_for_timeout(1200)
        got = _differ(pg, p, pg.screenshot(
            clip={"x": 0, "y": 0, "width": 1280, "height": 720}))
        assert got["blocks"] == 0 and got["thin"] < 0.02, (i, got)
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1200)


def test_the_svg_is_shapes_and_words_and_is_the_same_picture(pg, tmp_path):
    pngs = _make(pg, {"as": "png", "k": 1, "range": [0, 1, 2, 3]})
    svgs = [s.decode("utf-8") for s in
            _make(pg, {"as": "svg", "range": [0, 1, 2, 3]})]
    assert all(s.startswith("<?xml") for s in svgs)
    assert all("foreignObject" not in s for s in svgs)
    s0, s1, s2, s3 = svgs
    for w in ("Words", "Plain", "bold", "orange", "One", "Turned"):
        assert f">{w}" in s0, w                  # words are <text>
    assert "<polygon" in s0 or "<path" in s0     # the star
    assert s0.count("stop-color") == 2           # the rectangle's gradient
    assert "vector-effect" not in s0             # (PowerPoint has no such word)
    assert "<ellipse" in s1 and "feFlood" in s1 and "matrix(" in s1
    assert "svgfig" not in s2 and "Ocean heat" in s2      # Plotly's own SVG
    assert s2.count("<image") == 1               # the PNG figure, nothing else
    for w in ("Summer", "2017", "for", "range", "b<"):
        assert f">{w}" in s3, w
    assert s3.count("<image") == 1               # the HTML box
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1280, "height": 720})
    for i, s in enumerate(svgs):
        f = tmp_path / f"s{i}.svg"
        f.write_text(s, encoding="utf-8")
        p2.goto(f.as_uri())
        p2.wait_for_timeout(500)
        got = _differ(pg, pngs[i], p2.screenshot())
        assert got["blocks"] == 0 and got["thin"] < 0.03, (i, got)
    p2.close()


def test_sizes_and_a_transparent_background(pg):
    a, b, c = (_make(pg, {"as": "png", "k": k, "i": 0})[0]
               for k in (1, 2, 3))
    assert [_size(x) for x in (a, b, c)] == [(1280, 720), (2560, 1440),
                                             (3840, 2160)]
    # each says the size it is to be put into a document at
    for x, dpi in ((a, 96), (b, 192), (c, 288)):
        at = x.index(b"pHYs")
        assert round(struct.unpack(">I", x[at + 4:at + 8])[0] * 0.0254) == dpi
    alpha = """async (s) => {
      const bm = await createImageBitmap(await (await fetch(
        'data:image/png;base64,' + s)).blob());
      const c = new OffscreenCanvas(bm.width, bm.height);
      const x = c.getContext('2d');
      x.drawImage(bm, 0, 0);
      return [x.getImageData(5, 5, 1, 1).data[3],
        x.getImageData(830, 130, 1, 1).data[3]];}"""
    clear = _make(pg, {"as": "png", "k": 1, "i": 0, "clear": True})[0]
    assert pg.evaluate(alpha, base64.b64encode(a).decode()) == [255, 255]
    assert pg.evaluate(alpha, base64.b64encode(clear).decode()) == [0, 255]
    svg = _make(pg, {"as": "svg", "i": 0, "clear": True})[0].decode()
    assert 'width="1280" height="720" fill=' not in svg


def test_the_dialog_saves_a_file_or_a_zip_of_a_range(pg):
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.evaluate("document.getElementById('hm-pic').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.getElementById('hm-pic-menu').hidden")
    pg.click("#hm-pic-save")
    pg.wait_for_timeout(300)
    opts = pg.evaluate("[...document.querySelectorAll('#pic-size option')]"
                       ".map(o=>o.textContent)")
    assert opts[0].startswith("1280 × 720 pixels")
    assert opts[2].startswith("3840 × 2160 pixels")
    # the keys are the dialog's: Delete behind it deletes nothing
    n = pg.evaluate("SemApp.deckPres().slides.length")
    pg.keyboard.press("Delete")
    assert pg.evaluate("SemApp.deckPres().slides.length") == n
    pg.evaluate("document.getElementById('pic-size').value='1'")
    with pg.expect_download() as dl:
        pg.click("#pic-ok")
    assert dl.value.suggested_filename == "talk slide 1.png"
    assert _size(Path(dl.value.path()).read_bytes()) == (1280, 720)
    pg.wait_for_timeout(400)
    # a range, from the keyboard
    pg.evaluate("document.getElementById('mi-pic').click()")
    pg.wait_for_timeout(300)
    pg.fill("#pic-range-in", "2-3, 5")
    assert pg.evaluate("document.getElementById('pic-range').checked")
    assert pg.evaluate("document.getElementById('pic-copy').hidden")
    with pg.expect_download() as dl:
        pg.keyboard.press("Enter")
    assert dl.value.suggested_filename == "talk slides.zip"
    z = zipfile.ZipFile(Path(dl.value.path()))
    # the flip book is a picture a page
    assert z.namelist() == ["Slide 2.png", "Slide 3.png", "Slide 5-1.png",
                            "Slide 5-2.png"]
    assert all(z.read(n)[:8] == b"\x89PNG\r\n\x1a\n" for n in z.namelist())
    # words that are no range are said, and the dialog stays
    pg.evaluate("document.getElementById('mi-pic').click()")
    pg.fill("#pic-range-in", "two")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.getElementById('pic-dlg').hidden")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.getElementById('pic-dlg').hidden")


def test_copy_puts_a_png_on_the_clipboard(pg):
    pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
    pg.evaluate("localStorage.setItem('jv-slide-picture','{\"k\":1}')")
    pg.evaluate("document.getElementById('mi-pic-copy').click()")
    pg.wait_for_function("document.getElementById('deck-toast').textContent"
                         "==='Slide copied as a picture'", timeout=20000)
    got = pg.evaluate("""async () => {
      const it = (await navigator.clipboard.read())[0];
      const bm = await createImageBitmap(await it.getType('image/png'));
      return [it.types.join(), bm.width, bm.height];}""")
    assert got == ["image/png", 1280, 720]


def test_the_strips_menu_and_the_sorter(pg):
    row = pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '[data-idx]')].filter(e=>/film/.test(e.className))[1]
      .getBoundingClientRect();return [r.left+60,r.top+30];}""")
    pg.mouse.click(row[0], row[1], button="right")
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                       ".map(b=>b.textContent.trim())")
    assert "Copy as a picture" in rows and "Save as a picture" in rows
    pg.evaluate("[...document.querySelectorAll('#film-menu button')].find("
                "b=>b.textContent.trim()==='Save as a picture').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('pic-this-t').textContent"
                       ) == "This slide (2)"
    pg.keyboard.press("Escape")
    pg.evaluate("document.getElementById('vw-sorter').click()")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Control+a")
    pg.evaluate("[...document.querySelectorAll('.ovw-tools button')].find("
                "b=>b.textContent.trim()==='Pictures').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('pic-sel').checked")
    assert pg.evaluate("document.getElementById('pic-sel-t').textContent"
                       ) == "The 5 selected slides"


def test_a_board_whole_or_its_starting_view_and_a_logbooks_page(pg):
    pg.evaluate("SemApp.deckChoose('board')")
    time.sleep(1.5)
    whole = _make(pg, {"as": "png", "k": 1, "board": "all"})[0]
    start = _make(pg, {"as": "png", "k": 1, "board": "start"})[0]
    w, h = _size(whole)
    assert w > 1500 and h < w                  # everything on the board
    assert _size(start) == (1280, 720)
    svg = _make(pg, {"as": "svg", "board": "all"})[0].decode()
    assert f'width="{w}" height="{h}"' in svg
    assert "Centre" in svg and "#2a9d6f" in svg
    assert "<pattern" in svg                   # the grid the board shows
    assert "#2a9d6f" not in _make(
        pg, {"as": "svg", "board": "start"})[0].decode()
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.evaluate("document.getElementById('sb-pic').click()")
    pg.wait_for_timeout(300)
    pg.click("#sb-pic-save")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[document.getElementById('pic-which').hidden,"
                       "document.getElementById('pic-board').hidden]"
                       ) == [True, False]
    pg.evaluate("document.getElementById('pic-b-start').click()")
    assert pg.evaluate("document.querySelector('#pic-size option')"
                       ".textContent").startswith("1280 × 720")
    pg.keyboard.press("Escape")
    # a new logbook: its page, on paper
    pg.evaluate("document.getElementById('mi-newlog').click()")
    pg.wait_for_timeout(1500)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    pg.wait_for_timeout(300)
    for _ in range(2):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
    page = _make(pg, {"as": "png", "k": 1, "i": 0})[0]
    w, h = _size(page)
    assert abs(h / w - 297 / 210) < 0.01
    assert pg.evaluate("""async (s) => {
      const bm = await createImageBitmap(await (await fetch(
        'data:image/png;base64,' + s)).blob());
      const c = new OffscreenCanvas(bm.width, bm.height);
      const x = c.getContext('2d');
      x.drawImage(bm, 0, 0);
      return [...x.getImageData(4, 4, 1, 1).data];}""",
                       base64.b64encode(page).decode()) == [255] * 4
    assert "mm" in _make(pg, {"as": "svg", "i": 0})[0].decode()[:300]


def test_a_logbooks_page_with_drop_caps_and_hyphens(pg, tmp_path):
    pg.evaluate("SemApp.deckChoose('lb')")
    pg.wait_for_timeout(2500)
    n = pg.evaluate("SemApp.deckPres().slides.length")
    assert n > 1                               # its words run on to a page two
    png = _make(pg, {"as": "png", "k": 1, "i": 0})[0]
    svg = _make(pg, {"as": "svg", "i": 0})[0].decode("utf-8")
    w, h = _size(png)
    assert svg.count("-</text>") > 3           # a hyphen that is in no words
    assert "\u00ad" not in svg
    # page two's words are not in page one's file
    assert svg.count("<text") < 80
    f = tmp_path / "lb.svg"
    f.write_text(svg, encoding="utf-8")
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": w, "height": h})
    p2.goto(f.as_uri())
    p2.wait_for_timeout(500)
    got = _differ(pg, png, p2.screenshot())
    # (a page of small words: every edge of each is coloured for an LCD in
    # a window, and grey in a picture)
    assert got["blocks"] == 0 and got["thin"] < 0.2, got
    p2.close()
