"""Sources other than Jupyter.

Everything downstream of the parser (the card renderer, the deck builder,
the refresh contract, the export path) speaks :class:`Document` and knows
nothing about notebooks. A new source is therefore a producer: text in,
``Document`` out, and every feature works on it.

This module is a registry of producers, and three of them:

* **Markdown** (``.md``, ``.markdown``, ``.qmd``): headings become
  sections, prose becomes notes, fenced code becomes code cards, images
  become figures. Quarto's ``.qmd`` is markdown with fenced code.
* **LaTeX** (``.tex``): ``\\section`` and ``\\subsection`` become
  sections, ``figure`` and ``table`` environments become cards with their
  captions, and everything else is prose.
* **Delimited text** (``.csv``, ``.tsv``): one card per file, the table,
  with its shape stated. A spreadsheet's export is a csv, and csv needs no
  dependency, which matters because this package has none and runs under
  Pyodide in the browser.

There is no live Overleaf API: the ``.tex`` file is what a person can give
this tool.

A producer never raises on ugly input. These files are written by hand and
pasted from anywhere; a source that refuses to open is worse than one that
opens with the odd paragraph in the wrong place.
"""

from __future__ import annotations

import base64
import csv
import html
import io
import json
import posixpath
import re
import unicodedata
import urllib.parse
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any
from xml.etree import ElementTree as ET

# the one crossing into render/ here: what a text's Markdown is (where a
# list or a box ends, a table's cells, a link's address) is asked of the
# notes' own, so a .md file and the same words in a notebook read alike
from ..render.markdown import (
    block_end,
    div_rows,
    footnote_names,
    md_inline,
    md_to_html,
    md_words,
    resolve_link_refs,
    shared_footnotes,
    shows_nothing,
    table_aligns,
    table_cells,
)
from .classify import _slug, _title_from_code
from .directives import (
    _UNDERLINED_RE,
    HEADING_RE,
    cell_words,
    split_directives,
)
from .languages import language_id
from .model import CodeStep, Document, Item, Section
from .outputs import RenderedOutput, as_dict, as_dicts, as_text
from .parser import parse_notebook, upgrade_notebook

__all__ = ["BINARY_SUFFIXES", "SOURCES", "SOURCE_SUFFIXES",
           "doc_from_bytes", "doc_from_text", "source_label"]


# ---------------------------------------------------------------------------
# small shared helpers
# ---------------------------------------------------------------------------

def _doc(title: str) -> tuple[Document, dict]:
    """A document plus the mutable state every producer threads through."""
    return Document(title=title), {"used": set(), "sec": None, "sub": ""}


def _section(doc: Document, st: dict, title: str, level: int = 2) -> Section:
    sec = Section(title, _slug("sec " + (title or "section"), st["used"]),
                  level=level, from_heading=True)
    doc.sections.append(sec)
    st["sec"] = sec
    st["sub"] = ""
    return sec


def _ensure(doc: Document, st: dict) -> Section:
    """The bucket for content that arrives before any heading.

    Named "Overview" and slugged in the ``sec`` namespace, both for the
    same reason the notebook parser does it: a heading must never be able
    to steal a card's id, because deck frames point at card ids.
    """
    if st["sec"] is None:
        sec = Section("Overview", _slug("sec overview", st["used"]))
        doc.sections.append(sec)
        st["sec"] = sec
    return st["sec"]


def _add(doc: Document, st: dict, item: Item) -> Item:
    sec = _ensure(doc, st)
    item.subsection = item.subsection or st["sub"]
    sec.items.append(item)
    return item


def _note(doc: Document, st: dict, text: str,
          title: str = "Note", nid: str = "") -> Item | None:
    text = cell_words(text)
    if not text:
        return None
    nid = nid or _slug("note", st["used"])
    return _add(doc, st, Item(kind="note", title=title, caption=text,
                       is_note=True, wrapped=True, item_id=nid, anchor=nid))


def _html_out(payload: str, ot: str = "print") -> RenderedOutput:
    return RenderedOutput(kind="html", payload=payload, ot=ot)


#: What a browser will draw from a data: URI, and what it will not. The
#: second list matters as much as the first: \includegraphics{x.pdf} is the
#: ordinary case in a LaTeX project, and putting it in an <img> renders a
#: broken-image icon.
#: Public because the app server reads it too: /api/readimage is gated on
#: exactly this table, and a second list of image suffixes in routes.py
#: would drift from it.
IMG_MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".avif": "image/avif",
    ".bmp": "image/bmp", ".svg": "image/svg+xml",
}
NOT_AN_IMAGE = {".pdf": "PDF", ".eps": "EPS", ".ps": "PostScript"}

#: Above this, keep the path rather than inline the bytes. A figure this
#: large is a scan or a mistake, and either way doubling it into base64
#: hurts more than a missing picture does.
EMBED_CAP = 20 * 1024 * 1024

#: Suffix order for \includegraphics{fig/trend}, which LaTeX writes
#: without one. pdflatex prefers PDF; the browser cannot draw it, so the
#: raster forms are tried first and the PDF only to NAME the file.
_GRAPHIC_TRY = (".png", ".jpg", ".jpeg", ".pdf", ".svg", ".gif", ".webp")


def _find_asset(src: str, base: Path | str | None) -> Path | None:
    """The file a source's image reference points at, or None.

    ``base`` is the directory the source file was read from, its address
    when it came from one, and None whenever there is neither: a file
    dropped on the page. Only a directory has files to find; without one
    the reference stays as written, or is worked out from the address
    (:func:`_from_address`).

    A path that names another computer (``\\\\host\\share``) is not followed:
    only opening the file would then send this one's sign-in there.
    """
    if (not src or not isinstance(base, Path) or "://" in src
            or src.startswith("data:")
            or src.replace("\\", "/").startswith("//")):
        return None
    try:
        p = (base / src).resolve() if not Path(src).is_absolute() \
            else Path(src).resolve()
    except (OSError, ValueError):
        return None
    if p.is_file():
        return p
    if not p.suffix:                      # \includegraphics{fig/trend}
        for ext in _GRAPHIC_TRY:
            cand = p.with_suffix(ext)
            if cand.is_file():
                return cand
    return None


def _from_address(src: str, base: Path | str | None) -> str:
    """A picture's own address, when the file that names it by a path has
    one (``base``); else ``src`` as written."""
    if not isinstance(base, str) or _HAS_SCHEME_RE.match(src):
        return src
    return urllib.parse.urljoin(base, src)


#: `https:`, `data:`, `attachment:`, `//host`, and a place in the page
_HAS_SCHEME_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//|#|$")
_IMG_SRC_RE = re.compile(r'<img\b[^>]*? src="([^"]+)"')


def pictures_beside(source: str, base: Path | str | None) -> dict:
    """The pictures some Markdown names by a path from where it lies
    (``![](figures/map.png)``, ``<img src=...>``), by that path: each as a
    cell keeps a picture pasted into it (``{mime: base64}``), so the page
    has it wherever it is saved, or as its address when the Markdown came
    from one. ``Item.attachments`` and a cell's own take them."""
    if not base or ("![" not in source and "<img" not in source.lower()):
        return {}
    found: dict[str, Any] = {}
    for src in set(_IMG_SRC_RE.findall(md_to_html(source))):
        name = html.unescape(src)
        if _HAS_SCHEME_RE.match(name):
            continue
        if isinstance(base, str):
            found[name] = _from_address(name, base)
            continue
        path = re.split(r"[?#]", name)[0]
        p = (_find_asset(urllib.parse.unquote(path), base)
             or _find_asset(path, base))
        mime = IMG_MIME.get(p.suffix.lower()) if p else None
        try:
            if p and mime and p.stat().st_size <= EMBED_CAP:
                found[name] = {
                    mime: base64.b64encode(p.read_bytes()).decode("ascii")}
        except OSError:
            continue
    return found


