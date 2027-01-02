"""A slide as a picture: the parts that need no browser.

The entry points are where exports and a slide's own verbs are (File's
export rows, Home, the strip's menus, the sorter, a board's Home), the
pictures are drawn from the pages every export is drawn from, and the pure
sums (a path made bigger in one direction, the rules a page takes from the
app's styles, what XML will not hold, a font's outlines) are run as they
ship. The pictures themselves are looked at in
test_slide_picture_in_a_browser.py.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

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


def test_the_doors_are_where_exports_and_slides_are():
    for door in ("mi-pic", "mi-pic-copy", "hm-pic", "hm-pic-copy",
                 "hm-pic-save", "sb-pic", "sb-pic-copy", "sb-pic-save",
                 "pic-dlg"):
        assert HTML.count(f'id="{door}"') == 1, door
    # both strip menus, and the sorter
    assert DECK.count("spMenuRows(row,i);") == 2
    assert "['pic','image','Pictures'" in DECK
    # a notes page has no slide; a live presentation whose copies are off
    # has none of them
    notes = DECK[DECK.index("KIND_OFF.notes=["):][:400]
    assert "'#mi-pic','#mi-pic-copy'" in notes
    css = assets.deck_css()
    for door in ("#mi-pic", "#mi-pic-copy", "#hm-picwrap", "#sb-picwrap"):
        assert f".deck.live-nocopy {door}" in css, door
    for fn in ("spStart", "spOpen"):
        assert "liveNoCopy()" in lift_fn(DECK, fn), fn


def test_a_picture_is_drawn_from_the_pages_every_export_is():
    body = lift_fn(DECK, "spBuild")
    assert ("buildPrintRoot({ents:ents,noCrop:1,board:board,links:links})"
            in body)
    assert "afterTypeset(root,res)" in body
    # the dialog's keys stop at the dialog
    assert "#pic-dlg," in DECK[DECK.index("var DLG_KEYED="):][:700]


def test_a_page_drawn_for_an_export_keeps_its_own_arrows():
    """Every exported page with a notebook figure on it keeps its own arrows
    once the figure has been fitted, not the arrows of the slide on
    screen."""
    body = lift_fn(DECK, "scheduleArrowRedraw")
    assert "closest('.sv-pic,.print-page')" in body


def test_a_placed_cell_has_no_frame_on_an_exported_page():
    css = assets.deck_css()
    assert ".print-page .an-cell:not(.empty){border:none;background:none;}" \
        in css
    assert ".print-page .an-cellhead{display:none;}" in css


def test_a_path_is_made_bigger_and_its_arcs_are_curves():
    out = _run("\n".join(lift_fn(DECK, n) for n in
                         ("vgN", "vgArc", "vgPathScale")) + """
      var out=[vgPathScale('M0 0L10 5H20V30Z',2,3),
        vgPathScale('m1 1 2 2 -1-1z',2,2),
        vgPathScale('M0 0C1 1 2 2 3 3S5 5 6 6',1,2),
        vgPathScale('M0 0Q5 5 10 0T20 0',2,1),
        vgPathScale('M10 0A10 10 0 0 1 0 10',1,1),
        vgPathScale('M0 0L1',1,1),vgPathScale('M0 0X1 1',1,1)];""")
    assert out[0] == "M0 0L20 15L40 15L40 90Z"
    assert out[1] == "M2 2L6 6L4 4Z"
    assert out[2] == "M0 0C1 2 2 4 3 6C4 8 5 10 6 12"
    assert out[3] == "M0 0Q10 5 20 0Q30 -5 40 0"
    # a quarter of a circle, as the one cubic everyone draws it with
    assert out[4].startswith("M10 0C")
    n = [float(v) for v in out[4][6:].replace("C", " ").split()]
    k = 4 / 3 * math.tan(math.pi / 8) * 10
    assert n == pytest.approx([10, k, k, 10, 0, 10], abs=0.002)
    assert out[5] == out[6] == ""                # not a path: left alone


def test_each_kind_of_line_under_words():
    """An SVG knows one line under words. The others are drawn, as thick and
    in the places the browser has them."""
    out = _run("\n".join(lift_fn(DECK, n) for n in
                         ("vgN", "vgDash", "vgRule")) + """
      function vgFill(k,c){return ' '+k+'="'+c+'"';}
      var out=['solid','double','wavy','dotted','dashed'].map(function(st){
        return vgRule(st,10,110,50.2,2,'red');}).concat(
        vgDash('solid',2,100),vgDash('dashed',2,100),vgDash('dashed',2,100,true),
        vgDash('dotted',6,100));""")
    one, two, wave, dots, dashes = out[:5]
    assert one == {"x": '<rect x="10" y="50" width="100" height="2" '
                        'fill="red"/>', "y": 50, "h": 2}
    assert two["x"].count("<rect") == 2 and two["h"] == 5
    assert [float(v) for v in re.findall(r' y="([\d.]+)"', two["x"])] \
        == [50, 53]
    # whole waves, past the end of the words (where they are cut)
    x = [float(v) for v in re.findall(r"([\d.]+) 53\.5", wave["x"])]
    assert x[0] == 10 and x[-1] >= 110 and 'stroke-width="2"' in wave["x"]
    assert len({round(b - a, 3) for a, b in
                zip(x, x[1:], strict=False)}) == 1
    for d in (dots, dashes):
        assert re.search(r'x1="10" y1="51" x2="110" y2="51"', d["x"]), d
    # a whole number of dashes, with one at each end
    none, border, words, round_ = out[5:]
    assert none == ""
    for d in (border, words):
        on, off = map(float, re.search(
            r'dasharray="([\d.]+) ([\d.]+)"', d).groups())
        n = (100 + off) / (on + off)
        assert n == pytest.approx(round(n), abs=0.01), d
    # (the gaps under words are shorter than a border's)
    assert float(words.split()[-1].strip('"')) < \
        float(border.split()[-1].strip('"'))
    assert "stroke-linecap" in round_


def test_the_rules_a_page_uses_are_cut_out_whole():
    # (its own braces are in quotes, so it is cut out by what follows it)
    cut = DECK[DECK.index("function spCssSplit("):
               DECK.index("function spCssFor(")]
    out = _run(lift_fn(DECK, "vgSplit") + cut + r"""
      var window={matchMedia:function(q){return {matches:/screen/.test(q)};}};
      var css='@charset "x";/* a } comment */.a,.b:is(.c,.d){color:red}'
        +'@media screen{.e{content:"}{"}}@media print{.f{x:y}}'
        +'@supports (gap:1px){.g{gap:1px}}'
        +'@font-face{font-family:X;src:url(https://x/y.woff)}'
        +'@font-face{font-family:Y;src:url(data:font/woff;base64,AA)}'
        +'@keyframes k{from{a:b}}@counter-style jv{system:extends decimal}'
        +'.h{background:url("data:image/svg+xml;utf8,<a;{}>")}';
      var out=spCssSplit(css);""")
    assert [r.get("s") for r in out] == [
        [".a", ".b:is(.c,.d)"], [".e"], None, None, None, [".h"]]
    assert out[1]["t"] == '.e{content:"}{"}'
    assert out[2]["h"] == "@supports (gap:1px)"
    assert out[2]["k"][0]["t"] == ".g{gap:1px}"
    assert "base64,AA" in out[3]["t"] and "counter-style" in out[4]["t"]
    assert out[5]["t"].endswith('{}>")}')


def test_the_picture_is_xml_whatever_is_on_the_slide():
    out = _run(lift_fn(DECK, "spXmlClean") + r"""
      var out=[spXmlClean('a\u0000b\u000bc\td\n'),spXmlClean('\ud83d\ude00'),
        spXmlClean('x\ud83dy'),spXmlClean('\ude00z')];""")
    assert out == ["abc\td\n", "\U0001f600", "x\ufffdy", "\ufffdz"]


def test_list_markers_are_the_browsers():
    out = _run("\n".join(lift_fn(DECK, n) for n in
                         ("vgRoman", "vgAlpha", "vgMarkText")) + """
      var n=0;function vgCount(){return n;}
      function t(type,v){n=v;return vgMarkText(null,null,type);}
      var out=[t('decimal',3),t('lower-alpha',28),t('upper-roman',14),
        t('lower-roman',9),t('jv-paren',2),t('"- "',1),
        t('decimal-leading-zero',4),t('hebrew',1)];""")
    assert out == ["3. ", "ab. ", "XIV. ", "ix. ", "2) ", "- ", "04. ", ""]


def test_an_equations_glyph_is_read_out_of_a_font():
    """A CFF charstring with a width, hints, every kind of curve and a
    subroutine, as MathJax's faces hold."""
    out = _run(lift_fn(DECK, "vgOutline") + """
      var sub=new Uint8Array([139+10,139,5,11]);          // 10 0 rlineto return
      var bias=107;
      var ch=new Uint8Array([
        139+50,139+1,139+2,1,                 // width 50, hstem
        139+0,139+0,21,                       // rmoveto 0 0
        139+10,139+20,6,                      // 10 hlineto, 20 vertical
        139-107,10,                           // callsubr 0
        139+1,139+2,139+3,139+4,139+5,139+6,8, // rrcurveto
        139+5,139+6,139+7,139+8,31,           // hvcurveto
        14]);
      var out=vgOutline({chars:{get:function(){return ch;}},
        ls:{n:1,get:function(i){return i===0?sub:null;}},
        gs:{n:0,get:function(){return null;}}},1);""")
    assert out == [["M", 0, 0], ["L", 10, 0], ["L", 10, 20], ["L", 20, 20],
                   ["C", 21, 22, 24, 26, 29, 32],
                   ["C", 34, 32, 40, 39, 40, 47], ["Z"]]
