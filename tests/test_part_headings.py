"""A part in the strip is its own kind of row, and opens as you reach it.

partFoldPlan (what the rule folds when the slide on screen reaches a part)
and partFoldCfg (the setting, read safely) run under the JS engine. The
wiring (the session layer over the file's folds, the strip's stamp, the
heading, the controls for the rule) is pinned as text.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node(src + "\n" + body)


def _plan(runs, here, cfg):
    return _run(("partFoldPlan",), "console.log(JSON.stringify(partFoldPlan("
                + json.dumps(runs) + "," + json.dumps(here) + ","
                + json.dumps(cfg) + ")));\n")


def _p(pid, n=3, mb=0.0):
    return {"id": pid, "n": n, "bytes": int(mb * 1048576)}


_ALWAYS = {"rule": "always", "slides": 20, "mb": 5}


@needs_js
def test_always_opens_the_part_you_reach_and_closes_the_rest():
    runs = [_p("a"), _p("b"), _p("c")]
    assert _plan(runs, "b", _ALWAYS) == {"a": True, "b": False, "c": True}
    # on the talk's own slides, every part is closed
    assert _plan(runs, "", _ALWAYS) == {"a": True, "b": True, "c": True}


@needs_js
def test_never_leaves_every_fold_to_you():
    runs = [_p("a"), _p("b")]
    assert _plan(runs, "a", {"rule": "never", "slides": 20, "mb": 5}) == {}
    assert _plan(runs, "a", None) == {}


@needs_js
def test_big_closes_only_parts_over_the_limits_and_opens_the_one_reached():
    cfg = {"rule": "big", "slides": 10, "mb": 2}
    runs = [_p("small"), _p("long", n=11), _p("heavy", mb=2.5),
            _p("here", n=40, mb=9)]
    # a part at the limit is not over it; the one you reach opens however
    # big; a small one is left as it is (not in the answer)
    assert _plan(runs, "here", cfg) == {"long": True, "heavy": True,
                                         "here": False}
    assert _plan([_p("edge", n=10, mb=2)], "", cfg) == {}


@needs_js
def test_the_setting_reads_safely_whatever_is_stored():
    def cfg(stored):
        body = ("var lsGet=function(){return " + json.dumps(stored) + ";};\n"
                "console.log(JSON.stringify(partFoldCfg()));\n")
        return _run(("partFoldCfg",), "var PART_FOLD_KEY='k';\n" + body)
    assert cfg(None) == {"rule": "always", "slides": 20, "mb": 5}
    assert cfg("not json") == {"rule": "always", "slides": 20, "mb": 5}
    assert cfg(json.dumps({"rule": "big", "slides": 7, "mb": 1.5})) == \
        {"rule": "big", "slides": 7, "mb": 1.5}
    assert cfg(json.dumps({"rule": "nope", "slides": -3, "mb": "x"})) == \
        {"rule": "always", "slides": 20, "mb": 5}


def test_the_rules_folds_are_the_sessions_laid_over_the_files():
    deck = _deck()
    # sectionRuns asks secFolded, which takes a part's session fold first
    assert "fold:secFolded(id)," in lift_fn(deck, "sectionRuns")
    sf = lift_fn(deck, "secFolded")
    # and, in a talk of presentations, a section's
    assert ("(d.link||(typeof partTalkHeads==='function'&&partTalkHeads()))"
            "\n       &&typeof partFoldNow==='function'") in sf
    assert sf.index("partFoldNow()") < sf.index("return !!d.fold;")
    # per deck: section ids are each deck's own
    assert "partFoldSess[nm]" in lift_fn(deck, "partFoldNow")
    # a fold clicked on a part holds over the rule until the next part
    fs = lift_fn(deck, "foldSection")
    assert ("if((d.link||(typeof partTalkHeads==='function'&&partTalkHeads()))"
            "\n       &&typeof partFoldSet==='function') partFoldSet(id,on);"
            ) in fs
    # the rule writes nothing to the deck: no markDirty, no sections
    auto = lift_fn(deck, "partAutoFold")
    assert "markDirty" not in auto and "pres.sections" not in auto
    assert "partFoldPlan(runs,here,cfg)" in auto
    # once per part reached, not on every build
    assert "partFoldAt[nm]===here) return false;" in auto
    # and says whether a fold changed, for the strip's anchor
    assert "if(!!now[id]!==!!plan[id]) moved=true;" in auto
    assert "return moved;" in auto


def test_the_rule_is_applied_before_the_strip_moves_its_mark():
    deck = _deck()
    rf = lift_fn(deck, "renderFilm")
    assert rf.index("partAutoFold()") < rf.index("filmMoveMark(list)")
    # a fold the rule changed is in the stamp, so that slide change
    # rebuilds the strip rather than only moving its mark
    assert "JSON.stringify(partFoldNow())" in lift_fn(deck, "filmStampKey")


def test_a_part_is_a_heading_of_its_own():
    deck = _deck()
    row = lift_fn(deck, "secRow")
    # the colour and the name, then "linked"; on hover only where the part
    # is from, never where it is kept
    for bit in ("'film-sec-part film-part-kind'", "pb.textContent='linked';",
                "el.title='Linked from “'+lkd.deck+'”';", "'--part-c'"):
        assert bit in row, bit
    assert "deckWhere(" not in row
    for gone in ("'film-part-ic'", "'film-part-from'"):
        assert gone not in row, gone
    # where it lives is in the kept row's key, so the heading follows it
    kept = lift_fn(deck, "filmSecRowKept")
    assert "deckWhere(lk.deck).text" in kept
    css = assets.load("css/deck.css")
    rule = re.search(r"\n\.film-sec\.linked\{([^}]*)\}", css).group(1)
    assert "border:1px solid color-mix(in srgb,var(--part-c,var(--accent))" \
        in rule
    # two lines: the name gets the strip's width, not what is left of it
    assert 'grid-template-areas:"fold dot name name" ". . kind n";' \
        in rule
    assert ".film-sec.linked .film-sec-t{font-family:var(--sans);" in css


def test_the_rule_has_doors_where_parts_are():
    deck = _deck()
    # the Contents view shows no settings (the Combine tab's Settings
    # dialog has the rule, pzBoot's radios)
    assert "function partFoldControl(" not in deck
    boot = lift_fn(deck, "pzBoot")
    assert "tick('pz-fold-'+r,function(v){if(v) partFoldCfgSet({rule:r});});" \
        in boot
    # a part's right-click menu offers the three, the current one ticked
    menu = lift_fn(deck, "filmRunMenu")
    assert "{fly:'Collapse by themselves',ic:'collapse',of:['folding']}" \
        in menu
    assert ("cmOn(row(o[1],function(){partFoldCfgSet({rule:o[0]});},o[2]),\n"
            "          c.rule===o[0]);") in menu
    # a change is applied at once, from where you stand
    st = lift_fn(deck, "partFoldCfgSet")
    assert "partFoldSess={};partFoldAt={};" in st and "renderFilm()" in st
    assert "partFoldControlsSync();" in st


def test_a_parts_weight_counts_its_clips_and_figure_copies():
    # weighed slide by slide (Split cuts by the same megabytes), with a
    # clip or figure copy shared by two slides counted once in the run
    pb = lift_fn(_deck(), "partBytes")
    assert "w=slideWeight(pres.slides[i]);" in pb
    assert "if(!seen[k]){seen[k]=1;n+=w.m[k];}" in pb
    pb = lift_fn(_deck(), "slideWeight")
    assert "mediaStore()[a.vkey]" in pb and "EMBED[k].html.length" in pb
    assert "JSON.stringify(s).length" in pb
    # embKeyRaw, never embKey: weighing a part must not fetch anything
    assert "embKeyRaw(a.ref)" in pb and "embKey(a.ref)" not in pb


# ---- A heading goes to its run, and the part you reach stays put ----

def test_a_heading_click_goes_to_its_run():
    deck = _deck()
    row = lift_fn(deck, "secRow")
    i = row.index("filmSecGo(r);")
    # the fold, the colour, the part's door and the buttons keep theirs
    assert "ev.target.closest('button,input')) return;" in row[i - 200:i]
    go = lift_fn(deck, "filmSecGo")
    # back to the slide left in that run this session, as its tab does
    assert "shtAt[pres.name]" in go and "if(to!==cur) go(to);" in go
    css = assets.load("css/deck.css")
    assert ".film-sec:hover{background:var(--surface-hover);}" in css


def test_the_part_you_reach_stays_where_it_was_on_screen():
    deck = _deck()
    rf = lift_fn(deck, "renderFilm")
    # read before the build, only when the rule changed a fold
    assert ("var refold=(typeof partAutoFold==='function')"
            "&&partAutoFold();") in rf
    assert "var anchor=refold&&list?filmAnchorRead(list):null;" in rf
    # put back after the scroll, before the current row is shown
    put = rf.index("if(anchor) filmAnchorPut(list,anchor);")
    assert rf.index("list.scrollTop=keepTop;") < put \
        < rf.index("filmKeepCurrent(list);")
    # only a heading on screen holds still; the talk's own: its row
    rd = lift_fn(deck, "filmAnchorRead")
    assert "er[x[1]]<=lr[x[0]]||er[x[0]]>=lr[x[1]]) return null;" in rd
    sel = lift_fn(deck, "filmAnchorSel")
    assert ".film-sec[data-sec=" in sel and ".film-row[data-idx=" in sel


def test_the_parts_view_buttons_are_not_the_ribbons():
    # .rbn-sm's padding and gap are tokens on .deck; the view is on the
    # page, so they came to nothing
    btn = lift_fn(_deck(), "partBtn")
    assert "b.className='dbtn prt-b'+" in btn
    assert "className='dbtn rbn-sm" not in btn
    css = assets.load("css/deck.css")
    # the binder's picker is the same kind of view and shares them
    assert (".deck-overview .dbtn.prt-b,.deck-parts .dbtn.prt-b"
            "{display:inline-flex;align-items:center;gap:5px;\n  "
            "padding:4px 10px;") in css
