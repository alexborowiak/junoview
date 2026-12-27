"""A picture's way up, its crop and its shape, to a .pptx and from one.

A phone keeps a photo on its side, with a note of the turn that makes it
upright. A browser follows the note; PowerPoint draws the picture as it is
kept and turns its frame. So a photo whose frame has the note's turn comes in
upright in a frame that is not turned, and any other loses its note, which
leaves it as PowerPoint shows it. A crop is a window onto the picture, and a
mask on a turned or mirrored picture leaves for PowerPoint's box round what is
seen of it.
"""

from __future__ import annotations

import base64
import io
import json
import math
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets
from junoview.notebook.pptx_read import _photo_note, _pic_size, read_pptx
from test_pptx_import import _to_pres
from word_file import photo, png

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

W_MM, H_MM = 254.0, 142.875                     # 16:9
TURNS = {3: 180, 6: 90, 8: 270}


def _uri(data: bytes, kind: str = "jpeg") -> str:
    return f"data:image/{kind};base64,{base64.b64encode(data).decode()}"


def _out(*items) -> bytes:
    data, _ = build_pptx({"title": "t", "widthMm": W_MM, "heightMm": H_MM,
                          "bg": "#ffffff", "slides": [{"items": [
                              {"t": "image", "x": 20, "y": 30, **it}
                              for it in items]}]})
    return data


def _in(data: bytes) -> list[dict]:
    pr = _to_pres(read_pptx(data, "p.pptx")["spec"])["pr"]
    return pr["slides"][0]["annots"]


def _mm(a: dict) -> tuple[float, float, float, float]:
    """A box's middle, width and height, in millimetres."""
    w, h = a["w"] * W_MM / 100, a["h"] * H_MM / 100
    return (a["x"] * W_MM / 100 + w / 2, a["y"] * H_MM / 100 + h / 2, w, h)


def _bytes(a: dict) -> bytes:
    return base64.b64decode(a["src"].split(",", 1)[1])


@pytest.mark.parametrize("way", [3, 6, 8])
def test_a_photo_powerpoint_turned_upright_is_upright_here(way):
    # 60 by 30 mm as it is kept, in a frame with the turn of its note
    box = {"w": 60 / W_MM * 100, "h": 30 / H_MM * 100}
    a, = _in(_out({"src": _uri(photo(way)), "rot": TURNS[way], **box}))
    assert not a.get("rot") and _bytes(a) == photo(way)
    was, now = _mm({"x": 20, "y": 30, **box}), _mm(a)
    want = (60, 30) if way == 3 else (30, 60)
    assert now[:2] == pytest.approx(was[:2], abs=0.02)
    assert now[2:] == pytest.approx(want, abs=0.02)


def test_a_photo_powerpoint_shows_on_its_side_is_on_its_side_here():
    box = {"w": 60 / W_MM * 100, "h": 30 / H_MM * 100}
    flat, other, plain = _in(_out(
        {"src": _uri(photo(6)), **box}, {"src": _uri(photo(6)), "rot": 30, **box},
        {"src": _uri(photo()), "rot": 90, **box}))
    for a, turn in ((flat, None), (other, 30)):
        assert a.get("rot") == turn
        # the same photo, but for the note
        assert _photo_note(_bytes(a))[2] == 1
        assert len(_bytes(a)) == len(photo(6)) and _bytes(a) != photo(6)
        assert (a["w"], a["h"]) == pytest.approx((box["w"], box["h"]), abs=1e-3)
    # one with no note is turned like any other picture
    assert plain["rot"] == 90 and _bytes(plain) == photo()


def test_a_crop_turns_with_the_photo():
    box = {"w": 45 / W_MM * 100, "h": 30 / H_MM * 100}
    win = {"x": 25, "y": 0, "w": 75, "h": 100}      # its left quarter cut
    got = {way: _in(_out({"src": _uri(photo(way)), "rot": TURNS[way],
                          "win": win, **box}))[0]["win"] for way in (3, 6, 8)}
    assert got == {3: {"x": 0, "y": 0, "w": 75, "h": 100},
                   6: {"x": 0, "y": 25, "w": 100, "h": 75},
                   8: {"x": 0, "y": 0, "w": 100, "h": 75}}


