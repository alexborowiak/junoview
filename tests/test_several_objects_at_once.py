"""What a control does when several objects are selected.

A control changes the part it is about on every selected object that has the
part, and leaves the others as they are; a button that can be on is lit when
all of them have it. The functions are lifted out of the shipped script and
run with the drawing around them stubbed.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

# a slide, what is selected on it, and nothing of the page
STUBS = """
var pres,cur=0,selAnnot=null,selSet=[],steps=0,said=[];
var layer={},stage={querySelector:function(){return layer;}};
function slide(annots,sel,more){
  pres={slides:[Object.assign({annots:annots},more||{})]};
  selSet=sel.slice();selAnnot=sel.length?sel[sel.length-1]:null;
  steps=0;said=[];
  return pres.slides[0];
}
function selIdxs(){return selSet.slice();}
function annotByIdx(s,i){return (s.annots||[])[i];}
function lockedAll(a){return a.lock===1;}
function markDirty(){steps++;}
function histSettle(){} function renderAnnots(){} function renderSlide(){}
function chartPaneSoon(){}
function selectMany(l,is){selSet=is.slice();
  selAnnot=is.length?is[is.length-1]:null;}
function toast(t){said.push(t);}
function fmtApply(fn){selIdxs().forEach(function(i){
  fn(pres.slides[cur].annots[i]);});markDirty();}
function isShapeText(a){return a.k==='text'&&!!a.shape;}
function say(o){console.log(JSON.stringify(o));}
"""


def _run(names: tuple[str, ...], script: str, consts: tuple[str, ...] = ()):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.deck_js()
    parts = [STUBS]
    for c in consts:
        m = re.search(r"^  var " + c + r"=\{.*?\};$", js, re.M | re.S)
        assert m, c
        parts.append(m.group(0))
    parts += [lift_fn(js, n) for n in names]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text("\n".join(parts) + "\n" + script, encoding="utf-8",
                     newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


FITS = ("fmtFits", "fmtApplyTo", "wordsTake", "selWord", "selHave",
        "wordsAll", "wordMarked", "textPages")
KINDS = ("FMT_KINDS", "WORD_KEYS", "WORD_MARK")


def test_a_control_leaves_the_objects_it_does_not_fit_alone():
    got = _run(FITS, """
var s=slide([{k:'text'},{k:'text',shape:'ellipse'},{k:'arrow'},{k:'table'},
  {k:'image'}],[0,1,2,3,4]);
fmtApplyTo('#fmt-stylewrap',function(a){a.ds='dash';});
fmtApplyTo('#fmt-swwrap',function(a){a.sw=3;});
fmtApplyTo('#fmt-tailwrap',function(a){a.tail='dot';});
say({a:s.annots,steps:steps});""", KINDS)
    assert got["a"] == [
        {"k": "text"},
        {"k": "text", "shape": "ellipse", "ds": "dash", "sw": 3},
        {"k": "arrow", "ds": "dash", "sw": 3, "tail": "dot"},
        {"k": "table", "sw": 3}, {"k": "image"}]
    assert got["steps"] == 3        # one undo step a press


def test_which_objects_have_words_a_control_can_change():
    got = _run(FITS, """
say(['size','b','align','lh'].map(function(k){
  return [{k:'text'},{x:1},{k:'table'},{k:'code'},{k:'rect'},{k:'chart'}]
    .map(function(a){return wordsTake(a,k)?1:0;});}));""", KINDS)
    # a title has no kind of its own and is words
    assert got == [[1, 1, 1, 1, 0, 0], [1, 1, 0, 0, 0, 0],
                   [1, 1, 1, 0, 0, 0], [1, 1, 1, 0, 0, 0]]


def test_a_button_is_lit_when_all_the_boxes_have_it():
    got = _run(FITS, """
function al(a){return a.align||'left';}
var o=[];
slide([{k:'text'},{k:'text',b:1},{k:'image'}],[0,2,1]);
o.push([selHave('b'),selWord('align',al)]);
slide([{k:'text',b:1,align:'right'},{k:'text',b:1},{k:'image'}],[0,1,2]);
o.push([selHave('b'),selWord('align',al)]);
slide([{k:'text'},{k:'text',b:1,align:'right'}],[1]);
o.push([selHave('b'),selWord('align',al)]);
say(o);""", KINDS)
    # a mix is not lit; the picture has no say; one alone is its own
    assert got == [[False, "left"], [True, ""], [True, "right"]]
    js = assets.deck_js()
    assert "      var on=!(key&&selHave(key));" in lift_fn(js, "onRun")
    show = lift_fn(js, "showFmt")
    for key in ("b", "i", "u", "strike"):
        assert f":selHave('{key}'));" in show


def test_ungroup_takes_every_group_apart_and_keeps_the_selection():
    got = _run(("selGroups", "ungroupSel", "nextGrp"), """
