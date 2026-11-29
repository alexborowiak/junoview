"""Every presentation has a home, driven in a real Chromium.

tests/test_every_deck_has_a_home.py runs the decisions against stubs.
This serves a web build and replays the story: decks kept in this
browser, then a folder chosen for another deck, then a deck with no home
on record, then a deck made while the browser has not re-granted the
folder, then one Save.

The folder is the origin-private file system (real handles, a grant that
holds), and a lapsed grant is FileSystemHandle's permission calls
answering "prompt", as in a new browser session. The CDNs are blocked, so
no network is needed. Opt-in like the theme matrix: set
``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or tests/pwshim) and a
Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import functools
import http.server
import os
import threading
from pathlib import Path

import pytest

from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ROOT = Path(__file__).resolve().parents[1]
META = "sempres:web:/:deck-meta"


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture
def site(tmp_path):
    out = tmp_path / "site"
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    handler = functools.partial(_Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


@pytest.fixture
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


# the folder a picker would give: a real directory in the origin's own
# file system; the autosave every 2 seconds so a test does not wait 15
_INIT = """
try{localStorage.setItem('plotline-tour','1');
  localStorage.setItem('plotline-tour-editor','1');
  localStorage.setItem('semopts:web:/:autosecs','2');}catch(e){}
window.showDirectoryPicker=function(){
  return navigator.storage.getDirectory().then(function(r){
    return r.getDirectoryHandle('Talks',{create:true});});};
