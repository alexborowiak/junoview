"""Everything about a deck except the canvas you edit it on: the normalized
stored shape, the anchors that bind slides to cells, and the rail you pick
one from. Decks travel in the notebook's own metadata, in a sidecar, or in
the project file, and as_presentations flattens all three -- including
older layouts -- into one form, so a deck saved months ago still opens.
Anchors are ids rather than positions, which is what lets a deck survive the
notebook being reordered and re-run. The rail is a radio: exactly one
presentation is current at a time, and Notebooks is always the way back.
"""

from __future__ import annotations

import copy
import json
import re

from junoview.branding import _ICON_PATHS
from junoview.notebook.parser import parse_notebook
from junoview.notebook.presentations import (
    as_presentations,
    deck_json,
    plain_presentations,
)


def test_demo_page_renders_and_embeds_its_presentation(doc, out):
    """The demo doc renders, and its deck travels with the page."""
    assert "Demo analysis" in out and "Climatology" in out and "provsvg" in out
    # presentation plumbing, incl. legacy single-deck conversion
    assert doc.presentations and doc.presentations[0]["name"] == "demo"
    assert doc.presentations[0]["slides"][0]["panes"] == ["clim", "cell:md1"]
    legacy = as_presentations({"slides": [
        {"kind": "card", "anchor": "a", "beside": ["b"]}]})
    assert legacy[0]["slides"][0] == {"layout": "halves", "panes": ["a", "b"]}
    assert '"panes": ["clim", "cell:md1"]' in out
    assert 'class="nb-data"' in out and 'id="app-data"' in out
    assert 'id="presstrip"' in out and 'id="tv-markdown"' in out
    # Open documents are conventional tabs now; the presentation rail
    # does not pose as a separate "Notebooks" destination.
    assert 'id="pr-docs"' not in out and 'id="pr-new"' in out
    assert 'id="top-tabstrip"' in out and 'id="tabstrip"' in out
    assert 'id="deck-docs"' not in out


def test_as_presentations_normalizes_new_layouts_and_title_slides():
    """new slide layouts, title slides and annotations survive normalizing"""
    pres2 = as_presentations([{"name": "n", "slides": [
        {"layout": "rows", "panes": ["a"]},
        {"layout": "title", "title": "Hi", "sub": "there",
         "annots": [{"k": "text", "x": 5, "y": 5, "text": "note"}]},
    ]}])
    assert pres2[0]["slides"][0] == {"layout": "rows", "panes": ["a", None]}
    t_slide = pres2[0]["slides"][1]
    assert t_slide["layout"] == "title" and t_slide["title"] == "Hi"
    assert t_slide["panes"] == [] and t_slide["annots"][0]["text"] == "note"


def test_slide_builder_keeps_slide_props_and_annotation_refs(out):
    """Normalising a deck preserves per-slide title props and the free
    annotations, and a blank layout stays blank (no implied panes)."""
    pres3 = as_presentations([{"name": "x", "slides": [
        {"layout": "title", "title": "T",
         "tprops": {"x": 30, "y": 20, "size": 5}},
        {"layout": "blank",
         "annots": [{"k": "cell", "x": 1, "y": 1, "w": 40, "h": 40,
                     "ref": "demo::clim"}]},
    ]}])
    assert pres3[0]["slides"][0]["tprops"]["x"] == 30
    blank = pres3[0]["slides"][1]
    assert blank["panes"] == [] and blank["annots"][0]["ref"] == "demo::clim"
    assert "lay-picker" in out and "an-cellbtn" in out
    # when the present-mode control bar docks to the top, the exit button
    # is pinned out of its way
    assert (
        "body.pbpos-top .pb-exit{position:absolute;top:8px;right:48px"
    ) in out


