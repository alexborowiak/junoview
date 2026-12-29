"""Follow along: a live link that follows the person who made it.

The presenter's place (slide, build step, presenting or editing, the
pointer over the slide) goes to the followers alone. Followers are
counted apart from the 60, never on the "here" list, and may comment and
chat unless the presenter turned that off. Driven over HTTP here; the
two-browser run is tests/test_live_follow_along_in_a_browser.py.
"""

from __future__ import annotations

import json
import queue
import threading

import pytest

from helpers_js import ASSETS, lift_fn, lift_var
from junoview.server import live
from test_live_server import call

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
DECK = {"name": "talk", "slides": [
    {"sid": "a", "annots": [{"oid": "1", "k": "text", "text": "Hi"}]},
    {"sid": "b", "annots": []}]}


@pytest.fixture
def srv(tmp_path):
    store = live.LiveStore(tmp_path, mailer=lambda *a: None)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 22)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}{live.API}", store
    s.shutdown()
    s.server_close()


def _room(url, store, *invites):
    st, j, _ = call(url + "/rooms", "POST", {
        "name": "talk", "deck": json.dumps(DECK),
        "invites": list(invites) or [{"role": "follow", "mode": "link"}]},
        key=store.host_key)
    assert st == 200, j
    return j["room"], j["token"], j["invites"]


def _follower(url, room, iid):
    st, j, _ = call(f"{url}/rooms/{room}/join", "POST", {"i": iid})
    assert st == 200, j
    return j["token"]


def _events(q, n=10):
    out = []
    while True:
        try:
            m = q.get_nowait()
        except queue.Empty:
            return out
        if m:
            kind = m.split("\n", 1)[0][7:]
            out.append((kind, json.loads(m.split("data: ", 1)[1])))
        if len(out) >= n:
            return out


