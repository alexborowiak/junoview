# ruff: noqa: F811
"""A logbook saved as a Word file and opened again keeps every look: its
points' own markers, its words' effects, its objects' borders, corners and
glows, and its words in shapes.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import re
import struct
import zipfile
import zlib

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_equation_numbers_in_a_browser import open_file  # noqa: F401
from test_logbook_numbering_in_a_browser import _nums
from test_logbooks_keep_their_spacing_in_word_in_a_browser import _log

RED, BLUE = "#d62828", "#1d4ed8"


def _png(w: int, h: int) -> str:
    """A picture, as a slide holds one."""
    def part(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    rows = b"".join(b"\0" + bytes((40, 120, 160)) * w for _ in range(h))
    raw = (b"\x89PNG\r\n\x1a\n"
           + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def _fx(words: str, **k: object) -> str:
    said = json.dumps(k, separators=(",", ":")).replace('"', "&quot;")
    return f'<span data-tfx="{said}">{words}</span>'


def _p(h: str, **a: object) -> str:
    return "<p" + "".join(f' data-{k}="{v}"' for k, v in a.items()) + f">{h}</p>"


def _there_and_back(open_file, html, boxes):
    """A logbook of these paragraphs and objects, sent to Word and opened
    again: the page, the Word file, and its paragraphs ({name: value}, with
    their words as `h`) and its objects as they were and as they came back."""
    pg = open_file(_log(html, [dict({"oid": f"b{i}", "wrap": "front"}, **b)
                               for i, b in enumerate(boxes)]))
    say = """()=>{const P=SemApp.deckPres(),t=document.createElement('template');
      t.innerHTML=(P.flow||{}).html||'';
      return [[...t.content.querySelectorAll('p')].map(e=>{const o={h:e.innerHTML};
        for(const a of e.attributes) o[a.name.slice(5)]=a.value;return o;}),
        P.slides.flatMap(s=>(s.annots||[]).filter(a=>!a.flow))];}"""
    was = pg.evaluate(say)
    pg.evaluate("document.getElementById('mi-docx').click()")
    pg.wait_for_function("window.__exp.length>0", timeout=20000)
    b64 = pg.evaluate("window.__exp[0].b64")
    pg.evaluate("""b=>SemApp.deckImportDocx(new File(
      [Uint8Array.from(atob(b),c=>c.charCodeAt(0))],'back.docx'))""", b64)
    pg.wait_for_function("SemApp.deckPres().name==='back'", timeout=20000)
    pg.wait_for_timeout(1200)
    now = pg.evaluate(say)
    assert len(now[1]) == len(boxes)
    return pg, zipfile.ZipFile(io.BytesIO(base64.b64decode(b64))), was, now


def test_a_points_own_look(open_file):
    lines = [
        _p("plain", list="bullet"),
        _p("a star", list="bullet", lm="\u2605"),
        _p("a red star, big", list="bullet", lm="\u2605", lc=RED, ls="1.5"),
        _p("a blue ring, further in", list="bullet", lvl="1", lc=BLUE),
        _p("wide apart", list="bullet", li="2", lg="1"),
        _p("close", list="bullet", li="0.6", lg="0.1"),
        _p("big green words", list="bullet", wz="1.5", wc="#0f766e"),
        _p("words in between"),
        _p("first", list="number", lf="Step #:", li="3.4", lg="0.4"),
        _p("second", list="number", lf="Step #:", li="3.4", lg="0.4"),
        _p("third, in another look", list="number", lf="(#)", lc=RED),
        _p("fourth, plain", list="number")]
    pg, z, was, now = _there_and_back(open_file, "".join(lines), [])
    for a, b in zip(was[0], now[0], strict=True):
        for k in ("list", "lvl", "lm", "lf", "lc", "wc", "h"):
            assert a.get(k) == b.get(k), (k, a, b)
        for k in ("ls", "li", "lg", "wz"):       # (Word has half points)
            assert abs(float(a.get(k, 0)) - float(b.get(k, 0))) < 0.05, (k, a, b)
    # one run of numbers, though its look changes half-way
    marks = pg.evaluate("""()=>[...document.querySelectorAll(
      '.annot-layer .lb-tx p[data-list=number]')].map(p=>
      getComputedStyle(p).listStyleType.replace(/"/g,'').trim())""")
    assert marks[:3] == ["Step 1:", "Step 2:", "(3)"], marks
    assert [n for w, n in _nums(pg) if w.startswith("fourth")] == ["4"]
    x = z.read("word/numbering.xml").decode()
    assert 'w:val="\u2605"' in x and "Step %1:" in x


def test_words_effects(open_file):
    grad = {"a": 0, "s": [[0, RED], [100, BLUE]]}
    words = [_fx("a gradient", tgr=grad), _fx("wavy", tul={"k": "wavy", "c": RED}),
             _fx("double", tul={"k": "double"}), _fx("small", tcs="small"),
             _fx("big", tcs="all")]
    html = _p(", ".join(words)) + _p("<u>plain</u>")
    _, _, was, now = _there_and_back(open_file, html, [])

    def said(p):
        return [(json.loads(a.replace("&quot;", '"')), re.sub("<[^>]+>", "", w))
                for a, w in re.findall(r'<span data-tfx="([^"]+)">(.*?)</span>',
                                       p["h"])]
    assert said(was[0][0]) == said(now[0][0]) and len(said(now[0][0])) == 5
    assert now[0][1]["h"] == "<u>plain</u>"


OBJECTS = [
    {"k": "image", "x": 12, "y": 20, "w": 18, "h": 8, "bdc": RED, "bw": 4,
     "bds": "dash"},
    {"k": "image", "x": 36, "y": 20, "w": 18, "h": 8, "rad": 24},
    {"k": "image", "x": 60, "y": 20, "w": 18, "h": 8,
     "glow": {"b": 16, "a": 0.7, "c": BLUE}},
    {"k": "image", "x": 12, "y": 32, "w": 18, "h": 8, "soft": 14},
    {"k": "image", "x": 36, "y": 32, "w": 18, "h": 8,
     "refl": {"s": 0.5, "a": 0.6, "d": 3}},
    {"k": "text", "x": 12, "y": 48, "w": 22, "size": 1.6, "text": "Round",
     "rad": 10, "bgc": "#dbeafe", "bdc": BLUE, "bw": 2},
    {"k": "text", "x": 38, "y": 48, "w": 22, "size": 1.6, "text": "Gradient",
     "grad": {"type": "linear", "ang": 0, "a": "#fde68a", "b": "#f59e0b",
              "stops": [{"o": 0, "c": "#fde68a"}, {"o": 1, "c": "#f59e0b"}]}},
    {"k": "text", "x": 64, "y": 48, "w": 22, "size": 1.6, "text": "Glowing",
     "glow": {"b": 12, "a": 0.8, "c": "#f59e0b"}},
    {"k": "text", "x": 12, "y": 58, "w": 22, "size": 1.6, "text": "Dotted",
     "bdc": RED, "bw": 3, "bds": "dot", "bg": 0}]


def test_an_objects_looks(open_file):
    # (a picture of its frame's own shape, which is then all of the frame)
    objs = [dict(o, src=_png(35, 22)) if o["k"] == "image" else o
            for o in OBJECTS]
    _, _, _, now = _there_and_back(open_file, _p("Words"), objs)
    for a, b in zip(objs, now[1], strict=True):
        for k in ("rad", "bdc", "bw", "bds", "soft", "text"):
            if k in a and not isinstance(a[k], str):
                assert abs(a[k] - b.get(k, 0)) <= 0.3, (a, b)
            elif k in a:
                assert a[k] == b.get(k), (a, b)
        for k in ("glow", "refl"):
            assert set(a.get(k, {})) <= set(b.get(k, {})), (a, b)
            for q, v in a.get(k, {}).items():
                assert v == b[k][q] if isinstance(v, str) \
                    else abs(v - b[k][q]) <= 0.3, (a, b)
        if "grad" in a:
            assert [s["c"] for s in b["grad"]["stops"]] == [
                s["c"] for s in a["grad"]["stops"]]
        # and it is where it was
        for k in "xyw":
            assert abs(a[k] - b[k]) < 0.3, (k, a, b)


BENT = [("Kelp forests", {"arc": 40}), ("Seagrass beds", {"arc": -60}),
        ("Waves at sea", {"warp": {"k": "flag", "v": 20}}),
        ("Rising seas", {"warp": {"k": "rise", "v": 30}}),
        ("Bulging out", {"warp": {"k": "bulge", "v": 40}}),
        ("Fanned out", {"warp": {"k": "fan", "v": 40}}),
        ("Growing words", {"warp": {"v": 0, "gr": 120}})]


def test_words_in_a_shape(open_file):
    boxes = [dict({"k": "text", "x": 12 + 26 * (i % 3), "y": 20 + 14 * (i // 3),
                   "w": 20, "size": 2.4, "bg": 0, "text": t}, **look)
             for i, (t, look) in enumerate(BENT)]
    boxes.append({"k": "text", "x": 12, "y": 66, "w": 22, "size": 2.4,
                  "text": "On a ground", "bgc": "#dbeafe", "rad": 10,
                  "warp": {"k": "flag", "v": 20}})
    boxes.append({"k": "text", "x": 40, "y": 66, "w": 22, "size": 2.4, "bg": 0,
                  "text": "Turned words", "rot": 20,
                  "warp": {"k": "flag", "v": 20}})
    _, z, _, now = _there_and_back(open_file, _p("Words"), boxes)
    for a, b in zip(boxes, now[1], strict=True):
        assert b["text"] == a["text"]
        assert b.get("arc", 0) == a.get("arc", 0), b
        want = {k: v for k, v in a.get("warp", {}).items() if v}
        got = {k: v for k, v in b.get("warp", {}).items() if v}
        assert got == want, b
        for k in "xyw":
            assert abs(a[k] - b[k]) < 0.3, (k, a, b)
        assert abs(a.get("rot", 0) - b.get("rot", 0)) < 0.1
        assert abs(a["size"] - b["size"]) < 0.05
    # a box with nothing drawn behind it is its words' own frame: what Word
    # stretches to the box is stretched to the words
    x = z.read("word/document.xml").decode()
    sizes = [(int(w), int(h)) for w, h in re.findall(
        r'<wp:extent cx="(\d+)" cy="(\d+)"/>(?:(?!<wp:extent).)*?prstTxWarp', x,
        re.S)]
    assert len(sizes) == len(boxes)
    waves, ground = sizes[2], sizes[7]
    assert waves[1] < ground[1]
