"""Placement: where the boxes of one kind sit on the page, and the check that
finds the ones a little out of place.

The functions that decide are plain arithmetic, so they are run here. What
is on the screen is in tests/test_placement_in_a_browser.py.
"""

from __future__ import annotations

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

PLACE = assets.load("js/deck/50a-placement.js")
FIGS = assets.load("js/deck/05-figures-and-ribbon.js")

#: the places and what is said of them, with a box written short:
#: box(slide, number on it, x, y, width, height, what else the box says)
PLACES = "\n".join(
    [lift_var(PLACE, "PLC_NEAR"), lift_var(PLACE, "PLC_NEARLY")]
    + [lift_fn(PLACE, f) for f in ("plcApart", "plcSame", "plcGroups",
                                   "plcBeside", "plcStrays", "plcSlips",
                                   "plcTagSpots")]) + """
function box(si,ai,x,y,w,h,a){
  return {si:si,ai:ai,a:Object.assign({x:x,y:y,w:w},a||{}),
    b:{x:x,y:y,w:w,h:h||8}};}
function said(list){return list.map(function(p){return p.si+':'+p.ai;});}
function places(gs){return gs.map(function(g){return said(g.at);});}
"""


def _run(code: str) -> object:
    return run_json(PLACES + "\nconsole.log(JSON.stringify((function(){"
                    + code + "})()));")


# ------------------------------------------------------------ the places

def test_boxes_in_one_spot_are_one_place_the_fullest_first():
    got = _run("""
      var gs=plcGroups([box(0,0,10,40,80),box(1,0,5,4,90),box(2,0,5,4.1,90),
        box(3,0,5,4,90),box(4,0,5,12,90)]);
      return [places(gs),gs.map(function(g){return g.n;}),
        said([gs[0].rep])];""")
    # a tenth of a per cent is half a millimetre: the same spot
    assert got == [[["1:0", "2:0", "3:0"], ["0:0"], ["4:0"]], [1, 2, 3],
                   ["1:0"]]


def test_a_place_is_where_most_of_its_boxes_are_to_the_hair():
    """Moving the others onto a place would otherwise carry on the one that
    is a hair off, because it happened to be first."""
    got = _run("""
      var gs=plcGroups([box(0,0,5.1,4,90),box(1,0,5,4,90),box(2,0,5,4,90)]);
      return [gs.length,said([gs[0].rep])];""")
    assert got == [1, ["1:0"]]


def test_two_pinned_to_one_corner_are_compared_from_that_corner():
    """A box pinned to the bottom reaches further up when it has one line
    more. It is as far from its corner, so it is in the same place."""
    got = _run("""
      var one=box(0,0,70,88,25,8,{anch:'br',x:5,y:4}),
        two=box(1,0,70,80,25,16,{anch:'br',x:5,y:4}),
        off=box(2,0,68,88,25,8,{anch:'br',x:7,y:4}),
        free=box(3,0,70,80,25,16);
      return [plcSame(one,two),plcSame(one,off),plcSame(one,free),
        plcApart(off,one)];""")
    # further from the right edge is further left
    assert got == [True, False, False, [-2, 0, 0]]


def test_the_place_beside_another_on_the_same_slide_is_named():
    got = _run("""
      var gs=plcGroups([box(0,0,5,20,40),box(1,0,5,20,40),box(1,1,55,20,40),
        box(2,0,5,70,40)]);
      var on=gs[0],col=gs.filter(function(g){return g.at[0].ai===1;})[0],
        low=gs.filter(function(g){return g.at[0].si===2;})[0];
      return [plcBeside(gs,col,on)===on,plcBeside(gs,low,on)];""")
    assert got == [True, None]


def test_only_a_box_that_belongs_in_the_place_is_moved_to_it():
    """One beside another of its kind is there on purpose: of two columns
    neither goes onto the other, and a slide that has one in the place
    already has what it should."""
    got = _run("""
      var on=box(0,0,5,20,40,30);
      var gs=plcGroups([on,box(1,0,5,20,40,30),box(2,0,5,20,40,30),
        box(2,1,55,20,40,30),          /* beside the one in the place */
        box(3,0,5,24,40,30),           /* alone and off */
        box(4,0,8,20,40,30),           /* the nearer of two... */
        box(4,1,55,20,40,30),
        box(5,0,12,20,40,30),          /* ...but these lie on each other */
        box(5,1,30,20,40,30)]);
      return said(plcStrays(gs,gs[0])).sort();""")
    assert got == ["3:0", "4:0"]


