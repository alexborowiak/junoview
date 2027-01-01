"""Something dragged to the edge of what scrolls goes on scrolling it while it
is held there, and files ticked in File control are dragged together.

The real functions, lifted out of the deck and run over small stand-ins.
The same drags are made by hand in
test_a_drag_held_at_an_edge_in_a_browser.py.
"""

from __future__ import annotations

from test_gestures_do_only_what_shows import _deck, _run

_EDGE = """
var EDGE_PX=36,EDGE_SPEED=1100;
var due=null,clock=0;
function requestAnimationFrame(f){due=f;return 1;}
function cancelAnimationFrame(){due=null;}
/* n frames, 20 ms apart, for as long as there is one asked for */
function frames(n){
  var ran=0;
  while(n--&&due){var f=due;due=null;clock+=20;f(clock);ran++;}
  return ran;}
function Pane(top,max){
  this.scrollLeft=0;this._top=top;this.max=max;}
Object.defineProperty(Pane.prototype,'scrollTop',{
  get:function(){return this._top;},
  set:function(v){this._top=Math.max(0,Math.min(this.max,v));}});
Pane.prototype.getBoundingClientRect=function(){
  return {left:0,top:100,right:800,bottom:700};};
function at(y){return {clientX:400,clientY:y};}
"""


def test_the_pull_of_an_edge_grows_towards_it():
    got = _run(_deck(), ["edgePull"], _EDGE, """
console.log(JSON.stringify([
  [400,136,118,100,40,664,682,700,900].map(function(y){
    return edgePull(y,100,700);}),
  /* a small pane keeps a middle that pulls nowhere */
  [0,9,10,20,30,31,40].map(function(y){return edgePull(y,0,40);})]));
""")
    assert got[0] == [0, 0, -.5, -1, -1, 0, .5, 1, 1]
    assert got[1] == [-1, -.1, 0, 0, 0, .1, 1]


def test_a_drag_held_at_the_foot_scrolls_until_it_is_taken_away():
    """It starts with the first frame at the edge, keeps going with the
    pointer still, and stops when the pointer leaves, at the end of what
    there is, and when the drag is over."""
    got = _run(_deck(), ["edgePull", "edgeFree", "edgeHold"], _EDGE, """
var p=new Pane(0,1000),told=0,hold=edgeHold(p,function(){told++;}),o={};
hold(at(400));o.middle=[frames(5),p.scrollTop];
hold(at(700));frames(10);o.held=p.scrollTop;o.told=told;
hold(at(400));frames(5);o.away=p.scrollTop===o.held;
hold(at(700));o.toEnd=frames(500)<500;o.end=p.scrollTop;
hold(at(100));frames(3);o.back=p.scrollTop<1000;
hold(null);o.over=frames(5);
console.log(JSON.stringify(o));
""")
    assert got["middle"] == [1, 0]
    # 1100 px a second: ten frames of 20 ms, the first counted as 16
    assert 200 <= got["held"] <= 220
    assert got["told"] == 10, "what is dragged was not told it had moved"
    assert got["away"]
    assert got["toEnd"] and got["end"] == 1000
    assert got["back"] and got["over"] == 0


def test_a_drag_that_starts_at_an_edge_does_not_scroll_by_itself():
    """A note picked up in the last line on screen stays where it is until
    it is pushed further into the edge, or has been away from it."""
    got = _run(_deck(), ["edgePull", "edgeFree", "edgeHold"], _EDGE, """
function tried(ys){
  var p=new Pane(500,1000),hold=edgeHold(p);
  ys.forEach(function(y){hold(at(y));frames(6);});
  return p.scrollTop;}
console.log(JSON.stringify([tried([680]),tried([680,684]),
  tried([680,699])>500,tried([680,400,680])>500]));
""")
    assert got == [500, 500, True, True]


def test_a_board_is_moved_by_its_own_hand():
    """What has no scrolled place of its own (a board) gives `by`, and is
    told whole pixels: the rest is kept for the next frame."""
    got = _run(_deck(), ["edgePull", "edgeFree", "edgeHold"], _EDGE, """
var moved=[],hold=edgeHold(new Pane(0,0),null,function(x,y){
  moved.push([x,y]);});
hold(at(400));hold({clientX:800,clientY:400});frames(4);
console.log(JSON.stringify(moved));
""")
    assert got == [[17, 0], [22, 0], [22, 0], [22, 0]]


# ------------------------------------------------ several files at once


_KEYS = "var K=['d:A','d:B','d:C','d:D','d:E'];"


