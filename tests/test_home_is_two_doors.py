"""Home is a row of doors, and one side at a time.

Home is big doors, Presentations then Notebooks among them. The one
pressed opens its side underneath (its own buttons, Showcase on the
Presentations side and Example on the Notebooks side, then its list) and
the other side is not on screen. The choice is remembered. Home is still
a launcher, not a second presentation rail: posters and imports stay in
the library behind Open.

The doors are a row of filters, an icon over each name, All first; All is
one list of every file, and each kind's side is one list of its own,
pinned first.
"""

from __future__ import annotations

import re

from junoview import assets
from junoview.render.page import WELCOME_REVEAL, render_page


def _web() -> str:
    # a sibling test module, by its bare name: tests/ is on pytest's path
    # as a directory (pyproject: pythonpath), and `tests.…` only resolves
    # under `python -m pytest`
    from test_front_door import render_page
    return render_page([], mode="web")


def _between(page: str, start: str, end: str) -> str:
    return page[page.index(start):page.index(end)]


def test_home_is_two_doors_presentations_first():
    web = _web()
    pick = _between(web, '<div class="wk-pick"', 'class="wj-side"')
    # "Jupyter notebooks", so people are not confused. A logbook and a
    # starboard are doors of their own beside a presentation, sharing the
    # presentations' list underneath. All comes first.
    doors = [("welcome-side-all", "all", "wj-all", "All"),
             ("welcome-side-pres", "pres", "wj-pres", "Presentations"),
             ("welcome-side-log", "log", "wj-pres", "Logbooks"),
             ("welcome-side-star", "star", "wj-pres", "Starboards"),
             ("welcome-side-nb", "nb", "wj-nb", "Jupyter notebooks")]
    at = [pick.index(f'id="{d[0]}"') for d in doors]
    assert at == sorted(at)
    for did, side, panel, word in doors:
        door = pick[pick.index(f'id="{did}"'):]
        door = door[:door.index("</button>")]
        assert f'data-side="{side}"' in door, did
        assert f'aria-controls="{panel}"' in door, did
        # All is the one open as sent (app.js syncHomeSide moves it)
        pressed = "true" if side == "all" else "false"
        assert f'aria-pressed="{pressed}"' in door, did
        # an icon and its name
        assert '<span class="wk-ic"><svg class="bic"' in door, did
        assert f'<span class="wk-t">{word}</span>' in door, did
        assert "wk-pic" not in door and "wk-desc" not in door, did
    assert 'class="wk-door"' in pick


def test_a_door_is_an_icon_and_its_name_everywhere():
    """Every build's doors are icons, and no door is a box."""
    for mode in ("app", "web", "static"):
        page = render_page([], mode=mode)
        assert 'class="wk-pic"' not in page, mode
        pick = _between(page, '<div class="wk-pick"', 'class="wj-side"')
        assert pick.count('<span class="wk-ic"><svg class="bic"') == 7, mode
    css = assets.load("css/app.css")
    door = css[css.index("\n.wk-door{"):]
    door = door[:door.index("}")]
    assert "border:0" in door and "background:none" in door
    assert "white-space:nowrap" in door
    ic = css[css.index("\n.wk-ic{"):]
    ic = ic[:ic.index("}")]
    assert "50%" not in ic and "background" not in ic


def test_each_side_holds_its_own_doors_and_only_those():
    web = _web()
    pres = _between(web, 'id="wj-pres"', 'id="wj-nb"')
    nb = _between(web, 'id="wj-nb"', 'class="welcome-more"')
    own = {"pres": ("welcome-new", "welcome-import", "welcome-guides"),
           "nb": ("welcome-open", "welcome-demo")}
    for d in own["pres"]:
        assert f'id="{d}"' in pres and f'id="{d}"' not in nb, d
    for d in own["nb"]:
        assert f'id="{d}"' in nb and f'id="{d}"' not in pres, d
    # Home's second door is Open/Import, not the library
    words = {"welcome-new": "New",
             "welcome-import": "Open/Import", "welcome-open": "Open",
             "welcome-demo": "Example"}
    # every door on a side is the same box, worded and iconned
    for d, word in words.items():
        at = web.index(f'id="{d}"')
        door = web[web.rindex("<", 0, at):]
        ends = [i for i in (door.find("</button>"), door.find("</a>"))
                if i >= 0]
        door = door[:min(ends)]
        assert door.startswith(('<button class="wj-new"', '<a class="wj-new"')), d
        assert 'class="bic"' in door and word in door, d
    # New leads the presentations side: making one is the first thing
    assert pres.index('id="welcome-new"') < pres.index(
        'id="welcome-import"')
    assert 'id="welcome-presentations"' not in web
    assert "All presentations" not in pres
    # one Open for files and links, Folder in the library, and no Reopen
    # offer (test_nothing_reopens_itself.py)
    for gone in ("welcome-url", "welcome-folder", "welcome-last"):
        assert f'id="{gone}"' not in web, gone
    # the example presentations are listed under the guides, so they have
    # no button of their own
    links = _between(web, '<div class="welcome-links">', 'id="welcome-jump"')
    assert 'id="welcome-demo"' not in links
    assert 'id="welcome-examples"' not in web
    assert 'id="welcome-showcase-wrap"' not in web


