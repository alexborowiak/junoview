"""Sliders on the slide (48t, 48t2) and the values they change (48k).

What the code of a drawing or a code box says about its values, what a
slider writes into it, and which code runs again after it: the parts that
need no page. Dragging one, in the editor and in a show, is driven in
test_slide_sliders_in_a_browser.py.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.deck_schema import validate_deck

ON_SLIDE = assets.load("js/deck/48t-slide-sliders.js")
RUN = assets.load("js/deck/53c-code-run.js")
PURE = assets.load("js/deck/48k-knobs.js") + "".join(
    lift_fn(ON_SLIDE, n) + "\n" for n in (
        "sldKnobs", "sldKnob", "sldRename", "sldSets", "sldFrom",
        "sldLacks", "sldPacks", "sldSafe", "sldSafeFilm", "sldWith",
        "sldPrinted", "sldSent")) + re.search(
            r"var (SLD_PACKS=\[[^\]]*\])", ON_SLIDE).group(0) + """;
var sldSrc=a=>a.text,sldLang=a=>a.lang,sldKey=a=>a.film||a,sldNow=new Map(),
  CB_OUT_KEEP=10000,FLM_TOO_BIG=50;
""" + lift_var(RUN, "CB_TAB_MAX") + lift_fn(RUN, "cbTabsKeep") + "\n" + lift_fn(
    assets.load("js/deck/48m-film-make.js"), "flmSound")


def js(code):
    return run_json(PURE + "console.log(JSON.stringify(" + code + "));")


def may(src, lang):
    """each value of some code: name, kind, value and what it may be"""
    return js(f"knobsMay({json.dumps(src)},'{lang}').map(k=>"
              "[k.name,k.kind,k.value,k.lo==null?k.opts||null:[k.lo,k.hi,"
              "k.step],k.label,!!k.guess])")


# --------------------------------------------------------------------------
# for the people who follow along


def test_a_follower_has_the_presenters_values_in_the_code():
    a = {"lang": "python", "text": "freq = 2\nkind = 'sine'\nloud = True\n",
         "sliders": [{"n": "freq", "lo": 0, "hi": 10},
                     {"n": "kind", "opts": ["sine", "square"]},
                     {"n": "loud"}]}

    def got(v):
        return js(f"sldWith({json.dumps(a)},{json.dumps(v)})")
    assert got({"freq": 7, "kind": "square", "loud": False}) == \
        "freq = 7\nkind = 'square'\nloud = False\n"
    # no further than the slider goes, no word that is not offered, and no
    # name that has no slider
    assert got({"freq": 700, "kind": "'); import os", "os": 1}) == \
        "freq = 10\nkind = 'sine'\nloud = True\n"
    assert got({"freq": "nothing"}) == a["text"] == got(None)


def test_what_code_printed_elsewhere_is_words_pictures_and_tables():
    png = "data:image/png;base64,iVBORw0KGgo="
    got = js("sldSafe(" + json.dumps({
        "ok": False, "t": "x" * 20000, "html": "<b>", "img": [
            {"src": png, "w": 3, "h": "4"}, {"src": "https://a.b/c.png"},
            {"src": "data:image/svg+xml;base64,AA=="}, None],
        "tab": [{"cols": ["a"], "rows": [[1]]}, "no"]}) + ")")
    assert set(got) == {"ok", "t", "img", "tab"}
    assert got["ok"] is False and len(got["t"]) == 10080
    assert got["img"] == [{"k": "live", "src": png, "w": 3, "h": 4}]
    assert got["tab"][0]["rows"] == [["1"]]
    assert js("[sldSafe(null),sldSafe('a'),sldSafe({})]") == [
        None, None, {"ok": True, "t": ""}]


KIT = """
  /* a film's numbers, kept as text */
  function flmKit(){return {read:function(d,n){
    var F=JSON.parse(d);if(F.length!==n) throw new Error('not a film');
    return F;}};}
  function flmPack(raw){return {n:raw.f.length,d:JSON.stringify(raw.f)};}
