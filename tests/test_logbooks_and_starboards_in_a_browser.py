"""Logbooks, starboards and groups of all three, used as a person would, in a
real Chromium.

A logbook typed into with the keyboard runs from page to page by itself, with
no line crossing a page's foot; headings from the ribbon, a page break, the
Headings pane and the word count; a picture wraps the text round it, and Top
and bottom comes from the Object tab's Wrap text; Ctrl+Z still undoes after
the caret has carried the page on screen along; the show, the standalone page
and the editor break pages at the same lines; the .docx is a Word document;
it reopens after a reload. A starboard pans with the wheel, takes a text box
drawn far off its frame at its own width, keeps a starting point that Home
and its show go back to, and exports the whole board. A talk with a logbook
and a starboard added to its group shows all three as tabs, each in its own
mode.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import re
import time
import xml.dom.minidom
import zipfile
from pathlib import Path

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    answer_name,
    answer_new_project,
    launch,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARA = ("The ocean takes up most of the extra heat trapped by greenhouse "
        "gases, and how it moves that heat around decides where the warming "
        "shows. ")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1320, "height": 860},
                              accept_downloads=True)
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(1)
    yield pg, ctx, errors
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _click(pg, sel, text=None):
    c = pg.evaluate("""([sel,text]) => {let els=[...document.querySelectorAll(sel)]
      .filter(e=>e.offsetParent!==null);
      if(text) els=els.filter(e=>e.textContent.indexOf(text)>=0);
      const e=els[0]; if(!e) return null;
      const r=e.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""",
                    [sel, text])
    assert c, (sel, text)
    pg.mouse.move(c[0], c[1], steps=3)
    pg.mouse.click(c[0], c[1])
    time.sleep(0.45)


def _new(pg, door):
    """A new one through the hidden button every New menu presses."""
    pg.evaluate(f"document.getElementById('{door}').click()")
    time.sleep(2)
    pg.keyboard.press("Escape")      # where to save: asked again later
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.3)


def _into_text(pg):
    c = pg.evaluate("""() => {const r=document.querySelector('.lb-body.lb-live')
      .getBoundingClientRect();return [r.left+40,r.top+10];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.3)


def _paras(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('.lb-tx p')]
      .map(p=>(p.dataset.st||'')+(p.dataset.pb?'[pb]':'')+':'+p.textContent)""")


# a line of the running text crosses no page's foot: every line box of the
# live column lies inside some page's margins
LINES_IN_PAGES = """() => {
  const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb;
  const tx=d2.querySelector('.lb-tx'),top=tx.getBoundingClientRect().top;
  const bad=[];const r=document.createRange();
  tx.querySelectorAll('p').forEach(p=>{
    const w=document.createTreeWalker(p,4);let n;
    while((n=w.nextNode())){r.selectNodeContents(n);
      [...r.getClientRects()].forEach(q=>{
        const t=(q.top-top)/c.k,b=(q.bottom-top)/c.k;
        const pg=Math.floor((t+b)/2/c.pitch);
        if(b>pg*c.pitch+c.bh+4||t<pg*c.pitch-4) bad.push([t,b]);});}
  });
  return bad.length;}"""


def test_a_logbook_runs_from_page_to_page(page):
    pg, ctx, _ = page
    _new(pg, "pr-newlog")
    st = pg.evaluate("""() => ({kind:document.getElementById('deck').dataset.kind,
      tabs:[...document.querySelectorAll('#rbn-tabs .rbn-tab:not(.rbn-tab-off)')]
        .map(b=>b.textContent.trim()),
      caret:document.activeElement.classList.contains('lb-tx'),
      zoom:document.getElementById('zoom-val').textContent})""")
    assert st["kind"] == "logbook"
    assert "Animation" not in st["tabs"]
    assert st["caret"], "a new logbook opens with the caret on the first line"
    assert st["zoom"] == "Zoom 100%"
    pg.keyboard.type("Field notes", delay=0)
    _click(pg, ".lb-st", "Title")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    for k in range(14):
        if k == 5:
            pg.keyboard.type("Methods", delay=0)
            _click(pg, ".lb-st", "Heading 1")
            pg.keyboard.press("End")
            pg.keyboard.press("Enter")
        pg.keyboard.type(PARA * 3, delay=0)
        pg.keyboard.press("Enter")
    pg.keyboard.press("Control+Enter")
    pg.keyboard.type("Results", delay=0)
    _click(pg, ".lb-st", "Heading 1")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type(PARA * 2, delay=0)
    time.sleep(1.5)
    ps = _paras(pg)
    assert ps[0] == "title:Field notes"
    # Enter after a heading is Normal text again
    i = ps.index("h1:Methods")
    assert ps[i + 1].startswith(":The ocean")
    j = ps.index("h1[pb]:Results")
    assert ps[j + 1].startswith(":The ocean")
    n = pg.evaluate("SemApp.deckPres().slides.length")
    assert n >= 3
    assert pg.evaluate(LINES_IN_PAGES) == 0
    # the page break starts its page
    at = pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,tx=d2.querySelector('.lb-tx'),p=[...tx.querySelectorAll('p')]
      .find(p=>p.dataset.pb);const r=document.createRange();r.selectNodeContents(p);
      const q=r.getClientRects()[0],t0=tx.getBoundingClientRect().top;
      return (((q.top+q.bottom)/2-t0)/c.k)/c.pitch;}""")
    assert int(at) >= 1 and at - int(at) < 0.04, at
    # the Navigation pane opens on Pages; its Headings tab lists them
    assert pg.evaluate("!!document.querySelector('#film-list .film-row')")
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.3)
    nav = pg.evaluate("[...document.querySelectorAll('.lb-nav-i')]"
                      ".map(b=>b.textContent)")
    assert nav == ["Field notes", "Methods", "Results"]
    words = pg.evaluate("document.getElementById('lb-count-t').textContent")
    assert re.match(r"^[\d,]+ words$", words) and int(
        words.split()[0].replace(",", "")) > 500
    # the caret is on the last page: the page on screen follows it, and
    # Ctrl+Z still undoes what was typed before it did
    pg.keyboard.type(" Unicorn.", delay=0)
    time.sleep(1.4)
    assert pg.evaluate("SemApp.deckState().slide") == n - 1
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert "Unicorn" not in _paras(pg)[-1]
    pg.keyboard.press("Control+y")
    time.sleep(0.5)
    assert "Unicorn" in _paras(pg)[-1]
    # deleting the text takes the empty pages away again (from Methods:
    # the break before Results goes with it)
    _click(pg, ".lb-nav-i", "Methods")
    pg.keyboard.press("Control+Shift+End")
    pg.keyboard.press("Delete")
    time.sleep(1.2)
    assert pg.evaluate("SemApp.deckPres().slides.length") < n
    # and it is as it was left after a reload
    name = pg.evaluate("SemApp.deckState().name")
    time.sleep(2.5)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(1.5)
    row = pg.evaluate("""(n) => (SemApp.deckRecentNames()||[]).filter(p=>p.name===n)
      .map(p=>[p.kind,SemApp.deckRowWords(p)])[0]""", name)
    assert row[0] == "logbook" and "page" in row[1]
    pg.evaluate("(n)=>SemApp.deckChoose(n)", name)
    time.sleep(2.5)
    assert pg.evaluate("document.getElementById('deck').dataset.kind") \
        == "logbook"
    ps2 = _paras(pg)
    assert ps2[0] == "title:Field notes" and len(ps2) > 3
    # deleting text left for the Headings list and reopened must still
    # commit: the deletion of the last pages is saved
    assert "h1:Methods" not in ps2 and "h1:" in ps2, ps2[-3:]


