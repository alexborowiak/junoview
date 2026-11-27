"""Variations in the Style system, with their colour visible.

Variations appear in the rail because it walks styleOrder(), which appends
every pres.types id, and every consumer of the selection treats it as an
opaque string. Two things needed handling to make them readable:

  * styleOrder appends, so a variation of Heading 1 would sit last, after
    Caption, with nothing saying what it varies;
  * the rail blanks each row's colour on purpose (a style whose ink is the
    page's would vanish against the chrome), so two variations differing
    only in colour would draw as identical rows.

Driven at 1440x900 on a deck with Navy and Coral variations of Heading
1: the rail reads Heading 1 / -- Navy / -- Coral with the right swatch
on each, every board draws exactly its own wearer, none is flagged as
"no longer matches the style", and standardise() reports no findings:
three Heading 1 boxes, two wearing variations, is not drift.
"""

from __future__ import annotations

from junoview import assets


def test_the_rail_groups_a_family(out):
    assert "    function styleRow(id,isVar){" in out
    assert "      if(listed[id]||parentOf(id)) return;" in out
    assert "      variantsOf(id).forEach(function(v){" in out
    css = assets.load("css/deck.css")
    assert ".dg-row.dg-rowvar{padding-left:22px;position:relative;}" in css


def test_the_colour_rides_on_a_chip_not_the_name(out):
    """The rail is uniform navigation; colour still gets a visible chip."""
    rail = out.split("  function dgRail(ov){", 1)[1].split(
        "\n  /* ---- the board:", 1)[0]
    assert "dgSpecimen(nm,id);" not in rail
    assert "nm.style.color" not in rail
    assert "        chip.className='dg-swatch';" in out
    assert "        chip.style.background=tokVal(d.color);" in out
    css = assets.load("css/deck.css")
    assert ".dg-swatch{flex:none;width:11px;height:11px;" in css
    assert "body.light .dg-swatch{border-color:#00000026;}" in css


def test_a_row_says_what_it_varies(out):
    assert ("        +(par?(', a variation of '+(styleDef(par)||{}).label)"
            ":'')") in out


def test_dgwearers_stays_an_exact_match(out):
    """An exact match, so a variation gets its own row and board. A change
    to Heading 1 must never repaint its colour variations in the parent's
    colour: each box follows the definition of the style it wears."""
    fn = out.split("  function dgWearers(id){")[1].split("\n  }")[0]
    assert "a.style===id" in fn
    assert "variantsOf" not in fn and "parentOf" not in fn
    restamp = out.split("  function dgRestamp(id,edit){")[1].split("\n  }")[0]
    # a type's looks are re-stamped with it, each with its own id and never
    # the parent's, which would wipe the look; this goes through styleHold,
    # which works from each box's own style
    assert "var held=styleHold([id]);" in restamp
    assert "applyStyleTo" not in restamp


def test_an_orphaned_variation_is_still_listed(out):
    """A variation whose parent has been deleted must not vanish from
    the one screen that could tell you it exists."""
    assert "      if(listed[id]) return;       /* a variation whose parent" in out
