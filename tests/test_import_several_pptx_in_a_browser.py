# ruff: noqa: F811
"""Several .pptx files imported at once, in a browser.

Picked together, the files are read and land one after another, each as
its own presentation.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from helpers_js import build_pptx, js_engine
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]}]


def deck_bytes(words):
    spec = {"title": words[0], "widthMm": 254, "heightMm": 190.5, "slides": [
        {"bg": "#ffffff", "items": [
            {"t": "text", "x": 10, "y": 10, "w": 60, "text": w,
             "sizePct": 4}]} for w in words]}
    data, _ = build_pptx(spec)
    return base64.b64encode(data).decode("ascii")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_two_files_land_as_two_presentations(open_deck):
    pg = open_deck(DECK)
    a, b = deck_bytes(["Alpha one"]), deck_bytes(["Beta one", "Beta two"])
    got = pg.evaluate("""async ([a,b])=>{
      const mk=(s,n)=>{const bin=atob(s),u=new Uint8Array(bin.length);
        for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        return new File([u],n);};
      const n=await window.SemDeckImportPptxFiles(
        [mk(a,'Alpha.pptx'),mk(b,'Beta.pptx')]);
      await new Promise(r=>setTimeout(r,800));
      const data=window.SemDeckParse(window.SemDeckFileHtml());
      return {n:n,name:data.presentations[0].name,
        slides:data.presentations[0].slides.length};}""", [a, b])
    assert got["n"] == 2, got
    # the second landed after the first, and is the one on screen
    assert got["name"].startswith("Beta") and got["slides"] == 2, got
