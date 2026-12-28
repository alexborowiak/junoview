"""The ways in and the ways out (48a-effects.js): the list every chooser,
player and export reads, what is kept of one on an object, what an object can
do, and PowerPoint's own effect for each, both ways.

Playing them needs a page: ``test_effects_in_a_browser.py``.
"""

from __future__ import annotations

import io
import json
import re
import zipfile

import pytest

from helpers_js import build_pptx, effects_js, lift_fn, run_json
from junoview import assets
from junoview.notebook.deck_schema import EFFECTS, validate_deck
from junoview.notebook.pptx_read import read_pptx

DECK = assets.deck_js()
CSS = assets.deck_css()
#: drawn by fxKit, not by keyframes
DRAWN = {"draw", "dust", "bits", "type", "code", "count"}
WORDS = {"type", "code", "count"}
TEXT = {"k": "text", "text": "In 2024 we sold 1200 of them"}
BOX = {"k": "rect", "x": 10, "y": 10, "w": 20, "h": 20}


def _js(expr: str, *lift: str):
    """``expr`` beside the effects as they ship"""
    more = "".join(lift_fn(DECK, n) + "\n" for n in lift)
    return run_json("function mopAsp(){return 16/9;}\n" + effects_js() + more
                    + f"console.log(JSON.stringify({expr}));")


def _now(a: dict, out: bool = False) -> dict:
    return _js(f"fxNow({json.dumps(a)},{str(out).lower()})")


# ---- The list ----------------------------------------------------------------

def test_every_effect_says_all_there_is_to_say_of_it():
    fx = _js("FX")
    assert len(fx) == 24 and len({f["id"] for f in fx}) == 24
    for f in fx:
        for k in ("a", "z", "g", "say", "bye"):
            assert f.get(k), (f["id"], k)
        # as long as there is of it to draw, or a length of its own
        assert ("s" in f) or f.get("js"), f["id"]
        assert not f["say"].endswith(".") and not f["bye"].endswith(".")
    # five headings, each in one run
    seen = []
    for f in fx:
        if not seen or seen[-1] != f["g"]:
            seen.append(f["g"])
    assert seen == ["Plain", "Uncover", "Lively", "Special",
                    "Words and numbers"]
    assert {f["id"] for f in fx if f.get("js")} == DRAWN
    assert {f["id"] for f in fx if f.get("w")} == WORDS


def test_the_file_format_lists_the_same_effects_and_directions():
    fx = _js("FX")
    assert {f["id"]: tuple(f.get("d", ())) for f in fx} == EFFECTS
    assert list(EFFECTS) == [f["id"] for f in fx]


def test_each_has_keyframes_or_a_drawing_of_its_own():
    kit = assets.load("js/deck/48a2-effects-kit.js")
    for f in _js("FX"):
        if f.get("js"):
            assert re.search(rf"\b{f['id']}\b", kit), f["id"]
            assert f"@keyframes anIn-{f['id']}{{" not in CSS
        else:
            assert f"@keyframes anIn-{f['id']}{{" in CSS, f["id"]
        if f.get("o"):
            assert f"@keyframes anOut-{f['o']}{{" in CSS, f["id"]


def test_each_has_an_icon_of_its_own():
    fn = lift_fn(DECK, "fxIcon")
    got = run_json("function bic(n){return n;}\n" + effects_js() + fn
                   + "console.log(JSON.stringify(FX.map(function(f){"
                     "return fxIcon(f.id);})));")
    assert len(set(got)) == len(got) == 24, got


def test_a_direction_is_said_as_it_comes_and_as_it_goes():
    assert _js("[fxWay('slide','l',false),fxWay('slide','l',true),"
               "fxWay('turn','l',false),fxWay('turn','l',true),"
               "fxWay('clock','a',false),fxWay('fade','',false)]") == [
        "From the left", "To the left", "On the left edge",
        "On the left edge", "Anticlockwise", ""]
    # a word for every direction there is
    assert _js("FX.every(function(f){return (f.d||[]).every(function(d){"
               "return fxWay(f.id,d,0)&&fxWay(f.id,d,1);});})") is True


# ---- What an object can do ---------------------------------------------------

