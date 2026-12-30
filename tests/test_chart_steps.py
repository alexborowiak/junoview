"""A chart that turns into other charts, a click at a time.

What a chart's steps say (47c-chart-steps.js) and how one drawing of a chart
becomes another (47d-chart-morph.js), run in Node with no page. The pane, the
show and the exports are driven in test_chart_steps_in_a_browser.py; steps
written as code are in test_chart_code.py.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_chart_steps import PARTS, chart, run, say
from junoview.notebook.deck_schema import CHART_STEP_KEYS, validate_deck

# --------------------------------------------------------------------------
# what a step says


def _put(a, *views, how=None, first=0):
    """the chart, made of itself and these"""
    return run(f"""var a={json.dumps(a)};
      chsPut(a,[a].concat({json.dumps(list(views))}),{json.dumps(how)},
        {first});
      console.log(JSON.stringify(a));""")


def test_a_step_holds_only_what_is_different():
    a = chart()
    a = _put(a, {**a, "ct": "line"}, {**a, "ct": "line", "title": "Then"})
    assert a["states"] == [{"ct": "line"}, {"title": "Then"}]
    # so a number put right in the first is right in all of them
    a["series"][0]["ys"][0] = 99
    for v in say("chsAll(a)", a=a):
        assert v["series"][0]["ys"] == [99, 18, 25, 21]


def test_a_series_that_only_looks_different_keeps_the_numbers_it_had():
    a = chart()
    blue = [{**a["series"][0], "color": "#112233", "own": 1}, a["series"][1]]
    a = _put(a, {**a, "series": blue})
    assert a["states"] == [{"series": [
        {"name": "North", "color": "#112233", "own": 1}, {"name": "South"}]}]
    now = say("chsAt(a,1)", a=a)["series"]
    assert now[0] == {**blue[0]} and now[1] == a["series"][1]
    # one the chart has no more goes from the step with it
    del a["series"][1]
    assert [s["name"] for s in say("chsAt(a,1)", a=a)["series"]] == ["North"]


def test_two_series_of_one_name_are_not_mistaken_for_one_another():
    a = chart(series=[{"name": "N", "ys": [1, 2, 3, 4]},
                      {"name": "N", "ys": [4, 3, 2, 1]}])
    back = [a["series"][1], a["series"][0]]
    a = _put(a, {**a, "series": back})
    assert say("chsAt(a,1)", a=a)["series"] == back


def test_what_a_step_does_without():
    a = chart(labels=1, stack="pct")
    plain = {k: v for k, v in a.items() if k not in ("labels", "stack")}
    a = _put(a, plain, {**plain, "labels": 1})
    assert a["states"] == [{"stack": None, "labels": None}, {"labels": 1}]
    one, two, three = say("chsAll(a)", a=a)
    assert one["stack"] == "pct"
    assert "stack" not in two and "labels" not in two
    assert "stack" not in three and three["labels"] == 1


def test_a_step_changed_by_hand_keeps_how_it_comes():
    a = chart(states=[{"ct": "line", "dur": 3, "after": 2}, {"ct": "pie"}])
    a = run(f"""var a={json.dumps(a)},st=a.states[0],v=chsView(a);
      chsOn.o1=1;v=chsView(a);v.title='New';chsWrite(v);
      a.same=a.states[0]===st;console.log(JSON.stringify(a));""")
    assert a.pop("same")
    assert a["states"] == [
        {"dur": 3, "after": 2, "ct": "line", "title": "New"}, {"ct": "pie"}]
    assert a["title"] == "Sales" and a["ct"] == "bar"


def test_a_view_is_one_object_however_often_it_is_asked_for():
    """a box in the pane holds on to it while another writes"""
    r = run(f"""var a={json.dumps(chart(states=[{'ct': 'line'}]))},out=[];
      chsOn.o1=1;
      var v=chsView(a),w=chsView(a);out.push(v===w);
      v.xlab='along';chsWrite(v);w.ylab='up';chsWrite(w);
      out.push(chsView(a)===v,a.states[0]);
      a.x=33;out.push(chsView(a).x,chsOwn(v)===a,chsStepOf(v));
      chsOn.o1=0;out.push(chsView(a)===a,chsOwn(a)===a,chsStepOf(a));
      console.log(JSON.stringify(out));""")
    assert r == [True, True, {"ct": "line", "xlab": "along", "ylab": "up"},
                 33, True, 1, True, True, 0]


def test_a_chart_that_got_other_numbers_is_not_its_tables_any_more():
    a = chart(ref="nb:t1")
    same = _put(a, {**a, "ct": "line"})
    assert same["ref"] == "nb:t1"
    other = run(f"""var a={json.dumps(a)},b=deep(a);
      b.series[0].ys=[1,1,1,1];chsPut(a,[b,b],null);
      console.log(JSON.stringify(a));""")
    assert "ref" not in other


def test_a_series_renamed_or_added_is_so_in_the_steps_after():
    a = chart(states=[{"series": [{"name": "North"}, {"name": "South"}]},
                      {"series": [{"name": "South"}]},
                      {"series": [{"name": "Own", "ys": [1, 2, 3, 4]}]}])
    r = run(f"""var a={json.dumps(a)};
      chsRename(a,0,'South','Sud');a.series[1].name='Sud';
      a.series.push({{name:'West',ys:[7,7,7,7]}});
      chsGrow(a,0,['North','Sud']);
      console.log(JSON.stringify(a.states));""")
    assert [[s["name"] for s in st["series"]] for st in r] == [
        ["North", "Sud", "West"], ["Sud", "West"], ["Own"]]


# --------------------------------------------------------------------------
# the clicks


def test_what_a_click_plays():
    st = [{"ct": "line"}, {"ct": "pie"}, {"on": 1, "ct": "bar"},
          {"on": 1, "ct": "area", "dur": 2.5}, {"after": 2, "ct": "hbar"}]
    a = chart(states=st)
    assert say("chsGroups(a)", a=a) == [[0], [1, 2, 3], [4]]
    assert say("[0,1,2,3].map(n=>chsAfterClick(a,n))", a=a) == [0, 1, 4, 5]
    assert say("chsLong(a,[1,2,3])", a=a) == 4.5
    assert say("[chsClicks(a),chsLead(a)]", a=a) == [3, 0]
    # its series first, when they come one at a time
    a["anim"] = {"type": "fade", "order": 0, "by": "series"}
    assert say("[chsClicks(a),chsLead(a)]", a=a) == [3, 2]
    # a chart that arrives as its first step has one click fewer, and its
    # series cannot come alone: they are not that chart's
    a["states"][0]["first"] = 1
    assert say("[chsClicks(a),chsLead(a),chsAfterClick(a,0)]",
               a=a) == [2, 0, 1]
    # what is asked of a chart with none, and of what can have none
    assert say("[chsClicks(a),chsGroups(a),chsOf({k:'image',states:[{}]})]",
               a=chart()) == [0, [], []]


def test_which_chart_is_on_the_screen():
    a = chart(states=[{"ct": "line"}, {"ct": "pie"}])
    said = """(function(){var s={annots:[{k:'text'},a],base:[null,2]};
      return [0,1,2,3,4,5,9].map(function(rc){
        mode='view';revealCount=rc;return chsNow(s,a);});})()"""
    assert say(said, a=a) == [0, 0, 0, 1, 2, 2, 2]
    # a page that shows the slide whole has the last
    assert say("(printAll=1,chsNow({annots:[a],base:[0]},a))", a=a) == 2
    # a small picture of the slide in the editor, the one it arrives as
    small = "chsNow({annots:[a],base:[0]},a,{})"
    assert say(small, a=a) == 0
    a["states"][0]["first"] = 1
    assert say(small, a=a) == 1
    assert say("(printAll=1,chsNow({annots:[a],base:[0]},a))", a=a) == 2
    # one that is all it ever is, is that everywhere
    a["states"] = a["states"][:1]
    for say_it in ("chsNow({annots:[a],base:[0]},a)", small,
                   "(printAll=1,chsNow({annots:[a],base:[0]},a))",
                   "(mode='view',chsNow({annots:[a],base:[0]},a))"):
        assert say(say_it, a=a) == 1, say_it


def test_a_step_that_comes_by_itself_says_how_long_after():
    a = chart(states=[{"ct": "line", "after": 2}, {"ct": "pie"}])
    said = "[0,1,2,3].map(n=>chsAfter({annots:[a],base:[1]},n))"
    assert say(said, a=a) == [0, 2, 0, 0]


def test_what_a_step_is_called():
    a = chart(states=[{"ct": "line"}, {"title": "By\n region"},
                      {"series": [{"name": "North", "ys": [1, 1, 1, 1]}]},
                      {"labels": 1}, {}])
    assert say("[0,1,2,3,4,5].map(k=>chsSay(a,k))", a=a) == [
        "At the start", "Turns into: line", "\u201cBy region\u201d",
        "New numbers", "A new look", "No change yet"]
    a["states"][0]["first"] = 1
    r = say("[0,1,2].map(k=>[chsNo(a,k),chsSay(a,k)])", a=a)
    assert [x[0] for x in r] == ["Numbers", "1", "2"]
    assert r[1][1] == "At the start"


def test_a_file_that_says_something_odd_is_still_a_chart():
    """another version's file, or a hand's"""
    for st in ("x", 5, {}, None):
        assert say("chsClicks(a)", a=chart(states=st)) == 0
    a = chart(states=[None, 3, {"series": "no", "ct": "line"},
                      {"series": [None, {"name": "Nobody"}]}, {"dur": "x"}])
    got = say("chsAll(a)", a=a)
    assert got[3]["ct"] == "line" and got[3]["series"] == a["series"]
    assert got[4]["series"] == []
    assert say("chsLong(a,[4])", a=a) == 1


# --------------------------------------------------------------------------
# one drawing into another


def _bars(ys, cats=None, s="North", w=20, **k):
    """a drawing of bars on an axis from 0 to 10 (y 100 to 0)"""
    cats = cats or [f"c{i}" for i in range(len(ys))]
    marks = [{"t": "line", "m": "g", "v": str(v),
              "a": {"x1": "0", "x2": "200", "y1": str(100 - v * 10),
                    "y2": str(100 - v * 10)}} for v in (0, 5, 10)]
    marks += [{"t": "rect", "m": "v", "s": s, "c": i, "z": 100, "cl": 1,
               "a": {"x": str(10 + i * 40), "width": str(w),
                     "y": str(100 - y * 10), "height": str(y * 10),
                     "fill": "#ff0000"}} for i, y in enumerate(ys)]
    return {"cats": cats, "log": "", "clip": None, "marks": marks, **k}


def _line(ys, cats=None, s="North"):
    """a drawing of a line; None is a blank, and breaks it"""
    cats = cats or [f"c{i}" for i in range(len(ys))]
    pts = {i: (20 + i * 40, 100 - y * 10) for i, y in enumerate(ys)
           if y is not None}
    runs = [[]]
    for i in range(len(ys)):
        if i in pts:
            runs[-1].append(i)
        else:
            runs.append([])
    b = _bars([], cats)
    b["marks"] += [{"t": "polyline", "m": "l", "s": s, "cl": 1, "on": on,
                    "a": {"points": " ".join("{},{}".format(*pts[i])
                                             for i in on),
                          "stroke": "#0000ff", "fill": "none"}}
                   for on in runs if on]
    b["marks"] += [{"t": "circle", "m": "v", "s": s, "c": i, "cl": 1,
                    "a": {"cx": str(x), "cy": str(y), "r": "3",
                          "fill": "#0000ff"}} for i, (x, y) in pts.items()]
    return b


def _tween(a, b, ps=(0, 0.5, 1), flow=0):
    """[{t, a: [its attributes at each p]}]"""
    return say("""chartTween(A,B,flow).map(function(o){return {t:o.t,
      a:ps.map(function(p){var r=Object.assign({},o.a,o.at(p));
        Object.keys(r).forEach(function(k){if(r[k]==null) delete r[k];
          else r[k]=String(r[k]);});return r;})};})""",
               A=a, B=b, ps=list(ps), flow=flow)


def _of(items, tag):
    return [i for i in items if i["t"] == tag]


def test_it_starts_as_the_first_and_ends_as_the_second():
    a, b = _bars([2, 4, 6]), _bars([8, 1, 3])
    got = _of(_tween(a, b), "rect")
    assert len(got) == 3
    for i, bar in enumerate(got):
        for p, side in ((0, a), (2, b)):
            want = [m for m in side["marks"] if m["t"] == "rect"][i]["a"]
            for k in ("x", "y", "width", "height"):
                assert float(bar["a"][p][k]) == float(want[k]), (i, p, k)
    # and between them, on the way
    assert 20 < float(got[0]["a"][1]["height"]) < 80


def test_a_bar_goes_with_its_category_not_with_its_place():
    a = _bars([2, 4, 6], ["Q1", "Q2", "Q3"])
    b = _bars([6, 2, 9], ["Q3", "Q1", "Q9"])
    rects = _of(_tween(a, b), "rect")
    # one for each of the four categories, and each that both have goes
    # from its old place to its new one
    ways = {(float(r["a"][0]["x"]), float(r["a"][2]["x"])) for r in rects
            if float(r["a"][0]["height"]) and float(r["a"][2]["height"])}
    assert ways == {(90, 10), (10, 50)}
    flat = [r for r in rects if 0 in (float(r["a"][0]["height"]),
                                      float(r["a"][2]["height"]))]
    assert len(flat) == 2


def test_what_goes_stays_on_what_it_lay_on():
    """Bars that go are over the lines behind them until they are gone, and
    under what comes."""
    two = _bars([2, 4])
    two["marks"] += [{**m, "s": "South", "a": {**m["a"], "fill": "#00ff00"}}
                     for m in two["marks"][3:]]
    got = _tween(two, _bars([3, 5]))
    assert [i["t"] for i in got] == ["line"] * 3 + ["rect"] * 4
    assert [i["a"][0]["fill"] for i in got[3:]] == ["#ff0000"] * 2 + [
        "#00ff00"] * 2
    # with the lines gone instead, they are what is left at the bottom
    bare = _bars([3, 5])
    bare["marks"] = bare["marks"][3:]
    assert [i["t"] for i in _tween(two, bare)] == ["line"] * 3 + ["rect"] * 4


def test_areas_go_under_the_bars_that_come():
    """the second lay on the first, and not on the first one's key"""
    def key(s):
        return {"t": "circle", "m": "k", "s": s, "a": {"cx": "5", "r": "4"}}

    def area(s):
        return {"t": "polygon", "m": "a", "s": s, "cl": 1, "on": [0, 1],
                "a": {"points": "20,80 60,60 60,100 20,100", "fill": "red"}}
    a, b = _bars([]), _bars([])
    a.update(cats=["c0", "c1"])
    b.update(cats=["c0", "c1"])
    for s in ("North", "South"):
        a["marks"] += [area(s), key(s)]
        b["marks"] += [*_bars([2, 4])["marks"][3:], key(s)]
    for m in b["marks"][-3:-1]:
        m["s"] = "South"
    assert [i["t"] for i in _tween(a, b)] == ["line"] * 3 + [
        "polygon"] * 2 + ["rect", "rect", "circle"] * 2


