"""An equation that turns into other equations, and a shape into other shapes.

Run in Node, on the editor's own code and with no page: what a step holds and
what an object is while one of its steps is on the slide (47f-item-steps.js),
which symbol becomes which and how an outline bends (itemTween,
47g-item-morph.js). What it looks like in a show, an exported page and the
Steps pane is test_item_steps_in_a_browser.py.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_chart_steps import JS, PARTS, run
from helpers_js import lift_fn, lift_var
from junoview.notebook.deck_schema import ITEM_STEP_KEYS, validate_deck

# what makes a thing a shape, or an equation, and a shape with words in it
KINDS = "".join(lift_fn(JS, f) for f in (
    "isShapeText", "isShp", "shpTakesWords", "shpWords", "shpBare",
    "swOf", "lineStyle", "texIsh", "texInline", "texEnd", "texFrom",
    "texFind", "isMaths")) + ";" + lift_var(
    JS, "SHP_WORDKEYS") + """
var SHAPE_GLYPH={},SW_DEFAULT=1;
function shpNameOf(id){return {rect:'Rectangle',ellipse:'Ellipse',
  star:'Star'}[id]||id;}
function shbRingsNorm(v){return Array.isArray(v)&&v.length?v:null;}
function fpTidy(a){delete a.fp.junk;}
// the text a file has of it, and of the slide it is on
function file(a){return JSON.stringify({annots:[a]});}
"""


def js(expr, **names):
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    return run(f"{KINDS}{given}console.log(JSON.stringify({expr}));")


def do(body, **names):
    """run some lines and answer with what they return"""
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    return run(f"{KINDS}{given}console.log(JSON.stringify("
               f"(function(){{{body}}})()));")


def shape(*states, **k):
    return {"k": "rect", "x": 10, "y": 20, "w": 30, "h": 40, "oid": "o1",
            "fillc": "#9cc4ee", "fill": 1, **k,
            **({"states": list(states)} if states else {})}


def eqn(*lines, **k):
    return {"k": "text", "maths": 1, "x": 10, "y": 20, "w": 60, "oid": "o2",
            "size": 5, "text": f"$$ {lines[0]} $$", **k,
            **({"states": [{"text": f"$$ {t} $$"} for t in lines[1:]]}
               if len(lines) > 1 else {})}


# --------------------------------------------------------------------------
# what a step holds


def test_a_step_is_what_is_different_from_the_one_before():
    a = shape({"shape": "ellipse"}, {"x": 50, "fillc": "#e07a9a"},
              {"fillc": None, "shape": "star"})
    assert js("[0,1,2,3].map(k=>{var v=chsAt(a,k);"
              "return [v.shape||'rect',v.x,v.fillc||'']})", a=a) == [
        ["rect", 10, "#9cc4ee"], ["ellipse", 10, "#9cc4ee"],
        ["ellipse", 50, "#e07a9a"], ["star", 50, ""]]
    # the thing drawn has no steps of its own, and the object is as it was
    assert js("['states' in chsAt(a,2),a.states.length]", a=a) == [False, 3]


def test_the_steps_of_a_list_of_shapes():
    """chsPut, which every change to the steps goes through."""
    got = do("""chsPut(a,[a,{shape:'ellipse',x:10,y:20,w:30,h:40,fill:1,
      fillc:'#9cc4ee'},{shape:'ellipse',x:60,y:20,w:30,h:40,fill:1}],
      [null,{after:1},{dur:2}]);return a""", a=shape(name="Box"))
    assert got["states"] == [
        {"after": 1, "shape": "ellipse"},
        {"dur": 2, "x": 60, "fillc": None}]
    assert got["name"] == "Box" and "shape" not in got


def test_what_belongs_to_the_object_is_in_no_step():
    a = shape({"name": "Other", "anim": {"type": "fade"}, "tie": 4,
               "x": 50, "k": "image"})
    v = js("chsAt(a,1)", a=a)
    assert v["x"] == 50 and v["k"] == "rect"
    assert not {"name", "anim", "tie"} & set(v)


@pytest.mark.parametrize("a", [
    {"k": "image", "states": [{"x": 5}]},
    {"k": "arrow", "states": [{"x": 5}]},
    {"k": "text", "flow": "f1", "text": "a", "states": [{"x": 5}]},
    {"k": "text", "bib": 1, "text": "a", "states": [{"x": 5}]},
    {"k": "text", "text": "a", "pg": [{"text": "b"}], "states": [{"x": 5}]},
])
def test_what_has_no_steps(a):
    assert js("[chsOf(a),chsClicks(a),stpCan(a)]", a=a) == [[], 0, False]


def test_who_is_offered_them():
    """A shape and an equation; words only once they have some."""
    assert js("[stpCan(a),stpCan(b),stpCan({k:'text',text:'Hi'}),"
              "stpCan({k:'text',text:'Hi',states:[{text:'Bye'}]}),"
              "stpCan({k:'text',text:'$x^2$'}),stpCan(null)]",
              a=shape(), b=eqn("x")) == [True, True, False, True, True, False]


def test_an_equations_clicks_are_counted_as_a_charts_are():
    a = eqn("a", "b", "c", "d")
    a["states"][1]["on"] = 1
    a["states"][2]["after"] = 2
    assert js("[chsClicks(a),chsLead(a),chsGroups(a),chsLong(a,[0,1])]",
              a=a) == [2, 0, [[0, 1], [2]], 2]


# --------------------------------------------------------------------------
# worn: on the slide it is the step that is lit


def test_on_the_slide_it_is_the_step_that_is_lit():
    a = shape({"shape": "ellipse", "x": 50}, {"fillc": "#e07a9a"})
    got = do("""stpWear(a,1);var w=[a.shape,a.x,a.fillc,a.stp.k];
      a.x=70;stpWear(a,2);w.push(a.x,a.fillc);stpOff(a);
      return [w,a]""", a=a)
    assert got[0] == ["ellipse", 50, "#9cc4ee", 1, 70, "#e07a9a"]
    # what was changed while step 1 was on it is changed in step 1
    assert got[1] == shape({"shape": "ellipse", "x": 70},
                           {"fillc": "#e07a9a"})


def test_looking_at_a_step_changes_no_letter_of_the_file():
    """Undo and a save compare the text: the same object is the same text,
    whichever of its steps is looked at, and its keys keep their order."""
    a = shape({"on": 1, "shape": "ellipse", "dur": 2, "grad": {"c2": "#fff"}},
              {"x": 50, "junk": 1}, {"fillc": None, "x": None},
              name="Box", anim={"type": "fade", "order": 1})
    assert do("""var was=file(a),out=[];
      [1,2,3,2,0,3].forEach(k=>{stpWear(a,k);out.push(file(a)===was);});
      stpOff(a);out.push(file(a)===was);return out""", a=a) == [True] * 7


def test_a_change_to_the_first_is_in_the_steps_after_it():
    a = shape({"shape": "ellipse"}, {"x": 50})
    assert do("""stpWear(a,0);a.fillc='#000000';stpWear(a,2);
      return [a.fillc,a.shape,a.x]""", a=a) == ["#000000", "ellipse", 50]


def test_what_is_put_back_as_it_was_is_no_difference():
    a = shape({"x": 50})
    assert do("stpWear(a,1);a.x=10;a.h=60;stpOff(a);return a.states",
              a=a) == [{"h": 60}]


def test_what_the_object_has_whatever_its_step():
    """Its name, its place in the build and what it is tied to are not a
    step's, whichever is lit when they are changed."""
    a = shape({"x": 50}, anim={"type": "fade", "order": 0})
    assert do("""stpWear(a,1);a.name='Box';a.anim.order=2;a.lock=1;
      stpOff(a);return a""", a=a) == shape(
        {"x": 50}, anim={"type": "fade", "order": 2}, name="Box", lock=1)


