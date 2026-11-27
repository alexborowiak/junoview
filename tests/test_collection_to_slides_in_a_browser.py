"""A collection becomes a presentation, and back, driven in Chromium
against the real app server.

Opt-in like the theme matrix (it needs Playwright's Chromium): set
``JUNOVIEW_BROWSER_TESTS=1``. The pure halves (the build, Update's diff
and apply, Make as collection's items and links) run in the ordinary
suite: tests/test_collection_to_slides.py.

1. A collection of cells and notes; Make as presentation with one box
   left out and two reordered: the deck has those slides, in that order,
   with their figures drawn from the kept copies.
2. A slide edited; a note added in the collection; Update from the
   collection keeps the edit, adds the note's slide at its place, and is
   one Ctrl+Z.
3. Back to the collection and Open as slides switch tabs, and neither
   draws again what is already drawn.
4. A reload keeps the links both ways.
5. Make as collection from a deck: a new collection, linked back; renamed,
   the link follows; deleted, the deck keeps working, unlinked, and says
   so.

Also covered:
- A button with nothing behind it is not drawn; the dialog keeps the
  keyboard; Back parks the editor and Open as slides shows it again without
  drawing it, while a change made while it was parked draws it again; Make
  is one Ctrl+Z; a collection edited away from its own tab, or made by Make
  as collection, reaches junoview_project.json and the readout says so
  until it has; the Update dialog fits a laptop; a long output says it was
  cut.
- The collection head's tool row is one row at both laptop sizes, light and
  dark, with tabs on top and at the side, and the editor docked beside it
  or not: short words first, then More.
- A deck made with nothing else edited reaches junoview_project.json within
  10 s, from a saved collection and a just-made one. More's menu (and every
  collection menu) moves by the arrows and gives the keyboard back to its
  opener on Escape.
"""

from __future__ import annotations

import json
import os
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.loader import load_doc
from junoview.notebook.presentations import as_presentations
from junoview.render.page import deck_payload
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"
COL = "climate story"


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def _project(root: Path) -> dict:
    nb = root / NB.name
    nb.write_bytes(NB.read_bytes())
    items = json.loads(deck_payload(load_doc(nb)))["items"]
    figs = [it["anchor"] for it in items if it.get("kind") == "figure"]
    stem = nb.stem
    talk = {"name": "talk", "slides": [
        {"layout": "blank", "notes": "Say the big thing first.",
         "annots": [{"k": "text", "x": 5, "y": 4, "w": 90, "h": 11,
                     "text": "The blocking high", "style": "h1"},
                    {"k": "cell", "x": 10, "y": 20, "w": 80, "h": 60,
                     "ref": f"{stem}::{figs[0]}"}]},
        {"layout": "blank",
         "annots": [{"k": "text", "x": 5, "y": 4, "w": 90, "h": 11,
                     "text": "Why it matters", "style": "h1"},
                    {"k": "text", "x": 5, "y": 20, "w": 90, "h": 30,
                     "text": "It stalls the westerlies\nfor days",
                     "list": "bullet"}]}]}
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([talk]), "open": [str(nb)],
         "recent": [str(nb)]}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    return {"stem": stem}


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def app(browser, tmp_path):
    fx = _project(tmp_path)
    yield from _serve(browser, tmp_path, fx)


def _serve(browser, tmp_path, fx):
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url, "root": tmp_path, **fx}
    finally:
        srv.shutdown()
        srv.server_close()


