"""Two files that show the same cell of a notebook each keep their own picture.

A figure on a slide is a copy kept with the file. The editor holds one copy
for each name, for every file that is open, so a second copy of a cell goes by
a version of the cell's name (``nb::cell:p3~v01k2j3f``). Without it, a file
saved before its notebook was run again would open with the newer file's
figure, and be saved with it. The editor gives a version to a file it reads
(10-decks.js, "A version of a cell"), the server to a project's file
(notebook/deck_copies.py). A live link's picture is its own file's, and a
window that is closed before the project has a new figure comes back with it.

The editor's half runs here as it ships, lifted out of the deck (store_js).
What it does in a real page is in the twin file, _in_a_browser.
"""

from __future__ import annotations

import copy
import json

import pytest

from helpers_js import js_engine, lift_fn, read_js, run_json, store_js
from junoview import assets
from junoview.notebook.deck_api import Item
from junoview.notebook.deck_copies import (
    cell_of,
    copy_named,
    copy_sum,
    own_copies,
    same_copy,
)
from junoview.notebook.deck_schema import validate_deck
from junoview.server.state import _AppState, _keep_embedded

js_only = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _pic(word: str) -> str:
    """A card with a picture that is ``word``."""
    return ('<div class="cardbody"><div class="cb-fig"><img src="data:image/'
            f'png;base64,{word}" alt=""></div></div>')


def _kept(word: str, **more) -> dict:
    return {"title": "Fig", "kind": "figure", "html": _pic(word), **more}


def _deck(name: str, ref: str, word: str | None = None, **more) -> dict:
    d = {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "cell", "x": 1, "y": 1, "w": 9, "h": 9, "ref": ref}]}],
        **more}
    if word is not None:
        d["emb"] = {ref: _kept(word)}
    return d


def _ref(d: dict) -> str:
    return d["slides"][0]["annots"][0]["ref"]


def _word(d: dict) -> str:
    """The picture a presentation's first figure shows."""
    return d["emb"][_ref(d)]["html"].split("base64,")[1].split('"')[0]


# ------------------------------------------------------------ the names

@js_only
def test_the_editor_and_the_server_give_a_copy_the_same_name():
    copies = [
        {"html": "<p>one</p>"},
        {"html": "<p>one</p>", "code": "x = 1"},
        {"html": "<p>é 😀 \u2028</p>", "code": "# ü"},
        # half a character, as a cut string can leave one
        {"html": "half \ud83d end", "code": "\udc00"},
        {"html": _pic("A" * 5000)},
    ]
    script = store_js() + f"var L={json.dumps(copies)};" + """
      console.log(JSON.stringify(L.map(function(e){
        return [embSum(e),embKept('nb::c',e)];})));"""
    got = run_json(script)
    assert [g[0] for g in got] == [copy_sum(c) for c in copies]
    assert all(len(g[0]) == 7 for g in got)
    # the first keeps the cell's own name, and the second is that figure
    # with its code; the others are versions of it
    assert [g[1] for g in got] == ["nb::c", "nb::c"] + [
        "nb::c~v" + copy_sum(c) for c in copies[2:]]


PAIRS = [
    # one figure: the numbers a notebook gives, what a page measured, the
    # scripts a saved copy is written without
    ('<div class="cardbody" data-mdclamp="1">x</div>',
     '<div class="cardbody">x</div>', True),
    ('<div class="cardbody mdclamp">x</div>',
     '<div class="cardbody">x</div>', True),
    ('<div><p data-jvout="4">x</p></div>', "<div><p>x</p></div>", True),
    ('<div><mjx-container ctxtmenu_counter="3" style="font-size: 98%;">m'
     "</mjx-container></div>",
     '<div><mjx-container ctxtmenu_counter="9" style="">m</mjx-container>'
     "</div>", True),
    (_pic("AAA"), _pic("AAA"), True),
    # two
    (_pic("AAA"), _pic("AAB"), False),
    ("<div><p>one</p></div>", "<div><p>two</p></div>", False),
    (_pic("AAA"), "", False),
]


@js_only
def test_one_figure_or_two_is_the_same_answer_on_both_sides():
    script = store_js() + f"var L={json.dumps(PAIRS)};" + """
      console.log(JSON.stringify(L.map(function(p){
        return embIs({html:p[0]},{html:p[1]});})));"""
    assert run_json(script) == [p[2] for p in PAIRS]
    assert [same_copy({"html": a}, {"html": b}) for a, b, _ in PAIRS] \
        == [p[2] for p in PAIRS]
    # the code tells two apart where both have it, and only there
    one = {"html": "<p>x</p>", "code": "a"}
    assert not same_copy(one, {**one, "code": "b"})
    assert same_copy(one, {"html": "<p>x</p>"})


