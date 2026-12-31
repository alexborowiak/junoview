"""Saved presentation decks: reading them, and putting one into a notebook.

A deck is a list of slides, each naming cards by stable anchor. Decks travel in
``metadata.semantic.presentations``, in a ``<notebook>.deck.json`` sidecar, or
in the app's project file. This module normalises all three into one shape and
tolerates older layouts, so a deck saved months ago still opens.

``deck_json`` and :func:`embed_deck` live here rather than in
:mod:`~junoview.notebook.loader`, which is about getting notebooks from where
they live. They sit beside ``as_presentations``, which ``embed_deck`` calls and
which makes its output a shape the editor can open.
"""

from __future__ import annotations

import base64
import copy
import json
import math
import re
from pathlib import Path
from typing import Any

from .._write import device_safe, replace_text
from .deck_pack import (
    BLOCK_RE,
    UNPACKED_CAP,
    TooLarge,
    escape_surrogates,
    is_packed,
    unpack,
)
from .notes_page import note_board, note_cards, note_tables, note_types, note_views

_LAYOUT_PANES = {"full": 1, "halves": 2, "rows": 2, "quarters": 4,
                 "title": 0, "blank": 0}



#: `sec` and `secT` are the section a collected cell came from in its
#: notebook (its id and its heading), so the Filters' Apply to can offer it
_COL_META_KEYS = ("cls", "kind", "role", "note", "noout", "labelled", "ck",
                  "badge", "cw", "cwOpen", "sec", "secT")


def _col_num(v: Any) -> float | None:
    """A finite number, or None -- a bool is not one, and neither is the
    NaN or Infinity that ``json.loads`` lets through, nor an integer too
    big to be a float (a 400-digit x raised OverflowError and stopped the
    project loading; JSON.parse reads it as Infinity, which colBoxNorm
    drops, so both sides drop it)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    try:
        f = float(v)
    except OverflowError:
        return None
    return f if math.isfinite(f) else None


def _narr_num(v: Any) -> bool:
    """A recorded click's seconds or count: a finite number, at least
    zero, and not a bool."""
    f = _col_num(v)
    return f is not None and f >= 0


def _above_zero(v: Any) -> bool:
    """A finite number above zero, as a length in seconds or minutes is.
    Asked of every one this module keeps: an integer too big to be a float
    raises, and one malformed value would stop the whole project loading."""
    f = _col_num(v)
    return f is not None and f > 0


def _adv_sec(v: Any) -> int | float:
    """Seconds a step waits before it happens by itself, as the editor
    keeps them (48d-advance.js ``advSec``): tenths, from 0.1 to an hour; 0
    for none."""
    f = _col_num(v)
    if f is None or f <= 0:
        return 0
    s = min(3600.0, max(0.1, math.floor(min(f, 1e6) * 10 + 0.5) / 10))
    return int(s) if s == int(s) else s


#: the transitions two slides are drawn with, and the directions each may
#: name after a colon (45c-transitions.js ``transDirs``); a kind's own
#: direction is the bare word
_CORNERS = ("lt", "rt", "lb", "rb")
_TRANS_DIRS: dict[str, tuple[str, ...]] = {
    "fade": (), "black": (), "zoom": (), "push": ("l", "t", "b"),
    "wipe": ("r", "t", "b", *_CORNERS), "cover": ("l", "t", "b", *_CORNERS),
    "uncover": ("l", "t", "b", *_CORNERS), "split": ("vi", "ho", "hi")}


def _trans_cross(v: Any) -> str:
    """The talk's way into its next presentation: every transition but a cut
    and Move, as the editor keeps it (``transCross``)."""
    base, _, way = (v if isinstance(v, str) else "").partition(":")
    if base not in _TRANS_DIRS:
        return ""
    return f"{base}:{way}" if way in _TRANS_DIRS[base] else base


def _auto(v: Any) -> dict:
    """The show that runs by itself, ``{on, s, b}``; empty for a show that
    waits."""
    if not isinstance(v, dict):
        return {}
    out: dict[str, Any] = {}
    if v.get("on"):
        out["on"] = 1
    for k in ("s", "b"):
        if _adv_sec(v.get(k)):
            out[k] = _adv_sec(v.get(k))
    return out


def _list(v: Any) -> list:
    """What should be a list, or an empty one: anything else in its place
    is dropped, never raised on."""
    return v if isinstance(v, list) else []


def _finite(obj: Any) -> Any:
    """Parsed JSON with null for each infinity and NaN (``1e999`` reads as
    one), as the page writes them: as Python spells them they are not JSON,
    and a page holding one could read none of its data. Data without any is
    returned as it is."""
    todo = [obj]
    while todo:
        x = todo.pop()
        if isinstance(x, dict):
            todo.extend(x.values())
        elif isinstance(x, list):
            todo.extend(x)
        elif isinstance(x, float) and not math.isfinite(x):
            return json.loads(json.dumps(obj), parse_constant=lambda c: None)
    return obj


def _col_round(v: float) -> int:
    """Math.round, which rounds a half up -- Python's round() rounds it
    to even, and the two normalisers must agree on every box."""
    return int(math.floor(v + 0.5))


def _collection_box_min(k: Any) -> tuple[float, float]:
    """The least a box may be, (w, h), by what it holds: a card gets its
    own minimum, a text box or shape less (colBoxMin)."""
    if k == "shape":
        return 24.0, 24.0
    if k == "text":
        return 80.0, 32.0
    if k == "pic":
        return 40.0, 40.0
    return 200.0, 80.0


def _collection_box(b: Any, kind: Any = "cell") -> dict[str, Any] | None:
    """Where a top-level item sits on a collection's canvas: CSS px on the
    plane at zoom 1, clamped as 64-collections.js colBoxNorm clamps it. No
    `h` means a box that fits its content. Anything that is not a box is
    dropped."""
    if not isinstance(b, dict):
        return None
    x, y, w = (_col_num(b.get(k)) for k in ("x", "y", "w"))
    if x is None or y is None or w is None:
        return None
    mw, mh = _collection_box_min(kind)
    out: dict[str, Any] = {"x": _col_round(min(1e6, max(-1e6, x))),
                           "y": _col_round(min(1e6, max(-1e6, y))),
                           "w": _col_round(min(4000.0, max(mw, w)))}
    h = _col_num(b.get("h"))
    if h is not None and h > 0:
        out["h"] = _col_round(min(4000.0, max(mh, h)))
    # the boxes it was put over by hand -- the only ones it may cover:
    # ids, each once, at most 200 (colBoxNorm keeps the same)
    if isinstance(b.get("over"), list):
        over: list[str] = []
        for v in b["over"]:
            if isinstance(v, str) and v and v not in over and len(over) < 200:
                over.append(v)
        if over:
            out["over"] = over
    return out


#: the deck's entrances a canvas can play its boxes in with
#: (64-collections.js colPlayFxs), and the default (colPlayDef)
_COL_PLAY_FX = ("appear", "fade", "rise", "zoom", "slide", "turn")
_COL_PLAY_DEF_FX = "rise"
_COL_PLAY_DEF_W = 1.5


def _collection_play(p: Any) -> dict[str, Any] | None:
    """How a canvas plays its boxes in, as colPlayNorm keeps it, only what
    is not the default: `fx` the entrance, `st` "after" for one box after
    another by itself, `w` the seconds between them (0.2-20, a tenth),
    `follow` 1 for the view to travel to each box."""
    if not isinstance(p, dict):
        return None
    out: dict[str, Any] = {}
    if p.get("fx") in _COL_PLAY_FX and p["fx"] != _COL_PLAY_DEF_FX:
        out["fx"] = p["fx"]
    if p.get("st") == "after":
        out["st"] = "after"
    w = _col_num(p.get("w"))
    if w is not None:
        w = _col_round(min(20.0, max(0.2, w)) * 10) / 10
        if w != _COL_PLAY_DEF_W:
            out["w"] = w
    f = p.get("follow")
    if f is True or (type(f) in (int, float) and f == 1):
        out["follow"] = 1
    return out or None


#: the editor's shapes (10-decks.js SHAPE_LIST), and the entrances and
#: movements a box may carry (64-collections.js colShapeIds, colAnimFxs,
#: colMotionIds)
_COL_SHAPES = ("rect", "ellipse", "triangle", "diamond", "pentagon",
               "hexagon", "star", "cross", "arrow", "heart", "cloud",
               "bubble", "lightning", "exclaim", "question", "langle",
               "rangle", "lbrace", "rbrace", "lbracket", "rbracket")
_COL_ANIM_FX = ("appear", "fade", "rise", "zoom", "slide", "turn", "type")
_COL_MOTIONS = ("wobble", "bob", "pulse", "sway", "shake", "spin", "swing",
                "breathe", "jelly", "drift", "glow", "tilt", "flicker")


def _col_hex(v: Any) -> str:
    """A '#rrggbb' colour, lower-cased, or '' (colHex)."""
    if isinstance(v, str) and len(v) == 7 and v[0] == "#" and all(
            c in "0123456789abcdefABCDEF" for c in v[1:]):
        return v.lower()
    return ""


def board_look(v: Any) -> dict[str, Any] | None:
    """A starboard's look, shape-checked as the editor's ``sbNormLook``
    checks it: its grid and its starting star."""
    if not isinstance(v, dict):
        return None
    out: dict[str, Any] = {}
    if v.get("grid") in ("dots", "lines", "graph"):
        out["grid"] = v["grid"]
    gs = v.get("gs")
    if not isinstance(gs, bool) and gs in (0.5, 2):
        out["gs"] = gs
    go = v.get("go")
    if (isinstance(go, (int, float)) and not isinstance(go, bool)
            and 1 <= go <= 100):
        out["go"] = round(go)
    for k in ("gc", "sc"):
        c = v.get(k)
        if isinstance(c, str) and 0 < len(c) <= 80:
            out[k] = c
    for k in ("ge", "so", "sv"):
        if v.get(k):
            out[k] = 1
    if v.get("sz") in ("s", "l"):
        out["sz"] = v["sz"]
    if v.get("sp") == "tl":
        out["sp"] = "tl"
    return out or None


def page_numbers(v: Any) -> dict[str, Any] | None:
    """A logbook's page numbers by section, shape-checked as the editor's
    ``lbPnNorm`` checks them: ``f`` the format, ``s`` the number the
    section's first page has."""
    if not isinstance(v, dict):
        return None
    out: dict[str, Any] = {}
    for sid, e in v.items():
        if not (isinstance(sid, str) and isinstance(e, dict)
                and re.fullmatch(r"[A-Za-z0-9_-]{0,40}", sid)):
            continue
        o: dict[str, Any] = {}
        if e.get("f") in ("i", "I", "a", "A"):
            o["f"] = e["f"]
        s = e.get("s")
        if (isinstance(s, (int, float)) and not isinstance(s, bool)
                and 0 <= s <= 9999 and s == int(s)):
            o["s"] = int(s)
        if o:
            out[sid] = o
    return out or None


