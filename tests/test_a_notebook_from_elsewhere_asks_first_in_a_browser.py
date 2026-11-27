# ruff: noqa: F811
"""A notebook from elsewhere asks before its figures' scripts run.

Opened from an address (or GitHub) or dropped in, a notebook's figures with a
script or a frame of their own are shown without them, each saying its
script has not run, under a bar that says where the notebook came from. The
bar's button runs them at once, and the choice is remembered so that notebook
is not asked about again. A notebook from the user's own files runs as usual.
Once run, Create slides and the slide's print have the drawn figure.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import functools
import http.server
import json
import threading

import pytest

from app_browser_helpers import app, chromium

DRAW = ("<div id=\"nbfig\" style=\"height:120px\">blank</div><script>"
        "document.getElementById('nbfig').textContent='drawn by its script';"
        "window.__nbRan=(window.__nbRan||0)+1;</script>"
        "<img src=\"x\" onerror=\"window.__nbBad=1\">")
FRAME = "<iframe srcdoc=\"<p>a frame</p>\" width=\"200\" height=\"60\"></iframe>"


def _code(cid, src, html_out):
    return {"cell_type": "code", "execution_count": 1, "metadata": {},
            "id": cid, "source": src,
            "outputs": [{"output_type": "display_data", "metadata": {},
                         "data": {"text/html": html_out}}]}


NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "metadata": {}, "id": "m0",
     "source": "# A notebook from elsewhere"},
    _code("c1", "#| id: live\n#| display: figure\n#| title: Live figure\n"
          "show()", DRAW),
    _code("c2", "#| id: frame\n#| title: A frame\nframe()", FRAME),
    _code("c3", "#| id: table\ntable()",
          "<table class=\"dataframe\"><tr><th>a</th></tr><tr><td>1</td></tr>"
          "</table>")]}
TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
                                    "annots": [{"k": "text", "x": 5, "y": 5,
                                                "w": 30, "text": "Hi"}]}]}
SHELL = ("()=>{const s=[...document.querySelectorAll('.nbshell')].find(x=>"
         "x.offsetParent);return s;}")
STATE = """()=>{const s=[...document.querySelectorAll('.nbshell')].find(x=>
  x.offsetParent);if(!s) return null;const bar=s.querySelector('.nb-trustbar');
  const b=bar&&bar.querySelector('.nb-trust-run');
  return {held:s.dataset.held||'',bar:bar?bar.querySelector('p').textContent:null,
    button:b?b.textContent.trim():null,icon:!!(b&&b.querySelector('svg')),
    says:s.querySelectorAll('.jv-held-says').length,
    frames:s.querySelectorAll('iframe').length,
    fig:(s.querySelector('#nbfig')||{}).textContent||null,
    ran:window.__nbRan||0,bad:window.__nbBad||0};}"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("elsewhere")
    (d / "elsewhere.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    h = functools.partial(http.server.SimpleHTTPRequestHandler,
                          directory=str(d))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/elsewhere.ipynb"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _open(pg, path):
    pg.evaluate("p=>SemApp.openPath(p)", path)
    pg.wait_for_function("""p=>[...document.querySelectorAll('.nbshell')]
      .some(s=>s.offsetParent&&s.querySelector('.card'))""", arg=path,
                         timeout=30000)
    pg.wait_for_timeout(1200)


def test_from_an_address_it_asks_and_then_runs_in_place(browser, tmp_path,
                                                        site):
    with app(browser, tmp_path, [TALK]) as pg:
        _open(pg, site)
        st = pg.evaluate(STATE)
        assert st["held"] == site
        assert st["bar"].startswith("This notebook came from " + site)
        assert "have not run" in st["bar"]
        assert st["button"] == ("Run the scripts in this notebook’s "
                                "figures") and st["icon"]
        # nothing of theirs has run, nothing has been framed
        assert st["says"] == 2 and st["frames"] == 0
        assert st["ran"] == 0 and st["bad"] == 0 and st["fig"] == "blank"
        pg.screenshot(path=str(tmp_path / "asks.png"))
        pg.evaluate("""()=>[...document.querySelectorAll('.nbshell')].find(x=>
          x.offsetParent).querySelector('.nb-trust-run').click()""")
        pg.wait_for_function("window.__nbRan===1", timeout=10000)
        st = pg.evaluate(STATE)
        assert st["bar"] is None and st["says"] == 0 and st["frames"] == 1
        assert st["fig"] == "drawn by its script"
        # Create slides has the drawn figure, and so does the slide's print
        pg.evaluate("document.getElementById('doc-autoslides').click()")
        pg.wait_for_selector("#auto-slides-create", state="visible",
                             timeout=20000)
        pg.evaluate("document.getElementById('auto-slides-create').click()")
        pg.wait_for_function("document.body.classList.contains("
                             "'slide-editing')", timeout=30000)
        pg.wait_for_timeout(1500)
        got = pg.evaluate("""()=>{const out=[];const ps=SemApp.deckPres()
          .slides;for(let i=0;i<ps.length;i++){const r=window.SemDeckPrintRoot
          ({ents:[{s:ps[i],i:i,f:null}]});out.push([r.textContent.indexOf(
          'drawn by its script')>=0,r.querySelectorAll('.jv-held').length]);
          r.remove();}return out;}""")
        assert any(d for d, _ in got) and all(n == 0 for _, n in got), got


def test_the_yes_is_remembered(browser, tmp_path, site):
    with app(browser, tmp_path, [TALK]) as pg:
        _open(pg, site)
        pg.evaluate("""()=>[...document.querySelectorAll('.nbshell')].find(x=>
          x.offsetParent).querySelector('.nb-trust-run').click()""")
        pg.wait_for_function("window.__nbRan===1", timeout=10000)
        pg.reload()
        pg.wait_for_function("window.SemApp&&SemApp.openPath", timeout=60000)
        pg.wait_for_timeout(1500)
        # the page opens it again by itself (it was open), its figures run
        if not pg.evaluate("window.__nbRan||0"):
            _open(pg, site)
        pg.wait_for_function("window.__nbRan>=1", timeout=10000)
        st = pg.evaluate(STATE)
        assert st["bar"] is None and st["fig"] == "drawn by its script"


def test_the_owners_own_file_runs_without_asking(browser, tmp_path):
    own = tmp_path / "own"
    own.mkdir()
    (own / "mine.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    with app(browser, tmp_path, [TALK]) as pg:
        _open(pg, str(own / "mine.ipynb"))
        pg.wait_for_function("window.__nbRan===1", timeout=10000)
        st = pg.evaluate(STATE)
        assert not st["held"] and st["bar"] is None and st["frames"] == 1


def test_a_dropped_notebook_asks(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.evaluate("""t=>{const f=new File([t],'dropped.ipynb',
          {type:'application/json'});const d=new DataTransfer();d.items.add(f);
          window.dispatchEvent(new DragEvent('drop',{dataTransfer:d,
            bubbles:true,cancelable:true}));}""", json.dumps(NB))
        pg.wait_for_function("""()=>[...document.querySelectorAll('.nbshell')]
          .some(s=>s.offsetParent&&s.querySelector('.nb-trustbar'))""",
                             timeout=30000)
        st = pg.evaluate(STATE)
        assert st["held"].startswith("sha256:")
        assert st["bar"].startswith("This notebook was dropped in from a file")
        assert st["ran"] == 0 and st["frames"] == 0
