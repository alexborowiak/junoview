"""A chart's steps written as code (47e-chart-code.js).

The code is one function, steps(chart), and answers with the charts the
chart goes through. It is run once, in the editor; what it said becomes the
chart's steps. Here the program that is run, what is made of its answer and
what an answer that will not do is told are run: the JavaScript in Node, the
Python in this Python. The pane and the show are driven in
test_chart_steps_in_a_browser.py.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
from pathlib import Path

import pytest

from helpers_chart_steps import QUARTERS, chart, node, run, say
from junoview import assets

NAMES = ["turn", "grow", "one", "race", "wave", "sample"]


def _out(lang, src, a=None):
    """what the runner would hand back: whether it ran, and the output with
    an error's words"""
    prog = say("chcProgram(lang,src,chcGive(a))", lang=lang, src=src,
               a=a or chart())
    if lang == "javascript":
        r = node(prog)
        return r.returncode == 0, r.stdout + r.stderr
    buf, ok = io.StringIO(), True
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(prog, "<code box>", "exec"), {})
        except Exception as e:  # noqa: BLE001
            print(f"{type(e).__name__}: {e}")
            ok = False
    return ok, buf.getvalue()


def _take(lang, src, a=None):
    """the chart, once its code has run; or the words of what went wrong"""
    a = a or chart()
    ok, out = _out(lang, src, a)
    return say("""(function(){
      var got=cdmSaid(out,CHC_MARK,999);
      if(!ok) return {bad:got.said};
      try{chcPut(a,chcRead(got.ans,a));}catch(e){return {bad:e.message};}
      return {a:a,all:chsAll(a),clicks:chsGroups(a),said:got.said};
    })()""", ok=ok, out=out, a=a)


def _js(body, a=None):
    return _take("javascript", f"function steps(chart) {{ {body} }}", a)


def _same(a, b, at=""):
    """the same but for the last digits of a number"""
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _same(x, y, f"{at}[{i}]")
    elif isinstance(a, (int, float)):
        assert a == pytest.approx(b, abs=1e-6), at
    else:
        assert a == b, at


def test_every_example_makes_the_same_steps_in_both_languages():
    got = say("CHC_EG.map(function(g){return [g[0],chcSrc(g,'javascript'),"
              "chcSrc(g,'python')];})")
    assert [g[0] for g in got] == NAMES
    for name, js, py in got:
        a, b = _take("javascript", js), _take("python", py)
        assert "bad" not in a and "bad" not in b, (name, a, b)
        assert a["clicks"] == b["clicks"], name
        if name != "sample":              # random
            for v in (a, b):
                for c in v["all"]:
                    c.pop("states", None)
            _same(a["all"], b["all"], name)
        # what it was given is as it was, for the next time it is run
        assert a["a"]["cats"] == QUARTERS, name
        assert a["a"]["series"] == chart()["series"], name


def test_the_first_is_how_it_arrives():
    # the chart as it is: it arrives as itself, and has one step
    r = _js("return [chart, {type: 'line'}];")
    assert r["a"]["states"] == [{"ct": "line"}]
    # any other: the chart is only its numbers, and is never shown
    r = _js("return [{type: 'line'}, {type: 'pie'}];")
    assert r["a"]["ct"] == "bar"
    assert r["a"]["states"] == [{"first": 1, "ct": "line"}, {"ct": "pie"}]
    assert r["clicks"] == [[1]]


def test_a_list_in_the_list_is_one_click():
    r = _js("return [chart, [{title: 'a'}, {title: 'b'}, {title: 'c'}], "
            "{title: 'd'}];")
    assert r["clicks"] == [[0, 1, 2], [3]]
    assert [s.get("on") for s in r["a"]["states"]] == [None, 1, 1, None]
    # about four seconds in all, unless they say
    assert [s.get("dur") for s in r["a"]["states"]] == [None] * 4
    many = _js("return [chart, Array.from({length: 40}, (_, i) => "
               "({title: 't' + i}))];")
    assert {s.get("dur") for s in many["a"]["states"]} == {0.1}
    said = _js("return [chart, [{title: 'a', seconds: 2}, {title: 'b', "
               "seconds: 0.5}]];")
    assert [s["dur"] for s in said["a"]["states"]] == [2, 0.5]