def with_pictures(nb: dict, base: Path | str | None) -> dict:
    """``nb`` with the pictures that lie beside it among its cells' own
    (:func:`pictures_beside`). For drawing, never for writing back."""
    nb = upgrade_notebook(nb)
    if not base:
        return nb
    cells = []
    for cell in as_dicts(nb.get("cells")):
        if cell.get("cell_type") == "markdown":
            found = pictures_beside(as_text(cell.get("source")), base)
            if found:
                cell = {**cell, "attachments": {
                    **found, **as_dict(cell.get("attachments"))}}
        cells.append(cell)
    return {**nb, "cells": cells}


def _img_body(src: str, alt: str, base: Path | str | None) -> str:
    """The markup for one referenced image.

    Three outcomes, and the point of the task is that they are three
    rather than one. A raster or SVG that resolves on disk is embedded,
    so the page shows the figure wherever it is later saved -- which is
    what every other figure in this tool already does, notebook outputs
    included. Something a browser cannot draw says so and names the file
    instead of drawing a broken-image icon. Anything that does not
    resolve keeps the path exactly as written, because a relative path is
    right when the page sits beside its figures and a guess is wrong in a
    way that is harder to see. One in a file with an address has its own.
    """
    esc_alt = html.escape(alt, quote=True)
    if not src.strip():
        # \begin{figure} with no \includegraphics. An <img src=""> here
        # asks the browser to re-fetch the PAGE and draw it as an image.
        return ('<div class="src-nofig">This figure names no image '
                "file.</div>")
    found = _find_asset(src, base)
    name = html.escape(Path(src).name)
    if found is not None:
        kind = NOT_AN_IMAGE.get(found.suffix.lower())
        if kind:
            return (f'<div class="src-nofig">{name} is a {kind} figure, '
                    "which a browser cannot draw. It is still beside the "
                    "document.</div>")
        mime = IMG_MIME.get(found.suffix.lower())
        try:
            size = found.stat().st_size
        except OSError:
            size = EMBED_CAP + 1
        if mime and size <= EMBED_CAP:
            try:
                raw = found.read_bytes()
            except OSError:
                raw = b""
            if raw:
                b64 = base64.b64encode(raw).decode("ascii")
                return (f'<img src="data:{mime};base64,{b64}" '
                        f'alt="{esc_alt}" loading="lazy">')
    elif NOT_AN_IMAGE.get(Path(src).suffix.lower()):
        kind = NOT_AN_IMAGE[Path(src).suffix.lower()]
        return (f'<div class="src-nofig">{name} is a {kind} figure, '
                "which a browser cannot draw.</div>")
    src = _from_address(src, base)
    return (f'<img src="{html.escape(src, quote=True)}" '
            f'alt="{esc_alt}" loading="lazy">')


def _img_item(doc: Document, st: dict, src: str, alt: str,
              caption: str = "", base: Path | str | None = None) -> Item:
    """A figure card for an image the source file referred to.

    The payload is wrapped in ``.figframe``, which is how the deck editor
    recognises a figure: ``cellFacets`` looks for
    ``.figframe/.figpager/.plotframe`` inside a card's body, and
    ``applyPartFilter`` keeps or strips the body accordingly. A bare
    ``<img>`` would give a slide frame bound to the figure a title and an
    empty body.
    """
    iid = _slug(alt or "figure", st["used"])
    body = _img_body(src, alt, base)
    drawable = "<img " in body
    if drawable:
        # data-pt names which kind of figure, the way the notebook path
        # does; the Object pane and the exporters read it.
        body = f'<div class="figframe" data-pt="image">{body}</div>'
    return _add(doc, st, Item(
        kind="figure", title=alt or Path(src).stem or "Figure",
        outputs=[RenderedOutput(kind="image", payload=body,
                                has_image=drawable,
                                ot="plot", pt="image")],
        caption=caption, item_id=iid, anchor=iid))


# ---------------------------------------------------------------------------
# markdown
# ---------------------------------------------------------------------------

#: A line that opens a fence: the run, then anything it says after it (a
#: language, `{python}` (how every Quarto chunk starts), a title). A fence
#: that is not seen to open would make its own closing line open one,
#: swapping code and prose from there on. With a ` in what it says it is
#: ```inline code```, not a fence.
_MD_FENCE = re.compile(r"^\s*(`{3,}(?=[^`]*$)|~{3,})(.*)$")
#: The language in what an opening fence says: its first word that is one,
#: not `#an-id` nor `key=value`. These characters and no others, since
#: the name goes into a card's class.
_MD_LANG = re.compile(r"\.?([A-Za-z0-9_+-]+)(?![\w+#=-])")
_MD_IMG_ONLY = re.compile(r"^\s*!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"
                          r"(\{[^{}]*\})?\s*$")
#: A line of its own after a table, which is its caption: `: Scores`
_MD_TABLE_NAME = re.compile(r"^(?:Table)?:\s+(\S.*)$")
#: A chunk of a notebook that Jupyter Book keeps as Markdown says what it is
#: and then its language; its options stand over its code
_MD_CELL = re.compile(r"\s*\{(?:code-cell|code-block|code|sourcecode)\}"
                      r"\s*([\w+#-]*)")
_MD_CELL_OPTIONS = re.compile(r"(?:[ \t]*:[\w-]+:.*\n)+\n*")
_MD_LIST = re.compile(r"\s*(?:[-*+]|\d+[.)])\s")
#: `key: value` inside a leading --- fence. Quarto and static-site
#: generators start a file this way. Read as a flat key/value list on
#: purpose: this is not a YAML parser and should not grow into one.
_MD_FRONT_KEY = re.compile(r"^([A-Za-z][\w-]*)\s*:\s*(.*)$")
#: The row of dashes under a pipe table's heading. Its presence is what
#: makes a row of `|` a TABLE rather than a sentence with pipes in it.
_MD_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*"
                            r"(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def _md_front_matter(lines: list[str]) -> tuple[list[str], str]:
    """Strip a leading `---` block and return it with any title found.

    parse_latex reads \\title{}; this gives markdown the equivalent, so a
    file whose title is in its front matter is not named by its filename.
    """
    if not lines or lines[0].strip() != "---":
        return lines, ""
    for end in range(1, len(lines)):
        if lines[end].strip() in ("---", "..."):
            title = ""
            for raw in lines[1:end]:
                m = _MD_FRONT_KEY.match(raw)
                if m and m.group(1).lower() == "title":
                    title = m.group(2).strip().strip("\"'")
                    break
            return lines[end + 1:], title
    return lines, ""            # an unclosed fence is not front matter


def _md_fence_lang(info: str) -> str:
    """The language an opening fence names, in lower case, or ""."""
    for word in re.split(r"[\s,{}]+", info):
        m = _MD_LANG.match(word)
        if m:
            return m.group(1).lower()
    return ""


def _md_fence_closes(line: str, fence: str) -> bool:
    """Whether ``line`` closes ``fence``: a run of the same character, at
    least as long, and nothing else on the line (a line of code that starts
    with one is code)."""
    run = line.strip()
    return len(run) >= len(fence) and not run.strip(fence[0])


def _md_table_rows(lines: list[str], i: int) -> tuple[list[list[str]], int]:
    """The pipe table starting at ``i``, and where it ends."""
    rows = [table_cells(lines[i])]
    j = i + 2                            # the heading and its rule
    while j < len(lines) and "|" in lines[j] and lines[j].strip():
        rows.append(table_cells(lines[j]))
        j += 1
    return rows, j


