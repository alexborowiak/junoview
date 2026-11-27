"""An online server's own controls on the Servers page: a name of your
own, its setup link, a warning when it is older than this Junoview, and
how full its disk is.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading

import pytest

from helpers_js import ASSETS, js_engine, lift_fn
from junoview.server import live
from test_live_server import call, make

APP_JS = (ASSETS / "js" / "app.js").read_text(encoding="utf-8")
LIVE_JS = (ASSETS / "js" / "deck" / "66-live.js").read_text(encoding="utf-8")


@pytest.fixture
def srv(tmp_path):
    store = live.LiveStore(tmp_path)
    h = live.make_handler(store, None, live.DEFAULT_ORIGINS, 1 << 20)
    s = live._LiveServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}{live.API}", store
    s.shutdown()
    s.server_close()


def test_the_server_says_what_it_can_do_and_how_full_it_is(srv):
    url, store = srv
    st, hello, _ = call(url + "/hello")
    assert st == 200 and hello["api"] == live.LIVE_API >= 1
    make(url, store, {"mode": "link"})
    st, j, _ = call(url + "/rooms", key=store.host_key)
    assert st == 200 and j["api"] == live.LIVE_API
    assert j["disk"]["total"] >= j["disk"]["free"] > 0
    (room,) = j["rooms"]
    # the presentation's own files: its meta and its deck at least
    assert room["bytes"] > 50
    # and the host key still guards the list
    assert call(url + "/rooms", key="wrong")[0] == 403


def test_the_editor_expects_the_servers_api():
    m = re.search(r"var SV_LIVE_API=(\d+);", APP_JS)
    assert m and int(m.group(1)) == live.LIVE_API


def test_a_server_card_has_its_own_controls():
    draw = lift_fn(APP_JS, "svOnlineDraw")
    assert "svName(id)" in draw
    for b in ("'Rename'", "'Copy setup link'"):
        assert b in draw
    assert "svServerNotes(box,id)" in draw
    notes = lift_fn(APP_JS, "svServerNotes")
    assert "press Update" in notes and "Redeploy" in notes
    assert "nearly full" in notes
    # the name is forgotten with the server, and Live share uses it
    assert "delete nm[id]" in lift_fn(APP_JS, "svRemove")
    assert "liveStore('names')" in LIVE_JS
    assert "names[s]||" in LIVE_JS


def test_setup_link_and_sizes(tmp_path):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine here")
    cmd, env = eng
    src = "\n".join([
        "var store={keys:{'https://a.up.railway.app':'k y'}};",
        "function svGet(k){return store[k];}",
        lift_fn(APP_JS, "svKeys"), lift_fn(APP_JS, "svSetupLink"),
        lift_fn(APP_JS, "svBytes"),
        "console.log(JSON.stringify([svSetupLink('https://a.up.railway.app'),"
        "svSetupLink('https://b'),svBytes(10),svBytes(5*1048576),"
        "svBytes(3*1073741824)]));",
    ])
    f = tmp_path / "run.js"
    f.write_text(src, encoding="utf-8")
    r = subprocess.run(cmd + [str(f)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    link, none, small, mb, gb = json.loads(r.stdout.strip().splitlines()[-1])
    assert link == "https://a.up.railway.app/#junoview-live-host=k%20y"
    assert none == ""
    assert (small, mb, gb) == ("1 KB", "5 MB", "3 GB")


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def test_server_controls_in_a_browser(tmp_path):
    _need_browser()
    from playwright.sync_api import sync_playwright

    run = live.start_live_server(port=0, data=tmp_path, quiet=True)
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        pg = b.new_page()
        errs: list = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(run.url + "/", wait_until="load")
        pg.wait_for_function("window.SemApp&&window.SemApp.serversShow")
        key = run.store.host_key
        srv = run.url.rstrip("/")
        # connected as the page itself connects one: its keys in storage
        pg.evaluate(
            "([s,k])=>{localStorage.setItem('jv-live:keys',"
            "JSON.stringify({[s]:k}));}", [srv, key])
        pg.evaluate("window.SemApp.serversShow()")
        pg.wait_for_function(
            "[...document.querySelectorAll('#sv-online .sv-state')]"
            ".some(x=>x.textContent.indexOf('Connected')>=0)")
        text = pg.text_content("#sv-online")
        assert "free of" in text
        assert "out of date" not in text
        pg.evaluate(
            "[...document.querySelectorAll('#sv-online button')]"
            ".find(x=>x.textContent.trim()==='Rename').click()")
        pg.wait_for_selector("#ask-dlg:not([hidden]) #ask-in")
        pg.fill("#ask-in", "Lab server")
        pg.click("#ask-ok")
        pg.wait_for_function(
            "(document.querySelector('#sv-online .sv-srv')||{}).textContent"
            "==='Lab server'")
        names = pg.evaluate(
            "JSON.parse(localStorage.getItem('jv-live:names'))")
        assert names == {srv: "Lab server"}
        # its address still shows, under the name
        assert srv.replace("http://", "") in pg.text_content("#sv-online")
        folder = os.environ.get("JUNOVIEW_LIVE_SHOTS")
        if folder:
            pg.evaluate(
                "document.querySelector('#sv-online').scrollIntoView()")
            pg.screenshot(path=os.path.join(folder, "server-controls.png"))
        assert not errs, errs
        b.close()
    finally:
        pw.stop()
        run.stop()
