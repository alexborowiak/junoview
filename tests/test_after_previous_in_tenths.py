""""After previous" waits in tenths of a second.

A wait is a fraction of a second, so three pictures can arrive 0.3 s apart
and a list can pour in. One normaliser (animAfterSec) is the reader every
path goes through: the ribbon, the Animation panel, the deck's animation
rule, the .pptx writer and both .pptx readers, none of which may truncate
with `|0` or round to whole seconds.
"""
from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _js(expr: str):
    cmd, env = js_engine()
    src = assets.deck_js()
    script = (lift_fn(src, "animAfterSec") + "\n"
              + lift_fn(src, "animAfterSay") + "\n"
              + "console.log(JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


@needs_js
def test_the_one_normaliser_keeps_tenths_and_clamps():
    got = _js("[0,null,'x',-2,0.04,0.25,0.3,1,2.55,61,'0.5']"
              ".map(animAfterSec)")
    # absent / nonsense is "wait for the click"; a hand-edited 0.04 is a
    # tenth, never a stop that fires before it is drawn; 61 is 60
    assert got == [0, 0, 0, 0, 0.1, 0.3, 0.3, 1, 2.6, 60, 0.5]
    assert _js("[0.5,2,0.3].map(animAfterSay)") == ["0.5 s", "2 s", "0.3 s"]


def test_every_reader_uses_it():
    src = assets.deck_js()
    # the show's clock
    assert "function see(v){v=animAfterSec(v);if(v>out) out=v;}" in src
    # the ribbon's Start group and its Delay field
    assert "sec=animAfterSec(sec);   /* tenths */" in src
    assert "setDelay(animAfterSec(parseFloat(di&&di.value))||1);" in src
    html = (Path(assets.__file__).parent / "html" / "deck.html").read_text(
        encoding="utf-8")
    assert 'min="0.1" max="60" step="0.1"' in html
    # the deck's rule offers a cascade as well as the pauses
    assert "['after0.2','After 0.2 s'],['after0.5','After 0.5 s']," in src
    assert "o.w=animAfterSec(s.w)||1;" in src
    # export and import keep the tenths
    assert "items[pq].after=animAfterSec(a.anim.after);" in src
    assert "a.anim.after=animAfterSec(it.after);" in src
    # and nothing truncates a wait any more
    assert "anim.after|0" not in src and "(a.anim.after)|0" not in src


@needs_js
def test_a_tenth_reaches_powerpoint_and_comes_back():
    spec = {
        "title": "Cascade", "widthMm": 254.0, "heightMm": 190.5,
        "slides": [{"bg": "#ffffff", "items": [
            {"t": "rect", "x": 5, "y": 10, "w": 20, "h": 15,
             "fill": "#ff0000", "animStep": 0, "animType": "fade"},
            {"t": "rect", "x": 35, "y": 10, "w": 20, "h": 15,
             "fill": "#00ff00", "animStep": 1, "animType": "fade",
             "after": 0.3},
            {"t": "rect", "x": 65, "y": 10, "w": 20, "h": 15,
             "fill": "#0000ff", "animStep": 2, "animType": "fade",
             "after": 2},
        ]}],
    }
    data, _ = build_pptx(spec)
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    # 0.3 s is PowerPoint's 300 ms, not a truncated 0, on afterEffects inside
    # the one click, read over COM as After Previous
    assert '<p:cond delay="300"/>' in x
    assert '<p:cond delay="2000"/>' in x
    assert x.count('nodeType="afterEffect"') == 2
    assert x.count('<p:cond delay="indefinite"/>') == 1

    from junoview.notebook.pptx_read import read_pptx
    got = read_pptx(data, "cascade.pptx")
    afters = sorted(it.get("after", 0) for sl in got["spec"]["slides"]
                    for it in sl["items"] if it.get("animStep") is not None)
    # the reader rounded 300 ms up to a whole second before
    assert afters == [0, 0.3, 2]


#: PowerPoint's own <p:timing>, as its SaveAs wrote it over COM for: a
#: fade By word on click (spid 2), an Appear After previous 0.3 s
#: (spid 3), and a fade With previous (spid 4) -- the after-effect and
#: its mate are a second par inside the one click group
PPT_TIMING = (
    '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="'
    'never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextA'
    'c="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:chil'
    'dTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay'
    '="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fi'
    'll="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTn'
    'Lst><p:par><p:cTn id="5" presetID="10" presetClass="entr" presetSu'
    'btype="0" fill="hold" grpId="0" nodeType="clickEffect"><p:stCondLs'
    't><p:cond delay="0"/></p:stCondLst><p:iterate type="wd"><p:tmPct v'
    'al="10000"/></p:iterate><p:childTnLst><p:set><p:cBhvr><p:cTn id="6'
    '" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLs'
    't></p:cTn><p:tgtEl><p:spTgt spid="2"/></p:tgtEl><p:attrNameLst><p:'
    'attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p'
    ':to><p:strVal val="visible"/></p:to></p:set><p:animEffect transiti'
    'on="in" filter="fade"><p:cBhvr><p:cTn id="7" dur="500"/><p:tgtEl><'
    'p:spTgt spid="2"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLs'
    't></p:cTn></p:par></p:childTnLst></p:cTn></p:par><p:par><p:cTn id='
    '"8" fill="hold"><p:stCondLst><p:cond delay="600"/></p:stCondLst><p'
    ':childTnLst><p:par><p:cTn id="9" presetID="1" presetClass="entr" p'
    'resetSubtype="0" fill="hold" grpId="0" nodeType="afterEffect"><p:s'
    'tCondLst><p:cond delay="300"/></p:stCondLst><p:childTnLst><p:set><'
    'p:cBhvr><p:cTn id="10" dur="1" fill="hold"><p:stCondLst><p:cond de'
    'lay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="3"/></p:tgt'
    'El><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:att'
    'rNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set><'
    '/p:childTnLst></p:cTn></p:par><p:par><p:cTn id="11" presetID="10" '
    'presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeTyp'
    'e="withEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:ch'
    'ildTnLst><p:set><p:cBhvr><p:cTn id="12" dur="1" fill="hold"><p:stC'
    'ondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt '
    'spid="4"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p'
    ':attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/'
    '></p:to></p:set><p:animEffect transition="in" filter="fade"><p:cBh'
    'vr><p:cTn id="13" dur="500"/><p:tgtEl><p:spTgt spid="4"/></p:tgtEl'
    '></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par></p:child'
    'TnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLs'
    't></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><'
    'p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:con'
    'd evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></'
    'p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst><p:'
    'bldLst><p:bldP spid="2" grpId="0"/><p:bldP spid="3" grpId="0"/><p:'
    'bldP spid="4" grpId="0"/></p:bldLst></p:timing>')


@needs_js
def test_the_reader_reads_powerpoints_own_after_previous():
    """An afterEffect inside a click is a stop of its own that runs by
    itself. The reader must not read the whole click group as one click, or
    every After previous from PowerPoint arrives on the click before it."""
    import re
    spec = {
        "title": "Theirs", "widthMm": 254.0, "heightMm": 190.5,
        "slides": [{"bg": "#ffffff", "items": [
            {"t": "text", "x": 5, "y": 10, "w": 60, "text": "First one here",
             "sizePct": 4},
            {"t": "text", "x": 5, "y": 40, "w": 60, "text": "Second",
             "sizePct": 4},
            {"t": "text", "x": 5, "y": 70, "w": 60, "text": "Third with",
             "sizePct": 4}]}],
    }
    data, _ = build_pptx(spec)
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            b = src.read(info.filename)
            if info.filename == "ppt/slides/slide1.xml":
                x = re.sub(r"<p:timing>.*</p:timing>", "", b.decode("utf-8"))
                x = x.replace("</p:sld>", PPT_TIMING + "</p:sld>")
                b = x.encode("utf-8")
            z.writestr(info, b)
    from junoview.notebook.pptx_read import read_pptx
    items = read_pptx(out.getvalue(), "theirs.pptx")["spec"]["slides"][0][
        "items"]
    got = [(it.get("animStep"), it.get("after"), it.get("casc"))
           for it in items]
    assert got == [(0, None, "word"), (1, 0.3, None), (1, 0.3, None)]
