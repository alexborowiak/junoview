"""Undo with the keys in a table's cell or a text box, figures turned with their
captions, and copies of objects and of words' looks, in Chromium against the
real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import PNG, browser  # noqa: F401

STROKE = {"k": "draw", "y": 30, "w": 20, "h": 20, "pts": [[0, 0], [1, 1]],
          "color": "#cc0000", "sw": 4}
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 30, "size": 3, "text": "Words",
         "oid": "oT"},
        {"k": "rect", "x": 60, "y": 5, "w": 20, "h": 20, "oid": "oR"},
        {"k": "table", "x": 5, "y": 40, "w": 60, "oid": "oG",
         "rows": [["a", "b", "c"], ["d", "e", "f"]]}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {**STROKE, "x": 20, "oid": "o1"},
        {**STROKE, "x": 60, "oid": "o2", "more": [{"pts": [[1, 0], [0, 1]]}]},
        {"k": "arrow", "x1": 5, "y1": 90, "x2": 30, "y2": 50, "c2": {"i": 0},
         "oid": "o3"}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "image", "x": 30, "y": 20, "w": 40, "h": 30, "src": PNG,
         "cap": "fa", "oid": "oF"},
        {"k": "text", "x": 30, "y": 52, "w": 40, "size": 2.4,
         "text": "Figure {fig}. A caption", "capOf": "fa", "oid": "oC"},
        {"k": "rect", "x": 3, "y": 8, "w": 8, "h": 8, "oid": "oA"},
        {"k": "rect", "x": 14, "y": 80, "w": 8, "h": 8, "oid": "oB"},
        {"k": "arrow", "x1": 7, "y1": 16, "x2": 18, "y2": 80, "sharp": 1,
         "c1": {"i": 2}, "c2": {"i": 3}, "mid": [[7, 50], [18, 50]],
         "oid": "oL"}]},
    {"layout": "blank", "sid": "s3", "annots": [
        {"k": "rect", "x": 2, "y": 3, "w": 10, "h": 10, "anch": "br",
         "oid": "oP"},
        {"k": "text", "x": 5, "y": 40, "w": 45, "size": 3, "oid": "oW",
         "text": "plain and red words",
         "html": "<p>plain and <span style=\"color:#ff0000\">red</span> "
                 "words</p>"}]},
    {"layout": "blank", "sid": "s4", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 60, "size": 6, "ph": 1,
         "text": "Title", "oid": "oS"},
        {"k": "rect", "x": 60, "y": 50, "w": 20, "h": 20, "oid": "oQ"}]}]


@pytest.fixture
def pg(browser, tmp_path):  # noqa: F811
    decks = as_presentations([{"name": "talk", "slides": SLIDES}])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1500, "height": 900})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-item")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _annots(pg):
    at = pg.evaluate("SemApp.deckState().slide")
    return pg.evaluate("SemApp.deckPres().slides")[at]["annots"]


def _rows(pg):
    return next(a for a in _annots(pg) if a["k"] == "table")["rows"]


def _go(pg, i):
    pg.evaluate(f"SemApp.deckGo({i})")
    pg.wait_for_timeout(450)


def _rect(pg, css):
    return pg.evaluate(
        "(q=>{const e=[...document.querySelectorAll(q)].find(e=>"
        "e.getClientRects().length);if(!e) return null;"
        "const r=e.getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height]})", css)


def _item(i):
    return f'#deck-stage .annot-layer .an-item[data-idx="{i}"]'


def _click(pg, css, fx=.5, fy=.5, *, twice=False, shift=False):
    x, y, w, h = _rect(pg, css)
    if shift:
        pg.keyboard.down("Shift")
    (pg.mouse.dblclick if twice else pg.mouse.click)(x + w * fx, y + h * fy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _cell(pg, i, r, c):
    """A double-click, which types over what the cell holds. (A click in a
    selected table puts the caret among its words.)"""
    _click(pg, f'{_item(i)} [data-r="{r}"][data-c="{c}"]', twice=True)


def _keys(pg, *ks):
    for k in ks:
        pg.keyboard.press(k)
        pg.wait_for_timeout(300)


def _typing_in(pg):
    return pg.evaluate(
        "(()=>{const e=document.activeElement;"
        "return e&&e.isContentEditable?e.innerText:null})()")


def test_undo_from_a_new_cell_takes_back_the_last_one(pg):
    _cell(pg, 2, 0, 0)
    pg.keyboard.type("one")
    _keys(pg, "Tab")
    pg.keyboard.type("two")
    _keys(pg, "Tab")
    assert _rows(pg)[0] == ["one", "two", "c"] and _typing_in(pg) == "c"
    # nothing typed here, so the step is the file's, and the keys go to the
    # cell it changed
    _keys(pg, "Control+z")
    assert _rows(pg)[0] == ["one", "b", "c"] and _typing_in(pg) == "b"
    _keys(pg, "Control+z")
    assert _rows(pg)[0] == ["a", "b", "c"] and _typing_in(pg) == "a"
    _keys(pg, "Control+y")
    assert _rows(pg)[0] == ["one", "b", "c"]
    # words typed in a cell are the cell's own to take back first, and come
    # again after a step too many
    _keys(pg, "Escape")
    _cell(pg, 2, 1, 1)
    pg.keyboard.type("mid")
    _keys(pg, "Control+z")
    assert _typing_in(pg) == "e" and _rows(pg)[0][0] == "one"
    _keys(pg, "Control+z")
    assert _rows(pg) == [["a", "b", "c"], ["d", "e", "f"]]
    _keys(pg, "Control+y", "Control+y")
    assert _rows(pg) == [["one", "b", "c"], ["d", "mid", "f"]]


def test_undo_in_an_open_box_goes_on_to_the_file(pg):
    _click(pg, _item(1))
    _keys(pg, "Delete")
    assert len(_annots(pg)) == 2
    _click(pg, _item(0), twice=True)
    _keys(pg, "Control+End")
    pg.keyboard.type(" more")
    _keys(pg, "Control+z")
    assert _typing_in(pg) == "Words" and len(_annots(pg)) == 2
    # nothing of the box's own is left: the rectangle comes back
    _keys(pg, "Control+z")
    assert len(_annots(pg)) == 3
    # and everything taken back is still ahead
    _keys(pg, "Control+y", "Control+y")
    assert len(_annots(pg)) == 2 and _annots(pg)[0]["text"] == "Words more"


def _look(pg):
    """The box's words as they are kept, with their bold and italic."""
    pg.evaluate("window.SemDeckFlush()")
    a = _annots(pg)[0]
    return a.get("html") or a["text"]