def test_a_list_that_is_first_plays_as_the_slide_opens():
    r = _js("return [[{title: 'a'}, {title: 'b'}, {title: 'c'}], "
            "{title: 'd'}];")
    st = r["a"]["states"]
    assert st[0] == {"first": 1, "title": "a"}
    assert st[1]["after"] == 0.1 and "on" not in st[1]
    assert st[2]["on"] == 1
    assert r["clicks"] == [[1, 2], [3]]


def test_a_step_may_wait_or_take_its_time():
    r = _js("return [chart, {type: 'line', seconds: 2.5}, "
            "{type: 'pie', after: 3}];")
    assert r["a"]["states"] == [{"dur": 2.5, "ct": "line"},
                                {"after": 3, "ct": "pie"}]


def test_what_is_left_out_is_as_it_was_and_chart_is_how_it_began():
    r = _js("return [chart, {type: 'line', title: 'b', labels: true, "
            "ylim: [0, 40], stack: true, legend: 'top', colors: "
            "{North: '#abc'}}, {title: 'c'}, chart];")
    one, two, three, last = r["all"]
    assert (three["ct"], three["title"]) == ("line", "c")
    assert three["labels"] == 1 and (three["ymin"], three["ymax"]) == (0, 40)
    assert three["legpos"] == "top" and three["stack"] == 1
    for q in ("ct", "cats", "series", "title"):
        assert last[q] == one[q], q
    assert not {"labels", "ymin", "ymax", "stack", "legpos", "leg"} & set(last)


def test_the_same_numbers_are_not_kept_twice():
    a = chart(series=[{"name": "North", "ys": [0.123456789012, 2, 3, 4]}])
    r = _js("return [chart, {type: 'line', x: chart.x, y: chart.y}];", a)
    assert r["a"]["states"] == [{"ct": "line"}]
    assert r["a"]["series"] == a["series"]


def test_a_series_left_out_is_hidden_and_keeps_its_place():
    """and its place is its colour: South must not turn blue alone"""
    r = _js("return [chart, {y: {South: [1, 2, 3, 4]}}, chart];")
    se = r["all"][1]["series"]
    assert [(s["name"], bool(s.get("hide"))) for s in se] == [
        ("North", True), ("South", False)]
    assert r["all"][2]["series"] == r["all"][0]["series"]
    # with other categories, what is hidden must not add its own
    r = _js("return [chart, {x: ['a'], y: {South: [5]}}];")
    assert r["all"][1]["series"][0]["ys"] == []
    # hidden by name, and shown again
    r = _js("return [chart, {hide: ['North']}, {hide: []}];")
    assert [[bool(s.get("hide")) for s in v["series"]]
            for v in r["all"]] == [[False, False], [True, False],
                                   [False, False]]


def test_a_series_keeps_what_was_chosen_for_it():
    a = chart(series=[
        {"name": "North", "ys": [1, 2, 3, 4], "color": "#aa0000", "own": 1,
         "trend": 1, "err": [1, 1, 1, 1]},
        {"name": "North", "ys": [4, 3, 2, 1]}])
    r = _js("const y = {...chart.y}; y['North'] = [2, 4, 6, 8]; "
            "return [chart, {y}];", a)
    one, two = r["all"][1]["series"]
    assert one["ys"] == [2, 4, 6, 8]
    assert one["color"] == "#aa0000" and one["trend"] == 1
    assert "err" not in one      # they were for the other numbers
    # two of one name are told apart
    assert two["ys"] == [4, 3, 2, 1]


