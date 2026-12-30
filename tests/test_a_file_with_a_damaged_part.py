"""A presentation file with a part that cannot be read opens without it.

A file may come from a script, another program or a merge done by hand. One
value of another kind (a number for an object's words, an object that is
null) must not keep the whole file from opening, or its slide from being
drawn. `normPres` (10-decks.js) reads a file key by key, and `annRead` what
an object holds: a number where words belong is its words, and what cannot
be read is left out, as `as_presentations` leaves out a slide or an object
that is none. A file with nothing wrong in it is read as it is.

`test_a_file_with_a_damaged_part_in_a_browser.py` opens one.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.deck_schema import ANNOT_COMMON
from junoview.notebook.presentations import as_presentations, deck_json

DECK = assets.deck_js()
READER = lift_var(DECK, "ANN_WORDS") + "\n".join(
    lift_fn(DECK, f) for f in (
        "isObj", "fileObjs", "fileWords", "annRead", "fileTable",
        "guidesRead"))
LEARN = Path(__file__).resolve().parent.parent / "examples" / "learn"


def _read(call: str, value: object) -> object:
    return run_json(READER + f"\nconsole.log(JSON.stringify({call}("
                    + json.dumps(value) + ")));")


def _norm(rec: dict) -> dict:
    """A file through the whole of `normPres`, with nothing around it"""
    got = run_json("""
