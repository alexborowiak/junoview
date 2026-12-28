"""A renamed presentation stops writing the file with the old name.

Where the browser cannot move a picked file (Chrome cannot), the binding is
dropped on a rename. The old file keeps what it had under its old name, the
readout says "unsaved -- click Save to choose the file", and the next Save
asks where to write the new name. Junoview's own folder still renames the
file outright, and a browser that can move a file still does.

Driven with a fake file system that refuses moves: after Save to
talkA.junoview.html and a rename to talkRenamed, the readout asks for the
file and the next Save picks talkRenamed.junoview.html.
"""

from __future__ import annotations


def test_the_old_file_is_let_go(out):
    fn = out.split("  function fileRename(old,nm){")[1].split("\n  }")[0]
    assert "    function say(){\n      fileHandles[nm]=null;" in fn
    # the on-screen deck's file state changes only when it is the deck
    # renamed (`mine()`), because the library renames others too
    assert "      if(mine()){fileHandle=null;fileName='';}" in fn
    assert "      if(mine()&&saveTarget==='file') fileWaits='pick';" in fn
    assert ("      toast('Renamed. The next Save asks where to keep the "
            "file',9000);") in fn
    assert "Still writing " not in out
