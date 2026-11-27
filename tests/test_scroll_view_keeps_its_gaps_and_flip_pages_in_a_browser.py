# ruff: noqa: F811
"""The scroll view keeps its gaps, and a flip book keeps its page.

- In Spaced, the page you are on has a gap under it (applyZoom's inline
  margin:auto must not beat the stylesheet), so the gap does not move as
  you scroll;
- the pictures of the other slides are drawn with each flip book on the
  page it was left on, not fully built, so a book's picture and shape do
  not change when its slide becomes a picture.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    _blank,
    open_deck,
)

PIC = {"k": "image", "x": 2, "y": 75, "w": 8, "h": 8, "src": SQUARE}
# slide 2's book is on its last page; slide 4's on its first
BOOK2 = {"k": "flip", "x": 15, "y": 10, "w": 55, "h": 50, "fid": "fb1",
         "at": 1, "frames": [{"src": WIDE}, {"src": SQUARE}]}
BOOK4 = {"k": "flip", "x": 15, "y": 10, "w": 40, "fid": "fb2",
         "frames": [{"src": WIDE}, {"src": SQUARE}]}
DECK = [{"layout": "blank", "sid": f"s{i}",
         "annots": [PIC, {"k": "text", "x": 20, "y": 70, "w": 40,
                          "text": f"Slide {i + 1}"}]
         + ([BOOK2] if i == 1 else []) + ([BOOK4] if i == 3 else [])}
        for i in range(5)]
DECK[2]["page"] = "4x3"          # a page of another shape among them
MEASURE = """(()=>{const st=document.getElementById('deck-stage');
  const pages=[...st.children].filter(e=>e.matches('.slide,.sv-pic'))
    .map(e=>{const r=e.getBoundingClientRect();
      return {t:r.top+st.scrollTop,b:r.bottom+st.scrollTop};})
    .sort((a,b)=>a.t-b.t);
  const gaps=[];
  for(let i=1;i<pages.length;i++) gaps.push(Math.round(pages[i].t-pages[i-1].b));
  const books=[...st.querySelectorAll('.an-flip')].map(e=>{
    const host=e.closest('.slide,.sv-pic'),i=e.querySelector('img');
    return {slide:((host.innerText||'').match(/Slide (\\d)/)||[])[1],
      live:!e.closest('.sv-pic'),src:i?i.src.slice(-12):'none'};});
  return {gaps:gaps,books:books};})()"""


def test_spaced_gaps_hold_and_each_book_keeps_its_page(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=view]').click()")
    pg.wait_for_timeout(300)
    pg.click("#vw-scroll")
    pg.wait_for_timeout(1200)
    for _ in range(3):                      # faint -> strong -> none -> spaced
        pg.click("#vw-scroll-lines")
        pg.wait_for_timeout(250)
    assert pg.evaluate("document.getElementById('deck-stage')"
                       ".getAttribute('data-sep')") == "gap"
    want = {"2": SQUARE[-12:], "4": WIDE[-12:]}      # each book's own page
    seen = set()
    for _ in range(12):
        pg.evaluate("document.getElementById('deck-stage').scrollTop+=170")
        pg.wait_for_timeout(600)
        got = pg.evaluate(MEASURE)
        assert set(got["gaps"]) == {22}, got
        for b in got["books"]:
            assert b["src"] == want[b["slide"]], got["books"]
            seen.add((b["slide"], b["live"]))
    # both books were seen both live and as pictures
    assert {("2", True), ("2", False), ("4", True), ("4", False)} <= seen
