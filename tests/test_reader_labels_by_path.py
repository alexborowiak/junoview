"""The reader's labels and label filter are kept by the notebook's path,
and its Export view names its file after the notebook.

Labels and pins were once kept by file name, so two notebooks with one name
collided. The store helpers that ship are lifted out and run on stand-in
shells.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

JS = assets.load("js/app.js")


def run(body):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = ("var APP={shells:{'a.ipynb':{path:'/one/a.ipynb'},"
           "'b.ipynb':{path:'/two/a.ipynb'},'s':{}}};\n"
           + "".join(lift_fn(JS, n) + "\n" for n in
                     ("markKey", "keyedGet", "keyedPut", "viewExportName",
                      "vxTitle"))
           + "console.log(JSON.stringify((function(){" + body + "})()));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith(("{", "[", '"'))][-1])


def test_two_notebooks_of_one_name_keep_their_own():
    got = run("""var all={};
      APP.shells['x']={path:'/one/a.ipynb'};APP.shells['y']={path:'/two/a.ipynb'};
      keyedPut(all,'x',{c1:{p:1}},true);
      return [markKey('x'),markKey('y'),keyedGet(all,'x'),keyedGet(all,'y')||null,
        markKey('s')];""")
    assert got == ["path:/one/a.ipynb", "path:/two/a.ipynb", {"c1": {"p": 1}},
                   None, "s"]


def test_an_old_store_is_read_until_the_path_has_its_own():
    got = run("""var all={'a.ipynb':{c0:{p:1}}};
      var first=keyedGet(all,'a.ipynb');
      keyedPut(all,'a.ipynb',{},false);      // cleared: stays cleared
      var after=keyedGet(all,'a.ipynb');
      var only={'s':['pin']};keyedPut(only,'s',[],false);
      return [first,after,all['a.ipynb'],only];""")
    assert got == [{"c0": {"p": 1}}, {}, {"c0": {"p": 1}}, {}]


def test_the_file_is_named_for_the_notebook():
    got = run("""return [viewExportName('Climate analysis.ipynb'),
      viewExportName('a/b:c'),viewExportName(''),
      viewExportName('col::Best bits')];""")
    assert got == ["Climate analysis (view).html", "a b c (view).html",
                   "notebook (view).html", "Best bits (view).html"]


def test_the_door_is_on_the_ribbon_with_its_two_rows():
    page = assets.load("html/page.html")
    assert 'id="ab-export"' in page and 'id="ab-export-menu"' in page
    assert ">Web page (.html)</span>" in page and ">Print or PDF</span>" in page
    assert "'#ab-export-menu':'#ab-export'" in JS
