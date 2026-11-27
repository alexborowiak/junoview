"""Choosers are compact buttons that show the current choice.

A group marked rbn-compact is folded at any width (Effect, Timing, Motion,
Transition and Flip book on Animation; Shapes on Images). Its button
carries the group's name over the pressed choice, and a MutationObserver on
aria-pressed keeps that readout current. Build order and Whole slide are
marked rbn-nofold and never fold. The text groups are untouched.

Driven at 1440px: Effect, Timing, Motion and Transition fold with "Cut",
"Still" and "On click" shown, picking Fade through the Effect button shows
"Fade", Whole slide and Build order stay open, and Shapes folds on Images.
"""

from __future__ import annotations


def test_a_compact_group_folds_by_design(out):
    # every fit starts with the choosers folded (ribbonFitPrepare), and the
    # climb never folds or opens one for width
    prep = out.split("  function ribbonFitPrepare(ctx){")[1] \
        .split("\n  }\n")[0]
    assert ("      if(!g.classList.contains('rbn-compact')) return;\n"
            "      var f=g.classList.contains('rbn-folded');\n"
            "      if(g.hidden){if(f) rbnUnfoldGroup(g);}\n"
            "      else if(!f) rbnFoldGroup(g);") in prep
    assert "    rbnShelfRestore();" in prep
    assert ("        if(g.classList.contains('rbn-compact')||st.F.indexOf(g)>=0)"
            " return false;") in out
    assert "      if(g.classList.contains('rbn-compact')) return;\n" \
        "      var want=st.F.indexOf(g)>=0" in out
    # Start, Text sequence and Each text step are sections of one Timing
    # button, Whole slide is a button, and Add animation is tiles in the row
    for grp in ("rbn-timing", "rbn-build", "rbn-motion", "rbn-trans",
                "rbn-flipfx", "rbn-shapes"):
        assert f'class="rbn-grp {grp} rbn-compact"' in out, grp
    assert 'class="rbn-grp rbn-anim" data-tab="animation"' in out
    # never the text groups
    for grp in ("rbn-fontgrp", "rbn-paragrp", "rbn-write"):
        assert f'class="rbn-grp {grp} rbn-compact"' not in out, grp


def test_the_door_reads_out_the_choice(out):
    # worked out (rbnReadoutCalc, which the fit also asks of a group it is
    # only thinking of folding), then written where it changed
    assert "  function rbnFoldReadout(g){" in out
    assert "    return rbnFoldReadoutWrite(g,rbnReadoutCalc(g));" in out
    # the row may be on the ribbon's shelf rather than inside the group, and
    # the readout still belongs to that group
    assert "  function rbnReadoutCalc(g){" in out
    assert "    var row=ribbonGroupRow(g);" in out
    assert "    return rbnFoldRow(g);" in out
    # every pressed control in the row, one per strip or cell, joined, for
    # example "On click · By sentence"
    assert "    var ons=row?$$('[aria-pressed=\"true\"]',row):[];" in out
    # two choices at most: a rest group's eight are not a readout
    assert "    var txt=parts.length>2?'':parts.join(', ');" in out
    assert "  function rbnReadoutBoot(){" in out
    assert "        attributeFilter:['aria-pressed']});" in out
    assert "  rbnReadoutBoot();" in out
    # the readout belongs to the tile, shared with New slide and Send it
    # away, and the button keeps its icon beside it; it uses the ribbon's
    # own type, not a monospace one
    assert ".fx-tile>.rbn-foldval{display:block;font:600 10px var(--sans);" \
        in out
    assert "  font:600 10px var(--sans);color:var(--cyan);margin-left:5px;" \
        in out
    assert ">.rbn-foldval{display:block;font:600 10px var(--mono)" not in out
    assert ".rbn-foldbtn.has-val>.bic{display:none;}" not in out
    # the tab row's reminder and the layouts gallery's count also use the
    # ribbon's sans
    assert ".rbn-tabs .et-hint{align-self:center;font-family:var(--sans);" \
        in out
    assert ".rbn-gcount{font-family:var(--sans);font-size:11px;" in out
    assert ".rbn-tabs .et-hint{align-self:center;font-family:var(--mono);" \
        not in out
    assert ".rbn-gcount{font-family:var(--mono)" not in out


def test_build_order_and_whole_slide_never_fold(out):
    # Whole slide is one button; Build order never folds and leads the tab
    assert 'class="rbn-grp rbn-build rbn-compact" data-tab="animation"' in out
    assert 'class="rbn-grp rbn-order rbn-nofold" data-tab="animation"' in out
    assert "\n    'rbn-nofold',\n" in out.split("  var RBN_NEVER_FOLD=[")[1] \
        .split("];")[0]
    assert '<span class="rbn-lab">Build order</span>' in out
    assert '<span class="rbn-lab">Whole slide</span>' in out
