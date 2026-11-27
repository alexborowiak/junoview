"""A poster's print safety, in a real Chromium.

A placed picture stretched over a poster column is marked soft, as a
notebook's figure is. Before you print's See it shows the page at its
printed size, and as it reads from 1, 2 or 3 metres.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import struct
import time
import zlib

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    deck,
    import_library,
    launch,
    library_file,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _png(n: int) -> str:
    """an n x n grey PNG as a data: address"""
    raw = b"".join(b"\x00" + b"\x80\x80\x80" * n for _ in range(n))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode()


POSTER = deck("A0 poster", 1)
POSTER["page"] = "a0p"
POSTER["slides"][0]["annots"].append(
    {"k": "image", "x": 10, "y": 30, "w": 40, "h": 28, "src": _png(64)})


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[POSTER])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1300, "height": 760})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    import_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def test_a_picture_is_judged_and_the_page_seen_at_size(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('A0 poster')")
    pg.wait_for_function("""()=>{const i=document.querySelector(
      '#deck-stage .an-image img');return !!(i&&i.naturalWidth);}""",
                         timeout=10000)
    time.sleep(0.6)
    # nothing on the slide says so; the picture's Object info does
    assert pg.evaluate("!document.querySelector('.dpi-warn')")
    pg.evaluate("""()=>{const e=document.querySelector('#deck-stage .an-image');
      const r=e.getBoundingClientRect();
      for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])
        e.dispatchEvent(new MouseEvent(t,{bubbles:true,clientX:r.x+r.width/2,
          clientY:r.y+r.height/2}));}""")
    time.sleep(0.5)
    pg.evaluate("document.getElementById('fmt-info').click()")
    time.sleep(0.5)
    said = pg.evaluate("(document.getElementById('obj-info')||{}).textContent||''")
    assert "Prints at" in said and "dpi at this size" in said, said
    natural = 841 / 25.4 * 96
    for d, want in (("0", natural), ("2", natural * 0.3)):
        pg.evaluate(f"""()=>document.querySelector(
          '#pf-see [data-pf-d="{d}"]').click()""")
        time.sleep(0.8)
        w = pg.evaluate("""()=>parseFloat(document.querySelector(
          '#deck-stage .slide').style.width)""")
        assert abs(w - want) < 3, (d, w, want)
    assert pg.evaluate("document.getElementById('zoom-val').textContent") \
        == "Zoom 30%"
