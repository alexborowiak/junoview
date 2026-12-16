"""Home's markup, the stylesheets and the scripts avoid a list of design
cliches: arrows on every button, dots between words, eyebrow labels, cream
backgrounds, coloured left borders, pill badges, icon-card rows, the words
"quiet" and "real", and so on. Each list below names what may stay, and why.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

from junoview import assets
from junoview.render.page import render_page

ROOT = Path(__file__).resolve().parents[1]
CSS = ("css/app.css", "css/core.css", "css/deck.css")
DOT = chr(0xB7)


def _bare(css: str) -> str:
    """A stylesheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _rules(name: str):
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", _bare(assets.load(name))):
        yield " ".join(m.group(1).split()), " ".join(m.group(2).split())


def _home() -> str:
    """junoview.com's Home, as its markup: the first screen and the trail."""
    page = render_page([], mode="web")
    top = page[page.index('<div class="welcome" id="welcome"'):]
    return re.sub(r"<!--.*?-->", "", top[:top.index("</footer>")],
                  flags=re.S)


def _words(markup: str) -> str:
    """What a reader reads of some markup, tooltips and captions with it."""
    said = re.findall(r'(?:title|aria-label|alt|data-alt|data-q)="([^"]*)"',
                      markup)
    text = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", markup, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(html.unescape(text + " " + " ".join(said)).split())


# ---- little dots between words ------------------------------------------

def test_no_dots_join_words_on_home():
    said = _words(_home())
    assert DOT not in said and chr(0x2022) not in said


def test_no_dots_join_words_in_what_the_app_says():
    # a lone dot is a maths sign or a mark of its own; a dot with a space
    # beside it joins two words
    joins = re.compile(rf"(?:{DOT}|\\u00b7|&middot;) | (?:{DOT}|\\u00b7|&middot;)")
    for name, text in [("app.js", assets.app_js()), ("deck.js", assets.deck_js())]:
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        text = re.sub(r"(?m)(?:^|\s)//.*$", "", text)
        found = [text[max(0, m.start() - 40):m.end() + 30].replace("\n", " ")
                 for m in joins.finditer(text)]
        assert not found, (name, found[:5])
    for name in ("html/deck.html", "html/help.html", "html/page.html"):
        text = re.sub(r"<!--.*?-->", "", assets.load(name), flags=re.S)
        assert "&middot;" not in text and DOT not in text, name


# ---- eyebrows: small lines of spaced capitals ---------------------------

def test_no_label_is_in_spaced_capitals():
    keep = {
        ".slide-wmark",                   # a watermark on the reader's slide
        ".slide-titlefree .ttl-eyebrow",  # old title slides, as they were
    }
    for name in CSS:
        for sel, body in _rules(name):
            if sel in keep or "::first-letter" in sel:
                continue
            assert "text-transform:uppercase" not in body, (name, sel)
    # ...nor in the windows a script writes the styles of (the presenter
    # view, a saved file)
    for name, text in (("app.js", assets.app_js()),
                       ("deck.js", assets.deck_js())):
        for m in re.finditer("text-transform:uppercase", text):
            assert text[:m.start()].endswith("::first-letter{"), (
                name, text[m.start() - 60:m.end()])


def test_a_notebooks_headings_carry_no_section_number():
    core = _bare(assets.load("css/core.css"))
    assert "display:var(--hd-eyebrow,none)" in core
    # and the showcase's slides none of their own
    src = (ROOT / "tools" / "showcase_deck.py").read_text(encoding="utf-8")
    assert ".upper()" not in src


# ---- cream, left borders, pills, cards ----------------------------------

@pytest.mark.parametrize("where", ["home", "paper", "card"])
def test_no_cream_page(where):
    if where == "home":
        css = assets.load("css/app.css")
        rule = re.search(r"body\.jv-site\.light \.welcome\{([^}]*)\}", css)
    elif where == "paper":
        css = assets.load("css/core.css")
        rule = re.search(r"body\.light\.th-paper\{([^}]*)\}", css)
    else:
        css = (ROOT / "tools" / "social_card.py").read_text(encoding="utf-8")
        rule = re.search(r"body\{\{?(background:[^}]*)\}", css)
    for hexa in re.findall(r"(?:paper|raise|card|chrome|background)[\w-]*:"
                           r"#([0-9a-f]{6})\b", rule.group(1)):
        r, g, b = (int(hexa[i:i + 2], 16) for i in (0, 2, 4))
        # a light page is neutral: cream is red over blue
        assert min(r, g, b) < 0x80 or r - b <= 2, (where, hexa)


