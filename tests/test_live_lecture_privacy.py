"""A lecture's followers see what they should, and nothing else.

A follower's browser holds what it is sent, and that can be read, so the
server never sends a follower the speaker notes, the slides the show
never plays, anyone else's comments or the change log. Live / Paused
stops everything going to them (kept on disk). The presenter's pointer
goes as the tool in hand, as a dot with no name, and followers do not see
each other's. Driven over HTTP here; the browsers' half is
tests/test_live_lecture_privacy_in_a_browser.py.
"""

from __future__ import annotations

import json

from helpers_js import ASSETS, lift_fn
from junoview.server import live
from test_live_follow_along import _events, _follower, srv
from test_live_server import call

__all__ = ["srv"]   # the fixture, shared

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
TALK_JS = (ASSETS / "js" / "deck" / "51-talk-tools.js").read_text(
    encoding="utf-8")
DECK_HTML = (ASSETS / "html" / "deck.html").read_text(encoding="utf-8")
DECK_CSS = (ASSETS / "css" / "deck.css").read_text(encoding="utf-8")
DECK = {"name": "talk", "notes": "my whole-talk notes", "slides": [
    {"sid": "a", "notes": "say hello", "annots": [
        {"oid": "1", "k": "text", "text": "Hi"}],
     "comments": [{"id": "c1", "text": "fix this typo", "t": 1}]},
    {"sid": "h", "hide": 1, "annots": [
        {"oid": "2", "k": "text", "text": "The exam answers"}]},
    {"sid": "v1", "alt": "g", "annots": []},
    {"sid": "v2", "alt": "g", "annots": [
        {"oid": "3", "k": "text", "text": "the other version"}]},
    {"sid": "b", "annots": []}]}


def _room(url, store):
    st, j, _ = call(url + "/rooms", "POST", {
        "name": "talk", "deck": json.dumps(DECK),
        # a follow link that may look ahead, so every slide shown or not
        # is the follower's; what is never sent is tested here
        "invites": [{"role": "follow", "mode": "link", "ahead": True},
                    {"role": "edit", "mode": "link"}]}, key=store.host_key)
    assert st == 200, j
    return j["room"], j["token"], j["invites"]


def _deck(url, room, tok):
    d = call(f"{url}/rooms/{room}/deck", tok=tok)[1]
    return live._main_deck(json.loads(d["deck"])), d


def _patch(url, room, tok, ops, me):
    return call(f"{url}/rooms/{room}/deck", "PATCH",
                {"ops": ops, "name": "Ann", "me": me}, tok=tok)


