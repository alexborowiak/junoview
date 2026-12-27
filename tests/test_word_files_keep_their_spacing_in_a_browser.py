# ruff: noqa: F811
"""A Word file's spacing, sizes, captions and rows as Word has them, in a
browser.

Word leaves the larger of one paragraph's space after and the next one's
space before; a logbook's page adds its own up. So what a file says is worked
out into the room Word shows. A run's size in a heading is so many times the
heading's; a caption wears the document's typeface and belongs to the picture
it stands under; a table's rows are as tight, and as tall, as Word's.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

from test_word_files_open_as_they_look_in_a_browser import (  # noqa: F401
    LONG,
    _open,
    page,
    site,
)
from word_file import STYLES, _num, _style, p, picture, run, shape, table

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _space(before=None, after=None, more=""):
    return ("<w:spacing"
            + (f' w:before="{before * 20}"' if before is not None else "")
            + (f' w:after="{after * 20}"' if after is not None else "")
            + more + "/>")


# (before, after) in points of a paragraph of each style; Normal's are the
# file's own, 8 points after
SPACES = {"": (0, 8), "Over": (12, 3), "None": (0, 0), "Wide": (6, 20)}
MINE = STYLES.replace("</w:styles>", "".join([
    _style("Over", "Over", _space(12, 3)),
    _style("None", "None", _space(0, 0)),
    _style("Wide", "Wide", _space(6, 20)),
    _style("Loose", "Loose list", _num(1)),
]) + "</w:styles>")

# the room between each paragraph and the next, in points: a line's middle is
# the middle of its letters
ROOMS = """() => {const tx=document.querySelector('.lb-live .lb-tx'),
  k=tx.closest('.slide').getBoundingClientRect().width/595.276;
  function ends(p){
    const b=p.getBoundingClientRect();
    if(p.matches('[data-obj],[data-tbl]')) return [b.top,b.bottom];
    const r=document.createRange();r.selectNodeContents(p);
    const q=[...r.getClientRects()].filter(x=>x.width>1),z=q[q.length-1],
      h=parseFloat(getComputedStyle(p).lineHeight)*b.height/p.offsetHeight/2;
    return [(q[0].top+q[0].bottom)/2-h,(z.top+z.bottom)/2+h];}
  const ps=[...tx.querySelectorAll('.an-p')].map(ends);
  return ps.slice(1).map((e,i)=>Math.round((e[0]-ps[i][1])/k*10)/10);}"""


def test_between_two_paragraphs_is_the_larger_of_their_spaces(page):
    pg, _, errors = page
    order = ["", "", "Over", "Over", "", "None", "None", "Over", "Wide", "",
             "Wide", "Over", "None", "Wide", "None", ""]
    _open(pg, "".join(p(f"Paragraph {i}", s) for i, s in enumerate(order)),
          styles=MINE)
    word = [max(SPACES[a][1], SPACES[b][0])
            for a, b in zip(order, order[1:], strict=False)]
    got = pg.evaluate(ROOMS)
    assert [(i, a, b, w, g) for i, (a, b, w, g) in enumerate(
        zip(order, order[1:], word, got, strict=False)) if abs(w - g) > 0.6] == []
    # an ordinary paragraph after an ordinary one says nothing about it
    assert pg.evaluate("""() => {const q=[...document.querySelectorAll(
      '.lb-live .lb-tx .an-p')];return [q[1].dataset.sb,q[0].dataset.sa,
      SemApp.deckPres().slides[0].annots[0].paft].map(v=>v==null?null:+v)}"""
                       ) == [None, None, round(8 / 12, 3)]
    assert not errors, errors


def test_lists_and_what_a_paragraph_says_itself(page):
    pg, _, errors = page
    web = _space(more=' w:beforeAutospacing="1" w:afterAutospacing="1"')
    paras = [("Before", "", "", 0, 8), ("One", "ListBullet", "", 0, 8),
             ("Two", "ListBullet", "", 0, 8), ("Three", "ListBullet", "", 0, 8),
             ("Loose one", "Loose", "", 0, 8), ("Loose two", "Loose", "", 0, 8),
             ("After", "", "", 0, 8), ("Its own", "", _space(30, 0), 30, 0),
             ("Plain", "", "", 0, 8), ("From the web", "", web, 14, 14),
             ("Plain again", "", "", 0, 8)]
    _open(pg, "".join(p(t, s, x) for t, s, x, _, _ in paras), styles=MINE)
    got = pg.evaluate(ROOMS)
    wrong = []
    for i, (a, b) in enumerate(zip(paras, paras[1:], strict=False)):
        # (no space between two of one list that asks for none)
        word = (0 if a[1] == b[1] == "ListBullet" else max(a[4], b[3]))
        # (the two points more at a list's ends are the logbook's own look)
        if abs(got[i] - word) > (2.6 if a[1] or b[1] else 0.6):
            wrong.append((a[0], b[0], word, got[i]))
    assert not wrong, (wrong, got)
    assert not errors, errors


def test_a_caption_in_the_documents_own_type(page):
    pg, _, errors = page
    _open(pg, p(LONG) + p(picture("wide", 200, 100)) + p("Figure 1. Ice.", "Caption")
          + p(LONG), styles=MINE)
    im, cap = [a for a in pg.evaluate("SemApp.deckPres().slides[0].annots")
               if not a.get("flow")]
    assert im["cap"] == cap["capOf"] and cap["text"] == "Figure {fig}. Ice."
    # 9 pt of Times New Roman, italic, in the style's colour
    assert abs(cap["size"] - 9 / 841.9 * 100) < 0.01
    assert cap["i"] == 1 and cap["color"] == "#0e2841"
    assert pg.evaluate("""() => {const c=[...document.querySelectorAll(
      '.lb-live~*, .annot-layer .an-text')].find(e=>/Ice/.test(e.textContent));
      return getComputedStyle(c.querySelector('.an-tx')||c).fontFamily}"""
                       ).lower().count("times")
    assert not errors, errors


def test_a_floating_pictures_caption_is_its_caption(page):
    """Word gives the caption of a picture that floats a text box of its own"""
    pg, _, errors = page
    square = '<wp:wrapSquare wrapText="bothSides"/>'

    def box(words, at):
        return shape(at, p(words, "Caption"), sp="<a:noFill/><a:ln><a:noFill/></a:ln>",
                     style="", box=True, body="<wps:bodyPr><a:spAutoFit/></wps:bodyPr>",
                     w=160, h=24, wrap=square)
    _open(pg, p(picture("wide", 160, 80, at=(300, 20, "paragraph"), wrap=square)
                + box("Figure 1: Sea ice.", (300, 104, "paragraph"))
                + box("Figure 7 on its own.", (80, 400, "paragraph")) + run(LONG * 4))
          + p(LONG), styles=MINE)
    im, cap, loose = [a for a in pg.evaluate("SemApp.deckPres().slides[0].annots")
                      if not a.get("flow")]
    assert im["cap"] == cap["capOf"] and im["wrap"] == "square"
    assert cap["text"] == "Figure {fig}. Sea ice." and cap["style"] == "caption"
    # where it stood, and the words go round the two of them as one
    assert abs(cap["x"] - im["x"]) < 0.2 and abs(cap["w"] - im["w"]) < 0.2
    assert 0 < cap["y"] - im["y"] - im["h"] < 1.5 and not cap.get("wrap")
    # one with no picture by it is words, as they were
    assert "capOf" not in loose and "Figure 7 on its own." in loose["text"]
    assert not errors, errors


def test_sizes_inside_a_heading_are_the_headings(page):
    pg, _, errors = page
    # the heading is 14 pt: words that say so are as big as it is
    _open(pg, p(run("As it is ", '<w:sz w:val="28"/>')
                + run("bigger", '<w:sz w:val="42"/>'), "Heading2")
          + p(run("Table 1. A caption.", '<w:sz w:val="18"/>'), "Caption")
          + table([[p("a"), p("b")]]) + p(LONG), styles=MINE)
    sizes = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx .an-p')].map(q=>{const s=q.querySelector(
      'span[style*=font-size]'),k=n=>parseFloat(getComputedStyle(n).fontSize);
      return [q.dataset.st||'',s?s.textContent:'',s?k(s)/k(q):0,
        k(s||q)/k(q.parentNode)]})""")
    head, cap = sizes[:2]
    assert head[:2] == ["h2", "bigger"] and abs(head[2] - 1.5) < 0.01
    # a table's caption that says 9 pt, beside the file's 12
    assert cap[0] == "tcap" and abs(cap[3] - 9 / 12) < 0.01
    assert not errors, errors


