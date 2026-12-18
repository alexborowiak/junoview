"""Presentation tools in a collection, driven in Chromium against the real
app server.

Opt-in like the other *_in_a_browser files: set ``JUNOVIEW_BROWSER_TESTS=1``
(on a machine without Playwright, tests/pwshim stands in). The logic runs
in the ordinary suite (test_presentation_tools_in_a_collection.py).

1. A text box and a shape added on a picked box ride it: they go with it
   when it is dragged and through Arrange, its undo and a reload, and no
   box covers another that nobody put there.
2. Colour, Shape and Animate on a box's bar: the colours are drawn, the
   shape changes, and Play brings each in its own way (typed, pulsing,
   leaving as the next comes) with nothing moved.
3. The Filters' Apply to offers the cells' own notebook sections, and a
   filter set for one reaches its cells only.
4. Make as presentation puts what rides a box onto its slide and a shape
   on its own on a slide of its own; Back finds the canvas as it was.
5. The head's tool row, with Add text and Add a shape in it, stays one
   line beside the name at 1366 x 657.
"""

from __future__ import annotations

import test_collection_canvas_in_a_browser as _cv

browser = _cv.browser
app = _cv.app
_COL = _cv._COL
_click, _collection, _cvq, _drag, _page, _placed, _true = (
    _cv._click, _cv._collection, _cv._cvq, _cv._drag, _cv._page, _cv._placed,
    _cv._true)


def _canvas(app, w=1366, h=657):
    ctx, pg, errs = _page(app, w, h)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(600)
    return ctx, pg, errs, nm


def _items(pg):
    return _cvq(pg, "return cv.model.items.map(i=>({id:i.id,k:i.k,"
                "on:i.on||null,box:i.box||null,anim:i.anim||null,"
                "motion:i.motion||null,out:i.out||0,shape:i.shape||null,"
                "bgc:i.bgc||null,color:i.color||null,md:i.md||null}))")


def _figure(pg):
    return _cvq(pg, "const it=cv.model.items.find(i=>cv.boxes[i.id]&&"
                "cv.boxes[i.id].querySelector('.cb-fig'));return it.id")


def _pick(pg, i):
    """box i in view and picked, as a click on it picks it"""
    _cvq(pg, "SemCollect.show(SemApp.shells[SemApp.active].title,a,"
         "{instant:true,quiet:true});return 1", i)
    pg.wait_for_timeout(300)
    _cvq(pg, "cv.boxes[a].focus({preventScroll:true});cv.pick=a;return 1", i)


def _menu(pg, label):
    assert pg.evaluate(
        "t=>{const m=document.querySelector('.col-menu');if(!m) return false;"
        "const r=[...m.querySelectorAll('.col-menu-row,.col-sw')].find(r=>("
        "r.getAttribute('aria-label')||r.textContent).trim()===t);"
        "if(!r) return false;r.click();return true}", label), label


def _bar(pg, i, word):
    assert _cvq(pg, "const g=cv.boxes[a[0]];const b=[...g.querySelectorAll("
                "'.col-bar .col-btn')].find(x=>x.querySelector('span')"
                ".textContent.trim()===a[1]);if(!b) return false;b.click();"
                "return true", [i, word]), word


def _bad(pg):
    """boxes on show lying on one another that nobody put there: not named
    in `over`, not a box and what rides it, not two riders of one box"""
    t = _true(pg)
    its = {i["id"]: i for i in _items(pg)}
    ok = set()
    grp = {k: (i["on"]["id"] if i["on"] else k) for k, i in its.items()}
    for k, i in its.items():
        for o in ((i["box"] or {}).get("over") or []):
            ok.add(frozenset((k, o)))
    bad = []
    ks = sorted(t)
    for x, a in enumerate(ks):
        for b in ks[x + 1:]:
            A, B = t[a], t[b]
            if not (A["x"] < B["x"] + B["w"] and B["x"] < A["x"] + A["w"]
                    and A["y"] < B["y"] + B["h"] and B["y"] < A["y"] + A["h"]):
                continue
            if grp.get(a) == grp.get(b) or frozenset((a, b)) in ok \
                    or frozenset((grp.get(a), grp.get(b))) in ok:
                continue
            bad.append((a, b))
    return bad