def test_a_follower_is_sent_no_notes_hidden_slides_or_others_comments(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    mine, raw = _deck(url, room, f)
    text = raw["deck"]
    for secret in ("my whole-talk notes", "say hello", "fix this typo",
                   "The exam answers", "the other version"):
        assert secret not in text, secret
    assert [s["sid"] for s in mine["slides"]] == ["a", "v1", "b"]
    assert raw["by"] == "" and raw["paused"] is False
    # the owner's copy is whole
    whole, _ = _deck(url, room, owner)
    assert whole["notes"] == "my whole-talk notes"
    assert len(whole["slides"]) == 5
    # a follower's own comment comes back to them, and to no other
    st, j, _ = _patch(url, room, f, [{"o": "C", "s": "a", "c": "q1",
                                      "v": {"id": "q1", "text": "why?",
                                            "t": 2}}], "")
    assert st == 200, j
    got, _ = _deck(url, room, f)
    assert [c["id"] for c in got["slides"][0]["comments"]] == ["q1"]
    f2 = _follower(url, room, invs[0]["id"])
    other, _ = _deck(url, room, f2)
    assert "comments" not in other["slides"][0]
    # who changed what is not a follower's to read
    assert call(f"{url}/rooms/{room}/log", tok=f)[1] == {"log": []} or \
        call(f"{url}/rooms/{room}/log", tok=f)[1].get("log") == []


def test_the_followers_version_of_each_change(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    qf = store.listen(room, f, "stu")
    qo = store.listen(room, owner, "home")
    # the notes and a hidden slide's words: the followers get the new
    # version, and no change
    st, _, _ = _patch(url, room, owner, [
        {"o": "s", "s": "a", "f": "notes", "v": "secret aside"},
        {"o": "a", "s": "h", "i": "2", "f": "text", "v": "Answer: 42"},
        {"o": "a", "s": "a", "i": "1", "f": "text", "v": "Hello"}], "home")
    assert st == 200
    ev = [d for k, d in _events(qf) if k == "deck"]
    assert len(ev) == 1 and [op["f"] for op in ev[0]["ops"]] == ["text"]
    assert ev[0]["ops"][0]["v"] == "Hello" and ev[0]["by"] == ""
    assert "secret aside" not in json.dumps(ev)
    assert "Answer: 42" not in json.dumps(ev)
    # the presenter's own pages get every change
    assert len([d for k, d in _events(qo) if k == "deck"][0]["ops"]) == 3
    # a new slide, or one shown or hidden: the follower pulls their copy
    for ops in ([{"o": "S+", "s": "n", "v": {"sid": "n", "notes": "x",
                                              "annots": []}}],
                [{"o": "s", "s": "h", "f": "hide", "x": 1}]):
        assert _patch(url, room, owner, ops, "home")[0] == 200
        ev = [d for k, d in _events(qf) if k == "deck"]
        assert len(ev) == 1 and "ops" not in ev[0], ev
    # ...and the slide no longer hidden is in it, its notes still not
    got, _ = _deck(url, room, f)
    assert "h" in [s["sid"] for s in got["slides"]]
    assert all("notes" not in s for s in got["slides"])
    # a follower's comment goes to them alone among the followers
    f2 = _follower(url, room, invs[0]["id"])
    q2 = store.listen(room, f2, "sam")
    _events(qo)
    assert _patch(url, room, f, [{"o": "C", "s": "a", "c": "q9", "v": {
        "id": "q9", "text": "a question", "t": 3}}], "stu")[0] == 200
    assert [op["o"] for k, d in _events(qf) if k == "deck"
            for op in d["ops"]] == ["C"]
    assert [d["ops"] for k, d in _events(q2) if k == "deck"] == [[]]
    assert [op["o"] for k, d in _events(qo) if k == "deck"
            for op in d["ops"]] == ["C"]
    for q in (qf, qo, q2):
        store.unlisten(room, q)


def test_paused_the_followers_are_sent_nothing(srv, tmp_path):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    ed = _follower(url, room, invs[1]["id"])
    qf = store.listen(room, f, "stu")
    call(f"{url}/rooms/{room}/lead", "POST", {"s": "a", "n": 0,
                                              "name": "Alex"}, tok=owner)
    _events(qf)
    # only the presenter (or an admin) pauses
    for tok in (f, ed):
        st, _, _ = call(f"{url}/rooms/{room}/pause", "POST",
                        {"paused": True}, tok=tok)
        assert st == 403
    st, j, _ = call(f"{url}/rooms/{room}/pause", "POST", {"paused": True},
                    tok=owner)
    assert st == 200 and j == {"paused": True}
    assert _events(qf) == [("pause", {"paused": True})]
    assert call(f"{url}/rooms/{room}/me", tok=f)[1]["paused"] is True
    # the presenter moves and edits: no follower hears of it
    call(f"{url}/rooms/{room}/lead", "POST", {"s": "b", "n": 4,
                                              "name": "Alex"}, tok=owner)
    _patch(url, room, owner, [{"o": "a", "s": "a", "i": "1", "f": "text",
                               "v": "Next week's quiz"}], "")
    assert _events(qf) == []
    assert call(f"{url}/rooms/{room}/lead", tok=f)[1] == {"paused": True}
    # a follower opening the link now gets the copy kept when it paused
    got, raw = _deck(url, room, f)
    assert raw["paused"] is True and "Next week's quiz" not in raw["deck"]
    assert got["slides"][0]["annots"][0]["text"] == "Hi"
    # ...and their comment waits
    st, j, _ = _patch(url, room, f, [{"o": "C", "s": "a", "c": "q", "v": {
        "id": "q", "text": "hello?", "t": 1}}], "stu")
    assert st == 403 and "paused" in j["error"]
    # the editor link and the owner still get it all
    assert "Next week's quiz" in _deck(url, room, ed)[1]["deck"]
    # a server restart does not unpause it
    again = live.LiveStore(store.data, mailer=lambda *a: None)
    assert again.room(room).get("paused") is True
    assert again.get_deck(room, f)["paused"] is True
    # back on: the followers catch up -- a pull, then where the
    # presenter is
    st, j, _ = call(f"{url}/rooms/{room}/pause", "POST", {"paused": False},
                    tok=owner)
    assert j == {"paused": False}
    got = _events(qf)
    assert [k for k, _ in got] == ["pause", "deck", "lead"]
    assert "ops" not in got[1][1] and got[2][1]["s"] == "b"
    assert "Next week's quiz" in _deck(url, room, f)[1]["deck"]
    store.unlisten(room, qf)


def test_the_pointer_goes_as_the_tool_in_hand(srv):
    url, store = srv
    room, owner, invs = _room(url, store)
    f = _follower(url, room, invs[0]["id"])
    qf = store.listen(room, f, "stu")
    call(f"{url}/rooms/{room}/lead", "POST", {
        "s": "a", "n": 0, "mode": "show", "x": 0.5, "y": 0.5,
        "tool": "laser", "black": True, "white": True, "name": "Alex"},
        tok=owner)
    lead = _events(qf)[0][1]
    assert lead["tool"] == "laser" and lead["black"] and lead["white"] is True
    call(f"{url}/rooms/{room}/lead", "POST", {
        "s": "a", "n": 0, "tool": "<script>", "name": "Alex"}, tok=owner)
    lead = _events(qf)[0][1]
    assert lead["tool"] == "" and lead["black"] is lead["white"] is False
    store.unlisten(room, qf)


def test_the_editor_keeps_the_lecture_private():
    dot = lift_fn(LIVE_JS, "liveLeadDot")
    # an arrow, no name; the show's own laser and magnifier; black
    assert "live-lead-name" not in LIVE_JS and "st.name" not in dot
    assert "LIVE_ARROW" in dot and "talkPointAt(tool,st.x*100,st.y*100)" \
        in dot
    assert ("talkBlack(!!(live&&st.black&&st.mode==='show'),"
            "!!(st&&st.white))") in dot
    assert "if(!L||!L.follow)" in dot      # never the presenter's own
    lead = lift_fn(LIVE_JS, "liveLeadSoon")
    assert "tool:on&&mode==='view'" in lead and "black:" in lead
    # only the presenter's pointer is ever sent
    assert "if(!L||!L.canLead||!pres||pres.name!==L.name) return;" in \
        LIVE_JS
    # the presenter window's aim and a tool picked up reach the followers
    assert "liveAim([x/100,y/100])" in lift_fn(TALK_JS, "talkPointAt")
    assert "liveLeadSoon()" in lift_fn(TALK_JS, "talkToolsSync")
    # Live / Paused beside Present: words and an icon, in the play group
    grp = DECK_HTML[DECK_HTML.index('class="dc-savegrp qat-playgrp"'):]
    grp = grp[:grp.index('<!-- The tools fold away, leaving the page. Double-clicking a'
                         ' tab or')]
    assert 'id="live-air"' in grp and 'data-ic="eye"' in grp
    air = lift_fn(LIVE_JS, "liveAirDraw")
    assert "'Paused':'Live'" in air and "bic(off?'pause':'eye')" in air
    assert "fitTabStrip" in air
    assert ".live-air[aria-pressed=\"true\"]{background:#c62828" in DECK_CSS
    # a follower, paused: a cover, no Back/Next/Comment, no slide target
    assert "L.paused||!st" in lift_fn(LIVE_JS, "liveFollowTarget")
    assert "if(i<0&&st.s) return null;" in lift_fn(LIVE_JS,
                                                   "liveFollowTarget")
    assert "'Sharing is paused'" in lift_fn(LIVE_JS, "liveFollowBar")
    assert "The presenter has paused" in lift_fn(LIVE_JS, "livePausedCover")
