# ruff: noqa: F811
"""A references box that runs past its slide's foot goes on onto a slide
made for the rest, numbered on from where it stopped, and that slide goes
again once the list fits.

The default is Beamer's: a new slide straight after, with the first one's
title and "(cont.)".

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

N = 16
KEYS = [f"k{i:02d}" for i in range(N)]
CITES = "Sources " + "".join(f"[@{k}]" for k in KEYS)


def deck_with(cites: str) -> list:
    return [
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "text", "x": 10, "y": 10, "w": 70, "h": 12, "size": 3,
             "text": cites},
            {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "text", "x": 8, "y": 5, "w": 60, "size": 5,
             "text": "References"},
            {"k": "text", "x": 8, "y": 20, "w": 84, "h": 70, "size": 2.6,
             "bib": 1, "text": ""}]}]


LIB = {k: {"type": "article", "author": f"Author{i}, Ann and Other, Bo",
           "title": "A rather long title about sea ice and the ways it "
                    f"thins over many winters, part {i}",
           "year": str(2000 + i), "journal": "Journal of Long Titles"}
       for i, k in enumerate(KEYS)}

FILE = "window.SemDeckParse(window.SemDeckFileHtml()).presentations[0]"


def go(pg, n):
    pg.evaluate(f"location.hash='#/pres/talk/s{n}'")
    pg.wait_for_timeout(900)


def with_library(pg):
    """The references these citations name, which ride the deck."""
    pg.evaluate("([lib])=>window.SemDeckCite.importText("
                "Object.keys(lib).map(k=>'@article{'+k+',\\n'+Object.keys(lib[k])"
                ".filter(f=>f!=='type').map(f=>'  '+f+' = {'+lib[k][f]+'}')"
                ".join(',\\n')+'\\n}').join('\\n\\n'),'lib.bib')", [LIB])
    pg.wait_for_timeout(400)


def test_a_long_list_runs_on_and_comes_back(open_deck):
    slides = deck_with(CITES)
    pg = open_deck(slides)
    with_library(pg)
    go(pg, 2)
    pg.wait_for_function(f"{FILE}.slides.length===3", timeout=6000)
    p = pg.evaluate(FILE)
    first = [a for a in p["slides"][1]["annots"] if a.get("bib")][0]
    n = first["bibN"]
    assert 1 <= n < N, n
    made = p["slides"][2]
    assert made.get("bibAuto") == 1
    words = [a.get("text") for a in made["annots"] if not a.get("bib")]
    assert words == ["References (cont.)"]
    cont = [a for a in made["annots"] if a.get("bib")][0]
    assert cont.get("bibCont") == 1 and "bibN" not in cont
    # the first slide draws its share; the made one goes on numbering
    shown = pg.evaluate("[...document.querySelectorAll('.annot-layer "
                        ".an-tx p')].filter(p=>p.offsetParent)"
                        ".map(p=>p.textContent)")
    refs = [t for t in shown if t[:1].isdigit()]
    assert len(refs) == n and refs[0].startswith("1. ")
    go(pg, 3)
    shown = pg.evaluate("[...document.querySelectorAll('.annot-layer "
                        ".an-tx p')].filter(p=>p.offsetParent)"
                        ".map(p=>p.textContent)")
    refs = [t for t in shown if t[:1].isdigit()]
    assert refs and refs[0].startswith(f"{n + 1}. "), refs
    assert refs[-1].startswith(f"{N}. ")
    # fewer citations: the list fits on one slide, and the made one goes
    go(pg, 1)
    pg.dblclick(".annot-layer .an-text .an-tx")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("Two sources [@k00][@k01]")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    go(pg, 2)
    pg.wait_for_function(f"{FILE}.slides.length===2", timeout=6000)
    p = pg.evaluate(FILE)
    first = [a for a in p["slides"][1]["annots"] if a.get("bib")][0]
    assert "bibN" not in first


def test_the_made_slide_goes_in_a_file_opened_again(open_deck):
    """The file as it was saved while the list was long, opened with fewer
    citations in it."""
    slides = deck_with("Two sources [@k00][@k01]")
    title, box = slides[1]["annots"]
    box["bibN"] = 9
    slides.append({"layout": "blank", "sid": "s2", "bibAuto": 1, "annots": [
        dict(title, text="References (cont.)", bibTitle=1),
        dict({k: v for k, v in box.items() if k != "bibN"}, bibCont=1)]})
    pg = open_deck(slides)
    with_library(pg)
    assert pg.evaluate(FILE)["slides"][2].get("bibAuto") == 1
    go(pg, 2)
    pg.wait_for_function(f"{FILE}.slides.length===2", timeout=6000)
    p = pg.evaluate(FILE)
    assert [s["sid"] for s in p["slides"]] == ["s0", "s1"]
    assert "bibN" not in p["slides"][1]["annots"][1]
