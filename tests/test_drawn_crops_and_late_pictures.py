"""What is drawn on a picture is kept in the picture's own numbers, and a
picture still being read goes where it was asked for.

A picture on a slide may be turned or mirrored, so a point under the pointer
is taken back to the picture before it is kept. A picture from the web or a
large file arrives a while after it is asked for, when another slide or
another file may be the one on screen.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

IMAGES = assets.load("js/deck/45-images.js")
STRIP = assets.load("js/deck/55-sections-and-strip.js")
SELECTING = assets.load("js/deck/25-selecting.js")
PICTURES = assets.load("js/deck/60b-slide-picture.js")
PROJECTS = assets.load("js/deck/57w-projects.js")
BOARD = assets.load("js/deck/57i-starboard.js")


def _run(lifted, body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = "\n".join(lift_fn(js, name) for js, name in lifted) + "\n" + body
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.splitlines()[-1])


@pytest.mark.parametrize("turn", [0, 30, 90, -145])
def test_a_point_on_a_turned_picture_is_the_pictures_own(turn):
    """The pointer over a point a quarter across and three quarters down the
    picture gives that point, however the picture is turned."""
    got = _run([(IMAGES, "boxPoint")], f"var turn={turn};" + """
var a={k:'image',w:30,h:24,rot:turn},lr={width:1000,height:500};
var t=turn*Math.PI/180,dx=-0.25*300,dy=0.25*120,cx=400,cy=260;
/* the box a turned picture is measured by is wider than the picture */
var W=300*Math.abs(Math.cos(t))+120*Math.abs(Math.sin(t)),
  H=300*Math.abs(Math.sin(t))+120*Math.abs(Math.cos(t));
var r={left:cx-W/2,top:cy-H/2,width:W,height:H};
console.log(JSON.stringify(boxPoint(a,r,lr,{
  clientX:cx+dx*Math.cos(t)-dy*Math.sin(t),
  clientY:cy+dx*Math.sin(t)+dy*Math.cos(t)})));
""")
    assert got == pytest.approx([25, 75], abs=1e-6)


def test_a_mirrored_picture_is_cut_on_its_other_side():
    """The outline is kept on the picture before it is mirrored. A figure
    from a notebook is not mirrored by those keys."""
    got = _run([(IMAGES, "boxMirror")], """
var p=[20,30];
console.log(JSON.stringify([boxMirror({k:'image'},p),
  boxMirror({k:'image',flipH:1},p),boxMirror({k:'image',flipV:1},p),
  boxMirror({k:'image',flipH:1,flipV:1},p),boxMirror({k:'cell',flipH:1},p)]));
""")
    assert got == [[20, 30], [80, 30], [20, 70], [80, 70], [20, 30]]


def test_a_page_of_a_flip_book_keeps_its_picture_s_original_and_file():
    got = _run([(IMAGES, "flipPicTake")], """
var to={src:'small',cap:'Autumn'};
flipPicTake(to,{src:'new',okey:'img:1',pf:'f1',x:4,k:'image'});
var bare={src:'a',pf:'f2'};flipPicTake(bare,{src:'b'});
console.log(JSON.stringify([to,bare]));
""")
    assert got == [{"src": "new", "cap": "Autumn", "okey": "img:1",
                    "pf": "f1"}, {"src": "b", "pf": "f2"}]


def test_link_only_leaves_the_original_in_the_store():
    """A duplicate names the same original, and an undo names it again."""
    got = _run([(IMAGES, "picSetLink")], """
var gone=[],a={k:'image',src:'data:image/png;base64,x',okey:'img:1',
  psrc:'https://pictures.example/a.png'};
function idbDel(k){gone.push(k);}
function picAddr(a){return a.psrc;}
function picState(){return 'saved';}
function midElide(s){return s;}
function markDirty(){}
function refresh(){}
function imgPaneRefresh(){}
function toast(){}
picSetLink(a,true);
console.log(JSON.stringify([a,gone]));
""")
    assert got == [{"k": "image", "src": "https://pictures.example/a.png"},
                   []]


def test_a_saved_slide_is_named_by_the_number_it_wears():
    """Slide 2 has two versions: the slide after them is 3, on the strip
    and in the picture's name, and a version says which one it is."""
    got = _run([(STRIP, "altRunOf"), (STRIP, "slideIsAltOf"),
                (STRIP, "slideNoOf"), (STRIP, "slideNo"),
                (STRIP, "slideIsAlt"), (STRIP, "slideCount"),
                (PICTURES, "spFileName")], """
var pres={slides:[{},{alt:'g'},{alt:'g'},{}]};
for(var k=0;k<8;k++) pres.slides.push({});
function isStarboard(){return false;}
function spWord(){return 'slide';}
function spBase(){return 'Talk';}
var ents=pres.slides.map(function(s,i){return {i:i};});
console.log(JSON.stringify([spFileName(ents[3],ents,'png'),
  spFileName(ents[2],ents,'png'),spFileName(ents[1],ents,'png'),
  spFileName(ents[3],ents,'png',true),spFileName(ents[11],ents,'png',true)]));
""")
    assert got == ["Talk slide 3.png", "Talk slide 2 version 2.png",
                   "Talk slide 2.png", "Slide 03.png", "Slide 11.png"]


