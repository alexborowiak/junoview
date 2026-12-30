"""The slide editor has its own short tour.

The welcome tour is the notebook's. The editor has eight steps in the order
a talk is made, through the same spotlight and tooltip as the notebook's
tour, and Take a tour runs whichever belongs to what is open. No tour comes
up by itself, only when asked for.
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


def _steps_src() -> str:
    js = assets.app_js()
    at = js.index("  var EDITOR_TOUR_STEPS=[")
    end = js.index("\n  ];\n", at) + 4
    return js[at:end].replace("var EDITOR_TOUR_STEPS=", "const S=", 1)


def _steps() -> list[dict] | None:
    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "steps.js"
        p.write_text(_steps_src() + "\nconsole.log(JSON.stringify(S));\n",
                     encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_steps_follow_how_a_talk_is_made():
    steps = _steps()
    if steps is None:
        pytest.skip("no JS engine")
    titles = [s["title"] for s in steps]
    assert titles == [
        "The slide editor", "The ribbon", "Your figures", "Your slides",
        "The slide", "Find any command", "Saving", "Present",
    ]
    # short enough for the 400px tip at a laptop's height
    for s in steps:
        assert len(s["text"]) <= 260, s["title"]


def test_every_step_points_at_something_the_editor_has(out):
    steps = _steps()
    if steps is None:
        pytest.skip("no JS engine")
    for s in steps:
        if "sel" not in s:
            continue
        for sel in s["sel"].split(","):
            # an id, or a class (a button with its ▾, lit as one)
            m = re.match(r"([#.])([\w-]+)", sel.strip())
            assert m, sel
            if m.group(1) == "#":
                assert f'id="{m.group(2)}"' in out, sel
            else:
                assert re.search(r'class="[^"]*\b' + m.group(2) + r'\b', out), sel


def test_take_a_tour_tours_what_is_open():
    js = assets.app_js()
    assert "  function tourStart(which){" in js
    assert ("    var ed=which==='editor'||(which!=='notebook'\n"
            "      &&document.body.classList.contains('slide-editing'));") in js
    # and Home's while Home is up (test_home_has_its_own_tour.py); in the
    # editor, a notes page and a project's File control have short ones, and
    # a logbook or a starboard tours as its own interactive basics
    assert ("    tourSteps=ed?({notes:NOTES_TOUR_STEPS,proj:PROJECT_TOUR_STEPS}"
            "[kind]\n      ||EDITOR_TOUR_STEPS):home?HOME_TOUR_STEPS:"
            "TOUR_STEPS;") in js
    # the kinds the editor gives (67 gdKindOf), so neither list is unreachable
    kinds = assets.load("js/deck/67-interactive-guides.js")
    assert "k==='notes'?'notes'" in kinds
    assert "projUp()?'proj':gdKindOf(pres)" in kinds
    assert ("    if(ed&&(kind==='log'||kind==='star')&&APP.guideStart\n"
            "       &&APP.guideStart('tour-'+kind)) return;") in js
    # each tour is shown once, under its own flag; the notebook's keeps the
    # flag it has always had, so nobody is re-shown it
    assert "    tourKey=ed?EDITOR_TOUR_KEY:home?'':'plotline-tour';" in js
    assert "  var EDITOR_TOUR_KEY='plotline-tour-editor';" in js
    assert "    if(tourKey) try{localStorage.setItem(tourKey,'1');}catch(e){}" \
        in js
    # no step list is read by name inside the machine any more
    machine = js[js.index("  function tourEl(step){"):
                 js.index("  APP.startTour=tourStart;")]
    assert "TOUR_STEPS.length" not in machine


def test_no_tour_starts_by_itself():
    """Neither the editor's tour on first entry to the editor nor the
    notebook's over the first notebook starts by itself. Every tour is still
    there to ask for, and junoview.com's Home plays its introduction instead
    (tests/test_home_intro.py)."""
    js = assets.app_js()
    assert "function maybeEditorTour" not in js
    assert "new MutationObserver(maybeEditorTour)" not in js
    # the only call is the one a press makes: Take a tour in the help,
    # tourStart() with no argument (Home's tour is the wordmark's play
    # button)
    assert re.findall(r"tourStart\('(?:editor|notebook)'\)", js) == []
    assert "$('#welcome-tour')" not in js
    assert ("if(ht) ht.addEventListener('click',function(e){"
            "e.preventDefault();tourStart();});") in js


def test_the_help_says_so():
    help_html = assets.help_html()
    assert "has a tour of eight short steps" in help_html
    assert "No tour starts by itself" in help_html


# ---- Tour keys and focus ----

def test_the_tours_keys_stop_before_the_deck_hears_them():
    app = assets.load("js/app.js")
    # (Help, over a tour, has the keys to itself)
    keys = app.split("    window.addEventListener('keydown',function(e){\n"
                     "      var t=$('#tour'); "
                     "if(!t||t.hidden||winTop()!==t) return;", 1)
    assert len(keys) == 2, "the tour's keys are on window"
    body = keys[1].split("},true);", 1)[0]
    # Escape skips the tour and stops: the deck's Escape ladder would
    # otherwise leave the editor
    assert "if(e.key==='Escape'){e.preventDefault();e.stopPropagation();" \
        "tourEnd();}" in body
    # so do Enter and the arrows, and Enter on Skip or Back presses it
    assert body.count("e.stopPropagation();") == 4
    # the page behind hears no other key; Tab goes round the tour's buttons
    assert "else if(e.key!=='Tab') winHolds(e);" in body
