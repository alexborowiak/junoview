# ruff: noqa: F811
"""Placement, driven in a browser: where every heading sits, over one page.

The places are numbered, a press moves the others to the chosen one, a place
is dragged or typed, and what is locked or beside another on purpose stays.
With it, the two ways in (Check consistency and a right-click), and the
slides of a linked presentation, which nothing here or elsewhere writes on
while they are read only.

What decides is run on its own in tests/test_placement.py. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set ``SHOT_DIR`` to keep
screenshots.
"""

from __future__ import annotations

import os

import pytest

from app_browser_helpers import app, chromium, need_browser

DECK = "window.SemDeckParse(window.SemDeckFileHtml()).presentations[0]"
TEXTS = ("(q)=>[...document.querySelectorAll(q)].map("
         "e=>e.innerText.replace(/\\s*\\n\\s*/g,' | ').trim())")
PRESS = ("([q,t])=>[...document.querySelectorAll(q)].find("
         "b=>b.textContent.trim().startsWith(t)).click()")
TOAST = "document.querySelector('#deck-toast').textContent"


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _text(words, x, y, w, style, **kw):
    return {"k": "text", "text": words, "x": x, "y": y, "w": w,
            "style": style, "size": 5.6 if style == "h1" else 2.6, **kw}


def _slide(i, *more, **heading):
    """a heading at 5,5, or where `heading` says, and what else is on it"""
    at = {"x": 5, "y": 5, "w": 86, **heading}
    return {"layout": "blank", "panes": [], "sid": f"s{i}", "annots": [
        _text(f"Heading {i}", at.pop("x"), at.pop("y"), at.pop("w"), "h1",
              **at), *more]}


def _deck(*slides, **kw):
    return {"name": "talk", "slides": list(slides), **kw}


def _heads(pg):
    """where each slide's heading is"""
    return pg.evaluate(f"{DECK}.slides.map(s=>[s.annots[0].x,"
                       "s.annots[0].y,s.annots[0].w])")


def _place(pg, style="h1"):
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(400)
    pg.evaluate(f"document.querySelector('[data-ck=\"row:{style}\"]').click()")
    pg.wait_for_timeout(300)
    if pg.evaluate("!!document.querySelector('[data-ck=\"tab:place\"]')"):
        pg.evaluate("document.querySelector('[data-ck=\"tab:place\"]')"
                    ".click()")
    pg.wait_for_timeout(500)


def _press(pg, where, words):
    pg.evaluate(PRESS, [where, words])
    pg.wait_for_timeout(450)


def _shot(pg, name):
    where = os.environ.get("SHOT_DIR")
    if where:
        pg.screenshot(path=f"{where}/{name}.png")


def _mid(pg, q):
    return pg.evaluate("(q)=>{const r=document.querySelector(q)"
                       ".getBoundingClientRect();"
                       "return [r.x+r.width/2,r.y+r.height/2];}", q)


#: nine headings: most in one place, one a little lower, one a little right
#: and locked there, one in the middle of a title slide
def _nine():
    return _deck(*[_slide(i, _text(f"Words {i}", 5, 24, 50, "body"), **{
        3: {"y": 6.4}, 5: {"x": 6.2, "lock": "pos"}, 7: {"y": 40},
    }.get(i, {})) for i in range(9)])


def test_the_others_go_to_the_chosen_place_in_one_step(browser, tmp_path):
    with app(browser, tmp_path, [_nine()]) as pg:
        _place(pg)
        _shot(pg, "placement")
        assert pg.evaluate(TEXTS, ".plc-sum") == ["9 boxes in 4 places"]
        # one that is locked is not counted, and the list says so
        assert pg.evaluate(TEXTS, ".plc-all") == ["Move 2 boxes to place 1"]
        assert pg.evaluate("document.querySelectorAll('.plc-tag').length") == 4
        assert "Locked" in pg.evaluate(TEXTS, ".plc-held")
        was = _heads(pg)
        _press(pg, ".plc-all", "Move")
        assert pg.evaluate(TOAST) == "2 boxes moved. 1 is locked and stayed"
        got = _heads(pg)
        assert got == [[6.2, 5, 86] if i == 5 else [5, 5, 86]
                       for i in range(9)]
        assert pg.evaluate(TEXTS, ".plc-sum") == ["9 boxes in 2 places"]
        # one press, one step back
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(500)
        assert _heads(pg) == was
        assert pg.evaluate(TEXTS, ".plc-sum") == ["9 boxes in 4 places"]


