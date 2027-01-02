"""Layout ideas, Match slide and Change layout keep a locked object where it is
and put one pinned to a corner where they mean to, and Match keeps hold of what
it copies. Replace all and All text leave a locked object's words. In Chromium
against the real app server.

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

PIC = {"k": "image", "src": PNG}
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 60, "size": 6,
         "text": "Big heading", "oid": "o1"},
        {**PIC, "x": 2, "y": 3, "w": 30, "h": 35, "anch": "br", "oid": "o2"},
        {"k": "text", "x": 5, "y": 30, "w": 35, "size": 3,
         "text": "Some body words that say a thing", "oid": "o3"},
        {**PIC, "x": 50, "y": 60, "w": 8, "h": 8, "lock": 1, "oid": "o4"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "style": "h1", "x": 20, "y": 50, "w": 40, "size": 5,
         "text": "Heading two", "oid": "o5"},
        {**PIC, "x": 10, "y": 5, "w": 20, "h": 20, "oid": "o6"}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "text", "style": "h1", "x": 0, "y": 6, "w": 60, "size": 6,
         "anch": "tc", "text": "Heading one", "oid": "o7"},
        {**PIC, "x": 2, "y": 3, "w": 30, "h": 35, "anch": "br",
         "oid": "o8"}]},
    {"layout": "blank", "sid": "s3", "annots": [
        {"k": "text", "style": "h1", "x": 0, "y": 80, "w": 60, "size": 5,
         "anch": "tc", "text": "Heading words", "oid": "o9"},
        {**PIC, "x": 50, "y": 60, "w": 8, "h": 8, "lock": 1,
         "oid": "oa"}]},
    {"layout": "blank", "sid": "s4", "annots": [
        {"k": "rect", "x": 10, "y": 10, "w": 20, "h": 20, "fill": 1,
         "fillc": "#aa0000", "oid": "ob"},
        {"k": "rect", "x": 50, "y": 50, "w": 20, "h": 20, "fill": 1,
         "fillc": "#00aa00", "oid": "oc"}]},
    {"layout": "blank", "sid": "s5", "annots": [
        {"k": "text", "x": 4, "y": 6, "w": 30, "size": 3, "anch": "br",
         "text": "Pinned words", "oid": "od"},
        {"k": "text", "x": 10, "y": 10, "w": 30, "size": 3, "lock": 1,
         "text": "Locked words", "oid": "oe"}]}]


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


def _keys(pg, *ks):
    for k in ks:
        pg.keyboard.press(k)
        pg.wait_for_timeout(300)


def _place(pg, i):
    """an object's place on the slide, in per cent of it"""
    sx, sy, sw, sh = _rect(pg, "#deck-stage > .slide")
    x, y, w, h = _rect(pg, _item(i))
    return [(x - sx) / sw * 100, (y - sy) / sh * 100,
            w / sw * 100, h / sh * 100]


def _click(pg, css):
    x, y, w, h = _rect(pg, css)
    pg.mouse.click(x + w / 2, y + h / 2)
    pg.wait_for_timeout(300)


def _press(pg, css, words=""):
    """a real click on a control that shows"""
    xy = pg.evaluate(
        "(([q,t])=>{const e=[...document.querySelectorAll(q)].find(e=>"
        "e.getClientRects().length&&e.textContent.includes(t));"
        "e.scrollIntoView({block:'nearest'});"
        "const r=e.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", [css, words])
    pg.mouse.click(*xy)
    pg.wait_for_timeout(600)


def _design(pg):
    pg.evaluate("document.querySelector('[data-tab=\"design\"]').click()")
    pg.wait_for_timeout(400)


def test_layout_ideas_leave_a_locked_object_and_place_a_pinned_one(pg):
    was, pin = _place(pg, 3), _place(pg, 1)
    _design(pg)
    _press(pg, "#hm-lay-ideas")
    _press(pg, "#lay-ideas .li-card", "Normal")
    assert _place(pg, 3) == pytest.approx(was, abs=.5)
    end, foot = sum(pin[::2]), sum(pin[1::2])
    x, y, w, h = _place(pg, 1)
    # clear of the words beside it, in the corner it was pinned in
    assert x > sum(_place(pg, 2)[::2]) - .5
    assert (x + w, y + h) == pytest.approx((end, foot), abs=.5)
    assert _annots(pg)[1]["anch"] == "br"


def test_match_slide_takes_the_place_of_a_pinned_object(pg):
    _go(pg, 2)
    model = [_place(pg, 0), _place(pg, 1)]
    _go(pg, 1)
    _design(pg)
    _press(pg, "#hm-match")
    _press(pg, "#match-menu button", "Heading one")
    assert _place(pg, 0) == pytest.approx(model[0], abs=.5)
    assert _place(pg, 1) == pytest.approx(model[1], abs=.5)


