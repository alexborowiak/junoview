"""A live presentation's pictures go up once and come down once.

The server keeps each long data: URL as a file of the room's, named by
the SHA-256 of its text, and stores `jvasset:<hash>` in its place. The
editor names them the same way (66-live.js liveLean, its own SHA-256),
sends only the ones the server asks for, and fills them back in when a
presentation comes down (liveFat).
"""

from __future__ import annotations

import base64
import hashlib
import json
import threading
import urllib.request

import pytest

from helpers_js import ASSETS, lift_fn, lift_var
from junoview.server import live
from test_live_server import _js, call

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")


@pytest.fixture
def srv(tmp_path):
    store = live.LiveStore(tmp_path, mailer=lambda *a: None)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 22)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}{live.API}", store, []
    s.shutdown()
    s.server_close()


def _pic(seed: int, n: int = 6000) -> str:
    raw = bytes((seed * 7 + i) % 256 for i in range(n))
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def _hash(s: str) -> str:
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def _deck(*pics: str, small: str = "data:image/png;base64,AAAA") -> str:
    return json.dumps({"junoview": 1, "presentations": [{
        "name": "talk", "slides": [{"sid": "a", "annots": [
            {"oid": f"o{i}", "k": "img", "src": p}
            for i, p in enumerate(pics)] + [
            {"oid": "tiny", "k": "img", "src": small}]}]}]})


def _room(url, store, deck, role="edit"):
    st, j, _ = call(url + "/rooms", "POST",
                    {"name": "talk", "deck": deck,
                     "invites": [{"role": role, "mode": "link"}]},
                    key=store.host_key)
    assert st == 200, j
    return j


