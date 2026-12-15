"""Keep with next, keep lines together, widows and orphans.

Driven in a real Chromium: no page of a long logbook ends or starts with a
single line of a paragraph, and the switch on Layout > Keep together turns
that off; a paragraph kept with the next, and one whose lines are kept
together, move to the next page; consecutive headings stay together; empty
lines at a page's foot move to the next page; the standalone page and a
section not on screen break pages at the same lines; typing in a long logbook
does not stutter; the Word file carries all three and reads them back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import os
import random
import time
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_page_numbers_in_a_browser import _go, _tab, shot
from test_logbook_word_features_in_a_browser import _caret_at, _deck

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")

# every line of the live column: [its page, its top there, its paragraph]
LINES = r"""() => {const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb,
 tx=d2.querySelector('.lb-tx'),T=tx.getBoundingClientRect().top,out=[];
 [...tx.querySelectorAll(':scope>p')].forEach((p,i)=>{
  const r=document.createRange();r.selectNodeContents(p);let cur=null;
  const rs=[...r.getClientRects()].filter(x=>x.height);
  if(!rs.length) rs.push(p.getBoundingClientRect());
  rs.forEach(x=>{const t=(x.top-T)/c.k,b=(x.bottom-T)/c.k,m=(t+b)/2;
   if(cur&&m<cur.b) return;
   cur={t,b};const pg=Math.floor(m/c.pitch);out.push([pg,t-pg*c.pitch,i]);});});
 return [c.bh,out];}"""

RULES = r"""() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx>p')].map(p=>
  ({head:/^(h|title|subtitle)/.test(p.dataset.st||''),kn:!!p.dataset.kn,
    kl:!!p.dataset.kl,nw:!!p.dataset.nw,pb:!!p.dataset.pb}))"""


BODY = {"k": "text", "flow": 1, "x": 12.095, "y": 8.552, "w": 75.81, "h": 0,
        "fh": 82.896, "text": ""}


def _open(pg, tmp_path, html, name="Long", extra=None, wait=3.0):
    d = {"name": name, "kind": "logbook", "page": "a4p",
         "flow": {"k": "text", "text": "x", "html": html},
         "slides": [{"layout": "blank", "panes": [], "annots": [dict(BODY)]}]}
    d.update(extra or {})
    f = tmp_path / f"{name}.junoview"
    f.write_text(json.dumps({"junoview": 1, "presentations": [d]}),
                 encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    pg.wait_for_function(f"SemApp.deckPres()&&SemApp.deckPres().name==='{name}'"
                         "&&!!document.querySelector('.lb-body.lb-live .lb-tx p')",
                         timeout=30000)
    time.sleep(wait)


def _broken(pg):
    """The rules the live column breaks: [(page, paragraph, which)]."""
    bh, lines = pg.evaluate(LINES)
    rules = pg.evaluate(RULES)
    count = {}
    for _, _, i in lines:
        count[i] = count.get(i, 0) + 1
    bad, seen = [], {}
    for a, b in zip(lines, lines[1:], strict=False):
        seen[a[2]] = seen.get(a[2], 0) + 1
        if a[1] > bh - 4:
            bad.append((a[0], a[2], "in the foot"))
        if a[0] == b[0]:
            continue
        i, k, r = a[2], seen[a[2]], rules[a[2]]
        if b[2] == i:
            if r["kl"] or r["head"]:
                bad.append((a[0], i, "cut"))
            elif not r["nw"] and (k < 2 or count[i] - k < 2):
                bad.append((a[0], i, "one line alone"))
        elif (r["kn"] or r["head"]) and not rules[b[2]]["pb"]:
            bad.append((a[0], i, "not with the next"))
    return bad


def _first_lines(pg):
    """What each page starts with: [(paragraph, its line)]."""
    _, lines = pg.evaluate(LINES)
    out, seen = {}, {}
    for pn, _, i in lines:
        seen[i] = seen.get(i, 0) + 1
        out.setdefault(pn, (i, seen[i]))
    return [out[k] for k in sorted(out)]


def _words(rnd, n):
    w = "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo".split()
    return " ".join(rnd.choice(w) for _ in range(n))


def _pick(pg, words):
    """Layout > Keep together > `words`, with the mouse."""
    _tab(pg, "lblayout")
    r = pg.evaluate("""() => {const r=document.getElementById('lb-keep')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width];}""")
    assert r[2] > 0
    pg.mouse.click(r[0], r[1])
    time.sleep(0.4)
    shot(pg, "t1105-menu")
    r = pg.evaluate("""w => {const b=[...document.querySelectorAll(
      '#lb-keep-menu .dc-mi')].find(b=>b.textContent===w);
      const r=b.getBoundingClientRect();return [r.left+20,r.top+r.height/2];}""",
                    words)
    pg.mouse.click(r[0], r[1])
    time.sleep(0.8)


def _ticks(pg):
    _tab(pg, "lblayout")
    pg.evaluate("document.getElementById('lb-keep').click()")
    time.sleep(0.3)
    got = pg.evaluate("[...document.querySelectorAll('#lb-keep-menu .dc-mi')]"
                      ".map(b=>b.getAttribute('aria-checked')==='true')")
    pg.evaluate("document.getElementById('lb-keep').click()")
    time.sleep(0.2)
    return got


# 42 lines of text on a page of 46 or 47, then a paragraph of six lines
SIX = "<p>" + " ".join(["wordy"] * 66) + "</p>"


def _page_of(n, after=""):
    return "".join(f"<p>Line {i}</p>" for i in range(n)) + after


def test_a_long_logbook_breaks_no_rule(page, tmp_path):
    pg, _, _ = page
    for seed in (1, 2, 3):
        rnd = random.Random(seed)
        html = ""
        for i in range(110):
            at, n = "", rnd.choice([1, 8, 20, 28, 40, 55, 90, 140])
            r = rnd.random()
            if r < 0.09:
                at, n = f' data-st="{rnd.choice(["h1", "h2", "h3"])}"', 4
            elif r < 0.16:
                at = ' data-kn="1"'
            elif r < 0.23:
                at = ' data-kl="1"'
            elif r < 0.26:
                at = ' data-nw="1"'
            elif r < 0.28:
                at = ' data-pb="1"'
            html += f"<p{at}>P{i} {_words(rnd, n)}</p>"
        _open(pg, tmp_path, html, f"D{seed}")
        assert _deck(pg, "p.slides.length") > 6
        assert _broken(pg) == [], seed
        # typed in: a line more, an Enter, words taken out
        for i, keys in ((20, "words that make more lines of it " * 4), (60, "\n"),
                        (3, "\b" * 30)):
            _caret_at(pg, i, 2)
            pg.keyboard.press("End")
            for k in ([keys] if len(keys) > 1 and keys[0] != "\b" else keys):
                if k == "\n":
                    pg.keyboard.press("Enter")
                elif k == "\b":
                    pg.keyboard.press("Backspace")
                else:
                    pg.keyboard.type(k, delay=0)
            time.sleep(1)
            assert _broken(pg) == [], (seed, i)


def test_the_switches_on_layout_and_the_right_click_menu(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, _page_of(45, SIX + SIX))
    last, n = 45, len(pg.evaluate(LINES)[1])
    assert n > 50
    # one line of the six-line paragraph would fit: it goes whole
    assert _first_lines(pg)[1] == (45, 1), _first_lines(pg)
    _caret_at(pg, last, 2)
    assert _ticks(pg) == [False, False, True]
    _pick(pg, "Widow and orphan control")
    assert _ticks(pg) == [False, False, False]
    assert _first_lines(pg)[1][0] == 45 and _first_lines(pg)[1][1] > 1
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    # one step of Ctrl+Z, in the text
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert _first_lines(pg)[1] == (45, 1)
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert _first_lines(pg)[1][1] > 1
    # its lines kept together: whole again
    _pick(pg, "Keep lines together")
    assert _first_lines(pg)[1] == (45, 1)
    _pick(pg, "Keep lines together")
    assert _first_lines(pg)[1][1] > 1
    _pick(pg, "Widow and orphan control")
    # the line before it kept with it
    _caret_at(pg, 44, 2)
    _pick(pg, "Keep with next")
    assert _first_lines(pg)[1] == (44, 1)
    assert _ticks(pg) == [True, False, True]
    # ...by the right-click menu too, its button pressed while it is on
    # (Shift+right-click on the words: a plain one is the browser's. The
    # paragraph's own box starts in the foot of the page before it, so the
    # press is on its first line)
    xy = pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[44];p.scrollIntoView({block:'center'});
      const w=document.createRange();w.selectNodeContents(p);
      const r=w.getClientRects()[0];return [r.left+20,r.top+8];}""")
    time.sleep(0.5)
    pg.keyboard.down("Shift")
    pg.mouse.click(xy[0], xy[1], button="right")
    pg.keyboard.up("Shift")
    time.sleep(0.5)
    shot(pg, "t1105-rightclick")
    b = pg.evaluate("""() => {const b=[...document.querySelectorAll(
      '#lb-menu .lb-ctx-b')].find(b=>b.textContent==='Keep with next');
      const on=b.getAttribute('aria-pressed');b.click();return on;}""")
    time.sleep(0.8)
    assert b == "true" and _first_lines(pg)[1] == (45, 1)
    # a heading's are its own
    _tab(pg, "home")
    _caret_at(pg, 44, 2)
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.8)
    assert _first_lines(pg)[1] == (44, 1) and _ticks(pg)[:2] == [True, True]
    assert pg.evaluate("[...document.querySelectorAll('#lb-keep-menu .dc-mi')]"
                       ".map(b=>b.disabled)") == [True, True, False]
    # kept with the document
    _caret_at(pg, 45, 2)
    _pick(pg, "Keep lines together")
    pg.wait_for_function("(SemApp.deckPres().flow.html||'').includes('data-kl')",
                         timeout=8000)


