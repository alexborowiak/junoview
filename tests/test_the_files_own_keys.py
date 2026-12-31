"""The keys that are the file's, wherever the keyboard is.

Ctrl+S, Ctrl+P and F5 are the file's in any box of the editor, and Ctrl+F and
Ctrl+H in any but those of a page or a sheet over the slide. ``fileKey`` and
``findKey`` say which keys those are, and every box, menu and pane keeps its
other keys with ``keysHeld`` (05-figures-and-ribbon.js). They run here as they
ship. What each place then does is in the twin file, _in_a_browser.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn, run_json
from junoview import assets

engine = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

#: One key press: the key, then the keys held with it.
PRESS = """
  function press(t){
    var p=t.split('+'),k=p.pop();
    return {key:k,ctrlKey:p.indexOf('Ctrl')>=0,metaKey:p.indexOf('Cmd')>=0,
      altKey:p.indexOf('Alt')>=0,shiftKey:p.indexOf('Shift')>=0,
      stopped:false,stopPropagation:function(){this.stopped=true;}};
  }
"""


def _run(keys: list[str], call: str, kind: str = "deck", up: str = ""):
    js = assets.deck_js()
    return run_json(
        f"var pres={{}},kind={json.dumps(kind)},up={json.dumps(up)};\n"
        "function presKind(){return kind;}\nfunction projUp(){return up;}\n"
        + "\n".join(lift_fn(js, f) for f in ("fileKey", "findKey",
                                             "keysHeld"))
        + PRESS + f"\nconsole.log(JSON.stringify({json.dumps(keys)}"
        f".filter(function(t){{var e=press(t);{call}}})));")


@engine
def test_the_files_keys_are_save_print_and_the_show():
    keys = ["Ctrl+s", "Cmd+s", "Ctrl+S", "Ctrl+Shift+S", "Ctrl+p", "Cmd+P",
            "F5", "Shift+F5"]
    others = ["s", "p", "Shift+S", "Ctrl+Alt+s", "Alt+F5", "Ctrl+F5", "F6",
              "Ctrl+f", "Ctrl+z", "Enter", "Escape", "Delete"]
    assert _run(keys + others, "return fileKey(e);") == keys


@engine
@pytest.mark.parametrize("kind", ["logbook", "notes"])
def test_a_file_with_no_show_leaves_f5_to_the_browser(kind):
    """A logbook and a notes page are not presented, so F5 there is the
    browser's reload. A project's own page over one does have a show."""
    keys = ["Ctrl+s", "Ctrl+p", "F5", "Shift+F5"]
    assert _run(keys, "return fileKey(e);", kind) == keys[:2]
    assert _run(keys, "return fileKey(e);", kind, "files") == keys
    assert _run(keys, "return fileKey(e);", "starboard") == keys


@engine
def test_a_box_keeps_every_key_but_the_files():
    mine = ["a", "Delete", "ArrowUp", "Ctrl+z", "Ctrl+c", "Ctrl+Enter",
            "Ctrl+Shift+F", "Alt+f"]
    files = ["Ctrl+s", "Ctrl+p", "F5"]
    find = ["Ctrl+f", "Ctrl+h", "Cmd+f"]
    stops = "keysHeld(e);return e.stopped;"
    assert _run(mine + files + find, stops) == mine
    over = "keysHeld(e,true);return e.stopped;"
    assert _run(mine + files + find, over) == mine + find


@engine
def test_a_projects_page_answers_the_keys_that_open_something():
    """File control and a project's other pages keep every key from the file
    under them, and from the app with it. So they find a file (Ctrl+K) and
    open a notebook (Ctrl+O) themselves, where nothing is being typed."""
    js = assets.deck_js()
    got = run_json(PRESS + lift_fn(js, "openKey") + """
      var did='',nb={hidden:false,click:function(){did+='notebook';}},
        APP={findFile:function(){did+='find';}};
      function $(q){return q==='#tab-open'?nb:null;}
      function at(t){
        var e=press(t),refused=false;did='';
        e.preventDefault=function(){refused=true;};
        return [openKey(e),did,refused&&e.stopped];}
      var out=['Ctrl+k','Cmd+K','Ctrl+o','k','Ctrl+Shift+k','Ctrl+Alt+o',
        'Ctrl+b'].map(at);
      /* a page with no notebooks to open leaves the key to the browser */
      nb.hidden=true;out.push(at('Ctrl+o'));
      console.log(JSON.stringify(out));""")
    no = [False, "", False]
    assert got == [[True, "find", True], [True, "find", True],
                   [True, "notebook", True], no, no, no, no, no]
    for page in ("folderPageKey", "projPageKeyCap"):
        fn = lift_fn(js, page)
        assert fn.count("openKey(e)") == 1, page
        # the project's show has keys of its own, and none of these
        assert fn.index("pjShowOn()") < fn.index("openKey(e)"), page


def test_a_projects_page_prints_what_is_on_it():
    """Ctrl+P there used to ask for a file to be opened, with one open. The
    file under the page is not what is printed."""
    js = assets.deck_js()
    assert ("if(projUp()==='page'&&projPageKey!=='empty')\n"
            "        projPagePrint(projPageBn,projPageKey);") in js
    got = run_json("\n".join(lift_fn(js, n) for n in (
        "projPagePrint", "pjReadNotes", "projKindOf", "projExt", "projBase",
        "binderShort", "jnTabParse", "jnName", "lkWith")) + """
      var did=[],pres={name:'Under'},paintSlide=null;
      var decks={Log:{name:'Log',kind:'logbook'},
        'Reef - Ideas':{name:'Reef - Ideas',kind:'notes',cards:[
          {id:'a',title:'One'},{id:'b',title:'Two',pin:1}]}};
      var files={p:{path:'x/map.png',id:'p'},t:{path:'read.md',text:'Words'},
        k:{path:'kit.json',text:'{}',kit:1},z:{path:'z.txt',text:' '}};
      function folderDeck(n){return decks[n];}
      function presKind(d){return d.kind;}
      function jnPick(l){return l;}
      function projFile(bn,id){return files[id];}
      function albGet(){return {name:'Best',pics:['p','gone']};}
      function projImageRows(){return [{f:files.p},{src:'data:inside'}];}
      function projBlobGet(id){return Promise.resolve('data:'+id);}
      function kitIsFile(f){return !!f.kit;}
      function tplIsFile(){return false;}
      function esc(s){return String(s);}
      function jnTabNote(){return decks['Reef - Ideas'].cards[0];}
      function pjReadPart(bn,key){return {name:key,el:{innerHTML:'Words'}};}
      function printDeck(){did.push(['sheets of',pres.name]);}
      function jnPrintNotes(gs,name){
        did.push(['notes',name,gs.map(function(g){
          return g.note.id+' of '+g.page;})]);}
      function pagePrint(id,name,css,html){did.push([name,html]);}
      function toast(t){did.push(t);}
      ['d:Log','d:Reef - Ideas','n:a:Reef - Ideas','f:t','f:k','f:z','f:p',
       'a:x','g:images'].forEach(function(k){projPagePrint('Reef',k);});
      setTimeout(function(){
        console.log(JSON.stringify([did,pres.name]));},20);""")
    nothing = "There is nothing on this page to print"
    assert got[0] == [
        ["sheets of", "Log"],
        ["notes", "Ideas", ["b of Reef - Ideas", "a of Reef - Ideas"]],
        ["notes", "One", ["a of Reef - Ideas"]],
        ["f:t", "<h1>f:t</h1>Words"], nothing, nothing,
        ["map.png", '<img src="data:p">'],
        ["Best", '<img src="data:p">'],
        ["All images", '<img src="data:p"><img src="data:inside">']]
    # the file in the editor's hands is the one that was
    assert got[1] == "Under"


def _listeners(js: str):
    """(name, body) of every keydown listener written where it is added"""
    for m in re.finditer(r"([\w.]+)\.addEventListener\('keydown',"
                         r"function\(\w*\)\{", js):
        i, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(js[i], 0)
            i += 1
        yield m.group(1), js[m.end():i - 1]


def test_only_a_dialog_keeps_the_files_keys_too():
    """A listener that begins with ``stopPropagation`` keeps Ctrl+S and F5
    from the file as well, and nothing happens when they are pressed. That
    is right in a dialog, which is answered first, and in the presenter's
    window. Every other box, menu and pane calls ``keysHeld``. A new one
    here: does it stand over the page and wait for an answer? Then the
    number goes up by one. If not, it calls ``keysHeld``.
    """
    whole = [re.sub(r"\s+", " ", b)[:60]
             for _, b in _listeners(assets.deck_js())
             if re.match(r"\s*(?:if\(e\.key!=='Escape'\) )?"
                         r"\w+\.stopPropagation\(\);", b)]
    assert len(whole) == 17, "\n".join(whole)
