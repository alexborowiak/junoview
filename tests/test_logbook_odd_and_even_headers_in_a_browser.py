"""A logbook's odd and even pages have their own headers and footers.

Driven in a real Chromium: the switch in the header's bar starts the even
pages' header as the odd one with left and right swapped; a header opened on
an even page is the even one and the bar says so; the page number shown says
which kind a page is; Page number has "Bottom of page, outside edge"; the
switch is one Ctrl+Z step; the Word file and the standalone page have both.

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
from test_logbook_page_numbers_in_a_browser import _format, _go, _menu, _tab, shot
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")

# what page i wears at its head or foot: its words and the side they are at
WEARS = """([i,k]) => {const el=document.querySelector(
  '#deck-stage .sv-pic[data-si="'+i+'"]')||document.querySelector(
  '#deck-stage>.slide.sv-live');
  const h=el.querySelector(k);if(!h) return null;
  const r=document.createRange();r.selectNodeContents(h);
  const t=r.getBoundingClientRect(),b=h.getBoundingClientRect();
  const l=t.left-b.left,e=b.right-t.right;
  return [h.textContent,Math.abs(l-e)<4?'c':l<e?'l':'r'];}"""


def _wears(pg, kind):
    out = []
    was = pg.evaluate("document.getElementById('deck-stage').scrollTop")
    for i in range(pg.evaluate("SemApp.deckPres().slides.length")):
        pg.evaluate("""i => {const st=document.getElementById('deck-stage');
          const el=document.querySelector('#deck-stage .sv-pic[data-si="'+i+'"]')
            ||document.querySelector('#deck-stage>.slide.sv-live');
          st.scrollTop+=el.getBoundingClientRect().top
            -st.getBoundingClientRect().top-40;}""", i)
        pg.wait_for_function("""i => {const el=document.querySelector(
          '#deck-stage .sv-pic[data-si="'+i+'"]')||document.querySelector(
          '#deck-stage>.slide.sv-live');
          return !!(el&&el.querySelector('.lb-body'));}""", arg=i, timeout=8000)
        time.sleep(0.6)      # drawn again when it has changed
        got = pg.evaluate(WEARS, [i, kind])
        out.append(tuple(got) if got else None)
    pg.evaluate("y => {document.getElementById('deck-stage').scrollTop=y;}", was)
    time.sleep(0.3)
    return out


def _pages(pg, n):
    _new_logbook(pg)
    for k in range(n):
        if k:
            pg.keyboard.press("Control+Enter")
            time.sleep(0.6)
        pg.keyboard.type(f"Page {k + 1}")
    time.sleep(0.8)
    _go(pg, 0)


def _open(pg, which="head"):
    _tab(pg, "lblayout")
    pg.evaluate(f"document.getElementById('lb-{which}').click()")
    time.sleep(0.6)
    assert pg.evaluate("document.activeElement.classList.contains('lb-hf-ed')")


def _bar(pg):
    return pg.evaluate("document.querySelector('.lb-hf-bar .lb-hf-lab').textContent")


def _switch(pg):
    r = pg.evaluate("""() => {const r=document.querySelector(
      '.lb-hf-bar .lb-hf-eo input').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(r[0], r[1])
    time.sleep(0.8)


def test_the_switch_the_bar_and_undo(page):
    pg, _, _ = page
    _pages(pg, 3)
    _open(pg)
    assert _bar(pg) == "Header"
    pg.keyboard.type("Cruise report", delay=0)
    _switch(pg)
    # the words typed are kept, and it is the odd pages' that is open
    assert _bar(pg) == "Odd page header"
    assert pg.evaluate("document.querySelector('.lb-hf-ed').textContent") \
        == "Cruise report"
    shot(pg, "t1104-bar")
    # both bars on the stage, clear of the typed text, at 1320 px and
    # narrower widths
    for w in (1320, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 860})
        time.sleep(0.8)
        if not pg.evaluate("!!document.querySelector('.lb-hf-ed')"):
            _open(pg)
        at = pg.evaluate("""() => {const R=e=>{const r=e.getBoundingClientRect();
          return [r.left,r.top,r.right,r.bottom];};
          const s=R(document.getElementById('deck-stage'));
          const e=R(document.querySelector('.lb-hf-ed'));
          const t=R(document.querySelector('.lb-body.lb-live .lb-tx'));
          return [...document.querySelectorAll('.lb-hf-bar')].map(b=>{const r=R(b);
            return [r[0]>=s[0]&&r[2]<=s[2],r[3]<=e[1]||r[1]>=e[3],r[3]<=t[1]+4];});}""")
        shot(pg, f"t1104-bar-{w}")
        assert len(at) == 2 and all(all(b) for b in at), (w, at)
    pg.set_viewport_size({"width": 1320, "height": 860})
    time.sleep(0.6)
    if not pg.evaluate("!!document.querySelector('.lb-hf-ed')"):
        _open(pg)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    head = _deck(pg, "p.head")
    assert _deck(pg, "p.lbeo") == 1
    assert head["text"] == "Cruise report" and not head.get("align")
    assert head["even"] == {"text": "Cruise report", "align": "right"}
    assert _wears(pg, ".slide-head") == [
        ("Cruise report", "l"), ("Cruise report", "r"), ("Cruise report", "l")]
    # opened on an even page: the even one, and the bar says so
    _go(pg, 1)
    _open(pg)
    assert _bar(pg) == "Even page header"
    pg.keyboard.press("Control+a")
    pg.keyboard.type("RRS Discovery", delay=0)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    assert _wears(pg, ".slide-head") == [
        ("Cruise report", "l"), ("RRS Discovery", "r"), ("Cruise report", "l")]
    # off: every page wears the odd pages'; the even pages' are kept
    _open(pg)
    _switch(pg)
    assert _bar(pg) == "Header"
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert _deck(pg, "p.lbeo||0") == 0
    assert [w[0] for w in _wears(pg, ".slide-head")] == ["Cruise report"] * 3
    pg.keyboard.press("Control+z")
    time.sleep(1)
    assert [w[0] for w in _wears(pg, ".slide-head")] == [
        "Cruise report", "RRS Discovery", "Cruise report"]
    pg.keyboard.press("Control+y")
    time.sleep(1)
    _open(pg)
    _switch(pg)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert _deck(pg, "p.head.even.text") == "RRS Discovery"


