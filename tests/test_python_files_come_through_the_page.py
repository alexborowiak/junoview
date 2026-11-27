"""Python's files come through the page, so they are kept offline.

Running code must not need the internet in an offline-first app. The
runner's frame is sandboxed (an opaque origin), so the service worker that
keeps Pyodide for offline use never sees what it fetches. The worker's
fetch and importScripts are wrapped (cbFileRelay): a file under the pinned
Pyodide address is asked of the page, which fetches it through its service
worker. Only that address is relayed (cbFileOk).

These run the shipped cbFileRelay and cbFileOk under the suite's JS
engine, the relay over a stand-in worker global.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

BASE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"


def _node(body: str):
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node as run
    return run(body)


RELAY = r"""
var sent=[],net=[],imported=[],listeners=[];
var self={
  fetch:function(u){net.push(String(u&&u.url||u));
    return Promise.resolve(new Response('net:'+u));},
  importScripts:function(){imported.push.apply(imported,arguments);},
  postMessage:function(m){sent.push(m);},
  addEventListener:function(k,f){if(k==='message') listeners.push(f);}
};
function answer(rid,o){o.type='file';o.rid=rid;
  listeners.forEach(function(f){f({data:o});});}
cbFileRelay([BASE]);
(async function(){
  var out={};
  /* a Pyodide file: asked of the page, answered with its bytes */
  var p=self.fetch(BASE+'pyodide.asm.wasm',{credentials:'same-origin'});
  out.asked=sent.map(function(m){return [m.type,m.url];});
  answer(sent[0].rid,{ok:true,body:new TextEncoder().encode('WASM').buffer,
    ct:'application/wasm'});
  var r=await p;
  out.got=[await r.text(),r.headers.get('Content-Type'),r.status];
  /* the page could not get it: the frame's own fetch, as before */
  p=self.fetch(BASE+'numpy.whl');
  answer(sent[1].rid,{ok:false,err:'offline'});
  out.fallback=await (await p).text();
  /* anything else is never asked of the page */
  out.pypi=await (await self.fetch('https://pypi.org/simple/x/')).text();
  out.post=await (await self.fetch(BASE+'x',{method:'POST'})).text();
  out.sent=sent.length;
  /* a script importScripts will want is fetched first, then handed over
     as a blob; one that was not primed goes as it was */
  var q=self.jvFiles.prime([BASE+'pyodide.js','https://elsewhere/x.js']);
  answer(sent[2].rid,{ok:true,body:new TextEncoder().encode('1').buffer});
  await q;
  self.importScripts(BASE+'pyodide.js','https://elsewhere/x.js');
  out.imported=imported.map(function(u){return u.slice(0,5);});
  out.primed=sent.length;
  out.net=net;
  console.log(JSON.stringify(out));
})();
"""


def test_the_worker_asks_the_page_for_pythons_files_only():
    src = assets.deck_js()
    got = _node(f"var BASE='{BASE}';\n" + lift_fn(src, "cbFileRelay") + RELAY)
    assert got["asked"] == [["file", BASE + "pyodide.asm.wasm"]]
    assert got["got"] == ["WASM", "application/wasm", 200]
    assert got["fallback"] == "net:" + BASE + "numpy.whl"
    assert got["pypi"] == "net:https://pypi.org/simple/x/"
    assert got["post"] == "net:" + BASE + "x"
    assert got["sent"] == 2
    assert got["imported"] == ["blob:", "https"]
    assert got["primed"] == 3          # the other address was never asked
    assert got["net"] == [BASE + "numpy.whl", "https://pypi.org/simple/x/",
                          BASE + "x"]


def test_the_page_fetches_only_under_the_pinned_address():
    src = assets.deck_js()
    # cbFileOk answers Plotly's one file too
    plotly = "var CB_PLOTLY='https://cdn.plot.ly/plotly-2.35.2.min.js';\n"
    got = _node(f"var CB_PY_BASE='{BASE}';\n" + plotly
                + lift_fn(src, "cbFileOk") + f"""
console.log(JSON.stringify([
  cbFileOk('{BASE}pyodide.asm.wasm'),
  cbFileOk('{BASE}numpy-1.26.4-cp312-cp312-pyodide_2024_0_wasm32.whl'),
  cbFileOk('{BASE}../../npm/evil.js'),
  cbFileOk('{BASE}x?y=1'),
  cbFileOk('{BASE}'),
  cbFileOk('https://cdn.jsdelivr.net/pyodide/v0.26.4/fullx/a'),
  cbFileOk('https://example.com/pyodide/v0.26.4/full/a'),
  cbFileOk('not a url'),
  cbFileOk('http://127.0.0.1:8731/api/notebook')]));
""")
    assert got == [True, True, False, False, False, False, False, False,
                   False]


def test_the_frame_and_the_page_pass_the_files_along():
    part = assets.load("js/deck/53c-code-run.js")
    # the relay runs in Python's worker before Pyodide does
    assert ("return '('+cbFileRelay+')('+JSON.stringify([CB_PY_BASE])+');\\n'"
            in part)
    assert ("await self.jvFiles.prime([BASE+'pyodide.js',BASE+'pyodide.asm.js']);"
            in part)
    assert "if(job&&job.type==='file') return;" in part
    # the frame names the worker going up, and hands the bytes down
    assert "tell({type:'file',rid:ev.data.rid,url:ev.data.url,key:key});" in part
    assert ("if(ws[job.key]) ws[job.key].postMessage(job,job.body?[job.body]:[]);"
            in part)
    # the page answers, through its own fetch (its service worker)
    assert "if(m.type==='file'){cbFileFor(R,m);return;}" in part
    assert "fetch(String(m.url),{mode:'cors',credentials:'omit'})" in part
    # and the frame is still sandboxed as it was
    assert "f.setAttribute('sandbox','allow-scripts');" in part
    assert "allow-same-origin" not in part
    # the web build's worker keeps what the page fetched from there
    sw = assets.load("js/sw.js")
    assert f"var PY = '{BASE}';" in sw
    assert "return u.indexOf(PY) === 0" in sw


def test_offline_says_which_language_needs_the_internet():
    part = assets.load("js/deck/53c-code-run.js")
    gap = "'\n" + " " * 16 + "+'"
    assert "Python works offline " + gap + "once it has run here online." in part
    assert "R is downloaded each " + gap + "session, so it needs one" in part
