"""The calendar in File control's Notes and the Notes pane, and a type's
table in the Notes pane.

Today, daily notes, the type chips and templates work in all three places a
board is drawn; the calendar and a type's table must too. The wiring is
pinned as text; tests/test_notes_calendar_and_table_elsewhere_in_a_browser.py
exercises it in a browser.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_calendar_opens_the_month_from_a_button_off_the_notes_page():
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    # on every board; on a notes page only while the calendar steps aside
    assert "    calB=jnBtn(bic('calendar'),'Calendar ▾'," in board
    assert "calB.hidden=o.kind==='page';" in board
    assert "function(b){jnCalPop(B,b);},'jn-calb');" in board
    # drawn again with the board, as the page's column is
    assert "if(B.calPop&&B.calPop.el.isConnected) B.calPop.draw();" in board
    pop = lift_fn(deck, "jnCalPop")
    assert "var C={el:el,menu:m,mon:null,sel:'',seen:'',room:true,pop:true};" \
        in pop
    assert "C.done=function(){overlayHide(m);};" in pop
    draw = lift_fn(deck, "jnCalDraw")
    # the pop-up always shows, and leaves the ribbon's Calendar alone
    assert "var el=C.el,want=C.pop||jnCalOn(C.room);" in draw
    assert "var on=C.pop||want&&jnCalFits(B,el);" in draw
    assert "var tb=!C.pop&&$('#jn-cal');" in draw
    # a note opened or begun from it shuts it
    assert draw.count("opened();") == 5
    css = assets.deck_css()
    assert ".sh-menu.jn-calmenu{width:auto;max-width:none;" in css
    # the page's column hides on a narrow window; the pop-up does not
    assert "@media (max-width:900px){.jn>.jn-cal{display:none;}}" in css


def test_a_types_table_in_the_notes_pane():
    board = lift_fn(assets.deck_js(), "jnBoard")
    assert "var tt=jnBoardType(B,ps[0]);" in board
    # the pane keeps its own choice: its cards, or the table
    assert ("var v=o.kind==='pane'?(jnPref('pane-view','')==='table'?'table'"
            ":'grid')") in board
    assert "if(tblB){tblB.hidden=!tt;" in board
    css = assets.deck_css()
    # (the table scrolls sideways in its own box, .jn-tbl-scroll)
    assert ".jn-k-pane .jn-tbl{min-width:480px;}" in css
    assert ".jn-tbl-scroll{overflow-x:auto;" in css


def test_a_press_on_a_boards_button_is_a_press_off_a_menu():
    # every press that stops its click is weighed, the board's buttons among
    # them, so the board needs no jnPressOff of its own
    deck = assets.deck_js()
    assert "e.stopPropagation();fn(b,e);" in lift_fn(deck, "jnBtn")
    assert "function jnPressOff(" not in deck
    late = lift_fn(deck, "pressLate")
    assert "if(p.shut.length) overlayShut(p.shut);" in late


def test_the_apps_own_menus_are_weighed_as_a_press_begins():
    """app.js's menus (the reader's, the app bar's, Home's) close on a press
    that stops its click too. The editor's own check loads with the editor,
    so app.js has its own. Driven in
    tests/test_a_press_off_the_apps_menus_in_a_browser.py."""
    app = assets.app_js()
    assert "function appPressOff(open,holds,close,sig){" in app
    assert "if(!e.isTrusted||!t||t.nodeType!==1||!appOffs.length) return;" \
        in app
    assert ("    if(appPress&&appPress.e===e) appPress.heard=true;});"
            in app)
    # every closer of the app's that listens on the document as the
    # click comes back up has its weighing
    for one in ("appPressOffMenu(scMenu,scBtn);",
                "appPressOffMenu(ckMenu,ckBtn);",
                "appPressOffMenu(ptMenu,ptBtn);",
                "appPressOffMenu(otMenu,otBtn);",
                "appPressOffMenu(m,b,shut);",
                "appPressOffMenu(menu,btn,shut);",
                "appPressOff(function(){return versMenu;},",
                "appPressOff(function(){return labelMenu;},",
                "appPressOff(function(){return jvqMenuEl;},",
                "appPressOff(function(){return panel.hidden?null:panel;},",
                "},closeBandFolds);"):
        assert one in app, one
    # Apply to all's type list: one listener for the dialog, not one
    # each time it is drawn
    deck = assets.deck_js()
    what = lift_fn(deck, "buildWhat")
    assert "document.addEventListener" not in what
    assert "pressOffAdd(typeList,typeHolds,typeShut);" in deck