@js_only
def test_a_version_is_its_cell_to_whoever_asks_the_notebook():
    got = run_json(store_js() + """
      notebook('nb',{'cell:p1':{title:'Now',html:'<i>NOW</i>'}});
      embPut('nb::cell:p1~v0000001',{title:'Was',html:'<i>WAS</i>'});
      function say(r){var it=resolveRef(r);
        return [splitRef(r),refCell(r),refVer(r),it&&it.ns,it&&it.anchor,
          normRef(r),embAt(r)];}
      var r={v:say('nb::cell:p1~v0000001'),n:say('nb::cell:p1~v0000001-12'),
        live:splitRef('nb::cell:p1~live'),
        bare:[splitRef('cell:p1~v0000001'),normRef('cell:p1~v0000001')],
        /* a name that only ends like one is a name */
        plain:[splitRef('nb::a~v12'),splitRef('nb::x~verse')]};
      ITEMS={};APP.order=[];
      r.shut=[resolveRef('nb::cell:p1~v0000001'),normRef('cell:p1~v0000001')];
      console.log(JSON.stringify(r));""")
    v = "nb::cell:p1~v0000001"
    assert got["v"] == [["nb", "cell:p1"], "nb::cell:p1", "~v0000001",
                        v, "cell:p1", v, v]
    assert got["n"][1:4] == ["nb::cell:p1", "~v0000001-12", v + "-12"]
    assert got["live"] == ["nb", "cell:p1"]
    assert got["bare"] == [[None, "cell:p1"], v]
    assert got["plain"] == [["nb", "a~v12"], ["nb", "x~verse"]]
    # with the notebook shut it is the copy kept under that name
    assert got["shut"][0]["title"] == "Was" and got["shut"][0]["ns"] == v
    assert got["shut"][1] == v


# -------------------------------------------------- the project's file

def test_a_project_file_with_two_copies_of_a_figure_keeps_both():
    old = [_deck("Old talk", "nb::a", "ONE"), _deck("New talk", "nb::a", "TWO"),
           _deck("Third", "nb::a", "ONE"), _deck("Other", "nb::b", "ONE")]
    was = copy.deepcopy(old)
    got = own_copies(old)
    name = "nb::a~v" + copy_sum(_kept("TWO"))
    assert [_ref(d) for d in got] == ["nb::a", name, "nb::a", "nb::b"]
    assert [_word(d) for d in got] == ["ONE", "TWO", "ONE", "ONE"]
    # what it was given is as it was, and what needs no name is handed back
    assert old == was
    assert got[0] is old[0] and got[2] is old[2] and got[3] is old[3]
    # read again it is the same, whatever order the file has them in
    assert own_copies(got) == got
    assert own_copies(got[::-1]) == got[::-1]


def test_every_place_a_presentation_names_a_figure_is_renamed():
    new = _deck("New", "nb::a", "TWO")
    new["slides"][0]["panes"] = ["nb::a", None]
    new["slides"][0]["annots"] += [
        {"k": "flip", "frames": [{"ref": "nb::a"}, {"src": "data:,x"}]},
        {"k": "chart", "ref": "nb::a"}, {"k": "text", "text": "nb::a"}, None]
    new["lecs"] = [{"sl": {"x": {"annots": [{"k": "cell", "ref": "nb::a"}]},
                           "y": None}}]
    col = {"name": "Col", "kind": "collection", "slides": [],
           "items": [{"k": "cell", "ref": "nb::a", "under": [
               {"k": "cell", "ref": "nb::a"}, {"k": "note", "md": "x"}]}],
           "emb": {"nb::a": _kept("TWO")}}
    got = own_copies([_deck("Old", "nb::a", "ONE"), new, col])
    name = "nb::a~v" + copy_sum(_kept("TWO"))
    s = got[1]["slides"][0]
    assert s["panes"] == [name, None]
    assert s["annots"][1]["frames"] == [{"ref": name}, {"src": "data:,x"}]
    # a chart's table is the notebook's, and words are words
    assert s["annots"][2]["ref"] == "nb::a"
    assert s["annots"][3]["text"] == "nb::a"
    assert got[1]["lecs"][0]["sl"]["x"]["annots"][0]["ref"] == name
    it = got[2]["items"][0]
    assert [it["ref"], it["under"][0]["ref"]] == [name, name]
    assert list(got[2]["emb"]) == [name]


def test_a_live_link_and_a_name_already_given_are_left_alone():
    live = _deck("Follows", "nb::a", "THREE", live={"nb::a": 1})
    # a version nothing else has keeps its name, though its figure has been
    # updated since it was given
    ver = _deck("Own", "nb::a~v0k3x9qz", "FOUR")
    got = own_copies([_deck("Old", "nb::a", "ONE"), live, ver])
    assert got[1] is live and got[2] is ver
    # two updated to one figure go by one name again
    ver["emb"][_ref(ver)] = _kept("ONE")
    late = _deck("Late", "nb::a~v1111111", "FIVE")
    got = own_copies([_deck("Old", "nb::a", "ONE"), ver, late])
    assert [_ref(d) for d in got] == ["nb::a", "nb::a~v0k3x9qz",
                                      "nb::a~v1111111"]
    # nothing to compare: words where copies should be
    odd = [None, {"emb": 3}, {"name": "x", "emb": {"nb::a": "?", "b": {}}}]
    assert own_copies(odd) == odd


def test_two_names_that_would_clash_are_numbered(monkeypatch):
    from junoview.notebook import deck_copies
    monkeypatch.setattr(deck_copies, "copy_sum", lambda c: "0000000")
    got = own_copies([_deck(w, "nb::a", w) for w in ("A", "B", "C", "D")])
    assert [_ref(d) for d in got] == ["nb::a", "nb::a~v0000000",
                                      "nb::a~v0000000-2", "nb::a~v0000000-3"]


def test_the_desktop_app_reads_its_file_so(tmp_path):
    f = tmp_path / "junoview_project.json"
    f.write_text(json.dumps({"rev": 3, "presentations": [
        _deck("Old talk", "nb::a", "ONE"),
        _deck("New talk", "nb::a", "TWO")]}), encoding="utf-8")
    state = _AppState(tmp_path)
    name = "nb::a~v" + copy_sum(_kept("TWO"))
    assert [_ref(d) for d in state.presentations] == ["nb::a", name]
    # changed on disk by something else, a git pull say
    f.write_text(json.dumps({"rev": 4, "presentations": [
        _deck("Old talk", "nb::a", "ONE"), _deck("New talk", "nb::a", "SIX")
    ]}), encoding="utf-8")
    state._sync()
    assert [_word(d) for d in state.presentations] == ["ONE", "SIX"]
    assert _ref(state.presentations[1]) == "nb::a~v" + copy_sum(_kept("SIX"))


