"""The written schema, and the validator that reports against it.

`presentations.as_presentations` coerces and never complains, which is
what makes a deck saved months ago still open. `deck_schema.validate_deck`
is the other half: it complains and never changes anything. This module
pins both halves of that split, and pins DECK-FORMAT.md against the
tables so the prose cannot drift away from the code.
"""

from __future__ import annotations

import pathlib
import re
from pathlib import Path

import pytest

from junoview.notebook.deck_schema import (
    ANNOT_COMMON,
    ANNOT_KINDS,
    DECK_KEYS,
    FOCUSES,
    LAYOUTS,
    MARKS,
    SLIDE_KEYS,
    validate_deck,
)
from junoview.notebook.presentations import as_presentations

DOC = Path(__file__).resolve().parent.parent / "DECK-FORMAT.md"
JS = DOC.parent / "src" / "junoview" / "assets" / "js" / "deck"


# ---------------------------------------------------------------------------
# the validator reports, and never does anything else
# ---------------------------------------------------------------------------

def test_a_good_deck_has_nothing_said_about_it():
    deck = {"name": "demo", "slides": [
        {"layout": "full", "lay": "title-figure", "panes": ["clim"],
         "annots": [{"k": "text", "x": 10, "y": 20, "text": "hello"}]},
    ]}
    assert validate_deck(deck) == []


def test_lay_is_a_template_id_not_the_closed_structural_layout_catalogue():
    """Frontend template ids grow independently of the six legacy pane
    layouts. Validate their type, but do not reject a newer template name.
    """
    deck = {"name": "demo", "slides": [
        {"layout": "blank", "lay": "poster-from-2028", "panes": []},
    ]}
    assert validate_deck(deck) == []
    deck["slides"][0]["lay"] = 7
    got = validate_deck(deck)
    assert len(got) == 1 and got[0].level == "error"
    assert got[0].path.endswith("slides[0].lay")


def test_it_reports_every_problem_not_just_the_first():
    """A validator that threw on the first problem would tell you one
    thing about a file with nine, which defeats the point of writing the
    schema down at all.
    """
    bad = {"name": 1, "zzz": 1, "slides": [
        {"layout": "nope",
         "annots": [{"k": "text"}, {"k": "wat", "x": 1, "y": 1}]},
        "not a slide",
    ]}
    got = validate_deck(bad)
    paths = [p.path for p in got]
    assert len(got) >= 6, got
    assert "[0].name" in paths
    assert "[0].zzz" in paths
    assert "[0].slides[0].layout" in paths
    assert "[0].slides[0].annots[0].x" in paths
    assert "[0].slides[1]" in paths


def test_it_never_raises_and_never_mutates():
    """Given nonsense it returns a problem; given a deck it leaves the
    deck exactly as it found it. Both matter: this runs over files people
    hand-edited.
    """
    assert validate_deck(5)[0].level == "error"
    assert validate_deck(None)[0].level == "error"
    assert validate_deck([])== []
    deck = {"name": "d", "slides": [{"layout": "full", "panes": ["a"]}]}
    before = repr(deck)
    validate_deck(deck)
    assert repr(deck) == before


#: what a hand-edited or damaged file can hold where something else belongs
JUNK = [None, True, 42, 1.5, float("inf"), 10 ** 400, 10 ** 5000, "x", [], [1],
        [[]], {}, {"a": 1}, {"b": 10 ** 5000, "s": 10 ** 5000, "ang": [],
                             "a": 10 ** 5000, "stops": 42}]


@pytest.mark.parametrize("bad", JUNK, ids=range(len(JUNK)))
def test_no_value_makes_it_raise(bad):
    """`annots: 42` is reported and not iterated, so a save that is not even
    strict does not fail before it can say so."""
    for key in [*DECK_KEYS, "zz"]:
        validate_deck({"slides": [], key: bad})
    for key in [*SLIDE_KEYS, "zz"]:
        validate_deck({"slides": [{"layout": "blank", key: bad}]})
    for kind in ANNOT_KINDS:
        for key in [*ANNOT_COMMON, "k", "x", "y", "w", "h", "x1", "ref",
                    "color"]:
            validate_deck({"slides": [{"layout": "blank", "annots": [
                {"k": kind, "x": 1, "y": 1, key: bad}]}]})
    validate_deck({"slides": [bad, {"layout": "blank", "annots": [bad]}]})


def test_annots_that_are_not_a_list_are_one_problem():
    got = validate_deck({"slides": [{"layout": "blank", "annots": 42}]})
    assert [(p.path, p.level) for p in got] == [
        ("[0].slides[0].annots", "error")]
    # (a string is not a list of one-letter items either)
    got = validate_deck({"slides": [{"layout": "blank", "annots": "ab"}]})
    assert len(got) == 1


