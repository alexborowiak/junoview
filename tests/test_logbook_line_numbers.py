"""A logbook's line numbers, the parts that need no browser: the setting as
it is stored, which number each line has, and where each one stands.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.presentations import as_presentations

FNS = ("lbLnNorm", "lbLnLines", "lbLnStarts", "lbLnHtml")

LIB = """
var LB_LN_SZ=0.8;
function lbLnBefore(key){return key==='two'?30:0;}
"""


def _run(expr: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = (LIB + "\n".join(lift_fn(src, f) for f in FNS)
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_the_setting_as_it_is_kept():
    given = [{"m": "doc", "n": 5}, {"m": "page"}, {"m": "sec", "n": 0},
             {"m": "x"}, {"m": "doc", "n": "7"}, [], None, "doc", 1]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(lbLnNorm)") == [
        {"m": "doc", "n": 5}, {"m": "page", "n": 1}, {"m": "sec", "n": 1}, None,
        {"m": "doc", "n": 7}, None, None, None, None]
    for v, want in (({"m": "page", "n": 5}, {"m": "page", "n": 5}),
                    ({"m": "doc"}, {"m": "doc", "n": 1}),
                    ({"m": "sec", "n": 900}, {"m": "sec", "n": 1}),
                    ({"m": "every"}, None), ("page", None), ([1], None)):
        got = as_presentations([{
            "name": "L", "kind": "logbook", "lbln": v,
            "slides": [{"layout": "blank", "panes": [], "annots": []}]}])
        assert got[0].get("lbln") == want, v


def test_what_is_counted_and_where_a_number_stands():
    # a heading's line, a table's two rows, a paragraph left out, a picture's
    # line, and a line on the page after
    M = {"P": [{"fs": 20}, {"tb": "t"}, {"tb": "t"}, {"nl": True},
               {"ob": True, "fs": 10}, {"fs": 10}],
         "U": [{"i": 0, "t": 0, "b": 30, "pg": 0}, {"i": 1, "t": 30, "b": 50, "pg": 0},
               {"i": 2, "t": 50, "b": 70, "pg": 0}, {"i": 3, "t": 70, "b": 84, "pg": 0},
               {"i": 4, "t": 84, "b": 184, "pg": 0}, {"i": 5, "t": 300, "b": 314,
                                                      "pg": 1}]}
    got = _run("(function(){var o=lbLnLines(" + json.dumps(M)
               + ",{font:10,pitch:300});return [o,o.total];})()")
    # on its line's baseline: lower on a heading's, at a picture's foot
    assert got == [[[19.2, 179.2], [7.7]], 3]


def test_the_number_each_page_begins_after():
    lns = "[[1,2,3],[1],null,[1,2]]"
    assert _run(f"lbLnStarts({lns},{{m:'sec'}},'one')") == [0, 3, 4, 4]
    assert _run(f"lbLnStarts({lns},{{m:'doc'}},'two')") == [30, 33, 34, 34]
    assert _run(f"lbLnStarts({lns},{{m:'page'}},'two')") == [0, 0, 0, 0]
    assert _run("lbLnHtml([5,9,13],3,1)") == (
        '<i style="top:5px">4</i><i style="top:9px">5</i><i style="top:13px">6</i>')
    assert _run("lbLnHtml([5,9,13],3,5)") == '<i style="top:9px">5</i>'


def test_kept_undone_and_read_everywhere():
    dk = assets.load("js/deck/10-decks.js")
    assert "if(lln) out.lbln=lln;" in dk and "lbln:pres.lbln||undefined," in dk
    assert "'lbln','lbhn','lbtrack','lbfont','lbsp'].forEach" in dk
    notes = assets.load("js/deck/20-notes-and-tables.js")
    for bit in ("if(p.nl) s+=' data-nl=\"1\"';", "put('data-nl',p.nl?1:'');",
                "if(e.getAttribute('data-nl')==='1') at.nl=1;",
                "&&!p.nw&&!p.nl&&!p.ph&&!p.dc"):
        assert bit in notes, bit
    assert "p[data-nw],p[data-nl]," in assets.load("js/deck/15-annotations.js")
