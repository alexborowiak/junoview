"""Followers hold only what the presenter has shown.

A follow link's followers are sent the slides the presenter has been on
and, on each, none of the objects whose click has not come (a quiz's
answer); what was revealed stays. Editing marks a slide shown but holds
every object with a build. A link may let its followers look ahead; Start
again forgets what was shown. Driven over HTTP here; the browsers' half
is tests/test_live_only_what_was_shown_in_a_browser.py.
"""

from __future__ import annotations

import json
import socket
import time
from urllib.parse import urlsplit

from helpers_js import ASSETS, lift_fn
from junoview.server import live
from test_live_follow_along import _events, _follower, srv
from test_live_server import call

__all__ = ["srv"]   # the fixture, shared

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
DECK = {"name": "quiz", "slides": [
    {"sid": "q", "annots": [
        {"oid": "ask", "k": "text", "text": "What is 6 x 7?"},
        {"oid": "ans", "k": "text", "text": "42",
         "anim": {"type": "fade", "order": 1}}]},
    {"sid": "h", "hide": 1, "annots": []},
    {"sid": "n", "annots": [{"oid": "x", "k": "text", "text": "Next"}]},
    {"sid": "z", "annots": [{"oid": "y", "k": "text", "text": "Later"}]}]}


def _room(url, store, ahead=False):
    st, j, _ = call(url + "/rooms", "POST", {
        "name": "quiz", "deck": json.dumps(DECK), "invites": [
            {"role": "follow", "mode": "link"},
            {"role": "follow", "mode": "link", "ahead": True}]},
        key=store.host_key)
    assert st == 200, j
    return j["room"], j["token"], j["invites"]


def _copy(url, room, tok):
    d = call(f"{url}/rooms/{room}/deck", tok=tok)[1]
    return live._main_deck(json.loads(d["deck"]))


def _lead(url, room, tok, **body):
    body.setdefault("name", "Alex")
    st, j, _ = call(f"{url}/rooms/{room}/lead", "POST", body, tok=tok)
    assert st == 200, j
    return j


