"""Moves: Animation > Moves.

A move is a motion path of kind ``code``. It carries JavaScript or Python that
says where its object is from moment to moment, picked from a gallery or
written. The code runs once, in the editor; what it said is kept as numbers
and is all that is ever played. Here the program that is run, what is read
back from it, the gallery and what plays it are run: the JavaScript in Node,
the Python in this Python. The pane and the show are driven in
test_code_motion_in_a_browser.py.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.deck_schema import ANNOT_COMMON

JS = assets.deck_js()
PATHS = assets.load("js/deck/48e-motion-path.js")
PART = "".join(assets.load(f"js/deck/{n}.js") for n in (
    "48g-code-motion", "48g2-moves", "48k-knobs"))
JOB = {"count": 31, "dur": 2, "aspect": 1.7778,
       "on": [{"i": 0, "n": 2, "x": 10, "y": 20, "w": 12, "h": 9},
              {"i": 1, "n": 2, "x": 40, "y": 20, "w": 12, "h": 9}]}


def _node(code):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        return subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=60)


def _run(code):
    r = _node("var printAll=0,mode='edit',AN_NS='x';"
              + lift_fn(JS, "animAfterSec") + PATHS + PART + code)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _say(expr):
    return _run(f"console.log(JSON.stringify({expr}));")


def _program(lang, src, job=None):
    return _say(f"cdmProgram({json.dumps(lang)},{json.dumps(src)},"
                f"{json.dumps(job or JOB)})")


def _out(lang, src, job=None):
    """what the runner would hand back: the output, and an error's words"""
    prog = _program(lang, src, job)
    if lang == "javascript":
        r = _node(prog)
        return r.stdout + r.stderr
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(prog, "<code box>", "exec"), {})
        except Exception as e:  # noqa: BLE001
            print(f"{type(e).__name__}: {e}")
    return buf.getvalue()


def _read(out, n=2, count=31, lines=99):
    return _say(f"cdmRead({json.dumps(out)},{n},{count},{lines})")


ALONE = ("bounce roll orbit eight bump walk pulse grow wobble shake jump "
         "spin flip blink heart jelly tada pendulum toss dim "
         "drop spring swoop spiral leaf throw loose rocket drain").split()
MANY = ("wave swap shuffle lineup carousel planets cradle domino gather deal "
        "explode").split()
#: random, or so jumpy that the last digit of a sine decides where it goes
LOOSE = {"walk", "shuffle", "bump"}


@pytest.fixture(scope="module")
def moves():
    """every move of the gallery, run in both languages for three objects:
    {id: (its entry, rows in JavaScript, rows in Python)}"""
    if js_engine() is None:
        pytest.skip("no JS engine")
    job = {"count": 61, "dur": 3, "aspect": 1.7778, "on": [
        {"i": i, "n": 3, "x": 12 + 28 * i, "y": 40 + 5 * i, "w": 14, "h": 18}
        for i in range(3)]}
    got = _run("var J=" + json.dumps(job) + ",lines=[],log=console.log,out={};"
               "CDM_EG.forEach(function(g){lines=[];"
               "console.log=function(t){lines.push(t);};"
               "try{new Function(cdmProgram('javascript',cdmEgSrc(g),J))();}"
               "catch(e){lines.push(String(e));}"
               "console.log=log;"
               "out[g[0]]=[g,lines.join('\\n'),"
               "cdmProgram('python',cdmEgSrc(g,'python'),J)];});"
               "log(JSON.stringify(out));")
    outs = []
    for name, (_e, js, py) in got.items():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(py, name, "exec"), {})
        outs += [js, buf.getvalue()]
    read = _say(f"{json.dumps(outs)}.map(function(o){{"
                "var r=cdmRead(o,3,61,99);return [r.rows,r.said];})")
    bad = [r[1] for r in read if not r[0]]
    assert not bad, bad
    return {n: (got[n][0], read[2 * i][0], read[2 * i + 1][0])
            for i, n in enumerate(got)}


