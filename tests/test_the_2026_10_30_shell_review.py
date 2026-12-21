"""The shell: Home, + Open, tabs and groups, sleeping tabs, repositories,
the side list, Live servers and drag and drop.

Covered: a refresh never leaves an empty page (the address may name a
notebook opened from this computer, which cannot be opened again, so
something must be put in front); the notebooks the desktop app sends back
on every launch are unloaded; a tab's menu offers only groups that are
visible; the first-visit tour does not start over a repository's page; a
dropped file Junoview cannot open says so; several tabs can be closed at
once; an entry can leave Recent. Wording rules (name the thing, no
home-made words, no "...", no shouted capitals) apply throughout.

The pure pieces run under the JS engine (lifted from app.js, as the tab
layout's are); the wiring and the words are pinned; the server's Remove
from Recent is driven over HTTP.
"""
from __future__ import annotations

import json
import re
import threading
import urllib.request
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _app() -> str:
    return assets.load("js/app.js")


def _run(names, body: str):
    from test_collections import _node
    src = _app()
    return _node("\n".join(lift_fn(src, n) for n in names) + "\n" + body)


def _out(names, expr: str):
    return _run(names, "console.log(JSON.stringify(" + expr + "));\n")


# ---- A refresh never leaves an empty page --------------------------------

@needs_js
def test_a_refresh_with_nothing_in_front_brings_the_first_tab_forward():
    pick = ("routeFrontPick",)
    blank = {"active": False, "home": False, "servers": False,
             "group": False, "deck": False, "waits": False,
             "tabs": ["analysis", "plots"]}

    def with_(**kw):
        st = dict(blank)
        st.update(kw)
        return json.dumps(st)
    got = _out(pick, "[" + ",".join([
        "routeFrontPick(" + with_() + ")",
        # something is already on screen: nothing moves
        "routeFrontPick(" + with_(active=True) + ")",
        "routeFrontPick(" + with_(home=True) + ")",
        "routeFrontPick(" + with_(servers=True) + ")",
        "routeFrontPick(" + with_(group=True) + ")",
        "routeFrontPick(" + with_(deck=True) + ")",
        # a presentation's address waiting for the draft store
        "routeFrontPick(" + with_(waits=True) + ")",
        # no tab at all: Home shows itself (refreshChrome)
        "routeFrontPick(" + with_(tabs=[]) + ")",
        "routeFrontPick(null)"]) + "]")
    assert got == ["analysis", "", "", "", "", "", "", "", ""]


@needs_js
def test_what_a_refresh_keeps_and_what_it_says_it_lost():
    got = _out(("napKeepable", "napLostSays"), "[" + ",".join([
        "napKeepable({path:'https://x/a.ipynb'})",
        "napKeepable({path:'C:/n/b.ipynb'})",
        # opened from this computer: nothing to open it again from
        "napKeepable({path:''})", "napKeepable({})",
        # not a notebook's own tab
        "napKeepable({path:'p',trace:true})",
        "napKeepable({path:'p',collection:true})",
        "napKeepable({path:'p',version:'git:abc'})",
        "napKeepable({path:'',repo:'gh:o/r'})", "napKeepable(null)",
        "napLostSays(1)", "napLostSays(3)"]) + "]")
    assert got[:9] == ["keep", "keep", "lost", "lost", "", "", "", "", ""]
    # no "it" or "them": the message names the files
    assert got[9] == ("1 notebook opened from this computer cannot come "
                      "back after a refresh: open the notebook again")
    assert got[10] == ("3 notebooks opened from this computer cannot come "
                       "back after a refresh: open the notebooks again")


