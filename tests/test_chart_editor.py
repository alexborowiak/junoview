"""The advanced chart editor.

It covers stacked charts, secondary axes, log axes, error bars, confidence
bands, labels, trend lines and per-series editing.

The arithmetic behind the picture (the scales, the ticks, the fit, the
stacks) is pure and run here. The helper-column convention that brings error
bars and bands in through the numbers is run too, both ways. The export
contract is driven: a chart with every switch goes out through
JunoPptx.build as real chart XML and comes back through the .pptx reader with
the switches on.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.pptx_read import read_pptx

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "junoview"

_STUBS = """
var CHART_PALETTE=['#4fb3d9','#f0a848','#8fd18a','#e07a9a','#b39ddb','#f2d16b'];
// A deck with no theme -- the built-in palette is the deck's
function chartPalette(){return CHART_PALETTE;}
function tokVal(v){return v;}
"""
_FNS = ("chartStep", "chartScale", "chartTicks", "chartTidy", "chartPos",
        "chartLinFit", "chartTrendEnds", "chartPasteAt", "chartRaw", "clipRows",
        "chartStackTops", "chartFmt", "seriesOwn", "seriesColor",
        "chartParse",
        "chartShownSeries", "chartCellNum", "chartFromRows", "chartCsvLine",
        "chartCsvRows", "chartCsvOf", "chartRowsOf")


def _run(script: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    pre = _STUBS + "\n".join(lift_fn(src, f) for f in _FNS) + "\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith("{")][-1])


# ---------------------------------------------------------- the arithmetic


def test_the_scale_comes_from_the_data_and_zero_only_for_bars():
    got = _run("""
      console.log(JSON.stringify({
        line:chartScale([95,98,105],{}),
        bar:chartScale([95,98,105],{zero:true}),
        neg:chartScale([-3,-8],{zero:true}),
        flat:chartScale([4,4],{}),
        empty:chartScale([],{}),
        log:chartScale([3,120,0,-5],{log:true}),
        logTicks:chartTicks(chartScale([3,120],{log:true})),
        ticks:chartTicks(chartScale([0,7],{zero:true})),
        pos:[chartPos({lo:0,hi:10,log:false},2.5),
             chartPos({lo:1,hi:100,log:true},10),
             chartPos({lo:1,hi:100,log:true},0)]}));
    """)
    # a span of 10 steps by 5 (chartStep), and the ends snap to it
    assert got["line"] == {"lo": 95, "hi": 105, "step": 5, "log": False}
    # zero forced for bars: a 0..105 span steps by 50 and tops out at 150
    assert got["bar"] == {"lo": 0, "hi": 150, "step": 50, "log": False}
    # all-negative bars: zero at the top, the floor snapped to the step
    assert got["neg"]["lo"] == -10 and got["neg"]["hi"] == 0
    assert got["flat"]["lo"] < 4 < got["flat"]["hi"]
    assert got["empty"] == {"lo": 0, "hi": 1, "step": 0.5, "log": False}
    # log: whole decades around the positive values, the rest ignored
    assert got["log"]["log"] is True
    assert (got["log"]["lo"], got["log"]["hi"]) == (1, 1000)
    assert got["logTicks"] == [1, 10, 100, 1000]
    assert got["ticks"] == [0, 2, 4, 6, 8]
    assert got["pos"][0] == 0.25 and got["pos"][1] == 0.5
    assert got["pos"][2] is None      # NaN: a log axis cannot place 0


def test_the_trend_line_is_least_squares():
    got = _run("""
      console.log(JSON.stringify({
        exact:chartLinFit([0,1,2,3],[1,3,5,7]),
        noisy:chartLinFit([1,2,3,4,5],[2,4,5,4,5]),
        one:chartLinFit([1],[2]),
        flatx:chartLinFit([2,2,2],[1,2,3])}));
    """)
    assert got["exact"]["m"] == pytest.approx(2) and got["exact"]["b"] == 1
    assert got["noisy"]["m"] == pytest.approx(0.6)
    assert got["noisy"]["b"] == pytest.approx(2.2)
    assert got["one"] is None and got["flatx"] is None


def test_stacks_pile_positives_up_and_negatives_down():
    got = _run("""
      var S=[{ys:[3,-1,2]},{ys:[2,-2,0]},{ys:[1,4,5]}];
      console.log(JSON.stringify({
        std:chartStackTops(S,3,false),pct:chartStackTops(S,3,true)}));
    """)
    std = got["std"]
    assert [s["y1"] for s in std[0]] == [3, -1, 2]
    assert [[s["y0"], s["y1"]] for s in std[1]] == [[3, 5], [-1, -3], [2, 2]]
    assert [[s["y0"], s["y1"]] for s in std[2]] == [[5, 6], [0, 4], [2, 7]]
    pct = got["pct"]
    assert pct[2][0]["y1"] == pytest.approx(100)          # 3+2+1 -> 100%
    assert pct[0][1]["v"] == pytest.approx(-100 / 7)      # of |−1|+|−2|+4


# ------------------------------------------------ the numbers door, both ways


def test_helper_columns_become_error_bars_and_bands():
    got = _run("""
      var rows=[['','Temp','Temp ±','Rain','Rain lo','Rain hi','Wind lo'],
                ['Jan','10','1','5','4','6','9'],
                ['Feb','12','2','7','6','8','8']];
      var d=chartFromRows(rows);
      console.log(JSON.stringify(d));
    """)
    names = [s["name"] for s in got["series"]]
    # "Wind lo" names no series, so it stays a series of its own
    assert names == ["Temp", "Rain", "Wind lo"]
    assert got["series"][0]["err"] == [1, 2]
    assert got["series"][1]["band"] == {"lo": [4, 6], "hi": [6, 8]}
    assert "err" not in got["series"][1] and "band" not in got["series"][0]
    # no colour is stamped: a series with none takes the deck's chart palette
    # when it is drawn, so a later theme still reaches it (chartParse deals it,
    # in order, below)
    assert all("color" not in s for s in got["series"])


def test_numbers_are_read_as_a_spreadsheet_copies_them():
    got = _run("""
      console.log(JSON.stringify({n:['1,234','\xa340','12%','(5)','\u22123.5',
        '1e3','7 kg','1 234','abc','1,2','',null,'(5'].map(chartCellNum)}));
    """)
    assert got["n"] == [1234, 40, 12, -5, -3.5, 1000, 7, 1234,
                        None, None, None, None, None]


def test_a_row_of_years_names_the_series_and_a_blank_is_a_gap_in_a_line():
    got = _run("""
      function d(rows,ct){return chartFromRows(rows,ct);}
      var line=d([['','2020','2021'],['A','1',''],['B','3','4']],'line');
      console.log(JSON.stringify({line:line,
        table:d([['Region','2020','2021'],['N','5','6']]),
        none:d([['A','3','2'],['B','5','']]),
        drawn:chartParse({k:'chart',ct:'line',cats:line.cats,
          series:line.series}).series[1].ys,
        fit:chartLinFit([0,1,2,3],[1,null,3,4])}));
    """)
    assert [s["name"] for s in got["line"]["series"]] == ["2020", "2021"]
    assert got["line"]["series"][1]["ys"] == got["drawn"] == [None, 4]
    assert [s["name"] for s in got["table"]["series"]] == ["2020", "2021"]
    # no names at all, and in a bar a blank is 0
    assert got["none"]["cats"] == ["A", "B"]
    assert got["none"]["series"][1]["ys"] == [2, 0]
    assert got["fit"]["m"] == pytest.approx(1)


def test_the_csv_round_trips_the_helpers():
    got = _run("""
      var a={k:'chart',cats:['Jan','Feb'],series:[
        {name:'Temp',ys:[10,12],err:[1,2]},
        {name:'Rain',ys:[5,7],band:{lo:[4,6],hi:[6,8]}}]};
      var csv=chartCsvOf(a);
      var back=chartFromRows(chartRowsOf(a));
      console.log(JSON.stringify({csv:csv,back:back}));
    """)
    assert got["csv"].split("\n")[0] == ", Temp, Temp ±, Rain, Rain lo, Rain hi"
    assert got["back"]["series"][0]["err"] == [1, 2]
    assert got["back"]["series"][1]["band"] == {"lo": [4, 6], "hi": [6, 8]}


def test_a_helper_column_finds_a_name_with_a_line_break():
    """The name must not end at its line break or lose the space at its end,
    or it is no series' error bar: the bars would go from the chart with the
    first number typed and become a series of their own."""
    names = ["Sea level\n(mm)", "a\nb\nc", " spaced ", "end\n", "constructor",
             "plain"]
    a = {"k": "chart", "cats": ["1", "2"], "series": [
        {"name": n, "ys": [i, i + 1], "err": [0.1 + i, 0.2],
         "band": {"lo": [i, 0], "hi": [i + 2, 3]}}
        for i, n in enumerate(names)]}
    got = _run("var a=" + json.dumps(a) + """;
      console.log(JSON.stringify({back:chartFromRows(chartRowsOf(a)),
        half:chartFromRows([['','A\\nB','A\\nB lo','constructor hi',
          'C\\nD \\u00b1'],['x','1','2','3','4']])}));
    """)
    back = got["back"]["series"]
    assert [s["name"] for s in back] == names
    for was, now in zip(a["series"], back, strict=True):
        assert now["err"] == was["err"] and now["band"] == was["band"]
    # what names no series, or is half a band, is a series still
    assert [s["name"] for s in got["half"]["series"]] \
        == ["A\nB", "A\nB lo", "constructor hi", "C\nD \xb1"]


def test_the_csv_quotes_what_needs_quoting():
    """The grid and its Text view join and split on commas with quoting, so a
    series called Rain, mm is one column, not two."""
    names = ["Rain, mm", 'a "quoted" name', "two\nlines", " space ", '"',
             "plain", '5" pipe', "a,b,\"c\"\nd"]
    cats = ["Jan, 2020", "Feb", '"Mar"']
    a = {"k": "chart", "cats": cats, "series": [
        {"name": n, "ys": [1, 2, 3]} for n in names]}
    a["series"][0]["err"] = [0.1, 0.2, 0.3]
    got = _run("var a=" + json.dumps(a) + """;
      var rows=chartRowsOf(a);
      console.log(JSON.stringify({csv:chartCsvOf(a),rows:rows,
        again:chartCsvRows(rows.map(chartCsvLine).join('\\r\\n')),
        back:chartFromRows(rows)}));
    """)
    assert got["csv"].split("\n")[0].startswith(
        ', "Rain, mm", "Rain, mm \xb1", "a ""quoted"" name", "two')
    assert got["rows"][0] == ["", names[0], names[0] + " \xb1"] + names[1:]
    assert [r[0] for r in got["rows"][1:]] == cats
    assert got["again"] == got["rows"]
    assert got["back"]["cats"] == cats
    assert [s["name"] for s in got["back"]["series"]] == names
    assert got["back"]["series"][0]["err"] == [0.1, 0.2, 0.3]


def test_typed_text_is_read_as_it_is_typed():
    """The Text view, read at every key: commas and spaces as before, a
    quote inside a value or not closed yet only a character."""
    typed = ['a, b ,c', 'a,\n1, 2', 'x, "Rain, m', 'x, "Rain, mm", y',
             'x,5" pipe,"a" b', 'x,"a ""b""" ,\t"c"', '', 'one,', '\n\n']
    got = _run('console.log(JSON.stringify({r:' + json.dumps(typed)
               + '.map(chartCsvRows)}));')
    assert got["r"] == [
        [["a", "b", "c"]], [["a", ""], ["1", "2"]],
        [["x", '"Rain', "m"]], [["x", "Rain, mm", "y"]],
        [["x", '5" pipe', '"a" b']], [["x", 'a "b"', "c"]],
        [[""]], [["one", ""]], [[""], [""], [""]]]
    js = assets.load("js/deck/47-charts.js")
    assert "ta.value=rows.map(chartCsvLine).join('\\n');" in js
    assert "rows=chartCsvRows(ta.value);" in js


