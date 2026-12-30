"""Just enough Markdown for notebook prose.

Headings, bulleted and numbered lists, quotes, rules, bold, italic, struck
out words, inline code, fenced code blocks, links, pictures, GitHub-style
pipe tables and paragraphs -- deliberately not a full implementation, since
the goal is readable notes rather than a document format.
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
        words, box = m.group(4), ""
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
        body = md_to_html("\n".join(own))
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
_MD_IMG_RE = re.compile(rf"!\[({_MD_IN_BRACKETS}*)\]" + _MD_DEST)
_MD_LINK_RE = re.compile(rf"\[({_MD_IN_BRACKETS}+)\]" + _MD_DEST)


#: An address on its own: in <...>, or bare in the words. What ends a
#: sentence or closes a quote after a bare one is not part of it.
_MD_AUTO_RE = re.compile(
    r"&lt;((?:https?://|mailto:)[^\s\x00]+?|[\w.+-]+@[\w-]+\.[\w.-]+)&gt;")
_MD_BARE_RE = re.compile(r"(?<![\w/@.=])https?://[^\s<\x00]+")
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


def _heading_html(level: int, words: str) -> str:
    """A heading inside a cell: one step down, since the cell's own section
    heads the page above it."""
    lv = min(level + 1, 6)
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
        return keep(f'<img src="{url}" alt="{alt}"{titled(m)}'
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
        return _sanitize_html(
            f"<{name}{html.unescape(attrs.replace('<br>', ' '))}>")

    def wordtag(m: re.Match) -> str:
        whole = tag_of(m.group(1), m.group(2))
        end = whole.rindex("</")
        # a line that is only the tag is no line of the words
        words = m.group(3).removeprefix("<br>").removesuffix("<br>")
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


def md_words(text: str) -> str:
    """A line of Markdown as the plain words it reads as, for a title or a
    caption, which are text everywhere they are shown. Maths stays."""
    return html.unescape(
        _MD_TAG_RE.sub("", _inline(html.escape(text)))).strip()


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


def _outside(kept: re.Pattern, change: Callable[[str], str],
             text: str) -> str:
    """``text`` with ``change`` made to what is not a match of ``kept``."""
    out, at = "", 0
    for m in kept.finditer(text):
        out += change(text[at:m.start()]) + m.group(0)
        at = m.end()
    return out + change(text[at:])


def _resolve_link_refs(text: str) -> str:
    """`[words][1]` with its `[1]: address` line, as `[words](address)`.
    Only an id that has such a line is touched, and never code or maths."""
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
        else:
            kept.append((bool(opens), ln))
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


def md_to_html(text: str) -> str:
    # NUL is ours while a line is read; one in the text is not text
    # (CommonMark's own replacement for it)
    text = _resolve_link_refs(text.replace("\x00", "\ufffd"))
    lines = _whole_formulas(text.splitlines())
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
            block(_fence_html(fence.group(2), code))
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
#: A line that is a comment and nothing else
_MD_COMMENT_LINE_RE = re.compile(r"^\s*(?:<!--(?:(?!-->).)*-->\s*)+$")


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
        lines = [ln.rstrip() for ln in block.splitlines()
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
                # by md_to_html: a row of `>` may be hundreds long
                deep = 1
                while all(quoted := [_MD_QUOTE_RE.match(x) for x in inner]):
                    inner = [m.group(1) for m in quoted if m]
                    deep += 1
                done = ("<blockquote>" * deep + md_to_html("\n".join(inner))
                        + "</blockquote>" * deep)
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
        # a backslash at the end of a line is a line break, as the end is
        lines = [_MD_BREAK_RE.sub(r"\1", ln) for ln in lines]
        return f"<p>{_inline('<br>'.join(lines))}</p>" if lines else ""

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
                    out.append(cell.block("\n".join(run)))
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
