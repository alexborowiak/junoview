"""A ribbon tile that wears its choice under its word shows the choice
whole. New slide says which layout it will make ("Panel + text"); on the
tightest ribbon the three lines did not fit and the choice lost the lower
half of its letters.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LINES = """() => {const b=document.getElementById('hm-newslide'),
  r=b.getBoundingClientRect(),v=b.querySelector('.rbn-foldval'),
  q=v.getBoundingClientRect();
  return {words:v.textContent,tile:r.height,line:q.height,
    lineHeight:parseFloat(getComputedStyle(v).lineHeight),
    below:r.bottom-q.bottom,above:q.top-r.top,
    kids:[...b.children].map(c=>{const k=c.getBoundingClientRect();
      return [k.top-r.top,k.bottom-r.top];})};}"""


def test_new_slide_says_its_layout_whole_at_every_width(page):
    pg, _ctx, errors = page
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    time.sleep(0.4)
    pg.keyboard.press("Enter")
    time.sleep(2.0)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    for width in (1320, 1100, 1600):
        pg.set_viewport_size({"width": width, "height": 860})
        time.sleep(0.8)
        if pg.evaluate("!document.getElementById('hm-newslide')"
                       ".getClientRects().length"):
            continue        # its group is folded at this width
        got = pg.evaluate(LINES)
        assert got["words"] == "Panel + text"
        # the line is as tall as its words need, and inside the tile
        assert got["line"] >= got["lineHeight"] - 0.5, (width, got)
        assert got["below"] >= 1 and got["above"] >= 1, (width, got)
        # ...and no line of the tile lies over the next
        tops = got["kids"]
        assert all(a[1] <= b[0] + 0.5 for a, b in zip(tops, tops[1:],
                                                      strict=False)), got
    assert not errors, errors
