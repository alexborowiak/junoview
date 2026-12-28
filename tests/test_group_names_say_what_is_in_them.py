"""Ribbon group names say what is in them.

- "Presentation type" held the deck's text styles, A- / A+, Re-apply,
  Style sets and Citations, and read as "what kind of presentation". It
  is Presentation text.
- "Page furniture" held Header, Footer, Watermark and Page numbers, a
  printer's term; PowerPoint calls the same group Header & footer. Every
  ribbon layout that names the group says the same.

Kept deliberately: Build order (over "Advance sequence") and the
Entrance control's "From start".

A folded Animation group whose every control is disabled says why rather
than "no selection": "no entrance" on Start, "not for this" elsewhere,
with the tooltip carrying the sentence. With a figure selected, Start
reads "no entrance" and Each text step "not for this".
"""

from __future__ import annotations


def test_the_two_names(out):
    assert '<span class="rbn-lab">Presentation text</span>' in out
    assert '<span class="rbn-lab">Header &amp; footer</span>' in out
    assert "Presentation type</span>" not in out
    assert "Page furniture</span>" not in out
    assert "label:'Page furniture'" not in out
    assert out.count("label:'Header & footer'") == 4


def test_a_dead_door_says_why(out):
    # worked out in rbnReadoutCalc, written in rbnFoldReadoutWrite; the
    # fit asks the first of a group it may build
    fn = (out.split("  function rbnReadoutCalc(g){")[1].split("\n  }\n")[0]
          + out.split("  function rbnFoldReadoutWrite(g,c){")[1]
          .split("\n  }\n")[0])
    assert "var picked=(typeof selAnnot!=='undefined'&&selAnnot!==null);" \
        in fn
    assert ":(g.classList.contains('rbn-start')" in fn
    assert "||g.classList.contains('rbn-timing'))?'no entrance'" in fn
    assert ":'not for this';" in fn
    assert "'Give the object an entrance effect first'" in fn
