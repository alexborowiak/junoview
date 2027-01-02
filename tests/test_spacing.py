"""Design > Spacing changes the gaps and keeps the layout.

A slide is cut into rows and columns (spcCut) and laid out again with the
wanted gap (spcPage). Both are run here as they ship, in page millimetres.
"""

from __future__ import annotations

import json

import junoview.assets as assets
from helpers_js import lift_fn, run_json

PURE = ("spcW", "spcH", "spcBox", "spcPieces", "spcCut", "spcFlex", "spcStiff",
        "spcHead", "spcHolds", "spcGap", "spcFills", "spcLay", "spcOne",
        "spcJoin", "spcAt", "spcLevel", "spcKeeps", "spcDown", "spcSide",
        "spcPage")

SETUP = """
function u(id,l,t,r,b,kind,more){
  return {r:{l:l,t:t,r:r,b:b},u:Object.assign({id:id,kind:kind},more||{})};}
function names(n){
  return n.u?n.u.id:n.pile?{pile:n.pile.map(names)}
    :[n.dir].concat(n.kids.map(names));}
function rnd(v){return Math.round(v*10)/10;}
/* words: 10 mm a line, and 1000 mm of them on one line */
function tall(u,w){return u.lines?10*Math.ceil(u.lines/w):10;}
function page(list,g,o){
  o=o||{};
  var tree=list.kids?list:spcCut(list,10);
  var got=spcPage(tree,o.frame||{l:20,t:list[0].r.t,r:320,b:170},
    o.w||spcW(tree),{g:g,tall:tall,least:40,links:o.links,run:10},
    o.fw!==false,!!o.fh);
  var out={w:rnd(got.w),h:rnd(got.h)};
  got.out.forEach(function(p){
    out[p.u.id]=[rnd(p.x),rnd(p.y),rnd(p.w),rnd(p.h)];});
  return out;
}
"""


def _run(body):
    src = assets.load("js/deck/35a-spacing.js")
    return run_json("\n".join(lift_fn(src, f) for f in PURE) + SETUP
                    + "console.log(JSON.stringify(" + body + "));")


def test_a_slide_is_read_as_rows_and_columns():
    got = _run("""[
 /* a heading over words and a picture */
 names(spcCut([u('h',20,10,320,30,'text'),u('t',20,50,150,80,'text'),
   u('p',170,50,320,120,'pic')],10)),
 /* two columns, each a heading and its words */
 names(spcCut([u('a',20,10,150,25,'text'),u('b',170,10,320,25,'text'),
   u('c',20,28,150,60,'text'),u('d',170,28,320,70,'text')],10)),
 /* four pictures in level rows */
 names(spcCut([u('1',20,10,100,60,'pic'),u('2',160,10,240,60,'pic'),
   u('3',20,64,100,114,'pic'),u('4',160,64,240,114,'pic')],10)),
 /* on top of each other */
 names(spcCut([u('x',20,10,120,80,'pic'),u('y',50,30,150,100,'pic')],10)),
 /* boxes that run into each other a little are still side by side */
 names(spcCut([u('m',20,10,100,60,'pic'),u('n',97,10,180,60,'pic')],10)),
 /* a heading whose box runs into its words is over them */
 names(spcCut([u('h',20,10,100,20,'text'),u('t',20,16.5,100,60,'text')],
   10))]""")
    assert got[0] == ["down", "h", ["side", "t", "p"]]
    assert got[1] == ["side", ["down", "a", "c"], ["down", "b", "d"]]
    assert got[2] == ["down", ["side", "1", "2"], ["side", "3", "4"]]
    assert got[3] == {"pile": ["x", "y"]}
    assert got[4] == ["side", "m", "n"]
    assert got[5] == ["down", "h", "t"]


def test_the_gaps_change_and_the_sizes_do_not():
    """a picture with room round it stays the size it is"""
    got = _run("""[4,8,14].map(function(g){return page([
      u('h',20,10,320,30,'text',{head:1,top:1}),
      u('p',80,50,260,130,'pic')],g);})""")
    for g, q in zip((4, 8, 14), got, strict=True):
        assert q["h"] == [0, 0, 300, 10] or q["h"][2] == 300
        assert q["p"] == [60, 10 + g, 180, 80]


