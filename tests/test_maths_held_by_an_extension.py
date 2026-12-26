"""jvMath.all() waits for what MathJax has begun and not yet set.

An equation that needs an extension (\\color, \\cancel) makes MathJax throw a
retry: its element is marked done immediately, and is set once the extension
has loaded. all() must not report done while such an element is waiting, or an
export made meanwhile contains the TeX; settle() must likewise not tell a
caller about to clone such an element that it can.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import ASSETS, js_engine, lift_fn

APP_JS = (ASSETS / "js" / "app.js").read_text(encoding="utf-8")
#: the jvMath block: app.js has another now() and another settle() above it
MATHS = APP_JS[APP_JS.index("  var jvMath=(function(){"):
               APP_JS.index("  window.jvMath=jvMath;")]


def _run(body: str) -> list:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) here")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


STUBS = """
var document={},noop=function(){},gen=0,allDone=false,ready=true,running=null,held=[],
  out=[],waiting=[],MathJax={},finds=[],io=null,soonQ=[];
function pendingIn(){return waiting;}
function inClosedRaw(){return false;}
function ensure(){return Promise.resolve();}
function isPending(e){return waiting.indexOf(e)>=0;}
function eqs(){return 1;}
function mark(els){waiting=waiting.filter(function(e){return els.indexOf(e)<0;});}
function pump(){} function idleLater(){} function keptGlyphs(){}
function resume(){out.push('set');}
"""
FNS = "\n".join(lift_fn(MATHS, f) for f in ("within", "idle", "now", "all",
                                            "settle"))


def test_all_waits_for_an_extension():
    got = _run(STUBS + FNS + """
var rel,el={isConnected:true,contains:function(x){return x===el;}};
waiting=[el];
MathJax.typeset=function(){var e=new Error('retry');
  e.retry=new Promise(function(r){rel=r;});throw e;};
out.push('settled '+settle(el));          // begun: not set
out.push('pending '+waiting.length);
out.push('again '+settle(el));            // and not set yet
out.push('other '+settle({contains:function(){return false;}}));
all().then(function(){out.push('all '+allDone);});
setTimeout(function(){out.push('tick');rel();},20);
setTimeout(function(){out.push('then '+settle(el)+' '+held.length);
  console.log(JSON.stringify(out));},120);
""")
    assert got == ["settled false", "pending 0", "again false", "other true",
                   "tick", "set", "all true", "then true 0"]


def test_all_with_nothing_waiting_is_done_at_once():
    got = _run(STUBS + FNS + """
all();out.push(allDone);
running=new Promise(noop);                 // one that never comes
all(null,30).then(function(){out.push('let go');
  console.log(JSON.stringify(out));});
""")
    assert got == [True, "let go"]