def test_the_refresh_record_counts_the_lost_and_the_route_falls_back():
    src = _app()
    keep = lift_fn(src, "napKeep")
    assert "how=napKeepable(sh)" in keep and "if(how==='lost'){" in keep
    assert ("JSON.stringify({v:1,tabs:tabs,\n"
            "      lost:lost.length,lostNames:lost})") in keep
    restore = lift_fn(src, "napRestore")
    assert "napLost=(+rec.lost>0&&+rec.lost<1000)?Math.round(+rec.lost):0;" \
        in restore
    # read before anything is registered: napRegister writes the record
    # again, with nothing lost
    assert restore.index("napLost=") < restore.index("napRegister(t)")
    # the address applied, then the fallback; once on load, and again
    # when a route that waited for the draft store is tried
    route = src[src.index("APP.applyInitialRoute=function(){"):]
    route = route[:route.index("\n  };")]
    assert route.index("tryRoute();") < route.index(
        "if(!routeWaits) routeFront();") < route.index("napLostSay();")
    tr = lift_fn(src, "tryRoute")
    assert tr.rstrip("}").rstrip().endswith("routeFront();")
    front = lift_fn(src, "routeFront")
    # the first tab in the row, as the strip shows it; a route that can
    # never be met is let go, so a tab arriving later does not jump
    assert "tabsUnits(tabsStrip())" in front
    assert "if(parts[0]==='doc'&&!APP.shells[parts[1]]) pendingRoute=null;" \
        in front
    assert "activate(pick);" in front
    say = lift_fn(src, "napLostSay")
    assert "docToast(napLostSays(n),null,null,15000);" in say


@needs_js
def test_a_presentation_opened_lets_a_waiting_notebooks_address_go():
    """The address the page opened with names a notebook a refresh could
    not bring back, and with no tab to put in front it goes on waiting. A
    presentation opened meanwhile was closed a moment after the next
    notebook arrived, the address applied at last."""
    got = _run(("routeParse", "updateHash"), """
var routeReady=true,pendingRoute='#/doc/sea_ice-2',said=[],deck=null,
  atServers=false,atRefs=false,atHome=false,atGroup='',
  APP={order:[],shells:{},active:'',deckState:function(){return deck;}};
function setHash(h){said.push(h);}
var out=[];
// a notebook's own stamp leaves the address waiting
updateHash();out.push(pendingRoute);
// a presentation on screen lets a notebook's address go...
deck={name:'talk',slide:1};updateHash();out.push(pendingRoute);
// ...and never a presentation's own, which the draft store answers
pendingRoute='#/pres/talk/s2';updateHash();out.push(pendingRoute,said);
console.log(JSON.stringify(out));
""")
    assert got == ["#/doc/sea_ice-2", None, "#/pres/talk/s2",
                   ["#/", "#/pres/talk/s2", "#/pres/talk/s2"]]


@needs_js
def test_a_waiting_address_is_applied_when_its_own_tab_is_here():
    """The address was applied a moment after ANY notebook arrived. Naming
    one that was not there, it closed whatever was open and was let go, in
    the instant before a presentation just opened had written its own."""
    got = _out(("routeParse", "routeMet"), "(function(){"
               "APP={shells:{sea_ice:{}}};"
               "return ['#/doc/sea_ice','#/doc/sea_ice-2','#/doc/',"
               "'#/pres/talk/s2','#/home','#/repo/gh%3Ao%2Fr',''].map("
               "routeMet);})()")
    assert got == [True, False, True, True, True, True, True]
    src = _app()
    timer = src[src.index("document.addEventListener('sem:shell'"):]
    timer = timer[:timer.index("\n  });")]
    assert timer.index("if(!pendingRoute||!routeMet(pendingRoute)) return;") \
        < timer.index("applyHash(pendingRoute);")


# ---- Notebooks never shown are timed too ---------------------------------

def test_every_tab_not_on_screen_is_timed_once_at_boot():
    src = _app()
    boot = src[src.index("/* ================= boot: mount shells"):]
    assert boot.index("napRestore();") < boot.index("napPlan();")
    # a notebook never shown keeps its saved layout as it was (napShell)
    assert "if(!sh.lazy){delete saveFor[stem];saveLayout(stem);}" in \
        lift_fn(src, "napShell")


# ---- A tab's menu offers only the groups on screen -----------------------

