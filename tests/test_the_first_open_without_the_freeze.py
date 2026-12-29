"""The editor's first open, without the freeze.

The first deck open of a session used to be one long task (337-414 ms at
1366 x 657 at 4x CPU, against 52-93 ms for later opens): the editor's tools
wired, the page behind made inert, the ribbon's first fit (the editor's
first layout, then its rungs), the strip and the slide.

Now the tools are wired at idle once the editor is here (EDITOR_TOOLS,
editorToolsIdle), every open into the editor is a light one (the page
behind, the keyboard and the address after the first frame), and the first
open draws the slide before the ribbon's first fit and the strip's first
rows, each in a task of its own.

These run the idle queue and the ribbon's held first fit, lifted out of the
assembled editor, with what they call stubbed.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def _tools(deck: str) -> tuple[str, list[str]]:
    body = deck.split("  var EDITOR_TOOLS=[")[1].split("}];\n")[0]
    names = re.findall(r"^\s+(\w+)\(", body, re.M)
    return "var EDITOR_TOOLS=[" + body + "}];\n", names


def test_the_tools_are_wired_at_idle_once_each_in_their_order():
    deck = assets.deck_js()
    tools, names = _tools(deck)
    assert names[0] == "renderLayoutPicker" and names[-1] == "applyRibbonPrefs"
    assert len(names) > 40
    stubs = "".join(
        f"function {n}(){{calls.push('{n}');"
        f"if(THROW==='{n}'){{THROW='';throw new Error('boom');}}}}\n"
        for n in set(names))
    out = _run("\n".join([
        "var calls=[],I=[],THROW='',left=0;",
        "function rbnCurrentId(){return 'default';}",
        "var window={requestIdleCallback:function(f){I.push(f);}};",
        "function idle(){var f=I.shift();if(f) f({timeRemaining:function(){"
        "return left;}});}",
        stubs, tools,
        "var editorToolsAt=0,editorToolsReady=false;",
        lift_fn(deck, "initEditorTools"),
        lift_fn(deck, "editorToolsIdle"),
        """
var r={};
/* one chunk per idle moment when the moment is short */
editorToolsIdle();
idle();idle();
r.two=[calls.length>0,editorToolsReady,I.length];
var afterTwo=calls.length;
/* the open comes first: the rest, now, each once */
initEditorTools();
r.open=[editorToolsReady,calls.length];
/* the idle callback still queued does nothing */
idle();
r.after=[calls.length,I.length];
r.calls=calls;r.afterTwo=afterTwo;
/* a fresh queue: a step that throws is reported, and the rest come at
   the next idle moment */
calls=[];editorToolsAt=0;editorToolsReady=false;THROW='animBoot';
editorToolsIdle();
var thrown=null;
for(var k=0;k<20&&I.length;k++){try{idle();}catch(e){thrown=e.message;}}
r.thrown=[thrown,editorToolsReady,calls.indexOf('applyRibbonPrefs')>=0,
  calls.indexOf('animCfgBoot')>=0];
/* a long idle moment runs several chunks */
calls=[];editorToolsAt=0;editorToolsReady=false;left=50;
editorToolsIdle();idle();
r.long=[editorToolsReady,calls.length,I.length];
console.log(JSON.stringify(r));
"""]))
    # two short idle moments: two chunks, not done, the next one asked for
    assert out["two"] == [True, False, 1]
    assert 0 < out["afterTwo"] < len(names)
    # the open finished it: every step once, in the order the list gives
    assert out["open"] == [True, len(names)]
    assert out["calls"] == names
    assert out["after"] == [len(names), 0]
    # a step that throws: the error is not lost, its chunk stops there and
    # every later chunk still comes
    assert out["thrown"] == ["boom", True, True, False]
    assert out["long"] == [True, len(names), 0]


_FIT = """
var calls=[],R=[],T=[],fits=0,ribbonFitStats={fits:0};
var cls={};
var bar={classList:{add:function(c){cls[c]=1;},remove:function(c){delete cls[c];},
  contains:function(c){return !!cls[c];}}};
function $(s){return s==='#edit-tools'?bar:null;}
var requestAnimationFrame=function(f){R.push(f);};
setTimeout=function(f){T.push(f);};
var zoomHold=0,zoomOwed=false,modeSwitching=false;
var ribbonFitHold=false,ribbonFitOwed=false,ribbonFitLater=false;
function applyZoom(){}
function fitEditRibbon(){if(ribbonFitHold){ribbonFitOwed=true;return;}
  fits++;ribbonFitStats.fits++;}