def test_a_step_keeps_how_it_comes_and_stays_the_same_object():
    a = shape({"dur": 3, "after": 1, "x": 50})
    assert do("""var st=a.states[0];stpWear(a,1);a.y=5;stpOff(a);
      return [a.states[0]===st,st]""", a=a) == [
        True, {"dur": 3, "after": 1, "x": 50, "y": 5}]


def test_a_copy_of_the_object_alone_is_of_what_is_on_the_slide():
    """A drag that is given up puts `deep(a)` back; a slide or a deck that
    is copied has the object by itself."""
    a = shape({"x": 50})
    assert do("""stpWear(a,1);var own=deep(a),sl=deep({annots:[a]}).annots[0];
      a.x=90;Object.keys(a).forEach(k=>{delete a[k];});
      Object.keys(own).forEach(k=>{a[k]=own[k];});
      var on=[own.x,own.stp.k,sl.x,'stp' in sl,a.x];stpOff(a);
      return [on,a]""", a=a) == [[50, 1, 10, False, 50], shape({"x": 50})]


def test_all_of_them_taken_off_for_a_while():
    a = shape({"x": 50})
    assert do("""stpWear(a,1);stpLive=[[a,{}]];
      var seen=stpBareFor(function(){a.name='N';return [a.x,'stp' in a];});
      return [seen,a.x,a.stp.k,a.name]""", a=a) == [[10, False], 50, 1, "N"]


