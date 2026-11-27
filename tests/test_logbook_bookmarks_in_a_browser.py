"""A logbook has bookmarks, and links that go to them and to headings.

Driven in a real Chromium: named over words and at the caret, kept
through typing, splitting, a cut and a paste and a section break, one
place a name; linked to from the Link question and followed; listed in Go
to; links that work in an HTML page; and a Word file, out and back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

BMS = """() => [...document.querySelectorAll('.lb-live .lb-tx span[data-bm]')]
  .map(s=>s.dataset.bm+':'+s.textContent)"""


def _select(pg, p0, o0, p1, o1):
    pg.evaluate("""([a,i,b,j]) => {const ps=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p');
      const at=(p,o)=>{const w=document.createTreeWalker(p,4);let n=w.nextNode(),l=o;
        while(n&&l>n.nodeValue.length){l-=n.nodeValue.length;n=w.nextNode();}
        return n?[n,l]:[p,0];};
      const r=document.createRange(),x=at(ps[a],i),y=at(ps[b],j);
      r.setStart(x[0],x[1]);r.setEnd(y[0],y[1]);
      const tx=document.querySelector('.lb-body.lb-live .lb-tx');
      if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();tx.focus();
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""", [p0, o0, p1, o1])
    time.sleep(0.2)


def _bookmark(pg, name):
    pg.evaluate("document.getElementById('lb-bm').click()")
    time.sleep(0.4)
    pg.evaluate("""(n) => {const i=document.getElementById('lb-bm-name');i.value=n;
      document.getElementById('lb-bm-add').click();}""", name)
    time.sleep(0.5)


def _html(pg, key="p.flow.html"):
    time.sleep(1.2)
    return pg.evaluate("() => {const p=SemApp.deckPres();return " + key + ";}")


def _doc(pg):
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    for t in ("We sampled the water at nine stations.",
              "Results are in the second table.", "See there."):
        pg.keyboard.type(t, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(0.5)


def _link(pg, where, value):
    pg.keyboard.press("Control+k")
    time.sleep(0.5)
    pg.evaluate("""([w,v]) => {
      const q=[...document.querySelectorAll('#ask-rows .ask-in')],sel=q[0];
      sel.value=w;sel.dispatchEvent(new Event('change',{bubbles:true}));
      const el=q[{url:1,h:2,b:3}[w]];
      if(el.tagName==='SELECT'){const o=[...el.options].find(
        x=>x.textContent.trim()===v||x.value===v);el.value=o.value;}
      else el.value=v;
      el.dispatchEvent(new Event('change',{bubbles:true}));
      document.getElementById('ask-ok').click();}""", [where, value])
    time.sleep(0.6)


def test_named_moved_kept_and_taken_back(page):
    pg, _, _ = page
    _doc(pg)
    _select(pg, 1, 3, 1, 10)
    _bookmark(pg, "the sampling!")
    assert pg.evaluate(BMS) == ["the_sampling:sampled"], pg.evaluate(BMS)
    # the words are still highlighted, and the place is stored with them
    assert pg.evaluate("String(getSelection())") == "sampled"
    assert '<span data-bm="the_sampling">sampled</span>' in _html(pg)
    # at the caret: a place between two letters, which typing goes past
    _caret_at(pg, 2, 11)
    _bookmark(pg, "spot")
    assert pg.evaluate(BMS) == ["the_sampling:sampled", "spot:"]
    html = _html(pg)
    assert 'Results are<span data-bm="spot"></span> in the second' in html, html
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert pg.evaluate(BMS) == ["the_sampling:sampled", "spot:"]
    # typed in, split by Enter, joined again: both are where they were
    _caret_at(pg, 1, 0)
    pg.keyboard.type("So: ")
    _caret_at(pg, 2, 0)
    pg.keyboard.press("Enter")
    time.sleep(0.2)
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert pg.evaluate(BMS) == ["the_sampling:sampled", "spot:"]
    # the same name again moves it
    _select(pg, 3, 4, 3, 9)
    _bookmark(pg, "the_sampling")
    assert pg.evaluate(BMS) == ["spot:", "the_sampling:there"], pg.evaluate(BMS)
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    assert "the_sampling:there" not in pg.evaluate(BMS)
    pg.keyboard.press("Control+y")
    time.sleep(0.4)
    assert "the_sampling:there" in pg.evaluate(BMS)
    # a copy leaves the name behind, a cut takes it along
    copy = """(cut) => {const e=document.querySelector('.lb-live .lb-tx');
      const d=new DataTransfer();
      e.dispatchEvent(new ClipboardEvent(cut?'cut':'copy',{clipboardData:d,
        bubbles:true,cancelable:true}));window.__clip=d;
      return d.getData('text/html');}"""
    paste = """() => {const e=document.querySelector('.lb-live .lb-tx');
      e.dispatchEvent(new ClipboardEvent('paste',{clipboardData:window.__clip,
        bubbles:true,cancelable:true}));}"""
    _select(pg, 3, 0, 3, 10)
    assert 'data-bm="the_sampling"' in pg.evaluate(copy, False)
    _caret_at(pg, 1, 0)
    pg.evaluate(paste)
    time.sleep(0.4)
    assert pg.evaluate(BMS).count("the_sampling:there") == 1
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx p')[1].textContent")\
        .startswith("See there.")
    _select(pg, 3, 0, 3, 10)
    pg.evaluate(copy, True)
    time.sleep(0.3)
    assert "the_sampling:there" not in pg.evaluate(BMS)
    _caret_at(pg, 0, 7)
    pg.evaluate(paste)
    time.sleep(0.4)
    assert pg.evaluate(BMS)[0] == "the_sampling:there", pg.evaluate(BMS)
    # over several paragraphs: each one's words, one bookmark
    _select(pg, 1, 4, 2, 5)
    _bookmark(pg, "long one")
    parts = [b for b in pg.evaluate(BMS) if b.startswith("long_one")]
    assert len(parts) >= 2, parts


def test_renamed_deleted_listed_and_gone_to(page):
    pg, _, _ = page
    _doc(pg)
    _select(pg, 1, 3, 1, 10)
    _bookmark(pg, "sampling")
    _select(pg, 3, 4, 3, 9)
    _link(pg, "b", "sampling")
    assert '<a data-to="b:sampling">there</a>' in _html(pg)
    # Ctrl and a click follows it
    pg.evaluate("""() => {const a=document.querySelector('.lb-live .lb-tx a[data-to]');
      a.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,
        ctrlKey:true}));}""")
    time.sleep(0.5)
    assert pg.evaluate("String(getSelection())") == "sampled"
    # a heading: it is given a label, and the link holds when it is reworded
    _select(pg, 2, 0, 2, 7)
    _link(pg, "h", "Methods")
    html = _html(pg)
    assert '<a data-to="h:sec:methods">Results</a>' in html, html
    assert 'data-lbl="sec:methods"' in html
    _caret_at(pg, 0, 7)
    pg.keyboard.type(" and means")
    time.sleep(0.4)
    pg.evaluate("""() => {const a=document.querySelector('.lb-live .lb-tx a[data-to]');
      a.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,
        ctrlKey:true}));}""")
    time.sleep(0.5)
    assert pg.evaluate("""() => {const n=getSelection().anchorNode;
      return (n.nodeType===3?n.parentNode:n).closest('p').textContent;}""") \
        == "Methods and means"
    # the question comes back as it was answered
    _select(pg, 3, 5, 3, 8)
    pg.keyboard.press("Control+k")
    time.sleep(0.5)
    was = pg.evaluate("[...document.querySelectorAll('#ask-rows .ask-in')]"
                      ".map(e=>e.value)")
    assert was[0] == "b" and was[3] == "sampling", was
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # Go to: in Find & replace, Ctrl+G
    _caret_at(pg, 3, 0)
    pg.keyboard.press("Control+g")
    time.sleep(0.5)
    rows = pg.evaluate("[...document.querySelectorAll('#find-go .lb-goto-r')]"
                       ".map(b=>b.textContent)")
    assert rows == ["samplingsampledpage 1", "Methods and meanspage 1"], rows
    pg.evaluate("document.querySelector('#find-go .lb-goto-r').click()")
    time.sleep(0.5)
    assert pg.evaluate("String(getSelection())") == "sampled"
    pg.evaluate("document.getElementById('find-close').click()")
    time.sleep(0.4)
    # rename: the links to it follow
    pg.evaluate("document.getElementById('lb-bm').click()")
    time.sleep(0.4)
    pg.evaluate("""() => {const r=document.querySelector('.lb-bmrow');
      [...r.querySelectorAll('button')].find(b=>b.textContent==='Rename').click();
      const i=r.querySelector('input');i.value='water work';
      i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));}""")
    time.sleep(0.5)
    html = _html(pg)
    assert 'data-bm="water_work"' in html and 'data-to="b:water_work"' in html, html
    # delete: the words stay
    pg.evaluate("""() => [...document.querySelectorAll('.lb-bmrow button')]
      .find(b=>b.textContent==='Delete').click()""")
    time.sleep(0.5)
    html = _html(pg)
    assert "data-bm=" not in html and "We sampled the water" in html, html
    pg.keyboard.press("Escape")


def test_through_a_section_break_and_into_a_page(page, tmp_path):
    pg, ctx, _ = page
    _doc(pg)
    _select(pg, 2, 0, 2, 7)
    _bookmark(pg, "res")
    _select(pg, 1, 3, 1, 10)
    _link(pg, "b", "res")
    _caret_at(pg, 2, 0)
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(1.5)
    secs = _html(pg, "Object.values(p.flows||{}).map(f=>f.html||'').join('|')"
                     "+'|'+((p.flow||{}).html||'')")
    assert secs.count('data-bm="res"') == 1 and secs.count('data-to="b:res"') == 1
    # gone to from the other section
    pg.evaluate("document.getElementById('lb-bm').click()")
    time.sleep(0.5)
    pg.evaluate("""() => [...document.querySelectorAll('.lb-bmrow button')]
      .find(b=>b.textContent==='Go to').click()""")
    time.sleep(1)
    assert pg.evaluate("String(getSelection())") == "Results"
    # an HTML page's link goes to the words
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "bm.html"
    dst.write_bytes(open(dl.value.path(), "rb").read())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(1.5)
    got = p2.evaluate("""() => {const a=document.querySelector(
      '.print-page .lb-tx a[href="#jvb-res"]'),t=document.getElementById('jvb-res');
      const pages=[...document.querySelectorAll('.print-page')];
      return [!!a,t&&t.textContent,t&&pages.indexOf(t.closest('.print-page')),
        document.querySelectorAll('#jvb-res').length];}""")
    p2.close()
    assert got == [True, "Results", 1, 1], got


def test_word_out_and_back(page, tmp_path):
    pg, _, _ = page
    _doc(pg)
    _select(pg, 1, 3, 1, 10)
    _bookmark(pg, "sampling")
    _caret_at(pg, 2, 11)
    _bookmark(pg, "spot")
    _select(pg, 3, 4, 3, 9)
    _link(pg, "b", "spot")
    _select(pg, 3, 0, 3, 3)
    _link(pg, "h", "Methods")
    html = _html(pg)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "bm.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    assert doc.count("<w:bookmarkStart") == 3 == doc.count("<w:bookmarkEnd")
    assert 'w:name="sampling"' in doc and 'w:name="spot"' in doc
    assert '<w:hyperlink w:anchor="spot">' in doc
    assert 'w:name="_Jv_sec_methods"' in doc
    assert '<w:hyperlink w:anchor="_Jv_sec_methods">' in doc
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(path.read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(2)
    back = pg.evaluate("SemApp.deckPres().flow.html")
    for bit in ('<span data-bm="sampling">sampled</span>',
                'Results are<span data-bm="spot"></span> in the second',
                '<a data-to="b:spot">there</a>', 'data-lbl="sec:methods"',
                '<a data-to="h:sec:methods">See</a>'):
        assert bit in html, (bit, html)
        assert bit in back, (bit, back)
