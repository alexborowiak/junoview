"""A file with pictures in it is not written out or read again to be looked at.

A picture pasted into a slide is megabytes of the file's text. Telling
whether a slide is what it was (the strip, undo) writes the slide with a
short name in the picture's place, and a stored file's text is read once
for as long as that text is the one stored. Both must say what the costly
way said: the same slide the same text, a changed one another, and a file
that was written again read again. A file written is told to the other
windows of the browser only when there is one, and a window that opens
just after is told what it missed.
"""
from __future__ import annotations

import pytest

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

pytestmark = pytest.mark.quick

TEXT = """
var HIST_BIG=8192;
var sameBig=new Map(),sameBigN=0,sameBigT=null,sameBigOf=new WeakSet();
function pic(c){return 'data:image/png;base64,'+c.repeat(20000);}
function slide(src,more){
  return Object.assign({layout:'blank',annots:[
    {k:'text',x:8,y:8,w:40,h:10,text:'Sea ice "extent"'},
    {k:'image',x:10,y:30,w:30,h:20,src:src}]},more||{});
}
"""


def _text(script: str):
    src = assets.deck_js()
    return run_json(TEXT + "\n".join(lift_fn(src, n) for n in (
        "histHasBig", "sameBigRep", "slideBigIn", "slideText")) + "\n"
        + script)


def test_a_slide_of_words_is_written_as_json_writes_it():
    got = _text(r"""
    var plain={layout:'title',annots:[{k:'text',text:'a "quoted" \\ word'}],
        notes:'x'.repeat(3000)},
      cases=[plain,{annots:[]},{},null,7,'s',[1,2]];
    console.log(JSON.stringify(cases.map(function(c){
      return slideText(c)===JSON.stringify(c);})));""")
    assert got == [True] * 7


def test_a_picture_is_a_short_name_and_the_same_picture_the_same_name():
    got = _text("""
    var a=slide(pic('A')),again=slide(pic('A')),b=slide(pic('B')),
      moved=slide(pic('A'));
    moved.annots[1].x=11;
    var ta=slideText(a);
    console.log(JSON.stringify({
      short:ta.length<400,full:JSON.stringify(a).length>20000,
      same_slide:slideText(a)===ta,
      same_content:slideText(again)===ta,
      other_picture:slideText(b)!==ta,
      moved:slideText(moved)!==ta,
      words_kept:ta.indexOf('Sea ice')>0,
      no_picture:ta.indexOf('AAAA')<0}));""")
    assert got and all(got.values()), got


def test_a_picture_anywhere_in_the_slide_is_named():
    got = _text("""
    var frames={annots:[{k:'flip',frames:[{src:pic('C')},{src:pic('D')}]}]},
      deep={annots:[{k:'chart',spec:{data:{values:[{url:pic('E')}]}}}]},
      bg={annots:[],bg:{image:pic('F')}},
      out={};
    [['frames',frames],['deep',deep],['bg',bg]].forEach(function(c){
      var t=slideText(c[1]),again=JSON.parse(JSON.stringify(c[1]));
      out[c[0]]=[t.length<400,slideText(again)===t];
    });
    /* a long run of words is long text, and written as it is */
    var words={annots:[{k:'text',text:'word '.repeat(4000)}]};
    out.words=[slideText(words).length>20000,
      slideText(words)===slideText(JSON.parse(JSON.stringify(words)))];
    console.log(JSON.stringify(out));""")
    assert got == {"frames": [True, True], "deep": [True, True],
                   "bg": [True, True], "words": [False, True]}, got


READ = """
var draftReadMemo=new Map(),draftReadT=null;
var DRAFT_READ_MAX=100,DRAFT_READ_IDLE=30;
var parsed=0,parse=JSON.parse;
JSON.parse=function(t){parsed++;return parse(t);};
function file(n,len){return JSON.stringify({name:n,pad:'x'.repeat(len)});}
"""


def _read(script: str):
    src = assets.deck_js()
    return run_json(READ + lift_fn(src, "draftRead") + "\n" + script)


