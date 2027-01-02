"""A live save is a few small changes, not the whole presentation.

The editor works out what changed since the server's copy (66-live.js
liveOps) and sends that; the server applies it (live.py apply_ops),
checks and logs it as it does a whole save, and sends it on as applied;
each browser applies it in version order (liveApply). These tests run
the editor's own functions and the server's on the same decks, and
drive the server over HTTP.
"""

from __future__ import annotations

import json
import queue
import threading

import pytest

from helpers_js import ASSETS, lift_fn, lift_var
from junoview.server import live
from test_live_server import _js, call

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
HARNESS = ("function deep(o){return o===undefined?undefined:"
           "JSON.parse(JSON.stringify(o));}"
           + lift_var(LIVE_JS, "LIVE_OPS_WORDS")
           + "".join(lift_fn(LIVE_JS, n) for n in (
               "liveAlike", "liveSpan", "liveSplice", "liveOps", "liveIdx",
               "liveReorder", "liveSetF", "liveCmt", "liveApply")))


@pytest.fixture
def srv(tmp_path):
    store = live.LiveStore(tmp_path, mailer=lambda *a: None)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 22)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}{live.API}", store
    s.shutdown()
    s.server_close()


def _ob(oid, text="", **kw):
    return dict({"oid": oid, "k": "text", "text": text}, **kw)


def _sl(sid, *objs, **kw):
    return dict({"sid": sid, "annots": list(objs)}, **kw)


def _canon(x):
    return json.loads(json.dumps(x, sort_keys=True))


# ---- the editor's changes, and both sides applying them ----------------

PAIRS = [
    # words changed in one box
    ({"slides": [_sl("a", _ob("1", "Hello"))]},
     {"slides": [_sl("a", _ob("1", "Hello there"))]}),
    # a box added, one removed, a field gone, the theme changed
    ({"theme": "x", "slides": [_sl("a", _ob("1", "A", y=3), _ob("2"))]},
     {"theme": "y", "slides": [_sl("a", _ob("3", "new"), _ob("1", "A"))]}),
    # slides added, removed, reordered; notes; a slide field
    ({"slides": [_sl("a"), _sl("b", notes="n"), _sl("c"), _sl("d")]},
     {"slides": [_sl("d", bg="red"), _sl("e", _ob("9", "x")), _sl("a"),
                 _sl("b", notes="n2")]}),
    # objects reordered on a slide, one changed
    ({"slides": [_sl("a", _ob("1"), _ob("2"), _ob("3"))]},
     {"slides": [_sl("a", _ob("3"), _ob("1", "z"), _ob("2"))]}),
    # comments: added, answered, removed
    ({"slides": [_sl("a", comments=[{"id": "c1", "text": "hi", "t": 1},
                                    {"id": "c2", "text": "bye", "t": 2}])]},
     {"slides": [_sl("a", comments=[
         {"id": "c1", "text": "hi", "t": 1,
          "re": [{"t": 5, "text": "yes"}]},
         {"id": "c3", "text": "new", "t": 6}])]}),
]


def _js_apply(base, mine):
    return _js(HARNESS + f"\nvar b={json.dumps(base)},m={json.dumps(mine)};"
               "var ops=liveOps(b,m),d=deep(b);"
               "(ops||[]).forEach(function(op){liveApply(d,op);});"
               "console.log(JSON.stringify({ops:ops,out:d}));\n")


def test_the_changes_rebuild_the_deck_in_the_editor_and_on_the_server():
    for base, mine in PAIRS:
        got = _js_apply(base, mine)
        assert got["ops"] is not None
        # the editor's copy of the server's deck, after the changes
        assert _canon(got["out"]) == _canon(mine), (base, mine)
        # ...and the server's own, from the same changes
        out, applied = live.apply_ops(base, got["ops"])
        assert _canon(out) == _canon(mine), (base, mine)
        assert len(applied) == len(got["ops"])


def test_only_what_changed_is_sent():
    big = "x" * 20000
    base = {"slides": [_sl("a", _ob("1", "Hello"), _ob("2", big)),
                       _sl("b", _ob("3", big))]}
    mine = json.loads(json.dumps(base))
    mine["slides"][0]["annots"][0]["text"] = "Hello!"
    got = _js_apply(base, mine)
    assert got["ops"] == [{"o": "a", "s": "a", "i": "1", "f": "text",
                           "v": "Hello!", "w": "Hello"}]
    assert len(json.dumps(got["ops"])) < 100


def test_a_deck_without_ids_is_sent_whole():
    got = _js_apply({"slides": [{"annots": []}]},
                    {"slides": [{"annots": [{"k": "text"}]}]})
    assert got["ops"] is None
    got = _js_apply({"slides": [_sl("a", {"k": "text"})]},
                    {"slides": [_sl("a", {"k": "text", "text": "x"})]})
    assert got["ops"] is None


