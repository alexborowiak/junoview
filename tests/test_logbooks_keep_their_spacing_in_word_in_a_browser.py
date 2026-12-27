# ruff: noqa: F811
"""A logbook sent to Word keeps its spacing, sizes, captions and rows, in a
browser.

The room on the page is measured, and the room in the file worked out as Word
works it out: the larger of one paragraph's space after and the next one's
space before; a row's height and the room round its words over it; a turned
picture's corners past its frame.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import math
import re
import zipfile
from xml.etree import ElementTree as ET

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_equation_numbers_in_a_browser import open_file  # noqa: F401
from test_word_files_keep_their_spacing_in_a_browser import (  # noqa: F401
    ROOMS,
    ROWS,
    pytestmark,
)
from word_file import png

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
PNG = "data:image/png;base64," + base64.b64encode(png(64, 32)).decode()
LONG = ("Each station was compared with its neighbours before the mean was taken, "
        "so that one faulty sensor could not carry the result. ")
PT = 841.89 / 100       # points in a hundredth of the page's height


def _log(html, annots=(), more=None, **flow):
    text = {"k": "text", "flow": 1, "x": 10, "y": 8, "w": 80, "h": 84, "lh": 1.3,
            "paft": 0.55, "size": 1.31}
    text.update(flow)
    return {"kind": "logbook", "page": "a4p", "slides": [
        {"layout": "blank", "sid": "p1", "annots": [
            {k: v for k, v in text.items() if v is not None}, *annots]}],
        "flow": {"k": "text", "html": html, "text": re.sub("<[^>]*>", " ", html)},
        **(more or {})}


class Sent:
    """The Word file of the open logbook, and Word's reading of its styles."""

    def __init__(self, pg):
        pg.evaluate("document.getElementById('mi-docx').click()")
        for _ in range(60):
            if pg.evaluate("window.__exp.length"):
                break
            pg.wait_for_timeout(300)
        self.zip = zipfile.ZipFile(io.BytesIO(base64.b64decode(
            pg.evaluate("window.__exp.pop()")["b64"])))
        self.body = self.part("document").find(f"{W}body")
        styles = self.part("styles")
        self.styles = {s.get(f"{W}styleId"): s for s in styles.iter(f"{W}style")}
        self.plain = styles.find(f"{W}docDefaults")

    def part(self, name):
        return ET.fromstring(self.zip.read(f"word/{name}.xml"))

    def said(self, sid, path, attr):
        """What a style, those it is made from and the file say, in turn."""
        while sid in self.styles:
            e = self.styles[sid].find(path)
            if e is not None and e.get(W + attr) is not None:
                return float(e.get(W + attr))
            on = self.styles[sid].find(f"{W}basedOn")
            sid = on.get(f"{W}val") if on is not None else None
        e = self.plain.find(f"{W}{'p' if 'pPr' in path else 'r'}PrDefault/{path}")
        return float(e.get(W + attr, 0)) if e is not None else 0.0

    def style(self, p):
        e = p.find(f"{W}pPr/{W}pStyle")
        return e.get(f"{W}val") if e is not None else "Normal"

    def space(self, p, side):
        """A paragraph's space before or after, in points."""
        e = p.find(f"{W}pPr/{W}spacing")
        if e is not None and e.get(W + side) is not None:
            return float(e.get(W + side)) / 20
        return self.said(self.style(p), f"{W}pPr/{W}spacing", side) / 20

    def rooms(self):
        """The room between each block and the next, as Word leaves it."""
        out, was = [], None
        for b in self.body:
            if b.tag == f"{W}sectPr":
                continue
            rows = b.findall(f"{W}tr") if b.tag == f"{W}tbl" else [b]
            for k, row in enumerate(rows):
                p = row if row.tag == f"{W}p" else None
                if was is not None:
                    same = p is not None and was[1] is not None \
                        and self.style(p) == self.style(was[1])
                    close = same and self.styles[self.style(p)].find(
                        f"{W}pPr/{W}contextualSpacing") is not None
                    out.append(0 if k or close else max(
                        was[0], self.space(p, "before") if p is not None else 0))
                was = (self.space(p, "after") if p is not None else 0, p)
        return out


