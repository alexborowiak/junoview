"""A picture or a pattern as a fill, blending and the filters, driven.

Each control is pressed as it is on the ribbon, what is drawn is read off
the screen, each step is taken back with Ctrl+Z, and the export's files
are inspected. The picture is red on its left half and blue on its right.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import json
import os
import struct
import threading
import zipfile
import zlib
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

RED, BLUE, GREEN = (220, 40, 40), (40, 70, 220), (30, 160, 60)


def _png(w: int, h: int) -> bytes:
    def chunk(t: bytes, d: bytes) -> bytes:
        c = t + d
        return (struct.pack(">I", len(d)) + c
                + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF))
    row = b"\x00" + bytes(RED) * (w // 2) + bytes(BLUE) * (w - w // 2)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(row * h)) + chunk(b"IEND", b""))


PIC = "data:image/png;base64," + base64.b64encode(_png(200, 100)).decode()
SLIDES = [
    {"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        {"k": "rect", "shape": "rect", "x": 5, "y": 5, "w": 20, "h": 20,
         "fill": 1, "fillc": "#20a040", "color": "none"},
        {"k": "rect", "shape": "star", "x": 30, "y": 5, "w": 20, "h": 30,
         "fill": 1, "fillc": "#20a040", "color": "none"},
        {"k": "text", "x": 5, "y": 45, "w": 30, "size": 5, "text": "Words",
         "bg": 1, "bgc": "#ffeecc"},
        {"k": "table", "x": 5, "y": 65, "w": 40, "h": 25,
         "rows": [["a", "b"], ["c", "d"]]},
        {"k": "image", "x": 60, "y": 5, "w": 30, "h": 26.67, "src": PIC}]},
    {"layout": "blank", "sid": "s1", "bg": "#ffff00", "annots": [
        {"k": "rect", "shape": "rect", "x": 10, "y": 10, "w": 30, "h": 30,
         "fill": 1, "fillc": "#00ffff", "color": "none"},
        {"k": "text", "x": 50, "y": 10, "w": 40, "fh": 30, "size": 5,
         "text": " ", "bg": 1, "bgc": "#ff00ff"}]},
]
SQUARE, STAR, WORDS, TABLE, IMAGE = range(5)
BOARD = {"name": "board", "kind": "starboard", "slides": [
    {"layout": "blank", "sid": "b0", "bg": "#ffff00", "annots": [
        {"k": "rect", "shape": "rect", "x": 10, "y": 10, "w": 30, "h": 30,
         "fill": 1, "fillc": "#00ffff", "color": "none",
         "blend": "multiply"}]}]}


@pytest.fixture(scope="module")
def browser():
    if not os.environ.get("JUNOVIEW_BROWSER_TESTS"):
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1")
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([
            {"name": "talk", "slides": json.loads(json.dumps(SLIDES))},
            json.loads(json.dumps(BOARD))]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1300, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');"
        "localStorage.setItem('semopts:pptx-protected-told','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    warns: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: warns.append(str(m.text)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-item")
    page.wait_for_timeout(700)
    # (what the app would write to the Downloads folder, kept here instead)
    page.evaluate("""()=>{const api=SemApp.api;window.__sent=[];
      SemApp.api=function(p,b){if(p!=='/api/export')
        return api.apply(this,arguments);
        window.__sent.push(b.b64);
        return Promise.resolve({ok:true,name:b.name,path:'x'});};}""")
    try:
        yield page
        assert errs == [], errs
        assert not [m for m in warns if "governed by nothing" in m], warns
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _annot(pg, i, s=0):
    return json.loads(pg.evaluate(
        f"JSON.stringify(SemApp.deckPres().slides[{s}].annots[{i}])"))


def _slide(pg, s=0):
    return json.loads(pg.evaluate(
        f"JSON.stringify(SemApp.deckPres().slides[{s}])"))


def _at(pg, i, fx=0.5, fy=0.5):
    return pg.evaluate(
        "([i,x,y])=>{const r=document.querySelector('.annot-layer "
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width*x,r.y+r.height*y]}", [i, fx, fy])


def _select(pg, i, fx=0.5, fy=0.5):
    pg.keyboard.press("Escape")
    pg.mouse.click(*_at(pg, i, fx, fy))
    pg.wait_for_timeout(350)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _undo(pg, n=1):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    for _ in range(n):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(350)


def _screen(pg, pts):
    """The colours on the screen at these places, no menu over them."""
    pg.evaluate("(()=>{const s=document.createElement('style');s.id='t-q';"
                "s.textContent='.sh-menu{visibility:hidden!important}';"
                "document.head.appendChild(s);})()")
    shot = base64.b64encode(pg.screenshot()).decode()
    pg.evaluate("document.getElementById('t-q').remove()")
    return [tuple(c) for c in pg.evaluate("""async ([b,pts])=>{
      const im=new Image();im.src='data:image/png;base64,'+b;await im.decode();
      const c=document.createElement('canvas');
      c.width=im.width;c.height=im.height;
      const x=c.getContext('2d',{willReadFrequently:true});
      x.drawImage(im,0,0);const k=im.width/innerWidth;
      return pts.map(p=>[...x.getImageData(p[0]*k,p[1]*k,1,1).data]
        .slice(0,3));}""", [shot, pts])]


def _near(a, b, by=14):
    return all(abs(x - y) <= by for x, y in zip(a, b, strict=True))


def _fill_menu(pg):
    _tab(pg, "style")
    pg.evaluate("(()=>{const b=[...document.querySelectorAll("
                "'#fmt-fillstyle,#fmt-fillcol-btn')].find(x=>x.offsetParent);"
                "b.click();})()")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#fmt-fillcol-menu .sw-target')]"
                ".find(b=>b.textContent==='Picture or pattern').click()")
    pg.wait_for_timeout(300)


def _press(pg, words):
    pg.evaluate("w=>[...document.querySelectorAll('.fp-block .fp-btn')]"
                ".find(b=>b.offsetParent&&b.innerText.trim()===w).click()",
                words)
    pg.wait_for_timeout(450)


def _pick(pg, src=PIC):
    """What the file window would hand the menu's own input."""
    pg.evaluate("""async src=>{
      const i=[...document.querySelectorAll('input.fp-file')].pop();
      const f=new File([await (await fetch(src)).blob()],'p.png',
        {type:'image/png'});
      const d=new DataTransfer();d.items.add(f);i.files=d.files;
      i.dispatchEvent(new Event('change',{bubbles:true}));}""", src)
    pg.wait_for_timeout(800)


