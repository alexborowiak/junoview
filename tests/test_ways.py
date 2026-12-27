"""The ways an object may change, to pick from (47j to 47l).

Each is written in JavaScript and in Python, and works on whatever chart,
equation, shape or words it is picked for. So here every one of them is run in
both languages on one object after another: the JavaScript in Node, the Python
in this Python. What is offered for an object, what its sliders begin at and
steps made by hand written out as code are here too. The gallery and the pane
are driven in test_chart_steps_in_a_browser.py and
test_item_steps_in_a_browser.py.
"""

from __future__ import annotations

import contextlib
import io
import json
import re

import pytest

from helpers_chart_steps import QUARTERS, chart, node, same, say

pytestmark = pytest.mark.quick

KINDS = {"WAY_CHART": "chart", "WAY_EQ": "equation", "WAY_SHP": "shape",
         "WAY_TXT": "text"}
# what the ways with chance in them give is another thing each time
RANDOM = {"sample", "walk"}


def _text(text, **k):
    return {"k": "text", "oid": "t1", "text": text, "x": 10, "y": 20,
            "w": 40, "size": 4, **k}


def _eq(tex, **k):
    return _text(f"$$ {tex} $$", maths=1, align="center", **k)


YEARS = [str(2010 + i) for i in range(12)]
OBJ = {
    "bars": chart(),
    "one": chart(series=[{"name": "North", "ys": [12, 18, 25, 21]}]),
    "long": chart(ct="line", cats=YEARS, series=[
        {"name": "A", "ys": [3, 5, 4, 6, 8, 7, 9, 12, 11, 14, 13, 16]}]),
    "pie": chart(ct="pie", series=[{"name": "Share",
                                    "ys": [40, 25, 20, 15]}]),
    "points": chart(ct="scatter", cats=["1", "2", "3", "4"]),
    "errors": chart(series=[{"name": "North", "ys": [12, 18, 25, 21],
                             "err": [1, 2, 1, 2]}]),
    "gap": chart(ct="line", series=[{"name": "A", "ys": [1, None, 3, 4]}]),
    "below": chart(series=[{"name": "A", "ys": [1, -2, 3, 4]}]),
    "many": chart(ct="hist", cats=[str(i) for i in range(9)],
                  series=[{"name": "A", "ys": [1, 4, 3, 5, 2, 6, 3, 9, 4]}]),
    "line": _eq("y = m x + c"),
    "greek": _eq(r"\int_0^1 \left(\alpha + b\right) dx"),
    "shape": {"k": "rect", "oid": "r1", "x": 20, "y": 30, "w": 30, "h": 20,
              "shape": "roundRect", "fill": 1},
    "worded": _text("Hello", shape="ellipse", fh=20, fill=1),
    "figures": _text("Sales rose 1,250.5 in 2024"),
    "words": _text("Hello there"),
}
# (the colours of a theme are read off the page)
PRE = "var OBJ=" + json.dumps(OBJ) + """;
knobHex=function(c){return {accent:'#1f6fb0',warm:'#d9822b',quiet:'#889099',
  ink:'#222222',lift:'#2f9e6e',calm:'#7a5cc4'}[c]||c;};"""


def test_a_way_is_written_the_same_in_both_languages():
    """the same sliders, in the same order, over lines that fit the pane"""
    for name in KINDS:
        ids = []
        for g in say(f"""{name}.map(function(g){{return {{id:g[0],
              name:g[1],sort:g[2],needs:g[3],what:g[4],
              js:g[5],py:g[6],
              ks:['javascript','python'].map(function(l,i){{
                return knobsOf(g[5+i].join('\\n'),l).map(function(k){{
                  return [k.kind,k.label,k.lo,k.hi,k.step,k.opts,k.value];
                }});}})}};}})"""):
            at = (name, g["id"])
            ids.append(g["id"])
            assert g["ks"][0] == g["ks"][1], at
            assert "function steps(" in "\n".join(g["js"]), at
            assert "def steps(" in "\n".join(g["py"]), at
            for line in g["js"] + g["py"]:
                # (what a list is picked from is on the one line)
                assert len(line) < 75 or " | " in line, (at, line)
                assert line == line.rstrip(), (at, line)
            # what it does is one line of words with no stop
            assert g["what"][0].isupper() and g["what"][-1] != ".", at
            for w in g["needs"].split():
                assert say(f"!!WAY_NEEDS[{json.dumps(w)}]"), (at, w)
        # the last is the least there can be, and not one of the pictures
        assert ids[-1] == "own" and len(set(ids)) == len(ids), name
        assert say(f"{name}.map(function(g){{return !!g[2]}}).indexOf(false)"
                   ) == len(ids) - 1, name


