"""One bar, point or slice of a chart in a colour of its own (`cols`).

It is kept by the name of its category, as a series is known by its name, so
it stays with that category when the numbers are read again or change places.
Run in Node on the editor's own code: what is read, what is drawn, what goes
to PowerPoint and what comes back from it. The pane and the right click are
in test_chart_steps_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

from helpers_chart_steps import chart, code_take, run
from helpers_js import build_pptx, js_engine
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.pptx_read import read_pptx

pytestmark = pytest.mark.quick

# as much of a page as a chart is drawn with
PAGE = """
function El(t){this.tag=t;this.at={};this.kids=[];this.style={};
  this.classList={add:function(){},toggle:function(){}};}
El.prototype={setAttribute:function(k,v){this.at[k]=String(v);},
  getAttribute:function(k){return k in this.at?this.at[k]:null;},
  appendChild:function(e){this.kids.push(e);return e;},
  insertBefore:function(e){this.kids.unshift(e);return e;}};
var document={createElementNS:function(_,t){return new El(t);},
  createElement:function(t){return new El(t);}};
function pageOf(){return {mm:[338.67,190.5]};}
function pageBgOf(){return '#ffffff';}
function pageIsLight(){return true;}
function parseColor(){return null;}
function slideLook(){return {ink:'#222222',chartInk:'#222222',
  axis:'#888888',grid:'#cccccc',quiet:'#888888',line:'#cccccc',
  page:'#ffffff',light:true};}
function fontPpt(){return 'Arial';}
function rgbOf(){return null;}
var paintSlide=null,TOKENS_DEFAULT={c:{}};
/* the colour of each of its marks, by category */
function drawn(a){
  var out={};
  (function go(e){
    if(e.at['data-m']==='v'){
      var c=e.at['data-c'];
      (out[c]=out[c]||[]).push(e.at.fill);}
    e.kids.forEach(go);})(chartSvg(Object.assign({states:[{}]},a),null));
  return out;}
