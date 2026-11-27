"""A motion plays in the editor as well as the show.

Wobble, Float and Pulse play in the editor too; only the selected item stays
still so it can be grabbed. An item with both an entrance and a motion gets
both: the entrance first, then the motion from where it ends.
"""

from __future__ import annotations


def test_the_editor_moves_too_but_not_the_selected_item(out):
    assert "    if(s.annots&&s.annots.some(function(a){" in out
    assert "          el.classList.add('an-move-'+ma.motion);" in out
    # !important, since an inline `animation` would otherwise beat it, and
    # :not(.an-mo-preview), so previewing a movement on the selected item
    # still plays it
    assert ('body.slide-editing .an-item.sel[class*="an-move-"]'
            ':not(.an-mo-preview){\n  animation:none!important;}') in out
    # the explicit Preview keeps each selected object's own motion
    assert "      var fx=v||(a2&&a2.motion);if(!fx) return;" in out
    assert "      el.classList.add('an-move-'+fx,'an-mo-preview');" in out


def test_an_entrance_and_a_motion_both_play(out):
    """motionPaint writes both layers into the element's own `animation`,
    because two classes cannot compose one `animation` property: the entrance
    first and the movement delayed to where it ends."""
    fn = out.split("  function motionPaint(el,a){")[1].split("\n  }")[0]
    assert "      if(!el.classList.contains('an-anim-'+t)) return;" in fn
    assert "      inL=e[0]+' '+e[1]+'s '+e[2];" in fn
    assert "      +(o.ease||b[3])+' '+(inSec+o.dl).toFixed(2)+'s '" in fn
    assert "    el.style.animation=(inL?(inL+','):'')+layer;" in fn
    for e in ("fade", "rise", "zoom", "slide", "turn"):
        for m in ("wobble", "bob", "pulse"):
            assert f".an-anim-{e}.an-move-{m}{{animation:" not in out, (e, m)
