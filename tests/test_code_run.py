"""Running a code box.

A Python or JavaScript code box gets Run on its tab and Shift+Enter while
typing. The output shows under the box in the editor and is not saved.
Every run starts clean, only the standard library is there, and a run past
ten seconds is stopped. The code runs in a Web Worker started by a hidden
sandboxed frame (an opaque origin), never on the page.

What can run outside a browser runs here as it ships: Python's runner is
exec'd in CPython, and the JavaScript side (the value printer, the console
catcher, the worker's message handling) in a JS engine (helpers_js).
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

PART = "js/deck/53c-code-run.js"
NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _part() -> str:
    return assets.load(PART)


def _between(start: str, end: str) -> str:
    src = _part()
    a = src.index(start)
    return src[a:src.index(end, a)]


# -- Python's side, in CPython ------------------------------------------

def _py_runner() -> str:
    body = _between("var CB_PY_RUNNER=[", "].join")
    assert "\\" not in body, "the regex below reads the lines unescaped"
    return "\n".join(re.findall(r"'([^']*)'", body))


def _py(src: str) -> tuple[bool, str]:
    env: dict = {}
    exec(_py_runner(), env)
    ok, out, _figs = json.loads(env["_jv_run"](src))[:3]
    return ok, out


def test_python_prints_and_shows_the_last_expression():
    assert _py("print('hi')\n2 + 3") == (True, "hi\n5\n")
    assert _py("x = [1, 'a']\nx") == (True, "[1, 'a']\n")
    # None is not shown, as in a notebook
    assert _py("None") == (True, "")


def test_python_runs_start_clean():
    env: dict = {}
    exec(_py_runner(), env)
    assert json.loads(env["_jv_run"]("x = 1"))[0]
    ok, out, _figs = json.loads(env["_jv_run"]("print(x)"))[:3]
    assert not ok and "NameError" in out


def test_a_python_traceback_starts_at_the_box():
    ok, out = _py("a = 1\n1 / 0")
    assert not ok
    assert 'File "<code box>", line 2' in out
    assert "ZeroDivisionError" in out
    assert "_jv_run" not in out


def test_a_python_syntax_error_is_shown_on_its_own():
    ok, out = _py("def f(:\n  pass")
    assert not ok
    assert "SyntaxError" in out and "<code box>" in out
    assert "Traceback" not in out


def test_python_exit_zero_is_not_an_error():
    assert _py("print(1)\nraise SystemExit") == (True, "1\n")
    ok, out = _py("raise SystemExit(3)")
    assert not ok and "SystemExit: 3" in out


def test_python_input_says_there_is_no_keyboard():
    """Pyodide's own answer is a bare "OSError: [Errno 29] I/O error"."""
    ok, out = _py("print('a')\nname = input('name? ')")
    assert not ok
    assert out == ("a\ninput() cannot ask for an answer in a code box "
                   "(line 2): there is no keyboard to read from.\n")


def test_python_output_comes_back_in_the_order_written():
    ok, out = _py("import sys\nprint('a')\nsys.stderr.write('b\\n')\n"
                  "print('c')")
    assert ok and out == "a\nb\nc\n"


# -- JavaScript's side, in a JS engine ----------------------------------

def _js(probe: str):
    """Run ``probe`` after the part's pure code; it logs one JSON line."""
    pure = _between("  var CB_RUN_LIMIT=", "  /* ---- The runners on this page")
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pure + "\n" + probe, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln[:1] in "[{"][-1]
    return json.loads(line)


def _run_js(src: str) -> dict:
    """One run through cbJsCore with a console of its own."""
    # the code's console is the global one, as in the worker: the
    # probe keeps its own log aside first
    return _js("var log=console.log.bind(console);cbJsCore("
               + json.dumps(src) + ",console,"
               "function(ok,out){log(JSON.stringify({ok:ok,out:out}));});")


@NO_JS
def test_javascript_logs_and_shows_the_last_expression():
    r = _run_js("console.log('hi', 1, [1,'a'], {b:2});\n6*7")
    assert r == {"ok": True, "out": "hi 1 [1, \"a\"] { b: 2 }\n42\n"}
    assert _run_js("var x=1;") == {"ok": True, "out": ""}


