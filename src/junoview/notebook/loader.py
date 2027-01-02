"""Getting documents from where they live: disk, or a URL.

Not just notebooks. ``load_doc`` dispatches on the suffix through
:mod:`junoview.notebook.sources`, so a ``.tex``, a ``.md`` or a ``.csv``
opens exactly as a ``.ipynb`` does and everything downstream (cards,
decks, refresh, export) works on it unchanged.

GitHub ``blob`` links are rewritten to their raw form and cache-busted,
because the raw CDN otherwise serves minutes-stale content, long enough
for someone to think the tool is broken.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from ..render.page import render_html
from .deck_pack import UNPACKED_CAP
from .model import Document
from .parser import parse_notebook
from .presentations import as_presentations, deck_json
from .sources import SOURCE_SUFFIXES, doc_from_bytes, with_pictures


class DeckFileError(ValueError):
    """``path``, a deck file, could not be read."""

    def __init__(self, path: Path, why: Exception) -> None:
        said = why.strerror if isinstance(why, OSError) else None
        super().__init__(f"{path.name} could not be read: {said or why}")
        self.path = path


def load_doc(path: Path, title: str | None = None,
             deck_path: Path | None = None,
             data: bytes | None = None) -> Document:
    """Parse one notebook file into a Document, with its presentations.

    Deck priority: explicit deck_path > <notebook>.deck.json sidecar >
    embedded metadata (parse_notebook already loaded that).

    ``data``: the file's bytes when the caller has already read them --
    the app's shell cache keys a rendering on the very bytes it parsed,
    so a file changing between the two reads cannot be filed under the
    other version's key.
    """
    # by suffix, not by assuming JSON: a .tex or a .csv is as much a
    # source as a notebook is, and the producer table is the one place
    # that says which
    # base=path.parent: a .md or .tex refers to its figures by a path
    # relative to itself, and load_doc is the only caller that knows what
    # that is. Without it the reference would be emitted verbatim and
    # resolved against wherever the output landed, which is right only
    # when the two sit in the same directory.
    # Bytes, decoded (and newline-normalised) inside doc_from_bytes, so a
    # .xlsx and a .tex come through the same door and no caller has to
    # know which kind it is holding.
    doc = doc_from_bytes(path, path.read_bytes() if data is None else data,
                         title=title, base=path.parent)
    doc.source_name = path.stem
    if deck_path is not None:
        sidecars, lenient = [Path(deck_path)], False
    else:
        sidecars, lenient = deck_sidecars(path)
    pres: list = []
    for sc in sidecars:
        try:
            # with the limit every reader of a file it was handed passes:
            # a deck file beside a notebook is opened because the notebook
            # was, and what one unpacks to is not bounded by its size on
            # disk. One past it is a ValueError like any file that cannot
            # be read. -sig: a byte-order mark is not part of the file
            pres += as_presentations(deck_json(
                sc.read_text(encoding="utf-8-sig"), UNPACKED_CAP))
        except (OSError, ValueError) as e:
            # a broken deck file that is not the notebook's own is skipped.
            # Its own, or one asked for by name, is an error that names it
            if not lenient:
                raise DeckFileError(sc, e) from e
    if pres:
        doc.presentations = pres
    return doc


def deck_sidecars(path: Path) -> tuple[list[Path], bool]:
    """The deck files a notebook loads by itself, and whether a broken
    one may be skipped.

    Public because the app's shell cache (server/shells.py) keys a
    rendered notebook on exactly these files.

    A deck saved from the browser is ``<stem>.junoview.html`` (an HTML
    page carrying the JSON). Bare ``<stem>.junoview`` and the older
    ``<stem>.deck.json`` also work, and the first of the three found
    wins. A broken one is an error.

    With no stem-named sidecar, every ``*.junoview.html`` and
    ``*.junoview`` beside the source loads, except one named after
    another source in the same folder. This applies to any kind of
    source (.ipynb, .md, .csv).

    Only files count: a ``.junoview`` folder is a project, not a deck.
    """
    for suffix in (".junoview.html", ".junoview", ".deck.json"):
        sidecar = path.with_suffix(suffix)
        if sidecar.is_file():
            return [sidecar], False
    folder = path.parent
    try:
        # normcase: where Report.junoview is report.md's sidecar (the
        # loop above finds it, on Windows), it is no other source's
        others = {os.path.normcase(p.stem) for p in folder.iterdir()
                  if p.suffix.lower() in SOURCE_SUFFIXES and p.is_file()}
        found = sorted(f for f in (set(folder.glob("*.junoview.html"))
                                   | set(folder.glob("*.junoview")))
                       if f.is_file())
    except OSError:
        return [], True
    others.discard(os.path.normcase(path.stem))
    out = []
    for f in found:
        base = f.name[:-len(".junoview.html")] \
            if f.name.endswith(".junoview.html") else f.stem
        if os.path.normcase(base) in others:
            continue
        out.append(f)
    return out, True


def render_notebook_file(path: Path, title: str | None = None,
                         deck_path: Path | None = None) -> str:
    return render_html(load_doc(path, title=title, deck_path=deck_path))


def not_a_source(path: Path) -> str:
    """What ``path`` is when it is nothing to read a document from, in a
    sentence, or "" when it may be one."""
    if path.is_dir():
        return (f"{path} is a folder. To open it in the app: "
                f"junoview --app {path}")
    if path.name.lower().endswith((".junoview.html", ".junoview",
                                   ".deck.json")):
        return (f"{path} is a saved presentation, not a notebook. Open it "
                "in a browser, or with File > Open in the app")
    return ""


_GH_BLOB_RE = re.compile(
    r"^https?://github\.com/([^/]+)/([^/]+)/(?:blob|raw)/(.+)$")


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def normalize_nb_url(url: str) -> str:
    url = url.strip()
    m = _GH_BLOB_RE.match(url)
    if m:
        return ("https://raw.githubusercontent.com/"
                f"{m.group(1)}/{m.group(2)}/{m.group(3)}")
    return url


def _cache_bust(url: str) -> str:
    """GitHub's raw CDN caches files for minutes, so a fresh query
    parameter makes a new cache key and a refresh sees the latest commit.

    The parameter goes in the query, before any ``#section``: what
    follows the # is never sent."""
    host = urllib.parse.urlsplit(url).netloc.lower()
    if host.endswith("githubusercontent.com"):
        sent, mark, section = url.partition("#")
        sep = "&" if "?" in sent else "?"
        return f"{sent}{sep}jvr={int(time.time())}{mark}{section}"
    return url


