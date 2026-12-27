# ruff: noqa: F811
"""A phone's photo leaves the way up it is shown, in a browser.

Its bytes hold it on its side, with a note a browser follows and Office
does not, so PowerPoint and Word are given it drawn upright, in the frame
it has here. The photo in the file stays as it was.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from junoview.notebook.pptx_read import _photo_note, _pic_size
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_exports_have_the_words_being_typed_in_a_browser import (  # noqa: F401
    _sent,
    pg,
)
from word_file import photo


def _uri(data):
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()


@pytest.mark.parametrize("name,door,part,pic", [
    ("talk", "mi-pptx", "ppt/slides/slide1.xml", "<p:pic>"),
    ("lb", "mi-docx", "word/document.xml", "<pic:pic")])
def test_a_phones_photo_is_upright_in_office(pg, name, door, part, pic):
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(700)
    # on its side as it is kept, 16 by 32 as it is shown; and one with no note
    pg.evaluate("""srcs=>{srcs.forEach((src,i)=>SemApp.deckPres().slides[0]
      .annots.push({k:'image',oid:'ph'+i,x:20+30*i,y:40,w:10,h:15,src:src,
      wrap:'front'}));}""", [_uri(photo(6)), _uri(photo())])
    pg.evaluate("d=>document.getElementById(d).click()", door)
    z = _sent(pg, 1)
    media = sorted((z.read(f) for f in z.namelist() if "/media/" in f), key=len)
    assert photo() in media and len(media) == 2
    up = next(m for m in media if m != photo())
    assert _photo_note(up)[2] == 1 and _pic_size(_uri(up), 0) == (16, 32)
    pics = z.read(part).decode().split(pic)[1:]
    assert len(pics) == 2 and not any(" rot=" in p for p in pics)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.find("
                       "a=>a.oid==='ph0').src") == _uri(photo(6))
