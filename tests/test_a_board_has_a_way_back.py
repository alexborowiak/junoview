"""A starboard moved to an empty stretch of it has a button back.

A board has no edges, so a pan or a zoom can leave the window over nothing
at all, which looks the same as a board that has lost its contents. The
pure halves (what is on the board, what of it can be seen, when the button
is there) are run in a JS engine on the code that ships; the button itself
is used in test_a_board_has_a_way_back_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import lift_fn
from junoview import assets
from test_gestures_do_only_what_shows import _deck, _run

_BOARD = """
var mode='view',pres={slides:[{annots:[]}]};
var stage={querySelector:function(){return null;}};
function privShown(){return false;}
function lineDrawn(l,s,a){return a;}
function anchorPos(a){return {x:a.x,y:a.y};}
function pageOf(){return {mm:[200,100]};}
function put(list){pres.slides[0].annots=list;}
"""


def test_the_boxes_on_a_board_and_the_room_they_take():
    got = _run(_deck(), ["sbBoxes", "sbExtent", "turnedBounds", "turnOf"],
               _BOARD, """
var out={empty:[sbBoxes(),sbExtent(0)]};
put([{k:'rect',x:-50,y:20,w:10,h:5},{k:'text',x:120,y:200,w:30},
  {k:'rect',x:900,y:900,w:9,h:9,hide:1},
  {k:'rect',x:900,y:900,w:9,h:9,priv:1},null,
  {k:'line',x1:10,y1:-80,x2:60,y2:0,mid:[[300,-90],null]}]);
out.boxes=sbBoxes();out.ext=sbExtent(0);
put([{k:'rect',x:0,y:0,w:90,h:10,rot:90}]);out.turned=sbBoxes();
console.log(JSON.stringify(out));
""")
    assert got["empty"] == [[], {"x": 0, "y": 0, "w": 100, "h": 100}]
    # what is hidden, or private with private things off, is not on show; a
    # bent line counts its corner
    assert got["boxes"] == [
        {"l": -50, "t": 20, "r": -40, "b": 25},
        {"l": 120, "t": 200, "r": 150, "b": 206},
        {"l": 10, "t": -80, "r": 60, "b": 0},
        {"l": 300, "t": -90, "r": 300, "b": -90}]
    assert got["ext"] == {"x": -50, "y": -90, "w": 350, "h": 296}
    # a turned one takes the room it shows (this page is twice as wide as
    # it is tall)
    assert got["turned"] == [
        pytest.approx({"l": 42.5, "t": -85, "r": 47.5, "b": 95})]


def test_the_button_is_there_when_nothing_is_in_view():
    got = _run(_deck(), ["sbAnyIn", "sbLostSay"], """
var b={hidden:true},on=true,mode='edit',boxes=[],view={x:0,y:0,w:100,h:100};
function $(){return b;}
function sbOn(){return on;}
function sbBoxes(){return boxes;}
function sbSeen(){return view;}
function shown(){sbLostSay();return !b.hidden;}
""", """
var out={};
out.emptyBoard=shown();
boxes=[{l:10,t:10,r:20,b:20},{l:400,t:400,r:420,b:410}];
out.home=shown();
view={x:200,y:200,w:100,h:100};out.between=shown();
view={x:405,y:402,w:5,h:3};out.inside=shown();
view={x:420,y:410,w:50,h:50};out.touching=shown();
mode='view';out.show=shown();
mode='edit';out.again=shown();
on=false;out.left=shown();
console.log(JSON.stringify(out));
""")
    assert got == {
        "emptyBoard": False,    # nothing to go back to
        "home": False, "between": True, "inside": False, "touching": True,
        "show": False, "again": True, "left": False}


def test_what_a_panel_covers_is_not_seen():
    got = _run(_deck(), ["sbSeen"], """
var stage={clientWidth:1000};
function sbViewRect(){return {x:10,y:5,w:200,h:100};}
function sbPanesOver(){return {l:100,r:300};}
""", "console.log(JSON.stringify(sbSeen()));")
    assert got == {"x": 30, "y": 5, "w": 120, "h": 100}


def test_the_button_is_asked_about_when_the_board_has_come_to_rest():
    src = _deck()
    # every pan, zoom and change of room places the board; each only starts
    # the wait again
    assert "sbLostSoon();" in lift_fn(src, "sbPlace")
    soon = lift_fn(src, "sbLostSoon")
    assert "clearTimeout(sbLostT);" in soon and "setTimeout(sbLostSay" in soon
    # leaving the board, or showing it, takes the button away
    assert "sbLostSoon();" in lift_fn(src, "sbKindIn")
    assert "sbLostSay();" in lift_fn(src, "sbModeChanged")
    html = assets.load("html/deck.html")
    i = html.index('id="sb-lost"')
    tag = html[html.rindex("<button", 0, i):html.index("</button>", i)]
    assert " hidden" in tag and "Back to what is on the board" in tag
    assert 'data-ic="expand"' in tag


def test_a_hand_on_a_gliding_board_takes_it():
    """The wheel, a drag and a zoom by hand stop the glide of Starting point
    or See everything where the board is, instead of fighting it."""
    src = _deck()
    got = _run(src, ["sbGlideStop"], """
var sbGlideF=7,stopped=[];
function cancelAnimationFrame(f){stopped.push(f);}
""", """
sbGlideStop();sbGlideStop();
console.log(JSON.stringify([stopped,sbGlideF]));
""")
    assert got == [[7], 0]
    for fn in ("sbPanBy", "sbDragStart", "zoomGlide"):
        assert "sbGlideStop();" in lift_fn(src, fn), fn
    assert "sbPanBy(dx,dy);" in lift_fn(src, "sbWheel")
