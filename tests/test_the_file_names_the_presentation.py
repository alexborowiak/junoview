"""Saving to a file renames the presentation after the file.

Save as "my talk.junoview.html" and the deck is called that in the rail,
the bar and the project file. The stem of the file picked becomes the
presentation's name, by the one rename everything else uses.
"""

from __future__ import annotations


def test_the_picked_files_stem_becomes_the_name(out):
    assert "  function fileStem(name){" in out
    assert "    return String(name||'').replace(/\\.junoview\\.html$/i,'')" in out
    assert "      .replace(/\\.(html|junoview|json)$/i,'').trim();" in out
    assert "  function followFileName(){" in out
    assert ("    if(!stem||stem===pres.name) return false;\n"
            "    return renamePresentation(stem);") in out
    # called from the picker, before the handle is handed back
    assert ("      bindFile(pres.name,h);\n"
            "      followFileName();\n      return h;") in out


def test_the_file_written_carries_the_new_name(out):
    """saveToFile renders the file's text before the pick; a rename during
    the pick would otherwise write the old name into the new file."""
    # this deck is renamed, not another deck opened meanwhile
    assert ("        if(savedSig.deck===pres&&pres.name!==savedName){\n"
            "          savedName=pres.name||'untitled';savedSig=deckGenSig();\n"
            "          fileText=junoviewFileHtml(undefined,undefined,\n"
            "            {member:(typeof folderMemberOf==='function')\n"
            "              ?folderMemberOf(pres.name,h):''});\n"
            "        }") in out   # a project folder's own file
