"""A press that ends the typing in a box still lands.

A box gives up its typing as the next press goes down, and a panel that
draws itself again with what was typed takes away the control being pressed.
The press, or a Tab, goes on to the same control as drawn again. Beside it:
Escape in a name puts the name back, the keys stay in a box whose list was
drawn again, and a double-click opens a note without shutting it.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

from test_interactive_guides_in_a_browser import (  # noqa: F401
    _open,
    chromium,
    site,
)
from test_small_windows_and_lost_presses_in_a_browser import _notes, _press

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the nth box or button of the pop-up that says these words, its middle
AT = """([s,w,n])=>{const l=[...document.querySelectorAll('.jn-modal '+s)]
  .filter(e=>e.getClientRects().length&&(!w||(e.value||e.innerText).trim()===w));
  const e=l[n];if(!e)return null;const r=e.getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2];}"""
NAMES = ("()=>[...document.querySelectorAll('.jn-modal .jn-labs-list input')]"
         ".map(i=>i.value)")
FIELDS = ("()=>[...document.querySelectorAll('.jn-modal .jn-type-pn')]"
          ".map(i=>i.value)")
HELD = "()=>(document.activeElement||{}).value"
UP = "()=>document.querySelectorAll('.jn-modal').length"


def _at(page, sel, words="", n=0):
    at = page.evaluate(AT, [sel, words, n])
    assert at, (sel, words, n)
    return at


def _type_over(page, words, sel, was="", n=0):
    page.mouse.click(*_at(page, sel, was, n), click_count=3)
    page.keyboard.type(words)


def _labelled(page):
    """Two notes, and the pop-up of their labels, ice and sea."""
    _notes(page)
    for words in ("one #ice", "two #sea"):
        _press(page, "#deck-notes .jn-take-in")
        page.keyboard.type(words + " ")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
    page.evaluate("()=>document.getElementById('jn-labels').click()")
    page.wait_for_selector(".jn-modal .jn-labs-list input", timeout=9000)
    assert sorted(page.evaluate(NAMES)) == ["ice", "sea"]


def test_a_press_after_a_label_is_renamed(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _labelled(page)
        first, second = page.evaluate(NAMES)
        _type_over(page, "snow", "input", first)
        page.mouse.click(*_at(page, "input", second))
        page.wait_for_timeout(200)
        assert page.evaluate(NAMES) == ["snow", second]
        assert page.evaluate(HELD) == second
        # Escape puts back what the name was, then shuts the box
        page.keyboard.type("X")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert page.evaluate(NAMES) == ["snow", second]
        # Enter keeps the name and the keys
        _type_over(page, "frost", "input", "snow")
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)
        assert page.evaluate(HELD) == "frost"
        # Delete, of the other label
        _type_over(page, "rime", "input", "frost")
        page.mouse.click(*_at(page, "button", "Delete", 1))
        page.wait_for_timeout(200)
        assert page.evaluate(NAMES) == ["rime"]
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert page.evaluate(UP) == 0
        assert errors == []
    finally:
        ctx.close()


def test_a_press_and_a_tab_after_a_type_is_changed(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _notes(page)
        page.evaluate("()=>document.getElementById('jn-types-edit').click()")
        page.wait_for_selector(".jn-modal .jn-type-name", timeout=9000)
        had = page.evaluate(FIELDS)
        _type_over(page, "Human", ".jn-type-name")
        page.mouse.click(*_at(page, "button", "Add a field"))
        page.wait_for_timeout(200)
        now = page.evaluate(FIELDS)
        assert now[:-1] == had and page.evaluate(HELD) == now[-1]
        _type_over(page, "Zed", ".jn-type-pn", had[0])
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
        assert page.evaluate(FIELDS)[0] == "Zed"
        assert page.evaluate("()=>document.activeElement.getAttribute("
                             "'aria-label')") == "What Zed holds"
        assert errors == []
    finally:
        ctx.close()


def test_a_double_click_in_the_calendar(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _notes(page)
        page.evaluate("()=>document.getElementById('jn-cal').click()")
        page.wait_for_selector(".jn-cal .jn-cal-d.out", timeout=9000)
        day = page.evaluate("()=>[...document.querySelectorAll("
                            "'.jn-cal .jn-cal-d.out')].pop().dataset.day")
        at = """d=>{const r=document.querySelector(
          '.jn-cal .jn-cal-d[data-day="'+d+'"]').getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}"""
        # a day of the next month: its own note, whatever month is drawn
        page.mouse.dblclick(*page.evaluate(at, day))
        page.wait_for_selector(".jn-modal .jn-ed", timeout=9000)
        page.keyboard.type("Words")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        said = page.evaluate("()=>document.querySelector('.jn-cal "
                             ".jn-cal-d.has-note').dataset.day")
        assert said == day
        # a day with a note: opened, and left open
        page.mouse.dblclick(*page.evaluate(at, day))
        page.wait_for_timeout(500)
        assert page.evaluate(UP) == 1
        assert errors == []
    finally:
        ctx.close()
