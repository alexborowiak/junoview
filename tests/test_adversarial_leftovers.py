"""Ribbon and layout details that were still wrong after an adversarial
check of the current files against the earlier complaint list.
"""

from __future__ import annotations

import html as htmlmod
import re
from pathlib import Path

import junoview.assets as assets


def _row(html: str, label: str, start: str = '<div class="edit-tools ribbon"') -> str:
    fmt = html.index(start)
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    row = html.rfind('<span class="rbn-row">', fmt, lab)
    return html[row:lab]


def _ids(row: str) -> list[str]:
    return re.findall(r'\bid="([a-z0-9-]+)"', row)


def test_the_three_bad_pairs_are_paired_now():
    html = assets.deck_html()
    # Tidy page is in Layout, paired with Spacing, and the page itself is
    # first on Design
    slide = _ids(_row(html, "Background"))
    assert "bg-drop" in slide
    # the page size is a compact chooser in a group of its own, right after
    # Slide, so the button can show the size in use
    assert "page-strip-frame" not in slide
    assert "page-strip-frame" in _ids(_row(html, "Page size"))
    assert 'class="rbn-grp rbn-pagesize rbn-compact" data-tab="design"' in html
    assert "dsg-tidy" not in slide
    lay = _ids(_row(html, "Layout"))
    # Spacing is the last run of Layout and has a column of its own: four
    # segments make it 276px, and mid-group it would share a column with a
    # 127px button and leave a ragged edge. Tidy page pairs with Saved
    # layouts so every column comes out even. Spacing is a pick-one-of-three,
    # so it is a tile strip like every other pick-one-of-N, and a strip is
    # named by its group label.
    assert 'id="hm-lay-tidy"' in html
    assert 'class="rbn-tall strip-frame" id="hm-lay-tidy"' in html
    assert "hm-lay-tidy" not in lay
    furn = _ids(_row(html, "Header &amp; footer"))
    assert furn[:4] == ["dc-head", "dc-foot", "dc-wmark", "dc-nums"]
    # the Object tab has no Animation group: an entrance is the Animation
    # tab's job, and the by-bullet trio went with it
    assert '<span class="rbn-lab">Animation</span>' not in html
    assert 'id="tx-run-by"' not in html


def test_the_redundant_door_and_the_boxed_doors_are_gone(out):
    # the hidden size pane and its button are gone; the angle is on the row
    assert "fmt-sizepos" not in out and 'id="sizepane"' not in out
    assert 'class="dbtn etm" id="fmt-txcol-btn"' in out
    assert 'class="dbtn etm" id="fmt-fillcol-btn"' in out
    # the light theme boxes the Object tab the way the dark one does: one
    # surface, set once as variables. The three variables read theme tokens,
    # so there is no separate light ribbon-surface rule
    assert "body.light .edit-tools{--rbn-btn:" not in out
    assert (".edit-tools{--rbn-btn:var(--btn-bg);"
            "--rbn-btn-bd:var(--btn-border);") in out
    assert ("body.light .edit-tools .dbtn.rbn-sm,body.light .edit-tools .dbtn.etm,\n"
            "body.light .edit-tools .rbn-cell .dbtn,") not in out
    assert ".edit-tools .dbtn.rbn-sm.primary," in out


def test_no_gallery_scrolls_with_a_scrollbar(out):
    for gone in (".fx-strip.lay-strip{width:330px;overflow-x:auto;",
                 ".fx-strip.shape-strip{width:300px;overflow-x:auto;",
                 ".fx-strip.tx-strip,.fx-strip.page-strip{width:312px;overflow-x:auto;",
                 ".sh-menu.lay-menu{display:block;width:442px;max-height:min(64vh,470px);"):
        assert gone not in out, gone
    assert (".lay-menu .lay-picker .dbtn.lay{flex:0 0 var(--rbn-tile-w);\n"
            "  width:var(--rbn-tile-w);height:var(--rbn-tile-h);") in out


def test_every_ribbon_button_has_an_icon_and_a_short_tooltip():
    html = assets.deck_html()
    a = html.index('<div class="edit-tools ribbon"')
    rib = html[a:html.index('<div class="deck-main">')]
    bare = []
    for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", rib, re.S):
        attrs, inner = m.group(1), m.group(2)
        if "strip-more" in attrs or "strip-prev" in attrs or "strip-next" in attrs:
            continue                      # the gallery's own arrows
        if "tx-caret" in attrs or "seq-" in attrs or 'class="sw' in attrs:
            continue                      # split carets, swatches
        if "geo-step" in attrs:
            continue                      # the Angle's own - and +
        if 'class="cb-chip' in inner:
            continue     # the colour chip is the icon, as a swatch is
        if "A&#8722;" in inner or "A&#43;" in inner or "A+" in inner:
            continue     # A- / A+ are the glyph, so no words are wanted
                         # for the words off them ("why does the button
                         # with A- also have the word smaller")
        if "data-ic" not in inner and "<b>" not in inner and "<i>" not in inner \
                and "<u>" not in inner and "<s>" not in inner:
            bare.append(re.sub(r"\s+", " ", inner)[:40])
    assert not bare, bare
    long = []
    for m in re.finditer(r'title="([^"]*)"', html):
        t = re.sub(r"\s+", " ", htmlmod.unescape(m.group(1))).strip()
        if len(t) > 160:
            long.append((len(t), t[:60]))
    assert not long, long


def test_every_ribbon_layout_names_controls_that_exist():
    """A layout that names an id nobody ships silently loses that control."""
    html = assets.deck_html()
    cat = Path(assets.__file__).parent / "js" / "deck" / "07-ribbon-layouts.js"
    js = cat.read_text(encoding="utf-8")
    ids = set(re.findall(r'\bid="([a-z0-9-]+)"', html))
    named = set()
    for m in re.finditer(r"items:\[([^\]]*)\]", js):
        named.update(re.findall(r"'([a-z0-9-]+)'", m.group(1)))
    runtime = {"hm-laywrap"}          # named for old layouts; harmless strays
    missing = sorted(i for i in named - ids - runtime if i)
    assert not missing, missing


def test_names_and_help_sentences_are_current():
    html = assets.deck_html()
    assert "Lock aspect ratio</button>" in html and "Keep shape</button>" not in html
    assert "Slide master</button>" in html
    # the word is the group's own label, because the run is a tile strip
    assert '<span class="rbn-lab">Spacing</span>' in html
    assert 'id="dsg-design-btn"' in html
    help_html = (Path(assets.__file__).parent / "html" / "help.html").read_text(
        encoding="utf-8")
    for gone in ("Objects pane", "Layout &#9662; &rarr; Curve", "></i> Check</b>"):
        assert gone not in help_html, gone
