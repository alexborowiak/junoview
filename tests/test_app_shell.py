"""The app's own chrome around the document: the ribbon, the tab line and the
sidebar. Covers ribbon composition and counts (labelled groups, the file
group leading with Open, full-size scope/copy buttons, size steppers, the
fixed-width View slot, the Raw/Tree/Present group staying one unit), the
never-wrapping left-aligned layout that compacts in stages with a measured
page offset, the decluttered top-left with the hamburger on the tab line,
and the TOC toggle / resizable builder / dark document chrome. The
sidebar's nav key legend and the raw notebook view live here too.
"""

from __future__ import annotations

import re

from junoview import assets
from junoview.notebook.parser import parse_notebook
from junoview.render.items import render_nav, render_raw
from junoview.render.page import render_html


def test_ribbon_group_counts(out):
    """The reader's ribbon is tabs over one band. Every group is named; each
    belongs to the Filters tab or the View tab.
    """
    assert out.count('class="fgrp"') == 11
    assert out.count('class="fgrp fgrp-h"') == 2
    # View (the verbs on the tab strip, unnamed there), Show, Apply to,
    # Custom view, Tree (tree view only), Panels, Show as, Pages, Size,
    # Images
    assert out.count('class="abgrp-lab"') == 10
    assert 'class="abgrp" id="ab-images" data-abtab="view"' in out
    assert 'class="abgrp" id="ab-filters" data-abtab="filters"' in out
    assert 'id="filters-toggle"' in out
    assert ('class="filter-panel ab-band" id="filters-panel" '
            'data-tab="filters"') in out
    assert 'aria-expanded="true"' in out
    for tab in ("filters", "view"):
        assert f'id="ab-tab-{tab}"' in out and f'data-abtab="{tab}"' in out


def test_file_utility_line_leads_and_docks_the_live_file_bar(out):
    """Open and File info / Reload / Show all hidden are in a compact
    utility line above the notebook controls.

    The bar is not duplicated: the active notebook's own ``.railfile`` node
    is moved into ``#file-dock``, so wireFileInfo's handlers stay live and
    each notebook keeps its own paths.

    Open a notebook is a row of File, and File leads the row under this line
    (the PowerPoint split). The dock is beside File, on the ribbon's row;
    Reload is inside Info's panel.
    """
    assert '<button class="dc-mi" type="button" id="tab-open" hidden' in out
    assert (out.index('id="nb-filebar"') < out.index('class="appbar"')
            < out.index('id="app-file"') < out.index('id="tab-open"')
            < out.index('id="file-dock"') < out.index('id="ab-tab-filters"'))
    assert '<span class="fgrp-row" id="file-dock"></span>' in out
    # the bar is still authored in the shell, and moved
    shell = assets.load("html/shell.html")
    assert "rf-btn rf-info" in shell and "rf-btn rf-reload" in shell
    app = assets.app_js()
    assert "  function dockFileBar(){" in app
    assert "    bar.dataset.nb=APP.active;" in app
    assert "    dock.appendChild(bar);" in app
    # Preview belongs to the outline, independent of the docked file bar.
    assert "var b=sh.querySelector('.rf-unhide');" in app


def test_full_screen_is_reachable_from_everywhere(out):
    """There is a universal full screen button. The deck has one, and the
    viewer would otherwise have only Present, which changes what you are
    looking at as well as how big it is. There are two, because the ribbon is
    hidden on the welcome screen and that is where you want to set it.
    """
    assert '<button class="toggle" id="doc-full" aria-pressed="false"' in out
    assert ('<a href="#" id="welcome-full"><i data-ic="expand"></i> '
            'Full screen</a>') not in out   # (the icon is drawn in)
    assert 'id="welcome-full"><svg class="bic"' in out
    assert " Full screen</a>" in out
    app = assets.app_js()
    assert "  function toggleFull(){" in app
    # the window, not the document feed: the deck and the welcome come too
    assert ("      else if(document.documentElement.requestFullscreen)"
            in app)
    assert "  document.addEventListener('fullscreenchange',syncFullBtn);" in app


