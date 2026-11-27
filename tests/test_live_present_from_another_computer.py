"""Present to the followers from another computer.

A Present link, opened on the lecture-theatre computer, may lead the
follow links' followers as the link's maker does; one sign-in leads at a
time. Starting to present (or Take control) takes control; the computer
without it is refused, so one left at home in the editor never pulls the
followers away. Driven over HTTP here; the browsers' half is
tests/test_live_present_from_another_computer_in_a_browser.py.
"""

from __future__ import annotations

import re

from helpers_js import ASSETS, lift_fn, lift_var
from junoview.server import live
from test_live_follow_along import DECK, _events, _follower, _room, srv
from test_live_server import call

__all__ = ["srv"]   # the fixture, shared

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
APP_JS = (ASSETS / "js" / "app.js").read_text(encoding="utf-8")
FOLLOW = {"role": "follow", "mode": "link"}
PRESENT = {"role": "present", "mode": "link"}


def _lead(url, room, tok, **body):
    body.setdefault("n", 0)
    return call(f"{url}/rooms/{room}/lead", "POST", body, tok=tok)


def test_a_present_link_leads_while_there_is_someone_to_follow(srv):
    url, store = srv
    room, owner, invs = _room(url, store, PRESENT)
    assert invs[0]["role"] == "present"
    pr = _follower(url, room, invs[0]["id"])
    me = call(f"{url}/rooms/{room}/me", tok=pr)[1]
    assert me["role"] == "present" and me["lead"] is False
    assert _lead(url, room, pr)[0] == 403        # no follow link yet
    call(f"{url}/rooms/{room}/invites", "POST", FOLLOW, tok=owner)
    me = call(f"{url}/rooms/{room}/me", tok=pr)[1]
    assert me["lead"] is True and me["control"] is None
    # it edits as an edit link does, animations too
    old = DECK
    new = {"name": "talk", "slides": DECK["slides"] + [
        {"sid": "c", "annots": [], "anim": [{"oid": "1"}]}]}
    assert live.refused(old, new, "present", False) == ""
    assert "present" in live.WRITERS and "present" in live.ROLES
    assert live.ROLES.index("edit") < live.ROLES.index("present") < \
        live.ROLES.index("admin")


def test_one_computer_presents_at_a_time(srv):
    url, store = srv
    room, owner, invs = _room(url, store, FOLLOW, PRESENT)
    f = _follower(url, room, invs[0]["id"])
    pr = _follower(url, room, invs[1]["id"])
    qf = store.listen(room, f, "")
    qo = store.listen(room, owner, "home")
    qp = store.listen(room, pr, "lectern")
    # the owner at home moves first: the owner holds control
    st, j, _ = _lead(url, room, owner, n=0, mode="edit", name="Alex")
    assert st == 200 and j["followers"] == 1
    assert ("control", {"name": "Alex", "you": True, "gone": False}) in \
        _events(qo)
    assert ("control", {"name": "Alex", "you": False, "gone": False}) in \
        _events(qp)
    _events(qf)
    # the lectern computer moving in its editor is refused, and told who
    st, j, _ = _lead(url, room, pr, n=1, mode="edit", name="Lectern")
    assert st == 409 and j["control"] == {"name": "Alex", "you": False,
                                          "gone": False}
    assert _events(qf) == []                    # the followers stay put
    # ...and starting to present there takes control
    st, j, _ = _lead(url, room, pr, n=1, mode="show", step=2, take=True,
                     name="Lectern")
    assert st == 200
    got = _events(qf)
    assert [k for k, _ in got] == ["lead"] and got[0][1]["n"] == 1
    assert got[0][1]["mode"] == "show" and got[0][1]["name"] == "Lectern"
    assert ("control", {"name": "Lectern", "you": False, "gone": False}) \
        in _events(qo)
    assert ("control", {"name": "Lectern", "you": True, "gone": False}) \
        in _events(qp)
    # control is never said to the followers, and fp is never sent
    assert all("fp" not in d for _, d in _events(qo) + _events(qp))
    # now home is refused, and the lectern goes on without taking again
    assert _lead(url, room, owner, n=0, name="Alex")[0] == 409
    assert _lead(url, room, pr, n=2, mode="show", name="Lectern")[0] == 200
    assert call(f"{url}/rooms/{room}/me", tok=owner)[1]["control"] == {
        "name": "Lectern", "you": False, "gone": False}
    # Take control at home brings the followers back
    assert _lead(url, room, owner, n=0, take=True, name="Alex")[0] == 200
    assert _events(qf)[-1][1]["name"] == "Alex"
    assert _lead(url, room, pr, n=3, name="Lectern")[0] == 409
    for q in (qf, qo, qp):
        store.unlisten(room, q)


