"""A point's own look in a Word file (57j7-word-lists.js): its list's level
says the marker, its colour and size, and where it and the words stand.

Pure arithmetic and markup, so the functions that ship are run. Reading it
back needs a page (test_word_keeps_every_look_in_a_browser.py).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from helpers_js import js_engine, lift_fn, lift_var, run_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_FNS = ("listKind", "listIsOrdered", "paraRing", "paraDrawKind", "paraPos",
        "parasMarks", "paraNew", "paraLm", "paraLf", "paraEm", "paraLooks",
        "paraMarkEnd", "paraPt", "paraLh", "paraTc", "paraPfw",
        "parasCodeEdges", "paraOwnMark", "paraMarkText", "dxHex", "dxEsc",
        "dxPoint", "dxNsid", "dxNumbering", "dxLists", "dxPointWords", "dxPointMark")
_VARS = ("LIST_KINDS", "PARA_RINGS", "PARA_LVL_MAX", "PARA_CH", "PARA_LC",
         "PARA_LST", "PARA_LN", "PARA_PF", "PARA_LOOK", "PARA_GAP",
         "DX_NF", "DX_W", "DX_XML")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _js(body: str, given: object = None):
    """`body`, the inside of a function of `A`, beside the functions as they
    ship."""
    src = assets.deck_js()
    pre = ("\n".join(lift_var(src, v) for v in _VARS) + "\n"
           + "\n".join(lift_fn(src, f) for f in _FNS) + "\n"
           + "function tokVal(v){return v==='@accent'?'#39a9c0':v;}\n")
    return run_fn("function go(A){" + pre + body + "}", "go", [[given]])[0]


def _numbering(starts):
    """The list part for the lists in `starts`: {numId: {level: what it
    says}}, and the lists' own ids."""
    root = ET.fromstring(_js("return dxNumbering(A);", starts).split("?>", 1)[1])
    kinds = {}
    for a in root.findall(f"{W}abstractNum"):
        levels = []
        for lv in a.findall(f"{W}lvl"):
            ind = lv.find(f"{W}pPr/{W}ind")
            look = lv.find(f"{W}rPr")
            levels.append({
                "t": lv.find(f"{W}lvlText").get(f"{W}val"),
                "fmt": lv.find(f"{W}numFmt").get(f"{W}val"),
                "jc": lv.find(f"{W}lvlJc").get(f"{W}val"),
                "left": int(ind.get(f"{W}left")),
                "hang": int(ind.get(f"{W}hanging")),
                "suff": lv.find(f"{W}suff") is not None,
                "look": {k.tag.replace(W, ""): k.get(f"{W}val")
                         for k in (look if look is not None else ())}})
        ns = a.find(f"{W}nsid")
        kinds[a.get(f"{W}abstractNumId")] = (
            levels, ns.get(f"{W}val") if ns is not None else "")
    return {n.get(f"{W}numId"): kinds[n.find(f"{W}abstractNumId").get(f"{W}val")]
            for n in root.findall(f"{W}num")}


def test_a_plain_point_says_nothing():
    said = _js("""return [paraNew({list:'bullet'},'a'),
      paraNew({list:'bullet',lt:1},'a'),paraNew({},'a')].map(function(p){
        return dxPoint(p,24);});""")
    assert said == [None, None, None]


def test_what_a_point_says_of_its_marker():
    star, red, big, step, near = _js("""return [
      {list:'bullet',lm:'\u2605'},{list:'bullet',lc:'@accent'},
      {list:'bullet',ls:1.5,wz:2},{list:'number',lf:'Step #:'},
      {list:'bullet',li:2,lg:0.5}].map(function(p){
        return dxPoint(paraNew(p,'words'),24);});""")
    assert star == {"t": "\u2605"}
    assert red == {"c": "39A9C0"}                # a deck colour, resolved
    assert big == {"z": 72}                      # times its words', times ours
    # a long marker is where the page has it: there is no room where a
    # short one begins
    assert step["t"] == "Step #:" and step["em"] == 240 and step["gap"] == 60
    assert near["at"] == 480 and near["gap"] == 120