def test_the_editor_and_the_server_splice_words_alike():
    cases = [("The cat sat", "The big cat sat", "The cat sat down"),
             ("abc", "abXc", "abYc"),
             ("one two", "one two", "ONE two"),
             ("", "a", "b"),
             ("same", "x", "x")]
    got = _js(lift_fn(LIVE_JS, "liveSpan") + lift_fn(LIVE_JS, "liveSplice")
              + f"\nconsole.log(JSON.stringify({json.dumps(cases)}"
              ".map(function(c){return liveSplice(c[0],c[1],c[2]);})));\n")
    assert got == [live._splice(*c) for c in cases]
    assert got[0] == "The big cat sat down"


def test_the_server_drops_a_change_to_what_is_gone_and_keeps_order():
    deck = {"slides": [_sl("a", _ob("1")), _sl("b"), _sl("c")]}
    out, applied = live.apply_ops(deck, [
        {"o": "a", "s": "zz", "i": "1", "f": "text", "v": "x"},   # gone
        {"o": "a", "s": "a", "i": "9", "f": "text", "v": "x"},    # gone
        {"o": "S+", "s": "new", "at": 1, "v": {"sid": "new"}},
        {"o": "S=", "l": ["c", "a"]},     # 'b' and 'new' not named: stay
        {"o": "s", "s": "a", "f": "annots", "v": []},             # never
    ])
    assert [s["sid"] for s in out["slides"]] == ["c", "new", "b", "a"]
    assert [op["o"] for op in applied] == ["S+", "S="]
    assert deck["slides"][0]["annots"] == [_ob("1")]   # input untouched


def test_two_edits_to_one_box_both_stay_on_the_server():
    deck = {"slides": [_sl("a", _ob("1", "The cat sat"))]}
    d1, _ = live.apply_ops(deck, [{"o": "a", "s": "a", "i": "1", "f": "text",
                                   "v": "The big cat sat",
                                   "w": "The cat sat"}])
    d2, applied = live.apply_ops(d1, [{"o": "a", "s": "a", "i": "1",
                                       "f": "text", "v": "The cat sat down",
                                       "w": "The cat sat"}])
    assert d2["slides"][0]["annots"][0]["text"] == "The big cat sat down"
    # sent on as applied, marked spliced, without the words it came from
    assert applied[0]["v"] == "The big cat sat down" and applied[0]["m"] == 1
    assert "w" not in applied[0]


def test_two_answers_to_one_comment_both_stay():
    deck = {"slides": [_sl("a", comments=[{"id": "c", "text": "q", "t": 1}])]}
    d1, _ = live.apply_ops(deck, [{"o": "C", "s": "a", "c": "c", "v": {
        "id": "c", "text": "q", "t": 1, "re": [{"t": 2, "text": "A"}]}}])
    d2, _ = live.apply_ops(d1, [{"o": "C", "s": "a", "c": "c", "v": {
        "id": "c", "text": "q", "t": 1, "re": [{"t": 3, "text": "B"}]}}])
    assert [r["text"] for r in d2["slides"][0]["comments"][0]["re"]] == \
        ["A", "B"]


# ---- over HTTP ------------------------------------------------------------

def _room(url, store, deck, *invites):
    st, j, _ = call(url + "/rooms", "POST", {
        "name": "talk", "deck": json.dumps(deck),
        "invites": list(invites) or [{"role": "edit", "mode": "link"}]},
        key=store.host_key)
    assert st == 200, j
    return j


def _guest(url, room, owner_tok, role):
    st, inv, _ = call(f"{url}/rooms/{room}/invites", "POST",
                      {"role": role, "mode": "link"}, tok=owner_tok)
    assert st == 200
    return call(f"{url}/rooms/{room}/join", "POST", {"i": inv["id"]})[1][
        "token"]


def _patch(url, room, tok, ops, **kw):
    return call(f"{url}/rooms/{room}/deck", "PATCH",
                dict({"ops": ops, "name": "Ann", "me": "m1"}, **kw), tok=tok)


def _deck_now(url, room, tok):
    d = call(f"{url}/rooms/{room}/deck", tok=tok)[1]
    return live._main_deck(json.loads(d["deck"])), d["rev"]


