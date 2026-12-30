"""Sheet tabs along the bottom of the editor.

Each presentation of a talk is a tab, like sheets in a spreadsheet. The bar
stands under the slide, or down a panel at a side, and can auto-hide
(05b-docks.js). A copy of a talk can be made with every part unlinked
("deep copy").

shtTabs (the runs as tabs) and partsUnlinkedCopy (against a stub talk) run
under the JS engine; the wiring is pinned as text.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node(src + "\n" + body)


def _r(rid, at, n, name="", part=False, deck=""):
    return {"id": rid, "name": name, "at": at, "n": n, "part": part,
            "deck": deck, "color": ""}


@needs_js
def test_one_tab_per_run_and_the_talks_own_named_after_it():
    runs = [_r("", 0, 2), _r("s1", 2, 3, "Methods", True, "methods deck"),
            _r("s2", 5, 1, "Results"), _r("", 6, 2)]
    tabs = _run(("shtTabs",), "console.log(JSON.stringify(shtTabs("
                + json.dumps(runs) + ",3,'Thesis')));\n")
    assert [t["name"] for t in tabs] == ["Thesis", "Methods", "Results",
                                         "Thesis (2)"]
    assert [t["key"] for t in tabs] == [":0", "s1", "s2", ":1"]
    assert [t["part"] for t in tabs] == [False, True, False, False]
    assert tabs[1]["deck"] == "methods deck"
    # the run the slide on screen is in, and only it
    assert [t["on"] for t in tabs] == [False, True, False, False]


@needs_js
def test_a_deck_with_no_sections_is_one_tab():
    tabs = _run(("shtTabs",), "console.log(JSON.stringify(shtTabs("
                + json.dumps([_r("", 0, 7)]) + ",0,'talk')));\n")
    assert len(tabs) == 1 and tabs[0]["name"] == "talk" and tabs[0]["on"]


@needs_js
def test_the_setting_reads_safely():
    """A stored record of the panels that is half there, or nonsense, reads
    as a whole one: every panel on a side that can take it."""
    head = _deck()
    a = head.index("  var DOCK_PANELS={")
    b = head.index("  var dockSt=null;", a)
    src = head[a:b]

    def norm(stored):
        from test_collections import _node
        return _node(src + "\nconsole.log(JSON.stringify(dockNorm("
                     + json.dumps(stored) + ")));")
    plain = norm(None)
    assert plain["side"]["openpane"] == "bottom"
    assert plain["side"]["film"] == "left" and plain["open"]["left"] == "film"
    assert plain["auto"] == {"left": False, "right": False, "bottom": False}
    assert norm("bad") == plain and norm([]) == plain
    got = norm({"side": {"film": "bottom", "selpane": "bottom",
                         "jnpane": "right"},
                "auto": {"bottom": True}, "open": {"right": "jnpane"},
                "w": {"left": 5000, "right": 300}})
    # Layers cannot go along the bottom; what a side shows is on that side
    assert got["side"]["selpane"] == "right"
    assert got["side"]["film"] == "bottom" and got["open"]["left"] == ""
    assert got["open"]["right"] == "jnpane" and got["auto"]["bottom"] is True
    assert got["w"] == {"left": 0, "right": 300}
    # every panel has a place in the order, whatever was stored
    assert sorted(got["order"]) == sorted(got["side"])


@needs_js
def test_settings_from_before_the_panels_had_one_record_are_kept():
    """Where the panes stood was kept a key at a time. They are read into
    the one record, so nobody's panels move or come back."""
    from test_collections import _node

    head = _deck()
    a = head.index("  var DOCK_PANELS={")
    b = head.index("  var dockSt=null;", a)

    def read(keys):
        return _node(head[a:b] + "\nvar K=" + json.dumps(keys)
                     + ";console.log(JSON.stringify(dockNorm(dockFromKeys("
                       "function(k){return K[k]||null;},'s'))));")
    plain = read({})
    assert plain["side"]["selpane"] == "right"
    assert plain["off"]["citepane"] and not plain["off"]["selpane"]
    got = read({"jv-pane-sides": json.dumps({"selpane": "left"}),
                "jv-pane-hidden": json.dumps({"animpane": 1}),
                "jv-pane-auto": json.dumps({"notespane": 1}),
                "jv-refs-pane-tab": "1", "junoview:files-side": "right",
                "jv-deck-filmw:s": "300",
                "junoview:sheets": json.dumps({"auto": True})})
    assert got["side"]["selpane"] == "left"
    assert got["side"]["filespane"] == "right"
    assert got["off"]["animpane"] and not got["off"]["citepane"]
    assert got["auto"] == {"left": False, "right": True, "bottom": True}
    assert got["w"]["left"] == 300
    # the thumbnails were at the right, with the open files' bar put away
    got = read({"jv-film-side": "right",
                "junoview:presentations": json.dumps({"bottom": False})})
    assert got["side"]["film"] == "right" and got["open"]["right"] == "film"
    assert got["shut"]["openpane"]
    # nonsense in a key is nothing at all
    assert read({"jv-pane-sides": "{bad", "junoview:sheets": "7"}) == plain


