"""The live server prototype, driven over real HTTP.

Each test starts ``server/live.py``'s handler on a free port with a
throwaway data folder and no app to serve, and talks to it the way the
editor's 66-live.js does: make a room with the host key, get in by each
access mode, save, cross two saves, and listen on the event stream.
"""

from __future__ import annotations

import json
import re
import socket
import socketserver
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from helpers_js import ASSETS, js_engine, lift_fn, lift_var
from junoview import assets
from junoview.server import app, live, remote

DECK = json.dumps({"name": "talk", "slides": [{"sid": "a"}, {"sid": "b"}]})


@pytest.fixture
def srv(tmp_path):
    sent: list = []
    store = live.LiveStore(tmp_path, mailer=lambda to, code, name:
                           sent.append((to, code)))
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 20)
    s = live._LiveServer(("127.0.0.1", 0), h)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{s.server_address[1]}{live.API}"
    yield url, store, sent
    s.shutdown()
    s.server_close()


def call(url, method="GET", body=None, tok="", key="", origin=""):
    h = {"Content-Type": "application/json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    if key:
        h["X-Host-Key"] = key
    if origin:
        h["Origin"] = origin
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), dict(e.headers)


def make(url, store, access):
    st, j, _ = call(url + "/rooms", "POST",
                    {"name": "talk", "deck": DECK, "access": access},
                    key=store.host_key)
    assert st == 200, j
    return j


def test_only_the_host_key_makes_a_room(srv):
    url, store, _ = srv
    st, j, _ = call(url + "/rooms", "POST", {"name": "x", "deck": DECK},
                    key="wrong")
    assert st == 403
    assert make(url, store, {"mode": "link"})["room"]


def test_anyone_with_the_link(srv):
    url, store, _ = srv
    room = make(url, store, {"mode": "link"})["room"]
    st, info, _ = call(f"{url}/rooms/{room}/info")
    assert info == {"name": "talk", "mode": "link", "prototype": True,
                    "role": "edit", "copies": True, "talk": True}
    st, j, _ = call(f"{url}/rooms/{room}/join", "POST", {})
    st, d, _ = call(f"{url}/rooms/{room}/deck", tok=j["token"])
    assert st == 200 and d["deck"] == DECK and d["rev"] == 1
    # no token, a made-up token, a made-up room: all refused
    assert call(f"{url}/rooms/{room}/deck")[0] == 401
    assert call(f"{url}/rooms/{room}/deck", tok="x.y")[0] == 401
    assert call(f"{url}/rooms/{'z' * 22}/info")[0] == 404
    assert call(f"{url}/rooms/..%2F..%2Fsecret/info")[0] == 404


def test_a_passcode_and_its_limit(srv):
    url, store, _ = srv
    room = make(url, store, {"mode": "passcode", "passcode": "tulip"})["room"]
    meta = json.loads((store.data / "rooms" / f"{room}.meta.json")
                      .read_text())
    assert "tulip" not in json.dumps(meta)          # only its hash is kept
    assert call(f"{url}/rooms/{room}/join", "POST",
                {"passcode": "rose"})[0] == 403
    st, j, _ = call(f"{url}/rooms/{room}/join", "POST", {"passcode": "tulip"})
    assert st == 200 and j["token"]
    for _ in range(8):
        call(f"{url}/rooms/{room}/join", "POST", {"passcode": "no"})
    assert call(f"{url}/rooms/{room}/join", "POST",
                {"passcode": "tulip"})[0] == 429


def test_listed_emails_get_a_code(srv):
    url, store, sent = srv
    room = make(url, store, {"mode": "emails",
                             "emails": "Ann@Uni.ac.uk, junk, bo@x.org"})["room"]
    # an address not on the list gets the same answer, and no mail
    st, j, _ = call(f"{url}/rooms/{room}/join", "POST",
                    {"email": "eve@x.org"})
    assert (st, j) == (200, {"sent": True}) and sent == []
    call(f"{url}/rooms/{room}/join", "POST", {"email": "ann@uni.ac.uk"})
    (to, code), = sent
    assert to == "ann@uni.ac.uk"
    assert call(f"{url}/rooms/{room}/verify", "POST",
                {"email": to, "code": "000000" if code != "000000"
                 else "111111"})[0] == 403
    st, j, _ = call(f"{url}/rooms/{room}/verify", "POST",
                    {"email": to, "code": code})
    assert st == 200 and j["token"]
    # a code works once
    assert call(f"{url}/rooms/{room}/verify", "POST",
                {"email": to, "code": code})[0] == 403


def test_saves_count_up_and_crossed_saves_are_refused(srv):
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room, tok = j["room"], j["token"]
    new = json.dumps({"name": "talk", "slides": [{"sid": "a"}]})
    st, r, _ = call(f"{url}/rooms/{room}/deck", "PUT",
                    {"deck": new, "base": 1, "name": "Ann"}, tok=tok)
    assert (st, r) == (200, {"rev": 2})
    # a save made from rev 1 is behind: 409, and the client merges
    assert call(f"{url}/rooms/{room}/deck", "PUT",
                {"deck": DECK, "base": 1}, tok=tok)[0] == 409
    assert call(f"{url}/rooms/{room}/deck", "PUT",
                {"deck": "not json", "base": 2}, tok=tok)[0] == 400
    st, d, _ = call(f"{url}/rooms/{room}/deck", tok=tok)
    assert d["deck"] == new and d["by"] == "Ann"


def test_changing_the_access_signs_everyone_else_out(srv):
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room, owner = j["room"], j["token"]
    guest = call(f"{url}/rooms/{room}/join", "POST", {})[1]["token"]
    assert call(f"{url}/rooms/{room}/access", "POST", {"mode": "link"},
                tok=guest)[0] == 403
    st, r, _ = call(f"{url}/rooms/{room}/access", "POST",
                    {"mode": "passcode", "passcode": "lilac"}, tok=owner)
    assert st == 200
    assert call(f"{url}/rooms/{room}/deck", tok=guest)[0] == 401
    # whoever shared it is never signed out by their own change
    assert call(f"{url}/rooms/{room}/deck", tok=owner)[0] == 200
    assert call(f"{url}/rooms/{room}/deck", tok=r["token"])[0] == 200


def test_junoview_com_may_call_it_and_other_sites_may_not(srv):
    url, store, _ = srv
    h = call(url + "/hello", origin="https://junoview.com")[2]
    assert h.get("Access-Control-Allow-Origin") == "https://junoview.com"
    h = call(url + "/hello", origin="https://evil.example")[2]
    assert "Access-Control-Allow-Origin" not in h
    h = call(url + "/hello", origin="http://127.0.0.1:8765")[2]
    assert h.get("Access-Control-Allow-Origin") == "http://127.0.0.1:8765"


def test_the_event_stream_carries_saves_and_people(srv):
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room, tok = j["room"], j["token"]
    r = urllib.request.urlopen(f"{url}/rooms/{room}/events?t={tok}",
                               timeout=10)
    assert r.readline().startswith(b"retry:")
    r.readline()
    call(f"{url}/rooms/{room}/here", "POST",
         {"me": "m1", "name": "Ann", "slide": 2}, tok=tok)
    call(f"{url}/rooms/{room}/deck", "PUT",
         {"deck": DECK, "base": 1, "name": "Ann", "me": "m1"}, tok=tok)
    got = []
    while len(got) < 2:
        line = r.readline().decode()
        if line.startswith("data:"):
            got.append(json.loads(line[5:]))
    r.close()
    assert got[0] == {"people": [{"me": "m1", "name": "Ann", "slide": 2}],
                      "followers": 0}
    assert got[1] == {"rev": 2, "by": "Ann", "from": "m1"}


def test_the_part_is_listed_and_the_doors_exist():
    assert "66-live" in assets.DECK_PARTS
    html = assets.deck_html()
    assert 'id="mi-live"' in html and 'id="live-pill"' in html
    # the File row says it is a prototype, in words, beside the name
    assert "Live share <span class=\"live-proto\">prototype</span>" in html
    js = assets.deck_js()
    assert "liveEdited();" in js and "liveBoot();" in js