def test_names_with_nothing_in_common_are_two_names_for_one_thing():
    a, b = _bars([2, 4], ["2010", "2011"]), _bars([5, 7], ["2020", "2021"])
    rects = _of(_tween(a, b), "rect")
    assert len(rects) == 2
    assert [float(r["a"][0]["height"]) for r in rects] == [20, 40]


def test_a_new_bar_grows_from_the_axis():
    a, b = _bars([2, 4], ["a", "b"]), _bars([2, 4, 9], ["a", "b", "c"])
    new = [r for r in _of(_tween(a, b), "rect")
           if float(r["a"][2]["height"]) == 90][0]
    assert float(new["a"][0]["height"]) == 0
    assert float(new["a"][0]["y"]) == 100
    for at in new["a"]:              # and stands on it all the way
        assert float(at["y"]) + float(at["height"]) == pytest.approx(100)


def test_bars_become_the_points_of_a_line():
    got = _tween(_bars([2, 4, 6]), _line([2, 4, 6]))
    shapes = _of(got, "polygon")
    assert len(shapes) == 3 and not _of(got, "circle")

    def mid(points):
        xy = [tuple(map(float, p.split(","))) for p in points.split()]
        return [sum(v[i] for v in xy) / len(xy) for i in (0, 1)]
    assert mid(shapes[1]["a"][2]["points"]) == pytest.approx([60, 60], abs=.1)
    # the line itself comes along their tops
    line = _of(got, "polyline")[0]["a"]
    assert line[0]["opacity"] == "0" and line[2]["opacity"] == "1"
    assert line[0]["points"].startswith("20,80")


