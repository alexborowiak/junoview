"""Home's Open/Import button, driven in a real Chromium against a web build.

The page's showDirectoryPicker is replaced by a stand-in that answers a
folder held in memory (a deck, a PowerPoint file and a text file), because
the native picker cannot be clicked. A browser with no folder picker
(Firefox, Safari) is driven through its <input>. Home has no tagline in the
top right corner, and the version is shown there.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1`` (through tests/pwshim where
Playwright is not installed). The CDNs are blocked, so no network is needed.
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

DECK = json.dumps({"presentations": [{"name": "Seminar", "slides": [
    {"layout": "blank", "annots": [
        {"k": "text", "x": 6, "y": 5, "w": 80, "text": "seminar one"}]},
    {"layout": "blank", "annots": [
        {"k": "text", "x": 6, "y": 5, "w": 80, "text": "seminar two"}]}]}]})


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("t763") / "site"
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


# a folder "talks" in memory, as showDirectoryPicker would answer one;
# __pickAsked counts the pickers opened, __pickAbort makes the next one
# a cancel
PICKER = r"""
try{localStorage.setItem('plotline-tour','1');
  localStorage.setItem('plotline-tour-editor','1');}catch(e){}
window.__pickAsked=0;window.__pickAbort=false;
window.__files=[['Seminar.junoview',__DECK__,'application/json',2000],
  ['Old talk.pptx','not really a pptx','application/octet-stream',1000],
  ['notes.txt','not a presentation','text/plain',3000]];
window.showDirectoryPicker=async function(){
  window.__pickAsked++;
  if(window.__pickAbort){window.__pickAbort=false;
    throw new DOMException('The user aborted a request.','AbortError');}
  return {kind:'directory',name:'talks',
    queryPermission:async function(){return 'granted';},
    requestPermission:async function(){return 'granted';},
    values:async function*(){
      for(var f of window.__files){
        let n=f[0],t=f[1],ty=f[2],at=f[3];
        yield {kind:'file',name:n,getFile:async function(){
          return new File([t],n,{type:ty,lastModified:at});}};
      }
    }};
};
""".replace("__DECK__", json.dumps(DECK))

NO_PICKER = r"""
try{localStorage.setItem('plotline-tour','1');
  localStorage.setItem('plotline-tour-editor','1');}catch(e){}
try{delete window.showDirectoryPicker;
  window.showDirectoryPicker=undefined;}catch(e){}
