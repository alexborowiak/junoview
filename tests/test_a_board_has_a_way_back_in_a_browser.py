# ruff: noqa: F811
"""A starboard moved to where nothing is has a button back, in Chromium.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from workspace_browser_helpers import (  # noqa: F401
    app,
    board,
    browser,
    press,
    show,
    talk,
)

LOST = ("() => {const b=document.querySelector('#sb-lost');"
        "return !!(b&&b.getClientRects().length);}")
SEEN = """() => {
  const v=document.querySelector('.deck-stage').getBoundingClientRect();
  return [...document.querySelectorAll('.annot-layer .an-item')].filter(e=>{
    const r=e.getBoundingClientRect();
    return r.right>v.left&&r.left<v.right&&r.bottom>v.top&&r.top<v.bottom;
  }).length;}"""


def _away(pg):
    pg.mouse.move(700, 500)
    for _ in range(12):
        pg.mouse.wheel(600, 900)
        pg.wait_for_timeout(16)


def test_the_way_back_is_there_while_nothing_is_in_view(app):
    pg = app([board("Ideas"), talk("Talk")])
    show(pg, "Ideas")
    assert pg.evaluate(SEEN) and not pg.evaluate(LOST)
    _away(pg)
    pg.wait_for_timeout(600)
    assert not pg.evaluate(SEEN)
    assert pg.evaluate(LOST), "nothing says where the board has gone"
    press(pg, "#sb-lost")
    pg.wait_for_timeout(900)
    assert pg.evaluate(SEEN) and not pg.evaluate(LOST)
    # it is the board's: another file opened from there has none
    _away(pg)
    pg.wait_for_timeout(600)
    assert pg.evaluate(LOST)
    show(pg, "Talk")
    assert not pg.evaluate(LOST)
