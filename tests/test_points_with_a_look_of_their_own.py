"""A point's own look: any symbol, the words round a number, how far in it
is, how far its words are from it, the space above it, and its words' size
and colour.

Each is kept on the point's own paragraph, beside its marker's kind
(PARA_LOOK in 20-notes-and-tables.js), so taking one point out of a list, or
typing a plain line after it, leaves the others as they were, and a build
that knows none of it still draws the list.
"""
from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn, lift_var, run_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_FNS = ("listKind", "listIsOrdered", "paraRing", "paraDrawKind",
        "paraBaseKind", "paraPos", "paraHang", "parasMarks", "paraListSet",
        "paraNew", "paraMarkText", "paraCss", "paraLh", "paraPt", "paraTc",
        "paraPfw", "parasCodeEdges", "paraOpen", "parasHtml", "paraKey",
        "paraLm", "paraLf", "paraEm", "paraLooks", "paraLookCopy",
        "paraLookTake", "paraOwnMark", "paraInLine", "paraAttrs",
        "paraAttrsSet")
_VARS = ("LIST_KINDS", "PARA_RINGS", "PARA_LVL_MAX", "PARA_CH", "PARA_LST",
         "PARA_LN", "PARA_PF", "PARA_LC", "PARA_LOOK", "PARA_GAP")


def _js(body: str):
    """`body`, the inside of a function of no arguments, beside the
    paragraph model as it ships."""
    src = assets.deck_js()
    pre = ("\n".join(lift_var(src, v) for v in _VARS) + "\n"
           + "\n".join(lift_fn(src, f) for f in _FNS
                       if f not in ("paraAttrs", "paraAttrsSet")) + "\n"
           + "function tokVal(v){return v;}\n")
    return run_fn("function go(){" + pre + body + "}", "go", [[]])[0]


def test_every_setting_is_kept_on_the_paragraph():
    html = _js("""
      var p=paraNew({lvl:1,list:'bullet',lm:'\u2605',li:2.5,lg:0.6,lt:0.4,
        wz:0.85,wc:'@quiet'},'words');
      var n=paraNew({list:'number',lf:'Step #:'},'words');
      return [paraOpen(p),paraOpen(n)];""")
    assert html[0] == ('<p data-lvl="1" data-list="bullet" data-lm="\u2605" '
                       'data-li="2.5" data-lg="0.6" data-lt="0.4" '
                       'data-wz="0.85" data-wc="@quiet">')
    assert html[1] == '<p data-list="number" data-lf="Step #:">'


def test_a_plain_line_keeps_none_of_it():
    got = _js("""
      var p=paraNew({lm:'x',li:2,wc:'red'},'words');
      var q=paraNew({list:'bullet',lm:'x',li:2,ls:2,lc:'red'},'words');
      paraListSet(q,'');
      return [paraOpen(p),paraOpen(q),paraLooks(q)];""")
    assert got == ["<p>", "<p>", False]


@pytest.mark.parametrize("given,kept", [
    ("\u2605", "\u2605"),
    # a symbol is text in an attribute and in a style: nothing in it can
    # end either
    ('"><img src=x onerror=alert(1)>', "\u203a\u2039imgsrc=xon"),
    ('a\\"b', "ab"), ("a b\u00a0c\n", "abc"), ("&lt;", "lt;"),
    ("\U0001f469\u200d\U0001f680", "\U0001f469\u200d\U0001f680"),
])
def test_a_symbol_cannot_carry_markup(given, kept):
    assert _js(f"return paraLm({json.dumps(given)});") == kept


@pytest.mark.parametrize("given,kept", [
    ("Step #:", "Step #:"), ("(#)", "(#)"), ("#", "#"),
    # where the number goes is said once
    ("Step", ""), ("# of #", ""), ("x" * 24 + "#", ""),
    ('#"><b', "#\u203a\u2039b"),
])
def test_the_words_round_a_number_name_it_once(given, kept):
    assert _js(f"return paraLf({json.dumps(given)});") == kept


def test_a_number_out_of_range_is_no_setting():
    got = _js("""
      return [-1,25,'x','',null,'2.345','0'].map(function(v){
        var p=paraNew({list:'bullet',li:v},'w');return p.li===undefined?null:p.li;})
      .concat([1,0.2,4,'0.5'].map(function(v){
        var p=paraNew({list:'bullet',wz:v},'w');return p.wz===undefined?null:p.wz;}));
      """)
    assert got == [None, None, None, None, None, 2.35, 0,
                   None, None, None, 0.5]


def _css(points: str, in_line: bool = False) -> list[str]:
    return _js("var ps=" + points + """.map(function(a){return paraNew(a,'w');}),
      mk=parasMarks(ps),cnt={v:0},box=""" + json.dumps(in_line) + """;
      return ps.map(function(p,i){return paraCss(p,mk[i],cnt,box);});""")


