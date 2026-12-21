# ruff: noqa: F811
"""The Citations pane's Style list (Nature, APA 7th and the rest) changes
how every citation on the slides reads, and the references box draws the
list in that style, the journal in italics.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 70, "size": 3,
     "text": "Ice is thinning [@smith2020]."},
    {"k": "text", "x": 8, "y": 30, "w": 84, "size": 2, "bib": 1, "text": ""},
    {"k": "image", "x": 85, "y": 80, "w": 8, "h": 12, "src": SQUARE}]}]

BIB = ("@article{smith2020,\n author={Smith, Jane A. and Doe, John and Lee, Kim},\n"
       " title={Sea ice in a warming world}, journal={Journal of Climate},\n"
       " volume={33}, number={4}, pages={101--120}, year={2020}}\n")


def drawn(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer .an-text')]"
                       ".map(d=>({t:d.querySelector('.an-tx').textContent,"
                       "h:d.querySelector('.an-tx').innerHTML}))")


def test_the_style_list_changes_every_citation_and_the_list(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("(b)=>window.SemDeckCite.importText(b,'lib.bib')", BIB)
    pg.wait_for_timeout(400)
    assert drawn(pg)[0]["t"] == "Ice is thinning [1]."
    pg.evaluate("document.getElementById('lb-refs-tab').click()")
    pg.wait_for_selector("#ct-style")
    names = pg.evaluate("[...document.querySelectorAll('#ct-style option')]"
                        ".map(o=>o.textContent)")
    assert "Nature" in names and "APA 7th edition" in names, names
    # APA 7th: the words, the list (journal and volume in italics), and
    # the pane says how it reads
    pg.select_option("#ct-style", "apa7")
    pg.wait_for_timeout(600)
    d = drawn(pg)
    assert d[0]["t"] == "Ice is thinning (Smith et al., 2020).", d
    assert d[1]["t"].startswith("Smith, J. A., Doe, J., & Lee, K. (2020). Sea "
                                "ice in a warming world. Journal of Climate, "
                                "33(4), 101–120."), d
    assert "<i>Journal of Climate</i>" in d[1]["h"], d
    assert pg.evaluate("document.querySelector('.ct-preview').textContent"
                       ".includes('(Smith et al., 2020)')")
    # Nature: a superscript number on the word, its volume in bold
    pg.select_option("#ct-style", "nature")
    pg.wait_for_timeout(600)
    d = drawn(pg)
    assert d[0]["t"] == "Ice is thinning¹.", d
    assert "<b>33</b>" in d[1]["h"], d
    # kept with the deck
    style = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                        ".presentations[0].cite.style")
    assert style == "nature"
