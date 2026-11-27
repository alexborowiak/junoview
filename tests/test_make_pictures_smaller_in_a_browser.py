# ruff: noqa: F811
"""Make pictures smaller, in a real Chromium.

From File size's button: the question (which pictures; delete the cropped-away
parts; fit the resolution to the size shown; store as), the saving worked out
and asked, then done in one undo step. A cropped picture becomes the part its
crop showed, with the box showing exactly what it showed; a big picture in a
small box is fitted; each is WebP; each keeps its original in this browser;
Undo puts every picture back. The canvas's WebP at quality 1 is exact here, as
the choice "WebP, exact" says.

Opt-in: ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_file_size_in_a_browser import _noise_png
from test_versions_in_a_browser import _context, _page, _serve

BIG = _noise_png(400, 300, 5150)        # about 600 KB of text
WIDE = _noise_png(360, 200, 5151)
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        # cropped: a third off the left, a quarter off the top
        {"k": "image", "x": 10, "y": 10, "w": 40, "h": 40, "src": BIG,
         "crop": {"l": 33, "t": 25}},
        # a big picture in a small box
        {"k": "image", "x": 60, "y": 60, "w": 5, "h": 5, "src": WIDE},
        {"k": "text", "x": 8, "y": 80, "w": 50, "size": 3, "text": "T"}]}]



@pytest.fixture
def app(browser, tmp_path):
    srv, url = _serve(tmp_path, [{"name": "talk", "slides": SLIDES}])
    ctx = _context(browser)
    errs: list = []
    made = {"ctx": ctx, "url": url, "errs": errs, "root": tmp_path}
    try:
        yield made
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _pics(pg):
    return pg.evaluate("""()=>SemApp.deckAnnots().filter(a=>a.k==='image')
      .map(a=>({src:a.src,w:a.w,h:a.h,x:a.x,y:a.y,crop:a.crop||null,
        win:a.win||null,okey:a.okey||''}))""")


def test_webp_at_quality_one_is_exact_here(app):
    pg = _page(app)
    same = pg.evaluate("""async(src)=>{
      const im=new Image();im.src=src;await im.decode();
      const c=document.createElement('canvas');c.width=im.naturalWidth;
      c.height=im.naturalHeight;const x=c.getContext('2d');x.drawImage(im,0,0);
      const a=x.getImageData(0,0,c.width,c.height).data;
      const w=c.toDataURL('image/webp',1);
      if(w.indexOf('data:image/webp')!==0) return 'no webp';
      const j=new Image();j.src=w;await j.decode();
      const c2=document.createElement('canvas');c2.width=c.width;
      c2.height=c.height;const y=c2.getContext('2d');y.drawImage(j,0,0);
      const b=y.getImageData(0,0,c.width,c.height).data;
      for(let i=0;i<a.length;i++) if(a[i]!==b[i]) return 'differs at '+i;
      return 'exact';}""", WIDE)
    assert same == "exact"


def test_make_pictures_smaller_from_file_size(app):
    pg = _page(app)
    was = _pics(pg)
    pg.click("#dc-target")
    pg.wait_for_timeout(250)
    pg.click("#sv-size")
    pg.wait_for_selector("#fsz-dlg:not([hidden])")
    pg.evaluate("document.getElementById('fsz-small')"
                ".scrollIntoView({block:'center'})")
    pg.wait_for_timeout(200)
    pg.click("#fsz-small")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    q = pg.evaluate("""()=>({t:document.getElementById('ask-dlg').textContent,
      rows:[...document.querySelectorAll('#ask-dlg .ask-row-lab')]
        .map(l=>l.textContent)})""")
    assert q["rows"] == ["Which pictures", "Delete the cropped-away parts",
                         "Fit the resolution to the size shown", "Store as"]
    pg.click("#ask-ok")
    # the saving, worked out, then asked
    pg.wait_for_function("""()=>!document.getElementById('ask-dlg').hidden
      &&document.getElementById('ask-ok').textContent
        .includes('Make the pictures smaller')""", timeout=30000)
    said = pg.evaluate("document.getElementById('ask-dlg').textContent")
    assert "Make 2 pictures smaller?" in said
    pg.click("#ask-ok")
    pg.wait_for_function("""()=>SemApp.deckAnnots().filter(a=>a.k==='image')
      .every(a=>a.src.indexOf('data:image/webp')===0)""", timeout=15000)
    now = _pics(pg)
    for a, b in zip(was, now, strict=True):
        assert len(b["src"]) < len(a["src"])
        assert b["okey"]                    # the original kept here
    # the cropped picture is the part kept: no crop left, the box the
    # part it showed (a third off its width, a quarter off its height)
    assert now[0]["crop"] is None and now[0]["win"] is None
    assert abs(now[0]["w"] - 40 * 0.67) < 0.2
    assert abs(now[0]["h"] - 40 * 0.75) < 0.2
    assert abs(now[0]["x"] - (10 + 40 * 0.33)) < 0.2
    dims = pg.evaluate("""async(s)=>{const im=new Image();im.src=s;
      await im.decode();return [im.naturalWidth,im.naturalHeight];}""",
                       now[1]["src"])
    # a 360 x 200 picture in a box 5% of the slide each way: no more than
    # twice the pixels the box covers on a slide 1920 pixels wide, by the
    # box's own shape (the picture keeps its own proportions)
    page = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                       ".getBoundingClientRect();return r.width/r.height;})()")
    ref = 1920
    need = max(0.05 * ref * 2 / 360, 0.05 * ref / page * 2 / 200)
    assert dims[0] < 360 and dims[1] < 200
    assert abs(dims[0] - round(360 * need)) <= 2
    # One undo step puts every picture back
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    back = _pics(pg)
    assert [b["src"] for b in back] == [a["src"] for a in was]
    assert back[0]["crop"] == json.loads(json.dumps(was[0]["crop"]))
