"""Notes: what a tick, a Markdown file, a template and a slide make, as data.

A tick reaches the rows under a row and the row over it; a Markdown file's
code stays code and its pictures are found; a note moved to another page
takes its type, or its fields, with it; a long note is several slides; the
first line of a logbook's note is its heading.
tests/test_notes_dates_code_and_import_in_a_browser.py exercises most of it
in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_notes_templates import _run as _tpl

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

# what the functions call in the parts around them, plainly
STUBS = r"""
function deep(o){return JSON.parse(JSON.stringify(o));}
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
  .replace(/>/g,'&gt;');}
function cbLangId(v){return {python:'python',py:'python',r:'r'}[v]||'';}
function paraNew(at,h){var p={h:h||''};
  ['st','list','lvl','cb'].forEach(function(k){if(at[k]) p[k]=at[k];});
  return p;}
function paraPlain(h){return h.replace(/<[^>]*>/g,'');}
function parasText(ps){return ps.map(function(p){return paraPlain(p.h);})
  .join('\n');}
function parasFrom(a,t,h){return h.split('</p>').slice(0,-1).map(function(p){
  return {st:(/data-st="(\w+)"/.exec(p)||[])[1]||'',
    h:p.replace(/^<p[^>]*>/,'')};});}
function parasHtml(ps){return ps.map(function(p){return '<p'
  +(p.st?' data-st="'+p.st+'"':'')+'>'+p.h+'</p>';}).join('');}
"""


def _run(fns: str, body: str):
    from test_collections import _node
    js = assets.deck_js()
    return _node(STUBS + "\n".join(lift_fn(js, f) for f in fns.split())
                 + "\n" + body)


def test_a_tick_and_the_rows_around_it():
    out = _run("jnTickAt", """
function list(s){return s.split(' ').map(function(x){var o={t:x};
  if(/>/.test(x)) o.l=1;if(/x/.test(x)) o.c=1;return o;});}
function said(l){return l.map(function(i){return (i.l?'>':'')+(i.c?'x':'o');})
  .join(' ');}
function go(s,i,on){var l=list(s);jnTickAt(l,i,on);return said(l);}
console.log(JSON.stringify([go('o >o >o o',0,true),go('x >x >x x',0,false),
  go('x >x >x x',2,false),go('o >o >x o',1,true),go('>x >x',1,false)]));""")
    # the rows under it are done with it, and not done with it
    assert out[0] == "x >x >x o" and out[1] == "o >o >o x"
    # one of them not done: the row over them is not done either
    assert out[2] == "o >x >o x"
    # the last of them done leaves the row over them as it is
    assert out[3] == "o >x >x o"
    # with no row over them, the others are left
    assert out[4] == ">x >o"


def test_fenced_code_in_markdown():
    lines = ["Say **so**", "```python", "# not a heading", "- **a**", "~~~",
             "```", "# A heading", "~~~~", "x", "~~~", "~~~~", "- b"]
    out = _run("jnMdFence jnMdParas", "var L=" + json.dumps(lines) + """;
console.log(JSON.stringify({p:jnMdParas(L),
  open:jnMdFence('``` py'),not:jnMdFence('a ```'),
  one:jnMdFence('`code` here')}));""")
    assert out["p"] == [
        {"h": "Say <b>so</b>"},
        {"h": "# not a heading", "st": "pre", "cb": "python,,"},
        {"h": "- **a**", "st": "pre", "cb": "python,,"},
        {"h": "~~~", "st": "pre", "cb": "python,,"},
        {"h": "A heading", "st": "h1"},
        # as many marks as began it, or more, end it; no language said, none
        {"h": "x", "st": "pre"}, {"h": "~~~", "st": "pre"},
        {"h": "b", "list": "bullet"}]
    assert out["open"] == {"mk": "```", "lang": "py"}
    assert out["not"] is None and out["one"] is None


def test_the_pictures_of_a_markdown_file():
    txt = ("# One\n![a dot](data:image/png;base64,AAAA)\n"
           "See ![](img/map.png \"Map\") here\n![[plan.jpg|300]]\n"
           "![web](https://a.org/b.png) and ![lost](gone.png)\n"
           "```\n![code](img/map.png)\n```\n![[A note]]")
    out = _run("jnMdFence jnMdPics", "var T=" + json.dumps(txt) + """;
