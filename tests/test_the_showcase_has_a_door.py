"""The feature showcase, and the door to it.

An example presentation shows the features. It rides in the example
notebook's metadata (what the live site's Home opens as "Example"), and
Home's Showcase link is its address, #/pres/<name>, which the router
answers by opening the example first when no tab holds the deck yet.

These run the shipped router branch (applyHash with exampleCarries) under
the JS engine, check the build tells the page which decks the example
carries, and check the deck the notebook ships opens clean and is the one
tools/showcase_deck.py builds.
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
from junoview.web import _example_decks

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "example_climate_analysis.ipynb"
SHOWCASE = "Junoview showcase"
CODE = "Runnable code"
#: the examples the menu lists, as tools/showcase_deck.py EXAMPLES names
#: them
EXAMPLES = [("Overview", "Overview"), (SHOWCASE, "Showcase"),
            (CODE, "Runnable code"), ("Animation", "Animation"),
            ("Typewriter and highlight", "Typewriter and highlight"),
            ("Projects", "Projects"), ("Logbooks", "Logbooks"),
            ("Notes", "Notes"), ("Starboards", "Starboards"),
            ("Layers", "Layers"),
            ("Refreshing figures", "Refreshing figures")]
#: the interactive guides' examples ride after them
#: (tests/test_interactive_guides.py)
GUIDE_DECKS = ["Style system guide", "Runnable code guide",
               "Linked pictures guide", "Linked text guide"]


def _decks() -> list[dict]:
    nb = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return nb["metadata"]["semantic"]["presentations"]


# ---- the build tells the page what the example carries --------------

def test_the_build_lists_the_examples_decks_and_only_decks():
    def nb(pres):
        return json.dumps({"cells": [], "metadata": {"semantic": {
            "presentations": pres}}})
    assert _example_decks(EXAMPLE.read_text(encoding="utf-8")) == [
        SHOWCASE, "Showcase part: what the notebook found",
        *[name for name, _ in EXAMPLES if name != SHOWCASE], *GUIDE_DECKS]
    assert _example_decks(nb([
        {"name": "talk", "slides": [{"layout": "blank"}]},
        {"name": "a view", "kind": "view", "nb": "x"},
        {"name": "a collection", "kind": "collection", "items": []}])) \
        == ["talk"]
    assert _example_decks(json.dumps({"cells": [], "metadata": {}})) == []
    assert _example_decks("not a notebook") == []


# ---- the router opens the example for one of its decks ---------------

PRELUDE = """
var EX='example_climate_analysis.ipynb';
var APP={mode:'web',shells:{},order:[],
  web:{pre:{}},
  deckState:function(){return null;},
  deckOpen:function(n){return !!APP.shells.example_climate_analysis
    &&n==='Junoview showcase';},
  draftsPending:function(){return false;}};
APP.web.pre[EX]={shell:'x.html',stem:'example_climate_analysis',
  decks:['Junoview showcase']};
var jvDeck={pending:function(){return false;}};
var pendingRoute=null,routeWaits=false,atHome=true;
var opened=[],stamped=0;
function webOpenUrl(u,s){opened.push([u,s]);}
function updateHash(){stamped++;}
function goHome(){}
function activate(){}
/* A sleeping tab woken behind; `wakeAns` is what its wake answers */
var woke=[],wakeAns='x',fronted=0;
function napWake(s,b){woke.push([s,b]);return Promise.resolve(wakeAns);}
function routeFront(){fronted++;}
"""

SCENARIO = """
var got={};
/* the address before the example is open: open it, wait for it */
applyHash('#/pres/Junoview%20showcase/s3');
got.first=[opened.slice(),pendingRoute,routeWaits,stamped];
/* its shell arrives (the sem:shell retry): the deck opens, nothing else */
APP.shells.example_climate_analysis={};
applyHash(pendingRoute);
got.retry=[opened.length,routeWaits,stamped];
/* a name the example does not carry is not the example's to open */
APP.shells={};opened=[];stamped=0;
applyHash('#/pres/Someone%20else');
got.other=[opened.length,stamped];
/* with the example open, a name it turns out not to hold falls through:
   no second open, no loop */
