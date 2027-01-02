"""An object, or a part of one, being the point of a click: the page moves in
on it, a larger copy of it floats, the rest blurs, it glows, a light goes
across it, or its code runs. The list an object keeps of them (15), which are
on where the show is, and the shapes they are drawn from (48r), called one by
one.

Playing them needs a page: ``test_focus_in_a_browser.py``.
"""

from __future__ import annotations

import json
import re

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

DECK = assets.deck_js()
BOX = {"k": "rect", "oid": "b", "x": 10, "y": 10, "w": 20, "h": 20}


def _js(expr: str, *lift: str, pre: str = "") -> object:
    """``expr`` beside the functions named, as they ship"""
    return run_json(pre + "\n"
                    + "\n".join(lift_fn(DECK, n) for n in lift)
                    + f"\nconsole.log(JSON.stringify({expr}));")


MODEL = ("animFocuses", "focusAdd", "focusDrop", "focusName")


def _model(expr: str) -> object:
    return _js(expr, *MODEL, pre=lift_var(DECK, "FOCUS_FX"))


# ---- The list ----------------------------------------------------------------

def test_what_there_is_and_what_each_is_called():
    assert _model("FOCUS_FX.map(function(p){return [p[0],p[1]];})") == [
        ["zoom", "Zoom in"], ["lens", "Magnify"], ["spot", "Blur the rest"],
        ["glow", "Glow"], ["shine", "Shine"], ["run", "Run the code"]]
    # each says what it does, in a sentence of its own
    said = _model("FOCUS_FX.map(function(p){return p[2];})")
    assert all(isinstance(t, str) and len(t) > 12 for t in said)
    assert len(set(said)) == len(said)


def test_one_is_kept_as_it_is_and_several_as_a_list():
    """an object with one keeps it as an object always has"""
    got = _model("""(function(){
      var a={k:'rect'},o=[];
      function say(){o.push(JSON.parse(JSON.stringify(a.focus||null)));}
      o.push(focusAdd(a,{at:1,fx:'zoom'}));say();
      o.push(focusAdd(a,{at:3,fx:'glow'}));say();
      o.push(focusAdd(a,{at:4,fx:'spot'}));
      focusDrop(a,1);say();focusDrop(a,0);say();focusDrop(a,0);say();
      return o;})()""")
    assert got == [
        0, {"at": 1, "fx": "zoom"},
        1, [{"at": 1, "fx": "zoom"}, {"at": 3, "fx": "glow"}],
        2, [{"at": 1, "fx": "zoom"}, {"at": 4, "fx": "spot"}],
        {"at": 4, "fx": "spot"}, None]


def test_one_that_cannot_be_is_none_and_the_rest_keep_their_places():
    bad = [None, "zoom", {"fx": "zoom"}, {"at": "1", "fx": "zoom"},
           {"at": -1, "fx": "zoom"}, {"at": 1, "fx": "wobble"},
           {"at": 1, "fx": "run"}, {"at": 0, "fx": "glow"}]
    a = {**BOX, "anim": {"type": "fade", "order": 1},
         "focus": [*bad, {"at": 1, "fx": "zoom"}]}
    said = "animFocuses(%s).map(function(q){return [q.j,q.f.fx];})"
    # (glow at 0 is before the box has come)
    assert _model(said % json.dumps(a)) == [[8, "zoom"]]
    # only a code box has code to run
    code = {"k": "code", "focus": {"at": 1, "fx": "run"}}
    assert _model(said % json.dumps(code)) == [[0, "run"]]
    assert _model(said % "null") == [] == _model(said % '{"k":"rect"}')


# ---- When it is there --------------------------------------------------------

