# ruff: noqa: F811
"""Cropping, callouts, late pictures and a chart's numbers, in a browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_right_click_on_several_in_a_browser import item, middle, slides


def _deck(**k):
    return [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 20, "y": 20, "w": 40, "h": 40, "src": SQUARE,
         **k}]},
        {"layout": "blank", "sid": "s1", "annots": []}]


BOARD = {"name": "board", "kind": "starboard", "slides": [
    {"layout": "blank", "sid": "b0", "annots": [
        {"k": "text", "x": 30, "y": 40, "w": 20, "text": "Start"},
        {"k": "image", "x": 260, "y": 30, "w": 22.5, "h": 40,
         "src": SQUARE}]}]}


@pytest.fixture
def board(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": as_presentations([BOARD]), "open": [],
        "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    page.evaluate("SemApp.deckChoose('board')")
    page.wait_for_selector(".annot-layer .an-image")
    page.wait_for_timeout(1000)
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def objs(pg, n=0):
    return slides(pg)[n].get("annots", [])


def press(pg, css):
    pg.evaluate(f"document.querySelector({json.dumps(css)}).click()")
    pg.wait_for_timeout(400)


def spot(pg, i, fx, fy):
    """a place on an object, in parts of its box on the screen"""
    return pg.evaluate(
        "([c,x,y])=>{const r=document.querySelector(c)"
        ".getBoundingClientRect();return [r.x+r.width*x,r.y+r.height*y];}",
        [item(i), fx, fy])


def draw(pg, points):
    pg.mouse.move(*points[0])
    pg.mouse.down()
    for p in points[1:]:
        pg.mouse.move(p[0], p[1], steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(500)


def outline(pg, i=0):
    """Crop's Draw the crop yourself, on the object selected"""
    press(pg, "#fmt-crop-caret")
    pg.evaluate("[...document.querySelectorAll('.sh-menu .vw-opt,"
                ".sh-menu button')].find(b=>/Draw the crop yourself/"
                ".test(b.textContent)).click()")
    pg.wait_for_selector(".crop-lasso")


def test_a_crop_left_as_it_was_keeps_redo(open_deck):
    pg = open_deck(_deck())
    pg.mouse.click(*middle(pg, item(0)))
    pg.wait_for_timeout(300)
    x = objs(pg)[0]["x"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    moved = objs(pg)[0]["x"]
    assert moved > x
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert objs(pg)[0]["x"] == x
    pg.mouse.click(*middle(pg, item(0)))
    pg.wait_for_timeout(300)
    press(pg, "#fmt-crop")
    assert pg.evaluate("!!document.querySelector('.an-crop-ghost')")
    press(pg, "#fmt-crop")
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert objs(pg)[0]["x"] == moved


def test_undo_inside_a_crop_takes_the_last_trim_back(open_deck):
    pg = open_deck(_deck(w=22.5))
    pg.mouse.click(*middle(pg, item(0)))
    pg.wait_for_timeout(300)
    press(pg, "#fmt-crop")

    def trim(side, dx):
        x, y = middle(pg, f".annot-layer .an-crop-{side}")
        draw(pg, [[x, y], [x + dx, y]])

    trim("l", 50)
    assert objs(pg)[0]["crop"]["l"] > 5
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    # still trimming, the whole picture under its handles
    trim("r", -50)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    a = objs(pg)[0]
    # the trim undone is not in the finished crop
    assert a["win"]["x"] == pytest.approx(0, abs=.5)
    assert a["x"] == pytest.approx(20, abs=.2)
    assert 0 < a["win"]["w"] < 95
    assert a["w"] == pytest.approx(22.5 * a["win"]["w"] / 100, abs=.2)


def test_crop_on_a_drawn_outline_draws_it_again(open_deck):
    path = [[10, 20], [60, 20], [60, 80], [10, 80]]
    pg = open_deck(_deck(crop={"path": path}))
    pg.mouse.click(*spot(pg, 0, .4, .5))
    pg.wait_for_timeout(300)
    press(pg, "#fmt-crop")
    # an outline has no edges to drag, so there are no handles
    assert pg.evaluate("[!!document.querySelector('.crop-lasso'),"
                       "!!document.querySelector('.an-crop-ghost')]") == [
                           True, False]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.evaluate("!!document.querySelector('.crop-lasso')")
    assert objs(pg)[0]["crop"] == {"path": path}


def test_a_file_window_cancelled_leaves_insert_image_as_it_was(open_deck):
    """An empty frame asks for a picture and the file window is cancelled:
    Insert > Image opens its pop-up after it, not the file window again."""
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "cell", "x": 5, "y": 5, "w": 40, "h": 50, "ref": None},
        {"k": "image", "x": 76, "y": 70, "w": 10, "h": 17.78,
         "src": SQUARE}]}])
    pg.evaluate("()=>{window.showOpenFilePicker=()=>Promise.reject("
                "new DOMException('cancelled','AbortError'));}")
    pg.mouse.click(*middle(pg, ".annot-layer .an-cellpick"))
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "/A picture from this computer/.test(b.textContent)"
                "&&b.getClientRects().length).click()")
    pg.wait_for_timeout(400)
    press(pg, "#rbn-tab-images")
    press(pg, "#et-image")
    pg.wait_for_selector("#pic-src:not([hidden])", timeout=4000)


def test_an_outline_on_a_mirrored_picture_keeps_what_was_drawn_round(
        open_deck):
    pg = open_deck(_deck(flipH=1))
    pg.mouse.click(*middle(pg, item(0)))
    pg.wait_for_timeout(300)
    outline(pg)
    # round the left quarter as it is seen: the right of the picture itself
    draw(pg, [spot(pg, 0, *p) for p in
              ((.05, .1), (.25, .1), (.25, .9), (.05, .9))])
    path = objs(pg)[0]["crop"]["path"]
    assert min(p[0] for p in path) == pytest.approx(75, abs=2)
    assert max(p[0] for p in path) == pytest.approx(95, abs=2)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert "crop" not in objs(pg)[0]


