"""Present on File control shows the project.

File control stays up, full screen, with nothing of the editor over it, and
a file opened from it is a tab in the row under the page. A presentation or
a board is played; a logbook, a notes page, a note and the project's own
pages are read, so none of them is opened inside another file's show.
"""
from __future__ import annotations

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets

pytestmark = pytest.mark.quick


def _show(script: str):
    src = assets.deck_js()
    return run_json("""
var FACTS={'P - talk':{kind:'',slides:3},'P - board':{kind:'starboard',slides:1},
  'P - log':{kind:'logbook',slides:2},'P - notes':{kind:'notes',slides:0},
  'P - inner':{kind:'binder',slides:0},'P - empty':{kind:'',slides:0}};
var pjShowSt={nm:'P'},pjShowBusy=false,mode='view',went=[];
function setUIMode(m){went.push([m,pjShowBusy]);mode=m;}
function presFacts(n){return FACTS[n]||null;}
""" + "\n".join(lift_fn(src, n) for n in (
        "pjShowPlays", "pjShowMode", "pjShowRest")) + "\n" + script)


def test_a_presentation_and_a_board_are_played_and_the_rest_is_read():
    got = _show("""
    var out={};
    Object.keys(FACTS).forEach(function(n){out[n]=pjShowPlays(FACTS[n]);});
    out.none=pjShowPlays(null);
    console.log(JSON.stringify(out));""")
    assert got == {"P - talk": True, "P - board": True, "P - log": False,
                   "P - notes": False, "P - inner": False,
                   "P - empty": False, "none": False}


def test_what_is_read_is_not_opened_inside_a_files_show():
    got = _show("""
    function from(m,key,off){
      mode=m;went=[];pjShowSt=off?null:{nm:'P'};
      pjShowRest(key);
      return [mode,went];
    }
    console.log(JSON.stringify({
      played:from('view','d:P - talk'),
      board:from('view','d:P - board'),
      log:from('view','d:P - log'),
      notes:from('view','d:P - notes'),
      note:from('view','n:P - notes\\u0001abc'),
      picture:from('view','f:img1'),
      none:from('view',''),
      gone:from('view','d:P - deleted'),
      reading:from('edit','d:P - log'),
      no_show:from('view','d:P - log',true)}));""")
    # another file that is played takes the show over where it is
    assert got["played"] == ["view", []]
    assert got["board"] == ["view", []]
    # what is read ends the file's show first; the project's show knows the
    # change of mode is its own (not the end of the file's show, which
    # would go back to File control)
    for k in ("log", "notes", "note", "picture", "none", "gone"):
        assert got[k] == ["edit", [["edit", True]]], k
    # nothing to leave, and nothing of the project's show to do
    assert got["reading"] == ["edit", []]
    assert got["no_show"] == ["view", []]


def test_present_on_file_control_is_the_projects_show():
    deck = assets.deck_js()
    here = lift_fn(deck, "folderPresentHere")
    assert "pjShowStart(nm);" in here
    # ...and not one file's, nor every file's, from its first slide
    assert "folderPresent(" not in here
    # the end of a file's show inside it goes back to File control
    mode = lift_fn(deck, "setUIMode")
    assert "if(back) pjShowBack();" in mode
    # full screen and Escape are kept between its files
    run = lift_fn(deck, "setUIModeRun")
    assert "&&!editFull&&!pjShow)" in run
    assert "if(m!=='view'&&!pjShow) showFreeEsc();" in run
    # leaving full screen ends it, unless it was asked into a window
    assert "if(typeof pjShowOn==='function'&&pjShowOn()&&!showWin){\n" \
        "      closeVFull();pjShowEnd();return;}" in deck
    # ...where it stays from file to file
    assert "if(m!=='view'&&!pjShow) showWin=false;" in run
    # In a window on File control is the project's show in the window
    assert "if(!presenting()&&!(typeof pjShowOn==='function'&&pjShowOn()))" \
        "\n      showWin=false;" in lift_fn(deck, "showInWindow")