def _now(annots: list[dict], count: int, auto: tuple[int, ...] = (),
         gone: int | None = None) -> list[list[list]]:
    """what is on after each click of a slide with ``count`` clicks, one on
    each order; ``auto``: the stops that come by themselves"""
    pre = (lift_var(DECK, "FOCUS_FX")
           + "var mode='view',printAll=false,revealCount=0;"
           f"var AUTO={json.dumps(auto)},GONE={json.dumps(gone)},"
           f"N={count};"
           "function slideBuildSteps(){var m={};"
           "for(var i=0;i<N;i++) m[i]=i;return {map:m,count:N};}"
           "function flipPlan(){return {count:N,stop:slideBuildSteps().map};}"
           "function autoAfter(s,b){return AUTO.indexOf(b)<0?0:1;}"
           "function animGone(){return GONE!=null&&revealCount>GONE;}")
    return _js(
        "(function(s){var o=[];"
        "for(revealCount=0;revealCount<=N;revealCount++)"
        " o.push(focusNow(s).map(function(q){return [q.i,q.j,q.f.fx];}));"
        f"return o;}})({{annots:{json.dumps(annots)}}})",
        "animFocuses", "stopClicks", "focusNow", pre=pre)


def test_it_lasts_until_the_next_click_unless_it_stays():
    one = {**BOX, "focus": {"at": 1, "fx": "glow"}}
    assert _now([one], 4) == [[], [], [[0, 0, "glow"]], [], []]
    two = {**BOX, "focus": {"at": 1, "fx": "glow", "stay": 2}}
    assert _now([two], 4) == [[], [], [[0, 0, "glow"]], [[0, 0, "glow"]], []]
    # 0: to the end of the slide
    last = {**BOX, "focus": {"at": 1, "fx": "glow", "stay": 0}}
    assert _now([last], 4) == [[], []] + [[[0, 0, "glow"]]] * 3


def test_what_comes_by_itself_is_not_a_click():
    """a glow is not cut short by something that arrives a second after it"""
    one = {**BOX, "focus": {"at": 1, "fx": "glow"}}
    on = [[0, 0, "glow"]]
    assert _now([one], 4, auto=(2,)) == [[], [], on, on, []]
    # ...and its code runs on its own click alone
    code = {"k": "code", "focus": {"at": 1, "fx": "run", "stay": 0}}
    assert _now([code], 4, auto=(2,)) == [[], [], [[0, 0, "run"]], [], []]


def test_one_of_a_kind_takes_the_other_ones_place():
    """a zoom goes from one thing straight to the next, while another kind
    carries on"""
    a = {**BOX, "focus": [{"at": 0, "fx": "zoom", "stay": 0},
                          {"at": 1, "fx": "spot", "stay": 3}]}
    b = {**BOX, "oid": "c", "focus": {"at": 2, "fx": "zoom"}}
    assert _now([a, b], 5) == [
        [], [[0, 0, "zoom"]], [[0, 0, "zoom"], [0, 1, "spot"]],
        [[0, 1, "spot"], [1, 0, "zoom"]],
        # b's has been, and a's was to the end of the slide
        [[0, 0, "zoom"], [0, 1, "spot"]],
        [[0, 0, "zoom"]]]
    # two of a kind on one click are both there
    a = {**BOX, "focus": {"at": 0, "fx": "zoom"}}
    b = {**BOX, "focus": {"at": 0, "fx": "zoom"}}
    assert _now([a, b], 1)[1] == [[0, 0, "zoom"], [1, 0, "zoom"]]


def test_it_is_not_there_without_its_object():
    one = {**BOX, "focus": {"at": 1, "fx": "glow", "stay": 0}}
    assert _now([one], 4, gone=2)[2:] == [[[0, 0, "glow"]], [], []]
    assert _now([{**one, "hide": 1}], 4) == [[]] * 5


def test_a_slide_drawn_whole_has_nothing_pointed_out():
    one = {**BOX, "focus": {"at": 1, "fx": "zoom", "stay": 0}}
    pre = (lift_var(DECK, "FOCUS_FX") + "var mode='view',printAll=false,"
           "revealCount=99999;function slideBuildSteps(){return "
           "{map:{0:0,1:1},count:2};}function flipPlan(){return "
           "{count:2,stop:{0:0,1:1}};}function autoAfter(){return 0;}"
           "function animGone(){return false;}")
    assert _js(f"focusNow({{annots:[{json.dumps(one)}]}})",
               "animFocuses", "stopClicks", "focusNow", pre=pre) == []


