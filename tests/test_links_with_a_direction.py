"""A link is an arrow with a type.

Linked objects were once a clone set marked ``loose``: an object was in
one set at most and Link refused anything already in one. A link is now
one arrow, `lnk` on the object that matches, naming the matched object by
its `lid`, so an object can be matched by any number of objects. Link
lines are coloured by type with a direction arrow, the link graph opens
a pop-up, and links can be snipped and their type changed.

The rules are run here, lifted out of the deck as it ships, in a JS
engine (helpers_js); the entry points are checked as text.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import (
    effects_js,
    js_engine,
    lift_fn,
    lift_var,
    shapes_js,
)
from junoview import assets

LIFT_VARS = ("MATCH_PROPS", "CMP_SKIP", "CMP_SWITCHES", "CMP_FIELDS",
             "CMP_FINE_FIELDS",
             "CMP_OWN", "CMP_LOOK", "LNK_AXES", "LNK_TYPES", "LNK_COL",
             "LNK_SLIDE_KEYS", "SHADOWABLE")
LIFT_FNS = ("deep", "cmpGroupOf", "cmpFineGroupOf", "cmpCarries",
            "cmpLinks", "cmpLookOf", "cmpCopyField",
            "cmpOwn", "cmpCarry", "cmpShift", "cmpUnmark", "cpsItemOf",
            "lnkTypeOf", "lnkTypeName",
            "lnkTypesSay", "lnkMint", "lnkKey", "lnkScan", "lnkIdOf",
            "lnkRemapSlideCopy", "lnkLinkSlideCopies",
            "lnkEdgesOf", "lnkAdd", "lnkDrop", "lnkTidy", "lnkDropAll",
            "lnkBoxOf", "lnkModelBox", "lnkDrawnBox", "lnkGap", "lnkApply",
            "lnkNearOf",
            "lnkOnALink", "lnkCloneMates", "lnkPushFrom", "lnkFromLoose",
            "lnkSplitOld", "lnkCross", "lnkJoins", "lnkHoldShape",
            "lnkPicFit", "lnkAmong", "lnkStateOf", "lnkObjCount",
            "lnkCentre", "lnkTypeRelevant", "isFigure", "cropRound")
#: what the lifted functions reach for in the deck, stood in for
STUBS = """
var pres={slides:[]},cur=-1,stage=null,lnkSeq=0;
function nextAnimOrder(){return 1;}
function autoTall(a){return a.k==='text';}
function partOf(){return 'figure';}
function cmpStore(){return pres.components||{};}
function cmpInstances(){return [];}
function cmpPush(){}
function at(si,i){return {si:si,i:i,a:pres.slides[si].annots[i]};}
function out(v){console.log(JSON.stringify(v));}
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = shapes_js() + "\n".join(
        [lift_var(src, v) for v in LIFT_VARS]
        + [effects_js()]
        + [lift_fn(src, f) for f in LIFT_FNS])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(STUBS + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


#: one slide: a caption 30 wide, a shape 20 wide, a picture 40 wide
SLIDE = ("pres={slides:[{annots:["
         "{k:'text',x:5,y:5,w:30,text:'Caption',size:4},"
         "{k:'rect',x:60,y:8,w:20,h:12},"
         "{k:'image',x:10,y:40,w:40,h:30}]}]};")


def test_heaps_of_objects_link_to_one():
    # a second link to an object already linked is not refused: two links
    # to the caption, one at a time, both hold
    got = _run(SLIDE + """
      var sc=lnkScan();
      var a=lnkAdd(sc,at(0,0),at(0,1),'w');
      sc=lnkScan();
      var b=lnkAdd(sc,at(0,0),at(0,2),'w');
      sc=lnkScan();
      out({a:a,b:b,edges:sc.edges.length,
           lid:!!pres.slides[0].annots[0].lid,
           f1:pres.slides[0].annots[1].lnk,
           f2:pres.slides[0].annots[2].lnk});""")
    assert got["a"] and got["b"] and got["edges"] == 2 and got["lid"]
    assert got["f1"][0]["k"] == "w" and got["f2"][0]["k"] == "w"
    assert got["f1"][0]["of"] == got["f2"][0]["of"]


def test_a_slide_copy_links_to_its_own_objects():
    copy = assets.load("js/deck/55-sections-and-strip.js")
    assert "var cp=deep(source);\n    lnkRemapSlideCopy(cp);" in copy
    got = _run("""
      pres={slides:[
        {annots:[
          {k:'rect',lid:'inside'},
          {k:'text',lnk:[{of:'inside',k:'w'},{of:'outside',k:'h'}]}]},
        {annots:[{k:'rect',lid:'outside'}]}]};
      var cp=deep(pres.slides[0]);
      lnkRemapSlideCopy(cp);pres.slides.push(cp);
      var a=cp.annots;
      out({lid:a[0].lid,links:a[1].lnk,
        edges:lnkScan().edges.map(function(e){
          return [e.from.si,e.to.si,e.k];})});
    """)
    assert got["lid"] != "inside"
    assert got["links"] == [
        {"of": got["lid"], "k": "w"},
        {"of": "outside", "k": "h"},
    ]
    # The copied internal link points within slide 3. Its external link still
    # reaches slide 2; neither falls back to the original object on slide 1.
    assert [2, 2, "w"] in got["edges"]
    assert [1, 2, "h"] in got["edges"]


def test_a_linked_slide_clone_enrols_only_the_objects_copied_now():
    got = _run("""
      pres={slides:[{annots:[
        {k:'text',x:5,y:5,w:30,h:10,text:'Original'},
        {k:'rect',x:50,y:40,w:20,h:20,bg:'#123456'}]}]};
      var cp=deep(pres.slides[0]);lnkRemapSlideCopy(cp);pres.slides.push(cp);
      var made=lnkLinkSlideCopies(0,1);
      pres.slides[1].annots.push({k:'text',x:1,y:1,w:10,h:5,text:'Local'});
      pres.slides[0].annots[0].text='Changed';
      lnkPushFrom(lnkScan(),[at(0,0)]);
      out({made:made,copy:pres.slides[1].annots[0].text,
        sourceCount:pres.slides[0].annots.length,
        copyCount:pres.slides[1].annots.length,
        localLinked:!!pres.slides[1].annots[2].lnk});
    """)
    assert got["made"] > 0
    assert got["copy"] == "Changed"
    assert got["sourceCount"] == 2 and got["copyCount"] == 3
    assert not got["localLinked"]


def test_a_change_goes_both_ways_and_the_arrows_stay():
    # afterwards the change goes both ways, but the arrow marks the
    # central link
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');
      lnkAdd(sc,at(0,1),at(0,2),'w');   // a chain: caption > shape > picture
      lnkApply(at(0,0),at(0,1),['w']);
      var an=pres.slides[0].annots;
      var was=JSON.stringify(lnkScan().edges.map(function(e){
        return [e.from.i,e.to.i,e.k];}));
      an[0].w=50;                              // the caption is resized
      var r=lnkPushFrom(lnkScan(),[at(0,0)]);
      var down=[an[1].w,an[2].w,r.n];
      an[2].w=11;                              // the picture, by hand
      var r2=lnkPushFrom(lnkScan(),[at(0,2)]);
      var r3=lnkPushFrom(lnkScan(),[at(0,1)]); // nothing has changed
      out({down:down,up:[an[0].w,an[1].w,an[2].w,r2.n],again:r3.n,
        same:was===JSON.stringify(lnkScan().edges.map(function(e){
          return [e.from.i,e.to.i,e.k];}))});""")
    # the caption reaches the shape, and the shape the picture
    assert got["down"] == [50, 50, 2]
    # the end of the chain, changed by hand, reaches back up it
    assert got["up"] == [11, 11, 11, 2]
    assert got["again"] == 0       # a push that changes nothing says so
    assert got["same"]             # and no arrow has turned round


def test_a_change_reaches_a_star_through_the_middle():
    # "heaps of objects linked to one": a change to one of the heap reaches
    # the object they are linked to, and through it the rest of the heap
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'fill');lnkAdd(sc,at(0,0),at(0,2),'fill');
      var an=pres.slides[0].annots;
      an[2].bg='#123456';
      lnkPushFrom(lnkScan(),[at(0,2)]);
      out([an[0].bg,an[1].bg]);""")
    assert got == ["#123456", "#123456"]