@needs_js
def test_a_tabs_menu_lists_only_groups_with_a_tab_open():
    lay = json.dumps({
        "order": ["a", "b", "c"],
        "groups": [{"id": "g1", "name": "Open one", "colour": "blue",
                    "folded": False},
                   {"id": "g2", "name": "Closed tabs only", "colour": "red",
                    "folded": False},
                   {"id": "g3", "name": "Mine", "colour": "green",
                    "folded": False}],
        # g2 is kept for closed tabs or a closed repository
        "of": {"a": "g1", "gone": "g2", "c": "g3"}})
    got = _out(("tabsGroupsOpen",),
               "[tabsGroupsOpen(" + lay + ",['a','b','c'],'g3')"
               ".map(function(g){return g.id;}),"
               "tabsGroupsOpen(" + lay + ",['b'],'')"
               ".map(function(g){return g.id;}),"
               "tabsGroupsOpen(" + lay + ",['a','c'],'')"
               ".map(function(g){return g.id;})]")
    assert got == [["g1"], [], ["g1", "g3"]]
    menu = lift_fn(_app(), "tmOpen")
    assert "tabsGroupsOpen(lay,now0.u.keys,cur).forEach(function(g){" in menu
    assert "lay.groups.forEach(function(g){" not in menu


# ---- The first-visit tour waits for a notebook in front ------------------

def test_the_notebook_tour_never_starts_over_a_page_opened_behind():
    # the tour never starts by itself, neither over a page opened behind
    # nor over the first notebook in front; Home plays its introduction
    app = _app()
    assert "function maybeAutoTour" not in app
    assert "document.addEventListener('sem:activate',maybeAutoTour);" \
        not in app
    assert "tourStart('notebook');" not in app


# ---- A file Junoview cannot open says so ---------------------------------

@needs_js
def test_what_cannot_be_opened_is_named():
    got = _out(("andList", "cannotOpenSays"), "[" + ",".join([
        "cannotOpenSays(['notes.py'],[])",
        "cannotOpenSays(['a.py','b.pdf'],[])",
        "cannotOpenSays(['a.py','b.pdf','c.docx','d.zip','e.png'],[])",
        "cannotOpenSays([],['data'])",
        "cannotOpenSays(['x.py'],['one','two'])"]) + "]")
    assert got == [
        "Junoview cannot open notes.py",
        "Junoview cannot open a.py and b.pdf",
        "Junoview cannot open a.py, b.pdf, c.docx and 2 more",
        "Junoview cannot open the folder “data”: drop the files from "
        "inside the folder instead",
        "Junoview cannot open x.py, the folder “one” and the folder “two”: "
        "drop the files from inside the folders instead"]


def test_a_drop_and_a_choice_say_what_they_could_not_open():
    src = _app()
    drop = src[src.index("window.addEventListener('drop',function(e){"):]
    drop = drop[:drop.index("\n    });\n  }")]
    # a folder is known by its entry, asked for inside the event
    assert "it.webkitGetAsEntry()" in drop and "en.isDirectory" in drop
    # a renamed save goes to the importer, as From this computer does
    assert "odd.filter(function(f){return SAVE_RE.test(f.name);})" in drop
    assert "docToast(cannotOpenSays(no,folders),null,null,7000);" in drop
    assert "var SAVE_RE=/\\.(html?|json)$/i;" in src
    files = lift_fn(src, "webOpenFiles")
    assert "} else if(SAVE_RE.test(f.name)){" in files
    assert "} else no.push(f.name);" in files
    assert "if(no.length) docToast(cannotOpenSays(no,[]),null,null,7000);" \
        in files


# ---- Several tabs closed at once -----------------------------------------

@needs_js
def test_closing_others_and_a_groups_tabs_picks_the_right_ones():
    lay = json.dumps({"order": [], "groups": [
        {"id": "g1", "name": "G", "colour": "blue", "folded": False}],
        "of": {"nb:b": "g1", "nb:c": "g1", "nb:gone": "g1"}})
    keys = ["nb:a", "nb:b", "nb:c", "pres:talk", "repo::gh:o/r"]
    got = _out(("tcOthers", "tcGroupOf", "andList", "tcAsk"), "[" + ",".join([
        "tcOthers(" + json.dumps(keys) + ",'nb:b')",
        # only the group's OPEN tabs, in the strip's order
        "tcGroupOf(" + lay + "," + json.dumps(keys) + ",'g1')",
        "tcGroupOf(" + lay + "," + json.dumps(keys) + ",'')",
        "tcAsk(['a','b','c','d','e'],'tab',true)",
        "tcAsk(['x','y','z','w'],'notebook',false)"]) + "]")
    assert got[0] == ["nb:a", "nb:c", "pres:talk", "repo::gh:o/r"]
    assert got[1] == ["nb:b", "nb:c"]
    assert got[2] == []
    assert got[3] == {"title": "Close 5 tabs?",
                      "what": "Closes “a”, “b”, “c” and 2 more. "
                              "Presentations stay saved.",
                      "ok": "Close 5 tabs", "cancel": "Cancel"}
    # presentations are mentioned only where one is closing
    assert got[4] == {"title": "Close 4 notebooks?",
                      "what": "Closes “x”, “y”, “z” and 1 more.",
                      "ok": "Close 4 notebooks", "cancel": "Cancel"}