def test_followers_hold_only_what_was_shown(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    look = _follower(url, room, invs[1]["id"])
    assert invs[0]["ahead"] is False and invs[1]["ahead"] is True
    qf = store.listen(room, f, "stu")
    ql = store.listen(room, look, "ahead")
    # nothing shown yet: nothing held
    assert _copy(url, room, f)["slides"] == []
    assert call(f"{url}/rooms/{room}/me", tok=owner)[1]["shown"] == 0
    # the question presented, its answer's click still to come
    _lead(url, room, owner, s="q", n=0, mode="show", step=0, hold=["ans"])
    got = _events(qf)
    assert [k for k, _ in got] == ["reveal", "lead"]
    op = got[0][1]["ops"][0]
    assert op["o"] == "S+" and op["s"] == "q" and op["at"] == 0
    assert "\"42\"" not in json.dumps(got)     # the answer's words
    assert [a["oid"] for a in _copy(url, room, f)["slides"][0]["annots"]] \
        == ["ask"]
    # a link that looks ahead is sent no reveal, and has it all
    assert [k for k, _ in _events(ql)] == ["lead"]
    assert len(_copy(url, room, look)["slides"]) == 3
    # the click: the answer comes, at its place
    _lead(url, room, owner, s="q", n=0, mode="show", step=1, hold=[])
    got = _events(qf)
    assert [k for k, _ in got] == ["reveal", "lead"]
    assert got[0][1]["ops"] == [{"o": "A+", "s": "q", "i": "ans", "at": 1,
                                 "v": DECK["slides"][0]["annots"][1]}]
    # back a click: what was revealed stays, and nothing is sent again
    _lead(url, room, owner, s="q", n=0, mode="show", step=0, hold=["ans"])
    assert [k for k, _ in _events(qf)] == ["lead"]
    assert len(_copy(url, room, f)["slides"][0]["annots"]) == 2
    # straight to the last slide: the one between is never sent
    assert _lead(url, room, owner, s="z", n=3, mode="show",
                 hold=[])["shown"] == 2
    got = _events(qf)
    assert got[0][1]["ops"][0]["at"] == 1
    assert [s["sid"] for s in _copy(url, room, f)["slides"]] == ["q", "z"]
    assert call(f"{url}/rooms/{room}/me", tok=owner)[1]["shown"] == 2
    # a hidden slide the presenter is on is not shown
    _lead(url, room, owner, s="h", n=1, mode="edit", hold=[])
    assert [k for k, _ in _events(qf)] == ["lead"]
    for q in (qf, ql):
        store.unlisten(room, q)


def test_editing_holds_every_build_and_changes_hold_too(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    qf = store.listen(room, f, "stu")
    # leafing through in the editor: the slide, but not its answer
    _lead(url, room, owner, s="q", n=0, mode="edit", hold=["ans"])
    _events(qf)
    # a change to a slide not shown, or to the answer, is not sent
    st, _, _ = call(f"{url}/rooms/{room}/deck", "PATCH", {"ops": [
        {"o": "a", "s": "n", "i": "x", "f": "text", "v": "Next week"},
        {"o": "a", "s": "q", "i": "ans", "f": "text", "v": "Forty-two"},
        {"o": "a", "s": "q", "i": "ask", "f": "text", "v": "6 x 7 = ?"},
        {"o": "A=", "s": "q", "l": ["ans", "ask"]}],
        "name": "Alex", "me": ""}, tok=owner)
    assert st == 200
    got = [d for k, d in _events(qf) if k == "deck"]
    assert len(got) == 1
    assert got[0]["ops"] == [
        {"o": "a", "s": "q", "i": "ask", "f": "text", "v": "6 x 7 = ?"},
        {"o": "A=", "s": "q", "l": ["ask"]}]
    # paused, nothing is marked shown
    call(f"{url}/rooms/{room}/pause", "POST", {"paused": True}, tok=owner)
    _lead(url, room, owner, s="n", n=2, mode="show", hold=[])
    paused = call(f"{url}/rooms/{room}/deck", tok=f)[1]
    assert "Next week" not in paused["deck"]
    assert [s["sid"] for s in live._main_deck(json.loads(
        paused["deck"]))["slides"]] == ["q"]
    call(f"{url}/rooms/{room}/pause", "POST", {"paused": False}, tok=owner)
    assert [s["sid"] for s in _copy(url, room, f)["slides"]] == ["q"]
    store.unlisten(room, qf)


def test_looking_ahead_and_starting_again(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    qf = store.listen(room, f, "stu")
    _lead(url, room, owner, s="n", n=2, mode="show", hold=[])
    _events(qf)
    # the link turned to look ahead: its followers fetch their copy again
    st, v, _ = call(f"{url}/rooms/{room}/invites/{invs[0]['id']}", "POST",
                    {"ahead": True}, tok=owner)
    assert st == 200 and v["ahead"] is True
    got = _events(qf)
    assert ("deck", {"rev": 1, "by": "", "from": "", "again": True}) in got
    assert len(_copy(url, room, f)["slides"]) == 3
    call(f"{url}/rooms/{room}/invites/{invs[0]['id']}", "POST",
         {"ahead": False}, tok=owner)
    _events(qf)
    assert [s["sid"] for s in _copy(url, room, f)["slides"]] == ["n"]
    # Start again: only the presenter (or an admin)
    assert call(f"{url}/rooms/{room}/shown", "POST", {}, tok=f)[0] == 403
    st, j, _ = call(f"{url}/rooms/{room}/shown", "POST", {}, tok=owner)
    assert st == 200 and j == {"shown": 0}
    assert [k for k, d in _events(qf)] == ["deck"]
    assert _copy(url, room, f)["slides"] == []
    store.unlisten(room, qf)


def _held_up(url, path, tok, body=b"{}"):
    """A POST whose body is sent a moment after its head, as a client on
    a busy machine sends one: the answer's first line, or the error."""
    u = urlsplit(url)
    c = socket.create_connection((u.hostname, u.port))
    c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    try:
        c.sendall((f"POST {u.path}{path} HTTP/1.1\r\nHost: {u.netloc}\r\n"
                   f"Authorization: Bearer {tok}\r\n"
                   "Content-Type: application/json\r\n"
                   f"Content-Length: {len(body)}\r\nConnection: close\r\n"
                   "\r\n").encode())
        time.sleep(.05)
        c.sendall(body)
        got = b""
        while True:
            b = c.recv(65536)
            if not b:
                break
            got += b
        return got.split(b"\r\n", 1)[0].decode()
    except OSError as e:
        return type(e).__name__
    finally:
        c.close()


def test_start_again_answers_a_client_that_is_held_up(srv):
    """Start again answers a client that is held up.

    POST .../shown (Start again) must read its body before answering.
    Answering and closing with the body still on its way sends the body to
    a closed socket, and Windows resets the connection and loses the
    answer, whenever the client is held up between its head and its body.
    Every request's body is read before it is answered (live._take_body)."""
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    for _ in range(3):
        assert _held_up(url, f"/rooms/{room}/shown", f) \
            == "HTTP/1.0 403 Forbidden"
        assert _held_up(url, f"/rooms/{room}/shown", owner) \
            == "HTTP/1.0 200 OK"
    # an address there is not is refused whole too
    assert _held_up(url, f"/rooms/{room}/nothing", owner) \
        == "HTTP/1.0 404 Not Found"
    # and a body that was read is the one that was sent
    st, v, _ = call(f"{url}/rooms/{room}/invites/{invs[0]['id']}", "POST",
                    {"ahead": True}, tok=owner)
    assert st == 200 and v["ahead"] is True


def test_the_editor_sends_what_is_held_back():
    held = lift_fn(LIVE_JS, "liveHeld")
    assert "$$('.an-prebuild',stage)" in held            # presenting
    assert "a.anim&&typeof a.anim==='object'" in held     # editing
    assert "liveNameObjects(pres)" in held
    assert "hold:on?liveHeld():[]" in lift_fn(LIVE_JS, "liveLeadSoon")
    rev = lift_fn(LIVE_JS, "liveReveal")
    assert "liveApply(L.base,op)" in rev and "liveApply(pres,op)" in rev
    assert "liveFollowApply()" in rev
    assert "es.addEventListener('reveal'" in LIVE_JS
    assert "if(d.again){livePull('',false,true);return;}" in LIVE_JS
    links = lift_fn(LIVE_JS, "liveLinksDraw")
    assert "'Followers can look ahead at slides '" in links
    assert "liveIcBtn('reset','Start again',liveShownReset)" in links