def _margin(v: Any) -> bool:
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v) and 0 <= v <= 500)


def section_pages(v: Any) -> dict[str, Any] | None:
    """A logbook's sections' own page set-up, shape-checked as the editor's
    ``lbSpNorm`` checks it: ``pg`` a page id, ``m`` the margins in mm,
    ``cols`` 2 or 3 columns, ``fp`` 1 for a first page of its own."""
    if not isinstance(v, dict):
        return None
    out: dict[str, Any] = {}
    for sid, e in v.items():
        if not (isinstance(sid, str) and isinstance(e, dict)
                and re.fullmatch(r"[A-Za-z0-9_-]{0,40}", sid)):
            continue
        o: dict[str, Any] = {}
        pg = e.get("pg")
        if isinstance(pg, str) and re.fullmatch(r"[A-Za-z0-9.]{1,24}", pg):
            o["pg"] = pg
        m = e.get("m")
        if isinstance(m, dict) and all(_margin(m.get(k)) for k in "trbl"):
            o["m"] = {k: m[k] for k in "trbl"}
        cols = e.get("cols")
        if cols in (2, 3) and not isinstance(cols, bool):
            o["cols"] = int(cols)
        fp = e.get("fp")
        if fp is True or (_margin(fp) and fp == 1):
            o["fp"] = 1
        if o:
            out[sid] = o
    return out or None


#: the parts of a logbook its word count can leave out
WORD_COUNT_PARTS = ("tbl", "cite", "fn", "box", "bib", "toc")


def word_count(v: Any) -> dict[str, Any] | None:
    """What a logbook's word count leaves out and its word limit,
    shape-checked as the editor's ``lbWcNorm`` checks them: ``off`` the
    headings not counted, ``no`` the parts not counted, ``n`` the limit and
    ``lim`` a limit for one heading's words."""
    if not isinstance(v, dict):
        return None

    def limit(x: Any) -> int:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            return 0
        return int(x) if 1 <= x <= 9_999_999 else 0

    def heading(x: str) -> str:
        return " ".join(x.replace(chr(0x200B), "").split()).lower()[:80]

    out: dict[str, Any] = {}
    if limit(v.get("n")):
        out["n"] = limit(v.get("n"))
    off: list[str] = []
    listed = v.get("off")
    for name in listed if isinstance(listed, list) else []:
        if isinstance(name, str) and heading(name) not in off and len(off) < 60:
            off.append(heading(name))
    if off:
        out["off"] = off
    left_out = v.get("no")
    parts = [k for k in WORD_COUNT_PARTS
             if isinstance(left_out, list) and k in left_out]
    if parts:
        out["no"] = parts
    limits: dict[str, int] = {}
    if isinstance(v.get("lim"), dict):
        for name, n in v["lim"].items():
            if isinstance(name, str) and limit(n) and len(limits) < 60:
                limits[heading(name)] = limit(n)
    if limits:
        out["lim"] = limits
    return out or None


def named_values(v: Any) -> list[dict[str, str]] | None:
    """A file's named values, shape-checked as the editor's ``valNorm``
    checks them: each name a name and there once, each value one line of
    at most 200 characters."""
    if not isinstance(v, list):
        return None
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in v:
        if not isinstance(item, dict) or len(out) >= 300:
            continue
        name, says = item.get("n"), item.get("v")
        if not isinstance(name, str) or name in seen or not re.fullmatch(
                r"[A-Za-z][A-Za-z0-9_.-]{0,31}", name):
            continue
        if isinstance(says, bool) or not isinstance(
                says, (str, int, float)):
            continue
        line = " ".join(str(says).split())[:200]
        if not line:
            continue
        seen.add(name)
        out.append({"n": name, "v": line})
    return out or None


def paint(v: Any) -> dict[str, Any] | None:
    """A picture or a pattern that fills something (a slide's page),
    shape-checked as the editor's ``fpNorm`` checks it."""
    if not isinstance(v, dict):
        return None

    def num(x: Any, lo: int, hi: int, d: int) -> int:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            return d
        return max(lo, min(hi, round(x)))

    def col(x: Any, d: str) -> str:
        return x.strip() if isinstance(x, str) and re.fullmatch(
            r"#[0-9a-fA-F]{3,8}|@[\w-]{1,40}|rgba?\([\d\s.,%]+\)",
            x.strip()) else d

    if v.get("k") == "pat":
        if not re.fullmatch(r"[A-Za-z]{3,12}\d{0,2}", str(v.get("p") or "")):
            return None
        return {"k": "pat", "p": v["p"], "f": col(v.get("f"), "#000000"),
                "b": col(v.get("b"), "#ffffff")}
    src = v.get("src")
    if v.get("k") != "pic" or not isinstance(src, str) or not src.startswith(
            "data:image/"):
        return None
    o: dict[str, Any] = {"k": "pic", "src": src,
                         "w": num(v.get("w"), 1, 30000, 100),
                         "h": num(v.get("h"), 1, 30000, 100)}
    if isinstance(v.get("c"), str) and re.fullmatch(
            r"#[0-9a-fA-F]{6}", v["c"]):
        o["c"] = v["c"]
    if isinstance(v.get("okey"), str) and v["okey"]:
        o["okey"] = v["okey"]
    if v.get("t"):
        o["t"] = 1
        if num(v.get("s"), 5, 800, 100) != 100:
            o["s"] = num(v.get("s"), 5, 800, 100)
    for k in ("x", "y"):
        if num(v.get(k), -100, 100, 0):
            o[k] = num(v.get(k), -100, 100, 0)
    return o


def equation_numbers(v: Any) -> dict[str, Any] | None:
    """How a file's equations are numbered, shape-checked as the editor's
    ``eqnoNorm`` checks it: ``s`` "l" on the left, ``by`` "sec" counted in
    each section, ``br`` "sq" or "no" for [1] or 1."""
    if not isinstance(v, dict):
        return None
    out: dict[str, Any] = {}
    if v.get("s") == "l":
        out["s"] = "l"
    if v.get("by") == "sec":
        out["by"] = "sec"
    if v.get("br") in ("sq", "no"):
        out["br"] = v["br"]
    return out or None


def furniture(v: dict[str, Any]) -> dict[str, Any]:
    """A header or footer, with the text of its even pages and of its first
    page, shape-checked as the editor's ``lbEvenNorm`` checks them."""
    if "even" not in v and "first" not in v:
        return v
    out = {k: x for k, x in v.items() if k not in ("even", "first")}
    for p in ("even", "first"):
        e = v.get(p)
        if isinstance(e, dict) and isinstance(e.get("text"), str):
            out[p] = {"text": e["text"]}
            if e.get("align") in ("center", "right"):
                out[p]["align"] = e["align"]
    return out


def _collection_ride(on: Any) -> dict[str, Any] | None:
    """Where a text box or shape rides the box it was put on (that box's id
    and px from its top-left), or None."""
    if not isinstance(on, dict):
        return None
    if not isinstance(on.get("id"), str) or not on["id"]:
        return None
    x, y = _col_num(on.get("x")), _col_num(on.get("y"))
    if x is None or y is None:
        return None
    return {"id": on["id"], "x": _col_round(min(1e6, max(-1e6, x))),
            "y": _col_round(min(1e6, max(-1e6, y)))}


