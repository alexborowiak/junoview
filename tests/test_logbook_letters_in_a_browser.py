"""Hyphenation and drop caps in a logbook.

Driven in a real Chromium: automatic hyphenation (CSS hyphens:auto in the
document's language) applies to the column only, never to a heading, table or
code block; an optional hyphen breaks a word with hyphenation on or off; a
drop cap is drawn on the first letter, dropped or in the margin, leaves the
text unchanged and its lines never split across a page end; each is one
Ctrl+Z step; the Word file and the standalone page carry both.

The browser's hyphenation dictionaries come with its updates, which a
headless browser does not fetch, so what they break is only visible where
they are present.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import time
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_page_ends_in_a_browser import _open, _page_of
from test_logbook_page_numbers_in_a_browser import _tab, shot
from test_logbook_word_features_in_a_browser import _caret_at, _deck

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")
WORDS = ("nce upon a midnight dreary while I pondered weak and weary over many a "
         "quaint and curious volume of forgotten lore while I nodded nearly napping "
         "suddenly there came a tapping ") * 4
LONG = ("internationalisation incomprehensibilities characteristically "
        "responsibilities telecommunications ") * 8

# where each line of paragraph i starts, from the column's left (its drop
# cap's letter left out: the browser says that is a line above)
STARTS = r"""i => {const p=document.querySelectorAll('.lb-body.lb-live .lb-tx>p')[i];
  const c=document.querySelector('.lb-body.lb-live')._lb,n=p.firstChild;
  const r=document.createRange();r.setStart(n,1);r.setEnd(n,n.nodeValue.length);
  const L=p.parentNode.getBoundingClientRect().left,out=[];let b=0;
  for(const x of r.getClientRects()){if((x.top+x.bottom)/2<b) continue;b=x.bottom;
    out.push(Math.round((x.left-L)/c.k));}
  return out;}"""


def _menu(pg, tab, button, words):
    _tab(pg, tab)
    r = pg.evaluate(f"""() => {{const r=document.getElementById('{button}')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width];}}""")
    assert r[2] > 0
    pg.mouse.click(r[0], r[1])
    time.sleep(0.4)
    shot(pg, f"t1106-{button}")
    r = pg.evaluate("""([m,w]) => {const b=[...document.querySelectorAll(
      '#'+m+'-menu .dc-mi')].find(b=>b.textContent.startsWith(w));
      const r=b.getBoundingClientRect();return [r.left+30,r.top+r.height/2];}""",
                    [button, words])
    pg.mouse.click(r[0], r[1])
    time.sleep(0.9)


def _hyph(pg):
    return pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx>p')].map(p=>getComputedStyle(p).hyphens)""")


