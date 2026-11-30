"""A starboard's look: the starting star, the grid and the background, as a
saved file keeps them.

A new board starts with a star rather than a starting box, and the
background colour and grid are customisable. What it does on screen is
tested in tests/test_starboard_look_in_a_browser.py.
"""

from __future__ import annotations

from junoview.assets import deck_css, deck_html, deck_js
from junoview.notebook.presentations import as_presentations, board_look


def _board(**kw):
    return as_presentations({"junoview": 1, "presentations": [
        {"name": "Ideas", "kind": "starboard",
         "slides": [{"layout": "blank", "panes": [], "annots": []}], **kw}]})[0]


def test_a_look_survives_being_saved_and_opened():
    look = {"grid": "graph", "gs": 0.5, "go": 30, "gc": "@accent", "ge": 1,
            "so": 1, "sz": "s", "sc": "#ff0000", "sp": "tl", "sv": 1}
    assert _board(sbl=look)["sbl"] == look
    # a plain look is not written at all
    assert "sbl" not in _board()
    assert "sbl" not in _board(sbl={})


def test_what_is_not_a_look_is_left_out():
    assert board_look("dots") is None
    assert board_look({"grid": "hearts", "gs": 7, "go": 0, "sz": "xl",
                       "sp": "middle", "gc": "", "sc": 4}) is None
    assert board_look({"grid": "dots", "gs": True, "go": True, "gc": "x" * 81,
                       "so": 0}) == {"grid": "dots"}
    assert board_look({"go": 40.4}) == {"go": 40}


def test_the_star_is_all_that_marks_the_start():
    js = deck_js()
    paint = js[js.index("function sbStartPaint"):]
    paint = paint[:paint.index("\n  }")]
    assert "sb-star" in paint and "sb-start'" not in paint
    css = deck_css()
    assert ".sb-start{" not in css and ".sb-star{" in css


def test_the_look_is_on_the_boards_home_tab():
    page = deck_html()
    at = page.index('rbn-sblook"')
    grp = page[at:page.index("</span>\n          </span>", at)]
    assert 'data-tab="home"' in grp and 'data-kinds="starboard"' in grp
    for door in ("sb-bg", "sb-grid", "sb-star"):
        assert f'id="{door}"' in grp


def test_every_door_that_makes_a_board_dresses_it():
    """Every code path that makes a board dresses it with sbDress, so a new
    board wears the look 'Use for new starboards' saved."""
    js = deck_js()
    made = js.count("kind:'starboard',slides:[") \
        + js.count("kind:'starboard',\n      slides:[")
    assert made == 5 and js.count("sbDress({name:") == 5