def test_presentation_normalization_keeps_folder_and_hidden_steps(out):
    """``as_presentations`` must not drop per-deck / per-slide state.

    A deck's folder survives normalization (and the UI can create new
    ones), and the code-trace hidden-step list survives normalization per
    slide -- empty entries are dropped.
    """
    pres_f = as_presentations([{"name": "a", "folder": "paper 1",
                                 "slides": []}])
    assert pres_f[0]["folder"] == "paper 1"
    assert 'id="pr-newfold"' in out
    # code-trace hidden-step list survives normalization (per slide)
    pres_h = as_presentations([{"name": "h", "slides": [
        {"layout": "blank", "panes": [],
         "annots": [{"k": "cell", "x": 5, "y": 5, "w": 40, "h": 40,
                     "ref": "clim"}],
         "hidden": ["nb::cell:c-prep", ""]}]}])
    assert pres_h[0]["slides"][0]["hidden"] == ["nb::cell:c-prep"]


def test_deck_anchors_survive_cell_reorder_and_edits(nb):
    """decks survive notebook edits: anchors are ids, never positions --
    reordering cells and editing text must keep every anchor alive
    """
    nb_edit = copy.deepcopy(nb)
    nb_edit["cells"] = list(reversed(nb_edit["cells"]))
    for c in nb_edit["cells"]:
        if c.get("id") == "md1":
            c["source"] = "EDITED prose, same cell id"
    doc_e = parse_notebook(nb_edit)
    anchors_e = {it.anchor for s in doc_e.sections for it in s.items}
    assert "clim" in anchors_e and "cell:md1" in anchors_e
    assert "fig2" in anchors_e


def test_positional_anchor_survives_a_content_edit():
    """Id-less figure cells anchor by position, and that anchor survives a
    content edit (the code-derived title changes, the anchor must not) -- so
    a deck frame keeps resolving after the notebook is refreshed."""
    a_before = parse_notebook({"cells": [{"cell_type": "code",
        "source": "#| display: figure\nplot(a)", "outputs": [
        {"output_type": "display_data", "data": {"image/png": "aGk="}}]}]})
    a_after = parse_notebook({"cells": [{"cell_type": "code",
        "source": "#| display: figure\nplot(a, b, c, lw=2)", "outputs": [
        {"output_type": "display_data", "data": {"image/png": "aGk="}}]}]})
    an_b = a_before.sections[0].items[0].anchor
    an_a = a_after.sections[0].items[0].anchor
    assert an_b == an_a == "cell:p0", (an_b, an_a)


def test_anchors_reach_the_page_and_fall_back_to_ids(out, items):
    """Anchors fall back to node id / cell id, and reach the payload."""
    assert 'data-anchor="clim"' in out and 'data-anchor="cell:md1"' in out
    assert '"stem": "demo"' in out or '"stem":"demo"' in out
    assert any(it.anchor == "clim" for it in items)
    assert any(it.anchor == "cell:md1" for it in items)


def test_presentation_rail_lists_presentations_without_a_notebooks_button(out):
    """A presentation row lights up only while its deck is open. Open
    notebook tabs have their own clearly labelled part of the rail.
    """
    assert '<span class="pr-t">Notebooks</span>' not in out
    assert '<div class="pr-label pr-nblabel" id="pr-nblabel">Open files</div>' in out
    assert '<div class="pr-label">Presentations</div>' in out
    assert "isCur&&editing?' current editing'" in out
    assert ".pr-item.current{background:var(--cyan-deep)" in out
    # The redundant builder Close and the redundant Notebooks route are gone.
    assert 'id="dc-close"' not in out


def test_presentations_rail_auto_hide_is_off_by_default(out):
    """The presentations rail can auto-hide, OFF by default."""
    # pr-auto has an aria-label between the two attributes, so the pin holds
    # them separately
    assert 'id="pr-auto" aria-label=' in out
    assert re.search(r'id="pr-auto"[^>]*aria-pressed="false"', out)
    assert "body.prrail-auto.prrail-peek .presrail{transform:none;}" in out
    # the panel keeps a real width while auto-hidden, or translateX(-100%)
    # is 100% of nothing and its contents overflow a 0px box as artefacts
    assert "body.prrail-auto .presrail{width:176px;overflow:hidden;}" in out
    assert "transform:translateX(-100%);" in out
    # data-ic placeholders are expanded at render time, so assert on the
    # icon's path data, not on the placeholder that legitimately vanishes
    assert 'class="pr-foot"' in out
    assert _ICON_PATHS["autohide"][:26] in out
    assert "'junoview:presrail:auto'" in out


