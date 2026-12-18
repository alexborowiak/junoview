"""A notes page's notes, checked.

A notes page is a kind of deck (``kind`` "notes"). Its notes are ``cards``
and their labels ``labels``; ``ntypes`` are the types a note may have,
``nboard`` the board columns, ``nviews`` the saved views and ``ntbl`` how
each type's table is laid out. This is the
Python half of ``jnNorm`` in ``assets/js/deck/59-notes.js`` (and of
``jnPropsNorm`` and ``jnTypeNorm`` in ``59h-notes-types.js``): the same
input gives the same shape, so a page written by the project file comes
back as it was saved.
"""

from __future__ import annotations

import math
import re
import time
from typing import Any

_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")
_DUE = re.compile(r"\d{4}-\d\d-\d\d(T\d\d:\d\d)?")
_DAY = re.compile(r"\d{4}-\d\d-\d\d")
_PIC = re.compile(r"(data:image/(png|jpe?g|gif|webp|svg\+xml|bmp|avif)[;,]"
                  r"|https?://)", re.I)

#: the colours a note can have, besides none (``jnColors``)
NOTE_COLORS = ("red", "orange", "yellow", "green", "teal", "blue", "indigo",
               "purple", "pink", "brown", "grey")

#: the icons a type may wear (``jnTypeIcons``)
TYPE_ICONS = ("notes", "person", "comment", "book", "bulb", "folder", "star",
              "flag", "heart", "bookmark", "tag", "link", "image", "clock",
              "calendar", "checklist", "pin", "quote", "code", "present")

#: what a property may hold (``jnPropKinds``); "links" is kept as a "link"
#: of many
PROP_KINDS = ("text", "num", "date", "tick", "choice", "link", "links")


def _num(v: Any) -> int | float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return 0
    try:
        return v if math.isfinite(v) else 0
    except OverflowError:       # an integer the page reads as Infinity
        return 0


def _label(v: Any) -> str:
    return re.sub(r"\s+", " ", str("" if v is None else v)).strip()[:60]


def _ident(v: Any, stem: str) -> str:
    return v if isinstance(v, str) and _ID.fullmatch(v) else stem


def _finite(v: Any) -> bool:
    try:
        return math.isfinite(v)
    except OverflowError:       # an integer the page reads as Infinity
        return False


def _props(p: Any) -> dict[str, Any] | None:
    """A note's properties, their shape checked (``jnPropsNorm``)."""
    if not isinstance(p, dict):
        return None
    out: dict[str, Any] = {}
    for k, v in p.items():
        if len(out) >= 60 or not (isinstance(k, str) and _ID.fullmatch(k)):
            continue
        if v is True:
            v = 1
        elif isinstance(v, bool):
            continue
        elif isinstance(v, str):
            v = v[:5000]
            if not v:
                continue
        elif isinstance(v, (int, float)):
            if not _finite(v):
                continue
        elif isinstance(v, list):
            ids: list[str] = []
            for x in v:
                if isinstance(x, str) and _ID.fullmatch(x) and x not in ids:
                    ids.append(x)
            v = ids[:200]
            if not v:
                continue
        else:
            continue
        out[k] = v
    return out or None


def _type(t: Any) -> dict[str, Any] | None:
    """One type a page's notes may be of (``jnTypeNorm``)."""
    if not (isinstance(t, dict) and isinstance(t.get("id"), str)
            and _ID.fullmatch(t["id"])):
        return None
    o: dict[str, Any] = {"id": t["id"], "name": _label(t.get("name")) or "Type"}
    if t.get("ic") in TYPE_ICONS:
        o["ic"] = t["ic"]
    if t.get("color") in NOTE_COLORS:
        o["color"] = t["color"]
    o["props"] = _prop_defs(t.get("props"))
    return o


