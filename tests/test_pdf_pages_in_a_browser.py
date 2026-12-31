# ruff: noqa: F811
"""The pages of a PDF, as slides or as pictures, in a browser.

Driven with PDFs made here: the window (pages chosen by clicks, Shift and
a click, or typed numbers), slides after the slide on screen, a new
presentation the size of the pages, pictures on a slide, in a logbook's
text and on a board, a page as shapes (sharp at any size) and one that is
pixels, the words found by a search, in the alt text and in a .pptx, a
drop, 200 pages with the page still answering and Stop, a password, a file
that is not a PDF, and a machine with no network.

pdf.js is the pinned one: every test but the last skips where its address
cannot be reached. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import struct
import threading
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

BASE = re.search(r"PDF_BASE='([^']+)'",
                 assets.load("js/deck/62b-pdf-in.js")).group(1)


@pytest.fixture(scope="module")
def reached():
    try:
        with urllib.request.urlopen(BASE + "package.json", timeout=20) as r:
            assert r.status == 200
    except (OSError, AssertionError):
        pytest.skip("pdf.js cannot be reached")


PAD = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E80"
                    "2F0CA9FE6453697A")


def _rc4(key: bytes, data: bytes) -> bytes:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) & 255
        s[i], s[j] = s[j], s[i]
    out, i, j = bytearray(), 0, 0
    for b in data:
        i = (i + 1) & 255
        j = (j + s[i]) & 255
        s[i], s[j] = s[j], s[i]
        out.append(b ^ s[(s[i] + s[j]) & 255])
    return bytes(out)


def _pdf(pages: int = 3, w: int = 720, h: int = 405, word: str = "Slide",
         scan: bool = False, password: str = "") -> bytes:
    """A PDF of `pages`: a coloured page, a bar with words, a disc and a
    line; or one picture of noise; opened with `password` when it has one."""
    objs: list[bytes] = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
                         b"<< /Type /Font /Subtype /Type1 /BaseFont"
                         b" /Helvetica >>"]
    streams: dict[int, tuple[bytes, bytes]] = {}
    kids = []
    image = 0
    if scan:
        rnd = hashlib.shake_128(b"scan").digest(300 * 200 * 3)
        objs.append(b"")
        image = len(objs)
        streams[image] = (b"/Type /XObject /Subtype /Image /Width 300 "
                          b"/Height 200 /ColorSpace /DeviceRGB "
                          b"/BitsPerComponent 8", rnd)
    for i in range(pages):
        if scan:
            c = b"q %d 0 0 %d 0 0 cm /Im Do Q" % (w, h)
        else:
            c = (f"0.9 0.95 1 rg 0 0 {w} {h} re f 0.1 0.3 0.6 rg 40 {h - 110} "
                 f"{w - 80} 60 re f BT /F1 32 Tf 1 1 1 rg 60 {h - 92} Td "
                 f"({word} {i + 1}) Tj ET BT /F1 18 Tf 0 0 0 rg 60 {h - 160} "
                 f"Td (Albatross on page {i + 1}) Tj 0 -26 Td (A second "
                 f"line) Tj ET 2 w 0.8 0.2 0.1 RG 60 60 m {w - 60} 60 l S "
                 "1 0 0 rg 300 150 m 360 150 360 210 300 210 c 240 210 240 "
                 "150 300 150 c f").encode()
        objs.append(b"")
        ci = len(objs)
        streams[ci] = (b"", c)
        res = b"/XObject << /Im %d 0 R >>" % image if scan else \
            b"/Font << /F1 3 0 R >>"
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] "
                    b"/Contents %d 0 R /Resources << %s >> >>" % (
                        w, h, ci, res))
        kids.append(len(objs))
    objs[1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (
        pages, b" ".join(b"%d 0 R" % k for k in kids))
    tail, key = b"", b""
    if password:
        # RC4, 40 bits: the oldest of a PDF's locks, and the shortest
        fid, perm = b"0123456789abcdef", -4
        pw = (password.encode() + PAD)[:32]
        own = _rc4(hashlib.md5(pw).digest()[:5], pw)
        key = hashlib.md5(pw + own + struct.pack("<i", perm) + fid
                          ).digest()[:5]
        objs.append(b"<< /Filter /Standard /V 1 /R 2 /O <%s> /U <%s> /P %d >>"
                    % (own.hex().encode(), _rc4(key, PAD).hex().encode(),
                       perm))
        tail = b" /Encrypt %d 0 R /ID [<%s> <%s>]" % (
            len(objs), fid.hex().encode(), fid.hex().encode())
    for n, (head, data) in streams.items():
        if key:
            data = _rc4(hashlib.md5(key + struct.pack("<I", n)[:3] + b"\0\0"
                                    ).digest()[:10], data)
        objs[n - 1] = b"<< %s /Length %d >>\nstream\n%s\nendstream" % (
            head, len(data), data)
    out, off = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        off.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (n, o)
    at = len(out)
    return out + b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) \
        + b"".join(b"%010d 00000 n \n" % o for o in off) \
        + b"trailer << /Size %d /Root 1 0 R%s >>\nstartxref\n%d\n%%%%EOF" % (
            len(objs) + 1, tail, at)


@pytest.fixture
def open_deck(browser, tmp_path):
    made: list = []

    def go(slides=None, size=(1300, 820), block=False, **deck):
        d = tmp_path / f"p{len(made)}"
        d.mkdir()
        decks = as_presentations([{"name": "talk", "slides": slides, **deck}]
                                 ) if slides else []
        (d / _PROJECT_FILE).write_text(json.dumps({
            "presentations": decks, "open": [], "recent": []}),
            encoding="utf-8")
        st = _AppState(d)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(
            viewport={"width": size[0], "height": size[1]})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        if block:
            ctx.route("https://cdn.jsdelivr.net/**",
                      lambda rt: rt.fulfill(status=404, body=""))
        # an export is caught: never a file in the real Downloads folder
        ctx.route("**/api/export", lambda r: r.fulfill(
            status=200, body=json.dumps({"ok": True, "name": "x", "path": "x"}),
            headers={"Content-Type": "application/json"}))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
                  wait_until="load")
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        if slides:
            page.evaluate("SemApp.deckChoose('talk')")
            page.wait_for_selector(".annot-layer")
        page.wait_for_timeout(700)
        page.dir = d
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


def _deck():
    return [{"layout": "blank", "sid": f"s{i}", "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": t}]}
        for i, t in enumerate(("First", "Last"))]


def _give(pg, data: bytes, name="talk.pdf", wait=True):
    """the file handed to the page as a drop hands it over"""
    pg.evaluate("""([b,n]) => {const u=Uint8Array.from(atob(b),
      c=>c.charCodeAt(0));window.__ok=undefined;
      SemApp.deckImportPdf(new File([u],n,{type:'application/pdf'}))
        .then(x=>{window.__ok=x;});}""", [base64.b64encode(data).decode(),
                                          name])
    if wait:
        pg.wait_for_function("window.__ok!==undefined", timeout=40000)
        assert pg.evaluate("window.__ok"), _say(pg)
        pg.wait_for_timeout(700)


def _say(pg):
    return pg.evaluate("document.querySelector('.pdf-say').textContent")


def _to(pg, v):
    pg.evaluate("""v=>{const s=document.querySelector('.pdf-opts select');
      s.value=v;s.dispatchEvent(new Event('change'));}""", v)


def _tos(pg):
    return pg.evaluate("[...document.querySelectorAll('.pdf-opts option')]"
                       ".map(o=>o.textContent)")


def _go(pg, timeout=40000):
    pg.click("#pdfin-dlg .primary")
    pg.wait_for_function("document.getElementById('pdfin-dlg').hidden",
                         timeout=timeout)
    pg.wait_for_timeout(1200)


def _slides(pg):
    return pg.evaluate("SemApp.deckPres().slides.map(s=>(s.annots||[]).map("
                       "a=>a.k==='text'?a.text:a.name))")


def _on(pg):
    return pg.evaluate("[...document.querySelectorAll('.pdf-page.on')]"
                       ".map(b=>+b.dataset.n)")


def _page_click(pg, n, shift=False):
    p = pg.evaluate("""n=>{const b=document.querySelector(
      '.pdf-page[data-n="'+n+'"]');b.scrollIntoView({block:'nearest'});
      const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}
      """, n)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*p)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(150)


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def test_pages_are_chosen_and_are_slides_here(reached, open_deck):
    pg = open_deck(_deck())
    _give(pg, _pdf(6))
    assert pg.evaluate("document.querySelector('#pdfin-dlg .eq-t')"
                       ".textContent") == "Pages of “talk.pdf”"
    assert _on(pg) == [1, 2, 3, 4, 5, 6]
    # a picture of every page in view
    pg.wait_for_function("document.querySelectorAll('.pdf-page canvas')"
                         ".length===6", timeout=20000)
    _shot(pg, "pdf-window.png")
    # a click takes one out, Shift and a click those between
    _page_click(pg, 2)
    _page_click(pg, 4, shift=True)
    assert _on(pg) == [1, 5, 6]
    assert pg.evaluate("document.querySelector('.pdf-range input').value"
                       ) == "1, 5-6"
    assert pg.evaluate("document.querySelector('#pdfin-dlg .primary')"
                       ".textContent") == "Insert 3 pages"
    pg.evaluate("[...document.querySelectorAll('.pdf-bar button')]"
                ".find(b=>b.textContent==='None').click()")
    assert pg.evaluate("document.querySelector('#pdfin-dlg .primary')"
                       ".disabled")
    pg.evaluate("(i=>{i.focus();i.select()})"
                "(document.querySelector('.pdf-range input'))")
    pg.keyboard.type("2-3, 9")
    pg.wait_for_timeout(200)
    assert _on(pg) == [2, 3]                     # there is no page 9
    pg.evaluate("document.activeElement.blur()")
    assert pg.evaluate("document.querySelector('.pdf-range input').value"
                       ) == "2-3"
    assert _tos(pg) == ["New slides after this one", "Pictures on this slide",
                        "A new presentation"]
    _go(pg)
    assert _slides(pg) == [["First"], ["Slide 2"], ["Slide 3"], ["Last"]]
    a = pg.evaluate("SemApp.deckPres().slides[1].annots[0]")
    assert (a["x"], a["y"], a["w"], a["h"]) == (0, 0, 100, 100)
    assert a["alt"] == "Slide 2\nAlbatross on page 2\nA second line"
    assert a["fname"] == "talk.pdf, page 2" and a["lockar"] == 1
    # named in the strip by what is on it
    assert "Slide 2" in pg.evaluate(
        "document.getElementById('film-list')?document.getElementById("
        "'film-list').textContent:document.querySelector('.deck')"
        ".textContent")
    _shot(pg, "pdf-slides.png")
    # shapes and letters, sharp at any size, and what the page is
    svg = base64.b64decode(a["src"].split(",", 1)[1]).decode()
    assert svg.startswith("<svg ") and "<image" not in svg
    assert re.search('fill="#1a4[cd]99"', svg) and "<use " in svg
    assert len(a["src"]) < 80000
    # the slide sorter's search finds the words of the page
    pg.evaluate("document.getElementById('where-btn').click()")
    pg.wait_for_function("document.getElementById('ovw-find')")
    pg.evaluate("(i=>{i.value='albatross on page 3';i.dispatchEvent("
                "new Event('input'))})(document.getElementById('ovw-find'))")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[...document.querySelectorAll('.ovw-tile')].filter("
                       "t=>!t.hidden).map(t=>+t.dataset.i)") == [2]
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    # and one step takes the slides out
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(700)
    assert _slides(pg) == [["First"], ["Last"]]
    # the global Path2D is the browser's own again
    assert pg.evaluate("Function.prototype.toString.call(Path2D)"
                       ".indexOf('native code')>0")


def test_a_new_presentation_the_size_of_the_pages(reached, open_deck):
    pg = open_deck(_deck())
    _give(pg, _pdf(2, 595, 842, "Sheet"), "handout.pdf")
    _to(pg, "new")
    assert "210 × 297 mm, A4 portrait" in pg.evaluate(
        "document.querySelector('.pdf-check').textContent")
    assert pg.evaluate("document.querySelector('.pdf-check input').checked")
    _go(pg)
    assert pg.evaluate("[SemApp.deckState().name,SemApp.deckPres().page]"
                       ) == ["handout", "a4p"]
    assert _slides(pg) == [["Sheet 1"], ["Sheet 2"]]
    a = pg.evaluate("SemApp.deckPres().slides[0].annots[0]")
    assert (a["w"], a["h"]) == (100, 100)
    # not their size: whole, in the middle of an ordinary slide
    _give(pg, _pdf(1, 595, 842, "Sheet"), "again.pdf")
    _to(pg, "new")
    pg.click(".pdf-check input")
    _go(pg)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots[0]")
    assert a["h"] == 100 and 39 < a["w"] < 41 and 29 < a["x"] < 31
    assert pg.evaluate("SemApp.deckPres().slides[0].bg") == "#ffffff"


def test_from_home_they_are_a_new_presentation(reached, open_deck):
    pg = open_deck()
    _give(pg, _pdf(2))
    assert _tos(pg) == ["A new presentation"]
    _go(pg)
    assert _slides(pg) == [["Slide 1"], ["Slide 2"]]
    assert pg.evaluate("SemApp.deckPres().page") == "c254x142.9"


def test_pictures_on_a_slide_in_a_text_and_on_a_board(reached, open_deck):
    pg = open_deck(_deck())
    # Insert > Image has the door, which says where the pages go
    pg.evaluate("""b => {const u=Uint8Array.from(atob(b),
      c=>c.charCodeAt(0));window.showOpenFilePicker=async()=>[{getFile:
      async()=>new File([u],'talk.pdf',{type:'application/pdf'})}];
      document.getElementById('et-image').click();}""",
                base64.b64encode(_pdf(3)).decode())
    pg.wait_for_selector("#pic-src:not([hidden])")
    pg.click("#pic-src [data-src=pdf]")
    pg.wait_for_function("document.querySelectorAll('.pdf-page').length===3",
                         timeout=40000)
    assert pg.evaluate("document.querySelector('.pdf-opts select').value"
                       ) == "here"
    pg.wait_for_timeout(600)
    _go(pg)
    got = pg.evaluate("SemApp.deckPres().slides[0].annots.slice(1)")
    assert [a["name"] for a in got] == ["Slide 1", "Slide 2", "Slide 3"]
    assert all(a["x"] >= 0 and a["x"] + a["w"] <= 100 and a["y"] >= 0
               and a["y"] + a["h"] <= 100 for a in got)
    # a page alone is its own shape, large
    assert len({(a["x"], a["y"]) for a in got}) == 3
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(600)
    assert _slides(pg)[0] == ["First"]
    # a logbook: in line with the words, after the caret's line
    pg.evaluate("document.getElementById('pr-newlog').click()")
    pg.wait_for_timeout(1800)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    pg.wait_for_timeout(250)
    for _ in range(3):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
    pg.mouse.click(*pg.evaluate("""() => {const r=document.querySelector(
      '.lb-body.lb-live').getBoundingClientRect();return [r.left+40,r.top+10]}
      """))
    pg.wait_for_timeout(300)
    pg.keyboard.type("Before")
    pg.keyboard.press("Enter")
    pg.keyboard.type("After")
    pg.keyboard.press("ArrowUp")
    pg.wait_for_timeout(300)
    _give(pg, _pdf(2))
    assert _tos(pg) == ["Pictures in the text", "A new presentation"]
    _go(pg)
    paras = pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live "
                        ".lb-tx p')].map(p=>p.dataset.obj?'[page]':"
                        "p.textContent)")
    assert paras[:4] == ["Before", "[page]", "[page]", "After"]
    wraps = pg.evaluate("[].concat(...SemApp.deckPres().slides.map(s=>"
                        "s.annots.filter(a=>a.k==='image').map(a=>"
                        "[a.wrap,a.name])))")
    assert wraps == [["inline", "Slide 1"], ["inline", "Slide 2"]]
    _shot(pg, "pdf-logbook.png")
    # a board: beside one another
    pg.evaluate("document.getElementById('pr-newstar').click()")
    pg.wait_for_timeout(1800)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    pg.wait_for_timeout(250)
    for _ in range(3):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
    _give(pg, _pdf(2))
    assert _tos(pg) == ["Pictures on this board", "A new presentation"]
    _go(pg)
    got = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert [a["name"] for a in got] == ["Slide 1", "Slide 2"]
    assert got[1]["x"] >= got[0]["x"] + got[0]["w"]


def test_a_scan_is_pixels_and_a_pptx_has_both(reached, open_deck):
    pg = open_deck(_deck())
    _give(pg, _pdf(1, 600, 400, scan=True), "scan.pdf")
    _go(pg)
    a = pg.evaluate("SemApp.deckPres().slides[1].annots[0]")
    # no words: its name says which page it is
    assert a["name"] == "Page 1 of scan.pdf" == a["alt"]
    edge = pg.evaluate("""async s => {const im=new Image();im.src=s;
      await im.decode();return [im.naturalWidth,im.naturalHeight]}""", a["src"])
    assert re.match(r"data:image/(svg\+xml|png|jpeg)", a["src"])
    assert edge[0] >= 600 and abs(edge[0] / edge[1] - 1.5) < 0.01
    _give(pg, _pdf(1))
    _go(pg)
    data = base64.b64decode(pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "pdf.pptx").write_bytes(data)
    z = zipfile.ZipFile(io.BytesIO(data))
    x = "".join(z.read(n).decode() for n in z.namelist()
                if re.match(r"ppt/slides/slide\d+\.xml$", n))
    # (an SVG alone is a picture PowerPoint does not draw)
    assert 'descr="Slide 1&#10;Albatross on page 1&#10;' in x
    assert "svgBlip" in x
    kinds = {n.rsplit(".", 1)[1] for n in z.namelist() if "/media/" in n}
    assert "svg" in kinds and "png" in kinds


def test_dropped_on_the_page(reached, open_deck):
    pg = open_deck(_deck())
    pg.evaluate("""b => {const u=Uint8Array.from(atob(b),c=>c.charCodeAt(0));
      const d=new DataTransfer();
      ['dropped.pdf','second.pdf'].forEach(n=>d.items.add(
        new File([u],n,{type:'application/pdf'})));
      document.querySelector('.annot-layer').dispatchEvent(new DragEvent(
        'drop',{dataTransfer:d,bubbles:true,cancelable:true,
        clientX:700,clientY:400}));}""",
                base64.b64encode(_pdf(2)).decode())
    pg.wait_for_function("document.querySelectorAll('.pdf-page').length===2",
                         timeout=40000)
    assert "dropped.pdf" in pg.evaluate(
        "document.querySelector('#pdfin-dlg .eq-t').textContent")
    # (the toast is for a file nothing here opens)
    assert "cannot open" not in pg.evaluate(
        "document.getElementById('doc-toast').textContent")
    # two: the second is asked after the first
    assert pg.evaluate("[...document.querySelectorAll('#pdfin-dlg .aa-foot "
                       "button')].map(b=>b.textContent)") == [
                           "Skip", "Insert 2 pages"]
    pg.keyboard.press("Escape")
    pg.wait_for_function("/second.pdf/.test(document.querySelector("
                         "'#pdfin-dlg .eq-t').textContent)")
    pg.wait_for_function("document.querySelectorAll('.pdf-page').length===2",
                         timeout=20000)
    assert pg.evaluate("document.querySelector('#pdfin-dlg .aa-foot button')"
                       ".textContent") == "Cancel"
    # Escape leaves nothing behind
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('pdfin-dlg').hidden")
    assert _slides(pg) == [["First"], ["Last"]]


def test_a_path_is_read_by_the_app(reached, open_deck):
    pg = open_deck(_deck())
    (pg.dir / "by path.pdf").write_bytes(_pdf(2))
    pg.evaluate("document.getElementById('ot-open').click()")
    pg.wait_for_timeout(600)
    pg.evaluate("""p=>{const i=document.querySelector('#odlg-input');
      i.value=p;document.getElementById('odlg-go').click();}""",
                str(pg.dir / "by path.pdf"))
    pg.wait_for_function("document.querySelectorAll('.pdf-page').length===2",
                         timeout=40000)
    assert "by path.pdf" in pg.evaluate(
        "document.querySelector('#pdfin-dlg .eq-t').textContent")


def test_a_folder_lists_its_pdfs_after_the_rest(open_deck):
    pg = open_deck(_deck(), block=True)
    pg.evaluate("""() => {
      window.showDirectoryPicker=async()=>({kind:'directory',name:'talks',
        queryPermission:async()=>'granted',
        requestPermission:async()=>'granted',
        values:async function*(){
          for(const [n,at] of [['paper.pdf',9000],['Old talk.pptx',1000]])
            yield {kind:'file',name:n,getFile:async()=>
              new File(['x'],n,{lastModified:at})};}});
      SemApp.deckHub();}""")
    pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('presentation-hub-dirbtn').click()")
    pg.wait_for_function("document.querySelectorAll('#presentation-hub-dir "
                         ".presentation-hub-row').length===2")
    assert pg.evaluate("""[...document.querySelectorAll(
      '#presentation-hub-dir .presentation-hub-row')].map(r=>[
      r.querySelector('.presentation-hub-row-name').textContent,
      r.querySelector('.presentation-hub-row-kind').textContent])""") == [
          ["Old talk", "PowerPoint"], ["paper", "PDF"]]
    # (the first move in a page says that it moved by nothing)
    pg.mouse.move(5, 5)
    pg.hover("#presentation-hub-dir .presentation-hub-row:nth-child(2)")
    pg.wait_for_function("(document.querySelector('#presentation-hub-pv "
                         ".pv-note')||{textContent:''}).textContent.startsWith("
                         "'A PDF. Import brings in the pages you choose')")
    pg.click("#presentation-hub-dir .presentation-hub-row:nth-child(2)")
    pg.wait_for_function("document.querySelector('#pdfin-dlg .eq-t')&&"
                         "document.querySelector('#pdfin-dlg .eq-t')"
                         ".textContent==='Pages of “paper.pdf”'")
    assert pg.evaluate("document.getElementById('presentation-hub').hidden")
    pg.keyboard.press("Escape")


def test_two_hundred_pages_and_stop(reached, open_deck):
    pg = open_deck(_deck())
    _give(pg, _pdf(200), "long.pdf")
    # only the pages in view have pictures
    pg.wait_for_timeout(1500)
    assert pg.evaluate("document.querySelectorAll('.pdf-page canvas').length"
                       ) < 60
    pg.click("#pdfin-dlg .primary")
    pg.wait_for_function("document.querySelector('.pdf-prog').value>3",
                         timeout=30000)
    assert re.match(r"Drawing page \d+ \(\d+ of 200\)", _say(pg))
    # the page answers while it draws: no frame waits long
    worst = pg.evaluate("""() => new Promise(r=>{let m=0,n=0,
      l=performance.now();(function f(){const t=performance.now();
      m=Math.max(m,t-l);l=t;if(++n>60) r(m); else requestAnimationFrame(f);})();
      })""")
    assert worst < 900, worst
    pg.evaluate("[...document.querySelectorAll('#pdfin-dlg button')].find("
                "b=>b.textContent==='Stop').click()")
    pg.wait_for_timeout(1500)
    assert _say(pg) == "Stopped: no page was put in."
    assert not pg.evaluate("document.getElementById('pdfin-dlg').hidden")
    assert _slides(pg) == [["First"], ["Last"]]
    # and it can be asked again
    pg.evaluate("(i=>{i.focus();i.value='199-200';"
                "i.dispatchEvent(new Event('input'))})"
                "(document.querySelector('.pdf-range input'))")
    _go(pg)
    assert _slides(pg)[1:3] == [["Slide 199"], ["Slide 200"]]


def test_a_password_and_a_file_that_is_not_one(reached, open_deck):
    pg = open_deck(_deck())
    _give(pg, _pdf(1, word="Locked", password="open me"), "locked.pdf",
          wait=False)
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=40000)
    assert pg.evaluate("document.getElementById('ask-t').textContent"
                       ) == "This PDF has a password"
    assert pg.evaluate("document.querySelector('#ask-rows input').type"
                       ) == "password"
    pg.keyboard.type("wrong")
    pg.keyboard.press("Enter")
    pg.wait_for_function("/Wrong password. Try again/.test(document"
                         ".getElementById('ask-rows').textContent)",
                         timeout=20000)
    pg.evaluate("document.querySelector('#ask-rows input').focus()")
    pg.keyboard.type("open me")
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.querySelectorAll('.pdf-page').length===1",
                         timeout=20000)
    pg.wait_for_timeout(500)
    _go(pg)
    assert _slides(pg)[1] == ["Locked 1"]
    # given up: said
    _give(pg, _pdf(1, password="x"), "locked.pdf", wait=False)
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=20000)
    pg.keyboard.press("Escape")
    pg.wait_for_function("/has a password/.test(document.querySelector("
                         "'.pdf-say').textContent)", timeout=20000)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    _give(pg, b"not a pdf at all, only words", "odd.pdf", wait=False)
    pg.wait_for_function("/could not be read as a PDF/.test(document"
                         ".querySelector('.pdf-say').textContent)",
                         timeout=20000)
    assert pg.evaluate("document.querySelector('#pdfin-dlg .primary')"
                       ".hidden")


def test_with_no_network_it_says_so(open_deck):
    pg = open_deck(_deck(), block=True)
    _give(pg, _pdf(1), wait=False)
    pg.wait_for_function("window.__ok!==undefined", timeout=30000)
    assert _say(pg) == (
        "The PDF reader could not load. The first PDF needs an internet "
        "connection.")
    _shot(pg, "pdf-offline.png")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('pdfin-dlg').hidden")
    assert _slides(pg) == [["First"], ["Last"]]