def test_a_place_is_dragged_and_typed_and_its_boxes_go_along(
        browser, tmp_path):
    with app(browser, tmp_path, [_nine()]) as pg:
        _place(pg)
        x, y = _mid(pg, ".plc-out.on")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.keyboard.down("Shift")
        for d in (4, 20, 60):
            pg.mouse.move(x + 2, y + d)
        pg.mouse.up()
        pg.keyboard.up("Shift")
        pg.wait_for_timeout(500)
        got = _heads(pg)
        # the six of the place together, straight down, and no other
        down = got[0][1]
        assert down > 10
        assert got == [[6.2, 5, 86] if i == 5 else [5, 6.4, 86] if i == 3
                       else [5, 40, 86] if i == 7 else [5, down, 86]
                       for i in range(9)]
        # Escape puts a drag back, and the screen stays
        x, y = _mid(pg, ".plc-out.on")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.mouse.move(x + 90, y + 40, steps=4)
        pg.keyboard.press("Escape")
        pg.mouse.up()
        pg.wait_for_timeout(400)
        assert _heads(pg) == got
        assert pg.evaluate("!!document.querySelector('#deck-design .plc')")
        # typed, in the ribbon's millimetres (191 down a slide)
        pg.fill("[data-ck='plc-fy']", "19")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(450)
        assert [round(h[1], 2) for h in _heads(pg)] == [
            9.95, 9.95, 9.95, 6.4, 9.95, 5, 9.95, 40, 9.95]
        # ...and Ctrl+Z from the field is the move's
        pg.focus("[data-ck='plc-fy']")
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(450)
        assert _heads(pg) == got


def test_a_hidden_slide_and_another_version_are_told_apart(browser,
                                                           tmp_path):
    """A version has its slide's number, so its name goes with it."""
    deck = _deck(_slide(1), {**_slide(2), "hide": 1},
                 {**_slide(3), "alt": "g"},
                 {**_slide(4, y=9), "alt": "g", "label": "Short"}, _slide(5))
    with app(browser, tmp_path, [deck]) as pg:
        _place(pg)
        assert pg.evaluate("""()=>[...document.querySelectorAll('.plc-chip')]
          .map(b=>[b.textContent,b.title])""") == [
            ["1", "Go to slide 1"],
            ["2", "Go to slide 2, hidden in the show"],
            ["3", "Go to slide 3"], ["4", "Go to slide 4"],
            ["3, Short", "Go to slide 3, Short"]]


def test_two_columns_are_not_put_on_top_of_each_other(browser, tmp_path):
    left = [5, 24, 42]
    right = [53, 24, 42]
    deck = _deck(*[_slide(i, _text("Left", *left, "body"),
                          _text("Right", *right, "body"))
                   for i in range(3)],
                 _slide(3, _text("Alone", 7, 26, 42, "body")))
    with app(browser, tmp_path, [deck]) as pg:
        _place(pg, "body")
        assert pg.evaluate(TEXTS, ".plc-sum") == ["7 boxes in 3 places"]
        # only the one that has no place of its own beside another
        assert pg.evaluate(TEXTS, ".plc-all") == ["Move 1 box to place 1"]
        cards = pg.evaluate(TEXTS, ".plc-card")
        assert "On the same slide as place 1" in " ".join(cards)
        _press(pg, ".plc-all", "Move")
        got = pg.evaluate(f"{DECK}.slides.map(s=>s.annots.slice(1)"
                          ".map(a=>[a.x,a.y]))")
        assert got == [[[5, 24], [53, 24]]] * 3 + [[[5, 24]]]


def test_all_text_boxes_opens_the_style_pressed(browser, tmp_path):
    with app(browser, tmp_path, [_nine()]) as pg:
        _place(pg, "obj:text")
        _shot(pg, "placement_all")
        assert pg.evaluate(TEXTS, ".plc-sum") == ["18 boxes in 2 styles"]
        assert [t.split(" | ")[0] for t in pg.evaluate(TEXTS, ".plc-kind")
                ] == ["Heading 1", "Body"]
        _press(pg, ".plc-kind", "Body")
        assert pg.evaluate("document.querySelector('#dg-list .dg-row.on "
                           ".dg-name').textContent") == "Body"
        assert pg.evaluate(TEXTS, ".plc-sum") == [
            "All 9 boxes are in the same place"]
        assert pg.evaluate("!document.querySelector('.plc-all')")


def test_check_consistency_finds_it_and_lines_it_up(browser, tmp_path):
    with app(browser, tmp_path, [_nine()]) as pg:
        pg.evaluate("document.querySelector('#dsg-std').click()")
        pg.wait_for_timeout(500)
        find = ("[...document.querySelectorAll('#std-ov-body .std-find')]"
                ".filter(c=>/out of place/.test(c.textContent))")
        # the one 2.7 mm lower: not the locked one, nor the title slide's
        assert pg.evaluate(f"{find}.map(c=>[c.querySelector('.std-h')"
                           ".textContent,c.querySelectorAll('.std-chip')"
                           ".length])") == [
            ["1 of 9 Heading 1 boxes is a little out of place", 1]]
        # the question is answered over it, with the place chosen
        _press(pg, "#std-ov-body button", "Open Placement")
        assert pg.evaluate("!!document.querySelector('#deck-design "
                           ".plc-card.on')")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#dsg-std').click()")
        pg.wait_for_timeout(400)
        _press(pg, "#std-ov-body button", "Line it up")
        assert _heads(pg)[3] == [5, 5, 86]
        assert _heads(pg)[5] == [6.2, 5, 86]
        assert _heads(pg)[7] == [5, 40, 86]
        assert pg.evaluate(f"{find}.length") == 0


