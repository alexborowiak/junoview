"""Naming a deck's slides adds no undo step, driven in a real Chromium
against a web build, with real clicks.

``ensureSids`` names a slide the first time something needs the name (a
Save, the version taken when a deck opens), and the naming must not go
through markDirty's histPush. Checks:

- Home > New > Blank, a slide added, Save: Undo must not take the names
  away, and a later Save must not add a step that empties Redo;
- Home > Open > Presentations > From this computer, a deck whose slides have
  no names: Undo must not be lit before anything is done to the deck.

A .pptx import's slides are born named (ppt1, ppt2 ...); that is checked here
too. The pure half, the history functions themselves, is
tests/test_naming_slides_is_no_undo_step.py.

Opt-in like every browser check here: set ``JUNOVIEW_BROWSER_TESTS=1``
(through tests/pwshim where Playwright is not installed). The CDNs are
blocked, so it needs no network.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import threading
from pathlib import Path

import pytest

from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ROOT = Path(__file__).resolve().parents[1]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("t743") / "site"
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    handler = functools.partial(_Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def chromium():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as pw:
        browser = None
        for kw in ({"channel": "chromium"}, {}):
            try:
                browser = pw.chromium.launch(**kw)
                break
            except Exception:       # noqa: BLE001 -- try the next one
                continue
        if browser is None:
            pytest.skip("Chromium unavailable")
        yield browser
        browser.close()


_INIT = """
try{localStorage.setItem('plotline-tour','1');
  localStorage.setItem('plotline-tour-editor','1');}catch(e){}
/* the file door's <input>, not a handle picker, so the test hands it
   the file */
try{window.showOpenFilePicker=undefined;}catch(e){}
"""

# what Undo and Redo say: enabled or not
_UNDO = """() => {
  const u=document.getElementById('dc-undo'),
    r=document.getElementById('dc-redo');
  return [!u.disabled, !r.disabled];}"""

# the deck on screen as a save would write it: each slide's name, and
# how many boxes it holds
_SLIDES = """() => {
  const j=SemDeckParse(SemDeckFileHtml());
  const ps=Array.isArray(j)?j:(j.presentations||[j]);
  const n=SemApp.deckState().name;
  return ps.find(p=>p.name===n).slides.map(
    s=>[s.sid||null, (s.annots||[]).length]);}"""


def _page(chromium, site):
    ctx = chromium.new_context(viewport={"width": 1366, "height": 760})
    ctx.add_init_script(_INIT)
    for pat in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**"):
        ctx.route(pat, lambda r: r.abort())
    pg = ctx.new_page()
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(site, wait_until="load")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckNew==='function'"
                         "&&typeof SemDeckFileHtml==='function'",
                         timeout=60000)
    pg.wait_for_timeout(500)
    return ctx, pg, errs


def _home_presentations(pg):
    """Home's Presentations side, on screen."""
    pg.evaluate("(()=>{if(document.getElementById('wj-pres').hidden)"
                "document.getElementById('welcome-side-pres').click();})()")
    pg.wait_for_selector("#welcome-new", state="visible")
    pg.wait_for_timeout(200)


def _keep_in_this_browser(pg):
    """The first new deck asks where it lives: this browser, for now."""
    try:
        pg.wait_for_selector(".save-ask .sa-warn", timeout=3000)
    except Exception:       # noqa: BLE001 -- asked once, maybe not now
        return
    pg.click(".save-ask .sa-warn")
    pg.wait_for_timeout(300)


def _name_it(pg):
    """A new file asks its name: the one offered is taken."""
    pg.wait_for_function("""()=>!document.getElementById('ask-dlg').hidden
      &&document.getElementById('ask-t').textContent==='Name this file'""",
                         timeout=5000)
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    pg.wait_for_timeout(300)


