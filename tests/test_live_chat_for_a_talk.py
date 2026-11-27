"""Chat for a talk: private questions only the host sees, a chat page of
its own (a new window, or another computer by a chat link), and a sound
for new lines. Over HTTP here; the browsers run in
tests/test_live_chat_for_a_talk_in_a_browser.py.
"""

from __future__ import annotations

import json
import queue
import threading

import pytest

from helpers_js import ASSETS, lift_fn
from junoview.server import live
from test_live_server import call

LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")
CSS = (ASSETS / "css" / "deck.css").read_text(encoding="utf-8")
DECK = json.dumps({"name": "talk", "slides": [{"sid": "a", "annots": []}]})


@pytest.fixture
def srv(tmp_path):
    store = live.LiveStore(tmp_path, mailer=lambda *a: None)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 22)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}{live.API}", store
    s.shutdown()
    s.server_close()


def _drain(q):
    out = []
    while True:
        try:
            m = q.get_nowait()
        except queue.Empty:
            return out
        if m and m.startswith("event: chat"):
            out.append(json.loads(m.split("data: ", 1)[1]))


def test_a_private_question_reaches_only_the_host_and_its_writer(srv):
    url, store = srv
    st, j, _ = call(url + "/rooms", "POST", {
        "name": "talk", "deck": DECK,
        "invites": [{"role": "follow", "mode": "link"}]},
        key=store.host_key)
    room, owner, iid = j["room"], j["token"], j["invites"][0]["id"]
    ann = call(f"{url}/rooms/{room}/join", "POST", {"i": iid})[1]["token"]
    bo = call(f"{url}/rooms/{room}/join", "POST", {"i": iid})[1]["token"]
    qh, qa, qb = (store.listen(room, t, "") for t in (owner, ann, bo))
    chat = f"{url}/rooms/{room}/chat"
    st, said, _ = call(chat, "POST", {"text": "Is this on the exam?",
                                      "name": "Ann", "me": "a1",
                                      "to": "host"}, tok=ann)
    said = said["chat"]
    assert st == 200 and said[0]["to"] == "host"
    assert "fp" not in said[0]                 # never who signed in
    call(chat, "POST", {"text": "Hello all", "name": "Bo", "me": "b1"},
         tok=bo)
    # on the stream: the host and Ann hear the question, Bo does not
    assert [m["text"] for m in _drain(qh)] == ["Is this on the exam?",
                                               "Hello all"]
    assert [m["text"] for m in _drain(qa)] == ["Is this on the exam?",
                                               "Hello all"]
    assert [m["text"] for m in _drain(qb)] == ["Hello all"]
    # ...and in the list, the same
    def texts(tok):
        return [m["text"] for m in call(chat, tok=tok)[1]["chat"]]
    assert texts(owner) == ["Is this on the exam?", "Hello all"]
    assert texts(ann) == ["Is this on the exam?", "Hello all"]
    assert texts(bo) == ["Hello all"]
    assert all("fp" not in m for m in call(chat, tok=owner)[1]["chat"])
    for q in (qh, qa, qb):
        store.unlisten(room, q)


def test_the_editor_asks_privately_and_opens_the_chat_away():
    form = lift_fn(LIVE_JS, "liveChatForm")
    assert "'Only to the host'" in form and "body.to='host'" in form
    row = lift_fn(LIVE_JS, "liveChatRow")
    assert "private question" in row and "only to the host" in row
    draw = lift_fn(LIVE_JS, "liveChatDraw")
    assert "'Open chat in a new window'" in draw
    assert "'Copy chat link for another computer'" in draw
    assert "'Sound for new messages'" in draw
    # the chat link is an admin link that opens the chat page
    link = lift_fn(LIVE_JS, "liveChatLink")
    assert "role:'admin'" in link and "#junoview-live-chat=" in link
    boot = lift_fn(LIVE_JS, "liveBoot")
    assert "#junoview-live-chat=" in boot and "liveChatPage(" in boot
    # another computer signs in by the link, then gets the chat, not the
    # presentation
    assert "if(chat){liveChatOpenPage(room,srv,j.token);return null;}" in \
        lift_fn(LIVE_JS, "liveJoin")
    # sounds: on in the chat page, off in the editor (the room's speakers)
    assert "k==='sound-page'" in lift_fn(LIVE_JS, "liveSoundOn")
    assert "liveHeard('sound')" in LIVE_JS
    assert "liveHeard('sound-page')" in LIVE_JS
    # the presenter's panel is off the projector; a follower's chat is not
    assert (".deck:not(.editing):not(.creating):not(.live-follower) "
            ".live-panel") in CSS
