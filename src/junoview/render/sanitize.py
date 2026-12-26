"""An allow-list HTML sanitizer for untrusted notebook markup.

Rendered pages are shared, and a notebook can contain arbitrary HTML in a
markdown cell or a rich output. Only known-safe tags and attributes survive;
script-bearing content is dropped whole, and URLs are restricted to schemes
that cannot execute.
"""

from __future__ import annotations

import html.parser
import re

# Allowlist sanitizer: parse the fragment and re-emit only known-safe
# tags/attributes, so nothing is reconstructed from deletion. This is
# the safe approach — regex "strip the bad bits" sanitizers are
# defeated by split tags, unquoted attrs and encoded URLs.
_ALLOWED_TAGS = {
    "p", "br", "hr", "span", "div", "strong", "b", "em", "i", "u", "s",
    "del", "ins", "code", "pre", "blockquote", "h1", "h2", "h3", "h4",
    "h5", "h6", "ul", "ol", "li", "dl", "dt", "dd", "a", "img", "sub",
    "sup", "small", "mark", "abbr", "kbd", "samp", "var", "table",
    "thead", "tbody", "tfoot", "tr", "td", "th", "caption", "colgroup",
    "col", "figure", "figcaption",
}


_VOID_TAGS = {"br", "hr", "img", "col"}


# tags whose content is dropped, not just the tag
_DROP_CONTENT_TAGS = {"script", "style", "template", "noscript",
                      "title", "textarea", "iframe", "xmp"}


# tags a browser closes by itself when their parent closes (or the next
# sibling opens): never written out by the balancing below -- a stray
# </p> makes an empty paragraph where it lands
_SELF_ENDING_TAGS = {"p", "li", "dt", "dd", "tr", "td", "th", "thead",
                     "tbody", "tfoot", "colgroup"}


_URL_ATTRS = {"href", "src"}


_ALLOWED_ATTRS = {
    "class", "style", "title", "alt", "align", "width", "height",
    "colspan", "rowspan", "scope", "href", "src", "start", "type",
    "lang", "dir",
}


_STYLE_BAD_RE = re.compile(
    r"(javascript:|expression\s*\(|url\s*\()", re.I)


_URL_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")


def _url_ok(val: str) -> bool:
    # strip entities + all whitespace/control chars (browsers do before
    # resolving the scheme, so "javas\ncript:" must be caught)
    v = re.sub(r"[\x00-\x20]+", "", html.unescape(val))
    m = _URL_SCHEME_RE.match(v)
    if not m:
        return True                       # relative / fragment / query
    scheme = m.group(1).lower()
    # attachment: a picture the notebook holds itself (items.with_attachments)
    if scheme in ("http", "https", "mailto", "tel", "attachment"):
        return True
    return v.lower().startswith("data:image/")


class _HtmlSanitizer(html.parser.HTMLParser):
    """Output is balanced: each fragment closes what it opened. Jupyter draws
    each markdown cell on its own, so an unclosed `<b>` is bold to the end of
    its cell only. On a page of cells it would run to the page's end and
    every later card would be built inside it. An end tag closes whatever is
    still open inside it, one matching nothing is dropped (a stray </div>
    would close the card it sits in), and what is open at the end is closed
    there."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.open: list[str] = []

    def _close_to(self, i):
        for tag in reversed(self.open[i:]):
            if tag not in _SELF_ENDING_TAGS:
                self.out.append(f"</{tag}>")
        del self.open[i:]

    def _emit_open(self, tag, attrs, selfclose):
        kept = []
        for k, v in attrs:
            k = k.lower()
            if k in ("id", "name") and v and not re.search(r"\s", v):
                # where a link in the notebook goes; not an id of the
                # page's, which it could take from a control
                kept.append(f' data-jvid="{html.escape(v, quote=True)}"')
                continue
            if k not in _ALLOWED_ATTRS or k.startswith("on"):
                continue
            v = v or ""
            if k in _URL_ATTRS and not _url_ok(v):
                continue
            if k == "style" and _STYLE_BAD_RE.search(v):
                continue
            kept.append(f' {k}="{html.escape(v, quote=True)}"')
        slash = "/" if (selfclose or tag in _VOID_TAGS) else ""
        self.out.append(f"<{tag}{''.join(kept)}{slash}>")

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _DROP_CONTENT_TAGS:
            self.skip += 1
            return
        if self.skip or tag not in _ALLOWED_TAGS:
            return
        self._emit_open(tag, attrs, False)
        if tag not in _VOID_TAGS:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        if tag in _DROP_CONTENT_TAGS or self.skip or tag not in _ALLOWED_TAGS:
            return
        if tag in _VOID_TAGS:
            self._emit_open(tag, attrs, True)
            return
        # <div/> is an OPEN div to a browser, which ignores the slash
        self._emit_open(tag, attrs, False)
        self.out.append(f"</{tag}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _DROP_CONTENT_TAGS:
            if self.skip:
                self.skip -= 1
            return
        if self.skip or tag not in _ALLOWED_TAGS or tag in _VOID_TAGS:
            return
        if tag not in self.open:
            return
        i = len(self.open) - 1 - self.open[::-1].index(tag)
        self._close_to(i + 1)
        self.open.pop()
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data))


def sanitize_html(fragment: str) -> str:
    """Jupyter-style raw HTML in markdown, re-emitted from an allowlist
    of safe tags/attributes so no active content can survive, and
    balanced, so none of it reaches past the fragment."""
    s = _HtmlSanitizer()
    s.feed(fragment)
    s.close()
    s._close_to(0)
    return "".join(s.out)


# Keep the render subpackage's existing private spelling for its callers.
_sanitize_html = sanitize_html
