"""The App group's buttons do not paint over each other.

The group at the right of the ribbon (Theme, Support, Find, Help) must not
overlap or overflow at 1440x900. Three rules had drifted from their markup:

* `#ab-app .toggle{width:34px;min-width:34px;height:34px;}` forced a
  square. Every one of those buttons holds an icon and a word, and
  `.appbar .toggle` is `white-space:nowrap` with visible overflow, so each
  label painted out of its 34px box and across the next button.
* `#help-btn{padding:0;...width:28px;}` assumed Help is icon-only, but it
  carries the word "Help".
* `#theme-btn` in the icon-only square rule matches nothing: the button is
  `#scheme-btn`.

The File group: `#tab-open` is `hidden` unless the page can really open a
file, which a shared standalone render cannot, so the group must go with
it rather than leave a "File" caption over an empty box and a divider.

Checked at 1440x900: no label paints outside its own button, no two
toolbar buttons overlap, every App button shows its word and its icon, and
the File group measures 0 wide. The ribbon still does not wrap: past its
one compaction stage it scrolls sideways.
"""

from __future__ import annotations

import re

from junoview import assets


def test_global_buttons_are_grouped_in_the_file_utility_line():
    css = assets.load("css/app.css")
    # Find is in the ribbon's row, beside Full screen
    assert ".nb-file-utils" not in css
    # The dead App ribbon group cannot leave invisible sizing rules behind.
    assert "#ab-app" not in css


def test_reader_uses_the_editor_app_menu():
    """The reader's App menu is its File menu, the same kind of menu as the
    editor's, with New and Open above the app's own rows."""
    css = assets.load("css/app.css")
    assert "#help-btn{padding:0;justify-content:center;" not in css
    page = assets.load("html/page.html")
    assert 'id="app-appwrap"' not in page and "App &#9662;" not in page
    assert 'id="app-filewrap"' in page
    assert 'help and\n support">File &#9662;</button>' in page
    # the menu holds heading <div>s, so it ends at the wrap
    menu = page.split('id="app-file-menu"')[1].split("</span>")[0]
    heads = re.findall(r'<div class="dc-mhead">([^<]+)</div>', menu)
    # the "open files" switch is on the list itself
    assert heads == ["new", "open", "app"], heads
    assert 'id="ot-open"' in menu and 'id="tab-open" hidden' in menu
    assert 'id="scheme-btn"' in menu
    assert 'id="help-btn"' in menu and ">Help</button>" in menu
    assert 'id="support-btn"' in menu
    assert "jv-files-at" not in menu and "jv-files-to" not in menu


def test_the_icon_only_square_rule_names_only_icon_only_buttons():
    """#theme-btn never existed -- the button is #scheme-btn -- and
    neither Theme nor Support is icon-only any more."""
    css = assets.load("css/app.css")
    square = css.split(".appbar .toggle.fz-step,.present-bar .toggle.fz-step")[1]
    square = square.split("}")[0]
    assert "#theme-btn" not in square
    assert "#support-btn" not in square
    assert "width:var(--ab-btn-h)" in square, "steppers still want a square"
    # ...and it is not a selector anywhere else either: it selects nothing.
    # The comment recording why it went is not a selector, so strip
    # comments before looking.
    rules = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert "#theme-btn" not in rules


def test_the_file_utility_line_hides_when_it_has_no_job():
    page = assets.load("html/page.html")
    # the server sends it in the state app.js will put it in (load-static
    # #8: no jump at boot) -- hidden with nothing open, shown with a
    # notebook, which is what refreshChrome then confirms
    assert '<div class="nb-filebar" id="nb-filebar"{bar_hidden}>' in page
    from junoview.render.page import _first_layout
    assert _first_layout(False)["bar_hidden"] == " hidden"
    assert _first_layout(True)["bar_hidden"] == ""
    css = assets.load("css/app.css")
    assert ".nb-filebar[hidden]{display:none!important;}" in css
    app = assets.app_js()
    assert "    var fileBar=$('#nb-filebar');" in app
    assert "if(fileBar) fileBar.hidden=!canOpen&&!APP.active;" in app
    # Open still hides with the same ability flag as before.
    chrome = app.split("  function refreshChrome(){")[1].split("\n  function ")[0]
    assert "if(openBtn) openBtn.hidden=!canOpen;" in chrome
    assert "nb-filebar" in chrome


def test_the_ribbon_still_refuses_to_wrap():
    """The bar compacts, then scrolls; it never wraps."""
    css = assets.load("css/app.css")
    assert ".appbar{display:flex;align-items:stretch;gap:3px;flex-wrap:nowrap;" in css
    assert "overflow-x:auto" in css
    app = assets.app_js()
    # the tab strip and the band are measured too, and the band folds its
    # least-used groups into menus before it would scroll
    assert "    var els=[tabs,band,bar,sb];\n" in app
    assert ("    var r0=els.map(function(e){return bandOver(e)?e.scrollWidth:null;});"
            in app)
    assert ("    if(r0.some(function(r){return r!==null;}))\n"
            "      cl.add('rbc1');") in app
    assert "BAND_FOLD.forEach(function(sel){" in app
    assert ".ab-band{display:flex;flex-wrap:nowrap;" in css