def test_a_look_taken_back_in_a_box_stays_taken_back(pg):
    _click(pg, _item(1))
    _keys(pg, "Delete")
    _click(pg, _item(0))
    pg.click("#rbn-tab-style")
    plain, bold = "Words", "<p><b>Words</b></p>"
    both = "<p><b><i>Words</i></b></p>"
    _click(pg, _item(0), twice=True)
    _keys(pg, "Control+a")
    _click(pg, "#fmt-bold")
    _click(pg, "#fmt-ital")
    assert _look(pg) == both
    _keys(pg, "Control+z")
    assert _look(pg) == bold
    _keys(pg, "Control+z")
    assert _look(pg) == plain and _typing_in(pg) == "Words"
    # what is left is the file's: the rectangle, and no bold on the way to it
    _keys(pg, "Control+z")
    assert _look(pg) == plain and len(_annots(pg)) == 3
    for want in (plain, bold, both):
        _keys(pg, "Control+y")
        assert _look(pg) == want and len(_annots(pg)) == 2
    # nor does a look come back after the box was left without it
    _keys(pg, "Escape", "Escape")
    _click(pg, _item(0), twice=True)
    _keys(pg, "Control+a")
    _click(pg, "#fmt-under")
    assert "<u>" in _look(pg)
    _keys(pg, "Control+z", "Escape", "Escape")
    assert _look(pg) == both
    _keys(pg, "Control+z")
    assert _look(pg) == bold


def test_the_undo_button_goes_with_the_words_being_typed(pg):
    def on():
        return pg.evaluate("['dc-undo','dc-redo'].map(i=>"
                           "!document.getElementById(i).disabled)")

    _click(pg, _item(0), twice=True)
    _keys(pg, "Control+End")
    assert on() == [False, False]
    pg.keyboard.type(" one")
    assert on() == [True, False]
    pg.wait_for_timeout(1100)             # a pause ends a step
    pg.keyboard.type(" two")
    pg.click("#dc-undo")
    assert _typing_in(pg) == "Words one" and on() == [True, True]
    pg.click("#dc-undo")
    assert _typing_in(pg) == "Words" and on() == [False, True]
    pg.click("#dc-redo")
    # typing goes on where it was, and ends what was still ahead
    pg.keyboard.type("!")
    assert _typing_in(pg) == "Words one!" and on() == [True, False]


