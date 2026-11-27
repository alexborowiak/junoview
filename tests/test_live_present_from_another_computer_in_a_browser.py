"""Presenting to the followers from another computer, in three browsers
through a real live server: the owner at home, the lecture theatre's
computer opened by a Present link, and a follower.

The follower follows home until the lectern starts presenting; then the
lectern, whose slides the follower follows while home's editor moves
pull nothing; Take control at home brings the followers back.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

from junoview.server import live
from test_live_follow_along_in_a_browser import (
    DECK,
    _ctx,
    _info,
    _shot,
    browser,
    server,
)
from test_live_server import call

__all__ = ["browser", "server"]   # the fixtures, shared


def _join(pg, url, room, iid, name):
    pg.goto(f"{url}/#junoview-live={room}.{iid}", wait_until="load")
    pg.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
    pg.fill("#ask-rows input", name)
    pg.click("#ask-ok")


def _panel_people(pg):
    if pg.is_hidden(".live-panel"):
        pg.click("#live-pill")
    pg.wait_for_selector(".live-panel:not([hidden])")
    pg.evaluate("[...document.querySelectorAll('.live-tabs button')]"
                ".find(b=>b.textContent==='People').click()")


def test_the_lectern_presents_and_home_takes_control_back(server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "lecture", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link",
                     "ahead": True},   # every slide
                    {"role": "present", "mode": "link"}]}, key=key)
    assert st == 200, j
    room = j["room"]
    follow, present = j["invites"][0]["id"], j["invites"][1]["id"]

    h_ctx, h, h_errs = _ctx(browser)            # home, the owner
    l_ctx, lec, l_errs = _ctx(browser)          # the lecture theatre
    f_ctx, f, f_errs = _ctx(browser, 1000, 700)
    try:
        h.goto(server.url + "/", wait_until="load")
        h.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        h.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        # home leads from the start: nobody else held control
        h.wait_for_function("(()=>{const i=window.SemLiveInfo();return i&&"
                            "i.canLead&&i.control&&i.control.you})()",
                            timeout=30000)
        h.wait_for_selector(".film-row[data-idx='2']")

        _join(f, server.url, room, follow, "Stu")
        f.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".follow&&window.SemLiveInfo().mode==='view'",
                            timeout=30000)
        _join(lec, server.url, room, present, "Lectern")
        lec.wait_for_function(
            "(()=>{const i=window.SemLiveInfo();return i&&i.role==="
            "'present'&&i.canLead&&i.control&&!i.control.you&&"
            "i.control.name==='Alex'})()", timeout=30000)
        lec.wait_for_selector(".film-row[data-idx='2']")

        # home moves: the follower goes with home
        h.click(".film-row[data-idx='2']")
        f.wait_for_function("window.SemLiveInfo().cur===2", timeout=5000)
        # the lectern moving in its editor pulls nobody
        lec.click(".film-row[data-idx='1']")
        f.wait_for_timeout(800)
        assert _info(f)["cur"] == 2
        assert "Following Alex" in f.text_content(".live-follow-what")

        # the lectern presents: control moves, and the follower follows
        lec.click("#dc-play")
        lec.wait_for_function("window.SemLiveInfo().mode==='view'&&"
                              "window.SemLiveInfo().control.you",
                              timeout=5000)
        f.wait_for_function("window.SemLiveInfo().cur===1", timeout=5000)
        f.wait_for_function(
            "document.querySelector('.live-follow-what').textContent"
            ".indexOf('Following Lectern')>=0", timeout=5000)
        lec.keyboard.press("ArrowRight")
        f.wait_for_function("window.SemLiveInfo().cur===2", timeout=5000)
        # home is told, in its pill, and home's editor pulls nobody now
        h.wait_for_function("(()=>{const c=window.SemLiveInfo().control;"
                            "return c&&!c.you&&c.name==='Lectern'})()",
                            timeout=5000)
        assert "followers follow Lectern" in h.text_content("#live-pill")
        h.click(".film-row[data-idx='0']")
        h.mouse.move(400, 300)
        h.mouse.move(420, 320)
        f.wait_for_timeout(800)
        assert _info(f)["cur"] == 2
        _shot(f, "lectern-presenting")

        # Take control, under People, brings the followers back home
        _panel_people(h)
        words = h.text_content(".live-panel")
        assert "The followers follow Lectern on another computer" in words
        btn = h.locator(".live-control button").first   # + Pause
        assert "Take control" in btn.text_content()
        assert btn.locator("svg").count() == 1          # words + icon
        _shot(h, "home-take-control")
        btn.click()
        f.wait_for_function("window.SemLiveInfo().cur===0", timeout=5000)
        f.wait_for_function(
            "document.querySelector('.live-follow-what').textContent"
            ".indexOf('Following Alex')>=0", timeout=5000)
        h.wait_for_function(
            "document.querySelector('.live-panel').textContent"
            ".indexOf('The followers follow this computer')>=0",
            timeout=5000)
        lec.wait_for_function("!window.SemLiveInfo().control.you",
                              timeout=5000)
        # the lectern's next key moves only the lectern
        lec.keyboard.press("ArrowLeft")
        f.wait_for_timeout(800)
        assert _info(f)["cur"] == 0 and _info(lec)["cur"] == 1
        assert not h_errs and not l_errs and not f_errs, (
            h_errs, l_errs, f_errs)
    finally:
        for c in (h_ctx, l_ctx, f_ctx):
            c.close()
