"""An equation's and a shape's steps written as code (47i-item-code.js).

steps(eq) is given the equation's LaTeX and steps(shape) what the shape is
like; what they answer becomes the object's steps. It is run, read and kept as
a chart's is (test_chart_code.py). Here is what is different: what each is
given, what it may answer, and what a slip is told. The pane and the show are
driven in test_item_steps_in_a_browser.py.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

from helpers_chart_steps import JS, code_out, code_take, run, same, say
from helpers_js import lift_fn, lift_var
from junoview import assets

# what makes a thing a shape or an equation, the shapes there are and what
# they are called, and the ribbon's own way with points
REAL = assets.load("js/deck/13-shapes.js") + "".join(
    lift_fn(JS, f) for f in (
        "isShapeText", "isShp", "shpTakesWords", "shpWords", "shpBare",
        "shpNameOf", "swOf", "swMm", "swPt", "swShow", "ptToSw", "lineStyle",
        "texIsh", "texInline", "texEnd", "texFrom", "texFind", "isMaths",
        "eqWrap", "eqUnwrap", "pagePt", "sizePt", "ptSize", "sizeMin",
        "sizeMax", "sizeClamp")) + ";" + "".join(
    lift_var(JS, v) + ";" for v in (
        "SHP_WORDKEYS", "SHAPE_LIST", "SHAPE_GLYPH", "SW_REF_H", "SW_DEFAULT",
        "PT_MM")) + """
function lineIcon(id){return id==='ic-bulb'?['bulb','Bulb']:null;}
function fpOf(a){return a.fill&&a.fp||null;}
function defaultLine(){return '#ff6b57';}
function pageOf(){return {mm:[338.67,190.5]};}
"""


def shape(**k):
    return {"k": "rect", "oid": "o1", "x": 10, "y": 20, "w": 30, "h": 40,
            "color": "#1f5fa8", "fill": 1, "fillc": "#9cc4ee", "sw": 3, **k}


def eqn(tex="E = mc^2", **k):
    return {"k": "text", "oid": "o2", "maths": 1, "text": f"$$ {tex} $$",
            "x": 10, "y": 20, "w": 60, "size": 5, "align": "center", **k}


def _take(lang, src, a):
    return code_take(lang, src, a, REAL)


def _eq(body, a=None):
    return _take("javascript", f"function steps(eq) {{ {body} }}", a or eqn())


def _shp(body, a=None):
    return _take("javascript", f"function steps(shape) {{ {body} }}",
                 a or shape())


def _tex(r):
    assert "bad" not in r, r
    return [re.sub(r"^\$+ ?| ?\$+$", "", v["text"]) for v in r["all"]]


@pytest.mark.parametrize("kind,names,a", [
    ("ICD_EG_EQ", ["lines", "solve", "expand", "count", "colour"], eqn()),
    ("ICD_EG_SHP", ["types", "words", "sides", "flake", "flower"], shape())])
def test_every_example_makes_the_same_steps_in_both_languages(kind, names, a):
    got = say(f"{kind}.map(function(g){{return [g[0],chcSrc(g,'javascript'),"
              "chcSrc(g,'python')];})", REAL)
    assert [g[0] for g in got] == names
    for name, js, py in got:
        x, y = _take("javascript", js, a), _take("python", py, a)
        assert "bad" not in x and "bad" not in y, (name, x, y)
        assert x["clicks"] == y["clicks"] and x["clicks"], name
        for v in (x, y):
            for c in v["all"]:
                c.pop("states", None)
        same(x["all"], y["all"], name)
        # the object itself is as it was, for the next time it is run
        now = {k: v for k, v in x["a"].items() if k != "states"}
        assert now == a, name


# --------------------------------------------------------------------------
# an equation


def test_an_equation_is_given_as_latex_and_answers_with_latex():
    r = _eq("return [eq, eq + ' + 1', {tex: 'm = \\\\frac{E}{c^2}'}, 7];")
    assert _tex(r) == ["E = mc^2", "E = mc^2 + 1", r"m = \frac{E}{c^2}", "7"]
    # as itself first, so there is no step for how it arrives
    assert [list(s) for s in r["a"]["states"]] == [["text"]] * 3
    # one on its own is a list of one; and one that is not the equation it
    # has now is what it arrives as
    r = _eq("return 'x = 3';")
    assert r["a"]["states"] == [{"first": 1, "text": "$$ x = 3 $$"}]
    assert r["clicks"] == []


def test_an_equation_in_a_line_stays_in_a_line():
    r = _eq("return [eq, 'x', '$$y$$'];", eqn(text="$E$"))
    assert [v["text"] for v in r["all"]] == ["$E$", "$x$", "$y$"]


def test_a_step_of_an_equation_may_look_different_or_be_elsewhere():
    r = _eq("return [eq, {size: 54, color: '#D0506B', x: 5, y: 60.004}, "
            "{tex: 'x', turn: 10, opacity: 0.5, w: 20}, eq];")
    st = r["a"]["states"]
    # sizes are the points of the size box: 54 of the page's 540 are 10%
    assert st[0] == {"size": 10, "color": "#d0506b", "x": 5, "y": 60}
    assert st[1] == {"text": "$$ x $$", "rot": 10, "op": 0.5, "w": 20}
    # LaTeX alone is another line in the look of the one before
    assert st[2] == {"text": "$$ E = mc^2 $$"}


def test_python_may_answer_with_whatever_a_notebook_shows_as_latex():
    """as SymPy's own do, with the dollars and the style round it"""
    r = _take("python", r'''
class Eq:
    def __init__(self, s): self.s = s
    def __iter__(self): raise RuntimeError("not to be gone through")
    def _repr_latex_(self): return r"$\displaystyle %s$" % self.s
class Plain:
    def _repr_latex_(self): return None
    def __str__(self): return "y"
def steps(eq):
    return [Eq("2 x = 6"), [Eq("x = 3"), dict(tex=Eq(r"\frac{6}{2}"))],
            Plain(), 4.5]
''', eqn())
    assert _tex(r)[1:] == ["2 x = 6", "x = 3", r"\frac{6}{2}", "y", "4.5"]
    assert r["clicks"] == [[1, 2], [3], [4]]


