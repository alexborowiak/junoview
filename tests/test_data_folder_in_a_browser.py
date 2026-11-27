"""A data folder for Python code, driven in Chromium against the real app
server, with the real Pyodide.

Code > Data folder links a folder on this computer; Python code reads its
files, re-read before every run, and the presentation keeps only the
folder's name and an id. The browser's folder picker is a native dialog
nothing can click, so the page's showDirectoryPicker is a stand-in that
answers a folder held in memory (a FileSystemDirectoryHandle's shape, the
calls the page makes), and its files can be changed between runs as a file
saved over on disk would be. The other path, a folder's files picked in a
browser that cannot keep a link (Firefox, Safari), is driven the same way
through its <input webkitdirectory>.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. It
downloads Pyodide from its CDN (skipped when that cannot be reached).
The lines are pinned as text in tests/test_code_run.py.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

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


# a folder in memory, as showDirectoryPicker would answer one: window.__dir
# holds its files ({path: text}); __dirAsked counts the pickers opened
PICKER = r"""
try{localStorage.setItem('plotline-tour','1');
localStorage.setItem('plotline-tour-editor','1');}catch(e){}
window.__dir={'sales.csv':'region,total\nnorth,3\nsouth,4\n',
  'notes/readme.txt':'hello from the folder',
  '.git/HEAD':'ref: refs/heads/main'};
window.__dirMod={};window.__dirAsked=0;
function __entry(name,pre){
  var full=pre+name;
  if(Object.prototype.hasOwnProperty.call(window.__dir,full))
    return {kind:'file',name:name,getFile:async function(){
      return new File([window.__dir[full]],name,
        {lastModified:window.__dirMod[full]||1000});}};
  return __dirHandle(name,full+'/');
}
function __dirHandle(name,pre){
  return {kind:'directory',name:name,
    queryPermission:async function(){return 'granted';},
    requestPermission:async function(){return 'granted';},
    values:async function*(){
      var seen={};
      for(var k of Object.keys(window.__dir)){
        if(k.indexOf(pre)!==0) continue;
        var n=k.slice(pre.length).split('/')[0];
        if(seen[n]) continue;
        seen[n]=1;yield __entry(n,pre);
      }
    }};
}
window.__handle=__dirHandle('sales','');
window.showDirectoryPicker=async function(){
  window.__dirAsked++;return window.__handle;};
