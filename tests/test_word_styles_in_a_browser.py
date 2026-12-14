# ruff: noqa: F811
"""Word styles as live references, in a browser.

Highlighted words wear a word style's name (Emphasis, Term, Code) from the
ribbon's Word style group; the deck's pres.tstyles says what each looks
like, and changing it changes every word wearing it: drawn, kept, and
taken back by Ctrl+Z.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)
from test_typeface_for_some_words_in_a_browser import (
    ANNOTS,
    DECK,
    HIGHLIGHT,
    select_text,
)


def test_a_word_style_is_worn_by_name_and_changes_everywhere(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "beta")
    pg.wait_for_timeout(500)
    labels = pg.evaluate("[...document.querySelectorAll('#edit-tools "
                         ".rbn-wordstyle .rbn-cs')].map(b=>b.textContent.trim())")
    assert labels == ["Emphasis", "Term", "Code"]
    pg.evaluate("document.querySelector('#edit-tools .rbn-wordstyle .rbn-cs"
                "[data-cs=term]')"
                ".click()")
    pg.wait_for_timeout(400)
    run = pg.evaluate("document.querySelector('.annot-layer "
                      "[data-cs=\"term\"]').textContent")
    assert run == "beta"
    assert pg.evaluate("document.querySelector('#edit-tools .rbn-wordstyle "
                       ".rbn-cs[data-cs=term]').getAttribute('aria-pressed')"
                       ) == "true"
    # drawn bold by the deck's sheet
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.annot-layer [data-cs=\"term\"]')).fontWeight") == "700"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)[1]
    assert 'data-cs="term"' in a["html"]
    # Change styles opens the Style system at Term; a colour there
    # repaints the word without touching it
    pg.evaluate("window.SemDeckDesign()")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#dg-list .dg-row "
                       ".dg-name')].map(e=>e.textContent)")
    assert "Term" in rows
    pg.evaluate("[...document.querySelectorAll('#dg-list .dg-row')]"
                ".find(r=>/^Term/.test(r.textContent)).click()")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('#dg-body .dg-tscol')]"
                ".find(b=>b.textContent==='Warm').click()")
    pg.wait_for_timeout(400)
    col = pg.evaluate("getComputedStyle(document.querySelector("
                      "'.annot-layer [data-cs=\"term\"]')).color")
    assert col == "rgb(255, 107, 87)"   # @warm
    saved = pg.evaluate("window.SemDeckParse("
                        "window.SemDeckFileHtml())"
                        ".presentations[0].tstyles")
    assert saved == {"term": {"color": "@warm"}}
    # undo takes the colour back
    pg.evaluate("document.getElementById('dg-close').click()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    col2 = pg.evaluate("getComputedStyle(document.querySelector("
                       "'.annot-layer [data-cs=\"term\"]')).color")
    assert col2 != "rgb(255, 107, 87)"


def test_a_format_bubble_first_then_the_bar(open_deck):
    """The mini bar appears only when a bubble is clicked. On the bar,
    Indent and Outdent are enabled, and Highlight has recent colours."""
    pg = open_deck(DECK)
    pg.evaluate("localStorage.removeItem('jv-mini-pin')")
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "beta")
    pg.wait_for_timeout(500)
    state = pg.evaluate("""() => {const b=document.getElementById('mini-bubble'),
      m=document.getElementById('mini-tb');
      return [!!b&&!b.hidden,!m||m.hidden];}""")
    assert state == [True, True], state
    pg.evaluate("document.getElementById('mini-bubble').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate("!document.getElementById('mini-tb').hidden")
    assert pg.evaluate("document.getElementById('mini-bubble').hidden")
    # Indent and Outdent can be pressed
    assert pg.evaluate("[...document.querySelectorAll('#mini-tb .mini-ind')]"
                       ".every(b=>!b.disabled)")
    # Highlight has the recent colours, as Text colour does
    assert pg.evaluate("document.querySelectorAll('#mini-tb "
                       ".mini-sw[data-t=highlight] .mini-swb').length") >= 1
    # Pin: the bar at once from now on
    pg.evaluate("document.querySelector('#mini-tb .mini-pin').click()")
    assert pg.evaluate("localStorage.getItem('jv-mini-pin')") == "1"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(HIGHLIGHT, "gamma")
    pg.wait_for_timeout(500)
    assert pg.evaluate("!document.getElementById('mini-tb').hidden")


def test_word_style_is_on_the_ribbon_too(open_deck):
    """...and "where did this word style come from, I don't remember
    seeing that in the ribbon": Emphasis, Term and Code beside Font."""
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "gamma")
    pg.wait_for_timeout(300)
    # read as they stand, left to right and top to bottom
    labels = pg.evaluate("""() => [...document.querySelectorAll(
      '.rbn-wordstyle .rbn-cs')].map(b=>{const r=b.getBoundingClientRect();
        return [Math.round(r.top/8),r.left,b.textContent.trim()];})
      .sort((p,q)=>p[0]-q[0]||p[1]-q[1]).map(x=>x[2])""")
    assert sorted(labels) == ["Code", "Emphasis", "Term"], labels
    import os
    if os.environ.get("JUNOVIEW_SHOT"):
        pg.evaluate("document.querySelector('#rbn-tab-text')&&"
                    "document.querySelector('#rbn-tab-text').click()")
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.environ["JUNOVIEW_SHOT"])
    pg.evaluate("document.querySelector('.rbn-cs[data-cs=code]').click()")
    pg.wait_for_timeout(400)
    run = pg.evaluate("document.querySelector('.annot-layer "
                      "[data-cs=\"code\"]').textContent")
    assert run == "gamma"