@NO_JS
def test_javascript_values_print_as_a_console_would():
    r = _run_js("var o={a:1};o.self=o;console.log(o);"
                "console.log(new Map([[1,'x']]), new Set([2]), null, undefined);"
                "console.log(function named(){}, 10n, -0, 'q\"');"
                "console.log(Array.from({length:150},function(_,i){return i;}))")
    lines = r["out"].splitlines()
    assert lines[0] == "{ a: 1, self: [Circular] }"
    assert lines[1] == 'Map(1) {1 => "x"} Set(1) {2} null undefined'
    assert lines[2] == "[Function: named] 10n -0 q\""
    assert lines[3].endswith(", 99, … 50 more]")


@NO_JS
def test_a_javascript_error_names_its_line():
    r = _run_js("var a=1;\nnull.x;")
    assert r["ok"] is False
    assert r["out"].startswith("TypeError: ")
    assert "(line 2)" in r["out"]
    r = _run_js("throw 'plain'")
    assert r == {"ok": False, "out": "Uncaught plain\n"}


@NO_JS
def test_a_javascript_promise_is_waited_for():
    r = _run_js("Promise.resolve(5)")
    assert r == {"ok": True, "out": "5\n"}
    r = _run_js("Promise.reject(new RangeError('no'))")
    assert r == {"ok": False, "out": "RangeError: no (line 1)\n"}


@NO_JS
def test_the_javascript_worker_answers_start_then_done():
    """The worker's text as the frame starts it, handed a fake self."""
    r = _js("var said=[],me={console:{},postMessage:function(m){said.push(m);"
            "if(m.type==='done') console.log(JSON.stringify(said));}};"
            "new Function('self',cbWorkerSrc('javascript'))(me);"
            "me.onmessage({data:{id:7,src:'1+1'}});")
    assert r == [{"id": 7, "type": "start"},
                 {"id": 7, "type": "done", "ok": True, "out": "2\n"}]


@NO_JS
def test_the_python_worker_and_the_frame_parse():
    r = _js("var py=cbWorkerSrc('python');new Function('self',py);"
            "new Function('('+cbRunFrame+')');"
            "console.log(JSON.stringify([py.indexOf(CB_PY_BASE)>=0,"
            "py.indexOf('_jv_run')>=0]));")
    assert r == [True, True]


# -- pinned as text -----------------------------------------------------

def test_the_part_follows_the_code_box():
    assert assets.DECK_PARTS.index("53c-code-run") \
        == assets.DECK_PARTS.index("53b-code-box") + 1


def test_python_is_the_pyodide_the_reader_already_loads():
    """Same build as web-worker.js, so a visitor who opened a notebook
    on the web build already has it in the browser's cache."""
    worker = (Path(assets.__file__).parent / "js" / "web-worker.js") \
        .read_text(encoding="utf-8")
    pin = re.search(r"PYODIDE_BASE='([^']+)'", worker).group(1)
    assert f"var CB_PY_BASE='{pin}'" in _part()


def test_it_runs_in_a_sandboxed_frame_without_the_pages_origin():
    src = _part()
    assert "f.setAttribute('sandbox','allow-scripts');" in src
    # allow-same-origin would hand the code this page's storage
    assert "allow-same-origin" not in src
    # what the code imports is fetched first (Pyodide's own builds, then
    # PyPI) inside the same sandbox, before the run starts
    assert "await f.py.loadPackagesFromImports(String(job.src),{" in src
    assert "await mp.install(miss[i]);" in src
    assert "return fetchFor(f,job).then(" in src


def test_the_doors():
    deck = assets.deck_js()
    # Run is down the box's side, the output under the box, and
    # Shift+Enter in the editor, for code that runs only
    assert "      d.appendChild(cbSideBtn(a));" in deck
    assert ("    if((editing||live)&&cbRunnable(a)&&!(pres&&pres.cbBtnOff)\n"
            "       &&!(pres&&pres.cbBtnOut))" in deck)
    # or in the output's top left corner (Code > Run on output), in a
    # column of its own beside what it printed
    assert "    return onOut?cbOutRun(p,a):p;" in deck
    assert "    p.insertBefore(cbOutBtn(a),p.firstChild);" in deck
    assert "    b.className='an-code-run an-code-onout';" in deck
    assert "function cbRunnable(a){return cbExe(a)&&" in deck
    assert "var out=cbOutEl(a,editing,hold);" in deck
    assert "if(e.key==='Enter'&&e.shiftKey&&!e.altKey&&cbRunnable(a)){" in deck
    assert "CB_RUN_LIMIT=10000" in deck


