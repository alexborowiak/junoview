"""A talk with sliders, followed along: a presenter and a follower in two
browsers through a real live server.

What the presenter's slider does to a drawing and to what code prints, the
follower sees. A slider the follower moves is theirs until Rejoin live.
Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

import pytest

from helpers_films import BALL, film
from junoview.server import live
from test_live_follow_along_in_a_browser import (  # noqa: F401
    _ctx,
    _press,
    _shot,
    browser,
    server,
)
from test_live_server import call
from test_slide_sliders_in_a_browser import _ball, _code, _drag, _outs, _rows


def _deck():
    ball = film()
    ball.update(oid="ball", sliders=[{"n": "size"}])
    # (a number nobody else's run would print)
    src = ("const freq = 2;   // 1 to 9, Freq\n"
           "console.log(here, freq * 10, Math.random().toFixed(9));")
    return {"name": "waves", "slides": [
        {"sid": "s1", "annots": [ball]},
        {"sid": "s2", "annots": [
            {"oid": "set", **_code("const here = 'lab';", y=5, out="set")},
            {"oid": "code", **_code(src, y=40, out="lab 20"),
             "sliders": [{"n": "freq"}]}]}]}


@pytest.fixture
def both(server, browser):  # noqa: F811
    """the presenter, showing slide 1, and the follower, there with them"""
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "waves", "deck": json.dumps(_deck()),
        "invites": [{"role": "follow", "mode": "link"}]}, key=key)
    assert st == 200, j
    room, iid = j["room"], j["invites"][0]["id"]
    p_ctx, p, p_errs = _ctx(browser)
    f_ctx, f, f_errs = _ctx(browser, 1000, 700)
    try:
        p.goto(server.url + "/", wait_until="load")
        p.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        p.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        p.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".canLead", timeout=30000)
        p.wait_for_selector(".film-row[data-idx='1']")
        p.evaluate("document.getElementById('dc-play').click()")
        p.wait_for_selector("#deck-stage canvas.an-film", timeout=15000)

        def join(pg):
            pg.goto(f"{server.url}/#junoview-live={room}.{iid}",
                    wait_until="load")
            pg.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok",
                                 timeout=30000)
            pg.click("#ask-ok")
            pg.wait_for_function(
                "window.SemLiveInfo()&&window.SemLiveInfo().follow&&"
                "window.SemLiveInfo().mode==='view'", timeout=30000)
        join(f)
        f.wait_for_selector("#deck-stage canvas.an-film", timeout=15000)
        yield p, f, join, lambda: _ctx(browser, 1000, 700)
        assert not p_errs and not f_errs, (p_errs, f_errs)
    finally:
        p_ctx.close()
        f_ctx.close()


def _till(pg, look, want, tries=40):
    """`look(pg)` until it says `want` (a value, or a test of it)"""
    for _ in range(tries):
        got = look(pg)
        if want(got) if callable(want) else got == want:
            return got
        pg.wait_for_timeout(150)
    raise AssertionError(got)


def _following(pg):
    return pg.evaluate("window.SemLiveInfo().following")


def test_a_drawing_changes_for_the_followers_too(both):
    p, f, join, _new = both
    assert _rows(p) == _rows(f) == [["How big it is", 0.6]]
    small = _till(f, _ball, lambda n: n > 0)
    _drag(p, "size", 1)
    assert _till(f, _rows, [["How big it is", 2]])
    big = _till(f, _ball, lambda n: n > 3 * small)
    assert abs(big - _ball(p)) <= 0.25 * big
    assert _following(f)
    _shot(f, "slider")

    # a slider of the follower's own: looking around, and only there
    _drag(f, "size", 0)
    assert _following(f) is False
    assert _rows(f) == [["How big it is", 0.2]]
    assert _rows(p) == [["How big it is", 2]]
    p.mouse.move(300, 300)           # word of the presenter changes nothing
    p.mouse.move(340, 320)
    f.wait_for_timeout(500)
    assert _rows(f) == [["How big it is", 0.2]]
    _press(f, "Rejoin live")
    assert _till(f, _rows, [["How big it is", 2]])
    _till(f, _ball, lambda n: n > 3 * small)

    # the show ends, and the drawing is as it was made
    p.keyboard.press("Escape")
    p.wait_for_selector(".deck.editing")
    assert _till(f, _rows, [["How big it is", 0.6]])
    _till(f, _ball, lambda n: n < 2 * small)


def test_a_drawing_made_in_python_runs_where_the_presenter_is(
        server, browser):  # noqa: F811
    """A follower is sent what it drew: a phone fetches no Python for it."""
    ball, big = film(), film(src=BALL.replace("0.6", "2"))["film"]
    ball.update(oid="ball", sliders=[{"n": "size"}])
    ball["film"].update(lang="python", src=(
        "size = 0.6   # 0.2 to 2, how big it is\n"
        "def draw(t):\n"
        "    circle(-4 + 8 * t, 0, size, fill='#ff0000')"))
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "waves", "deck": json.dumps({"name": "waves", "slides": [
            {"sid": "s1", "annots": [ball]}]}),
        "invites": [{"role": "follow", "mode": "link"}]},
        key=server.store.host_key)
    assert st == 200, j

    def lead(**k):
        got = call(f"{api}/rooms/{j['room']}/lead", "POST", {
            "s": "s1", "n": 0, "mode": "show", "name": "Alex", **k},
            tok=j["token"])
        assert got[0] == 200, got
    lead()
    ctx, f, errs = _ctx(browser, 1000, 700)
    try:
        f.goto(f"{server.url}/#junoview-live={j['room']}."
               f"{j['invites'][0]['id']}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.click("#ask-ok")
        f.wait_for_selector("#deck-stage canvas.an-film", timeout=30000)
        small = _till(f, _ball, lambda n: n > 0)
        assert _rows(f) == [["How big it is", 0.6]]
        # the slider first, and the drawing once the presenter's is made
        lead(kn={"ball": {"size": 2}})
        _till(f, _rows, [["How big it is", 2]])
        f.wait_for_timeout(700)
        assert _ball(f) < 2 * small
        lead(kn={"ball": {"size": 2}}, ran={"ball": {"film": {
            k: big[k] for k in ("n", "d", "h", "s")}}})
        _till(f, _ball, lambda n: n > 3 * small)
        # back where the file has it
        lead(kn={})
        _till(f, _rows, [["How big it is", 0.6]])
        _till(f, _ball, lambda n: n < 2 * small)
        # nothing was started to run code in
        assert f.evaluate(
            "document.querySelectorAll('iframe[sandbox]').length") == 0
        assert not errs, errs
    finally:
        ctx.close()


def test_what_code_prints_reaches_the_followers(both):
    p, f, join, new = both
    p.keyboard.press("PageDown")
    _till(f, _outs, ["set", "lab 20"])
    _drag(p, "freq", 1)
    # what the presenter's code printed, to the last figure: the follower's
    # browser runs none of it
    was = _till(p, _outs, lambda o: o[1].startswith("lab 90 0."))
    assert was[0] == "set"
    _till(f, _outs, was)
    assert _rows(f) == [["Freq", 9]]
    assert "freq = 9" in f.inner_text("#deck-stage .an-code:nth-of-type(2)")
    # somebody who opens the link now has it too
    ctx, late, errs = new()
    try:
        join(late)
        _till(late, _outs, was)
        assert _rows(late) == [["Freq", 9]] and not errs
    finally:
        ctx.close()
    # back to what the file has
    p.keyboard.press("Escape")
    p.wait_for_selector(".deck.editing")
    _till(f, _outs, ["set", "lab 20"])
    assert _rows(f) == [["Freq", 2]]
