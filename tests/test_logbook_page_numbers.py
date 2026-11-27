"""The number a logbook's page shows (lbPageNoIn), and its shape as read from
a file (lbPnNorm in the editor, page_numbers in Python). Also what its odd and
even pages wear (lbHfOn) and their shape (lbEvenNorm, furniture), and its
first page.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.presentations import furniture, page_numbers

FNS = ("lbEnRoman", "lbPnNorm", "lbPnText", "lbPageNoIn", "lbPnPut", "lbPnTake",
       "lbPageNoOf", "lbEoOn", "lbEoEven", "lbHfOn", "lbHfFirst",
       "lbHfAs", "lbHfMirror", "lbEoSet",
       "lbHfTidy", "lbEvenNorm", "lbNoNumber")


def _run(expr: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_fn(src, f) for f in FNS)
              + "\nvar pres={slides:[]};function isLogbook(){return true;}"
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def _texts(secs, lbpn, extra=0):
    d = {"slides": [{"sec": s} if s else {} for s in secs], "lbpn": lbpn}
    n = len(secs) + extra
    return _run("(function(d){var o=[];for(var i=0;i<" + str(n)
                + ";i++) o.push(lbPageNoIn(d,i).text);return o;})("
                + json.dumps(d) + ")")


def test_the_formats_are_words():
    got = _run("[1,4,9,40,99,1994,0,4000].map(function(n){return lbPnText(n,'i');})"
               ".concat([lbPnText(14,'I'),lbPnText(0,'a')])"
               ".concat([1,26,27,28,53].map(function(n){return lbPnText(n,'a');}))"
               ".concat([lbPnText(27,'A'),lbPnText(12,'1'),lbPnText(12,'')])")
    assert got == ["i", "iv", "ix", "xl", "xcix", "mcmxciv", "0", "4000",
                   "XIV", "0", "a", "z", "aa", "bb", "aaa", "AA", "12", "12"]


def test_pages_go_on_from_the_section_before_unless_one_says_a_number():
    secs = ["f", "f", "f", "c1", "c1", "c2", "ap", "ap"]
    assert _texts(secs, {}) == ["1", "2", "3", "4", "5", "6", "7", "8"]
    # the front matter i, ii, iii; the first chapter from 1; the rest go on
    got = _texts(secs, {"f": {"f": "i"}, "c1": {"s": 1},
                        "ap": {"f": "A", "s": 1}})
    assert got == ["i", "ii", "iii", "1", "2", "3", "A", "B"]
    # a section that does not say is 1, 2, 3 whatever the one before is
    assert _texts(secs, {"f": {"f": "i"}}) \
        == ["i", "ii", "iii", "4", "5", "6", "7", "8"]
    # in one piece, and a page the layout has not made yet
    assert _texts(["", ""], {"": {"f": "a", "s": 5}}, 1) == ["e", "f", "g"]
    assert _texts(["f"], {"f": {"s": 0}}, 1) == ["0", "1"]


def test_two_numberings_are_two_runs():
    d = {"slides": [{"sec": s} for s in ["f", "f", "c", "d"]],
         "lbpn": {"f": {"f": "i"}, "c": {"s": 1}}}
    got = _run("[0,1,2,3].map(function(i){return lbPageNoIn(" + json.dumps(d)
               + ",i).r;})")
    # c starts a numbering, d goes on in it
    assert got == [0, 0, 1, 1]


BAD = [None, 1, [], "x", {}, {"s1": {}}, {"s 1": {"f": "i"}},
       {"s1": {"f": "x"}}, {"s1": {"f": "1"}}, {"s1": {"f": ["i"]}},
       {"s1": {"s": -1}}, {"s1": {"s": 1.5}}, {"s1": {"s": True}},
       {"s1": {"s": "3"}}, {"s1": {"s": 10000}}, {"s1": 3}]
GOOD = [({"": {"f": "i"}}, {"": {"f": "i"}}),
        ({"s1": {"f": "A", "s": 3.0, "x": 1}}, {"s1": {"f": "A", "s": 3}}),
        ({"s1": {"f": "q", "s": 0}}, {"s1": {"s": 0}})]


def test_the_shape_is_checked_alike_on_both_sides():
    got = _run("[" + ",".join(json.dumps(b) for b in BAD)
               + "].map(lbPnNorm)")
    assert got == [None] * len(BAD)
    assert [page_numbers(b) for b in BAD] == [None] * len(BAD)
    for given, want in GOOD:
        assert page_numbers(given) == want
        assert _run("lbPnNorm(" + json.dumps(given) + ")") == want
    assert page_numbers({"s1": {"s": float("inf")}}) is None
    assert page_numbers({"s1": {"s": float("nan")}}) is None


def test_a_section_in_a_file_of_its_own_keeps_its_numbers():
    got = _run("(function(){var s={lbpn:{a:{f:'i'},b:{s:4}}},d={lbpn:{a:{f:'i'}}},"
               "e={};lbPnTake(s,'b',d);lbPnTake(s,'c',e);"
               "return [d.lbpn,e.lbpn||null];})()")
    assert got == [{"": {"s": 4}}, None]


# ---- Odd and even pages ----

def _wears(pres: dict, k: str = "head"):
    return _run("(function(p){pres=p;return p.slides.map(function(s,i){"
                "var v=lbHfOn('" + k + "',i);return v?[v.text,v.align||'',"
                "v.size||0,v.skipFirst||0]:null;});})(" + json.dumps(pres) + ")")


def test_even_pages_wear_their_own_words_in_the_same_look():
    p = {"slides": [{}, {}, {}], "lbeo": 1,
         "head": {"text": "A", "size": 1.4, "skipFirst": 1, "align": "center",
                  "even": {"text": "B", "align": "right"}}}
    assert _wears(p) == [["A", "center", 1.4, 1], ["B", "right", 1.4, 1],
                         ["A", "center", 1.4, 1]]
    # by the number the page shows
    p["lbpn"] = {"": {"s": 2}}
    assert [w[0] for w in _wears(p)] == ["B", "A", "B"]
    # none of its own: an even page wears nothing; the switch off: the same
    p = {"slides": [{}, {}], "lbeo": 1, "head": {"text": "A", "size": 1}}
    assert [w[0] for w in _wears(p)] == ["A", ""]
    del p["lbeo"]
    assert [w[0] for w in _wears(p)] == ["A", "A"]
    assert _wears({"slides": [{}], "lbeo": 1}) == [None]


def test_the_first_page_wears_its_own_words_or_none():
    """With Different first page on (skipFirst), and none without."""
    p = {"slides": [{}, {}], "head": {
        "text": "A", "size": 1.4, "skipFirst": 1, "align": "center",
        "first": {"text": "F", "align": "right"}}}
    # (no skipFirst on what is worn: it is drawn)
    assert _wears(p) == [["F", "right", 1.4, 0], ["A", "center", 1.4, 1]]
    p["head"]["first"] = {"text": "F"}
    assert _wears(p)[0] == ["F", "", 1.4, 0]
    # it has none of its own: the first page wears nothing (paintFurniture)
    del p["head"]["first"]
    assert _wears(p)[0] == ["A", "center", 1.4, 1]
    # off, its words are kept and not worn; on an even first page they are
    p["head"]["first"] = {"text": "F"}
    del p["head"]["skipFirst"]
    assert _wears(p)[0] == ["A", "center", 1.4, 0]
    p["head"].update(skipFirst=1, even={"text": "E"})
    p.update(lbeo=1, lbpn={"": {"s": 2}})
    assert [w[0] for w in _wears(p)] == ["F", "A"]


def test_the_switch_starts_the_even_pages_as_the_odd_mirrored():
    got = _run("(function(){pres={slides:[],head:{text:'H'},foot:{text:'{n}',"
               "align:'right'}};lbEoSet(true);var a=JSON.parse(JSON.stringify(pres));"
               "pres.head.even.text='mine';lbEoSet(false);lbEoSet(true);"
               "return [a,pres.head.even.text,"
               "lbHfMirror({text:'x',align:'center'})];})()")
    assert got[0]["lbeo"] == 1
    assert got[0]["head"]["even"] == {"text": "H", "align": "right"}
    assert got[0]["foot"]["even"] == {"text": "{n}"}
    assert got[1] == "mine" and got[2] == {"text": "x", "align": "center"}


def test_no_words_on_either_page_is_no_header():
    got = _run("['',' '].map(function(e){pres={slides:[],head:{text:'',"
               "even:{text:e}}};lbHfTidy('head');return pres.head||null;})"
               ".concat([(function(){pres={slides:[],head:{text:'',even:{text:'E'}}};"
               "lbHfTidy('head');return pres.head;})()])")
    assert got == [None, None, {"text": "", "even": {"text": "E"}}]
    got = _run("[' ','F'].map(function(f){pres={slides:[],head:{text:'',"
               "skipFirst:1,first:{text:f}}};lbHfTidy('head');"
               "return pres.head||null;})")
    assert got == [None, {"text": "", "skipFirst": 1, "first": {"text": "F"}}]


def test_even_words_are_checked_alike_on_both_sides():
    for e, want in ((5, None), ([], None), ({}, None), ({"text": 3}, None),
                    ({"text": "a", "align": "left", "x": 1}, {"text": "a"}),
                    ({"text": "a", "align": "right"},
                     {"text": "a", "align": "right"})):
        given = {"text": "odd", "even": e}
        keep = {"text": "odd"} if want is None else {"text": "odd", "even": want}
        assert furniture(given) == keep
        assert _run("(function(v){lbEvenNorm(v);return v;})("
                    + json.dumps(given) + ")") == keep
        # the first page's, likewise
        given["first"] = e
        if want is not None:
            keep["first"] = want
        assert furniture(given) == keep
        assert _run("(function(v){lbEvenNorm(v);return v;})("
                    + json.dumps(given) + ")") == keep
    assert furniture({"text": "x"}) == {"text": "x"}


def test_a_page_number_is_taken_out_of_words():
    got = _run("['{n}','Page {n} of {N}','Notes  {n}','{n}  Notes','Notes'].map("
               "function(t){return lbNoNumber({text:t});}).concat([lbNoNumber(null)])")
    assert got == ["", "", "Notes", "Notes", "Notes", ""]