def test_control_lapses_a_minute_after_its_pages_close(srv):
    url, store = srv
    room, owner, invs = _room(url, store, FOLLOW, PRESENT)
    pr = _follower(url, room, invs[1]["id"])
    qo = store.listen(room, owner, "home")
    qp = store.listen(room, pr, "lectern")
    assert _lead(url, room, pr, take=True, name="Lectern")[0] == 200
    _events(qo)
    store.unlisten(room, qp)                     # the lectern page closed
    assert ("control", {"name": "Lectern", "you": False, "gone": True}) \
        in _events(qo)
    # within the minute (a reload, a blip) it is still the lectern's
    assert _lead(url, room, owner, name="Alex")[0] == 409
    # back within the minute: said, and no longer gone
    qp = store.listen(room, pr, "lectern2")
    assert ("control", {"name": "Lectern", "you": False, "gone": False}) \
        in _events(qo)
    store.unlisten(room, qp)
    _events(qo)
    with store.lock:
        store.control[room]["t"] -= 61
    assert call(f"{url}/rooms/{room}/me", tok=owner)[1]["control"] is None
    assert _lead(url, room, owner, name="Alex")[0] == 200
    store.unlisten(room, qo)
    # the room removed takes its control with it
    store.host_remove(store.host_key, room)
    assert room not in store.control


def test_the_presenter_sees_the_private_questions(srv):
    url, store = srv
    room, owner, invs = _room(url, store, FOLLOW, PRESENT)
    f = _follower(url, room, invs[0]["id"])
    pr = _follower(url, room, invs[1]["id"])
    qp = store.listen(room, pr, "lectern")
    store.chat(room, f, {"text": "Can you go back?", "to": "host",
                         "name": "Sam"})
    assert [d["text"] for k, d in _events(qp) if k == "chat"] == [
        "Can you go back?"]
    assert [x["text"] for x in store.chat(room, pr)] == ["Can you go back?"]
    store.unlisten(room, qp)


def test_the_editor_presents_from_another_computer():
    levels = lift_var(LIVE_JS, "LIVE_LEVELS")
    assert "['present','Present (edit, and present to the followers from " \
        "another '" in levels
    assert levels.index("'edit-noanim'") < levels.index("'present'") < \
        levels.index("'admin'")
    lead = lift_fn(LIVE_JS, "liveLeadSoon")
    # starting to present, or Take control, takes control; without it,
    # nothing is sent
    assert "take=!!L2.takeNow||(show&&!liveLeadShow)" in lead
    assert "if(!take&&!liveControlMine(L2)) return;" in lead
    assert "st.take=true" in lead and "e.status===409" in lead
    mine = lift_fn(LIVE_JS, "liveControlMine")
    assert "c.gone&&Date.now()-L.controlAt>60000" in mine
    row = lift_fn(LIVE_JS, "liveControlRow")
    assert "liveIcBtn('present','Take control'" in row    # words + icon
    assert "liveControlRow(L)" in lift_fn(LIVE_JS, "livePeopleDraw")
    assert "followers follow '+LIVE.control.name" in lift_fn(LIVE_JS,
                                                             "livePill")
    assert "es.addEventListener('control'" in LIVE_JS
    assert "liveControlSet(L2,e.body&&e.body.control)" in lead
    # the out-of-date server notice knows the new number
    m = re.search(r"var SV_LIVE_API=(\d+);", APP_JS)
    assert m and int(m.group(1)) == live.LIVE_API == 2
    assert "Present links (presenting to the followers" in APP_JS
