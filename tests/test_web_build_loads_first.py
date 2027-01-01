"""The web build shows itself first and fetches the rest later.

On a first visit the web build must not start downloading Pyodide from its
<head>, which would leave the welcome screen unclickable on a slow link;
"Try the example" must not wait for Python to parse a notebook the build
can render itself; the service worker's install must not download the page
a second time, Plotly and the MathJax fonts; the demo reel must not
download a clip just to learn the folder exists; and the welcome screen
must not be sent hidden behind a ribbon.

Pinned here, by behaviour where it can be:

- Python starts on intent (any call, the Open dialog, a drag) or once the
  page has loaded and gone quiet, not when the runtime is evaluated.
- The service worker is registered after load; its install holds the
  app only; the heavy half is asked for once Python is up; Plotly and
  MathJax are kept when used; a new build carries the pinned runtime over.
- build_web renders the example exactly as the browser's worker would,
  and the page mounts it with no Python unless its tab name is taken.
- The web build is sent as its welcome screen; every other page is not.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, cli, web
from junoview.render.page import WELCOME_REVEAL, render_page
from junoview.web import EXAMPLE_URL, build_web, service_worker, web_parse

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "example_climate_analysis.ipynb"


def run_js(tmp_path, code):
    engine = js_engine()
    if engine is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = engine
    script = tmp_path / "check.js"
    script.write_text(code, encoding="utf-8")
    result = subprocess.run(cmd + [str(script)], env=env,
                            capture_output=True, text=True,
                            encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


def _app_data(idx: str) -> dict:
    m = re.search(r'<script type="application/json" id="app-data">(.*?)'
                  r"</script>", idx, re.S)
    assert m
    return json.loads(m.group(1))


def _one_player(tmp_path: Path) -> Path:
    """A stand-in for tools/home_demos/: one player, one still."""
    demos = tmp_path / "home_demos"
    (demos / "history").mkdir(parents=True)
    (demos / "history" / "step-1.webp").write_bytes(b"RIFF\0\0\0\0WEBP")
    (demos / "history" / "steps.json").write_text(
        '[{"img": "step-1.webp", "caption": "c", "alt": "a", '
        '"ring": null}]\n', encoding="utf-8")
    return demos


@pytest.fixture
def built(tmp_path, monkeypatch):
    """A web build with the example, one small demo clip (the real
    GIFs are 22 MB, which this does not need to copy) and one player's
    still for Home."""
    gifs = tmp_path / "clips"
    gifs.mkdir()
    (gifs / "code_folding.gif").write_bytes(b"GIF89a")
    monkeypatch.setattr(web, "find_gifs", lambda: gifs)
    demos = _one_player(tmp_path)
    monkeypatch.setattr(web, "find_home_demos", lambda: demos)
    out = tmp_path / "site"
    out.mkdir()
    # leftovers of an earlier build: its runtime file and its example
    (out / "web-runtime.js").write_text("old")
    (out / "example_climate_analysis.shell.0123456789abcdef.html"
     ).write_text("old")
    (out / "keep.me.html").write_text("not ours")
    build_web(out, example=EXAMPLE)
    return out


# ---- build_web --------------------------------------------------------

def test_the_example_is_rendered_by_the_workers_own_function(built):
    shells = sorted(built.glob("example_climate_analysis.shell.*.html"))
    assert len(shells) == 1, "the previous build's copy was not removed"
    data = shells[0].read_bytes()
    # byte for byte what the browser's worker would hand the page
    assert data == web_parse(
        EXAMPLE_URL, EXAMPLE.read_text(encoding="utf-8"), "[]"
    ).encode("utf-8")
    # ...and passes the page's own "is this the rendering?" check, which
    # tells it apart from a host's index page answering in its place
    check = re.search(r"if\(!/(.+?)/\.test\(shell\)\)", assets.app_js())
    assert check and re.match(check.group(1), data.decode("utf-8"))
    # named for its content, like the page's other files
    import hashlib
    assert shells[0].name == ("example_climate_analysis.shell."
                              f"{hashlib.sha256(data).hexdigest()[:16]}.html")
    idx = (built / "index.html").read_text(encoding="utf-8")
    pre = _app_data(idx)["web"]["pre"]
    # and the presentations it carries, the showcase first, which the page
    # opens it for (exampleCarries)
    assert pre == {EXAMPLE_URL: {"shell": shells[0].name,
                                 "stem": "example_climate_analysis",
                                 "math": 1,
                                 "decks": ["Junoview showcase",
                                           "Showcase part: what the "
                                           "notebook found",
                                           # the other examples
                                           "Overview", "Runnable code",
                                           "Animation",
                                           "Typewriter and highlight",
                                           "Projects", "Logbooks",
                                           "Notes", "Starboards",
                                           "Layers",
                                           "Refreshing figures"]}}
    # the notebook itself still ships (Recent, a collision, a download)
    assert (built / EXAMPLE_URL).read_bytes() == EXAMPLE.read_bytes()
    # the worker keeps it with the runtime, for "Try the example" offline
    sw = (built / "sw.js").read_text(encoding="utf-8")
    warm = sw[sw.index("var WARM = "):]
    assert f", '{shells[0].name}'" in warm[:warm.index("]);")]
    # ...and the notebook: with a document of the same name open, Python
    # opens the example from it, and offline only this copy is there
    assert f", '{EXAMPLE_URL}'" in warm[:warm.index("]);")]
    assert "/*__JV_WARM__*/" not in sw
    assert (built / "keep.me.html").read_text() == "not ours"


def test_the_build_says_whether_the_demo_stills_are_there(built, tmp_path,
                                                          monkeypatch):
    """What the page is told is about Home's players' stills; the GIFs are
    still copied (README.md shows them from the site) but nothing on the
    page reads them."""
    idx = (built / "index.html").read_text(encoding="utf-8")
    assert _app_data(idx)["web"]["demos"] == 1
    assert (built / "demos" / "history" / "step-1.webp").is_file()
    assert (built / "demos" / "history" / "steps.json").is_file()
    assert (built / "gifs" / "code_folding.gif").is_file()
    # the GIFs alone are not the stills: no demos/, so none offered
    monkeypatch.setattr(web, "find_home_demos", lambda: None)
    bare = tmp_path / "bare"
    build_web(bare, example=EXAMPLE)
    idx = (bare / "index.html").read_text(encoding="utf-8")
    assert _app_data(idx)["web"]["demos"] == 0
    # ...and the page decides from that, never by fetching a still
    js = assets.app_js()
    players = js[js.index("/* ---- Home's click-through players"):]
    players = players[:players.index(
        "  if(APP.mode==='app'||APP.mode==='web'){")]
    assert "if(APP.mode!=='web'||!(APP.web&&APP.web.demos))" in players
    code = re.sub(r"/\*.*?\*/", "", players, flags=re.S)  # not the notes
    assert "new Image()" not in code and "gifs/" not in code
    assert "fetch(" not in code


def test_a_build_without_the_example_opens_it_as_before(tmp_path,
                                                        monkeypatch):
    monkeypatch.setattr(web, "find_gifs", lambda: None)
    monkeypatch.setattr(web, "find_home_demos", lambda: None)
    monkeypatch.setattr(web, "find_example", lambda: None)
    monkeypatch.setattr(web, "write_learn", lambda out: {})
    build_web(tmp_path)
    idx = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert _app_data(idx)["web"] == {"demos": 0, "pre": {}}
    assert not list(tmp_path.glob("*.shell.*.html"))
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert "/*__JV_WARM__*/" not in sw and ".shell." not in sw
    assert "'example_climate_analysis.ipynb'" not in sw


def test_the_build_says_where_its_page_is(tmp_path, monkeypatch, capsys):
    """...as this system writes a path."""
    monkeypatch.setattr(cli, "build_web", lambda out: None)
    assert cli.main(["--build-web", str(tmp_path / "site")]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        f"wrote web app to {tmp_path / 'site' / 'index.html'}")


def test_the_runtime_is_in_the_page_and_its_old_file_goes(built):
    idx = (built / "index.html").read_text(encoding="utf-8")
    head = idx[:idx.index("</head>")]
    version = re.search(r'name="junoview-build" content="([0-9a-f]{12})"',
                        head).group(1)
    assert f"window.__jvBuild='{version}';" in head
    assert "window.semPy=" in head and 'src="web-runtime.js"' not in idx
    assert not (built / "web-runtime.js").exists()


def test_the_page_knows_the_presentations_beside_it(built):
    idx = (built / "index.html").read_text(encoding="utf-8")
    told = _app_data(idx)["web"]["learn"]
    assert told["numpy"] == "NumPy for environmental science"
    assert {p.name for p in (built / "learn").iterdir() if p.is_dir()} \
        == set(told)


def test_only_the_site_page_counts_visits(built):
    """Cloudflare Web Analytics rides web-loader.html's head into
    index.html, once, and into nothing a user renders: not the example the
    build writes, not a local app page."""
    beacon = "https://static.cloudflareinsights.com/beacon.min.js"
    idx = (built / "index.html").read_text(encoding="utf-8")
    assert idx[:idx.index("</head>")].count(beacon) == 1
    assert '"token": "962cc68bf5484c128e62126ca3555140"' in idx
    example = (built / "example_climate_analysis.html").read_text(
        encoding="utf-8")
    assert "cloudflareinsights" not in example
    assert "cloudflareinsights" not in render_page([], mode="app")


def test_the_web_build_is_sent_as_its_welcome_screen():
    page = render_page([], mode="web")
    # and it carries jv-site for good: the landing page's own look, at the
    # first paint and never on the app's start screen
    assert '<body class="files-top welcoming jv-site">' in page
    # shown by the line right after its first screen -- whole, not while
    # it is still arriving -- and long before any script file has run
    welcome = page[page.index('<div class="welcome" id="welcome" hidden>'):]
    first = welcome[:welcome.index('<div class="welcome-more">')]
    assert first.rstrip().endswith("</div>" + WELCOME_REVEAL)
    assert page.index(WELCOME_REVEAL) \
        < page.index('<script type="application/json" id="app-data">')
    assert ('<span id="welcome-demo-wrap"><a class="wj-new"\n'
            '              href="#" id="welcome-demo"') in page
    assert '<a href="#" id="welcome-install"\n          ><svg class="bic"' \
        in page
    assert ' Install app</a>' in page
    # what app.js puts up at once on an empty Home is there already: an
    # empty list names what it would hold
    assert ('<div class="wj-none" id="wj-none-pres">No presentations '
            'yet</div>' in page)
    assert '<div class="wj-none" id="wj-none-all">No files yet</div>' in page
    # All is open as sent and every other side waits until one is chosen (a
    # chosen side waits for app.js; see the reveal test)
    assert '<section class="wj-side" id="wj-all" aria-label="All files">' \
        in page
    assert '<section class="wj-side" id="wj-pres" aria-label="Presentations"\n'\
        '          hidden>' in page
    assert ('<section class="wj-side" id="wj-nb" aria-label="Jupyter '
            'notebooks"\n          hidden>') in page
    # a saved side list still turns into one before the first paint
    assert "document.body.classList.contains('files-top')" in page
    # every other page with nothing open is what it was: app.js decides
    for mode in ("static", "app"):
        other = render_page([], mode=mode)
        assert "<body>\n" in other
        assert '<div class="welcome" id="welcome" hidden>' in other
        assert "getElementById('welcome').hidden=false" not in other
        assert '<span id="welcome-demo-wrap" hidden>' in other
        assert '<a href="#" id="welcome-install" hidden\n' in other
        assert '<div class="wj-none" id="wj-none-pres" hidden>' in other
        assert '"web":' not in other


def test_the_welcome_is_revealed_early_only_as_it_was_sent(tmp_path):
    """Only a visitor with nothing remembered and no route sees the sent
    screen before app.js: one coming back has lists app.js fills in (shown
    early, it read "No recent presentations" and then jumped up as they
    arrived), and #/pres/... is a deck about to open. An installed app
    never shows its own Install link, and a control on it clicked before
    app.js is remembered for it rather than lost."""
    script = WELCOME_REVEAL[len("<script>"):-len("</script>")]
    code = r"""