def test_parse_normalises_the_switches():
    got = _run("""
      var a={k:'chart',ct:'bar',stack:1,ylog:'1',labels:true,xlab:'Month',
        cats:['a','b'],series:[
          {name:'A',ys:[1,2],axis:'y2',trend:'linear',ct:'line',hide:1,
           err:[0.5,null]},
          {name:'B',ys:[3,4],axis:'nonsense',trend:0}]};
      var d=chartParse(a);
      console.log(JSON.stringify({d:d,pct:chartParse({stack:'pct'}).stack}));
    """)
    d = got["d"]
    # ylog is False: this is a stacked bar chart, and stacking wins
    assert (d["stack"], d["ylog"], d["labels"], d["xlab"]) == (
        "std", False, True, "Month")
    a, b = d["series"]
    assert a["axis"] == "y2" and a["trend"] == "linear" and a["ct"] == "line"
    assert a["hide"] == 1 and a["err"] == [0.5, None]
    assert "axis" not in b and "trend" not in b
    assert got["pct"] == "pct"


def test_stacking_wins_over_a_log_axis_everywhere():
    """Set both, and the renderer, the pane and the exporter must give one
    answer: stacked, not a plot drawn clustered with Stacked pressed and a
    .pptx stacked with a log axis. chartParse decides it once, for
    everybody."""
    got = _run("""
      var bar=chartParse({k:'chart',ct:'bar',stack:1,ylog:1});
      var line=chartParse({k:'chart',ct:'line',stack:1,ylog:1});
      console.log(JSON.stringify({bar:[bar.stack,bar.ylog],
        line:[line.stack,line.ylog]}));
    """)
    assert got["bar"] == ["std", False]
    # only a bar chart stacks, so a line chart keeps its log axis
    assert got["line"] == ["std", True]


