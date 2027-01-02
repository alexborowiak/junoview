"""The style check says which box disagrees, not just that one does.

The cards say what the two values are ("Most are 22 pt; 1 is 23 pt"), and
the box is marked too. The chip loop reads
``(f.g ? f.g.odd : (f.odd || f.list))``: a `named` or `geom` finding
carries ``f.odd`` and lists only the offenders, but a band finding has no
``f.odd``, so it must not fall through to ``f.list`` and draw every box in
the band as identical grey pills titled "Go to it".

Nothing here is recomputed. ``f.inner`` already carries the per-property
verdict the head and the why are written from.

Driven on a three-slide fixture with headings at 22/22/23 pt: the odd chip
leads, is marked, and reads "23 pt, where most are 22 pt"; clicking it
lands on slide 3 and rings that box in 2px amber, which clears itself after
a beat.
"""

from __future__ import annotations

from junoview import assets


def test_the_band_card_marks_the_boxes_that_differ(out):
    """Built from f.inner, which the card already has."""
    assert "    var oddSet={},oddWhy={};" in out
    assert "    (f.inner||[]).forEach(function(r){" in out
    assert "        oddSet[k]=1;" in out
    # the offenders lead: the card is an offer to fix them
    assert "    if(anyOdd) chips.sort(function(p,q){" in out
    assert "      c.className='std-chip '+(bad?'std-odd':'std-ok');" in out


def test_a_chip_says_what_is_different_about_that_box(out):
    """A chip is not a bare count and a trip to go and look: it says what is
    different about that box."""
    assert "        var line=stdShow(r.prop,r.prop.get(p.a))+', where most are '" in out
    assert "          +stdShow(r.prop,r.mode);" in out


def test_the_conforming_boxes_are_muted_not_hidden(out):
    """The fix moves the whole band, so you still have to see what it
    will touch."""
    assert ".std-chip.std-ok{opacity:.5;}" in out
    assert ".std-chip.std-odd::before{content:\"! \";font-weight:700;}" in out


def test_the_marks_do_not_use_the_preflight_red(out):
    """deck.css records the rule in as many words -- "never the red
    preflight uses, because nothing this finds is broken". The odd one
    is told apart by weight and a badge, in the amber this screen
    already uses for "look at this"."""
    i = out.index("/* ---------- standardise text ----------")
    block = out[i:out.index("/* ---------- toolbar down the right-hand edge", i)]
    assert "var(--danger" not in block, block
    assert "#f0a848" in block


def test_the_slide_mark_is_applied_after_the_second_render(out):
    """go() renders and selectAnnot renders again, and a class added
    between the two is thrown away by the second -- the "one change
    renders twice" trap. Driven: the mark landed on zero boxes until it
    was deferred."""
    assert "          if(bad) setTimeout(function(){" in out
    assert ("            var l2=stage.querySelector('.annot-layer');"
            " if(!l2) return;") in out
    # by data-idx, never by child index: renderAnnots puts two <svg>
    # layers in first, so the layer's children do not index the annots
    assert ("            var el=l2.querySelector('.an-item[data-idx=\"'"
            "+p.ai+'\"]');") in out
    assert "l2.children[p.ai]" not in out
    # a note to the author, never ink on the page
    assert ".deck.editing .an-item.an-mismatch{" in out
    assert "@media print{.an-item.an-mismatch{outline:none!important;" in out


def test_the_table_says_what_drifted_and_resets_it(out):
    """A box that no longer keeps to its style says how, in its own row and
    in words, with the way back beside it. The verdict is the same
    stdMatchesStyle the check uses. (A look's box is judged against its own
    look, or every look would read as drift from the type it varies.)"""
    assert "  function dgOddRow(r){" in out
    assert "      &&!slideReadOnly(pres.slides[r.si])&&styleDef(r.a.style);" in out
    assert "    return !!d&&!stdMatchesStyle(r.a,d);" in out
    assert "    var d=styleDef(r.a.style),says=stdSays(r.a,d);" in out
    assert "      if(odd.length) cell(dgOddCell(r),'dgt-oddc');" in out
    assert "    if(odd.length) heads.splice(3,0,'Differs from style');" in out


def test_a_card_says_what_is_different_about_its_boxes():
    """"Changed by hand" is no help with what was changed: the commonest
    difference is said first, and of how many boxes it is true."""
    from helpers_js import lift_fn, run_json
    got = run_json(lift_fn(assets.deck_js(), "stdTally") + """
console.log(JSON.stringify([
  stdTally(['not bold','not bold']),
  stdTally(['15 pt instead of 24','not bold','not bold']),
  stdTally(['a','b','c','d','d','e'])]));""")
    assert got == ["not bold",
                   "not bold (2 boxes); 15 pt instead of 24",
                   "d (2 boxes); a; b; and 2 more"]
