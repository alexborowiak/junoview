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
from helpers_js import lift_fn, run_json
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
    # for one show only
    assert "    if(m!=='view') showWin=false;\n" in js
    # Esc in full screen ends the show, unless the show is to go on
    assert "if(mode!=='view'||deckEl.hidden||showWin) return;" in js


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
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    pg.click("#pr-window")
    pg.wait_for_timeout(900)
    assert _at(pg) == [False, True, False]