def parse_markdown(text: str, title: str | None = None,
                   base: Path | str | None = None) -> Document:
    """Markdown (and Quarto) into cards.

    A heading opens a section (``#``/``##``) or a subsection (``###`` and
    below -- deeper than that is a subsection too, because the card model
    has two tiers and inventing a third for a document that uses six
    would put the extra ones nowhere).

    A fenced block is a code card, its language its code kind. A
    paragraph that is nothing but an image is a figure card, and the
    paragraph after it becomes its caption -- which is how people
    actually write figures in markdown. A list is one card with the code
    and the pictures that stand in it, and so is a box set apart.
    """
    lines = str(text).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines, front_title = _md_front_matter(lines)
    doc, st = _doc(title or front_title or "Untitled document")
    # the addresses and the footnotes that stand at the end of a file are
    # for the cards that name them
    words_only = resolve_link_refs("\n".join(lines), keep=True)
    st["feet"] = footnote_names(words_only)
    _md_cards(doc, st, words_only.split("\n"), base)
    if not (title or front_title):       # the first heading, as a notebook's
        doc.title = next((sec.title for sec in doc.sections
                          if sec.level == 1 and sec.title), doc.title)
    notes = [it for sec in doc.sections for it in sec.items if it.is_note]
    for it, words in zip(notes, shared_footnotes([it.caption for it in notes]),
                         strict=True):
        it.caption = words
    for sec in doc.sections:
        sec.items = [it for it in sec.items
                     if not (it.is_note and shows_nothing(it.caption))]
    if not doc.sections:
        _ensure(doc, st)
    return doc


def _md_code_title(code: str, lang: str) -> tuple[str, bool]:
    """What the card of some code is called, and whether that is only its
    first line. `#include` is no comment: one has a space after its #."""
    first = code.strip().split("\n")[0].strip()
    if re.match(r"#+[^\s#!%=']", first):
        return ((first[:60] + "...") if len(first) > 60 else first), True
    return _title_from_code(code, None, lang)


def _md_cards(doc: Document, st: dict, lines: list[str],
              base: Path | str | None, whole: bool = True) -> None:
    """The cards of some Markdown. ``whole`` keeps a list and a box whole;
    without it each paragraph and each code block of one is a card."""
    para: list[str] = []
    last_fig: Item | None = None
    gone = div_rows(lines) if whole else set()
    i = 0

    def flush(block: bool = False) -> None:
        nonlocal para, last_fig
        own, para = para, []
        if not own:
            return
        body = "\n".join(own).strip("\n")
        nid = ""
        if block:
            # its parts take the ids they have as cards of their own, so
            # the cards after it keep theirs: a slide knows a card by its id
            part, sec = Document(title=""), Section("", "")
            _md_cards(part, {**st, "sec": sec}, own, None, whole=False)
            parts = [it for s in (sec, *part.sections) for it in s.items]
            nid = next((it.item_id for it in parts if it.is_note),
                       parts[0].item_id if parts else "")
        if whole and shows_nothing(body):
            if not block:
                _slug("note", st["used"])
            return
        # a paragraph straight after a lone image is that image's caption
        if last_fig is not None and not last_fig.caption and not block:
            last_fig.caption = md_words(body)
            last_fig = None
            return
        last_fig = None
        _note(doc, st, body, nid=nid)

    while i < len(lines):
        line = lines[i]
        if i in gone:                    # where a column begins or ends
            if not para:
                last_fig = None          # its words are no caption
            para.append("")
            i += 1
            continue
        end = block_end(lines, i, bool(para)) if whole else 0
        if end:
            if not _MD_LIST.match(line):     # a list goes with its words
                flush()
            para += lines[i:end]
            i = end
            flush(block=True)
            continue

        m = _MD_FENCE.match(line)
        if m:
            flush()
            fence, lang = m.group(1), _md_fence_lang(m.group(2))
            # (a fence that is set in sets in its code)
            set_in = re.compile(rf" {{0,{line.index(fence)}}}")
            body: list[str] = []
            i += 1
            while i < len(lines) and not _md_fence_closes(lines[i], fence):
                body.append(set_in.sub("", lines[i], count=1))
                i += 1
            i += 1                       # step over the closing fence
            src = "\n".join(body).rstrip()
            if src:
                cid = _slug(lang or "code", st["used"])
                cell = _MD_CELL.match(m.group(2))
                if cell:
                    lang = cell.group(1).lower()
                    src = _MD_CELL_OPTIONS.sub("", src, count=1) or src
                own, code = split_directives(src)
                name, echo = own.get("title", ""), False
                # (with no name to go by it is as it may be: output, shell)
                said = language_id(lang) if lang else "text"
                if not name:
                    name, echo = _md_code_title(code or src, said)
                _add(doc, st, Item(
                    kind="code", title=name, title_echo=echo,
                    caption=own.get("caption", ""),
                    labelled=bool(not echo or own.get("caption")),
                    code_visible=own.get("code", "").lower() != "hidden",
                    code_kind=lang or "code", code_kinds=[lang or "code"],
                    steps=[CodeStep(label=lang or "code", code=code or src,
                                    is_primary=True, lang=said)],
                    item_id=cid, anchor=cid))
            last_fig = None
            continue

        m = HEADING_RE.match(line)
        under = None
        if not m and not para and i + 1 < len(lines):
            under = _UNDERLINED_RE.match(f"{line}\n{lines[i + 1]}\n")
        if m or under:
            flush()
            if under:                    # a title with a line under it
                i += 1
                _slug("note", st["used"])
                depth, name = (1 if under.group(2)[0] == "=" else 2,
                               md_words(under.group(1)))
            elif m:
                depth, name = len(m.group(1)), md_words(m.group(2))
            if depth <= 2:
                _section(doc, st, name, level=max(1, depth))
            else:
                _ensure(doc, st)
                st["sub"] = name
            last_fig = None
            i += 1
            continue

        m = _MD_IMG_ONLY.match(line)
        if m and (whole or not m.group(3)):
            flush()
            if m.group(3):               # `{width=60%}` after it
                _slug("note", st["used"])
            last_fig = _img_item(doc, st, m.group(2), m.group(1),
                                 base=base)
            i += 1
            continue

        # a pipe table becomes the same dataset card a .csv becomes, so the
        # two kinds of table are one kind
        if ("|" in line and line.strip()
                and i + 1 < len(lines)
                and _MD_TABLE_RULE.match(lines[i + 1])
                and "|" in lines[i + 1]):
            flush()
            aligns = table_aligns(lines[i + 1])
            rows, i = _md_table_rows(lines, i)
            tid = _slug("table", st["used"])
            name = "Table"
            k = next((k for k in range(i, min(i + 3, len(lines)))
                      if lines[k].strip()), i)
            said = _MD_TABLE_NAME.match(lines[k]) if k < len(lines) else None
            if said and whole and not "".join(lines[k + 1:k + 2]).strip():
                name, i = md_words(said.group(1)), k + 1
                _slug("note", st["used"])
            _add(doc, st, Item(
                kind="dataset", title=name,
                outputs=[_html_out(_table_html(
                    rows, words=lambda c: md_inline(c, st.get("feet")),
                    aligns=aligns), ot="table")],
                caption=_shape(len(rows) - 1,
                               max((len(r) for r in rows), default=0)),
                labelled=True, item_id=tid, anchor=tid))
            last_fig = None
            continue

        if not line.strip():
            flush()
        else:
            para.append(line)
        i += 1

    flush()


# ---------------------------------------------------------------------------
# LaTeX -- the Overleaf half
# ---------------------------------------------------------------------------