def test_headings_in_a_row_and_empty_lines_at_the_foot(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, _page_of(44, '<p data-st="h3">Part</p>'
                                 '<p data-st="h3">Section</p>' + SIX))
    assert _first_lines(pg)[1] == (44, 1), _first_lines(pg)
    _open(pg, tmp_path, _page_of(44, "<p></p>" * 12 + "<p>After</p>"), "Empties")
    # the empty lines that do not fit are the next page's first
    bh, lines = pg.evaluate(LINES)
    assert all(t < bh - 4 for _, t, _ in lines), [x for x in lines if x[1] > bh - 4]
    assert _first_lines(pg)[1][0] in (46, 47)
    after = [t for pn, t, i in lines if i == 56]
    assert pn_of(lines, 56) == 1 and after[0] > 100
    # typed at the foot, an Enter goes to the next page, where its words go
    _open(pg, tmp_path, _page_of(47), "Foot")
    _caret_at(pg, 46, 7)
    pg.keyboard.press("End")
    for _ in range(3):
        pg.keyboard.press("Enter")
        time.sleep(0.5)
    time.sleep(0.8)
    bh, lines = pg.evaluate(LINES)
    assert all(t < bh - 4 for _, t, _ in lines)
    was = [x for x in lines if x[2] == 49][0]
    pg.keyboard.type("x")
    time.sleep(0.8)
    now = [x for x in pg.evaluate(LINES)[1] if x[2] == 49][0]
    assert was[0] == now[0] and abs(was[1] - now[1]) < 4


