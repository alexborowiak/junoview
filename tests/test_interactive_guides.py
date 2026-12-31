"""Interactive guides: a sign and an arrow at the next thing to click.

A guide is named in two places: the editor part that runs it
(js/deck/67-interactive-guides.js GUIDES) and the list that offers it
(app.js GUIDE_MENU), opened on each kind's side of Home, beside the
editor's Search and in Help. A guide runs in the file that is open, and
with none of its kind open it makes a practice file, which stays off
every list and is written nowhere until it is changed after the guide.
These check the lists agree, the doors are where they belong and the
practice file is kept out, and run the shipped stepping and the practice
file's rules under the JS engine. tests/test_interactive_guides_in_a_browser.py
does guides in a browser. (tests/test_guides_in_a_browser.py is about the
other guides, the lines objects snap to.)
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn

#: (guide, kind, name), in the order the lists show them
GUIDES = [("tour-pres", "pres", "The basics"),
          ("styles", "pres", "Style system"),
          ("code", "pres", "Runnable code"),
          ("link", "pres", "Link two pictures"),
          ("linktext", "pres", "Link text styles"),
          ("layers", "pres", "Layers"),
          ("clone", "pres", "Clones"),
          ("anim", "pres", "Animation"),
          ("story", "pres", "The Story"),
          ("versions", "pres", "Slide versions"),
          ("history", "pres", "History"),
          ("scroll", "pres", "Scroll view"),
          ("tour-log", "log", "The basics"),
          ("proof", "log", "Proofread"),
          ("track", "log", "Track changes"),
          ("contents", "log", "Contents"),
          ("focus", "log", "Focus"),
          ("tour-star", "star", "The basics"),
          ("start", "star", "Starting point"),
          ("notes", "notes", "Notes"),
          ("project", "proj", "Projects")]


def _part() -> str:
    return assets.load("js/deck/67-interactive-guides.js")


def _run(body: str) -> dict:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_the_part_is_in_the_editor_and_booted():
    parts = list(assets.DECK_PARTS)
    assert parts.index("66-live") < parts.index("67-interactive-guides") \
        < parts.index("99-boot")
    assert "\n  gdBoot();" in assets.load("js/deck/99-boot.js")
    boot = lift_fn(_part(), "gdBoot")
    for hook in ("guideStart=gdStart", "guideStop=gdStop", "guides=",
                 "guideState=", "guideKind="):
        assert "window.SemApp." + hook in boot, hook
    # the editor's own door, beside Search, opens this kind's list
    assert "var b=$('#rbn-guides');" in boot and "gdListOpen();" in boot


def test_the_two_lists_name_the_same_guides():
    in_part = re.findall(r"\{id:'([\w-]+)',kind:'(\w+)',name:'([^']+)'",
                         _part())
    assert in_part == GUIDES
    app = assets.app_js()
    menu = app[app.index("  var GUIDE_MENU=["):]
    menu = menu[:menu.index("]];")]
    rows = re.findall(r"\['([\w-]+)','(\w+)','(\w+)','([^']+)',", menu)
    assert [(g, k, n) for g, k, _, n in rows] == GUIDES


def test_each_kind_starts_with_its_basics():
    part = _part()
    for kind in ("pres", "log", "star"):
        first = [g for g, k, _ in GUIDES if k == kind][0]
        assert first == "tour-" + kind
        assert f"{{id:'{first}',kind:'{kind}',name:'The basics',tour:1," \
            in part
    # the basics end on a choice: the guides to what is different, or Skip
    end = lift_fn(part, "gdEnd")
    assert "'Show me what Junoview does differently'" in end
    assert "function(){gdStop();gdListOpen();}" in end
    assert "foot.appendChild(gdButton('gd-stop','gd-done','Skip',gdStop));" \
        in end


def test_every_sign_is_short_and_ends_without_a_full_stop():
    said = re.findall(r"\b(?:say|sub|end):'([^']+)'", _part())
    assert len(said) >= 60
    for s in said:
        assert len(s) <= 40 and not s.endswith("."), s


def test_the_doors_are_on_each_side_beside_search_and_in_help():
    page = assets.load("html/page.html")
    links = page[page.index('class="welcome-links"'):]
    links = links[:links.index("</div>")]
    # the links under the version have no tour and no guides
    for gone in ("welcome-tour", "welcome-guides"):
        assert f'id="{gone}"' not in links, gone
    for sel, ic in (("welcome-help", "info"), ("welcome-full", "expand"),
                    ("welcome-install", "download")):
        at = links.index(f'id="{sel}"')
        assert f'<i data-ic="{ic}"></i>' in links[at:links.index("</a>", at)]
    # right after the line that says what the kind is for
    row = page[page.index('<div class="wj-introrow">'):]
    row = row[:row.index("</div>")]
    assert row.index('id="wj-pres-intro"') < row.index('id="welcome-guides"')
    assert "Interactive guides</button>" in row
    head = page[page.index('class="help-head"'):]
    head = head[:head.index('class="help-body"')]
    assert 'id="help-guides"' in head and "Interactive guides" in head
    deck = assets.load("html/deck.html")
    after = deck[deck.index('id="rbn-search-adv"'):]
    after = after[after.index("</span>"):]
    assert after.index('id="rbn-guides"') < after.index('id="deck-status"')
    app = assets.app_js()
    assert "guidePanel(wGd,sd==='log'?'log':sd==='star'?'star':'pres');" \
        in app
    assert "guidePanel(hGd,(APP.guideKind&&APP.guideKind())||'pres');" in app
    panel = lift_fn(app, "guidePanel")
    assert "var rows=GUIDE_MENU.filter(function(g){return g[1]===kind;});" \
        in panel
    assert "if(APP.guideStart) APP.guideStart(g[0]);" in panel


def test_the_presentations_line_is_about_presentations():
    app = assets.app_js()
    assert "intro:'Make slides and posters, and present them.'}" in app
    assert "Build slides and posters" not in app
    assert "Build slides and posters" not in assets.load("html/page.html")


def test_a_guide_runs_in_the_file_that_is_open():
    start = lift_fn(_part(), "gdStart")
    # a file of its kind being edited: a practice slide in it; otherwise a
    # practice file of its own. Never an example from the notebook.
    assert "if(g.practice&&!gdScratchHeld()) practice=gdPracticeAdd(g);" \
        in start
    assert "} else gdScratchOpen(g);" in start
    assert "location.hash" not in start
    add = lift_fn(_part(), "gdPracticeAdd")
    assert "pres.slides.splice(cur+1,0,s);" in add
    drop = lift_fn(_part(), "gdPracticeDrop")
    # it goes when the guide ends, with any versions made of it
    assert "var ar=i<0?null:altRun(i),at=ar?ar.at:i,n=ar?ar.n:1;" in drop
    stop = lift_fn(_part(), "gdStop")
    assert "if(run.practice&&!run.keep) gdPracticeDrop(run);" in stop


def test_a_practice_file_is_kept_out_of_lists_and_saves():
    decks = assets.load("js/deck/10-decks.js")
    note = lift_fn(decks, "notePresentationOpen")
    assert ("if(typeof gdScratchIs==='function'&&gdScratchIs(name)){\n"
            "      noteSessionOpen(name);return;}") in note
    assert "&&!(typeof gdScratchIs==='function'&&gdScratchIs(nm))" in \
        lift_fn(decks, "draftNames")
    assert "if(typeof gdScratchEdit==='function') gdScratchEdit(quiet);" in \
        lift_fn(decks, "markDirty")
    saving = assets.load("js/deck/60-saving-and-export.js")
    assert ("if(typeof gdScratchHeld==='function'&&gdScratchHeld()){\n"
            "      cancelAutosave();renderAutoTick();return;") in \
        lift_fn(saving, "scheduleAutosave")
    assert "if(typeof gdScratchHeld==='function'&&gdScratchHeld()) return '';" \
        in lift_fn(saving, "deckUnsavedWhere")
    guard = lift_fn(saving, "closeGuard")
    assert "closeDropChanges();\n      return Promise.resolve(true);" in guard
    assert "if(typeof gdScratchKeep==='function') gdScratchKeep();" in saving
    assert "return Promise.resolve(false);" in lift_fn(
        assets.load("js/deck/45-images.js"), "snapTake")


def test_the_basics_play_the_first_time_a_kind_is_opened():
    part = _part()
    first = lift_fn(part, "gdFirstUse")
    assert "localStorage.getItem(gdFirstKey(kind))" in first
    assert "localStorage.getItem('plotline-tour-editor')" in first
    # not over a new file's own question, and seen once it has begun
    assert "if($('#ask-dlg:not([hidden])')){" in first
    assert "gdFirstSeen(g.kind);" in lift_fn(part, "gdBegin")
    assert "return 'junoview:guide-first-'+kind;" in lift_fn(part,
                                                              "gdFirstKey")
    assert "if(typeof gdFirstUse==='function') gdFirstUse(m||'view');" in \
        assets.load("js/deck/55-sections-and-strip.js")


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
  {say:'press',click:1},
  {say:'read',next:1},
  {say:'close',done:function(){return !world.open;}}]};
"""