@pytest.mark.parametrize("tex,word", [
    (r"\frac{a}{b}", "frac"), (r"\beta", "beta"), (r"x\times y", "times"),
    (r"\theta", "theta"), (r"\left(x\right)", "right"), (r"\vec v", "vec"),
    (r"a \neq b", "neq"), (r"\text{if}", "text"), (r"a \ne b", "ne"),
    (r"E = h \nu", "nu"), (r"x \to 0", "to")])
def test_a_backslash_lost_in_a_string_is_told_of(tex, word):
    lost = json.loads('"' + tex.replace("\\", "\\\\").replace(
        "\\\\" + word, {"v": "\\u000b"}.get(word[0], "\\" + word[0])
        + word[1:]) + '"')
    r = say("(function(){try{return icdTex(t);}catch(e){return e.message;}})()",
            REAL, t=lost)
    assert f'"\\{word}" lost its backslash' in r and "String.raw" in r
    # and LaTeX that has them all is let be, on as many lines as it likes
    for a, b in ("xy", "ue", "eu", "oo"):
        for tab in ("", "\t", "  "):
            fine = (f"\\begin{{aligned}}\n{tab}{a} &= 1 \\\\\n{tab}{b} &= 2\n"
                    "\\end{aligned}")
            assert say("icdTex(t)", REAL, t=f"$$ {fine} $$") == fine


# --------------------------------------------------------------------------
# a shape