def test_a_type_stops_where_no_link_carries_it():
    # caption -Width- shape -Height- picture: the caption's width reaches
    # the shape and stops, and the picture keeps its height
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,1),at(0,2),'h');
      var an=pres.slides[0].annots;
      an[1].h=99;an[2].h=7;                    // apart, as a deck may be
      an[0].w=50;
      lnkPushFrom(lnkScan(),[at(0,0)]);
      out([an[1].w,an[1].h,an[2].w,an[2].h]);""")
    assert got == [50, 99, 40, 7]


def test_a_type_goes_round_a_ring_by_its_own_links():
    # the fill reaches the shape the long way, by the picture, although
    # the shape was reached first by its text link
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'turn');
      lnkAdd(sc,at(0,0),at(0,2),'fill');
      lnkAdd(sc,at(0,1),at(0,2),'fill');
      var an=pres.slides[0].annots;
      an[0].bg='#123456';an[0].rot=9;
      lnkPushFrom(lnkScan(),[at(0,0)]);
      out([an[1].rot,an[1].bg,an[2].bg,an[2].rot||0]);""")
    assert got == [9, "#123456", "#123456", 0]


def test_objects_that_changed_together_take_nothing_from_each_other():
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');
      var an=pres.slides[0].annots;
      an[0].w=50;an[1].w=60;
      var r=lnkPushFrom(lnkScan(),[at(0,0),at(0,1)]);
      out([an[0].w,an[1].w,r.n]);""")
    assert got == [50, 60, 0]


def test_width_height_x_and_y_each_carry_their_own():
    got = _run("""
      function fresh(k){
        pres={slides:[{annots:[{k:'rect',x:10,y:20,w:30,h:40},
          {k:'rect',x:50,y:60,w:15,h:25}]}]};
        lnkApply(at(0,0),at(0,1),k);
        var b=pres.slides[0].annots[1];
        return [b.x,b.y,b.w,b.h];
      }
      out({w:fresh(['w']),h:fresh(['h']),x:fresh(['x']),y:fresh(['y']),
        all:fresh(['w','h','x','y'])});""")
    assert got == {"w": [50, 60, 30, 25], "h": [50, 60, 15, 40],
                   "x": [10, 60, 15, 25], "y": [50, 20, 15, 25],
                   "all": [10, 20, 30, 40]}


def test_each_edge_lines_up_its_own_way():
    # the X and Y positions have multiple edge options
    got = _run("""
      function fresh(k){
        pres={slides:[{annots:[{k:'rect',x:10,y:20,w:30,h:40},
          {k:'rect',x:50,y:60,w:10,h:20}]}]};
        lnkApply(at(0,0),at(0,1),[k]);
        var b=pres.slides[0].annots[1];
        return [b.x,b.y,b.w,b.h];
      }
      out({x:fresh('x'),xc:fresh('xc'),xr:fresh('xr'),
           y:fresh('y'),yc:fresh('yc'),yb:fresh('yb')});""")
    assert got == {"x": [10, 60, 10, 20], "xc": [20, 60, 10, 20],
                   "xr": [30, 60, 10, 20], "y": [50, 20, 10, 20],
                   "yc": [50, 30, 10, 20], "yb": [50, 40, 10, 20]}


def test_a_group_takes_one_row_at_a_time():
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,1),at(0,2),'x');
      lnkAdd(sc,at(0,1),at(0,2),'y');
      sc=lnkScan();
      lnkAdd(sc,at(0,1),at(0,2),'xc');
      out(lnkScan().edges.map(function(e){return e.k;}).sort());""")
    assert got == ["xc", "y"]