APP.shells.example_climate_analysis={};stamped=0;
APP.deckOpen=function(){return false;};
applyHash('#/pres/Junoview%20showcase');
got.noLoop=[opened.length,stamped];
/* only the web build has a bundled example */
APP.shells={};APP.mode='app';opened=[];
applyHash('#/pres/Junoview%20showcase');
got.app=opened.length;
console.log(JSON.stringify(got));
"""


ROUTER = ("routeParse", "examplePre", "exampleCarries", "napDeckNames",
          "napCarrying", "applyHash")


def _run(scenario=None):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.app_js()
    body = "\n".join([PRELUDE] + [lift_fn(src, f) for f in ROUTER]
                     + [scenario or SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_an_address_for_the_examples_deck_opens_the_example_first():
    got = _run()
    assert got["first"] == [[["example_climate_analysis.ipynb", True]],
                            "#/pres/Junoview%20showcase/s3", True, 0]
    assert got["retry"] == [1, False, 0]


def test_any_other_address_falls_through_and_nothing_loops():
    got = _run()
    assert got["other"] == [0, 1]
    assert got["noLoop"] == [0, 1]
    assert got["app"] == 0


# ---- A refresh brings the tabs back asleep ----------------------------

ASLEEP = """
var got={};
/* "A newer Junoview is available -> Reload": the example came back asleep
   (napRestore), so its decks are not listed and deckOpen says no */
APP.deckOpen=function(){return false;};
APP.order=['example_climate_analysis'];
APP.shells.example_climate_analysis={asleep:true,data:{items:[]}};
applyHash('#/pres/Junoview%20showcase/s3');
got.example=[woke.slice(),pendingRoute,routeWaits,stamped,opened.length];
/* a notebook of the owner's, its decks from the refresh's record */
woke=[];pendingRoute=null;routeWaits=false;
APP.order=['a','talks'];
APP.shells={a:{asleep:true,data:{items:[]}},
  talks:{asleep:true,napDecks:['Group talk'],data:{items:[]}}};
