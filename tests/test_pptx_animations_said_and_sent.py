"""What a .pptx cannot carry of the animations is said, and what it can is
sent.

Looping motions, focuses, Highlight-only builds and Typewriter are
reported as lost, and a Highlight-only box must not be left as a bullet
build with its words missing until clicked. A bullet-by-bullet build is
written with the writer's paragraph build reading `by` and `paras`.
"""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, run_fn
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


def _box(words, **kw):
    """A text box of the writer's: a paragraph for each of ``words``."""
    return {"t": "text", "x": 10, "y": 10, "w": 60, "text": "\n".join(words),
            "paras": [{"runs": [{"t": w}] if w else []} for w in words],
            "sizePct": 4, "animStep": 0, "animType": "fade", **kw}


def _clicks(items):
    """What each click of a slide brings: (shape id, paragraph or None),
    with "after" in front of what comes by itself."""
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 190.5,
                          "slides": [{"bg": "#ffffff", "items": items}]})
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    out: list = []
    for eff in xml.split('presetClass="entr"')[1:]:
        node = re.search(r'nodeType="(\w+)Effect"', eff).group(1)
        who = (int(re.search(r'spid="(\d+)"', eff).group(1)),
               int(m.group(1)) if (m := re.search(r'pRg st="(\d+)"', eff))
               else None)
        if node == "click":
            out.append([who])
        else:
            out[-1].append(("after",) + who if node == "after" else who)
    return out


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_each_bullet_leaves_on_its_own_click():
    # the third bullet comes after the picture; the empty line has no click
    pic = {"t": "rect", "x": 60, "y": 60, "w": 20, "h": 20,
           "fill": "#ff0000", "animStep": 2, "animType": "appear"}
    got = _clicks([_box(["One", "Two", "", "Three"], animBy="para",
                        paraSteps=[0, 1, None, 3]), pic])
    assert got == [[(2, 0)], [(2, 1)], [(3, None)], [(2, 3)]]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_boxs_wait_is_for_its_first_bullet():
    first = _box(["Title"])
    got = _clicks([first, _box(["One", "Two"], animBy="para", animStep=1,
                               after=2, paraSteps=[1, 2])])
    assert got == [[(2, None), ("after", 3, 0)], [(3, 1)]]


def test_a_paragraphs_click_is_its_first_pieces():
    src = ("function go(a,m,ps){function pieceSteps(m,a){"
           "return a.at.map(function(o){return m.map[o];});}\n"
           + lift_fn(JS, "pptxParaSteps") + "\nreturn pptxParaSteps(a,m,ps);}")
    one = {"runs": [{"t": "a"}]}
    two = {"runs": [{"t": "a"}, {"t": "", "br": 1}, {"t": "b"}]}
    maths = {"runs": [{"om": "<m:r/>", "t": ""}]}
    empty = {"runs": [{"t": " "}]}
    m = {"0": 0, "1": 1, "2": 2, "3": 5}
    got = run_fn(src, "go", [
        [{"at": [0, 1, 3]}, m, [one, empty, one, one]],
        # a line break in a paragraph is a piece of its own in the show
        [{"at": [0, 1, 2]}, m, [two, maths]],
        # more paragraphs than pieces stay with the last
        [{"at": [1]}, m, [one, one]],
        [{"at": [1]}, m, [empty, empty]],
    ])
    if got is None:
        pytest.skip("no JS engine")
    assert got == [[0, None, 1, 5], [0, 2], [1, 1], [1, None]]
