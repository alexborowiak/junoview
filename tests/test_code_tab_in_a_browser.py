"""The Code tab and the output kept inside the box, driven in Chromium
against the real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
lines are pinned as text in tests/test_code_boxes.py and
tests/test_code_run.py. A JavaScript box is run, so no Python has to be
downloaded.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from decks_browser_helpers import ribbon_click
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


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


TABS = ("[...document.querySelectorAll('#rbn-tabs .rbn-tab')].filter(b=>"
        "!b.classList.contains('rbn-tab-off')&&b.getClientRects().length)"
        ".map(b=>b.dataset.tab+(b.getAttribute('aria-selected')==='true'"
        "?'*':''))")
BOX = ("(()=>{const e=document.querySelector('.annot-layer .an-code');"
       "const c=getComputedStyle(e),o=e.querySelector('.an-code-out');"
       "return {bd:c.borderTopColor,fs:parseFloat(c.fontSize),"
       "out:o?o.innerText:null}})()")


@pytest.fixture
def app(browser, tmp_path):
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 8, "y": 20, "w": 50, "lang": "javascript",
         "run": 1, "text": "console.log('hi', [1, 2]);\n6 * 7"}]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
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
        pg.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        pg.evaluate("SemApp.deckChoose('talk')")
        pg.wait_for_selector(".annot-layer .an-code")
        pg.wait_for_timeout(500)
    boot()
    try:
        yield {"pg": pg, "boot": boot, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _select(pg):
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)


def _shown(pg, cid):
    return pg.evaluate(
        f"document.getElementById('{cid}').getClientRects().length")


def _more(pg):
    """At narrow widths the selected code's Collapse, Clear and Runnable
    buttons fold into Code > More; open it if they did."""
    pg.evaluate("(b=>{if(b&&b.getAttribute('aria-expanded')!=='true')"
                "b.click()})(document.querySelector('.rbn-cb-more "
                ".rbn-foldbtn'))")
    pg.wait_for_timeout(300)


def test_the_code_tab_is_always_there_and_selected_code_fills_it(app):
    """The tab stands with Home and the rest; the selection adds the
    selected code's own controls, and leaving the selection takes you
    back."""
    pg = app["pg"]
    tabs = pg.evaluate(TABS)
    assert "code" in tabs and "home*" in tabs, tabs
    assert "style" not in tabs, tabs
    # Link stands before a selection (press it, then click two objects), so
    # the Object tab is in the strip with nothing selected, holding that
    # group alone
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#edit-tools .rbn-grp[data-tab="object"]')].filter(g=>!g.hidden)
      .map(g=>g.classList.contains('rbn-clones'))""") in ([], [True])
    _select(pg)
    assert "code*" in pg.evaluate(TABS)
    _more(pg)
    for cid in ("cb-run", "cb-langwrap", "cb-exe", "cb-fold",
                "cb-runall", "cb-clearall", "cb-themewrap"):
        assert _shown(pg, cid), cid
    # nothing to clear yet (greyed, not hidden, so the pairs beside it keep
    # their places)
    assert pg.evaluate("document.getElementById('cb-clear').disabled")
    pg.keyboard.press("Escape")
    # the selection carried you here, so deselecting takes you back, and
    # the tab stays on the strip
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    tabs = pg.evaluate(TABS)
    assert "home*" in tabs and "code" in tabs, tabs
    # with nothing selected, the presentation's code: Run all, Clear all
    # output and the switches -- and none of the selected code's
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(300)
    # and its Style, which is the next code box's when nothing is selected
    for cid in ("cb-runall", "cb-clearall", "cb-restart", "cb-share",
                "cb-data", "cb-btn", "cb-live", "cb-themewrap",
                "cb-langwrap", "cb-sizecell", "cb-bgbtn", "cb-bdbtn"):
        assert _shown(pg, cid), cid
    for cid in ("cb-run", "cb-clear", "cb-exe", "cb-fold", "cb-runclick"):
        assert not _shown(pg, cid), cid
    # the opacity is on the Style tab, not Object
    _select(pg)
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(300)
    assert _shown(pg, "fmt-opcell")
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(300)
    pg.select_option("#cb-deftheme", "monokai")
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "document.querySelector('.annot-layer .an-code').dataset.idx") == "0"
    assert pg.evaluate(
        "getComputedStyle(document.querySelector('.annot-layer .an-code'))"
        ".backgroundColor") == "rgb(39, 40, 34)"
    # a tab you click is yours: Code chosen, deselecting stays on it
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    assert "code*" in pg.evaluate(TABS)
    # the two tabs a selection brings stand apart: a rule before the first
    # that shows, and their names in another colour
    _select(pg)
    pg.click("#rbn-tab-object")
    pg.wait_for_timeout(300)
    look = pg.evaluate(
        "['rbn-tab-code','rbn-tab-style','rbn-tab-object'].map(id=>{"
        "const b=document.getElementById(id),p=getComputedStyle(b,'::before');"
        "return [p.content!=='none'&&p.content!=='normal'&&p.display!=='none',"
        "getComputedStyle(b).color]})")
    # (Object comes before Style, so the rule is before Object)
    assert [rule for rule, _ in look] == [False, False, True], look
    assert look[1][1] != look[0][1] and look[2][1] != look[0][1], look


