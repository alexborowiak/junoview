"""The standalone HTML export carries the show.

The export also carries each slide at every click, painted by the show's
renderer, and a player with a Present button. The browser half is
test_exported_page_can_be_presented_in_a_browser; these tests check the
seams.
"""

from __future__ import annotations

from helpers_js import lift_fn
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
