"""One talk made of parts.

A section can be a part: its link names another presentation and its slides
are that presentation's, copied and kept up to date. A part is brought up to
date when the talk opens, slide by slide, if it changed since, and never
over what was also changed here (test_a_linked_presentation_is_followed.py).
The Parts view lists the talk as its parts and adds, makes, updates, unlinks,
reorders and removes them.

What is copied, what counts as a change, when a part is replaced and what it
replaces run here against stubs: each is a decision, and a substring cannot
check a decision.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

_MODEL = ("partLink", "partOfSlide", "partMastBody", "partSource",
          "partLinksOf", "partReaches", "partLockAnnot",
          "partUnlockAnnot", "partFree", "partCopies", "partMasters",
          "partCmpId", "partCmpOwn", "partMastersPrune", "partCmps",
          "partNorm", "partLook", "partApply", "partAlong",
          "partsRefresh", "partIds", "lockMode", "partEditable")

_STUB = """
var partState={},draftsLoaded=true,cur=0,pres=null,DECKS={};
function deep(o){return JSON.parse(JSON.stringify(o));}
function isViewPres(p){return !!(p&&p.kind==='view');}
function presentationByName(n){return DECKS[n]?deep(DECKS[n]):null;}
function mastStore(){if(!pres.masters) pres.masters={};return pres.masters;}
function cmpStore(){if(!pres.components) pres.components={};return pres.components;}
function nextMastId(){var n=1;while(mastStore()['m'+n]) n++;return 'm'+n;}
function normSections(){if(typeof partNorm==='function') partNorm();}
function sectionRuns(){
  var out=[],last=null;
  (pres.slides||[]).forEach(function(s,i){
    var id=s.sec||'';
    if(!last||last.id!==id){last={id:id,at:i,n:0};out.push(last);}
    last.n++;
  });
  return out;
}
function T(s){return {layout:'blank',panes:[],annots:[{k:'text',x:1,y:1,
  w:5,h:5,text:s,oid:'o'+s}]};}
function words(){return pres.slides.map(function(s){
  return (s.lk?'*':'')+((s.annots||[])[0]||{}).text;});}
