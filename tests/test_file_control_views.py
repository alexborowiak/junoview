"""File control shows its files as a List or as Large icons, and the
list's size, storage and editing only when Show details is pressed.

The live check is
tests/test_projects_in_a_browser.py::test_file_control_details_and_large_icons.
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


def test_the_view_bar_says_what_it_does():
    bar = lift_fn(_deck(), "fdpViewBar")
    # words and an icon each, the one on screen pressed
    assert "det?'Hide details':'Show details'" in bar
    assert "['list','table','List'," in bar
    assert "['icons','grid','Large icons'," in bar
    assert "b.setAttribute('aria-pressed',String(view===o[0]));" in bar
    # Show details is the list's alone
    assert bar.index("if(view==='list'){") < bar.index("Show details")
    # both choices are remembered in this browser
    prefs = lift_fn(_deck(), "fdpPref")
    assert "localStorage.getItem('junoview:fdp-'+k)" in prefs


def test_details_are_hidden_until_asked_for():
    draw = lift_fn(_deck(), "folderPageDraw")
    assert "det=view==='list'&&fdpPref('details')==='1';" in draw
    assert "ovw.classList.toggle('fdp-detailed',det);" in draw
    css = assets.load("css/deck.css")
    block = css[css.index("/* ---- File control: list or large icons, and show detail"
                          "s"):]
    for cell in ("ct-c-sz", "ct-c-where", "ct-c-opt"):
        assert (f".deck-folder:not(.fdp-detailed) .fdp-files .{cell}"
                in block), cell
    assert re.search(r"\.deck-folder:not\(\.fdp-detailed\) \.fdp-cols\{\s*"
                     r"grid-template-columns:minmax\(160px,1fr\) 70px 110px "
                     r"90px;\}", block)


def test_large_icons_list_every_file_folder_by_folder():
    js = _deck()
    icons = lift_fn(js, "fdpIcons")
    # every file, open folders or shut in the list
    assert "here:binderMemberHere,shut:{},open:open" in icons
    # each folder's part is a drop target with its path, as the list's
    # folder rows are, so a drag moves a file into it
    assert "var sec=fdpEl('section','fdp-ig pjt-dir');" in icons
    assert "sec.dataset.path=s.path;" in icons
    tile = lift_fn(js, "fdpIconTile")
    # a picture of the first slide or page, the shape of its page
    assert "th.appendChild(fdpMini(d,0,110));" in tile
    assert "m=miniOf(d.slides[i],h);" in lift_fn(js, "fdpMini")
    # opened with a double-click or Enter; the list's menu on a right-click
    assert "t.addEventListener('dblclick',openIt);" in tile
    assert "pjtMenu(t,e);" in tile
    # the preview card, for the rows of both views: Home's own
    assert "fdpPeekWatch(ov);" in lift_fn(js, "folderPage")
    assert "APP.pvCard.over(row,'fdp:'+key," in lift_fn(js, "fdpPeekWatch")
    # gone with a redraw or the page
    assert "fdpPeekHide();" in lift_fn(js, "folderPageDraw")
    assert "fdpPeekHide();" in lift_fn(js, "folderPageClose")


def _run(fns, body):
    from test_collections import _node
    js = _deck()
    return _node("\n".join(lift_fn(js, f) for f in fns) + "\n" + body)


@needs_js
def test_the_settings_tab_changes_the_setting_it_names():
    """Each button of File control's Settings tab writes its own setting,
    the other way from how it is lit; the three collapse rules are one
    choice."""
    out = _run(("fcSetOn", "fcSetPress"), """
var CFG={thumbs:true,lines:false,apart:false},FOLD={rule:'big'},
  AUTO=false,FOOT=true,TOP=true,LOOK=true,did=[];
var APP={tabLookOn:function(){return LOOK;},
  tabLookSet:function(v){LOOK=v;did.push('look '+v);}};
function pzCfg(){return CFG;}
function pzCfgSet(p){Object.assign(CFG,p);did.push(JSON.stringify(p));}
function partFoldCfg(){return FOLD;}
function partFoldCfgSet(p){Object.assign(FOLD,p);did.push(JSON.stringify(p));}
function dockS(){return {auto:{bottom:AUTO}};}
function dockAutoSet(side,v){AUTO=v;did.push('auto '+side+' '+v);}
function dockUp(id){return id==='openpane'&&FOOT;}
function dockFootOn(){return FOOT;}
function dockToggle(id,v){FOOT=v;did.push(id+' '+v);}
function pzSync(){} function fcSetSync(){}
function projTopTabsOn(){return TOP;}
function projTopTabsSet(v){TOP=v;did.push('top '+v);}
var first=fcSetOn();
['top','bottom','look','autohide','thumbs','lines','apart','never',
 'never'].forEach(fcSetPress);
