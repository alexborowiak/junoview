"""A theme reaches everything, measured in Chromium.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``. The arithmetic and the source pins
are in test_a_theme_reaches_everything.py. This reads the computed colours,
because what a rule inherits or loses to can only be settled by a browser.

Slide half: one garish deck theme, and every object with no colour of its
own, read on the canvas, in the strip, in the print root (Export PDF and the
standalone HTML), in the presenter window and in the .pptx, under the Dark
app scheme and again under Light, which must change nothing on the slide.
Each slide is lit for its own page, whichever slide is current.

App half: under every scheme, the surfaces (the format bar's numbers, the
colour field, the toast, a dialog title, a chosen menu option, the rulers,
the Present menu's chosen row and others) read at 4.5:1 against what they
actually sit on.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"

THEME = {"page": "#200020", "surface": "#003300", "heading": "#ff00ff",
         "ink": "#00ff00", "accent": "#00ffff", "line": "#ffff00",
         "quiet": "#ff8800", "warm": "#ff0000", "lift": "#aa55ff",
         "calm": "#0088ff"}
# a markdown cell of the example notebook (its anchor is its cell id)
NOTE = "cell:83402c05"
SCHEMES = ("dark", "light", "ink", "paper", "forest", "forest-light",
           "forest-blue",
           "colourful", "contrast-dark", "warm", "navy", "purple", "dim",
           "contrast-light", "jupyter")


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def _project(root: Path) -> None:
    nb = root / NB.name
    nb.write_bytes(NB.read_bytes())
    stem = nb.stem
    body = [
        {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Untyped words",
         "size": 3},
        {"k": "table", "x": 5, "y": 20, "w": 40,
         "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"]]},
        {"k": "chart", "x": 52, "y": 20, "w": 44, "h": 40, "ct": "bar",
         "cats": ["a", "b"], "series": [{"name": "S1", "ys": [1, 3]},
                                        {"name": "S2", "ys": [2, 1]}]},
        {"k": "rect", "x": 5, "y": 65, "w": 15, "h": 15},
        {"k": "arrow", "x1": 25, "y1": 70, "x2": 45, "y2": 70},
        {"k": "cell", "x": 52, "y": 65, "w": 40, "h": 30,
         "ref": f"{stem}::coverage", "part": "output"},
    ]
    # a markdown cell as a note frame and as slide copy (an auto-note: what
    # Create slides and auto-built decks place)
    note = f"{stem}::{NOTE}"
    notes = [{"k": "cell", "x": 5, "y": 84, "w": 20, "h": 14, "ref": note,
              "part": "note"},
             {"k": "cell", "x": 28, "y": 84, "w": 20, "h": 14, "ref": note,
              "part": "note", "autoNote": 1}]
    themed = {"name": "probe", "tokens": {"c": dict(THEME)},
              # R10: a style set's face -- "Serif everywhere"
              "styles": {"body": {"font": "serif"}},
              # review 6: the furniture, with no colour picked
              "showNums": 1, "head": {"text": "Header words"},
              "foot": {"text": "Footer words"},
              "slides": [{"layout": "blank", "annots": body + notes[1:],
                          "sid": "a", "border": {"w": 4}},
                         {"layout": "blank", "bg": "#ffffff", "sid": "b",
                          "annots": body[:2]},
                         {"layout": "blank", "mast": "m1", "sid": "c",
                          "annots": body[:2]}],
              "masters": {"m1": {"name": "White", "bg": "#ffffff"}}}
    # review 5: the table looks on a slide with its own white page
    looks = [{"k": "table", "x": 4 + 32 * i, "y": 20, "w": 28,
              "tstyle": t, "band": 1, "thead": 1,
              "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"],
                       ["gamma", "3"]]}
             for i, t in enumerate(("soft", "accent", "ink"))]
    plain = {"name": "plain",
             "slides": [{"layout": "title", "title": "Plain deck",
                         "sub": "default theme", "sid": "p0"},
                        {"layout": "blank", "annots": body + notes,
                         "sid": "p1"},
                        {"layout": "blank", "bg": "#ffffff", "sid": "p2",
                         "annots": looks + [dict(body[3])]}]}
    decks = as_presentations([themed, plain])
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [str(nb)], "recent": [str(nb)]},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def app(browser, tmp_path):
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url, "tmp": tmp_path}
    finally:
        srv.shutdown()
        srv.server_close()


def _page(app, scheme="dark", w=1366, h=657):
    ctx = app["b"].new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');localStorage.setItem('jv-mini-pin','1');"
        f"localStorage.setItem('plotline-scheme','{scheme}');}}catch(e){{}}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    pg.add_style_tag(content="*,*::before,*::after{transition:none!important;"
                     "animation:none!important}")
    return ctx, pg, errs


def _open(pg, name):
    # the editor loads on first use (app.js jvDeck)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("!!(window.SemApp&&SemApp.deckChoose)")
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_function(
        "document.body.classList.contains('slide-editing')")
    pg.wait_for_timeout(900)


def _goto(pg, i):
    pg.evaluate("i=>{const r=document.querySelector("
                "'#film-list .film-row[data-idx=\"'+i+'\"]');"
                "(r.querySelector('.mini-diagram')||r).click();}", i)
    pg.wait_for_timeout(400)


# (a box's fill is painted through color-mix for its background opacity, so
# Chromium reports color(srgb r g b) in 0..1, which is the same colour)
HEX = r"""(c)=>{const s=String(c||''),f=s.match(/color\(srgb ([^)]+)\)/);
  if(f){const u=f[1].split(/[ \/]+/).filter(Boolean).map(Number);
    return '#'+u.slice(0,3).map(x=>Math.round(x*255).toString(16)
      .padStart(2,'0')).join('');}
  const m=s.match(/rgba?\(([^)]+)\)/);
  if(!m) return c;const v=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
  return '#'+v.slice(0,3).map(x=>Math.round(x).toString(16)
    .padStart(2,'0')).join('');}"""

# the colours of the things on one picture of a slide that have none of
# their own: the untyped words, a table's words and rules, a shape's
# edge, an arrow, a chart's first series and its labels
READ = r"""(el)=>{const hex=__HEX__;
  const cs=(q,p)=>{const e=el.querySelector(q);
    return e?hex(getComputedStyle(e)[p]):null;};
  const at=(q,a)=>{const e=el.querySelector(q);return e?e.getAttribute(a):null;};
  return {page:hex(getComputedStyle(el).backgroundColor),
    lit:el.classList.contains('page-light'),
    words:cs('.an-text .an-tx','color'),
    td:cs('.an-tbl td','color'),rule:cs('.an-tbl td','borderTopColor'),
    rect:cs('.an-rect','borderTopColor'),
    arrow:cs('.an-arrow-line','stroke'),
    series:at('.an-chart rect[fill]:not([fill="none"])','fill'),
    label:at('.an-chart text','fill'),
    tdFont:(el.querySelector('.an-tbl td')?getComputedStyle(
      el.querySelector('.an-tbl td')).fontFamily:'').split(',')[0],
    chartFont:(el.querySelector('.an-chart text')?getComputedStyle(
      el.querySelector('.an-chart text')).fontFamily:'').split(',')[0],
    stream:cs('.an-cell pre.result,.an-cell pre.stream','backgroundColor'),
    streamInk:cs('.an-cell pre.result,.an-cell pre.stream','color'),
    note:cs('.an-cell:not(.an-auto-note) .note p','color'),
    auto:cs('.an-auto-note .note p','color'),
    pageno:cs('.slide-pageno','color'),head:cs('.slide-head','color'),
    foot:cs('.slide-foot','color'),
    border:el.style.boxShadow||getComputedStyle(el).boxShadow,
    cells:[...el.querySelectorAll('.an-tbl td,.an-tbl th')].map(e=>
      [hex(getComputedStyle(e).backgroundColor),
       hex(getComputedStyle(e).color),
       !/^rgba\(.*,\s*0\)$/.test(getComputedStyle(e).backgroundColor)])};}""".replace(
    "__HEX__", HEX)

MINI = r"""()=>{const hex=__HEX__;
  return [...document.querySelectorAll('#film-list .film-row .mini-diagram')]
   .map(m=>{const t=m.querySelector('.mini-tx');
     const td=m.querySelector('.mini-tbl td');
     const sh=m.querySelector('.mini-it.is-shape path');
     const cell=m.querySelector('.mini-it.is-cell');
     const pre=m.querySelector('.mini-it.is-cell pre.stream,'
       +'.mini-it.is-cell pre.result');
     const np=m.querySelector('.an-cell:not(.an-auto-note) .note p');
     return {lit:m.classList.contains('page-light'),
       words:t?hex(getComputedStyle(t).color):null,
       td:td?hex(getComputedStyle(td).color):null,
       rule:td?hex(getComputedStyle(td).borderTopColor):null,
       shape:sh?sh.getAttribute('stroke'):null,
       edge:cell?getComputedStyle(cell).borderTopStyle:null,
       pre:pre?[hex(getComputedStyle(pre).backgroundColor),
                hex(getComputedStyle(pre).color)]:null,
       note:np?hex(getComputedStyle(np).color):null};});}""".replace(
    "__HEX__", HEX)


def _ratio(a: str, b: str) -> float:
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
             for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def _pptx(ctx, pg):
    ctx.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate(r"""async ()=>{
      const pr=window.SemDeckPptx();
      for(let k=0;k<40;k++){
        await new Promise(r=>setTimeout(r,250));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b){b.click();break;}
      }
      const r=await pr; if(!r||!r.blob) return null;
      const buf=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s);}""")
    assert b64, "the .pptx was not produced"
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))


def _theme_on_canvas(pg):
    _goto(pg, 0)
    return pg.evaluate(READ, pg.query_selector("#deck-stage .slide"))


def test_every_picture_of_a_themed_slide_wears_the_theme(app):
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "probe")
    ink, line = THEME["ink"], THEME["line"]
    c = _theme_on_canvas(pg)
    # R1/R8: the table and the colourless strokes are the theme's
    assert (c["words"], c["td"], c["rule"]) == (ink, ink, line), c
    assert (c["rect"], c["arrow"]) == (line, line), c
    # R3: the chart's series are the deck's palette, its words the deck's
    assert c["series"] == THEME["accent"], c
    assert c["label"] == THEME["quiet"], c
    # R10: a table and a chart's words wear the deck's body face
    assert "Serif" in c["tdFont"] and "Serif" in c["chartFont"], c
    # review 1: a markdown cell placed as slide copy is Body text (the
    # reader's dark note rule outranked it: #c4d0da under every theme)
    assert c["auto"] == ink, c
    # review 6: the number, header and footer are the deck's Quiet;
    # review 9: a border made with no colour is the deck's Accent
    quiet = THEME["quiet"]
    assert (c["pageno"], c["head"], c["foot"]) == (quiet, quiet, quiet), c
    assert "rgb(0, 255, 255)" in c["border"], c

    # R5/R6: each thumbnail is the slide's scale model, lit for its page
    # -- whichever slide is current
    for cur in (0, 1):
        _goto(pg, cur)
        m = pg.evaluate(MINI)
        assert [x["lit"] for x in m] == [False, True, True], (cur, m)
        assert m[0]["words"] == ink and m[0]["td"] == ink, m
        assert m[0]["rule"] == line and m[0]["shape"] == line, m
        # review 12: a frame's edge is valid in a thumbnail too
        assert m[0]["edge"] == "solid", m

    # ...and in a preview outside the editor (the library, the sorter),
    # where no .slide declares the deck's accent
    pg.evaluate("""(()=>{const h=document.createElement('div');
      h.id='t626-pv';h.style.cssText='position:fixed;left:0;top:0;'
        +'width:400px;height:600px;overflow:auto;z-index:99999';
      document.body.appendChild(h);SemApp.deckPreview(h,'probe',{w:380});
      })()""")
    pg.wait_for_timeout(900)
    edges = pg.evaluate("[...document.querySelectorAll('#t626-pv "
                        ".mini-it.is-cell')].map(c=>[getComputedStyle(c)"
                        ".borderTopStyle,getComputedStyle(c)"
                        ".borderTopWidth])")
    pg.evaluate("document.getElementById('t626-pv').remove()")
    assert edges and all(e[0] == "solid" and e[1] != "0px"
                         for e in edges), edges

    # R7: print root (Export PDF, the standalone HTML): each page's own
    # background, the master's included, and lit for it
    pg.evaluate("window.SemDeckPrintRoot()")
    pg.wait_for_timeout(900)
    pages = pg.evaluate("[...document.querySelectorAll('#print-root "
                        ".print-page .slide')].length")
    assert pages == 3
    got = [pg.evaluate(READ, e) for e in
           pg.query_selector_all("#print-root .print-page .slide")]
    pg.evaluate("document.getElementById('print-root').remove()")
    assert [g["page"] for g in got] == [THEME["page"], "#ffffff",
                                         "#ffffff"], got
    assert [g["lit"] for g in got] == [False, True, True], got
    assert got[0]["td"] == ink and got[0]["rule"] == line, got[0]
    assert got[0]["series"] == THEME["accent"], got[0]
    assert got[0]["auto"] == ink, got[0]
    assert [got[0][k] for k in ("pageno", "head", "foot")] == [quiet] * 3
    assert "rgb(0, 255, 255)" in got[0]["border"], got[0]

    # R4: the .pptx says what the canvas says
    z = _pptx(ctx, pg)
    x1 = z.read("ppt/slides/slide1.xml").decode("utf-8")
    cols = set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', x1))
    assert "FFFFFF" not in cols and "FF6B57" not in cols, cols
    assert {"00FF00", "FFFF00", "00FFFF"} <= cols, cols   # + the border
    assert "39A9C0" not in cols, cols
    chart = z.read("ppt/charts/chart1.xml").decode("utf-8")
    ccols = set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', chart))
    assert {"00FFFF", "FF0000"} <= ccols and "4FB3D9" not in ccols, ccols
    assert not errs, errs
    ctx.close()


def test_the_presenter_lights_each_slide_for_its_own_page(app):
    """R7: the presenter's buildSlideNode painted the slide's page and
    never lit it -- white words on the white slide."""
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "probe")
    _goto(pg, 1)
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with ctx.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(1500)
    el = w.query_selector("#jvp-now .slide")
    got = w.evaluate(READ, el)
    assert got["page"] == "#ffffff" and got["lit"], got
    assert got["td"] == THEME["ink"] and got["rule"] == THEME["line"], got
    w.close()
    assert not errs, errs
    ctx.close()


def test_the_app_scheme_stops_at_the_slide_s_edge(app):
    """R2/F04: the same untouched deck under Dark and under Light. The
    slide, its thumbnails and its output frame are the deck's whatever
    the editor wears -- a table went #16202b on the navy slide, the
    output frame an #eef2f6 box, the strip's words dark on dark."""
    looks = {}
    for scheme in ("dark", "light", "warm", "colourful"):
        ctx, pg, errs = _page(app, scheme)
        _open(pg, "plain")
        _goto(pg, 1)
        c = pg.evaluate(READ, pg.query_selector("#deck-stage .slide"))
        m = pg.evaluate(MINI)
        _goto(pg, 2)
        white = pg.evaluate(READ, pg.query_selector("#deck-stage .slide"))
        _goto(pg, 0)
        eyebrow = pg.evaluate(
            "(()=>{const e=document.querySelector('#deck-stage .slide "
            ".ttl-eyebrow');return e?getComputedStyle(e).color:null})()")
        looks[scheme] = (c, m, eyebrow, white)
        assert not errs, errs
        ctx.close()
    base = looks["dark"]
    assert base[0]["td"] == "#ffffff" and base[0]["stream"] == "#0b141d"
    # review 1: a note frame's words are its paper's ink, and slide copy
    # is the deck's Body text -- in the Dark scheme too (the reader's
    # #c4d0da on the frame's white paper, 1.5:1)
    assert base[0]["note"] == "#33414f" and base[0]["auto"] == "#ffffff"
    # review 4: a thumbnail's printout is the dark page's -- under the
    # light schemes it was #dbe6ee on #eef2f6, 1.15:1
    assert base[1][1]["pre"] == ["#0b141d", "#c4d0da"], base[1]
    assert base[1][1]["note"] == "#33414f", base[1]
    for scheme, got in looks.items():
        assert got == base, (scheme, got, base)
    # review 5: on a slide with its own white page, every look's header
    # and bands are mixed against that page and read under its words
    page = base[3]["page"]
    assert page == "#ffffff"
    for bg, ink, opaque in base[3]["cells"]:
        r = _ratio(bg if opaque else page, ink)
        assert r >= 4.5, (bg, ink, r)


