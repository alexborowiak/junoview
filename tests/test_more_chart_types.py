"""More chart types: horizontal bar, area, histogram, box plot, doughnut and
waterfall, with legend position and axis limits.

The arithmetic a type needs before it is drawn (bins, quartiles, running
totals, limits) is pure and run here, lifted out of the deck as
test_chart_editor does it. The .pptx half is driven: each type goes out
through JunoPptx.build as real chart XML (a histogram, a box plot and a
waterfall as PowerPoint 2016's own charts, with an ordinary one to fall back
on) and comes back through the reader; PowerPoint's own files are read, from
the XML PowerPoint 16 wrote for Insert > Chart. The shapes PowerPoint
requires are pinned below.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.deck_schema import CHART_TYPES, validate_deck
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations
from junoview.notebook.sources import sheet_rows

ROOT = Path(__file__).resolve().parent.parent

_STUBS = """
var CHART_PALETTE=['#4fb3d9','#f0a848','#8fd18a','#e07a9a','#b39ddb','#f2d16b'];
function chartPalette(){return CHART_PALETTE;}
function tokVal(v){return v;}
function deep(o){return JSON.parse(JSON.stringify(o));}
"""
_FNS = ("chartStep", "chartScale", "chartTicks", "chartTidy", "chartPos",
        "chartFmt",
        "chartStackTops", "seriesOwn", "seriesColor", "chartParse",
        "chartShownSeries", "chartSeriesCount", "chartSeriesNames",
        "chartCellNum", "chartFromRows", "chartCsvLine", "chartCsvRows",
        "chartCsvOf",
        "chartRowsOf",
        "chartKind", "chartPieLike", "chartRaw", "chartKindKey",
        "chartKindName", "chartKindPic", "chartSetKind", "chartSample",
        "chartIsSample", "chartLegendAuto", "chartLegendOn",
        "chartLegendNow", "chartLegendSet", "chartWfColors",
        "chartLegendItems", "chartLegendPlan", "chartNum", "chartLimit",
        "chartBins", "chartAutoBin", "chartQuantile", "chartBox",
        "chartWaterfall", "chartCatWords", "chartPptx", "chartFromPptx")
_VARS = ("CHART_GALLERY", "CHART_LEGPOS", "CHART_WF", "CHART_SAMPLES",
         "CHART_SAMPLE")


def _run(script: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    pre = (_STUBS + "\n".join(lift_var(src, v) for v in _VARS) + "\n"
           + "\n".join(lift_fn(src, f) for f in _FNS) + "\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith(("{", "["))][-1])


# ------------------------------------------------------------ the gallery


def test_the_gallery_draws_every_type_and_the_schema_knows_each():
    got = _run("""
      console.log(JSON.stringify(CHART_GALLERY.map(function(k){
        return {key:k[0],ct:k[1],stack:k[2],name:k[3],tip:k[4],
          pic:chartKindPic(k[0])};})));
    """)
    assert len(got) == 16                     # four to a row, no gaps
    assert {k["ct"] for k in got} == set(CHART_TYPES)
    assert len({k["key"] for k in got}) == 16
    pics = [k["pic"] for k in got]
    assert len(set(pics)) == 16               # each its own drawing
    for k in got:
        shapes = re.findall(r"<(rect|path|polygon|polyline|circle)\b",
                            k["pic"])
        assert len(shapes) >= 2, k["key"]
        assert "NaN" not in k["pic"] and "undefined" not in k["pic"]
        assert k["name"] and k["tip"] and "—" not in k["name"] + k["tip"]
    by = {k["key"]: k for k in got}
    assert by["hbar-s"]["stack"] == "std" and by["area-p"]["stack"] == "pct"


def test_one_gallery_for_every_door():
    out = assets.deck_js()
    # Objects > Chart, the Chart pane and the right-click row
    assert "chartGalleryPop(at||$('#dc-chart'),''" in out
    assert "chartGallery(chartKindKey(a),function(k){" in out
    assert "chartGalleryPop(c.ev,chartKindKey(v),function(k){" in out
    assert "row('Chart type','',function(){" in out
    assert "window.SemDeckChart.insert(ev," in out
    # the four-row list of types is gone with the table it read
    assert "CHART_TYPES" not in out
    assert "47b-chart-types" in assets.DECK_PARTS


def test_a_type_is_picked_without_losing_the_numbers():
    got = _run("""
      var G={};CHART_GALLERY.forEach(function(k){G[k[0]]=k;});
      var a={k:'chart',ct:'bar',cats:['a','b','c'],
        series:[{name:'S',ys:[1,2,9]}]};
      chartSetKind(a,G['area-s']);
      var one=JSON.parse(JSON.stringify(a));
      chartSetKind(a,G['box']);
      var two=JSON.parse(JSON.stringify(a));
      chartSetKind(a,G['hbar-p']);
      /* a sample nobody has typed over takes the new type's sample */
      var s={k:'chart',ct:'bar',cats:['A','B','C'],series:[
        {name:'Series 1',ys:[3,5,2]},{name:'Series 2',ys:[2,3,4]}]};
      chartSetKind(s,G['waterfall']);
      var linked={k:'chart',ct:'bar',ref:'nb::t',cats:['A','B','C'],series:[
        {name:'Series 1',ys:[3,5,2]},{name:'Series 2',ys:[2,3,4]}]};
      chartSetKind(linked,G['hist']);
      console.log(JSON.stringify({one:one,two:two,three:a,s:s,
        linked:linked.series[0].ys,names:[chartKindName(one),
        chartKindName(a),chartKindName({k:'chart',ct:'newer-than-this'})]}));
    """)
    assert (got["one"]["ct"], got["one"]["stack"]) == ("area", 1)
    assert got["two"]["ct"] == "box" and "stack" not in got["two"]
    assert (got["three"]["ct"], got["three"]["stack"]) == ("hbar", "pct")
    for k in ("one", "two", "three"):
        assert got[k]["series"][0]["ys"] == [1, 2, 9]
    assert got["s"]["series"][0]["tot"] == [1, 0, 0, 0, 1]
    assert got["linked"] == [3, 5, 2]         # a table's numbers are its own
    # a type from a newer file is drawn as bars, and called that
    assert got["names"] == ["Stacked area", "100% horizontal", "Bar"]


# --------------------------------------------------------- the arithmetic


def test_a_histogram_bins_by_width_by_number_and_by_itself():
    got = _run("""
      var marks=[37,41,45,48,50,52,55,58,59,60,61,64,66,70,78,94];
      console.log(JSON.stringify({
        w:chartBins([marks],{w:10}),
        n:chartBins([marks],{n:4}),
        auto:chartBins([marks],{}),
        edge:chartBins([[0,10,20,30]],{w:10}),
        two:chartBins([[1,2,3],[2,9]],{w:5}),
        blank:chartBins([[null,5,null,6]],{n:1}),
        same:chartBins([[4,4,4]],{}),
        none:chartBins([[null]],{}),
        many:chartBins([[0,1000000]],{w:1}).n,
        small:chartBins([[0.1,0.2,0.3]],{w:0.1})}));
    """)
    # tens start at a multiple of ten, not at the least mark
    assert got["w"]["edges"] == [30, 40, 50, 60, 70, 80, 90, 100]
    assert got["w"]["counts"] == [[1, 3, 5, 4, 2, 0, 1]]
    # so many bins divide the range of the values evenly, ends included
    assert got["n"]["edges"][0] == 37 and got["n"]["edges"][-1] == 94
    assert sum(got["n"]["counts"][0]) == 16 and got["n"]["n"] == 4
    # automatic is a width that reads
    assert got["auto"]["auto"] and got["auto"]["w"] in (5, 10)
    assert sum(got["auto"]["counts"][0]) == 16
    # a bin holds its least and not its most, but for the last
    assert got["edge"]["edges"] == [0, 10, 20, 30]
    assert got["edge"]["counts"] == [[1, 1, 2]]
    # two series share one set of bins
    assert got["two"]["counts"] == [[3, 0], [1, 1]]
    assert got["blank"]["counts"] == [[2]]
    assert got["same"]["counts"] == [[3]] and got["none"] is None
    assert got["many"] == 200                  # a width too small is capped
    assert got["small"]["edges"] == pytest.approx([0.1, 0.2, 0.3])
    assert got["small"]["counts"] == [[1, 2]]


def test_a_box_is_numpys_quartiles_and_tukeys_whiskers():
    got = _run("""
      console.log(JSON.stringify({
        a:chartBox([7,1,3,null,5,9,11,40]),
        b:chartBox([2]),c:chartBox([null]),
        q:[0,0.25,0.5,0.75,1].map(function(p){
          return chartQuantile([1,2,3,4],p);})}));
    """)
    # numpy.percentile([1,3,5,7,9,11,40], [25, 50, 75]) == 4, 7, 10
    a = got["a"]
    assert (a["q1"], a["med"], a["q3"]) == (4, 7, 10)
    # whiskers to the furthest value within 1.5 IQR (9): -5 to 19
    assert (a["lo"], a["hi"], a["out"]) == (1, 11, [40])
    assert a["n"] == 7 and a["mean"] == pytest.approx(76 / 7)
    assert got["b"]["q1"] == got["b"]["q3"] == got["b"]["med"] == 2
    assert got["c"] is None
    assert got["q"] == [1, 1.75, 2.5, 3.25, 4]


def test_a_waterfall_runs_and_its_totals_are_worked_out():
    got = _run("""
      console.log(JSON.stringify({
        a:chartWaterfall([100,45,-12,-38,null],[1,0,0,0,1]),
        mid:chartWaterfall([10,null,5,20,-3],[0,1,0,1,0]),
        tenths:chartWaterfall([0.1,0.2,null],[0,0,1])}));
    """)
    a = got["a"]
    assert [s["kind"] for s in a] == ["tot", "up", "down", "down", "tot"]
    assert [(s["a"], s["b"]) for s in a] == [
        (0, 100), (100, 145), (145, 133), (133, 95), (0, 95)]
    # a total with a number is that number, and the steps go on from it
    assert [(s["a"], s["b"]) for s in got["mid"]] == [
        (0, 10), (0, 10), (10, 15), (0, 20), (20, 17)]
    assert got["tenths"][2]["b"] == 0.3       # not 0.30000000000000004


def test_limits_bound_an_axis_and_the_other_end_is_worked_out_again():
    got = _run("""
      function lim(v,o,mn,mx,z){
        return chartLimit(chartScale(v,o),v,mn,mx,z);}
      var v=[95,98,105];
      console.log(JSON.stringify({
        none:chartLimit(chartScale(v,{zero:true}),v,null,null,true),
        from:lim(v,{zero:true},90,null,true),
        both:lim(v,{zero:true},4,20,true),
        ticks:chartTicks(lim(v,{},4,20,false)),
        wrong:lim(v,{zero:true},20,4,true),
        zero:lim(v,{zero:true},0,null,true),
        log:lim([3,120],{log:true},2,500,false),
        logticks:chartTicks(lim([3,120],{log:true},2,500,false)),
        inside:chartTicks(lim([3,4],{log:true},2,8,false)),
        logneg:lim([3,120],{log:true},-1,null,false),
        under:lim([1,2],{},null,-5,false)}));
    """)
    assert got["none"] == {"lo": 0, "hi": 150, "step": 50, "log": False}
    # 90 to 105 in fives, not 90 to 150 in twenties
    assert (got["from"]["lo"], got["from"]["hi"]) == (90, 105)
    assert (got["both"]["lo"], got["both"]["hi"]) == (4, 20)
    assert got["ticks"] == [5, 10, 15, 20]    # round numbers inside it
    # a least that is not below the most is neither
    assert got["wrong"] == got["none"]
    assert got["zero"]["lo"] == 0 and got["zero"]["hi"] >= 105
    assert (got["log"]["lo"], got["log"]["hi"]) == (2, 500)
    assert got["logticks"] == [10, 100]
    assert got["inside"] == [2, 8]            # no decade to tick at
    assert got["logneg"]["lo"] == 1           # a log axis has no -1
    assert got["under"]["hi"] == -5 and got["under"]["lo"] < -5


def test_names_under_an_axis_wrap_before_they_are_cut():
    got = _run("""
      console.log(JSON.stringify({
        wide:chartCatWords(['Opening balance','Tax'],120),
        wrap:chartCatWords(['Opening balance','Tax'],60),
        cut:chartCatWords(['Incomprehensibilities','Tax'],50),
        thin:chartCatWords('abcdefghijklmnopqrst'.split('').map(
          function(c){return 'Item '+c;}),12)}));
    """)
    assert got["wide"]["lines"][0] == ["Opening balance"]
    assert got["wrap"]["lines"][0] == ["Opening", "balance"]
    assert got["wrap"]["two"] is True
    assert got["cut"]["lines"][0][0].endswith("…")
    # too narrow to read: every third or fourth, not one over another
    assert got["thin"]["every"] >= 3
    assert [bool(x) for x in got["thin"]["lines"][:2]] == [True, False]


# ------------------------------------------------------ what is stored


def test_blanks_are_kept_where_they_mean_something():
    got = _run("""
      function p(ct){return chartParse({k:'chart',ct:ct,cats:['a','b'],
        stack:1,ylog:1,legpos:'right',ymin:'3',ymax:'',bins:7.6,hole:200,
        series:[{name:'S',ys:[1,null,'',4],tot:[1,0,0,1]}]});}
      console.log(JSON.stringify({bar:p('bar'),box:p('box'),
        wf:p('waterfall'),area:p('area'),line:p('line'),
        bad:chartParse({k:'chart',legpos:'moon',ymin:true})}));
    """)
    assert got["bar"]["series"][0]["ys"] == [1, 0, 0, 4]      # as it was
    assert got["box"]["series"][0]["ys"] == [1, None, None, 4]
    assert got["wf"]["series"][0]["tot"] == [1, 0, 0, 1]
    assert "tot" not in got["bar"]["series"][0]
    # stacking wins over a log axis wherever there is stacking
    assert not got["bar"]["ylog"] and not got["area"]["ylog"]
    assert got["line"]["ylog"] and not got["box"]["ylog"]
    assert (got["bar"]["ymin"], got["bar"]["ymax"]) == (3, None)
    assert (got["bar"]["bins"], got["bar"]["hole"]) == (8, 90)
    assert got["bar"]["legpos"] == "right"
    assert got["bad"]["legpos"] == "" and got["bad"]["ymin"] is None


def test_a_types_own_rows_go_in_and_out_of_the_grid():
    got = _run("""
      var wf={k:'chart',ct:'waterfall',cats:['Open','Up','Close'],
        series:[{name:'Change',ys:[5,2,null],tot:[1,0,1]},
                {name:'Not drawn',ys:[1,2,3]}]};
      var rows=chartRowsOf(wf);
      var back=chartFromRows(rows,'waterfall');
      /* a bar chart keeps a column called Total: it is numbers there */
      var bar=chartFromRows([['','A','Total'],['x','1','9'],['y','2','8']]);
      var numbers=chartFromRows([['','A','Total'],['x','1','9']],'waterfall');
      var box={k:'chart',ct:'box',cats:['1','2','3'],series:[
        {name:'Ctl, low',ys:[1,null,3]},{name:'Hi',ys:[4,5,null]}]};
      console.log(JSON.stringify({rows:rows,back:back,bar:bar,
        numbers:numbers,
        box:chartFromRows(chartRowsOf(box),'box'),
        onecol:chartFromRows([['Height'],['1.5'],['1.7'],['']],'hist'),
        named:chartFromRows([['Control','Dose'],['1','2'],['3','']],'box'),
        ids:chartFromRows([['','Dose'],['1','2'],['2','5']],'box')}));
    """)
    assert got["rows"][0] == ["", "Change", "Total", "Not drawn"]
    assert got["rows"][1] == ["Open", "5", "yes", "1"]
    assert got["rows"][3] == ["Close", "", "yes", "3"]
    assert got["back"]["series"][0]["ys"] == [5, 2, None]
    assert got["back"]["series"][0]["tot"] == [1, 0, 1]
    assert [s["name"] for s in got["back"]["series"]] == [
        "Change", "Not drawn"]
    assert [s["name"] for s in got["bar"]["series"]] == ["A", "Total"]
    assert [s["name"] for s in got["numbers"]["series"]] == ["A", "Total"]
    # a group with a comma in its name, and blanks, come back as they were
    assert got["box"]["series"] == [
        {"name": "Ctl, low", "ys": [1, None, 3]},
        {"name": "Hi", "ys": [4, 5, None]}]
    # a table of one column is a column of values
    assert got["onecol"]["series"] == [
        {"name": "Height", "ys": [1.5, 1.7, None]}]
    assert got["onecol"]["cats"] == ["1", "2", "3"]
    # a first column with a name and numbers is a group like the others...
    assert [s["name"] for s in got["named"]["series"]] == ["Control", "Dose"]
    # ...and with no name it counts the rows
    assert [s["name"] for s in got["ids"]["series"]] == ["Dose"]


def test_where_the_legend_stands():
    got = _run("""
      function t(ct,n){
        var a={k:'chart',ct:ct},o={start:chartLegendNow(a,n)};
        ['top','right','left','inside','bottom',''].forEach(function(p){
          chartLegendSet(a,n,p);
          o[p||'none']=[chartLegendNow(a,n),JSON.stringify(a)];});
        return o;
      }
      console.log(JSON.stringify({bar2:t('bar',2),bar1:t('bar',1),
        box:t('box',3),pie:t('pie',1),wf:t('waterfall',1),
        old:chartLegendOn({k:'chart',ct:'bar',leg:0},2)}));
    """)
    assert got["bar2"]["start"] == "bottom" and got["bar1"]["start"] == ""
    assert got["box"]["start"] == ""          # named under the boxes
    assert got["pie"]["start"] == got["wf"]["start"] == "bottom"
    for k in ("bar2", "bar1", "box", "pie", "wf"):
        for p in ("top", "right", "left", "inside", "bottom"):
            assert got[k][p][0] == p, (k, p)
        assert got[k]["none"][0] == "", k
    # saying nothing still means the bottom
    assert got["bar2"]["bottom"][1] == '{"k":"chart","ct":"bar"}'
    assert got["bar2"]["none"][1] == '{"k":"chart","ct":"bar","leg":0}'
    assert got["old"] is False


def test_a_legend_leaves_the_plot_its_room():
    got = _run("""
      function plan(pos,names){
        return chartLegendPlan(names.map(function(n){
          return {text:n,color:'#000',min:34};}),pos,
          {W:500,H:300,L:46,R:488,T:30,B:270,x0:46,titled:true});}
      var two=['Rain','Snow'],many=[];
      for(var i=0;i<12;i++) many.push('A longer name '+i);
      console.log(JSON.stringify({bottom:plan('',two),top:plan('top',two),
        right:plan('right',two),left:plan('left',two),
        inside:plan('inside',two),rows:plan('',many)}));
    """)
    b = got["bottom"]
    # one row along the bottom is exactly where it always was
    assert [(p["x"], p["y"]) for p in b["items"]] == [(46, 278), (104, 278)]
    assert b["B"] == 252 and (b["L"], b["R"], b["T"]) == (46, 488, 30)
    assert got["top"]["T"] > 30 and got["top"]["B"] == 270
    assert got["right"]["R"] < 488 and got["right"]["L"] == 46
    assert got["left"]["L"] > 46 and got["left"]["R"] == 488
    assert got["inside"]["panel"] and got["inside"]["R"] == 488
    for k in ("right", "left", "inside"):
        ys = [p["y"] for p in got[k]["items"]]
        assert ys[1] - ys[0] >= 11, k         # one under the other
    # a row too long for the chart goes on to the next, not off its edge
    assert got["rows"]["B"] < 252
    assert all(p["x"] + 14 + len(p["text"]) * 5 < 500
               for p in got["rows"]["items"])


def test_only_a_type_with_series_is_revealed_by_series():
    got = _run("""
      var a={k:'chart',cats:['a'],series:[{name:'S',ys:[1]},
        {name:'T',ys:[2]},{name:'U',ys:[3],hide:1}]};
      var o={};
      CHART_GALLERY.forEach(function(k){
        a.ct=k[1];o[k[1]]=[chartSeriesCount(a),chartSeriesNames(a).length];});
      console.log(JSON.stringify(o));
    """)
    for ct in ("pie", "doughnut", "waterfall"):
        assert got[ct] == [0, 0], ct
    for ct in ("bar", "hbar", "line", "area", "scatter", "hist", "box"):
        assert got[ct] == [2, 2], ct


def test_the_file_keeps_every_key_and_the_validator_reads_them():
    a = {"k": "chart", "x": 1, "y": 2, "w": 30, "h": 30, "ct": "waterfall",
         "cats": ["a", "b"], "legpos": "inside", "ymin": -4, "ymax": 9.5,
         "y2min": 0, "xmax": 3, "xlog": 1, "bins": 7, "binw": 0.5,
         "hole": 40, "rev": 1, "mean": 1, "wfc": {"up": "#123456"},
         "series": [{"name": "S", "ys": [1, None], "tot": [0, 1]}]}
    decks = as_presentations([{"name": "d", "slides": [
        {"layout": "blank", "annots": [a]}]}])
    assert decks[0]["slides"][0]["annots"][0] == a
    assert not [p for p in validate_deck(decks) if p.level == "error"]
    bad = dict(a, ct="radar", legpos="moon", ymin="low", y2min=5, y2max=1)
    said = [(p.path.rsplit(".", 1)[-1], p.level) for p in validate_deck(
        [{"name": "d", "slides": [{"layout": "blank", "annots": [bad]}]}])]
    assert ("ct", "warn") in said and ("legpos", "warn") in said
    assert ("ymin", "error") in said and ("y2min", "warn") in said


def test_the_format_document_and_the_help_say_so():
    doc = (ROOT / "DECK-FORMAT.md").read_text(encoding="utf-8")
    row = next(ln for ln in doc.splitlines() if ln.startswith("| `chart` |"))
    for k in ("hbar", "area", "doughnut", "hist", "box", "waterfall",
              "legpos", "ymin", "binw", "hole", "rev", "wfc", "tot"):
        assert f"`{k}`" in row or f"`{k}` " in row, k
    help_ = assets.help_html()
    for words in ("Histogram", "box plot", "Waterfall", "doughnut",
                  "Chart type"):
        assert words.lower() in help_.lower(), words


def test_a_thumbnail_draws_the_chart():
    """A slide of one chart was an empty page in the strip, the sorter and
    a project's pictures, and was called "empty slide"."""
    out = assets.deck_js()
    assert ("        var bc=miniBox(d,a,'is-chart');\n"
            "        bc.appendChild(chartSvg(chsStart(a),s));") in out
    assert "if(ch) return String(ch.title||'').trim()||chartKindName(ch);" \
        in out


