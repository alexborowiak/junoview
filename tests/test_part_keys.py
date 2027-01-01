"""Left and Right between parts, and a part remembered while presenting.

By default, presenting a part starts at its beginning. While presenting,
the position within a part is remembered, so a wrong key does not send the
show back to the start.

partRunStep and a whole show of partJump (against stub runs and a stub
`go`) run under the JS engine; the key wiring is pinned as text.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node(src + "\n" + body)


# the talk's own slides 0-2, part A 3-5, part B 6-8
_RUNS = [{"id": "", "name": "", "at": 0, "n": 3, "part": False},
         {"id": "a", "name": "A", "at": 3, "n": 3, "part": True},
         {"id": "b", "name": "B", "at": 6, "n": 3, "part": True}]

_HARNESS = """
var pres={name:'Talk'},mode='view',cur=0,partShowAt={},went=[];
function shtRuns(){return RUNS;}
function slideSkipped(){return false;}
function nextShown(){return -1;}
function shtGo(k){went.push('tab:'+k);}
function go(n){cur=n;partShowNote();}
function $(){return null;}
""".replace("RUNS", json.dumps(_RUNS))

_FNS = ("shtTabs", "partRunStep", "partShowNote", "partShowReset",
        "partJump", "partGoTab", "partOwnBase", "deckShownName")


@needs_js
def test_the_run_before_or_after_the_one_on_screen():
    out = _run(("shtTabs", "partRunStep"), "var tabs=shtTabs(" + json.dumps(
        _RUNS) + ",4,'Talk');\nconsole.log(JSON.stringify(["
        "partRunStep(tabs,1).key,partRunStep(tabs,-1).key,"
        "partRunStep(shtTabs(" + json.dumps(_RUNS) + ",7,'Talk'),1),"
        "partRunStep(shtTabs(" + json.dumps(_RUNS) + ",0,'Talk'),-1)]));\n")
    # from A: B after it, the talk's own before; nothing past either end
    assert out == ["b", ":0", None, None]


@needs_js
def test_a_show_starts_each_part_at_its_start_and_a_wrong_key_loses_nothing():
    body = _HARNESS + """
var log=[];
cur=4;partShowReset();                       /* a show starts, in A */
partJump(1);log.push(cur);                   /* B, first time: its start */
go(7);                                       /* on into B */
partJump(-1);log.push(cur);                  /* back to A: where it was */
partJump(1);log.push(cur);                   /* B again: where it was */
partShowReset();                             /* a NEW show, standing in B */
partJump(-1);log.push(cur);                  /* A: its start again */
partJump(-1);log.push(cur);                  /* the talk's own: its start */
log.push(partJump(-1));                      /* nothing before the first */
console.log(JSON.stringify({log:log,went:went}));
"""
    out = _run(_FNS, body)
    assert out["log"] == [6, 4, 7, 3, 0, False]
    assert out["went"] == []


@needs_js
def test_in_the_editor_a_jump_is_a_tabs_click():
    out = _run(_FNS, _HARNESS + """
mode='edit';cur=4;
var r=partJump(1);
console.log(JSON.stringify({r:r,went:went,cur:cur,at:partShowAt}));
""")
    # the sheet tab's own button (back to where you left B)
    assert out == {"r": True, "went": ["tab:b"], "cur": 4, "at": {}}


@needs_js
def test_the_keys_are_the_parts_only_where_there_are_parts():
    def live(stored, parts):
        return _run(("partKeysMode", "partKeysOn", "partKeysLive"),
                    "var PART_KEYS_KEY='k';"
                    "var pres={name:'x'};function lsGet(){return "
                    + json.dumps(stored) + ";}\nfunction partIds(){return "
                    + json.dumps(parts) + ";}\nconsole.log(JSON.stringify("
                    "[partKeysLive()]));\n")[0]
    assert live("1", ["s1"]) is True
    assert live("1", []) is False      # a plain deck: nothing changes
    assert live("0", ["s1"]) is False  # off until you turn it on
    assert live(None, ["s1"]) is False
    assert live("shift", ["s1"]) is True


@needs_js
def test_which_key_jumps_in_each_of_the_three_ways():
    """One pure reading of a key, for every handler."""
    out = _run(("partKeyStep",), """
