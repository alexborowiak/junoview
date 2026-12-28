"""The crop menu fits its panel, the crop and its regions can be removed,
Pinned has rows, and Object is the tab a selection opens, in a browser.

The crop menu's numbers and Reset must not run off its side, and every menu
must fit. Object comes before Style and is the default tab.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import json
import struct
import threading
import zlib
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401


def _png(w: int, h: int) -> str:
    """a w x h picture with something in it everywhere"""
    raw = b"".join(b"\x00" + bytes(
        v for x in range(w) for v in ((x * 7) % 256, (y * 13) % 256,
                                      ((x + y) * 5) % 256))
                   for y in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(data).decode()


PICTURE = _png(400, 200)


@pytest.fixture
def open_deck(browser, tmp_path):  # noqa: F811
    made: list = []

    def go(slides):
        decks = as_presentations([{"name": "talk", "slides": slides}])
        (tmp_path / _PROJECT_FILE).write_text(json.dumps(
            {"presentations": decks, "open": [], "recent": []}),
            encoding="utf-8")
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(viewport={"width": 1320, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
                  wait_until="load")
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
        page.evaluate("SemApp.deckChoose('talk')")
        page.wait_for_selector("#deck-stage .annot-layer .an-item")
        page.wait_for_timeout(600)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


WIN = {"x": 25, "y": 10, "w": 50, "h": 50}

# what of a menu stands outside its panel, or is cut inside it
OUTSIDE = """(id)=>{const m=document.getElementById(id),R=m.getBoundingClientRect();
 return [...m.querySelectorAll('button,input,label,.hd-lab')].filter(e=>{
  const r=e.getBoundingClientRect();if(!r.width) return false;
  return r.right>R.right+1||r.left<R.left-1
    ||(m.scrollHeight<=m.clientHeight+1&&r.bottom>R.bottom+1)
    ||(!e.matches('input')&&e.scrollWidth>e.clientWidth+1);
 }).map(e=>e.textContent||e.title)
 .concat(m.scrollWidth>m.clientWidth+1?['sideways scroll']:[]);}"""


def _click_item(pg, n=0):
    xy = pg.evaluate("""(n)=>{const r=document.querySelectorAll(
      '#deck-stage .annot-layer>.an-item')[n].getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""", n)
    pg.mouse.click(xy[0], xy[1])
    pg.wait_for_timeout(300)


def _menu(pg, door):
    pg.evaluate("(d)=>document.getElementById(d).click()", door)
    pg.wait_for_timeout(300)


def _press(pg, words):
    pg.evaluate("""(w)=>{const b=[...document.querySelectorAll(
      '#fmt-crop-menu .ci-act')].find(b=>b.textContent.trim()===w);
      if(!b||b.disabled) throw new Error(w+(b?' is off':' is missing'));
      b.click();}""", words)
    pg.wait_for_timeout(700)


def _pics(pg):
    return pg.evaluate("""async ()=>{const out=[];
      for(const s of SemApp.deckPres().slides) for(const a of s.annots||[]){
        if(a.k!=='image') continue;
        const i=new Image();i.src=a.src;await i.decode();
        out.push({w:i.naturalWidth,h:i.naturalHeight,win:a.win||null,
          crop:a.crop||null,box:[a.w,a.h]});}
      return out;}""")


def _deck(open_deck):
    an = {"k": "image", "x": 20, "y": 20, "w": 40, "h": 40, "src": PICTURE}
    return open_deck([
        {"layout": "blank", "sid": "s0", "annots": [dict(an, win=dict(WIN))]},
        {"layout": "blank", "sid": "s1", "annots": [dict(an, win=dict(WIN))]},
        {"layout": "blank", "sid": "s2", "annots": [dict(an)]}])


def test_the_crop_menu_fits_its_panel(open_deck):
    pg = _deck(open_deck)
    _click_item(pg)
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(300)
    _menu(pg, "fmt-crop-caret")
    assert pg.evaluate(OUTSIDE, "fmt-crop-menu") == []
    # and the numbers can be read, one decimal too
    vals = pg.evaluate("""()=>[...document.querySelectorAll(
      '#fmt-crop-menu .ci-field input')].map(i=>{const was=i.value;
        i.value='33.3';const ok=i.scrollWidth<=i.clientWidth;i.value=was;
        return [was,ok];})""")
    assert vals == [["10", True], ["25", True], ["40", True], ["25", True]]


def test_the_crop_is_removed_from_the_menu(open_deck):
    pg = _deck(open_deck)
    _click_item(pg)
    _menu(pg, "fmt-crop-caret")
    _press(pg, "Remove the crop")
    p = _pics(pg)
    assert p[0]["win"] is None and p[0]["crop"] is None
    assert (p[0]["w"], p[0]["h"]) == (400, 200)      # the whole picture
    assert p[0]["box"][0] > 60                        # in a box its size
    # nothing left to remove, and the row says so
    assert pg.evaluate("document.querySelector('#fmt-crop-menu .ci-reset')"
                       ".disabled")


def test_the_cropped_regions_are_deleted(open_deck):
    pg = _deck(open_deck)
    _click_item(pg)
    before = _pics(pg)[0]["box"]
    _menu(pg, "fmt-crop-caret")
    _press(pg, "Delete the cropped regions")
    p = _pics(pg)
    assert (p[0]["w"], p[0]["h"]) == (200, 100), p[0]
    assert p[0]["win"] is None and p[0]["crop"] is None
    assert [round(v, 1) for v in p[0]["box"]] == [round(v, 1) for v in before]
    assert (p[1]["w"], p[1]["h"]) == (400, 200)      # this picture only
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert (_pics(pg)[0]["w"], _pics(pg)[0]["h"]) == (400, 200)


def test_the_cropped_regions_of_every_picture(open_deck):
    pg = _deck(open_deck)
    _click_item(pg)
    _menu(pg, "fmt-crop-caret")
    _press(pg, "Delete the cropped regions of every picture")
    pg.evaluate("""()=>{const b=[...document.querySelectorAll('button')].find(
      b=>b.offsetWidth&&b.textContent.trim()==='Delete the cropped regions'
        &&!b.closest('#fmt-crop-menu'));if(!b) throw new Error('not asked');
      b.click();}""")
    pg.wait_for_timeout(700)
    assert [(p["w"], p["h"]) for p in _pics(pg)] == [
        (200, 100), (200, 100), (400, 200)]


def test_pinned_opens_with_its_rows(open_deck):
    pg = _deck(open_deck)
    _click_item(pg)
    pg.click("#rbn-tab-object")
    pg.wait_for_timeout(300)
    _menu(pg, "fmt-pin")
    assert pg.evaluate("""[...document.querySelectorAll(
      '#fmt-pin-menu .opt-chip')].filter(b=>b.offsetWidth).length""") == 9


@pytest.mark.parametrize("an", [
    {"k": "image", "x": 20, "y": 20, "w": 40, "h": 40, "src": PICTURE},
    {"k": "text", "x": 20, "y": 20, "w": 40, "h": 20, "text": "Words"},
    {"k": "rect", "x": 20, "y": 20, "w": 40, "h": 40, "fill": "#335577"},
    {"k": "table", "x": 20, "y": 20, "w": 40, "h": 30, "size": 2.2,
     "rows": [["a", "b"], ["1", "2"]]},
    {"k": "draw", "pts": [[20, 40], [40, 41], [60, 40]]}],
    ids=lambda a: a["k"])
def test_object_comes_first_and_is_what_a_click_opens(open_deck, an):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [an]},
                    {"layout": "blank", "sid": "s1", "annots": []}])
    _click_item(pg)
    tabs = pg.evaluate("""()=>[...document.querySelectorAll(
      '#rbn-tabs .rbn-tab.rbn-ctx')].filter(b=>b.offsetWidth)
      .sort((a,b)=>a.getBoundingClientRect().left
        -b.getBoundingClientRect().left)
      .map(b=>b.dataset.tab+(b.getAttribute('aria-selected')==='true'
        ?'*':''))""")
    # Object first on the strip; a click opens it, but a text box opens
    # Style, the tab of its font and paragraphs (named Text box)
    if an["k"] == "text":
        assert tabs == ["object", "style*"]
        assert pg.inner_text("#rbn-tab-style") == "Text box"
    else:
        assert tabs == ["object*", "style"]
    # on Style, another click stays on Style
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(200)
    pg.evaluate("document.activeElement.blur()")
    _click_item(pg)
    assert pg.evaluate("document.getElementById('rbn-tab-style')"
                       ".getAttribute('aria-selected')") == "true"
