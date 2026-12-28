"""The Scripts pane and collapsed output, driven in Chromium against the
real app server. Opt-in like every Chromium check: set
``JUNOVIEW_BROWSER_TESTS=1``. JavaScript scripts and code run, so no
Python is downloaded. The text pins are in tests/test_scripts.py.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_code_tab_in_a_browser import _need_browser

HELPERS = ("function sq(x) {\n  return x * x;\n}\n"
           "console.log('helpers loaded');")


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
    slides = [
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "code", "x": 10, "y": 15, "w": 50, "lang": "javascript",
             "run": 1, "text": "sq(7)"}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": "Slide two"}]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{
            "name": "talk", "slides": slides,
            "scripts": [{"id": "sc1", "name": "helpers.js",
                         "text": HELPERS, "init": 1}]}]),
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


OUT = ("(()=>{const o=document.querySelector('.annot-layer .an-code-out');"
       "return o?o.innerText.trim():null})()")
TOAST = "(document.getElementById('deck-toast')||{}).textContent||''"
PANE = ("(()=>{const p=document.getElementById('scrpane');"
        "if(!p||p.hidden)return null;"
        "return {rows:[...p.querySelectorAll('.scr-row')].map(r=>["
        "r.querySelector('.scr-name span').textContent,"
        "r.querySelector('input').checked]),"
        "ed:(p.querySelector('.scr-ta')||{}).value,"
        "out:(p.querySelector('.scr-out-tx')||{}).textContent,"
        "full:p.classList.contains('scr-full')}})()")
IDLE = ("![...document.querySelectorAll('.an-code-out,.scr-out')]"
        ".some(o=>o.classList.contains('busy'))")


def _select_code(pg):
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)


def _saved(app):
    return json.loads((app["tmp"] / _PROJECT_FILE).read_text("utf-8"))[
        "presentations"][0]


def test_run_at_start_runs_before_the_first_code_and_after_restart(app):
    pg = app["pg"]
    _select_code(pg)
    pg.click("#cb-run")
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(300)
    # the box used what the script defined, without anyone running it
    assert pg.evaluate(OUT) == "49"
    # the pane says the script ran, and what it printed
    pg.click("#cb-scripts")
    pg.wait_for_timeout(300)
    got = pg.evaluate(PANE)
    assert got["rows"] == [["helpers.js", True]], got
    assert got["ed"] == HELPERS
    assert got["out"] == "helpers loaded", got
    # Restart forgets the variables -- and the script runs first again
    pg.click("#cb-restart")
    assert pg.evaluate(TOAST) == ("Variables cleared. Scripts marked Run at "
                                  "start will run again")
    pg.click("#cb-run")
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(300)
    assert pg.evaluate(OUT) == "49"
    # unticked, a Restart leaves the box without the function
    pg.click("#scrpane .scr-init input")
    pg.wait_for_timeout(300)
    assert pg.evaluate(PANE)["rows"] == [["helpers.js", False]]
    pg.click("#cb-restart")
    pg.click("#cb-run")
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(300)
    assert pg.evaluate(OUT).startswith("ReferenceError: sq is not defined")


def test_new_script_typed_run_and_saved_with_the_presentation(app):
    pg = app["pg"]
    pg.click("#rbn-tab-code")
    pg.wait_for_timeout(300)
    pg.click("#cb-scripts")
    pg.wait_for_timeout(300)
    pg.click("#scrpane .scr-bar button:first-child")   # New script
    pg.wait_for_timeout(300)
    got = pg.evaluate(PANE)
    assert [r[0] for r in got["rows"]] == ["helpers.js", "script.py"], got
    # rename it to JavaScript, then type in it
    pg.evaluate("[...document.querySelectorAll('#scrpane .scr-acts button')]"
                ".find(b=>b.textContent.trim()==='Rename').click()")
    pg.wait_for_selector("#ask-in")
    pg.fill("#ask-in", "tools")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert [r[0] for r in pg.evaluate(PANE)["rows"]] == ["helpers.js",
                                                         "tools.py"]
    pg.evaluate("[...document.querySelectorAll('#scrpane .scr-acts button')]"
                ".find(b=>b.textContent.trim()==='Rename').click()")
    pg.wait_for_selector("#ask-in")
    pg.fill("#ask-in", "tools.js")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    pg.click("#scrpane .scr-ta")
    pg.keyboard.type("const twice = (x) => x * 2;")
    pg.keyboard.press("Enter")
    pg.keyboard.type("console.log(twice(21))")
    # Shift+Enter runs it, and its output is in the pane
    pg.keyboard.press("Shift+Enter")
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(300)
    assert pg.evaluate(PANE)["out"] == "42"
    # full screen, and Escape back
    pg.evaluate("[...document.querySelectorAll('#scrpane .scr-acts button')]"
                ".find(b=>b.textContent.trim()==='Full screen').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(PANE)["full"]
    r = pg.evaluate("(()=>{const b=document.getElementById('scrpane')"
                    ".getBoundingClientRect();return [b.width,b.height]})()")
    assert r[0] > 1300 and r[1] > 700, r
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(PANE)["full"]
    # kept in the file, with what was typed
    pg.click("#scrpane .scr-name")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    scs = _saved(app)["scripts"]
    assert [s["name"] for s in scs] == ["helpers.js", "tools.js"]
    assert scs[1]["text"] == ("const twice = (x) => x * 2;\n"
                              "console.log(twice(21))")
    assert "out" not in scs[1]


def test_files_dropped_on_the_pane_become_scripts(app):
    pg = app["pg"]
    pg.click("#rbn-tab-code")
    pg.click("#cb-scripts")
    pg.wait_for_timeout(300)
    pg.evaluate(
        "(()=>{const dt=new DataTransfer();"
        "dt.items.add(new File(['x = 1\\n'],'more.py'));"
        "dt.items.add(new File(['a,b'],'data.csv'));"
        "dt.items.add(new File(['v <- 2'],'helpers.js'));"
        "const p=document.getElementById('scrpane');"
        "p.dispatchEvent(new DragEvent('dragover',{dataTransfer:dt,"
        "bubbles:true,cancelable:true}));"
        "p.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,"
        "bubbles:true,cancelable:true}));})()")
    pg.wait_for_timeout(600)
    rows = [r[0] for r in pg.evaluate(PANE)["rows"]]
    # a name already there is kept apart; a file that is not code is not
    assert rows == ["helpers.js", "more.py", "helpers (2).js"], rows
    assert "Not added: data.csv" in pg.evaluate(TOAST)
    # one undo takes the drop back
    pg.click("#scrpane .scr-name")
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert [r[0] for r in pg.evaluate(PANE)["rows"]] == ["helpers.js"]


def test_add_button_runs_the_script_in_the_editor_and_the_show(app):
    pg = app["pg"]
    pg.click("#rbn-tab-code")
    pg.click("#cb-scripts")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('#scrpane .scr-acts button')]"
                ".find(b=>b.textContent.trim()==='Add button').click()")
    pg.wait_for_timeout(400)
    btn = pg.evaluate(
        "(()=>{const e=document.querySelector('.annot-layer "
        ".an-text[data-link=script]');"
        "return e?{sc:e.getAttribute('data-script'),"
        "words:e.innerText}:null})()")
    assert btn and btn["sc"] == "sc1", btn
    assert btn["words"].startswith("Run helpers.js"), btn
    # Run beside it, in the editor
    pg.click(".annot-layer .scr-pin")
    pg.wait_for_function(
        f"({TOAST}).indexOf('Ran helpers.js')>=0", timeout=20000)
    assert "helpers loaded" in pg.evaluate(TOAST)
    # in the show, the button itself
    pg.keyboard.press("Escape")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(1000)
    assert not pg.evaluate("document.querySelectorAll('.scr-pin')"
                           ".length")
    pg.evaluate("document.querySelector('#deck-toast').textContent=''")
    pg.evaluate(
        "[...document.querySelectorAll('.an-text[data-link=script]')]"
        ".filter(x=>x.getClientRects().length)[0].click()")
    pg.wait_for_function(
        f"({TOAST}).indexOf('Ran helpers.js')>=0", timeout=20000)
    # the click ran the script and did not move the show on
    assert pg.evaluate("SemApp.deckState().slide") == 0


def test_collapse_output_and_expand_it_from_the_box(app):
    pg = app["pg"]
    _select_code(pg)
    pg.click("#cb-run")
    pg.wait_for_function(IDLE, timeout=20000)
    pg.wait_for_timeout(300)
    assert pg.evaluate(OUT) == "49"
    # folded into Code > More at this width; open it if so
    pg.evaluate("(b=>{if(b&&b.getAttribute('aria-expanded')!=='true')"
                "b.click()})(document.querySelector('.rbn-cb-more "
                ".rbn-foldbtn'))")
    pg.wait_for_timeout(300)
    pg.click("#cb-foldout")
    pg.wait_for_timeout(400)
    # a short ellipsis, with what it holds in its tooltip
    more = ("(()=>{const m=document.querySelector('.annot-layer .an-code-out "
            ".an-code-more');return m?(m.title||m.getAttribute('data-tip')):null})()")
    assert pg.evaluate(OUT) == ""
    assert pg.evaluate(more).startswith("Output collapsed: 1 line")
    assert pg.evaluate("document.getElementById('cb-foldout')"
                       ".getAttribute('aria-pressed')") == "true"
    # the output's arrow says Expand output; the ⋯ itself expands it
    assert pg.evaluate(
        "document.querySelector('.annot-layer .an-code-chev-out')"
        ".getAttribute('aria-label')") == "Expand output"
    pg.click(".annot-layer .an-code-out .an-code-more")
    pg.wait_for_timeout(400)
    assert pg.evaluate(OUT) == "49"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert pg.evaluate(more).startswith("Output collapsed: 1 line")
