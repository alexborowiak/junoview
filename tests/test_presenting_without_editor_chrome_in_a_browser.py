"""The show without the editor's chrome, code run in it, and a Code tab
that lines up, driven in Chromium against the real app server.

The side controls are not shown during a presentation and can be turned
off. The setting is "edit during presentation", plus "run during
presentation". When there is no output there is none. The code-runnable
selector is called "more".

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
code is JavaScript, so no Python has to be downloaded.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from decks_browser_helpers import ribbon_click
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_code_tab_in_a_browser import browser  # noqa: F401

SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 8, "y": 20, "w": 50, "lang": "javascript",
         "run": 1, "text": "let x = 1;"}]},
    {"layout": "blank", "sid": "s1", "annots": []}]


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    # a typical laptop window: about 1300 CSS px
    ctx = browser.new_context(viewport={"width": 1320, "height": 760})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    def boot():
        pg.goto(url, wait_until="load")
        pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
        pg.evaluate("SemApp.deckChoose('talk')")
        pg.wait_for_selector(".annot-layer .an-code")
        pg.wait_for_timeout(500)
    boot()
    try:
        yield {"pg": pg, "boot": boot}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _shown(pg, cid):
    return pg.evaluate(
        f"(e=>!!e&&e.getClientRects().length>0)"
        f"(document.getElementById('{cid}'))")


def _select(pg):
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)


def _present(pg):
    pg.keyboard.press("Escape")
    pg.evaluate("document.querySelector('#dc-play').click()")
    pg.wait_for_timeout(1000)


RUNS_SHOWN = ("[...document.querySelectorAll('.an-code-run')]"
              ".filter(e=>e.getClientRects().length).length")


def test_side_tabs_turn_off_and_never_show_in_the_show(app):
    pg = app["pg"]
    assert _shown(pg, "pane-tabs")
    pg.click("#rbn-tab-view")
    # in Window, how the editor is laid out: a button at 1320
    ribbon_click(pg, "#vw-panetabs")
    assert not _shown(pg, "pane-tabs")
    assert pg.evaluate("document.getElementById('vw-panetabs')"
                       ".getAttribute('aria-pressed')") == "false"
    # the browser keeps the choice
    app["boot"]()
    assert not _shown(pg, "pane-tabs")
    pg.click("#rbn-tab-view")
    ribbon_click(pg, "#vw-panetabs")
    assert _shown(pg, "pane-tabs")
    # ...and the show has neither the tabs nor the circles beside the slide
    _present(pg)
    assert not _shown(pg, "pane-tabs")
    assert not _shown(pg, "deck-next")
    assert not _shown(pg, "deck-prev")


def test_run_during_presentation_gives_code_its_run_button(app):
    pg = app["pg"]
    pg.click("#rbn-tab-code")
    for cid in ("cb-live", "cb-showrun"):
        assert _shown(pg, cid), cid
    words = pg.evaluate("[...document.querySelectorAll('.rbn-cb-opts "
                        "button')].map(b=>b.innerText.replace(/\\s+/g,' ')"
                        ".trim())")
    assert words == ["Edit during presentation",
                     "Run during presentation"], words
    # off, the show draws code as a picture of code
    _present(pg)
    assert pg.evaluate(RUNS_SHOWN) == 0
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(600)
    pg.click("#rbn-tab-code")
    pg.click("#cb-showrun")
    assert pg.evaluate("document.getElementById('cb-showrun')"
                       ".getAttribute('aria-pressed')") == "true"
    _present(pg)
    assert pg.evaluate(RUNS_SHOWN) == 1
    # Run alone: no typing in the box
    assert not pg.evaluate("!!document.querySelector('.an-code-live')")
    pg.evaluate("[...document.querySelectorAll('.an-code-run')].filter(e=>"
                "e.getClientRects().length)[0].click()")
    pg.wait_for_function("(()=>{const s=SemApp.deckState();return s&&"
                         "s.slide===0})()")
    pg.wait_for_timeout(2500)
    # it ran, printed nothing, and so shows nothing
    assert pg.evaluate("SemApp.deckState().slide") == 0
    assert pg.evaluate("[...document.querySelectorAll('.an-code-out')]"
                       ".filter(e=>e.getClientRects().length).length") == 0


def test_edit_turns_run_on_and_run_off_turns_edit_off(app):
    pg = app["pg"]
    pg.click("#rbn-tab-code")

    def pressed():
        return pg.evaluate("['cb-live','cb-showrun'].map(i=>document."
                           "getElementById(i).getAttribute('aria-pressed'))")
    pg.click("#cb-live")
    assert pressed() == ["true", "true"]
    pg.click("#cb-live")
    assert pressed() == ["false", "true"]
    pg.click("#cb-live")
    pg.click("#cb-showrun")
    assert pressed() == ["false", "false"]


def test_an_empty_run_shows_nothing_in_the_editor(app):
    pg = app["pg"]
    _select(pg)
    pg.click("#rbn-tab-code")
    pg.click("#cb-run")
    pg.wait_for_function(
        "(()=>{const a=SemApp.deckState&&document.querySelector("
        "'.annot-layer .an-code');return a&&!a.querySelector('.an-code-out"
        ".busy')})()", timeout=20000)
    pg.wait_for_timeout(1500)
    assert pg.evaluate("document.querySelector('.annot-layer .an-code')"
                       ".innerText").find("no output") < 0


def test_the_selected_codes_extras_fold_into_more(app):
    pg = app["pg"]
    _select(pg)
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(400)
    # Run stays on the row at a laptop's width
    assert _shown(pg, "cb-run") and _shown(pg, "cb-runclick")
    door = pg.evaluate("(b=>b&&b.innerText.replace(/\\s+/g,' ').trim())"
                       "(document.querySelector('.rbn-cb-more .rbn-foldbtn'))")
    if door is not None:   # folded at this width: one door, called More
        assert door == "More ▾", door
    # the pairs of Style share a width
    w = pg.evaluate("['cb-bgbtn','cb-bdbtn','cb-themeto','cb-btn',"
                    "'cb-btnout'].map(i=>Math.round(document.getElementById(i)"
                    ".getBoundingClientRect().width))")
    assert w[0] == w[1], w
    assert w[3] == w[4], w
    x = pg.evaluate("['cb-sizecell','cb-themeto'].map(i=>[Math.round(document"
                    ".getElementById(i).getBoundingClientRect().left),"
                    "Math.round(document.getElementById(i)"
                    ".getBoundingClientRect().width)])")
    assert x[0] == x[1], x