def _page(app, w=1366, h=657, scheme="dark"):
    ctx = app["b"].new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('plotline-scheme'," + json.dumps(scheme)
        + ");}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    # the editor loads on first use (app.js jvDeck); these drive its API
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_timeout(800)
    return ctx, pg, errs


COLTAB = "document.querySelector('.coltab:not([hidden])')"


def _col_btn(pg, rx):
    return pg.evaluate(
        "rx=>{const el=" + COLTAB + ";if(!el)return false;"
        "const b=[...el.querySelectorAll('.col-tools .col-btn')]"
        ".find(b=>new RegExp(rx).test(b.textContent));"
        "if(!b||b.hidden)return false;b.click();return true;}", rx)


def _add_note(pg, md):
    assert _col_btn(pg, "Add a note")
    pg.wait_for_timeout(300)
    pg.fill(".coltab:not([hidden]) .col-edit textarea", md)
    pg.evaluate("[..." + COLTAB + ".querySelectorAll('.col-edit .col-btn')]"
                ".find(b=>/Save/.test(b.textContent)).click()")
    pg.wait_for_timeout(400)


def _collection(pg, name=COL, open_it=True):
    pg.evaluate("SemCollect.showing(document.querySelector('#ab-collect'))")
    pg.wait_for_timeout(300)
    pg.evaluate("rx=>{const b=[...document.querySelectorAll('button,"
                "[role=menuitem]')].find(b=>new RegExp(rx).test("
                "b.textContent.trim())&&b.offsetParent);b.click()}",
                "^New collection")
    pg.wait_for_timeout(400)
    pg.fill("#ask-in", name)
    pg.click("#ask-ok")
    pg.wait_for_timeout(600)
    if not open_it:
        return
    pg.evaluate("n=>SemCollect.open(n)", name)
    pg.wait_for_timeout(900)


def _deck(pg):
    return pg.evaluate("SemColSlides.deck()")


def _model(pg, name=COL):
    return pg.evaluate("n=>SemColSlides.model(n)", name)


def _cis(d):
    return [s.get("ci") for s in d["slides"]]


def _door_box(pg, rx):
    """the collection door's box on screen ([w, h]), [0, 0] when it is not
    drawn -- what a person sees, not the .hidden property (a class's own
    display outranked [hidden] and the dead door stayed on screen)"""
    return pg.evaluate(
        "rx=>{const el=" + COLTAB + ";const b=[...el.querySelectorAll("
        "'.col-tools .col-btn')].find(b=>new RegExp(rx).test(b.textContent));"
        "if(!b)return null;const r=b.getBoundingClientRect();"
        "return [Math.round(r.width),Math.round(r.height)]}", rx)


# the deck's tab in the top strip: [marked current, aria-selected]
TAB_ON = ("n=>{const t=[...document.querySelectorAll('.top-pres-tab')]"
          ".find(t=>t.dataset.pres===n);if(!t)return null;const a=t"
          ".querySelector('[aria-selected]')||t;return [t.classList"
          ".contains('current'),a.getAttribute('aria-selected')]}")


def _file(app):
    """the project file as the server last wrote it: read again while a
    write is landing (the server writes it in place, so a read can meet
    it empty or half written)"""
    for _ in range(40):
        try:
            return json.loads(
                (app["root"] / _PROJECT_FILE).read_text("utf-8"))
        except ValueError:
            time.sleep(0.05)
    return json.loads((app["root"] / _PROJECT_FILE).read_text("utf-8"))


def _in_file(app, name):
    return [p for p in _file(app)["presentations"] if p.get("name") == name]


def test_a_collection_becomes_a_presentation_and_back(app):
    ctx, pg, errs = _page(app)
    _collection(pg)
    _add_note(pg, "# Why blocking matters\n\nBlocking highs **stall** the "
                  "westerlies.")
    _add_note(pg, "A plain note, with a `z500_anom` name.")
    items = _model(pg)["items"]
    assert len(items) > 10
    assert [i["k"] for i in items[-2:]] == ["note", "note"]
    # nothing made from it yet: Open as slides waits until there is -- not
    # drawn at all, so the head's row holds the five that do something
    assert _door_box(pg, "Open as slides") == [0, 0]
    assert _door_box(pg, "Make as presentation")[0] > 0
    # -- Make as presentation: one box left out, two moved ------------------
    assert _col_btn(pg, "Make as presentation")
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('.cps-row')]"
                       ".map(r=>r.dataset.id)")
    assert rows == [i["id"] for i in items]
    # the keyboard starts on the first box's tick and stays in the dialog
    # (it began on Create, the last control, and the first Tab left the
    # dialog for the tab strip behind its shade)
    foc = ("(()=>{const a=document.activeElement;return [!!a.closest("
           "'.cps-box'),a.className]})()")
    assert pg.evaluate(foc) == [True, "cps-ck"]
    # back past the title's "?" and round to Create; on again, round to the
    # "?" and the first tick
    pg.keyboard.press("Shift+Tab")
    assert pg.evaluate(foc) == [True, "jv-q"]
    pg.keyboard.press("Shift+Tab")
    assert pg.evaluate(foc) == [True, "col-btn primary cps-go"]
    pg.keyboard.press("Tab")
    assert pg.evaluate(foc) == [True, "jv-q"]
    pg.keyboard.press("Tab")
    assert pg.evaluate(foc) == [True, "cps-ck"]
    # a row moved to the top keeps the keyboard, on its other arrow
    pg.focus(f'.cps-row[data-id="{rows[1]}"] .cps-up')
    pg.keyboard.press("Enter")
    assert pg.evaluate("document.activeElement.closest('.cps-row')"
                       ".dataset.id") == rows[1]
    pg.keyboard.press("Enter")   # Down, back where it was
    assert pg.evaluate("[...document.querySelectorAll('.cps-row')]"
                       ".map(r=>r.dataset.id)") == rows
    pg.click(f'.cps-row[data-id="{rows[2]}"] .cps-ck')
    pg.click(f'.cps-row[data-id="{rows[5]}"] .cps-up')
    pg.click(f'.cps-row[data-id="{rows[5]}"] .cps-up')
    pg.click(f'.cps-row[data-id="{rows[-1]}"] .cps-up')
    want = pg.evaluate("[...document.querySelectorAll('.cps-row')].filter("
                       "r=>r.querySelector('.cps-ck').checked)"
                       ".map(r=>r.dataset.id)")
    # (row 5 moved up past rows 4 and 3; row 2 is left out)
    assert rows[2] not in want and want.index(rows[5]) == 2
    assert want[-2:] == [rows[-1], rows[-2]]
    pg.click(".cps-go")
    pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name"
                         "===" + json.dumps(COL + " — slides"))
    pg.wait_for_timeout(600)
    d = _deck(pg)
    assert d["col"]["name"] == COL
    # a title slide, then one slide per box, in the dialog's order
    assert _cis(d) == [None] + want
    assert pg.evaluate("document.querySelectorAll('#film-list .film-row')"
                       ".length") == len(want) + 1
    # the figures are drawn on their slides, from the kept copies
    k = None
    for i, s in enumerate(d["slides"]):
        if not any(a.get("k") == "cell" and a.get("part") == "auto"
                   for a in s.get("annots", [])):
            continue
        pg.evaluate(f"SemApp.deckGo({i})")
        pg.wait_for_timeout(300)
        if pg.evaluate("(()=>{const c=document.querySelector('#deck "
                       ".annot-layer .an-cell');return !!c&&!!c.querySelector"
                       "('img,svg,canvas,.plotly-embed')})()"):
            k = i
            break
    assert k is not None, "no slide drew its figure"
    # the corner says where it came from: an icon and a word on the slide
    # count's line, the corner one line (it took a second, and the strip
    # 28px of a laptop's height), the whole sentence its name
    assert pg.evaluate("[document.querySelector('#where-col').hidden,"
                       "document.querySelector('#where-col').textContent"
                       ".trim(),document.querySelector('#where-col')"
                       ".getAttribute('aria-label')]") == [
        False, "Collection", "Back to the collection “" + COL + "”"]
    assert pg.evaluate("(()=>{const w=document.querySelector('#deck-where');"
                       "const t=[...w.children].filter(k=>!k.hidden&&"
                       "k.offsetParent).map(k=>Math.round(k.getBoundingClient"
                       "Rect().top));return new Set(t).size})()") == 1
    # -- edit a slide: the figure's frame moved ------------------------------
    cell = pg.query_selector("#deck .annot-layer .an-cell")
    bb = cell.bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(200)
    for _ in range(8):
        pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    ki = d["slides"][k]["ci"]
    x0 = [a["x"] for a in d["slides"][k]["annots"] if a["k"] == "cell"][0]
    d2 = _deck(pg)
    x1 = [a["x"] for a in d2["slides"][k]["annots"] if a["k"] == "cell"][0]
    assert x1 > x0
    # -- Back to the collection ---------------------------------------------
    pg.evaluate("window.__stage=document.querySelector('#deck .annot-layer')")
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    assert pg.evaluate("SemApp.active") == "col::" + COL
    assert pg.evaluate("document.querySelector('#deck').hidden")
    # parked, not taken down: nothing of it is drawn, hit or reached
    assert pg.evaluate("document.querySelector('#deck').classList"
                       ".contains('parked')")
    assert pg.evaluate("document.elementFromPoint(innerWidth/2,innerHeight"
                       "/2).closest('#deck')") is None
    outside = []
    for _ in range(25):
        pg.keyboard.press("Tab")
        outside.append(pg.evaluate("!document.querySelector('#deck')"
                                   ".contains(document.activeElement)"))
    assert all(outside)
    # -- Open as slides: the deck in hand, its slide where you left it -----
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(600)
    assert pg.evaluate("SemApp.deckState()") == {"name": COL + " — slides",
                                                 "slide": k}
    # ...shown, not drawn again: the very slide that was on the stage
    assert pg.evaluate("window.__stage===document.querySelector('#deck "
                       ".annot-layer')&&window.__stage.isConnected")
    assert not pg.evaluate("document.querySelector('#deck').classList"
                           ".contains('parked')")
    # ...and its tab says so, as an open from the tab marks it. Back drew
    # the tabs with the editor down, and the quick way back must not leave
    # them stale until the first slide move
    assert pg.evaluate(TAB_ON, COL + " — slides") == [True, "true"]
    # and back and forth again, with nothing changed: what is drawn on
    # either side is not drawn again (the same strip rows, the same cards)
    pg.evaluate("[...document.querySelectorAll('#film-list .film-row')]"
                ".forEach(r=>r.__mark=1)")
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    pg.evaluate("[..." + COLTAB + ".querySelectorAll('.card')]"
                ".forEach(c=>c.__mark=1)")
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(600)
    assert pg.evaluate("[...document.querySelectorAll('#film-list .film-row"
                       "')].every(r=>r.__mark)")
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    assert pg.evaluate("[..." + COLTAB + ".querySelectorAll('.card')]"
                       ".every(c=>c.__mark)")
    # -- a note added in the collection, then Update -------------------------
    _add_note(pg, "# Added later\n\nA note added after the slides.")
    late = _model(pg)["items"][-1]["id"]
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#mi-colupd').click()")
    pg.wait_for_timeout(500)
    asked = pg.evaluate("[...document.querySelectorAll('#ask-rows "
                        ".ask-row-lab')].map(l=>l.textContent)")
    assert asked[0] == "Add 1 new slide"
    # the box left out is offered, never assumed
    assert "Add 1 left out before" in asked
    n0 = len(d2["slides"])
    pg.click("#ask-ok")
    pg.wait_for_timeout(800)
    d3 = _deck(pg)
    assert len(d3["slides"]) == n0 + 1
    # at its place in the collection's order: straight after the box that
    # comes before it there (the plain note, moved up in this deck)
    assert _cis(d3).index(late) == _cis(d3).index(rows[-1]) + 1
    assert rows[2] not in _cis(d3)
    # the edit is kept
    s3 = [s for s in d3["slides"] if s.get("ci") == ki][0]
    assert [a["x"] for a in s3["annots"] if a["k"] == "cell"][0] == x1
    # one Ctrl+Z takes the update back, Ctrl+Y brings it again
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert len(_deck(pg)["slides"]) == n0
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(500)
    assert len(_deck(pg)["slides"]) == n0 + 1
    # -- a reload keeps the links -------------------------------------------
    pg.wait_for_timeout(1200)    # the draft write is debounced
    pg.reload(wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_timeout(1200)
    pg.evaluate("n=>SemApp.deckOpen(n)", COL + " — slides")
    pg.wait_for_timeout(1200)
    d4 = _deck(pg)
    assert d4["col"]["name"] == COL and d4["col"].get("sig")
    assert _cis(d4) == _cis(d3)
    assert pg.evaluate("document.querySelector('#where-col').hidden") is False
    pg.click("#where-col")
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemApp.active") == "col::" + COL
    assert not pg.evaluate("[..." + COLTAB + ".querySelectorAll('.col-tools"
                           " .col-btn')].find(b=>/Open as slides/.test("
                           "b.textContent)).hidden")
    assert errs == [], errs
    ctx.close()


def test_a_deck_becomes_a_collection_linked_back(app):
    ctx, pg, errs = _page(app, 1280, 600)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.querySelector('#where-col').hidden")
    pg.evaluate("document.querySelector('#mi-tocol').click()")
    pg.wait_for_timeout(400)
    assert pg.input_value("#ask-in") == "talk — collection"
    pg.click("#ask-ok")
    pg.wait_for_timeout(700)
    d = _deck(pg)
    assert d["col"]["name"] == "talk — collection"
    assert all(s.get("ci") for s in d["slides"])
    m = _model(pg, "talk — collection")
    assert [i["k"] for i in m["items"]] == ["cell", "note"]
    assert m["items"][0]["title"] == "The blocking high"
    assert m["items"][0]["under"][0]["md"] == "Say the big thing first."
    assert m["items"][1]["md"] == ("# Why it matters\n\n- It stalls the "
                                   "westerlies\n- for days")
    # Ctrl+Z takes the link back off the deck
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert "col" not in _deck(pg)
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert _deck(pg)["col"]["name"] == "talk — collection"
    # back to it, as cards
    pg.click("#where-col")
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemApp.active") == "col::talk — collection"
    assert pg.evaluate(COLTAB + ".querySelectorAll('.card').length") >= 3
    # renamed, the deck's link follows
    pg.evaluate("SemCollect.open('talk — collection')")
    pg.wait_for_timeout(600)
    assert _col_btn(pg, "^Rename")
    pg.wait_for_timeout(300)
    pg.fill("#ask-in", "talk cards")
    pg.click("#ask-ok")
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemColSlides.decksOf('talk cards')") == ["talk"]
    # deleted (the library's own door), the deck keeps its slides,
    # unlinked, and says so
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(800)
    assert _deck(pg)["col"]["name"] == "talk cards"
    pg.evaluate("SemApp.deckHub()")
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('[title=\"Delete \u201ctalk cards"
                "\u201d for good\"]').click()")
    pg.wait_for_timeout(300)
    pg.click("#ask-ok")
    pg.wait_for_timeout(500)
    said = pg.evaluate("document.querySelector('#deck-toast').textContent")
    assert "keeps its slides, unlinked" in said, said
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    d2 = _deck(pg)
    assert "col" not in d2 and not any(s.get("ci") for s in d2["slides"])
    assert len(d2["slides"]) == 2
    assert pg.evaluate("document.querySelector('#where-col').hidden")
    assert errs == [], errs
    ctx.close()


def _make(pg, name=COL, untick=()):
    """Make as presentation from the head's door, through the dialog"""
    assert _col_btn(pg, "Make as presentation")
    pg.wait_for_timeout(600)
    for i in untick:
        pg.click(f".cps-row:nth-child({i + 1}) .cps-ck")
    pg.click(".cps-go")
    pg.wait_for_function("SemApp.deckState()&&/ — slides/.test("
                         "SemApp.deckState().name)&&!document.querySelector("
                         "'#deck').hidden")
    pg.wait_for_timeout(800)
    return pg.evaluate("SemApp.deckState().name")


def test_back_parks_the_editor_and_a_change_draws_it_again(app):
    """Back to the collection parks the editor (laid out, not drawn) and
    Open as slides shows it as it was -- unless something it shows changed
    while it was parked: then it is the editor's own resume, drawn again
    for the window and the theme it comes back to."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _add_note(pg, "# A note\n\nWith words.")
    made = _make(pg)
    pg.evaluate("SemApp.deckGo(2)")
    pg.wait_for_timeout(500)
    # the window changes while it is parked: drawn again, to the new width
    pg.evaluate("window.__stage=document.querySelector('#deck .annot-layer')")
    w0 = pg.evaluate("document.querySelector('#deck .annot-layer')"
                     ".getBoundingClientRect().width")
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    pg.set_viewport_size({"width": 1280, "height": 600})
    pg.wait_for_timeout(400)
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemApp.deckState()") == {"name": made, "slide": 2}
    assert not pg.evaluate("window.__stage===document.querySelector('#deck "
                           ".annot-layer')")
    w1 = pg.evaluate("document.querySelector('#deck .annot-layer')"
                     ".getBoundingClientRect().width")
    assert 0 < w1 < w0
    # ...and the theme: drawn again in the light one
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    pg.evaluate("window.__stage=document.querySelector('#deck .annot-layer')")
    pg.evaluate("SemTheme.applyScheme('light')")
    pg.wait_for_timeout(300)
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(800)
    assert not pg.evaluate("window.__stage===document.querySelector('#deck "
                           ".annot-layer')")
    # nothing changed: shown as it was, from the tab strip's door as well
    pg.evaluate("window.__stage=document.querySelector('#deck .annot-layer')")
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    pg.evaluate("n=>SemApp.deckChoose(n)", made)
    pg.wait_for_timeout(800)
    assert pg.evaluate("window.__stage===document.querySelector('#deck "
                       ".annot-layer')")
    assert pg.evaluate("SemApp.deckState()") == {"name": made, "slide": 2}
    # an edit after the way back is an ordinary edit, and Ctrl+Z takes it
    # back: the same editing session, the same history
    def title_x():
        s = _deck(pg)["slides"][2]
        return [a["x"] for a in s["annots"] if a.get("cr") == "title"][0]
    x0 = title_x()
    tb = pg.query_selector("#deck .annot-layer .an-text")
    bb = tb.bounding_box()
    pg.mouse.click(bb["x"] + 4, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(200)
    for _ in range(3):
        pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert title_x() > x0
    for _ in range(6):
        if title_x() == x0:
            break
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
    assert title_x() == x0
    assert errs == [], errs
    ctx.close()


# the decks' tabs marked current and on screen: the top strip's, or the
# side list's (one list, in one of two places)
TAB_MARKS = ("sel=>[...document.querySelectorAll(sel)].filter(t=>"
             "t.getClientRects().length&&t.classList.contains('current'))"
             ".map(t=>t.dataset.pres)")


def test_open_as_slides_marks_the_decks_tab(app):
    """After Back and Open as slides the tabs must mark the deck as the one
    on screen, not the collection, without waiting for a slide move. Back
    draws them with the editor down and the quick way back (cpsResume) never
    draws them again, so they are marked after the switch's first frame, as
    Make marks them, on top and at the side."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _add_note(pg, "# A note\n\nWith words.")
    made = _make(pg)
    pg.wait_for_timeout(600)
    for at, sel in (("top", ".top-tabstrip .top-pres-tab"),
                    ("side", "#tabstrip .ptab")):
        pg.evaluate("a=>SemApp.setFilesAt(a)", at)
        pg.wait_for_timeout(400)
        pg.click("#where-col")
        pg.wait_for_timeout(700)
        assert made not in pg.evaluate(TAB_MARKS, sel), at
        assert _col_btn(pg, "Open as slides")
        pg.wait_for_timeout(900)
        assert not pg.evaluate("document.querySelector('#deck').hidden")
        # no slide moved: the deck on screen is the one marked
        assert pg.evaluate("SemApp.deckState().name") == made
        assert made in pg.evaluate(TAB_MARKS, sel), at
    pg.evaluate("SemApp.setFilesAt('top')")
    assert errs == [], errs
    ctx.close()


# the page behind the editor: [inert, aria-hidden] of #docs
DOCS_INERT = ("(()=>{const e=document.querySelector('#docs');return e?"
              "[e.hasAttribute('inert'),e.getAttribute('aria-hidden')]"
              ":null})()")


def test_back_makes_the_page_live_a_frame_after_the_switch(app):
    """Back to the collection makes the page behind live again (un-inerting
    it restyles all of it) after the switch's first frame, at idle, and
    hands it the keyboard then. It always comes back live, and an editor
    shown again before then (Back and Open as slides in one go) keeps the
    page inert behind it."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _add_note(pg, "# A note\n\nWith words.")
    _make(pg)
    assert pg.evaluate(DOCS_INERT) == [True, "true"]
    for _ in range(2):
        pg.click("#where-col")
        pg.wait_for_timeout(700)
        assert pg.evaluate("document.querySelector('#deck').hidden")
        assert pg.evaluate(DOCS_INERT) == [False, None]
        # the keyboard is not left in the hidden editor
        assert pg.evaluate("!document.querySelector('#deck')"
                           ".contains(document.activeElement)")
        # and the page answers a click: the collection's own door
        assert _col_btn(pg, "Open as slides")
        pg.wait_for_timeout(700)
        assert pg.evaluate(DOCS_INERT) == [True, "true"]
    # Back, and straight back to the slides before the page was made live
    pg.evaluate("()=>{document.querySelector('#where-col').click();"
                "const el=" + COLTAB + ";[...el.querySelectorAll("
                "'.col-tools .col-btn')].find(b=>/Open as slides/.test("
                "b.textContent)).click();}")
    pg.wait_for_timeout(900)
    assert not pg.evaluate("document.querySelector('#deck').hidden")
    assert pg.evaluate(DOCS_INERT) == [True, "true"]
    assert errs == [], errs
    ctx.close()


def test_make_is_one_ctrl_z_and_the_door_waits(app):
    """Make as presentation is a step Ctrl+Z takes back, from the new deck
    as it was made: the deck goes, the collection is on screen, no other
    deck is opened in its place -- and the toast's Undo does the same."""
    ctx, pg, errs = _page(app, 1280, 600, "light")
    _collection(pg)
    tabs = ("[...document.querySelectorAll('[role=tab]')].filter(b=>"
            "b.offsetParent&&!b.closest('.rbn-tabs')).map(b=>b.textContent"
            ".trim())")
    tabs0 = pg.evaluate(tabs)
    made = _make(pg)
    assert pg.evaluate("SemColSlides.decksOf(" + json.dumps(COL) + ")") \
        == [made]
    assert not pg.evaluate("document.querySelector('#dc-undo').disabled")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.querySelector('#deck').hidden")
    assert pg.evaluate("SemApp.active") == "col::" + COL
    assert pg.evaluate("SemColSlides.decksOf(" + json.dumps(COL) + ")") == []
    assert "is deleted" in pg.evaluate(
        "document.querySelector('#doc-toast').textContent")
    assert _door_box(pg, "Open as slides") == [0, 0]
    # no other deck put on the tab strip in its place
    assert pg.evaluate(tabs) == tabs0
    # the toast's Undo: the same, and the editor holds the collection
    made = _make(pg)
    pg.evaluate("[...document.querySelectorAll('#deck-toast button')]"
                ".find(b=>/Undo/.test(b.textContent)).click()")
    pg.wait_for_timeout(900)
    assert pg.evaluate("SemApp.active") == "col::" + COL
    assert pg.evaluate("SemColSlides.decksOf(" + json.dumps(COL) + ")") == []
    assert pg.evaluate("SemApp.deckState()") is None or pg.evaluate(
        "SemColSlides.deck().kind") == "collection"
    assert errs == [], errs
    ctx.close()


def test_the_collection_reaches_the_project_file(app):
    """A collection edited while a deck is in hand (Back to the collection)
    and one made by Make as collection are written to junoview_project.json
    on their own -- the save of record -- and until they are, the readout
    does not say everything is saved and leaving the page asks."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _make(pg)
    # the new deck is written on its own a moment after it is made (the
    # fifth round): let that land, so the note below is the only thing
    # owed -- the deck's save would carry it too
    assert _until(pg, lambda: pg.evaluate(
        "document.querySelector('#deck-status').textContent").startswith(
        "autosaved to project"), 8000)
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    _add_note(pg, "# Added after Back\n\nIn the file too.")
    # owed: the readout says so, and names it
    owed = ("[document.querySelector('#deck-status').textContent,"
            "document.querySelector('#deck-status').title]")
    said = pg.evaluate(owed)
    assert "unsaved" in said[0]
    assert "“" + COL + "” has changes not yet in junoview_project.json" \
        in said[1]
    pg.wait_for_timeout(4000)
    mine = _in_file(app, COL)
    assert mine and mine[0].get("kind") == "collection"
    assert any("Added after Back" in (it.get("md") or "")
               for it in mine[0]["items"])
    # paid: the readout no longer names it, and the browser's copy has
    # gone as a saved deck's does; the collection reads from the file's
    assert "“" + COL + "” has changes" not in pg.evaluate(owed)[1]
    assert any("Added after Back" in (it.get("md") or "")
               for it in _model(pg)["items"])
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(600)
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    assert len(_model(pg)["items"]) == len(mine[0]["items"])
    # Make as collection: the new collection is in the file, not only here
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#mi-tocol').click()")
    pg.wait_for_timeout(400)
    pg.click("#ask-ok")
    pg.wait_for_timeout(4000)
    made = _in_file(app, "talk — collection")
    assert made and [i["k"] for i in made[0]["items"]] == ["cell", "note"]
    assert errs == [], errs
    ctx.close()


LEAVE_ASKS = ("(()=>{const e=new Event('beforeunload',{cancelable:true});"
              "window.dispatchEvent(e);return e.defaultPrevented})()")


@pytest.mark.parametrize("how", ["saved", "just made"])
def test_a_made_deck_reaches_the_project_file_on_its_own(app, how):
    """A deck made by Make as presentation with nothing else edited must
    reach junoview_project.json. A new deck is a change and is written soon:
    within 10 s the file holds the deck (linked, every slide) and the
    collection, the readout says saved and leaving the page does not ask.
    This covers a collection already in the file (opened from its tab in a
    fresh session) and one just made and opened at once. Ctrl+Z on the new
    deck takes it out of the file again."""
    ctx, pg, errs = _page(app)
    if how == "saved":
        _collection(pg, open_it=False)
        assert _until(pg, lambda: bool(_in_file(app, COL)), 8000)
        ctx.close()
        # a fresh session: nothing edited in it
        ctx, pg, errs = _page(app)
        pg.evaluate("n=>SemApp.deckChoose(n)", COL)
        pg.wait_for_function("SemApp.active==='col::'+" + json.dumps(COL)
                             + "&&!!" + COLTAB)
        pg.wait_for_timeout(600)
    else:
        assert not _in_file(app, COL)
        _collection(pg)   # opened 600 ms after New collection
        assert pg.evaluate("SemApp.active") == "col::" + COL
    items = len(_model(pg)["items"])
    t0 = time.time()
    made = _make(pg)

    def landed():
        d, c = _in_file(app, made), _in_file(app, COL)
        return bool(d and c) and pg.evaluate(
            "document.querySelector('#deck-status').textContent"
        ).startswith("autosaved to project")
    assert _until(pg, landed, 10000), (
        how, pg.evaluate("document.querySelector('#deck-status').title"),
        [p.get("name") for p in _file(app)["presentations"]])
    assert time.time() - t0 < 10.5
    d = _in_file(app, made)[0]
    assert d["col"]["name"] == COL
    # every box a slide (and the title slide before them)
    assert len([s for s in d["slides"] if s.get("ci")]) == items
    assert _in_file(app, COL)[0].get("kind") == "collection"
    assert "has changes" not in pg.evaluate(
        "document.querySelector('#deck-status').title")
    assert pg.evaluate(LEAVE_ASKS) is False
    if how == "just made":
        # undone, it leaves the file as well
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(900)
        assert pg.evaluate("SemApp.active") == "col::" + COL
        assert _until(pg, lambda: not _in_file(app, made), 6000)
        assert _in_file(app, COL)
    assert errs == [], errs
    ctx.close()


def test_the_update_dialog_fits_a_laptop(app):
    """Every row Update can ask -- new boxes, slides whose box left, words
    changed on both sides, boxes left out before, the order -- inside its
    box at 1280x600, and its title readable in the light theme."""
    ctx, pg, errs = _page(app, 1280, 600, "light")
    _collection(pg)
    _add_note(pg, "# Findings\n\nThe ridge persists.")
    _make(pg, untick=(1,))
    d = _deck(pg)
    m = _model(pg)
    note = m["items"][-1]["id"]
    # the note's words retyped on its slide...
    si = [i for i, s in enumerate(d["slides"]) if s.get("ci") == note][0]
    pg.evaluate("i=>SemApp.deckGo(i)", si)
    pg.wait_for_timeout(400)
    tb = pg.query_selector("#deck .annot-layer .an-text:not(.an-head)")
    bb = tb.bounding_box()
    pg.mouse.dblclick(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(300)
    pg.keyboard.press("End")
    pg.keyboard.type(" I add a caveat.")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    # ...and in the collection: that note changed, one box removed, a new
    # note, two boxes swapped
    pg.click("#where-col")
    pg.wait_for_timeout(600)
    pg.evaluate("""(()=>{const el=""" + COLTAB + """;
      const c=[...el.querySelectorAll('.card')].find(c=>/The ridge persists/
        .test(c.textContent));
      const b=[...c.querySelectorAll('.col-btn')].find(b=>/^Edit/
        .test(b.textContent.trim()));b&&b.click();})()""")
    pg.wait_for_timeout(400)
    if pg.query_selector(".coltab:not([hidden]) .col-edit textarea"):
        pg.fill(".coltab:not([hidden]) .col-edit textarea",
                "# Findings\n\nThe ridge persists for a week.")
        pg.evaluate("[..." + COLTAB + ".querySelectorAll('.col-edit "
                    ".col-btn')].find(b=>/Save/.test(b.textContent)).click()")
        pg.wait_for_timeout(500)
    pg.evaluate("""(()=>{const el=""" + COLTAB + """;
      const c=el.querySelectorAll('.card')[3];
      const b=[...c.querySelectorAll('.col-btn')].find(b=>/Remove/
        .test(b.textContent));b.click();})()""")
    pg.wait_for_timeout(500)
    _add_note(pg, "# Later\n\nA new one.")
    pg.evaluate("""(()=>{const el=""" + COLTAB + """;
      const c=el.querySelectorAll('.card')[5];
      const b=[...c.querySelectorAll('.col-btn')].find(b=>/^Up/
        .test(b.textContent.trim()));b&&b.click();})()""")
    pg.wait_for_timeout(500)
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#mi-colupd').click()")
    pg.wait_for_timeout(600)
    labs = pg.evaluate("[...document.querySelectorAll('#ask-rows "
                       ".ask-row-lab')].map(l=>l.textContent)")
    assert any(x.startswith("Add 1 new slide") for x in labs), labs
    assert any("whose box left" in x for x in labs), labs
    assert any("left out before" in x for x in labs), labs
    assert any("changed on both sides" in x for x in labs), labs
    # one line over the rows, the rest behind the title's "?"
    said = pg.evaluate("""(()=>{const q=document.querySelector('#ask-q');
      return [document.querySelector('#ask-what').textContent,
        !!q&&!q.hidden&&q.offsetParent!==null,
        (q&&q.getAttribute('data-q'))||'']})()""")
    assert said[0].endswith("Your edits stay."), said
    assert len(said[0].split()) <= 12, said
    assert said[1] and "Changed on both sides" in said[2], said
    fit = pg.evaluate("""(()=>{const box=document.querySelector('#ask-ok')
      .closest('.ask-box');const b=box.getBoundingClientRect();
      const out=[...box.querySelectorAll('select,input,button,label')]
        .filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect())
        .filter(r=>r.right>b.right+0.5||r.left<b.left-0.5
          ||r.bottom>innerHeight);
      const t=document.querySelector('#ask-t');
      return {out:out.length,ink:getComputedStyle(t).color,
        bottom:Math.round(b.bottom),vh:innerHeight}})()""")
    assert fit["out"] == 0, fit
    # the title's ink is the light theme's, not the dark one's near-white
    rgb = [int(x) for x in fit["ink"][fit["ink"].index("(") + 1:-1]
           .split(",")[:3]]
    assert sum(rgb) < 300, fit
    # Update: the words typed on the slide stay (they were asked about)
    pg.click("#ask-ok")
    pg.wait_for_timeout(800)
    d2 = _deck(pg)
    texts = [a.get("text", "") for s in d2["slides"] if s.get("ci") == note
             for a in s["annots"]]
    assert any("I add a caveat." in t for t in texts), texts
    assert errs == [], errs
    ctx.close()


# -- unsaved-state readout ------------------------------------

LEAVE_ASKS = ("(()=>{const e=new Event('beforeunload',{cancelable:true});"
              "window.dispatchEvent(e);return e.defaultPrevented})()")


def _until(pg, fn, ms=8000):
    """fn() true within ms (polled), else its last value"""
    v = fn()
    for _ in range(ms // 250):
        if v:
            return v
        pg.wait_for_timeout(250)
        v = fn()
    return v


def _talk_col(app):
    t = _in_file(app, "talk")
    return ((t[0].get("col") or {}).get("name") if t else "gone",
            [s.get("ci") for s in t[0]["slides"]] if t else [])


def test_a_closed_deck_follows_its_collection_with_no_draft(app):
    """A collection renamed or deleted while the deck made from it is closed
    must not write a browser draft of that deck, which the app counts as
    changes not yet in the project file and would leave the deck reading
    unsaved and leaving the page asking. The change goes where the deck lives
    (closedDeckEdit) and the rename's or delete's own write carries it. The
    collection just left is owed to the file for a moment and the readout
    says so until that write lands, so the readout is waited for and has to
    come to saved."""
    ctx, pg, errs = _page(app)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#mi-tocol').click()")
    pg.wait_for_timeout(400)
    pg.fill("#ask-in", "tc")
    pg.click("#ask-ok")
    pg.wait_for_timeout(700)
    # the deck saved to the project, linked
    pg.evaluate("document.querySelector('#dc-save').click()")
    assert _until(pg, lambda: _talk_col(app)[0] == "tc"), _talk_col(app)
    pg.wait_for_timeout(500)
    status = "document.querySelector('#deck-status').textContent"

    def settled():
        return "unsaved" not in pg.evaluate(status)

    assert "unsaved" not in pg.evaluate(status)
    # the collection on its own, the deck closed: renamed
    pg.click("#where-col")
    pg.wait_for_timeout(700)
    pg.evaluate("SemApp.deckChoose('tc')")
    pg.wait_for_timeout(900)
    assert pg.evaluate("SemDeckRename('tc','tc2')")
    assert _until(pg, lambda: _talk_col(app)[0] == "tc2"), _talk_col(app)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(1500)
    assert _deck(pg)["col"]["name"] == "tc2"
    assert _until(pg, settled), pg.evaluate(status)
    assert "draft" not in pg.evaluate(
        "document.querySelector('#deck-status').className")
    assert pg.evaluate(LEAVE_ASKS) is False
    # ...and deleted: the deck keeps its slides, unlinked, in the file and
    # here, and nothing reads as unsaved
    pg.evaluate("SemApp.deckChoose('tc2')")
    pg.wait_for_timeout(900)
    pg.evaluate("SemDeckDelete('tc2')")
    assert _until(pg, lambda: _talk_col(app) == (None, [None, None])), \
        _talk_col(app)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(1500)
    d = _deck(pg)
    assert "col" not in d and len(d["slides"]) == 2
    assert _until(pg, settled), pg.evaluate(status)
    assert pg.evaluate(LEAVE_ASKS) is False
    assert errs == [], errs
    ctx.close()


def test_open_as_slides_is_there_after_going_back(app):
    """After Make as presentation and then back to the collection, Open as
    slides must be on the collection's head (not only when its feed is drawn
    or shown again), since the deck exists. The way back is the corner's
    Collection chip."""
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _add_note(pg, "# A note\n\nWith words.")
    made = _make(pg)
    assert pg.evaluate("SemColSlides.decksOf(" + json.dumps(COL) + ")") \
        == [made]
    # Esc leaves the editor as it is
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(800)
    assert pg.evaluate("document.querySelector('#deck').classList"
                       ".contains('editing')")
    pg.click("#where-col")
    pg.wait_for_timeout(1000)
    assert pg.evaluate("document.querySelector('#deck').hidden")
    assert pg.evaluate("SemApp.active") == "col::" + COL
    w, h = _door_box(pg, "Open as slides")
    assert w > 0 and h > 0
    # and it opens the deck
    assert _col_btn(pg, "Open as slides")
    pg.wait_for_timeout(900)
    assert pg.evaluate("SemApp.deckState().name") == made
    assert errs == [], errs
    ctx.close()


def test_a_linked_decks_corner_has_room_for_its_chip(app):
    """A linked deck's count must not share its line with the Collection
    chip and be cut to an ellipsis at both laptop sizes. The count is not in
    the corner (View's Slide sorter shows it), so the chip stands there
    whole, and an unlinked deck's corner has neither."""
    ctx, pg, errs = _page(app)
    corner = """(()=>{const b=document.querySelector('#where-btn'),
      c=document.querySelector('#where-col');
      return {count:!b.hidden,cut:c.scrollWidth>c.clientWidth+1,
        chip:c.hidden?null:c.textContent.trim()}})()"""
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    assert pg.evaluate(corner) == {"count": False, "cut": False, "chip": None}
    # a deck made from a collection, of two-figure length
    _collection(pg)
    _make(pg)
    n = len(_deck(pg)["slides"])
    assert n >= 10
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    for size in ((1366, 657), (1280, 600)):
        pg.set_viewport_size({"width": size[0], "height": size[1]})
        pg.wait_for_timeout(700)
        got = pg.evaluate(corner)
        assert got == {"count": False, "cut": False,
                       "chip": "Collection"}, (size, got)
    assert errs == [], errs
    ctx.close()


# -- a project with a part ------------------------------------

LAB = {"name": "lab meeting", "slides": [
    {"layout": "blank",
     "annots": [{"k": "text", "x": 5, "y": 4, "w": 90, "h": 11,
                 "text": "What I have been working on", "style": "h1"}]},
    {"layout": "blank",
     "annots": [{"k": "text", "x": 5, "y": 4, "w": 90, "h": 11,
                 "text": "Next steps", "style": "h1"},
                {"k": "text", "x": 5, "y": 20, "w": 90, "h": 30,
                 "text": "Run the long ensemble"}]}]}


@pytest.fixture
def app_parts(browser, tmp_path):
    """the project with a second deck, to be a part of the talk"""
    fx = _project(tmp_path)
    path = tmp_path / _PROJECT_FILE
    d = json.loads(path.read_text("utf-8"))
    d["presentations"] = as_presentations(d["presentations"] + [LAB])
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    yield from _serve(browser, tmp_path, fx)


# the corner: each chip's box, the part's words' box, and the corner's own
CORNER3 = """(()=>{const q=s=>document.querySelector(s);
  const r=e=>{if(!e||e.hidden||!e.offsetParent)return null;
    const b=e.getBoundingClientRect();
    return [b.left,b.top,b.right,b.bottom].map(v=>Math.round(v*2)/2)};
  return {col:r(q('#where-col')),part:r(q('#where-part')),
    words:r(q('#where-part-t')),corner:r(q('#deck-where')),
    partText:q('#where-part-t').textContent}})()"""


def _apart(a, b):
    """two boxes that share no pixel"""
    return a[2] <= b[0] + 0.5 or b[2] <= a[0] + 0.5 or \
        a[3] <= b[1] + 0.5 or b[3] <= a[1] + 0.5


def _corner_reads(got):
    for k in ("col", "part"):
        assert got[k], (k, got)
    # neither drawn over the other, and both in the column
    assert _apart(got["col"], got["part"]), got
    for k in ("col", "part"):
        assert got[k][2] <= got["corner"][2] + 0.5, (k, got)
    # the part's words stay inside its chip
    assert got["words"][2] <= got["part"][2] + 0.5, got


def test_a_linked_decks_corner_with_a_parts_chip(app_parts):
    """A linked deck whose slide also shows a part's chip ("From ...", "Read
    only", "Linked in ...") must not run the part's words over the
    Collection chip on the 171px line of a laptop. There are two chips, apart
    and in the column, the name ellipsized inside its chip, at both laptop
    sizes, in a talk and in its part."""
    ctx, pg, errs = _page(app_parts, 1280, 600, "dark")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    # the lab meeting as a part of the talk (File > Parts..., Add)
    pg.evaluate("document.querySelector('#mi-parts').click()")
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#prt-add').click()")
    pg.wait_for_timeout(600)
    assert pg.evaluate("""(()=>{const b=[...document.querySelectorAll(
      '.prt-row')].find(b=>b.querySelector('.prt-row-name').textContent
      ==='lab meeting');if(!b)return false;b.click();return true})()""")
    # adding a live copy asks first; Escape here cancelled it, and the talk
    # had no part for the chip to name
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=10000)
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_timeout(600)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    n = len(pg.evaluate("SemColSlides.deck()")["slides"])
    pg.evaluate(f"SemApp.deckGo({n - 1})")
    pg.wait_for_timeout(400)
    assert pg.evaluate(CORNER3)["partText"] == "Read only"
    # the talk, made a collection: linked, with the part's chip as well
    pg.evaluate("document.querySelector('#mi-tocol').click()")
    pg.wait_for_timeout(600)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    assert pg.evaluate("SemColSlides.deck().col.name")
    pg.evaluate(f"SemApp.deckGo({n - 1})")
    pg.wait_for_timeout(400)
    for size in ((1280, 600), (1366, 657)):
        pg.set_viewport_size({"width": size[0], "height": size[1]})
        pg.wait_for_timeout(700)
        got = pg.evaluate(CORNER3)
        assert got["partText"] == "Read only", (size, got)
        _corner_reads(got)
    # ...and the part itself, which says what it is part of
    pg.set_viewport_size({"width": 1280, "height": 600})
    pg.evaluate("SemApp.deckChoose('lab meeting')")
    pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#mi-tocol').click()")
    pg.wait_for_timeout(600)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    for size in ((1280, 600), (1366, 657)):
        pg.set_viewport_size({"width": size[0], "height": size[1]})
        pg.wait_for_timeout(700)
        got = pg.evaluate(CORNER3)
        assert got["partText"] == "Linked in “talk”", (size, got)
        _corner_reads(got)
    # a linked deck with no part's chip keeps its one line
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(300)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(900)
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(400)
    got = pg.evaluate(CORNER3)
    assert got["part"] is None and got["col"], got
    assert not pg.evaluate("document.querySelector('#deck-where')"
                           ".classList.contains('has-part')")
    assert errs == [], errs
    ctx.close()


