"""What a file, a page and a project show is their own.

A control two kinds of file share says each one's words; a list offers what
is in use; a page of a project's own (File control, a picture) is not a file;
Home lists every file of the kind picked. The pure pieces run under the JS
engine, called with what they would be called with.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(names: tuple[str, ...], setup: str, say: str, src: str = ""):
    from test_collections import _node
    js = src or assets.deck_js()
    return _node(setup + "\n" + "\n".join(lift_fn(js, n) for n in names)
                 + f"\nconsole.log(JSON.stringify({say}));")


def test_a_shared_control_speaks_of_the_board_on_a_board():
    names = ("kindTip",)
    env = ("var on=true;function isStarboard(){return on;}\n"
           "function isLogbook(){return false;}\n"
           "function el(at){return {closest:function(q){"
           "return at.indexOf(q)>=0?{}:null;}};}\n")
    says = ["Pictures on this slide", "Show it on every slide",
            "The theme of all slides", "Set for the whole presentation",
            "Bold (Ctrl+B)"]
    out = _run(names, env,
               json.dumps(says) + ".map(function(t){"
               "return kindTip(t,el(['#deck']));})")
    assert out == ["Pictures on this board", "Show it on the board",
                   "The theme of the board", "Set for the whole starboard",
                   "Bold (Ctrl+B)"]
    # File's New and Open are the app's, Home is not the editor, and a
    # presentation's tips are as written
    out = _run(names, env, """[
      kindTip('A new slide show for this presentation',el(['#deck','#dc-menu'])),
      kindTip('Open this presentation',el([])),
      (on=false,kindTip('Pictures on this slide',el(['#deck'])))]""")
    assert out == ["A new slide show for this presentation",
                   "Open this presentation", "Pictures on this slide"]


def test_a_shared_control_speaks_of_the_page_in_a_logbook():
    env = ("function isStarboard(){return false;}\n"
           "function isLogbook(){return true;}\n"
           "var el={closest:function(q){return q==='#deck'?{}:null;}};\n")
    says = ["Star \u2014 drag on the slide to draw one",
            "Caption attached. Its figure number updates when slides move",
            "Colours every presentation has",
            "Accent \u2014 the presentation\u2019s, follows the theme",
            "Every slide with a clone of this object",
            "Bring in PDF pages as slides or a new presentation"]
    out = _run(("kindTip",), env,
               json.dumps(says) + ".map(function(t){return kindTip(t,el);})")
    assert out == ["Star \u2014 drag on the page to draw one",
                   "Caption attached. Its figure number updates when pages "
                   "move",
                   "Colours every file has",
                   "Accent \u2014 the logbook\u2019s, follows the theme",
                   "Every page with a clone of this object",
                   "Bring in PDF pages as slides or a new presentation"]


def test_find_and_replace_has_its_kinds_too():
    """It lies outside the editor's box, so it is told the kind itself."""
    html, css = assets.deck_html(), assets.deck_css()
    at = html.index('id="find-pop"')
    assert 'id="find-m-fmt" role="tab"\n      data-nokinds="logbook"' \
        in html[at:]
    assert 'id="find-m-go" role="tab"\n      data-kinds="logbook"' in html[at:]
    assert (':is(.deck,.find-pop)[data-kind="logbook"] '
            '[data-nokinds~="logbook"],') in css
    assert (':is(.deck,.find-pop):not([data-kind="logbook"]) '
            '[data-kinds="logbook"],') in css
    apply = lift_fn(assets.deck_js(), "kindApply")
    assert "fp.setAttribute('data-kind',k||'deck');" in apply


NOTES = """
var CARDS=[{type:'task',color:'red',items:[]},{type:'',link:1},
  {type:'book',bin:1,color:'teal',pics:['a']},{type:'idea',tpl:1}];
var TYPES=[{id:'person'},{id:'book'},{id:'idea'},{id:'task'}];
var pres={name:'N'},jnPageB={st:{view:'notes'}};
function jnNotesOf(){return CARDS;}
function jnTypesOf(){return TYPES;}
function jnHasLink(n){return !!n.link;}
"""


def test_a_filter_offers_what_the_notes_have():
    rows = ("[['note'],['person'],['book'],['idea'],['task']]")
    out = _run(("jnFiltUsed", "jnTypesUsed"), NOTES, f"""[
      {rows}.filter(jnFiltUsed('ntype','')).map(String),
      {rows}.filter(jnFiltUsed('ntype','person')).map(String),
      [['none'],['red'],['teal']].filter(jnFiltUsed('color','')).map(String),
      [['list'],['pic'],['link'],['due']].filter(jnFiltUsed('has',''))
        .map(String),
      (jnPageB.st.view='bin',
       {rows}.filter(jnFiltUsed('ntype','')).map(String)),
      jnTypesUsed('N','').map(function(t){{return t.id;}}),
      jnTypesUsed('N','person').map(function(t){{return t.id;}})]""")
    assert out == [
        ["note", "task"],
        # the one chosen stays, so it can be taken off
        ["note", "person", "task"],
        ["none", "red"], ["list", "link"],
        # in the Bin, what the deleted notes are
        ["book"],
        ["task"], ["person", "task"]]