def test_hyphenation_is_the_documents_and_never_a_headings(page, tmp_path):
    pg, ctx, _ = page
    _open(pg, tmp_path, '<p data-st="h1">Heading</p>' + f"<p>{LONG}</p>"
          '<p data-st="pre">code here</p><p data-tbl="t1" data-cw="50,50">'
          '<span data-td="1">a</span><span data-td="1">b</span></p>'
          f'<p data-st="quote">{LONG}</p>')
    assert set(_hyph(pg)) == {"manual", "none"}
    _caret_at(pg, 1, 4)
    _menu(pg, "lblayout", "lb-hyph", "Automatic")
    assert _deck(pg, "p.lbhy") == 1
    lang = _deck(pg, "p.lblang")
    assert lang in ("en-GB", "en-US") or len(lang) == 2
    assert _hyph(pg)[:5] == ["manual", "auto", "none", "manual", "auto"]
    assert pg.evaluate("document.querySelector('.lb-body.lb-live .lb-tx').lang") == lang
    # the caret is still in the text
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    # another language, from the form; the caret back after it
    _menu(pg, "lblayout", "lb-hyph", "Language")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.evaluate("document.querySelector('#ask-rows select').value='de'")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(1)
    assert _deck(pg, "p.lblang") == "de"
    assert pg.evaluate("document.querySelector('.lb-body.lb-live .lb-tx').lang") == "de"
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    # the standalone page
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "hy.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    assert p2.evaluate("""() => {const t=document.querySelector('.print-page .lb-tx');
      return [t.lang,getComputedStyle(t.children[1]).hyphens];}""") == ["de", "auto"]
    p2.close()
    # off, and Ctrl+Z brings it back
    _menu(pg, "lblayout", "lb-hyph", "Off")
    assert _deck(pg, "p.lbhy||0") == 0 and "auto" not in _hyph(pg)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.press("Control+z")
    time.sleep(1)
    assert _deck(pg, "p.lbhy") == 1 and _hyph(pg)[1] == "auto"


def test_an_optional_hyphen_breaks_its_word_and_goes_to_word(page, tmp_path):
    pg, _, _ = page
    w = "x" * 50
    _open(pg, tmp_path, f"<p>Some words here and {w}{w}</p>")
    _caret_at(pg, 0, 70)
    _menu(pg, "lblayout", "lb-hyph", "Optional hyphen")
    pg.wait_for_function("(SemApp.deckPres().flow.html||SemApp.deckPres().flow.text"
                         "||'').includes('\\u00ad')", timeout=8000)
    # the word breaks there: its halves are on two lines
    tops = pg.evaluate("""() => {const p=document.querySelector(
      '.lb-body.lb-live .lb-tx>p'),w=document.createTreeWalker(p,4);let n,out=[];
      while((n=w.nextNode())){for(const at of [30,40])
        if(n.nodeValue.includes('x'.repeat(20))){}}
      const r=document.createRange();r.selectNodeContents(p);
      return [...r.getClientRects()].map(x=>Math.round(x.top));}""")
    assert len(set(tops)) == 2, tops
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = tmp_path / "soft.docx"
    path.write_bytes(data)
    assert "<w:softHyphen/>" in zipfile.ZipFile(path).read(
        "word/document.xml").decode()
    _import(pg, data)
    text = pg.evaluate("SemApp.deckPres().flow.text")
    assert text == f"Some words here and {w}­{w}", text


def _import(pg, data):
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(1.5)


def test_a_drop_cap_is_drawn_and_the_words_are_as_they_were(page, tmp_path):
    pg, ctx, _ = page
    _open(pg, tmp_path, f"<p>O{WORDS}</p><p>M{WORDS}</p><p>Plain</p>")
    assert pg.evaluate(STARTS, 1)[1:] == [0] * (len(pg.evaluate(STARTS, 1)) - 1)
    _caret_at(pg, 0, 5)
    _menu(pg, "images", "lb-dc", "Dropped, 3 lines")
    got = pg.evaluate(STARTS, 0)
    assert got[1] == got[2] > 30 and abs(got[0] - got[1]) < 6 and got[3] == 0, got
    # in the margin, the lines are where they were and the letter beside them
    _caret_at(pg, 1, 5)
    _menu(pg, "images", "lb-dc", "In margin, 2 lines")
    got = pg.evaluate(STARTS, 1)
    assert all(0 <= x <= 2 for x in got), got
    letter = pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx>p')[1];const r=document.createRange();
      r.setStart(p.firstChild,0);r.setEnd(p.firstChild,1);
      const x=r.getClientRects()[0];
      return [x.left,x.right,p.getBoundingClientRect().left];}""")
    assert letter[1] < letter[2] and letter[2] - letter[0] < 90, letter
    # nothing hides it: what is there is the column's own
    assert pg.evaluate("""() => {const d=document.querySelector('.lb-body.lb-live'),
      w=d.firstElementChild;return [getComputedStyle(w).overflowX,
      getComputedStyle(w).overflowY];}""") == ["visible", "clip"]
    shot(pg, "t1106-drop")
    assert pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-tx>p')]"
                       ".map(p=>p.textContent.slice(0,6))") == [
        "Once u", "Mnce u", "Plain"]
    pg.wait_for_function("(SemApp.deckPres().flow.html||'').includes('data-dc=\"m2\"')",
                         timeout=8000)
    assert 'data-dc="d3"' in pg.evaluate("SemApp.deckPres().flow.html")
    # the menu says which
    _caret_at(pg, 1, 5)
    pg.evaluate("document.getElementById('lb-dc').click()")
    time.sleep(0.3)
    assert pg.evaluate("[...document.querySelectorAll('#lb-dc-menu .dc-mi')]"
                       ".filter(b=>b.getAttribute('aria-checked')==='true')"
                       ".map(b=>b.textContent)") == ["In margin, 2 lines"]
    pg.evaluate("document.getElementById('lb-dc').click()")
    # typed over: the room in the margin is the new letter's
    was = pg.evaluate("document.querySelectorAll('.lb-live .lb-tx>p')[1].style"
                      ".getPropertyValue('--dcw')")
    _caret_at(pg, 1, 0)
    pg.keyboard.press("Delete")
    pg.keyboard.type("I")
    time.sleep(0.8)
    now = pg.evaluate("document.querySelectorAll('.lb-live .lb-tx>p')[1].style"
                      ".getPropertyValue('--dcw')")
    assert float(now[:-2]) < float(was[:-2])
    assert all(0 <= x <= 2 for x in pg.evaluate(STARTS, 1))
    # Enter in the middle: the second half has none
    _caret_at(pg, 0, 40)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    dcs = "[...document.querySelectorAll('.lb-body.lb-live .lb-tx>p')]" \
        ".map(p=>p.dataset.dc||'')"
    assert pg.evaluate(dcs) == ["d3", "", "m2", ""]
    pg.keyboard.press("Control+z")
    time.sleep(0.6)
    assert pg.evaluate(dcs) == ["d3", "m2", ""]
    # None, and Ctrl+Z
    _caret_at(pg, 0, 5)
    _menu(pg, "images", "lb-dc", "None")
    assert pg.evaluate(dcs) == ["", "m2", ""]
    pg.keyboard.press("Control+z")
    time.sleep(0.6)
    assert pg.evaluate(dcs) == ["d3", "m2", ""]
    pg.wait_for_function("(SemApp.deckPres().flow.html||'').includes('data-dc=\"d3\"')",
                         timeout=8000)
    # the standalone page draws both
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "dc.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    assert p2.evaluate("""() => {const d=document.querySelector('.print-page .lb-body');
      const ps=d.querySelectorAll('.lb-tx>p');return [
        getComputedStyle(ps[0],'::first-letter').initialLetter.split(' ')[0],
        getComputedStyle(ps[1],'::first-letter').initialLetter.split(' ')[0],
        getComputedStyle(d).overflowX];}""") == ["3", "2", "visible"]
    p2.close()


def test_its_lines_are_not_parted_and_a_list_has_none(page, tmp_path):
    pg, _, _ = page
    # room for two lines at the foot: a four-line drop cap goes whole
    _open(pg, tmp_path, _page_of(44, f'<p data-dc="d4">O{WORDS}</p>'
                                 '<p data-list="bullet">item</p>'))
    at = pg.evaluate(r"""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,tx=d2.querySelector('.lb-tx'),T=tx.getBoundingClientRect().top;
      const p=tx.children[44],n=p.firstChild,r=document.createRange();
      r.setStart(n,1);r.setEnd(n,n.nodeValue.length);let b=0;const out=[];
      for(const x of r.getClientRects()){if((x.top+x.bottom)/2<b) continue;b=x.bottom;
        out.push(Math.floor(((x.top+x.bottom)/2-T)/c.k/c.pitch));}
      return out.slice(0,5);}""")
    assert at == [1, 1, 1, 1, 1], at
    # a list's item, and an empty line, have none
    _caret_at(pg, 45, 1)
    _menu(pg, "images", "lb-dc", "Dropped, 2 lines")
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx>p')[45]"
                       ".dataset.dc||''") == ""


def test_word_out_and_back(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, f'<p data-st="h1">Title here</p><p data-dc="d3">O{WORDS}</p>'
          f'<p data-dc="m2">“Quoted” {WORDS}</p><p>Plain</p>',
          extra={"lbhy": 1, "lblang": "en-GB"})
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = Path(SHOTS or tmp_path) / "letters.docx"
    path.write_bytes(data)
    z = zipfile.ZipFile(path)
    doc = z.read("word/document.xml").decode()
    assert doc.count('w:dropCap="drop" w:lines="3"') == 1
    assert doc.count('w:dropCap="margin" w:lines="2"') == 1
    assert ">O</w:t>" in doc and "“Q</w:t>" in doc
    assert "<w:autoHyphenation/>" in z.read("word/settings.xml").decode()
    sty = z.read("word/styles.xml").decode()
    assert '<w:lang w:val="en-GB"/>' in sty and "<w:suppressAutoHyphens/>" in sty
    _import(pg, data)
    assert _deck(pg, "[p.lbhy,p.lblang]") == [1, "en-GB"]
    assert pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-tx>p')]"
                       ".map(p=>[p.dataset.dc||'',p.textContent.slice(0,9)])") == [
        ["", "Title her"], ["d3", "Once upon"], ["m2", "“Quoted” "], ["", "Plain"]]
