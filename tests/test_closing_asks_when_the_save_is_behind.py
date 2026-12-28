"""Closing with changes that are not saved yet asks first.

The browser copy is written as you type, but a deck whose home is a file or
the project file has changes that are not there until the next Save or
autosave lands, and a full browser keeps nothing at all. Closing the tab or
reloading raises the browser's leave-site prompt in those cases. Closing the
deck's row in the rail asks, and OK saves first. A deck merely opened this
visit never asks (editsThisVisit).
"""

from __future__ import annotations


def test_only_work_done_here_can_be_unsaved(out):
    assert "  var editsThisVisit=false;" in out
    assert "    source='draft';editsThisVisit=true;" in out
    # the deck on screen's own reading; unsavedWhere adds every deck owed
    # elsewhere to it
    whole = out.split("  function unsavedWhere(){")[1].split("\n  }")[0]
    assert "    return deckUnsavedWhere();" in whole
    fn = out.split("  function deckUnsavedWhere(){")[1].split("\n  }")[0]
    assert "    if(!pres||!pres.slides||!editsThisVisit) return '';" in fn
    # (a deck with no file yet names the folder it is going into)
    assert ("    if(saveTarget==='file') return source==='draft'\n"
            "      ?(fileName||(deckDirName?('your '+deckDirName+' folder')"
            ":'a file')):'';") in fn
    assert "    return draftsFull()?'nowhere':'';" in fn


def test_the_tab_and_the_rail_both_ask(out):
    assert "  window.addEventListener('beforeunload',function(e){" in out
    assert ("    if(!unsavedWhere()&&!narrHolding()) return;\n"
            "    e.preventDefault();") in out
    fn = out.split("  function closeGuard(nm){")[1].split("\n  }")[0]
    # closing a deck asks about that deck; another deck owed is written
    # whether it closes or not
    assert "    var w=deckUnsavedWhere();" in fn
    # the editor's own question, with verbs on its buttons
    assert ("      askYes({title:'Save \\u201c'+nm+'\\u201d before closing?',\n"
            "        what:'There are changes not yet saved to '+w+'.'\n"
            # (and that nothing else holds it, when nothing does)
            "          +(fileHandles[pres.name]||savedByName(pres.name)?''\n"
            "            :' Closing without saving removes it from this "
            "browser.'),\n"
            "        ok:'Save and close',cancel:'Keep it open',\n"
            "        alt:'Close without saving'}") in fn
    # ...and a third button that closes and lets the changes go: the
    # draft, and anything still to be written from it (what is here after
    # it: test_work_stays_where_it_is_kept.py)
    assert ("      if(y==='alt') return closeDropChanges().then("
            "function(){return true;});") in fn
    drop = out.split("  function closeDropChanges(){")[1].split("\n  }")[0]
    for said in ("cancelDraftWrite();cancelAutosave();", "draftDel(nm);",
                 "delete editedDecks[nm];", "editsThisVisit=false;"):
        assert said in drop, said
    assert "      return saveNow().then(function(ok){" in fn
    # Both rail and top-tab close buttons use the shared guarded path.
    assert ("      var go=(isCur&&typeof closeGuard==='function')\n"
            "        ?closeGuard(nm):Promise.resolve(true);") in out
    assert "        if(isCur&&!deckEl.hidden) closeDeck();" in out
