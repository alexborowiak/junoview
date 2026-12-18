"""The right-click menu's More rows stay on the screen.

floatAt clamps the canvas menu to the window when it opens, measured
folded. The rows behind "More" would then grow it past the bottom edge,
where nothing could be clicked or scrolled to, so the fold re-clamps after
it opens and scrolls its own first rows into view.
"""

from __future__ import annotations


def test_opening_the_fold_refits_the_menu(out):
    # cmFold folds the rows; cmMoreRow makes the More row that opens them
    assert "    cmMoreRow(m,more,(fold?" in out.split(
        "function cmFold(m,keep,fold){")[1].split("\n  }")[0]
    body = out.split("function cmMoreRow(m,more,what){")[1].split("\n  }")[0]
    assert ("      more.hidden=!more.hidden;\n"
            "      t2.setAttribute('aria-expanded',(!more.hidden).toString());\n"
            "      cmRefit(m,more.hidden?null:t2);") in body


def test_the_refit_pulls_the_menu_up_and_scrolls_to_the_fold(out):
    fn = out.split("function cmRefit(m,at){")[1].split("\n  }")[0]
    # through menuFitUp, which floatAt shares
    assert "    menuFitUp(m);\n" in fn
    up = out.split("function menuFitUp(m){")[1].split("\n  }")[0]
    assert ("    m.style.top=Math.max(8,Math.min(top,vh-8-m.offsetHeight))"
            "+'px';") in up
    assert "    if(at) m.scrollTop=Math.max(0,at.offsetTop-6);" in fn
    # the menu keeps its own scroll, so a fold taller than the window is
    # still reachable once the menu is pulled up
    assert ("  max-width:min(340px,92vw);max-height:72vh;\n"
            "  overflow-y:auto;overflow-x:hidden;}") in out