var R='ArrowRight',L='ArrowLeft',out={};
['off','arrows','shift'].forEach(function(how){
  out[how]=[partKeyStep(how,R,false,false,false),
            partKeyStep(how,L,false,false,false),
            partKeyStep(how,R,true,false,false),
            partKeyStep(how,L,true,false,false),
            partKeyStep(how,R,false,false,true),      /* across */
            partKeyStep(how,R,true,false,true),
            partKeyStep(how,R,true,true,false),       /* + Ctrl/Alt */
            partKeyStep(how,'ArrowDown',false,false,false),
            partKeyStep(how,'ArrowDown',true,false,false)];
});
console.log(JSON.stringify(out));
""")
    # off: nothing, ever
    assert out["off"] == [0, 0, 0, 0, 0, 0, 0, 0, 0]
    # Left and Right: bare jumps, Shift does not -- but where the slides run
    # across, bare Left and Right are theirs and the jump is on Shift
    assert out["arrows"] == [1, -1, 0, 0, 0, 1, 0, 0, 0]
    # Shift with them, everywhere; a bare arrow is always a slide's
    assert out["shift"] == [0, 0, 1, -1, 0, 1, 0, 0, 0]


@needs_js
def test_the_choice_is_stored_and_t655s_on_still_reads():
    out = _run(("partKeysMode",), """
var PART_KEYS_KEY='k',S={};
function lsGet(k){return S[k]===undefined?null:S[k];}
console.log(JSON.stringify(['1','arrows','shift','0',null,'x'].map(function(v){
  S.k=v;return partKeysMode();})));
""")
    assert out == ["arrows", "arrows", "shift", "off", "off", "off"]
    deck = _deck()
    st = lift_fn(deck, "partKeysSet")
    # true/false still mean on/off; '1' is still what on is stored as
    assert "if(how===true) how='arrows';" in st
    assert ("lsSet(PART_KEYS_KEY,how==='arrows'?'1':how==='shift'?'shift'"
            ":'0',true);") in st


def test_presenting_the_arrows_and_the_clicker_keys():
    deck = _deck()
    # the show's own key handler (55-sections-and-strip.js, view mode)
    i = deck.index("/* the space bar on a focused clip is play/pause, not next */")
    view = deck[i:deck.index("/* F5 — the PowerPoint convention", i)]
    # the one reading of a key, never across while presenting
    assert ("var pj=(typeof partKeyDir==='function')?partKeyDir(e,false):0;"
            in view)
    assert "typeof partKeysArrows==='function'&&partKeysArrows()" in view
    # only bare arrows: Shift+Up/Down fall through to the code trail
    assert "var pk=!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey" in view
    assert view.index("if(pj){e.preventDefault();partJump(pj);}") \
        < view.index("          scrollToTrace();")
    assert "else if(pk&&e.key==='ArrowDown'){e.preventDefault();advance();}" \
        in view
    assert "else if(pk&&e.key==='ArrowUp'){e.preventDefault();backStep();}" \
        in view
    # PageDown, PageUp and Space keep their branches, ahead of nothing pk
    # takes: the slide-stepping ones are unchanged
    assert ("else if(e.key==='ArrowRight'||e.key==='PageDown'\n"
            "         ||(e.key===' '&&tag!=='button')){e.preventDefault();"
            "advance();}") in view
    assert ("else if(e.key==='ArrowLeft'||e.key==='PageUp'\n"
            "         ||e.key==='Backspace'){\n"
            "        e.preventDefault();backStep();}") in view
    # Down and Up step only where there is no code to read under the slide
    step = view.index("if(e.key==='ArrowDown') advance(); else backStep();")
    assert "&&!stage.querySelector('.vtrace')" in view[step - 300:step]


def test_the_editor_walks_parts_with_nothing_selected():
    deck = _deck()
    nudge = deck.index("nudgeSel(e.key==='ArrowLeft'")
    branch = deck.index("else if(typeof partKeyJump==='function'", nudge)
    # after the selection's nudge and the slides' Up/Down walk
    walk = deck.index("&&(e.key==='ArrowDown'||e.key==='ArrowUp'", nudge)
    assert nudge < walk < branch
    # told whether the slides run across, and before the across walk, so a
    # key is a jump or a step, never both
    assert "partKeyJump(e,typeof svAcross==='function'&&svAcross())){}" \
        in deck[branch:branch + 200]
    across = deck.index("else if(typeof svArrowStep==='function'", branch)
    assert across - branch < 400
    jump = lift_fn(deck, "partKeyJump")
    assert "if(d&&partJump(d)) e.preventDefault();" in jump


def test_the_presenter_window_and_the_show_memory():
    deck = _deck()
    # the presenter window sends the parts' keys as a command of their own
    assert "send({jv:'cmd',do:'part',dir:pj});}" in deck
    pv = deck[deck.index("/* the part-jump keys, as in the show (Left and Right, or Shi"
                         "ft with"):]
    assert "partKeyDir(e,false)" in pv[:400]
    assert ("else if(msg.do==='part'&&(msg.dir===1||msg.dir===-1)) "
            "partJump(msg.dir);") in deck
    # every slide change presenting notes where the show stands (go(n);
    # "function go(" is several functions' name in the deck's one scope)
    g = deck.index("cur=Math.max(0,Math.min(pres.slides.length-1,n));")
    go = deck[g:g + 500]
    assert (go.index("if(cur===prev){autoArm();return;}")
            < go.index("partShowNote();"))
    # a show's start forgets the last show's places
    run = lift_fn(deck, "setUIModeRun")
    s = run.index("if(startingTalk){")
    assert "partShowReset();partKeysTitles();" in run[s:s + 400]


def test_the_switch_has_doors_where_parts_are():
    deck = _deck()
    # the lower slot is Zoom; Combine's Settings owns #pz-keys
    # (57e-presentations.js). Three radios, one per way
    boot = lift_fn(deck, "pzBoot")
    assert "tick('pz-keys-'+m,function(v){if(v) partKeysSet(m);});" in boot
    # only there: the Contents view shows no settings
    assert "function partKeysControl(" not in deck
    titles = lift_fn(deck, "partKeysTitles")
    assert "#deck-next" in titles and "Shift+↓" in titles
    # only Left and Right take Up and Down over
    assert "var live=partKeysArrows();" in titles


# ---- The parts in the Talk panel ----

_TALK = _HARNESS + """
var shown=[],binder='',REC=null;
function partIds(){return ['a','b'];}
function partKeysOn(){return false;}
function binderOn(){return binder;}
function binderRec(){return REC;}
function binderMemberHere(){return true;}
function binderShow(d,at){shown.push([d,at]);}
"""


@needs_js
def test_the_talk_panel_goes_to_a_part_where_the_show_left_it():
    out = _run(_FNS + ("partTalkTabs", "partTalkGo"), _TALK + """
