"""One visual system on the ribbon.

Every tall control uses the same width, icon size and pressed colour, and
every small button has an icon. The colourful theme paints groups by a rule
that does not follow a group moved between tabs.
"""

from __future__ import annotations


def test_every_tall_control_is_the_one_tile(out):
    """72 wide, 24px icon, 56 tall, alone or in a frame over a bar.

    The text tiles are the one exception: their name is their specimen, so
    they are one line of type rather than a glyph over a word, and they wrap
    into two short rows in the height one tall row takes.
    """
    # the tile wide, or its longest word wide, whichever is more
    assert ".fx-tile{width:min-content;min-width:var(--rbn-tile-w);" in out
    assert ".fx-tile .bic{width:24px;height:24px;}" in out
    for rule in (".lay-strip .dbtn.lay{flex:0 0 var(--rbn-tile-w);",
                 ".shape-strip .fx-tile{flex:0 0 var(--rbn-tile-w);",
                 ".page-strip .fx-tile{flex:0 0 var(--rbn-tile-w);",
                 ".big-strip .fx-tile{height:var(--rbn-tile-h);}",
                 ".rbn-row>.fx-strip.big-strip{align-items:center;}",
                 ".rbn-row>.fx-tile.rbn-tall,.rbn-row>.rbn-tall>.fx-tile{\n"
                 "  height:var(--rbn-tile-h);align-self:center;}",
                 ".strip-frame>.fx-strip{height:calc(var(--rbn-band) - 2px);\n"
                 "  padding:2px 4px 0;",
                 ".sh-menu.strip-all .fx-strip>*{flex:0 0 auto;"
                 "height:var(--rbn-tile-h);}"):
        assert rule in out, rule
    # the tinted "big" face is gone: the tall shape is the emphasis
    assert ".fx-tile.big-tile{width:74px;" not in out
    assert ".fx-tile.big-tile .bic{width:24px;" not in out


def test_pressed_is_the_accent_the_button_inherits(out):
    deep = "var(--accent-deep,var(--cyan-deep))"
    for selector in ('.dbtn[aria-pressed="true"]', ".fx-tile.on",
                     '.lay-strip .dbtn.lay[aria-pressed="true"]',
                     '.strip-more[aria-expanded="true"]'):
        start = out.index(selector)
        assert deep in out[start:out.index("}", start)], selector


def test_every_small_button_has_an_icon():
    # the markup, not the page: the renderer turns each token into its svg
    from junoview import assets
    html = assets.deck_html()
    for tidy, ic in (("tight", "collapse"), ("normal", "spacing"), ("airy", "expand")):
        i = html.index(f'data-tidy="{tidy}"')
        btn = html[i:html.index("</button>", i)]
        assert f'<i data-ic="{ic}"></i>' in btn and 'title="' in btn, tidy


def test_the_colourful_theme_is_one_hue_per_tab(out):
    for tab, hue in (("home", "#f2b85b"), ("images", "#b89bf4"),
                     ("text", "#b89bf4"),
                     ("design", "#82a8ff"), ("animation", "#65d7c0"),
                     ("view", "#62d49b"), ("object", "#eea4cc"),
                     ("present", "#f18ab1")):
        i = out.index(f'body.th-colorful .rbn-grp[data-tab="{tab}"]')
        assert hue in out[i:i + 260], tab