def _slide_range(pg, sel, v):
    pg.evaluate("""([q,v])=>{const r=document.querySelector(q);r.value=v;
      r.dispatchEvent(new Event('input',{bubbles:true}));
      r.dispatchEvent(new Event('change',{bubbles:true}));}""", [sel, v])
    pg.wait_for_timeout(600)


def test_a_shape_takes_a_picture_cropped_and_tiled_and_gives_it_back(pg):
    _select(pg, SQUARE)
    _fill_menu(pg)
    _press(pg, "Picture")
    _pick(pg)
    fp = _annot(pg, SQUARE)["fp"]
    assert fp["k"] == "pic" and (fp["w"], fp["h"]) == (200, 100)
    # the menu is still there, on the picture's settings
    assert pg.evaluate("!document.querySelector('#fmt-fillcol-menu').hidden")
    left, right = _screen(pg, [_at(pg, SQUARE, .15, .5),
                               _at(pg, SQUARE, .85, .5)])
    assert _near(left, RED) and _near(right, BLUE), (left, right)
    # the picture is twice as wide as high, and the shape is not: move it
    _slide_range(pg, "#fmt-fp-x", -100)
    assert _annot(pg, SQUARE)["fp"]["x"] == -100
    _press(pg, "Tile")
    got = _annot(pg, SQUARE)["fp"]
    assert got["t"] == 1 and "x" not in got
    _slide_range(pg, "#fmt-fp-s", 25)
    assert _annot(pg, SQUARE)["fp"]["s"] == 25
    # 50 px across on a page 720 tall, and 256 of the shape: five and a bit
    xs = [_at(pg, SQUARE, (k + .5) * 25 / 256, .5) for k in range(6)]
    got = _screen(pg, xs)
    assert all(_near(c, RED if k % 2 == 0 else BLUE)
               for k, c in enumerate(got)), got
    _undo(pg, 4)
    a = _annot(pg, SQUARE)
    assert "fp" not in a and a["fillc"] == "#20a040"
    assert _near(_screen(pg, [_at(pg, SQUARE)])[0], (32, 160, 64))
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(350)
    assert _annot(pg, SQUARE)["fp"]["k"] == "pic"
    # a colour is one fill more, not a colour under the picture
    _select(pg, SQUARE)
    _tab(pg, "style")
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(350)
    assert pg.evaluate("document.querySelector('#fmt-fillcol-menu')"
                       ".classList.contains('is-paint')")
    pg.evaluate("[...document.querySelectorAll('#fmt-fillcol-menu .sw-target')]"
                ".find(b=>b.textContent==='Fill').click()")
    pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#fmt-fillcol-menu .sw')]"
                ".find(b=>b.offsetParent&&b.dataset.c==='@accent').click()")
    pg.wait_for_timeout(400)
    a = _annot(pg, SQUARE)
    assert "fp" not in a and a["fillc"] == "@accent"


