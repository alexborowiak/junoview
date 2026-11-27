"""Images can be turned off until asked for, and tabs have a total.

- View > Images > Unload tabs has a fourth choice, Large notebooks, and a
  total for all tabs: once the loaded tabs' figures add up to more than
  the total (150 MB by default, in Settings), the tabs left longest ago
  are unloaded, never the tab in front nor the one left last (run here
  over stub tabs).
- View > Images > Quality has Off: a figure is an empty frame its size
  with Load picture and Load all in this notebook on it, the menu has
  Load every picture in this notebook, and anything that carries a figure
  away takes the full picture and none of the buttons.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _app() -> str:
    return assets.app_js()


def test_the_unload_menu_has_a_total_for_all_tabs():
    src = _app()
    prefs = lift_fn(src, "napPrefs")
    assert "['off','large','total','all']" in prefs
    assert "total:(+o.total>0&&+o.total<100000)?+o.total:NAP_DEF.total" in prefs
    menu = lift_fn(src, "napMenu")
    assert "Large notebooks, and a total for all tabs" in menu
    assert "go:function(){napSetPrefs({mode:'total'});}" in menu
    st = lift_fn(src, "napSettings")
    assert "{k:'total',label:'Total: all open tabs’ figures over (MB)'" in st
    assert "if(+v.total>0) ch.total=+v.total;" in st
    assert "p.mode==='total'?'Total'" in lift_fn(src, "napPaintBtn")
    # a total tab counts as large for the tabs put back after a refresh
    assert "(p.mode==='large'||p.mode==='total')" in lift_fn(src, "napRestore")
    # checked when a tab is shown, mounted, or the settings change
    assert "napBudgetSoon();" in lift_fn(src, "napShown")
    assert "napBudgetSoon();" in lift_fn(src, "napPlan")
    assert "document.addEventListener('sem:shell',napBudgetSoon);" in src
    assert "if(stem) napSeen[stem]=Date.now();" in lift_fn(src, "napNote")


def _run_budget(tabs: dict, active: str, total: float) -> list[str]:
    eng = js_engine()
    if eng is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = eng
    src = _app()
    shells = {k: {"el": {}, "path": k + ".ipynb", "mb": v["mb"]}
              for k, v in tabs.items()}
    seen = {k: v["seen"] for k, v in tabs.items()}
    js = "\n".join([
        lift_fn(src, "napLoaded"), lift_fn(src, "napBudget"),
        "var APP={active:" + json.dumps(active) + ",shells:"
        + json.dumps(shells) + "};",
        "var napSeen=" + json.dumps(seen) + ";",
        "function tabList(){return Object.keys(APP.shells);}",
        "function napPrefs(){return {mode:'total',total:" + str(total)
        + "};}",
        "function napWeight(sh){return {mb:sh.mb,figs:0};}",
        "function napCan(s){return s!==APP.active&&!APP.shells[s].asleep;}",
        "var slept=[];",
        "function napShell(s){APP.shells[s].asleep=true;slept.push(s);"
        "return true;}",
        "napBudget();console.log(JSON.stringify(slept));",
    ])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(js, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_tabs_left_longest_ago_go_first_until_under_the_total():
    tabs = {"front": {"mb": 60, "seen": 0}, "old": {"mb": 50, "seen": 1},
            "older": {"mb": 40, "seen": 0}, "mid": {"mb": 30, "seen": 5},
            "last": {"mb": 80, "seen": 9}}
    # 260 MB against 150: older (never seen), old, then mid -> 140
    assert _run_budget(tabs, "front", 150) == ["older", "old", "mid"]


def test_the_front_tab_and_the_one_left_last_are_never_unloaded():
    tabs = {"front": {"mb": 200, "seen": 0}, "last": {"mb": 200, "seen": 9},
            "a": {"mb": 1, "seen": 3}}
    assert _run_budget(tabs, "front", 150) == ["a"]


def test_under_the_total_nothing_is_unloaded():
    tabs = {"front": {"mb": 10, "seen": 0}, "a": {"mb": 10, "seen": 3},
            "b": {"mb": 10, "seen": 1}}
    assert _run_budget(tabs, "front", 150) == []


def test_images_off_is_a_level_with_load_buttons():
    src = _app()
    assert "return (JVQ_CAP[v]||v==='off')?v:'medium';" in lift_fn(
        src, "jvqLevel")
    want = lift_fn(src, "jvqWant")
    assert "if(!jvqLoadedHere(img,k)) return 'off';" in want
    # a figure's own Quality wins over Off
    assert want.index("if(JVQ_CAP[own]) return own;") < want.index("'off'")
    ap = lift_fn(src, "jvqApply")
    assert "img.setAttribute('src',jvqBlank(dim));" in ap
    assert "if(!img.hasAttribute('data-jvsrc')) img.setAttribute(" \
        "'data-jvsrc',orig);" in ap
    mark = lift_fn(src, "jvqOffMark")
    assert "'Load picture'" in mark and "'Load all in this notebook'" in mark
    assert "if(bar&&bar.__img===img) return;" in mark
    menu = lift_fn(src, "jvqLevelMenu")
    assert "go:function(){jvqSetLevel('off');}" in menu
    assert "Load every picture in this notebook" in menu
    assert "v==='off'?'Images: Off'" in lift_fn(src, "jvqPaintBtn")
    # with Off a figure is emptied as it is wired, not when near the screen
    assert "if(off){img.__jvqOn=true;jvqApply(img);return;}" in lift_fn(
        src, "jvqWatch")
    orig = lift_fn(src, "jvqOriginals")
    assert "$$('.jvq-load',node).forEach(function(b){b.remove();});" in orig
    assert ".figframe.jvq-off{position:relative;}" in assets.app_css()
