"""A PowerPoint deck, read into the editor's item spec.

The spec has the same shape ``pptx.js`` consumes on export: items in percent
of the page, text with ``sizePct``, ``rect`` / ``line`` / ``image`` /
``table`` / ``chart`` / ``draw`` kinds, a ``notes`` string and ``animStep``
per item, so a deck can round-trip in a test. ``specToPres`` in the deck JS
turns it into slides.

Pure stdlib (``zipfile`` and ``ElementTree``, relationships resolved by
hand); python-pptx is not a dependency.

Input limits: the file size is capped (``PPTX_CAP``), as are the part count
and inflated size. A part with a DOCTYPE is refused rather than parsed.
Media is admitted only through ``IMG_MIME`` plus its magic bytes, and a
hyperlink survives only as http, https or mailto. Nothing here runs,
fetches or writes anything.

Anything that cannot be carried over adds a line to ``lost``, named by kind
and counted. The editor shows that list before the import lands.
"""

from __future__ import annotations

import base64
import binascii
import colorsys
import io
import json
import math
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from typing import Any

from .sources import EMBED_CAP, IMG_MIME, sheet_rows
from .symbol_fonts import is_symbol_font, symbol, symbol_words

__all__ = ["PPTX_CAP", "PPTX_SUFFIXES", "is_pptx_name", "read_pptx",
           "read_pptx_b64"]

#: An input larger than this is refused before the zip is even opened.
PPTX_CAP = 64 * 1024 * 1024
#: A zip with more parts than this, or inflating past this, is a bomb
#: rather than a deck. A real deck has a few hundred parts.
PART_CAP = 20000
INFLATE_CAP = 512 * 1024 * 1024
#: Parsed XML takes many times its size in memory: a four-byte tag is 90
#: bytes in a tree, an attribute up to 215 (measured on CPython). A part over
#: XML_CAP, a tree over XML_TREE, or a file whose trees held at once would
#: pass XML_TREES is refused before any of it is parsed.
XML_CAP = 64 * 1024 * 1024
XML_TREE = 400 * 1024 * 1024
XML_TREES = 800 * 1024 * 1024
XML_TAG, XML_ATTR = 90, 215
#: and what is made of it: no slide, and no deck, has this many objects
ITEM_CAP, ITEMS_CAP = 20000, 200000
#: The suffixes the doors accept. .potx is a template, .ppsx a show,
#: .pptm a macro-enabled deck: all the same package.
PPTX_SUFFIXES = (".pptx", ".potx", ".ppsx", ".pptm", ".potm", ".ppsm")

EMU_PER_MM = 36000
EMU_PER_PT = 12700

_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
#: the charts PowerPoint 2016 added (histogram, box plot, waterfall)
_CX = "http://schemas.microsoft.com/office/drawing/2014/chartex"
_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
_DGM = "http://schemas.openxmlformats.org/drawingml/2006/diagram"
_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
#: PowerPoint 2010's picture effects (a14:imgProps)
_A14 = "http://schemas.microsoft.com/office/drawing/2010/main"
#: an equation's maths (a14:m holds an m:oMathPara or m:oMath)
_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"a": _A, "p": _P, "r": _R, "c": _C, "p14": _P14, "dgm": _DGM,
      "a14": _A14, "cx": _CX, "m": _M}

#: The same heads routes.py checks a picture against on the way in from
#: a path. SVG has no magic and is parsed instead; webp/avif are
#: containers and pass on suffix alone, the same known gap.
_MAGIC = {
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/jpeg": [b"\xff\xd8\xff"],
    "image/gif": [b"GIF87a", b"GIF89a"],
    "image/bmp": [b"BM"],
}
_METAFILES = (".emf", ".wmf")
#: The clips a browser can play. wmv/avi/wma are PowerPoint's own formats
#: and no browser plays them; they are named in the report instead.
_CLIP_MIME = {
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm",
    ".mov": "video/quicktime", ".ogv": "video/ogg", ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg",
    ".oga": "audio/ogg", ".weba": "audio/webm", ".aac": "audio/aac",
    ".flac": "audio/flac",
}

#: The presets the editor draws (13-shapes.js). They keep PowerPoint's name
#: as their id, except the six whose name was already one of the editor's
#: own shapes. A parity test keeps the two lists together.
PRESETS = frozenset("""
rect roundRect round1Rect round2SameRect round2DiagRect snip1Rect
snip2SameRect snip2DiagRect snipRoundRect ellipse triangle rtTriangle
parallelogram trapezoid diamond pentagon hexagon heptagon octagon decagon
dodecagon pie chord teardrop frame halfFrame corner diagStripe plus plaque
can cube bevel donut noSmoking blockArc foldedCorner smileyFace heart
lightningBolt sun moon cloud arc rightArrow leftArrow upArrow downArrow
leftRightArrow upDownArrow quadArrow leftRightUpArrow bentArrow uturnArrow
leftUpArrow bentUpArrow curvedRightArrow curvedLeftArrow curvedUpArrow
curvedDownArrow stripedRightArrow notchedRightArrow homePlate chevron
rightArrowCallout downArrowCallout leftArrowCallout upArrowCallout
leftRightArrowCallout upDownArrowCallout quadArrowCallout flowChartProcess
flowChartAlternateProcess flowChartDecision flowChartInputOutput
flowChartPredefinedProcess flowChartInternalStorage flowChartDocument
flowChartMultidocument flowChartTerminator flowChartPreparation
flowChartManualInput flowChartManualOperation flowChartConnector
flowChartOffpageConnector flowChartPunchedCard flowChartPunchedTape
flowChartSummingJunction flowChartOr flowChartCollate flowChartSort
flowChartExtract flowChartMerge flowChartOnlineStorage flowChartDelay
flowChartMagneticTape flowChartMagneticDisk flowChartMagneticDrum
flowChartDisplay wedgeRectCallout wedgeRoundRectCallout wedgeEllipseCallout
cloudCallout borderCallout1 borderCallout2 borderCallout3 accentCallout1
accentCallout2 accentCallout3 callout1 callout2 callout3
accentBorderCallout1 accentBorderCallout2 accentBorderCallout3
irregularSeal1 irregularSeal2 star4 star5 star6 star7 star8 star10 star12
star16 star24 star32 ribbon2 ribbon verticalScroll horizontalScroll wave
doubleWave mathPlus mathMinus mathMultiply mathDivide mathEqual mathNotEqual
leftBracket rightBracket leftBrace rightBrace bracketPair bracePair
""".split())
_PRESET_ID = {"triangle": "isoTriangle", "diamond": "rhombus",
              "pentagon": "pentagonReg", "hexagon": "hexagonReg",
              "heart": "heartShape", "cloud": "cloudShape"}
#: ...and what each of the rest arrives as, the nearest there is; it is
#: named in the loss report with what it became.
_NEAR = {
    "circularArrow": "curvedDownArrow", "leftCircularArrow": "curvedUpArrow",
    "leftRightCircularArrow": "leftRightArrow", "swooshArrow": "bentUpArrow",
    "leftRightRibbon": "leftRightArrow", "ellipseRibbon": "ribbon",
    "ellipseRibbon2": "ribbon2", "funnel": "flowChartMerge",
    "gear6": "star12", "gear9": "star16", "pieWedge": "rtTriangle",
    "nonIsoscelesTrapezoid": "trapezoid", "chartPlus": "mathPlus",
    "chartX": "mathMultiply", "chartStar": "star6",
    "flowChartOfflineStorage": "flowChartMerge", "plaqueTabs": "plaque",
    "squareTabs": "frame", "cornerTabs": "frame",
}


def _shape_id(prst: str) -> tuple[str, str]:
    """(the editor's shape for a preset, the preset it stands for when
    that is not the one asked for)."""
    if prst in PRESETS:
        return _PRESET_ID.get(prst, prst), ""
    near = _NEAR.get(prst) or (
        "bevel" if prst.startswith("actionButton") else "rect")
    return _PRESET_ID.get(near, near), near


def _adjusts(geom: ET.Element | None) -> dict[str, int]:
    """A preset's values its file says, as PowerPoint wrote them."""
    out: dict[str, int] = {}
    if geom is None:
        return out
    for gd in geom.findall("./a:avLst/a:gd", NS):
        m = re.match(r"^val (-?\d+)$", gd.get("fmla") or "")
        name = gd.get("name") or ""
        if m and re.match(r"^[a-z]+\d?$", name):
            out[name] = int(m.group(1))
    return out
_LINE_GEOMS = ("line", "straightConnector1", "bentConnector2",
               "bentConnector3", "bentConnector4", "bentConnector5",
               "curvedConnector2", "curvedConnector3", "curvedConnector4",
               "curvedConnector5")
_DASHES = {"solid": "solid", "dash": "dash", "sysDash": "dash",
           "lgDash": "lgDash", "dot": "sysDot", "sysDot": "sysDot",
           "dashDot": "dashDot", "sysDashDot": "dashDot",
           "lgDashDot": "dashDot", "lgDashDotDot": "dashDot",
           "sysDashDotDot": "dashDot"}
_HEADS = {"triangle": "triangle", "stealth": "stealth", "arrow": "arrow",
          "diamond": "diamond", "oval": "oval", "none": "none"}
#: PowerPoint's entrances and exits by preset id, as the editor's own
#: effects (48a-effects.js, which pptx.js writes with these ids).
_EFFECTS = {1: "appear", 10: "fade", 42: "rise", 47: "rise", 23: "zoom",
            53: "zoom", 2: "slide", 7: "slide", 37: "slide", 22: "wipe",
            16: "split", 6: "iris", 21: "clock", 26: "drop", 31: "spin",
            19: "flip", 45: "flip", 17: "turn"}
#: ...and those the editor has only something like. These are counted, and
#: so is one that is in neither list, which fades.
_NEAR_EFFECTS = {3: "wipe", 4: "iris", 5: "bits", 8: "iris", 9: "dust",
                 11: "appear", 12: "wipe", 13: "iris", 15: "spin", 18: "wipe",
                 20: "clock", 25: "spin", 27: "type", 28: "slide",
                 29: "rise", 30: "slide", 34: "slide", 35: "spin",
                 38: "slide", 39: "slide", 40: "turn", 41: "rise",
                 43: "spin", 48: "slide", 49: "spin", 50: "zoom",
                 51: "zoom", 52: "slide", 54: "rise", 55: "zoom", 56: "flip",
                 58: "turn"}
_PRESET_COLOURS = {
    "black": "#000000", "white": "#ffffff", "red": "#ff0000",
    "green": "#008000", "blue": "#0000ff", "yellow": "#ffff00",
    "gray": "#808080", "grey": "#808080", "orange": "#ffa500",
    "purple": "#800080", "navy": "#000080", "teal": "#008080",
    "silver": "#c0c0c0", "maroon": "#800000", "lime": "#00ff00",
    "aqua": "#00ffff", "cyan": "#00ffff", "magenta": "#ff00ff",
    "fuchsia": "#ff00ff", "olive": "#808000", "darkGray": "#a9a9a9",
    "lightGray": "#d3d3d3", "dkGray": "#a9a9a9", "ltGray": "#d3d3d3",
}
_SCHEME_MAP = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}
#: the colour a run gets when nothing names one: the editor's own ink,
#: which follows the page. These are left unset on purpose.
_INK_NAMES = ("tx1", "dk1", "lt1", "bg1")


def is_pptx_name(name: str) -> bool:
    return str(name or "").lower().endswith(PPTX_SUFFIXES)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _int(v: Any, default: int = 0) -> int:
    try:
        return int(str(v))
    except (TypeError, ValueError):
        return default


def _hexpair(v: str) -> str:
    v = str(v or "").strip().lstrip("#")
    if re.fullmatch(r"[0-9A-Fa-f]{6}", v):
        return "#" + v.lower()
    return ""


# ---------------------------------------------------------------------------
# the loss report
# ---------------------------------------------------------------------------

# a count and what becomes of them, nothing more; the import dialog's "?"
# explains why
_LOST_TEXT = {
    "shape": "{n} shape{s} drawn as the nearest: {kinds}",
    "metafile": "{n} EMF/WMF picture{s} (left out)",
    "picfmt": "{n} {kinds} picture{s} (left out)",
    "piclink": "{n} linked picture{s} (left out)",
    "picbig": "{n} picture{s} over {cap} MB (left out)",
    "picbad": "{n} broken picture{s} (left out)",
    "media": "{n} clip{s} with no file (poster frame only)",
    "medialink": "{n} linked clip{s} (poster frame only)",
    "mediafmt": "{n} {kinds} clip{s} (poster frame only)",
    "chartkind": "{n} {kinds} chart{s} (left out)",
    "chartcache": "{n} chart{s} with no data (left out)",
    "ole": "{n} embedded object{s} (left out)",
    "smartart": "{n} SmartArt diagram{s} (as bullets)",
    "anim": "{n} animation{s} (as the nearest there is)",
    "emph": "{n} emphasis effect{s} (left out)",
    "trans": "{n} {kinds} transition{s} (as fades)",
    "mixsize": "{n} mixed-size text box{es} (one size)",
    "hiddenobj": "{n} hidden object{s} (left out)",
    "merged": "{n} merged table cell{s} (split)",
    "asymerr": "{n} chart series with uneven error bars (upper kept)",
    "picshape": "{n} picture{s} cropped to a shape ({kinds}: as a rectangle)",
    "picfill": "{n} picture-filled shape{s} (outline only)",
    "vertical": "{n} vertical text box{es} (horizontal)",
    "manycols": "{n} text box{es} in 4+ columns (three)",
    "gradtext": "{n} gradient-text box{es} (one colour)",
    "piceffect": "{n} picture effect{s}: {kinds} (left out)",
    "gradpath": "{n} rectangular or path gradient{s} (as circles)",
}

# Draw-time effects a picture's blip can carry that the deck does not draw,
# in the loss list's words. PowerPoint 2010's newer effects (a14:imgEffect,
# under a14:imgLayer) are not listed: PowerPoint saves the picture with them
# already drawn into the blip, so only the effect's setting is lost.
_EFFECT_WORDS = {
    # these two only where the deck cannot say what they are
    "duotone": "recolour",
    "clrChange": "transparent colour",
    "biLevel": "black and white",
    "alphaBiLevel": "transparency threshold",
    "clrRepl": "colour replacement",
    "hsl": "hue and saturation",
}


