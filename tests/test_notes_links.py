"""Notes linked to notes, and what links to a note: the links, as data, and
their wiring.

A link is <a data-jn="ID">: a note's id and nothing more, so a renamed or
moved note is still the one linked, and what a link says is the note's name
as it is now. An open note shows the notes that link to it, those that name
it without a link, and where it is linked in. The pure pieces run under the
JS engine; the buttons are pinned as text;
tests/test_notes_links_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

LIFT = ("jnLinkRe", "jnLinkHtmlOf", "jnLinkNames", "jnLinkSay", "jnLinksOf",
        "jnLinkHtml", "jnName", "jnSig",
        # what a link says (a heading, another name)
        "jnLinkWords", "jnHeads", "jnUnesc", "jnAttrEsc")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in LIFT)
    stub = ("function esc(s){return String(s).replace(/&/g,'&amp;')"
            ".replace(/</g,'&lt;').replace(/>/g,'&gt;');}\n"
            "var NOTES={a:{id:'a',title:'Argo floats'},b:{id:'b',title:'',"
            "text:'Data sources\\nmore'},c:{id:'c',title:'Gone',bin:1}};\n"
            "function jnById(id){return NOTES[id]?{page:'P',note:NOTES[id]}"
            ":null;}\n")
    return _node(stub + src + "\n" + body)


HTML = ('<p>See <a data-jn="a">old name</a> and '
        '<a style="color: red;" data-jn="b"><b>x</b></a>, '
        '<a data-jn="zz">a note deleted</a>, <a data-jn="a">again</a>.</p>')


@needs_js
def test_a_link_says_its_notes_name_as_it_is_now():
    out = _run("var ps=[{h:" + json.dumps(HTML[3:-4]) + "},{h:'plain'}];"
               "jnLinkNames(ps);"
               "console.log(JSON.stringify({h:ps[0].h,plain:ps[1].h,"
               "ids:jnLinksOf({html:" + json.dumps(HTML) + "}),"
               "say:jnLinkSay({html:" + json.dumps(HTML) + "}),"
               "none:jnLinksOf({text:'x'}),html:jnLinkHtml('a','A & B')}));")
    # the name now, the link's own look kept; a note not found as it was
    assert out["h"] == (
        'See <a data-jn="a">Argo floats</a> and '
        '<a style="color: red;" data-jn="b">Data sources</a>, '
        '<a data-jn="zz">a note deleted</a>, <a data-jn="a">Argo floats</a>.')
    assert out["plain"] == "plain"
    assert out["ids"] == ["a", "b", "zz"]          # each once, in order
    assert out["say"] == "Argo floats|Data sources||Argo floats"
    assert out["none"] == []
    assert out["html"] == '<a data-jn="a">A &amp; B</a>'


@needs_js
def test_a_linked_box_follows_a_renamed_note_its_note_links_to():
    out = _run("var n={title:'T',text:'See x',html:'<p>See <a data-jn=\"a\">"
               "x</a></p>'},s=jnSig(n);NOTES.a.title='Argo float array';"
               "console.log(JSON.stringify({moved:jnSig(n)!==s,"
               "still:jnSig({title:'T',text:'y'})===jnSig({title:'T',"
               "text:'y'})}));")
    assert out["moved"] and out["still"]


def test_a_link_is_kept_and_followed():
    deck = assets.deck_js()
    san = deck.split("  function sanitizeRich(html){")[1].split("\n  }\n")[0]
    # the id and nothing more, as a slide's sid is
    assert "aJn=String(n.getAttribute('data-jn')||'');" in san
    assert "if(!/^[A-Za-z0-9_-]{1,40}$/.test(aJn)) aJn='';" in san
    assert "else if(aJn){n.setAttribute('data-jn',aJn);" in san
    # a press while presenting, Ctrl and a press in a logbook (lbFollow)
    follow = lift_fn(deck, "followLink")
    # at the heading it goes to
    assert ("      if(wjn&&typeof jnFollowNote==='function')\n"
            "        return jnFollowNote(wjn,null,el.getAttribute('data-hd')||'');"
            in follow)
    assert follow.index("wjn") < follow.index("wsid")
    # a link says the name its note has now, wherever the words are drawn
    assert "jnLinkNames(ps):ps;" in lift_fn(deck, "jnBodyParas")
    assert "jnLinkSay(n)" in lift_fn(deck, "jnSig")


def test_the_doors():
    deck, html = assets.deck_js(), assets.deck_html()
    assert "59e-notes-links" in assets.DECK_PARTS
    assert (assets.DECK_PARTS.index("59e-notes-links")
            == assets.DECK_PARTS.index("59d-notes-in") + 1)
    assert "jnLinksBoot();" in assets.load("js/deck/99-boot.js")
    # the ribbon's: a notes page's, words and an icon, and a press on it
    # leaves the note being written open
    at = html.index('class="rbn-grp rbn-jnlinks"')
    grp = html[at:html.index('<span class="rbn-lab">Links</span>', at)]
    assert 'data-kinds="notes"' in grp
    assert '<i data-ic="link"></i> Link to note</button>' in grp
    # Copy link is in a note's More, so the group stays on the row
    assert 'id="jn-copylink"' not in grp
    assert 'class="dbtn rbn-sm jn-keep" id="jn-link"' in grp
    # nor does a press on the ribbon, whose Font is the note's text's
    board = lift_fn(deck, "jnBoard")
    assert ".jn-keep,'" in board
    assert "+'#edit-tools,#rbn-tabs,.dc-menu,#color-pop," in board
    # the note's own: [[ in its words, its Link button, Ctrl+K, More's
    # Copy link
    ed = lift_fn(deck, "jnEditor")
    assert "if(typeof jnEdLinks==='function') jnEdLinks(bodyEl,{root:root," in ed
    # no Link button on the note: the ribbon's Insert has it
    assert "jnFmtMore" not in deck
    links = assets.load("js/deck/59e-notes-links.js")
    assert "var m=/\\[\\[([^\\[\\]\\n]{0,120})$/.exec(t);" in links
    assert "(e.key==='k'||e.key==='K')" in links
    assert "if(typeof jnLinkRows==='function') jnLinkRows(m,g);" in lift_fn(
        deck, "jnNoteMenu")
    assert "'Copy link'" in links
    assert "'jn-link':'link to note" in deck


# ---- What links to a note ----

@needs_js
def test_a_note_is_named_as_words_in_any_case():
    from test_collections import _node
    src = lift_fn(assets.deck_js(), "jnNameRe")
    out = _node(src + """