def _prop_defs(v: Any) -> list[dict[str, Any]]:
    """A type's fields, or a note's own (``jnPropDefsNorm``)."""
    props: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in v if isinstance(v, list) else []:
        if not (isinstance(p, dict) and isinstance(p.get("id"), str)
                and _ID.fullmatch(p["id"]) and p["id"] not in seen):
            continue
        seen.add(p["id"])
        if len(props) >= 30:
            continue
        q: dict[str, Any] = {"id": p["id"],
                             "name": _label(p.get("name")) or "Property",
                             "k": p["k"] if p.get("k") in PROP_KINDS else "text"}
        if q["k"] == "links":
            q["k"], q["many"] = "link", 1
        elif q["k"] == "link" and p.get("many"):
            q["many"] = 1
        if q["k"] == "choice":
            opts: list[str] = []
            for w in p["opts"] if isinstance(p.get("opts"), list) else []:
                lab = _label(w)
                if lab and lab not in opts:
                    opts.append(lab)
            q["opts"] = opts[:40]
            # a choice's colour, for the choices that have one
            raw = p.get("oc")
            oc: dict[str, Any] = raw if isinstance(raw, dict) else {}
            cols = {w: oc[w] for w in q["opts"] if oc.get(w) in NOTE_COLORS}
            if cols:
                q["oc"] = cols
        props.append(q)
    return props


def note_types(p: dict[str, Any]) -> list[dict[str, Any]]:
    """The types a notes page's notes may be of, every one checked."""
    out: list[dict[str, Any]] = []
    for raw in p["ntypes"] if isinstance(p.get("ntypes"), list) else []:
        t = _type(raw)
        if t is not None and all(x["id"] != t["id"] for x in out):
            out.append(t)
    return out[:60]


_BOARD_BY = re.compile(r"edited|made|title|p:[A-Za-z0-9_-]{1,40}")


def note_board(p: dict[str, Any]) -> dict[str, Any] | None:
    """A notes page's board columns (``jnBoardNorm``): at most forty
    boards of sixty columns, each column keeping only ``max``, ``fold``,
    ``old`` and ``by``."""
    b = p.get("nboard")
    if not isinstance(b, dict):
        return None
    out: dict[str, Any] = {}
    for k, cols in b.items():
        if (len(out) >= 40 or not isinstance(k, str) or not k or len(k) > 120
                or not isinstance(cols, dict)):
            continue
        oc: dict[str, Any] = {}
        for v, c in cols.items():
            if (len(oc) >= 60 or not isinstance(v, str) or len(v) > 60
                    or not isinstance(c, dict)):
                continue
            o: dict[str, Any] = {}
            m = c.get("max")
            if (isinstance(m, (int, float)) and not isinstance(m, bool)
                    and _finite(m) and m >= 1):
                o["max"] = min(999, math.floor(m))
            if c.get("fold"):
                o["fold"] = 1
            if c.get("old"):
                o["old"] = 1
            by = c.get("by")
            if isinstance(by, str) and _BOARD_BY.fullmatch(by):
                o["by"] = by
            if o:
                oc[v] = o
        if oc:
            out[k] = oc
    return out or None


def _tbl_lay(x: Any) -> dict[str, Any] | None:
    """How a type's table is laid out (``jnTblLayNorm``): ``show`` {a field
    or 'text': 1 or 0}, ``w`` {a column: px, 60 to 2000} and ``grp``, the
    field its rows are grouped by; sixty of each at the most."""
    if not isinstance(x, dict):
        return None
    o: dict[str, Any] = {}
    sh: dict[str, int] = {}
    for k, v in (x["show"].items() if isinstance(x.get("show"), dict) else ()):
        if (len(sh) < 60 and isinstance(k, str) and _ID.fullmatch(k)
                and (isinstance(v, bool) or (isinstance(v, (int, float))
                                             and v in (0, 1)))):
            sh[k] = 1 if v else 0
    w: dict[str, int] = {}
    for k, v in (x["w"].items() if isinstance(x.get("w"), dict) else ()):
        if (len(w) < 60 and isinstance(k, str) and _ID.fullmatch(k)
                and isinstance(v, (int, float)) and not isinstance(v, bool)
                and _finite(v) and v > 0):
            w[k] = max(60, min(2000, math.floor(v + 0.5)))
    if sh:
        o["show"] = sh
    if w:
        o["w"] = w
    if isinstance(x.get("grp"), str) and _ID.fullmatch(x["grp"]):
        o["grp"] = x["grp"]
    return o or None


def note_tables(p: dict[str, Any]) -> dict[str, Any] | None:
    """A notes page's tables (``jnTblNorm``): {a type's id: its table's
    layout}, sixty at the most."""
    t = p.get("ntbl")
    if not isinstance(t, dict):
        return None
    out: dict[str, Any] = {}
    for k, x in t.items():
        lay = (_tbl_lay(x) if len(out) < 60 and isinstance(k, str)
               and _ID.fullmatch(k) else None)
        if lay:
            out[k] = lay
    return out or None


