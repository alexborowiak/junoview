"""Every picture pasted onto a selected flip book is a page of it.

A picture copied on the canvas (Ctrl+C) travels in the deck's own buffer
rather than the system clipboard. Pasting it onto a book must add a page,
not drop a loose copy, which would take the selection so that every later
paste did the same.

Driven: a picture on the slide copied with Ctrl+C, the book clicked, and
Ctrl+V twice leaves the book on page 2 of 2, still selected, with no loose
copies.
"""

from __future__ import annotations


def test_copied_pictures_become_pages(out):
    pb = out.split("  function pasteBuf(how,at,linked){")[1].split("\n  }\n")[0]
    assert "var fbi=(!how&&typeof flipSelIdx==='function')?flipSelIdx():null;" \
        in pb
    # only when everything copied is a picture; the original travels
    assert "clipBuf.every(function(c){return c&&c.k==='image'&&c.src;})" in pb
    assert "if(c.okey) fr.okey=c.okey;" in pb
    # it turns to the last page and does not fall through to a plain paste
    assert "fbk.at=fbk.frames.length-1;" in pb
    assert pb.index("return clipBuf.length;") < pb.index("var first=s.annots.length;")


def test_the_system_clipboard_door_is_unchanged(out):
    assert "    if(pasteIntoFlip(pic)) return true;" in out
