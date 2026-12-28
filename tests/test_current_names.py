"""Every sentence names a control by its current name.

Sentences in the UI and help must use the current names: the print check is
Review, Standardise is Check consistency, Colours & spacing is Shared
colours, Set order is Quick animate, and the "Saved to" switch is the
chevron beside Save.
"""

from __future__ import annotations

from pathlib import Path

import junoview.assets as assets


def test_the_review_centre_and_toasts_use_current_names(out):
    # (the sentences, not the code comments that still name the old picker)
    for gone in ("' Open the print check'", "' Open Standardise'",
                 'switch "Saved to"', "Saved to › a file",
                 "Colours & spacing and everything",
                 "guides and the print check lead"):
        assert gone not in out, gone
    # (the check is "Fix mismatched text", on its own tile)
    for now in ("' Print check'", "' Check consistency'",
                "Shared colours",
                "guides and Review lead"):
        assert now in out, now


def test_help_uses_current_names():
    help_html = (Path(assets.__file__).parent / "html" / "help.html").read_text(
        encoding="utf-8")
    assert "<i>Standardise text</i>" not in help_html
    assert "<i>Colours &amp; spacing</i>" not in help_html
    # one name, the button's
    assert "Fix mismatched text</i>" not in help_html
    assert "Check consistency</i>" in help_html
    # Theme colours lives under Design; the help page names it so
    assert "<i>Theme colours</i>" in help_html
    assert "Shared colours</i>" not in help_html



def _ribbon_tab_of(deck: str, label: str) -> set:
    """The data-tab of every ribbon group holding a button that reads
    `label` (its words, ignoring the icon)."""
    from html.parser import HTMLParser
    void = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "source", "track", "wbr"}
    found: set = set()

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack: list = []
            self.text: list = []

        def handle_starttag(self, tag, attrs):
            if tag in void:
                return
            self.stack.append((tag, dict(attrs).get("data-tab")))
            if tag == "button":
                self.text = []

        def handle_data(self, data):
            self.text.append(data)

        def handle_endtag(self, tag):
            while self.stack:
                t, _ = self.stack.pop()
                if t == tag:
                    break
            if tag == "button":
                words = " ".join("".join(self.text).split())
                # (a button that opens something ends in ▾)
                if words.rstrip(" \u25be") == label:
                    tabs = [d for t, d in self.stack if d and t != "button"]
                    if tabs:
                        found.add(tabs[-1])

    P().feed(deck)
    return found


def test_help_sends_you_to_the_tab_the_button_is_on():
    """A Help sentence that names a ribbon tab must name the tab the button
    sits on in the ribbon as shipped (for example #dsg-sets lives on Text,
    not Design). Checked for every "<i>Tab › ...</i>" path Help gives
    (Present › is the Present ▾ menu, File › and New › are menus)."""
    import re
    here = Path(assets.__file__).parent / "html"
    help_html = (here / "help.html").read_text(encoding="utf-8")
    deck = (here / "deck.html").read_text(encoding="utf-8")
    tabs = {"Home": "home", "Images": "images", "Text": "text",
            "Design": "design", "Animation": "animation", "View": "view",
            "Style": "style", "Object": "object"}
    for word, key in tabs.items():
        assert f'id="rbn-tab-{key}"' in deck, word
    paths = re.findall(r"<i>([A-Z][a-z]+) &rsaquo; ([^<]+)</i>", help_html)
    checked = 0
    for word, label in paths:
        if word not in tabs:
            continue
        # a path through a menu wears the same mark, and
        # test_the_help_names_real_controls checks those; Header & footer is
        # a group of the ribbon, not a button
        if "&rsaquo;" in label or "&#9662;" in label \
                or label == "Header &amp; footer":
            continue
        label = " ".join(label.replace("&hellip;", "\u2026").split())
        where = _ribbon_tab_of(deck, label)
        assert where, (word, label, "no ribbon button reads this")
        assert tabs[word] in where, (word, label, where)
        checked += 1
    assert checked >= 1
    # the References pane has one button, on the tab of that name
    assert "<b>All references</b>" in help_html
    assert _ribbon_tab_of(deck, "All references") == {"lbrefs"}
