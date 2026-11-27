"""The canvas's tooltips and toasts are short.

Toasts are about eight words, tooltips say what a control does and its key,
and the rest is in Help (help.html, the canvas).

These run the canvas's own builders (the head's Layout pair and canvas
tools, a box's bar, Fit all, and the let-go wrapper every canvas tool
shares) with the DOM stood in for, and read what they say.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

STUBS = r"""
function fake(){return {kids:[],style:{},dataset:{},classList:{add:function(){},
  toggle:function(){},contains:function(){return false;}},
  setAttribute:function(){},appendChild:function(c){this.kids.push(c);},
  querySelector:function(){return fake();},addEventListener:function(){}};}
var document={createElement:function(){return fake();}};
var window={};
var BTN=[],TOAST=[];
function bic(){return '';}
function colBtn(icon,word,title,fn,cls){BTN.push({w:word,t:title,fn:fn});
  return fake();}
function colToast(m){TOAST.push(m);}
function colSetLayout(){} function colZoomStep(){} function colZoomAt(){}
function colArrange(){} function colMove(){} function colRemove(){}
function colAddNote(){} function colAttachCode(){} function colLinkCell(){}
function colEditNote(){} function colKey(n){return 'col::'+n;}
function colSettle(){} function colHold(){} function colExtent(){}
function colZoomLabel(){} function colScrollTo(){}
function colPaintMenu(){} function colShapeMenu(){} function colAnimMenu(){}
function colFurnAdd(){} function colModel(){} function colTextEdit(){}
function colItemNow(){return null;} function askText(){}
var COL_M=24,COL_ZFIT=0.05,COL_ZMAX=2;
"""


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    js = assets.deck_js()
    src = STUBS + "\n".join(lift_fn(js, n) for n in (
        "colIsCanvas", "colLetGo", "colClamp", "colHt", "colLayoutPair",
        "colCanvasTools", "colPlayDoors", "colBar", "colFitAll",
        # the text box's and shape's buttons, Animate, the head's two
        "colIsFurn", "colFurnDoorsOn", "colAnimDoor", "colFurnDoors",
        "colSayDoor")) \
        + "\n" + body
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def _words(s: str) -> int:
    return len([w for w in s.split() if w not in ("—", "-")])


def test_the_canvas_tooltips_and_toasts_are_short():
    out = _run(r"""
      var model={name:'c',layout:'canvas',items:[]};
      colLayoutPair(model);
      // the head's canvas tools, a box held as one is pressed
      var sh={_cv:{letGo:function(){return {on:true,k:'move'};}}};
      colCanvasTools(fake(),sh);
      BTN.filter(function(b){return b.w==='Out';})[0].fn();
      // a box's bar on the canvas, a cell's and a note's
      colBar(model,{id:'a',k:'cell'},true);
      colBar(model,{id:'b',k:'note'},true);
      // A text box's and a shape's, and the head's Add text and
      // Add a shape, on the canvas and in the feed
      colBar(model,{id:'t',k:'text',md:''},true);
      colBar(model,{id:'s',k:'shape',shape:'star'},true);
      colFurnDoors(fake(),model);
      colFurnDoors(fake(),{name:'c',items:[]});
      // Fit all with two boxes too far apart for even 5%
      colFitAll({vw:1000,vh:600,z:1,hts:{},plane:fake(),
        model:{items:[{id:'a',box:{x:0,y:0,w:464,h:200}},
                      {id:'b',box:{x:400000,y:0,w:464,h:200}}]},boxes:{}});
      console.log(JSON.stringify({btn:BTN.map(function(b){
        return [b.w,b.t];}),toast:TOAST}));
    """)
    tips = dict(out["btn"])
    for word, tip in out["btn"]:
        assert _words(tip) <= 12, (word, tip)
    for t in out["toast"]:
        assert _words(t) <= 10, t
    # what each still says
    assert "Ctrl+wheel" in tips["Out"] and "Ctrl+wheel" in tips["In"]
    assert "100%" in tips["100%"]
    assert "Ctrl+Z" in tips["Arrange"]
    # Play and Play options are among the head's canvas tools
    assert "reading order" in tips["Play"]
    assert "Play options" in tips
    for w in ("Earlier", "Later"):
        assert "order" in tips[w] and "stays put" in tips[w], tips[w]
    # every new button is a word with its icon, and says what it does
    words = [b[0] for b in out["btn"]]
    for w in ("Add text", "Add a shape", "Animate", "Colour", "Shape", "Edit"):
        assert w in words, w
    assert "plays" in tips["Animate"]
    assert out["toast"] == ["The box you were moving went back.",
                            "Some boxes are too far apart to show. "
                            "Try Arrange."]


def test_arranges_toast_is_short_too():
    """Arrange's toast is built from the count and whether a box was held
    (colArrange needs a whole canvas to run): about eight words either
    way"""
    arr = lift_fn(assets.deck_js(), "colArrange")
    assert ("colToast('Arranged '+list.length+' box'+(list.length===1?'':'es')"
            "\n      +(held?'; the box you were '+held+' went back first'"
            "\n        :' in columns, in their order')+'.'") in arr
    for said in ("Arranged 30 boxes in columns, in their order.",
                 "Arranged 30 boxes; the box you were moving went back "
                 "first."):
        assert _words(said) <= 11, said
