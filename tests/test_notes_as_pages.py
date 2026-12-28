"""A note as a page, embeds and blocks: as data, and their wiring.

A long note opens as a page of its own; headings, quotes and code are the
paragraph styles the text already knows, kept as <p data-st>; a formula
keeps its dollars; an embed is a line holding <a data-jn data-em="1">.
tests/test_notes_as_pages_in_a_browser.py exercises it in a browser.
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
        "jnLong", "jnMathRe", "jnParasMarkup"))
    return _node("function listIsOrdered(k){return /num|alpha|roman/.test(k);}\n"
                 + src + "\n" + body)


@needs_js
def test_which_notes_read_better_as_a_page():
    out = _run("console.log(JSON.stringify([jnLong({text:'short'}),"
               "jnLong({text:'x'.repeat(1300)}),"
               "jnLong({text:'a\\n'.repeat(20)}),"
               "jnLong({text:'h',html:'<p data-st=\"h2\">h</p>'}),"
               "jnLong({text:'e',html:'<p><a data-jn=\"k\" data-em=\"1\">e</a></p>'}),"
               "jnLong({items:[{t:'x'.repeat(2000)}]}),jnLong(null)]));")
    assert out == [False, True, True, True, True, False, False]


@needs_js
def test_blocks_are_written_as_their_styles():
    ps = [{"h": "Plan", "st": "h1"}, {"h": "words"}, {"h": "x = 1", "st": "pre"},
          {"h": "said", "st": "quote"}, {"h": "toc", "st": "toc1"},
          {"h": "", "st": "h2"}]
    out = _run("console.log(JSON.stringify([jnParasMarkup(" + json.dumps(ps)
               + ")]));")[0]
    assert out == ('<p data-st="h1">Plan</p><div>words</div>'
                   '<p data-st="pre">x = 1</p><p data-st="quote">said</p>'
                   '<div>toc</div><p data-st="h2"><br></p>')


@needs_js
def test_which_dollars_are_a_formula():
    out = _run("var re=jnMathRe(),s='a $x^2$ b $$\\\\int f$$ c $5 and $10 "
               "$ y $',m,o=[];while((m=re.exec(s))) o.push(m[0]);"
               "console.log(JSON.stringify(o));")
    # a formula's dollars touch it; "$5 and $10" is money
    assert out == ["$x^2$", "$$\\int f$$"]


def test_the_doors():
    deck, html = assets.deck_js(), assets.deck_html()
    assert assets.DECK_PARTS.index("59f2-note-view") == \
        assets.DECK_PARTS.index("59f-notes-graph") + 1
    at = html.index('class="rbn-grp rbn-jnlinks"')
    grp = html[at:html.index('<span class="rbn-lab">Links</span>', at)]
    assert '<i data-ic="embed"></i> Embed</button>' in grp
    # on Insert, the four that put something into the note being written (Go
    # to note is Organise's, Backlinks is View's, Graph is beside Grid and
    # List over the notes)
    assert 'data-tab="images"' in grp
    assert grp.count("<button ") == 4
    assert grp.index('id="jn-embed"') < grp.index('id="jn-nq"')
    assert 'class="dbtn rbn-sm jn-keep" id="jn-nq"' in grp
    assert '<i data-ic="menu"></i> Live list</button>' in grp
    nq = lift_fn(deck, "jnRibbonNq")
    assert "jnNqPut(b,{page:pres.name,self:ed?ed.getAttribute('data-note')" \
        in nq
    assert "jnPageB.takeOpen('text');" in nq
    at = html.index('class="rbn-grp rbn-jnnew"')
    new = html[at:html.index('<span class="rbn-lab">New</span>', at)]
    assert "fx-tile" not in new and new.count('class="dbtn rbn-sm"') == 4
    # each is a + and its word, as every New is
    assert new.count('<i data-ic="plus"></i>') == 4
    boot = lift_fn(deck, "jnLinksBoot")
    assert "['#jn-embed',jnRibbonEmbed]" in boot
    assert "['#jn-nq',jnRibbonNq]" in boot
    # a card pressed: a long note as a page
    card = lift_fn(deck, "jnCard")
    assert ("if(typeof jnOpenBest==='function') jnOpenBest(page,n.id); else "
            "jnOpen(page,n.id);") in card
    # the page's own row, an open note's Open as page, More's
    links = assets.load("js/deck/59e-notes-links.js")
    # no row of buttons on the page: the ribbon's Styles
    assert "jnFmtPage" not in deck
    assert "'Open as page','Open this note on its own page'" in links
    assert "pjtMenuRow(m,bic('expand'),'Open as page'" in links
    # what is written keeps its embeds and dollars, and its styles
    ed = lift_fn(deck, "jnEditor")
    assert ("var src=typeof jnBodyOut==='function'?jnBodyOut(bodyEl):bodyEl;"
            in ed)
    assert "var r=jnReadBody(src);" in ed
    san = deck.split("  function sanitizeRich(html){")[1].split("\n  }\n")[0]
    assert "aEm=!!aJn&&n.getAttribute('data-em')==='1';" in san
    assert "if(typeof jnPgOwns==='function'&&jnPgOwns(e)) return;" in lift_fn(
        deck, "jnPageKey")
    from junoview import branding
    assert "embed" in branding._ICON_PATHS
    assert "'jn-embed':'embed note" in deck


def test_an_embed_is_drawn_again_in_place():
    # the box stays the node the browser's undo knows; only what is inside it
    # is new, and an embed Ctrl+Y brings back is drawn as its note is now
    deck = assets.deck_js()
    ref = lift_fn(deck, "jnEmbRefresh")
    assert "b.replaceChildren.apply(b,[].slice.call(fresh.childNodes));" in ref
    assert "b.__jnSig=fresh.__jnSig;" in ref
    assert "replaceChild(fresh,b)" not in ref
    links = assets.load("js/deck/59e-notes-links.js")
    assert ("if(hist&&!o.item&&typeof jnEmbRefresh==='function') "
            "jnEmbRefresh();") in links
