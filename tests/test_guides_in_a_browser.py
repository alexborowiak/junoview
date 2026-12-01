"""Guides that can be locked, and a guide line without the rulers, driven
in Chromium against the real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
string pins run in the ordinary suite (test_poster_craft.py).

1. L locks the guides: the box loses its handles, a press on a line goes
   through to the page, the lock survives a reload and Ctrl+Z, and L again
   gives the handles and the drag back.
2. The canvas menu lays a vertical or horizontal guide where the page was
   right-clicked, with Rulers off; Ctrl+Z takes it back; with the guides
   hidden it shows them again first.
3. A guide box pressed on its edge is picked (drawn solid, the objects let
   go) and Delete deletes it; its right-click menu has Delete this guide
   box.
4. A picked guide box shows a Delete guide box button that deletes it; a
   box just drawn is picked and a toast says what it is.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def _project(root: Path) -> None:
    nb = root / NB.name
    nb.write_bytes(NB.read_bytes())
    slides = [{"layout": "blank", "annots": [
        {"k": "rect", "x": 25, "y": 30, "w": 20, "h": 20}]}]
    decks = as_presentations([{
        "name": "g", "slides": slides,
        "guides": {"x": [70], "y": [80], "b": [[8, 8, 40, 14]]}}])
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [str(nb)], "recent": [str(nb)]},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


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


@pytest.fixture
def app(browser, tmp_path):
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url}
    finally:
        srv.shutdown()
        srv.server_close()


def _open(app, ctx=None):
    ctx = ctx or app["b"].new_context(viewport={"width": 1366, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_timeout(600)
    pg.evaluate("SemApp.deckChoose('g')")
    pg.wait_for_timeout(900)
    return ctx, pg, errs


def _slide(pg):
    """The slide's rect, to turn page percentages into pixels."""
    return pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .slide').getBoundingClientRect();
      return {x:r.x,y:r.y,w:r.width,h:r.height}})()""")


def _at(pg, px, py):
    r = _slide(pg)
    return r["x"] + r["w"] * px / 100, r["y"] + r["h"] * py / 100


_LINES_X = ("[...document.querySelectorAll('#deck-stage .cguides .cg-v')]"
            ".map(e=>parseFloat(e.style.left))")
_LINES_Y = ("[...document.querySelectorAll('#deck-stage .cguides .cg-h')]"
            ".map(e=>parseFloat(e.style.top))")
_HANDLES = ("document.querySelectorAll("
            "'#deck-stage .cguides .cg-edge,.cg-corner,.cg-grip').length")


def _drag(pg, frm, to):
    pg.mouse.move(*frm)
    pg.mouse.down()
    pg.mouse.move(*to, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(250)


def test_l_locks_the_guides_and_a_press_goes_through_to_the_page(app):
    ctx, pg, errs = _open(app)
    assert pg.evaluate(_LINES_X) == [70] and pg.evaluate(_LINES_Y) == [80]
    assert pg.evaluate(_HANDLES) == 9          # 4 edges, 4 corners, a grip
    host = "document.querySelector('#deck-stage .cguides')"
    assert pg.evaluate(host + ".classList.contains('cg-locked')") is False

    # unlocked: the line follows a drag
    _drag(pg, _at(pg, 70, 50), _at(pg, 75, 50))
    assert pg.evaluate(_LINES_X) == [pytest.approx(75, abs=0.6)]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(_LINES_X) == [70]

    # the box answers a real press too: an edge resizes its own side and
    # the grip above it moves the whole box. (They sat under the
    # annotation layer, so a real mouse never reached either.)
    box = ("(()=>{const e=document.querySelector('#deck-stage .cg-box');"
           "return [e.style.left,e.style.top,e.style.width,"
           "e.style.height].map(parseFloat)})()")
    assert pg.evaluate(box) == [8, 8, 40, 14]
    _drag(pg, _at(pg, 48, 15), _at(pg, 55, 15))          # the right edge
    left, top, wide, high = pg.evaluate(box)
    assert (left, top, high) == (8, 8, 14)
    assert wide == pytest.approx(47, abs=0.8)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(box) == [8, 8, 40, 14]
    grip = pg.evaluate("(()=>{const g=document.querySelector("
                       "'#deck-stage .cg-grip').getBoundingClientRect();"
                       "return [g.x+g.width/2,g.y+g.height/2]})()")
    _drag(pg, grip, (grip[0] + 80, grip[1] + 80))        # the grip moves it
    left, top, wide, high = pg.evaluate(box)
    assert (wide, high) == (40, 14) and left > 8 and top > 8
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(box) == [8, 8, 40, 14]

    # L locks: no handles, the class, and the line is out of the pointer's
    # reach (it does not even answer elementFromPoint)
    pg.keyboard.press("l")
    pg.wait_for_timeout(300)
    assert pg.evaluate(host + ".classList.contains('cg-locked')") is True
    assert pg.evaluate(_HANDLES) == 0
    assert pg.evaluate("document.querySelectorAll("
                       "'#deck-stage .cguides .cg-box').length") == 1
    x, y = _at(pg, 70, 50)
    hit = pg.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);"
                      "return e?e.className:''}", [x, y])
    assert "cguide" not in hit
    # a press on it falls to the page: the line stays, and the rect that
    # lies under a box edge can be picked up again
    _drag(pg, _at(pg, 70, 50), _at(pg, 75, 50))
    assert pg.evaluate(_LINES_X) == [70]
    # locking is a way of looking, not an edit: Ctrl+Z leaves it locked
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(host + ".classList.contains('cg-locked')") is True
    # and it is remembered
    pg.reload(wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_timeout(600)
    pg.evaluate("SemApp.deckChoose('g')")
    pg.wait_for_timeout(900)
    assert pg.evaluate(host + ".classList.contains('cg-locked')") is True

    # L again: the handles and the drag are back
    pg.keyboard.press("l")
    pg.wait_for_timeout(300)
    assert pg.evaluate(_HANDLES) == 9
    _drag(pg, _at(pg, 70, 50), _at(pg, 75, 50))
    assert pg.evaluate(_LINES_X) == [pytest.approx(75, abs=0.6)]
    assert errs == [], errs
    ctx.close()


def test_the_canvas_menu_locks_and_lays_a_guide_line_without_rulers(app):
    ctx, pg, errs = _open(app)
    # Rulers are off: dragging a line off one is not possible
    assert pg.evaluate("document.querySelector('#rulers').hidden") is True

    def menu_row(text):
        return pg.evaluate("""t=>{const b=[...document.querySelectorAll(
          '#canvas-menu button')].find(b=>b.textContent.indexOf(t)>=0);
          if(!b)return null;b.scrollIntoView({block:'nearest'});
          const r=b.getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2]}""", text)

    # a vertical line, 30% across and 40% down
    pg.mouse.click(*_at(pg, 30, 70), button="right")
    pg.wait_for_selector("#canvas-menu")
    assert menu_row("Vertical guide here") is not None
    assert menu_row("Horizontal guide here") is not None
    pg.mouse.click(*menu_row("Vertical guide here"))
    pg.wait_for_timeout(300)
    xs = pg.evaluate(_LINES_X)
    assert len(xs) == 2 and sorted(xs)[0] == pytest.approx(30, abs=0.6)

    # a horizontal one
    pg.mouse.click(*_at(pg, 55, 60), button="right")
    pg.wait_for_selector("#canvas-menu")
    pg.mouse.click(*menu_row("Horizontal guide here"))
    pg.wait_for_timeout(300)
    ys = pg.evaluate(_LINES_Y)
    assert len(ys) == 2 and sorted(ys)[0] == pytest.approx(60, abs=0.6)

    # each is one undo step
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert len(pg.evaluate(_LINES_Y)) == 1
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(_LINES_X) == [70]

    # hidden guides come back when one is laid down
    pg.keyboard.press("h")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll("
                       "'#deck-stage .cguides').length") == 0
    pg.mouse.click(*_at(pg, 40, 70), button="right")
    pg.wait_for_selector("#canvas-menu")
    pg.mouse.click(*menu_row("Vertical guide here"))
    pg.wait_for_timeout(300)
    assert len(pg.evaluate(_LINES_X)) == 2

    # the menu's Lock row locks, ticks itself, and its glyph is the shut
    # one. 40% is where the line was just laid, so this right-click lands
    # on a guide -- which must open the page's menu, not begin a drag
    pg.mouse.click(*_at(pg, 40, 70), button="right")
    pg.wait_for_selector("#canvas-menu")
    pg.mouse.click(*menu_row("Lock your guides"))
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelector('#deck-stage .cguides')"
                       ".classList.contains('cg-locked')") is True
    pg.mouse.click(*_at(pg, 40, 70), button="right")
    pg.wait_for_selector("#canvas-menu")
    assert menu_row("✓ Lock your guides") is not None
    assert errs == [], errs
    ctx.close()


_PICKED = "document.querySelectorAll('#deck-stage .an-item.sel').length"
_BOXES = ("[...document.querySelectorAll('#deck-stage .cguides .cg-box')]"
          ".map(e=>e.classList.contains('cg-picked'))")


def test_a_guide_box_is_picked_by_its_edge_and_delete_deletes_it(app):
    ctx, pg, errs = _open(app)
    pg.mouse.click(*_at(pg, 35, 40))                     # the rect
    pg.wait_for_timeout(250)
    assert pg.evaluate(_PICKED) == 1
    # the middle of the box is the page's: a press there picks nothing
    pg.mouse.click(*_at(pg, 28, 15))
    pg.wait_for_timeout(250)
    assert pg.evaluate(_BOXES) == [False]
    pg.mouse.click(*_at(pg, 35, 40))
    pg.wait_for_timeout(250)
    pg.mouse.click(*_at(pg, 48, 15))                     # its right edge
    pg.wait_for_timeout(250)
    assert pg.evaluate(_BOXES) == [True]
    assert pg.evaluate(_PICKED) == 0
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    assert pg.evaluate(_BOXES) == []
    assert len(pg.evaluate("SemApp.deckPres().slides[0].annots")) == 1
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate(_BOXES) == [False]
    # a press elsewhere lets go: Delete then deletes nothing of the guides
    pg.mouse.click(*_at(pg, 48, 15))
    pg.wait_for_timeout(200)
    pg.mouse.click(*_at(pg, 80, 60))
    pg.wait_for_timeout(200)
    assert pg.evaluate(_BOXES) == [False]
    # the right-click on its edge offers to delete it
    pg.mouse.click(*_at(pg, 48, 15), button="right")
    pg.wait_for_selector("#canvas-menu")
    row = pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '#canvas-menu button')].find(b=>b.textContent.indexOf(
      'Delete this guide box')>=0);if(!b) return null;
      const r=b.getBoundingClientRect();return [r.x+r.width/2,
      r.y+r.height/2];}""")
    assert row is not None
    pg.mouse.click(*row)
    pg.wait_for_timeout(300)
    assert pg.evaluate(_BOXES) == []
    assert errs == [], errs
    ctx.close()


