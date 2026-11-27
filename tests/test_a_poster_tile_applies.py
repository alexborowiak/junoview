"""A poster has slides, so a poster tile chooses the next New slide like any
other, and the Design menu's tiles change this slide.
"""

from __future__ import annotations


def test_every_strip_tile_chooses(out):
    assert ("          if(sel==='#layout-strip'){\n"
            "            lsSet(newLayKey(),layout.id);\n"
            "            syncNewSlideMarks();\n"
            "            return;\n"
            "          }") in out
    assert "if(sel==='#layout-strip'&&!layout.poster){" not in out
    # a poster page's choice is its own, or it would turn up on a 16:9 slide
    assert ("    return 'jv-deck-newlay:'+(pageOf().poster?'poster:':'')"
            "+SCOPE;") in out
    # ...and its default is a poster layout, shaped like the page
    assert "    return pg.aw>pg.ah?'poster-land3':'poster-3col';" in out
