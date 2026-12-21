"""A logbook's ribbon matches Word's: no Code, Present or other slide
controls, and Home's groups in Word's order. The browser half is in
test_logbook_word_features_in_a_browser.py.
"""
from __future__ import annotations

from junoview import assets


def _kinds() -> str:
    return assets.load("js/deck/57g-kinds.js")


def test_the_presentation_tabs_are_not_there_on_a_logbook():
    src = _kinds()
    off = src[src.index("KIND_OFF.logbook=KIND_OFF.logbook.concat(["):]
    off = off[:off.index("]);")]
    for sel in (".rbn-play", ".rbn-talk", ".rbn-cb-cells", ".rbn-pzadd",
                ".rbn-write", ".rbn-decktype", "#et-runcode", "#et-web",
                "#et-flip", "#fmt-fillcolwrap", ".rbn-type", ".rbn-show"):
        assert f"'{sel}'" in off, sel


def test_font_and_paragraph_are_on_home_and_objects_is_insert():
    src = _kinds()
    assert ("['.rbn-fontgrp','home'],['.rbn-colourgrp','home'],\n"
            "    ['.rbn-paragrp','home']") in src
    assert "var KIND_LABELS={logbook:{images:'Insert'}};" in src
    # in the ribbon as it ships only, and put back for a presentation
    assert "if(dflt) (KIND_TABS[k]||[]).forEach(function(m){" in src
    assert "g.setAttribute('data-tab',g.getAttribute('data-tab0'));" in src
    lay = assets.load("js/deck/07-ribbon-layouts.js")
    assert "if(typeof kindTabs==='function') kindTabs();" in lay


def test_words_order_and_no_present_button():
    css = assets.deck_css()
    order = [css.index(f".deck.kind-logbook #rbn-tab-{t}{{order:")
             for t in ("home", "images", "design", "lblayout", "lbrefs",
                       "lbreview", "view")]
    assert order == sorted(order)
    # Styles before Paragraph
    for g, n in (("rbn-fontgrp", 1), ("rbn-lbstyles", 2),
                 ("rbn-paragrp", 3), ("rbn-clip", 4)):
        # a notes page's Home has them in the same order
        assert (f".deck:is(.kind-logbook,.kind-notes) #edit-tools "
                f".{g}{{order:{n};}}") in css
    # (a project's own page over it has the project's Present)
    assert (".deck.kind-logbook:not(.proj-up) .qat-playgrp,"
            ".deck.kind-logbook .pane-tabs{") in css
    assert ".deck.kind-logbook.lb-flowsel #rbn-tab-object{display:none!important;}" \
        in css