def test_scope_copy_and_zoom_controls_are_full_size(out):
    """The scope + copy buttons are full-size, like the filters they act
    on -- and the zoom row is captioned instead of each button carrying
    its own label.
    """
    assert 'class="toggle" id="sec-scope-btn"' in out
    assert "function copyFiltersToAll" in out
    assert 'class="toggle fz-val" id="fig-size-val"' in out
    assert 'class="fgrp-cap">Figures' in out


def test_appbar_never_wraps_and_never_degrades_to_icons(out):
    """The ribbon never wraps, and compaction never hides a label.

    A second row of chrome eats the notebook's viewing space. Compaction that
    strips buttons down to bare icons makes the bar hard to read, and
    measured against the fallback font's wider text it over-compacts at full
    width and then sticks, because the bar's box does not change when the
    real font arrives. So: dense 28px buttons, stages that only tighten
    spacing or drop state words, a font-load re-fit, and a sideways scroll as
    the only overflow of last resort.
    """
    assert "--appbar-h:38px;--chrome-h:80px" in out
    assert ".appbar{display:flex;align-items:stretch;gap:3px;" \
        "flex-wrap:nowrap;" in out
    assert "justify-content:flex-start;padding-left:8px;" in out
    assert "overflow-x:auto;scrollbar-width:thin;" in out
    assert "function fitRibbon" in out
    # dense, PowerPoint-style: --ab-btn-h is the viewer button height;
    # --open-tabs-h is the title row's height, one button and its padding,
    # since the tabs sit in that row
    assert ("--ab-btn-h:28px;--ab-btn-px:5px;--ab-btn-gap:4px;"
            "--open-tabs-h:34px;}" in out)
    assert "flex:none;white-space:nowrap;height:var(--ab-btn-h);" in out
    # the stages: tighter spacing, then the redundant state words —
    # never the labels. No rule may ever hide .btxt in the ribbon.
    assert "body.rbc1 .appbar{gap:2px;}" in out
    # no stage may hide any words: not labels, not the On/Fold state words
    assert ".appbar .btxt{display:none" not in out
    assert ".appbar .tvstate{display:none" not in out
    assert "body.rbc2" not in out
    # the icon-only stage is gone: no body.rbc3 rule may exist (the string
    # survives only as fitRibbon clearing the stale class from old sessions)
    assert "body.rbc3" not in out
    # a wider window relaxes the compaction back before re-escalating,
    # and a stale rbc3 from an old session is cleared too
    assert "cl.remove('rbc1');cl.remove('rbc2');cl.remove('rbc3');" in out
    # a hidden bar measures 0 wide — never escalate against that
    assert "if(!bar||!bar.clientWidth) return;" in out
    # the bar re-fits when its width changes without a window resize
    # (rail collapse, docked builder, dragged builder edge)...
    assert "new ResizeObserver(function(){measureChrome();})" in out
    # and when the fonts land the fallback-font fit must not stick, nor what
    # the last fit learned in that face (bandFitStill)
    assert ("document.fonts.ready.then(function(){bandFitDirty=true;"
            "measureChrome();});") in out
    assert "function measureChrome" in out
    assert "'--chrome-h',h+'px'" in out


def test_keyboard_shortcuts_are_conventional_and_advertised(out):
    """Every shortcut fires its button, and is advertised twice: as a key
    chip in the control's own tooltip (data-kbd) and in Help's reference
    table. Keys follow conventions from other apps: filter initials
    P/M/C/O, R/T views, F fullscreen-present, ? help, Ctrl+B sidebar (VS
    Code), Ctrl+O open, +/-/0 sizing, and F5 to present inside the deck
    editor (PowerPoint).
    """
    assert "var APP_KEYS=[" in out
    assert "{k:'P',sel:'#tv-plots'}" in out
    assert "{k:'F',sel:'#doc-present'}" in out
    assert "{k:'Ctrl+B',sel:'#menubtn'}" in out
    assert "el.dataset.kbd=s.k" in out
    # a shortcut clicks its control, so behaviour can never drift
    assert "e.preventDefault();el.click();" in out
    # typing fields keep their keys; other modes own their own keyboards
    assert "t.closest('input,textarea,select')" in out
    # tooltip chip + Help table
    assert "kEl.className='apptip-kbd';kEl.textContent=kb;" in out
    assert ".apptip-kbd{display:inline-block;" in out
    assert "<h3>Keyboard shortcuts</h3>" in out
    assert 'class="help-keys"' in out
    # deck editor: F5 presents from the start, Shift+F5 from here,
    # +/−/0 zoom, chips on its buttons too
    assert "if(e.key==='F5'&&(mode==='edit'||mode==='create')){" in out
    assert ("[['#dc-play','Shift+F5'],['#dc-undo','Ctrl+Z'],"
            "['#dc-redo','Ctrl+Y']," in out)


