"""Picture and pattern fills, blend modes and picture filters.

One shape of fill (`fp`) for a shape, a text box, a table's cell and a
slide's page; `blend`; and four more keys in a picture's `pfx`. What the
saved keys are kept as, what a .pptx is written with and what one gives
back. The drawing itself is driven in test_picture_fills_in_a_browser.py.
"""
from __future__ import annotations

import base64
import io
import json
import re
import zipfile

import pytest

import pptx_fixture
from helpers_js import build_pptx, js_engine, lift_fn, lift_var, run_fn
from junoview import assets
from junoview.notebook import deck_schema
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations

PNG = "data:image/png;base64," + base64.b64encode(
    pptx_fixture.png(40, 20, (30, 120, 200))).decode("ascii")
# ECMA-376's ST_PresetPatternVal, all of them
OOXML = set("""pct5 pct10 pct20 pct25 pct30 pct40 pct50 pct60 pct70 pct75 pct80
pct90 horz vert ltHorz ltVert dkHorz dkVert narHorz narVert dashHorz dashVert
cross dnDiag upDiag ltDnDiag ltUpDiag dkDnDiag dkUpDiag wdDnDiag wdUpDiag
dashDnDiag dashUpDiag diagCross smCheck lgCheck smGrid lgGrid dotGrid
smConfetti lgConfetti horzBrick diagBrick solidDmnd openDmnd dotDmnd plaid
sphere weave divot shingle wave trellis zigZag""".split())


def _patterns():
    src = assets.deck_js()
    return re.findall(r"\['(\w+)','([^']+)','([0-9a-f]{16})'\]",
                      lift_var(src, "FP_PATTERNS"))


def test_every_pattern_powerpoint_has_is_here_once():
    pats = _patterns()
    assert {p[0] for p in pats} == OOXML
    assert len(pats) == len(OOXML) == 54
    assert len({p[1] for p in pats}) == 54      # and each has its own name
    assert len({p[2] for p in pats}) == 54      # and its own drawing


def test_a_percentage_has_more_of_it_than_the_one_before():
    # (20% is an eighth: PowerPoint's is, read off its own drawing)
    on = [bin(int(bits, 16)).count("1") for name, _w, bits in _patterns()
          if name.startswith("pct")]
    assert len(on) == 12 and on == sorted(on) and len(set(on)) == 12


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_what_a_fill_is_kept_as():
    src = assets.deck_js()
    got = run_fn(src, "fpNorm", [
        [None], ["x"], [[1]], [{"k": "pic", "src": "https://x/y.png"}],
        [{"k": "pat", "p": "wdUpDiag"}],
        [{"k": "pat", "p": "wdUpDiag", "f": "@accent", "b": "#FFF8E8"}],
        [{"k": "pat", "p": "not a pattern!"}],
        [{"k": "pat", "p": "pct20", "f": "url(x)", "b": "red;"}],
        [{"k": "pic", "src": PNG, "w": 40, "h": 20, "c": "#1e78c8",
          "x": -300, "y": 7.6, "s": 50, "zz": 1}],
        [{"k": "pic", "src": PNG, "w": 40, "h": 20, "t": True, "s": 9000,
          "x": 0}],
    ])
    assert got[:4] == [None] * 4
    assert got[4] == {"k": "pat", "p": "wdUpDiag", "f": "#000000",
                      "b": "#ffffff"}
    assert got[5]["f"] == "@accent" and got[5]["b"] == "#FFF8E8"
    assert got[6] is None
    assert got[7]["f"] == "#000000" and got[7]["b"] == "#ffffff"
    # cropped: no tile size; the place held to its range, and nothing else
    assert got[8] == {"k": "pic", "src": PNG, "w": 40, "h": 20,
                      "c": "#1e78c8", "x": -100, "y": 8}
    assert got[9] == {"k": "pic", "src": PNG, "w": 40, "h": 20, "t": 1,
                      "s": 800}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_fill_that_is_none_is_not_kept_on_an_object():
    src = assets.deck_js()
    tidy = ("  function tidy(a){\n" + lift_fn(src, "fpNorm") + "\n"
            + lift_fn(src, "fpTidy") + "\n  fpTidy(a);return a;\n  }\n")
    got = run_fn(tidy, "tidy", [
        [{"k": "rect", "fp": {"k": "pic", "src": "http://x/p.png"}}],
        [{"k": "table", "fps": {"p1": {"k": "pat", "p": "cross"},
                                "p2": "red", "a b": {"k": "pat",
                                                     "p": "cross"}}}],
        [{"k": "table", "fps": ["x"]}], [{"k": "table", "fps": {"p": 1}}]])
    assert got[0] == {"k": "rect"}
    assert list(got[1]["fps"]) == ["p1"]
    assert got[2] == got[3] == {"k": "table"}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_filters_at_their_defaults_are_not_kept():
    src = assets.deck_js()
    got = run_fn(src, "pfxTidy", [
        [{"bl": 0, "sh": 0, "tt": 10}],
        [{"bl": 12.4, "sh": 250, "b": 10}],
        [{"tc": "#20A040", "tt": 0}],
        [{"du": ["#000000", "@accent"]}],
        [{"du": ["#000000"], "tc": "green"}],
    ])
    assert got[0] == {}
    assert got[1]["bl"] == 12 and got[1]["sh"] == 100 and got[1]["b"] == 10
    assert got[2]["tc"].lower() == "#20a040" and "tt" not in got[2]
    assert got[3] == {"du": ["#000000", "@accent"]}
    assert got[4] == {}


