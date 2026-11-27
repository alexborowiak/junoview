"""Follow along in two browsers through a real live server.

The presenter's slide and pointer reach the follower, who can look around
on their own, rejoin, comment, and cannot edit.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os

import pytest

from junoview.server import live
from test_live_server import call


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


DECK = {"name": "lecture", "slides": [
    {"sid": f"s{i}", "layout": "blank", "annots": [
        {"oid": f"o{i}", "k": "text", "x": 10, "y": 10, "w": 60,
         "text": f"Slide {i + 1}"}]} for i in range(3)]}


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    _need_browser()
    run = live.start_live_server(
        port=0, data=tmp_path_factory.mktemp("live"), quiet=True)
    try:
        yield run
    finally:
        run.stop()


@pytest.fixture(scope="module")
def browser(server):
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


def _ctx(browser, w=1366, h=800):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-live:nick','Alex');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    return ctx, pg, errs


def _info(pg):
    return pg.evaluate("window.SemLiveInfo&&window.SemLiveInfo()")


def _box(pg, sel):
    return pg.evaluate(
        "(s)=>{const e=document.querySelector(s);if(!e)return null;"
        "const r=e.getBoundingClientRect();"
        "return [r.left,r.top,r.width,r.height]}", sel)


def _shot(pg, name):
    """JUNOVIEW_LIVE_SHOTS=<folder>: the follower's screen, to look at"""
    folder = os.environ.get("JUNOVIEW_LIVE_SHOTS")
    if folder:
        pg.screenshot(path=os.path.join(folder, f"follow-{name}.png"))


def _bar_button(pg, words):
    """the bar's button that says `words`: its middle, or None"""
    return pg.evaluate(
        "(w)=>{const b=[...document.querySelectorAll('.live-follow button')]"
        ".find(x=>x.textContent.indexOf(w)>=0);if(!b)return null;"
        "const r=b.getBoundingClientRect();"
        "return [r.left+r.width/2,r.top+r.height/2]}", words)


def _press(pg, words):
    at = _bar_button(pg, words)
    assert at, words
    pg.mouse.click(*at)