def test_each_tab_closes_by_its_own_close_and_more_than_three_ask():
    src = _app()
    close = lift_fn(src, "tcClose")
    # found again each time (a close redraws the strip), and pressed:
    # whatever one close asks -- a presentation with changes -- it asks
    assert "var el=tabsUnits(s).el[k];" in close
    assert "el.querySelector('.tab-b,.pr-del')" in close and "x.click();" in close
    assert "if(keys.length<=3){go();return;}" in close
    assert "window.SemAskYes(tcAsk(names,noun||'tab',pres),function(y){" \
        in close
    # a tab's right-click: Close tab, Close other tabs, its group's
    menu = lift_fn(src, "tmOpen")
    for row in ("row('exit','Close tab',",
                "row('exit','Close other tabs',",
                "row('exit','Close the tabs in “'+(mine.name||'unnamed')+'”',"):
        assert row in menu, row
    assert menu.index("Unload notebook to save memory") < menu.index(
        "'tm-sep'") < menu.index("'Close tab'")
    # only where the tab can be closed at all
    assert "if(el.querySelector('.tab-b,.pr-del')){" in menu
    # the group's panel and its page
    page = assets.page_template()
    for bid, words in (("tg-close", "<span>Close tabs</span>"),
                       ("gp-close", "Close tabs</button>")):
        b = page[page.index(f'id="{bid}"'):]
        b = b[:b.index("</button>") + len("</button>")]
        assert words in b and 'data-ic="exit"' in b, bid
        assert 'title="Close every tab in this group"' in b, bid
    boot = lift_fn(src, "tabsBoot")
    assert "var tcl=$('#tg-close');" in boot
    assert "tcClose(keys,'tab',null,function(){" in boot
    gp = lift_fn(src, "gpBoot")
    assert "tcClose(tcGroupKeys(id),'tab',null,function(){" in gp
    assert "if(atGroup===id) gpOff();" in gp
    # and a repository's page closes its notebooks, staying open itself
    shell = lift_fn(src, "rpShell")
    assert "fpBtn('','exit','Close notebooks','Close every notebook '" in shell
    # (its notebooks: the group's tabs and the ones it opened)
    assert "return k.indexOf('nb:')===0;});" in shell
    assert "tcClose(ks,'notebook');" in shell
    line = lift_fn(src, "rpGroupLine")
    assert "rt.grpClose.disabled=!n;" in line


# ---- Remove from Recent --------------------------------------------------

@needs_js
def test_remove_from_recent_takes_one_off_and_keeps_the_order():
    got = _out(("recentDrop",), "[recentDrop(['a','b','c','b'],'b'),"
               "recentDrop(['a'],'z'),recentDrop(null,'a')]")
    assert got == [["a", "c"], ["a"], []]


def test_remove_from_recent_is_on_homes_and_opens_recent_rows():
    src = _app()
    x = lift_fn(src, "recentX")
    assert "b.title='Remove from Recent';" in x
    assert "b.setAttribute('aria-label','Remove from Recent');" in x
    assert "recentForget(p);" in x
    forget = lift_fn(src, "recentForget")
    assert "repoScope()+':recent-repos'" in forget
    assert "localStorage.setItem(WEBKEY+':recent'" in forget
    assert "api('/api/unrecent',{path:p})" in forget
    # Home's Recent column: a pinned row is unpinned instead
    fill = lift_fn(src, "homeNbRow")   # the row builder
    assert "if(pins.indexOf(p)<0) b.appendChild(recentX(p,'recent-x'));" \
        in fill
    css = assets.load("css/app.css")
    assert ".recent-x{flex:none;width:20px;height:20px;" in css


@pytest.fixture
def server(tmp_path):
    from junoview.server.app import _Server
    from junoview.server.routes import _make_handler
    from junoview.server.state import _AppState

    state = _AppState(tmp_path)
    httpd = _Server(("127.0.0.1", 0), _make_handler(state))
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", state, tmp_path
    httpd.shutdown()
    httpd.server_close()


