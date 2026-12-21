# ruff: noqa: F811
"""\\label and \\ref in a logbook's text, in a real Chromium.

`$$a=b\\label{eq:ab}$$` typed in the running text: the label comes off
the words as its brace is typed and onto the equation, which shows (1) at
the right. `\\eqref{` and Tab put in the reference as an atom reading
"(1)" (the paragraph not split, its level kept), and what is stored is
still the token; MathJax never sets the token underneath. An h2 "Methods"
labelled `\\label{sec:methods}` is read ‘Methods’ by a `\\ref`; Enter at
its end leaves the label on the heading alone; Contents shows the heading
and no label. A Word file out and back in keeps the reference as a field
(ADDIN JUNOVIEW.REF) and the label as one (ADDIN JUNOVIEW.LABEL).

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import time
import zipfile
from pathlib import Path

import pytest

from test_logbook_word_features_in_a_browser import (  # noqa: F401
    _caret_at,
    _deck,
    _new_logbook,
    page,
    site,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _paras(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')].map(p=>({t:p.textContent.replace(/\u00a0/g,' '),
        lbl:p.getAttribute('data-lbl')||'',eq:p.getAttribute('data-eqno')||'',
        st:p.getAttribute('data-st')||'',lvl:p.getAttribute('data-lvl')||''}))""")


