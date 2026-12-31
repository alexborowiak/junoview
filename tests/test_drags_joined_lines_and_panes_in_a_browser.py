"""Work on a slide with the mouse and the keys, in Chromium against the real
app server: a press in a pane straight after typing in it, Escape in the
middle of a drag, a line joined to boxes, and what a selection goes on
meaning when slides and objects come and go.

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


def _box(x, y, text, **more):
    return {"k": "text", "shape": "rect", "x": x, "y": y, "w": 14, "h": 14,
            "fh": 14, "size": 2.6, "text": text, "color": "#39a9c0",
            "sw": 2, **more}


# The line's stored ends are where it was first drawn: both boxes have been
# moved since, and it is drawn between them.
JOINED = [_box(40, 40, "A", oid="oA"), _box(70, 10, "B", oid="oB"),
          {"k": "arrow", "x1": 5, "y1": 90, "x2": 12, "y2": 90, "sw": 3,
           "c1": {"i": 0}, "c2": {"i": 1}, "oid": "oL"}]
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": JOINED},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "table", "x": 6, "y": 10, "w": 50, "h": 40, "thead": 1,
         "grid": 1, "rows": [["Site", "Share"], ["North", "1,5"],
                             ["South", "2,5"], ["East", "4,0"]]}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "chart", "ct": "bar", "x": 6, "y": 12, "w": 50, "h": 55,
         "rows": [["", "n"], ["a", 1], ["b", 3], ["c", 2]]}]},
    {"layout": "blank", "sid": "s3", "annots": [
        {"k": "image", "x": 5 + 30 * i, "y": 12, "w": 22, "h": 22,
         "src": PNG, "alt": w} for i, w in enumerate(("One", "Two"))]
        + [{"k": "text", "x": 5, "y": 60, "w": 50, "h": 12, "size": 3,
            "text": "All bold words", "html": "<p><b>All bold words</b></p>"},
           _box(70, 60, "C", color="#ff0000", sw=6, oid="oC")]},
    {"layout": "blank", "sid": "s4", "annots": [
        _box(10, 12, "D"), _box(50, 42, "E")]},
    {"layout": "blank", "sid": "s5", "annots": [
        _box(5 + 20 * i, 5, w, grp=1) for i, w in enumerate("FGH")]
        + [_box(8, 40, "I"), _box(50, 62, "J"),
           {"k": "rect", "shape": "roundRect", "x": 76, "y": 50, "w": 18,
            "h": 30, "sw": 3, "color": "#39a9c0", "adj": {"adj": 20000}}]}]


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
    ctx = browser.new_context(viewport={"width": 1600, "height": 950})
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


def _slides(pg):
    return pg.evaluate("SemApp.deckPres().slides")


def _annots(pg):
    at = pg.evaluate("SemApp.deckState().slide")
    return _slides(pg)[at]["annots"]


def _go(pg, i):
    pg.evaluate(f"SemApp.deckGo({i})")
    pg.wait_for_timeout(450)


def _rect(pg, css):
    return pg.evaluate(
        "(q=>{const e=[...document.querySelectorAll(q)].find(e=>e.offsetWidth"
        "||e.getClientRects().length);if(!e) return null;"
        "e.scrollIntoView({block:'nearest'});"
        "const r=e.getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height]})", css)


def _mid(pg, css):
    x, y, w, h = _rect(pg, css)
    return [x + w / 2, y + h / 2]


def _item(i):
    return f'#deck-stage .annot-layer .an-item[data-idx="{i}"]'


def _pick(pg, i, *, shift=False):
    x, y, w, h = _rect(pg, _item(i))
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(x + min(w / 2, w - 6), y + h / 2)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _line(pg, i):
    """a real press halfway along a line"""
    xy = pg.evaluate(
        "(i=>{const e=document.querySelector('#deck-stage .an-arrow-line"
        "[data-idx=\"'+i+'\"]');const q=e.getPointAtLength("
        "e.getTotalLength()/2),m=e.getScreenCTM();"
        "return [m.a*q.x+m.c*q.y+m.e,m.b*q.x+m.d*q.y+m.f]})", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)


def _drawn(pg, i):
    d = pg.evaluate(
        "(i=>document.querySelector('#deck-stage .an-arrow-line"
        "[data-idx=\"'+i+'\"]').getAttribute('d'))", i)
    return [round(float(v)) for v in
            d.replace("M", " ").replace("L", " ").split()]


def _press(pg, words, box):
    """a real press on the button of `box` with these words"""
    xy = pg.evaluate(
        "(([w,q])=>{const b=[...document.querySelectorAll(q+' button')].find("
        "e=>e.textContent.trim()===w&&e.offsetWidth);if(!b) return null;"
        "b.scrollIntoView({block:'nearest'});"
        "const r=b.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", [words, box])
    assert xy, words
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)


def _do(pg, css):
    """a control reached by its id, wherever the ribbon has folded it"""
    pg.evaluate("(q=>document.querySelector(q).click())", css)
    pg.wait_for_timeout(350)


# ------------------------------------------------ a press after typing


def test_a_press_in_the_columns_pane_lands(pg):
    _go(pg, 1)
    _pick(pg, 0)
    _do(pg, "#fmt-table")
    _press(pg, "Share", "#tablepane")
    _press(pg, "Sum", "#tablepane")
    assert _annots(pg)[0]["calc"][1] == "sum"
    # "1,5" is one and a half, so the total is 8, not 80
    foot = pg.evaluate("document.querySelector('#deck-stage .an-table')"
                       ".innerText")
    assert "8.0" in foot and "80" not in foot, foot
    # typed, then a button pressed straight from the box: both are kept
    pg.mouse.click(*_mid(pg, "#tablepane-body .tp-in"))
    pg.keyboard.type("2")
    _press(pg, "Mean", "#tablepane")
    a = _annots(pg)[0]
    assert a["ctype"][1]["dp"] == 2 and a["calc"][1] == "mean", a


def test_a_press_in_the_chart_pane_lands_after_typing(pg):
    _go(pg, 2)
    _pick(pg, 0)
    if not _rect(pg, "#chartpane-body input"):
        _do(pg, "#fmt-chart")
    pg.mouse.click(*_mid(pg, "#chartpane-body input[type=text]"))
    pg.keyboard.type("My title")
    _press(pg, "Line", "#chartpane")
    a = _annots(pg)[0]
    assert a["ct"] == "line" and "My title" in json.dumps(a), a


# ------------------------------------------------ Escape during a drag


def _escaped(pg, x1, y1, x2, y2, held=None):
    """dragged there, Escape with the button still down, moved on, let go"""
    before = json.dumps(_annots(pg))
    if held:
        pg.keyboard.down(held)
    pg.mouse.move(x1, y1)
    pg.mouse.down()
    pg.mouse.move((x1 + x2) / 2, (y1 + y2) / 2, steps=4)
    pg.mouse.move(x2, y2, steps=4)
    pg.wait_for_timeout(60)
    moved = json.dumps(_annots(pg)) != before
    pg.keyboard.press("Escape")
    pg.mouse.move(x2 + 25, y2 + 15, steps=3)
    pg.mouse.up()
    if held:
        pg.keyboard.up(held)
    pg.wait_for_timeout(350)
    return moved, json.dumps(_annots(pg)) == before


def test_escape_puts_back_what_a_drag_was_doing(pg):
    _go(pg, 4)
    _pick(pg, 0)
    x, y, w, h = _rect(pg, _item(0))
    cx, cy = x + w / 2, y + h * .8
    assert _escaped(pg, cx, cy, cx + 90, cy + 60) == (True, True)
    # still selected, and an ordinary drag still works
    r = _mid(pg, "#deck-stage .annot-layer .an-resize.an-rs-se")
    assert _escaped(pg, *r, r[0] + 70, r[1] + 50) == (True, True)
    assert _escaped(pg, cx, cy, cx + 90, cy + 60, "Alt") == (True, True)
    assert len(_annots(pg)) == 2
    _pick(pg, 1, shift=True)
    r = _mid(pg, "#deck-stage .an-selframe .an-rs-se")
    assert _escaped(pg, *r, r[0] - 90, r[1] - 60) == (True, True)
    _go(pg, 0)
    _line(pg, 2)
    e = _mid(pg, "#deck-stage .an-endpt-2")
    assert _escaped(pg, *e, e[0] - 120, e[1] + 160) == (True, True)
    assert _annots(pg)[2]["c2"] == {"i": 1}


# ------------------------------------------------ a line joined to boxes


def test_a_joined_line_counts_where_it_is_drawn(pg):
    _go(pg, 0)
    was = _drawn(pg, 2)
    _pick(pg, 0)
    pg.keyboard.press("Control+a")
    pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#fmt-align-menu button')]"
                ".find(b=>/Align left edges/.test(b.textContent)).click()")
    pg.wait_for_timeout(350)
    a = _annots(pg)
    assert [round(a[0]["x"]), round(a[1]["x"])] == [40, 40], a
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(350)
    assert _drawn(pg, 2) == was
    # copied by itself to another slide, it lands where it was seen
    pg.keyboard.press("Escape")
    _line(pg, 2)
    pg.keyboard.press("Control+c")
    _go(pg, 4)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    b = _annots(pg)[-1]
    assert b["k"] == "arrow" and "c1" not in b and "c2" not in b
    assert _drawn(pg, len(_annots(pg)) - 1) == was


def test_what_a_joined_line_cannot_change_looks_off(pg):
    _line(pg, 2)
    _do(pg, "#rbn-tab-object")
    for css in ("#rb-len", "#rb-rot", "#rb-rot-dn", "#rb-rot-up"):
        off, seen = pg.evaluate(
            "(q=>{const e=document.querySelector(q);"
            "return [e.disabled,+getComputedStyle(e).opacity]})", css)
        assert off and seen < .6, (css, off, seen)


def test_a_line_stays_put_when_what_it_joins_is_hidden(pg):
    _go(pg, 0)
    pg.evaluate("(()=>{const p=document.querySelector('#selpane');"
                "if(!p||p.hidden) document.querySelector("
                "'[data-pane=selpane]').click();})()")
    pg.wait_for_timeout(600)
    was = _drawn(pg, 2)   # (the pane has made the slide smaller)
    xy = pg.evaluate(
        "(()=>{const r=[...document.querySelectorAll('#selpane .sp-row')]"
        ".find(e=>/B/.test(e.textContent)&&!/Arrow/.test(e.textContent));"
        "const b=[...r.querySelectorAll('button')].find(b=>"
        "/^Hide/.test(b.title+(b.getAttribute('aria-label')||'')));"
        "const q=b.getBoundingClientRect();"
        "return [q.x+q.width/2,q.y+q.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)
    assert [x.get("hide") for x in _annots(pg)] == [None, 1, None]
    now = _drawn(pg, 2)
    assert len(now) == len(was)
    assert all(abs(now[k] - was[k]) <= 1 for k in range(len(was)))


def test_a_pasted_line_keeps_its_box_not_its_number(pg):
    _go(pg, 0)
    _line(pg, 2)
    pg.keyboard.press("Control+c")
    pg.keyboard.press("Escape")
    _pick(pg, 0)
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    a = _annots(pg)
    assert [x.get("text") for x in a] == ["B", None, None]
    assert "c1" not in a[2] and a[2]["c2"] == {"i": 0}, a[2]


# ------------------------------------------------ slides coming and going


def test_the_open_slide_stays_open_when_another_is_deleted(pg):
    _go(pg, 3)
    _pick(pg, 3)
    pg.mouse.click(*_mid(pg, '.film-row[data-idx="0"]'), button="right")
    pg.wait_for_timeout(300)
    _press(pg, "DeleteDel", ".sh-menu:not([hidden])")
    pg.wait_for_timeout(400)
    s = _slides(pg)
    at = pg.evaluate("SemApp.deckState().slide")
    assert len(s) == 5 and s[at]["sid"] == "s3" and at == 2
    # the open one deleted: nothing of the slide now open is selected, so
    # Delete takes nothing of its
    _do(pg, "#hm-delslide")
    pg.wait_for_timeout(400)
    assert [x["sid"] for x in _slides(pg)] == ["s1", "s2", "s4", "s5"]
    assert pg.evaluate("document.querySelectorAll("
                       "'#deck-stage .an-item.sel').length") == 0
    assert pg.evaluate("document.querySelector('#hm-copylook').disabled")


def test_match_keeps_its_model_when_a_slide_goes(pg):
    _go(pg, 3)
    _pick(pg, 3)
    _do(pg, "#fmt-match")
    pg.mouse.click(*_mid(pg, '.film-row[data-idx="0"]'), button="right")
    pg.wait_for_timeout(300)
    _press(pg, "DeleteDel", ".sh-menu:not([hidden])")
    pg.mouse.click(*_mid(pg, '.film-row[data-idx="3"]'))
    pg.wait_for_timeout(450)
    _pick(pg, 1)
    assert _annots(pg)[1]["sw"] == 6, _annots(pg)[1]


def test_match_shows_which_of_several_is_the_model(pg):
    _go(pg, 4)
    _pick(pg, 0)
    _pick(pg, 1, shift=True)
    _do(pg, "#fmt-match")
    assert pg.evaluate(
        "[...document.querySelectorAll('#deck-stage .an-item.sel')]"
        ".map(e=>e.dataset.idx)") == ["1"]


def test_a_layout_match_says_what_it_did(pg):
    _go(pg, 5)
    _pick(pg, 3)
    _pick(pg, 4, shift=True)
    _do(pg, "#fmt-match-caret")
    pg.evaluate(
        "[...document.querySelectorAll('button')].find(b=>b.textContent"
        ".trim().startsWith('Arrange these like a group')&&b.offsetWidth)"
        ".click()")
    pg.wait_for_timeout(300)
    _pick(pg, 0)
    said = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert said.startswith("2 laid out like the 3 you clicked"), said
    a = _annots(pg)
    assert a[3]["y"] == pytest.approx(a[4]["y"], abs=0.1), a


def test_the_corners_box_shows_the_corner_it_has(pg):
    _go(pg, 5)
    _pick(pg, 5)
    _do(pg, "#rbn-tab-object")
    was = pg.evaluate("document.querySelector('#fmt-rad').value")
    pg.mouse.click(*_mid(pg, "#fmt-rad"))
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Delete")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert was == "20"
    assert pg.evaluate("document.querySelector('#fmt-rad').value") == was
    assert _annots(pg)[5]["adj"] == {"adj": 20000}


# ------------------------------------------------ words, one for several


def test_one_alt_text_for_several_asks_first(pg):
    _go(pg, 3)
    _pick(pg, 0)
    _pick(pg, 1, shift=True)
    _do(pg, "#fmt-alt")
    ask = pg.evaluate("[document.querySelector('.ask-dlg').innerText,"
                      "document.querySelector('#ask-area').value]")
    assert "Alt text for 2 pictures" in ask[0] and ask[1] == "", ask
    # set as it opened: each keeps its own words
    pg.mouse.click(*_mid(pg, "#ask-ok"))
    pg.wait_for_timeout(300)
    assert [x.get("alt") for x in _annots(pg)[:2]] == ["One", "Two"]
    _do(pg, "#fmt-alt")
    pg.keyboard.type("Both")
    pg.mouse.click(*_mid(pg, "#ask-ok"))
    pg.wait_for_timeout(300)
    assert [x.get("alt") for x in _annots(pg)[:2]] == ["Both", "Both"]


def test_bold_on_a_box_reaches_words_bold_themselves(pg):
    _go(pg, 3)
    _pick(pg, 2)
    lit = "document.querySelector('#fmt-bold').getAttribute('aria-pressed')"
    assert pg.evaluate(lit) == "true"
    pg.keyboard.press("Control+b")
    pg.wait_for_timeout(300)
    a = _annots(pg)[2]
    assert not a.get("b") and "<b>" not in (a.get("html") or ""), a
    assert pg.evaluate(lit) == "false"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert "<b>" in _annots(pg)[2]["html"]


def test_a_fence_typed_in_a_shape_stays_its_words(pg):
    _go(pg, 4)
    x, y, w, h = _rect(pg, _item(0))
    pg.mouse.dblclick(x + w / 2, y + h / 2)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("```python")
    pg.keyboard.press("Enter")
    pg.keyboard.type("teh")
    pg.keyboard.press("Enter")
    pg.keyboard.type("end")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    a = _annots(pg)[0]
    assert a["k"] == "text" and a["shape"] == "rect", a
    # Enter ends a word, so the slip is put right as a space would do it
    assert a["text"].split("\n") == ["```python", "the", "end"], a