def test_a_callout_box_can_be_let_go_past_the_slides_edge(open_deck):
    pg = open_deck(_deck(x=60))
    pg.mouse.click(*middle(pg, item(0)))
    pg.wait_for_timeout(300)
    press(pg, "#fmt-zoomcall")
    edge = pg.evaluate("document.querySelector('.annot-layer')"
                       ".getBoundingClientRect().right")
    a, b = spot(pg, 0, .5, .25), spot(pg, 0, .9, .75)
    draw(pg, [a, b, [edge + 12, b[1]]])
    assert not pg.evaluate("!!document.querySelector('.crop-lasso')")
    made = [o for o in objs(pg) if o.get("win")]
    assert len(made) == 1
    win = made[0]["win"]
    assert [win["x"], win["y"], win["w"], win["h"]] == pytest.approx(
        [50, 25, 50, 50], abs=2)


def test_a_picture_far_out_on_a_board_is_cropped_and_called_out(board):
    pg = board
    pg.keyboard.press("End")
    pg.wait_for_timeout(900)
    pg.mouse.click(*middle(pg, item(1)))
    pg.wait_for_timeout(400)
    was = middle(pg, item(1))
    outline(pg, 1)
    draw(pg, [spot(pg, 1, *p) for p in
              ((.1, .1), (.6, .1), (.6, .8), (.1, .8))])
    # drawn, and the board is where it was
    assert middle(pg, item(1)) == pytest.approx(was, abs=1)
    path = objs(pg)[1]["crop"]["path"]
    assert min(p[0] for p in path) == pytest.approx(10, abs=2)
    assert max(p[0] for p in path) == pytest.approx(60, abs=2)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    pg.mouse.click(*middle(pg, item(1)))
    pg.wait_for_timeout(400)
    press(pg, "#fmt-zoomcall")
    # its hint is in view, not back at the starting frame
    hint = middle(pg, ".crop-lasso .cl-hint")
    assert 0 < hint[0] < 1320 and 0 < hint[1] < 800, hint
    draw(pg, [spot(pg, 1, .2, .2), spot(pg, 1, .7, .7)])
    assert [o["win"]["w"] for o in objs(pg) if o.get("win")] == [
        pytest.approx(50, abs=2)]


def _from_web(pg, address):
    press(pg, "#rbn-tab-images")
    press(pg, "#et-image")
    pg.wait_for_selector("#pic-src:not([hidden])")
    press(pg, "#pic-src [data-src=web]")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", address)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)


def test_a_slow_picture_goes_on_the_slide_it_was_asked_for(open_deck):
    pg = open_deck(_deck())
    held: list = []
    pg.route("https://pictures.example/**", lambda rt: held.append(rt))
    _from_web(pg, "https://pictures.example/late.png")
    for _ in range(20):
        if held:
            break
        pg.wait_for_timeout(100)
    pg.evaluate("document.querySelectorAll('.film-row')[1].click()")
    pg.wait_for_timeout(400)
    held[0].fulfill(status=200, body=base64.b64decode(SQUARE.split(",")[1]),
                    headers={"Content-Type": "image/png",
                             "Access-Control-Allow-Origin": "*"})
    pg.wait_for_function("window.SemDeckParse(window.SemDeckFileHtml())"
                         ".presentations[0].slides[0].annots.length>1",
                         timeout=8000)
    assert objs(pg, 1) == []
    assert [o["k"] for o in objs(pg, 0)] == ["image", "image"]
    # one step back takes it away again
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert len(objs(pg, 0)) == 1


def test_an_address_that_is_no_picture_places_nothing(open_deck):
    pg = open_deck(_deck())
    pg.route("https://pictures.example/**", lambda rt: rt.fulfill(
        status=200, body="<!doctype html><p>A page</p>",
        headers={"Content-Type": "text/html",
                 "Access-Control-Allow-Origin": "*"}))
    _from_web(pg, "https://pictures.example/a-page")
    pg.wait_for_function("/No picture could be read/.test("
                         "document.body.innerText)", timeout=8000)
    assert len(objs(pg, 0)) == 1


def test_apply_with_the_same_numbers_keeps_a_charts_table(open_deck):
    chart = {"k": "chart", "x": 10, "y": 10, "w": 50, "h": 50, "ct": "bar",
             "cats": ["North", "South"], "ref": "sites::1",
             "series": [{"name": "Sites", "ys": [3, 5]}]}
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        chart, {"k": "image", "x": 76, "y": 70, "w": 10, "h": 17.78,
                "src": SQUARE}]}])
    assert objs(pg)[0].get("ref") == "sites::1"

    def numbers(value=None):
        pg.mouse.click(*middle(pg, item(0)), button="right")
        pg.wait_for_timeout(400)
        pg.evaluate("[...document.querySelectorAll('#canvas-menu button')]"
                    ".find(b=>/Edit numbers/.test(b.textContent)).click()")
        pg.wait_for_selector("#chart-data")
        if value:
            pg.fill('#chart-data input[data-r="1"][data-c="1"]', value)
        pg.evaluate("[...document.querySelectorAll('#chart-data button')]"
                    ".find(b=>b.textContent.trim()==='Apply').click()")
        pg.wait_for_timeout(500)

    numbers()
    assert objs(pg)[0].get("ref") == "sites::1"
    numbers("9")
    assert "ref" not in objs(pg)[0]