class _Tally:
    def __init__(self) -> None:
        self.n: dict[str, int] = {}
        self.kinds: dict[str, list[str]] = {}

    def add(self, key: str, kind: str | None = None, n: int = 1) -> None:
        self.n[key] = self.n.get(key, 0) + n
        if kind:
            ks = self.kinds.setdefault(key, [])
            if kind not in ks:
                ks.append(kind)

    def render(self) -> list[str]:
        out = []
        for key, text in _LOST_TEXT.items():
            n = self.n.get(key, 0)
            if not n:
                continue
            one = n == 1
            out.append(text.format(
                n=n, s="" if one else "s", es="" if one else "es",
                they="it" if one else "they", are="is" if one else "are",
                it="it" if one else "them", s3="s" if one else "",
                kinds=", ".join(self.kinds.get(key, [])) or "unknown",
                rect="a rectangle" if one else "rectangles",
                cap=EMBED_CAP // (1024 * 1024)))
        return out


# ---------------------------------------------------------------------------
# the package
# ---------------------------------------------------------------------------

class _NoTree:
    """What a parser hands over, let go (is it XML? and nothing else)."""

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        pass

    def end(self, tag: str) -> None:
        pass

    def data(self, text: str) -> None:
        pass

    def close(self) -> None:
        pass


class _Pkg:
    """The zip, with parts parsed once and relationships resolved."""

    def __init__(self, data: bytes) -> None:
        if len(data) > PPTX_CAP:
            raise ValueError(
                f"this file is {len(data) // (1024 * 1024)} MB, over the "
                f"{PPTX_CAP // (1024 * 1024)} MB this will read")
        try:
            self.z = zipfile.ZipFile(io.BytesIO(data))
            infos = self.z.infolist()
        except zipfile.BadZipFile as e:
            raise ValueError("not a .pptx file (not a zip archive "
                             "inside)") from e
        if len(infos) > PART_CAP:
            raise ValueError("refused: this archive holds more parts than "
                             "any deck could")
        if sum(i.file_size for i in infos) > INFLATE_CAP:
            raise ValueError("refused: this archive inflates far beyond "
                             "what a deck could hold")
        self.names = {i.filename for i in infos}
        if "ppt/presentation.xml" not in self.names:
            raise ValueError("not a .pptx file (no "
                             "ppt/presentation.xml inside)")
        self._xml: dict[str, ET.Element | None] = {}
        #: what each part read comes to in a tree, and the objects made
        self._trees: dict[str, int] = {}
        self._tree_sum = 0
        self.items = 0
        self._rels: dict[str, dict[str, tuple[str, str, bool]]] = {}
        #: part -> the data URI of the picture in it: a logo on every
        #: slide is unpacked, and held, once
        self.uris: dict[str, str] = {}
        #: part -> the turn a photo's note asks for, in degrees (_photo)
        self.photos: dict[str, int] = {}

    def has(self, name: str) -> bool:
        return name in self.names

    def read(self, name: str) -> bytes:
        """A part's bytes, no more than the ZIP says it holds (what
        INFLATE_CAP checks). zipfile's own read unpacks the whole part and
        then cuts it, so a part declared as 900 bytes could inflate to
        50 MB. This unpacks no more than the declared size, for either of
        the two packings a .pptx uses (as _Xlsx does)."""
        info = self.z.getinfo(name)
        if info.compress_type not in (zipfile.ZIP_STORED,
                                      zipfile.ZIP_DEFLATED):
            raise ValueError(f"refused: {name} is packed in a way Junoview "
                             "does not read")
        with self.z.open(info) as f:
            return f.read(info.file_size)

    def xml(self, name: str) -> ET.Element | None:
        if name in self._xml:
            return self._xml[name]
        el: ET.Element | None = None
        if name in self.names:
            if self.z.getinfo(name).file_size > XML_CAP:
                raise ValueError(f"refused: {name} holds far more than "
                                 "a slide could")
            raw = self.read(name)
            head = raw[:4096].lstrip()
            # a NUL means UTF-16 with no mark, in which the two words below
            # are not found although the parser still expands them
            if b"\0" in raw or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw or (
                    head and not head.startswith(b"<")):
                raise ValueError(
                    f"refused: {name} is not plain XML (it carries a "
                    "DOCTYPE or is not XML at all)")
            if name not in self._trees:
                tree = (2 * len(raw) + XML_TAG * raw.count(b"<")
                        + XML_ATTR * raw.count(b"="))
                self._trees[name] = tree
                self._tree_sum += tree
                if tree > XML_TREE or self._tree_sum > XML_TREES:
                    raise ValueError(
                        f"refused: {name} holds far more than a slide could"
                        if tree > XML_TREE else
                        "refused: this file holds far more than a deck could")
            try:
                el = ET.fromstring(raw)
            except ET.ParseError as e:
                raise ValueError(f"{name} is not well-formed XML: "
                                 f"{e}") from e
        self._xml[name] = el
        return el

    def drop(self, name: str) -> None:
        """A part that has been read and is not asked for again: a slide's
        tree goes as its slide is done, so one is held at a time (and a deck
        of a thousand slides is not too much of anything)."""
        self._xml.pop(name, None)
        self._tree_sum -= self._trees.pop(name, 0)

    def rels(self, part: str) -> dict[str, tuple[str, str, bool]]:
        """rId -> (relationship kind, target part or URL, external?)."""
        if part in self._rels:
            return self._rels[part]
        d, f = posixpath.split(part)
        name = posixpath.join(d, "_rels", f + ".rels") if d else (
            "_rels/" + f + ".rels")
        out: dict[str, tuple[str, str, bool]] = {}
        root = self.xml(name) if name in self.names else None
        if root is not None:
            for rel in root:
                if _local(rel.tag) != "Relationship":
                    continue
                rid = rel.get("Id") or ""
                typ = (rel.get("Type") or "").rsplit("/", 1)[-1]
                tgt = rel.get("Target") or ""
                ext = (rel.get("TargetMode") or "") == "External"
                if not ext:
                    tgt = (tgt[1:] if tgt.startswith("/")
                           else posixpath.normpath(posixpath.join(d, tgt)))
                out[rid] = (typ, tgt, ext)
        self._rels[part] = out
        return out

    def target(self, part: str, rid: str | None) -> str | None:
        if not rid:
            return None
        got = self.rels(part).get(rid)
        return got[1] if got and not got[2] else None


# ---------------------------------------------------------------------------
# the theme: colours and fonts a schemeClr or +mn-lt resolves through
# ---------------------------------------------------------------------------

class _Theme:
    def __init__(self, pkg: _Pkg, part: str | None) -> None:
        self.colors: dict[str, str] = {}
        self.major = ""
        self.minor = ""
        self.lines: list[int] = []
        root = pkg.xml(part) if part else None
        if root is None:
            return
        scheme = root.find(".//a:clrScheme", NS)
        for el in (scheme if scheme is not None else []):
            for ch in el:
                col = _plain_color(ch)
                if col:
                    self.colors[_local(el.tag)] = col
        maj = root.find(".//a:majorFont/a:latin", NS)
        mnr = root.find(".//a:minorFont/a:latin", NS)
        self.major = (maj.get("typeface") if maj is not None else "") or ""
        self.minor = (mnr.get("typeface") if mnr is not None else "") or ""
        for ln in root.findall(".//a:lnStyleLst/a:ln", NS):
            self.lines.append(_int(ln.get("w"), EMU_PER_PT))


def _plain_color(ch: ET.Element) -> str:
    """srgbClr / sysClr / prstClr / scrgbClr -> '#rrggbb', no scheme."""
    t = _local(ch.tag)
    if t == "srgbClr":
        return _hexpair(ch.get("val") or "")
    if t == "sysClr":
        return _hexpair(ch.get("lastClr") or "")
    if t == "prstClr":
        return _PRESET_COLOURS.get(ch.get("val") or "", "")
    if t == "scrgbClr":
        return _rgb_hex(*(_int(ch.get(k)) / 100000 for k in ("r", "g", "b")))
    return ""


def _rgb_hex(r: float, g: float, b: float) -> str:
    """0..1 channels -> '#rrggbb', clamped."""
    return "#" + "".join(
        f"{max(0, min(255, round(c * 255))):02x}" for c in (r, g, b))


def _light(c: float) -> float:
    """A colour channel (0..1) as the amount of light it stands for."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _channel(v: float) -> float:
    """The channel that stands for that much light."""
    return v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def _mod_color(hexcol: str, ch: ET.Element) -> str:
    """Apply lumMod/lumOff/satMod/tint/shade the way PowerPoint's colour
    picker does when it says 'Accent 1, lighter 40%'."""
    if not hexcol:
        return hexcol
    r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
    for m in ch:
        k = _local(m.tag)
        v = _int(m.get("val")) / 100000
        if k in ("lumMod", "lumOff", "satMod"):
            h, lum, s = colorsys.rgb_to_hls(r, g, b)
            if k == "satMod":
                s = min(1, s * v)
            else:
                lum = lum * v if k == "lumMod" else lum + v
            r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, lum)), s)
        elif k in ("tint", "shade"):
            # mixed with white or black as light, not as numbers
            white = 1 - v if k == "tint" else 0
            r, g, b = (_channel(_light(c) * v + white) for c in (r, g, b))
    return _rgb_hex(r, g, b)


class _Ctx:
    """What a slide resolves against: theme, colour map, page size."""

    def __init__(self, pkg: _Pkg, theme: _Theme, clrmap: dict[str, str],
                 w: int, h: int, tally: _Tally) -> None:
        self.pkg = pkg
        self.theme = theme
        self.clrmap = clrmap
        self.w = max(1, w)
        self.h = max(1, h)
        self.hpt = self.h / EMU_PER_PT
        self.tally = tally

    def color(self, parent: ET.Element | None) -> tuple[str, float, bool]:
        """The colour a fill-ish element names: (hex, alpha, is_ink).

        is_ink is true for an unmodified scheme colour that is the theme's
        text colour (tx1, through the colour map). The editor leaves such a
        colour unset, since its ink token is set to that colour
        (``inkColor``), so the text still follows the deck. A white title
        on a coloured band is lt1/bg1, not ink, and keeps its white.
        """
        if parent is None:
            return "", 1.0, False
        for ch in parent:
            t = _local(ch.tag)
            if t not in ("srgbClr", "schemeClr", "sysClr", "prstClr",
                         "scrgbClr"):
                continue
            alpha = 1.0
            for m in ch:
                if _local(m.tag) == "alpha":
                    alpha = max(0.0, min(1.0, _int(m.get("val")) / 100000))
            ink = False
            if t == "schemeClr":
                name = ch.get("val") or ""
                mods = any(_local(m.tag) in ("lumMod", "lumOff", "tint",
                                              "shade") for m in ch)
                key = self.clrmap.get(name, _SCHEME_MAP.get(name, name))
                ink = (name in _INK_NAMES and not mods
                       and key == self.ink_key())
                col = self.theme.colors.get(key, "")
            else:
                col = _plain_color(ch)
            return _mod_color(col, ch), alpha, ink
        return "", 1.0, False

    def ink_key(self) -> str:
        """The theme slot the deck's words are written in (tx1)."""
        return self.clrmap.get("tx1", "dk1")

    def scheme(self, name: str) -> str:
        """A scheme colour by its name, through the colour map."""
        key = self.clrmap.get(name, _SCHEME_MAP.get(name, name))
        return self.theme.colors.get(key, "")

    def font(self, latin: ET.Element | None) -> str:
        if latin is None:
            return ""
        face = latin.get("typeface") or ""
        if face.startswith("+mj"):
            return self.theme.major
        if face.startswith("+mn"):
            return self.theme.minor
        return face

    def px(self, x: float) -> float:
        return round(x / self.w * 100, 3)

    def py(self, y: float) -> float:
        return round(y / self.h * 100, 3)

    def sz(self, hundredths: int) -> float:
        return round(hundredths / 100 / self.hpt * 100, 3)

    def sw(self, emu: int) -> float:
        return round(emu / EMU_PER_PT / self.hpt * 100, 4)

    def unit(self, emu: float, most: float = 100.0) -> float:
        """A length in 1/720 of the page's height, as a look's are kept,
        from 0 to ``most``. The deck's own are mostly quarters, and a page a
        hair over 540 pt tall (_SHADOW_SNAP) is no reason to lose one."""
        x = max(0.0, min(most, emu / EMU_PER_PT / self.hpt * 720))
        q = round(x * 4) / 4
        return q if abs(x - q) <= x * _SHADOW_SNAP + 1e-9 else round(x, 2)


# ---------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------

class _Xf:
    """Child space -> slide EMU. A group scales its children from its
    chOff/chExt box into its own off/ext box; nesting composes."""

    def __init__(self, ox: float = 0, oy: float = 0, sx: float = 1,
                 sy: float = 1) -> None:
        self.ox, self.oy, self.sx, self.sy = ox, oy, sx, sy

    def pt(self, x: float, y: float) -> tuple[float, float]:
        return self.ox + x * self.sx, self.oy + y * self.sy

    def child(self, off: tuple[int, int], ext: tuple[int, int],
              choff: tuple[int, int], chext: tuple[int, int]) -> _Xf:
        sx = ext[0] / chext[0] if chext[0] else 1.0
        sy = ext[1] / chext[1] if chext[1] else 1.0
        ox, oy = self.pt(off[0], off[1])
        return _Xf(ox - choff[0] * sx * self.sx, oy - choff[1] * sy * self.sy,
                   sx * self.sx, sy * self.sy)


def _xfrm(el: ET.Element | None) -> dict | None:
    """off/ext/rot/flip of an <a:xfrm> (or <p:xfrm>), or None."""
    if el is None:
        return None
    off = el.find("a:off", NS)
    ext = el.find("a:ext", NS)
    if off is None or ext is None:
        return None
    return {"x": _int(off.get("x")), "y": _int(off.get("y")),
            "w": _int(ext.get("cx")), "h": _int(ext.get("cy")),
            "rot": _int(el.get("rot")) / 60000,
            "flipH": el.get("flipH") == "1", "flipV": el.get("flipV") == "1",
            "choff": _pair(el.find("a:chOff", NS), "x", "y"),
            "chext": _pair(el.find("a:chExt", NS), "cx", "cy")}


#: the deck's shadow presets (20-notes-and-tables.js SHADOWS) as numbers:
#: (ang, d, b, a), d and b in 1/720 of the page's height
_SHADOW_PRESETS = {"soft": (90.0, 3.0, 10.0, 0.45),
                   "hard": (45.0, 5.657, 0.0, 0.55),
                   "lift": (90.0, 9.0, 20.0, 0.42)}
#: how near numbers must be to a preset's to be that preset (SHADOW_TOL)
_SHADOW_TOL = (0.5, 0.05, 0.05, 0.005)
#: PowerPoint's own page height in points (6858000 EMU, 190.5 mm). pptx.js
#: writes any page within a millimetre of PowerPoint's 16:9 or 4:3 at
#: exactly that size -- the editor's 191 and 190 mm pages among them --
#: but scales sizes, a shadow's included, by the deck's own height. So on
#: this page a distance or a blur can come back up to a millimetre's share
#: of the height off (Lifted's blur of 20 as 20.05 on the editor's 16:9
#: page): that much more is allowed before a preset loses its name.
_PPT_HPT = 6858000 / EMU_PER_PT
_SHADOW_SNAP = 1 / 190.5


#: a picture's outline -> the editor's crop shape (CROP_SHAPES)
_CROP_SHAPE = {"ellipse": "ellipse", "roundRect": "round",
               "triangle": "triangle", "diamond": "diamond",
               "pentagon": "pentagon", "hexagon": "hexagon",
               "star5": "star", "rightArrow": "arrow"}


def _shadow_mirrors(item: dict) -> bool:
    """shadowMirrors in 20-notes-and-tables.js, on the reader's item: the
    canvas mirrors a shadow drawn on the flipped element itself -- a
    picture not cropped to a shape and a drawn shape (not a plain
    rectangle or ellipse, whose shadow is the box's)."""
    t = item.get("t")
    if t == "image":
        return not (item.get("crop") or {}).get("shape")
    if t == "rect" or (t == "text" and item.get("shape")):
        shape = item.get("shape") or ""
        return bool(shape) and shape not in ("rect", "ellipse")
    return False


def _shadow_of(ctx: _Ctx, sh: ET.Element, item: dict) -> str | dict:
    """PowerPoint's outer shadow as the deck's shadow: a preset's name when
    the numbers are a preset's and the colour is black, else the shadow's
    own numbers {ang, d, b, a[, c]}.

    Distance and blur are read in 1/720 of this page's height, the units
    the writer scales by, so a preset keeps its name on a poster too. With
    rotWithShape="0" the direction is in the slide's frame: the object's
    turn is undone, then the mirror the canvas adds. With rotWithShape
    absent or "1", the shadow turns with the shape, as on the canvas, so
    ``dir`` is used as it is."""
    per = ctx.hpt / 720                       # points per model unit here
    d = _int(sh.get("dist"), 0) / EMU_PER_PT / per
    b = _int(sh.get("blurRad"), 0) / EMU_PER_PT / per
    ang = _int(sh.get("dir"), 0) / 60000
    if sh.get("rotWithShape") in ("0", "false"):
        # written in the slide's frame: undo the turn, then the mirror
        ang -= item.get("rot", 0) or 0
        if _shadow_mirrors(item):
            if item.get("flipH"):
                ang = 180 - ang
            if item.get("flipV"):
                ang = -ang
    ang %= 360
    col, alpha, _ = ctx.color(sh)
    ang = round(ang, 1) % 360
    d = round(max(0.0, min(100.0, d)), 2)
    b = round(max(0.0, min(100.0, b)), 2)
    a = round(max(0.0, min(1.0, alpha)), 2)
    black = not col or col.lower() in ("#000", "#000000")
    if black:
        snap = _SHADOW_SNAP if abs(ctx.hpt - _PPT_HPT) < 0.01 else 0.0

        def near(v: float, p: float, tol: float) -> bool:
            # 1e-9: 20.05 - 20 is a hair over 0.05 in floating point
            return abs(v - p) <= tol + p * snap + 1e-9
        for name, (pa, pd, pb, pal) in _SHADOW_PRESETS.items():
            da = abs((ang - pa + 540) % 360 - 180)
            if (da <= _SHADOW_TOL[0] and near(d, pd, _SHADOW_TOL[1])
                    and near(b, pb, _SHADOW_TOL[2])
                    and abs(a - pal) <= _SHADOW_TOL[3]):
                return name
    out: dict[str, Any] = {"ang": ang, "d": d, "b": b, "a": a}
    if not black:
        out["c"] = col
    return out


def _glow_of(ctx: _Ctx, eff: ET.Element) -> dict | None:
    """The glow in a list of effects, {b: how far, a: how solid, c}."""
    gl = eff.find("a:glow", NS)
    if gl is None:
        return None
    col, alpha, _ = ctx.color(gl)
    b = ctx.unit(_int(gl.get("rad")))
    return {"b": b, "c": col, "a": round(max(0.0, min(1.0, alpha)), 2)} if (
        col and b > 0) else None


def _effects_of(ctx: _Ctx, eff: ET.Element | None, item: dict) -> dict:
    """An object's effects as the deck keeps them (45f-object-looks.js):
    its shadow, a glow, a reflection {s, a, d, b} and how soft its edges
    are. The item's turn, flips, crop and shape are on it by now."""
    out: dict[str, Any] = {}
    if eff is None:
        return out
    sh = eff.find("a:outerShdw", NS)
    if sh is not None:
        out["shadow"] = _shadow_of(ctx, sh, item)
    gl = _glow_of(ctx, eff)
    if gl:
        out["glow"] = gl
    rf = eff.find("a:reflection", NS)
    if rf is not None:
        out["refl"] = {
            "s": round(_int(rf.get("endPos"), 100000) / 100000, 2),
            "a": round(_int(rf.get("stA"), 100000) / 100000, 2),
            "d": ctx.unit(_int(rf.get("dist")), 200),
            "b": ctx.unit(_int(rf.get("blurRad")), 40)}
    so = eff.find("a:softEdge", NS)
    if so is not None:
        out["soft"] = ctx.unit(_int(so.get("rad")))
    return out


def _corner_of(ctx: _Ctx, box: dict, geom: ET.Element | None) -> float:
    """How round a rounded rectangle's corners are, in 1/720 of the page's
    height. PowerPoint keeps a share of its shorter side."""
    adj = max(0, min(50000, _adjusts(geom).get("adj", 16667)))
    side = min(box["w"] / 100 * ctx.w, box["h"] / 100 * ctx.h)
    return ctx.unit(adj / 100000 * side, 400)


def _placer(g: dict, xf: _Xf, ctx: _Ctx) -> Any:
    """A shape's own point (0..1 across and down its box, before its flips
    and its turn) -> where it is on the page, in percent."""
    cx, cy = g["x"] + g["w"] / 2, g["y"] + g["h"] / 2
    rad = math.radians(g["rot"])
    cos, sin = math.cos(rad), math.sin(rad)

    def at(u: float, v: float) -> list[float]:
        dx, dy = (u - 0.5) * g["w"], (v - 0.5) * g["h"]
        if g["flipH"]:
            dx = -dx
        if g["flipV"]:
            dy = -dy
        x, y = xf.pt(cx + dx * cos - dy * sin, cy + dx * sin + dy * cos)
        return [ctx.px(x), ctx.py(y)]
    return at


def _route(prst: str, adj: dict[str, int]) -> list[tuple[float, float]]:
    """The points a connector passes on its way across its own box: an
    elbow's corners, or a curved one's points."""
    a, b, c = (adj.get(k, 50000) / 100000 for k in ("adj1", "adj2", "adj3"))
    bent: dict[str, list[tuple[float, float]]] = {
        "2": [(1, 0)], "3": [(a, 0), (a, 1)],
        "4": [(a, 0), (a, b), (1, b)],
        "5": [(a, 0), (a, b), (c, b), (c, 1)]}
    curved: dict[str, list[tuple[float, float]]] = {
        "2": [(0.6875, 0.3125)],
        "3": [(0.437 * a, 0.061), (0.914 * a, 0.316), (a, 0.5),
              (0.086 + 0.914 * a, 0.684), (0.563 + 0.437 * a, 0.939)],
        "4": [(a, b / 2), ((1 + 3 * a) / 4, b)],
        "5": [(a, b / 2), ((a + c) / 2, b), (c, (1 + b) / 2)]}
    if prst.startswith("bentConnector"):
        return bent.get(prst[-1], [])
    if prst.startswith("curvedConnector"):
        return curved.get(prst[-1], [])
    return []


def _bezier(p: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """A curve's points after its first, close enough together to look
    like the curve."""
    far = max(abs(p[i][k] - 2 * p[i + 1][k] + p[i + 2][k])
              for i in range(len(p) - 2) for k in (0, 1))
    n = max(1, min(16, math.ceil(math.sqrt(far / 0.003))))
    out = []
    for i in range(1, n + 1):
        t, q = i / n, p
        while len(q) > 1:
            q = [(q[j][0] + (q[j + 1][0] - q[j][0]) * t,
                  q[j][1] + (q[j + 1][1] - q[j][1]) * t)
                 for j in range(len(q) - 1)]
        out.append(q[0])
    return out


def _arc(at: tuple[float, float], seg: ET.Element, w: float,
         h: float) -> list[tuple[float, float]]:
    """The same for an arcTo, from the point it starts at. Its angles are
    seen from the middle; the steps are even in the circle its ellipse is
    made from."""
    rx, ry = _int(seg.get("wR")), _int(seg.get("hR"))
    st, sw = (math.radians(_int(seg.get(k)) / 60000)
              for k in ("stAng", "swAng"))

    def turn(a: float) -> float:
        k = math.atan2(rx * math.sin(a), ry * math.cos(a))
        return k + math.tau * round((a - k) / math.tau)

    def on(k: float) -> tuple[float, float]:
        return rx / w * math.cos(k), ry / h * math.sin(k)
    a, b = turn(st), turn(st + sw)
    ox, oy = on(a)
    n = max(2, min(48, math.ceil(math.degrees(abs(b - a)) / 7.5)))
    return [(at[0] - ox + x, at[1] - oy + y)
            for x, y in (on(a + (b - a) * i / n) for i in range(1, n + 1))]


def _outline(cust: ET.Element, g: dict) -> list[dict]:
    """A freeform's strokes, in shares of its box. ``pts`` is the line with
    its curves cut into short straight pieces and ``ends`` where its pieces
    meet. ``smooth`` is a line the editor draws through its ``ends`` by
    itself (a pen stroke), which needs no pieces."""
    out: list[dict] = []
    for path in cust.findall("./a:pathLst/a:path", NS):
        w = _int(path.get("w")) or g["w"] or 1
        h = _int(path.get("h")) or g["h"] or 1
        cur: dict | None = None
        pos = (0.0, 0.0)
        for seg in path:
            t = _local(seg.tag)
            to = [(_int(q.get("x")) / w, _int(q.get("y")) / h)
                  for q in seg.findall("a:pt", NS)]
            if t == "moveTo" and to:
                cur, pos = None, to[-1]
                continue
            if t == "close":
                if cur:
                    cur["closed"], pos = True, cur["pts"][0]
                cur = None
                continue
            if cur is None:
                cur = {"pts": [pos], "ends": [pos], "ctrl": [],
                       "closed": False, "filled": path.get("fill") != "none"}
                out.append(cur)
            if t == "arcTo":
                more = _arc(pos, seg, w, h)
            elif t in ("cubicBezTo", "quadBezTo") and len(to) > 1:
                more = _bezier([pos] + to)
            else:
                more = to[-1:]
            if not more:
                continue
            cur["ctrl"].append(to[:2] if t == "cubicBezTo" else None)
            cur["pts"] += more
            cur["ends"].append(more[-1])
            pos = more[-1]
    for s in out:
        s["smooth"] = _is_smooth(s["ends"], s.pop("ctrl"))
        for k in ("pts", "ends"):
            s[k] = [[round(x, 4), round(y, 4)] for x, y in s[k]]
    return out


def _is_smooth(p: list, ctrl: list) -> bool:
    """Whether every piece is the curve the editor draws between two of a
    pen stroke's points (drawSegC in 10-decks.js)."""
    if len(p) < 3 or not all(ctrl):
        return False
    for i, (c, d) in enumerate(ctrl):
        a, z = p[max(0, i - 1)], p[min(len(p) - 1, i + 2)]
        for k in (0, 1):
            if (abs(c[k] - p[i][k] - (p[i + 1][k] - a[k]) / 6) > 0.002 or
                    abs(d[k] - p[i + 1][k] + (z[k] - p[i][k]) / 6) > 0.002):
                return False
    return True


def _pair(el: ET.Element | None, a: str, b: str) -> tuple[int, int]:
    if el is None:
        return (0, 0)
    return (_int(el.get(a)), _int(el.get(b)))


def _box(ctx: _Ctx, xf: _Xf, g: dict) -> dict:
    x, y = xf.pt(g["x"], g["y"])
    w, h = g["w"] * xf.sx, g["h"] * xf.sy
    out = {"x": ctx.px(x), "y": ctx.py(y), "w": ctx.px(w), "h": ctx.py(h)}
    if g.get("rot"):
        out["rot"] = round(g["rot"], 2)
    # a mirrored picture or shape (kept only for the kinds whose content
    # can be mirrored)
    if g.get("flipH"):
        out["flipH"] = 1
    if g.get("flipV"):
        out["flipV"] = 1
    return out


# ---------------------------------------------------------------------------
# placeholders: where a title sits when the slide does not say
# ---------------------------------------------------------------------------

_PH_KIND = {"title": "title", "ctrTitle": "title", "subTitle": "body",
            "body": "body", "obj": "body", "tbl": "body", "chart": "body",
            "dgm": "body", "media": "body", "pic": "body", "clipArt": "body",
            "dt": "furniture", "ftr": "furniture", "sldNum": "furniture",
            "hdr": "furniture", "sldImg": "furniture"}


#: what Junoview's own writer calls a deck's header, footer and numbers,
#: which leave as a text box on every slide
_EDGE_NAMES = {"Header": "head", "Footer": "foot", "Slide number": "num"}


def _edges(slides: list[dict]) -> dict:
    """What every slide has along its edges, as the deck's own: ``foot`` and
    ``head`` (their words, size, colour and side, ``skipFirst`` when the
    first slide has none) and ``nums``. Words that are not the same on every
    slide stay the text boxes they were read as."""
    out: dict[str, Any] = {}
    for key in ("foot", "head", "num"):
        had = [[it for it in s["items"] if it.get("edge") == key]
               for s in slides]
        have = [bool(h) or (key == "num" and bool(s.pop("num", False)))
                for h, s in zip(had, slides, strict=True)]
        rest = have[1:] or have
        first = next((h[0] for h in had if h), None)
        if key == "num":
            if 2 * sum(have) < len(have):
                continue
            out["nums"] = True
        elif not all(rest) or first is None or len(
                {h[0]["text"] for h in had if h}) > 1:
            continue
        else:
            foot = {"text": " ".join(first["text"].split()),
                    "size": round(float(first["sizePct"]), 2)}
            if first["color"]:
                foot["color"] = first["color"]
            if first["align"] in ("center", "right"):
                foot["align"] = first["align"]
            if not have[0]:
                foot["skipFirst"] = 1
            out[key] = foot
        for s in slides:
            s["items"] = [it for it in s["items"] if it.get("edge") != key]
    for s in slides:
        for it in s["items"]:
            it.pop("edge", None)
    return out


def _ph(sp: ET.Element) -> tuple[str, str] | None:
    ph = sp.find("./p:nvSpPr/p:nvPr/p:ph", NS)
    if ph is None:
        ph = sp.find("./p:nvPicPr/p:nvPr/p:ph", NS)
    if ph is None:
        ph = sp.find("./p:nvGraphicFramePr/p:nvPr/p:ph", NS)
    if ph is None:
        return None
    return (ph.get("type") or "obj", ph.get("idx") or "")


class _Slots:
    """The placeholders of one layout or master, by idx and by type."""

    def __init__(self, root: ET.Element | None) -> None:
        self.by_idx: dict[str, ET.Element] = {}
        self.by_type: dict[str, ET.Element] = {}
        if root is None:
            return
        tree = root.find("./p:cSld/p:spTree", NS)
        for sp in (tree if tree is not None else []):
            if _local(sp.tag) != "sp":
                continue
            ph = _ph(sp)
            if not ph:
                continue
            typ, idx = ph
            if idx and idx not in self.by_idx:
                self.by_idx[idx] = sp
            self.by_type.setdefault(typ, sp)
            self.by_type.setdefault(_PH_KIND.get(typ, typ), sp)

    def find(self, typ: str, idx: str) -> ET.Element | None:
        if idx and idx in self.by_idx:
            return self.by_idx[idx]
        if typ in self.by_type:
            return self.by_type[typ]
        return self.by_type.get(_PH_KIND.get(typ, typ))


class _Master:
    def __init__(self, pkg: _Pkg, part: str) -> None:
        self.part = part
        self.root = pkg.xml(part)
        self.slots = _Slots(self.root)
        self.clrmap: dict[str, str] = {}
        self.bg: str = ""
        self.styles: dict[str, ET.Element | None] = {
            "title": None, "body": None, "other": None}
        theme_part = None
        for typ, tgt, ext in pkg.rels(part).values():
            if typ == "theme" and not ext:
                theme_part = tgt
        self.theme = _Theme(pkg, theme_part)
        if self.root is None:
            return
        cm = self.root.find("./p:clrMap", NS)
        if cm is not None:
            self.clrmap = {k: v for k, v in cm.attrib.items()}
        tx = self.root.find("./p:txStyles", NS)
        if tx is not None:
            self.styles["title"] = tx.find("p:titleStyle", NS)
            self.styles["body"] = tx.find("p:bodyStyle", NS)
            self.styles["other"] = tx.find("p:otherStyle", NS)


class _Layout:
    def __init__(self, pkg: _Pkg, part: str, master: _Master) -> None:
        self.part = part
        self.root = pkg.xml(part)
        self.slots = _Slots(self.root)
        self.master = master


# ---------------------------------------------------------------------------
# text
# ---------------------------------------------------------------------------

def _lvl_props(lst: ET.Element | None, lvl: int) -> ET.Element | None:
    if lst is None:
        return None
    return lst.find(f"a:lvl{lvl + 1}pPr", NS)


def _def_rpr_chain(shape: ET.Element | None, slots: list[ET.Element | None],
                   master: _Master, kind: str, lvl: int) -> list[ET.Element]:
    """Every lvlNpPr that could say what a run at this level looks like,
    nearest first: the shape's own lstStyle, the layout placeholder's,
    the master placeholder's, then the master's text styles."""
    out: list[ET.Element] = []
    # `slots` are the resolved placeholder elements (layout, master), not
    # _Slots: the layout's lstStyle (buNone, algn=ctr, the tinted colour)
    # must be read, or a title slide's subtitle arrives bulleted and
    # left-aligned.
    for sp in [shape] + [s for s in slots if s is not None]:
        if sp is None:
            continue
        lst = sp.find("./p:txBody/a:lstStyle", NS)
        p = _lvl_props(lst, lvl)
        if p is not None:
            out.append(p)
    st = master.styles.get(kind if kind in ("title", "body") else "other")
    p = _lvl_props(st, lvl)
    if p is not None:
        out.append(p)
    if kind != "other":
        p = _lvl_props(master.styles.get("other"), lvl)
        if p is not None:
            out.append(p)
    return out


def _first(chain: list[ET.Element], path: str) -> ET.Element | None:
    for el in chain:
        got = el.find(path, NS)
        if got is not None:
            return got
    return None


def _first_attr(chain: list[ET.Element], path: str, attr: str) -> str:
    for el in chain:
        got = el.find(path, NS) if path else el
        if got is not None and got.get(attr) is not None:
            return got.get(attr) or ""
    return ""


def _run_text(r: ET.Element) -> str:
    t = r.find("a:t", NS)
    return (t.text or "") if t is not None else ""


def _face(props: list[ET.Element], tag: str) -> str:
    """The typeface the first of ``props`` that says one names."""
    el = _first(props, tag)
    return (el.get("typeface") or "") if el is not None else ""


def _soft_breaks(paras: list[dict], ours: bool) -> None:
    """The line breaks our own writer gave words in a shape (``soft``, the
    spaces there were): while the shape is the deck's own again (``ours``)
    its words break there by themselves, so the spaces are put back. In one
    that PowerPoint has changed since, they stay breaks."""
    for p in paras:
        out: list[dict] = []
        joins = False
        for r in p["runs"]:
            soft = r.pop("soft", None)
            if soft is not None and ours and out:
                out[-1]["t"] += " " * soft
                joins = True
            elif joins and {**r, "t": ""} == {**out[-1], "t": ""}:
                out[-1]["t"] += r["t"]
                joins = False
            else:
                out.append(r)
                joins = False
        p["runs"] = out


class _TextReader:
    """One shape's words, with the formatting each run resolves to."""

    def __init__(self, ctx: _Ctx, master: _Master, layout: _Layout,
                 slide_part: str, slide_parts: list[str] | None = None) -> None:
        self.ctx = ctx
        self.master = master
        self.layout = layout
        self.slide_part = slide_part
        # a link on text can jump to a slide, named by its part
        self.slide_parts = slide_parts or []

    def read(self, sp: ET.Element, kind: str, ph_shape_chain: list,
             txbody: ET.Element | None = None) -> dict | None:
        body = txbody if txbody is not None else sp.find("p:txBody", NS)
        if body is None:
            body = sp.find("a:txBody", NS)
        if body is None:
            return None
        bp = body.find("a:bodyPr", NS)
        scale = 1.0
        # text columns: how many, and the gap in points (the item converts
        # it to em once it knows the text size)
        ncol, col_gap_pt = 1, 0.0
        if bp is not None:
            ncol = max(1, _int(bp.get("numCol"), 1))
            col_gap_pt = _int(bp.get("spcCol"), 0) / EMU_PER_PT
            if ncol > 3:
                self.ctx.tally.add("manycols")
                ncol = 3
        # "Shrink text on overflow" comes across as shrinking the text
        fit = ""
        lnred = 0.0
        if bp is not None:
            na = bp.find("a:normAutofit", NS)
            if na is not None:
                fit = "shrink"
            elif bp.find("a:spAutoFit", NS) is not None:
                fit = "grow"        # a shape that grows with its text
            if na is not None and na.get("fontScale"):
                scale = max(0.1, _int(na.get("fontScale"), 100000) / 100000)
            # the line spacing PowerPoint took off to make the text fit,
            # saved beside the font scale. Without it the lines are taller
            # than in PowerPoint and the editor's own shrink then makes the
            # text smaller still
            if na is not None and na.get("lnSpcReduction"):
                lnred = max(0.0, min(0.9, _int(na.get("lnSpcReduction"))
                                     / 100000))
            if (bp.get("vert") or "horz") != "horz":
                self.ctx.tally.add("vertical")
        # the shape's own style names the colour of words nothing else
        # colours: white on a filled shape PowerPoint drew (fontRef)
        st = sp.find("p:style", NS)
        fref = st.find("a:fontRef", NS) if st is not None else None
        fref_col = self.ctx.color(fref) if fref is not None else None
        if fref_col is not None and not fref_col[0]:
            fref_col = None
        paras = []
        for p in body.findall("a:p", NS):
            paras.append(self._para(sp, p, kind, ph_shape_chain, scale,
                                    fref_col, lnred))
        # trailing empty paragraphs are PowerPoint's caret, not content
        while paras and not paras[-1]["runs"] and len(paras) > 1:
            paras.pop()
        if not any(r["t"].strip() for pa in paras for r in pa["runs"]):
            return None
        out = {"paras": paras, "anchor": _anchor(bp, ph_shape_chain),
               "ncol": ncol, "colGapPt": col_gap_pt, "fit": fit}
        out.update(self._body_box(bp, ph_shape_chain))
        warp = self._warp(sp, bp)
        if warp:
            out["warp"] = warp
        _soft_breaks(paras, bool(warp and "look" in warp))
        return out

    def _warp(self, sp: ET.Element, bp: ET.Element | None) -> dict | None:
        """The preset its words are bent by, with its numbers. Of our own
        writer's (pptx.js ``warpXml``), the settings the deck had too, while
        the preset and the frame are still those it was written as. The
        editor makes a shape of it (``twpFromPptx``)."""
        el = bp.find("a:prstTxWarp", NS) if bp is not None else None
        prst = el.get("prst", "") if el is not None else ""
        if el is None or prst in ("", "textNoShape"):
            return None
        adj = {gd.get("name", ""): _int((gd.get("fmla") or "")[4:])
               for gd in el.findall("a:avLst/a:gd", NS)
               if (gd.get("fmla") or "").startswith("val ")}
        out: dict = {"prst": prst, "adj": adj,
                     "ar": round(self.ctx.w / self.ctx.h, 4)}
        ext = sp.find("./p:spPr/a:xfrm/a:ext", NS)
        now = [prst, ",".join(str(v) for v in adj.values())] + (
            [ext.get("cx", ""), ext.get("cy", "")] if ext is not None else [])
        for kid in _jv_kids(sp.find("./p:nvSpPr/p:cNvPr", NS), "warp"):
            raw = kid.get("d") or ""
            if len(raw) > 2000 or kid.get("as") != "|".join(now):
                continue
            try:
                look = json.loads(raw)
            except ValueError:
                continue
            if isinstance(look, dict):
                out["look"] = look
        return out

    def _body_box(self, bp: ET.Element | None, chain_shapes: list) -> dict:
        """Where the text sits inside the box: its four insets in percent of
        the page height (PowerPoint's default is a tenth of an inch at the
        sides, a twentieth above and below), and whether the text wraps at
        all. The editor's em-based padding and wrapping box would otherwise
        break lines where PowerPoint does not."""
        found = [bp] + [s.find("./p:txBody/a:bodyPr", NS)
                        for s in chain_shapes if s is not None]
        cands = [c for c in found if c is not None]

        def attr(k: str) -> str | None:
            for c in cands:
                if c.get(k) is not None:
                    return c.get(k)
            return None
        ins = []
        for k, dflt in (("lIns", 91440), ("tIns", 45720), ("rIns", 91440),
                        ("bIns", 45720)):
            ins.append(round(max(0, _int(attr(k), dflt)) / self.ctx.h * 100,
                             3))
        out: dict = {"ins": ins}
        if attr("wrap") == "none":
            out["nowrap"] = True
        return out

    def _para(self, sp: ET.Element, p: ET.Element, kind: str,
              chain_shapes: list, scale: float,
              fref_col: tuple | None = None, lnred: float = 0.0) -> dict:
        ppr = p.find("a:pPr", NS)
        lvl = _int(ppr.get("lvl")) if ppr is not None else 0
        chain = ([ppr] if ppr is not None else []) + _def_rpr_chain(
            sp, chain_shapes, self.master, kind, lvl)
        # how many of the chain are this shape's own (the paragraph and
        # the shape's lstStyle) -- the shape's style colour (fontRef)
        # sits between them and what the placeholders and master say
        own_n = (1 if ppr is not None else 0) + (
            1 if _lvl_props(sp.find("./p:txBody/a:lstStyle", NS), lvl)
            is not None else 0)
        align = _ALIGNED.get(_first_attr(chain, "", "algn"), "")
        bullet, num = self._bullet(chain, kind)
        style = self._bullet_style(chain) if bullet else {}
        own = _jv_look(ppr) if bullet else None
        if own is not None:
            style["look"] = own
        runs = []
        for ch in p:
            t = _local(ch.tag)
            if t == "r" or t == "fld":
                text = _run_text(ch)
                if text == "" and t == "r":
                    continue
                runs.append(self._run(ch.find("a:rPr", NS), text, chain,
                                      scale, own_n, fref_col))
            elif t == "br":
                runs.append(self._run(ch.find("a:rPr", NS), "\n", chain,
                                      scale, own_n, fref_col))
                for kid in _jv_kids(ch.find("a:rPr", NS), "soft"):
                    runs[-1]["soft"] = max(0, min(9, _int(kid.get("n"))))
            elif t == "m" or (t in ("oMath", "oMathPara")
                              and ch.tag.startswith(f"{{{_M}}}")):
                runs += self._maths(ch, chain, scale, own_n, fref_col)
        out = {"lvl": lvl, "align": align, "bullet": bullet, "num": num,
               "runs": runs}
        # the paragraph's own size: its runs' size when they all agree, or
        # an empty paragraph's from its end mark, because PowerPoint makes
        # each line as tall as its text, not the box's
        szs = {r["sizePct"] for r in runs if r["t"].strip() and r["sizePct"]}
        if len(szs) == 1:
            out["sizePct"] = szs.pop()
        elif not any(r["t"].strip() for r in runs):
            end = self._run(p.find("a:endParaRPr", NS), "", chain, scale,
                            own_n, fref_col)
            if end["sizePct"]:
                out["sizePct"] = end["sizePct"]
        out.update(style)
        out.update(_para_spacing(ppr, chain, lnred))
        # where the paragraph's words start (marL) and its first line's
        # offset from there (indent, negative under a bullet), in percent
        # of the page height: PowerPoint's own absolute margins
        mar = _first_attr(chain, "", "marL")
        if mar:
            out["marPct"] = round(_int(mar) / self.ctx.h * 100, 3)
        ind = _first_attr(chain, "", "indent")
        if ind:
            out["indPct"] = round(_int(ind) / self.ctx.h * 100, 3)
        # the paragraph's tab stops (PowerPoint's default is an inch),
        # in percent of the page height: words lined up with tabs
        tab = _first_attr(chain, "", "defTabSz")
        out["tabPct"] = round(_int(tab, 914400) / self.ctx.h * 100, 3)
        return out

    def _maths(self, el: ET.Element, chain: list[ET.Element], scale: float,
               own_n: int, fref_col: tuple | None) -> list[dict]:
        """Each formula of a run of maths, as a run whose text is its
        characters (``t``) and whose maths is its own XML (``om``), which
        the editor writes as LaTeX (57u's ``dxuMath``). It takes the colour
        and size of its first letter, but not that letter's slant."""
        out = []
        tops = [el] if _local(el.tag) != "m" else list(el)
        for m in tops:
            if not m.tag.startswith(f"{{{_M}}}"):
                continue
            words = "".join(t.text or "" for t in m.iter(f"{{{_M}}}t"))
            if not words.strip():
                continue
            r = self._run(m.find(".//a:rPr", NS), words, chain, scale, own_n,
                          fref_col)
            r.update({"b": False, "i": False, "u": False, "strike": False,
                      "font": "",
                      "om": ET.tostring(m, encoding="unicode")})
            out.append(r)
        return out

    # the marker's kind, colour, size and starting number, and what is
    # round a number that its kind does not say
    _NUM_KIND = {"arabic": "number", "alphaLc": "alpha",
                 "alphaUc": "alpha-upper", "romanLc": "roman",
                 "romanUc": "roman-upper"}
    _NUM_ROUND = {"ParenR": "#)", "ParenBoth": "(#)", "Plain": "#"}
    _CHAR_KIND = {
        **dict.fromkeys("\u25e6\u25cbo", "circle"),
        **dict.fromkeys("\u25aa\u25a0\u25a1\u25fb\u25fc\u2751\u2752\u00a7", "square"),
        **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2212-", "dash"),
        **dict.fromkeys("\u25b8\u25b6\u25ba\u2192\u2794\u27a2\u00d8", "arrow"),
        **dict.fromkeys("\u2713\u2714\u2611\u00fc", "check")}

    def _bullet_style(self, chain: list[ET.Element]) -> dict:
        out: dict = {}
        face = _face(chain, "a:buFont")
        for el in chain:
            for ch in el:
                t = _local(ch.tag)
                if t == "buClr" and "lcol" not in out:
                    c = ch.find("a:srgbClr", NS)
                    if c is not None and c.get("val"):
                        out["lcol"] = "#" + c.get("val", "").lower()
                elif t == "buSzPct" and "lsz" not in out:
                    v = _int(ch.get("val"), 100000) / 100000
                    if abs(v - 1) > 0.01:
                        out["lsz"] = round(v, 2)
                elif t == "buAutoNum" and "lkind" not in out:
                    m = re.match(r"([a-z]+(?:[LU]c)?)(\w*)$",
                                 ch.get("type", ""))
                    kind, end = m.groups() if m else ("", "")
                    out["lkind"] = self._NUM_KIND.get(kind, "number")
                    if kind + end == "arabicParenR":
                        out["lkind"] = "paren"
                    elif kind in self._NUM_KIND and end in self._NUM_ROUND:
                        out["look"] = {"lf": self._NUM_ROUND[end]}
                    start = _int(ch.get("startAt"), 1)
                    if start > 1:
                        out["lstart"] = start
                elif t == "buChar" and "lkind" not in out:
                    mark = ch.get("char") or ""
                    if len(mark) == 1 and is_symbol_font(face):
                        mark = symbol(face, ord(mark)) or mark
                    out["lkind"] = self._CHAR_KIND.get(mark, "bullet")
                    # a marker that is none of the deck's six, as itself
                    if mark not in self._CHAR_KIND and mark.isprintable() and (
                            mark not in ("", "\u2022", "\u00b7")
                            and not "\ue000" <= mark[0] <= "\uf8ff"):
                        out["look"] = {"lm": mark}
            if "lkind" in out:
                break
        return out

    def _bullet(self, chain: list[ET.Element], kind: str) -> tuple[bool, bool]:
        for el in chain:
            for ch in el:
                t = _local(ch.tag)
                if t == "buNone":
                    return False, False
                if t == "buAutoNum":
                    return True, True
                if t in ("buChar", "buBlip"):
                    return True, False
        return False, False

    def _run(self, rpr: ET.Element | None, text: str,
             chain: list[ET.Element], scale: float, own_n: int = 0,
             fref_col: tuple | None = None) -> dict:
        srcs: list[ET.Element] = ([rpr] if rpr is not None else [])
        defs = [d for d in (el.find("a:defRPr", NS) for el in chain)
                if d is not None]
        srcs += defs
        # the run and the shape's own paragraphs and lstStyle, before the
        # shape style's colour (fontRef) and what the master says
        n_own = (1 if rpr is not None else 0) + sum(
            1 for el in chain[:own_n] if el.find("a:defRPr", NS) is not None)
        sz = _first_attr(srcs, "", "sz")
        b = _first_attr(srcs, "", "b")
        i = _first_attr(srcs, "", "i")
        u = _first_attr(srcs, "", "u")
        strike = _first_attr(srcs, "", "strike")
        baseline = _int(_first_attr(srcs, "", "baseline"), 0)
        color, alpha, ink = "", 1.0, False
        grad = None
        for k, s in enumerate(srcs):
            if k == n_own and fref_col is not None:
                color, alpha, ink = fref_col
                break
            fill = s.find("a:solidFill", NS)
            if fill is not None:
                color, alpha, ink = self.ctx.color(fill)
                break
            gf = s.find("a:gradFill", NS)
            if gf is not None or s.find("a:pattFill", NS) is not None:
                grad, color = self._ink_grad(gf)
                if grad is None:
                    self.ctx.tally.add("gradtext")
                break
        else:
            if fref_col is not None:
                color, alpha, ink = fref_col
        # a symbol is the character it looks like, in the words' own font
        text = symbol_words(text, _face(srcs, "a:latin"), _face(srcs, "a:sym"))
        font = next((f for f in (self.ctx.font(s.find("a:latin", NS))
                                 for s in srcs)
                     if f and not is_symbol_font(f)), "")
        href, jump = "", -1
        if rpr is not None:
            hl = rpr.find("a:hlinkClick", NS)
            if hl is not None:
                href, jump = self._href(hl)
        out = {"t": text,
               "sizePct": self.ctx.sz(round(_int(sz, 0) * scale))
               if sz else 0.0,
               "b": b == "1", "i": i == "1",
               "u": bool(u) and u != "none",
               "strike": bool(strike) and strike != "noStrike",
               "color": "" if ink else color, "font": font}
        # a highlighter mark behind the run
        if rpr is not None:
            hl_el = rpr.find("a:highlight", NS)
            if hl_el is not None:
                hl_c, _a, _i = self.ctx.color(hl_el)
                if hl_c:
                    out["hl"] = hl_c
            self._mark(rpr, out)
        # character spacing, outline, shadow and glow; a gradient, an
        # underline of its own kind and capitals
        fx = self._run_fx(srcs, _int(sz, 1800))
        if grad:
            fx["tgr"] = grad
        if out["u"]:
            line = self._underline(srcs, u, str(out["color"]))
            if line:
                fx["tul"] = line
        cap = _first_attr(srcs, "", "cap")
        if cap in ("small", "all"):
            fx["tcs"] = cap
        if fx:
            out["fx"] = fx
        if _handout(rpr):                   # blank in handouts
            out["hh"] = 1
        # a raised or lowered run (m², CO₂) keeps its baseline
        if baseline > 0:
            out["sup"] = True
        elif baseline < 0:
            out["sub"] = True
        if alpha < 1:
            out["op"] = round(alpha, 3)
        if href:
            out["href"] = href
        elif jump >= 0:
            out["jump"] = jump          # text that jumps to a slide
        return out

    def _mark(self, rpr: ET.Element, out: dict) -> None:
        """The style of a highlight our own writer kept (pptx.js's
        ``wordsExt``), as ``hs``, if PowerPoint still shows the colour it was
        written in. What stood in for it there goes: a line under or through
        the words, and the colour they were given to be read on it."""
        raw, shown, ink = _jv_mark(rpr)
        if not raw:
            return
        now = out.get("hl", "")
        line = rpr.find("a:uFill/a:solidFill", NS)
        if line is not None:
            now = self.ctx.color(line)[0]
        if shown and now.lstrip("#").lower() != shown.lower():
            return
        out["hs"] = raw
        out.pop("hl", None)
        if line is not None:
            out["u"] = False
        elif not now:
            out["strike"] = False
        if ink and out["color"].lower() == ink.lower():
            out["color"] = ""

    def _ink_grad(self, gf: ET.Element | None) -> tuple[dict | None, str]:
        """A gradient on words as the deck's ``tgr``, {a, s}: its angle and
        two to six colours with their places. One that goes out from a point
        has no angle, so that is None and the first of its colours."""
        g = _grad_of(self.ctx, gf, kept=False) if gf is not None else None
        if g is None:
            return None, ""
        if g["type"] != "linear":
            return None, g["a"][:7]
        st = g["stops"]
        if len(st) > 6:
            st = [st[round(i * (len(st) - 1) / 5)] for i in range(6)]
        return {"a": g["ang"],
                "s": [[round(q["o"] * 100, 1), q["c"]] for q in st]}, ""

    def _underline(self, srcs: list[ET.Element], u: str,
                   color: str) -> dict | None:
        """A line under words as the deck's ``tul``, {k, c}, or None for the
        plain one in the words' own colour."""
        out = {"k": _ul_kind(u)}
        for s in srcs:
            if s.find("a:uFillTx", NS) is not None:
                break
            fill = s.find("a:uFill/a:solidFill", NS)
            if fill is not None:
                c = _alpha_col(*self.ctx.color(fill)[:2])
                if c and c.lower() != color.lower():
                    out["c"] = c
                break
        return out if out["k"] != "single" or "c" in out else None

    def _run_fx(self, srcs: list[ET.Element], sz: int) -> dict:
        """A run's effects in the deck's terms: ``chs``, character spacing
        in em of its size; ``tol`` {w, c}, ``tsh`` {ang, d, b, a, c} and
        ``tgl`` {b, a, c}, with sizes in 1/720 of the page's height. Outline
        and effects are read from the first source that says any (an empty
        effect list says none)."""
        out: dict[str, Any] = {}
        unit = self.ctx.unit
        spc = _int(_first_attr(srcs, "", "spc"), 0)
        if spc and sz > 0:
            em = round(max(-0.5, min(2.0, spc / sz)), 3)
            if abs(em) >= 0.0005:
                out["chs"] = em
        ln = _first(srcs, "a:ln")
        if ln is not None:
            fill = ln.find("a:solidFill", NS)
            if fill is not None:
                col = _alpha_col(*self.ctx.color(fill)[:2])
                w = unit(_int(ln.get("w"), 9525), 40.0)
                if col and w > 0:
                    out["tol"] = {"w": w, "c": col}
        eff = _first(srcs, "a:effectLst")
        if eff is not None:
            sh = eff.find("a:outerShdw", NS)
            if sh is not None:
                col, alpha, _ink = self.ctx.color(sh)
                got: dict[str, Any] = {
                    "ang": round(_int(sh.get("dir"), 0) / 60000, 1) % 360,
                    "d": unit(_int(sh.get("dist"))),
                    "b": unit(_int(sh.get("blurRad"))),
                    "a": round(max(0.0, min(1.0, alpha)), 2)}
                if col and col.lower() not in ("#000", "#000000"):
                    got["c"] = col
                out["tsh"] = got
            gl = _glow_of(self.ctx, eff)
            if gl:
                out["tgl"] = gl
        return out

    def _href(self, hl: ET.Element) -> tuple[str, int]:
        """A link on words: (web address, -1), or ("", slide index) for a
        jump to another slide of this deck, or ("", -1)."""
        rid = hl.get(f"{{{_R}}}id")
        if not rid:
            return "", -1
        got = self.ctx.pkg.rels(self.slide_part).get(rid)
        if not got:
            return "", -1
        if "hlinksldjump" in (hl.get("action") or "") and not got[2]:
            if got[1] in self.slide_parts:
                return "", self.slide_parts.index(got[1])
            return "", -1
        if not got[2]:
            return "", -1
        url = got[1]
        ok = re.match(r"^(https?://|mailto:)", url, re.I)
        return (url if ok else ""), -1


#: how a paragraph lines up, as the deck says it
_ALIGNED = {"l": "left", "ctr": "center", "r": "right", "just": "justify"}


def _tbl_lines(sides: dict[tuple[int, int], str], merges: list[list[int]],
               nr: int, nc: int) -> str:
    """Which lines a table draws, as the editor's sets of them (tableLines,
    21-table-columns.js): "h" those across, "v" those down, "box" only round
    it, "ends" the top, the bottom and some between; "" for all of them.
    `sides` is the lines of each cell, some of the letters "lrtb"."""
    span = {(r, c): (rs, cs) for r, c, rs, cs in merges}
    across: set[int] = set()
    down: set[int] = set()
    for (r, c), s in sides.items():
        rs, cs = span.get((r, c), (1, 1))
        across.update([r] if "t" in s else [], [r + rs] if "b" in s else [])
        down.update([c] if "l" in s else [], [c + cs] if "r" in s else [])
    in_h = len([r for r in across if 0 < r < nr])
    if any(0 < c < nc for c in down):
        return "" if in_h else "v"
    if in_h and in_h == nr - 1:
        return "h" if nc > 1 or not down else ""
    if in_h or not down:
        return "ends"
    return "box" if across else "v"


def _box_grad(runs: list[dict]) -> dict | None:
    """The gradient a box's words have, where more than half of them wear it
    and the rest have a colour or a highlight of their own instead, as the
    deck draws a box with one."""
    tally: dict[str, int] = {}
    found: dict[str, dict] = {}
    for r in runs:
        g = r.get("fx", {}).get("tgr")
        if not g and not (r["color"] or r.get("hl") or r.get("hs")):
            return None
        key = json.dumps(g) if g else ""
        tally[key] = tally.get(key, 0) + len(r["t"])
        if g:
            found[key] = g
    if len(found) != 1:
        return None
    key = next(iter(found))
    return found[key] if 2 * tally[key] > sum(tally.values()) else None


def _ul_kind(u: str) -> str:
    """One of PowerPoint's underlines as the nearest the deck draws (TFX_UL,
    20b-text-effects.js)."""
    if u.startswith(("wavy", "dotted")):
        return "wavy" if u[0] == "w" else "dotted"
    if "ash" in u:                      # dash, dashLong, dotDash, dotDotDash
        return "dashed"
    return {"dbl": "double", "heavy": "thick"}.get(u, "single")


def _alpha_col(col: str, alpha: float) -> str:
    """A colour with its opacity in it, as the deck says one."""
    if not col or alpha >= 1 or not re.fullmatch(r"#[0-9a-fA-F]{6}", col):
        return col
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {round(alpha, 2)})"


def _anchor(bp: ET.Element | None, chain_shapes: list) -> str:
    cands = [bp] + [s.find("./p:txBody/a:bodyPr", NS)
                    for s in chain_shapes if s is not None]
    for c in cands:
        if c is not None and c.get("anchor"):
            return {"t": "t", "ctr": "ctr", "b": "b"}.get(
                c.get("anchor") or "", "t")
    return ""


#: The extension Junoview's own writer (assets/js/pptx.js, ``handoutExt``)
#: puts on an object or text that a handout leaves blank. PowerPoint reads
#: past it and keeps it.
_JV_EXT = "{7B1C2E54-9D2A-4E0B-8C57-4A6F0C1142A1}"


def _jv_kids(el: ET.Element | None, tag: str) -> list[ET.Element]:
    """What our own writer keeps in an extension of ``el``, by its name."""
    return [kid for ext in (el.findall("a:extLst/a:ext", NS) if (
                el is not None) else ()) if ext.get("uri") == _JV_EXT
            for kid in ext if _local(kid.tag) == tag]


def _handout(el: ET.Element | None) -> str:
    """What a handout shows of an object (its ``p:cNvPr``) or of words (their
    ``a:rPr``): "box", "out" or "words", and "" for all of it."""
    for kid in _jv_kids(el, "handout"):
        how = kid.get("hide")
        if how in ("box", "out", "words"):
            return str(how)
    return ""


def _jv_mark(rpr: ET.Element) -> tuple[str, str, str]:
    """The style of a highlight our own writer kept with a run (the JSON
    of the deck's ``data-hs``), the colour it gave PowerPoint to show, and
    the colour the words have on it."""
    for kid in _jv_kids(rpr, "mark"):
        raw = kid.get("d") or ""
        if not 0 < len(raw) <= 400:
            continue
        try:
            ink = json.loads(raw).get("i")
        except (ValueError, AttributeError):
            continue
        return raw, kid.get("as") or "", str(ink or "")
    return "", "", ""


def _jv_look(ppr: ET.Element | None) -> dict | None:
    """A point's own look as our own writer kept it (pptx.js ``paraExt``),
    while its marker and margins are still those it was written with. The
    editor checks each part (PARA_LOOK)."""
    for kid in _jv_kids(ppr, "para"):
        assert ppr is not None
        num, mark = ppr.find("a:buAutoNum", NS), ppr.find("a:buChar", NS)
        now = num.get("type") if num is not None else (
            mark.get("char") if mark is not None else "")
        raw = kid.get("d") or ""
        if len(raw) > 400 or kid.get("as") != (
                f"{ppr.get('marL')}|{ppr.get('indent')}|{now}"):
            continue
        try:
            look = json.loads(raw)
        except ValueError:
            continue
        if isinstance(look, dict):
            wz = look.get("wz")
            if not isinstance(wz, (int, float)) or not 0.3 <= wz <= 3:
                look.pop("wz", None)
            return look
    return None


def _jv_code(el: ET.Element | None) -> dict:
    """A code box of ours (``{"jvcode": {...}}``, what pptx.js's
    ``objExt`` kept of it) or a walkthrough step box (``{"jvstep": 1}``),
    from an object's ``p:cNvPr``; else ``{}``."""
    for kid in _jv_kids(el, "code"):
        if kid.get("step"):
            return {"jvstep": 1}
        raw = kid.get("d") or ""
        if len(raw) > 400_000:
            return {}
        try:
            d = json.loads(raw)
        except ValueError:
            return {}
        if (isinstance(d, dict) and d.get("k") == "code"
                and isinstance(d.get("text"), str)):
            return {"jvcode": d}
    return {}


def _link_of(ctx: _Ctx, slide_part: str, cnvpr: ET.Element | None,
             slide_parts: list[str]) -> dict | None:
    """A click action on a whole shape: a web link or a slide jump."""
    if cnvpr is None:
        return None
    hl = cnvpr.find("a:hlinkClick", NS)
    if hl is None:
        return None
    rid = hl.get(f"{{{_R}}}id")
    action = hl.get("action") or ""
    rel = ctx.pkg.rels(slide_part).get(rid or "")
    if "hlinksldjump" in action and rel and not rel[2]:
        if rel[1] in slide_parts:
            return {"to": "slide", "si": slide_parts.index(rel[1])}
        return None
    if rel and rel[2] and re.match(r"^(https?://|mailto:)", rel[1], re.I):
        return {"to": "url", "href": rel[1]}
    return None


# ---------------------------------------------------------------------------
# fills and lines
# ---------------------------------------------------------------------------

def _fill_of(ctx: _Ctx, sppr: ET.Element | None,
             style: ET.Element | None, *,
             kept: bool = True) -> tuple[str, dict | None, float]:
    """(solid hex, gradient, alpha) of a shape's own fill, else its
    theme style's. '' and None mean no fill. ``kept`` is False where only
    a gradient's first colour is used (see ``_grad_of``)."""
    if sppr is not None:
        for ch in sppr:
            t = _local(ch.tag)
            if t == "noFill":
                return "", None, 1.0
            if t == "solidFill":
                col, alpha, _ = ctx.color(ch)
                return col, None, alpha
            if t == "gradFill":
                return "", _grad_of(ctx, ch, kept=kept), 1.0
            if t == "blipFill":   # read by _SlideReader._paint
                return "", None, 1.0
            if t == "pattFill":
                fg = ch.find("a:fgClr", NS)
                col, alpha, _ = ctx.color(fg)
                return col, None, alpha
    if style is not None:
        ref = style.find("a:fillRef", NS)
        if ref is not None and _int(ref.get("idx")) > 0:
            col, alpha, _ = ctx.color(ref)
            return col, None, alpha
    return "", None, 1.0


def _grad_of(ctx: _Ctx, gf: ET.Element, *,
             kept: bool = True) -> dict | None:
    """A gradFill as the deck's ``grad``: every stop in order, each with
    its own opacity, the angle and a radial gradient's centre.

    ``a:lin ang`` is clockwise from "to the right" with y pointing down,
    which is the deck's own convention and what the writer emits, so it is
    used as it is. A stop's alpha rides in 8-digit hex (#rrggbbaa), which
    the writer reads back. A rectangular or path gradient arrives as a
    circle about the same centre. Where the gradient is not kept (``kept``
    false: an outline or a slide background) only its first colour is
    used, so nothing arrives as a circle there.
    """
    found: list[tuple[float, str]] = []
    for gs in gf.findall("./a:gsLst/a:gs", NS):
        col, alpha, _ = ctx.color(gs)
        if col:
            c = col if alpha >= 0.999 else col + f"{round(alpha * 255):02x}"
            found.append((round(_int(gs.get("pos")) / 100000, 3), c))
    if len(found) < 2:
        return None
    found.sort(key=lambda s: s[0])
    stops = [{"o": o, "c": c} for o, c in found]
    lin = gf.find("a:lin", NS)
    path = gf.find("a:path", NS)
    if path is not None:
        if kept and (path.get("path") or "") in ("rect", "shape"):
            ctx.tally.add("gradpath")
        g: dict[str, Any] = {"type": "radial", "stops": stops,
                             "a": stops[0]["c"], "b": stops[-1]["c"]}
        ftr = path.find("a:fillToRect", NS)
        if ftr is not None:
            le, t, r, b = (_int(ftr.get(k)) for k in ("l", "t", "r", "b"))
            cx = max(0.0, min(100.0, round((le + 100000 - r) / 2000, 1)))
            cy = max(0.0, min(100.0, round((t + 100000 - b) / 2000, 1)))
            if cx != 50:
                g["cx"] = cx
            if cy != 50:
                g["cy"] = cy
        return g
    ang = (_int(lin.get("ang")) / 60000 if lin is not None else 0) % 360
    ang = round(ang, 1) % 360
    return {"type": "linear", "ang": ang, "stops": stops,
            "a": stops[0]["c"], "b": stops[-1]["c"]}


def _line_of(ctx: _Ctx, sppr: ET.Element | None,
             style: ET.Element | None) -> dict | None:
    """{color, swPct, dash, head, tail, hsz, alpha} of the outline, or
    None when there is none."""
    ln = sppr.find("a:ln", NS) if sppr is not None else None
    if ln is not None:
        if ln.find("a:noFill", NS) is not None:
            return None
        fill = ln.find("a:solidFill", NS)
        col, alpha = "", 1.0
        if fill is not None:
            col, alpha, _ = ctx.color(fill)
        elif ln.find("a:gradFill", NS) is not None:
            g = _grad_of(ctx, ln.find("a:gradFill", NS),  # type: ignore[arg-type]
                         kept=False)
            # the first colour, as before 62C -- a stop's
            # opacity rides in 8-digit hex, which an outline's colour is not
            col = g["a"][:7] if g else ""
        if not col and style is not None:
            ref = style.find("a:lnRef", NS)
            if ref is not None and _int(ref.get("idx")) > 0:
                col, alpha, _ = ctx.color(ref)
        if not col and fill is None and ln.get("w") is None and (
                style is None or style.find("a:lnRef", NS) is None):
            return None
        w = _int(ln.get("w"), EMU_PER_PT * 3 // 4)
        pd = ln.find("a:prstDash", NS)
        dash = _DASHES.get(pd.get("val") or "solid", "solid") if (
            pd is not None) else "solid"
        head = ln.find("a:headEnd", NS)
        tail = ln.find("a:tailEnd", NS)
        return {"color": col or "#000000", "swPct": ctx.sw(w), "dash": dash,
                "start": _HEADS.get((head.get("type") if head is not None
                                     else "none") or "none", "none"),
                "end": _HEADS.get((tail.get("type") if tail is not None
                                   else "none") or "none", "none"),
                "hsz": _head_size(tail if tail is not None else head),
                "alpha": alpha}
    if style is not None:
        ref = style.find("a:lnRef", NS)
        idx = _int(ref.get("idx")) if ref is not None else 0
        if idx > 0:
            col, alpha, _ = ctx.color(ref)
            w = ctx.theme.lines[idx - 1] if idx - 1 < len(
                ctx.theme.lines) else EMU_PER_PT
            return {"color": col or "#000000", "swPct": ctx.sw(w),
                    "dash": "solid", "start": "none", "end": "none",
                    "hsz": "md", "alpha": alpha}
    return None


def _head_size(end: ET.Element | None) -> str:
    if end is None:
        return "md"
    return {"sm": "sm", "med": "md", "lg": "lg"}.get(end.get("w") or "med",
                                                     "md")


# ---------------------------------------------------------------------------
# one slide
# ---------------------------------------------------------------------------

#: how a PowerPoint transition moves -> the side its new slide comes from,
#: which is what the deck keeps
_TRANS_SIDE = {"l": "r", "r": "l", "u": "b", "d": "t",
               "lu": "rb", "ld": "rt", "ru": "lb", "rd": "lt"}
#: the direction a kind has when it names none, here and in PowerPoint
_TRANS_OWN = {"push": ("r", "l"), "wipe": ("l", "l"), "cover": ("r", "l"),
              "uncover": ("r", "l")}


def _trans_kind(k: str, way: str, orient: str, black: bool) -> str:
    """A PowerPoint transition element as the deck's own transition (a
    kind, and ``:`` and its direction when that is not the kind's own), or
    "" when the deck has none like it."""
    if k == "fade":
        return "black" if black else "fade"
    if k == "zoom":
        return "zoom"
    if k == "split":
        d = ("v" if orient == "vert" else "h") + ("i" if way == "in" else "o")
        return "split" if d == "vo" else f"split:{d}"
    base = {"strips": "wipe", "pull": "uncover"}.get(k, k)
    if base not in _TRANS_OWN:
        return ""
    own, theirs = _TRANS_OWN[base]
    side = _TRANS_SIDE.get(way or ("lu" if k == "strips" else theirs), own)
    if base == "push" and len(side) == 2:
        side = own
    return base if side == own else f"{base}:{side}"


def _photo_note(data: bytes) -> tuple[int, str, int]:
    """Where a JPEG keeps its note of which way up it is (the EXIF
    orientation), the order of its two bytes, and the note: 3, 6 and 8 are
    a half turn and a quarter turn either way. ``(0, "", 1)`` with none."""
    order: Any = "big"

    def num(at: int, n: int) -> int:
        return int.from_bytes(data[at:at + n], order)
    i = 2
    while data[:2] == b"\xff\xd8" and data[i:i + 1] == b"\xff":
        kind = data[i + 1:i + 2]
        if kind in (b"\xda", b"\xd9", b""):
            break
        if kind == b"\xe1" and data[i + 4:i + 8] == b"Exif":
            o = i + 10
            order = "little" if data[o:o + 1] == b"I" else "big"
            d = o + num(o + 4, 4)
            for e in range(d + 2, d + 2 + 12 * min(num(d, 2), 400), 12):
                if num(e, 2) == 0x0112 and e + 10 <= len(data):
                    return e + 8, order, num(e + 8, 2)
            break
        i += 1 if kind == b"\xff" else 2 + int.from_bytes(
            data[i + 2:i + 4], "big")
    return 0, "", 1


#: the quarter turns, clockwise, a photo's note asks for
_PHOTO_TURN = {3: 180, 6: 90, 8: 270}


def _pic_size(uri: str, no: int = 100) -> tuple[int, int]:
    """A picture's size in pixels as a browser shows it, read from its
    first bytes (PNG, GIF, BMP or JPEG); ``no`` by ``no`` for anything
    else."""
    m = re.match(r"data:[^,;]*;base64,", uri)
    if not m:
        return no, no
    try:
        head = base64.b64decode(uri[m.end():m.end() + 400000])
    except (ValueError, TypeError):
        return no, no
    w = h = 0
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) > 24:
        w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(
            head[20:24], "big")
    elif head[:4] == b"GIF8" and len(head) > 10:
        w, h = int.from_bytes(head[6:8], "little"), int.from_bytes(
            head[8:10], "little")
    elif head[:2] == b"BM" and len(head) > 26:
        w, h = int.from_bytes(head[18:22], "little"), abs(int.from_bytes(
            head[22:26], "little", signed=True))
    elif head[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(head) and head[i] == 0xFF:
            mark = head[i + 1]
            if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
                h = int.from_bytes(head[i + 5:i + 7], "big")
                w = int.from_bytes(head[i + 7:i + 9], "big")
                break
            i += 1 if mark == 0xFF else 2 + int.from_bytes(
                head[i + 2:i + 4], "big")
        if _photo_note(head)[2] in (5, 6, 7, 8):       # lying on its side
            w, h = h, w
    return (w, h) if 0 < w <= 30000 and 0 < h <= 30000 else (no, no)


class _SlideReader:
    def __init__(self, pkg: _Pkg, part: str, master: _Master,
                 layout: _Layout, ctx: _Ctx, slide_parts: list[str],
                 lost: _Tally) -> None:
        self.pkg = pkg
        self.part = part
        self.master = master
        self.layout = layout
        self.ctx = ctx
        self.slide_parts = slide_parts
        self.lost = lost
        self.items: list[dict] = []
        self.spids: dict[int, list[int]] = {}      # cNvPr id -> item idxs
        self.groups: dict[int, str] = {}           # a group's number -> name
        self.num = False                           # it shows its number
        self.in_group = False
        # the seconds its clicks take when they have times, and the wait
        # between them
        self.timed: float = 0
        self.advb: float = 0
        self.text = _TextReader(ctx, master, layout, part, slide_parts)
        # reading a master or layout for its furniture (the band, the logo,
        # the rule) and none of its placeholders, which only mark where a
        # slide's own text goes
        self.decor = False

    # -- the tree -----------------------------------------------------------

    def read(self, root: ET.Element) -> dict:
        tree = root.find("./p:cSld/p:spTree", NS)
        if tree is not None:
            self._walk(tree, _Xf())
        bg = self._bg(root.find("./p:cSld/p:bg", NS))
        trans = self._trans(root)
        tdur = self._trans_dur(root) if trans else 0.0
        # inside mc:AlternateContent when an effect is 2010's (a path with a
        # Bounce end): the choice written for it
        timing = root.find("./p:timing", NS)
        if timing is None:
            timing = root.find(f"./{{{_MC}}}AlternateContent/{{{_MC}}}Choice"
                               "/p:timing", NS)
        self._timing(timing)
        name = ""
        csld = root.find("./p:cSld", NS)
        if csld is not None:
            name = csld.get("name") or ""
        out: dict[str, Any] = {"bg": bg, "items": self.items,
                               "trans": trans, "notes": self._notes(),
                               "name": name}
        if self.groups:
            out["groups"] = self.groups
        if self.num:
            out["num"] = True
        if tdur:
            out["tdur"] = tdur
        out.update(self._advance(root))
        return out

    def _advance(self, root: ET.Element) -> dict:
        """PowerPoint's Advance Slide After (``advTm``, in ms from the
        slide's start) as the editor's ``adv``, seconds from the slide's
        last click; the waits of a slide whose clicks have times come off
        it. On Mouse Click unticked (``advClick="0"``) is ``advc``."""
        out: dict[str, Any] = {}
        if self.advb:
            out["advb"] = self.advb
        for el in root.iter():
            if _local(el.tag) != "transition":
                continue
            if el.get("advClick") in ("0", "false"):
                out["advc"] = 1
            tm = el.get("advTm")
            if tm is not None and tm.isdigit():
                s = max(0.1, round(int(tm) / 1000 - self.timed, 1))
                s = min(3600.0, s)
                out["adv"] = int(s) if s == int(s) else s
            break
        return out

    def _trans_dur(self, root: ET.Element) -> float:
        """A transition's exact length (PowerPoint 2010's p14:dur, in ms)
        in seconds, or 0 for the kind's default."""
        for el in root.iter():
            if _local(el.tag) == "transition":
                for k, v in el.attrib.items():
                    if k.endswith("}dur") or k == "dur":
                        ms = _int(v, 0)
                        if ms > 0:
                            return round(ms / 1000, 2)
        return 0.0

    def _walk(self, tree: ET.Element, xf: _Xf) -> None:
        for el in tree:
            t = _local(el.tag)
            if t == "AlternateContent":
                fb = el.find("mc:Fallback", {"mc": (
                    "http://schemas.openxmlformats.org/markup-"
                    "compatibility/2006")})
                # one of PowerPoint 2016's charts is in the Choice, with a
                # picture of it (or an ordinary chart) to fall back on: use
                # the chart itself when it is a kind this reads
                if self._chart_ex_choice(el, xf):
                    continue
                # a box with an equation in it is in the Choice too
                ch = el.find(f"{{{_MC}}}Choice")
                if ch is not None and ch.find(f".//{{{_A14}}}m") is not None:
                    self._walk(ch, xf)
                    continue
                pick = fb if fb is not None else (
                    el[0] if len(el) else None)
                if pick is not None:
                    self._walk(pick, xf)
            elif t == "grpSp":
                g = _xfrm(el.find("./p:grpSpPr/a:xfrm", NS))
                child = xf
                if g and g["chext"] != (0, 0):
                    child = xf.child((g["x"], g["y"]), (g["w"], g["h"]),
                                     g["choff"], g["chext"])
                at, outer = len(self.items), not self.in_group
                self.in_group = True
                self._walk(el, child)
                if g:
                    self._turn(at, xf, g)
                if outer:
                    self.in_group = False
                    self._grouped(el, at)
            elif t == "sp":
                self._sp(el, xf)
            elif t == "pic":
                self._pic(el, xf)
            elif t == "cxnSp":
                self._cxn(el, xf)
            elif t == "graphicFrame":
                self._frame(el, xf)

    def _turn(self, at: int, xf: _Xf, g: dict) -> None:
        """What a group holds, mirrored and turned as the group is: each
        about the group's middle, and by as much itself."""
        rot, fh, fv = g["rot"], g["flipH"], g["flipV"]
        if not (rot or fh or fv):
            return
        ctx = self.ctx
        cx, cy = xf.pt(g["x"] + g["w"] / 2, g["y"] + g["h"] / 2)
        cos, sin = math.cos(math.radians(rot)), math.sin(math.radians(rot))

        def move(x: float, y: float) -> list[float]:
            dx, dy = x / 100 * ctx.w - cx, y / 100 * ctx.h - cy
            dx, dy = -dx if fh else dx, -dy if fv else dy
            return [ctx.px(cx + dx * cos - dy * sin),
                    ctx.py(cy + dx * sin + dy * cos)]
        for it in self.items[at:]:
            if it["t"] == "line":
                x1, y1, x2, y2 = (it[k] for k in ("x1", "y1", "x2", "y2"))
                if it.get("bend") and rot % 90:
                    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                    it["mid"] = ([[x1, my], [x2, my]] if it["bend"] == "v"
                                 else [[mx, y1], [mx, y2]])
                    it["sharp"] = 1
                    del it["bend"]
                elif it.get("bend") and rot % 180:
                    it["bend"] = "h" if it["bend"] == "v" else "v"
                it["x1"], it["y1"] = move(x1, y1)
                it["x2"], it["y2"] = move(x2, y2)
                if it.get("mid"):
                    it["mid"] = [move(*q) for q in it["mid"]]
                continue
            x, y = move(it["x"] + it["w"] / 2, it["y"] + it["h"] / 2)
            it["x"] = round(x - it["w"] / 2, 3)
            it["y"] = round(y - it["h"] / 2, 3)
            own = it.pop("rot", 0)
            own = round(((-own if fh != fv else own) + rot) % 360, 2)
            if own:
                it["rot"] = own
            for k, on in (("flipH", fh), ("flipV", fv)):
                if on and not it.pop(k, 0):
                    it[k] = 1

    def _grouped(self, el: ET.Element, at: int) -> None:
        """A group's objects, marked as one (the editor has no groups in
        groups: the outermost is the group)."""
        if self.decor or len(self.items) - at < 2:
            return
        n = len(self.groups) + 1
        cnv = el.find("./p:nvGrpSpPr/p:cNvPr", NS)
        name = (cnv.get("name") or "") if cnv is not None else ""
        # PowerPoint numbers a group nobody named
        self.groups[n] = "" if re.fullmatch(r"Group \d+", name) else name
        for it in self.items[at:]:
            it["grp"] = n

    def _push(self, el: ET.Element, item: dict,
              eff: ET.Element | None = None) -> None:
        """An object onto the slide, with what it says of itself. ``eff`` is
        its effects where they are not in a ``p:spPr``."""
        cnv = el.find("./*/p:cNvPr", NS)
        spid = _int(cnv.get("id")) if cnv is not None else 0
        if cnv is not None and cnv.get("name") and "name" not in item:
            item["name"] = cnv.get("name")
        if cnv is not None and cnv.get("hidden") == "1":
            self.lost.add("hiddenobj")
            return
        link = _link_of(self.ctx, self.part, cnv, self.slide_parts)
        if link:
            item["link"] = link
        how = _handout(cnv)                 # hidden in handouts
        if how:
            item["hoh"] = how
        if item.get("t") == "text":
            item.update(_jv_code(cnv))      # a code box of ours
            if item.get("name") in _EDGE_NAMES:
                item["edge"] = _EDGE_NAMES[item["name"]]
        if eff is None:
            eff = el.find("./p:spPr/a:effectLst", NS)
        item.update(_effects_of(self.ctx, eff, item))
        self.spids.setdefault(spid, []).append(len(self.items))
        self.items.append(item)
        self.pkg.items += 1
        if len(self.items) > ITEM_CAP or self.pkg.items > ITEMS_CAP:
            raise ValueError("refused: this file holds far more objects than "
                             "a deck could")

    # -- shapes ---------------------------------------------------------------

    def _geo(self, el: ET.Element, xf: _Xf, ph: tuple[str, str] | None,
             ) -> tuple[dict | None, list]:
        """The box, from the shape or inherited; and the placeholder
        chain (layout shape, master shape) the text styles read."""
        chain: list = []
        if ph:
            typ, idx = ph
            ls = self.layout.slots.find(typ, idx)
            ms = self.master.slots.find(typ, idx)
            chain = [ls, ms]
        g = _xfrm(el.find("./p:spPr/a:xfrm", NS))
        if g is None:
            g = _xfrm(el.find("./p:xfrm", NS))
        if g is None:
            for c in chain:
                if c is not None:
                    g = _xfrm(c.find("./p:spPr/a:xfrm", NS))
                    if g is not None:
                        break
        if g is None:
            return None, chain
        return _box(self.ctx, xf, g), chain

    def _sp(self, el: ET.Element, xf: _Xf) -> None:
        ph = _ph(el)
        kind = "other"
        if ph and self.decor:
            return
        if ph:
            kind = _PH_KIND.get(ph[0], "body")
            if kind == "furniture":
                self._edge_words(el, xf, ph)
                return
        box, chain = self._geo(el, xf, ph)
        if box is None:
            return
        sppr = el.find("p:spPr", NS)
        style = el.find("p:style", NS)
        geom = sppr.find("a:prstGeom", NS) if sppr is not None else None
        prst = (geom.get("prst") or "rect") if geom is not None else ""
        cust = sppr.find("a:custGeom", NS) if sppr is not None else None
        fill, grad, falpha = _fill_of(self.ctx, sppr, style)
        # a picture or pattern fill; the colour is what is left without it
        paint, solid = self._paint(sppr)
        if paint:
            fill, falpha = fill or "#888888", solid
        line = _line_of(self.ctx, sppr, style)
        cnvsp = el.find("./p:nvSpPr/p:cNvSpPr", NS)
        txbox = cnvsp is not None and cnvsp.get("txBox") == "1"
        text = self.text.read(el, kind, chain)
        rings: list = []
        if cust is not None:
            own = _xfrm(el.find("./p:spPr/a:xfrm", NS)) or {
                "x": 0, "y": 0, "w": 1, "h": 1, "rot": 0, "flipH": False,
                "flipV": False}
            strokes = _outline(cust, own)
            if fill or grad:
                rings = [s["pts"] for s in strokes
                         if s["filled"] and len(s["pts"]) > 2]
            # no inside to fill: a drawing. A filled one is a shape with an
            # outline of its own, on the way every other shape takes
            if not rings:
                self._freeform(el, box, strokes, line, own, xf)
                if text:
                    self._text_item(el, box, text, kind, ph, "", "ctr", True)
                return
        if prst in _LINE_GEOMS:
            self._line_item(el, box, xf, line, prst)
            return
        shape, near = _shape_id(prst) if prst else (
            "free" if rings else "rect", "")
        if near:
            self.lost.add("shape", f"{prst} as {near}")
        adj = _adjusts(geom) if not near else {}
        # a filled plain rectangle with words is one text box on that
        # ground (below); with none it is still a filled rectangle -- the
        # band across a template's top was dropped as if it were empty
        visible = bool(line) or bool(grad) or (
            bool(fill) and (shape != "rect" or line or not text))
        # a text box is one here too, with its border, corners and gradient
        boxy = txbox and prst in ("rect", "roundRect")
        # text in a shape is the shape's own text, one object
        if text and ph is None and not boxy and (
                shape != "rect" or line or grad or (paint and not txbox)):
            self._text_item(el, box, text, kind, ph, "", "ctr", True, {
                "shape": shape, "adj": adj, "fill": fill, "grad": grad,
                "line": line, "bgop": round(falpha, 3), "fp": paint,
                "rings": rings})
            return
        if visible and not (text and boxy):
            item: dict[str, Any] = dict(box)
            # a gradient shape with no outline is edged in its
            # first stop's colour, as a solid one is in its fill -- it
            # arrived with a thin black edge
            item.update({"t": "rect", "shape": shape,
                         "color": (line or {}).get("color") or fill
                         or (grad["stops"][0]["c"][:7] if grad else "")
                         or "#000000",
                         "fill": fill, "grad": grad,
                         "swPct": (line or {}).get("swPct", 0),
                         "dash": (line or {}).get("dash", "solid")})
            if adj:
                item["adj"] = adj
            if rings:
                item["rings"] = rings
            if paint:
                item["fp"] = paint
            if not line:
                item["noline"] = 1
            if falpha < 1:
                # with a solid outline only the inside is see-through
                inside = paint or (line and line["alpha"] > falpha)
                item["bgop" if inside else "op"] = round(falpha, 3)
            self._push(el, item)
            if text:
                self._text_item(el, box, text, kind, ph, "", "ctr", True)
            return
        if text:
            painted = bool(fill) and not txbox
            more: dict[str, Any] = {}
            if paint:
                more["fp"] = paint
            if (fill or paint) and falpha < 1:
                more["bgop"] = round(falpha, 3)
            if boxy:
                if line:
                    more["line"] = line
                if grad:
                    more["grad"] = grad
                if prst == "roundRect":
                    more["rad"] = _corner_of(self.ctx, box, geom)
                if (line or grad or fill or paint) and not text.get("fit"):
                    more["keep"] = 1
            self._text_item(el, box, text, kind, ph, fill,
                            "ctr" if painted else ("t" if txbox else ""),
                            painted, more=more)

    def _edge_words(self, el: ET.Element, xf: _Xf, ph: tuple[str, str]) -> None:
        """A slide's footer, date or number. The words are read as a text
        box where they are, marked (``edge``) for ``_edges`` to make them the
        deck's own; the number is only noted. A date that writes itself is
        left."""
        if ph[0] == "sldNum":
            self.num = True
        if ph[0] not in ("ftr", "dt") or (
                el.find(".//a:fld", NS) is not None):
            return
        box, chain = self._geo(el, xf, ph)
        text = self.text.read(el, "other", chain)
        if box is None or not text:
            return
        self._text_item(el, box, text, "other", ph, "", "ctr", False)
        if ph[0] == "ftr":
            self.items[-1]["edge"] = "foot"

    def _text_item(self, el: ET.Element, box: dict, text: dict, kind: str,
                   ph: tuple[str, str] | None, bgc: str, anchor_default: str,
                   in_shape: bool, shape: dict | None = None,
                   more: dict | None = None) -> None:
        paras = text["paras"]
        runs = [r for p in paras for r in p["runs"] if r["t"].strip()]
        first = runs[0] if runs else {"sizePct": 0, "b": False, "i": False,
                                      "color": "", "font": ""}
        # a run's own size rides beside the box's (sized text), so a
        # mixed-size box loses nothing; a paragraph's level arrives with it
        # (and a point's own look can say how big its words are)
        look: dict = next((p.get("look", {}) for p in paras
                           if any(r is first for r in p["runs"])), {})
        size = first["sizePct"] / look.get("wz", 1) or (
            self.ctx.sz(4400) if kind == "title" else self.ctx.sz(1800))
        item: dict[str, Any] = dict(box)
        lines = []
        for p in paras:
            lines.append("".join(r["t"] for r in p["runs"]))
        # the box's colour is the one every run wears, or none, so a red
        # heading's black sub-points are not drawn red. (A gradient that
        # most of the words wear is the box's; on fewer it is their own.)
        grad = _box_grad(runs)
        # (...nor a point's whose own look says its colour)
        inks = [(r, p.get("look", {}).get("wc")) for p in paras
                for r in p["runs"] if r["t"].strip()]
        cols = {r["color"] for r, wc in inks
                if (grad or "tgr" not in r.get("fx", {}))
                and not (wc and r["color"] == wc)}
        fonts = [r["font"] for r in runs if r["font"]]
        item.update({
            "t": "text", "text": "\n".join(lines), "sizePct": size,
            "color": cols.pop() if len(cols) == 1 else "",
            "font": first["font"] or (fonts[0] if fonts else ""),
            "b": bool(runs) and all(r["b"] for r in runs),
            "i": bool(runs) and all(r["i"] for r in runs),
            "u": bool(runs) and all(r["u"] for r in runs) and len({
                str(r.get("fx", {}).get("tul")) for r in runs}) == 1,
            "strike": bool(runs) and all(r["strike"] for r in runs),
            "align": _box_align(paras, in_shape),
            "bullets": bool(paras) and all(p["bullet"] for p in paras
                                           if p["runs"]),
            "bgc": bgc, "paras": paras,
            "anchor": text["anchor"] or anchor_default,
            "ph": ph[0] if ph else "", "kind": kind})
        # ...and how see-through they are, when all are the same
        ops = {r.get("op", 1.0) for r in runs}
        if len(ops) == 1 and min(ops) < 1:
            item["txop"] = min(ops)
        # the effects every run has are the box's
        fxs = [r.get("fx", {}) for r in runs]
        if fxs:
            same = {k: v for k, v in fxs[0].items()
                    if all(f.get(k) == v for f in fxs)}
            if grad:
                same["tgr"] = grad
            if same:
                item["fx"] = same
        # the box's paragraph spacing, in em of its text as the editor keeps
        # it (the columns' gap below is measured the same way), and its line
        # spacing as PowerPoint's percent
        spc = _box_spacing(paras)
        spc_pt = (float(size) if isinstance(size, (int, float)) else 0.0
                  ) / 100 * self.ctx.hpt
        for src_key, em_key in (("spcBefPt", "befEm"), ("spcAftPt", "aftEm")):
            if src_key in spc:
                item[em_key] = round(spc[src_key] / max(spc_pt, 0.01), 3)
        # a percentage is of a LINE, which PowerPoint takes as 1.2 times
        # the size of the words
        for src_key, em_key in (("spcBefLn", "befEm"), ("spcAftLn", "aftEm")):
            if src_key in spc:
                item[em_key] = round(spc[src_key] * 1.2, 3)
        if "lnPct" in spc:
            item["lnPct"] = spc["lnPct"]
        elif "lnPt" in spc:
            item["lnEm"] = round(spc["lnPt"] / max(spc_pt, 0.01), 3)
        if in_shape:
            item["inShape"] = 1
        if text.get("fit") == "shrink":
            item["fit"] = "shrink"
        # the shape the text is in
        if shape:
            item["shape"] = shape["shape"]
            for k in ("adj", "fill", "grad", "line", "fp", "rings"):
                if shape.get(k):
                    item[k] = shape[k]
            if shape.get("bgop", 1) < 1:
                item["bgop"] = shape["bgop"]
            if text.get("fit") == "grow":
                item["fit"] = "grow"
        if text.get("warp"):
            item["warp"] = text["warp"]
        # the insets, whether the text wraps, and the tab stops
        if text.get("ins"):
            item["ins"] = text["ins"]
        if text.get("nowrap"):
            item["nowrap"] = 1
        tabs = [p.get("tabPct") for p in paras if p.get("tabPct")]
        if tabs:
            item["tabPct"] = tabs[0]
        # each level's margin, as the first paragraph at it says
        # (a list's paragraphs and plain ones at one level can differ --
        # "Parts" over a numbered list -- so the two are kept apart)
        mars: dict[str, float] = {}
        tmars: dict[str, float] = {}
        inds: dict[str, float] = {}
        for pa in paras:
            lv = str(pa.get("lvl", 0))
            # (a point that says where it is itself does not speak for its
            # level)
            if not any(r["t"].strip() for r in pa["runs"]) or (
                    {"li", "lg"} & set(pa.get("look", {}))):
                continue
            if "marPct" in pa:
                (mars if pa["bullet"] else tmars).setdefault(lv, pa["marPct"])
            if "indPct" in pa and pa["bullet"]:
                inds.setdefault(lv, pa["indPct"])
        if mars:
            item["mar"] = mars
        if tmars:
            item["tmar"] = tmars
        if inds:
            item["indent"] = inds
        # columns, their gap in em of the box's text
        if text.get("ncol", 1) > 1:
            item["ncol"] = text["ncol"]
            size_f = float(size) if isinstance(size, (int, float)) else 0.0
            size_pt = size_f / 100 * self.ctx.hpt
            item["colGapEm"] = round(text.get("colGapPt", 0.0)
                                     / max(size_pt, 0.01), 2)
        item.update(more or {})
        self._push(el, item)

    def _line_item(self, el: ET.Element, box: dict, xf: _Xf,
                   line: dict | None, prst: str) -> None:
        g = _xfrm(el.find("./p:spPr/a:xfrm", NS))
        if g is None:
            return
        at = _placer(g, xf, self.ctx)
        ln = line or {"color": "#000000", "swPct": self.ctx.sw(EMU_PER_PT),
                      "dash": "solid", "start": "none", "end": "none",
                      "hsz": "md", "alpha": 1.0}
        adj = _adjusts(el.find("./p:spPr/a:prstGeom", NS))
        elbow = prst.startswith("bentConnector")
        if (prst == "bentConnector3" and not g["rot"] % 90
                and adj.get("adj1", 50000) == 50000):
            # the editor's own elbow: out sideways first, or (lying on its
            # side in the file) up or down first
            item = self._line(ln, at(0, 0), at(1, 1), [])
            item["bend"] = "v" if g["rot"] % 180 else "h"
        else:
            item = self._line(ln, at(0, 0), at(1, 1),
                              [at(*q) for q in _route(prst, adj)], elbow)
        self._push(el, item)

    def _line(self, ln: dict, a: list[float], b: list[float],
              mid: list, sharp: bool = False) -> dict:
        """A line from a to b in the page's percent, by way of its
        corners."""
        item: dict[str, Any] = {
            "t": "line", "x1": a[0], "y1": a[1], "x2": b[0], "y2": b[1],
            "color": ln["color"], "swPct": ln["swPct"], "dash": ln["dash"],
            "head": ln["end"], "tail": ln["start"], "hsz": ln["hsz"]}
        if mid:
            item["mid"] = mid
            if sharp:
                item["sharp"] = 1
        if ln.get("alpha", 1.0) < 1:
            item["op"] = round(ln["alpha"], 3)
        return item

    def _cxn(self, el: ET.Element, xf: _Xf) -> None:
        box, _ = self._geo(el, xf, None)
        if box is None:
            return
        sppr = el.find("p:spPr", NS)
        geom = sppr.find("a:prstGeom", NS) if sppr is not None else None
        prst = (geom.get("prst") or "line") if geom is not None else "line"
        line = _line_of(self.ctx, sppr, el.find("p:style", NS))
        self._line_item(el, box, xf, line, prst)

    def _freeform(self, el: ET.Element, box: dict, strokes: list[dict],
                  line: dict | None, g: dict, xf: _Xf) -> None:
        """A freeform with nothing in it: a drawing, or a line with corners
        when it is one stroke with a head on it."""
        strokes = [s for s in strokes if len(s["pts"]) > 1]
        if not strokes or not line:
            return
        one = strokes[0]
        smooth = all(s["smooth"] for s in strokes)
        if (len(strokes) == 1 and not one["closed"] and len(one["ends"]) < 40
                and (line["start"] != "none" or line["end"] != "none")):
            at = _placer(g, xf, self.ctx)
            way = [at(*q) for q in one["ends"]]
            self._push(el, self._line(line, way[0], way[-1], way[1:-1],
                                      one["pts"] == one["ends"]))
            return
        ways = [(s["ends"] if smooth else s["pts"])
                + ([s["pts"][0]] if s["closed"] else []) for s in strokes]
        item: dict[str, Any] = dict(box)
        item.update({"t": "draw", "pts": ways[0], "color": line["color"],
                     "swPct": line["swPct"], "dash": line["dash"]})
        if len(ways) > 1:
            item["more"] = ways[1:]
        if line["alpha"] < 1:
            item["op"] = round(line["alpha"], 3)
        # straight lines between the points, as PowerPoint drew them (a
        # pen stroke is drawn as a curve through its points)
        if not smooth:
            item["sharp"] = 1
        self._push(el, item)

    # -- pictures -------------------------------------------------------------

    def _pic(self, el: ET.Element, xf: _Xf) -> None:
        ph = _ph(el)
        if ph and self.decor:
            return
        box, _ = self._geo(el, xf, ph)
        if box is None:
            return
        nvpr = el.find("./p:nvPicPr/p:nvPr", NS)
        clip = None
        if nvpr is not None:
            vf = nvpr.find("a:videoFile", NS)
            af = nvpr.find("a:audioFile", NS)
            mel = vf if vf is not None else af
            if mel is not None:
                clip = self._clip(mel, af is not None)
        blip = el.find("./p:blipFill/a:blip", NS)
        if blip is None:
            return
        rid = blip.get(f"{{{_R}}}embed")
        if not rid:
            if blip.get(f"{{{_R}}}link"):
                self.lost.add("piclink")
            return
        src = self._media(rid)
        if not src and not clip:
            return
        item: dict[str, Any] = dict(box)
        if clip:
            # a clip the browser can play travels whole: its bytes, its
            # poster and which of the two it is
            item.update({"t": "video", "src": clip["src"],
                         "mime": clip["mime"], "poster": src,
                         "audio": clip["audio"], "clipName": clip["name"]})
        else:
            item.update({"t": "image", "src": src})
        cnv = el.find("./p:nvPicPr/p:cNvPr", NS)
        if cnv is not None and cnv.get("descr"):
            item["alt"] = cnv.get("descr")
        crop = el.find("./p:blipFill/a:srcRect", NS)
        if crop is not None:
            c = {k: round(_int(crop.get(k)) / 1000, 2)
                 for k in ("l", "t", "r", "b")}
            if any(c.values()):
                item["crop"] = c
        if item["t"] == "image":
            self._photo(item, rid)
            w, h = _pic_size(item["src"], 0)
            tall, wide = w * item["h"] * self.ctx.h, h * item["w"] * self.ctx.w
            if "crop" not in item and w and abs(tall - wide) > 0.015 * wide:
                item["stretch"] = 1             # drawn in another shape
        # Crop to Shape. A rounded rectangle that says how round has corners
        # of its own.
        sppr = el.find("p:spPr", NS)
        geom = sppr.find("a:prstGeom", NS) if sppr is not None else None
        prst = (geom.get("prst") or "rect") if geom is not None else "rect"
        if prst == "roundRect" and (_adjusts(geom) or clip):
            item["rad"] = _corner_of(self.ctx, box, geom)
        elif prst != "rect" and item["t"] == "image":
            shape = _CROP_SHAPE.get(prst)
            if shape:
                item.setdefault("crop", {})["shape"] = shape
            else:
                self.lost.add("picshape", prst)
        # its border, where its colour is said (a weight alone draws none)
        if sppr is not None and sppr.find("a:ln/a:solidFill", NS) is not None:
            item["line"] = _line_of(self.ctx, sppr, None)
        am = blip.find("a:alphaModFix", NS)
        if am is not None:
            item["op"] = round(_int(am.get("amt"), 100000) / 100000, 3)
        # brightness, contrast and greyscale, the blip's draw-time effects,
        # as the deck's settings (pfx). A 2010 correction (a14:imgLayer in
        # the blip's extLst, holding a14:imgEffect) is not read as a
        # setting: PowerPoint saves the blip already redrawn with it, so
        # reading the effect too would apply it twice.
        pfx: dict[str, Any] = {}
        # PowerPoint's recolour, and its transparent colour
        duo = blip.find("a:duotone", NS)
        if duo is not None:
            two = []
            for one in duo:
                holder = ET.Element("c")
                holder.append(one)
                two.append(self.ctx.color(holder)[0])
            if len(two) == 2 and all(two):
                pfx["du"] = two
        chg = blip.find("a:clrChange", NS)
        if chg is not None:
            src_c = self.ctx.color(chg.find("a:clrFrom", NS))[0]
            if src_c and self.ctx.color(chg.find("a:clrTo", NS))[1] == 0:
                pfx["tc"] = src_c
        lum = blip.find("a:lum", NS)
        if lum is not None:
            bright = round(_int(lum.get("bright"), 0) / 1000)
            contrast = round(_int(lum.get("contrast"), 0) / 1000)
            if bright:
                pfx["b"] = max(-100, min(100, bright))
            if contrast:
                pfx["c"] = max(-100, min(100, contrast))
        if blip.find("a:grayscl", NS) is not None:
            pfx["g"] = 1
        if pfx:
            item["pfx"] = pfx
        # the draw-time effects the deck does not draw, named
        for fx in blip:
            kind = fx.tag.rpartition("}")[2]
            word = _EFFECT_WORDS.get(kind)
            if (kind == "duotone" and "du" in pfx) or (
                    kind == "clrChange" and "tc" in pfx):
                continue
            if word and fx.tag.startswith(f"{{{_A}}}"):
                self.lost.add("piceffect", word)
        self._push(el, item)

    def _photo(self, item: dict, rid: str) -> None:
        """A photo from a phone, which PowerPoint turns the frame of by
        what the photo's own note asks for. A browser follows the note, so
        with both the same turn the photo keeps its note and its frame is
        not turned. (_media has taken the note off the picture.)"""
        tgt = self.pkg.rels(self.part)[rid][1]
        turn = self.pkg.photos.get(tgt, 0)
        if (not turn or round(item.get("rot") or 0) % 360 != turn
                or item.get("flipH") or item.get("flipV")):
            return
        if tgt + "#" not in self.pkg.uris:
            self.pkg.uris[tgt + "#"] = "data:image/jpeg;base64," + (
                base64.b64encode(self.pkg.read(tgt)).decode("ascii"))
        item["src"] = self.pkg.uris[tgt + "#"]
        del item["rot"]
        if turn != 180:
            w, h = item["w"], item["h"]
            k = self.ctx.w / self.ctx.h
            item.update({"x": item["x"] + (w - h / k) / 2, "w": h / k,
                         "y": item["y"] + (h - w * k) / 2, "h": w * k})
        c = item.get("crop")
        if c:
            # the photo's left side, as it is kept, is its top when upright
            item["crop"] = dict(zip({90: "trbl", 180: "rblt",
                                     270: "bltr"}[turn],
                                    (c[k] for k in "ltrb"), strict=True))

    def _clip(self, el: ET.Element, audio: bool) -> dict | None:
        """The bytes of a video or audio clip, or None with the reason
        counted. Held to the containers a browser plays, checked by their
        heads where they have one."""
        rid = el.get(f"{{{_R}}}link") or el.get(f"{{{_R}}}embed")
        rel = self.pkg.rels(self.part).get(rid or "")
        if not rel:
            self.lost.add("media")
            return None
        typ, tgt, ext = rel
        if ext or not self.pkg.has(tgt):
            self.lost.add("medialink")
            return None
        suffix = posixpath.splitext(tgt)[1].lower()
        mime = _CLIP_MIME.get(suffix)
        if not mime:
            self.lost.add("mediafmt", suffix.lstrip(".") or "unknown")
            return None
        data = self.pkg.read(tgt)
        ok = True
        if suffix in (".mp4", ".m4v", ".m4a"):
            ok = data[4:8] == b"ftyp"
        elif suffix in (".webm", ".weba"):
            ok = data.startswith(b"\x1a\x45\xdf\xa3")
        elif suffix == ".wav":
            ok = data.startswith(b"RIFF")
        elif suffix in (".ogg", ".oga", ".ogv"):
            ok = data.startswith(b"OggS")
        elif suffix == ".mp3":
            ok = data.startswith(b"ID3") or data[:1] == b"\xff"
        if not ok:
            self.lost.add("mediafmt", suffix.lstrip("."))
            return None
        return {"src": f"data:{mime};base64,"
                       + base64.b64encode(data).decode("ascii"),
                "mime": mime, "audio": audio,
                "name": posixpath.basename(tgt)}

    def _paint(self, pr: ET.Element | None) -> tuple[dict | None, float]:
        """A picture or pattern that fills something, as the deck's ``fp``,
        and how solid it is; None when the fill is something else."""
        for ch in pr if pr is not None else ():
            t = _local(ch.tag)
            if t in ("noFill", "solidFill", "gradFill", "grpFill"):
                return None, 1.0
            if t == "pattFill":
                fg, al, _ = self.ctx.color(ch.find("a:fgClr", NS))
                bg = self.ctx.color(ch.find("a:bgClr", NS))[0]
                return {"k": "pat", "p": ch.get("prst") or "pct50",
                        "f": fg or "#000000", "b": bg or "#ffffff"}, al
            if t != "blipFill":
                continue
            blip = ch.find("a:blip", NS)
            rid = blip.get(f"{{{_R}}}embed") if blip is not None else ""
            src = self._media(rid) if rid else ""
            if not src or blip is None:
                self.lost.add("picfill")
                return None, 1.0
            w, h = _pic_size(src)
            fp: dict[str, Any] = {"k": "pic", "src": src, "w": w, "h": h}
            am = blip.find("a:alphaModFix", NS)
            al = _int(am.get("amt"), 100000) / 100000 if am is not None else 1
            tile = ch.find("a:tile", NS)
            if tile is not None:
                s = _int(tile.get("sx"), 100000) / 1000
                fp["t"] = 1
                # (as the writer scales it: by the page's height)
                fp["s"] = round(s / (self.ctx.hpt / 540))
                for k, at, px in (("x", "tx", w), ("y", "ty", h)):
                    step = px * 9525 * s / 100
                    fp[k] = round((_int(tile.get(at)) / step) * 100) if (
                        step) else 0
                    while abs(fp[k]) > 100:
                        fp[k] -= 100 if fp[k] > 0 else -100
                return fp, al
            rc = ch.find("a:srcRect", NS)
            for k, a, b in (("x", "l", "r"), ("y", "t", "b")):
                p, q = (_int(rc.get(a)) if rc is not None else 0,
                        _int(rc.get(b)) if rc is not None else 0)
                if p > 0 or q > 0:
                    fp[k] = round((max(0, p) / (max(0, p) + max(0, q)) - 0.5)
                                  * 200)
            return fp, al
        return None, 1.0

    def _media(self, rid: str) -> str:
        rel = self.pkg.rels(self.part).get(rid)
        if not rel:
            return ""
        typ, tgt, ext = rel
        if ext:
            self.lost.add("piclink")
            return ""
        suffix = posixpath.splitext(tgt)[1].lower()
        if suffix in _METAFILES:
            self.lost.add("metafile")
            return ""
        mime = IMG_MIME.get(suffix)
        if not mime:
            self.lost.add("picfmt", suffix.lstrip(".") or "unknown")
            return ""
        if not self.pkg.has(tgt):
            self.lost.add("piclink")
            return ""
        if tgt in self.pkg.uris:
            return self.pkg.uris[tgt]
        data = self.pkg.read(tgt)
        if len(data) > EMBED_CAP:
            self.lost.add("picbig")
            return ""
        heads = _MAGIC.get(mime)
        if heads and not any(data.startswith(h) for h in heads):
            self.lost.add("picbad")
            return ""
        if mime == "image/svg+xml":
            try:
                if (b"\0" in data or b"<!DOCTYPE" in data
                        or b"<!ENTITY" in data):
                    raise ValueError("DOCTYPE")
                # is it XML: asked without a tree being made of it
                ps = ET.XMLParser(target=_NoTree())
                ps.feed(data)
                ps.close()
            except (ET.ParseError, ValueError):
                self.lost.add("picbad")
                return ""
        if mime == "image/jpeg":
            # drawn as it is kept, as Office does
            at, order, note = _photo_note(data)
            if note != 1:
                self.pkg.photos[tgt] = _PHOTO_TURN.get(note, 0)
                data = data[:at] + (b"\1\0" if order == "little"
                                    else b"\0\1") + data[at + 2:]
        uri = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
        self.pkg.uris[tgt] = uri
        return uri

    # -- graphic frames: tables, charts, SmartArt, OLE ------------------------

    def _frame(self, el: ET.Element, xf: _Xf) -> None:
        ph = _ph(el)
        if ph and self.decor:
            return
        box, _ = self._geo(el, xf, ph)
        if box is None:
            return
        gd = el.find("./a:graphic/a:graphicData", NS)
        if gd is None:
            return
        uri = gd.get("uri") or ""
        if uri.endswith("/table"):
            tbl = gd.find("a:tbl", NS)
            if tbl is not None:
                self._table(el, box, tbl)
        elif uri.endswith("/chart"):
            ch = gd.find("c:chart", NS)
            rid = ch.get(f"{{{_R}}}id") if ch is not None else None
            part = self.pkg.target(self.part, rid)
            if part:
                self._chart(el, box, part)
        elif uri.endswith("/diagram"):
            self._smartart(el, box, gd)
        elif "ole" in uri.lower() or uri.endswith("/presentationml/2006/ole"):
            self.lost.add("ole")
        else:
            self.lost.add("ole")

    # The table's style. PowerPoint draws a table through a named style
    # (Medium Style 2 - Accent 1 by default): a header row in the accent
    # with white bold text, banded rows in tints of it, white rules between
    # cells. None of that is on the cells themselves. The style's parts are
    # laid over each other in PowerPoint's order; a cell's own fill and a
    # run's own colour still win.
    _TBL_ORDER = ("wholeTbl", "band1V", "band2V", "band1H", "band2H",
                  "lastCol", "firstCol", "lastRow", "firstRow")

    def _tbl_style(self, pr: ET.Element | None) -> ET.Element | None:
        if pr is not None and pr.find("a:tableStyle", NS) is not None:
            return pr.find("a:tableStyle", NS)
        if not self.pkg.has("ppt/tableStyles.xml"):
            return None
        root = self.pkg.xml("ppt/tableStyles.xml")
        if root is None:
            return None
        sid_el = pr.find("a:tableStyleId", NS) if pr is not None else None
        sid = ((sid_el.text or "").strip() if sid_el is not None
               else (root.get("def") or ""))
        for st in root.findall("a:tblStyle", NS):
            if st.get("styleId") == sid:
                return st
        return None

    def _tbl_part(self, el: ET.Element | None) -> dict:
        """One part of a table style: {fill, ink, b}, only what it says."""
        out: dict = {}
        if el is None:
            return out
        tx = el.find("a:tcTxStyle", NS)
        if tx is not None:
            col = self.ctx.color(tx)[0]
            if col:
                out["ink"] = col
            if tx.get("b") in ("on", "1"):
                out["b"] = True
            elif tx.get("b") in ("off", "0"):
                out["b"] = False
        tcs = el.find("a:tcStyle", NS)
        if tcs is not None:
            fill = tcs.find("a:fill", NS)
            if fill is not None:
                if fill.find("a:noFill", NS) is not None:
                    out["fill"] = ""
                sf = fill.find("a:solidFill", NS)
                if sf is not None:
                    out["fill"] = self.ctx.color(sf)[0]
            ref = tcs.find("a:fillRef", NS)
            if ref is not None and "fill" not in out:
                out["fill"] = self.ctx.color(ref)[0]
        return out

    def _tbl_look(self, pr: ET.Element | None, nr: int, nc: int
                  ) -> tuple[list[list[dict]], dict]:
        """Each cell's {fill, ink, b} under the table's style, and the
        rule between cells {color, swPct} (or {none})."""
        st = self._tbl_style(pr)
        cells = [[{"fill": "", "ink": "", "b": False} for _ in range(nc)]
                 for _ in range(nr)]
        rule: dict = {}
        if st is None:
            return cells, rule
        on = {k: pr is not None and pr.get(k) == "1"
              for k in ("firstRow", "lastRow", "firstCol", "lastCol",
                        "bandRow", "bandCol")}
        parts = {_local(ch.tag): ch for ch in st}
        looks = {n: self._tbl_part(parts.get(n)) for n in self._TBL_ORDER}
        r0 = 1 if on["firstRow"] else 0
        c0 = 1 if on["firstCol"] else 0
        for ri in range(nr):
            for ci in range(nc):
                names = ["wholeTbl"]
                if on["bandCol"]:
                    names.append("band1V" if (ci - c0) % 2 == 0
                                 else "band2V")
                if on["bandRow"]:
                    names.append("band1H" if (ri - r0) % 2 == 0
                                 else "band2H")
                if on["lastCol"] and ci == nc - 1:
                    names.append("lastCol")
                if on["firstCol"] and ci == 0:
                    names.append("firstCol")
                if on["lastRow"] and ri == nr - 1:
                    names.append("lastRow")
                if on["firstRow"] and ri == 0:
                    names.append("firstRow")
                for n in names:
                    cells[ri][ci].update(looks[n])
        whole = parts.get("wholeTbl")
        bdr = whole.find("./a:tcStyle/a:tcBdr", NS) if (
            whole is not None) else None
        if bdr is not None:
            for side in ("insideH", "insideV", "left", "top"):
                ln = bdr.find(f"a:{side}/a:ln", NS)
                if ln is None:
                    continue
                if ln.find("a:noFill", NS) is not None:
                    rule = {"none": True}
                    break
                sf = ln.find("a:solidFill", NS)
                col = self.ctx.color(sf)[0] if sf is not None else ""
                if col:
                    rule = {"color": col, "swPct": self.ctx.sw(
                        _int(ln.get("w"), 12700))}
                    break
        return cells, rule

    def _table(self, el: ET.Element, box: dict, tbl: ET.Element) -> None:
        pr = tbl.find("a:tblPr", NS)
        widths = [_int(gc.get("w")) for gc in tbl.findall(
            "./a:tblGrid/a:gridCol", NS)]
        rows: list[list[str]] = []
        size, color = 0.0, ""
        # merged cells come in as regions ([row, col, rows, cols]), and a
        # cell's own fill as one, rather than being split into single cells.
        # Cells are placed by grid position: a gridSpan cell's neighbours
        # are written as hMerge cells by PowerPoint, but a writer that leaves
        # them out still gets its row padded to the grid.
        merges: list[list[int]] = []
        fills: list[list[str]] = []
        cell_fps: dict[str, dict] = {}   # picture and pattern fills
        # the table's text colour is that of a plain body cell. A styled
        # header, first column or cell with its own fill carries its look's
        # ink (the page colour on an accent header), and using that for the
        # whole table would make the body unreadable. Those are the fallback
        # only.
        head = pr is not None and pr.get("firstRow") == "1"
        first_col = pr is not None and pr.get("firstCol") == "1"
        fb_size, fb_color = 0.0, ""
        # what each cell's text says for itself (a run's own colour and
        # weight), and the cell margins
        own_ink: dict[tuple[int, int], str] = {}
        own_b: dict[tuple[int, int], bool] = {}
        faces: list[str] = []
        # how the words of each column's cells, and of the header's, line up
        aligned: dict[int, set[str]] = {}
        mar: list[int] = []
        # each cell's own rules ("none" for a rule of no colour), for a table
        # with no PowerPoint style (one of ours)
        cell_rules: list = []
        # which sides of each cell have one, {(row, col): "lrtb"}, for a
        # table that draws only some, and where the words sit in a cell
        cell_sides: dict[tuple[int, int], str] = {}
        # how heavy the line over each row is (and the one under the last)
        over: dict[int, int] = {}
        anchors: list[str] = []
        for ri, tr in enumerate(tbl.findall("a:tr", NS)):
            row: list[str] = []
            frow: list[str] = []
            span_end = 0
            for tc in tr.findall("a:tc", NS):
                hm = tc.get("hMerge") == "1"
                vm = tc.get("vMerge") == "1"
                if not hm:
                    # a writer that omitted the hMerge cells of a span
                    while len(row) < span_end:
                        row.append("")
                        frow.append("")
                if hm or vm:
                    row.append("")
                    frow.append("")
                    if not hm:
                        span_end = len(row) - 1 + _int(tc.get("gridSpan"), 1)
                    continue
                text = self.text.read(tc, "other", [],
                                      tc.find("a:txBody", NS))
                tcpr = tc.find("a:tcPr", NS)
                sf = tcpr.find("a:solidFill", NS) if tcpr is not None else None
                cell_fp = self._paint(tcpr)[0]   # picture or pattern fill
                if not mar:
                    mar = [_int(tcpr.get(k) if tcpr is not None else None, d)
                           for k, d in (("marL", 91440), ("marT", 45720),
                                        ("marR", 91440), ("marB", 45720))]
                anchors.append((tcpr.get("anchor") or "t") if (
                    tcpr is not None) else "t")
                sides = cell_sides.setdefault((len(rows), len(row)), "")
                gs = max(1, _int(tc.get("gridSpan"), 1))
                rs = max(1, _int(tc.get("rowSpan"), 1))
                for side in ("lnL", "lnR", "lnT", "lnB"):
                    ln = tcpr.find(f"a:{side}", NS) if (
                        tcpr is not None) else None
                    if ln is None:
                        continue
                    lsf = ln.find("a:solidFill", NS)
                    lcol = self.ctx.color(lsf)[0] if lsf is not None else ""
                    if ln.find("a:noFill", NS) is not None or not lcol:
                        cell_rules.append("none")
                    else:
                        wide = _int(ln.get("w"), 12700)
                        cell_rules.append((lcol, wide))
                        sides += side[2].lower()
                        if side in ("lnT", "lnB"):
                            at = len(rows) + (rs if side == "lnB" else 0)
                            over[at] = max(over.get(at, 0), wide)
                cell_sides[(len(rows), len(row))] = sides
                rf = tc.find("./a:txBody/a:p/a:r/a:rPr/a:solidFill", NS)
                if rf is not None:
                    own_ink[(len(rows), len(row))] = self.ctx.color(rf)[0]
                rb = tc.find("./a:txBody/a:p/a:r/a:rPr[@b]", NS)
                if rb is not None:
                    own_b[(len(rows), len(row))] = rb.get("b") == "1"
                cell = ""
                if text:
                    cell = "\n".join("".join(r["t"] for r in p["runs"])
                                     for p in text["paras"])
                    runs = [r for p in text["paras"] for r in p["runs"]
                            if r["t"].strip()]
                    faces.extend(r["font"] for r in runs)
                    if runs:
                        ppr = tc.find("./a:txBody/a:p/a:pPr", NS)
                        aligned.setdefault(
                            -1 if head and ri == 0 else len(row), set()).add(
                            _ALIGNED.get((ppr.get("algn") if ppr is not None
                                          else None) or "l", "left"))
                    plain = (sf is None and not (head and ri == 0)
                             and not (first_col and not row))
                    if runs and plain:
                        if not size and runs[0]["sizePct"]:
                            size = runs[0]["sizePct"]
                        if not color:
                            color = runs[0]["color"]
                    elif runs:
                        if not fb_size and runs[0]["sizePct"]:
                            fb_size = runs[0]["sizePct"]
                        if not fb_color:
                            fb_color = runs[0]["color"]
                if gs > 1 or rs > 1:
                    merges.append([len(rows), len(row), rs, gs])
                if cell_fp:
                    cell_fps["p" + str(len(cell_fps) + 1)] = cell_fp
                    frow.append("fp:p" + str(len(cell_fps)))
                else:
                    frow.append(self.ctx.color(sf)[0] if sf is not None
                                else "")
                row.append(cell)
                span_end = len(row) - 1 + gs
            while len(row) < span_end:
                row.append("")
                frow.append("")
            if row:
                rows.append(row)
                fills.append(frow)
        if not rows:
            return
        size = size or fb_size
        color = color or fb_color
        n = max(len(r) for r in rows)
        rows = [r + [""] * (n - len(r)) for r in rows]
        fills = [f + [""] * (n - len(f)) for f in fills]
        total = sum(widths) or 1
        cols = [round(w / total * 100, 2) for w in widths] if (
            len(widths) == n) else []
        looks, rule = self._tbl_look(pr, len(rows), n)
        inks = [["" for _ in range(n)] for _ in rows]
        bolds = [[0 for _ in range(n)] for _ in rows]
        styled = any(c["fill"] or c["ink"] for r in looks for c in r)
        odd = False
        # a table with no PowerPoint style (one of ours) keeps each cell's
        # own text colour too, not the first cell's for all
        mine = not styled and bool(own_ink)
        for ri in range(len(rows)):
            for ci in range(n):
                lk = looks[ri][ci]
                if not fills[ri][ci] and lk["fill"]:
                    fills[ri][ci] = lk["fill"]
                inks[ri][ci] = own_ink.get((ri, ci)) or lk["ink"]
                # (a header and a first column are bold as they come)
                due = (head and ri == 0) or (first_col and ci == 0)
                b = own_b.get((ri, ci), lk["b"]) if rows[ri][ci] else due
                bolds[ri][ci] = int(b)
                odd = odd or b != due
        if styled or mine:
            # the table's colour is its body's words; a cell that differs
            # carries its own (the commonest, the first of a tie by name)
            body = [inks[ri][ci] for ri in range(1 if head else 0, len(rows))
                    for ci in range(n) if inks[ri][ci]]
            if body:
                color = max(sorted(set(body)), key=body.count)
        item: dict[str, Any] = dict(box)
        item.update({"t": "table", "rows": rows, "cols": cols,
                     "thead": (pr.get("firstRow") == "1") if pr is not None
                     else False,
                     "grid": 1, "sizePct": size or self.ctx.sz(1400),
                     "color": color})
        # its typeface, where that is not the one of the whole deck
        face = max(sorted(set(faces)), key=faces.count) if faces else ""
        if face and face != self.ctx.theme.minor:
            item["font"] = face
        if merges:
            item["merge"] = merges
        if any(c for f in fills for c in f):
            item["fills"] = fills
            if cell_fps:
                item["fps"] = cell_fps
        if (styled or mine) and any(
                inks[ri][ci] and inks[ri][ci] != color
                for ri in range(len(rows)) for ci in range(n)):
            item["inks"] = [[c if c != color else "" for c in r]
                            for r in inks]
        heavy = False
        if not styled and cell_rules:
            # the cells' own rules: none, or the commonest colour (the
            # table's own text colour is not a colour of its own)
            drawn = [r for r in cell_rules if r != "none"]
            if not drawn:
                item["grid"] = 0
            else:
                lc = max(sorted({r[0] for r in drawn}),
                         key=lambda c: sum(r[0] == c for r in drawn))
                if lc != color:
                    item["line"] = lc
                wides = [r[1] for r in drawn if r[0] == lc]
                own = max(sorted(set(wides)), key=wides.count)
                lines = _tbl_lines(cell_sides, merges, len(rows), n)
                if lines:
                    item["lines"] = lines
                    ends = max(over.get(0, 0), over.get(len(rows), 0))
                    if lines == "ends" and ends:   # they are heavier
                        own = round(ends / 1.6)
                item["swPct"] = self.ctx.sw(own)
                heavy = len(rows) > 1 and over.get(1, 0) >= 2 * own
        elif not styled and (pr is None
                             or pr.find("a:tableStyleId", NS) is None):
            # no style and no rules: PowerPoint draws none
            item["grid"] = 0
        if odd or (styled and any(b for r in bolds for b in r)):
            item["bolds"] = bolds
        if aligned:
            every = set().union(*aligned.values())
            if len(every) == 1 and every != {"left"}:
                item["align"] = every.pop()
            else:
                item["aligns"] = [
                    min(aligned[ci]) if len(aligned.get(ci, ())) == 1 else ""
                    for ci in range(n)]
        if styled:
            if rule.get("none"):
                item["grid"] = 0
            elif rule.get("color"):
                item["line"] = rule["color"]
                item["swPct"] = rule["swPct"]
        if mar:
            item["ins"] = [round(v / self.ctx.h * 100, 3) for v in mar]
        sit = max(sorted(set(anchors)), key=anchors.count) if anchors else ""
        if sit in ("ctr", "b"):
            item["va"] = "m" if sit == "ctr" else "b"
        # no fill in the header, and a heavier line under it or no line at
        # all: the style that says so (tableLook, 21-table-columns.js)
        if head and not any(fills[0]) and (heavy or not item["grid"]):
            item["tstyle"] = "lines"
        if pr is not None and pr.get("firstCol") == "1":
            item["first"] = 1
        self._push(el, item, pr.find("a:effectLst", NS) if (
            pr is not None) else None)

    def _chart(self, el: ET.Element, box: dict, part: str) -> None:
        root = self.pkg.xml(part)
        if root is None:
            return
        plot = root.find("./c:chart/c:plotArea", NS)
        if plot is None:
            return
        kinds = {"barChart": "bar", "bar3DChart": "bar", "lineChart": "line",
                 "line3DChart": "line", "scatterChart": "scatter",
                 "pieChart": "pie", "pie3DChart": "pie",
                 "doughnutChart": "doughnut", "areaChart": "area",
                 "area3DChart": "area"}
        # which value axis sits on the right, and which axes carry a log
        # scale or a title; read once, then each group of series is placed
        # against the axes it names
        right: set[str] = set()
        ylog = False
        titles = {"b": "", "l": "", "r": ""}
        # bars across the page have their values along the bottom and their
        # categories down the side; titles go by what an axis names (xlab the
        # categories, ylab the values), not by its edge
        across = any(
            d.get("val") == "bar" for d in plot.findall("./*/c:barDir", NS))
        lims: dict[str, float] = {}
        xlog = rev = False
        vals_seen = 0
        for ax in plot:
            t = _local(ax.tag)
            if t not in ("valAx", "catAx", "dateAx"):
                continue
            aid = ax.find("c:axId", NS)
            pos = ax.find("c:axPos", NS)
            p = (pos.get("val") if pos is not None else "") or ""
            if across:
                # ...but for which side of the plot an axis is drawn on,
                # which says nothing about what it measures
                p = "l" if t == "valAx" else "b"
                if t == "valAx":
                    vals_seen += 1
                    if vals_seen > 1:
                        continue
                else:
                    o = ax.find("./c:scaling/c:orientation", NS)
                    rev = not (o is not None and o.get("val") == "maxMin")
            if t == "valAx" and p == "r" and aid is not None:
                right.add(aid.get("val") or "")
            log = ax.find("./c:scaling/c:logBase", NS) is not None
            if t == "valAx" and p == "l" and log:
                ylog = True
            if t == "valAx" and p in ("l", "r", "b"):
                if p == "b" and log:
                    xlog = True
                key = {"l": "y", "r": "y2", "b": "x"}[p]
                for end in ("min", "max"):
                    e = ax.find(f"./c:scaling/c:{end}", NS)
                    if e is not None and key + end not in lims:
                        lims[key + end] = _num(e.get("val") or "")
            ttl = _chart_text(ax.find("./c:title/c:tx", NS))
            if ttl and p in titles and not titles[p]:
                titles[p] = ttl
        ct = ""
        cats: list[str] = []
        series: list[dict] = []
        stack = ""
        labels = False
        hole = 0
        for node in plot:
            t = _local(node.tag)
            if not t.endswith("Chart"):
                continue
            if t not in kinds:
                # one group this cannot read is not the whole chart: count it
                # and read the rest (returning would discard the bars because
                # of a stray radar group beside them)
                self.lost.add("chartkind", t.replace("Chart", ""))
                continue
            kind = kinds[t]
            if kind == "bar" and across:
                kind = "hbar"
            if kind == "doughnut" and not hole:
                hs = node.find("c:holeSize", NS)
                hole = _int(hs.get("val"), 0) if hs is not None else 0
            # a bar group decides the kind even when a line group (the
            # line drawn over the bars) was written first
            if not ct or (kind == "bar" and ct == "line"):
                ct = kind
            grouping = node.find("c:grouping", NS)
            if (kind in ("bar", "hbar", "area") and grouping is not None
                    and not stack):
                g = grouping.get("val") or ""
                stack = ("pct" if g == "percentStacked"
                         else "std" if g == "stacked" else "")
            on_right = any((ax.get("val") or "") in right
                           for ax in node.findall("c:axId", NS))
            for ser in node.findall("c:ser", NS):
                name = _chart_text(ser.find("c:tx", NS)) or (
                    f"Series {len(series) + 1}")
                cat = ser.find("c:cat", NS)
                if cat is None:
                    cat = ser.find("c:xVal", NS)
                val = ser.find("c:val", NS)
                if val is None:
                    val = ser.find("c:yVal", NS)
                c = _chart_pts(cat)
                ys = _chart_pts(val)
                if not ys:
                    continue
                if len(c) > len(cats):
                    cats = c
                color = ""
                sppr = ser.find("c:spPr", NS)
                if sppr is not None:
                    fill = sppr.find("a:solidFill", NS)
                    if fill is None:
                        ln = sppr.find("a:ln", NS)
                        fill = (ln.find("a:solidFill", NS)
                                if ln is not None else None)
                    if fill is not None:
                        color = self.ctx.color(fill)[0]
                if not color:
                    # a series drawn as points alone (a scatter) says its
                    # colour on them
                    mk = ser.find("./c:marker/c:spPr/a:solidFill", NS)
                    if mk is not None:
                        color = self.ctx.color(mk)[0]
                se: dict[str, Any] = {"name": name,
                                      "ys": [None if v == "" and kind in (
                                          "line", "scatter") else _num(v)
                                          for v in ys]}
                if color:
                    se["color"] = color
                pts = self._chart_points(ser, len(ys), color)
                if pts:
                    se["pts"] = pts
                if on_right and not across:
                    se["axis"] = "y2"
                if ct == "bar" and kind == "line":
                    se["ct"] = "line"
                if ser.find("c:trendline", NS) is not None:
                    se["trend"] = "linear"
                eb = ser.find("c:errBars", NS)
                if eb is not None:
                    plus = _chart_pts(eb.find("c:plus", NS))
                    minus = _chart_pts(eb.find("c:minus", NS))
                    if plus:
                        se["err"] = [_num(v) for v in plus]
                        # this deck has one error per point, so an
                        # asymmetric bar cannot be carried whole; the
                        # up-bar is kept and the difference is said
                        if minus and minus != plus:
                            self.lost.add("asymerr")
                for path in ("./c:dLbls/c:showVal", "./c:dLbls/c:showPercent"):
                    dl = ser.find(path, NS)
                    if dl is not None and dl.get("val") == "1":
                        labels = True
                series.append(se)
        if not ct:
            return
        if not series:
            # the numbers may be in the workbook. A chart carries its values
            # twice, cached in the XML and in the .xlsx behind "Edit Data",
            # and a tool that strips the caches leaves only the second. The
            # grid is the one this exporter writes and PowerPoint expects:
            # names along row 1, categories down column A.
            cats, series = self._chart_book(part, root)
        if not series:
            self.lost.add("chartcache")
            return
        title = _chart_text(root.find("./c:chart/c:title/c:tx", NS))
        item: dict[str, Any] = dict(box)
        item.update({"t": "chart", "ct": ct, "cats": cats, "series": series,
                     "title": title,
                     "leg": root.find("./c:chart/c:legend", NS) is not None,
                     "stack": stack, "ylog": ylog, "labels": labels,
                     "xlab": titles["b"], "ylab": titles["l"],
                     "y2lab": titles["r"]})
        # where the legend stands, the axes' limits, the hole
        leg = root.find("./c:chart/c:legend", NS)
        if leg is not None:
            lp, ov = leg.find("c:legendPos", NS), leg.find("c:overlay", NS)
            over = ov is not None and ov.get("val") not in ("0", "false")
            item["legpos"] = _legend_place(
                (lp.get("val") if lp is not None else "") or "r", over)
        item.update(lims)
        if xlog and ct == "scatter":
            item["xlog"] = True
        if ct == "hbar" and rev:
            item["rev"] = True
        if ct == "doughnut" and hole:
            item["hole"] = hole
        rc = root.find("c:roundedCorners", NS)
        self._chart_look(el, item, root.find("c:spPr", NS), rc is not None
                         and rc.get("val") not in ("0", "false"))

    def _chart_look(self, el: ET.Element, item: dict,
                    sppr: ET.Element | None, rounded: bool = False) -> None:
        """A chart onto the slide with its border and effects. PowerPoint's
        rounded chart says nothing of how round."""
        if sppr is not None and sppr.find("a:ln/a:solidFill", NS) is not None:
            item["line"] = _line_of(self.ctx, sppr, None)
            if rounded:
                item["rad"] = 12
        self._push(el, item, sppr.find("a:effectLst", NS) if (
            sppr is not None) else None)

    def _chart_points(self, ser: ET.Element, n: int, own: str) -> list[str]:
        """What colour each bar, point or slice of a series says it is,
        '' for one that is the series' own; [] when none says."""
        out = [""] * n
        for pt in ser.findall("c:dPt", NS):
            at = pt.find("c:idx", NS)
            i = _int(at.get("val"), -1) if at is not None else -1
            for path in ("./c:spPr/a:solidFill",
                         "./c:marker/c:spPr/a:solidFill"):
                fill = pt.find(path, NS)
                if fill is not None and 0 <= i < n:
                    c = self.ctx.color(fill)[0]
                    if c and c != own:
                        out[i] = c
                    break
        return out if any(out) else []

    # -- PowerPoint 2016 charts ---------------------------------------------

    def _chart_ex_choice(self, alt: ET.Element, xf: _Xf) -> bool:
        """The chartex in an AlternateContent's Choice, if there is one this
        reads: a histogram, a box plot or a waterfall. Anything else (a
        treemap, a map, a funnel, a Pareto) is left to the Fallback."""
        for choice in alt:
            if _local(choice.tag) != "Choice":
                continue
            for fr in choice.findall("p:graphicFrame", NS):
                gd = fr.find("./a:graphic/a:graphicData", NS)
                if gd is None or gd.get("uri") != _CX:
                    continue
                ch = gd.find("cx:chart", NS)
                rid = ch.get(f"{{{_R}}}id") if ch is not None else None
                part = self.pkg.target(self.part, rid)
                ph = _ph(fr)
                if ph and self.decor:
                    return True
                box, _ = self._geo(fr, xf, ph)
                if part and box is not None and (
                        self._chart_ex(fr, box, part)):
                    return True
        return False

    def _chart_ex(self, el: ET.Element, box: dict, part: str) -> bool:
        root = self.pkg.xml(part)
        if root is None:
            return False
        region = root.find("./cx:chart/cx:plotArea/cx:plotAreaRegion", NS)
        if region is None:
            return False
        sers = [s for s in region.findall("cx:series", NS)
                if s.get("hidden") not in ("1", "true")]
        kinds = {s.get("layoutId") or "" for s in sers}
        kind = {"boxWhisker": "box", "waterfall": "waterfall",
                "clusteredColumn": "hist"}.get(
                    kinds.pop() if len(kinds) == 1 else "", "")
        if not kind or (kind == "hist" and any(
                s.find("./cx:layoutPr/cx:binning", NS) is None
                for s in sers)):
            return False
        data: dict[str, tuple[list[str], list[float | None]]] = {}
        for d in root.findall("./cx:chartData/cx:data", NS):
            data[d.get("id") or "0"] = _cx_dims(d)
        if not any(ys for _, ys in data.values()):
            # the numbers are in the sheet alone, as for a <c:chart>
            ext = root.find("./cx:chartData/cx:externalData", NS)
            data = self._chart_ex_book(part, ext, root)
        item: dict[str, Any] = dict(box)
        cats: list[str] = []
        series: list[dict] = []
        extra: dict[str, Any] = {}
        labels = False
        for n, s in enumerate(sers):
            did = s.find("cx:dataId", NS)
            got = data.get((did.get("val") if did is not None else "") or "0")
            if got is None or not any(v is not None for v in got[1]):
                continue
            c, ys = got
            tx = s.find("cx:tx", NS)
            name = ""
            if tx is not None:
                v = tx.find(".//cx:v", NS)
                name = (v.text or "") if v is not None else ""
                name = name or "".join(
                    t.text or "" for t in tx.iter(f"{{{_A}}}t"))
            name = name.strip() or f"Series {n + 1}"
            fill = s.find("./cx:spPr/a:solidFill", NS)
            color = self.ctx.color(fill)[0] if fill is not None else ""
            vis = s.find("./cx:dataLabels/cx:visibility", NS)
            if s.find("cx:dataLabels", NS) is not None and (
                    vis is None or vis.get("value") not in ("0", "false")):
                labels = True
            lay = s.find("cx:layoutPr", NS)
            if kind == "waterfall":
                if series:
                    continue
                tot = [0] * len(ys)
                for i in (lay.findall("./cx:subtotals/cx:idx", NS)
                          if lay is not None else []):
                    k = _int(i.get("val"), -1)
                    if 0 <= k < len(tot):
                        tot[k] = 1
                ys = _cx_totals(ys, tot)
                cats = c
                series.append({"name": name, "ys": ys, "tot": tot})
                wfc = self._cx_parts(s, ys, tot)
                if wfc:
                    extra["wfc"] = wfc
                continue
            if kind == "hist":
                b = lay.find("cx:binning", NS) if lay is not None else None
                for tag, key in (("binSize", "binw"), ("binCount", "bins")):
                    e = b.find(f"cx:{tag}", NS) if b is not None else None
                    # PowerPoint writes the number as an attribute and has
                    # written it as text
                    v2 = (e.get("val") or e.text or "") if (
                        e is not None) else ""
                    if _num(v2) > 0:
                        extra[key] = _num(v2)
                series.append({"name": name, "ys": ys, "color": color})
                continue
            mm = lay.find("cx:visibility", NS) if lay is not None else None
            if mm is not None and mm.get("meanMarker") in ("1", "true"):
                extra["mean"] = True
            # a box a group: by series, or -- a column of group names beside
            # a column of values -- by category, or by both
            groups: dict[str, list[float | None]] = {}
            for n2, y in enumerate(ys):
                groups.setdefault(
                    c[n2] if n2 < len(c) else "", []).append(y)
            for g, gy in groups.items():
                nm = name
                if len(groups) > 1:
                    nm = g if len(sers) == 1 else f"{g} {name}".strip()
                series.append({"name": nm, "ys": gy, "color": color,
                               "_g": g})
        if not series:
            return False
        if kind == "box" and len(sers) > 1:
            order = list(dict.fromkeys(s["_g"] for s in series))
            series.sort(key=lambda s: order.index(s["_g"]))
        for s2 in series:
            s2.pop("_g", None)
            if not s2.get("color"):
                s2.pop("color", None)
        if kind != "waterfall":
            most = max(len(s["ys"]) for s in series)
            cats = [str(i + 1) for i in range(most)]
        axes = {a.get("id") or "": a for a in root.findall(
            "./cx:chart/cx:plotArea/cx:axis", NS)}
        val_ax = next((a for a in axes.values()
                       if a.find("cx:valScaling", NS) is not None), None)
        cat_ax = next((a for a in axes.values()
                       if a.find("cx:catScaling", NS) is not None), None)
        if val_ax is not None:
            sc = val_ax.find("cx:valScaling", NS)
            for end in ("min", "max"):
                v3 = sc.get(end) if sc is not None else None
                if v3 not in (None, "", "auto"):
                    extra["y" + end] = _num(v3 or "")
        item.update({"t": "chart", "ct": kind, "cats": cats,
                     "series": series, "labels": labels, "stack": "",
                     "title": _cx_title(root.find("./cx:chart", NS)),
                     "xlab": _cx_title(cat_ax), "ylab": _cx_title(val_ax),
                     "y2lab": "", "ylog": False})
        leg = root.find("./cx:chart/cx:legend", NS)
        item["leg"] = leg is not None
        if leg is not None:
            item["legpos"] = _legend_place(
                leg.get("pos") or "r", leg.get("overlay") in ("1", "true"))
            # the groups of a box plot are named under their boxes here,
            # so the legend PowerPoint names them with is not asked for
            if kind == "box":
                item["leg"] = False
                item.pop("legpos")
        item.update(extra)
        self._chart_look(el, item, root.find("cx:spPr", NS))
        return True

    def _cx_parts(self, s: ET.Element, ys: list[float | None],
                  tot: list[int]) -> dict[str, str]:
        """A waterfall's colours, off the first point of each part."""
        out: dict[str, str] = {}
        for p in s.findall("cx:dataPt", NS):
            i = _int(p.get("idx"), -1)
            fill = p.find("./cx:spPr/a:solidFill", NS)
            if fill is None or not 0 <= i < len(ys):
                continue
            part = "tot" if tot[i] else (
                "down" if (ys[i] or 0) < 0 else "up")
            col = self.ctx.color(fill)[0]
            if col and part not in out:
                out[part] = col
        return out

    def _chart_ex_book(
            self, part: str, ext: ET.Element | None, root: ET.Element,
    ) -> dict[str, tuple[list[str], list[float | None]]]:
        """A chartex's numbers from the ranges of its own sheet."""
        rid = ext.get(f"{{{_R}}}id") if ext is not None else None
        tgt = self.pkg.target(part, rid)
        if not tgt or not self.pkg.has(tgt):
            return {}
        raw = self.pkg.read(tgt)
        if len(raw) > EMBED_CAP:
            return {}
        try:
            rows = sheet_rows(raw)
        except Exception:                      # noqa: BLE001 -- as above
            return {}
        out: dict[str, tuple[list[str], list[float | None]]] = {}
        for d in root.findall("./cx:chartData/cx:data", NS):
            cs = _sheet_range(rows, d.find("./cx:strDim/cx:f", NS))
            vs = _sheet_range(rows, d.find("./cx:numDim/cx:f", NS))
            out[d.get("id") or "0"] = (cs, [
                _num(v) if v.strip() else None for v in vs])
        return out

    def _chart_book(self, part: str,
                    root: ET.Element) -> tuple[list[str], list[dict]]:
        """The chart's embedded workbook, as (categories, series)."""
        ext = root.find("./c:externalData", NS)
        rid = ext.get(f"{{{_R}}}id") if ext is not None else None
        tgt = self.pkg.target(part, rid)
        if not tgt or not self.pkg.has(tgt):
            return [], []
        data = self.pkg.read(tgt)
        if len(data) > EMBED_CAP:
            return [], []
        try:
            rows = sheet_rows(data)
        except Exception:                      # noqa: BLE001 -- reported
            return [], []
        if len(rows) < 2 or len(rows[0]) < 2:
            return [], []
        heads = rows[0][1:]
        cats = [r[0] for r in rows[1:]]
        out: list[dict] = []
        for i, head in enumerate(heads):
            ys = [_num(r[i + 1]) if i + 1 < len(r) else 0.0
                  for r in rows[1:]]
            out.append({"name": head or f"Series {i + 1}", "ys": ys})
        return cats, out

    def _smartart(self, el: ET.Element, box: dict, gd: ET.Element) -> None:
        ids = gd.find("dgm:relIds", NS)
        part = self.pkg.target(self.part, ids.get(f"{{{_R}}}dm")
                               if ids is not None else None)
        root = self.pkg.xml(part) if part else None
        self.lost.add("smartart")
        if root is None:
            return
        lines = []
        for pt in root.iter(f"{{{_DGM}}}pt"):
            if (pt.get("type") or "node") not in ("node", "asst", ""):
                continue
            words = " ".join(
                (t.text or "") for t in pt.iter(f"{{{_A}}}t")).strip()
            if words:
                lines.append(words)
        if not lines:
            return
        item: dict[str, Any] = dict(box)
        item.update({"t": "text", "text": "\n".join(lines),
                     "sizePct": self.ctx.sz(1800), "color": "", "font": "",
                     "b": False, "i": False, "u": False, "strike": False,
                     "align": "", "bullets": True, "bgc": "",
                     "paras": [{"lvl": 0, "align": "", "bullet": True,
                                "num": False,
                                "runs": [{"t": ln, "sizePct": 0,
                                          "b": False, "i": False,
                                          "u": False, "strike": False,
                                          "color": "", "font": ""}]}
                               for ln in lines],
                     "anchor": "t", "ph": "", "kind": "body"})
        self._push(el, item)

    # -- the slide's own furniture --------------------------------------------

    def _bgp(self, bg: ET.Element | None) -> dict | None:
        """The page's picture or pattern."""
        pr = bg.find("p:bgPr", NS) if bg is not None else None
        return self._paint(pr)[0] if pr is not None else None

    def _bg(self, bg: ET.Element | None) -> str:
        if bg is None:
            return ""
        pr = bg.find("p:bgPr", NS)
        if pr is not None:
            col, grad, _ = _fill_of(self.ctx, pr, None, kept=False)
            if col:
                return col
            if grad:
                return grad["a"][:7]   # as for an outline
            return ""
        ref = bg.find("p:bgRef", NS)
        if ref is not None:
            return self.ctx.color(ref)[0]
        return ""

    def _trans(self, root: ET.Element) -> str:
        tr = root.find("./p:transition", NS)
        if tr is None:
            for ac in root:
                if _local(ac.tag) == "AlternateContent":
                    for choice in ac:
                        got = choice.find("p:transition", NS)
                        if got is not None:
                            tr = got
                    if tr is not None:
                        # a morph in the Choice branch is the editor's
                        # own "move" transition
                        for choice in ac:
                            for t2 in choice.iter():
                                if _local(t2.tag) == "morph":
                                    return "move"
                        break
        if tr is None:
            return ""
        kinds = [_local(ch.tag) for ch in tr
                 if _local(ch.tag) not in ("sndAc", "extLst")]
        if not kinds:
            return ""
        k = kinds[0]
        if k == "morph":
            return "move"
        # PowerPoint's push, wipe and zoom are this deck's too, with their
        # directions, and Cover, Uncover (pull), Split, a wipe from a corner
        # (strips) and a fade through black.
        el = next(ch for ch in tr if _local(ch.tag) == k)
        own = _trans_kind(k, el.get("dir") or "", el.get("orient") or "",
                          el.get("thruBlk") in ("1", "true"))
        if own:
            return own
        self.lost.add("trans", k)
        return "fade"

    def _notes(self) -> str:
        part = None
        for typ, tgt, ext in self.pkg.rels(self.part).values():
            if typ == "notesSlide" and not ext:
                part = tgt
        root = self.pkg.xml(part) if part else None
        if root is None:
            return ""
        body = None
        tree = root.find("./p:cSld/p:spTree", NS)
        for sp in (tree if tree is not None else []):
            if _local(sp.tag) != "sp":
                continue
            ph = _ph(sp)
            if ph and ph[0] == "body":
                body = sp
                break
        bodies = [body] if body is not None else [
            sp for sp in (tree if tree is not None else [])
            if _local(sp.tag) == "sp"
            and (_ph(sp) or ("", ""))[0] not in ("sldNum", "sldImg", "hdr",
                                                 "ftr", "dt")]
        out = []
        for b in bodies:
            for p in b.findall("./p:txBody/a:p", NS):
                out.append("".join(
                    "\n" if _local(r.tag) == "br" else symbol_words(
                        _run_text(r), *(_face(r.findall("a:rPr", NS), t)
                                        for t in ("a:latin", "a:sym")))
                    for r in p if _local(r.tag) in ("r", "fld", "br")))
        return "\n".join(out).strip()

    # -- timing: which click each shape arrives on ----------------------------

    def _timing(self, timing: ET.Element | None) -> None:
        if timing is None:
            return
        seq: ET.Element | None = None
        for node in timing.iter(f"{{{_P}}}cTn"):
            if node.get("nodeType") == "mainSeq":
                seq = node
                break
        if seq is None:
            return
        kids = seq.find("p:childTnLst", NS)
        if kids is None:
            return
        step = -1
        started: set[int] = set()
        for grp in kids:
            ctn = grp.find("p:cTn", NS)
            if ctn is None:
                continue
            cond = ctn.find("./p:stCondLst/p:cond", NS)
            delay = (cond.get("delay") if cond is not None else "") or ""
            ntype = ctn.get("nodeType") or ""
            effects = self._effects(ctn)
            if not effects:
                continue
            if step < 0 and self._starts_with_slide(ctn, effects):
                step = self._timed_group(effects, started)
                continue
            # an afterEffect inside a click is a stop of its own that runs by
            # itself (PowerPoint's After previous). The click's first stop is
            # what comes before the first of them.
            head: list[dict] = []
            for e in effects:
                if e["node"] == "afterEffect" and head:
                    break
                head.append(e)
            if ntype != "withGroup" or step < 0:
                step += 1
            # tenths of a second, as the editor keeps them. A group with a
            # delay of its own is how older files wrote After previous.
            after: float = 0
            if delay not in ("", "indefinite") and ntype != "withGroup":
                after = _after_s(delay)
            for k, e in enumerate(effects):
                if k >= len(head) and e["node"] == "afterEffect":
                    step += 1
                    after = _after_s(e["delay"]) or 0.1
                for idx in self.spids.get(e["spid"], []):
                    it = self.items[idx]
                    if e["cls"] == "exit":
                        _leave(it, e, step, after if step > 0 else 0)
                        continue
                    if e["cls"] == "path":
                        _add_path(it, e, step, after if step > 0 else 0)
                        continue
                    if e["cls"] != "entr":
                        continue
                    if e["para"] >= 0:
                        it.setdefault("_paras", {}).setdefault(e["para"], step)
                    if e["spid"] in started:
                        continue
                    it["animStep"] = step
                    _arrive(it, e)
                    if after and step > 0:
                        it["after"] = after
                    # Animate text by word / by letter
                    if e.get("casc"):
                        it["casc"] = e["casc"]
                        it["cascGap"] = e["gap"]
                if e["cls"] != "path":
                    started.add(e["spid"])
        self._para_clicks()

    def _para_clicks(self) -> None:
        """A box whose paragraphs arrive on more than one click builds by
        paragraph (``animBy``), and ``animParas`` is the click of each, None
        for one that has no entrance. Paragraphs that all come on one click
        (PowerPoint's All at once) are the box arriving whole."""
        for it in self.items:
            at = it.pop("_paras", None)
            if not at or it["t"] != "text" or "animStep" not in it:
                continue
            if len(set(at.values())) > 1:
                it["animBy"] = "para"
                it["animParas"] = [at.get(i) for i in range(len(it["paras"]))]

    def _starts_with_slide(self, ctn: ET.Element,
                           effects: list[dict]) -> bool:
        """The group the writer gives a slide whose clicks happen by
        themselves: it begins with the slide, and each effect in it is a
        With Previous at its own time. (A recorded narration's group also
        has its sound's Play in it, and is read as it is.)"""
        if not any((c.get("evt") or "") == "onBegin"
                   for c in ctn.findall("./p:stCondLst/p:cond", NS)):
            return False
        if any((c.get("presetClass") or "") == "mediacall"
               for c in ctn.iter(f"{{{_P}}}cTn")):
            return False
        return all(e["node"] == "withEffect" and e["delay"].isdigit()
                   and int(e["delay"]) > 0 for e in effects)

    def _timed_group(self, effects: list[dict], started: set[int]) -> int:
        """...and its effects as the slide's clicks, in the order they come:
        one wait between them all is the slide's ``advb``, and a click that
        waits differently says so itself (``after``). The last click's
        number."""
        at = sorted({int(e["delay"]) for e in effects})
        waits = [_after_s(str(ms - (at[i - 1] if i else 0)))
                 for i, ms in enumerate(at)]
        self.advb = waits[0]
        self.timed = at[-1] / 1000
        for e in sorted(effects, key=lambda x: int(x["delay"])):
            step = at.index(int(e["delay"]))
            for idx in self.spids.get(e["spid"], []):
                it = self.items[idx]
                if e["cls"] == "exit":
                    _leave(it, e, step, waits[step] if step > 0
                           and waits[step] != self.advb else 0)
                    continue
                if e["cls"] == "path":
                    _add_path(it, e, step, waits[step] if step > 0
                              and waits[step] != self.advb else 0, False)
                    continue
                if e["cls"] != "entr":
                    continue
                if e["para"] >= 0:
                    it.setdefault("_paras", {}).setdefault(e["para"], step)
                if e["spid"] in started:
                    continue
                it["animStep"] = step
                _arrive(it, e)
                if step > 0 and waits[step] != self.advb:
                    it["after"] = waits[step]
                if e.get("casc"):
                    it["casc"] = e["casc"]
                    it["cascGap"] = e["gap"]
            if e["cls"] != "path":
                started.add(e["spid"])
        self._para_clicks()
        return len(at) - 1

    def _effects(self, ctn: ET.Element) -> list[dict]:
        out = []
        for c in ctn.iter(f"{{{_P}}}cTn"):
            cls = c.get("presetClass") or ""
            if not cls:
                continue
            move: dict | None = None
            tgt = c.find(".//p:spTgt", NS)
            if tgt is None:
                continue
            way = ("", 0.0)
            if cls in ("entr", "exit"):
                typ, near = _effect_kind(c)
                if near:
                    self.lost.add("anim")
                way = _effect_way(c, typ), _effect_secs(c)
            elif cls == "path" and c.find(".//p:animMotion", NS) is not None:
                typ = "path"
            else:
                # one the whole object does at once is a move
                move = _move(c) if cls == "emph" and tgt.find(
                    "./p:txEl", NS) is None and not _iterate(c)[0] else None
                if move is None:
                    self.lost.add("emph")
                    continue
                cls = typ = "path"
            rng = tgt.find("./p:txEl/p:pRg", NS)
            if rng is None:
                # as this app's own files once had it
                rng = tgt.find("./p:txEl/p:pRange", NS)
            cnd = c.find("./p:stCondLst/p:cond", NS)
            eff = {"spid": _int(tgt.get("spid")), "cls": cls,
                   "type": typ, "dir": way[0], "dur": way[1],
                   "para": _int(rng.get("st")) if rng is not None
                   else -1,
                   # clickEffect / withEffect / afterEffect, and the effect's
                   # own wait
                   "node": c.get("nodeType") or "",
                   "delay": (cnd.get("delay") if cnd is not None
                             else "") or ""}
            casc, gap = _iterate(c)
            if casc and cls == "entr":
                eff["casc"] = casc
                eff["gap"] = gap
            elif casc == "letter" and typ == "appear":
                eff["type"] = "type"     # deleted a letter at a time
            if cls == "path":
                eff["path"] = move or _motion_path(c)
            out.append(eff)
        return out


def _tracks(ctn: ET.Element) -> dict[str, list[tuple[str, str]]]:
    """What an effect moves: for each attribute the values it goes through,
    each with its formula ('' when it has none)."""
    out: dict[str, list[tuple[str, str]]] = {}
    for an in ctn.iter(f"{{{_P}}}anim"):
        name = an.findtext("./p:cBhvr/p:attrNameLst/p:attrName", "", NS)
        keys = []
        for tav in an.findall("./p:tavLst/p:tav", NS):
            val = tav.find("./p:val/*", NS)
            keys.append(((val.get("val") if val is not None else "") or "",
                         tav.get("fmla") or ""))
        if name and keys:
            out.setdefault(name, []).extend(keys)
    return out


def _effect_kind(ctn: ET.Element) -> tuple[str, bool]:
    """(the editor's effect for a PowerPoint one, whether it is only the
    nearest). Most go by the preset; what pptx.js writes under another's
    name, or under none, is told by what it moves."""
    pid = _int(ctn.get("presetID"))
    tr = _tracks(ctn)
    turn = tr.get("style.rotation", [])
    if pid in (23, 53) and len(tr.get("ppt_w", [])) > 2:
        return "pop", False
    if pid == 2 and turn and ctn.get("presetClass") == "exit":
        return "drop", False
    if pid in _EFFECTS:
        return _EFFECTS[pid], False
    if pid in _NEAR_EFFECTS:
        return _NEAR_EFFECTS[pid], True
    if not pid and "style.visibility" in tr:
        return "neon", False
    if not pid and turn and "ppt_x" in tr:
        return ("swing" if len(turn) > 2 else "roll"), False
    return "fade", True


def _effect_way(ctn: ET.Element, typ: str) -> str:
    """Which way it goes, in the editor's letters: the side it comes from,
    or on its way out the side it goes to."""
    out = ctn.get("presetClass") == "exit"
    eff = ctn.find(".//p:animEffect", NS)
    flt = (eff.get("filter") if eff is not None else "") or ""
    tr = _tracks(ctn)
    if typ == "wipe":
        way = {"left": "l", "right": "r", "up": "t", "down": "b",
               "horizontal": "t", "vertical": "l"}.get(
                   flt.partition("(")[2].rstrip(")"), "")
        # what is wiped away from the left goes to the right
        return {"l": "r", "r": "l", "t": "b", "b": "t"}.get(way, "") \
            if out else way
    if typ == "split":
        return "y" if "Horizontal" in flt else "x"
    if typ == "flip":
        flat = [k for k in tr.get("ppt_h", []) if k[1]]
        return "y" if flat else "x"
    end = -1 if out else 0
    if typ == "spin":
        turn = tr.get("style.rotation")
        if not turn:
            return ""
        try:
            return "a" if (float(turn[end][0]) > 0) != out else "c"
        except ValueError:
            return ""
    if typ not in ("slide", "rise", "roll", "turn"):
        return ""
    x = y = ""
    for name, low, high in (("ppt_x", "l", "r"), ("ppt_y", "t", "b")):
        keys = tr.get(name)
        v = re.sub(r"[#\s]", "", keys[end][0]) if keys else ""
        if v.startswith((name + "-", "0-", "-")):
            side = low
        elif v.startswith((name + "+", "1+")):
            side = high
        else:
            continue
        if name == "ppt_x":
            x = side
        else:
            y = side
    return y + x if typ == "slide" else x or y


def _effect_secs(ctn: ET.Element) -> float:
    """How long an effect runs: to the end of the last thing it moves. 0
    when it only shows or hides the shape."""
    last = 0
    for kind in ("animEffect", "anim", "animMotion", "animRot", "animScale",
                 "animClr"):
        for el in ctn.iter(f"{{{_P}}}{kind}"):
            t = el.find("./p:cBhvr/p:cTn", NS)
            dur = (t.get("dur") if t is not None else "") or ""
            if t is None or not dur.isdigit():
                continue
            cnd = t.find("./p:stCondLst/p:cond", NS)
            wait = (cnd.get("delay") if cnd is not None else "") or ""
            last = max(last, int(dur) + (int(wait) if wait.isdigit() else 0))
    return round(last / 1000, 2)


def _arrive(it: dict, e: dict) -> None:
    """How an object comes on, on the object."""
    it["animType"] = e["type"]
    if e["dir"]:
        it["animDir"] = e["dir"]
    if e["dur"]:
        it["animDur"] = e["dur"]


def _leave(it: dict, e: dict, step: int, after: float) -> None:
    """...and how it goes, the first time it does."""
    if "outStep" in it:
        return
    it["outStep"] = step
    it["outType"] = e["type"]
    if e["dir"]:
        it["outDir"] = e["dir"]
    if e["dur"]:
        it["outDur"] = e["dur"]
    if after:
        it["outAfter"] = after


def _motion_path(ctn: ET.Element) -> dict:
    """A motion path (``p:animMotion``) as the editor's importer takes one:
    ``d`` PowerPoint's own path, in shares of the slide, and the effect's
    numbers: seconds, and how it starts, ends and repeats."""
    mo = ctn.find(".//p:animMotion", NS)
    out: dict = {"d": (mo.get("path") if mo is not None else "") or ""}
    inner = ctn.find(".//p:animMotion/p:cBhvr/p:cTn", NS)
    dur = (inner.get("dur") if inner is not None else "") or ""
    if dur.isdigit() and int(dur) > 0:
        out["dur"] = int(dur) / 1000
    for k in ("accel", "decel"):
        if _int(ctn.get(k)) > 0:
            out[k] = _int(ctn.get(k)) / 100000
    if _int(ctn.get(f"{{{_P14}}}presetBounceEnd")) > 0:
        out["bounce"] = 1
    out.update(_again(ctn))
    return out


def _again(ctn: ET.Element) -> dict:
    """How often an effect plays, and whether it plays back again."""
    out: dict = {}
    if _on(ctn.get("autoRev")):
        out["back"] = 1
    rep = ctn.get("repeatCount") or ""
    if rep == "indefinite":
        out["rep"] = 0
    elif rep.isdigit() and int(rep) >= 2000:
        out["rep"] = round(int(rep) / 1000)
    return out


def _on(v: str | None) -> bool:
    return (v or "") in ("1", "true")


#: PowerPoint's emphasis effects that the editor has a move on the spot like
#: (48g2-moves.js), by preset, which is how pptx.js writes them too
_MOVES = {6: "grow", 8: "spin", 9: "dim", 26: "pulse", 32: "wobble",
          35: "blink"}
#: an object that nothing has happened to
_STILL = {"x": 0.0, "y": 0.0, "turn": 0.0, "w": 1.0, "h": 1.0, "op": 1.0}
_Keys = list[tuple[float, float]]


def _move(ctn: ET.Element) -> dict | None:
    """An emphasis effect as a move, which is a path of the editor's too.

    ``keys`` is what it does to its object as it plays, each thing as
    ``[[share of the time, value], ...]``: ``x`` and ``y`` in shares of the
    slide from the object's own place, ``turn`` in degrees clockwise, ``w``
    and ``h`` times its size and ``op`` how solid. The ones in ``rel`` go on
    from where the effects before it left the object. None for an effect that
    does nothing of the kind: a colour, a font."""
    found: list[tuple[int, int, str, bool, _Keys]] = []
    for el in ctn.iter():
        t = el.find("./p:cBhvr/p:cTn", NS)
        if t is None:
            continue
        cnd = t.find("./p:stCondLst/p:cond", NS)
        at = _int(cnd.get("delay")) if cnd is not None else 0
        ms = _int(t.get("dur"))
        for name, rel, keys in _behaviour(el, t):
            keys = _paced(keys, t)
            if _on(t.get("autoRev")):
                keys = [(s / 2, v) for s, v in keys] \
                    + [(1 - s / 2, v) for s, v in reversed(keys)]
                found.append((at, ms * 2, name, rel, keys))
            else:
                found.append((at, ms, name, rel, keys))
    if not found:
        return None
    # one that is there at once, and stays, takes a moment
    long = max(at + ms for at, ms, *_ in found) or 300
    got: dict[str, _Keys] = {}
    goes_on = {name for _a, _m, name, rel, _k in found if rel}
    for at, ms, name, rel, keys in sorted(found, key=lambda f: f[0]):
        have = got.setdefault(name, [])
        now = have[-1][1] if have else _STILL[name]
        if at > 0:
            have.append((at / long, now))
        for s, v in keys:
            if rel:
                v = v + now if name == "turn" else v * now
            have.append(((at + s * (ms or long)) / long, v))
    out: dict = {"keys": {}, "rel": []}
    for name, keys in got.items():
        if all(abs(v - _STILL[name]) < 1e-6 for _s, v in keys):
            continue
        out["keys"][name] = [[round(min(1.0, s), 5), round(v, 5)]
                             for s, v in _paced(keys, ctn)]
        # (a fade is written as it is, whatever was there before: one that
        # starts solid goes on from that)
        if name in goes_on or name == "op" and keys[0][1] > 0.999:
            out["rel"].append(name)
    if not out["keys"]:
        return None
    out["dur"] = min(60.0, max(0.1, long / 1000))
    eg = _MOVES.get(_int(ctn.get("presetID")))
    if eg:
        out["eg"] = eg
    out.update(_again(ctn))
    return out


def _behaviour(el: ET.Element, t: ET.Element) \
        -> Iterator[tuple[str, bool, _Keys]]:
    """What one behaviour of an effect does: (what, whether from where it was,
    its keys), nothing for one that does something else."""
    tag = el.tag.rpartition("}")[2]
    name = el.findtext("./p:cBhvr/p:attrNameLst/p:attrName", "", NS)
    if tag == "animRot" and el.get("by"):
        yield "turn", True, [(0, 0), (1, _int(el.get("by")) / 60000)]
    elif tag == "animScale":
        ends = [el.find(f"./p:{k}", NS) for k in ("from", "to", "by")]
        for ch, ax in (("w", "x"), ("h", "y")):
            a, b, by = (None if e is None else _int(e.get(ax)) / 100000
                        for e in ends)
            if by is not None:
                yield ch, True, [(0, 1), (1, by)]
            elif b is not None:
                yield ch, False, [(0, 1 if a is None else a), (1, b)]
    elif tag == "animEffect" and (el.get("filter") or "") == "fade":
        flt = [p.split(",") for p in (t.get("tmFilter") or "").split(";")]
        keys = [(float(p[0]), float(p[1])) for p in flt
                if len(p) == 2 and all(map(_number, p))] or [(0, 0), (1, 1)]
        out = el.get("transition") == "out"
        yield "op", False, [(s, 1 - v if out else v) for s, v in keys]
    elif tag == "set" and name == "style.opacity":
        v = el.find("./p:to/p:strVal", NS)
        if v is not None and _number(v.get("val") or ""):
            yield "op", False, [(0, float(v.get("val") or ""))]
    elif tag == "anim":
        what = {"ppt_x": "x", "ppt_y": "y", "ppt_w": "w", "ppt_h": "h",
                "style.rotation": "turn", "ppt_r": "turn", "r": "turn",
                "style.visibility": "op", "style.opacity": "op"}.get(name)
        keys = []
        for tav in el.findall("./p:tavLst/p:tav", NS):
            val = tav.find("./p:val/*", NS)
            got = _amount(name, (val.get("val") if val is not None else "")
                          or "")
            if what is None or got is None or tav.get("fmla"):
                return
            s = _int(tav.get("tm")) / 100000
            if keys and el.get("calcmode") == "discrete":
                keys.append((s, keys[-1][1]))      # it stays, and then jumps
            keys.append((s, got))
        if what and keys:
            if keys[-1][0] < 1:
                keys.append((1, keys[-1][1]))
            # (what is hidden is so whatever else has made it faint)
            yield what, name == "style.visibility", keys


def _number(v: str) -> bool:
    return re.fullmatch(r"\s*-?(\d+\.?\d*|\.\d+)\s*", v) is not None


def _amount(name: str, v: str) -> float | None:
    """The value of one key: how far from the object's own place, or how many
    times its own size, or the number it is. None for a formula of another
    kind."""
    v = re.sub(r"\s", "", v)
    if v in ("hidden", "visible"):
        return float(v == "visible")
    if _number(v):
        return None if name in ("ppt_x", "ppt_y") else float(v)
    m = re.fullmatch(
        rf"(0?-)?#?{re.escape(name)}(?:([*+-])(-?[\d.]+))?", v)
    if m is None or m[3] and not _number(m[3]):
        return None
    if name in ("ppt_x", "ppt_y"):
        if m[1] or m[2] == "*":
            return None
        return float(m[3] or 0) * (-1 if m[2] == "-" else 1)
    if m[2] in ("+", "-"):
        return None
    return float(m[3] or 1) * (-1 if m[1] else 1)


def _paced(keys: _Keys, t: ET.Element) -> _Keys:
    """``keys`` at the pace of a time node that speeds up as it starts
    (``accel``) or slows down before it ends (``decel``)."""
    a, d = (min(1.0, max(0, _int(t.get(k))) / 100000)
            for k in ("accel", "decel"))
    if not a and not d:
        return keys
    if a + d > 1:
        a, d = a / (a + d), d / (a + d)
    full = 1 / (1 - a / 2 - d / 2)

    def far(u: float) -> float:
        if u < a:
            return full * u * u / (2 * a)
        if u <= 1 - d:
            return full * (u - a / 2)
        return 1 - full * (1 - u) ** 2 / (2 * d)
    return [(i / 24, _between(keys, far(i / 24))) for i in range(25)]


def _between(keys: _Keys, s: float) -> float:
    for (s0, v0), (s1, v1) in zip(keys, keys[1:], strict=False):
        if s <= s1:
            return v0 if s1 <= s0 else v0 + (v1 - v0) * (s - s0) / (s1 - s0)
    return keys[-1][1]


def _add_path(it: dict, e: dict, step: int, after: float,
              own: bool = True) -> None:
    """...and on the object it moves. ``own``: the effect's delay is a wait
    on its click (an afterEffect's is the wait before it, ``after``)."""
    p = dict(e["path"], step=step)
    if after:
        p["after"] = after
    ms = int(e["delay"]) if e["delay"].isdigit() else 0
    if own and e["node"] != "afterEffect":
        ms -= round(after * 1000)
        if ms > 0:
            p["dl"] = ms / 1000
    it.setdefault("paths", []).append(p)


def _after_s(delay: str) -> float:
    """A wait in PowerPoint's milliseconds as the editor's seconds, in
    tenths from 0.1 to 60; 0 for none."""
    if not delay.isdigit() or int(delay) <= 0:
        return 0
    s = min(60.0, max(0.1, round(int(delay) / 1000, 1)))
    return int(s) if s == int(s) else s


def _iterate(ctn: ET.Element) -> tuple[str, float]:
    """PowerPoint's Animate text (``<p:iterate type="wd|lt">`` on an
    effect) as the editor's ``casc`` and the seconds between one word (or
    letter) and the next. ``tmAbs`` is milliseconds; ``tmPct`` is
    thousandths of a percent of the effect's own length (0.5 s when it names
    none)."""
    it = ctn.find("p:iterate", NS)
    if it is None:
        return "", 0.0
    casc = {"wd": "word", "lt": "letter"}.get(it.get("type") or "", "")
    if not casc:
        return "", 0.0
    gap = 0.0
    ab = it.find("p:tmAbs", NS)
    pc = it.find("p:tmPct", NS)
    if ab is not None:
        gap = _int(ab.get("val")) / 1000
    elif pc is not None:
        gap = _int(pc.get("val")) / 100000 * (_effect_secs(ctn) or 0.5)
    if gap <= 0:
        gap = 0.12 if casc == "word" else 0.04
    return casc, min(1.0, max(0.02, round(gap, 2)))


def _box_align(paras: list[dict], in_shape: bool) -> str:
    """How the box's words line up. Paragraphs that differ from it say so
    themselves, but for one to the left: with one of those it is the box's."""
    aligns = [p["align"] for p in paras if p["runs"] and p["align"]]
    if aligns:
        return "left" if "left" in aligns else aligns[0]
    return "center" if in_shape else ""


def _para_spacing(ppr: ET.Element | None,
                  chain: list[ET.Element] | None = None,
                  lnred: float = 0.0) -> dict:
    """A paragraph's spacing: the space before and after it in points (or,
    as ``spcBefLn``/``spcAftLn``, in lines when PowerPoint gives a
    percentage), and its line spacing as PowerPoint's percent of single.

    What the placeholder and the master say counts too: the master's 20%
    before every body paragraph is part of how PowerPoint draws the slide.
    ``lnred`` is AutoFit's saved line-spacing reduction, taken off the line
    spacing and off a gap given in lines; a gap in points keeps its points.
    """
    out: dict = {}
    els = ([ppr] if ppr is not None else []) + [
        el for el in (chain or []) if el is not ppr]
    for tag, key in (("a:spcBef", "spcBef"), ("a:spcAft", "spcAft")):
        for el in els:
            sp = el.find(tag, NS)
            if sp is None:
                continue
            pts = sp.find("a:spcPts", NS)
            pct = sp.find("a:spcPct", NS)
            if pts is not None and pts.get("val") is not None:
                # a gap in points stays its points: AutoFit's reduction
                # takes from the line spacing (measured against PowerPoint)
                v = _int(pts.get("val")) / 100
                if v or el is ppr:
                    out[key + "Pt"] = round(v, 2)
            elif pct is not None and pct.get("val") is not None:
                v = _int(pct.get("val")) / 100000 * (1 - lnred)
                if v:
                    out[key + "Ln"] = round(v, 3)
            break
    for el in els:
        pct = el.find("a:lnSpc/a:spcPct", NS)
        if pct is not None and pct.get("val") is not None:
            out["lnPct"] = round(_int(pct.get("val")) / 1000 * (1 - lnred), 2)
            break
        pts = el.find("a:lnSpc/a:spcPts", NS)
        if pts is not None and pts.get("val") is not None:
            out["lnPt"] = round(_int(pts.get("val")) / 100, 2)
            break
    if lnred and "lnPct" not in out and "lnPt" not in out:
        out["lnPct"] = round(100 * (1 - lnred), 2)
    return out


def _box_spacing(paras: list[dict]) -> dict:
    """The box's spacing from its paragraphs: the editor keeps one value
    each for the box. The space before is a later paragraph's (the first
    one's is the top of the box), the space after and the line spacing
    the first paragraph's that says."""
    out: dict = {}
    said = [p for p in paras if p["runs"]]

    # the value most of the paragraphs have (saying nothing counts as
    # none), not the first one that says: one bullet's 12pt after it would
    # otherwise space every bullet of the box apart
    def most(group: list[dict], keys: tuple[str, ...]) -> None:
        votes: list[tuple[str, float]] = []
        for p in group:
            got = next(((k, p[k]) for k in keys if k in p), ("", 0.0))
            votes.append(got)
        if not votes:
            return
        k, v = max(set(votes), key=votes.count)
        if k and v:
            out[k] = v
    most(said[1:], ("spcBefPt", "spcBefLn"))
    most(said, ("spcAftPt", "spcAftLn"))
    most(said, ("lnPct", "lnPt"))
    return out


def _chart_text(tx: ET.Element | None) -> str:
    if tx is None:
        return ""
    v = tx.find(".//c:v", NS)
    if v is not None and v.text:
        return v.text
    return "".join((t.text or "") for t in tx.iter(f"{{{_A}}}t")).strip()


def _chart_pts(ref: ET.Element | None) -> list[str]:
    if ref is None:
        return []
    pts: dict[int, str] = {}
    for pt in ref.iter(f"{{{_C}}}pt"):
        v = pt.find("c:v", NS)
        pts[_int(pt.get("idx"))] = (v.text or "") if v is not None else ""
    if not pts:
        lit = ref.find(".//c:numLit", NS)
        if lit is None:
            lit = ref.find(".//c:strLit", NS)
        if lit is not None:
            for pt in lit.iter(f"{{{_C}}}pt"):
                v = pt.find("c:v", NS)
                pts[_int(pt.get("idx"))] = (v.text or "") if (
                    v is not None) else ""
    if not pts:
        return []
    n = max(pts) + 1
    return [pts.get(i, "") for i in range(n)]


#: PowerPoint's legend places, as this deck names them
def _legend_place(pos: str, over: bool) -> str:
    if over:
        return "inside"
    return {"t": "top", "l": "left", "b": "bottom"}.get(pos, "right")


def _cx_dims(d: ET.Element) -> tuple[list[str], list[float | None]]:
    """One chartex data block: its categories and its values, a blank a
    None. A category of several levels is read by its first, the leaves."""
    cats: list[str] = []
    for dim in d.findall("cx:strDim", NS):
        lvls = dim.findall("cx:lvl", NS)
        if dim.get("type") == "cat" and lvls and not cats:
            cats = _cx_pts(lvls[0])
    for dim in d.findall("cx:numDim", NS):
        lvls = dim.findall("cx:lvl", NS)
        if dim.get("type") in ("val", "size", "y") and lvls:
            return cats, [_num(v) if v.strip() else None
                          for v in _cx_pts(lvls[0])]
    return cats, []


def _cx_pts(lvl: ET.Element) -> list[str]:
    pts: dict[int, str] = {}
    for p in lvl.findall("cx:pt", NS):
        i = _int(p.get("idx"), -1)
        if 0 <= i < 100000:
            pts[i] = p.text or ""
    n = max(list(pts) + [min(_int(lvl.get("ptCount")), 100000) - 1]) + 1
    return [pts.get(i, "") for i in range(n)]


def _cx_title(el: ET.Element | None) -> str:
    t = el.find("cx:title", NS) if el is not None else None
    if t is None:
        return ""
    words = "".join((x.text or "") for x in t.iter(f"{{{_A}}}t")).strip()
    if words:
        return words
    v = t.find("./cx:tx/cx:txData/cx:v", NS)
    return (v.text or "").strip() if v is not None else ""


def _cx_totals(ys: list[float | None],
               tot: list[int]) -> list[float | None]:
    """A waterfall's numbers with the totals that are only the running
    total left blank, so they follow the steps when those are changed."""
    run = 0.0
    out: list[float | None] = []
    for i, y in enumerate(ys):
        if tot[i]:
            same = y is not None and abs(y - run) <= 1e-9 * max(
                1.0, abs(run))
            out.append(None if same and i else y)
            run = run if y is None else y
        else:
            out.append(y)
            run += y or 0.0
    return out


def _sheet_range(rows: list[list[str]], f: ET.Element | None) -> list[str]:
    """The cells of a one-column (or one-row) range, e.g. Sheet1!$B$2:$B$9."""
    m = re.fullmatch(r"(?:.*!)?\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})"
                     r"\$?(\d+))?", ((f.text or "") if f is not None
                                     else "").strip().lstrip("_"))
    if not m:
        return []

    def col(s: str) -> int:
        n = 0
        for ch in s:
            n = n * 26 + ord(ch) - 64
        return n - 1

    c0, r0 = col(m[1]), int(m[2]) - 1
    c1 = col(m[3]) if m[3] else c0
    r1 = int(m[4]) - 1 if m[4] else r0
    out: list[str] = []
    for r in range(r0, min(r1, r0 + 100000) + 1):
        for c in range(c0, c1 + 1):
            row = rows[r] if 0 <= r < len(rows) else []
            out.append(str(row[c]) if 0 <= c < len(row) else "")
    return out


def _num(v: str) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 0.0
    return f if f == f and abs(f) != float("inf") else 0.0


# ---------------------------------------------------------------------------
# the deck
# ---------------------------------------------------------------------------

def read_pptx(data: bytes, name: str = "") -> dict:
    """A .pptx's bytes -> ``{"spec": ..., "lost": [...]}``.

    ``spec`` is the shape ``JunoPptx.build`` takes: page size in mm,
    a deck background, and per slide a background, items in percent of
    the page, a transition, speaker notes and a section name. ``lost``
    lists, in words, what the file held that the spec does not.
    """
    pkg = _Pkg(data)
    lost = _Tally()
    pres = pkg.xml("ppt/presentation.xml")
    if pres is None:
        raise ValueError("not a .pptx file (presentation.xml is "
                         "empty)")
    sz = pres.find("p:sldSz", NS)
    w = _int(sz.get("cx"), 12192000) if sz is not None else 12192000
    h = _int(sz.get("cy"), 6858000) if sz is not None else 6858000
    prels = pkg.rels("ppt/presentation.xml")
    masters: dict[str, _Master] = {}
    layouts: dict[str, _Layout] = {}

    def master_of(layout_part: str) -> tuple[_Master, _Layout]:
        if layout_part in layouts:
            lay = layouts[layout_part]
            return lay.master, lay
        mpart = None
        for typ, tgt, ext in pkg.rels(layout_part).values():
            if typ == "slideMaster" and not ext:
                mpart = tgt
        if mpart is None:
            mpart = next((tgt for typ, tgt, ext in prels.values()
                          if typ == "slideMaster" and not ext), "")
        if mpart not in masters:
            masters[mpart] = _Master(pkg, mpart)
        lay = _Layout(pkg, layout_part, masters[mpart])
        layouts[layout_part] = lay
        return lay.master, lay

    # slides in show order, from sldIdLst; hidden ones ride along
    slide_parts: list[str] = []
    slide_ids: list[str] = []
    for sid in pres.findall("./p:sldIdLst/p:sldId", NS):
        rid = sid.get(f"{{{_R}}}id")
        tgt = pkg.target("ppt/presentation.xml", rid)
        if tgt and pkg.has(tgt):
            slide_parts.append(tgt)
            slide_ids.append(sid.get("id") or "")
    if not slide_parts:
        raise ValueError("this .pptx has no slides")

    # sections, from the 2010 extension every recent PowerPoint writes
    section_of: dict[str, str] = {}
    for sec in pres.iter(f"{{{_P14}}}section"):
        nm = sec.get("name") or ""
        for sid in sec.iter(f"{{{_P14}}}sldId"):
            section_of[sid.get("id") or ""] = nm

    # The slide master's and layout's own furniture (the band across the
    # top, the logo, a footer rule), drawn behind every slide that uses that
    # layout. One set per layout (its own shapes over the master's, unless
    # the layout hides the master's), which the deck keeps as a master its
    # slides wear.
    furniture: list[dict] = []
    furn_of: dict[str, int] = {}

    def furniture_of(part: str, master: _Master, layout: _Layout,
                     ctx: _Ctx) -> int:
        if layout.part in furn_of:
            return furn_of[layout.part]
        items: list[dict] = []
        hide_master = (layout.root is not None
                       and layout.root.get("showMasterSp") == "0")
        for root, rpart in ((None if hide_master else master.root,
                             master.part),
                            (layout.root, layout.part)):
            if root is None:
                continue
            rd = _SlideReader(pkg, rpart, master, layout, ctx, slide_parts,
                              lost)
            rd.decor = True
            tree = root.find("./p:cSld/p:spTree", NS)
            if tree is not None:
                rd._walk(tree, _Xf())
            items.extend(rd.items)
        name = ""
        csld = layout.root.find("./p:cSld", NS) if (
            layout.root is not None) else None
        if csld is not None:
            name = csld.get("name") or ""
        bg = ""
        for root in (layout.root, master.root):
            pbg = root.find("./p:cSld/p:bg", NS) if root is not None else None
            if pbg is not None:
                bg = _SlideReader(pkg, part, master, layout, ctx,
                                  slide_parts, lost)._bg(pbg)
                break
        idx = -1
        if items:
            idx = len(furniture)
            furniture.append({"name": name or f"Layout {idx + 1}",
                              "items": items, "bg": bg})
        furn_of[layout.part] = idx
        return idx

    deck_bg = ""
    slides = []
    theme: _Theme | None = None
    ink = ""
    for i, part in enumerate(slide_parts):
        root = pkg.xml(part)
        if root is None:
            continue
        lpart = next((tgt for typ, tgt, ext in pkg.rels(part).values()
                      if typ == "slideLayout" and not ext), "")
        master, layout = master_of(lpart)
        ctx = _Ctx(pkg, master.theme, master.clrmap, w, h, lost)
        if not deck_bg:
            mbg = master.root.find("./p:cSld/p:bg", NS) if (
                master.root is not None) else None
            if mbg is not None:
                deck_bg = _SlideReader(pkg, part, master, layout, ctx,
                                       slide_parts, lost)._bg(mbg)
        if theme is None:
            theme = master.theme
            ink = ctx.scheme("tx1")
        rd = _SlideReader(pkg, part, master, layout, ctx, slide_parts, lost)
        sl = rd.read(root)
        # PowerPoint's Hide Background Graphics hides the furniture
        if root.get("showMasterSp") != "0":
            fi = furniture_of(part, master, layout, ctx)
            if fi >= 0:
                sl["master"] = fi
        own_bg = root.find("./p:cSld/p:bg", NS)
        lbg = layout.root.find("./p:cSld/p:bg", NS) if (
            layout.root is not None) else None
        if not sl["bg"] and lbg is not None:
            sl["bg"] = rd._bg(lbg)
        # its picture or pattern, else its layout's, else the master's
        paint = rd._bgp(own_bg)
        if own_bg is None:
            for tree, at in ((lbg, layout.part), (
                    master.root.find("./p:cSld/p:bg", NS)
                    if master.root is not None else None, master.part)):
                if tree is not None:
                    paint = _SlideReader(pkg, at, master, layout, ctx,
                                         slide_parts, lost)._bgp(tree)
                    break
        if paint:
            sl["bgp"] = paint
        # PowerPoint's Hide Slide is this deck's too
        if root.get("show") == "0":
            sl["hidden"] = True
        sl["section"] = section_of.get(slide_ids[i], "")
        slides.append(sl)
        pkg.drop(part)

    stem = re.sub(r"\.[A-Za-z0-9]+$", "", posixpath.basename(
        str(name or "").replace("\\", "/"))) or "presentation"
    spec = {"title": stem, "widthMm": round(w / EMU_PER_MM, 1),
            "heightMm": round(h / EMU_PER_MM, 1),
            "bg": deck_bg or "#ffffff", "slides": slides}
    spec.update(_edges(slides))
    if furniture:
        spec["masters"] = furniture
    # Set Up Slide Show: a kiosk, or a loop whose slides all have their
    # times, is a show that runs by itself
    for typ, tgt, ext in prels.values():
        pr = pkg.xml(tgt) if typ == "presProps" and not ext else None
        show = pr.find("p:showPr", NS) if pr is not None else None
        if show is None or show.get("useTimings") in ("0", "false"):
            continue
        shown = [s for s in slides if not s.get("hidden")]
        if show.find("p:kiosk", NS) is not None or (
                show.get("loop") in ("1", "true") and shown
                and all(s.get("adv") for s in shown)):
            spec["loop"] = True
    # the theme's twelve colours and two typefaces, so the deck's palette
    # is PowerPoint's: text written in the theme's text colour arrives
    # unset and follows the deck's ink, which is that colour exactly
    if theme is not None and theme.colors:
        spec["theme"] = {"colors": dict(theme.colors), "ink": ink,
                         "major": theme.major, "minor": theme.minor}
    return {"spec": spec, "lost": lost.render()}


def read_pptx_b64(name: str, b64: str) -> dict:
    """The transport for a file the BROWSER holds -- picked, dropped or
    fetched -- as its name plus base64. The app's ``/api/importpptx``
    and the web build's ``semPy.importPptx`` both come through here, so
    the two doors cannot disagree about what a .pptx is."""
    nm = str(name or "").strip()
    if not is_pptx_name(nm):
        raise ValueError(f"{nm or 'that file'} is not a .pptx file")
    raw = str(b64 or "")
    if len(raw) > PPTX_CAP * 4 // 3 + 4:
        raise ValueError(f"{nm} is over the {PPTX_CAP // (1024 * 1024)} MB "
                         "this will read")
    try:
        data = base64.b64decode(raw)
    except (ValueError, binascii.Error) as e:
        raise ValueError("the upload was not valid base64") from e
    got = read_pptx(data, nm)
    return {"name": nm, "spec": got["spec"], "lost": got["lost"]}
