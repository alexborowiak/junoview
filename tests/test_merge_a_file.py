"""Merging a file into the copy of it that is here already.

Opening a file of a presentation, a logbook or a notes page that is here,
and is not the same, asks (test_opening_a_file_of_a_deck_that_is_here_asks);
where the two are copies of one file its first choice is Merge. When Merge is
offered, what each answer does, how two copies of a notes page go together
and where the file's copy goes in the history are functions, run here; the
merges themselves are driven in ``test_merge_a_file_in_a_browser.py``.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets
from versions_store_js import run as run_store

DECK = assets.deck_js()


def _lift(*names: str) -> str:
    return "\n".join(lift_fn(DECK, n) for n in names) + "\n"


# ------------------------------------------------------- when it is offered

KINDS = """
  function isViewPres(p){return p.kind==='view';}
  function isColPres(p){return p.kind==='collection';}
  function presKind(p){return ['logbook','starboard','notes']
    .indexOf(p.kind)>=0?p.kind:'';}
""" + _lift("mfKind", "mfCan")


def test_two_copies_of_one_file_can_be_merged():
    got = run_json(KINDS + """
      function d(sids,k){return {name:'Plan',kind:k,
        slides:sids.map(function(s){return {sid:s};})};}
      function n(ids,sid){return {name:'Plan',kind:'notes',
        slides:[{sid:sid}],cards:ids.map(function(i){return {id:i};})};}
      console.log(JSON.stringify([
        /* a slide in common, whatever else each has */
        mfCan(d(['a','b']),d(['b','c'])),
        mfCan(d(['a'],'logbook'),d(['a'],'logbook')),
        mfCan(n(['x'],'p1'),n(['x','y'],'p2')),
        /* only the name in common */
        mfCan(d(['a']),d(['b'])),
        /* a slide with no id is not a slide in common */
        mfCan({slides:[{}]},{slides:[{}]}),
        /* of two kinds */
        mfCan(d(['a']),d(['a'],'logbook')),
        /* what is not merged: a project, a notebook's view, a collection,
           and a copy that cannot be read */
        mfCan(d(['a'],'binder'),d(['a'],'binder')),
        mfCan(d(['a'],'view'),d(['a'],'view')),
        mfCan(d(['a'],'collection'),d(['a'],'collection')),
        mfCan(null,d(['a']))]));""")
    assert got == [True, True, True, False, False, False,
                   False, False, False, False]


ASK = """
  var filesHere=true,pres=null,DR={},asked=null,said=null;
  function filesReady(){filesHere=true;return Promise.resolve();}
  function parseDeckText(t){return JSON.parse(t);}
  function normPres(p){return p;}
  function savedByName(){return null;}
  function draftGet(n){return DR[n]||null;}
  function sameDeck(a,b){return JSON.stringify(a)===JSON.stringify(b);}
  function folderVersionsOf(){return 'its versions';}
  function askYes(o,cb){asked=o;setTimeout(function(){cb(said);},0);}
  function flushTextEdits(){}
  function binderInFile(){return null;}   /* no project's file */
  function folderIsOne(){return false;}
  function evrKeepOld(names,file){
    did.push(['kept'].concat(names,file||''));return Promise.resolve();}
  function evrOwe(nm){did.push(['saved',nm]);}
  function importDeckText(t,silent,choice){
    did.push(['opened',choice||'']);return 1;}
  function mfOpen(nm,np,h,file){
    did.push(['merged',nm,h,file]);return Promise.resolve(0);}
  var did=[];
  function plan(t,sid){return {name:'Plan',slides:[{sid:sid||'a',title:t}]};}
  async function open(here,there,answer,file){
    DR={Plan:typeof here==='string'?here:JSON.stringify(here)};
    asked=null;said=answer;did=[];
    var n=await importDeckTextAsk(JSON.stringify(there),file);
    return {n:n,did:did,asks:asked&&[asked.ok,asked.alt2||'',asked.alt,
      asked.cancel,!!asked.danger]};
  }