def _collection_ride_norm(items: list[dict[str, Any]]) -> None:
    """A box rides only a box that is there, is not itself and does not
    ride another (colRideNorm)."""
    ids = {it.get("id") for it in items}
    riding = {it.get("id") for it in items if "on" in it}
    for it in items:
        on = it.get("on")
        if on and (on["id"] not in ids or on["id"] == it.get("id")
                   or on["id"] in riding):
            del it["on"]


def _collection_item(it: Any, top: bool) -> dict[str, Any] | None:
    """One collection item, shape-checked: a collected cell (a ref, with
    the card's own facts in `meta`), a note of your own (`md`), or, at the
    top level only, a text box, a shape or a picture (its bytes as a
    data:image URI in `src`, `ar` its height over its width, `title`).
    `under`, what is linked beneath an item, is one level deep."""
    if not isinstance(it, dict):
        return None
    out: dict[str, Any] = {}
    if isinstance(it.get("id"), str) and it["id"]:
        out["id"] = it["id"]
    if it.get("k") == "note":
        out["k"] = "note"
        out["md"] = it["md"] if isinstance(it.get("md"), str) else ""
    elif it.get("k") in ("text", "shape", "pic"):
        if not top:
            return None
        out["k"] = it["k"]
        if it["k"] == "text":
            out["md"] = it["md"] if isinstance(it.get("md"), str) else ""
            if _col_hex(it.get("bgc")):
                out["bgc"] = _col_hex(it.get("bgc"))
        elif it["k"] == "pic":
            # its own bytes only: nothing is fetched from anywhere
            src = it.get("src")
            if not (isinstance(src, str) and src.startswith("data:image/")):
                return None
            out["src"] = src
            ar = _col_num(it.get("ar"))
            if ar is not None and ar > 0:
                out["ar"] = _col_round(min(20.0, max(0.05, ar)) * 1e4) / 1e4
            if isinstance(it.get("title"), str) and it["title"]:
                out["title"] = it["title"]
        else:
            out["shape"] = it["shape"] if it.get("shape") in _COL_SHAPES \
                else "rect"
            if _col_hex(it.get("fillc")):
                out["fillc"] = _col_hex(it.get("fillc"))
        if _col_hex(it.get("color")):
            out["color"] = _col_hex(it.get("color"))
        on = _collection_ride(it.get("on"))
        if on:
            out["on"] = on
    elif isinstance(it.get("ref"), str) and it["ref"]:
        out["k"] = "cell"
        out["ref"] = it["ref"]
        for key in ("src", "title", "cap"):
            if isinstance(it.get(key), str) and it[key]:
                out[key] = it[key]
        if isinstance(it.get("meta"), dict):
            meta = {k: v for k, v in it["meta"].items()
                    if k in _COL_META_KEYS
                    and isinstance(v, (str, int, float))}
            if meta:
                out["meta"] = meta
    else:
        return None
    # a text box, shape or picture has nothing linked under it
    if top and isinstance(it.get("under"), list) \
            and out["k"] not in ("text", "shape", "pic"):
        under = [u for u in (_collection_item(x, False)
                             for x in it["under"]) if u]
        if under:
            out["under"] = under
    # only a top-level item has a place of its own on the canvas; what is
    # linked under it rides in its box
    box = _collection_box(it.get("box"), out["k"]) if top else None
    if box:
        out["box"] = box
    # a box's own animations, using the deck's names
    if top:
        if it.get("anim") in _COL_ANIM_FX:
            out["anim"] = it["anim"]
        if it.get("motion") in _COL_MOTIONS:
            out["motion"] = it["motion"]
        o = it.get("out")
        if o is True or (type(o) in (int, float) and o == 1):
            out["out"] = 1
        # what you say while the box is on screen, as it plays
        if isinstance(it.get("say"), str) and it["say"].strip():
            out["say"] = it["say"][:4000]
    if it.get("fold"):
        out["fold"] = 1
    if _above_zero(it.get("at")):
        out["at"] = it["at"]
    return out


def _collection_link(col: Any) -> dict[str, Any] | None:
    """A deck's link to its collection: {name, under, sig, known}, the name
    required, `under` one of the three answers, `sig` a hash, `known` the
    ids of the boxes it has taken (made into slides or left out), so a box
    left out is not offered back as new."""
    if not isinstance(col, dict):
        return None
    name = col.get("name")
    if not isinstance(name, str) or not name:
        return None
    out: dict[str, Any] = {"name": name}
    if col.get("under") in ("slides", "notes", "none"):
        out["under"] = col["under"]
    if isinstance(col.get("sig"), str) and col["sig"]:
        out["sig"] = col["sig"]
    if isinstance(col.get("known"), list):
        out["known"] = [x for x in col["known"]
                        if isinstance(x, str) and x]
    return out


def _collection_entry(p: dict[str, Any]) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": str(p.get("name") or "collection"),
                             "kind": "collection", "slides": []}
    items = [i for i in (_collection_item(x, True)
                         for x in _list(p.get("items"))) if i]
    _collection_ride_norm(items)
    entry["items"] = items
    # "canvas" lays it out in both directions; absent is the feed
    if p.get("layout") == "canvas":
        entry["layout"] = "canvas"
    # how the canvas plays its boxes in
    play = _collection_play(p.get("play"))
    if play:
        entry["play"] = play
    if isinstance(p.get("folder"), str) and p["folder"].strip():
        entry["folder"] = p["folder"].strip()
    if isinstance(p.get("emb"), dict):
        emb = {k: v for k, v in p["emb"].items()
               if isinstance(k, str) and isinstance(v, dict)
               and isinstance(v.get("html"), str) and v["html"]}
        if emb:
            entry["emb"] = emb
    return entry

def _ink_stroke(st: Any) -> dict[str, Any] | None:
    """One stroke of a lecture's ink, as the editor's ``lecStroke`` checks
    it: pen or highlighter, a hex colour, a width and its points."""
    if not isinstance(st, dict) or not isinstance(st.get("pts"), list):
        return None
    col, sw = st.get("c"), st.get("sw")
    if not (isinstance(col, str)
            and re.fullmatch(r"#[0-9A-Fa-f]{3,8}", col)):
        return None
    if not (isinstance(sw, (int, float)) and not isinstance(sw, bool)
            and 0 < sw <= 200):
        return None
    pts = [[round(float(q[0]), 2), round(float(q[1]), 2)] for q in st["pts"]
           if isinstance(q, list) and len(q) >= 2
           and all(_col_num(v) is not None for v in q[:2])][:8000]
    if not pts:
        return None
    return {"t": "hl" if st.get("t") == "hl" else "pen", "c": col, "sw": sw,
            "pts": pts}


