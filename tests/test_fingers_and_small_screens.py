"""One finger scrolls a logbook and moves a board, a flick runs on, and a
phone's width gives a file all the room there is.

The real functions, lifted out of the deck and run over small stand-ins.
The same hands are in test_fingers_and_small_screens_in_a_browser.py.
"""

from __future__ import annotations

from test_gestures_do_only_what_shows import _deck, _run

_TOUCH = """
var tool='select',sbPan=null,kind='';
function isStarboard(){return kind==='starboard';}
function isLogbook(){return kind==='logbook';}
/* what is under the finger: nothing, or an object, selected or not */
function paper(){return {closest:function(){return null;}};}
function object(sel){return {closest:function(){return {
  matches:function(){return !sel;}};}};}
function free(k,t,by){
  kind=k;return touchFree({pointerType:by||'touch'},t);}
"""


def test_what_one_finger_moves():
    got = _run(_deck(), ["touchFree"], _TOUCH, """
var o=[free('starboard',paper()),free('starboard',object(false)),
  free('logbook',paper()),free('logbook',object(false)),
  free('logbook',object(true)),free('',paper())];
/* with the hand on, a board moves from wherever it is taken */
sbPan={};o.push(free('starboard',object(false)));sbPan=null;
/* a mouse, a pen, and a tool that draws are as they were */
o.push(free('starboard',paper(),'mouse'),free('logbook',paper(),'pen'));
tool='pen';o.push(free('starboard',paper()));
console.log(JSON.stringify(o));
""")
    assert got == ["board", "", "page", "page", "", "", "board",
                   "", "", ""]


def test_a_flick_runs_on_and_comes_to_rest():
    got = _run(_deck(), ["sbCoast"], """
var due=null,clock=0,x=0,y=0,quiet=false,sbGlideF=0,open=true;
var performance={now:function(){return clock;}};
function requestAnimationFrame(f){due=f;return 1;}
function cancelAnimationFrame(){due=null;}
function matchMedia(){return {matches:quiet};}
var window={matchMedia:matchMedia};
function sbOn(){return open;}
function sbGlideStop(){due=null;sbGlideF=0;}
function sbPanBy(a,b){x+=a;y+=b;}
function run(vx,vy,leave){
  x=y=0;sbCoast(vx,vy);
  var n=0;
  while(due&&n<1000){var f=due;due=null;clock+=16;n++;
    if(leave&&n===leave) open=false;
    f(clock);}
  open=true;
  return [Math.round(x),Math.round(y),n];}
""", """
var o=[run(1,0),run(-1,2),run(.1,.1)];
o.push(run(1,0,3));
quiet=true;o.push(run(1,1));
console.log(JSON.stringify(o));
""")
    # a finger going right drags the board right: the window goes left
    assert -270 <= got[0][0] <= -240 and got[0][1] == 0
    assert 20 < got[0][2] < 120, "it never came to rest"
    assert got[1][0] > 240 and got[1][1] < -480
    assert got[2] == [0, 0, 0], "a slow finger is not a flick"
    assert got[3][2] == 3, "it ran on in a file that was closed"
    assert got[4] == [0, 0, 0], "asked for less motion, it glided"


_DOCK = """
var kept={},dockSt=null,DOCK_KEY='d',SCOPE='s',window={innerWidth:1300};
function lsGet(k){return kept[k]===undefined?null:kept[k];}
function dockNorm(o){return o;}
function asked(w,k){dockSt=null;window.innerWidth=w;kept=k||{};
  return dockS();}
"""


def test_a_phones_width_gives_the_page_all_of_it():
    """The thumbnails come out over the page when they are asked for. What
    was chosen for the sides is kept at any width, and a wide window starts
    with them out."""
    got = _run(_deck(), ["dockFromKeys", "dockS"], _DOCK, """
console.log(JSON.stringify([asked(1300).auto,asked(390).auto,
  asked(390,{'jv-film-side':'right'}).auto,
  asked(390,{d:JSON.stringify({auto:{},mine:1})}),
  dockS()===dockS()]));
""")
    assert got[0] == {} and got[1] == {"left": 1}
    assert got[2] == {"right": 1}
    assert got[3] == {"auto": {}, "mine": 1}
    assert got[4]
