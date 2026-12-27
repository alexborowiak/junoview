"""A PDF file written without the print window, and a talk saved as a video.

The doors are beside the exports they stand with (File's PDF / print and
Present > Narrate). The pure parts are run as they ship: the PDF writer's
bytes are walked the way a reader walks them (the table of where each
object starts, the pages, their sizes, the title), the length written into
a WebM is read back, and the times a video holds each slide for are summed.
The files themselves are made in a browser by the live check; this needs
only a JS engine.
"""

from __future__ import annotations

import base64
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

DECK = assets.deck_js()
HTML = assets.deck_html()


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_doors_are_beside_the_exports_they_stand_with():
    for door in ("mi-pdffile", "mi-video", "pr-video"):
        assert HTML.count(f'id="{door}"') == 1, door
    menu = HTML[HTML.index('id="mi-pdf"'):]
    # the PDF file is the row after PDF / print, and says it is a file
    assert menu.index('id="mi-pdffile"') < menu.index('id="mi-pptx"')
    assert ">PDF file (.pdf)</button>" in HTML
    # Save as video is a button with words and an icon, beside Narrate
    talk = HTML[HTML.index('id="pr-narrate"'):HTML.index('id="pr-loopwrap"')]
    assert 'id="pr-video"' in talk
    assert '<i data-ic="film"></i> Save as video</button>' in talk
    for part in ("60e-pdf-file", "65b-talk-video"):
        assert part in assets.DECK_PARTS, part
    assert "menuAction('#mi-pdffile',function(){pdfFileAsk();});" in DECK
    assert "menuAction('#mi-video',function(){tvAsk();});" in DECK
    assert "  pdfFileBoot();" in DECK and "  tvBoot();" in DECK
    # the print window's question offers the file too
    ask = lift_fn(DECK, "printAsk")
    assert "alt:direct?'PDF file':''" in ask
    assert "if(why==='alt'){setTimeout(pdfFileAsk,0);return;}" in ask
    # a notes page has no slides; copies off hides them as the other exports
    notes = DECK[DECK.index("KIND_OFF.notes=["):][:400]
    assert "'#mi-pdffile','#mi-video'" in notes
    css = assets.deck_css()
    for door in ("#mi-pdffile", "#mi-video", "#pr-video"):
        assert f".deck.live-nocopy {door}" in css, door
    for fn in ("pdfFileSave", "tvAsk"):
        assert "spStart()" in lift_fn(DECK, fn), fn


def _pdf(pages, title):
    fns = "\n".join(lift_fn(DECK, f) for f in
                    ("pdfNum", "pdfHex16", "pdfDate", "pdfAnnots",
                     "pdfBytes"))
    return base64.b64decode(_run(
        fns + "\nconst pages=" + json.dumps(pages)
        + ".map(p=>Object.assign(p,{jpg:new Uint8Array(p.jpg)}));\n"
        + "const u=pdfBytes(pages,{title:" + json.dumps(title)
        + ",date:new Date(Date.UTC(2026,0,2,3,4,5))});\n"
        + "const out=Buffer.from(u).toString('base64');"))