def test_a_pattern_on_a_star_and_behind_words(pg):
    for i in (STAR, WORDS):
        _select(pg, i, .5, .5)
        _fill_menu(pg)
        _press(pg, "Pattern")
        assert _annot(pg, i)["fp"]["p"] == "wdUpDiag"
        pg.evaluate("[...document.querySelectorAll('.fp-pat')]"
                    ".find(b=>b.title==='Dark vertical').click()")
        pg.wait_for_timeout(350)
        fp = _annot(pg, i)["fp"]
        assert fp["p"] == "dkVert" and fp["f"] == "@accent"
        pg.evaluate("document.querySelectorAll('.fp-cols')[1]"
                    ".querySelectorAll('.fp-sw')[1].click()")
        pg.wait_for_timeout(350)
        assert _annot(pg, i)["fp"]["b"].startswith("@")
    assert pg.evaluate("!!document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"1\"] svg pattern')")
    assert "url(" in pg.evaluate(
        "getComputedStyle(document.querySelector('.annot-layer .an-item"
        "[data-idx=\"2\"]')).backgroundImage+' '+"
        "[...document.querySelectorAll('.annot-layer .an-item[data-idx=\"2\"] "
        "*')].map(n=>getComputedStyle(n).backgroundImage).join(' ')")
    # Remove: the colour the box had is back
    _press(pg, "Remove")
    a = _annot(pg, WORDS)
    assert "fp" not in a and a["bgc"] == "#ffeecc" and a["bg"] == 1
    _undo(pg)
    assert _annot(pg, WORDS)["fp"]["p"] == "dkVert"
    # a copy has the same fill; a fill copied onto it is the same too
    _select(pg, STAR)
    pg.keyboard.press("Control+d")
    pg.wait_for_timeout(500)
    last = _slide(pg)["annots"][-1]
    assert last["shape"] == "star" and last["fp"]["p"] == "dkVert"


