"""Just enough Markdown for notebook prose.

Headings, bulleted and numbered lists, quotes, rules, bold, italic, struck
out words, inline code, fenced code blocks, links, pictures, GitHub-style
pipe tables, footnotes, the boxes of GitHub, Quarto, Jupyter Book and MkDocs,
and paragraphs -- deliberately not a full implementation, since the goal is
readable notes rather than a document format.
Math is left as ``$...$`` for MathJax to typeset in the browser.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable, Iterator

from ..notebook.directives import HEADING_RE
from .sanitize import _HtmlSanitizer, _sanitize_html, _url_ok

#: A run of backticks, what it holds, and a run of the same length.
_MD_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)


_MD_BOLD_RE = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*")


#: No space inside: in `2 * 3 * 4` they are times signs.
_MD_EM_RE = re.compile(r"(?<!\*)\*(?=\S)([^*\n]+)(?<=\S)\*(?!\*)")


#: The same with underscores, which never open or close inside a word:
#: snake_case_names are words.
_MD_BOLD_U_RE = re.compile(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)")
_MD_EM_U_RE = re.compile(r"(?<!\w)_(?=[^\s_])([^_\n]*?[^\s_])_(?!\w)|"
                         r"(?<!\w)_([^\s_])_(?!\w)")
_MD_BOTH_RE = re.compile(r"(?<!\*)\*\*\*(?=\S)([^*\n]+)(?<=\S)\*\*\*(?!\*)")
_MD_STRIKE_RE = re.compile(r"(?<!~)~~(?=[^\s~])(.+?)(?<=[^\s~])~~(?!~)")
#: A backslash before punctuation (escaped text, so < is `&lt;`). Not
#: before a bracket or a dollar: those open MathJax's own delimiters.
_MD_ESC_RE = re.compile(r"\\(&(?:lt|gt|amp|quot|#x27);|[*_~`#+.!|-])")
#: `&nbsp;` as typed, which escaping made `&amp;nbsp;`
_MD_ENTITY_RE = re.compile(r"&amp;(#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|"
                           r"[A-Za-z][A-Za-z0-9]{1,30});")


#: A line of three or more `-`, `*` or `_`, and one of `=` or `-` under a
#: line of text, which makes that line a heading.
_MD_RULE_RE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_MD_UNDER_RE = re.compile(r"^ {0,3}(=+|-{2,})[ \t]*$")
_MD_QUOTE_RE = re.compile(r"^ {0,3}>[ ]?(.*)$")
_MD_TASK_RE = re.compile(r"^\[([ xX])\][ \t]+(?=\S)")
_MD_BREAK_RE = re.compile(r"(?<!\\)((?:\\\\)*)\\$")


#: A line that opens a fenced code block: the run, then what it says
#: (```python). A ` in what it says makes it ```inline code```.
_MD_FENCE_RE = re.compile(r"^ {0,3}(`{3,}(?=[^`]*$)|~{3,})\s*(\S*).*$")
#: ...and one in a list item, which stands as far in as the item's words
_MD_ITEM_FENCE_RE = re.compile(r"^[ \t]*(`{3,}(?=[^`]*$)|~{3,})")
#: A line four columns in, which is code where nothing runs on into it
_MD_INDENTED_RE = re.compile(r"^(?: {4}| {0,3}\t)[ \t]*\S")
#: A language's name, as far as it goes into a class
_MD_LANG_RE = re.compile(r"[A-Za-z0-9_+-]+$")


#: A list item: `-`, `*` or `+`, or a number and `.` or `)`, then its
#: text. Groups: indent, bullet, number, text.
_MD_ITEM_RE = re.compile(r"^([ \t]*)(?:([-*+])|(\d{1,9})[.)])[ \t]+(.*)$")


def _indent(line: str) -> int:
    """The column a line begins at. A tab goes to the next fourth one."""
    return len(line[:len(line) - len(line.lstrip(" \t"))].expandtabs(4))


def _outdent(line: str, by: int) -> str:
    """``line`` moved out by up to ``by`` columns."""
    if not by:
        return line
    return " " * (_indent(line) - by) + line.lstrip(" \t")


def _item(line: str) -> re.Match | None:
    """``line`` as a list item. `- - -` is a rule."""
    return None if _MD_RULE_RE.match(line) else _MD_ITEM_RE.match(line)


def _words_at(item: re.Match) -> int:
    """The column a list item's words begin at, which is where the blocks
    it holds begin too: one space from the marker when the words are
    further off than four."""
    before = item.string[:item.start(4)]
    marker = len(before.rstrip().expandtabs(4))
    at = len(before.expandtabs(4))
    return at if item.group(4) and at - marker <= 4 else marker + 1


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

    for k, ln in enumerate(lines):
        m = _MD_ITEM_RE.match(ln)
        if m is None:
            out.append(_break_after(lines[k - 1]) + inline(ln.strip()))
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
        words, box = m.group(4).rstrip(), ""
        task = _MD_TASK_RE.match(words)
        if task:                               # `- [x] done`
            box = "\u2610 " if task.group(1) == " " else "\u2611 "
            words = words[task.end():]
        out.append(box + inline(words))
    while open_:
        close()
    return "".join(out)


def _ends_words(line: str) -> bool:
    """Whether a line is a block of its own straight under a line of words,
    and so not more of the list item above it."""
    return bool(_MD_RULE_RE.match(line) or _MD_QUOTE_RE.match(line)
                or HEADING_RE.match(line)
                or (_MD_HTMLBLOCK_RE.match(line)
                    and not _MD_DRESS_RE.match(line)))


def _list_run(lines: list[str], i: int) -> tuple[int, bool]:
    """Where the list that opens at ``lines[i]`` ends, and whether it is
    one for :func:`_deep_list_html`: an item of it holds a fence, or
    something that stands under it after a blank line, or its items stand
    apart and their numbers do not count on (`1.` before each)."""
    top = words = count = 0
    fence = ""
    deep = False
    end = k = i
    while k < len(lines):
        ln = lines[k]
        k += 1
        if fence:
            end = k
            if _fence_closes(ln, fence):
                fence = ""
            continue
        if not ln.strip():
            continue
        gap = k - 1 > end                # a blank line above this one
        at = _indent(ln)
        item = _item(ln)
        opens = _MD_ITEM_FENCE_RE.match(item.group(4) if item else ln)
        if item and (end == i or at < top + 2):
            top, words = at, _words_at(item)
            number = int(item.group(3) or 0)
            count = count + 1 if count and number else number
            deep = deep or (gap and number != count)
        elif at >= (top + 2 if item or opens else min(words, top + 4)):
            deep = deep or gap
        elif gap or opens or _ends_words(ln):
            break
        if opens:
            fence, deep = opens.group(1), True
        end = k
    return end, deep


def _deep_list_html(lines: list[str]) -> str:
    """A list whose items hold more than their words: code, a second
    paragraph, a list after a blank line. An item's lines, moved out to
    the margin, are Markdown of their own."""
    items: list[tuple[str, int, list[str]]] = []
    top = words = 0
    fence = ""
    for ln in lines:
        item = None if fence else _item(ln)
        if item and (not items or _indent(ln) < top + 2):
            top, words = _indent(ln), _words_at(item)
            items.append(("ul" if item.group(2) else "ol",
                          int(item.group(3) or 1), [item.group(4)]))
        else:
            items[-1][2].append(_outdent(ln, words))
        opens = _MD_ITEM_FENCE_RE.match(item.group(4) if item else ln)
        if not fence and opens:
            fence = opens.group(1)
        elif fence and _fence_closes(ln, fence):
            fence = ""
    out: list[str] = []
    last = ""
    for tag, first, own in items:
        if tag == last:
            out.append("</li><li>")
        else:
            start = f' start="{first}"' if first != 1 else ""
            out.append((f"</li></{last}>" if last else "")
                       + f"<{tag}{start}><li>")
            last = tag
        task = _MD_TASK_RE.match(own[0])
        if task:
            out.append("\u2610 " if task.group(1) == " " else "\u2611 ")
            own[0] = own[0][task.end():]
        body = _md_html("\n".join(own))
        if body.startswith("<p>"):       # its first words, by the marker
            body = body[3:].replace("</p>", "", 1)
        out.append(body)
    return "".join(out) + f"</li></{last}>"


#: Inline `![alt](src)` and `[text](url)`. The image rule has to go first:
#: a link rule would otherwise eat the `[...](...)` and leave a stray `!`.
#: Both run after html.escape, so `"` is already `&quot;` and cannot close
#: the attribute they are written into. The words may hold a pair of square
#: brackets, as `[[1]](address)` does. No NUL in an address: that is
#: `code` set aside (below), and code in it makes it no address, as in
#: CommonMark. An address may hold a pair of brackets, stand in <...> with
#: spaces in it, and be followed by a title in quotes. Groups after the
#: words: address in <>, address, title.
_MD_DEST = (r"\(\s*(?:&lt;([^\x00]*?)&gt;|"
            r"((?:[^()\s\x00]|\([^()\s\x00]*\))+))"
            r"(?:\s+(?:&quot;|&#x27;)([^\x00]*?)(?:&quot;|&#x27;))?\s*\)")
_MD_IN_BRACKETS = r"(?:[^\[\]]|\[[^\[\]]*\])"
#: ...and by its looks, as Quarto and MkDocs write them: `{width=50%}`. Of
#: these a picture's width is read, and none is shown. The last group.
_MD_LOOKS = r"(?:\{:?\s*((?:[#.][\w-]|[\w-]+=)[^{}\x00]*)\})?"
_MD_WIDTH_RE = re.compile(r"\bwidth=(?:&quot;|&#x27;)?(\d+(?:\.\d+)?)"
                          r"(%|px|in|cm|mm|em)?(?![\w.])")
_MD_IMG_RE = re.compile(rf"!\[({_MD_IN_BRACKETS}*)\]" + _MD_DEST + _MD_LOOKS)
_MD_LINK_RE = re.compile(rf"\[({_MD_IN_BRACKETS}+)\]" + _MD_DEST + _MD_LOOKS)


#: An address on its own: in <...>, or bare in the words. What ends a
#: sentence or closes a quote after a bare one is not part of it.
_MD_AUTO_RE = re.compile(
    r"&lt;((?:https?://|mailto:)[^\s\x00]+?|[\w.+-]+@[\w-]+\.[\w.-]+)&gt;")
_MD_BARE_RE = re.compile(r"(?<![\w/@.=])https?://[^\s<\x00-\x02]+")
_MD_BARE_END_RE = re.compile(r"(?:&(?:quot|gt|lt|#x27);.*|[.,;:!?*_~'\]]+)$")


#: A paragraph's own HTML: the tags that only dress words. Each goes
#: through the sanitiser, and a pair is kept only when both ends are there.
_MD_BR_RE = re.compile(r"&lt;br\s*/?&gt;", re.I)
_MD_WORDTAG_RE = re.compile(
    r"&lt;(sub|sup|b|i|u|s|em|strong|mark|small|kbd|del|ins|code|span|a|font|"
    r"abbr|samp|var|cite|big|tt|strike|center)"
    r"((?:\s(?:(?!&lt;|&gt;)[^\x00])*)?)&gt;"
    r"((?:(?!&lt;\1\b).)*?)&lt;/\1&gt;", re.I | re.S)
#: ...its pictures, which have no end tag, and its comments, which are not
#: shown
_MD_IMGTAG_RE = re.compile(
    r"&lt;img\b((?:(?!&lt;|&gt;)[^\x00])*)&gt;", re.I)
_MD_COMMENT_RE = re.compile(r"&lt;!--.*?--&gt;", re.S)


#: `[1]: https://...`, an address kept apart from the words that use it.
_MD_REF_DEF_RE = re.compile(
    r"^ {0,3}\[(?!\^)([^\]]+)\]:\s+<?([^\s<>]+)>?"
    r"(?:\s+[\"'(].*[\"')])?\s*$")
#: `[words][1]`, `[words][]`, and `[words]` alone where that has an address
_MD_REF_USE_RE = re.compile(
    rf"(?<!\\)\[({_MD_IN_BRACKETS}+)\](?:\[([^\[\]]*)\]|(?![\[(]))")


#: Where finished markup stands in a line while the rules after it run:
#: NUL, its number, NUL. The rules read text, so markup left in the line
#: would be read as text too (`**bold**` in backticks coming out bold, or
#: an address with two * in it getting an <em> in its href).
_MD_KEPT_RE = re.compile(r"\x00(\d+)\x00")
_MD_TAG_RE = re.compile(r"<[^>]*>")


#: Where one line of a paragraph ends and the next begins, while they are
#: read: a new line in a cell, and a space in a file, whose lines end where
#: they were wrapped (md_to_html's ``wrapped``)
_MD_EOL = "\x02"


def _break_after(line: str) -> str:
    """What stands between a line of words and the next one of its
    paragraph. Two spaces at its end make that a new line in a file too."""
    return "<br>" if line.endswith("  ") else _MD_EOL


#: Maths, which is set aside too: `$a * b * c$` would get an <em> in it, and
#: so would `$x^*$ and $y^*$` from the one to the other, leaving MathJax no
#: equation or half of one. An inline `$..$` is maths when its dollars touch
#: the formula (pandoc's rule) or what is between them reads as TeX (a
#: command, a power or a subscript), and never with a digit after it, so
#: prices are still text. This is the rule the page gives MathJax
#: (assets/html/mathjax.html jvTexInline). Jupyter's own marks, `\\\\( \\\\)`
#: and `\\\\[ \\\\]`, have two backslashes, of which the page gets one.
_MD_MATH_RE = re.compile(
    r"(?<!\\)\$\$[^$\x00]+\$\$"
    r"|\\\\\([^\x00]+?\\\\\)|\\\\\[[^\x00]+?\\\\\]"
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


def table_aligns(line: str) -> list[str]:
    """How each column is set, as the colons in the `:--:` row under a
    table's heading say. Public for the same reason."""
    return [_MD_TABLE_ALIGN.get((c[:1] == ":", c[-1:] == ":"), "")
            for c in table_cells(line)]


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
    return head, table_aligns(lines[k + 1])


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