# ------------------------------------------------------------- .pptx out


def _item(ct: str, cats: list, series: list, **k) -> dict:
    d = {"t": "chart", "x": 5, "y": 5, "w": 80, "h": 60, "ct": ct,
         "cats": cats, "numeric": False, "title": "", "leg": True,
         "ink": "#ffffff", "labels": False, "series": series,
         "pal": ["#4fb3d9", "#f0a848", "#8fd18a", "#e07a9a"],
         "rule": "#334455"}
    d.update(k)
    return d


C3 = ["North", "South", "West"]
S2 = [{"name": "Rain", "ys": [1, 2, 3], "color": "#4fb3d9",
       "err": [0.1, 0.2, 0.3]},
      {"name": "Snow", "ys": [2, -1, 2], "color": "#f0a848"}]
VALUES = [12, 15, 18, 19, 21, 22, 22, 23, 24, 25, 26, 31, 41]
ITEMS = {
    "hbar": _item("hbar", C3, S2, xlab="Region", ylab="mm", ymin=0, ymax=40,
                  legpos="right"),
    "hbar_up": _item("hbar", C3, S2, stack="std", rev=True),
    "area": _item("area", C3, [dict(S2[1], ys=[1, 2, 3])], legpos="top"),
    "area_p": _item("area", C3, S2, stack="pct", legpos="inside"),
    "dough": _item("doughnut", C3, [S2[0], dict(S2[1], ys=[2, 1, 2])],
                   hole=45, labels=True, legpos="left"),
    "scatter": _item("scatter", ["1", "10", "100"],
                     [dict(S2[0], err=None)], numeric=True, xlog=True,
                     xmin=1, xmax=200, ymin=-5, ymax=5),
    "hist": _item("hist", [str(i + 1) for i in range(13)],
                  [{"name": "Marks", "ys": VALUES, "color": "#4fb3d9"}],
                  leg=False, title="Marks", more={
                      "binw": 10, "binunder": 20,
                      "edges": [10, 20, 30, 40, 50],
                      "counts": [[4, 7, 1, 1]]}),
    "box": _item("box", ["1", "2", "3"], [
        {"name": "Control", "ys": [4, 5, None], "color": "#4fb3d9"},
        {"name": "Dose", "ys": [6, 7, 30], "color": "#f0a848"}],
        mean=True, ylab="mmol", more={"boxes": [
            {"q1": 4.25, "med": 4.5, "q3": 4.75, "lo": 4, "hi": 5,
             "out": [], "mean": 4.5, "n": 2},
            {"q1": 6.5, "med": 7, "q3": 18.5, "lo": 6, "hi": 7,
             "out": [30], "mean": 14.3, "n": 3}]}),
    "wf": _item("waterfall", ["Open", "Sales", "Costs", "Close"], [
        {"name": "Change", "ys": [100, 45, -38, None],
         "tot": [1, 0, 0, 1], "color": "#4fb3d9"}], labels=True,
        more={"wfc": ["#111111", "#222222", "#333333"]}, ymax=200),
    "hist2": _item("hist", ["1", "2"], [
        {"name": "A", "ys": [1, 2], "color": "#4fb3d9"},
        {"name": "B", "ys": [2, 3], "color": "#f0a848"}], more={
            "binw": 1, "edges": [1, 2, 3], "counts": [[1, 1], [0, 2]]}),
}


