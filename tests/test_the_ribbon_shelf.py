"""A chooser opens its options in the ribbon, not over the slide.

Whole slide and build order are on the right-hand side, and each of
transition, effect, time and text, and motion opens a horizontal display of
its options in the ribbon, for the one clicked. Every chooser has a door
and a readout, so the options do not go in a pop-up over the slide.
"""

from __future__ import annotations


def test_the_shelf_is_in_the_bar(out):
    assert 'id="rbn-shelf"' in out
    assert 'id="rbn-shelf-name"' in out
    assert 'id="rbn-shelf-body"' in out
    assert 'id="rbn-shelf-close"' in out
    # a row of its own while open, and no space at all while not. A grid
    # row, not a wrapped flex line: with the groups items of the same
    # wrapping container, the last group would go onto the shelf's line once
    # the fold ladder had nothing left to give (the bar wears .shelf-open
    # while the shelf shows)
    assert (".deck:not(.rbn-side) .edit-tools.ribbon.shelf-open{\n"
            "  display:grid;grid-template-rows:var(--rbn-bar-h) auto;") in out
    assert (".edit-tools.ribbon.shelf-open .rbn-grp{\n"
            "  grid-row:1;}") in out
    assert (".edit-tools.ribbon>.rbn-shelf:not([hidden]){\n"
            "  grid-row:2;grid-column:1/-1;contain:inline-size;") in out
    assert "flex:1 0 100%;order:99;" not in out
    assert "{flex-wrap:wrap;\n  height:auto;min-height:92px;}" not in out
    # one line of options, not the group's two-track grid
    assert (".rbn-shelf-body>.rbn-row{display:flex;align-items:center;\n"
            "  height:auto;column-gap:var(--rbn-col-gap);}") in out
    # (the class twice, to outrank each strip's own row-width rule)
    assert ".rbn-shelf-body .strip-frame>.fx-strip.fx-strip{flex-wrap:nowrap;" in out
    # the door that owns it reads as pressed
    assert ".rbn-grp.rbn-shelved .rbn-foldbtn{" in out


def test_the_verb_groups_follow_the_choosers(out):
    # after the choosers, packed against them: the shelf takes a line of its
    # own, so the hole margin-left:auto left would buy nothing
    assert ".rbn-build{order:8;}" in out
    # Build order leads the tab: the Animation panel is the door onto
    # everything the tab stopped showing, so it goes where a narrow window
    # never reaches
    assert ".rbn-order{order:0;}" in out
    # the choosers follow it, in the order they were already in; the
    # transition went to the Present tab (after Play, Version, Talk)
    assert ".rbn-trans{order:4;}" in out
    assert ".rbn-anim{order:1;}" in out
    assert ".rbn-timing{order:2;}" in out
    assert ".rbn-exit{order:3;}" in out
    assert ".rbn-motion{order:4;}" in out


def test_one_row_at_a_time_and_it_is_the_same_row(out):
    """The row is never rebuilt: the same element moves between its
    parked holder and the shelf, so every listener, pressed state and
    readout on it survives."""
    assert "  function rbnShelfOpen(g){" in out
    assert "    if(rbnShelfFor===g){rbnShelfDismiss();return true;}" in out
    assert "    rbnShelfClose();" in out          # another one swaps
    assert "    body.appendChild(row);" in out
    assert "      if(menu&&row) menu.appendChild(row);" in out
    # only a group the user keeps folded goes to the shelf; one folded
    # because the window is narrow keeps its pop-up (not on a side-docked
    # ribbon, which has no line for a shelf)
    assert ("      if(compact&&!deckEl.classList.contains('rbn-side')"
            "&&rbnShelfOpen(g)){") in out


def test_the_shelf_survives_every_measuring_pass(out):
    """fitEditRibbon unfolds the whole bar to judge the row. Each pass hands
    the shelf's row back, so without this the shelf would shut itself on
    every selection change."""
    assert "    if(rbnShelfFor) rbnShelfWant=rbnShelfFor;" in out
    assert "  function rbnShelfRestore(){" in out
    assert "    if(!g||rbnShelfFor) return;" in out
    # both ends of every cycle: a fit keeps the choosers folded (it does not
    # unfold them) and puts the shelf back after
    prep = out.split("  function ribbonFitPrepare(ctx){")[1] \
        .split("\n  }\n")[0]
    assert prep.index("    if(rbnShelfFor) rbnShelfWant=rbnShelfFor;") \
        < prep.index("      else if(!f) rbnFoldGroup(g);") \
        < prep.index("    rbnShelfRestore();")
    # a user close forgets it; bookkeeping does not
    assert "  function rbnShelfDismiss(){rbnShelfWant=null;rbnShelfClose();}" in out
    # ...and a tab change gives the row back to the tab it came from
    assert "    rbnShelfSync();" in out
    # a group that left the document is forgotten; one its tab took away
    # (data-off) or that hid is closed and remembered, so coming back to the
    # tab finds the shelf where it was
    assert "    if(!document.contains(g)){rbnShelfDismiss();return;}" in out
    assert ("    if(g.hidden||g.hasAttribute('data-off'))"
            "{rbnShelfWant=g;rbnShelfClose();}") in out


def test_a_shelved_group_is_still_counted_as_occupied(out):
    """syncRibbonGroups hides a group with nothing in it, and a shelved
    group has nothing in it but its door -- which that pass skips. It
    would have hidden the group out from under the row it is showing."""
    assert "    var SEL='button,input,select,.sh-drop,.fmt-path';" in out
    assert ("      var shelved=(typeof rbnFoldRow==='function')"
            "?rbnFoldRow(g):null;") in out
    assert ("        kids=kids.concat([].slice.call("
            "shelved.querySelectorAll(SEL)));") in out
    assert "        var stop=g.contains(n)?g:shelved;" in out
    assert "        while(n&&n!==stop){" in out
    # and the readout reads the row wherever it is sitting (in place, in
    # its door, or on the shelf: ribbonGroupRow falls back to rbnFoldRow)
    assert "  function rbnFoldRow(g){" in out
    calc = out.split("  function rbnReadoutCalc(g){")[1].split("\n  }\n")[0]
    assert "    var row=ribbonGroupRow(g);" in calc
    grow = out.split("  function ribbonGroupRow(g){")[1].split("\n  }\n")[0]
    assert "    return rbnFoldRow(g);" in grow


def test_disappear_is_named_for_what_you_are_choosing(out):
    """Disappear is named for what it does to the object, and the tile
    carries the word people search with, under Exit, with the click it
    happens on beneath it."""
    assert '<span class="rbn-lab">Exit</span>' in out
    assert "<span>Disappear</span>" in out
    assert '<span class="rbn-lab">Disappear</span>' not in out
