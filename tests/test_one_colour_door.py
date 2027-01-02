"""One colour button, and a quick row that is your own history.

The Colour button opens a menu that reads Recently used / This deck's colours
/ Standard colours / Any other colour, with the hex box, the rgb box and the
transparency slider in it. The quick colour list holds the last colours used.
Both the background and the text have transparency options. Dragging the
slider previews the box going see-through; Apply closes the menu and the
colour appears at the head of both quick rows.
"""

from __future__ import annotations

import json

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets


def test_the_picker_is_the_bottom_of_the_menu_not_a_menu_inside_it(out):
    html = assets.deck_html()
    # the two rainbow "+" chips that opened a second popup are gone
    assert 'id="sw-custom"' not in html
    assert 'id="swbg-custom"' not in html
    assert "    var swc=$('#sw-custom');" not in out
    # ...and the one picker element is mounted into whichever door opened
    assert "  function cpMountInline(menu,target){" in out
    assert "    cpEl.classList.add('cp-inline');" in out
    assert "    menu.appendChild(cpEl);" in out
    # a third tab, Picture or pattern, has no picker to show
    assert "      cpMountInline(menu,mode==='paint'?'fill':mode);" in out
    assert "return [['text','Text'],['highlight','Highlight']];" in out
    assert "return [['fill','Fill'],['border','Border']].concat(" in out
    # it is one element, so it goes home when the menu closes
    assert "  function cpUnmount(){" in out
    assert "  var cpHome=cpEl?cpEl.parentNode:null;" in out
    assert ("      if(menu.hidden){pvEnd(false);cpUnmount();"
            "if(target==='fill') cpNext=null;}})") in out
    # ...including when the line panel wants it as a floating popup
    assert "    cpUnmount();\n    var rcf=$('#cp-recent');" in out


def test_both_doors_carry_the_transparency_slider(out):
    """It was in the popup behind the chip, so neither door had it."""
    html = assets.deck_html()
    assert 'id="cp-alpha"' in html
    # one element, mounted for text and for fill alike
    assert ("  [['#fmt-txcol-btn','#fmt-txcol-menu','text'],\n"
            "   ['#fmt-fillcol-btn','#fmt-fillcol-menu','fill']]") in out
    # and a section, not a card: no border, no shadow, no width of its own
    assert (".sw-menu>.color-pop.cp-inline{box-sizing:border-box;flex:0 0 100%;\n"
            "  min-width:0;position:static;width:auto;") in out
    assert ".cp-recent[hidden]{display:none!important;}" in out
    # ...and only the two colour menus widen for it: .sw-menu is also
    # the line panel's stroke-WIDTH menu
    assert ("#fmt-txcol-menu,#fmt-fillcol-menu{box-sizing:border-box;\n"
            "  width:min(264px,calc(100vw - 12px));}") in out


def test_apply_closes_the_menu_it_is_mounted_in(out):
    """Hiding the section inside an open menu would leave a door standing
    over a hole."""
    assert "    var host=(cpEl&&cpEl.classList.contains('cp-inline'))" in out
    assert "    if(host) overlayHide(host); else if(cpEl) overlayHide(cpEl);" in out


def test_every_colour_you_pick_is_a_colour_you_used(out):
    """One history, written by every path -- so the row can read it."""
    assert "  function recentColors(){" in out
    assert "  function pushRecentColor(str){" in out
    assert "    quickSwatchSync(true);" in out
    assert "  function applyTextColor(c){\n    pushRecentColor(c);" in out
    assert ("  function applyFillColor(c){\n    pushRecentColor(c);"
            "fmtApply(boxesOnly(fillMut(c)));}") in out
    assert "    pushRecentColor(str);" in out
    # cpPushRecent/cpRecent were a second copy of the same store
    assert "function cpPushRecent" not in out
    assert "function cpRecent()" not in out


def _quick(recent):
    """quickRow, with these as the colours last used."""
    bar = assets.load("js/deck/30-format-bar.js")
    ann = assets.load("js/deck/15-annotations.js")
    return run_json("\n".join(
        [lift_var(ann, "TOKENS_DEFAULT")]
        + [lift_fn(ann, f) for f in ("tokRef", "tokShadeOf", "tokVal")]
        + [lift_fn(bar, f) for f in ("colDrawn", "colsOnce", "quickRow")]
    ) + """
var pres={slides:[]},cur=0,paintSlide=null;
function tokens(){return TOKENS_DEFAULT;}
function sectionColorFor(){return '';}
function recentColors(){return """ + json.dumps(recent) + """;}
console.log(JSON.stringify(quickRow()));""")


def test_a_colour_is_offered_once_however_it_was_written():
    """A highlight keeps its colour as a number, so the deck's own green
    was there twice: as that number and as itself."""
    assert _quick(["#46a892", "@calm", "#F0A848"]) == [
        "@calm", "@lift", "@accent", "@warm", "@ink", "@quiet"]
    # the section's colour, on a slide in no section, would be a blank chip
    assert "@section" not in _quick(["@section"])


def test_the_quick_row_is_the_colours_you_last_used(out):
    # padded with the deck's own, so a fresh deck still leads with its six
    assert _quick([]) == ["@accent", "@warm", "@lift", "@calm", "@ink",
                          "@quiet"]
    assert _quick(["#123456", "@lift"]) == [
        "#123456", "@lift", "@accent", "@warm", "@calm", "@ink"]
    assert "      var row=quickRow();" in out
    assert "          b.style.background=tokVal(ref);" in out
    # ...each named by what it colours, as the button over it is
    assert "        +': '+colorLabel(b.dataset.c);" in out
    # a deck reference stays a reference, so a recent that is the accent
    # still follows the deck
    assert "  function colorLabel(str){" in out
    assert "    var k=tokRef(str),sh=tokShadeOf(str);" in out
    # ...and changing a deck colour repaints the row
    assert "    quickSwatchSync(true);\n    refresh();" in out


def test_the_menu_reads_recent_then_deck_then_standard(out):
    html = assets.deck_html()
    i = html.index('id="fmt-txcol-menu"')
    seg = html[i:i + 400]
    assert '<span class="sw-recrow" hidden></span>' in seg
    assert 'class="fmt-lab sw-stdlab" id="fmt-txlab"' in seg
    # the deck row is built in between, not at the very top as before
    assert "        menu.insertBefore(row,menu.querySelector('.sw-stdlab'));" in out
    assert "    lab.className='fmt-lab';lab.textContent='Recently used';" in out
    assert "    var rec=colsOnce(recentColors()).slice(0,7);" in out


def test_opening_the_door_keeps_the_caret(out):
    """The picker inside it could otherwise only ever colour the whole
    box, because clicking the door blurred the words."""
    assert ("    btn.addEventListener('mousedown',function(e){\n"
            "      if(activeTextEditable()) e.preventDefault();});") in out
