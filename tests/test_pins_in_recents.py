"""Pins in Recents.

A pinned presentation heads Recent (on Home, in the library dialog and in
the presenting drawer's Recents) and never falls off the end of the list.
The pin is a small button on every row, and a rename or a delete follows
it. Notebooks get the same on Home's recent list and in the open dialog,
kept beside the six-or-ten recent paths so the pins do not eat the list.

Driven live: pinning the last presentation on Home moved it to the top
with the pinned mark, a notebook likewise, both survived a reload, and the
library's Recent column led with the pinned one.
"""

from __future__ import annotations


def test_pinned_presentations_lead_recent_and_never_drop(out):
    assert "  var PRESENT_PIN_KEY=PFX+'pinned-presentations';" in out
    assert "    'pinned-presentations':1," in out
    assert "  function togglePinPresentation(name){" in out
    fn = out.split("  function savedRecentPresentationNames(){")[1] \
        .split("\n  }")[0]
    assert ("    names=pins.concat(names.filter(function(n){"
            "return pins.indexOf(n)<0;}));") in fn
    assert "        if(p) p.pinned=pins.indexOf(name)>=0;" in fn
    # a rename and a delete follow the pin
    assert ("    lsSet(PRESENT_PIN_KEY,JSON.stringify(rename("
            "pinnedPresentationNames())));") in out
    assert ("    lsSet(PRESENT_PIN_KEY,JSON.stringify(pinnedPresentationNames()"
            "\n      .filter(function(n){return n!==name;})));") in out


def test_the_pin_is_on_every_row(out):
    # the library dialog
    assert "    pin.className='presentation-hub-pin'+(pinned?' on':'');" in out
    assert ("      /* no toast: the row moves, and its pin lights */\n"
            "      togglePinPresentation(p.name);") in out
    # Home's presentations, through the deck's own toggle
    assert "    window.SemApp.deckPinToggle=togglePinPresentation;" in out
    # (homeDeckRow is a function of its own)
    assert "      if(APP.deckPinToggle) APP.deckPinToggle(p.name);" in out
    # on Home the pins are a column of their own, beside Recent
    assert "    [[pinHost,pins],[host,rest]].forEach(function(x){" in out
    # notebooks: Home and the open dialog
    assert "  function nbPinToggle(p){" in out
    # takes how many notebooks to show, so repositories that join the
    # dialog's list after the pins never take a notebook's place
    assert "  function recentWithPins(n){" in out
    assert "    var rec=recentWithPins(12),pins=nbPinned();" in out
    assert "    fillRecent(pinHost,pins,pins);" in out
    assert "      b.appendChild(pinButton(p,pins.indexOf(p)>=0,'recent-pin'));" \
        in out
    assert ".odlg-r .recent-pin{grid-column:3;grid-row:1/3;align-self:center;}" \
        in out