def test_appbar_uses_a_compact_filter_door_without_fake_spacing(out):
    """The tab strip (File, Filters, View, the verbs, the fold) sits over one
    band of the chosen tab's groups, which never wraps. The band folds away
    and comes back from a tab, as the editor's does.
    """
    assert 'class="filter-wrap" id="filter-wrap"' in out
    assert ".filter-wrap{display:contents;}" in out
    assert ".ab-band{display:flex;flex-wrap:nowrap;align-items:stretch;" in out
    assert (".ab-band[data-tab=\"filters\"] [data-abtab=\"view\"],\n"
            ".ab-band[data-tab=\"view\"] [data-abtab=\"filters\"]"
            "{display:none!important;}") in out
    assert ("grid-template-columns:max-content max-content "
            "minmax(0,1fr) max-content;") not in out
    assert ".filter-panel[hidden]{display:none!important;}" in out
    assert "if(APP.measureChrome) APP.measureChrome();" in out
    assert "if(filterPanel) filterPanel.hidden=true;" not in out
    assert 'class="appbar-flex' not in out
    assert "body.tree-mode #ab-tree{min-width:0;}" in out


def test_filter_panel_keeps_size_stepper_and_right_view_actions(out):
    """The full panel retains zoom controls; Raw / Tree / Present stay in
    the short reader bar instead of becoming another control grid.
    """
    assert 'class="appbar-div filt-div"' not in out
    assert "APP.ribbonSizeStep=function(dir)" in out
    assert "if(!APP.ribbonSizeStep(1)) bumpFigAll(1.15);" in out
    assert "cap.textContent=isTree?'Tree':'Figures'" in out
    assert "top:calc(var(--chrome-h) + 6px)" in out
    # a centred bar slides sideways when the scrollbar comes and goes
    assert "scrollbar-gutter:stable" in out
    # In the compact reader bar the view controls are intentionally one
    # horizontal unit, aligned to the right.
    assert (
        ".vw-stack{display:flex;flex-direction:column;gap:3px;flex:none;}"
    ) in out
    # each keeps its name and is lit while its view is on
    assert "setBtnText(rawBtn" not in out and "setBtnText(treeBtn" not in out
    assert "rawBtn.setAttribute('aria-pressed',on.toString());" in out
    assert "treeBtn.setAttribute('aria-pressed',isTree.toString());" in out
    # on the tab strip, at its end, where the editor's are
    assert ".ab-tabs #ab-view .abgrp-row,.ab-tabs #ab-view .btn-grp," in out
    assert '<span class="btxt">Match notebook</span></button>' in out


