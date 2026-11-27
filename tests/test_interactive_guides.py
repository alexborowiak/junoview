"""Interactive guides: a sign and an arrow at the next thing to click.

A guide is named in three places: the editor part that runs it
(js/deck/67-interactive-guides.js), the menu on Home and in Help (app.js
GUIDE_MENU) and the builder of its example (tools/showcase_deck.py GUIDES).
These check the three agree, that the example notebook carries what each
guide points at, and run the shipped stepping (done, passed over, handed
back) under the JS engine. tests/test_interactive_guides_in_a_browser.py
does each guide in a browser. (tests/test_guides_in_a_browser.py is about
the other guides, the lines objects snap to.)
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn
from junoview.notebook.deck_schema import validate_deck

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "example_climate_analysis.ipynb"
#: (guide, what the menu says, its example)
GUIDES = [("styles", "Style system", "Style system guide"),
          ("code", "Runnable code", "Runnable code guide"),
          ("link", "Link two pictures", "Linked pictures guide"),
          ("linktext", "Link text styles", "Linked text guide")]


def _part() -> str:
    return assets.load("js/deck/67-interactive-guides.js")


def _decks() -> dict[str, dict]:
    nb = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return {d["name"]: d for d in nb["metadata"]["semantic"]["presentations"]}


def test_the_part_is_in_the_editor_and_booted():
    parts = list(assets.DECK_PARTS)
    assert parts.index("66-live") < parts.index("67-interactive-guides") \
        < parts.index("99-boot")
    assert "\n  gdBoot();" in assets.load("js/deck/99-boot.js")
    boot = lift_fn(_part(), "gdBoot")
    for hook in ("guideStart=gdStart", "guideStop=gdStop", "guides=",
                 "guideState="):
        assert "window.SemApp." + hook in boot, hook


def test_the_three_lists_name_the_same_guides():
    part = _part()
    in_part = re.findall(r"\{id:'(\w+)',name:'([^']+)',deck:'([^']+)'", part)
    assert in_part == GUIDES
    app = assets.app_js()
    menu = app[app.index("  var GUIDE_MENU=["):]
    menu = menu[:menu.index("];")]
    rows = re.findall(r"\['(\w+)','([^']+)','(\w+)','([^']+)',", menu)
    assert [(g, said, deck) for g, deck, _, said in rows] == GUIDES
    spec = importlib.util.spec_from_file_location(
        "showcase_deck", ROOT / "tools" / "showcase_deck.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["showcase_deck"] = mod
    try:
        spec.loader.exec_module(mod)
        assert mod.GUIDES == [(deck, g) for g, _, deck in GUIDES]
    finally:
        sys.modules.pop("showcase_deck", None)


def test_every_sign_is_short_and_ends_without_a_full_stop():
    part = _part()
    said = re.findall(r"\b(?:say|sub|end):'([^']+)'", part)
    assert len(said) >= 20
    for s in said:
        assert len(s) <= 40 and not s.endswith("."), s


def test_the_notebook_carries_each_guides_example():
    decks = _decks()
    for _, _, name in GUIDES:
        d = decks[name]
        assert [p for p in validate_deck([d]) if p.level == "error"] == []
        for s in d["slides"]:
            assert s.get("layout") and s.get("sid"), (name, s)
            assert all(a.get("oid") for a in s["annots"]), (name, s["sid"])
    # every object a guide looks for by name is on its example's first
    # slide
    part = _part()
    for guide, names in [("link", ["Big picture", "Small picture"]),
                         ("linktext", ["First label", "Second label"])]:
        deck = decks[[d for g, _, d in GUIDES if g == guide][0]]
        on_slide = [a.get("name") for a in deck["slides"][0]["annots"]]
        for n in names:
            assert f"'{n}'" in part and n in on_slide, n


def test_the_style_systems_example_has_one_heading_that_differs():
    d = _decks()["Style system guide"]
    heads = [a for s in d["slides"] for a in s["annots"]
             if a.get("style") == "h1"]
    assert len(heads) == 3 and len(d["slides"]) == 3
    std = d["styles"]["h1"]["size"]
    assert [h["size"] == std for h in heads] == [False, True, True]
    assert heads[0]["color"] != heads[1]["color"]


def test_the_code_example_opens_on_a_slide_with_no_code():
    d = _decks()["Runnable code guide"]
    kinds = [[a["k"] for a in s["annots"]] for s in d["slides"]]
    assert kinds[0] == ["text"] and "code" in kinds[1]
    assert d.get("cbLive") == 1


def test_the_link_examples_start_unlinked_and_unlike():
    decks = _decks()
    pics = {a["name"]: a for a in
            decks["Linked pictures guide"]["slides"][0]["annots"]
            if a.get("name")}
    big, small = pics["Big picture"], pics["Small picture"]
    assert big["k"] == small["k"] == "cell" and big["w"] > small["w"] * 1.5
    # one shape, so linking their sizes distorts neither
    assert abs(big["w"] / big["h"] - small["w"] / small["h"]) < 0.01
    labels = {a["name"]: a for a in
              decks["Linked text guide"]["slides"][0]["annots"]
              if a.get("name")}
    one, two = labels["First label"], labels["Second label"]
    assert (one["size"], one["color"]) != (two["size"], two["color"])
    assert not one.get("b") and not two.get("b")
    for a in (big, small, one, two):
        assert not a.get("lnk") and not a.get("lid")


def test_home_and_help_each_have_the_door():
    page = assets.load("html/page.html")
    links = page[page.index('class="welcome-links"'):]
    links = links[:links.index("</div>")]
    assert links.index('id="welcome-tour"') < links.index(
        'id="welcome-guides-wrap" hidden') < links.index('id="welcome-help"')
    assert 'id="welcome-gdmenu" role="menu"' in links
    head = page[page.index('class="help-head"'):]
    head = head[:head.index('class="help-body"')]
    assert 'id="help-guides-wrap" hidden' in head
    assert 'id="help-gdmenu" role="menu"' in head
    assert "Interactive guides" in head and "Interactive guides" in links
    app = assets.app_js()
    fill = lift_fn(app, "guideMenu")
    # only the guides this build's example carries are listed
    assert "if(decks.indexOf(g[1])<0) return;" in fill
    assert "wrap.hidden=!menu.firstChild;" in fill
    assert "jvDeck.then(function(){" in fill
    assert "if(APP.guideStart) APP.guideStart(g[0]);" in fill
    assert "    guideMenu($('#welcome-guides-wrap'),$('#welcome-guides')," in app
    assert "    guideMenu($('#help-guides-wrap'),$('#help-guides')," in app


def test_a_guide_starts_on_its_example_as_it_ships():
    start = lift_fn(_part(), "gdStart")
    # what an earlier go changed is let go before the example opens
    assert start.index("draftDel(g.deck);") < start.index("location.hash=")
    assert "dgClose();overlayCloseAll();" in start
    assert "location.hash='#/pres/'+encodeURIComponent(g.deck);" in start


# ---- the stepping, run ------------------------------------------------

PRELUDE = """
var world={},drawn=[],ended=false,stopped=false;
var gdRun=null;
function $(){return null;}
function gdHere(){return true;}
function gdDraw(fresh){
  if(!fresh) return;
  drawn.push(gdRun.guide.steps[gdRun.i].say);gdRun.sign=1;}