def _both(name):
    """every way that is offered for this object, in both languages: what
    each comes to, or what went wrong"""
    jobs = say("""(function(){
      var K=chcKind(OBJ[n]),q=K.give(OBJ[n]);
      return K.ways().filter(function(g){return !wayLacks(g,q);})
        .map(function(g){return [g[0],
          chcProgram('javascript',wayCode(g,'javascript',q),q,K),
          chcProgram('python',wayCode(g,'python',q),q,K)];});})()""",
               PRE, n=name)
    r = node("var P=" + json.dumps([js for _, js, _ in jobs]) + """;
(async function(){for(const p of P){
  const out=[],log=console.log;let ok=true;
  console.log=function(x){out.push(String(x));};
  try{await (0,eval)('(function(){'
    +p.replace('\\n;(function(J)','\\n;return (function(J)')+'\\n})()');}
  catch(e){ok=false;out.push(e.name+': '+e.message);}
  console.log=log;log(JSON.stringify([ok,out.join('\\n')]));}})();""")
    assert r.returncode == 0, r.stderr[:2000]
    outs = [[json.loads(x) for x in r.stdout.strip().splitlines()], []]
    for _, _, py in jobs:
        buf, ok = io.StringIO(), True
        with contextlib.redirect_stdout(buf):
            try:
                exec(compile(py, "<way>", "exec"), {})
            except Exception as e:  # noqa: BLE001
                print(f"{type(e).__name__}: {e}")
                ok = False
        outs[1].append([ok, buf.getvalue()])
    got = say("""R.map(function(r){return r.map(function(o){
      var a=OBJ[n],b=JSON.parse(JSON.stringify(a)),g=cdmSaid(o[1],CHC_MARK);
      if(!o[0]) return {bad:g.said};
      try{chcPut(b,chcRead(g.ans,b,chcKind(b).give(b)));}
      catch(e){return {bad:e.message};}
      return {n:chsOf(b).length,clicks:chsGroups(b),does:wayMoves(b),
        kept:JSON.stringify(b).length,all:chsAll(b).map(function(v){
          v=Object.assign({},v);delete v.states;return v;})};});})""",
              PRE, n=name, R=[list(o) for o in zip(*outs, strict=True)])
    return {j[0]: g for j, g in zip(jobs, got, strict=True)}


@pytest.mark.parametrize("name", OBJ)
def test_every_way_runs_and_says_the_same_in_both(name):
    for way, (js, py) in _both(name).items():
        at = f"{way} on {name}"
        assert "bad" not in js and "bad" not in py, (at, js, py)
        assert js["clicks"] == py["clicks"], at
        assert js["n"] <= 60 and js["kept"] < 200_000, (at, js["kept"])
        if way not in RANDOM:
            same(js["all"], py["all"], at)
        # what is at the start of it is the object it was picked for, or
        # what the way says it arrives as: the object itself is not changed
        first = {k: v for k, v in OBJ[name].items() if v is not None}
        assert js["all"][0] == first, at


def test_what_is_offered_does_something():
    """on nearly everything; where it cannot, the gallery leaves it out"""
    idle = {(n, w) for n in OBJ for w, (js, _) in _both(n).items()
            if w != "own" and not js["does"]}
    # an equation with one side has none to swap or to do the same to, and
    # these slices are the largest first as they are
    assert idle == {("greek", "flip"), ("greek", "both"), ("pie", "sort")}


@pytest.mark.parametrize("name,yes,no", [
    ("bars", "grow light one race mean share turn", "errors average smooth"),
    ("one", "average race sort", "one mean errors smooth"),
    ("long", "smooth average fit", "one sort errors"),
    ("pie", "turn light sort race", "zoom fit total errors share"),
    ("errors", "errors", "one"),
    ("below", "light turn total", "race share"),
    ("many", "grow", "light race turn whatif sort zoom"),
    ("figures", "count say", ""),
    ("words", "say decode", "count"),
])
def test_an_object_is_offered_what_it_can_do(name, yes, no):
    got = say("(function(){var K=chcKind(OBJ[n]);return "
              "wayFor(K,K.give(OBJ[n])).map(function(g){return g[0]});})()",
              PRE, n=name)
    assert set(yes.split()) <= set(got), (name, got)
    assert not set(no.split()) & set(got), (name, got)
    assert "own" not in got


