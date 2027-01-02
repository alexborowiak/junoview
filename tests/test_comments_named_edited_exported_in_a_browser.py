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


SETTLED = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}],
     "comments": [
        {"id": "a1", "text": "Still to do", "t": 1},
        {"id": "a2", "text": "Sorted on one", "t": 2, "done": 1}]},
    {"layout": "blank", "sid": "s1", "annots": [], "comments": [
        {"id": "b1", "text": "Sorted on two", "t": 3, "done": 1}]}]


def test_the_resolved_list_stays_open_while_one_is_changed(open_deck):
    pg = open_deck(SETTLED)
    open_pane(pg)
    pg.click("#compane [role=tab]:has-text('All slides')")
    pg.click("#compane .cmt-done summary")
    # each is under its slide, as the open ones are, and no heading is
    # squeezed by a list longer than the pane
    assert pg.evaluate(
        "[...document.querySelectorAll('#compane .cmt-slide')]"
        ".map(h=>[h.textContent.split(':')[0],"
        "h.scrollHeight<=h.clientHeight+1])") == [
            ["Slide 1", True], ["Slide 1", True], ["Slide 2", True]]
    pg.click("#compane [data-cm=b1] button:has-text('Edit')")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.activeElement.classList"
                       ".contains('cmt-edit')")
    # the box being typed in and its buttons are in view
    assert pg.evaluate(
        "()=>{const b=document.querySelector('#compane-body')"
        ".getBoundingClientRect(),s=[...document.querySelectorAll("
        "'#compane [data-cm=b1] button')].find(x=>x.textContent==='Save')"
        ".getBoundingClientRect();return s.height>0&&s.bottom<=b.bottom+1;}")
    pg.keyboard.type("!")
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.querySelector('#compane .cmt-done').open")
    assert pg.evaluate("document.querySelector('#compane [data-cm=b1] "
                       ".cmt-text').textContent").endswith("!")
