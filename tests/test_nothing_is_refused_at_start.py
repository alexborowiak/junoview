"""Nothing is refused on load.

An app start must put no refused request in the console. The web build is
told whether the Home screen's demos exist (build_web stamps web.demos), so
no page probes for them: the app's own server would refuse the request (403)
and a file:// render would report it missing.

Driven: a fresh app start, and the editor open, both log no 4xx and no
console error; the web build (with its demos/ beside it) still shows Home's
players.
"""

from __future__ import annotations

import re


def test_the_demo_probe_runs_only_in_the_web_build(out):
    # nothing is probed even there: the web build stamps whether it copied
    # the pictures (web.demos), so no page asks for one at startup. Home's
    # players use stills (demos/<player>/step-N.webp), and the page decides
    # from the stamp alone
    js = out.split("/* ---- Home's click-through players")[1]
    players = js.split("  if(APP.mode==='app'||APP.mode==='web'){")[0]
    assert ("    if(APP.mode!=='web'||!(APP.web&&APP.web.demos))"
            "{figs.forEach(none);return;}") in players
    code = re.sub(r"/\*.*?\*/", "", players, flags=re.S)   # not the notes
    assert "probe" not in code and "new Image()" not in code
    assert "fetch(" not in code and "gifs/" not in code