#: What opens or closes a display formula: `$$`, `\\[ \\]`, an environment
_MD_TEX_RE = re.compile(
    r"(?<![\\$])\$\$(?!\$)|\\{1,2}[\[\]]|\\(begin|end)\{(\w+\*?)\}")


def _open_formula(line: str) -> tuple[str, int]:
    """What closes the display formula that ``line`` leaves open, and where
    it was opened; ("", 0) for a line that leaves none."""
    want, at = "", 0
    for m in _MD_TEX_RE.finditer(
            _MD_CODE_RE.sub(lambda c: " " * len(c.group(0)), line)):
        mark = m.group(0)
        if want:
            want = "" if mark == want else want
        elif mark == "$$" or mark[-1] == "[" or m.group(1) == "begin":
            want = {"$": "$$", "[": mark[:-1] + "]"}.get(
                mark[-1], f"\\end{{{m.group(2)}}}")
            at = m.start()
    return (want, at) if want else ("", 0)


def _whole_formulas(lines: list[str]) -> list[str]:
    """``lines`` with each display formula on one: a line of it may begin
    with `+`, `-`, `=`, `#` or `>`, which are signs there and not Markdown.
    One with a blank line in it is no formula, as in Jupyter. Its comments
    go, since they ran to the end of a line."""
    if not any(_MD_TEX_RE.search(ln) for ln in lines):
        return lines
    out: list[str] = []
    fence = ""
    i = 0
    while i < len(lines):
        ln = lines[i]
        i += 1
        opens = _MD_ITEM_FENCE_RE.match(ln)
        if fence:
            fence = "" if _fence_closes(ln, fence) else fence
        elif opens:
            fence = opens.group(1)
        elif not _MD_QUOTE_RE.match(ln):
            want, at = _open_formula(ln)
            k = i
            while want and k < len(lines) and lines[k].strip():
                k += 1
                if want not in lines[k - 1]:
                    continue
                rest = [re.sub(r"(?<!\\)%.*", "", x)
                        for x in (ln[at:], *lines[i:k - 1])]
                ln = " ".join([ln[:at] + rest[0].rstrip(),
                               *(x.strip() for x in rest[1:]),
                               lines[k - 1].strip()])
                i = k
                want, at = _open_formula(ln)
        out.append(ln)
    return out


