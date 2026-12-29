"""A code walkthrough, line by line.

A code box's steps: at each, some lines are lit and the rest dimmed, with a
few words under the code. The show's clicks go through them. Here: what a
step's lines are, how the steps follow the code as it is edited, the clicks
they take, the file's schema, and the effects a .pptx has.
tests/test_code_walkthrough_in_a_browser.py drives the rest.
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

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations

DECK = assets.deck_js()
SRC = "\n".join(lift_fn(DECK, n) for n in (
    "cwOf", "cwClicks", "cwRows", "cwSpans", "cwText", "cwLit", "cwSay",
    "cwFollow", "cbSrcLines", "extraStops")) + """
function textPages(a){return [a];}
function flipFrames(a){return a.frames;}
function chartSeriesCount(a){return a.n;}
"""


def _run(body: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(SRC + "\n" + body, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_doors():
    assert "53f-code-walk" in assets.DECK_PARTS
    html = assets.load("html/deck.html")
    # a tile beside Run as animation, on the row at 1300 px (not under More)
    run = html.split('rbn-cb-run" data-tab="code"', 1)[1]
    run = run.split('<span class="rbn-lab">', 1)[0]
    # (its one word may break in the middle, so the tile is no wider than
    # the others and the row keeps them all)
    assert 'id="cb-walk"' in run
    assert "<span>Walk<wbr>through</span></button>" in run
    assert run.index('id="cb-runclick"') < run.index('id="cb-walk"')
    assert run.index('id="cb-walk"') < run.index('id="cb-sliders"')
    anim = html.split('rbn-cwfx" data-tab="animation"', 1)[1]
    anim = anim.split('<span class="rbn-lab">', 1)[0]
    assert 'id="anim-walk"' in anim
    assert "<span>Code walkthrough</span>" in anim
    assert 'id="cwpane"' in html and 'id="cwpane-body"' in html
    assert "    cwBoot();" in DECK.split("var EDITOR_TOOLS=[")[1]
    # a board and a document have no clicks
    kinds = assets.load("js/deck/57g-kinds.js")
    assert kinds.count("'#cb-walk','.rbn-cwfx'") == 2


def test_what_a_step_lights():
    got = _run("""console.log(JSON.stringify(
      ['3-5, 8','8,3-4 5','5-3','',null,'a','0','2\\u20134','1-2,2-3,9']
      .map(function(l){return [cwText(cwSpans(l)),cwSay({l:l})];})));""")
    assert got == [["3-5, 8", "Lines 3 to 5 and 8"],
                   ["3-5, 8", "Lines 3 to 5 and 8"],
                   ["3-5", "Lines 3 to 5"], ["", "All the code"],
                   ["", "All the code"], ["", "All the code"],
                   ["", "All the code"], ["2-4", "Lines 2 to 4"],
                   ["1-3, 9", "Lines 1 to 3 and 9"]]
    assert _run("console.log(JSON.stringify([cwSay({o:1}),cwSay({l:'7'})]));"
                ) == ["Output", "Line 7"]


def test_the_clicks_it_takes():
    got = _run("""
      var c={k:'code',walk:{s:[{l:'1'},{l:'2'},{o:1}]}};
      var f={k:'code',walk:{s:[{l:'1'},{l:'2'},{o:1}],f:1}};
      console.log(JSON.stringify([extraStops(c),extraStops(f),
        extraStops({k:'code'}),extraStops({k:'code',walk:{s:[]}}),
        extraStops({k:'code',walk:'x'}),extraStops({k:'text',walk:c.walk}),
        cwRows({k:'code',walk:{s:[{}],r:8}}),
        cwRows({k:'code',walk:{s:[{}],r:1}}),cwRows({k:'code'})]));""")
    assert got == [3, 2, 0, 0, 0, 0, 8, 0, 0]


@pytest.mark.parametrize("now, lines", [
    # lines put in above: every step below them moves
    ("new\nnew2\na\nb\nc\nd\ne", ["4-5", "7", "3"]),
    # one put in inside a step: the step has it
    ("a\nb\nmid\nc\nd\ne", ["2-4", "6", "1"]),
    # words changed on a lit line: nothing moves
    ("a\nB!\nc\nd\ne", ["2-3", "5", "1"]),
    # a line of a step taken out
    ("a\nc\nd\ne", ["2", "4", "1"]),
    # all of a step taken out: it lights none, and says so
    ("a\nd\ne", ["0", "3", "1"]),
    # added at the end
    ("a\nb\nc\nd\ne\nf\ng", ["2-3", "5", "1"]),
])
def test_the_steps_follow_the_code(now, lines):
    got = _run("""
      var a={k:'code',walk:{s:[{l:'2-3'},{l:'5'},{l:'1'},{o:1},{}]}};
      cwFollow(a,'a\\nb\\nc\\nd\\ne',""" + json.dumps(now) + """);
      console.log(JSON.stringify(a.walk.s));""")
    assert [s.get("l") for s in got[:3]] == lines
    assert got[3:] == [{"o": 1}, {}]


def test_the_file_keeps_the_steps_and_the_schema_knows_them():
    a = {"k": "code", "x": 10, "y": 10, "text": "a\nb", "walk": {
        "s": [{"l": "1", "t": "words"}, {"o": 1}], "f": 1, "r": 6}}
    deck = {"name": "d", "slides": [{"layout": "blank", "panes": [],
                                     "annots": [a]}]}
    assert validate_deck(deck) == []
    assert as_presentations([deck])[0]["slides"][0]["annots"][0] == a
    deck["slides"][0]["annots"] = [
        {**a, "walk": {"s": ["x", {"l": 3}], "r": "many"}},
        {"k": "text", "x": 1, "y": 1, "text": "t", "walk": {"f": 1}}]
    got = {(p.path.split("annots")[1], p.level) for p in validate_deck(deck)}
    assert got == {("[0].walk.s[0]", "error"), ("[0].walk.s[1].l", "error"),
                   ("[0].walk.r", "error"), ("[1].walk.s", "error"),
                   ("[1].walk", "warn")}


def test_a_pptx_has_the_going_as_powerpoints_own():
    out, _ = build_pptx({"title": "t", "bg": "#ffffff", "slides": [{
        "bg": "#ffffff", "items": [
            {"t": "text", "x": 5, "y": 5, "w": 40, "h": 20, "text": "step 2",
             "animStep": 1, "animType": "appear"},
            {"t": "text", "x": 5, "y": 5, "w": 40, "h": 20, "text": "step 1",
             "animStep": 0, "animType": "appear", "exitStep": 1},
            {"t": "text", "x": 5, "y": 5, "w": 40, "h": 20, "text": "rest",
             "exitStep": 0}]}]})
    x = zipfile.ZipFile(io.BytesIO(out)).read("ppt/slides/slide1.xml").decode()
    # two clicks, each with a coming and a going
    assert x.count('nodeType="clickEffect"') == 2
    assert x.count('nodeType="withEffect"') == 2
    gone = re.findall(r'presetID="10" presetClass="exit" presetSubtype="0" '
                      r'fill="hold" grpId="1".*?spid="(\d+)"', x)
    came = re.findall(r'presetID="1" presetClass="entr".*?spid="(\d+)"', x)
    assert came == ["3", "2"] and gone == ["4", "3"]
    assert x.count('<p:animEffect transition="out" filter="fade">') == 2
    assert x.count('<p:strVal val="hidden"/>') == 2
    # a build-list line for each group of effects a shape has
    assert ('<p:bldP spid="2" grpId="0"/>'
            '<p:bldP spid="3" grpId="0" animBg="1"/>'
            '<p:bldP spid="3" grpId="1" animBg="1"/>'
            '<p:bldP spid="4" grpId="1" animBg="1"/>') in x


def test_a_slide_with_no_going_is_written_as_it_was():
    out, _ = build_pptx({"title": "t", "bg": "#ffffff", "slides": [{
        "bg": "#ffffff", "items": [
            {"t": "text", "x": 5, "y": 5, "w": 40, "h": 20, "text": "in",
             "animStep": 0, "animType": "fade"}]}]})
    x = zipfile.ZipFile(io.BytesIO(out)).read("ppt/slides/slide1.xml").decode()
    assert "exit" not in x and '<p:bldP spid="2" grpId="0"/>' in x
