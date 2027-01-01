"""Where the reader is in a file is held: over a pane that opens beside the
pages and a window made narrower, and while another file is on screen.

The place is a page and how far down it, so it means the same at any size.
The real functions, lifted out of the deck and run over pages that are only
boxes; the same is done by hand in
test_a_file_comes_back_where_it_was_left_in_a_browser.py.
"""

from __future__ import annotations

from test_gestures_do_only_what_shows import _deck, _run

# five pages of one height, one under another, in a window that scrolls
_PAGES = """
var cur=1,mode='edit',svIgnoreUntil=0,performance={now:function(){return 0;}};
var pages=[],H=500,GAP=20,VIEW=600,on=true;
function Page(i){this.i=i;this.isConnected=true;}
Page.prototype.getBoundingClientRect=function(){
  var t=100+this.i*(H+GAP)-stage.scrollTop;
  return {top:t,bottom:t+H,height:H,left:0,right:800,width:800};};
var stage={scrollTop:0,scrollLeft:0,
  getBoundingClientRect:function(){
    return {top:100,bottom:100+VIEW,height:VIEW,left:0,right:800,width:800};},
  get firstElementChild(){return pages[cur];}};
for(var i=0;i<5;i++) pages.push(new Page(i));
var svSlots=pages.map(function(p){return {el:p};});
var typing=null,window={getSelection:function(){return typing&&typing.sel;}};
function svActive(){return on;}
function scrollAcross(){return false;}
function svShown(){return pages.map(function(p,i){return i;});}
function activeTextEditable(){return typing;}
"""


def test_the_place_is_the_page_in_the_middle_and_how_far_down_it():
    got = _run(_deck(), ["svPlaceGet"], _PAGES, """
var o=[];
/* the middle of the window is 300 px down it: 80 px into page 3 (1040) */
stage.scrollTop=820;var p=svPlaceGet();o.push([p.k,p.f,p.o,p.cur]);
/* between two pages it is the nearer one */
stage.scrollTop=505-300;p=svPlaceGet();o.push([p.k,p.f>1]);
on=false;o.push(svPlaceGet());
console.log(JSON.stringify(o));
""")
    assert got[0] == [2, .16, 300, 1]
    assert got[1] == [0, True]
    assert got[2] is None, "there is no such place where one page is shown"


def test_the_line_being_typed_in_is_the_place():
    """With words being typed, and on screen, their line is what stays."""
    got = _run(_deck(), ["svPlaceGet"], _PAGES, """
function line(y){typing={contains:function(){return true;},sel:{
  rangeCount:1,focusNode:{},getRangeAt:function(){return {
    getClientRects:function(){return [{top:y,bottom:y+20,height:20}];}};}}};}
stage.scrollTop=520;
line(140);var near=svPlaceGet();
line(900);var gone=svPlaceGet();
console.log(JSON.stringify([near.k,near.o,gone.o]));
""")
    assert got == [1, 50, 300]


def test_the_place_is_the_same_words_at_another_size():
    got = _run(_deck(), ["svPlaceGet", "svPlacePut"], _PAGES, """
stage.scrollTop=820;
var p=svPlaceGet();
/* the pages are drawn smaller (a pane opened), and back again */
H=300;var ok=svPlacePut(p),at=stage.scrollTop,q=svPlaceGet();
H=500;svPlacePut(p);
/* a window so low that the place would be past its foot: kept in it */
VIEW=200;svPlacePut(p);
var low=pages[2].getBoundingClientRect().top+p.f*H-100;
console.log(JSON.stringify([ok,at,q.k,Math.round(q.f*100),
  (VIEW=600,svPlacePut(p),stage.scrollTop),Math.round(low)]));
""")
    assert got == [True, 2 * 320 + 48 - 300, 2, 16, 820, 170]


_FILES = """
var A={name:'Diary',kind:'logbook'},B={name:'Board',kind:'starboard'},
  N={name:''},pres=A,mode='edit',cur=3,deckEl={hidden:false};
var viewWas={},viewDue=false,viewCame=null,sbX=0,sbY=0,deckZoom=1;
var place={k:3,cur:3},put=[];
function isStarboard(){return pres.kind==='starboard';}
function svPlaceGet(){return place;}
function svActive(){return true;}
function svPlacePut(p){put.push(p);return true;}
"""


def test_a_file_left_is_come_back_to_at_its_place():
    got = _run(_deck(), ["viewKeep", "viewBack"], _FILES, """
var o=[];
viewKeep();                       /* left for another file */
pres=B;sbX=40;sbY=50;viewBack();  /* ...which has no place yet */
o.push(put.length);
viewKeep();o.push(viewWas.Board.sb);
pres=A;o.push(viewBack(),put.length,put[0]===place);
/* asked again in the same opening: it has been put back already */
o.push(viewBack(),put.length);
/* and opened at another slide (by a link, or a search), that is the place */
viewKeep();cur=0;o.push(viewBack(),put.length);
/* a file with no name yet is not kept under one */
pres=N;viewDue=false;viewKeep();o.push(Object.keys(viewWas));
console.log(JSON.stringify(o));
""")
    assert got == [0, {"x": 40, "y": 50, "z": 1}, True, 1, True, True, 1,
                   False, 1, ["Diary", "Board"]]