var s=slide([{k:'text',grp:1},{k:'text',grp:1},{k:'rect',grp:2},
  {k:'rect',grp:2},{k:'rect',grp:3}],[0,1,2,3],
  {grpmeta:{1:{name:'A'},2:{name:'B'},3:{name:'C'}}});
ungroupSel();
say({grp:s.annots.map(function(a){return a.grp||0;}),meta:s.grpmeta,
  sel:selSet,steps:steps,said:said,
  next:nextGrp({annots:[],grpmeta:{4:{name:'old'}}})});""")
    assert got["grp"] == [0, 0, 0, 0, 3]
    assert got["meta"] == {"3": {"name": "C"}}
    assert got["sel"] == [0, 1, 2, 3] and got["steps"] == 1
    assert got["said"] == ["Ungrouped 4 objects"]
    # a number with a name kept for it is not another group's
    assert got["next"] == 5


CAPS = ("capFigs", "captionSeveral", "capHasOne", "capOfFig")
CAP_STUBS = """
function capTarget(a){return a.k==='image'||a.k==='chart';}
function captionBox(s,i){var f=s.annots[i];if(!f.cap) f.cap='c'+i;
  return {k:'text',text:'Figure {fig}. '};}
function tiedEnds(){return {};} function retieAfter(){}
"""


def test_a_caption_for_each_selected_figure_and_all_of_them_away():
    got = _run(CAPS, CAP_STUBS + """
var s=slide([{k:'image'},{k:'text'},{k:'chart',cap:'x'},
  {k:'text',capOf:'x'}],[1,0,2]),o=[];
function kept(){return selSet.map(function(i){return s.annots[i].k;});}
captionSeveral(capFigs());
o.push({n:s.annots.length,ties:s.annots.map(function(a){
  return a.capOf||'';}),sel:kept(),steps:steps,said:said.slice()});
captionSeveral(capFigs());
o.push({n:s.annots.length,left:s.annots.map(function(a){return a.k;}),
  sel:kept(),steps:steps,said:said.slice(1)});
say(o);""")
    add, gone = got
    # the chart keeps the caption it had, the picture gets one
    assert add["n"] == 5 and add["ties"] == ["", "", "", "x", "c0"]
    assert add["sel"] == ["text", "image", "chart"]
    assert add["steps"] == 1 and add["said"] == ["1 caption added"]
    assert gone["left"] == ["image", "text", "chart"]
    assert gone["sel"] == ["text", "image", "chart"]
    assert gone["steps"] == 2
    assert gone["said"] == ["2 captions removed"]


def test_a_whole_chart_option_reaches_every_selected_chart():
    got = _run(("chartPaneItem", "chartPaneOthers", "chartPaneWrite"), """
function $(){return null;} function chartPaneNext(){
  return {soon:function(){}};}
/* a chart with no steps is what the pane writes on itself */
function chsView(a){return a;} function chsWrite(){}
var s=slide([{k:'chart',ct:'bar'},{k:'chart',ct:'pie'},{k:'image'},
  {k:'chart',ct:'bar'}],[0,1,2,3]);
chartPaneWrite(function(a){a.labels=1;},'l',function(){return true;});
chartPaneWrite(function(a){a.ylog=1;},'y',function(a){
  return a.ct==='bar';});
chartPaneWrite(function(a){a.title='T';},null);
say({a:s.annots,steps:steps});""")
    assert got["a"] == [
        {"k": "chart", "ct": "bar", "labels": 1, "ylog": 1},
        {"k": "chart", "ct": "pie", "labels": 1}, {"k": "image"},
        # the title is the shown chart's alone
        {"k": "chart", "ct": "bar", "labels": 1, "ylog": 1, "title": "T"}]
    assert got["steps"] == 3


def test_a_copy_of_a_joining_line_lies_beside_it():
    got = _run(("lineOffLine",), """
