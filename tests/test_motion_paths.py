"""An object that moves along a path on a click.

``a.paths`` is a list beside the entrance, the exit and the focus; each
claims a click. The geometry, the clicks and PowerPoint's ``p:animMotion``
both ways are run in Node; the show, the editor and the exported page are
driven in test_motion_paths_in_a_browser.py.
"""

from __future__ import annotations

import io
import json
import math
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets
from junoview.notebook.deck_schema import ANNOT_COMMON
from junoview.notebook.pptx_read import read_pptx

JS = assets.deck_js()
PART = assets.load("js/deck/48e-motion-path.js")


def _run(code, *lift):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    script = ("var printAll=0,mode='edit',AN_NS='x';"
              # no flip book in these slides is split into its own clicks
              "function flipTurnClaims(){return [];}"
              "function flipSplit(){return false;}"
              + "".join(lift_fn(JS, n) + "\n" for n in ("animAfterSec", *lift))
              + PART + code)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _say(expr, *lift):
    return _run(f"console.log(JSON.stringify({expr}));", *lift)


LINE = {"at": 0, "k": "line", "pts": [[0, 0], [30, 10]]}
CIRCLE = {"at": 0, "k": "circle", "pts": [[0, 0], [8, 14], [0, 28]]}
ARC = {"at": 0, "k": "arc", "pts": [[0, 0], [12, -20], [24, 0]]}
LOOP = {"at": 0, "k": "loop", "pts": [[0, 0], [12, -28], [20, -14], [24, 0]]}


# --------------------------------------------------------------------------
# its shape


def test_a_circle_goes_all_the_way_round_and_an_arc_half():
    walk = _say(f"mopWalk({json.dumps(CIRCLE)},16/9)")
    assert walk[0][:2] == [0, 0] and walk[0][2] == 0 and walk[-1][2] == 1
    assert abs(walk[-1][0]) < 1e-6 and abs(walk[-1][1]) < 1e-6
    # every point on it is as far from its middle, in page lengths
    for x, y, _ in walk:
        assert abs(math.hypot(x * 16 / 9, y - 14) - 14) < 0.35, (x, y)
    # ...and it passes the side it was given a quarter of the way round
    near = min(walk, key=lambda q: abs(q[2] - 0.25))
    assert math.hypot(near[0] - 8, near[1] - 14) < 0.6
    arc = _say(f"mopWalk({json.dumps(ARC)},16/9)")
    assert [round(v, 3) for v in arc[-1][:2]] == [24, 0]
    top = min(arc, key=lambda q: q[1])
    assert abs(top[1] + 20) < 0.01 and abs(top[0] - 12) < 0.2


def test_a_loop_goes_along_its_line_and_round_once():
    walk = _say(f"mopWalk({json.dumps(LOOP)},1)")
    xs, ys = [q[0] for q in walk], [q[1] for q in walk]
    assert [round(v, 3) for v in walk[-1][:2]] == [24, 0]
    assert min(ys) < -27.9 and max(ys) < 0.01
    assert max(xs) == 24 and any(x < 4.5 for x in xs[30:])
    # it is at the middle of its line twice
    mids = [q[2] for q in walk if abs(q[0] - 12) < 0.01 and abs(q[1]) < 0.01]
    assert len(mids) == 2 and mids[1] - mids[0] > 0.5


def test_the_pace_is_even_and_a_corner_is_kept():
    p = {"at": 0, "k": "poly", "pts": [[0, 0], [10, 0], [10, 30]]}
    walk = _say(f"mopWalk({json.dumps(p)},2)")
    # 10 across a page twice as wide as it is tall is 20 of its height
    assert walk == [[0, 0, 0], [10, 0, 0.4], [10, 30, 1]]
    assert _say(f"mopAlong({json.dumps(walk)},0.2)") == [5, 0]
    x, y = _say(f"mopAlong({json.dumps(walk)},0.7)")
    assert x == 10 and abs(y - 15) < 1e-9


def test_where_it_stays():
    assert _say(f"mopRest({json.dumps(LINE)})") == [30, 10]
    assert _say(f"mopRest({json.dumps({**LINE, 'back': 1})})") == [0, 0]
    c = [round(v, 6) for v in _say(f"mopRest({json.dumps(CIRCLE)})")]
    assert c == [0, 0]


