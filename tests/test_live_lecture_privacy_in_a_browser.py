"""A lecture's privacy in two browsers through a real live server: the
presenter and a follower.

The follower holds no speaker notes and no hidden slide; sees the
presenter's mouse as an arrow with no name, the show's laser when the
presenter picks it up, black when the presenter blacks the screen; and,
with Live / Paused (beside Present) on Paused, a paused screen and
nothing new until it is back on.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

from junoview.server import live
from test_live_follow_along_in_a_browser import (
    _box,
    _ctx,
    _info,
    _shot,
    browser,
    server,
)
from test_live_server import call

__all__ = ["browser", "server"]   # the fixtures, shared

DECK = {"name": "lecture", "notes": "whole-talk notes", "slides": [
    {"sid": "s0", "layout": "blank", "notes": "say hello", "annots": [
        {"oid": "o0", "k": "text", "x": 10, "y": 10, "w": 60,
         "text": "Slide 1"}]},
    {"sid": "sh", "layout": "blank", "hide": 1, "annots": [
        {"oid": "oh", "k": "text", "x": 10, "y": 10, "w": 60,
         "text": "The exam answers"}]},
    {"sid": "s2", "layout": "blank", "annots": [
        {"oid": "o2", "k": "text", "x": 10, "y": 10, "w": 60,
         "text": "Slide 3"}]}]}


def test_the_follower_sees_what_it_should_and_nothing_else(server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "lecture", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link",
                     "ahead": True}]}, key=key)   # every slide
    assert st == 200, j
    room, iid = j["room"], j["invites"][0]["id"]

    p_ctx, p, p_errs = _ctx(browser, 1320, 800)
    f_ctx, f, f_errs = _ctx(browser, 1000, 700)
    try:
        p.goto(server.url + "/", wait_until="load")
        p.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        p.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        p.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".canLead", timeout=30000)
        p.wait_for_selector(".film-row[data-idx='2']")
        # Live / Paused sits on the row beside Present, saying Live
        p.wait_for_selector("#live-air:not([hidden])")
        assert p.text_content("#live-air").strip() == "Live"
        assert p.get_attribute("#live-air", "aria-pressed") == "true"
        air, play = _box(p, "#live-air"), _box(p, "#dc-play")
        assert abs(air[1] - play[1]) < 4 and 0 < air[0] - play[0] < 200
        # ...on one row: the strip has not wrapped
        assert p.evaluate("(()=>{const t=document.querySelector("
                          "'.rbn-tabs');return t.scrollHeight<=t."
                          "clientHeight+2})()")
        if p.is_visible(".live-panel"):
            p.click("#live-pill")
        _shot(p, "presenter-live-button")

        f.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.fill("#ask-rows input", "Stu")
        f.click("#ask-ok")
        f.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".follow&&window.SemLiveInfo().mode==='view'",
                            timeout=30000)
        # the follower holds no notes and no hidden slide
        held = f.evaluate("JSON.stringify(window.SemLiveDeck().screen)")
        for secret in ("whole-talk notes", "say hello", "The exam answers"):
            assert secret not in held, secret
        assert f.evaluate("window.SemLiveDeck().screen.slides.length") == 2

        # the presenter presents; the mouse is an arrow, with no name
        p.click("#dc-play")
        p.wait_for_function("window.SemLiveInfo().mode==='view'",
                            timeout=5000)
        x, y, w, h = _box(p, "#deck-stage .slide")
        p.mouse.move(x + w * 0.4, y + h * 0.4)
        p.mouse.move(x + w * 0.5, y + h * 0.5)
        f.wait_for_selector(".live-lead-dot:not([hidden])", timeout=5000)
        assert f.locator(".live-lead-dot svg").count() == 1
        assert f.text_content(".live-lead-dot").strip() == ""
        _shot(f, "arrow")
        # the laser in the presenter's hand is the laser for the follower
        p.keyboard.press("p")
        p.mouse.move(x + w * 0.3, y + h * 0.6)
        f.wait_for_selector(".jv-laserdot", timeout=5000)
        assert f.is_hidden(".live-lead-dot")
        f.wait_for_timeout(300)
        dx, dy, dw, dh = _box(f, "#deck-stage .slide")
        lx, ly, lw, lh = _box(f, ".jv-laserdot")
        assert abs((lx + lw / 2 - dx) / dw - 0.3) < 0.03
        assert abs((ly + lh / 2 - dy) / dh - 0.6) < 0.03
        _shot(f, "laser")
        # ...and put down, the arrow again
        p.keyboard.press("p")
        p.mouse.move(x + w * 0.31, y + h * 0.6)
        f.wait_for_selector(".jv-laserdot", state="detached", timeout=5000)
        f.wait_for_selector(".live-lead-dot:not([hidden])", timeout=5000)
        # a black screen is black for the follower too, and a white one white
        p.keyboard.press("b")
        f.wait_for_selector(".jv-black:not(.white)", timeout=5000)
        _shot(f, "black")
        p.keyboard.press("w")
        f.wait_for_selector(".jv-black.white", timeout=5000)
        p.keyboard.press("w")
        f.wait_for_selector(".jv-black", state="detached", timeout=5000)
        p.keyboard.press("Escape")
        p.wait_for_function("window.SemLiveInfo().mode!=='view'",
                            timeout=5000)

        # Paused: the follower sees the paused screen, and nothing new
        p.click("#live-air")
        p.wait_for_function("window.SemLiveInfo().paused===true",
                            timeout=5000)
        assert p.text_content("#live-air").strip() == "Paused"
        assert p.get_attribute("#live-air", "aria-pressed") == "false"
        assert "paused" in p.text_content("#live-pill")
        _shot(p, "presenter-paused-button")
        f.wait_for_selector(".live-paused:not([hidden])", timeout=5000)
        assert "Sharing is paused" in f.text_content(".live-follow-what")
        assert f.evaluate("[...document.querySelectorAll('.live-follow "
                          "button')].map(b=>b.textContent.trim())") == [
            "Chat"]
        _shot(f, "paused")
        cur = _info(f)["cur"]
        p.click(".film-row[data-idx='2']")
        f.wait_for_timeout(1200)
        assert _info(f)["cur"] == cur
        # back on: the follower catches up with where the presenter is
        p.click("#live-air")
        p.wait_for_function("window.SemLiveInfo().paused===false",
                            timeout=5000)
        f.wait_for_selector(".live-paused", state="hidden", timeout=5000)
        f.wait_for_function("window.SemLiveInfo().cur===1", timeout=5000)
        assert not p_errs and not f_errs, (p_errs, f_errs)
    finally:
        p_ctx.close()
        f_ctx.close()
