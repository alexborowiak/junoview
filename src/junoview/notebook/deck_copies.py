"""Which kept copy of a notebook's cell a ref names.

A ref names the copy of a cell that a presentation keeps (``emb``), and the
editor holds one copy for each ref, for every presentation that is open. In a
project file two presentations can each have a copy of their own under one
ref: the figure as it was when each of them was last updated. The second one
is given a version of the cell for its ref, ``notebook::cell~v1a2b3c4``, as
the editor does for a file it reads (assets/js/deck/10-decks.js, "A version of
a cell"), so each presentation goes on showing the figure it was saved with.

Nothing here changes a presentation it is given: what it renames is a copy.
"""

from __future__ import annotations

import re
import zlib

#: the version at the end of a ref
_VERSION = re.compile(r"~v[0-9a-z]{7}(-\d+)?$")
_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
_HALF = re.compile("[\ud800-\udfff]")

#: what one copy of a card may have and another copy of the same card not:
#: scripts and handlers, which a copy saved again is written without; the
#: cell's number; the buttons over a figure; whether a note was measured for
#: its Show more; and what MathJax noted of the page it typeset it on
#: (sameCardHtml in 10-decks.js)
_LOOSE = tuple((re.compile(rx, re.I | re.S), to) for rx, to in (
    (r"<(script|noscript)\b.*?</\1\s*>", ""),
    (r"""(<[a-z][^<>]*?)\son[a-z]+=("[^"]*"|'[^']*')""", r"\1"),
    (r'(<[a-z][^<>]*)\sdata-jvout="[^"]*"', r"\1"),
    (r'<div class="figzoom".*?</div>', ""),
    (r'(<mjx-container\b[^>]*?)\sctxtmenu_counter="\d+"', r"\1"),
    (r"(<mjx-container\b[^>]*?)font-size:\s*[\d.]+%;?\s*", r"\1"),
))
_PIC = re.compile(r'\ssrc="(data:[^"]*)"')
_BODY = re.compile(r"^<div\b[^>]*>")
_CLAMP = re.compile(r'\sdata-mdclamp="[^"]*"|\s(?:mdclamp|mdopen)(?=[\s"])')


def cell_of(ref: str) -> str:
    """The cell a ref shows, its version left out."""
    return _VERSION.sub("", ref)


def copy_sum(copy: dict) -> str:
    """What a copy is, in seven letters: the editor's ``embSum`` (the CRC-32
    of its card and its code, in base 36)."""
    text = _html(copy) + "\x01" + _code(copy)
    try:
        data = text.encode()
    except UnicodeEncodeError:
        # half a character, which JavaScript writes as U+FFFD
        data = _HALF.sub("\ufffd", text).encode()
    h, out = zlib.crc32(data), ""
    while h:
        h, d = divmod(h, 36)
        out = _DIGITS[d] + out
    return out.rjust(7, "0")


def same_copy(a: dict, b: dict) -> bool:
    """Whether two copies are one figure (the editor's ``embIs``). Two
    different pictures are told apart first, without reading the rest."""
    x, y = _html(a), _html(b)
    if not x or not y:
        return False
    if _code(a) and _code(b) and _code(a) != _code(b):
        return False
    return x == y or (_picture(x) == _picture(y) and _plain(x) == _plain(y))


def own_copies(presentations: list) -> list:
    """The presentations of a project file as it is read, each ref naming one
    copy: the first presentation to bring one keeps the ref, and one that has
    another copy there is given a version of the cell for it."""
    held: dict[str, dict] = {}          # ref -> the copy it names
    of: dict[str, list[str]] = {}       # cell -> the refs that name one
    out = []
    for p in presentations:
        names = {}
        for ref, copy in _copies(p).items():
            name = _name(ref, copy, held, of.get(cell_of(ref), []))
            if name not in held:
                held[name] = copy
                of.setdefault(cell_of(ref), []).append(name)
            if name != ref:
                names[ref] = name
        out.append(_renamed(p, names) if names else p)
    return out