# the head's tool row as a person sees it: its doors' lines, how far it runs
# over, each door's visible words and icon, and the doors folded into More
HEAD_ROW = """(()=>{const el=document.querySelector(
 '.coltab:not([hidden]) .col-tools');if(!el)return null;
 const bs=[...el.children].filter(b=>b.getClientRects().length);
 return {rows:new Set(bs.map(b=>Math.round(b.getBoundingClientRect().top)))
   .size,over:el.scrollWidth-el.clientWidth,w:el.clientWidth,
  words:bs.map(b=>b.innerText.trim()),
  icons:bs.filter(b=>b.querySelector('svg.bic')).length,
  folded:[...el.children].filter(b=>!b.hidden&&b.classList.contains(
   'ct-fold')).map(b=>b.querySelector(':scope>span').textContent.trim()),
  docked:document.body.classList.contains('creating-docs'),
  side:!document.body.classList.contains('files-top')}})()"""


def _one_row(pg, where):
    got = pg.evaluate(HEAD_ROW)
    assert got, where
    assert got["rows"] == 1, (where, got)
    assert got["over"] <= 1, (where, got)
    # words and an icon on every door, never an icon alone
    assert all(got["words"]), (where, got)
    assert got["icons"] == len(got["words"]), (where, got)
    if got["folded"]:
        assert got["words"][-1] == "More", (where, got)
    else:
        assert "More" not in got["words"], (where, got)
    return got