def test_view_group_stays_one_unit_and_present_bar_is_one_flow(out):
    """Raw / Tree / Present are one unit and never wrap apart.

    Help and Support moved behind a "…" so the bar fits on one row, but
    nothing else is hidden behind a menu.  Present mode carries the whole
    group rather than the loose buttons, and the present bar is one
    wrapping flow (display:contents) instead of two flex items that each
    shrink and wrap inside themselves.
    """
    # no separate dark/light toggle: light and dark are themes in the palette
    # menu, beside forest and the rest
    assert 'id="theme-btn"' not in out
    assert 'id="scheme-btn"' in out
    # Raw / Tree / Full screen / Present are one unit on the right; global
    # Theme, help and support are rows of File, at the head of the title row
    assert 'class="btn-grp" id="view-grp"' in out
    assert (out.index('id="scheme-btn"') < out.index('id="view-grp"')
            < out.index('id="view-raw"'))
    assert out.index('id="doc-full"') < out.index('id="doc-present"')
    assert '<button class="toggle primary" id="doc-present"' in out
    assert 'id="app-filewrap"' in out and 'id="app-appwrap"' not in out
    assert 'id="more-btn"' not in out   # nothing hidden behind a menu
    assert ".btn-grp{display:flex" in out
    # …and present mode carries the group, not the loose buttons
    assert "'#ab-size','#ab-view'" in out
    # the present bar is one wrapping flow (display:contents), not two
    # flex items that each shrink and wrap inside themselves
    assert ("body.pbpos-top .pb-tools,body.pbpos-top .pb-own"
            "{display:contents;}" in out)
    # Outline opens the rail down the left, so it sits at the left end of
    # the bar; the bar's own buttons right-align from the one after it.
    assert "body.pbpos-top .pb-own #pb-rail{order:-1;margin-right:6px;}" in out
    assert "body.pbpos-top .pb-own #pb-move{margin-left:auto;}" in out
    # being flex items of the bar (their wrapper is display:contents) they
    # were shrunk under their labels and overprinted one another
    assert "body.pbpos-top .pb-own .toggle{flex:none;}" in out
    # Exit and the fold button are pinned out of the flow, so the flow has
    # to be padded clear of them or it renders underneath
    assert "padding-right:var(--pb-corner,232px);}" in out
    assert "'--pb-corner'" in out          # measured for real at runtime


def test_top_left_declutter_keeps_navigation_in_the_reader_bar(out):
    """Navigation is beside Filters, while conventional tabs sit in the slim
    title row above it, in that row and not a row of their own.
    """
    assert 'class="tabs-label"' not in out
    # File, then the tabs, then the verbs and the fold on the strip; Outline
    # and Variables are the View tab's Panels group, in the band
    assert (out.index('id="app-file"') < out.index('id="ab-tab-filters"')
            < out.index('id="view-grp"') < out.index('id="filters-toggle"')
            < out.index('id="menubtn"'))
    assert 'id="open-tabs-row"' in out and 'id="top-tabstrip"' in out
    assert (out.index('id="nb-filebar"') < out.index('id="open-tabs-row"')
            < out.index('class="appbar"'))
    assert 'class="tabrow-open"' not in out
    assert '--open-tabs-h:34px' in out
    assert ".appbar .menubtn{display:inline-flex;" in out


def test_chrome_toc_toggle_resizable_builder_dark_doc_no_refresh(out):
    """chrome: TOC toggle, resizable builder, dark document, tab refresh."""
    assert 'id="menubtn"' in out and "tocshow" in out
    assert 'id="dc-resize"' in out and "--dc-w" in out
    assert 'id="dc-save"' in out
    # File identity is in the utility bar above the ribbon, alongside Open /
    # Info / Reload, not repeated inside each document. It shows the name
    # only; the path is the name's tooltip
    assert 'id="nb-file-ident"' in out and 'id="nb-file-name"' in out
    assert 'id="nb-file-path"' not in out and "name.title=p||base;" in out
    assert "font:700 15px var(--sans)" in out
    assert 'class="docbar"' not in out
    assert "body:not(.light) .card" in out
    assert 'id="refresh-btn"' not in out


def test_nav_key_sits_above_the_first_section_row(doc):
    """The sidebar key sits at the TOP (before the first section row)."""
    _nav = render_nav(doc)
    assert "navkey" in _nav and _nav.index("navkey") < _nav.index("navsec-row")


def test_nav_key_legend_and_markdown_clamp(out):
    """Nav key legend + long-markdown clamp plumbing shipped."""
    assert 'class="navkey"' in out and 'class="nk k-figure"' in out
    assert "mdClampScan" in out and "mdclamp" in out
    assert "vo-xall" in out and "fullscreenchange" in out


def test_raw_notebook_view_shows_cells_as_authored(out):
    """Raw notebook view: cells as authored, directives visible."""
    assert 'id="view-raw"' in out and 'class="rawview"' in out
    assert 'class="rawcell code"' in out and "#| display: metric" in out
    assert 'class="rawcell md"' in out