def test_the_pdf_is_a_file_a_reader_can_walk():
    jpg = list(b"\xff\xd8\xff\xe0not really a jpeg\xff\xd9")
    b = _pdf([{"w": 960, "h": 540, "iw": 2667, "ih": 1500, "jpg": jpg},
              {"w": 595.2756, "h": 841.8898, "iw": 1654, "ih": 2339,
               "jpg": jpg}], "Ocean heat, \u00e9t\u00e9 \U0001f30a")
    assert b.startswith(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    assert b.endswith(b"%%EOF\n")
    sx = int(re.search(rb"startxref\n(\d+)\n%%EOF\n$", b).group(1))
    m = re.match(rb"xref\n0 (\d+)\n0000000000 65535 f \n", b[sx:])
    n = int(m.group(1))
    assert n == 4 + 3 * 2
    rows = b[sx + m.end():sx + m.end() + 20 * (n - 1)]
    offs = {}
    for k in range(1, n):
        row = rows[20 * (k - 1):20 * k]
        assert re.fullmatch(rb"\d{10} 00000 n \n", row), row
        offs[k] = int(row[:10])
        # every row points at its own object
        assert b[offs[k]:].startswith(b"%d 0 obj\n" % k), k
    tail = b[sx + m.end() + 20 * (n - 1):]
    assert tail.startswith(b"trailer\n<< /Size 10 /Root 1 0 R /Info 3 0 R >>")

    def obj(k):
        return b[offs[k]:b.index(b"endobj", offs[k])]

    assert b"/Type /Catalog /Pages 2 0 R" in obj(1)
    assert b"/Kids [4 0 R 7 0 R] /Count 2" in obj(2)
    title = re.search(rb"/Title <FEFF([0-9A-F]*)>", obj(3)).group(1)
    assert bytes.fromhex(title.decode()).decode("utf-16-be") \
        == "Ocean heat, \u00e9t\u00e9 \U0001f30a"
    assert b"/CreationDate (D:20260102030405Z)" in obj(3)
    # each page its own size, in points, and its picture filling it
    assert b"/MediaBox [0 0 960 540]" in obj(4)
    assert b"/MediaBox [0 0 595.28 841.89]" in obj(7)
    for page, (w, h, iw, ih) in ((4, ("960", "540", 2667, 1500)),
                                 (7, ("595.28", "841.89", 1654, 2339))):
        assert b"/Im0 %d 0 R" % (page + 1) in obj(page)
        im = obj(page + 1)
        assert b"/Width %d /Height %d" % (iw, ih) in im
        assert b"/Filter /DCTDecode /Length %d" % len(jpg) in im
        s = im.index(b"stream\n") + 7
        assert im[s:s + len(jpg)] == bytes(jpg)
        assert im[s + len(jpg):].startswith(b"\nendstream")
        draw = f"q {w} 0 0 {h} 0 0 cm /Im0 Do Q".encode()
        assert b"/Length %d >>\nstream\n" % len(draw) + draw in obj(page + 2)


def test_a_link_is_an_area_of_its_page():
    page = {"w": 960, "h": 540, "iw": 2, "ih": 1, "jpg": [1, 2]}
    area = {"x": 96, "y": 54, "w": 192, "h": 108}
    b = _pdf([dict(page, links=[
        dict(area, uri="https://example.org/a(1)\\b"), dict(area, page=1)]),
        dict(page, w=595, h=842)], "t")
    first = b[b.index(b"\n4 0 obj"):b.index(b"\n5 0 obj")].decode()
    assert first.count("/Subtype /Link /Rect [96 378 288 486]") == 2
    assert r"/A << /S /URI /URI (https://example.org/a\(1\)\\b) >>" in first
    # to the head of the other page, at the size the reader has it
    assert "/Dest [7 0 R /XYZ 0 842 null]" in first
    # a page with no links has no list of them
    assert b.count(b"/Annots") == 1


def _ebml(eid: bytes, body: bytes, size: bytes | None = None) -> bytes:
    if size is None:
        size = bytes([0x80 | len(body)]) if len(body) < 127 else \
            b"\x40" + bytes([len(body)])
    return eid + size + body


def _webm(sized: bool = False, duration: bytes = b"") -> bytes:
    """A WebM as MediaRecorder starts one: a Segment of unknown size (or,
    `sized`, of its size in four bytes), Info with no Duration, Tracks and
    a Cluster of unknown size."""
    head = _ebml(b"\x1a\x45\xdf\xa3", _ebml(b"\x42\x82", b"webm"))
    info = _ebml(b"\x15\x49\xa9\x66",
                 _ebml(b"\x2a\xd7\xb1", b"\x0f\x42\x40")
                 + _ebml(b"\x4d\x80", b"Chrome") + duration)
    tracks = _ebml(b"\x16\x54\xae\x6b", b"\xae\x83\xd7\x81\x01")
    cluster = b"\x1f\x43\xb6\x75\x01\xff\xff\xff\xff\xff\xff\xff" \
        + b"\xe7\x81\x00" + b"\xa3\x84\x81\x00\x00\x80"
    body = info + tracks + cluster
    seg = (0x10000000 | len(body)).to_bytes(4, "big") if sized \
        else b"\x01\xff\xff\xff\xff\xff\xff\xff"
    return head + b"\x18\x53\x80\x67" + seg + body


def _length(u8: bytes, ms: float) -> bytes:
    fn = lift_fn(DECK, "tvWebmLength")
    return base64.b64decode(_run(
        fn + "\nconst u=new Uint8Array(Buffer.from("
        + json.dumps(base64.b64encode(u8).decode()) + ",'base64'));\n"
        + "const out=Buffer.from(tvWebmLength(u," + json.dumps(ms)
        + ")).toString('base64');"))


def _info(b: bytes):
    i = b.index(b"\x15\x49\xa9\x66")
    assert b[i + 4] == 0x01          # the size, written in eight bytes
    size = int.from_bytes(b[i + 5:i + 12], "big")
    return b[i + 12:i + 12 + size], b[i + 12 + size:]


def test_a_webm_is_told_its_length():
    raw = _webm()
    got = _length(raw, 7829)
    info, rest = _info(got)
    d = info.index(b"\x44\x89\x88")
    assert struct.unpack(">d", info[d + 3:d + 11])[0] == 7829.0
    # what was there is there, and what follows Info is untouched
    assert b"Chrome" in info and b"\x2a\xd7\xb1\x83\x0f\x42\x40" in info
    assert rest == raw[raw.index(b"\x16\x54\xae\x6b"):]
    # a Duration already there is set in place, not added twice
    had = _webm(duration=_ebml(b"\x44\x89", struct.pack(">d", 1.0)))
    again = _length(had, 2500)
    assert len(again) == len(had) and again.count(b"\x44\x89\x88") == 1
    d = again.index(b"\x44\x89\x88")
    assert struct.unpack(">d", again[d + 3:d + 11])[0] == 2500.0
    # a Segment that says its size grows by what was added
    grown = _length(_webm(sized=True), 1000)
    seg = grown.index(b"\x18\x53\x80\x67") + 4
    assert int.from_bytes(grown[seg:seg + 4], "big") & 0x0fffffff \
        == len(grown) - seg - 4
    # what is not a WebM comes back as it was
    junk = b"\x00\x00\x00\x18ftypmp42" + bytes(20)
    assert _length(junk, 1000) == junk


def test_each_slide_is_held_for_its_voice_its_time_or_the_seconds_asked():
    fn = lift_fn(DECK, "tvTimes")
    out = _run("function tvOwnSecs(s){return s.own||0;}\n" + fn + """
const a={},b={own:4},c={};
const plan=tvTimes([{i:0,s:a},{i:1,s:b},{i:1,s:b},{i:2,s:c}],
  {0:{duration:2.2}},5);
const out=plan.map(p=>[Math.round(p.at*100)/100,Math.round(p.dur*100)/100,
  !!p.voice]);""")
    # the voice's length; a slide of two pages shares its own four seconds;
    # a slide with neither gets the seconds asked
    assert out == [[0, 2.2, True], [2.2, 2, False], [4.2, 2, False],
                   [6.2, 5, False]]
