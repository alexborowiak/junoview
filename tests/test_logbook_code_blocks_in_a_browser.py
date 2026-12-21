"""A logbook's running text has code blocks.

Driven in a real Chromium: ``` and Enter starts one, Enter keeps the
indent and steps in after a colon, Tab and Shift+Tab indent, AutoCorrect
and automatic lists leave the words alone, three Enters leave the block,
pasted lines are its lines, every step is undone; a line the page's foot
would cut goes whole to the next page; the block goes to .docx as a style
of its own and comes back.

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
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>[p.textContent.replace(/\\u00a0/g,' '),p.getAttribute('data-st')||''])"""


def _paras(pg):
    return [tuple(p) for p in pg.evaluate(PARAS)]


def _style(pg, st):
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-home'))")
    pg.evaluate("document.getElementById('lb-stmore').click()")
    time.sleep(0.2)
    pg.evaluate(f"document.querySelector('.lb-stm[data-st=\"{st}\"]').click()")
    time.sleep(0.4)


def test_typed_indented_left_and_undone(page):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Method")
    pg.keyboard.press("Enter")
    pg.keyboard.type("```python")
    pg.keyboard.press("Enter")
    time.sleep(0.3)
    assert _paras(pg) == [("Method", ""), ("", "pre")]
    pg.keyboard.type("def f(x):")
    pg.keyboard.press("Enter")
    pg.keyboard.type('y = "a" -- x  # 1/2')     # nothing is corrected
    pg.keyboard.press("Enter")
    pg.keyboard.press("Tab")
    pg.keyboard.type("return y")
    pg.keyboard.press("Shift+Tab")
    pg.keyboard.press("Enter")
    pg.keyboard.type("- not a list")
    time.sleep(0.3)
    assert _paras(pg) == [
        ("Method", ""), ("def f(x):", "pre"),
        ('    y = "a" -- x  # 1/2', "pre"), ("    return y", "pre"),
        ("    - not a list", "pre")], _paras(pg)
    # two empty lines' Enter leaves the block
    for _ in range(3):
        pg.keyboard.press("Enter")
    time.sleep(0.3)
    got = _paras(pg)
    assert got[-1] == ("", "") and got[-2] == ("    - not a list", "pre"), got
    pg.keyboard.type("After it")
    time.sleep(0.3)
    assert _paras(pg)[-1] == ("After it", "")
    # one ground, its first and last lines' corners rounded, mono, no red
    look = pg.evaluate("""() => {const ps=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p[data-st=pre]')];
      return {font:getComputedStyle(ps[0]).fontFamily,
        top:parseFloat(getComputedStyle(ps[0]).borderTopLeftRadius)>0,
        mid:parseFloat(getComputedStyle(ps[1]).borderTopLeftRadius),
        end:parseFloat(getComputedStyle(ps[ps.length-1]).borderBottomLeftRadius)>0,
        spell:ps.every(p=>p.getAttribute('spellcheck')==='false'),
        gap:ps[1].getBoundingClientRect().top-ps[0].getBoundingClientRect().bottom,
        bg:getComputedStyle(ps[0]).backgroundColor};}""")
    assert "Consolas" in look["font"] and look["top"] and look["end"]
    assert look["mid"] == 0 and look["spell"] and abs(look["gap"]) < 0.6
    assert look["bg"] != "rgba(0, 0, 0, 0)"
    # stored, and drawn the same on a reload's reading of it
    pg.wait_for_function("(SemApp.deckPres().flow.html||'').includes("
                         "'After it')", timeout=8000)
    html = pg.evaluate("SemApp.deckPres().flow.html")
    assert html.count('data-st="pre"') == 4 and "spellcheck" not in html, html
    # every step goes back
    for _ in range(40):
        pg.keyboard.press("Control+z")
        time.sleep(0.05)
    assert "pre" not in [p[1] for p in _paras(pg)], _paras(pg)