#: What Quarto writes after a heading for itself: `{#sec-data .unnumbered}`
_MD_NAME_RE = re.compile(
    r"(?<![ \t])[ \t]+\{[ \t]*(?:[#.-][^{}]*)?\}[ \t]*$")


def _heading_html(level: int, words: str) -> str:
    """A heading inside a cell: one step down, since the cell's own section
    heads the page above it."""
    lv = min(level + 1, 6)
    words = _MD_NAME_RE.sub("", words)
    return f"<h{lv}>{_inline(html.escape(words))}</h{lv}>"


#: A line that opens with a tag; <https://...> and <me@there.org> are links.
_MD_HTMLBLOCK_RE = re.compile(
    r"^\s*<(?!(?:https?|mailto):|[^\s<>@]+@)[a-zA-Z!/]", re.M)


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
        words = m.group(2)
        # `` `x` ``: the space that keeps its own backticks apart
        if words[0] == words[-1] == " " and words.strip():
            words = words[1:-1]
        return keep(f"<code>{words}</code>")

    def titled(m: re.Match) -> str:
        return f' title="{m.group(4)}"' if m.group(4) else ""

    def img(m: re.Match) -> str:
        url = m.group(2) or m.group(3)
        if not url or not _url_ok(url):
            return m.group(0)
        # an alt is words: code in it without its tags
        alt = _MD_TAG_RE.sub("", _MD_KEPT_RE.sub(put_back, m.group(1)))
        wide = _MD_WIDTH_RE.search(m.group(5) or "")
        size = (f' style="width:{wide.group(1)}{wide.group(2) or "px"}"'
                if wide else "")
        return keep(f'<img src="{url}" alt="{alt}"{titled(m)}{size}'
                    ' loading="lazy">')

    def link(m: re.Match) -> str:
        url = m.group(2) or m.group(3)
        if not url or not _url_ok(url):
            return m.group(0)
        # an address that is the words of a link is not a second link
        words = _MD_BARE_RE.sub(lambda u: keep(u.group(0)), m.group(1))
        return keep(f'<a href="{url}"{titled(m)}>') + words + keep("</a>")

    def auto(m: re.Match) -> str:
        url = m.group(1)
        to = url if ":" in url else "mailto:" + url
        return keep(f'<a href="{to}">{url}</a>')

    def bare(m: re.Match) -> str:
        url = _MD_BARE_END_RE.sub("", m.group(0))
        while url.endswith(")") and url.count(")") > url.count("("):
            url = _MD_BARE_END_RE.sub("", url[:-1])
        return keep(f'<a href="{url}">{url}</a>') + m.group(0)[len(url):]

    def entity(m: re.Match) -> str:
        whole = f"&{m.group(1)};"
        return keep(whole) if html.unescape(whole) != whole else m.group(0)

    def tag_of(name: str, attrs: str) -> str:
        attrs = attrs.replace("<br>", " ").replace(_MD_EOL, " ")
        return _sanitize_html(f"<{name}{html.unescape(attrs)}>")

    def wordtag(m: re.Match) -> str:
        whole = tag_of(m.group(1), m.group(2))
        end = whole.rindex("</")
        # a line that is only the tag is no line of the words
        words = m.group(3)
        for end_of in ("<br>", _MD_EOL):
            words = words.removeprefix(end_of).removesuffix(end_of)
        return keep(whole[:end]) + words + keep(whole[end:])

    def tex(m: re.Match) -> str:
        words = m.group(0)
        if words.startswith("\\\\"):     # \\\\( .. \\\\)
            words = words[1:-3] + words[-2:]
        return keep(words)

    s = _MD_CODE_RE.sub(code, s)
    s = _MD_COMMENT_RE.sub("", s)
    s = _MD_IMG_RE.sub(img, s)
    s = _MD_IMGTAG_RE.sub(lambda m: keep(tag_of("img", m.group(1))), s)
    s = _MD_LINK_RE.sub(link, s)
    s = _MD_AUTO_RE.sub(auto, s)
    s = _MD_MATH_RE.sub(tex, s)
    s = _MD_BR_RE.sub(lambda m: keep("<br>"), s)
    was = ""
    while was != s:                      # a pair inside a pair
        was, s = s, _MD_WORDTAG_RE.sub(wordtag, s)
    s = _MD_BARE_RE.sub(bare, s)
    s = _MD_ENTITY_RE.sub(entity, s)
    s = _MD_ESC_RE.sub(lambda m: keep(m.group(1)), s)
    s = _MD_BOTH_RE.sub(r"<strong><em>\1</em></strong>", s)
    s = _MD_BOLD_RE.sub(r"<strong>\1</strong>", s)
    s = _MD_EM_RE.sub(r"<em>\1</em>", s)
    s = _MD_BOLD_U_RE.sub(r"<strong>\1</strong>", s)
    s = _MD_EM_U_RE.sub(
        lambda m: f"<em>{m.group(1) or m.group(2)}</em>", s)
    s = _MD_STRIKE_RE.sub(r"<del>\1</del>", s)
    # a kept piece may hold another
    while "\x00" in s:
        s = _MD_KEPT_RE.sub(put_back, s)
    return s


