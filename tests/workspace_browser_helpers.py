"""A workspace with files of every kind in it, for the browser suites about
what the reader's hands find wherever they are: a place that is kept, a drag
at an edge, a finger.

``app`` serves one from a fresh folder and opens it; the files are made by
``talk``, ``logbook``, ``board``, ``notes`` and ``project``. Opt-in like
every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "examples" / "example_climate_analysis.ipynb"

INIT = ("try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")

WORDS = ("the ocean heat content anomaly trend surface layer mixed depth "
         "season ridge storm track rainfall drought station record").split()


def line(k: int, n: int = 30) -> str:
    """Words enough for two or three lines, different for each `k`."""
    return f"Line {k}. " + " ".join(
        WORDS[(k * 7 + i * 3) % len(WORDS)] for i in range(n)) + "."


def talk(name: str, n: int = 6) -> dict:
    return {"name": name, "slides": [{"layout": "blank", "annots": [
        {"k": "text", "x": 6, "y": 6, "w": 88, "size": 5, "style": "h1",
         "text": f"Heading of slide {i + 1}"},
        {"k": "rect", "x": 56, "y": 30, "w": 30, "h": 24, "fill": 1,
         "fillc": "#9ad1d4"}]} for i in range(n)]}


def logbook(name: str, heads: int = 8, per: int = 6) -> dict:
    html, text = [], []
    for h in range(heads):
        html.append(f'<p data-st="h1">Section {h + 1}</p>')
        text.append(f"Section {h + 1}")
        for p in range(per):
            words = line(h * per + p, 45)
            html.append(f"<p>{words}</p>")
            text.append(words)
    return {"name": name, "kind": "logbook", "page": "a4p", "slides": [],
            "flow": {"html": "".join(html), "text": "\n".join(text)}}


def board(name: str, n: int = 12) -> dict:
    return {"name": name, "kind": "starboard", "slides": [
        {"layout": "blank", "annots": [
            {"k": "rect", "x": 6 + 24 * (i % 4), "y": 8 + 30 * (i // 4),
             "w": 18, "h": 20, "fill": 1, "fillc": "#f4d35e"}
            for i in range(n)]}]}


def notes(name: str, n: int = 60) -> dict:
    return {"name": name, "kind": "notes",
            "slides": [{"layout": "blank"}], "cards": [
                {"id": f"k{i}", "title": f"Note {i}", "text": line(i, 20),
                 "made": 1700000000000 + i * 1000,
                 "at": 1700000000000 + i * 1000} for i in range(n)]}


def project(name: str, files: list[dict]) -> list[dict]:
    """The project and the files it owns, as records of one list."""
    own = [{**f, "name": f"{name} - {f['name']}"} for f in files]
    return [*own, {"name": name, "kind": "binder", "slides": [], "one": 1,
                   "members": [{"deck": f["name"], "own": 1} for f in own]}]


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    """app(records, nb=False, w=1366, h=800, **context) -> the page, on Home
    or on the example notebook; an error on the page fails the test."""
    made: list = []

    def go(records, nb=False, w=1366, h=800, **context):
        where = tmp_path / f"w{len(made)}"
        where.mkdir()
        opened = []
        if nb:
            opened = [str(where / NB.name)]
            shutil.copy(NB, opened[0])
        (where / _PROJECT_FILE).write_text(json.dumps({
            "presentations": as_presentations(records),
            "open": opened, "recent": opened}), encoding="utf-8")
        st = _AppState(where)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(viewport={"width": w, "height": h},
                                  **context)
        ctx.add_init_script(INIT)
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda r: r.fulfill(status=404, body=""))
        pg = ctx.new_page()
        errs: list = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
                wait_until="load")
        pg.wait_for_function("window.SemApp&&SemApp.deckLoad")
        pg.evaluate("SemApp.deckLoad()")
        pg.wait_for_function("typeof SemApp.deckChoose==='function'")
        pg.wait_for_timeout(500)
        return pg

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


def show(pg, name: str, sel: str = ".annot-layer") -> None:
    """A file on screen, by its name."""
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_selector(sel)
    pg.wait_for_timeout(900)


def home(pg) -> None:
    pg.mouse.click(50, 20)
    pg.wait_for_selector("#welcome-all .recent-i")
    pg.wait_for_timeout(600)


def rect(pg, css: str, i: int = 0) -> list[float]:
    """x, y, width and height of the i-th that is drawn."""
    return pg.evaluate(
        "([c,i])=>{const e=[...document.querySelectorAll(c)]"
        ".filter(e=>e.getClientRects().length)[i];if(!e) return null;"
        "const r=e.getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height];}", [css, i])


def middle(pg, css: str, i: int = 0) -> list[float]:
    x, y, w, h = rect(pg, css, i)
    return [x + w / 2, y + h / 2]


def press(pg, css: str, i: int = 0, **kw) -> None:
    pg.mouse.click(*middle(pg, css, i), **kw)
    pg.wait_for_timeout(350)


def scroll(pg, css: str, y: float) -> float:
    """What scrolls, taken down to `y`; where it came to."""
    at = pg.evaluate(
        "([c,y])=>{const e=document.querySelector(c);"
        "e.scrollTo({top:y,behavior:'instant'});return e.scrollTop;}",
        [css, y])
    pg.wait_for_timeout(500)
    return at
