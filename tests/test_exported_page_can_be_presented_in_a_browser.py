# ruff: noqa: F811
"""The standalone HTML export can be given as a talk, in a browser.

The export keeps its stacked, fully built pages (for reading and
printing) and also carries the show's frames (each slide at every click)
and a Present button. A deck whose first slide has two clicks and a third
object that leaves on the second, and a second slide with a picture and
no clicks, is exported, the file opened on its own, and presented. What
has not arrived is held back, a click brings it, what leaves goes, the
counter shows the slide and the click, the frame fits the screen, and
Escape ends it. The picture is written once and still shows. On a phone the
slide fits the screen from the first on, turned or not, and what is moving
as the show starts goes on. Present starts on the slide in view, also where
the window shows several. With no keyboard a viewer goes on by a tap, both
ways by a swipe, and back and out by two buttons that come up after a
touch; pinch zoom and an HTML box keep their own touches, and a mouse
brings up no buttons.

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

#: a movement on the first slide's click, and a slide that arrives by Push
MOVES = [
    {"layout": "blank", "sid": "m0", "annots": [
        {"k": "image", "x": 10, "y": 40, "w": 12, "h": 21, "src": SQUARE,
         "paths": [{"at": 0, "k": "line", "pts": [[0, 0], [60, 0]],
                    "dur": 2, "ease": "linear"}]}]},
    {"layout": "blank", "sid": "m1", "trans": "push", "tdur": 2, "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Pushed in"}]},
]
#: an HTML box whose script says each press it gets: with room beside it,
#: then over the whole slide; and a slide no click moves on
LIVE = ("<style>body{margin:0}button{width:100%;height:100vh}</style>"
        "<button id=b>0</button><script>var n=0;b.onclick=function(){"
        "parent.postMessage({hit:++n},'*');};</script>")
TOUCHED = [
    {"layout": "blank", "sid": "b0", "annots": [
        {"k": "image", "x": 2, "y": 2, "w": 6, "h": 11, "src": SQUARE},
        {"k": "html", "x": 20, "y": 20, "w": 60, "h": 60, "html": LIVE,
         "js": 1}]},
    {"layout": "blank", "sid": "b1", "annots": [
        {"k": "html", "x": 0, "y": 0, "w": 100, "h": 100, "html": LIVE,
         "js": 1}]},
    {"layout": "blank", "sid": "b2", "advc": 1, "annots": []},
    {"layout": "blank", "sid": "b3", "annots": []},
]
#: a phone's window, and a finger
PHONE = {"viewport": {"width": 390, "height": 664}, "device_scale_factor": 3,
         "is_mobile": True, "has_touch": True}

SEEN = """(()=>{const o={};
  document.querySelectorAll('#jv-show .an-item').forEach(e=>{
    const t=e.textContent.trim();if(!t) return;
    o[t]=getComputedStyle(e).opacity!=='0'&&e.getClientRects().length>0;});
  return {seen:o,num:document.querySelector('#jv-show .jv-num').textContent};
})()"""
# the next key %d times as the show comes up, before it is first drawn
AT_ONCE = """new MutationObserver((_,o)=>{
  if(!document.getElementById('jv-show')) return;
  o.disconnect();
  for(let n=%d;n--;) document.dispatchEvent(new KeyboardEvent('keydown',
    {key:'ArrowRight',bubbles:true}));
}).observe(document,{childList:true,subtree:true});"""
# the picture's left edge, percent of its slide
LEFT = """(()=>{const [i,p]=['.an-image','.print-page'].map(s=>document
  .querySelector('#jv-show '+s).getBoundingClientRect());
  return (i.x-p.x)/p.width*100;})()"""
BOXES = "document.querySelectorAll('#jv-show .jv-box').length"
NUM = "document.querySelector('#jv-show .jv-num').textContent"
SHOWN = "!!document.getElementById('jv-show')"
# the buttons that are up
BAR = """(()=>{const b=document.querySelector('#jv-show .jv-bar');
  return getComputedStyle(b).opacity!=='1'?'':[...b.children]
    .filter(e=>!e.hidden).map(e=>e.textContent.trim()).join();})()"""


def _fits(page) -> None:
    """The slide on the screen is whole, and as big as the window lets it
    be."""
    box = page.evaluate("""(()=>{const r=document.querySelector('#jv-show .print-page')
      .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,
      innerWidth,innerHeight];})()""")
    assert box[0] >= -1 and box[1] >= -1, box
    assert box[2] <= box[4] + 1 and box[3] <= box[5] + 1, box
    assert max(box[2] - box[0], box[3] - box[1]) > 0.95 * min(box[4], box[5])


def _touch(page, *steps) -> None:
    """Fingers on the screen: at each step, where every one of them is.
    They go through the browser's own handling of touches, which pinches,
    scrolls and goes back a page by them."""
    cdp = page.context.new_cdp_session(page)
    for i, at in enumerate(steps):
        cdp.send("Input.dispatchTouchEvent", {
            "type": "touchMove" if i else "touchStart",
            "touchPoints": [{"x": x, "y": y, "id": n}
                            for n, (x, y) in enumerate(at)]})
        page.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd",
                                          "touchPoints": []})
    cdp.detach()


def _swipe(page, x0, x1, y) -> None:
    _touch(page, *([(x0 + (x1 - x0) * i / 6, y + i / 2)] for i in range(7)))


def _pinch(page, x, y, d0, d1) -> None:
    """Two fingers either side of a place, `d0` from it and then `d1`."""
    reach = [d0 + (d1 - d0) * i / 12 for i in range(13)]
    _touch(page, *([(x - d, y), (x + d, y)] for d in reach))


# the middle of one of the show's buttons
AT = """w=>{const r=[...document.querySelectorAll('.jv-bar button')]
  .find(b=>b.textContent===w).getBoundingClientRect();
  return [r.x+r.width/2,r.y+r.height/2];}"""


def _press(page, word: str, times: int = 1) -> None:
    """A finger on one of the show's buttons."""
    x, y = page.evaluate(AT, word)
    for _ in range(times):
        page.touchscreen.tap(x, y)
        page.wait_for_timeout(80)


