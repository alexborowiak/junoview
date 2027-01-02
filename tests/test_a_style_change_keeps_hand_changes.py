"""A change to a style keeps what was set by hand.

applyStyleTo writes a whole style onto a box. A change to a style must reach
only the parts of a box that followed the style, and only the parts the
change moved. Otherwise making one heading red and then making Heading 1
bigger removes the red, and every template heading gains a box behind its
words. These run the shipped functions.
"""

from __future__ import annotations

import pytest

from helpers_js import lift_fn
from junoview import assets
from test_a_custom_heading_is_a_heading import _run

#: what the style change lifts beside the registry's own functions, with the
#: colour resolver stubbed: names compare as names here
FUNCTIONS = ("stdSize", "stdCol", "stdInk", "colDrift", "stdDiffs",
             "stdMatchesStyle", "styleParts", "styleStamp", "styleFollows",
             "stylePut", "styleMoved", "styleReset", "styleHold",
             "slideReadOnly", "slidesOwn")
STUBS = """
var STD_SIZE_TOL=1.03,STD_LUM_TOL=0.05,STD_CHAN_TOL=0.10;
function tokVal(v){return v||'';}
function rgbOf(){return null;}
function relLum(){return 0;}
function deep(x){return x===undefined?x:JSON.parse(JSON.stringify(x));}
"""


def hand_changes_prelude() -> str:
    src = assets.deck_js()
    return STUBS + "\n".join(lift_fn(src, f) for f in FUNCTIONS) + "\n"


SETUP = """
/* a box as a template makes one: left and no fill, said out loud */
function box(extra){
  var a={k:'text',text:'x'};applyStyleTo(a,'h1');a.align='left';a.bg=0;
  for(var k in extra) a[k]=extra[k];
  return a;
}
function deck(list){pres={slides:[{annots:list}]};}
function change(over){
  var held=styleHold(['h1']);
  pres.styles={h1:over};
  return held.apply();
}
"""


def _get(script: str):
    got = _run(hand_changes_prelude() + SETUP + script)
    if got is None:
        pytest.skip("no JS engine")
    return got


def test_a_bigger_style_leaves_a_hand_colour_and_adds_no_box():
    got = _get("""
      var red=box({color:'@warm'}),plain=box({}),own=box({size:9});
      deck([red,plain,own]);
      change({size:6,b:1});
      console.log(JSON.stringify([red,plain,own]));
    """)
    red, plain, own = got
    assert red["color"] == "@warm" and red["size"] == 6
    assert plain["size"] == 6
    assert own["size"] == 9              # a size set by hand stays
    for a in got:
        assert a["bg"] == 0 and a["align"] == "left", a


def test_a_new_fill_and_alignment_reach_the_boxes_that_had_none():
    got = _get("""
      var plain=box({}),mine=box({bg:1,bgc:'@lift',align:'right'});
      deck([plain,mine]);
      change({bg:'@surface',align:'center'});
      var after=[deep(plain),deep(mine)];
      change({});
      console.log(JSON.stringify(after.concat([plain])));
    """)
    plain, mine, back = got
    assert (plain["bg"], plain["bgc"], plain["align"]) == (1, "@surface",
                                                           "center")
    assert (mine["bgc"], mine["align"]) == ("@lift", "right")
    # taken off the style again: no fill, not the page's own tile
    assert back["bg"] == 0 and "bgc" not in back
    assert back.get("align", "left") == "left"


def test_none_takes_the_tile_off_a_box_drawn_on_the_slide():
    """A box that says nothing about a fill is drawn on a tile; None on
    its style has to take it off."""
    got = _get("""
      var drawn=box({});delete drawn.bg;
      var other=box({});delete other.bg;
      deck([drawn]);
      change({b:0});
      var untouched=!('bg' in drawn);
      change({b:0,bg:'none'});
      var off=drawn.bg;
      change({b:0});
      console.log(JSON.stringify([untouched,off,drawn.bg]));
    """)
    assert got == [True, 0, 0]


def test_a_colour_passed_over_while_dragging_takes_nothing():
    got = _get("""
      var red=box({color:'@warm'}),plain=box({});
      deck([red,plain]);
      var held=styleHold(['h1']);
      ['@lift','@warm','@calm'].forEach(function(c){
        pres.styles={h1:{color:c}};held.apply();});
      console.log(JSON.stringify([red,plain]));
    """)
    assert [a["color"] for a in got] == ["@warm", "@calm"]


def test_reset_puts_back_what_differs_and_nothing_else():
    got = _get("""
      var a=box({align:'center',color:'@warm',u:1});
      deck([a]);
      styleReset(a,'h1');
      console.log(JSON.stringify([a,stdMatchesStyle(a,styleDef('h1'))]));
    """)
    a, matches = got
    assert matches is True
    assert "color" not in a and "u" not in a and "align" not in a
    assert a["bg"] == 0                  # it did not differ: untouched


def test_every_door_that_edits_a_style_goes_this_way():
    js = assets.deck_js()
    restamp = lift_fn(js, "dgRestamp")
    assert "styleHold([id])" in restamp and "applyStyleTo" not in restamp
    # the Text styles menu's editor, and the whole deck's size
    menu = js.split("    function styleEditor(id,d,build){", 1)[1].split(
        "    function build(){", 1)[0]
    assert "restyleAll(" not in menu
    assert menu.count("styleEdit([id],") == 5
    assert "var held=styleHold(null);" in lift_fn(js, "scaleStyles")
    # Reset, on the Style system and in the check, resets what differs
    assert "styleReset(a,f.style)" in js
    assert "styleReset(a,a.style)" in js


def test_the_screen_keeps_the_keys_and_follows_undo():
    js = assets.deck_js()
    assert "var dgUp=!!document.getElementById('deck-design');" in js
    # (nor while All text, on the same screen, is up, or any other sheet over
    # the page, unless the caret is in words of that sheet)
    assert ("if(document.getElementById('deck-design')\n"
            "       ||document.getElementById('deck-alltext')\n"
            "       ||(!e.target.isContentEditable&&keySheet())) return;") in js
    assert "if(typeof dgHistSync==='function') dgHistSync();" in lift_fn(
        js, "histRestore")
