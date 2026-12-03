"""Vertical alignment in a text box.

A text box grows with its words, so it has no spare height for its words
to sit anywhere in, except the opt-in fit line `a.fh` that Shrink to fit
already used. Paragraph ▾ offers "where the words sit": Top (the growing
box), Middle or Bottom, which keep the box's current height (toggleFit's
rule) and then place the words in it. A box that keeps a height has top and
bottom handles that move that height. The .pptx writes the anchor with
noAutofit (autofit would shrink the shape round the words), and an
imported box anchored middle or bottom keeps both its anchor and its
height.

Driven: the title set to Bottom, its bottom handle dragged 66px down; the
box is 108px tall with the words at its foot (60px above, 11px below), no
overflow mark.
"""

from __future__ import annotations

import io
import zipfile

import pytest

from helpers_js import build_pptx, js_engine


def test_the_model_and_the_render(out):
    assert "if(a.va==='m'||a.va==='b') d2.classList.add('an-va-'+a.va);" in out
    # the box is border-box (core.css), so min-height is the whole box
    assert "d2.style.minHeight=a.fh+'%';" in out
    assert "0.7em - 2px" not in out
    assert ".an-item.an-text.an-va-m{align-items:center;}" in out
    assert ".an-item.an-text.an-va-b{align-items:flex-end;}" in out
    # every text box has vertical handles
    assert "if(editing){d2.appendChild(mkResize({c:'Drag to resize'}));" in out
    assert "var fh0=(a.k==='text'&&a.fh)?+a.fh:0;" in out


def test_a_plain_text_box_has_the_same_room_on_both_sides(out):
    """The fixed visible inset is not paid back on the far edge."""
    assert (".an-text.an-inset{padding:var(--in-y) var(--in-x)\n"
            "  max(0px,calc(.7em - var(--in-y))) var(--in-x);}") in out
    assert "calc(1.1em - var(--in-x))" not in out


def test_the_choice_keeps_the_height_it_has(out):
    fn = out.split("  function paraApply(v){")[1].split("\n  }\n")[0]
    # a shape keeps its height whichever
    assert ("if(vv==='t'){delete a.va;\n"
            "          if(!a.fit&&!isShapeText(a)) delete a.fh;return;}") in fn
    assert "a.fh=rr?Math.round((rr.b-rr.t+0.5)*100)/100:12;" in fn
    assert 'id="fmt-para-va"' in out


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_anchors_and_does_not_autofit():
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        {"items": [{"t": "text", "x": 10, "y": 10, "w": 60, "h": 30,
                    "text": "foot", "sizePct": 4, "va": "b"},
                   {"t": "text", "x": 10, "y": 50, "w": 60, "h": 10,
                    "text": "top", "sizePct": 4}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert '<a:bodyPr wrap="square" anchor="b"><a:noAutofit/>' in xml
    assert '<a:bodyPr wrap="square" anchor="t"><a:spAutoFit/>' in xml


def test_an_imported_anchor_keeps_its_place(out):
    # pptTextAnnot also takes the import's slide ids, for links on words
    imp = out.split("  function pptTextAnnot(it,sids){")[1].split("\n  }\n")[0]
    assert "if((it.anchor==='ctr'||it.anchor==='b')&&it.h>0){" in imp
    assert "a.va=it.anchor==='ctr'?'m':'b';a.fh=Math.round(it.h*100)/100;}" \
        in imp
    # the columns follow, so the line ends with a comma
    assert "va:(a.fh&&(a.va==='m'||a.va==='b'))?a.va:''," in out
