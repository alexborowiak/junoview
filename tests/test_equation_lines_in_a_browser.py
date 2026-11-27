# ruff: noqa: F811
r"""Each labelled line of a multi-line equation is numbered on its own.

For an equation box whose align has \label on two lines: a reference to
each reads its line's number, the box has no "(n)" of its own (MathJax
draws each line's), the next labelled equation numbers on after the
lines, and the labels stay on their lines in the stored text.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

ALIGN = (r"$$\begin{align} a&=b\label{eq:one} \\ c&=d \\ "
         r"e&=f\label{eq:two}\end{align}$$")
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 50, "size": 3, "maths": 1,
     "text": ALIGN},
    {"k": "text", "x": 10, "y": 40, "w": 50, "size": 3, "maths": 1,
     "text": "$$z=1$$", "lbl": "eq:z"},
    {"k": "text", "x": 10, "y": 60, "w": 70, "size": 3,
     "text": r"See \eqref{eq:two}, \eqref{eq:one} and \eqref{eq:z}."},
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}]}]


def test_each_labelled_line_is_numbered(open_deck):
    pg = open_deck(DECK)
    texts = pg.evaluate("[...document.querySelectorAll('.annot-layer .an-text')]"
                        ".map(d=>[d.querySelector('.an-tx').textContent,"
                        "(d.querySelector('.an-eqno')||{}).textContent||''])")
    # the box of lines wears no number of its own; the next equation
    # numbers on after its two lines
    assert texts[0][1] == "", texts
    assert texts[1][1] == "(3)", texts
    assert texts[2][0] == "See (2), (1) and (3).", texts
    # what MathJax would be handed: each line's label as its number
    assert r"\label{eq:two}" in texts[0][0], texts
    stored = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                         ".presentations[0].slides[0].annots[0]")
    assert stored["text"] == ALIGN and "lbl" not in stored, stored
