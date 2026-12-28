# ruff: noqa: F811
"""A window's top does not move as its rows come and go, and a question
asked from a window opens in front of it.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

DECK = [{"layout": "blank", "sid": f"s{i}", "annots": [
    {"k": "text", "x": 8, "y": 8, "w": 50, "size": 3, "text": f"Slide {i}"},
    {"k": "image", "x": 60, "y": 50, "w": 20, "h": 35.56, "src": SQUARE}]}
    for i in range(6)]


def _box(pg, dlg):
    """[top, height, foot] of a window, in whole pixels."""
    return pg.evaluate("""s=>{const r=document.querySelector(s+' .aa-box')
      .getBoundingClientRect();
      return [r.top,r.height,r.bottom].map(Math.round)}""", dlg)


def _press(pg, sel):
    pg.evaluate("s=>document.querySelector(s).click()", sel)
    pg.wait_for_timeout(350)


@pytest.fixture
def pg(open_deck):
    page = open_deck(DECK)
    page.set_viewport_size({"width": 1316, "height": 900})
    page.wait_for_timeout(300)
    return page


def test_split_keeps_its_top_as_its_list_grows(pg):
    _press(pg, "#pz-split")
    was = _box(pg, "#spl-dlg")
    for n in ("1", "2", "50"):
        pg.fill("#spl-slides", n)
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(300)
        now = _box(pg, "#spl-dlg")
        assert now[0] == was[0], (n, was, now)
    # one slide each is six rows more than the whole in one
    pg.fill("#spl-slides", "1")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    assert _box(pg, "#spl-dlg")[1] > was[1] + 60


def test_a_window_that_grows_past_the_page_keeps_its_foot_on_screen(pg):
    pg.set_viewport_size({"width": 1316, "height": 560})
    pg.wait_for_timeout(300)
    _press(pg, "#pz-split")
    was = _box(pg, "#spl-dlg")
    pg.fill("#spl-slides", "1")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    now = _box(pg, "#spl-dlg")
    assert now[1] > was[1] and now[0] < was[0] and now[2] <= 560, (was, now)


def test_opened_again_it_is_in_the_middle_again(pg):
    _press(pg, "#pz-split")
    was = _box(pg, "#spl-dlg")
    pg.fill("#spl-slides", "1")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    pg.click("#spl-cancel")
    pg.wait_for_timeout(300)
    _press(pg, "#pz-split")
    top, tall, foot = _box(pg, "#spl-dlg")
    assert abs((top + foot) / 2 - 450) <= 1, (was, top, foot)


def test_a_reference_is_asked_for_once(pg):
    """One field takes a DOI, at the top; the row further down is for the
    form when that one is not there."""
    pg.set_viewport_size({"width": 1316, "height": 1000})
    pg.evaluate("SemDeckCite.pane(true)")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>b"
                ".offsetHeight&&b.textContent.trim()==='Add reference')"
                ".click()")
    pg.wait_for_selector("#src-dlg:not([hidden])")
    seen = pg.evaluate("""()=>[...document.querySelectorAll('#src-dlg input')]
      .filter(e=>e.offsetHeight&&/doi/i.test(e.id+e.placeholder
        +((e.labels||[])[0]||{textContent:''}).textContent)).length""")
    assert seen == 1
    was = _box(pg, "#src-dlg")
    tops = pg.evaluate("""async()=>{const out=[];
      for(const b of document.querySelectorAll('#src-types button')){
        b.click();await new Promise(r=>setTimeout(r,120));
        out.push(Math.round(document.querySelector('#src-dlg .aa-box')
          .getBoundingClientRect().top));}
      return out}""")
    assert tops and set(tops) == {was[0]}, (was, tops)


def test_a_question_from_saved_layouts_is_in_front_of_it(pg):
    _click(pg, 0)
    pg.evaluate("SemDeckArrange()")
    pg.wait_for_selector("#ar-dlg:not([hidden])")
    pg.evaluate("[...document.querySelectorAll('#ar-dlg button')].find(b=>b"
                ".offsetHeight&&/^Save this/.test(b.textContent.trim()))"
                ".click()")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.wait_for_timeout(200)
    assert pg.evaluate("""()=>{const r=document.getElementById('ask-ok')
      .getBoundingClientRect();return document.elementFromPoint(
      r.x+r.width/2,r.y+r.height/2).closest('button').id}""") == "ask-ok"
    # and it is the question that has the keyboard
    assert pg.evaluate("document.activeElement.id") == "ask-in"
