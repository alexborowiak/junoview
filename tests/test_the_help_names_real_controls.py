"""The help page describes this ribbon.

Each "A -> B -> C" path in help.html is read and checked against the markup
that ships:

- A ribbon tab first: every later step must be written on that tab's own
  groups (their captions, buttons and doors), except that a step after the
  second may be a control a door or screen opens (any button's words
  anywhere in the editor).
- File first: the next step must be an item of a File menu (the editor's
  or the reader's).
- Anything else (a door, the rail's New): every step must be a real
  control's words somewhere in the page.
"""

from __future__ import annotations

import html as H
import re

from junoview import assets

# the doors a path may start from that are not tabs: the rail's New menu
# and three of the Style/Object doors, the notebook's Info, a logbook's
# Insert, the Save menu, + Add under the slide and Home's Presentations
DOORS = {"new", "paragraph", "text box", "arrange", "info", "insert",
         "save", "add", "presentations", "open"}


def _norm(s: str) -> str:
    # (<wbr> is where a word may break: it is no space)
    s = H.unescape(re.sub(r"<[^>]+>", " ", s.replace("<wbr>", "")))
    s = s.replace("▾", " ").replace("…", " ").replace("...", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def _paths() -> list[list[str]]:
    src = assets.load("html/help.html")
    src = re.sub(r'<i data-ic="[a-z0-9-]+"></i>', "", src)
    src = re.sub(r"</i>\s*<i>", " ", src)          # "Design ->" + "Theme colours"
    src = re.sub(r"</b>\s*&rsaquo;\s*<b>", " &rsaquo; ", src)
    out = []
    for m in re.finditer(r"<(i|b)>([^<]*&rsaquo;[^<]*)</\1>", src):
        segs = [_norm(p) for p in m.group(2).split("&rsaquo;")]
        if segs[0] in ("on", "load"):              # not UI: a cycle, a lineage
            continue
        segs = [s for s in segs if s]
        if len(segs) > 1:              # (the mark itself, named)
            out.append(segs)
    return out


def _tab_texts(deck: str) -> dict[str, str]:
    # a label two tabs share (a logbook's Insert and a presentation's)
    # counts the groups of both
    found = re.findall(
        # the two a selection brings are marked rbn-ctx
        r'<button class="rbn-tab(?: rbn-ctx)?" id="rbn-tab-[a-z]+" role="tab"\s+'
        r'data-tab="([a-z]+)"[^>]*>(.*?)</button>', deck, flags=re.S)
    tabs: dict[str, list[str]] = {}
    for key, lab in found:
        tabs.setdefault(_norm(lab), []).append(key)
    groups: dict[str, str] = {}
    for m in re.finditer(r'<span class="rbn-grp[^"]*"[^>]*?data-tab="([a-z]+)"',
                         deck):
        rest = deck[m.end():]
        nxt = rest.find('<span class="rbn-grp')
        body = rest[:nxt if nxt > 0 else len(rest)]
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
        groups[m.group(1)] = groups.get(m.group(1), "") + " " + _norm(body)
    return {lab: " ".join(groups.get(k, "") for k in keys)
            for lab, keys in tabs.items()}


def _menu(src: str, menu_id: str) -> str:
    """The markup of one File menu: from its opening tag to the end of
    the wrapper it sits in."""
    start = src.index(f'id="{menu_id}"')
    return src[start:src.index("</span>", start) if menu_id == "app-file-menu"
               else src.index('<span class="rbn-tabset"', start)]


def test_every_help_path_names_a_real_control(out):
    deck = assets.deck_html()
    tabs = _tab_texts(deck)
    assert "home" in tabs and "design" in tabs and "insert" in tabs
    # File is a menu in both views, the editor's (#dc-menu) and the
    # reader's (#app-file-menu), and a row may press a real button
    # (data-for) rather than wear an mi- id, so every row of either counts
    file_menu = " ".join(_norm(t) for t in re.findall(
        r'<(?:button|a) class="dc-mi[^"]*"[^>]*>(.*?)</(?:button|a)>',
        _menu(deck, "dc-menu") + _menu(assets.page_template(),
                                       "app-file-menu"), flags=re.S))
    anywhere = _norm(out) + " " + " ".join(
        _norm(t) for t in re.findall(r"'([^'\\]{2,80})'", out))
    paths = _paths()
    assert len(paths) >= 18, paths
    bad = []
    for p in paths:
        head, rest = p[0], p[1:]
        if head in tabs:
            # (View is the notebook's tab as well as the editor's, and a
            # logbook's Insert gathers its Bookmark and Table from other
            # tabs while it is open)
            if rest[0] not in tabs[head] and not (
                    head in ("view", "insert") and rest[0] in anywhere):
                bad.append((p, f"{rest[0]!r} is not on the {head} tab"))
            for s in rest[1:]:
                if s not in tabs[head] and s not in anywhere:
                    bad.append((p, f"{s!r} is nowhere"))
        elif head == "file":
            if rest[0] not in file_menu:
                bad.append((p, f"{rest[0]!r} is not in the File menu"))
        elif head not in DOORS:
            # a path naming a tab that does not exist is rejected
            bad.append((p, f"{head!r} is not a tab, File or a known door"))
        else:
            for s in p:
                if s not in anywhere:
                    bad.append((p, f"{s!r} is nowhere"))
    assert not bad, bad


def test_the_stale_names_are_gone():
    helptext = _norm(assets.load("html/help.html"))
    for stale in ("shared colours", "insert video", "more than a hundred",
                  "file history", "animation pane,"):
        assert stale not in helptext, stale
    assert "opens a gallery of nine" in helptext


def test_the_show_keys_and_two_names_are_the_real_ones():
    text = re.sub(r"\s+", " ", assets.load("html/help.html"))
    # F5 is from the first slide, Shift+F5 from this one, as on Present
    row = text[text.index("<kbd>F5</kbd> / <kbd>Shift</kbd>+<kbd>F5</kbd>"):]
    said = row[:200]
    assert said.index("first") < said.index("this")
    app = assets.deck_html() + assets.deck_js()
    for name in ("Change the background too", "Text effects"):
        assert name in text and name in app
    assert "Change the slide background too" not in text


def test_the_history_and_picture_lines_name_the_buttons_there_are():
    text = re.sub(r"\s+", " ", assets.load("html/help.html"))
    deck = assets.deck_js()
    for gone, now in (("Put it back to this", "Revert"),
                      ("This computer only", "From computer")):
        assert gone not in text
        assert gone not in deck
        assert f"<b>{now}</b>" in text
        assert f"'{now}'" in deck