const vm=require('vm');
function node(hidden){return {hidden,on:[],
  addEventListener(t,f){this.on.push([t,f]);}};}
function run(hash,store,standalone,early){
  const els={};
  const el=id=>els[id]||(els[id]=node(true));
  els['welcome-install']=node(false);els['welcome-install-sep']=node(false);
  const window={};
  vm.runInNewContext(SCRIPT,{location:{hash,pathname:'/jv/'},window,
    localStorage:{getItem:k=>store.hasOwnProperty(k)?store[k]:null},
    matchMedia:()=>({matches:!!standalone}),
    document:{getElementById:el}});
  if(early){
    /* a click on one of its controls (or on its text), before app.js and
       then after it */
    const click=id=>{let stopped=false;el('welcome').on.forEach(([t,f])=>
      t==='click'&&f({target:{closest:s=>id?{id}:null},
        preventDefault(){stopped=true;}}));return stopped;};
    const before=[click('welcome-open'),click(null),window.__jvEarlyClick];
    window.__jvEarlyClick=0;window.SemApp={};
    return before.concat([click('welcome-open'),window.__jvEarlyClick]);
  }
  return [!el('welcome').hidden,!els['welcome-install'].hidden];
}
console.log(JSON.stringify({
  first:run('',{}),
  emptyLists:run('',{'semweb:/jv/:recent':'[]'}),
  homeRoute:run('#/',{}),
  recent:run('',{'semweb:/jv/:recent':'["a.ipynb"]'}),
  lastSession:run('',{'semweb:/jv/:open':'["a.ipynb"]'}),
  presentations:run('',{'sempres:web:/jv/:recent-presentations':'["talk"]'}),
  otherPage:run('',{'semweb:/other/:recent':'["a.ipynb"]'}),
  deckRoute:run('#/pres/talk/s2',{}),
  installed:run('',{},true),
  early:run('',{},false,true)}));
"""
    got = run_js(tmp_path, "const SCRIPT=" + json.dumps(script) + ";\n"
                 + code)
    assert got == {"first": [True, True], "emptyLists": [True, True],
                   "homeRoute": [True, True], "recent": [False, True],
                   "lastSession": [False, True],
                   "presentations": [False, True],
                   "otherPage": [True, True], "deckRoute": [False, True],
                   "installed": [True, False],
                   # remembered for app.js before it runs; its own after
                   "early": [True, False, "welcome-open", False, 0]}


# ---- web-runtime.js: Python starts when it is wanted ------------------

_RUNTIME_ENV = r"""
const vm=require('vm');
function boot(state,at,more){
  const made=[],load=[],idle=[],registered=[];
  class Worker {constructor(u){made.push(u);this.sent=[];}
    postMessage(m){this.sent.push(m);} terminate(){}}
  const serviceWorker={controller:null,addEventListener:()=>{},
    ready:new Promise(()=>{}),
    register:u=>{registered.push(u);return Promise.resolve();}};
  const window={addEventListener:(t,f)=>{if(t==='load')load.push(f);},
    requestIdleCallback:(f,o)=>{idle.push([f,o]);}};
  const ctx={window,navigator:{serviceWorker},Worker,
    setTimeout:(f,ms)=>globalThis.setTimeout(f,ms),
    clearTimeout:id=>globalThis.clearTimeout(id),
    location:Object.assign({hash:'',search:'',pathname:'/'},at),
    document:{readyState:state,dispatchEvent:()=>{}},Event:class {}};
  Object.assign(ctx,more);
  vm.runInNewContext(RUNTIME,ctx);
  return {window,api:window.semPy,made,load,idle,registered,
    fireLoad(){load.splice(0).forEach(f=>f());},
    fireIdle(){idle.splice(0).forEach(([f])=>f());}};
}
"""


def test_python_starts_on_the_first_call_not_when_the_page_loads(tmp_path):
    code = _RUNTIME_ENV + r"""
