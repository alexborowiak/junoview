"""Ctrl+Z after a list, a tick or a field in notes, and names in the Table.

A note's type and what its fields say are steps of the open note. In the
Table, Ctrl+Z from a list or from a cell with nothing typed in it takes back
the last change, Enter keeps the keys in the cell, and a note with no title
goes by its first words.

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

STATUS = "()=>document.querySelector('%s select.jn-prop-sel').value"
TITLES = "()=>[...document.querySelectorAll('.jn-tbl-ti')].map(i=>i.value)"
HELD = "()=>(document.activeElement||{}).value"


def _task(page, *words):
    """A page of these notes, each a Task, the last one written open."""
    _notes(page)
    for w in words:
        _press(page, "#deck-notes .jn-take-in")
        page.keyboard.type(w)
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        # the newest note is the first card
        page.evaluate("()=>document.querySelector('#deck-notes .jn-card')"
                      ".click()")
        page.wait_for_selector(".jn-modal .jn-o-type", timeout=9000)
        page.evaluate("()=>document.querySelector('.jn-modal .jn-o-type')"
                      ".click()")
        page.wait_for_timeout(200)
        page.evaluate("()=>[...document.querySelectorAll('.jn-typemenu button')]"
                      ".filter(b=>b.innerText.trim()==='Task')[0].click()")
        page.wait_for_selector(".jn-modal select.jn-prop-sel", timeout=9000)
        if w != words[-1]:
            page.keyboard.press("Escape")
            page.wait_for_timeout(400)


def test_a_status_is_a_step_of_the_open_note(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _task(page, "Alpha")
        said = STATUS % ".jn-modal"
        page.evaluate("()=>document.querySelector("
                      "'.jn-modal select.jn-prop-sel').focus()")
        page.keyboard.press("d")
        assert page.evaluate(said) == "Done"
        page.keyboard.press("Control+z")
        page.wait_for_timeout(200)
        assert page.evaluate(said) == ""
        # the keys stay on the list, so the step can be given again
        page.keyboard.press("Control+y")
        page.wait_for_timeout(200)
        assert page.evaluate(said) == "Done"
        assert errors == []
    finally:
        ctx.close()


def test_the_table_names_and_undoes(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _task(page, "Alpha", "Beta")
        page.evaluate("()=>document.querySelector("
                      "'.jn-modal select.jn-prop-sel').focus()")
        page.keyboard.press("t")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        page.evaluate("()=>document.getElementById('jn-vw-table').click()")
        page.wait_for_selector(".jn-tbl-ti", timeout=9000)
        assert page.evaluate(TITLES) == ["Beta", "Alpha"]
        # a list, then Ctrl+Z
        said = STATUS % ".jn-tbl tbody"
        page.evaluate("()=>document.querySelector("
                      "'.jn-tbl tbody select.jn-prop-sel').focus()")
        page.keyboard.press("d")
        page.wait_for_timeout(300)
        assert page.evaluate(said) == "Done"
        page.keyboard.press("Control+z")
        page.wait_for_timeout(300)
        assert page.evaluate(said) == "To do"
        # a title, kept by Enter with the keys still in its cell
        page.evaluate("()=>{const i=document.querySelectorAll('.jn-tbl-ti')[1];"
                      "i.focus();i.select();}")
        page.keyboard.type("Named")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        assert page.evaluate(HELD) == "Named"
        page.keyboard.press("Control+z")
        page.wait_for_timeout(300)
        assert page.evaluate(TITLES) == ["Beta", "Alpha"]
        assert errors == []
    finally:
        ctx.close()
