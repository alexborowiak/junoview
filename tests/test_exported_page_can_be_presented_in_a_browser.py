# ruff: noqa: F811
"""The standalone HTML export can be given as a talk, in a browser.

The export keeps its stacked, fully built pages (for reading and
printing) and also carries the show's frames (each slide at every click)
and a Present button. A deck whose first slide has two clicks and a third
object that leaves on the second, and a second slide with a picture and
no clicks, is exported, the file opened on its own, and presented. What
has not arrived is held back, a click brings it, what leaves goes, the
counter shows the slide and the click, the frame fits the screen, and
Escape ends it. The picture is written once and still shows.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import os
import random
import struct
import zlib
from pathlib import Path

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)


def _noise_png(w: int = 48, h: int = 48) -> str:
    """A picture big enough to be taken into the export's table."""
    rnd = random.Random(7)
    raw = b"".join(b"\0" + bytes(rnd.randrange(256) for _ in range(w * 3))
                   for _ in range(h))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode()


SQUARE = _noise_png()
assert len(SQUARE) > 2048
DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Always here"},
        {"k": "image", "x": 75, "y": 10, "w": 15, "h": 27, "src": SQUARE},
        {"k": "text", "x": 8, "y": 30, "w": 60, "text": "First click",
         "anim": {"type": "fade", "order": 0}},
        {"k": "text", "x": 8, "y": 50, "w": 60, "text": "Second click",
         "anim": {"type": "fade", "order": 1}},
        {"k": "text", "x": 8, "y": 70, "w": 60, "text": "Leaves", "out": 1}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 30, "y": 20, "w": 30, "h": 53, "src": SQUARE},
        {"k": "text", "x": 8, "y": 80, "w": 60, "text": "Picture slide"}]},
]

SEEN = """(()=>{const o={};
  document.querySelectorAll('#jv-show .an-item').forEach(e=>{
    const t=e.textContent.trim();if(!t) return;
    o[t]=getComputedStyle(e).opacity!=='0'&&e.getClientRects().length>0;});
  return {seen:o,num:document.querySelector('#jv-show .jv-num').textContent};
})()"""


def test_the_exported_page_presents_click_by_click(open_deck):
    pg = open_deck(DECK)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_bytes()
    dst = Path(os.environ.get("TMP", ".")) / "jv-presentable-export.html"
    dst.write_bytes(html)
    text = html.decode("utf-8")
    # the picture is in the page once, however many frames show it (the
    # deck's own data, which the file also carries, has it per object)
    page = text[:text.index('id="junoview-data-2"')]
    assert page.count(SQUARE) == 1
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.set_viewport_size({"width": 1100, "height": 700})
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1500)
    got = p2.evaluate("""(()=>({
      printed:document.querySelectorAll('#print-root>.print-page').length,
      frames:document.querySelectorAll('#jv-frames>.print-page').length,
      order:[...document.querySelectorAll('[data-jv-f]')].length,
      btn:(document.getElementById('jv-present')||{}).textContent||'',
      icon:!!document.querySelector('#jv-present svg'),
      pics:[...document.querySelectorAll('#print-root img,#jv-frames img')]
        .map(i=>i.complete&&i.naturalWidth>0),
      framesShown:getComputedStyle(document.getElementById('jv-frames')).display
    }))()""")
    assert got["printed"] == 2              # the stacked pages stay
    assert got["frames"] == 3               # slide 1: start, click, click
    assert got["order"] == 4                # + slide 2's own page
    assert got["btn"].strip() == "Present" and got["icon"]
    assert got["pics"] == [True] * 5       # 2 printed pages + 3 frames
    assert got["framesShown"] == "none"
    p2.click("#jv-present")
    p2.wait_for_selector("#jv-show")
    p2.wait_for_timeout(700)
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    steps = []
    for i in range(5):
        steps.append(p2.evaluate(SEEN))
        if out:
            p2.screenshot(path=str(Path(out) / f"present-{i}.png"))
        p2.keyboard.press("ArrowRight")
        p2.wait_for_timeout(700)
    s0, s1, s2, s3, s4 = steps
    assert s0["seen"] == {"Always here": True, "First click": False,
                          "Second click": False, "Leaves": True}
    assert s0["num"].startswith("1 / 2") and "click 0 of 2" in s0["num"]
    assert s1["seen"]["First click"] and not s1["seen"]["Second click"]
    assert "click 1 of 2" in s1["num"]
    assert s2["seen"]["Second click"] and not s2["seen"].get("Leaves")
    assert s3["seen"] == {"Picture slide": True}
    assert s3["num"] == "2 / 2"
    assert s4["num"] == "2 / 2"             # the end stays at the end
    # ...and the slide there is not drawn (and played) again
    kept = "document.querySelector('#jv-show .print-page').kept"
    p2.evaluate(kept + "=1")
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert p2.evaluate(kept) == 1
    box = p2.evaluate("""(()=>{const r=document.querySelector('#jv-show .print-page')
      .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,
      innerWidth,innerHeight];})()""")
    assert box[0] >= -1 and box[1] >= -1
    assert box[2] <= box[4] + 1 and box[3] <= box[5] + 1
    assert max(box[2] - box[0], box[3] - box[1]) > 0.95 * min(box[4], box[5])
    assert p2.evaluate("""[...document.querySelectorAll('#jv-show img')]
      .every(i=>i.complete&&i.naturalWidth>0)""")
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(300)
    assert "click 2 of 2" in p2.evaluate(SEEN)["num"]
    # Escape: the browser's own Escape leaves full screen first, as it
    # must; the show then ends on the next
    full = p2.evaluate("!!document.fullscreenElement")
    p2.keyboard.press("Escape")
    p2.wait_for_timeout(300)
    if p2.evaluate("!!document.getElementById('jv-show')"):
        assert full, "Escape out of full screen did not end the show"
        p2.keyboard.press("Escape")
        p2.wait_for_timeout(300)
    assert not p2.evaluate("!!document.getElementById('jv-show')")
    assert p2.evaluate("document.documentElement.style.overflow") == ""
    assert errs == [], errs


def test_a_linked_object_and_linked_words_are_links_in_the_page(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "rect", "x": 10, "y": 10, "w": 20, "h": 20,
             "link": {"to": "slide", "sid": "s2"}},
            {"k": "rect", "x": 40, "y": 10, "w": 20, "h": 20,
             "link": {"to": "url", "href": "https://example.org/x"}},
            {"k": "rect", "x": 70, "y": 10, "w": 20, "h": 20,
             "link": {"to": "slide", "sid": "gone"}},
            {"k": "text", "x": 10, "y": 50, "w": 50, "text": "Go on",
             "html": '<a data-sid="s1">Go on</a>'},
            {"k": "image", "x": 75, "y": 50, "w": 15, "h": 27,
             "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": []},
        {"layout": "blank", "sid": "s2", "annots": []}])
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = Path(os.environ.get("TMP", ".")) / "jv-linked-export.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1200)
    got = p2.evaluate("""[...document.querySelectorAll('#print-root a')]
      .map(a=>[a.getAttribute('href'),a.target,
        getComputedStyle(a).pointerEvents])""")
    assert sorted(got) == [["#jvp-s1", "", "auto"], ["#jvp-s2", "", "auto"],
                           ["https://example.org/x", "_blank", "auto"]]
    p2.click("#jv-present")
    p2.wait_for_selector("#jv-show")
    p2.wait_for_timeout(600)
    p2.click('#jv-show a[href="#jvp-s2"]')
    p2.wait_for_timeout(600)
    assert p2.evaluate("document.querySelector('.jv-num').textContent") \
        == "3 / 3"
    p2.close()
