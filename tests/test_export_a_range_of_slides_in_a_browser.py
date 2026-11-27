# ruff: noqa: F811
"""A range of slides as a .pptx, and the PDF dialog's Slides row, in a
browser.

File > Some slides as .pptx asks which slides (this one by default). The
PDF / print dialog has a Slides row (all, or a range such as 2-6, 9). The
whole-deck .pptx stays one click.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import zipfile

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 5, "y": 5, "w": 40, "text": "One"}]}] + [
    {"layout": "blank", "sid": f"s{i}", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 40, "text": w}]}
    for i, w in enumerate(["Two", "Three", "Four"], start=1)]


def some_pptx(pg, raw):
    pg.context.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate(r"""async (raw)=>{
      const pr=window.SemDeckPptxSome(raw);
      for(let k=0;k<20;k++){
        await new Promise(r=>setTimeout(r,250));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b){b.click();break;}
      }
      const r=await pr; if(!r||!r.blob) return null;
      const buf=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s);}""", raw)
    assert b64, "the .pptx was not produced"
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))


def slide_words(z):
    names = sorted(n for n in z.namelist()
                   if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
    return [z.read(n).decode("utf-8") for n in names]


def test_some_slides_as_pptx(open_deck):
    pg = open_deck(DECK)
    z = some_pptx(pg, "2-3")
    xs = slide_words(z)
    assert len(xs) == 2
    assert "Two" in xs[0] and "Three" in xs[1]
    z = some_pptx(pg, "4, 1")
    xs = slide_words(z)
    assert len(xs) == 2 and "One" in xs[0] and "Four" in xs[1]
    # and the whole deck is the whole deck again
    assert pg.evaluate("window.SemDeckPages().length") == 4


def test_the_menu_row_and_the_pdf_slides_row(open_deck):
    pg = open_deck(DECK)
    assert pg.evaluate("!!document.getElementById('mi-pptx-some')")
    pg.evaluate("document.getElementById('mi-pdf').click()")
    pg.wait_for_timeout(400)
    labels = pg.evaluate("[...document.querySelectorAll('#ask-rows "
                         "label')].map(l=>l.textContent)")
    assert any(lab.startswith("Slides") for lab in labels), labels
    assert pg.evaluate("document.getElementById('ask-r1').value") == "all"
