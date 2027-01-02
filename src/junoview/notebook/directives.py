"""Parsing of the ``#| key: value`` lines that open a code cell.

Directives are the notebook author's half of the contract: they say what a cell
means (``#| display: figure``), what it derives from (``#| depends: load``) and
how it groups. Everything here is optional -- what an author leaves out is
inferred later, in :mod:`junoview.notebook.classify`.
"""

from __future__ import annotations

import html
import re

_DIRECTIVE_RE = re.compile(r"^\s*#\|\s*([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*$")
#: ...and any line of it, which may go on with the value above it
_DIRECTIVE_MORE_RE = re.compile(r"^\s*#\|(\s*)(.*?)\s*$")

#: A caption as Quarto writes it. Its other options are for Quarto alone.
_QUARTO_CAPTIONS = ("fig-cap", "tbl-cap")

# the bracket shorthand: `#(t) My title`, a short key in brackets with no
# colon. Full names work in brackets too (`#(title) ...`), and `#()`
# continues the previous directive on a wrapped line.
_SHORT_RE = re.compile(r"^\s*#\(\s*([A-Za-z_]*)\s*\)\s*(.*?)\s*$")

_SHORT_KEYS = {
    "t": "title", "c": "caption", "s": "section", "ss": "subsection",
    "i": "id", "d": "depends", "g": "group", "o": "order",
}


def is_directive_line(line: str) -> bool:
    """True for either directive spelling — ``#| k: v`` or ``#(k) v``."""
    return bool(_DIRECTIVE_MORE_RE.match(line) or _SHORT_RE.match(line))


def _unquoted(value: str) -> str:
    """``"A title"`` without its quotes, which are YAML's and not its own."""
    q = value[:1]
    return (value[1:-1] if q in ("'", '"') and len(value) > 1
            and value.endswith(q) and q not in value[1:-1] else value)


#: The closing #s of `## Title ##` stand apart: the one in `## C#` is its own.
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")


# a raw HTML heading that opens a markdown cell, e.g.
# `<h1 style="color:cyan">Results</h1>` — attributes and inner markup are
# allowed and it may span several lines. Notebooks that style their headers
# with inline HTML are common, and these must register as headings too.
_HTML_HEADING_RE = re.compile(
    r"^<h([1-6])\b[^>]*>(.*?)</h\1\s*>", re.IGNORECASE | re.DOTALL)


#: ...and a title with a line of `=` or `-` under it, unless what is over
#: the line is a list, a quote, a table, code or HTML
_UNDERLINED_RE = re.compile(
    r"^(?!(?:[-*+>|]|\d+[.)])\s|[<|]|```|~~~|(?:[-*_][ \t]*){3,}\n)"
    r"(\S.*)\n {0,3}(=+|-{2,})[ \t]*(?:\n|$)")


_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


_TAG_RE = re.compile(r"<[^>]+>")


#: `<a id="methods"></a>`, or Jupyter Book's `(methods)=` on a line of its
#: own: a place a link goes to, with nothing to see
_ANCHOR_RE = re.compile(
    r"<a\s+(?:id|name)\s*=\s*[\"']?([^\"'\s>]+)[\"']?\s*(?:/>|>\s*</a\s*>)"
    r"|^\(([\w:.-]+)\)=[ \t]*$", re.IGNORECASE | re.MULTILINE)


def anchors_in(text: str) -> tuple[list[str], str]:
    """The names of the bare anchors in ``text``, and it without them."""
    return ([a or b for a, b in _ANCHOR_RE.findall(text)],
            _ANCHOR_RE.sub("", text))


#: a cell whose first words stand four columns in, which makes them code
_CODE_FIRST_RE = re.compile(r"(?:[ \t]*\n)*((?: {4}| {0,3}\t)[ \t]*\S)")


def cell_words(source: str) -> str:
    """A Markdown cell's source without the blank lines round it. Code
    that opens it keeps its indent, which is what makes it code."""
    code = _CODE_FIRST_RE.match(source)
    return source[code.start(1):].rstrip() if code else source.strip()