console.log(JSON.stringify({first:first,did:did,last:fcSetOn()}));
""")
    assert out["first"] == {
        "top": True, "bottom": True, "autohide": False, "look": True,
        "thumbs": True, "lines": False, "apart": False,
        "always": False, "big": True, "never": False}
    # a rule pressed twice is still the rule
    assert out["did"] == [
        "top false", "openpane false", "look false", "auto bottom true",
        '{"thumbs":false}', '{"lines":true}', '{"apart":true}',
        '{"rule":"never"}', '{"rule":"never"}']
    assert out["last"] == {
        "top": False, "bottom": False, "autohide": True, "look": False,
        "thumbs": False, "lines": True, "apart": True,
        "always": False, "big": False, "never": True}


def test_the_settings_tab_is_file_controls_own():
    js, html = _deck(), assets.load("html/deck.html")
    assert _count_groups(html) == {"fc-set-open", "fc-set-secs",
                                   "fc-set-fold"}
    # a button for every setting the script reads, and no other
    keys = set(re.findall(r"(\w+):", lift_fn(js, "fcSetOn").split(
        "return {")[1]))
    ids = set(re.findall(r'<button[^>]*id="fc-set-(\w+)"', html))
    assert ids == keys
    # in the strip only while the page is up
    doors = lift_fn(js, "folderDoorsSync")
    for g in ("fc-set-open", "fc-set-secs", "fc-set-fold"):
        assert "'" + g + "'" in doors
    assert "!fdpTab(b.dataset.tab)" in lift_fn(js, "syncTabStrip")
    # and nothing under the files any more
    assert "fdpSettings" not in js


def _count_groups(html):
    return set(re.findall(r'data-tab="fcset"[^>]*id="([\w-]+)"', html)) \
        - {"rbn-tab-fcset"}


@needs_js
def test_a_projects_preview_says_what_each_file_holds():
    """Home's card for a project lists its files as File control does; each
    row says how much is in it, or what kind of file it is."""
    rows = [
        {"k": "dir", "n": 2}, {"k": "dir", "n": 1}, {"k": "dir", "n": 0},
        {"k": "album", "n": 1},
        {"k": "file", "kind": "image", "name": "map.png"},
        {"k": "file", "kind": "bib", "name": "r.bib"},
        {"k": "file", "kind": "text", "name": "a.txt"},
        {"k": "deck", "deck": "talk", "kind": ""},
        {"k": "deck", "deck": "one", "kind": ""},
        {"k": "deck", "deck": "log", "kind": "logbook"},
        {"k": "deck", "deck": "notes", "kind": "notes"},
        {"k": "deck", "deck": "board", "kind": "starboard"},
        {"k": "deck", "deck": "inner", "kind": "binder"},
        {"k": "deck", "deck": "gone", "kind": "", "missing": True}]
    out = _run(("binderPvSays", "fdpUnit"), """
var F={talk:{slides:4},one:{slides:1},log:{slides:3},notes:{slides:1,notes:5},
  board:{slides:1}};
function presFacts(d){return F[d];}
function folderIsOne(d){return d==='inner';}
function kitIsFile(){return false;} function tplIsFile(){return false;}
function fdpFileKind(){return 'Text';}
console.log(JSON.stringify(""" + json.dumps(rows) + """.map(binderPvSays)));
""")
    assert out == ["2 files", "1 file", "", "1 picture", "Image",
                   "References", "Text", "4 slides", "1 slide", "3 pages",
                   "5 notes", "Starboard", "Project", "not in this browser"]


def test_the_preview_comes_up_in_homes_card_and_pins_below():
    js, app = _deck(), assets.app_js()
    assert ("APP.pvCard={over:pvCardOver,hide:pvCardHide,"
            "hideSoon:pvCardHideSoon};") in app
    watch = lift_fn(js, "fdpPeekWatch")
    # never under a finger, over a drag, or beside the pinned one
    assert ("if(!row||e.pointerType==='touch'||e.buttons||fdpPvPinned()"
            in watch)
    # not pinned until someone pins it
    assert "return fdpPref('pvpin')==='1';" in lift_fn(js, "fdpPvPinned")
    assert "fdpPvPinned()?fdpPvKeys():[]" in lift_fn(js, "fdpPvDraw")
    assert "pin:function(){fdpPicked(key);fdpPvPin(true);}" in lift_fn(
        js, "fdpPeekFill")
    assert "'Pin below'" in lift_fn(js, "pvHead")