def test_the_saved_keys_are_known_everywhere():
    deck = {"name": "t", "slides": [{"layout": "blank", "bgp": {
        "k": "pat", "p": "lgGrid", "f": "#ccd", "b": "#fff"}, "annots": [
            {"k": "rect", "x": 1, "y": 1, "w": 10, "h": 10, "fill": 1,
             "blend": "multiply", "fp": {"k": "pic", "src": PNG, "w": 40,
                                         "h": 20}},
            {"k": "table", "x": 1, "y": 20, "rows": [["a", "b"]],
             "fills": [["fp:p1", ""]],
             "fps": {"p1": {"k": "pat", "p": "pct20", "f": "#000",
                            "b": "#fff"}}},
            {"k": "image", "x": 1, "y": 40, "src": PNG, "pfx": {
                "bl": 4, "sh": 10, "du": ["#000", "@accent"],
                "tc": "#ffffff", "tt": 5}}]}]}
    assert deck_schema.validate_deck(json.loads(json.dumps(deck))) == []
    for path, bad in ((("slides", 0, "annots", 0, "blend"), "sideways"),
                      (("slides", 0, "annots", 0, "fp"), {"k": "video"}),
                      (("slides", 0, "bgp"), "blue")):
        d = json.loads(json.dumps(deck))
        at = d
        for p in path[:-1]:
            at = at[p]
        at[path[-1]] = bad
        assert deck_schema.validate_deck(d), path
    # the page's picture is kept by the reader, and a thing that is none is not
    kept = as_presentations([json.loads(json.dumps(deck))])[0]["slides"][0]
    assert kept["bgp"]["p"] == "lgGrid"
    d = json.loads(json.dumps(deck))
    d["slides"][0]["bgp"] = {"k": "pic", "src": "javascript:1"}
    assert "bgp" not in as_presentations([d])[0]["slides"][0]


def test_every_list_of_what_a_look_is_has_the_fill():
    src = assets.deck_js()
    for name in ("SHP_SAME", "MATCH_PROPS", "MATCH_FIELDS", "CMP_FIELDS"):
        body = lift_var(src, name)
        assert "'fp'" in body and "'blend'" in body, name
    assert "boxFill:['bg','bgc','bgcol','fill','fillc','grad','fp']" \
        in lift_var(src, "CMP_FINE_FIELDS")
    assert "'bg','bgp','border'" in lift_var(src, "MG_SLIDE_KEYS")


def test_a_colour_takes_the_picture_off():
    # the fill's other doors write one fill, not a colour under a picture
    js = assets.load("js/deck/30-format-bar.js")
    assert js.count("delete a.fp") >= 2
    assert "'paint','Picture or pattern'" in js


