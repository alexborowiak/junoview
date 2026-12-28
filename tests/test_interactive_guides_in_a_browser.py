"""Each interactive guide, done in a browser.

tests/test_interactive_guides.py reads the lists and runs the stepping;
this serves a web build and does what each sign says, as someone following
it would: the click lands on what the sign rings. Every sign has to be on
screen, and clear of the thing it points at, in a laptop-sized window
(1316x670) and in a small one. A guide started from Home works in a
practice file that no list shows; one started in an open presentation
works on a practice slide that goes when it ends.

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
        "localStorage.setItem('plotline-tour','1');%s}catch(e){}")
EDITOR_SEEN = "localStorage.setItem('plotline-tour-editor','1');"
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
    next:!!document.getElementById('gd-go'),
    words:n.querySelector('.gd-t').textContent};}"""
OBJECTS = """()=>SemApp.deckAnnots().map(a=>({k:a.k,name:a.name||'',w:a.w,
  h:a.h,size:a.size,b:!!a.b,color:a.color||'',lid:a.lid||'',
  lnk:(a.lnk||[]).map(l=>l.k).sort()}))"""
RECENT = "()=>(SemApp.deckRecentNames()||[]).map(p=>p.name)"
#: every guide, and the kind of file it is for
ALL = [("tour-pres", "pres"), ("styles", "pres"), ("code", "pres"),
       ("link", "pres"), ("linktext", "pres"), ("layers", "pres"),
       ("clone", "pres"), ("anim", "pres"), ("story", "pres"),
       ("versions", "pres"), ("history", "pres"), ("scroll", "pres"),
       ("tour-log", "log"), ("proof", "log"), ("track", "log"),
       ("contents", "log"), ("focus", "log"), ("tour-star", "star"),
       ("start", "star"), ("notes", "notes"), ("project", "folder")]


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


def _open(chromium, site, width=1316, height=670, motion="no-preference",
          editor_seen=True):
    ctx = chromium.new_context(viewport={"width": width, "height": height},
                               reduced_motion=motion)
    ctx.add_init_script(SEEN % (EDITOR_SEEN if editor_seen else ""))
    for url in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**"):
        ctx.route(url, lambda r: r.abort())
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site, wait_until="load")
    page.wait_for_function("!!window.SemApp&&!!document.getElementById("
                           "'welcome-guides')")
    return ctx, page, errors


def _side(page, kind: str) -> None:
    page.evaluate("k=>document.getElementById('welcome-side-'+k).click()",
                  kind)
    page.wait_for_timeout(300)


def _wait_drawn(page, guide: str) -> None:
    page.wait_for_function(
        "g=>{const s=SemApp.guideState&&SemApp.guideState();"
        "return !!s&&s.id===g&&s.drawn;}", arg=guide, timeout=40000)
    page.wait_for_timeout(900)


def _start(page, guide: str, kind: str = "pres") -> None:
    """Home's Interactive guides on the kind's side, then the guide's row."""
    _side(page, kind)
    page.evaluate("b=>document.getElementById(b).click()",
                  "welcome-guides" + ("-proj" if kind == "folder" else ""))
    assert page.evaluate("()=>!!document.getElementById('gd-list')")
    page.evaluate("g=>document.querySelector('#gd-list "
                  "[data-guide=\"'+g+'\"]').click()", guide)
    _wait_drawn(page, guide)


def _new(page, kind: str = "pres") -> None:
    """A new file of the kind, named as it offers."""
    _side(page, kind)
    page.evaluate("b=>document.getElementById(b).click()",
                  {"pres": "welcome-new", "log": "welcome-newlog",
                   "star": "welcome-newstar"}[kind])
    page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
    page.keyboard.press("Enter")
    page.wait_for_timeout(900)


