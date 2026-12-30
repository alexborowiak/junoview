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
    assert "    var list=projectPres.map(shallowDeck);" in out
    assert "    var whole=embedAssets(" in out
    assert "      {presentations:list,rev:projectRev})" in out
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
    assert ("          return projectApply(list,change);},"
            "e.data.presentations);") in out
    assert "        return APP.api('/api/save',{presentations:merged," in out


def test_the_window_writes_what_the_other_wrote_from_then_on(out):
    """Resolving the conflict once is not enough. The revision has caught
    up, so nothing refuses this tab's next full-list write: it has to hold
    the other window's list, new decks and changed ones, or it puts its
    own older copies over them. They come in through normPres, the boot
    list's own door, so nothing carries `emb` into projectPres.
    """
    assert out.count("        projMeet(e.data,merged,") == 2
    assert "    projectPres=projAsKnown(list).filter(function(p){" in out
    # (a figure updated here since the file was written is no other copy)
    assert "      return normPres(deep(p),null,{older:1});});" in out
