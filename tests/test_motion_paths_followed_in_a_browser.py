"""In two browsers, through a live server: a follower sees an object go along
its path when the presenter takes its click, and not before. The objects still
to come are held back from the follower's copy, whose clicks are then fewer.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

from junoview.server import live
from test_live_follow_along_in_a_browser import _ctx, browser, server
from test_live_server import call

__all__ = ["browser", "server"]   # the fixtures, shared

DECK = {"name": "paths", "slides": [{"sid": "s0", "layout": "blank", "annots": [
    {"oid": "box", "k": "rect", "x": 10, "y": 40, "w": 12, "h": 20,
     "fill": 1, "fillc": "#9cc4ee", "paths": [
         {"at": 1, "k": "line", "pts": [[0, 0], [40, 0]], "dur": 3,
          "ease": "linear"}]},
    {"oid": "ans", "k": "text", "x": 40, "y": 10, "w": 40, "text": "First",
     "anim": {"type": "appear", "order": 0}}]}]}

X = """()=>{const l=document.querySelector('#deck-stage .annot-layer');
  const e=l.querySelector('.an-rect,.an-item.an-svgshape');
  const a=l.getBoundingClientRect(),r=e.getBoundingClientRect();
  return (r.x+r.width/2-a.x)/a.width*100}"""
# every place the box has been, as it is drawn
WATCH = """()=>{window.__xs=[];const f=()=>{
  try{window.__xs.push((X)());}catch(e){}
  requestAnimationFrame(f);};f();}""".replace("X", X, 1)


def test_a_follower_sees_it_move_on_its_click(server, browser):
    key = server.store.host_key
    api = server.url + live.API
    st, j, _ = call(api + "/rooms", "POST", {
        "name": "paths", "deck": json.dumps(DECK),
        "invites": [{"role": "follow", "mode": "link"}]}, key=key)
    assert st == 200, j
    room, iid = j["room"], j["invites"][0]["id"]
    p_ctx, p, p_errs = _ctx(browser, 1320, 800)
    f_ctx, f, f_errs = _ctx(browser, 1000, 700)
    try:
        p.goto(server.url + "/", wait_until="load")
        p.wait_for_function("window.SemApp&&window.SemApp.liveHostOpen")
        p.evaluate("([k,r])=>window.SemApp.liveHostOpen(location.origin,"
                   "k,r,'other')", [key, room])
        p.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".canLead", timeout=30000)
        p.wait_for_selector(".film-row[data-idx='0']")
        p.click("#dc-play")
        p.wait_for_function("window.SemLiveInfo().mode==='view'",
                            timeout=5000)
        f.goto(f"{server.url}/#junoview-live={room}.{iid}", wait_until="load")
        f.wait_for_selector("#ask-dlg:not([hidden]) #ask-ok", timeout=30000)
        f.fill("#ask-rows input", "Stu")
        f.click("#ask-ok")
        f.wait_for_function("window.SemLiveInfo()&&window.SemLiveInfo()"
                            ".follow&&window.SemLiveInfo().mode==='view'",
                            timeout=30000)
        f.wait_for_selector("#deck-stage .annot-layer .an-item")
        f.wait_for_timeout(1000)
        assert "First" not in f.evaluate(
            "JSON.stringify(window.SemLiveDeck().screen)")
        assert abs(f.evaluate(X) - 16) < 0.5
        f.evaluate(WATCH)
        # the words come, and the box has not moved
        p.keyboard.press("ArrowRight")
        f.wait_for_function("document.querySelector('#deck-stage')"
                            ".textContent.indexOf('First')>=0", timeout=5000)
        f.wait_for_timeout(900)
        xs = f.evaluate("window.__xs")
        assert max(xs) < 16.5, max(xs)
        # its own click: along the path, and it stays
        p.keyboard.press("ArrowRight")
        f.wait_for_function("window.__xs.some(x=>x>20&&x<50)", timeout=6000)
        f.wait_for_timeout(3600)
        assert abs(f.evaluate(X) - 56) < 0.6
        assert abs(p.evaluate(X) - 56) < 0.6
        assert not p_errs and not f_errs, (p_errs, f_errs)
    finally:
        p_ctx.close()
        f_ctx.close()
