"""Rehearsals follow a rename, and each file and custom show keeps its own.

Rehearsal history is kept under the presentation's name, so a rename must
not orphan every run. A run says which custom show it played, so the
averages do not mix a 5-minute cut with the 45-minute talk. A project's show
goes from file to file, and each file's part of it is a run of that file.
Run here, lifted out of the deck as it ships.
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
                        "rehStats", "rehSave", "rehMark", "rehSlideChanged",
                        "rehStart", "rehFileOn", "rehFileOff", "rehStop"))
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


SHOW = """
var rehOn,rehAt,rehSpent,rehSid,rehCut,rehLeft,cur=0,REH_KEEP=12,
  REH_MIN_SEC=30,NOW=1e12,said=[],PICKS='',folderPlay={show:'s1'};
Date.now=function(){return NOW;};
function folderPicks(){return PICKS;}
function ensureSids(){} function renderReh(){} function renderNotesPane(){}
function fmtMins(m){return m.toFixed(1)+' min';}
function toast(t){said.push(t);}
function file(n){return {name:n,slides:[{sid:n+'0'},{sid:n+'1'},{sid:n+'2'}]};}
/* sec seconds on the slide on screen, then on to slide i, of file d */
function on(sec,i,d){
  NOW+=sec*1000;
  if(d){rehFileOff();pres=d;cur=i;rehFileOn();}
  else {cur=i;rehSlideChanged();}
}
function end(sec){NOW+=sec*1000;rehStop();}
function had(n){return JSON.parse(LS['jvreh:p:'+n]||'[]').map(function(r){
  return [r.total,r.s,r.cut||''];});}
"""


def test_each_file_of_a_projects_show_is_its_own_rehearsal():
    got = _run(SHOW + """
      pres=file('A');rehStart();
      on(20,1);on(25,0,file('B'));on(30,1);
      on(5,1,file('A'));                 // back into A for a while
      on(10,1,file('B'));on(40,0,file('C'));
      end(100);                          // C: never left its first slide
      out([had('A'),had('B'),had('C'),said]);""")
    # the time on a file's last slide is its own, not the next one's
    assert got[0] == [[55, {"A0": 20, "A1": 35}, ""]]
    assert got[1] == [[75, {"B0": 30, "B1": 45}, ""]]
    assert got[2] == []
    assert got[3] == ["Rehearsal: 2.2 min, 4 slides"]


def test_a_projects_custom_show_is_not_the_whole_talk():
    got = _run(SHOW + """
      pres=file('A');PICKS=1;SHOW='k1';rehStart();on(20,1);
      PICKS=0;                           // the show is over by the time
      end(20);                           // its rehearsal is written
      SHOW='';rehStart();on(1,1);end(2); // a look at two slides
      var all=rehStats();
      out([had('A').map(function(r){return r[2];}),all.runs.length,
           all.other,said.length]);""")
    assert got == [["project:s1"], 0, 1, 1]


def test_both_renames_and_the_recorder_are_wired():
    out = assets.deck_js()
    assert out.count("if(typeof rehRenamed==='function') rehRenamed(old,nm);"
                     ) == 2
    assert "if(f.cut) run.cut=f.cut;" in out
