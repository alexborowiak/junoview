"""The ribbon's measurements are tokens, so something has to pin the values.

Every other ribbon test in this suite reads the stylesheet as text and
asserts a rule it expects to find. That guards the name of a custom
property, not its value: one line in the `.deck` token block could move
every tile, every button and the whole band with the suite still green.

So this file pins the values themselves, and the arithmetic between them
that no single rule states:

* the band really is two tracks and the gap between them,
* the bar really is tall enough for a group's whole stack,
* the button really is smaller than the track it is centred in, which is
  the only vertical slack the row has left,
* the gallery's scroll step in JS really is the tile plus its gap, and
* every rung of the density ladder really is tighter than the resting
  size. Otherwise a rung makes a compacted ribbon wider, the ladder climbs
  to its last rung and folds groups behind buttons at widths where nothing
  needed to move.
"""

from __future__ import annotations

import re

import junoview.assets as assets

# What the numbers are for is documented in deck.css's token block; these
# are PowerPoint's, measured at 100% on a 96dpi screen.
DECK_TOKENS = {
    "--rbn-bar-h": 80,
    "--rbn-btn-h": 26,
    "--rbn-track": 28,
    "--rbn-row-gap": 4,
    "--rbn-band": 60,
    "--rbn-col-gap": 3,
    "--rbn-btn-px": 6,
    "--rbn-btn-gap": 4,
    "--rbn-grp-px": 6,
    "--rbn-tile-w": 64,
    "--rbn-tile-h": 56,
    "--rbn-tile-gap": 4,
}

APP_TOKENS = {"--ab-btn-h": 28, "--ab-btn-px": 5, "--ab-btn-gap": 4}

# Compact: the same ribbon with less air, the default in a browser.
# Only heights move; the widths and the rungs are the resting ones.
DENSE_TOKENS = {
    "--rbn-bar-h": 59,
    "--rbn-btn-h": 24,
    "--rbn-track": 26,
    "--rbn-row-gap": 2,
    "--rbn-band": 54,
    "--rbn-tile-h": 50,
}

# the group's own box: padding-top, gap, padding-bottom, and the label.
# At full size the name sits under the group: 4px over the band, 2px gap,
# the name, 2px under it, 80px in all. Compact leaves the name out of the
# stack (it shows under the group on hover), so the bar is the band and
# 3px either side (2px in Compact). The side ribbon keeps the name in its
# column as a heading.
GRP_PAD_TOP = 4
GRP_PAD_BOTTOM = 2
DENSE_GRP_PAD = 2
GRP_GAP = 2
LAB_H = 10       # 10px sans at line-height 1
LAB_H_WIDE = 10.5  # the half step up on a wide screen (min-width:1600px)
BAR_H = DECK_TOKENS["--rbn-bar-h"]


def _tokens(css: str, block: str, names) -> dict[str, int]:
    """Read the declarations of one rule block, in px."""
    i = css.index(block)
    body = css[i + len(block):css.index("}", i)]
    got = {}
    for name in names:
        m = re.search(re.escape(name) + r":\s*(\d+(?:\.\d+)?)px", body)
        assert m, f"{name} is not declared in {block!r}"
        got[name] = float(m.group(1))
    return got


def test_the_deck_ribbon_states_its_measurements_once(out):
    """One token block, and nothing else in the sheet restates a number
    it owns."""
    css = assets.deck_css()
    got = _tokens(css, ".deck{\n", DECK_TOKENS)
    assert got == {k: float(v) for k, v in DECK_TOKENS.items()}, got
    # and the block is reachable from the rendered page, not just the file
    assert "--rbn-tile-w:64px" in out


def test_the_viewer_bar_states_its_measurements_once():
    css = assets.load("css/app.css")
    got = _tokens(css, ":root{", APP_TOKENS)
    assert got == {k: float(v) for k, v in APP_TOKENS.items()}, got


