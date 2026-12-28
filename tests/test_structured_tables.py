"""Structured tables.

Column types, decimal alignment, number formats, conditional formatting,
merged headers and formulas. A column knows what it holds, and the
alignment, decimals, units, colours and footer all follow from its type.
The model is one array beside `cols`, and the tests cover what a column
does with its cells, which is arithmetic lifted out of the IIFE and run,
not a substring check.

The type is inferred when it is not set, because these tables mostly come
out of a rendered notebook and nobody wants to declare columns before a
number lines up.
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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "junoview"

_STUBS = """
var pres={slides:[]},cur=0;
function tokVal(v){return v;}
function tableRows(a){
  var r=a&&a.rows;
  return (Array.isArray(r)&&r.length)?r:[['']];
}
"""
_FNS = ("tblDigits", "tblRuleNum", "tableNum", "tableDp", "tblPow",
        "tableBodyFrom", "tableColMeta", "tableThou",
        "tableMarks", "tableFmtCell", "tableCalcOne", "tableHasCalc",
        "tableCalcRow",
        "tableRuleOf", "tableColRange", "tableRuleFill", "tableGroups",
        "tableViewRows",
        # formats, the rules' kinds and effects
        "tableSci", "tableRuleHit", "tableScaleCol", "tableRuleLook",
        "tableRuleScales", "tblMix", "tblHex", "rgbOf")
_VARS = ("TBL_SEPS", "TBL_SUP")


def _run(script: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    # tableNum reads a module-level regex, so it travels with it
    rx = re.search(r"var TBL_NUM_RE=/.*?/;", src).group(0)
    pre = (_STUBS + rx + "\n"
           + "\n".join(lift_var(src, v) for v in _VARS) + "\n"
           + "\n".join(lift_fn(src, f) for f in _FNS) + "\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith("{")][-1])


# ------------------------------------------------------- what is a number


def test_a_number_survives_the_way_a_notebook_prints_it():
    """These cells are scraped out of rendered output, so the reader is
    deliberately generous: separators, a currency mark, a unit, a real
    minus sign, and the parentheses a lot of tabular output uses for
    negatives."""
    got = _run("""
      var cases=['12','12.5','-3','−3','(4.5)','1,234','1 234',
        '£99','45%','12 km','3.2 °C','  7  ','','abc','1.2.3','12a b'];
      console.log(JSON.stringify({n:cases.map(tableNum)}));
    """)
    assert got["n"] == [12, 12.5, -3, -3, -4.5, 1234, 1234,
                        99, 45, 12, 3.2, 7, None, None, None, None]


def test_a_comma_can_be_the_decimal_mark():
    """"1,5" is one and a half. "1,234" goes on being a thousand and more,
    and so does anything grouped twice."""
    got = _run("""
      var cases=['1,5','2,50','0,250','-3,14','1 234,5','1.234,5',
        '12.345.678,9','1,234','12,345','1,234,567','1,234.5','0,5 kg'];
      console.log(JSON.stringify({n:cases.map(tableNum),
        dp:['1,5','2,50','0,250','1.234,5','1,234'].map(tableDp),
        foot:tableCalcRow({thead:1,rows:[['s'],['1,5'],['2,5'],['4,0']],
          calc:['sum']})}));
    """)
    assert got["n"] == [1.5, 2.5, 0.25, -3.14, 1234.5, 1234.5,
                        12345678.9, 1234, 12345, 1234567, 1234.5, 0.5]
    assert got["dp"] == [1, 2, 3, 1, 0]
    assert got["foot"] == ["8.0"]


def test_a_number_with_a_power_of_ten_is_a_number():
    """A notebook prints small numbers as 1.2e-03. They line up right, as
    other numbers do, stay as typed, and give a footer in the same form."""
    got = _run("""
      var a={thead:1,rows:[['p'],['1.2e-03'],['3.4e-02'],['5E-4']],
        calc:['sum']},m=tableColMeta(a);
      console.log(JSON.stringify({
        n:['1.2e-03','5E-4','1e10','1.5e\u22123','2e+5','1,5e2','e5','1e',
          '3 eggs'].map(tableNum),
        meta:[m[0].t,m[0].align],shown:tableFmtCell('1.2e-03',m[0]),
        two:tableFmtCell('1.2e-03',{t:'num',dp:2,dpSet:true}),
        foot:tableCalcRow(a)}));
    """)
    assert got["n"] == [0.0012, 0.0005, 1e10, 0.0015, 200000, 150, None,
                        1, 3]
    assert got["meta"] == ["num", "right"]
    assert got["shown"] == "1.2e-03"
    assert got["two"] == "1.20 \u00d7 10\u207b\u00b3"
    assert got["foot"] == ["3.6 \u00d7 10\u207b\u00b2"]


def test_a_rule_reads_the_numbers_a_person_types():
    """The limit of a rule is typed as the cells are: "2,4" is between 2
    and 3, and "50%" beside shares is a half."""
    got = _run("""
      function hit(cell,at){
        return tableRuleHit({kind:'above',at:at},cell,tableNum(cell));}
      console.log(JSON.stringify({r:[hit('2,5','2,4'),hit('2,3','2,4'),
        hit('0.6','50%'),hit('0.4','50%'),hit('60%','50%'),
        hit('40%','50%')]}));
    """)
    assert got["r"] == [True, False, True, False, True, False]


def test_a_column_is_numeric_when_its_cells_are():
    """One blank does not make a numeric column text -- a gap in a table
    is a gap, not a word -- but one word does."""
    got = _run("""
      var a={thead:1,rows:[['Site','Rain','Note','Mixed'],
        ['A','12.50','wet','1'],
        ['B','','dry','n/a'],
        ['C','3.2','damp','2']]};
      console.log(JSON.stringify({m:tableColMeta(a)}));
    """)
    t = [m["t"] for m in got["m"]]
    assert t == ["text", "num", "text", "text"]
    # the numeric column takes the widest number of decimals it holds,
    # which is what lines the column up on its point
    assert got["m"][1]["dp"] == 2
    assert got["m"][1]["align"] == "right"
    assert got["m"][0]["align"] == ""


def test_an_explicit_type_beats_the_inference():
    got = _run("""
      var a={thead:1,ctype:[null,{t:'text'},{t:'num',dp:1,thou:1,suf:' km'}],
        rows:[['a','b','c'],['x','12.5','1234.56']]};
      var m=tableColMeta(a);
      console.log(JSON.stringify({t:m.map(function(x){return x.t;}),
        cells:[tableFmtCell('12.5',m[1]),tableFmtCell('1234.56',m[2]),
               tableFmtCell('n/a',m[2])]}));
    """)
    assert got["t"] == ["text", "text", "num"]
    # forced to text, so it is left exactly as typed
    assert got["cells"][0] == "12.5"
    # one decimal, a thin space every three digits, and its unit
    assert got["cells"][1] == "1\u2009234.6 km"     # a THIN space
    # a cell the column cannot read is never mangled into one
    assert got["cells"][2] == "n/a"


def test_the_decimals_are_what_line_the_column_up():
    """A number is shown as it was typed until the column's decimals are
    set; then every number shows the same places, so right-aligned they
    stack on the point. That is the decimal alignment."""
    got = _run("""
      var a={thead:1,rows:[['x'],['1'],['2.5'],['10.25'],['0.1']]};
      var m=tableColMeta(a)[0];
      a.ctype=[{dp:2}];
      var m2=tableColMeta(a)[0];
      var vs=['1','2.5','10.25','0.1'];
      console.log(JSON.stringify({dp:m.dp,
        typed:vs.map(function(v){return tableFmtCell(v,m);}),
        out:vs.map(function(v){return tableFmtCell(v,m2);})}));
    """)
    assert got["dp"] == 2
    assert got["typed"] == ["1", "2.5", "10.25", "0.1"]
    assert got["out"] == ["1.00", "2.50", "10.25", "0.10"]
    assert len({len(s.split(".")[1]) for s in got["out"]}) == 1


def test_a_negative_keeps_a_real_minus_sign():
    got = _run("""
      var m={t:'num',dp:1,thou:0,pre:'',suf:''};
      console.log(JSON.stringify({out:['-2.5','(2.5)','2.5']
        .map(function(v){return tableFmtCell(v,m);})}));
    """)
    assert got["out"] == ["−2.5", "−2.5", "2.5"]


# ------------------------------------------------------------ the footer


def test_the_footer_is_computed_never_stored():
    got = _run("""
      var a={thead:1,calc:['','sum','mean','min','max','count'],
        rows:[['s','a','b','c','d','e'],
              ['x','1','1','1','1','1'],
              ['y','2','2','2','2',''],
              ['z','3','4','3','3','9']]};
      console.log(JSON.stringify({row:tableCalcRow(a,tableColMeta(a)),
        none:tableCalcRow({rows:[['1']]},[{t:'num',dp:0}])}));
    """)
    # the header is never part of the sum; and a mean is not the same
    # kind of number as its column -- 1, 2 and 4 average 2.33, and "2"
    # under a column of integers would claim an exactness it lacks
    assert got["row"] == ["", "6", "2.33", "1", "3", "2"]
    # count counts the numbers it found, and wears no unit
    assert got["none"] is None


def test_the_footer_wears_the_columns_own_format():
    got = _run("""
      var a={thead:1,calc:['sum'],ctype:[{t:'num',dp:1,thou:1,suf:' km'}],
        rows:[['d'],['1000.4'],['2000.2']]};
      console.log(JSON.stringify({row:tableCalcRow(a,tableColMeta(a))}));
    """)
    assert got["row"] == ["3\u2009000.6 km"]


def test_a_typed_unit_stays_and_a_shared_one_reaches_the_footer():
    got = _run("""
      var a={thead:1,calc:['sum','mean','sum','sum','mean'],
        ctype:[{dp:1},{dp:1},null,null,{fmt:'pct'}],
        rows:[['kg','share','cost','mixed','p'],
              ['5 kg','12%','£5','5 kg','12%'],
              ['6.5 kg','30%','£6.25','3 m','18%']]};
      var m=tableColMeta(a);
      console.log(JSON.stringify({view:tableViewRows(a).slice(1)}));
    """)
    assert got["view"] == [
        ["5.0 kg", "12.0%", "£5", "5 kg", "12%"],
        ["6.5 kg", "30.0%", "£6.25", "3 m", "18%"],
        ["11.5 kg", "21.0%", "£11.25", "8", "15%"]]


# --------------------------------------------------- conditional format


def test_a_colour_scale_runs_across_the_columns_own_range():
    got = _run("""
      var a={thead:1,rules:[{kind:'scale',color:'#39a9c0'}],
        rows:[['v'],['0'],['5'],['10']]};
      var r=tableColRange(a,0,1);
      console.log(JSON.stringify({range:r,
        fills:['0','5','10','x'].map(function(v){
          return tableRuleFill(a,0,v,r);})}));
    """)
    assert got["range"] == {"lo": 0, "hi": 10}
    lo, mid, hi, txt = got["fills"]
    assert "6%" in lo and "32%" in mid and "58%" in hi
    assert txt == ""            # a cell with no number is never painted


def test_a_threshold_paints_only_what_crosses_it():
    got = _run("""
      var above={rules:[{kind:'above',at:'5',color:'#ff0000'}],
        rows:[['1'],['9']]};
      var below={rules:[{kind:'below',at:'5',color:'#ff0000'}],
        rows:[['1'],['9']]};
      console.log(JSON.stringify({
        above:['1','5','9'].map(function(v){
          return !!tableRuleFill(above,0,v,null);}),
        below:['1','5','9'].map(function(v){
          return !!tableRuleFill(below,0,v,null);}),
        noAt:!!tableRuleFill({rules:[{kind:'above',at:''}],rows:[['1']]},
          0,'9',null)}));
    """)
    assert got["above"] == [False, False, True]
    assert got["below"] == [True, False, False]
    # a threshold with no number set paints nothing rather than everything
    assert got["noAt"] is False


# ----------------------------------------------------- merged headers


def test_a_group_row_is_always_as_wide_as_the_table():
    """Whatever the groups cover, the row has to have exactly one cell
    per column or the header stops lining up with the body."""
    got = _run("""
      var a={rows:[['a','b','c','d','e']],
        groups:[{at:1,n:2,text:'2020'},{at:3,n:2,text:'2021'}]};
      var b={rows:[['a','b','c']],groups:[{at:0,n:99,text:'all'}]};
      var c={rows:[['a','b','c']]};
      console.log(JSON.stringify({a:tableGroups(a),b:tableGroups(b),
        c:tableGroups(c)}));
    """)
    assert got["a"] == [{"at": 0, "n": 1, "text": ""},
                        {"at": 1, "n": 2, "text": "2020"},
                        {"at": 3, "n": 2, "text": "2021"}]
    assert sum(g["n"] for g in got["a"]) == 5
    # a group wider than the table is clamped, not allowed to overhang
    assert got["b"] == [{"at": 0, "n": 3, "text": "all"}]
    assert got["c"] is None


# ------------------------------------------- what every export is shown


def test_the_view_is_the_table_the_slide_shows():
    """One list of rows, formatted, with the group row on top and the
    footer underneath -- so the .pptx, the PDF and the review markdown
    show the table the slide shows."""
    got = _run("""
      var a={thead:1,groups:[{at:1,n:2,text:'2020'}],calc:['','sum','sum'],
        ctype:[null,{t:'num',dp:1},{t:'num',dp:1}],
        rows:[['Site','Jan','Feb'],['A','1','2'],['B','3','4']]};
      console.log(JSON.stringify({rows:tableViewRows(a)}));
    """)
    assert got["rows"] == [
        ["", "2020", ""],                 # the spanning row
        ["Site", "Jan", "Feb"],           # the header, left as typed
        ["A", "1.0", "2.0"],
        ["B", "3.0", "4.0"],
        ["", "4.0", "6.0"],               # the footer
    ]


# ------------------------------------------------------------ the export


SPEC = {
    "title": "t", "widthMm": 339, "heightMm": 191, "bg": "#0b141d",
    "slides": [{"bg": "#0b141d", "trans": "", "notes": "", "items": [
        {"t": "table", "x": 5, "y": 5, "w": 60, "h": 30,
         "rows": [["", "2020", "", "2021", ""],
                  ["Site", "Jan", "Feb", "Jan", "Feb"],
                  ["A", "1.0", "2.0", "3.0", "4.0"],
                  ["", "1.0", "2.0", "3.0", "4.0"]],
         "cols": [20, 20, 20, 20, 20], "thead": True, "grid": 1,
         "spans": [1, 2, 2], "sizePct": 2, "color": "#ffffff"},
    ]}]}


def test_a_merged_header_is_a_real_powerpoint_merge():
    from helpers_js import build_pptx, js_engine
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    data, report = build_pptx(json.loads(json.dumps(SPEC)))
    assert report["skipped"] == 0
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    rows = xml.split("<a:tr ")
    group = rows[1]
    # the first cell stands alone, then one span of two and another,
    # each swallowing its neighbour with hMerge
    assert '<a:tc><a:txBody>' in group
    assert group.count('gridSpan="2"') == 2
    assert group.count('hMerge="1"') == 2
    assert "2020" in group and "2021" in group
    # every row still has five cells, or the columns stop lining up
    for r in rows[1:]:
        assert r.count("</a:tc>") == 5
    # a table with a group row is a header table whatever thead says
    assert '<a:tblPr firstRow="1"' in xml


def test_a_table_with_no_groups_is_unchanged():
    """The merge path must not touch the ordinary table."""
    from helpers_js import build_pptx, js_engine
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    spec = json.loads(json.dumps(SPEC))
    it = spec["slides"][0]["items"][0]
    it["spans"] = None
    it["rows"] = [["Site", "Jan"], ["A", "1.0"]]
    it["cols"] = [50, 50]
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert "gridSpan" not in xml and "hMerge" not in xml
    assert xml.count("</a:tc>") == 4


# ----------------------------------------------------------- the doors


def test_the_doors(out):
    html = assets.deck_html()
    assert 'id="fmt-tablewrap" hidden' in html and 'id="fmt-table"' in html
    assert 'id="tablepane" hidden' in html and 'id="tablepane-body"' in html
    assert "21-table-columns" in assets.DECK_PARTS
    assert "  tablePaneBoot();" in (SRC / "assets" / "js" / "deck"
                                    / "99-boot.js").read_text("utf-8")
    assert "    '#fmt-tablewrap':'table'," in out
    assert out.count("'fmt-tablewrap','fmt-chartwrap'") >= 8
    assert "'imgpane','mediapane','chartpane','tablepane'," in out
    assert "if(typeof tablePaneSync==='function') tablePaneSync();" in out
    # the right-click door, on the table itself
    assert ("row('Column types','',function(){"
            "window.SemDeckTable.pane(true);},") in out
    # the pane does not rebuild under the pointer
    assert "  function tablePaneBusy(){" in out
    assert "||(a&&a===tablePaneAt&&tablePaneBusy()))) return;" in out
    # ...and the renderer reads the columns
    draw = out.split("function drawTable(layer,s,a,i,editing,place){")[1].split(
        "\n  }")[0]
    assert "var metas=tableColMeta(a);" in draw
    assert "tableFmtCell(val,m)" in draw
    assert "var calc=tableCalcRow(a,metas);" in draw
    assert "var groups=tableGroups(a);" in draw
    css = assets.deck_css()
    for cls in (".an-tbl-grouprow", ".an-tbl-calc", ".an-tbl-num",
                ".tablepane .tp-btn.on"):
        assert cls in css, cls


def test_the_schema_and_the_doc_say_so():
    from junoview.notebook.deck_schema import ANNOT_KINDS
    assert "`ctype[i]`" in ANNOT_KINDS["table"][1]
    doc = (ROOT / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "`ctype[i]`" in doc and "`groups`" in doc


def test_percent_scientific_and_the_thousands_mark():
    """A number reads as a percentage (0.25 is 25%; a cell typed 12% stays
    12%) or scientifically, and the thousands take the chosen mark. A point
    between them puts a comma before the decimals."""
    got = _run("""
      function f(v,set){return tableFmtCell(v,Object.assign({t:'num',dp:1,
        thou:0,fmt:'',sep:'',pre:'',suf:''},set));}
      console.log(JSON.stringify({r:[
        f('0.25',{fmt:'pct'}), f('12%',{fmt:'pct'}), f('-0.5',{fmt:'pct'}),
        f('12345',{fmt:'sci',dp:2}), f('0.00042',{fmt:'sci',dp:1}),
        f('9.996',{fmt:'sci',dp:2}),
        f('1234567.5',{thou:1,sep:','}), f('1234567.5',{thou:1,sep:'.'}),
        f('1234567.5',{thou:1,sep:"'"}), f('1234.5',{sep:'.'}),
        f('words',{fmt:'pct'})]}));
    """)["r"]
    assert got == [
        "25.0%", "12.0%", "−50.0%",
        "1.23 × 10⁴", "4.2 × 10⁻⁴",
        "1.00 × 10¹",
        "1,234,567.5", "1.234.567,5", "1'234'567.5", "1234,5",
        "words"]


def test_the_rules_between_equals_contains_and_their_effects():
    """Between, Equals (a number or text) and Contains rules work; a
    two-colour scale runs from the low colour to the high one; and a rule
    may colour the text or make it bold instead of colouring the ground."""
    got = _run("""
      function look(rule,v,range){
        return tableRuleLook({rules:[rule]},0,v,range||null);}
      console.log(JSON.stringify({r:[
        look({kind:'between',at:'2',to:'5',color:'#ff0000'},'3'),
        look({kind:'between',at:'5',to:'2',color:'#ff0000'},'6'),
        look({kind:'equals',at:'4',color:'#00ff00',fx:'bold'},'4.0'),
        look({kind:'equals',at:'Yes',color:'#00ff00',fx:'ink'},' yes '),
        look({kind:'contains',at:'fail',color:'#0000ff'},'It failed'),
        look({kind:'contains',at:'fail',color:'#0000ff'},'It passed'),
        look({kind:'scale2',color:'#ffffff',color2:'#000000'},'5',
          {lo:0,hi:10}),
        look({kind:'scale2',color:'#ffffff',color2:'#000000',fx:'ink'},'10',
          {lo:0,hi:10}),
        look({kind:'above',at:'3',color:'#ff0000',fx:'ink'},'4')]}));
    """)["r"]
    assert got[0] == {"bg": "color-mix(in srgb,#ff0000 34%,transparent)"}
    assert got[1] is None
    assert got[2] == {"b": 1}
    assert got[3] == {"ink": "#00ff00"}
    assert got[4] == {"bg": "color-mix(in srgb,#0000ff 34%,transparent)"}
    assert got[5] is None
    assert got[6] == {"bg": "#808080"}       # halfway, black to white
    assert got[7] == {"ink": "#ffffff"}
    assert got[8] == {"ink": "#ff0000"}