def _export(pg, to: Path) -> str:
    """The presentation as an HTML page: its address."""
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dl.value.save_as(str(to))
    return to.as_uri()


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
    for i in range(4):
        steps.append(p2.evaluate(SEEN))
        if out:
            p2.screenshot(path=str(Path(out) / f"present-{i}.png"))
        if i < 3:
            p2.keyboard.press("ArrowRight")
            p2.wait_for_timeout(700)
    s0, s1, s2, s3 = steps
    assert s0["seen"] == {"Always here": True, "First click": False,
                          "Second click": False, "Leaves": True}
    assert s0["num"].startswith("1 / 2") and "click 0 of 2" in s0["num"]
    assert s1["seen"]["First click"] and not s1["seen"]["Second click"]
    assert "click 1 of 2" in s1["num"]
    assert s2["seen"]["Second click"] and not s2["seen"].get("Leaves")
    assert s3["seen"] == {"Picture slide": True}
    assert s3["num"] == "2 / 2"
    # past the last slide the show says it is over, and a step back is the
    # slide again, which is not drawn (and played) again
    kept = "document.querySelector('#jv-show .print-page').kept"
    over = "!!document.querySelector('#jv-show .jv-cover.end')"
    p2.evaluate(kept + "=1")
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert p2.evaluate(over)
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(300)
    assert not p2.evaluate(over) and p2.evaluate(kept) == 1
    _fits(p2)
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


