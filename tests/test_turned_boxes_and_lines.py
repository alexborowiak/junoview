"""A turned object is measured by its own box, and a line turns by its
points.

The geometry runs here, lifted out of the assembled editor:

1. A text box turned 90 degrees (a y-axis label) is as wide as its words,
   not as its thickness: annotBoxPct reads the box's own size about the
   middle of the outline the page draws.
2. Aligning moves it by its outline and writes its own corner, so Align left
   does not also move it up the page; one object lines up with the page.
3. A drag on a turned box is turned back into the box's own axes, and the
   side it is held by stays still on the page.
4. Typing X, W or H writes the box's own numbers; H is typed for a box
   that keeps a height (a.fh); a blur with nothing typed is no edit.
5. A line turns, flips, takes an angle and a length by its points, in
   millimetres so a turn on a 16:9 page does not stretch it, and never
   gains an a.rot nothing draws.
6. Text size in points is the page's: x5.4 was a 7.5-inch slide's.
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets


def _run(names: list[str], setup: str, body: str) -> object:
    from helpers_js import js_engine, lift_fn, lift_var, shapes_js

    engine = js_engine()
    if engine is None:
        pytest.skip("no JavaScript engine")
    command, env = engine
    src = assets.deck_js()
    lifted = []
    for n in names:
        lifted.append(lift_var(src, n[4:]) if n.startswith("var:")
                      else lift_fn(src, n))
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "run.js"
        script.write_text(shapes_js() + setup + "\n"
                          + "\n".join(lifted) + "\n" + body,
                          encoding="utf-8")
        r = subprocess.run(command + [str(script)], env=env,
                           capture_output=True, text=True, encoding="utf-8",
                           timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        return json.loads(r.stdout.strip().splitlines()[-1])


# A 16:9 page drawn 678 x 382 px, and a fake layer whose elements answer
# like the browser: a layout size (offsetWidth) and an outline round the
# turned box (getBoundingClientRect).
_PAGE = """
var PAGE={mm:[339,191]};
function pageOf(){return PAGE;}
var LW=678,LH=382;
function anchorPos(a,w,h){return {x:a.x||0,y:a.y||0};}
function anchorSet(a,x,y,w,h){a.x=x;a.y=y;}
var ANCHORS={};
function El(a,hPct){this.a=a;this.hPct=hPct;
  this.classList={contains:function(){return false;}};}
Object.defineProperty(El.prototype,'offsetWidth',{get:function(){
  return this.a.w/100*LW;}});
Object.defineProperty(El.prototype,'offsetHeight',{get:function(){
  return (this.a.fh||this.hPct)/100*LH;}});
El.prototype.getBoundingClientRect=function(){
  var a=this.a,w=this.offsetWidth,h=this.offsetHeight;
  var cx=(a.x+a.w/2)/100*LW,cy=(a.y+(a.fh||this.hPct)/2)/100*LH;
  var t=(a.rot||0)*Math.PI/180,c=Math.abs(Math.cos(t)),s=Math.abs(Math.sin(t));
  var bw=w*c+h*s,bh=w*s+h*c;
  return {left:cx-bw/2,right:cx+bw/2,top:cy-bh/2,bottom:cy+bh/2,
    width:bw,height:bh};};
var drawn={};
var layer={clientWidth:LW,clientHeight:LH,
  querySelector:function(q){var m=/data-idx="(\\d+)"/.exec(q);
    if(q==='.annot-layer') return layer;
    return m?(drawn[m[1]]||null):null;},
  getBoundingClientRect:function(){
    return {left:0,top:0,width:LW,height:LH};}};
var stage={querySelector:function(){return layer;}};
function lockedAll(a){return a.lock==='all';}
function pinned(a){return !!a.lock;}
function r2(v){return Math.round(v*100)/100;}
"""

_BOX = ["annotMeasured", "annotRectPct", "annotBoxPct", "turnOf",
        "turnedBounds", "annotTurnedPct", "lineDrawn"]
# which lines go only where what they are attached to goes
_HELD = ["arrowMids", "endHeld", "bothHeld", "lineHeld"]


def test_a_turned_text_box_is_measured_by_its_own_box():
    body = """
