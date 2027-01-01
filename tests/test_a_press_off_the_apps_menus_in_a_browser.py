"""A press that stops its click still closes the app's own menus, driven in
a real browser.

The app bar's and the notebook side's menus close on a document click
listener, which never fires when a button stops its click. The reader's
menus are therefore checked by app.js itself (appPressOff) as a press
begins, as the editor's are.

A notebook open in the local app at 1300 px, every press the mouse's own:
with the Export menu open, a press on a cell's pin (which stops its click)
closes it and pins the cell. With Which code open, a press inside it keeps
it, and a press on a section's arrow closes it and folds the section. With
Image quality's menu open, a press on a cell's eye closes it and hides the
cell. With Export open again, its own button closes it once (not closed and
opened again). Then the editor: Apply to all's type list, the dialog drawn
three times, closes on a press in the dialog and adds one document listener,
not one each time the dialog is drawn.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import time

from test_reader_and_app_keep_what_you_did_in_a_browser import (  # noqa: F401
    _ctx,
    _example,
    _open,
    browser,
    served,
)


def _shown(pg, sel):
    return pg.evaluate("""q=>{const m=document.querySelector(q);
      return !!(m&&!m.hidden&&m.getClientRects().length);}""", sel)


def _press(pg, sel, idx=0):
    """The mouse's own press on the idx-th `sel` that is on screen: first on
    to the head of its cell, whose buttons come into their places with the
    pointer on it, and then on to the button."""
    def at(on):
        return pg.evaluate("""([q,i,on])=>{
          const els=[...document.querySelectorAll(q)]
            .filter(e=>e.getClientRects().length);
          const e=els[i];if(!e) return null;
          e.scrollIntoView({block:'nearest'});
          const c=on&&e.closest('.card'),r=(c||e).getBoundingClientRect();
          return c?[r.right-30,r.top+20]
            :[r.left+r.width/2,r.top+r.height/2];}""", [sel, idx, on])
    for on in (True, False):
        c = at(on)
        assert c, f"nothing on screen at {sel}"
        pg.mouse.move(c[0], c[1], steps=4)
        time.sleep(.15)
    pg.mouse.click(c[0], c[1])
    time.sleep(.45)


def _count(pg, sel):
    return pg.evaluate("q=>document.querySelectorAll(q).length", sel)


def test_a_press_that_stops_its_click_closes_the_readers_menus(served):  # noqa: F811
    url, _ = _example(served)
    ctx = _ctx(served, 1300, 860)
    errors: list[str] = []
    pg = _open(ctx, url, errors)
    pg.wait_for_timeout(800)
    # Export open; a cell's pin stops its click: Export closes, the cell
    # is pinned
    _press(pg, "#ab-export")
    assert _shown(pg, "#ab-export-menu")
    pinned = _count(pg, ".nbshell .card.is-pinned")
    _press(pg, ".nbshell .card .cell-pin", 1)
    assert not _shown(pg, "#ab-export-menu"), "Export stayed open"
    assert _count(pg, ".nbshell .card.is-pinned") == pinned + 1
    # Which code open; a press inside it is its own; a section's arrow
    # stops its click: Which code closes, the section folds
    _press(pg, "#ck-filter-btn")
    assert _shown(pg, "#ck-filter-menu")
    _press(pg, "#ck-filter-menu .ckf-h")
    assert _shown(pg, "#ck-filter-menu"), "a press inside closed it"
    folded = _count(pg, ".nbshell .section.sec-collapsed")
    _press(pg, ".nbshell .sec-chev", 0)
    assert not _shown(pg, "#ck-filter-menu"), "Which code stayed open"
    assert _count(pg, ".nbshell .section.sec-collapsed") == folded + 1
    _press(pg, ".nbshell .sec-chev", 0)
    # Export's own button closes it, once: not closed by the weighing
    # and opened again by the button
    _press(pg, "#ab-export")
    assert _shown(pg, "#ab-export-menu")
    _press(pg, "#ab-export")
    assert not _shown(pg, "#ab-export-menu")
    # View's Image quality menu open; a cell's eye stops its click: the
    # menu closes, the cell is hidden
    _press(pg, '.ab-tab[data-abtab="view"]')
    _press(pg, "#img-quality")
    assert _count(pg, ".jvq-menu") == 1
    off = _count(pg, ".nbshell .card.cell-off")
    _press(pg, ".nbshell .card .cell-eye", 2)
    assert _count(pg, ".jvq-menu") == 0, "Image quality's menu stayed open"
    assert _count(pg, ".nbshell .card.cell-off") == off + 1
    # a press on its own button closes it, once
    _press(pg, "#img-quality")
    assert _count(pg, ".jvq-menu") == 1
    _press(pg, "#img-quality")
    assert _count(pg, ".jvq-menu") == 0
    ctx.close()
    assert not errors, errors


def _doc_clicks(pg):
    """How many click listeners the document has."""
    cdp = pg.context.new_cdp_session(pg)
    try:
        ob = cdp.send("Runtime.evaluate", {"expression": "document"})
        ls = cdp.send("DOMDebugger.getEventListeners",
                      {"objectId": ob["result"]["objectId"]})["listeners"]
        return sum(1 for x in ls if x["type"] == "click")
    finally:
        cdp.detach()


def test_apply_to_alls_type_list_listens_once(served):  # noqa: F811
    talk = {"name": "talk", "slides": [
        {"layout": "blank", "sid": f"s{i}", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": f"slide {i + 1}"},
            {"k": "text", "x": 6, "y": 40, "w": 60, "text": "a note",
             "style": "body"}]}
        for i in range(2)]}
    url, _ = _example(served, [talk])
    ctx = _ctx(served, 1300, 860)
    errors: list[str] = []
    pg = _open(ctx, url, errors)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckChoose==='function'",
                         timeout=15000)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(1500)
    _press(pg, "#deck-stage .annot-layer .an-item[data-idx='0']")
    before = _doc_clicks(pg)
    for _ in range(3):
        pg.evaluate("window.SemDeckApplyDlg()")
        pg.wait_for_timeout(300)
        assert _shown(pg, "#aa-dlg")
        _press(pg, "#aa-cancel")
        assert not _shown(pg, "#aa-dlg")
    # (it added one each time it was drawn)
    assert _doc_clicks(pg) == before
    # the list opens from its chip and closes on a press in the dialog
    pg.evaluate("window.SemDeckApplyDlg()")
    pg.wait_for_timeout(300)
    _press(pg, "#aa-what .aa-chipbtn")
    assert _shown(pg, "#aa-typemenu")
    _press(pg, "#aa-what .aa-chipbtn")
    assert not _shown(pg, "#aa-typemenu"), "its chip did not close it"
    _press(pg, "#aa-what .aa-chipbtn")
    assert _shown(pg, "#aa-typemenu")
    _press(pg, "#aa-count")
    assert not _shown(pg, "#aa-typemenu"), "a press off it kept it open"
    assert _shown(pg, "#aa-dlg")
    ctx.close()
    assert not errors, errors