def test_a_table_is_of_the_notes_there_are():
    js = assets.deck_js()
    at = js.index("var JN_PLAIN=")
    env = (NOTES + js[at:js.index(";", at) + 1] + """
function jnPick(l){return l.filter(function(n){return !n.bin&&!n.tpl;});}
var B={o:{kind:'page'},st:{ntype:''}};
function of(){var t=jnBoardType(B,'N');return t&&t.id;}
function kinds(){return jnTableKinds('N').map(function(t){return t.id;});}
""")
    out = _run(("jnBoardType", "jnTableKinds", "jnTypesUsed", "jnTypeOf",
                "jnNoNotes"), env, """[
      of(),kinds(),(B.ttype='note',of()),(B.ttype='person',of()),
      (B.ttype='',B.st.ntype='note',of()),
      (B.st.ntype='',CARDS=[{type:''}],of()),kinds(),jnNoNotes('N'),
      (CARDS=[{type:'',bin:1}],jnNoNotes('N'))]""")
    # the first type in use, or the one chosen; notes of no type have a
    # table of their own, and it is the one there is when no type is used
    assert out == ["task", ["task", "note"], "note", "person", "note",
                   "note", ["note"], False, True]


def test_a_day_is_marked_by_a_type_s_own_due_date():
    env = """
function jnDueOk(d){return /^\\d{4}-\\d\\d-\\d\\d/.test(d||'');}
function jnDueStr(t){return '2026-01-0'+t;}
function jnDayMs(v){return /^\\d{4}-/.test(v)?1:0;}
function jnTypeOf(p,t){return t==='task'?{props:[
  {id:'s',k:'date',name:'Start'},{id:'d',k:'date',name:'Due'}]}:null;}
"""
    out = _run(("jnCalFacts", "jnFieldDue"), env, """(function(){
      var f=jnCalFacts([
        {page:'N',note:{id:'a',type:'task',made:1,
          props:{s:'2026-01-02',d:'2026-01-09'}}},
        {page:'N',note:{id:'b',made:1,due:'2026-01-09T10:00'}},
        {page:'N',note:{id:'c',made:3,day:'2026-01-05'}},
        {page:'N',note:{id:'x',made:1,bin:1,due:'2026-01-09'}}],jnFieldDue);
      var o={};Object.keys(f).sort().forEach(function(d){
        o[d]=[f[d].note?f[d].note.note.id:'',
          f[d].due.map(function(x){return x.note.id;}).sort().join(''),
          f[d].made.length];});
      return o;})()""")
    assert out == {"2026-01-01": ["", "", 2], "2026-01-05": ["c", "", 0],
                   "2026-01-09": ["", "ab", 0]}


FILES = """
var F={'P - a':{kind:''},'P - b':{kind:'logbook'},'P - n':{kind:'notes'},
  'P - s':{kind:'starboard'},'P':{kind:'binder'}};
function presFacts(n){return F[n]||null;}
"""


def test_a_project_shows_and_joins_only_what_can_be():
    env = FILES + """
var list=['P - n'];
function folderFlat(){return list.map(function(d){return {deck:d};});}
function binderRec(){return {members:Object.keys(F).map(function(d){
  return {deck:d};})};}
var ticked=[],pane=null;
function $(q){return q==='#deck-folder'?pane:null;}
function fdpTicked(){return ticked;}
"""
    out = _run(("folderShows", "folderJoinable"), env, """[
      folderShows('P'),(list=['P - n','P - a'],folderShows('P')),
      folderJoinable('P').map(function(m){return m.deck;}),
      (pane={},ticked=['d:P - b','d:P - n'],
       folderJoinable('P').map(function(m){return m.deck;}))]""")
    # notes alone are no show, and notes and boards are not joined
    assert out == [False, True, ["P - a", "P - b"], ["P - b"]]


def test_a_page_of_the_project_s_own_is_not_a_file():
    env = """
var deckEl={hidden:false},fc=null,projPageKey='';
function $(q){return q==='#deck-folder'?fc:null;}
"""
    out = _run(("projUp",), env, """[projUp(),
      (projPageKey='empty',projUp()),(projPageKey='p:map.png',projUp()),
      (fc={},projUp()),(deckEl.hidden=true,projUp())]""")
    assert out == ["", "", "page", "files", ""]


def test_a_picture_goes_on_the_file_that_was_on_screen():
    env = """
var pres={name:'P - a',slides:[{},{}]},cur=1,deckEl={hidden:false},k='';
function presKind(){return k;}
function isLogbook(){return k==='logbook';}
function isStarboard(){return k==='starboard';}
function projTabs(){return ['d:P - a'];}
function binderShort(b,m){return m.deck.slice(4);}
"""
    out = _run(("projPutOn",), env, """[projPutOn('P'),
      (k='logbook',projPutOn('P')),(k='starboard',projPutOn('P')),
      (k='notes',projPutOn('P')),(k='',pres.name='Other',projPutOn('P'))]""")
    assert out == [
        {"word": "slide", "where": "slide 2 of “a”"},
        {"word": "page", "where": "page 2 of “a”"},
        {"word": "board", "where": "“a”"}, None, None]


def test_home_lists_every_file_less_those_taken_off():
    env = """
var kept=['Old','Back'];
function homeHidden(){return kept.slice();}
function homeHiddenSet(o){kept=o;}
var APP={deckProjectFiles:function(){return [{name:'P - a'},{name:'Old'},
  {name:'Back'},{name:'Talk'}];}};
"""
    out = _run(("homeProjectFiles", "homeOffLeft"), env, """[
      homeProjectFiles([{name:'Talk'},{name:'Back'}])
        .map(function(p){return p.name;}),
      homeProjectFiles([{name:'Talk'}],true).map(function(p){return p.name;}),
      kept]""", src=assets.app_js())
    # one opened again is back on the list for good
    assert out == [["P - a"], ["Old"], ["Old"]]
