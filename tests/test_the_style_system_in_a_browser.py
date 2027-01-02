# ruff: noqa: F811
"""The Style system, driven in a browser.

Changing a style keeps what was set by hand and adds no boxes behind
words; the side list leads to what differs; the buttons say what they
change; a match takes the row clicked anywhere on it; undo and the Delete
key behave; each kind of box gets the controls it has.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set
``SHOT_DIR`` to keep screenshots.
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)

MODEL = ("window.SemDeckParse(window.SemDeckFileHtml())"
         ".presentations[0].slides")
ROW = ("(n)=>[...document.querySelectorAll('#dg-list .dg-row')]"
       ".find(b=>b.textContent.startsWith(n)).click()")
TAB = ("(n)=>[...document.querySelectorAll('#dg-body .dg-tab')]"
       ".find(b=>b.textContent.startsWith(n)).click()")
BTN = ("(n)=>[...document.querySelectorAll('#dg-body button')]"
       ".find(b=>b.textContent.trim().startsWith(n)).click()")
LABELS = ("[...document.querySelectorAll('#dg-body .dgt-bar button')]"
          ".map(b=>b.textContent.trim())")
HEADS = ("[...document.querySelectorAll('#dg-body .dgt-h')]"
         ".map(e=>e.textContent)")
RED = "@warm"


def _slide(i):
    return {"layout": "blank", "sid": f"s{i}", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 90, "size": 5, "style": "h1",
         "b": 1, "text": f"Signal over noise {i}", "align": "left", "bg": 0,
         **({"color": RED} if i == 1 else {})},
        {"k": "rect", "x": 20, "y": 40, "w": 20, "h": 20},
        {"k": "image", "x": 70, "y": 40, "w": 20, "h": 30,
         "src": "data:image/gif;base64,R0lGODlhAQABAAAAACw="}]}


def _open(open_deck):
    pg = open_deck([_slide(i) for i in range(3)])
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(500)
    return pg


def _shot(pg, name):
    where = os.environ.get("SHOT_DIR")
    if where:
        pg.screenshot(path=f"{where}/{name}.png")


def _heads(pg):
    return [s["annots"][0] for s in pg.evaluate(MODEL)]


def _click_at(pg, js):
    pt = pg.evaluate(f"(()=>{{const r=({js}).getBoundingClientRect();"
                     "return [r.x+Math.min(20,r.width/2),r.y+r.height/2];})()")
    pg.mouse.click(pt[0], pt[1])
    pg.wait_for_timeout(350)


def test_a_style_change_keeps_hand_changes_and_undo_shows(open_deck):
    pg = _open(open_deck)
    assert pg.evaluate("document.querySelector('#dg-body .dg-spec')"
                       ".textContent") == "Signal over noise 0"
    _shot(pg, "appearance")
    pg.evaluate(BTN, "+")
    pg.wait_for_timeout(400)
    got = _heads(pg)
    assert [a["size"] for a in got] == [5.2, 5.2, 5.2]
    assert got[1]["color"] == RED
    assert [a["bg"] for a in got] == [0, 0, 0]       # no box behind them
    # undo, from the screen: the model and what the screen says
    pg.evaluate("document.querySelector('#dg-body .dg-tab').focus()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert _heads(pg)[0]["size"] == 5
    assert pg.evaluate("document.querySelector('#dg-body .dg-sizein')"
                       ".value") == "27"


def test_fill_none_takes_the_tile_off_drawn_boxes(open_deck):
    slides = [_slide(i) for i in range(3)]
    for s in slides:
        del s["annots"][0]["bg"]             # as a box drawn on the slide
    pg = open_deck(slides)
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#dg-body .dg-colw')]"
                ".find(w=>/^Fill/.test(w.textContent)).querySelector("
                "'button').click()")
    pg.wait_for_timeout(500)
    assert [a.get("bg") for a in _heads(pg)] == [0, 0, 0]
    assert pg.evaluate("!!document.querySelector('.annot-layer "
                       ".an-text.nobg')")


def test_what_differs_is_shown_and_reset(open_deck):
    pg = _open(open_deck)
    note = "document.querySelector('#dg-list .dg-cnt-note')"
    assert pg.evaluate(f"{note}.textContent") == "1 box differs"
    pg.evaluate(f"{note}.click()")
    pg.wait_for_timeout(500)
    assert "Differs from style" in pg.evaluate(HEADS)
    assert pg.evaluate("[...document.querySelectorAll('#dg-body .dgt-says')]"
                       ".map(e=>e.textContent)") == ["own colour"]
    assert "Set 1 box" in pg.evaluate(LABELS) or pg.evaluate(
        "document.querySelector('#dg-body .dgt-szw button')"
        ".textContent") == "Set 1 box"
    _shot(pg, "differs")
    pg.evaluate("document.querySelector('#dg-body .dgt-reset').click()")
    pg.wait_for_timeout(500)
    assert "color" not in _heads(pg)[1]
    assert pg.evaluate(f"!{note}")
    assert "Differs from style" not in pg.evaluate(HEADS)


def test_the_buttons_say_what_they_change_and_match_takes_a_row(open_deck):
    pg = _open(open_deck)
    pg.evaluate(TAB, "Individual")
    pg.wait_for_timeout(500)
    setb = "document.querySelector('#dg-body .dgt-szw button').textContent"
    assert pg.evaluate(setb) == "Set all 3"
    pg.evaluate("document.querySelector('#dg-body .dgt-ck').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate(setb) == "Set 1 ticked"
    pg.evaluate(BTN, "Match style of")
    pg.wait_for_timeout(400)
    _shot(pg, "armed")
    # the source row, clicked on its words: a field, not bare table
    _click_at(pg, "document.querySelectorAll('#dg-body .dgt-tx')[1]")
    assert _heads(pg)[0]["color"] == RED
    assert pg.evaluate("document.querySelector('#dg-list .dg-cnt-note')"
                       ".textContent") == "2 boxes differ"
    # Escape lets go of an armed match and keeps the screen
    pg.evaluate(BTN, "Match style of")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.getElementById('deck-design')")


def test_each_kind_gets_the_controls_it_has(open_deck):
    pg = _open(open_deck)
    pg.evaluate(ROW, "Pictures")
    pg.evaluate(TAB, "Individual")
    pg.wait_for_timeout(400)
    heads = pg.evaluate(HEADS)
    assert "Colour" not in heads and "Fill" not in heads
    pg.evaluate(ROW, "Shapes")
    pg.wait_for_timeout(400)
    assert pg.evaluate(HEADS)[-2:] == ["Colour", "Fill"]
    pg.evaluate("(()=>{const c=document.querySelectorAll("
                "'#dg-body .dgt-col')[1];c.value='#ff0000';"
                "c.dispatchEvent(new Event('input'));"
                "c.dispatchEvent(new Event('change'));})()")
    pg.wait_for_timeout(500)
    shape = pg.evaluate(MODEL)[0]["annots"][1]
    assert (shape["fill"], shape["fillc"]) == (1, "#ff0000")
    assert "bgc" not in shape
    _shot(pg, "shapes")
    # None, then None again, puts the fill back
    none = ("[...document.querySelectorAll('#dg-body .dgt-colb')]"
            ".find(b=>b.textContent==='None').click()")
    pg.evaluate(none)
    pg.wait_for_timeout(400)
    assert not pg.evaluate(MODEL)[0]["annots"][1].get("fill")
    pg.evaluate(none)
    pg.wait_for_timeout(400)
    assert pg.evaluate(MODEL)[0]["annots"][1]["fill"] == 1


def test_the_text_styles_menu_keeps_hand_changes_too(open_deck):
    pg = open_deck([_slide(i) for i in range(3)])
    pg.evaluate("document.getElementById('dsg-scale-up').click()")
    pg.wait_for_timeout(500)
    got = _heads(pg)
    assert got[0]["size"] > 5 and got[1]["size"] == got[0]["size"]
    assert got[1]["color"] == RED and got[1]["bg"] == 0
    # its editor: italic on, for Heading 1
    pg.evaluate("document.getElementById('dsg-styles').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#dsg-style-menu .stm-arrow')"
                ".click()")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('#dsg-style-menu .stm-tg')]"
                ".find(b=>b.textContent==='I').click()")
    pg.wait_for_timeout(500)
    got = _heads(pg)
    assert [a.get("i") for a in got] == [1, 1, 1]
    assert got[1]["color"] == RED and got[1]["bg"] == 0


def test_delete_on_the_screen_leaves_the_slide_alone(open_deck):
    pg = open_deck([_slide(i) for i in range(3)])
    _click_at(pg, "document.querySelector('.annot-layer .an-image')")
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#dg-list .dg-row').focus()")
    for key in ("Delete", "Backspace", "ArrowRight"):
        pg.keyboard.press(key)
    pg.wait_for_timeout(500)
    annots = pg.evaluate(MODEL)[0]["annots"]
    assert len(annots) == 3 and annots[2]["x"] == 70


def test_change_styles_reaches_a_word_style_nothing_wears(open_deck):
    pg = open_deck([_slide(i) for i in range(3)])
    pg.evaluate("document.getElementById('ws-change').click()")
    pg.wait_for_timeout(500)
    assert pg.evaluate("[...document.querySelectorAll('#dg-body .dg-wspick "
                       ".dg-tab')].map(b=>b.textContent)") == [
                           "Emphasis", "Term", "Code"]
    names = pg.evaluate("[...document.querySelectorAll('#dg-list .dg-name')]"
                        ".map(e=>e.textContent)")
    assert not {"Emphasis", "Term", "Code"} & set(names)
    _shot(pg, "wordstyle")
    pg.evaluate(TAB, "Code")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelector('#dg-body .dg-h')"
                       ".textContent").startswith("Code")
    # opened the ordinary way, the screen is back on a used row
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelector('#dg-list .dg-row.on "
                       ".dg-name').textContent") == "Heading 1"