def md_inline(text: str, notes: set[str] | None = None) -> str:
    """The HTML of a few words of Markdown, as a table's cell holds them.
    A mark of one of the footnotes named in ``notes`` is its name, raised.

    Public because notebook/sources.py draws a file's tables itself."""
    out = _inline(html.escape(re.sub("[\x00-\x02]", "\ufffd", text)))
    return _MD_MARK_RE.sub(
        lambda m: (f"<sup>{m.group(0)[2:-1]}</sup>"
                   if m.group(0)[2:-1] in (notes or ()) else m.group(0)), out)


def footnote_names(text: str) -> set[str]:
    """The names of the footnotes that a text says."""
    return set(_foot_parts(text)[1]) if "[^" in text else set()


#: The mark of a footnote, which is not among the words; `[^a-z]` may be
_MD_MARK_RE = re.compile(r"\[\^(?!\w-\w)[\w:.-]+\]")


def md_words(text: str) -> str:
    """A line of Markdown as the plain words it reads as, for a title or a
    caption, which are text everywhere they are shown. Maths stays."""
    text = _outside(_MD_CODE_RE, lambda t: _MD_MARK_RE.sub("", t),
                    _MD_NAME_RE.sub("", text))
    return html.unescape(
        _MD_TAG_RE.sub("", _inline(html.escape(text)))).strip()


#: What ends a line of a page, in its HTML
_MD_LINE_END_RE = re.compile(
    r"<br\s*/?>|</(?:p|h\d|li|div|t[dhr]|pre|summary)>"
    r"|<(?:[uo]l|table)\b[^>]*>", re.I)
#: A formula on a line of its own
_MD_DISPLAY_RE = re.compile(
    r"\$\$.*?\$\$|\\\[.*?\\\]|\\begin\{(\w+\*?)\}.*?\\end\{\1\}", re.S)


def first_words(text: str, wrapped: bool = False, most: int = 90) -> str:
    """The words some Markdown opens with, as one plain line of up to
    ``most`` letters, for a list of such pieces. What has no words opens
    with a picture, by its alt, an equation or a line across the page; ""
    when it has none of them."""
    other = rule = ""
    lines = text.splitlines()
    end = 0
    for _ in range(6):                   # a block of it at a time
        i = next((k for k in range(end, len(lines)) if lines[k].strip()), -1)
        if i < 0:
            break
        end = block_end(lines, i) or next(
            (k for k in range(i, len(lines)) if not lines[k].strip()),
            len(lines))
        markup = re.sub(
            r'(<p class="alert-h"><strong>.*?)</strong></p>', r"\1: ",
            md_to_html("\n".join(lines[i:end])[:4000], wrapped))
        markup = re.sub(r"(<pre[^>]*><code[^>]*>[^\n]*)\n", r"\1<br>", markup)
        if 'class="language-mermaid"' in markup:
            return other or "Diagram"
        shown = _MD_DISPLAY_RE.sub("", _MD_MARK_RE.sub("", markup))
        for line in _MD_LINE_END_RE.split(shown):
            words = " ".join(
                html.unescape(_MD_TAG_RE.sub("", line)).split()).rstrip(":")
            if not any(ch.isalnum() for ch in words):
                continue
            if len(words) <= most:
                return words
            words = words[:most].rsplit(" ", 1)[0]
            if words.count("$") % 2:     # not half a formula
                words = words[:words.rindex("$")].rstrip()
            return words + "\u2026"
        alt = re.search(r'<img\b[^>]*\balt="([^"]*)"', markup)
        other = other or (
            "Equation" if _MD_DISPLAY_RE.search(markup)
            else html.unescape(alt.group(1)) or "Picture" if alt
            else "Picture" if "<img" in markup else "")
        rule = rule or ("Line" if "<hr" in markup else "")
    return other or rule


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


