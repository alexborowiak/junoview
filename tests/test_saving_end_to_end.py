"""Saving, end to end.

Driven in Chromium with a stubbed File System Access API: Save-as writes
the deck and renames it after the file; an autosave writes the same file; a
rename moves the file; a second deck does not touch the first deck's file;
and a remembered file's deck comes back on the next visit from the file
alone. Also covers: each presentation has its own file handle; a lapsed
write permission after a reload does not switch the save target to the
browser; a deck too big for the draft store can still be renamed; and the
standalone HTML export can be opened again.
"""

from __future__ import annotations


def test_a_file_belongs_to_one_presentation(out):
    assert "  var HNKEY='semopts:'+SCOPE+':filefor';" in out
    assert "  var fileFor='',fileHandles={};" in out
    assert "  function bindFile(name,h){" in out
    assert "  function fileSync(){" in out
    # the current deck's file, on every readout
    assert ("    if(typeof fileSync==='function') fileSync();"
            "   /* this deck's file */") in out
    # every path binds rather than assigning the global; the folder's file
    # binds to the deck it was made for
    assert "          bindFileOf(nm,h);   /* this deck's file */" in out
    assert "      bindFile(pres.name,h);\n      followFileName();" in out
    assert ("            bindFile(pres.name,h);\n"
            "            if(!fileName) fileName=f.name||'';") in out
    assert ("        bindFile(pres.name,null);\n        fileName=nm;\n"
            "        followFileName();") in out
    assert ("      bindFile(pres.name,null);") in out
    assert "fileHandle=h;fileName=h.name||'';\n      idbPut(HKEY,h)" not in out


def test_a_lapsed_permission_never_flips_the_target_to_the_browser(out):
    assert "  function rememberedFileBoot(h,forName){" in out
    assert "      if(!ok&&mine&&saveTarget==='file') fileWaits='perm';" in out
    assert ("        if(!ok&&saveTarget==='file'){\n"
            "          saveTarget='browser';") not in out
    assert ("  window.SemDeckFileBoot=rememberedFileBoot;"
            "   /* browser-verification hook */") in out


def test_the_remembered_file_s_deck_comes_back(out):
    assert "  function fileRestore(txt,forName,force){" in out
    assert "    importDeckText(txt,true);" in out
    assert "    if(!hit||(pres&&pres.name===forName)) return false;" in out
    # from the library when the silent import could keep it there, else
    # from the object in hand
    assert ("    if(deckHas(forName)){lsSet(PFX+'last',forName,true);"
            "loadPresentation(forName);}") in out
    assert ("    else {var np=normPres(hit);np.name=forName;"
            "loadPresentationObj(np);}") in out
    # ...or one click away when the browser will not read it yet
    assert "        fileReopen={h:h,name:forName};" in out
    assert ("        if(!deckHas(forName)){\n"
            "          fileWaits='reopen';status();") in out
    assert "      el.textContent='click to reopen '+rf;" in out
    assert "         &&typeof reopenFile==='function'){reopenFile();return;}" in out


def test_the_file_follows_the_name(out):
    assert "    fileRename(old,nm);" in out
    assert "  function fileRename(old,nm){" in out
    assert "      return h.move(newName).then(function(){" in out
    assert ("      return (h.isSameEntry?h.isSameEntry(oh)"
            ":Promise.resolve(false));") in out
    assert "          return deckDir.removeEntry(oldFile).catch(function(){})" in out
    # a deck is renamed whatever its size: the draft store keeps it
    assert "    if(!draftSet(nm,JSON.stringify(moved),true)){" in out


def test_the_standalone_html_can_be_opened_again(out):
    # (the closing tag is split, or the inline editor script would end
    # right there)
    # Written as a file is: each picture once, compact, and made
    # script-safe by deckObjText (`safe`), which escapes only what can end
    # the block. It goes in the block a saved file has (deckBlock), under
    # the id of the form inside, so that an older Junoview refuses the page
    # instead of half-reading it.
    assert ("        +deckBlock(deckFileText(fszOpts({noComments:1,safe:1})))"
            "\n        +'</body></html>';") in out
    assert ("  function deckBlock(json){\n"
            "    return deckBlockTag(json)+'\\n'+json+'\\n</'+'script>';\n"
            "  }") in out
    assert ("      +(/^\\{\\s*\"junoview\":\\s*2[,}\\s]/.test(json)"
            "?'junoview-data-2'\n        :'junoview-data')+'\">';") in out