var a={k:'text',x:40,y:30,w:30,rot:90};
var s={annots:[a]};drawn[0]=new El(a,8);
var seen=annotRectPct(layer,s,0),own=annotBoxPct(layer,s,0);
var straight={k:'text',x:40,y:30,w:30};
var s2={annots:[straight]};drawn[0]=new El(straight,8);
console.log(JSON.stringify({
  seenW:r2(seen.r-seen.l),ownW:r2(own.r-own.l),ownH:r2(own.b-own.t),
  ownL:r2(own.l),ownT:r2(own.t),
  back:turnedBounds(own,90).r-turnedBounds(own,90).l,
  same:JSON.stringify(annotBoxPct(layer,s2,0))
    ===JSON.stringify(annotRectPct(layer,s2,0))}));
"""
    r = _run(_BOX, _PAGE, body)
    # the outline is as wide as the box is tall: 8% of 382 px in 678
    assert r["seenW"] == pytest.approx(4.51, abs=0.01)
    # ...and the box's own width is its 30% -- the number W shows
    assert r["ownW"] == 30 and r["ownH"] == 8
    # its own top left is the stored corner
    assert r["ownL"] == 40 and r["ownT"] == 30
    # turning the box back gives the outline again
    assert r["back"] == pytest.approx(4.51, abs=0.01)
    # a straight box has one box
    assert r["same"] is True


_UNITS = _HELD + ["placedByJoins", "selRectIdxs", "selRects",
                  "arrangeFullGroups", "arrangeUnits",
          "arrangeRects", "arrangeRectCount", "placeAt"]
_ALIGN = _BOX + _UNITS + ["selBBox", "alignFrame", "alignSel", "capOfFig"]
_ALIGN_SETUP = _PAGE + """
var cur=0,pres,selSet=[],guides={grid:false};
function marginPct(){return {x:5.9,y:10.47};}
var ALIGN_EDGES=['left','hcenter','right','top','vmiddle','bottom'];
function shiftAnnot(a,dx,dy){
  if(a.k!=='arrow'){a.x+=dx;a.y+=dy;return;}
  a.x1+=dx;a.x2+=dx;a.y1+=dy;a.y2+=dy;}
var toasts=[];function toast(t){toasts.push(t);}
function rerenderSel(){}
"""


def test_align_moves_a_turned_box_by_its_outline_and_writes_its_corner():
    body = """
var a={k:'text',x:40,y:30,w:30,rot:90};
pres={slides:[{annots:[a]}]};selSet=[0];drawn[0]=new El(a,8);
alignSel('left');
var seen=annotRectPct(layer,pres.slides[0],0);
var out={x:r2(a.x),y:r2(a.y),seenL:r2(seen.l)};
/* the margins, while the grid shows them */
guides.grid=true;alignSel('bottom');
seen=annotRectPct(layer,pres.slides[0],0);
out.seenB=r2(seen.b);out.y2=r2(a.y);
/* two objects line up with each other, as before */
guides.grid=false;drawn={};
var b={k:'rect',x:10,y:60,w:20,h:10},c={k:'rect',x:50,y:70,w:10,h:10};
pres={slides:[{annots:[b,c]}]};selSet=[0,1];
alignSel('top');
out.two=[b.y,c.y];
/* a line lines up by the box round its points, and moves by them */
var ln={k:'arrow',x1:20,y1:20,x2:30,y2:40};
pres={slides:[{annots:[ln]}]};selSet=[0];
alignSel('right');
out.line=[ln.x1,ln.x2,ln.y1,ln.y2];
console.log(JSON.stringify(out));
"""
    r = _run(_ALIGN, _ALIGN_SETUP, body)
    # the outline's left edge is on the page's left edge...
    assert r["seenL"] == pytest.approx(0, abs=0.01)
    # ...and the box did not move up the page (the old code wrote the
    # outline's top, 30+4-8.47, into a.y)
    assert r["y"] == 30
    assert r["x"] == pytest.approx(-12.75, abs=0.01)
    # one object, the grid on: the bottom margin
    assert r["seenB"] == pytest.approx(100 - 10.47, abs=0.01)
    assert r["two"] == [60, 60]
    assert r["line"] == [90, 100, 20, 40]


def test_arrange_moves_complete_groups_as_units():
    body = """