def test_the_app_takes_a_path_off_recent_and_leaves_the_open_list(server):
    base, state, root = server
    a, b = str(root / "a.ipynb"), str(root / "b.ipynb")
    state.note_open(a)
    state.note_open(b)
    assert state.recent == [b, a] and state.open == [a, b]
    req = urllib.request.Request(
        f"{base}/api/unrecent?t={state.token}",
        data=json.dumps({"path": a}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        assert json.loads(r.read()) == {"ok": True}
    assert state.recent == [b] and state.open == [a, b]
    # written down, so the next launch's page has it gone too
    saved = json.loads(Path(state.project_path).read_text("utf-8"))
    assert saved["recent"] == [b] and saved["open"] == [a, b]
    # a path not on the list writes nothing
    before = Path(state.project_path).stat().st_mtime_ns
    state.note_unrecent(str(root / "never.ipynb"))
    assert Path(state.project_path).stat().st_mtime_ns == before


# ---- 8. One opener --------------------------------------------------------

def test_the_doors_open_plus_open_at_their_own_tab():
    src = _app()
    door = lift_fn(src, "opDoor")
    # under the door when it is on screen, else + Open, else the top
    assert "[$('#ot-plus'),$('#pr-plus')].filter(vis)[0]||null" in door
    assert "opOpen(at,tab);" in door
    op = lift_fn(src, "opOpen")
    assert "var t=want||opTab();" in op
    assert "opFrom=btn||null;" in op
    # File > Open > Notebook, Ctrl+O (they press #tab-open), Home's Open
    assert ("if(openBtn) openBtn.addEventListener('click',function(e){\n"
            "      e.stopPropagation();opDoor(openBtn,'nb');});") in src
    assert ("if(wOpen) wOpen.addEventListener('click',function(e){\n"
            "      e.stopPropagation();opDoor(wOpen,'nb');});") in src
    # Home's and File's Repository
    rb = lift_fn(src, "repoBoot")
    assert "e.stopPropagation();opDoor(b,'repo');});" in rb
    assert "rpPick();" not in rb
    # what the dialogs offered is here: the app's folder list stays the
    # Open dialog, which + Open's From this computer opens
    assert "else showDlg();" in lift_fn(src, "opBoot")
    page = assets.page_template()
    pop = page[page.index('id="op-nb-file"'):]
    assert "drop files anywhere in this window" in \
        re.sub(r"\s+", " ", pop[:pop.index("</button>")])


# ---- Words and layout ----------------------------------------------------

def test_the_headings_are_words_in_the_sans_font():
    css = assets.load("css/app.css")
    for sel in (".tg-p-h{", ".gp-table th{", ".sv-sub{", ".sv-lab{",
                ".sv-facts dt{", ".odlg-recent-h{", ".rp-sec{",
                ".presentation-hub-columns h3{"):
        rule = css[css.index(sel):]
        rule = rule[:rule.index("}")]
        assert "font:600 11px var(--sans)" in rule, sel
        assert "letter-spacing:0" in rule and "text-transform:none" in rule, \
            sel
        assert "var(--mono)" not in rule and "uppercase" not in rule, sel
    src = _app()
    assert "h.textContent='Recent';host.appendChild(h);" in \
        lift_fn(src, "renderDlgRecent")
    # a link on Home's row never breaks in two (390px: "Install app")
    rule = css[css.index(".welcome-links a{"):]
    assert "white-space:nowrap;" in rule[:rule.index("}")]


def test_no_status_or_label_ends_in_an_ellipsis():
    src = _app()
    for word in ("Asking the server…", "Working…", "Checking…",
                 "Connecting…", ">loading…<"):
        assert word not in src, word
    assert "svEl('p','sv-note','Asking the server')" in src
    assert "ok.textContent='Connecting';" in src
    assert '<div class="ckf-empty vers-load">Loading</div>' in src


def test_the_words_name_the_thing():
    src, page = _app(), assets.page_template()
    # what a person reads: the markup without its comments
    flat = re.sub(r"\s+", " ", re.sub(r"<!--.*?-->", "", page, flags=re.S))
    # what was said, as the code said it (comments may keep their words)
    gone = ("Go to its tab", "Open it and read its figures",
            "'Read it again from its link'", "'Read it again from disk'",
            "refresh that'", "'Stop it'", "'Keep it running'",
            "'Remove it'", "'Keep it'", "Shared on it", "Could not stop it",
            "sharing it:", "This notebook’s: ", "or a repository’s",
            "+' open from it'", "Nothing open from it", "Filter each "
            "notebook on '", "Untick them all", "'Its folders, and",
            "anything like “", "open it behind", "Pin it, so it never",
            "Nothing pinned yet", "'None yet'", "Load it again",
            "Unload it to save memory", "cells folded away'",
            "Fold its cells", "'Unfold", "'● Live'", "returns to live'",
            "only Safari can")
    for g in gone:
        assert g not in src, g
    for g in ("Nothing pinned<", "Nothing recent<", "start screen",
              "welcome screen", "Make it big enough", "Open or create",
              "Tabs at side, at the top row"):
        assert g not in flat, g
    # "...until you open one": File's Repository, Home's, the dialog's
    for bid in ("file-repo", "welcome-repo", "repodlg"):
        b = flat[flat.index(f'id="{bid}"'):]
        b = b[:b.index("</button>") if bid != "repodlg"
              else b.index('id="rpd-err"')]
        assert "until you open a file" in b and "open one" not in b, bid
    for want in ("'Switch to this tab'", "'Opens the presentation and "
                 "updates its figures'", "'Reload this notebook from its "
                 "link'", "'Reload this notebook from disk'",
                 "'Refresh the notebook this plot trace comes from'",
                 "ok:'Stop server',cancel:'Keep running'",
                 "ok:'Remove server',\n        cancel:'Cancel'",
                 "'Shared presentations'", "row('Current file',",
                 "'Load notebook again'", "return on?'Unpin':'Pin';",
                 "'Expand the group':'Collapse the group'",
                 "'\\nCollapse its cells'", "Turn off group '\n      "
                 "+'filtering'", "'Untick every file'",
                 "'No file name contains “'", "'Desktop app: Windows only "
                 "for now.'", "Add to Home Screen.',\n        'Safari can "
                 "do this, and so can Chrome and Edge on iOS 16.4"):
        assert want in src, want
    for want in ("Go to Home. Nothing is closed.",
                 "Open a notebook, presentation or repository: new, pinned "
                 "or recent",
                 "Live servers: start, stop or connect a server, and see "
                 "what each server is sharing",
                 "Share a presentation live through a live server",
                 # (Home's players name each feature:
                 # tests/test_home_page.py)
                 "until you open a file", "File &rsaquo; Tabs at the side "
                 "brings this list "
                 "back", "A short tour of where you are: Home, a notebook or "
                 "the slide editor", "Rename, recolour, collapse or ungroup "
                 "this group", "Collapse the group to its label (its tabs "
                 "stay open)", '<h2 id="presentation-hub-title">All '
                 'presentations</h2>', "No presentations yet",
                 "No Jupyter notebooks yet"):
        assert want in flat, want
    # four entry points to one dialog, one name (the editor's File > Open
    # keeps its short Presentation); Home's is Open/Import, a folder's files
    # and the Files pane's list every kind, so they are Open
    for door, words in (("pr-library", "All presentations"),
                        ("pj-library", "</i> Open")):
        b = page[page.index(f'id="{door}"'):]
        assert words in b[:b.index("</button>")], door
    rt = assets.load("js/web-runtime.js")
    assert "Python could not start in this browser. Reload to try again." \
        in rt
    assert "Reload to retry" not in rt


def test_the_side_lists_new_menu_is_presentation_and_collection():
    page = assets.page_template()
    menu = page[page.index('id="pr-newmenu"'):]
    menu = menu[:menu.index("</div>")]
    rows = re.findall(r'data-for="([^"]+)">([^<]+)</button>', menu)
    # the kinds File's New and Home's New offer, each pressing its own
    # real button
    assert rows == [("welcome-newfolder", "Project"),
                    ("pr-new", "Presentation"), ("pr-newpost", "Poster"),
                    ("pr-newlog", "Logbook"),
                    ("pr-newstar", "Starboard"), ("pr-newnotes", "Notes"),
                    ("pr-newcol", "Collection")]
