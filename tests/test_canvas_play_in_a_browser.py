"""A canvas collection plays its boxes in, driven in Chromium against the
real app server.

Opt-in like the other *_in_a_browser files: set ``JUNOVIEW_BROWSER_TESTS=1``
(on a machine without Playwright, tests/pwshim stands in). The step and the
normalisers run in the ordinary suite (test_canvas_play.py).

1. Play brings the boxes in one at a time in the reading order (the keys, a
   click on empty canvas, Back, End, Home, Esc), with the deck's own
   entrance, the row turned into the play's, and nothing moved.
2. Follow travels to each box as it comes, and back; an outline row brings
   in every box up to its own; at 1280 x 600 in both themes.
3. Play options are kept, undone and redone, and survive a reload (a
   collection with a `play` once stopped the editor loading); By itself
   plays on alone; leaving the tab ends it.
4. Reduced motion: no entrance, the view jumps, the menu says so.
"""

from __future__ import annotations

import json

import pytest

import test_collection_canvas_in_a_browser as _cv

# the canvas suite's server, browser and helpers, as they are
browser = _cv.browser
app = _cv.app
_COL, _PLOTLY = _cv._COL, _cv._PLOTLY
_boxes, _click, _collection = _cv._boxes, _cv._click, _cv._collection
_loaded, _overlaps, _page, _placed = (_cv._loaded, _cv._overlaps, _cv._page,
                                      _cv._placed)

# what the play shows: the boxes drawn, the row's doors, the readout
_SEEN = (
    "s=>{const v=document.querySelector(s+' .col-view'),"
    "bs=[...document.querySelectorAll(s+' .col-box')].filter(b=>!b.classList"
    ".contains('col-gone')&&!b.classList.contains('col-unplaced')),"
    "row=document.querySelector(s+' .col-tools'),"
    "n=row.querySelector('.col-pk-n'),"
    "shown=[...row.children].filter(c=>c.getClientRects().length);"
    "return {vis:bs.filter(b=>getComputedStyle(b).visibility==='visible')"
    ".map(b=>b.dataset.col),fx:bs.filter(b=>/\\ban-anim-/.test(b.className))"
    ".map(b=>b.className.match(/an-anim-\\w+/)[0]),"
    "doors:shown.map(c=>{const sp=c.querySelector(':scope>span:not(.ct-short)')"
    ";return (c.classList.contains('col-pk-n')?c.textContent:sp?sp.textContent"
    ":c.textContent).trim()}),"
    "mids:new Set(shown.map(c=>{const r=c.getBoundingClientRect();"
    "return Math.round((r.top+r.bottom)/4)})).size,"
    "over:row.scrollWidth-row.clientWidth,readout:n?n.textContent:null,"
    "playing:v.classList.contains('col-playing'),"
    "follow:(row.querySelector('.col-pk-follow')||{getAttribute:()=>null})"
    ".getAttribute('aria-pressed')}}")

# box `id`'s middle against the view's, and how far the view has scrolled
_WHERE = (
    "([s,id])=>{const v=document.querySelector(s+' .col-view'),r=v"
    ".getBoundingClientRect(),b=document.querySelector(s+' .col-box[data-col=\"'"
    "+id+'\"]').getBoundingClientRect();return {dx:(b.left+b.width/2)-(r.left"
    "+r.width/2),dy:(b.top+Math.min(b.height,r.height)/2)-(r.top+r.height/2),"
    "sl:v.scrollLeft,st:v.scrollTop}}")


def _near(w):
    """centred -- or as near as the view can scroll (never below 0)"""
    return ((abs(w["dx"]) < 40 or (w["dx"] < 0 and w["sl"] == 0))
            and (abs(w["dy"]) < 40 or (w["dy"] < 0 and w["st"] == 0)))


def _order(pg):
    return pg.evaluate(
        "s=>{const A=SemApp,sh=A.shells[A.active];"
        "return sh._cv.model.items.map(i=>i.id)}", _COL)


def _play(pg):
    return pg.evaluate(
        "s=>{const A=SemApp,sh=A.shells[A.active];"
        "return JSON.stringify(sh._cv.model.play||null)}", _COL)


def _canvas(app, w=1366, h=657, **kw):
    ctx, pg, errs = _page(app, w, h) if not kw else _page_with(app, w, h, **kw)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(600)
    return ctx, pg, errs, nm


def _page_with(app, w, h, **kw):
    """_page, with the context's media set (a theme, reduced motion)"""
    ctx = app["b"].new_context(viewport={"width": w, "height": h}, **kw)
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    ctx.route("https://cdn.plot.ly/**",
              lambda rt: rt.fulfill(status=200, body=_PLOTLY,
                                    content_type="application/javascript"))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    return ctx, pg, errs