"""

# one new blank deck, edited (a slide added), its name back. A new file
# asks one question ("New presentation"): its name, what it starts as and,
# until that is answered once, where it is kept. The name offered is taken,
# as Enter would; `answer` is which place is chosen there, or None to leave
# the question unanswered (Cancel).
_NEW = """async (answer) => {
  const W=ms=>new Promise(r=>setTimeout(r,ms));
  await SemApp.deckLoad(); SemApp.deckNew(); await W(900);
  const d=document.getElementById('ask-dlg');
  if(d&&!d.hidden&&document.getElementById('ask-t').textContent
     ==='New presentation'){
    const w=d.querySelectorAll('.nf-where input');
    if(answer!=null&&w[answer]) w[answer].checked=true;
    document.getElementById(answer!=null||!w.length?'ask-ok':'ask-cancel')
      .click(); await W(700);}
  const n=SemApp.deckState().name;
  document.getElementById('film-add').click(); await W(500);
  return n;}"""

# Home's Presentations side: each row's name, words and tag
_ROWS = """async () => {
  const W=ms=>new Promise(r=>setTimeout(r,ms));
  if(SemApp.deckState()) SemApp.deckClose(); await W(400);
  if(document.getElementById('wj-pres').hidden)
    document.getElementById('welcome-side-pres').click();
  await W(300);
  const out={};
  document.querySelectorAll('#wj-pres .recent-i').forEach(b=>{
    out[b.querySelector('.recent-nm').textContent]={
      words:(b.querySelector('.recent-sub')||{}).textContent||'',
      tag:!!b.querySelector('.recent-tag')};});
  return out;}"""

_FILES = """async () => {
  const d=await navigator.storage.getDirectory()
    .then(r=>r.getDirectoryHandle('Talks',{create:true}));
  const out=[]; for await (const [n] of d.entries()) out.push(n);
  return out.sort();}"""

# whether the draft store (IndexedDB) holds a deck's slides
_DRAFT = """(key) => new Promise(res => {
  const r=indexedDB.open('junoview',2);
  r.onsuccess=()=>{
    const q=r.result.transaction('drafts').objectStore('drafts').get(key);
    q.onsuccess=()=>{let d=null;try{d=JSON.parse(q.result);}catch(e){}
      res(!!(d&&Array.isArray(d.slides)&&d.slides.length));};
    q.onerror=()=>res(false);};
  r.onerror=()=>res(false);})"""

_LAPSE = """() => {
  const P=FileSystemHandle.prototype;
  P._q=P.queryPermission; P._r=P.requestPermission;
  P.queryPermission=async()=>'prompt'; P.requestPermission=async()=>'prompt';
  return true;}"""

_GRANT = """() => {
  const P=FileSystemHandle.prototype;
  P.queryPermission=P._q; P.requestPermission=P._r; return true;}"""


def _meta(page, name):
    return page.evaluate(
        f"(JSON.parse(localStorage.getItem('{META}')||'{{}}'))[{name!r}]"
        "||{}")


def test_a_deck_kept_here_stays_kept_here_and_one_waiting_gets_home(
        site, chromium):
    ctx = chromium.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script(_INIT)
    ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.abort())
    ctx.route("https://cdn.plot.ly/**", lambda r: r.abort())
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site, wait_until="load")

    # 1. two decks kept in this browser (the first-run question answered
    #    "This browser, for now"), then a folder chosen for a third
    first = page.evaluate(_NEW, 1)
    second = page.evaluate(_NEW, None)
    third = page.evaluate(_NEW, None)
    page.evaluate("document.getElementById('tg-folder').click()")
    page.wait_for_function(
        f"!!(JSON.parse(localStorage.getItem('{META}'))[{third!r}]||{{}})"
        ".file", timeout=15000)
    rows = page.evaluate(_ROWS)
    # the second deck must not read "not saved yet" with a draft tag
    assert rows[second]["tag"] is False
    assert rows[second]["words"].endswith(", this browser")
    assert rows[first]["words"].endswith(", this browser")
    assert rows[third]["words"].endswith(f", {third}.junoview.html")
    assert _meta(page, second)["home"] == "browser"

    # 2. a deck with no home on record, under the folder default: given
    #    the folder at the next visit and written there, its browser copy
    #    kept
    page.evaluate(f"""(() => {{
      const m=JSON.parse(localStorage.getItem('{META}'));
      delete m[{second!r}].home;
      localStorage.setItem('{META}',JSON.stringify(m));}})()""")
    page.reload(wait_until="load")
    page.wait_for_function(
        f"!!(JSON.parse(localStorage.getItem('{META}'))[{second!r}]||{{}})"
        ".file", timeout=15000)
    assert f"{second}.junoview.html" in page.evaluate(_FILES)
    assert _meta(page, second)["home"] == "file"
    page.wait_for_timeout(300)
    rows = page.evaluate(_ROWS)
    assert rows[second]["words"].endswith(f", {second}.junoview.html")
    # ...and nothing went out of the store: the copy stays
    assert page.evaluate(_DRAFT, f"sempres:web:/:{second}")

    # 3. the browser has not re-granted the folder (a new session): a new
    #    deck goes nowhere but here -- said, not "unsaved — saving…"
    page.evaluate(_LAPSE)
    fourth = page.evaluate(_NEW, None)
    page.wait_for_function(
        "/click Save to keep writing into your Talks folder/.test("
        "document.getElementById('deck-status').textContent)",
        timeout=15000)
    fifth = page.evaluate(_NEW, None)   # the fourth, left while refused
    page.wait_for_timeout(2500)
    rows = page.evaluate(_ROWS)
    for n in (fourth, fifth):
        assert rows[n]["words"].endswith(
            ", this browser, not yet in Talks"), rows[n]
        assert rows[n]["tag"] is False
    assert f"{fourth}.junoview.html" not in page.evaluate(_FILES)

    # 4. one Save, the folder allowed: that deck and the one left waiting
    page.evaluate(_GRANT)
    page.evaluate(f"SemApp.deckOpen({fifth!r},'edit')")
    page.wait_for_timeout(300)
    page.evaluate("document.getElementById('dc-save').click()")
    page.wait_for_function(
        f"(()=>{{const m=JSON.parse(localStorage.getItem('{META}'));"
        f"return !!(m[{fourth!r}]||{{}}).file&&!!(m[{fifth!r}]||{{}}).file;}})()",
        timeout=15000)
    files = page.evaluate(_FILES)
    assert f"{fourth}.junoview.html" in files
    assert f"{fifth}.junoview.html" in files
    rows = page.evaluate(_ROWS)
    assert not [n for n, r in rows.items() if r["tag"]], rows
    assert not [n for n, r in rows.items() if "not saved yet" in r["words"]]
    assert not errors, errors
    ctx.close()