def test_the_style_goes_on_and_off_and_a_paste_is_its_lines(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("x = 1")
    pg.keyboard.press("Enter")
    pg.keyboard.type("words")
    time.sleep(0.3)
    _caret_at(pg, 0, 2)
    _style(pg, "pre")
    assert _paras(pg) == [("x = 1", "pre"), ("words", "")]
    assert pg.evaluate("document.querySelector('.lb-st[data-st=pre]')"
                       ".getAttribute('aria-pressed')") == "true"
    _caret_at(pg, 0, 5)
    # three lines, indents and a blank line, pasted as they are
    pg.evaluate("""() => {const t=document.querySelector('.lb-body.lb-live .lb-tx');
      const d=new DataTransfer();
      d.setData('text/plain','\\nfor i in x:\\n    print(i)\\n\\ny = 2\\n');
      d.setData('text/html','<p><b>for i in x:</b></p>');
      t.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,
        cancelable:true}));}""")
    time.sleep(0.4)
    assert _paras(pg) == [("x = 1for i in x:", "pre"), ("    print(i)", "pre"),
                          ("", "pre"), ("y = 2", "pre"), ("words", "")], _paras(pg)
    assert "<b>" not in pg.evaluate("SemApp.deckPres().flow.html")
    # Backspace at the start of the block's first line: an ordinary line
    _caret_at(pg, 0, 0)
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert _paras(pg)[0] == ("x = 1for i in x:", "")
    # and the style pressed on code lines makes them ordinary
    _caret_at(pg, 1, 0)
    _style(pg, "pre")
    assert _paras(pg)[1] == ("    print(i)", "")


def test_a_line_at_the_pages_foot_goes_whole_to_the_next(page, tmp_path):
    pg, _, _ = page
    line = ("value = compute(first_argument, second_argument, third)  "
            "# a long line of code that wraps ") * 2
    html = "".join(f'<p data-st="pre">{i} {line}</p>' for i in range(60))
    f = tmp_path / "Long.junoview"
    f.write_text(json.dumps({"junoview": 1, "presentations": [
        {"name": "Long", "kind": "logbook", "page": "a4p",
         "flow": {"k": "text", "text": "x", "html": html},
         "slides": [{"layout": "blank", "panes": [], "annots": [
             {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 82.9,
              "text": ""}]}]}]}), encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    pg.wait_for_function("SemApp.deckPres()&&SemApp.deckPres().name==='Long'"
                         "&&!!document.querySelector('.lb-body.lb-live .lb-tx p')",
                         timeout=20000)
    time.sleep(3)
    cut = pg.evaluate("""() => {const pages=SemApp.deckPres().slides.length;
      const t=document.querySelector('.lb-body.lb-live .lb-tx');
      const b=t.closest('.lb-body'),c=b._lb,top=t.getBoundingClientRect().top;
      let bad=0;[...t.querySelectorAll('p')].forEach(p=>{
        const r=p.getBoundingClientRect();
        const a=(r.top-top)/c.k,z=(r.bottom-top)/c.k;
        const pa=Math.floor(a/c.pitch),inA=a-pa*c.pitch;
        if(inA<c.bh&&z-pa*c.pitch>c.bh+1.5) bad++;});
      return [pages,bad];}""")
    assert cut[0] > 1 and cut[1] == 0, cut


def test_word_out_and_back(page, tmp_path):
    pg, _, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Method")
    pg.keyboard.press("Enter")
    pg.keyboard.type("```")
    pg.keyboard.press("Enter")
    pg.keyboard.type("for i in x:")
    pg.keyboard.press("Enter")
    pg.keyboard.type("print(i)")
    for _ in range(3):
        pg.keyboard.press("Enter")
    pg.keyboard.type("After it")
    time.sleep(0.6)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "code.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    z = zipfile.ZipFile(path)
    doc = z.read("word/document.xml").decode()
    sty = z.read("word/styles.xml").decode()
    assert doc.count('<w:pStyle w:val="CodeBlock"/>') == 2
    assert "    print(i)" in doc and 'xml:space="preserve"' in doc
    assert 'w:styleId="CodeBlock"' in sty and "<w:noProof/>" in sty
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(path.read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(1)
    html = pg.evaluate("SemApp.deckPres().flow.html")
    assert html.count('data-st="pre"') == 2, html
    assert "    print(i)" in html.replace("&nbsp;", " "), html
