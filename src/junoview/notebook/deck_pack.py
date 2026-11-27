"""A saved file writes each long string once.

A ``.junoview.html`` would otherwise hold every picture once for each
slide using it and once more in the versions it carries, so a 3 MB
picture would make an 8 MB file after its second save. So the page writes
the file's data as form 2:

    {"junoview": 2, "decks": [...], "history": {...},
     "strings": ["data:image/png;base64,...", ...]}

The presentations are under ``decks`` there, and every string value under
``decks`` and ``history`` longer than :data:`LONG` is written once in
``strings`` and named where it was used. So is a ``data:`` URI over
:data:`LONG` that sits inside a longer string (a kept notebook card's
HTML), and each stretch over :data:`LONG` between two of those. A name is
NUL, the entry's number and ``;``; a NUL that was in the text itself is
written twice. Entries are literal: they are never read for names.

The key is ``decks``, not ``presentations``, so that a reader from before
this form finds no presentation in the file and refuses it. Such a reader
would otherwise open a form 2 file with names where the pictures were,
and its next save would write the names back, losing every picture. In a
page the data block has an id of its own for the same reason
(:data:`BLOCK_RE`, :func:`block_tag`): that reader matches the old tag to
the letter. :func:`unpack` puts ``decks`` back as ``presentations``.

This is the one place Python knows that form: :func:`unpack` is what
every reader applies to a parsed file (form 1 passes through untouched),
:func:`dumps` is what a writer writes, and both are the twins of deck.js
``deckUnpack`` and ``deckPackText`` (60-saving-and-export.js), with the
same cut points, table order and text, which
``tests/test_a_saved_file_writes_each_picture_once.py`` checks by running
both. It uses the standard library only and imports nothing from the rest
of the package: a script that only wants to move a figure loads this and
:mod:`~junoview.notebook.deck_api`, not a renderer.
"""

from __future__ import annotations

import json
import re
from typing import Any

__all__ = ["LONG", "UNPACKED_CAP", "BLOCK_RE", "TooLarge", "block_tag",
           "unpack", "pack", "dumps", "loads", "script_safe",
           "escape_surrogates", "is_packed"]


class TooLarge(ValueError):
    """A file whose long strings, each put back everywhere the file uses
    it, come to more than the reader's limit (:func:`unpack`)."""

#: A string longer than this (in UTF-16 units, as the page counts) is
#: written once. Under 1 KB there is nothing to win, and ordinary words
#: stay where they are, readable in the file. From 1 KB up, a logo or an
#: icon repeated on every slide is already worth its 14 bytes of naming.
LONG = 1024

#: The ``limit`` (:func:`unpack`) every reader in this package passes when
#: the file is one the app or the command line was handed, not one a
#: script opened for itself: the most the file's long strings may come to
#: once each is back everywhere the file uses it. A file writes a picture
#: once however many slides use it, so what a file unpacks to is its
#: entries times their names, and the size on disk bounds neither. It is
#: sixteen times the 64 MB the desktop app opens as one file, since a real
#: file is a few times its size on disk once every picture is back, and
#: no file written before form 2 could be more than the 512 MB one string
#: holds in the page that wrote it. A megabyte named a million times is
#: turned away. It lives here, not in ``server/``, because the loader and
#: the command line read files too.
UNPACKED_CAP = 16 * 64 * 1024 * 1024

_NUL = "\x00"
# the same expression as deck.js fszPacker: ASCII classes only, so the
# two engines cut a string in the same places
_DATA_RE = re.compile(
    r"data:[A-Za-z0-9.+/-]*(?:;[A-Za-z0-9.+=_-]+)*;base64,[A-Za-z0-9+/=]*")
_REF_RE = re.compile("\x00(?:\x00|([0-9]+);)")
_WHOLE_RE = re.compile("\x00([0-9]+);")
# a code point in the surrogate range is a lone surrogate (a pair is one
# code point here): the page writes it as an escape, and UTF-8 cannot
# hold it any other way
_SURROGATE_RE = re.compile("[\ud800-\udfff]")
_SCRIPT_RE = re.compile(r"<(?=!|[sS][cC][rR][iI][pP][tT])")
#: where form 2 keeps the presentations, and what else is read for names
_DECKS = "decks"
_HISTORY = "history"

#: A page's data block, under either id: ``junoview-data`` holds form 1,
#: ``junoview-data-2`` form 2. Three groups -- the opening tag, the JSON,
#: the closing tag -- so a writer can put the block back with the tag of
#: the form it writes (:func:`block_tag`).
BLOCK_RE = re.compile(
    r'(<script type="application/json" id="junoview-data(?:-2)?">)'
    r'(.*?)(</script>)', re.S)


