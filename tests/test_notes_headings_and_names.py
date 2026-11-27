"""Links to a heading, and other names for a note.

[[Note#Heading]] links to a heading inside a note and keeps working when the
heading is renamed (by an id on the heading). A note can have other names
(an Aliases line under its title): [[ and Go to note find a note by any of
them, Mentioned in looks for them too, and a link may show the alias it was
made with.

A note's other names are `aliases`, checked the same way here and in Python.
A link to a note may say `data-hd` (the `data-lbl` of the heading it goes to,
the label a logbook's heading keeps for a reference) and `data-as` (the other
name it was made with), kept by sanitizeRich, by a checklist item's `h` (here
and in Python) and by the text a note keeps. The pure pieces run under the JS
engine; the wiring is pinned as text;
tests/test_notes_headings_and_names_in_a_browser.py exercises it in a
browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import _aliases, _item_h, note_cards

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(fns, body: str, stub: str = ""):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in fns)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 "function esc(s){return String(s).replace(/&/g,'&amp;')"
                 ".replace(/</g,'&lt;').replace(/>/g,'&gt;');}\n"
                 + stub + src + "\n" + body)


ALIASES = [["Profiling floats", "  floats ", "PROFILING FLOATS", "", 12,
            None, "Argo\n  floats", "x" * 300],
           "not a list", None, [f"name {i}" for i in range(30)]]


@needs_js
def test_other_names_are_checked_as_python_checks_them():
    out = _run(("jnAliasesOf",), "console.log(JSON.stringify("
               + json.dumps(ALIASES) + ".map(jnAliasesOf)));")
    assert out == [_aliases(a) for a in ALIASES]
    assert out[0] == ["Profiling floats", "floats", "Argo floats", "x" * 200]
    assert out[1] == [] and out[2] == []
    assert len(out[3]) == 20
    # and a note keeps them through the project file
    cards, _ = note_cards({"cards": [{"id": "a", "title": "Argo floats",
                                      "aliases": ALIASES[0]}]})
    assert cards[0]["aliases"] == out[0]


H = ['Read <a data-jn="k9" data-hd="jn-ab12cd">Argo floats › Drift</a> now',
     # the other name it was made with, its attribute's own escapes kept
     'See <a class="x" data-as="Floats &amp; gliders" data-jn="k9">F</a>',
     # both, in either order, and nothing else of the link's
     '<a data-as="Floats" title="t" data-hd="jn-x" data-jn="k9">F</a>',
     # a heading label that is not one, another name with < in it: dropped
     '<a data-jn="k9" data-hd="a b" data-as="x<y">Argo</a>']


@needs_js
def test_an_items_links_keep_their_heading_and_name_as_python_does():
    out = _run(("jnItemH", "jnLinkAttrs"), "console.log(JSON.stringify("
               + json.dumps(H) + ".map(jnItemH)));")
    assert out == [_item_h(h) for h in H]
    assert out[0] == ('Read <a data-jn="k9" data-hd="jn-ab12cd">Argo floats '
                      '› Drift</a> now')
    assert out[1] == ('See <a data-jn="k9" data-as="Floats &amp; gliders">F'
                      '</a>')
    assert out[2] == '<a data-jn="k9" data-hd="jn-x" data-as="Floats">F</a>'
    assert out[3] == '<a data-jn="k9">Argo</a>'


STUB = ("var NOTES={k9:{id:'k9',title:'Argo floats',aliases:['Profiling "
        "floats'],html:'H9'},k7:{id:'k7',title:'Data sources'}};\n"
        "var PS={H9:[{st:'h1',lbl:'jn-c',h:'Calibration'},{h:'Words'},"
        "{st:'h2',lbl:'jn-d',h:'Drift &amp; depth'},{st:'h3',h:'No label'}]};\n"
        "function jnById(id){return NOTES[id]?{page:'P',note:NOTES[id]}:null;}\n"
        "function parasFrom(a,t,h){return deep(PS[h]||[]);}\n"
        "function paraPlain(h){return jnUnesc(h);}\n")


@needs_js
def test_what_a_link_says():
    out = _run(("jnName", "jnUnesc", "jnHeads", "jnLinkWords"),
               "console.log(JSON.stringify(["
               "jnLinkWords('k9',''),"
               "jnLinkWords('k9','<a data-jn=\"k9\" data-hd=\"jn-d\">'),"
               "jnLinkWords('k9','<a data-jn=\"k9\" data-as=\"profiling floats\""
               " data-hd=\"jn-c\">'),"
               "jnLinkWords('k9','<a data-jn=\"k9\" data-as=\"Gone name\">'),"
               "jnLinkWords('k9','<a data-jn=\"k9\" data-hd=\"jn-gone\">'),"
               "jnLinkWords('zz',''),"
               "jnHeads(NOTES.k9)]));", STUB)
    assert out[0] == "Argo floats"
    # a heading: the note and the heading as they are now
    assert out[1] == "Argo floats › Drift & depth"
    # the other name it was made with, while the note has it
    assert out[2] == "profiling floats › Calibration"
    assert out[3] == "Argo floats"
    # a heading that is no longer there gives the note
    assert out[4] == "Argo floats"
    assert out[5] is None
    assert out[6] == [{"lbl": "jn-c", "t": "Calibration", "st": "h1"},
                      {"lbl": "jn-d", "t": "Drift & depth", "st": "h2"},
                      {"lbl": "", "t": "No label", "st": "h3"}]


@needs_js
def test_a_naming_by_another_name_is_a_mention():
    out = _run(("jnNameRe",), "var re=jnNameRe(['Argo floats','Profiling "
               "floats','x']);console.log(JSON.stringify(["
               "re.test('the profiling  floats were late'),"
               "re.test('Argo floats again'),re.test('profilingfloats'),"
               "re.test('argo'),jnNameRe(['','x'])]));")
    assert out == [True, True, False, False, None]


def test_the_wiring():
    deck = assets.deck_js()
    # kept by sanitizeRich on a note's link only
    san = deck.split("  function sanitizeRich(html){")[1].split("\n  }\n")[0]
    assert "aHd=aJn?String(n.getAttribute('data-hd')||''):'';" in san
    assert "aAs=aJn?String(n.getAttribute('data-as')||'').slice(0,200):'';" in san
    assert "if(aHd) n.setAttribute('data-hd',aHd);" in san
    # a heading keeps its label in the words being written, one heading's
    assert "&&/^[A-Za-z0-9:._\\/+-]{1,64}$/.test(p.lbl)?' data-lbl=\"'+p.lbl+'\"':'')" \
        in lift_fn(deck, "jnParasMarkup")
    rb = lift_fn(deck, "jnReadBody")
    assert "ps.forEach(function(p,i){if(p.lbl&&keep[p.lbl].i!==i) delete p.lbl;});" \
        in rb
    assert "n.removeAttribute('data-lbl');" in lift_fn(deck, "jnLineAfterHead")
    # a heading given its label as it is first linked to
    hl = lift_fn(deck, "jnHeadLabel")
    assert "do{lbl='jn-'+Math.random().toString(36).slice(2,8);}while(have[lbl]);" \
        in hl
    assert "jnDo(g.page,[{k:'set',ids:[id],f:{html:parasHtml(ps)}}],true);" in hl
    # followed: the note as a page at the heading, from a note, a slide, a
    # logbook
    fol = lift_fn(deck, "jnFollowNote")
    # the link carries the way back to the note it was in, as it was open; a
    # heading of the note it is in goes to where the note is
    assert "jnPageOpen(g.page,id,hd,trail);" in fol
    assert "concat([{page:from.page,id:from.id,pg:pv?1:0}]);" in fol
    assert ("if(from&&from.id===id&&(inOpen?jnHeadIn(jnOpenNow.el,hd)\n"
            "         :pv&&pv.goHead(hd))) return true;") in fol
    assert ("if(prev.pg) jnPageOpen(prev.page,prev.id,'',trail.slice(0,-1));"
            in lift_fn(deck, "jnBackTo"))
    assert "'Back to “'+jnName(pf.note)+'”'" in lift_fn(deck, "jnPageView")
    assert "jnFollowNote(wjn,null,el.getAttribute('data-hd')||'');" in lift_fn(
        deck, "followLink")
    assert "V.goHead=function(lbl){" in lift_fn(deck, "jnPageView")
    # the [[ list: headings after #, other names
    ed = lift_fn(deck, "jnEdLinks")
    assert "if(at.kind==='link'&&q.indexOf('#')>=0){" in ed
    assert "'Another name for “'+jnName(n)+'”'" in ed
    # a step of the text's own undo, jnEdStep
    assert "return jnLinkPut(body,c,id,name,from,lo);" in ed
    # found by their other names: the [[ list, Go to note, mentions, search
    assert "[jnName(g.note)].concat(g.note.aliases||[])" in lift_fn(
        deck, "jnLinkFind")
    assert "concat(Array.isArray(n.aliases)?n.aliases:[])" in lift_fn(
        deck, "jnGotoRank")
    assert ".concat(g0.note.aliases||[])" in lift_fn(deck, "jnMentions")
    assert "(n.aliases||[]).join(' ')" in lift_fn(deck, "jnMatch")
    # the line under the title
    board = lift_fn(deck, "jnEditor")
    assert "alias.placeholder='Other names, with commas between them';" in board
    assert "var al=jnAliasesOf(alias.value.split(','));" in board
    assert "var al=jnAliasesOf(n.aliases);" in lift_fn(deck, "jnNorm")