# ------------------------------------------------- a little out of place

def test_a_heading_a_little_lower_on_one_slide_is_found():
    got = _run("""
      var rows=[0,1,2,3,4,5,6].map(function(i){return box(i,0,5,4,90);});
      rows.push(box(7,0,5,5.4,90));
      return said(plcSlips(plcGroups(rows)));""")
    assert got == ["7:0"]


def test_what_is_somewhere_else_on_purpose_is_not_reported():
    got = _run("""
      var rows=[0,1,2,3,4,5,6].map(function(i){return box(i,0,5,4,90);});
      function slips(p){return said(plcSlips(plcGroups(rows.concat([p]))));}
      return [
        slips(box(7,0,5,40,90)),                      /* a title slide's */
        slips(box(7,0,5,4,60)),                       /* only ends sooner */
        slips(box(7,0,5,4,87,8,{align:'center'}))];   /* that one shows */""")
    assert got == [[], [], ["7:0"]]


def test_too_few_slides_or_no_pattern_is_nothing_to_say():
    got = _run("""
      function slips(l){return said(plcSlips(plcGroups(l)));}
      return [slips([box(0,0,5,4,90),box(1,0,5,5,90)]),
        slips([box(0,0,5,4,90),box(1,0,5,4,90),box(2,0,5,5,90),
          box(3,0,5,6,90)])];""")
    assert got == [[], []]


def test_the_tags_of_two_places_do_not_cover_each_other():
    got = _run("""return plcTagSpots([[10,40,20],[12,40,20],[90,40,20],
      [10,3,20]],14,110);""")
    # above their corner; along where one is there; inside where there is no
    # room above
    assert got == [[10, 25, 20], [32, 25, 20], [90, 25, 20], [10, 4, 20]]


# ------------------------------------------------------ moving the boxes

#: a slide with a figure and its caption under it, and the movers with the
#: page's own sums for a corner and a height
MOVERS = """
var pres={slides:[]},cur=0,stage=null,dgTalls=null;
function deep(o){return JSON.parse(JSON.stringify(o));}
function refresh(){}
var _capMoving=0;
function capOfFig(s,a){
  return s.annots.findIndex(function(b){return b.capOf===a.cap;});}
function capFollowResize(){}
function endHeld(){return false;}
function pinned(a){return !!a.lock;}
function isShapeText(){return false;}
function wordsTall(){return 6;}
function anchorPos(a,w,h){
  var an=a.anch||'';
  return {x:/r$/.test(an)?100-(a.x||0)-w:a.x||0,
    y:/^b/.test(an)?100-(a.y||0)-h:a.y||0};}
function anchorSet(a,x,y,w,h){
  var an=a.anch||'';
  a.x=/r$/.test(an)?100-x-w:x;a.y=/^b/.test(an)?100-y-h:y;}
""" + "\n".join([
    lift_fn(assets.load("js/deck/30-format-bar.js"), "shiftAnnot"),
    lift_fn(assets.load("js/deck/50-review-and-overview.js"), "dgBox"),
    lift_fn(PLACE, "plcCarry"), lift_fn(FIGS, "figWide")]) + """
function pair(){return {annots:[
  {k:'cell',x:10,y:50,w:40,h:40,cap:'c1'},
  {k:'text',x:10,y:91,w:40,h:6,capOf:'c1'}]};}
"""


def _move(code: str) -> object:
    return run_json(MOVERS + "\nconsole.log(JSON.stringify((function(){"
                    + code + "})()));")


def test_a_figure_made_wider_keeps_its_shape_and_stays_on_the_page():
    got = _move("""
      pres.slides=[{annots:[{k:'image',x:70,y:60,w:20,h:30}]}];
      var a=pres.slides[0].annots[0];
      figWide({si:0,ai:0,a:a},40);
      return [a.x,a.y,a.w,a.h];""")
    assert got == [60, 40, 40, 60]


def test_its_caption_is_not_pushed_off_the_page():
    got = _move("""
      pres.slides=[pair()];
      var f=pres.slides[0].annots[0],c=pres.slides[0].annots[1];
      figWide({si:0,ai:0,a:f},44);
      return [f.y+f.h<=c.y,Math.round((c.y+c.h)*10)/10<=100,f.y>=0,f.w,f.h];
      """)
    assert got == [True, True, True, 44, 44]