def test_the_numbers_under_the_ticks_tell_them_apart():
    """chartFmt must not cap at two decimals, or an axis of 0, 0.005, 0.01,
    0.015 reads 0, 0, 0.01, 0.01: four gridlines, two labels, and an
    unreadable chart. Given the spacing it is read at, it keeps the places
    that separate one tick from the next."""
    got = _run("""
      var sc=chartScale([0.002,0.004,0.006,0.008],{});
      console.log(JSON.stringify({
        ticks:chartTicks(sc).map(function(t){return chartFmt(t,sc.step);}),
        coarse:[chartFmt(1234,50),chartFmt(12.34,5),chartFmt(0.5,0.5)],
        free:[chartFmt(0.002),chartFmt(0.0001234),chartFmt(0),
              chartFmt(1234.5),chartFmt(null)]}));
    """)
    # four distinct labels, where the two-decimal cap gave "0", "0",
    # "0.01", "0.01" over four different gridlines
    assert got["ticks"] == ["0.002", "0.004", "0.006", "0.008"]
    # a coarse step needs no decimals: ticks five apart read as integers
    assert got["coarse"] == ["1234", "12", "0.5"]
    # with no spacing to go on -- a data label, a log decade -- three
    # significant figures, and never fewer than the whole number has
    assert got["free"] == ["0.002", "0.000123", "0", "1235", ""]


