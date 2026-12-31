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
var cls={},around={};
function classes(into){return {
  add:function(c){into()[c]=1;},remove:function(c){delete into()[c];},
  toggle:function(c,on){if(on) into()[c]=1; else delete into()[c];}};}
var deckEl={hidden:false,classList:classes(function(){return cls;})};
var document={exitFullscreen:function(){did.push('leave');full=false;
  return {catch:function(){}};},
  body:{classList:classes(function(){return around;})}};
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
  var began={did:did.slice(),full:full,editFull:editFull,
    cls:Object.keys(cls).concat(Object.keys(around))};
  did=[];
  if(o.playing) mode='view';
  if(o.left) full=false;
  pjShowDrop();
  return {began:began,ended:{did:did,full:full,editFull:editFull,
    showWin:showWin,cls:Object.keys(cls).concat(Object.keys(around)),
    on:!!pjShowSt}};
}
"""


def _screen(script: str):
    src = assets.deck_js()
    return run_json(SCREEN + "\n".join(lift_fn(src, n) for n in (
        "pjShowStart", "pjShowDrop", "pjShowMark")) + "\n" + script)


def test_the_show_fills_the_screen_and_gives_it_back():
    got = _screen("console.log(JSON.stringify(run({})));")
    # (the page around the editor is told too: no "Drop to open" over it)
    assert got["began"] == {"did": ["fill"], "full": True, "editFull": False,
                            "cls": ["proj-show", "pj-shown"]}
    assert got["ended"] == {"did": ["leave", "unlock"], "full": False,
                            "editFull": False, "showWin": False, "cls": [],
                            "on": False}


def test_an_editor_that_filled_the_screen_has_it_again_afterwards():
    got = _screen("console.log(JSON.stringify(run({full:1,editFull:1})));")
    # the show takes the screen as it is, with Escape its own
    assert got["began"] == {"did": ["hold"], "full": True, "editFull": False,
                            "cls": ["proj-show", "pj-shown"]}
    # ...and the editor is full screen again, not put back in its window
    assert got["ended"] == {"did": ["unlock"], "full": True, "editFull": True,
                            "showWin": False, "cls": ["editfull"],
                            "on": False}


def test_a_show_asked_into_a_window_takes_no_screen():
    got = _screen("""console.log(JSON.stringify({
      plain:run({win:1}),from_full:run({win:1,full:1,editFull:1}),
      playing:run({win:1,playing:1})}));""")
    assert got["plain"]["began"] == {
        "did": [], "full": False, "editFull": False,
        "cls": ["proj-show", "pj-shown"]}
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


# ---- what is read --------------------------------------------------------

def test_a_link_to_a_note_opens_it_to_read():
    """In the show the editor's own way to a note (the notes page, opened to
    type in) is not taken."""
    got = run_json(lift_fn(assets.deck_js(), "pjShowNote") + """
      var pjShowSt=null,went=[],notes={a:{page:'P - Kit',note:{}},
          b:{page:'Mine',note:{}},c:{page:'P - Kit',note:{bin:1}}};
      function binderRec(n){return n==='P'?{members:[{deck:'P - Kit'}]}:null;}
      function jnById(id){return notes[id]||null;}
      function jnTabKey(page,id){return 'n:'+page+':'+id;}
      function projTabShow(nm,key){went.push([nm,key]);}
      function toast(t){went.push(t);}
      var taken=[pjShowNote('a')];
      pjShowSt={nm:'P'};
      ['a','b','c','none'].forEach(function(id){taken.push(pjShowNote(id));});
      console.log(JSON.stringify([taken,went]));""")
    none = "That note is not in this project"
    assert got == [[False, True, True, True, True],
                   [["P", "n:P - Kit:a"], none, none, none]]
    follow = lift_fn(assets.deck_js(), "jnFollowNote")
    assert follow.index("pjShowNote(id)") < follow.index("jnFind(id")


def test_the_page_a_logbooks_link_goes_to():
    """A heading by its label or a bookmark by its name, in a logbook that
    is drawn and not open: the page of the section, and then of the
    paragraph."""
    got = run_json(lift_fn(assets.deck_js(), "pjReadPlace") + """
      var flows={one:[{lbl:'intro'},{h:'x'},{lbl:'sites reefs'}],
          two:[{h:'<a data-bm="Table 1"></a>'},{lbl:'end'}]},
        pages={one:[0,1,2],two:[0,7]};
      function lkWith(d,fn){return fn();}
      function lbSecList(){return [{id:'one',at:0,n:3},{id:'two',at:3,n:2}];}
      function lbFlowOf(id){return {text:id,html:''};}
      function parasFrom(f,t){return flows[t];}
      function refNames(l){return String(l||'').split(' ');}
      function lbLayoutOf(id){return {pp:pages[id]};}
      console.log(JSON.stringify(['h:intro','h:reefs','b:Table 1','h:end',
        'h:gone','b:intro'].map(function(to){return pjReadPlace({},to);})));""")
    # (a paragraph never lands past its section's last page)
    assert got == [0, 2, 3, 4, -1, -1]


def test_what_is_read_answers_its_links_and_nothing_else():
    """The page is a picture of the file: a press on a tick, a box or a
    button drawn on it does nothing, a film's own controls and a code box's
    Copy are let through."""
    got = run_json(lift_fn(assets.deck_js(), "pjReadPress") + """
      var went=[],pjRead={key:'d:Log'},window={open:function(u){
        went.push(['web',u]);}};
      function folderDeck(){return {};}
      function mdHref(u){return u;}
      function lbToOk(t){return t;}
      function folderSidsOf(){return ['s1','s2'];}
      function $$(){return [];}
      function pjReadGo(b,d,to){went.push(['place',to]);}
      function pjShowNote(id){went.push(['note',id]);}
      function learnFollow(){return false;}
      function projTabShow(bn,k){went.push(['tab',bn,k]);}
      var box={children:[{},{scrollIntoView:function(){went.push(['page',2]);}}]};
      function press(on,type){
        var held=0,e={type:type||'click',currentTarget:box,
          stopPropagation:function(){held++;},preventDefault:function(){},
          target:{closest:function(q){
            return q.split(',').indexOf(on.is)>=0?on.el||{}:null;}}};
        pjReadPress(e,'P');return held;}
      function a(at){return {is:'a',el:{
        getAttribute:function(k){return at[k]||null;},
        hasAttribute:function(k){return k in at;}}};}
      var held=[press({is:'.an-mediael'}),press({is:'.jn-cbb'}),
        press({is:'button'}),press({is:'button'},'pointerdown'),
        press(a({'data-jn':'n1'})),press(a({'data-to':'h:intro'})),
        press(a({'data-sid':'s2'})),press(a({href:'https://x.org/'})),
        press(a({href:'#here'})),
        press({is:'[data-pf]',el:{dataset:{pf:'f1'}}})];
      console.log(JSON.stringify([held,went]));""")
    assert got[0] == [0, 0] + [1] * 8
    assert got[1] == [["note", "n1"], ["place", "h:intro"], ["page", 2],
                      ["web", "https://x.org/"], ["tab", "P", "f:f1"]]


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
