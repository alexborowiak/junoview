"""Duplicate, empty and Clone, empty: the same boxes, with nothing in them.

``slideEmptied`` (55-sections-and-strip.js) runs here as it ships, on a slide
with one object of every kind the format has. What the commands do in a real
page is in the twin file, _in_a_browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.deck_schema import ANNOT_KINDS, validate_deck

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

#: In everything a person put on the slide, and in nothing else.
W = "SECRET"
PIC = "data:image/png;base64," + W
LINK = {"to": "url", "href": "https://x.org/" + W}
BOX = {"x": 10, "y": 20, "w": 30, "h": 15}

#: An object of each kind, with all that such an object can hold.
FULL = {
    "text": {"text": W, "html": f"<p>{W}</p>", "pg": [{"t": W}], "at": 1,
             "states": [{"text": W}], "gen": {"src": W}, "link": LINK,
             "note": {"id": "n1", "s": W}, "style": "body", "size": 3,
             "ci": W, "cr": "text", "ct": W, "cs": W, "cg": "1,2,3"},
    "cell": {"ref": "nb::" + W, "part": "figure", "lockver": W,
             "crop": {"t": 9}, "alt": W, "nbpath": W, "nbfile": W,
             "nbtitle": W, "link": LINK, "pfx": {"b": 20}},
    "rect": {"shape": "ellipse", "fill": 1, "states": [{"shape": "rect"}]},
    "image": {"src": PIC, "alt": W, "cap": "f1", "rot": 10, "link": LINK,
              "crop": {"t": 9}, "fname": W, "mmd": {"t": W}},
    "video": {"vkey": W, "poster": PIC, "name": W},
    "web": {"url": "https://x.org/" + W},
    "camera": {},
    "code": {"text": W, "lang": "python", "run": 1, "fold": "Plots",
             "foldAll": 1, "folds": [0], "foldOut": 1,
             "out": {"ok": True, "t": W}, "walk": {"s": [{"l": "1", "t": W}]},
             "sliders": [{"n": W}]},
    "html": {"html": f"<b>{W}</b>", "js": 1, "net": 1},
    "arrow": {"x1": 1, "y1": 2, "x2": 30, "y2": 40, "color": "@warm"},
    "draw": {"pts": [[0, 0], [1, 1]], "color": "@warm"},
    "table": {"rows": [[W, W], [W, W]], "thead": 1, "link": LINK,
              "groups": [{"at": 0, "n": 2, "text": W}],
              "fills": [["#f00", ""], ["", ""]], "inks": [["#f00"]],
              "bolds": [[True]], "calc": ["", "sum"]},
    "chart": {"ct": "bar", "cats": [W], "series": [{"name": W, "ys": [1]}],
              "title": W, "states": [{"cats": [W]}]},
    "flip": {"frames": [{"src": PIC}, {"ref": "nb::" + W}], "fid": "b1"},
}


def _slide(*objects: dict, **more) -> dict:
    return {"layout": "blank", "panes": [], "annots": list(objects), **more}


def _one(kind: str, **more) -> dict:
    return {"k": kind, "oid": kind, **BOX, **FULL[kind], **more}


def _emptied(slide: dict) -> dict:
    js = assets.deck_js()
    parts = [lift_var(js, v) for v in ("SLOT_WANT_SAY", "EMPTY_GONE",
                                       "EMPTY_FRAME")]
    parts += [lift_fn(js, f) for f in ("slotWantOf", "layoutSlotId",
                                       "slotWantAt", "layFolder",
                                       "cbShutPut", "slideEmptied")]
    return run_json(
        "function styleDef(id){return id==='body'?{label:'Body'}:null;}\n"
        "function layoutById(id){return id!=='mine'?null:{items:["
        "{k:'text',x:1,y:1,w:9},"
        "{k:'cell',want:'bg',id:'back',x:0,y:0,w:100,h:100}]};}\n"
        + "\n".join(parts)
        + f"\nconsole.log(JSON.stringify(slideEmptied({json.dumps(slide)})));")


def test_nothing_that_was_in_a_box_is_in_its_empty_copy():
    assert set(FULL) == set(ANNOT_KINDS), (
        "a kind of object is new here: put one in FULL with all it can "
        "hold, and see that slideEmptied empties it")
    out = _emptied(_slide(*(_one(k) for k in FULL)))
    for a, kind in zip(out["annots"], FULL, strict=True):
        assert W not in json.dumps(a), (kind, a)


def test_every_box_is_where_it_was_and_moves_as_it_did():
    keep = {"anim": {"type": "fade", "order": 2}, "grp": "g1",
            "lnk": [{"of": "a", "k": "x"}], "lid": "b", "fold": "Plots"}
    was = [_one(k, **keep) for k in FULL]
    out = _emptied(_slide(*was))["annots"]
    assert len(out) == len(was)
    for a, b in zip(out, was, strict=True):
        for key in ("oid", *BOX, *keep):
            assert a[key] == b[key], (b["k"], key)


def test_what_shows_something_else_is_an_empty_frame():
    out = {a["oid"]: a for a in _emptied(
        _slide(*(_one(k) for k in FULL)))["annots"]}
    for kind in ("cell", "image", "video", "web", "flip", "chart"):
        assert out[kind]["k"] == "cell" and "ref" not in out[kind]
    # a press on the chart's makes a chart there
    assert out["chart"]["want"] == "chart" and "want" not in out["image"]
    # a picture's keeps its turn, and its caption's hold on it
    assert out["image"]["rot"] == 10 and out["image"]["cap"] == "f1"


def test_a_frame_says_what_its_place_in_the_layout_is_for():
    s = _emptied(_slide(_one("image", slot="back"), _one("image", slot="i0"),
                        lay="mine"))
    assert s["annots"][0]["want"] == "bg" and s["annots"][0]["slot"] == "back"
    assert "want" not in s["annots"][1]


def test_the_boxes_that_stay_keep_their_looks():
    text, table, code, html = _emptied(_slide(
        _one("text"), _one("table"), _one("code"), _one("html")))["annots"]
    # a prompt: the box is there, and no word of it is shown or exported
    assert text["ph"] == 1 and text["text"] == "Body" and text["size"] == 3
    assert table["rows"] == [["", ""], ["", ""]] and table["thead"] == 1
    assert table["groups"] == [{"at": 0, "n": 2, "text": ""}]
    assert "fills" not in table and "inks" not in table
    assert (code["text"], code["lang"], code["run"]) == ("", "python", 1)
    # with nothing in it, nothing of it is collapsed
    assert not {"foldAll", "folds", "foldOut"} & set(code)
    # nothing is allowed to run in what is typed there next
    assert html["html"] == "" and "js" not in html and "net" not in html


def test_an_equation_and_markdown_open_with_nothing_in_them():
    eq, md = _emptied(_slide(_one("text", maths=1), _one("text", md=1)))[
        "annots"]
    assert (eq["text"], eq["maths"], eq["ph"]) == ("", 1, 1)
    assert (md["text"], md["md"], md["ph"]) == ("", 1, 1)


def test_a_references_box_is_an_ordinary_box():
    """Its list is the file's, not the box's, and nothing can be typed in
    it."""
    a = _emptied(_slide(_one("text", bib=1, bibCont=1, bibN=4)))["annots"][0]
    assert not {"bib", "bibCont", "bibN"} & set(a)


def test_the_slides_design_and_its_number_stay():
    was = [_one("rect"), _one("arrow"), _one("draw"), _one("camera"),
           {"k": "text", "oid": "n", **BOX, "text": "{n}", "role": "num"}]
    assert _emptied(_slide(*was))["annots"] == was


def test_a_shape_keeps_steps_that_say_nothing():
    looks, says = _emptied(_slide(
        _one("rect"),
        _one("rect", states=[{"k": "text", "text": W}], gen={"src": W})))[
        "annots"]
    assert looks["states"] == [{"shape": "rect"}]
    assert "states" not in says and "gen" not in says


def test_what_was_tied_to_a_chart_or_a_book_is_free():
    a, b = _emptied(_slide(
        _one("rect", tie={"to": "series", "id": "chart", "at": W, "m": "from"}),
        _one("arrow", fb="b1", fbf=1, fbm="only")))["annots"]
    assert "tie" not in a and not {"fb", "fbf", "fbm"} & set(b)


def test_a_box_leaves_its_set_of_clones():
    """in it, its words would come back with the next change to a clone"""
    text, pic = _emptied(_slide(
        _one("text", cmp="c1", ci=0, cinst="i1", cit=W),
        _one("image", cmp="c1", ci=1, cinst="i1")))["annots"]
    for a in (text, pic):
        assert not {"cmp", "ci", "cinst", "cit"} & set(a)


def test_what_was_said_of_the_slide_goes_too():
    s = _emptied(_slide(
        notes=W, comments=[{"id": "c", "text": W, "t": 1}], hidden=[W],
        narr={"vkey": W, "dur": 3}, ci=W, cs=W, cp="t", bibAuto=1,
        lay="mine", bg="#123", trans="fade", goal=2))
    assert s == {"layout": "blank", "panes": [], "annots": [], "lay": "mine",
                 "bg": "#123", "trans": "fade", "goal": 2}


def test_a_title_slide_has_no_title():
    s = _emptied({"layout": "title", "panes": [], "annots": [], "title": W,
                  "sub": W, "tprops": {"size": 7}})
    assert (s["title"], s["sub"], s["tprops"]) == ("", "", {"size": 7})


def test_an_empty_copy_is_a_slide_the_format_knows():
    s = _emptied(_slide(*(_one(k) for k in FULL), notes=W))
    bad = [str(p) for p in validate_deck({"name": "t", "slides": [s]})]
    assert not bad, bad