_TEX_SEC = re.compile(r"\\(section|subsection|subsubsection|chapter)\*?"
                      r"\s*(?:\[[^\]]*\])?\s*\{")
_TEX_TITLE = re.compile(r"\\title\s*(?:\[[^\]]*\])?\s*\{")
_TEX_ENV = re.compile(r"\\begin\{(figure|table|lstlisting|verbatim|"
                      r"minted|equation|align|gather|multline|eqnarray|"
                      r"tabular|tabularx|longtable)\*?\}")
#: A display environment MathJax will not find inside $$, and its twin that
#: it will: without it every & and \\ would print as itself.
_TEX_DISPLAY = {"align": ("aligned", ""), "gather": ("gathered", ""),
                "multline": ("gathered", ""), "eqnarray": ("array", "{rcl}")}
_TEX_GRAPHIC = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\s*\{([^}]*)\}")
_TEX_CAPTION_OPEN = re.compile(r"\\caption\s*(?:\[[^\]]*\])?\s*\{")


def _braced(text: str, at: int) -> str:
    """The text between one ``{`` and its matching ``}``.

    A regex cannot do this, and a greedy one is actively wrong: a caption
    is followed by a ``\\label{...}``, so ``\\{(.*)\\}`` swallows the label
    too and every figure ends up captioned "...  \\label{fig:trend".
    """
    depth, i = 1, at
    while i < len(text) and depth:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if not depth:
                return text[at:i]
        i += 1
    return text[at:]
_TEX_LABEL = re.compile(r"\\label\s*\{([^}]*)\}")
_TEX_COMMENT = re.compile(r"(?<!\\)%.*$", re.M)


#: Private-use sentinels around an unresolved \\ref key. They cannot occur
#: in real text, and whatever is left at the end is rewritten back to the
#: bracketed key, so a reference to a label that does not exist reads as
#: plain bracketed text.
_REF_OPEN, _REF_CLOSE = "\ue000", "\ue001"
_REF_RE = re.compile(_REF_OPEN + r"([^\ue001]*)" + _REF_CLOSE)
#: ...and one that the kind of thing it names stands before: `Equation 2`
_REF_EQUATION_RE = re.compile(
    r"\b(?:[Ee]quations?|[Ee]qn?s?\.)[\s\u00a0]+(?=" + _REF_RE.pattern + ")")
_EQUATION = "the equation"


def _resolve_refs(doc: Document, labels: dict[str, tuple[str, str]]) -> None:
    """Turn every \\ref marker into a link to the card it names.

    Note captions render through md_to_html, so a markdown link is all this
    has to emit. An unknown label falls back to the bracketed key.
    """
    def one(m: re.Match) -> str:
        key = m.group(1)
        found = labels.get(key)
        if not found:
            return "[" + key + "]"
        anchor, name = found
        return ("[" + (name or key) + "](#" + anchor + ")" if anchor
                else name)

    def once(m: re.Match) -> str:        # not "Equation the equation"
        return ("" if labels.get(m.group(1), ("", ""))[1] == _EQUATION
                else m.group(0))

    for sec in doc.sections:
        for item in sec.items:
            if item.caption:
                item.caption = _REF_EQUATION_RE.sub(once, item.caption)
                # a figure's caption is plain words: the name with no link
                item.caption = _REF_RE.sub(
                    one if item.is_note else
                    lambda m: (labels.get(m.group(1), ("", ""))[1]
                               or f"[{m.group(1)}]"), item.caption)
            if item.title:
                item.title = _REF_RE.sub(r"[\1]", item.title)


#: What the preamble and the layout say to LaTeX, with nothing to read.
#: \\include and \\input are not here: they name content this cannot read,
#: and dropping them silently would lose it without saying so.
_TEX_QUIET = re.compile(
    r"\\(?:documentclass|usepackage|title|author|date|maketitle|"
    r"bibliographystyle|bibliography|pagestyle|thispagestyle|label|index|"
    r"tableofcontents|newpage|clearpage|noindent|centering|vspace|hspace|"
    r"newcommand|renewcommand|setlength|hypersetup|geometry)\b\*?")
_TEX_ARG = re.compile(r"\s*(?:\[[^\]]*\]\s*)*\{")
_TEX_FONT = {"textbf": "**", "textit": "*", "emph": "*", "textsl": "*",
             "texttt": "`"}
_TEX_FONT_RE = re.compile(
    r"\\(textbf|textit|emph|textsl|texttt|textsc|textrm|textsf|text|"
    r"underline|mbox)\s*\{([^{}]*)\}")
_TEX_MATHS = re.compile(r"(\$\$.+?\$\$|(?<!\\)\$[^$]+(?<!\\)\$|"
                        r"\\\(.+?\\\)|\\\[.+?\\\])", re.S)
#: \\'e and its kind, as the combining mark each puts on its letter
_TEX_ACCENT = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308",
               "~": "\u0303", "=": "\u0304", ".": "\u0307", "c": "\u0327",
               "v": "\u030c", "u": "\u0306", "r": "\u030a", "H": "\u030b"}
_TEX_ACCENT_RE = re.compile(
    r"\\(?:(['`^\"~=.])\s*\{?\\?([A-Za-z])\}?|([cvurH])\{([A-Za-z])\})")
_TEX_SIGNS = {"ss": "ß", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ",
              "o": "ø", "O": "Ø", "aa": "å", "AA": "Å", "l": "ł", "L": "Ł",
              "LaTeX": "LaTeX", "TeX": "TeX", "ldots": "…", "dots": "…",
              "textdegree": "°", "S": "§", "copyright": "©"}
_TEX_SIGN_RE = re.compile(r"\\(" + "|".join(
    sorted(_TEX_SIGNS, key=len, reverse=True)) + r")(?![A-Za-z])(?:\{\}| )?")


def _tex_prose(s: str) -> str:
    """The words between two formulas."""
    s = _TEX_ACCENT_RE.sub(
        lambda m: unicodedata.normalize(
            "NFC", (m.group(2) or m.group(4))
            + _TEX_ACCENT[m.group(1) or m.group(3)]), s)
    s = _TEX_SIGN_RE.sub(lambda m: _TEX_SIGNS[m.group(1)], s)
    s = re.sub(r"(?<!\\)~", "\u00a0", s)
    # a thin space and the others, and where a word may be cut in two
    s = re.sub(r"(?<!\\)\\,", "\u2009", s)
    s = re.sub(r"(?<!\\)\\[;:> ]", " ", s)
    s = re.sub(r"(?<!\\)\\[-@/]", "", s)
    s = s.replace("``", "\u201c").replace("\'\'", "\u201d")
    s = s.replace("---", "\u2014")
    s = re.sub(r"(?<!-)--(?!-)", "\u2013", s)
    # braces that only group: {Nature}, Gro{ss}e. Not a command's own
    s = re.sub(r"(?<![A-Za-z\]}\\])\{([^{}\\]*)\}|\{([^{}\\]{1,2})\}",
               lambda m: m.group(1) or m.group(2) or "", s)
    return re.sub(r"\\([%&{}])", r"\1", s)


#: The lists, with what opens an item of each in Markdown, and the column
#: an inner one is set in by: as a mark, since runs of spaces close up
_TEX_LIST_RE = re.compile(
    r"\s*\\(begin|end)\{(itemize|enumerate|description|thebibliography)\}"
    r"(?:\[[^\]]*\]|(?<=bibliography\})\{[^}]*\})?\s*"
    r"|\s*\\(?:item\b[ \t]*(?:\[([^\]]*)\])?|bibitem(?:\[[^\]]*\])?"
    r"\{([^}]*)\})\s*")