var a=[
  {k:'rect',x:0,y:10,w:10,h:10,grp:1},
  {k:'rect',x:0,y:30,w:10,h:10,grp:1},
  {k:'rect',x:50,y:20,w:10,h:10,grp:2},
  {k:'rect',x:60,y:40,w:10,h:10,grp:2}];
pres={slides:[{annots:a}]};selSet=[0,1,2,3];
a.forEach(function(x,i){drawn[i]=new El(x,x.h);});
arrangeRow();
var whole=a.map(function(x){return [x.x,x.y];});
[[0,10],[0,30],[50,20],[60,40]].forEach(function(p,i){
  a[i].x=p[0];a[i].y=p[1];});
selSet=[0,2];arrangeRow();
console.log(JSON.stringify({whole:whole,
  partial:a.map(function(x){return [x.x,x.y];})}));
"""
    r = _run(_ALIGN + ["arrangeRow"],
             _ALIGN_SETUP + "\nfunction tokens(){return {gap:3};}", body)
    # Each pair keeps its internal arrangement. Arrange positions the two
    # outer group boxes; it does not turn their four members into one row.
    assert r["whole"] == [[0, 15], [0, 35], [50, 15], [60, 35]]
    assert r["partial"] == [[0, 15], [0, 30], [50, 15], [60, 40]]


def test_a_figure_is_arranged_with_its_caption():
    body = """
function page(){
  drawn={};
  var a=[{k:'image',x:10,y:10,w:20,h:20,cap:'c1'},
    {k:'text',x:10,y:31,w:20,capOf:'c1'},
    {k:'image',x:50,y:40,w:20,h:30,cap:'c2'},
    {k:'text',x:50,y:72,w:20,capOf:'c2'}];
  a.forEach(function(x,i){drawn[i]=new El(x,x.h||4);});
  pres={slides:[{annots:a}]};
  return a;
}
function ys(a){return a.map(function(x){return r2(x.y);});}
var out={},a=page();
/* the pictures alone: each caption goes along */
selSet=[0,2];alignSel('top');out.figures=ys(a);
/* all four, as a box dragged round them picks: two units, not four */
a=page();selSet=[0,1,2,3];out.count=arrangeRectCount();
alignSel('top');out.all=ys(a);
/* a picture and its caption and nothing else: with each other */
a=page();a[1].x=14;selSet=[0,1];out.pair=arrangeRectCount();
alignSel('left');out.pairX=[a[0].x,a[1].x];
/* a caption locked in place stays */
a=page();a[3].lock='pos';selSet=[0,2];alignSel('top');out.locked=ys(a);
console.log(JSON.stringify(out));
"""
    r = _run(_ALIGN, _ALIGN_SETUP, body)
    assert r["figures"] == [10, 31, 10, 42]
    assert r["count"] == 2
    assert r["all"] == [10, 31, 10, 42]
    assert r["pair"] == 2
    assert r["pairX"] == [10, 10]
    assert r["locked"] == [10, 31, 10, 72]


def test_one_step_forward_moves_each_object_one_place_forward():
    body = """
var L=['a','b','c','d','e','f'];
function z(i,front,step){return zOrder(L,i,front,step).join('');}
console.log(JSON.stringify({
  one:z([2],true,true),back:z([2],false,true),
  block:z([1,2],true,true),apart:z([1,4],true,true),
  apartBack:z([1,4],false,true),top:z([0,5],true,true),
  front:z([1,4],true,false),behind:z([1,4],false,false),
  same:L.join('')}));
"""
    r = _run(["zOrder"], "", body)
    assert r["one"] == "abdcef" and r["back"] == "acbdef"
    assert r["block"] == "adbcef"
    # b past c, e past f: neither goes the other way
    assert r["apart"] == "acbdfe"
    assert r["apartBack"] == "bacedf"
    # f is in front already; a still has a place to go
    assert r["top"] == "bacdef"
    assert r["front"] == "acdfbe" and r["behind"] == "beacdf"
    assert r["same"] == "abcdef"


def test_a_turned_box_is_dragged_along_its_own_axes():
    body = """