def test_a_name_the_page_has_since_given_finds_its_copy():
    """The page sends a presentation without its copies; one whose figure it
    has renamed meanwhile is written with the copy the file has under the
    old name, never without."""
    name = "nb::a~v" + copy_sum(_kept("TWO"))
    held = [_deck("Talk", "nb::a", "TWO")]
    got = _keep_embedded(held, [_deck("Talk", name)])
    assert got[0]["emb"][name] == _kept("TWO")
    # one it has no copy of is not made up
    got = _keep_embedded(held, [_deck("Talk", "nb::a~v0000000")])
    assert "nb::a~v0000000" not in got[0]["emb"]
    assert copy_named("nb::a", held[0]["emb"]) is None
    assert copy_named("nb::b" + name[5:], held[0]["emb"]) is None


def test_the_file_format_and_its_reader_know_a_version():
    ref = "sea_ice::cell:p3~v0k3x9qz"
    assert validate_deck(_deck("Talk", ref, "ONE")) == []
    assert cell_of(ref) == "sea_ice::cell:p3" == cell_of(ref + "-2")
    assert Item({"k": "cell", "ref": ref}).name == "cell:p3"


# ----------------------------------------------- files read in the editor

FILE = store_js() + read_js() + r"""
function pic(w){return {title:'Fig',kind:'figure',
  html:'<div class="cardbody"><img src="data:image/png;base64,'+w+'"></div>'};}
function file(name,ref,w,more){
  var d=Object.assign({name:name,slides:[{annots:[{k:'cell',ref:ref}]}]},
    more||{});
  if(w){d.emb={};d.emb[ref]=pic(w);}
  return d;}
function ref(p){return p.slides[0].annots[0].ref;}
/* the picture `p` shows with it on screen */
function shows(p){return withDeck(p,function(){
  var b=cloneBody(ref(p));
  return b?/base64,(\w*)/.exec(b.outerHTML)[1]:null;});}
"""


@js_only
def test_a_file_opens_with_the_figure_it_was_saved_with():
    got = run_json(FILE + """
      var a=normPres(file('New','nb::a','TWO')),
        b=normPres(file('Old','nb::a','ONE')),
        c=normPres(file('Old again','nb::a','ONE')),
        d=normPres(file('Newer','nb::a','TWO'));
      /* with the notebook open, and run again since */
      notebook('nb',{a:Object.assign(pic('THREE'),{})});
      console.log(JSON.stringify([[a,b,c,d].map(shows),[a,b,c,d].map(ref),
        /* and it is what each is saved with */
        [a,b].map(function(p){return withDeck(p,function(){
          return embTaken(ref(p)).html;});}).map(function(h){
            return /base64,(\\w*)/.exec(h)[1];}),
        Object.keys(EMBED).length]));""")
    assert got[0] == ["TWO", "ONE", "ONE", "TWO"]
    # one name a picture, so files that show the same one share it
    assert got[1][0] == got[1][3] == "nb::a" and got[1][1] == got[1][2]
    assert got[1][1].startswith("nb::a~v")
    assert got[2] == ["TWO", "ONE"] and got[3] == 2


@js_only
def test_a_copy_kept_without_its_code_takes_it_from_one_that_has_it():
    got = run_json(FILE + """
      function coded(n,w,c){var f=file(n,'nb::a',w);f.emb['nb::a'].code=c;
        return f;}
      var a=normPres(file('Bare','nb::a','ONE')),
        b=normPres(coded('Coded','ONE','x=1'));
      var r=[ref(a),ref(b),EMBED['nb::a'].code];
      /* another figure's code is not its code, nor is a later one */
      normPres(coded('Later','ONE','x=2'));
      normPres(file('Bare','nb::b','ONE'));
      EMBED['nb::b~live']=pic('TWO');
      var l=coded('Link','ONE','y=1');l.live={'nb::b':1};
      l.emb={'nb::b':Object.assign(pic('ONE'),{code:'y=1'})};
      l.slides[0].annots[0].ref='nb::b';normPres(l);
      r.push(EMBED['nb::a'].code,EMBED['nb::b'].code,
        EMBED['nb::b~live'].code||'');
      console.log(JSON.stringify(r));""")
    assert got == ["nb::a", "nb::a", "x=1", "x=1", "", ""]


@js_only
def test_a_live_link_keeps_what_it_showed_apart():
    got = run_json(FILE + """
      var keeps=normPres(file('Keeps','nb::a','ONE')),
        link=normPres(file('Link','nb::a','TWO',{live:{'nb::a':1}}));
      var shut=[shows(keeps),shows(link)];
      notebook('nb',{a:pic('THREE')});
      var open=[shows(keeps),shows(link)];
      /* made a kept copy again: of what it shows, and its own */
      withDeck(link,function(){pres=link;refUnlink('nb::a');});
      var cut=[shows(keeps),shows(link),ref(link)!==ref(keeps),link.live];
      console.log(JSON.stringify([shut,open,cut,ref(keeps)]));""")
    assert got[0] == ["ONE", "TWO"]          # the notebook is not open
    assert got[1] == ["ONE", "THREE"]
    assert got[2] == ["ONE", "THREE", True, {}]
    assert got[3] == "nb::a"