def test_no_coloured_bar_down_the_left_of_a_box():
    keep = {
        ".sp-row.sp-ing",         # transparent: an indent
        ".jvn-md blockquote",     # a quotation in the speaker notes
    }
    for name in CSS:
        for sel, body in _rules(name):
            if sel in keep or "double" in body:
                continue
            m = re.search(r"border-left(?:-width)?:\s*([\d.]+)px", body)
            assert not m or float(m.group(1)) < 2, (name, sel, m.group(0))
    core = _bare(assets.load("css/core.css"))
    assert not re.search(r"\.card(?:\.k-\w+)?::before\{", core)


def test_home_has_no_pills_and_its_doors_no_boxes():
    for sel, body in _rules("css/app.css"):
        if re.search(r"\.(lp|wj|hp|wk|welcome|wq|wquote|recent)[-\w]*", sel):
            assert "999px" not in body, sel
    door = " ".join(b for s, b in _rules("css/app.css") if s == ".wk-door")
    assert "border:0" in door and "background:none" in door
    mark = " ".join(b for s, b in _rules("css/app.css") if s == ".wk-ic")
    assert "50%" not in mark and "background" not in mark


# ---- what moves, glows or fades -----------------------------------------

def test_only_loading_and_an_objects_own_motion_run_for_ever():
    ok = re.compile(r"odlg-slide|recent-slide|gp-spin|nap-spin|rp-busy|an-caret"
                    r"|an-(wobble|bob|pulse|sway|shake|spin|swing|breathe|jelly"
                    r"|drift|glow|tilt|flicker)\b|lnk-consolidate")
    for name in CSS:
        for sel, body in _rules(name):
            for anim in re.findall(r"animation:([^;]*infinite[^;]*)", body):
                assert ok.search(anim), (name, sel, anim)


def test_nothing_fades_in_as_it_is_scrolled_to():
    for name in CSS:
        css = _bare(assets.load(name))
        assert "animation-timeline" not in css and "view()" not in css, name


def test_no_glow_and_no_borrowed_serif():
    home = [body for sel, body in _rules("css/app.css")
            if "jv-site" in sel or re.search(r"\.(lp|hp|wk)-", sel)]
    for body in home:
        assert "radial-gradient" not in body and "blur(" not in body
    for name in CSS:
        assert "Instrument" not in assets.load(name)


# ---- words ----------------------------------------------------------------

def test_home_and_help_do_not_lean_on_the_words():
    loose = re.compile(r"\b(real|really|quiet|quietly|seamless\w*|effortless\w*"
                       r"|delightful|supercharge\w*|game-changer)\b", re.I)
    for name, markup in (("home", _home()),
                         ("help", assets.load("html/help.html"))):
        text = _words(re.sub(r"<!--.*?-->", "", markup, flags=re.S))
        found = [text[max(0, m.start() - 40):m.end() + 20]
                 for m in loose.finditer(text)]
        assert not found, (name, found)


def test_no_stars_nobody_gave():
    home = _home()
    assert chr(0x2605) not in html.unescape(home) and "5 out of 5" not in home


def test_arrows_are_keys_not_decoration():
    text = re.sub(r"<!--.*?-->", "", assets.load("html/help.html"), flags=re.S)
    for m in re.finditer(r"&rarr;|" + chr(0x2192), text):
        near = text[max(0, m.start() - 8):m.end()]
        assert "<kbd>" in near or "&larr;/" in near, text[m.start() - 40:m.end() + 20]
    home = _home()
    assert "&rarr;" not in home and chr(0x2192) not in home
    down = home[home.index('class="lp-down"'):]
    assert "bic" not in down[:down.index("</button>")]


# ---- pressed buttons can be read ----------------------------------------

def test_a_pale_pressed_button_names_the_colour_of_its_words():
    """A pressed .dbtn is white on the deep accent. A rule that gives it a
    pale background instead sets the words too, or a light theme has white
    words on a pale button."""
    pressed = re.compile(r'(?:\.dbtn|\.prt-b)[\w.-]*\[aria-pressed="?true"?\]')
    bad = [(name, sel) for name in CSS for sel, body in _rules(name)
           if pressed.search(re.sub(r":not\([^()]*\)", "", sel))
           and re.search(r"background(?:-color)?:color-mix\([^;]*transparent",
                         body)
           and not re.search(r"(?:^|[; ])color:", body)]
    assert not bad
