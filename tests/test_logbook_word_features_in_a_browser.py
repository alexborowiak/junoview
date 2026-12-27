"""A logbook does what people expect of Word, in a real browser.

Covers opening a Word file, footnotes, tables in the text, pictures that move
with their text, headers and footers, spacing, citations, comments, tracked
changes, a long document split into sections in the thumbnails (each loaded
on its own), and versions of pages as slides have versions. Each test drives
one of these through the ribbon and the keyboard, and checks the model, the
page and what an export or a reload gives back.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from decks_browser_helpers import INIT, ROOT, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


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


def _new_logbook(pg):
    pg.evaluate("document.getElementById('pr-newlog').click()")
    time.sleep(2)
    pg.keyboard.press("Enter")       # the question a new file asks: Create
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    c = pg.evaluate("""() => {const r=document.querySelector('.lb-body.lb-live')
      .getBoundingClientRect();return [r.left+40,r.top+10];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.3)


def _deck(pg, js):
    return pg.evaluate("() => {const p=SemApp.deckPres();return (" + js + ");}")


def _caret_at(pg, para, offset=0):
    pg.evaluate("""([i,o]) => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[i];const w=document.createTreeWalker(p,4);
      let n=w.nextNode(),left=o;while(n&&left>n.nodeValue.length){
      left-=n.nodeValue.length;n=w.nextNode();}
      const r=document.createRange();if(n) r.setStart(n,left); else r.setStart(p,0);
      const tx=document.querySelector('.lb-body.lb-live .lb-tx');
      if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r);
      tx.focus();}""", [para, offset])


def test_logbook_colour_and_painter_controls_are_together(page):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Words")
    # in a narrower window the Clipboard group is folded
    pg.set_viewport_size({"width": 1600, "height": 860})
    pg.wait_for_timeout(500)
    positions = pg.evaluate("""() => {
      const rect=id=>document.getElementById(id).getBoundingClientRect();
      const a=rect('fmt-txcolwrap'),b=rect('fmt-txquick');
      const c=rect('fmt-clear'),k=rect('fmt-case-btn');
      // Clear beside Case under the typeface; Paint style in
      // Clipboard beside Cut and Copy, where Word keeps it
      const d=document.getElementById('lb-paint');
      return [a.width,b.width,b.top>=a.bottom-1,Math.abs(a.left-b.left)<2,
              c.width,k.width,Math.abs(c.top-k.top)<2,c.left>k.left,
              !!d.closest('.rbn-clip'),d.getBoundingClientRect().width>0];
    }""")
    assert all(positions), positions
    assert pg.evaluate("""() => {
      const text=document.getElementById('fmt-txcol-btn').getBoundingClientRect();
      const highlight=document.getElementById('fmt-highlight').getBoundingClientRect();
      const quick=document.getElementById('fmt-hlquick').getBoundingClientRect();
      return Math.abs(text.height-highlight.height)<2 && highlight.width>100
        && quick.width>0 && quick.top>=highlight.bottom-1
        && Math.abs(quick.left-highlight.left)<2;
    }""")
    pg.keyboard.press("Control+Shift+ArrowLeft")
    pg.evaluate("document.querySelector('#fmt-hlquick .qk-sw').click()")
    assert pg.evaluate("!!document.querySelector('.lb-body [data-hl]')")
    pg.evaluate("document.getElementById('fmt-highlight').click()")
    assert pg.evaluate("!document.getElementById('fmt-txcol-menu').hidden")
    assert pg.evaluate("document.getElementById('fmt-txcol-menu')"
                       ".dataset.colorTarget") == "highlight"


def test_a_long_document_in_sections_each_laid_out_alone(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for ch in range(3):
        pg.keyboard.type(f"Chapter {ch + 1}", delay=0)
        pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
        pg.keyboard.press("End")
        pg.keyboard.press("Enter")
        for k in range(4):
            pg.keyboard.type((f"Words of chapter {ch + 1}, paragraph {k}. ")
                             * 14, delay=0)
            pg.keyboard.press("Enter")
    time.sleep(1.5)
    pg.evaluate("document.getElementById('lb-sech1').click()")
    time.sleep(1.5)
    st = _deck(pg, """{secs:p.slides.map(s=>s.sec||''),
      names:[...new Set(p.slides.map(s=>s.sec))].map(id=>p.sections[id].name),
      flows:Object.keys(p.flows||{}).length,flow:p.flow.text||''}""")
    # three sections, each named after its heading, each with its own text;
    # the first section's text is no longer pres.flow
    assert st["names"] == ["Chapter 1", "Chapter 2", "Chapter 3"]
    assert st["flows"] == 3 and st["flow"] == ""
    assert all(st["secs"])
    pg.evaluate("""document.querySelector('#sht-tabs .sht-tab')
      .dispatchEvent(new MouseEvent('contextmenu',
        {bubbles:true,clientX:400,clientY:600}))""")
    menu = pg.evaluate("""[...document.querySelectorAll('.sht-menu .vw-opt')]
      .map(e=>e.textContent)""")
    assert not any("slides" in s.lower() or "collapse" in s.lower()
                   or "presentation" in s.lower() for s in menu), menu
    pg.keyboard.press("Escape")
    heads = pg.evaluate("[...document.querySelectorAll('#film-list "
                        ".film-sec .film-sec-t')].map(e=>e.textContent)")
    assert heads == ["Chapter 1", "Chapter 2", "Chapter 3"]
    # the page rows are not dragged: their words flow
    assert pg.evaluate("[...document.querySelectorAll('#film-list .film-row')]"
                       ".every(r=>!r.draggable)")
    # another section's page is a picture with its own words in it
    time.sleep(0.8)
    pics = pg.evaluate("""[...document.querySelectorAll('.sv-pic .lb-tx')]
      .map(t=>t.textContent.slice(0,9))""")
    assert any(t.startswith("Chapter") for t in pics), pics
    # the Headings tab lists every section's headings, under its name
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.4)
    assert pg.evaluate("[...document.querySelectorAll('.lb-nav-i')]"
                       ".map(b=>b.textContent)") == [
        "Chapter 1", "Chapter 2", "Chapter 3"]
    pg.evaluate("[...document.querySelectorAll('.lb-nav-i')]"
                ".find(b=>b.textContent==='Chapter 3').click()")
    time.sleep(1)
    # its section's column is the live one, and typing goes into its words
    assert pg.evaluate("document.querySelector('.lb-body.lb-live .lb-tx')"
                       ".textContent.slice(0,9)") == "Chapter 3"
    pg.keyboard.type("NEW ", delay=0)
    time.sleep(1)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    texts = _deck(pg, "[...new Set(p.slides.map(s=>s.sec))]"
                      ".map(id=>(p.flows[id].text||'').slice(0,13))")
    assert texts == ["Chapter 1\nWor", "Chapter 2\nWor", "NEW Chapter 3"]
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=pages]')"
                ".click()")
    # one section at a time: only its pages are in the column
    pg.evaluate("document.getElementById('lb-apart').click()")
    time.sleep(1)
    n_all = _deck(pg, "p.slides.length")
    shown = pg.evaluate("""[...document.querySelectorAll('#deck-stage .sv-pic')]
      .filter(e=>e.isConnected).length+1""")
    assert shown < n_all
    pg.evaluate("document.getElementById('lb-apart').click()")
    time.sleep(1)
    shown = pg.evaluate("""[...document.querySelectorAll('#deck-stage .sv-pic')]
      .filter(e=>e.isConnected).length+1""")
    assert shown == n_all


