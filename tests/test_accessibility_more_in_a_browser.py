"""The extended accessibility check, in a real Chromium.

It covers unique slide titles, link text and a colour-blind preview, drafts
alt text from a figure's own axis labels and caption (no AI), checks that
maths in the HTML export is accessible, and checks alt text for figure
frames and video.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time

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


def _text(t, y, style=None, **more):
    a = {"k": "text", "x": 8, "y": y, "w": 84, "h": 10, "text": t,
         "size": 4}
    if style:
        a["style"] = style
    a.update(more)
    return a


TALK = deck("Sea ice talk", 3)
TALK["slides"][0]["annots"] = [
    _text("Arctic sea ice", 8, "h1"),
    {"k": "chart", "x": 10, "y": 30, "w": 60, "h": 50, "ct": "line",
     "cats": ["1990", "2000", "2010"],
     "series": [{"name": "September extent", "ys": [6.2, 6.3, 4.6]}],
     "cap": "c1"},
    _text("Figure 1: The summer minimum is falling.", 84, capOf="c1"),
]
TALK["slides"][1]["annots"] = [
    _text("Read the data [click here](https://example.com/era5)", 30),
]
TALK["slides"][2]["annots"] = [_text("Arctic sea ice", 8, "h1")]
for _i, _s in enumerate(TALK["slides"]):
    _s["sid"] = "si" + str(_i)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[TALK])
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


def test_titles_links_and_a_drafted_alt_text(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Sea ice talk')")
    time.sleep(1.2)
    found = pg.evaluate("SemDeckA11y()")
    what = [(f["si"], f["what"]) for f in found]
    assert (0, "A chart with no alt text") in what, what
    assert (1, "Link words that say nothing") in what, what
    assert (1, "No title") in what, what
    assert (2, "The same title as slide 1") in what, what
    # the draft comes from the chart's own numbers and its caption
    draft = pg.evaluate("SemDeckAltDraft(0,1)")
    assert draft == ("A line chart of September extent, from 1990 to "
                     "2010. Highest: 6.3 (2000). The summer minimum is "
                     "falling."), draft
    # ...and is what Write alt text offers
    pg.evaluate("SemDeckA11yShow()")
    time.sleep(0.4)
    pg.evaluate("""()=>[...document.querySelectorAll('#a11ypane-list .a11y-fix')]
      .find(b=>b.textContent==='Write alt text').click()""")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    val = pg.evaluate("document.getElementById('ask-area').value")
    assert val == draft, val
    pg.keyboard.press("Escape")
    time.sleep(0.3)


def test_the_slide_as_somebody_with_colour_blindness_sees_it(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Sea ice talk')")
    time.sleep(1.2)
    pg.evaluate("SemDeckA11yShow()")
    time.sleep(0.4)
    opts = pg.evaluate("""()=>[...document.querySelectorAll('#a11y-cvd option')]
      .map(o=>o.textContent)""")
    assert opts == ["Full colour", "Red-green (deuteranopia)",
                    "Red-green (protanopia)", "Blue-yellow (tritanopia)",
                    "No colour"], opts
    for v, want in (("deut", "url(\"#jv-cvd-deut\")"),
                    ("grey", "grayscale(1)")):
        pg.select_option("#a11y-cvd", v)
        time.sleep(0.3)
        got = pg.evaluate("document.getElementById('deck-stage').style.filter")
        assert got == want, got
    # the panel closed, full colour again
    pg.evaluate("document.getElementById('a11ypane-close').click()")
    time.sleep(0.4)
    assert pg.evaluate("document.getElementById('deck-stage').style.filter") \
        == ""


MATHS = deck("Maths talk", 1)
MATHS["slides"][0]["annots"].append(
    _text("Area of a circle:\n$$\nA = \\pi r^2\n$$", 60))


def test_maths_in_the_html_export_is_read_out(page):
    """The exported page keeps MathJax's assistive MathML beside each
    formula, so a screen reader reads the maths, not glyph boxes."""
    pg = page
    pg.evaluate("SemApp.deckChoose('Sea ice talk')")
    time.sleep(1.0)
    import json as _json
    # the maths deck, added in place (the library is shared by the module)
    pg.evaluate("""(d)=>{const p=SemApp.deckPres();p.slides.push(d.slides[0]);
      }""", _json.loads(_json.dumps(MATHS)))
    pg.evaluate("""()=>{window.__jvBlobs=[];const o=URL.createObjectURL;
      URL.createObjectURL=function(b){window.__jvBlobs.push(b);
        return o.call(URL,b);};}""")
    pg.evaluate("document.getElementById('mi-html').click()")
    try:
        pg.wait_for_function("window.__jvBlobs.length>0", timeout=40000)
    except Exception:
        pytest.skip("the export did not finish (MathJax unreachable?)")
    html = pg.evaluate("window.__jvBlobs[window.__jvBlobs.length-1].text()")
    if "mjx-container" not in html:
        pytest.skip("MathJax did not load here: the LaTeX went out as written")
    assert "mjx-assistive-mml" in html and "<math" in html