# -- shared variables, Run all, Restart, the .pptx --------------------

def test_python_shares_a_namespace_and_restart_empties_it():
    env: dict = {}
    exec(_py_runner(), env)
    run, reset = env["_jv_run"], env["_jv_reset"]
    assert json.loads(run("x = 21", "deck:a"))[0]
    assert json.loads(run("x * 2", "deck:a")) == [True, "42\n", [], [], []]
    # another presentation has its own
    ok, out, _figs = json.loads(run("x", "deck:b"))[:3]
    assert not ok and "NameError" in out
    # no namespace means a fresh one for every run
    assert not json.loads(run("x", ""))[0]
    reset("deck:a")
    assert not json.loads(run("x", "deck:a"))[0]


def test_a_shared_python_namespace_still_has_no_keyboard():
    env: dict = {}
    exec(_py_runner(), env)
    run = env["_jv_run"]
    run("input = print", "deck:a")
    ok, out, _figs = json.loads(run("input('x')", "deck:a"))[:3]
    assert not ok and "no keyboard" in out


@NO_JS
def test_a_shared_javascript_run_keeps_top_level_let_const_and_class():
    r = _js("console.log(JSON.stringify(["
            "cbJsHoist('let a = 1'),cbJsHoist('const {b, c} = o'),"
            "cbJsHoist('class P {'),cbJsHoist('  let inner = 2'),"
            "cbJsHoist('letter = 3')]));")
    assert r == ["var a = 1", "var {b, c} = o", "var P = class P {",
                 "  let inner = 2", "letter = 3"]


@NO_JS
def test_the_shared_javascript_worker_remembers_between_runs():
    """Two messages to one worker with a namespace: the second reads what
    the first declared with const."""
    r = _js("var said=[],me={console:{},postMessage:function(m){"
            "if(m.type==='done'){said.push(m.out);"
            "if(said.length===2) console.log(JSON.stringify(said));}}};"
            "new Function('self',cbWorkerSrc('javascript'))(me);"
            "me.onmessage({data:{id:1,src:'const n = 6',ns:'deck:a'}});"
            "setTimeout(function(){"
            "me.onmessage({data:{id:2,src:'n * 7',ns:'deck:a'}});},0);")
    assert r == ["", "42\n"]


def test_run_all_goes_in_reading_order_and_is_one_undo_step():
    src = _part()
    # slide by slide, and on a slide from the top, then from the left
    assert "return ((+p.y||0)-(+q.y||0))||((+p.x||0)-(+q.x||0));" in src
    # each box quietly, then one markDirty for them all
    assert "return cbExec(a,'all').then(function(r){" in src
    assert "      if(ran) markDirty();   /* one undo step" in src
    # it stops at the first error, as a notebook's Run all does
    assert "if(!r.ok) failed=slideNo(e.si);" in src


def test_the_pptx_runs_every_box_first():
    exp = assets.load("js/deck/60-saving-and-export.js")
    assert ("return cbRunAllForExport().then(asNow(function(){return "
            "pptxOriginals();}))") in exp


def test_sharing_is_one_switch_kept_with_the_deck():
    src = _part()
    assert "return (pres&&pres.cbIso)?'':'deck:'+(cbNsNames[nm]||nm);" in src
    deck = assets.deck_js()
    assert "    if(p.cbIso) out.cbIso=1;" in deck
    assert "      cbIso:pres.cbIso||0," in deck
    html = assets.deck_html()
    for cid in ("cb-runall", "cb-restart", "cb-share"):
        assert f'id="{cid}"' in html, cid


# -- packages and plots -------------------------------------------------

def test_a_plot_comes_back_as_a_picture_and_the_figure_is_closed():
    pytest.importorskip("matplotlib")
    env: dict = {}
    exec(_py_runner(), env)
    ok, out, figs = json.loads(env["_jv_run"](
        "import matplotlib.pyplot as plt\n"
        "plt.plot([1, 3, 2])\nplt.title('hi')\nplt.show()"))[:3]
    assert ok
    # plt.show() under Agg says nothing, in either matplotlib's words
    assert "UserWarning" not in out and "cannot show" not in out
    import warnings
    for said in ("FigureCanvasAgg is non-interactive, and thus cannot be "
                 "shown",
                 "Matplotlib is currently using agg, which is a non-GUI "
                 "backend, so cannot show the figure."):
        with warnings.catch_warnings(record=True) as caught:
            exec(_py_runner(), {})
            warnings.warn(said, UserWarning, stacklevel=1)
        assert not caught, said
    assert len(figs) == 1
    png = base64.b64decode(figs[0]["png"])
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert figs[0]["w"] > 100 and figs[0]["h"] > 100
    # drawn once: the next run does not draw it again
    ok, out, figs = json.loads(env["_jv_run"]("1"))[:3]
    assert figs == []