# ---- Its click in the order --------------------------------------------------

def test_each_has_a_place_of_its_own_in_the_order():
    """several of one object are several rows, and moving one leaves the
    others alone"""
    names = ("slideBuildSteps", "timelineOf", "tlFix", "tlRight", "tlMove",
             "timelineWrite", "tlMarks", "pieceClaims", "pieceClaimsN",
             "animOut", "animOutPut", "animFocuses", "emptySlot")
    pre = (lift_var(DECK, "FOCUS_FX")
           + "var mode='edit',talkNoBuilds=0,pres={};"
           "function textBy(){return ''}function presKind(){return ''}"
           "function flipTurnClaims(){return [];}")
    s = {"annots": [
        {**BOX, "focus": [{"at": 0, "fx": "zoom"}, {"at": 2, "fx": "glow"}]},
        {**BOX, "oid": "c", "anim": {"type": "fade", "order": 1}}]}
    got = _js(
        f"(function(s){{var o=[timelineOf(s)];"
        "timelineWrite(s,tlMove(timelineOf(s),2,0,0,'before'));"
        "o.push(s.annots[0].focus.map(function(f){return [f.at,f.fx];}),"
        "s.annots[1].anim.order);return o;})"
        f"({json.dumps(s)})", *names, pre=pre)
    assert got[0] == [[{"i": 0, "k": "focus", "j": 0}], [{"i": 1, "k": "in"}],
                      [{"i": 0, "k": "focus", "j": 1}]]
    assert got[1:] == [[[1, "zoom"], [0, "glow"]], 2]


def test_one_never_comes_before_what_it_is_on():
    """on words that arrive later, or on something that has left, it gets a
    click of its own beside them"""
    def marks(clicks, on):
        return _js(f"tlMarks({json.dumps(clicks)},{json.dumps(on)})",
                   "tlMarks")
    def focus(i, j=0):
        return {"i": i, "k": "focus", "j": j}
    into, out = {"i": 0, "k": "in"}, {"i": 0, "k": "out"}
    other = {"i": 1, "k": "in"}
    # words in the box's second piece
    p0, p1 = {"i": 0, "k": "p", "j": 0}, {"i": 0, "k": "p", "j": 1}
    assert marks([[p0, focus(0)], [p1]], {"0/0": [[0, 1]]}) == [
        [p0], [p1], [focus(0)]]
    # one after it has gone: before it goes, and what shared the click stays
    assert marks([[into], [out], [other, focus(0)]], {"0/0": [[0, 0]]}) == [
        [into], [focus(0)], [out], [other]]
    # one in its place is left there
    fine = [[into], [focus(0), other], [out]]
    assert marks(fine, {"0/0": [[0, 0]]}) == fine
    # what moves as one does before the first of it leaves, or as it does
    def move(i):
        return {"i": i, "k": "path", "j": 0}
    one = {"0/path/0": [[0, 0], [1, 0]], "1/path/0": [[0, 0], [1, 0]]}
    assert marks([[into, other], [out], [move(0), move(1)]], one) == [
        [into, other], [move(0), move(1)], [out]]
    fine = [[into, other], [out, move(0), move(1)]]
    assert marks(fine, one) == fine


# ---- How the page moves in ---------------------------------------------------

W = 160 / 0.9   # 16:9, in hundredths of the page's height


def _zoom(u: dict, big: float = 3) -> dict:
    return _js(f"focusZoom({json.dumps(u)},{W},{big})", "focusZoom")


def _seen(z: dict) -> tuple[float, float, float, float]:
    """the part of the page there is to see: left, top, right, bottom"""
    x, y = -z["x"] / 100 * W / z["k"], -z["y"] / z["k"]
    return x, y, x + W / z["k"], y + 100 / z["k"]


