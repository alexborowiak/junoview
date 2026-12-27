"""Symbols in Office's own fonts arrive as the characters they look like.

PowerPoint and Word write a symbol put in from Symbol or Wingdings (an arrow
typed as ``-->`` among them) as its place in that font, which shows as an
empty box without the font.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import pptx_fixture as fx
from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.symbol_fonts import symbol, symbol_words


def _r(words, props=""):
    return f'<a:r><a:rPr lang="en-US" sz="2400">{props}</a:rPr><a:t>{words}</a:t></a:r>'


def _face(tag, font):
    return f'<a:{tag} typeface="{font}" pitchFamily="2" charset="2"/>'


def _slide(paras):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {fx.NS}>'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/>'
            '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>' + "".join(
                fx._sp(i + 2, f"Text {i}", 500000, 400000 * (i + 1), 6000000, 380000,
                       f"<p:txBody><a:bodyPr/><a:lstStyle/>{p}</p:txBody>")
                for i, p in enumerate(paras)) + "</p:spTree></p:cSld></p:sld>")


@pytest.fixture
def items(monkeypatch, tmp_path):
    def go(*paras, notes=""):
        monkeypatch.setattr(fx, "SLIDE1", _slide(paras))
        if notes:
            was = fx._run("Remember to mention the 1997 event.")
            assert was in fx.NOTES1
            monkeypatch.setattr(fx, "NOTES1", fx.NOTES1.replace(was, notes))
        s = read_pptx(fx.build(tmp_path / "s.pptx").read_bytes(), "s.pptx")[
            "spec"]["slides"][0]
        return s["items"], s.get("notes", "")
    return go


def test_symbols_in_a_slides_words(items):
    got, _ = items(
        "<a:p>" + _r("5 ") + _r("\uf06d", _face("sym", "Symbol")) + _r("m \uf0e0 ",
        _face("sym", "Wingdings")) + _r("next") + "</a:p>",
        # words set in the font: the letters at those places, and the runs
        # beside them in the font they had
        "<a:p>" + _r("abD", _face("latin", "Symbol")) + _r(" plain",
        _face("latin", "Georgia")) + "</a:p>",
        # one neither font names, and a private letter of another font
        "<a:p>" + _r("\uf0f9", _face("sym", "Wingdings"))
        + _r("\uf0e0", _face("latin", "Icons")) + "</a:p>")
    assert [it["text"] for it in got] == ["5 μm → next", "αβΔ plain", "\uf0f9\uf0e0"]
    runs = got[1]["paras"][0]["runs"]
    assert [r["font"] for r in runs] == ["", "Georgia"]


def test_symbols_and_line_breaks_in_the_notes(items):
    _, notes = items("<a:p>" + _r("x") + "</a:p>", notes=_r("Say this ")
                     + _r("\uf0e0", _face("sym", "Wingdings")) + "<a:br/>"
                     + _r("then that"))
    assert notes == "Say this →\nthen that"


def test_the_bullets_of_powerpoints_gallery(items):
    def bullet(char, font="Wingdings"):
        return (f'<a:p><a:pPr marL="342900" indent="-342900">'
                f'<a:buFont typeface="{font}"/><a:buChar char="{char}"/></a:pPr>'
                + _r("words") + "</a:p>")
    got, _ = items(bullet("•", "Arial") + bullet("o", "Courier New") + bullet("§")
                   + bullet("q") + bullet("v") + bullet("Ø") + bullet("ü")
                   + bullet("à") + bullet("è") + bullet("o"))
    assert [p["lkind"] for p in got[0]["paras"]] == [
        "bullet", "circle", "square", "square", "bullet", "arrow", "check",
        "arrow", "arrow", "square"]


def test_both_readers_have_the_same_letters():
    assert symbol("Symbol", 0xF061) == "α" and symbol("wingdings ", 0xE0) == "→"
    assert symbol("Wingdings", 0x83) == "③" and symbol("Wingdings", 0x8C) == "❶"
    assert symbol_words("as it is", "Arial", "Wingdings") == "as it is"
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    js = assets.load("js/deck/57s2-word-styles.js")
    run = "\n".join([lift_var(js, v) for v in ("DXI_SYM", "DXI_WING", "DXI_RING")]
                    + [lift_fn(js, "dxiSym")]) + """
      console.log(JSON.stringify(['Symbol','Wingdings'].map(f=>
        Array.from({length:256},(_,i)=>dxiSym(f,i)))));"""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "run.js"
        f.write_text(run, encoding="utf-8")
        r = subprocess.run(eng[0] + [str(f)], capture_output=True, text=True,
                           encoding="utf-8", env=eng[1], timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    theirs = json.loads(r.stdout.strip().splitlines()[-1])
    assert theirs == [[symbol(f, i) for i in range(256)]
                      for f in ("Symbol", "Wingdings")]