def test_a_group_is_one_row_either_way_round():
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,1),at(0,2),'x');
      sc=lnkScan();
      lnkAdd(sc,at(0,2),at(0,1),'xr');
      out(lnkScan().edges.map(function(e){return [e.from.i,e.to.i,e.k];}));
    """)
    assert got == [[2, 1, "xr"]]


def test_a_group_s_row_says_its_group_in_a_sentence():
    got = _run("out([lnkTypeName('xc'),lnkTypeName('yb'),lnkTypeName('w'),"
               "lnkTypesSay(['yc','w'])]);")
    assert got == ["X position, centres", "Y position, bottom edges", "Width",
                   "Width, Y position, centres"]


def test_a_box_on_another_slide_is_reckoned_from_its_lines():
    got = _run("""
      var one=lnkDrawnBox({si:0,i:0,a:{k:'text',x:10,y:20,w:50,size:4,
        text:'Short'}});
      var two=lnkDrawnBox({si:0,i:0,a:{k:'text',x:10,y:20,w:50,size:4,
        text:'Short\\nand a second line'}});
      out([one.b>20,two.b>one.b]);""")
    assert got == [True, True]


def test_a_rounding_is_not_a_move():
    got = _run("""
      pres={slides:[{annots:[{k:'rect',x:10,y:20,w:30,h:40},
        {k:'rect',x:20.01,y:60,w:10,h:20}]}]};
      out(lnkGap(at(0,0),at(0,1),'c'));""")
    assert got == 0


def test_a_line_moves_by_x_and_y_and_takes_no_box_size():
    got = _run("""
      pres={slides:[{annots:[{k:'rect',x:10,y:20,w:30,h:40},
        {k:'arrow',x1:50,y1:60,x2:70,y2:90,mid:[[60,70]]}]}]};
      lnkApply(at(0,0),at(0,1),['x','w','h']);
      out(pres.slides[0].annots[1]);""")
    assert (got["x1"], got["x2"], got["y1"], got["y2"]) == (10, 30, 60, 90)
    assert got["mid"] == [[20, 70]] and "w" not in got


def test_size_and_position_links_open_as_two_each():
    got = _run("""
      var p={slides:[{annots:[
        {k:'rect',lnk:[{of:'lA',k:'size'},{of:'lA',k:'text'},
          {of:'lB',k:'place'}]},
        {k:'text',lid:'lA'},null]}]};
      lnkSplitOld(p);
      out(p.slides[0].annots[0].lnk);""")
    assert got == [{"of": "lA", "k": "w"}, {"of": "lA", "k": "h"},
                   {"of": "lA", "k": "text"},
                   {"of": "lB", "k": "x"}, {"of": "lB", "k": "y"}]


def test_two_arrows_at_each_other_end_instead_of_going_round():
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');
      lnkAdd(sc,at(0,1),at(0,0),'w');
      var an=pres.slides[0].annots;an[1].w=33;
      var r=lnkPushFrom(lnkScan(),[at(0,1)]);
      out([an[0].w,r.n]);""")
    assert got == [33, 1]