const a=boot('loading');
const evaluated=a.made.length;
a.api.parse('n.ipynb','{}',[]);a.api.parseB64('t.xlsx','AA',[]);
const afterCalls=a.made.length;
a.fireLoad();a.fireIdle();          /* the idle start finds it running */
const b=boot('loading');
b.api.start();b.api.start();        /* intent: the Open dialog, a drag */
const c=boot('loading');
c.fireLoad();
const loadOnly=c.made.length;       /* loaded, not yet quiet */
const timeouts=c.idle.map(x=>x[1]&&x[1].timeout);
c.fireIdle();
const d=boot('complete');           /* evaluated after load */
const lateIdle=d.idle.length;
console.log(JSON.stringify({evaluated,afterCalls,after:a.made.length,
  started:b.made.length,loadOnly,quiet:c.made.length,timeouts,lateIdle,
  registered:[a.registered.length,c.registered.length]}));
"""
    result = run_js(tmp_path, "const RUNTIME=" + json.dumps(
        assets.load("js/web-runtime.js")) + ";\n" + code)
    assert result == {
        "evaluated": 0,            # nothing at evaluation, in <head>
        "afterCalls": 1, "after": 1,   # one worker, made by the call
        "started": 1,
        "loadOnly": 0, "quiet": 1,     # after load and the first idle
        "timeouts": [4000, 4000],      # never later than 4 s after load
        "lateIdle": 2,
        "registered": [1, 1]}          # the service worker: after load


def test_an_open_that_needs_no_python_holds_its_quiet_start(tmp_path):
    code = _RUNTIME_ENV + r"""
const timers=[];
globalThis.setTimeout=(f,ms)=>{timers.push([f,ms]);return timers.length;};
globalThis.clearTimeout=id=>{if(timers[id-1]) timers[id-1][0]=()=>{};};
const a=boot('complete');
const r1=a.api.hold(),r2=a.api.hold();
a.fireIdle();
const held=a.made.length;
r1();r1();                          /* releasing twice is once */
const one=a.made.length;
r2();
const both=a.made.length;
const b=boot('complete');
b.api.hold();b.fireIdle();
timers.slice(-1)[0][0]();           /* a download that never ends */
const c=boot('complete');
const rc=c.api.hold();c.api.start();  /* intent beats a hold */
console.log(JSON.stringify({held,one,both,timeout:b.made.length,
  ms:timers[0][1],intent:c.made.length}));
"""
    result = run_js(tmp_path, "const RUNTIME=" + json.dumps(
        assets.load("js/web-runtime.js")) + ";\n" + code)
    assert result == {"held": 0, "one": 0, "both": 1, "timeout": 1,
                      "ms": 15000, "intent": 1}


def test_a_ready_presentation_is_asked_for_before_the_page(tmp_path):
    """#/learn/<id> in the address: the slide's picture stands in the
    window and the file is on its way while the page's scripts load, ahead
    of Python's quiet start. Any other address asks for nothing."""
    code = _RUNTIME_ENV + r"""
function visit(hash,search){
  const got=[],pics=[],urls=[],cls=new Set(),root={style:{},classList:{
    toggle:(c,on)=>{if(on) cls.add(c); else cls.delete(c);}}};
  const a=boot('complete',{hash,search:search||'',pathname:'/jv/'},{
    history:{replaceState:(s,t,u)=>urls.push(u)},
    fetch:u=>{got.push(u);return Promise.resolve({ok:true});},
    Image:class {set src(u){pics.push(u);}},
    document:{readyState:'complete',dispatchEvent:()=>{},
      documentElement:root}});
  a.fireIdle();
  const l=a.window.__jvLearn,look=root.style.background||'',on=[...cls];
  a.window.__jvCover('');
  return {got,pics,urls,look,on,id:l?l.id:null,python:a.made.length,
    after:[root.style.background||'',cls.size]};
}
console.log(JSON.stringify([visit('#/learn/numpy/s4','?l=numpy'),
  visit('#/learn/xarray'),visit('#/pres/numpy/s4'),
  visit('#/learn/..%2f..'),visit('')]));
process.exit(0);
"""
    slide, project, *others = run_js(
        tmp_path, "const RUNTIME=" + json.dumps(
            assets.load("js/web-runtime.js")) + ";\n" + code)
    assert slide["got"] == ["learn/numpy/deck.json"]
    assert slide["pics"] == ["learn/numpy/4.webp"]
    assert "learn/numpy/4.webp" in slide["look"]
    assert (slide["id"], slide["on"]) == ("numpy", ["jv-learn"])
    assert slide["python"] == 0            # the slides first
    assert slide["after"] == ["", 0]
    # ?l= has done its work: a reload is answered like any other
    assert slide["urls"] == ["/jv/#/learn/numpy/s4"]
    assert project["pics"] == ["learn/xarray/1.webp"]
    assert project["urls"] == []
    for o in others:
        assert (o["got"], o["pics"], o["look"], o["id"], o["python"]) \
            == ([], [], "", None, 1)


def test_offline_is_announced_only_when_the_copy_is_complete(tmp_path):
    code = r"""
const vm=require('vm');
async function run(ok){
  let posted=null,chan=null;const events=[];
  class Worker {constructor(){globalThis.__w=this;} postMessage(){} terminate(){}}
  class MessageChannel {constructor(){chan=this;this.port1={};this.port2={};}}
  const active={postMessage:(m,ports)=>{posted={m,n:ports.length,
    mine:ports[0]===chan.port2};}};
  const serviceWorker={controller:null,addEventListener:()=>{},
    ready:Promise.resolve({active}),register:()=>Promise.resolve()};
  const window={addEventListener:()=>{},requestIdleCallback:f=>f()};
  const ctx={window,navigator:{serviceWorker},Worker,MessageChannel,
    location:{hash:'',search:'',pathname:'/'},
    performance:{getEntriesByType:()=>[{name:'https://cdn.plot.ly/plotly-2.35.2.min.js'}]},
    document:{readyState:'complete',dispatchEvent:e=>events.push(e.type)},
    Event:class {constructor(t){this.type=t;}}};
  vm.runInNewContext(RUNTIME,ctx);
  const before=!!posted;
  globalThis.__w.onmessage({data:{type:'ready'}});
  await new Promise(r=>setTimeout(r,0));
  chan.port1.onmessage({data:{type:'warmed',ok}});
  return {before,type:posted.m.type,used:posted.m.used,n:posted.n,
    mine:posted.mine,events,offline:!!window.__jvOffline};
}
(async()=>{
  console.log(JSON.stringify({ok:await run(true),partial:await run(false)}));
})();
"""
    result = run_js(tmp_path, "const RUNTIME=" + json.dumps(
        assets.load("js/web-runtime.js")) + ";\n" + code)
    used = ["https://cdn.plot.ly/plotly-2.35.2.min.js"]
    assert result["ok"] == {"before": False, "type": "warm", "used": used,
                            "n": 1, "mine": True, "events": [
                                "sem:pyready", "sem:offline"],
                            "offline": True}
    assert result["partial"] == {"before": False, "type": "warm",
                                 "used": used, "n": 1, "mine": True,
                                 "events": ["sem:pyready"],
                                 "offline": False}


