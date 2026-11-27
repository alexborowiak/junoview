"""\\ref and Insert reference across a project, in a real Chromium.

A project of three presentations, the one on screen ("Intro") holding a
captioned picture, a box of words and an equation, another ("Methods",
closed) three captioned figures from a notebook. Typed in a box,
`\\ref{sea` lists the one figure whose caption says "Sea"; Enter puts the
whole reference in (one step of the box's undo: Ctrl+Z gives back what was
typed) and gives the figure a label; left, the box reads "see 1". A figure
put before it makes it read 2; a copy of the figure takes no label and the
reference still reads 2; cut to another slide with its caption it still
resolves; deleted, the box says "[missing fig:...]" (no "???", no
backslash) and Ctrl+Z brings it back. Insert reference lists every file's
figures: picking Methods' Figure 3 reads "Figure 3 in Methods" and gives
Methods' figure a label, and a figure added before it there makes it 4.
The PowerPoint export carries "Figure 1" and an equation's "(1)", never a
`\\ref`. `Figs.~\\cref{a,b}` reads "Figs.<nbsp>figs. 1 and 2"; `\\cite{`
lists the project's .bib keys. A label minted for a file another window
is editing reaches that window's copy and outlives its next edit. The
Text tab's row does not wrap at 1320, 1280, 1200 or 1100 px.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import io
import json
import os
import struct
import time
import zipfile
import zlib
from pathlib import Path

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    deck,
    launch,
    open_from_file_control,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

INTRO, METHODS, RESULTS = ("Climate - Intro", "Climate - Methods",
                           "Climate - Results")


def _png(w: int, h: int, rgb: tuple) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


MAP = "data:image/png;base64," + base64.b64encode(
    _png(40, 30, (40, 120, 200))).decode()


def _cap(of: str, words: str, y: float) -> dict:
    return {"k": "text", "x": 10, "y": y, "w": 30, "h": 6, "size": 2.2,
            "style": "caption", "capOf": of, "text": "Figure {fig}. " + words}


def _library(path: Path) -> Path:
    intro = deck(INTRO, 3)
    s0 = intro["slides"][0]
    s0["annots"] = [
        {"k": "image", "x": 10, "y": 20, "w": 30, "h": 22, "src": MAP,
         "cap": "fa1"},
        _cap("fa1", "Sea ice extent", 44),
        {"k": "text", "x": 50, "y": 20, "w": 44, "h": 10, "size": 3,
         "text": "Words"}]
    intro["slides"][1]["annots"] = [
        {"k": "text", "x": 20, "y": 30, "w": 50, "h": 12, "size": 3,
         "maths": 1, "text": "$$ a = b $$", "lbl": "eq:ab", "bg": 0,
         "align": "center"}]
    methods = deck(METHODS, 3)
    for i, w in enumerate(["Melt ponds", "Albedo", "Ridges"]):
        methods["slides"][i]["annots"] = [
            {"k": "cell", "x": 10, "y": 20, "w": 30, "h": 30,
             "ref": f"sea_ice::fig{i}", "cap": f"fm{i}"},
            _cap(f"fm{i}", w, 52)]
    results = deck(RESULTS, 2)
    proj = {"name": "Climate", "kind": "binder", "slides": [],
            "members": [{"deck": INTRO, "own": 1},
                        {"deck": METHODS, "own": 1, "loc": "chapters"},
                        {"deck": RESULTS, "own": 1, "loc": "chapters"}],
            "at": INTRO, "play": "one", "dirs": ["images", "chapters"],
            "files": [{"id": "fbib1", "path": "references.bib",
                       "type": "text/x-bibtex",
                       "text": "@article{smith2020,\n  author = {Smith, Jo},"
                               "\n  title = {Sea ice},\n  year = {2020},\n"
                               "  journal = {Nature}\n}\n"}]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        intro, methods, results, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = _library(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


def _boot(ctx, url, errors, w=1320):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'"
                         "&&typeof SemApp.refTargets==='function'",
                         timeout=60000)
    time.sleep(0.8)
    return pg


def _open_library(pg, lib):
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    time.sleep(1.2)
    # the project opens with nothing open, on File control
    open_from_file_control(pg)


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800},
                              accept_downloads=True)
    ctx.add_init_script(INIT)
    errors: list[str] = []
    pg = _boot(ctx, url, errors)
    _open_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _go(pg, i):
    pg.evaluate("(i)=>SemApp.deckGo(i)", i)
    time.sleep(0.5)


def _edit_end(pg, idx):
    """the caret at the end of box `idx`'s words, the box open"""
    pg.evaluate("""(i)=>{const it=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"]');const tx=it.querySelector('.an-tx');
      if(tx._beginEdit) tx._beginEdit();tx.focus();
      const r=document.createRange();r.selectNodeContents(tx);r.collapse(false);
      getSelection().removeAllRanges();getSelection().addRange(r);}""", idx)
    time.sleep(0.2)


def _box(pg, idx):
    return pg.evaluate("""(i)=>{const it=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"] .an-tx');
      return it?it.innerText.replace(/\\s+/g,' ').trim():null;}""", idx)