def test_ctrl_ticks_one_more_and_shift_a_run():
    got = _run(_deck(), ["fdpTicksNext"], _KEYS, """
var o=[],t={};
/* A is picked (at 0), then Ctrl+click on C: both are ticked */
t=fdpTicksNext(K,t,0,2,false);o.push(Object.keys(t).sort());
/* ...again on C: A only; and on A: none */
t=fdpTicksNext(K,t,2,2,false);o.push(Object.keys(t).sort());
t=fdpTicksNext(K,t,2,0,false);o.push(Object.keys(t).sort());
/* Shift+click: the run from where the last press was, either way, in the
   place of what was ticked */
o.push(Object.keys(fdpTicksNext(K,{'d:E':1},1,3,true)).sort());
o.push(Object.keys(fdpTicksNext(K,{},3,1,true)).sort());
/* ...with no press before it, that file */
o.push(Object.keys(fdpTicksNext(K,{},-1,2,true)).sort());
/* a file that is not in the list changes nothing */
o.push(Object.keys(fdpTicksNext(K,{'d:A':1},0,-1,false)));
console.log(JSON.stringify(o));
""")
    assert got == [["d:A", "d:C"], ["d:A"], [],
                   ["d:B", "d:C", "d:D"], ["d:B", "d:C", "d:D"],
                   ["d:C"], ["d:A"]]


def test_shift_on_a_tick_box_takes_every_box_from_the_last_one():
    got = _run(_deck(), ["fdpTicksRun"], _KEYS, """
var o=[],t={'d:E':1};
function say(){o.push(Object.keys(t).sort().join(' '));}
t=fdpTicksRun(K,t,-1,1,true);say();       // a box alone; the others stay
t=fdpTicksRun(K,t,1,3,true);say();        // Shift: on, down to this one
t=fdpTicksRun(K,t,3,2,false);say();       // ...and off, upwards
t=fdpTicksRun(K,t,1,-1,true);say();       // a box no longer there
console.log(JSON.stringify(o));
""")
    assert got == ["d:B d:E", "d:B d:C d:D d:E", "d:B d:E", "d:B d:E"]


_PROJECT = """
var $$=null,rec={members:[{deck:'Talk',loc:''},{deck:'Old talk',loc:'Old'}],
  albums:[{id:'a1',loc:'Pictures'}],files:[{id:'f1',path:'Data/raw/x.csv'}]};
function projRec(){return rec;}
function fdpName(){return 'Climate';}
"""


def test_a_file_dragged_marks_only_where_it_would_go():
    """Let go in the folder it is in already a file goes nowhere, so nothing
    is marked; with several dragged, it is marked while one of them would
    move."""
    got = _run(_deck(), ["projParent", "fdpDirOf", "fdpDropAt"], _PROJECT, """
var on=null,fdpDrag=null,o=[];
function fdpDropOn(){return on;}
function marked(keys,dir){
  fdpDrag={dirs:keys.map(fdpDirOf)};on={dir:dir};
  return !!fdpDropAt(0,0);}
console.log(JSON.stringify([
  ['d:Talk','d:Old talk','a:a1','f:f1','p:Data/raw','p:Data'].map(fdpDirOf),
  marked(['d:Talk'],''),marked(['d:Talk'],'Old'),
  marked(['d:Old talk'],'Old'),marked(['d:Old talk'],''),
  marked(['d:Talk','d:Old talk'],'Old')]));
""")
    assert got == [["", "Old", "Pictures", "Data/raw", "Data", ""],
                   False, True, False, True, True]


# ----------------------------------------------- a file by its name


def test_find_on_file_control_lists_files_by_name():
    """Ctrl+F there asks for a file: the words of its name in any order, no
    folders and nothing that is missing."""
    got = _run(_deck(), ["cmdNameHits", "cmdNameKind"], """
function fdpKindName(k){return {logbook:'Logbook'}[k]||'Presentation';}
var R=[{k:'deck',name:'Talk in Perth'},{k:'deck',name:'Perth diary',
  kind:'logbook'},{k:'dir',name:'Perth'},{k:'album',name:'Perth photos'},
  {k:'file',name:'perth.png',kind:'image'},
  {k:'file',name:'perth.bib',kind:'bib'},
  {k:'file',name:'perth gone.txt',missing:true}];
""", """
function names(q){return cmdNameHits(R,q).map(function(r){return r.name;});}
console.log(JSON.stringify([names('perth talk'),names('PERTH'),names('  '),
  names('oslo'),cmdNameHits(R,'perth').map(cmdNameKind)]));
""")
    assert got[0] == ["Talk in Perth"]
    assert got[1] == ["Talk in Perth", "Perth diary", "Perth photos",
                      "perth.png", "perth.bib"]
    assert got[2] == [] and got[3] == []
    assert got[4] == ["Presentation", "Logbook", "Photo album", "Picture",
                      "References"]