def test_the_page_starts_python_at_the_first_sign_of_a_notebook():
    js = assets.app_js()
    assert "function webWarmPython(){" in js
    show = js[js.index("  function showDlg(){"):]
    show = show[:show.index("    /* this line, not page.html")]
    assert "if(APP.mode==='web'){\n      webWarmPython();" in show
    drag = js[js.index("window.addEventListener('dragenter'"):]
    drag = drag[:drag.index("dragDepth++;")]
    assert "if(!dragHasFiles(e)) return;\n      webWarmPython();" in drag
    assert "if(files&&files.length) webWarmPython();" in js
    # the toast waits for the complete offline copy, not registration
    assert "else document.addEventListener('sem:offline',offlineReady);" \
        in js
    assert "navigator.serviceWorker.ready.then(function(){\n        var K=" \
        not in js
    # a welcome control clicked before this file ran is carried out by it
    # (the welcome's reveal script remembers the click); the deck's own
    # once the deck file's boot has ended
    demo = js[js.index("var demoBtn=$('#welcome-demo');"):]
    demo = demo[:demo.index("/* ---- the installable")]
    assert "var early=window.__jvEarlyClick;" in demo
    assert "if(el&&!el.hidden&&wl&&!wl.hidden) el.click();" in demo
    assert "APP.afterBoot=replay;\n      else setTimeout(replay,0);" in demo
    route = js[js.index("APP.applyInitialRoute=function(){"):]
    route = route[:route.index("\n  };")]
    assert "if(APP.afterBoot){var f=APP.afterBoot;APP.afterBoot=null;f();}" \
        in route


# ---- sw.js -------------------------------------------------------------

SHELL = "example_climate_analysis.shell.0123456789abcdef.html"
PLOTLY = "https://cdn.plot.ly/plotly-2.35.2.min.js"
PY = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"
MJ = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/"

_SW_ENV = r"""
const vm=require('vm');
const BASE='https://junoview.com/';
const PY='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
const MJ='https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/';
const PLOTLY='https://cdn.plot.ly/plotly-2.35.2.min.js';
function abs(u){return typeof u==='string'?new URL(u,BASE).href:u.url;}
function env(opts){
  opts=opts||{};
  const stores=opts.stores||new Map(),log={fetches:[],modes:{},claimed:0};
  class Response {constructor(body,init){init=init||{};this.body=body;
    this.ok=init.ok!==undefined?init.ok:true;this.type=init.type||'basic';}
    clone(){return this;}
    text(){return Promise.resolve(String(this.body));}
    static error(){return new Response(null,{ok:false,type:'error'});}}
  class Request {constructor(u,init){init=init||{};this.url=abs(u);
    this.mode=init.mode||'cors';this.credentials=init.credentials||'same-origin';
    this.cache=init.cache||(u&&u.cache)||'default';this.method='GET';}}
  function fetchFn(req){
    if(typeof req==='string') req=new Request(req);
    log.fetches.push([req.url.replace(BASE,''),req.mode]);
    log.modes[req.url.replace(BASE,'')]=req.cache;
    if(opts.offline||(opts.fail&&opts.fail(req)))
      return Promise.reject(new TypeError('network'));
    if(req.mode==='no-cors'&&!req.url.startsWith(BASE))
      return Promise.resolve(new Response('opaque',{ok:false,type:'opaque'}));
    return Promise.resolve(new Response(
      req.url===BASE?(opts.page||'the page of v2'):'body:'+req.url,
      {type:req.url.startsWith(BASE)?'basic':'cors'}));
  }
  function store(n){if(!stores.has(n)) stores.set(n,new Map());
    const m=stores.get(n);return {
      match:r=>Promise.resolve(m.get(abs(r))),
      put:(r,res)=>{m.set(abs(r),res);return Promise.resolve();},
      add:r=>fetchFn(new Request(r)).then(res=>{
        if(!res.ok) throw new TypeError('bad');m.set(abs(r),res);}),
      addAll:rs=>Promise.all(rs.map(r=>fetchFn(new Request(r)).then(res=>{
        if(!res.ok) throw new TypeError('bad');return [abs(r),res];})))
        .then(ps=>ps.forEach(([k,v])=>m.set(k,v))),
      keys:()=>Promise.resolve([...m.keys()].map(u=>new Request(u)))};}
  const caches={open:n=>Promise.resolve(store(n)),
    keys:()=>Promise.resolve([...stores.keys()]),
    delete:n=>Promise.resolve(stores.delete(n))};
  const on={};
  const self={location:{origin:'https://junoview.com',href:BASE+'sw.js'},
    addEventListener:(t,f)=>{on[t]=f;},skipWaiting:()=>Promise.resolve(),
    clients:{claim:()=>{log.claimed++;return Promise.resolve();}}};
  vm.runInNewContext(SW,{self,caches,fetch:fetchFn,Request,Response,URL});
  async function fire(t,extra){
    const ps=[];let resp=null;
    const e=Object.assign({waitUntil:p=>ps.push(p),
      respondWith:p=>{resp=p;}},extra||{});
    on[t](e);
    const r=resp?await resp:null;
    await Promise.all(ps);
    return r;
  }
  function names(n){return [...(stores.get(n)||new Map()).keys()]
    .map(u=>u.replace(BASE,'')).sort();}
  return {stores,log,fire,names,Request};
}
"""


def _sw() -> str:
    return service_worker("v2", ["app.0123456789abcdef.js"], [SHELL])


def _run_sw(tmp_path, code):
    return run_js(tmp_path, "const SW=" + json.dumps(_sw()) + ";\n"
                  + _SW_ENV + code)


def test_the_install_takes_the_app_and_nothing_else(tmp_path):
    code = r"""
(async()=>{
  const a=env();
  await a.fire('install');
  console.log(JSON.stringify({cache:a.names('junoview-v2'),
    fetched:a.log.fetches.map(f=>f[0]).sort()}));
})();
"""
    out = _run_sw(tmp_path, code)
    core = ["", "LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.html",
            "app.0123456789abcdef.js", "icon.svg", "manifest.webmanifest",
            "web-worker.js"]
    # './' only: index.html is the same page, and is not fetched twice; no
    # runtime, no Plotly, no fonts, no example on install
    assert out == {"cache": core, "fetched": core}