def test_play_brings_the_boxes_in_one_at_a_time(app):
    ctx, pg, errs, nm = _canvas(app)
    order = _order(pg)
    assert len(order) >= 8
    before = _boxes(pg)
    row0 = pg.evaluate(_SEEN, _COL)
    assert "Play" in row0["doors"] and row0["mids"] == 1, row0
    _click(pg, "^Play$")
    pg.wait_for_timeout(80)
    s = pg.evaluate(_SEEN, _COL)
    # the first box, wearing the deck's own Float up while it comes
    assert s["vis"] == order[:1] and s["fx"] == ["an-anim-rise"], s
    pg.wait_for_timeout(700)
    s = pg.evaluate(_SEEN, _COL)
    assert s["fx"] == [] and s["playing"], s
    assert s["readout"] == f"1 of {len(order)}"
    # the row is the play's: the zoom and Fit all stay, the rest stand aside
    for d in ("Fit all", "Back", "Next", "Follow", "Show all", "Stop"):
        assert d in s["doors"], (d, s["doors"])
    for d in ("Arrange", "Play", "Add a note", "Feed"):
        assert d not in s["doors"], (d, s["doors"])
    assert s["mids"] == 1 and s["over"] <= 0, s
    # the keys: on, back, Space (on Next, which has the keyboard: once)
    for _ in range(3):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(400)
    assert pg.evaluate(_SEEN, _COL)["vis"] == order[:4]
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(200)
    assert pg.evaluate(_SEEN, _COL)["vis"] == order[:3]
    pg.keyboard.press(" ")
    pg.wait_for_timeout(500)
    assert pg.evaluate(_SEEN, _COL)["vis"] == order[:4]
    # a click on empty canvas brings in the next; a drag there pans
    spot = pg.evaluate(
        "s=>{const v=document.querySelector(s+' .col-view').getBoundingClientRect();"
        "for(let y=v.bottom-30;y>v.top+20;y-=37) for(let x=v.right-40;x>v.left+20;"
        "x-=41){const t=document.elementFromPoint(x,y);if(t&&(t.classList.contains("
        "'col-space')||t.classList.contains('col-view'))) return [x,y]}return null}",
        _COL)
    assert spot
    pg.mouse.click(*spot)
    pg.wait_for_timeout(500)
    assert pg.evaluate(_SEEN, _COL)["vis"] == order[:5]
    # a box's head pans the canvas while it plays: no box moves, no text
    # is selected
    pg.evaluate("s=>document.querySelector(s+' .col-view').scrollTo(0,0)", _COL)
    pg.wait_for_timeout(200)
    hd = pg.evaluate(
        "([s,id])=>{const h=document.querySelector(s+' .col-box[data-col=\"'+id"
        "+'\"] .cardhead'),r=h.getBoundingClientRect();return [r.left+r.width/2,"
        "r.top+8]}", [_COL, order[0]])
    pg.mouse.move(*hd)
    pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(hd[0] - 10 * i, hd[1] - 8 * i)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert pg.evaluate("String(getSelection())") == ""
    assert pg.evaluate(
        "s=>document.querySelector(s+' .col-view').scrollTop", _COL) > 40
    assert pg.evaluate(_SEEN, _COL)["vis"] == order[:5]
    # End, Home, Esc
    pg.keyboard.press("End")
    pg.wait_for_timeout(200)
    assert len(pg.evaluate(_SEEN, _COL)["vis"]) == len(order)
    pg.keyboard.press("Home")
    pg.wait_for_timeout(200)
    s = pg.evaluate(_SEEN, _COL)
    assert s["vis"] == [] and s["readout"] == f"0 of {len(order)}"
    # nothing moved, nothing on another
    during = _boxes(pg)
    assert [(b["x"], b["y"], b["w"]) for b in during] == \
        [(b["x"], b["y"], b["w"]) for b in before]
    assert _overlaps(during) == 0
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    s = pg.evaluate(_SEEN, _COL)
    assert not s["playing"] and len(s["vis"]) == len(order)
    assert s["doors"] == row0["doors"], (s["doors"], row0["doors"])
    assert _boxes(pg) == before
    # nothing about where it got to is saved
    assert _play(pg) == "null"
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_follow_travels_to_each_box(app, scheme):
    ctx, pg, errs = _page_with(app, 1280, 600)
    pg.evaluate("t=>{localStorage.setItem('plotline-scheme',t)}", scheme)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(600)
    order = _order(pg)
    _click(pg, "^Play$")
    pg.wait_for_timeout(700)
    _click(pg, "^Follow$")
    pg.wait_for_timeout(200)
    assert pg.evaluate(_SEEN, _COL)["follow"] == "true"
    assert json.loads(_play(pg)) == {"follow": 1}
    for k in range(1, 6):
        pg.evaluate("s=>document.querySelector(s+' .col-view').scrollTo(0,0)",
                    _COL)
        pg.wait_for_timeout(150)
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1300)
        w = pg.evaluate(_WHERE, [_COL, order[k]])
        assert _near(w), (k, w)
        assert pg.evaluate(_SEEN, _COL)["vis"] == order[:k + 1]
    # back: the view goes back to the last box showing
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(1300)
    assert _near(pg.evaluate(_WHERE, [_COL, order[4]]))
    # an outline row: every box up to its own, and the view goes there
    pg.evaluate("document.body.classList.add('tocshow')")
    pg.wait_for_timeout(300)
    tgt = order[9]
    pg.evaluate("([s,id])=>document.querySelector(s+' .rail nav a[data-col=\"'"
                "+id+'\"]').click()", [_COL, tgt])
    pg.wait_for_timeout(1400)
    s = pg.evaluate(_SEEN, _COL)
    assert s["vis"] == order[:10] and s["readout"] == f"10 of {len(order)}"
    assert _near(pg.evaluate(_WHERE, [_COL, tgt]))
    # the play's row is one line beside the outline too
    assert s["mids"] == 1 and s["over"] <= 0, s
    assert pg.evaluate("document.documentElement.scrollHeight-innerHeight") <= 0
    assert _overlaps(_boxes(pg)) == 0
    assert errs == [], errs
    ctx.close()