def test_a_longer_line_grows_out_of_where_it_stopped():
    got = _tween(_line([2, 4]), _line([2, 4, 9, 1]))
    line = _of(got, "polyline")[0]["a"]

    def pts(a):
        return [tuple(map(float, p.split(","))) for p in a["points"].split()]
    assert pts(line[0]) == [(20, 80), (60, 60), (60, 60), (60, 60)]
    assert pts(line[2]) == [(20, 80), (60, 60), (100, 10), (140, 90)]


def _runs(a, b, tag="polyline"):
    """each piece of the line as (from, to, how much of it shows at the
    start and at the end), its points by their categories and values"""
    def pts(at):
        return [((x - 20) / 40, (100 - y) / 10) for x, y in (
            map(float, p.split(",")) for p in at["points"].split())]
    return [(pts(i["a"][0]), pts(i["a"][2]),
             (float(i["a"][0].get("opacity", 1)),
              float(i["a"][2].get("opacity", 1))))
            for i in _of(_tween(a, b), tag)]


def test_a_gap_in_a_line_stays_a_gap():
    got = _runs(_line([2, 4, None, 6, 8]), _line([3, 5, None, 7, 9]))
    assert got == [([(0, 2), (1, 4)], [(0, 3), (1, 5)], (1, 1)),
                   ([(3, 6), (4, 8)], [(3, 7), (4, 9)], (1, 1))]