def test_a_new_build_keeps_the_runtime_and_takes_its_own_files(tmp_path):
    code = r"""
(async()=>{
  const stores=new Map();
  const old=new Map();
  [PY+'pyodide.asm.wasm',MJ+'tex-chtml.js',PLOTLY,
   BASE+'junoview.zip',BASE+'app.fedcba9876543210.js',BASE].forEach(
    u=>old.set(u,{ok:true,body:'old:'+u,clone(){return this;}}));
  stores.set('junoview-v1',old);
  stores.set('other-app',new Map());
  const a=env({stores});
  await a.fire('install');
  const installed=a.names('junoview-v2');
  a.log.fetches.length=0;
  await a.fire('activate');
  const kept=stores.get('junoview-v2');
  console.log(JSON.stringify({installed,
    caches:[...stores.keys()].sort(),
    after:a.names('junoview-v2'),
    wasm:kept.get(PY+'pyodide.asm.wasm').body,
    refetched:a.log.fetches,claimed:a.log.claimed}));
})();
"""
    out = _run_sw(tmp_path, code)
    # an update: this build's renderer and example come at install
    assert "junoview.zip" in out["installed"] and SHELL in out["installed"]
    assert not any(u.startswith("https://") for u in out["installed"])
    # activate: the pinned runtime is carried over, not fetched again;
    # the old build's own files are not; its cache is gone; others stay
    assert out["caches"] == ["junoview-v2", "other-app"]
    assert PY + "pyodide.asm.wasm" in out["after"]
    assert MJ + "tex-chtml.js" in out["after"] and PLOTLY in out["after"]
    assert "app.fedcba9876543210.js" not in out["after"]
    assert out["wasm"] == "old:" + PY + "pyodide.asm.wasm"
    # ...but for what MathJax needs and that build did not keep
    assert [f[0] for f in out["refetched"]] == [MJ + "ui/safe.js"]
    assert MJ + "ui/safe.js" in out["after"] and out["claimed"] == 1
    # a build that kept it hands it on
    out = _run_sw(tmp_path, code.replace(
        "MJ+'tex-chtml.js',", "MJ+'tex-chtml.js',MJ+'ui/safe.js',"))
    assert out["refetched"] == [] and MJ + "ui/safe.js" in out["after"]


def test_the_warm_request_fills_the_rest_and_says_if_it_is_whole(tmp_path):
    code = r"""
(async()=>{
  const res={};
  for(const failZip of [false,true]){
    const a=env({fail:r=>failZip&&r.url.endsWith('/junoview.zip')});
    await a.fire('install');
    const said=[];
    await a.fire('message',{data:{type:'warm',used:[
      'https://cdn.plot.ly/plotly-2.35.2.min.js',
      'https://cdn.jsdelivr.net/npm/some-widget@1/dist/x.js',
      'https://example.org/data.ipynb']},
      ports:[{postMessage:m=>said.push(m)}]});
    res[failZip?'nozip':'whole']={said,names:a.names('junoview-v2')};
  }
  console.log(JSON.stringify(res));
})();
"""
    out = _run_sw(tmp_path, code)
    whole = out["whole"]["names"]
    assert out["whole"]["said"] == [{"type": "warmed", "ok": True}]
    for u in ("junoview.zip", SHELL, PY + "pyodide.asm.wasm",
              PY + "python_stdlib.zip", MJ + "tex-chtml.js",
              MJ + "output/chtml/fonts/woff-v2/MathJax_Main-Regular.woff",
              PLOTLY):
        assert u in whole, u
    # only pinned runtime files are kept from what the page reports
    assert not any("some-widget" in u or "example.org" in u for u in whole)
    assert out["nozip"]["said"] == [{"type": "warmed", "ok": False}]


def test_a_script_tag_runtime_file_is_fetched_with_cors_and_kept(tmp_path):
    code = r"""
(async()=>{
  const a=env();
  await a.fire('install');
  a.log.fetches.length=0;
  const r1=await a.fire('fetch',{request:new a.Request(PLOTLY,{mode:'no-cors'})});
  const kept=a.names('junoview-v2').includes(PLOTLY);
  const f1=a.log.fetches.slice();a.log.fetches.length=0;
  /* not pinned: passed through as asked, and an opaque answer is not kept */
  const other='https://cdn.jsdelivr.net/npm/some-widget@1/dist/x.js';
  const r2=await a.fire('fetch',{request:new a.Request(other,{mode:'no-cors'})});
  const f2=a.log.fetches.slice();a.log.fetches.length=0;
  /* the CDN refusing CORS: the page's own request still goes through */
  const b=env({fail:r=>r.mode==='cors'&&r.url===PLOTLY});
  await b.fire('install');b.log.fetches.length=0;
  const r3=await b.fire('fetch',{request:new b.Request(PLOTLY,{mode:'no-cors'})});
  /* offline, a kept copy answers */
  const r4=await a.fire('fetch',{request:new a.Request(PLOTLY,{mode:'no-cors'})});
  console.log(JSON.stringify({t1:r1.type,kept,f1,t2:r2.type,f2,
    otherKept:a.names('junoview-v2').includes(other),
    t3:r3.type,f3:b.log.fetches,t4:r4.type,
    f4:a.log.fetches}));
})();
"""
    out = _run_sw(tmp_path, code)
    assert out["t1"] == "cors" and out["kept"]
    assert out["f1"] == [[PLOTLY, "cors"]]
    assert out["t2"] == "opaque" and not out["otherKept"]
    assert out["f2"] == [["https://cdn.jsdelivr.net/npm/some-widget@1/"
                          "dist/x.js", "no-cors"]]
    assert out["t3"] == "opaque"
    assert out["f3"] == [[PLOTLY, "cors"], [PLOTLY, "no-cors"]]
    assert out["t4"] == "cors" and out["f4"] == []   # a hit is final


def test_the_ready_presentations_come_from_the_site(tmp_path):
    """learn/ is not the app, and the page a link to one of them asks for
    (?l=) must know the presentation it names: neither is answered from an
    earlier build's copy. The address it leaves behind is."""
    code = r"""
(async()=>{
  const a=env();
  await a.fire('install');
  const ask=async u=>!!(await a.fire('fetch',{request:new a.Request(u)}));
  console.log(JSON.stringify([await ask('learn/numpy/'),
    await ask('learn/numpy/deck.json'),await ask('?l=numpy'),
    await ask('./'),await ask('./?x=1'),await ask('icon.svg')]));
})();
"""
    assert _run_sw(tmp_path, code) == [False, False, False, True, True, True]


def test_offline_navigation_to_index_html_is_the_page(tmp_path):
    code = r"""
(async()=>{
  const a=env();
  await a.fire('install');
  const b=env({stores:a.stores,offline:true});
  const r=await b.fire('fetch',{request:Object.assign(
    new b.Request('index.html'),{mode:'navigate'})});
  console.log(JSON.stringify({body:r&&r.body}));
})();
"""
    out = _run_sw(tmp_path, code)
    assert out == {"body": "the page of v2"}


def test_an_install_asks_the_site_again_for_what_has_no_hash(tmp_path):
    """GitHub Pages lets a browser keep a file for ten minutes. A new
    build's worker that took the page from that copy would keep a page
    from before the release, whose scripts went with the old build: a
    visitor who pressed Reload would get it with no slide editor."""
    code = r"""
(async()=>{
  const stores=new Map([['junoview-v1',new Map()]]);
  const a=env({stores});
  await a.fire('install');
  console.log(JSON.stringify(a.log.modes));
})();
"""
    modes = _run_sw(tmp_path, code)
    hashed = {"app.0123456789abcdef.js", SHELL}
    # a hashed name can hold nothing else: the browser's copy will do
    assert {modes.pop(u) for u in hashed} == {"default"}
    assert {"", "web-worker.js", "junoview.zip"} <= set(modes)
    assert set(modes.values()) == {"no-cache"}


def test_a_worker_whose_page_is_not_its_own_does_not_install(tmp_path):
    """A release reaches the site's servers one by one. A worker that
    finds the last build's page leaves the one before it in charge, with
    a whole set of files, and nothing of its own behind."""
    code = r"""
(async()=>{
  const stores=new Map([['junoview-v1',new Map([[BASE,{ok:true}]])]]);
  const a=env({stores,page:'the page of v1'});
  let said='installed';
  await a.fire('install').catch(e=>{said=e.message;});
  const left=[...stores.keys()];
  const b=env({stores});
  await b.fire('install');
  console.log(JSON.stringify({said,left,
    then:[...stores.keys()].sort(),page:b.names('junoview-v2').includes('')}));
})();
"""
    out = _run_sw(tmp_path, code)
    assert out["said"] == "The page is not this build yet"
    assert out["left"] == ["junoview-v1"]
    # the next visit finds the page and installs
    assert out["then"] == ["junoview-v1", "junoview-v2"] and out["page"]