def test_a_section_break_where_the_caret_is_joins_back_and_undoes(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(12):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 10,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.5)
    _caret_at(pg, 6)
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(1.5)
    st = _deck(pg, """{n:p.slides.length,ids:[...new Set(p.slides.map(s=>s.sec))],
      starts:[...new Set(p.slides.map(s=>s.sec))].map(id=>
        (p.flows[id].text||'').slice(0,6))}""")
    assert len(st["ids"]) == 2 and st["starts"] == ["Para 0", "Para 6"]
    # the caret is in the new section, at its start
    pg.keyboard.type("X", delay=0)
    time.sleep(1)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert _deck(pg, "(p.flows[p.slides[p.slides.length-1].sec].text||'')"
                     ".slice(0,7)") == "XPara 6"
    # the standalone page: each page shows its own section's words
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = Path(os.environ.get("TMP", ".")) / "jv-logbook-sections.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    printed = p2.evaluate("""() => [...document.querySelectorAll('.print-page')]
      .map(pp=>{const d=pp.querySelector('.lb-body'),r=d.getBoundingClientRect();
      return [...d.querySelectorAll('p')].filter(p=>{const q=p.getBoundingClientRect();
        return q.bottom>r.top+2&&q.top<r.bottom-2;})
        .map(p=>p.textContent.slice(0,7));})""")
    p2.close()
    flat = [t for pgs in printed for t in pgs]
    assert flat[:6] == ["Para 0 ", "Para 1 ", "Para 2 ", "Para 3 ", "Para 4 ",
                        "Para 5 "]
    assert "XPara 6" in flat and flat.index("XPara 6") == 6
    # Ctrl+Z twice: the X, then the break -- every word back, one section
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    st = _deck(pg, """{secs:p.slides.map(s=>s.sec||''),
      n:(p.flow.text||'').split('\\n').length,flows:Object.keys(p.flows||{}).length}""")
    assert st["flows"] == 0 and not any(st["secs"]) and st["n"] >= 12
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    # joined from the section heading's menu: one section, its page break kept
    pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '#film-list .film-sec')][1];r.dispatchEvent(new MouseEvent(
      'contextmenu',{bubbles:true,clientX:100,clientY:300}));}""")
    time.sleep(0.4)
    pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                ".find(b=>b.textContent.indexOf('Join')>=0).click()")
    time.sleep(1.5)
    st = _deck(pg, """{secs:p.slides.map(s=>s.sec||''),
      flows:Object.keys(p.flows||{}).length,
      pb:(p.flow.html||'').indexOf('data-pb')>=0}""")
    assert st["flows"] == 0 and not any(st["secs"]) and st["pb"]