def test_the_doors():
    html = assets.load("html/deck.html")
    assert 'id="fmt-blend"' in html and 'data-ic="blend"' in html
    from junoview.branding import _ICON_PATHS as ICONS
    assert "pattern" in ICONS and "blend" in ICONS
    sel = assets.load("js/deck/25-selecting.js")
    # a text box's row has no room at 1300 px: its Blend is by its opacity
    assert "show('#fmt-blendwrap',isNum&&!(a.k==='text'&&!isShapeText(a)));" \
        in sel
    assert "if(!cpNext) blendPick(hd);" in assets.load("js/deck/30-format-bar.js")
    assert "tblFpBlock(m,a,p)" in assets.load("js/deck/30-format-bar.js")
    assert "fpPageBlock(m);" in assets.load("js/deck/60-saving-and-export.js")


# ---- a .pptx --------------------------------------------------------------

def _spec():
    cut = {"k": "pic", "src": PNG, "crop": [0.1, 0, 0.3, 0]}
    tile = {"k": "pic", "src": PNG, "tile": {"s": 80, "tx": 0.2, "ty": 0.1,
                                             "w": 40, "h": 20}}
    pat = {"k": "pat", "prst": "wdUpDiag", "f": "#39a9c0", "b": "#102030"}
    return {
        "title": "fills", "widthMm": 339, "heightMm": 191, "bg": "#ffffff",
        "slides": [
            {"bg": "#ffffff", "fp": dict(cut), "items": [
                {"t": "rect", "x": 5, "y": 5, "w": 20, "h": 20,
                 "shape": "rect", "color": "#222222", "swPct": 0.2,
                 "fill": "#888888", "fp": dict(cut), "bgop": 0.4},
                {"t": "rect", "x": 30, "y": 5, "w": 20, "h": 20,
                 "shape": "ellipse", "color": "#222222", "swPct": 0.2,
                 "fill": "#888888", "fp": dict(tile)},
                {"t": "rect", "x": 55, "y": 5, "w": 20, "h": 20,
                 "shape": "star", "color": "#222222", "swPct": 0.2,
                 "fill": "#445566", "fp": dict(pat)},
                {"t": "text", "x": 5, "y": 40, "w": 30, "h": 10,
                 "text": "On a pattern", "sizePct": 4, "color": "#222222",
                 "bgc": "#ffffff", "fp": dict(pat)},
                {"t": "table", "x": 50, "y": 40, "w": 40, "h": 20,
                 "rows": [["a", "b"], ["c", "d"]], "cols": [50, 50],
                 "grid": 1, "sizePct": 2, "color": "#222222",
                 "fps": {"0|1": dict(pat), "1|0": dict(tile)}},
            ]},
            {"bg": "#cfd8e0", "fp": {"k": "pat", "prst": "lgGrid",
                                     "f": "#cfd8e0", "b": "#ffffff"},
             "items": [
                 {"t": "image", "x": 5, "y": 5, "w": 20, "h": 20, "src": PNG,
                  "pfx": {"duo": ["#000000", "#39a9c0"]}},
                 {"t": "image", "x": 30, "y": 5, "w": 20, "h": 20,
                  "src": PNG, "pfx": {"tc": "#1e78c8"}}]},
        ]}


@pytest.fixture(scope="module")
def pptx():
    if js_engine() is None:
        pytest.skip("no JS engine")
    data, report = build_pptx(_spec())
    assert report["skipped"] == 0
    return data


def _xml(data, name):
    return zipfile.ZipFile(io.BytesIO(data)).read(name).decode("utf-8")


def test_powerpoint_gets_its_own_fills(pptx):
    x = _xml(pptx, "ppt/slides/slide1.xml")
    bg = x.split("<p:bg>")[1].split("</p:bg>")[0]
    assert "<a:blipFill" in bg and 'srcRect l="10000" r="30000"' in bg
    assert x.count('<a:pattFill prst="wdUpDiag">') == 3   # star, box, cell
    assert '<a:fgClr><a:srgbClr val="39A9C0">' in x
    assert '<a:alphaModFix amt="40000"/>' in x
    # 20% of a 40 px tile at 80%, and 10% of its 20 px height
    tile = re.search(r'<a:tile tx="(\d+)" ty="(\d+)" sx="(\d+)" sy="(\d+)"', x)
    assert [int(v) for v in tile.groups()] == [
        round(0.2 * 40 * 9525 * 0.8), round(0.1 * 20 * 9525 * 0.8),
        80000, 80000]
    assert "<a:pattFill" in x.split("<a:tbl>")[1]
    assert "<a:blipFill" in x.split("<a:tbl>")[1]
    y = _xml(pptx, "ppt/slides/slide2.xml")
    assert '<a:pattFill prst="lgGrid">' in y.split("</p:bg>")[0]
    assert "<a:duotone>" in y and "<a:clrChange>" in y
    assert '<a:clrFrom><a:srgbClr val="1E78C8"/>' in y


