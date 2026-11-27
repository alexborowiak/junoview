"""A rename or a delete honours the project's revision.

`saveProject` is the one helper a rename and a delete both write through, and
it must send the project's `rev` and report errors. The server refuses a
write (409 from /api/save) that has not seen another window's changes, but it
reads a missing `rev` as "do not check", as an old page still open in a tab
sends. Without `rev`, a rename or delete would erase a deck that a second
window created while this one writes.
"""

from __future__ import annotations


def test_the_helper_sends_the_revision_and_says_what_it_is_for(out):
    """`change` describes the write's intent, so a conflict can re-apply
    the same intent to the list the other window wrote instead of
    losing it or flattening them."""
    assert "  function saveProject(change){" in out
    assert "    if(APP.mode!=='app') return Promise.resolve(false);" in out
    # the copies ride on shallow copies, so projectPres stays lean; the
    # revision goes with them
    assert ("    var whole=embedAssets(projectPres.map(shallowDeck),"
            "{project:1});") in out
    assert "      {presentations:whole,rev:projectRev})" in out
    assert "        if(j&&typeof j.rev==='number') projectRev=j.rev;" in out
    # the two intents, one per writer
    assert "  function projectApply(list,change){" in out
    assert ("      return list.filter(function(p){"
            "return !p||p.name!==change.drop;});") in out
    assert "        if(p&&p.name===change.from) p.name=change.to;" in out
    assert "    saveProject({drop:nm});" in out
    assert out.count("    saveProject({from:old,to:nm});") == 2


def test_the_conflict_retry_writes_their_list_not_ours(out):
    """Their list is the embedded form and projectPres is not, so the retry
    must post their list with this window's change re-applied. Posting
    projectPres again would strip every embedded figure."""
    assert "        if(!(e&&e.status===409&&e.data&&Array.isArray(" in out
    assert "        projectRev=e.data.rev;" in out
    assert "        var merged=projectApply(e.data.presentations,change);" in out
    assert "        return APP.api('/api/save',{presentations:merged," in out


def test_the_window_learns_the_decks_it_had_never_heard_of(out):
    """Resolving the conflict once is not enough. The retry wrote the
    other window's deck back, but projectPres still did not contain it
    -- so the next full-list write from this tab, with the revision now
    caught up and nothing left to refuse it, erased it for good. They
    come in through normPres, the boot list's own door, so nothing
    carries `emb` into projectPres.
    """
    assert "  function adoptUnknownPresentations(theirs){" in out
    assert ("    projectPres.forEach(function(p){"
            "if(p&&p.name) known[p.name]=1;});") in out
    assert "      if(!p||!p.name||known[p.name]) return;" in out
    assert ("      known[p.name]=1;projectPres.push(normPres(deep(p)));n++;"
            ) in out
    assert "        adoptUnknownPresentations(merged);" in out
