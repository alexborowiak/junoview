"""A playing canvas has speaker notes and full screen, in Chromium.

A box's Speaker notes (its bar) are kept on it. While the canvas plays,
Notes shows the notes of the box that came in last, and Full screen fills the
display until Stop.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import test_collection_canvas_in_a_browser as _cv
from test_canvas_play_in_a_browser import _canvas, _order

browser = _cv.browser
app = _cv.app
_COL, _click = _cv._COL, _cv._click

SAY = """s=>{const b=document.querySelector(s+' .col-saybox');
  return b?b.innerText:null}"""


def test_notes_follow_the_play_and_full_screen_ends_with_it(app):
    ctx, pg, errs, nm = _canvas(app)
    order = _order(pg)
    first = order[0]
    # the first box's Speaker notes, written from its bar
    pg.evaluate("id=>document.querySelector('#card-col-'+id+' .col-say')"
                ".click()", first)
    pg.wait_for_selector("#ask-area", state="visible")
    pg.fill("#ask-area", "Open with the headline number.")
    pg.click("#ask-ok")
    pg.wait_for_timeout(300)
    got = pg.evaluate("""id=>{const sh=SemApp.shells[SemApp.active];
      const it=sh._cv.model.items.find(i=>i.id===id);
      return [it.say,document.querySelector('#card-col-'+id+' .col-say')
        .getAttribute('aria-pressed')]}""", first)
    assert got == ["Open with the headline number.", "true"], got
    # play, with the notes up
    _click(pg, "^Play$")
    pg.wait_for_timeout(700)
    assert pg.evaluate(SAY, _COL) is None        # off until asked for
    pg.click(".col-tools .col-pk-notes")
    pg.wait_for_timeout(200)
    said = pg.evaluate(SAY, _COL)
    assert "Open with the headline number." in said, said
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    assert "No speaker notes for this box." in pg.evaluate(SAY, _COL)
    # full screen, and Stop ends it with the notes
    pg.click(".col-tools .col-pk-full")
    pg.wait_for_timeout(600)
    assert pg.evaluate("!!document.fullscreenElement&&document."
                       "fullscreenElement.classList.contains('nbshell')")
    assert pg.get_attribute(".col-tools .col-pk-full", "aria-pressed") == "true"
    pg.click(".col-tools .col-pk-stop")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.fullscreenElement") is None
    assert pg.evaluate(SAY, _COL) is None
    # Notes is remembered for the next play
    _click(pg, "^Play$")
    pg.wait_for_timeout(700)
    assert "Open with the headline number." in pg.evaluate(SAY, _COL)
    pg.keyboard.press("Escape")
    ctx.close()
    assert not errs, errs
