"""Write the feature showcase into the example notebook.

The example notebook is what the live site's Home opens ("Example"), and
a notebook carries its presentations in ``metadata.semantic.presentations``,
which the editor lists as soon as the notebook opens. So the showcase rides
there: the web build ships it with the notebook it already ships, and its
figures are this notebook's own cards, placed as live links (deck key
``live``) rather than kept copies.

One slide per feature, each titled with the feature and a "How" line
naming the button. What cannot be shown working on a slide (History,
the overview map, the presenter view...) is a real screenshot, taken by
tools/showcase_shots.py from the running app into tools/showcase/.

    python tools/showcase_deck.py              # rewrite the example notebook
    python tools/showcase_deck.py -o x.ipynb   # a copy with the deck in it

The notebook carries a second example beside it: "Runnable code", a
presentation of code to run, change and present. Home's Example
presentation menu opens either.

Every slide has a ``sid`` and every object an ``oid``: a deck without
them is given them when it opens, which is an edit, so the showcase
would read "unsaved" the moment anyone looked at it.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from junoview.notebook.deck_schema import validate_deck  # noqa: E402
from junoview.notebook.presentations import embed_deck  # noqa: E402

NB = REPO / "examples" / "example_climate_analysis.ipynb"
SHOTS = REPO / "tools" / "showcase"
STEM = "example_climate_analysis"
NAME = "Junoview showcase"
PART = "Showcase part: what the notebook found"
CODE = "Runnable code"
PAGE_AR = 16 / 9   # the page is 16:9; x/w are % of its width, y/h of height


def ref(anchor: str) -> str:
    return f"{STEM}::{anchor}"


# ---------------------------------------------------------------- the look
# A theme is the deck's tokens plus which token each style wears (as
# 15-annotations.js COLOUR_THEMES writes it), and a style set is the
# sizes -- both written here exactly as applying them in the editor would.
TOKENS = {"c": {"page": "#0e1726", "surface": "#18263a", "heading": "#ffffff",
                "ink": "#dce6f1", "accent": "#f5b041", "line": "#2d4260",
                "quiet": "#8ea2bb", "warm": "#ff6b57", "lift": "#ffd166",
                "calm": "#3ccfb4"}}
STYLES = {
    "title": {"size": 7.0, "b": 1, "color": "@heading", "bg": "none", "bdc": "none"},
    "subtitle": {"size": 3.4, "color": "@quiet", "bg": "none", "bdc": "none"},
    "h1": {"size": 5.0, "b": 1, "color": "@heading", "bg": "none", "bdc": "none"},
    "h2": {"size": 3.6, "b": 1, "color": "@accent", "bg": "none", "bdc": "none"},
    "h3": {"size": 3.0, "b": 1, "color": "@accent", "bg": "none", "bdc": "none"},
    "body": {"size": 2.9, "lh": 1.4, "color": "@ink", "bg": "none", "bdc": "none"},
    "small": {"size": 2.4, "lh": 1.35, "color": "@ink", "bg": "none",
              "bdc": "none"},
    "caption": {"size": 2.0, "color": "@quiet", "bg": "none", "bdc": "none"},
}
# the built-in definitions STYLES overrides (15-annotations.js
# STYLE_DEFAULTS): styleDef reads the built-in, then the deck's own
BUILTIN = {"title": {"size": 7.2, "b": 1}, "subtitle": {"size": 3.4},
           "h1": {"size": 5.0, "b": 1}, "h2": {"size": 3.8, "b": 1},
           "h3": {"size": 3.0, "b": 1}, "body": {"size": 3.9},
           "small": {"size": 2.0}, "caption": {"size": 1.7, "i": 1,
                                               "color": "@quiet"}}


def stamp(a: dict, sid: str) -> None:
    """What applyStyleTo does when a box is given a style: the style's
    look is written onto the box (every renderer reads a.size, a.color),
    and a.style is kept so "every Heading 1" can still find it."""
    d = {**BUILTIN[sid], **STYLES[sid]}
    a["style"], a["size"] = sid, d["size"]
    for k in ("b", "i"):
        if d.get(k):
            a[k] = 1
    for k in ("font", "color", "align", "lh", "pspace"):
        if d.get(k):
            a[k] = d[k]
    if d.get("bg") == "none":
        a["bg"] = 0
    elif d.get("bg"):
        a["bg"], a["bgc"] = 1, d["bg"]
    if d.get("bdc"):
        a["bdc"] = d["bdc"]
# sections: id -> (name, colour). The name at each slide's foot wears
# '@section', so it takes these without being told.
SECTIONS = {
    "nb": ("Your notebook, on slides", "#3ccfb4"),
    "anim": ("Animation", "#f5b041"),
    "obj": ("Things on a slide", "#ff6b57"),
    "struct": ("Structure and safety", "#7fb3ff"),
    "talk": ("Presenting", "#c792ea"),
    "part": ("A part: what the notebook found", "#9ccc65"),
}


class Ids:
    """Durable names, minted in order so a rebuild is byte-identical."""

    def __init__(self, prefix: str) -> None:
        self.prefix, self.n = prefix, 0

    def __call__(self) -> str:
        self.n += 1
        return f"{self.prefix}{self.n:03d}"


oid = Ids("sc")


def _num(v):
    """JSON numbers as the editor writes them: integral floats as ints,
    others to two places -- so a part's signature hashes the same text
    JSON.stringify makes in the browser (57-parts.js partSig)."""
    if isinstance(v, float):
        v = round(v, 2)
        return int(v) if v == int(v) else v
    if isinstance(v, dict):
        return {k: _num(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_num(x) for x in v]
    return v


def text(x, y, w, words, style="body", **kw):
    a = {"k": "text", "x": x, "y": y, "w": w, "text": words}
    stamp(a, style)
    a.update(kw)
    a["oid"] = kw.get("oid") or oid()
    return a


def bullets(x, y, w, lines, style="body", **kw):
    return text(x, y, w, "\n".join(lines), style, list="bullet", **kw)


def tile(x, y, w, h, words, **kw):
    """A labelled box: the diagram's node look (36-diagrams.js)."""
    a = {"k": "text", "x": x, "y": y, "w": w, "h": h, "fh": h, "text": words,
         "size": kw.pop("size", 2.3), "va": "m", "fit": "shrink",
         "align": "center", "bgc": kw.pop("bgc", "@surface"),
         "bdc": kw.pop("bdc", "@line"), "color": kw.pop("color", "@ink"), "b": 1}
    a.update(kw)
    a["oid"] = kw.get("oid") or oid()
    return a


def cell(anchor, x, y, w, h, **kw):
    a = {"k": "cell", "x": x, "y": y, "w": w, "h": h, "ref": ref(anchor)}
    a.update(kw)
    a["oid"] = kw.get("oid") or oid()
    return a


def shape(kind, x, y, w, h=None, **kw):
    """A drawn shape or line icon; h defaults to a square on the page."""
    a = {"k": "rect", "x": x, "y": y, "w": w,
         "h": h if h is not None else round(w * PAGE_AR, 2)}
    if kind != "rect":
        a["shape"] = kind
    a.update(kw)
    a["oid"] = kw.get("oid") or oid()
    return a


def picture_uri(raw: bytes, width: int) -> tuple[str, float]:
    """A picture as the deck carries it, and its width/height ratio."""
    from PIL import Image

    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)),
                       Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=82, method=6)
    uri = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    return uri, im.width / im.height


def screenshot(name, x, y, w, alt, **kw):
    """A screenshot from tools/showcase/, at its own proportions. They
    are written final-size by showcase_shots.py and carried as they are."""
    from PIL import Image

    path = SHOTS / f"{name}.webp"
    if not path.is_file():
        return tile(x, y, w, w * PAGE_AR * 0.56, f"[screenshot: {name}]",
                    color="@quiet")
    raw = path.read_bytes()
    im = Image.open(io.BytesIO(raw))
    uri = "data:image/webp;base64," + base64.b64encode(raw).decode()
    a = {"k": "image", "x": x, "y": y,
         "w": w, "h": round(w * PAGE_AR * im.height / im.width, 2),
         "src": uri, "alt": alt, "shadow": "lift"}
    a.update(kw)
    a["oid"] = kw.get("oid") or oid()
    return a


def notebook_png(anchor_title: str) -> bytes:
    """The PNG a figure cell of the example notebook drew."""
    nb = json.loads(NB.read_text(encoding="utf-8"))
    for c in nb["cells"]:
        src = "".join(c.get("source", ""))
        if anchor_title in src:
            for o in c.get("outputs", []):
                png = o.get("data", {}).get("image/png")
                if png:
                    return base64.b64decode("".join(png))
    raise LookupError(anchor_title)


# ---------------------------------------------------------- slide scaffold
BADGE = "c1"
BADGE_AT = (3.4, 93.4)


def badge(n: int) -> dict:
    """One clone of the corner badge: a Same place set, so moving it on any
    slide moves it on all of them."""
    a = {"k": "text", "x": BADGE_AT[0], "y": BADGE_AT[1], "w": 30,
         "text": "Junoview feature showcase"}
    stamp(a, "caption")
    a.update(cmp=BADGE, ci=0, cinst=f"ib{n:02d}", oid=oid())
    return a


