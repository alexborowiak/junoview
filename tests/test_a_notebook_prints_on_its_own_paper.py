"""What the stylesheets say of a sheet of paper.

A notebook, a presentation and a poster share one page, so a sheet size in
a stylesheet is the size of all of them.
"""

from __future__ import annotations

import re

from junoview import assets


def _print_blocks(css: str) -> str:
    out = []
    for m in re.finditer(r"@media print\s*\{", css):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end():i - 1])
    return re.sub(r"/\*.*?\*/", "", "\n".join(out), flags=re.S)


def test_no_stylesheet_names_a_sheet_size():
    for css in (assets.core_css(), assets.app_css(), assets.deck_css()):
        assert "@page" not in re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_a_presentation_writes_its_own_sheet_whatever_its_size():
    js = assets.deck_js()
    body = js[js.index("function buildPrintRoot("):]
    body = body[:body.index("var bst=document.createElement('style');")]
    # not behind a test for a page that is not 16:9
    assert "pg.id!=='16x9'" not in body
    assert "@page{size:'+sh1.size+';'" in body
    assert "'1280px 720px'" in body


def test_folded_code_and_long_lines_on_paper():
    css = _print_blocks(assets.app_css())
    assert re.search(
        r"\.codewrap:not\(\[data-open\]\)\{display:none!important;\}", css)
    assert "white-space:pre-wrap;overflow-wrap:anywhere;" in css
