"""Presenting in a window, and full screen during a show.

A show fills the screen unless it was started In a window (the Present tab
and the menu beside Present). F, or Full screen on the Talk panel, goes from
one to the other without ending the show. The switch between the two is run
here over a stand-in for the browser's full screen; the show itself is driven
in a real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os

import pytest

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import INIT
from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DECK = assets.deck_js()


def test_the_two_doors_play_the_same_way():
    html = assets.deck_html()
    tip = 'title="Play from this slide without filling the screen"'
    for door in ("pl-window", "pr-window"):
        at = html.index(f'id="{door}"')
        assert tip in html[at:at + 160], door
        assert "<span>In a window</span>" in html[at:at + 260], door
    assert "['pr-window','pl-window']" in lift_fn(DECK, "presentTabBoot")
    assert "mi('#pl-window',showInWindow);" in DECK


SCREEN = """
  var showWin=false,on=true,given=true,said=[],locked=0,plays=0;
  var document={fullscreenElement:null,exitFullscreen:function(){
    document.fullscreenElement=null;return Promise.resolve();}};
  var navigator={keyboard:{lock:function(){locked++;
    return Promise.resolve();}}};
  function fullTarget(){return {requestFullscreen:function(){
    if(!given) return Promise.reject(new Error('no'));
    document.fullscreenElement=1;return Promise.resolve();}};}
  function presenting(){return on;}
  function toast(m){said.push(m);}
  function $(){return {click:function(){plays++;}};}
  function at(){return [!!document.fullscreenElement,showWin];}
""" + "\n".join(lift_fn(DECK, n) for n in (
    "showInWindow", "showHoldEsc", "showFillScreen", "showFull"))


def test_f_goes_to_full_screen_and_back():
    got = run_json(SCREEN + """
      (async function(){
        var r={},tick=function(){return new Promise(function(f){
          setTimeout(f,0);});};
        showInWindow();r.start=at();
        showFull();await tick();r.full=at();
        showFull();await tick();r.back=at();
        /* the browser says no: the show goes on in the window */
        given=false;showFull();await tick();r.no=at().concat(said);
        /* not in a show, nothing happens */
        on=false;given=true;said=[];showFull();await tick();
        r.none=at().concat(said);
        /* ...and a show that did not begin leaves nothing behind */
        showWin=false;showInWindow();r.empty=at();
        r.locked=locked;r.plays=plays;
        console.log(JSON.stringify(r));
      })();""")
    # [the screen is full, the show is in the window because it was asked to
    # be]: leaving full screen then is not the end of the show
    assert got["start"] == [False, True]
    assert got["full"] == [True, False]
    assert got["back"] == [False, True]
    assert got["no"] == [False, True, "The browser did not allow full screen"]
    assert got["none"] == [False, True]
    assert got["empty"] == [False, False]
    assert got["locked"] == 1 and got["plays"] == 2


def test_the_keys_name_it_and_the_next_show_fills_the_screen():
    js = DECK
    for table in ("TALK_KEYS", "SB_TALK_KEYS"):
        rows = js.split(f"var {table}=[")[1].split("];")[0]
        assert "['F','Full screen, or in a window']" in rows
    # for one show only (a project's show is one, from file to file)
    assert "    if(m!=='view'&&!pjShow) showWin=false;\n" in js
    # Esc in full screen ends the show, unless the show is to go on
    assert "if(mode!=='view'||deckEl.hidden||showWin) return;" in js


def test_the_presenters_window_is_not_the_end_of_the_show():
    """The browser leaves full screen for the window it opens: that once,
    just after, is told from the reader leaving it."""
    got = run_json(lift_var(DECK, "presOpenT")
                   + lift_fn(DECK, "presenterTookFull") + """
      var clock=0,r={};Date.now=function(){return clock;};
      var presWin=null;
      clock=90000;r.never=presenterTookFull();
      presWin={closed:false};presOpenT=90000;
      clock=90300;r.just=presenterTookFull();r.once=presenterTookFull();
      presOpenT=95000;clock=99000;r.late=presenterTookFull();
      presOpenT=99000;presWin.closed=true;r.shut=presenterTookFull();
      console.log(JSON.stringify(r));""")
    assert got == {"never": False, "just": True, "once": False,
                   "late": False, "shut": False}
    # opened without the screen full there is nothing to tell apart
    assert "if(document.fullscreenElement) presOpenT=Date.now();" in lift_fn(
        DECK, "openPresenter")


FREE = """
  var freed=0,on=false,proj=false,up=[],timers=[];
  var navigator={keyboard:{unlock:function(){freed++;}}};
  var window={addEventListener:function(t,f){up.push(f);},
    removeEventListener:function(t,f){up=up.filter(function(x){
      return x!==f;});}};
  function setTimeout(f){timers.push(f);return timers.length;}
  function clearTimeout(){}
  function presenting(){return on;}
  function pjShowOn(){return proj;}
  function keyUp(){up.slice().forEach(function(f){f();});}
