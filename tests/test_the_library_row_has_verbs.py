"""Duplicate, rename and delete on a library row.

The library dialog lists everything you own, so its rows carry these verbs
as well as opening the presentation. The open-items bar has the same verbs.
"""

from __future__ import annotations


def test_a_library_row_carries_four_verbs(out):
    """The pin was the only one. Duplicate, rename and delete join it,
    built the same way -- spans with role="button", because the row
    itself is a button and a button inside a button is not a thing."""
    assert "  function hubRowAct(row,icon,label,run){" in out
    assert "    s.className='presentation-hub-act';" in out
    assert "    s.setAttribute('role','button');s.tabIndex=0;" in out
    assert "    function go(e){e.stopPropagation();e.preventDefault();run();}" in out
    # the smart quotes after these are written as \u escapes in the
    # source, so match only as far as the ASCII goes
    for verb in ("hubRowAct(b,'copy','Duplicate ",
                 "hubRowAct(b,'text','Rename ",
                 "hubRowAct(b,'minus','Delete "):
        assert verb in out, verb
    # the row's own click must still be the only thing that opens it
    assert "      var made=duplicatePresentation(p.name);" in out
    assert "      askDeleteDeck(p.name,function(){" in out
    # ...and both lists repaint, because the bar and the library show
    # the same presentations under different headings
    assert ("      if(typeof renderDeckPresentationDrawer==='function')\n"
            "        renderDeckPresentationDrawer();") in out


def test_the_verbs_wait_until_you_point_at_the_row(out):
    """The library is a list you read before it is a list you act on,
    so three more icons must not be shouting on every row at once."""
    assert ".presentation-hub-act{flex:none;width:20px;height:20px;" in out
    assert "  color:var(--chrome-ink-2);opacity:0;cursor:pointer;" in out
    assert (".presentation-hub-row:hover .presentation-hub-act,\n"
            ".presentation-hub-act:focus{opacity:.8;}") in out


def test_renaming_one_you_are_not_in(out):
    """The library lists every saved presentation, not just the one on
    screen, so its rename cannot be renamePresentation -- that one moves
    `pres`. The deck on screen still goes through it (only it carries
    the unflushed edits, the dirty mark and the title bar); everything
    else makes the same moves without them."""
    assert "  function renamePresByName(old,nm,quiet){" in out
    assert "    if(pres&&pres.name===old) return renamePresentation(nm,quiet);" in out
    # the same collision guard as the live rename
    assert ("    var taken=allSaved().map(function(p){return p.name;})\n"
            "      .concat(draftNames());") in out
    # the draft moves under the new key before the old one is dropped
    assert "      if(!draftSet(nm,raw,true)){" in out
    assert "      draftDel(old);" in out
    # and everything that is matched by name follows
    assert "    projectPres.forEach(function(p){if(p.name===old) p.name=nm;});" in out
    assert "    nbPres.forEach(function(p){if(p.name===old) p.name=nm;});" in out
    assert "    histRename(old,nm);" in out
    assert "      renameRememberedPresentation(old,nm);" in out
    assert "      renameOpenPresentation(old,nm);" in out
    assert "    fileRename(old,nm);" in out
    assert "  window.SemDeckRename=renamePresByName;" in out