def test_a_cell_and_the_page(pg):
    _select(pg, TABLE, .5, .02)
    pg.mouse.click(*_at(pg, TABLE, .75, .25))
    pg.wait_for_timeout(400)
    _tab(pg, "object")
    pg.evaluate("document.querySelector('#fmt-tbl-fill').click()")
    pg.wait_for_timeout(400)
    _press(pg, "Pattern")
    a = _annot(pg, TABLE)
    assert a["fills"][0][1].startswith("fp:") and len(a["fps"]) == 1
    _press(pg, "Picture")
    _pick(pg)
    a = _annot(pg, TABLE)
    name = a["fills"][0][1][3:]
    assert a["fps"][name]["k"] == "pic" and len(a["fps"]) == 1
    left, right = _screen(pg, [_at(pg, TABLE, .56, .4),
                               _at(pg, TABLE, .94, .4)])
    # (the cell picked is tinted)
    assert left[0] > left[2] + 90 and right[2] > right[0] + 90, (left, right)
    _press(pg, "Remove")
    a = _annot(pg, TABLE)
    assert "fps" not in a and not a.get("fills")
    pg.keyboard.press("Escape")
    # the slide's page, from Design > Page colour
    _tab(pg, "design")
    pg.click("#bg-colour-btn")
    pg.wait_for_timeout(400)
    _press(pg, "Pattern")
    assert _slide(pg)["bgp"]["k"] == "pat"
    assert "bgp" not in _slide(pg, 1)
    assert pg.evaluate("document.querySelectorAll('#deck-stage .slide-paper')"
                       ".length") == 1
    _press(pg, "Picture")
    _pick(pg)
    left, right = _screen(pg, pg.evaluate(
        "(()=>{const r=document.querySelector('#deck-stage .slide')"
        ".getBoundingClientRect();return [[r.x+r.width*.02,r.y+r.height*.97],"
        "[r.x+r.width*.98,r.y+r.height*.97]]})()"))
    assert _near(left, RED) and _near(right, BLUE), (left, right)
    # the thumbnail has it too, and the next slide none
    pg.wait_for_timeout(700)
    minis = pg.evaluate(
        "[...document.querySelectorAll('.mini-diagram')].filter(n=>"
        "n.offsetParent).map(n=>/data:image/.test(n.style.backgroundImage))")
    assert minis == [True, False], minis
    pg.keyboard.press("Escape")
    _undo(pg, 2)
    assert "bgp" not in _slide(pg)
    assert pg.evaluate("document.querySelectorAll('#deck-stage .slide-paper')"
                       ".length") == 0


def test_blending(pg):
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(700)
    _select(pg, 0)
    _tab(pg, "style")
    pg.click("#fmt-blend")
    pg.wait_for_timeout(300)
    names = pg.evaluate("[...document.querySelectorAll('#fmt-blend-menu "
                        ".blend-mi')].map(b=>b.textContent)")
    assert names[:6] == ["Normal", "Multiply", "Screen", "Overlay", "Darken",
                         "Lighten"] and len(names) == 16
    pg.evaluate("[...document.querySelectorAll('.blend-mi')]"
                ".find(b=>b.textContent==='Multiply').click()")
    pg.wait_for_timeout(500)
    assert _annot(pg, 0, 1)["blend"] == "multiply"
    # cyan times the yellow page is green
    assert _near(_screen(pg, [_at(pg, 0)])[0], (0, 255, 0))
    # a text box's row has no room: its Blend is in Box style
    _select(pg, 1)
    _tab(pg, "style")
    assert pg.evaluate("document.querySelector('#fmt-blendwrap').hidden"
                       "||!document.querySelector('#fmt-blend').offsetParent")
    pg.evaluate("document.querySelector('#fmt-fillcol-btn').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("""()=>{const s=document.querySelector('.bx-blend select');
      s.value='difference';
      s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    pg.wait_for_timeout(500)
    assert _annot(pg, 1, 1)["blend"] == "difference"
    # magenta against yellow: |1-1|, |1-0|, |0-1|
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert _near(_screen(pg, [_at(pg, 1)])[0], (0, 255, 255))
    # over another object as over the page, and off again
    _undo(pg)
    assert "blend" not in _annot(pg, 1, 1)
    assert _near(_screen(pg, [_at(pg, 1)])[0], (255, 0, 255))
    _undo(pg)
    assert "blend" not in _annot(pg, 0, 1)
    assert not pg.evaluate("document.querySelector('#deck-stage .slide')"
                           ".classList.contains('has-blend')")


def test_a_picture_shows_its_blend_while_it_is_selected(pg):
    """Its picture is mixed inside its box, so its handles keep their own
    colours, and the box must not be a group with nothing under it."""
    _select(pg, IMAGE)
    _tab(pg, "style")
    pg.click("#fmt-blend")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('.blend-mi')]"
                ".find(b=>b.textContent==='Difference').click()")
    pg.wait_for_timeout(500)
    assert pg.evaluate("!!document.querySelector('.an-image.sel')")
    # red against the white page
    want = tuple(255 - v for v in RED)
    assert _near(_screen(pg, [_at(pg, IMAGE, 0.25, 0.7)])[0], want)


