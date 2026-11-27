"""Rehearsals follow a rename, and each custom show keeps its own.

Rehearsal history is kept under the presentation's name, so a rename must
not orphan every run. A run says which custom show it played, so the
averages do not mix a 5-minute cut with the 45-minute talk. Run here,
lifted out of the deck as it ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

STUBS = """
var SCOPE='p',pres={name:'Talk',slides:[]},LS={},SHOW='';
function lsGet(k){return Object.prototype.hasOwnProperty.call(LS,k)?LS[k]:null;}
function lsSet(k,v){LS[k]=v;return true;}
var localStorage={removeItem:function(k){delete LS[k];}};
function activeCut(){return SHOW;}
function out(v){console.log(JSON.stringify(v));}
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join(lift_fn(src, f) for f in
                       ("rehKey", "rehRenamed", "rehShow", "rehRuns",
                        "rehStats"))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(STUBS + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_rename_takes_the_rehearsals_along():
    got = _run("""
      LS[rehKey()]=JSON.stringify([{total:300,s:{a:300}}]);
      rehRenamed('Talk','Seminar');pres.name='Seminar';
      out([rehStats().runs.length,lsGet('jvreh:p:Talk')]);""")
    assert got == [1, None]


def test_each_custom_show_is_averaged_on_its_own():
    got = _run("""
      LS[rehKey()]=JSON.stringify([
        {total:2700,s:{a:1500,b:1200}},          // the whole talk
        {total:300,s:{a:200,b:100},cut:'k1'}]);  // the short cut
      var whole=rehStats();SHOW='k1';var cut=rehStats();
      out([whole.runs.length,whole.by.a.mean,whole.other,
           cut.runs.length,cut.by.a.mean,cut.other]);""")
    assert got == [1, 1500, 1, 1, 200, 1]


def test_both_renames_and_the_recorder_are_wired():
    out = assets.deck_js()
    assert out.count("if(typeof rehRenamed==='function') rehRenamed(old,nm);"
                     ) == 2
    assert "if(sc) run.cut=sc;" in out