_VIEW_KINDS =("grid", "list", "gallery", "board", "dates", "table", "graph")
_VIEW_DATE = re.compile(r"due|day|made|f:[A-Za-z0-9_-]{1,40}:[A-Za-z0-9_-]{1,40}")
_VIEW_BOARD = re.compile(r"color|type|f:[A-Za-z0-9_-]{1,40}:[A-Za-z0-9_-]{1,40}")


def note_views(p: dict[str, Any]) -> list[dict[str, Any]]:
    """A notes page's saved views (``jnViewsNorm``): at most forty, each
    keeping only the fields a view may have."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for v in p["nviews"] if isinstance(p.get("nviews"), list) else []:
        if not (isinstance(v, dict) and isinstance(v.get("id"), str)
                and _ID.fullmatch(v["id"]) and v["id"] not in seen):
            continue
        seen.add(v["id"])
        if len(out) >= 40:
            continue
        o: dict[str, Any] = {"id": v["id"], "name": _label(v.get("name")) or "View",
                             "view": v["view"] if v.get("view") in _VIEW_KINDS
                             else "grid"}
        if v.get("sort") in ("edited", "made", "title", "due"):
            o["sort"] = v["sort"]
        if v.get("group") == "type":
            o["group"] = "type"
        if isinstance(v.get("board"), str) and _VIEW_BOARD.fullmatch(v["board"]):
            o["board"] = v["board"]
        if isinstance(v.get("rows"), str) and _ID.fullmatch(v["rows"]):
            o["rows"] = v["rows"]
        dt = v.get("dt")                    # date properties
        if isinstance(dt, dict):
            od: dict[str, Any] = {}
            if dt.get("mode") == "timeline":
                od["mode"] = "timeline"
            if isinstance(dt.get("by"), str) and _VIEW_DATE.fullmatch(dt["by"]):
                od["by"] = dt["by"]
            if isinstance(dt.get("to"), str) and (
                    dt["to"] == "-" or _ID.fullmatch(dt["to"])):
                od["to"] = dt["to"]
            if dt.get("zoom") in ("day", "month"):
                od["zoom"] = dt["zoom"]
            if od:
                o["dt"] = od
        f = v["f"] if isinstance(v.get("f"), dict) else {}
        of: dict[str, Any] = {}
        if f.get("view") in ("arch", "label", "type", "due", "days", "tpl"):
            of["view"] = f["view"]
        for k in ("label", "tag"):
            lab = _label(f[k]) if isinstance(f.get(k), str) else ""
            if lab:
                of[k] = lab
        if isinstance(f.get("ntype"), str) and _ID.fullmatch(f["ntype"]):
            of["ntype"] = f["ntype"]
        if f.get("type") in ("list", "pic", "link", "due", "day"):
            of["type"] = f["type"]
        if f.get("color") == "none" or f.get("color") in NOTE_COLORS:
            of["color"] = f["color"]
        if isinstance(f.get("q"), str) and f["q"].strip():
            of["q"] = f["q"][:200]
        if of:
            o["f"] = of
        t = v.get("tbl")
        if isinstance(t, dict):
            ot: dict[str, Any] = {}
            if isinstance(t.get("by"), str) and _ID.fullmatch(t["by"]):
                ot["by"] = t["by"]
            if t.get("dir") == -1 and not isinstance(t.get("dir"), bool):
                ot["dir"] = -1
            # the second order, within the rows the first ties
            by2 = t.get("by2")
            if ("by" in ot and isinstance(by2, str) and _ID.fullmatch(by2)
                    and by2 != ot["by"]):
                ot["by2"] = by2
                if t.get("dir2") == -1 and not isinstance(t.get("dir2"), bool):
                    ot["dir2"] = -1
            tf: dict[str, str] = {}
            for k, x in (t["f"].items() if isinstance(t.get("f"), dict) else ()):
                if (len(tf) < 30 and isinstance(k, str) and _ID.fullmatch(k)
                        and isinstance(x, str) and x.strip()):
                    tf[k] = x[:100]
            if tf:
                ot["f"] = tf
            ot.update(_tbl_lay(t) or {})    # its columns, widths, groups
            if ot:
                o["tbl"] = ot
        out.append(o)
    return out


_LINK = re.compile(r'<a\b[^>]*?\bdata-jn="([A-Za-z0-9_-]{1,40})"[^>]*>'
                   r'([\s\S]*?)</a>')


def _item_words(w: str) -> str:
    w = re.sub(r"<br\s*/?>", " ", w, flags=re.I)
    w = re.sub(r"<[^>]*>", "", w)
    w = re.sub(r"&nbsp;|\u00a0|[\r\n]", " ", w)
    w = re.sub(r"&(?!(amp|lt|gt|quot|#39);)", "&amp;", w)
    return w.replace("<", "&lt;").replace(">", "&gt;")


_HD = re.compile(r'\bdata-hd="([A-Za-z0-9:._/+-]{1,64})"')
_AS = re.compile(r'\bdata-as="([^"<>]{1,400})"')


def _link_attrs(tag: str) -> str:
    """What a link to a note carries beyond the note (``jnLinkAttrs``):
    the heading it goes to and the alias it was made with."""
    hd, as_ = _HD.search(tag), _AS.search(tag)
    return ((f' data-hd="{hd.group(1)}"' if hd else "")
            + (f' data-as="{as_.group(1)}"' if as_ else ""))


def _aliases(v: Any) -> list[str]:
    """A note's aliases (``jnAliasesOf``): strings, each once ignoring
    case, at most twenty."""
    out: list[str] = []
    seen: set[str] = set()
    for x in v if isinstance(v, list) else []:
        if not isinstance(x, str):
            continue
        w = re.sub(r"\s+", " ", x).strip()[:200]
        if w and w.lower() not in seen:
            seen.add(w.lower())
            out.append(w)
    return out[:20]


def _item_h(h: Any) -> str:
    """A checklist item's text with its links to notes (``jnItemH``):
    plain text and ``<a data-jn="ID">`` links (with their heading and
    alias), nothing else; "" when it holds no link."""
    if not isinstance(h, str) or "data-jn=" not in h:
        return ""
    out, at, k = "", 0, 0
    for m in _LINK.finditer(h):
        if k >= 200:
            break
        tag = m.group(0)[:m.group(0).index(">") + 1]
        out += (_item_words(h[at:m.start()]) + f'<a data-jn="{m.group(1)}"'
                + _link_attrs(tag) + ">" + _item_words(m.group(2)) + "</a>")
        at, k = m.end(), k + 1
    out += _item_words(h[at:])
    return out if k and len(out) <= 40000 else ""


_SPACES = re.compile(r"[\s\ufeff]+")


def _one_line(w: str) -> str:
    """Words as one line: each run of spaces one space, none at the ends
    (JavaScript's ``replace(/\\s+/g, ' ').trim()``)."""
    return _SPACES.sub(" ", w).strip(" ")


def _th_words(h: str) -> str:
    """The words of a title's rich words (``jnThWords``): its tags taken
    out and the characters written as entities put back."""
    w = re.sub(r"<[^>]*>", "", h)
    w = re.sub(r"&nbsp;|\u00a0", " ", w)
    for ent, ch in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'),
                    ("&#39;", "'"), ("&amp;", "&")):
        w = w.replace(ent, ch)
    return _one_line(w)


