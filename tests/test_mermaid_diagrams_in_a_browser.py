# ruff: noqa: F811
"""A diagram typed as Mermaid text, in a browser.

Driven with a stand-in for the library, served where the pinned one is, so
the checks need no network and show what is asked of Mermaid: the window (the
text beside what it draws, a fault reported with its line marked, an example,
a double-click, Enter, Edit diagram), what the sealed frame hands back, the
colours of the slide each diagram is on, a logbook's Insert and its code
block, a starboard, a paste, every export, and a machine with no network. One
test at the end draws every kind with the library itself, where its address
can be reached.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import os
import re
import subprocess
import sys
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

URL = re.search(r"MMD_URL='([^']+)'", assets.load("js/app.js")).group(1)

#: what the stand-in draws is what a sealed picture must lose: a style
#: sheet, a script, handlers, a link, an outside picture, HTML, a shape
#: nobody sees and a number to fourteen places
FAKE = r"""window.mermaid={cfg:{},initialize:function(c){this.cfg=c;},
parse:function(t){
  if(/BAD/.test(t)){var e=new Error('Parse error on line 2:\n...');
    e.hash={loc:{first_line:2},text:'BAD',expected:[]};
    return Promise.reject(e);}
  if(/^hello/.test(t)) return Promise.reject(
    new Error('No diagram type detected matching given configuration'));
  return Promise.resolve(true);},
render:function(id,t){var v=this.cfg.themeVariables,w=t.length>60?400:200;
  return Promise.resolve({diagramType:'flowchart-v2',svg:
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' 100" '
  +'onload="parent.bad=1" style="background:red"><style>.n rect{fill:'
  +v.mainBkg+';stroke:'+v.nodeBorder+';stroke-width:2px}.e{fill:none;stroke:'
  +v.lineColor+'}</style><script>parent.bad=1<\/script>'
  +'<defs><marker id="ar" viewBox="0 0 6 6" refX="5" refY="3" orient="auto">'
  +'<path d="M0 0L5 3L0 6z" fill="'+v.arrowheadColor+'"/></marker></defs>'
  +'<g class="n"><rect x="10" y="20" width="80" height="40" '
  +'onclick="parent.bad=1"/></g>'
  +'<g class="n" style="display:none"><rect x="1" y="1" width="3" height="3"/></g>'
  +'<path class="e" d="M90,40L120.12345678901234,40" marker-end="url(#ar)"/>'
  +'<foreignObject x="110" y="20" width="90" height="60"><div '
  +'xmlns="http://www.w3.org/1999/xhtml" style="font:16px sans-serif;color:'
  +v.textColor+'">Two words<br/>more</div></foreignObject>'
  +'<a href="javascript:alert(1)"><text x="20" y="45" style="fill:'
  +v.nodeTextColor+';font-size:16px">'+t.split('\n')[0]+'</text></a>'
  +'<rect x="150" y="80" width="9" height="9" style="fill:#ff00ff"/>'
  +'<image href="https://example.com/a.png" width="5" height="5"/></svg>'});}};