def test_a_page_that_is_the_new_build_is_not_told_of_a_newer_one(tmp_path):
    """A page can come ahead of its worker: opened again before the worker
    had finished installing, it is the new build already. A page of the
    build before is told, once the new worker has cleared that build's
    files away: a browser says the worker is in charge before then."""
    runtime = assets.load("js/web-runtime.js").replace("__JV_VERSION__", "v2")
    a = runtime.index("    var hadWorker=")
    part = runtime[a:runtime.index("\n    });\n", a) + len("\n    });\n")]
    code = r"""
async function told(build,had){
  let change=null,state=null,bars=0;const seen=[];
  const kept=new Set(['junoview-v1','junoview-v2']);
  const worker={state:'activating',addEventListener:(t,f)=>{state=f;}};
  const window={__jvBuild:build,__jvUpdateBar:()=>{bars++;}};
  const sw={controller:had?{}:null,addEventListener:(t,f)=>{change=f;}};
  new Function('window','navigator','caches',PART)(window,
    {serviceWorker:sw},{has:n=>Promise.resolve(kept.has(n))});
  const rest=()=>new Promise(r=>setTimeout(r,5));
  sw.controller=worker;change();await rest();seen.push(bars);
  kept.delete('junoview-v1');worker.state='activated';
  if(state) state();
  await rest();seen.push(bars);
  worker.state='redundant';
  if(state) state();
  await rest();seen.push(bars);
  return seen.concat(!!window.__jvNewBuild);
}
(async()=>{console.log(JSON.stringify({first:await told('v2',false),
  before:await told('v1',true),same:await told('v2',true)}));})();
"""
    out = run_js(tmp_path, "const PART=" + json.dumps(part) + ";\n" + code)
    assert out == {"first": [0, 0, 0, False], "before": [0, 1, 1, True],
                   "same": [0, 0, 0, False]}


# ---- app.js: the example opens without Python --------------------------

_OPEN_ENV = r"""
var OPENBUSY={},log=[],shellText=BUILT;
var APP={mode:'web',order:[],shells:{},web:{pre:{
  'example_climate_analysis.ipynb':{shell:'ex.shell.html',
    stem:'example_climate_analysis',math:1}}}};
var mjReady=Promise.resolve();
var jvMath={warm:function(){log.push('mathjax');},
  ensure:function(){log.push('mathjax');return mjReady;}};
function isDeckPath(){return false;}
function fetchDeckUrl(){}
function setDlgBusy(b){log.push('busy:'+b);}
function webWarmPython(){log.push('python');}
function webReady(){return true;}
function mountShellHTML(h,p){log.push('mount:'+h+':'+p);}
function webNote(u){log.push('note:'+u);}
function webUnnote(u){log.push('unnote:'+u);}
function noteRestoreMiss(){log.push('miss');}
function hideDlg(){}
function jvTell(m){log.push('tell');}
function netSays(e){return String((e&&e.message)||e||'');}
var responses={};
function fetch(u,o){log.push('fetch:'+u+(o&&o.cache?':'+o.cache:''));
  var r=responses[u]||{status:200,text:'{}'};
  if(r.offline) return Promise.reject(new TypeError('offline'));
  return Promise.resolve({ok:r.status===200,status:r.status,
    text:function(){return Promise.resolve(r.text);},
    arrayBuffer:function(){
      return Promise.resolve(new TextEncoder().encode(r.text).buffer);}});}
/* what an open says and where it lands is Home's business, not this file's */
var openWas={};
function openFrom(){}
function openAgain(){}
function openCame(){}
function openMovedOn(){return false;}
var parsed='<python>';
window={semPy:{parse:function(n,t,taken){log.push('parse:'+n+':'+
  JSON.stringify(taken));return Promise.resolve(parsed);},
  hold:function(){log.push('hold');
    return function(){log.push('release');};}}};
var webImports=Promise.resolve();
/* The repository's file cache -- none unless a case gives one */
var RAWSHA={},FC_FETCHING={},FC_NAME='jv-files-1',FC_IDX='fc',FC_CAP=150e6;
var localStorage={v:{},getItem:function(k){return this.v[k]||null;},
  setItem:function(k,v){this.v[k]=v;}};
"""


#: what the page fetches for the example: a rendering, as build_web writes
BUILT = '<div class="shell nbshell" data-nb="example_climate_analysis">'
MOUNT_BUILT = "mount:" + BUILT + ":example_climate_analysis.ipynb"


def _open_case(tmp_path, setup: str, wait_ms: int = 50) -> list[str]:
    """What an open did, read once none is under way and nothing has been
    logged for ``wait_ms``: a busy machine takes its time."""
    src = assets.app_js()
    code = ("var BUILT=" + json.dumps(BUILT) + ";\n" + _OPEN_ENV
            + "\n".join(lift_fn(src, n) for n in (
        "normNbUrl", "queueWebImport", "webOpenUrl", "fcOk", "fcKey",
        "fcIdx", "fcSaveIdx", "fcGet", "fcPut", "gitBlobSha", "rawFetchUrl",
        "fcFetch", "fcShellKey", "webFileName", "shellStemOf",
        "nbHeldFor"))
            + "\n" + setup
        + r"""
(function read(had,rounds){
  setTimeout(function(){
    var busy=Object.keys(OPENBUSY);
    if((busy.length||log.length>had)&&rounds) return read(log.length,rounds-1);
    console.log(JSON.stringify(
      log.concat(busy.map(function(k){return 'left:'+k;}))));
    process.exit(0);
  },WAIT);
})(log.length,Math.ceil(20000/WAIT));
""".replace("WAIT", str(wait_ms)))
    return run_js(tmp_path, code)


def test_try_the_example_mounts_the_build_s_rendering(tmp_path):
    log = _open_case(tmp_path, r"""
responses['ex.shell.html']={status:200,text:shellText};
webOpenUrl('example_climate_analysis.ipynb',false);
""")
    # no Python: not asked, and its quiet-time start held off meanwhile
    assert log == [
        "busy:true", "mathjax", "hold", "fetch:ex.shell.html", "mathjax",
        MOUNT_BUILT,
        "note:example_climate_analysis.ipynb", "busy:false", "release"]


def test_its_cards_wait_for_mathjax_but_not_for_ever(tmp_path):
    # MathJax arriving after the shell: the cards go up when it is there
    late = _open_case(tmp_path, r"""
var go;mjReady=new Promise(function(r){go=r;});
responses['ex.shell.html']={status:200,text:shellText};
webOpenUrl('example_climate_analysis.ipynb',false);
setTimeout(function(){log.push('mathjax ready');go();},200);
""")
    assert late.index("mathjax ready") \
        < late.index(MOUNT_BUILT)
    # MathJax never arriving (a blocked CDN): mounted after 1.5 s anyway
    never = _open_case(tmp_path, r"""
mjReady=new Promise(function(){});
responses['ex.shell.html']={status:200,text:shellText};
webOpenUrl('example_climate_analysis.ipynb',false);
setTimeout(function(){log.push('1.4 s');},1400);
""")
    assert never.index("1.4 s") \
        < never.index(MOUNT_BUILT)
    assert never[-1] == "release"


