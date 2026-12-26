# ruff: noqa: F811
"""Small things of the exports, in a browser.

Driven with a stand-in for Plotly, so nothing is fetched:

* the standalone page has the rules Plotly writes into a sheet with no text;
* a page printed or exported before Plotly has loaded still has its figures;
* a .zip's names that are not plain ASCII are flagged as UTF-8;
* a 4:3 page is 960 by 720 pixels;
* a Plotly figure drawn while it is not on screen is as wide as a notebook's
  column, not Plotly's default 700, and is fitted when it is seen.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_slide_picture_in_a_browser import NB

PLOTLY = """(()=>{const st=document.createElement('style');
  st.id='plotly.js-style-global';document.head.appendChild(st);
  st.sheet.insertRule('.js-plotly-plot .plotly .main-svg{position:absolute;'
    +'top:0px;left:0px;pointer-events:none}',0);
  function width(d){const w=parseFloat(getComputedStyle(d).width);
    return isFinite(w)&&w>0?Math.round(w):700;}
  window.Plotly={newPlot(d){d.classList.add('js-plotly-plot');
      const c=document.createElement('div');c.className='plotly';
      const s=document.createElementNS('http://www.w3.org/2000/svg','svg');
      s.setAttribute('class','main-svg');s.setAttribute('width',width(d));
      s.setAttribute('height',450);c.appendChild(s);d.appendChild(c);
      d._fullLayout={};},
    Plots:{resize(d){const s=d.querySelector('.main-svg');
      if(s) s.setAttribute('width',width(d));}},
    purge(){},toImage(){return Promise.resolve('');}};})();"""
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Words"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "cell", "x": 3, "y": 4, "w": 45, "h": 80, "ref": "nb::heat",
         "part": "figure"}]}]
SPEC = json.dumps({"data": [{"type": "scatter", "y": [2, 4, 3]}],
                   "layout": {}}).replace('"', "&quot;")
KEPT = ('<div class="cardbody"><div class="cb-part cb-fig" data-pt="plotly">'
        '<div class="figframe plotframe" data-pt="plotly"><div class='
        f'"plotly-embed" data-plotly="{SPEC}"></div></div></div></div>')


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / "nb.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    deck = as_presentations([{"name": "talk", "slides": DECK}])
    # the deck's own copy of the figure: its numbers, never drawn
    deck[0]["emb"] = {"nb::heat": {"title": "heat", "kind": "figure",
                                   "html": KEPT, "code": ""}}
    (tmp_path / _PROJECT_FILE).write_text(json.dumps({
        "presentations": deck, "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                              accept_downloads=True)
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');"
        "window.print=()=>{window.__printed=document.querySelectorAll("
        "'#print-root .main-svg').length;};}catch(e){}")
    # not to be had until a test says so: a thumbnail asks for it at once
    held = {"yes": True}
    ctx.route("https://cdn.plot.ly/**", lambda r: r.abort()
              if held["yes"] else r.fulfill(
        status=200, content_type="text/javascript", body=PLOTLY))
    page = ctx.new_page()
    page.plotly_can_come = lambda: held.update(yes=False)
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.wait_for_timeout(700)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(1200)
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def test_the_standalone_page_has_the_figure_and_its_rules(pg):
    assert pg.evaluate("typeof window.Plotly") == "undefined"
    pg.plotly_can_come()
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    page = Path(dl.value.path()).read_text(encoding="utf-8")
    assert 'class="main-svg"' in page
    assert ".js-plotly-plot .plotly .main-svg" in page


def test_the_printed_page_has_the_figure(pg):
    assert pg.evaluate("typeof window.Plotly") == "undefined"
    pg.plotly_can_come()
    pg.evaluate("window.__printed=null;window.SemDeckPrint()")
    pg.wait_for_function("window.__printed!=null", timeout=15000)
    assert pg.evaluate("window.__printed") == 1


def test_an_export_does_not_wait_for_a_plotly_that_cannot_come(pg):
    """Offline: the export is made without the figure, and at once."""
    pg.evaluate("""()=>{const a=document.head.appendChild.bind(document.head);
      document.head.appendChild=function(n){if(n.src&&/plot\\.ly/.test(n.src)){
        setTimeout(()=>n.onerror(),50);return n;}return a(n);};
      window.__printed=null;window.__t=performance.now();
      window.SemDeckPrint();}""")
    pg.wait_for_function("window.__printed!=null", timeout=15000)
    assert pg.evaluate("performance.now()-window.__t") < 6000


def test_a_zips_names_say_they_are_utf_8(pg):
    b64 = pg.evaluate("""()=>{const z=new JunoPptx._zip();
      z.addText('plain.txt','x');z.addText('Caf\\u00e9 \\u6d77.txt','y');
      let s='';z.bytes().forEach(b=>s+=String.fromCharCode(b));
      return btoa(s);}""")
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))
    assert z.namelist() == ["plain.txt", "Café 海.txt"]
    assert [i.flag_bits for i in z.infolist()] == [0, 0x800]
    assert z.read("Café 海.txt") == b"y"


def test_a_four_by_three_page_is_960_by_720(pg):
    got = pg.evaluate("""()=>{SemApp.deckPres().page='4x3';
      const r=window.SemDeckPrintRoot();
      const b=r.querySelector('.print-page').getBoundingClientRect();
      r.remove();return [b.width,b.height];}""")
    assert got == [960, 720]


def test_a_figure_not_on_screen_is_as_wide_as_a_column(pg):
    pg.plotly_can_come()
    pg.evaluate("""s=>{const h=document.createElement('div');h.id='hid';
      h.style.cssText='display:none;width:640px';
      h.innerHTML='<div class="plotly-embed" data-plotly="'
        +s.replace(/"/g,'&quot;')+'"></div>';
      document.body.appendChild(h);
      SemApp.plotRedraw(h.firstChild);}""", SPEC.replace("&quot;", '"'))
    pg.wait_for_function("!!document.querySelector('#hid .main-svg')",
                         timeout=15000)
    w = "+document.querySelector('#hid .main-svg').getAttribute('width')"
    assert pg.evaluate(w) == 800              # no notebook is on screen
    assert pg.evaluate("document.querySelector('#hid .plotly-embed')"
                       ".style.width") == ""
    # seen: fitted to where it is
    pg.evaluate("""()=>{const h=document.getElementById('hid');
      h.style.cssText='display:block;width:640px;position:fixed;left:0;top:0;'
        +'z-index:9999';}""")
    pg.wait_for_function(w + "===640", timeout=5000)