"""

# the same folder through <input webkitdirectory>, the door for a browser
# without showDirectoryPicker
NO_PICKER = PICKER + r"""
delete window.showDirectoryPicker;
HTMLInputElement.prototype.click=function(){
  if(!this.hasAttribute('webkitdirectory')) return;
  var fs=Object.keys(window.__dir).map(function(k){
    var f=new File([window.__dir[k]],k.split('/').pop(),{lastModified:1000});
    Object.defineProperty(f,'webkitRelativePath',{value:'sales/'+k});
    return f;});
  Object.defineProperty(this,'files',{value:fs,configurable:true});
  window.__dirAsked++;
  this.dispatchEvent(new Event('change'));
};
"""

CODE = ("import csv, os\n"
        "rows = list(csv.DictReader(open('sales.csv')))\n"
        "print(os.getcwd(), sum(int(r['total']) for r in rows))\n"
        "print(open('notes/readme.txt').read())\n"
        "print(os.path.exists('.git'))")


def _serve(browser, tmp_path, init):
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 8, "y": 15, "w": 60, "lang": "python",
         "run": 1, "text": CODE}]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script(init)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    return srv, ctx, pg, errs


@pytest.fixture
def app(browser, tmp_path):
    srv, ctx, pg, errs = _serve(browser, tmp_path, PICKER)
    try:
        yield {"pg": pg, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def app_no_picker(browser, tmp_path):
    srv, ctx, pg, errs = _serve(browser, tmp_path, NO_PICKER)
    try:
        yield {"pg": pg, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


OUT = ("(()=>{const o=document.querySelector('.annot-layer .an-code-out');"
       "return o?o.innerText:null})()")
IDLE = ("(()=>{const o=document.querySelector('.annot-layer .an-code-out');"
        "return !!o&&!o.classList.contains('busy')})()")


def _select(pg):
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)


def _run(pg) -> str:
    pg.click("#cb-run")
    pg.wait_for_timeout(300)
    pg.wait_for_function(IDLE, timeout=150000)
    out = pg.evaluate(OUT)
    if "did not start" in out or "could not load" in out:
        pytest.skip("Pyodide could not be downloaded here: " + out)
    return out


def test_python_reads_the_linked_folder_as_it_is_on_disk(app):
    pg = app["pg"]
    _select(pg)
    # the door is on the Code tab, for Python code that runs
    assert pg.evaluate(
        "document.getElementById('cb-data').getClientRects().length")
    assert pg.get_attribute("#cb-data", "aria-pressed") == "false"
    pg.click("#cb-data")
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.__dirAsked") == 1
    assert pg.get_attribute("#cb-data", "aria-pressed") == "true"
    assert "sales" in pg.get_attribute("#cb-data", "title")
    # the working directory is the folder; hidden clutter is not read
    assert _run(pg) == "/data 7\nhello from the folder\nFalse"
    # a file saved over on disk is the new one on the next run, and a
    # file gone from disk is gone from Python's copy
    pg.evaluate("window.__dir['sales.csv']='region,total\\nnorth,30\\n';"
                "window.__dirMod['sales.csv']=2000;"
                "delete window.__dir['notes/readme.txt']")
    out = _run(pg)
    assert out.startswith("/data 30\n") and "FileNotFoundError" in out
    # the presentation keeps the folder's name and id, never its files
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = (app["tmp"] / _PROJECT_FILE).read_text("utf-8")
    p = json.loads(saved)["presentations"][0]
    assert p["cbDir"]["name"] == "sales"
    assert p["cbDir"]["id"].startswith("dir:")
    assert "north,30" not in saved and "region,total" not in saved
    # Unlink, from the folder's own pop-up: the copy goes with it
    _select(pg)
    pg.click("#cb-data")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    assert "sales" in pg.inner_text("#ask-what")
    pg.click("#ask-alt")
    pg.wait_for_timeout(300)
    assert pg.get_attribute("#cb-data", "aria-pressed") == "false"
    out = _run(pg)
    assert "FileNotFoundError" in out and "/data" not in out
    # ...and undo links it again (past the run's output, its own step)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    _select(pg)
    assert pg.get_attribute("#cb-data", "aria-pressed") == "true"
    assert _run(pg).startswith("/data 30\n")


def test_a_folder_not_linked_here_is_named_in_the_output(app):
    """Another computer: the presentation names a folder this browser has
    no link to. The code still runs, and the output says how to link it."""
    pg = app["pg"]
    _select(pg)
    pg.click("#cb-data")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    # the stand-in handle cannot be stored (it is not a real one), so
    # after the reload there is no link -- as on another computer
    _select(pg)
    assert pg.get_attribute("#cb-data", "aria-pressed") == "true"
    out = _run(pg)
    assert out.startswith("This presentation reads files from a folder "
                          "called “sales”, which is not linked on "
                          "this computer: Code > Data folder links it.")
    assert "FileNotFoundError" in out
    # the door offers to link it
    pg.click("#cb-data")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    assert "not linked on this computer" in pg.inner_text("#ask-what")
    assert "Link the folder" in pg.inner_text("#ask-ok")
    pg.click("#ask-ok")
    pg.wait_for_timeout(300)
    assert _run(pg) == "/data 7\nhello from the folder\nFalse"


def test_a_browser_without_folder_links_reads_the_picked_files(app_no_picker):
    pg = app_no_picker["pg"]
    _select(pg)
    pg.click("#cb-data")
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.__dirAsked") == 1
    assert pg.get_attribute("#cb-data", "aria-pressed") == "true"
    assert _run(pg) == "/data 7\nhello from the folder\nFalse"
