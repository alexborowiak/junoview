"""The small decisions behind the slide editor's hands: which box the first
words of a new slide go in, how far off the next copy lies, which shape a
line's end takes hold of, where dropped pictures go, and whether a command
is about a table or about its cells.

The real functions, lifted out of the deck and run over small stand-ins.
Driven by a person's presses in
tests/test_keys_drops_and_cells_on_a_slide_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(names, body: str, vars_=()):
    from test_collections import _node
    js = assets.deck_js()
    return _node("\n".join([lift_var(js, v) for v in vars_]
                           + [lift_fn(js, f) for f in names])
                 + "\nvar out=[];" + body
                 + "\nconsole.log(JSON.stringify(out));")


def test_the_first_words_of_a_new_slide_go_in_its_title():
    out = _run(("freshSlot", "wordsInOrder"), """
function isHeadingStyle(s){return s==='title';}
function lockedAll(a){return !!a.lock;}
var cur=0,slideFresh=null,pres={slides:[{annots:[
  {k:'cell',y:0},{k:'text',ph:1,y:10,x:0,style:'body'},
  {k:'text',ph:1,y:30,x:0,style:'title'},{k:'text',y:0,style:'title'},
  {k:'text',ph:1,y:5,x:0,style:'title',hide:1}]}]};
out.push(freshSlot());                        // not just made: the plain keys
slideFresh=pres.slides[0];out.push(freshSlot());
pres.slides[0].annots[2].lock=1;out.push(freshSlot());
pres.slides[0].annots=[{k:'text',ph:1,y:10,x:50},{k:'text',ph:1,y:10,x:4}];
out.push(freshSlot());
pres.slides[0].annots=[];out.push(freshSlot());""")
    # the heading before a box above it, then the highest, then the leftmost
    assert out == [-1, 2, 1, 1, -1]


def test_ctrl_enter_goes_through_the_words_of_a_slide_as_they_are_read():
    out = _run(("wordsInOrder", "nextWords"), """
function isHeadingStyle(s){return s==='title';}
function lockedAll(a){return !!a.lock;}
function kindDoor(){return door;}
function pageOf(){return {poster:poster};}
function pptClick(id){out.push(id);return true;}
function selectAnnot(l,i){selAnnot=i;}
function focusText(l,i){out.push(i);}
var door=true,poster=false,cur=0,selAnnot=null,
  document={activeElement:null},
  stage={querySelector:function(){return {};}},pres={slides:[{annots:[
  {k:'text',y:41,x:55},{k:'image',y:0,x:0},{k:'text',y:42,x:5},
  {k:'text',y:60,x:0,hide:1},{k:'text',y:61,x:0,lock:1},
  {k:'text',y:80,x:0},{k:'text',y:20,x:0,style:'title'}]}]};
out.push(wordsInOrder(pres.slides[0]));
for(var i=0;i<5;i++) nextWords();             // from none selected, to the end
selAnnot=1;nextWords();                        // from the picture: the first
selAnnot=5;door=false;out.push(nextWords());
door=poster=true;out.push(nextWords());""")
    # two columns a hair apart in height are one line, read left to right
    assert out == [[6, 2, 0, 5], 6, 2, 0, 5, "#hm-newslide", 6, False, False]


def test_the_zoom_buttons_go_about_what_is_selected():
    out = _run(("zoomSelAt",), """
var R={1:[10,20,110,60],2:[300,20,340,400],3:[900,20,950,60]},on=[];
function selIdxs(){return on;}
var stage={querySelector:function(c){
  var q=R[+/"(\\d+)"/.exec(c)[1]];
  return q&&{classList:{contains:function(){return false;}},
    getClientRects:function(){return [1];},
    getBoundingClientRect:function(){
      return {left:q[0],top:q[1],right:q[2],bottom:q[3]};}};}};
