"""Timed slide advance and a show that runs by itself, the parts that need
no browser.

Checks how the times are stored (the same in the editor and in Python),
what the single timer waits for, the controls, and the PowerPoint markup
written and read back. The show itself is driven in
test_timed_advance_in_a_browser.py.
"""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, run_fn
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import _adv_sec, _auto, as_presentations

DECK = assets.deck_js()
HTML = assets.deck_html()


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_two_normalisers_keep_the_same_times():
    ts = [0, -1, 0.04, 0.05, 1, 2.25, 2.35, 59.96, 3600, 1e9, None, "x", "3",
          True, [], 10 ** 30]
    sent = json.dumps(ts)
    out = _run(lift_fn(DECK, "advSec") + lift_fn(DECK, "advAutoNorm")
               + f"var out={sent}.map(advSec);")
    for t, js in zip(ts, out, strict=True):
        if isinstance(t, (bool, str, list)):
            continue                     # (a number is a number in a file)
        py = _adv_sec(t)
        assert py == js, (t, js, py)
        assert type(py) is int or py != int(py), t    # 5, never 5.0
    autos = [None, [], {"on": 1}, {"s": 8}, {"on": 0, "s": 0},
             {"on": True, "s": 4.44, "b": 0.01, "x": 1}]
    out = _run(lift_fn(DECK, "advSec") + lift_fn(DECK, "advAutoNorm")
               + f"var out={json.dumps(autos)}.map(advAutoNorm);")
    for a, js in zip(autos, out, strict=True):
        assert _auto(a) == (js or {}), a
    d = as_presentations([{"name": "n", "auto": {"on": 1, "s": 4},
                           "slides": [{"layout": "blank", "adv": 5.0,
                                       "advb": 1.26, "advc": 1, "annots": []},
                                      {"layout": "blank", "adv": float("inf"),
                                       "advb": -1, "advc": 0,
                                       "annots": []}]}])[0]
    assert d["auto"] == {"on": 1, "s": 4}
    assert [d["slides"][0].get(k) for k in ("adv", "advb", "advc")] \
        == [5, 1.3, 1]
    assert not {"adv", "advb", "advc"} & set(d["slides"][1])


def test_what_the_one_timer_waits_for():
    fns = "\n".join(lift_fn(DECK, n) for n in
                    ("advSec", "advLoops", "advAutoS", "advAutoB",
                     "advWait", "advWaits"))
    out = _run("""
      var ADV_S=10,ADV_B=3,advTalk=null,pres={};
      var own={};                              // a build's own After previous
      function slideStops(s){return s.n||0;}
      function autoAfter(s,k){return own[k]||0;}
      """ + fns + """
      var out=[];
      out.push(advWaits({n:2}));                     // waits for you
      out.push(advWaits({n:2,adv:5}));
      out.push(advWaits({n:2,adv:5,advb:1.5}));
      own={1:0.4};
      out.push(advWaits({n:2,adv:5,advb:1.5}));      // the build's own first
      own={};
      pres={auto:{on:1}};
      out.push(advWaits({n:1}));                     // the show's
      out.push(advWaits({n:1,adv:2}));
      pres={auto:{on:1,s:6,b:0.5}};
      out.push(advWaits({n:1}));
      pres={auto:{s:6}};
      out.push(advWaits({n:1}));                     // set, not on
      advTalk=true;out.push(advWaits({n:1}));        // the Talk panel's answer
      pres={auto:{on:1}};advTalk=false;out.push(advWaits({n:1}));
      out.push(advWaits({n:1},true));                // an export asks the deck
    """)
    assert out == [[0, 0, 0], [0, 0, 5], [1.5, 1.5, 5], [1.5, 0.4, 5],
                   [3, 10], [3, 2], [0.5, 6], [0, 0], [3, 6], [0, 0],
                   [3, 10]]