def test_the_steps_changed_while_one_is_lit():
    a = shape({"x": 50}, {"x": 60}, {"x": 70})
    assert do("""stpWear(a,2);a.y=1;var v=chsAll(a),
      how=[null].concat(chsOf(a));
      v.splice(1,1);how.splice(1,1);chsPut(a,v,how,0);
      return ['stp' in a,a]""", a=a) == [
        False, shape({"x": 60, "y": 1}, {"x": 70})]


# --------------------------------------------------------------------------
# what else changes them


def test_a_copy_goes_where_it_is_put_at_every_step():
    a = shape({"x": 50}, {"shape": "star"}, {"y": 60, "x": 0})
    assert do("a.x+=2;a.y+=3;stpShift(a,2,3);"
              "return [0,1,2,3].map(k=>{var v=chsAt(a,k);return [v.x,v.y];})",
              a=a) == [[12, 23], [52, 23], [52, 23], [2, 63]]


def test_a_shape_that_is_given_words_has_them_named_in_its_steps():
    """A shape with words keeps its height and its line under other names:
    its steps go on saying the same of them."""
    a = shape({"h": 60}, {"color": "#ff0000", "sw": 4}, color="#1f5fa8")
    got = do("""shpWords(a);a.text='Hi';var w=deep(a);
      a.text='';shpBare(a);return [w,a]""", a=a)
    assert got[0]["states"] == [{"fh": 60}, {"bdc": "#ff0000", "bw": 4}]
    assert got[0]["fh"] == 40 and got[0]["k"] == "text"
    assert got[1]["states"] == a["states"] and got[1]["h"] == 40


def test_words_given_to_one_step_are_in_it_and_those_after():
    a = shape({"h": 60}, {"h": 70})
    got = do("""stpWear(a,1);shpWords(a);a.text='Hi';stpOff(a);
      return [a,chsAt(a,0),chsAt(a,1),chsAt(a,2)]""", a=a)
    assert got[0]["k"] == "rect" and got[1]["h"] == 40
    assert "text" not in got[1]
    assert [(v["k"], v["text"], v["fh"], v.get("h")) for v in got[2:]] == [
        ("text", "Hi", 60, None), ("text", "Hi", 70, None)]


def test_a_file_that_says_something_odd_can_still_be_drawn():
    a = shape(None, 3, {"x": 50, "rings": "no", "fp": {"type": "solid",
                                                      "junk": 1}},
              stp={"k": 1}, toString="x")
    got = do("stpNorm(a);return [a,[0,1,2,3,9].map(k=>chsAt(a,k).x)]", a=a)
    assert "stp" not in got[0]
    assert got[0]["states"][2] == {"x": 50, "fp": {"type": "solid"}}
    assert got[1] == [10, 10, 10, 50, 50]


