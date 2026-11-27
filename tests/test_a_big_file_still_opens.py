"""A .junoview file too big for the browser's draft store still opens.

A deck with a few pasted pictures is bigger than localStorage will take
(about 5 MB). importDeckText must still open the first deck in the file from
the object in hand; only the browser copy does not fit, and the toast says
so.

Also: the library dialog's "Open a file" goes through the real file-handle
path, a picker failure is said rather than swallowed, and the dialog opened
from an Open button no longer leads with New presentation / New poster / New
folder.
"""

from __future__ import annotations


def test_no_room_in_the_browser_is_not_cannot_open(out):
    assert "      var kept=draftSet(nm,JSON.stringify(np),true);" in out
    assert ("      if(!silent&&!loose){loose={name:nm,pres:np,kept:false};"
            "imported++;}") in out
    assert "    } else loadPresentationObj(first.pres);" in out
    assert "  function loadPresentationObj(np){" in out
    assert "    pres=np;source='draft';" in out
    # the toast says where it saves
    assert ("      toast('Opened \\u201c'+first.name+'\\u201d \\u2014 saves to "
            "its file'") in out


def test_the_deck_that_did_not_fit_is_the_one_that_opens(out):
    """Download a copy writes every deck, the current one last. The
    smaller ones fit the draft store and are in the library now; the
    big one is nowhere but in the object in hand, so it is the one that
    opens -- the old order dropped it and opened a small one."""
    assert "    var imported=0,dropped=0,first=null,loose=null;" in out
    assert "    if(loose) first=loose;" in out


def test_a_download_is_named_after_the_deck(out):
    assert ("    a.download=(pres.name||(APP.order.length===1"
            "?APP.order[0]:'project'))") in out
    # a file that fits still goes through the draft, as before
    assert ("    if(first.kept){\n"
            "      lsSet(PFX+'last',first.name,true);\n"
            "      loadPresentation(first.name);") in out


def test_the_library_s_open_a_file_uses_the_real_door(out):
    assert "      closePresentationHub();openDeckFile();" in out
    assert "closePresentationHub();var input=$('#deckfile');if(input) input.click();" \
        not in out
    # and a failure is said, not swallowed
    assert "        if(e&&e.name==='AbortError') return;" in out
    assert ("        toast('Could not open that file: '"
            "+((e&&e.message)||e),9000);") in out


def test_open_means_open(out):
    assert "  function openPresentationHub(opts){" in out
    assert "    var create=!!(opts&&opts.create===true);" in out
    # New logbook and New starboard appear with the other New buttons
    assert ("    ['#presentation-hub-new','#presentation-hub-poster',\n"
            "     '#presentation-hub-logbook','#presentation-hub-starboard',\n"
            "     '#presentation-hub-notes',\n"
            "     '#presentation-hub-folder'].forEach(function(id){\n"
            "      var b=$(id); if(b) b.hidden=!create;});") in out
    assert "      openPresentationHub({create:true});" in out


def test_the_readout_names_the_folder_an_autosave_went_into(out):
    assert "          ?(' in your '+deckDirName+' folder'):'');" in out