def test_a_full_slide_s_pictures_take_or_give_the_room():
    four = """[u('h',20,10,320,30,'text',{head:1,top:1}),
      u('1',20,40,160,100,'pic'),u('2',180,40,320,100,'pic'),
      u('3',20,110,160,170,'pic'),u('4',180,110,320,170,'pic')]"""
    tight, wide = _run(f"[2,20].map(function(g){{return page({four},g,"
                       "{fh:1});})")
    for q, g in ((tight, 2), (wide, 20)):
        # the same four, level, in their shape, and a gap apart
        assert q["1"][1] == q["2"][1] == 10 + g
        assert abs(q["3"][1] - q["1"][1] - q["1"][3] - g) < 0.2
        assert abs(q["2"][0] - q["1"][0] - q["1"][2] - g) < 0.2
        for k in "1234":
            assert abs(q[k][2] / q[k][3] - 140 / 60) < 0.05
        assert q["4"][1] + q["4"][3] <= 160.5
    assert tight["1"][2] > wide["1"][2]


def test_columns_of_words_fill_the_width_and_stay_two():
    got = _run("""page([u('h',20,10,320,30,'text',{head:1,top:1}),
      u('a',20,40,150,60,'text'),u('b',190,40,320,60,'text')],6)""")
    assert got["a"][0] == 0 and got["a"][2] == got["b"][2] == 147
    assert got["b"][0] == 153
    assert got["a"][1] == got["b"][1] == 16


def test_closing_a_wide_gap_does_not_blow_a_picture_up():
    got = _run("""page([u('m',20,40,60,60,'set'),u('p',220,20,320,80,'pic')],
      4)""")
    assert got["p"][2] == 125
    # the two are packed, a gap apart
    assert got["p"][0] - got["m"][0] - got["m"][2] == 4


def test_a_heading_stands_close_over_its_words():
    got = _run("""page([u('h',20,10,320,30,'text',{head:1}),
      u('t',20,50,320,70,'text')],10)""")
    assert got["t"][1] == 14


def test_an_arrow_keeps_room_between_the_things_it_joins():
    got = _run("""(function(){var a=u('a',20,40,80,70,'set'),
      b=u('b',140,40,200,70,'set');
      return page([a,b],4,{fw:false,links:[[b.u,a.u]]});})()""")
    assert got["b"][0] == 60 + 4 + 10


def test_a_caption_goes_under_its_picture_as_wide_as_it_was():
    got = _run("""(function(){
      var p=u('p',20,10,120,60,'pic'),c=u('c',20,70,120,80,'text',{cap:1});
      var two={r:spcBox([p,c]),dir:'down',pair:1,kids:[p,c]};
      return page([two,u('q',180,10,320,60,'text')],8,{fw:false});})()""")
    assert got["p"][:2] == [0, 0] and got["p"][2] == got["c"][2] == 100
    # half a gap
    assert got["c"][1] == got["p"][3] + 4


def test_a_caption_wider_than_its_picture_keeps_its_left_edge():
    got = _run("""(function(){
      var p=u('p',20,10,120,60,'pic'),c=u('c',20,64,126,74,'text',{cap:1});
      var two={r:spcBox([p,c]),dir:'down',pair:1,kids:[p,c]};
      return page([two],8,{fh:1,frame:{l:20,t:10,r:320,b:62}});})()""")
    assert got["p"][2] < 100
    assert got["p"][0] == got["c"][0] == 0


def test_what_nearly_stands_level_is_made_level():
    """at the top of a row, in the middle or at the foot of it"""
    got = _run("""[[6,40],[19,20],[40,6],[14,40]].map(function(v){
      var q=page([u('p',20,10,120,10+v[0]+v[1]+20,'pic'),
        u('t',140,10+v[0],240,30+v[0],'set')],6,{fw:false});
      return [q.t[1],rnd(v[0]+v[1])];})""")
    assert got == [[0, 46], [19.5, 39], [46, 46], [14, 54]]


def test_boxes_going_down_like_stairs_still_do():
    got = _run("""page([u('a',20,10,80,40,'set'),u('b',120,50,180,80,'set'),
      u('c',220,90,280,120,'set')],8,{fw:false})""")
    assert [got[k][1] for k in "abc"] == [0, 40, 80] and got["h"] == 110
    assert [got[k][0] for k in "abc"] == [0, 68, 136]


def test_stairs_stop_at_the_foot_of_the_page():
    """Words at the top left, a picture at the bottom right: the picture
    grows to fill the width, and the row it ends does not."""
    got = _run("""page({r:{l:20,t:10,r:331,b:184},dir:'down',kids:[
      u('h',20,10,222,34,'text',{head:1,top:1}),
      spcCut([u('t',20,57,138,69,'text'),u('p',230,118,331,184,'pic')],10)]},
      6,{w:311,fh:1,frame:{l:20,t:10,r:331,b:184}})""")
    assert got["p"][2] == 126.3              # a quarter larger, no more
    assert abs(got["p"][1] + got["p"][3] - 174) < 0.2
    assert got["t"][1] == 16                 # the words stay at the top


