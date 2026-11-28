"""Words pasted from a PDF: the lines of a page joined back into its
paragraphs, and everything that is not a page left as it was. The joiner
is a function over plain text, called here; the paste itself is driven in
a real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from junoview import assets
from test_logbook_word_features_in_a_browser import _deck, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the one letter a PDF makes of "fi", and a soft hyphen
GLUED_FI, SOFT_HYPHEN = chr(0xFB01), chr(0xAD)

PAGE = "\n".join([
    "The ocean takes up most of the extra heat trapped by green-",
    "house gases, and how it moves that heat around decides where",
    "the warming shows. This is well-known, and the well-",
    "known result holds for the sea-surface temperature " + GLUED_FI
    + "eld.",
    "Short last line.",
    "A second paragraph begins here and runs on over the line as the",
    "first one did, to the end of its own last line, which is short.",
    "",
    "After a blank line there is a third paragraph of the page, with",
    "more lines than one, as a paragraph copied out of a paper has."])

JOINED = [
    "The ocean takes up most of the extra heat trapped by greenhouse gases, "
    "and how it moves that heat around decides where the warming shows. This "
    "is well-known, and the well-known result holds for the sea-surface "
    "temperature field. Short last line.",
    "A second paragraph begins here and runs on over the line as the first "
    "one did, to the end of its own last line, which is short.",
    "After a blank line there is a third paragraph of the page, with more "
    "lines than one, as a paragraph copied out of a paper has."]


def _join(text: str):
    from helpers_js import js_engine
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # the part only declares, and the joiner calls nothing outside it
    script = (assets.load("js/deck/22b-paste-pdf.js")
              + "\nconsole.log('@'+JSON.stringify(pdfJoin("
              + json.dumps(text) + ")));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_the_lines_of_a_page_are_its_paragraphs_again():
    got = _join(PAGE)
    # a word split at a line's end is whole again; one the page writes with
    # its hyphen keeps it; the glued "fi" is two letters
    assert got == {"paras": JOINED, "lines": 9}
    # Windows' line ends, and a soft hyphen at a line's end
    assert _join(PAGE.replace("\n", "\r\n").replace("green-", "green" + SOFT_HYPHEN)
                 )["paras"] == JOINED


def test_what_is_not_a_page_is_left_as_it_was():
    for name, text in {
        "a list": "Milk\nEggs\nBread\nButter",
        "an address": "Dr A. Person\nSchool of Earth and Environment\n"
                      "University of Somewhere\nLS2 9JT",
        "two lines": "A first line of words that is quite long, as long as a "
                     "line of a page.\nA second line.",
        "code": "for(var i=0;i<lines.length;i++){\n"
                "  var a=lines[i].trim(),b=lines[i+1].trim();\n"
                "  if(!a||!b) continue;\n  pairs++;\n}",
        "a sentence a line": "The first sentence is on a line of its own, and "
                             "it ends here.\nThe second sentence is on the "
                             "next line, and it ends there.\nThe third "
                             "sentence is on a third line, and that is it.",
    }.items():
        assert _join(text) is None, name


def test_a_bullet_begins_a_paragraph():
    got = _join("- The first point is a long one and runs on over the line as "
                "far as it\n  can, then on to the next line.\n- The second "
                "point is a long one too, and it runs on over the line\n  "
                "just as far as the first one did.")
    assert got["paras"] == [
        "- The first point is a long one and runs on over the line as far as "
        "it can, then on to the next line.",
        "- The second point is a long one too, and it runs on over the line "
        "just as far as the first one did."]


def test_the_part_is_one_of_the_editors():
    parts = assets.DECK_PARTS
    assert parts[parts.index("22-autocorrect") + 1] == "22b-paste-pdf"
    assert "if(pj) pdfJoinTell(el,pj,raw);" in assets.deck_js()


PASTE = """([plain]) => {const dt=new DataTransfer();
  dt.setData('text/plain',plain);
  document.querySelector('.lb-body.lb-live .lb-tx').dispatchEvent(
    new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,
      cancelable:true}));}"""

PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx > p')]
  .map(p=>p.textContent)"""

TOAST = """() => {const t=document.getElementById('deck-toast');
  return t&&!t.hidden?[t.firstChild.textContent.trim(),
    (t.querySelector('.toast-act')||{}).textContent||'']:null;}"""


@browser
def test_a_paste_from_a_pdf_goes_in_as_paragraphs_with_a_way_back(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Before.", delay=0)
    pg.keyboard.press("Enter")
    pg.evaluate(PASTE, [PAGE])
    time.sleep(0.8)
    assert pg.evaluate(PARAS) == ["Before."] + JOINED
    assert pg.evaluate(TOAST) == [
        "Pasted as 3 paragraphs: the 9 lines of the page were joined",
        "Keep the 9 lines"]
    # the button pastes the lines as they came, the caret still in the words
    box = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-toast .toast-act').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(box[0], box[1])
    time.sleep(0.8)
    lines = [ln for ln in PAGE.replace(GLUED_FI, "fi").split("\n")]
    got = pg.evaluate(PARAS)
    assert got[0] == "Before." and got[1] == PAGE.split("\n")[0]
    assert len(got) == 1 + len(lines)
    assert pg.evaluate("""() => document.activeElement===document.querySelector(
      '.lb-body.lb-live .lb-tx')""")
    # one Ctrl+Z takes the pasted lines out again
    pg.keyboard.press("Control+z")
    time.sleep(0.6)
    assert pg.evaluate(PARAS)[0] == "Before."
    assert len(pg.evaluate(PARAS)) <= 2
    # a list pasted is a list's lines, and nothing is said
    pg.evaluate(PASTE, ["Milk\nEggs\nBread\nButter"])
    time.sleep(0.8)
    assert pg.evaluate(PARAS)[-4:] == ["Milk", "Eggs", "Bread", "Butter"]
    time.sleep(1.2)
    assert "Milk\nEggs" in _deck(pg, "p.flow.text")