SCENARIO = """
var got={};
world={tab:true,open:false,size:5};
gdRun={guide:G,i:0,m:{},key:'',sign:null,ended:false,down:false};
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
world.size=6;gdTick();got.grown=gdRun.i;
/* pressed: over once the button comes up */
gdRun.m.pressed=true;gdRun.down=true;gdTick();got.held=gdRun.i;
gdRun.down=false;gdTick();got.pressed=gdRun.i;
gdTick();got.unread=gdRun.i;
gdRun.m.next=true;gdTick();got.read=gdRun.i;got.count5=gdCount(G,5);
gdTick();got.atClose=[gdRun.i,ended];
world.open=false;gdTick();got.end=ended;
got.drawn=drawn;
console.log(JSON.stringify(got));
"""


def test_a_step_is_done_passed_over_or_handed_back():
    part = _part()
    got = _run("\n".join([PRELUDE] + [lift_fn(part, f) for f in
                                      ("gdEnter", "gdTick", "gdCount",
                                       "gdDone")] + [SCENARIO]))
    assert got["passed"] == 1 and got["waits"] == 1
    assert got["opened"] == 2 and got["notYet"] == 2
    assert got["back"] == 1 and got["grown"] == 3
    assert got["held"] == 3 and got["pressed"] == 4
    assert got["unread"] == 4 and got["read"] == 5
    assert got["atClose"] == [5, False] and got["end"] is True
    # the step usually done already is not counted
    assert (got["count0"], got["count1"], got["count5"]) == (
        "1 of 5", "1 of 5", "5 of 5")
    assert got["drawn"] == ["tab", "open", "grow", "open", "grow", "press",
                            "read", "close"]