def test_a_picture_drawn_in_another_shape_is_stretched_to_it():
    own = {"w": 40 / W_MM * 100, "h": 20 / H_MM * 100}
    a, b, c = _in(_out({"src": _uri(png(), "png"), **own},
                       {"src": _uri(png(), "png"), "w": own["w"], "h": own["w"]},
                       {"src": _uri(png(), "png"), "w": own["w"], "h": own["w"],
                        "win": {"x": 0, "y": 0, "w": 50, "h": 100}}))
    assert "stretch" not in a and b["stretch"] == 1
    assert "stretch" not in c and c["win"]["w"] == 50


@pytest.mark.parametrize("item", [
    {}, {"rot": 30}, {"flipH": 1}, {"flipH": 1, "rot": 30},
    {"flipV": 1, "rot": 200}, {"flipH": 1, "flipV": 1, "rot": -45}])
def test_a_masked_crop_lands_where_the_slide_shows_it(item):
    it = {"src": _uri(png(), "png"), "w": 24, "h": 30,
          "crop": {"l": 30, "t": 10, "r": 0, "b": 20}, **item}
    xml = zipfile.ZipFile(io.BytesIO(_out(it))).read(
        "ppt/slides/slide1.xml").decode()
    x, y, w, h = (int(v) for v in re.search(
        r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>',
        xml.split("<p:pic>")[1]).groups())
    mm = 36000
    cx, cy, fw, fh = _mm({"x": 20, "y": 30, **it})
    # the middle of what the mask leaves: mirrored in the box, turned with it
    dx, dy = fw * 0.15, fh * (0.10 - 0.20) / 2
    dx, dy = (-dx if it.get("flipH") else dx), (-dy if it.get("flipV") else dy)
    t = math.radians(it.get("rot", 0))
    assert (w / mm, h / mm) == pytest.approx((fw * 0.7, fh * 0.7), abs=0.02)
    assert ((x + w / 2) / mm, (y + h / 2) / mm) == pytest.approx(
        (cx + dx * math.cos(t) - dy * math.sin(t),
         cy + dx * math.sin(t) + dy * math.cos(t)), abs=0.03)
    # and comes back as a window onto the same part
    a, = _in(_out(it))
    assert a["win"] == pytest.approx({"x": 30, "y": 10, "w": 70, "h": 70}, abs=0.01)


# ---- reading the note ----

def _odd(way: int) -> list[bytes]:
    """The note as other cameras write it: high byte first, after another
    entry, behind another block, with fill bytes before it."""
    p = photo(way)
    at = p.index(b"Exif") - 4
    n = int.from_bytes(p[at + 2:at + 4], "big")
    tiff = (b"MM\0*" + (8).to_bytes(4, "big") + (2).to_bytes(2, "big")
            + bytes.fromhex("010f0002000000040041424300")[:12]
            + bytes.fromhex("0112000300000001") + way.to_bytes(2, "big")
            + b"\0\0" + b"\0" * 4)
    big = b"\xff\xe1" + (len(tiff) + 8).to_bytes(2, "big") + b"Exif\0\0" + tiff
    rest = p[at + 2 + n:]
    note = b"\xff\xfe\x00\x07hello"
    return [p, p[:2] + big + rest, p[:2] + note + big + rest,
            p[:2] + b"\xff\xff" + p[at:at + 2 + n] + rest]


def test_the_note_is_found_wherever_a_camera_puts_it():
    pics = [(b, way) for way in (3, 6, 8) for b in _odd(way)]
    pics += [(photo(), 1), (photo(6)[:20], 1), (png(), 1), (b"", 1)]
    assert [_photo_note(b)[2] for b, _ in pics] == [w for _, w in pics]
    src = assets.deck_js()
    js = "\n".join(lift_fn(src, f) for f in (
        "exifNote", "exifNoteIn", "picHead", "picNote", "picSizeIn"))
    js += f"\nconst S={json.dumps([_uri(b) for b, _ in pics])};\n" + (
        "console.log(JSON.stringify([S.map(picNote),"
        "S.map(s=>picSizeIn(picHead(s,400000)))]));")
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "run.js"
        f.write_text(js, encoding="utf-8")
        r = subprocess.run(cmd + [str(f)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    notes, sizes = json.loads(r.stdout.strip().splitlines()[-1])
    assert notes == [w for _, w in pics]
    # both say how large a browser shows it, and a photo on its side is tall
    for (b, way), size in zip(pics, sizes, strict=True):
        assert _pic_size(_uri(b), 0) == tuple(size)
        if len(b) > 40:
            assert size == ([16, 32] if way in (6, 8) else [32, 16])