def test_a_shape_is_given_as_what_it_is_like():
    g = say("ICD_SHP.give(a)", REAL, a=shape())
    assert g == {
        "type": "rect", "x": 10, "y": 20, "w": 30, "h": 40, "turn": 0,
        "opacity": 1, "fill": "#9cc4ee", "line": "#1f5fa8", "weight": 2.25,
        "text": "", "size": None, "color": None, "points": None,
        "aspect": 1.7778}
    a = shape(k="text", shape="star5", fh=33, bdc="none", bw=6, text="Hi",
              size=5, fillc="@accent", rot=20, op=0.4, color="@warm")
    for k in ("h", "sw"):
        del a[k]
    g = say("ICD_SHP.give(a)", REAL, a=a)
    assert (g["type"], g["h"], g["line"], g["weight"], g["fill"], g["turn"],
            g["opacity"], g["text"], g["size"], g["color"]) == (
        "star5", 33, None, 4.5, "accent", 20, 0.4, "Hi", 27, "warm")
    # a fill that is no one colour is named, and so is an outline of its own
    assert say("[ICD_SHP.give(a).fill,ICD_SHP.give(b).fill,"
               "ICD_SHP.give(c).points]", REAL,
               a=shape(grad={"a": "#fff", "b": "#000"}), b=shape(fill=0),
               c=shape(shape="free", rings=[[[0, 0], [1, 0], [0, 1]]])) == [
        "gradient", None, [[0, 0], [1, 0], [0, 1]]]


def test_a_shape_says_only_what_is_different():
    r = _shp("return [shape, {type: 'circle', fill: 'warm'}, "
             "{x: 60, turn: 45, line: null}, {h: 20, weight: 4.5, "
             "line: '#000', fill: false}];")
    assert r["a"]["states"] == [
        {"shape": "ellipse", "fillc": "@warm"},
        {"x": 60, "rot": 45, "color": "none"},
        {"h": 20, "sw": 6, "color": "#000000", "fill": 0, "fillc": None}]


def test_the_shape_again_is_the_one_it_began_as():
    """down to what the code was not told of it"""
    a = shape(shape="roundRect", adj=[30000], op=0.6,
              grad={"a": "#ffffff", "b": "#000000"})
    r = _shp("return [shape, {type: 'star', fill: 'red'.length ? '#ff0000' "
             ": 0, opacity: 1, x: 3, text: 'Hi'}, shape];", a)
    base = {k: v for k, v in r["all"][0].items() if k != "states"}
    assert r["all"][1]["shape"] == "star5" and "grad" not in r["all"][1]
    assert r["all"][1]["op"] == 1
    end = r["all"][2]
    assert {k: v for k, v in end.items() if k in base} == base
    assert "text" not in end and "fh" not in end
    # and with something of it changed, that alone is different
    r = _shp("return [{...shape, type: 'circle'}];", a)
    assert r["a"]["states"] == [
        {"first": 1, "shape": "ellipse", "adj": None}]


def test_a_shape_takes_words_and_loses_them():
    r = _shp("return [shape, {text: 'One'}, {text: 'Two', size: 27, "
             "color: '#ffffff', type: 'diamond'}, {text: ''}];")
    one, two, none = r["all"][1:]
    assert (one["k"], one["text"], one["fh"], one["bdc"], one["shape"]) == (
        "text", "One", 40, "#1f5fa8", "rect")
    assert (two["shape"], two["size"], two["color"], two["fh"]) == (
        "rhombus", 5, "#ffffff", 40)
    assert (none["k"], none["shape"], none["h"], none["color"]) == (
        "rect", "rhombus", 40, "#1f5fa8")
    assert "text" not in none
    # words given back as they were keep their bold
    a = shape(k="text", shape="ellipse", fh=40, bdc="#1f5fa8", bw=3, size=4,
              text="Hi", html="<p><b>Hi</b></p>")
    for k in ("h", "sw", "color"):
        del a[k]
    r = _shp("return [shape, {text: 'Ho'}, shape];", a)
    assert [v.get("html") for v in r["all"]] == [a["html"], None, a["html"]]


@pytest.mark.parametrize("said,shp", [
    ("circle", "ellipse"), ("Square", "rect"), ("star", "star5"),
    ("right arrow", "rightArrow"), ("Right-Arrow", "rightArrow"),
    ("rightArrow", "rightArrow"), ("rounded rectangle", "roundRect"),
    ("triangle", "isoTriangle"), ("Six-point star", "star6"),
    ("cylinder", "can"), ("ic-bulb", "ic-bulb")])
def test_a_shape_goes_by_the_name_it_has_in_the_gallery(said, shp):
    assert say("icdType(t)", REAL, t=said) == shp