_TEX_SET_IN = "\ue002"


def _tex_lists(s: str) -> str:
    """Lists in lists, each item on a line of its own."""
    open_: list[str] = []

    def one(m: re.Match) -> str:
        if m.group(1) == "begin":
            open_.append(m.group(2))
            return "" if len(open_) > 1 else "\n\n"
        if m.group(1):
            if open_:
                open_.pop()
            return "" if open_ else "\n\n"
        name = m.group(3) or (f"[{m.group(4)}]" if m.group(4) else "")
        return ("\n" + _TEX_SET_IN * (len(open_) - 1)
                + ("1. " if open_[-1:] == ["enumerate"] else "- ")
                + (f"**{name}** " if m.group(3) else f"{name} " if name else ""))

    return _TEX_LIST_RE.sub(one, s)


def _tex_plain(s: str) -> str:
    """Enough de-TeXing to read, as Markdown. Not a TeX engine and not
    pretending to be.

    Maths is left alone, delimiters and all: the page already typesets
    ``$...$`` with MathJax, so stripping it would be throwing away the one
    part of a LaTeX document this tool can render properly.
    """
    s = _TEX_COMMENT.sub("", s)
    kept: list[str] = []
    at = 0
    for m in _TEX_QUIET.finditer(s):
        if m.start() < at:
            continue
        kept.append(s[at:m.start()])
        at = m.end()
        arg = _TEX_ARG.match(s, at)
        while arg:                       # \\newcommand{\\x}[1]{...} has two
            at = arg.end() + len(_braced(s, arg.end())) + 1
            arg = (_TEX_ARG.match(s, at)
                   if "command" in m.group(0) else None)
    s = "".join(kept) + s[at:]
    # \\cite has nowhere to resolve to (a .bib is a second input file and
    # load_doc has no slot for one), so a citation stays a key in brackets.
    # A \\ref has somewhere to go, but a forward reference is ordinary, so it
    # becomes a marker here and is resolved once the whole document has been
    # read.
    s = re.sub(r"\\cite[a-z]*\*?\s*(?:\[[^\]]*\]\s*)*\{([^}]*)\}", r"[\1]", s)
    s = re.sub(r"\\(?:ref|eqref|autoref|cref|Cref)\s*\{([^}]*)\}",
               _REF_OPEN + r"\1" + _REF_CLOSE, s)
    s = re.sub(r"\\url\s*\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\href\s*\{([^}]*)\}\s*\{([^{}]*)\}", r"[\2](\1)", s)
    s = re.sub(r"\\(?:sub)?paragraph\*?\s*\{([^{}]*)\}", r"\n\n**\1** ", s)
    s = re.sub(r"\s*\\footnote\s*\{([^{}]*)\}", r" (\1)", s)
    was = ""
    while was != s:                      # one font inside another
        was, s = s, _TEX_FONT_RE.sub(
            lambda m: (f"{(q := _TEX_FONT.get(m.group(1), ''))}"
                       f"{m.group(2)}{q}" if m.group(2).strip() else ""), s)
    s = re.sub(r"\\(?:begin|end)\{(?:document|abstract|center|quote)\}",
               "", _tex_lists(s))
    parts = _TEX_MATHS.split(s)
    # what \\ ends is a line in Markdown too, by two spaces at its end
    s = "".join(p if i % 2 else
                re.sub(r"[ \t]*\\\\(?:\[[^\]]*\])?[ \t]*\n?", "  \n",
                       re.sub(r"[ \t]+", " ", _tex_prose(p)))
                for i, p in enumerate(parts))
    return s.replace(_TEX_SET_IN, "   ").strip()


def _tex_words(s: str) -> str:
    """The same as plain words: a title, a caption, a table's cell."""
    return md_words(_tex_plain(s)).replace("\\$", "$")


_TEX_TABULAR = re.compile(
    r"\\begin\{(tabular|tabularx|longtable|array)\}", re.S)
_TEX_RULES = re.compile(
    r"\\(?:hline|toprule|midrule|bottomrule|cline\s*\{[^}]*\}"
    r"|addlinespace(?:\s*\[[^\]]*\])?)")


def _tex_table_rows(body: str) -> list[list[str]]:
    """The rows of the first tabular inside a table environment.

    Not a LaTeX engine: `&` splits cells and `\\\\` splits rows, rules are
    dropped, and \\multicolumn keeps only its content. That is enough for
    the tables people actually write.
    """
    m = _TEX_TABULAR.search(body)
    if not m:
        return []
    inner, _ = _tex_env_body(body, m.end(), m.group(1))
    inner = _TEX_COMMENT.sub("", inner)
    # the column spec, {lcr|p{3cm}}, is an argument rather than content
    spec = _braced(inner, 1) if inner.lstrip().startswith("{") else ""
    if spec:
        inner = inner[inner.index("{") + len(spec) + 2:]
    inner = _TEX_RULES.sub("", inner)
    inner = re.sub(r"\\multicolumn\s*\{[^}]*\}\s*\{[^}]*\}\s*\{([^{}]*)\}",
                   r"\1", inner)
    rows = []
    for raw in re.split(r"\\\\", inner):
        cells = [_tex_words(c) for c in re.split(r"(?<!\\)&", raw)]
        if any(c for c in cells):
            rows.append(cells)
    return rows


def _tex_env_body(text: str, start: int, name: str) -> tuple[str, int]:
    """The body of one environment, and where it ends.

    Nesting is counted, because a figure holding a subfigure is ordinary
    and stopping at the first ``\\end`` would swallow half a document.
    """
    open_re = re.compile(r"\\begin\{" + name + r"\*?\}")
    close_re = re.compile(r"\\end\{" + name + r"\*?\}")
    depth, at = 1, start
    while depth:
        nxt_o = open_re.search(text, at)
        nxt_c = close_re.search(text, at)
        if not nxt_c:
            return text[start:], len(text)
        if nxt_o and nxt_o.start() < nxt_c.start():
            depth += 1
            at = nxt_o.end()
            continue
        depth -= 1
        at = nxt_c.end()
        if not depth:
            return text[start:nxt_c.start()], at
    return text[start:], len(text)