def test_the_tab_sizes_and_borders_the_box(app):
    pg = app["pg"]
    _select(pg)
    pg.click("#rbn-tab-code")   # Code > Style
    pg.wait_for_timeout(300)
    fs0 = pg.evaluate(BOX)["fs"]
    pg.fill("#cb-size", "20")
    pg.evaluate("document.getElementById('cb-size')"
                ".dispatchEvent(new Event('change'))")
    pg.wait_for_timeout(300)
    assert pg.evaluate(BOX)["fs"] > fs0 * 1.5
    # Border opens the colour menu on its Border tab
    pg.click("#cb-bdbtn")
    pg.wait_for_timeout(300)
    pg.click("#fmt-fillcol-menu .sw-tok[data-c='@warm']")
    pg.wait_for_timeout(300)
    assert pg.evaluate(BOX)["bd"] == "rgb(255, 107, 87)"


def test_run_keeps_the_output_inside_the_box_and_in_the_file(app):
    pg = app["pg"]
    _select(pg)
    pg.click("#cb-run")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-code-out');"
        "return o&&o.innerText.indexOf('42')>=0})()", timeout=20000)
    assert pg.evaluate(BOX)["out"] == "hi [1, 2]\n42"
    assert not pg.evaluate("document.getElementById('cb-clear').disabled")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = json.loads((app["tmp"] / _PROJECT_FILE).read_text("utf-8"))
    code = [a for s in saved["presentations"][0]["slides"]
            for a in s.get("annots", []) if a.get("k") == "code"][0]
    assert code["out"] == {"ok": True, "t": "hi [1, 2]\n42\n"}
    # ...and a reload draws it again, without running anything
    app["boot"]()
    assert pg.evaluate(BOX)["out"] == "hi [1, 2]\n42"
    # Clear output takes it off, as one undo step
    _select(pg)
    _more(pg)
    pg.click("#cb-clear")
    pg.wait_for_timeout(300)
    assert pg.evaluate(BOX)["out"] is None
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert pg.evaluate(BOX)["out"] == "hi [1, 2]\n42"


# -- shared variables, Run all, Restart ---------------------------------

@pytest.fixture
def two_slides(browser, tmp_path):
    """Two slides of JavaScript boxes that depend on each other. The box
    listed second on slide 1 is drawn first, so Run all's reading order
    is what makes the chain work."""
    slides = [
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "code", "x": 8, "y": 50, "w": 40, "lang": "javascript",
             "run": 1, "text": "let m = n + 1;\nm"},
            {"k": "code", "x": 8, "y": 15, "w": 40, "lang": "javascript",
             "run": 1, "text": "const n = 20;"}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "code", "x": 8, "y": 15, "w": 40, "lang": "javascript",
             "run": 1, "text": "n * 2 + m - 21"}]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    try:
        yield pg
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