"""


def test_a_drawing_from_elsewhere_is_numbers():
    dot = [2, 0, 1, 5, 0, 0, 10, 10, 4]        # one circle, in one moment
    shape = json.dumps([[dot]])

    def got(**k):
        f = {"n": 1, "d": shape, "h": 500, "s": ["#f00"], **k}
        return run_json(PURE + KIT + "console.log(JSON.stringify(sldSafe("
                        + json.dumps({"film": f, "t": "words"}) + ")));")
    assert got() == {"film": {"h": 500, "s": ["#f00"], "f": [[dot]], "c": []}}
    for bad in ({"d": "[[["}, {"d": None}, {"n": 2}, {"h": "no"}, {"s": 3},
                {"d": json.dumps([[["x"] * 9]])}):
        assert got(**bad) is None, bad


def test_a_follower_takes_what_the_presenter_has():
    """A drawing in JavaScript is drawn again there. Of the rest, what the
    presenter's computer made is shown, and a run of the follower's own that
    has not ended is let go."""
    got = run_json(PURE + lift_fn(ON_SLIDE, "sldFollow") + """
      var did,sldCan=()=>true,isFilm=a=>!!a.film,
        sldText=a=>(sldNow.get(sldKey(a))||{src:a.text}).src,
        sldState=a=>{var k=sldKey(a);
          if(!sldNow.has(k)) sldNow.set(k,{a:a,src:a.text,out:null});
          return sldNow.get(k);},
        flmShow=()=>({swap:(f,m)=>did.push('drawn '+m)}),
        flmModel=(f,s,raw)=>raw,flmPlays=()=>'the file\u2019s',
        sldBox=a=>did.push('printed '+((sldNow.get(a)||{}).out||{}).t),
        sldAfter=st=>did.push('draws '+st.src),sldShow=()=>{};
      function see(a,v,out){
        var own={a:a,src:'x = 9',job:1,out:null},r=[],ran=new Map();
        a.oid='o';a.text='x = 1';a.sliders=[{n:'x',lo:0,hi:10}];
        function step(v,out){
          did=[];if(out) ran.set('o',out);
          sldFollow({annots:[a]},v&&{o:v},ran);
          r.push([sldText(a)].concat(did));
        }
        sldNow.set(sldKey(a),own);
        step({x:5});                    /* the slider, and then the rest */
        r.push(sldNow.get(sldKey(a))===own);
        step({x:5},out);step({x:5});
        step(null);                     /* as the file has it */
        r.push(sldNow.size);
        return r;
      }
      console.log(JSON.stringify([
        see({k:'code',lang:'javascript'},{},{t:'5'}),
        see({film:{},lang:'python'},{},{film:'five'}),
        see({film:{},lang:'javascript'},{},{film:'five'})]));""")
    assert got == [
        [["x = 5", "printed undefined"], False, ["x = 5", "printed 5"],
         ["x = 5"], ["x = 1", "printed undefined"], 0],
        [["x = 5"], False, ["x = 5", "drawn five"], ["x = 5"],
         ["x = 1", "drawn the file\u2019s"], 0],
        [["x = 5", "draws x = 5"], True, ["x = 5"], ["x = 5"],
         ["x = 1", "drawn the file\u2019s"], 0]]


def test_what_is_new_is_sent_once():
    got = run_json(PURE + KIT + """
      var film={oid:'f',film:{}},code={oid:'c',k:'code'},
        s={annots:[film,code,{oid:'none'},null]},r=[],one,
        F={a:film,out:null,raw:{f:[[1]],h:9,s:['a']}},C={a:code,out:{t:'1'}};
      sldNow.set(film.film,F);sldNow.set(code,C);
      one=sldPrinted(s);r.push(one);
      sldSent(one,true);r.push(sldPrinted(s));
      /* printed again, and drawn again; what did not arrive goes again */
      C.out={t:'2'};one=sldPrinted(s);r.push(one);
      sldSent(one,false);r.push(sldPrinted(s));sldSent(one,true);
      F.raw={f:[[2]],h:9,s:['a']};F.out=null;r.push(sldPrinted(s));
      /* one that is larger than a presentation should carry is not sent */
      F.raw={f:[[Array(60).join('1')]],h:9,s:[]};F.out=null;
      r.push(sldPrinted(s));
      console.log(JSON.stringify(r));""")
    film = {"film": {"n": 1, "d": "[[1]]", "h": 9, "s": ["a"]}}
    assert got == [
        {"f": film, "c": {"t": "1"}}, None, {"c": {"t": "2"}},
        {"c": {"t": "2"}},
        {"f": {"film": {**film["film"], "d": "[[2]]"}}}, None]


# --------------------------------------------------------------------------
# the values in some code


def test_every_plain_value_can_have_a_slider():
    got = may("import numpy as np\n"
              "freq = 2.0\n"
              "n_points = 40   # how many points\n"
              "shift = -3\n"
              "tiny = 1e-3\n"
              "kind = 'sine'\n"
              "loud = True\n"
              "x = np.linspace(0, 1, n_points)\n"
              "    inside = 4\n"
              "both = freq * 2\n", "python")
    assert [g[:3] for g in got] == [
        ["freq", "number", 2], ["n_points", "number", 40],
        ["shift", "number", -3], ["tiny", "number", 0.001],
        ["kind", "choice", "sine"], ["loud", "tick", True]]
    by = {g[0]: g for g in got}
    assert all(g[5] for g in got), "nothing says what they may be"
    # called what the comment says, else the name as words
    assert by["n_points"][4] == "How many points"
    assert by["freq"][4] == "Freq"
    # a guess has the value in it, with room on both sides
    for n in ("freq", "n_points", "shift", "tiny"):
        lo, hi, step = by[n][3]
        assert lo < by[n][2] < hi and 0 < step <= (hi - lo) / 9, by[n]
    # a count is never none, and goes by ones
    assert by["n_points"][3][0] == 1 and by["n_points"][3][2] == 1
    assert by["shift"][3][0] == -by["shift"][3][1]


def test_a_name_with_no_comment_is_shown_as_words():
    got = may("wave_height = 3\nn.waves <- 2", "r")
    assert [g[4] for g in got] == ["Wave height", "N waves"]


def test_a_comment_says_what_a_value_may_be():
    got = may("freq = 2.0  # 0.5 to 6 step 0.5, frequency\n"
              "shape = 'sine'  # sine | square, the wave\n"
              "word = 'hi'  # words, under it\n"
              "ink = 'accent'  # colour, of the line\n", "python")
    assert got == [
        ["freq", "number", 2, [0.5, 6, 0.5], "Frequency", False],
        ["shape", "choice", "sine", ["sine", "square"], "The wave", False]]


@pytest.mark.parametrize("lang,src,names", [
    ("javascript", "const a = 1;\nlet b=2\nvar c = 3; // 0 to 9, C\nd = 4;\n"
     "a == 5\nconst f = () => 6;\n  let g = 7;", ["a", "b", "c", "d"]),
    ("r", "a <- 1\nb = 2.5\nc <- TRUE\nd <- 'x'\ne <- c(1, 2)\nf == 3",
     ["a", "b", "c", "d"]),
    ("python", "a = 1\nb == 2\nc: int = 3\nd = [1]\ne += 1\nf = 'it\\'s'",
     ["a", "f"]),
])
def test_values_are_found_in_each_language(lang, src, names):
    assert [g[0] for g in may(src, lang)] == names


def test_words_with_nothing_in_them_are_not_a_choice():
    assert may("row = ''\nname = 'x'\n", "python")[0][0] == "name"
    # and a value that is set twice is offered once
    assert [g[2] for g in may("n = 1\nn = 2\n", "python")] == [1]


# --------------------------------------------------------------------------
# what a slider writes


def write(src, lang, name, v):
    return js(f"(function(s){{return knobWrite(s,'{lang}',knobsMay(s,'{lang}')"
              f".filter(k=>k.name==={json.dumps(name)})[0],{json.dumps(v)});"
              f"}})({json.dumps(src)})")


def test_a_slider_changes_its_value_and_nothing_else():
    src = "a = 1\nfreq = 2.0   # 0.5 to 12, frequency\nplot(freq)\n"
    # a number written with a point keeps it, and the comment its column
    assert write(src, "python", "freq", 3) == src.replace("2.0", "3.0")
    assert write(src, "python", "freq", 10.5) == src.replace(
        "2.0   #", "10.5  #")
    assert write("n = 3", "python", "n", 7) == "n = 7"
    # never past its ends
    assert write(src, "python", "freq", 99) == src.replace(
        "2.0   #", "12.0  #")


@pytest.mark.parametrize("lang,src,name,v,want", [
    ("python", "on = True", "on", False, "on = False"),
    ("r", "on <- TRUE", "on", False, "on <- FALSE"),
    ("javascript", "const on = false;", "on", True, "const on = true;"),
    ("python", "kind = 'sine'", "kind", "it's", "kind = 'it\\'s'"),
    ("r", 'k <- "a"', "k", "b", 'k <- "b"'),
    ("javascript", "const n=2;", "n", 5, "const n=5;"),
])
def test_a_tick_and_a_choice_are_written_in_the_language(lang, src, name, v,
                                                         want):
    assert write(src, lang, name, v) == want


def test_what_a_slider_is_at_keeps_its_width():
    assert js("[[2,0.05],[1.5,0.05],[-3,1],[40,1],[0.001,0.0001]]"
              ".map(p=>knobShown(p[0],p[1]))") == [
        "2.00", "1.50", "−3", "40", "0.0010"]


# --------------------------------------------------------------------------
# a.sliders


def knobs(sliders, src, lang="python"):
    return js(f"sldKnobs({json.dumps(sliders)},{json.dumps(src)},'{lang}')"
              ".map(k=>[k.name,k.label,k.lo==null?k.opts||null:"
              "[k.lo,k.hi,k.step]])")


def test_an_object_has_the_sliders_it_was_given():
    src = ("freq = 2.0  # 0.5 to 6 step 0.5, frequency\n"
           "n = 40\nkind = 'sine'\nloud = True\n")
    # in the order of the code, and what the comment says holds
    assert knobs([{"n": "n"}, {"n": "freq"}], src)[0] == [
        "freq", "Frequency", [0.5, 6, 0.5]]
    # what the entry says goes before the comment
    # (and a value written with a point goes by less than ones)
    assert knobs([{"n": "freq", "lo": 0, "hi": 10, "label": "Hz"}], src) == [
        ["freq", "Hz", [0, 10, 0.2]]]
    assert knobs([{"n": "kind", "opts": ["square", "saw"]},
                  {"n": "loud"}], src) == [
        ["kind", "Kind", ["sine", "square", "saw"]], ["loud", "Loud", None]]


def test_a_slider_takes_in_the_value_the_code_has():
    # typed past the end since: the slider reaches it
    assert knobs([{"n": "n", "lo": 1, "hi": 10}], "n = 40") == [
        ["n", "N", [1, 40, 1]]]


@pytest.mark.parametrize("sliders", [
    None, {}, "freq", [None, 3, "n"], [{"n": 4}], [{"n": "gone"}],
    [{"n": "kind"}], [{"n": "kind", "opts": []}],
])
def test_what_is_not_a_slider_is_none(sliders):
    """one value to pick from is no choice, and a name the code has no more
    is no slider"""
    assert knobs(sliders, "n = 4\nkind = 'sine'") == []


def test_the_same_drawing_in_the_other_language_keeps_its_sliders():
    got = js("sldRename([{n:'from',lo:1,hi:3},{n:'size'},{n:'gone'}],"
             "'const from = 2; // 0 to 9, from\\nconst size = 1; // 0 to 2',"
             "'javascript',"
             "'start = 2  # 0 to 9, from\\nsize = 1  # 0 to 2','python')")
    assert got == [{"n": "start", "lo": 1, "hi": 3}, {"n": "size"},
                   {"n": "gone"}]


# --------------------------------------------------------------------------
# the code that goes on from it


@pytest.mark.parametrize("lang,src,rest,want", [
    ("python", "freq = 2\ndef wave(x):\n    y = x\n    return y",
     ["print(freq)", "print('no')", "z = wave(3)", "print(z)",
      "y = 1", "print(np.frequency)"], [0, 2, 3]),
    # what it imports is the same however often it runs
    ("python", "import numpy as np\na, b = 1, 2",
     ["np.pi", "print(b)", "ab = 1"], [1]),
    ("r", "n.waves <- 2\nf <- function(x) x", ["f(1)", "n.waves * 2",
                                               "n * 2"], [0, 1]),
    ("javascript", "const n = 2;\nfunction go(){ let k = 1; }",
     ["go()", "console.log(n)", "k = 2", "name = 3"], [0, 1]),
])
def test_only_code_that_uses_what_changed_runs_again(lang, src, rest, want):
    assert js(f"sldFrom({json.dumps(src)},{json.dumps(rest)},'{lang}')"
              ) == want


@pytest.mark.parametrize("lang,src,want", [
    ("python", "import os\na = 1; b = 2\nc += 1\nd: int = 4\n"
     "e['k'] = 5\nf.g = 6\nprint(a == 3)\nh(x=1)\nif a == 2:\n    i = 7\n"
     "async def j(): pass\nclass K: pass\nl, m = 1, 2",
     ["a", "b", "c", "d", "e", "f", "j", "K", "l", "m"]),
    ("r", "a <- 1\nb.c = 2\nd[1] <- 3\ne$f <- 4\ng <<- 5\nprint(a)",
     ["a", "b.c", "d", "e", "g"]),
    ("javascript", "const a = 1, b = 2;\nlet {c, d} = x;\nvar [e] = y;\n"
     "f.g = 1;\nh = 2; k(l => 3);\nfunction m() {}\nconst n = p => p;",
     ["a", "b", "c", "d", "e", "f", "h", "m", "n"]),
])
def test_the_names_some_code_sets(lang, src, want):
    assert sorted(js(f"sldSets({json.dumps(src)},'{lang}')")
                  ) == sorted(want)


def test_code_that_lacks_what_came_before_it_is_known():
    said = ["NameError: name 'freq' is not defined",
            "ReferenceError: freq is not defined",
            "Error: object 'freq' not found",
            'Error in f() : could not find function "f"']
    other = ["TypeError: 'int' object is not callable", "", "freq 2",
             "ZeroDivisionError: division by zero"]
    assert js(f"{json.dumps(said + other)}.map(sldLacks)") == [
        True] * 4 + [False] * 4


def test_a_show_loads_only_packages_it_knows():
    src = ("import numpy as np\nfrom matplotlib import pyplot\n"
           "import os, pandas\n# import scipy\nimport evil\n"
           "import numpyish\n")
    assert js(f"sldPacks({json.dumps(src)})") == [
        "numpy", "matplotlib", "pandas"]


# --------------------------------------------------------------------------
# kept in the file


def deck(a):
    return {"format": 1, "name": "T", "slides": [{"annots": [
        dict({"x": 5, "y": 5, "w": 40}, **a)]}]}


def said(a):
    return [(p.level, p.path) for p in validate_deck(deck(a))
            if "sliders" in p.path]


def test_the_file_format_has_the_sliders():
    code = {"k": "code", "text": "n = 4", "run": 1}
    assert said(dict(code, sliders=[
        {"n": "n"}, {"n": "m", "lo": 0, "hi": 9.5, "step": 0.5,
                     "label": "M"}, {"n": "k", "opts": ["a", "b"]}])) == []
    bad = said(dict(code, sliders=[
        3, {}, {"n": "n", "lo": "0"}, {"n": "k", "opts": "a"},
        {"n": "k", "label": 4}]))
    assert [b[0] for b in bad] == ["error"] * 5
    assert [b[1].split("sliders")[1] for b in bad] == [
        "[0]", "[1].n", "[2].lo", "[3].opts", "[4].label"]
    # on something that has no code they do nothing
    assert said({"k": "text", "text": "x", "sliders": [{"n": "n"}]}
                )[0][0] == "warn"


def test_the_sliders_are_written_down():
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert "| `sliders` | list |" in fmt
    assert "48t-slide-sliders" in assets.DECK_PARTS
    assert "48t2-slider-pick" in assets.DECK_PARTS


def test_a_code_box_takes_its_sliders_through_a_pptx():
    keep = "\n".join(lift_fn(assets.deck_js(), f) for f in (
        "layFolder", "cbShut", "cbJvOf"))
    back = lift_fn(assets.load("js/deck/62-pptx-import.js"), "pptCodeOf")
    box = {"k": "code", "text": "n = 4", "run": 1, "x": 5, "y": 6, "w": 40,
           "fold": 1, "folds": [2, 5], "foldOut": 1,
           "sliders": [{"n": "n", "lo": 0, "hi": 9}]}
    got = run_json("function deep(x){return JSON.parse(JSON.stringify(x));}\n"
                   + keep + "\n" + back + "\nconsole.log(JSON.stringify("
                   "pptCodeOf({x:5,y:6,w:40,jvcode:cbJvOf("
                   + json.dumps(box) + ")})));")
    assert got == box


def test_the_values_are_picked_on_the_code_tab():
    html = assets.load("html/deck.html")
    run = html[html.index('class="rbn-grp rbn-cb-run"'):
               html.index('class="rbn-grp rbn-cb-more')]
    assert 'id="cb-sliders"' in run and "<span>Sliders</span>" in run