def test_no_notebook_block_leads_the_left_column(out):
    """The left column is the thumbnails and nothing else.

    There is no "back to notebooks" header, no notebook list, no Refresh all
    and no More menu holding the lock verbs, so the block, its builder, its
    fold preference and its floating More menu are all gone. Refreshing is
    Home > Update, and the lock verbs live in that menu.
    """
    assert 'id="dc-nbs"' not in out
    assert "function buildNbsInto" not in out
    assert "function renderPresNbs" not in out
    assert "function renderNbsMenu" not in out
    assert "function openPresNbs" not in out
    assert "junoview-nbs-fold" not in out
    assert "nbs-more-menu" not in out
    # pinned on the build line: the words survive in a markup comment
    assert "bic('reload')+' Refresh all'" not in out
    assert "Back to all notebooks" not in out
    # the builder column renders without it
    assert "    renderPresRow(true);renderControls();renderFilm();" in out
    # the lock verbs did not go with it: they are rows of the Update menu,
    # each naming what it locks, so no heading says it over them
    for label in ("Lock all figures", "Unlock all figures",
                  "Load locked versions"):
        assert label in out, label
    assert "menuHead(hum,'every figure at once');" not in out
    # the advanced code-type filter is unrelated and stays
    assert 'id="ck-filter-btn"' in out and 'id="ck-filter-menu"' in out


def test_self_contained_decks_keep_embedded_snapshots():
    """A saved deck may carry its own copy of every placed card.

    So that a deck opens without its notebook (or without the internet to
    re-fetch a URL notebook), the editor writes each placed card's rendered
    body into ``p.emb`` at save time. This rebuild must pass it through,
    shape-checked with junk dropped, or a project save would strip the deck
    back to refs.
    """
    good = {"title": "Climatology", "kind": "figure",
            "html": "<div class=\"cardbody\"><img src=\"data:,\"></div>"}
    pres = as_presentations([{"name": "n", "slides": [], "emb": {
        "demo::clim": good,
        "demo::junk": {"title": "no html"},
        "demo::worse": "not even a dict",
    }}])
    assert pres[0]["emb"] == {"demo::clim": good}
    # an all-junk emb vanishes rather than surviving as {}
    pres2 = as_presentations([{"name": "n", "slides": [],
                                "emb": {"x": {"title": "no html"}}}])
    assert "emb" not in pres2[0]


def test_python_normalizer_keeps_what_the_editor_keeps():
    """The two whitelists (normPres in deck.js, this one) must agree.

    Speaker notes, per-slide looks, the talk clock, watermarks and named
    styles are whitelisted in the editor, and must not be shed by a
    round-trip through Python (a project save, a sidecar load).
    """
    pres = as_presentations([{
        "name": "n", "talkMins": 12, "notes": "whole-talk notes",
        "wmark": {"text": "DRAFT"}, "head": {"text": "h"},
        "foot": {"text": "f"}, "styles": {"heading": {"size": 5}},
        "pad": [{"name": "pad", "text": "scratch"}],
        "slides": [{"layout": "blank", "bg": "#fff",
                    "notes": "say this slowly", "goal": 2.5,
                    "border": {"w": 1}, "grpmeta": {"g1": {"name": "x"}}}],
    }])
    p = pres[0]
    assert p["talkMins"] == 12 and p["notes"] == "whole-talk notes"
    assert p["wmark"]["text"] == "DRAFT" and p["styles"]["heading"]["size"] == 5
    assert p["pad"][0]["text"] == "scratch"
    s = p["slides"][0]
    assert s["bg"] == "#fff" and s["notes"] == "say this slowly"
    assert s["goal"] == 2.5 and s["border"]["w"] == 1
    assert s["grpmeta"]["g1"]["name"] == "x"