def test_no_number_is_a_gap_where_a_blank_is_one():
    # NaN, None and null alike, in a line and in a scatter
    for lang, src in (
            ("python", "def steps(chart):\n    return [chart] + [dict(type=t, "
             "y=dict(North=[1, None, float('nan'), 4])) "
             "for t in ('line', 'scatter')]"),
            ("javascript", "function steps(chart) { return [chart].concat("
             "['line', 'scatter'].map(type => ({type, "
             "y: {North: [1, null, NaN, 4]}}))); }")):
        r = _take(lang, src)
        assert [c["series"][0]["ys"] for c in r["all"][1:]] == [
            [1, None, None, 4]] * 2, r
    # a bar has no gap to show: there it is a slip, and said
    assert "no number at Q2" in _js(
        "return [chart, {type: 'area', y: {North: [1, null, 3, 4]}}];")["bad"]


def test_an_answer_comes_back_whole_whatever_was_printed():
    """what the runner keeps of a Python run's output stops at a million
    characters; the charts it was asked for do not"""
    body = assets.load("js/deck/53c-code-run.js").split(
        "var CB_PY_RUNNER=[")[1].split("].join")[0]
    runner: dict = {}
    exec("\n".join(re.findall(r"'([^']*)'", body)), runner)
    prog = say("chcProgram('python',src,chcGive(a))", a=chart(), src="\n".join((
        "def steps(chart):",
        "    print('x' * 1200000, end='')",
        "    ys = [i / 7 for i in range(60000)]",
        "    return [chart, dict(type='hist', y=dict(North=ys))]")))
    ok, out = json.loads(runner["_jv_run"](prog))[:2]
    assert ok and len(out) > 2_000_000
    assert say("""(function(){
      var g=cdmSaid(out,CHC_MARK,99);
      return [g.said.length,g.ans.length,g.ans[1].y.North.length];
    })()""", out=out) == [1_000_000, 2, 60_000]


@pytest.mark.parametrize("body,words", [
    ("", "steps() returned nothing"),
    ("return [];", "returned no charts"),
    ("return 5;", "steps() returned 5"),
    ("return [chart, 5];", "Chart 2: this is 5, not a chart"),
    ("return [chart, {tpye: 'line'}];", 'Chart 2: "tpye" is not something'),
    ("return [chart, {type: 'sankey'}];", 'no chart type "sankey"'),
    ("return [chart, {x: ['a']}];", 'Chart 2: "North" has 4 numbers and x '
     "has 1"),
    ("return [chart, {y: {North: [1, NaN, 3, 4]}}];",
     'Chart 2: "North" has no number at Q2'),
    ("return [chart, {y: {North: ['1', 2, 3, 4]}}];",
     'Chart 2: "North" has "1" at Q1'),
    ("return [chart, {ylim: 5}];", "ylim is the lowest and the highest"),
    ("return [chart, {hide: 'East'}];", 'no series "East" to hide'),
    ("return [chart, {hide: ['North', 'South']}];", "no numbers to draw"),
    ("return [chart, {colors: {East: '#fff'}}];", 'no series "East"'),
    ("return [chart, {colors: 'blurple'}];", '"blurple" is not a colour'),
    ("return [chart, {legend: 'up'}];", "legend is top, right"),
    ("return Array.from({length: 601}, () => chart);", "at most 600"),
    ("return Array.from({length: 101}, () => ({type: 'hist', "
     "y: {a: Array.from({length: 2000}, (_, i) => i)}}));",
     "more than 200,000 numbers"),
])
def test_a_slip_is_said_in_words(body, words):
    r = _js(body)
    assert words in r.get("bad", ""), r


@pytest.mark.parametrize("lang", ["javascript", "python"])
def test_there_has_to_be_a_function_called_steps(lang):
    ok, out = _out(lang, "a = 1")
    assert not ok and "Write a function called steps" in out