# the app surfaces checked for contrast, built as the editor builds them,
# each inside the face it sits on
PROBES = r"""(()=>{
  const deck=document.getElementById('deck');
  const host=document.createElement('div');host.id='t626-probes';
  const F='style="background:var(--chrome-2)"';
  host.innerHTML=`
   <div class="fmt-bar" ${F}><input class="fmt-num" value="39"></div>
   <div class="color-pop" ${F}><input class="cp-in" value="#39a9c0"></div>
   <div class="canvas-menu" ${F}><input class="ff-in" value="#ffffff"></div>
   <div class="deck-toast" style="position:static">Slide copied</div>
   <div class="aa-box" ${F}><div class="aa-head">
     <span class="eq-t">Equation</span></div></div>
   <div class="sh-menu" ${F}><button class="sh-opt" aria-pressed="true">
     Auto</button><button class="sh-opt">Thin</button></div>
   <div ${F}><span class="li-lab">Tight</span>
     <span class="rv-cat-nm">Print readiness</span>
     <span class="rv-cat-n">clear</span><span class="dg-size">39 pt</span>
   </div>
   <div class="citepane" ${F}>
     <button class="ct-btn on">[1] numbered</button></div>
   <div class="ruler" style="position:static">
     <span class="rlab" style="position:static">25</span></div>
   <div class="dc-menu" id="play-menu" ${F}>
     <button class="dbtn dc-mi" aria-pressed="true">Every slide</button>
   </div>
   <button class="dbtn primary">Present</button>
   <select class="etm dh-vssel"><option>compare</option></select>`;
  deck.appendChild(host);return 1;})()"""