def _merge(base, mine, theirs):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine on this machine")
    cmd, env = eng
    src = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("function deep(o){return JSON.parse(JSON.stringify(o));}"
                     + lift_fn(src, "liveAlike") + lift_fn(src, "liveSpan")
                     + lift_fn(src, "liveSplice") + lift_fn(src, "liveMerge")
                     + "\nconsole.log(JSON."
                     f"stringify(liveMerge({json.dumps(base)},"
                     f"{json.dumps(mine)},{json.dumps(theirs)})));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _s(sid, t=""):
    return {"sid": sid, "t": t}


def test_two_people_on_different_slides_both_keep_their_edits():
    base = {"theme": "a", "slides": [_s("1"), _s("2"), _s("3")]}
    mine = {"theme": "a", "slides": [_s("1", "mine"), _s("2"), _s("3"),
                                     _s("4", "new")]}
    theirs = {"theme": "b", "slides": [_s("1"), _s("2", "theirs")]}
    out = _merge(base, mine, theirs)
    # my edit and my new slide, their edit, their deletion of 3 and their
    # theme (I did not touch the theme)
    assert out == {"theme": "b", "slides": [
        _s("1", "mine"), _s("2", "theirs"), _s("4", "new")]}


def test_the_same_slide_the_last_save_wins_and_my_deletion_stands():
    base = {"slides": [_s("1"), _s("2")]}
    mine = {"slides": [_s("1", "mine")]}            # I deleted 2
    theirs = {"slides": [_s("1", "theirs"), _s("2")]}
    assert _merge(base, mine, theirs) == {"slides": [_s("1", "mine")]}
    # ...but a slide they changed is not deleted under them
    theirs = {"slides": [_s("1"), _s("2", "theirs")]}
    assert _merge(base, mine, theirs)["slides"][1] == _s("2", "theirs")


def test_a_change_of_access_ends_the_streams_already_open(srv):
    """A token is checked when a stream opens, so a guest's stream opened
    before an access change must be ended by it, told why and then closed,
    or it would go on carrying who is here."""
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room, owner = j["room"], j["token"]
    guest = call(f"{url}/rooms/{room}/join", "POST", {})[1]["token"]
    call(f"{url}/rooms/{room}/here", "POST", {"me": "g1", "name": "Bo"},
         tok=guest)
    r = urllib.request.urlopen(f"{url}/rooms/{room}/events?t={guest}",
                               timeout=10)
    r.readline()
    r.readline()
    call(f"{url}/rooms/{room}/access", "POST",
         {"mode": "passcode", "passcode": "lilac"}, tok=owner)
    rest = r.read().decode()      # returns because the server closed it
    assert "event: access" in rest and '"out": true' in rest
    assert store.listeners.get(room, []) == []
    # and the signed-out are no longer counted as here
    assert store.people.get(room, {}) == {}


def _obj(oid, t=""):
    return {"oid": oid, "t": t}


def test_two_people_on_one_slide_keep_their_own_boxes():
    """A slide changed by both people merges by object (oid)."""
    base = {"slides": [{"sid": "1", "annots": [_obj("a"), _obj("b")]}]}
    mine = {"slides": [{"sid": "1", "annots": [_obj("a", "mine"), _obj("b"),
                                               _obj("c", "new")]}]}
    theirs = {"slides": [{"sid": "1", "bg": "red",
                          "annots": [_obj("a"), _obj("b", "theirs")]}]}
    out = _merge(base, mine, theirs)
    assert out == {"slides": [{"sid": "1", "bg": "red", "annots": [
        _obj("a", "mine"), _obj("b", "theirs"), _obj("c", "new")]}]}
    # the same box: the last save (mine, merging) wins
    theirs = {"slides": [{"sid": "1", "annots": [_obj("a", "theirs"),
                                                 _obj("b")]}]}
    assert _merge(base, mine, theirs)["slides"][0]["annots"][0] == \
        _obj("a", "mine")


def test_a_slide_with_unkeyed_objects_falls_back_to_mine_whole():
    base = {"slides": [{"sid": "1", "annots": [{"t": ""}]}]}
    mine = {"slides": [{"sid": "1", "annots": [{"t": "mine"}]}]}
    theirs = {"slides": [{"sid": "1", "annots": [{"t": "theirs"}]}]}
    assert _merge(base, mine, theirs)["slides"][0]["annots"] == \
        [{"t": "mine"}]


def test_bad_requests_get_answers_not_dropped_connections(srv):
    """Bad requests get answers, not dropped connections. Each of these
    must not raise out of the handler (no answer at all), and the length
    case must not wait forever."""
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room, tok = j["room"], j["token"]
    assert call(url + "/rooms", "POST", {"name": "x", "deck": DECK},
                key="clé")[0] == 403          # non-ASCII host key
    assert call(f"{url}/rooms/{room}/deck", "PUT",
                {"deck": DECK, "base": "x"}, tok=tok)[0] == 400
    assert call(f"{url}/rooms/{room}/here", "POST",
                {"me": "m", "slide": "x"}, tok=tok)[0] == 400
    import http.client
    host, port = url.split("//")[1].split("/")[0].split(":")
    c = http.client.HTTPConnection(host, int(port), timeout=5)
    c.putrequest("POST", f"{live.API}/rooms/{room}/join")
    c.putheader("Content-Length", "-5")
    c.endheaders()
    assert c.getresponse().status == 400
    c.close()


@pytest.mark.parametrize("cls", [app._Server, live._LiveServer,
                                 remote._RemoteServer])
def test_a_room_of_people_may_open_the_link_at_once(cls, monkeypatch):
    """Connections that arrive before the server has taken the ones ahead
    of them wait their turn. Python lets five wait and Windows refuses the
    sixth: a page whose script was refused has buttons that do nothing."""
    monkeypatch.setattr(socketserver.TCPServer, "request_queue_size", 5)
    srv = cls(("127.0.0.1", 0), None)      # listening, and taking none yet
    waiting = []
    try:
        for _ in range(60):
            waiting.append(socket.create_connection(
                srv.server_address[:2], timeout=5))
        assert len(waiting) == 60
    finally:
        for c in waiting:
            c.close()
        srv.server_close()


@pytest.mark.parametrize("cls", [app._Server, live._LiveServer,
                                 remote._RemoteServer])
def test_a_window_closed_before_its_answer_is_no_error(cls, capsys):
    """Closing a browser window while a save is answered printed two
    tracebacks in the terminal. Anything else that goes wrong is printed."""
    srv = cls(("127.0.0.1", 0), None)
    try:
        for err in (BrokenPipeError(), ConnectionResetError(),
                    ConnectionAbortedError(), ValueError("a real one")):
            try:
                raise err
            except Exception:
                srv.handle_error(None, ("127.0.0.1", 1))
            said = capsys.readouterr().err
            assert ("a real one" in said) == isinstance(err, ValueError)
            assert bool(said) == isinstance(err, ValueError)
    finally:
        srv.server_close()


def test_one_link_cannot_take_every_thread(srv, monkeypatch):
    url, store, _ = srv
    monkeypatch.setattr(live, "MAX_PEOPLE", 2)
    j = make(url, store, {"mode": "link"})
    room, tok = j["room"], j["token"]
    open_ = [urllib.request.urlopen(f"{url}/rooms/{room}/events?t={tok}",
                                    timeout=10) for _ in range(2)]
    try:
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(f"{url}/rooms/{room}/events?t={tok}",
                                   timeout=10)
        assert e.value.code == 429
        for n in ("a", "b"):
            call(f"{url}/rooms/{room}/here", "POST", {"me": n}, tok=tok)
        assert call(f"{url}/rooms/{room}/here", "POST", {"me": "c"},
                    tok=tok)[0] == 429
    finally:
        for r in open_:
            r.close()


def test_the_host_key_can_come_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("JUNOVIEW_LIVE_HOST_KEY", "from-the-platform")
    assert live.LiveStore(tmp_path).host_key == "from-the-platform"
    assert not (tmp_path / "host-key").exists()


def test_behind_a_proxy_tries_are_counted_per_visitor(tmp_path):
    store = live.LiveStore(tmp_path)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 20,
                          "https://slides.example.org", True)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_address[1]}{live.API}"
    try:
        assert call(url + "/hello")[1]["url"] == "https://slides.example.org"
        room = make(url, store, {"mode": "passcode",
                                 "passcode": "tulip"})["room"]

        def join(ip, pc):
            req = urllib.request.Request(
                f"{url}/rooms/{room}/join", method="POST",
                data=json.dumps({"passcode": pc}).encode(),
                headers={"Content-Type": "application/json",
                         "X-Forwarded-For": f"6.6.6.6, {ip}"})
            try:
                return urllib.request.urlopen(req, timeout=10).status
            except urllib.error.HTTPError as e:
                return e.code
        for _ in range(8):
            join("1.1.1.1", "no")
        assert join("1.1.1.1", "tulip") == 429     # this visitor waits
        assert join("2.2.2.2", "tulip") == 200     # another does not
    finally:
        s.shutdown()
        s.server_close()