""" + KINDS + _lift("evrHere", "evrSwap", "importDeckTextAsk")


def _asks(script: str):
    return run_json(ASK + "(async function(){var r={};" + script
                    + "console.log(JSON.stringify(r));})();")


def test_the_question_offers_a_merge_and_does_what_is_pressed():
    got = _asks("""
      var a=plan('here'),b=plan('there'),f='Plan.html';
      r.merge=await open(a,b,true,f);
      r.replace=await open(a,b,'alt2',f);
      r.both=await open(a,b,'alt',f);
      r.cancel=await open(a,b,false,f);
    """)
    four = ["Merge", "Replace your copy", "Keep both", "Cancel", False]
    assert got["merge"] == {
        "n": 0, "asks": four,
        "did": [["merged", "Plan", "its versions", "Plan.html"]]}
    # (the copy that is replaced goes into History first, and what took its
    # place is saved where that one was)
    assert got["replace"] == {
        "n": 1, "asks": four,
        "did": [["kept", "Plan", "Plan.html"], ["opened", "replace"],
                ["saved", "Plan"]]}
    assert got["both"] == {"n": 1, "asks": four, "did": [["opened", "keep"]]}
    assert got["cancel"] == {"n": 0, "asks": four, "did": []}


def test_a_file_that_is_no_copy_of_it_is_not_merged():
    got = _asks("""
      var a=plan('here'),f='Plan.html';
      /* the same name and nothing else */
      r.other=await open(a,plan('there','z'),true,f);
      /* made from a PowerPoint file, say: no file of ours */
      r.none=await open(a,plan('there'),true);
      /* a copy here that cannot be read */
      r.broken=await open('{oh',plan('there'),false,f);
      /* the same as here: nothing to ask */
      r.same=await open(a,a,true,f);
    """)
    three = ["Replace your copy", "", "Keep both", "Cancel", True]
    assert got["other"] == {
        "n": 1, "asks": three,
        "did": [["kept", "Plan", "Plan.html"], ["opened", "replace"],
                ["saved", "Plan"]]}
    assert got["none"] == {
        "n": 1, "asks": three,
        "did": [["kept", "Plan", ""], ["opened", "replace"],
                ["saved", "Plan"]]}
    assert got["broken"] == {"n": 0, "asks": three, "did": []}
    assert got["same"] == {"n": 1, "asks": None, "did": [["opened", ""]]}


def test_every_way_of_opening_a_file_says_which_file():
    """the file's name is what offers the merge, and what its copy is called
    among the versions"""
    app = assets.app_js()
    assert "importDeckTextAsk(d.text,file)" in lift_fn(DECK, "handoffOpen")
    assert "importDeckTextAsk(txt," in lift_fn(DECK, "openDeckInputFile")
    assert "importDeckTextAsk(txt," in lift_fn(DECK, "openDeckHandles")
    # a file dropped, opened by its path or from an address asks as well
    assert "window.SemDeckImportAsk(txt,label)" \
        in lift_fn(app, "importDeckTextSafe")


# ------------------------------------------------- two copies of a notes page

NOTES = """
  var made=0;
  function jnId(){return 'new'+(++made);}
  function textPage(a){return {t:a.text||'',h:a.html||''};}
  /* a paragraph is its line, and its markup where it has any */
  function parasOf(a){return a.html
    ?a.html.split('</p>').slice(0,-1).map(function(h){
      return {h:h.replace('<p>',''),b:1};})
    :String(a.text||'').split('\\n').map(function(l){return {h:l};});}
  function paraOpen(){return '<p>';}
  function parasStore(a,n,ps){
    a.text=ps.map(function(p){return p.h.replace(/<[^>]+>/g,'');}).join('\\n');
    if(ps.some(function(p){return p.h.indexOf('<')>=0;}))
      a.html=ps.map(function(p){return '<p>'+p.h+'</p>';}).join('');
  }
  function c(id,text,more){return Object.assign({id:id,title:id,text:text,
    made:1,at:1},more||{});}
