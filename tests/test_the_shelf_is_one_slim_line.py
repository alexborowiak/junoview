"""The ribbon's shelf is one slim line.

The shelf lays its options out as a tile that is its icon beside its word,
30px tall, with a thin scrollbar, and the wheel scrolls the line. Full
ribbon tiles (56px, icon over word) over a scrollbar of its own would take
the ribbon from 92px to 162px when Shapes opens.

Measured on the example deck at 1500x950, Images > Shapes: the shelf 69px
-> 37px, the ribbon 162px -> 130px open.
"""

from __future__ import annotations

from junoview import assets


def test_a_shelf_tile_is_a_slim_chip():
    css = assets.deck_css()
    assert "#rbn-shelf-body .fx-tile{flex-direction:row;height:30px;" in css
    assert "#rbn-shelf-body .strip-frame,#rbn-shelf-body .fx-strip{height:auto;}" \
        in css
    assert "#rbn-shelf-body{scrollbar-width:thin;}" in css


def test_the_wheel_scrolls_the_line(out):
    boot = out.split("  function rbnShelfBoot(){")[1].split("\n  }\n")[0]
    assert "body.addEventListener('wheel',function(e){" in boot
    assert "body.scrollLeft+=e.deltaY;e.preventDefault();" in boot