def slide(sec, title, how, *annots, notes="", **kw):
    """A feature slide: the feature, How, the demo. The section's name is
    at the foot of the slide, in the section's colour."""
    head = [text(5, 5.6, 90, title, "h1", name="Feature")]
    if how:
        head.append(text(5, 13.8, 90, "How:  " + how, "small", size=2.5,
                         color="@accent", name="How"))
    head.append(text(58, 93.4, 33, SECTIONS[sec][0], "caption",
                     color="@section", align="right", i=0, name="Section"))
    s = {"layout": "blank", "panes": [], "sec": sec,
         "annots": head + list(annots)}
    if notes:
        s["notes"] = notes
    s.update(kw)
    return s


# ------------------------------------------------------------- the slides
def deck_slides() -> tuple[list[dict], int]:
    S: list[dict] = []
    add = S.append

    # --- title
    add({"layout": "blank", "panes": [], "sec": "nb", "annots": [
        text(5, 22, 52, "What Junoview can do", "title"),
        text(5, 40, 50, "A tour of the slide editor, one feature per slide. "
             "Every slide names the button that does it.", "subtitle"),
        text(5, 60, 50, "Press Present (F5) or → to play the animations. "
             "Nothing you change here is saved until you choose to.", "small",
             color="@quiet"),
        cell("block_comp", 60, 14, 36, 72, motion="bob",
             mo={"amp": 0.5, "sp": 0.6}, name="Live figure"),
        *[tile(5 + i * 18.4, 76, 17, 11, SECTIONS[k][0], size=2.0,
               bdc=SECTIONS[k][1], color=SECTIONS[k][1],
               link={"to": "slide", "sid": "@" + k}, name="Go to " + k)
          for i, k in enumerate(("nb", "anim", "obj", "struct", "talk"))],
        text(5, 89, 60, "While presenting, click a section to go there.",
             "caption"),
    ], "cuts": ["quick"],
        "notes": "Speaker notes live here, in Markdown. Press N while "
                 "presenting for the presenter view."})

    # --- your notebook, on slides
    add(slide("nb", "Your notebook’s figures, live on the slide",
              "Objects › From notebook, then click a figure, or Copy "
              "on any figure and Ctrl+V here",
              cell("clim_map", 5, 23, 44, 58),
              cell("block_freq", 51, 23, 44, 58),
              text(5, 83, 90, "Both frames are live links to this notebook. "
                   "Re-run it, press Home › Update, and every slide "
                   "catches up. A frame that is not live keeps its own copy, "
                   "so a deck opens anywhere.", "small", color="@quiet")))
    add(slide("nb", "The code behind every figure",
              "Present › Code trail, then Show code under the slide "
              "while you talk",
              cell("block_comp", 5, 23, 52, 66),
              bullets(61, 25, 34, [
                  "A placed figure knows the cells that made it",
                  "While presenting, Show code opens them under the slide",
                  "In the notebook, Trace on any figure opens just its "
                  "lineage, with a graph"])))
    add(slide("nb", "Create slides from a whole notebook",
              "Notebook ribbon › Create slides: pick the sections, "
              "a layout and how things arrive",
              screenshot("create-slides", 51, 21, 44,
                         "The Create slides dialog over the example notebook"),
              bullets(5, 25, 42, [
                  "One slide per figure, its caption beside it",
                  "Notes from the Markdown around it",
                  "Every slide stays linked to its cell"])))
    add(slide("nb", "Collections, and an endless canvas",
              "Collect on any cell; File › New › Collection; "
              "Feed or Canvas at its head",
              screenshot("canvas", 36, 22, 59,
                         "A collection laid out on the canvas"),
              bullets(5, 25, 28, [
                  "Cells from any notebook, with notes of your own",
                  "A column to read, or boxes you place anywhere",
                  "Keeps its own copies: opens without the notebooks"])))
    add(slide("nb", "From a collection to a talk",
              "At the top of a collection › Make as presentation",
              screenshot("make-presentation", 36, 22, 59,
                         "The Make as presentation dialog"),
              bullets(5, 25, 28, [
                  "Tick the boxes to make into slides; drag to reorder",
                  "What is linked under a box becomes its own slides or "
                  "its speaker notes",
                  "Update from the collection later keeps your edits"])))

    # --- animation
    fx = [("appear", "Appear"), ("fade", "Fade"), ("rise", "Float up"),
          ("zoom", "Grow"), ("slide", "Fly in"), ("turn", "Page turn"),
          ("type", "Typewriter")]
    tiles = [tile(5 + i * 13, 30, 12, 15, lab, size=2.4,
                  anim={"type": t, "order": i + 1})
             for i, (t, lab) in enumerate(fx)]
    add(slide("anim", "Entrances",
              "Animation › pick an effect; Preview plays the slide",
              *tiles,
              text(5, 54, 90, "Click, or press →, to bring each one in: "
                   "every tile arrives the way it says.", "body"),
              text(5, 68, 90, "Typewriter types the words out, a letter at "
                   "a time.", "h2", anim={"type": "type", "order": 8})))
    add(slide("anim", "Words a bullet at a time",
              "Animation › Fade, then Timing › Text sequence › "
              "By bullet",
              bullets(5, 25, 42, [
                  "Each bullet arrives on its own click",
                  "So the room reads with you, not ahead of you",
                  "A bullet can share a click with a picture",
                  "… like the figure that came in just before this one"],
                  anim={"type": "rise", "order": 1, "by": "para",
                        "parts": [1, 2, 4, 5]}),
              cell("nino34", 51, 25, 44, 56,
                   anim={"type": "fade", "order": 3}),
              text(51, 83, 44, "The figure has the third click: the "
                   "Animation panel’s Order tab puts it between bullets.",
                   "caption")))
    add(slide("anim", "Words that grow as you reach them",
              "Timing › Text sequence › Highlight only; "
              "Animation panel › Bigger",
              bullets(5, 26, 52, [
                  "Every point is on the slide from the start",
                  "Each click lights the next one up and makes it bigger",
                  "The others dim, blur, or stay as they are",
                  "Its colour and how much bigger are yours to set"],
                  style="h3", color="@ink",
                  anim={"type": "appear", "order": 1, "by": "para", "hl": 1,
                        "hlfx": "grow", "hlsize": 116, "hlrest": "dim",
                        "hlcol": "@accent"}),
              cell("enso_spec", 62, 26, 33, 40),
              text(62, 70, 33, "Appear + highlight does the same while "
                   "revealing each point.", "caption")))
    foc = [("block_freq", "spot", "Blur the rest"),
           ("nino34", "zoom", "Zoom in"),
           ("enso_spec", "lens", "Magnify")]
    focus = []
    for i, (anc, f, lab) in enumerate(foc):
        x = 5 + i * 31
        focus.append(cell(anc, x, 26, 28, 48, focus={"at": i + 1, "fx": f}))
        focus.append(text(x, 77, 28, f"Click {i + 1}: {lab}", "small",
                          align="center"))
    add(slide("anim", "Focus on one thing",
              "Animation panel › Configure › Focus",
              *focus))
    moves = [("ic-star", "wobble", "Wobble"), ("ic-cloud", "bob", "Float"),
             ("ic-heart", "pulse", "Pulse"), ("ic-leaf", "sway", "Sway"),
             ("ic-cycle", "spin", "Spin"), ("ic-flag", "swing", "Swing"),
             ("ic-bulb", "breathe", "Breathe"), ("ic-chat", "jelly", "Jelly"),
             ("ic-target", "glow", "Glow"), ("ic-pencil", "tilt", "Tilt")]
    hues = ["@accent", "@calm", "@warm", "@lift", "#7fb3ff"]
    mo = []
    for i, (ic, m, lab) in enumerate(moves):
        col, row = i % 5, i // 5
        x, y = 9 + col * 18, 26 + row * 33
        mo.append(shape(ic, x + 2, y, 8, color=hues[col], sw=3, motion=m))
        mo.append(text(x - 2, y + 16.5, 16, lab, "small", align="center"))
    add(slide("anim", "Motion that keeps going",
              "Animation › Motion: its speed, size and timing in "
              "the Animation panel", *mo))
    frames = [{"ref": ref("block_freq"), "label": "Blocking"},
              {"ref": ref("nino34"), "label": "ENSO index"},
              {"ref": ref("enso_comp"), "label": "Teleconnection"},
              {"ref": ref("enso_spec"), "label": "Spectrum"}]
    add(slide("anim", "Flip books",
              "Objects › Flip book, then + Add for each page",
              {"k": "flip", "x": 5, "y": 23, "w": 56, "h": 68, "fid": "fbBook",
               "frames": frames, "at": 0, "fbtn": 1, "oid": oid()},
              bullets(65, 25, 30, [
                  "Several figures in one frame, turned in place",
                  "A button per figure, or back and forward",
                  "A page can be a notebook figure, a picture, or an object "
                  "of its own"])))
    add(slide("anim", "The figure turns with the bullets",
              "Select the words › Animation › Timing › Turns: "
              "pick the flip book",
              bullets(5, 26, 36, [
                  "First, where blocking sits in summer",
                  "Then the composite on blocked days",
                  "Then how it moves through the year"],
                  anim={"type": "fade", "order": 1, "by": "para",
                        "sync": "fbTurn"}),
              {"k": "flip", "x": 44, "y": 23, "w": 51, "h": 68, "fid": "fbTurn",
               "frames": [{"ref": ref("clim_map")}, {"ref": ref("block_comp")},
                          {"ref": ref("zonal_hov")}], "at": 0, "oid": oid()}))
    add(slide("anim", "One picture replaces another",
              "Animation › Disappear ▾ › on the click "
              "something else arrives",
              cell("clim_map", 22, 23, 56, 64, out=1, name="The mean field"),
              cell("block_comp", 22, 23, 56, 64,
                   anim={"type": "fade", "order": 1}, name="The composite"),
              text(5, 89, 90, "Click: the composite takes the mean field’s "
                   "place on the same click.", "caption", align="center")))
    add(slide("anim", "Quick animate, and one rule for every slide",
              "Animation › Quick animate; Animation › Apply "
              "to slides…",
              screenshot("anim-rule", 40, 22, 55,
                         "The Apply to slides dialog: how each kind of thing "
                         "arrives"),
              bullets(5, 25, 32, [
                  "Quick animate: click things in the order they should "
                  "arrive",
                  "The rule: say once how titles, words, figures and "
                  "tables arrive",
                  "This deck has one: New slide here animates itself"])))
    add(slide("anim", "The animation story",
              "Animation › Whole slide ▾ › Story",
              screenshot("story", 36, 22, 59,
                         "The animation story: the slide at every click"),
              bullets(5, 25, 28, [
                  "The slide at every click, side by side",
                  "Pick a card to edit the slide as it is then",
                  "Drag a card to change when that click happens"])))
    trio = [("ellipse", 10, 34, 14, "@calm"), ("rect", 30, 52, 14, "@accent"),
            ("star", 50, 34, 14, "@warm")]
    ids = [oid() for _ in trio]
    add(slide("anim", "Slide transitions",
              "Present › Slide transition: Fade, Push, Wipe, Zoom or Move",
              *[dict(shape(k, x, y, w, fill=1, fillc=c, color=c), oid=i)
                for (k, x, y, w, c), i in zip(trio, ids, strict=True)],
              text(70, 36, 26, "Press →: the next slide arrives with "
                   "Move.", "body"), trans="fade", opt=1))
    add(slide("anim", "Move: what is on both slides travels",
              "Present › Slide transition › Move",
              *[dict(shape(k, x, y, w, fill=1, fillc=c, color=c), oid=i)
                for (k, x, y, w, c), i in zip(
                    [("ellipse", 64, 60, 9, "@calm"),
                     ("rect", 8, 30, 30, "@accent"),
                     ("star", 78, 26, 18, "@warm")], ids, strict=True)],
              text(44, 34, 30, "Same objects, new places and sizes: Move "
                   "carries each one across.", "body"), trans="move", opt=1))

    # --- things on a slide
    looks = ["Same look", "Same place", "Both"]
    says = ["Colour, size and type follow; each sits where you put it",
            "One spot on every slide; each keeps its own look",
            "Change any one, every other one matches"]
    cards = []
    for i, (lk, sy) in enumerate(zip(looks, says, strict=True)):
        cards.append({"k": "text", "x": 5 + i * 31, "y": 26, "w": 28, "h": 24,
                      "fh": 24, "text": f"{lk}\n{sy}", "size": 2.3, "va": "m",
                      "fit": "shrink", "align": "center", "bgc": "@surface",
                      "bdc": "@accent", "color": "@ink", "cmp": "c2", "ci": 0,
                      "cinst": f"ic{i + 1}", "oid": oid()})
    add(slide("obj", "Clones",
              "Select › Object › Add a clone, here or on every slide; "
              "Objects › Clone places one of a set",
              *cards,
              text(5, 56, 90, "These three are one set: restyle one and the "
                   "others follow. The badge in the corner of every slide is "
                   "a Same place set: drag it on any slide and it moves "
                   "on all of them.", "body")))
    chart = {"k": "chart", "x": 5, "y": 23, "w": 56, "h": 66, "ct": "bar",
             "cats": ["2016/17", "2017/18", "2018/19", "2019/20", "2020/21",
                      "2021/22"],
             "series": [{"name": "Blocked days", "ys": [14, 9, 21, 17, 11, 19]},
                        {"name": "ENSO index",
                         "ys": [-0.4, -0.9, 0.8, 0.3, -1.1, 0.6],
                         "axis": "y2", "ct": "line", "trend": "linear"}],
             "labels": 1, "leg": 1, "ylab": "days", "y2lab": "index",
             "anim": {"type": "fade", "order": 1, "by": "series"},
             "alt": "Blocked days per austral summer, bars, with the ENSO "
                    "index as a line on a second axis",
             "oid": oid()}
    add(slide("obj", "Charts you can type into",
              "Right-click the slide › Insert a chart; right-click "
              "it › Edit numbers…",
              chart,
              bullets(65, 25, 30, [
                  "Bars, lines, scatter or pie, from numbers you type",
                  "A second axis, a trend line, error bars"]),
              text(65, 58, 30, "This note arrives with the ENSO line: it is "
                   "tied to that series, not to a click.", "small",
                   color="@accent",
                   tie={"to": "series", "id": chart["oid"], "at": "ENSO index",
                        "m": "from"})))
    add(slide("obj", "Tables that do the sums",
              "Text › Table; Object › Table style; "
              "click a column for its type and footer",
              {"k": "table", "x": 5, "y": 24, "w": 60, "h": 52,
               "rows": [["Summer", "Blocked days", "Longest (days)", "ENSO"],
                        ["2016/17", "14", "5", "-0.4"],
                        ["2017/18", "9", "3", "-0.9"],
                        ["2018/19", "21", "8", "0.8"],
                        ["2019/20", "17", "6", "0.3"],
                        ["2020/21", "11", "4", "-1.1"]],
               "thead": 1, "grid": 1, "size": 2.3,
               "ctype": [{"t": "text"}, {"t": "num", "dp": 0},
                         {"t": "num", "dp": 0}, {"t": "num", "dp": 1}],
               "calc": [None, "mean", "max", "mean"],
               "rules": [None, {"kind": "scale", "color": "@warm"}, None, None],
               "tstyle": "accent", "band": 1, "oid": oid()},
              bullets(69, 25, 27, [
                  "Numbers line up and keep their decimals",
                  "A footer that computes: mean, max, sum",
                  "Colour by value, merged cells, a header style"])))
    steps = ["Notebook", "Figures", "Slides", "Talk"]
    diag = []
    for i, st in enumerate(steps):
        diag.append({"k": "text", "x": 6 + i * 23, "y": 38, "w": 18, "h": 16,
                     "fh": 16, "text": st, "size": 2.8, "va": "m",
                     "fit": "shrink", "align": "center", "b": 1,
                     "bgc": "@surface", "bdc": "@accent", "color": "@ink",
                     "grp": 1, "oid": oid()})
    for i in range(len(steps) - 1):
        diag.append({"k": "arrow", "x1": 15 + i * 23, "y1": 46,
                     "x2": 38 + i * 23, "y2": 46, "c1": {"i": 3 + i},
                     "c2": {"i": 4 + i}, "color": "@line", "sw": 3,
                     "grp": 1, "oid": oid()})
    add(slide("obj", "Diagrams",
              "Objects › Diagram, then type one step per line",
              *diag,
              text(5, 66, 90, "A process, a cycle, a list or a hierarchy, from "
                   "lines you type. It is ordinary boxes and arrows: move a "
                   "box and its arrows follow, and a new theme restyles it.",
                   "body"), grpmeta={"1": {"name": "Process"}}))
    add(slide("obj", "Equations",
              "Text › Equation; double-click one to edit it again",
              text(5, 26, 90, r"$$Z'(t) = Z(t) - \overline{Z}_{\mathrm{doy}(t)}$$",
                   "h2", color="@ink", maths=1),
              text(5, 44, 90, r"$$B = \frac{1}{N}\sum_{t=1}^{N} "
                   r"\mathbf{1}\left[\,Z'_t > 1.5\,\sigma\,\right]$$",
                   "h2", color="@ink", maths=1),
              text(5, 66, 90, "Written in LaTeX, typeset on the slide, and "
                   "carried into a .pptx. $\\sigma$ inline works in any text "
                   "box.", "body")))
    add(slide("obj", "Citations",
              "Text › Citations…: import a .bib, then type "
              "[@key] in any text",
              text(5, 25, 52, "Blocking is a persistent, quasi-stationary "
                   "high that diverts the westerlies [@pelly2003]; the "
                   "classic index reverses the 500 hPa height gradient "
                   "[@tibaldi1990]. El Niño has a working definition "
                   "too [@trenberth1997].", "body"),
              {"k": "text", "x": 61, "y": 25, "w": 34, "h": 60, "size": 1.9,
               "bib": 1, "text": "", "oid": oid()},
              text(5, 72, 52, "Numbers come from where the slide sits: move "
                   "it and the deck renumbers.", "small", color="@quiet")))
    # a gradient's ends are colours, not deck tokens
    shp = [("star", "#ffd166", {"grad": {"to": "#ff6b57", "dir": 90}}),
           ("cloud", "@calm", {"shadow": "soft"}),
           ("hexagon", "#7fb3ff", {"shadow": "lift"}),
           ("heart", "@warm", {}),
           ("bubble", "@accent", {"shadow": "hard"})]
    shapes = [shape(k, 6 + i * 18, 26, 13, fill=1, fillc=c, color=c, **x)
              for i, (k, c, x) in enumerate(shp)]
    icons = [shape(ic, 8 + i * 11.6, 64, 6.5, color=c, sw=3)
             for i, (ic, c) in enumerate([
                 ("ic-check", "@calm"), ("ic-bulb", "@lift"),
                 ("ic-globe", "#7fb3ff"), ("ic-flask", "@warm"),
                 ("ic-data", "@accent"), ("ic-target", "@calm"),
                 ("ic-trophy", "@lift"), ("ic-code", "#c792ea")])]
    add(slide("obj", "Shapes and icons",
              "Objects › Shapes ▾ and Icons ▾: fill, gradient "
              "and shadow on the Style tab", *shapes, *icons))
    pic, ar = picture_uri(notebook_png("#| id: clim_map"), 720)
    ph = round(40 * PAGE_AR / ar, 2)
    add(slide("obj", "Pictures: crop, zoom in, correct",
              "Select a picture › Object: Crop to a shape, Zoom callout, "
              "Corrections ▾",
              {"k": "image", "x": 5, "y": 24, "w": 40, "h": ph, "src": pic,
               "alt": "DJF mean Z500 over the Southern Hemisphere",
               "oid": oid()},
              {"k": "image", "x": 50, "y": 24, "w": 20,
               "h": round(20 * PAGE_AR * 0.4 / (0.25 * ar), 2), "src": pic,
               "win": {"x": 30, "y": 25, "w": 25, "h": 40}, "shadow": "lift",
               "alt": "The Tasman Sea, enlarged", "oid": oid()},
              {"k": "image", "x": 75, "y": 24, "w": 20, "h": 20 * PAGE_AR,
               "src": pic, "crop": {"shape": "ellipse"}, "pfx": {"g": 1},
               "alt": "The same map, cropped round and in greyscale",
               "oid": oid()},
              text(50, 60, 20, "A zoom callout", "caption", align="center"),
              text(75, 62, 20, "Cropped round, in greyscale", "caption",
                   align="center"),
              text(5, 86, 90, "Every change is a setting over the picture, "
                   "which is never altered: Reset picture puts it back.",
                   "small", color="@quiet")))
    add(slide("obj", "A live web page",
              "Objects › Web page: live in the show and in an "
              "exported page",
              {"k": "web", "x": 5, "y": 23, "w": 60, "h": 68,
               "url": "https://en.wikipedia.org/wiki/Block_(meteorology)",
               "oid": oid()},
              bullets(69, 25, 27, [
                  "Any http or https page, in a safe frame",
                  "Covered by a label while you edit, so you can move it",
                  "Its address changes from the Object tab"])))
    cmt = oid()
    add(slide("obj", "Notes to yourself",
              "View › Comments (Ctrl+Alt+M); right-click "
              "anything › Only me",
              cell("enso_comp", 5, 23, 46, 64, oid=cmt),
              text(55, 25, 40, "Only me: you see this box, and the presenter "
                   "view does. The audience, a PDF and a .pptx never do.",
                   "body", priv=1),
              bullets(55, 52, 40, [
                  "A comment pins to an object and follows it",
                  "Speaker notes are Markdown: N while presenting"],
                  "small"),
              notes="**Speaker notes** are Markdown: *emphasis*, lists, "
                    "and [links](https://junoview.com).",
              comments=[{"id": "cm1", "text": "Does this need the warm-phase "
                         "colour bar?", "t": 1761300000000, "oid": cmt}]))

    # --- structure and safety
    chips = []
    for i, k in enumerate(("nb", "anim", "obj", "struct", "talk")):
        nm, col = SECTIONS[k]
        chips.append(tile(5 + i * 18.4, 30, 17, 13, nm, size=2.1,
                          bgc="@surface", bdc=col, color=col))
    add(slide("struct", "Sections",
              "Right-click a slide in the strip › Start a section here; "
              "§ Section under the strip",
              *chips,
              text(5, 52, 90, "This deck is in five sections. The small "
                   "heading on every slide wears its section’s colour "
                   "(@section): move a slide to another section and it "
                   "changes by itself. A section can carry its own "
                   "transition, fold away in the strip, and move or "
                   "duplicate as one.", "body")))
    add(slide("struct", "Versions of a slide",
              "Home › New version; right-click a version › "
              "Make main",
              cell("enso_comp", 5, 23, 46, 64),
              bullets(55, 25, 40, [
                  "Two ways to show one thing? Keep both",
                  "The strip stacks them under one slide",
                  "Only the main one is presented and exported",
                  "The next one in the strip is this slide’s other "
                  "version"]), alt="vers"))
    add(slide("struct", "Versions of a slide: the other take",
              "Home › New version; right-click a version › "
              "Make main",
              cell("enso_comp", 5, 23, 90, 64),
              text(5, 89, 90, "Just the figure, full width. Right-click this "
                   "one in the strip and Make main to present it instead.",
                   "caption", align="center"), alt="vers"))
    add(slide("struct", "One deck, several lengths",
              "Present › Custom show ▾ › New…; "
              "right-click a slide › put it in a show, or Optional",
              bullets(5, 25, 52, [
                  "A slide that names no show is in every show",
                  "This deck has a Quick tour: Present › Custom show "
                  "▾ › Quick tour plays {QUICK} of its slides",
                  "Optional slides (the two transition slides here) are "
                  "skipped when you press L for Running late",
                  "No second file to keep in step"]),
              shape("ic-clock", 70, 28, 16, color="@accent", sw=2.5,
                    motion="breathe")))
    add(slide("struct", "A talk made of parts",
              "The strip’s view menu › Parts › Make it a part…, or add a "
              "presentation as one",
              bullets(5, 25, 52, [
                  "A section can show another presentation’s slides",
                  "Edit the part on its own; the talk catches up when it "
                  "opens",
                  "The next section is one: it shows “" + PART + "”,"
                  " the other presentation in this notebook"]),
              shape("ic-book", 70, 28, 16, color="#9ccc65", sw=2.5)))
    # the part's slides come in here (section "part"), as copies
    PART_AT = len(S)
    add(slide("struct", "The overview map",
              "The slide list’s view menu › Overview map; "
              "/ while presenting to search",
              screenshot("overview", 36, 22, 59,
                         "The overview map: every slide as a tile, by "
                         "section"),
              bullets(5, 25, 28, [
                  "Every slide, grouped into its sections",
                  "Search finds a slide by any word on it, even in your "
                  "notes",
                  "Click a tile to go there"])))
    add(slide("struct", "History, and checkpoints",
              "Home › Checkpoint…; Home › History",
              screenshot("history", 5, 22, 90,
                         "History: checkpoints as a graph, a version beside "
                         "the deck as it is now"),
              *[text(5 + i * 31, 74, 28, said, "small")
                for i, said in enumerate([
                    "A snapshot every time you open or save the deck",
                    "Name a checkpoint, and branch from any version",
                    "See what changed, slide by slide, and put one back"])]))
    add(slide("struct", "Undo just this box",
              "Select anything › Object › Object history",
              screenshot("object-history", 40, 22, 55,
                         "Object history: every change to one text box"),
              bullets(5, 25, 32, [
                  "Every change to one object, newest first",
                  "Put back any earlier state of it",
                  "Nothing else on the slide moves"])))
    add(slide("struct", "Posters, with versions",
              "File › New › Poster; View › Versions opens "
              "the Versions pane",
              screenshot("poster-versions", 36, 22, 59,
                         "A poster in the editor with its Versions pane open"),
              bullets(5, 25, 28, [
                  "Poster layouts up to A0, ruled in millimetres",
                  "A warning before anything prints fuzzy",
                  "Versions: a copy to try something on"])))

    # --- presenting
    add(slide("talk", "Present, with tools for the room",
              "Present › From the start (F5); N opens the "
              "presenter view",
              screenshot("talk-tools", 36, 22, 59,
                         "A slide being presented, the magnifier held over "
                         "the blocking high"),
              bullets(5, 25, 28, [
                  "M holds a magnifier over the slide",
                  "N: this slide and the next, your notes and the clock",
                  "Rehearsals are timed per slide and per section"])))
    add(slide("talk", "The presenter view",
              "Present › Presenter view; N while presenting",
              screenshot("presenter", 36, 22, 59,
                         "The presenter view: the slide being shown, the "
                         "next one, the speaker notes and the clock"),
              bullets(5, 25, 28, [
                  "A window of its own: drag it to your screen",
                  "This slide and the next, with your Only me boxes",
                  "Notes, a clock that starts with the talk, and the pace"])))
    keys = [("P", "Laser pointer"), ("M", "Magnifier"), ("B", "Black screen"),
            ("I", "Pen"), ("H", "Highlighter"), ("Z", "Enlarge what is under "
                                                    "the pointer"),
            ("/", "Find a slide"), ("L", "Running late")]
    kk = []
    for i, (k, lab) in enumerate(keys):
        col, row = i % 2, i // 2
        x, y = 5 + col * 46, 25 + row * 15
        kk.append(tile(x, y, 7, 11, k, size=3.2, bdc="@accent",
                       color="@accent"))
        kk.append(text(x + 9, y + 2.4, 34, lab, "body"))
    add(slide("talk", "Every key in the show",
              "While presenting, press the key, or open Talk "
              "settings… on the Present tab", *kk))
    out = [("ic-doc", "PowerPoint", "File › PowerPoint (.pptx): words, "
            "builds and charts stay editable"),
           ("ic-book", "PDF and handouts", "File › PDF / print: "
            "slides, handouts or notes pages"),
           ("ic-globe", "One web page", "File › Standalone HTML: one file "
            "that plays anywhere"),
           ("ic-arrowd", "The scrolling page", "Present › Scrolling "
            "page: the talk as one page")]
    oo = []
    for i, (ic, nm, how) in enumerate(out):
        x = 5 + i * 23
        oo.append(shape(ic, x + 6.5, 25, 8, color=hues[i], sw=2.5))
        oo.append(text(x, 43, 21, nm, "h3", align="center"))
        oo.append(text(x, 50, 21, how, "small", align="center", color="@quiet"))
    add(slide("talk", "Out of Junoview",
              "File › PowerPoint (.pptx), PDF / print or Standalone HTML; "
              "Present › Scrolling page", *oo))
    add({"layout": "blank", "panes": [], "sec": "talk", "annots": [
        text(5, 24, 70, "Make it yours", "title"),
        text(5, 41, 62, "This deck lives inside the example notebook. Change "
             "anything: nothing is saved until you choose to.", "subtitle"),
        text(5, 60, 62, "File › New › Presentation starts one of "
             "your own, or open any notebook and press Create slides.",
             "body"),
        shape("ic-pencil", 76, 30, 16, color="@accent", sw=2.5,
              motion="wobble"),
    ], "cuts": ["quick"]})

    # the corner badge on every slide but the first and last
    for n, s in enumerate(S[1:-1], start=1):
        s["annots"].append(badge(n))
    # the Quick tour custom show: the title, these, and the last slide
    for s in S:
        feat = [a["text"] for a in s["annots"] if a.get("name") == "Feature"]
        if feat and feat[0] in QUICK:
            s["cuts"] = ["quick"]
    n = sum(1 for s in S if s.get("cuts"))
    for s in S:
        for a in s["annots"]:
            if "{QUICK}" in a.get("text", ""):
                a["text"] = a["text"].replace("{QUICK}", str(n))
    return S, PART_AT


