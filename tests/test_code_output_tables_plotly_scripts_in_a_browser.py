"""A code box imports the presentation's script, shows a pandas table as a
table, and a Plotly figure comes back as a picture drawn in the runner's
sandbox, in Chromium with the real Pyodide.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``); it downloads Pyodide, pandas and
Plotly (skipped when they cannot be reached).
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_data_folder_in_a_browser import PICKER, browser  # noqa: F401

TABLE = ("import helpers\nimport pandas as pd\n"
         "print(helpers.twice(21))\n"
         "pd.DataFrame({'a': [1, 2], 'b': [0.5, 0.25]})")
PLOT = ("import plotly.graph_objects as go\n"
        "fig = go.Figure(go.Bar(y=[1, 3, 2]))\nfig.show()")


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 5, "y": 5, "w": 42, "lang": "python", "run": 1,
         "text": TABLE},
        {"k": "code", "x": 52, "y": 5, "w": 42, "lang": "python", "run": 1,
         "text": PLOT}]}]
    deck = {"name": "talk", "slides": slides, "scripts": [
        {"id": "sc1", "name": "helpers.py",
         "text": "def twice(x):\n    return 2 * x\n", "init": 0}]}
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck]), "open": [],
         "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script(PICKER)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    try:
        yield pg
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _run(pg, n):
    b = pg.evaluate(f"""(()=>{{const r=document.querySelectorAll(
      '.annot-layer .an-code .an-code-pre')[{n}].getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}})()""")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)
    pg.click("#cb-run")
    pg.wait_for_timeout(300)
    pg.wait_for_function(f"""(()=>{{const c=document.querySelectorAll(
      '.annot-layer .an-code')[{n}],o=c&&c.querySelector('.an-code-out');
      return !!o&&!o.classList.contains('busy')}})()""", timeout=240000)
    out = pg.evaluate(f"""(()=>{{const o=document.querySelectorAll(
      '.annot-layer .an-code')[{n}].querySelector('.an-code-out');
      return o.innerText}})()""")
    if "did not start" in out or "could not load" in out:
        pytest.skip("Pyodide could not be downloaded here: " + out)
    return out


def test_a_script_imports_and_a_dataframe_is_a_table(app):
    pg = app
    out = _run(pg, 0)
    assert "42" in out, out
    cells = pg.evaluate("""[...document.querySelectorAll(
      '.annot-layer .an-code')[0].querySelectorAll('.an-code-table tr')]
      .map(r=>[...r.children].map(c=>c.textContent))""")
    assert cells == [["", "a", "b"], ["0", "1", "0.5"], ["1", "2", "0.25"]], cells
    # ...and drawn: the box's label tab is .an-code-tab, hidden unless
    # selected, so a table wearing that name was there and never seen
    seen = pg.evaluate("""(()=>{const t=document.querySelectorAll(
      '.annot-layer .an-code')[0].querySelector('.an-code-table');
      return t.getBoundingClientRect().height})()""")
    assert seen > 30, seen


def test_a_plotly_figure_comes_back_as_a_picture(app):
    pg = app
    out = _run(pg, 1)
    if ("Could not install plotly" in out or "Could not reach PyPI" in out
            or "plotly could not be downloaded" in out
            or "No internet connection" in out
            or "plotly was not found" in out
            or "plotly does not work" in out):
        pytest.skip("Plotly could not be installed here: " + out)
    if "Plotly could not be loaded" in out:
        pytest.skip("plotly.js could not be fetched here: " + out)
    pg.wait_for_timeout(500)
    got = pg.evaluate("""(()=>{const im=document.querySelectorAll(
      '.annot-layer .an-code')[1].querySelector('img.an-code-fig');
      return im?[im.naturalWidth,im.naturalHeight]:null})()""")
    assert got and got[0] == 1080 and got[1] == 675, (got, out)