OUTS = ("[...document.querySelectorAll('.annot-layer .an-code')].map(e=>{"
        "const o=e.querySelector('.an-code-out');return o?o.innerText:null})")
IDLE = ("![...document.querySelectorAll('.annot-layer .an-code-out')]"
        ".some(o=>o.classList.contains('busy'))")


def _run_all(pg):
    _select(pg)
    pg.click("#cb-runall")
    pg.wait_for_timeout(300)
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(800)


def test_run_all_shares_variables_in_reading_order(two_slides):
    pg = two_slides
    _run_all(pg)
    # slide 1: m (drawn second) saw n (drawn first)
    assert pg.evaluate(OUTS) == ["21", None]   # printed nothing, shows nothing
    pg.keyboard.press("Escape")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    assert pg.evaluate(OUTS) == ["40"]
    # every output Run all wrote is one undo step
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert all(o is None for o in pg.evaluate(OUTS))


def test_restart_forgets_and_sharing_off_runs_each_on_its_own(two_slides):
    pg = two_slides
    _run_all(pg)
    pg.keyboard.press("Escape")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    _select(pg)
    pg.click("#cb-restart")
    pg.click("#cb-run")
    pg.wait_for_timeout(300)
    pg.wait_for_function(IDLE, timeout=20000)
    assert pg.evaluate(OUTS)[0].startswith("ReferenceError: n is not defined")
    # Share variables off: Run all stops at slide 1's second box
    assert pg.evaluate("document.getElementById('cb-share')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.click("#cb-share")
    assert pg.evaluate("document.getElementById('cb-share')"
                       ".getAttribute('aria-pressed')") == "false"
    pg.click("#cb-runall")
    pg.wait_for_timeout(300)
    pg.wait_for_function(
        "(document.getElementById('deck-toast')||{}).textContent"
        ".indexOf('stopped at an error on slide 1')>=0", timeout=20000)


def test_clear_all_output_clears_every_slide_as_one_step(two_slides):
    """With nothing selected, from the Code tab: every box on every slide is
    cleared, and Ctrl+Z puts every output back."""
    pg = two_slides
    _run_all(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(300)
    assert pg.evaluate(OUTS) == ["21", None]   # printed nothing, shows nothing
    pg.click("#cb-clearall")
    pg.wait_for_timeout(500)
    assert pg.evaluate(OUTS) == [None, None]
    assert "Cleared the output of 3 code boxes" in pg.evaluate(
        "(document.getElementById('deck-toast')||{}).textContent||''")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    assert pg.evaluate(OUTS) == [None]
    # still code that runs: Run down its side
    assert pg.evaluate("document.querySelectorAll('.annot-layer "
                       ".an-code-side').length") == 1
    # one Ctrl+Z puts every output back (it shows the slide it was made on)
    # and leaves the ribbon on the tab it was pressed from
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert "code*" in pg.evaluate(TABS)
    assert pg.evaluate(OUTS) == ["21", None]   # printed nothing, shows nothing
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    assert pg.evaluate(OUTS) == ["40"]
    # and nothing left to clear says so
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(500)
    pg.click("#cb-clearall")
    pg.wait_for_timeout(300)
    assert "No code output to clear" in pg.evaluate(
        "(document.getElementById('deck-toast')||{}).textContent||''")


FOLD = ("(()=>{const e=document.querySelector('.annot-layer .an-code');"
        "const f=e.querySelector('.an-code-src .an-code-more'),"
        "t=e.querySelector('.an-code-chev[data-ln]');"
        "return {face:e.querySelector('.an-code-pre').innerText,"
        "bar:f&&f.getClientRects().length?(f.title||f.dataset.tip):null,"
        "tag:f?f.tagName:null,btn:t?t.getAttribute('aria-label'):null,"
        "open:t?t.getAttribute('aria-expanded'):null,"
        "label:!!e.querySelector('.an-code-tab .an-code-foldbtn'),"
        "out:(e.querySelector('.an-code-out')||{}).innerText||null}})()")


def test_fold_shows_the_first_line_and_unfolds_from_the_box(app):
    """Code > Collapse code collapses the box to its first line with a count
    of the rest under it. The output stays, typing shows every line, and the
    count unfolds it. The state is kept in the file and shown in the show."""
    pg = app["pg"]
    _select(pg)
    pg.click("#cb-run")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-code-out');"
        "return o&&o.innerText.indexOf('42')>=0})()", timeout=20000)
    # (the words are collapse and expand; an arrow beside the code points
    # down while open, and there are no buttons on the label along the top)
    got = pg.evaluate(FOLD)
    # (in the column inside the box, the first line's arrow collapses the
    # whole code when it opens no block)
    assert got["btn"] == "Collapse the code to this line", got
    assert got["open"] == "true" and got["label"] is False, got
    _more(pg)
    pg.click("#cb-fold")
    pg.wait_for_timeout(400)
    got = pg.evaluate(FOLD)
    assert got["face"].strip() == "console.log('hi', [1, 2]);", got
    # a short ⋯ on the line, with what it hides in its tooltip
    assert got["bar"].startswith("1 line collapsed"), got
    assert got["btn"] == "Expand: show 1 line more", got
    assert got["open"] == "false" and got["out"] == "hi [1, 2]\n42", got
    assert pg.evaluate("document.getElementById('cb-fold')"
                       ".getAttribute('aria-pressed')") == "true"
    # typing shows every line, and leaving folds it again
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.dblclick(*b)
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.activeElement.value") \
        == "console.log('hi', [1, 2]);\n6 * 7"
    assert pg.evaluate(FOLD)["bar"] is None
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    assert pg.evaluate(FOLD)["bar"].startswith("1 line collapsed")
    # saved with the deck
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = json.loads((app["tmp"] / _PROJECT_FILE).read_text("utf-8"))
    code = [a for s in saved["presentations"][0]["slides"]
            for a in s.get("annots", []) if a.get("k") == "code"][0]
    assert code["fold"] == 1
    # in the show the ⋯ is there, and no arrows
    pg.keyboard.press("F5")
    pg.wait_for_timeout(1000)
    shown = pg.evaluate(
        "(()=>{const e=[...document.querySelectorAll('.an-code')].filter("
        "x=>x.getClientRects().length)[0];return [!!e.querySelector("
        "'.an-code-more'),!!e.querySelector('.an-code-chev')]})()")
    assert shown == [True, False], shown
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(800)
    # the ⋯ expands it, without selecting it first; Ctrl+Z collapses again
    pg.click(".annot-layer .an-code .an-code-src .an-code-more")
    pg.wait_for_timeout(400)
    got = pg.evaluate(FOLD)
    assert got["bar"] is None and "6 * 7" in got["face"], got
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert pg.evaluate(FOLD)["bar"].startswith("1 line collapsed")


# -- Run the code on a click, and Edit in Present ----------------------

def _show_slides(**box):
    return [
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "code", "x": 8, "y": 25, "w": 50, "lang": "javascript",
             "text": "console.log('hello');\n6 * 7",
             "out": {"ok": True, "t": "old output\n"}, **box}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": "Slide two"}]}]


@pytest.fixture
def show(browser, tmp_path):
    yield from _show(browser, tmp_path, _show_slides())


@pytest.fixture
def locked_show(browser, tmp_path):
    """a fully locked code box, in a deck with Edit in Present on"""
    yield from _show(browser, tmp_path, _show_slides(lock=1), cbLive=1)


def _show(browser, tmp_path, slides, **switches):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides,
                                             **switches}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    try:
        yield {"pg": pg, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


SHOWN = ("(()=>{const e=[...document.querySelectorAll('.an-code')].filter("
         "x=>x.getClientRects().length)[0];if(!e)return null;"
         "const o=e.querySelector('.an-code-out');"
         "return {out:o?o.innerText:null,live:e.classList.contains("
         "'an-code-live'),ta:!!e.querySelector('.an-code-ta')}})()")
SLIDE = "SemApp.deckState().slide"


def test_run_on_a_click_holds_the_output_until_its_click(show):
    pg = show["pg"]
    _select(pg)
    pg.click("#cb-runclick")
    assert pg.evaluate("document.getElementById('cb-runclick')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.keyboard.press("Escape")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(1000)
    # the old output is not shown before the click
    assert pg.evaluate(SHOWN)["out"] is None
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function(
        "(()=>{const o=[...document.querySelectorAll('.an-code-out')].find("
        "x=>x.getClientRects().length);return o&&o.innerText.indexOf('hello')"
        ">=0&&o.innerText.indexOf('42')>=0})()",
        timeout=20000)
    assert pg.evaluate(SLIDE) == 0
    # back before the click hides it again
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(500)
    assert pg.evaluate(SHOWN)["out"] is None


def test_edit_in_present_refuses_a_locked_box_and_says_so(locked_show):
    """A fully locked code box is not typed into in the show either, and
    with Edit in Present on, its name says so rather than inviting a
    click it then refuses (no tooltip: the audience would see it)."""
    pg = locked_show["pg"]
    pg.evaluate("document.querySelector('#dc-play').click()")
    pg.wait_for_timeout(1000)
    assert pg.evaluate(SHOWN)["live"]
    said = pg.evaluate("(()=>{const e=[...document.querySelectorAll("
                       "'.an-code')].filter(x=>x.getClientRects().length)[0];"
                       "return [e.getAttribute('aria-label'),e.title]})()")
    assert said == ["This code box is locked; Run still runs it", ""], said
    c = pg.evaluate(
        "(()=>{const e=[...document.querySelectorAll('.an-code .an-code-pre')]"
        ".filter(x=>x.getClientRects().length)[0];const r=e.getBoundingClientRect();"
        "return [r.x+r.width-20,r.y+r.height-8]})()")
    pg.mouse.click(*c)
    pg.wait_for_timeout(400)
    assert not pg.evaluate(SHOWN)["ta"]
    assert pg.evaluate("document.activeElement.className") != "an-code-ta"
    assert "This code box is locked" in pg.evaluate(
            "(document.getElementById('deck-toast')||{}).textContent||''")
    # the click was the box's: the show did not step
    assert pg.evaluate(SLIDE) == 0


def test_edit_in_present_types_runs_and_keeps_the_show(show):
    pg = show["pg"]
    _select(pg)
    # Presenting is the group that folds first when the ribbon is short
    ribbon_click(pg, "#cb-live")
    pg.keyboard.press("Escape")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(1000)
    assert pg.evaluate(SHOWN)["live"]
    c = pg.evaluate(
        "(()=>{const e=[...document.querySelectorAll('.an-code .an-code-pre')]"
        ".filter(x=>x.getClientRects().length)[0];const r=e.getBoundingClientRect();"
        "return [r.x+r.width-20,r.y+r.height-8]})()")
    pg.mouse.click(*c)
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.activeElement.className") == "an-code-ta"
    pg.keyboard.press("Control+End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("const t = [1, 2];")
    # the arrows and Space are the code's, not the show's
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Enter")
    pg.keyboard.type("t.map(v => v * 3)")
    assert pg.evaluate(SLIDE) == 0
    pg.keyboard.press("Shift+Enter")
    pg.wait_for_function(
        "(()=>{const o=[...document.querySelectorAll('.an-code-out')].find("
        r"x=>x.getClientRects().length);return o&&/\[3, 6\]/.test(o.innerText)})()",
        timeout=20000)
    # Ctrl+Enter leaves the box and the show goes on
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(SHOWN)["ta"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(500)
    assert pg.evaluate(SLIDE) == 1
