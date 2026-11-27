"""A collected cell with no `meta` is still what it is.

A collection whose items carry no `meta` is valid: the format lists the key
and never requires it (DECK-FORMAT.md), and a script or a hand-edited project
file writes it that way. Its Markdown cells must still be drawn. The card
needs a data-note, or the filters find no code, plot or output part and hide
it as an empty cell (filt-gone), leaving its box unplaced on the canvas. A
real Collect stores `meta`, and Make as collection reads a cell without it
from the notebook (cpsMetaOf); the card does the same.

Driven live (the app server, a canvas collection of eleven items without
`meta`): all 11 boxes are drawn, with no box over another through Text size
up and down, Arrange, Earlier, the Markdown filter folded and off and on, a
narrower window, zoom, Fit all and a reload.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var


def test_the_card_reads_a_cell_without_meta_as_the_notebook_has_it():
    deck = assets.deck_js()
    card = lift_fn(deck, "colCellCard")
    assert "var m=it.meta||cpsMetaOf(it.ref);" in card
    # ...and that is where data-note comes from
    assert "['kind','role','note','noout','labelled','ck'].forEach(" in card


def test_a_markdown_cell_without_meta_is_a_note():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    deck = assets.deck_js()
    body = "\n".join([
        "var ITEMS={'nb::md':{kind:'note',title:'Intro'},"
        "'nb::fig':{kind:'figure'},'nb::t':{kind:'transform'}};",
        "function cardEl(){return null;}",
        "function embFor(){return null;}",
        "function resolveRef(r){return ITEMS[r]||null;}",
        lift_var(deck, "CPS_KCLS"), lift_var(deck, "CPS_BADGES"),
        lift_fn(deck, "cpsMetaOf"),
        "console.log(JSON.stringify({md:cpsMetaOf('nb::md'),"
        "fig:cpsMetaOf('nb::fig'),t:cpsMetaOf('nb::t')}));",
    ])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    out = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("{")][-1])
    # the filters own a note card by its Markdown setting alone
    assert out["md"]["note"] == "1" and out["md"]["role"] == "markdown"
    assert out["fig"]["note"] == "0" and out["fig"]["role"] == "plot"
    assert out["t"]["note"] == "0"