@js_only
def test_an_update_is_this_figures_in_every_file_that_shares_it():
    got = run_json(FILE + """
      var a=normPres(file('A','nb::a','ONE')),b=normPres(file('B','nb::a','ONE')),
        old=normPres(file('Old','nb::a','ZERO'));
      withDeck(a,function(){embStore(embAt(ref(a)),pic('TWO'));});
      var after=[a,b,old].map(shows);
      /* put back, by the button or by an undo */
      pres=a;embRestore([embAt(ref(a))]);
      console.log(JSON.stringify([after,[a,b,old].map(shows)]));""")
    assert got == [["TWO", "TWO", "ZERO"], ["ONE", "ONE", "ZERO"]]


@js_only
def test_putting_a_live_links_figure_back_cuts_it_and_nothing_else():
    got = run_json(FILE + """
      notebook('nb',{a:pic('THREE')});
      var keeps=normPres(file('Keeps','nb::a','ONE')),
        link=normPres(file('Link','nb::a','TWO',{live:{'nb::a':1}}));
      pres=link;
      var at=embAt('nb::a'),was=EMBED[at];
      embStore(at,pic('THREE'));
      var n=embRestore([at]);
      console.log(JSON.stringify([at,n,shows(link),shows(keeps),
        pres.live]));""")
    assert got == ["nb::a~live", {"n": 1, "unlinked": 1}, "TWO", "ONE", {}]


@js_only
def test_undoing_an_update_puts_the_figure_back_before_the_slide_is_drawn():
    """The copies are back before the deck is drawn again, and a live link is
    cut after it: what the undo restores still says it is one."""
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in
                    ("undo", "redo", "histEmbPut", "histEmbCut"))
    got = run_json(FILE + """
      var undoStack=[],redoStack=[],histSnap='',histHeadMarks=[],log=[];
      function histOnFiles(){return false;}
      function roHere(){return false;}
      function toastAway(){} function updateUndoBtns(){}
      function presentRowsSync(){} function histHeadTo(){}
      /* (nobody else is in the file: 10-decks.js, "Other people's
         changes are in no step") */
      function histCatch(){} function histWithOthers(s){return s;}
      function histNoStep(){return false;}
      function histState(){return JSON.stringify(pres);}
      function histRestore(s){pres=JSON.parse(s);log.push(['drawn',now()]);}
      function refresh(){log.push(['again',now()]);}
      /* what the slide shows, and whether it is a live link */
      function now(){var e=embFor(ref(pres));
        return [/base64,(\\w*)/.exec(cloneBody(ref(pres)).outerHTML)[1],
          refIsLive(ref(pres))];}
    """ + fns + """
      function run(link){
        ITEMS={};APP.order=[];EMBED={};embItems={};embWeak={};log=[];
        var keeps=normPres(file('Keeps','nb::a','ONE'));
        pres=normPres(file('Mine','nb::a','ONE',
          link?{live:{'nb::a':1}}:null));
        notebook('nb',{a:pic('TWO')});
        var at=embAt('nb::a'),was={},then={};
        was[at]=EMBED[at];embStore(at,pic('TWO'));then[at]=EMBED[at];
        undoStack=[histState()];redoStack=[];histSnap=histState();
        histHeadMarks=[{depth:1,emb:{was:was,now:then}}];
        var r=[now()];undo();r.push(now());redo();r.push(now());
        return [r,log,shows(keeps)];}
      console.log(JSON.stringify([run(false),run(true)]));""")
    kept, link = got
    assert kept[0] == [["TWO", False], ["ONE", False], ["TWO", False]]
    assert kept[1] == [["drawn", ["ONE", False]], ["drawn", ["TWO", False]]]
    # (both files show the one copy)
    assert kept[2] == "TWO"
    assert link[0] == [["TWO", True], ["ONE", False], ["TWO", True]]
    assert link[1] == [["drawn", ["TWO", True]], ["again", ["ONE", False]],
                       ["drawn", ["TWO", True]]]
    assert link[2] == "ONE"


@js_only
def test_a_file_saved_with_one_notebook_open_has_short_names():
    """Such a file names its figures without the notebook ("cell:p1"). Which
    notebook that is can only be told while one is open that has the cell."""
    got = run_json(FILE + """
      embPut('one::a',pic('ONE'));
      /* the kept copies of another notebook's cell are not this file's */
      var shut=normPres(file('Shut','a','MINE'));
      var r={shut:[ref(shut),shows(shut),EMBED['one::a'].html!==
        embFor('a').html]};
      /* ...unless it is that very figure */
      EMBED={};embItems={};embPut('one::a',pic('ONE'));
      r.same=ref(normPres(file('Same','a','ONE')));
      /* and so with its notebook open */
      EMBED={};embItems={};notebook('two',{a:pic('NOW')});
      r.open=ref(normPres(file('Open','a','MINE')));
      r.stem=ref(normPres(file('Own','a','OTHER'),'two'));
      console.log(JSON.stringify(r));""")
    assert got["shut"] == ["a", "MINE", True]
    # refNamed is not in this harness's reader, so a bare ref stays bare
    assert got["same"] == "a" and got["open"] == "a"
    assert got["stem"].startswith("a~v")


@js_only
def test_a_bare_name_is_read_as_the_open_notebooks():
    got = run_json(FILE + """
      embPut('a',pic('MINE'));
      var before=refNamed('a');                 /* nothing open has it */
      notebook('nb',{a:pic('NOW')});
      var n=refNamed('a'),kept=EMBED[n]&&EMBED[n].html===pic('MINE').html;
      embPut('nb::b',pic('NEW'));embPut('b',pic('MINE B'));
      notebook('nb',{a:pic('NOW'),b:pic('NOW B')});
      var b=refNamed('b');
      embIdbIn=false;var early=refNamed('b');   /* not all copies are here */
      console.log(JSON.stringify([before,n,kept,b,EMBED[b].html===
        pic('MINE B').html,early]));""")
    assert got[:3] == ["a", "nb::a", True]
    # its copy goes along, under a name of its own where another is kept
    assert got[3].startswith("nb::b~v") and got[4] is True
    assert got[5] == "b"