def _raw(url, tok):
    req = urllib.request.Request(url, headers={"Authorization":
                                               "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("ascii"), dict(r.headers)


def test_a_room_keeps_each_picture_once_and_names_it(srv):
    url, store, _ = srv
    p1, p2 = _pic(1), _pic(2)
    j = _room(url, store, _deck(p1, p2, p1))
    room, tok = j["room"], j["token"]
    st, d, _ = call(f"{url}/rooms/{room}/deck", tok=tok)
    assert st == 200
    # the deck that comes down names them, and keeps the short one
    assert "data:image/png;base64,AAAA" in d["deck"]
    assert p1 not in d["deck"] and p2 not in d["deck"]
    assert d["deck"].count("jvasset:" + _hash(p1)) == 2
    assert "jvasset:" + _hash(p2) in d["deck"]
    files = sorted(x.name for x in (store.data / "rooms"
                                    / f"{room}.assets").iterdir())
    assert files == sorted([_hash(p1), _hash(p2)])
    # each comes down by its name, for this browser to keep for good
    body, head = _raw(f"{url}/rooms/{room}/assets/{_hash(p1)}", tok)
    assert body == p1
    assert "immutable" in head["Cache-Control"]
    assert "private" in head["Cache-Control"]
    # ...but only with a sign-in
    st, _, _ = call(f"{url}/rooms/{room}/assets/{_hash(p1)}")
    assert st == 401
    st, _, _ = call(f"{url}/rooms/{room}/assets/{'0' * 64}", tok=tok)
    assert st == 404


def test_a_save_names_its_pictures_and_sends_only_the_missing(srv):
    url, store, _ = srv
    p1, p2 = _pic(1), _pic(2)
    j = _room(url, store, _deck(p1))
    room, tok = j["room"], j["token"]
    # a save naming a picture the room has, and one it has not
    lean = _deck(p1, p2).replace(p1, "jvasset:" + _hash(p1)) \
        .replace(p2, "jvasset:" + _hash(p2))
    st, e, _ = call(f"{url}/rooms/{room}/deck", "PUT",
                    {"deck": lean, "base": 1}, tok=tok)
    assert st == 428 and e["missing"] == [_hash(p2)]
    # a picture sent under someone else's name is refused
    st, _, _ = call(f"{url}/rooms/{room}/assets/{_hash(p1)}", "PUT",
                    {"data": p2}, tok=tok)
    assert st == 400
    st, _, _ = call(f"{url}/rooms/{room}/assets/{_hash(p2)}", "PUT",
                    {"data": "<script>"}, tok=tok)
    assert st == 400
    st, _, _ = call(f"{url}/rooms/{room}/assets/{_hash(p2)}", "PUT",
                    {"data": p2}, tok=tok)
    assert st == 200
    st, j2, _ = call(f"{url}/rooms/{room}/deck", "PUT",
                     {"deck": lean, "base": 1}, tok=tok)
    assert st == 200 and j2["rev"] == 2


def test_only_a_link_that_adds_pictures_may_send_one(srv):
    url, store, _ = srv
    p1, p2 = _pic(1), _pic(2)
    j = _room(url, store, _deck(p1), role="comment")
    room = j["room"]
    iid = call(f"{url}/rooms/{room}/invites", tok=j["token"])[1][
        "invites"][0]["id"]
    st, g, _ = call(f"{url}/rooms/{room}/join", "POST", {"i": iid})
    assert st == 200
    st, _, _ = call(f"{url}/rooms/{room}/assets/{_hash(p2)}", "PUT",
                    {"data": p2}, tok=g["token"])
    assert st == 403
    # and a whole save from it with a new picture writes no file
    st, _, _ = call(f"{url}/rooms/{room}/deck", "PUT",
                    {"deck": _deck(p2), "base": 1}, tok=g["token"])
    assert st == 403
    assert not (store.data / "rooms" / f"{room}.assets" / _hash(p2)).exists()


def test_an_older_editor_sending_the_pictures_whole_still_saves(srv):
    """A comment-only guest on an older editor sends the deck whole, its
    pictures inside: they compare as the same pictures the room names."""
    url, store, _ = srv
    p1 = _pic(1)
    j = _room(url, store, _deck(p1), role="comment")
    room = j["room"]
    iid = call(f"{url}/rooms/{room}/invites", tok=j["token"])[1][
        "invites"][0]["id"]
    g = call(f"{url}/rooms/{room}/join", "POST", {"i": iid})[1]
    d = json.loads(_deck(p1))
    d["presentations"][0]["slides"][0]["comments"] = [
        {"id": "c1", "text": "nice", "t": 1}]
    st, j2, _ = call(f"{url}/rooms/{room}/deck", "PUT",
                     {"deck": json.dumps(d), "base": 1}, tok=g["token"])
    assert st == 200, j2


def test_a_room_stored_whole_is_made_lean_when_read(srv):
    url, store, _ = srv
    p1 = _pic(3)
    j = _room(url, store, json.dumps({"name": "t", "slides": []}))
    room, tok = j["room"], j["token"]
    # as an older room holds it
    (store.data / "rooms" / f"{room}.deck.json").write_text(
        _deck(p1), encoding="utf-8")
    st, d, _ = call(f"{url}/rooms/{room}/deck", tok=tok)
    assert "jvasset:" + _hash(p1) in d["deck"] and p1 not in d["deck"]
    assert p1 not in (store.data / "rooms" / f"{room}.deck.json") \
        .read_text(encoding="utf-8")


def test_removing_a_room_removes_its_pictures(srv):
    url, store, _ = srv
    j = _room(url, store, _deck(_pic(1)))
    room = j["room"]
    assert (store.data / "rooms" / f"{room}.assets").exists()
    st, _, _ = call(f"{url}/rooms/{room}/remove", "POST", {},
                    key=store.host_key)
    assert st == 200
    assert not (store.data / "rooms" / f"{room}.assets").exists()


def test_the_editor_names_a_picture_as_the_server_does():
    texts = ["", "abc", "a" * 55, "a" * 56, "a" * 64, "a" * 119,
             "héllo wörld ✓", _pic(5, 9000)]
    got = _js(lift_var(LIVE_JS, "LIVE_SHA_K") + lift_fn(LIVE_JS, "liveSha256")
              + f"\nconsole.log(JSON.stringify({json.dumps(texts)}"
              ".map(liveSha256)));\n")
    assert got == [hashlib.sha256(t.encode("utf-8")).hexdigest()
                   for t in texts]
    # ...and a whole deck's text the same way, short pictures left be
    deck = _deck(_pic(1), _pic(2), _pic(1))
    lean = _js(lift_var(LIVE_JS, "LIVE_SHA_K") + lift_fn(LIVE_JS, "liveSha256")
               + lift_var(LIVE_JS, "LIVE_DATA_RE")
               + "var liveBlobs={},liveHashes=new Map();"
               + lift_fn(LIVE_JS, "liveLean")
               + f"\nconsole.log(JSON.stringify(liveLean({json.dumps(deck)})"
               "));\n")
    assert lean == live._DATA_URL.sub(
        lambda m: "jvasset:" + _hash(m.group(0)), deck)
    assert "data:image/png;base64,AAAA" in lean


def test_every_way_a_presentation_comes_down_fills_its_pictures_in():
    # the four doors that read a room's deck all go through liveFat
    assert "'/deck',null" not in LIVE_JS.replace(
        lift_fn(LIVE_JS, "liveDeckGet"), "")
    for door in ("livePull", "liveArriving"):
        assert "liveDeckGet(" in lift_fn(LIVE_JS, door)
    assert "liveDeckGet(srv,room,j.token)" in LIVE_JS        # liveJoin
    assert "liveFat(srv,room,j.token,j.deck)" in LIVE_JS     # host open
    # and a whole save goes up lean, asking again after a 428, as do
    # changes
    for door, lean in (("livePushWhole", "deck:liveLean(txt)"),
                       ("livePush", "liveLean(JSON.stringify(ops))")):
        push = lift_fn(LIVE_JS, door)
        assert lean in push and "e.status===428" in push
        assert "liveAssetsUp(L," in push
