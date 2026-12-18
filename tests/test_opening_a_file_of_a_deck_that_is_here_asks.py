"""Opening a file of a deck that is already here asks once.

Opening an older file of "talk" must not silently create "talk-2". One
question: Replace it puts the file's version in place of the copy in
this browser, Keep both opens it under a new name, and Cancel (or Esc)
opens nothing. A silent boot restore and a file holding several decks
never ask.

Driven live: accepting leaves one "clashdeck" holding the file's version;
Keep both opens it as "clashdeck-2" beside the original.
"""

from __future__ import annotations


def test_the_one_question(out):
    fn = out.split("  function importDeckText(txt,silent,choice){")[1] \
        .split("\n  }")[0]
    assert "      var clash=(savedByName(nm)||draftGet(nm));" in fn
    assert "      if(clash&&!silent&&list.length===1){" in fn
    # the question is asked before the import, in the editor's own dialog,
    # and comes back as `choice`; no answer keeps both
    ask = out.split("  function importDeckTextAsk(txt){")[1] \
        .split("\n  }")[0]
    assert ("            ok:'Replace it',alt:'Keep both',cancel:'Cancel',"
            "danger:true},") in ask
    # Cancel, Esc and the window's x open nothing
    assert "            if(y!==true&&y!=='alt'){res(0);return;}" in ask
    # a copy is not bound to the file the deck already here saves to
    assert out.count("if(deckImportCopy){importCopySay();return;}") == 2
    assert ("        if(choice==='replace'){\n"
            "          np.name=nm;\n"
            "          draftSet(nm,JSON.stringify(np),true);") in fn
    # the keep-both path is the old one, unchanged
    assert ("      while(savedByName(nm)||draftGet(nm)){\n"
            "        k++;nm=base+'-'+k;\n"
            "      }") in fn