var view={left:0,top:0,right:400,bottom:200};
out.push(zoomSelAt(view));
on=[1];out.push(zoomSelAt(view));
on=[2];out.push(zoomSelAt(view));              // the part that is in view
on=[1,2];out.push(zoomSelAt(view));
on=[3];out.push(zoomSelAt(view));              // none of it is""")
    assert out == [None, {"x": 60, "y": 40}, {"x": 320, "y": 110},
                   {"x": 175, "y": 110}, None]


def test_duplicate_goes_on_as_the_last_copy_was_moved():
    out = _run(("dupStep",), """
var CLONE_OFF=3,dupLast=null;
var a={k:'rect',x:10,y:20},b={k:'rect',x:13,y:23},
  l={k:'arrow',x1:5,y1:5,x2:9,y2:9},m={k:'arrow',x1:5,y1:30,x2:9,y2:34};
var s={annots:[a,b,l,m]};
out.push(dupStep(s,[0]));
dupLast={s:s,from:[a],made:[b]};
out.push(dupStep(s,[1]));
b.x=40;b.y=20;out.push(dupStep(s,[1]));        // moved: the same again
out.push(dupStep(s,[0]),dupStep(s,[0,1]));     // not those copies
out.push(dupStep({annots:[a,b]},[1]));         // another slide
b.x=10;out.push(dupStep(s,[1]));               // put back on the original
dupLast={s:s,from:[l],made:[m]};out.push(dupStep(s,[3]));""")
    small = {"x": 3, "y": 3}
    assert out == [small, small, {"x": 30, "y": 0}, small, small, small,
                   small, {"x": 0, "y": 25}]


def test_slides_picked_together_are_those_of_the_slide_you_are_on():
    out = _run(("filmPickIdx", "filmPickClick", "filmPickStep"), """
var stage={querySelector:function(){return null;}},slidePicked=false,
  activePane=-1,selAnnot=null,selSet=[],filmPick=[],filmPickPres=null,
  filmPickOn=null,cur=1,pres={slides:[{},{},{},{},{}]};
function $(){return null;}
function filmPickPaint(){}
function refreshNav(){}
function say(){out.push(filmPickIdx());}
filmPickStep(1);say();filmPickStep(1);say();     // Shift+Down twice
filmPickStep(-1);say();filmPickStep(-1);say();   // and back to the one
filmPickStep(-1);say();filmPickStep(-1);say();   // up, and no further
cur=3;say();cur=1;say();                         // gone on: it is over
filmPickClick(3);filmPickClick(4);say();
filmPickClick(1);out.push(cur);say();            // off the one you are on
pres.slides.reverse();cur=1;say();               // moved: still those two
pres={slides:[{},{},{}]};cur=0;say();""")
    assert out == [[1, 2], [1, 2, 3], [1, 2], [], [0, 1], [0, 1],
                   [], [], [1, 3, 4], 3, [3, 4], [0, 1], []]


def test_a_line_takes_hold_of_a_shape_it_stops_just_short_of():
    out = _run(("lineTieAt", "annotOffPx", "annotBoxPct", "turnOf",
                "dragInBox"), """
var layer={getBoundingClientRect:function(){return {width:1000,height:500};},
  querySelector:function(){return null;}};
var R=[{l:10,t:10,r:20,b:20},{l:30,t:10,r:40,b:20},{l:0,t:0,r:100,b:100}];
function annotRectPct(l,s,i){return R[i];}
function annotMeasured(){return false;}
function pinned(a){return !!a.pin;}
var s={annots:[{k:'rect'},{k:'text'}]};
function at(x,y,ox,oy){out.push(lineTieAt(layer,s,-1,x,y,ox,oy));}
at(15,15);at(20.5,15);at(20.9,15);       // in it, 5 px off it, 9 px off it
at(29.4,15);at(25,15);                   // by the other one, between the two
at(20.5,15,12,12);                       // from inside that same shape
s.annots[0].pin=1;at(20.5,15);at(15,15);
s.annots=[{k:'image'}];at(15,15);at(20.5,15);
// a box on a panel, the line's other end on the panel too
R=[R[2],R[0]];s.annots=[{k:'rect'},{k:'text'}];
at(20.5,15,50,50);at(25,15,50,50);at(25,15);
s.annots[0].pin=1;at(20.5,15);at(25,15);
// a bar stood on end: on it above where it would lie, then beside it there
R=[{l:30,t:48,r:70,b:52}];s.annots=[{k:'rect',rot:90}];
at(50,20);at(35,50);at(49,20);at(48,20);""", ("LINE_NEAR_PX",))
    assert out == [0, 0, -1, 1, -1, -1, -1, -1, -1, -1,
                   1, -1, 0, 1, -1, 0, -1, 0, -1]


