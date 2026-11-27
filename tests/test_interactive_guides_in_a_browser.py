"""Each interactive guide, done in a browser.

tests/test_interactive_guides.py reads the three lists and runs the
stepping; this serves a web build with the example in it and does what each
sign says, as someone following it would: the click lands on what the sign
rings. Every sign has to be on screen and clear of the thing it points at,
in a laptop-sized window (1316x670) and in a small one.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
Written for Playwright; where it is not installed it runs through
tests/pwshim (see tests/conftest.py).
"""

from __future__ import annotations

import functools
import http.server
import os
import threading

import pytest

from junoview import web
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SEEN = ("try{localStorage.setItem('junoview:intro','1');"
        "localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
STATE = "()=>SemApp.guideState?SemApp.guideState():null"
RING = """()=>{const r=document.querySelector('.gd-ring');if(!r)return null;
  const b=r.getBoundingClientRect();
  return [b.left+b.width/2,b.top+b.height/2,b.left,b.top,b.width,b.height];}"""
SIGN = """()=>{const n=document.querySelector('.gd-note'),
    r=document.querySelector('.gd-ring');
  if(!n) return null;
  const a=n.getBoundingClientRect(),b=r?r.getBoundingClientRect():null;
  return {on:a.left>=0&&a.top>=0&&a.right<=innerWidth&&a.bottom<=innerHeight,
    over:!!b&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom,
    words:n.querySelector('.gd-t').textContent};}"""
OBJECTS = """()=>SemApp.deckAnnots().map(a=>({k:a.k,name:a.name||'',w:a.w,
  h:a.h,size:a.size,b:!!a.b,color:a.color||'',lid:a.lid||'',
  lnk:(a.lnk||[]).map(l=>l.k).sort()}))"""


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setattr(web, "find_gifs", lambda: None)
    out = tmp_path_factory.mktemp("guides") / "site"
    build_web(out)
    mp.undo()
    handler = functools.partial(_Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()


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


def _open(chromium, site, width=1316, height=670, motion="no-preference"):
    ctx = chromium.new_context(viewport={"width": width, "height": height},
                               reduced_motion=motion)
    ctx.add_init_script(SEEN)
    for url in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**"):
        ctx.route(url, lambda r: r.abort())
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site, wait_until="load")
    page.wait_for_function("!!window.SemApp&&!!document.querySelector("
                           "'#welcome-gdmenu .wj-exitem')")
    return ctx, page, errors


def _start(page, guide: str) -> None:
    """Home's Guides menu, then the guide's row."""
    page.evaluate("()=>document.getElementById('welcome-guides').click()")
    assert page.evaluate(
        "()=>!document.getElementById('welcome-gdmenu').hidden")
    page.evaluate("g=>document.querySelector('#welcome-gdmenu "
                  "[data-guide=\"'+g+'\"]').click()", guide)
    page.wait_for_function(
        "g=>{const s=SemApp.guideState&&SemApp.guideState();"
        "return !!s&&s.id===g&&s.drawn;}", arg=guide, timeout=40000)
    page.wait_for_timeout(900)


def _follow(page, until: str = "", most: int = 12) -> list[str]:
    """Do what each sign says until the guide ends (or a sign starting with
    ``until`` shows); the words of every sign met, in order."""
    met: list[str] = []
    for _ in range(most):
        st = page.evaluate(STATE)
        if not st or st["ended"]:
            break
        sign = page.evaluate(SIGN)
        assert sign and sign["on"] and not sign["over"], (st, sign)
        assert sign["words"] == st["say"]
        met.append(st["say"])
        if until and st["say"].startswith(until):
            break
        c = page.evaluate(RING)
        if st["say"].startswith("Hold Shift"):
            page.keyboard.down("Shift")
            page.mouse.click(c[0], c[1])
            page.keyboard.up("Shift")
        elif st["say"].startswith("Type"):
            page.keyboard.type("print(2 + 2)")
        elif "Ctrl+B" in st["say"]:
            page.mouse.click(c[0], c[1])
            page.wait_for_timeout(300)
            page.keyboard.press("Control+b")
        else:
            page.mouse.click(c[0], c[1])
        page.wait_for_function(
            "s=>{const n=SemApp.guideState();return !n||n.ended||n.say!==s;}",
            arg=st["say"], timeout=8000)
        page.wait_for_timeout(1000)
    return met


def test_home_lists_the_guides_and_the_style_system_one_runs(chromium, site):
    ctx, page, errors = _open(chromium, site)
    try:
        assert page.evaluate(
            "()=>[...document.querySelectorAll('#welcome-gdmenu .wj-exitem')]"
            ".map(b=>b.textContent.trim())") == [
                "Style system", "Runnable code", "Link two pictures",
                "Link text styles"]
        _start(page, "styles")
        assert page.evaluate("()=>SemApp.deckState().name") == \
            "Style system guide"
        # one heading was changed by hand ...
        sizes = "()=>SemApp.deckPres().slides.map(s=>s.annots[0].size)"
        assert page.evaluate(sizes) == [3.4, 5, 5]
        met = _follow(page)
        assert met == ["Click Style system", "One heading does not match",
                       "Click + to make every heading bigger", "Click Close"]
        # ... and now all three match, bigger, with the screen closed
        after = page.evaluate(sizes)
        assert len(set(after)) == 1 and after[0] > 5
        assert not page.evaluate("()=>!!document.getElementById('deck-design')")
        end = page.evaluate(STATE)
        assert end["ended"] and end["say"] == "Every heading matches now"
        # the last sign offers the next guide, and starts it
        assert page.evaluate("()=>document.getElementById('gd-next')"
                             ".textContent") == "Next guide: Runnable code"
        page.evaluate("()=>document.getElementById('gd-next').click()")
        page.wait_for_function(
            "()=>{const s=SemApp.guideState();return !!s&&s.id==='code'"
            "&&s.drawn;}", timeout=40000)
        assert page.evaluate("()=>SemApp.deckState().name") == \
            "Runnable code guide"
        assert errors == []
    finally:
        ctx.close()


def test_the_runnable_code_guide_puts_a_box_on_the_slide(chromium, site):
    ctx, page, errors = _open(chromium, site)
    try:
        _start(page, "code")
        met = _follow(page)
        assert met == ["Click Objects", "Click Runnable code",
                       "Click on the slide", "Type print(2 + 2)", "Click Run"]
        box = [a for a in page.evaluate("()=>SemApp.deckAnnots()")
               if a["k"] == "code"]
        assert len(box) == 1 and box[0]["text"] == "print(2 + 2)"
        assert box[0].get("run") == 1
        assert page.evaluate(STATE)["ended"]
        assert errors == []
    finally:
        ctx.close()


def test_the_link_guides_link_what_they_point_at(chromium, site):
    ctx, page, errors = _open(chromium, site)
    try:
        _start(page, "link")
        met = _follow(page, until="Drag a corner")
        assert met == ["Click this picture",
                       "Hold Shift and click this picture", "Click Link",
                       "Click Link", "Drag a corner of this picture"]
        pics = {a["name"]: a for a in page.evaluate(OBJECTS) if a["name"]}
        big, small = pics["Big picture"], pics["Small picture"]
        assert big["lnk"] == ["h", "w"] and small["lid"]
        # (a linked picture keeps its own shape, so not to the hundredth)
        assert abs(big["w"] - small["w"]) < 0.5
        # the other guide, from where this one stands
        page.evaluate("()=>SemApp.guideStart('linktext')")
        page.wait_for_function(
            "()=>{const s=SemApp.guideState();return !!s&&s.id==='linktext'"
            "&&s.drawn;}", timeout=40000)
        page.wait_for_timeout(900)
        met = _follow(page)
        assert met == ["Click this label", "Hold Shift and click this label",
                       "Click Link", "Tick Text style", "Click Link",
                       "Click this label and press Ctrl+B"]
        labels = {a["name"]: a for a in page.evaluate(OBJECTS) if a["name"]}
        one, two = labels["First label"], labels["Second label"]
        assert "text" in one["lnk"]
        assert (one["size"], one["color"], one["b"]) == (
            two["size"], two["color"], True) and two["b"]
        assert page.evaluate(STATE)["ended"]
        assert errors == []
    finally:
        ctx.close()


def test_a_guide_starts_fresh_steps_back_and_ends_when_left(chromium, site):
    # a small window, less motion asked for: the signs still fit
    ctx, page, errors = _open(chromium, site, width=1000, height=600,
                              motion="reduce")
    try:
        _start(page, "styles")
        _follow(page, until="Click +")
        # the Style system closed under the sign: back to the step that
        # opens it
        page.evaluate("()=>document.getElementById('dg-close').click()")
        page.wait_for_function(
            "()=>SemApp.guideState().say==='Click Style system'",
            timeout=5000)
        page.wait_for_timeout(900)
        _follow(page)
        assert page.evaluate(STATE)["ended"]
        changed = page.evaluate("()=>SemApp.deckPres().slides[0].annots[0]"
                                ".size")
        assert changed > 5
        # Help's menu starts it again, on the example as it ships
        page.evaluate("()=>{document.getElementById('helpdlg').hidden=false;"
                      "document.getElementById('help-guides').click();}")
        page.evaluate("()=>document.querySelector('#help-gdmenu "
                      "[data-guide=\"styles\"]').click()")
        page.wait_for_function(
            "()=>{const s=SemApp.guideState();return !!s&&!s.ended&&s.drawn;}",
            timeout=40000)
        assert page.evaluate("()=>document.getElementById('helpdlg').hidden")
        assert page.evaluate("()=>SemApp.deckPres().slides[0].annots[0]"
                             ".size") == 3.4
        # Stop guide takes the sign away; leaving for Home ends a guide too
        page.evaluate("()=>document.getElementById('gd-stop').click()")
        assert page.evaluate(STATE) is None
        assert not page.evaluate("()=>!!document.querySelector('.gd-layer')")
        page.evaluate("()=>SemApp.guideStart('styles')")
        page.wait_for_function(
            "()=>{const s=SemApp.guideState();return !!s&&s.drawn;}",
            timeout=40000)
        page.evaluate("()=>{location.hash='#/home';}")
        page.wait_for_function("()=>SemApp.guideState()===null", timeout=5000)
        assert not page.evaluate("()=>!!document.querySelector('.gd-layer')")
        assert errors == []
    finally:
        ctx.close()