def _rows(pg):
    return pg.evaluate("""()=>{const p=document.getElementById('ref-pop');
      return (p&&!p.hidden)?[...p.querySelectorAll('.ref-pop-row')]
        .map(r=>r.textContent):null;}""")


def _annots(pg, si=None):
    return pg.evaluate("""(si)=>{const p=SemApp.deckPres();
      const s=p.slides[si==null?(SemApp.deckState()||{}).slide:si];
      return JSON.parse(JSON.stringify(s.annots||[]));}""", si)


def _leave(pg):
    pg.keyboard.press("Escape")
    time.sleep(0.5)


def _pick(pg, idx, add=False):
    xy = pg.evaluate("""(i)=>{const r=document.querySelector('.annot-layer '
      +'.an-item[data-idx="'+i+'"]').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", idx)
    if add:
        pg.keyboard.down("Shift")
    pg.mouse.click(xy[0], xy[1])
    if add:
        pg.keyboard.up("Shift")
    time.sleep(0.3)


def _type_a_reference(pg):
    """'see \\ref{sea', Enter: the slide box holds the whole reference"""
    _go(pg, 0)
    _edit_end(pg, 2)
    pg.keyboard.type(" see \\ref{sea", delay=0)
    time.sleep(0.4)
    return _rows(pg)


def test_typing_a_reference_lists_mints_and_undoes(page):
    pg = page
    rows = _type_a_reference(pg)
    assert rows is not None and len(rows) == 1, rows
    assert "Figure 1" in rows[0] and "Sea ice extent" in rows[0]
    paras = pg.evaluate("document.querySelectorAll('.annot-layer "
                        ".an-item[data-idx=\"2\"] .an-tx p').length")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    assert _rows(pg) is None
    # the whole token, and the figure has a label now
    assert _box(pg, 2) == "Words see \\ref{fig:sea-ice-extent}"
    assert pg.evaluate("document.querySelectorAll('.annot-layer "
                       ".an-item[data-idx=\"2\"] .an-tx p').length") == paras
    assert _annots(pg, 0)[0]["lbl"] == "fig:sea-ice-extent"
    # one Ctrl+Z gives back what was typed, and the list does not come back
    pg.keyboard.press("Control+z")
    time.sleep(0.3)
    assert _box(pg, 2) == "Words see \\ref{sea"
    pg.keyboard.press("Control+y")
    time.sleep(0.3)
    assert _box(pg, 2) == "Words see \\ref{fig:sea-ice-extent}"
    # Escape while the list is open closes it and keeps the words
    pg.keyboard.type(" \\autoref{", delay=0)
    time.sleep(0.3)
    assert _rows(pg)
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    assert _rows(pg) is None
    assert _box(pg, 2).endswith("\\autoref{")
    for _ in range(10):
        pg.keyboard.press("Backspace")
    time.sleep(0.2)
    # left, it reads as the number; stored, it is still the token
    _leave(pg)
    assert _box(pg, 2) == "Words see 1"
    a = _annots(pg, 0)[2]
    assert "\\ref{fig:sea-ice-extent}" in a["text"] and "see 1" not in a["text"]


def test_a_reference_follows_its_figure(page):
    pg = page
    _type_a_reference(pg)
    pg.keyboard.press("Enter")
    time.sleep(0.3)
    _leave(pg)
    _leave(pg)
    # a figure put before it: it reads 2
    pg.evaluate("""()=>{const s=SemApp.deckPres().slides[0];
      s.annots.push({k:'image',x:10,y:2,w:10,h:8,src:s.annots[0].src,
        cap:'fz9'},{k:'text',x:22,y:4,w:20,h:5,capOf:'fz9',
        text:'Figure {fig}. Before'});SemApp.refRedraw();}""")
    time.sleep(0.6)
    assert _box(pg, 2) == "Words see 2"
    # a copy of the figure takes no label, and the reference still reads 2
    _pick(pg, 0)
    pg.keyboard.press("Control+c")
    time.sleep(0.2)
    pg.keyboard.press("Control+v")
    time.sleep(0.6)
    an = _annots(pg, 0)
    imgs = [a for a in an if a["k"] == "image"]
    assert len(imgs) == 3
    assert [a.get("lbl") for a in imgs].count("fig:sea-ice-extent") == 1
    assert _box(pg, 2) == "Words see 2"
    pg.keyboard.press("Delete")       # the copy goes again
    time.sleep(0.4)
    # cut with its caption to the last slide: it still resolves
    _pick(pg, 0)
    _pick(pg, 1, add=True)
    pg.keyboard.press("Control+x")
    time.sleep(0.4)
    _go(pg, 2)
    pg.keyboard.press("Control+v")
    time.sleep(0.6)
    moved = [a for a in _annots(pg, 2) if a.get("lbl")]
    assert moved and moved[0]["lbl"] == "fig:sea-ice-extent"
    # (the figure before it is 1 still, so it is 2 on its new slide)
    _go(pg, 0)
    words = pg.evaluate("document.querySelector('.annot-layer').innerText")
    assert "Words see 2" in words, words
    # deleted: it says so, with no backslash and no "???"
    _go(pg, 2)
    idx = [i for i, a in enumerate(_annots(pg, 2)) if a.get("lbl")][0]
    _pick(pg, idx)
    pg.keyboard.press("Delete")
    time.sleep(0.4)
    _go(pg, 0)
    words = pg.evaluate("document.querySelector('.annot-layer').innerText")
    assert "see [missing fig:sea-ice-extent]" in words, words
    assert "???" not in words and "\\" not in words
    # ...and Ctrl+Z brings it back
    _go(pg, 2)
    pg.keyboard.press("Control+z")
    time.sleep(0.6)
    _go(pg, 0)
    assert "see 2" in pg.evaluate(
        "document.querySelector('.annot-layer').innerText")


def _dlg_rows(pg):
    return pg.evaluate("""()=>{const d=document.getElementById('ref-dlg');
      return (d&&!d.hidden)?[...d.querySelectorAll('.ref-dlg-row')]
        .map(r=>r.querySelector('.ref-dlg-n').textContent+' | '
          +r.querySelector('.ref-dlg-w').textContent):null;}""")


def test_insert_reference_reaches_another_file(page):
    pg = page
    _go(pg, 0)
    _edit_end(pg, 2)
    pg.keyboard.type(" see ", delay=0)
    # the door notes the caret as it is pressed
    pg.evaluate("""()=>{const b=document.getElementById('tx-ref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));
      b.click();}""")
    time.sleep(0.6)
    rows = _dlg_rows(pg)
    assert rows and "Figure 1 | Sea ice extent" in rows
    # every file's, under its name: Methods' Figure 3 too
    assert "Figure 3 | Ridges" in rows, rows
    # the file headings: this one first
    heads = pg.evaluate("[...document.querySelectorAll('#ref-dlg .ref-dlg-file')]"
                        ".map(h=>h.textContent)")
    assert heads[0] == "This file" and "Methods" in heads
    # Figures only, then pick Methods' Figure 3
    pg.evaluate("""()=>[...document.querySelectorAll('#ref-dlg .ref-chip')]
      .find(b=>b.textContent==='Figures').click()""")
    time.sleep(0.3)
    assert all(r.startswith("Figure") for r in _dlg_rows(pg))
    pg.evaluate("""()=>[...document.querySelectorAll('#ref-dlg .ref-dlg-row')]
      .find(r=>r.textContent.indexOf('Ridges')>=0).click()""")
    time.sleep(0.8)
    assert pg.evaluate("document.getElementById('ref-dlg').hidden")
    a = _annots(pg, 0)[2]
    assert a["text"].endswith("see \\autoref{fig:ridges}"), a["text"]
    assert _box(pg, 2) == "Words see Figure 3 in Methods"
    # Methods, closed, has its label
    lbls = pg.evaluate("""(n)=>SemApp.refTargets().filter(t=>t.file===n
      &&t.kind==='figure').map(t=>[t.n,t.lbls[0]||''])""", METHODS)
    assert [3, "fig:ridges"] in lbls
    # a figure added before it in Methods: it reads 4
    pg.evaluate("""(n)=>SemApp.refDeckEdit(n,function(d){
      d.slides[0].annots.unshift({k:'cell',x:60,y:2,w:10,h:10,
        ref:'sea_ice::figz',cap:'fmz'},{k:'text',x:60,y:14,w:20,h:5,
        capOf:'fmz',text:'Figure {fig}. First'});return true;})""", METHODS)
    pg.evaluate("SemApp.refRedraw()")
    time.sleep(0.6)
    assert _box(pg, 2) == "Words see Figure 4 in Methods"


def test_lists_and_citations(page):
    pg = page
    pg.evaluate("""()=>{const s=SemApp.deckPres().slides[0];
      s.annots.push({k:'image',x:60,y:60,w:10,h:8,src:s.annots[0].src,
        cap:'fb2'},{k:'text',x:60,y:70,w:20,h:5,capOf:'fb2',
        text:'Figure {fig}. Second'});
      s.annots[0].lbl='a';s.annots[3].lbl='b';
      s.annots[2].text='Figs.~\\\\cref{a,b} and \\\\Cref{a,b,eq:ab}';
      SemApp.refRedraw();}""")
    time.sleep(0.6)
    raw = pg.evaluate("""()=>document.querySelector('.annot-layer '
      +'.an-item[data-idx="2"] .an-tx').textContent""")
    assert raw == ("Figs.\u00a0figs. 1 and 2 and Figures 1 and 2 and "
                   "Equation (1)"), raw
    # \\cite{ lists the project's .bib keys
    _edit_end(pg, 2)
    pg.keyboard.type(" \\cite{smi", delay=0)
    time.sleep(0.4)
    rows = _rows(pg)
    assert rows and any("smith2020" in r for r in rows), rows
    pg.keyboard.press("Tab")
    time.sleep(0.3)
    assert _box(pg, 2).endswith("\\cite{smith2020}")
    _leave(pg)


def test_an_equation_wears_its_number_and_the_pptx_carries_it(page):
    pg = page
    _go(pg, 1)
    assert pg.evaluate("document.querySelector('.annot-layer .an-eqno')"
                       ".textContent") == "(1)"
    # a reference to it, and to the figure, in a box on this slide
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.slides[0].annots[0].lbl=
      'fig:ice';p.slides[1].annots.push({k:'text',x:10,y:70,w:80,h:8,size:3,
      text:'See \\\\autoref{fig:ice} and \\\\eqref{eq:ab}.'});
      SemApp.refRedraw();}""")
    time.sleep(0.6)
    assert _box(pg, 1) == "See Figure 1 and (1)."
    # as PowerPoint's own maths, or (with no MathJax) as its characters,
    # which the export says first
    z = _pptx(pg)
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert "See Figure 1 and (1)." in xml
    assert "(1)" in xml.split("See Figure")[0]         # the equation's
    assert "\\ref" not in xml and "\\autoref" not in xml and "eqref" not in xml


def test_the_text_row_does_not_wrap(page):
    pg = page
    pg.evaluate("document.getElementById('rbn-tab-text').click()")
    time.sleep(0.4)
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        time.sleep(0.8)
        got = pg.evaluate("""()=>{const b=document.getElementById('tx-ref');
          const r=b.getBoundingClientRect();
          const rows=[...document.querySelectorAll('.edit-tools.ribbon .rbn-grp')]
            .filter(g=>g.offsetWidth&&getComputedStyle(g).display!=='none');
          const tops=[...new Set(rows.map(g=>
            Math.round(g.getBoundingClientRect().top)))];
          return {shown:r.width>0,words:b.textContent.trim(),
            icon:!!b.querySelector('svg,.bic'),tops:tops.length,
            right:Math.max(...rows.map(g=>g.getBoundingClientRect().right)),
            vw:document.documentElement.clientWidth};}""")
        assert got["tops"] == 1, (w, got)
        assert got["right"] <= got["vw"] + 1, (w, got)
        if got["shown"]:
            assert got["words"] == "Cross-reference" and got["icon"], (w, got)


# ---- more cross-reference cases ---------------------------------------
def _set_text(pg, si, i, text):
    pg.evaluate("""([si,i,t])=>{const a=SemApp.deckPres().slides[si].annots[i];
      a.text=t;delete a.html;SemApp.refRedraw();}""", [si, i, text])
    time.sleep(0.5)


def test_a_natbib_citation_opens_as_its_token(page):
    """\\citep (and \\citet, \\citeauthor...) is a token like \\cite: the
    box opens showing it, and an edit keeps it -- it opened as "[1]" and
    the first edit stored "[1]" in place of the citation, for good"""
    pg = page
    _set_text(pg, 0, 2, "Words \\citep{smith2020}")
    _go(pg, 0)
    shown = _box(pg, 2)
    assert "\\citep" not in shown and "[" in shown, shown
    _edit_end(pg, 2)
    assert _box(pg, 2) == "Words \\citep{smith2020}"
    pg.keyboard.type(" more", delay=0)
    _leave(pg)
    assert _annots(pg, 0)[2]["text"] == "Words \\citep{smith2020} more"
    assert "\\citep" not in _box(pg, 2)


def test_a_slide_cut_and_pasted_keeps_its_labels(page):
    """Moved by Cut and Paste, a slide and what is on it keep their
    labels, so what refers to them reads on; Duplicate makes a copy that
    takes none"""
    pg = page
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.slides[1].lbl='slide:eq';
      p.slides[0].annots[2].text='See \\\\eqref{eq:ab} on \\\\autoref{slide:eq}.';
      SemApp.refRedraw();}""")
    _go(pg, 0)
    assert _box(pg, 2) == "See (1) on Slide 2."
    _go(pg, 1)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+x")
    time.sleep(0.6)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    _go(pg, 1)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+v")
    time.sleep(0.8)
    sl = pg.evaluate("""()=>SemApp.deckPres().slides.map(s=>[s.lbl||'',
      (s.annots||[]).map(a=>a.lbl||'')])""")
    assert sl[2] == ["slide:eq", ["eq:ab"]], sl
    _go(pg, 0)
    assert _box(pg, 2) == "See (1) on Slide 3."
    # Duplicate: the copy takes no label, and nothing reads it
    _go(pg, 2)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+d")
    time.sleep(0.8)
    sl = pg.evaluate("""()=>SemApp.deckPres().slides.map(s=>[s.lbl||'',
      (s.annots||[]).map(a=>a.lbl||'')])""")
    assert len(sl) == 4 and sl[3] == ["", [""]], sl
    assert sl[2] == ["slide:eq", ["eq:ab"]], sl
    _go(pg, 0)
    assert _box(pg, 2) == "See (1) on Slide 3."


def test_a_clone_takes_no_label(page):
    """Add a clone of a labelled equation: one target keeps the label, and
    the clone has a number of its own"""
    pg = page
    _go(pg, 1)
    _pick(pg, 0)
    pg.evaluate("document.getElementById('fmt-cmp-add').click()")
    time.sleep(0.8)
    got = pg.evaluate("""()=>{const out=[];SemApp.deckPres().slides.forEach(
      (s,si)=>(s.annots||[]).forEach(a=>{if(a.k==='text'&&a.maths)
        out.push([si,a.lbl||'',!!a.cmp]);}));return out;}""")
    assert len(got) == 2 and any(g[2] for g in got), got
    assert [g[1] for g in got].count("eq:ab") == 1, got
    eqs = pg.evaluate("""()=>SemApp.refTargets().filter(t=>t.kind==='equation'
      &&t.n).map(t=>[t.n,t.lbls[0]||''])""")
    assert eqs == [[1, "eq:ab"], [2, ""]], eqs
    nos = pg.evaluate("[...document.querySelectorAll('.annot-layer .an-eqno')]"
                      ".map(e=>e.textContent)")
    assert nos.count("(1)") + nos.count("(2)") == len(nos), nos


def _pptx(pg):
    pg.evaluate("()=>{window.__px=SemDeckPptx();}")
    try:
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                             timeout=8000)
        pg.evaluate("document.getElementById('ask-ok').click()")
    except Exception:
        pass
    b64 = pg.evaluate("""async()=>{const r=await window.__px;
      const buf=new Uint8Array(await r.blob.arrayBuffer());let s='';
      for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s)}""")
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))


def test_titles_and_cells_read_their_references_everywhere(page):
    """A title slide's title and a table's cell show what a reference
    reads on the slide, in the strip and in the PowerPoint file -- the
    .pptx carried `\\autoref{fig:ice}`"""
    pg = page
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.slides[0].annots[0].lbl=
      'fig:ice';p.slides[2].layout='title';
      p.slides[2].title='About \\\\autoref{fig:ice}';
      p.slides[1].annots.push({k:'table',x:10,y:60,w:60,h:20,thead:1,
        rows:[['Map','Note'],['A','see \\\\autoref{fig:ice}']]});
      SemApp.refRedraw();}""")
    _go(pg, 2)
    # (a thumbnail's miniature boxes and cells draw their stored words,
    # tokens and all, as they always have; the title is named as it reads)
    strip = pg.evaluate("document.getElementById('film-list').innerText")
    assert "About Figure 1" in strip and "About \\autoref" not in strip, strip
    _go(pg, 1)
    cells = pg.evaluate("[...document.querySelectorAll('.annot-layer td')]"
                        ".map(t=>t.textContent)")
    assert "see Figure 1" in cells, cells
    z = _pptx(pg)
    xml2 = z.read("ppt/slides/slide2.xml").decode()
    xml3 = z.read("ppt/slides/slide3.xml").decode()
    assert "see Figure 1" in xml2 and "\\autoref" not in xml2, xml2[-3000:]
    assert "About Figure 1" in xml3 and "\\autoref" not in xml3, xml3[-3000:]