function arrowEnds(l,s,a){return {x1:20,y1:30,x2:40,y2:30};}
function line(c1,c2){return {k:'arrow',x1:20,y1:30,x2:40,y2:30,c1:c1,c2:c2};}
var s=slide([{k:'text'},{k:'text'},line({i:0},{i:1})],[]),o=[];
s.annots.push(line({i:0},{i:1}));lineOffLine(s,3,3,3);
s.annots.push(line({i:0},{i:1}));lineOffLine(s,4,3,3);
/* its boxes copied with it, or its line cut: it stays joined */
s.annots.push(line({i:5},{i:6}));lineOffLine(s,5,3,3);
say(s.annots.slice(3));""")
    first, second, joined = got
    assert first == {"k": "arrow", "x1": 23, "y1": 33, "x2": 43, "y2": 33}
    assert second == {"k": "arrow", "x1": 26, "y1": 36, "x2": 46, "y2": 36}
    assert joined["c1"] == {"i": 5} and joined["x1"] == 20
    js = assets.deck_js()
    assert "      lineOffLine(s,j,dx,dy);" in lift_fn(js, "cloneAnnots")
    assert "lineOffLine(s,s.annots.indexOf(cp),dx,dy);" in lift_fn(
        js, "pasteBuf")


def test_a_press_with_a_key_held_is_a_click_until_it_travels():
    got = _run(("keyDragArm",), """
var on={},log=[];
var document={addEventListener:function(t,f){on[t]=f;},
  removeEventListener:function(t){delete on[t];}};
function selectAnnot(l,i,add){log.push(['pick',i,!!add]);}
function startMove(l,s,i,e){log.push(['move',i,!!e.altKey]);}
var s=slide([{k:'rect'},{k:'rect',lock:1}],[0]);
function press(o){return keyDragArm(layer,s,o.i||0,Object.assign(
  {button:0,clientX:10,clientY:10,preventDefault:function(){}},o));}
press({shiftKey:true});on.mouseup();
press({shiftKey:true});on.mousemove({clientX:30,clientY:10});
press({ctrlKey:true});on.mousemove({clientX:12,clientY:10});
on.mousemove({clientX:30,clientY:10});
say({log:log,left:Object.keys(on),locked:press({i:1,ctrlKey:true})});""")
    # Shift moves the things themselves, Ctrl copies them
    assert got["log"] == [["pick", 0, True], ["move", 0, False],
                          ["move", 0, True]]
    assert got["left"] == [] and got["locked"] is False


CELLS = ("tblPick", "tblGrow", "tblBlock", "tblBlockClear", "tblBlockCopy",
         "tblBlockCut", "tableRows", "tableMerges", "tableMergeAt", "tblTsv")
CELL_STUBS = """
var tblSel=null,kept=[],clipBuf=[1],clipGrpMeta={},cellClip=1,slideClip=1,
  clipSig='x',clipMarked=true;
function esc(v){return v.replace(/&/g,'&amp;').replace(/</g,'&lt;');}
function tblApply(fn){fn(pres.slides[cur].annots[selAnnot]);markDirty();}
var Blob=function(p){this.t=p[0];},ClipboardItem=function(o){this.o=o;};
Object.defineProperty(globalThis,'navigator',{configurable:true,
  value:{clipboard:{write:function(is){
    Object.keys(is[0].o).forEach(function(k){kept.push(is[0].o[k].t);});
    return Promise.resolve();}}}});
function pick(r0,c0,r1,c1){
  tblSel={s:pres.slides[0],i:0,r0:r0,c0:c0,r1:r1,c1:c1};}
"""


def test_the_keys_are_about_the_picked_cells_not_the_table():
    got = _run(CELLS, CELL_STUBS + """
var s=slide([{k:'table',rows:[['a','b','c'],['d','e\\tf','<g>'],
  ['h','i','j']]}],[0]),t=s.annots[0],o={};
pick(1,1,1,1);o.one=[tblBlockClear(),tblBlockCopy(),steps];
pick(1,1,2,2);o.copied=tblBlockCopy();o.kept=kept.slice();
o.clip=[clipBuf.length,cellClip,slideClip,clipSig,clipMarked];
o.same=JSON.stringify(t.rows).length;
o.cut=tblBlockCut();o.rows=t.rows;o.steps=steps;
t.lock=1;pick(0,0,0,1);o.locked=[tblBlockCut(),tblBlockClear(),t.rows[0]];
say(o);""")
    # one cell picked only says where the caret goes
    assert got["one"] == [False, 0, 0]
    assert got["copied"] == 4
    assert got["kept"] == [
        '"e\tf"\t<g>\ni\tj',
        "<table><tr><td>e\tf</td><td>&lt;g></td></tr>"
        "<tr><td>i</td><td>j</td></tr></table>"]
    # the paste reads the cells, not an object or a slide copied before
    assert got["clip"] == [0, None, None, "", False]
    assert got["cut"] == 4 and got["steps"] == 1
    assert got["rows"] == [["a", "b", "c"], ["d", "", ""], ["h", "", ""]]
    assert got["locked"] == [0, False, ["a", "b", "c"]]


def test_a_tables_column_grips_come_with_its_selection():
    """They are drawn when the table is selected, not with the table, or a
    first drag of a column's edge would move the whole table. A merged cell
    over an edge keeps the presses on its middle."""
    got = _run(("tblGrips", "tableRows", "tableCols", "tableMerges"), """