def test_a_picture_wraps_the_text(page):
    pg, ctx, _ = page
    _new(pg, "pr-newlog")
    _into_text(pg)
    for _ in range(8):
        pg.keyboard.type(PARA * 3, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(0.8)
    # the caret in the second paragraph: the picture goes in after it
    pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[1];const r=document.createRange();
      r.selectNodeContents(p);r.collapse(false);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.3)
    pg.evaluate("""async () => {const cv=document.createElement('canvas');
      cv.width=400;cv.height=300;const g=cv.getContext('2d');
      g.fillStyle='#3a7bd5';g.fillRect(0,0,400,300);
      const b=await new Promise(r=>cv.toBlob(r,'image/png'));
      SemApp.deckDropImage(new File([b],'pic.png',{type:'image/png'}));}""")
    time.sleep(2.5)
    overlap = """() => {const im=document.querySelector(
        '#deck-stage .sv-live img');
      const ir=im.closest('.an-item').getBoundingClientRect();
      const tx=document.querySelector('.lb-tx');let hits=0,beside=0;
      const r=document.createRange();
      tx.querySelectorAll('p').forEach(p=>{const w=document.createTreeWalker(p,4);let n;
        while((n=w.nextNode())){r.selectNodeContents(n);[...r.getClientRects()].forEach(q=>{
          const ov=q.bottom>ir.top+2&&q.top<ir.bottom-2;
          if(ov&&q.right>ir.left+2&&q.left<ir.right-2) hits++;
          if(ov) beside++;});}});
      return [hits,beside];}"""
    # put in from the text, it is in line: a line of its own
    hits, beside = pg.evaluate(overlap)
    assert hits == 0 and beside == 0, "In line: nothing beside it"
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .sv-live img').closest('.an-item').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(1.2)       # the Object tab, fitted to the window
    # (pressed in the page: at this width the group may be folded)
    pg.evaluate("document.querySelector('.lb-wrap[data-wrap=square]').click()")
    time.sleep(0.8)
    hits, beside = pg.evaluate(overlap)
    assert hits == 0, "no words under the picture"
    assert beside > 0, "Square: words run down its side"
    pg.evaluate("document.querySelector('.lb-wrap[data-wrap=tb]').click()")
    time.sleep(0.8)
    hits, beside = pg.evaluate(overlap)
    assert hits == 0 and beside == 0, "Top and bottom: nothing beside it"
    wraps = pg.evaluate("""() => SemApp.deckPres().slides.flatMap(s=>s.annots)
      .filter(a=>a.k==='image').map(a=>a.wrap)""")
    assert wraps == ["tb"]