SCREEN = """
var did=[],full=false,editFull=false,showWin=false,mode='edit',pjShowSt=null;
var cls={},deckEl={hidden:false,classList:{
  add:function(c){cls[c]=1;},remove:function(c){delete cls[c];}}};
var document={exitFullscreen:function(){did.push('leave');full=false;
  return {catch:function(){}};}};
Object.defineProperty(document,'fullscreenElement',{
  get:function(){return full?{}:null;}});
function showFreeEsc(){did.push('unlock');}
function fullTarget(){return {requestFullscreen:function(){}};}
function showFillScreen(){did.push('fill');full=true;}
function showHoldEsc(){did.push('hold');}
function syncViewBtns(){}
function flushTextEdits(){}
function pjShowLaid(){}
function run(o){
  did=[];full=!!o.full;editFull=!!o.editFull;showWin=!!o.win;mode='edit';
  pjShowSt=null;cls={};deckEl.hidden=false;
  if(editFull) cls.editfull=1;
  pjShowStart('P');
  var began={did:did.slice(),full:full,editFull:editFull,cls:Object.keys(cls)};
  did=[];
  if(o.playing) mode='view';
  if(o.left) full=false;
  pjShowDrop();
  return {began:began,ended:{did:did,full:full,editFull:editFull,
    showWin:showWin,cls:Object.keys(cls),on:!!pjShowSt}};
}
"""


def _screen(script: str):
    src = assets.deck_js()
    return run_json(SCREEN + "\n".join(lift_fn(src, n) for n in (
        "pjShowStart", "pjShowDrop")) + "\n" + script)


def test_the_show_fills_the_screen_and_gives_it_back():
    got = _screen("console.log(JSON.stringify(run({})));")
    assert got["began"] == {"did": ["fill"], "full": True, "editFull": False,
                            "cls": ["proj-show"]}
    assert got["ended"] == {"did": ["leave", "unlock"], "full": False,
                            "editFull": False, "showWin": False, "cls": [],
                            "on": False}


def test_an_editor_that_filled_the_screen_has_it_again_afterwards():
    got = _screen("console.log(JSON.stringify(run({full:1,editFull:1})));")
    # the show takes the screen as it is, with Escape its own
    assert got["began"] == {"did": ["hold"], "full": True, "editFull": False,
                            "cls": ["proj-show"]}
    # ...and the editor is full screen again, not put back in its window
    assert got["ended"] == {"did": ["unlock"], "full": True, "editFull": True,
                            "showWin": False, "cls": ["editfull"],
                            "on": False}


def test_a_show_asked_into_a_window_takes_no_screen():
    got = _screen("""console.log(JSON.stringify({
      plain:run({win:1}),from_full:run({win:1,full:1,editFull:1}),
      playing:run({win:1,playing:1})}));""")
    assert got["plain"]["began"] == {"did": [], "full": False,
                                     "editFull": False, "cls": ["proj-show"]}
    # the choice was for this show: the next one fills the screen
    assert got["plain"]["ended"]["showWin"] is False
    assert got["plain"]["ended"]["did"] == ["unlock"]
    # out of a full-screen editor into the window, and it stays there
    assert got["from_full"]["began"]["did"] == ["leave"]
    assert got["from_full"]["ended"]["editFull"] is False
    assert got["from_full"]["ended"]["cls"] == []
    # let go while a file's show goes on (it went on into a file outside
    # the project): that show keeps its window
    assert got["playing"]["ended"] == {
        "did": [], "full": False, "editFull": False, "showWin": True,
        "cls": [], "on": False}


def test_the_shows_row_has_file_control_the_tabs_and_end_show():
    html = assets.load("html/deck.html")
    bar = html[html.index('id="proj-showbar"'):]
    bar = bar[:bar.index("</div>\n  <!--")]
    assert bar.index('id="psb-files"') < bar.index('id="psb-tabs"') \
        < bar.index('id="psb-end"')
    assert "File control</button>" in bar and "End show</button>" in bar
    # words beside icons, as every button has
    assert '<i data-ic="folder"></i> File control' in bar
    assert '<i data-ic="return"></i> End show' in bar
    css = assets.load("css/deck.css")
    # nothing of the editor is over the page while the project is shown
    assert (".deck.proj-show>:is(.deck-qat,.rbn-tabs,.edit-tools,"
            ".deck-sheets,.match-dock){\n  display:none!important;}") in css