def _settled(pg):
    pg.wait_for_function(
        "()=>{const sh=SemApp.shells[SemApp.active],cv=sh&&sh._cv;"
        "return !!cv&&!cv.stale&&!cv.sT&&!cv.owe&&!cv.placing}",
        timeout=8000)
    pg.wait_for_timeout(300)


def _add_text(pg, words):
    _click(pg, "^Add text$")
    pg.wait_for_timeout(400)
    pg.keyboard.insert_text(words)
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(500)
    return [i for i in _items(pg) if i["k"] == "text"][-1]


def _add_shape(pg, name):
    _click(pg, "^Add a shape$")
    pg.wait_for_timeout(200)
    _menu(pg, name)
    pg.wait_for_timeout(500)
    return [i for i in _items(pg) if i["k"] == "shape"][-1]


def test_what_is_put_on_a_box_rides_it(app):
    ctx, pg, errs, nm = _canvas(app)
    fig = _figure(pg)
    _pick(pg, fig)
    t = _add_text(pg, "The ridge sits **here**")
    assert t["md"] == "The ridge sits **here**"
    assert t["on"] and t["on"]["id"] == fig, t
    _pick(pg, fig)
    s = _add_shape(pg, "Ellipse")
    assert s["shape"] == "ellipse" and s["on"]["id"] == fig, s
    _settled(pg)
    assert _bad(pg) == []
    # its head dragged to clear space right of the columns: they come too
    before = {i["id"]: i["box"] for i in _items(pg)}
    x, y, bx, z = _cvq(pg, "const it=cv.model.items.find(x=>x.id===a);"
                       "const r=cv.boxes[a].querySelector('.cardhead "
                       ".cardtitle').getBoundingClientRect();"
                       "return [r.x+8,r.y+r.height/2,it.box.x,cv.z]", fig)
    clear = max(b["x"] + b["w"] for b in _true(pg).values()) + 40
    _drag(pg, x, y, (clear - bx) * z, 0)
    _settled(pg)
    after = {i["id"]: i["box"] for i in _items(pg)}
    d = [after[fig]["x"] - before[fig]["x"], after[fig]["y"] - before[fig]["y"]]
    assert d[0] > 0
    for k in (t["id"], s["id"]):
        assert [after[k]["x"] - before[k]["x"],
                after[k]["y"] - before[k]["y"]] == d, k
    assert _bad(pg) == []
    # Arrange: the box into its column, and what rides it with it
    _click(pg, "^Arrange$")
    _settled(pg)
    its = {i["id"]: i for i in _items(pg)}
    for k in (t["id"], s["id"]):
        assert its[k]["on"]["id"] == fig
        assert its[k]["box"]["x"] == its[fig]["box"]["x"] + its[k]["on"]["x"]
    assert _bad(pg) == []
    # Ctrl+Z, and a reload: still riding
    _cvq(pg, "cv.view.focus();return 1")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert {i["id"]: i["on"] for i in _items(pg)}[t["id"]]["id"] == fig
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    _cv._loaded(pg)
    pg.wait_for_timeout(600)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    _settled(pg)
    its = {i["id"]: i for i in _items(pg)}
    assert its[t["id"]]["on"]["id"] == fig and its[s["id"]]["on"]["id"] == fig
    assert its[t["id"]]["md"] == "The ridge sits **here**"
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_colour_shape_and_animate_and_play(app):
    ctx, pg, errs, nm = _canvas(app)
    _cvq(pg, "cv.view.focus();cv.pick=null;return 1")
    t = _add_text(pg, "# Part 2")
    assert t["on"] is None and t["box"]          # where you are looking
    _bar(pg, t["id"], "Colour")
    pg.wait_for_timeout(200)
    _menu(pg, "Fill: Cyan")
    _menu(pg, "Words: White")
    pg.keyboard.press("Escape")
    face = _cvq(pg, "const f=cv.boxes[a].querySelector('.col-face');"
                "const c=getComputedStyle(f);return [c.backgroundColor,c.color]",
                t["id"])
    assert face == ["rgb(57, 169, 192)", "rgb(255, 255, 255)"], face
    _cvq(pg, "cv.view.focus();cv.pick=null;return 1")
    s = _add_shape(pg, "Star")
    _bar(pg, s["id"], "Shape")
    pg.wait_for_timeout(200)
    _menu(pg, "Heart")
    pg.wait_for_timeout(300)
    assert [i for i in _items(pg) if i["id"] == s["id"]][0]["shape"] == "heart"
    # Animate: the text box types, the heart pulses, the first box leaves
    _bar(pg, t["id"], "Animate")
    pg.wait_for_timeout(200)
    _menu(pg, "Typewriter")
    pg.keyboard.press("Escape")
    _bar(pg, s["id"], "Animate")
    pg.wait_for_timeout(200)
    _menu(pg, "Pulse")
    pg.keyboard.press("Escape")
    first = _items(pg)[0]["id"]
    _bar(pg, first, "Animate")
    pg.wait_for_timeout(200)
    _menu(pg, "Disappears when the next box appears")
    pg.keyboard.press("Escape")
    its = {i["id"]: i for i in _items(pg)}
    assert its[t["id"]]["anim"] == "type" and its[s["id"]]["motion"] == "pulse"
    assert its[first]["out"] == 1
    _settled(pg)
    pos = _true(pg)
    order = [i["id"] for i in _items(pg)]
    pg.evaluate("n=>SemCollect.play(n,'start')", nm)
    pg.wait_for_timeout(300)
    pg.evaluate("n=>SemCollect.play(n,'next')", nm)
    pg.wait_for_timeout(500)
    assert _cvq(pg, "return cv.boxes[a].classList.contains('col-left')", first)
    seen = {"typing": False, "pulse": False}
    for _ in range(len(order)):
        st = pg.evaluate("n=>SemCollect.play(n,'state')", nm)
        if st["seq"] and st["seq"][-1] == t["id"]:
            seen["typing"] = seen["typing"] or _cvq(
                pg, "return !!cv.boxes[a].querySelector('.an-typing')", t["id"])
        if s["id"] in st["seq"]:
            pg.wait_for_timeout(700)
            seen["pulse"] = seen["pulse"] or _cvq(
                pg, "return cv.boxes[a].classList.contains('an-move-pulse')",
                s["id"])
        pg.evaluate("n=>SemCollect.play(n,'next')", nm)
        pg.wait_for_timeout(250)
    assert seen == {"typing": True, "pulse": True}, seen
    # nothing moved: a box's own buttons are away while it plays, so the box
    # is shorter, where it was and as wide
    def at(boxes):
        return {k: (b["x"], b["y"], b["w"]) for k, b in boxes.items()}
    assert at(_true(pg)) == at(pos)
    pg.evaluate("n=>SemCollect.play(n,'stop')", nm)
    pg.wait_for_timeout(300)
    assert _true(pg) == pos
    assert _cvq(pg, "return Object.keys(cv.boxes).filter(id=>cv.boxes[id]"
                ".classList.contains('col-left')||/an-move-/.test(cv.boxes[id]"
                ".className))") == []
    assert errs == [], errs
    ctx.close()