MEASURE = r"""(()=>{
  function rgba(c){c=String(c);
    let m=c.match(/^color\(srgb ([^)]+)\)/);
    if(m){const v=m[1].split(/[ \/]+/).filter(Boolean).map(Number);
      return [v[0]*255,v[1]*255,v[2]*255,v.length>3?v[3]:1];}
    m=c.match(/rgba?\(([^)]+)\)/);if(!m)return [0,0,0,0];
    const v=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return [v[0],v[1],v[2],v.length>3?v[3]:1];}
  function over(f,b){const a=f[3];
    return [0,1,2].map(i=>f[i]*a+b[i]*(1-a)).concat(1);}
  function face(el){const stack=[];
    for(let e=el;e;e=e.parentElement){
      const c=rgba(getComputedStyle(e).backgroundColor);
      if(c&&c[3]>0){stack.push(c);if(c[3]>=1)break;}}
    let b=[255,255,255,1];
    for(let i=stack.length-1;i>=0;i--) b=over(stack[i],b);
    return b;}
  function lum(c){return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]);
    function f(x){x/=255;
      return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4);}}
  const out={};
  document.querySelectorAll('#t626-probes input,#t626-probes button,'
   +'#t626-probes span,#t626-probes select,#t626-probes .deck-toast').forEach((el,i)=>{
    const b=face(el),f=over(rgba(getComputedStyle(el).color),b);
    const r=(Math.max(lum(f),lum(b))+0.05)/(Math.min(lum(f),lum(b))+0.05);
    out[i+':'+el.tagName.toLowerCase()+'.'+el.className]=Math.round(r*100)/100;});
  return out;})()"""