def fetch_url_bytes(url: str) -> tuple[str, bytes]:
    """Download a notebook's bytes from a URL; returns (filename, bytes).

    The bytes, not the parsed notebook, so the app can key its rendered
    copy on what actually arrived (server/shells.py) and skip the parse
    when a re-download brings the same file back.
    """
    url = normalize_nb_url(url)
    req = urllib.request.Request(
        _cache_bust(url), headers={"User-Agent": "semantic-render",
                                   "Cache-Control": "no-cache",
                                   "Pragma": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    name = urllib.parse.unquote(
        urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]) \
        or "notebook.ipynb"
    return name, data


def url_notebook(url: str, data: bytes) -> dict:
    """Downloaded bytes as notebook JSON, or ValueError if they are not.
    The pictures its Markdown names by a path have their own addresses."""
    nb = json.loads(data.decode("utf-8-sig"))   # tolerates a byte-order mark
    # an old Jupyter's notebook (format 3) keeps its cells in worksheets
    if not isinstance(nb, dict) or ("cells" not in nb
                                    and "worksheets" not in nb):
        raise ValueError(f"{normalize_nb_url(url)} does not look like a "
                         "notebook")
    return with_pictures(nb, normalize_nb_url(url))


def url_stem(name: str) -> str:
    """The tab stem a downloaded notebook's file name gives it."""
    return re.sub(r"\.ipynb$", "", name, flags=re.I) or "notebook"


def _fetch_notebook_url(url: str) -> tuple[str, dict]:
    """Download a notebook from a URL; returns (filename, nb dict)."""
    name, data = fetch_url_bytes(url)
    return name, url_notebook(url, data)


def doc_from_url(url: str) -> Document:
    name, nb = _fetch_notebook_url(url)
    doc = parse_notebook(nb)
    doc.source_name = url_stem(name)
    return doc


def stem_for(path: Path, taken: set[str]) -> str:
    base = path.stem or "notebook"
    stem, n = base, 1
    while stem in taken:
        n += 1
        stem = f"{base}-{n}"
    return stem
