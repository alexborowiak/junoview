"""Search the commands (Alt+Q).

The index is the ribbon read live: every worded control in the editing
tools, folded buttons and the shelf included, plus the File menu, the
Present menu and the top bar, less anything the selection has hidden or
disabled. Running a hit switches to its tab, opens a folded group, presses
the real control and outlines it for a moment. PowerPoint's names find ours
through a short alias list.

Driven: Alt+Q with the title selected focused the box; "format painter"
listed Copy look (Home > Clipboard); "page numbers" + Enter switched to
Design and turned numbers on; "fade" + Enter opened the Entrance shelf and
gave the title Fade.
"""

from __future__ import annotations

from junoview import assets


def test_the_field_is_in_the_strip_markup():
    """The field sits in the middle of the title row, between the two
    springs in the markup, with its list floating free of any row."""
    html = assets.deck_html()
    qat = html.split('<div class="deck-qat" id="deck-qat"')[1] \
        .split('<div class="rbn-tabs" id="rbn-tabs"')[0]
    assert 'id="rbn-search-in"' in qat
    # the key is in the tooltip, not the words
    assert 'placeholder="Search"' in qat
    assert 'title="Search the commands, or the slides\' words (Alt+Q)"' in qat
    # ...and Advanced, Find & replace in the slides with what is typed
    assert 'id="rbn-search-adv"' in qat
    assert (qat.index('id="qat-name"') < qat.index('id="rbn-search"')
            < qat.index('id="deck-status"'))
    assert 'id="rbn-search"' not in html.split(
        '<div class="rbn-tabs" id="rbn-tabs"')[1].split(
        '<div class="edit-tools ribbon"')[0]
    assert "58-command-search" in assets.DECK_PARTS


def test_the_index_is_the_ribbon_read_live(out):
    idx = out.split("  function cmdIndex(){")[1].split("\n  }\n")[0]
    assert "$$('button',bar).concat($$('#rbn-shelf button'))" in idx
    assert "$$('#dc-menu .dc-mi')" in idx
    assert "$$('#play-menu .dc-mi')" in idx
    live = out.split("  function cmdLive(b){")[1].split("\n  }\n")[0]
    assert "if(b.hidden||b.disabled) return false;" in live
    assert "a.classList.contains('rbn-grp')" in live
    assert "'hm-copylook':'format painter copy formatting'," in out


def test_running_shows_where_it_lives(out):
    run = out.split("  function cmdRun(c){")[1].split("\n  }\n")[0]
    assert "if(c.tab&&typeof setTab==='function') setTab(c.tab);" in run
    assert "var door=g.querySelector('.rbn-foldbtn');" in run
    assert "b.classList.add('cmd-found');" in run
    assert "e.altKey&&!e.ctrlKey&&!e.metaKey&&(e.key==='q'" in out
    assert "    cmdSearchBoot();" in out
