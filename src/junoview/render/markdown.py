"""Just enough Markdown for notebook prose.

Bulleted and numbered lists, bold, italic, inline code, fenced code blocks,
links, GitHub-style pipe tables and paragraphs -- deliberately not a full
implementation, since the goal is readable notes rather than a document
format. Math is left as ``$...$`` for MathJax to typeset in the browser.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable

from ..notebook.directives import HEADING_RE
from .sanitize import _sanitize_html, _url_ok

_MD_CODE_RE = re.compile(r"`([^`]+)`")


_MD_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


_MD_EM_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")


#: A line that opens a fenced code block: the run, then what it says
#: (```python). A ` in what it says makes it ```inline code```.
_MD_FENCE_RE = re.compile(r"^ {0,3}(`{3,}(?=[^`]*$)|~{3,})\s*(\S*).*$")
#: A language's name, as far as it goes into a class
_MD_LANG_RE = re.compile(r"[A-Za-z0-9_+-]+$")


#: A list item: `-`, `*` or `+`, or a number and `.` or `)`, then its
#: text. Groups: indent, bullet, number, text.
_MD_ITEM_RE = re.compile(r"^([ \t]*)(?:([-*+])|(\d{1,9})[.)])[ \t]+(.*)$")


def _opens_list(line: str, interrupting: bool) -> bool:
    """Whether ``line`` starts a list. Under a paragraph line or a table
    row (``interrupting``) a numbered one starts only from 1, as in
    CommonMark and marked, so "...the year\\n1984. ..." stays prose."""
    m = _MD_ITEM_RE.match(line)
    return m is not None and (not interrupting or m.group(2) is not None
                              or int(m.group(3)) == 1)


def _list_html(lines: list[str], inline: Callable[[str], str]) -> str:
    """A list from its first item to the end of ``lines``, as <ul>/<ol>.

    An item indented two spaces or more past the one above opens a list
    inside it; a line that is no item continues the item above (a lazy
    continuation, as in CommonMark). A numbered list keeps its first
    number as ``<ol start>``, so one split by a blank line counts on."""
    out: list[str] = []
    open_: list[tuple[int, str]] = []          # (indent, tag), outermost first

    def close() -> None:
        out.append(f"</li></{open_.pop()[1]}>")

    for ln in lines:
        m = _MD_ITEM_RE.match(ln)
        if m is None:
            out.append("<br>" + inline(ln.strip()))
            continue
        ind = len(m.group(1).expandtabs(4))
        tag = "ul" if m.group(2) else "ol"
        while open_ and ind < open_[-1][0]:
            close()
        if open_ and ind < open_[-1][0] + 2 and tag == open_[-1][1]:
            out.append("</li><li>")
        else:
            if open_ and ind < open_[-1][0] + 2:
                close()                        # the other kind, a new list
            start = int(m.group(3) or 1)
            attr = f' start="{start}"' if start != 1 else ""
            out.append(f"<{tag}{attr}><li>")
            open_.append((ind, tag))
        out.append(inline(m.group(4)))
    while open_:
        close()
    return "".join(out)


#: Inline `![alt](src)` and `[text](url)`. The image rule has to go first:
#: a link rule would otherwise eat the `[...](...)` and leave a stray `!`.
#: Both run after html.escape, so `"` is already `&quot;` and cannot close
#: the attribute they are written into. No NUL in an address: that is
#: `code` set aside (below), and code in it makes it no address, as in
#: CommonMark.
_MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s\x00]+)\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s\x00]+)\)")


#: Where finished markup stands in a line while the rules after it run:
#: NUL, its number, NUL. The rules read text, so markup left in the line
#: would be read as text too (`**bold**` in backticks coming out bold, or
#: an address with two * in it getting an <em> in its href).
_MD_KEPT_RE = re.compile(r"\x00(\d+)\x00")
_MD_TAG_RE = re.compile(r"<[^>]*>")


#: Maths, which is set aside too: `$a * b * c$` would get an <em> in it, and
#: so would `$x^*$ and $y^*$` from the one to the other, leaving MathJax no
#: equation or half of one. An inline `$..$` is maths when its dollars touch
#: the formula (pandoc's rule) or what is between them reads as TeX (a
#: command, a power or a subscript), and never with a digit after it, so
#: prices are still text. This is the rule the page gives MathJax
#: (assets/html/mathjax.html jvTexInline).
_MD_MATH_RE = re.compile(
    r"(?<!\\)\$\$[^$\x00]+\$\$"
    r"|(?<![\\$])\$(?!\$)(?=[^$\x00]*(?:\\[A-Za-z]|[\^_]))[^$\x00]+"
    r"(?<!\\)\$(?![\d$])"
    r"|(?<![\\$])\$(?![\s$])[^$\x00]*(?<![\s\\])\$(?![\d$])"
    r"|\\\([^\x00]+?\\\)|\\\[[^\x00]+?\\\]"
    r"|\\begin\{(\w+\*?)\}[^\x00]*?\\end\{\1\}")


#: GitHub-style pipe tables, as Jupyter and GitHub draw them. A row splits
#: on its pipes (the outer ones optional) except an escaped `\|`, which is
#: a `|` in the cell; a `\\` before a pipe escapes the backslash, not the
#: pipe (marked's rule, so the cells are the ones Jupyter shows). A pipe
#: inside `code` or `$maths$` splits too, as on GitHub.
_MD_CELL_TOKEN_RE = re.compile(r"\\\||\\.?|\||[^\\|]+")
_MD_TABLE_DELIM_RE = re.compile(r"^:?-+:?$")
_MD_TABLE_ALIGN = {(True, False): "left", (False, True): "right",
                   (True, True): "center"}


def table_cells(line: str) -> list[str]:
    """One table row's cells, stripped, with the outer pipes dropped.

    Public because notebook/sources.py reads a standalone ``.md`` file's
    tables with it, so there is one answer to what a cell is."""
    s = line.strip()
    cells: list[str] = []
    cur = tok = ""
    for tok in _MD_CELL_TOKEN_RE.findall(s):
        if tok == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += "|" if tok == "\\|" else tok
    cells.append(cur.strip())
    if s.startswith("|"):
        cells.pop(0)
    if tok == "|" and cells:       # a closing pipe opens no cell
        cells.pop()
    return cells


def _table_head(lines: list[str],
                k: int) -> tuple[list[str], list[str]] | None:
    """The header cells and column alignments when a table starts at
    ``lines[k]``: that line, then a delimiter row of `---` cells with as
    many columns. The delimiter needs a pipe or a colon, or `a` over
    `---` would be a table rather than the heading it is in GFM."""
    if k + 1 >= len(lines) or not re.search(r"[|:]", lines[k + 1]):
        return None
    delim = table_cells(lines[k + 1])
    if not delim or not all(_MD_TABLE_DELIM_RE.match(c) for c in delim):
        return None
    head = table_cells(lines[k])
    if len(head) != len(delim):
        return None
    return head, [_MD_TABLE_ALIGN.get((c[0] == ":", c[-1] == ":"), "")
                  for c in delim]


def _table_html(head: list[str], aligns: list[str], rows: list[list[str]],
                inline: Callable[[str], str]) -> str:
    """A plain <table> in a box of its own, which scrolls when the table
    is wider than the column. A short row gets empty cells and a long one
    loses its extras, as in GFM. The alignment is an inline style, since
    the note's own `text-align:left` would beat an `align` attribute."""
    attrs = [f' style="text-align:{a}"' if a else "" for a in aligns]

    def tr(cells: list[str], tag: str) -> str:
        cells = (cells + [""] * len(attrs))[:len(attrs)]
        return "<tr>" + "".join(
            f"<{tag}{at}>{inline(c)}</{tag}>"
            for c, at in zip(cells, attrs, strict=True)) + "</tr>"

    body = "".join(tr(r, "td") for r in rows)
    return ('<div class="md-table"><table>'
            f"<thead>{tr(head, 'th')}</thead>"
            f"{f'<tbody>{body}</tbody>' if body else ''}</table></div>")


