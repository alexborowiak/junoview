"""What a .pptx cannot carry of the animations is said, and what it can is
sent.

Looping motions, focuses, Highlight-only builds and Typewriter are
reported as lost, and a Highlight-only box must not be left as a bullet
build with its words missing until clicked. A bullet-by-bullet build is
written with the writer's paragraph build reading `by` and `paras`.
"""

from __future__ import annotations

import io
import zipfile

import pytest

from helpers_js import build_pptx, js_engine
from junoview import assets

JS = assets.load("js/deck/60-saving-and-export.js")


def test_the_losses_name_every_animation_the_writer_drops():
    body = JS.split("  function pptxLosses(")[1].split("\n  function ")[0]
    # an effect PowerPoint has no twin of is named with what it gets instead
    assert "var q=on?fxPptx(a,!!out):null;" in body
    for words in ("as the nearest PowerPoint has (",
                  "looping motion", "lit up or moved in on (left out: ",
                  "the words are there from the start, without the "
                  "highlight", "bullet by bullet, without the highlight"):
        assert words in body, words


def test_a_highlight_only_box_leaves_with_no_entrance():
    items = JS.split("var hlOnly=")[1].split("if(a.link&&")[0]
    assert "a.anim&&a.k==='text'&&a.anim.hl===1;" in items
    assert "if(a.anim&&!hlOnly){" in items
    assert "items[pq].animBy='para';" in items


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_bullet_build_is_powerpoints_paragraph_build():
    paras = [{"runs": [{"t": w}]} for w in ("One", "Two", "Three")]
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        {"bg": "#ffffff", "items": [
            {"t": "text", "x": 10, "y": 10, "w": 60, "text": "One\nTwo\nThree",
             "paras": paras, "sizePct": 4, "animStep": 0,
             "animType": "fade", "animBy": "para"},
            {"t": "rect", "x": 60, "y": 60, "w": 20, "h": 20,
             "fill": "#ff0000", "animStep": 3, "animType": "appear"}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert 'build="p"' in xml
    # one click a paragraph, then the shape: four clicks in all
    for p in range(3):
        assert f'<p:pRg st="{p}" end="{p}"/>' in xml, p
    assert xml.count('nodeType="clickEffect"') == 4
