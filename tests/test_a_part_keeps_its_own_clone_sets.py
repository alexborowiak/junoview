"""A linked presentation's clone sets stay its own.

Clone-set ids are 'c1', 'c2' in every deck, so linking a part into a talk
could merge two unrelated sets with the same id: recolouring the talk's logo
would delete or alter the part's locked objects, the part would count as
"changed here" and stop updating, and its master would draw the talk's logo.

A part's sets come in under the part's own ids ("<section>~c1") with their
definitions, and go home bare. Run here, lifted out of the deck as it
ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import (
    along_js,
    js_engine,
    lift_fn,
    lift_var,
    parts_js,
    refs_js,
    shapes_js,
)
from junoview import assets

FNS = ("partCopies", "partLockAnnot", "lockMode", "partMasters",
       "partMastBody", "partCmpId", "partCmpOwn",
       "partCmps", "partMastersPrune", "partUnlockAnnot", "partWriteBack",
       "partLook", "partEditable",
       "partAlong",
       "mastStore", "nextMastId", "cmpStore", "cmpInstances", "cmpPush",
       "cmpSyncAll", "cmpLinks", "cmpHasPlace", "cmpOwn", "cmpMark",
       "cmpCarry", "cmpCarries",
       "cmpGroupOf", "cmpFineGroupOf", "cmpPlaceOne", "cmpShift", "cmpSeed",
       "cmpLookOf", "cmpCopyField", "mastContent", "mastPlace",
       "mastSynth")
VARS = ("MATCH_PROPS", "CMP_SKIP", "CMP_FIELDS", "CMP_FINE_FIELDS",
        "CMP_OWN", "CMP_LOOK", "CMP_EDGES", "CMP_NOT_COPIED")
STUBS = """
var partState={},cur=-1,stage=null,pres,SAVED=null,LINK={deck:'Methods',edit:1};
function nextAnimOrder(){return 1;}function refStripEq(){}
function retieAfter(){}function cmpRepaint(){}
function markDirty(){}function refresh(){}function lnkApply(){}
function deep(o){return JSON.parse(JSON.stringify(o));}
function lineDrawn(layer,s,a){return a;}
function partLink(){return LINK;}
function partSource(){return METHODS;}
function partReaches(){return false;}
function draftSet(n,j){SAVED=JSON.parse(j);return true;}
function deckMetaSet(){}function deckHomeOf(){return '';}
function out(v){console.log(JSON.stringify(v));}
var METHODS={name:'Methods',
  components:{c1:{name:'Step card',w:30,h:30,links:['fill','size'],
    items:[{k:'text',props:{bg:'#00f'},rel:{x:0,y:0,w:1,h:.3}},
           {k:'rect',props:{bg:'#00f'},rel:{x:0,y:.4,w:.5,h:.6}},
           {k:'rect',props:{bg:'#00f'},rel:{x:.5,y:.4,w:.5,h:.6}}]}},
  masters:{m1:{name:'Methods look',bg:'#eef',cmp:'c1',pos:'br'}},
  slides:[{sid:'x1',mast:'m1',annots:[
    {k:'text',text:'Step 1',x:10,y:10,w:30,h:9,bg:'#00f',cmp:'c1',ci:0,cinst:'iM'},
    {k:'rect',x:10,y:22,w:15,h:18,bg:'#00f',cmp:'c1',ci:1,cinst:'iM'},
    {k:'rect',x:25,y:22,w:15,h:18,bg:'#00f',cmp:'c1',ci:2,cinst:'iM'}]}]};
pres={name:'Talk',
  components:{c1:{name:'Logo',w:10,h:10,links:['fill','size'],
    items:[{k:'rect',props:{bg:'#f00'},rel:{x:0,y:0,w:1,h:1}}]}},
  slides:[
   {annots:[{k:'rect',x:85,y:85,w:10,h:10,bg:'#f00',cmp:'c1',ci:0,cinst:'iA'}]},
   {annots:[{k:'rect',x:85,y:85,w:10,h:10,bg:'#f00',cmp:'c1',ci:0,cinst:'iB'}]}]};
/* Add a presentation, as partApply does it */
var fresh=partCopies(METHODS,'sP');
partMasters(fresh,METHODS.masters,'sP');partCmps('sP',fresh,METHODS);
pres.slides=pres.slides.concat(fresh);
var sigAtAdd=partSig(partSlides('sP'),pres.masters);
LINK.sig=sigAtAdd;
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = shapes_js() + refs_js() + along_js() + parts_js() + "\n".join(
        [lift_var(src, v) for v in VARS] + [lift_fn(src, f) for f in FNS])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lifted + "\n" + STUBS + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_part_s_set_comes_in_under_the_part_s_own_id():
    got = _run("""
      out({ids:pres.slides[2].annots.map(function(a){return a.cmp;}),
           def:!!pres.components['sP~c1'],
           talk:cmpInstances('c1').map(function(g){return g.si;}),
           mast:pres.masters[pres.slides[2].mast].cmp});""")
    assert got == {"ids": ["sP~c1"] * 3, "def": True, "talk": [0, 1],
                   "mast": "sP~c1"}


def test_editing_the_talk_s_clone_leaves_the_part_alone():
    got = _run("""
      pres.slides[0].annots[0].bg='#0a0';
      cmpPush('c1',0,'iA',true);
      out({part:pres.slides[2].annots.map(function(a){
             return [a.bg,a.w,a.h];}),
           other:pres.slides[1].annots[0].bg,
           changed:partSig(partSlides('sP'),pres.masters)!==sigAtAdd});""")
    assert got["part"] == [["#00f", 30, 9], ["#00f", 15, 18], ["#00f", 15, 18]]
    assert got["other"] == "#0a0"          # the talk's own clone still follows
    assert got["changed"] is False


def test_the_part_s_master_draws_the_part_s_own_set():
    got = _run("out(mastSynth(pres.masters[pres.slides[2].mast]).annots"
               ".map(function(a){return a.k;}));")
    assert got == ["text", "rect", "rect"]   # the step card, not the logo


def test_edits_made_here_go_home_under_the_bare_id():
    got = _run("""
      pres.sections={sP:{link:LINK}};
      pres.slides[2].annots[0].text='Step one';     // edited in the talk
      partWriteBack('sP');
      out({ids:SAVED.slides[0].annots.map(function(a){return a.cmp;}),
           def:Object.keys(SAVED.components||{}),
           mast:SAVED.masters[SAVED.slides[0].mast].cmp,
           masters:Object.keys(SAVED.masters).length});""")
    assert got["ids"] == ["c1"] * 3
    assert got["def"] == ["c1"]
    assert got["mast"] == "c1"
    assert got["masters"] == 1          # matched to its own master, no copy


def test_an_unworn_part_set_is_pruned_with_its_masters():
    got = _run("""
      pres.slides=pres.slides.slice(0,2);delete pres.masters;
      partMastersPrune();
      out(Object.keys(pres.components));""")
    assert got == ["c1"]