def _para(words, **says):
    return "<p{}>{}</p>".format("".join(
        f' data-{k}="{v}"' for k, v in says.items()), words)


def _row(*cells, **says):
    return _para("".join(f'<span data-td="1">{c}</span>' for c in cells),
                 cw=",".join([str(round(100 / len(cells), 2))] * len(cells)), **says)


def test_the_room_between_two_paragraphs(open_file):
    html = "".join([
        _para("Ice in the north", st="title"), _para("A season", st="subtitle"),
        _para("Results", st="h1"), _para(LONG), _para("Short."),
        _para("One", list="bullet"), _para("Two", list="bullet"),
        _para("Inner", list="bullet", lvl=1), _para("After the list."),
        _para("First", list="number"), _para("Second", list="number"),
        _para("Sites", st="h2"), _para("With its own", sb=14, sa=2),
        _para("Next to it", sb=3), _para("import numpy", st="pre"),
        _para("x = 1", st="pre"), _para("Said again.", st="quote"),
        _para("Deeper", st="h3"), _para("Nothing after", sa=0), _para("Last."),
        _row("Site", "Depth", tbl="t1"), _row("North", "4", tbl="t1"),
        _para("After it."), _para("", obj="pic"), _para("Under the picture."),
        _para("Another", st="h2"), _para("The end.")])
    pg = open_file(_log(html, [{"k": "image", "src": PNG, "x": 44, "y": 60, "w": 12,
                                "h": 4.24, "wrap": "inline", "oid": "pic"}],
                        size=1.1))
    page, word = pg.evaluate(ROOMS), Sent(pg).rooms()
    names = re.findall(r"<p([^>]*)>", html)
    assert len(word) == len(page) == len(names) - 1
    wrong = [(a, b, round(w, 1), g) for a, b, w, g in zip(
        names, names[1:], word, page, strict=False) if abs(w - g) > 0.8
        # (a code block's grey has a rim that Word draws outside the room)
        and ("pre" in a) == ("pre" in b)]
    assert not wrong, wrong


def test_no_room_between_paragraphs_is_none_in_word(open_file):
    """`After` set to nothing is not kept in the file at all"""
    pg = open_file(_log(_para("One") + _para("Two") + _para("Three"), paft=None))
    sent = Sent(pg)
    assert sent.rooms() == [0, 0]
    assert all(abs(v) < 0.3 for v in pg.evaluate(ROOMS))
    # and it is the file's ordinary paragraph that says so, not each of these
    assert sent.body.find(f"{W}p/{W}pPr/{W}spacing") is None


def test_words_of_another_size_are_sized_by_their_style(open_file):
    big = '<span style="font-size:1.5em">big</span>'
    pg = open_file(_log("".join(_para(f"Some {big}", **({"st": s} if s else {}))
                                for s in ("title", "h1", "h2", "h3", "", "pre"))))
    sent = Sent(pg)
    for p in sent.body.findall(f"{W}p"):
        z = sent.said(sent.style(p), f"{W}rPr/{W}sz", "val")
        got = [float(e.get(f"{W}val")) for e in p.iter(f"{W}sz")]
        assert len(got) == 1 and abs(got[0] / z - 1.5) < 0.05, sent.style(p)