def lectures(raw: Any) -> list[dict[str, Any]]:
    """The ink kept of a presentation's lectures, shape-checked as the
    editor's ``lecNorm`` checks it: each {id, at, name, seen, b, sl}. These
    are the slides that were shown, the boards of ink {sid, n, k, ink}, and
    the slides with ink as they were, each a slide like any other."""
    out: list[dict[str, Any]] = []
    for lec in _list(raw):
        if not isinstance(lec, dict):
            continue
        lid = lec.get("id")
        if not (isinstance(lid, str)
                and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", lid)):
            continue
        boards: list[dict[str, Any]] = []
        for b in _list(lec.get("b")):
            if not (isinstance(b, dict) and isinstance(b.get("sid"), str)
                    and b["sid"]):
                continue
            ink = [s for s in map(_ink_stroke, _list(b.get("ink"))) if s]
            if not ink:
                continue
            boards.append({"sid": b["sid"], **{
                k: int(b[k]) if _above_zero(b.get(k)) else 0
                for k in ("n", "k")}, "ink": ink})
        if not boards:
            continue
        at: Any = lec.get("at")
        got: dict[str, Any] = {"id": lid,
                               "at": int(at) if _above_zero(at) else 0}
        name = lec.get("name")
        if isinstance(name, str) and name.strip():
            got["name"] = name.strip()[:80]
        got["seen"] = [x for x in _list(lec.get("seen"))
                       if isinstance(x, str) and x]
        got["b"] = boards
        mine = {b["sid"] for b in boards}
        kept = lec.get("sl")
        sl: dict[str, Any] = {}
        if isinstance(kept, dict):
            for sid, s in kept.items():
                if sid not in mine or not isinstance(s, dict):
                    continue
                one = as_presentations([{"name": "-", "slides": [s]}])
                if one and one[0]["slides"]:
                    sl[sid] = {**one[0]["slides"][0], "sid": sid}
        got["sl"] = sl
        out.append(got)
    return out


def brand_kit(raw: Any) -> dict[str, Any] | None:
    """The brand kit a presentation uses, whole, or ``None`` for what is
    not one. The shape is checked here and each value where deck.js reads
    it (``kitNorm``): a colour is ``#rrggbb``, a font a family's name, a
    picture a ``data:`` image."""
    if not isinstance(raw, dict):
        return None
    kid = raw.get("id")
    if not isinstance(kid, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,40}", kid):
        return None
    v: Any = raw.get("v")
    kit: dict[str, Any] = {
        "id": kid, "name": str(raw.get("name") or "Brand kit")[:60],
        "v": int(v) if _above_zero(v) and v >= 1 else 1,
        "colours": [c for c in _list(raw.get("colours"))
                    if isinstance(c, dict) and isinstance(c.get("c"), str)
                    and re.fullmatch(r"#[0-9A-Fa-f]{6}", c["c"])]}
    if isinstance(raw.get("rad"), (int, float)) and not isinstance(
            raw.get("rad"), bool):
        kit["rad"] = raw["rad"]
    for key, want in (("fonts", "name"), ("types", "id"), ("pics", "src")):
        got = [x for x in _list(raw.get(key))
               if isinstance(x, dict) and isinstance(x.get(want), str)
               and x[want]]
        if key == "pics":
            got = [x for x in got if x["src"].startswith("data:image/")]
        if got:
            kit[key] = got
    styles = raw.get("styles")
    if isinstance(styles, dict):
        st = {k: s for k, s in styles.items() if isinstance(s, dict)}
        if st:
            kit["styles"] = st
    if raw.get("np"):
        kit["np"] = 1
    return kit


def _binder_entry(p: dict[str, Any]) -> dict[str, Any]:
    """A binder names presentations, in order (``members``), not slides.
    Each member is a presentation of its own; ``own`` marks a copy kept in
    the binder. Kept field by field like every other kind, so a key this
    does not name is lost on the next project save."""
    entry: dict[str, Any] = {"name": str(p.get("name") or "binder"),
                             "kind": "binder", "slides": []}
    members: list[dict[str, Any]] = []
    seen: set[str] = set()
    raw = p.get("members")
    for m in raw if isinstance(raw, list) else []:
        if not isinstance(m, dict):
            continue
        deck = m.get("deck")
        if not isinstance(deck, str) or not deck or deck in seen:
            continue
        seen.add(deck)
        # ro: a copy kept read only in the folder; src: the file a copy was
        # copied from
        if m.get("own"):
            mo: dict[str, Any] = {"deck": deck, "own": 1}
            if m.get("ro"):
                mo["ro"] = 1
            src = m.get("src")
            if isinstance(src, str) and src and src != deck:
                mo["src"] = src
        else:
            mo = {"deck": deck}
        # kept out of the tabs (deck.js binderNorm keeps it)
        if m.get("hide"):
            mo["hide"] = 1
        # the folder of the project it sits in
        loc = project_path(m.get("loc"))
        if loc:
            mo["loc"] = loc
        members.append(mo)
    entry["members"] = members
    # the presentation last on screen; '' when none, as deck.js keeps it
    entry["at"] = p["at"] if isinstance(p.get("at"), str) else ""
    if isinstance(p.get("folder"), str) and p["folder"].strip():
        entry["folder"] = p["folder"].strip()
    # a folder's custom shows, kept as deck.js folderShowsNorm keeps them
    shows = _folder_shows(p.get("shows"))
    if shows:
        entry["shows"] = shows
    # deck.js keeps these on the record too; without them here a project
    # save in the desktop app drops them
    if p.get("one"):
        entry["one"] = 1
    # the brand kit its new presentations start with, by id
    if isinstance(p.get("kit"), str) and re.fullmatch(
            r"[A-Za-z0-9_-]{1,40}", p["kit"]):
        entry["kit"] = p["kit"]
    # how File control is shown to people, and the line under its name there
    if p.get("look") in ("list", "spot"):
        entry["look"] = p["look"]
    if isinstance(p.get("about"), str) and p["about"]:
        entry["about"] = p["about"]
    gone = [g for g in _list(p.get("gone")) if isinstance(g, str) and g
            and g not in seen]
    if gone:
        entry["gone"] = list(dict.fromkeys(gone))
    # a project's folders, and its files that are not presentations
    dirs = sorted({d for d in (project_path(x)
                               for x in _list(p.get("dirs"))) if d})
    if dirs:
        entry["dirs"] = dirs
    files = project_files(p.get("files"))
    if files:
        entry["files"] = files
    # each picture's notes, and the photo albums
    ids = {f["id"] for f in files}
    notes = picture_notes(p.get("pnotes"), ids)
    if notes:
        entry["pnotes"] = notes
    albums = project_albums(p.get("albums"), ids)
    if albums:
        entry["albums"] = albums
    return entry


_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")
_NOTE_KEY = re.compile(r"f:[A-Za-z0-9_-]{1,40}|s:[a-z0-9]{1,16}")
_TAB_ID = re.compile(r"[A-Za-z0-9_-]{1,16}")


def picture_notes(raw: Any, file_ids: set[str] | None = None
                  ) -> dict[str, list[dict[str, str]]]:
    """A project's notes on its pictures, as deck.js ``pnNorm`` keeps them:
    ``{key: [{id, name, text}]}``, a picture file keyed ``f:`` and its id,
    a picture held only inside a presentation ``s:`` and a short hash.
    Each picture has at most twelve tabs, each id once; a name is 1 to 60
    UTF-16 units, ``Notes`` otherwise. With ``file_ids``, the notes of a
    file the project no longer has are dropped (the parity test runs
    both)."""
    out: dict[str, list[dict[str, str]]] = {}
    if not isinstance(raw, dict):
        return out
    for key in sorted(k for k in raw if isinstance(k, str)):
        if not _NOTE_KEY.fullmatch(key):
            continue
        if file_ids is not None and key[0] == "f" and key[2:] not in file_ids:
            continue
        tabs: list[dict[str, str]] = []
        seen: set[str] = set()
        for t in _list(raw[key]):
            if not isinstance(t, dict) or len(tabs) >= 12:
                continue
            tid = t.get("id")
            if (not isinstance(tid, str) or not _TAB_ID.fullmatch(tid)
                    or tid in seen):
                continue
            seen.add(tid)
            name = t.get("name")
            text = t.get("text")
            tabs.append({
                "id": tid,
                "name": name if isinstance(name, str) and name
                and _units(name) <= 60 else "Notes",
                "text": text if isinstance(text, str) else ""})
        if tabs:
            out[key] = tabs
    return out


def project_albums(raw: Any, file_ids: set[str] | None = None
                   ) -> list[dict[str, Any]]:
    """A project's photo albums, as deck.js ``albNorm`` keeps them:
    ``[{id, name, loc, pics}]``, each id once; a name of 1 to 80 UTF-16
    units (``Photo album`` otherwise); ``loc`` the folder it sits in, made
    as a project path is, absent at the top; ``pics`` the pictures in it
    by file id, in order, each once and, with ``file_ids``, only files the
    project has."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for a in _list(raw):
        if not isinstance(a, dict):
            continue
        aid = a.get("id")
        if not isinstance(aid, str) or not _ID.fullmatch(aid) or aid in seen:
            continue
        seen.add(aid)
        name = a.get("name")
        o: dict[str, Any] = {
            "id": aid,
            "name": name if isinstance(name, str) and name
            and _units(name) <= 80 else "Photo album"}
        loc = project_path(a.get("loc"))
        if loc:
            o["loc"] = loc
        pics: list[str] = []
        for pid in _list(a.get("pics")):
            if isinstance(pid, str) and pid not in pics and (
                    file_ids is None or pid in file_ids):
                pics.append(pid)
        o["pics"] = pics
        out.append(o)
    return out


def project_path(raw: Any) -> str:
    """A path inside a project (``images/map.png``), made the way deck.js
    ``projPathNorm`` makes one: forward slashes, no empty, ``.`` or ``..``
    parts, none of the characters a file name may not hold, no name Windows
    keeps for a device, at most twelve parts of eighty characters (the
    parity test runs both). A long name keeps its ending, which says what
    the file is."""
    if not isinstance(raw, str):
        return ""

    def cut(part: str) -> str:
        found = (re.search(r"\.[A-Za-z0-9]{1,8}\Z", part)
                 if len(part) > 80 else None)
        end = found.group(0) if found else ""
        return part[:80 - len(end)] + end

    out: list[str] = []
    for seg in raw.replace("\\", "/").split("/"):
        s = re.sub(r'[\x00-\x1f<>:"|?*]', "", seg).strip()
        if not s or s in (".", ".."):
            continue
        out.append(cut(device_safe(cut(s))))
    return "/".join(out[:12])


def project_files(raw: Any) -> list[dict[str, Any]]:
    """A project's files that are not presentations (pictures, references,
    text), as deck.js ``projFilesNorm`` keeps them: an id, a path, a type,
    its size and pixel size, a text file's text, and a picture's bytes
    (``data``) while they travel."""
    out: list[dict[str, Any]] = []
    ids: set[str] = set()
    paths: set[str] = set()
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict):
            continue
        fid = f.get("id")
        path = project_path(f.get("path"))
        if (not isinstance(fid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",
                                                         fid)
                or not path or fid in ids or path.lower() in paths):
            continue
        ids.add(fid)
        paths.add(path.lower())
        o: dict[str, Any] = {"id": fid, "path": path}
        t = f.get("type")
        o["type"] = t if isinstance(t, str) and len(t) < 80 else \
            "application/octet-stream"
        for k in ("size", "w", "h"):
            v = _project_count(f.get(k))
            if v is not None:
                o[k] = v
        if isinstance(f.get("text"), str):
            o["text"] = f["text"]
        src = project_file_from(f.get("from"))
        if src:
            o["from"] = src
        # a picture's label, for references before it is placed
        lbl = f.get("lbl")
        if isinstance(lbl, str):
            names: list[str] = []
            for n in lbl.split():
                if re.fullmatch(r"[A-Za-z0-9:._/+-]{1,64}", n) and n not in names:
                    names.append(n)
            if names:
                o["lbl"] = " ".join(names[:8])
        d = f.get("data")
        if isinstance(d, str) and d.startswith("data:"):
            o["data"] = d
        out.append(o)
    return out


def _project_count(v: Any) -> int | None:
    """A size, a pixel size or a time on a project file: a finite number
    at least 0, rounded as deck.js rounds it (``Math.floor(v+0.5)``). An
    infinity would otherwise reach ``int(round(inf))`` and stop the save."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    try:
        x = float(v)
    except OverflowError:
        return None
    if not math.isfinite(x) or x < 0:
        return None
    return int(math.floor(x + 0.5))