QUICK = {"Your notebook’s figures, live on the slide",
         "Create slides from a whole notebook", "Entrances",
         "Words that grow as you reach them", "Motion that keeps going",
         "Flip books", "Clones", "Charts you can type into",
         "History, and checkpoints", "Present, with tools for the room",
         "Every key in the show"}


def part_slides() -> list[dict]:
    """The other presentation in this notebook, which the showcase shows
    as a part. Two slides of results, in the showcase's look."""
    pid = Ids("pt")

    def words(x, y, w, said, style):
        a = {"k": "text", "x": x, "y": y, "w": w, "text": said}
        stamp(a, style)
        a["oid"] = pid()
        return a

    def page(title, anchor, said, note, sid):
        return {"layout": "blank", "panes": [], "annots": [
            words(5, 4.0, 60, "A PART: WHAT THE NOTEBOOK FOUND", "caption")
            | {"color": "#9ccc65", "b": 1, "i": 0},
            words(5, 7.4, 90, title, "h1"),
            {"k": "cell", "x": 5, "y": 19, "w": 56, "h": 72,
             "ref": ref(anchor), "oid": pid()},
            words(65, 22, 30, said, "body")],
            "notes": note, "sid": sid}
    return [
        page("Blocking over the Tasman Sea", "block_freq",
             "Blocked days per summer vary from year to year, with no clear "
             "trend.", "This slide belongs to the part.", "pt-s1"),
        page("ENSO reaches the Tasman", "enso_comp",
             "The warm-phase composite puts a ridge where blocking forms.",
             "Edit this in the part, and the showcase catches up when it "
             "opens.", "pt-s2"),
    ]


