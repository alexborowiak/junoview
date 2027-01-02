"""Turning stored cell outputs into renderable pieces.

This is a static renderer: it reads the outputs already saved in an executed
notebook and never runs a kernel. The work here is recognising what each output
actually is -- an image, an xarray repr, a DataFrame, an interactive plot,
plain stdout -- and defusing anything unsafe before it reaches the page.
"""

from __future__ import annotations

import base64
import contextlib
import contextvars
import hashlib
import html
import html.parser
import itertools
import json
import re
from dataclasses import dataclass
from typing import Any
from xml.parsers import expat

#: colours, cursor moves and line clearing, and a terminal's own links
_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|"
                      r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")


def _strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


#: what goes back along a line that is being printed: a carriage return, on
#: its own or with the line cleared, and a backspace
_LINE_BACK_RE = re.compile(r"(\x1b\[2K\r|\r(?:\x1b\[[02]?K)?|\x08)")


def _printed(text: str) -> str:
    """Printed text as a terminal leaves it, less its colours: what follows
    a carriage return is written over the start of its line, and a
    backspace takes out what is before it, as in Jupyter. So a progress bar
    is the one line it ended as and not one for every step."""
    if "\r" not in text and "\x08" not in text:
        return _strip_ansi(text)
    lines = []
    for line in text.replace("\r\n", "\n").split("\n"):
        shown: list[str] = []
        at = 0
        parts = _LINE_BACK_RE.split(line)
        for i, part in enumerate(parts):
            if i % 2 == 0:
                words = _strip_ansi(part)
                shown[at:at + len(words)] = words
                at += len(words)
            elif part == "\x08":
                if at == len(shown):
                    del shown[at - 1:]
                at = max(0, at - 1)
            else:
                at = 0
                if "K" in part:
                    shown = []
        whole = "".join(shown)
        lines.append(whole.rstrip() if len(parts) > 1 else whole)
    return "\n".join(lines)


# ---- The colours a program prints in ----
# Classes that core.css mixes with the text's own colour, so that they read
# on a light page, a dark one and a slide. Black and white are the text's
# own colour: on one of the two pages each would be no colour at all.

#: what says how the words after it look
_SGR_RE = re.compile(r"\x1b\[([0-9;:]*)m")
_PRINT_PART_RE = re.compile(
    rf"({_SGR_RE.pattern.replace('(', '(?:')}|{_LINE_BACK_RE.pattern[1:-1]})")
_ANSI_NAMES = ("", "red", "green", "yellow", "blue", "magenta", "cyan", "")
#: what each code turns on, and what turns it off
_ANSI_ON = {1: "bold", 3: "italic", 4: "underline", 7: "inverse",
            9: "strike"}
_ANSI_OFF = {21: "bold", 22: "bold", 23: "italic", 24: "underline",
             27: "inverse", 29: "strike"}


