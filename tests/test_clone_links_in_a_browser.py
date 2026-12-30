"""Clone link switches, driven in Chromium against the real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
rules themselves are run in a JS engine by tests/test_clone_link_switches.py.

1. Style only: bold and a text colour on one clone reach the other, which
   keeps its own words and its own spot.
2. Two pictures: a new width and a turn on one reach the other, and each
   keeps its own crop.
3. A set with the old "Same place" kind shows Size and Position pressed;
   switched to Rotation only, a resize stays put and a turn follows.
The Clones pane keeps its source while the author travels to another
slide, and can add more than one copy there. A chart's type follows between
clones, in a set and on a cloned slide.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kA"
       "AAAFklEQVR42mP8z8DwnwEJMDEgAWwCAD5KAgFoPDkAAAAAAElFTkSuQmCC")


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


def _deck():
    def text(words, x, y, inst):
        return {"k": "text", "x": x, "y": y, "w": 30, "text": words,
                "size": 6, "cmp": "c1", "ci": 0, "cinst": inst}

    def pic(x, y, inst, crop):
        return {"k": "image", "x": x, "y": y, "w": 15, "h": 15, "src": PNG,
                "crop": crop, "cmp": "c2", "ci": 0, "cinst": inst}

    def box(x, y, inst):
        return {"k": "rect", "x": x, "y": y, "w": 15, "h": 10, "cmp": "c3",
                "ci": 0, "cinst": inst}

    slides = [
        {"layout": "blank", "sid": "s0", "annots": [
            text("Question 1", 5, 5, "i1"), pic(5, 45, "j1", {"t": 10}),
            box(70, 80, "k1"),
            {"k": "text", "x": 35, "y": 70, "w": 20, "text": "Source"},
            {"k": "chart", "x": 50, "y": 40, "w": 15, "h": 25, "ct": "bar",
             "cats": ["a", "b"], "series": [{"name": "s", "ys": [1, 2]},
                                            {"name": "t", "ys": [2, 1]}]}]},
        {"layout": "blank", "sid": "s1", "annots": [
            text("Question 2", 50, 20, "i2"), pic(60, 45, "j2", {"b": 25}),
            box(70, 80, "k2")]}]
    p = as_presentations([{"name": "talk", "slides": slides}])
    one = {"x": 0, "y": 0, "w": 1, "h": 1}
    p[0]["components"] = {
        "c1": {"name": "Question", "w": 30, "h": 8, "links": ["text", "fill"],
               "items": [{"k": "text", "props": {"size": 6}, "rel": one}]},
        "c2": {"name": "Picture", "w": 15, "h": 15, "links": ["size", "turn"],
               "items": [{"k": "image", "props": {}, "rel": one}]},
        # an old set: the 'place' kind and no switches
        "c3": {"name": "Box", "w": 15, "h": 10, "link": "place", "x": 70,
               "y": 80, "items": [{"k": "rect", "props": {}, "rel": one}]}}
    return p


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": _deck(), "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    # wide enough that the Clones share group stands unfolded
    ctx = browser.new_context(viewport={"width": 1920, "height": 1000})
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
    page.wait_for_timeout(400)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _pick(pg, kind):
    xy = pg.evaluate(
        "(k=>{const r=document.querySelector('.annot-layer .an-'+k)"
        ".getBoundingClientRect();return [r.x+12,r.y+12]})", kind)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]')"
                ".click()")
    pg.wait_for_timeout(300)


def _go(pg, n):
    pg.evaluate(f"SemApp.deckGo({n})")
    pg.wait_for_timeout(400)


def _seen(pg, kind):
    return pg.evaluate(
        "(k=>{const e=document.querySelector('.annot-layer .an-'+k),"
        "cs=getComputedStyle(e),img=e.querySelector('img');"
        "return {txt:e.innerText.trim(),l:e.style.left,t:e.style.top,"
        "w:e.style.width,rot:e.style.transform||'',fw:cs.fontWeight,"
        "col:cs.color,clip:img?img.style.clipPath:''}})", kind)


def _num(pg, sel, v):
    pg.click(sel)
    pg.keyboard.press("Control+a")
    pg.keyboard.type(str(v))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)


def _pressed(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('[id^=fmt-lk-]')].filter(b=>"
        "b.getAttribute('aria-pressed')==='true').map(b=>b.id.slice(7))")


def _open_links(pg):
    pg.click(".an-cmpchip")
    pg.wait_for_selector("#linkpane:not([hidden])")
    pg.wait_for_timeout(250)


def _linked_types(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#linkpane .cmp-chk.on')]"
        ".map(b=>b.dataset.k)")


def test_style_only_restyles_every_clone_and_keeps_its_words(pg):
    _pick(pg, "text")
    _tab(pg, "style")
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu button')]"
                ".filter(b=>b.offsetParent)[0].click()")
    pg.wait_for_timeout(400)
    here = _seen(pg, "text")
    _go(pg, 1)
    there = _seen(pg, "text")
    assert here["fw"] == there["fw"] == "700"
    assert there["col"] == here["col"]
    assert there["txt"] == "Question 2"
    assert (there["l"], there["t"]) == ("50%", "20%")


def test_two_pictures_share_size_and_turn_and_keep_their_crops(pg):
    _pick(pg, "image")
    _open_links(pg)
    assert _linked_types(pg) == ["w", "h", "turn"]
    _num(pg, "#rb-w", 120)
    _num(pg, "#rb-rot", 30)
    here = _seen(pg, "image")
    _go(pg, 1)
    there = _seen(pg, "image")
    assert there["w"] == here["w"] != "15%"
    assert there["rot"] == here["rot"] == "rotate(30deg)"
    assert here["clip"] == "inset(10% 0% 0%)"
    assert there["clip"] == "inset(0% 0% 25%)"
    assert (there["l"], there["t"]) == ("60%", "45%")


def test_an_old_set_switched_to_rotation_only(pg):
    _pick(pg, "rect")
    _open_links(pg)
    assert _linked_types(pg) == ["w", "h", "x", "y"]
    for k in ("w", "h", "x", "y"):
        pg.click(f"#linkpane .cmp-chk[data-k={k}]")
        pg.wait_for_timeout(200)
    pg.click("#linkpane .cmp-chk[data-k=turn]")
    pg.wait_for_timeout(300)
    assert _linked_types(pg) == ["turn"]
    _tab(pg, "object")
    _num(pg, "#rb-w", 60)
    _num(pg, "#rb-rot", 45)
    here = _seen(pg, "rect")
    _go(pg, 1)
    there = _seen(pg, "rect")
    assert there["rot"] == "rotate(45deg)"
    assert there["w"] == "15%" != here["w"]


def test_content_switched_on_from_the_pane_and_undone(pg):
    _pick(pg, "text")
    _open_links(pg)
    pg.click("#linkpane .cmp-chk[data-k=content]")
    pg.wait_for_timeout(400)
    assert "content" in _linked_types(pg)
    _go(pg, 1)
    assert _seen(pg, "text")["txt"] == "Question 1"
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert _seen(pg, "text")["txt"] == "Question 2"


def test_a_source_survives_slide_changes_and_adds_repeated_copies(pg):
    el = pg.locator('.annot-layer [data-idx="3"]')
    box = el.bounding_box()
    assert box
    pg.mouse.click(box["x"] + 8, box["y"] + 8)
    pg.click('.pane-tab[data-pane="linkpane"]')
    pg.evaluate("[...document.querySelectorAll('#linkpane button')]"
                ".find(b=>b.textContent.trim()==='Make clones of this')"
                ".click()")
    pg.wait_for_timeout(400)
    _go(pg, 1)
    assert pg.locator(".annot-layer .an-text").count() == 1
    texts = pg.evaluate(
        "[...document.querySelectorAll('#linkpane button')]"
        ".map(b=>b.textContent.trim())")
    assert any("Add a clone" in text for text in texts), texts
    add = ("[...document.querySelectorAll('#linkpane button')]"
           ".find(b=>b.textContent.includes('Add a clone'))")
    pg.evaluate(add + ".click()")
    pg.wait_for_timeout(350)
    pg.evaluate(add + ".click()")
    pg.wait_for_timeout(350)
    assert pg.locator(".annot-layer .an-text").count() == 3
    pg.click('.linkpane-tab[data-linktab="copies"]')
    assert pg.evaluate(
        "[...document.querySelectorAll('#linkpane .lp-set')]"
        ".find(s=>s.textContent.includes('Source'))"
        ".querySelectorAll('.lp-copy').length") == 3


@pytest.mark.parametrize("how", ["Clone slide", "Make clones of this"])
def test_a_charts_type_follows_between_its_clones(pg, how):
    def press(words):
        pg.evaluate("w=>[...document.querySelectorAll('button')].find(b=>"
                    "b.textContent.trim().includes(w)).click()", words)
        pg.wait_for_timeout(500)

    def charts():
        return pg.evaluate("()=>SemApp.deckPres().slides.flatMap(s=>s.annots)"
                           ".filter(a=>a.k==='chart').map(a=>[a.ct,"
                           "a.stack||0,a.series.length])")
    _pick(pg, "chart")
    if how == "Clone slide":
        press(how)
    else:
        pg.click('.pane-tab[data-pane="linkpane"]')
        press(how)
        press("Add a clone")
    assert charts() == [["bar", 0, 2]] * 2
    _pick(pg, "chart")
    pg.dblclick(".annot-layer .an-chart >> nth=0")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fmt-chart').click()")
    pg.wait_for_timeout(400)
    pg.click('#chartpane-body .ck-tile[data-kind="area-s"]')
    pg.wait_for_timeout(600)
    assert charts() == [["area", 1, 2]] * 2
