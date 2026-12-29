"""The browser's Back button returns to the previous view.

A new view (Home, a notebook, a presentation) is a history entry, so Back
from a presentation does not leave the site. A move between the slides of one
presentation still replaces the entry, so the back stack does not flood.
"""

from __future__ import annotations


def test_a_new_view_pushes_and_a_slide_move_replaces(out):
    assert "  function viewOf(h){return String(h||'').replace(/\\/s\\d+$/i,'');}" in out
    assert ("    var view=viewOf(h),push=!applyingRoute&&lastView!==null"
            "&&view!==lastView;") in out
    assert ("    try{ if(push&&history.pushState) "
            "history.pushState(null,'',url);") in out
    assert ("         else if(history.replaceState) "
            "history.replaceState(null,'',url);") in out


def test_home_over_open_notebooks_is_a_view_of_its_own(out):
    assert "    if(atHome&&APP.order.length){setHash('#/home');return;}" in out
    assert "    if(parts[0]==='home'){" in out
    assert ("    updateHash();   /* Home is a view, "
            "so Back can come back to it */") in out
    # the initial route accepts it too
    assert "parts[0]==='pres'||parts[0]==='home'\n" in out


def test_back_to_the_first_entry_closes_what_opened_since(out):
    start = out.index("  function applyHash(hash){")
    # (a guide's address, a link to a file online, and a deck or Home typed
    # in before the editor has loaded, come first: app.js jvDeck)
    body = out[start:start + 2800]
    assert "    if(!parts.length){" in body
    assert "      if(open&&APP.deckClose) APP.deckClose();" in body
    assert "      if(atHome&&APP.order.length) goHome(false);" in body


def test_applying_a_history_entry_never_pushes_another(out):
    assert "    lastView=viewOf(location.hash||'#/');" in out
    assert ("    applyingRoute=true;\n"
            "    try{applyHash(location.hash);}finally{applyingRoute=false;}") in out
