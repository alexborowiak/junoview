# ruff: noqa: F811
"""A text box on a logbook's page goes to Word as it looks, in a browser.

Its words with their own bold, colours, links and list markers, its ground
and edge (or the soft ones the page gives a box with none of its own), and
in the ink of a printed page though the app is dark.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_exports_have_the_words_being_typed_in_a_browser import (  # noqa: F401
    _sent,
    pg,
)

BOXES = [
    {"text": "Plain", "html": 'Plain <b>bold</b> <span style="color:#c0392b">'
     'red</span> <a href="https://example.org/a">link</a>'},
    {"text": "One\nTwo", "list": "bullet"},
    {"text": "Bare", "bg": 0},
    {"text": "Own", "bgc": "#fff3bf", "bdc": "#e67700", "bw": 2},
    {"text": "- one **two**\n- three", "md": 1},
]


@pytest.fixture
def boxes(pg):
    """What Word is given of each box: its shape, and its paragraphs' runs
    as (properties, words)."""
    pg.evaluate("n=>SemApp.deckChoose(n)", "lb")
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(700)
    assert not pg.evaluate("document.querySelector('.slide').classList"
                           ".contains('page-light')"), "the app is dark"
    pg.evaluate("""bs=>{const s=SemApp.deckPres().slides[0];
      s.annots=s.annots.filter(a=>a.flow);
      bs.forEach((b,i)=>s.annots.push(Object.assign({k:'text',oid:'b'+i,x:10,
        y:10+12*i,w:40,size:1.6},b)));}""", BOXES)
    pg.evaluate("document.getElementById('mi-docx').click()")
    z = _sent(pg, 1)
    x = z.read("word/document.xml").decode()
    out = []
    for shape in re.findall(r"<wps:wsp>.*?</wps:wsp>", x, re.S):
        paras = [[(re.sub(r"</?w:rPr>", "", r[0]), re.sub("<[^>]*>", "", r[1]))
                  for r in re.findall(
                      r"<w:r>(<w:rPr>.*?</w:rPr>)?(.*?)</w:r>", p, re.S)]
                 for p in re.findall(r"<w:p>.*?</w:p>", shape, re.S)]
        out.append((shape, paras))
    assert len(out) == len(BOXES)
    return out


def _words(paras):
    return ["".join(w for _, w in p) for p in paras]


def test_a_text_box_leaves_for_word_as_it_looks(boxes):
    plain, listed, bare, own, md = boxes
    # each word with its own look
    runs = {w.strip(): r for r, w in plain[1][0]}
    assert "<w:b/>" in runs["bold"] and "<w:b/>" not in runs["Plain"]
    assert 'w:val="C0392B"' in runs["red"]
    assert "Hyperlink" in runs["link"]
    # a list is Word's own, and Markdown goes as it is drawn
    assert _words(listed[1]) == ["One", "Two"]
    assert _words(md[1]) == ["one two", "three"]
    assert listed[0].count("<w:numPr>") == md[0].count("<w:numPr>") == 2
    assert "<w:b/>" in dict((w, r) for r, w in md[1][0])["two"]
    # the ink of a printed page, never the dark page's white
    for _, paras in (listed, bare, own):
        assert "<w:color" not in "".join(r for p in paras for r, _ in p)
    # the ground and edge: the soft ones, none, its own
    fill = r"<a:solidFill><a:srgbClr val=\"%s\">"
    look = [s.split("<wps:txbx>")[0] for s, _ in boxes]
    assert re.search(fill % "FFFFFF", look[0].split("<a:ln")[0])
    assert re.search(r"<a:ln w=.*<a:alpha ", look[0])
    assert look[2].count("<a:noFill/>") == 2
    assert re.search(fill % "FFF3BF", look[3].split("<a:ln")[0])
    assert re.search(fill % "E67700", look[3].split("<a:ln")[1])
    # a box with no height of its own takes its words'
    assert all("<a:spAutoFit/>" in s and 'txBox="1"' in s for s, _ in boxes)