def test_changes_land_without_a_version_to_match(srv):
    url, store = srv
    j = _room(url, store, {"slides": [_sl("a", _ob("1", "A"), _ob("2", "B"))]})
    room, tok = j["room"], j["token"]
    assert call(f"{url}/rooms/{room}/me", tok=tok)[1]["ops"] == 1
    # two people's changes to two boxes, neither knowing of the other
    st, r1, _ = _patch(url, room, tok, [{"o": "a", "s": "a", "i": "1",
                                         "f": "text", "v": "A1"}], seq=4)
    assert st == 200 and r1["rev"] == 2 and r1["seq"] == 4
    st, r2, _ = _patch(url, room, tok, [{"o": "a", "s": "a", "i": "2",
                                         "f": "text", "v": "B1"}])
    assert st == 200 and r2["rev"] == 3
    d, rev = _deck_now(url, room, tok)
    assert [a["text"] for a in d["slides"][0]["annots"]] == ["A1", "B1"]
    assert rev == 3
    # nothing found to change: no new version
    st, r3, _ = _patch(url, room, tok, [{"o": "S-", "s": "nope"}])
    assert st == 200 and r3["rev"] == 3 and r3["ops"] == []


def test_the_changes_go_out_on_the_stream_as_applied(srv):
    url, store = srv
    j = _room(url, store, {"slides": [_sl("a", _ob("1", "A"))]})
    room, tok = j["room"], j["token"]
    q = store.listen(room, tok, "")
    _patch(url, room, tok, [{"o": "a", "s": "a", "i": "1", "f": "text",
                             "v": "AB", "w": "A"}], seq=7)
    msg = q.get(timeout=5)
    assert msg.startswith("event: deck\n")
    d = json.loads(msg.split("data: ", 1)[1])
    assert d["rev"] == 2 and d["seq"] == 7 and d["from"] == "m1"
    assert d["ops"] == [{"o": "a", "s": "a", "i": "1", "f": "text",
                         "v": "AB"}]
    store.unlisten(room, q)
    with pytest.raises(queue.Empty):
        q.get_nowait()


def test_each_link_may_make_only_its_own_changes(srv):
    url, store = srv
    j = _room(url, store, {"slides": [_sl("a", _ob("1", "A"))]})
    room, tok = j["room"], j["token"]
    com = _guest(url, room, tok, "comment")
    words = _guest(url, room, tok, "text")
    word_op = {"o": "a", "s": "a", "i": "1", "f": "text", "v": "Z"}
    st, e, _ = _patch(url, room, com, [word_op])
    assert st == 403 and "only comment" in e["error"]
    st, _, _ = _patch(url, room, words, [word_op])
    assert st == 200
    st, e, _ = _patch(url, room, words, [{"o": "A-", "s": "a", "i": "1"}])
    assert st == 403
    st, _, _ = _patch(url, room, com, [{"o": "C", "s": "a", "c": "c1", "v": {
        "id": "c1", "text": "nice", "t": 1}}])
    assert st == 200
    # a figure or a renamed deck from these links is not applied (nor sent)
    st, r, _ = _patch(url, room, com, [
        {"o": "E", "k": "emb", "r": "nb#1", "v": {"html": "<p>x</p>"}},
        {"o": "d", "f": "name", "v": "hijacked"}])
    assert st == 200 and r["ops"] == []
    d, _ = _deck_now(url, room, tok)
    assert "emb" not in d and d.get("name") != "hijacked"


def test_a_picture_inside_a_change_is_kept_once(srv):
    import base64
    import hashlib
    url, store = srv
    j = _room(url, store, {"slides": [_sl("a")]})
    room, tok = j["room"], j["token"]
    pic = "data:image/png;base64," + base64.b64encode(bytes(range(256))
                                                      * 30).decode()
    h = hashlib.sha256(pic.encode()).hexdigest()
    st, _, _ = _patch(url, room, tok, [{"o": "A+", "s": "a", "i": "p",
                                        "at": 0, "v": {"oid": "p",
                                                       "k": "img",
                                                       "src": pic}}])
    assert st == 200
    raw = (store.data / "rooms" / f"{room}.deck.json").read_text("utf-8")
    assert pic not in raw and "jvasset:" + h in raw
    # a change naming a picture the room lacks waits for it
    st, e, _ = _patch(url, room, tok, [{"o": "a", "s": "a", "i": "p",
                                        "f": "src", "v": "jvasset:" + "1" * 64}])
    assert st == 428 and e["missing"] == ["1" * 64]


def test_a_run_of_typing_is_one_line_of_the_log(srv):
    url, store = srv
    j = _room(url, store, {"slides": [_sl("a", _ob("1", ""))]})
    room, tok = j["room"], j["token"]
    text = ""
    for ch in "Hello":
        _patch(url, room, tok, [{"o": "a", "s": "a", "i": "1", "f": "text",
                                 "v": text + ch, "w": text}])
        text += ch
    log = call(f"{url}/rooms/{room}/log", tok=tok)[1]["log"]
    assert len(log) == 1 and log[0]["what"] == ["slide 1: words"]
    assert log[0]["rev"] == 6