@js_only
def test_the_names_a_file_goes_by_are_not_a_change_to_it():
    """Compared with the one here, a file read from disk is the same file
    whatever its figures are called, and another one when a picture is
    different, though not a word is."""
    got = run_json(FILE + """
      var other=normPres(file('Other','nb::a','ZERO')),
        here=normPres(file('Talk','nb::a','ONE')),
        again=normPres(file('Talk','nb::a','ONE')),
        moved=normPres(file('Talk','nb::a','TWO'));
      here.slides[0].annots.push({k:'cell',ref:'nb::b'});
      again.slides[0].annots.push({k:'cell',ref:'nb::b'});
      function same(x,older){return JSON.stringify(refsLike(deep(x),here,older)
        .slides)===JSON.stringify(here.slides);}
      delete moved.slides[0].annots[1];
      moved.slides[0].annots.push({k:'cell',ref:'nb::b'});
      var r=[ref(here)!=='nb::a',same(again),same(moved)];
      /* one whose figure was updated here is the same presentation as the
         file from before, where that is asked */
      var old=deep(again);old.slides[0].annots[0].ref='nb::a';
      embStore(ref(here),pic('FIVE'));
      var was=normPres(file('Talk','nb::a','ONE'));
      was.slides[0].annots.push({k:'cell',ref:'nb::b'});
      r.push(same(was),same(was,true));
      console.log(JSON.stringify(r));""")
    assert got == [True, True, False, False, True]


@js_only
def test_a_version_in_history_goes_by_the_names_of_now():
    got = run_json(FILE + """
      var now={slides:[{annots:[{k:'cell',ref:'nb::a~v0000001'},
        {k:'cell',ref:'nb::b'},{k:'cell',ref:'nb::c~v0000001'},
        {k:'cell',ref:'nb::c~v0000002'}]}]};
      function v(r){return {slides:[{annots:[{k:'cell',ref:r}]}]};}
      console.log(JSON.stringify(['nb::a','nb::b','nb::c','nb::d',
        'nb::a~v0000009'].map(function(r){return ref(refsNow(v(r),now));})));
    """)
    # which of two is meant is not guessed, and a version is what it says
    assert got == ["nb::a~v0000001", "nb::b", "nb::c", "nb::d",
                   "nb::a~v0000009"]


PLACED = FILE + r"""
/* the notebook's own card, read for a copy */
function provOf(a){return {ref:a.ref,live:nbItem(a.ref)};}
function liveCardHtml(r){var c=CARDS[refCell(normRef(r)||r)];
  return c?c.html:'';}
function cloneCode(r){var c=CARDS[refCell(normRef(r)||r)];
  return c&&c.code?{outerHTML:c.code}:null;}
function word(r){return /base64,(\w*)/.exec(EMBED[r].html)[1];}
"""


def _placed(*more: str) -> str:
    js = assets.deck_js()
    return PLACED + "\n".join(lift_fn(js, f) for f in (
        "embedRecord", "refHere", "refNew", *more))


@js_only
def test_a_cell_placed_again_is_the_one_the_file_shows():
    got = run_json(_placed() + """
      embPut('nb::a~v0000001',pic('ONE'));embPut('nb::b',pic('ONE'));
      embPut('nb::d',pic('ONE'));
      notebook('nb',{a:pic('TWO'),b:pic('TWO'),d:pic('TWO')});
      pres={live:{'nb::d':1},slides:[{annots:[
        {k:'cell',ref:'nb::a~v0000001'},{k:'cell',ref:'nb::d'},
        {k:'cell',ref:'nb::b'},{k:'cell',ref:'nb::b~v0000001'}]}]};
      console.log(JSON.stringify([
        ['nb::a','nb::b','nb::d','nb::a~v0000002',''].map(refHere),
        Object.keys(EMBED).length]));""")
    # (a version is what it says, and a live link's cell is the live link)
    assert got == [["nb::a~v0000001", "nb::b", "nb::d", "nb::a~v0000002", ""],
                   3]


@js_only
def test_a_cell_that_is_new_to_a_file_is_the_notebooks_as_it_is_now():
    """Not the copy that another file keeps from before the notebook was run
    again, which stays that file's."""
    got = run_json(_placed() + """
      var talk=normPres(file('Talk','nb::a','ONE'));
      notebook('nb',{a:pic('TWO'),b:pic('B')});
      pres={slides:[]};
      var n=refHere('nb::a'),r=[n!=='nb::a',word(n),shows(talk)];
      /* the same again is the same name, and one nobody has is its own */
      r.push(refHere('nb::a')===n,refHere('nb::b'),word('nb::b'));
      /* a file read since that has the new figure shares it */
      r.push(ref(normPres(file('Other','nb::a','TWO')))===n);
      /* with the notebook shut there is only the kept one to place */
      ITEMS={};CARDS={};APP.order=[];
      r.push(refHere('nb::a'));
      console.log(JSON.stringify(r));""")
    assert got == [True, "TWO", "ONE", True, "nb::b", "B", True, "nb::a"]