console.log(JSON.stringify(jnMdPics(T,function(p){
  return {'img/map.png':'v/img/map.png','plan.jpg':'v/plan.jpg'}[p]||'';})));
""")
    assert out["src"] == [
        {"u": "data:image/png;base64,AAAA", "alt": "a dot"},
        {"nm": "v/img/map.png", "alt": ""}, {"nm": "v/plan.jpg", "alt": ""}]
    # a line that was a picture alone is gone; code, a picture on the web,
    # one that is not among the files and a note shown there stay
    assert out["text"].split("\n") == [
        "# One", "See  here",
        "![web](https://a.org/b.png) and ![lost](gone.png)", "```",
        "![code](img/map.png)", "```", "![[A note]]"]


def test_a_note_takes_its_type_to_another_page():
    out = _run("jnTypesTo", """
var P={a:[{id:'smp',name:'Sample',props:[{id:'site',name:'Site',k:'text'},
    {id:'depth',name:'Depth',k:'number'}]},{id:'task',name:'Task',props:[]}],
  b:[{id:'task',name:'Task',props:[]}],
  c:[{id:'smp',name:'Sample',props:[{id:'site',name:'Site',k:'text'}]},
    {id:'task',name:'Task',props:[]}]};
function jnTypesOf(p){return P[p];}
function jnTypeOf(p,id){return P[p].filter(function(t){return t.id===id;})[0]
  ||null;}
function ops(){return [{k:'put',note:{id:'n',type:'smp',
    props:{site:'Tasman',depth:3}}},{k:'put',note:{id:'t',type:'task'}},
  {k:'put',note:{id:'p'}}];}
console.log(JSON.stringify([jnTypesTo(ops(),'a','b'),jnTypesTo(ops(),'a','c'),
  P.c]));""")
    made, field, there = out
    # a type the page has not: made there first, once, beside its own
    assert [t["id"] for t in made[0]["list"]] == ["task", "smp"]
    assert made[0]["k"] == "types" and len(made) == 4
    assert "fields" not in made[1]["note"]
    # one it has, without a field that says something: the note's own field
    assert [o["k"] for o in field] == ["put"] * 3
    assert [f["id"] for f in field[0]["note"]["fields"]] == ["depth"]
    assert len(there[0]["props"]) == 1


def test_a_copy_is_not_the_daily_template_again():
    out = _run("jnCopyOf", """
var N=[{id:'t',title:'Day',tpl:'Day',tday:1,pin:1,day:'2026-12-26'}],put=[];
function jnFind(id){return {page:'p',note:N[0]};}
function jnNotesOf(){return N;}
function jnId(){return 'new';}
jnCopyOf('p','t',put);
console.log(JSON.stringify(put[0].op));""")
    n = out["note"]
    assert out["at"] == 1 and n["id"] == "new" and n["tpl"] == "Day"
    assert not {"tday", "day", "pin"} & set(n)


def test_a_template_brings_its_own_fields_and_links():
    out = _tpl("""
var t={tpl:'Trip',title:'Trip to X',th:'Trip to <i>X</i>',
  items:[{id:'i',t:'Read Plan',h:'Read <a data-jn="p1">Plan</a>',l:1}],
  fields:[{id:'boat',name:'Boat',k:'text'}],props:{boat:'Investigator'}};
var n=jnTplApply(t,{id:'n',title:'',text:'',made:1,at:1},'2026-12-26',1);
n.fields[0].name='Ship';
var m=jnTplApply({tpl:'Plain',title:'Plain',text:'x'},{id:'m',title:'Old',
  th:'<b>Old</b>',text:'',made:1,at:1},'2026-12-26',1);
console.log(JSON.stringify([n,m,t.fields[0].name]));""")
    n, m, kept = out
    assert n["th"] == "Trip to <i>X</i>"
    assert n["items"][0]["h"] == 'Read <a data-jn="p1">Plan</a>'
    assert n["items"][0]["l"] == 1
    assert n["props"] == {"boat": "Investigator"}
    # the field is the note's, not the template's own
    assert [f["id"] for f in n["fields"]] == ["boat"] and kept == "Boat"
    # the look of a title that is no longer there goes with it
    assert m["title"] == "Plain" and "th" not in m


def test_a_name_is_a_note_and_not_a_template():
    out = _run("jnLinkByName", """