def test_the_editor_s_own_surfaces_read_in_every_scheme(app):
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "plain")
    pg.evaluate(PROBES)
    bad = []
    for scheme in SCHEMES:
        pg.evaluate("id=>window.SemTheme.applyScheme(id)", scheme)
        pg.wait_for_timeout(120)
        for what, r in pg.evaluate(MEASURE).items():
            if r < 4.5:
                bad.append(f"{scheme:14} {r:5.2f}:1 {what}")
    assert not bad, "\n".join(bad)
    assert not errs, errs
    ctx.close()


def test_a_saved_scheme_is_on_before_anything_paints(app):
    """F20: the first paint already wears the saved scheme -- the class is
    on <body> before the first element after it is parsed."""
    ctx = app["b"].new_context(viewport={"width": 1366, "height": 657})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-scheme','warm');}catch(e){}"
        "document.addEventListener('readystatechange',function(){},true);"
        "new MutationObserver(function(rs,o){var t=document.getElementById"
        "('apptop');if(t&&!window.__t626){window.__t626=document.body"
        ".className;o.disconnect();}}).observe(document,{childList:true,"
        "subtree:true});")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    pg.goto(app["url"], wait_until="load")
    first = pg.evaluate("window.__t626")
    assert first and "th-warm" in first.split() and "light" in first.split()
    ctx.close()


