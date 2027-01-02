"""The phone remote: a phone on the presenter's network moves the show.

The server side (server/remote.py) is run here on 127.0.0.1: it answers
only its own key, takes only Next and Back, hands the presses to the
editor and passes on where the show is. The app's routes that start it
stay behind the app's token. The QR code the editor draws is checked
against a symbol made by a reference encoder.
"""

from __future__ import annotations

import http.client
import json
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.server import remote


def _get(url: str) -> tuple[int, bytes, dict]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def _post(url: str, body: bytes) -> int:
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


@pytest.fixture
def run():
    r = remote.start_remote("127.0.0.1", "127.0.0.1")
    yield r
    r.stop()


def test_the_page_and_the_state_answer_only_to_the_key(run):
    code, page, headers = _get(run.url)
    assert code == 200 and b"Next" in page and b"Back" in page
    # it loads nothing from anywhere
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    assert headers["Cache-Control"] == "no-store"
    base = run.url.rsplit("/", 1)[0]
    assert _get(base + "/wrongkey12")[0] == 404
    assert _get(base + "/wrongkey12/state")[0] == 404
    assert _get(run.url.replace("/r/", "/x/"))[0] == 404
    assert _post(base + "/wrongkey12/go", b'{"go":"next"}') == 404
    assert _get(run.url + "/state")[0] == 200


def test_presses_reach_the_editor_once_and_in_order(run):
    st = run.state
    assert _post(run.url + "/go", b'{"go":"next"}') == 200
    assert _post(run.url + "/go", b'{"go":"back"}') == 200
    assert _post(run.url + "/go", b'{"go":"next"}') == 200
    # anything else is refused
    assert _post(run.url + "/go", b'{"go":"delete"}') == 400
    assert _post(run.url + "/go", b"not json") == 400
    assert _post(run.url + "/go", b"x" * 5000) == 400
    # a length below nothing is refused, not read until the phone hangs up
    u = urllib.parse.urlsplit(run.url)
    c = http.client.HTTPConnection(str(u.hostname), u.port, timeout=10)
    c.putrequest("POST", u.path + "/go")
    c.putheader("Content-Length", "-1")
    c.endheaders()
    assert c.getresponse().status == 400
    c.close()
    assert st.update({"on": True}) == ["next", "back", "next"]
    assert st.update({"on": True}) == []
    # a phone pressing faster than the editor asks keeps the latest few
    for _ in range(20):
        st.press("next")
    assert len(st.update({})) == remote.QUEUE_MAX


def test_the_phone_sees_where_the_show_is_as_plain_values(run):
    now = {"on": True, "n": 3, "of": 12, "click": 1, "clicks": 4,
           "end": False, "title": "ENSO", "notes": "Say <b>why</b> first"}
    run.state.update({**now, "extra": "dropped"})
    code, body, _ = _get(run.url + "/state")
    assert json.loads(body) == now
    run.state.update({"on": "yes", "n": -4, "of": "12", "clicks": [3],
                      "notes": "n" * (remote.NOTES_MAX + 50)})
    got = json.loads(_get(run.url + "/state")[1])
    assert got["on"] is True and got["end"] is False
    assert [got[k] for k in ("n", "of", "click", "clicks")] == [0] * 4
    assert len(got["notes"]) == remote.NOTES_MAX
    # asking is how the phone is known to be there
    assert 0 <= run.state.phone_ago() < 5


def test_too_many_wrong_keys_turn_an_address_away(run):
    base = run.url.rsplit("/", 1)[0]
    for _ in range(remote.TRIES + 1):
        _get(base + "/guess-1234")
    assert _get(run.url)[0] == 404


def test_the_page_writes_the_notes_as_text():
    page = assets.remote_html()
    assert "notes.textContent = s.notes" in page
    assert "innerHTML" not in page
    # and loads nothing from anywhere
    assert "http://" not in page and "https://" not in page


def test_nothing_listens_until_asked_and_stop_closes_it(monkeypatch):
    assert remote.remote_status()["running"] is False
    assert remote.remote_sync({})["running"] is False
    monkeypatch.setattr(remote, "network_address", lambda: "127.0.0.1")
    real = remote.start_remote
    monkeypatch.setattr(remote, "start_remote",
                        lambda host, address: real("127.0.0.1", address))
    try:
        st = remote.remote_start()
        assert st["running"] and st["url"].startswith("http://127.0.0.1:")
        assert remote.remote_sync({"on": True})["go"] == []
        assert _get(st["url"])[0] == 200
    finally:
        remote.remote_stop()
    assert remote.remote_status()["running"] is False
    with pytest.raises(OSError):
        urllib.request.urlopen(st["url"], timeout=3)


