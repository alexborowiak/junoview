"""An image's Object tab says where it came from first.

Arrange, History and Size & place carry flex order 0, so the Source group
carries order -1 to lead. A pasted picture, which has no path, says so in
the same place instead of losing the row.
"""

from __future__ import annotations


def test_source_leads_on_object(out):
    # Info and Reuse lead the Object tab; Source follows Arrange, and never
    # folds
    assert "['fmt-srcwrap','5']" in out
    assert '<span class="rbn-grp rbn-sources" data-tab="object"' in out


def test_a_pasted_picture_still_gets_the_row(out):
    assert ("        if(!from) from='pasted or dropped \\u2014 no file "
            "behind it';") in out
    assert "      pth.hidden=!from;" in out
    # the readout alone keeps its group on the ribbon. The selector is in
    # SEL, because a shelved group's controls have to be counted where they
    # are sitting as well.
    assert "    var SEL='button,input,select,.sh-drop,.fmt-path';" in out
    assert "      var vis=false,kids=[].slice.call(g.querySelectorAll(SEL));" in out