def test_spacing_and_a_header_typed_in_the_margin(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(8):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 12,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.2)
    # line spacing and space after, for the caret's paragraph
    _caret_at(pg, 1, 3)
    h0 = pg.evaluate("document.querySelectorAll('.lb-live .lb-tx p')[1]"
                     ".getBoundingClientRect().height")
    pg.evaluate("document.getElementById('rbn-tab-lblayout').click()")
    pg.evaluate("document.getElementById('lb-lh').click()")
    time.sleep(0.3)
    pg.evaluate("[...document.querySelectorAll('#lb-lh-menu .dc-mi')]"
                ".find(b=>b.textContent==='2.0').click()")
    time.sleep(0.4)
    pg.evaluate("""() => {const s=document.getElementById('lb-sa');s.value='24';
      s.dispatchEvent(new Event('change'));}""")
    time.sleep(0.4)
    p1 = pg.evaluate("""() => {
      const p=document.querySelectorAll('.lb-live .lb-tx p')[1];
      return [p.dataset.lh,p.dataset.sa,p.getBoundingClientRect().height];}""")
    assert p1[0] == "2" and p1[1] == "24" and p1[2] > h0 * 1.5
    assert pg.evaluate("document.getElementById('lb-lh-t').textContent") \
        == "Line spacing 2.0"
    # a double-click in the top margin types a header in place
    pg.evaluate("document.querySelector('.lb-live .lb-tx').blur()")
    pg.evaluate("document.querySelector('#deck-stage>.slide.sv-live')"
                ".scrollIntoView({block:'start'})")
    time.sleep(0.5)
    r = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide.sv-live').getBoundingClientRect();
      return [r.left,r.top,r.width,r.height];}""")
    pg.mouse.dblclick(r[0] + r[2] / 2, r[1] + r[3] * 0.04)
    time.sleep(0.6)
    assert pg.evaluate("document.activeElement.classList.contains('lb-hf-ed')")
    pg.keyboard.type("Cruise report ", delay=0)
    pg.evaluate("[...document.querySelectorAll('.lb-hf-bar button')]"
                ".find(b=>b.textContent==='Page number').click()")
    pg.evaluate("[...document.querySelectorAll('.lb-hf-bar .lb-hf-al')]"
                ".find(b=>b.dataset.al==='right').click()")
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    head = _deck(pg, "p.head")
    assert head["text"] == "Cruise report {n}" and head["align"] == "right"
    drawn = pg.evaluate("[...document.querySelectorAll('#deck-stage "
                        ".slide-head')].map(e=>e.textContent)")
    assert sorted(drawn) == ["Cruise report 1", "Cruise report 2"]
    # ...in the margin, across the text's width
    box = pg.evaluate("""() => {const s=document.querySelector(
      '#deck-stage>.slide.sv-live'),h=s.querySelector('.slide-head'),
      t=s.querySelector('.lb-body');const a=s.getBoundingClientRect(),
      b=h.getBoundingClientRect(),c=t.getBoundingClientRect();
      return [b.bottom<=c.top,Math.abs(b.left-c.left)<2,
        Math.abs(b.right-c.right)<2,b.top>a.top];}""")
    assert all(box), box
    # Page number: Page X of Y at the foot
    pg.evaluate("document.getElementById('lb-pnum').click()")
    time.sleep(0.3)
    pg.evaluate("[...document.querySelectorAll('#lb-pnum-menu .dc-mi')]"
                ".find(b=>b.textContent.indexOf('Page X of Y')>=0).click()")
    time.sleep(0.6)
    assert _deck(pg, "p.foot.text") == "Page {n} of {N}"
    feet = pg.evaluate("[...document.querySelectorAll('#deck-stage "
                       ".slide-foot')].map(e=>e.textContent)")
    assert sorted(feet) == ["Page 1 of 2", "Page 2 of 2"]


def test_footnotes_number_themselves_and_sit_at_their_pages_foot(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(14):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 10,
                         delay=0)
        if k in (2, 11):
            pg.keyboard.press("Control+Alt+f")
            time.sleep(0.6)
            # the note opens to type in, at its page's foot
            assert pg.evaluate("document.activeElement.className") == "lb-fned"
            pg.keyboard.type(f"A note for paragraph {k}.", delay=0)
            pg.keyboard.press("Enter")
            time.sleep(0.6)
            # ...and Enter goes back to the text, after the mark
            assert pg.evaluate("document.activeElement.classList"
                               ".contains('lb-tx')")
        pg.keyboard.press("Enter")
    time.sleep(2)
    notes = _deck(pg, "Object.values(p.lbfn).map(f=>f.t)")
    assert notes == ["A note for paragraph 2.", "A note for paragraph 11."]
    marks = pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,tx=d2.querySelector('.lb-tx'),t0=tx.getBoundingClientRect().top;
      return [...tx.querySelectorAll('sup[data-fn]')].map(s=>{
        const r=s.getBoundingClientRect();
        return Math.floor(((r.top+r.bottom)/2-t0)/c.k/c.pitch);});}""")
    assert len(marks) == 2 and marks[1] > marks[0], marks
    areas = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-body.lb-live .lb-fnarea')].map(a=>[+a.dataset.p,
      [...a.querySelectorAll('.lb-fn')].map(n=>n.textContent)])""")
    # each note on its mark's page, numbered in order
    assert areas == [[marks[0], ["1 A note for paragraph 2."]],
                     [marks[1], ["2 A note for paragraph 11."]]], areas
    # no line of the text runs into a page's notes
    assert pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      tx=d2.querySelector('.lb-tx'),areas=[...d2.querySelectorAll('.lb-fnarea')]
      .map(a=>a.getBoundingClientRect());let bad=0;
      tx.querySelectorAll('p').forEach(p=>{const r=document.createRange();
        r.selectNodeContents(p);[...r.getClientRects()].forEach(q=>{
          areas.forEach(a=>{if(q.bottom>a.top+1&&q.top<a.bottom-1) bad++;});});});
      return bad;}""") == 0
    # a click on a note opens it again
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('.lb-body.lb-live .lb-fnarea .lb-fn')"
                ".click()")
    time.sleep(0.4)
    assert pg.evaluate("document.activeElement.className") == "lb-fned"
    pg.keyboard.type(" Ibid.", delay=0)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert _deck(pg, "Object.values(p.lbfn)[0].t") == \
        "A note for paragraph 2. Ibid."
    # the printed page shows its own notes at its foot
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = Path(os.environ.get("TMP", ".")) / "jv-logbook-notes.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    shown = p2.evaluate("""() => [...document.querySelectorAll('.print-page')]
      .map(pp=>{const d=pp.querySelector('.lb-body'),r=d.getBoundingClientRect();
        return [...d.querySelectorAll('.lb-fn')].filter(n=>{
          const q=n.getBoundingClientRect();
          return q.top>=r.top-1&&q.bottom<=r.bottom+1;})
          .map(n=>n.textContent.slice(0,2));})""")
    p2.close()
    assert shown[marks[0]] == ["1 "] and shown[marks[1]] == ["2 "], shown


ROWS_IN_PAGES = """() => {const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb,
  tx=d2.querySelector('.lb-tx'),t0=tx.getBoundingClientRect().top;
  const bad=[],pages=new Set();
  tx.querySelectorAll('p[data-tbl]').forEach((p,i)=>{const r=p.getBoundingClientRect();
    const t=(r.top-t0)/c.k,b=(r.bottom-t0)/c.k,pg=Math.floor((t+1)/c.pitch);
    pages.add(pg);if(b>pg*c.pitch+c.bh+2) bad.push(i);});
  return [bad,[...pages]];}"""


def test_a_table_in_the_text_runs_on_over_pages_row_by_row(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(7):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 9,
                         delay=0)
        pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('rbn-tab-text').click()")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('#lb-tbl-menu .lb-tblg-c"
                "[data-r=\"2\"][data-c=\"3\"]').click()")
    time.sleep(0.6)
    # the caret is in its first cell, and the table's tools are on the row
    assert pg.evaluate("!!getSelection().anchorNode.parentElement"
                       ".closest('span[data-td]')||!!getSelection().anchorNode"
                       ".closest('span[data-td]')")
    assert pg.evaluate("[...document.querySelectorAll('.lb-tbl-tool')]"
                       ".filter(b=>!b.hidden).length") == 27
    # Tab from cell to cell; Tab in the last cell adds a row
    for r in range(16):
        for col in range(3):
            pg.keyboard.type(f"R{r}C{col}", delay=0)
            pg.keyboard.press("Tab")
    time.sleep(1.5)
    rows = pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx "
                       "p[data-tbl]')].map(p=>[...p.children].map(s=>"
                       "s.textContent).join('|'))")
    assert rows[:2] == ["R0C0|R0C1|R0C2", "R1C0|R1C1|R1C2"]
    assert rows[15] == "R15C0|R15C1|R15C2" and len(rows) == 17
    # no row is cut by a page's foot: the table runs on over two pages
    bad, pages = pg.evaluate(ROWS_IN_PAGES)
    assert bad == [] and sorted(pages) == [0, 1], (bad, pages)
    # rows and columns from the tools
    pg.evaluate("""() => {const c=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[1].children[1];const r=document.createRange();
      r.selectNodeContents(c);r.collapse(true);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('.lb-tbl-tool[data-op=col-right]')"
                ".click()")
    time.sleep(0.5)
    pg.evaluate("document.querySelector('.lb-tbl-tool[data-op=row-above]')"
                ".click()")
    time.sleep(0.5)
    shape = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')].slice(0,3).map(p=>[p.dataset.cw,
      p.children.length,p.dataset.th||''])""")
    assert shape == [["1,1,1,1", 4, "1"], ["1,1,1,1", 4, ""],
                     ["1,1,1,1", 4, ""]], shape
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    html = _deck(pg, "p.flow.html")
    assert html.count('data-tbl="') == 18 and 'data-th="1"' in html
    # the plain words say each row's cells with tabs between them
    assert "R0C0\tR0C1\t\tR0C2" in _deck(pg, "p.flow.text")
    # Delete table, with the caret put in a cell by a click: every row goes
    pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-tbl] "
                "span[data-td]').scrollIntoView({block:'center'})")
    time.sleep(0.5)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '.lb-live .lb-tx p[data-tbl] span[data-td]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.5)
    pg.evaluate("document.querySelector('.lb-tbl-tool[data-op=del]').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx "
                       "p[data-tbl]').length") == 0


PICTURE = """async () => {const cv=document.createElement('canvas');cv.width=400;
  cv.height=300;const g=cv.getContext('2d');g.fillStyle='#2a9d8f';
  g.fillRect(0,0,400,300);const bl=await new Promise(r=>cv.toBlob(r,'image/png'));
  SemApp.deckDropImage(new File([bl],'pic.png',{type:'image/png'}));}"""

WHERE = """() => {const p=SemApp.deckPres();let k=-1,a=null;
  p.slides.forEach((s,i)=>s.annots.forEach(o=>{if(o.k==='image'){k=i;a=o;}}));
  const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb,
    tx=d2.querySelector('.lb-tx'),line=tx.querySelector('p[data-obj]');
  if(!line) return {page:k,wrap:a.wrap,y:a.y};
  const t=(line.getBoundingClientRect().top-tx.getBoundingClientRect().top)/c.k;
  const pg=Math.floor((t+1)/c.pitch);
  return {page:k,wrap:a.wrap,y:a.y,linePage:c.at0+pg,
    lineY:(c.by+t-pg*c.pitch)/c.H*100};}"""


def test_a_picture_in_line_moves_with_its_words(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(3):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 9,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1)
    # a picture put in while the caret is in the text goes in line there
    pg.evaluate(PICTURE)
    time.sleep(3)
    w = pg.evaluate(WHERE)
    assert w["wrap"] == "inline" and w["page"] == 0
    assert abs(w["y"] - w["lineY"]) < 0.3, w
    assert _deck(pg, "((p.flow.html||'').match(/data-obj=/g)||[]).length") == 1
    # words typed above it push it down, and onto the next page
    _caret_at(pg, 0, 0)
    for k in range(11):
        pg.keyboard.type((f"New {k} text pushing down the picture. ") * 9,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(2.5)
    w2 = pg.evaluate(WHERE)
    assert w2["page"] == 1 and w2["linePage"] == 1, w2
    assert abs(w2["y"] - w2["lineY"]) < 0.3, w2
    # no line of text runs over the picture's line
    assert pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx'),line=tx.querySelector('p[data-obj]')
      .getBoundingClientRect();let bad=0;
      tx.querySelectorAll('p:not([data-obj])').forEach(p=>{
        const r=document.createRange();r.selectNodeContents(p);
        [...r.getClientRects()].forEach(q=>{
          if(q.bottom>line.top+1&&q.top<line.bottom-1) bad++;});});
      return bad;}""") == 0
    # Square takes it out of line where it stands; In line puts it back
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.evaluate("""() => {const p=SemApp.deckPres();let k=-1;
      p.slides.forEach((s,i)=>s.annots.forEach(o=>{if(o.k==='image') k=i;}));
      SemApp.deckGo&&SemApp.deckGo(k);}""")
    time.sleep(0.8)
    pg.evaluate("""() => {const el=document.querySelector(
      '#deck-stage>.slide .an-item.an-image');el.scrollIntoView({block:'center'});}""")
    time.sleep(0.5)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide .an-item.an-image').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.6)
    pg.evaluate("document.querySelector('.lb-wrap[data-wrap=square]').click()")
    time.sleep(1)
    w3 = pg.evaluate(WHERE)
    assert w3["wrap"] == "square" and "linePage" not in w3
    assert _deck(pg, "((p.flow.html||'').match(/data-obj=/g)||[]).length") == 0
    pg.evaluate("document.querySelector('.lb-wrap[data-wrap=inline]').click()")
    time.sleep(1.5)
    w4 = pg.evaluate(WHERE)
    assert w4["wrap"] == "inline" and abs(w4["y"] - w4["lineY"]) < 0.3, w4


def _cite(pg, words):
    """References > Insert citation is a list to pick from"""
    pg.evaluate("document.getElementById('lb-cite').click()")
    pg.wait_for_function("!document.getElementById('cite-pick').hidden")
    pg.evaluate("""(w) => [...document.querySelectorAll('#cite-pick .cp-row')]
      .filter(r=>r.textContent.indexOf(w)>=0)[0].click()""", words)
    time.sleep(0.8)
    assert pg.evaluate("document.getElementById('cite-pick').hidden")


