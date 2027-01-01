"""A save of the project's file waits for the one that is out.

Two writes in flight carry the same revision, and the second is refused. The
window would be colliding with itself: Save pressed while the autosave is on
its way said that another window had saved too, and could keep a second copy
of the file under "(other window)".

These run the shipped functions, lifted out of the assembled editor, with the
server and the timers stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var
from test_a_new_deck_never_edited_stays_out_of_the_file import (
    FNS,
    PRELUDE,
    VARS,
)

SCENARIO = """
var conflicts=[];docToastOnce=function(m){conflicts.push(m);};
function deck(n,x){return {name:n,slides:[{layout:'blank',annots:[
  {k:'text',x:x,text:n}]}]};}
function xs(){return calls.map(function(c){
  return c.presentations[0].slides[0].annots[0].x;});}
function edit(x){pres.slides[0].annots[0].x=x;markDirty(true);}
async function turn(){for(var j=0;j<40;j++) await Promise.resolve();}
function reset(){
  calls=[];toasts=[];snaps=[];conflicts=[];hold=null;
  projSaving=null;projSaveNext=null;
  projectRev=1;projectPres=[deck('talk',1)];
  pres=deep(projectPres[0]);source='saved';
}
(async function(){
  var r={},go;

  /* Save pressed twice while the autosave is out */
  reset();edit(2);
  hold=new Promise(function(f){go=f;});
  var auto=saveToProject(true);
  edit(3);
  var a=saveToProject(false),b=saveToProject(false);
  edit(4);await turn();
  r.held=[calls.length,snaps.length];
  hold=null;go({rev:2});
  r.said=await Promise.all([auto,a,b]);
  r.sent=[xs(),calls.map(function(c){return c.rev;})];
  r.after=[source,saveKind,snaps,conflicts,toasts.length,
    projSaving,projSaveNext];

  /* an autosave asked for behind a Save is that Save */
  reset();edit(5);
  hold=new Promise(function(f){go=f;});
  saveToProject(true);
  var c=saveToProject(false),d=saveToProject(true,true);
  hold=null;go({rev:2});await Promise.all([c,d]);
  r.both=[calls.length,saveKind];

  /* the consolidation still being put together gives way */
  reset();edit(6);
  var idle=[],built=consolidateSliced;
  consolidateSliced=function(l){return new Promise(function(f){
    idle.push(function(){f({body:l,whole:l});});});};
  var whole=saveToProject(true,true);
  edit(7);
  var s=saveToProject(false);
  idle.forEach(function(f){f();});
  await Promise.all([whole,s]);
  consolidateSliced=built;
  r.gave=[xs(),source];

  /* an answer the window could not deal with: that write is over too */
  reset();edit(8);
  projClash=function(){throw new Error('a fault');};
  hold=new Promise(function(f,no){go=no;});
  var bad=saveToProject(true).catch(function(){return 'threw';});
  var next=saveToProject(false);
  hold=null;go({status:409,data:{presentations:[]}});
  r.over=[await bad,await next,xs(),source,projSaving,projSaveNext];
  console.log(JSON.stringify(r));
})();
"""


def test_save_waits_for_the_write_that_is_out_and_then_writes_the_newest():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([PRELUDE] + [lift_var(src, v) for v in VARS]
                     + [lift_fn(src, f) for f in FNS] + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        out = subprocess.run([*cmd, str(p)], capture_output=True, text=True,
                             encoding="utf-8", env=env, timeout=60)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    # nothing goes out beside the autosave
    assert got["held"] == [1, 0]
    assert got["said"] == [True, True, True]
    # two presses are one write, of the words typed since, at the revision
    # the autosave came back with
    assert got["sent"] == [[2, 4], [1, 2]]
    assert got["after"] == ["saved", "manual", ["saved"], [], 1, None, None]
    assert got["both"] == [2, "manual"]
    assert got["gave"] == [[7], "saved"]
    assert got["over"] == ["threw", True, [8, 8], "saved", None, None]