def test_very_small_and_very_large_axes_have_numbers_on_them():
    got = _run("""
      function ax(v){var sc=chartScale(v,{zero:true});
        return chartTicks(sc).map(function(t){return chartFmt(t,sc.step);});}
      console.log(JSON.stringify({r:[ax([2e-9,7.5e-9]),ax([3.4e9,9.9e9]),
        chartFmt(98765430),chartFmt(3.4e9),chartFmt(1.5e-6)]}));
    """)["r"]
    assert got[0] == ["0", "2e-9", "4e-9", "6e-9", "8e-9"]
    assert got[1] == ["0", "5e9", "1e10"]
    assert got[2:] == ["98765430", "3.4e9", "1.5e-6"]


def test_a_trend_line_runs_from_the_least_x_to_the_greatest():
    got = _run("""
      console.log(JSON.stringify({r:[chartTrendEnds([9,1,5]),
        chartTrendEnds([1,2,3])]}));
    """)["r"]
    assert got == [[1, 0], [0, 2]]


def test_a_table_from_a_spreadsheet_lands_on_its_own_heads():
    """Pasted into the cell the grid opens on, names go to the names' row
    and words to the categories' column; numbers go where they are put."""
    got = _run("""
      function at(t,r,c,ct){return chartPasteAt(clipRows(t,true),r,c,ct);}
      var t='Region\\tSales\\tCost\\nNorth\\t10\\t5\\nSouth\\t20\\t8';
      console.log(JSON.stringify({r:[at(t,1,1,'bar'),at(t,1,0,'bar'),
        at(t,0,1,'bar'),at(t,2,1,'bar'),
        at('North\\t10\\nSouth\\t20',1,1,'bar'),
        at('10\\t5\\n20\\t8',1,1,'bar'),
        at('Year\\tSales\\n2020\\t5\\n2021\\t6',1,1,'line'),
        at('x\\ty\\n1\\t5\\n2\\t6',1,1,'scatter'),
        at('Height\\n150\\n160',1,1,'hist')]}));
    """)["r"]
    assert got == [[0, 0], [0, 0], [0, 0], [2, 0], [1, 0], [1, 1], [0, 0],
                   [0, 0], [0, 1]]