def test_python_may_answer_with_what_it_has():
    r = _take("python", """
import datetime, fractions
class Frame:                       # as a table of pandas is
    columns = ["North"]
    def items(self): return [("North", Column([1, 2.5]))]
class Column:
    def __init__(self, v): self.v = v
    def tolist(self): return self.v
def steps(chart):
    print("hello", chart.type, chart["title"], len(chart.y))
    return (dict(type="line", x=[datetime.date(2024, 1, 5),
                 datetime.datetime(2024, 1, 6)], y=Frame(), title=None),
            dict(x=(str(i) for i in range(3)), type="barh",
                 y=dict(South=[fractions.Fraction(1, 2), 2, 3])))
""")
    assert "bad" not in r, r
    assert r["said"] == "hello bar Sales 2"
    _, one, two = r["all"]
    assert one["cats"] == ["2024-01-05", "2024-01-06"]
    assert "title" not in one
    assert [s["ys"] for s in one["series"] if not s.get("hide")] == [[1, 2.5]]
    assert two["ct"] == "hbar" and two["cats"] == ["0", "1", "2"]
    assert [s["ys"] for s in two["series"] if not s.get("hide")] == [
        [0.5, 2, 3]]


def test_javascript_may_answer_later_or_with_a_map():
    r = _take("javascript", """const steps = async chart => {
      const y = new Map([['North', new Float64Array([1, 2, 3, 4])]]);
      return [chart, {y, type: 'column'}];
    };""")
    assert r["all"][1]["series"][0]["ys"] == [1, 2, 3, 4]


def test_the_code_is_given_the_chart_as_it_is():
    a = chart(cats=["2010", "2011", "2012", "2013"], stack="pct", leg=0)
    a["series"][1]["hide"] = 1
    g = say("chcGive(a)", a=a)
    assert g["x"] == [2010, 2011, 2012, 2013]
    assert list(g["y"]) == ["North"] and g["hide"] == ["South"]
    assert g["stack"] == "percent" and g["legend"] is False
    assert g["colors"] == {"North": None, "South": None}
    # names that only look like numbers stay names
    assert say("chcGive(a)", a=chart(cats=["01", "02", "03", "04"]))["x"] == [
        "01", "02", "03", "04"]


def test_it_is_said_when_the_steps_are_of_other_numbers():
    code = {"lang": "javascript", "src": "x"}
    a = chart(gen=code, states=[{"ct": "line"}])
    r = run(f"""var a={json.dumps(a)},out=[];
      a.gen.of=chcMark(a);out.push(chcStale(a));
      a.title='Other';out.push(chcStale(a));
      a.series[0].ys[0]=99;out.push(chcStale(a));
      a.gen.of=chcMark(a);out.push(chcStale(a));
      a.gen.src='y';out.push(chcStale(a));
      delete a.states;out.push(chcStale(a));
      console.log(JSON.stringify(out));""")
    assert r == [False, False, True, False, True, False]
    # and when its numbers are read again from its table
    says = say("[chartReadSays(a),chartReadSays(b)]", a=chart(),
               b=chart(gen=dict(code, of="old"), states=[{"ct": "line"}]))
    assert "code" not in says[0] and "Run its code again" in says[1]


def test_the_example_in_the_guide_runs():
    """PRESENTATIONS.md's own, as it is printed there"""
    guide = (Path(__file__).resolve().parent.parent / "PRESENTATIONS.md"
             ).read_text(encoding="utf-8")
    src = guide.split("### Chart steps written as code")[1].split(
        "```python\n")[1].split("```")[0]
    r = _take("python", src)
    assert "bad" not in r, r
    assert r["clicks"] == [[0], [1, 2, 3]]
    # and every key it lists is one a chart has
    table = guide.split("### Chart steps written as code")[1].split(
        "| --- | --- |\n")[1].split("\n\n")[0]
    said = [k for row in table.splitlines()
            for k in row.split("|")[1].replace("`", "").replace(
                ",", " ").split()]
    assert sorted(said) == sorted(say("CHC_KEYS"))