# ------------------------------------------------------------ parts
def _norm_slide(s: dict) -> dict:
    """A part's slide as normPres rebuilds it (10-decks.js): its keys in
    normPres's order -- the part signature hashes that text."""
    order = ["layout", "panes", "lay", "label", "sec", "lk", "ci", "cs", "cp",
             "opt", "hide", "alt", "trans", "tdur", "cuts", "bg", "notes",
             "comments", "goal", "narr", "sid", "border", "grpmeta", "mast",
             "rord", "annots", "hidden"]
    o = {k: s[k] for k in order if k in s}
    o["layout"], o["panes"] = "blank", []
    return o


def _part_hash(s: str) -> str:
    """57-parts.js partHash: FNV-1a over UTF-16 code units, in base 36."""
    units = s.encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(units), 2):
        h ^= units[i] | (units[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return _b36(h) + "." + _b36(len(units) // 2)


def _b36(n: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while True:
        n, r = divmod(n, 36)
        out = digits[r] + out
        if not n:
            return out


_PART_OFF = {"oid", "sid", "lock", "lkLock", "sec", "lk", "mast"}


def _strip(v):
    if isinstance(v, dict):
        return {k: _strip(x) for k, x in v.items() if k not in _PART_OFF}
    if isinstance(v, list):
        return [_strip(x) for x in v]
    return v


def part_copies(src: list[dict], sec: str) -> tuple[list[dict], str]:
    """partCopies + partSig: the part's slides as the talk holds them
    (in `sec`, marked lk, every object locked) and their signature."""
    copies = []
    for s0 in src:
        s = json.loads(json.dumps(_norm_slide(s0)))
        s["sec"], s["lk"] = sec, sec
        for a in s.get("annots", []):
            a["lkLock"], a["lock"] = 1, 1
        copies.append(s)
    text_ = json.dumps([[_strip(s), None] for s in copies],
                       separators=(",", ":"), ensure_ascii=False)
    return copies, _part_hash(text_)


# -------------------------------------------------------------- the deck
# ------------------------------------------------ the example presentations
# Presentations to open from Home's Example presentation menu, each a few
# slides that show one thing working, with an arrow and a few words on what
# to click. Pictures of the editor are the home page's own stills
# (tools/home_demos, their rings say where the control is) or
# tools/showcase/rb-*.webp, whose .json says the same.

DEMOS = REPO / "tools" / "home_demos"
#: the menu's examples, in its order: (deck name, what the menu says)
EXAMPLES = [("Overview", "Overview"), (NAME, "Showcase"),
            (CODE, "Runnable code"), ("Animation", "Animation"),
            ("Typewriter and highlight", "Typewriter and highlight"),
            ("Projects", "Projects"), ("Logbooks", "Logbooks"),
            ("Notes", "Notes"), ("Starboards", "Starboards"),
            ("Layers", "Layers"),
            ("Refreshing figures", "Refreshing figures")]


class Deck:
    """One example presentation's slides, objects named with its prefix."""

    def __init__(self, name: str, prefix: str) -> None:
        self.name, self.ids, self.prefix = name, Ids(prefix), prefix
        self.slides: list[dict] = []

    def oid(self) -> str:
        return self.ids()

    def add(self, *annots, notes="", **kw) -> None:
        s = {"layout": "blank", "panes": [], "annots": list(annots)}
        if notes:
            s["notes"] = notes
        s.update(kw)
        self.slides.append(s)

    def done(self, **extra) -> dict:
        for n, s in enumerate(self.slides):
            s["sid"] = f"{self.prefix}-s{n + 1:02d}"
        d = {"name": self.name, "slides": _num(self.slides), "showNums": 1,
             "tokens": TOKENS, "styles": STYLES}
        d.update(extra)
        return d

    # -- the pieces every slide is made of
    def words(self, x, y, w, said, style="body", **kw):
        return text(x, y, w, said, style, oid=self.oid(), **kw)

    def note(self, x, y, w, said, size=3.2, **kw):
        """What to click, in the accent: the words an arrow starts from."""
        kw.setdefault("align", "left")
        return text(x, y, w, said, "body", size=size, color="@accent", b=1,
                    name="Note", oid=self.oid(), **kw)

    def arrow(self, x1, y1, x2, y2):
        return {"k": "arrow", "x1": round(x1, 2), "y1": round(y1, 2),
                "x2": round(x2, 2), "y2": round(y2, 2), "color": "@accent",
                "sw": 4, "oid": self.oid()}

    def to_rect(self, x1, y1, r):
        """An arrow from (x1, y1) to the edge of r = [x, y, w, h] (page %)
        nearest it, stopping just short of the edge."""
        x, y, w, h = r
        tx = min(max(x1, x), x + w)
        ty = min(max(y1, y), y + h)
        if x < x1 < x + w and y < y1 < y + h:
            tx, ty = x + w / 2, y + h / 2
        dx, dy = tx - x1, ty - y1
        n = math.hypot(dx * PAGE_AR, dy) or 1
        back = 1.2
        return self.arrow(x1, y1, tx - dx / n * back, ty - dy / n * back)

    def code(self, x, y, w, src, lang="python", size=3.0, **kw):
        """Runnable code: Run down its side, its output under it.
        Shipped without an output, so each slide is the reader's to run."""
        a = {"k": "code", "x": x, "y": y, "w": w, "text": src, "lang": lang,
             "run": 1, "size": size}
        a.update(kw)
        a["oid"] = self.oid()
        return a

    @staticmethod
    def run_of(box: dict) -> list[float]:
        """Where a code box's Run button is, page %: outside its left
        edge, level with its first line (53c-code-run.js cbSideBtn)."""
        return [box["x"] - 3.0, box["y"] + 0.2, 2.6, 5.4]

    @staticmethod
    def line_of(box: dict, i: int, chars: int) -> list[float]:
        """Line i of a code box's code, page % (its type is `size` % of
        the page's height, a line 1.5 of that, the code inset 1.2 %)."""
        s = box["size"]
        cw = s * 0.6 / PAGE_AR
        return [box["x"] + 1.2, box["y"] + 1.2 + i * s * 1.5, chars * cw,
                s * 1.4]

    def picture(self, src: Path, x, y, w, alt, width=1100, bottom=96):
        """A still at its own proportions, as wide as w allows without
        going past `bottom` (page %, centred in w if it is narrower), and
        the map from its pixels to page % for arrows."""
        from PIL import Image

        raw = src if isinstance(src, bytes) else src.read_bytes()
        iw, ih = Image.open(io.BytesIO(raw)).size
        uri, ar = picture_uri(raw, width)
        h = round(w * PAGE_AR / ar, 2)
        if y + h > bottom:
            w0, h = w, round(bottom - y, 2)
            w = round(h * ar / PAGE_AR, 2)
            x = round(x + (w0 - w) / 2, 2)
        a = {"k": "image", "x": x, "y": y, "w": w, "h": h, "src": uri,
             "alt": alt, "shadow": "lift", "oid": self.oid()}

        def at(r):
            px, py, pw, ph = r
            return [x + px / iw * w, y + py / ih * h, pw / iw * w, ph / ih * h]
        return a, at

    def demo(self, name, step, x, y, w):
        """A home-page still (tools/home_demos/<name>/step-<n>.webp) with
        its alt text, and where its ring is on the page."""
        steps = json.loads((DEMOS / name / "steps.json").read_text("utf-8"))
        st = steps[step - 1]
        a, at = self.picture(DEMOS / name / st["img"], x, y, w, st["alt"])
        return a, (at(st["ring"]) if st.get("ring") else None), at

    def shot(self, name, x, y, w, alt, part=None):
        """A tools/showcase/<name>.webp crop and its controls, page %;
        part = (left, right) in its pixels keeps only that much of it, so
        a wide ribbon's buttons stay big enough to read."""
        from PIL import Image

        src: Path | bytes = SHOTS / f"{name}.webp"
        marks = json.loads((SHOTS / f"{name}.json").read_text("utf-8"))
        if part:
            im = Image.open(src)
            im = im.crop((part[0], 0, part[1], im.height))
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=82, method=6)
            src = buf.getvalue()
            marks = {k: [v[0] - part[0], *v[1:]] for k, v in marks.items()
                     if part[0] <= v[0] and v[0] + v[2] <= part[1]}
        a, at = self.picture(src, x, y, w, alt, width=1400)
        return a, {k: at(v) for k, v in marks.items()}


def runnable_deck() -> dict:
    """Runnable code: starts with print('Hello world') and a "click here to
    run" arrow to Run, then goes through the features in short words."""
    d = Deck(CODE, "rc")
    hello = d.code(30, 34, 50, "print('Hello world')", size=5.0)
    d.add(hello, d.note(4, 62, 24, "Click here to run", size=4.0),
          d.to_rect(14, 61, d.run_of(hello)))

    plot = d.code(30, 8, 60, "import matplotlib.pyplot as plt\n"
                  "plt.plot([1, 4, 9, 16, 25])\n"
                  "plt.show()", size=3.6)
    d.add(plot, d.note(3, 34, 24, "Plots show up under the code"),
          d.to_rect(14, 33, d.run_of(plot)))

    pkg = d.code(30, 8, 60, "import numpy as np\n"
                 "print(np.linspace(0, 1, 5))", size=3.6)
    d.add(pkg, d.note(3, 34, 24, "Packages load when you import them"),
          d.to_rect(14, 33, d.run_of(pkg)))

    one = d.code(8, 34, 38, "x = 5", size=3.6)
    two = d.code(54, 34, 38, "print(x * 2)", size=3.6)
    d.add(one, two,
          d.note(4, 14, 40, "1. Run this", size=3.6),
          d.to_rect(10, 22, d.run_of(one)),
          d.note(50, 14, 44, "2. Then this", size=3.6),
          d.to_rect(56, 22, d.run_of(two)),
          d.words(8, 72, 84, "Code boxes share variables, like notebook "
                  "cells.", "small", size=2.8))

    anim = d.code(22, 8, 72, "import random\n"
                  "print(random.randint(1, 100))", size=4.0,
                  focus={"at": 0, "fx": "run"})
    pic, m = d.shot("rb-code", 25, 36, 50, "The Code tab's buttons for "
                    "code in the show", part=(1010, 1400))
    d.add(anim, pic,
          d.note(20, 74, 70, "Run as animation: runs on a click in the "
                 "show", size=3.0),
          d.to_rect(m["runclick"][0] + m["runclick"][2] / 2, 73,
                    m["runclick"]))

    live = d.code(22, 8, 72, "print('Change me in the show')", size=4.0)
    d.add(live, dict(pic, oid=d.oid()),
          d.note(8, 74, 70, "Edit during presentation: change the code "
                 "in the show", size=3.0),
          d.to_rect(m["live"][0] + m["live"][2] / 2, 73, m["live"]))

    js = d.code(6, 22, 42, "console.log('Hello from JavaScript')",
                lang="javascript", size=2.6)
    r = d.code(56, 22, 38, "print('Hello from R')", lang="r", size=2.6)
    pic, m = d.shot("rb-code", 8, 44, 30, "The Code tab's Language menu",
                    part=(195, 380))
    d.add(js, r,
          d.note(4, 6, 92, "JavaScript and R work too", size=4.0),
          pic,
          d.note(44, 60, 40, "Pick the language here", size=3.0),
          d.to_rect(43, 61, m["lang"]))

    pic, m = d.shot("rb-objects", 8, 30, 84, "The Objects tab of the "
                    "ribbon, with Runnable code at its right")
    d.add(d.note(6, 8, 88, "Add your own: Objects, then Runnable code",
                 size=3.8),
          pic,
          d.to_rect(m["tab"][0] + m["tab"][2] / 2, 20, m["tab"]),
          d.to_rect(m["runcode"][0] + m["runcode"][2] / 2, 20, m["runcode"]))

    mine = d.code(30, 34, 50, "print('Your turn')", size=5.0)
    d.add(mine, d.note(4, 62, 24, "Change it and run it", size=4.0),
          d.to_rect(14, 61, d.run_of(mine)))
    return d.done(cbLive=1, notes="Code you can run on every slide.")


def animation_deck() -> dict:
    """Animation: a cover that keeps moving, every kind of motion, entrances
    that run themselves, and Move between slides."""
    d = Deck("Animation", "an")
    floats = [("ellipse", 6, 10, 9, "@calm", "drift"),
              ("star", 84, 8, 9, "@warm", "spin"),
              ("ellipse", 12, 70, 6, "@accent", "bob"),
              ("rect", 80, 66, 8, "@lift", "sway"),
              ("star", 46, 80, 5, "@accent", "pulse"),
              ("ellipse", 64, 14, 4, "@lift", "bob"),
              ("ellipse", 30, 12, 3, "@warm", "glow"),
              ("rect", 60, 78, 4, "@calm", "wobble"),
              ("star", 22, 44, 4, "@calm", "breathe"),
              ("ellipse", 88, 42, 5, "@accent", "drift")]
    d.add(*[shape(k, x, y, w, fill=1, fillc=c, color=c, motion=mv,
                  oid=d.oid()) for k, x, y, w, c, mv in floats],
          d.words(10, 36, 80, "Slides that move", "title", align="center"),
          d.words(10, 52, 80, "Click Present to watch", "subtitle",
                  align="center"))
    moves = [("ic-star", "wobble", "Wobble"), ("ic-cloud", "bob", "Float"),
             ("ic-heart", "pulse", "Pulse"), ("ic-leaf", "sway", "Sway"),
             ("ic-cycle", "spin", "Spin"), ("ic-flag", "swing", "Swing"),
             ("ic-bulb", "breathe", "Breathe"), ("ic-chat", "jelly", "Jelly"),
             ("ic-target", "glow", "Glow"), ("ic-pencil", "tilt", "Tilt")]
    hues = ["@accent", "@calm", "@warm", "@lift", "#7fb3ff"]
    mo = []
    for i, (ic, mv, lab) in enumerate(moves):
        col, row = i % 5, i // 5
        x, y = 9 + col * 18, 30 + row * 30
        mo.append(shape(ic, x + 2, y, 8, color=hues[col], sw=3, motion=mv,
                        oid=d.oid()))
        mo.append(d.words(x - 2, y + 16, 16, lab, "small", align="center"))
    d.add(d.note(6, 6, 88, "Animation › Motion keeps things moving",
                 size=3.6),
          *mo)
    fx = [("appear", "Appear"), ("fade", "Fade"), ("rise", "Float up"),
          ("zoom", "Grow"), ("slide", "Fly in"), ("turn", "Page turn"),
          ("type", "Typewriter")]
    tiles = [tile(5 + i * 13, 40, 12, 16, lab, size=2.6,
                  anim=({"type": t, "order": i, "after": 1} if i else
                        {"type": t, "order": i}),
                  oid=d.oid()) for i, (t, lab) in enumerate(fx)]
    d.add(d.note(6, 6, 88, "Click Present, then click once", size=3.6),
          *tiles,
          d.note(6, 70, 60, "The rest follow by themselves", size=3.0),
          d.to_rect(30, 69, [5, 40, 12, 16]))
    trio = [("ellipse", 10, 40, 14, "@calm"), ("rect", 32, 56, 14, "@accent"),
            ("star", 54, 40, 14, "@warm")]
    ids = [d.oid() for _ in trio]
    d.add(*[dict(shape(k, x, y, w, fill=1, fillc=c, color=c), oid=i)
            for (k, x, y, w, c), i in zip(trio, ids, strict=True)],
          d.note(6, 6, 88, "Present, then press →: the shapes move",
                 size=3.6),
          d.to_rect(60, 18, [54, 40, 14, 14 * PAGE_AR]))
    d.add(*[dict(shape(k, x, y, w, fill=1, fillc=c, color=c), oid=i)
            for (k, x, y, w, c), i in zip(
                [("ellipse", 70, 66, 9, "@calm"),
                 ("rect", 8, 30, 30, "@accent"),
                 ("star", 76, 22, 18, "@warm")], ids, strict=True)],
          d.note(44, 40, 28, "Slide transition: Move", size=3.0),
          trans="move")
    return d.done(notes="Click Present to watch.")


def typewriter_deck() -> dict:
    """Typewriter and highlight: points that type themselves out and light
    up as they arrive."""
    d = Deck("Typewriter and highlight", "tw")
    pts = d.words(10, 24, 50, "dot points\nhighlighted\nby\neach\npoint",
                  "h2", size=5.0, color="@ink", list="bullet",
                  anim={"type": "type", "order": 0, "by": "para", "hl": 2,
                        "hlcol": "@accent"})
    d.add(d.words(10, 10, 80, "In Junoview you can have", "h1"), pts,
          d.note(64, 40, 32, "Click Present, then click", size=3.2),
          d.to_rect(64, 44, [10, 24, 40, 52]),
          d.note(10, 84, 84, "Animation › Typewriter", size=2.8))
    grow = d.words(10, 26, 56, "Every point is on the slide from the start\n"
                   "Each click lights the next one up\n"
                   "and makes it a little bigger\n"
                   "while the others dim", "h3", size=3.6, color="@ink",
                   list="bullet",
                   anim={"type": "appear", "order": 0, "by": "para", "hl": 1,
                         "hlfx": "grow", "hlsize": 116, "hlrest": "dim",
                         "hlcol": "@accent"})
    d.add(d.words(10, 10, 80, "Or light up one point at a time", "h1"),
          grow,
          d.note(68, 40, 28, "Click to step through", size=3.2),
          d.to_rect(68, 44, [10, 26, 50, 36]),
          d.note(10, 84, 84, "Timing › Text sequence › Highlight only",
                 size=2.8))
    return d.done(notes="Click Present, then click.")


def steps_deck(name: str, prefix: str, steps, notes: str) -> dict:
    """One home-page still a slide, a short line over it and an arrow to
    what to click: steps are (still, step, words[, spot]), spot a box in
    the still's pixels for when its own ring is not the thing to point
    at."""
    d = Deck(name, prefix)
    for name_, step, said, *spot in steps:
        pic, ring, at = d.demo(name_, step, 6, 22, 88)
        target = at(spot[0]) if spot else ring
        parts = [pic, d.note(6, 6, 88, said, size=3.6)]
        if target:
            parts.append(d.to_rect(target[0] + target[2] / 2, 19, target))
        d.add(*parts)
    return d.done(notes=notes)


def layers_deck() -> dict:
    return steps_deck("Layers", "ly", [
        ("layers", 1, "The Layers tab beside the slide lists everything"),
        ("layers", 2, "Click the eye to hide something",
         [1446, 197, 24, 24]),
        ("layers", 3, "Click the lock so it can't move",
         [1482, 370, 24, 24]),
        ("layers", 4, "Pick a row, then Object › Bring to front")],
        "Layers, step by step.")


def projects_deck() -> dict:
    """Projects: one folder of presentations, logbooks, notes and pictures."""
    return steps_deck("Projects", "pj", [
        ("tree", 1, "Home › Projects › New project"),
        ("tree", 2, "Add presentations, logbooks and starboards"),
        ("tree", 3, "Double-click a file to open it"),
        ("reuse", 1, "Every file uses the project's pictures"),
        ("reuse", 3, "All images shows where each picture is used"),
        ("reuse", 4, "Refresh updates it everywhere")],
        "Files that belong together, in one project.")


def logbooks_deck() -> dict:
    """Logbooks: Word-style documents."""
    return steps_deck("Logbooks", "lb", [
        ("pages", 1, "Home › Logbooks › New logbook"),
        ("pages", 2, "Type, with titles and headings"),
        ("pages", 3, "Paste charts into the text"),
        ("notes", 1, "Footnotes"),
        ("notes", 4, "Citations from a .bib file"),
        ("docx", 2, "Word files open as logbooks"),
        ("docx", 4, "File › Word (.docx) saves it for Word")],
        "Documents, like Word.")


def notes_deck() -> dict:
    return steps_deck("Notes", "nt", [
        ("jot", 1, "Home › Notes › New notes page"),
        ("jot", 2, "Click Take a note and type"),
        ("jot", 3, "Give notes a colour"),
        ("jot", 4, "Search by word, label or colour"),
        ("notein", 2, "Link a note onto a slide"),
        ("notein", 4, "Change the note and the slide changes")],
        "Notes, and notes on slides.")


def starboards_deck() -> dict:
    return steps_deck("Starboards", "sb", [
        ("board", 1, "Home › Starboards › New starboard"),
        ("board", 2, "One big board: See everything zooms out"),
        ("board", 3, "Scroll to move, Ctrl+scroll to zoom"),
        ("show", 1, "Set where the board opens"),
        ("show", 2, "Present opens it there")],
        "One endless board to pan and zoom.")


def refresh_deck() -> dict:
    return steps_deck("Refreshing figures", "rf", [
        ("update", 1, "Slides from a notebook keep their figures linked"),
        ("update", 2, "Re-run the notebook, then Info › Reload"),
        ("update", 4, "Home › Update shows what changed"),
        ("update", 5, "Use new version puts it on the slide")],
        "Figures that keep up with your notebook.")


def overview_deck() -> dict:
    """Overview: one slide a feature, the editor showing it."""
    d = Deck("Overview", "ov")
    d.add(d.words(8, 30, 84, "What Junoview does", "title"),
          d.words(8, 48, 84, "Press → to go through", "subtitle"))
    for title, name, step in [
            ("Run code on a slide", "run", 2),
            ("Projects: files that belong together", "tree", 2),
            ("Logbooks: documents, like Word", "pages", 2),
            ("Notes", "jot", 2),
            ("Starboards: one big board", "board", 2),
            ("Version history", "history", 1),
            ("Layers", "layers", 1),
            ("Figures from your Jupyter notebooks", "update", 1),
            ("Figures that refresh after a re-run", "update", 4),
            ("Hide the code, keep the figures", "filters", 3),
            ("Trace the cells behind a figure", "trace", 2),
            ("Objects that move between slides", "move", 3),
            ("Markdown on a slide", "markdown", 3)]:
        steps = json.loads((DEMOS / name / "steps.json").read_text("utf-8"))
        pic, ring, _ = d.demo(name, step, 10, 22, 80)
        parts = [d.words(6, 4, 88, title, "h1"),
                 d.note(6, 13, 88, steps[step - 1]["caption"], size=2.8), pic]
        if ring:
            parts.append(d.to_rect(ring[0] + ring[2] / 2, 19, ring))
        d.add(*parts)
    return d.done(notes="One slide a feature.")


# --------------------------------------------------- the guides' examples
# An interactive guide (js/deck/67-interactive-guides.js GUIDES) goes
# through one feature on an example of its own: a few slides of the
# notebook's figures, with the one thing the guide is about left to do. The
# guide finds what it points at by an object's name, so a name here is part
# of the guide.

#: the guides, in the order Home lists them: (deck name, guide id)
GUIDES = [("Style system guide", "styles"), ("Runnable code guide", "code"),
          ("Linked pictures guide", "link"),
          ("Linked text guide", "linktext")]


def figure(d: Deck, anchor: str, x, y, w, **kw) -> dict:
    """One of the notebook's figures, live, in a box of its own shape."""
    from PIL import Image

    im = Image.open(io.BytesIO(notebook_png(f"#| id: {anchor}")))
    h = round(w * PAGE_AR * im.height / im.width, 2)
    return cell(anchor, x, y, w, h, oid=d.oid(), **kw)


def guide_done(d: Deck, **extra) -> dict:
    refs = sorted(_refs(d.slides))
    if refs:
        extra["live"] = {r: 1 for r in refs}
    return d.done(**extra)


def style_guide_deck() -> dict:
    """Three slides with a Heading 1 each. The first heading was changed by
    hand, so the Style system has one that differs to put back."""
    d = Deck("Style system guide", "gs")
    for title, anchor, said, odd in [
            ("The summer mean", "clim_map",
             "500 hPa height, December to February.",
             {"size": 3.4, "color": "@accent"}),
            ("How often the Tasman blocks", "block_freq",
             "Blocked days in each summer.", {}),
            ("A blocked day", "block_comp",
             "The mean of every blocked day.", {})]:
        d.add(d.words(5, 6, 90, title, "h1", **odd),
              figure(d, anchor, 5, 24, 56),
              d.words(65, 28, 30, said))
    return guide_done(d)


def code_guide_deck() -> dict:
    """An empty slide to put a code box on, then one that plots."""
    d = Deck("Runnable code guide", "gc")
    d.add(d.words(5, 6, 90, "Code that runs on the slide", "h1"))
    plot = d.code(26, 28, 52, "import matplotlib.pyplot as plt\n"
                  "days = [12, 9, 15, 7, 11]\n"
                  "plt.bar(range(2019, 2024), days)\n"
                  "plt.show()", size=3.0)
    d.add(d.words(5, 6, 90, "Blocked days each summer", "h1"), plot,
          d.note(3, 52, 20, "Click Run"),
          d.to_rect(12, 50, d.run_of(plot)))
    return guide_done(d, cbLive=1)


def link_guide_deck() -> dict:
    """Two figures of one shape at two sizes, to link in size."""
    d = Deck("Linked pictures guide", "gl")
    d.add(d.words(5, 6, 90, "A blocked day and an El Niño summer", "h1"),
          figure(d, "block_comp", 5, 22, 52, name="Big picture"),
          figure(d, "enso_comp", 63, 22, 30, name="Small picture"))
    return guide_done(d)


def linktext_guide_deck() -> dict:
    """Two labels that look different, to link in text style."""
    d = Deck("Linked text guide", "gt")
    d.add(d.words(5, 6, 90, "Two summers, side by side", "h1"),
          figure(d, "block_comp", 5, 22, 44),
          figure(d, "enso_comp", 51, 22, 44),
          d.words(5, 63, 44, "Blocked days", name="First label"),
          d.words(51, 63, 44, "El Niño summers", size=3.8, color="@accent",
                  name="Second label"))
    return guide_done(d)


def guide_decks() -> list[dict]:
    return [style_guide_deck(), code_guide_deck(), link_guide_deck(),
            linktext_guide_deck()]


def example_decks() -> list[dict]:
    return [overview_deck(), runnable_deck(), animation_deck(),
            typewriter_deck(), projects_deck(), logbooks_deck(),
            notes_deck(), starboards_deck(), layers_deck(), refresh_deck(),
            *guide_decks()]


def presentations() -> list[dict]:
    slides, part_at = deck_slides()
    part = _num(part_slides())
    for n, s in enumerate(slides):
        s["sid"] = f"sc-s{n + 1:02d}"
    # the agenda's links name each section's first slide, by its sid,
    # so reordering the deck cannot point them anywhere else
    first: dict[str, str] = {}
    for s in slides[1:]:
        first.setdefault(s["sec"], s["sid"])
    for a in slides[0]["annots"]:
        if a.get("link", {}).get("sid", "").startswith("@"):
            a["link"]["sid"] = first[a["link"]["sid"][1:]]
    slides = _num(slides)
    copies, sig = part_copies(part, "part")
    slides[part_at:part_at] = copies
    sections = {k: {"name": nm, "color": col}
                for k, (nm, col) in SECTIONS.items()}
    sections["anim"]["trans"] = "fade"
    sections["part"]["link"] = {"deck": PART, "sig": sig, "at": 1761300000000}
    badge_look: dict = {}
    stamp(badge_look, "caption")
    show = {
        "name": NAME,
        "slides": slides,
        "showNums": 1,
        "tokens": TOKENS,
        "styles": STYLES,
        "sections": sections,
        "cuts": {"quick": {"name": "Quick tour"}},
        "components": {
            BADGE: {"name": "Corner badge", "w": 30, "h": 3.2, "link": "place",
                    "x": BADGE_AT[0], "y": BADGE_AT[1],
                    "items": [{"k": "text", "props": badge_look,
                               "rel": {"x": 0, "y": 0, "w": 1, "h": 1}}]},
            "c2": {"name": "Card", "w": 28, "h": 24,
                   "items": [{"k": "text", "props": {
                       "size": 2.3, "align": "center", "bgc": "@surface",
                       "color": "@ink"},
                       "rel": {"x": 0, "y": 0, "w": 1, "h": 1}}]}},
        "animRule": {"k": {"title": {"fx": "none"},
                           "text": {"fx": "fade", "st": "click", "by": "para"},
                           "figure": {"fx": "rise", "st": "click"}},
                     "nw": 1},
        "bib": {
            "pelly2003": {"type": "article", "author": "Pelly, Jennifer L. and "
                          "Hoskins, Brian J.", "title": "A New Perspective on "
                          "Blocking", "journal": "Journal of the Atmospheric "
                          "Sciences", "year": "2003", "volume": "60",
                          "number": "5", "pages": "743--755"},
            "tibaldi1990": {"type": "article", "author": "Tibaldi, Stefano and "
                            "Molteni, Franco", "title": "On the operational "
                            "predictability of blocking", "journal": "Tellus A",
                            "year": "1990", "volume": "42", "number": "3",
                            "pages": "343--365"},
            "trenberth1997": {"type": "article", "author": "Trenberth, Kevin E.",
                              "title": "The Definition of El Niño",
                              "journal": "Bulletin of the American "
                              "Meteorological Society", "year": "1997",
                              "volume": "78", "number": "12",
                              "pages": "2771--2777"}},
        "cite": {"style": "num"},
        "talkMins": 20,
        "notes": "The feature showcase. Every slide names the button that "
                 "does what it shows.",
    }
    show["live"] = {r: 1 for r in sorted(_refs(slides))}
    part_deck = {"name": PART, "slides": part, "tokens": TOKENS,
                 "styles": STYLES, "live": {r: 1 for r in sorted(_refs(part))}}
    return [show, part_deck, *example_decks()]


def _refs(slides: list[dict]) -> set[str]:
    out = set()
    for s in slides:
        for a in s.get("annots", []):
            if a.get("k") == "cell" and a.get("ref"):
                out.add(a["ref"])
            for f in a.get("frames") or []:
                if f.get("ref"):
                    out.add(f["ref"])
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-o", "--out", type=Path,
                    help="write a copy of the example notebook here instead")
    args = ap.parse_args(argv)
    pres = presentations()
    problems = [p for p in validate_deck({"presentations": pres})
                if p.level == "error"]
    for p in problems:
        print(f"{p.level}: {p.path}: {p.message}")
    if problems:
        return 1
    target = args.out or NB
    if target != NB:
        shutil.copyfile(NB, target)
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "showcase.json"
        deck.write_text(json.dumps({"presentations": pres}, ensure_ascii=False),
                        encoding="utf-8")
        embed_deck(target, deck)
    # the embed went through as_presentations, which drops what it does
    # not know: say what survived, so a dropped key is seen here
    nb = json.loads(target.read_text(encoding="utf-8"))
    got = nb["metadata"]["semantic"]["presentations"]
    lost = [k for k in pres[0] if k not in got[0]]
    n = sum(len(p["slides"]) for p in got)
    size = len(json.dumps(got, ensure_ascii=False)) // 1024
    print(f"wrote {target.name}: {len(got)} presentations, {n} slides, "
          f"{size} KB of deck" + (f"; LOST {lost}" if lost else ""))
    for name in sorted({m.group(1) for m in re.finditer(
            r"\[screenshot: ([a-z-]+)\]", json.dumps(got))}):
        print("  no screenshot yet:", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