def test_a_blank_decks_first_save_adds_no_undo_step(chromium, site):
    ctx, pg, errs = _page(chromium, site)
    try:
        # Home > Presentations > New > Blank
        _home_presentations(pg)
        pg.click("#welcome-new")
        pg.wait_for_selector("#nt-blank", state="visible")
        pg.wait_for_timeout(300)
        pg.click("#nt-blank")
        pg.wait_for_timeout(600)
        _name_it(pg)
        _keep_in_this_browser(pg)
        assert pg.evaluate(_UNDO) == [False, False]
        # one edit: a slide added
        pg.click("#film-add")
        pg.wait_for_timeout(500)
        assert pg.evaluate(_UNDO) == [True, False]
        assert [n for _, n in pg.evaluate(_SLIDES)] == [0, 3]
        # Save names the slides -- and is not a step
        pg.click("#dc-save")
        pg.wait_for_timeout(1000)
        named = pg.evaluate(_SLIDES)
        assert all(s for s, _ in named), named
        # the one Ctrl+Z takes the added slide back, and that was all
        pg.click("#dc-undo")
        pg.wait_for_timeout(500)
        assert len(pg.evaluate(_SLIDES)) == 1, \
            "Undo took the names away and left the slide added"
        assert pg.evaluate(_UNDO) == [False, True]
        # a Save after an undo keeps Redo
        pg.click("#dc-save")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(_UNDO) == [False, True], \
            "the Save after an undo pushed a step and emptied Redo"
        pg.click("#dc-redo")
        pg.wait_for_timeout(500)
        back = pg.evaluate(_SLIDES)
        assert [n for _, n in back] == [0, 3]
        # the slide that came back wears the name the first Save gave it
        assert back[1][0] == named[1][0]
        assert pg.evaluate(_UNDO) == [True, False]
        assert errs == []
    finally:
        ctx.close()


def test_a_deck_opened_from_a_file_has_nothing_to_undo(
        chromium, site, tmp_path):
    f = tmp_path / "from-file.json"
    f.write_text(json.dumps({"name": "from-file", "slides": [
        {"layout": "blank", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": "file one"}]},
        {"layout": "blank", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": "file two"}]}]}),
        encoding="utf-8")
    ctx, pg, errs = _page(chromium, site)
    try:
        # the library's File (File > Presentation)
        _home_presentations(pg)
        pg.evaluate("SemApp.deckHub()")
        pg.wait_for_selector("#presentation-hub-file", state="visible")
        pg.wait_for_timeout(300)
        with pg.expect_file_chooser() as fc:
            pg.click("#presentation-hub-file")
        fc.value.set_files(str(f))
        pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name"
                             "==='from-file'", timeout=20000)
        pg.wait_for_timeout(1200)
        # opening took its version, which named the slides: no step
        opened = pg.evaluate(_SLIDES)
        assert all(s for s, _ in opened), opened
        assert pg.evaluate(_UNDO) == [False, False], \
            "a deck just opened has something to undo"
        # and a Save has nothing to add
        _keep_in_this_browser(pg)
        pg.click("#dc-save")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(_UNDO) == [False, False]
        assert pg.evaluate(_SLIDES) == opened
        assert errs == []
    finally:
        ctx.close()


def test_a_pptx_import_has_nothing_to_undo(chromium, site):
    ctx, pg, errs = _page(chromium, site)
    try:
        # what the .pptx reader hands the editor (its spec): the landing
        # every .pptx door ends in
        spec = {"spec": {"widthMm": 254, "heightMm": 142.875, "slides": [
            {"items": [{"t": "text", "x": 5, "y": 5, "w": 80, "h": 10,
                        "text": "Imported one"}]},
            {"items": [{"t": "text", "x": 5, "y": 5, "w": 80, "h": 10,
                        "text": "Imported two"}]}]},
            "lost": [], "name": "imported.pptx"}
        pg.evaluate("(g)=>SemDeckImportPptxSpec(g,'imported.pptx')", spec)
        pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name"
                             "==='imported'", timeout=20000)
        pg.wait_for_timeout(1200)
        assert pg.evaluate(_SLIDES) == [["ppt1", 1], ["ppt2", 1]]
        assert pg.evaluate(_UNDO) == [False, False]
        _keep_in_this_browser(pg)
        pg.click("#dc-save")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(_UNDO) == [False, False]
        assert errs == []
    finally:
        ctx.close()