/* a 90-degree turn: a drag down the page is along the box's width */
var q=dragInBox(0,5,90,LW,LH);
/* the box grows from 30 to 32% wide by its east handle: its west edge
   (now its top, on the page) must stay where it was */
var o={x:40,y:30,w:30,h:8},n={x:40,y:30,w:32,h:8};
var hc=heldCorner(o,n,90,LW,LH);
function westMid(b,deg){
  var cx=(b.x+b.w/2)/100*LW,cy=(b.y+b.h/2)/100*LH;
  var t=deg*Math.PI/180,dx=-b.w/2/100*LW;
  return [r2(cx+dx*Math.cos(t)),r2(cy+dx*Math.sin(t))];}
var after={x:hc.x,y:hc.y,w:32,h:8};
console.log(JSON.stringify({q:[r2(q.x),r2(q.y)],
  before:westMid(o,90),after:westMid(after,90),
  straight:heldCorner(o,n,0,LW,LH)}));
"""
    r = _run(["dragInBox", "heldCorner"], _PAGE, body)
    # 5% of the page's height, as a share of its width
    assert r["q"] == [pytest.approx(2.82, abs=0.01), 0]
    assert r["after"] == r["before"]
    assert r["straight"] == {"x": 40, "y": 30}


def test_the_resize_drag_uses_them():
    out = assets.deck_js()
    rs = out[out.index("function startResize(layer,s,idx,ev0,corner){"):
             out.index("function capFollowResize(")]
    assert "var tdeg=turnOf(a);" in rs
    assert "var q=dragInBox(dx,dy,tdeg,lr.width,lr.height);" in rs
    assert "var hc=heldCorner({x:ox,y:oy,w:ow,h:oh}," in rs
    # a text box growing with its words holds no ratio, so it cannot
    # slide up as it widens; one keeping a height takes it as a.fh
    assert "if(!hBox) ratio=0;" in rs
    assert "a.fh=Math.round(nh*100)/100;" in rs


_WRITE = _BOX + _UNITS + [
    "sizeSubject", "sizeIdx", "sizeRect", "sizeArLocked", "sizeOne",
    "sizePaneWrite", "geoAt", "geoStart", "mmPct", "geoCommit", "autoTall",
    "capOfFig", "capHold", "capGap", "capsFollow", "capFollowResize",
    "dropTiedCaptions", "shiftAnnot"]
_WRITE_SETUP = _PAGE + """
var cur=0,selAnnot=0,pres,inGroup=null,geoWrote=false,dirty=[],_capMoving=0;
var geoFrom={k:'',m:new Map()};
function deep(o){return JSON.parse(JSON.stringify(o));}
function markDirty(q){dirty.push(q?'quiet':'commit');}
function renderAnnots(){} function paintSel(){} function sizePaneSync(){}
var selSet=[0];function selIdxs(){return selSet;}
"""


def test_typed_numbers_write_the_box_and_a_blur_alone_writes_nothing():
    body = """
var a={k:'text',x:40,y:30,w:30,rot:90};
pres={slides:[{annots:[a]}]};drawn[0]=new El(a,8);
var out={};
geoCommit();out.idle=dirty.length;
/* X: the box moves, its width stays its own */
sizePaneWrite('x',50);
out.x=[r2(a.x),r2(a.y),r2(a.w)];
/* W, in mm: 30% of 339 is 101.7 mm; 120 mm is 35.4% */
sizePaneWrite('w',120);
out.w=r2(a.w);
/* H on a box that grows with its words: it keeps that height */
sizePaneWrite('h',40);
out.hKept=a.fh;
delete a.fh;
/* H on one that keeps a height: its fit line */
a.fh=8;sizePaneWrite('h',38.2);
out.fh=a.fh;
geoCommit();geoCommit();
out.dirty=dirty;
console.log(JSON.stringify(out));
"""
    r = _run(_WRITE, _WRITE_SETUP, body)
    assert r["idle"] == 0
    # 50 mm of a 339 mm page; y and the width untouched
    assert r["x"] == [pytest.approx(14.75, abs=0.01), 30, 30]
    assert r["w"] == pytest.approx(35.4, abs=0.01)
    assert r["hKept"] > 0
    assert r["fh"] == pytest.approx(20, abs=0.01)
    # quiet while typing, then one commit for the blur that followed
    assert r["dirty"].count("commit") == 1


def test_a_typed_number_reaches_everything_selected():
    body = """