def _note(n: Any, at: int) -> dict[str, Any] | None:
    if not isinstance(n, dict):
        return None
    out: dict[str, Any] = {"id": _ident(n.get("id"), f"n{at}"),
                           "title": str(n.get("title") or "")[:2000]}
    # its title with a look of its own, kept while its words are the title's
    th = n.get("th")
    if (isinstance(th, str) and th and len(th) <= 20000
            and _th_words(th) == _one_line(out["title"])):
        out["th"] = th
    if isinstance(n.get("items"), list):
        items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for k, x in enumerate(n["items"][:2000]):
            if not isinstance(x, dict):
                continue
            iid = _ident(x.get("id"), f"i{k}")
            if iid in seen:
                iid = f"i{k}x"
            seen.add(iid)
            it: dict[str, Any] = {"id": iid, "t": str(x.get("t") or "")[:20000]}
            if x.get("c"):
                it["c"] = 1
            if x.get("l"):
                it["l"] = 1
            h = _item_h(x.get("h"))      # links to notes
            if h:
                it["h"] = h
            items.append(it)
        out["items"] = items
    else:
        out["text"] = str(n.get("text") or "")
        if isinstance(n.get("html"), str) and n["html"]:
            out["html"] = n["html"]
    pics = []
    for k, p in enumerate(n["pics"] if isinstance(n.get("pics"), list) else []):
        if not (isinstance(p, dict) and isinstance(p.get("src"), str)
                and _PIC.match(p["src"])):
            continue
        q: dict[str, Any] = {"id": _ident(p.get("id"), f"p{k}"), "src": p["src"]}
        if _num(p.get("w")) > 0 and _num(p.get("h")) > 0:
            q["w"], q["h"] = round(_num(p["w"])), round(_num(p["h"]))
        if isinstance(p.get("alt"), str) and p["alt"]:
            q["alt"] = p["alt"][:500]
        pics.append(q)
    if pics:
        out["pics"] = pics
    if n.get("color") in NOTE_COLORS:
        out["color"] = n["color"]
    labels: list[str] = []
    for v in n["labels"] if isinstance(n.get("labels"), list) else []:
        lab = _label(v)
        if lab and lab not in labels:
            labels.append(lab)
    if labels:
        out["labels"] = labels
    num = n.get("num")                       # number within its type
    if isinstance(num, (int, float)) and not isinstance(num, bool) \
            and _finite(num) and num >= 1:
        out["num"] = min(1000000, math.floor(num))
    for key in ("pin", "arch", "fold"):     # fold: its heading only, on a board
        if n.get(key):
            out[key] = 1
    # its size on a notes page: columns wide (1.5-6, in halves), and its
    # height in px; a whole number of columns stays an int, as in JSON
    span = n.get("span")
    if isinstance(span, (int, float)) and not isinstance(span, bool) \
            and _finite(span) and 1.5 <= span <= 6:
        halves = math.floor(span * 2)
        out["span"] = halves // 2 if halves % 2 == 0 else halves / 2
    ht = _num(n.get("ht"))
    if ht > 0:
        out["ht"] = max(60, min(1600, round(ht)))
    for key in ("bin", "told"):
        if _num(n.get(key)) > 0:
            out[key] = n[key]
    if isinstance(n.get("due"), str) and _DUE.fullmatch(n["due"]):
        out["due"] = n["due"]
    # a daily note's day (59g-notes-days.js)
    if isinstance(n.get("day"), str) and _DAY.fullmatch(n["day"]):
        out["day"] = n["day"]
    # the note's type and its property values (59h-notes-types.js)
    if isinstance(n.get("type"), str) and _ID.fullmatch(n["type"]):
        out["type"] = n["type"]
    props = _props(n.get("props"))
    if props:
        out["props"] = props
    fields = _prop_defs(n.get("fields"))      # a note's own fields
    if fields:
        out["fields"] = fields
    # a template's name, and whether it is the daily notes' template
    if isinstance(n.get("tpl"), str) and _label(n["tpl"]):
        out["tpl"] = _label(n["tpl"])
        if n.get("tday"):
            out["tday"] = 1
    aliases = _aliases(n.get("aliases"))     # aliases
    if aliases:
        out["aliases"] = aliases
    now = int(time.time() * 1000)
    out["made"] = n["made"] if _num(n.get("made")) > 0 else now
    out["at"] = n["at"] if _num(n.get("at")) > 0 else out["made"]
    return out


