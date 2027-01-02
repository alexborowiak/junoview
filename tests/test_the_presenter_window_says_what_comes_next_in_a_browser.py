"""The presenter window, at the end of what is played and as its bar grows.

* Next is the first slide at the end of a show that goes round, and the name
  of the file that follows in a project's show; only at the end of the show
  does it say so;
* both slides fit their boxes, also when the bar above them takes a second
  row, and End show is in the corner.

Opt-in like every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium, need_browser

NEXT = """()=>['jvp-nextlab','jvp-next'].map(
  i=>document.getElementById(i).innerText.trim())"""
# how far each of the two slides goes past its box
PAST = """()=>['jvp-now','jvp-next'].map(i=>{
  const b=document.getElementById(i),q=b.getBoundingClientRect(),
    r=b.querySelector('.slide').getBoundingClientRect();
  return Math.round(Math.max(q.top-r.top,r.bottom-q.bottom,
    q.left-r.left,r.right-q.right));})"""
CORNER = """()=>{const r=document.getElementById('jvp-end')
  .getBoundingClientRect();return Math.round(innerWidth-r.right);}"""


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _slide(words, **more):
    return {"layout": "blank", "sid": words[:3], **more, "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": words}]}


def _presenter(pg):
    with pg.context.expect_page() as pi:
        pg.keyboard.press("n")
    w = pi.value
    w.wait_for_timeout(700)
    return w


def _on(w, n=1):
    for _ in range(n):
        w.keyboard.press("ArrowRight")
        w.wait_for_timeout(500)
    return w.evaluate(NEXT)


def test_next_of_a_show_that_goes_round_is_its_first_slide(
        browser, tmp_path):
    talk = {"name": "talk", "auto": {"on": 1, "s": 300},
            "slides": [_slide("First"), _slide("Second")]}
    with app(browser, tmp_path, [talk]) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(600)
        w = _presenter(pg)
        assert w.evaluate(NEXT) == ["Next slide", "Second"]
        assert _on(w) == ["Next slide", "First"]
        assert _on(w) == ["Next slide", "Second"]


def test_next_in_a_projects_show_is_its_next_file(browser, tmp_path):
    recs = [{"name": "Course", "kind": "binder", "slides": [],
             "members": [{"deck": "Week 1"}, {"deck": "Week 2"}]},
            {"name": "Week 1", "slides": [_slide("One")]},
            {"name": "Week 2", "slides": [_slide("Two")]}]
    with app(browser, tmp_path, recs, name="Course") as pg:
        pg.evaluate("document.getElementById('pr-fall').click()")
        pg.wait_for_timeout(700)
        w = _presenter(pg)
        assert w.evaluate(NEXT) == ["Next file", "Week 2"]
        assert _on(w) == ["Next slide", "End of the show"]


def test_the_slides_fit_under_a_bar_of_two_rows(browser, tmp_path):
    first = _slide("First")
    first["annots"][0]["anim"] = {"type": "appear", "order": 0}
    talk = {"name": "talk", "slides": [
        first, _slide("Maybe", opt=1), _slide("Last")]}
    rows = "Math.round(document.querySelector('.jvp-bar').offsetHeight/44)"
    with app(browser, tmp_path, [talk]) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(600)
        w = _presenter(pg)
        # the bar takes its second row as the window opens, and the third
        # as it is made narrow
        for width, many in ((1100, 2), (560, 3), (1100, 2)):
            if width != w.viewport_size["width"]:
                w.set_viewport_size({"width": width, "height": 720})
                w.wait_for_timeout(500)
            assert w.evaluate(rows) == many, width
            assert max(w.evaluate(PAST)) <= 1, width
            assert w.evaluate(CORNER) == 12, width
