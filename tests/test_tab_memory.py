"""What the editor remembers, and what its words say.

Deselecting returns to the tab the selection took you from, New slide
remembers the last layout added, the default slide choice is the panel
layout, and the tooltips and menu rows say what happens.
"""

from __future__ import annotations


def test_deselecting_returns_to_the_tab_the_selection_took_you_from(out):
    """The selection carries you to Object; when it goes, the ribbon returns
    to the tab you left, if that tab still has anything on it."""
    assert "var tabBeforeSel='';" in out
    assert ("if(wantTab&&!ctxNow&&activeTab()!==tabCarriedTo) "
            "tabBeforeSel=activeTab();") in out
    assert "if(tabBeforeSel&&tabHasContent(tabBeforeSel)) to=tabBeforeSel;" in out
    # used once, then forgotten: a tab you changed to on purpose while
    # something was selected is where you stay
    i = out.index("if(tabBeforeSel&&tabHasContent(tabBeforeSel)) to=tabBeforeSel;")
    assert "tabBeforeSel='';" in out[i:i + 200]


def test_new_slide_takes_the_layout_you_last_chose(out):
    """Picking a layout remembers it per project; New slide applies it; a
    deck that never picked one starts with a title, a panel and text. Blank
    is one pick away. A poster page remembers its own and starts on a
    poster layout."""
    assert "  function newLayKey(){\n" in out
    assert "  function newLayDefault(){\n" in out
    assert "function layoutById(id){" in out
    # (unless a Home tile named one)
    # (a layout that no longer exists also falls back to the default)
    assert ("lay=lay||layoutById(/^arr:/.test(key)?newLayDefault():key)\n"
            "        ||layoutById(newLayDefault());") in out
    assert "      if(lay) applyLayout(ns,lay);" in out
    assert "          lsSet(newLayKey(),layout.id);\n          activePane" in out
    # the two layouts that carried a title without saying so, with a short
    # name for the strip tile, as the posters have
    assert ("{id:'cell-text',label:'Title + panel + text',"
            "short:'Panel + text',items:[") in out
    assert ("{id:'text-cell',label:'Title + text + panel',"
            "short:'Text + panel',items:[") in out
    # a new slide is still born empty; the layout is applied on top
    assert "return {layout:'blank',panes:[],annots:[]};" in out


def test_the_words_on_the_tabs_say_what_happens(out):
    """The tooltips and menu rows are checked against one test: would a
    first-time reader know what happens when they press it?"""
    # the Layouts menus use plain words (shortened so five groups fit a
    # laptop; the tooltips still say the whole thing)
    assert "Saved layouts" in out
    assert "Copy layout" in out
    assert "Arrangements</button>" not in out
    # The consistency check says what it looks for, and that it does not
    # alter a slide until a specific suggested fix is chosen. It is the
    # Style system's count table and its Check consistency button.
    assert ('title="Find text or figures that look like they should match\n'
            ' but have different formatting"') in out
    # said in the pane's "?"
    assert "Nothing changes until you press a card&rsquo;s button" in out
    assert "<span>Fix mismatched text</span></button>" not in out
    # masters, in one sentence, at their one entry point: Page furniture
    assert out.count("A background and a header or footer that many slides "
                     "share") == 1
    # the Source rows
    assert "Where it came from" in out
    assert "Keep this exact figure even when the notebook is re-run" in out