def _number(cards: list[dict[str, Any]]) -> None:
    """Numbers each typed note among the notes of its type (``jnNumber``)."""
    top: dict[str, int] = {}
    used: dict[str, set[int]] = {}
    for n in cards:
        if not n.get("type"):
            n.pop("num", None)
        elif n.get("num", 0) >= 1:
            top[n["type"]] = max(top.get(n["type"], 0), n["num"])
    for n in cards:
        if not n.get("type"):
            continue
        u = used.setdefault(n["type"], set())
        if not n.get("num", 0) >= 1 or n["num"] in u:
            top[n["type"]] = top.get(n["type"], 0) + 1
            n["num"] = top[n["type"]]
        u.add(n["num"])


def note_cards(p: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """The notes of a notes page and its labels, every one checked."""
    cards: list[dict[str, Any]] = []
    seen: set[str] = set()
    for k, raw in enumerate(p["cards"] if isinstance(p.get("cards"), list) else []):
        n = _note(raw, k)
        if n is None:
            continue
        while n["id"] in seen:
            n["id"] = f"{n['id'][:36]}x{k}"[:40]
        seen.add(n["id"])
        cards.append(n)
    _number(cards)
    labels: list[str] = []
    named = p["labels"] if isinstance(p.get("labels"), list) else []
    for v in [*named, *(x for n in cards for x in n.get("labels", []))]:
        lab = _label(v)
        if lab and lab not in labels:
            labels.append(lab)
    return cards, labels
