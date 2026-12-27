"""The Playwright stand-in (tests/pwshim) does what the browser suites lean on.

The opt-in browser suites import ``playwright.sync_api``. On a machine
without Playwright, conftest.py puts tests/pwshim first on sys.path when
``JUNOVIEW_BROWSER_TESTS=1``, and they run through it over CDP and a local
Edge or Chrome. Its pure halves run in the ordinary suite; the live half
drives a real browser and is opt-in like every other browser check. Both
load the shim by its path, so they test the shim even where the real
Playwright is installed and answers to the name.
"""

from __future__ import annotations

import importlib.util
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

PWSHIM = Path(__file__).with_name("pwshim")
_spec = importlib.util.spec_from_file_location(
    "jv_pwshim_sync_api", PWSHIM / "playwright" / "sync_api.py")
assert _spec and _spec.loader
shim = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shim)


def test_the_stand_in_is_used_only_where_playwright_is_not():
    on = str(PWSHIM) in sys.path
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        assert not on    # an ordinary run never sees it
        return
    spec = importlib.util.find_spec("playwright")
    answers = spec is not None and spec.origin is not None and \
        Path(spec.origin).parent.parent == PWSHIM
    assert on == answers  # first on the path only when nothing else is


def test_a_route_glob_reads_as_playwrights_does():
    cdn = shim._matcher("https://cdn.jsdelivr.net/**")
    assert cdn("https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js")
    assert not cdn("http://127.0.0.1:8000/static/app.js")
    deck = shim._matcher("**/static/deck.*.js")
    assert deck("http://127.0.0.1:5/static/deck.1a2b.js")
    assert not deck("http://127.0.0.1:5/static/deck/x.js")  # '*' stops at /
    emb = shim._matcher("**/api/emb*")
    assert emb("http://127.0.0.1:5/api/emb?id=c1")     # the query too
    either = shim._matcher("**/*.{css,js}")
    assert either("http://h/a.css") and not either("http://h/a.png")


def test_a_selector_may_end_in_words_and_in_which():
    of = shim._steps_of
    assert of("#a .b > button") == [["#a .b > button", None, None]]
    assert of("#a button:has-text('Say \"x\" (2)')") == [
        ["#a button", 'Say "x" (2)', None]]
    assert of('#a button:has-text("One") >> nth=1') == [
        ["#a button", "One", 1]]
    assert of("li >> nth=-1") == [["li", None, -1]]
    assert of("text=Say it >> nth=0") == [["*", {"own": "Say it"}, 0]]
    assert of(r"#a b:text-matches('^\\d$')") == [
        ["#a b", {"re": r"^\d$", "flags": ""}, None]]
    assert of("li:not(.x)", "words") == [["li:not(.x)", None, None],
                                         [None, "words", None]]


def test_a_key_combo_splits_into_its_keys():
    split = shim._split_combo
    assert split("Control+Shift+ArrowRight") == [
        "Control", "Shift", "ArrowRight"]
    assert split("+") == ["+"] and split("Control++") == ["Control", "+"]


def _keyboard():
    sent: list = []
    page = SimpleNamespace(conn=SimpleNamespace(
        send=lambda method, params=None, **_: sent.append(params)))
    return shim.Keyboard(page), sent


def test_a_dot_is_typed_not_deleted():
    """ord('.') is 46, VK_DELETE: a '.' sent by its ord would delete the
    character before it instead of typing"""
    kb, sent = _keyboard()
    kb.type("a.")
    down = [e for e in sent if e["type"] == "keyDown"]
    assert [(e["key"], e["text"], e["windowsVirtualKeyCode"])
            for e in down] == [("a", "a", 65), (".", ".", 190)]


def test_a_shortcut_sends_no_text_and_holds_its_modifier():
    kb, sent = _keyboard()
    kb.press("Control+z")
    assert [(e["type"], e["key"], e["modifiers"]) for e in sent] == [
        ("rawKeyDown", "Control", 2), ("rawKeyDown", "z", 2),
        ("keyUp", "z", 2), ("keyUp", "Control", 0)]
    assert "text" not in sent[1]
    kb, sent = _keyboard()
    kb.press("Shift+a")       # Shift alone still types, in capitals
    assert sent[1]["key"] == "A" and sent[1]["text"] == "A"


# ---------------------------------------------------------------- live

PAGE = b"""<!doctype html><title>stand-in</title>
<script src="/cdn/lib.js"></script>
<input id="t"><select id="s"><option value="a">Apple</option>
<option value="b">Banana</option></select>
<button id="b" onclick="this.dataset.n=(+this.dataset.n||0)+1">Press</button>
<a id="pop" href="/?popup" target="_blank">Open</a>
<div id="cover" hidden style="position:fixed;inset:0;background:#fff"></div>
<script>addEventListener('beforeunload',e=>{
  if(window.dirty){e.preventDefault();e.returnValue=''}})</script>"""


class _Page(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 -- http.server's name for it
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def site():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Page)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        try:
            b = shim.sync_playwright().start().chromium.launch()
        except shim.Error as e:
            pytest.skip(f"the stand-in will not launch here: {e}")
        yield b, f"http://127.0.0.1:{srv.server_address[1]}/"
        b.close()
    finally:
        srv.shutdown()