# ---- Boxes set apart from the words round them ----
# A note, a tip or a warning, in the four ways they are written: GitHub's
# `> [!NOTE]`, Quarto's `::: {.callout-note}`, Jupyter Book's ```{note} and
# :::{note}, and MkDocs's `!!! note`. Each comes out as the box Jupyter's own
# style guide has for it (class="alert alert-info").

#: The kinds of box, and the look each has of the four there are
_MD_BOXES = {
    "note": "info", "info": "info", "important": "info", "seealso": "info",
    "todo": "info", "abstract": "info", "summary": "info", "question": "info",
    "example": "info", "quote": "info", "admonition": "info",
    "dropdown": "info", "topic": "info", "tip": "success", "hint": "success",
    "success": "success", "check": "success", "warning": "warning",
    "attention": "warning", "caution": "danger", "danger": "danger",
    "error": "danger", "failure": "danger", "bug": "danger"}

_MD_ALERT_RE = re.compile(r"^\[!(\w+)\][+-]?[ \t]*(.*)$")
_MD_ADMON_RE = re.compile(
    r"^ {0,3}(?:!!!|\?\?\?\+?)[ \t]+(" + "|".join(_MD_BOXES)
    + r")\b([^\"]*)(?:\"(.*)\")?$", re.I)
_MD_CALLOUT_RE = re.compile(r"^\{[^{}]*\.callout-(\w+)([^{}]*)\}$")
_MD_NAMED_RE = re.compile(r"^\{([\w-]+)\}[ \t]*(.*)$|"
                          r"^(\w+)(?:\[(.*)\]|[ \t]+([^{}=]*))?$")
#: `:class: tip`, a line over what a box of Jupyter Book's holds
_MD_OPTION_RE = re.compile(r"^:([\w-]+):[ \t]*(.*)$")


def _row_says(line: str) -> str | None:
    """What a row of colons says: words open a part of the page, and ""
    closes the last one opened. None for any other line."""
    row = line.strip()
    if not row.startswith(":::") or _indent(line) > 3:
        return None
    return row.strip(":").strip()


def _box_of(says: str) -> tuple[str, str] | None:
    """The kind and the title of the box that a fence opens with what it
    ``says``; None for one that opens something else."""
    m = _MD_CALLOUT_RE.match(says)
    if m:
        title = re.search(r"""title\s*=\s*(["'])(.*?)\1""", m.group(2))
        return m.group(1).lower(), title.group(2) if title else ""
    m = _MD_NAMED_RE.match(says)
    if not m or (kind := (m.group(1) or m.group(3)).lower()) not in _MD_BOXES:
        return None
    return kind, m.group(2) or m.group(4) or m.group(5) or ""