var PRESETS={},BUILTIN_STYLE_IDS=[],LAYOUTBYID={};
function deep(o){return JSON.parse(JSON.stringify(o));}
function refNamed(a){return a;} function embAbsorb(){return null;}
function fpNorm(p){return p;}
""" + READER + "\n".join(lift_fn(DECK, f) for f in (
        "normPres", "advSec", "advAutoNorm"))
        + "\nconsole.log(JSON.stringify(normPres(" + json.dumps(rec)
        + ")));")
    assert isinstance(got, dict)
    return got


def test_what_cannot_be_read_is_left_out():
    assert _read("annRead", [
        None, 7, "words", [],
        {"k": "text", "text": 2024, "color": {}, "x": "12.5", "y": "low",
         "w": 40, "anim": "fade", "shape": None},
        {"k": "table", "rows": [["year", 2024], None, [None, True]],
         "groups": [None, {"at": 0, "n": 2, "text": 7}],
         "fills": {"1,1": "#111"}, "merge": 3, "cols": [40, 60],
         "inks": ["#222", ["", "#333"]], "bolds": [None, [1, None]]},
        {"k": "chart", "cats": [2020, None], "series": [
            None, {"name": 3, "ys": [1, None], "cols": {"2020": "#222"}}],
         "states": [4, {"cats": None, "series": "x"}]},
        {"k": "flip", "frames": [None, {"src": 5}, {"ref": "a::b"}]},
        {"k": "draw", "pts": [[0, 0], None, [1], [1, 1]],
         "more": [{"pts": [None, [0.5, 1]]}, 3]},
        {"k": "rect", "grad": {"type": "linear", "stops": [
            2.5, {"o": 0, "c": "#111"}]}, "crop": [1]},
    ]) == [
        # a number is its words, words that are a number are the number, and
        # null, which says "none", stays
        {"k": "text", "text": "2024", "x": 12.5, "w": 40, "shape": None},
        {"k": "table", "rows": [["year", "2024"], ["", "true"]],
         "groups": [{"at": 0, "n": 2, "text": "7"}], "cols": [40, 60],
         # a row of colours that is none keeps its place
         "inks": [[], ["", "#333"]], "bolds": [[], [1, None]]},
        # (a series' `cols` is a table of colours, not a table's widths)
        {"k": "chart", "cats": ["2020", ""], "series": [
            {"name": "3", "ys": [1, None], "cols": {"2020": "#222"}}],
         "states": [{"cats": None}]},
        {"k": "flip", "frames": [{"src": "5"}, {"ref": "a::b"}]},
        {"k": "draw", "pts": [[0, 0], [1, 1]],
         "more": [{"pts": [[0.5, 1]]}]},
        {"k": "rect", "grad": {"type": "linear",
                               "stops": [{"o": 0, "c": "#111"}]}},
    ]


def test_the_tables_of_a_file_are_read_the_same_way():
    assert _read("fileTable", {
        "m1": None, "m2": {"name": "Plain"}, "m3": 5,
        "c1": {"items": [None, {"k": "text", "text": 1}]}}) == {
            "m2": {"name": "Plain"},
            "c1": {"items": [{"k": "text", "text": "1"}]}}
    assert _read("guidesRead", {
        "x": ["a", 25, None], "y": 5, "b": [" ", [1, 2], [1, 2, 30, 40]],
        "keep": 1}) == {
            "x": [25], "y": [], "b": [[1, 2, 30, 40]], "keep": 1}


def test_a_file_is_read_without_its_damaged_parts():
    """the whole of it: a slide that is none, panes that are no list, and
    the tables beside the slides"""
    rec = {"name": "Talk", "slides": [
        None, 3, {"layout": "blank", "panes": "x", "notes": "kept",
                  "annots": [None, {"k": "text", "text": 2024, "x": 5}]}],
        "masters": {"m1": None, "m2": {"name": "Plain"}},
        "layouts": [{"id": "my1", "items": [None, {"k": "cell", "x": 1}]}],
        "tokens": {"c": "x", "rad": 4}, "pageBg": "#112233",
        "guides": {"x": ["a", 5], "b": [" "]}, "styles": ["h1"]}
    got = _norm(rec)
    assert got["slides"] == [{
        "layout": "blank", "panes": [], "notes": "kept",
        "annots": [{"k": "text", "text": "2024", "x": 5}]}]
    assert got["masters"] == {"m2": {"name": "Plain"}}
    assert got["layouts"] == [{"id": "my1", "items": [{"k": "cell", "x": 1}]}]
    assert got["tokens"] == {"rad": 4, "c": {"page": "#112233"}}
    assert got["guides"] == {"x": [5], "b": []}
    assert "styles" not in got
    assert _norm({"name": "None", "slides": None})["slides"] == []
    # the project file's reader leaves out the same slides and objects
    kept = as_presentations({"presentations": [rec]})[0]["slides"]
    assert [len(s["annots"]) for s in kept] == [1]


def test_a_file_with_nothing_wrong_is_read_as_it_is():
    """Real ones, made in the app: not a key is changed. (A code box's
    `fold` 1 is its collapse, and words are its folder in Layers; an old
    group's name may be a number.)"""
    lists = []
    for f in sorted(LEARN.glob("*/deck.junoview")):
        rec = as_presentations(deck_json(f.read_text(encoding="utf-8")))[0]
        lists += [s["annots"] for s in rec["slides"] if s.get("annots")]
    assert sum(len(a) for a in lists) > 200
    lists.append([
        {"k": "code", "text": "x", "fold": 1}, {"k": "rect", "grp": 3},
        {"k": "chart", "ct": "bar", "cats": [], "series": [],
         "states": [{"cats": ["a"], "xlab": None}]},
        {"k": "text", "text": "", "size": 2.5, "x": -4, "shape": "rect",
         "focus": {"at": 1, "fx": "zoom"}, "shadow": "soft", "ci": 2}])
    got = run_json(READER + "\nvar L=" + json.dumps(lists)
                   + ";console.log(JSON.stringify(L.map(function(l){"
                   "return JSON.stringify(annRead(JSON.parse("
                   "JSON.stringify(l))))===JSON.stringify(l);})));")
    assert got == [True] * len(lists)


def test_the_reader_and_the_format_agree_on_what_a_key_holds():
    """Each key the reader tidies is in its list as deck_schema.py has it,
    and every key that holds an object or a list is in one."""
    names: dict[str, list[str]] = {}
    for name, words in re.findall(r"(ANN_\w+)=\(?((?:\s*\+?'[^']*')+)",
                                  lift_var(DECK, "ANN_WORDS")):
        names[name] = "".join(re.findall(r"'([^']*)'", words)).split()
    kinds = {"ANN_WORDS": str, "ANN_NUMS": (int, float), "ANN_OBJS": dict,
             "ANN_LISTS": list}
    assert set(names) == set(kinds)
    for name, kind in kinds.items():
        assert len(set(names[name])) == len(names[name]), name
        for key in names[name]:
            if key in ANNOT_COMMON:
                assert ANNOT_COMMON[key][0] == kind, key
        if kind in (dict, list):
            assert {k for k, (t, _) in ANNOT_COMMON.items()
                    if t is kind} <= set(names[name])
    # two kinds of value, each with a meaning of its own: never touched
    both = {"fold", "grp", "ci", "shadow", "focus", "lkLock"}
    assert not both & {k for ks in names.values() for k in ks}


def test_a_file_that_cannot_be_read_at_all_is_said_in_plain_words():
    app = assets.app_js()
    says = ("var APP={};APP.openFailSays=function(name,e){"
            + app.split("APP.openFailSays=function(name,e){")[1]
            .split("\n  };")[0] + "\n};")
    got = run_json(says + """
function met(f){try{f();}catch(e){return e;}}
console.log(JSON.stringify([
  APP.openFailSays('talk.junoview',met(function(){JSON.parse('{');})),
  APP.openFailSays('talk.junoview',met(function(){return null.k;})),
  APP.openFailSays('talk.junoview',met(function(){new Array(-1);})),
  APP.openFailSays('talk.junoview',new TypeError('Failed to fetch')),
  APP.openFailSays('',new Error('No presentations found in that file'))]));""")
    damaged = "talk.junoview is damaged, or it is not a Junoview file."
    assert got == [damaged] * 3 + [
        "Could not open talk.junoview: Failed to fetch",
        "Could not open that file: No presentations found in that file"]
    # the picker and a plain <input> say it the same way
    assert "}).catch(function(e){toast(deckOpenFail(nm,e),9000);});" in DECK