def _atoms(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '.lb-body.lb-live .lb-ref')].map(s=>[s.dataset.show,
        s.querySelector('.lb-ref-raw').textContent,s.title])""")


def _end_of(pg, i):
    pg.evaluate("""(i)=>{const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[i];const r=document.createRange();
      r.selectNodeContents(p);r.collapse(false);const s=getSelection();
      s.removeAllRanges();s.addRange(r);}""", i)
    time.sleep(0.2)


def test_an_equation_labelled_numbered_and_referred_to(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Intro words.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("$$a=b\\label{eq:ab}", delay=0)
    time.sleep(0.4)
    ps = _paras(pg)
    # the label is off the words and on the equation
    assert ps[1]["t"] == "$$a=b" and ps[1]["lbl"] == "eq:ab", ps
    pg.keyboard.type("$$", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    ps = _paras(pg)
    assert ps[1]["eq"] == "(1)", ps
    # a bullet, so its level can be seen to stay
    pg.keyboard.type("- see ", delay=0)
    pg.keyboard.press("Tab")
    time.sleep(0.3)
    before = _paras(pg)
    n0, lvl0 = len(before), before[-1]["lvl"]
    pg.keyboard.type("\\eqref{", delay=0)
    time.sleep(0.4)
    rows = pg.evaluate("[...document.querySelectorAll('#ref-pop .ref-pop-row')]"
                       ".map(r=>r.textContent)")
    assert rows and "Equation (1)" in rows[0], rows
    pg.keyboard.press("Tab")
    time.sleep(0.6)
    after = _paras(pg)
    assert len(after) == n0 and after[-1]["lvl"] == lvl0, (before, after)
    atoms = _atoms(pg)
    assert atoms == [["(1)", "\\eqref{eq:ab}", "Equation (1), eq:ab"]], atoms
    # typed on after it, the words go on beside it
    pg.keyboard.type(" here.", delay=0)
    time.sleep(0.3)
    # MathJax sets the equation, never the token under the atom
    pg.evaluate("""async()=>{const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');if(!window.MathJax||!MathJax.typesetPromise)
      return;for(let i=0;i<3;i++) await MathJax.typesetPromise([tx]);}""")
    assert pg.evaluate("document.querySelectorAll('.lb-ref-raw mjx-container')"
                       ".length") == 0
    assert pg.evaluate("document.querySelector('.lb-ref')"
                       ".classList.contains('mathjax_ignore')")
    pg.keyboard.press("Escape")
    time.sleep(0.8)
    text = _deck(pg, "p.flow.text")
    assert "see \\eqref{eq:ab} here." in text, text
    assert "\\label" not in text and "(1)" not in text
    assert 'data-lbl="eq:ab"' in _deck(pg, "p.flow.html||''")


def test_a_heading_its_label_and_contents(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.3)
    _end_of(pg, 0)
    pg.keyboard.type("\\label{sec:methods}", delay=0)
    time.sleep(0.4)
    ps = _paras(pg)
    assert ps[0]["t"] == "Methods" and ps[0]["lbl"] == "sec:methods", ps
    # Enter at its end: the label stays on the heading alone
    pg.keyboard.press("Enter")
    time.sleep(0.3)
    pg.keyboard.type("As in \\ref{sec:methods}, we did it.", delay=0)
    time.sleep(0.6)
    ps = _paras(pg)
    assert [p["lbl"] for p in ps].count("sec:methods") == 1, ps
    assert ps[0]["lbl"] == "sec:methods" and ps[0]["st"] == "h2"
    atoms = _atoms(pg)
    assert atoms and atoms[0][0] == "‘Methods’", atoms
    # Contents: the heading, and no label
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.evaluate("document.getElementById('lb-toc').click()")
    time.sleep(0.8)
    toc = pg.evaluate("""()=>[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p[data-st^=toc]')].map(p=>p.textContent)""")
    assert any("Methods" in t for t in toc), toc
    assert not any("sec:" in t for t in toc), toc
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    html = _deck(pg, "p.flow.html||''")
    assert html.count('data-lbl="sec:methods"') == 1, html


def test_a_page_reference_follows_the_page(page):
    r"""\cpageref reads the page its target is on, as laid out, and follows
    it when the text before it pushes it onto another page."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Intro words.", delay=0)
    pg.keyboard.press("Control+Enter")
    time.sleep(0.6)
    pg.keyboard.type("Later", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.3)
    ps = _paras(pg)
    _end_of(pg, len(ps) - 1)
    pg.keyboard.type("\\label{sec:later}", delay=0)
    time.sleep(0.4)
    pg.keyboard.press("Enter")
    pg.keyboard.type("As on \\cpageref{sec:later} and \\pageref{sec:later}.",
                     delay=0)
    time.sleep(1.0)
    atoms = _atoms(pg)
    assert [a[0] for a in atoms] == ["page 2", "2"], atoms
    assert "page 2" in atoms[0][2] and "sec:later" in atoms[0][2], atoms
    # a page break before it: the heading is on page 3 now, and so says the
    # reference, once the layout settles. The break's own line is still
    # empty (an empty line that starts a page is on that page)
    _end_of(pg, 0)
    pg.keyboard.press("Control+Enter")
    time.sleep(1.4)
    atoms = _atoms(pg)
    assert [a[0] for a in atoms] == ["page 3", "3"], atoms
    pg.keyboard.type("More words.", delay=0)
    time.sleep(1.4)
    atoms = _atoms(pg)
    assert [a[0] for a in atoms] == ["page 3", "3"], atoms
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    text = _deck(pg, "p.flow.text")
    assert "\\cpageref{sec:later}" in text and "page 3" not in text, text


def test_numbered_headings_and_a_reference_to_one(page):
    r"""References > Number headings numbers the headings 1, 1.1 (drawn,
    never stored); a \ref to one reads its number and the contents page
    lists them numbered; off again, the \ref reads the words."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Intro", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    time.sleep(0.3)
    _end_of(pg, 0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.3)
    _end_of(pg, 1)
    pg.keyboard.type("\\label{sec:methods}", delay=0)
    time.sleep(0.4)
    pg.keyboard.press("Enter")
    pg.keyboard.type("As in \\ref{sec:methods}.", delay=0)
    time.sleep(0.6)
    assert _atoms(pg)[0][0] == "‘Methods’"
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.evaluate("document.getElementById('lb-hnum').click()")
    time.sleep(1.0)
    assert pg.evaluate("document.getElementById('lb-hnum')"
                       ".getAttribute('aria-pressed')") == "true"
    nos = pg.evaluate("""()=>[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')].map(p=>p.getAttribute('data-hno')||'')""")
    assert nos[:3] == ["1", "1.1", ""], nos
    assert _atoms(pg)[0][0] == "1.1", _atoms(pg)
    # the contents page, numbered
    _end_of(pg, 2)
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-toc').click()")
    time.sleep(0.8)
    toc = pg.evaluate("""()=>[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p[data-st^=toc]')].map(p=>p.textContent)""")
    assert any(t.startswith("1.1") and "Methods" in t for t in toc), toc
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    # drawn, never stored: the words are the heading's, the switch is kept
    html = _deck(pg, "p.flow.html||''")
    assert "data-hno" not in html and "1.1" not in html.split("toc")[0], html
    assert _deck(pg, "p.lbhn") == 1
    # off again: the reference reads the heading's words
    pg.evaluate("document.getElementById('lb-hnum').click()")
    time.sleep(1.0)
    assert _atoms(pg)[0][0] == "‘Methods’", _atoms(pg)


def test_a_multi_line_equation_s_lines_are_numbered(page):
    r"""\label typed on the lines of an align stays on its line (not lifted
    onto the paragraph), and each labelled line is numbered: a reference to
    the second reads (2)."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("$$\\begin{align} a&=b\\label{eq:a} \\\\ c&=d"
                     "\\label{eq:c}\\end{align}$$", delay=0)
    time.sleep(0.4)
    ps = _paras(pg)
    assert ps[0]["lbl"] == "" and "\\label{eq:c}" in ps[0]["t"], ps
    _end_of(pg, 0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("See \\eqref{eq:c} and \\eqref{eq:a}.", delay=0)
    time.sleep(0.8)
    assert [a[0] for a in _atoms(pg)] == ["(2)", "(1)"], _atoms(pg)
    assert _paras(pg)[0]["eq"] == "", _paras(pg)   # no number of its own
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    text = _deck(pg, "p.flow.text")
    assert "\\label{eq:a}" in text and "\\label{eq:c}" in text, text


def test_the_reference_style_rewrites_the_citations_and_the_list(page):
    r"""References > Style (MLA 9th here) changes how the citations in the
    text read and brings a list already in the text up to date, under MLA's
    own heading, its journal in italics."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.evaluate("(b)=>window.SemDeckCite.importText(b,'lib.bib')",
                "@article{smith2020,\n author={Smith, Jane A. and Doe, John and "
                "Lee, Kim},\n title={Sea ice in a warming world},\n journal="
                "{Journal of Climate}, volume={33}, number={4},\n pages="
                "{101--120}, year={2020}}\n")
    pg.keyboard.type("Ice is thinning", delay=0)
    time.sleep(0.4)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    # Insert citation, then the source in its list: an atom where the caret
    # was
    pg.evaluate("document.getElementById('lb-cite').click()")
    pg.wait_for_selector("#cite-pick:not([hidden]) .cp-row")
    pg.evaluate("document.querySelector('#cite-pick .cp-row').click()")
    time.sleep(0.8)
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-bib').click()")
    time.sleep(0.8)
    assert pg.evaluate("document.querySelector('.lb-body.lb-live "
                       "p[data-st=bibh]').textContent") == "References"
    assert _atoms(pg) == [] and pg.evaluate(
        "document.querySelector('.lb-cite').dataset.show") == "[1]"
    pg.select_option("#lb-cite-style", "mla9")
    time.sleep(1.0)
    assert pg.evaluate("document.querySelector('.lb-cite').dataset.show") \
        == "(Smith et al.)"
    head = pg.evaluate("document.querySelector('.lb-body.lb-live "
                       "p[data-st=bibh]').textContent")
    entry = pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live "
                        "p[data-st=bib]')].map(p=>[p.textContent,p.innerHTML])")
    assert head == "Works Cited", head
    assert entry[0][0].startswith("Smith, Jane A., et al. “Sea ice in a "
                                  "warming world.” Journal of Climate, vol. 33"), entry
    assert "<i>Journal of Climate</i>" in entry[0][1], entry
    assert _deck(pg, "p.cite.style") == "mla9"
    # one Ctrl+Z in the text puts the style, the list and its heading back
    pg.evaluate("document.querySelector('.lb-body.lb-live .lb-tx').focus()")
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert pg.evaluate("document.querySelector('.lb-body.lb-live "
                       "p[data-st=bibh]').textContent") == "References"
    assert pg.evaluate(
        "document.querySelector('.lb-cite').dataset.show") == "[1]"