"""
PAL = ["#4fb3d9", "#f0a848", "#8fd18a", "#e07a9a"]


def _js(expr, **names):
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    return run(f"{PAGE}{given}console.log(JSON.stringify({expr}));")


def _one(**k):
    return chart(series=[{"name": "North", "ys": [12, 18, 25, 21],
                          "cols": {"Q3": "#ff0000", "Q9": "#00ff00"}}], **k)


@pytest.mark.parametrize("ct", ["bar", "hbar", "line", "scatter"])
def test_a_bar_or_a_point(ct):
    a = _one(ct=ct)
    assert _js("chartParse(a).series[0].pts", a=a) == ["", "", "#ff0000", ""]
    assert _js("drawn(a)", a=a) == {
        "0": [PAL[0]], "1": [PAL[0]], "2": ["#ff0000"], "3": [PAL[0]]}


@pytest.mark.parametrize("ct", ["pie", "doughnut"])
def test_a_slice_and_its_place_in_the_legend(ct):
    a = _one(ct=ct)
    assert _js("drawn(a)", a=a) == {
        "0": [PAL[0]], "1": [PAL[1]], "2": ["#ff0000"], "3": [PAL[3]]}
    # (a pie's legend is its slices: the red one is red there too)
    assert _js("chartLegendItems(a,chartParse(a),chartParse(a).series,"
               "chartPalette()).map(function(q){return q.color})", a=a) == [
        PAL[0], PAL[1], "#ff0000", PAL[3]]


@pytest.mark.parametrize("ct", ["area", "hist", "box", "waterfall"])
def test_a_chart_with_nothing_to_pick_out_has_none(ct):
    assert _js("chartParse(a).series[0].pts||null", a=_one(ct=ct)) is None
    assert _js("chartMarkWord(c)", c=ct) == ""


def test_it_is_known_by_its_category_and_only_in_its_own_series():
    a = chart(cats=["Q3", "Q1"], series=[
        {"name": "North", "ys": [1, 2], "cols": {"Q3": "#ff0000"}},
        {"name": "South", "ys": [3, 4]}])
    assert _js("drawn(a)", a=a) == {
        "0": ["#ff0000", PAL[1]], "1": [PAL[0], PAL[1]]}
    # and it is in a pile of bars as it is in a row of them
    assert _js("drawn(a)", a=dict(a, stack=1)) == {
        "0": ["#ff0000", PAL[1]], "1": [PAL[0], PAL[1]]}


def test_one_is_given_a_colour_and_loses_it():
    r = _js("""(function(){
      var se=a.series[0],out=[];
      chartMarkSet(a,0,'Q2','#123456');chartMarkSet(a,0,'Q4','@warm');
      out.push(JSON.stringify(se.cols));
      chartMarkSet(a,0,'Q2','');out.push(JSON.stringify(se.cols));
      chartMarkSet(a,0,'Q4','');out.push('cols' in se);
      // what it is given first is not what its series has already
      out.push(chartMarkHue(a,0)!==seriesColor(se,0,chartPalette()));
      return out;})()""", a=chart())
    assert r == ['{"Q2":"#123456","Q4":"@warm"}', '{"Q4":"@warm"}', False,
                 True]


def test_code_names_a_bar_by_its_category():
    def cols(js):
        a = chart()
        r = code_take("javascript", f"function steps(chart){{{js}}}", a)
        assert "bad" not in r, r
        return [[se.get("cols") for se in v["series"]] for v in r["all"]]
    red = {"Q3": "#ff0000"}
    assert cols("return [chart,{colors:{Q3:'#f00'}},{title:'x'},"
                "{colors:{Q3:null,Q1:'#f00'}}]") == [
        [None, None], [red, red], [red, red],
        [{"Q1": "#ff0000"}] * 2]
    # a series named takes its bars back with it
    assert cols("return [chart,{colors:{Q3:'#f00'}},"
                "{colors:{North:'#00f'}}]")[2] == [None, red]


def test_powerpoint_has_it_and_gives_it_back():
    if js_engine() is None:
        pytest.skip("no JS engine")
    kinds = ["bar", "hbar", "line", "scatter", "pie", "doughnut"]
    cats = {"scatter": ["1", "2", "3", "4"]}
    decks = [dict(_one(ct=ct), cats=cats.get(ct, ["Q1", "Q2", "Q3", "Q4"]),
                  x=5, y=5, w=80, h=60) for ct in kinds]
    decks[3]["series"][0]["cols"] = {"3": "#ff0000"}
    items = [_js("chartSpecItem(a,slideLook(),function(){})", a=a)
             for a in decks]
    for a, it in zip(decks, items, strict=True):
        it.update({"t": "chart", "x": 5, "y": 5, "w": 80, "h": 60})
        assert it["series"][0]["pts"][2] == "#ff0000", a["ct"]
    data, report = build_pptx({
        "title": "x", "widthMm": 339, "heightMm": 191, "bg": "#ffffff",
        "slides": [{"bg": "#ffffff", "trans": "", "notes": "",
                    "items": [it]} for it in items]})
    assert report["skipped"] == 0
    back = read_pptx(data)["spec"]["slides"]
    for a, slide in zip(decks, back, strict=True):
        it = next(q for q in slide["items"] if q["t"] == "chart")
        b = {"k": "chart", "ct": it["ct"], "cats": it["cats"], "series": [
            {k: v for k, v in se.items() if k in ("name", "ys", "color",
                                                  "pts")}
            for se in it["series"]]}
        got = _js("(chartFromPptx(b,it),b)", b=b, it=it)
        se = got["series"][0]
        key = "3" if a["ct"] == "scatter" else "Q3"
        # the slices that are only the palette's are not colours of their own
        assert se.get("cols") == {key: "#ff0000"}, (a["ct"], se)
        assert "pts" not in se


def test_a_file_that_has_it_wrong_is_told():
    def said(cols):
        a = dict(_one(), x=1, y=2, w=30, h=30)
        a["series"][0]["cols"] = cols
        return [(p.path.split("annots[0].")[1], p.level) for p in
                validate_deck([{"name": "d", "slides": [
                    {"layout": "blank", "annots": [a]}]}])]
    assert said({"Q3": "#ff0000"}) == []
    assert said(["#ff0000"]) == [("series[0].cols", "error")]
    assert said({"Q3": 5}) == [("series[0].cols", "warn")]
