"""File control shows its files as a List or as Large icons, and the
list's size, storage and editing only when Show details is pressed.

The live check is
tests/test_projects_in_a_browser.py::test_file_control_details_and_large_icons.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets


def _deck() -> str:
    return assets.deck_js()


def test_the_view_bar_says_what_it_does():
    bar = lift_fn(_deck(), "fdpViewBar")
    # words and an icon each, the one on screen pressed
    assert "det?'Hide details':'Show details'" in bar
    assert "['list','table','List'," in bar
    assert "['icons','grid','Large icons'," in bar
    assert "b.setAttribute('aria-pressed',String(view===o[0]));" in bar
    # Show details is the list's alone
    assert bar.index("if(view==='list'){") < bar.index("Show details")
    # both choices are remembered in this browser
    prefs = lift_fn(_deck(), "fdpPref")
    assert "localStorage.getItem('junoview:fdp-'+k)" in prefs


def test_details_are_hidden_until_asked_for():
    draw = lift_fn(_deck(), "folderPageDraw")
    assert "det=view==='list'&&fdpPref('details')==='1';" in draw
    assert "ovw.classList.toggle('fdp-detailed',det);" in draw
    css = assets.load("css/deck.css")
    block = css[css.index("/* ---- File control: list or large icons, and show detail"
                          "s"):]
    for cell in ("ct-c-sz", "ct-c-where", "ct-c-opt"):
        assert (f".deck-folder:not(.fdp-detailed) .fdp-files .{cell}"
                in block), cell
    assert re.search(r"\.deck-folder:not\(\.fdp-detailed\) \.fdp-cols\{\s*"
                     r"grid-template-columns:minmax\(160px,1fr\) 70px 110px "
                     r"90px 90px;\}", block)


def test_large_icons_list_every_file_folder_by_folder():
    js = _deck()
    icons = lift_fn(js, "fdpIcons")
    # every file, open folders or shut in the list
    assert "here:binderMemberHere,shut:{},open:open" in icons
    # each folder's part is a drop target with its path, as the list's
    # folder rows are, so a drag moves a file into it
    assert "var sec=fdpEl('section','fdp-ig pjt-dir');" in icons
    assert "sec.dataset.path=s.path;" in icons
    tile = lift_fn(js, "fdpIconTile")
    # a picture of the first slide or page, the shape of its page
    assert "th.appendChild(fdpMini(d,0,110));" in tile
    assert "m=miniOf(d.slides[i]);" in lift_fn(js, "fdpMini")
    # opened with a double-click or Enter; the list's menu on a right-click
    assert "t.addEventListener('dblclick',openIt);" in tile
    assert "pjtMenu(t,e);" in tile
    # the bigger preview, a moment after the pointer stops on it
    assert "fdpPeekSoon(t,it);" in tile
    assert "t.addEventListener('pointerleave',fdpPeekHide);" in tile
    peek = lift_fn(js, "fdpPeekShow")
    # a notes page shows its first notes, as cards
    assert ("big.appendChild(k==='notes'?jnMini(d,12):fdpMini(d,0,200));"
            in peek)
    # gone with a redraw or the page
    assert "fdpPeekHide();" in lift_fn(js, "folderPageDraw")
    assert "fdpPeekHide();" in lift_fn(js, "folderPageClose")