def test_each_side_is_one_list_its_pins_first():
    web = _web()
    sides = {"wj-pres": ("welcome-pres-pins", "welcome-pres",
                         "wj-none-pres", "No presentations yet"),
             "wj-nb": ("welcome-nb-pins", "welcome-recent",
                       "wj-none-nb", "No Jupyter notebooks yet"),
             "wj-folder": ("welcome-folders-pins", "welcome-folders",
                           "wj-none-folder", "No projects yet")}
    for sid, (pins, recent, none, words) in sides.items():
        side = web[web.index(f'id="{sid}"'):]
        side = side[:side.index("</section>")]
        lst = side[side.index('<div class="wj-list">'):]
        assert lst.index(f'id="{pins}"') < lst.index(f'id="{recent}"') \
            < lst.index(f'id="{none}"'), sid
        # an empty list names what it would hold
        assert f'id="{none}">{words}</div>' in side, sid
        assert "Pinned</h2>" not in side and "Recent</h2>" not in side
    home = web[web.index('id="welcome-jump"'):web.index('class="lp-down"')]
    assert "wj-cols" not in home and "No pinned" not in home


def test_all_shows_until_a_kind_is_chosen_and_the_choice_is_kept(out):
    web = _web()
    assert '<section class="wj-side" id="wj-all" aria-label="All files">' \
        in web
    assert 'id="wj-pres" aria-label="Presentations"\n          hidden>' in web
    assert 'id="wj-nb" aria-label="Jupyter notebooks"\n          hidden>' \
        in web
    app = assets.app_js()
    assert "      try{homeSideNow=localStorage.getItem('junoview:home-side')" \
        in app
    assert "    try{localStorage.setItem('junoview:home-side',s);}catch(e){}" \
        in app
    assert "||homeSideNow==='all'?homeSideNow:'';" in app
    sync = app[app.index("  function syncHomeSide(){"):]
    sync = sync[:sync.index("\n  }\n")]
    # nothing chosen is All, and a list is always under the row
    assert "var chosen=homeSide(),s=chosen||'all';" in sync
    assert "w.classList.toggle('chosen',!!chosen);" in sync
    assert "if(top) top.classList.add('sided');" in sync
    assert "al.hidden=(s!=='all');" in sync
    assert "if(s==='all') renderWelcomeAll();" in sync
    # the presentations' side is Logbooks' and Starboards' too (and Notes')
    assert ("var deckSide=(s==='pres'||s==='log'||s==='star'"
            "||s==='notes');") in sync
    assert "p.hidden=!deckSide;" in sync
    assert "p.setAttribute('data-kind',s);" in sync
    assert "if(n) n.hidden=(s!=='nb');" in sync
    # every trip Home shows the side last chosen
    assert "    syncHomeSide();  /* the side last chosen */" in app
    # ...and a visitor who has chosen one is not shown All by the web
    # build's early reveal, only to see the side open in its place
    assert "'junoview:home-side'" in WELCOME_REVEAL


def test_a_sides_list_is_its_pins_then_the_rest():
    app = assets.app_js()
    pres = app[app.index("  function renderWelcomePres(){"):]
    pres = pres[:pres.index("  function homeDeckRow(p){")]
    assert "var pins=list.filter(function(p){return p.pinned;});" in pres
    # every recent one, not six (the registry keeps twelve)
    assert "var rest=list.filter(function(p){return !p.pinned;});" in pres
    assert ".slice(0,6)" not in pres
    nb = app[app.index("  function renderRecent(){"):]
    nb = nb[:nb.index("  function fillRecent(")]
    assert ".filter(function(r){return pins.indexOf(r)<0;}).slice(0,6);" in nb
    assert "fillRecent(pinHost,pins,pins);" in nb
    assert "fillRecent(host,rec,pins);" in nb


def test_recent_rows_come_from_the_deck_recent_registry(out):
    assert "APP.deckRecentNames&&APP.deckRecentNames()" in out
    assert "function savedRecentPresentationNames(){" in out
    assert "var PRESENT_RECENT_KEY=PFX+'recent-presentations';" in out


def test_open_presentations_has_library_and_folder_creation(out):
    assert 'id="presentation-hub"' in out
    assert 'id="presentation-hub-poster"' in out
    assert 'id="presentation-hub-folderform"' in out
    assert "window.SemApp.deckHub=openPresentationHub;" in out
    assert "window.SemApp.deckNewFolder=function(){" in out