def test_blending_on_a_starboard_takes_in_the_board(pg):
    """The board's own colour is behind a frame that is moved and zoomed, so
    nothing of the board was under the object."""
    pg.evaluate("SemApp.deckChoose('board')")
    pg.wait_for_selector(".annot-layer .an-item")
    pg.wait_for_timeout(900)
    assert _near(_screen(pg, [_at(pg, 0)])[0], (0, 255, 0))


def test_filters_over_a_picture_that_is_never_changed(pg):
    _select(pg, IMAGE)
    _tab(pg, "style")
    pg.click("#fmt-pic")
    pg.wait_for_timeout(400)
    _slide_range(pg, "#fmt-pic-blur", 20)
    assert _annot(pg, IMAGE)["pfx"] == {"bl": 20}
    pg.wait_for_timeout(600)
    mid, far = _screen(pg, [_at(pg, IMAGE, .5, .5), _at(pg, IMAGE, .1, .5)])
    assert _near(far, RED, 20) and not _near(mid, RED, 40) \
        and not _near(mid, BLUE, 40), (mid, far)
    _slide_range(pg, "#fmt-pic-sharp", 60)
    assert _annot(pg, IMAGE)["pfx"] == {"bl": 20, "sh": 60}
    pg.evaluate("[...document.querySelectorAll('.pfx-duo')]"
                ".find(b=>b.title==='Black and white').click()")
    pg.wait_for_timeout(900)
    p = _annot(pg, IMAGE)["pfx"]
    assert p["du"] == ["#000000", "#ffffff"]
    grey = _screen(pg, [_at(pg, IMAGE, .05, .5)])[0]
    want = round(RED[0] * .2126 + RED[1] * .7152 + RED[2] * .0722)
    assert _near(grey, (want,) * 3, 20), grey
    assert _annot(pg, IMAGE)["src"] == PIC
    pg.evaluate("[...document.querySelectorAll('#fmt-pic-menu button')]"
                ".find(b=>/Reset/.test(b.innerText)).click()")
    pg.wait_for_timeout(500)
    assert "pfx" not in _annot(pg, IMAGE)
    assert _near(_screen(pg, [_at(pg, IMAGE, .1, .5)])[0], RED)
    # the menu is still open, and picking shuts it
    pg.evaluate("[...document.querySelectorAll('#fmt-pic-tc button')]"
                ".find(b=>/Pick/.test(b.innerText)).click()")
    pg.wait_for_timeout(250)
    assert pg.evaluate("!!document.querySelector('.pfx-picking')")
    pg.mouse.click(*_at(pg, IMAGE, .9, .5))
    pg.wait_for_timeout(900)
    p = _annot(pg, IMAGE)["pfx"]
    assert p == {"tc": "#2846dc", "tt": 10}
    assert not pg.evaluate("!!document.querySelector('.pfx-picking')")
    left, right = _screen(pg, [_at(pg, IMAGE, .1, .5), _at(pg, IMAGE, .9, .5)])
    assert _near(left, RED) and _near(right, (255, 255, 255)), (left, right)
    _undo(pg)
    assert "pfx" not in _annot(pg, IMAGE)
    _undo(pg)
    assert _annot(pg, IMAGE)["pfx"]["du"]
    # Escape calls picking off
    _select(pg, IMAGE)
    _tab(pg, "style")
    pg.click("#fmt-pic")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('#fmt-pic-tc button')]"
                ".find(b=>/Pick/.test(b.innerText)).click()")
    pg.wait_for_timeout(250)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert not pg.evaluate("!!document.querySelector('.pfx-picking')")
    assert "tc" not in _annot(pg, IMAGE)["pfx"]


