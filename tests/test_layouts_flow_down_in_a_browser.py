"""A layout's changes reach its slides, in a real Chromium.

A layout of your own, changed and saved, moves the boxes still where its
slots were, leaves a box you moved where you put it, brings a new slot to
every slide as a placeholder, takes a removed slot's placeholders with it,
puts its master on the slides, and one Ctrl+Z puts it all back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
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

TITLE = {"id": "s1", "k": "text", "x": 6, "y": 6, "w": 88, "h": 12,
         "text": "Title", "size": 5, "b": 1, "style": "h1"}
PANEL = {"id": "s2", "k": "cell", "x": 6, "y": 22, "w": 44, "h": 50}


def _t(words, x=6, slot="s1"):
    a = {"k": "text", "x": x, "y": 6, "w": 88, "h": 12, "text": words,
         "size": 5, "b": 1, "style": "h1"}
    if slot:
        a["slot"] = slot
    return a


def _c(slot="s2"):
    a = {"k": "cell", "ref": None, "x": 6, "y": 22, "w": 44, "h": 50}
    if slot:
        a["slot"] = slot
    return a


FLOW = deck("Flow talk", 4)
FLOW["layouts"] = [{"id": "my1", "label": "Two up", "items": [TITLE, PANEL]}]
FLOW["masters"] = {"m1": {"name": "Dark band", "bg": "#112233"}}
FLOW["slides"][0].update({"layout": "blank", "lay": "my1",
                          "annots": [_t("Results"), _c()]})
FLOW["slides"][1].update({"layout": "blank", "lay": "my1",
                          "annots": [_t("Moved by hand", x=20), _c()]})
# from before slots had ids: matched by where its boxes stand
FLOW["slides"][2].update({"layout": "blank", "lay": "my1",
                          "annots": [_t("Old one", slot=None), _c(None)]})
for _i, _s in enumerate(FLOW["slides"]):
    _s["sid"] = "fl" + str(_i)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[FLOW])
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


def _slides(pg):
    return json.loads(pg.evaluate("JSON.stringify(SemApp.deckPres().slides)"))


def test_a_layout_changed_reaches_its_slides(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Flow talk')")
    time.sleep(1.2)
    items = [dict(TITLE, x=10, y=4, w=80), dict(PANEL, x=50),
             {"k": "text", "x": 6, "y": 76, "w": 88, "h": 16,
              "text": "Body text", "size": 3.9, "style": "body"}]
    n = pg.evaluate("(a)=>SemDeckLayoutSave('my1','Two up',a,'m1')", items)
    assert n == 3, n
    sl = _slides(pg)
    s0, s1, s2, s3 = sl
    # the untouched slide follows: its title and its panel move
    assert (s0["annots"][0]["x"], s0["annots"][0]["w"]) == (10, 80)
    assert s0["annots"][0]["text"] == "Results"     # what you typed stays
    assert s0["annots"][1]["x"] == 50
    # the new slot comes as a placeholder, tagged
    body = [a for a in s0["annots"] if a.get("slot") == "s3"]
    assert len(body) == 1 and body[0].get("ph") == 1, s0["annots"]
    # a title moved by hand keeps its place; its panel still follows
    assert s1["annots"][0]["x"] == 20 and s1["annots"][1]["x"] == 50
    # the slide from before slot ids: matched by place, and tagged now
    assert s2["annots"][0]["x"] == 10 and s2["annots"][0]["slot"] == "s1"
    # the layout's master on every slide laid out with it, not the others
    assert [s.get("mast") for s in sl] == ["m1", "m1", "m1", None]
    assert "lay" not in s3 or s3["lay"] != "my1"
    # a slot taken off: its empty panels go, the words stay
    stored = json.loads(pg.evaluate(
        "JSON.stringify(SemApp.deckPres().layouts[0].items)"))
    assert [it["id"] for it in stored] == ["s1", "s2", "s3"], stored
    n = pg.evaluate("(a)=>SemDeckLayoutSave('my1','Two up',a,'m1')",
                    [stored[0], stored[2]])
    assert n == 3, n
    s0 = _slides(pg)[0]
    assert [a.get("slot") for a in s0["annots"]] == ["s1", "s3"], s0
    # one Ctrl+Z puts the whole change back
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert [a.get("slot") for a in _slides(pg)[0]["annots"]] \
        == ["s1", "s2", "s3"]


def test_the_builder_names_a_master(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Flow talk')")
    time.sleep(1.2)
    pg.evaluate("document.getElementById('hm-lay-new').click()")
    pg.wait_for_function("!!document.getElementById('lb-mast')", timeout=5000)
    opts = pg.evaluate("""()=>[...document.querySelectorAll('#lb-mast option')]
      .map(o=>o.textContent)""")
    assert opts == ["None", "Dark band"], opts