LATE = """
var said=[],A={name:'Talk',slides:[{sid:'a',annots:[]},{sid:'b',annots:[]}]};
var pres=A,cur=1,objInto=-1;
function ensureSids(){}
function nameOnScreen(){return pres.name;}
function isLogbook(){return false;}
function slideNo(i){return i+1;}
function toast(t){said.push(t);}
function got(ask){var s=placeSlide(ask);placeSaid(ask,s?{}:null,
  'The picture','Placed');return s?s.sid:null;}
"""
LATE_FNS = [(IMAGES, "placeAsk"), (IMAGES, "placeSlide"),
            (IMAGES, "placeSaid")]


def test_a_picture_goes_on_the_slide_it_was_asked_for():
    got = _run(LATE_FNS, LATE + """
var ask=placeAsk(),out=[got(ask)];
cur=0;out.push(got(ask));
/* the slides brought back by an undo are new objects of the same deck */
pres={name:'Talk',slides:JSON.parse(JSON.stringify(A.slides))};
out.push(got(ask));
pres.slides.pop();out.push(got(ask));
pres={name:'Other',slides:[{sid:'b',annots:[]}]};out.push(got(ask));
console.log(JSON.stringify([out,said]));
""")
    assert got[0] == ["b", "b", "b", None, None]
    assert got[1] == [
        "Placed", "The picture is on slide 2", "The picture is on slide 2",
        "The picture was not placed: the slide was deleted",
        "The picture was not placed: “Talk” is not open"]


def test_a_picture_asked_for_a_frame_remembers_the_frame():
    got = _run(LATE_FNS, LATE + """
A.slides[1].annots=[{k:'image',oid:'o1'},{k:'image',oid:'o2'}];
objInto=1;var one=placeAsk(),two=placeAsk();
console.log(JSON.stringify([one.f,two.f,objInto]));
""")
    # the frame is filled once, by the picture asked for it
    assert got == ["o2", "", -1]


def test_a_picture_taken_elsewhere_drops_a_file_its_project_has_not():
    """A slide, one object or a flip book put into another file keeps the
    project file a picture came from only where that project has it."""
    got = _run([(PROJECTS, "projEachImage"), (PROJECTS, "projPicUntie")], """
function projPicTieHere(id){return id==='here';}
var pic=function(id){return {k:'image',src:'data:image/png;base64,x',pf:id};};
var sl={annots:[pic('here'),pic('gone'),{k:'text',text:'pf'}]};
var one=pic('gone'),book={k:'flip',frames:[pic('gone'),pic('here')]};
projPicUntie([sl]);projPicUntie([one]);projPicUntie([book]);
console.log(JSON.stringify([sl.annots.map(function(a){return a.pf||null;}),
  one.pf||null,book.frames.map(function(f){return f.pf||null;})]));
""")
    assert got == [["here", None, None], None, [None, "here"]]


def test_the_ends_of_a_line_are_measured_on_the_slide_on_screen_only():
    """Any other slide's lines are worked out from what the slide stores:
    the boxes on screen are not that slide's."""
    got = _run([(SELECTING, "tiedEnds")], """
var stage={querySelector:function(){return 'the layer';}},cur=0,asked=[];
function arrowEnds(l,s,a,i){asked.push([l,i]);return {};}
var line={k:'arrow',c1:{i:0}};
var pres={slides:[{annots:[{k:'rect'},line]},
  {annots:[{k:'rect'},{k:'arrow'},line]}]};
tiedEnds(pres.slides[0]);tiedEnds(pres.slides[1]);
console.log(JSON.stringify(asked));
""")
    assert got == [["the layer", 1], [None, 2]]


def test_the_sheet_that_takes_the_drag_lies_over_what_a_board_shows():
    """On a slide it is the slide. A board has no edge, so there it is the
    part of the board in view, again each time the view moves."""
    got = _run([(IMAGES, "lassoLay")], """
var sh={style:{}},board=false;
var stage={querySelector:function(q){return q.indexOf('.cl-sheet')>0?sh:null;}};
function isStarboard(){return board;}
function sbViewRect(){return {x:310,y:-40,w:120,h:90};}
lassoLay();var slide=JSON.stringify(sh.style);
board=true;lassoLay();
console.log(JSON.stringify([slide,sh.style]));
""")
    assert got == ["{}", {"left": "310%", "top": "-40%", "width": "120%",
                          "height": "90%"}]
    assert "lassoLay();" in lift_fn(BOARD, "sbPlace")