def test_a_right_click_opens_it_on_the_box_s_own_place(browser, tmp_path):
    with app(browser, tmp_path, [_nine()]) as pg:
        pg.evaluate("SemApp.deckGo(3)")
        pg.wait_for_timeout(350)
        x, y = _mid(pg, ".annot-layer .an-item[data-idx='0']")
        pg.mouse.click(x, y, button="right")
        pg.wait_for_timeout(350)
        _press(pg, "#canvas-menu button", "Text box")
        _press(pg, "#canvas-menu button", "Compare places on other slides")
        on = pg.evaluate(TEXTS, ".plc-card.on")
        assert len(on) == 1 and "1 box" in on[0]
        assert pg.evaluate("[...document.querySelectorAll("
                           "'.plc-card.on .plc-chip')].map("
                           "b=>b.textContent)") == ["4"]


def test_a_message_and_a_question_are_over_the_screen(browser, tmp_path):
    """Both are asked for from it, so neither may open behind it."""
    with app(browser, tmp_path, [_nine()]) as pg:
        _place(pg)
        _press(pg, ".plc-all", "Move")
        top = ("(q)=>{const e=document.querySelector(q),"
               "r=e.getBoundingClientRect(),p=document.elementFromPoint("
               "r.x+r.width/2,r.y+r.height/2);return e===p||e.contains(p);}")
        over = ("()=>+getComputedStyle(document.querySelector('#deck-toast'))"
                ".zIndex>+getComputedStyle(document.querySelector("
                "'#deck-design')).zIndex")
        assert pg.evaluate(over)
        _press(pg, ".dg-sheet-toggle", "Slides")
        pg.select_option("#dg-sheetcol .dg-scope", "range")
        pg.wait_for_timeout(400)
        assert pg.evaluate(top, "#ask-dlg input")


# ---------------------------------------- a linked presentation's slides

def _linked():
    """a talk with the two slides of Part linked in, read only"""
    part = {"name": "Part", "slides": [_slide(f"p{i}", y=5 + i)
                                       for i in range(2)]}
    link = {"deck": "Part", "sig": "", "at": 0}
    talk = _deck(_slide(0), _slide(1, y=6.4), _slide(2), _slide(3), *[
        {**_slide(f"p{i}", y=5 + i), "sec": "s1", "lk": "s1"}
        for i in range(2)],
        sections={"s1": {"name": "Part", "link": link}})
    return [part, talk]


def test_a_move_leaves_a_linked_presentation_s_slides(browser, tmp_path):
    with app(browser, tmp_path, _linked()) as pg:
        _place(pg)
        assert pg.evaluate(TEXTS, ".plc-all") == ["Move 1 box to place 1"]
        assert "Read only" in pg.evaluate(TEXTS, ".plc-held")
        _press(pg, ".plc-all", "Move")
        assert [h[1] for h in _heads(pg)] == [5, 5, 5, 5, 5, 6]


def test_a_change_on_a_read_only_slide_is_refused_with_the_choices(
        browser, tmp_path):
    with app(browser, tmp_path, _linked()) as pg:
        pg.evaluate("SemApp.deckGo(5)")
        pg.wait_for_timeout(400)
        was = pg.evaluate(f"JSON.stringify({DECK}.slides[5].annots)")
        menu = ("[...document.querySelectorAll('.lk-menu button')]"
                ".map(b=>b.textContent.trim())")
        # pasted words
        pg.evaluate("""()=>{const d=new DataTransfer();
          d.setData('text/plain','Pasted words');
          document.dispatchEvent(new ClipboardEvent('paste',
            {clipboardData:d,bubbles:true,cancelable:true}));}""")
        pg.wait_for_timeout(600)
        assert pg.evaluate(f"JSON.stringify({DECK}.slides[5].annots)") == was
        assert pg.evaluate(menu) == [
            "Enable edits here", "Make a copy here", "Open “Part”"]
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        # a press on the Insert tab says the same before anything is made
        pg.evaluate("document.querySelector('#rbn-tab-images').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('[data-tab=\"images\"] "
                    "button:not([hidden])').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(menu)[:1] == ["Enable edits here"]
        assert pg.evaluate(f"JSON.stringify({DECK}.slides[5].annots)") == was
