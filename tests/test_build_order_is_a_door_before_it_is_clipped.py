"""Build order folds into a button before the ribbon clips it.

Whole slide and Build order never fold in the ordinary ladder and sit at the
right-hand end of the tab, so once every other group is a button and the row
still does not fit, they are what the clip takes. At 1280px with a text box
selected, Build order would begin past the ribbon's edge and the Animation
panel button could not be pressed at all.

So, as a last resort before the edge, Whole slide folds and then Build order.
Driven at 1280x800 with an animated text box selected: Whole slide is a
button, Build order ends at the ribbon's edge, and pressing Animation panel
opens the pane.
"""

from __future__ import annotations


def test_the_never_fold_groups_fold_before_the_edge(out):
    # the ladder is asked of states (ribbonFitClimb)
    fit = out.split("  function ribbonFitClimb(ctx){")[1].split("\n  }\n")[0]
    last = fit.index("return (g.classList.contains('rbn-nofold')")
    # after every ordinary group has had its turn...
    assert fit.index("while(!ctx.stale&&over(st)&&guard++<12){") < last
    # ...and before the give-back, which may open them again
    assert last < fit.index("byLeft(st.F.slice()).forEach(function(g){")
    # Build order is the last of them to go, and Paragraph after it: with a
    # note open at 520 px it stood past the edge
    assert (":x.classList.contains('rbn-order')?1:0;};") in fit
    assert "return x.classList.contains('rbn-paragrp')?2" in fit