def test_a_new_layout_leaves_a_locked_object_and_fills_its_slots(pg):
    _go(pg, 3)
    was = _place(pg, 1)
    _design(pg)
    _press(pg, "#lay-btn")
    _press(pg, "#lay-menu button", "Title + panel")
    got = {a.get("oid"): (i, a) for i, a in enumerate(_annots(pg))}
    assert _place(pg, got["oa"][0]) == pytest.approx(was, abs=.5)
    at, title = got["o9"]
    assert "anch" not in title
    assert _place(pg, at)[:1] == pytest.approx([title["x"]], abs=.5)


def _thumb(pg, i, *, menu=False):
    css = f'#film-list .film-row[data-idx="{i}"]'
    pg.evaluate("(q=>document.querySelector(q)"
                ".scrollIntoView({block:'nearest'}))", css)
    x, y, w, h = _rect(pg, css)
    pg.mouse.click(x + w / 2, y + h / 2, button="right" if menu else "left")
    pg.wait_for_timeout(600)


def test_match_slide_keeps_its_model_when_a_slide_before_it_goes(pg):
    _go(pg, 2)
    _design(pg)
    _press(pg, "#hm-match")
    _press(pg, "#match-menu button",
           "Copy this layout to other slides")
    _thumb(pg, 0, menu=True)
    _press(pg, "#film-menu button", "Delete")
    assert "like slide 2" in pg.evaluate(
        "document.querySelector('#matchbar').innerText")
    _thumb(pg, 0)
    slides = pg.evaluate("SemApp.deckPres().slides")
    assert [s["sid"] for s in slides] == ["s1", "s2", "s3", "s4", "s5"]
    head = slides[0]["annots"][0]
    assert [head["text"], head["anch"], head["x"], head["y"]] \
        == ["Heading two", "tc", 0, 6]


def test_match_takes_the_look_of_the_copied_slide_you_are_on(pg):
    """its objects have the ids of the first slide's until it is saved"""
    _go(pg, 4)
    _thumb(pg, 4, menu=True)
    _press(pg, "#film-menu button", "Duplicate")
    _click(pg, _item(0))
    pg.evaluate("document.querySelector('#fmt-op').value='40';"
                "document.querySelector('#fmt-op').dispatchEvent("
                "new Event('input',{bubbles:true}));"
                "document.querySelector('#fmt-op').dispatchEvent("
                "new Event('change',{bubbles:true}))")
    pg.wait_for_timeout(400)
    look = _annots(pg)[0].get("op")
    assert look and look != 100
    pg.evaluate("document.querySelector('#fmt-match').click()")
    pg.wait_for_timeout(300)
    _click(pg, _item(1))
    assert _annots(pg)[1].get("op") == look


def test_replace_all_leaves_the_words_of_a_locked_object(pg):
    _go(pg, 5)
    pg.keyboard.press("Control+f")
    pg.wait_for_selector("#find-pop:not([hidden])")
    pg.fill("#find-q", "words")
    pg.fill("#find-r", "terms")
    _press(pg, "#find-repall")
    assert [a["text"] for a in _annots(pg)] == ["Pinned terms", "Locked words"]


def test_all_text_shows_the_place_of_a_pinned_box(pg):
    _go(pg, 5)
    was = _place(pg, 0)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.textContent.trim()==='All text').click()")
    pg.wait_for_selector("#atx-t")
    rows = pg.evaluate(
        "[...document.querySelectorAll('.atx-row')].filter(r=>"
        "/(Pinned|Locked) words/.test(r.textContent)).map(r=>"
        "[r.querySelector('.atx-w').isContentEditable,"
        "[...r.querySelectorAll('input[type=number]')].map(i=>+i.value)])")
    assert [r[0] for r in rows] == [True, False]
    # in millimetres of a page 338.7 by 190.5
    assert rows[0][1][1:3] == pytest.approx(
        [was[0] * 3.387, was[1] * 1.905], abs=2)
    xy = pg.evaluate(
        "(()=>{const r=[...document.querySelectorAll('.atx-row')].find(r=>"
        "/Pinned words/.test(r.textContent));"
        "const i=r.querySelectorAll('input[type=number]')[1];"
        "i.scrollIntoView({block:'center'});"
        "const b=i.getBoundingClientRect();"
        "return [b.x+b.width/2,b.y+b.height/2]})()")
    pg.mouse.click(*xy, click_count=3)
    pg.keyboard.type("68")
    _keys(pg, "Enter", "Escape")
    assert _place(pg, 0)[:2] == pytest.approx([68 / 3.387, was[1]], abs=.5)
