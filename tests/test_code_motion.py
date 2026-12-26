"""Movement written as code: Animation > Code animation.

An object's code path carries JavaScript or Python that says where it is from
moment to moment. The code runs once, in the editor; what it said is kept as
numbers and is all that is ever played. Here the program that is run, what is
read back from it and what plays it are run: the JavaScript in Node, the
Python in this Python. The pane and the show are driven in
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
PART = assets.load("js/deck/48g-code-motion.js")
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


EXAMPLES = ["bounce", "orbit", "pendulum", "spring", "wave", "spiral",
            "throw", "walk", "heart"]


def test_every_example_says_the_same_in_both_languages():
    got = _say("CDM_EG.map(function(g){return [g[0],cdmEgSrc(g,'javascript'),"
               "cdmEgSrc(g,'python')];})")
    assert [g[0] for g in got] == EXAMPLES
    for name, js, py in got:
        a = _read(_out("javascript", js))["rows"]
        b = _read(_out("python", py))["rows"]
        assert a and b, name
        if name == "walk":     # random: only its start is said
            assert a[0][0][:2] != a[0][-1][:2] and b[0][0][:2] != b[0][-1][:2]
            continue
        for ra, rb in zip(a, b, strict=True):
            for x, y in zip(ra, rb, strict=True):
                assert x == pytest.approx(y, abs=2e-4), name


def test_the_examples_begin_or_end_where_the_object_is():
    """one that plays once and stays is not left askew"""
    for name in ("spring", "spiral"):
        src = _say(f"cdmEgSrc(cdmEg('{name}'),'javascript')")
        end = _read(_out("javascript", src))["rows"][0][-1]
        assert end == pytest.approx([0, 0, 0, 1, 1, 1], abs=1e-3), name


@pytest.mark.parametrize("lang,src", [
    ("javascript", "console.log('hi');\n"
     "const frame = (t, o) => [o.i * 10 + t, o.time];"),
    ("python", "print('hi')\nframe = lambda t, o: (o.i * 10 + t, o.time)")])
def test_what_frame_is_told_and_may_answer(lang, src):
    r = _read(_out(lang, src))
    assert r["said"] == "hi"
    assert r["rows"][0][0] == [0, 0, 0, 1, 1, 1]
    assert r["rows"][1][-1] == [11, 2, 0, 1, 1, 1]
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


def test_powerpoint_gets_where_it_goes():
    a = {"k": "rect", "paths": [CODE, {**CODE, "at": 1,
                                       "pts": [[0, 0]] * 3}]}
    out = _say(f"mopPptxList({json.dumps(a)},[0,1],null)")
    assert len(out) == 1 and out[0]["d"].startswith("M 0 0 L 0.3 0 L 0.3 0.1")
    assert "code animation" in JS


def test_the_format_is_written_down():
    said = ANNOT_COMMON["paths"][1]
    doc = (Path(__file__).resolve().parent.parent / "DECK-FORMAT.md"
           ).read_text(encoding="utf-8")
    for w in ("`code`", "`src`", "`lang`", "`tr`"):
        assert w in said and w in doc


