"""Measuring the gestures: selecting must not cost a long frame.

The mousedown that selects carries the ribbon to a contextual tab. The
fit's outcome is kept per key and replayed (checked against the recorded
result, falling back to the climb), so fitEditRibbon does not re-run the
climb on every tab move. The strip's floor is kept per ribbon state and a
new state is measured after the gesture, never while a button is down.
"""

from __future__ import annotations


def test_the_fit_is_replayed_per_state(out):
    # what each state of the row needs is remembered per input
    # (ribbonFitFamily) and a state seen before is decided from it, at any
    # width, not re-measured
    run = out.split("  function ribbonFitRun(bar,fresh){")[1] \
        .split("\n  }\n")[0]
    assert "ctx.fam=ribbonFitFamily(inp.key);" in run
    assert ("var sig=ribbonStateSig(st,ctx),m=ctx.fam.m.get(sig),r=null;\n"
            "        var d=m?ribbonFitDecide(m,W,ctx.fam):null;") in run
    # nothing that goes in has changed and the row is as it was left
    assert "if(bar._fitKey===key&&ribbonFitIntact(bar,inp)){" in run
    # a row decided from memory is checked after the frame, and a memory
    # that does not reproduce the measured row is forgotten and refitted
    assert "check:ctx.guessed>0});" in run
    ver = out.split("  function ribbonFitVerify(){")[1].split("\n  }\n")[0]
    assert "ribbonFitMemo.delete(v.input);" in ver
    assert "bar._fitKey=null;ribbonFitLast=null;\n    fitEditRibbon();" in ver


def test_the_strip_floor_waits_for_the_gesture(out):
    """The ribbon no longer shares a row with the strip, so a selection has
    no strip floor or measurement to wait for."""
    assert "function fitFilmLater(){" not in out
    assert "filmPtrDown" not in out
    # selecting re-judges the ribbon's density and nothing else
    sel = out.split("    /* Groups appearing or leaving change the width the row needs,"
                    " so the")[1] \
        .split("\n  }\n")[0]
    assert "fitFilmMax" not in sel.split("*/", 1)[1]
    assert "    fitEditRibbon();" in sel