function gdEnd(){ended=true;gdRun.ended=true;}
function gdStop(){stopped=true;}
var G={name:'Test',steps:[
  {say:'tab',opt:1,done:function(){return !!world.tab;}},
  {say:'open',needs:function(){return !!world.tab;},
   done:function(){return !!world.open;}},
  {say:'grow',needs:function(){return !!world.open;},
   enter:function(m){m.size=world.size;},
   done:function(m){return world.size>m.size;}},
  {say:'close',done:function(){return !world.open;}}]};
"""

SCENARIO = """
var got={};
world={tab:true,open:false,size:5};
gdRun={guide:G,i:0,m:{},key:'',sign:null,ended:false};
gdEnter(0);
got.count0=gdCount(G,0);
/* the tab is showing: that step is passed over */
gdTick();got.passed=gdRun.i;got.count1=gdCount(G,1);
gdTick();got.waits=gdRun.i;
world.open=true;gdTick();got.opened=gdRun.i;
/* the size it was when the step began is what it is measured against */
gdTick();got.notYet=gdRun.i;
/* what the step needs has gone: back to the step that brings it */
world.open=false;gdTick();got.back=gdRun.i;
world.open=true;gdTick();
world.size=6;gdTick();got.grown=gdRun.i;got.count3=gdCount(G,3);
gdTick();got.atClose=[gdRun.i,ended];
world.open=false;gdTick();got.end=ended;
got.drawn=drawn;
console.log(JSON.stringify(got));
"""


def test_a_step_is_done_passed_over_or_handed_back():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    part = _part()
    body = "\n".join([PRELUDE] + [lift_fn(part, f) for f in
                                  ("gdEnter", "gdTick", "gdCount")]
                     + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    got = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("{")][-1])
    assert got["passed"] == 1 and got["waits"] == 1
    assert got["opened"] == 2 and got["notYet"] == 2
    assert got["back"] == 1 and got["grown"] == 3
    assert got["atClose"] == [3, False] and got["end"] is True
    # the step usually done already is not counted
    assert (got["count0"], got["count1"], got["count3"]) == (
        "1 of 3", "1 of 3", "3 of 3")
    assert got["drawn"] == ["tab", "open", "grow", "open", "grow", "close"]