def _follow(page, until: str = "", most: int = 16) -> list[str]:
    """Do what each sign says until the guide ends (or a sign starting with
    ``until`` shows); the words of every sign met, in order."""
    met: list[str] = []
    for _ in range(most):
        st = page.evaluate(STATE)
        if not st or st["ended"]:
            break
        sign = page.evaluate(SIGN)
        assert sign and sign["on"], (st, sign)
        # a sign about what to click is never over it
        assert sign["next"] or not sign["over"], (st, sign)
        assert sign["words"] == st["say"]
        met.append(st["say"])
        if until and st["say"].startswith(until):
            break
        c = page.evaluate(RING)
        say = st["say"]
        if say.startswith("Wait for"):
            # the code is running: the guide ends when its answer (or, with
            # Python's download refused here, its error) is under it
            page.wait_for_function(
                "s=>{const n=SemApp.guideState();"
                "return !n||n.ended||n.say!==s;}", arg=say, timeout=60000)
            page.wait_for_timeout(600)
            continue
        if sign["next"]:
            if say.startswith("Type a few"):
                page.mouse.click(c[0], c[1])
                page.keyboard.type(" New words.")
            elif say.startswith(("Give the note a title", "Write something")):
                page.mouse.click(c[0], c[1])
                page.keyboard.type("Words")
            page.evaluate("()=>document.getElementById('gd-go').click()")
        elif say.startswith("Hold Shift"):
            page.keyboard.down("Shift")
            page.mouse.click(c[0], c[1])
            page.keyboard.up("Shift")
        elif say.startswith("Type"):
            page.keyboard.type("print(2 + 2)")
        elif say.startswith("Drag the clone"):
            # the clone lands on top of its first: dragged off to the right
            page.mouse.move(c[0], c[1])
            page.mouse.down()
            page.mouse.move(c[0] + c[4] + 20, c[1], steps=8)
            page.mouse.up()
        elif say.startswith("Drag a corner"):
            # select it, then drag its corner handle (a second go if the
            # first press only selected it)
            for _ in range(2):
                page.mouse.click(c[0], c[1])
                page.wait_for_timeout(400)
                c = page.evaluate(RING)
                hx, hy = c[2] + c[4] - 4, c[3] + c[5] - 4
                page.mouse.move(hx, hy)
                page.mouse.down()
                page.mouse.move(hx + 40, hy + 22, steps=6)
                page.mouse.up()
                page.wait_for_timeout(600)
                now = page.evaluate(STATE)
                if not now or now["ended"] or now["say"] != say:
                    break
                c = page.evaluate(RING) or c
        elif say == "Name the field, then click Add field":
            page.keyboard.type("Status")
            page.mouse.click(c[0], c[1])
        elif "double-click" in say.lower():
            page.mouse.dblclick(c[0], c[1])
        elif "Ctrl+B" in say:
            page.mouse.click(c[0], c[1])
            page.wait_for_timeout(300)
            page.keyboard.press("Control+b")
        else:
            page.mouse.click(c[0], c[1])
        page.wait_for_function(
            "s=>{const n=SemApp.guideState();return !n||n.ended||n.say!==s;}",
            arg=say, timeout=8000)
        page.wait_for_timeout(1000)
    return met


@pytest.mark.parametrize("guide,kind", ALL)
def test_every_guide_can_be_followed_to_its_end(chromium, site, guide, kind):
    ctx, page, errors = _open(chromium, site)
    try:
        _start(page, guide, kind)
        _follow(page)
        st = page.evaluate(STATE)
        assert st and st["ended"], st
        assert errors == []
    finally:
        ctx.close()


def test_from_home_a_guide_makes_a_practice_file_no_list_shows(chromium,
                                                               site):
    ctx, page, errors = _open(chromium, site)
    try:
        _side(page, "pres")
        page.evaluate("()=>document.getElementById('welcome-guides').click()")
        rows = page.evaluate("()=>[...document.querySelectorAll("
                             "'#gd-list .gdl-row[data-guide]')]"
                             ".map(b=>b.dataset.guide)")
        assert rows == [g for g, k in ALL if k == "pres"]
        page.evaluate("()=>document.querySelector('#gd-list "
                      "[data-guide=\"styles\"]').click()")
        _wait_drawn(page, "styles")
        name = page.evaluate("()=>SemApp.deckState().name")
        assert name == "Style system guide"
        assert page.evaluate("n=>SemApp.guidePractice(n)", name)
        # one heading was changed by hand ...
        sizes = "()=>SemApp.deckPres().slides[0].annots.map(a=>a.size)"
        before = page.evaluate(sizes)
        assert before[0] != before[1]
        met = _follow(page)
        assert met == ["Click Style system", "One heading does not match",
                       "Click + to make every heading bigger", "Click Close"]
        after = page.evaluate(sizes)
        assert after[0] == after[1] and after[0] > before[0]
        # the last sign offers the next guide, which takes the practice
        # file's place
        assert page.evaluate("()=>document.getElementById('gd-next')"
                             ".textContent") == "Next guide: Runnable code"
        page.evaluate("()=>document.getElementById('gd-next').click()")
        _wait_drawn(page, "code")
        assert page.evaluate("()=>SemApp.deckState().name") == \
            "Runnable code guide"
        tabs = page.evaluate("()=>[...document.querySelectorAll("
                             "'.top-pres-tab')].map(t=>t.textContent.trim())")
        assert "Style system guide" not in tabs
        page.evaluate("()=>document.getElementById('gd-stop').click()")
        # on no list, and closed without a question
        page.evaluate("()=>{location.hash='#/';}")
        page.wait_for_timeout(1000)
        assert page.evaluate(RECENT) == []
        assert errors == []
    finally:
        ctx.close()


def test_in_an_open_presentation_the_guide_uses_a_practice_slide(chromium,
                                                                 site):
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        name = page.evaluate("()=>SemApp.deckState().name")
        slides = "()=>SemApp.deckPres().slides.length"
        assert page.evaluate(slides) == 1
        page.evaluate("()=>document.getElementById('rbn-guides').click()")
        assert page.evaluate("()=>[...document.querySelectorAll("
                             "'#gd-list .gdl-row[data-guide]')]"
                             ".map(b=>b.dataset.guide)") == \
            [g for g, k in ALL if k == "pres"]
        page.evaluate("()=>document.querySelector('#gd-list "
                      "[data-guide=\"layers\"]').click()")
        _wait_drawn(page, "layers")
        # the same file, with a practice slide after the one on screen
        assert page.evaluate("()=>SemApp.deckState().name") == name
        assert page.evaluate(slides) == 2
        _follow(page)
        objs = {a["name"] for a in page.evaluate(OBJECTS)}
        assert {"Back", "Middle", "Front"} <= objs
        # Done takes it away again
        page.evaluate("()=>document.getElementById('gd-done').click()")
        page.wait_for_timeout(400)
        assert page.evaluate(slides) == 1
        # ... and Keep this slide keeps it
        page.evaluate("()=>SemApp.guideStart('clone')")
        _wait_drawn(page, "clone")
        _follow(page)
        page.evaluate("()=>document.getElementById('gd-keep').click()")
        page.wait_for_timeout(400)
        assert page.evaluate(slides) == 2
        assert errors == []
    finally:
        ctx.close()


