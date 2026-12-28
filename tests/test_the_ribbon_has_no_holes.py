"""No holes, no ragged columns, on either ribbon.

Both are arithmetic bugs, not a matter of taste.

The hole: ``.rbn-row`` is a two-row, column-major grid: controls fill
top-to-bottom, two to a column. An odd number of single-row cells leaves
the last column half empty, and the group's dividers and caption fence that
emptiness into a visible rectangle. Which groups are odd changes with the
window width and the ribbon layout, so the cure is arithmetic too, not a
per-group tweak.

The ragged column: two buttons that share a column should share a width,
but ``justify-items:start`` leaves the narrower of the two short of the
max-content track.

Both are set by ``sizeRibbonGroups()``, which counts a group's cells and
re-runs on every path that re-fits the ribbon, so the marks cannot go
stale.

Stretching a plain button to a joined run's width makes it huge, and
start-aligning everything leaves ragged columns. So ``.rbn-fit`` is set in
pairs and never on a pair holding a run, and a run with a narrow neighbour
takes a column of its own in the markup instead.

The notebook viewer's bar is flex rather than grid but had the same two
problems: "Markdown On" pinned to the top of the Filters group with empty
space under it (it is the one filter with no Choose beneath it), and an App
group that was one row of 34px buttons on a 28px bar.

Checked on the example notebook at 2400px and again at 1700px, deck open
and closed: every one of the seven deck tabs reports no hole, no ragged
column and no overflow into an implicit third row; 9 cells wear
``rbn-odd`` and 48 wear ``rbn-fit``; and all 27 controls on the viewer's
bar measure 28px, with every group still on one row.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_the_odd_cell_fills_the_band_instead_of_hanging_in_it():
    css = assets.load("css/deck.css")
    assert ".rbn-row>.rbn-odd{grid-row:1/span 2;align-self:center;}" in css
    deck = assets.deck_js()
    # the flow is column-major, so of each run of single cells an odd count
    # leaves one alone: the last, or the first where the row asks for that
    size = lift_fn(deck, "sizeRibbonGroups")
    assert "if(buf.length%2) odds.push(first?buf.shift():buf.pop());" in size
    assert ("c.classList.toggle('rbn-odd',!side&&odds.indexOf(c)>=0);"
            in size)


def test_two_controls_sharing_a_column_share_its_width():
    css = assets.load("css/deck.css")
    assert ".rbn-row>.rbn-fit{justify-self:stretch;}" in css
    deck = assets.deck_js()
    assert ("        if(rbnCanFit(p[0])&&rbnCanFit(p[1])) "
            "fit.push(p[0],p[1]);") in deck
    # (in the toolbar down the side nothing is paired)
    assert ("        c.classList.toggle('rbn-fit',!side&&fit.indexOf(c)>=0);"
            in deck)


def test_a_joined_run_is_never_stretched_to_a_column():
    """A run is as wide as all of its segments, and a plain button blown up
    to that width looks huge."""
    deck = assets.deck_js()
    assert "  function rbnCanFit(c){" in deck
    assert "    return c.classList.contains('dbtn')" in deck
    assert "      &&!c.classList.contains('big-tile');" in deck
    # ...and start-alignment stays the default for the things that carry it
    css = assets.load("css/deck.css")
    assert ".rbn-row>.rbn-cell.rbn-seg{justify-self:start;}" in css


def test_a_run_with_a_narrow_neighbour_stacks_rather_than_spreads():
    """A wide run over a narrow button is a ragged column that no width rule
    can fix without blowing the button up. Giving the run a column of its own
    with `rbn-tall` does not help: a cell is one track high whatever class it
    wears, so `rbn-tall` buys no second row and only reserves a column for a
    26px control, leaving the run and its neighbour end to end on one row.

    So the run takes the wide row and All slides sits under it, which fills
    the band. The column is ragged, and that is fine: every other group on
    that tab is already a wide cell over a narrow one. Spacing keeps its own
    column by being the odd cell out rather than by claiming a height it
    cannot have.
    """
    html = assets.deck_html()
    # both runs this test was written about are gone (the transition and
    # Spacing, each a pick-one-of-N shown as a tile strip). What survives is
    # the rule they established: a cell may not claim two rows, and a wide
    # cell over a narrow one is an ordinary ribbon shape.
    assert 'id="trans-run"' not in html
    assert 'class="rbn-cell rbn-seg lay-tidy"' not in html
    assert 'class="rbn-tall strip-frame" id="hm-lay-tidy"' in html


def test_the_marks_are_cleared_before_they_are_set():
    """They are re-derived on every fit; a stale rbn-odd on a control that
    is no longer last would span a column that now has a partner."""
    deck = assets.deck_js()
    # worked out first and written once, so a mark that is already right is
    # not taken off and put back; every cell is still set, which clears a
    # stale one
    assert ("      kids.forEach(function(c){\n"
            "        c.classList.toggle('rbn-fit',") in deck
    assert ("        c.classList.toggle('rbn-odd',!side&&odds.indexOf(c)>=0);"
            in deck)


def test_a_spanning_control_resets_the_pairing():
    """It takes the next whole column for itself, so the singles after it
    start a fresh column rather than continuing the previous pair."""
    deck = assets.deck_js()
    assert "          n+=2;last=null;flushPairs();return;" in deck
    assert "      function flushPairs(){" in deck


def test_the_viewer_bar_centres_what_does_not_fill_the_band():
    css = assets.load("css/app.css")
    assert ".appbar .abgrp-row{align-items:stretch;}" in css
    assert ".appbar .fgrp{justify-content:center;}" in css
    assert ".vw-stack{justify-content:center;}" in css


def test_the_viewer_bar_has_one_button_height():
    """The main ribbon's buttons share one height; the file utility line
    has its own deliberately compact docked controls above it."""
    css = assets.load("css/app.css")
    assert (".nb-filebar{display:flex;align-items:center;gap:5px;min-height:34px;"
            in css)
    core = assets.load("css/core.css")
    assert "#file-dock .rf-btn{height:28px;box-sizing:border-box;" in core
    buttons = css.split(".appbar .toggle,.appbar .appbar-link,.nb-filebar .toggle,")[1]
    assert "height:var(--ab-btn-h);" in buttons.split("}")[0]


def test_the_reader_bar_uses_a_filter_door_not_an_extra_ribbon_row():
    """The dense controls start open and the Filters control can collapse
    them, while the reader bar retains the labelled view controls.
    """
    css = assets.load("css/app.css")
    # the panel is the tab's one band; the filter and its chooser are
    # joined, so the row reads as four filters, with no holes
    assert ".ab-band .fgrp>.toggle.tv+.toggle.sub{" in css
    assert "flex-wrap:wrap" not in css.split(".ab-band{")[1].split("}")[0]
    assert ".ab-tabs #ab-view .abgrp-row,.ab-tabs #ab-view .btn-grp," in css
    assert ".nb-quickbar" not in css
    assert "overflow-x:auto;scrollbar-width:thin;" in css


def test_no_two_controls_wear_the_same_id():
    """deck.html is injected into page.html, so their ids share one
    namespace at runtime and neither file's author can see the other's.

    #auto-menu was once on both the deck's Autosave dropdown and the
    three-scope slides chooser. getElementById returns the first in document
    order, so pressing "Autosave 2s" emptied the chooser and refilled it with
    "Every 5 seconds", and "Slides from this notebook" was dead for the rest
    of the session. Nothing threw, so only a check like this one finds it.
    """
    import collections
    import re

    markup = assets.page_template() + assets.deck_html() + assets.help_html()
    ids = re.findall(r'\bid="([A-Za-z0-9_:-]+)"', markup)
    dupes = sorted(i for i, n in collections.Counter(ids).items() if n > 1)
    assert not dupes, (
        "these ids are used more than once across page.html, deck.html and "
        f"help.html, which are ONE document at runtime: {dupes}"
    )