BACK = """
world={tab:true,open:true,size:5};
gdRun={guide:G,i:0,m:{},key:'',sign:null,ended:false,down:false};
var got=[0,1,2,3,4,5].map(function(i){gdRun.i=i;return gdBackTo(gdRun);});
console.log(JSON.stringify({back:got}));
"""


def test_back_goes_to_a_sign_that_waits_for_a_press_or_next():
    # a step done by something being so (the tab open, the size grown) is
    # passed over again, so Back never goes to it or past it; an opening
    # step already done is stepped past
    part = _part()
    got = _run("\n".join([PRELUDE] + [lift_fn(part, f) for f in
                                      ("gdBackTo", "gdDone")] + [BACK]))
    assert got["back"] == [-1, -1, -1, -1, 3, 4]


def test_a_guide_runs_on_a_file_that_is_on_screen():
    """With File control up, the file loaded under it is not on screen: a
    guide about slides opens its practice file, and one that is running is
    over when File control comes up. The Projects guide goes on there."""
    part = _part()
    got = _run("\n".join([lift_fn(part, f) for f in ("gdStart", "gdHere")]
                         + ["""
var deckEl={hidden:false},mode='edit',pres={name:'Talk',kind:'pres'},
  up='',did=[],gdWait=0,practised=false;
var G={slides:{kind:'pres',practice:1},log:{kind:'log',own:1},
  proj:{kind:'proj',practice:1,here:function(run){return !!run.proj;}}};
function gdFind(id){return G[id];}
function gdKindOf(p){return p.kind;}
function projUp(){return up;}
function gdStop(){}function dgClose(){}function overlayCloseAll(){}
function gdScratchHeld(){return false;}
function gdScratchOpen(){did.push('its own file');}
function gdPracticeAdd(){did.push('a slide here');return 's1';}
function gdBegin(){}
function start(id){did=[];gdStart(id);return did.join();}
function here(kind,proj){return gdHere({name:'Talk',practice:'',proj:proj,
  guide:G[kind]});}
var out={open:start('slides'),running:[here('slides'),here('proj')]};
up='files';
out.under=start('slides');out.over=[here('slides'),here('proj','P')];
up='page';out.page=here('slides');
console.log(JSON.stringify(out));
"""]))
    assert got == {"open": "a slide here", "running": [True, True],
                   "under": "its own file", "over": [False, True],
                   "page": False}