def test_a_label_picked_from_the_list_is_one_undo_step(page):
    """`\\label{` typed under a heading, Enter on the name the list offers:
    the heading has the label and the words have no token, and one Ctrl+Z
    gives back what was typed -- it was two steps, and the first left the
    whole `\\label{sec:methods}` in the words and the heading unlabelled"""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.3)
    _end_of(pg, 0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Body words. \\label{", delay=0)
    time.sleep(0.5)
    rows = pg.evaluate("[...document.querySelectorAll('#ref-pop .ref-pop-row')]"
                       ".map(r=>r.textContent)")
    assert rows and "sec:methods" in rows[0], rows
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    ps = _paras(pg)
    assert ps[0]["lbl"] == "sec:methods" and ps[0]["st"] == "h2", ps
    assert ps[1]["t"] == "Body words. " and ps[1]["lbl"] == "", ps
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    ps = _paras(pg)
    assert ps[1]["t"] == "Body words. \\label{" and ps[0]["lbl"] == "", ps
    pg.keyboard.press("Control+y")
    time.sleep(0.4)
    ps = _paras(pg)
    assert ps[0]["lbl"] == "sec:methods" and ps[1]["t"] == "Body words. ", ps


def test_a_cut_equation_keeps_its_label_where_it_is_pasted(page):
    """D1: a labelled equation cut (with the start of the next paragraph)
    and pasted lower down keeps its label, so \\eqref still reads (1): the
    paste dropped it, and the reference read "[missing eq:ab]". The
    paragraph the cut left behind lets the label go."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Intro words.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("$$a=b\\label{eq:ab}", delay=0)
    time.sleep(0.4)
    pg.keyboard.type("$$", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Middle words.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("See \\eqref{eq:ab} here.", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    ps = _paras(pg)
    assert ps[1]["lbl"] == "eq:ab" and len(ps) == 5, ps
    assert pg.evaluate("SemApp.refSay('\\\\eqref{eq:ab}')") == "(1)"
    # the equation and "Mid" picked, and cut
    pg.evaluate("""()=>{const ps=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p');
      const w=(p)=>document.createTreeWalker(p,NodeFilter.SHOW_TEXT).nextNode();
      const r=document.createRange();r.setStart(w(ps[1]),0);r.setEnd(w(ps[2]),3);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    pg.keyboard.press("Control+x")
    time.sleep(0.6)
    ps = _paras(pg)
    assert not any("$$" in p["t"] for p in ps), ps
    # pasted into the empty last paragraph
    _end_of(pg, len(ps) - 1)
    pg.keyboard.press("Control+v")
    time.sleep(1.0)
    ps = _paras(pg)
    eq = [p for p in ps if "$$a=b$$" in p["t"]]
    assert len(eq) == 1 and eq[0]["lbl"] == "eq:ab", ps
    assert [p["lbl"] for p in ps].count("eq:ab") == 1, ps
    assert pg.evaluate("SemApp.refSay('\\\\eqref{eq:ab}')") == "(1)"
    atoms = _atoms(pg)
    assert atoms and atoms[0][0] == "(1)", atoms
    pg.keyboard.press("Escape")
    time.sleep(0.8)
    html = _deck(pg, "p.flow.html||''")
    assert html.count('data-lbl="eq:ab"') == 1, html
    assert "$$a=b$$" in html.split('data-lbl="eq:ab"')[1].split("</p>")[0], html


def test_an_equation_s_own_words_cut_keep_the_label(page):
    """D1, the other half: the equation's words alone picked inside its
    paragraph (a drag over "$$a=b$$", nothing of the next paragraph), cut
    and pasted lower down. The copy of the words stopped at the paragraph
    and took no label, the emptied paragraph let the label go at the next
    store, and \\eqref read "[missing eq:ab]". The words carry the label
    when they are the whole paragraph's; a copy (nothing cut) still
    leaves the label on the equation it was copied from."""
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Intro words.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("$$a=b\\label{eq:ab}", delay=0)
    time.sleep(0.4)
    pg.keyboard.type("$$", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Middle words.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("See \\eqref{eq:ab} here.", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    ps = _paras(pg)
    assert ps[1]["lbl"] == "eq:ab" and "$$a=b$$" in ps[1]["t"], ps
    pick = """(i)=>{const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[i];
      const r=document.createRange();r.selectNodeContents(p);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      return p.textContent;}"""
    # a copy first: pasted at the end it takes no label -- the equation
    # still has it
    assert "$$a=b$$" in pg.evaluate(pick, 1)
    pg.keyboard.press("Control+c")
    time.sleep(0.3)
    _end_of(pg, len(ps) - 1)
    pg.keyboard.press("Control+v")
    time.sleep(1.0)
    ps = _paras(pg)
    assert [p["lbl"] for p in ps].count("eq:ab") == 1 and ps[1]["lbl"] == "eq:ab", ps
    assert pg.evaluate("SemApp.refSay('\\\\eqref{eq:ab}')") == "(1)"
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    ps = _paras(pg)
    assert sum("$$a=b$$" in p["t"] for p in ps) == 1, ps
    # now the words cut, nothing of the next paragraph
    assert "$$a=b$$" in pg.evaluate(pick, 1)
    pg.keyboard.press("Control+x")
    time.sleep(0.6)
    ps = _paras(pg)
    assert not any("$$" in p["t"] for p in ps), ps
    _end_of(pg, len(ps) - 1)
    pg.keyboard.press("Control+v")
    time.sleep(1.0)
    ps = _paras(pg)
    eq = [p for p in ps if "$$a=b$$" in p["t"]]
    assert len(eq) == 1 and eq[0]["lbl"] == "eq:ab", ps
    assert [p["lbl"] for p in ps].count("eq:ab") == 1, ps
    assert pg.evaluate("SemApp.refSay('\\\\eqref{eq:ab}')") == "(1)"
    pg.keyboard.press("Escape")
    time.sleep(0.8)
    html = _deck(pg, "p.flow.html||''")
    assert html.count('data-lbl="eq:ab"') == 1, html
    assert "$$a=b$$" in html.split('data-lbl="eq:ab"')[1].split("</p>")[0], html


def test_a_word_file_keeps_references_and_labels(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.3)
    _end_of(pg, 0)
    pg.keyboard.type("\\label{sec:methods}", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("See \\autoref{sec:methods} for more.", delay=0)
    time.sleep(0.6)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    doc = zipfile.ZipFile(dl.value.path()).read("word/document.xml").decode()
    assert "ADDIN JUNOVIEW.REF \\autoref{sec:methods}" in doc, doc[:2000]
    assert "Section ‘Methods’" in doc
    assert "ADDIN JUNOVIEW.LABEL sec:methods" in doc
    assert "\\label" not in doc
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    time.sleep(5)
    st = _deck(pg, "{name:p.name,text:p.flow.text,html:p.flow.html||''}")
    assert st["name"] == "roundtrip"
    assert "See \\autoref{sec:methods} for more." in st["text"], st
    assert 'data-lbl="sec:methods"' in st["html"], st["html"]
    assert "‘Methods’" not in st["text"]


def test_the_logbooks_insert_and_references_rows_do_not_wrap(page):
    """Reference sits on a logbook's Insert tab (the Links group goes
    there) and Cross-reference beside Insert citation: neither row wraps,
    from 1320 px down to 1100, and both are words with an icon"""
    pg, ctx, _ = page
    _new_logbook(pg)
    for tab, bid in (("rbn-tab-images", "tx-ref"),
                     ("rbn-tab-lbrefs", "lb-ref")):
        pg.evaluate("(t)=>document.getElementById(t).click()", tab)
        time.sleep(0.4)
        for w in (1320, 1280, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 860})
            time.sleep(0.8)
            got = pg.evaluate("""(id)=>{const b=document.getElementById(id);
              const r=b.getBoundingClientRect();
              const rows=[...document.querySelectorAll(
                '.edit-tools.ribbon .rbn-grp')].filter(g=>g.offsetWidth
                &&getComputedStyle(g).display!=='none');
              const tops=[...new Set(rows.map(g=>
                Math.round(g.getBoundingClientRect().top)))];
              return {shown:r.width>0,words:b.textContent.trim(),
                icon:!!b.querySelector('svg,.bic'),tops:tops.length,
                right:Math.max(...rows.map(g=>g.getBoundingClientRect().right)),
                vw:document.documentElement.clientWidth};}""", bid)
            assert got["tops"] == 1, (tab, w, got)
            assert got["right"] <= got["vw"] + 1, (tab, w, got)
            if got["shown"]:
                assert got["words"] in ("Reference", "Cross-reference") \
                    and got["icon"], (tab, w, got)