def block_tag(packed: bool) -> str:
    """The opening tag of a page's data block for the form inside it. Form
    2 (``packed``) has an id of its own, which a Junoview from before that
    form does not find, so it refuses the file instead of opening it with
    names for pictures. The twin of deck.js ``deckBlockTag``."""
    return ('<script type="application/json" id="junoview-data'
            + ("-2" if packed else "") + '">')


def _u16_over(s: str, n: int) -> bool:
    """Is ``s`` longer than ``n`` UTF-16 units -- the length the page
    measures, where a character outside the BMP counts two."""
    k = len(s)
    if k > n:
        return True
    if k * 2 <= n:
        return False
    return k + sum(1 for c in s if ord(c) > 0xFFFF) > n


def is_packed(obj: Any) -> bool:
    """Is this a parsed file in form 2?"""
    if not isinstance(obj, dict):
        return False
    v = obj.get("junoview")
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and v == 2


def unpack(obj: Any, limit: int | None = None) -> Any:
    """A parsed file with every string back where it is used.

    Form 2 becomes form 1 in place (``junoview`` 1, no ``strings``, the
    presentations under ``presentations`` again, where ``decks`` was) and
    is handed back; anything else is handed back untouched. A name whose
    entry is missing or is not a string -- a damaged file -- becomes an
    empty string, never the name: a picture's ``src`` must not be left
    holding a NUL and a number. (A form 2 object that keeps its
    presentations under ``presentations`` is read too: the first files of
    this form were written so.)

    ``limit``: the most characters the names may bring back in all, each
    use of an entry counted at the entry's length. A table entry named a
    million times is a small file and an enormous object -- what comes
    back is entries times names, which no cap on the file's own size
    bounds -- so a reader of a file it has no reason to trust passes its
    own cap, and a file past it raises :class:`TooLarge` (a
    ``ValueError``) before anything is changed.
    """
    if not is_packed(obj):
        return obj
    tab = obj.get("strings")
    if not isinstance(tab, list):
        tab = []

    def entry(digits: str) -> str:
        # a number of more than twelve digits names nothing -- thirteen
        # zeros are not entry 0 (deckUnpack's rule, the same here)
        if len(digits) > 12:
            return ""
        i = int(digits)
        t = tab[i] if i < len(tab) else None
        return t if isinstance(t, str) else ""

    def rep(m: re.Match) -> str:
        return _NUL if m.group(1) is None else entry(m.group(1))

    def dec(s: str) -> str:
        whole = _WHOLE_RE.fullmatch(s)
        if whole is not None:
            return entry(whole.group(1))
        return _REF_RE.sub(rep, s)

    has = _DECKS in obj
    zones = (_DECKS if has else "presentations", _HISTORY)

    def each(do: Any) -> None:
        """``do(holder, key, value)`` for every string value that may
        hold a name."""
        # a stack, not recursion: a file is not trusted to be shallow
        stack = [obj[k] for k in zones
                 if isinstance(obj.get(k), (dict, list))]
        while stack:
            v = stack.pop()
            for k, x in (v.items() if isinstance(v, dict)
                         else enumerate(v)):
                if isinstance(x, str):
                    if _NUL in x:
                        do(v, k, x)
                elif isinstance(x, (dict, list)):
                    stack.append(x)

    if limit is not None:
        cap, total = int(limit), 0

        def count(_v: Any, _k: Any, x: str) -> None:
            nonlocal total
            for m in _REF_RE.finditer(x):
                if m.group(1) is not None:
                    total += len(entry(m.group(1)))
            if total > cap:
                raise TooLarge(
                    "that file is too large to open: its long strings, "
                    "each put back everywhere the file uses it, come to "
                    f"more than {cap:,} characters")

        each(count)

    def put(v: Any, k: Any, x: str) -> None:
        # (a value is replaced under a key that is already there, which a
        # dict allows while it is being read)
        v[k] = dec(x)

    each(put)
    if has:
        # the keys again in the order they had, `decks` named
        # `presentations` (a `presentations` beside `decks` is not this
        # form's, and goes): the object a form 1 file of the same
        # presentations gives, key for key
        items = list(obj.items())
        obj.clear()
        for k, v in items:
            if k not in ("strings", "presentations"):
                obj["presentations" if k == _DECKS else k] = v
    else:
        obj.pop("strings", None)
    obj["junoview"] = 1
    return obj


