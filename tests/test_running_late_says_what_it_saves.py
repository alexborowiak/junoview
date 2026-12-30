"""Running late says what it saves.

A slide's time is this show's rehearsal mean, else its target; behind is the
clock against the plan by this slide; Just enough is the fewest optional
slides ahead, longest first, that cover how far behind you are, and skips
only those. The browser half drives it
(test_running_late_says_what_it_saves_in_a_browser).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _run(src: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _lift(*names: str) -> str:
    js = assets.deck_js()
    return "\n".join(lift_fn(js, n) for n in names) + "\n"


def test_just_enough_is_the_fewest_longest_first():
    src = _lift("lateEnough") + (
        "var L=[{i:1,sec:120},{i:3,sec:30},{i:4,sec:90},{i:6,sec:0}];\n"
        "function ix(r){return r&&[r.pick.map(function(x){return x.i;}),"
        "r.sec];}\n"
        "console.log(JSON.stringify([ix(lateEnough(L,140)),"
        "ix(lateEnough(L,100)),ix(lateEnough(L,20)),"
        "ix(lateEnough(L,400)),ix(lateEnough([{i:2,sec:50}],40)),"
        "ix(lateEnough(L,-60))]));\n")
    a, b, c, d, e, f = _run(src)
    assert a == [[1, 4], 210]     # 120 is not enough; + the 90
    assert b == [[1], 120]
    assert c is None              # under half a minute behind: nothing
    assert d is None              # all of them: that is Running late itself
    assert e is None              # the only one: the same
    assert f is None              # ahead


def test_running_late_is_there_only_with_optional_slides():
    src = ("var lateFrom=-1,pres={slides:[{},{}]};\n" + _lift("lateCan")
           + "var a=lateCan();pres.slides[1].opt=1;var b=lateCan();\n"
           # on, it stays for turning off
           "pres.slides=[{}];lateFrom=0;\n"
           "console.log(JSON.stringify([a,b,lateCan()]));\n")
    assert _run(src) == [False, True, True]


def test_the_names_and_the_clock():
    src = "function slideNo(i){return i+1;}\n" + _lift(
        "lateNames", "lateClock") + (
        "console.log(JSON.stringify([lateNames([{i:6}]),"
        "lateNames([{i:1},{i:4}]),lateNames([{i:1},{i:4},{i:8}]),"
        "lateClock(210),lateClock(59.6),lateClock(-3)]));\n")
    assert _run(src) == ["slide 7", "slides 2 and 5", "slides 2, 5 and 9",
                         "3:30", "1:00", "0:00"]


DECKSRC = (
    "var mode='view',cur=0,lateFrom=-1,lateOnly=null,presStart=1000,"
    "presPaused=0,presPauseAt=0;\n"
    "var NOW=1000+200000;Date.now=function(){return NOW;};\n"
    "function activeCut(){return '';}function slideIsAlt(){return false;}\n"
    "function slideNo(i){return i+1;}\n"
    "function inCut(){return true;}\n"
    "function slideGoal(sl){return sl.goal||0;}\n"
    "function rehStats(){return {by:{b:{n:2,mean:100}}}};\n"
    "function slideSkipped(i){var sl=pres.slides[i];"
    "return !!(lateFrom>=0&&i>lateFrom&&sl.opt&&(!lateOnly||lateOnly[i]));}\n"
    "var pres={slides:[{goal:1},{opt:1,goal:2},{goal:1},{opt:1,goal:0.5},"
    "{opt:1,goal:1.5,sid:'b'},{goal:1},{opt:1}]};\n")


def test_what_it_says_from_targets_and_rehearsals():
    src = DECKSRC + _lift(
        "lateAhead", "planSoFar", "lateBehind", "lateEnough", "lateClock",
        "lateNames", "lateSays", "shownSlides", "presElapsedSec",
        "presNow") + (
        "var presFrom=0;var off=lateSays();\n"
        "lateFrom=0;lateOnly={1:1,4:1};var on=lateSays();\n"
        "console.log(JSON.stringify([off.saves,off.behind,"
        "off.enough&&off.enough.pick.map(function(x){return x.i;}),"
        "on.saves,on.enough]));\n")
    saves, behind, pick, on_saves, on_enough = _run(src)
    # slide 5's rehearsals (100 s) win over its target (90 s); slide 7 has
    # neither, so "at least"
    assert saves == ("4 optional slides ahead, saves at least 4:10")
    # 200 s on the clock against slide 1's 60 s target
    assert behind == "you’re 2:20 behind"
    assert pick == [1, 4]
    # on, just enough: what the two it skips saved, and no suggestion
    assert on_saves == "saved 3:40"
    assert on_enough is None


def test_each_file_of_a_projects_show_has_its_own_plan():
    """One clock runs over the whole of a project's show. How far behind the
    second file is, is asked of the time that file has had."""
    src = DECKSRC + _lift(
        "planSoFar", "lateBehind", "shownSlides", "presElapsedSec",
        "presNow", "presTimerStart", "presFileOff", "presFileOn") + (
        "var presFrom,presHad,out=[],A={name:'A',slides:[{goal:3}]},"
        "B={name:'B',slides:[{goal:1},{goal:1}]};\n"
        "function at(sec,to,i){NOW=1000+sec*1000;"
        "if(to&&to!==pres){presFileOff();pres=to;presFileOn();}"
        "cur=i||0;out.push(lateBehind());}\n"
        "NOW=1000;pres=A;presTimerStart();\n"
        "at(170);at(200,B);at(290,B,1);"      # A had 200 s, B 90 of 120
        "at(300,A);at(310,B,1);\n"           # back to A for 10 s
        "presTimerStart();out.push(lateBehind());\n"   # Reset
        "console.log(JSON.stringify(out));\n")
    assert _run(src) == [-10, -60, -30, 20, -20, -120]


def test_the_doors():
    html = assets.load("html/deck.html")
    assert 'id="talk-late-note" role="status" hidden' in html
    assert 'id="talk-late-enough" hidden' in html
    js = assets.deck_js()
    sync = lift_fn(js, "syncLateButton")
    assert "var say=(mode==='view')?lateSays()" in sync
    assert "var t='Skip just '+lateNames(say.enough.pick)" in sync
    run = lift_fn(js, "runLate")
    assert "lateOnly={};" in run
    # the presenter view: its readout and its button, on the same verbs
    assert "'<span class=\"jvp-saves\" id=\"jvp-saves\"></span>'" in js
    assert "runLate(msg.only&&msg.only.length?true:lateFrom<0,msg.only);" \
        in js
    assert "if(typeof syncLateButton==='function') syncLateButton();" in \
        lift_fn(js, "presenterSync")
    # the Talk panel keeps the note current while it is open
    assert "lateTick=setInterval(function(){" in lift_fn(js, "syncTalk")
