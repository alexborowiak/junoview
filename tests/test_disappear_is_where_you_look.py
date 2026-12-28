"""Disappear is where you look for it.

The Animation tab shows the exit tile for anything selected, so that
scanning the tab or searching the command search finds it. It is called
"Disappear", the word people search with. Right-click a photo and
"Disappear on a click" is in the first screen of the menu, and the tile
then reads "on click 6".
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_the_tile_shows_for_anything_selected(out):
    """The tile shows for anything selected: a thing on the slide from the
    start can still disappear partway through. With nothing selected it is
    put away, like the other tiles that act on a selection. The right-click
    menu and the Animation panel's "when it leaves" offer it too."""
    fn = out.split("  function animOutSync(){")[1].split("\n  }")[0]
    assert "    var live=!!a;" in fn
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
    moves = lift_fn(out, "cmMoveRows")
    # not on a page with no animation: a logbook, a starboard, a notes page
    assert "if(!a||a.hide||presKind(pres)) return;" in moves
    assert ("c.row(gone?'Stay on the slide':'Disappear on a click',"
            "'',function(){") in moves
    # it is one of the Animate rows, for one object and for several
    assert out.count("{fly:'Animate',ic:'appear',of:['moves','ties',"
                     "'swap']}") == 2


def test_the_pane_and_the_panel_use_the_same_word(out):
    # the row is named like any other; the tag is the word
    assert "      if(!f&&!(m&&!a.name)) return itemLabel(s,cl.i);" in out
    assert ("        return 'Leaves: '+fxName(fxNow(a,true).t,true)"
            in out)
    assert "      cfgChip(row,bic('exit'),'Disappear',false," in out


def test_help_says_how():
    html = assets.help_html()
    leaves = html.split("<li><b>How a thing leaves.</b>")[1].split("</li>")[0]
    # the button by its name, and what its arrow holds
    assert "Disappear</b> on the Animation tab" in leaves
    assert "when something else arrives" in leaves