GRID = ('<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name '
        'w:val="Normal Table"/><w:tblPr><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
        '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right '
        'w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style><w:style '
        'w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/>'
        '<w:basedOn w:val="TableNormal"/><w:pPr><w:spacing w:after="0"/></w:pPr>'
        '<w:tblPr><w:tblBorders>' + "".join(
            f'<w:{e} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
            for e in ("top", "left", "bottom", "right", "insideH", "insideV"))
        + "</w:tblBorders></w:tblPr></w:style>")
ROWS = """() => {const k=document.querySelector('.lb-live .lb-tx').closest(
  '.slide').getBoundingClientRect().width/595.276;
  return [...document.querySelectorAll('.lb-live .lb-tx .an-p[data-tbl]')].map(
    q=>[q.dataset.ts||'',q.dataset.rh||'',
      Math.round(q.getBoundingClientRect().height/k*10)/10])}"""


def _rows(cells, heights, more=""):
    x = table(cells).replace("<w:tblPr>", '<w:tblPr><w:tblStyle w:val="TableGrid"/>'
                             ).replace("</w:tblPr>", more + "</w:tblPr>")
    for h in heights:
        x = x.replace("<w:tr><w:tc>", "<w:tr>" + (
            f'<w:trPr><w:trHeight w:val="{h[1] * 20}" w:hRule="{h[0]}"/></w:trPr>'
            if h else "<w:trPr/>") + "<w:tc>", 1)
    return x