_STUB = """
var toastSaid='',stored={},opened=[];
function toast(m){toastSaid=m;}
function deep(o){return JSON.parse(JSON.stringify(o));}
function savedByName(n){return n==='Thesis (embedded)';}
function loadDraft(){return null;}
function draftSet(n,s){stored[n]=JSON.parse(s);return true;}
function noteSessionOpen(n){opened.push(n);}
function renderPresTabs(){}
function renderPresentationHub(){}
function partIds(){return Object.keys(pres.sections).filter(function(k){
  return pres.sections[k].link;});}
function partSource(n){return {name:n,col:{name:'climate'}};}
var pres={name:'Thesis',col:{name:'climate'},
  sections:{s1:{name:'Methods',link:{deck:'methods',sig:'x'}},
            s2:{name:'Results'}},
  masters:{m1:{name:'A'},m2:{name:'B',lk:1}},
  slides:[{sec:'',annots:[{k:'text',lock:1}]},
          {sec:'s1',lk:'s1',ci:'b1',annots:[{k:'text',lock:1,lkLock:1},
                                    {k:'rect',lock:'pos',lkLock:'pos'}]},
          {sec:'s1',annots:[{k:'text'}]},
          {sec:'s2',annots:[]}]};
var talkBefore=JSON.stringify(pres);
var made=partsUnlinkedCopy();
console.log(JSON.stringify({made:made,copy:stored[made],opened:opened,
  talkSame:JSON.stringify(pres)===talkBefore,said:toastSaid}));
"""


_FREE = ("partsUnlinkedCopy", "partFree", "partUnlockAnnot", "cpsColOf",
         "cpsCome", "cpsUnlinkSlide", "cpsUnlinkBox")


@needs_js
def test_a_copy_with_every_part_unlinked_leaves_the_talk_linked():
    out = _run(_FREE, _STUB)
    # the first free name: "(embedded)" is taken, so "(embedded) 2";
    # "embedded" is the word for a part made the talk's own
    assert out["made"] == "Thesis (embedded) 2"
    cp = out["copy"]
    assert cp["name"] == "Thesis (embedded) 2"
    # no link on any section, no slide marked as a part's
    assert all("link" not in s for s in cp["sections"].values())
    assert all("lk" not in s for s in cp["slides"])
    # the locks the link made are given back exactly; a lock of the
    # talk's own (slide 0) and an unlocked box are left as they were
    assert cp["slides"][1]["annots"] == [{"k": "text"},
                                         {"k": "rect", "lock": "pos"}]
    assert cp["slides"][0]["annots"] == [{"k": "text", "lock": 1}]
    # made from the collection this talk is made from, its slide still is;
    # made from another, it shows nothing of this one's
    assert cp["slides"][1]["ci"] == "b1"
    other = _run(_FREE, _STUB.replace("{name:n,col:{name:'climate'}}",
                                      "{name:n,col:{name:'ocean'}}"))
    assert "ci" not in other["copy"]["slides"][1]
    # a master a part brought is the copy's own now
    assert cp["masters"] == {"m1": {"name": "A"}, "m2": {"name": "B"}}
    # open beside the talk, which is untouched and still linked
    assert out["opened"] == ["Thesis (embedded) 2"] and out["talkSame"]


@needs_js
def test_a_talk_with_no_parts_is_told_so():
    body = _STUB.replace("link:{deck:'methods',sig:'x'}", "x:1")
    out = _run(_FREE, body)
    assert out["made"] == "" and "no linked slides" in out["said"]