def test_the_pages_print_where_they_break_and_go_to_word(page):
    pg, ctx, _ = page
    _new(pg, "pr-newlog")
    _into_text(pg)
    pg.keyboard.type("Report", delay=0)
    _click(pg, ".lb-st", "Heading 1")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    for k in range(30):
        pg.keyboard.type(f"Paragraph {k + 1}. " + "alpha bravo charlie delta "
                         * 8, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.5)
    live = pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,tx=d2.querySelector('.lb-tx'),top=tx.getBoundingClientRect().top;
      const out={};[...tx.querySelectorAll('p')].forEach(p=>{
        const r=document.createRange();
        r.selectNodeContents(p);[...r.getClientRects()].forEach(q=>{
        const k=Math.floor(((q.top+q.bottom)/2-top)/c.k/c.pitch);
        (out[k]=out[k]||new Set()).add(p.textContent.slice(0,13));});});
      return Object.keys(out).map(k=>[...out[k]].filter(t=>t));}""")
    assert len(live) >= 3
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_bytes()
    dst = Path(os.environ.get("TMP", ".")) / "jv-logbook-export.html"
    dst.write_bytes(html)
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    printed = p2.evaluate("""() => [...document.querySelectorAll('.print-page')]
      .map(pp=>{
      const d=pp.querySelector('.lb-body'),r=d.getBoundingClientRect();
      // (by its lines: one whose first line would be alone at the
      // foot starts there and has its lines on the next page)
      return [...d.querySelectorAll('p')].filter(p=>{
        const g=document.createRange();g.selectNodeContents(p);
        return [...g.getClientRects()].some(q=>{const m=(q.top+q.bottom)/2;
          return m>r.top&&m<r.bottom;});}).map(p=>p.textContent.slice(0,13))
        .filter(t=>t);})""")
    assert printed == live, "the standalone page breaks where the editor does"
    p2.close()
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    z = zipfile.ZipFile(dl.value.path())
    for n in z.namelist():
        if n.endswith((".xml", ".rels")):
            xml.dom.minidom.parseString(z.read(n))
    doc = z.read("word/document.xml").decode()
    assert '<w:pStyle w:val="Heading1"/>' in doc
    assert doc.count("<w:p>") >= 31
    assert "w:pgMar" in doc and "PAGE" in z.read("word/footer1.xml").decode()


def test_a_starboard_has_no_edges_and_a_starting_point(page):
    pg, ctx, _ = page
    # straight from a logbook (its zoom and its column of pages): the
    # board still opens on its starting point, in the middle
    _new(pg, "pr-newlog")
    _new(pg, "pr-newstar")
    frame0 = pg.evaluate("""() => {const s=document.querySelector('#deck-stage>.slide')
      .getBoundingClientRect(),g=document.getElementById('deck-stage')
      .getBoundingClientRect();return [s.left-g.left,s.width,g.width];}""")
    assert abs(frame0[0] + frame0[1] / 2 - frame0[2] / 2) < 4, frame0
    st = pg.evaluate("""() => ({kind:document.getElementById('deck').dataset.kind,
      tabs:[...document.querySelectorAll('#rbn-tabs .rbn-tab:not(.rbn-tab-off)')]
        .map(b=>b.textContent.trim()),
      start:!!document.querySelector('.sb-star'),
      column:getComputedStyle(document.getElementById('deck-create')).display})""")
    assert st["kind"] == "starboard" and st["start"]
    assert "Animation" not in st["tabs"]
    assert st["column"] == "none"
    mid = pg.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    _click(pg, "#rbn-tab-text")
    _click(pg, "#tx-strip button")
    pg.mouse.click(mid[0] - 200, mid[1])
    time.sleep(0.5)
    pg.keyboard.type("Centre idea")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.mouse.move(mid[0], mid[1])
    for _ in range(5):
        pg.mouse.wheel(500, 0)
        time.sleep(0.1)
    _click(pg, "#tx-strip button")
    pg.mouse.click(mid[0], mid[1])
    time.sleep(0.5)
    pg.keyboard.type("Far away thought")
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    far = pg.evaluate("""() => SemApp.deckPres().slides[0].annots
      .find(a=>a.text==='Far away thought')""")
    assert far["x"] > 150, far
    # set at its own width, one line, though it is past the frame's edge
    h = pg.evaluate("""() => {const e=[...document.querySelectorAll('.an-text')]
      .find(e=>e.textContent.indexOf('Far away')>=0);
      return e.getBoundingClientRect().height;}""")
    hc = pg.evaluate("""() => {const e=[...document.querySelectorAll('.an-text')]
      .find(e=>e.textContent.indexOf('Centre')>=0);
      return e.getBoundingClientRect().height;}""")
    assert h < hc * 1.4
    _click(pg, "#rbn-tab-home")
    _click(pg, "#sb-start-go")
    time.sleep(0.9)
    frame = pg.evaluate("""() => {const s=document.querySelector('#deck-stage>.slide')
      .getBoundingClientRect(),g=document.getElementById('deck-stage').getBoundingClientRect();
      return [s.left-g.left,s.top-g.top,s.width,g.width];}""")
    assert abs(frame[0] + frame[2] / 2 - frame[3] / 2) < 4, frame
    # the show starts at the start, and the wheel moves the board in it
    _click(pg, "#dc-play")
    time.sleep(1.5)
    x0 = pg.evaluate("document.querySelector('#deck-stage .slide')"
                     ".getBoundingClientRect().left")
    pg.mouse.move(mid[0], mid[1])
    for _ in range(3):
        pg.mouse.wheel(400, 0)
        time.sleep(0.1)
    time.sleep(0.4)
    x1 = pg.evaluate("document.querySelector('#deck-stage .slide')"
                     ".getBoundingClientRect().left")
    assert x1 < x0 - 600
    assert not pg.evaluate("document.getElementById('deck-next').offsetParent")
    pg.keyboard.press("Home")
    time.sleep(0.8)
    x2 = pg.evaluate("document.querySelector('#deck-stage .slide')"
                     ".getBoundingClientRect().left")
    assert abs(x2 - x0) < 3
    pg.keyboard.press("Escape")
    time.sleep(1)
    # the whole board on one page
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_text(encoding="utf-8")
    m = re.findall(r"\.print-page\{width:(\d+)px;height:(\d+)px", html)
    assert m and int(m[-1][0]) > 2000, m
    assert "Far away thought" in html and "Centre idea" in html


def test_a_talk_goes_in_a_folder_with_a_logbook_and_a_starboard(page):
    """A talk goes in a folder with a logbook and a starboard, each a file of
    its own. + Add under the slide makes a logbook beside the talk, in a
    folder named "<talk> folder", and a starboard in it. Making the project
    asks what to call it and where to keep it, and each file made asks its
    name."""
    pg, ctx, _ = page
    pg.evaluate("SemApp.deckNew()")
    time.sleep(1.5)
    if pg.evaluate("!!document.querySelector('#nt-dlg:not([hidden])')"):
        pg.keyboard.press("Enter")
        time.sleep(1)
    pg.keyboard.press("Escape")
    talk = pg.evaluate("SemApp.deckState().name")
    # a new file is made with + Add under the slide
    _click(pg, "#sht-add")
    _click(pg, "#sht-new-log")
    answer_new_project(pg)
    answer_name(pg)
    time.sleep(1)
    assert (pg.evaluate("document.getElementById('deck').dataset.kind")
            == "logbook")
    _click(pg, "#sht-add")
    _click(pg, "#sht-new-star")
    answer_name(pg)
    time.sleep(1)
    # the three are the project's files, each open as a tab along the top
    # (the bar under the slide is the file's own parts)
    top = "#top-tabstrip .top-pres-tab"
    tabs = pg.evaluate("""(s) => [...document.querySelectorAll(s)]
      .filter(t=>t.offsetWidth).map(t=>t.textContent.trim())""", top)
    assert tabs == [talk, "Logbook", "Starboard"], tabs
    icons = pg.evaluate("""(s) => [...document.querySelectorAll(s)]
      .filter(t=>t.offsetWidth&&t.querySelector('.tab-ico svg')).length""",
                        top)
    assert icons == 3
    _click(pg, top, "Logbook")
    time.sleep(1.5)
    assert (pg.evaluate("document.getElementById('deck').dataset.kind")
            == "logbook")
    _click(pg, top, talk)
    time.sleep(1.5)
    assert (pg.evaluate("document.getElementById('deck').dataset.kind")
            == "deck")
    folds = pg.evaluate("SemApp.deckFolders().map(f=>[f.name,f.files])")
    # the three are a binder again
    assert folds == [[talk + " project", 3]]
    # the talk itself carries no list of its own any more
    grp = pg.evaluate("""(n) => (SemApp.deckRecentNames()||[]).filter(p=>p.name===n)
      .map(p=>p.group)[0]""", talk)
    assert not grp