def test_the_kinds_are_one_row_that_wraps_when_narrow():
    css = assets.load("css/app.css")
    assert ".wk-pick{display:flex;gap:4px;" in css
    narrow = css[css.index("@media (max-width:760px){\n  .wk-pick{"):]
    narrow = narrow[:narrow.index("}}")]
    # every filter on the screen: a second line, never a sideways scroll
    assert "flex-wrap:wrap" in narrow and "flex-direction:row" in narrow
    assert "overflow-x" not in narrow
    assert ".wj-list{display:flex;flex-direction:column;" in css
    assert ".wj-cols{" not in css


def test_the_old_shapes_and_their_rules_are_gone_together():
    web = _web()
    css = assets.load("css/app.css")
    app = assets.app_js()
    assert 'class="welcome-btns"' not in web
    for dead in (".welcome-btns{", ".welcome-btns .dbtn{",
                 ".wc-t{", ".wc-h{", ".welcome-btns .wc-wide{",
                 # the doors in each column's header, and the little
                 # mono sub-labels inside the columns
                 ".wj-doors{margin-left:auto;", ".wj-new+.wj-new{",
                 ".recent-h{", " .recent-h{"):
        assert dead not in css, dead
    # (the open dialog keeps its own 'recent' label; Home's columns are
    # named by their headings)
    assert "h.textContent='last time';host.appendChild(h);" not in app
    assert 'class="recent-h"' not in web


def test_logbooks_and_starboards_each_have_their_own_side():
    """Each kind has its own New on its own side, and each side lists its
    own kind only. Open/Import opens a Word file, so Open a Word file is
    shown on no side; All's Open menu still presses it."""
    web = _web()
    pres = _between(web, 'id="wj-pres"', 'id="wj-nb"')
    for d, word in (("welcome-newlog", "New logbook"),
                    ("welcome-opendocx", "Open a Word file"),
                    ("welcome-newstar", "New starboard")):
        at = pres.index(f'id="{d}"')
        door = pres[at:pres.index("</button>", at)]
        assert word in door and 'class="bic"' in door, d
    css = assets.app_css()
    for kind in ("log", "star"):
        for i in ("welcome-new", "welcome-servers"):
            assert f'#wj-pres[data-kind="{kind}"] #{i}' in css, (kind, i)
    assert '#wj-pres:not([data-kind="log"]) #welcome-newlog' in css
    assert "\n#welcome-opendocx,\n" in css
    # notes have their guide (tests/test_notes_and_projects_guides.py)
    assert '#wj-pres[data-kind="notes"] #welcome-guides' not in css
    assert '#wj-pres:not([data-kind="star"]) #welcome-newstar' in css
    app = assets.app_js()
    rp = app[app.index("  function renderWelcomePres(){"):]
    rp = rp[:rp.index("  function homeDeckRow(p){")]
    # and a folder is on the Folders side, not among presentations
    assert ("list=list.filter(function(p){return !p.binder&&homeKindOf(p)"
            "===want;});") in rp
    assert ("return p.kind==='logbook'?'log':p.kind==='starboard'?'star'"
            "\n      :p.kind==='notes'?'notes':'pres';") in app


def test_all_is_every_file_pinned_first_then_the_newest():
    """All lists every kind's rows as their own sides draw them, pinned
    first and then the newest, twelve before Show all; its New and Open
    are menus whose entries press each kind's own button."""
    app = assets.app_js()
    body = app[app.index("  function renderWelcomeAll(){"):]
    body = body[:body.index("\n  }\n")]
    for said in ("homeDeckRow(p)", "homeFolderRow(f,hid)",
                 "homeNbRow(p,pins,true)", "if(!p.binder)",
                 # (one taken off the list is still found by its name)
                 "if(fqAll||hid.indexOf(f.name)<0)",
                 "items.sort(function(a,b){return (b.pin-a.pin)||(b.at-a.at);});",
                 "var N=12;", "'Show all '+items.length+' files'"):
        assert said in body, said
    # each side's own repaint repaints All too
    for fn in ("renderWelcomePres", "renderWelcomeFolders", "renderRecent"):
        f = app[app.index(f"  function {fn}(){{"):]
        f = f[:f.index("\n  }\n")]
        assert "homeAllAgain();" in f, fn
    # a notebook's time is when this browser last opened it
    assert app.count("nbAtNote(") == 3
    web = _web()
    al = web[web.index('id="wj-all"'):]
    al = al[:al.index("</section>")]
    pressed = re.findall(r'data-press="([\w-]+)"', al)
    assert pressed == ["welcome-newfolder", "welcome-new", "welcome-newpost",
                       "welcome-newlog", "welcome-newstar", "welcome-newnotes",
                       "welcome-newcol", "welcome-openfolder", "welcome-import",
                       "op-tab-logbook", "op-tab-starboard", "op-tab-notes",
                       "welcome-opendocx", "welcome-open"]
    for p in pressed:
        assert web.count(f'id="{p}"') == 1, p
    assert "homeMenu($('#welcome-allnew'),$('#welcome-newmenu'));" in app
    assert "opDoor(allOpen,'nb')" in app