def test_what_a_step_is_called():
    a = shape({"shape": "ellipse"}, {"x": 50}, {"w": 5}, {"fillc": "#fff"},
              {}, {"rot": 45}, {"adj": [3]})
    assert js("[1,2,3,4,5,6,7].map(k=>chsSay(a,k))", a=a) == [
        "Turns into: ellipse", "Moves", "Another size", "A new look",
        "No change yet", "Turns", "Another shape"]
    e = eqn("a+b=c", "a=c-b", "x" * 60)
    assert js("[0,1,2].map(k=>chsSay(e,k))", e=e) == [
        "As it arrives", "\u201ca=c-b\u201d",
        "\u201c" + "x" * 39 + "\u2026\u201d"]


# --------------------------------------------------------------------------
# which symbol becomes which

# a line of symbols as a drawing has them, ten wide each
LINE = """
function line(t,y){return t.split('').map(function(c,i){
  return {t:c,c:/[a-z]/.test(c)?'a':/\\d/.test(c)?'n':c==='='?'r':'o',
    x:i*10,y:y||0,w:10,h:12,col:[0,0,0,1],op:1};});}
function words(t){return t.split(' ').map(function(c,i){
  return {t:c,c:'w',x:i*10,y:0,w:10,h:12,col:[0,0,0,1],op:1};});}
function pic(l,p){return {box:{x:0,y:0,w:100,h:100,r:0},op:1,leaves:l||[],
  parts:p||[]};}
function become(a,b){
  return itemTween(pic(a),pic(b),0).pairs(a,b).map(function(p){
    return a[p[0]].t+p[0]+'>'+p[1];}).sort();}
"""


@pytest.mark.parametrize("was,now,want", [
    # a term that changes sides takes itself across, and the sign does not
    # pretend to be the other sign
    ("2x+4=10", "2x=10-4", "20>0 x1>1 43>6 =4>2 15>3 06>4"),
    ("a+b=c", "a=c-b", "a0>0 b2>4 =3>1 c4>2"),
    ("y=mx+b", "y-b=mx", "y0>0 =1>3 m2>4 x3>5 b5>2"),
    # what is alike stays where it is, and the two that changed places do
    ("ax+bx+c", "bx+ax+c", "a0>3 x1>1 +2>2 b3>0 x4>4 +5>5 c6>6"),
    ("e=mc2", "e/m=c2", "e0>0 =1>3 m2>2 c3>4 24>5"),
    # a digit by itself says little of where it came from: one of two is
    # taken for another only where it stands
    ("1+a=1", "a=1+1", "+1>3 a2>0 =3>1 14>2"),
    # the sign the two sides are on either side of comes before a digit that
    # both have, and is not the small one under a sum
    ("1/2+1/32=4", "Sk=01/2k=2", "10>4 /1>5 22>6 =8>8"),
    ("x2", "2x", "x0>1 21>0"),
    ("xyz", "", ""),
])
def test_which_symbol_becomes_which(was, now, want):
    got = run(LINE + f"console.log(JSON.stringify(become(line('{was}'),"
              f"line('{now}'))))")
    assert got == sorted(want.split())


# a list, as [its marks, its lines]
LIST = """
function list(marks,lines){
  var out=[];
  lines.split('/').forEach(function(l,i){
    var m=marks==='.'?'.':marks+(i+1);
    out.push({t:m,c:'m',x:-10,y:i*20,w:0,h:12,col:[0,0,0,1],op:1});
    words(l).forEach(function(q){q.y=i*20;out.push(q);});});
  return out;}
"""


