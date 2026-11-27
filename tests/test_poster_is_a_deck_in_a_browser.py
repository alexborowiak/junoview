"""A poster is a presentation with big pages, and the view stays put.

Poster mode behaves like presentation mode, with the default layouts as
poster layouts. Different slides can have different page sizes (A0, then
A1, then landscape or portrait). Pasting or clicking a text box does not
make the screen jump to centre it.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import re
import threading
import zlib
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401


def _text(x, y, words):
    return {"k": "text", "x": x, "y": y, "w": 18, "h": 4, "text": words,
            "size": 1.5}


def _slide(**kw):
    return {"layout": "blank", "annots": [
        _text(6, 6, "North west"), _text(70, 80, "South east"),
        _text(6, 80, "South west"), _text(70, 6, "North east")], **kw}


@pytest.fixture
def open_poster(browser, tmp_path):  # noqa: F811
    made: list = []

    def go(slides, page="a0p"):
        decks = as_presentations([{"name": "talk", "page": page,
                                   "tokens": {"c": {"page": "#ffffff"}},
                                   "slides": slides}])
        (tmp_path / _PROJECT_FILE).write_text(json.dumps(
            {"presentations": decks, "open": [], "recent": []}),
            encoding="utf-8")
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
        ctx = browser.new_context(viewport={"width": 1320, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "window.print=function(){window.__printed=1;};}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        page_ = ctx.new_page()
        errs: list = []
        page_.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page_.goto(url, wait_until="load")
        page_.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page_.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        page_.evaluate("SemApp.deckChoose('talk')")
        page_.wait_for_selector(".annot-layer .an-item")
        page_.wait_for_timeout(600)
        return page_

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        assert not errs, errs


def _view(pg):
    return pg.evaluate(
        "(()=>{const s=document.querySelector('.deck-stage');"
        "return [s.scrollLeft,s.scrollTop]})()")


def _mid(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)


def _zoom_to_the_corner(pg):
    """Zoomed well past the window, then scrolled so the South east box sits
    at the bottom right of the view: where centring it would be plain to
    see."""
    for _ in range(6):
        pg.click("#zoom-in")
    pg.wait_for_timeout(200)
    pg.evaluate(
        "(()=>{const s=document.querySelector('.deck-stage');"
        "const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"1\"]').getBoundingClientRect(),"
        "b=s.getBoundingClientRect();"
        "s.scrollLeft+=r.left-b.left-(b.width-r.width-60);"
        "s.scrollTop+=r.top-b.top-(b.height-r.height-60);})()")
    pg.wait_for_timeout(200)
    v = _view(pg)
    assert v[0] > 100 and v[1] > 100
    return v


def _same(a, b):
    return abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1


def test_nothing_you_do_on_the_page_moves_the_view(open_poster):
    pg = open_poster([_slide()])
    v = _zoom_to_the_corner(pg)
    x, y = _mid(pg, 1)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)
    assert _same(_view(pg), v), "selecting a text box moved the view"
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)
    assert _same(_view(pg), v), "clicking into a text box moved the view"
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert _same(_view(pg), v), "leaving the box moved the view"
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.activeElement.isContentEditable")
    assert _same(_view(pg), v), "double-clicking into a box moved the view"
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(150)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(400)
    assert _same(_view(pg), v), "pasting moved the view"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert _same(_view(pg), v), "undo moved the view"
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert _same(_view(pg), v), "redo moved the view"
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(400)
    assert _same(_view(pg), v), "deleting moved the view"


def test_changing_slide_still_starts_at_the_top(open_poster):
    pg = open_poster([_slide(), _slide()])
    v = _zoom_to_the_corner(pg)
    assert v[1] > 0
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(400)
    assert _view(pg)[1] == 0


def test_a_poster_has_the_slides_a_deck_has(open_poster):
    pg = open_poster([_slide()])
    assert pg.is_visible(".dc-film")
    assert pg.is_visible("#film-add")
    assert "New slide" in pg.inner_text("#hm-newslide")
    assert pg.query_selector("#verpane") is None
    # the first thing a New slide makes is a poster layout
    assert "3 columns" in pg.inner_text("#hm-newslide")
    pg.click("#hm-newslide")
    pg.wait_for_timeout(400)
    assert pg.evaluate("SemApp.deckState().slide") == 1
    assert pg.evaluate("SemApp.deckPages()") == ["a0p", "a0p"]
    assert pg.evaluate(
        "document.querySelectorAll('.annot-layer .an-item').length") > 4
    # the layout strip offers poster layouts, and a tile only chooses
    pg.evaluate("document.querySelector('#layout-strip "
                ".dbtn.lay[data-lay=\"poster-2col\"]').click()")
    pg.wait_for_timeout(200)
    assert "2 columns" in pg.inner_text("#hm-newslide")
    assert pg.evaluate("SemApp.deckState().slide") == 1
    assert pg.evaluate("document.querySelectorAll('.film-row').length") == 2
    # animating is the same as on a slide
    assert pg.evaluate(
        "!document.getElementById('anim-strip-frame').hidden")
    assert pg.evaluate("!document.getElementById('trans-frame').hidden")


def _shape(pg):
    return pg.evaluate(
        "(()=>{const r=document.querySelector('.deck-stage>.slide')"
        ".getBoundingClientRect();return r.width/r.height})()")


def _thumb_shapes(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.film-row .mini-diagram')].map(e=>{"
        "const r=e.getBoundingClientRect();return r.width/r.height})")


def _size(pg, page_id):
    pg.evaluate("document.querySelector('#page-strip .page-tile"
                f"[data-page=\"{page_id}\"]').click()")
    pg.wait_for_timeout(350)


def test_every_slide_can_have_its_own_page(open_poster):
    pg = open_poster([_slide(), _slide(), _slide()])
    # a poster starts on This slide, and says so
    assert "This slide" in pg.evaluate(
        "document.getElementById('page-scope').textContent")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(300)
    _size(pg, "a1l")
    assert pg.evaluate("SemApp.deckPages()") == ["a0p", "a1l", "a0p"]
    assert _shape(pg) == pytest.approx(841 / 594, abs=0.01)
    assert pg.evaluate("document.querySelector('#page-strip "
                       ".page-tile.on').dataset.page") == "a1l"
    # the strip shows each slide its own shape
    sh = _thumb_shapes(pg)
    assert sh[0] == pytest.approx(841 / 1189, abs=0.03)
    assert sh[1] == pytest.approx(841 / 594, abs=0.03)
    # a new slide after a landscape A1 is a landscape A1
    pg.click("#hm-newslide")
    pg.wait_for_timeout(400)
    assert pg.evaluate("SemApp.deckPages()") == ["a0p", "a1l", "a1l", "a0p"]
    assert _shape(pg) == pytest.approx(841 / 594, abs=0.01)
    # and back to the first: its own shape again
    x, y = pg.evaluate(
        "(()=>{const r=document.querySelector('.film-row .mini-diagram')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(400)
    assert pg.evaluate("SemApp.deckState().slide") == 0
    assert _shape(pg) == pytest.approx(841 / 1189, abs=0.01)
    # undo takes the size back
    for _ in range(2):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckPages()") == ["a0p", "a0p", "a0p"]
    # Every slide
    pg.evaluate("document.getElementById('page-scope').click()")
    _size(pg, "a1p")
    assert pg.evaluate("SemApp.deckPages()") == ["a1p"] * 3


def test_scroll_view_and_present_use_each_slides_page(open_poster):
    pg = open_poster([_slide(), _slide(page="a1l")])
    pg.evaluate("document.getElementById('vw-scroll').click()")
    pg.wait_for_selector(".deck-stage.sv .sv-pic")
    pg.wait_for_timeout(500)
    shape, natural = pg.evaluate(
        "(()=>{const p=document.querySelector('.deck-stage .sv-pic'),"
        "r=p.getBoundingClientRect(),n=p.querySelector('.print-page');"
        "return [r.width/r.height,[+n.style.width.slice(0,-2),"
        "+n.style.height.slice(0,-2)]]})()")
    assert shape == pytest.approx(841 / 594, abs=0.02)
    # An on-screen A1/A0 picture is a bounded preview, not a full 96dpi
    # paper-sized compositing surface hidden behind CSS zoom.
    assert max(natural) == 1280
    assert natural[0] * natural[1] < 1_700_000
    pg.evaluate("document.getElementById('vw-scroll').click()")
    pg.wait_for_timeout(300)
    pg.keyboard.press("F5")
    pg.wait_for_timeout(600)
    assert _shape(pg) == pytest.approx(841 / 1189, abs=0.01)
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(600)
    assert _shape(pg) == pytest.approx(841 / 594, abs=0.01)
    pg.keyboard.press("Escape")


def test_a_slides_page_comes_back_from_the_file(open_poster):
    pg = open_poster([_slide(), _slide(page="a1l")])
    assert pg.evaluate("SemApp.deckPages()") == ["a0p", "a1l"]


def _pdf_pages(pdf: bytes):
    """(how many pages, the page sizes in mm): Chromium writes its page
    objects into compressed object streams, so those are read too, and the
    page tree's own /MediaBox is one more size but no page."""
    text = pdf
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", pdf, re.S):
        try:
            text += zlib.decompress(m.group(1))
        except zlib.error:
            pass
    sizes = {(round(float(m.group(1)) / 72 * 25.4),
              round(float(m.group(2)) / 72 * 25.4))
             for m in re.finditer(
                 rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)", text)}
    return len(re.findall(rb"/Type\s*/Page\b(?!s)", text)), sizes


def test_the_pdf_has_each_slides_own_page(open_poster):
    pg = open_poster([_slide(page="a1p"), _slide(page="a1l")], page="a1p")
    pg.evaluate("window.SemDeckPrint('slides');1")
    cdp = pg.context.new_cdp_session(pg)
    out = cdp.send("Page.printToPDF", {"preferCSSPageSize": True,
                                       "printBackground": True})
    n, sizes = _pdf_pages(base64.b64decode(out["data"]))
    assert n == 2
    assert sizes == {(594, 841), (841, 594)}