def test_citations_in_the_text_and_a_reference_list(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.evaluate("""() => {SemApp.deckPres().bib={
      smith2020:{type:'article',author:'Smith, John',year:'2020',
        title:'Ocean heat',journal:'Nature'},
      lee2019:{type:'article',author:'Lee, Ann and Park, Bo',year:'2019',
        title:'Salinity'}};}""")
    pg.keyboard.type("The ocean warms", delay=0)
    time.sleep(0.3)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    # Insert citation's list puts the citation where the caret was
    _cite(pg, "Lee & Park")
    pg.keyboard.type(" and salinity changes", delay=0)
    time.sleep(0.3)
    _cite(pg, "Ocean heat")
    pg.keyboard.type(".", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(1)
    # drawn as what they read, numbered in order of first appearance
    assert pg.evaluate("[...document.querySelectorAll('.lb-live .lb-cite')]"
                       ".map(s=>s.dataset.show)") == ["[1]", "[2]"]
    pg.evaluate("document.getElementById('lb-bib').click()")
    time.sleep(1)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    # ...the saved words keep the keys; the list follows the numbers, and
    # a plain line stands after it to write on from
    assert _deck(pg, "p.flow.text") == (
        "The ocean warms [@lee2019] and salinity changes [@smith2020].\n"
        "References\n1. Lee, Park (2019). Salinity.\n"
        "2. Smith (2020). Ocean heat. Nature.\n")
    sts = pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx p')]"
                      ".map(p=>p.dataset.st||'')")
    assert sts == ["", "bibh", "bib", "bib", ""]
    # Author and year: every citation and the list follow
    pg.select_option("#lb-cite-style", "ay")
    time.sleep(1)
    shown = pg.evaluate("[...document.querySelectorAll('.lb-live .lb-cite')]"
                        ".map(s=>s.dataset.show)")
    assert shown == ["(Lee & Park 2019)", "(Smith 2020)"], shown


def test_comments_on_words_and_tracked_changes(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("The ocean takes up most of the extra heat.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Salinity changes too.", delay=0)
    time.sleep(0.5)
    # words selected, Ctrl+Alt+M: a comment on them
    pg.evaluate("""() => {const t=document.querySelector('.lb-live .lb-tx p')
      .firstChild,i=t.nodeValue.indexOf('extra heat');const r=document.createRange();
      r.setStart(t,i);r.setEnd(t,i+10);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.3)
    pg.keyboard.press("Control+Alt+m")
    time.sleep(0.8)
    assert pg.evaluate("document.activeElement.id") == "cmt-new"
    pg.keyboard.type("Give a number here.", delay=0)
    pg.evaluate("[...document.querySelectorAll('#compane-body button')]"
                ".find(b=>b.textContent==='Post').click()")
    time.sleep(0.8)
    lit = pg.evaluate("""() => {const s=document.querySelector(
      '.lb-live .lb-tx span[data-cm]');return [s.textContent,s.className,
      getComputedStyle(s).backgroundColor];}""")
    assert lit[0] == "extra heat" and "cm-gone" not in lit[1]
    assert lit[2] != "rgba(0, 0, 0, 0)"
    c = _deck(pg, "p.slides[0].comments[0]")
    assert c["q"] == "extra heat" and c["cm"] and c["text"] == "Give a number here."
    # "Add your name" is a .cmt-link too: the card's own link is the one
    # that names the words
    assert "on “extra heat”" in pg.evaluate(
        "[...document.querySelectorAll('#compane-body .cmt-link')]"
        ".map(b=>b.textContent)")
    # Track changes: typed words are insertions, deleted words deletions
    xy = pg.evaluate("""() => {const r=document.querySelectorAll(
      '.lb-live .lb-tx p')[1].getBoundingClientRect();
      return [r.right-5,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-track').click()")
    time.sleep(0.3)
    assert pg.evaluate("document.getElementById('lb-track')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.keyboard.press("End")
    pg.keyboard.type(" A lot.", delay=0)
    for _ in range(4):           # your own insertion deleted simply goes
        pg.keyboard.press("Backspace")
    pg.keyboard.press("Home")
    for _ in range(9):
        pg.keyboard.press("Delete")
    time.sleep(1)
    marks = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx p')[1].querySelectorAll('ins,del')].map(e=>
      e.tagName+':'+e.textContent)""")
    assert marks == ["DEL:Salinity ", "INS: A "], marks
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    # the plain words leave the deletion out
    assert _deck(pg, "p.flow.text").splitlines()[1] == "changes too. A "
    assert _deck(pg, "p.lbtrack") == 1
    # Reject the insertion, Accept all the rest
    xy = pg.evaluate("""() => {const e=document.querySelector(
      '.lb-live .lb-tx ins').getBoundingClientRect();
      return [e.left+e.width/2,e.top+e.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-reject').click()")
    time.sleep(0.5)
    pg.evaluate("document.getElementById('lb-accall').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx p')[1]"
                       ".innerHTML") == "changes too."
    # deleting the comment takes the light off its words
    pg.evaluate("[...document.querySelectorAll('#compane-body .cmt-act')]"
                ".find(b=>b.textContent==='Delete').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx "
                       "span[data-cm]').length") == 0


def _film_menu(pg, row):
    pg.evaluate("""(i) => {const r=document.querySelectorAll(
      '#film-list .film-row')[i];r.dispatchEvent(new MouseEvent('contextmenu',
      {bubbles:true,clientX:100,clientY:300}));}""", row)
    time.sleep(0.4)


def _menu_click(pg, words):
    pg.evaluate("""(w) => [...document.querySelectorAll('#film-menu button')]
      .find(b=>b.textContent.indexOf(w)>=0).click()""", words)
    time.sleep(1.2)


def test_a_page_has_versions_of_its_words(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    for k in range(14):
        pg.keyboard.type((f"Para {k} alpha bravo charlie delta echo. ") * 9,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.5)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    _film_menu(pg, 1)
    _menu_click(pg, "Make a version of this page")
    g = _deck(pg, "Object.values(p.lbver)[0]")
    assert g["on"] == 1 and [v["name"] for v in g["v"]] == ["Version 1",
                                                            "Version 2"]
    assert pg.evaluate("[...document.querySelectorAll('#film-list .lb-verb')]"
                       ".map(b=>b.textContent.trim())") == ["2/2"]
    # change version 2's words
    pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-ver]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(0.4)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '.lb-live .lb-tx p[data-ver]').getBoundingClientRect();
      return [r.left+3,r.bottom-8];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.3)
    first = pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-ver]')"
                        ".textContent.slice(0,7)")
    pg.keyboard.press("Control+Home")
    _caret_at(pg, pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx p')]"
                              ".findIndex(p=>p.dataset.ver)"), 0)
    pg.keyboard.type("NEW VERSION TEXT. ", delay=0)
    time.sleep(0.8)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    # switch to version 1: the words it had come back; and to 2 again
    pg.evaluate("document.querySelector('#film-list .lb-verb').click()")
    time.sleep(0.4)
    _menu_click(pg, "Version 1")
    v1 = pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-ver]')"
                     ".textContent.slice(0,7)")
    assert v1 == first and _deck(pg, "Object.values(p.lbver)[0].on") == 0
    assert "NEW VERSION" not in _deck(pg, "p.flow.text")
    pg.evaluate("document.querySelector('#film-list .lb-verb').click()")
    time.sleep(0.4)
    _menu_click(pg, "Version 2")
    assert pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-ver]')"
                       ".textContent.slice(0,17)") == "NEW VERSION TEXT."
    # Ctrl+Z: version 1 on show again
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert _deck(pg, "Object.values(p.lbver)[0].on") == 0
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    # keep the one on show: the versions are gone, its words stay
    pg.evaluate("document.querySelector('#film-list .lb-verb').click()")
    time.sleep(0.4)
    _menu_click(pg, "Keep only this version")
    assert _deck(pg, "!p.lbver") and "NEW VERSION" in _deck(pg, "p.flow.text")
    assert "data-ver" not in (_deck(pg, "p.flow.html||''"))