def _md_with_headings(text: str) -> str:
    """md_to_html plus #-heading support, for the raw notebook view."""
    parts: list[str] = []
    plain: list[str] = []

    def flush() -> None:
        if plain:
            parts.append(md_to_html("\n".join(plain)))
            plain.clear()

    inside = ""
    for line in text.splitlines():
        # a # in a fenced block is a comment, not a heading
        if inside:
            if _fence_closes(line, inside):
                inside = ""
            plain.append(line)
            continue
        opens = _MD_FENCE_RE.match(line)
        if opens:
            inside = opens.group(1)
            plain.append(line)
            continue
        m = HEADING_RE.match(line.strip())
        if m:
            flush()
            level = min(len(m.group(1)) + 1, 6)
            parts.append(f"<h{level}>{html.escape(m.group(2))}</h{level}>")
        else:
            plain.append(line)
    flush()
    return "".join(parts)


_MD_HTMLBLOCK_RE = re.compile(r"^\s*<[a-zA-Z!/]", re.M)


def _inline(s: str) -> str:
    """One run of escaped text with its inline markup: code, images,
    links (their tags, not their words) and maths first, each set aside
    as it is found, then bold and italic over what is left."""
    kept: list[str] = []

    def keep(markup: str) -> str:
        kept.append(markup)
        return f"\x00{len(kept) - 1}\x00"

    def put_back(m: re.Match) -> str:
        return kept[int(m.group(1))]

    def code(m: re.Match) -> str:
        return keep(f"<code>{m.group(1)}</code>")

    def img(m: re.Match) -> str:
        if not _url_ok(m.group(2)):
            return m.group(0)
        # an alt is words: code in it without its tags
        alt = _MD_TAG_RE.sub("", _MD_KEPT_RE.sub(put_back, m.group(1)))
        return keep(f'<img src="{m.group(2)}" alt="{alt}" loading="lazy">')

    def link(m: re.Match) -> str:
        if not _url_ok(m.group(2)):
            return m.group(0)
        return keep(f'<a href="{m.group(2)}">') + m.group(1) + keep("</a>")

    s = _MD_CODE_RE.sub(code, s)
    s = _MD_IMG_RE.sub(img, s)
    s = _MD_LINK_RE.sub(link, s)
    s = _MD_MATH_RE.sub(lambda m: keep(m.group(0)), s)
    s = _MD_BOLD_RE.sub(r"<strong>\1</strong>", s)
    s = _MD_EM_RE.sub(r"<em>\1</em>", s)
    return _MD_KEPT_RE.sub(put_back, s)


