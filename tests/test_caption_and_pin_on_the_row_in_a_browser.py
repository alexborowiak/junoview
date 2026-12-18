# ruff: noqa: F811
"""A caption's verbs and Pinned to are on the ribbon, in a browser.

Tying a caption, numbering it, untying it, referring to a figure and pinning
an object to a corner are ribbon controls, shown on exactly the selections
the right-click menu offers them for.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 60, "y": 20, "w": 20, "h": 30, "src": SQUARE},
    {"k": "text", "x": 60, "y": 55, "w": 20, "text": "A square",
     "html": "A square"},
    {"k": "text", "x": 5, "y": 20, "w": 40, "text": "See it",
     "html": "See it"}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def click(pg, i, shift=False):
    p = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                    ".an-item[data-idx=\"IDX\"]').getBoundingClientRect();"
                    "return [r.x+r.width/2,r.y+r.height/2];})()"
                    .replace("IDX", str(i)))
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(p[0], p[1])
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def shown(pg, ids):
    return {i: pg.evaluate(f"!document.getElementById('{i}').hidden")
            for i in ids}


IDS = ["fmt-captie", "fmt-capnum", "fmt-capuntie", "fmt-capref",
       "fmt-pinwrap"]


def test_tie_number_refer_untie_from_the_row(open_deck):
    pg = open_deck(DECK)
    click(pg, 0)
    click(pg, 1, shift=True)
    assert shown(pg, IDS)["fmt-captie"]
    pg.evaluate("document.getElementById('fmt-captie').click()")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)
    assert a[1].get("capOf") and a[1]["capOf"] == a[0].get("cap")
    pg.keyboard.press("Escape")
    click(pg, 1)
    s = shown(pg, IDS)
    assert s["fmt-capnum"] and s["fmt-capuntie"] and not s["fmt-capref"]
    pg.evaluate("document.getElementById('fmt-capnum').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate(ANNOTS)[1]["text"].startswith("Figure {fig}")
    assert not shown(pg, IDS)["fmt-capnum"]       # numbered: the door goes
    # another text box refers to the one numbered figure
    pg.keyboard.press("Escape")
    click(pg, 2)
    assert shown(pg, IDS)["fmt-capref"]
    pg.evaluate("document.getElementById('fmt-capref').click()")
    pg.wait_for_timeout(400)
    # Insert reference opens on the figures; a press puts it in, as
    # \autoref to a label the figure is given from its caption's words
    pg.evaluate("document.querySelector('#ref-dlg .ref-dlg-row').click()")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)
    assert a[2]["text"].endswith("\\autoref{fig:a-square}"), a[2]["text"]
    assert a[0]["lbl"] == "fig:a-square"
    # and the caption unties
    pg.keyboard.press("Escape")
    click(pg, 1)
    pg.evaluate("document.getElementById('fmt-capuntie').click()")
    pg.wait_for_timeout(400)
    assert "capOf" not in pg.evaluate(ANNOTS)[1]


def test_pinned_from_the_row(open_deck):
    pg = open_deck(DECK)
    click(pg, 0)
    assert shown(pg, IDS)["fmt-pinwrap"]
    pg.evaluate("document.getElementById('fmt-pin').click()")
    pg.wait_for_timeout(300)
    chips = pg.evaluate("[...document.querySelectorAll('#fmt-pin-rows "
                        "button')].map(b=>b.textContent)")
    assert chips[0] == "Top left, not pinned" and "Bottom right" in chips
    pg.evaluate("[...document.querySelectorAll('#fmt-pin-rows button')]"
                ".find(b=>b.textContent==='Bottom right').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate(ANNOTS)[0].get("anch") == "br"
    assert "bottom right" in pg.evaluate(
        "document.getElementById('fmt-pin').textContent")
    # the window marks the choice
    assert pg.evaluate("[...document.querySelectorAll('#fmt-pin-rows button')]"
                       ".find(b=>b.textContent==='Bottom right')"
                       ".getAttribute('aria-pressed')") == "true"


ROW = """(()=>{
  const grps=[...document.querySelectorAll('#edit-tools .rbn-grp')]
    .filter(g=>g.getClientRects().length);
  return new Set(grps.map(g=>Math.round(g.getBoundingClientRect().top))).size;
})()"""


@pytest.mark.parametrize("width", [1320, 1280, 1200, 1100])
def test_the_object_tab_still_fits_one_row(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 800})
    pg.wait_for_timeout(500)
    for i in (0, 2):
        pg.keyboard.press("Escape")
        click(pg, i)
        for tab in ("object", "style"):
            pg.evaluate(f"document.getElementById('rbn-tab-{tab}').click()")
            pg.wait_for_timeout(400)
            assert pg.evaluate(ROW) == 1, (i, tab)