def test_the_reader_does_not_keep_the_editor_s_zone(app):
    """F19: in Colourful the reader took the hue of the editor tab used
    last; with the editor shut, body wears no zone."""
    ctx, pg, errs = _page(app, "colourful")
    before = pg.evaluate("document.body.getAttribute('data-theme-zone')")
    _open(pg, "plain")
    pg.click("#rbn-tab-view")
    pg.wait_for_timeout(300)
    pg.evaluate("SemApp.deckClose()")
    pg.wait_for_timeout(500)
    after = pg.evaluate("document.body.getAttribute('data-theme-zone')")
    assert before is None and after is None, (before, after)
    assert not errs, errs
    ctx.close()


def test_a_colour_theme_keeps_the_colours_picked_by_hand(app):
    """Review 2: Style sets > Colour themes re-stamped every styled box
    from its style -- a Heading 1 coloured red and a Body box given an
    amber fill came out Business navy and Business grey, while an
    untyped box beside them kept its colour. Applied through the real
    theme card."""
    ctx, pg, errs = _page(app, "dark")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("!!window.SemDeckImport")
    pg.evaluate("t=>window.SemDeckImport(t,false)", json.dumps({
        "name": "hand", "slides": [{"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 60, "text": "Red heading",
             "style": "h1"},
            {"k": "text", "x": 5, "y": 30, "w": 40, "text": "Amber box",
             "style": "body"},
            {"k": "text", "x": 5, "y": 60, "w": 40, "text": "Plain words",
             "style": "body"}]}]}))
    pg.wait_for_function("document.body.classList.contains('slide-editing')")
    pg.wait_for_timeout(600)
    # the picks, with the format bar's own swatches
    for idx, sel in ((0, '#et-fmt .sw:not(.swbg)[data-c="#e5484d"]'),
                     (1, '#et-fmt .sw.swbg[data-c="#f0a848"]')):
        box = pg.locator(f'#deck-stage .slide .an-item[data-idx="{idx}"]'
                         ).first.bounding_box()
        pg.mouse.click(box["x"] + box["width"] / 2,
                       box["y"] + box["height"] / 2)
        pg.wait_for_timeout(300)
        assert pg.evaluate("s=>{const b=document.querySelector(s);"
                           "if(!b) return false;b.click();return true}",
                           sel), sel
        pg.wait_for_timeout(300)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
    pg.evaluate("window.SemDeckStyleSets()")
    pg.wait_for_selector("#ss-cgrid .ss-theme")
    assert pg.evaluate("""l=>{const c=[...document.querySelectorAll(
        '#ss-cgrid .ss-theme')].find(c=>c.querySelector('.ss-name')
        .firstChild.textContent.trim()===l);if(!c) return false;
        c.click();return true}""", "Business")
    pg.wait_for_timeout(600)
    got = pg.evaluate("""(()=>{const hex=__HEX__;
      const it=i=>document.querySelector('#deck-stage .slide '
        +'.an-item[data-idx="'+i+'"]');
      const tx=i=>it(i).querySelector('.an-tx')||it(i);
      return [0,1,2].map(i=>[hex(getComputedStyle(tx(i)).color),
        hex(getComputedStyle(it(i)).backgroundColor)]);})()""".replace(
        "__HEX__", HEX))
    (h_ink, h_bg), (b_ink, b_bg), (p_ink, p_bg) = got
    assert h_ink == "#e5484d", got           # the author's red heading
    assert b_bg == "#f0a848", got            # the author's amber fill
    # ...and the theme still landed on everything else
    assert p_bg == h_bg != "#f0a848" and p_ink != "#ffffff", got
    assert not errs, errs
    ctx.close()


