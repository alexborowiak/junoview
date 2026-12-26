"""Tags in a note's text: as data, and their wiring.

#word in a note's text is a label of the note; a tag starts with a letter;
#project/alpha is a tag under #project; a tag taken out of the text takes its
label off, and one given with Labels stays.
tests/test_notes_tags_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in (
        "jnTagRe", "jnTagsOfText", "jnTagsIn", "jnTagsSync", "jnTagTyping",
        "jnTagsRename",
        "jnLabelTree",
        "jnWears", "jnPick", "jnMatch", "jnWords", "jnHasLink"))
    return _node("var jnLeaving=false;\n" + src + "\n" + body)


@needs_js
def test_the_tags_in_some_words():
    out = _run("console.log(JSON.stringify(jnTagsOfText(" + json.dumps(
        "Plan #fieldwork, then #Project/alpha and #project/alpha again. "
        "Not #2026, not page#anchor, not &#160; or a.com/#x, but #idées "
        "and #to-do and #end/") + ")));")
    # each once in any case, the first spelling; a number is not a tag, nor
    # a part of a word, an entity or an address; a trailing slash is not
    assert out == ["fieldwork", "Project/alpha", "idées", "to-do", "end"]


@needs_js
def test_a_notes_labels_follow_its_words():
    out = _run("""
var n={text:'Go #a and #b',labels:['Mine']};
var was=jnTagsSync(n,[]),one=n.labels.slice();
n.text='Go #b only';var was2=jnTagsSync(n,was),two=n.labels.slice();
n.labels.push('a');n.text='Go #b only, and #B';jnTagsSync(n,was2);
var list={items:[{t:'Buy #milk'},{t:'#Milk again'}]};
console.log(JSON.stringify({one:one,two:two,three:n.labels,
  list:jnTagsIn(list),none:jnTagsIn(null)}));""")
    # given with Labels: stays; in the words: on, and off with them
    assert out["one"] == ["Mine", "a", "b"]
    assert out["two"] == ["Mine", "b"]
    # a label the text no longer says when it was given stays too
    assert out["three"] == ["Mine", "b", "a"]
    assert out["list"] == ["milk"] and out["none"] == []


@needs_js
def test_a_label_taken_off_by_hand_stays_off():
    out = _run("""
var n={text:'Go #a and #b'},was=jnTagsSync(n,[]);
n.labels=['b'];n.text='Go #a and #b, more';was=jnTagsSync(n,was);
var kept=n.labels.slice();
n.text='Go #b';was=jnTagsSync(n,was);n.text='Go #b #a';jnTagsSync(n,was);
console.log(JSON.stringify([kept,n.labels]));""")
    # its tag is still in the words: only typing the tag anew puts it on
    assert out == [["b"], ["b", "a"]]


@needs_js
def test_a_label_renamed_renames_its_tags():
    out = _run("""
var n={text:'Go #Sea, #sea-ice and #sea.',html:'<p>Go <b>#Sea</b>, '
  +'<a href="x.html#sea">see #sea</a></p>'},
  l={items:[{t:'Buy #sea salt',h:'Buy <i>#sea</i> salt'},{t:'plain'}]},
  s={text:'at #sea'};
console.log(JSON.stringify([jnTagsRename(n,'sea','Ocean'),n.text,n.html,
  jnTagsRename(l,'sea','Ocean'),l.items,
  jnTagsRename(s,'sea','Deep sea'),s.text,jnTagsRename(s,'ice','Snow')]));""")
    assert out[0] is True and out[1] == "Go #Ocean, #sea-ice and #Ocean."
    # a link's words are its target's name, not a tag
    assert out[2] == ('<p>Go <b>#Ocean</b>, <a href="x.html#sea">see #sea</a>'
                      '</p>')
    assert out[3] is True and out[4] == [
        {"t": "Buy #Ocean salt", "h": "Buy <i>#Ocean</i> salt"}, {"t": "plain"}]
    # a name that cannot be a tag leaves the words alone
    assert out[5:] == [False, "at #sea", False]


@needs_js
def test_the_last_tag_is_a_label_once_the_note_is_closed():
    out = _run("""
var t={nodeType:3,nodeValue:'Go to #sea',parentNode:{closest:function(){
  return {};}}};
globalThis.getSelection=function(){return {rangeCount:1,isCollapsed:true,
  getRangeAt:function(){return {startContainer:t,startOffset:10};}};};
var n={text:'Go to #sea'},was=jnTagsSync(n,[]),typing=n.labels||[];
jnLeaving=true;jnTagsSync(n,was);
console.log(JSON.stringify({typing:typing,closed:n.labels}));""")
    # while the caret is at its end it may still grow; closed, it is whole
    assert out == {"typing": [], "closed": ["sea"]}


@needs_js
def test_a_tag_under_another_is_listed_under_it():
    out = _run("console.log(JSON.stringify({t:jnLabelTree(['Paper',"
               "'project/alpha/x','ideas','project','project/beta']).map("
               "r=>[r.l,r.name,r.d,r.real]),pick:jnPick(["
               "{id:'a',labels:['project/alpha']},{id:'b',labels:['project']},"
               "{id:'c',labels:['projects']}],{view:'label',label:'project'})"
               ".map(n=>n.id),tag:jnPick([{id:'a',labels:['project/alpha']},"
               "{id:'c',labels:['projects']}],{tag:'project'}).map(n=>n.id),"
               "wears:jnWears({labels:['a/b']},'a')}));")
    assert out["t"] == [
        ["Paper", "Paper", 0, True],
        ["project", "project", 0, True],
        ["project/alpha", "alpha", 1, False],
        ["project/alpha/x", "x", 2, True],
        ["project/beta", "beta", 1, True],
        ["ideas", "ideas", 0, True]]
    # a label's notes are its tags' too, and only its own: not "projects"
    assert out["pick"] == ["a", "b"] and out["tag"] == ["a"]
    assert out["wears"] is True


def test_the_doors():
    deck, html = assets.deck_js(), assets.deck_html()
    ed = lift_fn(deck, "jnEditor")
    assert "var tagsWas=typeof jnTagsIn==='function'?jnTagsIn(note):[];" in ed
    assert "tagsWas=jnTagsSync(note,tagsWas);" in lift_fn(ed, "commit")
    assert "if(typeof jnTagDress==='function') jnTagDress(el);" in lift_fn(
        deck, "jnLinkify")
    assert "jnLabelTree(jnPageB.labels())" in deck
    at = html.index('class="rbn-grp rbn-jnlinks"')
    grp = html[at:html.index('<span class="rbn-lab">Links</span>', at)]
    assert 'id="jn-tag"' in grp and '<i data-ic="hash"></i> Tag</button>' in grp
    assert "['#jn-tag',jnRibbonTag]" in lift_fn(deck, "jnLinksBoot")
    links = assets.load("js/deck/59e-notes-links.js")
    # no Tag button on the note: Insert's Tag
    assert "jnBtn(bic('hash'),'Tag','Tag this note" not in links
    # coloured as typed by the page's own highlight: nothing in the words
    assert "CSS.highlights.set('jn-tag',jnTagHl);" in links
    assert "::highlight(jn-tag){" in assets.deck_css()
    from junoview import branding
    assert "hash" in branding._ICON_PATHS
    assert "'jn-tag':'tag hashtag" in deck
