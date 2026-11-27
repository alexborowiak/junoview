# ruff: noqa: F811
"""An arrow with a build waits for its click, in a browser.

On a slide with a notebook figure, the figure is fitted a moment after the
slide is drawn and the arrows are drawn again for it (redrawArrows). The new
strokes must carry what the slide's builds put on the old ones, or an arrow
still to come is on the slide from its start. Driven:

* the show, the presenter's window and the exported page's player;
* an arrow that leaves is gone on every later click, not only on its own
  (the pass that takes such things away runs before any arrow is drawn), and
  an arrow tied to a flip book's figure is on that figure alone;
* an arrow arriving while a figure is fitted goes on arriving;
* the editor's own redraw keeps the story's marks and the selection.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_slide_picture_in_a_browser import NB, PIC


def _words(y, text, order):
    return {"k": "text", "x": 60, "y": y, "w": 30, "text": text,
            "anim": {"type": "fade", "order": order}}


SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 4, "w": 40, "text": "First slide"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "cell", "x": 3, "y": 10, "w": 45, "h": 60, "ref": "nb::pngfig",
         "part": "figure"},
        _words(10, "Here", 0),
        # arrives on the second click, at the figure's right edge
        {"k": "arrow", "x1": 70, "y1": 30, "x2": 40, "y2": 40, "sw": 4,
         "color": "#f2ad4b", "c2": {"i": 0, "side": "r"},
         "anim": {"type": "fade", "order": 1, "dur": 4}},
        # there from the start, leaves on the third
        {"k": "arrow", "x1": 60, "y1": 70, "x2": 90, "y2": 80, "sw": 4,
         "color": "#2a9d6f", "out": 2},
        _words(45, "Then", 2), _words(55, "And", 3)]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "flip", "x": 4, "y": 6, "w": 40, "h": 60, "fid": "fb",
         "at": 0, "frames": [{"src": PIC}, {"src": PIC}]},
        {"k": "arrow", "x1": 60, "y1": 20, "x2": 45, "y2": 20, "sw": 4,
         "fb": "fb", "fbf": 1, "fbm": "only"}]}]


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / "nb.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": as_presentations([
            {"name": "talk", "slides": SLIDES}]),
        "open": [str(tmp_path / "nb.ipynb")],
        "recent": [str(tmp_path / "nb.ipynb")]}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                              accept_downloads=True)
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.wait_for_timeout(700)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(1500)
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


# each arrow's stroke in `root`: there, held back, part way in, or not there
SEEN = """(root)=>[2,3].map(i=>{const e=document.querySelector(
    root+' .an-arrow-line[data-idx="'+i+'"]');
  if(!e) return 'none';
  const o=+getComputedStyle(e).opacity;
  return o===0?'held':o===1?'there':'arriving';})"""
SHOW = "#deck .deck-stage"


def _start(pg):
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(400)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1500)                     # the figure has been fitted


def test_the_show(pg):
    _start(pg)
    assert pg.evaluate(SEEN, SHOW) == ["held", "there"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    assert pg.evaluate(SEEN, SHOW) == ["held", "there"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1500)
    # four seconds of fading in, which a figure fitted now does not stop
    assert pg.evaluate(SEEN, SHOW) == ["arriving", "there"]
    pg.evaluate("""()=>{const c=document.querySelector(
      '#deck .deck-stage .annot-layer .an-cell');c.style.width='20%';
      c._fitNow();}""")
    pg.wait_for_timeout(300)
    assert pg.evaluate(SEEN, SHOW) == ["arriving", "there"]
    pg.wait_for_timeout(3500)
    assert pg.evaluate(SEEN, SHOW) == ["there", "there"]
    # the arrow stops at the edge of the figure as it was fitted
    gap = pg.evaluate("""()=>{const l=document.querySelector(
      '#deck .deck-stage .annot-layer');
      const c=l.querySelector('.an-cell').getBoundingClientRect();
      const p=l.querySelector('.an-arrow-line[data-idx="2"]')
        .getBoundingClientRect();
      return Math.abs(p.left-c.right)/l.getBoundingClientRect().width;}""")
    assert gap < 0.02, gap
    pg.keyboard.press("ArrowRight")               # the green one leaves
    pg.wait_for_timeout(700)
    assert pg.evaluate(SEEN, SHOW) == ["there", "held"]
    pg.keyboard.press("ArrowRight")               # and stays away
    pg.wait_for_timeout(700)
    assert pg.evaluate(SEEN, SHOW) == ["there", "none"]
    pg.keyboard.press("ArrowRight")               # the flip book's slide
    pg.wait_for_timeout(900)
    n = "document.querySelectorAll('#deck .deck-stage .an-arrow-line').length"
    assert pg.evaluate(n) == 0                    # its arrow is of figure 2
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(900)
    assert pg.evaluate(n) == 1


def test_the_presenter_window(pg):
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(1200)
    pg.bring_to_front()
    if pg.evaluate("!!document.querySelector('.deck.editing')"):
        _start(pg)
    else:
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1500)
    assert pg.evaluate(SEEN, SHOW) == ["held", "there"]
    assert w.evaluate(SEEN, "#jvp-now") == ["held", "there"]
    assert w.evaluate(SEEN, "#jvp-next") == ["held", "there"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(5000)
    assert w.evaluate(SEEN, "#jvp-now") == ["held", "there"]
    assert w.evaluate(SEEN, "#jvp-next")[0] != "held"
    w.close()


def test_the_exported_page(pg, tmp_path):
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "show.html"
    f.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(f.as_uri())
    p2.wait_for_timeout(900)
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(700)
    p2.keyboard.press("ArrowRight")
    got = []
    for _ in range(5):
        p2.wait_for_timeout(900)
        got.append(p2.evaluate(SEEN, "#jv-show"))
        p2.keyboard.press("ArrowRight")
    assert got[0] == ["held", "there"], got
    assert got[1] == ["held", "there"], got
    assert got[2][0] in ("arriving", "there") and got[2][1] == "there", got
    assert got[3] == ["there", "held"], got
    assert got[4] == ["there", "none"], got
    # the pages to read and print have everything on them
    assert p2.evaluate("""()=>[...document.querySelectorAll(
      '#print-root>.print-page .an-arrow-line')].map(e=>
      getComputedStyle(e).opacity)""")[:2] == ["1", "1"]
    assert errs == [], errs


def test_the_editor_keeps_its_marks(pg):
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(1200)
    # an arrow of another figure is dimmed with everything else that is
    pg.evaluate("SemApp.deckGo(2)")
    pg.wait_for_timeout(600)
    assert float(pg.evaluate(
        "getComputedStyle(document.querySelector('#deck .deck-stage "
        ".an-arrow-line')).opacity")) < 0.5
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(1200)
    xy = pg.evaluate("""()=>{const l=document.querySelector(
      '#deck .deck-stage .annot-layer').getBoundingClientRect();
      return [l.x+l.width*.75,l.y+l.height*.75];}""")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(500)
    sel = ("[...document.querySelectorAll('#deck .deck-stage .an-arrow-line"
           ".sel')].map(e=>e.getAttribute('data-idx'))")
    assert pg.evaluate(sel) == ["3"]
    before = pg.evaluate("document.querySelector('#deck .deck-stage "
                         ".an-arrow-line[data-idx=\"3\"]').getAttribute('d')")
    pg.mouse.move(*xy)
    pg.mouse.down()
    pg.mouse.move(xy[0] + 30, xy[1] + 25, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    assert pg.evaluate(sel) == ["3"]
    assert pg.evaluate("document.querySelector('#deck .deck-stage "
                       ".an-arrow-line[data-idx=\"3\"]').getAttribute('d')"
                       ) != before
    # one stroke and one grab path for each arrow, no more
    assert pg.evaluate("""()=>['line','hit'].map(k=>document.querySelectorAll(
      '#deck .deck-stage .an-arrow-'+k).length)""") == [2, 2]
    # nothing selected: no marks left behind
    pg.keyboard.press("Escape")
    pg.mouse.click(xy[0] - 330, xy[1] + 80)
    pg.wait_for_timeout(400)
    assert pg.evaluate(sel) == []