# the selection outline and the resize grip against the slide under
# them, and the grip's ring (it must part the grip from the page)
MARKS = r"""()=>{const hex=__HEX__;
  const sl=document.querySelector('#deck-stage .slide');
  const it=sl.querySelector('.an-item.sel'),rz=it.querySelector('.an-resize');
  return {page:hex(getComputedStyle(sl).backgroundColor),
    outline:hex(getComputedStyle(it).outlineColor),
    grip:hex(getComputedStyle(rz).backgroundColor),
    ring:hex(getComputedStyle(rz).borderTopColor)};}""".replace("__HEX__", HEX)


def test_the_editor_s_marks_read_on_every_page_in_every_scheme(app):
    """Review 10: inside a slide the chrome palette is the PAGE's, so a
    Light-scheme grip's ring went navy on the navy slide and the light
    schemes' dark accent drew the selection at 2.6:1 there; the mirror,
    a dark scheme's pale accent on a white slide, was 1.5-2.3:1."""
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "plain")
    bad = []
    for idx in (1, 2):                       # the dark page, the white one
        _goto(pg, idx)
        for scheme in SCHEMES:
            pg.evaluate("id=>window.SemTheme.applyScheme(id)", scheme)
            pg.wait_for_timeout(80)
            pg.locator("#deck-stage .slide .an-item.an-rect").first.click()
            pg.wait_for_timeout(150)
            m = pg.evaluate(MARKS)
            for k in ("outline", "grip"):
                r = _ratio(m[k], m["page"])
                if r < 3:
                    bad.append(f"{scheme:14} slide {idx} {k} {m[k]} on "
                               f"{m['page']} {r:.2f}:1")
            if max(_ratio(m["ring"], m["page"]),
                   _ratio(m["ring"], m["grip"])) < 3:
                bad.append(f"{scheme:14} slide {idx} ring {m}")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(80)
    assert not bad, "\n".join(bad)
    # the build badge is its own amber, whatever the scheme
    pg.evaluate("id=>window.SemTheme.applyScheme(id)", "light")
    badge = pg.evaluate("""(()=>{const b=document.createElement('span');
      b.className='an-buildno';document.querySelector('#deck-stage .slide')
        .appendChild(b);const c=getComputedStyle(b);
      const r=[c.backgroundColor,c.color];b.remove();return r;})()""")
    assert badge == ["rgb(207, 154, 78)", "rgb(36, 26, 5)"], badge
    assert not errs, errs
    ctx.close()


