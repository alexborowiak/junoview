"""Chat for a talk, in browsers through a real live server.

A follower asks the host privately; the host reads it in a chat window of
its own (a new window with the same sign-in, and another computer by a
chat link), with a sound; the presenter's panel leaves the slide while
presenting.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import urllib.parse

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
         "text": f"Slide {i + 1}"}]} for i in range(2)]}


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


def _ctx(browser, nick, w=1366, h=800):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        f"localStorage.setItem('jv-live:nick','{nick}');}}catch(e){{}}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    return ctx


def _page(ctx, errs):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    return pg


def _shot(pg, name):
    folder = os.environ.get("JUNOVIEW_LIVE_SHOTS")
    if folder:
        pg.screenshot(path=os.path.join(folder, f"chat-{name}.png"))


def _click_text(pg, sel, words):
    at = pg.evaluate(
        "([s,w])=>{const b=[...document.querySelectorAll(s)].find(x=>"
        "x.textContent.indexOf(w)>=0&&x.getClientRects().length);if(!b)"
        "return null;const r=b.getBoundingClientRect();"
        "return [r.left+r.width/2,r.top+r.height/2]}", [sel, words])
    assert at, words
    pg.mouse.click(*at)


def test_a_private_question_reaches_the_hosts_chat_window(server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "lecture", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link"}]}, key=key)
    assert st == 200, j
    room, iid, owner = j["room"], j["invites"][0]["id"], j["token"]
    errs: list = []
    host = _ctx(browser, "Alex")
    other = _ctx(browser, "Alex laptop", 480, 800)
    stu = _ctx(browser, "Stu", 1000, 700)
    try:
        p = _page(host, errs)
        p.goto(server.url + "/", wait_until="load")
        p.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        p.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        p.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".canLead", timeout=30000)
        # the host's chat in a window of its own: this browser's sign-in
        w = _page(host, errs)
        w.goto(f"{server.url}/#junoview-live-chat={room}@"
               + urllib.parse.quote(server.url, safe=""), wait_until="load")
        w.wait_for_function("window.SemLiveChatPage&&window.SemLiveChatPage()"
                            "&&window.SemLiveChatPage().admin", timeout=30000)
        w.mouse.click(200, 300)   # a click lets the page play sounds
        # ...and on another computer, by a chat link (an admin link)
        st, inv, _ = call(f"{api}/rooms/{room}/invites", "POST",
                          {"role": "admin", "mode": "link"}, tok=owner)
        o = _page(other, errs)
        o.goto(f"{server.url}/#junoview-live-chat={room}.{inv['id']}",
               wait_until="load")
        o.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        assert "Open the chat of" in o.text_content("#ask-t")
        o.click("#ask-ok")
        o.wait_for_function("window.SemLiveChatPage()&&"
                            "window.SemLiveChatPage().admin", timeout=30000)

        # the follower asks the host privately, from the bar's Chat
        f = _page(stu, errs)
        f.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.click("#ask-ok")
        f.wait_for_selector(".live-follow:not([hidden])", timeout=30000)
        _click_text(f, ".live-follow button", "Chat")
        f.wait_for_selector(".live-panel:not([hidden]) .live-chat-to")
        f.select_option(".live-panel .live-chat-to", "host")
        f.fill(".live-panel .live-chat-in", "Is this on the exam?")
        f.keyboard.press("Enter")
        for pg in (w, o):
            pg.wait_for_function(
                "document.querySelector('.live-chatpage').textContent"
                ".indexOf('Is this on the exam?')>=0", timeout=5000)
            assert "private question" in pg.text_content(".live-chatpage")
        assert w.evaluate("window.SemLiveChatPage().chimes") >= 1
        f.wait_for_function(
            "document.querySelector('.live-panel').textContent"
            ".indexOf('only to the host')>=0", timeout=5000)
        # the host answers everyone from the other computer
        o.fill(".live-chatpage .live-chat-in", "No, it is not")
        o.keyboard.press("Enter")
        f.wait_for_function(
            "document.querySelector('.live-panel').textContent"
            ".indexOf('No, it is not')>=0", timeout=5000)
        _shot(w, "host-window")
        _shot(f, "follower")
        # presenting, the presenter's own panel leaves the slide
        p.evaluate("window.SemLiveInfo()")
        if p.is_hidden(".live-panel"):
            p.click("#live-pill")
        p.wait_for_selector(".live-panel:not([hidden])")
        p.click("#dc-play")
        p.wait_for_function("window.SemLiveInfo().mode==='view'",
                            timeout=5000)
        assert p.evaluate("getComputedStyle(document.querySelector("
                          "'.live-panel')).display") == "none"
        assert not errs, errs
    finally:
        for c in (host, other, stu):
            c.close()
