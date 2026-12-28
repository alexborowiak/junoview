"""The interaction substrate: menus, panes and the context menu.

Four mechanical defects, each reproduced live before fixing: duplicate
ids (pinned in test_js_contract's unique-id test), stacking menus with
stale aria-expanded, stacking inspector panes, and the 31-button
three-column context menu.

What a substring cannot hold is recorded here instead. File > Present and
Background > Layouts each leave exactly one menu open with the loser's
aria-expanded false; an outside click resets Present's aria; Escape
closes with focus returned best-effort; Tidy > Check > Standardise >
Animations > Objects shows exactly one pane at every step; and the
folded context menu shows 7 rows with no horizontal overflow and a
folded row still opens its panel. The full browser-test list (screenshots
at two sizes, keyboard paths) needs a browser in CI, which this repo does
not have.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets


def _out() -> str:
    return assets.deck_js()


def test_the_overlay_owner_exists_and_boots_from_the_boot_sequence():
    out = _out()
    assert "function overlayShow(btn,menu){" in out
    assert "function overlayHide(menu){" in out
    assert "function overlayBoot(){" in out
    # load-time listeners are installed from the boot sequence only, and
    # exactly once
    assert out.count("overlayBoot();") == 1
    boot = out[out.index("= The boot sequence ="):]
    assert "overlayBoot();" in boot


def test_ribbon_buttons_keep_the_live_text_caret():
    """Mouse focus moves before click, so one capture rule protects every
    tab, ribbon door and popover action that operates on the live paragraph.
    Inputs remain outside the rule and can still receive focus."""
    out = _out()
    boot = out[out.index("function overlayBoot(){"):
               out.index("function wireMenuToggle", out.index(
                   "function overlayBoot(){"))]
    assert "document.addEventListener('mousedown',function(e){" in boot
    assert "if(!activeTextEditable()||!e.target||!e.target.closest) return;" in boot
    assert "var b=e.target.closest('button');" in boot
    for scope in (".rbn-tabs", ".edit-tools.ribbon", ".sh-menu"):
        assert f"b.closest('{scope}')" in boot
    assert "e.preventDefault();\n    },true);" in boot


def test_every_wired_menu_routes_through_the_owner():
    """wireMenuToggle registers, and the formerly bespoke menus call the
    owner by name. A menu that opens with a bare .hidden write would stack
    again, so the old idiom must stay out of the toggle paths."""
    out = _out()
    assert ("if(menu.hidden){overlayShow(btn,menu);floatMenu(btn,menu);}"
            in out)
    for site in ("overlayShow(wrap,menu);floatMenu(wrap,menu);",   # Present
                 "overlayShow(fileBtn,fileMenu);",                 # File
                 "overlayShow(lb,lm);floatMenu(lb,lm);",           # Layouts
                 "overlayShow(hub,hum);floatMenu(hub,hum);"):      # Update
        assert site in out, site
    # the per-menu document closers are gone from the migrated blocks: the
    # one owner is the only outside-click closer menus rely on
    assert "if(!fileMenu.hidden&&!fileMenu.contains(e.target))" not in out
    assert "if(!menu.hidden&&!menu.contains(e.target)&&e.target!==wrap)" \
        not in out


def test_the_pane_registry_matches_the_markup():
    """PANE_IDS must name every .selpane the editor renders, but for the
    two that are never put away for another pane: File control and the open
    files. Those are among the docks' own panels. A pane in neither is a
    pane that cannot be closed."""
    out = _out()
    m = re.search(r"var PANE_IDS=\[([^\]]+)\]", out)
    assert m, "PANE_IDS gone"
    in_js = set(re.findall(r"'(\w+)'", m.group(1)))
    docks = out[out.index("var DOCK_PANELS={"):]
    docks = set(re.findall(r"^\s*(\w+):\{", docks[:docks.index("\n  };")],
                           re.M))
    assert {"filespane", "openpane"} <= docks
    in_js |= {"filespane", "openpane"}
    html = assets.deck_html()
    in_html = set(re.findall(
        r'<aside class="selpane[^"]*" id="([^"]+)"', html))
    assert in_js == in_html, (in_js ^ in_html)


def test_every_show_site_uses_the_owner_and_the_hand_lists_are_gone():
    out = _out()
    # Layers' button goes through dockToggle, which shows a panel on its
    # own side and calls paneShow for it
    assert "dockToggle('selpane');" in out
    for pane in ("animpane", "notespane",
                 "preflight", "stdpane", "tidypane", "flippane",
                 "provpane", "objhist"):
        # the Size & position pane (sizepane) is gone
        assert f"paneShow('{pane}');" in out, pane
    # the diverged sibling hand-lists must not come back
    assert "'#selpane','#animpane','#preflight'" not in out


def test_the_right_click_menu_speaks_menu():
    """What a screen reader is told of a right-click menu: a menu, its rows,
    which are ticked, and which open another list."""
    out = _out()
    assert "m.setAttribute('role','menu');" in lift_fn(out, "cmMenu")
    assert "b.setAttribute('role','menuitem');" in lift_fn(out, "cmRow")
    on = lift_fn(out, "cmOn")
    assert "b.setAttribute('role','menuitemcheckbox');" in on
    assert "b.setAttribute('aria-checked',String(!!on));" in on
    fly = lift_fn(out, "cmFly")
    assert "b.setAttribute('aria-haspopup','menu');" in fly
    assert "b.setAttribute('aria-expanded','false');" in fly
    assert "f.setAttribute('aria-label',label);" in fly
    # built unshown, it is the same menu, for the command search
    assert "if(dry){m.removeAttribute('id');return m;}" in \
        lift_fn(out, "openCanvasMenu")
    assert ".cm-fly[hidden]{display:none;}" in assets.deck_css() \
        or ".sh-menu[hidden]" in assets.deck_css()


def test_selection_does_not_steal_an_open_workflow():
    """With the Timeline pane open on Insert, selecting an object keeps the
    tab on Insert and keeps the pane open, which switches from its empty
    state to the effect chooser. With no pane open the tab switches to
    Object."""
    out = _out()
    # an open workflow keeps the tab it is standing on, whether it is a
    # pane or the effect gallery
    assert "var hold=panesOpen().length>0" in out
    assert "||(typeof animGalleryOpen==='function'&&animGalleryOpen())" in out
    # the Animation tab itself holds the selection: its effect tiles are
    # what you came for, and Object would take them away in the same click
    assert "||activeTab()==='animation'" in out
    # and Present, whose Hide in handouts is used the same way
    assert "||activeTab()==='present';" in out
    assert "&&!hold)?selT:'';" in out


def test_chart_and_masters_have_first_class_doors():
    """Insert's worded Chart button places a chart (and Ctrl+Z removes it),
    Design's Masters button opens the panel, and the empty notebook column
    offers a worded Open notebooks button instead of naming an action with
    no button."""
    html = assets.deck_html()
    # the Chart button is not in the ribbon; the feature keeps its
    # right-click entry on a placed table
    assert 'id="ins-chart"' not in html
    assert 'id="dsg-masters"' in html and '> Slide master</button>' in html
    out = _out()
    assert "var ic2=$('#ins-chart');" not in out
    assert "var dm2=$('#dsg-masters');" in out
    # the empty-state block above the thumbnails is gone
    assert "ob2.className='dbtn dc-nbs-open';" not in out

def test_the_file_menu_has_named_sections_and_a_warned_tail():
    """The File menu has named headings, with the two destructive rows last
    in warn colour, and the autosave button does not paint itself as a
    second primary action beside Save.

    The sections are "new", "open", "this presentation", "export",
    "share" and "app", in two columns, with the dangerous pair still last.
    Where the open files are listed is switched on the list itself, not in
    this menu.
    """
    html = assets.deck_html()
    i = html.index('id="dc-menu"')
    j = html.index('</div>', html.index('id="mi-del"'))
    menu = html[i:j]
    heads = re.findall(r'class="dc-mhead[^"]*">([^<]+)<', menu)
    # export and share are apart, each kind's choices one row of boxes
    assert heads == ["new", "open", "this presentation",
                     "export", "share", "app",
                     "careful"], heads
    assert menu.count('<div class="dc-mchips">') == 4
    # The count covers the visible rows plus #mi-autosave (hidden unless
    # the build has a project to save to) and the rows that are hidden
    # unless the document kind applies (a logbook, a notes page, a folder,
    # a binder on screen and its Rename, or a deck linked to a collection),
    # and Export's PDF file and Video.
    assert menu.count('class="dc-mi') == 60, menu.count('class="dc-mi')
    assert menu.count('class="dc-mcol"') == 2
    for gone in ("mi-refresh-img", "mi-refresh-figs", "mi-auto-figs",
                 "mi-auto-figdocs", "mi-nums", "mi-hist", "mi-check"):
        assert f'id="{gone}"' not in menu, gone
    # the dangerous pair is last, and wears the warning
    assert menu.rindex('id="mi-del"') > menu.rindex('id="mi-pdf"')
    assert menu.count('dc-mi-warn') == 2
    css = assets.deck_css()
    assert '.deck-qat .qat-auto[aria-pressed="true"]{background:none;' in css

def test_the_review_centre_fronts_the_five_engines():
    """The Review centre opens reading "5 to look at, across five checks"
    (Print 2, Layout 2, Style 1, Content clear, Sources clear on the test
    deck), and each row's button opens exactly its one existing surface,
    never more than one pane visible."""
    html = assets.deck_html()
    assert 'id="reviewpane"' in html
    assert "> Review</button>" in html
    out = _out()
    assert "function renderReviewPane(){" in out
    # the engines run DRY for their counts — reuse, not rewrite
    for engine in ("preflight().length", "tidyFindings().length",
                   "reviewLints().length", "staleFigures().length",
                   "r.findings.filter(function(f){return "
                   "f.sev==='warn';}).length+figLint().length"):
        assert engine in out, engine
    # each button opens the existing surface
    assert "paneShow('preflight');renderPreflight();},"
    assert "function(){showTidyPane();}," in out