def test_the_page_moves_in_until_the_thing_fills_it():
    mid = {"x": W / 2 - 20, "y": 40, "w": 40, "h": 20}
    z = _zoom(mid, 9)
    # as large as it goes with a margin round it, and in the middle
    assert z["k"] == round(min(0.84 * W / 40, 84 / 20), 4) == 3.7333
    x0, y0, x1, y1 = _seen(z)
    assert abs((x0 + x1) / 2 - W / 2) < 0.02
    assert abs((y0 + y1) / 2 - 50) < 0.02
    # no larger than it may be, and never not at all
    assert _zoom(mid, 3)["k"] == 3
    assert _zoom({"x": 0, "y": 0, "w": W, "h": 100})["k"] == 1.15


def test_the_page_never_shows_what_is_past_its_edge():
    for u in ({"x": 0, "y": 0, "w": 10, "h": 8},
              {"x": W - 12, "y": 90, "w": 12, "h": 10},
              {"x": 3, "y": 60, "w": 30, "h": 30},
              {"x": -10, "y": -5, "w": 20, "h": 10}):
        x0, y0, x1, y1 = _seen(_zoom(u, 4))
        assert x0 >= -0.01 and y0 >= -0.01, u
        assert x1 <= W + 0.01 and y1 <= 100.01, u


# ---- Where a larger copy goes ------------------------------------------------

def _lens(u: dict, big: float = 2.4) -> dict:
    return _js(f"focusLens({json.dumps(u)},{W},{big})", "focusLens")


def _over(p: dict, u: dict) -> bool:
    return (p["x"] < u["x"] + u["w"] and p["x"] + p["w"] > u["x"]
            and p["y"] < u["y"] + u["h"] and p["y"] + p["h"] > u["y"])


def test_a_copy_goes_in_the_middle_or_beside_what_it_is_of():
    corner = {"x": 4, "y": 6, "w": 24, "h": 14}
    at = _lens(corner)
    assert at["by"] == "" and at["k"] == 2.4 and not _over(at, corner)
    assert abs(at["x"] + at["w"] / 2 - W / 2) < 0.01
    assert abs(at["y"] + at["h"] / 2 - 50) < 0.01
    # in the way of the middle one: beside it, on the page
    for u, side in (({"x": 60, "y": 40, "w": 30, "h": 20}, "rl"),
                    ({"x": 20, "y": 42, "w": 130, "h": 12}, "tb")):
        at = _lens(u)
        assert at["by"] and at["by"] in side, u
        assert not _over(at, u), u
        assert at["x"] >= 0 and at["y"] >= 0
        assert at["x"] + at["w"] <= W and at["y"] + at["h"] <= 100
    # no room beside it: over it, and still larger
    whole = {"x": 20, "y": 15, "w": 130, "h": 65}
    at = _lens(whole)
    assert _over(at, whole) and at["k"] >= 1.25


# ---- The part of an object ---------------------------------------------------

def _clip(boxes: list, o: dict, pad: float, out: bool = False) -> list:
    got = _js(f"focusClip({json.dumps(boxes)},{json.dumps(o)},{pad},"
              f"{json.dumps(out)})", "focusClip")
    assert re.fullmatch(r"polygon\(evenodd(,-?[\d.]+% -?[\d.]+%)+\)", got)
    return [[float(v.rstrip("%")) for v in p.split()]
            for p in got[len("polygon(evenodd,"):-1].split(",")]


def _inside(pts: list, x: float, y: float) -> bool:
    """by the even-odd rule, as the browser has it"""
    hit = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


def test_a_part_and_the_hole_it_leaves():
    """what is drawn sharp is what is cut out of the blurred one"""
    o = {"x": 10, "y": 20, "w": 80, "h": 40}
    # words over two lines: the end of one and the start of the next
    lines = [{"x": 60, "y": 20, "w": 30, "h": 10},
             {"x": 10, "y": 31, "w": 25, "h": 10}]
    part, hole = _clip(lines, o, 0.6), _clip(lines, o, 0.6, True)
    for x, y, there in ((75, 50 / 2, True), (20, 38, True), (75, 38, False),
                        (20, 25, False), (50, 55, False)):
        at = ((x - o["x"]) / o["w"] * 100, (y - o["y"]) / o["h"] * 100)
        assert _inside(part, *at) is there, (x, y)
        assert _inside(hole, *at) is not there, (x, y)
    # ...and lines that are close do not cut each other out where their
    # edges would lie over one another
    near = [{"x": 10, "y": 20, "w": 60, "h": 10},
            {"x": 10, "y": 30, "w": 60, "h": 10}]
    seam = ((30 - o["x"]) / o["w"] * 100, (30.2 - o["y"]) / o["h"] * 100)
    assert _inside(_clip(near, o, 0.6), *seam)
    assert not _inside(_clip(near, o, 0.6, True), *seam)