def parse_latex(text: str, title: str | None = None,
                base: Path | str | None = None) -> Document:
    """A ``.tex`` file into cards."""
    src = str(text).replace("\r\n", "\n").replace("\r", "\n")
    m = _TEX_TITLE.search(src)
    doc, st = _doc(title or (_tex_words(_braced(src, m.end())) if m else None)
                   or "Untitled document")
    pos = 0
    prose: list[str] = []
    #: \label{...} -> (anchor, the name to show). Filled as the document
    #: is read and spent once at the end, because a forward reference is
    #: ordinary in a paper.
    labels: dict[str, tuple[str, str]] = {}

    def flush() -> None:
        source = _TEX_COMMENT.sub("", "\n".join(prose))
        prose.clear()
        # a label straight under a heading is the heading's
        own = re.match(r"\s*\\label\s*\{([^}]*)\}", source)
        if own and st["sec"] is not None:
            name = st["sub"] or st["sec"].title
            labels.setdefault(own.group(1), (
                "" if st["sub"] else _slug(name, set()), name))
        body = _tex_plain(source)
        if body:
            _note(doc, st, body)

    while pos < len(src):
        sec = _TEX_SEC.search(src, pos)
        env = _TEX_ENV.search(src, pos)
        nxt = min([x.start() for x in (sec, env) if x], default=None)
        if nxt is None:
            prose.append(src[pos:])
            break
        prose.append(src[pos:nxt])
        if sec is not None and sec.start() == nxt:
            flush()
            raw = _braced(src, sec.end())
            name = _tex_words(raw)
            if sec.group(1) in ("chapter", "section"):
                _section(doc, st, name,
                         level=1 if sec.group(1) == "chapter" else 2)
            else:
                _ensure(doc, st)
                st["sub"] = name
            pos = sec.end() + len(raw) + 1
            continue

        flush()
        assert env is not None    # nxt came from one of the two matches
        kind = env.group(1)
        body, pos = _tex_env_body(src, env.end(), kind)
        cap_m = _TEX_CAPTION_OPEN.search(body)
        cap = (_tex_words(_braced(body, cap_m.end()).split("\n\n")[0])
               if cap_m else "")
        lab_m = _TEX_LABEL.search(body)
        label = lab_m.group(1) if lab_m else ""
        if kind == "figure":
            g = _TEX_GRAPHIC.search(body)
            item = _img_item(doc, st, g.group(1) if g else "",
                             cap or label or "Figure", cap, base=base)
            if label:
                item.item_id = _slug(label, st["used"])
                item.anchor = item.item_id
                labels[label] = (item.anchor,
                                 cap or label or "Figure")
            item.labelled = bool(cap or label)
        elif kind in ("table", "tabular", "tabularx", "longtable"):
            tid = _slug(label or "table", st["used"])
            # one with no table round it is its own whole environment
            rows = _tex_table_rows(body if kind == "table"
                                   else src[env.start():pos])
            out = (_table_html(rows) if rows else
                   '<pre class="tex-table">'
                   + html.escape(_TEX_COMMENT.sub("", body).strip())
                   + "</pre>")
            item = _add(doc, st, Item(
                kind="dataset", title=cap or label or "Table",
                outputs=[_html_out(out, ot="table")],
                caption=cap, labelled=bool(cap or label),
                item_id=tid, anchor=tid))
            if label:
                labels[label] = (item.anchor or tid,
                                 cap or label or "Table")
        elif kind == "equation" or kind in _TEX_DISPLAY:
            # left as LaTeX on purpose: the page typesets it
            maths = _TEX_LABEL.sub("", _TEX_COMMENT.sub("", body)).strip()
            if kind in _TEX_DISPLAY:
                twin, spec = _TEX_DISPLAY[kind]
                maths = (rf"\begin{{{twin}}}{spec}" + maths
                         + rf"\end{{{twin}}}")
            # one line: md_to_html joins a multi-line paragraph with
            # <br>, and an element inside the maths stops MathJax
            maths = re.sub(r"\s*\n\s*", " ", maths)
            note = _note(doc, st, "$$" + maths + "$$",
                         title=cap or "Equation")
            if label and note:
                labels[label] = (note.anchor, _EQUATION)
        else:
            cid = _slug("listing", st["used"])
            _add(doc, st, Item(
                kind="code", title=cap or "Listing", code_visible=True,
                code_kind="latex", code_kinds=["latex"],
                steps=[CodeStep(label=kind, code=body.strip(),
                                is_primary=True, lang="text")],
                caption=cap, item_id=cid, anchor=cid))

    flush()
    if not doc.sections:
        _ensure(doc, st)
    _resolve_refs(doc, labels)
    return doc


# ---------------------------------------------------------------------------
# delimited text -- the Excel half
# ---------------------------------------------------------------------------

TABLE_ROW_CAP = 500          # rows drawn; the count still tells the truth

#: A quoted field, wherever one may start: at the start of a line or after
#: one of the delimiters, to the quote that closes it ("" inside is one ")
#: or to the end of what was read. Its punctuation is its own.
_CSV_QUOTED = re.compile(
    r'(?:^|(?<=[,\t;|]))"[^"]*(?:""[^"]*)*(?:"|\Z)', re.M)

#: The most csv.field_size_limit can be set to everywhere: it is kept in a
#: C long, 32 bits on Windows and in the browser.
_CSV_FIELD_MAX = 2 ** 31 - 1


def _shape(rows: int, cols: int) -> str:
    """What a table's caption says of its size."""
    rows = max(0, rows)
    return (f"{rows} row{'' if rows == 1 else 's'} \u00d7 "
            f"{cols} column{'' if cols == 1 else 's'}.")


def _table_html(rows: list[list[str]], n_cols: int = 0,
                words: Callable[[str], str] = html.escape,
                aligns: list[str] | None = None) -> str:
    """Rows of strings into one table. The first row is the heading.

    Shared by parse_table and by markdown's pipe tables, so a table from a
    .csv and a table from a .md are the same element with the same class.
    ``words`` makes the HTML of a cell, which in Markdown has markup of its
    own, and ``aligns`` says how each column is set.
    """
    n_cols = n_cols or max((len(r) for r in rows), default=0)
    sides = [f' style="text-align:{a}"' if a else "" for a in aligns or []]
    sides += [""] * (n_cols - len(sides))

    def row(r: list[str], tag: str) -> str:
        return "<tr>" + "".join(
            f"<{tag}{side}>{words(str(v))}</{tag}>"
            for v, side in zip(r, sides, strict=False)) + "</tr>"

    out = ['<table class="jv-tbl">']
    if rows:
        out.append("<thead>" + row(rows[0], "th") + "</thead>")
    out.append("<tbody>")
    for r in rows[1:]:
        out.append(row(list(r) + [""] * (n_cols - len(r)), "td"))
    out.append("</tbody></table>")
    return "".join(out)


def parse_table(text: str, title: str | None = None,
                delim: str | None = None,
                base: Path | None = None) -> Document:
    """A csv/tsv into one dataset card.

    The delimiter is the obvious one that is written most, outside
    quotes. Not csv.Sniffer, which is confident and often wrong on a
    single-column file -- it will happily decide that a column of dates
    is colon-delimited.
    """
    body = str(text).replace("\r\n", "\n").replace("\r", "\n")
    # Python 3.10's csv module refuses a line with a NUL byte in it
    # ("line contains NUL"); 3.11+ reads through it. A pasted file with a
    # stray NUL should open everywhere, so drop the byte first.
    body = body.replace("\x00", "")
    if delim is None:
        # outside quotes only: three semicolons in a note must not outweigh
        # the one comma on its line
        head = _CSV_QUOTED.sub("", "\n".join(body.split("\n", 20)[:20]))
        counts = {d: head.count(d) for d in (",", "\t", ";", "|")}
        delim = max(counts, key=lambda d: counts[d])
        if not counts[delim]:
            delim = ","
    # csv.reader stops at a field over 128 KB, to guard a reader of a stream
    # that never ends; this one is in memory already, whole. The limit is the
    # process's, so it is raised only for a file that could need it, always
    # to the same number, and left there: putting it back would race another
    # thread's read
    if len(body) > csv.field_size_limit():
        csv.field_size_limit(_CSV_FIELD_MAX)
    rows = list(csv.reader(io.StringIO(body), delimiter=delim))
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    doc, st = _doc(title or "Table")
    n_rows = max(0, len(rows) - 1)
    n_cols = max((len(r) for r in rows), default=0)
    shown = rows[:TABLE_ROW_CAP + 1]

    out = [_table_html(shown, n_cols)]
    if n_rows > TABLE_ROW_CAP:
        # SAY what was left out. A table silently showing its first 500
        # rows is a table lying about the file.
        out.append(f'<p class="jv-tbl-more">Showing the first '
                   f"{TABLE_ROW_CAP} of {n_rows} rows.</p>")
    tid = _slug("table", st["used"])
    _add(doc, st, Item(
        kind="dataset", title=title or "Table",
        outputs=[_html_out("".join(out), ot="table")],
        caption=_shape(n_rows, n_cols),
        labelled=True, item_id=tid, anchor=tid))
    return doc


