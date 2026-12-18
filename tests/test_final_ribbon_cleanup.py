"""Pins the final text and style ribbon cleanup.

View is made of full-height real controls, Shared colours contains only
colours, and a style family shows its base specimen once.
"""

from __future__ import annotations

from junoview import assets

TILE_RULE = (".rbn-row>.fx-tile.rbn-tall,.rbn-row>.rbn-tall>.fx-tile{\n"
             "  height:var(--rbn-tile-h);align-self:center;}")

# The View tab has five groups, each with its divider and its name. The
# views and panels you open are tiles; pairs that belong together share a
# column, two high. Ghost fills are in Overlay options.
VIEW_GROUPS = (
    ("rbn-fixed rbn-view", "Views",
     ("vw-versions", "vw-sorter", "vw-scroll", "vw-scroll-lines",
      "vw-scroll-dir", "vw-scroll-rail")),
    ("rbn-vguides", "Guides", ("vw-rulers", "vw-grid", "vw-guides",
                               "vw-guidebox")),
    ("rbn-vover", "Other slides", ("vw-other-slides", "vw-other-opts")),
    ("rbn-vcheck", "Check", ("vw-check", "vw-preflight")),
    ("rbn-vpanels", "Panels", ("objects-btn", "notes-btn", "comments-btn")),
)
VIEW_TILES = ("vw-versions", "vw-sorter", "vw-scroll", "vw-scroll-lines",
              "objects-btn", "notes-btn", "comments-btn")
VIEW_PAIRS = (("vw-scroll-dir", "vw-scroll-rail"),
              ("vw-rulers", "vw-grid"),
              ("vw-guides", "vw-guidebox"),
              ("vw-other-slides", "vw-other-opts"),
              ("vw-check", "vw-preflight"))
# the Views group's own fold (VIEW_FOLD); the other groups fold the
# ordinary way, one at a time from the right
VIEW_IDS = ("vw-versions", "vw-scroll", "vw-scroll-lines", "vw-scroll-dir",
            "vw-scroll-rail")


def _group(out, cls, name):
    return out.split(f'class="rbn-grp {cls}" data-tab="view"', 1)[1].split(
        f">{name}</span>", 1)[0]


def test_view_uses_the_full_height_tile_system(out):
    """View had the space of a full tab but kept twelve 26px buttons."""
    at = [out.index(f'class="rbn-grp {cls}" data-tab="view"')
          for cls, _n, _i in VIEW_GROUPS]
    assert at == sorted(at), "the groups in their order"
    for cls, name, ids in VIEW_GROUPS:
        grp = _group(out, cls, name)
        for control_id in ids:
            assert f'id="{control_id}"' in grp, (name, control_id)
    view = out.split('class="rbn-grp rbn-fixed rbn-view"', 1)[1].split(
        ">Panels</span>", 1)[0]
    for control_id in VIEW_TILES:
        assert (f'class="fx-tile view-tile rbn-tall" id="{control_id}"'
                in view), control_id
    for a, b in VIEW_PAIRS:
        for control_id in (a, b):
            assert (f'class="dbtn rbn-sm view-sm" id="{control_id}"' in view
                    or f'class="dbtn rbn-sm view-sm et" id="{control_id}"'
                    in view), control_id
        # side by side in the source, so the grid stacks them in one column
        at = view.index(f'id="{a}"')
        nxt = view.index('<button', at + 1)
        assert view.index(f'id="{b}"') == view.index('id="', nxt)
    assert "Print check</button>" in view
    # words that say what they do
    for word in ("Slides across", "Thumbnail row", "Overlay slides",
                 "Overlay options"):
        assert f"</i> {word}</button>" in assets.deck_html(), word
    assert 'id="vw-other-fill"' not in out

    css = assets.load("css/deck.css")
    # sized by the one standing-tile rule, like every other
    assert ".rbn-row>.view-tile{position:relative;}" in css
    assert TILE_RULE in css
    assert ".view-tile kbd{position:absolute;" in css
    # a pair's key after its word, gone with the other hints
    assert ".view-sm kbd{margin-left:1px;" in css
    assert ".deck.erc-nohint .view-sm kbd{display:none;}" in css
    # between Views and Window, in the markup's order
    assert ".rbn-vguides,.rbn-vover,.rbn-vcheck,.rbn-vpanels{order:3;}" in css


