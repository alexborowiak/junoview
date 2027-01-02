"""The presenter view fits its own window.

Driven in headless Edge over CDP, the popup attached as its own DevTools
target:

1. The popup copies every stylesheet of the page so its slides look as
   they do on screen. That brings app.css's
   ``body{padding-top:var(--chrome-h);padding-left:var(--presrail-w)}``,
   the room the app keeps for its header and rail, so the popup's body must
   be padded 0px and wear its own background (#070d13), not
   ``body:not(.light)``'s.
2. ``grid-template-columns:1.35fr 1fr``: a bare fr track does not go below
   its content's min-content, and the next slide is laid out 960px wide
   before it is scaled. Columns are 603/446 and 706/523 at the 1100x720 and
   1280x760 windows, the current slide 603 and 706 wide. The slides are
   redrawn on a resize rather than keeping the size they had at open.
3. Opened before the show, ``presStart`` is 0 (opening the window is
   setup, not the talk), so the clock must read 0:00 with no pace until
   Present, then count from 0, not now minus 0.
"""

from __future__ import annotations

import pytest

from helpers_js import run_fn
from junoview import assets

SRC = assets.load("js/deck/45-images.js")


def _html():
    i = SRC.index("  function presenterHtml(){")
    return SRC[i:SRC.index("  function openPresenter(){", i)]


def _open():
    i = SRC.index("  function openPresenter(){")
    return SRC[i:SRC.index("  function presenterSync(){", i)]


def test_the_popups_body_is_not_the_apps():
    html = _html()
    # the cause is still there, and still reaches the popup
    app = assets.load("css/app.css")
    assert ("body{padding-top:var(--chrome-h);"
            "padding-left:var(--presrail-w);}") in app
    assert "body:not(.light){background:var(--chrome-0,#0b141d);}" in app
    assert "var css=pageCssTextNow(document);" in html
    # the popup's own rule comes after the copy, and body.jvp-win
    # (0,1,1) is not outranked by body (0,0,1) or body:not(.light)
    rule = ("+'\\nhtml,body.jvp-win{margin:0;padding:0;height:100%;'\n"
            "      +'background:#070d13;color:#dce6ee;'")
    assert rule in html
    assert html.index("'+css") < html.index(rule)
    assert "</style></head><body class=\"jvp-win\"><div class=\"jvp\">" in html


def test_a_960px_slide_cannot_take_the_columns():
    html = _html()
    assert "+'grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);'" in html
    assert "1.35fr 1fr" not in html
    assert ("+'justify-content:center;min-height:0;min-width:0;}'"
            in html)
    assert ("+'.jvp-side{display:flex;flex-direction:column;gap:10px;"
            "min-height:0;'\n      +'min-width:0;}'") in html


def test_the_slides_follow_the_window_size():
    body = _open()
    assert ("      w.clearTimeout(presRzT);"
            "presRzT=w.setTimeout(function(){\n"
            "        cells.querySelectorAll('.jvp-thumb').forEach(gridFit);\n"
            "        presenterPush();\n      },150);") in body
    assert "    w.addEventListener('resize',presRz);\n" in body
    # ...and the boxes', which the words under them make room for
    assert "presRo.observe(nowBox);" in body
    # presenterPush redraws the pair when its boxes change size
    push = SRC[SRC.index("  function presenterPush(){"):
               SRC.index("  function presenterHtml(){")]
    assert "nb?nb.clientWidth+'x'+nb.clientHeight:''," in push


def _run(calls):
    got = run_fn(SRC, "presElapsedSec", calls)
    if got is None:
        pytest.skip("JavaScript engine unavailable")
    return got


def test_the_clock_reads_0_until_the_talk_starts():
    now = 1_792_856_520_000
    st = {"start": 0, "paused": 0, "pauseAt": 0}
    assert _run([
        [st, now],                                      # before Present
        [None, now],
        [{**st, "start": now - 65_000}, now],           # 1:05 in
        [{**st, "start": now - 65_000, "paused": 5_000}, now],
        [{**st, "start": now - 65_000, "pauseAt": now - 20_000}, now],
        [{**st, "start": now + 3_000}, now],            # never negative
    ]) == [0, 0, 65, 60, 45, 0]


def test_the_window_reads_its_clock_and_pace_from_it():
    body = _open()
    assert "      var sec=presElapsedSec(st,Date.now());" in body
    assert "var ms=now-st.start-st.paused;" not in body
    # no pace before the talk, and an empty badge is not drawn
    assert ("        if(!st.planned||!st.start){pc.textContent='';"
            "pc.className='jvp-pace';}") in body
    assert "+'.jvp-pace:empty{display:none;}'" in _html()
    # opening the window is not the talk
    assert ("    if(!presStart&&typeof rehOn!=='undefined'&&rehOn) "
            "presStart=Date.now();") in body