def test_a_plotting_call_does_not_print_what_it_gives_back():
    """``plt.bar(...)`` on the last line gives back the bars: the picture
    says it. Anything that is not a drawing is still shown."""
    pytest.importorskip("matplotlib")
    env: dict = {}
    exec(_py_runner(), env)

    def run(last):
        return json.loads(env["_jv_run"](
            "import matplotlib, matplotlib.pyplot as plt\n" + last))[:3]

    for last in ("plt.bar([1, 2], [3, 4])", "plt.plot([1, 2])",
                 "plt.hist([1, 2, 2])", "plt.subplots(1, 2)[1]",
                 "plt.gca()"):
        ok, out, figs = run(last)
        assert (ok, out, len(figs)) == (True, "", 1), last
    ok, out, figs = run("bars = plt.bar([1], [3])\n[1, 2]")
    assert (ok, out, len(figs)) == (True, "[1, 2]\n", 1)
    # with no plot, what it gives back is all there is
    ok, out, figs = run("matplotlib.lines.Line2D([0], [1])")
    assert ok and "Line2D" in out and figs == []


def test_missing_imports_are_named_only_where_pyodide_can_say():
    """Outside Pyodide there is no find_imports: nothing is named, and
    nothing breaks"""
    env: dict = {}
    exec(_py_runner(), env)
    assert env["_jv_missing"]("import numpy") == "[]"


def test_plots_ride_in_the_media_store_and_every_save():
    src = _part()
    assert "var p=pic('data:image/png;base64,'+f.png);" in src
    assert "mediaPut(k,{src:src,mime:'image/png',name:'plot.png'});" in src
    assert "if(img.length) o.img=img;" in src
    media = assets.load("js/deck/49-media.js")
    assert "if(a.k==='code'&&a.out&&Array.isArray(a.out.img))" in media
    # the embed, the warm-up, a page about to be written with them in it
    # and the missing count all go through it
    assert media.count("mediaKeysOf(a).forEach(function(k){") == 4
    # Python's run has the longer limit; JavaScript's stays
    assert "  var CB_PY_LIMIT=30000;" in src


# -- Run the code on a click, and Edit in Present ----------------------

def test_a_tool_in_hand_draws_from_the_output():
    """a press on what the code printed selects its words and never moves
    the box; with a tool in hand it is the tool's, or an arrow could not
    start on the output"""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    code = lift_fn(assets.deck_js(), "cbOutKeep") + """
      var on={},p={addEventListener:function(k,f){on[k]=f;}},tool='select';
      cbOutKeep(p);
      function press(k){var held=false;
        on[k]({stopPropagation:function(){held=true;}});return held;}
      var out=[press('mousedown'),press('click')];
      tool='arrow';out.push(press('mousedown'),press('click'));
      console.log(JSON.stringify(out));"""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "run.js"
        f.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(f)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, True, False, False]


def test_run_the_code_is_a_focus_only_a_code_box_may_have():
    deck = assets.deck_js()
    assert "    ['run','Run the code'," in deck
    assert "      if(f.fx==='run'&&a.k!=='code') return;" in deck
    # and only a box that runs is given it, or offers it
    assert "      if(id==='run'&&!cbExe(a)) return;" in deck
    assert ("        :t.id==='run'&&(!!part||!V.idxs.some(function(i){\n"
            "          return cbExe(s.annots[i]);}));") in deck
    # painting it runs the code, once an arrival
    assert "      if(q.f.fx==='run') cbShowRun(q.a);});" in deck
    src = _part()
    assert "    var at=cur+':'+revealCount;" in src
    assert "    if(cbShowRan.get(a)===at) return;" in src
    html = assets.deck_html()
    assert 'id="cb-runclick"' in html


def test_the_output_waits_for_its_click_in_the_show_only():
    deck = assets.deck_js()
    assert "    if(!f||mode!=='view'||printAll) return true;" in deck
    assert "    var out=cbOutEl(a,editing,hold);" in deck
    # when held back, the output is nothing, or Run alone on its row
    assert "    if(hold) return none();" in deck