def test_the_local_app_starts_one_live_server_and_reuses_it(monkeypatch,
                                                            tmp_path):
    """File > Live share in the local app (/api/livestart) starts the live
    server once, and again on all interfaces only when asked to let the
    network in."""
    made = []
    real_start = live.start_live_server

    def fake_start(**kw):
        run = real_start(host=kw["host"], port=0,
                                     data=tmp_path, serve_app=False,
                                     quiet=True)
        made.append(kw["host"])
        return run
    monkeypatch.setattr(live, "start_live_server", fake_start)
    monkeypatch.setattr(live, "_LOCAL", {})
    try:
        a = live.local_live(False)
        b = live.local_live(False)
        assert a == b and made == ["127.0.0.1"]
        assert a["srv"].startswith("http://127.0.0.1:") and a["key"]
        c = live.local_live(True)
        assert made == ["127.0.0.1", "0.0.0.0"] and c["key"] == a["key"]
        st, h, _ = call(c["srv"] + live.API + "/hello")
        assert h["url"] == c["share"]
    finally:
        live._LOCAL["run"].stop()


def _box(text, **kw):
    return dict({"oid": "a", "text": text}, **kw)


def _one_box(base, mine, theirs):
    out = _merge({"slides": [{"sid": "1", "annots": [base]}]},
                 {"slides": [{"sid": "1", "annots": [mine]}]},
                 {"slides": [{"sid": "1", "annots": [theirs]}]})
    return out["slides"][0]["annots"][0]


def test_two_edits_in_one_box_both_stay_when_they_are_apart():
    """One person fixes the first sentence, another the last."""
    base = "The cat sat. It was warm. The end."
    got = _one_box(_box(base), _box("The dog sat. It was warm. The end."),
                   _box("The cat sat. It was warm. Fin."))
    assert got["text"] == "The dog sat. It was warm. Fin."
    # ...either way round
    got = _one_box(_box(base), _box("The cat sat. It was warm. Fin."),
                   _box("The dog sat. It was warm. The end."))
    assert got["text"] == "The dog sat. It was warm. Fin."


def test_two_edits_to_the_same_words_are_the_last_saves():
    base = "The cat sat."
    got = _one_box(_box(base), _box("The dog sat."), _box("The cow sat."))
    assert got["text"] == "The dog sat."


def test_only_words_are_spliced_never_a_style_or_a_colour():
    got = _one_box(_box("x", style="body"), _box("x", style="title"),
                   _box("x", style="bodyline"))
    assert got["style"] == "title"
    # and a box both changed in different fields keeps both changes
    got = _one_box(_box("x", size=3, bg=0), _box("x", size=5, bg=0),
                   _box("x", size=3, bg=1))
    assert (got["size"], got["bg"]) == (5, 1)


def test_speaker_notes_merge_like_words():
    out = _merge({"slides": [{"sid": "1", "notes": "Say A. Say B."}]},
                 {"slides": [{"sid": "1", "notes": "Say A! Say B."}]},
                 {"slides": [{"sid": "1", "notes": "Say A. Say B!"}]})
    assert out["slides"][0]["notes"] == "Say A! Say B!"


def test_a_page_gone_without_a_goodbye_leaves_the_count(srv, monkeypatch):
    """A reload in some browsers (the in-app one, driven) never sends its
    pagehide beacon; the stream closing is what says it left."""
    import socket
    import time
    url, store, _ = srv
    monkeypatch.setattr(live, "HEARTBEAT", 0.2)
    j = make(url, store, {"mode": "link"})
    room, tok = j["room"], j["token"]
    host, port = url.split("//")[1].split("/")[0].split(":")
    s = socket.create_connection((host, int(port)), timeout=5)
    s.sendall(f"GET {live.API}/rooms/{room}/events?t={tok}&me=m1 "
              "HTTP/1.0\r\n\r\n".encode())
    s.recv(100)
    call(f"{url}/rooms/{room}/here", "POST", {"me": "m1", "name": "Bo"},
         tok=tok)
    assert "m1" in store.people[room]
    s.close()                       # the page vanished
    for _ in range(50):
        if "m1" not in store.people.get(room, {}):
            break
        time.sleep(0.1)
    assert "m1" not in store.people.get(room, {})


# ---- Links with roles, the change log, chat, copies ---------------------

def _deck(*slides, **kw):
    return json.dumps(dict({"name": "talk", "slides": list(slides)}, **kw))


def _sl(sid, *objs, **kw):
    return dict({"sid": sid, "annots": list(objs)}, **kw)


def _ob(oid, text="", **kw):
    return dict({"oid": oid, "text": text, "x": 1}, **kw)


def _roomed(url, store, *invites):
    st, j, _ = call(url + "/rooms", "POST",
                    {"name": "talk", "deck": _deck(_sl("s1", _ob("a"))),
                     "invites": list(invites)}, key=store.host_key)
    assert st == 200, j
    return j


def _in(url, room, iid, **body):
    st, j, _ = call(f"{url}/rooms/{room}/join", "POST", dict(body, i=iid))
    assert st == 200, j
    return j["token"]


def _save(url, room, tok, deck, name="x"):
    rev = call(f"{url}/rooms/{room}/deck", tok=tok)[1]["rev"]
    return call(f"{url}/rooms/{room}/deck", "PUT",
                {"deck": deck, "base": rev, "name": name}, tok=tok)


def test_each_link_has_its_own_role_and_way_in(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment", "mode": "link"},
                {"role": "edit", "mode": "passcode", "passcode": "tulip"})
    room = j["room"]
    by = {v["role"]: v["id"] for v in j["invites"]}
    info = call(f"{url}/rooms/{room}/info?i={by['comment']}")[1]
    assert info["role"] == "comment"
    info = call(f"{url}/rooms/{room}/info?i={by['edit']}")[1]
    assert info["mode"] == "passcode"
    assert call(f"{url}/rooms/{room}/join", "POST",
                {"i": by["edit"], "passcode": "no"})[0] == 403
    c = _in(url, room, by["comment"])
    assert call(f"{url}/rooms/{room}/me", tok=c)[1]["role"] == "comment"
    # a made-up link is not a way in
    assert call(f"{url}/rooms/{room}/join", "POST", {"i": "nope"})[0] == 404


def test_comment_only_can_comment_and_nothing_else(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment"})
    room = j["room"]
    c = _in(url, room, j["invites"][0]["id"])
    st, r, _ = _save(url, room, c, _deck(_sl("s1", _ob("a", "new words"))))
    assert st == 403 and r["error"] == ("you can only comment here "
                                        "(slide 1: an object's text)")
    st, _r, _ = _save(url, room, c, _deck(_sl(
        "s1", _ob("a"), comments=[{"id": "c1", "text": "cut this?"}])))
    assert st == 200


def test_text_only_changes_words_and_never_moves_a_thing(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "text"})
    room = j["room"]
    t = _in(url, room, j["invites"][0]["id"])
    ok = _save(url, room, t, _deck(_sl("s1", _ob("a", "better"))))
    assert ok[0] == 200
    bad = [_deck(_sl("s1", _ob("a", "better", x=9))),          # moved
           _deck(_sl("s1", _ob("a", "better"), _ob("b"))),     # added
           _deck(_sl("s1", _ob("a", "better")), _sl("s2")),    # a slide
           _deck(_sl("s1", _ob("a", "better")), theme="dark")]  # design
    for d in bad:
        st, r, _ = _save(url, room, t, d)
        assert st == 403
        assert r["error"].startswith("you can only change the words here")


def test_a_words_link_cannot_rewrite_an_html_box():
    """An HTML box's source is what the box draws and, with its scripts on,
    runs; it is not words. A words-only link changes a text box's words
    beside it, never the HTML; an edit link may change both."""
    def deck(src, words="", js=None):
        box = {"oid": "h", "k": "html", "x": 1, "y": 1, "html": src}
        if js:
            box["js"] = 1
        return {"slides": [{"sid": "1", "annots": [
            {"oid": "t", "k": "text", "x": 1, "text": words}, box]}]}
    old = deck("<h2>Results</h2>", js=1)
    assert live.refused(old, deck("<h2>Results</h2>", "new words", 1),
                        "text", True) == ""
    why = live.refused(old, deck("<script>alert(1)</script>", js=1),
                       "text", True)
    assert why == ("you can only change the words here "
                   "(slide 1: an HTML box's HTML)")
    # its switches are named as the box's tab names them
    assert live.refused(old, deck("<h2>Results</h2>"), "text", True) == (
        "you can only change the words here "
        "(slide 1: an HTML box's Run scripts setting)")
    assert live.refused(old, deck("<h2>Changed</h2>", js=1),
                        "edit", True) == ""