def test_points_are_fractions_of_its_box():
    r = _shp("return [shape, {points: [[0, 0], [1, 0.33333333], [0.5, 1]]}, "
             "{points: [[[0, 0], [1, 0], [1, 1]], [[0.2, 0.1], [0.4, 0.1], "
             "[0.4, 0.3]]]}, {type: 'circle'}];")
    a, b, c = r["all"][1:]
    assert a["shape"] == "free"
    assert a["rings"] == [[[0, 0], [1, 0.3333], [0.5, 1]]]
    assert len(b["rings"]) == 2
    assert c["shape"] == "ellipse" and "rings" not in c
    # its own outline comes back as it was
    f = shape(shape="free", rings=[[[0, 0], [1, 0], [0, 1]]])
    r = _shp("return [shape, {points: shape.points.map(([x, y]) => [y, x])}, "
             "shape];", f)
    assert r["all"][2]["rings"] == f["rings"] != r["all"][1]["rings"]


def _spots(v, asp=338.67 / 190.5):
    """where the points of a shape are on the slide, in heights of it"""
    c = math.radians(v.get("rot", 0))
    mx, my = (v["x"] + v["w"] / 2) * asp, v["y"] + v["h"] / 2
    out = []
    for p in v["rings"][0]:
        dx, dy = (p[0] - 0.5) * v["w"] * asp, (p[1] - 0.5) * v["h"]
        out.append((mx + dx * math.cos(c) - dy * math.sin(c),
                    my + dx * math.sin(c) + dy * math.cos(c)))
    return out


@pytest.mark.parametrize("turn", [0, 30])
def test_a_box_grows_to_hold_the_points_outside_it(turn):
    r = _shp(f"return [shape, {{points: [[-0.5, 0], [1, 0], [1, 2]], "
             f"turn: {turn}}}, {{fill: '#ff0000'}}, "
             "{points: [[0, 0], [1.5, 0], [1, 1]]}, {x: 50}];")
    a, red, b, moved = r["all"][1:]
    assert a["w"] == 45 and a["h"] == 80
    assert all(0 <= n <= 1 for p in a["rings"][0] for n in p)
    # each is where it would be if a box could be drawn out of
    want = {**shape(rot=turn), "rings": [[[-0.5, 0], [1, 0], [1, 2]]]}
    for p, q in zip(_spots(a), _spots(want), strict=True):
        assert p == pytest.approx(q, abs=0.02)
    assert red["rings"] == a["rings"] and red["w"] == 45
    # the next one's points are of the box as the code has it, not of the
    # one that grew
    assert b["w"] == 45 and b["h"] == 40
    want["rings"] = [[[0, 0], [1.5, 0], [1, 1]]]
    for p, q in zip(_spots(b), _spots(want), strict=True):
        assert p == pytest.approx(q, abs=0.02)
    want["x"] = 50
    assert moved["w"] == 45
    for p, q in zip(_spots(moved), _spots(want), strict=True):
        assert p == pytest.approx(q, abs=0.02)


# --------------------------------------------------------------------------
# slips, and what is stale


