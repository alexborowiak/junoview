"""The Style system lists only what the presentation uses.

No row for an unused object type, and no "unused" rows: an unused thing
needs a way in through the control that applies it, not a row in the list.
"""

from __future__ import annotations

from junoview import assets


def _rail() -> str:
    js = assets.deck_js()
    at = js.index("  function dgRail(ov){")
    return js[at:js.index("  /* ---- The looks this type comes in ----", at)]


def test_no_row_says_unused():
    rail = _rail()
    assert "'unused'" not in rail
    assert "not used yet" not in rail.split("function tsRow(")[1]


def test_word_and_paragraph_styles_need_a_wearer():
    rail = _rail()
    assert "        var n=tstyleWearers(id);\n        if(!n) return;\n" in rail
    assert "tsList(TSTYLE_WORD,'ws:','Word styles','run');" in rail
    assert "tsList(TSTYLE_PARA,'ps:','Paragraph styles','paragraph');" in rail
    # no other way onto the rail: not "always", not "because it was changed"
    assert rail.count("tsRow(") == 2
    assert "pres.tstyles" not in rail


def test_a_heading_is_not_printed_over_nothing():
    rail = _rail()
    assert ("if(rail.childNodes.length===headAt) rail.removeChild(stylesHead);"
            in rail)


def test_the_screen_never_opens_on_an_unlisted_style():
    js = assets.deck_js()
    assert ("    else dgSel=dgOfSelected()||(dgListed(dgSel)?dgSel:dgFirst());"
            in js)
    assert "    if(/^(ws|ps):/.test(key)) return tstyleWearers(key.slice(3))>0;" \
        in js


def test_the_rule_is_written_down():
    from pathlib import Path

    notes = Path(__file__).resolve().parents[1] / "AGENTS.md"
    assert "A list shows only what is in use." in notes.read_text(
        encoding="utf-8")