def test_animations_can_be_locked_on_an_edit_link(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "edit", "anim": False})
    room = j["room"]
    e = _in(url, room, j["invites"][0]["id"])
    assert _save(url, room, e, _deck(_sl("s1", _ob("a", x=5))))[0] == 200
    st, r, _ = _save(url, room, e,
                     _deck(_sl("s1", _ob("a", x=5, anim={"in": 1}))))
    assert st == 403
    assert r["error"] == "animations are locked for you here (slide 1)"
    st, r, _ = _save(url, room, e,
                     _deck(_sl("s1", _ob("a", x=5), trans="fade")))
    assert st == 403
    # every other way an object, a slide or the presentation is animated
    for k, v in (("mo", {"sp": 2}), ("out", 1), ("after", 0.5),
                 ("focus", {"fx": "pulse", "at": 1}),
                 ("tie", {"to": "series", "id": "c", "at": "A"}),
                 ("paths", [{"at": 1, "k": "line"}]),
                 ("states", [{"ct": "line"}]),
                 ("gen", {"lang": "python", "src": "def steps(chart): ..."})):
        st, r, _ = _save(url, room, e, _deck(_sl("s1", _ob("a", x=5, **{k: v}))))
        assert (st, r["error"]) == (
            403, "animations are locked for you here (slide 1)"), k
    for k, v in (("adv", 3), ("advb", 1), ("advc", 1)):
        st, r, _ = _save(url, room, e, _deck(_sl("s1", _ob("a", x=5), **{k: v})))
        assert st == 403, k
    st, r, _ = _save(url, room, e, _deck(
        _sl("s1", _ob("a", x=5)), animRule={"k": {"text": {"fx": "fade"}}}))
    assert (st, r["error"]) == (
        403, "animations are locked for you here "
        "(the presentation's animation rule)")
    assert _save(url, room, e, _deck(_sl("s1", _ob("a", x=6))))[0] == 200
    # whoever shared it is an admin, locks or not
    st, r, _ = _save(url, room, j["token"],
                     _deck(_sl("s1", _ob("a", x=5, anim={"in": 1}))))
    assert st == 200


def test_what_points_at_words_goes_where_they_go():
    """Typing before words that are marked, or that are zoomed in on, moves
    the mark and tells the focus where they are now, in the same save. A
    link that may change the words, or anything but the animations, was
    refused for that, and the typing undone."""
    def deck(words, at, mark=None, focus=None):
        return json.loads(_deck(_sl(
            "s1", _ob("a", words, focus=[
                {"fx": "glow", "at": 1, "t": [at, at + 4], "w": "crop",
                 **(focus or {})}]),
            {"k": "draw", "oid": "m", "x": at, "y": 2, "w": 9, "h": 4,
             "pts": [[0, at / 100], [1, 1]], "color": "@warm",
             "anim": {"type": "draw", "order": 2},
             "mk": {"f": "circle", "on": "a", "t": [at, at + 4],
                    "w": "crop", "b": [at, 2, 9, 4], "n": 7},
             **(mark or {})})))
    old, new = deck("The crop", 4), deck("The whole crop", 10)
    assert live.refused(old, new, "text", True) == ""
    assert live.refused(old, new, "edit", False) == ""
    assert live.changes(old, new) == ["slide 1: words"]
    # ...and what the mark is, or what the words do, is still not theirs
    mk = {"f": "box", "on": "a", "t": [10, 14], "w": "crop", "n": 7}
    assert live.refused(old, deck("The whole crop", 10, {"mk": mk}),
                        "text", True).endswith("(slide 1: an object's mk)")
    assert live.refused(
        old, deck("The whole crop", 10, {"color": "#f00"}), "text",
        True).endswith("(slide 1: an object's color)")
    zoom = deck("The whole crop", 10, focus={"fx": "zoom"})
    assert live.refused(old, zoom, "text", True).endswith(
        "(slide 1: an object's focus)")
    assert live.refused(old, zoom, "edit", False).startswith(
        "animations are locked")
    assert live.changes(old, zoom) == ["slide 1: words, animations"]
    # a mark that is not one any more is somebody's edit
    plain = deck("The crop", 4)
    del plain["slides"][0]["annots"][1]["mk"]
    assert live.refused(old, plain, "text", True)
    # and a comments link's page writes none of it
    assert live.refused(old, new, "comment", True)


def test_only_admins_manage_links_and_can_make_more_admins(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "edit"})
    room, owner = j["room"], j["token"]
    e = _in(url, room, j["invites"][0]["id"])
    assert call(f"{url}/rooms/{room}/invites", tok=e)[0] == 403
    assert call(f"{url}/rooms/{room}/invites", "POST", {"role": "admin"},
                tok=e)[0] == 403
    st, adm, _ = call(f"{url}/rooms/{room}/invites", "POST",
                      {"role": "admin", "mode": "link"}, tok=owner)
    assert st == 200 and adm["role"] == "admin"
    a = _in(url, room, adm["id"])
    links = call(f"{url}/rooms/{room}/invites", tok=a)[1]["invites"]
    assert {v["role"] for v in links} == {"edit", "admin"}
    assert all("pass" not in v for v in links)
    # an admin turns the edit link into comment-only: at once, no sign-out
    eid = j["invites"][0]["id"]
    assert call(f"{url}/rooms/{room}/invites/{eid}", "POST",
                {"role": "comment"}, tok=a)[0] == 200
    assert call(f"{url}/rooms/{room}/me", tok=e)[1]["role"] == "comment"
    assert _save(url, room, e, _deck(_sl("s1", _ob("a", "x"))))[0] == 403
    # ...and revokes it: only its holders are out
    assert call(f"{url}/rooms/{room}/invites/{eid}", "POST",
                {"revoke": True}, tok=a)[0] == 200
    assert call(f"{url}/rooms/{room}/deck", tok=e)[0] == 401
    assert call(f"{url}/rooms/{room}/deck", tok=a)[0] == 200


def test_the_log_says_who_changed_what(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "edit"})
    room, owner = j["room"], j["token"]
    _save(url, room, owner,
          _deck(_sl("s1", _ob("a", "hi")), _sl("s2")), name="Ann")
    _save(url, room, owner,
          _deck(_sl("s2"), _sl("s1", _ob("a", "hi", x=4))), name="Bo")
    log = call(f"{url}/rooms/{room}/log", tok=owner)[1]["log"]
    assert [(e["by"], e["what"]) for e in log] == [
        ("Ann", ["slide 1: words", "added slide 2"]),
        ("Bo", ["slide 2: layout or style", "reordered slides"])]


def test_chat_is_kept_and_sent_to_everyone(srv):
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment"})
    room = j["room"]
    c = _in(url, room, j["invites"][0]["id"])
    assert call(f"{url}/rooms/{room}/chat", "POST", {"text": " "},
                tok=c)[0] == 400
    call(f"{url}/rooms/{room}/chat", "POST",
         {"text": "hello", "name": "Bo"}, tok=c)
    got = call(f"{url}/rooms/{room}/chat", tok=j["token"])[1]["chat"]
    assert [(x["by"], x["text"], x["role"]) for x in got] == \
        [("Bo", "hello", "comment")]
    assert call(f"{url}/rooms/{room}/chat", tok="x.y")[0] == 401


def test_copies_can_be_turned_off_by_an_admin(srv):
    url, store, _ = srv
    st, j, _ = call(url + "/rooms", "POST",
                    {"name": "t", "deck": DECK, "copies": False,
                     "invites": [{"role": "edit"}]}, key=store.host_key)
    room = j["room"]
    e = _in(url, room, j["invites"][0]["id"])
    assert call(f"{url}/rooms/{room}/me", tok=e)[1]["copies"] is False
    assert call(f"{url}/rooms/{room}/settings", "POST", {"copies": True},
                tok=e)[0] == 403
    call(f"{url}/rooms/{room}/settings", "POST", {"copies": True},
         tok=j["token"])
    assert call(f"{url}/rooms/{room}/me", tok=e)[1]["copies"] is True


