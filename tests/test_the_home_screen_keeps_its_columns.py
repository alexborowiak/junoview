"""The Home screen's buttons stay in their own column.

Each side's buttons are one row of their own, under the switch, that wraps
as a row, so no column has to fit a name and three buttons. A column's name
never breaks, and the screen has its room and starts beside the rail
(`.welcome{left:0}` must not beat `left:var(--presrail-w)`).
"""

from __future__ import annotations

import pytest

from junoview.render.page import render_page


@pytest.fixture(scope="module")
def web_or_out() -> str:
    return render_page([], mode="web")


def test_the_doors_are_their_own_row_not_in_a_header(web_or_out):
    html = web_or_out
    for sid in ("wj-all", "wj-pres", "wj-nb", "wj-folder"):
        side = html[html.index(f'id="{sid}"'):]
        side = side[:side.index("</section>")]
        # the row comes before the list (one list a side), and no heading
        # holds a button
        assert side.index('<div class="wj-doors">') < side.index(
            '<div class="wj-list">'), sid
        for head in side.split('<h2 class="wj-h">')[1:]:
            assert "<button" not in head[:head.index("</h2>")], sid
    css = html
    assert ".wj-doors{display:flex;flex-wrap:wrap;gap:10px;}" in css


def test_a_kinds_name_does_not_break(web_or_out):
    """A kind's name on its door never breaks."""
    css = web_or_out
    rule = css.split("\n.wk-door{")[1].split("}")[0]
    assert "white-space:nowrap;" in rule and "min-width:max-content" in rule


def test_the_screen_has_room_and_starts_beside_the_rail(web_or_out):
    css = web_or_out
    assert "@media (min-width:1000px){.welcome-box{max-width:1160px;}}" in css
    assert ".welcome{position:fixed;left:var(--presrail-w,0);right:0;" in css
    assert ".welcome{position:fixed;left:0;" not in css