def test_the_caption_door_keeps_the_word_rule(page):
    """After "and Figure", the caption row's Refer puts in the number
    alone, as the Text tab's Reference does ("Figure Figure 1" before);
    and so does a reference put at the end of a selected box"""
    pg = page
    _go(pg, 0)
    _pick(pg, 2)
    _edit_end(pg, 2)
    pg.keyboard.type(" and Figure ", delay=0)
    pg.evaluate("""()=>{const b=document.getElementById('fmt-capref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));
      b.click();}""")
    time.sleep(0.6)
    pg.evaluate("""()=>[...document.querySelectorAll('#ref-dlg .ref-dlg-row')]
      .find(r=>r.textContent.indexOf('Sea ice')>=0).click()""")
    time.sleep(0.8)
    a = _annots(pg, 0)[2]
    assert a["text"].endswith("and Figure \\ref{fig:sea-ice-extent}"), a["text"]
    assert _box(pg, 2) == "Words and Figure 1"
    # the end of a selected box, no caret: the rule reads the box's words
    _set_text(pg, 0, 2, "Words and Figure")
    _leave(pg)
    _pick(pg, 2)
    pg.evaluate("""()=>{const b=document.getElementById('tx-ref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));
      b.click();}""")
    time.sleep(0.6)
    pg.evaluate("""()=>[...document.querySelectorAll('#ref-dlg .ref-dlg-row')]
      .find(r=>r.textContent.indexOf('Sea ice')>=0).click()""")
    time.sleep(0.8)
    a = _annots(pg, 0)[2]
    assert a["text"] == "Words and Figure \\ref{fig:sea-ice-extent}", a["text"]