def test_play_options_are_kept_undone_and_reloaded(app):
    ctx, pg, errs, nm = _canvas(app)
    order = _order(pg)
    _click(pg, "^Play options$")
    pg.wait_for_timeout(300)
    m = pg.evaluate(
        "()=>{const m=document.querySelector('.col-pmenu'),r=m.getBoundingClientRect();"
        "return {focus:document.activeElement.textContent.trim(),scroll:m.scrollHeight"
        "-m.clientHeight,bottom:r.bottom,checked:[...m.querySelectorAll("
        "'[aria-checked=\"true\"]')].map(x=>x.textContent.trim())}}")
    assert m["focus"] == "Float up" and m["scroll"] <= 0, m
    assert m["checked"] == ["Float up", "On a click"]
    pg.evaluate(
        "()=>{const r=[...document.querySelectorAll('.col-pmenu .col-menu-row')];"
        "r.find(x=>x.textContent.trim()==='Fade').click();"
        "r.find(x=>x.textContent.trim()==='By itself').click();"
        "const i=document.querySelector('.col-pmenu input');i.value='0.5';"
        "i.dispatchEvent(new Event('change'));"
        "r.find(x=>x.textContent.trim()==='Follow each box').click();}")
    pg.wait_for_timeout(200)
    want = {"fx": "fade", "st": "after", "w": 0.5, "follow": 1}
    assert json.loads(_play(pg)) == want
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.querySelector('.col-pmenu')")
    # each choice was one undo step, and nothing was drawn again
    pg.evaluate("s=>document.querySelector(s+' .col-view').focus()", _COL)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert json.loads(_play(pg)) == {"fx": "fade", "st": "after", "w": 0.5}
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(300)
    assert json.loads(_play(pg)) == want
    # by itself: it plays on alone
    _click(pg, "^Play$")
    pg.wait_for_timeout(80)
    assert pg.evaluate(_SEEN, _COL)["fx"] == ["an-anim-fade"]
    pg.wait_for_timeout(4500)
    got = pg.evaluate("n=>SemCollect.play(n,'state')", nm)
    assert got["on"] and got["n"] >= 3, got
    # leaving the tab ends it, every box back
    pg.evaluate("()=>{const t=[...document.querySelectorAll('.tabbar .tab,"
                "[role=tab]')].find(t=>/climate/i.test(t.textContent));"
                "if(t) t.click()}")
    pg.wait_for_timeout(600)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    pg.wait_for_timeout(800)
    s = pg.evaluate(_SEEN, _COL)
    assert not s["playing"] and len(s["vis"]) == len(order), s
    # a reload: the editor loads (it did not, with a `play` saved) and the
    # collection plays as it was set to
    pg.wait_for_timeout(2500)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    pg.wait_for_timeout(800)
    _placed(pg)
    assert json.loads(_play(pg)) == want
    assert errs == [], errs
    ctx.close()


def test_reduced_motion_appears_and_jumps(app):
    ctx, pg, errs = _page_with(app, 1366, 657, reduced_motion="reduce")
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(600)
    order = _order(pg)
    _click(pg, "^Play options$")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.querySelector('.col-pmenu .col-pm-calm')")
    pg.evaluate("()=>[...document.querySelectorAll('.col-pmenu .col-menu-row')]"
                ".find(x=>x.textContent.trim()==='Follow each box').click()")
    pg.keyboard.press("Escape")
    pg.evaluate("s=>document.querySelector(s+' .col-view').scrollTo(0,0)", _COL)
    _click(pg, "^Play$")
    pg.wait_for_timeout(30)
    assert pg.evaluate(_SEEN, _COL)["fx"] == []
    for k in (1, 2, 3, 4):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(30)
        # no entrance, and the view is there at once
        s = pg.evaluate(_SEEN, _COL)
        assert s["fx"] == [] and s["vis"] == order[:k + 1], (k, s)
        assert _near(pg.evaluate(_WHERE, [_COL, order[k]])), k
    assert errs == [], errs
    ctx.close()