@pytest.mark.parametrize("was,now,want", [
    # a bullet goes with its line, and a new line brings its own
    ("'.','one/two'", "'.','one/new/two'", ".0>0 one1>1 .2>4 two3>5"),
    # one whose words are others now stays where it is
    ("'.','one/two'", "'.','one/six'", ".0>0 one1>1 .2>2"),
    # numbers stay, and the lines change places among them
    ("'#','one/two'", "'#','two/one'", "#10>0 one1>3 #22>2 two3>1"),
    ("'.','one/two'", "'#','one/two'", "one1>1 two3>3"),
])
def test_a_lists_marks(was, now, want):
    got = run(LINE + LIST + "console.log(JSON.stringify(become("
              f"list({was}),list({now}))))")
    assert got == sorted(want.split())


def test_a_new_line_comes_in_one_piece():
    """whatever the lines round it do: a word moves with its own line"""
    got = run(LINE + LIST + """
var a=list('.','one/two'),b=list('.','one/quite new/two');
console.log(JSON.stringify(itemTween(pic(a),pic(b),0).leaves.filter(
  function(q){return q.s&&(q.i===3||q.i===4);}).map(function(q){
    return [q.at(0,.6).y,q.at(1,1).y];})));""")
    assert got == [[20, 20], [20, 20]]


def test_what_is_behind_words_stretches_and_never_grows_out_of_nothing():
    """as a fraction's bar does, which is drawn from its middle out"""
    got = run(LINE + """
function box(c,x,w){return {t:'l:span',c:c,x:x,y:0,w:w,h:12,
  col:[1,1,0,1],op:1};}
function at(a,b,k){return itemTween(pic(a),pic(b),0).leaves.map(function(q){
  var o=q.at(k,k);return [q.s,o.x,o.w,o.op];});}
console.log(JSON.stringify([at([box('b',0,40)],[box('b',20,80)],.5),
  at([],[box('b',20,80)],.75),at([],[box('l',20,80)],.75)]));""")
    assert got[0] == [[1, 10, 60, 1]]
    assert got[1] == [[1, 20, None, 0.5]]
    assert got[2] == [[1, 40, 40, 1]]


def test_words_that_stay_and_words_that_change():
    got = run(LINE + "console.log(JSON.stringify(become("
              "words('the warm air rises'),words('the cold air sinks'))))")
    assert got == ["air2>2", "the0>0"]


def _at(was, now, ks=(0, 0.5, 1)):
    """every symbol of the change, at these shares of it"""
    return run(LINE + f"""
      var M=itemTween(pic(line('{was}')),pic(line('{now}')),0);
      console.log(JSON.stringify(M.leaves.map(function(l){{
        return [l.s,l.i,{list(ks)}.map(function(k){{
          var o=l.at(k,k);return [o.x,o.y,o.op];}})];}})));""")


def test_a_symbol_travels_from_its_place_to_its_place():
    got = {(s, i): at for s, i, at in _at("a+b=c", "a=c-b")}
    b = got[(1, 4)]
    assert (b[0][0], b[2][0]) == (20, 40)
    assert all(q[2] == 1 for q in b)
    # and what only one has goes, or comes, beside what it stood by
    plus, minus = got[(0, 1)], got[(1, 3)]
    assert (plus[0][2], plus[2][2]) == (1, 0)
    assert (minus[0][2], minus[2][2]) == (0, 1)
    assert minus[2][0] == 30


def test_two_that_change_sides_go_round_one_another():
    got = {(s, i): at for s, i, at in _at("e=m", "m=e")}
    e, m, eq = got[(1, 2)], got[(1, 0)], got[(1, 1)]
    assert e[1][0] == m[1][0] == 10          # they meet in the middle...
    assert abs(e[1][1] - m[1][1]) > 12       # ...one over the other
    assert [q[1] for q in (e[0], e[2], m[0], m[2], eq[1])] == [
        pytest.approx(0)] * 5


# --------------------------------------------------------------------------
# an outline into another