def test_the_gallery(moves):
    assert list(moves) == [*ALONE, *MANY, "own"]
    names = [e[1] for e, _a, _b in moves.values()]
    assert len(set(names)) == len(names)
    for name, (e, _a, _b) in moves.items():
        more = e[5]
        assert bool(more.get("many")) == (name in MANY), name
        assert set(more) <= {"in", "out", "many", "back", "flip", "at"}
        # each says what it does in a few words, and only one's own has no sort
        assert e[6] and not e[6].endswith(".") and len(e[6]) < 80, name
        assert bool(e[2]) == (name != "own")
        assert 0.4 <= e[3] <= 15 and 0 <= e[4] <= 10


def test_every_move_says_the_same_in_both_languages(moves):
    for name, (_e, a, b) in moves.items():
        if name in LOOSE:
            assert all(any(m != r[0] for m in r) for r in (a[0], b[0])), name
            continue
        for ra, rb in zip(a, b, strict=True):
            for x, y in zip(ra, rb, strict=True):
                assert x == pytest.approx(y, abs=2e-4), name


def test_every_move_has_the_same_sliders_in_both_languages(moves):
    got = _say("CDM_EG.map(function(g){return ['javascript','python'].map("
               "function(l){return knobsOf(cdmEgSrc(g,l),l).map(function(k){"
               "return [k.name,k.kind,k.label,k.value,k.lo,k.hi,k.step];});});})")
    for (name, (_e, _a, _b)), (js, py) in zip(moves.items(), got,
                                              strict=True):
        assert js and js == py, name


def test_where_the_moves_begin_and_end(moves):
    """one that brings its object in ends where the object is, one that takes
    it away ends off the slide or out of sight, and the others are back"""
    still = [0, 0, 0, 1, 1, 1]
    # (a domino that fell lies where it fell, what grew stays grown, and what
    # was dimmed stays dim)
    away = {"bounce", "roll", "walk", "swap", "shuffle", "lineup", "domino",
            "grow", "dim"}
    for name, (e, rows, _b) in moves.items():
        more, first, last = e[5], rows[0][0], rows[0][-1]
        if more.get("in"):
            assert last == pytest.approx(still, abs=2e-3), name
            # and is not on the slide before it
            x, y = 12 + first[0] + 14, 40 + first[1] + 18
            assert first[5] < 0.02 or min(first[3:5]) < 0.02 \
                or not (0 < x < 114 and 0 < y < 118), name
        elif more.get("out"):
            x, y = 12 + last[0] + 14, 40 + last[1] + 18
            assert last[5] < 0.02 or min(last[3:5]) < 0.02 \
                or not (0 < x < 114 and 0 < y < 118), name
        elif name not in away and not more.get("back") and name != "own":
            # full turns are no turn at all
            end = [*last[:2], (last[2] + 180) % 360 - 180, *last[3:]]
            assert end == pytest.approx(still, abs=2e-3), name


def test_some_code_knows_which_move_it_is():
    src = _say("cdmEgSrc(cdmEg('bounce'))")
    moved = _say(f"knobSet({json.dumps(src)},'javascript','high',62)")
    assert "= 62" in moved
    assert _say(f"cdmIs({json.dumps(moved)},'javascript')[0]") == "bounce"
    assert _say(f"cdmIs({json.dumps(moved + 'x')},'javascript')") is None
    said = _say(f"[{{eg:'bounce',src:'mine'}},{{src:{json.dumps(moved)}}},"
                "{src:'mine'},{eg:'own',src:'mine'}].map(cdmName)")
    assert said == ["Bounce", "Bounce", "Your own", "Your own"]


def test_it_goes_the_way_there_is_room():
    def far(x, y=40, name="bounce"):
        return _say(f"knobsOf(cdmFit(cdmEgSrc(cdmEg('{name}')),'javascript',"
                    f"cdmEg('{name}'),[{{x:{x},y:{y},w:10,h:10}}]),"
                    "'javascript')[0].value")
    assert far(10) == 40 and far(80) == -40
    assert far(80, name="shake") == far(10, name="shake")