# every word in the rule dialog against what it sits on (a disabled
# control is exempt, as WCAG has it), the preview's page and its badges
RULE = r"""()=>{
  function rgba(c){c=String(c);let m=c.match(/^color\(srgb ([^)]+)\)/);
    if(m){const v=m[1].split(/[ \/]+/).filter(Boolean).map(Number);
      return [v[0]*255,v[1]*255,v[2]*255,v.length>3?v[3]:1];}
    m=c.match(/rgba?\(([^)]+)\)/);if(!m)return [0,0,0,0];
    const v=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return [v[0],v[1],v[2],v.length>3?v[3]:1];}
  function over(f,b){const a=f[3];return [0,1,2].map(i=>f[i]*a+b[i]*(1-a));}
  function lum(c){function f(x){x/=255;
      return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4);}
    return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]);}
  function ratio(el){const st=[];for(let e=el;e;e=e.parentElement){
      const c=rgba(getComputedStyle(e).backgroundColor);
      if(c[3]>0){st.push(c);if(c[3]>=1)break;}}
    let b=[255,255,255];for(let i=st.length-1;i>=0;i--) b=over(st[i],b);
    let o=1;for(let e=el;e;e=e.parentElement) o*=+getComputedStyle(e).opacity;
    const c=rgba(getComputedStyle(el).color);c[3]*=o;const f=over(c,b);
    return (Math.max(lum(f),lum(b))+0.05)/(Math.min(lum(f),lum(b))+0.05);}
  const d=document.getElementById('anr-dlg'),bad=[];let n=0;
  d.querySelectorAll('span,button,select,label,b,p,input').forEach(e=>{
    if(!e.getClientRects().length||e.closest('.anr-pv')) return;
    if(e.disabled||e.closest(':disabled')) return;
    if(![...e.childNodes].some(x=>x.nodeType===3&&x.textContent.trim()))
      return;
    n++;const r=ratio(e);
    if(r<4.5) bad.push(r.toFixed(2)+' '+e.tagName+'.'+e.className+' '
      +e.textContent.trim().slice(0,20));});
  const pv=document.getElementById('anr-pv'),c=rgba(getComputedStyle(pv)
    .backgroundColor);
  return {n,bad,pv:'#'+c.slice(0,3).map(x=>Math.round(x).toString(16)
      .padStart(2,'0')).join(''),
    badges:[...pv.querySelectorAll('.anr-o b')].map(b=>ratio(b)),
    box:d.querySelector('.aa-box').getBoundingClientRect().bottom};}"""