def test_a_hidden_series_is_not_a_build_stop():
    """chartSvg draws no group for a hidden series, so counting it spent
    a click of the slow reveal on nothing at all."""
    got = _run("""
      var a={k:'chart',ct:'line',cats:['a'],series:[
        {name:'A',ys:[1]},{name:'B',ys:[2],hide:1},{name:'C',ys:[3]}]};
      console.log(JSON.stringify({
        shown:chartShownSeries(a).map(function(s){return s.name;}),
        all:chartParse(a).series.length}));
    """)
    assert got["shown"] == ["A", "C"]
    assert got["all"] == 3          # the pane still lists every series


def test_a_lone_band_column_keeps_its_numbers():
    """A "Name hi" with no "Name lo" is folded into a band, and the band must
    not then be thrown away for being half a pair, or a column you typed
    vanishes, numbers and all."""
    got = _run("""
      var rows=[['','Temp','Temp hi'],['Jan','10','12'],['Feb','11','13']];
      var d=chartFromRows(rows);
      console.log(JSON.stringify({
        names:d.series.map(function(s){return s.name;}),
        ys:d.series.map(function(s){return s.ys;}),
        bands:d.series.map(function(s){return !!s.band;})}));
    """)
    assert got["names"] == ["Temp", "Temp hi"]
    assert got["ys"] == [[10, 11], [12, 13]]
    assert got["bands"] == [False, False]


# ------------------------------------------------------------ the export


SPEC = {
    "title": "x", "widthMm": 339, "heightMm": 191, "bg": "#0b141d",
    "slides": [{"bg": "#0b141d", "trans": "", "notes": "", "items": [
        {"t": "chart", "x": 5, "y": 5, "w": 80, "h": 60, "ct": "bar",
         "cats": ["a", "b", "c"], "numeric": False, "title": "Mixed",
         "leg": True, "ink": "#ffffff", "stack": "std",
         "labels": True, "xlab": "Month", "ylab": "mm", "y2lab": "°C",
         "series": [
             {"name": "Rain", "ys": [1, 2, 3], "color": "#4fb3d9",
              "err": [0.1, 0.2, 0.3]},
             {"name": "Snow", "ys": [2, 1, 2], "color": "#f0a848",
              "trend": "linear"},
             {"name": "Temp", "ys": [10, 12, 9], "color": "#8fd18a",
              "axis": "y2", "ct": "line"},
             {"name": "Ghost", "ys": [5, 5, 5], "color": "#000000",
              "hide": 1},
         ]},
        # a second, unstacked chart carries the log axis: stacking and a
        # log scale cannot both be honoured, so they are pinned apart
        {"t": "chart", "x": 5, "y": 70, "w": 40, "h": 25, "ct": "line",
         "cats": ["a", "b"], "numeric": False, "title": "Log",
         "leg": False, "ink": "#ffffff", "ylog": True,
         "series": [{"name": "Decay", "ys": [1, 100],
                     "color": "#4fb3d9"}]},
    ]}]}


@pytest.fixture(scope="module")
def written():
    from helpers_js import build_pptx, js_engine
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    import io
    import zipfile
    data, report = build_pptx(json.loads(json.dumps(SPEC)))
    z = zipfile.ZipFile(io.BytesIO(data))
    xml = z.read("ppt/charts/chart1.xml").decode("utf-8")
    log = z.read("ppt/charts/chart2.xml").decode("utf-8")
    return data, report, xml, log


def test_every_switch_is_real_chart_xml(written):
    data, report, xml, log = written
    assert report["skipped"] == 0
    assert '<c:grouping val="stacked"/>' in xml and '<c:overlap val="100"/>' in xml
    # the log axis rides on the unstacked chart beside it: a stack is a sum
    # of parts and a log axis has no addition on it, so a stacked chart never
    # writes logBase
    assert '<c:logBase val="10"/>' in log
    assert '<c:logBase' not in xml
    assert '<c:showVal val="1"/>' in xml
    assert '<c:trendlineType val="linear"/>' in xml
    assert '<c:errBars><c:errDir val="y"/>' in xml
    assert '<c:errValType val="cust"/>' in xml
    # the line over the bars is its own group on the right axes...
    assert xml.count("<c:barChart>") == 1 and xml.count("<c:lineChart>") == 1
    line = xml.split("<c:lineChart>")[1].split("</c:lineChart>")[0]
    assert '<c:axId val="333333333"/><c:axId val="444444444"/>' in line
    assert "Temp" in line and "Rain" not in line
    # ...and the right-hand value axis exists, titled, crossing at max
    assert '<c:axPos val="r"/>' in xml and '<c:crosses val="max"/>' in xml
    for t in ("Month", "mm", "°C"):
        assert f"<a:t>{t}</a:t>" in xml, t
    # a hidden series leaves nothing behind
    assert "Ghost" not in xml