def test_a_word_file_out_and_back_in(page):
    import base64
    import xml.dom.minidom
    import zipfile
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.evaluate("""() => {SemApp.deckPres().bib={smith2020:{type:'article',
      author:'Smith, John',year:'2020',title:'Ocean heat',journal:'Nature'}};}""")
    pg.keyboard.type("Cruise report", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=title]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("We measured the heat [@smith2020] with care.", delay=0)
    pg.keyboard.press("Control+Alt+f")
    time.sleep(0.6)
    pg.keyboard.type("A footnote here.", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('#lb-tbl-menu .lb-tblg-c"
                "[data-r=\"2\"][data-c=\"2\"]').click()")
    time.sleep(0.6)
    for i, t in enumerate(["Station", "Depth", "A", "10 m"]):
        pg.keyboard.type(t, delay=0)
        if i < 3:
            pg.keyboard.press("Tab")
    time.sleep(0.4)
    pg.evaluate("""() => {const ps=[...document.querySelectorAll(
      '.lb-live .lb-tx p')];const p=ps[ps.length-1];const r=document.createRange();
      r.setStart(p,0);r.collapse(true);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.3)
    pg.evaluate(PICTURE)
    time.sleep(3)
    pg.keyboard.type("Salinity rose.", delay=0)
    time.sleep(0.4)
    pg.evaluate("""() => {const p=[...document.querySelectorAll('.lb-live .lb-tx p')]
      .find(q=>q.textContent.startsWith('Salinity'));const t=p.firstChild;
      const r=document.createRange();r.setStart(t,0);r.setEnd(t,8);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    pg.keyboard.press("Control+Alt+m")
    time.sleep(0.6)
    pg.keyboard.type("Say by how much.", delay=0)
    pg.evaluate("[...document.querySelectorAll('#compane-body button')]"
                ".find(b=>b.textContent==='Post').click()")
    time.sleep(0.6)
    pg.evaluate("document.getElementById('lb-track').click()")
    xy = pg.evaluate("""() => {const p=[...document.querySelectorAll(
      '.lb-live .lb-tx p')].find(q=>q.textContent.indexOf('rose')>=0);
      const r=p.getBoundingClientRect();return [r.right-3,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.3)
    pg.keyboard.press("End")
    pg.keyboard.type(" sharply", delay=0)
    time.sleep(0.5)
    pg.evaluate("document.getElementById('lb-track').click()")
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    z = zipfile.ZipFile(dl.value.path())
    for n in z.namelist():
        if n.endswith((".xml", ".rels")):
            xml.dom.minidom.parseString(z.read(n))
    doc = z.read("word/document.xml").decode()
    assert '<w:pStyle w:val="Title"/>' in doc
    assert "<w:footnoteReference" in doc and "A footnote here." in \
        z.read("word/footnotes.xml").decode()
    assert "<w:tbl>" in doc and "<w:tblHeader/>" in doc
    assert "<wp:inline" in doc
    assert "<w:commentRangeStart" in doc and "Say by how much." in \
        z.read("word/comments.xml").decode()
    assert '<w:ins w:id="' in doc and "ADDIN JUNOVIEW.CITE [@smith2020]" in doc
    # ...and opened again here: the same document
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    time.sleep(5)
    st = _deck(pg, """{name:p.name,kind:p.kind,fn:Object.values(p.lbfn||{})
      .map(f=>f.t),imgs:p.slides.flatMap(s=>s.annots).filter(a=>a.k==='image')
      .map(a=>a.wrap),cm:p.slides.flatMap(s=>s.comments||[]).map(c=>[c.text,c.q]),
      bib:Object.keys(p.bib||{}),html:p.flow.html||''}""")
    assert st["name"] == "roundtrip" and st["kind"] == "logbook"
    assert st["fn"] == ["A footnote here."] and st["imgs"] == ["inline"]
    assert st["cm"] == [["Say by how much.", "Salinity"]]
    assert st["bib"] == ["smith2020"]
    h = st["html"]
    assert '<p data-st="title">Cruise report</p>' in h
    assert "[@smith2020]" in h and "data-fn=" in h and "data-obj=" in h
    assert h.count("data-tbl=") == 2 and 'data-th="1"' in h
    assert "<ins" in h and "sharply</ins>" in h and "data-cm=" in h


def test_a_logbooks_ribbon_is_words_ribbon(page):
    """Word's tabs in Word's order, Home's groups Clipboard, Font, Paragraph
    and Styles, and no Present, Code, Combine, Text, slide or deck controls."""
    pg, ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words. ")
    time.sleep(0.6)
    tabs = pg.evaluate("""() => [...document.querySelectorAll('#rbn-tabs .rbn-tab')]
      .filter(b=>b.offsetParent&&!b.classList.contains('rbn-tab-off'))
      .sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left)
      .map(b=>b.textContent.trim())""")
    assert tabs == ["Home", "Insert", "Design", "Layout", "References",
                    "Review", "View"], tabs
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    time.sleep(0.5)
    groups = pg.evaluate("""() => [...document.querySelectorAll('#edit-tools .rbn-grp')]
      .filter(g=>g.offsetParent)
      .sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left)
      .map(g=>g.className.split(' ')[1])""")
    assert groups == ["rbn-fontgrp", "rbn-colourgrp", "rbn-lbstyles",
                      "rbn-paragrp",
                      "rbn-clip"], groups
    seen = pg.evaluate("""() => {const on=id=>{const e=document.getElementById(id);
        return !!(e&&e.offsetParent);};
      return {bold:on('fmt-bold'),size:on('fmt-size'),list:on('fmt-bullets'),
        h1:!!document.querySelector('.rbn-lbstyles .lb-st[data-st="h1"]').offsetParent,
        present:on('dc-play'),panes:on('pane-tabs'),boxstyle:on('fmt-fillcolwrap')};}""")
    assert seen == {"bold": True, "size": True, "list": True, "h1": True,
                    "present": False, "panes": False,
                    "boxstyle": False}, seen
    # Bold from Home works on the running text
    pg.keyboard.press("Shift+Home")
    pg.evaluate("document.getElementById('fmt-bold').click()")
    time.sleep(0.4)
    pg.keyboard.press("End")
    time.sleep(0.4)
    assert "<b>" in pg.evaluate(
        "document.querySelector('.lb-live .lb-tx').innerHTML")
    # the Styles gallery's More lists every style, and applies one
    pg.evaluate("document.getElementById('lb-stmore').click()")
    time.sleep(0.4)
    names = pg.evaluate("""[...document.querySelectorAll('#lb-stmore-menu .lb-stm')]
      .map(b=>b.textContent)""")
    assert names == ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2",
                     "Heading 3", "Quote", "Code block"], names
    pg.evaluate("""[...document.querySelectorAll('#lb-stmore-menu .lb-stm')]
      .find(b=>b.textContent==='Heading 1').click()""")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelector('.lb-live .lb-tx p')"
                       ".getAttribute('data-st')") == "h1"
    # Insert has the document's things, not a presentation's
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    time.sleep(0.5)
    ins = pg.evaluate("""() => [...document.querySelectorAll('#edit-tools button')]
      .filter(b=>b.offsetParent).map(b=>b.textContent.trim())""")
    for want in ("Table \u25be", "Image", "Link", "Text",
                 "Equation"):
        assert want in ins, (want, ins)
    for gone in ("Web page", "Flip book", "Runnable code"):
        assert gone not in ins, (gone, ins)


_WORDS_UNDER = r"""() => {const ir=document.querySelector(
    '#deck-stage .sv-live .an-item.an-image').getBoundingClientRect();
  const tx=document.querySelector('.lb-live .lb-tx');
  const r=document.createRange();let under=0,left=0,right=0;
  tx.querySelectorAll('p').forEach(p=>{const w=document.createTreeWalker(p,4);let n;
    while((n=w.nextNode())){const re=/\S+/g;let m;while((m=re.exec(n.nodeValue))){
      r.setStart(n,m.index);r.setEnd(n,m.index+m[0].length);
      const q=r.getClientRects()[0];
      if(!q||!(q.bottom>ir.top+2&&q.top<ir.bottom-2)) continue;
      if(q.right>ir.left+1&&q.left<ir.right-1) under++;
      else if(q.right<=ir.left+1) left++; else right++;}}});
  return [under,left,right];}"""


def test_text_runs_down_both_sides_of_a_picture(page):
    """A picture in the middle of the column has text on both sides of it on
    every line it crosses, while typing and after Undo, and never in the
    stored text; Backspace beside the jump takes the letter before it;
    Largest side only puts the text on one side again."""
    pg, ctx, errors = page
    # autosave off: a save closes the undo step of the words being typed, so
    # one that fell due in the middle of the typing below would split it
    pg.evaluate("document.getElementById('sv-am-off').click()")
    _new_logbook(pg)
    for k in range(7):
        pg.keyboard.type(f"Para {k} alpha bravo charlie delta echo foxtrot. " * 7)
        pg.keyboard.press("Enter")
    time.sleep(1)
    pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[1];
      const r=document.createRange();r.selectNodeContents(p);r.collapse(false);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    pg.evaluate("""async () => {const cv=document.createElement('canvas');cv.width=300;
      cv.height=300;const g=cv.getContext('2d');g.fillStyle='#2a9d8f';
      g.fillRect(0,0,300,300);
      const b=await new Promise(r=>cv.toBlob(r,'image/png'));
      SemApp.deckDropImage(new File([b],'pic.png',{type:'image/png'}));}""")
    time.sleep(3)
    ir = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage .sv-live .an-item.an-image').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(ir[0], ir[1])
    time.sleep(0.6)
    pg.evaluate("document.querySelector('.lb-wrap[data-wrap=\"square\"]').click()")
    time.sleep(1.5)
    assert _deck(pg, "p.slides[0].annots.filter(a=>a.k==='image')"
                 ".map(a=>[a.wrap,a.wside||''])") == [["square", ""]]
    under, left, right = pg.evaluate(_WORDS_UNDER)
    assert under == 0 and left > 20 and right > 20, (under, left, right)
    # typing into a line across the picture: still clear, in the same frame
    pg.keyboard.press("Escape")
    pg.evaluate("""() => {const tx=document.querySelector('.lb-live .lb-tx');
      const p=tx.querySelectorAll('p')[2];const r=document.createRange();
      r.setStart(p.firstChild,8);r.collapse(true);if(tx._beginEdit) tx._beginEdit();
      tx.focus();const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    before = pg.evaluate("document.querySelector('.lb-live .lb-tx').textContent")
    pg.keyboard.type("INSERTED WORDS HERE ", delay=5)
    assert pg.evaluate(_WORDS_UNDER)[0] == 0
    time.sleep(1)
    assert pg.evaluate(_WORDS_UNDER)[0] == 0
    # one Undo takes the typing back, gaps and all
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert pg.evaluate(
        "document.querySelector('.lb-live .lb-tx').textContent") == before
    assert pg.evaluate(_WORDS_UNDER)[0] == 0
    # Backspace just past a jump takes the letter before it, and only that.
    # The whole text is compared, not the piece in front of the jump: the
    # letter is the space between two words, and the jump moves on past the
    # word they make when that fits in front of the picture
    was, at = pg.evaluate("""() => {const tx=document.querySelector('.lb-live .lb-tx');
      const g=tx.querySelector('lb-gap'),r=document.createRange();
      r.setStart(tx,0);r.setEndBefore(g);const at=r.toString().length;
      r.setStartAfter(g);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      return [tx.textContent,at];}""")
    pg.keyboard.press("Backspace")
    time.sleep(0.5)
    now = pg.evaluate("document.querySelector('.lb-live .lb-tx').textContent")
    assert now == was[:at - 1] + was[at:], (was[at - 8:at + 8], now[at - 8:at + 8])
    # ...and the text still jumps the picture, with words on both sides of it
    under, left, right = pg.evaluate(_WORDS_UNDER)
    assert under == 0 and left > 20 and right > 20, (under, left, right)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    stored = _deck(pg, "JSON.stringify(p.flow)")
    assert "gap" not in stored
    # Largest side only: the words go down one side again
    pg.mouse.click(ir[0], ir[1])
    time.sleep(0.6)
    pg.evaluate("""() => {const s=document.getElementById('lb-wside');s.value='big';
      s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(1.5)
    assert _deck(pg, "p.slides[0].annots.filter(a=>a.k==='image')[0].wside") == "big"
    under, left, right = pg.evaluate(_WORDS_UNDER)
    assert under == 0 and min(left, right) == 0 and max(left, right) > 20, \
        (under, left, right)
    assert pg.evaluate("document.querySelectorAll('.lb-live lb-gap').length") == 0


def test_a_word_files_drawings_equations_and_letter_page_come_in(page):
    """A .docx's floating picture lands at its paragraph with its wrap; a
    text box, a shape and a line land where Word put them; a chart becomes a
    native chart; equations become LaTeX the page typesets; a Letter page
    stays Letter; and nothing is reported as left out."""
    import base64

    from docx_drawings_fixture import build
    pg, ctx, errors = page
    pg.evaluate("""async (b64) => {const bin=atob(b64);
      const u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'drawings.docx'));}""",
                base64.b64encode(build()).decode())
    time.sleep(4)
    assert not pg.evaluate("!!document.querySelector('#ask-dlg:not([hidden])')"), \
        "nothing is left out, so nothing is asked"
    time.sleep(5)
    st = _deck(pg, """{page:p.page,n:p.slides.length,objs:p.slides.flatMap((s,k)=>
      s.annots.filter(a=>!a.flow).map(a=>({k:a.k,pg:k,wrap:a.wrap||'',
        wside:a.wside||'',shape:a.shape||'',text:a.text||'',fill:a.fillc||a.bgc||'',
        color:a.color||'',head:a.head||'',ct:a.ct||'',cats:a.cats||null,
        series:(a.series||[]).map(s=>[s.name,s.ys.join('/'),s.color||''])}))),
      text:p.flow.text||''}""")
    assert st["page"] == "ltp"
    kinds = {o["k"] + ":" + (o["shape"] or o["ct"]): o for o in st["objs"]}
    im = kinds["image:"]
    assert (im["pg"], im["wrap"], im["wside"]) == (0, "square", "")
    tb = kinds["text:"]
    assert (tb["text"], tb["fill"], tb["wrap"]) == \
        ("A text box from Word", "#ccffff", "tb")
    el = kinds["rect:ellipse"]
    assert (el["fill"], el["wrap"]) == ("#3366ff", "front")
    ln = kinds["arrow:"]
    assert (ln["color"], ln["head"]) == ("#c00000", "triangle")
    ch = kinds["chart:bar"]
    assert ch["cats"] == ["Jan", "Feb", "Mar"]
    assert ch["series"] == [["Leeds", "82/61/64", "#4472c4"],
                            ["York", "55/41/47", "#ed7d31"]]
    assert r"$\sum_{i=1}^{n}" in st["text"] and r"\alpha" in st["text"]
    assert r"$$x=\frac{-b\pm" in st["text"] and r"\sqrt{" in st["text"]
    # typeset, both of them
    assert pg.evaluate(
        "document.querySelectorAll('.lb-live mjx-container').length") >= 2
    # the picture at its paragraph (10 pt below its top), words on both
    # sides of it and none under it
    pos = pg.evaluate("""() => {const pg=document.querySelector('#deck-stage .sv-live')
      .getBoundingClientRect();
      const p=document.querySelectorAll('.lb-live .lb-tx p')[2];
      const im=document.querySelector('#deck-stage .sv-live .an-item.an-image')
        .getBoundingClientRect();
      return [(p.getBoundingClientRect().top-pg.top)/pg.height,
              (im.top-pg.top)/pg.height];}""")
    assert abs(pos[1] - pos[0] - 10 / 792) < 0.006, pos
    under, left, right = pg.evaluate(_WORDS_UNDER)
    assert under == 0 and left > 10 and right > 10, (under, left, right)
    # the chart is too tall for what is left of page 1: its line went on
    assert st["n"] == 2
    assert pg.evaluate("""() => {
      const p=document.querySelector('.lb-live .lb-tx p[data-obj]');
      const pages=[...document.querySelectorAll('#deck-stage .slide')]
        .map(s=>s.getBoundingClientRect()).sort((a,b)=>a.top-b.top);
      const t=p.getBoundingClientRect().top;
      return pages.findIndex(r=>t>=r.top-1&&t<r.bottom);}""") == 1


def test_a_new_logbook_is_on_auto_and_holds_no_faint_words(page):
    # a new logbook has no page colour of its own: Auto means the app
    # theme's paper on screen (white on paper)
    pg, ctx, _ = page
    _new_logbook(pg)
    assert _deck(pg, "((p.tokens||{}).c||{}).page||''") == ""
    paper = pg.evaluate("""()=>{const d=document.createElement('i');
      d.style.color=getComputedStyle(document.body).getPropertyValue(
        '--paper');document.body.appendChild(d);
      const c=getComputedStyle(d).color;d.remove();return c;}""")
    assert pg.evaluate("""getComputedStyle(document.querySelector(
      '#deck-stage .slide')).backgroundColor""") == paper
    # an empty page is empty: no prompt drawn on its first line
    hint = """() => {const t=document.querySelector('.lb-live .lb-tx');
      const els=[t].concat([...t.querySelectorAll(':scope>p')]);
      return els.map(e=>getComputedStyle(e,'::before').content)
        .filter(c=>c!=='none'&&c!=='normal');}"""
    assert pg.evaluate(hint) == []
    pg.keyboard.type("A", delay=0)
    time.sleep(0.3)
    assert pg.evaluate(hint) == []


def test_new_logbook_asks_for_a_name(page):
    pg, _, _ = page
    pg.evaluate("document.getElementById('pr-newlog').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", "Field notes")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    assert _deck(pg, "p.name") == "Field notes"


def test_selection_marks_and_indent_shortcut_follow_the_caret(page):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("First")
    pg.keyboard.press("Control+b")
    pg.keyboard.type(" bold")
    time.sleep(0.3)
    state = pg.evaluate("""() => ({
      pressed:document.getElementById('fmt-bold').getAttribute('aria-pressed'),
      query:document.queryCommandState('bold'),
      active:document.activeElement.className,
      html:document.querySelector('.lb-live .lb-tx').innerHTML,
      colours:!!document.querySelector('#fmt-txquick .qk-sw')?.offsetParent
    })""")
    assert state["pressed"] == "true", state
    assert state["colours"], state
    pg.keyboard.press("Control+b")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Second")
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    time.sleep(0.2)
    assert pg.evaluate("document.querySelector('.lb-st[data-st=h1]')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.evaluate("document.querySelector('.lb-st').click()")
    pg.keyboard.press("Control+Alt+]")
    time.sleep(0.4)
    assert pg.evaluate("""() => {
      const p=document.querySelectorAll('.lb-live .lb-tx p');
      return p.length>1 && Number(p[1].dataset.lvl||0)>0;
    }""")


def test_logbook_page_numbers_shrink_with_zoom(page):
    pg, _, _ = page
    _new_logbook(pg)
    size = """() => parseFloat(getComputedStyle(
      document.querySelector('#deck-stage .slide-foot')).fontSize)"""
    before = pg.evaluate(size)
    pg.evaluate("document.getElementById('zoom-out').click()")
    time.sleep(0.5)
    assert pg.evaluate(size) < before


def test_logbook_has_no_large_space_after_its_last_page(page):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("A short note")
    time.sleep(0.5)
    data = pg.evaluate("""() => {
      const s=document.getElementById('deck-stage');
      const pages=[...s.querySelectorAll(':scope>.slide,:scope>.sv-pic')];
      const last=pages[pages.length-1].getBoundingClientRect();
      const top=s.getBoundingClientRect().top;
      const els=[...s.querySelectorAll('*')].map(e=>({
        cls:typeof e.className==='string'?e.className:'',
        bottom:e.getBoundingClientRect().bottom}));
      els.sort((a,b)=>b.bottom-a.bottom);
      return {gap:s.scrollHeight-(last.bottom-top+s.scrollTop),
        ends:els.slice(0,8),last:last.bottom,top:top,scroll:s.scrollTop};
    }""")
    assert data["gap"] < 100, data


def test_a_logbooks_own_right_click_menu(page):
    """The right-click menu in a logbook is a writer's menu, not the
    slide's: Shift+right-click in the text (a caret or highlighted text)
    offers items for plain text including "Heading 1", and the bar beside
    highlighted text has the paragraph's style too. A plain right-click on
    the words is the browser's own menu, for its spelling."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("First line here")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Second line")
    time.sleep(0.6)
    # a plain caret: the menu still comes
    _caret_at(pg, 0, 3)
    c = pg.evaluate("""() => {const r=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[0].getBoundingClientRect();
      return [r.left+20,r.top+r.height/2];}""")
    # a plain right-click on the words leaves the browser's menu to come
    pg.mouse.click(c[0], c[1], button="right")
    time.sleep(0.4)
    assert not pg.evaluate("!!document.getElementById('lb-menu')")
    pg.keyboard.down("Shift")
    pg.mouse.click(c[0], c[1], button="right")
    pg.keyboard.up("Shift")
    time.sleep(0.4)
    heads = pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-h')]"
                        ".map(h=>h.textContent)")
    assert heads[:4] == ["Clipboard", "Paragraph style", "Paragraph", "Align"]
    assert "Insert" in heads
    text = pg.evaluate("document.getElementById('lb-menu').textContent")
    assert "Animation" not in text and "Bring to front" not in text
    assert "Outdent" in text and "Heading 1" in text
    # nothing highlighted: Cut and Copy are there, greyed
    assert pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-b')]"
                       ".find(b=>b.textContent.trim()==='Cut').disabled")
    pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-b')]"
                ".find(b=>b.textContent.trim()==='Heading 1').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx p')"
                       "[0].getAttribute('data-st')") == "h1"
    assert not pg.evaluate("!!document.getElementById('lb-menu')")
    # highlighted words: the bar has a Paragraph row, and its menu has
    # the words' own section
    pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[1];const t=p.firstChild;
      const r=document.createRange();r.setStart(t,0);r.setEnd(t,6);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      document.dispatchEvent(new Event('selectionchange'));}""")
    time.sleep(0.6)
    assert pg.evaluate("!document.querySelector('#mini-tb .mini-lbrow').hidden")
    pg.evaluate("[...document.querySelectorAll('#mini-tb .mini-pst')]"
                ".find(b=>b.textContent==='Quote').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx p')"
                       "[1].getAttribute('data-st')") == "quote"


def test_select_all_keeps_the_bar_by_the_words(page):
    """With all the text selected, the bar beside it must not cover the tabs.
    With text running past the view, it sits by the visible line at the end
    of the selection, below the ribbon."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for k in range(45):
        pg.keyboard.type(f"Line number {k} of a long document")
        pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.keyboard.press("Control+a")
    time.sleep(0.8)
    where = pg.evaluate("""() => {const m=document.getElementById('mini-tb');
      const r=m.getBoundingClientRect(),
        rib=document.getElementById('edit-tools').getBoundingClientRect(),
        st=document.getElementById('deck-stage').getBoundingClientRect();
      return [m.hidden,r.top,rib.bottom,r.bottom,st.bottom];}""")
    hidden, top, ribbon, bottom, stage = where
    assert not hidden
    # below the ribbon, and over the page -- not the tabs under it
    assert top >= ribbon and bottom <= stage, where