def test_what_it_would_need_is_said():
    def more(n):
        return say("(function(){var K=chcKind(OBJ[n]);"
                   "return wayMore(K,K.give(OBJ[n]));})()", PRE, n=n)
    assert more("words") == (
        "There are more: with a number in its words, \u201cCount up\u201d.")
    assert more("figures") == more("shape") == more("line") == ""
    assert more("bars") == (
        "There are more: with one series of three or more numbers, "
        "\u201cAgainst the average\u201d; with eight or more categories, "
        "\u201cSmooth it out\u201d; with error bars, "
        "\u201cThen the error bars\u201d.")


def test_the_gallery_runs_them_all_in_one_go():
    """and one that fails takes none of the others with it"""
    prog = say("""(function(){
      var K=chcKind(OBJ.bars),q=K.give(OBJ.bars),l=wayFor(K,q);
      l=l.concat([['bad','','num','','',['function steps(){','nope(','}'],[]],
        ['idle','','num','','',['const steps=c=>[c];'],[]]]
        .slice(1));
      l.push(['throws','','num','','',['const steps=()=>{throw 1;};'],[]]);
      return wayProgram(K,l,q);})()""", PRE)
    r = node(prog)
    assert r.returncode == 0, r.stderr[:2000]
    got = say("""(function(){
      var K=chcKind(OBJ.bars),q=K.give(OBJ.bars),l=wayFor(K,q),
        g=wayRead(out,l.concat([['idle'],['throws']]),OBJ.bars,q);
      return [l.map(function(w){return w[0]}),Object.keys(g),
        g.turn.states.length,'states' in OBJ.bars];})()""", PRE, out=r.stdout)
    assert got[1] == got[0] and got[2] == 2 and got[3] is False


def test_a_big_chart_is_thinned_for_its_small_pictures():
    big = chart(ct="line", cats=[str(i) for i in range(1000)], states=[{}],
                gen={"lang": "javascript", "src": "x"},
                series=[{"name": f"s{k}", "ys": list(range(1000)),
                         "err": [1] * 1000} for k in range(9)])
    t = say("wayThin(a)", a=big)
    assert len(t["cats"]) == len(t["series"][0]["ys"]) <= 24
    assert len(t["series"][0]["err"]) == len(t["cats"])
    assert len(t["series"]) == 6 and "states" not in t and "gen" not in t
    # a histogram is made of all its numbers, and few of them would not do
    h = say("wayThin(a)", a=dict(big, ct="hist"))
    assert 200 < len(h["series"][0]["ys"]) <= 300


# --------------------------------------------------------------------------
# what its sliders begin at


def _code(name, way, lang="javascript"):
    return say("(function(){var K=chcKind(OBJ[n]);return "
               "wayCode(wayEg(K,w),l,K.give(OBJ[n]));})()", PRE, n=name,
               w=way, l=lang)


def test_a_slider_begins_where_it_says_something_of_this_object():
    # another type than the one it has
    assert 'then = "line"' in _code("bars", "turn")
    assert 'then = "ring"' in _code("long", "turn")
    # the largest number is the one that is seen to change
    assert "which = 3" in _code("one", "whatif")
    # a number for each letter that stands for one
    assert '"m = 2, x = 3, c = 4"' in _code("line", "numbers")
    assert '"alpha = 2, b = 3, x = 4"' in _code("greek", "numbers")
    # and the same in Python
    for n, w in (("bars", "turn"), ("one", "whatif"), ("line", "numbers")):
        assert say("knobsOf(a,'javascript').map(function(k){return k.value})",
                   a=_code(n, w)) == say(
            "knobsOf(a,'python').map(function(k){return k.value})",
            a=_code(n, w, "python")), (n, w)


def test_a_way_is_known_wherever_its_sliders_are():
    r = say("""(function(){
      var a=OBJ.bars,K=chcKind(a),g=wayEg(K,'race'),
        js=waySrc(g,'javascript'),k=knobsOf(js,'javascript')[0],
        moved=knobSet(js,'javascript',k.name,k.hi),
        py=knobsCarry(moved,'javascript',waySrc(g,'python'),'python');
      function of(src,lang,eg){
        var w=wayOf({k:'chart',gen:{src:src,lang:lang,eg:eg}});
        return w&&w[0];}
      return [moved!==js,of(js,'javascript'),of(moved,'javascript'),
        of(py,'python'),of(py,'javascript'),
        of(js+'\\n// mine','javascript'),
        of(js+'\\n// mine','javascript','race'),
        knobsOf(py,'python')[0].value===k.hi,wayOf({k:'chart'})];})()""", PRE)
    # code that has been changed is still the way it came as, if it says so
    assert r == [True, "race", "race", "race", None, None, "race", True, None]


