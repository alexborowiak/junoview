# ruff: noqa: F811
"""Charts, code boxes and tables on a slide keep what is put in them, in a
browser: a spreadsheet's table pasted into a new chart, a series renamed, a
code box whose file changes while it runs, words on a coloured cell.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 88, "y": 85, "w": 8, "h": 12, "src": SQUARE}

ANNOTS = ("window.SemDeckParse(window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def _deck(*annots):
    return [{"layout": "blank", "sid": "s0", "annots": [*annots, PIC]}]


def _cell(r, c):
    return f'.cd-in[data-r="{r}"][data-c="{c}"]'


def _new_chart(pg):
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('dc-chart').click()")
    pg.wait_for_selector("#chart-gallery .ck-tile")
    pg.click("#chart-gallery .ck-tile[data-kind='bar']")
    pg.wait_for_selector(_cell(1, 1))


def _apply(pg):
    pg.evaluate("[...document.querySelectorAll('#chart-data button')]"
                ".find(b=>/^Apply/.test(b.textContent.trim())).click()")
    pg.wait_for_timeout(400)


def test_a_spreadsheet_table_and_a_new_name_land_where_they_belong(open_deck):
    pg = open_deck(_deck())
    _new_chart(pg)
    pg.focus(_cell(1, 1))
    pg.evaluate(
        """()=>{const d=new DataTransfer();
        d.setData('text/plain','Year\\tMass\\tCost\\n2020\\t1\\t4\\n2021\\t2\\t5');
        document.activeElement.dispatchEvent(new ClipboardEvent('paste',
          {clipboardData:d,bubbles:true,cancelable:true}));}""")
    pg.wait_for_timeout(300)
    _apply(pg)
    a = pg.evaluate(ANNOTS)[-1]
    assert a["cats"] == ["2020", "2021"]
    assert [(s["name"], s["ys"]) for s in a["series"]] == [
        ("Mass", [1, 2]), ("Cost", [4, 5])]


CODE = {"k": "code", "x": 5, "y": 5, "w": 40, "lang": "javascript", "run": 1,
        "text": "const t=Date.now();while(Date.now()-t<2500);\n"
                "console.log('kept')"}
TEXT = {"k": "text", "x": 60, "y": 60, "w": 20, "text": "Words", "size": 3}


def test_an_undo_during_a_run_keeps_its_output(open_deck):
    pg = open_deck(_deck(CODE, TEXT))
    pg.click('.annot-layer [data-idx="1"]')
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    pg.click('.annot-layer [data-idx="0"] .an-code-side')
    pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('dc-undo').click()")
    pg.wait_for_timeout(5000)
    assert "kept" in pg.evaluate(ANNOTS)[0].get("out", {}).get("t", "")


def test_words_read_on_a_cell_its_rule_colours(open_deck):
    pg = open_deck(_deck({
        "k": "table", "x": 5, "y": 5, "w": 50, "h": 40, "thead": 1,
        "rows": [["n"], ["1"], ["2"]],
        "rules": [{"kind": "scale2", "color": "#ffffff",
                   "color2": "#000000"}]}))
    ink = pg.evaluate(
        """[...document.querySelectorAll('.annot-layer td')].map(td=>
        getComputedStyle(td).color)""")
    assert ink[0] != ink[1], ink
