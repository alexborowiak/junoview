"""Words and letters flow in, on one click.

`a.anim.casc` ('word' / 'letter') and `a.anim.gap` say that whatever
arrives on a click arrives a word (or a letter) at a time, by itself. It
costs no clicks, so nothing that counts clicks changes; it is cut at
render time like the bullet pieces; and it is PowerPoint's Animate text
(<p:iterate>), carried both ways.
"""
from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")
SRC = assets.deck_js()


def _js(expr: str):
    cmd, env = js_engine()
    script = ("\n".join(lift_var(SRC, v) for v in (
                  "CASC_GAP", "TWP_KINDS", "TWP_WAVES"))
              + "\n" + "\n".join(lift_fn(SRC, f) for f in (
                  "cascOf", "cascGap", "twpOn", "twpOf", "twpCan",
                  "twpTurn", "tfxNum"))
              + "\nfunction boxHasList(a){return !!a.list;}"
              + "\nconsole.log(JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


@needs_js
def test_who_flows_and_how_far_apart():
    got = _js("""[
      {k:'text',anim:{type:'fade',casc:'word'}},
      {k:'text',anim:{type:'fade',casc:'letter',gap:0.5}},
      {k:'text',anim:{type:'type',casc:'word'}},
      {k:'text',anim:{type:'fade',casc:'word',hl:1}},
      {k:'text',anim:{type:'fade',casc:'word',hl:2,gap:9}},
      {k:'image',anim:{type:'fade',casc:'word'}},
      {k:'text',arc:30,anim:{type:'fade',casc:'word'}},
      {k:'text',warp:{k:'wave',v:40},anim:{type:'fade',casc:'word'}},
      {k:'text',arc:30,list:'disc',anim:{type:'fade',casc:'word'}},
      {k:'text',anim:{type:'fade',casc:'sentence'}},
      {k:'text'}].map(a=>[cascOf(a),cascGap(a)])""")
    assert got == [
        ["word", 0.12],          # a word's own gap
        ["letter", 0.5],
        ["", 0],                 # the typewriter types letters already
        ["", 0],                 # Highlight only is all there from the start
        ["word", 1],             # Appear + highlight flows; 9 s is 1
        ["", 0],                 # words, so a text box
        ["", 0],                 # an arc is drawn as one SVG line
        ["", 0],                 # ...and so is any other text shape
        ["word", 0.12],          # which a list never has
        ["", 0],                 # a hand-edited unknown is nothing
        ["", 0],
    ]


def test_it_costs_no_clicks_and_is_painted_at_render_time():
    # no counting reader knows about it: the click plan is untouched
    steps = SRC[SRC.index("function slideBuildSteps(s){"):]
    steps = steps[:steps.index("\n  }\n")]
    assert "casc" not in steps
    assert "casc" not in SRC[SRC.index("function pieceClaimsN("):
                             SRC.index("function piecePartsOf(")]
    # the reveal pass hands what arrives now to the painter, and the box
    # itself takes no entrance of its own while its words flow
    arrive = lift_fn(SRC, "fxArrive")
    assert "    if(fxFlows(a)){cascPaint(el,a,now);return;}" in arrive
    # a Story picture is a still
    assert "!fxStill()" in lift_fn(SRC, "fxFlows")
    assert "storyPaint" in lift_fn(SRC, "fxStill")
    # the show's clock counts an After previous from the last word
    assert "    secs+=tail;" in SRC
    css = (Path(assets.__file__).parent / "css" / "deck.css").read_text(
        encoding="utf-8")
    assert ".an-fl{animation-fill-mode:both!important;}" in css
    # a word is a box, so it can turn and grow, and one whose letters come
    # by themselves holds them together at a line's end
    assert ".an-fl-w,.an-fl-g,.an-fl-g>.an-fl-l{display:inline-block;}" in css
    assert ".an-fl-g{white-space:nowrap;}" in css
    # reduced motion keeps the one-at-a-time and drops the movement
    assert (".an-fl:not(.story-play *,.an-pv *)"
            "{animation-name:anIn-fade!important;}") in css


@needs_js
def test_animate_text_reaches_powerpoint_and_comes_back():
    spec = {
        "title": "Flow", "widthMm": 254.0, "heightMm": 190.5,
        "slides": [{"bg": "#ffffff", "items": [
            {"t": "text", "x": 10, "y": 10, "w": 60, "text": "Word by word",
             "sizePct": 4, "animStep": 0, "animType": "fade",
             "casc": "word", "cascGap": 0.1},
            {"t": "text", "x": 10, "y": 40, "w": 60, "text": "Letters",
             "sizePct": 4, "animStep": 1, "animType": "appear",
             "casc": "letter", "cascGap": 0.05},
            {"t": "text", "x": 10, "y": 70, "w": 60, "text": "Plain",
             "sizePct": 4, "animStep": 2, "animType": "fade"},
        ]}],
    }
    data, _ = build_pptx(spec)
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    # a fade's gap is a share of its 500 ms (20% = 20000); Appear's in ms
    assert '<p:iterate type="wd"><p:tmPct val="20000"/></p:iterate>' in x
    assert '<p:iterate type="lt"><p:tmAbs val="50"/></p:iterate>' in x
    assert x.count("<p:iterate") == 2
    # CT_TLCommonTimeNodeData: after the start condition, before children
    assert '</p:stCondLst><p:iterate type="wd">' in x
    assert '</p:iterate><p:childTnLst>' in x

    from junoview.notebook.pptx_read import read_pptx
    got = read_pptx(data, "flow.pptx")["spec"]["slides"][0]["items"]
    flows = {it["text"] if isinstance(it.get("text"), str) else
             "".join(r.get("t", "") for p in it.get("paras", [])
                     for r in p.get("runs", [])):
             (it.get("casc"), it.get("cascGap")) for it in got}
    assert ("word", 0.1) in flows.values()
    assert ("letter", 0.05) in flows.values()
    assert list(flows.values()).count((None, None)) == 1


def test_the_importer_and_the_schema_carry_it():
    assert "if((it.casc==='word'||it.casc==='letter')&&a.k==='text'){" in SRC
    assert ("if(cascOf(a)){items[pq].casc=cascOf(a);"
            "items[pq].cascGap=cascGap(a);}") in SRC
    from junoview.notebook.deck_schema import ANNOT_COMMON
    assert "`casc`" in ANNOT_COMMON["anim"][1]