def test_the_bar_sits_under_the_slide_with_words_and_icons():
    html = assets.load("html/deck.html")
    wrap = html[html.index('class="deck-stagewrap"'):]
    assert wrap.index('id="deck-stage"') < wrap.index('id="deck-sheets"')
    bar = html[html.index('id="deck-sheets"'):]
    bar = bar[:bar.index("\n  </div>")]
    assert 'role="tablist"' in bar and 'id="sht-tabs"' in bar
    # words plus icons, never icon-only
    assert '<i data-ic="plus"></i> Add</button>' in bar
    assert 'class="sht-zoom" id="sht-zoom"' in bar
    assert 'id="sht-cfg"' not in bar
    # hiding the bar is on the bar, as it is on a panel's head
    assert 'data-dock-auto="openpane"' in bar
    assert 'data-dock-shut="openpane"' in bar
    # the copy has a File row too
    assert 'id="mi-unlinked"' in html


def test_the_part_and_its_boot():
    i = assets.DECK_PARTS.index
    assert i("57b-project-list") < i("57c-sheets") < i("99-boot")
    boot = assets.load("js/deck/99-boot.js")
    assert boot.index("projectListBoot();") < boot.index("shtBoot();")
    sb = lift_fn(_deck(), "shtBoot")
    for bit in ("#sht-tabs", "#sht-add", "#deck-sheets",
                "menuAction('#mi-unlinked',partsUnlinkedCopy)",
                "renameSection(b.dataset.id)",
                # the pointer's drag and the keyboard, not the browser's
                # own drag and drop
                "host.addEventListener('pointerdown',shtDown);",
                "host.addEventListener('keydown',shtKey);",
                "#sht-more", "requestAnimationFrame(shtFit);});",
                # the bar too: a project's tabs are only as wide as the
                # ones that show
                "ro.observe(host);", "ro.observe(bar);",
                "host.addEventListener('scroll',shtMoreSync"):
        assert bit in sb, bit
    show = lift_fn(_deck(), "shtShow")
    for bit in ("#deck-zoombar", "#sht-zoom", "#rbn-auto-top",
                "home.insertBefore(zoom,top)", "want.appendChild(zoom)"):
        assert bit in show, bit
    for gone in ("dragstart", "dragover", "'drop'"):
        assert gone not in sb, gone
    assert "draggable" not in lift_fn(_deck(), "shtTab")


# ---- The bar ------------------------------------------------------------

def _slides_run(body, slides, cur=0):
    """shtMoveRun over a stub talk: `slides` are section ids ('' for the
    talk's own); prints the order after and the slide on screen."""
    pre = ("var pres={slides:" + json.dumps(
        [{"id": i, "sec": s} for i, s in enumerate(slides)])
        + "},cur=" + str(cur) + ",calls=[];\n"
        "function normSections(){calls.push('norm');}\n"
        "function markDirty(){calls.push('dirty');}\n"
        "function refresh(){calls.push('refresh');}\n")
    return _run(("shtMoveRun",), pre + body
                + "console.log(JSON.stringify({order:pres.slides.map("
                "function(s){return s.id;}),cur:cur,calls:calls}));\n")


@needs_js
def test_a_run_moves_with_all_its_slides_and_the_slide_on_screen_stays():
    # [own 0-1][A 2-4][B 5-6]: A to the end
    out = _slides_run("var r=shtMoveRun(2,3,7);calls.push(r);\n",
                      ["", "", "A", "A", "A", "B", "B"], cur=3)
    assert out["order"] == [0, 1, 5, 6, 2, 3, 4]
    assert out["cur"] == 5   # still the slide that was on screen
    assert out["calls"] == ["norm", "dirty", "refresh", True]
    # the talk's own slides move too: to before B
    out = _slides_run("shtMoveRun(0,2,5);\n",
                      ["", "", "A", "A", "A", "B", "B"], cur=0)
    assert out["order"] == [2, 3, 4, 0, 1, 5, 6] and out["cur"] == 3


@needs_js
def test_a_drop_where_it_already_is_moves_nothing():
    for before in (2, 3, 5):   # its own start, inside it, its own end
        out = _slides_run("calls.push(shtMoveRun(2,3," + str(before)
                          + "));\n", ["", "", "A", "A", "A", "B", "B"])
        assert out["order"] == list(range(7)) and out["calls"] == [False]