def test_a_line_parts_where_a_gap_comes_and_joins_where_one_goes():
    whole, parted = [2, 4, 5, 6, 8], [3, 5, None, 7, 9]
    for back in (False, True):
        a, b = (parted, whole) if back else (whole, parted)
        got = _runs(_line(a), _line(b))
        ends = [(f, t) for f, t, seen in got if seen == (1, 1)]
        # what is on either side of it moves as it would have
        assert ends == [([(i, a[i]) for i in on], [(i, b[i]) for i in on])
                        for on in ((0, 1), (3, 4))]
        # and the piece across it is only on the drawing that has no gap
        over = [(f, seen) for f, _t, seen in got if seen != (1, 1)]
        assert over == [([(1, 4), (2, 5), (3, 6)],
                         (0, 1) if back else (1, 0))]


def test_a_gap_may_move():
    a, b = [1, None, 3, 4, 5], [1, 2, 3, None, 5]
    got = _runs(_line(a), _line(b))
    stays = [f for f, t, seen in got if seen == (1, 1)]
    assert stays == [[(0, 1)], [(2, 3)], [(4, 5)]]
    assert sorted((s, f) for f, t, s in got if s != (1, 1)) == [
        ((0, 1), [(0, 1), (1, 2), (2, 3)]),
        ((1, 0), [(2, 3), (3, 4), (4, 5)])]