def _options(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    """The options a directive of Jupyter Book's opens with, and the rest."""
    own: dict[str, str] = {}
    k = 0
    while k < len(lines) and (m := _MD_OPTION_RE.match(lines[k].strip())):
        own[m.group(1)] = m.group(2)
        k += 1
    return own, lines[k:]


def _box_html(kind: str, title: str, lines: list[str]) -> str:
    own, lines = _options(lines)
    if kind in ("admonition", "dropdown", "topic"):
        kind = next((w for w in own.get("class", "").split()
                     if w in _MD_BOXES and w != "dropdown"), kind)
    while lines and not lines[0].strip():
        lines = lines[1:]
    if not title and lines and (head := HEADING_RE.match(lines[0].strip())):
        title, lines = head.group(2), lines[1:]
    title = title or ("See also" if kind == "seealso" else kind.capitalize())
    return (f'<div class="alert alert-{_MD_BOXES.get(kind, "info")}">'
            f'<p class="alert-h"><strong>{_inline(html.escape(title))}'
            "</strong></p>"
            f"{_md_html(chr(10).join(lines))}</div>")


def _div_run(lines: list[str], i: int) -> int:
    """Where the part of a page that a row of colons opens at ``lines[i]``
    ends; 0 for any other line, and for one that is never closed."""
    if not _row_says(lines[i]):
        return 0
    deep = 0
    fence = ""
    for k in range(i, len(lines)):
        opens = _MD_FENCE_RE.match(lines[k])
        if fence or opens:
            fence = ("" if fence and _fence_closes(lines[k], fence)
                     else fence or (opens.group(1) if opens else ""))
            continue
        says = _row_says(lines[k])
        if says is not None:
            deep += 1 if says else -1
            if not deep:
                return k + 1
            if deep > 20:                # nobody's page: rows of colons
                return 0
    return 0


def div_rows(lines: list[str]) -> set[int]:
    """The rows of colons that open or close a part of a page with nothing
    to show for it, such as a column: a box has its own. Public for
    notebook/sources.py, where such a part may be many cards."""
    rows: set[int] = set()
    for i, ln in enumerate(lines):
        says = _row_says(ln)
        end = _div_run(lines, i) if says and not _box_of(says) else 0
        if end:
            rows |= {i, end - 1}
    return rows


def _admon_run(lines: list[str], i: int) -> int:
    """Where the box that `!!! note` opens at ``lines[i]`` ends, which is
    where the lines set in under it do; 0 for any other line."""
    if not _MD_ADMON_RE.match(lines[i].rstrip()):
        return 0
    end = k = i + 1
    while k < len(lines) and (not lines[k].strip()
                              or _MD_INDENTED_RE.match(lines[k])):
        k += 1
        if lines[k - 1].strip():
            end = k
    return end if end > i + 1 else 0


def _fenced_html(says: str, lines: list[str]) -> str:
    """What a fence holds, by what its opening line ``says``: a box, a
    formula or a picture, where that is its name, and else code."""
    box = _box_of(says) if says.startswith("{") else None
    if box:
        return _box_html(*box, lines)
    m = re.match(r"\{\s*\.?([\w-]+)(?![\w-])[^{}]*\}[ \t]*(.*)$", says)
    name, rest = ((m.group(1), m.group(2)) if m
                  else ((says.split() or [""])[0], ""))
    if name == "math":
        tex = " ".join(ln.strip() for ln in _options(lines)[1]
                       if ln.strip())
        return f"<p>$$ {html.escape(tex)} $$</p>" if tex else ""
    if name in ("figure", "image") and rest:
        own, words = _options(lines)
        caption = "\n".join(words).strip()
        alt = re.sub(r"[][]", "", own.get("alt", "") or md_words(caption))
        wide = own.get("width", "")
        return _md_html(f"![{alt}](<{rest}>)"
                        + (f"{{width={wide}}}" if wide else "")
                        + (f"\n\n{caption}" if caption else ""))
    if name in ("code-cell", "code-block", "code", "sourcecode"):
        name, lines = (rest.split() or [""])[0], _options(lines)[1]
    return _fence_html(name, lines)


def block_end(lines: list[str], i: int, under: bool = False) -> int:
    """Where what opens at ``lines[i]`` ends, when blank lines do not end
    it: a list with the code and the pictures in it, a box, code that is
    set in, HTML that folds or is not shown. 0 when none opens there.
    ``under`` is for a line with words straight above it.

    Public because notebook/sources.py reads a file in pieces, and each of
    these is one piece of it."""
    ln = lines[i]
    if _item(ln):
        return _list_run(lines, i)[0] if _opens_list(ln, under) else 0
    if _box_of(_row_says(ln) or ""):
        return _div_run(lines, i)
    fence = _MD_FENCE_RE.match(ln)
    if fence:
        says = ln.strip()[len(fence.group(1)):].strip()
        if (says.startswith("{") and _box_of(says)
                or _MD_DRAWN_RE.match(says)):
            return next((k + 1 for k in range(i + 1, len(lines))
                         if _fence_closes(lines[k], fence.group(1))),
                        len(lines))
        return 0
    if _MD_FOLD_RE.match(ln):
        return next((k + 1 for k in range(i, len(lines))
                     if "</details" in lines[k].lower()), 0)
    if not under and _MD_INDENTED_RE.match(ln):
        k = end = i
        while k < len(lines) and (not lines[k].strip()
                                  or _MD_INDENTED_RE.match(lines[k])):
            k += 1
            if lines[k - 1].strip():
                end = k
        return end
    return _raw_run(lines, i) or _admon_run(lines, i)


#: A fence that is drawn and not read: a diagram, a formula, a picture
_MD_DRAWN_RE = re.compile(r"\{?(?:mermaid|math|figure|image)\b")
_MD_FOLD_RE = re.compile(r"^ {0,3}<details\b", re.I)


# ---- Footnotes ----
# `[^1]` in the words, and `[^1]: what it says` on a line of its own, which
# goes on over the lines after it up to a blank one, and over those set in
# after that. Each piece of Markdown is read on its own, as a cell is, so
# its notes stand at its foot.

_MD_FOOT_RE = re.compile(r"^ {0,3}\[\^([^\]\s]+)\]:[ \t]*(.*)$")
_MD_FOOT_USE_RE = re.compile(r"(?<!\\)\[\^([^\]\s]+)\](?!:)")
#: The mark of a note while the words round it are read: it holds nothing
#: the rules for them would read
_MD_FOOT_MARK_RE = re.compile(r"\x01(\d+)\x01")


def _foot_parts(text: str) -> tuple[list[tuple[bool, str]],
                                    dict[str, list[str]]]:
    """A text's lines, each with whether it is code, and the notes taken
    out from among them, by name."""
    kept: list[tuple[bool, str]] = []
    notes: dict[str, list[str]] = {}
    fence = ""
    own: list[str] | None = None         # the note being read
    gap = False
    for ln in text.splitlines():
        m = None if fence else _MD_FOOT_RE.match(ln)
        if m:
            own = notes.setdefault(m.group(1), [])
            own[:] = [m.group(2)]
            gap = False
            continue
        if own is not None and not ln.strip():
            gap = True
            own.append("")
            continue
        if own is not None and (_MD_INDENTED_RE.match(ln) if gap
                                else not (_ends_words(ln) or _item(ln)
                                          or _MD_ITEM_FENCE_RE.match(ln))):
            own.append(_outdent(ln, min(4, _indent(ln))))
            continue
        if own is not None:
            own = None
            kept.append((False, ""))
        opens = _MD_ITEM_FENCE_RE.match(ln)
        kept.append((bool(fence or opens), ln))
        if fence:
            fence = "" if _fence_closes(ln, fence) else fence
        elif opens:
            fence = opens.group(1)
    return kept, notes


def _with_foot(text: str) -> tuple[str, list[str]]:
    """``text`` with a mark for each `[^1]` that has a note, and the HTML of
    each mark, then of the foot of the page with the notes in it. A note
    that nothing here names stands there by its own name."""
    kept, notes = _foot_parts(text)
    if not notes:
        return text, []
    used: list[str] = []

    def use(m: re.Match) -> str:
        if m.group(1) not in notes:
            return m.group(0)
        if m.group(1) not in used:
            used.append(m.group(1))
        return f"\x01{used.index(m.group(1))}\x01"

    def words(ln: str) -> str:
        return _outside(_MD_MATH_RE,
                        lambda t: _MD_FOOT_USE_RE.sub(use, t), ln)

    text = "\n".join(ln if code else _outside(_MD_CODE_RE, words, ln)
                     for code, ln in kept)
    # numbers as they are written, or in the order they are met
    told = all(name.isdigit() for name in notes)
    marks, foot = [], []
    for k, name in enumerate([*used, *(n for n in notes if n not in used)]):
        label = html.escape(name if told or k >= len(used) else str(k + 1))
        lines = notes[name]
        says = html.escape(md_words(" ".join(" ".join(lines).split())))
        if k < len(used):
            marks.append(f'<sup class="md-fn" title="{says}">{label}</sup>')
        body = _md_html("\n".join(lines).strip())
        foot.append(f"<p><sup>{label}</sup> "
                    + (body.removeprefix("<p>") if body.startswith("<p>")
                       else f"</p>{body}"))
    return text, [*marks, f'<div class="md-fns">{"".join(foot)}</div>']


def shared_footnotes(texts: list[str]) -> list[str]:
    """The pieces of one page, each with the notes it names, wherever in
    the page those are written. One that none of them names stays."""
    if not any("[^" in t for t in texts):
        return texts
    read = [_foot_parts(t) for t in texts]
    every: dict[str, list[str]] = {}
    for _, notes in read:
        for name, lines in notes.items():
            every.setdefault(name, lines)
    named = [[name for code, ln in kept if not code
              for name in _MD_FOOT_USE_RE.findall(
                  _MD_MATH_RE.sub("", _MD_CODE_RE.sub("", ln)))
              if name in every] for kept, _ in read]
    taken = {name for own in named for name in own}
    return [text if not (notes or own) else "\n".join([
        *(ln for _, ln in kept),
        *(f"\n[^{name}]: " + "\n    ".join(every[name]).rstrip()
          for name in dict.fromkeys(
              [*own, *(n for n in notes if n not in taken)]))]).strip()
        for text, (kept, notes), own in zip(texts, read, named, strict=True)]


def _outside(kept: re.Pattern, change: Callable[[str], str],
             text: str) -> str:
    """``text`` with ``change`` made to what is not a match of ``kept``."""
    out, at = "", 0
    for m in kept.finditer(text):
        out += change(text[at:m.start()]) + m.group(0)
        at = m.end()
    return out + change(text[at:])


def resolve_link_refs(text: str, keep: bool = False) -> str:
    """`[words][1]` with its `[1]: address` line, as `[words](address)`.
    Only an id that has such a line is touched, and never code or maths.
    The lines go, unless told to ``keep`` them.

    Public because notebook/sources.py reads a file in pieces, and the
    addresses stand at the end of one."""
    if "]:" not in text:
        return text
    lines = text.splitlines()
    refs: dict[str, str] = {}
    kept: list[tuple[bool, str]] = []    # (is code, line)
    fence = ""
    for ln in lines:
        if fence:
            kept.append((True, ln))
            if _fence_closes(ln, fence):
                fence = ""
            continue
        opens = _MD_ITEM_FENCE_RE.match(ln)
        if opens:
            fence = opens.group(1)
        m = None if opens else _MD_REF_DEF_RE.match(ln)
        if m:
            refs.setdefault(m.group(1).lower(), m.group(2))
        if not m or keep:
            kept.append((bool(opens or m), ln))
    if not refs:
        return text

    def use(m: re.Match) -> str:
        url = refs.get((m.group(2) or m.group(1)).lower())
        return f"[{m.group(1)}](<{url}>)" if url else m.group(0)

    def words(ln: str) -> str:
        return _outside(_MD_MATH_RE,
                        lambda t: _MD_REF_USE_RE.sub(use, t), ln)

    return "\n".join(ln if code else _outside(_MD_CODE_RE, words, ln)
                     for code, ln in kept)


#: HTML that ends at its own end and not at a blank line: a comment, and
#: the elements whose lines are kept as they are
_MD_RAW_RE = re.compile(r"^ {0,3}<(!--|(?:pre|style|script|textarea)\b)",
                        re.I)


def _raw_run(lines: list[str], i: int) -> int:
    """Where such HTML that opens at ``lines[i]`` and goes on past that
    line ends; 0 for any other line."""
    m = _MD_RAW_RE.match(lines[i])
    if not m:
        return 0
    end = "-->" if m.group(1) == "!--" else f"</{m.group(1).lower()}"
    if end in lines[i].lower():
        return 0
    return next((k + 1 for k in range(i + 1, len(lines))
                 if end in lines[k].lower()), 0)


def md_to_html(text: str, wrapped: bool = False) -> str:
    """Markdown as HTML. ``wrapped`` is for the words of a file, where a
    line ends because it was long enough: it reads on into the next."""
    # NUL, \x01 and \x02 are ours while a line is read; one in the text is
    # not text (CommonMark's own replacement for it)
    text = re.sub("[\x00-\x02]", "\ufffd", text)
    notes: list[str] = []
    if "[^" in text:
        text, notes = _with_foot(resolve_link_refs(text))
    try:
        out = _md_html(text)
    except RecursionError:               # hundreds deep in one another
        return f"<p>{html.escape(text)}</p>"
    if notes:
        out = _MD_FOOT_MARK_RE.sub(lambda m: notes[int(m.group(1))], out)
        out += notes[-1]
    return out.replace(_MD_EOL, "\n" if wrapped else "<br>")


def _md_html(text: str) -> str:
    """:func:`md_to_html`, for a text or a part of one."""
    lines = _whole_formulas(resolve_link_refs(text).splitlines())
    cell = _HtmlSanitizer()              # one: its HTML may hold Markdown
    parts: list[str] = []
    prose: list[str] = []

    def flush() -> None:
        parts.append(_prose_html("\n".join(prose), cell))
        prose.clear()

    def block(markup: str) -> None:
        cell.leave_p()
        parts.append(markup)

    i = 0
    while i < len(lines):
        ln = lines[i]
        apart = not (prose and prose[-1].strip())  # no words run on into it
        # fenced code is its lines as they are, not prose with its backticks
        # taken for inline code. One that is never closed runs to the end,
        # as in CommonMark.
        fence = _MD_FENCE_RE.match(ln)
        if fence:
            flush()
            i += 1
            code: list[str] = []
            while i < len(lines) and not _fence_closes(lines[i],
                                                       fence.group(1)):
                code.append(_outdent(lines[i], min(_indent(ln),
                                                   _indent(lines[i]))))
                i += 1
            i += 1                       # step over the closing fence
            block(_fenced_html(
                ln.strip()[len(fence.group(1)):].strip(), code))
            continue
        end = _div_run(lines, i)
        if end:
            flush()
            box = _box_of(_row_says(ln) or "")
            inner = lines[i + 1:end - 1]
            block(_box_html(*box, inner) if box
                  else _md_html("\n".join(inner)))
            i = end
            continue
        end = _admon_run(lines, i)
        if end:
            flush()
            admon = _MD_ADMON_RE.match(ln.rstrip())
            if admon:
                block(_box_html(admon.group(1).lower(), admon.group(3) or "",
                                [_outdent(x, min(4, _indent(x)))
                                 for x in lines[i + 1:end]]))
            i = end
            continue
        end = _raw_run(lines, i)
        if end:
            flush()
            parts.append(cell.block("\n".join(lines[i:end])))
            i = end
            continue
        if apart and _MD_INDENTED_RE.match(ln):
            flush()
            # a tag set in under the one it stands in is HTML
            if not (cell.open and ln.lstrip().startswith("<")):
                code = []
                while i < len(lines) and (not lines[i].strip()
                                          or _MD_INDENTED_RE.match(lines[i])):
                    code.append(_outdent(lines[i], min(4, _indent(lines[i]))))
                    i += 1
                block(_fence_html("", "\n".join(code).rstrip().split("\n")))
                continue
        if _item(ln) and _opens_list(ln, not apart):
            end, deep = _list_run(lines, i)
            if deep:
                flush()
                block(_deep_list_html(lines[i:end]))
            else:
                prose += lines[i:end]
            i = end
            continue
        prose.append(ln)
        i += 1
    flush()
    parts.append(cell.end())
    return "".join(parts)


_MD_DRESS_RE = re.compile(
    r"^\s*<(sub|sup|b|i|u|s|em|strong|mark|small|kbd|del|ins|code|span|a|"
    r"font|abbr|samp|var|cite|big|tt|strike)\b[^<>]*>", re.I)
#: A line that is a comment and nothing else, or the name that Jupyter Book
#: gives what is under it: `(methods)=`
_MD_COMMENT_LINE_RE = re.compile(
    r"^\s*(?:<!--(?:(?!-->).)*-->\s*)+$|^\([\w:.-]+\)=\s*$")


#: ...and a text that is no more than those, or the `+++` between the cells
#: of a notebook kept as Markdown
_MD_UNSEEN_RE = re.compile(
    r"(?:\s*(?:<!--(?:(?!-->).)*-->|<br\s*/?>|&nbsp;"
    r"|(?:\([\w:.-]+\)=|\+\+\+)[ \t]*(?=\n|$)))*\s*", re.S)


def shows_nothing(text: str) -> bool:
    """Whether some Markdown has nothing for a reader in it: only a comment,
    a name for what comes next, the address of a link, or a gap."""
    if "]:" in text:
        text = "\n".join(ln for ln in text.split("\n")
                         if not _MD_REF_DEF_RE.match(ln))
    return bool(_MD_UNSEEN_RE.fullmatch(text))


def _is_html(lines: list[str]) -> bool:
    """Whether a block is HTML rather than Markdown. One that opens with a
    tag that only dresses words (`<span style="...">**Note**</span> ...`),
    and closes it, is a paragraph like any other."""
    if not _MD_HTMLBLOCK_RE.match(lines[0]):
        return False
    m = _MD_DRESS_RE.match(lines[0])
    if not m:
        return True
    text = "\n".join(lines)
    return (len(re.findall(rf"<{m.group(1)}\b", text, re.I))
            != len(re.findall(rf"</{m.group(1)}\s*>", text, re.I)))


def _blocks(text: str) -> Iterator[list[str] | str]:
    """The text cut into blocks: a run of lines for :func:`_prose_html` to
    read, or the finished HTML of a heading, a rule or a quote. Those three
    need no blank line round them."""
    for block in re.split(r"\n\s*\n", text):
        run: list[str] = []
        lines = [ln.rstrip() + ("  " if ln.endswith("  ") else "")
                 for ln in block.splitlines()
                 if ln.strip() and not _MD_COMMENT_LINE_RE.match(ln)]
        k = 0
        while k < len(lines):
            ln = lines[k]
            k += 1
            if run and _is_html(run):
                run.append(ln)           # html runs to the blank line
                continue
            done = ""
            head = HEADING_RE.match(ln.strip()) if _indent(ln) < 4 else None
            quote = _MD_QUOTE_RE.match(ln)
            if head:
                done = _heading_html(len(head.group(1)), head.group(2))
            elif (len(run) == 1 and _MD_UNDER_RE.match(ln)
                    and not _opens_list(run[0], False)):
                done = _heading_html(1 if "=" in ln else 2, run[0].strip())
                run = []
            elif _MD_RULE_RE.match(ln):
                done = "<hr>"
            elif quote:
                inner = [quote.group(1)]
                while k < len(lines):    # a line with no > goes on with it
                    more = _MD_QUOTE_RE.match(lines[k])
                    inner.append(more.group(1) if more else lines[k])
                    k += 1
                # quotes in quotes are taken off here and not one by one
                # by _md_html: a row of `>` may be hundreds long
                deep = 1
                while all(quoted := [_MD_QUOTE_RE.match(x) for x in inner]):
                    inner = [m.group(1) for m in quoted if m]
                    deep += 1
                alert = _MD_ALERT_RE.match(inner[0])
                if alert:                # the box stands for its quote
                    deep -= 1
                    done = _box_html(alert.group(1).lower(), alert.group(2),
                                     inner[1:])
                else:
                    done = _md_html("\n".join(inner))
                done = "<blockquote>" * deep + done + "</blockquote>" * deep
            if done:
                if run:
                    yield run
                    run = []
                yield done
            else:
                run.append(ln)
        if run:
            yield run


def _prose_html(text: str, cell: _HtmlSanitizer) -> str:
    """Markdown with no fenced code in it. ``cell`` writes its HTML, and
    knows what an HTML block before it left open."""

    def paragraph(lines: list[str]) -> str:
        said = ""
        for k, ln in enumerate(lines):
            words = ln.rstrip()
            # a backslash at the end of a line breaks it, as two spaces do
            own = _MD_BREAK_RE.sub(r"\1", words)
            said += own
            if k < len(lines) - 1:
                said += "<br>" if own != words else _break_after(ln)
        return f"<p>{_inline(said)}</p>" if lines else ""

    def prose(lines: list[str]) -> str:
        # a list may start under a paragraph line, as in CommonMark, and
        # runs to the end of the block
        for k, ln in enumerate(lines):
            if _opens_list(ln, k > 0):
                return paragraph(lines[:k]) + _list_html(lines[k:], _inline)
        return paragraph(lines)

    out: list[str] = []

    def block(markup: str) -> None:
        if markup:
            cell.leave_p()
            out.append(markup)

    for raw_lines in _blocks(text):
        if isinstance(raw_lines, str):
            block(raw_lines)
            continue
        # blocks that are html render as html (like Jupyter), sanitized —
        # but `- ` and `1. ` list lines inside the block still become a
        # real list (<b>Title</b> straight above bullets is a common
        # notebook style)
        if _is_html(raw_lines):
            k = 0
            while k < len(raw_lines):
                run: list[str] = []
                if _MD_ITEM_RE.match(raw_lines[k]):
                    while (k < len(raw_lines)
                           and _MD_ITEM_RE.match(raw_lines[k])):
                        run.append(raw_lines[k])
                        k += 1
                    block(_list_html(
                        [html.escape(ln) for ln in run], _inline))
                else:
                    while (k < len(raw_lines)
                           and not _MD_ITEM_RE.match(raw_lines[k])):
                        run.append(raw_lines[k])
                        k += 1
                    out.append(cell.block(
                        "\n".join(ln.rstrip() for ln in run)))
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
            block(prose(para))
            para = []
            k += 2
            rows: list[list[str]] = []
            while k < len(lines) and not _opens_list(lines[k], True):
                rows.append(table_cells(lines[k]))
                k += 1
            block(_table_html(*table, rows, _inline))
        block(prose(para))
    return "".join(out)