"""
FLOW = "flowchart LR\n  A[Idea] --> B\n  style A fill:#ff00ff"


def _route(ctx, lib=FAKE):
    if lib is None:
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        return
    ctx.route("https://cdn.jsdelivr.net/**", lambda rt: rt.fulfill(
        status=200 if rt.request.url == URL else 404,
        body=lib if rt.request.url == URL else "",
        headers={"Access-Control-Allow-Origin": "*",
                 "Content-Type": "application/javascript"}))


@pytest.fixture
def open_deck(browser, tmp_path):
    made: list = []

    def go(slides, lib=FAKE, size=(1300, 820), **deck):
        d = tmp_path / f"p{len(made)}"
        d.mkdir()
        (d / _PROJECT_FILE).write_text(json.dumps({
            "presentations": as_presentations(
                [{"name": "talk", "slides": slides, **deck}]),
            "open": [], "recent": []}), encoding="utf-8")
        st = _AppState(d)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(
            viewport={"width": size[0], "height": size[1]})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        _route(ctx, lib)
        # an export is caught: never a file in the user's Downloads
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
        page.evaluate("SemApp.deckChoose('talk')")
        page.wait_for_selector(".annot-layer")
        page.wait_for_timeout(700)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


TITLE = {"k": "text", "x": 8, "y": 6, "w": 84, "text": "A title", "size": 6}


def _deck(**k):
    return [{"layout": "blank", "sid": "s0", "annots": [dict(TITLE)], **k},
            {"layout": "blank", "sid": "s1", "bg": "#ffffff",
             "annots": [dict(TITLE)]}]


def _a(pg, i=1, s=0):
    return pg.evaluate("([s,i])=>SemApp.deckPres().slides[s].annots[i]",
                       [s, i])


def _mid(pg, i=1):
    return pg.evaluate(
        "i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", i)


def _svg(src: str) -> str:
    return base64.b64decode(src.split(",", 1)[1]).decode("utf-8")


def _shown(pg, sel=".annot-layer .an-image img") -> str:
    return _svg(pg.evaluate("q=>document.querySelector(q).src", sel))


def _open(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=images]').click()")
    pg.wait_for_timeout(300)
    pg.click("#dc-diagram")
    pg.wait_for_timeout(300)
    pg.click(".dgm-mmd")
    _ready(pg)


def _ready(pg):
    pg.wait_for_function(
        "document.querySelector('.mmd-say')&&/Flowchart/.test("
        "document.querySelector('.mmd-say').textContent)")


def _type(pg, text):
    pg.evaluate("(t=>{t.focus();t.select()})"
                "(document.querySelector('.mmd-text'))")
    pg.keyboard.insert_text(text)
    pg.wait_for_timeout(900)


def _say(pg):
    return pg.evaluate("document.querySelector('.mmd-say').textContent")


def _hidden(pg):
    return pg.evaluate("document.getElementById('mmd-dlg').hidden")


def _put(pg, text=FLOW):
    _open(pg)
    _type(pg, text)
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(700)


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def test_typed_drawn_edited_and_undone(open_deck):
    pg = open_deck(_deck())
    _open(pg)
    # an example to begin with, drawn beside its text, its lines numbered
    assert pg.evaluate("document.querySelector('.mmd-text').value"
                       ).startswith("flowchart LR")
    assert pg.evaluate("document.querySelectorAll('.mmd-nums span').length") == 5
    assert pg.evaluate("document.activeElement.className") == "mmd-text"
    # a fault: in words, its line marked, the last good picture faint
    _type(pg, "flowchart LR\n  A BAD --> B")
    assert _say(pg) == "Line 2 could not be read, at “BAD”."
    assert pg.evaluate("document.querySelector('.mmd-nums .bad').textContent"
                       ) == "2"
    assert pg.evaluate("document.querySelector('.mmd-pv').classList"
                       ".contains('stale')")
    assert pg.evaluate("document.querySelector('#mmd-dlg .primary').disabled")
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(300)
    assert not _hidden(pg)
    _type(pg, "hello there")
    assert "Start with a diagram kind" in _say(pg)
    # Tab indents; an example takes the text's place and Ctrl+Z gives it back
    _type(pg, "flowchart TB")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Tab")
    pg.keyboard.insert_text("A --> B")
    pg.wait_for_timeout(600)
    mine = pg.evaluate("document.querySelector('.mmd-text').value")
    assert mine == "flowchart TB\n  A --> B"
    pg.click(".mmd-kinds button:nth-of-type(6)")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.querySelector('.mmd-text').value"
                       ).startswith("gantt\n")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.querySelector('.mmd-text').value") == mine
    _shot(pg, "mmd-window.png")
    # Escape leaves nothing behind
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert _hidden(pg) and pg.evaluate(
        "SemApp.deckPres().slides[0].annots.length") == 1

    _put(pg)
    a = _a(pg)
    assert (a["k"], a["name"], a["lockar"]) == ("image", "Flowchart", 1)
    assert a["mmd"]["t"] == FLOW and a["mmd"]["n"] == len(a["src"])
    # its own shape, in the middle, under a title
    assert abs(a["w"] / a["h"] - 2 * 9 / 16) < 0.01
    assert abs(a["x"] + a["w"] / 2 - 50) < 0.1 and a["y"] > 20
    # on the Object tab: where it came from, and the door to its text
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(400)
    assert "Mermaid text" in pg.evaluate(
        "document.getElementById('fmt-path').textContent")
    assert pg.evaluate("document.getElementById('fmt-mmd').offsetParent!==null")
    # a double-click opens the text
    pg.mouse.dblclick(*_mid(pg))
    _ready(pg)
    assert pg.evaluate("document.querySelector('.mmd-text').value") == FLOW
    assert pg.evaluate(
        "document.querySelector('#mmd-dlg .primary').textContent") == "Update"
    # twice as wide a drawing is twice as wide on the slide: its words are
    # the size they were
    longer = FLOW + "\n  B --> C[A longer diagram than it was]"
    _type(pg, longer)
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(700)
    b = _a(pg)
    assert b["mmd"]["t"] == longer and abs(b["w"] - 2 * a["w"]) < 0.1
    assert abs(b["h"] - a["h"]) < 0.1 and b["x"] + b["w"] <= 100.01
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert _a(pg)["mmd"]["t"] == FLOW
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.length") == 1
    pg.keyboard.press("Control+y")
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(500)
    assert _a(pg)["mmd"]["t"] == longer
    # Enter on it, the ribbon's button and the right-click menu are the same
    pg.mouse.click(*_mid(pg))
    pg.wait_for_timeout(300)
    pg.keyboard.press("Enter")
    _ready(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('fmt-mmd').click()")
    pg.wait_for_timeout(300)
    assert not _hidden(pg)
    pg.keyboard.press("Escape")
    pg.mouse.click(*_mid(pg), button="right")
    pg.wait_for_timeout(500)
    rows = pg.evaluate("[...document.querySelectorAll('button')].filter(b=>"
                       "b.offsetParent).map(b=>b.textContent.trim())")
    assert "Edit the diagram" in rows and "Text as a code box" in rows
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.textContent.trim()==='Text as a code box').click()")
    pg.wait_for_timeout(500)
    c = _a(pg, 2)
    assert (c["k"], c["lang"], c["text"]) == ("code", "mermaid", longer)


def test_what_the_frame_hands_back_is_shapes_and_words(open_deck):
    pg = open_deck(_deck())
    _put(pg)
    svg = _svg(_a(pg)["src"])
    for gone in ("<style", "<script", "onload", "onclick", "foreignObject",
                 "<a ", "javascript", "example.com", "<image", "class=",
                 "style=", "display", "background"):
        assert gone not in svg, gone
    assert pg.evaluate("window.bad===undefined")
    # the look a style sheet gave is on the shape itself
    assert 'fill="#16273a" stroke="#39a9c0" stroke-width="2"' in svg
    # HTML words are SVG's, a line each, where the browser put them
    at = {m[2]: (float(m[0]), float(m[1])) for m in re.findall(
        r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>(Two words|more)</text>', svg)}
    assert at.keys() == {"Two words", "more"}, svg
    assert all(abs(x - 110) < 0.5 for x, _ in at.values())
    assert 30 < at["Two words"][1] < 40 < at["more"][1] < 60
    # an arrowhead is named by its line, and numbers are kept to the hundredth
    m = re.search(r'marker-end="url\(#(m\d+)\)"', svg)
    assert m and f'<marker viewBox="0 0 6 6" refX="5" refY="3" orient="auto" ' \
        f'id="{m.group(1)}">' in svg
    assert "L120.12,40" in svg
    assert svg.count("<rect") == 2          # not the one nobody sees
    # the frame is out of the page's reach and of the network's
    f = pg.evaluate("""() => {const f=document.querySelector('.mmd-frame');
      return [f.getAttribute('sandbox'),f.srcdoc.match(/content="([^"]*)"/)[1],
        getComputedStyle(f).visibility]}""")
    assert f[0] == "allow-scripts" and f[2] == "hidden"
    assert f[1].startswith("default-src 'none'; script-src 'unsafe-inline'")


def test_it_wears_the_colours_of_the_slide_it_is_on(open_deck):
    pg = open_deck(_deck())
    _put(pg)
    src = _a(pg)["src"]
    assert pg.evaluate("document.querySelector('.annot-layer .an-image img')"
                       ".src") == src          # drawn in these colours
    # a theme chosen: the picture and its thumbnail, and nothing in the file
    pg.evaluate("""() => {SemApp.deckPres().tokens={c:{accent:'#c0392b',
      page:'#fdf6e3',surface:'#f5e6c8',ink:'#222222',quiet:'#776655'}};}""")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(400)
    pg.keyboard.press("PageUp")
    pg.wait_for_timeout(700)
    svg = _shown(pg)
    assert 'fill="#f5e6c8" stroke="#c0392b"' in svg and "#222222" in svg
    assert "#16273a" not in svg and "#39a9c0" not in svg
    assert 'fill="#ff00ff"' in svg             # the text's own colour
    assert _a(pg)["src"] == src and _a(pg)["mmd"]["n"] == len(src)
    _shot(pg, "mmd-theme.png")
    # on a white slide among dark ones, the white slide's boxes and words
    pg.evaluate("""() => {const p=SemApp.deckPres();delete p.tokens;
      p.slides[1].annots.push(JSON.parse(JSON.stringify(p.slides[0].annots[1])));}""")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(700)
    svg = _shown(pg)
    assert 'fill="#ffffff" stroke="#39a9c0"' in svg and "#1b2733" in svg
    assert "#16273a" not in svg


def test_a_diagram_of_text_alone_is_drawn_when_shown(open_deck):
    s = _deck()
    s[0]["annots"].append({"k": "image", "x": 20, "y": 30, "w": 40, "h": 40,
                           "mmd": {"t": FLOW}})
    pg = open_deck(s)
    pg.wait_for_function("SemApp.deckPres().slides[0].annots[1].src")
    a = _a(pg)
    assert a["mmd"]["t"] == FLOW and a["mmd"]["c"] and a["x"] == 20
    # (its own step of nothing: there is nothing to undo)
    assert pg.evaluate("document.getElementById('dc-undo').disabled")


def test_a_picture_put_in_its_place_is_not_the_text_any_more(open_deck):
    pg = open_deck(_deck())
    _put(pg)
    pg.evaluate("""() => {const a=SemApp.deckPres().slides[0].annots[1];
      a.src=a.src.slice(0,-8)+'AAAAAAAAAAAA';}""")
    pg.keyboard.press("PageDown")
    pg.keyboard.press("PageUp")
    pg.wait_for_timeout(500)
    pg.mouse.dblclick(*_mid(pg))
    pg.wait_for_timeout(500)
    assert _hidden(pg)
    assert pg.evaluate("document.getElementById('fmt-mmd').hidden")


def _paste(pg, txt):
    pg.evaluate("""t=>{document.activeElement&&document.activeElement.blur();
      const d=new DataTransfer();d.setData('text/plain',t);
      document.dispatchEvent(new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true}));}""", txt)
    pg.wait_for_timeout(1200)


def test_pasted_and_drawn_from_a_code_box(open_deck):
    pg = open_deck(_deck())
    _paste(pg, "```mermaid\n" + FLOW + "\n```")
    a = _a(pg)
    assert a["k"] == "image" and a["mmd"]["t"] == FLOW
    _paste(pg, "graph theory is a subject\nwith many results")
    assert _a(pg, 2)["k"] == "text"
    _paste(pg, "```python\nimport os\nprint(os.getcwd())\n```")
    assert (_a(pg, 3)["k"], _a(pg, 3)["lang"]) == ("code", "python")
    pg.evaluate("""t => {const s=SemApp.deckPres().slides[1];
      s.annots=[{k:'code',x:5,y:8,w:40,text:t,lang:'mermaid',oid:'ocode',
        anim:{type:'fade',order:0}}];}""", FLOW)
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    pg.mouse.click(*_mid(pg, 0))
    pg.wait_for_timeout(300)
    pg.mouse.click(*_mid(pg, 0), button="right")
    pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.textContent.trim()==='Draw as a diagram').click()")
    _ready(pg)
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(600)
    b = _a(pg, 0, 1)
    # in the code box's place, the same object with the same build
    assert (b["k"], b["oid"], b["anim"]) == (
        "image", "ocode", {"type": "fade", "order": 0})
    assert b["mmd"]["t"] == FLOW and abs(b["x"] - 5) < 0.1


def test_with_no_network_what_is_drawn_stays(open_deck):
    pg = open_deck(_deck())
    _put(pg)
    s = _deck()
    s[0]["annots"].append(_a(pg))
    off = open_deck(s, lib=None)
    assert 'stroke="#39a9c0"' in _shown(off)
    assert off.evaluate("(i=>i.complete&&i.naturalWidth)(document"
                        ".querySelector('.annot-layer .an-image img'))") == 200
    # its text is there to read; the drawing stands until there is a network
    off.mouse.dblclick(*_mid(off))
    off.wait_for_timeout(900)
    assert "could not be loaded" in _say(off)
    assert "diagrams already drawn keep their pictures" in _say(off)
    assert not off.evaluate("document.querySelector('.mmd-pv img').hidden")
    assert off.evaluate("document.querySelector('#mmd-dlg .primary').disabled")
    off.keyboard.press("Escape")
    off.wait_for_timeout(300)
    # text pasted is a code box
    _paste(off, FLOW)
    assert (_a(off, 2)["k"], _a(off, 2)["lang"]) == ("code", "mermaid")


def _pptx(pg) -> bytes:
    return base64.b64decode(pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))


def test_every_export_has_it(open_deck):
    pg = open_deck(_deck())
    _put(pg)
    # the thumbnail, a PDF and a standalone page: the SVG itself
    assert pg.evaluate("""() => {const r=window.SemDeckPrintRoot(),
      n=r&&r.querySelectorAll?r:document.getElementById('print-root');
      return [...n.querySelectorAll('.an-image img')].map(i=>i.src)}"""
                       ) == [_a(pg)["src"]]
    svg = pg.evaluate("""async () => (await window.SemDeckPicture({as:'svg'}))
      .blobs[0].text()""")
    # a slide's SVG has the diagram's shapes and words, not a picture of them
    assert "Two words" in svg and "#39a9c0" in svg and "<image" not in svg
    png = pg.evaluate("""async () => {
      const b=(await window.SemDeckPicture({as:'png'})).blobs[0];
      const im=await createImageBitmap(b),c=new OffscreenCanvas(im.width,im.height),
        x=c.getContext('2d');x.drawImage(im,0,0);
      const a=SemApp.deckPres().slides[0].annots[1];
      const p=x.getImageData((a.x+a.w*(155/200))/100*im.width,
        (a.y+a.h*.85)/100*im.height,1,1).data;return [p[0],p[1],p[2]]}""")
    assert png == [255, 0, 255]
    data = _pptx(pg)
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in z.namelist() if "/media/" in n]
    assert sorted(n.rsplit(".", 1)[1] for n in names) == ["png", "svg"]
    x = z.read("ppt/slides/slide1.xml").decode()
    assert "Mermaid text:&#10;flowchart LR&#10;" in x and "svgBlip" in x
    pic = [z.read(n) for n in names if n.endswith("png")][0]
    assert int.from_bytes(pic[16:20], "big") == 1600    # 200 units wide
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "mmd.pptx").write_bytes(data)
    # and in the show, building in as a picture does
    pg.evaluate("""() => {SemApp.deckPres().slides[0].annots[1].anim=
      {type:'fade',order:0};}""")
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1500)
    shown = "(e=>!!e&&getComputedStyle(e).opacity>0.5)(document.querySelector(" \
        "'.annot-layer .an-image'))"
    before = pg.evaluate(shown)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1200)
    assert not before and pg.evaluate(shown)
    assert 'stroke="#39a9c0"' in _shown(pg)


def _logbook(pg):
    pg.evaluate("document.getElementById('pr-newlog').click()")
    pg.wait_for_timeout(1800)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    pg.wait_for_timeout(250)
    for _ in range(3):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
    c = pg.evaluate("""() => {const r=document.querySelector('.lb-body.lb-live')
      .getBoundingClientRect();return [r.left+40,r.top+10];}""")
    pg.mouse.click(*c)
    pg.wait_for_timeout(300)


PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>p.getAttribute('data-obj')?'[picture]'
    :(p.getAttribute('data-st')||'')+':'+p.textContent.replace(/\\u00a0/g,' '))"""


