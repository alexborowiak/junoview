"""jvMath.all() waits for what MathJax has begun and not yet set.

An equation that needs an extension (\\color, \\cancel) makes MathJax throw a
retry: its element is marked done immediately, and is set once the extension
has loaded. all() must not report done while such an element is waiting, or an
export made meanwhile contains the TeX; settle() must likewise not tell a
caller about to clone such an element that it can.

A cell that names something for the formulas after it (\\newcommand) is set
before the rest of its notebook, whichever part is read first.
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
  out=[],waiting=[],named=[],MathJax={},finds=[],io=null,soonQ=[];
function $$(){return named.filter(isPending);}
function pendingIn(){return waiting;}
function inClosedRaw(){return false;}
function ensure(){return Promise.resolve();}
function isPending(e){return waiting.indexOf(e)>=0;}
function eqs(){return 1;}
function mark(els){waiting=waiting.filter(function(e){return els.indexOf(e)<0;});}
function pump(){} function idleLater(){} function keptGlyphs(){}
function resume(){out.push('set');}
"""
FNS = "\n".join(lift_fn(MATHS, f) for f in (
    "within", "idle", "namesOf", "pass", "now", "all", "settle"))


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


def test_a_cell_that_names_something_is_set_before_the_rest():
    """reading begins at the last cell: the names come first, each cell of
    them in a pass of its own and the second once the first's extension is
    there, and a later batch does not ask for them again"""
    got = _run(STUBS + FNS + """
var sh={},rel,held1=true;
function cell(n){return {n:n,isConnected:true,closest:function(){return sh;},
  contains:function(x){return x===this;}};}
var a=cell('a'),b=cell('b'),y=cell('y'),z=cell('z');
waiting=[a,b,y,z];named=[a,b];
MathJax.typeset=function(els){
  out.push(els.map(function(e){return e.n;}).join('+'));
  if(held1){held1=false;var e=new Error('retry');
    e.retry=new Promise(function(r){rel=r;});throw e;}};
out.push(now([b,z]),waiting.length);
rel();
running.then(function(){
  out.push(now([y]),waiting.length);
  console.log(JSON.stringify(out));});
""")
    assert got == ["a", False, 1, "set", "b", "z", "y", True, 0]