def test_a_reload_of_the_example_tab_uses_it_too(tmp_path):
    log = _open_case(tmp_path, r"""
APP.order=['example_climate_analysis','other'];
APP.shells={example_climate_analysis:{path:'example_climate_analysis.ipynb'},
  other:{path:'x.ipynb'}};
responses['ex.shell.html']={status:200,text:shellText};
webOpenUrl('example_climate_analysis.ipynb',false);
""")
    assert "parse" not in " ".join(log)
    assert MOUNT_BUILT in log


def test_a_taken_name_or_a_missing_copy_goes_through_python(tmp_path):
    taken = _open_case(tmp_path, r"""
APP.order=['example_climate_analysis'];
APP.shells={example_climate_analysis:{path:''}};   /* a dropped file */
responses['ex.shell.html']={status:200,text:shellText};
webOpenUrl('example_climate_analysis.ipynb',false);
""")
    assert taken == [
        "busy:true", "mathjax", "hold", "fetch:ex.shell.html", "mathjax",
        "release", "python",
        "fetch:example_climate_analysis.ipynb:no-store", "mathjax",
        'parse:example_climate_analysis.ipynb:["example_climate_analysis"]',
        "mount:<python>:example_climate_analysis.ipynb",
        "note:example_climate_analysis.ipynb", "busy:false"]
    missing = _open_case(tmp_path, r"""
responses['ex.shell.html']={status:404,text:''};
webOpenUrl('example_climate_analysis.ipynb',false);
""")
    assert "fetch:example_climate_analysis.ipynb:no-store" in missing
    assert "mount:<python>:example_climate_analysis.ipynb" in missing
    assert missing.index("release") < missing.index("python")
    assert not [x for x in missing if x.startswith("left:")]


def test_a_host_s_index_page_in_its_place_goes_through_python(tmp_path):
    # a page left open across a new build asks for its build's rendering,
    # which the new build removed; a host with a single-page-app fallback
    # (or a captive portal) answers 200 with an HTML page that is not it
    spa = _open_case(tmp_path, r"""
responses['ex.shell.html']={status:200,
  text:'<!doctype html><html><head></head><body class="files-top">'};
webOpenUrl('example_climate_analysis.ipynb',false);
""")
    assert "mount:<python>:example_climate_analysis.ipynb" in spa
    assert not [x for x in spa if x.startswith("mount:<!doctype")]
    assert spa.index("release") < spa.index("python")


def test_any_other_notebook_opens_as_it_always_did(tmp_path):
    log = _open_case(tmp_path, r"""
webOpenUrl('https://example.org/nb/a.ipynb',false);
""")
    assert log == ["busy:true", "python",
                   "fetch:https://example.org/nb/a.ipynb:no-store", "mathjax",
                   'parse:a.ipynb:[]',
                   "mount:<python>:https://example.org/nb/a.ipynb",
                   "note:https://example.org/nb/a.ipynb", "busy:false"]


def test_a_failed_silent_restore_of_the_example_keeps_it(tmp_path):
    offline = _open_case(tmp_path, r"""
responses['ex.shell.html']={offline:true};
responses['example_climate_analysis.ipynb']={offline:true};
webOpenUrl('example_climate_analysis.ipynb',true);
""")
    assert offline[-1] == "miss" and "unnote" not in " ".join(offline)
    gone = _open_case(tmp_path, r"""
responses['ex.shell.html']={status:404,text:''};
responses['example_climate_analysis.ipynb']={status:404,text:''};
webOpenUrl('example_climate_analysis.ipynb',true);
""")
    assert gone[-1] == "unnote:example_climate_analysis.ipynb"


# ---- A repository's file is fetched and parsed once ----------------------

#: Cache Storage, as the page sees it: what is kept, and each look logged
_CACHES = r"""
var store={};
var caches={open:function(){return Promise.resolve({
  match:function(k){log.push('look:'+k.split('/')[3]);
    var t=store[k];
    return Promise.resolve(t==null?undefined
      :{text:function(){return Promise.resolve(t);}});},
  put:function(k,r){return r.text().then(function(t){store[k]=t;
    log.push('kept:'+k.split('/')[3]+':'+k.split('/')[4]);});},
  delete:function(k){delete store[k];return Promise.resolve(true);}});}};
window.crypto=globalThis.crypto;window.TextEncoder=TextEncoder;
window.__jvBuild='B1';
var RAW='https://raw.githubusercontent.com/o/r/main/nb/a.ipynb';
var KEPT='<div class="shell nbshell" data-nb="a">kept</div>';
"""

SHA = "0123456789abcdef0123456789abcdef01234567"


def test_a_listed_file_kept_before_opens_with_no_download_or_python(
        tmp_path):
    log = _open_case(tmp_path, _CACHES + r"""
RAWSHA[RAW]='@S@';
store[fcShellKey('@S@','a.ipynb')]=KEPT;
webOpenUrl(RAW,false);
""".replace("@S@", SHA), wait_ms=200)
    assert "mount:" + '<div class="shell nbshell" data-nb="a">kept</div>' \
        + ":" + "https://raw.githubusercontent.com/o/r/main/nb/a.ipynb" in log
    assert not [x for x in log
                if x.startswith(("fetch:", "parse:", "python"))], log
    assert not [x for x in log if x.startswith("left:")]


def test_a_kept_tab_whose_name_is_taken_goes_through_python(tmp_path):
    log = _open_case(tmp_path, _CACHES + r"""
APP.order=['a'];APP.shells={a:{path:'elsewhere/a.ipynb'}};
RAWSHA[RAW]='@S@';
store[fcShellKey('@S@','a.ipynb')]=KEPT;
store[fcKey('t',['@S@'])]='{"cells":[]}';
webOpenUrl(RAW,false);
""".replace("@S@", SHA), wait_ms=200)
    # its text was kept too: no download, only Python, the name taken
    assert not [x for x in log if x.startswith("fetch:")], log
    assert 'parse:a.ipynb:["a"]' in log
    assert ("mount:<python>:"
            "https://raw.githubusercontent.com/o/r/main/nb/a.ipynb") in log


def test_fetched_text_is_kept_under_git_s_own_name_for_it(tmp_path):
    import hashlib
    body = '{"cells": []}'
    git = hashlib.sha1(f"blob {len(body)}\0{body}".encode()).hexdigest()
    log = _open_case(tmp_path, _CACHES + r"""
parsed=KEPT;
responses['RAW?jvr=NOW']={status:200,text:BODY};
Date.now=function(){return 5;};
RAWSHA[RAW]='@S@';
webOpenUrl(RAW,false);
""".replace("@S@", SHA).replace("BODY", json.dumps(body))
        .replace("'RAW?jvr=NOW'", "RAW+'?jvr=5'"), wait_ms=200)
    # the listing's sha named bytes not held: fetched fresh past GitHub's
    # CDN, then filed under the sha of what came -- not the listing's --
    # and the tab Python made of them kept beside it
    assert ("fetch:https://raw.githubusercontent.com/o/r/main/nb/a.ipynb"
            "?jvr=5:no-store") in log
    assert f"kept:t:{git}" in log
    assert "kept:s:B1" in log
    assert git != SHA


