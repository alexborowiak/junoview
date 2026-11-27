"""Two browsers on one live presentation, through a real live server
serving the real app: words typed in one show in the other while the box
is still open, and a change to the slide being typed on waits for the box
to be left, then lands without undoing anything.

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


DECK = {"name": "talk", "slides": [
    {"sid": "s0", "layout": "blank", "annots": [
        {"oid": "o1", "k": "text", "x": 8, "y": 10, "w": 60, "text": "Hello"},
        {"oid": "o2", "k": "text", "x": 8, "y": 45, "w": 60,
         "text": "Second"},
        {"oid": "o3", "k": "text", "x": 8, "y": 75, "w": 60,
         "text": "Third"}]},
    {"sid": "s1", "layout": "blank", "annots": [
        {"oid": "o4", "k": "text", "x": 8, "y": 10, "w": 60,
         "text": "Other slide"}]}]}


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


def _room(server):
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "talk", "deck": json.dumps(DECK),
        "invites": [{"role": "edit", "mode": "link"}]},
        key=server.store.host_key)
    assert st == 200, j
    return api, j["room"], j["invites"][0]["id"], j["token"]


def _join(browser, server, room, iid, nick):
    ctx = browser.new_context(viewport={"width": 1366, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
    pg.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
    pg.fill("#ask-rows input", nick)
    pg.click("#ask-ok")
    pg.wait_for_function("window.SemLiveInfo&&window.SemLiveInfo()"
                         "&&window.SemLiveInfo().opsOk", timeout=30000)
    pg.wait_for_selector(".an-item[data-idx='0']")
    pg.wait_for_timeout(500)
    return ctx, pg, errs


def _text(pg, i):
    return pg.evaluate(
        f"(document.querySelector(\".an-item[data-idx='{i}']\")||{{}})"
        ".textContent||''")


def _centre(pg, sel):
    return pg.evaluate(
        "(s)=>{const r=document.querySelector(s).getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", sel)


def _open_box(pg, i):
    pg.mouse.dblclick(*_centre(pg, f".an-item[data-idx='{i}']"))
    pg.wait_for_timeout(250)
    pg.keyboard.press("End")


def test_typing_shows_in_the_other_browser_while_the_box_is_open(
        server, browser):
    api, room, iid, owner = _room(server)
    a_ctx, a, a_errs = _join(browser, server, room, iid, "Ann")
    b_ctx, b, b_errs = _join(browser, server, room, iid, "Bo")
    try:
        # Ann types into the first box and stays in it
        _open_box(a, 0)
        a.keyboard.type(" world", delay=40)
        b.wait_for_function(
            "document.querySelector(\".an-item[data-idx='0']\")"
            ".textContent.indexOf('Hello world')>=0", timeout=4000)
        assert a.evaluate("document.activeElement.isContentEditable")
        # Bo types into the second box while Ann is still in hers: Bo's
        # words wait on Ann's screen (a redraw would shut her box)...
        _open_box(b, 1)
        b.keyboard.type(" box", delay=40)
        b.mouse.click(1300, 780)      # Bo leaves his box
        a.wait_for_function("window.SemLiveInfo().held>0", timeout=4000)
        assert "Second box" not in _text(a, 1)
        assert a.evaluate("document.activeElement.isContentEditable")
        a.keyboard.type("!", delay=40)
        # ...and land when she leaves hers, with nothing of either undone
        a.mouse.click(1300, 780)
        a.wait_for_function(
            "document.querySelector(\".an-item[data-idx='1']\")"
            ".textContent.indexOf('Second box')>=0", timeout=4000)
        b.wait_for_function(
            "document.querySelector(\".an-item[data-idx='0']\")"
            ".textContent.indexOf('Hello world!')>=0", timeout=4000)
        a.wait_for_timeout(800)
        d = json.loads(call(f"{api}/rooms/{room}/deck", tok=owner)[1]["deck"])
        texts = [o["text"] for o in live._main_deck(d)["slides"][0]["annots"]]
        assert texts[:2] == ["Hello world!", "Second box"]
        for pg in (a, b):
            got = pg.evaluate("window.SemLiveDeck()")
            assert [o["text"] for o in got["screen"]["slides"][0]["annots"]][
                :2] == ["Hello world!", "Second box"]
            assert got["screen"]["slides"] == got["base"]["slides"]
        # a box deleted in one goes in the other
        a.mouse.click(*_centre(a, ".an-item[data-idx='2']"))
        a.wait_for_timeout(200)
        a.keyboard.press("Delete")
        b.wait_for_function(
            "!document.querySelector(\".an-item[data-idx='2']\")",
            timeout=4000)
        assert not a_errs and not b_errs, (a_errs, b_errs)
    finally:
        a_ctx.close()
        b_ctx.close()