@pytest.fixture(scope="module")
def written():
    from helpers_js import build_pptx, js_engine
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    spec = {"title": "x", "widthMm": 339, "heightMm": 191, "bg": "#0b141d",
            "slides": [{"bg": "#0b141d", "trans": "", "notes": "",
                        "items": [it]} for it in ITEMS.values()]}
    data, report = build_pptx(json.loads(json.dumps(spec)))
    assert report["skipped"] == 0
    return data, zipfile.ZipFile(io.BytesIO(data))


def _chart(z, name: str) -> str:
    """The <c:chart> a slide's frame points at."""
    i = list(ITEMS).index(name) + 1
    rels = z.read(f"ppt/slides/_rels/slide{i}.xml.rels").decode("utf-8")
    part = re.search(r"charts/(chart\d+)\.xml", rels)
    return z.read(f"ppt/charts/{part[1]}.xml").decode("utf-8")


def _ex(z, name: str) -> tuple[str, str]:
    i = list(ITEMS).index(name) + 1
    rels = z.read(f"ppt/slides/_rels/slide{i}.xml.rels").decode("utf-8")
    part = re.search(r"charts/(chartEx\d+)\.xml", rels)
    return (z.read(f"ppt/charts/{part[1]}.xml").decode("utf-8"), part[1])