function page(l){
  drawn={};pres={slides:[{annots:l}]};selSet=l.map(function(a,i){return i;});
  l.forEach(function(a,i){if(a.k!=='arrow') drawn[i]=new El(a,a.h||8);});
  return l;
}
function mix(){return page([
  {k:'rect',x:10,y:20,w:12,h:14},{k:'rect',x:40,y:20,w:20,h:10,lock:'all'},
  {k:'text',x:70,y:20,w:8},{k:'arrow',x1:5,y1:60,x2:25,y2:70},
  {k:'code',x:50,y:60,w:30}]);}
var out={},a=mix();
sizePaneWrite('w',67.8);out.w=a.map(function(o){return r2(o.w||0);});
a=mix();sizePaneWrite('h',38.2);
out.h=a.map(function(o){return r2(o.fh||o.h||0);});
a=mix();sizePaneWrite('x',67.8);
out.x=a.map(function(o){return r2(o.k==='arrow'?o.x1:o.x);});
/* a complete group is moved by the member the field describes */
a=page([{k:'rect',x:10,y:20,w:10,h:10,grp:1},
  {k:'rect',x:30,y:20,w:10,h:10,grp:1}]);
selAnnot=1;sizePaneWrite('x',169.5);out.grp=a.map(function(o){return r2(o.x);});
/* a figure made wider takes its caption's width along, and moved takes it
   with it, picked with it or not */
selAnnot=0;
a=page([{k:'rect',x:10,y:20,w:10,h:10,cap:'c'},
  {k:'text',x:10,y:32,w:10,capOf:'c'}]);
selSet=[0];sizePaneWrite('w',67.8);out.cap=[r2(a[0].w),r2(a[1].w)];
sizePaneWrite('y',95.5);out.capY=[r2(a[0].y),r2(a[1].y)];
console.log(JSON.stringify(out));
"""
    r = _run(_WRITE, _WRITE_SETUP, body)
    # 67.8 mm is 20% of the page; the locked one, the line and (for a
    # height) the code box keep their own
    assert r["w"] == [20, 20, 20, 0, 20]
    assert r["h"] == [20, 10, 20, 0, 0]
    assert r["x"] == [20, 40, 20, 20, 20]
    assert r["grp"] == [30, 50]
    assert r["cap"] == [20, 20]
    assert r["capY"] == [50, 62]


_LINE = ["arrowMids", "lineMapMm", "lineMidMm", "turnLine", "flipLine",
         "lineAngle", "setLineAngle", "lineLength", "setLineLength"]
_LINE_SETUP = """
var PAGE={mm:[339,191]};
function pageOf(){return PAGE;}
function r2(v){return Math.round(v*100)/100;}
"""


def test_a_line_turns_and_mirrors_by_its_points_in_millimetres():
    body = """
var a={k:'arrow',x1:10,y1:50,x2:40,y2:50,mid:[[25,40]],curve:6,bend:'h'};
var L0=lineLength(a),m0=lineMidMm(a);
turnLine(a,90);
var out={len:[r2(L0),r2(lineLength(a))],angle:r2(lineAngle(a)),
  mid:[r2(m0[0]),r2(m0[1])],mid2:lineMidMm(a).map(r2),bend:a.bend,
  curve:a.curve,rot:('rot' in a)};
