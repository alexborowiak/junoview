# ruff: noqa: F811
"""The links of a presentation work in its PDF file, in a browser.

Each page of the PDF file is a picture, and a linked object or linked words
have an area over them that opens the address or goes to the slide's page.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import re

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _rect(x, link):
    return {"k": "rect", "x": x, "y": 10, "w": 20, "h": 20, "link": link}


def test_objects_and_words_are_links_in_the_pdf_file(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            _rect(10, {"to": "url", "href": "https://example.org/a(1)"}),
            _rect(40, {"to": "slide", "sid": "s2"}),
            _rect(70, {"to": "slide", "sid": "gone"}),
            {"k": "text", "x": 10, "y": 50, "w": 50, "text": "Go on",
             "html": '<a data-sid="s1">Go on</a>'},
            {"k": "image", "x": 75, "y": 50, "w": 15, "h": 27,
             "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": []},
        {"layout": "blank", "sid": "s2", "annots": []}])
    pdf = base64.b64decode(pg.evaluate("""async ()=>{
      const r=await window.SemDeckPdfFile({});
      const b=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<b.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));
      return btoa(s);}"""))
    pages = [m.group(0).decode("latin-1") for m in re.finditer(
        rb"/Type /Page /Parent.*?endobj", pdf, re.S)]
    assert len(pages) == 3
    assert "/Annots" not in pages[1] + pages[2]
    links = re.findall(r"/Rect \[([^\]]+)\] /Border \[0 0 0\] (.*?) >>\]?\n?",
                       pages[0])
    at = {to: [float(v) for v in box.split()] for box, to in links}
    assert len(at) == len(links) == 3, links
    # a page is 960 by 540 points, measured from its foot, and the area is
    # inside the object's outline
    out = [k for k in at if "/URI" in k]
    assert out == [r"/A << /S /URI /URI (https://example.org/a\(1\))"]
    assert at[out[0]] == pytest.approx([96, 378, 288, 486], abs=3)
    # the third page's object is 10, the second's 7
    assert at["/Dest [10 0 R /XYZ 0 540 null]"] == pytest.approx(
        [384, 378, 576, 486], abs=3)
    words = at["/Dest [7 0 R /XYZ 0 540 null]"]
    assert words[0] == pytest.approx(96, abs=12) and words[2] < 250
    assert 200 < words[1] < words[3] < 275