def test_on_a_phone_the_slide_fits_the_screen(browser, open_deck, tmp_path):
    """From the first slide on, whichever way the show starts, and when the
    phone is turned. The show is as wide as the page behind it until that
    page is fitted to the screen, and no resize event says when."""
    url = _export(open_deck(DECK), tmp_path / "talk.html")
    ctx = browser.new_context(**PHONE)
    errs: list = []

    def phone(address):
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(address)
        page.wait_for_timeout(900)
        return page

    ph = phone(url)
    ph.tap("#jv-present")
    ph.wait_for_selector("#jv-show")
    ph.wait_for_timeout(700)
    assert ph.evaluate("innerWidth") == 390
    assert "click 0 of 2" in ph.evaluate(SEEN)["num"]
    _fits(ph)
    ph.tap("#jv-show")
    ph.wait_for_timeout(300)
    assert "click 1 of 2" in ph.evaluate(SEEN)["num"]
    _fits(ph)
    # an address that starts the show itself, before the page is fitted
    ph = phone(url + "#present")
    assert ph.evaluate("innerWidth") == 390
    _fits(ph)
    for w, h in (664, 390), (390, 664):          # turned, and turned back
        ph.set_viewport_size({"width": w, "height": h})
        ph.wait_for_timeout(500)
        assert ph.evaluate("innerWidth") == w
        _fits(ph)
    ctx.close()
    assert errs == [], errs


def test_what_moves_as_the_show_starts_goes_on(browser, open_deck, tmp_path):
    """The show watches its own size, and the watch reports as it begins
    whether or not the size is a new one."""
    url = _export(open_deck(MOVES), tmp_path / "moves.html") + "#present"

    def start(n, **kw):
        ctx = browser.new_context(**kw)
        ctx.add_init_script(AT_ONCE % n)
        page = ctx.new_page()
        page.goto(url)
        page.wait_for_timeout(500)
        return page

    # a transition, with no change of size
    p2 = start(2, viewport={"width": 1400, "height": 800})
    assert p2.evaluate(BOXES) == 2
    p2.wait_for_function(BOXES + "===1", timeout=6000)
    _fits(p2)
    p2.context.close()
    # a movement, over a phone's change of width
    ph = start(1, **PHONE)
    _fits(ph)
    assert 11 < ph.evaluate(LEFT) < 69
    ph.wait_for_timeout(2400)
    assert abs(ph.evaluate(LEFT) - 70) < 0.6
    ph.context.close()
    # the slides of a transition are held in place for one size: at another
    # it is over, as when a window is resized
    ph = start(2, **PHONE)
    assert ph.evaluate(BOXES) == 1
    _fits(ph)
    ph.context.close()


def test_present_starts_on_the_slide_in_view(browser, open_deck, tmp_path):
    """An upright phone shows three or four slides at once: the show starts
    on the first of them, not on the last to begin near the top."""
    url = _export(open_deck([{"layout": "blank", "sid": f"v{i}", "annots": [
        {"k": "image", "x": 10, "y": 40, "w": 12, "h": 21, "src": SQUARE}]}
        for i in range(8)]), tmp_path / "long.html")

    def starts(page, slide, top):
        """The show's counter, started with that slide so far down the
        window. The show is ended before it goes full screen."""
        return page.evaluate("""([n,top])=>{
          const p=document.querySelectorAll('#print-root>.print-page')[n-1];
          scrollBy({top:p.getBoundingClientRect().top-top,
            behavior:'instant'});
          document.getElementById('jv-present').click();
          const s=document.querySelector('#jv-show .jv-num').textContent;
          document.dispatchEvent(new KeyboardEvent('keydown',
            {key:'Escape',bubbles:true}));
          return s;}""", [slide, top])

    # pages about 220 high
    ph = browser.new_context(
        **dict(PHONE, viewport={"width": 412, "height": 839})).new_page()
    ph.goto(url)
    ph.wait_for_timeout(600)
    assert starts(ph, 1, 839) == "1 / 8"            # the top of the page
    assert starts(ph, 3, 0) == "3 / 8"
    assert starts(ph, 3, -60) == "3 / 8"            # most of it still in view
    assert starts(ph, 3, -160) == "4 / 8"
    ph.context.close()
    # pages 720 high: the next one, from a third of the window up
    p2 = browser.new_context(viewport={"width": 1400, "height": 800}).new_page()
    p2.goto(url)
    p2.wait_for_timeout(600)
    assert starts(p2, 1, 800) == "1 / 8"
    assert starts(p2, 2, 300) == "1 / 8"
    assert starts(p2, 2, 200) == "2 / 8"
    p2.context.close()