@js_only
def test_slides_made_from_a_notebook_have_its_figures_as_they_are_now():
    got = run_json(_placed("figsNew", "figsKeep") + """
      var noted=0;function embedIfAbsent(a){noted++;}
      notebook('nb',{a:pic('TWO'),b:pic('B')});
      var talk=normPres(file('Talk','nb::a','ONE')),
        p={slides:[{annots:[{k:'cell',ref:'nb::a'},{k:'text'}]},
          {annots:[{k:'cell',ref:'nb::b'}]},{}]};
      figsNew(p);
      console.log(JSON.stringify([word(ref(p)),shows(talk),
        p.slides[1].annots[0].ref,noted]));""")
    assert got == ["TWO", "ONE", "nb::b", 3]
    js = assets.deck_js()
    assert "figsNew(pr);" in lift_fn(js, "autoDeckImport")
    # the ways a person puts a cell on a slide
    for fn, n in (("pickAdd", 1), ("endPick", 2), ("pasteCellClip", 1)):
        assert lift_fn(js, fn).count("refHere(ref)") == n, fn
    assert "target.ref=refHere(ref);" in js


AUTO = """
var source='auto',histSnap=null,drawn=0,DRAFTS={},embIdbDone=null,go=null;
var deckEl={hidden:false};
function refresh(){drawn++;}
function histState(){return 'now';}
function draftNames(){return Object.keys(DRAFTS);}
function draftGet(n){return DRAFTS[n];}
function autoSlides(){return APP.order.reduce(function(l,s){
  return l.concat(SHELLITEMS[s].map(function(r){
    return {annots:[{k:'cell',ref:r}]};}));},[]);}
function embedIfAbsent(a){var e=embedRecord(a.ref,nbItem(a.ref));
  if(a.ref&&!embFor(a.ref)&&e) embPut(a.ref,e);}
function kept(){return Object.keys(EMBED).sort().map(function(k){
  return [k.replace(/~v.*/,'~v'),word(k)];});}
/* the page starts, with `was` in this browser's store; `then` runs before
   that is read */
async function start(was,then){
  EMBED={};embItems={};embWeak={};embIdbIn=false;drawn=0;histSnap='was';
  embIdbDone=new Promise(function(y){go=y;});
  source='auto';pres=defaultPres();
  if(then) then();
  var early=Object.keys(EMBED).length;
  embReadBack(was);embIdbIn=true;go();
  for(var i=0;i<5;i++) await 0;
  return early;
}
"""


def _auto() -> str:
    return _placed("defaultPres", "figsKeep", "figsNew", "autoArriving",
                   "cellsShown") + AUTO + "var autoMade=null;"


@js_only
def test_a_page_that_starts_leaves_the_copies_kept_here_alone():
    """The presentation it makes of its notebook when it has none is made
    before those are read, and it is only then that its figures are kept."""
    got = run_json(_auto() + """
      notebook('nb',{a:pic('TWO'),b:pic('B')});
      (async function(){
        var r=[await start({'nb::a':pic('ONE')}),kept()];
        /* a stored one took the screen: it had no use for them */
        await start({'nb::a':pic('ONE')},function(){pres={slides:[]};});
        r.push(kept());
        /* later on they are kept as it is made */
        EMBED={};pres=defaultPres();r.push(kept());
        console.log(JSON.stringify(r));
      })();""")
    assert got == [0, [["nb::a", "ONE"], ["nb::b", "B"]],
                   [["nb::a", "ONE"]], [["nb::a", "TWO"], ["nb::b", "B"]]]


@js_only
def test_the_automatic_presentation_opens_on_the_notebook_as_it_is_now():
    """In a file's place its own version of a figure is kept beside it. One
    that no file shows is not: the page is made again, and opened, any
    number of times."""
    got = run_json(_auto() + """
      notebook('nb',{a:pic('TWO'),b:pic('B')});
      function say(){return [ref(pres).replace(/~v.*/,'~v'),word(ref(pres)),
        kept(),source];}
      (async function(){
        var one={'nb::a':pic('ONE')},r={};
        await start(one);autoArriving();r.none=say();
        /* the second opening of it is only that */
        notebook('nb',{a:pic('THREE'),b:pic('B')});
        autoArriving();r.again=word('nb::a');
        notebook('nb',{a:pic('TWO'),b:pic('B')});
        DRAFTS={Talk:JSON.stringify({slides:[{annots:[
          {k:'cell',ref:'nb::a'}]}]})};
        await start(one);autoArriving();r.draft=say();
        DRAFTS={};projectPres=[file('Talk','nb::a','ONE')];
        await start(one);autoArriving();r.project=say();
        /* opened before the store is read, it is drawn again then */
        projectPres=[];
        r.early=[await start(one,autoArriving),say(),drawn,histSnap];
        r.edited=[await start(one,function(){
          autoArriving();source='draft';}),say(),drawn,histSnap];
        /* another one on screen by then */
        await start(one);pres=file('Mine','nb::a','ONE');autoArriving();
        r.other=[ref(pres),word('nb::a')];
        DRAFTS={Q:JSON.stringify({ref:'nb::say "a\\\\b"',refs:'nb::no'})};
        nbPres=[file('Own','cell:c9')];
        r.shown=Object.keys(cellsShown()).sort();
        console.log(JSON.stringify(r));
      })();""")
    now = [["nb::a", "TWO"], ["nb::b", "B"]]
    assert got["none"] == ["nb::a", "TWO", now, "auto"]
    assert got["again"] == "TWO"
    both = [["nb::a", "ONE"], ["nb::a~v", "TWO"], ["nb::b", "B"]]
    assert got["draft"] == ["nb::a~v", "TWO", both, "auto"]
    assert got["project"] == ["nb::a~v", "TWO", both, "auto"]
    assert got["early"] == [0, ["nb::a", "TWO", now, "auto"], 1, "now"]
    assert got["edited"] == [0, ["nb::a", "ONE", [["nb::a", "ONE"],
                                                  ["nb::b", "B"]], "draft"],
                             0, "was"]
    assert got["other"] == ["nb::a", "ONE"]
    assert got["shown"] == ["cell:c9", 'say "a\\b"']
    assert "autoArriving();\n      histArrive();" in \
        lift_fn(assets.deck_js(), "openDeck")