@pytest.mark.parametrize("size,scheme", [
    ((1366, 657), "light"), ((1366, 657), "dark"),
    ((1280, 600), "light"), ((1280, 600), "dark")])
def test_the_heads_tool_row_is_one_row_in_every_layout(app, size, scheme):
    """A toolbar row never wraps. With a deck made, the head's six controls
    need 794px, and with the tabs at the side at 1366x657 the row has less,
    so Open as slides must not go to a second line. The row fits as the
    ribbons do: short words first (the least used first), then a More
    button, an icon and its word, whose menu holds the folded controls by
    their whole names. Tabs on top and at the side, light and dark, at both
    laptop sizes."""
    ctx, pg, errs = _page(app, *size, scheme=scheme)
    _collection(pg)
    seen = {"top": _one_row(pg, "top")}
    pg.evaluate("SemApp.setFilesAt('side')")
    pg.wait_for_timeout(700)
    seen["side"] = _one_row(pg, "side")
    assert seen["side"]["side"]
    _make(pg)
    pg.click("#where-col")
    pg.wait_for_timeout(700)
    seen["side linked"] = _one_row(pg, "side linked")
    # the Feed | Canvas pair first, then the eight buttons (Text and Shape
    # after Note)
    assert len(seen["side linked"]["words"]) == 9
    assert seen["side linked"]["words"][0] == "Feed\nCanvas"
    pg.evaluate("SemApp.setFilesAt('top')")
    pg.wait_for_timeout(700)
    seen["top linked"] = _one_row(pg, "top linked")
    assert not seen["top linked"]["docked"]
    # the row narrower than any laptop gives it (the tabs at the side, a
    # smaller window): the least used fold into More first, and Open as
    # slides stays out longest
    pg.evaluate("SemApp.setFilesAt('side')")
    pg.wait_for_timeout(700)
    pg.set_viewport_size({"width": 860, "height": size[1]})
    pg.wait_for_timeout(700)
    narrow = _one_row(pg, "narrow")
    # Add text and Add a shape share Add a note's rank and sit after it, so
    # they fold after Add a cell and before it
    rank = ["Rename", "Update from notebooks", "Add a cell", "Add a shape",
            "Add text", "Add a note", "Make as presentation", "Open as slides"]
    folded = narrow["folded"]
    assert folded and "Open as slides" not in folded, narrow
    assert sorted(folded, key=rank.index) == rank[:len(folded)], narrow
    # More's menu: the folded doors by their whole names; a row presses
    # the door itself
    pg.evaluate("document.querySelector('.coltab:not([hidden]) "
                ".col-tools .ct-more').click()")
    pg.wait_for_timeout(300)
    menu = pg.evaluate("[...document.querySelectorAll('.ct-menu "
                       ".col-menu-row')].map(r=>[r.innerText.trim(),"
                       "!!r.querySelector('svg.bic')])")
    assert menu == [[w, True] for w in narrow["folded"]], (menu, narrow)
    pg.evaluate("[...document.querySelectorAll('.ct-menu .col-menu-row')]"
                ".find(r=>/Rename/.test(r.textContent)).click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.querySelector('.ct-menu')")
    assert pg.evaluate("document.querySelector('#ask-in')&&document."
                       "querySelector('#ask-in').value") == COL
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    # a button added later fits the same way, with nothing of its own to
    # say about it
    pg.evaluate("""(()=>{const r=document.querySelector(
      '.coltab:not([hidden]) .col-tools');const b=document.createElement(
      'button');b.type='button';b.className='col-btn later';b.innerHTML=
      SemIcons.grid+'<span>Arrange the boxes</span>';r.insertBefore(b,
      r.querySelector('.ct-more'));})()""")
    pg.wait_for_timeout(300)
    later = _one_row(pg, "a door added later")
    assert len(later["folded"]) > len(narrow["folded"]), later
    # measured once per change, not per frame: nothing changing, nothing
    # runs; a new width is sums over the widths it keeps
    s0 = pg.evaluate("SemColSlides.rowFit().stats")
    pg.wait_for_timeout(600)
    assert pg.evaluate("SemColSlides.rowFit().stats") == s0
    pg.set_viewport_size({"width": size[0], "height": size[1]})
    pg.wait_for_timeout(700)
    s1 = pg.evaluate("SemColSlides.rowFit().stats")
    assert s1["measured"] == s0["measured"], (s0, s1)
    assert 1 <= s1["fits"] - s0["fits"] <= 4, (s0, s1)
    wide = _one_row(pg, "wide again")
    assert len(wide["folded"]) < len(later["folded"]), wide
    assert errs == [], errs
    ctx.close()


