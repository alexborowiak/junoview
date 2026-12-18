"""The remembered file's deck is announced, and the readout clears.

A deck that lived only in its file comes back after a reload as a default
deck plus a small "click to reopen" pill beside Save, which is said in a
toast instead. Once a file is opened or picked by hand, the pill's wait is
over and it stops saying "click to reopen".
"""

from __future__ import annotations


def test_boot_says_where_the_deck_is(out):
    fn = out.split("  function rememberedFileBoot(h,forName){")[1].split("\n  }")[0]
    assert ("          fileWaits='reopen';status();") in fn
    # (a binder's file by its own name, not "<binder> - <name>")
    assert ("toast('\\u201c'+deckShownName(forName)+'\\u201d is in its "
            "file '\n            +'\\u2014 open it again '\n"
            "            +'beside Save',12000);") in fn


def test_binding_a_file_settles_the_wait(out):
    fn = out.split("  function bindFile(name,h){")[1].split("\n  }")[0]
    assert "    if(fileWaits==='reopen') fileWaits='';" in fn
    assert "    if(fileReopen&&(!name||fileReopen.name===name)) fileReopen=null;" in fn