def test_bars_across_the_page_are_powerpoints(written):
    xml = _chart(written[1], "hbar")
    assert '<c:barDir val="bar"/>' in xml
    # read from the top, and the values still along the bottom
    cat, val = xml.split("<c:catAx>")[1].split("<c:valAx>")
    assert '<c:orientation val="maxMin"/>' in cat and 'axPos val="l"' in cat
    assert '<c:orientation val="minMax"/>' in val and 'axPos val="b"' in val
    assert '<c:crosses val="max"/>' in val
    assert "<a:t>Region</a:t>" in cat and "<a:t>mm</a:t>" in val
    # limits, in the schema's order
    assert ('<c:orientation val="minMax"/><c:max val="40"/><c:min val="0"/>'
            in val)
    assert '<c:legendPos val="r"/>' in xml
    # an error bar that says it is "y" draws up the page, and PowerPoint
    # adds a category for each: along the bar it says nothing
    err = xml.split("<c:errBars>")[1]
    assert err.startswith('<c:errBarType val="both"/>')
    up = _chart(written[1], "hbar_up")
    assert '<c:grouping val="stacked"/>' in up and 'val="maxMin"' not in up
    assert '<c:crosses val="max"/>' not in up


def test_areas_and_rings_are_powerpoints(written):
    z = written[1]
    a = _chart(z, "area")
    assert "<c:areaChart>" in a and '<c:grouping val="standard"/>' in a
    assert '<a:alpha val="40000"/>' in a        # the ones behind show
    assert '<c:crossBetween val="midCat"/>' in a  # from the axis, as drawn
    assert '<c:legendPos val="t"/>' in a
    p = _chart(z, "area_p")
    assert '<c:grouping val="percentStacked"/>' in p
    assert '<c:legendPos val="tr"/><c:overlay val="1"/>' in p
    d = _chart(z, "dough")
    assert d.count("<c:ser>") == 2 and '<c:holeSize val="45"/>' in d
    assert d.count("<c:dPt>") == 6              # the slide's slice colours
    assert "<c:catAx>" not in d and '<c:showPercent val="1"/>' in d
    s = _chart(z, "scatter")
    assert ('<c:logBase val="10"/><c:orientation val="minMax"/>'
            '<c:max val="200"/><c:min val="1"/>') in s
    # points, not points joined up
    assert '<c:spPr><a:ln w="19050"><a:noFill/></a:ln></c:spPr>' in s