def test_they_are_counted_as_they_stand():
    def row(*boxes):
        on = [{"n": i, "r": dict(zip("xywh", b, strict=True))}
              for i, b in enumerate(boxes)]
        return [o["n"] for o in _say(f"cdmRow({json.dumps(on)},1.7778)")]
    # from the left, whatever order they were drawn in
    assert row((60, 10, 9, 9), (5, 14, 9, 9), (30, 12, 9, 9)) == [1, 2, 0]
    # one above the other: from the top
    assert row((10, 70, 9, 9), (12, 5, 9, 9), (11, 40, 9, 9)) == [1, 2, 0]
    assert row((10, 10, 9, 9)) == [0]


DOOR = "".join(lift_fn(JS, n) + "\n" for n in ("animOrders",))


def test_the_click_a_move_brings_them_in_on():
    """The one the first of them arrives on; for what was there from the
    start, a new one before anything else it does."""
    def door(annots, on, at=9):
        return _run(DOOR + f"var s={{annots:{json.dumps(annots)}}};"
                    f"var on={json.dumps(on)}.map(function(i){{"
                    "return {a:s.annots[i],p:s.annots[i].paths[0]};});"
                    f"var n=cdmDoor(s,on,{at});"
                    "console.log(JSON.stringify([n,s.annots.map(function(a){"
                    "return [a.anim?a.anim.order:null,a.out==null?null:a.out,"
                    "a.paths.slice(1).map(function(p){return p.at;})];})]));")
    new = {"at": 9, "k": "code"}
    fade = {"type": "fade"}
    # last, when they do nothing else
    assert door([{"paths": [new]}], [0]) == [9, [[None, None, []]]]
    # where the first of them already comes in
    got = door([{"anim": {**fade, "order": 4}, "paths": [new]},
                {"anim": {**fade, "order": 2}, "paths": [new]}], [0, 1])
    assert got[0] == 2
    # before the click it moves on, and that and all after it one later
    got = door([{"paths": [new, {"at": 1, "k": "line"}], "out": 3},
                {"anim": {**fade, "order": 0}, "paths": []},
                {"anim": {**fade, "order": 2}, "paths": []}], [0])
    assert got == [1, [[None, 4, [2]], [0, None, []], [3, None, []]]]


def test_its_small_picture():
    g = "cdmEg('bounce')"
    # through it, then a moment's rest, then again
    assert _say(f"[0,1300,2600,3200,3300].map(function(t){{return movK({g},t);"
                "}).map(function(v){return +v.toFixed(3);})") \
        == [0, 0.5, 1, 1, 0]
    # there and back, with no rest
    g = "cdmEg('bump')"
    d = _say(g)[3] * 1000
    assert _say(f"[0,{d},{1.5 * d}].map(function(t){{return movK({g},t);}})") \
        == [0, 1, 0.5]
    assert _say("movAt([[0,0,0,1,1,1],[10,20,90,3,1,0]],0.5)") \
        == [5, 10, 45, 2, 1, 0.5]


@pytest.mark.parametrize("lang,src", [
    ("javascript", "console.log('hi');\n"
     "const frame = (t, o) => [o.i * 10 + t, o.time];"),
    ("python", "print('hi')\nframe = lambda t, o: (o.i * 10 + t, o.time)")])
