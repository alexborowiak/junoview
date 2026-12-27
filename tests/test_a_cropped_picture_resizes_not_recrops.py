"""How a picture resizes, cropped or not.

A corner keeps its current shape while Lock aspect ratio is on (a picture
starts with it on, a shape with it off). A side handle changes one axis,
unless the lock was switched on. Shift is the momentary opposite.
"""

from __future__ import annotations


def test_a_corner_or_the_switch_holds_a_pictures_shape(out):
    rs = out.split("  function startResize(layer,s,idx,ev0,corner){")[1] \
        .split("\n  }\n")[0]
    assert "var baseRatio=(a.lockar||(atCorner&&arHeld(a)))?boxRatio:0;" in rs
    # not a box of words, whose shape is its words'
    assert "var atCorner=!axisX&&!axisY&&!autoTall(a)&&a.k!=='table';" \
        in rs
    # a picture stretches only when the drag was a free one, and went
    # somewhere
    end = rs.split("    function mu(){")[1]
    assert end.index("if(!movedAny){histAdoptIds();return;}") \
        < end.index("if(picFree&&wentFree) a.stretch=1;")
    assert "figRatio" not in rs and "cropHold" not in rs


def test_its_handles_say_so(out):
    assert "'Drag to resize the crop window'" not in out


def test_selected_handles_win_and_shape_colours_are_complete(out):
    assert ".deck.editing .an-item.sel{z-index:30!important;}" in out
    assert 'id="fmt-noborder" data-c="none"' in out
    assert 'title="No fill (transparent)"' in out
    assert 'data-c="#46a892" hidden' in out
    assert 'data-c="#16202b" hidden' in out
    assert "if(c==='none') return 'transparent';" in out


def test_a_new_shape_is_a_solid_theme_shape(out):
    assert "color:newIcon?undefined:'@accent'" in out
    # a bracket or an arc counts as a line, like an icon
    assert "fill:(newIcon||newLine)?undefined:1," in out
    assert "fillc:(newIcon||newLine)?undefined:'@accent'," in out