def test_a_figure_moved_on_another_slide_takes_its_own_caption():
    """The caption of the figure's slide, not one on the slide on screen."""
    got = _move("""
      pres.slides=[pair(),pair()];cur=0;
      shiftAnnot(pres.slides[1].annots[0],5,-10,pres.slides[1]);
      return pres.slides.map(function(s){return s.annots.map(function(a){
        return [a.x,a.y];});});""")
    assert got == [[[10, 50], [10, 91]], [[15, 40], [15, 81]]]


def test_a_caption_locked_in_place_stays_when_its_figure_moves():
    got = _move("""
      pres.slides=[pair()];pres.slides[0].annots[1].lock='pos';
      shiftAnnot(pres.slides[0].annots[0],5,5);
      return pres.slides[0].annots.map(function(a){return [a.x,a.y];});""")
    assert got == [[15, 55], [10, 91]]


# ----------------------------------------------------- the check's answers

STD = """
var said=[],edited=[],drawn=0;
function toast(t){said.push(t);}
function dgEdited(l){edited.push(l.length);}
function renderStdPane(){drawn++;}
function lockMode(a){return a.lock===1?'all':a.lock||'';}
function lockedAll(a){return lockMode(a)==='all';}
function pinned(a){return !!a.lock;}
""" + lift_fn(FIGS, "stdFix") + lift_fn(FIGS, "stdN") + """
function rows(locks){return locks.map(function(l){
  return {a:l?{lock:l,n:0}:{n:0}};});}
function counts(l){return l.map(function(p){return p.a.n;});}
function put(a){a.n++;}
function says(n){return stdN(n,' put back');}
"""


def test_a_fix_leaves_a_locked_box_and_says_so():
    got = run_json(STD + """
var l=rows([0,1,0,'pos']);
stdFix(l,put,says);
console.log(JSON.stringify([counts(l),edited,drawn,said]));""")
    # (one locked in place can still be given its style back)
    assert got == [[1, 0, 1, 1], [3], 1,
                   ["3 boxes put back. 1 is locked and stayed. "
                    "Ctrl+Z undoes it"]]


def test_a_fix_that_moves_boxes_leaves_one_locked_in_place():
    got = run_json(STD + """
var l=rows([0,1,'pos']);
stdFix(l,put,says,pinned);
console.log(JSON.stringify([counts(l),said]));""")
    assert got == [[1, 0, 0], ["1 box put back. 2 are locked and stayed. "
                               "Ctrl+Z undoes it"]]


def test_a_fix_with_nothing_to_change_says_why_and_changes_nothing():
    got = run_json(STD + """
var l=rows([1]),m=rows([1,1]);
stdFix(l,put,says);stdFix(m,put,says);
console.log(JSON.stringify([counts(l.concat(m)),edited,said]));""")
    assert got == [[0, 0, 0], [],
                   ["It is locked. Unlock it first",
                    "They are locked. Unlock them first"]]


# ---------------------------------------- a linked presentation's slides

def test_a_command_for_every_slide_leaves_the_read_only_ones():
    """A linked presentation's slides are read only in the talk, unless its
    edits are enabled there: a command for the whole presentation writes on
    the others."""
    arr = assets.load("js/deck/35-arranging.js")
    got = run_json(lift_fn(arr, "slideReadOnly") + lift_fn(arr, "slidesOwn")
                   + """
var pres={sections:{l1:{link:{deck:'Methods'}},l2:{link:{deck:'Aims',edit:1}},
    own:{}},
  slides:[{n:0},{n:1,lk:'l1',sec:'l1'},{n:2,lk:'l2',sec:'l2'},
    {n:3,sec:'own'},{n:4,lk:'l1',sec:'own'}]};
function partOfSlide(s){return s&&s.lk&&s.sec===s.lk&&pres.sections[s.lk]
  &&pres.sections[s.lk].link?s.lk:'';}
function partEditable(id){return !!pres.sections[id].link.edit;}
var other=JSON.parse(JSON.stringify(pres));
console.log(JSON.stringify([slidesOwn().map(function(s){return s.n;}),
  other.slides.map(function(s){return slideReadOnly(s,other);})]));""")
    # (one dragged out of its section is the talk's own)
    assert got == [[0, 2, 3, 4], [False, True, False, False, False]]
