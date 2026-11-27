# ruff: noqa: F811
"""Flip book pages reorder, accept dropped pictures and resize alone."""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    _blank,
    _click,
    open_deck,
)

BOOK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 2, "y": 75, "w": 8, "h": 8, "src": SQUARE},
    {"k": "flip", "x": 15, "y": 10, "w": 55, "h": 50, "fid": "fb1",
     "frames": [{"src": WIDE, "label": "First"},
                {"src": SQUARE, "label": "Second"}]},
]}]


def _object_tab(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(300)


def _labels(pg):
    return pg.evaluate("[...document.querySelectorAll('.fp-row .fp-t')]"
                       ".map(e=>e.value||e.placeholder)")


def test_pages_drag_drop_and_resize_independently(open_deck):
    pg = open_deck(BOOK)
    _blank(pg)
    _click(pg, 1)
    _object_tab(pg)
    # The compact book-specific group is immediately after Info in the
    # contextual surface, not at Picture's far end. That holds on screen
    # (every Object group is drawn in its CSS order; at 1320 px Pages must
    # not be behind a fold-out) and on the row.
    assert pg.evaluate("""(()=>{const a=document.getElementById('fmt-info')
      .closest('.rbn-grp'),b=document.querySelector('.rbn-fliptools');
      const ra=a.getBoundingClientRect(),rb=b.getBoundingClientRect();
      const between=[...document.querySelectorAll('.edit-tools .rbn-grp')]
        .filter(g=>g!==a&&g!==b&&g.getClientRects().length).some(g=>{
          const r=g.getBoundingClientRect();
          return r.left>=ra.right-1&&r.right<=rb.left+1;});
      return rb.left>=ra.right-1&&!between
        &&!b.classList.contains('rbn-folded');})()""")
    assert pg.inner_text("#fmt-flip-own").strip() == "Resize page"

    pg.click("#fmt-flip-pages")
    pg.wait_for_timeout(300)
    assert _labels(pg) == ["First", "Second"]
    pg.evaluate("""(()=>{
      const rows=[...document.querySelectorAll('.fp-row')],dt=new DataTransfer();
      rows[0].dispatchEvent(new DragEvent('dragstart',
        {bubbles:true,dataTransfer:dt}));
      const r=rows[1].getBoundingClientRect();
      rows[1].dispatchEvent(new DragEvent('dragover',
        {bubbles:true,dataTransfer:dt,clientY:r.bottom-2}));
      rows[1].dispatchEvent(new DragEvent('drop',
        {bubbles:true,dataTransfer:dt,clientY:r.bottom-2}));
      rows[0].dispatchEvent(new DragEvent('dragend',
        {bubbles:true,dataTransfer:dt}));
    })()""")
    pg.wait_for_timeout(400)
    assert _labels(pg) == ["Second", "First"]

    # The app calls this hook for a file dropped on the window. A selected
    # flipbook consumes it as a page instead of making a loose image.
    pg.evaluate("""async src=>{
      const blob=await (await fetch(src)).blob();
      SemApp.deckDropImage(new File([blob],'third.png',{type:'image/png'}));
    }""", SQUARE)
    pg.wait_for_timeout(900)
    assert len(_labels(pg)) == 3
    assert "dropped into the flip book" in pg.inner_text("#deck-toast")

    pg.click("#fmt-flip-own")
    pg.wait_for_timeout(500)
    assert pg.locator(".an-flipown").count() == 1
    item = pg.locator(".an-image.sel")
    before = item.bounding_box()
    grip = item.locator(".an-rs-e").bounding_box()
    pg.mouse.move(grip["x"] + grip["width"] / 2,
                  grip["y"] + grip["height"] / 2)
    pg.mouse.down()
    pg.mouse.move(grip["x"] + grip["width"] / 2 + 45,
                  grip["y"] + grip["height"] / 2, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    after = item.bounding_box()
    assert after["width"] > before["width"] + 30
    assert abs(after["height"] - before["height"]) < 2