def _lead_heading(source: str) -> tuple[int, str, str] | None:
    """Detect a heading at the very start of a markdown cell — a Markdown ATX
    heading (`## Title`), a line with `===` or `---` under it, or a raw HTML
    heading (`<h2 ...>Title</h2>`). Returns (level, plain_title,
    rest_after_heading), or None when the cell does not open with a
    heading."""
    stripped = cell_words(source)
    lead = _ANCHOR_RE.match(stripped) or _COMMENT_RE.match(stripped)
    while lead:                # an anchor or a comment above its heading
        stripped = stripped[lead.end():].strip()
        lead = _ANCHOR_RE.match(stripped) or _COMMENT_RE.match(stripped)
    if not stripped:
        return None
    first = stripped.splitlines()[0]
    m = HEADING_RE.match(first)
    if m:
        rest = "\n".join(stripped.splitlines()[1:]).strip()
        return len(m.group(1)), m.group(2).strip(), rest
    m = _UNDERLINED_RE.match(stripped)
    if m:
        return (1 if m.group(2)[0] == "=" else 2, m.group(1).strip(),
                stripped[m.end():].strip())
    m = _HTML_HEADING_RE.match(stripped)
    if m:
        text = html.unescape(_TAG_RE.sub("", m.group(2))).strip()
        if text:
            return int(m.group(1)), text, stripped[m.end():].strip()
    return None


# display types we understand; anything else falls back to "code"
_DISPLAY_TYPES = {
    "figure", "dataset", "transform", "diagnostic",
    "metric", "text", "code", "hidden",
}


def split_directives(source: str) -> tuple[dict[str, str], str]:
    """Pull the leading directive block off a code cell.

    Two spellings, freely mixed: ``#| key: value`` and the shorthand
    ``#(k) value`` (t/c/s/ss/i/d/g/o, or any full name). Returns
    (directives, remaining_source). Directives may be preceded by blank
    lines; the block ends at the first non-directive, non-blank line.

    Continuation: ``#()`` extends the previous directive with a space (a
    wrapped sentence), while repeating ``caption`` / ``title`` joins with
    a newline / a space (a deliberate new line vs a long title). Other
    repeated keys keep last-wins.

    Quarto's options are written the same way, as YAML that may go on over
    several lines: its caption is the card's when the cell has no other.
    """
    lines = source.splitlines()
    directives: dict[str, str] = {}
    last_key = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        key: str | None = None
        value = ""
        more = _DIRECTIVE_MORE_RE.match(line) if last_key else None
        m = _DIRECTIVE_RE.match(line)
        if more and (not m or (last_key in _QUARTO_CAPTIONS
                               and len(more.group(1)) > 1)):
            # the next line of a caption in YAML, or the next of a list
            words = re.sub(r"^-\s+", "", more.group(2))
            if last_key in _QUARTO_CAPTIONS and words:
                apart = " " if words == more.group(2) else "\n"
                directives[last_key] = apart.join(
                    (directives[last_key].strip("|>-+"),
                     _unquoted(words))).strip()
            i += 1
            continue
        if m:
            key, value = m.group(1).lower(), m.group(2)
        else:
            m2 = _SHORT_RE.match(line)
            if m2:
                short = m2.group(1).lower()
                value = m2.group(2)
                key = _SHORT_KEYS.get(short, short)   # "" stays ""
        if key is None:
            break
        if key in ("title", "caption", *_QUARTO_CAPTIONS):
            value = _unquoted(value)
        if key == "":                       # `#()` — continue previous
            if last_key and value:
                directives[last_key] = (
                    directives.get(last_key, "") + " " + value).strip()
            i += 1
            continue
        if key in directives and key in ("caption", "title"):
            joiner = "\n" if key == "caption" else " "
            directives[key] = directives[key] + joiner + value
        else:
            directives[key] = value
        last_key = key
        i += 1
    if "caption" not in directives:
        caption = next((directives[k] for k in _QUARTO_CAPTIONS
                        if directives.get(k)), "")
        if caption:
            directives["caption"] = caption
    remaining = "\n".join(lines[i:]).strip("\n")
    return directives, remaining