SCRATCH = """
var store={},noted=[],gdRun=null,pres=null;
var localStorage={getItem:function(k){return store[k]||null;},
  setItem:function(k,v){store[k]=String(v);}};
function notePresentationOpen(n){noted.push(n);}
var gdScratch={};
var got={};
pres={name:'Layers guide'};
gdScratch['Layers guide']='guide';gdScratchSave();
got.held=gdScratchHeld();
/* while its guide runs, an edit is the guide's */
gdRun={};gdScratchEdit(false);got.during=gdScratchHeld();
gdRun=null;gdScratchEdit(false);got.stillGuide=gdScratchHeld();
/* the guide over: a quiet change is not the user's, a real one is */
gdScratch['Layers guide']='done';
gdScratchEdit(true);got.quiet=gdScratchHeld();
gdScratchEdit(false);got.kept=!gdScratchHeld();got.noted=noted;
got.stored=JSON.parse(store['junoview:guide-practice']);
/* another, closed: gone, and nothing noted */
gdScratch['Contents guide']='done';gdScratchGone('Contents guide');
got.gone=!gdScratchIs('Contents guide');
got.other=gdScratchIs('presentation');
console.log(JSON.stringify(got));
"""


def test_a_practice_file_becomes_a_file_only_when_changed_after():
    part = _part()
    body = "\n".join(
        [lift_fn(part, f) for f in ("gdScratchSave", "gdScratchIs",
                                    "gdScratchHeld", "gdScratchKeep",
                                    "gdScratchEdit", "gdScratchGone")]
        + ["var GD_SCRATCH_KEY='junoview:guide-practice';", SCRATCH])
    got = _run(body)
    assert got["held"] is True
    assert got["during"] is True and got["stillGuide"] is True
    assert got["quiet"] is True
    assert got["kept"] is True and got["noted"] == ["Layers guide"]
    assert got["stored"] == {}
    assert got["gone"] is True and got["other"] is False


def test_a_practice_slide_is_never_saved_into_the_file():
    """the file on disk is not written while its practice slide is in it,
    and a file renamed or left has its guide ended first"""
    out = assets.load("js/deck/60-saving-and-export.js")
    auto = lift_fn(out, "scheduleAutosave")
    assert "if(typeof gdPracticeOn==='function'&&gdPracticeOn()){" in auto
    for fn, then in (("renamePresentation", "flushTextEdits();"),
                     ("deckLeaving", "deckLeft=")):
        body = lift_fn(out, fn)
        assert body.index("gdLeaving();") < body.index(then), fn