def test_a_room_from_before_links_still_opens(srv):
    """A room saved before links had one way in at the top level."""
    url, store, _ = srv
    j = make(url, store, {"mode": "link"})
    room = j["room"]
    meta = store.rooms[room]
    meta.pop("invites")
    meta.update({"mode": "link", "pass": "", "emails": [], "gen": 1})
    tok = call(f"{url}/rooms/{room}/join", "POST", {})[1]["token"]
    assert call(f"{url}/rooms/{room}/me", tok=tok)[1]["role"] == "edit"


def test_two_people_commenting_at_once_both_keep_their_comments():
    """A slide's comments merge by id; a comment both answered keeps every
    reply, in time order."""
    c1 = {"id": "c1", "text": "units?", "by": "Ann", "t": 1}
    base = {"slides": [{"sid": "1", "comments": [c1]}]}
    mine = {"slides": [{"sid": "1", "comments": [
        dict(c1, re=[{"text": "done", "by": "Bo", "t": 3}]),
        {"id": "c2", "text": "cut this", "by": "Bo", "t": 4}]}]}
    theirs = {"slides": [{"sid": "1", "comments": [
        dict(c1, done=1, re=[{"text": "agree", "by": "Cy", "t": 2}]),
        {"id": "c3", "text": "nice", "by": "Cy", "t": 5}]}]}
    got = _merge(base, mine, theirs)["slides"][0]["comments"]
    assert [c["id"] for c in got] == ["c1", "c2", "c3"]
    assert got[0]["done"] == 1
    assert [r["text"] for r in got[0]["re"]] == ["agree", "done"]


def test_a_comment_says_who_wrote_it():
    js = (ASSETS / "js" / "deck" / "63-comments.js").read_text(
        encoding="utf-8")
    assert "if(cmtBy()) c.by=cmtBy();" in js
    assert "if(cmtBy()) rep.by=cmtBy();" in js
    assert "cmtWho(c,cmtWhen(c.t))" in js


def test_an_empty_field_is_the_same_as_none():
    """The editor fills in `styles: {}` where the saved copy had none, and
    a comment-only guest's comment must not be refused for it."""
    old = {"slides": [{"sid": "1", "annots": []}]}
    new = {"styles": {}, "slides": [{"sid": "1", "annots": [], "lay": "",
                                     "comments": [{"id": "c"}]}]}
    assert live.refused(old, new, "comment", True) == ""


def test_the_host_key_lists_opens_and_removes_its_presentations(srv):
    """The Servers page's view of a server: what is shared on it, each one
    opened as its owner, and one taken off, all by the host key and nothing
    else."""
    url, store, _ = srv
    assert call(url + "/rooms", key="wrong")[0] == 403
    assert call(url + "/rooms")[0] == 403
    st, j, _ = call(url + "/rooms", key=store.host_key)
    assert st == 200 and j["rooms"] == []  # also api and disk
    a = make(url, store, {"mode": "link"})["room"]
    b = make(url, store, {"mode": "passcode", "passcode": "abcd"})["room"]
    st, j, _ = call(url + "/rooms", key=store.host_key)
    rows = {r["room"]: r for r in j["rooms"]}
    assert set(rows) == {a, b}
    assert rows[a]["name"] == "talk" and rows[a]["here"] == 0
    assert rows[a]["links"] == 1
    # opening it as the host: the deck, and an owner's token that works
    assert call(f"{url}/rooms/{a}/host", "POST", {}, key="wrong")[0] == 403
    st, o, _ = call(f"{url}/rooms/{a}/host", "POST", {}, key=store.host_key)
    assert st == 200 and o["deck"] == DECK and o["rev"] == 1
    st, me, _ = call(f"{url}/rooms/{a}/me", tok=o["token"])
    assert st == 200 and me["owner"] and me["role"] == "admin"
    # taking one off: its files go, its links stop working
    assert call(f"{url}/rooms/{a}/remove", "POST", {}, key="x")[0] == 403
    st, _j, _ = call(f"{url}/rooms/{a}/remove", "POST", {},
                     key=store.host_key)
    assert st == 200
    assert not list((store.data / "rooms").glob(f"{a}.*"))
    assert call(f"{url}/rooms/{a}/info")[0] == 404
    assert call(f"{url}/rooms/{a}/deck", tok=o["token"])[0] == 404
    st, j, _ = call(url + "/rooms", key=store.host_key)
    assert [r["room"] for r in j["rooms"]] == [b]
    assert call(f"{url}/rooms/{a}/remove", "POST", {},
                key=store.host_key)[0] == 404


def test_the_local_app_says_whether_its_server_runs_and_stops_it(
        monkeypatch, tmp_path):
    """File > Start / Stop live server, and the Servers page's status line,
    read /api/livestatus and /api/livestop."""
    real_start = live.start_live_server

    def fake_start(**kw):
        return real_start(host=kw["host"], port=0, data=tmp_path,
                          serve_app=False, quiet=True)
    monkeypatch.setattr(live, "start_live_server", fake_start)
    monkeypatch.setattr(live, "_LOCAL", {})
    assert live.local_status()["running"] is False
    on = live.local_live(False)
    assert on["running"] and on["network"] is False and on["key"]
    assert live.local_status() == on
    assert call(on["srv"] + live.API + "/hello")[0] == 200
    off = live.local_stop()
    assert off["running"] is False and "key" not in off
    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(on["srv"] + live.API + "/hello", timeout=3)
    # started again: the same data folder, so the same host key
    again = live.local_live(False)
    try:
        assert again["key"] == on["key"]
    finally:
        live.local_stop()


def test_the_servers_page_has_its_doors_and_live_share_picks_from_it():
    """File starts and stops the server (both Files). A Servers tab beside
    Home (and its side-list twin) shows only while a server runs or is
    connected, or is pinned. The page is reachable from Home and has an
    address, and Live share chooses a server by name instead of asking for
    an address and a host key."""
    page, deck, app = (assets.page_template(), assets.deck_html(),
                       assets.app_js())
    for door in ('id="ot-servers"', 'id="pr-servers"', 'id="server-page"',
                 'id="welcome-servers"', 'id="sv-pin"'):
        assert door in page, door
    # the tab starts hidden: it is shown by state, not by the markup
    assert re.search(r'id="ot-servers"[^>]*\n?[^>]*hidden', page)
    for menu in (page, deck):
        assert 'class="dc-mi jv-sv-start"' in menu
        assert 'class="dc-mi jv-sv-page"' in menu
    assert "svBoot();" in app and "'#/servers'" in app
    assert "svPinned()||svRunning()" in app
    js = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
    body = js[js.index("function liveOpen(){"):js.index("var LIVE_LEVELS")]
    assert "label:'Host key'" not in body and "k:'srv'" not in body
    # no trailing "…" on a label
    assert "['connect','Connect an online server']" in body
    assert "APP.liveHostOpen=" in js
    from junoview import branding
    assert "server" in branding.icons_map()


# ---- What a link may do, held on the server -------------------------------

def _now_deck(url, room, tok):
    """The presentation the server holds, as a fresh dict."""
    return live._main_deck(json.loads(
        call(f"{url}/rooms/{room}/deck", tok=tok)[1]["deck"]))


def test_a_save_of_more_than_one_presentation_is_refused(srv):
    """The server checked the last presentation of a file and the editor
    read the first: a comment-only link sent [new, original], passed the
    check against the original, logged nothing, and every editor took the
    new one. One presentation per save, from anyone."""
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment"})
    room, owner = j["room"], j["token"]
    c = _in(url, room, j["invites"][0]["id"])
    orig = _now_deck(url, room, owner)
    planted = {"name": "talk", "slides": [_sl("s1", _ob("a", "planted"))]}
    for evil in (json.dumps({"presentations": [planted, orig]}),
                 json.dumps([planted, orig])):
        for tok in (c, owner):
            st, r, _ = _save(url, room, tok, evil)
            assert st == 400, r
            assert r["error"] == ("a live presentation is one presentation, "
                                  "and this file holds 2")
    assert _now_deck(url, room, owner) == orig
    assert call(f"{url}/rooms/{room}/log", tok=owner)[1]["log"] == []
    # ...and a room is not made of two either
    st, r, _ = call(url + "/rooms", "POST",
                    {"name": "x", "deck": json.dumps([planted, orig])},
                    key=store.host_key)
    assert st == 400
    # one presentation, in any of the file's shapes, still goes
    assert _save(url, room, owner, json.dumps(
        {"junoview": 1, "presentations": [orig]}))[0] == 200