def test_a_finger_goes_on_goes_back_and_ends_the_show(
        browser, open_deck, tmp_path):
    """On a phone, with no keyboard."""
    url = _export(open_deck(DECK), tmp_path / "talk.html")
    ctx = browser.new_context(**PHONE)
    ph = ctx.new_page()
    errs: list = []
    ph.on("pageerror", lambda e: errs.append(str(e)))
    ph.goto(url)
    ph.wait_for_timeout(900)
    ph.tap("#jv-present")
    ph.wait_for_selector("#jv-show")
    assert "click 0 of 2" in ph.evaluate(NUM)
    # the way out is there at once, and no Back before there is one
    ph.wait_for_function(BAR + "==='End show'")
    ph.tap("#jv-show")
    ph.wait_for_function(NUM + ".includes('click 1 of 2')")
    _swipe(ph, 90, 320, 500)
    ph.wait_for_function(NUM + ".includes('click 0 of 2')")
    # to the left is on, and the tap straight after a swipe counts
    _swipe(ph, 320, 90, 500)
    ph.touchscreen.tap(60, 500)
    ph.wait_for_function(NUM + ".includes('click 2 of 2')")
    ph.wait_for_function(BAR + "==='Back,End show'")
    where = ph.evaluate(AT, "Back")
    _press(ph, "Back")
    ph.wait_for_function(NUM + ".includes('click 1 of 2')")
    # at the start Back goes, and a tap where it was is not a step on
    _press(ph, "Back")
    ph.wait_for_function(BAR + "==='End show'")
    ph.touchscreen.tap(*where)
    ph.wait_for_timeout(300)
    assert "click 0 of 2" in ph.evaluate(NUM)
    ph.touchscreen.tap(60, 500)
    ph.wait_for_function(NUM + ".includes('click 1 of 2')")
    # they go by themselves, and leaving full screen, which leaves the show
    # up, brings the way out back
    ph.wait_for_function(BAR + "===''", timeout=8000)
    assert ph.evaluate("!!document.fullscreenElement")
    ph.evaluate("document.exitFullscreen()")
    ph.wait_for_function(BAR + "==='Back,End show'")
    assert "click 1 of 2" in ph.evaluate(NUM)
    # Present is under End show: a double tap does not start it again
    _press(ph, "End show", times=2)
    ph.wait_for_timeout(400)
    assert not ph.evaluate(SHOWN)
    assert ph.evaluate("""(s=>[s.overflow,s.overscrollBehavior])(
      document.documentElement.style)""") == ["", ""]
    ph.wait_for_timeout(200)
    ph.tap("#jv-present")
    ph.wait_for_selector("#jv-show")
    ctx.close()
    assert errs == [], errs