def test_a_malformed_value_is_dropped_and_the_rest_loads():
    """A number too big to be a float (a file may spell one out in 400
    digits) must not raise OverflowError and stop the project opening. Nor
    may an infinity through, which no page can read back."""
    big = 10 ** 400
    for bad in (big, -big, float("inf"), float("nan"), True, "x", None):
        deck = as_presentations([{
            "name": "n", "talkMins": bad, "sbv": {"x": bad, "y": 0, "w": 1},
            "lbm": {"t": bad, "r": 1, "b": 1, "l": 1},
            "slides": [{"layout": "blank", "goal": bad, "tdur": bad,
                        "notes": "kept", "narr": {
                            "vkey": "a", "dur": bad, "n0": bad,
                            "clk": [[bad, 1], [1, bad], [2, 3]]}}],
        }, {"kind": "starboard", "slides": [],
            "sbv": {"x": 0, "y": 0, "w": bad}}])
        assert deck[0] == {"name": "n", "slides": [{
            "layout": "blank", "panes": [], "notes": "kept",
            "narr": {"vkey": "a", "clk": [[2, 3]]}}]}
        assert "sbv" not in deck[1]
        col = as_presentations([{"kind": "collection", "items": [
            {"ref": "a", "at": bad, "box": {"x": bad, "y": 1, "w": 300}}]}])
        assert col[0]["items"] == [{"k": "cell", "ref": "a"}]
    # ...nor in what is kept whole, from a file or a notebook's metadata
    text = ('{"presentations": [{"name": "n", "slides": [{"layout": "blank",'
            ' "annots": [{"k": "rect", "x": 1e999, "y": NaN, "w": 5}]}]}]}')
    for pres in (as_presentations(deck_json(text)),
                 plain_presentations(json.loads(text))):
        assert pres[0]["slides"][0]["annots"] == [
            {"k": "rect", "x": None, "y": None, "w": 5}]
    # something else where a list or a name belongs
    for bad in (42, True, "x", {"a": 1}, [], None):
        assert as_presentations([{
            "name": "n", "scripts": bad, "slides": [
                {"layout": bad, "panes": bad, "notes": "kept"}]},
            {"kind": "collection", "items": bad},
            {"kind": "binder", "gone": bad, "dirs": bad, "members": bad},
        ])[0]["slides"][0]["notes"] == "kept"