def test_a_stored_file_is_read_once_while_its_text_is_the_one_stored():
    got = _read("""
    var raw=file('a',10),first=draftRead('a',raw),again=draftRead('a',raw);
    var one=parsed;
    /* written again: read again, and what was read before is let go */
    var raw2=file('a',11),next=draftRead('a',raw2);
    console.log(JSON.stringify({same:first===again,one:one,
      anew:next!==first&&next.pad.length===11,two:parsed,
      kept:draftReadMemo.size}));
    clearTimeout(draftReadT);""")
    assert got == {"same": True, "one": 1, "anew": True, "two": 2,
                   "kept": 1}


def test_the_files_read_longest_ago_are_let_go_first():
    got = _read("""
    /* (41 characters each: two are under the weight kept, three over) */
    var a=file('a',20),b=file('b',20),c=file('c',20),big=file('big',200);
    draftRead('a',a);draftRead('b',b);
    draftRead('a',a);              /* a asked for again: b is now oldest */
    draftRead('c',c);              /* over the weight: b goes */
    var after=Array.from(draftReadMemo.keys());
    /* one heavier than all that is kept is read and not kept */
    var d=draftRead('big',big);
    console.log(JSON.stringify({after:after,big:d.name,
      kept:Array.from(draftReadMemo.keys())}));
    clearTimeout(draftReadT);""")
    assert got == {"after": ["a", "c"], "big": "big", "kept": ["a", "c"]}


def test_what_was_read_is_let_go_once_nothing_asks():
    got = _read("""
    draftRead('a',file('a',10));
    var held=draftReadMemo.size;
    setTimeout(function(){
      console.log(JSON.stringify({held:held,later:draftReadMemo.size}));
    },120);""")
    assert got == {"held": 1, "later": 0}


def test_a_caller_never_gets_what_is_kept():
    deck = assets.deck_js()
    load = lift_fn(deck, "loadDraft")
    # its own copy, so a change to one opened file is not a change to the
    # next one read from the same text
    assert "?normPres(deep(d)):null;" in load
    # a write, or a delete, lets go of what was read of that file
    for fn in ("draftSet", "draftDel"):
        assert "draftReadMemo.delete(name);" in lift_fn(deck, fn), fn


WIN = """
var sent=[],winCh={postMessage:function(m){sent.push(m);}},WIN_ID='me',
  winOthers={},STORE={};
function draftGet(n){return STORE[n]||null;}
function write(n,json){STORE[n]=json;winDraftOut(n,json);}
function told(){var t=sent.map(function(m){return [m.t,m.name,m.json,m.w];});
  sent=[];return t;}
"""


def test_a_file_written_is_told_to_another_window_only_when_there_is_one():
    src = assets.deck_js()
    got = run_json(WIN + lift_var(src, "winWrote") + "\n".join(
        lift_fn(src, n) for n in ("winPost", "winDraftOut",
                                  "winDraftsAgain")) + """
    var out={};
    write('a','{"v":1}');write('a','{"v":2}');write('gone','{}');
    out.alone=told();
    /* a window opens and says hello: what was written just before, as it
       is stored now, and not a file dropped since */
    delete STORE.gone;
    winOthers.w2={deck:'',since:0};
    winDraftsAgain();
    out.hello=told();
    out.forgot=!('gone' in winWrote);
    /* from then on each write is told as it is made */
    write('b','{"v":3}');
    out.both=told();
    /* what was written long ago was in the store when the window read it */
    winWrote.a=Date.now()-WIN_LATE_MS-1;
    winDraftsAgain();
    out.later=told();
    /* before the windows are set up there is nobody to tell */
    winCh=null;write('c','{}');
    out.unbooted=[sent.length,'c' in winWrote];
    console.log(JSON.stringify(out));""")
    assert got["alone"] == []
    assert got["hello"] == [["draft", "a", '{"v":2}', "me"]]
    assert got["forgot"] is True
    assert got["both"] == [["draft", "b", '{"v":3}', "me"]]
    assert got["later"] == [["draft", "b", '{"v":3}', "me"]]
    assert got["unbooted"] == [0, False]
