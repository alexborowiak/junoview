"""An arrow over a picture can be clicked, and pointing previews.

Two faults concerned where an arrow is:

- its fat invisible grab path must not be drawn in an svg under every item,
  or a picture beneath an arrow takes every click on it;
- the fallback that picks an arrow near a click (arrowAt) must follow the
  curve, not the straight chord between the arrow's two ends, or a curved
  arrow is found where it is not drawn and missed where it is.

Driven on the example deck: with a curved arrow across a chart, deselected,
a click on the visible curve selects the arrow and a click on empty chart
along the chord selects the chart.

Preview: pointing at a Line window option (route, style, weight, ends) shows
it on the selection. Leaving, or closing the window, shows what is there. A
click keeps it, with one undo entry back to the state before you pointed.
"""

from __future__ import annotations

from junoview import assets


def test_the_grab_path_is_on_top_while_editing(out):
    assert "    (editing?svgTop:svg).appendChild(hit);" in out
    # redraws find it in either svg
    assert "$$('.an-arrow-line,.an-arrow-hit',layer).forEach(" in out
    # an edge handle stays above an arrow attached at that edge
    css = assets.deck_css()
    rs = css.split(".an-resize{position:absolute;")[1].split("}")[0]
    assert "z-index:6" in rs


def test_the_pick_follows_the_drawn_line_not_its_chord(out):
    at = out.split("  function arrowAt(layer,s,ev){")[1].split("\n  }\n")[0]
    assert "hp.isPointInStroke(new DOMPoint(px,py))" in at
    # the chord is only the fallback when the path cannot be asked
    assert at.index("isPointInStroke") < at.index("distToSeg(")


def test_pointing_at_a_drawn_option_previews_it(out):
    assert "    o.addEventListener('mouseenter',function(){" in out
    assert "      try{onPick();}finally{fmtPreview=false;}" in out
    assert ("    o.addEventListener('mouseleave',function(){pvEnd(false);});"
            in out)
    # the menu closing ends it too
    assert "        if(menu.hidden) pvEnd(false);});" in out
    assert "e.stopPropagation();pvEnd(true);onPick();" in out
    # and it is shown as a colour is: on the page, not in the file
    assert "    if(fmtPreview){pvShow(fn);return;}" in out