""" + lift_var(DECK, "showEscDown") + lift_fn(DECK, "showFreeEsc")


def test_escape_goes_back_to_the_browser_once_the_key_is_up():
    """Let go while the Escape that ended the show is down, the browser
    takes the rest of the press and leaves the full screen the editor is to
    have again."""
    got = run_json(FREE + """
      var r={};
      /* ended by a click, or by its last slide: at once */
      showFreeEsc();r.click=freed;
      /* ended by Escape: when the key comes up */
      freed=0;showEscDown=true;showFreeEsc();r.down=[freed,up.length];
      keyUp();r.up=[freed,up.length];
      /* a show begun again by then keeps Escape */
      freed=0;showFreeEsc();on=true;keyUp();r.again=freed;
      on=false;proj=true;showFreeEsc();keyUp();r.project=freed;
      /* no key came up (the window lost it): after a moment */
      proj=false;timers=[];showFreeEsc();r.waiting=freed;
      timers.forEach(function(f){f();});r.later=[freed,up.length];
      console.log(JSON.stringify(r));""")
    assert got == {"click": 1, "down": [0, 1], "up": [1, 0], "again": 0,
                   "project": 0, "waiting": 0, "later": [1, 0]}
    boot = lift_fn(DECK, "talkToolsBoot")
    assert "if(e.key==='Escape') showEscDown=true;},true);" in boot
    assert "if(e.key==='Escape') showEscDown=false;},true);" in boot
    assert "if(m!=='view'&&!pjShow) showFreeEsc();" in lift_fn(
        DECK, "setUIModeRun")


@pytest.fixture()
def page(browser, site):  # noqa: F811
    ctx = browser.new_context(viewport={"width": 1300, "height": 800},
                              reduced_motion="reduce")
    ctx.add_init_script(
        INIT + "try{localStorage.setItem('junoview:intro','1');}catch(e){}")
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(site, wait_until="load")
    pg.wait_for_function("typeof window.SemDeckImport==='function'")
    pg.evaluate("t=>{window.SemDeckImport(t,false);}", json.dumps(
        {"name": "Talk", "slides": [
            {"layout": "blank", "sid": f"s{i}", "annots": [
                {"k": "text", "x": 8, "y": 8, "w": 40, "text": f"Slide {i}"}]}
            for i in (1, 2, 3)]}))
    pg.wait_for_timeout(1000)
    yield pg
    ctx.close()
    assert errs == [], errs


def _at(pg):
    """Is the screen full, is a show on, is the editor full screen."""
    return pg.evaluate(
        "(d=>[!!document.fullscreenElement,!d.classList.contains('editing'),"
        "d.classList.contains('editfull')])(document.querySelector('.deck'))")


def _open(w):
    """whether a second window is still there to ask"""
    try:
        return w.evaluate("1") == 1
    except Exception:           # noqa: BLE001 -- any refusal says it is not
        return False


@in_a_browser
def test_a_show_in_a_window_goes_full_screen_and_back(page):
    pg = page
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    pg.click("#pr-window")
    pg.wait_for_timeout(700)
    assert _at(pg) == [False, True, False]
    # the slide has the window
    box = pg.evaluate(
        "(r=>[r.left,r.right,innerWidth])(document.querySelector("
        "'#deck-stage .slide').getBoundingClientRect())")
    assert box[0] < 40 and box[1] > box[2] - 40
    pg.keyboard.press("f")
    pg.wait_for_timeout(700)
    assert _at(pg) == [True, True, False]
    pg.keyboard.press("t")
    pg.wait_for_timeout(300)
    assert pg.get_attribute("#talk-full", "aria-pressed") == "true"
    pg.click("#talk-full")
    pg.wait_for_timeout(700)
    assert _at(pg) == [False, True, False]
    assert pg.get_attribute("#talk-full", "aria-pressed") == "false"
    pg.keyboard.press("t")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    assert _at(pg) == [False, False, False]
    # the next show has the screen
    pg.click("#dc-play")
    pg.wait_for_timeout(700)
    assert _at(pg) == [True, True, False]


@in_a_browser
def test_the_presenter_view_opened_during_a_show(page):
    """N, or Presenter on the Talk panel, in the middle of a show: the show
    goes on, and F fills the screen again beside the presenter's window"""
    pg = page
    pg.click("#dc-play")
    pg.wait_for_timeout(700)
    assert _at(pg) == [True, True, False]
    with pg.context.expect_page() as pi:
        pg.keyboard.press("n")
    w = pi.value
    # a browser leaves full screen for a window over it. One with no screen
    # to put it on may not, so it is made to here
    pg.evaluate("document.fullscreenElement&&document.exitFullscreen()")
    pg.wait_for_timeout(900)
    assert _open(w)
    assert _at(pg) == [False, True, False]
    assert "Press F here to fill the screen" in pg.inner_text("#deck-toast")
    # the window drives the show, and says what is on the screen
    w.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckWhere().slide") == 1
    for key, says in (("w", "Screen is white"), ("w", "Black screen"),
                      ("b", "Screen is black"), ("b", "Black screen")):
        w.keyboard.press(key)
        w.wait_for_timeout(250)
        assert w.inner_text("#jvp-black") == says, key
    pg.bring_to_front()
    pg.keyboard.press("f")
    pg.wait_for_timeout(700)
    assert _at(pg) == [True, True, False] and _open(w)
    # the show's own end is still its end
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    assert _at(pg) == [False, False, False] and not _open(w)


@in_a_browser
def test_presenting_while_the_editor_is_full_screen(page):
    """the show takes the screen as it is, and at its end the editor has it
    again; asked for in a window, it leaves full screen"""
    pg = page
    pg.set_viewport_size({"width": 1900, "height": 900})
    pg.click("#rbn-tab-view")
    pg.wait_for_timeout(400)
    pg.click("#vw-full")
    pg.wait_for_timeout(600)
    assert _at(pg) == [True, False, True]
    pg.click("#dc-play")
    pg.wait_for_timeout(900)
    assert _at(pg) == [True, True, False]
    for _ in range(4):                      # past the last slide
        pg.keyboard.press("PageDown")
        pg.wait_for_timeout(350)
    assert _at(pg) == [True, False, True]
    # ended with Escape, the same: the key that ends the show does not
    # take the editor's full screen with it
    pg.click("#dc-play")
    pg.wait_for_timeout(900)
    assert _at(pg) == [True, True, False]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    assert _at(pg) == [True, False, True]
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    pg.click("#pr-window")
    pg.wait_for_timeout(900)
    assert _at(pg) == [False, True, False]