def test_the_remote_stops_once_the_editor_stops_asking(monkeypatch):
    import time

    monkeypatch.setattr(remote, "network_address", lambda: "127.0.0.1")
    real = remote.start_remote
    monkeypatch.setattr(remote, "start_remote",
                        lambda host, address: real("127.0.0.1", address))
    monkeypatch.setattr(remote, "WATCH", 0.05)
    monkeypatch.setattr(remote, "IDLE", 0.6)
    try:
        url = remote.remote_start()["url"]
        for _ in range(6):            # the editor asking keeps it on
            time.sleep(0.2)
            assert remote.remote_sync({})["running"] is True
        time.sleep(1.2)               # the window was closed
        assert remote.remote_status()["running"] is False
        with pytest.raises(OSError):
            urllib.request.urlopen(url, timeout=3)
    finally:
        remote.remote_stop()


def test_no_network_address_starts_nothing(monkeypatch):
    monkeypatch.setattr(remote, "network_address", lambda: "")
    assert remote.remote_start() == {"running": False, "lan": False}
    assert remote.remote_status()["running"] is False


def test_the_app_routes_are_behind_its_token(tmp_path):
    import http.server
    import threading

    from junoview.server.routes import _make_handler
    from junoview.server.state import _AppState

    state = _AppState(tmp_path)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                          _make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/api/remotestart"
        assert _post(url, b"{}") == 403
        assert _post(url + "?t=wrong", b"{}") == 403
        assert remote.remote_status()["running"] is False
        ok = f"http://127.0.0.1:{srv.server_address[1]}/api/remotestatus"
        assert _post(ok + "?t=" + state.token, b"{}") == 200
    finally:
        srv.shutdown()
        srv.server_close()


# ---- the QR code -------------------------------------------------------

QR_FNS = ("qrTables", "qrMul", "qrRs", "qrUtf8", "qrDataCount",
          "qrVersionFor", "qrCodewords", "qrMaskOn", "qrFormat", "qrPenalty",
          "qrMake")


def _qr(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    deck = assets.deck_js()
    src = (lift_var(deck, "QR_BLOCKS") + "\n" + lift_var(deck, "QR_ALIGN")
           + "\n" + lift_var(deck, "QR_EXP") + "\n"
           + "".join(lift_fn(deck, n) + "\n" for n in QR_FNS)
           + "console.log(JSON.stringify((function(){" + body + "})()));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "qr.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_error_correction_is_reed_solomon_over_the_qr_field():
    # the worked example of a 1-M symbol: its 16 data codewords and the
    # 10 error-correction codewords the standard gives for them
    got = _qr("return qrRs([32,91,11,120,209,114,220,77,67,64,236,17,236,"
              "17,236,17],10);")
    assert got == [196, 35, 39, 119, 235, 215, 231, 226, 93, 23]


# "junoview", byte mode, level M, mask 3, as a reference encoder makes it
JUNOVIEW_M3 = [
    "111111101000101111111", "100000101001001000001", "101110100000001011101",
    "101110101110001011101", "101110100100001011101", "100000100010001000001",
    "111111101010101111111", "000000001110000000000", "101101110110001001011",
    "010111011010110011111", "100010111000110100011", "111111000110110111011",
    "100000101101000000001", "000000001100010010100", "111111101010011110100",
    "100000101111111001100", "101110100001001011100", "101110101010010001110",
    "101110101101010001000", "100000100011101010001", "111111101011100111100"]


def test_a_symbol_is_the_standard_one():
    got = _qr("var q=qrMake('junoview',3);"
              "return q.m.map(function(r){return r.join('');});")
    assert got == JUNOVIEW_M3


def test_the_version_grows_with_the_address_and_stops_at_ten():
    got = _qr("return [8,42,43,62,63,213,214].map(function(n){"
              "var q=qrMake(new Array(n+1).join('a'));"
              "return q?[q.ver,q.size]:null;});")
    assert got == [[1, 21], [3, 29], [4, 33], [4, 33], [5, 37], [10, 57],
                   None]
    # a remote's address is a small symbol, easy for a phone to read
    got = _qr("var q=qrMake('http://192.168.100.200:54321/r/AbCdEfGhIjk');"
              "return [q.ver,q.mask>=0&&q.mask<8];")
    assert got[0] in (3, 4) and got[1] is True


def test_the_door_is_in_the_shows_bar_and_says_where_it_works():
    html = assets.deck_html()
    bar = html.split('id="deck-topright"')[1].split("</span>")[0]
    assert 'id="deck-phone"' in bar and "Phone remote" in bar
    deck = assets.deck_js()
    assert "Let a phone on this network connect" in deck
    assert "needs the Junoview app on this computer" in deck
    assert "prmBoot();" in deck
    assert "if(typeof prmSync==='function') prmSync();" in deck