def test_a_list_told_nothing_is_drawn_as_it_always_was():
    css = _css("[{list:'bullet'},{list:'bullet',lvl:1},{list:'number'}]")
    assert css[0] == "margin-left:var(--an-m0,1.7em);list-style-type:disc;"
    assert css[1] == "margin-left:var(--an-m1,3.2em);list-style-type:circle;"
    assert css[2].startswith(
        "margin-left:var(--an-m0,1.7em);list-style-type:decimal;")


def test_a_distance_is_the_boxs_whatever_size_the_words_are():
    """li and lg are in em of the box's type and a paragraph's own em is its
    words', so smaller words leave the marker where it was."""
    css = _css("[{list:'bullet',li:2,lg:0.5},{list:'bullet',li:2,lg:0.5,wz:0.5}]")
    assert css[0].startswith("margin-left:2em;padding-left:0.5em;")
    assert css[1].startswith("margin-left:4em;padding-left:1em;")
    assert "font-size:0.5em;" in css[1]
    # the marker ends where its text does: no space is drawn after it
    assert 'list-style-type:"\u2022";' in css[0]


def test_the_gap_alone_leaves_the_marker_where_the_page_puts_it():
    css = _css("[{list:'bullet',lg:1}]")[0]
    assert css.startswith(
        "margin-left:calc(var(--an-m0,1.7em) - 0.25em);padding-left:1em;")


def test_a_marker_stays_beside_words_that_are_not_at_the_left():
    """Hung in the margin it would be left behind there. The box says so of
    its points (its own style, which a dot takes on), and a point's own
    alignment beats it."""
    def places(css):
        return [re.findall(r"list-style-position:([^;]*);", c) for c in css]

    points = ("[{list:'bullet'},{list:'number'},{list:'bullet',al:'c'},"
              "{list:'number',al:'r'},{list:'bullet',al:'j'},"
              "{list:'number',al:'j'}]")
    assert places(_css(points)) == [
        [], ["var(--an-lsp,outside)"], ["inside"], ["inside"], [],
        ["var(--an-lsp,outside)"]]
    assert places(_css(points, in_line=True)) == [
        [], ["inside"], [], ["inside"], ["outside"], ["outside"]]


def test_in_the_line_there_is_no_distance_of_a_points_own():
    left, centred = _css("[{list:'number',lf:'(#)',li:3,lg:1},"
                         "{list:'number',lf:'(#)',li:3,lg:1,al:'c'}]")
    assert left.startswith("margin-left:3em;padding-left:1em;")
    assert 'list-style-type:"(1)";list-style-position:outside;' in left
    assert centred.startswith("margin-left:var(--an-m0,1.7em);")
    assert 'list-style-type:"(2)\u00a0";list-style-position:inside;' in centred


def test_a_symbol_and_a_pattern_are_the_marker():
    css = _css("[{list:'bullet',lm:'\u2605'},{list:'number',lf:'Step #:'},"
               "{list:'number',lf:'Step #:'},{list:'alpha',lf:'(#)'}]")
    assert 'list-style-type:"\u2605\u00a0";' in css[0]
    assert 'list-style-type:"Step 1:\u00a0";' in css[1]
    assert 'list-style-type:"Step 2:\u00a0";' in css[2]
    assert 'list-style-type:"(a)\u00a0";' in css[3]


def test_a_point_moved_to_a_level_looks_as_the_points_there_do():
    got = _js("""
      var there=paraNew({lvl:1,list:'dash',lc:'red',li:3},'');
      function near(l,ord){return l===1&&!ord?there:null;}
      var p=paraNew({lvl:1,list:'bullet',lm:'\u2605',ls:2,li:1},'w');
      paraLookTake(p,0,near);
      var q=paraNew({lvl:2,list:'bullet',lm:'\u2605',li:1},'w');
      paraLookTake(q,0,near);
      var r=paraNew({lvl:1,list:'bullet'},'w');
      paraLookTake(r,0,function(){return paraNew({lvl:1,list:'dash'},'');});
      return [paraOpen(p),paraOpen(q),paraOpen(r)];""")
    assert got[0] == ('<p data-lvl="1" data-list="dash" data-lc="red" '
                      'data-li="3">')
    # nobody at that level yet: its own look, as far in again a level
    assert got[1] == '<p data-lvl="2" data-list="bullet" data-lm="\u2605" data-li="4">'
    # two points that say nothing of their look keep their own kinds
    assert got[2] == '<p data-lvl="1" data-list="bullet">'


def test_a_kind_picked_takes_the_place_of_a_symbol():
    got = _js("""
      var p=paraNew({list:'number',lf:'Step #:',start:4,lc:'red'},'w');
      paraListSet(p,'square');
      var q=paraNew({list:'bullet',lm:'x',li:2},'w');paraListSet(q,'dash');
      return [paraOpen(p),paraOpen(q)];""")
    assert got == ['<p data-list="square" data-lc="red">',
                   '<p data-list="dash" data-li="2">']