def test_an_address_starts_a_guide(chromium, site):
    """#/guide/<id> starts that guide: from a link, for someone who has
    never been to the site, or typed while it is open. The file the guide
    opens takes the address's place, so Back goes where the reader was."""
    ctx = chromium.new_context(viewport={"width": 1316, "height": 670})
    try:
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site + "#/guide/code", wait_until="load")
        page.wait_for_function("!!window.SemApp&&!!SemApp.guideState")
        _wait_drawn(page, "code")
        assert page.evaluate(STATE)["say"] == "Click Insert"
        assert errors == []
    finally:
        ctx.close()
    ctx, page, errors = _open(chromium, site)
    try:
        page.evaluate("()=>{location.hash='#/guide/styles';}")
        _wait_drawn(page, "styles")
        assert page.evaluate("()=>SemApp.deckState().name") == \
            "Style system guide"
        assert page.evaluate("()=>location.hash").startswith("#/pres/")
        page.evaluate("()=>history.back()")
        page.wait_for_function("()=>SemApp.guideState()===null",
                               timeout=5000)
        assert page.evaluate("()=>location.hash") in ("", "#/", "#/home")
        # an id no guide has changes nothing
        page.evaluate("()=>{location.hash='#/guide/nope';}")
        page.wait_for_timeout(800)
        assert page.evaluate(STATE) is None
        assert errors == []
    finally:
        ctx.close()


def test_the_first_presentation_opened_plays_the_basics(chromium, site):
    ctx, page, errors = _open(chromium, site, editor_seen=False)
    try:
        # a new file asks its name first: the guide waits for the answer
        _side(page, "pres")
        page.evaluate("()=>document.getElementById('welcome-new').click()")
        page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
        page.wait_for_timeout(2000)
        assert page.evaluate(STATE) is None
        page.keyboard.press("Enter")
        _wait_drawn(page, "tour-pres")
        # the first sign has no Back; the second goes back to it
        assert not page.evaluate("()=>!!document.getElementById('gd-back')")
        page.evaluate("()=>document.getElementById('gd-go').click()")
        page.wait_for_function(
            "()=>SemApp.guideState().say==='Your slides'", timeout=5000)
        page.evaluate("()=>document.getElementById('gd-back').click()")
        page.wait_for_function(
            "()=>SemApp.guideState().say==='This is the slide'",
            timeout=5000)
        page.wait_for_timeout(900)
        met = _follow(page)
        assert met[0] == "This is the slide" and len(met) == 6
        assert page.evaluate("()=>document.getElementById('gd-more')"
                             ".textContent") == \
            "Show me what Junoview does differently"
        page.evaluate("()=>document.getElementById('gd-more').click()")
        page.wait_for_timeout(300)
        assert page.evaluate(STATE) is None
        assert page.evaluate("()=>document.querySelectorAll("
                             "'#gd-list .gdl-row[data-guide]').length") == \
            len([g for g, k in ALL if k == "pres"])
        # the next one does not
        page.keyboard.press("Escape")
        page.evaluate("()=>{location.hash='#/';}")
        page.wait_for_timeout(1000)
        _new(page)
        page.wait_for_timeout(1500)
        assert page.evaluate(STATE) is None
        assert errors == []
    finally:
        ctx.close()


def test_a_guide_steps_back_and_ends_when_left(chromium, site):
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
        # Help's button lists the guides too
        page.evaluate("()=>{document.getElementById('helpdlg').hidden=false;"
                      "document.getElementById('help-guides').click();}")
        page.evaluate("()=>document.querySelector('#gd-list "
                      "[data-guide=\"code\"]').click()")
        _wait_drawn(page, "code")
        assert page.evaluate("()=>document.getElementById('helpdlg').hidden")
        # Stop guide takes the sign away; leaving for Home ends a guide too
        page.evaluate("()=>document.getElementById('gd-stop').click()")
        assert page.evaluate(STATE) is None
        assert not page.evaluate("()=>!!document.querySelector('.gd-layer')")
        page.evaluate("()=>SemApp.guideStart('code')")
        _wait_drawn(page, "code")
        page.evaluate("()=>{location.hash='#/home';}")
        page.wait_for_function("()=>SemApp.guideState()===null", timeout=5000)
        assert not page.evaluate("()=>!!document.querySelector('.gd-layer')")
        assert errors == []
    finally:
        ctx.close()
