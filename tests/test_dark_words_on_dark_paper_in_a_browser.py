"""Dark words in a logbook can be read on a dark theme's page, in a browser.

A logbook with no page colour is drawn in the app's own paper. Words given a
dark colour are drawn in a lighter shade there, on the page and in its
thumbnail; the file, a copy and a Word file have the colour chosen, and light
paper shows it.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_page_ends_in_a_browser import _open

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

NAVY, RUST = "rgb(15, 71, 97)", "rgb(192, 111, 47)"
HTML = (f'<p><span style="color:{NAVY}">navy</span> '
        f'<span style="color:{RUST}">rust</span> '
        '<span data-hl="1" style="background-color:#ffff00">'
        f'<span style="color:{NAVY}">marked</span></span> plain</p>')
SHOWN = """where => Object.fromEntries([...document.querySelectorAll(
  where+' .lb-tx [style*="color: rgb"]')].filter(e=>!e.children.length)
  .map(e=>[e.textContent,getComputedStyle(e).color]))"""
LUM = """c => {const v=c.match(/\\d+/g).slice(0,3).map(x=>{x/=255;
  return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4);});
  return .2126*v[0]+.7152*v[1]+.0722*v[2];}"""


def _light(pg, on):
    pg.evaluate("""on=>{const b=document.body;
      [...b.classList].filter(c=>c.startsWith('th-'))
        .forEach(c=>b.classList.remove(c));
      b.classList.add(on?'light':'th-ink');
      b.classList.remove(on?'th-ink':'light');}""", on)
    pg.wait_for_timeout(600)


def test_dark_words_are_lighter_on_a_dark_page_and_only_there(page, tmp_path):
    pg, _, errors = page
    _open(pg, tmp_path, HTML)
    _light(pg, False)
    pg.wait_for_selector(".film-row .lb-tx span")
    paper = pg.evaluate("getComputedStyle(document.querySelector("
                        "'#deck-stage .slide')).backgroundColor")
    for where in (".lb-live", ".film-row"):
        got = pg.evaluate(SHOWN, where)
        assert got["navy"] != NAVY and got["rust"] == RUST
        assert got["marked"] == NAVY            # dark on its own yellow
        a, b = pg.evaluate(LUM, got["navy"]), pg.evaluate(LUM, paper)
        assert (a + .05) / (b + .05) >= 4.4
    # words coloured just now, at once
    pg.evaluate("""()=>{const t=document.querySelector('.lb-live .lb-tx>p')
        .lastChild,r=document.createRange();
      t.parentNode.closest('.lb-tx').focus();r.selectNodeContents(t);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      document.execCommand('styleWithCSS',false,true);
      document.execCommand('foreColor',false,'#101a60');}""")
    pg.wait_for_function("""()=>{const c=[...document.querySelectorAll(
      '.lb-live .lb-tx span')].filter(e=>e.textContent===' plain')
      .map(e=>getComputedStyle(e).color);
      return c.length&&c[0]!=='rgb(16, 26, 96)';}""", timeout=9000)
    # the file has what was chosen, and so has light paper
    html = pg.evaluate("SemApp.deckPres().flow.html").replace(" ", "")
    assert "#0f4761" in html or NAVY.replace(" ", "") in html
    assert "#101a60" in html or "rgb(16,26,96)" in html
    _light(pg, True)
    now = pg.evaluate(SHOWN, ".lb-live")
    assert now["navy"] == NAVY and now[" plain"] == "rgb(16, 26, 96)"
    _light(pg, False)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    doc = zipfile.ZipFile(dl.value.path()).read("word/document.xml").decode()
    assert '<w:color w:val="0F4761"/>' in doc.replace("0f4761", "0F4761")
    assert not errors, errors