def test_each_type_carries_its_own_thing_and_no_more():
    got = _run(SLIDE + """
      var an=pres.slides[0].annots;
      an[0].color='#ff0000';an[0].b=1;an[0].bg='#00ff00';
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'text');
      lnkApply(at(0,0),at(0,1),['text']);
      var t=deep(an[1]);
      lnkAdd(lnkScan(),at(0,0),at(0,2),'x');
      lnkAdd(lnkScan(),at(0,0),at(0,2),'y');
      lnkApply(at(0,0),at(0,2),['x','y']);
      out({t:t,p:[an[2].x,an[2].y,an[2].w]});""")
    # Text style: the colour and the bold, not the fill, size or spot
    assert got["t"]["color"] == "#ff0000" and got["t"]["b"] == 1
    assert "bg" not in got["t"] and got["t"]["w"] == 20 \
        and got["t"]["x"] == 60
    # Position: the corner only; the picture keeps its own width
    assert got["p"] == [5, 5, 40]


def test_a_text_box_matched_in_size_keeps_growing_with_its_words():
    got = _run("""
      pres={slides:[{annots:[{k:'text',x:0,y:0,w:30,text:'a'},
        {k:'text',x:0,y:30,w:10,fh:20,text:'b'},
        {k:'rect',x:50,y:0,w:10,h:10}]}]};
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,0),at(0,1),'h');
      lnkApply(at(0,0),at(0,1),['w','h']);
      lnkAdd(sc,at(0,2),at(0,1),'w');lnkAdd(sc,at(0,2),at(0,1),'h');
      var an=pres.slides[0].annots;
      var t1=deep(an[1]);
      lnkApply(at(0,2),at(0,1),['w','h']);
      out({t1:t1,t2:deep(an[1])});""")
    assert got["t1"]["w"] == 30 and "fh" not in got["t1"]
    # a box's height becomes the text box's fixed height
    assert got["t2"]["w"] == 10 and got["t2"]["fh"] == 10


