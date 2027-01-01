"""Find in this notebook, with the matches highlighted.

The rail's box finds notebooks and decks by name and the variables box
filters names, so neither looks inside a notebook's content. The
browser's own Ctrl+F cannot see a folded cell or one a filter has hidden.
Ctrl+F opens and focuses the bar, with prev/next cycling through the
matches. With Code set to Off a match still opens the code around it, and
everything is restored on close. Filtering the variables marks the
matched letters.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_there_is_a_find_button_and_a_bar():
    page = assets.load("html/page.html")
    assert 'id="doc-find"' in page
    for cid in ("docfind", "docfind-in", "docfind-n", "docfind-prev",
                "docfind-next", "docfind-x"):
        assert f'id="{cid}"' in page, cid


def test_it_searches_the_documents_own_text():
    app = assets.app_js()
    assert "  function findMark(root,term){" in app
    # the term is looked for first; only a node holding it climbs its
    # ancestors, so there is no filter callback per text node
    assert "    var walk=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);" in app
    # never inside a script, a style, an input or a button of Junoview's own
    skip = app.split("  var FIND_SKIP={")[1].split("};")[0]
    for tag in ("SCRIPT", "STYLE", "svg", "CANVAS", "TEXTAREA", "INPUT",
                "BUTTON"):
        assert f"{tag}:1" in skip, tag
    # ...and never inside a mark it has already made
    assert ("        if(p2.classList&&p2.classList.contains('jv-hit'))"
            " return true;") in app
    assert "        if(FIND_SKIP[p2.nodeName]) return true;" in app


def test_a_hit_opens_what_the_filters_folded_around_it():
    """This is the thing the browser's own Ctrl+F cannot do."""
    app = assets.app_js()
    assert "      card.classList.add('jv-hitcard','expanded');" in app
    assert "      card.classList.remove('is-hidden');" in app
    assert "          n.classList.add('jv-hitopen');});" in app
    css = assets.load("css/app.css")
    assert ".jv-hitopen{display:revert!important;}" in css
    # closing puts every one of them back. findRestore does this sweep,
    # beside the card-level flags, so a new search puts them back too
    restore = app.split("  function findRestore(){")[1].split("\n  function ")[0]
    assert "findOpenedParts.forEach(function(n){" in restore
    # and a copy's, in the one sweep after it
    assert "'mark.jv-doc,.jv-hitcard,.jv-hitopen'" in app
    assert "  function findClear(){" in app
    assert "      p2.replaceChild(document.createTextNode(m.textContent),m);" in app


def test_the_current_match_is_the_one_you_can_see():
    app = assets.app_js()
    # in the middle of the page; what is taller than the page, from its top
    show = lift_fn(app, "findShow")
    assert ("m.scrollIntoView({block:atHead(m.getBoundingClientRect())\n"
            "        ?'start':'center',behavior:'smooth'});") in show
    # ...and the page stays where it is for one that is in view already
    assert "&&r0.bottom<=window.innerHeight-40) hold(r0.top);" in show
    assert "    if(nEl) nEl.textContent=(findAt+1)+' / '+findHits.length;" in app
    css = assets.load("css/app.css")
    assert "mark.jv-hit{background:color-mix(in srgb," in css
    # a highlighter is the same amber in every scheme (--amber is darkened
    # for ink in the light schemes; a fill is not ink)
    assert "mark.jv-hit.on{background:#cf9a4e;color:#16202b;" in css


def test_ctrl_f_opens_it_unless_no_notebook_is_on_screen():
    app = assets.app_js()
    assert "      if(!next&&!(c&&k==='f')) return;" in app
    # the editor has a Find of its own; Home and a tab group's page have no
    # notebook to look in, and the browser's find is left to them
    assert ("      if(cl.contains('deck-open')||cl.contains('welcoming')\n"
            "        ||cl.contains('group-viewing')) return;") in app
    assert ("        if(e.key==='Enter'){e.preventDefault();"
            "findGo(e.shiftKey?-1:1);}") in app


def test_the_variables_filter_says_which_part_matched():
    """A filtered list of names that all contain the same three letters
    is a list you still have to read one by one."""
    app = assets.app_js()
    assert "          var nm=r.querySelector('.var-name');" in app
    assert "            var raw=nm.dataset.raw||nm.textContent;" in app
    assert "              mk.className='jv-hit';" in app
    # ...and clearing the box puts the whole name back
    assert "            } else nm.textContent=raw;" in app