def _fence_closes(line: str, fence: str) -> bool:
    """Whether ``line`` closes ``fence``: a run of the same character, at
    least as long, and nothing else on the line."""
    run = line.strip()
    return len(run) >= len(fence) and not run.strip(fence[0])


def _fence_html(lang: str, code: list[str]) -> str:
    cls = (f' class="language-{lang.lower()}"' if _MD_LANG_RE.match(lang)
           else "")
    return (f'<pre class="md-fence"><code{cls}>'
            f"{html.escape(chr(10).join(code))}</code></pre>")


def md_to_html(text: str) -> str:
    # NUL is ours while a line is read; one in the text is not text
    # (CommonMark's own replacement for it)
    text = text.replace("\x00", "\ufffd")
    # fenced code is its lines as they are, not prose with its backticks
    # taken for inline code. One that is never closed runs to the end, as
    # in CommonMark.
    parts: list[str] = []
    prose_lines: list[str] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = _MD_FENCE_RE.match(lines[i])
        if not m:
            prose_lines.append(lines[i])
            i += 1
            continue
        parts.append(_prose_html("\n".join(prose_lines)))
        prose_lines = []
        i += 1
        code: list[str] = []
        while i < len(lines) and not _fence_closes(lines[i], m.group(1)):
            code.append(lines[i])
            i += 1
        i += 1                           # step over the closing fence
        parts.append(_fence_html(m.group(2), code))
    if not parts:
        return _prose_html(text)
    parts.append(_prose_html("\n".join(prose_lines)))
    return "".join(parts)


def _prose_html(text: str) -> str:
    """Markdown with no fenced code in it."""

    def paragraph(lines: list[str]) -> str:
        return f"<p>{_inline('<br>'.join(lines))}</p>" if lines else ""

    def prose(lines: list[str]) -> str:
        # a list may start under a paragraph line, as in CommonMark, and
        # runs to the end of the block
        for k, ln in enumerate(lines):
            if _opens_list(ln, k > 0):
                return paragraph(lines[:k]) + _list_html(lines[k:], _inline)
        return paragraph(lines)

    out: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        raw_lines = [ln.rstrip() for ln in block.splitlines()
                     if ln.strip()]
        if not raw_lines:
            continue
        # blocks that are html render as html (like Jupyter), sanitized —
        # but `- ` and `1. ` list lines inside the block still become a
        # real list (<b>Title</b> straight above bullets is a common
        # notebook style)
        if _MD_HTMLBLOCK_RE.match(raw_lines[0]):
            k = 0
            while k < len(raw_lines):
                run: list[str] = []
                if _MD_ITEM_RE.match(raw_lines[k]):
                    while (k < len(raw_lines)
                           and _MD_ITEM_RE.match(raw_lines[k])):
                        run.append(raw_lines[k])
                        k += 1
                    out.append(_list_html(
                        [html.escape(ln) for ln in run], _inline))
                else:
                    while (k < len(raw_lines)
                           and not _MD_ITEM_RE.match(raw_lines[k])):
                        run.append(raw_lines[k])
                        k += 1
                    out.append(_sanitize_html("\n".join(run)))
            continue
        lines = [html.escape(ln) for ln in raw_lines]
        # a table may follow prose with no blank line between (the line
        # straight above the delimiter row is its header), and its rows
        # run to the end of the block, as in GFM -- unless a list starts
        para: list[str] = []
        k = 0
        while k < len(lines):
            table = _table_head(lines, k)
            if table is None:
                para.append(lines[k])
                k += 1
                continue
            out.append(prose(para))
            para = []
            k += 2
            rows: list[list[str]] = []
            while k < len(lines) and not _opens_list(lines[k], True):
                rows.append(table_cells(lines[k]))
                k += 1
            out.append(_table_html(*table, rows, _inline))
        out.append(prose(para))
    return "".join(out)
