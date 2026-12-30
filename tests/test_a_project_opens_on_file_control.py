"""A project with no file open is File control, and opens that way.

The "No file is open" page does not exist. The `empty` state of a project
(no tab, the presentation loaded under it shows no slides) is File control
over the editor, and it stays up until a file or a page is opened: no press
outside, Escape or its own button closes it. A project opened from any entry
point clears its open tabs and lands there. The live check is
tests/test_projects_in_a_browser.py.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def _deck() -> str:
    return assets.deck_js()


def test_no_file_open_is_file_control():
    js = _deck()
    assert "'No file is open'" not in js
    assert "function projPageEmpty" not in js
    page = lift_fn(js, "projPageOpen")
    assert "if(key==='empty'){projEmptyOpen(bn);return;}" in page
    empty = lift_fn(js, "projEmptyOpen")
    # the state is still `empty`: no tab, no slides down the side
    assert "projPageKey='empty';projPageBn=bn;" in empty
    assert "deckEl.classList.add('pfp-empty');" in empty
    # ...and the page over the editor is File control
    assert "if(!$('#deck-folder')) folderPage(bn);" in empty


def test_file_control_stands_while_nothing_is_open():
    js = _deck()
    holds = lift_fn(js, "fdpHolds")
    assert "projPageKey==='empty'" in holds
    # Escape and its own button leave it up (Escape ends a guide there)
    key = lift_fn(js, "folderPageKey")
    assert key.index("if(fdpHolds()){if(typeof gdStop==='function') gdStop();"
                     "return;}") < key.index(
        "folderPageClose();", key.index("if(e.key==='Escape'){"))
    # and its button pressed while it is up changes nothing
    assert "if($('#deck-folder')) return;" in lift_fn(js, "folderPage")


def test_opening_a_project_opens_nothing():
    js = _deck()
    bare = lift_fn(js, "projOpenBare")
    assert "projTabsSet(bn,[]);" in bare and "projEmptyOpen(bn);" in bare
    soon = lift_fn(js, "folderPageNow")
    # (veiled from the press that opens it until File control is up)
    assert "if(keep!==true) deckEl.classList.add('pj-veil');" in lift_fn(
        js, "folderPageSoon")
    assert "projOpenBare(nm);" in soon
    # a project come back to is File control too, its open files still tabs
    assert "if(keep==='back') projEmptyOpen(nm);" in soon
    # a project come back to, and one opened, say which of the two it is
    assert "folderPageSoon(bn,tabs?'back':false,tabs);" in lift_fn(
        js, "projOpenOn")
    assert "else if(!keep) projOpenBare(nm);" in soon