def test_apply_to_offers_the_cells_own_sections(app):
    ctx, pg, errs, nm = _canvas(app)
    assert pg.evaluate("()=>!!document.getElementById('sec-scope-btn')"
                       ".getClientRects().length")
    pg.evaluate("()=>document.getElementById('sec-scope-btn').click()")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("()=>[...document.querySelectorAll('#sec-scope-menu "
                       ".scope-row .scope-t')].map(r=>r.textContent.trim())")
    # each section with its notebook's name (this collection, of the cells
    # showing, has no notes of its own)
    assert len(rows) >= 3, rows
    assert all(", example_climate_analysis" in r for r in rows), rows
    # pick one section only, and turn Code off there
    pg.evaluate("()=>[...document.querySelectorAll('#sec-scope-menu .ckf-all')]"
                ".find(b=>b.textContent==='Select none').click()")
    pg.wait_for_timeout(200)
    secs = _cvq(pg, "const o={};cv.model.items.forEach(i=>{const c=cv.boxes"
                "[i.id]&&cv.boxes[i.id].querySelector('.card');if(c) o[i.id]="
                "c.dataset.secid});return o")
    target = [v for v in secs.values() if v != "col"][1]
    # the menu's rows are the sections in the reading order (colSecList)
    pg.evaluate("i=>{const r=[...document.querySelectorAll('#sec-scope-menu "
                ".scope-row')];r[i].click()}",
                sorted({v for v in secs.values() if v != "col"},
                       key=list(secs.values()).index).index(target))
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.evaluate("()=>{const m=document.getElementById('sec-scope-menu');"
                "if(m) m.hidden=true}")
    code_js = ("const o={};Object.keys(cv.boxes).forEach(id=>{const w=cv.boxes"
             "[id].querySelector('.card>.codewrap');if(w) o[id]=w.classList"
             ".contains('code-off')});return o")
    hid0 = _cvq(pg, code_js)
    for _ in range(1):                         # Fold (its default), to Off
        pg.evaluate("()=>document.getElementById('tv-code').click()")
        pg.wait_for_timeout(300)
    hid1 = _cvq(pg, code_js)
    changed = [k for k in hid1 if hid1[k] != hid0.get(k)]
    assert changed, "Code off in one section turned off none of its code"
    assert all(secs[k] == target for k in changed), (changed, target)
    assert errs == [], errs
    ctx.close()