def test_rows_are_as_tight_and_as_tall_as_words(page):
    pg, _, errors = page
    styles = MINE.replace("</w:styles>", GRID + "</w:styles>")
    cells = [[p("one"), p("two")]] * 4
    tall = [None, ("atLeast", 40), ("exact", 30), None]
    _open(pg, p(LONG) + _rows(cells, tall) + p(LONG), styles=styles)
    rows = pg.evaluate(ROWS)
    assert all("tight" in r[0].split() for r in rows)
    # a line of 12 pt Times New Roman and no more, then what the rows say
    assert rows[0][2] == rows[3][2] and 13 < rows[0][2] < 15
    assert [round(r[2]) for r in rows[1:3]] == [40, 30]
    # with room round its words a table is not, and Word counts that room
    # over the height a row says: all of it, or what is under them
    mar = ('<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="120" '
           'w:type="dxa"/></w:tblCellMar>')
    _open(pg, p(LONG) + _rows(cells, tall, mar) + p(LONG), styles=styles)
    rows = pg.evaluate(ROWS)
    assert not any("tight" in r[0].split() for r in rows)
    assert abs(rows[1][2] - 50) < 1 and abs(rows[2][2] - 36) < 1
    assert not errors, errors


def test_the_last_of_the_rows_beside_a_tall_picture_has_the_rest(page):
    """A picture in a cell joined down three rows: the first two are as tall
    as their words, and the last as tall as the picture still needs"""
    pg, _, errors = page
    down = '<w:vMerge/>'
    _open(pg, p(LONG) + table([
        [(p(picture("wide", 90, 180)), '<w:vMerge w:val="restart"/>'), p("Site")],
        [(p(), down), p("Date")], [(p(), down), p("Depth")]]) + p(LONG))
    rows = [r[2] for r in pg.evaluate(ROWS)]
    assert rows[0] < 26 and rows[1] < 26 and 180 <= sum(rows) < 205, rows
    im = [a for a in pg.evaluate("SemApp.deckPres().slides[0].annots")
          if a["k"] == "image"][0]
    foot, under = pg.evaluate("""() => {const s=document.querySelector(
      '.lb-live .lb-tx').closest('.slide').getBoundingClientRect(),
      q=[...document.querySelectorAll('.lb-live .lb-tx .an-p[data-tbl]')].pop();
      return [(q.getBoundingClientRect().bottom-s.top)/s.height*100,0]}""")
    assert im["y"] + im["h"] <= foot + 0.1
    assert not errors, errors
