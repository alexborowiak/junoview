"""Tour on Home tours Home.

The notebook's tour points every step after the first at something only
an open notebook has (the tabs, the ribbon, the sidebar, File), so on
Home all of them would be skipped and the tour would be one card, "A
quick tour", 1 / 1, Done.

Home has its own steps: the two doors, the columns of the side that is
open, and Help. Driven live: four steps on a first visit, five with a
side open. Its end sets no flag, so finishing it does not cancel the
notebook's tour on the first notebook opened.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine
from junoview import assets
from junoview.render.page import render_page


def _steps() -> list[dict] | None:
    js = assets.app_js()
    at = js.index("  var HOME_TOUR_STEPS=[")
    end = js.index("\n  ];\n", at) + 4
    src = js[at:end].replace("var HOME_TOUR_STEPS=", "const S=", 1)
    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "steps.js"
        p.write_text(src + "\nconsole.log(JSON.stringify(S));\n",
                     encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_steps_are_homes_own():
    steps = _steps()
    if steps is None:
        pytest.skip("no JS engine")
    assert [s["title"] for s in steps] == [
        "Welcome to Junoview", "All", "Presentations", "Jupyter notebooks",
        "Live servers", "Your files", "Help"]
    for s in steps:
        assert len(s["text"]) <= 260, s["title"]


def test_every_step_points_at_something_home_has():
    steps = _steps()
    if steps is None:
        pytest.skip("no JS engine")
    web = render_page([], mode="web")
    welcome = web[web.index('<div class="welcome" id="welcome"'):
                  web.index('<div class="welcome-more"')]
    for s in steps:
        if "sel" not in s:
            continue
        for sel in s["sel"].split(","):
            ids = re.findall(r"#([\w-]+)", sel)
            classes = re.findall(r"\.([\w-]+)", sel)
            for i in ids:
                assert f'id="{i}"' in welcome, sel
            for c in classes:
                assert f'class="{c}"' in welcome, sel


def test_home_picks_homes_tour_and_flags_nothing():
    js = assets.app_js()
    fn = js[js.index("  function tourStart(which){"):]
    fn = fn[:fn.index("\n  }\n")]
    assert ("    var home=!ed&&(which==='home'||(which!=='notebook'\n"
            "      &&document.body.classList.contains('welcoming')));") in fn
    assert "home?HOME_TOUR_STEPS:TOUR_STEPS;" in fn
    assert "home?'':'plotline-tour';" in fn
    end = js[js.index("  function tourEnd(){"):]
    end = end[:end.index("\n  }\n")]
    assert "if(tourKey) try{localStorage.setItem(tourKey,'1');}" in end
    # Help's Take a tour still starts whichever tour fits where you are
    assert ("if(ht) ht.addEventListener('click',function(e){"
            "e.preventDefault();tourStart();});") in js