def test_the_ribbon_uses_the_width_above_the_thumbnail_rail():
    """The rail begins below the ribbon, as in PowerPoint: giving rows
    2-3 to the rail made every ribbon pay for its width and hid controls
    that the window had room to show."""
    css = assets.deck_css()
    # (and runs on down past the bar under the slide)
    assert ".deck>.deck-create{grid-column:1;grid-row:4/6;min-height:0;}" in css
    assert ".deck>.deck-sheets{grid-column:2;grid-row:5;}" in css
    assert ".deck>.rbn-tabs{grid-column:1/-1;grid-row:2;}" in css
    assert ".deck>.edit-tools{grid-column:1/-1;grid-row:3;}" in css
    assert ".deck-main{grid-column:2;grid-row:4;}" in css


def test_the_band_is_its_two_tracks_and_the_gap_between_them():
    """`.rbn-row` states the band height as well as its tracks, so the
    one rule can disagree with itself."""
    for t in (DECK_TOKENS, DENSE_TOKENS):
        assert t["--rbn-band"] == 2 * t["--rbn-track"] + t["--rbn-row-gap"]


def test_compact_restates_the_heights_and_nothing_else():
    """One block of tokens under .deck.rbn-dense. Restating a width there
    would make a rung of the ladder a step up from it (see
    test_no_density_rung_is_looser_than_the_resting_ribbon), so only the
    heights are allowed in it."""
    css = assets.deck_css()
    got = _tokens(css, ".deck.rbn-dense{\n", DENSE_TOKENS)
    assert got == {k: float(v) for k, v in DENSE_TOKENS.items()}, got
    i = css.index(".deck.rbn-dense{\n")
    block = css[i:css.index("}", i)]
    assert set(re.findall(r"(--[\w-]+):", block)) == set(DENSE_TOKENS)
    t = DENSE_TOKENS
    assert t["--rbn-track"] - t["--rbn-btn-h"] >= 2
    assert t["--rbn-tile-h"] < t["--rbn-band"]
    # the title row and the tab strip come down with it
    assert ".deck.rbn-dense .rbn-tabs{height:26px;}" in css
    assert ".deck.rbn-dense .deck-qat{min-height:30px;" in css


def test_the_bar_is_tall_enough_for_a_group_and_no_taller_than_it_needs():
    """The bar is computed from the stack, with a couple of px of absorption
    and no more. Any larger slack would be distributed by .rbn-grp's
    space-between, so lowering the band alone would change nothing and
    lowering the bar alone would put the label through the row."""
    need = (GRP_PAD_TOP + DECK_TOKENS["--rbn-band"] + GRP_GAP + LAB_H
            + GRP_PAD_BOTTOM)
    slack = BAR_H - 1 - need      # -1 for the bar's own bottom border
    assert 0 <= slack <= 6, f"group needs {need}px in a {BAR_H}px bar"
    # ...and with the wide screen's half-step larger name
    assert BAR_H - 1 - (need - LAB_H + LAB_H_WIDE) >= 0
    need = 2 * DENSE_GRP_PAD + DENSE_TOKENS["--rbn-band"]
    slack = DENSE_TOKENS["--rbn-bar-h"] - 1 - need
    assert 0 <= slack <= 6, f"a Compact group needs {need}px"
    css = assets.deck_css()
    assert ".deck.rbn-dense:not(.rbn-side) .edit-tools .rbn-grp{padding-top:" \
        f"{DENSE_GRP_PAD}px;\n  padding-bottom:{DENSE_GRP_PAD}px;}}" in css
    # ...because in Compact, along the top, the name is not in the stack
    assert (".deck.rbn-dense:not(.rbn-side) .edit-tools .rbn-grp>.rbn-lab"
            "{position:absolute;" in css)
    assert "flex:none;height:var(--rbn-bar-h);" in css
    # the name's size is what the stack above assumed, at both widths
    assert ".rbn-lab{font-family:var(--sans);font-size:" \
        f"{LAB_H:g}px;" in css
    assert f"  .edit-tools .rbn-lab{{font-size:{LAB_H_WIDE:g}px;}}" in css
    # ...and nothing restates the bar's height: the shelf's row is the
    # token too
    assert "92px auto" not in css and "min-height:92px" not in css
    assert (f".rbn-grp{{display:flex;flex-direction:column;align-items:center;\n"
            f"  justify-content:space-between;gap:{GRP_GAP}px;\n"
            f"  padding:{GRP_PAD_TOP}px var(--rbn-grp-px) {GRP_PAD_BOTTOM}px;")\
        in css


