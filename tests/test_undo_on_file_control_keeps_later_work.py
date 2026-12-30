"""Undo on File control takes back its own step and nothing else.

A step keeps the files as they were before it. Put back whole, they would
take with them a picture added, an album made or a slide written since. So
folderUndoPart takes one step back out of a file as it is now, and
folderUndoPuts does so for every file of a step. What a step made is taken
away again, but for what is in use or was changed since (projUnmake), and a
project's page takes back that project's steps only (folderUndoNext).
All of it runs here under the JS engine; the same undos are pressed in Chromium
in test_undo_on_file_control_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(fns, body):
    from test_collections import _node
    deck = assets.deck_js()
    return _node("\n".join(lift_fn(deck, f) for f in fns) + "\n" + body)


def _part(was, did, now):
    return _run(("folderUndoPart",), "console.log(JSON.stringify("
                f"folderUndoPart({json.dumps(was)},{json.dumps(did)},"
                f"{json.dumps(now)})));")


PUTS = ("projParent", "projBase", "projExt", "projJoin", "projFreePath",
        "folderRecNames", "folderUndoPart", "folderUndoPuts")


def _puts(snaps, did, now, files=()):
    """what undoing a step writes; `files` are other names in use"""
    given = json.dumps([dict.fromkeys(files, "{}"), now, snaps, did])
    return _run(PUTS, f"var G={given};" + r"""
      var HAVE=G[0],now=G[1],u={snaps:G[2],did:G[3]};
      function folderSnap(n){return HAVE[n]||now[n]||'';}
      function isBinderPres(d){return d.kind==='binder';}
      function txt(o){Object.keys(o).forEach(function(k){
        o[k]=o[k]?JSON.stringify(o[k]):'';});return o;}
      txt(now);txt(u.snaps);txt(u.did);
      console.log(JSON.stringify(folderUndoPuts(u,now)));""")


def _rec(files=(), members=(), **more):
    return dict({"name": "Thesis", "kind": "binder", "slides": [],
                 "members": [{"deck": m, "own": 1} for m in members],
                 "files": [{"id": i, "path": p} for i, p in files]}, **more)


def _talk(name, *slides):
    return {"name": name, "slides": [
        {"sid": s, "annots": [{"oid": s + "1", "text": t}]}
        for s, t in slides]}


def _said(deck):
    return [(s["sid"], s["annots"][0]["text"]) for s in deck["slides"]]


def test_nothing_done_since_puts_the_file_back_as_it_was():
    was = _rec([("a", "ice.png"), ("b", "sea.png")], dirs=["figs"])
    did = _rec([("b", "sea.png")], dirs=["figs"])
    assert _part(was, did, did) == was


def test_what_was_added_after_a_delete_stays():
    was = _rec([("a", "ice.png"), ("b", "sea.png")])
    did = _rec([("b", "sea.png")])
    now = _rec([("b", "sea.png"), ("c", "sun.png")],
               albums=[{"id": "p", "name": "Field", "pics": ["c"]}])
    got = _part(was, did, now)
    assert [f["path"] for f in got["files"]] == \
        ["ice.png", "sea.png", "sun.png"]
    assert got["albums"] == now["albums"]


def test_a_part_changed_by_the_step_and_since_stays_as_it_is():
    was = _rec([("a", "ice.png")])
    did = _rec([("a", "figs/ice.png")], dirs=["figs"])
    now = _rec([("a", "figs/floe.png")], dirs=["figs", "maps"])
    got = _part(was, did, now)
    assert got["files"][0]["path"] == "figs/floe.png"
    assert got["dirs"] == ["maps"]


def test_words_written_since_stay_when_a_move_is_undone():
    was = _rec([("n", "notes.txt")])
    did = _rec([("n", "old/notes.txt")])
    now = _rec([("n", "old/notes.txt")])
    was["files"][0]["text"] = did["files"][0]["text"] = "one"
    now["files"][0]["text"] = "one two"
    got = _part(was, did, now)["files"][0]
    assert (got["path"], got["text"]) == ("notes.txt", "one two")


def test_an_order_goes_back_round_what_was_added_since():
    assert _part(["a", "b", "c"], ["c", "a", "b"], ["c", "a", "new", "b"]) \
        == ["a", "b", "new", "c"]


def test_the_slides_of_a_move_go_back_with_what_was_done_to_them():
    snaps = {"A": _talk("A", ("s1", "one"), ("s2", "two")),
             "B": _talk("B", ("t1", "tee"))}
    did = {"A": _talk("A", ("s1", "one")),
           "B": _talk("B", ("t1", "tee"), ("s2", "two"))}
    now = {"A": _talk("A", ("s1", "one"), ("s9", "new here")),
           "B": _talk("B", ("t1", "tee, longer"), ("s2", "two, longer"))}
    got = _puts(snaps, did, now)
    assert _said(got["A"]) == [("s1", "one"), ("s2", "two, longer"),
                               ("s9", "new here")]
    assert _said(got["B"]) == [("t1", "tee, longer")]


def test_a_copied_slide_worked_on_since_is_not_taken_away():
    snaps = {"B": _talk("B", ("t1", "tee"))}
    did = {"B": _talk("B", ("t1", "tee"), ("c1", "copy"), ("c2", "copy"))}
    now = {"B": _talk("B", ("t1", "tee"), ("c1", "copy"), ("c2", "mine"))}
    assert _said(_puts(snaps, did, now)["B"]) == \
        [("t1", "tee"), ("c2", "mine")]


def test_a_deleted_file_comes_back_beside_a_newer_one_of_its_name():
    old, new = _talk("Thesis - Plan", ("s1", "old")), \
        _talk("Thesis - Plan", ("s2", "new"))
    rec = _rec(members=["Thesis - Plan"], at="Thesis - Plan")
    snaps = {"Thesis": rec, "Thesis - Plan": old}
    did = {"Thesis": _rec(at=""), "Thesis - Plan": ""}
    now = {"Thesis": _rec(members=["Thesis - Plan"], at="Thesis - Plan"),
           "Thesis - Plan": new}
    got = _puts(snaps, did, now, files=["Thesis - Plan 2"])
    assert sorted(got) == ["Thesis", "Thesis - Plan 3"]
    assert _said(got["Thesis - Plan 3"]) == [("s1", "old")]
    assert got["Thesis - Plan 3"]["name"] == "Thesis - Plan 3"
    assert sorted(m["deck"] for m in got["Thesis"]["members"]) == \
        ["Thesis - Plan", "Thesis - Plan 3"]


def test_a_deleted_picture_comes_back_beside_a_newer_one_at_its_path():
    snaps = {"Thesis": _rec([("a", "figs/ice.png")], dirs=["figs"])}
    did = {"Thesis": _rec([], dirs=["figs"])}
    now = {"Thesis": _rec([("b", "figs/ice.png")], dirs=["figs"])}
    got = _puts(snaps, did, now)["Thesis"]["files"]
    assert {f["id"]: f["path"] for f in got} == \
        {"a": "figs/ice 2.png", "b": "figs/ice.png"}


def test_a_file_gone_since_stays_gone():
    snaps = {"A": _talk("A", ("s1", "one"), ("s2", "two")),
             "B": _talk("B", ("t1", "tee"))}
    did = {"A": _talk("A", ("s1", "one")),
           "B": _talk("B", ("t1", "tee"), ("s2", "two"))}
    got = _puts(snaps, did, {"A": did["A"], "B": ""})
    assert list(got) == ["A"]
    assert _said(got["A"]) == [("s1", "one"), ("s2", "two")]


def test_the_local_apps_own_copies_go_back_with_the_files():
    """junoview_project.json has a copy of each file, which a step changes
    too: after an undo no slide is in two files there."""
    a, b = _talk("A", ("s1", "one"), ("s2", "two")), _talk("B", ("t1", "tee"))
    a2, b2 = _talk("A", ("s1", "one")), \
        _talk("B", ("t1", "tee"), ("s2", "two"))
    given = json.dumps([a, b, a2, b2])
    got = _run(PUTS + ("folderUndoPush", "folderUndoKeep", "folderUndoDid",
                       "folderSnap", "folderUndoNext", "folderUndo",
                       "savedDeck", "projectKeepNew"), f"var G={given};" + r"""
      var APP={mode:'app'},pres={name:'C'},DR={},saves=0,
        folderUndos=[],folderRedos=[],folderUndoHold=false,folderStays='',
        folderAgain=0,
        deep=function(x){return JSON.parse(JSON.stringify(x));},
        projectPres=[G[0],G[1]];
      function put(l){projectPres=deep(l);
        l.forEach(function(d){DR[d.name]=JSON.stringify(d);});}
      function fdpName(){return '';}   /* (no page of a project is up) */
      function draftGet(n){return DR[n]||null;}
      function draftSet(n,j){DR[n]=j;return true;}
      function loadDraft(n){return DR[n]?JSON.parse(DR[n]):null;}
      function savedByName(){return null;}
      function normPres(d){return d;}
      function isBinderPres(d){return d.kind==='binder';}
      function binderOwnOf(){return '';}
      function updateUndoBtns(){} function folderSids(){}
      function folderOweDeck(){} function scheduleAutosave(){saves++;}
      put([G[0],G[1]]);
      folderUndoPush('Move',['A','B']);
      put([G[2],G[3]]);
      setTimeout(function(){
        folderUndo();
        console.log(JSON.stringify([projectPres,saves>0]));},0);""")
    assert [_said(d) for d in got[0]] == [_said(a), _said(b)]
    assert got[1] is True


def test_a_rename_is_followed_by_the_steps_kept_before_it():
    """...and a newer file that took a deleted file's name, renamed, is not
    the deleted one."""
    got = _run(("folderRecNames", "folderUndoNames"), r"""
      var J=JSON.stringify,folderRedos=[];
      function folderIsOne(n){return n==='Paper';}
      function rec(n){return J({name:n,members:[{deck:n+' - Plan'}],
        at:n+' - Plan',shows:[{id:'q',runs:[{deck:n+' - Plan'}]}]});}
      var folderUndos=[
        {snaps:{Thesis:rec('Thesis'),'Thesis - Plan':J({name:'Thesis - Plan'})},
         did:{Thesis:rec('Thesis'),'Thesis - Plan':''}},
        {label:'Rename',names:['Thesis - B','Thesis - A']}];
      folderUndoNames('Thesis - Plan','Thesis - Other');
      var a=J(folderUndos[0].snaps);
      folderUndoNames('Thesis','Paper');
      console.log(J([a,folderUndos]));""")
    assert "Other" not in got[0]
    step, ren = got[1]
    assert sorted(step["snaps"]) == ["Paper", "Paper - Plan"]
    rec = json.loads(step["snaps"]["Paper"])
    assert rec["name"] == "Paper" and rec["at"] == "Paper - Plan"
    assert rec["members"] == [{"deck": "Paper - Plan"}]
    assert rec["shows"][0]["runs"] == [{"deck": "Paper - Plan"}]
    assert step["did"]["Paper - Plan"] == ""
    assert ren["names"] == ["Paper - B", "Paper - A"]


def test_a_projects_page_takes_back_that_projects_last_step():
    """A copy from one project to another is a step of both. With no
    project's page up it is the last step of any, and a project with no
    step left has none to take."""
    got = _run(("folderUndoNext",), """
      var page='',out=[],RECS={
        Thesis:{members:[{deck:'Thesis - Plan'}]},
        Course:{members:[{deck:'Week 1'}]},Empty:{members:[]}};
      function fdpName(){return page;}
      function binderRec(n){return RECS[n]||null;}
      var l=[{snaps:{Thesis:'{}'}},
        {made:1,names:['Course','Thesis','Course - Plan']},
        {snaps:{'Thesis - Plan':'{}'}},
        {names:['Week 1'],run:1}];
      ['Thesis','Course','','Empty'].forEach(function(n){
        page=n;out.push([4,2,1].map(function(k){
          return folderUndoNext(l.slice(0,k));}));});
      console.log(JSON.stringify(out));""")
    assert got == [[2, 1, 0], [3, 1, -1], [3, 1, 0], [-1, -1, -1]]


def test_a_step_undone_leaves_the_one_that_does_it_over_again():
    """Whatever kind it is, with the steps undone before it still there. One
    that cannot be done over again leaves nothing to redo."""
    got = _run(("folderUndoKeep", "folderUndoDid", "folderUndoNext",
                "folderUndo"), """
      var folderUndos=[],folderRedos=[],folderUndoHold=0,folderAgain=0,
        folderStays='',pres=null,F={},out=[];
      function fdpName(){return '';} function binderRec(){return null;}
      function updateUndoBtns(){} function folderSids(){}
      function folderSnap(n){return F[n]||'';}
      function isBinderPres(d){return d.kind==='binder';}
      function draftSet(n,j){F[n]=j;} function loadDraft(){return null;}
      function folderOweDeck(){} function folderOweFiles(){}
      function folderOwe(){} function projDirtyBy(){}
      function binderOwnOf(){return '';} function savedDeck(){return null;}
      var projectPres=[];
      /* (put back whole: what a step leaves alone has its own tests) */
      function folderUndoPuts(u){
        var o={};
        Object.keys(u.snaps).forEach(function(n){
          if(u.snaps[n]) o[n]=JSON.parse(u.snaps[n]);});
        return o;}
      function projUnmake(u){
        var n=u.names[1],b={label:u.label,snaps:{P:F.P}};
        b.snaps[n]=F[n];
        if(!u.gone) b.again=u;
        delete F[n];return b;}
      function projGoneStep(label,bn,came){
        return {label:label,made:1,gone:1,names:[bn].concat(came)};}
      function put(n,v){F[n]=JSON.stringify(v);}
      put('P',{kind:'binder',n:0});put('A',{n:1});put('Old',{n:2});
      function step(label,names,act,more){
        var s={};names.forEach(function(n){s[n]=folderSnap(n);});
        folderUndoKeep(Object.assign({label:label,snaps:s},more));act();}
      function named(u){
        F[u.names[1]]=F[u.names[0]];delete F[u.names[0]];
        return {label:u.label,names:u.names.slice().reverse(),run:named};}
      function sent(){
        step('Send',['P'],function(){put('P',{kind:'binder',n:9});},
          {then:function(){},names:['P'],redo:sent});return true;}
      step('Move',['A'],function(){put('A',{n:7});});
      step('Delete',['P','Old'],function(){delete F.Old;});
      put('B',{});folderUndoKeep({label:'Name',names:['B','C'],run:named});
      put('New',{n:3});
      folderUndoKeep({label:'New',made:1,names:['P','New']});
      sent();
      function lists(){out.push([folderUndos.map(function(u){return u.label;}),
        folderRedos.map(function(u){return u.label;}),
        Object.keys(F).sort().join(' '),JSON.parse(F.A).n]);}
      function many(redo){
        return [1,2,3,4,5].reduce(function(p){return p.then(function(){
          folderUndo(redo);return Promise.resolve();}).then(function(){
            return new Promise(function(ok){setTimeout(ok,0);});});},
          Promise.resolve()).then(lists);}
      lists();
      many(false).then(function(){return many(true);})
        .then(function(){return many(false);})
        .then(function(){return many(true);}).then(function(){
          folderUndoKeep({label:'Lost',snaps:{P:F.P},then:function(){}});
          folderUndo();folderUndo();lists();
          folderUndoKeep({label:'Lost',snaps:{P:F.P},then:function(){}});
          folderUndo();lists();
          console.log(JSON.stringify(out));});""")
    steps = ["Move", "Delete", "Name", "New", "Send"]
    done = [steps, [], "A B New P", 7]
    back = [[], steps[::-1], "A C Old P", 1]
    assert got[:5] == [done, back, done, back, done]
    assert got[5][:2] == [steps[:4], ["Send"]]
    assert got[6][:2] == [steps[:4], []]


def test_a_new_name_goes_back_only_to_a_name_that_is_free():
    got = _run(("fdpNameBack",), """
      var folderStays='',F={'Thesis - Plan':1,Loose:1,'Thesis - Talk':1},
        out=[];
      function binderOwnOf(n){return /^Thesis - /.test(n)?'Thesis':'';}
      function binderShort(b,m){return m.deck.replace(b+' - ','');}
      function folderSnap(n){return F[n]?'{}':'';}
      function renamePresByName(a,b){
        if(!F[a]||F[b]) return false;
        delete F[a];F[b]=1;return true;}
      function go(a,b){
        folderStays='';
        var r=fdpNameBack({label:'Rename',names:[a,b],run:fdpNameBack});
        out.push([r&&r.names,folderStays]);return r;}
      var r=go('Thesis - Plan','Thesis - Intro');
      out.push([r.run===fdpNameBack,r.label]);
      go(r.names[0],r.names[1]);
      go('Thesis - Plan','Thesis - Talk');go('Gone','Loose');
      console.log(JSON.stringify(out));""")
    assert got == [
        [["Thesis - Intro", "Thesis - Plan"], ""], [True, "Rename"],
        [["Thesis - Plan", "Thesis - Intro"], ""],
        [None, "Another file is called “Talk” now, so “Plan” keeps its "
               "name"], [None, ""]]


def test_a_record_put_back_writes_the_files_that_are_others():
    """Kept in a folder on disk, a file at a path another one had, and one
    with other words, are written again; the same file is not, nor need one
    be named that has nothing at its path."""
    got = _run(("projDirtyBy",), """
      var said=[];
      function projDirty(bn,id){said.push([bn,id]);}
      var was={files:[{id:'a',path:'x.png'},{id:'b',path:'r.bib',text:'one'},
        {id:'c',path:'s.bib',text:'two'},{id:'d',path:'y.png'}]};
      projDirtyBy('Thesis',was,{files:[{id:'n',path:'x.png'},
        {id:'b',path:'r.bib',text:'one, more'},
        {id:'c',path:'s.bib',text:'two'},{id:'d',path:'z.png'}]});
      projDirtyBy('Thesis',null,was);projDirtyBy('Thesis',was,{});
      console.log(JSON.stringify(said));""")
    assert got == [["Thesis", "n"], ["Thesis", "b"]]


def test_what_undo_left_there_is_said_with_the_reason():
    got = _run(("projNamesSay", "projStaySays"), """
      console.log(JSON.stringify([
        [],[['map.png','used']],[['Plan','changed']],
        [['a.png','used'],['b.png','used']],
        [['a.png','changed'],['b.txt','changed']],
        [['a.png','changed'],['Plan','used']],
        'abcdef'.split('').map(function(n){return [n,'used'];})
      ].map(projStaySays)));""")
    assert got == [
        "",
        "“map.png” is in use, so it stays",
        "“Plan” was changed since, so it stays",
        "“a.png”, “b.png” are in use, so they stay",
        "“a.png”, “b.txt” were changed since, so they stay",
        "“a.png”, “Plan” are in use or changed since, so they stay",
        "“a”, “b”, “c”, “d” and 2 more are in use, so they stay"]


def test_a_new_presentation_stays_when_it_is_used_or_was_changed():
    got = _run(("projDeckStays",), """
      var RECS={Course:{kind:'binder',members:['Course - New']},
        Talk:{parts:['Linked']},Thesis:{members:['New','Shown','Edited']}},
        NOW={New:'{"name":"New","n":1}',Edited:'{"name":"Edited","n":2}'};
      function savedNameList(){return ['Course'];}
      function draftNames(){return ['Talk','Thesis','New'];}
      function presFacts(n){return RECS[n]||null;}
      function folderSnap(n){
        return NOW[n]||JSON.stringify({name:n,n:1});}
      function normPres(d){return d;}
      function sameDeck(a,b){return a.name===b.name&&a.n===b.n;}
      var b={name:'Thesis',shows:[{runs:[{deck:'Shown'}]}]};
      console.log(JSON.stringify(
        /* the last one: only its name is another by now */
        [['New',1],['Shown',1],['Linked',1],['Course - New',1],
         ['Edited',1],['Named again',1]].map(function(x){
          return projDeckStays(b,x[0],
            JSON.stringify({name:'as made',n:x[1],kept:1}));})
        /* a delete done over again takes what is in use, as it did */
        .concat([['Shown',1],['Edited',1]].map(function(x){
          return projDeckStays(b,x[0],
            JSON.stringify({name:x[0],n:x[1]}),1);}))));""")
    assert got == ["", "used", "used", "used", "changed", "", "", "changed"]


BIBS = ("citeKeysIn", "projExt", "projBase", "projKindOf", "projFile",
        "projFileSum", "projCites", "projFilesStay")


def test_an_added_file_stays_when_it_is_used_or_was_changed():
    """In use is on a slide, in a photo album, or cited since from a
    reference no other .bib has."""
    from test_collections import _node
    deck = assets.deck_js()
    cite = next(x for x in deck.splitlines() if "var CITE_RE=" in x)
    got = _node(cite + "\n" + "\n".join(
        lift_fn(deck, f) for f in BIBS) + """
      var SLIDES={Talk:'as [@old]'},REC={name:'Thesis',
        members:[{deck:'Talk'}],albums:[{pics:['inalbum']}],pnotes:{},
        files:[
          {id:'free',path:'a.png',size:1},{id:'onslide',path:'b.png',size:1},
          {id:'inalbum',path:'c.png',size:1},{id:'noted',path:'d.png',size:1},
          {id:'typed',path:'e.txt',size:1,text:'as added'},
          {id:'mine',path:'mine.bib',text:'@a{kept'},
          {id:'cited',path:'f.bib',text:'@a{new'},
          {id:'both',path:'g.bib',text:'@a{kept'},
          {id:'before',path:'h.bib',text:'@a{old'}]};
      function projRec(){return REC;}
      function folderSnap(n){return SLIDES[n];}
      function bibParse(t){var o={};o[t.slice(3)]={};return {entries:o};}
      function projImageRows(){return REC.files.filter(function(f){
        return projKindOf(f)==='image';}).map(function(f){
          return {k:'file',f:f,uses:f.id==='onslide'?[1]:[]};});}
      var u={files:{},cites:projCites(REC)};
      REC.files.forEach(function(f){
        if(f.id!=='mine') u.files[f.id]=projFileSum(REC,f);});
      var then=projFilesStay('Thesis',u);
      function gone(){return projFilesStay('Thesis',
        Object.assign({gone:1},u));}
      then=[then,gone()];
      /* done since */
      REC.pnotes['f:noted']=[{text:'Dawn'}];
      projFile('Thesis','typed').text='as typed';
      SLIDES.Talk='as [@old], [@new; @kept]';
      console.log(JSON.stringify([then,projFilesStay('Thesis',u),gone()]));
      """)
    ids = ["free", "onslide", "inalbum", "noted", "typed", "cited", "both",
           "before"]
    free = dict.fromkeys(ids, "")
    then = free | {"onslide": "used", "inalbum": "used"}
    since = {"noted": "changed", "typed": "changed"}
    # (a delete done over again takes what is in use, as it did)
    assert got == [[then, free], then | since | {"cited": "used"},
                   free | since]


def test_what_a_step_made_goes_and_comes_back_as_a_step():
    """An own file is deleted, one only linked in just leaves the project,
    the folders made go when they are empty, and nothing is left to redo
    when all of it stays."""
    got = _run(("projParent", "projBase", "projUnder", "projUnmake"), """
      var log=[],folderStays='',REC={name:'Thesis',
        members:[{deck:'Thesis - New',own:1},{deck:'Talk'},
          {deck:'Thesis - Kept',own:1}],
        files:[{id:'p1',path:'sky/a.png'},{id:'p2',path:'sea/b.png'}],
        dirs:['sky','sea','sky/day'],albums:[]};
      function flushTextEdits(){}
      function projRec(){return REC;}
      function binderShort(b,m){return m.deck.replace('Thesis - ','');}
      function folderSnap(n){return 'as '+n;}
      function projDeckStays(b,n){return n==='Thesis - Kept'?'changed':'';}
      function projFilesStay(){return {p1:'',p2:'used'};}
      function projStaySays(l){return l.join(' ');}
      function projFilesHold(ids){return 'bytes of '+ids;}
      function projFilesGo(b,l,go){go();}
      function binderRemove(b,n){log.push('out '+n);
        REC.members=REC.members.filter(function(m){return m.deck!==n;});}
      function deletePresByName(n){log.push('gone '+n);}
      function projFilesDrop(b,ids){log.push('files '+ids);
        REC.files=REC.files.filter(function(f){
          return ids.indexOf(f.id)<0;});}
      function projEdit(b,fn){fn(REC);}
      var u={label:'Adding 5 files',made:1,
        names:['Thesis','Other','Thesis - New','Talk','Thesis - Kept'],
        was:['','','1','2','3'],files:{p1:'',p2:''},
        dirs:['sky','sea','sky/day']};
      var back=projUnmake(u),said=folderStays;
      console.log(JSON.stringify([log,said,back.snaps,back.names,back.bytes,
        back.again===u,REC.dirs,projUnmake({label:'x',made:1,
          names:['Thesis','Thesis - Kept'],was:['','3'],files:{},dirs:[]}),
        folderStays]));""")
    log, said, snaps, names, held, again, dirs, none, stays = got
    assert log == ["out Thesis - New", "gone Thesis - New", "out Talk",
                   "files p1"]
    assert said == "Kept,changed b.png,used"
    # what Redo brings back: the project, and the file that was deleted
    assert snaps == {"Thesis": "as Thesis", "Thesis - New": "as Thesis - New"}
    assert names[:2] == ["Thesis", "Other"]
    assert held == "bytes of p1" and again is True
    assert dirs == ["sea"]
    assert none is None and stays == "Kept,changed"
