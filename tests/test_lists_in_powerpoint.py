"""A list's own look in a .pptx and back: markers of any kind, the words round
a number, distances, and the size and colour of a point's words. And what a
paragraph says for itself: how it lines up and its line spacing.

The paragraphs go the whole way: what the deck hands the writer (pptxParas),
the file, what the reader says of it and the paragraphs the deck makes of
that.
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

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from test_pptx_import import _to_pres

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

DECK = assets.deck_js()
VARS = ("LIST_KINDS", "PARA_LVL_MAX", "PARA_RINGS", "PARA_LC", "PARA_LOOK",
        "PARA_GAP", "PARA_PF", "PARA_AL", "PARA_CH", "PPTX_AL", "textPen")
FNS = ("listKind", "listIsOrdered", "paraRing", "paraDrawKind",
       "paraBaseKind", "paraPos", "paraHang", "parasMarks", "parasCodeEdges",
       "paraOwnMark", "paraMarkText", "paraMarkEnd", "textCan", "textEm", "paraLm",
       "paraLf", "paraEm", "paraLh", "paraPt", "paraTc", "paraPfw",
       "paraOpen", "paraNew", "parasHtml", "pptxParas", "pptxPoint",
       "pptxNumAs", "pptxMarkSame", "paraDrawH", "fmlRoom")


def _node(script: str):
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(
            "function tokVal(v){return v==='@accent'?'#39a9c0':v;}\n"
            + "\n".join([lift_var(DECK, v) for v in VARS]
                        + [lift_fn(DECK, f) for f in FNS])
            + """
            function pptxRunsOf(h){return [{t:h,b:false,i:false,u:false,
              strike:false,color:'',sup:false,sub:false,hl:'',em:1,
              link:null,font:'',fx:null}];}
            function pts(ps){return ps.map(function(p){
              return paraNew(p,p.h);});}
            """ + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _file(ps: list[dict], a: dict | None = None) -> bytes:
    paras = _node("console.log(JSON.stringify(pptxParas(pts("
                  + json.dumps(ps) + ")," + json.dumps(a or {}) + ")));")
    data, _ = build_pptx({
        "title": "t", "widthMm": 338.67, "heightMm": 190.5,
        "slides": [{"bg": "#ffffff", "items": [{
            "t": "text", "x": 5, "y": 5, "w": 60, "h": 40, "sizePct": 4,
            "color": "#1b2b44", "align": (a or {}).get("align", ""),
            "paras": paras}]}]})
    return data


def _slide(data: bytes) -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")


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


def _box(data: bytes) -> dict:
    spec = read_pptx(data, "x.pptx")["spec"]
    return _to_pres(spec)["pr"]["slides"][0]["annots"][0]


def _html(ps: list[dict]) -> str:
    return _node("console.log(JSON.stringify(parasHtml(pts("
                 + json.dumps(ps) + "))));")


DOT = {"list": "bullet", "lvl": 0}
NUM = {"list": "number", "lvl": 0}
RED = "#e11d48"
LOOKS = {
    "a symbol": [{**DOT, "lm": "\u2605", "lc": "#f59e0b"}] * 2,
    "a few letters": [{**DOT, "lm": "Q:", "lg": 0.5}] * 2,
    "an emoji": [{**DOT, "lm": "\U0001f331"}] * 2,
    "words round a number": [{**NUM, "lf": "Step #:", "li": 3}] * 3,
    "brackets": [{**NUM, "lf": "(#)"}] * 3,
    "letters in brackets": [{"list": "alpha", "lvl": 0, "lf": "#)"}] * 2,
    "how far in": [{**DOT, "li": 0.5, "lg": 1.5}] * 2,
    "the gap alone": [{**DOT, "lg": 1}] * 2,
    "how far alone": [{**NUM, "li": 3}] * 2,
    "room above": [{**DOT, "lt": 0.9}] * 2,
    "its words": [{**DOT, "wz": 1.4, "wc": RED}] * 2,
    "all of it, and levels": [
        {**DOT, "lm": "\u27a4", "lc": "#0a7d32", "ls": 1.3, "li": 1, "lg": 1,
         "lt": 0.5, "wz": 1.2, "wc": RED},
        {**DOT, "lvl": 1, "lm": "\u2013", "li": 2.5, "lg": 0.6, "wz": 0.9},
        {**DOT, "lvl": 1}, {"h": "under it", "lvl": 0}],
    "a first point bigger than the box": [
        {**DOT, "wz": 1.5}, {**DOT}, {**DOT, "wz": 0.8}]}


@pytest.mark.parametrize("name", LOOKS)
def test_a_point_s_look_comes_back(name):
    ps = [{"h": f"point {n}", **p} for n, p in enumerate(LOOKS[name])]
    got = _box(_file(ps))

    def bare(h):   # (the words' own colour may be said on them instead)
        h = re.sub(r"</?span[^>]*>", "", h)
        return [sorted(re.findall(r'data-\w+="[^"]*"', p)) + [
            re.sub(r"<[^>]*>", "", p)] for p in h.split("</p>")]
    assert bare(got["html"]) == bare(_html(ps))
    assert got["size"] == pytest.approx(4, abs=0.01)


def test_what_powerpoint_shows_of_them():
    x = _slide(_file([
        {**DOT, "h": "a", "lm": "\u2605", "li": 1, "lg": 1, "lt": 0.5,
         "wz": 1.5, "wc": RED, "ls": 2},
        {**DOT, "h": "b", "lm": "Q:"},
        {**NUM, "h": "c", "lf": "Step #:"}, {**NUM, "h": "d", "lf": "(#)"},
        {"list": "roman-upper", "lvl": 0, "h": "e", "lf": "#)"},
        {"list": "alpha", "lvl": 0, "h": "f", "lf": "Part #"}]))
    ps = re.findall(r"<a:p>(.*?)</a:p>", x)
    # words 2 em in, the marker its own width (0.55 em a letter here, at
    # twice the words' size, which is half as big again) and the gap before
    em = 0.04 * 6858000
    assert re.search(r'indent="(-?\d+)" marL="(\d+)"', ps[0]).groups() == (
        str(round(-(1 + 0.55 * 1.5 * 2) * em)), str(round(2 * em)))
    assert 'char="\u2605"' in ps[0] and '<a:buSzPct val="200000"/>' in ps[0]
    assert f'<a:spcPts val="{round(0.5 * 0.04 * 54000)}"/>' in ps[0]
    assert 'sz="3240"' in ps[0] and "E11D48" in ps[0]
    assert 'char="Q"' in ps[1]                  # the one it has room for
    assert [re.search(r'buAutoNum type="(\w+)"', p).group(1)
            for p in ps[2:]] == ["arabicPlain", "arabicParenBoth",
                                 "romanUcParenR", "alphaLcPeriod"]


def test_which_markers_powerpoint_has_is_known():
    cases = [(DOT, "bullet", True), ({**DOT, "lm": "\u2605"}, "bullet", True),
             ({**DOT, "lm": "Q:"}, "bullet", False),
             ({**NUM, "lf": "#)"}, "number", True),
             ({**NUM, "lf": "#"}, "number", True),
             ({**NUM, "lf": "#"}, "roman", False),
             ({**NUM, "lf": "Step #"}, "number", False)]
    got = _node("console.log(JSON.stringify(" + json.dumps(
        [[p, k] for p, k, _ in cases])
        + ".map(function(c){return pptxMarkSame(c[0],c[1]);})));")
    assert got == [same for _, _, same in cases]


def test_a_point_changed_in_powerpoint_is_powerpoint_s():
    ps = [{**DOT, "h": "one", "lm": "\u2605", "li": 1, "lg": 1, "wz": 1.5},
          {"h": "two", "lvl": 0}]
    data = _file(ps)
    mar = re.search(r'marL="\d+"', _slide(data)).group(0)
    got = _box(_edited(data, mar, 'marL="914400"'))["html"]
    # its marker is still a star, its words as big, and where they are is
    # where PowerPoint put them
    assert 'data-lm="\u2605"' in got
    assert 'data-li="' not in got and "data-wz" not in got


@pytest.mark.parametrize("kind,lst,round_", [
    ("arabicPlain", "number", "#"), ("arabicParenBoth", "number", "(#)"),
    ("arabicParenR", "paren", None), ("arabicPeriod", "number", None),
    ("alphaUcParenR", "alpha-upper", "#)"),
    ("romanLcParenBoth", "roman", "(#)"),
    ("romanUcPeriod", "roman-upper", None), ("ea1ChsPeriod", "number", None)])
def test_powerpoint_s_numberings(kind, lst, round_):
    data = _file([{**NUM, "h": "one"}, {**NUM, "h": "two"}])
    got = _box(_edited(data, 'type="arabicPeriod"', f'type="{kind}"'))["html"]
    assert got.count(f'data-list="{lst}"') == 2
    lf = re.search(r'data-lf="([^"]*)"', got)
    assert (lf.group(1) if lf else None) == round_


@pytest.mark.parametrize("ch,lm", [
    ("\u2756", "\u2756"), ("\u2022", None), ("\u25aa", None),
    ("\uf0b7", None), ("&gt;", "\u203a")])
def test_a_bullet_of_powerpoint_s_that_is_none_of_ours(ch, lm):
    data = _file([{**DOT, "h": "one"}, {**DOT, "h": "two"}])
    got = _box(_edited(data, 'char="&#8226;"', f'char="{ch}"'))["html"]
    hit = re.search(r'data-lm="([^"]*)"', got)
    assert (hit.group(1) if hit else None) == lm


def test_a_paragraph_s_own_alignment_and_lines():
    ps = [{"h": "a", "lvl": 0, "al": "c"}, {"h": "b", "lvl": 0},
          {"h": "c", "lvl": 0, "al": "r", "lh": 1.5},
          {"h": "d", "lvl": 0, "al": "j"}, {"h": "e", "lvl": 0}]
    data = _file(ps)
    assert re.findall(r'algn="(\w+)"', _slide(data)) == [
        "ctr", "l", "r", "just", "l"]
    got = _box(data)
    assert got.get("align") in (None, "left")
    assert re.findall(r"<p([^>]*)>(\w)", got["html"]) == [
        (' data-al="c"', "a"), ("", "b"), (' data-al="r" data-lh="1.5"', "c"),
        (' data-al="j"', "d"), ("", "e")]


def test_a_marker_of_words_has_the_room_it_needs():
    got = _node("""
      var out=[];
      [[{list:'number'},'Step 1',''],[{list:'number',li:3.3},'1)','Step 1'],
       [{list:'bullet'},'\\u2605',''],[{list:'bullet',li:2},'\\u2605','Q:'],
       [{list:'number',lvl:1},'Step 1','']].forEach(function(c){
        fmlRoom(c[0],c[1],{},c[2]);out.push(c[0].li==null?null:c[0].li);});
      console.log(JSON.stringify(out));""")
    # six letters at 0.55 em each, and what a shorter one gives back
    assert got == [3.3, None, None, 2, 3.3]
