"""The site's ready presentations, opened by their links in a real Chromium.

test_learn.py has the files, their pages and the rules that need no
browser. This serves a real web build and follows the links a comment would
carry:

* a link opens the show on the slide it names, with no question, tour or
  editor in the way, and that slide's first step comes by itself;
* the file is the reader's from then on: coming back opens the same one, and
  the last slide leads to the next one in the same window;
* a project of them opens to be looked at, and a copy of it takes the files
  the reader has as they are (test_a_shared_project_in_a_browser.py has the
  rest of it);
* the site's newer file takes the place of one nobody edited, and never of
  one somebody did;
* a wrong address says so;
* typing in a code box leaves its Run button where the reader saw it.

The CDNs and the visit counter are blocked, so it needs no network and
counts nothing. Opt-in like the theme matrix: set
``JUNOVIEW_BROWSER_TESTS=1``; needs the ``playwright`` package and its
Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import threading
from pathlib import Path

import pytest

from junoview import web
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

NUMPY = "NumPy for environmental science"
OLD, NEW = "Rows are years, columns are days", "Rows are years and columns days"

#: the show is up and the slide's picture has gone
UP = ("()=>window.SemApp&&SemApp.deckState&&SemApp.deckState()"
      "&&!document.documentElement.classList.contains('jv-learn')")
#: what a reader sees, and which files this browser holds
NOW = """()=>({
  at:decodeURIComponent(location.hash),slide:SemApp.deckState().slide+1,
  name:SemApp.deckState().name,
  editing:document.querySelector('.deck').classList.contains('editing'),
  open:[...document.querySelectorAll('[role=dialog],dialog,.tour,.gd-card')]
    .filter(e=>e.getClientRects().length).map(e=>e.id||e.className),
  look:document.documentElement.style.background||'',
  kept:JSON.parse(localStorage.getItem('junoview:learn')||'{}')})"""
HEAD = ("()=>SemApp.deckPres().slides[1].annots"
        ".filter(a=>a.k==='text').map(a=>a.text)")


class _Site(http.server.SimpleHTTPRequestHandler):
    newer = False                    # the site's NumPy file has changed

    def log_message(self, *args):    # noqa: D401 -- keep pytest output clean
        pass

    def do_GET(self):
        if _Site.newer and self.path.startswith("/learn/numpy/deck.json"):
            text = (Path(self.directory) / "learn/numpy/deck.json"
                    ).read_text(encoding="utf-8")
            assert OLD in text
            body = text.replace(OLD, NEW).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    with pytest.MonkeyPatch.context() as mp:
        # 22 MB of clips and the example, which no link here needs
        for name in ("find_gifs", "find_home_demos", "find_example"):
            mp.setattr(web, name, lambda: None)
        build_web(out)
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(_Site, directory=str(out)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


@pytest.fixture(scope="module")
def chromium():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as pw:
        browser = None
        for kw in ({"channel": "chromium"}, {}):
            try:
                browser = pw.chromium.launch(**kw)
                break
            except Exception:       # noqa: BLE001 -- try the next one
                continue
        if browser is None:
            pytest.skip("Chromium unavailable")
        yield browser
        browser.close()


class _Reader:
    """Somebody new to the site, in a browser of their own."""

    def __init__(self, browser, site, motion):
        self.site = site
        self.ctx = browser.new_context(
            viewport={"width": 1316, "height": 670}, reduced_motion=motion)
        for url in ("**/cdn.jsdelivr.net/**", "**/cdn.plot.ly/**",
                    "**/*cloudflareinsights.com/**"):
            self.ctx.route(url, lambda r: r.abort())
        self.page = self.ctx.new_page()
        self.errors: list[str] = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def follow(self, link):
        self.page.goto(self.site + link)
        self.up()

    def up(self):
        self.page.wait_for_function(UP, timeout=30000)
        self.page.wait_for_timeout(500)

    def now(self):
        return self.page.evaluate(NOW)

    def middle(self, find):
        return self.page.evaluate(
            "()=>{const e=" + find + ";const r=e.getBoundingClientRect();"
            "return [r.left+Math.min(60,r.width/2),r.top+r.height/2]}")


@pytest.fixture
def reader(chromium, site):
    made = []

    def new(motion="reduce"):
        made.append(_Reader(chromium, site, motion))
        return made[-1]
    _Site.newer = False
    yield new
    _Site.newer = False
    errors = [e for r in made for e in r.errors]
    for r in made:
        r.ctx.close()
    assert errors == []


def test_a_link_opens_the_show_on_its_slide(reader):
    r = reader()
    r.follow("learn/numpy/#7")
    now = r.now()
    assert (now["at"], now["slide"], now["name"]) \
        == ("#/learn/numpy/s7", 7, NUMPY)
    assert not now["editing"] and now["open"] == [] and now["look"] == ""
    # the address follows the slides, so what is copied from it is right
    r.page.keyboard.press("ArrowRight")
    r.page.wait_for_function("()=>/s8$/.test(location.hash)", timeout=5000)
    # and in the editor it is the reader's own file
    r.page.keyboard.press("Escape")
    r.page.wait_for_function(
        "()=>location.hash.startsWith('#/pres/')", timeout=5000)
    assert r.now()["editing"]


def test_a_step_that_comes_by_itself_comes(reader):
    r = reader("no-preference")
    r.follow("learn/xarray-beginner/#11")
    r.page.wait_for_function(
        "()=>[...document.querySelectorAll('.deck-stage .an-item')]"
        ".some(e=>e.textContent.trim()==='1991\u201392'"
        "&&getComputedStyle(e).visibility!=='hidden'"
        "&&+getComputedStyle(e).opacity>.9)", timeout=8000)
    assert r.now()["slide"] == 11


def test_the_file_is_there_once_however_it_is_opened(reader):
    r = reader()
    r.follow("learn/xarray-beginner/#13")
    # the last slide's way on, in the same window
    x, y = r.middle("[...document.querySelectorAll('.deck-stage .an-item')]"
                    ".find(e=>/^Next:/.test(e.textContent.trim()))")
    r.page.mouse.click(x, y)
    r.page.wait_for_function(
        "()=>location.hash.startsWith('#/learn/xarray-intermediate')",
        timeout=20000)
    r.up()
    assert r.now()["name"] == "xarray 2, Intermediate"
    assert len(r.ctx.pages) == 1
    # the project opens on its files, and keeps nothing here
    r.follow("?l=xarray#/learn/xarray")
    now = r.now()
    assert now["at"] == "#/learn/xarray" and now["open"] == []
    assert sorted(now["kept"]) == ["xarray-beginner", "xarray-intermediate"]
    # a copy of it has both as they are
    r.page.click("#psb-copy")
    r.page.wait_for_function(
        "()=>location.hash==='#/pres/xarray/files'", timeout=10000)
    r.page.wait_for_timeout(500)
    names = {i: k["n"] for i, k in r.now()["kept"].items()}
    assert names == {
        "xarray-beginner": "xarray 1, Beginner",
        "xarray-intermediate": "xarray 2, Intermediate",
        "xarray-advanced": "xarray 3, Advanced",
        "xarray-notes": "Quick array notes", "xarray": "xarray"}
    held = json.loads(r.page.evaluate("()=>SemApp.deckRecord('xarray')"))
    assert [m["deck"] for m in held["members"]] == [
        "xarray 1, Beginner", "xarray 2, Intermediate", "xarray 3, Advanced",
        "Quick array notes"]
    # and coming back by the first link opens the first file
    r.follow("learn/xarray-beginner/")
    assert r.now()["name"] == "xarray 1, Beginner"
    assert {i: k["n"] for i, k in r.now()["kept"].items()} == names


def test_a_newer_file_takes_the_place_of_one_nobody_edited(reader):
    r = reader()
    r.follow("learn/numpy/#2")
    assert OLD in r.page.evaluate(HEAD)
    _Site.newer = True
    r.follow("learn/numpy/#2")
    assert NEW in r.page.evaluate(HEAD) and len(r.now()["kept"]) == 1


def test_a_newer_file_never_takes_the_place_of_an_edited_one(reader):
    r = reader()
    r.follow("learn/numpy/#2")
    r.page.keyboard.press("Escape")
    r.page.wait_for_function(
        "()=>document.querySelector('.deck').classList.contains('editing')",
        timeout=5000)
    r.page.wait_for_timeout(700)
    x, y = r.middle("[...document.querySelectorAll('.deck-stage .an-item')]"
                    ".find(e=>/^The highest temp/.test(e.textContent.trim()))")
    r.page.mouse.dblclick(x, y)
    r.page.wait_for_timeout(300)
    r.page.keyboard.press("Control+a")
    r.page.keyboard.type("My own words.")
    r.page.keyboard.press("Escape")
    r.page.wait_for_timeout(2500)              # kept in this browser
    assert "My own words." in r.page.evaluate(HEAD)
    _Site.newer = True
    r.follow("learn/numpy/#2")
    words = r.page.evaluate(HEAD)
    assert "My own words." in words and OLD in words and NEW not in words


def test_a_wrong_address_says_so(reader):
    r = reader()
    r.page.goto(r.site + "#/learn/no-such-one")
    r.page.wait_for_function(
        "()=>document.body.innerText.includes("
        "'There is no presentation at that address')", timeout=20000)
    assert not r.page.evaluate(
        "()=>document.documentElement.classList.contains('jv-learn')")


def test_typing_leaves_the_run_button_where_it_was(reader):
    """The box holds its lines at the size it was given: only a line longer
    than those it had makes it wider."""
    r = reader()
    r.follow("learn/xarray-beginner/#12")
    where = ("()=>{const b=document.querySelector('.deck-stage .an-code-run')"
             ".getBoundingClientRect();return Math.round(b.left)}")
    before = r.page.evaluate(where)
    x, y = r.middle("document.querySelector('.deck-stage .an-code-src')")
    top = r.page.evaluate("()=>document.querySelector('.deck-stage "
                          ".an-code-src').getBoundingClientRect().top")
    r.page.mouse.click(x, top + 14)
    r.page.wait_for_function("()=>/an-code-ta/.test("
                             "document.activeElement.className)", timeout=5000)
    r.page.keyboard.press("Home")
    r.page.keyboard.press("Shift+End")
    r.page.keyboard.type("lat, lon = 60, 5")
    r.page.wait_for_timeout(200)
    assert r.page.evaluate(where) == before
    r.page.keyboard.type("  # " + "a much longer line than any it had " * 2)
    r.page.wait_for_timeout(200)
    assert r.page.evaluate(where) > before
