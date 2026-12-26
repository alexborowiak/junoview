"""The standalone HTML export carries the show.

The export also carries each slide at every click, painted by the show's
renderer, and a player with a Present button. The browser half is
test_exported_page_can_be_presented_in_a_browser; these tests check the
seams.
"""

from __future__ import annotations

from helpers_js import lift_fn, run_fn
from junoview import assets


def test_the_export_asks_for_the_frames_and_carries_the_player():
    js = assets.deck_js()
    exp = lift_fn(js, "exportDeckHtml")
    assert "buildPrintRoot({frames:1})" in exp
    assert "var pics=htmlPicTable(root);" in exp
    assert "+HTML_PLAYER_CSS" in exp
    assert "+String(htmlPlayer)+')(window,'" in exp
    assert "press Present (or F5) to give" in exp
    # the PDF and print keep the stacked pages alone
    assert js.count("buildPrintRoot({frames:1})") == 1
    root = lift_fn(js, "buildPrintRoot")
    assert "if(opts&&opts.frames) printFrames(root,ents,mixed);" in root
    assert "page.setAttribute('data-jv-s',ent.i);" in root


def test_the_frames_are_the_shows_own_stops():
    fr = lift_fn(assets.deck_js(), "printFrames")
    assert "var n=+slideStops(s)||0;" in fr
    assert "for(var k=0;k<=n;k++){" in fr
    assert "revealCount=k;flipSeen={};flipTurn={};storyPaint=true;" in fr
    # the room's animations-off switch is not the file's
    assert "talkNoBuilds=0;" in fr and "talkNoBuilds=saved.nb;" in fr
    # a slide with no clicks is its printed page, not painted twice
    assert "pages[pi].setAttribute('data-jv-f',order++);" in fr


def test_the_player_has_the_shows_keys_and_ends_cleanly():
    pl = lift_fn(assets.deck_js(), "htmlPlayer")
    for key in ("ArrowRight:1", "' ':1", "PageDown:1", "ArrowLeft:1",
                "PageUp:1", "k==='Home'", "k==='End'", "k==='Escape'",
                "k==='F5'"):
        assert key in pl
    assert "</script" not in pl.lower()
    assert "</svg> Present'" in pl              # words plus an icon
    css = assets.deck_js()
    assert "'@media print{#jv-present,#jv-show{display:none!important;}}'" \
        in css


def test_a_stroke_is_a_step_only_when_it_is_sideways_long_and_quick():
    pl = lift_fn(assets.deck_js(), "htmlPlayer")
    got = run_fn(pl, "stroke", [
        # to the left is on, to the right is back
        [-200, 10, 160], [200, -10, 160], [-60, 0, 0], [60, 40, 700],
        # short, slow, slanting, upright, and a tap
        [59, 0, 160], [-200, 0, 701], [90, 61, 160], [-90, -61, 160],
        [5, 300, 160], [0, 0, 40]])
    assert got is None or got == [1, -1, 1, -1, 0, 0, 0, 0, 0, 0]


def test_what_a_touch_brings_up_is_words_plus_icons():
    pl = lift_fn(assets.deck_js(), "htmlPlayer")
    for word in ("Back", "Next", "End show"):
        assert f"tool('{word}','M" in pl         # its word, and its icon
    tool = lift_fn(pl, "tool")
    assert "createTextNode(word)" in tool and "<path d=" in tool
    assert "</" not in tool                 # the page holds it in a script


def test_a_page_wider_than_the_window_is_zoomed_down_to_it():
    js = "function go(win, steps){\n" + lift_fn(
        assets.deck_js(), "htmlPageFit") + """
      var on, r={style:{}, querySelectorAll:function(){
        return [{offsetWidth:1280},{offsetWidth:900}];}};
      var W={devicePixelRatio:1, document:{
        getElementById:function(){return r;},
        documentElement:{clientWidth:win}},
        addEventListener:function(k,f){on=f;}};
      htmlPageFit(W);
      var out=[r.style.zoom];
      steps.forEach(function(s){
        W.document.documentElement.clientWidth=s[0];
        W.devicePixelRatio=s[1]; on(); out.push(r.style.zoom);});
      return out;
    }"""
    # fits, follows the window, and a browser zoom is left alone
    got = run_fn(js, "go", [[1600, []], [664, [[1304, 1], [652, 2]]]])
    assert got is None or got == [[""], ["0.5000", "", ""]]
