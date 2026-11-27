"""A rename reaches the text a note keeps, and text dropped on a note goes in
as the note's text.

A link's text in a note's `html` (an item's `h`) and the note's `text` (the
item's `t`) say the linked note's name as it is now. They are rewritten after
any change to the notes, by an op with no new Edited time, so search never
finds an old name. Rich text dragged into a checklist item must not keep its
formatting. The pure pieces run under the JS engine; the wiring is pinned as
text; tests/test_notes_follow_a_change_in_a_browser.py exercises it in a
browser.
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
    src = "\n".join(lift_fn(js, f) for f in ("jnLinkRe", "jnUnesc",
                                             "jnNamesIn"))
    return _node("function esc(t){return String(t).replace(/&/g,'&amp;')"
                 ".replace(/</g,'&lt;').replace(/>/g,'&gt;');}\n"
                 + src + "\n" + body)


NAMES = {"k9": "Argo float profiles", "k7": "Data & sources",
         "k1": "Same <name>"}
H = ['See <a data-jn="k9">Argo floats</a> for depth.',
     # already the name (its markup's words, escaped): unchanged
     'And <a data-jn="k1">Same &lt;name&gt;</a> here',
     # a note not found: left as it is
     'Gone <a data-jn="zz">Old</a>',
     # an embed's link too, its own attributes kept, and two links
     '<a data-jn="k9" data-em="1">Argo</a> and <a data-jn="k7">Data</a>',
     'No links at all',
     # the name in another case (a naming made a link): left as written
     'The methods use <a data-jn="k9">argo FLOAT profiles</a> here']


@needs_js
def test_links_say_the_names_now():
    out = _run("var N=" + json.dumps(NAMES) + ";console.log(JSON.stringify("
               + json.dumps(H) + ".map(function(h){return jnNamesIn(h,"
               "function(id){return id in N?N[id]:null;},esc);})));")
    assert out == [
        'See <a data-jn="k9">Argo float profiles</a> for depth.',
        H[1], H[2],
        '<a data-jn="k9" data-em="1">Argo float profiles</a> and '
        '<a data-jn="k7">Data &amp; sources</a>',
        H[4], H[5]]
    # said again, nothing changes: the follow ends
    again = _run("var N=" + json.dumps(NAMES) + ";console.log(JSON.stringify("
                 + json.dumps(out) + ".map(function(h){return jnNamesIn(h,"
                 "function(id){return id in N?N[id]:null;},esc);})));")
    assert again == out


@needs_js
def test_a_links_words_as_words():
    out = _run("console.log(JSON.stringify(['a &lt;b&gt; &amp; c',"
               "'<i>x</i>&nbsp;y','&quot;q&quot; &#39;s&#39;'].map(jnUnesc)));")
    assert out == ["a <b> & c", "x y", "\"q\" 's'"]


def test_the_wiring():
    deck = assets.deck_js()
    # after any change to the notes
    assert "if(typeof jnNamesSoon==='function') jnNamesSoon();" \
        in lift_fn(deck, "jnChanged")
    follow = lift_fn(deck, "jnNamesFollow")
    assert "$$('.jn-ed').forEach(function(r){if(r.__jnRelink) r.__jnRelink();});" \
        in follow
    assert "if(jnRo(p)) return;" in follow
    assert "if(f) ops.push({k:'set',ids:[n.id],f:f});" in follow
    assert "if(ops.length) jnDo(p,ops,true);" in follow
    fixed = lift_fn(deck, "jnNamesFixed")
    assert ("return {html:h2,text:parasText(parasFrom({k:'text'},n.text||'',"
            "h2))};") in fixed
    assert "var c=deep(i);c.h=h;c.t=jnUnesc(h).replace(/[\\r\\n]/g,' ');" in fixed
    # a note being written: its links say the new names, not an edit
    ed = lift_fn(deck, "jnEditor")
    assert "root.__jnRelink=function(){" in ed
    assert "var clean=!timer&&sigOf()===sig,any=false;" in ed
    assert "if(clean) sig=sigOf();" in ed
    # a step of Ctrl+Z kept before a rename reached the words
    assert "      if(typeof jnNamesSoon==='function') jnNamesSoon();" in deck
    # text dropped on a note's text uses the deck editor's own drop
    # (editableText's wordsDropWire), as a logbook does, and on an item
    assert "jnTxWire(bodyEl,{root:root," in ed
    assert "wordsDropWire(el,function(t,h,e){" in deck
    assert "jnDropWords(t,jnItemDrop);" in ed
    assert ("t.addEventListener('input',function(){\n"
            "        jnItemPlain(t);itemSet(it,jnItemFrom(t));soon();});") in ed
    # the wiring is every box's wordsDropWire, and a note's drop keeps out of
    # a link or an embed
    drop = lift_fn(deck, "jnDropWords")
    assert "wordsDropWire(el,put,{at:function(r){" in drop
    assert "in1.closest('a[data-jn],.jn-emb,.jn-math')" in drop
    wire = lift_fn(deck, "wordsDropWire")
    assert ("if(el.__wdDrag&&el.isContentEditable){\n"
            "        el.__wdDrag=0;e.stopPropagation();return;}") in wire
    assert "e.preventDefault();e.stopPropagation();" in wire
    # pasted or dropped text loses the page's colours, and the bold too; this
    # is the deck editor's paste, as in a logbook (pasteClean)
    assert "$$('[style],[color]',t.content).forEach(function(n){" in \
        lift_fn(deck, "pasteClean")