def test_comment_and_words_links_keep_the_figures_clips_and_name(srv):
    """emb, media and name are carried rather than checked (each browser's
    cached snapshots differ), which let a comment-only or words-only link
    replace a figure's snapshot or a clip. The deck kept has the old ones,
    whatever was sent -- and the comment that came with them still lands."""
    url, store, _ = srv
    emb, media = {"r1": {"html": "<b>fig</b>"}}, {"m1": {"src": "data:a"}}
    st, j, _ = call(url + "/rooms", "POST",
                    {"name": "talk", "deck": _deck(_sl("s1", _ob("a")),
                                                   emb=emb, media=media),
                     "invites": [{"role": "comment"}, {"role": "text"}]},
                    key=store.host_key)
    room, owner = j["room"], j["token"]
    by = {v["role"]: v["id"] for v in j["invites"]}
    for role in ("comment", "text"):
        t = _in(url, room, by[role])
        sent = _now_deck(url, room, t)
        sent.update(name="renamed", emb={"r1": {"html": "<img onerror=x>"}},
                    media={"m1": {"src": "data:b"}, "m2": {"src": "data:c"}})
        s1 = sent["slides"][0]
        s1["comments"] = s1.get("comments", []) + [
            {"id": "c-" + role, "text": "fine", "t": 1}]
        st, r, _ = _save(url, room, t, json.dumps(sent))
        assert st == 200, r
        kept = _now_deck(url, room, owner)
        assert (kept["emb"], kept["media"], kept["name"]) == \
            (emb, media, "talk")
        assert kept["slides"][0]["comments"][-1]["id"] == "c-" + role
    # an edit link still changes them: the rule is the link's level
    sent = _now_deck(url, room, owner)
    sent["emb"] = {"r1": {"html": "<b>new fig</b>"}}
    assert _save(url, room, owner, json.dumps(sent))[0] == 200
    assert _now_deck(url, room, owner)["emb"] == sent["emb"]


def test_comment_links_add_answer_and_resolve_but_never_rewrite_others(srv):
    """`comments` was a free field for these links, so any of them could
    rewrite or delete anyone's comment. Adding a comment, replying and
    resolving or reopening are anyone's; a comment is changed or removed
    only by the sign-in that added it."""
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment"})
    room, owner, iid = j["room"], j["token"], j["invites"][0]["id"]

    def with_(*cms):
        return _deck(_sl("s1", _ob("a"), comments=list(cms)))
    ann = {"id": "c1", "text": "units?", "by": "Ann", "t": 1}
    assert _save(url, room, owner, with_(ann))[0] == 200
    bo, cy = _in(url, room, iid), _in(url, room, iid)
    st, r, _ = _save(url, room, bo, with_())
    assert st == 403 and r["error"] == ("you can only comment here (slide "
                                        "1: someone else's comment removed)")
    st, r, _ = _save(url, room, bo, with_(dict(ann, text="fixed")))
    assert st == 403 and r["error"].endswith("(slide 1: a comment's text)")
    answered = dict(ann, done=1, re=[{"text": "done", "by": "Bo", "t": 2}])
    bos = {"id": "c2", "text": "cut this", "by": "Bo", "t": 3}
    assert _save(url, room, bo, with_(answered, bos))[0] == 200
    # a reply, once there, is not another's to take away
    st, r, _ = _save(url, room, cy, with_(dict(ann, done=1), bos))
    assert st == 403
    assert r["error"].endswith("(slide 1: a reply changed or removed)")
    # Bo's own comment: Cy may not remove it, Bo may
    assert _save(url, room, cy, with_(answered))[0] == 403
    assert _save(url, room, bo, with_(answered))[0] == 200
    # reopening is anyone's -- a reply to a resolved comment reopens it
    reopened = {k: v for k, v in answered.items() if k != "done"}
    assert _save(url, room, cy, with_(reopened))[0] == 200
    # whoever shared it is an admin, and may remove any comment
    assert _save(url, room, owner, with_())[0] == 200


def test_a_place_in_who_is_here_belongs_to_its_sign_in(srv):
    """Every `me` goes out to everyone in "people", and `here` with
    leaving took any of them off the list. A place is the sign-in's that
    took it: no other link can remove it, move it, stream as it, or sign
    a chat line with it."""
    url, store, _ = srv
    j = _roomed(url, store, {"role": "comment"})
    room, iid = j["room"], j["invites"][0]["id"]
    ann, bo = _in(url, room, iid), _in(url, room, iid)
    here = f"{url}/rooms/{room}/here"
    assert call(here, "POST", {"me": "a1", "name": "Ann"}, tok=ann)[0] == 200
    assert call(here, "POST", {"me": "a1", "leaving": True},
                tok=bo)[0] == 403
    assert call(here, "POST", {"me": "a1", "name": "Bo", "slide": 3},
                tok=bo)[0] == 403
    assert store.people[room]["a1"]["name"] == "Ann"
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(f"{url}/rooms/{room}/events?t={bo}&me=a1",
                               timeout=10)
    assert e.value.code == 403
    line = call(f"{url}/rooms/{room}/chat", "POST",
                {"text": "hi", "name": "Ann", "me": "a1"},
                tok=bo)[1]["chat"][0]
    assert line["me"] == ""
    # the people list never carries what the place is tied to
    st, r, _ = call(here, "POST", {"me": "b1", "name": "Bo"}, tok=bo)
    assert all(set(p) == {"me", "name", "slide"} for p in r["people"])
    # Ann's own goodbye works -- by her sign-in renewed, too
    renewed = call(f"{url}/rooms/{room}/me", tok=ann)[1]["token"]
    assert call(here, "POST", {"me": "a1", "leaving": True},
                tok=renewed)[0] == 200
    assert "a1" not in store.people[room]


def test_only_a_wrong_code_counts_against_the_tries(srv):
    """Each code sent counted against the eight tries, so a mistyped code
    and a fresh one asked for took a person most of the way to ten
    minutes locked out. Sends have a limit of their own; only a wrong
    code is a wrong try."""
    url, store, sent = srv
    room = make(url, store, {"mode": "emails",
                             "emails": "ann@uni.ac.uk"})["room"]
    join, verify = f"{url}/rooms/{room}/join", f"{url}/rooms/{room}/verify"
    ann = {"email": "ann@uni.ac.uk"}
    for _ in range(live.SENDS):
        assert call(join, "POST", ann)[0] == 200
    st, r, _ = call(join, "POST", ann)
    assert st == 429 and r["error"].startswith("too many codes")
    code = sent[-1][1]
    wrong = dict(ann, code="000000" if code != "000000" else "111111")
    for _ in range(4):
        assert call(verify, "POST", wrong)[0] == 403
    # five codes sent and four wrong: the right one still opens it
    st, j, _ = call(verify, "POST", dict(ann, code=code))
    assert st == 200 and j["token"]
    # ...and wrong codes still run into the limit
    for _ in range(live.TRIES - 4):
        assert call(verify, "POST", wrong)[0] == 403
    assert call(verify, "POST", wrong)[0] == 429


def _claims(tok):
    return json.loads(live._unb64(tok.split(".")[0]))


def test_a_sign_in_in_use_is_renewed(srv, monkeypatch):
    """A token lapses TOKEN_DAYS after it was made, in use or not, the
    owner's included. Every connect asks /me, which renews it; only one
    not used for TOKEN_DAYS lapses."""
    import types
    url, store, _ = srv
    clock = [1_800_000_000.0]
    monkeypatch.setattr(live, "time",
                        types.SimpleNamespace(time=lambda: clock[0]))
    j = make(url, store, {"mode": "link"})
    room, owner = j["room"], j["token"]
    guest = call(f"{url}/rooms/{room}/join", "POST", {})[1]["token"]
    clock[0] += (live.TOKEN_DAYS - 1) * 86400
    st, m, _ = call(f"{url}/rooms/{room}/me", tok=guest)
    assert st == 200 and m["token"] != guest
    st, o, _ = call(f"{url}/rooms/{room}/me", tok=owner)
    assert st == 200 and o["owner"]
    # the same sign-in, later: what ties its place in the list holds
    for old, new in ((guest, m["token"]), (owner, o["token"])):
        a, b = _claims(old), _claims(new)
        assert b["e"] - a["e"] == (live.TOKEN_DAYS - 1) * 86400
        assert {k: v for k, v in a.items() if k != "e"} == \
            {k: v for k, v in b.items() if k != "e"}
    clock[0] += 2 * 86400            # past the first tokens' expiry
    for old, new in ((guest, m["token"]), (owner, o["token"])):
        assert call(f"{url}/rooms/{room}/deck", tok=old)[0] == 401
        assert call(f"{url}/rooms/{room}/deck", tok=new)[0] == 200
    # a sign-in its link has signed out is not renewed
    call(f"{url}/rooms/{room}/access", "POST",
         {"mode": "passcode", "passcode": "lilac"}, tok=o["token"])
    assert call(f"{url}/rooms/{room}/me", tok=m["token"])[0] == 401