#: a wide picture and a square one, boxes 40 by 30 and 20 by 20
PICS = ("pres={slides:[{annots:["
        "{k:'image',x:5,y:5,w:40,h:30},"
        "{k:'image',x:50,y:5,w:20,h:20},"
        "{k:'image',x:75,y:5,w:10,h:15},"
        "{k:'rect',x:5,y:50,w:30,h:10},"
        "{k:'text',x:50,y:50,w:30,h:9,text:'Words'}]}]};")


def test_a_picture_scales_to_the_one_size_it_took():
    # linking just the width, not the height, must not add border padding
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'w');
      var w=lnkApply(at(0,0),at(0,1),['w']);
      var box=[an[1].x,an[1].y,an[1].w,an[1].h];
      an[0].w=30;an[0].h=22.5;              // the other one, smaller
      var r=lnkPushFrom(lnkScan(),[at(0,0)]);
      out({w:w,box:box,push:[an[1].w,an[1].h,r.n]});""")
    assert got["w"] == "h"                  # it says what else moved
    assert got["box"] == [50, 5, 40, 40]    # by its top left corner
    assert got["push"] == [30, 30, 1]


def test_height_alone_scales_the_width():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'h');
      lnkApply(at(0,0),at(0,1),['h']);
      out([an[1].w,an[1].h]);""")
    assert got == [30, 30]


def test_both_sizes_leave_no_shape_to_hold():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,0),at(0,1),'h');
      lnkApply(at(0,0),at(0,1),['w','h']);
      var first=[an[1].w,an[1].h];
      an[0].w=33;
      lnkPushFrom(lnkScan(),[at(0,0)]);
      // ticking Width on a pair linked in Height: the height stays matched
      sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,2),'h');
      lnkApply(at(0,0),at(0,2),['h']);
      sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,2),'w');
      lnkApply(at(0,0),at(0,2),['w']);
      out({first:first,again:[an[1].w,an[1].h],pair:[an[2].w,an[2].h]});""")
    assert got["first"] == [40, 30]
    assert got["again"] == [33, 30]
    assert got["pair"] == [33, 30]


def test_only_what_holds_a_shape_scales():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,3),'w');
      lnkApply(at(0,0),at(0,3),['w']);
      var rect=[an[3].w,an[3].h];
      an[3].w=30;an[3].lockar=1;            // Lock aspect ratio
      lnkApply(at(0,0),at(0,3),['w']);
      var locked=[an[3].w,an[3].h];
      lnkAdd(sc,at(0,0),at(0,4),'w');
      lnkApply(at(0,0),at(0,4),['w']);
      out({rect:rect,locked:locked,text:[an[4].w,an[4].h]});""")
    assert got["rect"] == [40, 10]          # a shape is any shape you like
    assert got["locked"] == [40, 13.3333]
    assert got["text"] == [40, 9]           # its height is its words'


