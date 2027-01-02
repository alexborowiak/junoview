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


def test_large_icons_show_one_folder_at_a_time():
    js = _deck()
    icons = lift_fn(js, "fdpIcons")
    # every folder is looked through, open or shut in the list, and the
    # tiles are those of the folder on screen
    assert "here:binderMemberHere,shut:{},open:open" in icons
    assert "var tiles=items.filter(function(it){return it.up===dir;})" in icons
    # the folder on screen is a drop target with its path, as the list's
    # folder rows are, so a drag off every tile stays in it
    assert "var sec=fdpEl('section','fdp-ig pjt-dir');" in icons
    assert "sec.dataset.path=dir;" in icons
    assert "if(dir) wrap.appendChild(fdpIconPath(nm,dir));" in icons
    tile = lift_fn(js, "fdpIconTile")
    # a folder is its icon, and a drop target with its path
    assert "'fdp-icon'+(dir?' fdp-icon-dir pjt-dir':'')" in tile
    assert "if(dir){th.innerHTML=bic('folder');mark=true;}" in tile
    assert "if(dir) t.dataset.path=it.path;" in tile
    # a file is a picture of its first slide or page, whole, the shape of
    # its page, in the room the tile's frame has
    assert "th.appendChild(fdpMini(d,0,90,160));" in tile
    css = assets.load("css/deck.css")
    assert "grid-template-columns:repeat(auto-fill,180px);}" in css
    assert re.search(r"\.fdp-icon-th\{[^}]*height:92px;", css)
    # the name is under it, and nothing else but Open on an open file
    assert tile.index("t.appendChild(th);") < tile.index(
        "t.appendChild(nmEl);")
    assert "fdp-icon-sub" not in js and "fdp-icon-sub" not in css
    assert "if(it.open) t.appendChild(fdpEl('span','fdp-open-label','Open'));" \
        in tile
    # opened with a double-click or Enter, a folder as a file; the list's
    # menu on a right-click
    assert "if(dir){fdpIconGo(nm,it.path);return;}" in tile
    # (with Ctrl or Shift held the presses tick files: fdpTickKeys)
    assert ("t.addEventListener('dblclick',function(e)"
            "{if(!fdpTickKeys(e)) openIt();});") in tile
    assert "pjtMenu(t,e);" in tile
    # what is made next goes in the folder on screen
    assert "pjtSel=dir?'p:'+dir:'';" in lift_fn(js, "fdpIconGo")
    here = lift_fn(js, "pjtHereDir")
    assert "var shown=$('#deck-folder .fdp-icons .fdp-ig');" in here
    assert "if(shown) return shown.dataset.path||'';" in here
    # the preview card, for the rows of both views: Home's own
    assert "fdpPeekWatch(ov);" in lift_fn(js, "folderPage")
    assert "APP.pvCard.over(row,'fdp:'+key," in lift_fn(js, "fdpPeekWatch")
    # gone with a redraw or the page
    assert "fdpPeekHide();" in lift_fn(js, "folderPageDraw")
    assert "fdpPeekHide();" in lift_fn(js, "folderPageClose")


ICONS = """
var pjtSel='',fdpIconAt={nm:'',dir:'',had:{}};
function fdpEl(tag,cls,txt){
  return {tag:tag,cls:cls||'',txt:txt||'',kids:[],dataset:{},
    appendChild:function(k){this.kids.push(k);return k;},
    setAttribute:function(){}};
}
function projTabs(){return [];}
function presFacts(){return null;}
function presKind(){return '';}
function binderMemberHere(){return true;}
function projCurKey(){return '';}
function fdpIconTile(nm,it){return {key:it.key};}
function fdpIconPath(nm,dir){return {path:dir};}
function project(){
  return {name:'P',dirs:['a','a/b','empty'],albums:[],
    members:[{deck:'P - top',own:1},{deck:'P - in a',own:1,loc:'a'},
      {deck:'P - deep',own:1,loc:'a/b'}],
    files:[{id:'f1',path:'a/pic.png'},{id:'f2',path:'notes.txt'}]};
}
/* what Large icons show of `b`: the folder, whether the way back is over
   the tiles, the tiles, and what is picked afterwards */
function shown(b){
  var w=fdpIcons('P',b),sec=w.kids[w.kids.length-1];
  return {dir:sec.dataset.path,back:w.kids.length>1,
    tiles:sec.kids[0].kids.map(function(k){return k.key||k.txt;}),
    sel:pjtSel};
}
"""


