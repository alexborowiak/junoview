"""Saved type sets, colour themes and layouts go out and come back in.

They live in this browser's storage, so another browser, another computer
or cleared site data has none of them. The dialogs say where they are kept,
and Export / Import in both dialogs move them to another browser as one
.json file.

These run the shipped libMerge and libImport under the suite's JS engine.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _node(body: str):
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node as run
    return run(body)


def _lift(*names: str) -> str:
    src = assets.deck_js()
    return "\n".join(lift_fn(src, n) for n in names)


def test_merging_keeps_what_is_here_and_takes_the_same_entry_once():
    got = _node(_lift("libSig", "libMerge") + """
var have=[{id:'ss1',label:'Mine'},{id:'ss2',label:'Talks'}];
var come=[{id:'ss1',label:'Mine'},          /* the same: taken once */
          {id:'ss2',label:'Other talks'},   /* id taken by another */
          {id:'ss9',label:'New'},
          null,'junk',[1]];                 /* not entries */
var r=libMerge(have,come);
var again=libMerge(r.list,come);
console.log(JSON.stringify({added:r.added,
  labels:r.list.map(function(x){return x.label;}),
  renamed:r.list[2].id!=='ss2'&&r.list[2].id.indexOf('ss2-')===0,
  have:have.length,again:again.added,
  none:libMerge(null,undefined).added}));
""")
    assert got["added"] == 2
    assert got["labels"] == ["Mine", "Talks", "Other talks", "New"]
    assert got["renamed"] is True
    assert got["have"] == 2          # the list it was given is untouched
    assert got["again"] == 0         # a second import adds nothing
    assert got["none"] == 0


IMPORT = """
var LIBKIND='junoview-styles-and-layouts',toasts=[],redrawn=0;
var store={sets:[{id:'a',label:'A'}],themes:[],lays:[]};
function myStyleSets(){return store.sets.slice();}
function myColourThemes(){return store.themes.slice();}
function arrList(){return store.lays.slice();}
function saveMyStyleSets(l){store.sets=l;}
function saveMyColourThemes(l){store.themes=l;}
function arrSave(l){store.lays=l;}
function toast(m){toasts.push(m);}
var fileText='';
globalThis.document={createElement:function(){
  var inp={files:null,handlers:{},
    addEventListener:function(k,f){inp.handlers[k]=f;},
    click:function(){
      inp.files=[{text:function(){return Promise.resolve(fileText);}}];
      inp.handlers.change();}};
  return inp;}};
(async function(){
  var tick=function(){return new Promise(function(r){setTimeout(r,0);});};
  fileText=JSON.stringify({kind:LIBKIND,v:1,
    styleSets:[{id:'a',label:'A'},{id:'b',label:'B'}],
    colourThemes:[{id:'c1',label:'Dark'}],
    layouts:[{id:'arr0',name:'Two up',annots:[]}]});
  libImport(function(){redrawn++;});await tick();await tick();
  var first=[store.sets.length,store.themes.length,store.lays.length,
    redrawn,toasts[0]];
  libImport(function(){redrawn++;});await tick();await tick();
  var second=[store.sets.length,redrawn,toasts[1]];
  fileText='{"kind":"something else"}';
  libImport(function(){redrawn++;});await tick();await tick();
  console.log(JSON.stringify({first:first,second:second,wrong:toasts[2],
    redrawn:redrawn}));
})();
"""


def test_an_import_adds_what_is_new_and_says_how_much():
    got = _node(_lift("libSig", "libMerge", "libCount", "libImport")
                + IMPORT)
    assert got["first"][:4] == [2, 1, 1, 1]
    assert got["first"][4].startswith("Added 3 saved styles and layouts")
    assert got["second"] == [2, 1, "Everything in that file is here already"]
    assert got["wrong"] == ("That file is not a Junoview styles and "
                            "layouts file")
    assert got["redrawn"] == 1


def test_the_notes_say_where_they_are_kept_and_both_dialogs_have_the_doors():
    js = assets.deck_js()
    assert "Shared across decks" not in js
    assert js.count("note:'Kept in this browser, for every presentation "
                    "you open here'") == 4
    page = assets.load("html/deck.html")
    for door in ("ss-export", "ss-import", "ar-export", "ar-import"):
        i = page.index('id="' + door + '"')
        button = page[i:page.index("</button>", i)]
        # words plus icons, never icon-only
        assert 'data-ic="' in button
        assert ("Export" if door.endswith("export") else "Import") in button
        assert "$('#" + door + "')" in js
    data = lift_fn(js, "libData")
    assert "styleSets:myStyleSets()" in data
    assert "colourThemes:myColourThemes()" in data
    assert "layouts:arrList()" in data
