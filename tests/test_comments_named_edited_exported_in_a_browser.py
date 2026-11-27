# ruff: noqa: F811
"""Comments carry the author's name, can be edited, and go into the review
export and (when asked for) the PDF, in a browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}],
    "comments": [{"id": "c1", "text": "Look here", "t": 1, "by": "Sam",
                  "x": 20, "y": 20,
                  "re": [{"text": "Will do", "t": 2}]}]}]

COMMENTS = ("window.SemDeckParse("
            "window.SemDeckFileHtml())"
            ".presentations[0].slides[0].comments")


def open_pane(pg):
    pg.evaluate("document.getElementById('comments-btn').click()")
    pg.wait_for_selector("#compane-body .cmt-card")
    pg.wait_for_timeout(300)


def test_a_name_of_your_own_and_an_edit(open_deck):
    pg = open_deck(DECK)
    open_pane(pg)
    assert pg.evaluate("document.querySelector('.cmt-name').textContent") \
        == "Add your name"
    pg.evaluate("document.querySelector('.cmt-name').click()")
    pg.wait_for_timeout(300)
    pg.fill("#ask-in", "Robin")
    pg.click("#ask-ok")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelector('.cmt-name').textContent") \
        == "as Robin"
    pg.fill("#cmt-new", "A new one")
    pg.evaluate("[...document.querySelectorAll('#compane-body button')]"
                ".find(b=>b.textContent==='Post').click()")
    pg.wait_for_timeout(400)
    cms = pg.evaluate(COMMENTS)
    assert cms[-1]["text"] == "A new one" and cms[-1]["by"] == "Robin"
    # edit the first comment's words
    pg.evaluate("""[...document.querySelectorAll('.cmt-card')]
      .find(c=>/Look here/.test(c.textContent))
      .querySelector('.cmt-acts button').click()""")
    pg.wait_for_timeout(300)
    pg.fill(".cmt-edit", "Look here, at the axis")
    pg.evaluate("[...document.querySelectorAll('.cmt-card button')]"
                ".find(b=>b.textContent==='Save').click()")
    pg.wait_for_timeout(400)
    c1 = [c for c in pg.evaluate(COMMENTS) if c["id"] == "c1"][0]
    assert c1["text"] == "Look here, at the axis" and c1.get("ed")
    assert "edited" in pg.evaluate(
        "[...document.querySelectorAll('.cmt-card')].find(c=>/axis/"
        ".test(c.textContent)).querySelector('.cmt-when').textContent")


def test_the_review_export_and_the_pdf_carry_them(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('mi-review').click()")
    pg.wait_for_selector("#rv-text")
    md = pg.evaluate("document.getElementById('rv-text').value")
    assert "Comments:" in md
    assert "- Sam: Look here" in md and "  - Will do" in md
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    root = pg.evaluate("""(()=>{const r=window.SemDeckPrint('slides',true);
      const c=r&&r.querySelector('.print-comments');
      return c?c.textContent:'';})()""")
    assert "Comments" in root and "Sam: Look here" in root \
        and "Will do" in root
    # without asking, a PDF has none
    root2 = pg.evaluate("""(()=>{document.querySelectorAll('#print-root')
      .forEach(n=>n.remove());const r=window.SemDeckPrint('slides');
      return !!(r&&r.querySelector('.print-comments'));})()""")
    assert root2 is False
