"""File control as people see it, in three looks (57z2-project-show.js).

Present on File control shows a page made for people: the project's name, a
line about it, and its files as cards, as a contents page or one large at a
time. What it lists and what it says of each file are read here, with the
two fields of the project's record that keep the choice.
test_a_project_is_presented_in_a_browser.py looks at the page.
"""

from __future__ import annotations

import pytest

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.presentations import as_presentations

pytestmark = pytest.mark.quick

DECK = assets.deck_js()


def _run(names, script):
    return run_json("\n".join(lift_fn(DECK, n) for n in names) + "\n"
                    + script)


# ---- what the page lists -------------------------------------------------

MODEL = ("pjfModel", "binderShort", "kitIsFile", "tplIsFile", "projKindOf",
         "projExt", "projParent", "projBase")


def test_the_page_lists_the_files_people_can_open():
    got = _run(MODEL, """
      var kinds={'P - Talk':'','P - Log - logbook':'logbook','Ideas':'notes',
          'P - Old':'','P - Inner':'binder'},
        b={name:'P',members:[{deck:'P - Talk'},{deck:'P - Old',hide:1},
            {deck:'P - Log - logbook',loc:'Diary'},{deck:'Gone'},
            {deck:'P - Inner'},{deck:'Ideas'}],
          albums:[{id:'a1',name:'Dives',pics:['f1','f2']},
            {id:'a2',name:'Empty',pics:[]}],
          files:[{id:'f1',path:'photos/one.png'},{id:'f3',path:'refs.bib'},
            {id:'f2',path:'photos/two.png'},
            {id:'k',path:'brand/ours.junoview-kit'},
            {id:'t',path:'templates/ours.junoview-template'}]};
      var m=pjfModel(b,{kindOf:function(d){
        return d in kinds?kinds[d]:null;}});
      console.log(JSON.stringify(m.map(function(g){return [g.dir,
        g.items.map(function(x){return [x.key,x.name,x.kind];})];})));""")
    # what is at the top first, then each folder, in the order they are met.
    # Not here: a file kept out of the tabs, one that is gone, a project, an
    # album with nothing in it, and what the project makes files with
    assert got == [
        ["", [["d:P - Talk", "Talk", "deck"], ["d:Ideas", "Ideas", "notes"],
              ["a:a1", "Dives", "album"], ["f:f3", "refs.bib", "bib"]]],
        ["Diary", [["d:P - Log - logbook", "Log", "logbook"]]],
        ["photos", [["f:f1", "one.png", "image"],
                    ["f:f2", "two.png", "image"]]]]


def test_what_each_file_is_in_words():
    got = _run(("pjfSay", "pjfPlayed", "fdpCountOf", "fdpUnit",
                "fdpKindName", "fdpFileKind", "projExt"), """
      var S={},decks={Talk:{slides:[S,{hide:1},S]},One:{slides:[S]},
          Log:{slides:[S,S]},Board:{slides:[S]},
          Notes:{cards:[{},{},{}],slides:[]}},
        FDP_EXT_KIND={md:'Markdown'};
      function folderDeck(n){return decks[n];}
      function slideIsAltOf(){return false;}
      function jnPick(c){return c;}
      function fdpKindWord(k){return k;}
      function d(n,k){return pjfSay({deck:n,kind:k||'deck'});}
      console.log(JSON.stringify([d('Talk'),d('One'),d('Log','logbook'),
        d('Board','starboard'),d('Notes','notes'),
        pjfSay({kind:'album',n:1}),pjfSay({kind:'album',n:4}),
        pjfSay({kind:'image',path:'a.png'}),pjfSay({kind:'bib',path:'a.bib'}),
        pjfSay({kind:'text',path:'read.md'}),
        pjfSay({kind:'text',path:'data.csv'})]));""")
    # (a slide left out of the show is not one to see)
    assert got == ["Presentation, 2 slides", "Presentation, 1 slide",
                   "Logbook, 2 pages", "Starboard", "Notes, 3 notes",
                   "1 picture", "4 pictures", "Picture", "References",
                   "Markdown", "CSV file"]


def test_a_file_opens_on_the_slide_its_address_names():
    got = _run(("pjShowFrom", "pjfPlayed"), """
      var pjShowSt=null,out=[],d={slides:[{hide:1},{},{},{}]};
      function folderDeck(n){return n==='Talk'?d:null;}
      function slideIsAltOf(){return false;}
      function go(n){var r=pjShowFrom(n);out.push(r===undefined?'left':r);}
      go('Talk');                    /* no show */
      pjShowSt={nm:'P'};
      go('Talk');                    /* the first that is played */
      go('Talk');                    /* come back to: where it was left */
      pjShowSt.at={key:'d:Talk',slide:2};go('Talk');
      pjShowSt.at={key:'d:Talk',slide:99};go('Talk');
      pjShowSt.at={key:'d:Other',slide:2};go('Talk');
      out.push(pjShowSt.at);go('None');
      console.log(JSON.stringify(out));""")
    assert got == ["left", 1, "left", 2, 3, "left", None, "left"]