# ---------------------------------------------------------------------------
# .xlsx: a workbook, read with the stdlib
# ---------------------------------------------------------------------------
#
# Excel is in scope as values only. The stdlib-only and Pyodide-parity
# promises rule out openpyxl. A .xlsx is a ZIP of small XML parts, which the
# stdlib reads fine: each worksheet becomes a table card, so everything a
# table card has (placing on slides, turning into a chart, updating figures
# from their sources) works for a workbook.
#
# Not read: formulas (the cached value is shown, which is what the sheet
# last computed), number formats (a date cell shows its raw serial number),
# styles, merged-cell spans, charts and every other drawing layer.

def _xl_local(tag: str) -> str:
    """The tag without its namespace; the files use one default ns."""
    return tag.rsplit("}", 1)[-1]


#: The most a workbook may unpack to: every part that is read, each time it
#: is. What a ZIP unpacks to is not bounded by its size on disk (a 0.5 MB
#: file can hold a 512 MB sheet), so a workbook, or one inside an opened
#: .pptx, could otherwise take all the memory there is. Nothing here is kept
#: as a tree: a sheet's tree is some fifteen times its text.
XLSX_INFLATE_CAP = 512 * 1024 * 1024

#: ...and of the two parts that are read as a tree, which list the sheets.
_XL_TREE_CAP = 16 * 1024 * 1024

#: Excel's own number of columns (the last is XFD). A cell further out is
#: no cell: its name alone, ``ZZZZZZ1``, asked for 300 million empty ones
#: before it.
_XL_COLS = 16384

#: The most cells sheet_rows hands back: rows times the widest one.
XLSX_CELL_CAP = 8_000_000


def _xl_col(ref: str) -> int:
    """'BC12' -> 54: the 0-based column of a cell reference."""
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + (ord(ch.upper()) - 64)
    return n - 1


class _XlPart:
    """Where ET.XMLParser sends a sheet or the shared strings, an element
    at a time. ``done`` is given each shared string (its text) or each row
    with anything in it (its cells, as strings) as it closes.

    A string is every ``<t>`` in it joined (one ``<t>``, or a list of rich
    runs whose text is the value), except in an ``<rPh>``, which gives the
    pronunciation and is not part of the text.
    """

    def __init__(self, done: Callable[[Any], None],
                 shared: list[str]) -> None:
        self.done, self.shared = done, shared
        self.row: list[str] = []
        self.said = False             # a cell of the row has words in it
        self.kind = self.ref = ""
        self.text: list[str] = []
        self.want = ""                # the element whose text is wanted
        self.on = False
        self.guide = 0

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        tag = _xl_local(tag)
        if tag == "row":
            self.row, self.said = [], False
        elif tag in ("c", "si"):
            self.kind = attrs.get("t", "n") if tag == "c" else "inlineStr"
            self.want = "t" if self.kind == "inlineStr" else "v"
            self.ref = attrs.get("r", "")
            self.text = []
        elif tag == "rPh":
            self.guide += 1
        self.on = tag == self.want and not self.guide

    def data(self, text: str) -> None:
        if self.on:
            self.text.append(text)

    def end(self, tag: str) -> None:
        tag = _xl_local(tag)
        self.on = False
        if tag == "rPh":
            self.guide -= 1
        elif tag in ("c", "si"):
            self.want = ""
            text = "".join(self.text)
            if tag == "c":
                self._cell(text)
            else:
                self.done(text)
        elif tag == "row" and self.said:
            self.done(self.row)

    def close(self) -> None:
        pass

    def _cell(self, v: str) -> None:
        col = _xl_col(self.ref) if self.ref else len(self.row)
        if col >= _XL_COLS or len(self.row) >= _XL_COLS:
            return
        if self.kind == "s":
            try:
                v = self.shared[int(v)]
            except (ValueError, IndexError):
                v = ""
        elif self.kind == "b" and v:
            v = "TRUE" if v.strip() == "1" else "FALSE"
        self.row.extend([""] * (col - len(self.row)))
        self.row.append(v)
        self.said = self.said or bool(v.strip())


class _Xlsx:
    """One workbook's parts, and how much more of it may be unpacked."""

    def __init__(self, data: bytes) -> None:
        self.left = XLSX_INFLATE_CAP
        try:
            self.z = zipfile.ZipFile(io.BytesIO(data))
            wb = self._tree("xl/workbook.xml")
        except (zipfile.BadZipFile, KeyError) as e:
            raise ValueError("not a .xlsx workbook (no xl/workbook.xml "
                             "inside)") from e
        names = set(self.z.namelist())
        rels: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in names:
            for rel in self._tree("xl/_rels/workbook.xml.rels"):
                rels[rel.get("Id") or ""] = rel.get("Target") or ""
        rid_attr = ("{http://schemas.openxmlformats.org/officeDocument"
                    "/2006/relationships}id")
        #: (name, part) in the workbook's order, where the part is there
        self.sheets: list[tuple[str, str]] = []
        for el in wb.iter():
            if _xl_local(el.tag) != "sheet":
                continue
            t = rels.get(el.get(rid_attr) or "", "")
            t = (t[1:] if t.startswith("/")
                 else posixpath.normpath("xl/" + t))
            if t in names:
                self.sheets.append((el.get("name") or "", t))
        self.shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            self._each("xl/sharedStrings.xml", self.shared.append)

    def _open(self, part: str, most: int) -> IO[bytes]:
        info = self.z.getinfo(part)
        # the two ways a part of a workbook is ever packed, and the two
        # zipfile unpacks no further than it is asked to read
        if info.compress_type not in (zipfile.ZIP_STORED,
                                      zipfile.ZIP_DEFLATED):
            raise ValueError("this workbook is packed in a way Junoview "
                             "does not read")
        # what the ZIP says the part comes to, and so what it may: a
        # reader is given no more of it than that
        if info.file_size > min(most, self.left):
            raise ValueError("this workbook is too large to open: "
                             "unpacked, it is over the "
                             f"{XLSX_INFLATE_CAP // (1024 * 1024)} MB this "
                             "will read")
        self.left -= info.file_size
        return self.z.open(info)

    def _tree(self, part: str) -> ET.Element:
        with self._open(part, _XL_TREE_CAP) as f:
            return ET.parse(f).getroot()

    def _each(self, part: str, done: Callable[[Any], None],
              shared: list[str] | None = None) -> None:
        p = ET.XMLParser(target=_XlPart(done, shared or []))
        with self._open(part, self.left) as f:
            while chunk := f.read(1 << 16):
                p.feed(chunk)
        p.close()

    def rows(self, part: str, row: Callable[[list[str]], None]) -> None:
        """``row`` is called with each row of a sheet that says anything,
        as wide as its own last cell."""
        self._each(part, row, self.shared)


def _xl_head(book: _Xlsx, part: str,
             most: int) -> tuple[list[list[str]], int, int]:
    """A sheet's first ``most`` rows, the first as wide as the sheet, and
    how many rows and columns it has. The rest are counted, not kept."""
    head: list[list[str]] = []
    n = width = 0

    def row(cells: list[str]) -> None:
        nonlocal n, width
        n += 1
        width = max(width, len(cells))
        if n <= most:
            head.append(cells)

    book.rows(part, row)
    if head:
        head[0] += [""] * (width - len(head[0]))
    return head, n, width


