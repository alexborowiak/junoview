# ruff: noqa: F811
r"""A code box takes a numbered caption, "Listing 1", counted on its own
apart from figures and tables, and a reference to its label reads
"Listing 1", in a browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 60, "y": 10, "w": 20, "h": 20, "src": SQUARE,
     "cap": "fimg"},
    {"k": "text", "x": 60, "y": 32, "w": 20, "size": 1.8,
     "capOf": "fimg", "text": "Figure {fig}. A square."},
    {"k": "code", "x": 5, "y": 10, "w": 45, "lang": "python",
     "text": "def load(path):\n    return open(path).read()\n",
     "cap": "fcode", "lbl": "lst:loader"},
    {"k": "text", "x": 5, "y": 40, "w": 45, "size": 1.8,
     "capOf": "fcode", "text": "Listing {fig}. The loader."},
    {"k": "code", "x": 5, "y": 55, "w": 45, "lang": "python",
     "text": "print('two')\n"},
    {"k": "text", "x": 5, "y": 85, "w": 60, "size": 2.4,
     "text": r"As \autoref{lst:loader} reads, and \cref{lst:loader}."}]}]


def words(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer .an-text')]"
                       ".map(d=>d.querySelector('.an-tx').textContent)")


def test_a_code_box_is_a_listing(open_deck):
    pg = open_deck(DECK)
    w = words(pg)
    # counted on its own: the figure is Figure 1, the code box Listing 1
    assert "Figure 1. A square." in w, w
    assert "Listing 1. The loader." in w, w
    assert "As Listing 1 reads, and lst. 1." in w, w
    # a code box offers Caption, and the caption made says Listing, and
    # numbers on: Listing 2
    i = pg.evaluate("[...document.querySelectorAll('.annot-layer .an-item')]"
                    ".filter(e=>e.querySelector('.an-code-chev,pre,code'))"
                    ".map(e=>+e.dataset.idx).pop()")
    _click(pg, i)
    # (a code box opens the Code tab; Caption is on Object, as for any)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.getElementById('fmt-caption').hidden"
                       "&&!!document.getElementById('fmt-caption').offsetParent")
    pg.evaluate("document.getElementById('fmt-caption').click()")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    assert any(t.startswith("Listing 2.") for t in words(pg)), words(pg)
