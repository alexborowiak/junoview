"""Picking a notebook card into a frame works.

While a deck is open the editor marks everything behind it inert (#docs
among them). A pick hides the deck to show the notebook, so pick mode must
lift that isolation, and endPick's openDeck restores it; otherwise a click
on a card hits <body> and the frame never fills. Escape is heard on window
in capture, so it runs before any notebook control that answers Escape.

Driven at 1366x657: a frame drawn with From notebook, a figure card
clicked, the frame filled with the figure; a second pick ended by one
Escape with the notebook's Which plots menu open.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_a_pick_brings_the_notebook_back_to_life():
    js = assets.deck_js()
    start = lift_fn(js, "startPick")
    assert start.index("deckEl.hidden=true;") < start.index(
        "deckIsolate(false);")
    # and leaving the pick restores the editor, isolation and all
    end = lift_fn(js, "endPick")
    assert "openDeck('edit',true);" in end
    ui = lift_fn(js, "setUIModeRun")   # the body of setUIMode
    assert "deckIsolate(full,editing);" in ui


def test_escape_ends_a_pick_at_the_first_press():
    js = assets.deck_js()
    guard = ("  window.addEventListener('keydown',function(e){\n"
             "    if(picking<0||e.key!=='Escape') return;\n")
    assert guard in js
    body = js.split(guard, 1)[1].split("  },true);", 1)[0]
    # a dialog opened over the pick has the press first
    assert body.index("#helpdlg:not([hidden])") \
        < body.index("e.preventDefault();e.stopImmediatePropagation();") \
        < body.index("endPick();")


def test_a_pick_left_running_is_dropped_when_the_editor_comes_back():
    """Home is clickable during a pick, so reopening the deck from Home
    (Recent, New, Open, its tab, a route) must end the pick, or the editor
    ignores every key but Escape. openDeck drops it unless endPick itself
    is resuming."""
    js = assets.deck_js()
    od = js.split("  function openDeck(m,resume){\n", 1)[1]
    assert od.startswith("    if(!resume) dropPick();\n")
    drop = js.split("  function dropPick(){", 1)[1].split("\n  }\n", 1)[0]
    assert "document.body.classList.remove('picking');" in drop
    assert "if(wasMulti&&pickAdded) markDirty();" in drop