@needs_js
def test_a_binders_tab_moves_along_the_binder():
    pre = ("var calls=[],deckEl={hidden:false},rec={members:"
           "[{deck:'a'},{deck:'b'},{deck:'c'},{deck:'d'}]};\n"
           "function binderEdit(nm,fn){return fn(rec)!==false;}\n"
           "function renderPresTabs(){calls.push('tabs');}\n"
           "function renderFilm(){calls.push('film');}\n")
    def order(body):
        return _run(("binderMoveTo",), pre + body
                    + "console.log(JSON.stringify([rec.members.map("
                    "function(m){return m.deck;}),calls]));\n")
    assert order("binderMoveTo('B','a',3);") == [["b", "c", "a", "d"],
                                                 ["tabs", "film"]]
    assert order("binderMoveTo('B','d',0);")[0] == ["d", "a", "b", "c"]
    assert order("binderMoveTo('B','a',4);")[0] == ["b", "c", "d", "a"]
    # where it is already: nothing written, nothing drawn
    assert order("calls.push(binderMoveTo('B','b',1));") == [
        ["a", "b", "c", "d"], [False]]
    assert order("calls.push(binderMoveTo('B','b',2));")[1] == [False]


@needs_js
def test_a_dragged_tab_lands_where_its_line_shows():
    """Five tabs, the one at index 2 in N more (null): the bar shows
    [0 0-100] [1 102-200] [3 202-300] [4 302-400]."""
    rs = [{"a": 0, "z": 100}, {"a": 102, "z": 200}, None,
          {"a": 202, "z": 300}, {"a": 302, "z": 400}, None]
    def at(x, frm):
        return _run(("shtDropAt",), "console.log(JSON.stringify([shtDropAt("
                    + json.dumps(rs) + f",{x},{frm})]));\n")[0]
    # the first half of a tab: before it. The second half: after it
    assert at(10, 4) == {"i": 0, "pos": -1}
    assert at(120, 4) == {"i": 1, "pos": 101}
    assert at(60, 4) == {"i": 1, "pos": 101}
    # beside a tab that is in N more, it goes next to the one it is at
    assert at(190, 4) == {"i": 2, "pos": 201}
    assert at(210, 0) == {"i": 3, "pos": 201}
    # past the bar's last tab: after that one, not after all of N more
    assert at(390, 0) == {"i": 5, "pos": 401}
    assert at(900, 0) == {"i": 5, "pos": 401}
    # before them all
    assert at(-40, 3) == {"i": 0, "pos": -1}
    # on itself, and on the half beside it of the tab next to it: nothing
    for x in (105, 195, 60, 210):
        assert at(x, 1) is None, x
    # a tab in N more between them is not a place to go to either
    assert at(190, 3) is None
    assert at(120, 3) == {"i": 1, "pos": 101}
    # nothing in the bar at all
    assert _run(("shtDropAt",), "console.log(JSON.stringify(["
                "shtDropAt([null,null],5,0)]));\n") == [None]


def test_the_keyboard_on_a_tab():
    key = lift_fn(_deck(), "shtKey")
    # along the row, round its ends; the button's own Enter and Space
    for bit in ("to=bs[(i-1+bs.length)%bs.length]", "to=bs[(i+1)%bs.length]",
                "to=bs[0]", "to=bs[bs.length-1]",
                "shtKeyMove(b,k==='ArrowLeft'?-1:1)",
                "k==='ContextMenu'||(k==='F10'&&e.shiftKey)",
                "renameSection(b.dataset.id)",
                "stage.focus({preventScroll:true})"):
        assert bit in key, bit
    # the editor's Delete deleted the slide on screen from a tab
    assert "else if(k==='Delete'||k==='Backspace'){}" in key
    # a tab redrawn keeps the keyboard; which is lit is only a class
    sr = lift_fn(_deck(), "shtRender")
    assert "host.innerHTML=''" not in sr
    assert "if(k!=='on') o[k]=t[k];" in sr
    assert "back.focus({preventScroll:true})" in sr
    # a drag holds an auto-hidden bar up, and Escape calls one off
    assert "!!e.buttons" in lift_fn(_deck(), "dockBusy")
    dk = lift_fn(_deck(), "shtDragKey")
    assert "e.key!=='Escape'" in dk and "shtSwallowClick()" in dk


def test_tabs_out_of_sight_are_counted_and_listed():
    html = assets.load("html/deck.html")
    more = re.search(r'<button[^>]*id="sht-more"[^>]*>(.*?)</button>', html,
                     re.S)
    assert more and "hidden" in more.group(0)
    assert '<i data-ic="menu"></i>' in more.group(1)   # words and an icon
    sync = lift_fn(_deck(), "shtMoreSync")
    assert "more.hidden=!n;" in sync and "t.textContent=n+' more';" in sync
    menu = lift_fn(_deck(), "shtMoreMenu")
    # only the tabs out of sight: the rest are on the bar
    assert "shtGo(b.dataset.key)" in menu and "return b.hidden;" in menu
    assert "menuHead(m,bs.length+' more tab'" in menu


