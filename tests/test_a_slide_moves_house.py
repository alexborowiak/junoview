"""A slide copied into another presentation brings its master and leaves its
clone ties behind.

Master and clone-set ids are m1 / c1 in every deck. A slide copied from deck
A (dark master m1, a clone of A's c1) and pasted into deck B must not wear
B's m1 or join B's c1, or the next edit to either would restyle, add or
delete the other's objects. Run here, lifted out of the deck as it ships.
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
function deep(o){return JSON.parse(JSON.stringify(o));}
function out(v){console.log(JSON.stringify(v));}
function needsPut(n){}
var DARK={name:'A look',bg:'#123',cmp:'c1',pos:'br'};
var STEP={name:'Step card',w:20,h:10,items:[{k:'rect',props:{bg:'#0af'}}]};
var CLIP={mast:'m1',annots:[
  {k:'text',text:'Results',x:10,y:10,w:30,h:9},
  {k:'rect',x:85,y:85,w:10,h:10,cmp:'c1',ci:0,cinst:'iA'}]};
var FROM={deck:'A',master:DARK,comp:STEP};
var pres;
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join(lift_fn(src, f) for f in
                       ("slideForThisDeck", "partMastBody", "cmpStore",
                        "mastStore", "nextCmpId", "nextMastId"))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lifted + "\n" + STUBS + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_master_comes_along_and_the_clone_ties_stay_behind():
    got = _run("""
      pres={name:'B',masters:{m1:{name:'B look',bg:'#fff'}},
            components:{c1:{name:'B logo',items:[]}},slides:[]};
      var cp=slideForThisDeck(CLIP,FROM);
      var m=pres.masters[cp.mast];
      out({mast:cp.mast,bg:m.bg,drawn:pres.components[m.cmp].name,
           ties:cp.annots.map(function(a){return a.cmp||null;}),
           bLogo:pres.components.c1.name});""")
    assert got["mast"] == "m2" and got["bg"] == "#123"   # A's dark master
    assert got["drawn"] == "Step card"     # with A's set, under a new id
    assert got["ties"] == [None, None]     # no longer one of B's c1
    assert got["bLogo"] == "B logo"        # B's own set untouched


def test_the_same_master_already_here_is_worn_not_copied_again():
    got = _run("""
      pres={name:'B',masters:{m1:{name:'B look',bg:'#fff'}},slides:[]};
      var a=slideForThisDeck(CLIP,FROM),b=slideForThisDeck(CLIP,FROM);
      out([a.mast,b.mast,Object.keys(pres.masters).length,
           Object.keys(pres.components).length]);""")
    assert got == ["m2", "m2", 2, 1]


def test_no_master_there_means_none_here_rather_than_a_stranger_s():
    got = _run("""
      pres={name:'B',masters:{m1:{name:'B look',bg:'#fff'}},slides:[]};
      out(slideForThisDeck(CLIP,{deck:'A',master:null}).mast||null);""")
    assert got is None


def test_the_copy_records_where_it_came_from_and_paste_reads_it():
    out = assets.deck_js()
    assert "    return {deck:pres.name,master:sm?deep(sm):null," in out
    assert ("    if(slideClipFrom&&slideClipFrom.deck!==pres.name){\n"
            "      src=slideForThisDeck(slideClip,slideClipFrom);\n"
            # its links to slides go to the slides that came along, or go
            "      linksOfSlides([src]);") in out