def _units(s: str) -> int:
    """A string's length as JavaScript counts it, in UTF-16 units."""
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def project_file_from(raw: Any) -> dict[str, Any] | None:
    """Where a project file was taken from: a file of this computer
    ``{k:'file', name, mod, size}`` or a notebook's figure ``{k:'nb', ref,
    page, title, nbpath, nbtitle, mod, sig}``, as deck.js ``projFromNorm``
    keeps it (the parity test runs both). A string over 300 UTF-16 units
    drops that field rather than being cut short; ``page`` is a whole
    number 0-99 (1.0 counts as 1); ``sig`` a short base-36 hash; any other
    key is dropped; and without its name (a file) or its ``stem::anchor``
    (a figure) the whole of it is dropped."""
    if not isinstance(raw, dict):
        return None
    k = raw.get("k")
    if k not in ("file", "nb"):
        return None
    o: dict[str, Any] = {"k": k}
    for x in (("name",) if k == "file" else ("ref", "title", "nbpath",
                                              "nbtitle")):
        v = raw.get(x)
        if isinstance(v, str) and v and _units(v) <= 300:
            o[x] = v
    if k == "file" and "name" not in o:
        return None
    if k == "nb" and "::" not in o.get("ref", ""):
        return None
    for x in (("mod", "size") if k == "file" else ("mod",)):
        v = _project_count(raw.get(x))
        if v is not None:
            o[x] = v
    if k == "nb":
        p = raw.get("page")
        if not isinstance(p, bool) and isinstance(p, (int, float)):
            try:
                whole = math.isfinite(float(p)) and float(p) == int(p)
            except (OverflowError, ValueError):
                whole = False
            if whole and 0 <= p <= 99:
                o["page"] = int(p)
        sig = raw.get("sig")
        if isinstance(sig, str) and re.fullmatch(r"[a-z0-9]{1,16}", sig):
            o["sig"] = sig
    return o