@pytest.mark.parametrize("slide,at", [(0, 1), (4, 0)], ids=["shape", "slot"])
def test_a_shape_or_a_slot_is_what_it_was_with_its_words_undone(pg, slide, at):
    _go(pg, slide)
    was = _annots(pg)
    _click(pg, _item(len(was) - 1))
    _keys(pg, "Delete")
    less = _annots(pg)
    _click(pg, _item(at), twice=True)
    pg.keyboard.type("New words")
    _keys(pg, "Control+z")
    assert _typing_in(pg).strip() == ""
    # no press that does nothing between the words and the step before them
    _keys(pg, "Control+z")
    assert _annots(pg) == was
    _keys(pg, "Control+y")
    assert _annots(pg) == less
    _keys(pg, "Control+y")
    assert _annots(pg)[at]["text"] == "New words"


def test_a_slot_is_one_again_as_its_words_go(pg):
    """With a pause in the typing, and with nothing before it to undo."""
    _go(pg, 4)
    was = _annots(pg)
    _click(pg, _item(0), twice=True)
    pg.keyboard.type("New words")
    pg.wait_for_timeout(1000)
    assert "ph" in was[0] and "ph" not in _annots(pg)[0]
    _keys(pg, "Control+z")
    pg.wait_for_timeout(1000)
    assert _annots(pg) == was


def test_a_slip_is_put_right_as_a_cell_is_left(pg):
    _cell(pg, 2, 0, 0)
    pg.keyboard.type("teh")
    _keys(pg, "Tab")
    pg.keyboard.type("adn")
    _keys(pg, "Enter")
    assert _rows(pg)[0] == ["the", "and", "c"]
    # a word the caret is inside of is not ended there
    pg.keyboard.type("tehn")
    _keys(pg, "ArrowLeft", "Enter")
    assert _rows(pg)[1][1] == "tehn"