def test_what_an_object_cannot_do_plays_as_the_nearest_it_can():
    def t(a, fx):
        return _now({**a, "anim": {"type": fx}})["t"]
    assert t(TEXT, "type") == "type" and t(TEXT, "count") == "count"
    # words with no number in them have nothing to count
    assert t({"k": "text", "text": "No numbers"}, "count") == "draw"
    # words are only what has words
    assert t(BOX, "type") == "fade" and t(BOX, "code") == "fade"
    assert t({"k": "table", "rows": [["a", "1"]]}, "count") == "count"
    assert t({"k": "table", "rows": [["", ""]]}, "type") == "fade"
    # a film cannot be in pieces, and nor can a line of the drawing
    for k in ("video", "arrow", "web", "camera"):
        assert t({"k": k}, "dust") == "fade", k
        assert t({"k": k}, "bits") == "fade", k
    assert t({"k": "image"}, "dust") == "dust"
    # one from a later version, and none at all
    assert t(BOX, "hologram") == "fade"
    assert _now({"k": "rect", "anim": {}})["t"] == "fade"


def test_a_direction_and_a_length_are_the_effects_own_until_given():
    got = _now({**BOX, "anim": {"type": "slide"}})
    assert got == {"t": "slide", "d": "l", "s": 0.6, "out": 0}
    got = _now({**BOX, "anim": {"type": "slide", "dir": "tr", "dur": 2}})
    assert got == {"t": "slide", "d": "tr", "s": 2, "out": 0}
    # one it has not is its first, and nothing is longer than ten seconds
    got = _now({**BOX, "anim": {"type": "wipe", "dir": "tl", "dur": 60}})
    assert got["d"] == "l" and got["s"] == 10
    # going out is its own effect, with its own length
    a = {**BOX, "anim": {"type": "zoom"}, "out": 2,
         "outfx": {"type": "drop"}}
    assert _now(a, True) == {"t": "drop", "d": "", "s": 0.8, "out": 1}
    assert _now({**BOX, "out": 2}, True) == {
        "t": "fade", "d": "", "s": 0.3, "out": 1}


def test_what_is_drawn_or_typed_lasts_as_long_as_there_is_of_it():
    def own(a, t, j="undefined"):
        return _js(f"fxOwn({json.dumps(a)},{{t:'{t}',out:0}},{j})",
                   "textPieces")
    short, long = {"k": "text", "text": "Hi"}, {"k": "text",
                                                 "text": "word " * 200}
    assert own(short, "type") == 1.2 and own(long, "type") == 4
    assert own(TEXT, "type") == 1.2 and own(TEXT, "code") == 1.5
    near = {"k": "arrow", "x1": 10, "y1": 10, "x2": 20, "y2": 10}
    far = {"k": "arrow", "x1": 0, "y1": 0, "x2": 90, "y2": 60}
    assert own(near, "draw") == 0.6 and own(far, "draw") == 1.6
    assert own({"k": "chart"}, "draw") == 1.8


# ---- What is kept ------------------------------------------------------------

def test_nothing_that_is_the_effects_own_is_stored():
    got = _js("""(function(){var o={type:'wipe'},out=[];
      function put(k,v){fxStore(o,k,v);out.push(JSON.stringify(o));}
      put('dir','r');put('dir','l');put('dur',1.234);put('dur',99);
      put('dur',0);return out;})()""")
    assert [json.loads(x) for x in got] == [
        {"type": "wipe", "dir": "r"}, {"type": "wipe"},
        {"type": "wipe", "dur": 1.23}, {"type": "wipe", "dur": 10},
        {"type": "wipe"}]


def test_another_effect_keeps_what_was_asked_for_where_it_can():
    def change(o, t):
        return _js(f"fxChange({json.dumps(o)},'{t}')")
    a = {"type": "slide", "dir": "r", "dur": 2, "order": 3}
    assert change(a, "wipe") == {**a, "type": "wipe"}
    assert change(a, "zoom") == {"type": "zoom", "dur": 2, "order": 3}
    # a corner is no side of a wipe's, and nothing is at once for 2 s
    assert change({**a, "dir": "tl"}, "wipe") == {
        "type": "wipe", "dur": 2, "order": 3}
    assert change(a, "appear") == {"type": "appear", "order": 3}


def test_an_effect_from_another_file_is_kept_the_same_way():
    def read(t, d, s, out="false"):
        return _js(f"fxRead({json.dumps(TEXT)},{{order:1}},'{t}','{d}',{s},"
                   f"{out})")
    assert read("slide", "r", 0.6) == {"order": 1, "type": "slide",
                                       "dir": "r"}
    assert read("slide", "l", 1.5) == {"order": 1, "type": "slide",
                                       "dur": 1.5}
    # PowerPoint's half second is as good as ours, and a side a fade has not
    assert read("fade", "l", 0.5) == {"order": 1, "type": "fade"}
    assert read("nonsense", "", 0) == {"order": 1, "type": "fade"}