def test_a_name_up_the_side_of_a_figure_stays_as_near_it():
    got = _run("""(function(){
      var n=u('n',20,20,26,60,'set'),p=u('p',30,10,130,70,'pic');
      var both={r:spcBox([n,p]),dir:'side',kids:[n,p],near:1};
      return page([both,u('q',180,10,320,60,'text')],20,{fw:false});})()""")
    assert got["p"][0] - got["n"][0] - got["n"][2] == 4
    assert got["q"][0] - got["p"][0] - got["p"][2] == 20


def test_a_diagram_goes_as_one_and_a_row_of_boxes_does_not():
    src = assets.deck_js()
    got = run_json("\n".join(lift_fn(src, f) for f in (
        "spcBox", "overlapArea", "spcDiagrams")) + """
function b(id,l,t){return {id:id,r:{l:l,t:t,r:l+18,b:t+14}};}
function ids(links){return spcDiagrams(links).map(function(s){
  return s.map(function(q){return q.id;}).sort().join('');}).sort();}
var a=b('a',8,30),c=b('c',40,30),d=b('d',72,30),e=b('e',72,60),f=b('f',8,62);
console.log(JSON.stringify([
  ids([[a,c],[c,d]]),                     /* a row */
  ids([[a,f]]),                           /* a column */
  ids([[a,c],[c,d],[d,e]]),               /* round a corner */
  ids([[a,c],[f,e]]),                     /* two rows, nothing between */
  ids([[a,e],[c,d]]),                     /* a slanted pair; a row */
  ids([[a,e],[f,d]]),                     /* two that cross are one */
  ids([])]));""")
    assert got == [[], [], ["acde"], [], ["ae"], ["adef"], []]


def test_words_that_would_run_off_the_page_have_smaller_gaps():
    got = _run("""page([u('a',20,10,320,20,'text'),u('b',20,60,320,70,'text'),
      u('c',20,110,320,120,'text')],30,{frame:{l:20,t:10,r:320,b:70}})""")
    gap = got["b"][1] - got["a"][1] - 10
    assert got["h"] <= 60.5 and 10 < gap < 30


def test_a_row_stays_centred_or_on_the_left():
    """narrower than it was, a row keeps the side its neighbours keep to"""
    got = _run("""[page([u('p',100,10,240,60,'pic'),
        u('a',20,80,60,100,'set'),u('b',280,80,320,100,'set')],4),
      page([u('p',20,10,160,60,'pic'),
        u('a',20,80,60,100,'set'),u('b',280,80,320,100,'set')],4)]""")
    mid, left = got
    # centred: the middle of the pair is the middle of the picture
    assert abs((mid["a"][0] + mid["b"][0] + mid["b"][2]) / 2
               - (mid["p"][0] + mid["p"][2] / 2)) < 0.2
    assert left["a"][0] == left["p"][0] == 0


def test_spacing_says_what_it_did():
    src = assets.load("js/deck/35-arranging.js")
    got = run_json(lift_fn(src, "spacedSay") + """
console.log(JSON.stringify([spacedSay('tight',3),spacedSay('normal',1),
  spacedSay('airy',0),spacedSay('airy',null)]));""")
    assert got == ["Spaced closely. 3 objects moved",
                   "Spaced evenly. 1 object moved",
                   "Already spaced like that",
                   "There are no gaps to change on this slide"]


ROLES = """
var STYLE_DEFAULTS={title:1,h1:1,h2:1,body:1,caption:1,mine:1},
  ROLE_TOL=1.06;
function isShapeText(){return false;}
function isHeadingStyle(s){return /^(title|h[1-3])$/.test(s||'');}
function styleRoot(s){return s==='mine'?'caption':s;}
function T(y,style,size,x,w,n){return {k:'text',x:x||6,y:y,w:w||88,h:8,
  style:style,size:size,text:Array((n||20)+1).join('w')};}
function rect(A){return function(i){var a=A[i];
  return {l:a.x,t:a.y,r:a.x+a.w,b:a.y+a.h};};}
function roles(A){
  var t=A.map(function(a,i){return i;}).filter(function(i){
    return A[i].k==='text';});
  var q=textRoles({annots:A},t,rect(A));
  return {top:q.top,head:t.filter(q.head),cap:t.filter(q.cap)};}
function caps(A){
  var t=[],f=[];
  A.forEach(function(a,i){(a.k==='text'?t:f).push(i);});
  return spcCaptions(A,f,t,rect(A),textRoles({annots:A},t,rect(A)).cap);}
"""