def test_text_is_the_slides_size_and_ink_and_bars_keep_their_colour(written):
    """Found in PowerPoint: with no size every word was 10 pt, a title was
    black on a dark slide, a bar below zero was white, and an axis with no
    tick marks said had a cross at each."""
    xml = _chart(written[1], "hbar")
    # 60% of a 191 mm page is 324.9 pt, drawn 244 units tall: labels are 9
    # of them, titles 10
    assert '<a:defRPr sz="1200">' in xml
    title = xml.split("<a:t>Region</a:t>")[0].rsplit("<a:rPr", 1)[1]
    assert 'sz="1300"' in title and "FFFFFF" in title
    assert xml.count('<c:invertIfNegative val="0"/>') == 2
    assert xml.count('<c:majorTickMark val="none"/>') == 2
    assert '<c:tickLblPos val="low"/>' in xml
    assert "<c:majorGridlines>" in xml


@pytest.mark.parametrize("name,layout", [
    ("hist", "clusteredColumn"), ("box", "boxWhisker"), ("wf", "waterfall")])
def test_powerpoint_2016s_own_charts(written, name, layout):
    _, z = written
    xml, part = _ex(z, name)
    assert f'layoutId="{layout}"' in xml
    n = part[-1]
    names = set(z.namelist())
    # its colours and its style: PowerPoint opens no file without the style
    assert {f"ppt/charts/chartExColors{n}.xml",
            f"ppt/charts/chartExStyle{n}.xml",
            f"ppt/embeddings/Junoview_ChartEx_Data{n}.xlsx"} <= names
    rels = z.read(f"ppt/charts/_rels/{part}.xml.rels").decode("utf-8")
    for kind in ("chartColorStyle", "chartStyle", "package"):
        assert f"/{kind}\"" in rels, kind
    ct = z.read("[Content_Types].xml").decode("utf-8")
    for kind in ("chartex", "chartcolorstyle", "chartstyle"):
        assert f"application/vnd.ms-office.{kind}+xml" in ct
    # in an AlternateContent, with an ordinary chart to fall back on
    i = list(ITEMS).index(name) + 1
    slide = z.read(f"ppt/slides/slide{i}.xml").decode("utf-8")
    choice, fall = slide.split("<mc:Choice")[1].split("<mc:Fallback>")
    assert 'Requires="cx1"' in choice and "chartex" in choice
    assert "<c:chart " in fall.split("</mc:Fallback>")[0]
    assert choice.count('<p:cNvPr id="2"') == fall.count(
        '<p:cNvPr id="2"') == 1
    # its words take their colour from the end-of-paragraph properties
    assert re.search(r'<a:endParaRPr lang="en-US" sz="\d+">'
                     r'<a:solidFill><a:srgbClr val="FFFFFF">', xml)