def test_what_plays_it_is_numbers_from_where_it_comes_to_rest():
    m = _say(f"mopSpec({json.dumps({**LINE, 'dur': 3, 'dl': 0.5})},16/9)")
    assert m["k"][0] == [-30, -10, 0] and m["k"][-1] == [0, 0, 1]
    assert (m["d"], m["w"], m["n"], m["b"], m["e"]) == (3000, 500, 1, 0,
                                                        "ease-in-out")
    assert _say(f"mopLen({json.dumps(m)})") == 3500
    m = _say(f"mopSpec({json.dumps({**LINE, 'rep': 2, 'back': 1})},16/9)")
    assert _say(f"mopLen({json.dumps(m)})") == 8000
    assert _say("[mopLen({n:0,w:0,d:1,b:0})]") == [None]     # never ends


def test_a_path_nobody_could_follow_is_no_path():
    bad = [None, 3, {}, {"at": 0, "k": "line"},
           {"at": 0, "k": "line", "pts": [[0, 0]]},
           {"at": -1, "k": "line", "pts": [[0, 0], [1, 1]]},
           {"at": "0", "k": "line", "pts": [[0, 0], [1, 1]]},
           {"at": 0, "k": "line", "pts": [[0, 0], [None, 1]]},
           {"at": 0, "k": "circle", "pts": [[0, 0], [1, 1]]},
           {"at": 0, "k": "bez", "pts": [[0, 0], [1, 1], [2, 2]]},
           {"at": 0, "k": "spiral", "pts": [[0, 0], [1, 1]]}]
    a = {"k": "rect", "paths": [*bad, LINE]}
    got = _say(f"animPaths({json.dumps(a)}).map(function(o){{return o.j}})")
    assert got == [len(bad)]
    # nor one before its object arrives, nor a line's that is joined
    for a in ({"k": "rect", "anim": {"order": 1}, "paths": [LINE]},
              {"k": "arrow", "c1": {"i": 0}, "paths": [LINE]},
              {"k": "text", "flow": 1, "paths": [LINE]},
              {"k": "rect", "paths": {"0": LINE}}, None):
        assert _say(f"animPaths({json.dumps(a)})") == []


# --------------------------------------------------------------------------
# its click


SLIDE = {"annots": [
    {"k": "rect", "paths": [{**LINE, "at": 1}, {**LINE, "at": 3}]},
    {"k": "rect", "anim": {"type": "fade", "order": 0}},
    {"k": "rect", "anim": {"type": "fade", "order": 1}},
    {"k": "rect", "out": 4}]}
LIFT = ("slideBuildSteps", "nextAnimOrder", "timelineOf", "tlFix", "tlMove",
        "tlRight", "timelineWrite", "pieceClaims", "pieceClaimsN", "animOut",
        "animOutPut",
        "animFocuses", "emptySlot")
PRE = ("var talkNoBuilds=0;function textBy(){return ''}"
       "function presKind(){return ''}var pres={};var FOCUS_FX=[];")


def test_a_path_claims_a_click_like_an_exit():
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in LIFT)
        + f"var s={json.dumps(SLIDE)};"
          "console.log(JSON.stringify([slideBuildSteps(s).count,"
          "nextAnimOrder(s),timelineOf(s)]));")
    assert got[:2] == [4, 5]
    assert got[2] == [
        [{"i": 1, "k": "in"}],
        [{"i": 0, "k": "path", "j": 0}, {"i": 2, "k": "in"}],
        [{"i": 0, "k": "path", "j": 1}],
        [{"i": 3, "k": "out"}]]


def test_a_move_in_the_order_moves_the_path():
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in LIFT)
        + f"var s={json.dumps(SLIDE)};"
          "timelineWrite(s,tlMove(timelineOf(s),2,0,0,'before'));"
          "console.log(JSON.stringify(s.annots.map(function(a){"
          "return [a.anim&&a.anim.order,a.out,"
          "(a.paths||[]).map(function(p){return p.at})]})));")
    assert got == [[None, None, [2, 0]], [1, None, []], [2, None, []],
                   [None, 3, []]]
    # one dragged before its object's entrance joins it
    s = {"annots": [{"k": "rect", "anim": {"type": "fade", "order": 1},
                     "paths": [{**LINE, "at": 2}]},
                    {"k": "rect", "anim": {"type": "fade", "order": 0}}]}
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in LIFT)
        + f"var s={json.dumps(s)};"
          "timelineWrite(s,tlMove(timelineOf(s),2,0,0,'before'));"
          "console.log(JSON.stringify(s.annots.map(function(a){"
          "return [a.anim.order,(a.paths||[]).map(function(p){"
          "return p.at})]})));")
    assert got == [[1, [1]], [0, []]]