def test_leaving_is_kept_apart_from_a_code_boxs_output():
    got = _js("""(function(){
      var r={k:'rect',anim:{type:'fade',order:2}},
        c={k:'code',out:{ok:1,t:'42'}},old={k:'code',out:3},l=[];
      animOutPut(r,2);l.push(animOut(r));       /* not on its own click */
      animOutPut(r,4);l.push(animOut(r),r.out);
      animOutPut(c,1);c.outfx.type='wipe';
      l.push(animOut(c),JSON.parse(JSON.stringify(c)));
      animStays(c);l.push(animOut(c),JSON.parse(JSON.stringify(c)));
      l.push(animOut(old));animOutPut(old,5);l.push(old);
      animStays(r);l.push(r);
      return l;})()""")
    assert got[:3] == [None, 4, 4]
    assert got[3] == 1
    assert got[4] == {"k": "code", "out": {"ok": 1, "t": "42"},
                      "outfx": {"at": 1, "type": "wipe"}}
    assert got[5] is None
    assert got[6] == {"k": "code", "out": {"ok": 1, "t": "42"}}
    # the way an older version kept it
    assert got[7] == 3
    assert got[8] == {"k": "code", "outfx": {"type": "fade", "at": 5}}
    assert got[9] == {"k": "rect", "anim": {"type": "fade", "order": 2}}


def test_the_schema_says_what_is_wrong_with_one():
    def said(a):
        return [(p.path.rsplit(".", 2)[-2:], p.level) for p in validate_deck(
            {"name": "d", "slides": [{"layout": "blank", "annots": [a]}]})]
    good = {**BOX, "anim": {"type": "turn", "dir": "b", "order": 0},
            "out": 1, "outfx": {"type": "dust", "dir": "l", "dur": 2,
                                "after": 0.5}}
    assert said(good) == []
    assert said({**BOX, "anim": {"type": "warp", "order": 0}}) == [
        (["anim", "type"], "warn")]
    assert said({**BOX, "out": 1, "outfx": {"dir": "l"}}) == [
        (["outfx", "dir"], "warn")]
    assert said({**BOX, "out": 1, "outfx": {"dur": "long"}}) == [
        (["outfx", "dur"], "error")]


def test_a_shared_link_that_cannot_animate_cannot_change_how_it_leaves():
    from junoview.server.live import ANIM_OBJECT
    assert {"anim", "out", "outfx"} <= set(ANIM_OBJECT)


# ---- Played ------------------------------------------------------------------

def test_an_exit_is_the_way_in_backwards_or_has_keyframes_of_its_own():
    css = _js("""(function(){var o={};FX.forEach(function(f){
      o[f.id]=[fxCss(fxNow({k:'rect',anim:{type:f.id}})),
        fxCss(fxNow({k:'rect',outfx:{type:f.id}},true))];});return o;})()""")
    assert css["rise"] == ["anIn-rise 0.5s cubic-bezier(.2,.7,.2,1)",
                           "anIn-rise 0.5s cubic-bezier(.2,.7,.2,1)"
                           " reverse forwards"]
    assert css["drop"][1] == "anOut-fall 0.8s linear forwards"
    assert css["swing"][1] == "anOut-loose 1.2s linear forwards"
    # at once is no animation at all
    assert css["appear"] == ["", ""]
    for t, (come, go) in css.items():
        if t in DRAWN | {"appear"}:
            continue
        # it rests at what the object is, and stays gone once it has left
        assert not come.endswith("forwards"), t
        assert go.endswith("forwards"), t


def test_the_kit_goes_into_a_page_on_its_own():
    kit = lift_fn(DECK, "fxKit")
    assert "</" not in kit and "</" not in lift_fn(DECK, "fxFinish")
    for own in ("pres.", "$(", "$$(", "stage.", "fxDef", "markDirty"):
        assert own not in kit, own
    exp = lift_fn(DECK, "exportDeckHtml")
    assert "carry('[data-fx]',[fxKit])" in exp and "String(fxFinish)" in exp


# ---- PowerPoint --------------------------------------------------------------

def _pptx(a: dict, out: bool = False) -> dict:
    return _js(f"fxPptx({json.dumps(a)},{str(out).lower()})")


