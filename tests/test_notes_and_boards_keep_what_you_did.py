"""Notes moved or copied, and things put on a board, as they are stored.

A note moved to another page and the move undone is on one page, never two;
a copy of a daily note is not a second daily note; a board has no edges, so
a thing put beyond the first screen stays where it was put; and another
version of a board put in its place moves nothing.

The real functions, lifted out of the deck and run over small stand-ins.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(names, body: str):
    from test_collections import _node
    js = assets.deck_js()
    return _node("\n".join(lift_fn(js, f) for f in names) + "\n" + body)


PAGES = """
var P={A:[{id:'n1',title:'One',day:'2026-11-26',pin:1}],B:[]},pres={name:'A'},
  jnMoves=[];
function deep(x){return JSON.parse(JSON.stringify(x));}
function toast(){} function jnPageName(p){return p;} function jnId(){return 'new';}
function jnNotesOf(p){return P[p]||[];}
function jnFind(id,p){
  var n=P[p].filter(function(x){return x.id===id;})[0];
  return n?{note:n,page:p}:null;}
function jnDo(p,ops){ops.forEach(function(o){
  if(o.k==='put') P[p].push(o.note);
  else P[p]=P[p].filter(function(n){return o.ids.indexOf(n.id)<0;});});
  return true;}
function ids(){return [P.A,P.B].map(function(l){
  return l.map(function(n){return n.id;});});}
"""


def test_a_move_undone_leaves_the_note_on_one_page():
    out = _run(("jnMoveTo", "jnMovesSync"), PAGES + """
var r=[],was=deep(P.A);
jnMoveTo('A',['n1'],'B');r.push(ids());
P.A=deep(was);jnMovesSync();r.push(ids());       // Ctrl+Z
P.A=[];jnMovesSync();r.push(ids());              // Ctrl+Y
P.B[0].title='Changed there';
P.A=deep(was);jnMovesSync();r.push(ids());       // Ctrl+Z once more
console.log(JSON.stringify(r));""")
    assert out[:3] == [[[], ["n1"]], [["n1"], []], [[], ["n1"]]]
    # changed on the page it went to: that one is kept too
    assert out[3] == [["n1"], ["n1"]]


def test_a_copy_of_a_daily_note_is_a_plain_note():
    out = _run(("jnCopyOf",), PAGES + """
var ops=[];jnCopyOf('A','n1',ops);var c=ops[0].op.note;
console.log(JSON.stringify([c.id,c.title,'day' in c,'pin' in c,P.A[0].day]));""")
    assert out == ["new", "One", False, False, "2026-11-26"]


BOARD = """
var board=true,pres={slides:[{annots:[]}]},cur=0,dropSpot=null,
  stage={querySelector:function(){return {};}};
function isStarboard(){return board;}
function pctPointFree(l,e){return {x:e.clientX,y:e.clientY};}
"""


def test_a_new_thing_stays_where_it_was_put_on_a_board():
    out = _run(("pageKeep", "tableOfRows"), BOARD + """
function bornSize(){return 2;}
var at={x:240,y:-60},rows=[['a','b'],['c','d']];
var r=[pageKeep(240,0,90),pageKeep(-60,0,90)],t=tableOfRows(rows,at);
r.push([t.x,t.y,t.w>0,t.h>0]);
board=false;r.push(pageKeep(240,0,90),pageKeep(-60,0,90),pageKeep(40,0,90));
console.log(JSON.stringify(r));""")
    assert out == [240, -60, [240, -60, True, True], 90, 0, 40]


def test_pictures_dropped_on_a_board_land_at_the_drop():
    out = _run(("dropNote", "dropTake", "dropLess"), BOARD + """
function isLogbook(){return false;}
var e={clientX:250,clientY:-40},r=[];
function take(){var a=dropTake(40,20);if(a) delete a.drop;r.push(a);}
dropNote(e);dropNote(e);
take();take();take();
dropNote(e);pres={slides:[{annots:[]}]};take();   // another file
console.log(JSON.stringify(r));""")
    # centred on the pointer, the second a step on, and no third
    assert out == [{"x": 230, "y": -50, "w": 40, "h": 20, "more": True},
                   {"x": 233, "y": -45, "w": 40, "h": 20, "more": False},
                   None, None]


def test_another_version_of_a_board_moves_nothing():
    out = _run(("sbAdopt",), BOARD + """
var mode='edit',knew=0,sbArrived=pres;
function sbKnowAll(){knew++;sbArrived=pres;}
pres={slides:[{annots:[{oid:'a',k:'text',x:900,y:-300,w:10,h:10}]}]};
sbAdopt();
console.log(JSON.stringify([knew,pres.slides[0].annots[0]]));""")
    assert out == [1, {"oid": "a", "k": "text", "x": 900, "y": -300, "w": 10,
                       "h": 10}]


def test_a_paste_comes_to_what_is_on_screen():
    """a copy made out of sight on a board, or off the page it is pasted on,
    lands in the middle of what shows; one that can be seen stays put"""
    out = _run(("anchorPos", "clipBox", "pasteInView"), """
var board=true,view={x:500,y:300,w:100,h:100},clipDeck='A',pres={name:'A'};
function isStarboard(){return board;} function sbViewRect(){return view;}
function at(x,y){return pasteInView(clipBox([{k:'rect',x:x,y:y,w:10,h:20}]));}
var r=[at(20,20),at(520,310),at(595,390)];
board=false;r.push(at(400,20));                  // parked beside its slide
clipDeck='B';r.push(at(400,20),at(30,40));       // from another file
console.log(JSON.stringify(r));""")
    assert out == [{"x": 525, "y": 320}, None, None, None,
                   {"x": -355, "y": 20}, None]