def _set(pg, s, i, **kw):
    pg.evaluate("([s,i,o])=>Object.assign(SemApp.deckPres().slides[s]"
                ".annots[i],o)", [s, i, kw])


def test_the_files_have_them(pg):
    """A .pptx, an SVG and the pages a PDF is of."""
    fp = {"k": "pic", "src": PIC, "w": 200, "h": 100, "c": "#8238a0"}
    pat = {"k": "pat", "p": "wdUpDiag", "f": "#39a9c0", "b": "#102030"}
    _set(pg, 0, SQUARE, fp=fp)
    _set(pg, 0, STAR, fp=pat)
    _set(pg, 0, WORDS, fp=pat)
    _set(pg, 0, TABLE, fills=[["fp:p1", ""], ["", ""]], fps={"p1": fp})
    _set(pg, 0, IMAGE, pfx={"bl": 8})
    _set(pg, 1, 0, blend="multiply")
    pg.evaluate("f=>{SemApp.deckPres().slides[1].bgp=f;SemApp.deckGo(1);}", fp)
    pg.wait_for_timeout(700)
    # pages of a PDF
    got = pg.evaluate("""async()=>{const r=window.SemDeckPrintRoot();
      await new Promise(f=>setTimeout(f,1500));
      const p=[...r.querySelectorAll('.print-page')];
      const o=[p.length,p.map(x=>x.querySelectorAll('.slide-paper').length),
        p[1].querySelector('.slide').classList.contains('has-blend'),
        !!p[0].querySelector('svg pattern'),
        [...p[0].querySelectorAll('img')].some(m=>m.__pfx0)];
      r.remove();return o;}""")
    assert got == [2, [0, 1], True, True, True], got
    # an SVG: the star's pattern is scaled with the star
    svg = pg.evaluate("""async()=>{const was=URL.createObjectURL;let out='';
      URL.createObjectURL=b=>{b.text().then(t=>{if(/<svg/.test(t)) out=t;});
        return was.call(URL,b);};
      const c=HTMLAnchorElement.prototype.click;
      HTMLAnchorElement.prototype.click=function(){
        if(this.download){
          if(/^data:/.test(this.href)) out=decodeURIComponent(
            this.href.split(',').slice(1).join(','));
          return;}
        return c.apply(this,arguments);};
      SemApp.deckGo(0);
      await new Promise(f=>setTimeout(f,600));
      const b=[...document.querySelectorAll('button,[role=menuitem]')]
        .find(x=>/svg/i.test(x.id)&&/slide|pic/.test(x.id));
      if(b) b.click();
      for(let i=0;i<40&&!out&&!window.__sent.length;i++)
        await new Promise(f=>setTimeout(f,250));
      HTMLAnchorElement.prototype.click=c;URL.createObjectURL=was;
      return out||(window.__sent.length?atob(window.__sent.pop()):'');}""")
    if svg:
        assert "patternTransform=" in svg
    pg.evaluate("document.getElementById('mi-pptx').click()")
    for _ in range(60):
        if pg.evaluate("window.__sent.length"):
            break
        pg.evaluate("(()=>{const b=[...document.querySelectorAll('button')]"
                    ".find(x=>x.offsetParent&&"
                    "/^Export .pptx$/.test(x.innerText.trim()));"
                    "if(b) b.click();})()")
        pg.wait_for_timeout(500)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(
        pg.evaluate("window.__sent.pop()"))))
    one = z.read("ppt/slides/slide1.xml").decode()
    two = z.read("ppt/slides/slide2.xml").decode()
    assert one.count("<a:blipFill") >= 2 and one.count("<a:pattFill") == 2
    assert 'name="Blended"' in two and "<a:blipFill" in two.split("</p:bg>")[0]
    # the fills' picture once, and the blurred and the blended one drawn
    media = [z.read(n) for n in z.namelist() if n.startswith("ppt/media/")]
    own = base64.b64decode(PIC.split(",")[1])
    assert media.count(own) == 1 and len([m for m in media if m != own]) == 2