@needs_js
def test_large_icons_show_the_folder_the_picked_file_is_in():
    out = _run(("projBase", "projParent", "projExt", "projKindOf",
                "binderShort", "nameCmp", "projTreeModel",
                "fdpIcons"), ICONS + """
var out={},b=project();
out.top=shown(b);
fdpIconAt={nm:'P',dir:'a',had:{}};pjtSel='p:a';
out.inside=shown(b);
fdpIconAt={nm:'P',dir:'empty',had:{}};pjtSel='p:empty';
out.empty=shown(b);
/* a file made, or shown, in another folder: the view goes to it */
pjtSel='d:P - deep';
out.follows=shown(b);
/* a folder picked where it stands is not gone into */
fdpIconAt={nm:'P',dir:'',had:{}};pjtSel='p:a';
out.picked=shown(b);
/* a file that was here, moved to another folder: the view stays */
fdpIconAt={nm:'P',dir:'a',had:{}};pjtSel='d:P - in a';
shown(b);
b.members[1].loc='empty';
out.moved=shown(b);
/* the folder on screen deleted: the nearest one left */
b=project();
fdpIconAt={nm:'P',dir:'a/gone/deeper',had:{}};pjtSel='';
out.gone=shown(b);
/* another project's folder is not this one's */
fdpIconAt={nm:'Q',dir:'a',had:{}};pjtSel='';
out.other=shown(b);
console.log(JSON.stringify(out));
""")
    # folders first, then the files by name, whatever kind each is
    assert out["top"] == {"dir": "", "back": False, "sel": "", "tiles": [
        "p:a", "p:empty", "f:f2", "d:P - top"]}
    assert out["inside"] == {"dir": "a", "back": True, "sel": "p:a",
                             "tiles": ["p:a/b", "d:P - in a", "f:f1"]}
    assert out["empty"]["tiles"] == ["Empty folder. Drop files here."]
    assert out["follows"]["dir"] == "a/b"
    assert out["follows"]["tiles"] == ["d:P - deep"]
    assert out["picked"]["dir"] == "" and out["picked"]["sel"] == "p:a"
    assert out["moved"] == {"dir": "a", "back": True, "sel": "p:a",
                            "tiles": ["p:a/b", "f:f1"]}
    assert out["gone"]["dir"] == "a"
    assert out["other"]["dir"] == ""


@needs_js
def test_a_new_file_goes_in_the_folder_on_screen():
    """New, Add files and Ctrl+V put a file in the selected folder; in Large
    icons that is the folder on screen, whichever of its files is picked. A
    folder that is gone (deleted, or taken back by Undo) is no place."""
    out = _run(("pjtHereDir",), """
var pjtSel='',SHOWN=null;
function $(q){return q==='#deck-folder .fdp-icons .fdp-ig'?SHOWN:null;}
function $$(){return [];}
function projOn(){return 'P';}
function projRec(){return {dirs:['a','a/b'],members:[],files:[]};}
function projDirsAll(b){return b.dirs;}
function pjtRowFor(){return null;}
function at(sel,shown){
  pjtSel=sel;SHOWN=shown==null?null:{dataset:{path:shown}};
  return pjtHereDir();
}
console.log(JSON.stringify([at('p:a/b',null),at('p:a/b','a'),
  at('d:P - talk','a'),at('','a'),at('f:f1',''),at('d:P - talk',null),
  at('p:gone',null),at('p:gone','a')]));
""")
    # a folder picked is that folder, in either view; then the folder on
    # screen; and in the list, with no row to go by, the project's own
    assert out == ["a/b", "a/b", "a", "a", "", "", "", "a"]


