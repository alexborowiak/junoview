"""A presentation, a logbook or a board in the app, for a browser suite.

Opt-in like every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``); through
tests/pwshim where Playwright is not installed.
"""

from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import re
import threading
import xml.etree.ElementTree as ET
import zipfile
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

INIT = ("try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('jv-mini-pin','1');"
        "localStorage.setItem('semopts:pptx-protected-told','1');"
        "window.print=()=>{const r=document.getElementById('print-root');"
        "window.__printed=r?r.outerHTML:'';};}catch(e){}")
# what the app would write to the Downloads folder is kept in the page
KEEP = """()=>{const api=SemApp.api;window.__sent=[];
  SemApp.api=function(p,b){if(p!=='/api/export')
    return api.apply(this,arguments);
    window.__sent.push([b.name,b.b64]);
    return Promise.resolve({ok:true,name:b.name,path:'x'});};}"""


def need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")


@contextlib.contextmanager
def chromium():
    need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
        yield b
        b.close()
    finally:
        pw.stop()


@contextlib.contextmanager
def app(browser, tmp_path, records, name="talk", width=1300, height=820,
        init="", wait=".annot-layer", notebook=None, cdn=False, **ctx_kw):
    """The app on ``records`` (what a project file holds), ``name`` open."""
    opened = []
    if notebook is not None:
        (tmp_path / "nb.ipynb").write_text(json.dumps(notebook),
                                           encoding="utf-8")
        opened = [str(tmp_path / "nb.ipynb")]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations(json.loads(json.dumps(records))),
         "open": opened, "recent": opened}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              accept_downloads=True, **ctx_kw)
    ctx.add_init_script(INIT + init)
    if not cdn:
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    page.evaluate(f"SemApp.deckChoose({json.dumps(name)})")
    page.wait_for_selector(wait)
    page.wait_for_timeout(900)
    page.evaluate(KEEP)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def pptx_of(pg, raw=None):
    """The .pptx of the slides ``raw`` names (all of them when None)."""
    got = pg.evaluate(r"""async (raw)=>{
      const pr=raw==null?window.SemDeckPptx():window.SemDeckPptxSome(raw);
      let r=null,done=false;
      pr.then(x=>{r=x;done=true;},()=>{done=true;});
      for(let k=0;k<200&&!done;k++){
        await new Promise(z=>setTimeout(z,100));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b) b.click();
      }
      if(!r||!r.blob) return null;
      const u=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<u.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));
      return btoa(s);}""", raw)
    assert got, "no .pptx was made"
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(got)))


def slide_xml(z):
    """The slides' XML, in the order of the file."""
    n = sorted((x for x in z.namelist() if x.startswith("ppt/slides/slide")
                and x.endswith(".xml")),
               key=lambda x: int("".join(c for c in x if c.isdigit())))
    return [z.read(x).decode("utf-8") for x in n]


def pptx_clicks(z, part="ppt/slides/slide1.xml"):
    """Each click of a slide's timing: what comes (entr) and goes (exit)."""
    P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    root = ET.fromstring(z.read(part))
    names = {e.get("id"): e.get("name") for e in root.iter(P + "cNvPr")}
    seq = root.find(f".//{P}seq/{P}cTn/{P}childTnLst")
    return [[(c.get("presetClass"), names[c.find(f".//{P}spTgt").get("spid")])
             for c in click.iter(P + "cTn") if c.get("presetClass")]
            for click in (() if seq is None else seq)]


def pptx_boxes(z, part="ppt/slides/slide1.xml"):
    """{what is on a slide: [left, top, width, height] in per cent of it}"""
    w, h = map(int, re.search(r'sldSz cx="(\d+)" cy="(\d+)"', z.read(
        "ppt/presentation.xml").decode("utf-8")).groups())
    return {n: [round(int(v) / of * 100, 1)
                for v, of in zip(at, (w, h, w, h), strict=True)]
            for n, *at in re.findall(
                r'<p:cNvPr id="\d+" name="([^"]*)"(?:(?!<p:cNvPr).)*?'
                r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" '
                r'cy="(\d+)"/>', z.read(part).decode("utf-8"), re.S)}


def printed(pg, lay="slides", rng="all", steps=False, comments=False):
    """What PDF / print would print, by its own dialog, as HTML."""
    pg.evaluate("window.__printed=null;"
                "document.getElementById('mi-pdf').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("""([lay,rng,steps,cm])=>{
      const rows=[...document.querySelectorAll('#ask-rows label')];
      const el=w=>{const l=rows.find(x=>x.textContent.trim().startsWith(w));
        if(!l) return null;
        return (l.htmlFor&&document.getElementById(l.htmlFor))
          ||l.querySelector('input,select')
          ||(l.parentNode&&l.parentNode.querySelector('input,select'));};
      const set=(e,v)=>{if(!e) return;
        if(e.type==='checkbox') e.checked=!!v; else e.value=v;
        e.dispatchEvent(new Event('input',{bubbles:true}));
        e.dispatchEvent(new Event('change',{bubbles:true}));};
      set(el('Each sheet'),lay);set(el('Slides'),rng);
      set(el('A page for each click'),steps);
      set(el('With the comments'),cm);
      const ok=[...document.querySelectorAll('button')].find(b=>b.offsetParent
        &&b.textContent.trim()==='Print');
      ok.click();}""", [lay, rng, steps, comments])
    pg.wait_for_function("window.__printed!=null", timeout=30000)
    html = pg.evaluate("window.__printed")
    pg.wait_for_timeout(1000)
    return html