var L=[{note:{id:'t',title:'Meeting',tpl:'Meeting',aliases:['Talk']}},
  {note:{id:'n',title:'meeting',aliases:['Chat']}},
  {note:{id:'o',title:'Other'}}];
function jnLinkable(){return L;}
function jnName(n){return n.title;}
function id(w,self){var g=jnLinkByName(w,'p',self);return g?g.note.id:null;}
console.log(JSON.stringify([id('Meeting'),id(' MEETING ','n'),id('talk'),
  id('chat'),id('')]));""")
    assert out == ["n", None, None, "n", None]


def test_a_comment_in_code_is_no_label():
    out = _run("jnTagRe jnTagsOfText jnTagsIn jnTagsRename", r"""
function jnBodyParas(n){return parasFrom(0,n.text,n.html);}
function jnRefPlain(h){return h.replace(/<[^>]*>/g,'');}
var n={text:'At #sea\nx = 1 #sea #todo\n#ice',html:'<p>At #sea</p>'
  +'<p data-st="pre">x = 1 #sea #todo</p><p>#ice</p>'};
console.log(JSON.stringify([jnTagsIn(n),jnTagsRename(n,'sea','Ocean'),
  n.html]));""")
    assert out[0] == ["sea", "ice"] and out[1] is True
    assert out[2] == ('<p>At #Ocean</p><p data-st="pre">x = 1 #sea #todo</p>'
                      '<p>#ice</p>')


def test_a_title_in_a_logbook_is_a_heading():
    out = _run("jnLbHead", """
function go(ps,n,lbl){jnLbHead(ps,n,'h1',lbl);return ps;}
console.log(JSON.stringify([
  go([{obj:{}},{h:'<b>Methods</b>'},{h:'<b>x</b>'}],{title:'Methods'}),
  go([{h:'<b>Methods</b>'}],{title:'Methods'},'sec-m'),
  go([{h:'<b>Bold words</b>'}],{title:''}),
  go([{h:'words'}],{title:'words'})]));""")
    assert out[0] == [{"obj": {}}, {"h": "Methods", "st": "h1"},
                      {"h": "<b>x</b>"}]
    # what a reference to the heading goes by is kept
    assert out[1] == [{"h": "Methods", "st": "h1", "lbl": "sec-m"}]
    # words that are bold in a note with no title are only bold
    assert out[2] == [{"h": "<b>Bold words</b>"}]
    assert out[3] == [{"h": "words"}]


def test_a_long_note_is_several_slides():
    out = _run("jnSlideRows jnSlideParts", r"""
function jnParas(n){return String(n.text||'').split('\n').map(function(l){
  return {h:l};});}
function lines(k){var o=[];while(k--) o.push('line '+k);return o.join('\n');}
function pics(k){var o=[];while(k--) o.push({id:'p'+k});return o;}
function go(n,linked){n.id='n';n.title='T';
  return jnSlideParts({page:'p',note:n},linked).map(function(g){
    return {id:g.note.id,t:g.note.title,l:g.note.text.split('\n').length,
      p:(g.note.pics||[]).length,props:!!g.note.props};});}
var long=lines(40),all=jnSlideParts({page:'p',note:{id:'n',title:'T',
  text:long}}).map(function(g){return g.note.text;}).join('\n');
console.log(JSON.stringify([go({text:lines(5),pics:pics(2)}),
  go({text:long,props:{a:1}}),go({text:'One line',pics:pics(6)}),
  go({text:long,pics:pics(6)},true),all===long]));""")
    short, long, pictures, linked, same = out
    assert short == [{"id": "n", "t": "T", "l": 5, "p": 2, "props": False}]
    # no slide holds more than twelve lines, each has the title, and the
    # fields are on the first
    assert [s["l"] for s in long] == [12, 12, 12, 4] and same is True
    assert {s["t"] for s in long} == {"T"}
    assert [s["props"] for s in long] == [True, False, False, False]
    assert [s["p"] for s in pictures] == [4, 2]
    # a linked slide follows its whole note
    assert len(linked) == 1