def test_a_caption_under_its_picture_and_one_that_floats(open_file):
    look = {"k": "text", "size": 1.2, "i": 1, "color": "@quiet", "bg": 0,
            "style": "caption", "lh": 1.35}
    pic = {"k": "image", "src": PNG, "w": 26, "h": 9.2}
    pg = open_file(_log(
        _para(LONG) + _para("", obj="in", al="c") + _para(LONG * 6), [
            {**pic, "x": 37, "y": 14, "wrap": "inline", "oid": "in", "cap": "c1"},
            {**look, "x": 37, "y": 24.2, "w": 26, "oid": "k1", "capOf": "c1",
             "text": "Figure {fig}. In its line."},
            {**pic, "x": 62, "y": 34, "wrap": "square", "oid": "out", "cap": "c2"},
            {**look, "x": 62, "y": 44.2, "w": 26, "oid": "k2", "capOf": "c2",
             "text": "Figure {fig}. Beside the words."}]))
    line = pg.evaluate("""() => {const k=document.querySelector('.lb-live .lb-tx')
      .closest('.slide').getBoundingClientRect().width/595.276,
      p=document.querySelector('.lb-live .lb-tx p[data-obj]'),n=p.nextElementSibling;
      return (n.getBoundingClientRect().top-p.getBoundingClientRect().top)/k;}""")
    sent = Sent(pg)
    ps = sent.body.findall(f"{W}p")
    under = [i for i, p in enumerate(ps) if sent.style(p) == "Caption"]
    # one is a paragraph under its picture, and takes the line it has here
    assert len(under) == 1 and ps[under[0] - 1].find(f".//{WP}inline") is not None
    cap = ps[under[0]]
    assert "".join(cap.itertext()) == "Figure 1. In its line."
    tall = float(ps[under[0] - 1].find(f".//{WP}extent").get("cy")) / 12700
    room = tall + sent.space(cap, "before") + 1.35 * 1.2 * PT + sent.space(cap, "after")
    assert abs(room - line) < 1.2, (room, line)
    # the other is in a text box of its own, and in the same style
    box = [p for p in sent.body.iter(f"{W}txbxContent")][0].find(f"{W}p")
    assert sent.style(box) == "Caption"
    assert "".join(box.itertext()) == "Figure 2. Beside the words."
    assert all(p.find(f".//{W}i") is not None for p in (cap, box))


def test_a_tables_rows_width_and_place(open_file):
    names = [("", "Grid"), ("plain", "Plain"), ("rows", "Rows"), ("lines", "Lines"),
             ("plain tight", "Tight")]
    html = "".join(_para(f"Before {n}.") + "".join(
        _row(a, b, tbl=f"t{i}", **{k: v for k, v in (("ts", ts), ("rh", h)) if v})
        for a, b, h in (("Site", "Depth", ""), ("one", "2", "a40"),
                        ("three", "4", "x30"), ("five", "6", "")))
        for i, (ts, n) in enumerate(names)) + _para("After.")
    pg = open_file(_log(html))
    rows = pg.evaluate(ROWS)
    assert [round(r[2]) for r in rows if r[1]] == [40, 30] * 5
    sent = Sent(pg)
    tables = sent.body.findall(f"{W}tbl")
    assert len(tables) == 5
    paper, edge = (next(sent.body.iter(W + t)) for t in ("pgSz", "pgMar"))
    wide = float(paper.get(f"{W}w")) - sum(float(edge.get(W + e))
                                           for e in ("left", "right"))
    for t, (_, name) in zip(tables, names, strict=True):
        pr = t.find(f"{W}tblPr")
        sid = pr.find(f"{W}tblStyle").get(f"{W}val")

        def mar(side, pr=pr, sid=sid):
            for e in (pr, sent.styles[sid].find(f"{W}tblPr"),
                      sent.styles["TableNormal"].find(f"{W}tblPr")
                      if "TableNormal" in sent.styles else None):
                m = e.find(f"{W}tblCellMar/{W}{side}") if e is not None else None
                if m is not None:
                    return float(m.get(f"{W}w"))
            return 0
        rule = sent.styles[sid].find(f"{W}tblPr/{W}tblBorders/{W}insideH")
        line = float(rule.get(f"{W}sz", 0)) / 8 * 20 if rule is not None else 0
        tall = [h for h in t.iter(f"{W}trHeight")]
        assert [h.get(f"{W}hRule") for h in tall] == ["atLeast", "exact"]
        low, just = (float(h.get(f"{W}val")) for h in tall)
        # Word's own sum: the room over and under the words and the line, or
        # under them alone where the height is exact
        assert abs(low + mar("top") + mar("bottom") + line - 800) < 12, name
        assert abs(just + mar("bottom") - 600) < 12, name
        # as wide as the text, the words of its first cells not outside it
        assert abs(float(pr.find(f"{W}tblW").get(f"{W}w")) - wide) < 6, name
        assert pr.find(f"{W}tblW").get(f"{W}type") == "dxa"
        assert abs(float(pr.find(f"{W}tblInd").get(f"{W}w")) - mar("left")) < 2, name