def test_make_puts_them_onto_their_slides(app):
    ctx, pg, errs, nm = _canvas(app)
    fig = _figure(pg)
    _pick(pg, fig)
    t = _add_text(pg, "Here")
    _pick(pg, fig)
    s = _add_shape(pg, "Ellipse")
    _cvq(pg, "cv.view.focus();cv.pick=null;return 1")
    z = _add_shape(pg, "Star")
    assert z["on"] is None
    pos = _true(pg)
    ids = [i["id"] for i in _items(pg) if not i["on"]]
    pg.evaluate("([n,ids])=>SemColSlides.make(n,ids,{under:'notes',"
                "title:false})", [nm, ids])
    pg.wait_for_timeout(1500)
    d = pg.evaluate("SemColSlides.deck()")
    figs = [x for x in d["slides"] if x.get("ci") == fig]
    assert len(figs) == 1
    on = {a.get("ci"): a for a in figs[0]["annots"]}
    assert on[t["id"]]["cr"] == "tbox" and on[t["id"]]["text"] == "Here"
    assert on[s["id"]]["cr"] == "shape" and on[s["id"]]["shape"] == "ellipse"
    # each lies on the figure's frame, as it lay on the box
    frame = [a for a in figs[0]["annots"] if a.get("cr") == "cell"][0]
    for a in (on[t["id"]], on[s["id"]]):
        assert frame["x"] - 0.1 <= a["x"] <= frame["x"] + frame["w"]
        assert frame["y"] - 0.1 <= a["y"] <= frame["y"] + frame["h"]
    star = [x for x in d["slides"] if x.get("ci") == z["id"]]
    assert star and star[0]["annots"][0]["shape"] == "star"
    assert not any(x.get("ci") in (t["id"], s["id"]) for x in d["slides"])
    pg.evaluate("SemColSlides.back()")
    pg.wait_for_timeout(1200)
    _settled(pg)
    assert _true(pg) == pos
    assert errs == [], errs
    ctx.close()


def test_the_head_stays_one_line_beside_the_name(app):
    ctx, pg, errs, nm = _canvas(app, 1366, 657)
    got = pg.evaluate(
        "s=>{const h=document.querySelector(s+' .col-head'),t=h.querySelector("
        "'.col-tools'),n=h.querySelector('.tracetab-t');const tops=[...t"
        ".children].filter(c=>c.getClientRects().length).map(c=>Math.round("
        "c.getBoundingClientRect().top));return {rows:new Set(tops).size,"
        "beside:Math.abs(n.getBoundingClientRect().top-t.getBoundingClientRect()"
        ".top)<20,head:Math.round(h.getBoundingClientRect().height),"
        "scroll:document.documentElement.scrollHeight-innerHeight,"
        "doors:[...t.children].filter(c=>c.getClientRects().length).map(c=>"
        "c.textContent.trim())}}", _COL)
    assert got["rows"] == 1 and got["beside"] and got["scroll"] <= 0, got
    assert got["head"] <= 40, got
    assert any("Text" in d for d in got["doors"]), got
    assert any("Shape" in d for d in got["doors"]), got
    assert errs == [], errs
    ctx.close()