"""


def _run(script: str, fns: tuple[str, ...] = _MODEL,
         tables: tuple[str, ...] = ()):
    from helpers_js import along_js, js_engine, lift_fn, parts_js, refs_js
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    from helpers_js import lift_var
    pre = refs_js() + along_js() + parts_js() + "\n".join(
        [lift_var(src, v) for v in tables]
        + [lift_fn(src, f) for f in fns]) + "\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_STUB + pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


# --------------------------------------------------------------- the copy


def test_a_part_arrives_as_its_slides_marked_and_locked():
    got = _run("""
      var src={name:'Methods',sections:{a:{name:'A',trans:'fade'}},
        slides:[T('one'),T('two')]};
      src.slides[0].sec='a';src.slides[0].cuts=['k1'];
      src.slides[1].trans='';
      src.slides[1].annots.push({k:'text',text:'pinned',lock:'pos'});
      src.slides[1].annots.push({k:'text',text:'held',lock:1});
      var c=partCopies(src,'s9');
      console.log(JSON.stringify({c:c,src:src}));
    """)
    one, two = got["c"]
    assert one["sec"] == "s9" and one["lk"] == "s9"
    assert "cuts" not in one          # the part's named versions stay there
    assert one["trans"] == "fade"     # its section's arrival, onto the slide
    assert two["trans"] == ""         # a slide's own "cut" is kept
    a, pinned, held = two["annots"]
    assert (a["lock"], a["lkLock"]) == (1, 1)
    # the lock it had is remembered, to be given back on Unlink
    assert (pinned["lock"], pinned["lkLock"]) == (1, "pos")
    # one the part locked itself is the part's, and not marked
    assert held == {"k": "text", "text": "held", "lock": 1}
    # and the part itself is not touched
    assert "lk" not in got["src"]["slides"][0]


def test_a_live_link_of_the_part_is_a_copy_here_and_goes_home_a_link():
    """A live link is its file's. The talk shows a copy of what it shows
    there, a new one when that has changed; edits made here go back with the
    figure the link it was."""
    got = _run("""
      var FIG={'nb::a~live':'ONE'};
      function normRef(r){return r;}
      function refIsLive(r){return !!(pres.live&&pres.live[r]);}
      function embTaken(r){return FIG[r+'~live'];}
      function embKept(key,e){return key+(e==='ONE'?'~v0000001':'~v0000002');}
      function draftSet(n,j){DECKS[n]=JSON.parse(j);return true;}
      function deckMetaSet(){}
      function refs(d){return d.slides.map(function(s){
        return s.annots.map(function(a){return a.ref||'';}).join();});}
      var s=T('fig');s.sid='x1';
      s.annots.push({k:'cell',ref:'nb::a',x:1,y:1,w:9,h:9});
      var s2=T('kept');s2.sid='x2';
      s2.annots.push({k:'cell',ref:'nb::a~v0000009',x:1,y:1,w:9,h:9});
      DECKS.Methods={name:'Methods',live:{'nb::a':1},slides:[s,s2]};
      pres={name:'Talk',slides:[T('title')],
        sections:{s9:{name:'Methods',link:{deck:'Methods',sig:'',at:0}}}};
      partApply('s9',partLook('s9'));
      var up=[],seen=[refs(pres)];
      up.push(partsRefresh(false));             /* nothing changed */
      FIG['nb::a~live']='TWO';
      up.push(partsRefresh(false));seen.push(refs(pres));
      pres.sections.s9.link.edit=1;
      pres.slides[1].annots[0].text='changed';
      var back=partWriteBack('s9'),m=DECKS.Methods;
      up.push(partsRefresh(false));             /* and nothing after that */
      console.log(JSON.stringify({up:up,seen:seen,back:back,home:refs(m),
        words:m.slides[0].annots[0].text,live:m.live,why:partState.s9.why}));
    """, _MODEL + ("partWriteBack",))
    assert got["up"] == [[], ["Methods"], []]
    assert got["seen"] == [
        ["", ",nb::a~v0000001", ",nb::a~v0000009"],
        ["", ",nb::a~v0000002", ",nb::a~v0000009"]]
    assert got["back"] is True and got["words"] == "changed"
    assert got["home"] == [",nb::a", ",nb::a~v0000009"]
    assert got["live"] == {"nb::a": 1} and got["why"] == "current"


def test_a_new_part_takes_the_live_links_on_its_slides():
    got = _run("""
      pres={name:'Talk',talkMins:20,tokens:{c:{ink:'#123'}},
        live:{'nb::a':1,'nb::b':1},slides:[]};
      var s=T('fig');s.annots.push({k:'cell',ref:'nb::a'});
      console.log(JSON.stringify([partNewDeck('Methods',[s]),
        partNewDeck('Words',[T('w')])]));
    """, _MODEL + ("partNewDeck",), ("PART_NOT_TAKEN",))
    assert got[0]["live"] == {"nb::a": 1}
    assert got[0]["tokens"] == {"c": {"ink": "#123"}}
    assert "talkMins" not in got[0] and "live" not in got[1]


def test_unlink_gives_back_exactly_the_locks_the_part_had():
    got = _run("""
      var s={lk:'s9',annots:[{lock:1,lkLock:1},{lock:1,lkLock:'pos'},
        {lock:1}]};
      partFree(s,{});
      console.log(JSON.stringify(s));
    """)
    assert got == {"annots": [{}, {"lock": "pos"}, {"lock": 1}]}


def test_a_mark_sees_content_and_not_the_names_the_editor_mints():
    got = _run("""
      function like(a,b,m,n){return partSame(partSigs(a,m),partSigs(b,n));}
      var a=[T('one')],b=deep(a);
      b[0].annots[0].oid='other';b[0].sid='sx';b[0].sec='q';b[0].lk='q';
      b[0].annots[0].lock=1;b[0].annots[0].lkLock=1;
      var c=deep(a);c[0].annots[0].text='ONE';
      /* a master is compared by what it looks like, not by its id */
      var m1={m1:{name:'Dark',bg:'#000'}},m2={m7:{name:'Mine',bg:'#000'}};
      var d=deep(a);d[0].mast='m1';var e=deep(a);e[0].mast='m7';
      var f=deep(a);f[0].mast='m7';
      console.log(JSON.stringify({same:like(a,b),text:like(a,c),
        mast:like(d,e,m1,m2),look:like(d,f,m1,{m7:{bg:'#fff'}})}));
    """)
    assert got == {"same": True, "text": False, "mast": True, "look": False}


# -------------------------------------------------------------- the update


_TALK = """
  DECKS.Methods={name:'Methods',slides:[T('m1'),T('m2')]};
  pres={name:'Talk',slides:[T('title')],
    sections:{s9:{name:'Methods',link:{deck:'Methods',sig:'',at:0}}}};
  partApply('s9',partLook('s9'));
  pres.slides.push(T('questions'));
