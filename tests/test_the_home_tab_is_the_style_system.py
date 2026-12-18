"""The Home tab is organised around the Style system.

- Text styles, Style sets and Citations sit in a Presentation type group
  on the Text tab.
- Theme colours and Corners and gaps sit in a Whole presentation
  group on Design; the colours panel opens with a preview slide painted
  from the five colours the rows are, and says so.
- The Style system is a tall tile in a group of its own on Home, excluded
  from the fold ladder, so it is never hidden.
- Slide master sits with the layouts, not the page furniture.

Checked: Home listed Style system open; Text listed Presentation type with
the three doors; Design listed Whole presentation and Slide master in Layout.
"""

from __future__ import annotations


def test_the_type_doors_are_on_text(out):
    # (rbn-nofold: the strip beside it scrolls, this never folds)
    grp = out.split('<span class="rbn-grp rbn-decktype rbn-nofold"'
                    ' data-tab="text"')[1] \
        .split('<span class="rbn-lab">Presentation text</span>')[0]
    for cid in ("dsg-stylewrap", "dsg-sets", "dsg-cites"):
        assert f'id="{cid}"' in grp, cid


def test_the_deck_wide_doors_are_on_design(out):
    # (rbn-nofold: like the Home tile, these are never hidden)
    grp = out.split('<span class="rbn-grp rbn-deckwide rbn-nofold"'
                    ' data-tab="design"')[1] \
        .split('<span class="rbn-lab">Whole presentation</span>')[0]
    for cid in ("dsg-tokens", "dsg-layout"):
        assert f'id="{cid}"' in grp, cid
    assert "Theme colours</button>" in grp
    # the panel: a preview of the five, and a note that says what they are
    assert "    var pv=document.createElement('div');pv.className='tok-preview';" \
        in out
    assert "    menuHead(m,deckColWord().toLowerCase()).appendChild(qBtn(" in out


def test_the_style_system_never_folds(out):
    grp = out.split('<span class="rbn-grp rbn-type rbn-stylesys" data-tab="home"')[1] \
        .split('<span class="rbn-lab">Style system</span>')[0]
    assert 'class="fx-tile big-tile rbn-tall" id="dsg-design-btn"' in grp
    assert "\n    'rbn-stylesys',\n" in out.split("  var RBN_NEVER_FOLD=[")[1] \
        .split("];")[0]
    # sized by the one standing-tile rule
    assert "#dsg-design-btn.big-tile{" not in out
    assert (".rbn-row>.fx-tile.rbn-tall,.rbn-row>.rbn-tall>.fx-tile{\n"
            "  height:var(--rbn-tile-h);align-self:center;}") in out


def test_the_master_sits_with_the_layouts(out):
    lay = out.split('<span class="rbn-grp rbn-layout" data-tab="design"')[1] \
        .split('<span class="rbn-lab">Layout</span>')[0]
    assert 'id="dsg-masters"' in lay
    furn = out.split('<span class="rbn-grp rbn-furn" data-tab="design"')[1] \
        .split('<span class="rbn-lab">Header &amp; footer</span>')[0]
    assert 'id="dsg-masters"' not in furn