def test_a_logbook_s_insert_and_its_code_block(open_deck):
    pg = open_deck(_deck())
    _logbook(pg)
    pg.keyboard.type("Before")
    pg.keyboard.press("Enter")
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=images]').click()")
    pg.wait_for_timeout(500)
    pg.click("#dc-diagram")
    _ready(pg)
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(1200)
    pg.keyboard.type("After")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    assert pg.evaluate(PARAS)[:3] == [":Before", "[picture]", ":After"]
    a = pg.evaluate("SemApp.deckPres().slides[0].annots.find(a=>a.mmd)")
    assert a["wrap"] == "inline"
    # a code block of Mermaid text becomes its diagram, in one step
    pg.keyboard.type("```mermaid")
    pg.keyboard.press("Enter")
    for i, ln in enumerate(("flowchart TB", "A --> B")):
        if i:
            pg.keyboard.press("Enter")
        pg.keyboard.type(ln)
    pg.wait_for_timeout(500)
    c = pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-live .lb-tx p[data-st=pre]')[1].getBoundingClientRect();
      return [p.left+30,p.top+p.height/2]}""")
    pg.mouse.click(*c)
    pg.wait_for_timeout(250)
    # Shift+right-click: a plain right-click on words is the browser's
    pg.keyboard.down("Shift")
    pg.mouse.click(*c, button="right")
    pg.keyboard.up("Shift")
    pg.wait_for_timeout(500)
    _shot(pg, "mmd-codeblock.png")
    pg.evaluate("[...document.querySelectorAll('#lb-menu button')].find(b=>"
                "b.textContent.trim()==='Draw as a diagram').click()")
    _ready(pg)
    assert pg.evaluate("document.querySelector('.mmd-text').value"
                       ) == "flowchart TB\nA --> B"
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(1200)
    assert pg.evaluate(PARAS)[:4] == [":Before", "[picture]", ":After",
                                      "[picture]"]
    _shot(pg, "mmd-logbook.png")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(900)
    assert pg.evaluate(PARAS)[2:5] == [":After", "pre:flowchart TB",
                                       "pre:A --> B"]
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(900)
    # the Word file: pictures, in the paper's colours, their text in the alt
    b64 = pg.evaluate("""async () => {let got='';
      SemApp.api=function(p,b){if(p!=='/api/export') return Promise.reject();
        got=b.b64;return Promise.resolve({name:'x',path:'x'});};
      document.getElementById('mi-docx').click();
      for(let i=0;i<60&&!got;i++) await new Promise(r=>setTimeout(r,150));
      return got;}""")
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))
    x = z.read("word/document.xml").decode()
    assert x.count("Mermaid text:&#10;flowchart") == 2
    pics = [z.read(n) for n in z.namelist() if "/media/" in n]
    assert len(pics) == 2
    assert int.from_bytes(pics[0][16:20], "big") == 1600
    dark = pg.evaluate("""async b => {const im=await createImageBitmap(
      await (await fetch('data:image/png;base64,'+b)).blob());
      const c=new OffscreenCanvas(im.width,im.height),x=c.getContext('2d');
      x.drawImage(im,0,0);
      return [...x.getImageData(im.width*.4,im.height*.3,1,1).data]}""",
                       base64.b64encode(pics[0]).decode())
    assert dark[:3] == [255, 255, 255] or dark[3] == 0   # white paper


def test_a_starboard_has_it(open_deck):
    pg = open_deck(_deck())
    pg.evaluate("document.getElementById('pr-newstar').click()")
    pg.wait_for_timeout(1800)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    pg.wait_for_timeout(250)
    for _ in range(3):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
    _put(pg)
    a = _a(pg, 0)
    assert a["mmd"]["t"] == FLOW
    pg.mouse.dblclick(*_mid(pg, 0))
    _ready(pg)
    assert pg.evaluate("document.querySelector('.mmd-text').value") == FLOW


NB = {"cells": [{"cell_type": "markdown", "metadata": {}, "source":
                 "# A notebook\n\nWords\n\n```mermaid\n" + FLOW + "\n```\n\n"
                 "and after\n\n```mermaid\nflowchart LR\n  BAD\n```\n\n"
                 "```python\n# not a heading\n```\n"}],
      "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def test_a_notebook_s_markdown_block_is_its_diagram(browser, tmp_path):
    (tmp_path / "nb.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    src = str(Path(assets.__file__).resolve().parents[2])
    subprocess.run([sys.executable, "-m", "junoview",
                    str(tmp_path / "nb.ipynb"), "-o",
                    str(tmp_path / "nb.html")], check=True,
                   env={**os.environ, "PYTHONPATH": src})

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(
        Quiet, directory=str(tmp_path)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    _route(ctx)
    pg = ctx.new_page()
    try:
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/nb.html")
        pg.wait_for_selector(".mmd-fig img")
        pg.wait_for_selector(".mmd-bad")
        assert pg.evaluate("document.querySelector('.mmd-bad').textContent"
                           ) == ("This is not drawn as a diagram. Line 2 "
                                 "could not be read.")
        shut = "document.querySelector('.md-fence').hidden"
        assert pg.evaluate(shut)
        assert pg.evaluate("document.querySelectorAll('.md-fence').length") == 3
        assert pg.evaluate("[...document.querySelectorAll('h1,h2,h3,h4')]"
                           ".every(h=>h.textContent.indexOf('not a')<0)")
        btn = "document.querySelector('.mmd-src')"
        assert pg.evaluate(btn + ".textContent") == "Show the text"
        pg.click(".mmd-src")
        assert not pg.evaluate(shut)
        assert pg.evaluate(btn + ".textContent") == "Hide the text"
        # the reader's theme, and the next one
        was = _shown(pg, ".mmd-fig img")
        pg.evaluate("SemTheme.applyScheme('paper')")
        pg.wait_for_timeout(900)
        now = _shown(pg, ".mmd-fig img")
        assert now != was and 'fill="#ff00ff"' in now
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


KINDS = {
    "flowchart-v2": "flowchart LR\n  A[Start] --> B{Is it dark?}\n  B -->|Yes|"
                    " C[Lamp<br/>on]\n  subgraph one [A group]\n    C --> "
                    "E([Round])\n  end\n  style C fill:#f9f",
    "sequence": "sequenceDiagram\n  autonumber\n  actor B as Bob\n  A->>+B: Hi"
                "\n  B-->>-A: Fine\n  Note over A,B: A note",
    "class": "classDiagram\n  Animal <|-- Duck\n  Animal : +int age\n"
             "  class Duck{\n    +swim()\n  }",
    "state": "stateDiagram-v2\n  [*] --> Still\n  state Moving {\n    a --> b"
             "\n  }\n  Still --> Moving\n  note right of Still : a note",
    "er": "erDiagram\n  A ||--o{ B : places\n  A {\n    string name\n  }",
    "gantt": "gantt\n  title A plan\n  dateFormat YYYY-MM-DD\n  section One\n"
             "  Task :a1, 2026-01-01, 30d\n  Crit :crit, 2026-01-12, 12d",
    "pie": "pie title Pets\n  \"Dogs\" : 386\n  \"Cats\" : 85",
    "mindmap": "mindmap\n  root((mindmap))\n    Origins\n      Long history",
    "timeline": "timeline\n  title History\n  2002 : LinkedIn\n  2004 : Google",
    "gitGraph": "gitGraph\n  commit\n  branch dev\n  commit\n  checkout main\n"
                "  merge dev",
    "quadrantChart": "quadrantChart\n  x-axis Low --> High\n  A: [0.3, 0.6]",
    "journey": "journey\n  title My day\n  section Work\n    Tea: 5: Me",
}


def test_every_kind_with_the_library_itself(open_deck):
    try:
        with urllib.request.urlopen(URL, timeout=20) as r:
            lib = r.read().decode("utf-8")
    except OSError:
        pytest.skip("the library's address cannot be reached")
    pg = open_deck(_deck(), lib=lib)
    for kind, text in KINDS.items():
        got = pg.evaluate("""([t,p]) => SemApp.mermaid.draw(t,p,'sans-serif')
          .then(r=>r,e=>({bad:e.say}))""", [text, {
            "page": "#0b141d", "ink": "#ffffff", "surface": "#16273a",
            "accent": "#39a9c0", "line": "#8aa0b0", "quiet": "#8aa0b0",
            "warm": "#ff6b57", "lift": "#f0a848",
            "series": ["#4fb3d9", "#f0a848", "#8fd18a", "#e07a9a", "#b39ddb",
                       "#f2d16b"]}])
        assert "bad" not in got, (kind, got)
        assert got["kind"].startswith(kind.split("-")[0]), (kind, got["kind"])
        svg = got["svg"]
        assert got["w"] > 50 and got["h"] > 50 and "<text" in svg
        assert not re.search(r"foreignObject|<style|<script|class=|"
                             r"dominant-baseline|NaN|undefined", svg), kind
        # nothing black on this dark page, and every colour accounted for
        # but the text's own
        named = {m[0] for m in got["marks"]}
        left = {c for c in re.findall(r"#[0-9a-f]{6}\b", svg)
                if c not in named}
        assert left <= {"#ff99ff", "#333333", "#666666", "#000000",
                        "#fff8dc"}, (kind, left)
        if kind != "journey":               # (its faces are drawn in black)
            assert "#000000" not in left, kind
    got = pg.evaluate("""p => SemApp.mermaid.draw('flowchart LR\\n  A[Start -->'
      +' B\\n  B --> C',p,'').then(()=>'',e=>[e.line,e.say])""", {
        "page": "#ffffff", "ink": "#000000", "series": ["#111111"]})
    assert got == [2, "Line 2 has a [ that is not closed"]
