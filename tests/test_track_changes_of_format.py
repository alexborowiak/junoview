"""With a logbook's changes tracked, a change of look is a change.

Words given a new look are wrapped in ``<span data-fc data-was>`` (who and
when, and the words as they looked), and a paragraph given new settings
carries ``data-pf`` and ``data-pfw``. Reject puts the old look back,
Accept keeps the new one, and the Word file writes Word's own
``w:rPrChange`` and ``w:pPrChange``. Making, undoing, redoing, settling,
saving and exporting the marks was driven live; what keeps them is
pinned here, and the paragraph mark's checker is called.
"""

from __future__ import annotations

import pytest

from helpers_js import lift_fn, run_fn
from junoview import assets


def _deck() -> str:
    return assets.deck_js()


def test_the_sanitiser_keeps_a_change_of_look():
    body = lift_fn(_deck(), "sanitizeRich")
    assert "n.setAttribute('data-fc',fcSt);n.setAttribute('data-was',fcWas);" \
        in body
    assert "span[data-fc]" in body and "p[data-pf]" in body


def test_every_run_command_and_paragraph_command_is_marked():
    rich = lift_fn(_deck(), "richSelectionEdit")
    assert "edOneStep(el,function(){run();lbFcAfter(el,fc);});" in rich
    para = lift_fn(_deck(), "paraEdit")
    assert "if(pf) lbPfMark(e,old);" in para
    # Ctrl+B, I and U go the ribbon's way while changes are tracked
    key = lift_fn(_deck(), "pptTextKey")
    assert "runStyleSelection(ru)" in key


def test_a_change_of_look_is_listed_and_settled():
    deck = _deck()
    assert "span[data-fc],p[data-pf]" in deck.split("var LB_CHANGES=")[1] \
        .split(";")[0]
    settle = lift_fn(deck, "lbSettleChange")
    assert settle.index("lbFcSettle(ch,accept)") < settle.index("lbTrkSettle")


def test_the_word_file_writes_words_own_changes():
    runs = lift_fn(_deck(), "dxRuns")
    assert "<w:rPrChange w:id=" in runs
    build = lift_fn(_deck(), "lbDocxBuild")
    assert "pChg='<w:pPrChange w:id=" in build
    assert "'<w:pPr>'+ppr+pChg+'</w:pPr>'" in build


def test_a_paragraphs_old_settings_are_checked():
    cases = ['{"al":"c"}', 'not json', '[1', 'x' * 2001, '', 'null']
    out = run_fn(_deck(), "paraPfw", [[c] for c in cases])
    if out is None:
        pytest.skip("no JS engine")
    assert out == ['{"al":"c"}', "{}", "{}", "{}", "{}", "{}"]