def test_a_mark_on_the_same_part_stays_sharp_with_it():
    def same(m, f):
        return _js(f"focusSame({json.dumps(m)},{json.dumps(f)})", "focusSame")
    assert same({"t": [4, 9]}, {"t": [8, 12]})
    assert not same({"t": [4, 8]}, {"t": [8, 12]})
    assert not same({}, {"t": [8, 12]})
    assert same({"c": [1, 0, 1, 3]}, {"c": [1, 2, 4, 2]})
    assert not same({"c": [1, 0, 1, 3]}, {"c": [2, 2, 4, 2]})
    assert same({"r": [0, 0, 0.5, 0.5]}, {"r": [0.4, 0.4, 0.2, 0.2]})
    assert not same({"r": [0, 0, 0.5, 0.5]}, {"r": [0.6, 0, 0.2, 1]})


def test_a_glow_is_brighter_the_further_it_has_come():
    def wide(v):
        got = _js(f"focusGlow('#fff',10,{v})", "focusGlow")
        assert got.count("drop-shadow(") == 2 and got.count("#fff") == 2
        return [float(n) for n in re.findall(r"0 0 ([\d.]+)px", got)]
    off, half, on = wide(-0.6), wide(0.5), wide(1)
    assert all(a < b < c for a, b, c in zip(off, half, on, strict=True))
    assert off[0] < 1


def test_what_undo_compares_leaves_out_where_the_words_are():
    """typing before the words moves them along, which is no step of its own"""
    def bare(a):
        return _js(f"focusBare({json.dumps(a)})", "focusBare")
    one = {"k": "text", "focus": {"at": 1, "fx": "glow", "t": [4, 9],
                                  "w": "words", "k": 2}}
    moved = {"k": "text", "focus": {"at": 1, "fx": "glow", "t": [7, 12],
                                    "w": "wOrds"}}
    assert bare(one) == bare(moved) == {
        "k": "text", "focus": {"at": 1, "fx": "glow", "t": 1}}
    # a list stays one, and what is on no words is as it was
    two = {"k": "text", "focus": [one["focus"], {"at": 3, "fx": "zoom"}]}
    assert bare(two)["focus"] == [{"at": 1, "fx": "glow", "t": 1},
                                  {"at": 3, "fx": "zoom"}]
    assert bare(two) != bare({"k": "text", "focus": [
        one["focus"], {"at": 4, "fx": "zoom"}]})
    plain = {"k": "rect", "focus": {"at": 1, "fx": "zoom", "r": [0, 0, 1, 1]}}
    assert bare(plain) == plain


def test_how_long_each_takes_to_be_there():
    def secs(f):
        return _js(f"focusSecs({json.dumps(f)})", "focusSecs")
    assert secs({"fx": "zoom"}) == 0.8 and secs({"fx": "zoom", "dur": 2}) == 2
    assert secs({"fx": "shine"}) == 1.2 and secs({"fx": "run"}) == 0


# ---- An exported page ----------------------------------------------------------

def test_what_an_exported_page_carries_needs_nothing_of_the_editor():
    """focusGo and focusWas go into it as text (60)"""
    here = {n: lift_fn(DECK, n) for n in ("focusGo", "focusWas")}
    for name, src in here.items():
        # nothing that could end the <script> it is in
        assert "</" not in src, name
        for theirs in ("$$(", "$(", "bic(", "pres", "stage", "mode",
                       "revealCount", "layerH", "motionOK", "tokVal"):
            assert theirs not in src, (name, theirs)
