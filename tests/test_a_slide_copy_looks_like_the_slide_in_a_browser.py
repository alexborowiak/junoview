# ruff: noqa: F811
"""A copy of a slide in Presenter view looks like the slide.

In the show a notebook's figure has no box behind it, no edge and no title
bar, so the copy has none either.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_arrow_builds_in_a_browser import SHOW, _start, pg  # noqa: F401
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_presenter_clicks_and_tools_in_a_browser import open_presenter

# the notebook's frame in `root`: its ground, its edge, its title bar, and
# whether the figure is in it
FRAME = """(root)=>{const c=document.querySelector(root+' .an-cell'),
    s=getComputedStyle(c),h=c.querySelector('.an-cellhead');
  return [s.backgroundColor,s.borderTopWidth,
    !!(h&&h.getClientRects().length),!!c.querySelector('img')];}"""


def test_a_figure_has_no_box_behind_it_in_presenter_view(pg):
    w = open_presenter(pg)
    bare = ["rgba(0, 0, 0, 0)", "0px", False, True]
    # outside the show the figure's slide is the next one
    assert w.evaluate(FRAME, "#jvp-next") == bare
    _start(pg)
    w.wait_for_timeout(600)
    assert pg.evaluate(FRAME, SHOW) == bare
    assert w.evaluate(FRAME, "#jvp-now") == bare
    w.close()