cur=4;partShowReset();
var names=partTalkTabs().map(function(t){return t.name+(t.on?'*':'');});
partTalkGo('b');var first=cur;               /* B, first time: its start */
go(7);partTalkGo('a');var back=cur;          /* A: where it was left */
partTalkGo('a');                             /* the one on screen: nothing */
console.log(JSON.stringify({names:names,first:first,back:back,cur:cur}));
""")
    assert out == {"names": ["Talk", "A*", "B"], "first": 6, "back": 4,
                   "cur": 4}


@needs_js
def test_the_talk_panel_has_no_parts_where_the_talk_has_none():
    out = _run(("shtTabs", "partTalkTabs", "partOwnBase", "deckShownName"),
               _TALK.replace(
        "function partIds(){return ['a','b'];}",
        "function partIds(){return [];}") + """
console.log(JSON.stringify(partTalkTabs()));
""")
    assert out == []


@needs_js
def test_in_a_binder_the_talk_panel_lists_its_presentations():
    out = _run(_FNS + ("partTalkTabs", "partTalkGo", "binderTabs"),
               _TALK + """
binder='Term';pres={name:'W1'};cur=2;
REC={name:'Term',members:[{deck:'W1'},{deck:'W2'}]};
function binderShort(b,m){return m.deck;}
var names=partTalkTabs().map(function(t){return t.name;});
partTalkGo('m:W2');
partShowAt['m:W2']=5;partTalkGo('m:W2');
console.log(JSON.stringify({names:names,shown:shown,
  left:partShowAt['m:W1']}));
""")
    # a binder's: its start the first time, where this show left it after
    assert out == {"names": ["W1", "W2"], "shown": [["W2", 0], ["W2", 5]],
                   "left": 2}


def test_the_talk_panel_rows_and_their_wiring():
    html = assets.load("html/deck.html")
    pane = html[html.index('id="talkpane"'):]
    pane = pane[:pane.index("</aside>")]
    assert 'id="tk-parts" hidden' in pane and 'id="talk-part"' in pane
    assert 'id="tk-pkeys" hidden' in pane and 'id="talk-pkeys"' in pane
    assert '<i data-ic="swap"></i>' in pane     # words and an icon
    deck = _deck()
    assert "partTalkSync();" in lift_fn(deck, "syncTalk")
    boot = lift_fn(deck, "shtBoot")
    assert "partTalkGo(tsel.value)" in boot
    assert "partKeysNext();" in boot
    assert "partTalkKeysSync();" in lift_fn(deck, "partKeysControlsSync")
    # the list follows the show, in a talk and in a binder
    assert "partTalkSync();" in lift_fn(deck, "partShowNote")
    assert "partShowNote();" in lift_fn(deck, "goFile")
    css = assets.load("css/deck.css")
    assert ".tk-row[hidden]{display:none;}" in css