def test_the_switches_come_back_through_the_reader(written):
    data, _, _, _ = written
    got = read_pptx(data, "x.pptx")
    assert got["lost"] == []
    charts = [it for it in got["spec"]["slides"][0]["items"]
              if it["t"] == "chart"]
    ch, logch = charts
    assert ch["ct"] == "bar" and ch["stack"] == "std"
    assert ch["ylog"] is False and ch["labels"] is True
    # ...and the unstacked one keeps its log axis across the trip
    assert logch["ylog"] is True and logch["ct"] == "line"
    assert (ch["xlab"], ch["ylab"], ch["y2lab"]) == ("Month", "mm", "°C")
    by = {s["name"]: s for s in ch["series"]}
    assert set(by) == {"Rain", "Snow", "Temp"}
    assert by["Rain"]["err"] == pytest.approx([0.1, 0.2, 0.3])
    assert by["Snow"]["trend"] == "linear"
    assert by["Temp"]["axis"] == "y2" and by["Temp"]["ct"] == "line"
    assert "axis" not in by["Rain"]


# ----------------------------------------------------------- the doors


def test_the_pane_and_its_doors(out):
    html = assets.deck_html()
    assert 'id="fmt-chartwrap" hidden' in html and 'id="fmt-chart"' in html
    assert 'id="chartpane" hidden' in html and 'id="chartpane-body"' in html
    assert "    '#fmt-chartwrap':'chart'," in out
    assert out.count("'fmt-chartwrap','fmt-mediawrap','fmt-cropwrap'") >= 8
    assert "  chartBoot();" in (SRC / "assets" / "js" / "deck"
                                / "99-boot.js").read_text("utf-8")
    assert "'imgpane','mediapane','chartpane'," in out
    assert "row('Chart options','',function(){" in out
    assert "if(typeof chartPaneSync==='function') chartPaneSync();" in out
    pane = out.split("function chartPaneSync(now){")[1].split(
        "\n  function chartBoot(){")[0]
    for word in ("A stacked chart", "Logarithmic value axis", "Data labels",
                 "Axis titles", "'Series'", "'Trend line'", "'As a line'",
                 "'Right axis'",
                 "Edit numbers", "Refresh from table"):
        assert word in pane, word
    # a rename moves the ties that name the series
    assert "chartRenameTies(a2,was,s2.name);" in pane
    # the data dialog keeps a series' switches across an edit, and the
    # colours of its own bars
    assert "['axis','trend','ct','hide','cols'].forEach(function(k){" in out


def test_the_export_carries_the_switches_and_counts_the_bands(out):
    items = out.split("var cd=chartParse(a);")[1].split(
        "} else if(a.k==='flip'){")[0]
    assert "stack:cd.stack,ylog:cd.ylog,labels:cd.labels," in items
    assert "if(se.band&&!se.hide) note.bands=(note.bands|0)+1;" in items
    assert "confidence band" in out.split("function pptxLosses(orig){")[1].split(
        "\n  }")[0]


def test_the_picture_is_drawn_on_one_frame(out):
    """The scales are computed from every series before a mark is drawn;
    bands sit behind everything; a hidden series draws nothing."""
    svg = out.split("function chartSvg(a,s){")[1].split("\n  function drawChart(")[0]
    assert "var shown=d.series.filter(function(se){return !se.hide;});" in svg
    assert "var scY2=hasY2?chartScale(extent(sec)," in svg
    assert "shown.forEach(band);" in svg
    assert "segs=chartStackTops(stackSeries,n,d.stack==='pct');" in svg
    assert "stroke-dasharray','5 3'" in svg          # the trend line
    assert "'M'+x+' '+y1+'V'+y2+'M'+(x-4)+' '+y1+'h8'" in svg   # error caps


def test_the_schema_and_the_doc_say_so():
    from junoview.notebook.deck_schema import ANNOT_KINDS
    assert "`stack`" in ANNOT_KINDS["chart"][1]
    doc = (ROOT / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "`y2lab`" in doc
    assert "Chart options" in assets.help_html()