OUT = """
function face(p,more){return Object.assign({r:[{p:p,o:0}],f:[255,0,0,1],
  l:null,sw:0,dash:'',x:0},more);}
function circle(r,n){var p=[];for(var i=0;i<n;i++)
  p.push([r*Math.cos(i*2*Math.PI/n),r*Math.sin(i*2*Math.PI/n)]);return p;}
var SQ=[[-50,-50],[50,-50],[50,50],[-50,50]];
function near(p,q){return p.every(function(a){return q.some(function(b){
  return Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])<1e-6;});});}
function on(p,q){               // is every point of p on the outline q?
  return p.every(function(a){return q.some(function(b,i){
    var c=q[(i+1)%q.length],l=Math.hypot(c[0]-b[0],c[1]-b[1]);
    return Math.abs(Math.hypot(a[0]-b[0],a[1]-b[1])
      +Math.hypot(a[0]-c[0],a[1]-c[1])-l)<1e-6;});});}
"""


@pytest.mark.parametrize("a,b", [
    ("SQ", "circle(50,96)"),
    ("circle(50,96)", "circle(40,10)"),
    ("circle(30,3)", "SQ"),
    ("SQ", "SQ.map(q=>[q[0]*2,q[1]])"),
    # drawn the other way round
    ("SQ", "circle(50,50).reverse()"),
])
def test_an_outline_is_itself_at_each_end(a, b):
    got = run(LINE + OUT + f"""
      var A={a},B={b},P=itemTween(pic([],[face(A)]),pic([],[face(B)]),0)
        .parts;
      var s=P[0].at(0,0).r[0].p,e=P[0].at(1,1).r[0].p;
      console.log(JSON.stringify([P.length,near(A,s)&&on(s,A),
        near(B,e)&&on(e,B)]));""")
    assert got == [1, True, True]


def test_an_outline_does_not_fold_up_on_the_way():
    """Half way from a square to a circle is something as big as either:
    the two are walked round from the points that lie nearest."""
    lo, hi = run(LINE + OUT + """
      var P=itemTween(pic([],[face(SQ)]),pic([],[face(circle(50,96)
        .reverse())]),0).parts,r=P[0].at(.5,.5).r[0].p.map(function(q){
          return Math.hypot(q[0],q[1]);});
      console.log(JSON.stringify([Math.min(...r),Math.max(...r)]));""")
    assert 48 < lo and hi < 63


def test_a_hole_opens_from_a_point():
    got = run(LINE + OUT + """
      var hole=face(circle(50,40),{r:[{p:circle(50,40),o:0},
        {p:circle(20,24),o:0}]});
      var P=itemTween(pic([],[face(SQ)]),pic([],[hole]),0).parts;
      console.log(JSON.stringify([0,.5,1].map(function(k){
        var r=P[0].at(k,k).r;
        return [r.length,Math.round(Math.hypot.apply(0,r[1].p[0]))];})));""")
    assert got == [[2, 0], [2, 10], [2, 20]]


def test_colours_and_lines_go_from_one_to_the_other():
    got = run(LINE + OUT + """
      var a=face(SQ,{l:[0,0,0,1],sw:4}),b=face(SQ,{f:[0,0,255,1]});
      var P=itemTween(pic([],[a]),pic([],[b]),0).parts[0];
      console.log(JSON.stringify([0,.5,1].map(function(k){
        var o=P.at(k,k);return [o.f,o.l,o.sw];})));""")
    assert got == [[[255, 0, 0, 1], [0, 0, 0, 1], 4],
                   [[127.5, 0, 127.5, 1], [0, 0, 0, 0.5], 2],
                   [[0, 0, 255, 1], [0, 0, 0, 0], 0]]


def test_a_fill_is_under_all_of_a_boxs_line_and_half_of_a_shapes():
    got = run(LINE + OUT + """
      var line={l:[0,0,0,.5],sw:8},box=face(SQ,{...line,e:4}),
        star=face(circle(50,10),line);
      console.log(JSON.stringify([[[box],[star]],[[],[box]]].map(function(q){
        var P=itemTween(pic([],q[0]),pic([],q[1]),0).parts[0];
        return [0,.5,1].map(function(k){return P.at(k,k).e;});})));""")
    assert got == [[4, 2, 0], [4, 4, 4]]