def test_a_picture_in_line_aligns_by_its_line_and_no_present_tab(page):
    """An inline picture takes its line's alignment, so the left-align
    button works on it, and a logbook's ribbon has no Present tab."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words before the picture. " * 6, delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate(PICTURE)
    time.sleep(3)
    assert pg.evaluate(WHERE)["wrap"] == "inline"
    # no Present tab, and no Present all files in a logbook
    assert pg.evaluate("""() => {const t=document.getElementById(
      'rbn-tab-present');return !t||!t.offsetWidth;}""")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.evaluate("""() => document.querySelector(
      '#deck-stage>.slide .an-item.an-image').scrollIntoView({block:'center'})""")
    time.sleep(0.5)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide .an-item.an-image').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.6)
    line = "document.querySelector('.lb-body.lb-live .lb-tx p[data-obj]')"
    pg.evaluate("document.querySelector('.al-sm[data-al-do=right]').click()")
    time.sleep(1.2)
    assert pg.evaluate(line + ".getAttribute('data-al')") == "r"
    right_x = pg.evaluate("SemApp.deckPres().slides.flatMap(s=>s.annots)"
                          ".find(o=>o.k==='image').x")
    pg.evaluate("document.querySelector('.al-sm[data-al-do=left]').click()")
    time.sleep(1.2)
    assert not pg.evaluate(line + ".getAttribute('data-al')")
    left_x = pg.evaluate("SemApp.deckPres().slides.flatMap(s=>s.annots)"
                         ".find(o=>o.k==='image').x")
    assert left_x < right_x
    assert pg.evaluate("document.getElementById('al-lab').textContent"
                       ) == "Align to the margins"
    if os.environ.get("JUNOVIEW_SHOT"):
        pg.screenshot(path=os.environ["JUNOVIEW_SHOT"])


SAMPLE = """() => {window.__jvs=[];const go=()=>{const tx=document.querySelector(
  '.lb-body.lb-live .lb-tx');const ps=tx?[...tx.querySelectorAll('p')]:[];
  const ob=tx&&tx.querySelector('p[data-obj]');
  const after=ob&&ob.nextElementSibling;
  if(after) window.__jvs.push(Math.round(after.getBoundingClientRect().top
    -ob.getBoundingClientRect().top));
  if(window.__jvs.length<400) requestAnimationFrame(go);};
  requestAnimationFrame(go);}"""


def test_backspace_after_a_picture_does_not_move_the_words(page):
    """The line after a picture stays below it on every frame while
    backspacing, so the text does not jump up the page and back."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words before the picture. " * 4, delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate(PICTURE)
    time.sleep(3)
    pg.keyboard.type("Words after the picture that we will delete", delay=0)
    time.sleep(1.2)
    gap0 = pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx'),ob=tx.querySelector('p[data-obj]');
      return Math.round(ob.nextElementSibling.getBoundingClientRect().top
        -ob.getBoundingClientRect().top);}""")
    assert gap0 > 40, gap0
    pg.evaluate(SAMPLE)
    for _ in range(12):
        pg.keyboard.press("Backspace")
        time.sleep(0.05)
    time.sleep(1.5)
    seen = pg.evaluate("window.__jvs")
    assert seen and min(seen) >= gap0 - 2, (gap0, sorted(set(seen))[:8])


SAMPLE_FLOAT = """() => {window.__jvs=[];const go=()=>{
  const img=document.querySelector('#deck-stage .an-item.an-image');
  const tx=document.querySelector('.lb-body.lb-live .lb-tx');
  const p=tx&&[...tx.querySelectorAll('p')].find(q=>/Words after/.test(
    q.textContent));
  if(img&&p) window.__jvs.push(Math.round(p.getBoundingClientRect().top
    -img.getBoundingClientRect().bottom));
  if(window.__jvs.length<400) requestAnimationFrame(go);};
  requestAnimationFrame(go);}"""


@pytest.mark.parametrize("wrap", ["tb", "square"])
def test_backspace_beside_a_wrapped_picture_does_not_move_the_words(
        page, wrap):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words before the picture. " * 4, delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate(PICTURE)
    time.sleep(3)
    pg.keyboard.type("Words after the picture that we will delete " * 3,
                     delay=0)
    time.sleep(1)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.evaluate("""() => document.querySelector(
      '#deck-stage>.slide .an-item.an-image').scrollIntoView({block:'center'})""")
    time.sleep(0.4)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide .an-item.an-image').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.5)
    pg.evaluate(f"document.querySelector('.lb-wrap[data-wrap={wrap}]').click()")
    time.sleep(1.5)
    # the caret at the end of the words after the picture
    pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');const ps=[...tx.querySelectorAll('p')];
      const i=ps.findIndex(q=>/Words after/.test(q.textContent));
      const p=ps[i];if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      const r=document.createRange();r.selectNodeContents(p);r.collapse(false);
      const s=getSelection();s.removeAllRanges();s.addRange(r);tx.focus();}""")
    time.sleep(0.6)
    pg.evaluate(SAMPLE_FLOAT)
    time.sleep(0.3)
    base = pg.evaluate("window.__jvs.slice(-1)[0]")
    for _ in range(15):
        pg.keyboard.press("Backspace")
        time.sleep(0.05)
    time.sleep(1.5)
    seen = pg.evaluate("window.__jvs")
    assert min(seen) >= min(base, 0) - 4, (wrap, base, sorted(set(seen))[:10])