var re=jnNameRe('Argo floats'),t=function(s){return re.test(s);};
console.log(JSON.stringify({
  plain:t('the argo floats are'),start:t('Argo floats.'),
  lines:t('ARGO\\n floats'),inside:t('Argo floatsam'),
  before:t('bargo floats'),under:t('argo floats_x'),
  dots:jnNameRe('a.b').test('axb'),short:jnNameRe(' x ')}));""")
    assert out == {"plain": True, "start": True, "lines": True,
                   "inside": False, "before": False, "under": False,
                   "dots": False, "short": None}


def test_what_links_to_a_note_is_under_it():
    deck, html = assets.deck_js(), assets.deck_html()
    ed = lift_fn(deck, "jnEditor")
    # under the words of a note opened (not one being begun), and drawn
    # again as any note changes
    assert ("var refs=!o.fresh&&typeof jnRefsMount==='function'"
            "?jnRefsMount(scroll,{") in ed
    assert "if(refs) refs.draw();" in lift_fn(ed, "drawAll")
    assert "jnRefsSoon();" in lift_fn(deck, "jnChanged")
    mount = lift_fn(deck, "jnRefsMount")
    for words in ("'Linked from'", "'Mentioned in'", "'Used in'",
                  "'No notes link to this note yet. Type [[ in another note"
                  " to link to '", "+'this note.'"):
        assert words in mount, words
    # Link makes the first naming a link; a place opens where the note is
    assert "jnMentionLink(b.page,b.note.id,n.id)" in mount
    assert "function(){jnUseGo(u,n.id);}" in mount
    # the ribbon's Backlinks, on View beside the Calendar, shows or hides it
    # and says which
    at = html.index('class="rbn-grp rbn-jnpanes"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'id="jn-backlinks"' in grp and 'aria-pressed="true"' in grp
    assert '<i data-ic="backlink"></i> Backlinks</button>' in grp
    assert "['#jn-backlinks',jnRefsToggle]" in lift_fn(deck, "jnLinksBoot")
    from junoview import branding
    assert "backlink" in branding._ICON_PATHS
    assert "'jn-backlinks':'backlinks" in deck