def test_a_picture_s_new_height_goes_on_along_a_height_link():
    # picture 0 -width- picture 1 -height- picture 2
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,1),at(0,2),'h');
      an[1].w=20;an[1].h=20;an[2].w=10;an[2].h=20;
      an[0].w=30;
      lnkPushFrom(lnkScan(),[at(0,0)]);
      out({one:[an[1].w,an[1].h],two:[an[2].w,an[2].h]});""")
    assert got["one"] == [30, 30]
    assert got["two"] == [15, 30]           # its own shape, the height's


def test_a_shape_held_in_a_ring_still_ends():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,1),at(0,2),'h');
      lnkAdd(sc,at(0,2),at(0,0),'w');
      an[1].w=20;an[1].h=20;an[2].w=10;an[2].h=20;
      an[0].w=30;
      var r=lnkPushFrom(lnkScan(),[at(0,0)]);
      var r2=lnkPushFrom(lnkScan(),[at(0,0)]);
      out({n:r.n,w:an[0].w,again:r2.n});""")
    assert got["w"] == 30                    # the one that changed takes none


def test_a_push_that_changes_no_size_changes_no_picture():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots;
      lnkAdd(sc,at(0,0),at(0,1),'w');
      lnkApply(at(0,0),at(0,1),['w']);
      out(lnkPushFrom(lnkScan(),[at(0,0)]).n);""")
    assert got == 0


def test_the_state_of_the_links_among_a_selection():
    got = _run(PICS + """
      var sc=lnkScan(),an=pres.slides[0].annots,sel=[an[0],an[1],an[2]];
      lnkAdd(sc,at(0,0),at(0,1),'w');
      lnkAdd(sc,at(0,0),at(0,1),'text');
      lnkAdd(sc,at(0,2),at(0,1),'w');     // through 1, so all three are joined
      lnkAdd(sc,at(0,0),at(0,3),'h');     // to an object not selected
      var ed=lnkAmong(lnkScan(),sel);
      out({st:lnkStateOf(ed,sel),n:ed.length,objs:lnkObjCount(ed),
           centre:lnkCentre(ed,an[0],an[1]),rev:lnkCentre(ed,an[1],an[0]),
           even:lnkCentre(ed,an[1],an[3]),
           two:lnkStateOf(lnkAmong(lnkScan(),[an[0],an[1]]),[an[0],an[1]])});""")
    assert got["st"] == {"w": "on", "text": "some"}
    assert got["n"] == 3 and got["objs"] == 3
    # the arrows' tails: 0 is what two links were matched to, 1 is none
    assert got["centre"] == "first" and got["rev"] == "last"
    assert got["even"] is None
    assert got["two"] == {"w": "on", "text": "on"}


def test_snip_drops_the_link_and_a_name_nothing_points_at():
    got = _run(SLIDE + """
      var sc=lnkScan();
      lnkAdd(sc,at(0,0),at(0,1),'w');lnkAdd(sc,at(0,0),at(0,1),'fill');
      sc=lnkScan();
      var n1=lnkDrop(sc,at(0,0),at(0,1),'fill');
      var mid=deep(pres.slides[0].annots);
      var n2=lnkDrop(lnkScan(),at(0,0),at(0,1),null);
      out({n1:n1,n2:n2,mid:mid,end:pres.slides[0].annots});""")
    assert got["n1"] == 1 and got["mid"][1]["lnk"] == [
        {"of": got["mid"][0]["lid"], "k": "w"}]
    assert got["n2"] == 1
    assert "lnk" not in got["end"][1] and "lid" not in got["end"][0]


def test_a_link_to_an_object_gone_is_not_read():
    got = _run(SLIDE + """
      var sc=lnkScan();lnkAdd(sc,at(0,0),at(0,1),'w');
      pres.slides[0].annots.splice(0,1);
      out(lnkScan().edges.length);""")
    assert got == 0


def test_a_copied_name_is_not_the_object_it_names():
    # a copied slide carries its objects' lids: the first keeps the name,
    # and linking the copy gives the copy a name of its own
    got = _run(SLIDE + """
      var sc=lnkScan();lnkAdd(sc,at(0,0),at(0,1),'w');
      pres.slides.push(deep(pres.slides[0]));
      sc=lnkScan();
      var first=sc.by[pres.slides[0].annots[0].lid].si;
      lnkAdd(sc,at(1,0),at(1,2),'w');
      out({first:first,edges:lnkScan().edges.length,
        same:pres.slides[0].annots[0].lid===pres.slides[1].annots[0].lid});""")
    # slide 1's copy of the follower follows the original; the new link
    # names the copy by a new name
    assert got == {"first": 0, "edges": 3, "same": False}


def test_t748_linked_sets_open_as_links():
    got = _run("""
      var p={components:{c1:{name:'Linked objects',loose:1,
          links:['size','text'],w:10,h:10,items:[]},
        c2:{name:'Clones',w:10,h:10,items:[]}},
        slides:[{annots:[{k:'text',cmp:'c1',ci:0,cinst:'i1',w:30},
          {k:'rect',cmp:'c1',ci:0,cinst:'i2',w:30},
          {k:'rect',cmp:'c2',ci:0,cinst:'i3'}]}]};
      lnkFromLoose(p);
      out(p);""")
    a = got["slides"][0]["annots"]
    assert "c1" not in got["components"] and "c2" in got["components"]
    assert "cmp" not in a[0] and "cmp" not in a[1] and a[2]["cmp"] == "c2"
    # in the types' own order: text style, then the two sizes
    assert a[1]["lnk"] == [{"of": a[0]["lid"], "k": "text"},
                           {"of": a[0]["lid"], "k": "w"},
                           {"of": a[0]["lid"], "k": "h"}]


def test_t748_sets_open_while_the_script_is_still_being_read():
    # normPres first runs at script evaluation, before this part's vars
    # (and 40's CMP_SWITCHES) are set: the first cut of lnkFromLoose read
    # CMP_SWITCHES there, threw, and the editor never booted
    got = _run("""
      CMP_SWITCHES=undefined;LNK_TYPES=undefined;LNK_COL=undefined;
      lnkSeq=undefined;
      var p={components:{c1:{loose:1,links:['size'],items:[]}},
        slides:[{annots:[{k:'text',cmp:'c1',ci:0,cinst:'i1'},
          {k:'rect',cmp:'c1',ci:0,cinst:'i2'}]}]};
      lnkFromLoose(p);
      var a=p.slides[0].annots;
      out({lid:a[0].lid,lnk:a[1].lnk});""")
    assert got["lid"].startswith("l") and "NaN" not in got["lid"]
    assert got["lnk"] == [{"of": got["lid"], "k": "w"},
                          {"of": got["lid"], "k": "h"}]


def test_a_cut_crosses_a_line():
    got = _run("out([lnkCross(0,0,10,10,0,10,10,0),"
               "lnkCross(0,0,10,0,0,5,10,5)]);")
    assert got == [True, False]


def test_every_type_has_a_colour():
    got = _run("out(LNK_TYPES.map(function(r){return LNK_COL[r[0]];}));")
    assert len(got) == 27 and all(c and c.startswith("#") for c in got)
    # a colour a type, the X and the Y group's rows sharing their group's
    assert len(set(got)) == 23


def test_link_options_only_show_when_the_objects_can_use_them():
    got = _run("out({imageText:lnkTypeRelevant('textSize',[{k:'image'}]),"
               "imagePic:lnkTypeRelevant('picture',[{k:'image'}]),"
               "textPic:lnkTypeRelevant('picture',[{k:'text'}]),"
               "textBg:lnkTypeRelevant('bgOpacity',[{k:'text'}]),"
               "mixedText:lnkTypeRelevant('font',[{k:'text'},{k:'image'}])});")
    assert got == {"imageText": False, "imagePic": True, "textPic": False,
                   "textBg": True, "mixedText": False}
    # a flip book's pages take corrections, and every kind on a slide
    # can cast a shadow
    got = _run("out({flipPic:lnkTypeRelevant('picture',[{k:'flip'}]),"
               "flipCrop:lnkTypeRelevant('crop',[{k:'flip'}]),"
               "arrowShd:lnkTypeRelevant('shadow',[{k:'arrow'}]),"
               "rectShd:lnkTypeRelevant('shadow',[{k:'rect'}]),"
               "tableShd:lnkTypeRelevant('shadow',[{k:'table'}]),"
               "webShd:lnkTypeRelevant('shadow',[{k:'web'}])});")
    assert got == {"flipPic": True, "flipCrop": False, "arrowShd": True,
                   "rectShd": True, "tableShd": True, "webShd": True}


def test_text_and_background_opacity_are_real_independent_fields(out):
    assert "opacityBlock(menu,a,'Text opacity','txop'" in out
    assert "opacityBlock(ob,a,'Background opacity','bgop'" in out
    # text opacity belongs to Text, not the Fill / Border surface
    fill = out[out.index("function boxStyleBlocks(menu,mode){"):
               out.index("  /* ---- Live preview")]
    assert "'Text opacity'" not in fill
    assert "if(a.txop!=null) tx2.style.opacity=a.txop;" in out
    assert "d2.style.setProperty('--an-bg-op',(a.bgop*100)+'%');" in out
    css = assets.deck_css()
    assert "var(--an-box-bg) var(--an-bg-op),transparent" in css


# -- the doors, as text ------------------------------------------------------

def test_the_doors_are_on_the_object_tab():
    html = assets.deck_html()
    for cid, word in (("fmt-lnk-colours", "Highlight linked objects"),
                      ("fmt-lnk-graph", "Link graph"),
                      ("fmt-lnk-lines", "Show link lines"),
                      ("fmt-lnk-snip", "Snip links")):
        at = html.index('id="' + cid + '"')
        assert word in html[at:at + 500], cid


def test_the_link_pop_up_says_it_in_the_owners_words():
    src = assets.deck_js()
    pop = lift_fn(src, "cmpLinkPop")
    assert "menuHead(m,'Match the objects');" in pop
    assert "menuHead(m,'Match to');" in pop
    assert "'Last selected'" in pop and "'First selected'" in pop
    assert "The one selected" not in src
    assert "keep the same on all of them" not in pop.lower()


def test_link_is_also_a_two_click_canvas_picker():
    src = assets.deck_js()
    start = lift_fn(src, "lnkPickStart")
    hit = lift_fn(src, "lnkPickHit")
    assert "idxs.length>=2" in start and "cmpLinkPop(btn)" in start
    assert "first:idxs.length?idxs[0]:null" in start
    assert "selectMany(layer,[first,idx]);" in hit
    assert "cmpLinkNow();" in hit
    assert "lnkPickCancel(false)" in src
    assert "lnkPickLeave()" in src


def test_following_runs_from_mark_dirty_after_the_clones():
    src = assets.deck_js()
    md = lift_fn(src, "markDirty")
    assert md.index("cmpFollowSel()") < md.index("lnkFollowSel()")
    assert "lnkFromLoose(out)" in lift_fn(src, "normPres")


def test_a_copy_links_to_the_copy_it_was_copied_with():
    # a copy of a matched object is a new object; a copy of an object
    # that matches it matches the copy when both were copied together,
    # and the original otherwise
    src = assets.deck_js()
    got = _run(lift_fn(src, "independentCopies") + lift_fn(src, "refStripEq") + """
      function nextGrp(){return 1;}
      function figId(){return 'f9';}
      function nextCinst(){return 'i9';}
      var cs=independentCopies([{k:'text',lid:'lA'},
        {k:'rect',lnk:[{of:'lA',k:'size'}]},
        {k:'rect',lnk:[{of:'lB',k:'fill'}]}],{annots:[]},null);
      out(cs);""")
    assert got[0]["lid"] != "lA"
    assert got[1]["lnk"] == [{"of": got[0]["lid"], "k": "size"}]
    assert got[2]["lnk"] == [{"of": "lB", "k": "fill"}]
