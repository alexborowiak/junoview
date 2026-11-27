# ruff: noqa: F811
"""The whole picture's ghost lines up with the crop, in a browser.

Clicking Crop shows the whole picture as a ghost. It must be fitted as the
picture is: a picture contained in its box and of another shape than the box
must not get a bigger, shifted ghost covering the box.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

# a square picture in a wide box: contained, it stands in the middle
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 10, "y": 20, "w": 60, "h": 30, "src": SQUARE}]}]


def test_the_crop_ghost_is_fitted_as_the_picture_is(open_deck):
    pg = open_deck(DECK)
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '.annot-layer .an-item.an-image').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('fmt-crop').click()")
    pg.wait_for_timeout(400)
    fits = pg.evaluate("""() => {const g=document.querySelector('.an-crop-ghost'),
      im=document.querySelector('.annot-layer .an-image .an-imgel');
      return g&&im?[getComputedStyle(g).objectFit,getComputedStyle(im).objectFit,
        getComputedStyle(g).objectPosition,getComputedStyle(im).objectPosition,
        Math.round(g.getBoundingClientRect().width),
        Math.round(im.getBoundingClientRect().width)]:null;}""")
    assert fits, "no crop ghost"
    assert fits[0] == fits[1] and fits[2] == fits[3], fits
    assert abs(fits[4] - fits[5]) <= 1, fits
