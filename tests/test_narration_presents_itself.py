"""A narrated deck presents itself.

A take recorded in the show keeps when each click came (s.narr.clk,
[[seconds, clicks shown], ...]) and the clicks shown when it began (n0).
Played, the recording runs the slide: each click on time, timed off the
voice, and the next slide when the voice ends. The presenter's own step takes
the slide back. The same recording runs the exported web page (Play with
narration) and the .pptx (an auto-playing sound, the clicks With Previous at
their times, and the slide's After).
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets
from junoview.notebook.presentations import as_presentations


def _run(src: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


PLAY = (
    "var mode='view',cur=0,revealCount=0,narrRun=null,narrClkOff=false,"
    "narrMute=false,narrRec=null,narrSelf=0,narrTaken=null;\n"
    "var S={},T={};var pres={slides:[S,T]};\n"
    "var narrAudio={currentTime:0,paused:false};var log=[];\n"
    "function slideStops(s){return 3;}\n"
    "function renderSlide(){log.push('r'+revealCount);}\n"
    "function presenterSync(){}function autoArm(){}\n"
    "function advance(){log.push(narrSelf?'adv-self':'adv');}\n"
    "var ticks=[];setInterval=function(f){ticks.push(f);return ticks.length;};"
    "clearInterval=function(){};\n")


def _play_src(js: str) -> str:
    return PLAY + "\n".join(lift_fn(js, f) for f in (
        "narrOf", "narrRuns", "narrFollowStop", "narrSetStep", "narrFollow",
        "narrFollowTick", "narrEnded", "narrBy", "narrStepped",
        "narrClickRec")) + "\n"


def test_the_recording_makes_its_clicks_and_moves_on():
    js = assets.deck_js()
    src = _play_src(js) + (
        "var n={vkey:'v',dur:9,clk:[[2,1],[3.5,2],[3.6,1],[5,2]]};\n"
        "S.narr=n;narrFollow(S,n);var tick=ticks[ticks.length-1];\n"
        "narrAudio.currentTime=1;tick();var a=revealCount;\n"
        "narrAudio.currentTime=3.6;tick();var b=revealCount;\n"
        "narrEnded();\n"
        "console.log(JSON.stringify([a,b,log,narrRun]));\n")
    a, b, log, run = _run(src)
    assert a == 0                       # nothing before its time
    assert b == 1                       # on, on, and the step back
    # the rest of its clicks, everything shown, then on to the next
    # slide -- taken by the show itself, not the presenter
    assert log == ["r1", "r2", "r1", "r2", "r3", "adv-self"]
    assert run is None


def test_the_presenters_own_step_takes_the_slide_back():
    js = assets.deck_js()
    src = _play_src(js) + (
        "var n={vkey:'v',dur:9,clk:[[2,1],[5,2]]};S.narr=n;\n"
        "narrFollow(S,n);\n"
        # a timed build or the recording's own step is not a takeover
        "narrBy(function(){narrStepped();});var kept=!!narrRun;\n"
        "revealCount=1;narrStepped();var gone=narrRun===null;\n"
        "narrEnded();var after=log.slice();\n"
        # its voice ending moves nothing; nor does it pick up again
        "narrFollow(S,n);var again=narrRun===null;\n"
        "console.log(JSON.stringify([kept,gone,after,again,"
        "narrTaken===S]));\n")
    kept, gone, after, again, taken = _run(src)
    assert kept and gone and again and taken
    assert "adv" not in after and "adv-self" not in after


def test_a_take_without_clicks_speaks_and_waits():
    js = assets.deck_js()
    src = _play_src(js) + (
        "var n={vkey:'v',dur:9};S.narr=n;narrFollow(S,n);\n"
        "var none=narrRun===null;narrRun={s:S,n:{clk:[]},i:0,tick:0};"
        "narrRun=null;narrEnded();\n"
        # the Talk switch off, or narration muted: no clicks either
        "var m={vkey:'w',dur:4,clk:[[1,1]]};narrClkOff=true;"
        "narrFollow(S,m);var off=narrRun===null;narrClkOff=false;"
        "narrMute=true;narrFollow(S,m);var mute=narrRun===null;\n"
        # a take that began built starts built
        "narrMute=false;var k={vkey:'x',dur:4,clk:[],n0:2};"
        "narrFollow(S,k);\n"
        "console.log(JSON.stringify([none,off,mute,log,revealCount]));\n")
    none, off, mute, log, rc = _run(src)
    assert none and off and mute
    assert log == ["r2"] and rc == 2


def test_the_hooks_in_the_show():
    js = assets.deck_js()
    adv = lift_fn(js, "advance")
    assert ("revealCount++;renderSlide(true);presenterSync();autoArm();\n"
            "      /* recorded, when narration is; the presenter's "
            "own */\n      if(typeof narrStepped==='function') "
            "narrStepped();") in adv.replace("\r\n", "\n")
    assert "narrStepped" in lift_fn(js, "backStep")
    assert "narrStepped" in lift_fn(js, "flipGo")
    assert "narrStepped" in lift_fn(js, "textGo")
    arm = lift_fn(js, "autoArm")
    assert ("if(typeof narrBy==='function') narrBy(advance); "
            "else advance();") in arm
    play = lift_fn(js, "narrPlay")
    assert "narrAudio.addEventListener('ended',narrEnded);" in play
    assert "narrFollow(s,n);" in play
    assert "narrFollowStop();" in lift_fn(js, "narrStopPlay")
    keep = lift_fn(js, "narrKeep")
    assert "s.narr.clk=(v.clk||[]).slice();" in keep
    assert "if(v.n0>0) s.narr.n0=v.n0;" in keep
    # a slide recorded alone in a deck that presents itself
    one = lift_fn(js, "narrOneStop")
    assert "if(runs&&!built) s.narr.clk=[];" in one
    assert "without clicks. Present › Narrate" in one


def test_the_talk_panel_switch_and_the_words():
    html = assets.load("html/deck.html")
    assert 'id="tk-nclk" hidden' in html
    assert ('id="talk-nclk" aria-pressed="false"\n'
            '            aria-labelledby="tk-lab-nclk talk-nclk"><i '
            'data-ic="clock"></i>') in html.replace("\r\n", "\n")
    assert ">Recorded clicks</span>" in html
    js = assets.deck_js()
    sync = lift_fn(js, "narrTalkSync")
    assert "if(row) row.hidden=!narrDeckRuns(null);" in sync
    assert "c.disabled=narrMute;" in sync
    assert "if(typeof narrTalkSync==='function') narrTalkSync();" in \
        lift_fn(js, "syncTalk")
    words = lift_fn(js, "narrClkWords")
    assert "' click'+(c===1?'':'s')" in words
    assert "', moves to the next slide by '" in words
    assert "narrClkTitle(narrOf(s))" in js      # the strip's mark


def test_both_normalisers_keep_the_clicks():
    js = assets.deck_js()
    assert "if(Array.isArray(s.narr.clk))" in js
    assert "o.narr.n0=Math.floor(s.narr.n0);" in js
    deck = {"name": "d", "slides": [
        {"layout": "blank", "panes": [],
         "narr": {"vkey": "med:a", "dur": 9, "n0": 2,
                  "clk": [[1.5, 1], [2, "x"], "no", [-1, 2], [3.25, 2.0],
                          [True, 1]]}},
        {"layout": "blank", "panes": [],
         "narr": {"vkey": "med:b", "dur": 4, "clk": []}},
        {"layout": "blank", "panes": [],
         "narr": {"vkey": "med:c", "dur": 4, "clk": "x", "n0": 0}},
    ]}
    out = as_presentations([deck])[0]["slides"]
    assert out[0]["narr"] == {"vkey": "med:a", "dur": 9, "n0": 2,
                              "clk": [[1.5, 1], [3.25, 2]]}
    # an empty list is kept: it still says "moves on by itself"
    assert out[1]["narr"] == {"vkey": "med:b", "dur": 4, "clk": []}
    assert out[2]["narr"] == {"vkey": "med:c", "dur": 4}


def test_the_pptx_items_take_the_time_their_click_came():
    js = assets.deck_js()
    src = lift_fn(js, "narrPptxTimes") + (
        "\nvar its=[{t:'text',animStep:0,animStop:0},"
        "{t:'rect',animStep:1,animStop:2},"           # a chart's stop between
        "{t:'text',animStep:2,animStop:3,animBy:'para',paras:[{},{},{}],"
        "paraStops:[3,null,4]},"
        "{t:'image'},{t:'rect',animStep:5,animStop:9}];\n"
        "narrPptxTimes(its,{dur:12,clk:[[1,1],[2,2],[4,3],[5,4],[6,5]],"
        "n0:0});\n"
        "console.log(JSON.stringify(its.map(function(i){return i.narrT;})));"
        "\n")
    out = _run(src)
    # step at stop 0 comes with the first click; stop 2 with the third;
    # the paragraphs at stops 3 and 4, an empty one between them; one never
    # reached, as the voice ends
    assert out == [1, 4, [5, None, 6], None, 12]
    began = _run(lift_fn(js, "narrPptxTimes") + (
        "\nvar its=[{animStep:0,animStop:0},{animStep:1,animStop:1}];"
        "narrPptxTimes(its,{dur:3,clk:[[2,2]],n0:1});"
        "console.log(JSON.stringify(its.map(function(i){return i.narrT;})));"
        "\n"))
    assert began == [0, 2]


PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAA"
       "ACklEQVR4nGNgAAAAAgABc3UBGAAAAABJRU5ErkJggg==")
SOUND = "data:audio/webm;base64,GkXfo0AgQoaBAUL3gQFC8oEEQvOBCEKCQAR3ZWJt"


def _narrated(narr: dict | None, items: list) -> dict:
    voice = {"t": "video", "x": 93, "y": 88, "w": 5, "h": 8, "src": SOUND,
             "poster": PNG, "audio": True, "name": "Narration", "narr": True}
    return {"title": "t", "widthMm": 254.0, "heightMm": 142.875,
            "slides": [{"bg": "#ffffff", "items": items + [voice],
                        "narr": narr}]}


def _slide_xml(spec: dict) -> str:
    if js_engine() is None:
        pytest.skip("no JS engine")
    data, _ = build_pptx(spec)
    z = zipfile.ZipFile(io.BytesIO(data))
    x = z.read("ppt/slides/slide1.xml").decode("utf-8")
    ET.fromstring(x)                    # well formed
    return x


def test_a_pptx_slide_speaks_clicks_and_moves_on():
    x = _slide_xml(_narrated({"dur": 7.5, "clk": [[1.2, 1], [3, 2]]}, [
        {"t": "text", "x": 5, "y": 5, "w": 40, "text": "One",
         "animStep": 0, "animType": "fade", "narrT": 1.2},
        {"t": "rect", "x": 5, "y": 40, "w": 20, "h": 20, "fill": "#f00",
         "animStep": 1, "animType": "appear", "narrT": 3},
    ]))
    # moves on when the voice ends; a click still moves it sooner
    assert '<p:transition advTm="7500"/>' in x
    # one group that starts with the slide: Play, then the two builds
    assert x.count('<p:cond evt="onBegin" delay="0"><p:tn val="2"/>') == 1
    assert 'presetClass="mediacall"' in x
    assert 'cmd="playFrom(0.0)"' in x
    assert '<p:cond delay="1200"/>' in x and '<p:cond delay="3000"/>' in x
    assert 'nodeType="clickEffect"' not in x      # no click left to wait for
    assert x.count('nodeType="withEffect"') == 3
    assert '<p:cMediaNode vol="80000" showWhenStopped="0">' in x
    # every target is a shape on the slide
    root = ET.fromstring(x)
    ns = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    ids = {e.get("id") for e in root.iter(ns + "cNvPr")}
    spids = {e.get("spid") for e in root.iter(ns + "spTgt")}
    assert spids and spids <= ids
    tn = [int(e.get("id")) for e in root.iter(ns + "cTn")]
    assert len(tn) == len(set(tn))                  # node ids unique


def test_a_pptx_take_without_clicks_plays_and_leaves_the_clicks():
    x = _slide_xml(_narrated({"dur": 4}, [
        {"t": "text", "x": 5, "y": 5, "w": 40, "text": "One",
         "animStep": 0, "animType": "fade"},
    ]))
    assert "advTm" not in x
    assert 'presetClass="mediacall"' in x
    assert x.count('<p:cond delay="indefinite"/>') == 3   # group, click, node
    assert 'nodeType="clickEffect"' in x


def test_a_pptx_slide_with_no_narration_is_unchanged():
    spec = _narrated(None, [{"t": "text", "x": 5, "y": 5, "w": 40,
                             "text": "One", "animStep": 0,
                             "animType": "fade"}])
    spec["slides"][0]["items"].pop()          # no sound at all
    x = _slide_xml(spec)
    assert "mediacall" not in x and "advTm" not in x and "p:audio" not in x
    assert re.search(r'<p:cond delay="indefinite"/></p:stCondLst>', x)


def test_the_exported_page_plays_with_narration():
    js = assets.deck_js()
    exp = lift_fn(js, "exportDeckHtml")
    assert "return htmlNarrTable().then(asNow(function(narr){" in exp
    # and whether the show runs by itself
    assert ("JSON.stringify(narr),\n          pres.auto&&pres.auto.on"
            "?1:0,") in exp.replace("\r\n", "\n")
    assert "or Play with narration to let" in exp
    tbl = lift_fn(js, "htmlNarrTable")
    assert "if(Array.isArray(n.clk)) e.clk=n.clk;" in tbl
    pl = lift_fn(js, "htmlPlayer")
    assert "</script" not in pl.lower()
    assert "+' Play with narration';" in pl          # words and an icon
    assert "nb.addEventListener('click',function(){start(here(),true);});" \
        in pl
    assert "if(sl!==heard) speak(sl);" in pl
    assert "else if(!self&&run) run.follow=false;" in pl
    assert "'@media print{#jv-narrate{display:none!important;}}'" in js


def test_the_pptx_loss_list_no_longer_says_it_does_not_play():
    js = assets.deck_js()
    assert "it does not play by itself" not in js
    assert "on a flip book (it plays on the book" in js