applyHash('#/pres/Group%20talk');
got.own=[woke.slice(),routeWaits,stamped];
/* awake, a notebook's decks are its page's own */
APP.shells.talks={data:{presentations:[{name:'Group talk'}]}};
got.names=napDeckNames('talks');
got.awake=napCarrying('Group talk');
/* a name no sleeping tab carries falls through as before */
woke=[];stamped=0;pendingRoute=null;routeWaits=false;
applyHash('#/pres/Nobody');
got.none=[woke.length,stamped,routeWaits];
/* a wake that fails (offline) lets the route go: never an empty page */
APP.shells={talks:{asleep:true,napDecks:['Group talk'],data:{items:[]}}};
APP.order=['talks'];
wakeAns='';stamped=0;fronted=0;
applyHash('#/pres/Group%20talk');
setTimeout(function(){
  got.failed=[pendingRoute,routeWaits,stamped,fronted];
  console.log(JSON.stringify(got));
},0);
"""


def test_a_refresh_reopens_the_deck_a_sleeping_tab_carries():
    got = _run(ASLEEP)
    # the example, asleep: woken behind, the route held, not rewritten
    assert got["example"] == [[["example_climate_analysis", True]],
                              "#/pres/Junoview%20showcase/s3", True, 0, 0]
    assert got["own"] == [[["talks", True]], True, 0]
    assert got["names"] == ["Group talk"]
    assert got["awake"] == ""
    assert got["none"] == [0, 1, False]
    assert got["failed"] == [None, False, 1, 1]


def test_the_refresh_record_keeps_each_tabs_deck_names():
    src = assets.app_js()
    keep = lift_fn(src, "napKeep")
    assert "t.decks=dn" in keep and "napDeckNames(s)" in keep
    reg = lift_fn(src, "napRegister")
    assert "sh.napDecks=dks" in reg


def test_homes_showcase_link_is_the_decks_address():
    page = assets.load("html/page.html")
    # a button on Home's Presentations side: Example presentation, a menu
    # whose first entry is the showcase
    assert ('<span class="wj-exwrap" id="welcome-showcase-wrap" hidden\n'
            '              ><button class="wj-new" id="welcome-examples"' in page)
    side = page[page.index('id="wj-pres"'):page.index('id="wj-nb"')]
    assert 'id="welcome-showcase"' in side
    src = assets.app_js()
    wire = src[src.index("var showLink=$('#welcome-showcase')"):]
    assert ("showLink.href='#/pres/'+encodeURIComponent(showPre.decks[0]);"
            in wire[:400])
    # shown only where the build's example carries a deck
    assert "var show=$('#welcome-showcase-wrap'),showPre=examplePre();" in src


def test_example_presentation_is_a_menu_of_the_examples():
    """One button, worded and with an icon, opens a menu of links to each
    example's address: a showcase presentation, a code cell one, Animation,
    Typewriter and highlight, Layers, Multiple presentations, Overview and
    Refreshing figures."""
    page = assets.load("html/page.html")
    wrap = page[page.index('id="welcome-showcase-wrap"'):]
    wrap = wrap[:wrap.index("</span></span>")]
    btn = wrap[wrap.index('id="welcome-examples"'):wrap.index("</button>")]
    assert 'aria-haspopup="menu"' in btn and 'aria-expanded="false"' in btn
    assert 'data-ic="present"' in btn and "Example presentation" in btn
    menu = wrap[wrap.index('id="welcome-exmenu"'):]
    assert 'role="menu" hidden' in menu
    # an entry for every example the builder makes, in its order, each a
    # link worded and iconned, named for its deck; all but the showcase
    # hidden until the build's example has that deck
    entries = re.findall(r'<a\s+class="wj-exitem"(.*?)</a>', menu, re.S)
    decks = [re.search(r'data-deck="([^"]+)"', e).group(1) for e in entries]
    assert decks == [name for name, _ in EXAMPLES]
    for e, (_, label) in zip(entries, EXAMPLES, strict=True):
        assert 'role="menuitem"' in e and "data-ic=" in e, e
        assert e.rstrip().endswith(label), e
        assert ('id="welcome-showcase"' in e) != (" hidden" in e), e
    src = assets.app_js()
    wire = src[src.index("document.querySelectorAll('#welcome-exmenu "
                         ".wj-exitem[data-deck]')"):]
    wire = wire[:wire.index("})();") + 5]
    assert "showPre.decks.indexOf(nm)>=0" in wire
    assert "if(has) a.href='#/pres/'+encodeURIComponent(nm);" in wire
    assert "a.hidden=!has;" in wire
    # the menu opens on the button, and closes on a choice, a click outside
    # and Escape (homeMenu, shared by All's New and Open menus)
    assert "    homeMenu($('#welcome-examples'),$('#welcome-exmenu'));" in src
    menu = src[src.index("  function homeMenu(btn,menu){"):]
    menu = menu[:menu.index("\n  }\n")]
    for said in ("menu.hidden=!open;", "if(e.target.closest('.wj-exitem')) shut();",
                 "if(!menu.hidden&&!menu.contains(e.target)) shut();",
                 "if(e.key==='Escape'&&!menu.hidden){shut();btn.focus();}"):
        assert said in menu, said


def test_the_runnable_code_example_opens_clean_and_runs():
    """Runnable code on every slide but the one about where it comes from,
    no output stored (each slide is the reader's to run), Type while
    presenting on, one box that runs as an animation step, and every slide
    says what to click with an arrow to it. It opens on print('Hello
    world') and "Click here to run" with an arrow to Run."""
    deck = [d for d in _decks() if d["name"] == CODE][0]
    assert [p for p in validate_deck([deck]) if p.level == "error"] == []
    assert deck.get("cbLive") == 1
    boxes = [a for s in deck["slides"] for a in s["annots"]
             if a.get("k") == "code"]
    assert len(boxes) >= 9
    assert all(b.get("run") == 1 and not b.get("out") for b in boxes)
    assert {b["lang"] for b in boxes} == {"python", "javascript", "r"}
    assert [b["focus"] for b in boxes if b.get("focus")] == [
        {"at": 0, "fx": "run"}]
    # the first slide: print('Hello world'), big, and "Click here to run"
    first = deck["slides"][0]["annots"]
    assert [a["k"] for a in first] == ["code", "text", "arrow"]
    assert first[0]["size"] >= 4.5
    assert first[0]["text"] == "print('Hello world')"
    assert first[1]["text"] == "Click here to run"
    for s in deck["slides"]:
        kinds = [a["k"] for a in s["annots"]]
        assert "arrow" in kinds, s["sid"]
        assert any(a.get("name") == "Note" for a in s["annots"]), s["sid"]
    no_code = [s["sid"] for s in deck["slides"]
               if not any(a["k"] == "code" for a in s["annots"])]
    assert no_code == ["rc-s08"]


def test_every_example_stays_on_its_slides():
    """Each example the menu lists is in the notebook, opens clean, and
    keeps its arrows and pictures on the page (a picture is never taller
    than the room under its heading)."""
    by_name = {d["name"]: d for d in _decks()}
    for name, _ in EXAMPLES:
        assert name in by_name, name
        d = by_name[name]
        assert [p for p in validate_deck([d]) if p.level == "error"] == []
        for s in d["slides"]:
            for a in s["annots"]:
                if a["k"] == "arrow":
                    for v in (a["x1"], a["y1"], a["x2"], a["y2"]):
                        assert 0 <= v <= 100, (name, s["sid"], a)
                if a["k"] == "image":
                    assert a["y"] + a["h"] <= 96.01, (name, s["sid"])
                    assert a["x"] >= 0 and a["x"] + a["w"] <= 100, (
                        name, s["sid"])


# ---- the deck the example ships ---------------------------------------

def test_the_showcase_opens_clean():
    """Every slide named and every object named: a deck without them is
    given them when it opens, which is an edit, and the showcase would
    read "unsaved" the moment anybody looked at it."""
    decks = _decks()
    assert [d["name"] for d in decks][0] == SHOWCASE
    assert [p for p in validate_deck(decks) if p.level == "error"] == []
    for d in decks:
        for s in d["slides"]:
            assert s.get("layout") and s.get("sid"), s
            for a in s.get("annots", []):
                assert a.get("oid"), (s["sid"], a.get("k"))
    show = decks[0]
    # its figures are this notebook's own cards, as live links
    refs = {a["ref"] for s in show["slides"] for a in s.get("annots", [])
            if a.get("k") == "cell"}
    assert refs and refs <= set(show["live"])
    assert all(r.startswith("example_climate_analysis::") for r in refs)
    # the screenshots ride inside it, as WebP
    pics = [a["src"] for s in show["slides"] for a in s.get("annots", [])
            if a.get("k") == "image"]
    assert len(pics) >= 10
    assert all(p.startswith("data:image/webp;base64,") for p in pics)


def test_every_slide_names_its_feature_and_its_door():
    show = _decks()[0]
    for s in show["slides"][1:-1]:
        if s.get("lk"):            # the part's own slides
            continue
        names = [a.get("name") for a in s["annots"]]
        assert "Feature" in names and "How" in names, s["sid"]


def test_the_notebook_holds_what_the_builder_builds():
    """tools/showcase_deck.py is the source; the notebook is its output.
    An edit to one without the other shows up here."""
    pytest.importorskip("PIL")
    spec = importlib.util.spec_from_file_location(
        "showcase_deck", ROOT / "tools" / "showcase_deck.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["showcase_deck"] = mod
    try:
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "nb.ipynb"
            assert mod.main(["-o", str(out)]) == 0
            assert out.read_bytes() == EXAMPLE.read_bytes()
    finally:
        sys.modules.pop("showcase_deck", None)


def test_the_builder_runs_as_a_script():
    pytest.importorskip("PIL")
    r = subprocess.run([sys.executable, str(ROOT / "tools" /
                                            "showcase_deck.py"), "--help"],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "--out" in r.stdout
