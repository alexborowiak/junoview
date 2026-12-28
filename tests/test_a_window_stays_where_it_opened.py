"""A window of the app keeps its top where it opened.

A window is centred as it opens. A row that comes or goes after that (a tick
box's own options, the fields of another kind of reference) changes its
height; centred afresh, everything above the row would go from under the
pointer.
"""

from __future__ import annotations

import pytest

from helpers_js import run_fn
from junoview import assets


def _tops(cases):
    """The top a box ends at, from its top as it opened, its height now and
    the height of the page."""
    by = run_fn(assets.app_js(), "stillBy", [list(c) for c in cases])
    if by is None:
        pytest.skip("no JS engine")
    return [(vh - h) / 2 + b
            for b, (_, h, vh) in zip(by, cases, strict=True)]


def test_the_top_stays_as_the_window_gets_taller_or_shorter():
    # opened 400 tall in a page of 700, so with its top at 150
    assert _tops([(150, 400, 700), (150, 440, 700), (150, 300, 700)]) == [
        150, 150, 150]


def test_it_goes_up_only_as_far_as_its_foot_needs():
    # 560 tall from 150 would end at 710: its foot stays 12 clear
    assert _tops([(150, 538, 700), (150, 560, 700)]) == [150, 128]


def test_a_window_nearly_as_tall_as_the_page_is_centred():
    assert _tops([(150, 690, 700)]) == [5]


def test_every_dialog_of_the_editor_does_it():
    js = assets.deck_js()
    assert "$$('.aa-dlg').forEach(dlgStill);" in js
    # and the ones that are made as they are first opened
    made = js.count("d.className='aa-dlg") + js.count("('div','aa-dlg')")
    assert made >= 5 and js.count("    dlgStill(d);\n") == made, made