@js_only
def test_a_cell_collected_twice_is_in_the_collection_as_it_was():
    """Collecting never updates: not the collection's own copy, nor what a
    presentation keeps of the cell. Update from notebooks does that."""
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in ("colAdd", "colTaken"))
    got = run_json(FILE + """
      var model={items:[]},n=0;
      function colModel(){return model;}
      function colCommit(){}
      function cloneCode(){return null;}
      /* what colItemFromCard makes of the card, as far as copies go */
      function item(){return {id:'x'+(++n),k:'cell',ref:'nb::a',
        copy:colTaken('nb::a')};}
      function has(){return model.items.map(function(it){
        return [it.ref,/base64,(\\w*)/.exec(EMBED[it.ref].html)[1],
          'copy' in it];});}
    """ + fns + """
      var talk=normPres(file('Talk','nb::a','ONE'));
      notebook('nb',{a:pic('TWO')});
      var r=[colAdd('Col',[item()]),has(),shows(talk)];
      notebook('nb',{a:pic('THREE')});
      var kept=Object.keys(EMBED).length;
      r.push(colAdd('Col',[item()]),has(),shows(talk),
        Object.keys(EMBED).length-kept);
      /* beneath a box that has not got it, it is the new one */
      model.items.push({id:'under',k:'note'});
      r.push(colAdd('Col',[item()],'under'),
        model.items[1].under[0].ref!==model.items[0].ref);
      console.log(JSON.stringify(r));""")
    ref = got[1][0][0]
    assert got[0] == 1 and got[1] == [[ref, "TWO", False]]
    assert ref.startswith("nb::a~v") and got[2] == "ONE"
    # already in: nothing changes and nothing is kept for it
    assert got[3:7] == [0, [[ref, "TWO", False]], "ONE", 0]
    assert got[7:] == [1, True]


# --------------------------------------- the page that is closed too soon

@js_only
def test_a_figure_updated_just_before_the_window_closed_comes_back():
    """The project's file gets a new figure up to twenty seconds after it was
    taken. Until then the copy in this browser says what it took the place
    of, and the next visit keeps it rather than the file's."""
    got = run_json(FILE + """
      embPut('nb::a',pic('ONE'));embStore('nb::a',pic('TWO'));
      embStore('nb::a',pic('THREE'));
      var kept={'nb::a':embPlain(EMBED['nb::a']),'nb::b':pic('B'),
        'nb::c':pic('MINE C')};
      function visit(file){               /* the next one, over `file` */
        EMBED={};embItems={};embWeak={};embHeld={};
        Object.keys(file).forEach(function(k){embPut(k,file[k]);});
        var n=embReadBack(deep(kept));
        return [n.added,n.late,Object.keys(EMBED).sort().map(function(k){
          return /base64,([\\w ]*)/.exec(EMBED[k].html)[1];})];}
      var r={late:visit({'nb::a':pic('ONE'),'nb::c':pic('C')}),
        between:visit({'nb::a':pic('TWO')}),
        /* the file has it */
        done:visit({'nb::a':pic('THREE')}),
        /* changed there since, by something else */
        other:visit({'nb::a':pic('NINE')}),
        /* read back beside what is here, none is replaced */
        add:(visit({}),embPut('nb::a',pic('ONE')),
          embReadBack(deep(kept),true),shows(file('x','nb::a')))};
      console.log(JSON.stringify(r));""")
    assert got["late"] == [2, 1, ["THREE", "B", "C"]]
    assert got["between"] == [3, 1, ["THREE", "B", "MINE C"]]
    assert got["done"] == [2, 0, ["THREE", "B", "MINE C"]]
    assert got["other"] == [2, 0, ["NINE", "B", "MINE C"]]
    assert got["add"] == "ONE"


@js_only
def test_what_a_copy_took_the_place_of_is_forgotten_once_it_is_saved():
    got = run_json(FILE + """
      var r=[];
      function was(){return (EMBED['nb::a'].was||[]).length;}
      embStore('nb::a',pic('ONE'));r.push(was());
      embStore('nb::a',pic('TWO'));r.push(was());
      /* the same again, and back to the first */
      embStore('nb::a',pic('TWO'));embStore('nb::a',pic('ONE'));r.push(was());
      /* two presentations show it: the file must have it in both */
      function saved(n,w){embNoteHeld({name:n,emb:{'nb::a':pic(w)}});}
      saved('A','TWO');saved('B','TWO');r.push(was());
      saved('A','ONE');r.push(was());saved('B','ONE');r.push(was());
      for(var i=0;i<20;i++) embStore('nb::a',pic('N'+i));
      r.push(was());
      console.log(JSON.stringify(r));""")
    assert got == [0, 1, 1, 1, 1, 0, 8]


# --------------------------------------------------------- two windows

WINDOWS = FILE + r"""
var winCh={},winOthers={},posted=[],winCopyT=null,WIN_LATE_MS=20000,drawn=0;
var winCopied={},winMet=false,deckEl={hidden:false},winClock=1000;
Date.now=function(){return winClock;};
function winPost(m){posted.push(deep(m));}
function embRedraw(){drawn++;}
function setTimeout(f){f();return 1;}
function clearTimeout(){}
"""