def test_a_picture_and_a_colour_are_never_both_half_gone():
    """What is behind the shape would show through it on the way. Together
    they are as solid as what each is, in proportion."""
    got = run(LINE + OUT + """
      var P=face(SQ,{x:1,f:null}),C=face(SQ),H=face(SQ,{f:[255,0,0,.5]});
      console.log(JSON.stringify([[P,C],[C,P],[P,P],[P,H],[H,P]].map(
        function(q){
          var at=itemTween(pic([],[q[0]]),pic([],[q[1]]),0).parts[0].at;
          return [0,.5,1].map(function(k){
            var o=at(k,k),c=o.f?o.f[3]:0;
            return +(c+(o.xa+o.xb)*(1-c)).toFixed(6);});})));""")
    assert got == [[1, 1, 1]] * 3 + [[1, .75, .5], [.5, .75, 1]]


def test_its_corners_are_those_of_the_shape_it_rests_as():
    got = run(LINE + OUT + """
      var a=face(SQ,{j:['miter',8,'butt']}),b=face(SQ,{j:['round',4,'round']});
      var P=itemTween(pic([],[a]),pic([],[b]),0).parts[0];
      console.log(JSON.stringify([0,.4,.6,1].map(function(k){
        return P.at(k,k).j[0];})));""")
    assert got == ["miter", "miter", "round", "round"]


def test_a_shape_turns_the_short_way_round():
    got = run(LINE + """
      function box(r){return {box:{x:0,y:0,w:10,h:10,r:r},op:1};}
      console.log(JSON.stringify([[350,10],[0,90],[10,350]].map(function(p){
        return itemTween(box(p[0]),box(p[1]),0).box(.5).r;})));""")
    assert got == [360, 45, 0]


@pytest.mark.parametrize("fn", ["itemTween", "itemMorph"])
def test_what_an_exported_page_carries_stands_alone(fn):
    """It goes into the page as text (htmlPlayer): it may use nothing of the
    editor's, and must not look like the end of a script."""
    src = run(f"console.log(JSON.stringify({fn}.toString()))")
    assert "</" not in src
    ours = set(re.findall(r"^  (?:function|var) (\w+)", PARTS, re.M)) - {fn}
    used = set(re.findall(r"(?<![\w.$'])([A-Za-z_]\w+)(?=\()", src))
    here = set(re.findall(r"function (\w+)\(", src)) | set(
        re.findall(r"(\w+)=function", src))
    assert not (used & ours) - here, (used & ours) - here


# --------------------------------------------------------------------------
# the file


def test_the_schema_knows_what_a_step_says():
    assert set(js("STP_KEYS")) | {"dur", "after", "on", "first"} == set(
        ITEM_STEP_KEYS)


def _problems(a):
    deck = {"name": "d", "slides": [{"layout": "blank", "annots": [a]}]}
    return [(p.path.split("annots[0].")[-1], p.level)
            for p in validate_deck(deck) if "annots[0]" in p.path]


def test_what_the_validator_says_of_steps():
    assert _problems(eqn("x", "y", "z", gen={
        "lang": "python", "src": "x", "of": "text abc"})) == []
    assert _problems(shape(
        {"first": 1, "shape": "ellipse", "adj": None, "x": 50, "dur": 2},
        {"k": "text", "text": "Hi", "h": None, "fh": 40, "after": 0.5},
        {"on": 1, "shadow": "soft", "fillc": None})) == []
    assert _problems(shape({"k": "chart", "ct": "bar"}, {"x": "9", "w": 1280},
                           {"first": 1, "fh": True})) == [
        ("states[0].ct", "warn"), ("states[0].k", "error"),
        ("states[1].x", "error"), ("states[1].w", "warn"),
        ("states[2].fh", "error"), ("states[2].first", "warn")]
    assert _problems(shape(states=3)) == [("states", "error")]
    # what has no steps is let be with whatever it carries
    assert _problems({"k": "image", "x": 1, "y": 1, "w": 5, "h": 5,
                      "src": "data:,", "states": 3}) == []