def _folder_shows(raw: Any) -> list[dict[str, Any]]:
    """A folder's custom shows, ``[{id, name, runs}]``, each run a stretch
    of one file's slides ``{deck, a, b}`` named by the slides' ``sid``. The
    same rules as deck.js ``folderShowsNorm`` (the parity test runs
    both)."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for s in raw if isinstance(raw, list) else []:
        if not isinstance(s, dict):
            continue
        sid = s.get("id")
        if not isinstance(sid, str) or not sid or sid in seen:
            continue
        seen.add(sid)
        runs: list[dict[str, str]] = []
        rr = s.get("runs")
        for r in rr if isinstance(rr, list) else []:
            if not isinstance(r, dict):
                continue
            deck, a, b = r.get("deck"), r.get("a"), r.get("b")
            if not isinstance(deck, str) or not deck:
                continue
            # a run that is one file's own custom show (its cut)
            cut = r.get("cut")
            if isinstance(cut, str) and cut:
                runs.append({"deck": deck, "cut": cut})
                continue
            if not isinstance(a, str) or not a:
                continue
            runs.append({"deck": deck, "a": a,
                         "b": b if isinstance(b, str) and b else a})
        name = s.get("name")
        name = (name.strip() if isinstance(name, str) and name.strip()
                else "Custom show")
        out.append({"id": sid, "name": name[:120], "runs": runs})
    return out


def plain_presentations(obj: Any) -> list:
    """:func:`as_presentations` for the places that keep presentations as a
    plain list and are never written with each long string stored once: a
    notebook's own metadata, and the desktop app's ``junoview_project.json``.

    A packed (form 2) object found there was not written by Junoview, and
    what it unpacks to is its entries times their names, which the
    notebook's size does not bound: a 1 MB notebook could cost the server
    gigabytes. So it is not read there and gives no presentations. A saved
    file is :func:`deck_json`'s to read, with a ``limit``.
    """
    return [] if is_packed(obj) else as_presentations(_finite(obj))


def as_presentations(obj: Any, limit: int | None = UNPACKED_CAP) -> list:
    """Normalize saved presentation data to [{name, slides}, ...].

    Accepts the current schema (a list, or {"presentations": [...]}) plus
    the legacy single-deck schema ({"slides": [{kind, anchor, beside}]}),
    whose card slides are converted to pane layouts. Slides may carry
    free annotations (text boxes / arrows / rects) and title-slide text.

    A saved file's own JSON as parsed, with each long string written once
    (``"junoview": 2``), is read as the presentations it holds with every
    string back where it is used, from a copy: what was passed in is left
    untouched. (:func:`deck_json` already returns the plain form; this is
    for a caller that parsed the file itself.) ``limit`` is
    ``deck_pack.unpack``'s: the most the strings may come to, each counted
    everywhere it is used. It defaults to ``deck_pack.UNPACKED_CAP``; past
    it ``deck_pack.TooLarge`` (a ``ValueError``) is raised, and ``None``
    allows a larger file of your own. Places whose data is never written
    packed use :func:`plain_presentations` instead.
    """
    if is_packed(obj):
        obj = unpack(copy.deepcopy(obj), limit)
    if isinstance(obj, list):
        pres = obj
    elif isinstance(obj, dict) and isinstance(obj.get("presentations"), list):
        pres = obj["presentations"]
    elif isinstance(obj, dict) and isinstance(obj.get("slides"), list):
        # carry the whole object, not a rebuilt {name, slides}, so a
        # single-deck file keeps its embedded snapshots and every other
        # deck-level key. The per-key allow-list below still decides what
        # survives.
        pres = [{**obj, "name": obj.get("name") or "deck"}]
    else:
        return []
    out = []
    for p in pres:
        if not isinstance(p, dict):
            continue
        # A custom view is not a slide deck: it is a saved, styled, filtered
        # view of one notebook, so it carries style / view / filters instead
        # of slides. It keeps an empty `slides` list so every consumer that
        # reaches for .slides still works. The entry is heterogeneous by
        # design: a name, a list of slides, and whichever of kind / nb /
        # style / view / filters / folder / page apply.
        entry: dict[str, Any]
        if p.get("kind") == "collection":
            # a collection is cells from any notebook plus notes of your
            # own, in order: `items`, not slides. Its kept copies ride in
            # `emb` as a deck's do.
            out.append(_collection_entry(p))
            continue
        if p.get("kind") == "binder":
            # a binder is presentations side by side, by name
            out.append(_binder_entry(p))
            continue
        if p.get("kind") == "view":
            entry = {"name": str(p.get("name") or "view"), "kind": "view",
                     "slides": []}
            if isinstance(p.get("nb"), str) and p["nb"].strip():
                entry["nb"] = p["nb"].strip()
            # `filters` is one-sided on purpose: deck.js normPres never
            # writes it back for a view, so keeping it here is tolerance for
            # hand-edited files, not schema drift. The parity test excludes
            # it.
            for key in ("style", "view", "filters"):
                if isinstance(p.get(key), dict):
                    entry[key] = p[key]
            if isinstance(p.get("folder"), str) and p["folder"].strip():
                entry["folder"] = p["folder"].strip()
            out.append(entry)
            continue
        if not isinstance(p.get("slides"), list):
            continue
        slides = []
        for s in p["slides"]:
            if not isinstance(s, dict):
                continue
            lay = s.get("layout")
            lay = lay if isinstance(lay, str) else ""
            if "panes" in s or lay in _LAYOUT_PANES:
                raw_panes = [a if isinstance(a, str) and a else None
                             for a in _list(s.get("panes"))]
                if lay not in _LAYOUT_PANES:
                    lay = {1: "full", 2: "halves"}.get(
                        len(raw_panes) or 1, "quarters")
                n = _LAYOUT_PANES[lay]
                panes = (raw_panes + [None] * n)[:n]
                slide: dict = {"layout": lay, "panes": panes}
                # Applying a modern template turns the old pane skeleton into
                # blank/free annotations. `lay` is the template id the
                # gallery reads back to keep the right card selected.
                if isinstance(s.get("lay"), str) and s["lay"].strip():
                    slide["lay"] = s["lay"].strip()
                if lay == "title":
                    slide["title"] = str(s.get("title") or "")
                    slide["sub"] = str(s.get("sub") or "")
                    for k in ("tprops", "sprops"):
                        if isinstance(s.get(k), dict):
                            slide[k] = s[k]
                if isinstance(s.get("annots"), list):
                    ann = [a for a in s["annots"] if isinstance(a, dict)]
                    if ann:
                        slide["annots"] = ann
                if isinstance(s.get("hidden"), list):
                    hid = [r for r in s["hidden"] if isinstance(r, str) and r]
                    if hid:
                        slide["hidden"] = hid
                # the name given to a version. This rebuild drops every key
                # it does not name, so an unlisted field does not survive a
                # project save.
                if isinstance(s.get("label"), str) and s["label"].strip():
                    slide["label"] = s["label"].strip()
                # the slide's label: the names a \ref finds it by (sl.label
                # is a version's name, and taken)
                page = paint(s.get("bgp"))
                if page:
                    slide["bgp"] = page
                if isinstance(s.get("lbl"), str) and s["lbl"].strip():
                    slide["lbl"] = s["lbl"].strip()
                # this slide's own page size, when it differs from the deck's
                if isinstance(s.get("page"), str) and s["page"].strip():
                    slide["page"] = s["page"].strip()
                # which section this slide belongs to. The tag is the whole
                # model (section order is read back off the slide list), so
                # losing it here loses the sections entirely, names and all.
                if isinstance(s.get("sec"), str) and s["sec"].strip():
                    slide["sec"] = s["sec"].strip()
                # the part this slide was copied from: without it the part's
                # copies read as the deck's own, and the next update would
                # add them a second time
                if isinstance(s.get("lk"), str) and s["lk"].strip():
                    slide["lk"] = s["lk"].strip()
                # the collection box this slide shows, and a hash of the
                # speaker notes it last took from it: how Update finds the
                # slide and tells those notes from yours
                for key in ("ci", "cs"):
                    if isinstance(s.get(key), str) and s[key]:
                        slide[key] = s[key]
                # ...and the parts of its box it was given ("" for none
                # is an answer too), so a part you deleted stays deleted
                if isinstance(s.get("cp"), str) and "ci" in slide:
                    slide["cp"] = s["cp"]
                # optional slides and named cuts. Both are membership stored
                # on the slide, so they survive every reorder; losing them
                # here would silently turn a deck's "20-minute version" back
                # into the full one.
                if s.get("opt"):
                    slide["opt"] = 1
                # a hidden slide never plays (PowerPoint's Hide Slide); this
                # is not the same as optional
                if s.get("hide"):
                    slide["hide"] = 1
                # a slide made for the rest of a references box
                if s.get("bibAuto"):
                    slide["bibAuto"] = 1
                # which version group this slide is in. The first of a
                # contiguous run sharing it is the main and nothing else is
                # stored, so a starred slide is just the one at the head.
                if isinstance(s.get("alt"), str) and s["alt"].strip():
                    slide["alt"] = s["alt"].strip()
                # how this slide arrives: "", "fade" or "move". "" is kept:
                # it is an explicit Cut inside a section that fades, and
                # dropping it would hand the slide back to the section on the
                # next load.
                if isinstance(s.get("trans"), str):
                    slide["trans"] = s["trans"].strip()
                # how long the transition takes, in seconds
                if _above_zero(s.get("tdur")):
                    slide["tdur"] = float(s["tdur"])
                # it moves on by itself after `adv` seconds, its clicks come
                # `advb` seconds apart, and (`advc`) a mouse click does not
                # move it on
                for k in ("adv", "advb"):
                    if _adv_sec(s.get(k)):
                        slide[k] = _adv_sec(s.get(k))
                if s.get("advc"):
                    slide["advc"] = 1
                # the slide's durable name, minted on first rehearsal. Losing
                # it would make rehearsals recorded before a project save
                # unattributable.
                if isinstance(s.get("sid"), str) and s["sid"].strip():
                    slide["sid"] = s["sid"].strip()
                if isinstance(s.get("cuts"), list) and s["cuts"]:
                    cuts = [c for c in s["cuts"]
                            if isinstance(c, str) and c]
                    if cuts:
                        slide["cuts"] = cuts
                # per-slide look, speaker notes and the time goal: the JS
                # normaliser (normPres) carries these, so this rebuild must
                # too or a project save would drop the speaker notes
                if isinstance(s.get("bg"), str) and s["bg"].strip():
                    slide["bg"] = s["bg"].strip()
                if isinstance(s.get("notes"), str) and s["notes"]:
                    slide["notes"] = s["notes"]
                # comments pinned to the slide or an object. They belong to
                # the working deck, like the notes: kept here or a project
                # save would lose them, and never drawn in the talk.
                if isinstance(s.get("comments"), list):
                    cms = [dict(c) for c in s["comments"]
                           if isinstance(c, dict)
                           and isinstance(c.get("text"), str) and c["text"]]
                    if cms:
                        slide["comments"] = cms
                # the slide's recorded narration: a reference into the
                # deck's media store; the bytes ride in p.media
                nar = s.get("narr")
                if (isinstance(nar, dict) and isinstance(nar.get("vkey"), str)
                        and nar["vkey"]):
                    slide["narr"] = {"vkey": nar["vkey"]}
                    if _above_zero(nar.get("dur")):
                        slide["narr"]["dur"] = nar["dur"]
                    # the clicks it was recorded with, [seconds, clicks
                    # shown]; an empty list is kept (it still says "moves on
                    # when the voice ends")
                    clk = nar.get("clk")
                    if isinstance(clk, list):
                        slide["narr"]["clk"] = [
                            [c[0], int(c[1])] for c in clk
                            if isinstance(c, list) and len(c) >= 2
                            and _narr_num(c[0]) and _narr_num(c[1])]
                    n0 = nar.get("n0")
                    if (isinstance(n0, (int, float)) and _narr_num(n0)
                            and n0 >= 1):
                        slide["narr"]["n0"] = int(n0)
                if _above_zero(s.get("goal")):
                    slide["goal"] = s["goal"]
                for k in ("border", "grpmeta"):
                    if isinstance(s.get(k), dict):
                        slide[k] = s[k]
                # which master this slide wears: a look it inherits live;
                # absent means none
                if isinstance(s.get("mast"), str) and s["mast"].strip():
                    slide["mast"] = s["mast"].strip()
                # the authored reading order: oids, first to last. Losing it
                # here would renumber the figures and rebuild every "one by
                # one" order top-to-bottom.
                if isinstance(s.get("rord"), list) and s["rord"]:
                    rord = [r for r in s["rord"]
                            if isinstance(r, str) and r]
                    if rord:
                        slide["rord"] = rord
                slides.append(slide)
            elif s.get("kind") == "card" and s.get("anchor"):   # legacy
                panes = [s["anchor"]] + [b for b in _list(s.get("beside"))
                                         if isinstance(b, str)][:3]
                lay = {1: "full", 2: "halves"}.get(len(panes), "quarters")
                slides.append({"layout": lay, "panes": panes})
        entry = {"name": str(p.get("name") or "deck"), "slides": slides}
        if isinstance(p.get("folder"), str) and p["folder"].strip():
            entry["folder"] = p["folder"].strip()
        # the collection this deck was made from (or into). The boxes it
        # links name their items in the slides' annots, which ride through
        # whole; without this they would point at nothing and Update from
        # the collection would have nowhere to go.
        col = _collection_link(p.get("col"))
        if col:
            entry["col"] = col
        if isinstance(p.get("page"), str) and p["page"].strip():
            entry["page"] = p["page"].strip()   # page-size preset id
        # a logbook (a document of running text) or a starboard (an endless
        # board) is a deck that edits differently; without its kind it would
        # come back as slides. Its running text, margins, starting point and
        # group ride with it, shape-checked as normPres checks them.
        if p.get("kind") in ("logbook", "starboard"):
            entry["kind"] = p["kind"]
        # a notes page: its notes and its labels
        if p.get("kind") == "notes":
            entry["kind"] = "notes"
            entry["cards"], labels = note_cards(p)
            if labels:
                entry["labels"] = labels
            ntypes = note_types(p)          # the types its notes may have
            if ntypes:
                entry["ntypes"] = ntypes
            nboard = note_board(p)          # its board columns
            if nboard:
                entry["nboard"] = nboard
            nviews = note_views(p)          # its saved views
            if nviews:
                entry["nviews"] = nviews
            ntbl = note_tables(p)           # its tables' layouts
            if ntbl:
                entry["ntbl"] = ntbl
        flow = p.get("flow")
        if isinstance(flow, dict):
            fl: dict[str, Any] = {"k": "text", "text": str(flow.get("text") or "")}
            if isinstance(flow.get("html"), str) and flow["html"]:
                fl["html"] = flow["html"]
            entry["flow"] = fl
        # each further section's own running text, by section id
        flows = p.get("flows")
        if isinstance(flows, dict):
            fls: dict[str, Any] = {}
            for sid, f in flows.items():
                if (isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", sid)
                        and isinstance(f, dict)):
                    o: dict[str, Any] = {"k": "text", "text": str(f.get("text") or "")}
                    if isinstance(f.get("html"), str) and f["html"]:
                        o["html"] = f["html"]
                    fls[sid] = o
            if fls:
                entry["flows"] = fls
        if p.get("lbtrack"):   # its changes are tracked
            entry["lbtrack"] = 1
        if p.get("lbhn"):   # its headings are numbered
            entry["lbhn"] = 1
        fonts = p.get("lbfont")   # its typefaces: words', headings'
        if isinstance(fonts, dict):
            faces = {k: v.strip()[:80] for k, v in fonts.items()
                     if k in ("t", "h") and isinstance(v, str)
                     and v.strip()}
            if faces:
                entry["lbfont"] = faces
        numbers = page_numbers(p.get("lbpn"))   # page numbering
        if numbers:
            entry["lbpn"] = numbers
        own = section_pages(p.get("lbsp"))   # a section's own page set-up
        if own:
            entry["lbsp"] = own
        if p.get("lbeo"):   # odd and even pages' headers
            entry["lbeo"] = 1
        if p.get("lbhy"):   # hyphenated text
            entry["lbhy"] = 1
        lnum = p.get("lbln")   # numbered lines
        if isinstance(lnum, dict) and lnum.get("m") in ("doc", "page", "sec"):
            every = lnum.get("n")
            entry["lbln"] = {"m": lnum["m"], "n": int(every) if isinstance(
                every, (int, float)) and not isinstance(every, bool)
                and 1 <= every <= 100 else 1}
        # what Proofread has been told to ignore, by the words' keys
        ignored = p.get("lbok")
        if isinstance(ignored, list):
            keys: list[str] = []
            for key in ignored:
                if (isinstance(key, str) and key and len(key) <= 120
                        and key not in keys and len(keys) < 400):
                    keys.append(key)
            if keys:
                entry["lbok"] = keys
        counted = word_count(p.get("lbwc"))   # its word count and limit
        if counted:
            entry["lbwc"] = counted
        named = named_values(p.get("vals"))   # its named values
        if named:
            entry["vals"] = named
        lang = p.get("lblang")
        if isinstance(lang, str) and re.fullmatch(
                r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8}){0,3}", lang):
            entry["lblang"] = lang
        # the versions of a logbook's pages
        lbver = p.get("lbver")
        if isinstance(lbver, dict):
            vers: dict[str, Any] = {}
            for gid, g in lbver.items():
                if not (isinstance(gid, str)
                        and re.fullmatch(r"[A-Za-z0-9_-]{1,24}", gid)
                        and isinstance(g, dict) and isinstance(g.get("v"), list)):
                    continue
                vs = [{"name": str(v.get("name") or "Version")[:60],
                       "html": str(v.get("html") or "")}
                      for v in g["v"] if isinstance(v, dict)]
                if len(vs) < 2:
                    continue
                on = g.get("on")
                on = on if isinstance(on, int) and not isinstance(on, bool) else 0
                vers[gid] = {"on": max(0, min(len(vs) - 1, on)), "v": vs}
            if vers:
                entry["lbver"] = vers
        # a logbook's footnotes, by the id their mark names
        lbfn = p.get("lbfn")
        if isinstance(lbfn, dict):
            fns = {nid: {"t": str(f.get("t") or "")} for nid, f in lbfn.items()
                   if isinstance(nid, str)
                   and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", nid)
                   and isinstance(f, dict)}
            if fns:
                entry["lbfn"] = fns
        lbm = p.get("lbm")
        if isinstance(lbm, dict):
            marg = {k: round(float(lbm[k]), 2) for k in ("t", "r", "b", "l")
                    if isinstance(lbm.get(k), (int, float))
                    and not isinstance(lbm.get(k), bool)
                    and 0 <= lbm[k] <= 200}
            if len(marg) == 4:
                entry["lbm"] = marg
        sbv = p.get("sbv")
        if isinstance(sbv, dict) and all(
                _col_num(sbv.get(k)) is not None
                for k in ("x", "y", "w")) and sbv["w"] > 0:
            entry["sbv"] = {"x": sbv["x"], "y": sbv["y"], "w": sbv["w"]}
        look = board_look(p.get("sbl"))   # its grid and its star
        if look:
            entry["sbl"] = look
        if isinstance(p.get("group"), list):
            grp: list[str] = []
            for g in p["group"]:
                if isinstance(g, str) and g and g not in grp:
                    grp.append(g)
            if grp:
                entry["group"] = grp
        # Print and display settings that the editor writes. They must be
        # named here, or crop marks, slide numbers and the page background
        # are lost on reload or project save.
        if p.get("cropMarks"):
            entry["cropMarks"] = 1
        if p.get("showNums"):
            entry["showNums"] = 1
        # tap-to-enlarge, same truthy->1 rule as showNums. This rebuild
        # names every field it keeps; the parity test
        # (tests/test_deck_schema_parity.py) diffs this function against
        # normPres to catch an omitted key.
        if p.get("tapzoom"):
            entry["tapzoom"] = 1
        # the code trail under the slide, suppressed. Same truthy -> 1 rule
        # as tapzoom. A key not named here is lost on the next project save;
        # the parity test (tests/test_deck_schema_parity.py) catches the
        # omission.
        if p.get("hideTrace"):
            entry["hideTrace"] = 1
        # the code boxes run on their own, sharing no variables (Code >
        # Share variables off); the same truthy -> 1 rule
        if p.get("cbIso"):
            entry["cbIso"] = 1
        # the code boxes can be typed in while presenting (Code > Edit
        # during presentation); the same truthy -> 1 rule
        if p.get("cbLive"):
            entry["cbLive"] = 1
        # runnable code has its Run button in the show (Code > Run during
        # presentation); the same truthy -> 1 rule
        if p.get("cbShowRun"):
            entry["cbShowRun"] = 1
        # runnable code has no Run button down its side (Code > Run button
        # off); the same truthy -> 1 rule
        if p.get("cbBtnOff"):
            entry["cbBtnOff"] = 1
        # Run sits on the top left of the output instead (Code > Run on
        # output); the same truthy -> 1 rule
        if p.get("cbBtnOut"):
            entry["cbBtnOut"] = 1
        # the folder Python code reads its files from (Code > Data folder):
        # its name and the id the browser keeps the link under
        cb_dir = p.get("cbDir")
        if (isinstance(cb_dir, dict) and isinstance(cb_dir.get("id"), str)
                and cb_dir["id"]):
            entry["cbDir"] = {"id": cb_dir["id"],
                              "name": str(cb_dir.get("name") or "")}
        # the presentation's scripts (Code > Scripts): each a named file, its
        # source and whether it runs at start. The same filter as normPres,
        # so the two keep the same list
        scripts = []
        for sc in _list(p.get("scripts")):
            if (isinstance(sc, dict) and isinstance(sc.get("id"), str)
                    and sc["id"] and isinstance(sc.get("name"), str)
                    and sc["name"]):
                kept = {"id": sc["id"], "name": sc["name"],
                        "text": str(sc.get("text") or "")}
                if sc.get("init"):
                    kept["init"] = 1
                scripts.append(kept)
        if scripts:
            entry["scripts"] = scripts
        if isinstance(p.get("pageBg"), str) and p["pageBg"].strip():
            entry["pageBg"] = p["pageBg"].strip()
        # deck-level furniture, the whole-talk notes/pad and named styles:
        # normPres keeps them, so this rebuild must too
        if _above_zero(p.get("talkMins")):
            entry["talkMins"] = p["talkMins"]
        # the show runs by itself
        if _auto(p.get("auto")):
            entry["auto"] = _auto(p.get("auto"))
        # how its equations are numbered
        numbering = equation_numbers(p.get("eqno"))
        if numbering:
            entry["eqno"] = numbering
        # the brand kit it uses
        kit = brand_kit(p.get("kit"))
        if kit:
            entry["kit"] = kit
        # the ink kept of its lectures
        lecs = lectures(p.get("lecs"))
        if lecs:
            entry["lecs"] = lecs
        # the name of a talk's own slides, when not the talk's
        if isinstance(p.get("ownName"), str) and p["ownName"]:
            entry["ownName"] = p["ownName"]
        # how each presentation in it is entered when presenting
        xfer = p.get("xfer")
        if isinstance(xfer, dict):
            xf: dict[str, Any] = {}
            if _trans_cross(xfer.get("tr")):
                xf["tr"] = _trans_cross(xfer.get("tr"))
            if xfer.get("card"):
                xf["card"] = 1
            if xf:
                entry["xfer"] = xf
        # each presentation's name on its slides, and its numbers
        mark = p.get("pzMark")
        if isinstance(mark, dict):
            pm: dict[str, Any] = {}
            if mark.get("at") in ("bl", "br", "tl", "tr"):
                pm["at"] = mark["at"]
            if mark.get("renum"):
                pm["renum"] = 1
            if pm:
                entry["pzMark"] = pm
        if isinstance(p.get("notes"), str) and p["notes"]:
            entry["notes"] = p["notes"]
        if isinstance(p.get("pad"), list) and p["pad"]:
            entry["pad"] = p["pad"]
        # the text types a deck invented ("Quote", "Source note"). A list,
        # not a dict, so it cannot join the loop below. It must be carried,
        # or custom types vanish when the deck is saved to the project and
        # reopened.
        if isinstance(p.get("types"), list) and p["types"]:
            types = [t for t in p["types"]
                     if isinstance(t, dict) and isinstance(t.get("id"), str)
                     and t["id"]]
            if types:
                entry["types"] = types
        # the slide layouts a deck designed. A list like "types", carried for
        # the same reason: otherwise slides that used a layout can no longer
        # name it on reopen.
        if isinstance(p.get("layouts"), list) and p["layouts"]:
            lays = [ly for ly in p["layouts"]
                    if isinstance(ly, dict) and isinstance(ly.get("id"), str)
                    and ly["id"] and isinstance(ly.get("items"), list)]
            if lays:
                entry["layouts"] = lays
        # Keyed deck-level data carried through unchanged; a key not listed
        # here is lost on save. "sections" is {id: {name, fold}} (the
        # per-slide s.sec tag is carried by the slide builder; the order is
        # read off the slide list). "tokens" is the design registry that
        # items reference as "@accent". "components" is the library of
        # linked groups. "guides" is the poster's own lines and boxes. "live"
        # is the refs kept as live links rather than as the kept copy. "slot"
        # is the type a layout's slot gets. "scale" is the page's type scale.
        # "animRule" is the animation rule New slide applies. "tstyles" is
        # the text and paragraph styles. "bibg" is the copies of the global
        # references the deck cites, so it reads on another computer.
        for key in ("wmark", "head", "foot", "styles", "sections",
                    "tokens", "tstyles", "components", "cuts", "guides", "masters",
                    "live", "bib", "bibg", "cite", "slot", "scale", "animRule"):
            if isinstance(p.get(key), dict):
                entry[key] = p[key]
        for key in ("head", "foot"):
            if key in entry:
                entry[key] = furniture(entry[key])
        # embedded card snapshots — the deck's own copy of every placed
        # card, so a saved deck shows its figures with no notebook and no
        # network. Written by the editor at save time; only shape-checked
        # here (values are {title, kind, html[, code]} strings).
        if isinstance(p.get("emb"), dict):
            emb = {k: v for k, v in p["emb"].items()
                   if isinstance(k, str)
                   and isinstance(v, dict)
                   and isinstance(v.get("html"), str) and v["html"]}
            if emb:
                entry["emb"] = emb
        # the clips: the same contract as emb. Written by the editor at save
        # time, shape-checked here, never rebuilt
        if isinstance(p.get("media"), dict):
            media = {k: v for k, v in p["media"].items()
                     if isinstance(k, str)
                     and isinstance(v, dict)
                     and isinstance(v.get("src"), str) and v["src"]}
            if media:
                entry["media"] = media
        out.append(entry)
    return out


def deck_json(text: str, limit: int | None = None):
    """Parse a saved deck file in either form.

    The browser saves ``name.junoview.html``, a real HTML page (logo, name,
    how to open it) with the JSON in a ``<script type="application/json">``
    block, so double-clicking it opens a browser. Bare-JSON files also
    parse.

    A file writes each long string (each picture) once, in a table of its
    own (:mod:`~junoview.notebook.deck_pack`); what comes back from here has
    every string where it is used, whichever way the file was written. The
    page's data block is found under either of its ids
    (``deck_pack.BLOCK_RE``).

    ``limit`` is ``deck_pack.unpack``'s: the most characters the file's
    long strings may come to once each is back everywhere the file uses it,
    for a caller reading a file it has no reason to trust. Past it,
    ``deck_pack.TooLarge`` (a ``ValueError``).
    """
    # a byte-order mark is no part of the file (the page's parseDeckText
    # trims it off too)
    t = text.lstrip("\ufeff").lstrip()
    if t.startswith("<"):
        m = BLOCK_RE.search(t)
        if m is None:
            # ValueError, not SystemExit: this also runs inside the local
            # server, where SystemExit (a BaseException) would pass every
            # `except Exception` and kill the request thread. The CLI catches
            # it and prints "error: ...".
            raise ValueError("no Junoview data block in that HTML file")
        t = m.group(2)
    return unpack(_finite(json.loads(t)), limit)


def is_deck_folder(path: Path) -> bool:
    """A folder of presentations on disk, ``Name.junoview/`` (a directory,
    like a zarr store): ``group.junoview.html`` (the folder's record) and a
    ``.junoview.html`` for each file kept in it."""
    return path.is_dir() and path.name.lower().endswith(".junoview")


def folder_bundle(path: Path, _depth: int = 0,
                  limit: int | None = None) -> dict[str, Any]:
    """Everything a ``.junoview`` folder holds, as one object the page's
    importer takes (deck.js ``folderImportObj``): the files kept in it, each
    under the name its record gives it, then the record itself. A file the
    record names that is missing, or a linked one, is left to the page to
    find; a folder with no group file is every ``.junoview.html`` in it, in
    name order (the page's ``folderRecFromFiles`` rule). Reading only:
    nothing is written.

    ``limit`` is :func:`deck_json`'s, for each file read. A file past it
    stops the read (``deck_pack.TooLarge``, naming the file); it is not left
    out, as an unreadable file is, because a project silently missing a
    presentation is worse than one that does not open."""
    base = path.name[:-len(".junoview")] or "Folder"
    rec: dict[str, Any] | None = None
    for gname in ("group.junoview.html", "group.junoview"):
        g = path / gname
        if g.is_file():
            data = deck_json(g.read_text(encoding="utf-8",
                                         errors="replace"), limit)
            items = (data.get("presentations") if isinstance(data, dict)
                     else data)
            for p in items if isinstance(items, list) else []:
                if isinstance(p, dict) and p.get("kind") == "binder":
                    rec = dict(p)
                    break
            break
    if rec is None:
        files = sorted(f.name for f in path.iterdir() if f.is_file()
                       and (f.name.lower().endswith(".junoview.html")
                            or f.name.lower().endswith(".junoview"))
                       and not f.name.lower().startswith("group.junoview"))
        rec = {"name": base, "kind": "binder", "slides": [], "at": "",
               "members": [{"deck": base + " - " + re.sub(
                   r"\.junoview(\.html)?$", "", f, flags=re.I),
                   "own": 1, "file": f} for f in files]}
    rec.setdefault("name", base)
    decks: list[dict[str, Any]] = []
    root = path.resolve()

    def member_path(raw: Any) -> Path | None:
        # Records may be opened from untrusted folders; never follow a path
        # or symlink outside the project directory.
        rel = project_path(raw)
        if not isinstance(raw, str) or not rel or rel != raw:
            return None
        target = (path / rel).resolve()
        return target if root in target.parents else None

    for m in _list(rec.get("members")):
        if not isinstance(m, dict) or not m.get("own"):
            continue
        # a folder kept in this one is a directory in its directory: its
        # files and its record first, the record under the name this
        # folder gives it
        sub = m.get("dir")
        sub_path = member_path(sub)
        if (isinstance(sub, str) and sub.lower().endswith(".junoview")
                and sub_path is not None and _depth < 8):
            if sub_path.is_dir():
                inner = folder_bundle(sub_path, _depth + 1, limit)
                items = inner["presentations"]
                if items:
                    items[-1] = dict(items[-1], name=m.get("deck"))
                decks.extend(items)
            continue
        f = member_path(m.get("file"))
        if f is None or not f.is_file():
            continue
        try:
            data = deck_json(f.read_text(encoding="utf-8", errors="replace"),
                             limit)
        except TooLarge as e:
            raise TooLarge(f"{f.name}: {e}") from None
        except ValueError:
            continue
        items = (data.get("presentations") if isinstance(data, dict)
                 else data if isinstance(data, list) else [data])
        for p in items if isinstance(items, list) else []:
            if (isinstance(p, dict) and isinstance(p.get("slides"), list)
                    and p.get("kind") != "binder"):
                d = dict(p)
                d["name"] = m.get("deck")
                decks.append(d)
                break
    # a project's pictures and text, read from their paths in it
    held = rec.get("files")
    if isinstance(held, list):
        root = path.resolve()
        for pf in held:
            if not isinstance(pf, dict):
                continue
            rel = project_path(pf.get("path"))
            target = (path / rel).resolve() if rel else None
            if target is None or not target.is_file() or \
                    root not in target.parents:
                continue
            kind = str(pf.get("type") or "")
            if kind.startswith("image/"):
                pf["data"] = (f"data:{kind};base64,"
                              + base64.b64encode(target.read_bytes())
                              .decode("ascii"))
            else:
                pf["text"] = target.read_text(encoding="utf-8-sig",
                                              errors="replace")
    return {"junoview": 1, "junoviewFolder": 1, "folder": path.name,
            "presentations": decks + [rec]}


def embed_deck(nb_path: Path, deck_path: Path) -> None:
    """Write presentations JSON into metadata.semantic.presentations."""
    pres = as_presentations(
        deck_json(deck_path.read_text(encoding="utf-8"), UNPACKED_CAP))
    if not pres:
        # ValueError for the same reason as deck_json above
        raise ValueError(f"{deck_path} does not look like saved "
                         "presentations (expected {'presentations': [...]})")
    nb = json.loads(nb_path.read_text(encoding="utf-8-sig"))
    sem = nb.setdefault("metadata", {}).setdefault("semantic", {})
    sem["presentations"] = pres
    sem.pop("deck", None)
    replace_text(nb_path, escape_surrogates(
        json.dumps(nb, indent=1, ensure_ascii=False)) + "\n")
