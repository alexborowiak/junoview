"""A deck whose home is a file is never told the browser is full.

The draft copy in localStorage is written on every edit whatever the save
target, so its quota toast must not claim an edit was lost for a deck that
lives in a file. An autosave to a file that stands down (no file chosen yet,
or no write permission since the reload) must say so on the readout rather
than leaving it at "unsaved, saving".
"""

from __future__ import annotations


def test_the_draft_copy_is_quiet_when_the_deck_lives_elsewhere(out):
    assert "  function lsSet(k,v,quiet){" in out
    assert "        if(!quiet&&typeof toast==='function')" in out
    # only when its home holds a copy: for a deck waiting for its home the
    # draft is its only copy, and a refused write loses that edit
    assert ("    var spare=(typeof saveTarget!=='undefined'"
            "&&saveTarget!=='browser'\n"
            "      &&/^(file|project|notebook)$/.test(\n"
            "        deckWhere(pres.name||'untitled').kind));") in out
    assert ("nm=pres.name||'untitled',json=JSON.stringify(pres);\n"
            "    draftSet(nm,json,spare);") in out
    # the browser-full readout is only for a deck whose one copy is the
    # browser's: kept here, or waiting for its home
    assert ("    if(draftsFull()&&(saveTarget==='browser'\n"
            "       ||(pres&&deckWhere(pres.name).kind==='waiting'))){") in out


def test_a_file_autosave_that_stands_down_says_why(out):
    assert "  var fileWaits='';" in out
    assert "      fileWaits='pick';status();" in out
    # only for the deck still on screen when the answer came
    assert ("            if(here()){fileWaits='perm';status();}") in out
    assert "            fileWaits='';" in out
    assert "        ?'unsaved. Click Save to choose the file'" in out
    # a deck with no file yet is going into the folder, by name
    assert ("        :'unsaved. Click Save to keep writing "
            "'+(fileName||fileInto());") in out
    assert "      ?('into your '+deckDirName+' folder'):'the file';" in out
    # ...and a folder that will not take it is that wait, not "saving…"
    save = out.split("  function saveToFile(silent){")[1].split("\n  }\n")[0]
    assert ("          if(!fileHandle&&deckDir&&savedSig.deck===pres){"
            in save)
    assert "            fileWaits='perm';status();" in save