BY = {"at": 0, "k": "code", "in": 1, "pts": [[0, -90], [0, 0]]}


def test_a_move_that_brings_its_object_in_is_its_entrance():
    """one click and one row in the order, wherever the entrance goes"""
    s = {"annots": [
        {"k": "rect", "anim": {"type": "appear", "order": 2},
         "paths": [{**BY, "at": 7}, {**LINE, "at": 3}]},
        {"k": "rect", "anim": {"type": "fade", "order": 0}}]}
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in LIFT)
        + f"var s={json.dumps(s)},a=s.annots[0];"
          "var out=[timelineOf(s),animPaths(a).map(function(o){return o.p.at;})];"
          "timelineWrite(s,tlMove(timelineOf(s),1,0,0,'before'));"
          "out.push(a.anim.order,a.paths.map(function(p){return p.at;}));"
          "console.log(JSON.stringify(out));")
    assert got[0] == [[{"i": 1, "k": "in"}], [{"i": 0, "k": "in"}],
                      [{"i": 0, "k": "path", "j": 1}]]
    assert got[1] == [2, 3]
    assert got[2:] == [0, [0, 2]]


def test_a_copy_keeps_how_it_comes_goes_and_moves():
    """After the slide's last click, sharing the clicks that were shared, and
    what moved together moving together."""
    s = {"annots": [{"k": "rect", "anim": {"type": "fade", "order": 0}},
                    {"k": "rect", "out": 5}]}
    new = [
        {"k": "text", "anim": {"type": "type", "order": 1, "by": "para",
                               "parts": [1, 4]}, "out": 9,
         "focus": {"at": 4, "fx": "spot"},
         "paths": [{**BY, "at": 1, "g": "a"}, {**LINE, "at": 9, "g": "b"}]},
        {"k": "rect", "paths": [{**LINE, "at": 1, "g": "a"},
                                {**LINE, "at": 9, "g": "c"}]}]
    lift = (*LIFT, "flipTurnClaims", "animOrders", "animAnew")
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in lift
                      if n != "flipTurnClaims")
        + f"var s={json.dumps(s)},n={json.dumps(new)};animAnew(s,n);"
          "console.log(JSON.stringify(n));")
    a, b = got
    assert a["anim"] == {"type": "type", "order": 6, "by": "para",
                         "parts": [6, 7]}
    assert a["out"] == 8 and a["focus"] == {"at": 7, "fx": "spot"}
    assert [p["at"] for p in a["paths"]] == [6, 8]
    assert [p["at"] for p in b["paths"]] == [6, 8]
    # a group of their own, and none for one that is alone in it
    assert a["paths"][0]["g"] == b["paths"][0]["g"] != "a"
    assert "g" not in a["paths"][1] and "g" not in b["paths"][1]


def test_a_path_can_start_by_itself():
    s = {"annots": [{"k": "rect", "anim": {"type": "fade", "order": 0}},
                    {"k": "rect", "paths": [{**LINE, "at": 1, "after": 0.4}]}]}
    got = _run(
        PRE + "".join(lift_fn(JS, n) + "\n" for n in (*LIFT, "autoAfter"))
        + f"var s={json.dumps(s)};function flipPlan(){{return {{stop:[0,1]}}}}"
          "console.log(JSON.stringify([autoAfter(s,0),autoAfter(s,1)]));")
    assert got == [0, 0.4]


# --------------------------------------------------------------------------
# PowerPoint


@pytest.mark.parametrize("p", [LINE, CIRCLE, ARC, LOOP, {
    "at": 0, "k": "curve", "pts": [[0, 0], [10, -12], [20, 12], [30, 0]]}, {
    "at": 0, "k": "poly", "pts": [[0, 0], [10, 0], [10, 30]]}, {
    "at": 0, "k": "bez", "pts": [[0, 0], [2, 8], [9, 9], [12, 0], [20, -30],
                                 [25, 4], [30, 7]]}])
def test_a_path_goes_and_comes_back_as_it_was(p):
    d = _say(f"mopPptx({json.dumps(p)})")
    assert d.startswith("M 0 0 ") and d.endswith(" E")
    back = _say(f"mopFromPptx({json.dumps(d)})")
    assert back["k"] == p["k"], (d, back)
    for a, b in zip(back["pts"], p["pts"], strict=True):
        assert abs(a[0] - b[0]) < 0.02 and abs(a[1] - b[1]) < 0.02, back


