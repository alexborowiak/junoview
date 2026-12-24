"""The title row's tabs read as tabs.

Open files must not run together at one weight with nothing marking where
one tab ends; notebooks do not run straight into the presentations; "Tabs
at side" does not read as a sixth tab; and at 1366 the strip does not
scroll tabs out of sight while the search box beside it keeps 192px.

Checked at 1280, 1366 and 1920 with two notebooks and three decks open: a
notebook's name at 1366 went from 40px ("exam...") to 72px
("example_cli..."); the strip's overflow at 1366 from 34px to none; at 1920
nothing is cut and the strip is 79px shorter; the title row's fitter made
no class change in four seconds at any width.

These read the stylesheet, so they pin the decisions; the live check is
what showed they work.
"""

from __future__ import annotations

import junoview.assets as assets


def _block(css: str, head: str) -> str:
    i = css.index(head)
    return css[i:css.index("}", i)]


def test_a_hairline_between_two_unlit_tabs():
    css = assets.app_css()
    sep = _block(css, ".top-tabstrip .tab:not(.tab-sub)::before{")
    assert "position:absolute;" in sep and "width:1px;" in sep
    # (a plot trace's sub-tab already draws its own hook in ::before)
    assert ".top-tabstrip .tab{position:relative;" in css
    # gone beside the lit tab and the one under the pointer
    assert (".top-tabstrip .tab.current::before,.top-tabstrip .tab.current"
            "+.tab::before,\n.top-tabstrip .tab:hover::before,"
            ".top-tabstrip .tab:hover+.tab::before{\n  opacity:0;}") in css
    # ...but a notebook "current" behind Home or the editor is not lit
    assert ("body.slide-editing .top-tabstrip .tab.current:not(.top-pres-tab)"
            ":not(:hover)::before,") in css


def test_a_step_where_the_notebooks_end_and_the_presentations_begin():
    """Tabs go in any order, so the step is wherever the kind changes
    between two tabs on their own, either way round, and never inside a
    group, whose line under its tabs runs unbroken."""
    css = assets.app_css()
    nb_deck = (".top-tabstrip>.tab:not(.top-pres-tab):not(.tg-in)"
               "+.tab.top-pres-tab:not(.tg-in)")
    deck_nb = (".top-tabstrip>.tab.top-pres-tab:not(.tg-in)"
               "+.tab:not(.top-pres-tab):not(.tg-in)")
    assert nb_deck + ",\n" + deck_nb + "\n  {margin-left:8px;}" in css
    step = _block(css, nb_deck + "::before,\n" + deck_nb + "::before\n  {")
    # in the step, and always drawn
    assert "left:-5px;" in step and "opacity:1;" in step
    # the order the renderers draw in: notebook tabs first, the decks
    # appended; also the order a tab never seen joins the row in
    js = assets.deck_js()
    assert ("    presentationTabNames(editing).forEach(function(nm){\n"
            "      top.appendChild(presItem(nm,savedNames,editing,true));});"
            ) in js


def test_an_unlit_tab_is_as_wide_as_a_lit_one():
    css = assets.app_css()
    i = css.index("@media (hover:hover){\n  .top-tabstrip .tab:not(.current)"
                  " .tab-b,")
    media = css[i:css.index("\n}\n", i)]
    rest = _block(media, ".tab-b{\n    --tab-chip:")
    # out of the flow and faint at rest on a chip of the row's own colour;
    # the name ends before it, by the room the X has on the lit tab
    # (a tab still current behind Home is not lit)
    assert "margin-right:24px;" in _block(
        media, ".top-tabstrip .tab:not(.current) .tab-t,\n"
        "  body.welcoming .top-tabstrip .tab.current .tab-t,")
    assert "position:absolute;" in rest
    assert "--tab-chip:var(--tab-row,var(--chrome-0,#0b141d));" in rest
    assert "background:var(--tab-chip);" in rest
    assert ".top-tabstrip .tab:not(.current) .tab-b>*," in media
    assert "opacity:.4;}" in media
    # the pointer or the keyboard brightens it, on the hovered tab's chip
    assert (".top-tabstrip .tab:not(.current):is(:hover,:focus-within) "
            ".tab-b,") in media
    assert "opacity:.75;}" in media
    # a touch screen keeps every X in its place: only hover moves one (the
    # X and its icon, both inside the hover rule)
    assert css.count(".top-tabstrip .tab:not(.current) .tab-b") == 2


def test_each_title_row_names_its_colour():
    assert "--tab-row:var(--chrome-1,#0d1a26);" in assets.app_css()
    assert ".deck-qat{--tab-on:var(--chrome-1);--tab-row:var(--chrome-0);}" \
        in assets.deck_css()


def test_tabs_at_side_is_a_button_not_a_tab():
    rule = _block(assets.app_css(), ".ot-files-at.jv-files-to{")
    assert "border:1px solid var(--chrome-line,#ffffff1f);" in rule


def test_the_search_gives_up_width_before_the_tabs():
    css = assets.deck_css()
    rule = _block(css, ".deck-qat .rbn-search{")
    # ...down to where "Search" is whole beside Find & replace
    assert "flex:0 100000 260px;min-width:192px;" in rule
    # the readout beside it shrinks at the same rate, so neither one
    # holds width while the strip scrolls a tab away
    assert ".deck-qat .deck-status{flex:0 4 34ch;" in css