def test_a_swipe_is_the_shows_and_a_pinch_the_browsers(
        browser, open_deck, tmp_path):
    """Chrome goes back a page on a swipe to the right."""
    url = _export(open_deck(DECK), tmp_path / "talk.html")
    ctx = browser.new_context(**PHONE)
    ph = ctx.new_page()
    ph.goto("data:text/html,before")
    ph.goto(url)
    ph.wait_for_timeout(900)
    ph.tap("#jv-present")
    ph.wait_for_selector("#jv-show")
    ph.wait_for_timeout(300)
    for full in (True, False):
        assert ph.evaluate("!!document.fullscreenElement") is full
        _swipe(ph, 60, 350, 500)
        ph.wait_for_timeout(700)
        assert ph.evaluate("location.href") == url, full
        assert "click 0 of 2" in ph.evaluate(NUM)
        if full:
            ph.evaluate("document.exitFullscreen()")
            ph.wait_for_timeout(400)
    ph.tap("#jv-show")
    ph.wait_for_timeout(200)
    # bigger, one finger looks about it and is no step, nor a page back at
    # its left edge
    _pinch(ph, 195, 330, 40, 110)
    ph.wait_for_function("visualViewport.scale>1.5")
    ph.wait_for_timeout(300)
    left = "Math.round(visualViewport.offsetLeft)"
    for _ in range(2):
        _swipe(ph, 90, 300, 500)
        ph.wait_for_timeout(500)
    assert ph.evaluate("location.href") == url
    a = ph.evaluate(left)
    _swipe(ph, 300, 90, 500)
    ph.wait_for_timeout(500)
    assert ph.evaluate(left) > a + 40
    assert "click 1 of 2" in ph.evaluate(NUM)
    _pinch(ph, 195, 330, 160, 20)
    ph.wait_for_function("visualViewport.scale===1")
    ph.wait_for_timeout(300)
    # two fingers are no swipe, nor is a stroke up the screen
    _touch(ph, *([(300 - 30 * i, 300), (300 - 30 * i, 500)]
                 for i in range(8)))
    _touch(ph, *([(200, 600 - 50 * i)] for i in range(8)))
    ph.wait_for_timeout(300)
    assert "click 1 of 2" in ph.evaluate(NUM)
    _swipe(ph, 320, 90, 500)
    ph.wait_for_function(NUM + ".includes('click 2 of 2')")
    ctx.close()


def test_an_html_box_keeps_its_touches_and_next_is_there_for_what_a_tap_is_not(
        browser, open_deck, tmp_path):
    pg = open_deck(TOUCHED)
    pg.click(".an-html-held button")        # its scripts may run
    pg.wait_for_timeout(500)
    url = _export(pg, tmp_path / "boxes.html")

    def present(**kw):
        ctx = browser.new_context(**kw)
        page = ctx.new_page()
        page.goto(url)
        page.wait_for_timeout(900)
        page.evaluate("""window.hits=0;addEventListener('message',e=>{
          if(e.data&&e.data.hit) hits++;})""")
        page.tap("#jv-present")
        page.wait_for_selector("#jv-show")
        page.wait_for_timeout(600)
        return page

    awake = "!!document.querySelector('#jv-show .an-awake')"
    # (Chrome misses a sandboxed frame at a pixel density it only emulates)
    ph = present(**{**PHONE, "device_scale_factor": 1})
    ph.touchscreen.tap(195, 332)            # the first touch wakes it
    ph.wait_for_timeout(300)
    assert ph.evaluate(awake)
    hits = ph.evaluate("hits")
    ph.touchscreen.tap(195, 332)
    ph.wait_for_function(f"hits>{hits}")
    _swipe(ph, 260, 130, 332)
    ph.wait_for_timeout(300)
    assert ph.evaluate(NUM) == "1 / 4"
    # there is room beside it: the buttons go, and a swipe there is a step
    ph.wait_for_function(BAR + "===''", timeout=8000)
    _swipe(ph, 320, 90, 600)
    ph.wait_for_function(NUM + "==='2 / 4'")
    ph.context.close()

    # one that fills the screen takes every touch there is once it is awake,
    # so the buttons stay, and Next is one of them
    tv = present(viewport={"width": 1280, "height": 720}, has_touch=True)
    _swipe(tv, 1000, 500, 690)
    tv.wait_for_function(NUM + "==='2 / 4'")
    tv.touchscreen.tap(640, 400)
    tv.wait_for_function(awake)
    tv.wait_for_function(BAR + "==='Back,Next,End show'")
    tv.wait_for_timeout(5200)
    assert tv.evaluate(BAR) == "Back,Next,End show"
    _press(tv, "Next")
    tv.wait_for_function(NUM + "==='3 / 4'")
    # and it is there where no tap moves the slide on
    tv.touchscreen.tap(640, 400)
    tv.wait_for_function(BAR + "==='Back,Next,End show'")
    assert tv.evaluate(NUM) == "3 / 4"
    _press(tv, "Next")
    tv.wait_for_function(NUM + "==='4 / 4'")
    tv.wait_for_function(BAR + "==='Back,End show'")
    tv.context.close()