def test_the_editor_sends_changes_and_takes_them_in_order():
    push = lift_fn(LIVE_JS, "livePush")
    assert "'PATCH'" in push and "liveOps(L.base,P)" in push
    assert "livePushWhole(tries)" in push         # older servers, no ids
    assert "L.rev<L.waitRev" in push              # one in flight
    assert "liveHeldBlocks(L,op)" in push         # never undo a held one
    assert "LIVE.opsOk?150:1200" in lift_fn(LIVE_JS, "liveEdited")
    assert "L.opsOk=!!m.ops" in lift_fn(LIVE_JS, "liveWhoAmI")
    # the stream's changes, and my save's answer, both go through the feed
    assert "liveFeed(LIVE,d)" in LIVE_JS
    assert "liveFeed(L,{rev:j.rev" in push
    drain = lift_fn(LIVE_JS, "liveDrain")
    assert "L.queue[L.rev+1]" in drain and "livePull('',true)" in drain
    # words go up while typing: the box commits in place every 0.2 s
    assert "flushTextEdits();\n    },200);" in LIVE_JS
    # a held change is put on screen before a whole-deck merge reads it
    assert "liveHeldFlush(L,false)" in lift_fn(LIVE_JS, "liveApplyPending")
    # the server allows the method from junoview.com
    src = (ASSETS.parent / "server" / "live.py").read_text(encoding="utf-8")
    assert "GET, POST, PUT, PATCH, OPTIONS" in src


def test_a_change_held_back_never_leaves_mine_unsent_or_lands_elsewhere():
    """Someone changes the box I am typing in: theirs waits. When I leave
    the box, or the file, both are in the deck and mine is sent."""
    out = _js("\n".join([
        "function deep(o){return JSON.parse(JSON.stringify(o));}",
        "var LIVE_OPS_WORDS={text:1,html:1,notes:1},cur=0,typing=true;",
        "var sent=0,store={'unsent:a':1},drafts={},tick=null;",
        "function liveTyping(){return typing;}",
        "function liveRedraw(){} function liveEdited(){sent++;}",
        "function livePush(){sent++;} function scheduleDraftWrite(){}",
        "function stpBareFor(fn){return fn();}",
        "function liveStore(k){return store[k];}",
        "function draftSet(n,j){drafts[n]=JSON.parse(j);}",
        "function setInterval(f){tick=f;return 1;}",
        "function clearInterval(){} function clearTimeout(){}",
        "function liveDraftSoon(L){liveDraftNow(L);}",
        "var livePress=false,selSet=[],selAnnot=null,activePane=-1,",
        "mode='create',revealCount=0,told=[];",
        "function histOther(op){told.push(op.f);}",
        *(lift_fn(LIVE_JS, f) for f in (
            "liveSplice", "liveIdx", "liveSetF", "liveCmt", "liveReorder",
            "liveApply", "liveHost", "liveIsField", "liveOpKey", "liveTake",
            "livePutOn", "liveScreen", "liveHeldFlush", "liveLeaving",
            "liveDraftNow", "liveAlike", "liveSpan", "liveWas", "liveBehind",
            "livePlace", "livePlaceBack")),
        """
var pres,LIVE;
function deck(t,th){return {name:'a',theme:th,
  slides:[{sid:'s',annots:[{oid:'o',text:t}]}]};}
function text(d){return d.slides[0].annots[0].text;}
function start(){
  typing=true;sent=0;drafts={};tick=null;told=[];
  pres=deck('BB one','x');
  LIVE={name:'a',me:'m',base:deck('one','x'),held:[],heldT:0};
  liveTake(LIVE,{from:'you',ops:[{o:'a',s:'s',i:'o',f:'text',v:'one AA'},
    {o:'d',f:'theme',v:'y'}]});
}
var r=[];
start();r.push(text(pres));typing=false;tick();
r.push([text(pres),pres.theme,sent,told.join()]);
start();liveLeaving();
var other={name:'b',theme:'mine',slides:[]};pres=other;typing=false;tick();
r.push([text(LIVE.away),LIVE.away.theme,sent,other.theme]);
liveTake(LIVE,{from:'you',ops:[{o:'d',f:'theme',v:'z'}]});
r.push([other.theme,drafts.a.theme,text(drafts.a)]);
console.log(JSON.stringify(r));
"""]))
    # (and each is written down for undo as it lands)
    assert out == ["BB one", ["BB one AA", "y", 1, "text,theme"],
                   ["BB one AA", "y", 1, "mine"], ["mine", "z", "BB one AA"]]