# ---- the choice, kept ----------------------------------------------------

def test_the_look_and_the_line_are_kept_with_the_project():
    """The record's reader in the editor and the one behind Save to the
    notebooks' folder keep the same."""
    js = _run(("binderNorm",), """
      function n(x){var b=binderNorm(Object.assign({name:'P'},x));
        return [b.look===undefined?null:b.look,
          b.about===undefined?null:b.about];}
      console.log(JSON.stringify([n({look:'list',about:'Three dives'}),
        n({look:'spot'}),n({look:''}),n({look:'<b>'}),n({look:3,about:4}),
        n({about:''})]));""")
    assert js == [["list", "Three dives"], ["spot", None], [None, None],
                  [None, None], [None, None], [None, None]]
    for look, about in (("list", "Three dives"), ("spot", None), ("", None),
                        ("<b>", None), (3, 4), (None, "")):
        got = as_presentations([{"name": "P", "kind": "binder",
                                 "look": look, "about": about}])[0]
        assert [got.get("look"), got.get("about")] == js[
            [("list", "Three dives"), ("spot", None), ("", None),
             ("<b>", None), (3, 4), (None, "")].index((look, about))]


def test_a_copy_with_another_look_is_not_the_same_project():
    got = _run(("binderSig", "binderNorm"), """
      function s(x){return binderSig(Object.assign({name:'P'},x));}
      console.log(JSON.stringify([s({})===s({}),s({look:'list'})===s({}),
        s({about:'a'})===s({about:'b'}),s({look:'none'})===s({})]));""")
    assert got == [True, False, False, True]


def test_choosing_a_look_is_a_step_that_can_be_undone():
    got = _run(("pjLookSet",), """
      var rec={look:'list'},steps=[];
      function binderRec(n){return n==='P'?rec:null;}
      function projStep(nm,label,fn){steps.push(label);return fn();}
      function projEdit(nm,fn){return fn(rec);}
      function pjLookSync(){}
      pjLookSet('P','list');pjLookSet('P','spot');pjLookSet('P','');
      pjLookSet('none','list');
      console.log(JSON.stringify([rec.look,steps]));""")
    assert got == ["", ["The look when presenting"] * 2]


def test_every_look_has_a_button_and_is_drawn():
    looks = [row.split("'")[1::2] for row in
             lift_var(DECK, "PJF_LOOKS").split("],")]
    html = assets.deck_html()
    group = html[html.index('id="pr-look"'):html.index('id="pr-share"')]
    for key, name in looks:
        assert f'data-look="{key}"' in group
        assert f"<span>{name}</span>" in group
    draw = lift_fn(DECK, "pjfDraw")
    assert "(look==='list'?pjfList:look==='spot'?pjfSpot:pjfCards)" in draw


# ---- its keys ------------------------------------------------------------

KEYS = """
  var said=[],its=[{l:0,t:0},{l:100,t:0},{l:0,t:80},{l:100,t:80}].map(
    function(r,i){return {i:i,tabIndex:0,
      getBoundingClientRect:function(){return {left:r.l,top:r.t};},
      focus:function(){document.activeElement=this;},
      scrollIntoView:function(){}};}),
    document={activeElement:its[0]};
  function $$(){return its;}
  function fileKey(){return false;}
  function pjShowEnd(){said.push('end');}
  function press(k,o){
    var e=Object.assign({key:k,preventDefault:function(){this.pd=1;},
      stopPropagation:function(){this.sp=1;}},o||{});
    pjfKey(e);
    return [document.activeElement.i,!!e.pd,!!e.sp];}
"""


def test_the_keys_go_from_file_to_file_and_change_nothing():
    got = _run(("pjfKey", "fdpGridNext"), KEYS + """
      console.log(JSON.stringify([press('ArrowRight'),press('ArrowDown'),
        press('ArrowLeft'),press('ArrowUp'),press('End'),press('Home'),
        /* Enter presses the button the browser's own way; File control's
           own keys do not get here */
        press('Enter'),press('Delete'),press('F2'),press('a',{ctrlKey:true}),
        press('F5'),press('Escape'),said]));""")
    assert [g[0] for g in got[:6]] == [1, 3, 2, 0, 3, 0]
    assert all(g[1] and g[2] for g in got[:6])
    assert got[6:10] == [[0, False, True]] * 4
    assert got[10] == [0, True, True] and got[11] == [0, True, True]
    assert got[12] == ["end"]