def pack(obj: Any) -> Any:
    """Form 1 as form 2: a NEW object, the caller's left as it is.

    Only a file's own shape is packed -- an object holding a
    ``presentations`` list, which form 2 keeps under ``decks``. A bare
    deck or a list of decks has nowhere to keep the table and is handed
    back, and so is an object with a ``decks`` of its own, which has
    nowhere to put the presentations.
    """
    if not isinstance(obj, dict) or _DECKS in obj or \
            not isinstance(obj.get("presentations"), list):
        return obj
    tab: list[str] = []
    at: dict[str, int] = {}

    def ref(s: str) -> str:
        i = at.get(s)
        if i is None:
            i = at[s] = len(tab)
            tab.append(s)
        return f"{_NUL}{i};"

    def lit(s: str) -> str:
        return s.replace(_NUL, _NUL + _NUL) if _NUL in s else s

    def part(s: str) -> str:
        return ref(s) if _u16_over(s, LONG) else lit(s)

    def enc(s: str) -> str:
        if not _u16_over(s, LONG):
            return lit(s)
        # a data: URI itself -- a picture's own src -- is one entry and
        # is not read through for another inside it; so is a string with
        # none inside (the page's rule, and its reason: fszPacker)
        if s.startswith("data:") or "data:" not in s:
            return ref(s)
        out: list[str] = []
        last = 0
        for m in _DATA_RE.finditer(s):
            a, b = m.span()
            if b - a <= LONG:
                continue
            out.append(part(s[last:a]))
            out.append(ref(s[a:b]))
            last = b
        out.append(part(s[last:]))
        return "".join(out)

    def walk(root: Any) -> Any:
        # a copy with every string written as it is in the file, made in
        # the order the page's JSON.stringify meets them (the table's
        # order is the order of first use) -- and with a stack of its
        # own, because a file is not trusted to be shallow
        if isinstance(root, str):
            return enc(root)
        if not isinstance(root, (dict, list)):
            return root
        top: Any = {} if isinstance(root, dict) else []
        stack: list[tuple[Any, Any]] = [
            (top, iter(root.items() if isinstance(root, dict)
                       else enumerate(root)))]
        while stack:
            dst, it = stack[-1]
            for k, x in it:
                if isinstance(x, str):
                    y: Any = enc(x)
                elif isinstance(x, (dict, list)):
                    y = {} if isinstance(x, dict) else []
                    stack.append((y, iter(x.items() if isinstance(x, dict)
                                          else enumerate(x))))
                else:
                    y = x
                if isinstance(dst, dict):
                    dst[k] = y
                else:
                    dst.append(y)
                if stack[-1][0] is not dst:
                    break
            else:
                stack.pop()
        return top

    out: dict[str, Any] = {}
    for k, v in obj.items():
        if k == "strings":
            continue
        if k == "presentations":
            out[_DECKS] = walk(v)
        else:
            out[k] = walk(v) if k == _HISTORY else v
    out["junoview"] = 2
    out["strings"] = tab
    return out


def escape_surrogates(text: str) -> str:
    """JSON text with every lone surrogate as its ``\\uXXXX`` escape.

    Half an emoji -- a slice of text can leave one -- is a code point
    UTF-8 cannot hold, so a file written with it raw is not written at
    all: the write raises, and has emptied the file first. The page
    writes one as its escape (``JSON.stringify``), every JSON reader
    takes it, and so does everything here that writes a deck's JSON.
    Only for JSON text made with ``ensure_ascii=False``: there a
    surrogate can only be inside a string, where the escape means it."""
    if _SURROGATE_RE.search(text) is None:
        return text
    return _SURROGATE_RE.sub(lambda m: f"\\u{ord(m.group()):04x}", text)


def dumps(obj: Any, *, once: bool = True, indent: bool = False) -> str:
    """The text of a file's data as the page writes it: each long string
    once unless ``once`` is false, compact unless ``indent``. The same
    bytes as deck.js ``deckObjText`` for the same object -- a lone
    surrogate as its escape, as the page writes one -- with two things
    the languages do differently, neither of which stops either reading
    the other: a number the two spell differently (``1e-07`` here,
    ``1e-7`` there), and the order of an object's keys, which is the
    order they were given in here, where the page reads a file's keys
    that are whole numbers first, in ascending order (a file the page
    wrote already has them so, and is rewritten to the same bytes)."""
    if once:
        obj = pack(obj)
    if indent:
        text = json.dumps(obj, ensure_ascii=False, indent=2)
    else:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return escape_surrogates(text)


def loads(text: str, limit: int | None = None) -> Any:
    """``json.loads`` and :func:`unpack`: a file's data, either form
    (``limit`` as :func:`unpack` takes it)."""
    return unpack(json.loads(text), limit)


def script_safe(text: str) -> str:
    """JSON text that cannot end or derail the ``<script>`` block it is
    written into. Only three things can: ``</`` (an end tag), ``<!--``
    (the escaped states, where ``<script`` then hides the real end tag)
    and ``<script``. Each is written with an escape every JSON reader
    takes -- ``<\\/`` for the first, ``\\u003c`` for the ``<`` of the
    others (every ``<!``, to be safe) -- so a ``<`` that is none of them
    costs one byte, not six. The twin of deck.js ``deckScriptSafe``."""
    return _SCRIPT_RE.sub(r"\\u003c", text.replace("</", "<\\/"))