# ---- the raw view embeds one copy of what the cards already carry ------

_FIG_B64 = "QmlnRmlnUGF5bG9hZA" * 40    # distinctive, base64-alphabet only


def _fig_nb() -> dict:
    return {"cells": [
        {"cell_type": "markdown", "source": "# One figure"},
        {"cell_type": "code", "id": "f1",
         "source": "#| display: figure\n#| title: Map\nplot()",
         "outputs": [{"output_type": "display_data",
                      "data": {"image/png": _FIG_B64}}]},
    ]}


def test_raw_view_does_not_duplicate_card_payloads():
    """Each figure's base64 payload is embedded once per page.

    The raw view must not re-render and re-embed every output the cards
    already carry, or every figure crosses the wire, the parser and the
    browser's memory twice (a notebook with ~28MB of figures would render a
    57.9MB page). Card outputs carry a data-jvout key and the raw view holds
    an empty .rawph placeholder that app.js fills by cloning the card's
    already-parsed node when the raw view is first opened.
    """
    page = render_html(parse_notebook(_fig_nb()), source_name="fig")
    assert page.count(_FIG_B64) == 1
    # the placeholder points at the card copy by the stamped key
    # (cell 1, output 0), and the card copy carries that key
    assert '<div class="rawph" data-jvout="c1o0"></div>' in page
    assert page.count('data-jvout="c1o0"') == 2   # card copy + placeholder
    # the client-side filler and its fallback note shipped with the page
    assert "function populateRawView" in page and "rawph-missing" in page
    # called bare (no card accounting), render_raw stays self-contained:
    # the full payload, no placeholders
    raw_alone = render_raw(_fig_nb())
    assert _FIG_B64 in raw_alone and "rawph" not in raw_alone


def test_raw_view_keeps_outputs_the_cards_drop():
    """Outputs absent from the cards stay fully embedded in the raw view.

    The raw view's contract is "the whole notebook, faithfully". Two rows
    of the decision table in card_output_keys(): a `display: hidden`
    cell's figure has no card at all, and a directive-only group member's
    stream output is filtered out of the card's code fold (empty code is
    not a step, and a single-step fold shows no step output) — both must
    arrive in the raw markup itself, never as placeholders.
    """
    hidden_b64 = "SGlkZGVuRmlndXJl" * 30
    face_b64 = "R3JvdXBGYWNl" * 30
    nb = {"cells": [
        {"cell_type": "code", "id": "h1",
         "source": "#| display: hidden\nsecret_plot()",
         "outputs": [{"output_type": "display_data",
                      "data": {"image/png": hidden_b64}}]},
        {"cell_type": "code", "id": "g1",
         "source": "#| group: g\n",
         "outputs": [{"output_type": "stream", "name": "stdout",
                      "text": "dropped from the card\n"}]},
        {"cell_type": "code", "id": "g2",
         "source": "#| group: g\n#| display: figure\nplot()",
         "outputs": [{"output_type": "display_data",
                      "data": {"image/png": face_b64}}]},
    ]}
    doc = parse_notebook(nb)
    page = render_html(doc, source_name="drop")
    # the hidden figure: no card, so its one copy is the raw view's —
    # embedded in full (it is in raw_html), never a placeholder
    assert page.count(hidden_b64) == 1
    assert hidden_b64 in doc.raw_html
    assert 'class="rawph" data-jvout="c0o0"' not in page
    # the directive-only member's stream output: same deal
    assert page.count("dropped from the card") == 1
    assert "dropped from the card" in doc.raw_html
    assert 'class="rawph" data-jvout="c1o0"' not in page
    # while the group's face figure is on its card: one copy + placeholder
    assert page.count(face_b64) == 1
    assert '<div class="rawph" data-jvout="c2o0"></div>' in page


