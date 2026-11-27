"""The ribbon following a selection cannot cancel a gesture.

Every canvas gesture (a resize handle, a rotate grip, an arrow's end) selects
first (selectAnnot, which calls showFmt) and starts its drag second. If
showFmt throws, the throw ends the gesture before startResize runs and the
box shows its handles but will not move. This happened when timingState's
early answer lacked a key, which affected only text boxes with no animation.

showFmt's many syncs are guarded at the gesture's entry: a fault is reported
in the console and the drag goes ahead. Driven with that fault put back into
a scratch build: the box still selects and resizes 519 -> 269 -> 389px,
re-wrapping its words, with the error logged.
"""

from __future__ import annotations


def test_select_survives_a_throw_in_show_fmt(out):
    sel = out.split("  function selectAnnot(layer,idx,additive){")[1] \
        .split("\n  }\n")[0]
    assert "    try{showFmt();}" in sel
    assert "console.error('Junoview: the ribbon could not follow the selection'," \
        in sel
    # the objects pane and the arrow handles still follow after it
    assert sel.index("try{showFmt();}") < sel.index("renderSelPane();")


def test_a_handle_still_selects_then_drags(out):
    assert ("          selectAnnot(layer,idxR);\n"
            "          startResize(layer,s,idxR,ev,t.dataset.corner);") in out