@needs_js
def test_a_long_name_breaks_where_a_person_would_break_it():
    out = _run(("fdpNameIn",), """
var document={createTextNode:function(t){return t;},
  createElement:function(){return '|';}};
function set(n){
  var el={parts:[],appendChild:function(k){this.parts.push(k);}};
  return fdpNameIn(el,n).parts.join('');
}
console.log(JSON.stringify(['sea_ice_extent_1.png','talk_for_Tuesday',
  'work-and-future-plans','v1.2.final.pdf','plan','Annual Meeting Talk',
  '_draft','notes.','a__b'].map(set)));
""")
    # (| is where the line may break: never before the file's ending, nor
    # at either end of the name)
    assert out == ["sea_|ice_|extent_|1.png", "talk_|for_|Tuesday",
                   "work-|and-|future-|plans", "v1.|2.|final.pdf",
                   "plan", "Annual Meeting Talk", "_|draft", "notes.",
                   "a__|b"]


@needs_js
def test_a_tiles_slide_is_whole_in_its_frame():
    out = _run(("fdpMini",), """
var pres={page:'16x9'},paintSlide=null,PG={};
function pageOf(s){return PG;}
function miniOf(s,h){return {h:h,style:{}};}
function fdpEl(){return {failed:true,style:{}};}
function at(aw,ah,w){
  PG={aw:aw,ah:ah};
  var m=fdpMini({slides:[{}]},0,90,w);
  return [m.h,m.style.aspectRatio||'',m.style.height||''];
}
console.log(JSON.stringify({wide:at(16,9,160),old:at(4,3,160),
  page:at(210,297,160),banner:at(3,1,160),strip:at(16,9,0)}));
""")
    # as high as the frame, or as high as its width lets a wide page be
    assert out["wide"] == [90, "16 / 9", "90px"]
    assert out["old"] == [90, "4 / 3", "90px"]
    assert out["page"] == [90, "210 / 297", "90px"]
    assert out["banner"] == [53, "3 / 1", "53px"]
    # with no width given, as every other small slide is drawn
    assert out["strip"] == [90, "", ""]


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
    draw = lift_fn(js, "fdpPvDraw")
    assert "var pin=fdpPvPinned()&&" in draw
    assert "keys=pin?fdpPvKeys():[]" in draw
    assert "pin:function(){fdpPicked(key);fdpPvPin(true);}" in lift_fn(
        js, "fdpPeekFill")
    assert "'Pin below'" in lift_fn(js, "pvHead")


@needs_js
def test_the_arrow_keys_go_from_tile_to_tile():
    """Two whole lines of four and one of two: Left and Right in the files'
    order, over the ends of the lines; Up and Down to the nearest of the
    next line, which on the short last one is its last tile."""
    out = _run(("fdpGridNext",), """
var B=[];
for(var i=0;i<10;i++) B.push({l:(i%4)*100,t:Math.floor(i/4)*120});
function go(at,keys){
  return keys.split(' ').map(function(k){
    var n=fdpGridNext(B,at,/^(Home|End)$/.test(k)?k:'Arrow'+k);
    if(n>=0) at=n;
    return n;});
}
console.log(JSON.stringify([go(-1,'Down'),go(-1,'Left'),
  go(0,'Left Up Right Right Right Right'),go(3,'Down Down Down Up Up Up'),
  go(5,'Down Up'),go(6,'Home End Right Down'),
  [fdpGridNext([],-1,'ArrowDown'),fdpGridNext([],-1,'End')]]));
""")
    assert out == [[0], [0],
                   [-1, -1, 1, 2, 3, 4], [7, 9, -1, 5, 1, -1],
                   [9, 5], [0, 9, -1, -1],
                   [-1, -1]]