def test_a_bool_is_not_a_measurement():
    """`True` is an int to isinstance, but no percentage of a page."""
    def said(slide):
        return {p.path.rsplit(".", 1)[1] for p in validate_deck(
            {"slides": [{"layout": "blank", **slide}]}) if p.level == "error"}
    box = {"k": "rect", "x": True, "y": True, "w": True, "h": False}
    assert said({"annots": [box]}) == {"x", "y", "w", "h"}
    assert said({"annots": [{"k": "arrow", "x1": True, "y1": 0, "x2": 1.5,
                             "y2": 1}]}) == {"x1"}
    assert said({"goal": True, "tdur": True}) == {"goal", "tdur"}
    # a flag may be one
    assert said({"opt": True, "hide": True}) == set()


def test_an_unknown_key_is_a_warning_not_an_error():
    """The format has grown by adding keys, older files carry keys since
    retired, and a hand-edited deck with one stray field is still
    basically fine.
    """
    got = validate_deck({"name": "d", "slides": [], "somethingNew": 1})
    assert [p.level for p in got] == ["warn"]
    assert "somethingNew" in got[0].path


def test_pixels_where_percentages_belong_are_caught():
    """Geometry is percent of the page -- that is what lets one deck
    render at 16:9 and on an A0 poster. A four-figure coordinate means
    someone stored pixels, and nothing else in the stack would say so.
    """
    got = validate_deck({"name": "d", "slides": [{"layout": "full",
        "panes": ["a"],
        "annots": [{"k": "rect", "x": 5, "y": 5, "w": 1280, "h": 20}]}]})
    assert [p.level for p in got] == ["warn"]
    assert "looks like pixels" in got[0].message


def test_off_the_page_is_legal_and_is_not_reported():
    """A stray is a supported state -- the editor marks it and lets you
    scroll to it, deliberately (an-offpage). Forbidding it here would
    contradict the editor.
    """
    assert validate_deck({"name": "d", "slides": [{"layout": "full",
        "panes": ["a"],
        "annots": [{"k": "text", "x": -12, "y": 130}]}]}) == []


def test_a_pane_count_mismatch_is_a_warning_because_it_still_loads():
    """as_presentations pads and truncates, so the file will open -- it
    just will not open as written. That is the definition of a warning.
    """
    got = validate_deck({"name": "d", "slides": [
        {"layout": "halves", "panes": ["a", "b", "c", "d"]}]})
    assert [p.level for p in got] == ["warn"]
    assert "padded or truncated" in got[0].message
    # ...and the claim is true: the loader really does fix it up
    loaded = as_presentations([{"name": "d", "slides": [
        {"layout": "halves", "panes": ["a", "b", "c", "d"]}]}])
    assert len(loaded[0]["slides"][0]["panes"]) == LAYOUTS["halves"]


def test_a_token_reference_needs_a_name():
    got = validate_deck({"name": "d", "slides": [{"layout": "full",
        "panes": ["a"],
        "annots": [{"k": "rect", "x": 1, "y": 1, "color": "@"}]}]})
    assert [p.level for p in got] == ["error"]
    assert "token reference" in got[0].message


def _item(a):
    return validate_deck({"name": "d", "slides": [{"layout": "full",
        "panes": ["a"], "annots": [dict({"k": "rect", "x": 1, "y": 1,
                                         "w": 5, "h": 5}, **a)]}]})


def test_a_shadow_may_be_a_preset_or_its_own_numbers():
    """`shadow` is a preset's name or the shadow's own numbers, with a
    colour that may be a token."""
    assert _item({"shadow": "soft"}) == []
    assert _item({"shadow": {"ang": 45, "d": 4, "b": 2, "a": 0.5,
                             "c": "@accent"}}) == []
    got = _item({"shadow": {"ang": "x"}})
    assert [p.level for p in got] == ["error"]
    assert got[0].path.endswith(".shadow.ang")
    got = _item({"shadow": "glow"})
    assert [p.level for p in got] == ["warn"]
    assert "not a shadow this version draws" in got[0].message
    assert [p.level for p in _item({"shadow": {"a": 1.5}})] == ["warn"]
    got = _item({"shadow": {"ang": 0, "d": 1, "b": 1, "a": 1, "c": "@"}})
    assert [p.level for p in got] == ["error"]
    assert "token reference" in got[0].message


