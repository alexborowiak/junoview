"""A logbook's charts are Word's own charts in its Word file.

Driven in a real browser on a logbook with every type of chart, in line in
the text and beside it:

* each is a chart part with its workbook (a histogram, a box plot and a
  waterfall the newer chart beside an ordinary one), where it is on the page
  and as big, with its alt text, and nothing is said to be left out;
* opened here again the charts are exactly what they were, and where they
  were; changed outside (or with nothing kept beside them), they are read as
  Word has them, every type of them;
* a file with the numbers taken out of a chart is read from its workbook.

With ``JUNOVIEW_DOCX_DIR`` set the Word file is left there, for Word.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import io
import json
import os
import re
import time
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_letters_in_a_browser import _import
from test_logbook_page_ends_in_a_browser import BODY, _open
from test_logbook_word_features_in_a_browser import _deck
from test_more_chart_types_in_a_browser import A3, KINDS, MON, REG, S3, _ch

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ALL = dict(KINDS)
ALL["bar"] = _ch("bar", REG, S3[:2], title="Bars", labels=1)
ALL["bar stacked"] = _ch("bar", REG, S3, stack=1)
ALL["bar and line"] = _ch("bar", REG, [S3[0], {
    "name": "Over", "ys": [3, 4, 5, 6], "ct": "line", "axis": "y2"}],
    y2lab="Right", y2max=12)
ALL["line"] = _ch("line", MON, [dict(A3[0], trend="linear"), A3[1]], ymin=0,
                  ylab="GW")
ALL["pie"] = _ch("pie", REG, S3[:1], labels=1)
for _s in ALL["pie"]["series"]:
    _s.pop("err", None)
NAMES = list(ALL)


def _book():
    """Each chart a page of its own: the odd ones in line, the rest beside
    the words."""
    html, annots = "", []
    for i, k in enumerate(NAMES):
        a = json.loads(json.dumps(ALL[k]))
        a.update(oid=f"c{i}", w=60, h=22, x=20, y=30, alt=f"Chart {k}")
        if i % 2:
            a.update(wrap="inline")
            html += (f"<p>Words for {k}</p><p data-obj=\"c{i}\" data-al=\"c\">"
                     "\u200b</p>")
        else:
            # a grid of them, over the first page's foot
            g = i // 2
            a.update(wrap="front", w=40, h=17, x=8 + 44 * (g % 2),
                     y=3 + 19 * (g // 2 % 5))
            html += f"<p>Words for {k}</p>"
        annots.append(a)
    return html, annots


def _made(pg, tmp_path):
    html, annots = _book()
    body = dict(BODY)
    _open(pg, tmp_path, html, name="Charts", extra={"slides": [
        {"layout": "blank", "panes": [], "annots": [body, *annots]}]}, wait=4)


CHARTS = """p.slides.reduce((o,s)=>o.concat((s.annots||[]).filter(a=>
  a.k==='chart')),[])"""


def _bare(a):
    """A chart less where it is and what it is called."""
    return {k: v for k, v in a.items() if k not in (
        "x", "y", "w", "h", "oid", "wrap", "wside", "lock")}


def test_every_chart_is_words_own_and_comes_back(page, tmp_path):
    pg, _, _ = page
    _made(pg, tmp_path)
    was = _deck(pg, CHARTS)
    assert len(was) == len(NAMES)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    time.sleep(0.5)
    assert "not in it" not in pg.evaluate("document.body.innerText")
    if os.environ.get("JUNOVIEW_DOCX_DIR"):
        (Path(os.environ["JUNOVIEW_DOCX_DIR"]) / "charts.docx").write_bytes(data)
    z = zipfile.ZipFile(io.BytesIO(data))
    names = set(z.namelist())
    n = len(NAMES)
    types = z.read("[Content_Types].xml").decode()
    rels = z.read("word/_rels/document.xml.rels").decode()
    for i in range(1, n + 1):
        assert f"word/charts/chart{i}.xml" in names
        assert f"word/embeddings/Junoview_Chart_Data{i}.xlsx" in names
        assert f'/word/charts/chart{i}.xml"' in types
        assert f'Id="rIdC{i}"' in rels
        book = zipfile.ZipFile(io.BytesIO(z.read(
            f"word/embeddings/Junoview_Chart_Data{i}.xlsx")))
        assert "xl/worksheets/sheet1.xml" in book.namelist()
    newer = [k for k in NAMES if ALL[k]["ct"] in ("box", "waterfall")
             or k == "histogram"]
    assert len([x for x in names if re.match(
        r"word/charts/chartEx\d+\.xml$", x)]) == len(newer)
    doc = z.read("word/document.xml").decode()
    # one drawing each, and an ordinary one beside each newer one
    assert doc.count("<c:chart ") == n and doc.count("<cx:chart ") == len(newer)
    assert doc.count("<wp:inline") == sum(
        1 + (k in newer) for i, k in enumerate(NAMES) if i % 2)
    assert 'descr="Chart waterfall"' in doc
    # every part has a declared type, or Word will not open the file
    ext = set(re.findall(r'Extension="(\w+)"', types))
    over = set(re.findall(r'PartName="/([^"]+)"', types))
    assert not [x for x in names if x not in over
                and x.rsplit(".", 1)[-1] not in ext]

    # ours, unchanged: exactly what they were, and where
    _import(pg, data)
    time.sleep(2.5)
    back = _deck(pg, CHARTS)
    assert [_bare(a) for a in sorted(back, key=lambda a: a["alt"])] == [
        _bare(a) for a in sorted(was, key=lambda a: a["alt"])]
    by = {a["alt"]: a for a in was}
    for a in back:
        o = by[a["alt"]]
        assert abs(a["w"] - o["w"]) < 0.1 and abs(a["h"] - o["h"]) < 0.1
        assert (a.get("wrap") == "inline") == (o.get("wrap") == "inline")
        if a.get("wrap") != "inline":
            assert abs(a["x"] - o["x"]) < 0.2, (a["alt"], a["x"], o["x"])


def test_they_are_read_as_word_has_them(page, tmp_path):
    """The same file with what was kept beside its charts taken out (as Word
    takes it out when it saves)."""
    pg, _, _ = page
    _made(pg, tmp_path)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    z = zipfile.ZipFile(dl.value.path())
    path = tmp_path / "word.docx"
    stripped = 0
    with zipfile.ZipFile(path, "w") as o:
        for x in z.namelist():
            b = z.read(x)
            if x == "junoview/charts.json":
                continue
            # the pie's numbers are in its workbook alone
            if x.startswith("word/charts/chart") and b"<c:pieChart>" in b:
                stripped += 1
                b = re.sub(rb"<c:(str|num)Cache>.*?</c:\1Cache>", b"", b)
            o.writestr(x, b)
    assert stripped == 1
    _import(pg, path.read_bytes())
    time.sleep(2.5)
    back = _deck(pg, CHARTS)
    assert len(back) == len(NAMES)

    def key(a):
        return (a["ct"], a.get("title", ""), [s["name"] for s in a["series"]],
                str(a.get("stack", "")))

    want = {}
    for k in NAMES:
        a = ALL[k]
        want.setdefault(json.dumps(key(a)), []).append((k, a))
    seen = []
    for b in back:
        k = json.dumps(key(b))
        if k not in want:
            seen.append(("?", key(b)))
            continue
        name, a = want[k].pop(0)
        if not want[k]:
            del want[k]
        ys = [[y for y in s["ys"]] for s in a["series"]]
        got = [s["ys"] for s in b["series"]]
        if a["ct"] in ("box", "hist"):
            ys = [[y for y in s if y is not None] for s in ys]
            got = [[y for y in s if y is not None] for s in got]
        assert got == ys, (name, got, ys)
        if a["ct"] not in ("hist", "box"):
            assert b["cats"] == [str(c) for c in a["cats"]], name
        for f in ("title", "xlab", "ylab", "y2lab", "ymin", "ymax", "y2max",
                  "ylog", "xlog", "labels", "rev"):
            if a["ct"] == "box" and f == "labels":
                continue       # a box's five numbers are not Word's labels
            assert (b.get(f) or None) == (a.get(f) or None), (name, f, b.get(f))
        for s, o in zip(b["series"], a["series"], strict=True):
            for f in ("axis", "trend", "ct", "err", "tot"):
                if f == "err" and a["ct"] not in ("bar", "line", "hbar"):
                    continue
                if f == "err" and a.get("stack") == "pct":
                    continue
                assert s.get(f) == o.get(f), (name, f, s, o)
    # two histograms in one chart are columns that touch, as in a .pptx
    assert {x[1][0] for x in seen} <= {"bar"} and len(seen) == 1, seen
    assert [v[0][0] for v in want.values()] == ["two histograms"], want


def test_a_chart_that_is_changed_in_word_is_read_as_word_left_it(page, tmp_path):
    pg, _, _ = page
    _open(pg, tmp_path, "<p>Words</p><p data-obj=\"c0\">\u200b</p>",
          name="One", extra={"slides": [{"layout": "blank", "panes": [],
                                         "annots": [dict(BODY), dict(
                                             ALL["bar"], oid="c0", w=60, h=22,
                                             x=20, y=30, wrap="inline")]}]})
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    z = zipfile.ZipFile(dl.value.path())
    path = tmp_path / "word.docx"
    with zipfile.ZipFile(path, "w") as o:
        for x in z.namelist():
            b = z.read(x)
            if x == "word/charts/chart1.xml":
                assert b"<c:v>12</c:v>" in b
                b = b.replace(b"<c:v>12</c:v>", b"<c:v>77</c:v>", 1)
            o.writestr(x, b)
    _import(pg, path.read_bytes())
    time.sleep(1)
    got = _deck(pg, CHARTS)
    assert got[0]["series"][0]["ys"] == [77, 30, 18, 25]
    assert got[0]["title"] == "Bars"