def test_a_mouse_and_a_keyboard_bring_up_no_buttons(
        browser, open_deck, tmp_path):
    url = _export(open_deck(DECK), tmp_path / "talk.html")
    ctx = browser.new_context(viewport={"width": 1100, "height": 700})
    p2 = ctx.new_page()
    p2.goto(url)
    p2.wait_for_timeout(900)
    p2.click("#jv-present")
    p2.wait_for_selector("#jv-show")
    p2.evaluate("""window.ups=0;new MutationObserver(()=>ups++)
      .observe(document.querySelector('.jv-bar'),{attributes:true})""")
    # where the buttons would be, a click is a click
    p2.mouse.click(1040, 36)
    p2.wait_for_function(NUM + ".includes('click 1 of 2')")
    # and a drag across the slide is one too
    p2.mouse.move(300, 350)
    p2.mouse.down()
    p2.mouse.move(700, 355)
    p2.mouse.up()
    p2.wait_for_function(NUM + ".includes('click 2 of 2')")
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_function(NUM + ".includes('click 1 of 2')")
    p2.evaluate("document.fullscreenElement&&document.exitFullscreen()")
    p2.wait_for_timeout(900)
    assert p2.evaluate(BAR) == "" and p2.evaluate("ups") == 0
    p2.keyboard.press("Escape")
    p2.wait_for_timeout(300)
    assert not p2.evaluate(SHOWN)
    ctx.close()


def test_the_keys_go_from_page_to_page(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": f"k{n}", "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": f"Page {n}"},
            {"k": "image", "x": 75, "y": 50, "w": 15, "h": 27,
             "src": SQUARE}]} for n in range(4)])
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = Path(os.environ.get("TMP", ".")) / "jv-keys-export.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1300, "height": 760})
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1200)
    tops = """[...document.querySelectorAll('#print-root>.print-page')]
      .map(e=>Math.round(e.getBoundingClientRect().top))"""
    at = []
    for k in ("ArrowRight", " ", "ArrowLeft"):
        p2.keyboard.press(k)
        p2.wait_for_timeout(1100)
        got = p2.evaluate(tops)
        at.append([i for i, t in enumerate(got) if abs(t) <= 24])
    assert at == [[1], [2], [1]], got
    p2.close()


COVER = """() => {const o=document.getElementById('jv-show');
  if(!o) return 'no show';
  const c=o.querySelector('.jv-cover');
  return [o.querySelector('.jv-num').textContent,
    c?c.className.replace('jv-cover ',''):'',
    Math.round(o.getBoundingClientRect().width)];}"""


def test_the_show_fills_the_window_and_says_when_it_is_over(
        open_deck, tmp_path):
    """The exported show has the keys the app's has: a black and a white
    screen, a slide by its number, and an end that says so and that one more
    step leaves. It is as wide as the window: no strip is kept for a
    scrollbar that is not there."""
    pg = open_deck([
        {"layout": "blank", "sid": f"e{n}", "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": f"Page {n}"},
            {"k": "image", "x": 75, "y": 50, "w": 15, "h": 27,
             "src": SQUARE}]} for n in range(3)])
    url = _export(pg, tmp_path / "over.html")
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1100, "height": 640})
    p2.goto(url)
    p2.wait_for_timeout(1000)
    p2.click("#jv-present")
    p2.wait_for_selector("#jv-show")
    p2.wait_for_timeout(500)

    def key(*ks):
        for k in ks:
            p2.keyboard.press(k)
            p2.wait_for_timeout(250)
        return p2.evaluate(COVER)

    wide = p2.evaluate("innerWidth")
    assert p2.evaluate(COVER) == ["1 / 3", "", wide]
    assert key("w") == ["1 / 3", "white", wide]
    assert key("w", "b") == ["1 / 3", "black", wide]
    assert key("b", "3", "Enter") == ["3 / 3", "", wide]
    assert key("ArrowRight")[1].startswith("end")
    assert key("ArrowLeft") == ["3 / 3", "", wide]
    key("ArrowRight", "ArrowRight")
    assert p2.evaluate(COVER) == "no show"
    p2.close()