def test_one_timer_is_still_the_only_one():
    arm = lift_fn(DECK, "autoArm")
    assert "advWait(s,at)" in arm and "setTimeout" not in arm
    assert "if(advBusy(last)){advAgain(500);return;}" in arm
    # the slide that armed it is the only one it moves on
    assert "pres.slides[cur]!==s" in arm
    stop = lift_fn(DECK, "autoStop")
    assert "advOff();" in stop
    # ...held while somebody is at the screen, the screen is black or the
    # presenter's clock is paused
    held = lift_fn(DECK, "advHeld")
    for w in ("advStopped", "advHands", "presPauseAt", "talkBlackEl"):
        assert w in held, w
    # the end of a show that runs by itself is its start, which arrives as
    # new and not as if stepped back into; a show that does not run by
    # itself ends on the end screen
    assert "else if(!advLoop()&&mode==='view'" in lift_fn(DECK, "advance")
    # (the slide change's go(n), not the nested image-retry go())
    go = DECK.split("  function go(n){", 1)[1].split("\n  }\n", 1)[0]
    assert "cur<prev&&!advFresh" in go


def test_a_jump_arrives_at_the_slides_start_and_a_step_back_at_its_end():
    """A number and Enter, Home, the map and a link go to a slide as it
    begins; only stepping back shows it fully built."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = (
        "var mode='view',cur=5,revealCount=3,advFresh=false,drawn=0;\n"
        "function showEndSet(){} function presenterSync(){}\n"
        "function talkUncover(){}\n"
        "function autoArm(){} function renderSlide(){drawn++;}\n"
        "function go(n){revealCount=(n<cur&&!advFresh)?4:0;cur=n;}\n"
        + lift_fn(DECK, "goFresh")
        + "\nvar out=[];goFresh(1);out.push([cur,revealCount,advFresh]);\n"
        "revealCount=2;goFresh(1);out.push([cur,revealCount,drawn]);\n"
        "goFresh(1);out.push([cur,revealCount,drawn]);\n"
        "go(0);out.push([cur,revealCount]);\n"
        "console.log(JSON.stringify(out));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout) == [
        [1, 0, False], [1, 0, 1], [1, 0, 1], [0, 4]]


def test_back_is_a_click_back():
    """What came by itself (After previous) goes back with the click it came
    after. -1 is the slide before."""
    src = ("function back(n,auto){"
           "function autoAfter(s,k){return auto.indexOf(k)<0?0:0.5;}"
           + lift_fn(DECK, "stopBack")
           + "var to=[];for(var c=n;c>=0;c--) to.push(stopBack({},c));"
           "return to;}")
    assert run_fn(src, "back", [[3, []], [4, [1, 2]], [2, [0, 1]],
                                [2, [0]]]) == [
        [2, 1, 0, -1], [3, 0, 0, 0, -1], [-1, -1, -1], [1, -1, -1]]
    assert "stopBack(pres.slides[cur],revealCount)" in lift_fn(
        DECK, "backStep")


def test_the_doors():
    for i in ("adv-s", "adv-b", "adv-click", "adv-scope", "pr-loop",
              "pr-loop-caret", "pr-loop-menu", "pl-auto", "talk-auto",
              "talk-hold"):
        assert HTML.count(f'id="{i}"') == 1, i
    page = assets.load("html/page.html")
    for i in ("pr-loop", "pl-auto", "adv-s"):
        assert f'id="{i}"' not in page, i       # (page.html has a #pr-auto)
    grp = HTML[HTML.index('class="rbn-grp rbn-adv '):]
    assert 'data-tab="animation"' in grp[:120]
    assert "['S','Pause or resume the slide times']" in DECK
    # a logbook has no slides to time, and a board has one
    off = DECK[DECK.index("var KIND_OFF={"):][:1200]
    assert off.count("'.rbn-adv'") == 2
    # undo, and the file
    assert "auto:pres.auto||null" in lift_fn(DECK, "histState")


def _build(*slides, **kw):
    if js_engine() is None:
        pytest.skip("no JS engine")
    return build_pptx({"title": "t", "widthMm": 254, "heightMm": 142.875,
                       "slides": list(slides), **kw})[0]


def _slide(**kw):
    return {"bg": "#ffffff", "items": [], **kw}


def _text(step, t):
    return {"t": "text", "x": 5, "y": 5, "w": 40, "h": 10, "text": "x",
            "sizePct": 3, "color": "#000000", "animStep": step,
            "animType": "appear", "narrT": t}


def test_powerpoints_words_for_them_and_back():
    data = _build(
        _slide(adv=12.5),
        _slide(adv=7, noClick=True, trans="fade", tdur=700),
        _slide(noClick=True),
        _slide(),
        _slide(adv=9, timed={"clk": [[2, 1], [4, 2]], "n0": 0, "dur": 4},
               items=[_text(0, 2), _text(1, 4)]),
        _slide(adv=9, timed={"clk": [[1, 1], [4, 2]], "n0": 0, "dur": 4},
               items=[_text(0, 1), _text(1, 4)]),
        loop=True)
    z = zipfile.ZipFile(io.BytesIO(data))
    x = [z.read(f"ppt/slides/slide{i}.xml").decode() for i in range(1, 7)]
    assert '<p:transition advTm="12500"/>' in x[0]
    assert x[1].count('advClick="0" advTm="7000"') == 2   # Choice, Fallback
    assert '<p:transition advClick="0"/>' in x[2]
    assert "p:transition" not in x[3] and "p:timing" not in x[3]
    assert 'evt="onBegin"' in x[4] and "mediacall" not in x[4]
    assert "p:audio" not in x[4]
    pp = z.read("ppt/presProps.xml").decode()
    assert '<p:showPr loop="1"' in pp and "<p:present/>" in pp
    assert "presProps+xml" in z.read("[Content_Types].xml").decode()
    assert "presProps.xml" in z.read(
        "ppt/_rels/presentation.xml.rels").decode()
    spec = read_pptx(data, "t.pptx")["spec"]
    s = spec["slides"]
    assert [(v.get("adv"), v.get("advb"), v.get("advc")) for v in s] == [
        (12.5, None, None), (7, None, 1), (None, None, 1),
        (None, None, None), (5, 2, None), (5, 1, None)]
    assert [(i["animStep"], i.get("after")) for i in s[4]["items"]] \
        == [(0, None), (1, None)]
    assert [(i["animStep"], i.get("after")) for i in s[5]["items"]] \
        == [(0, None), (1, 3)]
    # a loop whose slides do not all have a time is not a show that runs by
    # itself
    assert "loop" not in spec


def test_a_loop_whose_slides_all_have_times_runs_by_itself():
    data = _build(_slide(adv=5), _slide(adv=6), loop=True)
    assert read_pptx(data, "t.pptx")["spec"]["loop"] is True
    plain = _build(_slide(adv=5))
    assert "ppt/presProps.xml" not in zipfile.ZipFile(
        io.BytesIO(plain)).namelist()


def test_the_exported_page_has_the_times():
    assert "page.setAttribute('data-jv-w',w)" in lift_fn(DECK, "printFrames")
    pl = lift_fn(DECK, "htmlPlayer")
    assert pl.startswith("function htmlPlayer(W,IMGS,NARR,LOOP,")
    assert "</script" not in pl           # it is written inside one
    assert "timeSet();" in pl and "if(!LOOP) return false;" in pl


def test_a_press_that_stays_on_the_slide_starts_its_time_again():
    """Left on the first slide goes nowhere, and the show still runs on."""
    body = DECK.split("  function go(n){", 1)[1].split("\n  }\n", 1)[0]
    src = ("function go(at,n){var cur=at,armed=1,mode='view',"
           "pres={slides:[{},{}]};"
           "function autoStop(){armed=0;} function autoArm(){armed=1;}"
           "function move(n){" + body + "\n}\nmove(n);return [cur,armed];}")
    assert run_fn(src, "go", [[0, -1], [1, 5]]) == [[0, 1], [1, 1]]