def test_powerpoints_own_paths_are_read():
    # as PowerPoint writes them: exponents, lower case, closed, no M
    line = _say('mopFromPptx("M -2.08333E-6 4.81481E-6 L 0.25 4.81481E-6 ")')
    assert line == {"k": "line", "pts": [[0, 0], [25, 0]]}
    assert _say('mopFromPptx("M0 0L0.25 0.1E")') == {
        "k": "line", "pts": [[0, 0], [25, 10]]}
    circle = ("M 0 0 C 0.069 0 0.125 0.056 0.125 0.125 C 0.125 0.194 0.069 "
              "0.25 0 0.25 C -0.069 0.25 -0.125 0.194 -0.125 0.125 C -0.125 "
              "0.056 -0.069 0 0 0 Z")
    assert _say(f"mopFromPptx({json.dumps(circle)})") == {
        "k": "circle", "pts": [[0, 0], [12.5, 12.5], [0, 25]]}
    shut = _say('mopFromPptx("M 0 0 L 0.1 0 L 0.1 0.1 Z")')
    assert shut["k"] == "poly" and shut["pts"][-1] == [0, 0]
    rel = _say('mopFromPptx("m 0 0 l 0.1 0 l 0 0.2 e")')
    assert rel["pts"] == [[0, 0], [10, 0], [10, 20]]
    more = _say('mopFromPptx("M 0 0 L 0.1 0 0.1 0.1")')
    assert more["pts"] == [[0, 0], [10, 0], [10, 10]]
    for d in ("", "E", "M 0 0 E", "M 0 0 L 0 0 E", "rubbish"):
        assert _say(f"mopFromPptx({json.dumps(d)})") is None, d


def _item(**k):
    return {"t": "rect", "x": 10, "y": 10, "w": 20, "h": 20,
            "fill": "#ff0000", **k}


def _spec(*items):
    return {"title": "t", "widthMm": 254, "heightMm": 142.875, "slides": [
        {"bg": "#ffffff", "items": list(items)}]}


def _slide_xml(spec):
    data, _ = build_pptx(spec)
    return data, zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")


needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")
MOP = {"k": "line", "d": "M 0 0 L 0.25 0 E", "dur": 2, "ease": "", "rep": 1,
       "back": 0, "dl": 0, "after": 0}


@needs_js
def test_the_pptx_has_powerpoints_own_motion_path():
    _, xml = _slide_xml(_spec(
        _item(animStep=0, animType="fade", mops=[
            {**MOP, "step": 1, "ease": "ease-in", "back": 1, "rep": 3},
            {**MOP, "step": 2, "after": 0.5, "ease": "linear", "rep": 0}]),
        _item(mops=[{**MOP, "step": 1, "dl": 0.25, "k": "circle"}])))
    assert xml.count("<p:animMotion ") == 3
    assert ('repeatCount="3000" accel="100000" autoRev="1" fill="hold" '
            'nodeType="clickEffect"') in xml
    assert 'repeatCount="indefinite" fill="hold" nodeType="afterEffect"' in xml
    assert 'presetID="1" presetClass="path"' in xml
    assert 'nodeType="withEffect"><p:stCondLst><p:cond delay="250"/>' in xml
    assert 'path="M 0 0 L 0.25 0 E" pathEditMode="relative"' in xml
    assert xml.count("<p:attrName>ppt_x</p:attrName>") == 3
    # the entrance's line in the build list, and none for a path
    assert xml.count("<p:bldP ") == 1
    assert "mc:AlternateContent" not in xml.split("</p:clrMapOvr>")[1]


@needs_js
def test_a_springy_path_is_powerpoints_bounce_end():
    _, xml = _slide_xml(_spec(_item(mops=[
        {**MOP, "step": 0, "ease": "cubic-bezier(.34,1.56,.64,1)"}])))
    choice = xml.split("<mc:Choice")[1].split("</mc:Choice>")[0]
    fall = xml.split("<mc:Fallback>")[1].split("</mc:Fallback>")[0]
    assert 'p14:presetBounceEnd="50000"' in choice
    assert 'p14:bounceEnd="50000"' in choice
    assert 'Requires="p14"' in choice and "<p:timing>" in choice
    assert "bounceEnd" not in fall and 'decel="100000"' in fall


