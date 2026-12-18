"""Ctrl+Z takes back an embed, and a checklist item holds a link to a note.

An item that holds a link keeps `h`, its text with each link as
<a data-jn="ID">, beside `t` (as a written note keeps `html` beside `text`):
checked the same way here and in Python, carried by the project file, and
read for backlinks, the graph and mentions. The pure pieces run under the JS
engine; the wiring is pinned as text;
tests/test_notes_checklist_links_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_cards

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnItemH",
        "jnAliasesOf", "jnLinkAttrs",
        "jnNorm", "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnPropsNorm",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnPropDefsNorm", "jnTypeNorm",
        "jnTypesNorm", "jnTypeIcons", "jnPropKinds", "jnLinkRe",
        "jnLinkHtmlOf", "jnLinksOf")

H = ['Read <a data-jn="k9">Argo floats</a> first',
     # other markup goes, its words stay; a link's own markup goes too
     '<b>Read</b> <a class="x" data-jn="k9" title="t"><i>Argo</i> floats</a>'
     '<br>then <span>go</span>',
     # words escaped as words; a stray < and & are words
     'a &lt; b &amp; c < d & e <a data-jn="k7">Data</a>',
     # no link: no h
     'Just <b>words</b>',
     # a link to no note id is not a link
     'Bad <a data-jn="x y">link</a>',
     None, 12]


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + src + "\n" + body)


@needs_js
def test_an_items_links_are_checked_as_python_checks_them():
    out = _run("console.log(JSON.stringify(" + json.dumps(H)
               + ".map(jnItemH)));")
    cards, _ = note_cards({"cards": [{"id": "a", "items": [
        {"id": f"i{k}", "t": "x", "h": h} for k, h in enumerate(H)]}]})
    assert out == [i.get("h", "") for i in cards[0]["items"]]
    assert out[0] == 'Read <a data-jn="k9">Argo floats</a> first'
    assert out[1] == 'Read <a data-jn="k9">Argo floats</a> then go'
    assert out[2] == ('a &lt; b &amp; c &lt; d &amp; e '
                      '<a data-jn="k7">Data</a>')
    assert out[3:] == ["", "", "", ""]


RAW = [{"id": "cl1", "title": "Field kit", "items": [
    {"id": "i1", "t": "Read Argo floats first",
     "h": '<b>Read</b> <a data-jn="k9">Argo floats</a> first'},
    {"id": "i2", "t": "Pack the CTD", "h": "no link here"},
    {"id": "i3", "t": "Check Data sources",
     "h": 'Check <a data-jn="k7">Data sources</a>'}],
    "made": 5, "at": 5}]


@needs_js
def test_a_checklist_keeps_its_items_links_and_lists_them():
    out = _run("var o={};jnNormCards({cards:" + json.dumps(RAW)
               + "},o);console.log(JSON.stringify({c:o.cards,"
               "links:jnLinksOf(o.cards[0])}));")
    items = out["c"][0]["items"]
    assert items[0]["h"] == 'Read <a data-jn="k9">Argo floats</a> first'
    assert "h" not in items[1]
    # the project file keeps the same
    cards, _ = note_cards({"cards": RAW})
    assert cards == out["c"]
    # a checklist's links are its items' (backlinks and the graph read these)
    assert out["links"] == ["k9", "k7"]


def test_the_wiring():
    deck = assets.deck_js()
    # an item is written in place, with the [[ list, links and no embeds
    board = lift_fn(deck, "jnEditor")
    assert "var t=jnEl('div','jn-it-t');" in board
    assert "if(!ro) jnEdLinks(t,{root:root,item:true," in board
    assert "if(e.defaultPrevented) return;        /* the [[ list's */" in board
    # what was put in with a look is made plain text first
    assert ("t.addEventListener('input',function(){\n"
            "        jnItemPlain(t);itemSet(it,jnItemFrom(t));soon();});") \
        in board
    ed = lift_fn(deck, "jnEdLinks")
    assert "if(!o.item) jnEmbDress(body,from,true);" in ed
    assert "kind:bang&&!o.item?'embed':'link'" in ed
    # Ctrl+Z that brings back [[Name]] leaves it as words
    assert "var hist=/^history/.test((e&&e.inputType)||'');" in ed
    assert "if(!hist&&closed()){shut();return;}" in ed
    # an embed is the browser's own insert, so Ctrl+Z takes it back
    put = lift_fn(deck, "jnEmbPut")
    assert ("try{document.execCommand('insertHTML',false,jnBoxHtml(body,"
            "made.outerHTML));}") in put
    # in a note's text, the deck's editor, a paragraph's own
    assert "?'<p><br></p>':'<div><br></div>');" in lift_fn(deck, "jnBoxHtml")
    # a card says an item's links and follows them
    card = lift_fn(deck, "jnCard")
    assert "if(i.h){sp.innerHTML=jnItemMarkup(i);jnNlDress(sp,false," in card
    # mentions and backlinks read a checklist's items
    assert "if(n.items) return n.items.map(function(i){return i.h||esc(i.t||'');});" \
        in lift_fn(deck, "jnRefLines")
    ment = lift_fn(deck, "jnMentions")
    assert "n.items||" not in ment and "jnRefLines(n).some(" in ment
    assert "if(c.items){                     /* in a checklist's item */" \
        in lift_fn(deck, "jnMentionLink")
    # a checklist made words, and words made a checklist, keep the links
    assert "if(linked) n.html=parasHtml(n.items.map(function(i){" in lift_fn(
        deck, "jnToText")
    assert "var h=m?'':jnItemH(x.h||'');" in lift_fn(deck, "jnToItems")