def test_every_raw_placeholder_has_a_card_copy(out):
    """Keep-in-sync guard: every .rawph key exists in the cards half.

    card_output_keys() predicts what render_item embeds. If the prediction
    drifts, a placeholder points at nothing and the client shows the
    missing-mirror note instead of the output. So each placeholder key must
    appear exactly twice in the page: the card's stamped copy and the
    placeholder referencing it.
    """
    ph_keys = re.findall(r'class="rawph" data-jvout="([^"]+)"', out)
    assert ph_keys           # the demo notebook has card-embedded outputs
    for k in ph_keys:
        assert out.count(f'data-jvout="{k}"') == 2, k


def test_focus_mode_gone_and_toolbar_filter_order(out):
    """The retired focus-mode machinery is gone.

    What replaced it in the toolbar: content filters, a grouping divider,
    and Open moved to the tab line.  The filter order is
    plots -> markdown -> code -> output-types.
    """
    # the retired focus-mode machinery is gone
    assert "focusStem" not in out and 'id="focusbar"' not in out
    # toolbar: content filters, a grouping divider, Open moved to the tab
    # line
    assert 'class="appbar-div"' in out
    assert 'id="tab-open"' in out
    _ap = out.index('id="tv-plots"')  # filter order plots→…→output-types
    assert (_ap < out.index('id="tv-markdown"') < out.index('id="tv-code"')
            < out.index('id="ck-filter-btn"') < out.index('id="tv-output"')
            < out.index('id="ot-filter-btn"'))


def test_tree_view_replaces_document_filters_inside_the_panel(out):
    """Tree-only controls replace document filters inside the panel, while
    the permanent reader bar stays still.
    """
    assert "function syncTreeRibbon" in out
    # icon-only buttons need a width floor, not just padding:0 -- with
    # nothing to stop them they were squeezed to 9px in a tight bar
    assert "width:var(--ab-btn-h);min-width:var(--ab-btn-h);flex:none;" in out
    # Tree view removes document-only controls from the popup; it does not
    # reserve an invisible wide ribbon slot.
    assert "#ab-size{margin-left:auto;}" not in out
    assert "body.tree-mode #ab-tree{min-width:0;}" in out
    assert "'--filters-slot',w+'px'" not in out
    # the tree's own controls are available from the Filters tab, which says
    # Tree while the tree is on
    assert ("body.tree-mode .ab-band:not([data-tab=\"view\"]) #ab-tree{"
            in out)
    assert '<span class="abt-tree">Tree</span' in out
    assert 'id="ab-tree"' in out and 'id="tree-expand"' in out
    assert 'id="tree-collapse"' in out and 'id="tree-width"' in out
    assert ".abgrp[hidden]{display:none!important;}" in out


def test_lineage_sidebar_and_restorable_hash_routing(out):
    """plot-trace tabs get a real sidebar (lineage nav) and Tree view, and
    URL routing gives a unique, restorable hash per view (#/doc/<stem>,
    #/pres/...). A move inside one view uses replaceState (no back-stack
    flood); a new view pushes, so Back returns to the previous one. A
    late-mounting tab (web restore) satisfies a still-pending initial route.
    """
    assert "aria-label','Plot trace'" in out.replace('"', "'")
    # URL routing: a unique, restorable hash per view (#/doc/<stem>, #/pres/…)
    assert "function applyHash" in out and "APP.updateHash=updateHash" in out
    assert "'#/doc/'" in out and "'#/pres/'" in out
    assert "window.SemApp.deckOpen" in out and "window.SemApp.deckState" in out
    assert "window.SemApp.deckGo" in out   # move slide without reopening mode
    assert "APP.applyInitialRoute" in out and "'hashchange'" in out
    # in-app nav uses replaceState (no back-stack flood); a late-mounting tab
    # (web restore) satisfies a still-pending initial route
    assert "history.replaceState" in out and "pendingRoute" in out
    assert "document.addEventListener('sem:shell'" in out