def test_the_number_shown_says_odd_or_even_and_the_outside_edge(page):
    pg, _, _ = page
    _pages(pg, 3)
    _menu(pg, "outside edge")
    assert _deck(pg, "[p.lbeo,p.foot.text,p.foot.align,p.foot.even]") == [
        1, "{n}", "right", {"text": "{n}"}]
    assert _wears(pg, ".slide-foot") == [("1", "r"), ("2", "l"), ("3", "r")]
    shot(pg, "t1104-feet")
    # starting at 2, the first page is an even one
    _format(pg, "1", start=2)
    assert _wears(pg, ".slide-foot") == [("2", "l"), ("3", "r"), ("4", "l")]
    # the footer opened on an even page keeps its side
    _open(pg, "foot")
    assert _bar(pg) == "Even page footer"
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    assert _wears(pg, ".slide-foot") == [("2", "l"), ("3", "r"), ("4", "l")]
    # the other places are for both pages, and Remove takes both
    _menu(pg, "Bottom of page, centre")
    assert _wears(pg, ".slide-foot") == [("2", "c"), ("3", "c"), ("4", "c")]
    _menu(pg, "outside edge")
    _menu(pg, "Remove page numbers")
    assert _deck(pg, "p.foot||null") is None
    assert _wears(pg, ".slide-foot") == [None, None, None]


def test_word_out_and_back_and_the_page_on_its_own(page, tmp_path):
    pg, ctx, _ = page
    _pages(pg, 3)
    _menu(pg, "outside edge")
    _open(pg)
    pg.keyboard.type("Odd words", delay=0)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    _go(pg, 1)
    _open(pg)
    assert _bar(pg) == "Even page header"
    pg.keyboard.type("Even words", delay=0)
    pg.evaluate("[...document.querySelectorAll('.lb-hf-bar .lb-hf-al')]"
                ".find(b=>b.dataset.al==='right').click()")
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    want = {"head": _deck(pg, "p.head"), "foot": _deck(pg, "p.foot")}
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "eo.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    assert p2.evaluate("[...document.querySelectorAll('.print-page .slide-head')]"
                       ".map(e=>e.textContent)") == [
                           "Odd words", "Even words", "Odd words"]
    p2.close()
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = Path(SHOTS or tmp_path) / "eo.docx"
    path.write_bytes(data)
    z = zipfile.ZipFile(path)
    assert "<w:evenAndOddHeaders/>" in z.read("word/settings.xml").decode()
    doc = z.read("word/document.xml").decode()
    for t in ('headerReference w:type="even"', 'headerReference w:type="default"',
              'footerReference w:type="even"', 'footerReference w:type="default"'):
        assert doc.count(t) == 1, t
    assert "Even words" in z.read("word/header2.xml").decode()
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(3)
    assert _deck(pg, "p.lbeo") == 1
    for k in ("head", "foot"):
        got = _deck(pg, f"p.{k}")
        assert got["text"] == want[k]["text"]
        assert got.get("align") == want[k].get("align")
        assert got["even"] == want[k]["even"]
    assert _wears(pg, ".slide-head") == [
        ("Odd words", "l"), ("Even words", "r"), ("Odd words", "l")]
    assert _wears(pg, ".slide-foot") == [("1", "r"), ("2", "l"), ("3", "r")]