def test_the_button_is_smaller_than_the_track_it_sits_in():
    """The 2px of track around a 26px button is the row's only vertical
    absorption: a control that arrives a little tall is centred in it
    rather than bursting the band. Zero would make every future control
    a bug in the bar's height."""
    t = DECK_TOKENS
    assert t["--rbn-btn-h"] < t["--rbn-track"]
    assert t["--rbn-track"] - t["--rbn-btn-h"] >= 2
    # ...and the button is not shrunk to buy width
    assert t["--rbn-btn-h"] == 26


def test_the_gallery_scroll_step_is_a_tile_and_its_gap():
    """55-sections-and-strip.js moves the strip by whole rows with a
    hard-coded number. It cannot read a CSS token, so the two have to be
    checked against each other or a tile change silently leaves the
    arrows scrolling to a cut tile."""
    js = assets.deck_js()
    m = re.search(r"var ROW=(\d+);", js)
    assert m, "the strip's row step is gone"
    assert int(m.group(1)) == (DECK_TOKENS["--rbn-tile-h"]
                               + DECK_TOKENS["--rbn-tile-gap"])
    m = re.search(r"var ROW_DENSE=(\d+);", js)
    assert m, "Compact's row step is gone"
    assert int(m.group(1)) == (DENSE_TOKENS["--rbn-tile-h"]
                               + DECK_TOKENS["--rbn-tile-gap"])
    # the frame gives the strip 2px of top padding, so a row still starts
    # at an exact multiple of that step
    css = assets.deck_css()
    assert ".strip-frame>.fx-strip{height:calc(var(--rbn-band) - 2px);\n" in css
    assert "  padding:2px 4px 0;box-sizing:border-box;" in css
    assert "align-content:flex-start" in css


def _rung_paddings(css: str, pat: str) -> list[tuple[str, float]]:
    out = []
    for m in re.finditer(pat + r"[^{]*\{([^}]*)\}", css):
        sel = m.group(0)[:m.group(0).index("{")]
        for d in re.finditer(r"padding(?:-left|-right)?:\s*([^;}]+)", m.group(1)):
            v = d.group(1).strip().split()[-1]
            if v.endswith("px") and v[:-2].replace(".", "").isdigit():
                out.append((sel.strip(), float(v[:-2])))
    return out


def test_no_density_rung_is_looser_than_the_resting_ribbon():
    """Every rung must be a step down from the resting ribbon. If a rung is
    looser than the resting size (written against a smaller group or
    button), the row grows when the ladder tries to shrink it, so
    fitEditRibbon climbs every rung and then folds groups behind buttons at
    widths where nothing needed to move."""
    css = assets.deck_css()
    base_grp = DECK_TOKENS["--rbn-grp-px"]
    base_btn = DECK_TOKENS["--rbn-btn-px"]
    # the changing half's ladder
    for sel, px in _rung_paddings(css, r"\.deck\.erc(?:\d|-tight) [^{]*\.rbn-grp"):
        assert px <= base_grp, f"{sel} pads a group to {px}px over {base_grp}px"
    btn = r"\.deck\.erc(?:\d|-tight) [^{]*\.(?:dbtn\.rbn-sm|rbn-row \.dbtn\.etm)"
    for sel, px in _rung_paddings(css, btn):
        assert px <= base_btn, f"{sel} pads a button to {px}px over {base_btn}px"
    # the constant half opts out of that ladder at a slightly wider
    # resting size and has width rungs of its own; they step down from
    # the opt-out, not from the token
    m = re.search(r"\.deck \.edit-tools \.rbn-grp\.rbn-fixed\{padding-left:(\d+)px",
                  css)
    assert m, "the constant half's opt-out is gone"
    fixed = int(m.group(1))
    assert base_grp <= fixed <= base_grp + 2, fixed
    for sel, px in _rung_paddings(css, r"\.deck\.ercw\d [^{]*\.rbn-fixed"):
        assert px <= fixed, f"{sel} pads to {px}px over the {fixed}px opt-out"