def test_the_folded_view_menu_is_a_list(out):
    """.sh-menu's three-column grid must not squeeze the rows into cells."""
    css = assets.load("css/deck.css")
    assert (".sh-menu.vw-more-menu{display:flex;flex-direction:column;"
            "gap:3px;") in css


# Side toolbar is in View's Window group, beside Full screen, Auto-hide
# and Compact, the controls for arranging the editor itself
WINDOW_IDS = ("vw-full", "vw-side", "rbn-auto", "vw-compact")


def test_the_window_group_is_tiles_too(out):
    win = out.split('class="rbn-grp rbn-window" data-tab="view"', 1)[1].split(
        ">Window</span>", 1)[0]
    for control_id in WINDOW_IDS:
        tile = f'class="fx-tile view-tile rbn-tall" id="{control_id}"'
        assert tile in win, control_id
    # a group of its own folds into a door of its own, so none of its
    # tiles is on the View group's fold list
    fold = out.split("var VIEW_FOLD=", 1)[1].split("];", 1)[0]
    for control_id in WINDOW_IDS:
        assert f"'{control_id}'" not in fold, control_id


def test_every_view_tile_remains_reachable_when_the_group_folds(out):
    """The compact View door drives the same real controls; none vanish."""
    fold = out.split("var VIEW_FOLD=", 1)[1].split("];", 1)[0]
    for control_id in VIEW_IDS:
        assert f"'{control_id}'" in fold, control_id
    # ...and nothing of another group's, which folds into a door of its own
    for _c, _n, ids in VIEW_GROUPS[1:]:
        for control_id in ids:
            assert f"'{control_id}'" not in fold, control_id
    # a tile whose label is its state is named by its aria-label
    assert ("      o.textContent=p[1]||(real.getAttribute('aria-label')\n"
            "        ||real.textContent||'Slides').replace(/\\s+/g,' ').trim();") \
        in out


def test_shared_colours_does_not_change_layout(out):
    """A panel named Shared colours must stop when its colour rows stop."""
    colours = out.split("function openTokenPicker(anchor){", 1)[1].split(
        "function openDeckLayoutPicker(anchor){", 1
    )[0]
    assert "Corner radius" not in colours
    assert "Space between arranged boxes" not in colours

    layout = out.split("function openDeckLayoutPicker(anchor){", 1)[1].split(
        "function setToken(kind,key,val){", 1
    )[0]
    assert 'id="dsg-layout"' in out
    assert "Corner radius" in layout
    assert "Space between arranged boxes" in layout
    assert "Corners and gaps</button>" in out


def test_style_family_shows_the_base_specimen_once(out):
    """The visible base row previews/applies; Looks only reveals variants."""
    picker = out.split("/* ---- the Styles menu", 1)[1].split(
        "/* ---------- professional colour picker", 1
    )[0]
    assert "var family=document.createElement('details');" not in picker
    assert "familyHost=head;styleRow(id,false);" in picker
    assert "familyHost=children;" in picker
    assert "children.hidden=true;" in picker
    assert "expand.innerHTML=bic('styles')+'<span>Looks</span>';" in picker
    # The same visible base row owns the temporary hover preview.
    assert "b.addEventListener('mouseenter',function(){" in picker
    assert "pvEnd(true);pvShow(function(x){" in picker


def test_style_system_has_no_empty_everything_else_heading(out):
    """The object heading is appended lazily with its first used kind."""
    rail = out.split("function dgRail(ov){", 1)[1].split(
        "var dgShowOthers=false;", 1
    )[0]
    assert "var hd=null;" in rail
    assert "if(!hd){" in rail
    assert rail.index("if(!n2&&key!==dgSel) return;") < rail.index("if(!hd){")