""" + "var MF_NOTES=['cards','labels','ntypes','nboard','nviews','ntbl'];\n" \
    + _lift("mgHas", "mgSame", "mgLcs", "mgDiff3", "mgParaLine", "mf3",
            "mfMap", "mfIds", "mfStrings", "mfSet", "mfList", "mfNotes",
            "mfNote", "mfText")


def _notes(script: str):
    return run_json(NOTES + "console.log(JSON.stringify((function(){"
                    + script + "})()));")


def test_the_notes_keys_are_the_shipped_ones():
    assert "var MF_NOTES=['cards','labels','ntypes','nboard','nviews'," \
        "'ntbl'];" in DECK


def test_what_one_side_changed_is_that_sides():
    got = _notes("""
      function say(r){return {notes:r.cards.map(function(n){
        return [n.id,n.text];}),both:r.both};}
      var o={cards:[c('a','one'),c('b','two'),c('d','three')]};
      return [
        /* one changed on each side, one added on each, one deleted there */
        say(mfNotes(o,{cards:[c('a','ONE'),c('b','two'),c('d','three'),
            c('h','here')]},
          {cards:[c('t','there'),c('a','one'),c('b','TWO')]})),
        /* deleted here and changed there: it comes back */
        say(mfNotes(o,{cards:[c('a','one'),c('d','three')]},
          {cards:[c('a','one'),c('b','TWO'),c('d','three')]})),
        /* deleted here and as it was there: it stays deleted */
        say(mfNotes(o,{cards:[c('a','one'),c('d','three')]},o)),
        /* no version in common: nothing here is deleted */
        say(mfNotes(null,{cards:[c('a','one'),c('b','two')]},
          {cards:[c('b','two'),c('t','there')]}))];
    """)
    # a new note goes after the one it follows in the file
    assert got[0] == {"notes": [["t", "there"], ["a", "ONE"], ["b", "TWO"],
                                ["h", "here"]], "both": 0}
    assert got[1] == {"notes": [["a", "one"], ["b", "TWO"], ["d", "three"]],
                      "both": 0}
    assert got[2] == {"notes": [["a", "one"], ["d", "three"]], "both": 0}
    assert got[3] == {"notes": [["a", "one"], ["b", "two"], ["t", "there"]],
                      "both": 0}


def test_two_changes_to_one_note():
    got = _notes("""
      function go(o,a,b){
        var r=mfNotes({cards:[o]},{cards:[a]},{cards:[b]});
        return [r.cards,r.both];}
      return {
        /* a paragraph each: both, in one note, with the later time */
        words:go(c('a','one\\ntwo\\nthree\\nfour'),
          c('a','ONE\\ntwo\\nthree\\nfour',{at:5}),
          c('a','one\\ntwo\\nthree\\nFOUR',{at:9})),
        /* its words here, its pin and a label there */
        parts:go(c('a','one',{labels:['x']}),c('a','ONE',{labels:['x']}),
          c('a','one',{pin:1,labels:['x','y']})),
        /* the same paragraph: the note here, and the file's after it */
        both:go(c('a','one',{day:'2026-01-02'}),
          c('a','here',{day:'2026-01-02'}),c('a','there',{day:'2026-01-02'})),
        /* looked at on one side: only its time is not a change */
        seen:go(c('a','one'),c('a','one',{at:7}),c('a','one',{at:3}))};
    """)
    assert got["words"] == [[{"id": "a", "title": "a", "made": 1, "at": 9,
                              "text": "ONE\ntwo\nthree\nFOUR"}], 0]
    assert got["parts"] == [[{"id": "a", "title": "a", "made": 1, "at": 1,
                              "text": "ONE", "pin": 1,
                              "labels": ["x", "y"]}], 0]
    cards, n = got["both"]
    assert n == 1
    assert [(x["id"], x["text"]) for x in cards] \
        == [("a", "here"), ("new1", "there")]
    # a day has one daily note: the file's is a note like another
    assert cards[0]["day"] == "2026-01-02" and "day" not in cards[1]
    assert got["seen"] == [[{"id": "a", "title": "a", "made": 1, "at": 7,
                             "text": "one"}], 0]


def test_the_rest_of_a_notes_page():
    got = _notes("""
      var o={cards:[],labels:['a','b'],nboard:{by:'type',cols:3},
        ntypes:[{id:'t1',name:'Task'}],nviews:[{id:'v1',q:'x'}]};
      var r=mfNotes(o,
        {cards:[],labels:['a','b','here'],nboard:{by:'label',cols:3},
          ntypes:[{id:'t1',name:'Job'}],nviews:[]},
        {cards:[],labels:['b','there'],nboard:{by:'type',cols:4},
          ntypes:[{id:'t1',name:'Task'},{id:'t2',name:'Idea'}],
          nviews:[{id:'v1',q:'x'}]});
      return r;
    """)
    assert got["labels"] == ["b", "here", "there"]
    assert got["nboard"] == {"by": "label", "cols": 4}
    assert got["ntypes"] == [{"id": "t1", "name": "Job"},
                             {"id": "t2", "name": "Idea"}]
    assert got["nviews"] == []
    assert got["both"] == 0


def test_words_with_markup_keep_it():
    got = _notes("""
      return mfText({text:'one\\n\\ntwo'},
        {text:'one\\n\\ntwo',html:'<p>one</p><p></p><p><b>two</b></p>'},
        {text:'ONE\\n\\ntwo'});
    """)
    assert got == {"text": "ONE\n\ntwo",
                   "html": "<p>ONE</p><p></p><p><b>two</b></p>"}
    # a checklist has no paragraphs to merge
    assert _notes("return [mfText({text:'a'},{text:'b'},{items:[]})];") \
        == [None]


# ------------------------------------------------- the file's own versions

def test_the_files_copy_hangs_under_the_version_the_file_was_at():
    """what the file and the presentation here share is known from the
    versions the file carries, and only from those kept here"""
    body = lift_fn(DECK, "histComesFrom") + r"""
      function v(id,p,br){
        var e={id:id,at:1,n:1};if(p) e.p=p;if(br) e.br=br;
        return {e:e,txt:deck([id])};}
      function parents(){return vsIndex(vsKey('talk')).then(function(r){
        var o={};r.ix.forEach(function(e){o[e.id]=e.p||'';});return o;});}
      async function start(){
        VDB={index:new Map(),versions:new Map(),pictures:new Map()};
        await vsAdd(vsKey('talk'),[
          {e:v('base').e,pk:await vsPack(deck(['base']))},
          {e:v('mine','base').e,pk:await vsPack(deck(['mine']))},
          {e:v('file','','Plan.html').e,pk:await vsPack(deck(['file']))}],
          {h:'mine',br:''});
      }
      var out={};
      /* the file was at `t2`, which this history does not have; its line
         goes back to `base`, which it has */
      await start();
      out.did=await histComesFrom('talk','file',{head:'t2',versions:[
        v('base'),v('t1','base'),v('t2','t1')]});
      out.far=await parents();
      /* no versions in the file, or none known here: left alone */
      await start();
      out.none=[await histComesFrom('talk','file',null),
        await histComesFrom('talk','file',{head:'q',versions:[v('q')]}),
        await histComesFrom('talk','',{head:'base',versions:[]})];
      out.same=await parents();
      /* parents that go round in a ring end */
      out.ring=await histComesFrom('talk','file',{head:'r1',versions:[
        v('r1','r2'),v('r2','r1')]});
      done(out);
    """
    got = run_store(body)
    assert got["did"] is True
    assert got["far"] == {"base": "", "mine": "base", "file": "base"}
    assert got["none"] == [False, False, False]
    assert got["same"] == {"base": "", "mine": "base", "file": ""}
    assert got["ring"] is False


def test_a_whole_file_merged_once_is_not_asked_about_again():
    got = run_json(_lift("mgHas", "mgReach", "mgBaseId") + """
      var MF_ALL='all';
      var ix=[{id:'base',at:1},{id:'mine',at:2,p:'base'},
        {id:'file',at:3,p:'base',br:'Plan.html'},
        {id:'merged',at:4,p:'mine',mg:[{v:'file',s:'all'}]},
        {id:'later',at:5,p:'file',br:'Plan 2.html'}];
      console.log(JSON.stringify([mgBaseId(ix,'mine','file',MF_ALL),
        /* the file again: all of it is here */
        mgBaseId(ix,'merged','file',MF_ALL),
        /* a later copy of the file: from the copy merged before */
        mgBaseId(ix,'merged','later',MF_ALL)]));""")
    assert got == ["base", "file", "file"]


@pytest.mark.parametrize("name", ["mfOpen", "mfWhole"])
def test_a_merge_keeps_a_version_before_it_and_can_be_read_only(name):
    fn = lift_fn(DECK, name)
    assert "roHere()" in fn and "roSay()" in fn
    if name == "mfOpen":
        assert fn.index("snapTake('before merging '+file)") \
            < fn.index("histKeepCopy(nm,np,file,true)") \
            < fn.index("hfAdopt(nm,h,true)") \
            < fn.index("histComesFrom(nm,id,h)") < fn.index("mfGo(nm,id)")
    else:
        # one step of undo, and the version after it says where it came from
        assert fn.count("markDirty()") == 1
        assert "cap.mg=[{v:id,s:MF_ALL}]" in fn


def test_what_a_merge_says():
    got = run_json(_lift("mfSays") + """
      console.log(JSON.stringify([mfSays(0,true),mfSays(1,true),
        mfSays(2,true),mfSays(1,false),mfSays(3,false)]));""")
    assert got == [
        "Merged the file. Ctrl+Z takes the merge back",
        "Merged the file. 1 place changed in both: "
        "pick one with Accept or Reject",
        "Merged the file. 2 places changed in both: "
        "pick one with Accept or Reject",
        "Merged the file. 1 note changed in both, so both versions are kept",
        "Merged the file. 3 notes changed in both, so both versions are kept"]


def test_a_copy_changed_elsewhere_can_be_merged_from_its_message():
    fn = lift_fn(DECK, "fileElsewhere")
    assert "That copy is in History','Merge'," in fn
    assert "mfGo(nm,id);" in fn
    assert json.dumps("60g-merge-a-file")[1:-1] in assets.DECK_PARTS