"""

# the dialog as the folder view draws it
_HUB = """() => {
  const h=document.getElementById('presentation-hub'),
    shown=e=>!!e&&getComputedStyle(e).display!=='none'
      &&!!e.getClientRects().length;
  return {open:!h.hidden, folder:h.classList.contains('is-folder'),
    title:document.getElementById('presentation-hub-title').textContent,
    head:document.getElementById('presentation-hub-dirhead').textContent,
    rows:[...document.querySelectorAll('#presentation-hub-dir'
      +' .presentation-hub-row')].map(r=>[
        r.querySelector('.presentation-hub-row-name').textContent,
        (r.querySelector('.presentation-hub-row-kind')||{}).textContent||'']),
    recent:shown(document.getElementById('presentation-hub-recent')),
    all:shown(document.querySelector('.presentation-hub-lib')),
    nb:shown(document.getElementById('presentation-hub-nb')),
    slides:document.querySelectorAll('#presentation-hub-pv .pv-slide').length,
    pvName:(document.querySelector('#presentation-hub-pv .pv-name')||{})
      .textContent||'',
    pvNote:(document.querySelector('#presentation-hub-pv .pv-note')||{})
      .textContent||'',
    pvBtn:((document.querySelector('#presentation-hub-pv .pv-open')||{})
      .textContent||'').trim(),
    focus:(document.activeElement.querySelector
      &&(document.activeElement.querySelector('.presentation-hub-row-name')
        ||{}).textContent)||''};}"""


def _page(chromium, site, init):
    ctx = chromium.new_context(viewport={"width": 1366, "height": 760})
    ctx.add_init_script(init)
    for pat in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**"):
        ctx.route(pat, lambda r: r.abort())
    pg = ctx.new_page()
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(site, wait_until="load")
    # Home's Presentations side
    pg.evaluate("(()=>{if(document.getElementById('wj-pres').hidden)"
                "document.getElementById('welcome-side-pres').click();})()")
    pg.wait_for_selector("#welcome-import", state="visible")
    pg.wait_for_timeout(300)
    return ctx, pg, errs


def test_the_first_screen_and_the_open_import_door(chromium, site):
    ctx, pg, errs = _page(chromium, site, PICKER)
    try:
        top = pg.evaluate("""() => {
          const v=document.querySelector('.lp-ver .welcome-ver')
            .getBoundingClientRect(),
            l=document.querySelector('.welcome-links').getBoundingClientRect(),
            w=document.getElementById('welcome').getBoundingClientRect();
          return {tag:!!document.querySelector('.lp-tag'),
            sub:!!document.querySelector('.lp-sub'),
            right:w.right-v.right, top:v.top-w.top,
            under:l.top-v.bottom, edge:Math.abs(v.right-l.right),
            door:document.getElementById('welcome-import').textContent.trim(),
            side:document.getElementById('wj-pres').textContent}}""")
        # no tagline, and no line under the wordmark: Home's introduction
        # writes it
        assert not top["tag"]
        assert not top["sub"]
        # the version is in the window's top right corner, the links just
        # under it, their right edges in line
        assert 0 <= top["right"] <= 30 and top["top"] < 60, top
        assert 0 <= top["under"] <= 20 and top["edge"] <= 2, top
        assert top["door"] == "Open/Import"
        assert "All presentations" not in top["side"]

        # a cancelled picker leaves Home as it was
        pg.evaluate("window.__pickAbort=true")
        pg.click("#welcome-import")
        pg.wait_for_function("window.__pickAsked===1")
        pg.wait_for_timeout(600)
        assert pg.evaluate("document.getElementById('presentation-hub')"
                           ".hidden")

        # the folder picker, then the dialog as the folder alone
        pg.click("#welcome-import")
        pg.wait_for_function("!document.getElementById('presentation-hub')"
                             ".hidden&&document.querySelectorAll("
                             "'#presentation-hub-pv .pv-slide').length===2",
                             timeout=20000)
        pg.wait_for_timeout(300)
        hub = pg.evaluate(_HUB)
        assert hub["folder"] and hub["title"] == "Open/Import"
        assert hub["head"] == "In talks"
        # the deck and the PowerPoint file, newest first; not the .txt
        assert hub["rows"] == [["Seminar", ""], ["Old talk", "PowerPoint"]]
        # Recent and All are Home's already; the notebook door is not a
        # presentation's
        assert not hub["recent"] and not hub["all"] and not hub["nb"]
        # the first file is previewed and has the keyboard
        assert hub["pvName"] == "Seminar" and hub["slides"] == 2
        assert hub["pvBtn"] == "Open" and hub["focus"] == "Seminar"

        # a PowerPoint file says what it is, and its button imports
        pg.hover("#presentation-hub-dir .presentation-hub-row:nth-child(2)")
        pg.wait_for_function("(document.querySelector('#presentation-hub-pv"
                             " .pv-name')||{}).textContent==='Old talk'")
        hub = pg.evaluate(_HUB)
        assert hub["slides"] == 0 and hub["pvBtn"] == "Import"
        assert hub["pvNote"].startswith("A PowerPoint file. Import makes a "
                                        "new presentation"), hub["pvNote"]
        # ...and a click on it goes to the .pptx importer with the file
        pg.evaluate("""() => {window.semPy=window.semPy||{};
          window.semPy.importPptx=function(n){window.__pptx=n;return null;};}""")
        pg.click("#presentation-hub-dir .presentation-hub-row:nth-child(2)")
        pg.wait_for_function("window.__pptx==='Old talk.pptx'",
                             timeout=20000)
        assert pg.evaluate("document.getElementById('presentation-hub')"
                           ".hidden")

        # closed, the dialog is the library again for its other doors
        pg.evaluate("SemApp.deckHub()")
        pg.wait_for_timeout(300)
        hub = pg.evaluate(_HUB)
        assert hub["open"] and not hub["folder"]
        # every file in it is in Recent, so there is no second list of them
        assert hub["recent"] and not hub["all"]
        assert hub["title"] == "Open a file"
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        # a deck in the folder opens
        pg.click("#welcome-import")
        pg.wait_for_function("!document.getElementById('presentation-hub')"
                             ".hidden", timeout=20000)
        pg.wait_for_timeout(300)
        pg.click("#presentation-hub-dir .presentation-hub-row:nth-child(1)")
        pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name"
                             "==='Seminar'", timeout=20000)
        assert pg.evaluate("window.__pickAsked") == 3
        assert errs == []
    finally:
        ctx.close()


def test_with_no_folder_picker_one_file_picker_takes_either(
        chromium, site, tmp_path):
    f = tmp_path / "Lecture.junoview"
    f.write_text(json.dumps({"presentations": [{"name": "Lecture",
                 "slides": [{"layout": "blank", "annots": []}]}]}),
                 encoding="utf-8")
    ctx, pg, errs = _page(chromium, site, NO_PICKER)
    try:
        accept = pg.evaluate("document.getElementById('openimportfile')"
                             ".accept")
        assert ".junoview" in accept and ".pptx" in accept
        with pg.expect_file_chooser() as fc:
            pg.click("#welcome-import")
        fc.value.set_files(str(f))
        pg.wait_for_function("SemApp.deckState&&SemApp.deckState()"
                             "&&SemApp.deckState().name==='Lecture'",
                             timeout=30000)
        assert errs == []
    finally:
        ctx.close()


# A default folder remembered by Save. A real folder handle cannot be put
# into IndexedDB by a test, so the one read Home makes (a versionless open of
# 'junoview', the 'handles' store, 'deckdir:<scope>') is answered here. Every
# other open (the editor's, at version 2) reaches the real database.
KEPT = r"""
window.__keptPerm='granted';
window.__kept={kind:'directory',name:'kept',
  queryPermission:async function(){return window.__keptPerm;},
  requestPermission:async function(){return window.__keptPerm;},
  values:async function*(){
    for(var f of window.__files){
      let n=f[0],t=f[1],ty=f[2],at=f[3];
      yield {kind:'file',name:n,getFile:async function(){
        return new File([t],n,{type:ty,lastModified:at});}};
    }
  }};