@needs_js
def test_and_comes_back_in():
    data, _ = _slide_xml(_spec(
        _item(animStep=0, animType="fade", mops=[
            {**MOP, "step": 1, "ease": "ease-out", "back": 1, "rep": 3,
             "dur": 1.5},
            {**MOP, "step": 2, "after": 0.5, "ease": "linear", "rep": 0,
             "d": "M 0.25 0 L 0.25 0.3 E"}]),
        _item(x=60, mops=[{**MOP, "step": 1, "dl": 0.25}]),
        _item(x=60, y=60, animStep=3, animType="appear"),
        _item(x=80, y=60, mops=[
            {**MOP, "step": 4, "ease": "cubic-bezier(.34,1.56,.64,1)"}])))
    res = read_pptx(data)
    spec = res["spec"]
    items = [i for i in spec["slides"][0]["items"] if i["t"] == "rect"]
    assert [i.get("animStep") for i in items] == [0, None, 3, None]
    got = _say(f"mopFromList({json.dumps(items[0]['paths'])})")
    assert got == [
        {"at": 1, "k": "line", "pts": [[0, 0], [25, 0]], "dur": 1.5,
         "ease": "ease-out", "back": 1, "rep": 3},
        # ...the second from where the first leaves it, which is its start
        {"at": 2, "k": "line", "pts": [[25, 0], [25, 30]], "ease": "linear",
         "rep": 0, "after": 0.5}]
    assert _say(f"mopFromList({json.dumps(items[1]['paths'])})") == [
        {"at": 1, "k": "line", "pts": [[0, 0], [25, 0]], "dl": 0.25}]
    last = _say(f"mopFromList({json.dumps(items[3]['paths'])})")
    assert last[0]["ease"].startswith("cubic-bezier") and last[0]["at"] == 4
    assert not [x for x in res["lost"] if "emphasis" in x]


def test_a_later_path_is_written_from_where_it_starts():
    a = {"k": "rect", "paths": [LINE, {**LINE, "at": 1}]}
    got = _say(f"mopPptxList({json.dumps(a)},{{0:0,1:1}},[0,1])")
    assert [g["d"] for g in got] == ["M 0 0 L 0.3 0.1 E",
                                     "M 0.3 0.1 L 0.6 0.2 E"]
    back = _say(f"mopFromList({json.dumps(got)})")
    assert [p["pts"] for p in back] == [[[0, 0], [30, 10]], [[0, 0], [30, 10]]]


def test_a_page_that_starts_later_has_the_object_where_a_move_left_it():
    """A flip book's page is a slide of its own: a path from before it is
    over, the object stands there, and the next goes on from its new place."""
    a = {"k": "rect", "paths": [LINE, {**LINE, "at": 1}, {**LINE, "at": 2}]}
    steps = "{0:0,1:1,2:2},[0,1,2]"
    got = _say(f"[mopPptxList({json.dumps(a)},{steps},1),"
               f"mopPptxList({json.dumps(a)},{steps},1).left]")
    assert [(g["step"], g["d"]) for g in got[0]] == [
        (1, "M 0 0 L 0.3 0.1 E"), (2, "M 0.3 0.1 L 0.6 0.2 E")]
    assert got[1] == {"x": 30, "y": 10, "turn": 0, "sx": 1, "sy": 1, "op": 1}
    assert _say(f"mopPptxList({json.dumps(a)},{steps},0).left||0") == 0


# --------------------------------------------------------------------------
# where else it is


def test_the_file_format_says_what_it_is():
    assert "paths" in ANNOT_COMMON
    doc = Path(__file__).parents[1].joinpath("DECK-FORMAT.md").read_text(
        encoding="utf8")
    assert "| `paths` | list |" in doc


def test_the_exported_page_carries_the_mover_itself():
    body = JS.split("  function exportDeckHtml(){")[1].split(
        "\n  function ")[0]
    # and after it, for a page with one, what plays a chart's steps (47d)
    assert "String(mopMove)]\n" in body
    assert "carry('[data-jv-c]',[chartMorph,chartTween])" in body
    # on its own feet, and with nothing that ends a script
    fn = lift_fn(JS, "mopMove")
    assert "</" not in fn
    for name in ("mopSpec", "mopWalk", "$$", "stage", "pres"):
        assert name not in fn, name


def test_a_shared_link_that_cannot_animate_cannot_move_things():
    from junoview.server.live import ANIM_OBJECT
    assert "paths" in ANIM_OBJECT