setLineAngle(a,45);out.a45=r2(lineAngle(a));
var x1=a.x1,y1=a.y1;
setLineLength(a,50);out.l50=r2(lineLength(a));
out.start=[r2(a.x1)===r2(x1),r2(a.y1)===r2(y1)];out.a45b=r2(lineAngle(a));
var b={k:'arrow',x1:10,y1:10,x2:20,y2:30,curve:5};
flipLine(b,true,50);
out.flip=[b.x1,b.x2,b.y1,b.y2,b.curve];
console.log(JSON.stringify(out));
"""
    r = _run(_LINE, _LINE_SETUP, body)
    # 30% of 339 mm, end to end, before and after a quarter turn: the
    # sums are in mm, so it does not stretch on a page that is not square
    assert r["len"] == [pytest.approx(101.7, abs=0.01)] * 2
    assert r["angle"] == 90
    # turned about its middle, which stays put
    assert r["mid2"] == r["mid"]
    # an elbow out sideways first is one downwards first, turned a quarter
    assert r["bend"] == "v"
    # the bow is perpendicular to the line, so it turns with it
    assert r["curve"] == 6 and r["rot"] is False
    assert r["a45"] == 45 and r["a45b"] == 45
    assert r["l50"] == 50 and r["start"] == [True, True]
    # mirrored about x=50: each end keeps its own end; the bow changes side
    assert r["flip"] == [90, 80, 10, 30, -5]


def test_a_line_attached_at_one_end_turns_about_what_holds_it():
    """Its other end swings: turned about its middle, or lengthened from
    its loose end, it would leave the box it is attached to."""
    body = """
var s={annots:[{k:'rect',x:0,y:40,w:10,h:20},{k:'rect',x:80,y:40,w:10,h:20},
  {k:'arrow',x1:10,y1:50,x2:40,y2:50,c1:{i:0}},
  {k:'arrow',x1:10,y1:50,x2:80,y2:50,c1:{i:0},c2:{i:1}},
  {k:'arrow',x1:10,y1:50,x2:80,y2:50,c1:{i:0},c2:{i:1},mid:[[40,20]]}]};
var a=s.annots[2],out={};
out.held=[2,3,4].map(function(i){var x=s.annots[i];
  return [endHeld(s,x,1),endHeld(s,x,2),lineHeld(s,x)];});
s.annots[1].hide=1;out.hidden=lineHeld(s,s.annots[3]);
turnLine(a,90,{x:5,y:50});
/* 5% of 339 mm is 16.95: straight down from the middle of the box */
out.end=[r2(a.x1),r2(pctMm(a.y1-50,false)),r2(a.x2)];
var b={k:'arrow',x1:10,y1:50,x2:40,y2:50};
setLineLength(b,50,2);out.keeps=[b.x2,b.y2,r2(lineLength(b))];
console.log(JSON.stringify(out));
"""
    r = _run(_LINE + _HELD[1:] + ["pctMm"], _LINE_SETUP, body)
    assert r["held"] == [[True, False, False], [True, True, True],
                         [True, True, False]]
    assert r["hidden"] is False
    assert r["end"] == [5, 16.95, 5]
    assert r["keeps"] == [40, 50, 50]


def test_rotate_turns_a_line_and_straighten_lays_it_level():
    setup = _LINE_SETUP + """
var pres={slides:[{annots:[]}]},cur=0;
var stage={querySelector:function(){return null;}};
function selIdxs(){return [];}
var sel=[],toasts=[];
function fmtApply(fn){sel.forEach(fn);}
function pinned(a){return !!a.lock;}
function toast(t){toasts.push(t);}
"""
    body = """
var ln={k:'arrow',x1:10,y1:50,x2:40,y2:50},box={k:'rect',x:1,y:1,w:5,h:5};
sel=[ln,box];
turnSel(90);
var out={line:r2(lineAngle(ln)),lineRot:('rot' in ln),box:box.rot};
var tilt={k:'arrow',x1:10,y1:50,x2:40,y2:53};sel=[tilt];
turnSel(0);out.level=r2(lineAngle(tilt));
var locked={k:'arrow',x1:10,y1:50,x2:40,y2:50,lock:'pos'};sel=[locked];
turnSel(90);out.locked=lineAngle(locked);
out.toasts=toasts;
console.log(JSON.stringify(out));
"""
    r = _run(_LINE + _HELD[1:] + ["lineSettle", "lineHold", "capsHeld",
                                  "turnSel"],
             setup, body)
    assert r["line"] == 90 and r["lineRot"] is False
    assert r["box"] == 90
    assert r["level"] == 0
    assert r["locked"] == 0
    assert r["toasts"][:2] == ["Turned right", "Straightened"]


def test_nothing_that_can_be_mirrored_says_so():
    setup = """