"""


def test_a_part_changed_there_is_brought_up_to_date_where_it_was():
    got = _run(_TALK + """
      var before=words();
      var quiet=partsRefresh(false);               /* nothing changed */
      DECKS.Methods.slides.push(T('m3'));
      DECKS.Methods.slides[0].annots[0].text='m1!';
      var up=partsRefresh(false);
      console.log(JSON.stringify({before:before,quiet:quiet,up:up,
        after:words(),state:partState.s9.why}));
    """)
    assert got["before"] == ["title", "*m1", "*m2", "questions"]
    assert got["quiet"] == []
    assert got["up"] == ["Methods"]
    assert got["after"] == ["title", "*m1!", "*m2", "*m3", "questions"]
    assert got["state"] == "updated"


def test_copies_changed_here_are_never_overwritten_unasked():
    """What was changed here stays, and the rest goes on following the
    part. A slide changed in both is as it is here, until it is discarded."""
    got = _run(_TALK + """
      var out=[];
      function look(force){
        var up=partsRefresh(force);
        out.push([up,partState.s9.why,words()]);}
      pres.slides.splice(2,1);                      /* deleted here */
      look(false);
      DECKS.Methods.slides[0].annots[0].text='m1!'; /* another changed there */
      look(false);
      pres.slides[1].annots[0].text='mine';         /* the same in both */
      DECKS.Methods.slides[0].annots[0].text='m1?';
      look(false);look(false);
      look(true);                                   /* discarded */
      console.log(JSON.stringify(out));
    """)
    assert got == [
        [[], "here", ["title", "*m1", "questions"]],
        [["Methods"], "here", ["title", "*m1!", "questions"]],
        [[], "both", ["title", "*mine", "questions"]],
        [[], "both", ["title", "*mine", "questions"]],
        [["Methods"], "updated", ["title", "*m1?", "*m2", "questions"]]]


def test_the_talks_own_slides_in_a_parts_section_survive_an_update():
    got = _run(_TALK + """
      var mine=T('mine');mine.sec='s9';
      pres.slides.splice(3,0,mine);                 /* after the part's */
      DECKS.Methods.slides.push(T('m3'));
      partsRefresh(false);
      console.log(JSON.stringify(words()));
    """)
    assert got == ["title", "*m1", "*m2", "*m3", "mine", "questions"]


def test_a_part_that_cannot_be_found_keeps_its_slides_and_says_so():
    got = _run(_TALK + """
      delete DECKS.Methods;
      draftsLoaded=false;partsRefresh(false);var w1=partState.s9.why;
      draftsLoaded=true;partsRefresh(true);var w2=partState.s9.why;
      console.log(JSON.stringify({w1:w1,w2:w2,slides:words()}));
    """)
    # still loading is not missing
    assert got["w1"] == "waiting" and got["w2"] == "missing"
    assert got["slides"] == ["title", "*m1", "*m2", "questions"]


def test_a_part_never_contains_the_talk_it_is_part_of():
    got = _run("""
      DECKS.A={name:'A',slides:[],sections:{x:{link:{deck:'B'}}}};
      DECKS.B={name:'B',slides:[],sections:{y:{link:{deck:'C'}}}};
      DECKS.C={name:'C',slides:[]};
      pres={name:'C',slides:[]};
      console.log(JSON.stringify([partReaches('A','C'),partReaches('B','A'),
        partReaches('C','A')]));
    """)
    assert got == [True, False, False]


def test_a_master_comes_with_its_slides_once_and_goes_with_them():
    got = _run("""
      DECKS.P={name:'P',masters:{m1:{name:'Dark',bg:'#000'}},
        slides:[T('a'),T('b')]};
      DECKS.P.slides[0].mast='m1';DECKS.P.slides[1].mast='m1';
      pres={name:'Talk',masters:{m1:{name:'Mine',bg:'#fff'}},
        slides:[T('own')],sections:{s9:{name:'P',link:{deck:'P'}}}};
      pres.slides[0].mast='m1';
      partApply('s9',partLook('s9'));
      var once=JSON.stringify(pres.masters),worn=pres.slides.map(
        function(s){return s.mast;});
      partApply('s9',partLook('s9'));                /* again: no second */
      var twice=JSON.stringify(pres.masters);
      pres.slides=pres.slides.filter(function(s){return !s.lk;});
      partMastersPrune();
      console.log(JSON.stringify({once:JSON.parse(once),worn:worn,
        same:once===twice,pruned:pres.masters}));
    """)
    assert got["once"] == {"m1": {"name": "Mine", "bg": "#fff"},
                           "m2": {"name": "Dark", "bg": "#000", "lk": 1}}
    assert got["worn"] == ["m1", "m2", "m2"]
    assert got["same"] is True
    assert got["pruned"] == {"m1": {"name": "Mine", "bg": "#fff"}}


def test_a_parts_slide_that_leaves_its_section_is_the_talks_own():
    got = _run(_TALK + """
      pres.slides[2].sec='';                        /* merged up, say */
      partNorm();
      console.log(JSON.stringify({lk:pres.slides.map(function(s){
        return s.lk||'';}),locks:pres.slides[2].annots}));
    """)
    assert got["lk"] == ["", "s9", "", ""]
    assert got["locks"] == [{"k": "text", "x": 1, "y": 1, "w": 5, "h": 5,
                             "text": "m2", "oid": "om2"}]


# ------------------------------------------------------------- the wiring


def test_a_talk_opens_showing_its_parts_as_they_are(out):
    load = out.split("  function loadPresentation(name){")[1] \
        .split("\n  }\n")[0]
    assert ("    if(typeof partsOnLoad==='function'&&partsOnLoad()) "
            "histReset();") in load
    on = out.split("  function partsOnLoad(){")[1].split("\n  }\n")[0]
    # not before the draft store has answered
    assert "    if(!pres||!draftsLoaded) return false;" in on
    # ...and the talk the page opened on, once it has
    boot = out.split("  function initFirstPresentation(){")[1] \
        .split("\n  }\n")[0]
    assert "      if(typeof partsAfterDrafts==='function') partsAfterDrafts();" \
        in boot


def test_the_link_and_the_mark_survive_every_load_and_undo(out):
    norm = out.split("  function normPres(p,stem,how){")[1]
    assert "        if(typeof s.lk==='string'&&s.lk) o.lk=s.lk;" in norm
    assert "          keep[k].link={deck:d.link.deck,sig:String(d.link.sig||'')," \
        in norm
    assert "        if(m[k].link) out[k].link=m[k].link;" in out
    assert "        if(!pres.sections[k].link) delete pres.sections[k].link;" \
        in out
    ns = out.split("  function normSections(){")[1].split("\n  }\n")[0]
    assert "    if(typeof partNorm==='function') partNorm();" in ns


def test_a_part_keeps_its_order_and_takes_no_slide_in(out):
    drop = out.split("      var tgt=filmDropTarget(row,e);")[1] \
        .split("      var to=tgt.to;")[0]
    assert "partGuardMove(from,tgt.sec)" in drop
    mv = out.split("  function moveSlide(i,d){")[1].split("\n  }\n")[0]
    assert "&&(partGuardMove(i)||partGuardMove(j))) return;" in mv
    nv = out.split("  function newVersion(lay,arr){")[1].split("\n  }\n")[0]
    assert "    if(typeof partSafeAt==='function') at=partSafeAt(at);" in nv
    cp = out.split("  function slideCopyAt(source,i){")[1] \
        .split("\n  }\n")[0]
    assert "      if(cp.lk) partFree(cp);" in cp
    assert "      at=partSafeAt(at);" in cp
    sec = out.split("  function newSection(at,name,quiet){")[1] \
        .split("\n  }\n")[0]
    assert "partOfSlide(pres.slides[at])" in sec


def test_the_parts_view_has_its_doors(out):
    deck = assets.deck_html()
    assert 'id="mi-parts"' in deck and ">Contents<" in deck
    assert 'id="where-part"' in deck
    assert "['parts','Contents']" in out
    assert "      if(m==='parts'){openParts();return;}" in out
    assert "  partsBoot();" in out
    # the divider of a part says "linked" in words: a live copy, not the chain
    # link, which read as "these two are joined", and no arrows
    assert "      pb.textContent='linked';" in out
    assert "bic('link')+' part'" not in out
    # it is in #deck, over the slide, and its questions with it
    assert "    if($('#deck-parts')) host=document.body;" not in out
    assert "'mi-parts':'parts include input subfile" in out
    assert "57-parts" in assets.DECK_PARTS


def test_a_renamed_part_is_followed(out):
    assert out.count("partRenamed(old,nm);") == 2


def test_the_help_says_how():
    help_html = " ".join(assets.help_html().split())
    assert "One talk made of parts." in help_html
    assert "<i>File &rsaquo; Contents</i>" in help_html
    assert "<b>Link a presentation in</b>" in help_html
    assert "\\input" in help_html


def test_links_to_a_part_s_objects_survive_its_updates():
    """A link name (lid) or a link (lnk) the talk gives a part's object is
    the talk's, not "changed here", and an Update carries it to the fresh
    copy."""
    got = _run("""
      DECKS.P={name:'P',slides:[T('a'),T('b')]};
      DECKS.P.slides[0].sid='x1';DECKS.P.slides[1].sid='x2';
      pres={name:'Talk',slides:[T('own')],
        sections:{s9:{name:'P',link:{deck:'P'}}}};
      partApply('s9',partLook('s9'));
      var part=pres.slides.filter(function(s){return s.lk==='s9';});
      part[0].annots[0].lid='lA';                  /* linked to, here */
      part[1].annots[0].lnk=[{of:'lZ',k:'w'}];     /* and linking out */
      var here=partLook('s9').hereChanged;
      DECKS.P.slides[1].annots[0].text='b, edited at home';
      partApply('s9',partLook('s9'));               /* Update */
      part=pres.slides.filter(function(s){return s.lk==='s9';});
      console.log(JSON.stringify({here:here,lid:part[0].annots[0].lid,
        lnk:part[1].annots[0].lnk,text:part[1].annots[0].text}));
    """)
    assert got["here"] is False
    assert got["lid"] == "lA"
    assert got["lnk"] == [{"of": "lZ", "k": "w"}]
    assert got["text"] == "b, edited at home"