def test_a_section_after_a_github_address_is_never_sent(tmp_path):
    """The parameter that gets past GitHub's CDN must go before the #section,
    which is never sent; otherwise a refresh of such an address reads the
    cached notebook. The #section stays in the name, which is what says the
    file is a notebook."""
    src = assets.app_js()
    raw = "https://raw.githubusercontent.com/o/r/main/n.ipynb"
    got = run_js(tmp_path, "Date.now=function(){return 5;};"
                 + lift_fn(src, "rawFetchUrl")
                 + lift_fn(src, "webFileName") + r"""
var R='RAW';
console.log(JSON.stringify({
  urls:[R,R+'#sec',R+'?a=1',R+'?a=1#sec',R+'#sec?x',
    'https://example.org/n.ipynb#sec'].map(rawFetchUrl),
  names:[R+'#sec',R+'?a=1#sec',R+'#sec?x',R+'#a/b',
    'https://h/a%23b.ipynb#sec','https://h/a%b.ipynb','https://h/d/#s'
    ].map(webFileName)}));
""".replace("RAW", raw))
    assert got["urls"] == [
        raw + "?jvr=5", raw + "?jvr=5#sec", raw + "?a=1&jvr=5",
        raw + "?a=1&jvr=5#sec", raw + "?jvr=5#sec?x",
        "https://example.org/n.ipynb#sec"]
    assert got["names"] == [
        "n.ipynb", "n.ipynb", "n.ipynb", "n.ipynb", "a#b.ipynb",
        "a%b.ipynb", "notebook.ipynb"]
    log = _open_case(tmp_path, _CACHES + r"""
Date.now=function(){return 5;};
webOpenUrl(RAW+'#sec',false);
""", wait_ms=200)
    assert ("fetch:https://raw.githubusercontent.com/o/r/main/nb/a.ipynb"
            "?jvr=5#sec:no-store") in log
    assert "parse:a.ipynb:[]" in log, log


def test_a_numbered_tab_is_not_kept(tmp_path):
    # Python numbered it because its name was taken: kept, it would come
    # back numbered when the name was free
    log = _open_case(tmp_path, _CACHES + r"""
APP.order=['a'];APP.shells={a:{path:'elsewhere/a.ipynb'}};
parsed='<div class="shell nbshell" data-nb="a-2">';
webOpenUrl(RAW,false);
""", wait_ms=200)
    assert "mount:" + '<div class="shell nbshell" data-nb="a-2">' + ":" \
        + "https://raw.githubusercontent.com/o/r/main/nb/a.ipynb" in log
    assert not [x for x in log if x.startswith("kept:s")], log


def test_only_a_listing_up_to_date_names_a_sha():
    src = assets.app_js()
    sha = lift_fn(src, "rpShaOf")
    assert "rt.listing.stale" in sha and "rt.r.kind!=='gh'" in sha
    assert "/^[0-9a-f]{40}$/" in sha
    # Reload and a pasted link name none (openPath, not rpOpenAt)
    web = lift_fn(src, "webOpenUrl")
    assert "var sha=RAWSHA[url]||'';delete RAWSHA[url];" in web
    # a hover fetches ahead, sharing the one download with the click
    assert "if(want&&FC_FETCHING[want]) return FC_FETCHING[want];" \
        in lift_fn(src, "fcFetch")
    shell = lift_fn(src, "rpShell")
    assert "addEventListener('pointerover'" in shell
    assert "rpPrefetch(rt,row.dataset.p)" in shell


def test_a_tab_put_back_behind_is_listed_when_first_shown():
    src = assets.app_js()
    lst = lift_fn(src, "rpList")
    assert "function rpList(rt,lazy,unseen)" in lst
    assert "if(unseen){rt.due=true;return;}" in lst
    op = lift_fn(src, "openRepo")
    assert "rpList(rt,o.lazy,o.behind&&!o.refresh);" in op
    # ...and never twice at once
    assert "else if(rt.busy&&!o.refresh){}" in op
    # Python starts for a tab put back behind as well
    assert op.index("webWarmPython()") < op.index("if(o.behind) renderTabs()")
    assert "if(nrt&&nrt.due&&!atHome) rpList(nrt,true);" \
        in lift_fn(src, "rtvBoot")


def test_the_workers_pictures_go_around_python_and_back_unchanged(tmp_path):
    """A notebook's pictures past 4 KB are set aside before Python reads the
    notebook and put back in the page it made. They are cut from the text,
    so nothing else in the notebook is written out again, and the page is
    Python's own, byte for byte."""
    import base64
    png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 40
                           ).decode()
    lines = [png[i:i + 76] + "\n" for i in range(0, len(png), 76)]
    nb = {"nbformat": 4, "nbformat_minor": 5,
          "metadata": {"big": 12345678901234567890, "f": 1.0},
          "cells": [
              {"cell_type": "markdown", "metadata": {}, "source":
               ['A quoted key: "image/png": "' + "A" * 5000 + '"']},
              {"cell_type": "code", "metadata": {}, "execution_count": 1,
               "source": ["plt.plot([1, 2])"], "outputs": [
                   {"output_type": "display_data",
                    "metadata": {"image/png": {"width": 600}},
                    "data": {"image/png": png,
                             "text/plain": ["<Figure>"]}}]},
              {"cell_type": "code", "metadata": {}, "execution_count": 2,
               "source": ["plt.plot([3, 4])"], "outputs": [
                   {"output_type": "display_data", "metadata": {},
                    "data": {"image/png": lines,
                             "text/plain": ["<Figure>"]}}]}]}
    text = json.dumps(nb, indent=1) + "\n" + " " * 70000   # past 64 KB
    worker = assets.load("js/web-worker.js")
    code = (worker[worker.index("var IMG_RE="):
                   worker.index("function setImagesAside")]
            + lift_fn(worker, "setImagesAside") + "\n"
            + lift_fn(worker, "putImagesBack") + "\n"
            + "const fs=require('fs');\n"
            + "const r=setImagesAside('n.ipynb',fs.readFileSync("
            + json.dumps(str(tmp_path / "n.ipynb")) + ",'utf8'));\n"
            + "fs.writeFileSync(" + json.dumps(str(tmp_path / "a.json"))
            + ",JSON.stringify(r));\n"
            + "console.log(JSON.stringify({n:r.kept.length}));\n")
    (tmp_path / "n.ipynb").write_bytes(text.encode("utf-8"))
    assert run_js(tmp_path, code) == {"n": 2}
    aside = json.loads((tmp_path / "a.json").read_bytes().decode("utf-8"))
    # only the two pictures went: the quoted key in the markdown and the
    # metadata object stayed, and the numbers were never rewritten
    assert png not in aside["text"] and "".join(lines) not in aside["text"]
    assert '"A quoted key: \\"image/png\\": \\"AAAA' in aside["text"]
    assert '"image/png": {\n' in aside["text"]
    assert "12345678901234567890" in aside["text"]
    assert '"f": 1.0' in aside["text"]
    small = web_parse("n.ipynb", aside["text"], "[]")
    (tmp_path / "small.html").write_bytes(small.encode("utf-8"))
    back = (worker[worker.index("var IMG_RE="):
                   worker.index("function setImagesAside")]
            + lift_fn(worker, "putImagesBack") + "\n"
            + "const fs=require('fs');\n"
            + "const r=JSON.parse(fs.readFileSync("
            + json.dumps(str(tmp_path / "a.json")) + ",'utf8'));\n"
            + "fs.writeFileSync(" + json.dumps(str(tmp_path / "out.html"))
            + ",putImagesBack(fs.readFileSync("
            + json.dumps(str(tmp_path / "small.html")) + ",'utf8'),r));\n"
            + "console.log('{}');\n")
    run_js(tmp_path, back)
    out = (tmp_path / "out.html").read_bytes().decode("utf-8")
    assert out == web_parse("n.ipynb", text, "[]")
    # ...and a small notebook, or a picture under 4 KB, is left alone
    worker_parse = worker[worker.index("self.onmessage"):]
    assert ("var aside=job.method==='parse'?setImagesAside("
            "String(job.name),text):null;") in worker_parse
    assert "if(aside) result=putImagesBack(String(result),aside);" \
        in worker_parse