def test_a_picture_that_fills_many_things_is_in_the_file_once(pptx):
    z = zipfile.ZipFile(io.BytesIO(pptx))
    media = [n for n in z.namelist() if n.startswith("ppt/media/")]
    # the fills' one, and the two pictures on the second slide
    assert len(media) == 3, media
    rels = _xml(pptx, "ppt/slides/_rels/slide1.xml.rels")
    assert len(set(re.findall(r'Target="\.\./media/([^"]+)"', rels))) == 1


def test_and_gives_them_back(pptx):
    got = read_pptx(pptx, "fills.pptx")
    assert not [x for x in got["lost"] if "fill" in str(x)]
    one, two = got["spec"]["slides"]
    assert one["bgp"]["k"] == "pic" and one["bgp"]["src"] == PNG
    # 10% cut on the left and 30% on the right: to the left of the middle
    assert one["bgp"]["x"] == -50
    by = {}
    for it in one["items"]:
        by.setdefault(it["t"], []).append(it)
    rect, oval, star = by["rect"][:3]
    assert rect["fp"]["src"] == PNG and rect["bgop"] == 0.4
    assert "op" not in rect
    assert oval["fp"]["t"] == 1 and oval["fp"]["s"] == 80
    assert (oval["fp"]["x"], oval["fp"]["y"]) == (20, 10)
    assert (oval["fp"]["w"], oval["fp"]["h"]) == (40, 20)
    assert star["fp"] == {"k": "pat", "p": "wdUpDiag", "f": "#39a9c0",
                          "b": "#102030"}
    assert by["text"][0]["fp"]["p"] == "wdUpDiag"
    tbl = by["table"][0]
    cells = {tbl["fills"][r][c]: (r, c) for r in (0, 1) for c in (0, 1)
             if tbl["fills"][r][c]}
    assert set(cells.values()) == {(0, 1), (1, 0)}
    kinds = {tbl["fps"][k.split(":")[1]]["k"] for k in cells}
    assert kinds == {"pat", "pic"}
    assert two["bgp"] == {"k": "pat", "p": "lgGrid", "f": "#cfd8e0",
                          "b": "#ffffff"}
    a, b = [it for it in two["items"] if it["t"] == "image"]
    assert a["pfx"]["du"] == ["#000000", "#39a9c0"]
    assert b["pfx"]["tc"] == "#1e78c8"


def test_a_fill_that_is_no_colour_is_not_dropped_by_the_editor(pptx):
    """specToPres: the spec's fills become the deck's own keys."""
    from test_pptx_import import _to_pres
    pr = _to_pres(read_pptx(pptx, "fills.pptx")["spec"])["pr"]
    s = pr["slides"][0]
    assert s["bgp"]["k"] == "pic"
    fps = [a["fp"]["k"] for a in s["annots"] if a.get("fp")]
    assert fps == ["pic", "pic", "pat", "pat"]
    text = [a for a in s["annots"] if a["k"] == "text"][0]
    assert text["bg"] == 1 and "bgc" not in text
    assert [a for a in s["annots"] if a["k"] == "table"][0]["fps"]
    pics = [a for a in pr["slides"][1]["annots"] if a["k"] == "image"]
    assert pics[0]["pfx"] == {"du": ["#000000", "#39a9c0"]}
    assert pics[1]["pfx"] == {"tc": "#1e78c8"}


def test_what_powerpoint_cannot_take_is_said():
    js = lift_fn(assets.deck_js(), "pptxLosses")
    assert "blended object" in js
    assert "as a picture, mixed with what is under the object" in js
    assert "with a blur, a sharpen or a see-through colour" in js