def test_the_newer_charts_carry_the_values_and_the_sheet_agrees(written):
    _, z = written
    hist, part = _ex(z, "hist")
    assert ('<cx:binning intervalClosed="l" underflow="20">'
            '<cx:binSize val="10"/></cx:binning>') in hist
    assert hist.count("<cx:pt ") == 13
    assert "<cx:f>Sheet1!$B$2:$B$14</cx:f>" in hist
    rows = sheet_rows(z.read(
        f"ppt/embeddings/Junoview_ChartEx_Data{part[-1]}.xlsx"))
    assert rows[0] == ["", "Marks"]
    assert [r[1] for r in rows[1:]] == [str(v) for v in VALUES]
    box, part = _ex(z, "box")
    assert 'quartileMethod="inclusive"' in box and 'meanMarker="1"' in box
    assert box.count("<cx:series ") == 2
    # a blank cell is a point left out, and a blank in the sheet
    assert '<cx:lvl ptCount="3" formatCode="General"><cx:pt idx="0">4' in box
    assert box.count("<cx:pt ") == 5
    rows = sheet_rows(z.read(
        f"ppt/embeddings/Junoview_ChartEx_Data{part[-1]}.xlsx"))
    assert rows[0] == ["", "Control", "Dose"] and rows[3][1:] == ["", "30"]
    wf, part = _ex(z, "wf")
    assert '<cx:subtotals><cx:idx val="0"/><cx:idx val="3"/>' in wf
    assert '<cx:pt idx="3">107</cx:pt>' in wf     # the total, worked out
    assert '<cx:valScaling max="200"/>' in wf
    cols = z.read(f"ppt/charts/chartExColors{part[-1]}.xml").decode("utf-8")
    assert re.findall(r'srgbClr val="(\w+)"', cols)[:3] == [
        "111111", "222222", "333333"]


