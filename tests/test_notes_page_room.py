"""A note opened as a page has enough room.

At 1100 px beside a project's files, the page must not be squeezed between
the side list and the Outline: fold the side list or the Outline sooner. The
wiring is pinned as text; tests/test_notes_page_room_in_a_browser.py
exercises it in a browser.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_the_page_steps_down_until_the_notes_rows_are_one_line():
    view = lift_fn(assets.deck_js(), "jnPageView")
    # the Outline narrows, the side list folds, the Outline narrows again,
    # and last it is a door
    assert "STEPS=[[0,0,0],[0,1,0],[1,0,0],[1,1,0],[1,0,1]];" in view
    assert "host.classList.toggle('jn-pg-noside',!!st[0]);" in view
    assert "olDoor.hidden=!st[2];" in view
    # the first step where the note's row is one line; the ribbon is its
    # toolbar
    assert ("        if(mainCol.clientWidth>=560\n"
            "           &&oneLine(V.ed.el.querySelector('.jn-ed-acts'))) break;"
            ) in view
    # as the board's place changes size, and not after the page has gone
    assert "roomRO=new ResizeObserver(function(){room();});" in view
    assert "host.classList.remove('jn-paging','jn-pg-noside');" in view
    assert "if(roomRO) roomRO.disconnect();" in view
    css = assets.deck_css()
    assert ".jn-paging.jn-pg-noside>.jn-side{display:none;}" in css
    assert ".jn-pgv-nool .jn-pgv-side{display:none;}" in css
    # the window's width does not decide: a project's files take room
    assert "@media (max-width:1100px){.jn-pgv-side{flex-basis:180px;}}" \
        not in css


def test_the_outline_door_lists_the_headings():
    view = lift_fn(assets.deck_js(), "jnPageView")
    assert "var olDoor=jnBtn(bic('outline'),'Outline ▾'," in view
    assert "var m=jnMenu('jn-pgv-olmenu'),hs=heads();" in view
    assert "pjtMenuRow(m,'',h.textContent.trim()||'Heading',function(){" \
        "headGo(h);})" in view