def _roles(body):
    src = assets.deck_js()
    return run_json("\n".join(lift_fn(src, f) for f in (
        "inferRoles", "textRoles", "spcCaptions")) + ROLES
        + "console.log(JSON.stringify(" + body + "));")


def test_a_style_says_what_a_box_is_for():
    got = _roles("""[roles([T(6,'h1',5),T(24,'body',2.8),T(80,'mine',2)]),
      roles([T(6,null,5),T(24,null,2.8),T(80,null,2)]),
      /* two headings of two columns: neither is the slide's */
      roles([T(6,'h2',4,6,40),T(6,'h2',4,54,40)]),
      /* one size for everything says nothing */
      roles([T(6,null,3),T(24,null,3)]),
      /* on a poster: what is larger than most of the words */
      roles([T(2,null,4),T(10,null,2,6,40,12),T(14,null,1.2,6,40,300),
        T(24,null,1.2,6,40,300),T(40,null,.8,6,40)])]""")
    assert got[0] == {"top": 0, "head": [0], "cap": [2]}
    assert got[1] == {"top": 0, "head": [0], "cap": [2]}
    assert got[2]["top"] == -1 and got[2]["head"] == [0, 1]
    assert got[3] == {"top": -1, "head": [], "cap": []}
    assert got[4] == {"top": 0, "head": [0, 1], "cap": [4]}


def test_each_figure_has_its_own_caption():
    got = _roles("""[
      caps([{k:'image',x:6,y:10,w:40,h:40},{k:'image',x:54,y:10,w:40,h:40},
        T(52,'caption',2,6,40),T(52,'caption',2,54,40)]),
      /* the tie wins over what is nearer */
      caps([{k:'image',x:6,y:10,w:40,h:40,cap:'z'},
        T(52,'caption',2,6,40),
        {k:'text',x:6,y:70,w:40,h:5,style:'body',capOf:'z'}]),
      /* one line under two figures is neither's alone */
      caps([{k:'image',x:6,y:10,w:40,h:40},{k:'image',x:54,y:10,w:40,h:40},
        T(52,'caption',2,6,88)])]""")
    assert got == [{"0": 2, "1": 3}, {"0": 2}, {}]


def test_an_object_is_put_by_what_shows_of_it():
    src = assets.deck_js()
    got = run_json("\n".join(lift_fn(src, f) for f in (
        "spcPut", "anchorPos", "anchorSet")) + """
var ANCHORS={br:['',100,100]};
function autoTall(a){return a.k==='text';}
function isShapeText(){return false;}
var r={l:10,t:10,r:50,b:40},q={l:20,t:12,r:40,b:27},out=[];
/* a cropped picture: its frame runs past the part that shows */
var a={k:'image',x:0,y:0,w:60,h:60};spcPut(a,r,q);out.push(a);
/* words keep no height; as wide as they are, they stay so */
a={k:'text',x:10,y:10};spcPut(a,r,{l:20,t:12,r:60,b:42},true);out.push(a);
/* pinned to the bottom right: kept as its distance from there */
a={k:'image',x:10,y:20,w:40,h:30,anch:'br'};
spcPut(a,{l:50,t:50,r:90,b:80},{l:40,t:40,r:80,b:70});out.push(a);
/* a line's two ends */
a={k:'arrow',x1:10,y1:10,x2:50,y2:10};
spcPut(a,{l:10,t:10,r:50,b:10},{l:20,t:14,r:80,b:14});out.push(a);
/* nowhere to go */
a={k:'image',x:10,y:10,w:40,h:30};out.push(spcPut(a,r,r));
console.log(JSON.stringify(out));""")
    assert got[0] == {"k": "image", "x": 15, "y": 7, "w": 30, "h": 30}
    assert got[1] == {"k": "text", "x": 20, "y": 12}
    assert got[2] == {"k": "image", "x": 20, "y": 30, "w": 40, "h": 30,
                      "anch": "br"}
    assert got[3] == {"k": "arrow", "x1": 20, "y1": 14, "x2": 80, "y2": 14}
    assert got[4] is False


def test_the_preview_and_the_click_are_one_function():
    """Layout ideas draws what the click will do, and a spacing that would
    change nothing is not offered"""
    src = assets.load("js/deck/35-arranging.js")
    body = lift_fn(src, "ideaPreviewTidy")
    assert "n=arrangeSlide(c,live,arrangeOpts(id));" in body
    assert "JSON.stringify(c.annots)!==JSON.stringify(sl.annots)?c:null" in body
    assert json.dumps("Spacing: ")[1:-1] in lift_fn(src, "openLayoutIdeas")
