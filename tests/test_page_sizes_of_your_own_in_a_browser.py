"""16:10 and a custom slide size, in a real browser.

The tiles on Design > Page size, Custom size typed in centimetres, the
slide contents kept in shape from the toast, Ctrl+Z, and a .pptx of the
size and back from it.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import re
import time
import zipfile

import pytest

from decks_browser_helpers import INIT, ROOT, deck, launch, serve
from junoview.web import build_web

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
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                              accept_downloads=True)
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    time.sleep(1)
    d = deck("Sizes", 2)
    d["slides"][0]["annots"].append(
        {"k": "rect", "x": 10, "y": 60, "w": 20, "h": 30, "shape": "ellipse",
         "color": "#39a9c0", "sw": 4})
    f = tmp_path / "Sizes.junoview"
    f.write_text(json.dumps({"junoview": 1, "presentations": [d]}),
                 encoding="utf-8")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    page.wait_for_function("SemApp.deckPres()&&SemApp.deckPres().name==='Sizes'",
                           timeout=20000)
    time.sleep(2)
    page.evaluate("document.getElementById('rbn-tab-design').click()")
    time.sleep(0.5)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _tile(pg, page):
    pg.evaluate(f"document.querySelector('.page-tile[data-page=\"{page}\"]').click()")
    time.sleep(0.7)


def _shape(pg):
    """The ellipse on screen: its width over its height, and where it is."""
    return pg.evaluate("""() => {const e=document.querySelector(
      '#deck-stage .annot-layer .an-item[data-idx="2"]').getBoundingClientRect();
      const s=document.querySelector('#deck-stage .slide').getBoundingClientRect();
      return {ar:e.width/e.height,inside:e.left>=s.left-1&&e.right<=s.right+1
        &&e.top>=s.top-1&&e.bottom<=s.bottom+1,page:s.width/s.height};}""")


def test_sixteen_by_ten_and_what_is_on_it_kept_in_shape(pg):
    was = _shape(pg)
    assert abs(was["page"] - 339 / 191) < 0.02
    before = json.dumps(pg.evaluate("SemApp.deckPres().slides[0].annots"))
    _tile(pg, "a0p")
    tall = _shape(pg)
    assert abs(tall["page"] - 841 / 1189) < 0.01
    assert abs(tall["ar"] - was["ar"]) > 0.2        # stretched with the page
    # the toast's offer: everything scaled to fit, its shape as it was
    pg.evaluate("document.querySelector('#deck-toast .toast-act').click()")
    time.sleep(0.8)
    fit = _shape(pg)
    assert abs(fit["ar"] - was["ar"]) < 0.02 and fit["inside"], (was, fit)
    size = pg.evaluate("SemApp.deckPres().slides[0].annots[0].size")
    assert size < 6.4
    # two steps back, as they were made
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert json.dumps(pg.evaluate("SemApp.deckPres().slides[0].annots")) == before
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert abs(_shape(pg)["page"] - 339 / 191) < 0.02
    _tile(pg, "16x10")
    assert abs(_shape(pg)["page"] - 1.6) < 0.01
    assert pg.evaluate("SemApp.deckPres().page") == "16x10"


def test_a_size_of_your_own_typed_in_centimetres(pg, tmp_path):
    _tile(pg, "own")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.evaluate("""() => {const r=document.getElementById('ask-rows');
      const n=[...r.querySelectorAll('input[type=number]')],s=r.querySelector('select');
      const put=(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));
        e.dispatchEvent(new Event('change',{bubbles:true}));};
      put(s,'cm');put(n[0],'25');put(n[1],'12.5');}""")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.9)
    assert pg.evaluate("SemApp.deckPres().page") == "c250x125"
    assert abs(_shape(pg)["page"] - 2) < 0.01
    # its tile is the one lit, and says the size
    t = pg.evaluate("""() => {const t=document.querySelector(
      '.page-tile[data-page=own]');return [t.classList.contains('on'),
      t.textContent.trim()];}""")
    assert t == [True, "250 × 125 mm"]
    # a size no page can have changes nothing
    _tile(pg, "own")
    pg.evaluate("""() => {const n=[...document.querySelectorAll(
      '#ask-rows input[type=number]')];n[0].value='900';
      n[0].dispatchEvent(new Event('input',{bubbles:true}));
      n[0].dispatchEvent(new Event('change',{bubbles:true}));
      document.getElementById('ask-ok').click();}""")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.deckPres().page") == "c250x125"
    # a PowerPoint file of that size
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-pptx').click()")
    path = tmp_path / "own.pptx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    xml = zipfile.ZipFile(path).read("ppt/presentation.xml").decode()
    cx, cy = map(int, re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', xml).groups())
    assert abs(cx - 250 * 36000) < 2000 and abs(cy - 125 * 36000) < 2000