def test_the_typing_list_reads_right(page):
    """`\\cref{eq:ab, ` keeps the list open (a space after the comma);
    an unlabelled figure's row says a label will be made, not its
    caption's inner id; a slide's words read as drawn, with no
    `\\citep` in them"""
    pg = page
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.slides[2].annots=[{k:'text',
      x:10,y:20,w:60,h:10,size:3,text:'Words \\\\citep{smith2020}'}];
      SemApp.refRedraw();}""")
    _go(pg, 0)
    _edit_end(pg, 2)
    pg.keyboard.type(" \\cref{eq:ab, ", delay=0)
    time.sleep(0.4)
    assert _rows(pg), "the list closed at the space after the comma"
    pg.keyboard.type("Sea", delay=0)
    time.sleep(0.4)
    rows = _rows(pg)
    assert rows and len(rows) == 1, rows
    assert "(a new label)" in rows[0] and "fa1" not in rows[0], rows
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    assert _box(pg, 2).endswith("\\cref{eq:ab, fig:sea-ice-extent}"), _box(pg, 2)
    pg.keyboard.type(" \\autoref{", delay=0)
    time.sleep(0.4)
    rows = _rows(pg)
    assert rows and not any("\\cite" in r for r in rows), rows
    assert any("Words [" in r for r in rows), rows
    pg.keyboard.press("Escape")
    # Insert reference shows the same words
    _leave(pg)
    _leave(pg)
    pg.evaluate("""()=>{const b=document.getElementById('tx-ref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));
      b.click();}""")
    time.sleep(0.6)
    dlg = _dlg_rows(pg)
    assert dlg and not any("\\cite" in r for r in dlg), dlg
    assert any("Words [" in r for r in dlg), dlg


def test_a_caption_s_markup_never_runs_in_a_box_that_names_it(page):
    """A caption holding escaped markup -- an <img onerror> -- is words in
    a box that refers to it by \\nameref, drawn and after an edit: it was
    put into the box's HTML as tags, and ran once the box was edited"""
    pg = page
    pg.evaluate("""()=>{const s=SemApp.deckPres().slides[0];
      s.annots[0].lbl='fig:x';
      s.annots[1].html='Figure {fig}. A &lt;img src=x onerror="window.__pwn='
        +'(window.__pwn||0)+1"&gt; B';
      s.annots[2].text='Words bold \\\\nameref{fig:x}';
      s.annots[2].html='<p>Words <b>bold</b> \\\\nameref{fig:x}</p>';
      SemApp.refRedraw();}""")
    _go(pg, 0)
    time.sleep(0.4)

    def state():
        return pg.evaluate("""()=>{const t=document.querySelector(
          '.annot-layer .an-item[data-idx="2"] .an-tx');return {
          text:t.innerText.replace(/\\s+/g,' ').trim(),
          img:t.querySelectorAll('img').length,pwn:window.__pwn||0};}""")
    st = state()
    assert st["img"] == 0 and st["pwn"] == 0, st
    assert "A <img src=x" in st["text"] and "B" in st["text"], st
    _edit_end(pg, 2)
    pg.keyboard.type("!", delay=0)
    _leave(pg)
    time.sleep(0.6)
    st = state()
    assert st["img"] == 0 and st["pwn"] == 0, st
    assert "A <img src=x" in st["text"], st


# ---- slide and object labels ------------------------------------
def _slide_lbls(pg, name):
    """[slide label, [each object's label]] per slide of the file `name`:
    the deck on screen, else its draft (the first copy refDeckEdit hands
    over; it is changed in none)"""
    return pg.evaluate("""(n)=>{const p=SemApp.deckPres();let d=null;
      if(p&&p.name===n) d=p;
      else SemApp.refDeckEdit(n,function(x){if(!d) d=x;return false;});
      return d?d.slides.map(s=>[s.lbl||'',(s.annots||[]).map(a=>a.lbl||'')]):null;}""",
                       name)


def _project_page(pg):
    """the project's own page (File control), its files' slides shown"""
    if not pg.evaluate("!!document.querySelector('#deck-folder')"):
        click(pg, "#pjt-settings")
    pg.wait_for_function("!!document.querySelector('#deck-folder')",
                         timeout=10000)
    pg.evaluate("""() => {const d=document.querySelector('.fdp-file-details');
      if(d) d.open=true;}""")
    time.sleep(0.3)


def test_copy_to_another_file_takes_no_label(page):
    """S1: Copy to... on the project page leaves the labels with the
    original. Methods' third slide (labelled) and its Figure 3 (labelled)
    copied into Intro, the file before Methods: the copy took both labels,
    and in Intro, which is read first, \\autoref{fig:ridges} read the
    copy's "Figure 2" in place of "Figure 3 in Methods"."""
    pg = page
    assert pg.evaluate("(n)=>SemApp.refMintAt(n,'figure',3)", METHODS) \
        == "fig:ridges"
    pg.evaluate("""(n)=>SemApp.refDeckEdit(n,function(d){
      d.slides[2].lbl='slide:ridges';return true;})""", METHODS)
    say = "SemApp.refSay('\\\\autoref{fig:ridges} on \\\\autoref{slide:ridges}')"
    assert pg.evaluate(say) == "Figure 3 in Methods on Slide 3 in Methods"
    n0 = len(_slide_lbls(pg, INTRO))
    _project_page(pg)
    row = f"#deck-folder .fdp-row[data-deck='{METHODS}']"
    click(pg, row + " .ct-ex")
    click(pg, row + " .fdp-tile", 2)
    assert pg.evaluate("document.querySelector('.fdp-pick-t').textContent"
                       ).startswith("1 slide picked")
    click(pg, "#deck-folder .fdp-pick button", text="Copy to")
    click(pg, ".sh-menu .vw-opt", text="Intro")
    time.sleep(0.6)
    intro = _slide_lbls(pg, INTRO)
    assert len(intro) == n0 + 1, intro
    # the copy, last in Intro: no label on the slide or on anything on it
    assert intro[-1][0] == "" and not any(intro[-1][1]), intro
    # the original keeps both
    meth = _slide_lbls(pg, METHODS)
    assert meth[2][0] == "slide:ridges" and "fig:ridges" in meth[2][1], meth
    assert pg.evaluate(say) == "Figure 3 in Methods on Slide 3 in Methods"
    bad = pg.evaluate("""()=>SemApp.refTargets().filter(t=>t.lbls.indexOf(
      'fig:ridges')>=0||t.lbls.indexOf('slide:ridges')>=0).map(t=>t.file)""")
    assert bad == [METHODS, METHODS], bad


def test_duplicate_this_presentation_takes_no_label(page):
    """D3: Duplicate this presentation copies the slides and none of their
    labels. Moved above the original, the copy took every reference to the
    slide ("Slide 2" for the original's "Slide 3"), and its equation was
    numbered too."""
    pg = page
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.slides[1].lbl='slide:eq';
      p.slides[0].annots[2].text='See \\\\eqref{eq:ab} on \\\\autoref{slide:eq}.';
      SemApp.refRedraw();}""")
    time.sleep(0.4)
    # slide 3 a section of its own, "Rest", then slide 2 "Equations part"
    # (on the slide each time: a section the slide on screen is not in
    # folds, and its thumbnails go)
    for i, nm in ((2, "Rest"), (1, "Equations part")):
        _go(pg, i)
        click(pg, f"#film-list .film-row[data-idx='{i}']", button="right")
        click(pg, "#film-menu .vw-opt", text="New section from here")
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                             timeout=5000)
        pg.keyboard.press("Control+a")
        pg.keyboard.type(nm, delay=0)
        pg.keyboard.press("Enter")
        time.sleep(0.6)
    _go(pg, 0)
    assert _box(pg, 2) == "See (1) on Slide 2."
    click(pg, "#film-list .film-sec .film-sec-t", text="Equations part",
          button="right")
    click(pg, "#film-menu .vw-opt", text="Duplicate this presentation")
    time.sleep(0.8)
    sl = _slide_lbls(pg, INTRO)
    assert len(sl) == 4, sl
    assert sl[1] == ["slide:eq", ["eq:ab"]] and sl[2] == ["", [""]], sl
    eqs = pg.evaluate("""()=>SemApp.refTargets().filter(t=>t.kind==='equation'
      &&t.n).map(t=>[t.n,t.lbls[0]||''])""")
    assert eqs == [[1, "eq:ab"], [2, ""]], eqs
    # the copy moved above the original: the references read the original,
    # whose number is the second of the two now
    click(pg, "#film-list .film-sec .film-sec-t", text="Equations part copy",
          button="right")
    click(pg, "#film-menu .vw-opt", text="Move this presentation up")
    time.sleep(0.8)
    sl = _slide_lbls(pg, INTRO)
    assert sl[1] == ["", [""]] and sl[2] == ["slide:eq", ["eq:ab"]], sl
    _go(pg, 0)
    assert _box(pg, 2) == "See (2) on Slide 3."


def test_rename_asks_over_the_insert_reference_dialog(page):
    """U1: a row's Rename asks for the label over Insert reference, not
    underneath it (the dialog's z-index is above the question's): the
    question's field is what is under the pointer, and the dialog comes
    back when the question is answered or cancelled -- with the keys in
    its Find field: they fell to the page, where Backspace deleted the
    box selected under the dialog"""
    pg = page
    _go(pg, 0)
    _pick(pg, 2)
    picked = """()=>!!document.querySelector(
      '.annot-layer .an-item.sel[data-idx="2"]')"""
    assert pg.evaluate(picked)
    n0 = len(_annots(pg, 0))
    q_has_keys = """()=>{const a=document.activeElement;
      return !!(a&&a.classList&&a.classList.contains('ref-dlg-q')
        &&a.closest('#ref-dlg'));}"""
    pg.evaluate("""()=>{const b=document.getElementById('tx-ref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));
      b.click();}""")
    time.sleep(0.6)
    rows = _dlg_rows(pg)
    i = [k for k, r in enumerate(rows) if "Sea ice extent" in r][0]
    tip = pg.evaluate("(i)=>document.querySelectorAll('#ref-dlg .ref-dlg-row')"
                      "[i].querySelector('.ref-dlg-rn').title", i)
    assert tip == "Give Figure 1 a label", tip
    click(pg, "#ref-dlg .ref-dlg-row .ref-dlg-rn", i)
    time.sleep(0.4)
    on_top = """()=>{const d=document.getElementById('ask-dlg');
      if(d.hidden) return 'no question';
      const f=d.querySelector('#ask-rows input')||document.getElementById('ask-in');
      const r=f.getBoundingClientRect();
      const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      return e===f||f.contains(e)||(e&&e.closest&&e.closest('#ref-dlg')
        ?'under the dialog':String(e&&e.className));}"""
    assert pg.evaluate(on_top) is True
    assert pg.evaluate("document.getElementById('ask-t').textContent") \
        == "A label for Figure 1"
    # the field has the keys: a name typed and Enter labels the figure
    pg.keyboard.press("Control+a")
    pg.keyboard.type("fig:ice", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert _annots(pg, 0)[0].get("lbl") == "fig:ice"
    shown = """()=>{const d=document.getElementById('ref-dlg');
      return !d.hidden&&getComputedStyle(d).visibility==='visible';}"""
    assert pg.evaluate(shown)
    # the keys are the dialog's again: Backspace is the Find field's, and
    # the box selected under the dialog is still there
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert len(_annots(pg, 0)) == n0, "the box under the dialog was deleted"
    assert pg.evaluate(q_has_keys)
    pg.keyboard.type("se", delay=0)
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert pg.evaluate("document.querySelector('#ref-dlg .ref-dlg-q').value") == "s"
    pg.keyboard.press("Backspace")
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert len(_annots(pg, 0)) == n0
    # Rename again, and Escape: the dialog is back, the label unchanged
    i = [k for k, r in enumerate(_dlg_rows(pg)) if "Sea ice extent" in r][0]
    click(pg, "#ref-dlg .ref-dlg-row .ref-dlg-rn", i)
    time.sleep(0.4)
    assert pg.evaluate(on_top) is True
    assert pg.evaluate("document.getElementById('ask-t').textContent") \
        == "Another label for Figure 1"
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert pg.evaluate("document.getElementById('ask-dlg').hidden")
    assert pg.evaluate(shown)
    assert _annots(pg, 0)[0].get("lbl") == "fig:ice"
    assert pg.evaluate(q_has_keys)
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert len(_annots(pg, 0)) == n0


# ---- two windows -----------------------------------------------------------
@pytest.fixture
def two(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    a = _boot(ctx, url, errors)
    _open_library(a, lib)
    b = _boot(ctx, url, errors)
    b.evaluate("n=>SemApp.deckOpen(n)", METHODS)
    b.wait_for_function("SemApp.projOn()==='Climate'", timeout=10000)
    time.sleep(1.0)
    yield a, b
    browser.close()
    pw.stop()
    assert not errors, errors


def test_a_label_for_a_file_another_window_edits(two):
    a, b = two
    assert b.evaluate("SemApp.winState().hold") == METHODS
    name = a.evaluate("(n)=>SemApp.refMintAt(n,'figure',2)", METHODS)
    assert name == "fig:albedo"
    time.sleep(1.0)
    # the window editing Methods put it on its own copy
    got = b.evaluate("""()=>SemApp.deckPres().slides[1].annots
      .filter(x=>x.k==='cell').map(x=>x.lbl||'')""")
    assert got == ["fig:albedo"]
    # ...and its next edit keeps it
    b.evaluate("""()=>{SemApp.deckPres().slides[2].annots[1].text+=' (edited)';
      SemApp.refRedraw();}""")
    time.sleep(2.0)
    kept = a.evaluate("""(n)=>SemApp.refTargets().filter(t=>t.file===n
      &&t.n===2&&t.kind==='figure').map(t=>t.lbls[0]||'')""", METHODS)
    assert kept == ["fig:albedo"]
    assert a.evaluate("SemApp.refSay('\\\\autoref{fig:albedo}')") \
        == "Figure 2 in Methods"


def _first_figure_in(b, words):
    """in window b (Methods on screen), a captioned figure put first"""
    b.evaluate("""(w)=>{const s=SemApp.deckPres().slides[0];
      const id='fz'+Math.random().toString(36).slice(2,6);
      s.annots.unshift({k:'cell',x:60,y:2,w:10,h:10,ref:'sea_ice::'+id,cap:id},
        {k:'text',x:60,y:14,w:20,h:5,capOf:id,text:'Figure {fig}. '+w});
      SemApp.refRedraw();}""", words)
    time.sleep(2.0)


def test_another_window_s_draft_leaves_a_cell_being_typed_in(two):
    """R2: a draft written in the window editing Methods redraws this
    window's slide only when a box on it refers to something, and never
    under an open editor. A table cell (typed in plaintext-only, which
    the old check did not count) lost its words and its caret to the
    redraw, and the next Backspace deleted the table."""
    a, b = two
    a.evaluate("""()=>{const s=SemApp.deckPres().slides[0];
      s.annots[2].text='Words see \\\\autoref{fig:albedo}';
      s.annots.push({k:'table',x:10,y:60,w:60,h:20,
        rows:[['Map','Note'],['A','B']]});
      SemApp.refRedraw();}""")
    b.evaluate("""()=>{SemApp.deckPres().slides[1].annots[0].lbl='fig:albedo';
      SemApp.refRedraw();}""")
    time.sleep(2.0)
    _go(a, 0)
    assert _box(a, 2) == "Words see Figure 2 in Methods"
    xy = a.evaluate("""()=>{const td=[...document.querySelectorAll(
      '.annot-layer td')].find(t=>t.textContent==='B');
      const r=td.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    a.mouse.dblclick(xy[0], xy[1])
    time.sleep(0.3)
    a.keyboard.type("typed", delay=0)
    cell = """()=>{const e=document.activeElement;
      return [!!(e&&e.tagName==='TD'&&e.isConnected&&e.isContentEditable),
        e?e.textContent:''];}"""
    assert a.evaluate(cell) == [True, "typed"]
    # the other window writes a draft of Methods: the cell is still open
    _first_figure_in(b, "First")
    assert a.evaluate(cell) == [True, "typed"], a.evaluate(cell)
    a.keyboard.type(" more", delay=0)
    a.keyboard.press("Escape")
    time.sleep(0.6)
    tbl = [x for x in _annots(a, 0) if x["k"] == "table"]
    assert tbl and tbl[0]["rows"][1][1] == "typed more", tbl
    # with no editor open, the next draft redraws the reference here
    _first_figure_in(b, "Second")
    assert _box(a, 2) == "Words see Figure 4 in Methods", _box(a, 2)
