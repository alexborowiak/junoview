"""Disappear is where you look for it.

The Animation tab shows the exit tile with nothing selected, disabled and
saying "no selection", like every other tile on the tab, so that scanning
the tab or searching the command search (which skips hidden controls) finds
it. It is called "Disappear", the word people search with. With nothing
selected the tab shows "Disappear / no selection"; right-click a photo and
"Disappear on a click" is in the first screen of the menu, and the tile
then reads "on click 6".
"""

from __future__ import annotations

from junoview import assets


def test_the_tile_stays_on_the_tab_with_nothing_selected(out):
    """The tile shows once the thing arrives or already leaves, so a thing
    with no animation shows only the gallery and the verbs. Anything at all
    can still be sent away from the right-click menu and the Animation
    panel's "when it leaves", which does not ask whether this tile is
    showing."""
    fn = out.split("  function animOutSync(){")[1].split("\n  }")[0]
    assert "    var live=!!a&&(!!a.anim||animOut(a)!=null);" in fn
    assert "    if(wrap) wrap.hidden=!live;" in fn
    assert "    if(b) b.disabled=!a;" in fn
    assert "      if(say) say.textContent='no selection';" in fn
    assert "  function cfgLeaves(host){" in out
    assert "var ow=$('#anim-outwrap');" not in out


def test_search_finds_it_by_the_words_people_use():
    js = assets.deck_js()
    assert "    'anim-out':'disappear exit animation hide leave go away fade out '" \
        in js


def test_the_right_click_menu_has_it_in_sight(out):
    assert "      if(swapN.length===1){" in out
    assert "          menuHead(m,'animation');" in out
    assert ("          row(dGone?'Stay on the slide':'Disappear on a click',"
            "'',function(){") in out
    # ...and the menu's fold does not tuck it behind More
    assert "    'this slide':1,'this section':1,'animation':1," in out


def test_the_pane_and_the_panel_use_the_same_word(out):
    # the row is named like any other; the tag is the word
    assert "      return itemLabel(s,cl.i);" in out
    assert "      if(cl.k==='out') return 'Disappear';" in out
    assert "    cfgChip(r4,bic('exit'),'Disappear',leaving," in out


def test_help_says_how():
    html = assets.help_html()
    assert "<li><b>Making something disappear:</b>" in html