DROP = """
var board=false,pres={slides:[{annots:[]},{annots:[]}]},cur=0,dropSpot=null,
  stage={querySelector:function(){return {};}};
function isStarboard(){return board;}
function isLogbook(){return pres.kind==='logbook';}
function pctPointFree(l,e){return {x:e.clientX,y:e.clientY};}
function at(x,y){return {clientX:x,clientY:y};}
function take(){var a=dropTake(40,20);
  out.push(a&&[a.x,a.y,a.more]);}
"""


def test_pictures_dropped_on_a_slide_go_where_they_fell_and_stay_on_it():
    out = _run(("dropNote", "dropTake", "dropLess"), DROP + """
var e=at(50,50);dropNote(e);dropNote(e);take();take();take();
dropNote(at(98,3));take();                 // kept from hanging over the edge
dropNote(at(130,50));take();               // beside the slide: no place on it
dropNote(at(50,50));cur=1;take();cur=0;    // another slide by now
var f=at(20,20);dropNote(f);dropNote(f);take();
out.push(dropLess(),dropSpot);             // the second was no picture
pres.kind='notes';dropNote(at(50,50));take();     // cards of its own
pres.kind='logbook';var g=at(50,130);      // one drop, beside the page too
dropNote(g);dropNote(g);take();take();
""")
    assert out == [[30, 40, True], [33, 45, False], None, [60, 0, False],
                   None, None, [0, 10, True], False, None, None,
                   [30, 80, True], [33, 80, False]]


def test_what_undo_changed_out_of_view_comes_to_the_middle():
    out = _run(("offView",), """
function b(l,t,w,h){return {left:l,top:t,right:l+w,bottom:t+h};}
var v=b(100,50,800,600);
function at(){out.push(offView([].slice.call(arguments),v));}
at(b(200,100,50,50));                       // in view
at(b(200,-400,100,100));at(b(1000,700,100,100));
at(b(200,-400,100,100),b(300,300,10,10));   // one of them is
at(b(200,645,100,100));                     // a sliver is not seen
at(b(200,300,0,40));                        // a line, straight up
at();""")
    assert out == [None, {"x": 0, "y": -700}, {"x": 550, "y": 400}, None,
                   {"x": 0, "y": 345}, None, None]


def test_an_edge_press_is_on_the_box_and_not_its_words():
    out = _run(("boxEdgeAt",), """
var it={clientWidth:200,clientHeight:80},words={};
function at(x,y,t){out.push(boxEdgeAt(it,{target:t||it,offsetX:x,offsetY:y}));}
at(100,-2);at(1,40);at(198,40);at(100,79);      // its line, its first pixels
at(100,40);at(20,5);                            // its padding
at(1,1,words);out.push(boxEdgeAt(null,{}));""", ("BOX_EDGE",))
    assert out == [True, True, True, True, False, False, False, False]


CELLS = """
var pres={slides:[{annots:[{k:'table',rows:[['a','b'],['c','d']]}]}]},cur=0,
  selAnnot=0,selSet=[0],tblSel=null;
function pick(r0,c0,r1,c1,own){
  tblSel={s:pres.slides[0],i:0,r0:r0,c0:c0,r1:r1,c1:c1,own:own};
  var b=tblBlock();out.push(b&&b.p.n);}
"""