def test_every_width_rung_actually_steps():
    """ercw4 had no .rbn-row rule at all, so the last width rung
    inherited ercw3's gaps and bought nothing but 1px of group
    padding."""
    css = assets.deck_css()
    for n in (1, 2, 3, 4):
        assert f".deck.ercw{n} .edit-tools .rbn-fixed .rbn-row{{" in css, n


def test_the_icon_has_one_spacer_not_two():
    """`.dbtn .bic` carries margin-right:4px and `.dbtn.rbn-sm` a 6px
    flex gap; they stacked, so a button holding a .bic had 10px between
    icon and word and one holding a bare svg had 6px -- two rhythms on
    one row, and 4px of width on most of the bar."""
    css = assets.deck_css()
    assert ".dbtn .bic{display:inline-block;vertical-align:-2px;width:13px;" in css
    assert "margin-right:4px;}" in css        # the base rule is untouched
    assert (".dbtn.rbn-sm i,.dbtn.rbn-sm svg{width:15px;height:15px;flex:none;\n"
            "  margin-right:0;}") in css


def test_one_type_size_for_a_worded_ribbon_button():
    """The ribbon's words are in the sans at 12px and no density rung may
    shrink them. `.rbn-row .dbtn.etm` must not shrink them at rest: the same
    class would read 12px outside the row and 10.5px inside it, so
    "Duplicate" on Home and on Object would be different sizes."""
    css = assets.deck_css()
    assert (".rbn-row .dbtn.etm{display:inline-flex;align-items:center;\n"
            "  justify-content:center;font-size:12px;") in css
    row = css[css.index(".rbn-row .dbtn.etm,"):css.index(".rbn-row .fmt-range{")]
    assert "10.5px" not in row, row


def test_a_cell_never_claims_both_rows():
    """`.rbn-cell` is one --rbn-track high and `.rbn-cell.rbn-seg` one
    --rbn-btn-h, so `rbn-tall` on a cell is a claim it cannot honour: the
    grid reserves a second row for a 26px control that nothing can fill.

    `#trans-run` must not carry `rbn-tall`. With it, "How it arrives" lays
    its run and its only neighbour end to end on one row of the band and
    comes out 300px wide. Without it, All slides sits under the run, the
    band fills and the group is 240px.

    Guarded in three places because they can drift apart: the markup must
    not say it, sizeRibbonGroups must not count it as two cells, and the
    grid must not lay it out as two rows.
    """
    html = assets.deck_html()
    row = re.compile(r'class="[^"]*\brbn-cell\b[^"]*"')
    for m in row.finditer(html):
        assert "rbn-tall" not in m.group(0), m.group(0)

    js = assets.deck_js()
    assert ("        if(!c.classList.contains('rbn-cell')\n"
            "           &&(c.classList.contains('rbn-stack')\n"
            "              ||c.classList.contains('rbn-big')\n"
            "              ||c.classList.contains('rbn-tall'))){\n"
            "          n+=2;last=null;flushPairs();return;\n"
            "        }") in js

    css = assets.deck_css()
    assert ".rbn-row>.rbn-cell.rbn-tall:not(.rbn-odd){grid-row:auto;}" in css
    # .rbn-odd keeps its span: that class means "the odd cell out,
    # centred in the band", which is a span the cell does want
    assert ".rbn-row>.rbn-odd{grid-row:1/span 2;align-self:center;}" in css