# ---- ...and in the editor (66-live.js), run where a function lifts -------

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")


def _js(code):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine on this machine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_editor_reads_the_presentation_the_server_checks():
    """liveOneOf against live._main_deck, on every shape a deck's text
    takes -- including a room stored before the one-presentation rule."""
    saving = (ASSETS / "js" / "deck" / "60-saving-and-export.js") \
        .read_text(encoding="utf-8")
    a = {"name": "a", "slides": [{"sid": "1"}]}
    b = {"name": "b", "slides": [{"sid": "2"}]}
    texts = [json.dumps({"junoview": 1, "presentations": [a]}),
             json.dumps({"presentations": [b, a]}),
             json.dumps([a, b]),
             json.dumps(a),
             json.dumps({"presentations": []}),
             json.dumps({"presentations": [a, 7]})]
    # parseDeckText hands what it parsed through deckUnpack
    got = _js(lift_fn(saving, "deckUnpack") + lift_fn(saving, "parseDeckText")
              + lift_fn(LIVE_JS, "liveOneOf")
              + f"\nconsole.log(JSON.stringify({json.dumps(texts)}"
              ".map(liveOneOf)));\n")
    want = [live._main_deck(json.loads(t)) or None for t in texts]
    assert got == want == [a, a, b, a, None, a]
    # and what a link brings in is that one presentation, never the rest
    body = lift_fn(LIVE_JS, "liveImport")
    assert "presentations:[one]" in body
    assert LIVE_JS.count("liveImport(d.deck)") == 1          # liveJoin
    assert LIVE_JS.count("liveImport(j.deck)") == 1          # host open
    assert "importDeckText(d.deck" not in LIVE_JS
    assert "importDeckText(j.deck" not in LIVE_JS


def test_copies_off_is_one_guard_every_copy_asks():
    """CSS hid File's rows and nothing else: Ctrl+P printed, the command
    search pressed the hidden rows, and Duplicate in the side pane made a
    copy that outlived the link. One guard, run here; every door asks it
    (the doors need the whole editor, so they are read, not run)."""
    got = _js(
        "var LIVE=null,pres={name:'talk'},STORE={},toasts=[];\n"
        "function liveStore(k){return STORE[k]||null;}\n"
        "function toast(m){toasts.push(m);}\n"
        + lift_fn(LIVE_JS, "liveCopiesOff") + "\n"
        + lift_fn(LIVE_JS, "liveNoCopy") + "\nvar out=[];\n"
        "LIVE={name:'talk',copies:false,role:'edit'};out.push(liveNoCopy());\n"
        "LIVE.role='admin';out.push(liveNoCopy());\n"
        "LIVE.role='comment';LIVE.copies=true;out.push(liveNoCopy());\n"
        "LIVE.copies=false;out.push(liveNoCopy('other'));\n"
        "STORE['deck:other']={copies:false,role:'text'};\n"
        "out.push(liveNoCopy('other'));\n"
        "STORE['deck:mine']={copies:false,owner:true,role:'admin'};\n"
        "out.push(liveNoCopy('mine'));\n"
        "LIVE=null;STORE['deck:talk']={copies:false,role:'comment'};\n"
        "out.push(liveNoCopy());\n"
        "console.log(JSON.stringify({out:out,toasts:toasts}));\n")
    # comment/edit guests are stopped, admins and the owner are not; the
    # stored sign-in answers before the connection has (a reload)
    assert got["out"] == [True, False, False, False, True, False, True]
    assert got["toasts"] == ["Copies are off for this presentation",
                             "Copies are off for “other”",
                             "Copies are off for this presentation"]
    deck = assets.deck_js()
    # (typeof: other tests lift some of these and run them alone)
    guard = "if(typeof liveNoCopy==='function'&&liveNoCopy("
    for fn in ("printDeck", "exportDeckHtml", "exportDeckPptx",
               "openReview", "partsUnlinkedCopy", "cpsToCollection"):
        assert guard + ")) return" in lift_fn(deck, fn), fn
    assert guard + "nm)) return '';" in lift_fn(deck, "duplicatePresentation")
    assert "return liveNoCopy(m.deck);" in lift_fn(deck, "binderDownload")
    dl = deck[deck.index("menuAction('#mi-dl',function(){"):]
    assert -1 < dl.index(guard + ")) return;") < dl.index("new Blob(")
    # the command search skips a row a stylesheet hides, by its own
    # display -- not its box, which a closed File menu's rows lack too
    # (getComputedStyle needs a page: read, not run)
    cmd = lift_fn(deck, "cmdLive")
    assert "getComputedStyle(b).display!=='none'" in cmd
    assert "getClientRects" not in cmd


def test_a_wrong_emailed_code_asks_again():
    """One mistyped digit ended the whole sign-in. A wrong code asks again,
    with what was typed kept to correct, or sends a new one; anything but
    a wrong code (too many tries) still ends it, with the reason."""
    stubs = (
        "var asked=[],calls=[];\n"
        "function askText(o,cb){asked.push({title:o.title,value:o.value,"
        "ok:o.ok,alt:o.alt,what:o.what});var a=ANSWERS.shift();"
        "cb(a[0],a[1]);}\n"
        "function liveApi(srv,method,path,body){calls.push(path+' '"
        "+(body.code||''));\n"
        "  if(/verify$/.test(path)) return body.code==='123456'"
        "?Promise.resolve({token:'T'}):Promise.reject(Object.assign("
        "new Error('no'),{status:CODE_STATUS}));\n"
        "  return Promise.resolve({sent:true});}\n"
        + lift_fn(LIVE_JS, "liveCode") + "\n")

    def run(answers, status=403):
        return _js(
            f"var ANSWERS={json.dumps(answers)},CODE_STATUS={status};\n"
            + stubs + "liveCode('S','/rooms/R','i1','ann@x.org','first','')"
            ".then(function(j){console.log(JSON.stringify({j:j,asked:asked,"
            "calls:calls}));},function(e){console.log(JSON.stringify("
            "{failed:e.status,asked:asked,calls:calls}));});\n")
    got = run([["111111", ""], [None, "alt"], ["123456", ""]])
    assert got["j"] == {"token": "T"}
    assert [a["title"] for a in got["asked"]] == [
        "Check your email", "That code is not right", "Check your email"]
    assert got["asked"][1]["value"] == "111111"     # kept, to correct
    assert got["asked"][1]["ok"] == "Try again"
    assert all(a["alt"] == "Send a new code" for a in got["asked"])
    assert "A new code is on its way to ann@x.org" in got["asked"][2]["what"]
    assert got["calls"] == ["/rooms/R/verify 111111", "/rooms/R/join ",
                            "/rooms/R/verify 123456"]
    cancelled = run([[None, ""]])
    assert cancelled["j"] is None and cancelled["calls"] == []
    assert run([["1", ""]], status=429)["failed"] == 429
    # the join flow goes through it
    assert "return liveCode(srv,r,iid,v.em,'first','');" in LIVE_JS


