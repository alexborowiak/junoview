"""A collected cell with no `title` is still called what it is.

A collection whose cells carry no `title` is valid: the format lists the key
and never requires it (DECK-FORMAT.md), and a script or a hand-edited project
file writes it that way. Every surface reads a cell's title through one
function (colCellTitle), so each box's head, outline row and aria-label, and
the slides Make as presentation builds from it, say what the notebook calls
the cell rather than "Cell". A real Collect stores the title, and Make as
collection takes one from the kept copy or the notebook (64b).

Driven live (the app server, a canvas collection of the climate notebook's 27
cells without titles and 3 notes): each box and outline row says what the
notebook calls it.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_a_cell_without_a_title_takes_its_copys_then_its_notebooks():
    deck = assets.deck_js()
    out = _run("\n".join([
        # the kept copies (EMBED) and the open notebook's items
        "var EMB={'nb::a':{title:'From the copy'},'nb::b':{title:''}};",
        "var ITEMS={'nb::a':{title:'From the notebook'},"
        "'nb::b':{title:'Only the notebook'}};",
        "function embFor(r){return EMB[r]||null;}",
        "function resolveRef(r){return ITEMS[r]||null;}",
        lift_fn(deck, "colCellTitle"), lift_fn(deck, "colTitleOf"),
        # a text box or a shape is titled by 64d
        lift_fn(deck, "colIsFurn"), lift_fn(deck, "colFurnTitle"),
        lift_fn(deck, "cpsPlain"), lift_fn(deck, "cpsNoteParts"),
        lift_fn(deck, "cpsTitle"),
        "function c(ref,t){var o={id:'x',k:'cell',ref:ref};"
        "if(t!=null) o.title=t;return o;}",
        "console.log(JSON.stringify({",
        "  own:colTitleOf(c('nb::a','Mine')),",
        "  copy:colTitleOf(c('nb::a')),",
        "  blank:colTitleOf(c('nb::a','  ')),",
        "  notebook:colTitleOf(c('nb::b')),",
        "  nothing:colTitleOf(c('nb::zz')),",
        "  nav:colTitleOf(c('nb::b'),true),",
        "  slide:cpsTitle(c('nb::a')),",
        "  noteSlide:cpsTitle({k:'note',md:'# Heading\\n\\nwords'}),",
        "  note:colTitleOf({k:'note',md:'# A note\\nwords'})}));",
    ]))
    assert out["own"] == "Mine"
    assert out["copy"] == "From the copy"        # what the box shows
    assert out["blank"] == "From the copy"
    assert out["notebook"] == "Only the notebook"
    assert out["nothing"] == "Cell"              # nothing to go by
    assert out["nav"] == "Only the notebook"     # the outline's row
    assert out["slide"] == "From the copy"       # Make as presentation
    assert out["noteSlide"] == "Heading" and out["note"] == "A note"


def test_every_surface_reads_a_cells_title_through_it():
    col = assets.load("js/deck/64-collections.js")
    cps = assets.load("js/deck/64b-collection-slides.js")
    assert "return colCellTitle(it)||'Cell';" in lift_fn(col, "colTitleOf")
    assert "colCellTitle(it)" in lift_fn(cps, "cpsTitle")
    sec = lift_fn(cps, "cpsSection")
    assert sec.count("colCellTitle(it)") == 2
    # no surface reads a collected cell's title on its own any more
    for fn in ("cpsTitle", "cpsSection"):
        assert not re.search(r"\bit\.title\b", lift_fn(cps, fn)), fn