def test_a_gradient_needs_two_stops_and_named_tokens():
    three = {"type": "linear", "ang": 90, "stops": [
        {"o": 0, "c": "#ff0000"}, {"o": 0.5, "c": "@accent"},
        {"o": 1, "c": "rgba(0,0,255,0.5)"}]}
    assert _item({"grad": three}) == []
    assert _item({"grad": {"a": "#fff", "b": "#000"}}) == []   # older form
    got = _item({"grad": {"type": "linear",
                          "stops": [{"o": 0, "c": "#ff0000"}]}})
    assert [p.level for p in got] == ["warn"]
    got = _item({"grad": {"type": "radial", "stops": [
        {"o": 0, "c": "@"}, {"o": 1, "c": "#000"}]}})
    assert [p.level for p in got] == ["error"]
    assert got[0].path.endswith(".grad.stops[0].c")
    assert [p.level for p in _item({"grad": {"type": "conic"}})] == ["warn"]
    assert [p.level for p in _item({"grad": "red"})] == ["error"]


def test_picture_corrections_out_of_range_warn():
    got = _item({"pfx": {"b": 150}})
    assert [p.level for p in got] == ["warn"]
    assert got[0].path.endswith(".pfx.b")
    assert _item({"pfx": {"s": 400}}) == []
    assert _item({"pfx": {"b": -100, "c": 100, "s": 0, "g": 1}}) == []
    assert [p.level for p in _item({"pfx": {"c": "x"}})] == ["error"]
    assert [p.level for p in _item({"pfx": {"s": 401}})] == ["warn"]
    assert [p.level for p in _item({"pfx": 3})] == ["error"]


def test_an_animated_drawing_is_what_it_drew():
    """its code may be missing, for it is never what is played; what it
    drew may not"""
    good = {"d": "41hA", "n": 2, "s": ["#ff0000"], "h": 5000, "dur": 4,
            "stops": [0.2, 0.8]}
    assert _item({"k": "image", "src": "x", "film": good}) == []
    for bad, at in (({"d": ""}, "d"), ({"s": "red"}, "s"),
                    ({"s": [1]}, "s"), ({"n": "2"}, "n"),
                    ({"stops": [0.2, 3]}, "stops"), ({"dur": None}, "dur")):
        got = _item({"k": "image", "src": "x", "film": {**good, **bad}})
        assert [p.level for p in got] == ["error"], bad
        assert got[0].path.endswith(".film." + at)
    got = _item({"film": good})
    assert [p.level for p in got] == ["warn"]
    assert "only a picture" in got[0].message


def test_what_points_an_object_out():
    """a focus or a list of them, on all of it or on a part"""
    one = {"at": 2, "fx": "zoom", "stay": 0, "dur": 0.8,
           "r": [0.1, 0.2, 0.3, 0.4]}
    two = {"at": 3, "fx": "glow", "t": [4, 8], "w": "crop"}
    for good in (one, [one, two], {"at": 1, "fx": "run"}):
        assert _item({"k": "code", "focus": good}) == [], good
    for bad, at, level in (
            ({"at": None}, ".focus.at", "error"),
            ({"fx": "pulse"}, ".focus.fx", "warn"),
            ({"r": [1, 2]}, ".focus.r", "error"),
            ({"t": "crop"}, ".focus.t", "error"),
            ({"stay": -1}, ".focus.stay", "error"),
            ({"dur": "1s"}, ".focus.dur", "error")):
        got = _item({"focus": {**one, **bad}})
        assert [(p.level, p.path.endswith(at)) for p in got] \
            == [(level, True)], bad
    got = _item({"focus": [one, "zoom", {"at": 1, "fx": "run"}]})
    assert [(p.level, p.path.split(".", 3)[-1]) for p in got] \
        == [("error", "focus[1]"), ("warn", "focus[2].fx")]


def test_a_mark_knows_what_it_is_on():
    good = {"f": "circle", "on": "o1", "t": [0, 4], "w": "crop", "n": 7,
            "b": [1, 2, 3, 4]}
    draw = {"k": "draw", "pts": [[0, 0], [1, 1]]}
    assert _item({**draw, "mk": good}) == []
    assert _item({**draw, "mk": {**good, "on": ["o1", "o2"]}}) == []
    for bad, at, level in (
            ({"f": "wiggle"}, ".mk.f", "warn"), ({"on": ""}, ".mk.on", "error"),
            ({"on": [1]}, ".mk.on", "error"), ({"c": [1]}, ".mk.c", "error"),
            ({"p": [1, 2, 3]}, ".mk.p", "error")):
        got = _item({**draw, "mk": {**good, **bad}})
        assert [(p.level, p.path.endswith(at)) for p in got] \
            == [(level, True)], bad
    got = _item({"mk": good})
    assert [p.level for p in got] == ["warn"] and "drawing" in got[0].message


def test_the_schema_has_the_editors_marks_and_focuses():
    src = {n: (JS / n).read_text(encoding="utf-8")
           for n in ("15-annotations.js", "48q-marks.js")}

    def ids(name, table):
        rows = src[name].split(f"  var {table}=[")[1].split("]];")[0]
        return tuple(re.findall(r"^\s*\['(\w+)'", rows, re.M))
    assert ids("15-annotations.js", "FOCUS_FX") == FOCUSES
    assert ids("48q-marks.js", "MARKS") == MARKS


