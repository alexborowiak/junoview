"""A logbook's lines are numbered in the margin.

Driven in a real Chromium: numbering through the document, on each page and
in each section, every so many lines, with a paragraph left out, a table's
rows never counted and each number on its own line; in an HTML page as in
the editor; undo; and a Word file, out and back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import os
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _caret_at

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

WORDS = "The survey of the northern shelf found warmer water than before. " * 5

# every number drawn in the live column, and the line it is on
SEEN = """() => {const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb,
  t=d2.querySelector('.lb-tx'),top=t.getBoundingClientRect().top;
  const lines=[];
  t.querySelectorAll('p').forEach(p=>{const r=document.createRange();
    r.selectNodeContents(p);const ys=[];
    [...r.getClientRects()].forEach(q=>{const y=(q.top+q.bottom)/2;
      if(q.height&&!ys.some(z=>Math.abs(z-y)<6)) ys.push(y);});
    if(!ys.length){const q=p.getBoundingClientRect();ys.push((q.top+q.bottom)/2);}
    ys.forEach(y=>lines.push([y,p.dataset.tbl?1:0,p.dataset.nl?1:0]));});
  const nums=[...d2.querySelectorAll('.lb-lnp i')].map(i=>{
    const r=i.getBoundingClientRect(),y=(r.top+r.bottom)/2,
      near=lines.filter(l=>Math.abs(l[0]-y)<7);
    return [+i.textContent,near.length?lines.indexOf(near[0]):-1,
      r.right<d2.getBoundingClientRect().left,
      Math.floor((y-top)/c.k/c.pitch)];});
  return {nums,lines:lines.map(l=>[l[1],l[2]])};}"""


def _open(pg, tmp_path, name, html, more=None):
    f = tmp_path / f"{name}.junoview"
    box = {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 0,
           "fh": 82.9, "text": ""}
    d = {"name": name, "kind": "logbook", "page": "a4p",
         "flow": {"k": "text", "text": "x", "html": html},
         "slides": [{"layout": "blank", "panes": [], "annots": [box]}]}
    d.update(more or {})
    f.write_text(json.dumps({"junoview": 1, "presentations": [d]}),
                 encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    pg.wait_for_function(f"SemApp.deckPres()&&SemApp.deckPres().name==='{name}'"
                         "&&!!document.querySelector('.lb-body.lb-live .lb-tx p')",
                         timeout=20000)
    time.sleep(2.5)


def _pick(pg, sel):
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-lblayout'))")
    time.sleep(0.2)
    pg.evaluate("document.getElementById('lb-lnum').click()")
    time.sleep(0.3)
    pg.evaluate(f"document.querySelector('#lb-lnum-menu {sel}').click()")
    time.sleep(1.5)


def _docx(pg, path):
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path.write_bytes(open(dl.value.path(), "rb").read())
    return zipfile.ZipFile(path)


BODY = (f'<p data-st="h1">Start</p><p>{WORDS}</p><p></p>'
        '<p data-tbl="t1" data-cw="1,1"><span data-td="1">a</span>'
        '<span data-td="1">b</span></p>'
        '<p data-tbl="t1" data-cw="1,1"><span data-td="1">c</span>'
        '<span data-td="1">d</span></p>' + f"<p>{WORDS}</p>" * 18)


def test_counted_drawn_left_out_and_undone(page, tmp_path):
    pg, ctx, _ = page
    _open(pg, tmp_path, "Lines", BODY)
    # (the words settle first: the file's plain text is not their own)
    pg.keyboard.press("Escape")
    pg.evaluate("document.activeElement.blur()")
    time.sleep(0.5)
    assert pg.evaluate("document.querySelectorAll('.lb-lnp').length") == 0
    _pick(pg, '[data-lnm="doc"]')
    assert pg.evaluate("JSON.stringify(SemApp.deckPres().lbln)") \
        == '{"m":"doc","n":1}'
    got = pg.evaluate(SEEN)
    nums, lines = got["nums"], got["lines"]
    # each number in the margin, on a line of its own, in order, and the
    # table's two rows passed over
    assert len(nums) > 40 and all(n[1] >= 0 and n[2] for n in nums), nums[:5]
    assert [n[0] for n in nums] == list(range(1, len(nums) + 1))
    counted = [i for i, ln in enumerate(lines) if not ln[0]]
    assert [n[1] for n in nums] == counted[:len(nums)]
    assert any(ln[0] for ln in lines)
    pages = sorted({n[3] for n in nums})
    assert pages[:2] == [0, 1], pages
    last0 = max(n[0] for n in nums if n[3] == 0)
    assert min(n[0] for n in nums if n[3] == 1) == last0 + 1
    # from 1 on each page
    _pick(pg, '[data-lnm="page"]')
    nums = pg.evaluate(SEEN)["nums"]
    assert min(n[0] for n in nums if n[3] == 1) == 1
    # every fifth
    _pick(pg, '[data-lnn="5"]')
    nums = pg.evaluate(SEEN)["nums"]
    assert [n[0] for n in nums if n[3] == 0] == list(range(5, last0 + 1, 5)), nums
    # an undo each, and off
    for want in ('{"m":"page","n":1}', '{"m":"doc","n":1}', "undefined"):
        pg.keyboard.press("Escape")
        pg.evaluate("document.activeElement&&document.activeElement.blur&&"
                    "document.activeElement.blur()")
        pg.keyboard.press("Control+z")
        time.sleep(0.8)
        assert pg.evaluate("String(JSON.stringify(SemApp.deckPres().lbln))") == want
    time.sleep(0.5)
    assert pg.evaluate("document.querySelectorAll('.lb-lnp').length") == 0
    # a paragraph left out
    _pick(pg, '[data-lnm="doc"]')
    _caret_at(pg, 1, 5)
    time.sleep(0.3)
    _pick(pg, "#lb-lnum-skip")
    time.sleep(0.6)
    got = pg.evaluate(SEEN)
    skipped = [i for i, ln in enumerate(got["lines"]) if ln[1]]
    assert skipped and not [n for n in got["nums"] if n[1] in skipped]
    assert [n[0] for n in got["nums"]] == list(range(1, len(got["nums"]) + 1))
    time.sleep(1.2)
    assert 'data-nl="1"' in pg.evaluate("SemApp.deckPres().flow.html")
    # typing another line numbers it, and moves those under it on
    before = len([n for n in got["nums"] if n[3] == 0])
    _caret_at(pg, 0, 5)
    pg.keyboard.press("Enter")
    pg.keyboard.type("A line more")
    time.sleep(0.8)
    got = pg.evaluate(SEEN)
    assert [n[0] for n in got["nums"]] == list(range(1, len(got["nums"]) + 1))
    assert len([n for n in got["nums"] if n[3] == 0]) >= before
    # numbers are no words
    assert "1" not in pg.evaluate(
        "document.querySelector('.lb-live .lb-tx p').textContent")
    # an HTML page's: the same numbers, on their own page
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "ln.html"
    dst.write_bytes(open(dl.value.path(), "rb").read())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(1.5)
    out = p2.evaluate("""() => [...document.querySelectorAll('.print-page')].map(pp=>{
      const r=pp.getBoundingClientRect(),b=pp.querySelector('.lb-body')
        .getBoundingClientRect();
      return [...pp.querySelectorAll('.lb-lnp i')].filter(i=>{
        const q=i.getBoundingClientRect();
        return q.top>=r.top&&q.bottom<=r.bottom&&q.right<b.left&&q.left>r.left;})
        .map(i=>+i.textContent);})""")
    p2.close()
    flat = [n for p in out for n in p]
    assert flat == list(range(1, len(flat) + 1)) and len(out) >= 2, out
    # the row it is on
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 860})
        time.sleep(0.9)
        fit = pg.evaluate("""() => {document.getElementById('rbn-tab-lblayout').click();
          const b=document.getElementById('edit-tools');
          const gs=[...b.querySelectorAll('.rbn-grp')].filter(g=>g.offsetWidth);
          return Math.max(...gs.map(g=>g.getBoundingClientRect().right))
            <=b.getBoundingClientRect().right+1;}""")
        assert fit, w


def test_through_sections_and_a_word_file(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, "Secs", f"<p>{WORDS}</p>" * 3, {
        "flows": {"s2": {"k": "text", "text": "y",
                         "html": f'<p data-nl="1">Left out</p><p>{WORDS}</p>' * 2}},
        "sections": {"s2": {"name": "Two"}},
        "slides": [
            {"layout": "blank", "panes": [], "annots": [
                {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 0,
                 "fh": 82.9, "text": ""}]},
            {"layout": "blank", "panes": [], "sec": "s2", "annots": [
                {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 0,
                 "fh": 82.9, "text": ""}]}]})
    _pick(pg, '[data-lnm="doc"]')
    # the other section's page is a picture, and has its own numbers on it
    # (and goes on from the section before)
    pg.evaluate("document.querySelector('.deck-stage').scrollTop=700")
    time.sleep(1.5)
    # (the thumbnails' copies of the pages are left out)
    every = pg.evaluate("[...document.querySelectorAll('.lb-lnp i')]"
                        ".filter(i=>!i.closest('.mini-lb'))"
                        ".map(i=>+i.textContent)")
    assert len(every) > 15 and sorted(every) == list(range(1, len(every) + 1)), every
    assert pg.evaluate("document.querySelectorAll('.sv-pic .lb-lnp i').length") > 3
    _pick(pg, '[data-lnm="sec"]')
    time.sleep(1)
    all_ = pg.evaluate("[...document.querySelectorAll('.lb-lnp i')]"
                       ".filter(i=>!i.closest('.mini-lb'))"
                       ".map(i=>+i.textContent)")
    assert all_.count(1) == 2, all_
    _pick(pg, '[data-lnn="2"]')
    z = _docx(pg, tmp_path / "ln.docx")
    doc = z.read("word/document.xml").decode()
    assert doc.count('<w:lnNumType w:countBy="2" w:restart="newSection"/>') == 2
    assert doc.count("<w:suppressLineNumbers/>") == 2
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode((tmp_path / "ln.docx").read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(1.5)
    assert pg.evaluate("JSON.stringify(SemApp.deckPres().lbln)") \
        == '{"m":"sec","n":2}'
    assert pg.evaluate("Object.values(SemApp.deckPres().flows)[0].html")\
        .count('data-nl="1"') == 2
