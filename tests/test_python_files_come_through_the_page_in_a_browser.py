"""The page fetches Python's files for the runner, in a browser.

The runner's frame is sandboxed, so no service worker controls it and
nothing it fetched would be kept for offline use. Its worker asks the page
for every file under the pinned Pyodide address, and the page fetches it
(through its service worker, on the web build). Driven here with a small
stand-in Pyodide served at the pinned address: a Python box runs, its
output is what the stand-in made from the files it was given, and those
files are in the page's own network record, not only the frame's.

Opt in with JUNOVIEW_BROWSER_TESTS=1 (tests/pwshim stands in for
Playwright where it is not installed).
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview import assets
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_linked_label_clears_code_output_in_a_browser import browser  # noqa: F401

BASE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"
assert f"var CB_PY_BASE='{BASE}'" in assets.load("js/deck/53c-code-run.js")

#: a stand-in for Pyodide: loads its "asm" script by importScripts and
#: reads its lock file with fetch, as the real one does, and its run
#: says what it was given
FAKES = {
    "pyodide.js": ("text/javascript", """
self.loadPyodide=async function(o){
  importScripts(o.indexURL+'pyodide.asm.js');
  var lock=await (await fetch(o.indexURL+'pyodide-lock.json')).json();
  var run=function(src){return JSON.stringify([true,
    'stand-in python '+self.JV_ASM+' '+lock.v+'\\n',[]]);};
  return {setStdin:function(){},runPython:function(){},FS:{},
    loadPackagesFromImports:async function(){},
    globals:{get:function(n){
      if(n==='_jv_run') return run;
      if(n==='_jv_missing') return function(){return '[]';};
      return function(){};}}};
};"""),
    "pyodide.asm.js": ("text/javascript", "self.JV_ASM='asm-ok';"),
    "pyodide-lock.json": ("application/json", '{"v":"lock-ok"}'),
}

SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "code", "x": 10, "y": 20, "w": 40, "lang": "python", "run": 1,
     "text": "print(1)"}]}]


@pytest.fixture
def pg(browser, tmp_path):  # noqa: F811
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    cors = {"Access-Control-Allow-Origin": "*"}

    def cdn(rt):
        u = rt.request.url
        name = u[len(BASE):] if u.startswith(BASE) else ""
        if name in FAKES:
            kind, body = FAKES[name]
            rt.fulfill(status=200, body=body, content_type=kind,
                       headers=cors)
        else:
            rt.fulfill(status=404, body="", headers=cors)

    ctx.route("https://cdn.jsdelivr.net/**", cdn)
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-code-run")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def test_the_page_fetches_pythons_files_for_the_runner(pg):
    pg.evaluate("document.querySelector('.annot-layer .an-code-run').click()")
    pg.wait_for_function(
        "(document.querySelector('.annot-layer .an-code-out')||{})"
        ".textContent&&document.querySelector('.annot-layer .an-code-out')"
        ".textContent.includes('stand-in')", timeout=30000)
    out = pg.inner_text(".annot-layer .an-code-out")
    assert "stand-in python asm-ok lock-ok" in out
    got = pg.evaluate("""performance.getEntriesByType('resource')
      .map(e=>e.name).filter(n=>n.indexOf('/pyodide/')>=0)""")
    for name in FAKES:
        assert BASE + name in got, got
