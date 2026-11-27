"""Opening a file of a deck that is already here asks once.

Opening an older file of "talk" must not silently create "talk-2". One
confirm: OK replaces the copy in this browser with the file's version,
Cancel keeps both under a new name. A silent boot restore and a file
holding several decks never ask.

Driven live: accepting leaves one "clashdeck" holding the file's version;
declining opens it as "clashdeck-2" beside the original.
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
    assert ("            ok:'Replace it',cancel:'Keep both',danger:true}"
            ) in ask
    assert ("        if(choice==='replace'){\n"
            "          np.name=nm;\n"
            "          draftSet(nm,JSON.stringify(np),true);") in fn
    # the keep-both path is the old one, unchanged
    assert ("      while(savedByName(nm)||draftGet(nm)){\n"
            "        k++;nm=base+'-'+k;\n"
            "      }") in fn
