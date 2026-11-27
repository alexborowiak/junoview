"""A code box's tables, Plotly figures and importable scripts.

Code output shows DataFrame tables and Plotly figures, and scripts can be
imported (`import helpers`). The Python runner that ships is run in CPython
here, with stand-ins for a pandas table and a Plotly figure (neither is
installed here). The page's half, what is kept and how a table reads as
text, is lifted out and run in a JS engine.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_code_run import _py_runner

PART = assets.load("js/deck/53c-code-run.js")

FAKES = '''
class _Loc:
    def __init__(self, df):
        self.df = df
    def __getitem__(self, k):
        rs, cs = k
        d = self.df
        return Frame([r[cs] for r in d.data[rs]], d.columns[cs], d.index[rs])
class Frame:
    def __init__(self, data, columns, index):
        self.data, self.columns, self.index = data, columns, index
    @property
    def shape(self):
        return (len(self.data), len(self.columns))
    @property
    def iloc(self):
        return _Loc(self)
    def itertuples(self, index=False, name=None):
        return iter([tuple(r) for r in self.data])
Frame.__module__ = "pandas.core.frame"
class Fig:
    def to_json(self):
        return '{"data":[{"type":"bar","y":[1,2,3]}],"layout":{}}'
    def show(self):
        import plotly.io as pio
        pio.show(self)
Fig.__module__ = "plotly.graph_objs._figure"
'''


def _env():
    env: dict = {}
    exec(_py_runner(), env)
    return env


def _run(env, src, ns="t"):
    return json.loads(env["_jv_run"](src, ns))


def test_a_table_comes_back_as_rows_and_is_not_printed():
    env = _env()
    _run(env, FAKES)
    ok, out, figs, tabs, plots = _run(env, (
        "rows = [[i, i * 0.1, 'x' * 70] for i in range(80)]\n"
        "Frame(rows, ['n', 'tenth', 'long'], list(range(80)))"))
    assert ok and out == "" and figs == [] and plots == []
    (t,) = tabs
    assert t["cols"] == ["n", "tenth", "long"] and t["R"] == 80 and t["C"] == 3
    assert len(t["rows"]) == 50 and len(t["idx"]) == 50
    assert t["rows"][3][:2] == ["3", "0.3"]           # %.6g, not 0.30000000000000004
    assert t["rows"][0][2] == "x" * 57 + "..."        # cut to 60


def test_display_shows_several_and_a_plain_value_is_still_its_repr():
    env = _env()
    _run(env, FAKES)
    ok, out, _f, tabs, _p = _run(env, (
        "f = Frame([[1]], ['a'], [0])\ndisplay(f, f)\ndisplay([1, 2])"))
    assert ok and len(tabs) == 2 and out == "[1, 2]\n"
    # a table from one run is not carried into the next
    assert _run(env, "1")[3] == []


def test_a_plotly_figure_comes_back_as_its_json():
    env = _env()
    _run(env, FAKES)
    pio = types.ModuleType("plotly.io")
    pio.show = lambda fig: print("a browser would open")
    plotly = types.ModuleType("plotly")
    plotly.io = pio
    sys.modules["plotly"], sys.modules["plotly.io"] = plotly, pio
    try:
        ok, out, _f, _t, plots = _run(env, "import plotly\nFig().show()\nFig()")
    finally:
        sys.modules.pop("plotly", None)
        sys.modules.pop("plotly.io", None)
    assert ok and out == "", out
    assert len(plots) == 2 and json.loads(plots[0])["data"][0]["type"] == "bar"


def test_the_scripts_are_modules_and_a_changed_one_is_imported_afresh():
    env = _env()
    with tempfile.TemporaryDirectory() as d:
        env["_jv_mod_root"] = d
        try:
            env["_jv_mods"](json.dumps([{"n": "jvhelp928.py",
                                          "t": "def f():\n    return 7\n"}]))
            ok, out = _run(env, "import jvhelp928\nprint(jvhelp928.f())")[:2]
            assert ok and out == "7\n", out
            env["_jv_mods"](json.dumps([{"n": "jvhelp928.py",
                                          "t": "def f():\n    return 8\n"}]))
            ok, out = _run(env, "import jvhelp928\nprint(jvhelp928.f())")[:2]
            assert ok and out == "8\n", out
            # gone from the presentation: gone from Python
            env["_jv_mods"]("[]")
            assert not (Path(d) / "jvhelp928.py").exists()
            ok, out = _run(env, "import jvhelp928")[:2]
            assert not ok and "ModuleNotFoundError" in out
        finally:
            sys.path[:] = [p for p in sys.path if p != d]
            sys.modules.pop("jvhelp928", None)


def _js(body):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = ("var CB_TAB_MAX=6,CB_TAB_ROWS=50,CB_TAB_COLS=15,CB_TAB_CELL=60;\n"
           "var scrList=function(){return [{name:'helpers.py',text:'x=1'},"
           "{name:'helpers (2).py',text:'y'},{name:'a.R',text:'z'}];};\n"
           + "".join(lift_fn(PART, n) + "\n" for n in
                     ("cbTabsKeep", "cbTabMore", "cbTabText", "cbPyMods",
                      "cbFileOk"))
           + "var CB_PY_BASE='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';"
           "var CB_PLOTLY='https://cdn.plot.ly/plotly-2.35.2.min.js';\n"
           "console.log(JSON.stringify((function(){" + body + "})()));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith(("[", "{", '"'))][-1])


def test_what_the_page_keeps_of_a_table_and_how_it_reads_as_text():
    got = _js("""var k=cbTabsKeep([{cols:['a','bb'],idx:[0,1],
        rows:[['1','22'],['333','4']],R:1200,C:2},null,{cols:'x'}]);
      return [k,cbTabMore(k[0]),cbTabText(k[0]).split('\\n')];""")
    kept, more, text = got
    assert kept == [{"cols": ["a", "bb"], "idx": ["0", "1"],
                     "rows": [["1", "22"], ["333", "4"]], "R": 1200, "C": 2}]
    assert more == "2 of 1,200 rows"
    assert text == ["     a  bb", "0    1  22", "1  333   4",
                    "2 of 1,200 rows"]


def test_only_importable_python_scripts_are_sent_and_plotly_may_be_relayed():
    got = _js("""return [cbPyMods(),
      cbFileOk('https://cdn.plot.ly/plotly-2.35.2.min.js'),
      cbFileOk('https://cdn.plot.ly/plotly-2.35.2.min.js?x'),
      cbFileOk('https://cdn.plot.ly/other.js')];""")
    assert got == [[{"n": "helpers.py", "t": "x=1"}], True, False, False]


def test_the_plotly_pin_is_the_one_the_service_worker_keeps():
    sw = assets.load("js/sw.js")
    assert "var CB_PLOTLY='https://cdn.plot.ly/plotly-2.35.2.min.js';" in PART
    assert "var PLOTLY = 'https://cdn.plot.ly/plotly-2.35.2.min.js';" in sw


def test_a_path_sent_back_is_written_only_inside_the_folder():
    """What the runner sends back is written to disk only inside the folder:
    nothing that climbs out, nothing hidden, no name a disk would refuse."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = (lift_fn(PART, "cbDataSkip") + "\n" + lift_fn(PART, "cbDataOutPath")
           + "\nconsole.log(JSON.stringify(['out/r.txt','a.csv','../x',"
           "'a//b','.git/x','d/.h','a:b','__pycache__/m.pyc','']"
           ".map(cbDataOutPath)));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got == [["out", "r.txt"], ["a.csv"], None, None, None, None, None,
                   None, None]