@js_only
def test_a_figure_kept_in_one_window_is_in_the_others():
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in
                    ("winCopyOut", "winCopiesAgain", "winCopyIn"))
    got = run_json(WINDOWS + fns + """
      /* alone, nothing is said; a window opened a moment later is told */
      embPut('nb::a',pic('ONE'));var alone=posted.length;
      winClock=9000;embStore('nb::a',pic('TWO'));embPut('nb::b',pic('B'));
      winOthers={w2:1};winCopiesAgain();var told=posted.splice(0);
      /* and one that is there, as it happens */
      embStore('nb::b',pic('B2'));var said=posted.splice(0);
      winClock=60000;winCopiesAgain();var late=posted.splice(0);
      /* here it comes: into the store, not told again, and drawn when the
         slide on screen is of a file that shows it */
      pres=file('Here','nb::a');
      winCopyIn('nb::c',pic('C'));var no=drawn;
      winCopyIn('nb::a',Object.assign(pic('SIX'),{was:['x']}));
      winCopyIn('nb::a',{html:''});winCopyIn('',pic('Q'));
      console.log(JSON.stringify({alone:alone,
        told:told.map(function(m){return [m.t,m.key,(m.e.was||[]).length];}),
        said:said.map(function(m){return m.key;}),late:late.length,
        no:no,drawn:drawn,quiet:posted.length,shows:shows(pres),
        was:EMBED['nb::a'].was,prev:Object.keys(EMBPREV)}));""")
    assert got["alone"] == 0
    assert got["told"] == [["copy", "nb::a", 1], ["copy", "nb::b", 0]]
    assert got["said"] == ["nb::b"] and got["late"] == 0
    assert got["no"] == 0 and got["drawn"] == 1 and got["quiet"] == 0
    # (an update made there is no step to put back here)
    assert got["shows"] == "SIX" and got["was"] == ["x"]
    assert got["prev"] == ["nb::a", "nb::b"]


@js_only
def test_the_browsers_record_is_written_with_what_other_windows_put_in_it():
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in ("embSaveSoon", "embFlush"))
    got = run_json(FILE.replace("function embSaveSoon(){saves++;}", "") + """
      var SCOPE='x',embSaveT=null,embIdbDone=Promise.resolve(),winMet=false;
      var store={'emb:x':{'nb::a':pic('THEIRS A'),'nb::z':pic('Z')}},how=[];
      function setTimeout(f){f();return 0;}
      function idbPut(k,v){how.push('put');store[k]=deep(v);
        return Promise.resolve();}
      function idbEdit(k,fn){how.push('edit');store[k]=deep(fn(store[k]));
        return Promise.resolve();}
      function has(){return Object.keys(store['emb:x']).sort().map(function(k){
        return k+' '+/base64,([\\w ]*)/.exec(store['emb:x'][k].html)[1];});}
    """ + fns + """
      (async function(){
        embSet('nb::a',pic('MINE A'));winMet=true;
        embSaveSoon();await 0;await 0;
        var both=has(),here=Object.keys(EMBED).sort();
        /* a page that is going has no time to read it, and no other window
           is there to have put anything in it when none was ever met */
        embSaveSoon(true);await 0;await 0;
        winMet=false;embSaveSoon();await 0;await 0;
        console.log(JSON.stringify([both,here,how]));
      })();""")
    assert got == [["nb::a MINE A", "nb::z Z"], ["nb::a", "nb::z"],
                   ["edit", "put", "put"]]


@js_only
def test_a_file_that_is_read_in_waits_for_the_kept_copies():
    js = assets.deck_js()
    got = run_json("""
      var embBootDone=true,filesHere=false,filesWait=null,log=[];
      var drafts=null,copies=null;
      function draftsReady(){return new Promise(function(r){drafts=r;});}
      function embEnsure(){log.push('project');}
      var embIdbDone=new Promise(function(r){copies=r;});
    """ + lift_fn(js, "filesReady") + """
      (async function(){
        var a=filesReady(),b=filesReady();
        a.then(function(){log.push('read');});
        await 0;log.push(filesHere);
        drafts();await 0;await 0;await 0;log.push(filesHere);
        copies();await a;log.push(filesHere);
        console.log(JSON.stringify([a===b,log]));process.exit(0);
      })();""")
    assert got == [True, [False, "project", False, "read", True]]
    # every door a file comes in by asks it
    for fn in ("importDeckTextAsk", "fileDeckOf", "evrOpen", "wlTake",
               "learnOpen", "folderReadDir"):
        assert "filesReady()" in lift_fn(js, fn), fn


@js_only
def test_the_record_is_read_and_written_as_one():
    """Two windows that each read it and write it back would drop what the
    other had put in between, so idbEdit does both in one transaction."""
    js = assets.deck_js()
    got = run_json("""
      var rows={k:{a:1}},order=[];
      function idbDo(fn){return fn({transaction:function(s,m){
        var t={};order.push(s+' '+m);
        var os={get:function(k){order.push('get');var q={result:rows[k]};
            Promise.resolve().then(function(){q.onsuccess();
              Promise.resolve().then(function(){t.oncomplete();});});
            return q;},
          put:function(v,k){order.push('put');rows[k]=v;}};
        t.objectStore=function(){return os;};
        return t;}});}
    """ + lift_fn(js, "idbEdit") + """
      idbEdit('k',function(v){return {a:v.a,b:2};}).then(function(){
        console.log(JSON.stringify([rows.k,order]));});""")
    assert got == [{"a": 1, "b": 2}, ["handles readwrite", "get", "put"]]