@pytest.mark.parametrize("w,h", ((1366, 657), (1280, 600)))
def test_the_rule_dialog_wears_the_app_and_its_preview_the_slide(app, w, h):
    """The animation rule dialog, in every app scheme at both laptop sizes:
    its words read on its faces, and its preview (the slide drawn small) is
    that slide's own page (the default deck's navy, a themed deck's page, a
    white slide's white) whatever the editor wears."""
    ctx, pg, errs = _page(app, "dark", w, h)
    _open(pg, "plain")
    pg.click("#rbn-tab-animation")
    pg.wait_for_timeout(250)
    bad, pvs = [], {}
    for deck, idx, want in (("plain", 1, "#0b141d"), ("plain", 2, "#ffffff"),
                            ("probe", 0, THEME["page"])):
        if deck != "plain" or idx != 1:
            if deck == "probe":
                pg.evaluate("n=>SemApp.deckChoose(n)", deck)
                pg.wait_for_timeout(900)
                pg.click("#rbn-tab-animation")
                pg.wait_for_timeout(250)
            _goto(pg, idx)
        for scheme in SCHEMES:
            pg.evaluate("id=>window.SemTheme.applyScheme(id)", scheme)
            pg.click("#anim-rule")
            pg.wait_for_function(
                "!document.getElementById('anr-dlg').hidden")
            pg.wait_for_timeout(250)
            pg.click("#anr-q")                       # the help text too
            r = pg.evaluate(RULE)
            pvs[(deck, idx, scheme)] = r["pv"]
            if r["bad"] or r["n"] < 30:
                bad.append((scheme, deck, idx, r["n"], r["bad"]))
            if r["box"] > h or min(r["badges"] or [99]) < 4.5:
                bad.append((scheme, deck, idx, r["box"], r["badges"]))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(150)
        assert {pvs[(deck, idx, s)] for s in SCHEMES} == {want}, (
            deck, idx, pvs)
    assert not bad, bad
    assert not errs, errs
    ctx.close()