def test_the_nearest_powerpoint_has_is_named():
    def like(a, t, **more):
        return _pptx({**a, "anim": {"type": t, **more}})["like"]
    assert like(BOX, "wipe") == "" and like(BOX, "clock") == ""
    assert like(BOX, "clock", dir="a") == "Wheel, clockwise"
    assert like(BOX, "draw") == "Wipe" and like(BOX, "dust") == "Dissolve"
    assert like(BOX, "bits") == "Checkerboard" and like(BOX, "blur") == "Fade"
    assert like(TEXT, "code") == "Fade by letter"
    # typed is a letter at a time there too
    got = _pptx({**TEXT, "anim": {"type": "type"}})
    assert got["t"] == "appear" and got["casc"] == "letter"
    assert got["like"] == "" and got["over"] == 1.2
    # an arrow that is drawn is wiped the way it points
    way = {"k": "arrow", "x1": 80, "y1": 20, "x2": 20, "y2": 24}
    assert _pptx({**way, "anim": {"type": "draw"}})["d"] == "r"
    down = {"k": "arrow", "x1": 20, "y1": 10, "x2": 24, "y2": 90}
    assert _pptx({**down, "anim": {"type": "draw"}})["d"] == "t"


def _sent() -> tuple[list[tuple], bytes]:
    """every effect PowerPoint has, in every direction, in on one click and
    out on the next, as the export hands them to pptx.js"""
    rows = _js("""(function(){var l=[];FX.forEach(function(f){
      (f.d||['']).forEach(function(d){var a={k:'rect',
          anim:{type:f.id,dir:d,dur:1.5},outfx:{type:f.id,dir:d,dur:0.7}};
        var i=fxPptx(a),o=fxPptx(a,true);
        if(i.like||o.like||f.w) return;
        l.push([f.id,i.t,i.d,i.s,o.t,o.d,o.s]);});});return l;})()""")
    slides = [{"bg": "#ffffff", "items": [
        {"t": "rect", "x": 20, "y": 20, "w": 30, "h": 30, "fill": "#3399aa",
         "animStep": 0, "animType": r[1], "animDir": r[2], "animDur": r[3],
         "exitStep": 1, "exitType": r[4], "exitDir": r[5], "exitDur": r[6]}
    ]} for r in rows]
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 142.9,
                          "slides": slides})
    return rows, data


@pytest.fixture(scope="module")
def sent():
    return _sent()


def test_every_effect_goes_to_powerpoint_and_comes_back_as_itself(sent):
    rows, data = sent
    assert len(rows) >= 35                      # with their directions
    got = read_pptx(data, "fx.pptx")["spec"]["slides"]
    for row, slide in zip(rows, got, strict=True):
        it = slide["items"][0]
        fx, t, d, _, t2, d2, _ = row
        # (a direction that is not said is the effect's first)
        first = (EFFECTS[t] or ("",))[0], (EFFECTS[t2] or ("",))[0]
        came = (it["animType"], it.get("animDir") or first[0],
                it["animStep"])
        left = (it["outType"], it.get("outDir") or first[1], it["outStep"])
        assert came == (t, d, 0), (fx, came)
        assert left == (t2, d2, 1), (fx, left)
        if fx != "appear":
            assert it["animDur"] == pytest.approx(1.5, abs=0.02), fx
            assert it["outDur"] == pytest.approx(0.7, abs=0.02), fx


def test_an_exit_leaves_nothing_showing_there(sent):
    rows, data = sent
    z = zipfile.ZipFile(io.BytesIO(data))
    for n, row in enumerate(rows, 1):
        x = z.read(f"ppt/slides/slide{n}.xml").decode("utf-8")
        assert 'presetClass="entr"' in x and 'presetClass="exit"' in x, row
        # it is hidden at the end, whatever it did before
        out = x.split('presetClass="exit"')[1]
        assert '<p:strVal val="hidden"/>' in out, row
        # and what comes in is shown first
        come = x.split('presetClass="entr"')[1].split("presetClass=")[0]
        assert '<p:strVal val="visible"/>' in come, row


def test_a_bullet_of_a_real_powerpoint_file_is_a_paragraph_range():
    """`pRg`, in both directions: a build written with any other name is one
    PowerPoint may refuse, and one read by any other name is lost."""
    paras = [{"runs": [{"t": w}]} for w in ("One", "Two")]
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 142.9,
                          "slides": [{"bg": "#ffffff", "items": [
        {"t": "text", "x": 10, "y": 10, "w": 60, "text": "One\nTwo",
         "paras": paras, "sizePct": 4, "animStep": 0, "animType": "wipe",
         "animDir": "l", "animBy": "para"}]}]})
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert '<p:txEl><p:pRg st="0" end="0"/></p:txEl>' in x
    assert "pRange" not in x
    it = read_pptx(data, "b.pptx")["spec"]["slides"][0]["items"][0]
    assert it["animBy"] == "para" and it["animType"] == "wipe"
