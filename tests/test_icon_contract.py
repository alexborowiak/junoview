"""The icon contract: one artwork table, consumed through three routes.

branding.py's _ICON_PATHS is the only place icon artwork lives. It
reaches every surface through exactly three routes (see the icon-set
comment in branding.py):

* templates carry ``<i data-ic="key"></i>`` tokens, expanded at build
  time by ``icons()``;
* render/items.py stamps finished markup through ``icon_svg`` (its
  local alias ``_ic``);
* the scripts read ``window.SemIcons`` / the widget's ``data.icons``
  through a per-file ``bic('key')`` accessor, or pass a declared icon key
  to a shared picker/menu row.

Three things can rot silently and this file makes them fail loudly:

1. A dead key: artwork drawn but never referenced. Every key must be
   consumed by one of the three routes.
2. An emoji creeping back: emoji render as tofu in this app's mono font,
   so every button emoji was replaced with the icon family.
   Chrome-generating sources must stay free of the banned codepoints,
   raw or entity-encoded.
3. A path that stops short: a browser reads path data up to the first
   command without all its numbers, draws that much and logs an error.
   Every command must have the numbers it takes.

A further convention: any template control whose visible content is only
an icon or glyph must carry an aria-label (title alone is a tooltip, not
a reliable name).
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from helpers_js import lift_fn
from junoview.branding import _ICON_PATHS, icon_svg

SRC = Path(__file__).resolve().parent.parent / "src" / "junoview"
ASSETS = SRC / "assets"

TEMPLATES = ["html/page.html", "html/shell.html", "html/deck.html",
             "html/help.html"]
SCRIPTS = ["js/app.js", "js/deck.js", "js/widget.js"]

# Every key declared pending has been wired, so there is no escape hatch:
# a drawn-but-unwired key is a failure.


def _read(rel: str, base: Path = ASSETS) -> str:
    """One asset's text. "js/deck.js" means the fragments of js/deck/
    joined the way the page joins them, so every check here can keep
    asking about "deck.js"."""
    if rel == "js/deck.js":
        from junoview import assets
        return assets.deck_js()
    return (base / rel).read_text(encoding="utf-8")


def _used_keys() -> set[str]:
    used: set[str] = set()
    for rel in TEMPLATES:
        used |= set(re.findall(r'<i data-ic="([a-z][a-z0-9-]*)"></i>',
                               _read(rel)))
        # the icon a ribbon group wears when it folds into one button
        used |= set(re.findall(r'data-fold-ic="([a-z][a-z0-9-]*)"',
                               _read(rel)))
    used |= set(re.findall(r'_ic\("([a-z][a-z0-9-]*)"\)',
                           _read("render/items.py", SRC)))
    for rel in SCRIPTS:
        script = _read(rel)
        used |= set(re.findall(r"bic\('([a-z][a-z0-9-]*)'\)", script))
        # A data-driven picker passes its declared icon to bic(info.ic), so
        # the consumer is deliberately dynamic rather than one literal call.
        used |= set(re.findall(r"\bic:'([a-z][a-z0-9-]*)'", script))
        # Shortcut rows do the same through row(..., icon, keys). Keep this
        # narrow to the worded keyboard rows so arbitrary string arguments
        # cannot accidentally make dead artwork look live.
        used |= set(re.findall(
            r",null,'([a-z][a-z0-9-]*)','(?:Ctrl\+[A-Z]|Del)'", script))
    return used


def test_every_icon_key_is_used_or_declared_pending():
    keys = set(_ICON_PATHS)
    used = _used_keys()

    # the extraction regexes must keep matching how icons are consumed —
    # an implausibly small haul means the patterns rotted, not the icons
    assert len(used) > 30, (
        f"only {len(used)} icon keys extracted — the consumption "
        "patterns (data-ic tokens / _ic(...) / bic(...)/picker icons) no longer "
        "match the sources")

    # a bic('typo') returns '' at runtime and nothing complains — this
    # is the check that catches a key no table carries
    unknown = used - keys
    assert not unknown, (
        f"icons referenced but not in _ICON_PATHS: {sorted(unknown)}")

    dead = keys - used
    assert not dead, (
        "icon artwork with no consumer (drawn but never referenced): "
        f"{sorted(dead)}")

    # ...and the delivery mechanism itself: the SemIcons script block
    # must be injected before the scripts that read it, or every bic()
    # icon silently renders as nothing
    page = _read("html/page.html")
    assert page.index("{icons_js}") < page.index("<script>{js}</script>"), (
        "page.html must inject {icons_js} before app.js runs")
    for rel in ("js/app.js", "js/deck.js"):
        assert "window.SemIcons" in _read(rel), (
            f"{rel} no longer reads window.SemIcons — bic() went stale")


def test_menu_and_pane_icons_keep_one_meaning():
    """Nearby actions must not borrow unrelated artwork merely because it
    points in roughly the right direction. The label on the duplicate
    action is part of that same visual vocabulary.
    """
    html = _read("html/deck.html")
    deck = _read("js/deck.js")

    dup = html[html.index('id="fmt-dup"'):]
    dup = dup[:dup.index("</button>")]
    assert 'data-ic="copy"' in dup and "Duplicate" in dup
    assert "> Copy" not in dup

    assert 'id="nse-prevs">\'+bic(\'prev\')' in deck
    assert 'id="nse-nexts">\'+bic(\'next\')' in deck
    assert 'id="rv-dl">\'+bic(\'markdown\')' in deck

    menu = lift_fn(deck, "cmArrangeRows")
    assert "['pos','Lock position'," in menu
    assert "'The object can still be selected and changed','pin']" in menu
    assert "c.row('Show only to me','',function(){setPrivSel(!priv);},\n" \
        "      'You see the object while presenting and the audience does not','eye')" \
        in lift_fn(deck, "cmMoreRows")

    sec_i = deck.index("function secRow(r){")
    sec = deck[sec_i:deck.index("\n  function ", sec_i + 20)]
    # a presentation's heading renames; it does not remove its divider
    # (a merge into the one above, in one click)
    assert "[[bic('pen'),function(){renameSection(r.id);}," in sec
    assert "bic('minus')" not in sec
    assert "b.setAttribute('aria-label',p[2]);" in sec

    film = lift_fn(deck, "openFilmMenu") + lift_fn(deck, "filmRunMenu")
    assert "Remove the divider" not in film
    # what deletes has the bin
    assert "},null,'trash');" in film and "},null,'exit');" not in film


# The codepoints banned from button-generating sources: the whole emoji
# block, the watch/hourglass pair and the gear (all render as tofu in the
# mono font), plus two one-off glyphs the icon family replaced (plot-trace
# and full-screen). Geometric glyphs the ribbon still wears are not banned.
_BANNED = [(0x1F300, 0x1FAFF), (0x231A, 0x231B), (0x2699, 0x2699),
           (0x26AF, 0x26AF), (0x26F6, 0x26F6)]

# Every deliberate leftover has been replaced: Rulers wears
# data-ic="rulers" and the help overlay describes the icons the buttons
# actually wear. Nothing is allowed through.
_ALLOWED: set[tuple[str, int]] = set()


def _banned(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in _BANNED)


def test_no_swept_emoji_left_in_chrome_sources():
    offenders: list[str] = []
    files = ([(rel, _read(rel)) for rel in TEMPLATES + SCRIPTS]
             + [("render/items.py", _read("render/items.py", SRC))])
    for rel, text in files:
        for i, line in enumerate(text.splitlines(), 1):
            hits: set[int] = set()
            # raw characters
            hits |= {ord(c) for c in line if _banned(ord(c))}
            # HTML entities, decimal and hex
            for m in re.finditer(r'&#(x[0-9a-fA-F]+|\d+);', line):
                v = m.group(1)
                cp = int(v[1:], 16) if v[0] in "xX" else int(v)
                if _banned(cp):
                    hits.add(cp)
            # JS \uXXXX escapes (the emoji block needs surrogate pairs,
            # but the BMP offenders — ⌚ ⚙ ⚯ ⛶ — fit in one escape)
            for m in re.finditer(r'\\u([0-9a-fA-F]{4})', line):
                cp = int(m.group(1), 16)
                if _banned(cp):
                    hits.add(cp)
            # ...and surrogate-pair escapes: \ud83c-\ud83e lead every
            # emoji-plane character, so their presence at all is a hit
            if re.search(r'\\ud83[c-eC-E]', line):
                hits.add(0x1F300)
            for cp in hits:
                if (rel, cp) not in _ALLOWED:
                    offenders.append(f"{rel}:{i} U+{cp:04X}")
    assert not offenders, (
        "swept emoji/glyph codepoints crept back into chrome sources "
        "(use an _ICON_PATHS icon, or plain words in prose/titles): "
        + "; ".join(offenders))


# How many numbers each path command takes at a time. It goes round again
# while more follow, so what a command is given must come to whole sets.
_PATH_TAKES = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4,
               "t": 2, "a": 7, "z": 0}
# A sign or a second point starts the next number: "3.8.3 5-2" is four.
# An arc's fourth and fifth are flags, one digit each: "0 011-1" is five.
_NUMBER = re.compile(r"\s*[-+]?(?:\d*\.\d+|\d+)\s*,?")
_FLAG = re.compile(r"\s*[01]\s*,?")


def _path_faults(d: str) -> list[str]:
    """What would stop a browser part-way through path data ``d``."""
    faults: list[str] = []
    if not re.match(r"\s*[Mm]", d):
        faults.append(f"{d!r} does not start with M")
    for cmd, args in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        takes = _PATH_TAKES.get(cmd.lower())
        n = at = 0
        while takes and (m := (_FLAG if cmd in "Aa" and n % 7 in (3, 4)
                               else _NUMBER).match(args, at)):
            n, at = n + 1, m.end()
        if takes is None:
            faults.append(f"{cmd!r} is not a path command")
        elif args[at:].strip():
            faults.append(f"{cmd + args!r} cannot be read from {args[at:]!r}")
        elif takes and (not n or n % takes):
            faults.append(f"{cmd + args!r} has {n} numbers, and {cmd} takes "
                          f"{takes} at a time")
    return faults


def test_every_icon_path_is_drawn_whole():
    faults = [f"{key}: {fault}" for key in _ICON_PATHS
              for path in ElementTree.fromstring(icon_svg(key)).iter("path")
              for fault in _path_faults(path.get("d", ""))]
    assert not faults, (
        "icon path data a browser stops reading part-way (it leaves out the "
        "rest and logs an error on every page): " + "; ".join(faults))


def test_the_path_check_counts_as_a_browser_does():
    for whole in ("M4 8c1 2 3 4 5 6s3.8.3 5-2l-1.9-2Z",
                  "m1,2 3,4h5 6",         # sets that share one command
                  "M8 3a5 5 0 011-1z"):   # flags that run into a number
        assert _path_faults(whole) == [], whole
    for short in ("M4 8c1 2 3 4 5 6 3.8.3 5-2l-1.9-2Z",   # four over
                  "M4 8lZ", "M4 8Z1 2", "M4 8a5 5 0 0 1 12",
                  "M4 8h2.", "M4 8b2", "4 8h2", ""):
        assert _path_faults(short), short


# Template controls whose text is EMPTY in the markup because JS writes
# their (worded) label at runtime — each names its labelling site. They
# are the only excuse for a wordless control without an aria-label.
_JS_LABELED = {
    ("html/deck.html", "qat-name"),     # syncQatName: presentation name
    ("html/deck.html", "qat-proj"),     # projNameSync: the project's name
    ("html/deck.html", "qat-auto"),     # renderAutosaveItem: "Autosave on"
    ("html/deck.html", "mi-autosave"),  # renderAutosaveItem: "Autosave: on"
    ("html/deck.html", "ask-alt"),      # askText: o.alt ("Turn off")
    ("html/deck.html", "ask-alt2"),     # askText: o.alt2 ("Replace your copy")
    ("html/page.html", "welcome-saveall"),  # homeSaveAllSync: evrSays
    ("html/page.html", "tv-plots"),     # setBtnText: "Plots" + state word
    ("html/page.html", "tv-markdown"),  # setBtnText
    ("html/page.html", "tv-code"),      # setBtnText
    ("html/page.html", "tv-output"),    # setBtnText
}

# JS-built icon-only buttons are labelled where they are created (all
# carry setAttribute('aria-label', ...) beside their title). In app.js:
# the tab strip's close buttons (tab-b), the rail rows' closers (rnb-x),
# tree-node eye/chevron (tn-btn). In deck.js: the rail row delete (pr-del),
# the Layers pane's sp-act row buttons and group chip, the slide strip's
# and flip-book pane's film-mini actions, the arrangements dialog's fp-ctr
# actions, and the animation pane's step arrows (anim-mini). A static scan
# of createElement('button') sites cannot see innerHTML wiring reliably,
# so this list is a manual inventory.


class _CtrlScan(HTMLParser):
    """Every <button>/<a> in a template, with its visible text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[dict, list[str]]] = []
        self.out: list[tuple[dict, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("button", "a"):
            self.open.append((dict(attrs), []))

    def handle_endtag(self, tag):
        if tag in ("button", "a") and self.open:
            attrs, chunks = self.open.pop()
            self.out.append((attrs, "".join(chunks)))

    def handle_data(self, data):
        for _, chunks in self.open:
            chunks.append(data)


def test_wordless_controls_carry_aria_labels():
    """A control showing only an icon/glyph must have an aria-label.

    Words-plus-icons is the house rule, so most controls name themselves;
    the exceptions (undo/redo, pane closes, steppers, swatches, carets)
    have to be named for assistive tech — a title is only a tooltip.
    Two-sided: the _JS_LABELED allowlist must also stay honest.
    """
    wordless: set[tuple[str, str]] = set()
    anonymous: list[str] = []
    for rel in TEMPLATES:
        scan = _CtrlScan()
        scan.feed(_read(rel))
        for attrs, text in scan.out:
            if re.search(r"[A-Za-z0-9]", text):
                continue                      # worded (letters or digits)
            if (attrs.get("aria-label") or "").strip():
                continue                      # named for screen readers
            ident = attrs.get("id")
            if not ident:
                anonymous.append(f"{rel}: {attrs}")
                continue
            wordless.add((rel, ident))
    assert not anonymous, (
        "wordless template controls with neither an id nor an "
        "aria-label: " + "; ".join(anonymous))
    assert wordless == _JS_LABELED, (
        "icon/glyph-only controls and the JS-labelled allowlist "
        "disagree.\n  missing aria-label (add one, or add to _JS_LABELED "
        f"with its labelling site): {sorted(wordless - _JS_LABELED)}\n"
        "  allowlisted but now worded/labelled (remove from _JS_LABELED): "
        f"{sorted(_JS_LABELED - wordless)}")


def test_a_token_split_across_lines_stops_the_build():
    """A token split across lines stops the build.

    ``icons()`` substitutes ``<i data-ic="key"></i>`` written on one
    line. A token wrapped by an editor, such as

        <i
        data-ic="return"></i>

    matches neither the substitution nor a leftover guard that looks for
    the shape the substitution failed on. It reaches the page as an inert
    ``<i>``, and the button (#deck-exit "Close the editor") has no icon
    while every other test passes, because the key is consumed elsewhere.

    So the guard asks the only question that matters: is any element left
    carrying a data-ic.
    """
    from junoview import branding

    good = '<i data-ic="return"></i>'
    assert branding.icons(good).startswith("<svg")

    for broken in ('<i\n        data-ic="return"></i>',
                   '<i  data-ic="return"></i>',
                   '<i\tdata-ic="return"></i>'):
        try:
            branding.icons(broken)
        except ValueError as exc:
            assert "return" in str(exc)
        else:
            raise AssertionError(f"silently passed: {broken!r}")


def test_no_template_writes_a_token_across_two_lines():
    """And the templates themselves are checked, so the guard above is
    a backstop rather than the only line of defence."""
    split = re.compile(r'<i\b[^>]*?\n[^>]*?data-ic')
    for path in sorted((ASSETS / "html").glob("*.html")):
        hits = split.findall(path.read_text(encoding="utf-8"))
        assert not hits, (
            f"{path.name} wraps an icon token across two lines "
            f"({len(hits)}) — it renders as an inert <i> with no icon")