def _ansi_colour(codes: list[int]) -> str:
    """The colour a 38 or a 48 goes on to name, as a name or as #rrggbb.
    Its numbers are taken off the front of ``codes``."""
    kind = codes.pop(0) if codes else 0
    if kind == 2:
        rgb, codes[:3] = codes[:3], []
        return ("#" + "".join(f"{min(v, 255):02x}" for v in rgb)
                if len(rgb) == 3 else "")
    n = min(codes.pop(0), 255) if kind == 5 and codes else 0
    if n < 16:
        return "grey" if n == 8 else _ANSI_NAMES[n % 8]
    if n > 231:
        return "#" + f"{8 + 10 * (n - 232):02x}" * 3
    return "#" + "".join(f"{v and 55 + 40 * v:02x}" for v in (
        (n - 16) // 36, (n - 16) // 6 % 6, (n - 16) % 6))


class _Pen:
    """How the words being printed look: one colour, one behind them, and
    bold and its like."""

    fg = bg = ""

    def __init__(self) -> None:
        self.marks: set[str] = set()

    def told(self, said: str) -> None:
        # (no code is as long as int() refuses)
        codes = [int(v[:9] or 0) for v in re.split("[;:]", said)]
        while codes:
            n = codes.pop(0)
            if n == 0:
                self.fg = self.bg = ""
                self.marks.clear()
            elif n in _ANSI_ON:
                self.marks.add(_ANSI_ON[n])
            elif n in _ANSI_OFF:
                self.marks.discard(_ANSI_OFF[n])
            elif n == 38:
                self.fg = _ansi_colour(codes)
            elif n == 48:
                self.bg = _ansi_colour(codes)
            elif n == 39:
                self.fg = ""
            elif n == 49:
                self.bg = ""
            elif n // 10 in (3, 9) and n % 10 < 8:
                self.fg = "grey" if n == 90 else _ANSI_NAMES[n % 10]
            elif n // 10 in (4, 10) and n % 10 < 8:
                self.bg = _ANSI_NAMES[n % 10] or "grey"

    def says(self) -> str:
        """The attributes of a <span> in it, or nothing for plain words."""
        names, own = [], ""
        for v, what in ((self.fg, "fg"), (self.bg, "bg")):
            if v.startswith("#"):
                names.append(f"ansi-{what}")
                own += f"--ansi-{what}:{v};"
            elif v:
                names.append(f"ansi-{v}" + ("-bg" if what == "bg" else ""))
        names += [f"ansi-{m}" for m in sorted(self.marks)]
        return ((f' class="{" ".join(names)}"' if names else "")
                + (f' style="{own}"' if own else ""))


def _coloured(text: str) -> str:
    """What :func:`_printed` gives, as HTML in the colours it has."""
    if not _SGR_RE.search(text):
        return html.escape(_printed(text))
    pen, how = _Pen(), ""
    lines = []
    for line in text.replace("\r\n", "\n").split("\n"):
        # each thing shown, and how it looks: whole runs of words, or one
        # character each on a line that goes back over itself
        shown: list[tuple[str, str]] = []
        parts = _PRINT_PART_RE.split(line)
        back = any(_LINE_BACK_RE.fullmatch(p) for p in parts[1::2])
        at = 0
        for i, part in enumerate(parts):
            if i % 2 == 0:
                words = _strip_ansi(part)
                run = [(ch, how) for ch in words] if back else [(words, how)]
                shown[at:at + len(run)] = run
                at += len(run)
            elif m := _SGR_RE.fullmatch(part):
                pen.told(m.group(1))
                how = pen.says()
            elif part == "\x08":
                if at == len(shown):
                    del shown[at - 1:]
                at = max(0, at - 1)
            else:
                at = 0
                if "K" in part:
                    shown = []
        while back and shown and shown[-1][0].isspace():
            shown.pop()
        for look, same in itertools.groupby(shown, key=lambda v: v[1]):
            words = html.escape("".join(w for w, _ in same))
            lines.append(f"<span{look}>{words}</span>"
                         if look and words else words)
        lines.append("\n")
    return "".join(lines[:-1])


#: LaTeX that MathJax can draw: a formula in its own marks, or one of the
#: environments that are maths. A tabular is not, and stays as text.
_TEX_MATH_RE = re.compile(
    r"\s*(?:\$|\\\(|\\\[|\\begin\{(?:equation|align|gather|multline|eqnarray|"
    r"split|math|displaymath)\*?\})")

#: Picture formats a browser draws that need no more said than their name.
_IMAGE_MIMES = ("image/jpeg", "image/webp", "image/avif", "image/bmp")


def as_text(value: Any) -> str:
    """A string of the notebook, or the list of its lines, as one. What is
    neither says nothing: a damaged part is left out, and the rest of the
    notebook is shown."""
    if isinstance(value, list):
        try:
            return "".join(value)
        except TypeError:
            return "".join(v for v in value if isinstance(v, str))
    return value if isinstance(value, str) else ""


def as_dict(value: Any) -> dict:
    """An object of the notebook, and an empty one for what is none."""
    return value if isinstance(value, dict) else {}


def as_dicts(value: Any) -> list[dict]:
    """A list of the notebook's objects. What is none is an empty one in
    its place: a cell is told by where it stands."""
    return [as_dict(v) for v in value] if isinstance(value, list) else []


#: xarray's own marks: the classes of its HTML, or its repr in a <pre>
_XR_CLASS_RE = re.compile(r"""class\s*=\s*["']?[^"'<>]*\bxr-""", re.I)
_XR_REPR_RE = re.compile(r"(?:&lt;|<)xarray\.\w+", re.I)


_DF_RE = re.compile(
    r"""class="dataframe"|class='dataframe'|<table class = "data-frame""")


def _looks_like_dataframe(htmltext: str) -> bool:
    """By the class pandas and R give their tables, or Julia's."""
    return bool(_DF_RE.search(htmltext))


def _looks_like_xarray(htmltext: str) -> bool:
    """...and not a table with the word in one of its cells."""
    return bool(_XR_CLASS_RE.search(htmltext)
                or (_XR_REPR_RE.search(htmltext)
                    and not _looks_like_dataframe(htmltext)))


@dataclass
class RenderedOutput:
    kind: str          # "image"|"video"|"plotly"|"xarray"|"html"|"text"|"error"
    payload: str       # html fragment ready to drop in
    has_image: bool = False
    has_xarray: bool = False
    has_interactive: bool = False   # embeds live JS (plotly/bokeh/vega/…)
    ot: str = "print"  # output-type slug for the Output-types filter
    pt: str = ""       # plot-type slug (matplotlib/plotly/bokeh/…) — set on
    key: str = ""      # stable per-page id ("c<cell>o<n>") stamped into the
    #                    payload as data-jvout — the raw view's placeholders
    #                    point at the card copy by this key (items.render_raw)
    unseen: bool = False   # a script the outputs after it need, with nothing
    #                        to look at: its cell has no output to show


_B64_STRIP_RE = re.compile(r"[^A-Za-z0-9+/=]")


def _b64(v) -> str:
    """A notebook base64 payload may be a str or a list of str lines. Restrict
    to the base64 alphabet so a crafted (non-base64) value cannot break out of
    the surrounding src="data:...;base64,{b64}" attribute (XSS)."""
    return _B64_STRIP_RE.sub("", as_text(v))


# any embedded <script> in a cell output (never in a markdown note) is
# neutralised at build time and re-run on the client so interactive plots
# (plotly / bokeh / vega / folium) work in every runtime. The notebook was
# executed to produce this output, so its own <script> is treated as trusted
# — exactly as nbconvert/JupyterLab do.
_SCRIPT_OPEN_RE = re.compile(r"<script\b([^>]*)>", re.I)


_TYPE_ATTR_RE = re.compile(r"""\s*type\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""", re.I)

#: a script's type when a browser runs it: none, or one of JavaScript's.
#: Any other names data the script beside it reads (application/json).
_JS_TYPE_RE = re.compile(
    r"(?:(?:text|application)/(?:x-)?(?:java|ecma)script\b.*|module|"
    r"importmap|)$", re.I)


def _defuse_scripts(fragment: str) -> tuple[str, bool]:
    """Rewrite <script ...> to an inert type the browser won't auto-run.
    Returns (html, had_script). The client re-activates them on mount, a
    module as a module. A block of data runs nowhere and stays as it is."""
    had = False

    def repl(m: re.Match) -> str:
        nonlocal had
        had = True
        said = _TYPE_ATTR_RE.search(m.group(1))
        kind = said.group(1).strip("\"'").strip().lower() if said else ""
        if not _JS_TYPE_RE.match(kind):
            return m.group(0)
        attrs = _TYPE_ATTR_RE.sub("", m.group(1))
        if kind in ("module", "importmap"):
            attrs += f' data-jvtype="{kind}"'
        return f'<script type="text/plotline-embed"{attrs}>'

    return _SCRIPT_OPEN_RE.sub(repl, fragment), had


# ---- Notebooks from other sources: scripts wait ----
# A notebook opened from an address, from GitHub or by dropping it in is
# rendered under held_outputs(). An output with its own <script> or <iframe>
# (Plotly as HTML, Bokeh, Altair, Folium, an animation, a video frame) is
# shown as _inert renders it, with a note that its script has not run, and
# its HTML waits in a <template>, which nothing runs or loads. app.js asks
# once per notebook (by Document.held) and puts the HTML in place on a yes.

_HELD: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "jv_held_outputs", default=False)

#: what a held figure says, in the place of the figure
HELD_SAYS = "This figure’s script has not run."


@contextlib.contextmanager
def held_outputs():
    """Render the outputs of whatever is parsed inside as held."""
    token = _HELD.set(True)
    try:
        yield
    finally:
        _HELD.reset(token)


def held_key(data: bytes | str) -> str:
    """The key a notebook with no address of its own is remembered by."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _held(lib: str, htmltext: str, live: str) -> str:
    still, css = _styled_inside(_inert(htmltext))
    return (f'<div class="rich ot-result plotframe jv-held" data-pt="{lib}">'
            f'<p class="jv-held-says">{html.escape(HELD_SAYS)}</p>'
            f'<div class="jv-still"{css}>{still}</div>'
            f'<template class="jv-live">{live}</template></div>')


# ---- Output that is shown, not run ----
# Tables, a Dataset's repr, pictures and a library's styled summary have no
# reason to run code in the page. Outputs with their own <script> or
# <iframe>, the live embeds above, do not come this way.

#: elements that run code, bring in another page (or this one's addresses),
#: or load this page again (a form, whose fields and buttons stay)
_ACTIVE_TAGS = frozenset({
    "script", "iframe", "frame", "frameset", "object", "embed", "applet",
    "portal", "fencedframe", "base", "meta", "form"})

#: a button's own way to a form: one of the page's, by its id
_FORM_ATTRS = frozenset({"form", "formaction"})

#: ...and the ones whose content goes with them
_DROP_CONTENT = frozenset({"script", "iframe", "noscript", "xmp", "noembed",
                           "noframes"})

_LIVE_TAG_RE = re.compile(r"<(?:script|iframe)\b", re.I)

_NAME = r"""[^\s"'<>/=]+"""

_VALUE = r""""[^"<]*"|'[^'<]*'|[^\s"'=<>`]+"""

_ATTR_RE = re.compile(rf"({_NAME})(?:\s*=\s*({_VALUE}))?")

# Markup nobody can read two ways: a comment, a declaration, an end tag, or a
# start tag whose attributes are apart and whose quotes are closed, with no
# "<" inside any of them.
_MARKUP_RE = re.compile(
    r"<!--[^<]*?-->|<(?!!--)[!?][^<>]*>|</[a-zA-Z][\w:.-]*\s*>|"
    r"<([a-zA-Z][\w:.-]*)"
    rf"((?:\s[\s/]*{_NAME}(?:\s*=\s*(?:{_VALUE}))?)*)\s*/?>")

_TAG_RE = re.compile(r"[a-z][a-z0-9:._-]*")

_JS_URL_RE = re.compile("|".join(
    r"[\x00-\x20]*".join(word) for word in ("javascript:", "vbscript:")),
    re.I)

# the cheap question, asked of the whole text first: most outputs have none
# of it and are not looked at further
_SUSPECT_RE = re.compile(
    rf"<(?:{'|'.join(sorted(_ACTIVE_TAGS))})\b"
    r"""|[\s"'/](?:on\w+|form(?:action)?)\s*="""
    r"""|<use\b[^<>]*?href\s*=\s*["']?\s*[^"'#\s<>]""", re.I)

_FILE_URL_RE = re.compile(r"data:(application/pdf|image/(png|jpe?g|gif|webp))"
                          r"[;,]", re.I)


def _attr_ok(tag: str, name: str, value: str) -> bool:
    """Whether an attribute cannot run anything: no event handler, no
    ``javascript:`` address, no form of the page's, and an SVG ``<use>`` of
    this page's own."""
    if (name.startswith("on") or name in _FORM_ATTRS
            or _JS_URL_RE.search(value)):
        return False
    return not (tag == "use" and name.rsplit(":", 1)[-1] == "href"
                and not value.strip().startswith("#"))


def _tag_ok(tag: str, attrs: list[tuple[str, str]]) -> bool:
    """...and an element. A whole document's ``<meta charset>`` says nothing
    to do, and a PDF or a picture held in the output itself, shown by
    ``<embed>`` or ``<object>``, is no other page."""
    if tag == "meta":
        return not any(k == "http-equiv" for k, _ in attrs)
    if tag in ("embed", "object"):
        srcs = [v for k, v in attrs if k in ("src", "data")]
        return bool(srcs) and all(_FILE_URL_RE.match(v) for v in srcs)
    return tag not in _ACTIVE_TAGS


def _is_inert(fragment: str) -> bool:
    """Whether HTML can be put in the page as it is: every ``<`` in it is
    markup read one way only, and none of it runs anything."""
    if "<" in _MARKUP_RE.sub("", fragment):
        return False
    plain = html.unescape(fragment) if "&" in fragment else fragment
    if not (_SUSPECT_RE.search(fragment) or _JS_URL_RE.search(plain)):
        return True
    for m in _MARKUP_RE.finditer(fragment):
        tag = (m.group(1) or "").lower()
        attrs = [(a.group(1).lower(),
                  html.unescape((a.group(2) or "").strip("\"'")))
                 for a in _ATTR_RE.finditer(m.group(2) or "")]
        if tag and not (_tag_ok(tag, attrs)
                        and all(_attr_ok(tag, k, v) for k, v in attrs)):
            return False
    return True


class _Quieter(html.parser.HTMLParser):
    """HTML written out again without what runs: handlers, ``javascript:``
    addresses, scripts, embeds. Everything else is kept, its attributes
    quoted and its text escaped, so nothing is left to be read two ways."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0              # elements open that go with their content
        self.objects = 0           # <object>s kept and open
        self.css = False           # in a <style>

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]],
                        closed: bool = False) -> None:
        if tag in _DROP_CONTENT:
            self.skip += not closed
            return
        pairs = [(k, v or "") for k, v in attrs if re.fullmatch(_NAME, k)]
        if (self.skip or not _TAG_RE.fullmatch(tag)
                or not _tag_ok(tag, pairs)):
            return
        kept = "".join(f' {k}="{html.escape(v)}"' for k, v in pairs
                       if _attr_ok(tag, k, v))
        if tag == "style":         # <style/> opens one all the same
            self.css = not closed
            self.out.append(f"<style{kept}>" + ("</style>" if closed else ""))
        else:
            self.objects += tag == "object"
            self.out.append(f"<{tag}{kept}{'/' if closed else ''}>")

    def handle_startendtag(self, tag: str,
                           attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs, True)

    def handle_endtag(self, tag: str) -> None:
        if tag in _DROP_CONTENT:
            self.skip = max(0, self.skip - 1)
        elif tag == "object" and self.objects and not self.skip:
            self.objects -= 1
            self.out.append("</object>")
        elif (not self.skip and tag not in _ACTIVE_TAGS
                and _TAG_RE.fullmatch(tag)):
            self.css = self.css and tag != "style"
            self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.skip:
            return
        if self.css:               # raw text: no entities, so no "<" at all
            self.out.append(re.sub(r"<!--|-->|<!\[CDATA\[|\]\]>", "", data)
                            .replace("<", "\\3c "))
        else:
            self.out.append(html.escape(data, quote=False))

    def text(self, fragment: str) -> str:
        self.feed(fragment)
        self.close()
        if self.css:
            self.out.append("</style>")
        return "".join(self.out)


def _inert(fragment: str) -> str:
    """Stored HTML (or SVG) as it goes into the page: byte for byte, when
    nothing in it runs -- which is every repr of pandas, xarray or dask and
    every picture of matplotlib -- and written out again without what does
    otherwise. What is written is asked the same question; markup that
    cannot be read is shown as the text it is."""
    if _is_inert(fragment):
        return fragment
    try:
        out = _Quieter().text(fragment)
    except AssertionError:         # an older Python's parser, on "<![odd["
        out = "<"
    return out if _is_inert(out) else html.escape(fragment)


# ---- An output's names and styles are its own ----
# Every output of every open notebook is in one page, where an id is the
# first element that has it and a <style> dresses whatever it names. Two
# figures drawn with Cairo (R, Julia) both call their letters glyph0-1, so
# the second would be spelt with the first one's. Matplotlib's letters, ticks
# and points are named parts as well, which a copy of the figure on a slide
# has to bring with it. And a course's stylesheet would dress the app. So such
# a picture is an <img>, as in JupyterLab, the rules of an output's <style>
# are made to hold inside the output, and a stylesheet it calls in from
# elsewhere, whose rules cannot be, is left out.

#: a picture with a stylesheet, or with a part used by its name
_SVG_NAMES_RE = re.compile(r"<style\b|url\(\s*[\"']?#|href\s*=\s*[\"']\s*#",
                           re.I)


def _svg_image(svg: str) -> str:
    """The <img> for a picture whose parts have names, or nothing for one
    that goes into the page as it is."""
    if not _SVG_NAMES_RE.search(svg) or not _is_inert(svg):
        return ""
    # (without the declaration, which may name the encoding it once had)
    data = re.sub(r"\A\s*<\?xml\b[^>]*>\s*", "", svg).rstrip().encode(
        "utf-8", "replace")
    first: list[str] = []
    parser = expat.ParserCreate(namespace_separator=" ")

    def opened(name: str, _attrs: dict[str, str]) -> None:
        first.append(name)
        parser.StartElementHandler = None

    parser.StartElementHandler = opened
    try:                           # (an <img> draws nothing but good XML)
        parser.Parse(data, True)
    except expat.ExpatError:
        return ""
    if first != ["http://www.w3.org/2000/svg svg"]:
        return ""
    b64 = base64.b64encode(data).decode("ascii")
    return ('<img loading="lazy" alt="figure output" '
            f'src="data:image/svg+xml;base64,{b64}">')


_STYLE_RE = re.compile(
    rf"(<style(?:\s[\s/]*{_NAME}(?:\s*=\s*(?:{_VALUE}))?)*\s*/?>)"
    r"(.*?)(</style\s*>|\Z)", re.I | re.S)
_SHEET_RE = re.compile(
    rf"<link(?:\s[\s/]*{_NAME}(?:\s*=\s*(?:{_VALUE}))?)*\s*/?>", re.I)
_ID_RE = re.compile(r"""\sid\s*=\s*["']?([^\s"'<>]+)""", re.I)

#: a stylesheet as a browser takes it apart: comments, quoted words (which
#: a new line ends), addresses, and what opens and closes a block
_CSS_PART_RE = re.compile(
    r"""/\*.*?(?:\*/|\Z)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|"""
    r"""url\(\s*(?!["'\s])(?:\\.|[^)\\])*\)?|\\.|[{};,()\[\]]|"""
    r"""[^{};,()\[\]\\"'/uU]+|.""", re.I | re.S)
#: an at-rule with rules in it. Any other's are not (@font-face)
_CSS_GROUP_RE = re.compile(r"\s*@(?:media|supports|layer|container)\b", re.I)
#: the page itself, which to an output is the output
_CSS_PAGE_RE = re.compile(
    r"\s*(?:(?:html|body|:root)(?![\w.#\[:-])\s*(>\s*)?)+", re.I)
#: what may be this output's alone: an id, and pandas's own class
_CSS_OWN_RE = re.compile(r"\s*(?:#([\w-]+)|\.dataframe(?![\w-]))")


def _css_inside(css: str, at: str, ids: set[str]) -> str:
    """A stylesheet whose rules hold inside ``at`` (a selector) and nowhere
    else. One for an id of the output's own (``ids``) does already."""
    def held(one: str) -> str:
        own = _CSS_OWN_RE.match(one)
        if not one.strip() or (own and (own[1] is None or own[1] in ids)):
            return one
        page = _CSS_PAGE_RE.match(one)
        if not page:
            return re.sub(r"(?=\S)", lambda _: at + " ", one, count=1)
        rest = one[page.end():]
        return f"{at} {'> ' if page[1] else ''}{rest}".rstrip()

    # (in a picture a stylesheet is read as markup first: it is made to say
    # the same both ways, with no entity and no "<")
    css = re.sub(r"<!--|-->|<!\[CDATA\[|\]\]>", "", css)
    for _ in range(5):
        if (plain := html.unescape(css)) == css:
            break
        css = plain
    else:                          # entities in entities: no stylesheet
        css = css.replace("&", "")
    css = re.sub(r"\r\n?|\f", "\n", css).replace("<", "\\3c ")
    out: list[str] = []
    said: list[str] = []           # what the next block is for
    firsts: list[str] = []         # ...and its selectors before the last
    deep = brackets = 0            # open blocks of a rule, and ( and [
    for part in _CSS_PART_RE.findall(css):
        if deep:
            out.append(part)
            deep += (part == "{") - (part == "}")
            continue
        if part.startswith("/*"):
            continue
        if part == "," and not brackets:
            firsts.append("".join(said))
            said = []
            continue
        if part not in "{};":
            said.append(part)
            brackets = max(0, brackets + (part in "([") - (part in ")]"))
            continue
        each = [*firsts, "".join(said)]
        head = ",".join(each)
        if part == "{" and not head.lstrip().startswith("@"):
            head = ",".join(map(held, each))
            deep = 1
        elif part == "{" and not _CSS_GROUP_RE.match(head):
            deep = 1
        if not head.lstrip().lower().startswith("@import"):
            out.append(head + part)
        said, firsts, brackets = [], [], 0
    return "".join(out)


def _styled_inside(markup: str) -> tuple[str, str]:
    """``markup`` with its stylesheets held inside the element it is put in,
    and the attribute that element needs for it (or none)."""
    markup = _SHEET_RE.sub("", markup)
    if not _STYLE_RE.search(markup):
        return markup, ""
    mark = hashlib.sha256(
        markup.encode("utf-8", "surrogatepass")).hexdigest()[:8]
    at = f'[data-jvcss="{mark}"]'
    ids = set(_ID_RE.findall(markup))
    held = _STYLE_RE.sub(
        lambda m: m[1] + _css_inside(m[2], at, ids) + m[3], markup)
    # (what is written is asked what _inert asks)
    if at in held and _is_inert(held):
        return held, f' data-jvcss="{mark}"'
    return markup, ""


_PLOT_MARKER_RE = re.compile(
    r"bk-root|bokehjs|plotly-graph-div|js-plotly-plot|vega-embed|vega-lite|"
    r"folium-map|leaflet-container|require\(|<script|<iframe", re.I)


def _looks_interactive(htmltext: str) -> bool:
    """True only on REAL embed machinery (scripts, iframes, library
    containers) — prose that merely mentions a library name must not turn
    a printed table into a 'figure'."""
    return bool(_PLOT_MARKER_RE.search(htmltext))


def _plot_lib(htmltext: str) -> str:
    """Which plotting library a live HTML embed comes from — the slug feeds
    the Plot-types filter ('widget' = some other interactive embed)."""
    low = htmltext.lower()
    if "bokeh" in low:
        return "bokeh"
    if "vega" in low or "altair" in low:
        return "vega"
    if "folium" in low or "leaflet" in low:
        return "folium"
    if "plotly" in low:
        return "plotly"
    return "widget"


_NUM_RE = re.compile(r"^[-+]?(\d[\d_]*\.?\d*|\.\d+)([eE][-+]?\d+)?j?$")


_COMPLEX_RE = re.compile(
    r"^\(?[-+]?(\d[\d_]*\.?\d*|\.\d+)([eE][-+]?\d+)?"
    r"[-+](\d[\d_]*\.?\d*|\.\d+)([eE][-+]?\d+)?j\)?$")


def _has_toplevel_colon(s: str) -> bool:
    """A ':' at the top level of the outer braces, ignoring string contents.
    Distinguishes a dict ({'a': 1}) from a set ({'12:00', '13:00'})."""
    quote = None
    esc = False
    depth = 0
    for ch in s:
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "[{(":
            depth += 1
        elif ch in "]})":
            depth -= 1
        elif ch == ":" and depth == 1:
            return True
    return False


def _repr_kind(text: str) -> str:
    """Guess the Python type of an execute_result repr, for the finer
    Output-types filter (numeric / string / list / dict / series / …). Only
    types actually seen are ever surfaced, so this can be as granular as it
    likes. Falls back to 'value' for anything unrecognised; 'print' for empty."""
    s = text.strip()
    if not s:
        return "print"
    c = s[0]
    if c == "<":                                   # <function …>, <Foo object …>
        if s.startswith(("<function", "<built-in function", "<built-in method",
                         "<bound method", "<lambda")):
            return "function"
        if s.startswith("<class "):
            return "class"
        if s.startswith("<module "):
            return "module"
        return "object"
    if c == "[":
        return "list"
    if c == "{":
        # {} is an empty dict; a set has no top-level ':' (quote-aware)
        return "dict" if (s == "{}" or _has_toplevel_colon(s)) else "set"
    if c == "(":
        # a full complex number reprs parenthesised, e.g. "(1+2j)"
        return "numeric" if _COMPLEX_RE.match(s) else "tuple"
    if c in "'\"" or s[:2] in ("b'", 'b"', "r'", 'r"', "f'", 'f"'):
        return "string"
    if s in ("True", "False"):
        return "bool"
    if s == "None":
        return "none"
    if s.lstrip("+-") in ("inf", "nan"):
        return "numeric"
    if _NUM_RE.match(s):
        return "numeric"
    if s.startswith(("array(", "tensor(", "np.", "matrix(")):
        return "array"
    if s.startswith(("defaultdict(", "OrderedDict(", "Counter(")):
        return "dict"
    if "\n" in s:                                  # multi-line reprs
        if re.search(r"\[\d+ rows? x \d+ columns?\]\s*$", s):
            return "dataframe"                      # pandas DataFrame text repr
        if re.search(r"(\n|, )dtype:\s*\S+\s*$", s):
            return "series"                         # pandas Series text repr
    return "value"


#: Bokeh's and HoloViews' JavaScript, which they store apart from the empty
#: box it draws in (the output before it): it loads their library, or draws
_JS_FIGURE_RE = re.compile(
    r"application/vnd\.(?:bokehjs|holoviews)_(load|exec)\.v\d+\+json")
#: ...and that box, or the banner their library's loading fills in
_JS_BOX_RE = re.compile(r"data-root-id=|\bbk-|\bBokehJS\b")


#: what is in an output's HTML and draws nothing
_BLANK_RE = re.compile(
    r"<(script|style|title)\b.*?</\1\s*>|<!--[^<]*?-->|"
    r"</?(?:!doctype|html|head|body|meta|link)\b[^<>]*>|\s+", re.I | re.S)


def _is_blank(htmltext: str) -> bool:
    """Whether an output's HTML is only that. It is read from its start and
    no further than the first thing that is not."""
    at = 0
    while m := _BLANK_RE.match(htmltext, at):
        at = m.end()
    return at == len(htmltext)


def _whole_outputs(outputs: list[dict]) -> list[dict]:
    """The outputs as Jupyter draws them, where one is stored in parts. The
    pieces of a stream that follow each other are one: a program that runs
    notebooks saves each print, and each step of a progress bar, apart. A
    Bokeh figure's script goes with its box."""
    whole: list[dict] = []
    for out in as_dicts(outputs):
        last = whole[-1] if whole else {}
        data = out.get("data")
        if out.get("output_type") == "stream":
            text = as_text(out.get("text", ""))
            if (last.get("output_type") == "stream"
                    and last.get("name") == out.get("name")):
                last["text"].append(text)
                continue
            out = {**out, "text": [text]}
        elif isinstance(data, dict) and "application/javascript" in data:
            does = next((m.group(1) for m in map(_JS_FIGURE_RE.fullmatch,
                                                 data) if m), "")
            if does:
                script = as_text(data["application/javascript"]).replace(
                    "</script", "<\\/script")
                drawn = as_text(data.get("text/html", ""))
                box = as_text(as_dict(last.get("data")).get("text/html"))
                if not drawn and _JS_BOX_RE.search(box) \
                        and does == last.get("jv_js", does):
                    drawn = box
                    whole.pop()
                if not _LIVE_TAG_RE.search(drawn):
                    drawn += f"<script>{script}</script>"
                out = {**out, "jv_js": does, "data": {"text/html": drawn}}
        whole.append(out)
    return whole


def render_outputs(outputs: list[dict],
                   key: str = "") -> list[RenderedOutput]:
    """Convert nbformat output dicts into ready-to-embed HTML fragments.

    ``key`` (e.g. ``"c12"`` for cell 12) stamps each fragment with a stable
    ``data-jvout="c12o0"`` attribute and sets ``RenderedOutput.key``. The raw
    view uses these to point at a card's copy of the same output instead of
    embedding a second multi-MB payload (see :func:`~junoview.render.items
    .render_raw`). Without ``key`` the fragments are unstamped, as before.
    """
    rendered: list[RenderedOutput] = []
    for out in _whole_outputs(outputs):
        otype = out.get("output_type")
        if otype == "stream":
            text = as_text(out.get("text", ""))
            if _printed(text).strip():
                # the error stream carries warnings and tracebacks a library
                # wrote, not what the cell printed
                ot = "warning" if out.get("name") == "stderr" else "print"
                rendered.append(RenderedOutput(
                    "text",
                    f'<pre class="stream ot-{ot}">{_coloured(text)}</pre>',
                    ot=ot))
        elif otype in ("execute_result", "display_data"):
            # (a kind with nothing stored under it is not there)
            data = {m: v for m, v in as_dict(out.get("data")).items()
                    if isinstance(v, (str, list, dict))}
            plotly_key = "application/vnd.plotly.v1+json"
            video_key = next((m for m in ("video/mp4", "video/webm",
                                          "video/ogg") if m in data), None)
            image_key = next((m for m in _IMAGE_MIMES if m in data), None)
            tex = as_text(data.get("text/latex", ""))
            if plotly_key in data:
                # an interactive Plotly figure — embed the spec; the client
                # lazily loads plotly.js and draws it
                spec = json.dumps(data[plotly_key], ensure_ascii=False)
                spec = html.escape(spec, quote=True).replace("</", "<\\/")
                rendered.append(RenderedOutput(
                    "plotly",
                    f'<div class="figframe plotframe" data-pt="plotly">'
                    f'<div class="plotly-embed" data-plotly="{spec}">'
                    f'</div></div>',
                    has_interactive=True, ot="result", pt="plotly"))
            elif video_key:
                b64 = _b64(data[video_key])
                rendered.append(RenderedOutput(
                    "video",
                    f'<div class="figframe" data-pt="video">'
                    f'<video class="vid-out" controls '
                    f'loop muted playsinline preload="metadata" '
                    f'src="data:{video_key};base64,{b64}"></video></div>',
                    has_image=True, ot="result", pt="video"))
            elif "image/png" in data:
                rendered.append(RenderedOutput(
                    "image",
                    f'<div class="figframe" data-pt="matplotlib">'
                    f'<img loading="lazy" alt="figure output" '
                    f'src="data:image/png;base64,{_b64(data["image/png"])}">'
                    f'</div>',
                    has_image=True, pt="matplotlib"))
            elif "image/gif" in data:
                rendered.append(RenderedOutput(
                    "image",
                    f'<div class="figframe" data-pt="animation">'
                    f'<img loading="lazy" '
                    f'alt="animation" class="gif-out" '
                    f'src="data:image/gif;base64,{_b64(data["image/gif"])}">'
                    f'</div>',
                    has_image=True, pt="animation"))
            elif image_key:
                rendered.append(RenderedOutput(
                    "image",
                    f'<div class="figframe" data-pt="matplotlib">'
                    f'<img loading="lazy" '
                    f'alt="figure output" '
                    f'src="data:{image_key};base64,{_b64(data[image_key])}">'
                    f'</div>',
                    has_image=True, pt="matplotlib"))
            elif "image/svg+xml" in data:
                # (a picture: JupyterLab draws one as an <img>, so what a
                # script in it would do is not seen there either)
                svg = as_text(data["image/svg+xml"])
                svg = _svg_image(svg) or _inert(svg)
                rendered.append(RenderedOutput(
                    "image",
                    f'<div class="figframe" data-pt="matplotlib">{svg}</div>',
                    has_image=True, pt="matplotlib"))
            elif "text/html" in data:
                htmltext = as_text(data["text/html"])
                if not htmltext.strip():
                    continue            # HTML(""): a box with nothing in it
                # an output with a script or a frame of its own is a live
                # embed, whatever else it holds or mentions (a plot titled
                # "xarray") -- but not Colab's tables, whose script only
                # draws buttons Colab itself answers
                embed = bool(_LIVE_TAG_RE.search(htmltext)
                             and "colab-df-" not in htmltext)
                blank = _is_blank(htmltext)
                if blank and not embed:
                    continue
                if _looks_like_xarray(htmltext) and not embed:
                    # jv-xr, not xr-wrap: xarray's repr ships its own
                    # <style> declaring `.xr-wrap{display:block !important}`,
                    # which would beat the Output-types filter's
                    # `.ot-off{display:none}` and keep a hidden Dataset
                    # visible.
                    rendered.append(RenderedOutput(
                        "xarray",
                        f'<div class="jv-xr ot-dataset">'
                        f'{_inert(htmltext)}</div>',
                        has_xarray=True, ot="dataset"))
                elif _looks_like_dataframe(htmltext) and not embed:
                    safe, css = _styled_inside(_inert(htmltext))
                    rendered.append(RenderedOutput(
                        "html",
                        f'<div class="rich ot-dataframe"{css}>{safe}</div>',
                        ot="dataframe"))
                else:
                    if embed:
                        safe, had = _defuse_scripts(htmltext)
                        css = ""
                    else:
                        safe, css = _styled_inside(_inert(htmltext))
                        had = False
                    live = had or _looks_interactive(htmltext)
                    if out.get("jv_js") == "load" or blank:
                        # a library's own script: no figure, but the ones
                        # after it need it. Alone it has nothing to show
                        lib = _plot_lib(htmltext)
                        drawn = (_held(lib, htmltext, safe) if _HELD.get()
                                 else f'<div class="rich ot-result">{safe}'
                                      "</div>")
                        if blank:
                            drawn = drawn.replace("<div", "<div hidden", 1)
                        rendered.append(RenderedOutput(
                            "html", drawn, ot="result", unseen=blank))
                    elif live:
                        # a live embed is a PLOT (bokeh/vega/folium/… — it
                        # joins the card's plot part and the Plot-types filter)
                        lib = _plot_lib(htmltext)
                        rendered.append(RenderedOutput(
                            "plotly",
                            _held(lib, htmltext, safe)
                            if embed and _HELD.get() else
                            f'<div class="rich ot-result plotframe" '
                            f'data-pt="{lib}"{css}>{safe}</div>',
                            has_interactive=True, ot="result", pt=lib))
                    else:
                        rendered.append(RenderedOutput(
                            "html",
                            f'<div class="rich ot-result"{css}>{safe}</div>',
                            ot="result"))
            elif as_text(data.get("text/markdown", "")).strip():
                # here, not at the top: render/ imports this module
                from ..render.markdown import md_to_html
                # (.rawmd: words on the page, drawn as a Markdown cell's are)
                rendered.append(RenderedOutput(
                    "html",
                    '<div class="rich rawmd ot-result">'
                    f'{md_to_html(as_text(data["text/markdown"]))}</div>',
                    ot="result"))
            elif _TEX_MATH_RE.match(tex):
                rendered.append(RenderedOutput(
                    "html",
                    '<div class="rich rawmd ot-result">'
                    f'{html.escape(tex)}</div>',
                    ot="result"))
            elif "application/json" in data:
                text = json.dumps(data["application/json"], indent=2,
                                  ensure_ascii=False)
                ot = _repr_kind(text)
                rendered.append(RenderedOutput(
                    "text",
                    f'<pre class="result ot-{ot}">{html.escape(text)}</pre>',
                    ot=ot))
            elif "application/javascript" in data:
                continue            # it runs in Jupyter, and shows nothing
            elif "text/plain" in data:
                said = as_text(data["text/plain"])
                text = _strip_ansi(said)
                if text.strip():
                    # classify the repr so the Output-types filter can offer
                    # numeric / string / list / dict / … not just "print"
                    ot = _repr_kind(text)
                    rendered.append(RenderedOutput(
                        "text",
                        f'<pre class="result ot-{ot}">{_coloured(said)}</pre>',
                        ot=ot))
        elif otype == "error":
            # one saved without its traceback still says what went wrong
            told = out.get("traceback")
            tb = ("\n".join(map(as_text, told)) if isinstance(told, list)
                  else as_text(told))
            if not _strip_ansi(tb):
                tb = (f"{as_text(out.get('ename'))}: "
                      f"{as_text(out.get('evalue'))}")
            tb = _coloured(tb)
            ansi = " ansi" if "<span" in tb else ""
            rendered.append(RenderedOutput(
                "error", f'<pre class="error ot-error{ansi}">{tb}</pre>',
                ot="error"))
    if key:
        # Every payload above opens with a tag this module builds, and
        # nothing before that tag's closing ">" can contain a raw ">" (base64
        # is alphabet-restricted, the plotly spec is html.escaped), so the
        # first ">" is a safe place to stamp the key attribute.
        for i, r in enumerate(rendered):
            r.key = f"{key}o{i}"
            gt = r.payload.index(">")
            r.payload = (f'{r.payload[:gt]} data-jvout="{r.key}"'
                         f'{r.payload[gt:]}')
    return rendered
