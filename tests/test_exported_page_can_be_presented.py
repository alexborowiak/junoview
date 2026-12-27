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


def test_a_key_is_a_page_in_the_exported_page():
    """Each key goes one page on from the page in view, also when it is
    pressed again before the window has arrived, and also at the foot, where
    the last pages cannot reach the top of the window."""
    js = "function go(height,gap,keys){" + lift_fn(
        assets.deck_js(), "htmlPageKeys") + """
      var y=0,goal=0,now=0,hear=null,H=760,all=4*height;
      function page(i){return {
        getBoundingClientRect:function(){
          return {top:i*height-y,bottom:(i+1)*height-y};},
        scrollIntoView:function(){
          goal=Math.min(i*height,Math.max(0,all-H));}};}
      var ps=[0,1,2,3].map(page);
      var W={innerHeight:H,performance:{now:function(){return now;}},
        document:{documentElement:{scrollHeight:all},
          querySelectorAll:function(){return ps;},
          addEventListener:function(k,f){hear=f;}}};
      Object.defineProperty(W,'pageYOffset',{get:function(){return y;}});
      htmlPageKeys(W);
      return keys.map(function(k){
        var took=false; now+=gap; if(gap>900) y=goal;
        hear({key:k.replace('Alt+',''),altKey:/^Alt/.test(k),
          preventDefault:function(){took=true;}});
        return [took,goal];});
    }"""
    right, left = "ArrowRight", "ArrowLeft"
    walk, quick, foot, tall = run_fn(js, "go", [
        [800, 2000, [right, " ", left, "Alt+" + left, right, right, right]],
        [800, 60, [right, right, right]],
        [300, 2000, [right, right, right, right, left, left, left]],
        [2000, 2000, ["PageDown", " ", right]]])
    assert walk == [[True, 800], [True, 1600], [True, 800], [False, 800],
                    [True, 1600], [True, 2400], [True, 2400]]
    assert quick == [[True, 800], [True, 1600], [True, 2400]]
    assert [g for _, g in foot] == [300, 440, 440, 440, 440, 300, 0]
    # a page much taller than the window is read through first, by the
    # browser's own Page down; an arrow is always a page
    assert tall == [[False, 0], [False, 0], [True, 2000]]