def copy_named(ref: str, emb: dict) -> dict | None:
    """The copy that the version in ``ref`` names, where ``emb`` still has it
    under another name of the cell."""
    ver = _VERSION.search(ref)
    if ver is None:
        return None
    want, cell = ver.group()[2:9], cell_of(ref)
    for r, copy in emb.items():
        if (cell_of(r) == cell and isinstance(copy, dict) and _html(copy)
                and copy_sum(copy) == want):
            return copy
    return None


def _html(copy: dict) -> str:
    v = copy.get("html")
    return v if isinstance(v, str) else ""


def _code(copy: dict) -> str:
    v = copy.get("code")
    return v if isinstance(v, str) else ""


def _picture(html: str) -> str:
    m = _PIC.search(html)
    return m.group(1) if m else ""


def _plain(html: str) -> str:
    """A card without what `_LOOSE` lists."""
    html = _BODY.sub(lambda m: _CLAMP.sub("", m.group()), html)
    for rx, to in _LOOSE:
        html = rx.sub(to, html)
    return html


def _copies(p: object) -> dict:
    """The copies a presentation shows as its own. A live link shows its
    notebook, and what it last showed is no other presentation's."""
    if not isinstance(p, dict) or not isinstance(p.get("emb"), dict):
        return {}
    live = p.get("live")
    live = live if isinstance(live, dict) else {}
    return {r: c for r, c in p["emb"].items()
            if isinstance(c, dict) and _html(c) and not live.get(r)}


def _name(ref: str, copy: dict, held: dict, others: list) -> str:
    """The name for ``copy``: ``ref`` when it is the copy kept there, or a
    version nothing else has; else a name the copy has already; else ``ref``
    if it is free, or a new version of the cell (the editor's
    ``embNameFor``)."""
    if ref in held:
        if same_copy(held[ref], copy):
            return ref
    elif _VERSION.search(ref):
        return ref
    for name in sorted(others, key=len):
        if same_copy(held[name], copy):
            return name
    if ref not in held:
        return ref
    first = name = f"{cell_of(ref)}~v{copy_sum(copy)}"
    n = 1
    while name in held:
        n += 1
        name = f"{first}-{n}"
    return name


def _renamed(p: dict, names: dict) -> dict:
    """``p`` with each ref that has a new name under that name, wherever a
    presentation or a collection holds one."""
    def one(o):
        ref = o.get("ref") if isinstance(o, dict) else None
        return ({**o, "ref": names[ref]}
                if isinstance(ref, str) and ref in names else o)

    def each(seq, fn):
        return [fn(x) for x in seq] if isinstance(seq, list) else seq

    def annot(a):
        if not isinstance(a, dict):
            return a
        if a.get("k") == "cell":
            return one(a)
        if a.get("k") == "flip" and isinstance(a.get("frames"), list):
            return {**a, "frames": each(a["frames"], one)}
        return a

    def slide(s):
        if not isinstance(s, dict):
            return s
        s = dict(s)
        if isinstance(s.get("annots"), list):
            s["annots"] = each(s["annots"], annot)
        if isinstance(s.get("panes"), list):
            s["panes"] = [names.get(r, r) if isinstance(r, str) else r
                          for r in s["panes"]]
        return s

    def lecture(lec):
        if not isinstance(lec, dict) or not isinstance(lec.get("sl"), dict):
            return lec
        return {**lec, "sl": {k: slide(s) for k, s in lec["sl"].items()}}

    def item(it):
        it = one(it)
        if isinstance(it, dict) and isinstance(it.get("under"), list):
            it = {**it, "under": each(it["under"], one)}
        return it

    out = dict(p)
    for key, fn in (("slides", slide), ("lecs", lecture), ("items", item)):
        if isinstance(p.get(key), list):
            out[key] = each(p[key], fn)
    out["emb"] = {names.get(r, r): c for r, c in p["emb"].items()}
    return out