def pn_of(lines, i):
    return [pn for pn, _, k in lines if k == i][0]


def test_the_standalone_page_and_another_section_end_alike(page, tmp_path):
    pg, ctx, _ = page
    rnd = random.Random(9)
    html = "".join(f"<p>P{i} {_words(rnd, rnd.choice([20, 28, 40, 55, 90]))}</p>"
                   for i in range(50))
    _open(pg, tmp_path, "", "Two", {
        "flow": {"k": "text", "text": ""},
        "flows": {"s1": {"k": "text", "text": "x", "html": html},
                  "s2": {"k": "text", "text": "x", "html": html}},
        "sections": {"s1": {"name": "One"}, "s2": {"name": "Two"}},
        "slides": [{"layout": "blank", "panes": [], "annots": [dict(BODY)],
                    "sec": s} for s in ("s1", "s2")]}, wait=3)
    _go(pg, _deck(pg, "p.slides.length") - 1)     # each section's pages made
    _go(pg, 0)
    time.sleep(1)
    assert _broken(pg) == []
    firsts = _first_lines(pg)
    n = len(firsts)
    assert n > 3 and _deck(pg, "p.slides.length") == 2 * n
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "two.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2.5)
    # the first paragraph with a line on each page, and which line it is
    got = p2.evaluate(r"""() => [...document.querySelectorAll('.print-page')].map(pp=>{
      const d=pp.querySelector('.lb-body'),R=d.getBoundingClientRect();
      const ps=[...d.querySelectorAll('.lb-tx>p')];
      for(let i=0;i<ps.length;i++){const r=document.createRange();
        r.selectNodeContents(ps[i]);let n=0,cur=null;
        for(const x of r.getClientRects()){const m=(x.top+x.bottom)/2;
          if(cur&&m<cur) continue;cur=x.bottom;n++;
          if(m>R.top&&m<R.bottom) return [i,n];}}
      return null;})""")
    p2.close()
    assert [tuple(g) for g in got] == firsts + firsts, (got, firsts)


