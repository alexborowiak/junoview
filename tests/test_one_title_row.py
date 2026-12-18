"""One title row, the way PowerPoint has one.

The editor has one title row: the tabs sit in it, and New, Open and the App
menu's rows are rows of File. It is laid out like PowerPoint's title bar: the
tabs, drawn as real tabs, on the left; the command search in the middle;
Save, the readout, Autosave and undo on the right; and File leads the row
under it. The reader matches: tabs, then Info, Reload and Find, and File
leads the Outline / Filters row. Checked at 1440, 1280 and 1100 wide, with
Style and Object showing, while building, at Home and in the light theme.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def test_the_tabs_move_to_whichever_title_row_is_on_screen():
    """One node, moved and never copied: into the editor's bar while the
    slide editor is up, back into the reader's row after -- and nothing
    moves when it is already where it belongs."""
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = js_engine()
    src = lift_fn(assets.app_js(), "homeTabsRow")
    script = """
      var editing=false,moves=[];
      var document={body:{classList:{contains:function(c){
        return c==='slide-editing'&&editing;}}}};
      function bar(id){return {id:id,insertBefore:function(n,at){
        n.parentNode=this;n.nextSibling=at;moves.push(this.id);}};}
      var qatAt={parentNode:bar('deck-qat')},
          readerAt={parentNode:bar('nb-filebar')};
      function $(s){
        return s==='#deck-qat .qat-tabs-at'?qatAt
          :s==='#nb-filebar .nb-file-spacer'?readerAt:null;}
      var openTabsRow={nextSibling:readerAt},kept=0;
      function keepTabInView(){kept++;}
    """ + src + """
      homeTabsRow();                 // already in the reader's row
      editing=true;homeTabsRow();    // the editor opens
      homeTabsRow();                 // a second class change: no move
      editing=false;homeTabsRow();   // the editor closes
      console.log(JSON.stringify({moves:moves,kept:kept}));
    """
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got == {"moves": ["deck-qat", "nb-filebar"], "kept": 2}, got


def test_the_row_is_watched_from_one_place():
    js = assets.app_js()
    init = js.split("function initFilesAt(){")[1].split("\n  }\n")[0]
    assert ("    if(window.MutationObserver) new MutationObserver(homeTabsRow)\n"
            "      .observe(document.body,{attributes:true,"
            "attributeFilter:['class']});") in init
    # the editor's bar re-fits when a tab opens or closes inside it
    deck = assets.deck_js()
    assert "var otr=$('#open-tabs-row'); if(otr) qro.observe(otr);" in deck


def test_the_title_row_is_split_the_way_powerpoint_splits_it():
    """The user's pick of three, after the first try crowded the tabs in
    among File, Find and Present: tabs on the left, the command search in
    the middle, saving on the right."""
    html = assets.deck_html()
    qat = html[html.index('<div class="deck-qat" id="deck-qat"'):
               html.index('<aside class="deck-create"')]
    assert (qat.index('<span class="qat-tabs-at"></span>')
            < qat.index('id="qat-name"') < qat.index('id="rbn-search"')
            < qat.index('id="deck-status"') < qat.index('id="qat-auto"'))
    # Save is beside Present on the tab row
    assert 'id="dc-save"' not in qat
    # Search is beside saving, the middle is the tabs'; undo and redo are by
    # the zoom
    assert qat.index('<span class="deck-spring"></span>') < qat.index(
        'id="rbn-search"')
    assert 'id="dc-undo"' not in qat
    for gone in ('id="dc-file"', 'id="qat-find"', 'id="vw-full"',
                 'id="dc-play"'):
        assert gone not in qat, gone
    # no App menu on the bar: its rows are File's
    assert 'id="deck-app"' not in html
    css = assets.deck_css()
    # the tab names the deck while it is here, and the readout gives up
    # its width before the tabs do
    assert (".deck-qat:has(> .open-tabs-row:not([hidden])) .qat-name"
            "{display:none;}") in css
    assert (".deck-qat .deck-status{flex:0 4 34ch;width:auto;"
            "min-width:11ch;}") in css
    # the reader's header is not held up over the editor
    assert "body.slide-editing:has(#open-tabs-row" not in css


def test_file_leads_the_strip_and_the_verbs_close_it():
    html = assets.deck_html()
    strip = html[html.index('<div class="rbn-tabs" id="rbn-tabs"'):
                 html.index('<div class="edit-tools ribbon"')]
    assert (strip.index('id="dc-file"') < strip.index('class="rbn-tabset"')
            < strip.index('id="dc-play"') < strip.index('id="deck-zoombar"')
            < strip.index('id="rbn-fold"'))
    # Present and the zoom are the row's only verbs. Find is on Home, Full
    # screen and Auto-hide on View.
    for gone in ('id="hm-find"', 'id="qat-find"', 'id="vw-full"',
                 'id="rbn-auto"'):
        assert gone not in strip, gone
    # while building the strip shows, as File and Present alone
    deck = assets.deck_js()
    assert "    if(tabs) tabs.hidden=!editing;" in deck
    css = assets.deck_css()
    assert ".deck.creating .rbn-tabs .rbn-tabset," in css
    assert ".deck.creating .deck-qat .rbn-search{display:none;}" in css


def test_the_strip_has_its_own_rungs():
    deck = assets.deck_js()
    fit = deck.split("  function fitTabStrip(){")[1].split("\n  }\n")[0]
    for rung in ("rt-c1", "rt-c2", "rt-scroll"):
        assert f"cl.add('{rung}')" in fit, rung
    # fitted with the title row, and again when Style and Object come
    assert "    fitTabStrip();" in deck
    assert "          if(ms[i].target!==ts){scheduleQatFit();return;}" in deck
    css = assets.deck_css()
    assert ".rbn-tabs.rt-c2 .rbn-tab{padding:0 6px;font-size:12px;}" in css
    # geometry never transitions under a fitter
    assert (".rbn-tabs .dbtn{\n"
            "  transition-property:border-color,color,background-color,"
            "box-shadow;}") in css


def test_file_holds_new_open_and_the_app_in_both_views():
    page = assets.page_template()
    head = page[page.index('<header class="apptop"'):page.index("</header>")]
    # the reader's File leads the Outline / Filters row, under the tabs
    nav = head[head.index('<div class="appbar">'):]
    assert nav.index('id="app-filewrap"') < nav.index('id="menubtn"')
    reader = nav[nav.index('id="app-file-menu"'):]
    reader = reader[:reader.index("</span>")]
    deck = assets.deck_html()
    editor = deck[deck.index('id="dc-menu"'):deck.index('id="mi-del"')]
    for menu in (reader, editor):
        for row in ("Presentation", "Theme", "Support &#9829;",
                    # the editor's File has a notebook row
                    "Notebook"):
            assert row in menu, row
    assert "Poster" in reader
    # both Files make the same kinds: a project, a poster and a collection
    # too. Custom view is Filters' Save as view, and not in either
    for menu in (reader, editor):
        for row in (">Project</button>", ">Poster</button>",
                    ">Collection</button>"):
            assert row in menu, row
        for row in (">Custom view</button>", ">Folder</button>"):
            assert row not in menu, row
    # the editor's File is two columns, the dangerous pair still last
    assert 'class="dc-menu dc-menu-cols" id="dc-menu"' in deck
    css = assets.deck_css()
    assert (".dc-menu.dc-menu-cols{flex-direction:row;"
            "align-items:flex-start;gap:4px;") in css


def test_the_tabs_are_real_tabs():
    """They hang from the row's bottom edge, quiet until pointed at, and
    the one on screen wears the colour of the row under it, so it joins
    that row."""
    css = assets.app_css()
    assert ".open-tabs-row .ot-home,.top-tabstrip .tab{height:29px;" in css
    assert "border-bottom:0;border-radius:8px 8px 0 0;" in css
    assert "  background:var(--tab-on,var(--chrome-0,#0b141d));" in css
    # each row also names its own colour, for an unlit tab's X
    assert (".nb-filebar{--tab-on:var(--chrome-0,#0b141d);\n"
            "  --tab-row:var(--chrome-1,#0d1a26);}") in css
    assert ".deck-qat{--tab-on:var(--chrome-1);--tab-row:var(--chrome-0);}" \
        in assets.deck_css()


def test_the_tab_being_edited_renames_and_is_the_only_one_lit():
    deck = assets.deck_js()
    # a collection renames from its own heading, not its tab
    assert ("    if(top&&!isView&&!isCol) action.addEventListener("
            "'dblclick',") in deck
    assert "      if(!(isCur&&!deckEl.hidden&&mode==='edit')) return;" in deck
    css = assets.app_css()
    assert ("body.slide-editing .top-tabstrip .tab.current:not(.top-pres-tab)"
            in css)
    # no scrollbar in a one-button row; the tab on screen is kept in view
    assert "  align-self:stretch;overflow-x:auto;scrollbar-width:none;}" in css
    assert "  function keepTabInView(){" in assets.app_js()


def test_theme_opens_under_file_when_its_menu_has_closed():
    js = assets.app_js()
    assert ("    var wrap=btn.closest('.dc-menuwrap'),\n"
            "        door=wrap&&wrap.querySelector('[aria-haspopup=\"true\"]');"
            ) in js
    # under File whenever Theme is a row of File: the picker must hang from
    # the Theme row, not run off the bottom of a laptop screen, and is kept
    # on screen
    assert "    if(door&&door!==btn){" in js
    assert ("    var top=Math.min(r.bottom+6,innerHeight-m.offsetHeight-8);\n"
            "    m.style.top=Math.max(8,top)+'px';") in js


def test_home_shows_the_tabs_and_nothing_else():
    css = assets.app_css()
    # the hidden children by name (a universal :not() would make every Home
    # toggle restyle the page); test_style_recalc.py holds the list to the
    # markup
    assert ("body.welcoming.tabs-row-on .nb-filebar>"
            ":is(.nb-file-ident){") in css
    # Info is beside File on the ribbon's row, and never shrinks
    assert (".ab-tabs #file-dock{flex:none;display:flex;align-items:center;}"
            in css)
    assert "body.tabs-row-on .nb-file-ident{display:none!important;}" in css


def test_the_tabs_row_is_the_tabs_and_info_holds_reload():
    """The tabs row is the tabs alone: Info is next to File, Reload is in
    Info, and Find is next to Full screen."""
    page = assets.page_template()
    bar = page.split('id="nb-filebar"', 1)[1].split('<div class="appbar">',
                                                     1)[0]
    for gone in ('id="file-dock"', 'id="doc-find"', "nb-file-utils"):
        assert gone not in bar, gone
    js = assets.app_js()
    info = lift_fn(js, "wireFileInfo")
    # Reload lives in the panel, at its top beside the file's name
    assert "panel.appendChild(rel);" in info
    assert "top.className='rf-top';" in info and "if(rel) top.appendChild(rel);" \
        in info
    assert "if(path){closePanel();openPath(path);}" in info
    css = assets.load("css/app.css")
    assert ".ab-tabs #file-dock .rf-reload{display:none;}" in css
    # facts as two columns: the label quiet, in the interface's type
    core = assets.load("css/core.css")
    assert (".rf-panel .rf-row{display:grid;grid-template-columns:68px "
            "minmax(0,1fr);") in core
    assert ".rf-panel .rf-k{font:500 11.5px var(--sans);" in core
    assert ".rf-panel .rf-v{font:12.5px/1.45 var(--sans);" in core
    # Find on a repository's tab is the tab's own Find a file
    assert "if(repoFind()) return;" in js and "if(!repoFind()) findOpen(true);" \
        in js


def test_the_tour_points_at_file():
    js = assets.app_js()
    assert "    {sel:'#app-file,#help-btn',title:'Help & support'," in js
