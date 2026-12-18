# ruff: noqa: F811
"""Tables and charts take numbered captions, in a browser; a table is
"Table N"; a reference goes in where you are typing.

The counter says Table for a table, not always Figure, and references and
citations insert at the caret, not at the end of the box.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 5, "y": 5, "w": 15, "h": 20, "src": SQUARE},
    {"k": "table", "x": 30, "y": 5, "w": 30,
     "rows": [["A", "B"], ["1", "2"]]},
    {"k": "chart", "x": 65, "y": 5, "w": 30, "h": 30,
     "cats": ["a", "b"], "series": [{"name": "S", "ys": [1, 2]}]},
    {"k": "text", "x": 5, "y": 70, "w": 60, "text": "See this here",
     "html": "See this here"}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def pick(pg, i):
    p = pg.evaluate("(i)=>{const r=document.querySelector('.annot-layer "
                    ".an-item[data-idx=\"'+i+'\"]').getBoundingClientRect();"
                    "return [r.right-12,r.bottom-12];}", i)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(300)


def caption(pg, i):
    pick(pg, i)
    assert pg.evaluate("!document.getElementById('fmt-caption').hidden"), i
    pg.evaluate("document.getElementById('fmt-caption').click()")
    pg.wait_for_timeout(500)


def drawn(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       ".an-item')].map(e=>e.textContent.trim())"
                       ".filter(t=>/^(Figure|Table) \\d/.test(t))")


def test_a_table_and_a_chart_are_captioned_and_counted(open_deck):
    pg = open_deck(DECK)
    for i in (0, 1, 2):
        caption(pg, i)
    # off the last caption: a click on the bare page ends its typing
    p = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x+r.width*0.8,"
                    "r.y+r.height*0.9];})()")
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(500)
    words = sorted(w.split(".")[0] for w in drawn(pg))
    assert words == ["Figure 1", "Figure 2", "Table 1"], drawn(pg)
    a = pg.evaluate(ANNOTS)
    tcap = [x for x in a if x.get("capOf") == a[1].get("cap")]
    assert tcap and tcap[0]["text"].startswith("Table {fig}")


def test_a_reference_goes_in_at_the_caret(open_deck):
    pg = open_deck(DECK)
    caption(pg, 1)                      # Table 1
    pick(pg, 3)
    pg.evaluate("""()=>{const it=document.querySelector('.annot-layer '
      +'.an-item[data-idx="3"]');const tx=it.querySelector('.an-tx');
      if(tx._beginEdit) tx._beginEdit();tx.focus();
      const w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT);let n;
      while((n=w.nextNode())){const i=n.nodeValue.indexOf('this');
        if(i>=0){const r=document.createRange();r.setStart(n,i+4);
          r.collapse(true);getSelection().removeAllRanges();
          getSelection().addRange(r);return;}}}""")
    pg.wait_for_timeout(200)
    pg.evaluate("""()=>{const b=document.getElementById('fmt-capref');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));b.click();}""")
    pg.wait_for_timeout(700)
    # Insert reference opens on the figures and tables; a press puts
    # \autoref to the table's new label where the caret was
    pg.evaluate("document.querySelector('#ref-dlg .ref-dlg-row').click()")
    pg.wait_for_timeout(700)
    a = pg.evaluate(ANNOTS)
    t = a[3]["text"]
    assert re.match(r"^See this \\autoref\{tab:[a-z0-9-]+\} here$", t), t
