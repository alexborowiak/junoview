"""The editor's way out, through the shared application rail.

The presentation has no Close button, and no separate Home button: the
Junoview logo is the one Home control. Present mode keeps an explicit exit
because the application chrome is absent there.

The rail is live beside the editor, so its logo remains the one Home control
and its open-file / presentation lists remain the one sidebar. The audience
view keeps its small exit and open-items drawer because the editor's
navigation rail would distract from a live talk.
"""

from __future__ import annotations

from junoview import assets


def test_editor_has_no_second_home_or_open_items_control():
    html = assets.deck_html()
    assert 'id="qat-home"' not in html
    assert 'id="qat-open"' not in html
    assert 'id="qat-close"' not in html
    assert 'class="rbn-stack qat-way"' not in html


def test_editor_uses_the_live_logo_rail(out):
    assert 'id="presrail-home"' in assets.page_template()
    assert "    return [$('#deck-pres-open')].filter(Boolean);" in out
    # after the rail, and after the Files pane where that is open and the
    # window gives it room; --deck-left is the rail's width otherwise
    assert ".deck.editing{left:var(--deck-left,var(--presrail-w));top:0;}" \
        in out
    assert "body{--deck-left:var(--presrail-w);}" in out
    # the open tabs (Home first) are in the editor's own top bar, moved
    # there by app.js, rather than the reader's header held up over the
    # editor, so the editor starts at the very top
    assert "body.slide-editing:has(#open-tabs-row" not in out
    assert "?$('#deck-qat .qat-tabs-at'):$('#nb-filebar .nb-file-spacer');" in out
    assert "deckIsolate(full,editing);" in out
    assert "if(appNavLive&&(sel==='#apptop'||sel==='#presrail'" in out
    # (not for the deck's own re-read of a notebook under it: Update
    # figures leaves the editor up -- tests/test_deck_doors.py)
    assert ("if(document.body.classList.contains('slide-editing')"
            "&&APP.deckClose\n       &&!reloadUnderDeck)") in out


def test_escape_with_nothing_to_let_go_of_stays_in_the_editor(out):
    # the last Esc step does not go out to the builder: on a presentation's
    # own tab that would show empty notebook filters and a squeezed strip
    assert "      else if(mode==='edit'){setUIMode('create');}" not in out
    assert "      else if(mode==='edit'){}\n      else closeDeck();" in out


def test_the_pick_bars_primary_button_is_wired(out):
    """#pick-done was shown by syncPickbar and referenced nowhere else in
    the JS tree: the one blue button in the flip-book flow did nothing."""
    assert "  var pickDone=$('#pick-done');" in out
    assert "  if(pickDone) pickDone.addEventListener('click',function(){" in out


def test_present_mode_still_has_an_exit(out):
    assert 'id="deck-exit"' in assets.deck_html()
    # guarded, like #pick-done above: an unguarded lookup at the IIFE's own
    # level is refused by test_js_contract.py
    assert "  var exitBtn=$('#deck-exit');" in out
    assert "  if(exitBtn) exitBtn.addEventListener('click',function(){" in out