def test_a_projects_open_files_show_whole_too():
    """Every bar is fitted, including a project's, so the file on screen
    always has a tab; the wheel moves which tabs show."""
    fit = lift_fn(_deck(), "shtFit")
    # (a bar that is not laid out has no room to fit to, and keeps its fit;
    # a list down a side panel scrolls instead)
    before = fit.split("host.scrollLeft=0;")[0]
    side = before.index("if(shtSide()){")
    before = before[:side] + before[before.index("\n    }\n", side):]
    assert "return;" not in before.replace(
        "if(!host||shtFitting) return;", "").replace(
        "if(!host.getClientRects().length) return;", "")
    sb = lift_fn(_deck(), "shtBoot")
    assert "bar.addEventListener('wheel'" in sb and "shtFrom" in sb
    css = assets.load("css/deck.css")
    assert "sht-project-tabs{overflow" not in css
    # with no room for the tab on screen beside a logbook's word count,
    # the count goes; every fit starts with it back
    assert "bar.classList.remove('sht-lean');" in fit
    assert ("if(bar&&on>=0&&w[on]>room){\n"
            "          bar.classList.add('sht-lean');") in fit
    assert ".deck-sheets.sht-lean .sht-words{display:none;}" in css


def test_the_tab_follows_the_slide_on_both_kinds_of_strip_build():
    rf = lift_fn(_deck(), "renderFilm")
    assert rf.index("shtRender();") < rf.index("filmMoveMark(list)")
    off = lift_fn(_deck(), "shtOff")
    for bit in ("mode!=='edit'", "isViewPres(pres)", "isColPres(pres)",
                "deckEl.hidden"):
        assert bit in off, bit
    # a click goes back to the slide left in that run, this session
    go = lift_fn(_deck(), "shtGo")
    assert "shtAt[pres.name]" in go and "go(t.at+" in go


@needs_js
def test_the_page_is_fitted_again_when_the_bar_comes_or_goes():
    """The bar's arrival or departure re-fits the page, because the bar
    takes 30px off the stage. A strip build that leaves it as it was does
    not."""
    got = _run(["shtShow", "shtRender"], """
var bar={hidden:false},zooms=0,OFF=true,on=true;
function $(s){return s==='#deck-sheets'?bar:{};}
function shtOff(){return OFF;}
function shtSide(){return false;}
function applyZoom(){zooms++;}
var deckEl={classList:{toggle:function(c,v){if(c==='sheets-on') on=!!v;},
  contains:function(c){return c==='sheets-on'&&on;}}};
shtRender();var first=zooms;shtRender();var again=zooms;
console.log(JSON.stringify({first:first,again:again,hidden:bar.hidden}));""")
    assert got == {"first": 1, "again": 1, "hidden": True}


@needs_js
def test_whether_the_bar_is_up_is_settled_on_its_own():
    """The stage's height depends on whether the bar is up, not on its tabs.
    A light first open puts it up before the slide's fit (setUIModeRun), and
    the strip's build, a task later, draws its tabs and changes nothing the
    page was fitted to."""
    got = _run(["shtShow"], """
var bar={hidden:true},zooms=0,OFF=false,on=null;
function $(s){return s==='#deck-sheets'?bar:null;}
function shtOff(){return OFF;}
function shtSide(){return false;}
function applyZoom(){zooms++;}
var deckEl={classList:{toggle:function(c,v){if(c==='sheets-on') on=v;},
  contains:function(c){return c==='sheets-on'&&!!on;}}};
var r={up:shtShow(),zooms:zooms,hidden:bar.hidden,on:on};
r.again=shtShow();r.zooms2=zooms;
OFF=true;r.down=shtShow();r.zooms3=zooms;r.on2=on;
console.log(JSON.stringify(r));""")
    assert got == {"up": False, "zooms": 1, "hidden": False, "on": True,
                   "again": False, "zooms2": 1,
                   "down": True, "zooms3": 2, "on2": False}
    render = lift_fn(_deck(), "shtRender")
    assert "if(shtShow()) return;" in render


