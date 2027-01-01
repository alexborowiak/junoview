"""The consistency check is a count table in the Style system.

The Home tile is gone. The Style system's rail opens with "who wears what":
one row per style the deck uses (how many boxes wear it, how many of those
were changed by hand since, and one click that puts the style back on
them), then the boxes wearing nothing, banded by size, with the style the
check would give them. It is the same survey (standardise) read as a table
instead of a list of complaints. The full check is the screen's Check
consistency button, and its hidden button stays for the pane owner.

Driven live: a deck of two unstyled boxes showed "2 at about 14 pt, no
style yet -- Make them Heading 3"; the click left "2 Heading 3".
"""

from __future__ import annotations


def test_the_rail_opens_with_the_counts(out):
    """The per-style counts are folded into the style rows themselves, so
    the rail does not list every used style twice. The count is the row's;
    the compact "N boxes differ / Reset" sits under the row it is about
    (dgOddNote); dgCounts keeps the boxes with no style, by size, under the
    No style row."""
    assert "  function dgCounts(rail,ov,std,under){" in out
    assert "      dgCounts(rail,ov,std,true);" in out
    assert "    if(!loose) dgCounts(rail,ov,std,false);" in out
    fn = out.split("  function dgCounts(rail,ov,std,under){")[1].split(
        "\n  }")[0]
    assert "h.textContent='No style yet';" in fn
    assert "      b.textContent='Change to '+sug;" in fn
    assert "changed by hand" not in fn
    # one survey for the whole list
    assert out.count("standardise(true)") == 1
    note = out.split("  function dgOddNote(id,d,ov,r){")[1].split("\n  }")[0]
    assert "    var odd=dgOdd(id,r);" in note
    assert "        if(!stdMatchesStyle(p.a,d)) out.push(p);});" in out
    # "1 box differs", "2 boxes differ"
    assert ("    note.textContent=odd.length+' box'"
            "+(odd.length===1?' differs':'es differ');") in note
    assert "    b.textContent='Reset';" in note
    assert "      var oddRow=dgOddNote(id,d,ov,std);" in out


def test_the_tile_is_gone_and_the_door_stays(out):
    assert "<span>Fix mismatched text</span></button>" not in out
    assert '<span class="rbn-lab">Consistency</span>' not in out
    assert '<button class="dbtn rbn-sm" id="dsg-std" hidden' in out
    assert "      +' Check consistency</button>'" in out
