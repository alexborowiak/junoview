"""Followers hold only what was shown, in two browsers through a real
live server, with a quiz slide whose answer comes on a click.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

from junoview.server import live
from test_live_follow_along_in_a_browser import (
    _ctx,
    _info,
    _shot,
    browser,
    server,
)
from test_live_server import call

__all__ = ["browser", "server"]   # the fixtures, shared


def _text(sid, oid, words, y=10, **kw):
    return dict({"oid": oid, "k": "text", "x": 10, "y": y, "w": 60,
                 "text": words}, **kw)


DECK = {"name": "quiz", "slides": [
    {"sid": "s0", "layout": "blank", "annots": [
        _text("s0", "t0", "Welcome")]},
    {"sid": "q", "layout": "blank", "annots": [
        _text("q", "ask", "What is six times seven?"),
        _text("q", "ans", "Forty-two", y=40,
              anim={"type": "fade", "order": 1})]},
    {"sid": "s2", "layout": "blank", "annots": [
        _text("s2", "t2", "Next week's answers")]}]}


def _held(pg):
    return pg.evaluate("JSON.stringify(window.SemLiveDeck().screen)")


def test_a_quiz_answer_reaches_the_follower_on_its_click(server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "quiz", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link"}]}, key=key)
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

        f.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.fill("#ask-rows input", "Stu")
        f.click("#ask-ok")
        f.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".follow&&window.SemLiveInfo().mode==='view'",
                            timeout=30000)
        # the presenter's first slide is the follower's only one
        f.wait_for_function("window.SemLiveDeck().screen.slides.length===1",
                            timeout=5000)
        assert "Next week" not in _held(f)

        # leafing to the quiz in the editor: the question, not the answer
        p.click(".film-row[data-idx='1']")
        f.wait_for_function("window.SemLiveInfo().cur===1", timeout=5000)
        assert "What is six times seven?" in _held(f)
        assert "Forty-two" not in _held(f)
        # presenting it: still not the answer...
        p.click("#dc-play")
        p.wait_for_function("window.SemLiveInfo().mode==='view'",
                            timeout=5000)
        f.wait_for_timeout(800)
        assert "Forty-two" not in _held(f)
        assert f.locator("#deck-stage").text_content().find(
            "Forty-two") < 0
        _shot(f, "question")
        # ...until its click
        p.keyboard.press("ArrowRight")
        f.wait_for_function("JSON.stringify(window.SemLiveDeck().screen)"
                            ".indexOf('Forty-two')>=0", timeout=5000)
        f.wait_for_function(
            "(()=>{const e=[...document.querySelectorAll('#deck-stage "
            ".an-item')].find(x=>x.textContent.indexOf('Forty-two')>=0);"
            "return e&&!e.classList.contains('an-prebuild')})()",
            timeout=5000)
        f.wait_for_timeout(1200)          # the fade, finished
        _shot(f, "answer")
        # looking around reaches only what was shown
        f.keyboard.press("ArrowRight")
        f.keyboard.press("ArrowRight")
        f.wait_for_timeout(400)
        assert _info(f)["cur"] <= 1
        assert "Next week" not in _held(f)
        p.keyboard.press("Escape")
        p.wait_for_function("window.SemLiveInfo().mode!=='view'",
                            timeout=5000)

        # the Links tab: look ahead, how many shown, Start again
        if p.is_hidden(".live-panel"):
            p.click("#live-pill")
        p.wait_for_selector(".live-panel:not([hidden])")
        p.evaluate("[...document.querySelectorAll('.live-tabs button')]"
                   ".find(b=>b.textContent==='Links').click()")
        p.wait_for_function(
            "document.querySelector('.live-panel').textContent"
            ".indexOf('Followers can look ahead')>=0", timeout=5000)
        words = p.text_content(".live-panel")
        assert "Start again" in words
        assert "Followers have 2 slides shown so far" in words
        _shot(p, "links")
        # looking ahead on: the follower has every slide
        p.evaluate("[...document.querySelectorAll('.live-panel label')]"
                   ".find(l=>l.textContent.indexOf('look ahead')>=0)"
                   ".querySelector('input').click()")
        f.wait_for_function("window.SemLiveDeck().screen.slides.length===3",
                            timeout=5000)
        # ...and off again: back to what was shown
        p.wait_for_function(
            "[...document.querySelectorAll('.live-panel label')]"
            ".find(l=>l.textContent.indexOf('look ahead')>=0)"
            ".querySelector('input').checked", timeout=5000)
        p.evaluate("[...document.querySelectorAll('.live-panel label')]"
                   ".find(l=>l.textContent.indexOf('look ahead')>=0)"
                   ".querySelector('input').click()")
        f.wait_for_function("window.SemLiveDeck().screen.slides.length===2",
                            timeout=5000)
        assert "Next week" not in _held(f)
        assert not p_errs and not f_errs, (p_errs, f_errs)
    finally:
        p_ctx.close()
        f_ctx.close()