def test_typing_in_a_long_logbook_does_not_stutter(page, tmp_path):
    pg, _, _ = page
    rnd = random.Random(7)
    html = ""
    for i in range(300):
        if i % 12 == 0:
            html += f'<p data-st="h2">Heading {i}</p>'
        n = rnd.choice([12, 30, 55, 80, 120, 160, 200])
        html += f"<p>P{i} {_words(rnd, n)}</p>"
    _open(pg, tmp_path, html, "Long300", wait=9)
    assert _deck(pg, "p.slides.length") > 40 and _broken(pg) == []
    # the settle after a pause, timed: it lays the pages out again
    pg.evaluate("""() => {const st=window.setTimeout;window.__s=[];
      window.setTimeout=function(f,ms){if(ms===140&&typeof f==='function'){
        const g=f;f=function(){const t=performance.now();g.apply(this,arguments);
          window.__s.push(performance.now()-t);};}
        return st.call(window,f,ms);};}""")
    _caret_at(pg, 20, 5)
    time.sleep(2)
    for k in "some words ":
        pg.keyboard.type(k)
        time.sleep(0.3)
    pg.keyboard.type("and a line or two more of the paragraph, " * 4, delay=0)
    time.sleep(1.5)
    took = sorted(pg.evaluate("window.__s"))
    assert len(took) > 6 and took[len(took) // 2] < 60, took
    assert _broken(pg) == []


def test_word_out_and_back(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, '<p data-kn="1">Kept with the next</p>'
          '<p data-kl="1">Lines kept together</p><p data-nw="1">No control</p>'
          '<p data-st="h1">A heading</p><p>Plain</p>')
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = Path(SHOTS or tmp_path) / "keep.docx"
    path.write_bytes(data)
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    assert doc.count("<w:keepNext/>") == 1 and doc.count("<w:keepLines/>") == 1
    assert doc.count('<w:widowControl w:val="0"/>') == 1
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(1.5)
    assert pg.evaluate(RULES) == [
        {"head": False, "kn": True, "kl": False, "nw": False, "pb": False},
        {"head": False, "kn": False, "kl": True, "nw": False, "pb": False},
        {"head": False, "kn": False, "kl": False, "nw": True, "pb": False},
        {"head": True, "kn": False, "kl": False, "nw": False, "pb": False},
        {"head": False, "kn": False, "kl": False, "nw": False, "pb": False}]