def test_backspace_into_a_pictures_line_keeps_the_picture(page):
    """...backspacing on past the start of the line after a picture's own
    line: the words stay below the picture, and the picture stays."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words before the picture. " * 4, delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate(PICTURE)
    time.sleep(3)
    pg.keyboard.type("abc", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Next line stays put", delay=0)
    time.sleep(1.2)
    pg.evaluate("""() => {window.__jvs=[];const go=()=>{
      const img=document.querySelector('#deck-stage .an-item.an-image');
      const tx=document.querySelector('.lb-body.lb-live .lb-tx');
      const p=tx&&[...tx.querySelectorAll('p')].find(q=>/Next line/.test(
        q.textContent));
      if(img&&p) window.__jvs.push(Math.round(p.getBoundingClientRect().top
        -img.getBoundingClientRect().bottom));
      else window.__jvs.push(img?'nop':'noimg');
      if(window.__jvs.length<300) requestAnimationFrame(go);};
      requestAnimationFrame(go);}""")
    # to the end of "abc", then back past its start
    pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');const p=[...tx.querySelectorAll('p')]
      .find(q=>q.textContent==='abc');const r=document.createRange();
      r.selectNodeContents(p);r.collapse(false);const s=getSelection();
      s.removeAllRanges();s.addRange(r);tx.focus();}""")
    time.sleep(0.4)
    for _ in range(5):
        pg.keyboard.press("Backspace")
        time.sleep(0.12)
    time.sleep(1.5)
    seen = pg.evaluate("window.__jvs")
    nums = [v for v in seen if isinstance(v, int)]
    assert "noimg" not in seen
    assert pg.evaluate("SemApp.deckPres().slides.flatMap(s=>s.annots)"
                       ".some(o=>o.k==='image')")
    assert nums and min(nums) >= 0, sorted(set(map(str, seen)))[:12]
    # the picture keeps its own line
    assert pg.evaluate("SemApp.deckPres().slides.flatMap(s=>s.annots)"
                       ".find(o=>o.k==='image').wrap") == "inline"