var plan=null,deckEl={hidden:false},pres={name:'Talk'};
function learnIdOf(){return '';}
function setUIModeRun(m,outer){plan(m,outer);}
function frame(){var r=R.splice(0);r.forEach(function(f){f();});}
function tasks(){var t=T.splice(0);t.forEach(function(f){f();});}
"""


def test_the_first_fit_comes_after_the_slide_s_frame():
    deck = assets.deck_js()
    body = "\n".join([_FIT] + [lift_fn(deck, f) for f in (
        "ribbonFitRelease", "ribbonFitAfterFrame", "ribbonFitShow",
        "setUIMode")] + ["""
var r={};
/* the switch, as setUIModeRun does it on a light first open: the fit is
   held past the switch, the group pass after the slide only notes it */
plan=function(m,outer){
  fitEditRibbon();
  if(outer&&!ribbonFitStats.fits) ribbonFitAfterFrame();
  fitEditRibbon();
};
setUIMode('edit');
r.switched=[fits,!!cls['rbn-unfit'],ribbonFitHold,ribbonFitLater];
frame();
r.frame=[fits,!!cls['rbn-unfit']];
tasks();
r.after=[fits,!!cls['rbn-unfit'],ribbonFitHold,ribbonFitLater];
/* every later open fits in the switch, as before */
plan=function(m,outer){
  fitEditRibbon();
  if(outer&&!ribbonFitStats.fits) ribbonFitAfterFrame();
  else if(outer) ribbonFitRelease();
};
setUIMode('edit');
r.later=[fits,R.length,T.length];
/* a second switch before the deferred fit: it fits then and shows the
   row; the deferred task finds nothing left to do */
fits=0;ribbonFitStats.fits=0;
plan=function(m,outer){fitEditRibbon();
  if(outer&&!ribbonFitStats.fits) ribbonFitAfterFrame();
  else if(outer) ribbonFitRelease();};
setUIMode('edit');
r.first2=[fits,!!cls['rbn-unfit']];
ribbonFitStats.fits=1;   /* as if fitted elsewhere meanwhile */
setUIMode('edit');
r.second=[fits,!!cls['rbn-unfit'],ribbonFitLater];
frame();tasks();
r.deferredAfter=[fits];
console.log(JSON.stringify(r));
"""])
    out = _run(body)
    # nothing fitted in the switch; the row is hidden, the hold kept
    assert out["switched"] == [0, True, True, True]
    # the slide's frame is drawn with the row still hidden
    assert out["frame"] == [0, True]
    # then, in a task of its own, the one fit and the row shown
    assert out["after"] == [1, False, False, False]
    # from then on the switch fits as it always did, nothing deferred
    assert out["later"] == [2, 0, 0]
    assert out["first2"] == [0, True]
    assert out["second"] == [1, False, False]
    assert out["deferredAfter"] == [1]


def test_every_open_into_the_editor_is_light_and_the_slide_comes_first():
    deck = assets.deck_js()
    od = lift_fn(deck, "openDeck")
    assert "if(toEdit) deckOpenLight=true;" in od
    assert "finally {deckOpenLight=light0;}" in od
    run = lift_fn(deck, "setUIModeRun")
    assert "if(outer&&light&&!ribbonFitStats.fits) ribbonFitAfterFrame();" \
        in run
    light = ("if(editing&&light&&!filmRows.size){\n"
             "        if(typeof shtRender==='function') shtRender();\n"
             "        deckAfterFrame(")
    assert light in run
    # whether the sheet bar is up, which the stage's height depends on, is
    # settled before the slide's fit, not with the strip; its tabs and what
    # the ribbon shows for the deck's folder are drawn with it, so neither
    # moves a frame after the slide is drawn
    assert "if(shtShow()) return;" in lift_fn(deck, "shtRender")
    assert run.index(light) < run.index("if(!creating) renderSlide();")
    mode = lift_fn(deck, "setUIMode")
    assert "if(ribbonFitHold&&!ribbonFitLater) ribbonFitRelease();" in mode
    css = assets.load("css/deck.css")
    assert ".edit-tools.ribbon.rbn-unfit>*{visibility:hidden;}" in css
    # the idle queue starts with the boot, before the editor says it is up
    boot = assets.load("js/deck/99-boot.js")
    assert boot.index("  editorToolsIdle();") < boot.index(
        "window.SemApp.deckBooted();")