def test_a_lists_level_has_the_marker_colour_size_and_place():
    lists = _numbering([
        {"id": 3, "kind": "bullet", "lvl": 0, "look": {"t": "\u2605",
                                                      "c": "D62828", "z": 40}},
        {"id": 4, "kind": "number", "lvl": 1, "n": 1,
         "look": {"t": "Step #:", "at": 700, "gap": 90, "em": 240}},
        {"id": 5, "kind": "bullet", "lvl": 0,
         "look": {"at": 240, "gap": 0, "em": 240}}])
    plain, _ = lists["1"]
    assert [lv["t"] for lv in plain[:3]] == ["\u2022", "\u25e6", "\u25aa"]
    assert {lv["jc"] for lv in plain} == {"left"}
    assert [lv["left"] for lv in plain[:2]] == [720, 1080]
    star, ours = lists["3"]
    assert {lv["t"] for lv in star} == {"\u2605"}
    assert star[0]["look"] == {"color": "D62828", "sz": "40"}
    assert ours.startswith("4A56") and lists["1"][1] == ""
    # a number keeps the words round it at every level, each with its own
    # number, and is set right where the point's marker ends
    step = lists["4"][0]
    assert step[1]["t"] == "Step %2:" and step[2]["t"] == "Step %3:"
    assert step[1]["jc"] == "right"
    assert (step[1]["left"], step[1]["hang"]) == (790, 90)
    # one level further in is as much further in as it is on the page
    assert step[2]["left"] - step[1]["left"] == 300
    # no room between a marker and its words is no tab between them
    assert lists["5"][0][0]["suff"] and not step[1]["suff"]


def test_points_of_one_look_are_one_list():
    got = _js("""
      var made=[],n=3,ps=A.map(function(p){return paraNew(p,'words');}),
        marks=parasMarks(ps),lists=dxLists(function(kind,lvl,at,look){
          made.push([kind,lvl,at||0,look?look.t||look.c:'']);return n++;},
          function(){return 24;});
      return [ps.map(function(p,i){return lists.of(p,marks[i]);}),made];""", [
        {"list": "bullet"}, {"list": "bullet", "lm": "\u2605"},
        {"list": "bullet"}, {"list": "bullet", "lm": "\u2605"},
        {"list": "bullet", "lc": "#d62828"}])
    assert got[0] == [1, 3, 1, 3, 4]
    assert got[1] == [["bullet", 0, 0, "\u2605"], ["bullet", 0, 0, "D62828"]]


def test_a_number_in_another_look_goes_on_counting():
    got = _js("""
      var made=[],n=3,ps=A.map(function(p){return paraNew(p,'words');}),
        marks=parasMarks(ps),lists=dxLists(function(kind,lvl,at,look){
          made.push([at,look?look.t||look.c:'']);return n++;},
          function(){return 24;});
      return [ps.map(function(p,i){return lists.of(p,marks[i]);}),made];""", [
        {"list": "number"}, {"list": "number"},
        {"list": "number", "lc": "#d62828"}, {"list": "number"}])
    # the third is red in a list that starts at 3, and the fourth, plain
    # again, in one that starts at 4
    assert got[1] == [[1, ""], [3, "D62828"], [4, ""]]
    assert len(set(got[0])) == 3 and got[0][0] == got[0][1]


def test_a_points_words_are_on_its_runs_and_its_mark():
    got = _js("""var p=paraNew({list:'bullet',wz:1.5,wc:'#0f766e'},'words'),
      f=dxPointWords(p);
      return [f,dxPointMark({em:f.em,color:f.color},24),
        dxPointWords(paraNew({wz:1.5},'words')),
        dxPointWords(paraNew({list:'bullet'},'words')),dxPointMark(null,24)];""")
    assert got[0] == {"em": 1.5, "color": "0F766E"}
    assert got[1] == '<w:color w:val="0F766E"/><w:sz w:val="36"/>'
    assert got[2:] == [None, None, ""]


def test_what_word_has_as_a_marker():
    """A marker read from a list's level: one of ours, or its own words."""
    src = assets.deck_js()
    pre = "\n".join([lift_var(src, v) for v in (
        "LIST_KINDS", "PARA_CH", "DX_NF", "DXI_LIST", "DXI_MARK")]
        + [lift_fn(src, f) for f in ("listKind", "listIsOrdered",
                                     "dxiListKind")])
    kinds = run_fn("function go(l){" + pre + "return l.map(dxiListKind);}", "go",
                   [[[{"fmt": "decimal", "txt": "%1."},
                      {"fmt": "decimal", "txt": "%1)"},
                      {"fmt": "decimal", "txt": "%1.%2)"},
                      {"fmt": "decimal", "txt": "(%1)"},
                      {"fmt": "decimal", "txt": "Step %1:"},
                      {"fmt": "lowerLetter", "txt": "%1)"}]]])[0]
    # only the plain "1)" is that kind: what else is round a number is the
    # point's own
    assert kinds[:5] == ["number", "paren", "paren", "number", "number"]
    assert kinds[5] == "alpha"