@pytest.mark.parametrize("kind,body,words", [
    ("eq", "return null;", "returned nothing. Return a list of equations"),
    ("eq", "return true;", "Equation 1: this is true, not LaTeX"),
    ("eq", "return [];", "returned no equations"),
    ("eq", "return [eq, null];", "Equation 2: this is null, not LaTeX"),
    ("eq", "return [eq, ''];", "Equation 2: it has no LaTeX"),
    ("eq", "return [eq, {latex: 'x'}];",
     '"latex" is not something an equation has. It can have tex, size'),
    ("eq", "return [eq, {x: '4'}];", 'x is not a number: "4"'),
    ("eq", "return [eq, {color: 'blurple'}];", '"blurple" is not a colour'),
    ("eq", "return Array.from({length: 601}, () => eq);",
     "An equation keeps at most 600"),
    ("shape", "return [shape, 'circle'];",
     'Shape 2: this is "circle", not a shape such as {type: "circle"}'),
    ("shape", "return [shape, {type: 'blob'}];",
     'there is no shape called "blob"'),
    ("shape", "return [shape, {type: null}];", "no shape called null"),
    ("shape", "return [shape, {x: 640, w: 1280}];",
     "w is 1280. Places and sizes are percent of the slide"),
    ("shape", "return [shape, {color: '#ff0000'}];",
     "color is of its words, and this shape has none. It has a fill"),
    ("shape", "return [shape, {points: [[0, 0], [1, 1]]}];",
     "points is a list of three or more [x, y]"),
    ("shape", "return [shape, {points: [[0, 0], [1, NaN], [1, 1]]}];",
     "points has [1,null] at place 2, not [x, y]"),
    ("shape", "return [shape, {type: 'exclaim', text: 'Hi'}];",
     "has no room for words"),
    ("shape", "return Array.from({length: 60}, (_, i) => ({points: "
     "Array.from({length: 2000}, (_, j) => [(i + j) % 2, j / 2000])}));",
     "more than 200,000 numbers for the file to carry. Return fewer shapes, "
     "or shapes with fewer points"),
])
def test_a_slip_is_said_in_words(kind, body, words):
    r = (_eq if kind == "eq" else _shp)(body)
    assert words in r.get("bad", ""), r


@pytest.mark.parametrize("lang", ["javascript", "python"])
def test_there_has_to_be_a_function_called_steps(lang):
    for a, says in ((eqn(), "steps(eq)"), (shape(), "steps(shape)")):
        ok, out = code_out(lang, "a = 1", a, REAL)
        assert not ok and "Write a function called steps" in out
        assert says in out


def test_it_is_said_when_what_the_steps_change_is_not_as_it_was():
    code = {"lang": "javascript", "src": "x"}
    a = shape(gen=code, states=[{"shape": "ellipse"}, {"fillc": "#ff0000"}])
    r = run(REAL + f"""var a={json.dumps(a)},out=[];
      a.gen.of=chcMark(a);out.push(chcStale(a));
      a.x=50;out.push(chcStale(a));             // they go along with it
      a.fillc='#00ff00';out.push(chcStale(a));
      a.gen.of=chcMark(a);out.push(chcStale(a));
      a.states[1].x=3;out.push(chcStale(a));    // by hand, which is said
      stpWear(a,1);out.push(chcStale(a));       // on the slide as a step
      stpOff(a);
      a.gen.src='y';out.push(chcStale(a));
      out.push(chcStaleSays(a));
      console.log(JSON.stringify(out));""")
    assert r[:-1] == [False, False, True, False, False, False, True]
    assert "the shape it starts from has changed" in r[-1]
    e = eqn(gen=code, states=[{"text": "$$ x $$"}])
    assert say("""(function(){var out=[];
      a.gen.of=chcMark(a);out.push(chcStale(a));
      a.size=9;out.push(chcStale(a));
      a.text='$$ y $$';out.push(chcStale(a));return out;})()""",
               REAL, a=e) == [False, False, True]


def test_the_examples_in_the_guide_run():
    """PRESENTATIONS.md's own, as they are printed there"""
    guide = (Path(__file__).resolve().parent.parent / "PRESENTATIONS.md"
             ).read_text(encoding="utf-8")
    part = guide.split("### Equation and shape steps written as code")[1]
    eq, shp = [b.split("```")[0] for b in part.split("```python\n")[1:3]]
    r = _take("python", eq, eqn())
    assert "bad" not in r and len(r["clicks"]) > 1, r
    r = _take("python", shp, shape())
    assert "bad" not in r and len(r["clicks"]) > 1, r
    # and every key it lists is one they have
    said = {}
    table = part.split("| --- | --- | --- |\n")[1].split("\n\n")[0]
    for row in table.splitlines():
        cells = row.split("|")
        for k in cells[1].replace("`", "").replace(",", " ").split():
            said[k] = cells[2]
    for kind, word in (("equation", "equation"), ("shape", "shape")):
        assert sorted(k for k, of in said.items() if word in of) == sorted(
            say(f"ICD_KEYS.{kind}.filter(function(k){{"
                "return k!=='aspect';})", REAL))
