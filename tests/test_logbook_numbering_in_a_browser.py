"""A logbook's numbered lists restart, continue and start at a number.

Word's three commands: Restart at 1, Continue Numbering, Set Numbering Value.
They sit at the foot of the Numbered gallery and act on the list the caret is
in. Each is one Ctrl+Z step, and the same numbers survive the Word file and
back.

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

# each paragraph's words and the number drawn beside it ('' for none)
NUMS = """() => {const out=[];let n=0;
  [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')].forEach(p=>{
    const c=getComputedStyle(p),set=/list-item (\\d+)/.exec(c.counterSet||'');
    if(c.display!=='list-item'){out.push([p.textContent,'']);return;}
    n=set?+set[1]:n+1;out.push([p.textContent,String(n)]);});
  return out;}"""


def _nums(pg):
    return [tuple(x) for x in pg.evaluate(NUMS)]


def _pick(pg, how):
    pg.evaluate("(t=>t&&t.click())(document.getElementById('rbn-tab-home'))")
    time.sleep(0.2)
    pg.evaluate("document.getElementById('fmt-numbers-caret').dispatchEvent("
                "new MouseEvent('mousedown',{bubbles:true,cancelable:true}))")
    pg.evaluate("document.getElementById('fmt-numbers-caret').click()")
    time.sleep(0.3)
    pg.evaluate(f"document.querySelector('.ls-num[data-num={how}]').click()")
    time.sleep(0.5)


def _list(pg):
    """1. one 2. two / words / 1. three 2. four, typed."""
    _new_logbook(pg)
    for s in ("1. one", "two"):
        pg.keyboard.type(s)
        pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")      # out of the list
    pg.keyboard.type("words")
    pg.keyboard.press("Enter")
    pg.keyboard.type("1. three")
    pg.keyboard.press("Enter")
    pg.keyboard.type("four")
    time.sleep(0.6)
    assert _nums(pg) == [("one", "1"), ("two", "2"), ("words", ""),
                         ("three", "1"), ("four", "2")], _nums(pg)


def test_continue_restart_and_start_at(page):
    pg, _, _ = page
    _list(pg)
    _caret_at(pg, 4, 2)
    _pick(pg, "continue")
    assert [n for _, n in _nums(pg)] == ["1", "2", "", "3", "4"]
    # typed on, the list goes on
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("five")
    time.sleep(0.3)
    assert _nums(pg)[-1] == ("five", "5")
    # a step of Ctrl+Z
    for _ in range(8):
        if [n for _, n in _nums(pg)][:5] == ["1", "2", "", "1", "2"]:
            break
        pg.keyboard.press("Control+z")
        time.sleep(0.3)
    assert [n for _, n in _nums(pg)][:5] == ["1", "2", "", "1", "2"]
    for _ in range(8):
        pg.keyboard.press("Control+y")
        time.sleep(0.2)
    assert [n for _, n in _nums(pg)] == ["1", "2", "", "3", "4", "5"]
    # restart from the paragraph the caret is in, down
    _caret_at(pg, 4, 0)
    _pick(pg, "restart")
    assert [n for _, n in _nums(pg)] == ["1", "2", "", "3", "1", "2"]
    # and start at a number, the caret back where it was
    _caret_at(pg, 1, 0)
    _pick(pg, "at")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("7")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert [n for _, n in _nums(pg)][:2] == ["1", "7"]
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    # kept with the document, and nothing for a caret in plain words
    pg.wait_for_function("(SemApp.deckPres().flow.html||'').includes('data-ln')",
                         timeout=8000)
    _caret_at(pg, 2, 1)
    was = _nums(pg)
    _pick(pg, "restart")
    assert _nums(pg) == was


def test_the_numbers_go_to_word_and_back(page, tmp_path):
    pg, _, _ = page
    _list(pg)
    _caret_at(pg, 4, 2)
    _pick(pg, "continue")
    time.sleep(0.8)
    want = [n for _, n in _nums(pg)]
    assert want == ["1", "2", "", "3", "4"]
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = tmp_path / "n.docx"
    path.write_bytes(data)
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    import re
    ids = re.findall(r'<w:numId w:val="(\d+)"/>', doc)
    assert len(ids) == 4 and len(set(ids)) == 1, ids
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(1.5)
    assert [n for _, n in _nums(pg)] == want, _nums(pg)


def test_every_kind_of_marker_goes_to_word_and_back(page):
    """A dash, a tick or A. B. C. is itself in Word, not a dot or 1. 2. 3."""
    pg, _, _ = page
    kinds = ["bullet", "circle", "square", "dash", "arrow", "check", "number",
             "paren", "alpha", "alpha-upper", "roman", "roman-upper"]
    _new_logbook(pg)
    pg.evaluate("""ks => {
      const h='<div data-jv-copy="1">'+ks.map(k=>'<p data-list="'+k+'">'+k
        +'</p><p data-list="'+k+'" data-lvl="1">sub</p>').join('')+'</div>';
      const t=document.querySelector('.lb-live .lb-tx');t.focus();
      const d=new DataTransfer();d.setData('text/html',h);
      d.setData('text/plain','x');
      t.dispatchEvent(new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true}));}""", kinds)
    time.sleep(1)
    drawn = """() => [...document.querySelectorAll('.lb-live .lb-tx p')]
      .map(p=>[p.dataset.list,p.dataset.k,p.textContent].join())"""
    want = pg.evaluate(drawn)
    assert len(want) == 24 and want[6].startswith("dash,"), want
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    pg.evaluate("""async (b64) => {
      const u=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
      SemApp.deckImportDocx(new File([u],'markers.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='markers'", timeout=20000)
    time.sleep(1.5)
    assert pg.evaluate(drawn) == want
