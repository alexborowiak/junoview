"""The editor's top bar gives the presentation's name its room.

Every button on the bar is flex:none and the two springs have a zero basis,
so the name was the one item the bar could shrink, and it shrank to "pres..."
before fitQat saw an overflow. Help and Support are also one button for one
errand.
"""

from __future__ import annotations

from junoview import assets


def test_the_name_never_gives_way_first(out):
    assert ("  padding:3px 9px;cursor:text;flex:none;max-width:34vw;"
            "white-space:nowrap;") in out


def test_global_deck_options_are_one_quiet_app_menu():
    """The App menu is a section of File, so the bar has one menu button
    fewer and the rows are the same words."""
    html = assets.deck_html()
    assert 'id="deck-appwrap"' not in html and "App &#9662;" not in html
    menu = html[html.index('id="dc-menu"'):html.index('id="mi-del"')]
    assert '<div class="dc-mhead">app</div>' in menu
    assert 'id="deck-scheme"' in menu
    assert 'id="deck-howto"' in menu
    assert '<a class="dc-mi" id="deck-support" target="_blank" rel="noopener"' in menu
    assert 'title="Support Junoview on Ko-fi">Support &#9829;</a>' in menu
    # Theme, Help and Support are not loose top-bar buttons
    assert '<a class="dbtn qat-btn" id="deck-support"' not in html


def test_the_menu_is_wired_and_how_to_use_still_opens_help(out):
    # a pick closes whichever File it was in, the reader's or the editor's:
    # the editor's through its overlay owner, the reader's in app.js, which
    # opens it before the editor has loaded
    # (tests/test_the_file_menu_opens_at_once.py)
    assert ("  if(fileMenu) $$('.dc-mi',fileMenu).forEach(function(b){\n"
            "    b.addEventListener('click',function(){overlayHide(fileMenu);"
            "});") in out
    assert ("      if(t&&t.closest&&t.closest('.dc-mi')) shut();\n"
            "    },true);") in out
    assert "  ['#help-btn','#deck-howto'].forEach(function(sel){" in out
    assert "a.dc-mi{display:block;text-decoration:none;}" in out


def test_the_bars_menus_paint_over_the_tab_strip(out):
    """Floated at z-index 240 inside the bar's own stacking context, which
    at an equal 131 lost to the later tab strip: the Help menu's first row
    sat under Auto-hide and Ribbon layouts."""
    assert ".deck-qat,.deck-top,.rbn-tabs{position:relative;z-index:131;}" in out
    assert ".deck-qat{z-index:132;}" in out