def test_a_tabs_verbs_are_the_parts_and_the_sections_own():
    menu = lift_fn(_deck(), "shtMenu")
    # Embed asks first; a part is read only until you say, and Make a copy
    # here is Embed
    for verb in ("partEdit(t.id)", "partEditAsk(t.id)",
                 "partEditSet(t.id,false)", "partEmbedAsk(t.id)",
                 "'Enable edits here'", "'Make a copy here'",
                 "renameSection(t.id)",
                 # every tab moves, the talk's own too; the ends are
                 # disabled rather than doing nothing
                 # by the list, so the menu works off the bar
                 "shtMoveTab(t.key,at-1);", "shtMoveTab(t.key,at+2);",
                 ".disabled=at<=0;", "if(all.length>1) moves();"):
        assert verb in menu, verb
    add = lift_fn(_deck(), "shtAddMenu")
    # one short list: the kinds of new file under New, and Open a file,
    # which has no heading to itself
    for tid, words in (("sht-new-pres", "'Presentation'"),
                       ("sht-new-log", "'Logbook'"),
                       ("sht-new-star", "'Starboard'"),
                       ("sht-new-notes", "'Notes'")):
        assert f"['{tid}'," in add and words in add, tid
    assert add.count("menuHead(") == 2 and "menuHead(m,'New');" in add
    assert "folderEnsure(function(f){binderAddDialog(f,'open');});" in add
    assert "beside it" not in add and "Link a presentation in" not in add
    # Settings is not on the bar; it remains the Combine tab's dialog, and
    # the copy with parts embedded is File's.
    assert "function shtCfgPanel(" not in _deck()
    boot = lift_fn(_deck(), "shtBoot")
    assert "#sht-cfg" not in boot
    pz = lift_fn(_deck(), "pzBoot")
    assert "on('pz-settings',pzSettings);" in pz
    # the bar has its own Auto-hide, so that dialog has no tick for one
    assert "pz-autohide" not in _deck()
    assert "tick('pz-show-bottom',function(v){dockToggle('openpane',v);" in pz
    assert "menuAction('#mi-unlinked',partsUnlinkedCopy);" in boot


def test_auto_hide_holds_for_the_keyboard_not_a_click():
    """A side that hides by itself stays out while something in it is typed
    in or gone along by the keyboard, or has a menu of its own up. A click
    leaves the focus behind too, so it is :focus-visible that is asked."""
    busy = lift_fn(_deck(), "dockBusy")
    assert ":focus-visible" in busy and "overlayStack.length>0" in busy
    mouse = lift_fn(_deck(), "dockMouse")
    # the pointer back inside, or the side busy: the hide is called off
    assert ("if(dockInside(side,e.target)||dockBusy(side,e)){\n"
            "        clearTimeout(dockGoT[side]);dockGoT[side]=0;return;}"
            ) in mouse
    # the bar's own menus keep it up as well
    assert "'.pj-menu,.pj-pv'" in lift_fn(_deck(), "dockInside")


def test_the_bars_css():
    css = assets.load("css/deck.css")
    assert ".deck.editing .deck-sheets:not([hidden]){display:flex;}" in css
    # hiding the ribbon leaves the bottom tabs up
    assert ".deck.rbn-fold .deck-sheets" not in css
    assert ".deck.editing.rbn-fold.sheets-on" not in css
    auto = re.search(r"\n\.deck\.editing\.sheets-auto \.deck-sheets\{([^}]*)\}",
                     css).group(1)
    assert "transform:translateY(100%)" in auto
    assert ".deck.editing.sheets-auto.sheets-peek .deck-sheets{" \
        "transform:none;}" in css
    # the menus are rows down, not .sh-menu's grid of swatches
    assert re.search(r"\.sht-menu\{display:block;", css)
    # a tab keeps its whole name (squeezed, "Topic 2:..." loses what tells
    # them apart); a ring the clipping row cannot cut off; a hidden "more"
    tab = re.search(r"(?m)^\.sht-tab\{([^}]*)\}", css).group(1)
    assert "flex:none" in tab and "max-width:220px" in tab
    assert ".sht-nm{min-width:0;" in css
    assert ".sht-tab:focus-visible{outline:2px solid var(--focus);" \
        "outline-offset:-2px;}" in css
    assert ".deck-sheets .sht-btn[hidden]{display:none;}" in css
    assert ".sht-zoom .deck-zoombar{height:24px;" in css
    assert ".sht-mark[hidden]{display:none;}" in css
    sheet_css = css.split("The sheet tabs, along the foot of the slide")[1]
    sheet_css = sheet_css.split("A binder in the strip and on the tabs")[0]
    assert "drop-before" not in sheet_css