def test_a_follow_link_follows_whoever_made_it(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    assert invs[0]["role"] == "follow" and invs[0]["talk"] is True
    f = _follower(url, room, invs[0]["id"])
    me = call(f"{url}/rooms/{room}/me", tok=owner)[1]
    assert me["lead"] is True
    me = call(f"{url}/rooms/{room}/me", tok=f)[1]
    assert me["lead"] is False and me["role"] == "follow"
    assert me["talk"] is True
    # an editor on another link of the owner's is no one's to follow
    st, inv, _ = call(f"{url}/rooms/{room}/invites", "POST",
                      {"role": "edit", "mode": "link"}, tok=owner)
    ed = _follower(url, room, inv["id"])
    assert call(f"{url}/rooms/{room}/me", tok=ed)[1]["lead"] is False
    st, _, _ = call(f"{url}/rooms/{room}/lead", "POST", {"n": 1}, tok=ed)
    assert st == 403
    st, _, _ = call(f"{url}/rooms/{room}/lead", "POST", {"n": 1}, tok=f)
    assert st == 403


def test_where_the_presenter_is_goes_to_the_followers_alone(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    st, inv, _ = call(f"{url}/rooms/{room}/invites", "POST",
                      {"role": "edit", "mode": "link"}, tok=owner)
    ed = _follower(url, room, inv["id"])
    f = _follower(url, room, invs[0]["id"])
    qf = store.listen(room, f, "")
    qe = store.listen(room, ed, "")
    st, j, _ = call(f"{url}/rooms/{room}/lead", "POST", {
        "s": "b", "n": 1, "step": 2, "mode": "show", "x": 0.25, "y": 1.7,
        "name": "Alex", "extra": "dropped"}, tok=owner)
    assert st == 200 and j["followers"] == 1
    got = _events(qf)
    # slide b, shown for the first time, comes first, then where
    assert [k for k, _ in got] == ["reveal", "lead"]
    assert got[0][1]["ops"][0]["o"] == "S+"
    lead = got[1][1]
    assert {k: lead[k] for k in ("s", "n", "step", "mode", "x", "y",
                                 "name", "away")} == {
        "s": "b", "n": 1, "step": 2, "mode": "show", "x": 0.25, "y": 1.0,
        "name": "Alex", "away": False}
    assert "extra" not in lead
    # an editor is not sent it, only who presents, once
    assert [k for k, _ in _events(qe)] == ["control"]
    # someone opening the link now starts where the presenter is
    assert call(f"{url}/rooms/{room}/lead", tok=f)[1]["s"] == "b"
    # off the slide: no pointer
    call(f"{url}/rooms/{room}/lead", "POST", {"s": "b", "n": 1, "x": None},
         tok=owner)
    assert _events(qf)[0][1]["x"] is None
    store.unlisten(room, qf)
    store.unlisten(room, qe)


def test_followers_are_sent_the_sliders_and_what_code_printed(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    q = store.listen(room, f, "")
    out = {"ok": True, "t": "42\n"}

    def lead(tok=owner, **k):
        st, j, _ = call(f"{url}/rooms/{room}/lead", "POST", {
            "s": "a", "n": 0, "mode": "show", "name": "Alex", **k}, tok=tok)
        assert st == 200, j
        return [(k, d) for k, d in _events(q) if k != "reveal"]

    got = lead(kn={"1": {"freq": 3, "loud": False, "kind": "x" * 900},
                   "2": "no"}, ran={"1": out, "2": "no"})
    # what was printed goes first, so the slide has it with its values
    assert [k for k, _ in got] == ["ran", "lead"]
    assert got[0][1] == {"ran": {"1": out}}
    assert got[1][1]["kn"] == {
        "1": {"freq": 3, "loud": False, "kind": "x" * 300}}
    assert "ran" not in got[1][1]
    # it goes once, and somebody who opens the link later gets it too
    assert [k for k, _ in lead(kn={"1": {}})] == ["lead"]
    late = call(f"{url}/rooms/{room}/lead", tok=f)[1]
    assert late["ran"] == {"1": out} and late["kn"] == {"1": {}}
    # nothing is sent while paused, and all of it when sharing is back on
    call(f"{url}/rooms/{room}/pause", "POST", {"paused": True}, tok=owner)
    _events(q)
    assert lead(kn={"1": {"freq": 4}}, ran={"1": {"ok": True, "t": "9"}}) == []
    call(f"{url}/rooms/{room}/pause", "POST", {"paused": False}, tok=owner)
    back = dict(_events(q))
    assert back["ran"] == {"ran": {"1": {"ok": True, "t": "9"}}}
    assert back["lead"]["kn"] == {"1": {"freq": 4}}
    # the end of the show is the end of it
    assert lead(mode="edit", ran={"1": out})[0][1]["kn"] == {}
    assert "ran" not in call(f"{url}/rooms/{room}/lead", tok=f)[1]
    store.unlisten(room, q)


def test_what_code_printed_is_kept_up_to_a_size(srv, monkeypatch):
    url, store = srv
    monkeypatch.setattr(live, "RAN_KEPT", 400)
    room, owner, invs = _room(url, store)
    for i in range(4):
        call(f"{url}/rooms/{room}/lead", "POST", {
            "s": "a", "mode": "show",
            "ran": {str(i): {"ok": True, "t": "x" * 100}}}, tok=owner)
    assert list(store.ran[room]) == ["1", "2", "3"]       # the oldest goes
    # one that is too big alone is neither kept nor sent
    f = _follower(url, room, invs[0]["id"])
    q = store.listen(room, f, "")
    call(f"{url}/rooms/{room}/lead", "POST", {
        "s": "a", "mode": "show", "ran": {"9": {"t": "x" * 900}}}, tok=owner)
    assert "ran" not in dict(_events(q)) and "9" not in store.ran[room]
    store.unlisten(room, q)


def test_followers_are_counted_apart_and_never_on_the_list(srv, monkeypatch):
    url, store = srv
    monkeypatch.setattr(live, "MAX_PEOPLE", 2)
    monkeypatch.setattr(live, "MAX_FOLLOWERS", 3)
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    qs = [store.listen(room, f, "") for _ in range(3)]
    with pytest.raises(live.LiveError) as e:
        store.listen(room, f, "")
    assert e.value.status == 429
    # the editors' own room is untouched by them
    q1 = store.listen(room, owner, "m1")
    q2 = store.listen(room, owner, "m2")
    with pytest.raises(live.LiveError):
        store.listen(room, owner, "m3")
    # a follower saying it is here is not listed, and hears no one's list
    st, j, _ = call(f"{url}/rooms/{room}/here", "POST",
                    {"me": "f1", "name": "Stu", "slide": 0}, tok=f)
    assert st == 200 and j == {"people": []}
    st, j, _ = call(f"{url}/rooms/{room}/here", "POST",
                    {"me": "m1", "name": "Alex", "slide": 0}, tok=owner)
    assert [p["name"] for p in j["people"]] == ["Alex"]
    assert j["followers"] == 3
    assert all(k != "people" for k, _ in _events(qs[0]))
    assert [k for k, _ in _events(q1)] == ["people"]
    for q in qs + [q1, q2]:
        store.unlisten(room, q)


def test_followers_comment_and_chat_unless_turned_off(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    iid = invs[0]["id"]
    f = _follower(url, room, iid)
    cmt = {"o": "C", "s": "a", "c": "c1", "v": {"id": "c1", "text": "Q?",
                                               "t": 1, "by": "Stu"}}
    words = {"o": "a", "s": "a", "i": "1", "f": "text", "v": "hacked"}
    patch = f"{url}/rooms/{room}/deck"
    st, e, _ = call(patch, "PATCH", {"ops": [words]}, tok=f)
    assert st == 403
    st, _, _ = call(patch, "PATCH", {"ops": [cmt]}, tok=f)
    assert st == 200
    st, _, _ = call(f"{url}/rooms/{room}/chat", "POST",
                    {"text": "hello", "me": "f1"}, tok=f)
    assert st == 200
    # the presenter turns them off: said to the followers, no one's
    # stream ends, and the server refuses both
    qf = store.listen(room, f, "")
    st, v, _ = call(f"{url}/rooms/{room}/invites/{iid}", "POST",
                    {"talk": False}, tok=owner)
    assert st == 200 and v["talk"] is False
    assert _events(qf) == [("talk", {"invite": iid, "talk": False})]
    assert qf in store.listeners[room]
    assert call(f"{url}/rooms/{room}/me", tok=f)[1]["talk"] is False
    cmt2 = dict(cmt, c="c2", v=dict(cmt["v"], id="c2"))
    st, e, _ = call(patch, "PATCH", {"ops": [cmt2]}, tok=f)
    assert st == 403 and "turned off" in e["error"]
    st, e, _ = call(f"{url}/rooms/{room}/chat", "POST",
                    {"text": "hello", "me": "f1"}, tok=f)
    assert st == 403
    # a whole save from a follower is refused the same way
    st, _, _ = call(patch, "PUT", {"deck": json.dumps(DECK), "base": 2},
                    tok=f)
    assert st in (403, 409)
    store.unlisten(room, qf)


def test_the_editor_follows_and_leads():
    assert "['follow','Follow along (view only, follows you)']" in \
        lift_var(LIVE_JS, "LIVE_LEVELS")
    apply = lift_fn(LIVE_JS, "liveFollowApply")
    assert "setUIMode('view')" in apply and "go(t.i)" in apply
    assert "revealCount=t.step" in apply
    tgt = lift_fn(LIVE_JS, "liveFollowTarget")
    # editing shows the whole slide; presenting, as far as theirs
    assert "st.mode==='show'" in tgt and "buildsForSlide(i)" in tgt
    bar = lift_fn(LIVE_JS, "liveFollowBar")
    assert "'Rejoin live'" in bar and "'Back'" in bar and "'Next'" in bar
    assert "liveIcBtn(" in bar          # words and an icon
    assert "'Comments are off'" in bar
    lead = lift_fn(LIVE_JS, "liveLeadSoon")
    assert "125-(Date.now()-liveLeadAt)" in lead     # eight a second
    assert "js===liveLeadLast" in lead               # only when it moved
    push = lift_fn(LIVE_JS, "livePush")
    assert "L.role==='follow'" in push and "op.o==='C'" in push
    assert "liveHere" in LIVE_JS and \
        "LIVE.role==='follow') return;" in lift_fn(LIVE_JS, "liveHere")
    # the presenter's moves reach the followers from the two places
    # every move passes
    src = (ASSETS / "js" / "deck")
    assert "liveLeadSoon()" in lift_fn(
        (src / "45-images.js").read_text(encoding="utf-8"), "presenterSync")
    assert "liveLeadSoon()" in lift_fn(
        (src / "55-sections-and-strip.js").read_text(encoding="utf-8"),
        "refresh")