(function(){
  var real=window.indexedDB;
  var fake={open:function(n,v){
      if(n!=='junoview'||v!==undefined) return real.open(n,v);
      var req={};
      setTimeout(function(){
        req.result={objectStoreNames:{contains:function(){return true;}},
          close:function(){},
          transaction:function(){return {objectStore:function(){return {
            get:function(k){var q={};setTimeout(function(){
              q.result=(String(k).indexOf('deckdir:')===0)?window.__kept:undefined;
              q.onsuccess&&q.onsuccess();},0);return q;}};}};}};
        req.onsuccess&&req.onsuccess();
      },0);
      return req;},
    deleteDatabase:function(n){return real.deleteDatabase(n);},
    databases:function(){return real.databases();},
    cmp:function(a,b){return real.cmp(a,b);}};
  Object.defineProperty(window,'indexedDB',{value:fake,configurable:true});
})();
"""


def test_open_import_opens_the_remembered_folder(chromium, site):
    ctx, pg, errs = _page(chromium, site, PICKER + KEPT)
    try:
        pg.click("#welcome-import")
        pg.wait_for_function("!document.getElementById('presentation-hub')"
                             ".hidden")
        pg.wait_for_timeout(600)
        got = pg.evaluate(_HUB)
        assert got["folder"] and got["head"] == "In kept", got
        assert pg.evaluate("window.__pickAsked") == 0     # no picker
        # refused: it says so and opens nothing; the next press picks
        pg.evaluate("document.getElementById('presentation-hub-close')"
                    "&&document.getElementById('presentation-hub-close')"
                    ".click()")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        pg.evaluate("window.__keptPerm='denied'")
        pg.click("#welcome-import")
        pg.wait_for_timeout(800)
        assert pg.evaluate("window.__pickAsked") == 0
        assert "No access to your default folder" in pg.evaluate(
            "(document.querySelector('.doc-toast,#doc-toast')||{})"
            ".textContent||''")
        pg.click("#welcome-import")
        pg.wait_for_function("window.__pickAsked===1")
        assert not errs, errs
    finally:
        ctx.close()
