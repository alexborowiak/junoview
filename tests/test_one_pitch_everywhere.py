"""What Junoview says it is, said once and the same everywhere.

Every surface that describes the product (the page title, the link preview
(Open Graph and X), the preview card's picture, the install manifest, the
generator tag on an exported page, Help's "What this is", the package
description) uses the same line. The product is a presentation tool for
people who work with data, with the tagline "A new way to present ideas.",
and the longer line names what sets it apart. Older lines such as "Slides,
posters and readable Jupyter notebooks" and "figure-first notebook viewer and
presentation builder" are guarded against.
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

import junoview.assets as assets
from junoview.web import build_web

ROOT = Path(__file__).resolve().parent.parent
LINE = "a new way to present ideas"
LEAD = "a free presentation editor for people who work with data"
OLD = ("notebook viewer and presentation builder",
       "figure-first jupyter notebook viewer",
       "figure-first view of executed jupyter notebooks",
       "read jupyter notebooks as figures, then turn them into slides",
       # an older line
       "slides, posters and readable jupyter notebooks",
       "a full slide and poster editor")


def _flat(text: str) -> str:
    """Lower case, entities and line breaks folded, so a tag wrapped over
    two lines still reads as its sentence."""
    text = text.replace("&mdash;", "—").replace("&rsquo;", "'")
    return re.sub(r"\s+", " ", text).lower()


def _meta(html: str, attr: str, name: str) -> str:
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)"',
                  html)
    assert m, name
    return _flat(m.group(1))


def test_the_link_preview_says_what_it_is_now():
    with tempfile.TemporaryDirectory() as td:
        build_web(Path(td))
        idx = (Path(td) / "index.html").read_text(encoding="utf-8")
        man = json.loads((Path(td) / "manifest.webmanifest")
                         .read_text(encoding="utf-8"))
    title = _flat(re.search(r"<title>(.*?)</title>", idx, re.S).group(1))
    # the tab and window say the name and nothing else; the link preview
    # below still carries the pitch
    assert title == "junoview"
    for attr, name in (("property", "og:title"), ("name", "twitter:title"),
                       ("property", "og:image:alt")):
        assert LINE in _meta(idx, attr, name), name
    # the card's alt text says what the card says, its headline included
    alt = _meta(idx, "property", "og:image:alt")
    assert "from notebooks to something worth looking at." in alt
    assert LEAD in alt
    # the longer lines say who it is for, what sets it apart, and that
    # the notebooks are still part of it
    for attr, name in (("name", "description"),
                       ("property", "og:description"),
                       ("name", "twitter:description")):
        said = _meta(idx, attr, name)
        assert said.startswith(LEAD + ": git-style version history, "
                               "layers, code boxes"), name
        assert "jupyter notebooks" in said and "no sign-up" in said, name
    assert _flat(man["description"]).startswith(f"{LINE}: {LEAD}")
    # (a comment may quote the old words to say why they went)
    said = re.sub(r"<!--.*?-->", "", idx, flags=re.S)
    flat = _flat(said) + _flat(man["description"])
    for old in OLD:
        assert old not in flat, old


def test_the_card_help_and_package_say_the_same():
    # the picture a shared link shows is drawn from these lines
    card = (ROOT / "tools" / "social_card.py").read_text(encoding="utf-8")
    card = re.sub(r'"\n\s*f?"', "", card)   # its string literals, joined
    assert "<p class=lead>A free presentation editor for people who work " \
        "with data</p>" in card
    assert "<div class=tag>A new way to present ideas.</div>" in card
    # the site counts visits (Cloudflare Web Analytics), so the card
    # does not say "No tracking"
    assert "No tracking" not in card
    # and it says free once: the lead says it, the line under it does not
    drawn = card[card.index("CARD = ("):card.index("def edge()")]
    assert drawn.lower().count("free") == 1, drawn
    # the six doors' pictures, and no words joined by dots on cream
    assert "&middot;" not in drawn and "f2f0e8" not in drawn
    assert "home_doors(True)" in card
    help_ = _flat(assets.load("html/help.html"))
    assert f"<p><b>{LINE}.</b> {LEAD}:" in help_
    # one thing per sentence: "...figures from your Jupyter notebooks, which
    # you can also read as figures" would let "which" catch the figures
    assert ("from your jupyter notebooks. the notebooks themselves read as "
            "figures, not cells.") in help_
    for kind in ("presentations", "posters", "notebooks", "collections"):
        assert f"<li><b>{kind}</b>" in help_, kind
    page = _flat(assets.load("html/page.html"))
    assert f'<meta name="generator" content="junoview — {LINE} ' in page
    toml = _flat((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert f'description = "{LINE}: {LEAD},' in toml
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    bold = re.search(r"^\*\*(.+?)\*\*$", readme, re.M).group(1)
    assert _flat(bold).startswith(f"{LINE}: {LEAD}")
    for text in (_flat(card), help_, page, toml, _flat(bold)):
        for old in OLD:
            assert old not in text, old


def test_the_home_trail_opens_with_the_presentations():
    """On the feature trail the presentations come first, and the notebooks
    after them."""
    page = assets.load("html/home-trail.html")
    pres = page.index('<h2 class="lp-h2" id="lp-h-pres">For presentations')
    nb = page.index('<h2 class="lp-h2" id="lp-h-nb">For Jupyter notebooks')
    assert pres < nb
    keys = re.findall(r'<figure class="hp" data-demo="([a-z]+)"', page)
    assert keys[0] == "history" and len(keys) == len(set(keys))