def test_escape_puts_back_what_the_eraser_took(pg):
    _go(pg, 1)
    was = _annots(pg)
    # from its own tab, where the pen's controls are
    pg.locator(".rbn-tabs button", has_text="Insert").first.click()
    pg.locator("#dc-draw").click()
    pg.wait_for_timeout(300)
    pg.select_option("#pen-brush", "eraser")
    a, b = _rect(pg, _item(0)), _rect(pg, _item(1))
    mid = [a[0] + a[2] / 2, a[1] + a[3] / 2]
    far = [b[0] + b[2] * .85, b[1] + b[3] * .85]
    last = [b[0] + b[2] * .15, b[1] + b[3] * .85]

    def rub(esc):
        pg.mouse.move(mid[0] - 40, mid[1])
        pg.mouse.down()
        pg.mouse.move(*mid, steps=4)
        pg.mouse.move(*far, steps=8)
        assert len(_annots(pg)) < 3
        if esc:
            pg.keyboard.press("Escape")
            assert _annots(pg) == was
        pg.mouse.move(*last, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(300)

    rub(True)
    assert _annots(pg) == was
    rub(False)
    assert [a["oid"] for a in _annots(pg)] == ["o3"]
    _keys(pg, "Control+z")
    assert _annots(pg) == was


def _gap(pg):
    f, c = _rect(pg, _item(0)), _rect(pg, _item(1))
    return c[1] - (f[1] + f[3])


def test_a_caption_stays_under_its_figure_as_it_turns(pg):
    _go(pg, 2)
    gap, y = _gap(pg), _annots(pg)[1]["y"]
    assert gap > 0
    _click(pg, _item(0), fy=.3)
    for _ in range(6):
        pg.keyboard.press("Alt+ArrowRight")
    pg.wait_for_timeout(300)
    assert _annots(pg)[0]["rot"] == 90
    assert _gap(pg) == pytest.approx(gap, abs=3)
    # each turn and the caption's move are one step
    for _ in range(6):
        _keys(pg, "Control+z")
    assert "rot" not in _annots(pg)[0] and _annots(pg)[1]["y"] == y
    # the turning grip, let go a quarter of the way round
    _click(pg, _item(0), fy=.3)
    gx, gy, gw, gh = _rect(pg, "#deck-stage .an-item.sel .an-rotate,"
                               "#deck-stage .an-rotate")
    x, top, w, h = _rect(pg, _item(0))
    pg.mouse.move(gx + gw / 2, gy + gh / 2)
    pg.mouse.down()
    pg.mouse.move(x + w / 2 + 250, top + h / 2, steps=8)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert _annots(pg)[0]["rot"] == pytest.approx(90, abs=1)
    assert _gap(pg) == pytest.approx(gap, abs=3)


def test_the_frame_goes_round_a_turned_object(pg):
    _go(pg, 2)
    _click(pg, _item(0), fy=.3)
    for _ in range(6):
        pg.keyboard.press("Alt+ArrowRight")
    pg.wait_for_timeout(300)
    _click(pg, _item(2), shift=True)
    fx, fy, fw, fh = _rect(pg, "#deck-stage .an-selframe")
    x, y, w, h = _rect(pg, _item(0))
    assert fy <= y + 2 and fy + fh >= y + h - 2
    assert fx + fw == pytest.approx(x + w, abs=3)


def test_a_copy_of_a_pinned_object_lands_where_it_is_pasted(pg):
    _go(pg, 3)
    _click(pg, _item(0))
    _keys(pg, "Control+c")
    x, y, w, h = _rect(pg, "#deck-stage > .slide")
    at = [x + w * .3, y + h * .2]
    pg.mouse.click(*at, button="right")
    pg.wait_for_selector("#canvas-menu")
    xy = pg.evaluate(
        "(()=>{const b=[...document.querySelectorAll('#canvas-menu button')]"
        ".find(b=>b.textContent.indexOf('Paste here')>=0)"
        ".getBoundingClientRect();"
        "return [b.x+b.width/2,b.y+b.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)
    bx, by, bw, bh = _rect(pg, _item(2))
    assert [bx + bw / 2, by + bh / 2] == pytest.approx(at, abs=3)
    # and each plain paste is clear of the one before it
    _click(pg, _item(0))
    _keys(pg, "Control+c", "Control+v", "Control+v")
    n = [_rect(pg, _item(i))[:2] for i in (0, 3, 4)]
    assert len({tuple(round(v) for v in p) for p in n}) == 3


def _light(pg, i, word):
    """highlight a word of the open box with the mouse"""
    a, b, y = pg.evaluate(
        "(([q,t])=>{const w=document.createTreeWalker(document.querySelector("
        "q),4);let n;while((n=w.nextNode())){const k=n.data.indexOf(t);"
        "if(k<0) continue;const r=document.createRange();r.setStart(n,k);"
        "r.setEnd(n,k+t.length);const b=r.getBoundingClientRect();"
        "return [b.left+1,b.right-1,b.top+b.height/2]}})",
        [_item(i) + " .an-tx", word])
    pg.mouse.move(a, y)
    pg.mouse.down()
    pg.mouse.move((a + b) / 2, y, steps=4)
    pg.mouse.move(b, y, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(350)


def test_paint_style_carries_the_colour_of_plain_words(pg):
    _go(pg, 3)
    _click(pg, _item(1), twice=True)
    _light(pg, 1, "plain")
    pg.evaluate("document.querySelector('#hm-copylook').click()")
    pg.wait_for_timeout(200)
    _light(pg, 1, "red")
    _keys(pg, "Escape")
    got = _annots(pg)[1]
    assert got["text"] == "plain and red words"
    assert "color" not in got.get("html", "")


def test_a_bent_line_held_at_both_ends_does_not_turn(pg):
    _go(pg, 2)
    xy = pg.evaluate(
        "(()=>{const e=document.querySelector('#deck-stage .an-arrow-line"
        "[data-idx=\"4\"]');const q=e.getPointAtLength("
        "e.getTotalLength()/2),m=e.getScreenCTM();"
        "return [m.a*q.x+m.c*q.y+m.e,m.b*q.x+m.d*q.y+m.f]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    was = _annots(pg)[4]
    _keys(pg, "Alt+ArrowRight")
    assert _annots(pg)[4]["mid"] == was["mid"]
    assert "attached at both ends" in pg.evaluate(
        "document.body.innerText")
