"""The pages of a PDF, as slides or as pictures.

A PDF is read by pdf.js, loaded the first time one is opened. Each page
chosen becomes a picture (an SVG where the page can be expressed as one and
is light, pixels where not) with the page's words as its alt text. Here:
the entry points, the page's size as one of ours, where its picture goes on
a slide, its words and its name, and the route that reads a PDF by its
path. tests/test_pdf_pages_in_a_browser.py drives the rest.
"""

from __future__ import annotations

import base64
import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

DECK = assets.deck_js()


def _run(src: str, body: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src + "\n" + body, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_doors():
    assert "62b-pdf-in" in assets.DECK_PARTS
    html = assets.load("html/deck.html")
    page = assets.load("html/page.html")
    assert 'id="mi-pdfin"' in html and "Import a\n PDF</button>" in html
    # the lists of presentations, and the file pickers
    assert 'data-for="presentation-hub-pdf"' in page
    assert 'id="presentation-hub-pdf"' in page
    assert 'id="pdffile" accept=".pdf,application/pdf"' in page
    app = assets.load("js/app.js")
    assert "#pptxfile,#docxfile,#pdffile," in app
    # dropped, chosen, or a path or an address typed
    assert "var pdfs=files.filter(function(f){return isPdfPath(f.name);});" in app
    assert "} else if(isPdfPath(f.name)){\n        pdfs.push(f);" in app
    assert "if(isPdfPath(path)){fetchPdfPath(path);return;}" in app
    assert "  pdfInBoot();" in DECK
    # Insert > Image: pages as pictures
    assert "openPdfFile(isLogbook()?'text':'here');" in DECK
    assert "+'#pdfin-dlg,'" in DECK          # Escape cancels
    # under Open, on every kind of file (a notes page's is a new presentation)
    menu = html.split('<div class="dc-mhead">open</div>')[1]
    assert menu.index('id="mi-pdfin"') < menu.index('id="mi-this"')
    assert "#mi-pdfin" not in assets.load("js/deck/57g-kinds.js")


def test_the_lists_of_files_have_pdfs_after_everything_else(tmp_path):
    from junoview.server.state import _list_dir, _openable_name
    for n in ("a paper.pdf", "talk.pptx", "Z.PDF", "deck.junoview", "x.py"):
        (tmp_path / n).write_bytes(b"x")
    got = _list_dir(str(tmp_path))["decks"]
    assert [d["name"] for d in got] == ["deck.junoview", "talk.pptx",
                                        "a paper.pdf", "Z.PDF"]
    assert [d.get("kind") for d in got] == [None, ".pptx", ".pdf", ".pdf"]
    assert _openable_name("a.PDF") and not _openable_name("a.pdf.txt")
    app = assets.load("js/app.js")
    assert "||isPptxPath(v)||isPdfPath(v))\n      return openPath(v);" in app
    # a folder looked through in Home > Open/Import, the same
    hub = assets.load("js/deck/50-review-and-overview.js")
    assert "return (a.pdf?1:0)-(b.pdf?1:0)||b.at-a.at;" in hub
    assert "r.h.getFile().then(function(f){return pdfImport(f);})" in hub


def test_several_are_asked_about_one_after_another():
    app = assets.load("js/app.js")
    assert "if(pdfs.length) importPdfSafe(pdfs);" in app
    assert "pdfNext=[].concat(f||[]);" in DECK
    # and none of them, nor a Word file, is one nothing here opens
    assert "&&!isDocxPath(f.name)&&!isPdfPath(f.name)" in app


def test_it_is_loaded_when_it_is_first_asked_for():
    load = lift_fn(DECK, "pdfLoad")
    assert "import(PDF_BASE+'build/pdf.min.mjs')" in load
    # the worker from this page's own origin, as a worker has to be
    assert "PDF_BASE+'build/pdf.worker.min.mjs'" in load
    assert "URL.createObjectURL" in load
    # nothing at load time asks for it
    assert "pdfLoad" not in lift_fn(DECK, "pdfInBoot")


SIZES = "\n".join([
    lift_var(DECK, "PAGE_PRESETS"), "var PAGE_OWN={};",
    "var PAGE_OWN_MIN=25,PAGE_OWN_MAX=1422,PDF_WORDS=8000;"]) + "\n" + "\n".join(
    lift_fn(DECK, n) for n in ("pageOwnId", "pageOwn", "pageById", "pdfMm",
                               "pdfPageId", "pdfSizeSay", "pdfIn", "pdfWords",
                               "pdfName"))


def test_a_pages_size_is_one_of_ours():
    got = _run(SIZES, """console.log(JSON.stringify([
      [595.28,841.89],[612,792],[720,405],[362.8,272.1],[960,540],[10,20],
      [8000,4000],[2383.94,3370.39]].map(function(pt){
        return [pdfPageId(pt),pdfSizeSay(pt)];})));""")
    assert got == [
        ["a4p", "210 × 297 mm, A4 portrait"],
        ["ltp", "216 × 279 mm, Letter portrait"],
        ["c254x142.9", "254 × 143 mm"],
        ["c128x96", "128 × 96 mm"],                        # Beamer's
        ["16x9", "339 × 191 mm, Slides 16:9"],             # PowerPoint's
        # scaled as a whole into what a page may be, its shape kept
        ["c25x50", "25 × 50 mm"], ["c1422x711", "1422 × 711 mm"],
        ["a0p", "841 × 1189 mm, Poster A0 portrait"]]


def test_where_a_page_goes_on_a_slide():
    got = _run(SIZES, """
      function at(pt,id,box){var a=pdfIn({pt:pt,src:'s'},pageById(id).mm,
        box||{x:0,y:0,w:100,h:100});return [a.x,a.y,a.w,a.h,a.lockar];}
      console.log(JSON.stringify([at([960,540],'16x9'),at([720,540],'16x9'),
        at([595.28,841.89],'16x9'),at([720,405],'c254x142.9'),
        at([100,100],'16x9',{x:10,y:10,w:40,h:80})]));""")
    whole, four3, a4, own, box = got
    # its own shape fills the slide, another is in the middle, whole
    assert whole == [0, 0, 100, 100, 1] and own == [0, 0, 100, 100, 1]
    assert four3[1] == 0 and four3[3] == 100
    assert abs(four3[2] - 75) < 0.5 and abs(four3[0] - (100 - four3[2]) / 2) < .01
    assert a4[3] == 100 and 39 < a4[2] < 41
    # in a box: inside it, in its middle
    assert box[2] == 40 and abs(box[1] + box[3] / 2 - 50) < 0.01


def test_its_words_and_its_name():
    got = _run(SIZES, """
      var t=pdfWords({items:[{str:'A  title',hasEOL:true},{str:''},
        {str:'some',hasEOL:false},{str:' words '},{str:'here',hasEOL:true},
        {str:'',hasEOL:true},{str:'',hasEOL:true},{str:'',hasEOL:true},
        {str:'End'},{type:'mark'}]});
      console.log(JSON.stringify([t,pdfName({words:t,n:3},'a.pdf'),
        pdfName({words:'1\\nThe first line that says something',n:3},'a.pdf'),
        pdfName({words:'',n:3},'a.pdf'),pdfName({words:'x'.repeat(90),n:1},'')
        .length,pdfWords(null),pdfWords({items:[{str:'y'.repeat(9000)}]})
        .length]));""")
    assert got == ["A title\nsome words here\n\nEnd", "A title",
                   "The first line that says something", "Page 3 of a.pdf",
                   60, "", 8000]


def test_the_searches_read_what_a_picture_says_it_shows():
    for fn in ("slideWords", "pvSlideWords"):
        body = lift_fn(DECK, fn)
        assert "a.k==='image'&&!a.dec" in body, fn
        assert "a.mmd&&a.mmd.t?String(a.mmd.t):String(a.alt||'')" in body, fn


def test_the_route_reads_a_pdf_and_nothing_else(tmp_path):
    from junoview.server.routes import read_pdf_at
    data = b"%PDF-1.4\nbody"
    (tmp_path / "talk.PDF").write_bytes(data)
    (tmp_path / "fake.pdf").write_bytes(b"MZ not one")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    got = read_pdf_at(tmp_path, "talk.PDF")
    assert got["name"] == "talk.PDF"
    assert base64.b64decode(got["b64"]) == data
    assert read_pdf_at(tmp_path, f'"{tmp_path / "talk.PDF"}"')["name"] == "talk.PDF"
    with pytest.raises(ValueError, match="is not a PDF"):
        read_pdf_at(tmp_path, "notes.txt")
    with pytest.raises(ValueError, match="contents are not"):
        read_pdf_at(tmp_path, "fake.pdf")
    with pytest.raises(FileNotFoundError):
        read_pdf_at(tmp_path, "gone.pdf")
    with pytest.raises(ValueError, match="web address"):
        read_pdf_at(tmp_path, "https://example.com/a.pdf")
    with pytest.raises(ValueError, match="no path"):
        read_pdf_at(tmp_path, "")