FOCUS = ("(()=>{const a=document.activeElement;return a?[a.className||"
         "a.tagName,(a.innerText||'').trim()]:null})()")


def test_the_collection_menus_move_by_the_arrows(app):
    """The fifth round's low finding: in More's menu ArrowDown left the
    keyboard on the first row and Escape dropped it on the page (Tab began
    again from the top); the Collect menu shares the code and did the same.
    Now the arrows move between the rows (round, Home and End to the
    ends, the page beneath not scrolled) and Escape gives the keyboard
    back to the door that opened the menu -- More, or Collect showing --
    from which Enter opens it again."""
    ctx, pg, errs = _page(app, 1280, 600, "dark")
    _collection(pg)
    # the Collect menu (colMenu): two rows now, the collection and New
    pg.evaluate("SemApp.activate(SemApp.order[0])")
    pg.wait_for_timeout(600)
    pg.focus("#ab-collect")
    pg.evaluate("SemCollect.showing(document.querySelector('#ab-collect'))")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('.col-menu "
                       ".col-menu-row')].map(r=>r.innerText.trim())")
    assert len(rows) == 2, rows
    assert pg.evaluate(FOCUS)[1] == rows[0]
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate(FOCUS)[1] == rows[1]
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate(FOCUS)[1] == rows[0]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.evaluate("!document.querySelector('.col-menu')")
    assert pg.evaluate("document.activeElement.id") == "ab-collect"
    # More's menu, the head's doors folded into it at a narrow window
    pg.evaluate("n=>SemCollect.open(n)", COL)
    pg.wait_for_timeout(700)
    _make(pg)
    pg.click("#where-col")
    pg.wait_for_timeout(700)
    # tabs at the side and a 760px window
    pg.evaluate("SemApp.setFilesAt('side')")
    pg.wait_for_timeout(700)
    pg.set_viewport_size({"width": 760, "height": 600})
    pg.wait_for_timeout(800)
    more = ".coltab:not([hidden]) .col-tools .ct-more"
    assert pg.evaluate("s=>{const b=document.querySelector(s);return !!b"
                       "&&!b.hidden&&b.getClientRects().length>0}", more)
    pg.evaluate("s=>document.querySelector(s).scrollIntoView("
                "{block:'center'})", more)
    pg.focus(more)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('.ct-menu "
                       ".col-menu-row:not(:disabled)')].map(r=>r.innerText"
                       ".trim())")
    assert len(rows) >= 3, rows
    scroller = ("(()=>{const c=" + COLTAB + ";let e=c;while(e&&e!==document"
                ".body){if(e.scrollHeight>e.clientHeight+1&&getComputedStyle"
                "(e).overflowY!=='visible')return e.scrollTop;e=e"
                ".parentElement}return document.scrollingElement.scrollTop})()")
    top0 = pg.evaluate(scroller)
    seen = [pg.evaluate(FOCUS)[1]]
    for key in ("ArrowDown", "ArrowDown", "ArrowUp", "End", "Home", "ArrowUp"):
        pg.keyboard.press(key)
        seen.append(pg.evaluate(FOCUS)[1])
    assert seen == [rows[0], rows[1], rows[2], rows[1], rows[-1], rows[0],
                    rows[-1]], (seen, rows)
    assert pg.evaluate(scroller) == top0
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.querySelector('.col-menu')")
    f = pg.evaluate(FOCUS)
    assert "ct-more" in f[0] and f[1] == "More", f
    # ...and that Escape was the menu's alone: the collection stays
    assert pg.evaluate("SemApp.active") == "col::" + COL
    # the keyboard is on More: Enter opens its menu again
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.querySelector('.ct-menu')")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert errs == [], errs
    ctx.close()