def test_a_page_is_driven_as_playwright_drives_one(site):
    b, url = site
    ctx = b.new_context(viewport={"width": 800, "height": 600})
    ctx.add_init_script("window.__early=1")
    ctx.route("**/cdn/**", lambda r: r.fulfill(
        status=200, body="window.__lib=1", content_type="text/javascript"))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url)
    assert pg.evaluate("[window.__early,window.__lib,innerWidth]") == [
        1, 1, 800]
    # the media Playwright gives every page: not this laptop's contrast
    # theme, motion not reduced, a light scheme, a mouse that hovers
    assert pg.evaluate("""['(forced-colors: active)',
        '(prefers-reduced-motion: reduce)','(prefers-color-scheme: light)',
        '(hover: hover)','(pointer: fine)'].map(q=>matchMedia(q).matches)
        """) == [False, False, True, True, True]
    pg.fill("#t", "a.b")
    pg.keyboard.type(".c")
    assert pg.input_value("#t") == "a.b.c"
    assert pg.select_option("#s", "Banana") == ["b"]
    pg.click("#b")
    pg.locator("button", has_text="press").click()   # case-insensitive
    pg.click("button:has-text('PRESS') >> nth=0")
    assert pg.get_attribute("#b", "data-n") == "3"
    assert pg.query_selector("button:has-text('nothing')") is None
    # the button itself, not the page around it
    assert pg.get_attribute("text=pres", "id") == "b"
    assert pg.locator("button:text-matches('^Pre')").count() == 1
    h = pg.query_selector("#b")
    assert pg.evaluate("e=>e.nodeName", h) == "BUTTON"
    assert pg.evaluate("function(){return 7}") == 7
    # a wait is over when the page finds its answer truthy -- a function
    # is, though it comes back to Python as None
    pg.evaluate("setTimeout(()=>{window.hook=()=>1},300)")
    assert pg.wait_for_function("()=>window.hook", timeout=3000)
    # a click Playwright would refuse: something else is on top
    pg.evaluate("document.getElementById('cover').hidden=false")
    with pytest.raises(shim.TimeoutError, match="intercepts"):
        pg.click("#b", timeout=600)
    pg.evaluate("document.getElementById('cover').hidden=true")
    pg.evaluate("setTimeout(()=>{throw new Error('boom')})")
    pg.wait_for_timeout(200)
    assert any("boom" in e for e in errs), errs
    # past a leave guard: the beforeunload is accepted, as Playwright's is
    pg.evaluate("window.dirty=true")
    pg.reload()
    assert pg.evaluate("window.dirty") is None
    with ctx.expect_page() as info:
        pg.click("#pop")
    pop = info.value
    pop.wait_for_load_state()
    assert pop.evaluate("location.search") == "?popup"
    ctx.close()


def test_a_phone_is_a_small_screen_and_a_finger(site):
    """is_mobile and has_touch taken and not acted on would pass a test
    about phones on a small desktop window"""
    b, url = site
    ctx = b.new_context(viewport={"width": 390, "height": 664},
                        device_scale_factor=3, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url)
    # a page that names no viewport is laid out 980 wide, as a phone does
    assert pg.evaluate("[screen.width,innerWidth,devicePixelRatio]") == [
        390, 980, 3]
    assert pg.evaluate("""['(hover: hover)','(pointer: coarse)'].map(
        q=>matchMedia(q).matches)""") == [False, True]
    pg.evaluate("addEventListener('click',e=>{window.by=e.pointerType})")
    pg.tap("#b")
    pg.wait_for_function("window.by==='touch'", timeout=3000)
    assert pg.get_attribute("#b", "data-n") == "1"
    # the page has the whole screen: a stroke low on it is the page's to take
    pg.goto("data:text/html,<meta name=viewport content=width=device-width>"
            "<div id=o style='position:fixed;inset:0'></div><script>"
            "o.addEventListener('touchmove',e=>{e.preventDefault();"
            "window.took=e.defaultPrevented},{passive:false})</script>")
    pg.wait_for_timeout(300)
    cdp = ctx.new_cdp_session(pg)
    for kind, at in (("touchStart", [{"x": 80, "y": 640}]),
                     ("touchMove", [{"x": 200, "y": 640}]),
                     ("touchEnd", [])):
        cdp.send("Input.dispatchTouchEvent",
                 {"type": kind, "touchPoints": at})
    pg.wait_for_function("window.took===true", timeout=3000)
    ctx.close()
    ctx = b.new_context()
    pg = ctx.new_page()
    pg.goto(url)
    with pytest.raises(shim.Error, match="has_touch"):
        pg.tap("#b")
    ctx.close()


def test_a_browser_left_open_goes_with_its_playwright(site):
    """a suite that fails inside `with sync_playwright()` before its own
    close: Playwright's driver takes the browser with it, and so must
    this -- or an Edge stays running and its profile stays on disk"""
    with shim.sync_playwright() as p:
        b = p.chromium.launch()
        b.new_context().new_page()
    assert b._proc.poll() is not None
    assert not Path(b._profile).exists()