def sheet_rows(data: bytes, sheet: str | None = None) -> list[list[str]]:
    """The cells of one worksheet of an .xlsx, as rows of strings.

    Public because the chart reader needs exactly this, and a second copy of
    the SpreadsheetML walk would let two readers disagree about what a cell
    is. `sheet` names a worksheet; absent, the first one wins.
    """
    book = _Xlsx(data)
    part = next((t for name, t in book.sheets
                 if not sheet or name == sheet), "")
    if not part:
        return []
    rows: list[list[str]] = []
    width = 0

    def row(cells: list[str]) -> None:
        nonlocal width
        rows.append(cells)
        width = max(width, len(cells))
        if len(rows) * width > XLSX_CELL_CAP:
            raise ValueError("this sheet has too many cells to read")

    book.rows(part, row)
    return [r + [""] * (width - len(r)) for r in rows]


def parse_workbook(data: bytes, title: str | None = None,
                   base: Path | None = None) -> Document:
    """A .xlsx into one table card per worksheet, values only."""
    book = _Xlsx(data)
    sheets: list[tuple[str, str]] = []
    for name, target in book.sheets:
        # a chartsheet's target is not under worksheets/ -- skip it
        if "worksheets/" in target:
            sheets.append((name or f"Sheet{len(sheets) + 1}", target))
    if not sheets:
        raise ValueError("this workbook has no worksheets")
    doc, st = _doc(title or "Workbook")
    for name, target in sheets:
        shown, n_rows, n_cols = _xl_head(book, target, TABLE_ROW_CAP + 1)
        n_rows = max(0, n_rows - 1)      # the first is the heading
        if len(sheets) > 1:
            _section(doc, st, name)
        out = [_table_html(shown, n_cols)]
        if n_rows > TABLE_ROW_CAP:
            out.append(f'<p class="jv-tbl-more">Showing the first '
                       f"{TABLE_ROW_CAP} of {n_rows} rows.</p>")
        tid = _slug("sheet " + name, st["used"])
        _add(doc, st, Item(
            kind="dataset", title=name,
            outputs=[_html_out("".join(out), ot="table")],
            caption=_shape(n_rows, n_cols),
            labelled=True, item_id=tid, anchor=tid))
    return doc


# ---------------------------------------------------------------------------
# the registry
# ---------------------------------------------------------------------------

def _notebook_json(text: str) -> Any:
    """What a notebook's file holds. A ValueError when it is not JSON,
    which says so where git has left something else in its place."""
    try:
        return json.loads(text)
    except ValueError:
        if re.search(r"^<{7} .*^={7}$.*^>{7} ", text, re.M | re.S):
            raise ValueError("the notebook has a merge conflict in it. "
                             "Finish the merge in git first.") from None
        if text.startswith("version https://git-lfs.github.com/"):
            raise ValueError("the notebook is kept in Git LFS. "
                             "Run git lfs pull to get it.") from None
        if re.match(r"\s*<(!doctype html|html)\b", text, re.I):
            raise ValueError("this is a web page saved under a notebook's "
                             "name. On GitHub, Download raw file gives the "
                             "notebook.") from None
        raise


def _from_notebook(text: str, title: str | None = None,
                   base: Path | str | None = None) -> Document:
    # a notebook carries its outputs inside itself, but its Markdown may
    # name a picture that lies beside it
    nb = _notebook_json(text)
    # (one whose cells are gone is still a notebook, and opens empty)
    if not isinstance(nb, dict) or not (
            nb.keys() & {"cells", "worksheets", "nbformat", "metadata"}):
        raise ValueError("this is not a notebook")
    return parse_notebook(with_pictures(nb, base), title=title)


#: suffix -> (what to call it, producer). The one place that says which
#: files this tool can open; the CLI, the browser drop handler and the
#: Pyodide bridge all read it rather than each carrying a list.
SOURCES: dict[str, tuple[str, Callable[..., Document]]] = {
    ".ipynb": ("Jupyter notebook", _from_notebook),
    ".md": ("Markdown", parse_markdown),
    ".markdown": ("Markdown", parse_markdown),
    ".qmd": ("Quarto", parse_markdown),
    ".tex": ("LaTeX", parse_latex),
    ".latex": ("LaTeX", parse_latex),
    ".csv": ("Table", parse_table),
    ".tsv": ("Table", parse_table),
    ".xlsx": ("Workbook", parse_workbook),
}

#: The producers that take bytes, not text. doc_from_text refuses them (a
#: workbook is a ZIP; there is no text to give it) and every entry point
#: routes them through doc_from_bytes instead.
BINARY_SUFFIXES: frozenset[str] = frozenset({".xlsx"})

SOURCE_SUFFIXES: tuple[str, ...] = tuple(SOURCES)


def source_label(name: str | Path) -> str:
    """What kind of thing this filename is, or "" for one we cannot open."""
    spec = SOURCES.get(Path(str(name)).suffix.lower())
    return spec[0] if spec else ""


def doc_from_text(name: str | Path, text: str,
                  title: str | None = None,
                  base: Path | str | None = None) -> Document:
    """Dispatch on the filename's suffix. Unknown suffixes read as markdown.

    ``base`` is the directory the text was read from, when there is one. It
    lets a figure beside the document be found and embedded. For text that
    came from an address it is that address, and the figure gets its own.
    None (the default) is for text with neither, such as a dropped file.

    Unknown suffixes fall back to markdown rather than being refused,
    because files that arrive without a known suffix are READMEs, notes and
    pasted prose, and markdown renders plain text as plain text. Only
    ``.ipynb`` can fail to parse, and it fails loudly: a notebook that is
    not JSON is a broken notebook.
    """
    suffix = Path(str(name)).suffix.lower()
    if suffix in BINARY_SUFFIXES:
        raise ValueError(f"{suffix} is a binary format -- open it from "
                         "a file (or hand doc_from_bytes the bytes)")
    # a byte-order mark says how the file was written and is no part of it.
    # Notepad's "UTF-8 with BOM" and Excel's "CSV UTF-8" put one first, where
    # it would hide a heading or name a column. It is removed here so every
    # entry point takes it off, whoever read the bytes
    text = text.removeprefix("\ufeff")
    label, producer = SOURCES.get(suffix, ("Markdown", parse_markdown))
    if producer is parse_table:
        doc = parse_table(text, title=title or Path(str(name)).stem,
                          delim="\t" if suffix == ".tsv" else None)
    else:
        doc = producer(text, title=title, base=base)
    if base and producer is not _from_notebook:
        # a picture in the middle of a paragraph; a paragraph that is one
        # is a figure already (_img_item)
        for sec in doc.sections:
            for it in sec.items:
                if it.is_note and not it.attachments:
                    it.attachments = pictures_beside(it.caption, base)
    # the kind rides on the Document so every consumer (the shell, the
    # rail) can say what this file is instead of assuming "notebook". Set
    # here, in the one dispatch, so no producer needs to know its own name.
    doc.source_kind = label
    return doc


def _decoded(data: bytes) -> str:
    """A text file's words. UTF-8, or what Windows programs still write:
    UTF-16 (which says so in its first two bytes) and, for a file that is
    neither, the Western code page Excel saves a plain .csv in."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


def doc_from_bytes(name: str | Path, data: bytes,
                   title: str | None = None,
                   base: Path | str | None = None) -> Document:
    """Like doc_from_text, from the file's bytes.

    Every entry point goes through here: a binary suffix goes to its
    producer whole, everything else decodes as utf-8 with newlines
    normalised. Done once, here, so the loader, the server routes, the
    Pyodide bridge and git-show cannot disagree about it.
    """
    suffix = Path(str(name)).suffix.lower()
    if suffix in BINARY_SUFFIXES:
        label, producer = SOURCES[suffix]
        doc = producer(data, title=title, base=base)
        doc.source_kind = label
        return doc
    text = _decoded(data).replace("\r\n", "\n").replace("\r", "\n")
    return doc_from_text(name, text, title=title, base=base)