def test_what_a_reader_without_them_is_given(written):
    _, z = written
    hist = _chart(z, "hist")
    assert '<c:gapWidth val="0"/>' in hist and "10 to 20" in hist
    wf = _chart(z, "wf")
    # an invisible base, which the legend does not list
    assert "<a:noFill/>" in wf and '<c:legendEntry><c:idx val="0"/>' in wf
    assert '<c:grouping val="stacked"/>' in wf
    base = wf.split("<c:ser>")[1]
    assert re.findall(r"<c:v>([-\d.]+)</c:v>",
                      base.split("<c:val>")[1]) == ["0", "100", "107", "0"]
    box = _chart(z, "box")
    assert "<c:upDownBars>" in box and '<c:dispBlanksAs val="gap"/>' in box
    # an outlier the first group has not got is no point at all
    out = box.split("Outlier 1")[1].split("<c:val>")[1].split("</c:val>")[0]
    assert re.findall(r'idx="(\d+)"', out) == ["1"]
    # two histograms in one chart: PowerPoint bins the second from its own
    # least value, so these leave as columns that touch, which are right
    i = list(ITEMS).index("hist2") + 1
    slide = z.read(f"ppt/slides/slide{i}.xml").decode("utf-8")
    assert "chartex" not in slide
    assert '<c:gapWidth val="0"/>' in _chart(z, "hist2")


def test_the_same_deck_still_exports_byte_identically(written):
    from helpers_js import build_pptx
    spec = {"title": "x", "widthMm": 339, "heightMm": 191, "bg": "#0b141d",
            "slides": [{"bg": "#0b141d", "trans": "", "notes": "",
                        "items": [it]} for it in ITEMS.values()]}
    again, _ = build_pptx(json.loads(json.dumps(spec)))
    assert again == written[0]


# -------------------------------------------------------------- .pptx in


def _back(data: bytes) -> list[dict]:
    got = read_pptx(data, "x.pptx")
    assert got["lost"] == []
    return [next(it for it in s["items"] if it["t"] == "chart")
            for s in got["spec"]["slides"]]


def test_each_type_comes_back_as_itself(written):
    got = dict(zip(ITEMS, _back(written[0]), strict=True))
    for name, it in got.items():
        want = "bar" if name == "hist2" else ITEMS[name]["ct"]
        assert it["ct"] == want, name
    h = got["hbar"]
    assert (h["xlab"], h["ylab"], h["legpos"]) == ("Region", "mm", "right")
    assert (h["ymin"], h["ymax"]) == (0, 40) and "rev" not in h
    assert h["series"][0]["err"] == pytest.approx([0.1, 0.2, 0.3])
    assert all("axis" not in s for s in h["series"])
    assert got["hbar_up"]["rev"] is True and got["hbar_up"]["stack"] == "std"
    assert got["area"]["legpos"] == "top" and got["area"]["stack"] == ""
    assert got["area_p"]["stack"] == "pct"
    assert got["area_p"]["legpos"] == "inside"
    assert got["dough"]["hole"] == 45 and len(got["dough"]["series"]) == 2
    s = got["scatter"]
    assert s["xlog"] and (s["xmin"], s["xmax"]) == (1, 200)
    assert s["series"][0]["color"] == "#4fb3d9"   # off its points
    hist = got["hist"]
    assert hist["binw"] == 10 and hist["title"] == "Marks"
    assert hist["series"][0]["ys"] == [float(v) for v in VALUES]
    box = got["box"]
    assert [s["name"] for s in box["series"]] == ["Control", "Dose"]
    assert box["series"][0]["ys"] == [4, 5, None]
    assert box["mean"] is True and box["leg"] is False
    wf = got["wf"]
    assert wf["series"][0]["tot"] == [1, 0, 0, 1]
    # a total that is only the running total goes on following its steps
    assert wf["series"][0]["ys"] == [100, 45, -38, None]
    assert wf["wfc"] == {"tot": "#333333", "up": "#111111",
                         "down": "#222222"}
    assert wf["ymax"] == 200 and wf["labels"] is True


def test_the_deck_takes_what_the_reader_found():
    got = _run("var VALUES=" + json.dumps(VALUES) + ";" + """
      var a={k:'chart',ct:'hist',series:[{name:'M',ys:VALUES}]},b;
      b=JSON.parse(JSON.stringify(a));
      chartFromPptx(a,{binw:chartBins([a.series[0].ys],{}).w,leg:false});
      chartFromPptx(b,{binw:7,ymin:2,leg:true,legpos:'right'});
      var w={k:'chart',ct:'waterfall',series:[{name:'S',ys:[1]}]};
      chartFromPptx(w,{wfc:{up:'#4FB3D9',down:'#000000'},leg:true,
        legpos:'bottom'});
      console.log(JSON.stringify({a:a,b:b,w:w}));
    """)
    assert "binw" not in got["a"]              # its own choice: still automatic
    assert got["b"]["binw"] == 7 and got["b"]["ymin"] == 2
    assert got["b"]["legpos"] == "right"
    # a colour that is the palette's goes on being the palette's
    assert got["w"]["wfc"] == {"down": "#000000"} and "legpos" not in got["w"]


#: what PowerPoint 16 wrote for Insert > Chart, shortened
_PP = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
       '<cx:chartSpace xmlns:a="http://schemas.openxmlformats.org/drawingml/'
       '2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/'
       '2006/relationships" xmlns:cx="http://schemas.microsoft.com/office/'
       'drawing/2014/chartex"><cx:chartData>{data}</cx:chartData><cx:chart>'
       '<cx:title pos="t" align="ctr" overlay="0" /><cx:plotArea>'
       '<cx:plotAreaRegion>{series}</cx:plotAreaRegion><cx:axis id="0">'
       '<cx:catScaling gapWidth="0" /><cx:tickLabels /></cx:axis>'
       '<cx:axis id="1"><cx:valScaling max="60" min="auto" />'
       '<cx:majorGridlines /><cx:tickLabels /></cx:axis></cx:plotArea>'
       '<cx:legend pos="t" align="ctr" overlay="0" />'
       '</cx:chart></cx:chartSpace>')