def test_a_follower_follows_looks_around_rejoins_and_comments(
        server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "lecture", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link",
                     "ahead": True}]}, key=key)   # every slide
    assert st == 200, j
    room, iid, owner = j["room"], j["invites"][0]["id"], j["token"]

    p_ctx, p, p_errs = _ctx(browser)
    f_ctx, f, f_errs = _ctx(browser, 1000, 700)
    try:
        # the presenter opens it as its owner (the Servers page's Open)
        p.goto(server.url + "/", wait_until="load")
        p.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        p.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        p.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".canLead", timeout=30000)
        p.wait_for_selector(".film-row[data-idx='2']")

        # the follower opens the link and lands in the show
        f.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.fill("#ask-rows input", "Stu")
        f.click("#ask-ok")
        f.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".follow&&window.SemLiveInfo().mode==='view'",
                            timeout=30000)
        f.wait_for_selector(".live-follow:not([hidden])")

        # the presenter goes to slide 3: the follower goes with them
        p.click(".film-row[data-idx='2']")
        f.wait_for_function("window.SemLiveInfo().cur===2", timeout=5000)
        assert "Following Alex, slide 3" in f.text_content(
            ".live-follow-what")
        # ...and the pointer: the middle of the presenter's slide is the
        # middle of the follower's, whatever the window
        x, y, w, h = _box(p, "#deck-stage .slide")
        p.mouse.move(x + w * 0.5, y + h * 0.25)
        f.wait_for_selector(".live-lead-dot:not([hidden])", timeout=5000)
        f.wait_for_timeout(400)
        dx, dy, dw, dh = _box(f, "#deck-stage .slide")
        lx, ly, _, _ = _box(f, ".live-lead-dot")
        cx, cy = lx, ly        # the arrow's tip is its corner
        assert abs((cx - dx) / dw - 0.5) < 0.03
        assert abs((cy - dy) / dh - 0.25) < 0.03
        _shot(f, "following")

        # looking back a slide is looking around on their own...
        f.keyboard.press("ArrowLeft")
        f.wait_for_function("window.SemLiveInfo().following===false",
                            timeout=3000)
        assert _info(f)["cur"] == 1
        assert f.is_hidden(".live-lead-dot")
        p.click(".film-row[data-idx='0']")
        f.wait_for_function(
            "document.querySelector('.live-follow-what').textContent"
            ".indexOf('Alex is on slide 1')>=0", timeout=5000)
        assert _info(f)["cur"] == 1           # not moved by the presenter
        _shot(f, "looking-around")
        # on a phone the bar fits the width, its buttons on one row
        f.set_viewport_size({"width": 375, "height": 700})
        f.wait_for_timeout(400)
        fit = f.evaluate(
            "(()=>{const b=document.querySelector('.live-follow'),"
            "r=b.getBoundingClientRect(),row=b.querySelector("
            "'.live-follow-row'),tops=[...row.children].map(x=>{const q=x"
            ".getBoundingClientRect();return Math.round((q.top+q.bottom)/2)})"
            ";return {left:r.left,"
            "right:r.right,over:row.scrollWidth-row.clientWidth,"
            "rows:new Set(tops).size,w:document.documentElement.clientWidth}"
            "})()")
        _shot(f, "phone")
        assert fit["left"] >= 0 and fit["right"] <= fit["w"], fit
        assert fit["over"] <= 0 and fit["rows"] == 1, fit
        f.set_viewport_size({"width": 1000, "height": 700})
        f.wait_for_timeout(300)
        # ...no other key reaches the editor...
        f.keyboard.press("e")
        f.keyboard.press("Escape")
        f.wait_for_timeout(300)
        assert _info(f)["mode"] == "view"
        # ...and Rejoin live goes back to the presenter
        _press(f, "Rejoin live")
        f.wait_for_function("window.SemLiveInfo().following&&"
                            "window.SemLiveInfo().cur===0", timeout=3000)

        # a comment from the follower reaches the presenter's slide
        _press(f, "Comment")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok")
        f.fill("#ask-in", "What is on the next slide?")
        f.click("#ask-ok")
        p.wait_for_function(
            "(window.SemLiveDeck().screen.slides[0].comments||[])"
            ".some(c=>c.text==='What is on the next slide?'&&c.by==='Stu')",
            timeout=5000)

        # the presenter turns comments off: the follower's bar says so
        st, _, _ = call(f"{api}/rooms/{room}/invites/{iid}", "POST",
                        {"talk": False}, tok=owner)
        assert st == 200
        f.wait_for_function(
            "document.querySelector('.live-follow').textContent"
            ".indexOf('Comments are off')>=0", timeout=5000)
        assert _bar_button(f, "Comment") is None
        # the presenter's pill counts the follower, and the follow link's
        # switches are in the Links tab
        p.wait_for_function("window.SemLiveInfo().followers===1",
                            timeout=30000)
        assert "1 following" in p.text_content("#live-pill")
        # opening it as its owner opens the panel at Links already
        if p.is_hidden(".live-panel"):
            p.click("#live-pill")
        p.wait_for_selector(".live-panel:not([hidden])")
        p.evaluate("[...document.querySelectorAll('.live-tabs button')]"
                   ".find(b=>b.textContent==='Links').click()")
        p.wait_for_function(
            "document.querySelector('.live-panel').textContent"
            ".indexOf('Followers can comment and chat')>=0", timeout=5000)
        assert "Mute followers" in p.text_content(".live-panel")
        _shot(p, "presenter-links")
        assert not p_errs and not f_errs, (p_errs, f_errs)
    finally:
        p_ctx.close()
        f_ctx.close()