def test_every_piece_of_a_new_line_comes_from_its_own_bars():
    got = _runs(_bars([2, 4, 5, 6, 8]), _line([2, 4, None, 6, 8]))
    assert [(f, t) for f, t, _seen in got] == [
        ([(0, 2), (1, 4)], [(0, 2), (1, 4)]),
        ([(3, 6), (4, 8)], [(3, 6), (4, 8)])]
    # and going back, each goes to its own
    got = _runs(_line([2, 4, None, 6, 8]), _bars([1, 3, 5, 5, 7]))
    assert [(f, t) for f, t, _seen in got] == [
        ([(0, 2), (1, 4)], [(0, 1), (1, 3)]),
        ([(3, 6), (4, 8)], [(3, 5), (4, 7)])]


def test_a_number_counts_and_other_words_change_over():
    def t(x):
        return {"cats": [], "log": "", "clip": None, "marks": [
            {"t": "text", "m": "title", "x": x, "a": {"x": "5", "y": "9"}}]}

    def words(a, b, flow=0, ps=(0, 0.25, 0.5, 0.75, 1)):
        return [[at.get("#") for at in i["a"]]
                for i in _tween(t(a), t(b), ps, flow)]
    r = words("Sales in 2010", "Sales in 2020")
    assert len(r) == 1 and r[0][0] == "Sales in 2010"
    assert r[0][2] == "Sales in 2015" and r[0][4] == "Sales in 2020"
    assert words("1,000", "3,000")[0][2] == "2,000"
    assert words("10%", "20%")[0][2] == "15%"
    # a power of ten is one number, not two, written as its size asks
    assert words("4e9", "2e10") == [["4e9", "5e9", "1.2e10", "1.9e10", "2e10"]]
    assert words("-2e7", "2e7")[0][2] == "0"
    assert words("0.002", "2e-6")[0][2:] == ["0.001", "0.000127", "2e-6"]
    # one is gone before the other is there
    two = _tween(t("Apples"), t("Pears"), (0, 0.25, 0.48, 0.75, 1))
    a, b = ([float(at["opacity"]) for at in i["a"]] for i in two)
    assert a[0] == 1 and a[2:] == [0, 0, 0]
    assert b[:3] == [0, 0, 0] and b[4] == 1
    # with no time for that, at once
    assert words("Apples", "Pears", 3) == [
        ["Apples", "Apples", "Pears", "Pears", "Pears"]]