_DEL = ("(()=>{const b=document.querySelector('#deck-stage .cg-del');"
        "if(!b) return null;const r=b.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2,b.textContent.trim()];})()")


def test_a_picked_guide_box_has_a_delete_button_and_a_drawn_one_is_picked(
        app):
    ctx, pg, errs = _open(app)
    assert pg.evaluate(_DEL) is None                     # none until picked
    pg.mouse.click(*_at(pg, 48, 15))                     # its right edge
    pg.wait_for_timeout(250)
    btn = pg.evaluate(_DEL)
    assert btn and btn[2] == "Delete guide box"
    pg.mouse.click(btn[0], btn[1])
    pg.wait_for_timeout(300)
    assert pg.evaluate(_BOXES) == []
    assert len(pg.evaluate("SemApp.deckPres().slides[0].annots")) == 1
    # one drawn with B and a drag is picked, with its button, and says
    # what it is
    pg.keyboard.press("b")
    pg.wait_for_timeout(150)
    _drag(pg, _at(pg, 55, 50), _at(pg, 85, 75))
    assert pg.evaluate(_BOXES) == [True]
    assert pg.evaluate(_DEL) is not None
    assert "Guide box drawn" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    # a press elsewhere lets go of it, and the button goes with it
    pg.mouse.click(*_at(pg, 35, 40))
    pg.wait_for_timeout(250)
    assert pg.evaluate(_BOXES) == [False]
    assert pg.evaluate(_DEL) is None
    assert errs == [], errs
    ctx.close()