def test_the_page_drops_the_same_numbers():
    """JSON.parse reads 1e999, and a number of 400 digits, as Infinity, and
    normPres must not keep it (a slot of Infinity minutes, a click of
    Infinity, a board Infinity wide, a note made at no date). Both
    normalisers are given the file's own text."""
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn, lift_var
    from junoview import assets

    eng = js_engine()
    if eng is None:
        pytest.skip("no JavaScript engine")
    text = """[{"name": "n", "talkMins": BAD,
      "sbv": {"x": BAD, "y": 0, "w": 1}, "lbm": {"t": BAD, "r": 1, "b": 1,
      "l": 1}, "slides": [{"layout": "blank", "goal": BAD, "tdur": BAD,
        "notes": "kept", "narr": {"vkey": "a", "dur": BAD, "n0": BAD,
          "clk": [[BAD, 1], [1, BAD], [2, 3]]},
        "annots": [{"k": "rect", "x": BAD, "y": 1, "w": 5, "h": 5}]}]},
     {"name": "b", "kind": "starboard", "slides": [],
      "sbv": {"x": 0, "y": 0, "w": BAD}},
     {"name": "c", "kind": "collection", "items": [{"id": "i1", "ref": "a::b",
      "at": BAD, "box": {"x": BAD, "y": 1, "w": 300}}]},
     {"name": "p", "kind": "notes", "slides": [], "cards": [{"id": "k1",
      "title": "t", "bin": BAD, "told": BAD, "made": BAD, "at": BAD, "pics":
      [{"id": "q", "src": "data:image/png;base64,AA", "w": BAD, "h": 2}]}]},
     {"name": "s", "slides": [{"layout": "blank", "sec": "z"}], "sections":
      {"z": {"name": "Z", "link": {"deck": "d", "sig": "", "at": BAD}}}}]"""
    bads = ["1e999", "-1e999", "1" + "0" * 400]
    src = assets.deck_js()
    code = """
var PRESETS={},BUILTIN_STYLE_IDS=[],LAYOUTBYID={};
function deep(o){return JSON.parse(JSON.stringify(o));}
function normRef(a){return a;} function nsKey(s,a){return s+'::'+a;}
function emptySlide(){return {layout:'blank',panes:[]};}
function splitRef(r){return r.split('::');}
function colId(){return 'x';} function jnId(){return 'x';}
function embAbsorb(){} function jnColor(){return ['none'];}
Date.now=function(){return 7;};
""" + lift_var(src, "ANN_WORDS") + "\n".join(lift_fn(src, f) for f in (
        "normPres", "isObj", "fileObjs", "fileWords", "annRead",
        "guidesRead", "advSec", "advAutoNorm",
        "colNorm", "colNormItem", "colRideNorm", "colBoxNorm",
        "colBoxMin", "colPlayNorm", "colPlayFxs", "colPlayDef", "colFin",
        "colIsFurn", "colShapeIds", "colAnimFxs", "colMotionIds", "colHex",
        "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnNorm", "jnItemH",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnAliasesOf", "jnLinkAttrs", "jnLabelOf", "jnIdOk", "jnDueOk",
        # a note's properties and the page's types are checked too
        "jnPropsNorm", "jnPropDefsNorm", "jnTypesNorm", "jnTypeNorm", "jnTypeIcons",
        "jnPropKinds"))
    code += ("\nvar T=" + json.dumps(text) + ";console.log(JSON.stringify("
             + json.dumps(bads) + ".map(function(b){return JSON.parse("
             "T.split('BAD').join(b)).map(function(p){return "
             "normPres(p);});})));")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "run.js"
        f.write_text(code, encoding="utf-8")
        r = subprocess.run(eng[0] + [str(f)], capture_output=True, text=True,
                           encoding="utf-8", env=eng[1], timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    for bad, got in zip(bads, json.loads(r.stdout.strip().splitlines()[-1]),
                        strict=True):
        deck, board, col, notes, sec = got
        assert deck["slides"] == [{
            "layout": "blank", "panes": [], "notes": "kept",
            "narr": {"vkey": "a", "clk": [[2, 3]]},
            "annots": [{"k": "rect", "x": None, "y": 1, "w": 5, "h": 5}],
        }], bad
        assert not {"talkMins", "sbv", "lbm"} & set(deck), bad
        assert "sbv" not in board, bad
        assert col["items"] == [{"id": "i1", "k": "cell", "ref": "a::b",
                                 "src": "a"}], bad
        assert notes["cards"] == [{
            "id": "k1", "title": "t", "text": "", "made": 7, "at": 7,
            "pics": [{"id": "q", "src": "data:image/png;base64,AA"}]}], bad
        assert sec["sections"]["z"]["link"]["at"] == 0, bad
        # as Python has them (it names what has no name, and the day)
        py = as_presentations(deck_json(
            '{"presentations": ' + text.replace("BAD", bad) + "}"))
        if "e" in bad:          # (a box keeps Python's own 400 digits)
            assert py[0]["slides"] == deck["slides"], bad
        assert not {"talkMins", "sbv", "lbm"} & set(py[0]), bad
        assert "sbv" not in py[1] and "at" not in py[2]["items"][0], bad
        assert set(py[3]["cards"][0]) == set(notes["cards"][0]), bad
        assert set(py[3]["cards"][0]["pics"][0]) == {"id", "src"}, bad


def test_deck_editor_ships_the_embedded_snapshot_machinery(out):
    """The page carries the self-contained-deck plumbing end to end.

    Capture at save (embedAssets), the understudy lookup (resolveRef falls
    back to embItem), and the edit-time chip that says a frame is showing
    the deck's own copy rather than a live notebook card.
    """
    assert "function embedAssets" in out and "function embItem" in out
    assert "return embItem(ref);" in out
    # said in Object info, never on the frame
    assert "c.classList.add('an-embedded')" in out
    assert "row('Figure','A saved copy. Its notebook is not open');" in out
    assert "an-embchip" not in out
    # preflight names both failure modes: no copy at all, and copy-only
    assert "no copy is saved" in out
    assert "shows its saved copy" in out


# ---------------------------------------------------------------------------
# where the deck-file functions live
# ---------------------------------------------------------------------------

def test_the_module_that_says_getting_no_longer_puts():
    """`loader.py`'s first line is "Getting notebooks from where they live:
    disk, or a URL". `embed_deck` writes a deck into a notebook, which is the
    opposite of getting one, and `deck_json` parses a deck file, which is not
    a notebook at all.

    Both live beside `as_presentations`, which `embed_deck` calls and which
    is the reason its output is a shape the editor can open.
    """
    import inspect

    from junoview.notebook import loader, presentations

    assert "def embed_deck" in inspect.getsource(presentations)
    assert "def deck_json" in inspect.getsource(presentations)
    src = inspect.getsource(loader)
    assert "def embed_deck" not in src
    assert "def deck_json" not in src
    # ...and loader stopped needing a writer at all
    assert "write_text" not in src


def test_the_public_name_did_not_move():
    """`junoview.embed_deck` is a documented name and the
    `semantic_render` shim re-exports it. A relocation that renamed
    either would be a break dressed up as tidying.
    """
    import junoview
    from junoview.notebook.presentations import embed_deck

    assert junoview.embed_deck is embed_deck
    assert "embed_deck" in junoview.__all__
    # the shim warns on import by design, which is not this test's news
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        import semantic_render
    assert semantic_render.embed_deck is embed_deck


def test_embedding_still_writes_what_the_editor_reads(tmp_path):
    """The behaviour, not the address: a deck file goes into
    metadata.semantic.presentations, normalised, and the old `deck` key
    is cleared out.
    """
    import json

    from junoview.notebook.presentations import (
        as_presentations,
        embed_deck,
    )

    nb = {"cells": [], "metadata": {"semantic": {"deck": {"old": 1}}},
          "nbformat": 4, "nbformat_minor": 5}
    nbp = tmp_path / "n.ipynb"
    nbp.write_text(json.dumps(nb), encoding="utf-8")
    deck = {"presentations": [{"name": "T", "slides": [
        {"layout": "blank", "annots": [{"k": "text", "x": 1, "y": 2,
                                        "text": "hi"}]}]}]}
    dp = tmp_path / "d.junoview"
    dp.write_text(json.dumps(deck), encoding="utf-8")
    embed_deck(nbp, dp)
    got = json.loads(nbp.read_text(encoding="utf-8"))
    sem = got["metadata"]["semantic"]
    assert "deck" not in sem
    assert sem["presentations"] == as_presentations(deck)
    assert sem["presentations"][0]["name"] == "T"


def test_a_deck_file_in_either_form_still_parses(tmp_path):
    """The browser saves `name.junoview.html`, a real page with the JSON in a
    script block, and bare JSON from before that still works. Both are read
    by the same function, wherever it lives.
    """
    import json

    from junoview.notebook.presentations import deck_json

    body = json.dumps({"presentations": [{"name": "T", "slides": []}]})
    assert deck_json(body)["presentations"][0]["name"] == "T"
    page = ('<!doctype html><html><body>'
            '<script type="application/json" id="junoview-data">\n'
            + body + '\n</script></body></html>')
    assert deck_json(page)["presentations"][0]["name"] == "T"
    import pytest
    with pytest.raises(ValueError):
        deck_json("<html><body>nothing here</body></html>")