var old=[],host={kids:[],offsetHeight:90,appendChild:function(g){
    this.kids.push(g);},
  querySelector:function(q){
    var r=+/data-r="(\\d)"/.exec(q)[1];
    return {offsetTop:r*30,offsetHeight:30};}};
layer.querySelector=function(){return host;};
function $$(){return old;}
var document={createElement:function(){
  return {style:{},addEventListener:function(){}};}};
function grips(a,sel){slide([a],sel);host.kids=[];tblGrips(layer);
  return host.kids.map(function(g){
    return [Math.round(parseFloat(g.style.left)),g.style.top||'',
      g.style.height||''];});}
var rows=[['a','b'],['c','d'],['e','f']];
say([grips({k:'table',rows:rows},[0]),grips({k:'table',rows:rows},[]),
  grips({k:'table',rows:rows,lock:1},[0]),
  grips({k:'table',rows:rows,merge:[[1,0,1,2]]},[0])]);""")
    assert got[0] == [[50, "", ""]] and got[1] == [] and got[2] == []
    assert got[3] == [[50, "0px", "30px"], [50, "60px", "30px"]]
    js = assets.deck_js()
    assert "    tblGrips(layer);" in lift_fn(js, "paintSel")


def test_a_drag_takes_a_lines_corners_and_a_figures_caption_along():
    move = lift_fn(assets.deck_js(), "startMove")
    assert ("if(Array.isArray(o.mid)) m.mid=o.mid.map(function(q){\n"
            "            return [q[0]+dx,q[1]+dy];});") in move
    # on the screen while it is dragged, not only when it is let go
    assert "          slideTo(cc.me,dx,dy);" in move


def test_the_arrow_keys_move_what_a_drag_would():
    got = _run(("capOfFig", "dropTiedCaptions", "shiftAnnot", "nudgeSel"), """
var _capMoving=0;
function pinned(a){return !!a.lock;} function paintSel(){}
function lineHeld(){return false;} function endHeld(){return false;}
function go(fig,cap,sel){
  var s=slide([{k:'image',x:20,y:20,cap:'c',lock:fig},
    {k:'text',x:20,y:51,capOf:'c',lock:cap}],sel);
  nudgeSel(1,0);
  return [s.annots[0].x,s.annots[1].x,steps];}
say([go(0,0,[0]),go(0,'pos',[0]),go(0,'pos',[0,1]),go('pos',0,[0,1]),
  go('pos','pos',[0,1])]);""")
    # a caption goes with its figure, one locked in place stays, one beside
    # a locked figure goes on its own; nothing moved is no step
    assert got == [[21, 21, 1], [21, 20, 1], [21, 20, 1], [20, 21, 1],
                   [20, 20, 0]]


def test_what_cannot_be_moved_says_why():
    got = _run(("arrowMids", "endHeld", "bothHeld", "lineHeld",
                "placedByJoins", "noneToMove"), """
var LINE_HELD='attached';
function pinned(a){return !!a.lock;}
function go(lock,sel){
  slide([{k:'rect'},{k:'rect',lock:'pos'},
    {k:'arrow',x1:0,y1:0,x2:1,y2:1,c1:{i:0},c2:{i:1},lock:lock}],sel);
  noneToMove();return said[0].split('.')[0];}
say([go(0,[2]),go('pos',[2]),go(1,[2]),go(0,[1,2]),go(0,[])]);""")
    # a line attached at both ends is not locked, so it is not told to
    # unlock; one that is locked as well is
    assert got == ["attached", "The object is locked in place",
                   "The object is locked", "The object is locked in place",
                   "Select something first"]


def test_highlight_marks_every_selected_box_in_one_step():
    got = _run(("highlightBox",), """
function activeTextEditable(){return null;} function tokVal(c){return c;}
function parasEdit(a,fn){a.ps.forEach(fn);}
function hlWords(h,bg){return bg?'['+bg+']'+h:h;}
function hlsGround(){return null;}
var s=slide([{k:'text',ps:[{h:'a'},{h:'b'}]},{k:'text',maths:1,ps:[{h:'m'}]},
  {k:'text',ps:[{h:'c'}]},{k:'rect'}],[0,1,2,3]);
highlightBox('yellow');
say({h:s.annots.map(function(a){return (a.ps||[]).map(function(p){
  return p.h;});}),steps:steps});""")
    assert got["h"] == [["[yellow]a", "[yellow]b"], ["m"], ["[yellow]c"], []]
    assert got["steps"] == 1