def test_a_view_is_not_a_deck_and_is_not_asked_for_slides():
    """A custom view carries style/view/filters instead of slides, and
    says so with kind:"view". Demanding slides of it would report every
    saved view in every project as broken.
    """
    assert validate_deck({"name": "v", "kind": "view", "slides": [],
                          "nb": "demo", "style": {}}) == []


# ---------------------------------------------------------------------------
# the document cannot drift away from the tables
# ---------------------------------------------------------------------------

def test_every_key_the_validator_knows_is_written_down():
    """DECK-FORMAT.md is prose over the same tables. An unchecked
    document drifts; this is the check.
    """
    doc = DOC.read_text(encoding="utf-8")
    for key in DECK_KEYS:
        assert f"`{key}`" in doc, f"deck key {key} is not in DECK-FORMAT.md"
    for key in SLIDE_KEYS:
        assert f"`{key}`" in doc, f"slide key {key} is not in DECK-FORMAT.md"
    for kind in ANNOT_KINDS:
        assert f"`{kind}`" in doc, f"item kind {kind} is not documented"
    for key in ANNOT_COMMON:
        assert f"`{key}`" in doc, f"item key {key} is not in DECK-FORMAT.md"
    for lay in LAYOUTS:
        assert f"`{lay}`" in doc, f"layout {lay} is not documented"


def test_the_document_invents_no_keys_of_its_own():
    """The other direction: a key in the prose that no longer exists in the
    code is worse than one missing, because it reads as true.
    """
    doc = DOC.read_text(encoding="utf-8")
    known = (set(DECK_KEYS) | set(SLIDE_KEYS) | set(ANNOT_KINDS)
             | set(ANNOT_COMMON) | set(LAYOUTS))
    # `k` is the annot table's own header -- the kind field itself, which
    # is a real key of the format and not a claim about a named one
    known.add("k")
    # only the rows of the three key tables, which are the claims
    rows = re.findall(r"^\| `([A-Za-z0-9_]+)` \|", doc, re.M)
    assert rows, "no schema tables found in DECK-FORMAT.md"
    unknown = sorted(set(rows) - known)
    assert not unknown, f"DECK-FORMAT.md documents keys that do not exist: {unknown}"


def test_the_schema_covers_what_the_loader_actually_keeps():
    """The tables must not fall behind as_presentations. Every key that
    survives a real round trip has to be one the schema names, or the
    document is describing a format the code does not produce.
    """
    deck = {
        "name": "demo", "folder": "Talks", "page": "a4",
        "pageBg": "#fff", "cropMarks": 1, "showNums": 1, "tapzoom": 1,
        "talkMins": 25, "notes": "n", "pad": [{"t": "x"}],
        "types": [{"id": "quote", "name": "Quote"}],
        "sections": {"s1": {"name": "Intro"}},
        "wmark": {"text": "D"}, "head": {"text": "h"},
        "foot": {"text": "f"}, "styles": {"h1": {"size": 44}},
        "tokens": {"c": {"accent": "#39a9c0"}},
        "slides": [{
            "layout": "title", "lay": "poster-title", "panes": [],
            "title": "T", "sub": "S",
            "tprops": {"size": 44}, "sprops": {"size": 20},
            "annots": [{"k": "text", "x": 1, "y": 1}],
            "hidden": ["demo::clim"], "label": "v2", "sec": "s1",
            "bg": "#123456", "notes": "sn", "goal": 3,
            "border": {"w": 2}, "grpmeta": {"g": [1, 2]},
        }],
    }
    out = as_presentations([deck])[0]
    unknown = sorted(set(out) - set(DECK_KEYS))
    assert not unknown, f"loader keeps deck keys the schema omits: {unknown}"
    unknown_s = sorted(set(out["slides"][0]) - set(SLIDE_KEYS))
    assert not unknown_s, \
        f"loader keeps slide keys the schema omits: {unknown_s}"
    # and the round trip really is clean by the validator's own lights
    assert validate_deck(out) == []


def test_the_guides_you_drew_are_a_documented_deck_key():
    """Guides are an editing aid and never ink, but they are the author's
    work and belong to the deck, so both normalisers and the schema have to
    name them or they are lost on save."""
    from junoview.notebook.deck_schema import DECK_KEYS
    assert "guides" in DECK_KEYS
    assert DECK_KEYS["guides"][0] is dict
    src = pathlib.Path(__file__).resolve().parent.parent / "src"
    pres = (src / "junoview" / "notebook" / "presentations.py").read_text(
        encoding="utf-8")
    assert '"components", "cuts", "guides"' in pres
    fmt = (src.parent / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "| `guides` | dict |" in fmt
