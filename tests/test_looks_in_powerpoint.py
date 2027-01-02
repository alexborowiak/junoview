"""An object's own looks in a .pptx and back: its corners, its border, a
gradient, a glow, a shadow, a reflection and soft edges.

Each object goes the whole way: what the deck hands the writer
(pptxLooksItem), the file, what the reader says of it and the object the deck
makes of that (pptAnnot).
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import (
    build_pptx,
    js_engine,
    lift_fn,
    lift_var,
    looks_js,
    shapes_js,
)
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from test_shadow_options import _import

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

DECK = assets.deck_js()
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAA"
       "ADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
BOX = {"x": 10, "y": 10, "w": 40, "h": 40}
GLOW = {"b": 14, "a": 0.7, "c": "#f59e0b"}
REFL = {"s": 0.4, "a": 0.7, "d": 4, "b": 1}
LOOK = {"glow": GLOW, "shadow": "soft", "refl": REFL}
EDGE = {"bdc": "#e11d48", "bw": 6, "bds": "dash"}
PIC = {"t": "image", "src": PNG, **BOX}
CHART = {"t": "chart", "ct": "bar", "cats": ["a", "b"],
         "series": [{"name": "s", "ys": [1, 2], "color": "#2563eb"}], **BOX}
TABLE = {"t": "table", "rows": [["a", "b"]], "grid": 1, **BOX}
SHAPE = {"t": "rect", "fill": "#dbeafe", "color": "#2563eb", "swPct": 0.3,
         **BOX}


def _node(script: str):
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(
            "var TOK={'@accent':'#39a9c0'};\n"
            "function tokVal(v){return TOK[v]||v;}\nvar SW_REF_H=720;\n"
            + shapes_js() + looks_js()
            + "\n".join([lift_var(DECK, v) for v in (
                "SHADOWS", "SHADOWABLE", "SHADOW_TOL")]
                + [lift_fn(DECK, f) for f in (
                    "shadowOf", "shadowNums", "shadowMatch", "shadowNorm",
                    "shadowMirrors", "pptxShadowItem", "pptxLooksItem",
                    "pptxIns")])
            + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _file(pairs: list[tuple[dict, dict]]) -> bytes:
    """The .pptx of these objects, each (as the deck keeps it, as it is
    handed to the writer but for its looks)."""
    items = _node("console.log(JSON.stringify(" + json.dumps(pairs)
                  + ".map(function(p){pptxLooksItem(p[0],p[1]);"
                  "return p[1];})));")
    data, said = build_pptx({
        "title": "t", "widthMm": 338.67, "heightMm": 190.5,
        "slides": [{"bg": "#ffffff", "items": items}]})
    assert said["skipped"] == 0
    return data


def _xml(data: bytes, part: str = "ppt/slides/slide1.xml") -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(part).decode("utf-8")


def _items(data: bytes) -> list[dict]:
    return read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]


def _back(a: dict, item: dict) -> dict:
    return _import(_items(_file([(a, item)])))[0]


@pytest.mark.parametrize("a,item,wears", [
    ({"k": "image", **BOX}, PIC, {"rad": 24, **EDGE, **LOOK}),
    ({"k": "image", **BOX}, PIC, {"soft": 12}),
    ({"k": "rect", "fill": 1}, SHAPE, {"soft": 7.5, **LOOK}),
    ({"k": "arrow"}, {"t": "line", "x1": 5, "y1": 5, "x2": 60, "y2": 40,
                      "color": "#e11d48", "swPct": 0.5},
     {"glow": GLOW, "shadow": "lift"}),
    ({"k": "draw"}, {"t": "draw", "pts": [[0, 1], [0.5, 0], [1, 1]],
                     "color": "#7c3aed", "swPct": 0.5, **BOX}, LOOK),
    ({"k": "table"}, TABLE, {"shadow": "soft"}),
    ({"k": "chart"}, CHART, {"rad": 12, "glow": GLOW, **EDGE}),
    ({"k": "chart"}, CHART, EDGE),
], ids=["picture", "soft picture", "shape", "line", "drawing", "table",
        "chart", "chart with square corners"])
def test_what_an_object_wears_comes_back(a, item, wears):
    got = _back({**a, **wears}, dict(item))
    assert {k: got.get(k) for k in wears} == wears
    for k in ("rad", "bdc", "bds", "glow", "shadow", "soft", "refl"):
        assert (k in got) == (k in wears), k


def test_a_histogram_wears_its_border_and_glow_too():
    a = {"k": "chart", "glow": GLOW, **EDGE}
    data = _file([(a, {**CHART, "ct": "box", "cats": ["a"], "series": [
        {"name": "s", "ys": [1, 2, 3, 9]}]})])
    # in the newer chart and in the one older programs draw
    for part in ("ppt/charts/chart1.xml", "ppt/charts/chartEx1.xml"):
        assert "<a:glow " in _xml(data, part), part
    got = _import(_items(data))[0]
    assert got["glow"] == GLOW and got["bdc"] == EDGE["bdc"]


def test_the_effects_are_in_the_schema_s_order():
    a = {"k": "image", "soft": 5, "rad": 10, **EDGE, **LOOK}
    pr = re.search(r"<p:spPr>(.*?)</p:spPr>", _xml(_file([(a, dict(PIC))])))
    tags = re.findall(r"<a:(prstGeom|ln|effectLst|glow|outerShdw|reflection"
                      r"|softEdge) ?", pr.group(1))
    assert tags == ["prstGeom", "ln", "effectLst", "glow", "outerShdw",
                    "reflection", "softEdge"]


def test_a_reflection_turns_with_what_it_reflects():
    flat, turned = re.findall(r"<a:reflection [^>]*>", _xml(_file([
        ({"k": "image", "refl": REFL}, dict(PIC)),
        ({"k": "image", "refl": REFL, "rot": 20}, {**PIC, "rot": 20})])))
    assert 'rotWithShape="0"' in flat and 'rotWithShape="1"' in turned


def test_corners_are_no_rounder_than_half_the_shorter_side():
    big, small = re.findall(r'fmla="val (\d+)"', _xml(_file([
        ({"k": "image", "rad": 400}, dict(PIC)),
        ({"k": "image", "rad": 36}, dict(PIC))])))
    # 36 of 720 on a box 288 of 720 tall, the shorter of its sides
    assert int(big) == 50000 and abs(int(small) - 12500) < 5


def test_what_is_drawn_into_a_picture_has_its_looks_there():
    a = {"k": "image", "rad": 24, **EDGE, **LOOK}
    x = _xml(_file([(a, {**PIC, "drawn": 1})]))
    assert "<a:glow" not in x and "roundRect" not in x and "<a:ln" not in x


# ---- text boxes

def _text(a: dict, **more) -> tuple[dict, dict]:
    return ({"k": "text", **a}, {
        "t": "text", "text": "Words", "sizePct": 4, "color": "#1b2b44",
        "ins": [2, 1, 2, 1], **BOX, **more})


def test_a_text_box_with_a_border_stays_a_text_box():
    a, item = _text({"rad": 18}, bdc="#e11d48", bwPt=3, bds="sysDot",
                    fit="fixed", grad={"type": "linear", "ang": 45, "stops": [
                        {"o": 0, "c": "#fde68a"}, {"o": 1, "c": "#93c5fd"}]})
    it = _items(_file([(a, item)]))[0]
    assert it["t"] == "text" and not it.get("shape")
    got = _import([it])[0]
    assert got["rad"] == 18
    assert (got["bdc"], got["bw"], got["bds"]) == ("#e11d48", 4, "dot")
    assert got["bg"] == 1 and "bgc" not in got
    assert [s["c"] for s in got["grad"]["stops"]] == ["#fde68a", "#93c5fd"]
    # the border is drawn over the edge there and takes room here: 4 px of
    # 720 off each side of the words' own
    assert got["ins"] == pytest.approx([2 - 4 / 7.2, 1 - 4 / 7.2] * 2,
                                       abs=0.01)
    # it does not grow with its words, so it is as tall as it was
    assert got["fh"] == 40


def test_a_faint_border_comes_back_as_faint():
    a, item = _text({}, bdc="#00000024", bgc="#ffffff", bgop=0.85)
    got = _import(_items(_file([(a, item)])))[0]
    assert got["bdc"] == "#00000024" and got["bgop"] == 0.85


def test_the_room_a_border_takes():
    got = _node("""
      function boxIns(a){return Array.isArray(a.ins)?a.ins:[1,1,1,1];}
      console.log(JSON.stringify([{},{bg:0},{ins:[2,2,2,2]},
        {bg:0,bdc:'#000'},{bdc:'#000',bw:7.2},{bdc:'none',bg:0}].map(
          function(a){return Math.round(pptxIns(a)[0]*1000)/1000;})));""")
    hair = 1 + 0.139
    assert got == [hair, 1, 2, hair, 2, 1]


# ---- what PowerPoint itself writes

def _edited(data: bytes, was: str, now: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, \
            zipfile.ZipFile(out, "w") as zout:
        for n in zin.namelist():
            body = zin.read(n)
            if n == "ppt/slides/slide1.xml":
                x = body.decode("utf-8")
                assert was in x
                body = x.replace(was, now).encode("utf-8")
            zout.writestr(n, body)
    return out.getvalue()


def test_a_rounded_picture_that_does_not_say_how_round_is_a_crop():
    data = _file([({"k": "image", "rad": 24}, dict(PIC))])
    it = _items(data)[0]
    assert it["rad"] == 24 and not it.get("crop")
    adj = re.search(r'<a:avLst><a:gd name="adj"[^>]*></a:avLst>', _xml(data))
    it = _items(_edited(data, adj.group(0), "<a:avLst/>"))[0]
    assert "rad" not in it and it["crop"]["shape"] == "round"


def test_a_rounded_text_box_that_does_not_say_how_round():
    data = _file([_text({"rad": 24})])
    adj = re.search(r'<a:avLst><a:gd name="adj"[^>]*></a:avLst>', _xml(data))
    it = _items(_edited(data, adj.group(0), "<a:avLst/>"))[0]
    assert it["t"] == "text" and it["rad"] == pytest.approx(48, abs=0.1)


def test_a_picture_s_weight_alone_is_no_border():
    data = _file([({"k": "image", **EDGE}, dict(PIC))])
    ln = re.search(r"<a:ln .*?</a:ln>", _xml(data)).group(0)
    it = _items(_edited(data, ln, '<a:ln w="9525"/>'))[0]
    assert "line" not in it