def test_what_frame_is_told_and_may_answer(lang, src):
    r = _read(_out(lang, src))
    assert r["said"] == "hi"
    assert r["rows"][0][0] == [0, 0, 0, 1, 1, 1]
    assert r["rows"][1][-1] == [11, 2, 0, 1, 1, 1]
    # every one's box, in a list of its own each time
    ask = {"javascript": "function frame(t, o) { const b = o.all.pop(); "
                         "return { x: b.x, y: o.all.length }; }",
           "python": "def frame(t, o):\n    b = o.all.pop()\n"
                     "    return dict(x=b.x, y=len(o.all))"}[lang]
    assert _read(_out(lang, ask))["rows"][0][-1][:2] == [40, 1]
    # frame(t) will do
    one = {"javascript": "function frame(t) { return { x: t }; }",
           "python": "def frame(t): return dict(x=t)"}[lang]
    assert _read(_out(lang, one))["rows"][0][-1][0] == 1
    # a size of both ways, and one of its own
    body = {"javascript": "function frame(t, o) { return "
                          "{ scale: 2, scaleY: 3 }; }",
            "python": "def frame(t, o): return dict(scale=2, scaleY=3)"}[lang]
    assert _read(_out(lang, body))["rows"][0][0] == [0, 0, 0, 2, 3, 1]


@pytest.mark.parametrize("lang,src,words", [
    ("javascript", "var a = 1;", "Write a function called frame"),
    ("python", "a = 1", "Write a function called frame"),
    ("javascript", "function frame(t) { return { z: 1 }; }", 'returned "z"'),
    ("python", "def frame(t, o): return dict(z=1)", "returned 'z'"),
    ("javascript", "function frame(t) { return { x: 1 / 0 }; }",
     "x is not a number at t = 0"),
    ("python", "def frame(t, o): return dict(x=float('nan'))",
     "x is not a number at t = 0"),
    ("javascript", "function frame(t) {}", "frame returned undefined"),
    ("python", "def frame(t, o): pass", "frame returned None")])
def test_a_slip_is_said_in_words(lang, src, words):
    out = _out(lang, src)
    assert words in out
    assert _read(out)["rows"] is None


def test_an_error_names_only_the_lines_that_were_typed():
    tb = ('Traceback (most recent call last):\n'
          '  File "<code box>", line 44, in <module>\n'
          '  File "<code box>", line 30, in _jv_motion\n'
          '  File "<code box>", line 2, in frame\n'
          'ZeroDivisionError: division by zero\n')
    assert _read(tb, lines=3)["said"] == (
        'Traceback (most recent call last):\n'
        '  File "<code box>", line 2, in frame\n'
        'ZeroDivisionError: division by zero')
    ours = tb.replace("line 2, in frame", "line 20, in num")
    assert _read(ours, lines=3)["said"] == "ZeroDivisionError: division by zero"
    assert _read("Error: no (line 12)", lines=3)["said"] == "Error: no"
    assert _read("Error: no (line 2)", lines=3)["said"] == "Error: no (line 2)"


def test_what_was_printed_and_not_ended_is_not_in_the_way():
    got = _read(_out("python", "def frame(t, o):\n    if t == 0:\n"
                     "        print('start', end='')\n    return dict(x=t)"))
    assert got["said"] == "startstart" and len(got["rows"]) == 2


def test_only_numbers_come_back():
    ok = [[[0, 0, 0, 1, 1, 1]] * 31] * 2
    mark = _say("CDM_MARK")
    assert _read(mark + json.dumps(ok))["rows"] == ok
    for bad in ([ok[0]], [ok[0], ok[0][:-1]], [ok[0], [["1"] * 6] * 31],
                [ok[0], [[0] * 5] * 31], {"0": 1}, None):
        assert _read(mark + json.dumps(bad))["rows"] is None
    assert _read(mark + "{")["rows"] is None


def test_what_is_kept():
    still = _say("cdmTrack([[0,0,0,1,1,1],[5,1,0,1,1,1]])")
    assert still == {"pts": [[0, 0], [5, 1]]}
    t = _say("cdmTrack([[0,0,0,1,1,1],[9e9,0,90,2,1,-3]])")
    assert t == {"pts": [[0, 0], [1000, 0]],
                 "tr": {"turn": [0, 90], "sx": [1, 2], "op": [1, 0]}}
    # 30 a second, within bounds
    assert _say("[cdmCount(2),cdmCount(0.1),cdmCount(60),cdmCount('x')]") \
        == [61, 31, 481, 61]