def test_one_cell_is_the_command_s_only_once_it_was_typed_in():
    out = _run(("tblPick", "tblGrow", "tblBlock", "tableRows", "tableMerges",
                "tableMergeAt", "cellsSay"), CELLS + """
pick(0,0,0,0);pick(0,0,0,0,1);pick(0,0,1,1);
selSet=[0,1];pick(0,0,0,0,1);               // with something else: no cells
out.push(cellsSay(1,'cut'),cellsSay(4,'copied'));""")
    assert out == [None, 1, 4, None, "1 cell cut", "4 cells copied"]


def test_another_picture_takes_the_place_of_the_old_one():
    """Its place, frame, caption, link and animations stay. Its crop, its
    alt text and the file it came from were the old one's; the shape it is
    cut to is the place's."""
    got = _run(["picCanChange", "picChanging"], """
var pres={slides:[]},cur=0;                 // on a slide not on the page
function anchorPos(a){return {x:a.x+1,y:a.y};}
var old={k:'image',oid:'p1',x:10,y:20,w:30,h:40,src:'x',anch:'r',
  crop:{t:5,shape:'oval'},win:1,stretch:1,alt:'A cat',fkey:'k',
  ppath:'cat.png',bd:3,cap:'Figure 1',href:'#2',fx:{k:'fade'}};
var s={annots:[{k:'text',oid:'t'},old,
  {k:'image',oid:'m',mmd:'graph TD'},{k:'image',oid:'f',film:{}}]};
out.push(picChanging({oid:'p1'},s)===old,old,
  picChanging({oid:'m'},s),picChanging({oid:'f'},s),
  picChanging({oid:'t'},s),picChanging({oid:'gone'},s),
  picChanging({x:1},s),picChanging(null,s));
""")
    assert got[0] is True
    assert got[1] == {"k": "image", "oid": "p1", "x": 11, "y": 20, "w": 30,
                      "h": 40, "src": "x", "crop": {"shape": "oval"},
                      "bd": 3, "cap": "Figure 1", "href": "#2",
                      "fx": {"k": "fade"}, "want": "picture"}
    assert all(not x for x in got[2:])


def test_a_links_tip_says_where_it_goes():
    """The slide's own name, the heading's, or the address; in a logbook,
    where a click puts the caret, how to open it too."""
    got = _run(["linkTip"], """
var mode='edit',deckEl={hidden:false},book=false,
  stage={contains:function(){return true;}};
function isLogbook(){return book;}
function linkSlideSay(id){return 'Slide 3: '+id;}
function lbToOk(t){return t==='h1';}
function lbToLabel(){return 'Methods';}
function tip(at){
  var a={getAttribute:function(k){return at[k]||null;}};
  return linkTip({closest:function(){return a;}});}
out.push(tip({'data-sid':'Results'}),tip({href:'https://junoview.com/'}),
  tip({href:'https://jv-link.invalid/x'}),
  linkTip({closest:function(){return null;}}));
book=true;out.push(tip({'data-to':'h1',href:'#h1'}));
mode='view';out.push(tip({href:'https://junoview.com/'}));
""")
    assert got == ["Slide 3: Results", "https://junoview.com/", "", "",
                   "Methods\nCtrl+click to open", ""]


def test_a_cell_is_marked_as_the_one_the_keys_are_about():
    got = _run(["tblPickMark"], """
var tblSel={own:false};
function mark(one,own){
  var c={};tblSel.own=own;
  tblPickMark({classList:{add:function(k){c[k]=1;},
    toggle:function(k,on){if(on) c[k]=1;}}},{one:one});
  return Object.keys(c).sort();}
out.push(mark(true,false),mark(true,true),mark(false,false));
""")
    assert got == [["tc-at", "tc-sel"], ["tc-sel"], ["tc-sel"]]
