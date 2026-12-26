"""Esc shuts what is open, and nothing more.

In the slide editor, Esc closes a dialog and a further Esc must not step
out to the builder. In the reader, Which plots, Which code, Which output
and Apply to's section list must all close on Esc.
"""

from __future__ import annotations

from junoview import assets


def test_a_bare_escape_in_the_editor_leaves_the_editor_as_it_is(out):
    ladder = out.split("      else if(spotEl){closeSpot();}")[1] \
        .split("      else closeDeck();")[0]
    # the rungs that let go of something are all still there...
    assert "        setTool('select');" in ladder
    assert "        setStoryAt(null);" in ladder
    # ending a show comes back to the editor, however it began...
    assert ("      else if(mode==='view')\n"
            "        setUIMode('edit');") in ladder
    # ...and the last rung stays put rather than opening the builder
    assert ladder.rstrip().endswith("else if(mode==='edit'){}")
    assert "setUIMode('create')" not in ladder.split(
        "else if(mode==='view')")[0]


def test_escape_shuts_the_readers_filter_menus():
    js = assets.load("js/app.js")
    menus = js.split("  var FILTER_MENU_BTN={")[1].split("},true);")[0]
    for m, b in (("#ck-filter-menu", "#ck-filter-btn"),
                 ("#pt-filter-menu", "#pt-filter-btn"),
                 ("#ot-filter-menu", "#ot-filter-btn"),
                 ("#sec-scope-menu", "#sec-scope-btn")):
        assert f"'{m}':'{b}'" in menus
    # in capture, so the key ends at the menu; focus goes back to its door
    # (the other keys walk the menu: menuKeyWalk)
    assert "    if(e.key!=='Escape'){" in menus
    assert "    e.preventDefault();e.stopPropagation();\n" \
        "    closeFilterMenus();" in menus
    assert "    if(b) try{b.focus({preventScroll:true});}catch(err){}" \
        in menus
    # every menu closeFilterMenus knows is one Esc shuts
    closer = js.split("  function closeFilterMenus(except){")[1] \
        .split("  }")[0]
    for m in ("#ck-filter-menu", "#pt-filter-menu", "#ot-filter-menu",
              "#sec-scope-menu"):
        assert m in closer