var toasts=[],items=[],held=[];
function selRects(sizes){return sizes?items.concat(held):items;}
function pinned(a){return !!a.lock;}
function noneToMove(){toasts.push('locked');}
function toast(t){toasts.push(t);}
function selBBox(){return {l:0,r:100,t:0,b:100};}
function placedByJoins(){return false;}
function placeAt(){} function rerenderSel(){}
"""
    body = """
var t={k:'text',x:1,y:1,w:5};
items=[{a:t,r:{l:1,t:1,r:6,b:4},w:5,h:3}];
flipSel('h');
var pic={k:'image',x:1,y:1,w:5,h:5};
items=[{a:t,r:{l:1,t:1,r:6,b:4},w:5,h:3},{a:pic,r:{l:1,t:1,r:6,b:6},w:5,h:5}];
flipSel('h');
/* locked in position: mirrored where it is. Nothing that may move: said */
var pos={k:'image',x:1,y:1,w:5,h:5,lock:'pos'};
items=[];held=[{a:pos,r:{l:1,t:1,r:6,b:6},w:5,h:5}];flipSel('h');
held=[];flipSel('h');
console.log(JSON.stringify({toasts:toasts,pic:!!pic.flipH,text:!!t.flipH,
  pos:!!pos.flipH}));
"""
    r = _run(["var:FLIPPABLE", "canFlip", "flipSel"], setup, body)
    assert r["toasts"] == ["Text boxes, tables and charts cannot be flipped",
                           "Flipped left to right", "Flipped left to right",
                           "locked"]
    assert r["pic"] is True and r["text"] is False and r["pos"] is True


def test_text_size_in_points_is_the_pages():
    setup = "var PAGE={mm:[339,191]};function pageOf(){return PAGE;}"
    body = """
var a0=sizePt(2.6);PAGE={mm:[841,1189]};var poster=sizePt(2.6);
console.log(JSON.stringify({slide:a0,poster:poster,
  back:ptSize(sizePt(3.9)),pt14:ptSize(14)}));
"""
    r = _run(["pagePt", "sizePt", "ptSize"], setup, body)
    # 191 mm is 541.4 pt: 2.6% of it is the slide's 14 pt...
    assert round(r["slide"]) == 14
    # ...and on an A0 poster the same 2.6% is 88 pt, which is what it
    # prints at -- the readout said 14 there
    assert round(r["poster"]) == 88
    assert r["back"] == pytest.approx(3.9)
    assert r["pt14"] == pytest.approx(14 / (1189 / 25.4 * 72) * 100)
    # no readout multiplies by the slide's 5.4 any more (the comments
    # that tell the story still may)
    import re
    code = re.sub(r"/\*.*?\*/", "", assets.deck_js(), flags=re.S)
    assert not re.findall(r"[*/]5\.4\b", code)


def test_math_matches_the_browser_for_the_turned_outline():
    """turnedBounds against the closed form, in mm, for a few turns."""
    body = """
var b={l:10,t:20,r:40,b:30},out=[];
[0,30,90,135].forEach(function(d){var o=turnedBounds(b,d);
  out.push([r2(o.r-o.l),r2(o.b-o.t)]);});
console.log(JSON.stringify(out));
"""
    r = _run(["turnedBounds"], _PAGE, body)
    w, h = 30 / 100 * 339, 10 / 100 * 191
    for (bw, bh), d in zip(r, (0, 30, 90, 135), strict=True):
        t = math.radians(d)
        c, s = abs(math.cos(t)), abs(math.sin(t))
        assert bw == pytest.approx((w * c + h * s) / 339 * 100, abs=0.01)
        assert bh == pytest.approx((w * s + h * c) / 191 * 100, abs=0.01)
