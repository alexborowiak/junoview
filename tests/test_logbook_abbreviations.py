"""A logbook's list of abbreviations, the parts that need no browser: its
paragraph styles, its place among the editor's parts, and the line it
writes into a Word file.
"""

from __future__ import annotations

import json
import re

from junoview import assets


def test_its_two_styles_are_ones_the_text_can_hold():
    notes = assets.load("js/deck/20-notes-and-tables.js")
    styles = re.search(r"PARA_ST=/\^\(([^)]*)\)\$/", notes).group(1).split("|")
    assert "abbh" in styles and "abb" in styles
    # its heading is never left alone at the foot of a page
    brk = assets.load("js/deck/57h2-logbook-breaks.js")
    assert "abbh" in re.search(r"LB_KEEP_ST=/\^\(([^)]*)\)\$/", brk).group(1)
    # neither proofread nor counted as the logbook's own prose
    rules = assets.load("js/deck/57q2-logbook-proof-rules.js")
    assert "abbh|abb" in re.search(r"LB_PROOF_SKIP=/(.*)/;", rules).group(1)
    count = assets.load("js/deck/57h6-logbook-word-count.js")
    assert "abbh|abb" in re.search(r"LB_WC_TOC=/(.*)/;", count).group(1)
    css = assets.deck_css()
    assert ".an-p[data-st=abb]>b:first-child{display:inline-block;" in css


def test_the_part_and_the_door():
    parts = assets.DECK_PARTS
    assert parts[parts.index("57m2-logbook-endnotes") + 1] \
        == "57m3-logbook-abbreviations"
    html = assets.deck_html()
    assert 'id="lb-abbr" data-kinds="logbook"' in html
    assert "lbAbbrBoot();" in assets.load("js/deck/99-boot.js")


def test_a_line_in_a_word_file_is_a_tab_and_a_hanging_indent():
    from helpers_js import run_fn
    got = run_fn(assets.deck_js(), "lbAbbrDx", [
        ["<b>SST</b> Sea surface temperature", 9000],
        ["<b>ENSO</b> ", 3000]])
    if got is None:
        return
    assert got[0] == {
        "ppr": '<w:tabs><w:tab w:val="left" w:pos="2268"/></w:tabs>'
               '<w:ind w:left="2268" w:hanging="2268"/>',
        "h": "<b>SST</b>\tSea surface temperature"}
    # a narrow page: the tab a third of the way across
    assert 'w:pos="1000"' in got[1]["ppr"] and got[1]["h"] == "<b>ENSO</b>\t"
    out = assets.load("js/deck/57j-logbook-out.js")
    assert "DX_STYLE.abbh='TOCHeading';" in out
    assert json.dumps("if(p.st==='abb'){")[1:-1] in out