def test_the_share_dialogs_ask_only_what_the_way_in_needs():
    """Passcode and Email addresses showed whatever the way in, and the
    passcode was typed in clear. A form row may carry `when`, asked
    again on every change; a password row shows dots. (askRowsBuild
    builds DOM, so this reads it; liveWhen runs.)"""
    deck = assets.deck_js()
    build = lift_fn(deck, "askRowsBuild")
    assert "el.type=(t==='number'||t==='password')?t:'text';" in build
    # a row also keeps its note's own words, `say`, to come back to after
    # what was said of a wrong answer
    assert ("var row={r:r,el:el,lab:lab,cell:cell,note:n,say:r.note||''};\n"
            "      askRows.push(row);") in build
    assert "x.el.addEventListener('change',askRowsWhen);" in build
    when = lift_fn(deck, "askRowsWhen")
    assert "var off=!x.r.when(v);" in when
    assert "x.lab.hidden=off;x.cell.hidden=off;" in when
    # the cell is a flex box: [hidden] alone would not hide it
    assert ".ask-rows>[hidden]{display:none;}" in assets.deck_css()
    got = _js(lift_fn(LIVE_JS, "liveWhen") + "\nvar p=liveWhen('passcode');"
              "console.log(JSON.stringify([p({mode:'passcode'}),"
              "p({mode:'link'})]));\n")
    assert got == [True, False]
    for fn in ("liveOpen", "liveWayIn", "liveNewLink"):
        body = lift_fn(LIVE_JS, fn)
        assert "type:'password'" in body and "when:liveWhen('passcode')" \
            in body, fn
        assert "when:liveWhen('emails')" in body, fn
    assert "type:'password',autocomplete:'current-password'" in lift_fn(
        LIVE_JS, "liveJoin")


def test_an_admin_is_asked_before_changing_their_own_link():
    """An admin guest who changed how their own link is opened, or removed
    it, signed themselves out with "Whoever shared it changed who can
    open it". The link is marked, the change asked first, and the
    sign-out says who did it."""
    links = lift_fn(LIVE_JS, "liveLinksDraw")
    assert "var mine=!L.owner&&!!L.invite&&inv.id===L.invite;" in links
    assert "liveEl('span','live-mine','Your link')" in links
    assert "title:'Remove your own link?'" in links
    assert "mine?'remove':''" in links
    way = lift_fn(LIVE_JS, "liveWayIn")
    assert "ok:mine?'Save and sign out':'Save'" in way
    assert "mine?'way':''" in way
    assert "if(byMe) L.selfOut=byMe;" in lift_fn(LIVE_JS, "liveInviteSet")
    assert "You removed your link" in LIVE_JS
    assert "You changed who can open your link" in LIVE_JS
    assert "Whoever shared it changed" not in LIVE_JS


def test_a_second_live_presentation_says_the_first_stopped():
    """liveConnect stopped the live presentation before it without a
    word; now it says so, and a link's toast carries it along."""
    con = lift_fn(LIVE_JS, "liveConnect")
    assert "var gone=LIVE&&LIVE.name!==pres.name?LIVE.name:'';" in con
    assert "if(gone) toast(liveGoneWords(gone),8000);" in con
    got = _js(lift_fn(LIVE_JS, "liveGoneWords")
              + "\nconsole.log(JSON.stringify(liveGoneWords('A')));\n")
    assert got == "Stopped live sharing of “A”. One live presentation at " \
        "a time"
    assert "toast((gone?liveGoneWords(gone)+'. ':'')+can,8000);" in \
        lift_fn(LIVE_JS, "liveJoin")


def test_the_editor_keeps_the_renewed_sign_in_and_owners_are_pointed_home():
    """The server renews a sign-in on /me; the editor keeps the new token
    (the stream reopens with it), and an owner whose sign-in stopped
    working is sent to Live servers, which opens it as its owner, since an
    owner has no link to open again."""
    who = lift_fn(LIVE_JS, "liveWhoAmI")
    assert "if(m.token) L.token=m.token;" in who and "liveRecKeep(L);" in who
    con = lift_fn(LIVE_JS, "liveConnect")
    assert "'/events?t='+encodeURIComponent(LIVE.token)" in con
    got = _js(
        "var toasts=[],APP={serversShow:function(){}};\n"
        "function toast(m){toasts.push(['toast',m]);}\n"
        "function toastActs(m,a){toasts.push(['acts',m,a[0][0]]);}\n"
        + lift_fn(LIVE_JS, "liveLost")
        + "\nliveLost('Talk',401,true);liveLost('Talk',401,false);"
        "liveLost('Talk',404,true);console.log(JSON.stringify(toasts));\n")
    assert got[0][0] == "acts" and got[0][2] == "Live servers"
    assert got[0][1].endswith("Open the presentation again from Live servers")
    assert got[1] == ["toast", "Live share of “Talk” stopped: the live "
                      "server no longer accepts this browser’s sign-in. "
                      "Open the link again"]
    assert got[2] == ["toast", "“Talk” is no longer on its live server"]


def test_the_service_worker_never_answers_for_the_live_server():
    """A live server serves the app from its own address by default, so its
    API is same-origin. The web build's service worker must not cache its
    answers like a stylesheet and serve them first, or the links, the deck
    and the sign-in come back one save behind. Its requests pass straight
    through."""
    from junoview import web
    sw = web.service_worker("v2", ["app.0123456789abcdef.js"], [])
    got = _js(
        "const vm=require('vm');const on={};const SW=" + json.dumps(sw) + ";\n"
        "const O='https://slides.example.org';\n"
        "const self={location:{origin:O,href:O+'/sw.js'},addEventListener:"
        "(t,f)=>{on[t]=f;},skipWaiting:()=>Promise.resolve(),clients:{"
        "claim:()=>Promise.resolve()}};\n"
        "const store={match:()=>Promise.resolve(undefined),"
        "put:()=>Promise.resolve()};\n"
        "const caches={open:()=>Promise.resolve(store),"
        "keys:()=>Promise.resolve([]),delete:()=>Promise.resolve(true)};\n"
        "vm.runInNewContext(SW,{self,caches,URL,fetch:()=>Promise.resolve("
        "{ok:true,clone(){return this;}}),Request:function(){},"
        "Response:{error:()=>null}});\n"
        "function answered(u){let r=false;on.fetch({request:{url:O+u,"
        "method:'GET',mode:'cors'},respondWith:()=>{r=true;},"
        "waitUntil:()=>{}});return r;}\n"
        "console.log(JSON.stringify(['/live/api/rooms/x/deck',"
        "'/live/api/rooms/x/me','/live/api/hello','/app.0123456789abcdef.js',"
        "'/index.html'].map(answered)));\n")
    assert got == [False, False, False, True, True]


def test_the_live_share_words():
    """The live share words follow the copy rules: one short line, the rest
    behind the "?"; a guest told what their level allows; no trailing
    "…"."""
    what = lift_var(LIVE_JS, "LIVE_WHAT")
    assert "someone in your group runs" not in what
    assert len(what.split("=", 1)[1].split()) <= 12
    assert "live server" in lift_var(LIVE_JS, "LIVE_HELP")
    join = lift_fn(LIVE_JS, "liveJoin")
    assert "comment:'Open live. You can comment here'" in join
    assert "text:'Open live. You can edit the words here'" in join
    for label in ("Connect an online server…", "How they get in…",
                  "New link…", "live…'"):
        assert label not in LIVE_JS, label


def test_sharing_for_this_computer_leaves_the_network_open(monkeypatch):
    """One more presentation shared "only you" keeps the server people on
    the network are using; the Servers page's own switch still closes it,
    and a start that fails leaves no server listed as running."""
    made = []

    class Run:
        def __init__(self, host):
            self.host, self.stopped = host, False
            made.append(self)

        def stop(self):
            self.stopped = True

    def start(host, **_kw):
        if host == "127.0.0.1" and len(made) > 1:
            raise OSError("no")
        return Run(host)

    monkeypatch.setattr(live, "start_live_server", start)
    monkeypatch.setattr(live, "local_status", lambda: {})
    monkeypatch.setattr(live, "_LOCAL", {})
    live.local_live(True)
    live.local_live(False, keep=True)
    assert len(made) == 1 and not made[0].stopped
    made.append(made[0])
    with pytest.raises(OSError):
        live.local_live(False)
    assert made[0].stopped and live._LOCAL == {}


def test_stopping_the_server_ends_the_open_streams(tmp_path):
    run = live.start_live_server(host="127.0.0.1", port=0, data=tmp_path,
                                 serve_app=False, quiet=True)
    base = f"http://127.0.0.1:{run.srv.server_address[1]}{live.API}"
    _code, room, _h = call(base + "/rooms", "POST", {
        "name": "t", "deck": json.dumps({"slides": []})},
        key=run.store.host_key)
    with urllib.request.urlopen(
            f"{base}/rooms/{room['room']}/events?t={room['token']}",
            timeout=10) as stream:
        assert stream.readline().startswith(b"retry")
        run.stop()
        while stream.readline():    # to its end, or this times out
            pass
