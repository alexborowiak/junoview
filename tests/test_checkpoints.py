"""A checkpoint taken on purpose, and kept.

Every other snapshot is a side effect of opening, saving or restoring. A
checkpoint has a name the author chose and is exempt from the keep-the-newest
rule that drops older versions in arrival order.
"""

from __future__ import annotations

from junoview import assets


def test_a_snapshot_can_be_marked(out):
    assert "  function snapTake(why,captured,ready,mark){" in out
    assert "  function snapWrite(cap,ix,why,mark,pk){" in out   # pk
    assert "    if(mark) ent.mk=1;" in out
    # a checkpoint is taken even when nothing changed
    # (a match is remembered, so an unchanged deck reopens without a
    # snapshot)
    # otherwise the capture is compared with the last version piece by
    # piece (vsIs), and a mark always writes
    assert ("            if(!last||mark||last.len!==cap.txt.length"
            "||last.n!==cap.n)") in out
    assert "                if(same){histKept(cap);return false;}" in out
    assert ("              return snapWrite(cap,ix,why,mark,pk)"
            ".then(function(r){") in out


def test_a_checkpoint_is_never_the_one_thrown_away(out):
    """Only unmarked snapshots are eviction candidates, oldest first."""
    # (the newest of a branch and the point where two branches part are
    # kept too)
    assert ("    var over=next.length-HIST_KEEP,drop=[],"
            "keep=over>0?histKeepers(next):{};\n"
            "    for(var di=0;di<next.length&&over>0;di++){\n"
            "      if(next[di].mk||keep[next[di].id]) continue;\n"
            "      drop.push(next[di]);over--;\n"
            "    }") in out
    # the tree still stays connected when something is dropped
    assert "        if(e2.p===d.id){" in out
    assert "          if(d.p) e2.p=d.p; else delete e2.p;" in out


def test_there_are_two_doors_and_both_lead_to_the_same_gesture(out):
    """One in the File menu beside the history it lands in, one inside
    the history screen itself."""
    html = assets.deck_html()
    # the File menu's row is on Home, beside History: taking a checkpoint
    # and looking at them are one feature
    assert 'id="hm-check"' in html and 'id="mi-check"' not in html
    # a tile beside History's tile, in one strip, so the pair share a height
    assert ("><i data-ic=\"pin\"></i><span>Checkpoint</span></button>"
            in html)
    assert 'aria-label="Saved versions"' in html
    assert "  function versionDoorsBoot(){" in out
    assert "      e.stopPropagation();histCheckpoint(null);});" in out
    assert "id=\"dh-check\">'+bic('flag')" in out
    assert "      .addEventListener('click',function(){histCheckpoint(ov);});" in out
    assert "  function histCheckpoint(ov){" in out
    # the name given becomes the version's name, not part of the reason:
    # a checkpoint is the one version the author meant to find
    assert ("    snapTake('checkpoint',undefi"
            "ned,undefined,1).then(function(){") in out
    assert "      return histSetName(histHead,nm);" in out


def test_going_back_and_branching_are_the_buttons_that_were_already_there(out):
    """A checkpoint is an ordinary snapshot with a name and a mark, so
    it needs no restore path of its own."""
    # shortened label; the gesture is the same
    assert "Branch from here" in out
    assert "          histRestoreDeck(then,ent.id,nm);" in out
    # the branch's first dot is where a redo of this lands the head
    assert "          snapTake('branched: '+nm).then(histMarkHeadNow);" in out
    # and the rail shows which ones you chose
    assert "        +(e.mk?' checkpoint':'')" in out
    # marked by a filled dot and its words, not a bar down its left
    assert ".dh-snap.checkpoint .dh-why{color:var(--cyan);}" in out
    assert ".dh-snap.checkpoint{border-left" not in out