# --------------------------------------------------------------------------
# steps made by hand, written out as code


HAND = {
    "chart": chart(states=[
        {"ct": "line", "title": "By\n\"region\""},
        {"on": 1, "dur": 2, "series": [
            {"name": "North", "ys": [1, None, 3, 4], "color": "@warm",
             "own": 1},
            {"name": "South", "ys": [9, 14, 11, 16], "hide": 1}]},
        {"after": 1.5, "ct": "bar", "labels": 1, "stack": 1, "ymin": 0,
         "ymax": 40},
        {"dur": 0.5, "ct": "pie", "title": None}]),
    "arrives": chart(states=[{"first": 1, "ct": "line"}, {"ct": "pie"}]),
    "equation": _eq("E = m c^2", states=[
        {"text": "$$ m = \\frac{E}{c^2} $$"},
        {"text": "$$ m = \\frac{E}{c^2} $$", "color": "#d0506b", "x": 5},
        {"on": 1, "text": "$$ m $$", "size": 8}]),
    "shape": {**OBJ["shape"], "states": [
        {"shape": "ellipse", "x": 40}, {"fillc": "@warm", "rot": 45},
        {"shape": "free", "rings": [[[0, 0], [1, 0], [0.5, 1]]]}]},
    "words": _text("One", states=[{"text": "Two"}, {"x": 40, "after": 2},
                                  {"text": "Three \"3\" \\ more",
                                   "size": 8}]),
}


@pytest.mark.parametrize("lang", ["javascript", "python"])
@pytest.mark.parametrize("name", HAND)
def test_steps_made_by_hand_are_written_out(name, lang):
    """and running what is written makes the same steps again"""
    a = HAND[name]
    src = say("chcSpell(a,lang)", a=a, lang=lang)
    tab = "    " if lang == "python" else "  "
    assert src.startswith(("def" if lang == "python" else "function")
                          + " steps(")
    assert all(re.match(f"^({tab})*(?! )", ln) for ln in src.splitlines())
    r = _again(a, src, lang)
    assert r["clicks"] == say("chsGroups(a)", a=a)
    assert r["how"] == say("chsOf(a).map(function(st){return [st.dur||1,"
                           "st.on||0,st.after||0,st.first||0]})", a=a)
    want = say("chsAll(a).map(chcKind(a).give)", a=a)
    same(r["give"], want, name)


def _again(a, src, lang):
    prog = say("chcProgram(l,s,chcKind(a).give(a),chcKind(a))", a=a, s=src,
               l=lang)
    if lang == "javascript":
        r = node(prog)
        assert r.returncode == 0, (src, r.stderr[:2000])
        out = r.stdout
    else:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(prog, "<spelt>", "exec"), {})
        out = buf.getvalue()
    return say("""(function(){
      var b=JSON.parse(JSON.stringify(a)),K=chcKind(a);
      chcPut(b,chcRead(cdmSaid(out,CHC_MARK).ans,b,K.give(b)));
      return {clicks:chsGroups(b),give:chsAll(b).map(K.give),
        how:chsOf(b).map(function(st){return [st.dur||1,st.on||0,
          st.after||0,st.first||0]})};})()""", a=a, out=out)


def test_a_long_list_of_numbers_fills_its_lines():
    a = chart(ct="line", cats=[str(i) for i in range(200)],
              series=[{"name": "A", "ys": [i / 7 for i in range(200)]}],
              states=[{"series": [{"name": "A",
                                   "ys": [i / 3 for i in range(200)]}]}])
    for lang in ("javascript", "python"):
        lines = say("chcSpell(a,l)", a=a, l=lang).splitlines()
        assert max(map(len, lines)) < 88, lang
        assert len(lines) < 80, lang


def test_steps_changed_by_hand_are_told_from_what_the_code_made():
    a = chart(states=[{"ct": "line", "dur": 2}, {"ct": "pie"}],
              gen={"lang": "javascript", "src": "x"})
    r = say("""(function(){
      var out=[chcByHand(a)];         // nothing to go by: an older file
      a.gen.is=chcHashOf(a.states);
      out.push(chcByHand(a));
      // what a save and a load do to it is no change
      a.states[0]={dur:2,ct:'line'};
      out.push(chcByHand(a));
      a.states[0].dur=3;out.push(chcByHand(a));
      a.states[0].dur=2;out.push(chcByHand(a));
      a.states.pop();out.push(chcByHand(a));
      delete a.states;out.push(chcByHand(a));
      return out;})()""", a=a)
    assert r == [False, False, False, True, False, True, False]
    assert QUARTERS == a["cats"]