CODE = {"at": 0, "k": "code", "pts": [[0, 0], [30, 0], [30, 10]],
        "tr": {"turn": [0, 90, 180], "sx": [1, 1, 2], "op": [1, 0.5, 0.5]},
        "ease": "linear"}


def test_a_code_path_is_one_only_when_every_moment_is_a_number():
    def ok(**k):
        return _say(f"mopOk({json.dumps({**CODE, **k})})")
    assert ok() and ok(tr=None)
    for tr in ([], {"turn": [0, 1]}, {"turn": [0, "1", 2]}, {"left": [1] * 3},
               {"toString": [1] * 3}, 4):
        assert ok(tr=tr) is False, tr


def test_what_plays_it():
    # by time and not by length: the short second half takes as long
    m = _say(f"mopSpec({json.dumps(CODE)},16/9)")
    assert m["k"] == [[-30, -10, 0], [0, -10, 0.5], [0, 0, 1]]
    # from how it comes to rest; sizes and opacities over the object's own
    assert m["t"] == [-180, -90, 0]
    a = {"k": "rect", "op": 0.5, "paths": [CODE, {**CODE, "at": 1}]}
    m = _say(f"mopSpec({json.dumps(CODE)},1,null,mopTrBase({json.dumps(a)},1))")
    assert m["s"] == [[2, 1], [2, 1], [4, 1]]
    assert m["o"] == [0.25, 0.125, 0.125]
    # an ordinary path is given nothing more than it was
    line = {"at": 0, "k": "line", "pts": [[0, 0], [30, 10]]}
    assert set(_say(f"mopSpec({json.dumps(line)},1)")) == set("kdenbw")


def test_its_keyframes():
    frames = _run("var got;mopMove({animate:function(k){got=k;return {};}},"
                  f"mopSpec({json.dumps(CODE)},1),1000,500,0);"
                  "console.log(JSON.stringify(got));")
    assert [f["offset"] for f in frames] == [0, 0, 0.5, 0.5, 1, 1]
    assert frames[0] == {"offset": 0, "translate": "-300.00px -50.00px",
                         "rotate": "-180deg"}
    # an opacity cannot be added to the one the object has
    assert frames[1] == {"offset": 0, "composite": "replace", "scale": "1 1",
                         "opacity": 1}


def test_powerpoint_gets_what_it_does():
    """from moment to moment, and the second goes on from the first
    (test_moves_in_powerpoint.py has the file)"""
    a = {"k": "rect", "paths": [CODE, {**CODE, "at": 1}]}
    one, two = _say(f"mopPptxList({json.dumps(a)},[0,1],null)")
    assert one["keys"] == {
        "x": [[0, 0], [0.5, 0.3], [1, 0.3]], "y": [[0, 0], [0.5, 0], [1, 0.1]],
        "turn": [[0, 0], [1, 180]], "w": [[0, 1], [0.5, 1], [1, 2]],
        "op": [[0, 1], [0.5, 0.5], [1, 0.5]]}
    assert two["keys"]["x"] == [[0, 0.3], [0.5, 0.6], [1, 0.6]]
    assert two["keys"]["turn"] == [[0, 180], [1, 360]]
    assert two["keys"]["w"] == [[0, 2], [0.5, 2], [1, 4]]
    assert two["keys"]["op"] == [[0, 0.5], [0.5, 0.25], [1, 0.25]]


def test_the_format_is_written_down():
    said = ANNOT_COMMON["paths"][1]
    doc = (Path(__file__).resolve().parent.parent / "DECK-FORMAT.md"
           ).read_text(encoding="utf-8")
    for w in ("`code`", "`src`", "`lang`", "`tr`", "`eg`", "`g`", "`in`"):
        assert w in said and w in doc