def test_edit_in_present_is_one_switch_kept_with_the_deck():
    deck = assets.deck_js()
    assert "    if(p.cbLive) out.cbLive=1;" in deck
    assert "      cbLive:pres.cbLive||0," in deck
    assert ("    var may=mode==='edit'||(mode==='view'&&!printAll&&"
            "!!(pres&&pres.cbLive));") in deck
    # Escape in the box while presenting is the box's, where it can be, and
    # a slider's on the slide
    assert ("      if(!t||!t.closest||!t.closest('.an-code-ta,.an-kn'))"
            " return;") in deck
    css = assets.load("css/deck.css")
    assert ".an-code.an-code-live{pointer-events:auto;cursor:text;}" in css


# -- a data folder -----------------------------------------------------

@NO_JS
def test_a_data_folder_sends_only_what_changed():
    r = _js("var a=cbDataDiff(null,[{p:'x.csv',size:3,mod:1},"
            "{p:'d/y.txt',size:5,mod:2}]);"
            "var b=cbDataDiff(a.seen,[{p:'x.csv',size:3,mod:1},"
            "{p:'d/y.txt',size:6,mod:9},{p:'z',size:1,mod:1}]);"
            "var c=cbDataDiff(b.seen,[{p:'z',size:1,mod:1}]);"
            "var e=cbDataDiff(c.seen,[{p:'z',size:1,mod:1}]);"
            "console.log(JSON.stringify([a,b,c,e].map(function(d){"
            "return [d.reset,d.put,d.del];})));")
    # the first time everything goes, into a clean folder
    assert r[0] == [True, ["x.csv", "d/y.txt"], []]
    # then only a file saved over and a new one
    assert r[1] == [False, ["d/y.txt", "z"], []]
    # a file gone from disk goes from Python's copy
    assert r[2] == [False, [], ["x.csv", "d/y.txt"]]
    # and nothing changed is nothing sent
    assert r[3] == [False, [], []]


@NO_JS
def test_a_data_folder_leaves_clutter_and_stops_at_the_cap():
    r = _js("CB_DATA_MAX_FILES=2;"
            "var c=cbDataCap([{p:'b',size:1},{p:'a',size:1},{p:'c',size:1}]);"
            "console.log(JSON.stringify([c.list.map(function(f){return f.p;}),"
            "c.cut,cbDataSkip('.git/HEAD'),cbDataSkip('a/__pycache__/m.pyc'),"
            "cbDataSkip('node_modules/x'),cbDataSkip('data/sales.csv')]));")
    assert r == [["a", "b"], 1, True, True, True, False]


@NO_JS
def test_the_worker_writes_the_folder_and_works_in_it():
    """cbPyData as the worker runs it, on a small in-memory stand-in for
    Pyodide's FS (Emscripten's calls, the ones it uses)."""
    fake_fs = (
        "var T={'/':{d:1},'/home/pyodide':{d:1}},cwd='/home/pyodide';"
        "function par(p){return p.slice(0,p.lastIndexOf('/'))||'/';}"
        "var FS={stat:function(p){if(!T[p]) throw new Error('ENOENT');"
        "return {mode:T[p].d?1:0};},isDir:function(m){return m===1;},"
        "readdir:function(p){return ['.','..'].concat(Object.keys(T).filter("
        "function(k){return k!==p&&par(k)===p;}).map(function(k){"
        "return k.slice(p.length+1);}));},"
        "rmdir:function(p){delete T[p];},unlink:function(p){"
        "if(!T[p]) throw new Error('ENOENT');delete T[p];},"
        "mkdirTree:function(p){var s='';p.split('/').filter(Boolean)"
        ".forEach(function(n){s+='/'+n;if(!T[s]) T[s]={d:1};});},"
        "writeFile:function(p,u){T[p]={t:String.fromCharCode.apply(null,u)};},"
        "chdir:function(p){cwd=p;}};"
        "function b(s){return new Uint8Array(s.split('').map(function(c){"
        "return c.charCodeAt(0);})).buffer;}"
        "function files(){return Object.keys(T).filter(function(k){"
        "return T[k].t!=null;}).sort().map(function(k){return k+'='+T[k].t;});}"
        "var said=[];")
    r = _js(fake_fs
            + "cbPyData({FS:FS},{root:'/data',home:'/home/pyodide',reset:true,"
            "put:[{p:'a.csv',b:b('1,2')},{p:'d/e.txt',b:b('hi')}],del:[]});"
            "said.push([files(),cwd]);"
            "cbPyData({FS:FS},{root:'/data',put:[{p:'a.csv',b:b('3,4')}],"
            "del:['d/e.txt']});"
            "said.push([files(),cwd]);"
            "cbPyData({FS:FS},{root:'/data',home:'/home/pyodide',off:true});"
            "said.push([files(),cwd,!!T['/data']]);"
            "console.log(JSON.stringify(said));")
    assert r[0] == [["/data/a.csv=1,2", "/data/d/e.txt=hi"], "/data"]
    assert r[1] == [["/data/a.csv=3,4"], "/data"]
    # unlinked: the copy goes and the code works where it did before
    assert r[2] == [[], "/home/pyodide", False]