def test_a_run_does_not_stop_between_its_steps():
    """slow at its two ends, and even where one goes on to the next"""
    a, b = _bars([0, 0]), _bars([10, 10])

    def tall(flow, ps):
        return [float(at["height"]) for at in
                _of(_tween(a, b, ps, flow), "rect")[0]["a"]]
    e = 0.02
    alone, first, mid, last = (tall(f, (0, e, 1 - e, 1)) for f in range(4))
    assert [r[0] for r in (alone, first, mid, last)] == [0] * 4
    assert [r[3] for r in (alone, first, mid, last)] == [100] * 4
    assert alone[1] < 0.2 and alone[2] > 99.8      # at rest at both ends
    assert first[1] > 1.5 and first[2] > 99.8      # flow 1: on from one
    assert mid[1] < 0.2 and mid[2] < 98.5          # flow 2: on to one
    assert last[1] > 1.5 and last[2] < 98.5        # flow 3: both


def test_a_tick_slides_along_the_axis():
    a, b = _bars([2]), _bars([2])
    for m in b["marks"]:
        if m["m"] == "g":              # the same axis, now to 20
            m["v"] = str(int(m["v"]) * 2)
    lines = _of(_tween(a, b), "line")
    # 0 and 10 are on both; 5 goes and 20 comes, each where it belongs
    by = sorted((float(i["a"][0]["y1"]), float(i["a"][2]["y1"]))
                for i in lines)
    assert (100, 100) in by and (0, 50) in by
    assert (50, 75) in by              # 5, on an axis to 20
    assert any(p == -14 and q == 0 for p, q in by)   # 20 was off the top


def test_a_chart_turns_into_itself_without_moving():
    a = _bars([2, 4, 6])
    for i in _tween(a, a):
        assert i["a"][0] == i["a"][1] == i["a"][2]


@pytest.mark.parametrize("fn", ["chartTween", "chartMorph"])
def test_what_an_exported_page_carries_stands_alone(fn):
    """It goes into the page as text (htmlPlayer): it may use nothing of the
    editor's, and must not look like the end of a script."""
    src = say(f"{fn}.toString()")
    assert "</" not in src
    ours = set(re.findall(r"^  (?:function|var) (\w+)", PARTS, re.M))
    ours -= {fn}
    used = set(re.findall(r"(?<![\w.$'])([A-Za-z_]\w+)(?=\()", src))
    here = set(re.findall(r"function (\w+)\(", src)) | set(
        re.findall(r"(\w+)=function", src))
    assert not (used & ours) - here, (used & ours) - here


# --------------------------------------------------------------------------
# the file


def test_the_schema_knows_what_a_step_says():
    keys = set(say("CHS_KEYS")) | {"dur", "after", "on", "first", "at"}
    assert keys == set(CHART_STEP_KEYS)


def _problems(**k):
    deck = {"name": "d", "slides": [{"layout": "blank", "annots": [
        chart(x=1, y=1, **k)]}]}
    return [(p.path.split("annots[0].")[-1], p.level) for p in validate_deck(deck)
            if "annots[0]" in p.path]


def test_what_the_validator_says_of_steps():
    ok = [{"first": 1, "ct": "line", "ymin": None}, {
        "ct": "pie", "dur": 2, "after": 1.5, "at": 3}, {
        "on": 1, "stack": None}]
    assert _problems(states=ok, gen={"lang": "python", "src": "x",
                                     "of": "abc"}) == []
    assert _problems(states={"ct": "line"}) == [("states", "error")]
    assert _problems(states=[3, {"ct": "sankey", "dur": "x", "zz": 1}, {
        "first": 1, "ymin": 9, "ymax": 1, "at": "later"}]) == [
        ("states[0]", "error"), ("states[1].zz", "warn"),
        ("states[1].ct", "warn"), ("states[1].dur", "error"),
        ("states[2].ymin", "warn"), ("states[2].at", "error"),
        ("states[2].first", "warn")]
    assert _problems(gen="def steps") == [("gen", "error")]
    assert _problems(gen={"lang": "r", "src": ""}) == [("gen.lang", "warn")]
