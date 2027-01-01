# ruff: noqa: F811
"""Zooming by the wheel, and going from slide to slide, in Chromium.

While the wheel turns the page that is drawn is scaled, and not drawn again:
its objects are the same elements from the first step to the last. When it
stops the page is drawn once at the new size, with the point under the
pointer where it was. A change of slide draws the next one over the last,
with no empty frame between them.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from workspace_browser_helpers import (  # noqa: F401
    app,
    browser,
    logbook,
    scroll,
    show,
    talk,
)

# which object is the first one drawn (marked when first asked), how the
# layer is carried, how large its words are and where its second object is
STATE = """() => {
  const l=document.querySelector('#deck-stage .annot-layer'),
    it=l.querySelectorAll('.an-item')[1],r=it.getBoundingClientRect();
  l.__same=l.__same||Math.random();
  return {same:l.querySelector('.an-item').__mk===1,
    carried:/scale/.test(l.style.transform||''),
    w:l.getBoundingClientRect().width,x:r.x,y:r.y,rw:r.width};}"""
MARK = ("() => {document.querySelector('#deck-stage .annot-layer .an-item')"
        ".__mk=1;}")


def _wheel(pg, n, dy=-120, at=(760, 430)):
    pg.mouse.move(*at)
    pg.keyboard.down("Control")
    for _ in range(n):
        pg.mouse.wheel(0, dy)
        pg.wait_for_timeout(30)


@pytest.mark.parametrize("scroll", [False, True])
def test_a_zoom_scales_what_is_drawn_and_draws_it_once(app, scroll):
    pg = app([talk("Talk")])
    show(pg, "Talk")
    if scroll:
        pg.evaluate("document.querySelector('#vw-scroll').click()")
        pg.wait_for_timeout(900)
    pg.evaluate(MARK)
    was = pg.evaluate(STATE)
    _wheel(pg, 4)
    moving = pg.evaluate(STATE)
    pg.keyboard.up("Control")
    pg.wait_for_timeout(700)
    now = pg.evaluate(STATE)
    assert moving["same"], "the slide was drawn again while it was zoomed"
    assert moving["carried"] and not now["carried"], (moving, now)
    k = now["w"] / was["w"]
    assert k > 1.15, now
    assert now["rw"] == pytest.approx(was["rw"] * k, abs=1.5)
    # the point under the pointer is the same point of the object
    fx = (760 - was["x"]) / was["rw"]
    assert now["x"] + fx * now["rw"] == pytest.approx(760, abs=3)


def test_a_logbook_is_zoomed_about_the_words_under_the_pointer(app):
    pg = app([logbook("Diary")])
    show(pg, "Diary", ".lb-tx")
    assert scroll(pg, "#deck-stage", 900) > 800
    under = """() => {const r=document.caretRangeFromPoint(700,430),
      p=r.startContainer.parentElement.closest('p');
      return [p.textContent.slice(0,9),p.getBoundingClientRect().width];}"""
    was = pg.evaluate(under)
    _wheel(pg, 3, at=(700, 430))
    pg.keyboard.up("Control")
    pg.wait_for_timeout(900)
    now = pg.evaluate(under)
    assert now[0] == was[0], (was, now)
    assert now[1] > was[1] * 1.1


WATCH = """() => {window.__op=[];const t0=performance.now();(function f(){
  const s=document.querySelector('#deck-stage .slide');
  __op.push(s?+getComputedStyle(s).opacity:-1);
  if(performance.now()-t0<450) requestAnimationFrame(f);})();}"""


def test_the_next_slide_comes_up_without_a_blink(app):
    """(A show fades in as it begins; each slide after it does not.)"""
    pg = app([talk("Talk")])
    show(pg, "Talk")
    low = {}
    for name, key in (("next slide", "PageDown"), ("the show", "F5"),
                      ("next in the show", "ArrowRight"),
                      ("the editor again", "Escape")):
        pg.evaluate(WATCH)
        pg.keyboard.press(key)
        pg.wait_for_timeout(800)
        low[name] = min(pg.evaluate("__op"))
    assert low.pop("the show") < .99, "nothing was measured"
    assert all(v >= .99 for v in low.values()), low