def test_app_buttons_share_the_file_utility_line(out):
    """Global commands are grouped with document identity, not filter
    controls, and the old quick-access row is gone. They are rows of File,
    which leads the row under the identity's line.
    """
    assert (out.index('id="nb-filebar"') < out.index('id="nb-file-ident"')
            < out.index('class="appbar"') < out.index('id="scheme-btn"'))
    # Find is beside Full screen, not on the identity's line
    assert 'class="nb-file-utils"' not in out
    assert (out.index('id="ab-view"') < out.index('id="doc-find"')
            < out.index('id="doc-full"'))
    assert 'class="tabsrow nb-quickbar"' not in out
    assert '.nb-quickbar' not in out
    assert 'id="scheme-btn"' in out and 'id="vars-btn"' in out
    assert 'id="app-file"' in out and 'id="app-file-menu"' in out
    assert 'id="app-app"' not in out
    # the group's buttons came with it (the dark/light toggle is a theme in
    # the palette menu)
    for button in ('id="scheme-btn"', 'id="support-btn"', 'id="help-btn"'):
        assert button in out, button
    # every theme re-inks the button faces, not just the accents: the
    # faces read tokens, and the legacy --cyan alias resolves per element
    # (on :root it froze at the default accent and themes "only changed
    # the central page")
    assert "--btn-bg:#ffffff12; --btn-border:#ffffff40;" in out
    assert "*{--cyan:var(--accent); --cyan-deep:var(--accent-deep);" in out
    # the fourth field is the Theme menu's group
    assert "['light','light','Light','Everyday'," in out
    assert "['forest-light','light th-lforest','Forest light','Everyday'," in out


def test_icon_tokens_cannot_fail_silently():
    """The icon substituter has two failure modes that must not be silent:
    keys with digits never matched the [a-z]+ pattern (the raw token went to
    the page inert), and unknown keys returned "" (an icon was deleted and
    nothing complained). Rendering is build-time, so both stop the build and
    name the key.
    """
    import pytest

    from junoview.branding import _ICON_PATHS, icons

    assert "svg" in icons('<i data-ic="eye"></i>')          # exists now
    assert "svg" in icons('<i data-ic="palette"></i>')
    with pytest.raises(ValueError, match="no-such-icon"):
        icons('<i data-ic="no-such-icon"></i>')
    with pytest.raises(ValueError, match="Bad_Key"):
        icons('<i data-ic="Bad_Key"></i>')
    # ...and every token every template uses resolves
    import pathlib as _pl
    import re as _re
    used = set()
    root = _pl.Path(__file__).resolve().parent.parent         / "src/junoview/assets"
    for f in root.rglob("*"):
        if f.suffix in (".html", ".js"):
            used |= set(_re.findall(r'data-(?:fold-)?ic="([^"]+)"',
                                    f.read_text(encoding="utf-8")))
    assert not used - set(_ICON_PATHS), sorted(used - set(_ICON_PATHS))


def test_hidden_rail_buttons_actually_hide(out):
    """.pr-btn sets display:flex, which beats the UA [hidden] rule, so the
    original "+ New ..." buttons would keep rendering under the single
    "+ New..." button. Every base rule that sets display needs its own
    [hidden] override. This test reads the layout, not the attribute.
    """
    assert ".pr-btn[hidden]{display:none!important;}" in out
    assert '<button class="pr-btn" hidden id="pr-new"' in out


def test_the_panels_buttons_keep_their_words_in_a_narrow_window(out):
    """core.css's narrow-window rule is the old outline button's (an icon
    alone, 36 px square), and it caught all three worded buttons (Outline /
    Variables / Repository on the View tab) under 860 px, painting their words
    over one another. The ribbon's rule sizes them by their words, and its
    display has its own [hidden] override: a rendered page's Repository,
    hidden because it can do nothing there, must not be drawn."""
    core = assets.load("css/core.css")
    narrow = core[core.index("@media (max-width:860px){"):]
    assert ".menubtn{display:inline-flex;align-items:center;" \
        "justify-content:center;\n    width:36px;" in narrow
    app = assets.load("css/app.css")
    rule = app.split(".appbar .menubtn{display:inline-flex;", 1)[1]
    assert "width:auto;" in rule.split("}", 1)[0]
    assert ".appbar .menubtn[hidden]{display:none;}" in app
    for b in ('id="menubtn"', 'id="vars-btn"', 'id="files-btn"'):
        assert b in out, b