def test_words_keep_clear_of_a_turned_picture(open_file):
    pg = open_file(_log(_para(LONG * 9), [
        {"k": "image", "src": PNG, "x": 60, "y": 20, "w": 24, "h": 8.5, "rot": 30,
         "wrap": "square", "oid": "p"}]))
    sent = Sent(pg)
    a = sent.body.find(f".//{WP}anchor")
    w, h = (float(a.find(f"{WP}extent").get(k)) / 12700 for k in ("cx", "cy"))
    assert abs(w - 0.24 * 595.276) < 0.2 and abs(h - 0.085 * 841.89) < 0.2
    t = math.radians(30)
    past = ((w * math.cos(t) + h * math.sin(t) - w) / 2,
            (h * math.cos(t) + w * math.sin(t) - h) / 2)
    e = a.find(f"{WP}effectExtent")
    got = [float(e.get(k)) / 12700 for k in "ltrb"]
    assert all(abs(g - p) < 0.6 for g, p in zip(got, past * 2, strict=True)), got


def test_a_header_stands_where_it_does_here(open_file):
    pg = open_file(_log(_para(LONG), more={
        "head": {"text": "Field notes", "align": "center", "size": 1.15},
        "foot": {"text": "{n}", "align": "right"}}))
    top, foot, high = pg.evaluate("""() => {const s=document.querySelector(
      '.lb-live .lb-tx').closest('.slide'),b=s.getBoundingClientRect(),
      k=b.width/595.276,at=c=>s.querySelector(c).getBoundingClientRect();
      return [(at('.slide-head').top-b.top)/k,(b.bottom-at('.slide-foot').bottom)/k,
        b.height/k];}""")
    sent = Sent(pg)
    mar = [e for e in sent.body.iter(f"{W}pgMar")][-1]
    # (a line's box is a little taller than its letters)
    assert 20 < top < high / 10 and abs(float(mar.get(f"{W}header")) / 20 - top) < 3
    assert abs(float(mar.get(f"{W}footer")) / 20 - foot) < 3


def test_tight_rows_is_a_tick_and_a_step(open_file):
    """Table style > Tight rows: no room over and under a table's words. A
    word is highlighted, and the press is on the tick's words"""
    pg = open_file(_log(_para("Before.") + "".join(
        _row(a, b, tbl="t") for a, b in (("Site", "Depth"), ("one", "2"))) + _para("")))

    def rows():
        return [(r[0], r[2]) for r in pg.evaluate(ROWS)]
    was = rows()
    x, y = pg.evaluate("""() => {const b=document.querySelector(
      '.lb-live .lb-tx [data-tbl] [data-td]').getBoundingClientRect();
      return [b.left+12,b.top+b.height/2]}""")
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('rbn-tab-lbtable').click()")
    pg.wait_for_timeout(300)
    pg.click("#lb-tbl-style")
    pg.wait_for_timeout(400)
    tick = """() => {const l=[...document.querySelectorAll('.tbl-opt')].find(
      l=>l.textContent.trim()==='Tight rows'),b=l.getBoundingClientRect();
      return [b.left+b.width/2,b.top+b.height/2,l.querySelector('input').checked]}"""
    x, y, on = pg.evaluate(tick)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(400)
    tight = rows()
    assert not on and all(ts.split() == ["tight"] for ts, _ in tight)
    assert all(4 < a[1] - b[1] < 5.5 for a, b in zip(was, tight, strict=True))
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert rows() == was
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert rows() == tight
    # none in Word's cells either
    mar = Sent(pg).body.find(f"{W}tbl/{W}tblPr/{W}tblCellMar")
    assert [mar.find(W + e).get(f"{W}w") for e in ("top", "bottom")] == ["0", "0"]
