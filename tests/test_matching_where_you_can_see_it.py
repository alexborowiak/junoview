"""Matching is reachable from the Object tab and from a thumbnail.

The Object tab's Reuse group opens with a "Match" tile, and a thumbnail's
right-click menu arms Match slide in either direction. Before, the three
point-at-it verbs were only in the canvas right-click menu and the Layers
pane, and Match slide was on the Design tab.
"""

from __future__ import annotations

from junoview import assets


def test_the_object_tab_has_a_match_tile():
    html = assets.deck_html()
    assert 'id="fmt-match"' in html
    assert "<span>Match</span></button>" in html
    out = assets.deck_js()
    assert "    show('#fmt-match',isNum&&selCount>=1);" in out
    assert "#fmt-path #fmt-lock #fmt-match #fmt-cmp-find " in out
    # the button arms, the caret holds the choices
    assert "      e.stopPropagation();matchToggle();});" in out
    assert "      e.stopPropagation();matchMenuAt(mc);});" in out


def test_the_thumbnail_menu_arms_match_slide_both_ways(out):
    assert "      row('Take the layout of another slide',function(){" in out
    assert "        goTo();armSlideMatch('from');}," in out
    assert "      row('Copy this layout to other slides',function(){" in out
    assert "        goTo();armSlideMatch('to');}," in out
    # the slide you right-clicked is the one that takes, or gives
    assert ("        if(cur!==i){cur=i;activePane=-1;selAnnot=null;"
            "selSet=[];refresh();}") in out