def test_the_data_folder_is_read_on_the_page_and_never_kept_in_the_deck():
    src = _part()
    # the worker gets it with Python, and puts it in place before the run
    # (after the file relay, which runs first)
    assert r"+cbPyData+'\n'+cbPyDataOut+'\n('+cbPyWorker+')('" in src
    assert "try{cbPyData(f.py,job.data);}" in src
    # Python's runs only, in the order asked for, after the folder is read
    assert "},lang==='python'?cbDataPrep:null);" in src
    assert "var line=(R.line[key]||Promise.resolve()).then(function(){" in src
    # the bytes are handed on, page to frame to worker
    assert "ws[key].postMessage(job,(job.data&&job.data.put||[]).map(" in src
    # the link is the browser's, in IndexedDB; the deck has name and id
    assert "idbPut('cbdir:'+id,h)" in src
    assert "showDirectoryPicker({id:'junoview-data',mode:'read'})" in src
    assert "inp.setAttribute('webkitdirectory','');" in src
    deck = assets.deck_js()
    assert "      out.cbDir={id:p.cbDir.id,name:String(p.cbDir.name||'')};" in deck
    assert "      cbDir:pres.cbDir||null," in deck
    # the presentation's, on the Code tab with nothing selected
    assert "#cb-data" not in deck[deck.index("var FMT_MANUAL="):
                               deck.index("function fmtAllIds(")]
    assert "if(dd) dd.addEventListener('click',cbDataDoor);" in deck
    html = assets.deck_html()
    # a full-size tile, beside Scripts
    assert 'id="cb-data"' in html
    assert "</i><span>Data folder</span></button>" in html


# -- R, through webR ---------------------------------------------------

@NO_JS
def test_the_r_worker_parses_and_carries_its_runner():
    r = _js("var src=cbWorkerSrc('r');new Function('self',src);"
            "console.log(JSON.stringify([src.indexOf(CB_R_BASE)>=0,"
            "src.indexOf('.jv_run <- function(src, ns) {')>=0,"
            "cbLimit('r')===CB_PY_LIMIT,cbBig('r'),!cbBig('javascript')]));")
    assert r == [True, True, True, True, True]


def test_r_runs_in_the_same_sandbox_from_a_pinned_webr():
    src = _part()
    assert "var CB_R_BASE='https://webr.r-wasm.org/v0.5.9/';" in src
    assert "var CB_RUNS={python:'Python',javascript:'JavaScript',r:'R'};" in src
    # the opaque origin is not a base URL webR can use; a placeholder is
    assert "origin:'https://junoview.invalid'}});" in src
    assert "channelType:m.ChannelType.PostMessage});" in src
    # what library() names is installed first, from webR's repository
    assert "try{await R.installPackages(miss,{quiet:true});}" in src
    # the runner's lines carry no backslash or apostrophe
    body = _between("var CB_R_RUNNER=[", "].join")
    lines = re.findall(r"^    '(.*)',$", body, re.M)
    assert lines and not any("\\" in ln or "'" in ln for ln in lines)
    notices = assets.load("html/third-party-notices.html")
    assert "<h2>webR 0.5.9</h2>" in notices


def test_a_print_without_end_does_not_fill_the_memory():
    env: dict = {}
    exec(_py_runner(), env)
    out = env["_JvOut"]()
    for _ in range(12):
        assert out.write("a" * 100_000) == 100_000
    assert len(out.getvalue()) == 1_000_000