def _pp_dim(kind: str, vals: list) -> str:
    tag, typ = ("strDim", "cat") if kind == "cat" else ("numDim", "val")
    return (f'<cx:{tag} type="{typ}"><cx:lvl ptCount="{len(vals)}">'
            + "".join(f'<cx:pt idx="{i}">{v}</cx:pt>'
                      for i, v in enumerate(vals) if v is not None)
            + f"</cx:lvl></cx:{tag}>")


def _pp_data(i: int, ys: list, cats: list | None = None) -> str:
    return (f'<cx:data id="{i}">' + (_pp_dim("cat", cats) if cats else "")
            + _pp_dim("val", ys) + "</cx:data>")


def _with(written, name: str, data: str, series: str) -> dict:
    """The deck, with one chartex swapped for PowerPoint's own."""
    raw, z = written
    _, part = _ex(z, name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for info in z.infolist():
            body = z.read(info.filename)
            if info.filename == f"ppt/charts/{part}.xml":
                body = _PP.format(data=data, series=series).encode("utf-8")
            out.writestr(info.filename, body)
    return dict(zip(ITEMS, _back(buf.getvalue()), strict=True))[name]


def test_a_histogram_powerpoint_made(written):
    it = _with(written, "hist", _pp_data(0, [1, 3, 3, None, 24]),
               '<cx:series layoutId="clusteredColumn"><cx:tx><cx:txData>'
               '<cx:f>Sheet1!$A$1</cx:f><cx:v>Series1</cx:v></cx:txData>'
               '</cx:tx><cx:dataId val="0" /><cx:layoutPr><cx:binning '
               'intervalClosed="r" /></cx:layoutPr></cx:series>')
    assert it["ct"] == "hist" and it["series"] == [
        {"name": "Series1", "ys": [1, 3, 3, None, 24]}]
    assert "binw" not in it and "bins" not in it     # automatic
    assert it["ymax"] == 60 and "ymin" not in it
    assert it["legpos"] == "top"


def test_a_box_plot_powerpoint_made_with_categories_and_series(written):
    cats = ["Cat 1", "Cat 1", "Cat 2", "Cat 2"]
    lay = ('<cx:dataId val="{i}" /><cx:layoutPr><cx:visibility meanLine="0" '
           'meanMarker="1" nonoutliers="0" outliers="1" /><cx:statistics '
           'quartileMethod="exclusive" /></cx:layoutPr></cx:series>')
    ser = '<cx:series layoutId="boxWhisker">' + lay
    two = _with(written, "box", _pp_data(0, [1, 2, 3, 4], cats)
                + _pp_data(1, [5, 6, 7, 8], cats),
                ser.format(i=0) + ser.format(i=1))
    assert [(s["name"], s["ys"]) for s in two["series"]] == [
        ("Cat 1 Series 1", [1, 2]), ("Cat 1 Series 2", [5, 6]),
        ("Cat 2 Series 1", [3, 4]), ("Cat 2 Series 2", [7, 8])]
    assert two["mean"] is True
    # one series beside a column of group names: a box a name
    one = _with(written, "box", _pp_data(0, [1, 2, 3, 4], cats),
                ser.format(i=0))
    assert [s["name"] for s in one["series"]] == ["Cat 1", "Cat 2"]


def test_a_waterfall_powerpoint_made(written):
    it = _with(written, "wf", _pp_data(
        0, [100, 20, 50, -40, 130, -60],
        ["a", "b", "c", "d", "e", "f"]),
        '<cx:series layoutId="waterfall"><cx:dataLabels pos="outEnd">'
        '<cx:visibility seriesName="0" categoryName="0" value="1" />'
        '</cx:dataLabels><cx:dataId val="0" /><cx:layoutPr><cx:subtotals>'
        '<cx:idx val="0" /><cx:idx val="4" /></cx:subtotals></cx:layoutPr>'
        '</cx:series>')
    assert it["cats"] == ["a", "b", "c", "d", "e", "f"]
    assert it["series"][0]["ys"] == [100, 20, 50, -40, None, -60]
    assert it["series"][0]["tot"] == [1, 0, 0, 0, 1, 0]
    assert it["labels"] is True and "wfc" not in it


def test_a_newer_chart_it_cannot_read_is_its_fallback(written):
    it = _with(written, "wf", _pp_data(0, [3, 2, 1], ["a", "b", "c"]),
               '<cx:series layoutId="funnel"><cx:dataId val="0" />'
               '</cx:series>')
    assert it["ct"] == "bar" and it["stack"] == "std"   # the ordinary chart


def test_a_newer_chart_with_only_its_sheet_is_read_from_it(written):
    """The caches stripped, as some tools do: the ranges its formulas name
    are read from the workbook beside it."""
    raw, z = written
    xml, part = _ex(z, "box")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for info in z.infolist():
            body = z.read(info.filename)
            if info.filename == f"ppt/charts/{part}.xml":
                body = re.sub(rb"<cx:pt idx=\"\d+\">[^<]*</cx:pt>", b"", body)
                body = re.sub(rb"ptCount=\"\d+\"", b'ptCount="0"', body)
            out.writestr(info.filename, body)
    it = dict(zip(ITEMS, _back(buf.getvalue()), strict=True))["box"]
    assert [(s["name"], s["ys"]) for s in it["series"]] == [
        ("Control", [4, 5, None]), ("Dose", [6, 7, 30])]


def test_word_charts_are_the_same_types():
    """57j3 reads a .docx's charts: areas, rings and bars across the page
    arrived as lines, pies and upright bars."""
    js = assets.load("js/deck/57j3-logbook-charts.js")
    assert "areaChart:'area'" in js and "doughnutChart:'doughnut'" in js
    assert "k='hbar';" in js
