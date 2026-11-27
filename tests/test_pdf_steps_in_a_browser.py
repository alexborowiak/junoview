"""A PDF with a page for each click, in a real Chromium.

File > PDF / print offers "A page for each click" when a slide has builds.
Ticked, a slide built in two clicks prints three pages (before the first
click, after it, and whole), and a slide with no builds prints once.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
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

BUILT = deck("Built talk", 2)
_a = BUILT["slides"][0]["annots"]
_a.append({"k": "text", "x": 8, "y": 64, "w": 84, "h": 8,
           "text": "First click", "size": 3.4,
           "anim": {"type": "appear", "order": 0}})
_a.append({"k": "text", "x": 8, "y": 76, "w": 84, "h": 8,
           "text": "Second click", "size": 3.4,
           "anim": {"type": "appear", "order": 1}})


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[BUILT])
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


def test_a_page_for_each_click(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Built talk')")
    time.sleep(1.2)
    got = pg.evaluate("""()=>{const r=SemDeckStepsRoot();
      const ps=[...r.querySelectorAll(':scope>.print-page')];
      const out=ps.map(p=>{
        /* a build not yet clicked waits as .an-prebuild (the print
           root itself is shown only while printing) */
        const shows=w=>[...p.querySelectorAll('*')].some(e=>
          e.childElementCount===0&&e.textContent.trim()===w
          &&!e.closest('.an-prebuild'));
        return [p.getAttribute('data-jv-s'),p.getAttribute('data-jv-k'),
          shows('First click'),shows('Second click')];});
      r.remove();return out;}""")
    assert [g[:2] for g in got] == [["0", "0"], ["0", "1"], ["0", "2"],
                                     ["1", None]], got
    # before the first click neither shows; after it, the first; whole,
    # both
    assert [g[2:] for g in got[:3]] == [[False, False], [True, False],
                                        [True, True]], got
    # the dialog offers it, because something here is built by clicks
    click(pg, "#app-file-btn,#deck-file-btn,#dc-file", 0)
    time.sleep(0.3)
    pg.evaluate("document.getElementById('mi-pdf').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    words = pg.evaluate("document.getElementById('ask-dlg').textContent")
    assert "A page for each click" in words
    pg.keyboard.press("Escape")