LINES_IN_GAPS = """() => {const sl=[...document.querySelectorAll('#deck-stage .slide')]
  .map(e=>e.getBoundingClientRect()).filter(r=>r.height).sort((a,b)=>a.top-b.top);
  const gaps=[];for(let i=0;i+1<sl.length;i++)
    if(sl[i+1].top>sl[i].bottom+1) gaps.push([sl[i].bottom,sl[i+1].top]);
  const tx=document.querySelector('.lb-body.lb-live .lb-tx');let bad=[];
  tx.querySelectorAll('p').forEach(p=>{const r=document.createRange();
    r.selectNodeContents(p);[...r.getClientRects()].forEach(q=>{
      if(!q.height||!q.width) return;
      gaps.forEach(g=>{if(q.bottom>g[0]+1&&q.top<g[1]-1)
        bad.push(p.textContent.slice(0,14));});});});
  return {gaps:gaps.length,bad:bad};}"""


def test_zooming_a_logbook_keeps_lines_off_the_page_gaps(page):
    """Zooming a logbook in and out does not leave lines across the gap
    between two pages."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for k in range(70):
        pg.keyboard.type(f"Line {k} of words that run on to fill a page",
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(2)
    before = pg.evaluate(LINES_IN_GAPS)
    assert before["gaps"] >= 1 and not before["bad"], before
    for clicks, btn in ((3, "zoom-in"), (5, "zoom-out")):
        for _ in range(clicks):
            pg.evaluate(f"document.getElementById('{btn}').click()")
            time.sleep(0.3)
        time.sleep(1.5)
        got = pg.evaluate(LINES_IN_GAPS)
        assert not got["bad"], (btn, got)


def test_bold_italic_and_underline_at_a_caret_style_the_next_words(page):
    """With no text highlighted, B, I and U apply to the caret's next words,
    as Ctrl+B does, and leave the running text's object alone. (On a slide's
    text box they apply to every word of the selected box; in a logbook the
    box is the running text, whose object has b/i/u that nothing reads.)"""
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Alpha beta")
    time.sleep(0.3)
    _caret_at(pg, 0, 5)
    for btn in ("fmt-bold", "fmt-ital", "fmt-under"):
        pg.evaluate(f"document.getElementById('{btn}').click()")
        time.sleep(0.3)
    pg.keyboard.type("Z")
    time.sleep(0.4)
    z = pg.evaluate("""() => {const t=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')][0];const w=document.createTreeWalker(t,4);
      let n;while((n=w.nextNode())) if(n.nodeValue.indexOf('Z')>=0) break;
      const up=[];let e=n&&n.parentElement;
      while(e&&e!==t){up.push(e.tagName);e=e.parentElement;}
      return up;}""")
    assert {"B", "I", "U"} <= set(z), z
    box = _deck(pg, "p.slides[0].annots.find(a=>a.flow)")
    assert not any(box.get(k) for k in ("b", "i", "u", "strike")), box
