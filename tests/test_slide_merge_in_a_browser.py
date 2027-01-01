# ruff: noqa: F811
"""Merging one slide from two branches, in a browser.

A file is opened that carries its versions: the version two branches parted
at, one branch's newest and the other's. Driven:

* the entry points: a slide's right-click menus, History's "Merge slides
  from here" and its Pictures rows;
* what the sheet shows: the slides that differ, the slide as each branch has
  it and as it will be, every object that differs, the conflicts side by side;
* taking one thing about an object, an object, every change, the whole slide,
  a slide only the other branch has; keeping what is here;
* what comes with what is taken: its build among this slide's clicks, its
  comment, its links, the reference it cites, its caption's figure;
* nothing else in the file moves, the branch taken from is as it was, Ctrl+Z
  takes the merge back and the place in the history with it;
* a conflict settled once is not asked again, and History draws the merge.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

T0 = 1_790_000_000_000


def _text(oid, x, y, text, **k):
    return {"k": "text", "oid": oid, "x": x, "y": y, "w": 40, "size": 4,
            "text": text, "bg": 0, "color": "#16202b", **k}


def _slide(sid, *annots, **k):
    return {"layout": "blank", "sid": sid, "bg": "#ffffff",
            "annots": list(annots), **k}


PIC = {"k": "image", "oid": "pic", "x": 62, "y": 48, "w": 18, "h": 32,
       "src": SQUARE, "cap": "fig1"}
CAP = _text("cap", 62, 82, "The site", capOf="fig1", w=18, size=2.5)
BOX = {"k": "rect", "oid": "box", "x": 8, "y": 60, "w": 20, "h": 20,
       "color": "#1f5fa8", "fill": 1, "fillc": "#9cc4ee", "lid": "lbox"}
OLD = {"k": "rect", "oid": "old", "x": 34, "y": 62, "w": 10, "h": 10,
       "color": "#333333"}


def _base():
    return [
        _slide("s1",
               _text("title", 8, 6, "Ice loss", size=7, style="title"),
               _text("body", 8, 24, "First point\nSecond point\nThird point",
                     anim={"type": "fade", "order": 0}),
               copy.deepcopy(BOX), copy.deepcopy(OLD), copy.deepcopy(PIC),
               copy.deepcopy(CAP),
               notes="Line one\nLine two\nLine three"),
        _slide("s2", _text("m1", 8, 10, "Methods")),
        _slide("s3", _text("r1", 8, 10, "Spare slide")),
        _slide("s4", _text("e1", 8, 10, "The end")),
    ]


def _mine():
    d = _base()
    a = {x["oid"]: x for x in d[0]["annots"]}
    a["title"]["text"] = "Ice loss since 1990"          # both
    a["body"]["text"] = "First point, made here\nSecond point\nThird point"
    a["box"]["fillc"] = "#f0a848"                        # both
    a["box"]["x"] = 10                                   # here only
    d[0]["annots"] = [x for x in d[0]["annots"] if x["oid"] != "old"]
    d[0]["notes"] = "Line one, changed here\nLine two\nLine three"
    d[3]["annots"][0]["text"] = "The end, here"          # here only
    return d


def _theirs():
    d = _base()
    s = d[0]
    a = {x["oid"]: x for x in s["annots"]}
    a["title"]["text"] = "Ice loss, faster now"          # both
    a["body"]["text"] = "First point\nSecond point\nThird point, made there"
    a["body"]["size"] = 5                                # there only
    a["box"]["fillc"] = "#46a892"                        # both
    a["pic"]["x"] = 70                                   # there only
    a["old"]["color"] = "#e5484d"                        # deleted here
    new = _text("new", 34, 40, "As [@smith2020] found", size=3,
                anim={"type": "fade", "order": 0},
                lnk=[{"of": "lbox", "k": "x"}])
    late = _text("late", 34, 52, "Last of all", size=3,
                 anim={"type": "fade", "order": 1})
    s["annots"] = s["annots"][:2] + [new] + s["annots"][2:] + [late]
    s["comments"] = [{"id": "c1", "text": "Is this the right paper?",
                      "t": T0, "oid": "new"}]
    s["notes"] = "Line one\nLine two\nLine three, changed there"
    s["trans"] = "fade"
    d[1]["annots"][0]["text"] = "Methods, rewritten"     # there only
    del d[2]                                             # s3 deleted there
    d.insert(2, _slide("s9", _text("n1", 8, 10, "A new slide there"),
                       notes="Say this"))
    return d


BIB = {"smith2020": {"type": "article", "author": "Smith, A.",
                     "year": "2020", "title": "Ice"}}


def _file(base=None, mine=None, theirs=None):
    base = {"name": "trial", "slides": base or _base()}
    mine = {"name": "trial", "slides": mine or _mine()}
    theirs = {"name": "trial", "slides": theirs or _theirs(), "bib": BIB}
    pool, vers = [], []

    def add(o):
        pool.append(o)
        return len(pool) - 1

    for vid, d, e in (
            ("vbase", base, {"why": "saved"}),
            ("vmine", mine, {"why": "saved", "p": "vbase"}),
            ("vtheirs", theirs, {"why": "saved", "p": "vbase",
                                 "br": "Short version"})):
        deck = dict(d)
        slides = deck.pop("slides")
        deck["slides"] = 0
        vers.append({"e": {"id": vid, "at": T0 + len(vers) * 1000,
                           "n": len(slides), **e},
                     "d": add(deck), "s": [add(s) for s in slides]})
    return json.dumps({"junoview": 1, "presentations": [mine], "history": {
        "trial": {"v": 1, "head": "vmine", "br": "", "versions": vers,
                 "pool": pool, "big": {}}}})


def _shot(pg, name):
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"merge-{name}.png"))


@pytest.fixture()
def pg(open_deck):
    page = open_deck([{"layout": "blank", "sid": "q", "annots": [PIC]}])
    page.set_viewport_size({"width": 1300, "height": 820})
    page.evaluate("([t])=>{window.SemDeckImport(t,false,'replace')}",
                  [_file()])
    page.wait_for_function("SemApp.deckPres().slides.length===4")
    page.wait_for_timeout(1200)
    return page


def _load(page, text):
    page.evaluate("([t])=>{window.SemDeckImport(t,false,'replace')}", [text])
    page.wait_for_function("SemApp.deckPres().slides.length===4")
    page.wait_for_timeout(1200)


def _gone(name):
    """the placeholder a file writes where it did not keep a picture"""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var hfGoneB64='';" + lift_fn(src, "hfGoneBody")
                     + lift_fn(src, "hfGone")
                     + f"console.log(hfGone({json.dumps(name)}));",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    return r.stdout.strip().splitlines()[-1]


def _open_menu(pg, at=0):
    """the sheet, from the thumbnail's own menu"""
    pg.evaluate("""(i)=>{const r=document.querySelector(
      '#film-list .film-row[data-idx="'+i+'"]').getBoundingClientRect();
      document.querySelector('#film-list .film-row[data-idx="'+i+'"]')
        .dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
          cancelable:true,clientX:r.left+20,clientY:r.top+10}));}""", at)
    pg.wait_for_selector("#film-menu")
    assert pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '#film-menu button')].find(x=>x.textContent.includes(
      'Merge from another branch'));if(!b||b.offsetParent===null) return 0;
      b.click();return 1;}""")
    pg.wait_for_selector("#deck-merge .mg-sl")
    pg.wait_for_timeout(500)


def _rows(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-merge .mg-row')].map(r=>({id:r.dataset.id,
        obj:r.closest('.mg-obj').dataset.key,
        head:r.closest('.mg-obj').querySelector('.mg-objt').textContent.trim(),
        what:r.querySelector('.mg-what').textContent,
        st:r.querySelector('.mg-st').textContent,
        cards:r.querySelectorAll('.mg-card').length}))""")


def _pick(pg, rid, v):
    assert pg.evaluate("""([id,v])=>{const r=document.querySelector(
      '#deck-merge .mg-row[data-id="'+id+'"]');
      const b=r&&r.querySelector('[data-v="'+v+'"]');
      if(!b) return 0;b.click();return 1;}""", [rid, v]), (rid, v)
    pg.wait_for_timeout(250)


def _press(pg, text):
    assert pg.evaluate("""t=>{const b=[...document.querySelectorAll(
      '#deck-merge button')].find(x=>x.textContent.includes(t)
        &&x.offsetParent!==null&&!x.disabled);if(!b) return 0;b.click();
      return 1;}""", text), text
    pg.wait_for_timeout(300)


def _merge(pg):
    assert not pg.evaluate("document.querySelector('#mg-go').disabled")
    pg.evaluate("document.querySelector('#mg-go').click()")
    pg.wait_for_function(
        "!/Merging/.test(document.querySelector('#mg-say').textContent)"
        "&&/from|Kept/.test(document.querySelector('#mg-say').textContent)",
        timeout=20000)
    pg.wait_for_timeout(700)


def _say(pg):
    return pg.evaluate("document.querySelector('#mg-say').textContent")


def _pres(pg):
    return pg.evaluate("JSON.parse(JSON.stringify(SemApp.deckPres()))")


def _slide_of(d, sid):
    return next((s for s in d["slides"] if s.get("sid") == sid), None)


def _by(s):
    return {a["oid"]: a for a in s["annots"]}


def _index(pg):
    return pg.evaluate("""()=>window.SemDeckVersions.index(
      window.SemDeckVersions.key('trial'))""")


def _slide_btn(pg, sid):
    pg.evaluate("""s=>document.querySelector('#mg-rail .mg-sl[data-sid="'
      +s+'"]').click()""", sid)
    pg.wait_for_timeout(450)


def test_what_is_different_is_said_object_by_object(pg):
    _open_menu(pg)
    _shot(pg, "open")
    rail = pg.evaluate("""()=>[...document.querySelectorAll('#mg-rail .mg-sl')]
      .map(b=>[b.dataset.sid,b.querySelector('.mg-slw').textContent])""")
    assert dict(rail) == {
        "s1": "Changed on both", "s2": "Changed on Short version",
        "s3": "Deleted on Short version", "s4": "Changed here only",
        "s9": "Only on Short version"}
    # in this branch's order, the new one after the slide it follows there
    assert [r[0] for r in rail] == ["s1", "s2", "s9", "s3", "s4"]
    rows = _rows(pg)
    by = {}
    for r in rows:
        by.setdefault(r["obj"], []).append(r)
    # the conflicts come first
    assert by["title"][0]["cards"] == 2
    assert by["title"][0]["st"] == "Changed on both branches"
    assert [(r["what"].split()[0], r["st"]) for r in by["body"]] == [
        ("Words", "Changed here only"), ("Words", "Changed on Short version"),
        ("Look", "Changed on Short version")]
    assert "text size" in by["body"][2]["what"]
    assert {(r["what"], r["st"]) for r in by["box"]} == {
        ("Place and size moved", "Changed here only"),
        ("Look fill amber → green", "Changed on both branches")} or \
        any(r["cards"] == 2 for r in by["box"])
    assert by["pic"][0]["what"] == "Place and size moved"
    assert by["old"][0]["st"] == "Deleted here, changed on Short version"
    assert by["new"][0]["st"] == "Only on Short version"
    assert {r["what"] for r in by["slide"]} >= {
        "Transition and timing transition", "Comments 1 comment"}
    assert sum(r["what"].startswith("Speaker notes") for r in by["slide"]) == 2
    # three frames, each a drawing of the slide
    fr = pg.evaluate("""()=>[...document.querySelectorAll('.mg-fr')].map(f=>({
      cap:f.querySelector('.mg-cap').textContent,
      items:f.querySelectorAll('.an-item').length,
      w:f.querySelector('.mg-page').clientWidth,
      h:f.querySelector('.mg-page').clientHeight}))""")
    assert [f["cap"] for f in fr] == ["This branch, main", "Short version",
                                      "After merging"]
    assert [f["items"] for f in fr] == [5, 8, 5]
    assert all(abs(f["w"] / f["h"] - 16 / 9) < 0.06 for f in fr), fr
    # nothing is taken until something is chosen
    assert pg.evaluate("document.querySelector('#mg-go').disabled")


def test_one_thing_about_an_object_and_nothing_else(pg):
    before = _pres(pg)
    _open_menu(pg)
    rows = {(r["obj"], r["what"].split()[0], r["st"]): r["id"]
            for r in _rows(pg)}
    # the words there, and where the picture is there; nothing else
    _pick(pg, rows[("body", "Words", "Changed on Short version")], "take")
    _pick(pg, rows[("pic", "Place", "Changed on Short version")], "take")
    assert _say(pg).startswith("2 changes taken. 3 conflicts left")
    _shot(pg, "two-taken")
    # the last frame shows it before anything is merged
    after = pg.evaluate("""()=>document.querySelector('.mg-after')
      .textContent""")
    assert "Third point, made there" in after and "First point, made here" in after
    assert _pres(pg)["slides"] == before["slides"]
    _merge(pg)
    assert "Took 2 changes into slide 1 from Short version" == _say(pg)
    now = _pres(pg)
    a = _by(now["slides"][0])
    assert a["body"]["text"] == \
        "First point, made here\nSecond point\nThird point, made there"
    assert a["body"]["size"] == 4 and a["pic"]["x"] == 70 and a["pic"]["y"] == 48
    b0 = _by(before["slides"][0])
    for k in ("title", "box", "cap"):
        assert a[k] == b0[k], k
    assert "new" not in a and "late" not in a
    assert now["slides"][0]["notes"] == before["slides"][0]["notes"]
    assert now["slides"][1:] == before["slides"][1:]
    # what was taken is not different any more
    left = {(r["obj"], r["what"].split()[0]) for r in _rows(pg)}
    assert ("pic", "Place") not in left
    # the sheet's own Undo, and Ctrl+Z in the editor
    _press(pg, "Undo")
    pg.wait_for_timeout(700)
    assert _by(_pres(pg)["slides"][0])["pic"]["x"] == 62
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(700)
    assert _by(_pres(pg)["slides"][0])["pic"]["x"] == 70
    pg.click("#mg-close")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#dc-undo').click()")
    pg.wait_for_timeout(700)
    assert _pres(pg)["slides"] == before["slides"]


def test_an_object_comes_with_what_holds_on_to_it(pg):
    _open_menu(pg)
    ids = {r["obj"]: r["id"] for r in _rows(pg)}
    _pick(pg, ids["new"], "take")
    _pick(pg, ids["late"], "take")
    _pick(pg, "old/back", "take")          # deleted here, changed there
    _merge(pg)
    d = _pres(pg)
    s = d["slides"][0]
    a = _by(s)
    # where it stands among the objects there
    assert [x["oid"] for x in s["annots"]] == [
        "title", "body", "new", "box", "old", "pic", "cap", "late"]
    # its build: on the click it shared with the points there, and the last
    # of all after the points' click
    assert a["new"]["anim"]["order"] == a["body"]["anim"]["order"]
    assert a["late"]["anim"]["order"] > a["body"]["anim"]["order"]
    # its link, its comment and the reference it cites
    assert a["new"]["lnk"] == [{"of": "lbox", "k": "x"}]
    assert a["box"]["lid"] == "lbox"
    assert [c["text"] for c in s["comments"]] == ["Is this the right paper?"]
    assert s["comments"][0]["oid"] == "new"
    assert d["bib"]["smith2020"]["title"] == "Ice"
    assert a["old"]["color"] == "#e5484d"
    # following a link is not a move: the two stay where they were
    assert a["new"]["x"] == 34 and a["box"]["x"] == 10


def test_both_passages_a_conflict_settled_and_not_asked_again(pg):
    _open_menu(pg)
    rows = _rows(pg)
    title = next(r["id"] for r in rows if r["obj"] == "title")
    look = next(r["id"] for r in rows if r["obj"] == "box" and r["cards"] == 2)
    _pick(pg, title, "both")
    _pick(pg, look, "keep")
    # only what both branches changed
    pg.evaluate("document.querySelector('#mg-only').click()")
    pg.wait_for_timeout(250)
    assert len(_rows(pg)) == 3
    _shot(pg, "conflicts")
    _merge(pg)
    a = _by(_pres(pg)["slides"][0])
    assert a["title"]["text"] == "Ice loss since 1990\nIce loss, faster now"
    assert a["box"]["fillc"] == "#f0a848"
    st = {(r["obj"], r["what"].split()[0]): r["st"] for r in _rows(pg)}
    # kept here: this branch's own from now on, no conflict
    assert st[("box", "Look")] == "Changed here only"
    assert st[("title", "Words")] == "Changed here only"
    # the version the merge made says where from, and the other is as it was
    ix = _index(pg)["ix"]
    made = ix[-1]
    assert made["why"] == "merged slide 1 from Short version"
    assert made["mg"] == [{"v": "vtheirs", "s": "s1"}]
    was = pg.evaluate("""()=>window.SemDeckVersions.text(
      window.SemDeckVersions.key('trial'),'vtheirs')""")
    assert json.loads(was)["slides"][0]["annots"][0]["text"] == \
        "Ice loss, faster now"
    # History draws the merge and stands on the version it made
    pg.click("#mg-close")
    pg.evaluate("document.querySelector('#hm-history').click()")
    pg.wait_for_selector("#deck-history .dh-snap.head")
    pg.wait_for_timeout(700)
    _shot(pg, "graph")
    assert pg.evaluate("""()=>document.querySelectorAll(
      '#deck-history .dh-gsvg [stroke-dasharray]').length""") >= 2
    assert "merged slide 1" in pg.evaluate(
        "document.querySelector('#deck-history .dh-snap.head').textContent")
    pg.click("#dh-close")
    # Ctrl+Z goes back to the version before it as well
    head = _index(pg)["ptr"]["h"]
    pg.evaluate("document.querySelector('#dc-undo').click()")
    pg.wait_for_timeout(900)
    assert _index(pg)["ptr"]["h"] != head


def test_the_whole_slide_every_change_and_slides_of_one_side(pg):
    before = _pres(pg)
    _open_menu(pg)
    _press(pg, "Take the whole slide")
    assert "The whole slide from Short version" == _say(pg)
    _merge(pg)
    s = _pres(pg)["slides"][0]
    a = _by(s)
    assert [x["oid"] for x in s["annots"]] == [
        "title", "body", "new", "box", "old", "pic", "cap", "late"]
    assert a["title"]["text"] == "Ice loss, faster now"
    assert s["trans"] == "fade" and s["sid"] == "s1"
    assert s["notes"].endswith("changed there")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(700)
    assert _pres(pg)["slides"] == before["slides"]
    # every change that only the other made: no conflict, nothing undone
    _press(pg, "Take every change from Short version")
    _merge(pg)
    s = _pres(pg)["slides"][0]
    a = _by(s)
    assert a["title"]["text"] == "Ice loss since 1990"
    assert a["box"]["x"] == 10 and a["box"]["fillc"] == "#f0a848"
    assert a["body"]["size"] == 5 and "old" not in a
    assert s["notes"] == \
        "Line one, changed here\nLine two\nLine three, changed there"
    # a slide only the other has goes where it stands there
    _slide_btn(pg, "s9")
    _press(pg, "Put this slide in")
    _merge(pg)
    d = _pres(pg)
    assert [x["sid"] for x in d["slides"]] == ["s1", "s2", "s9", "s3", "s4"]
    assert _slide_of(d, "s9")["notes"] == "Say this"
    # one deleted there
    _slide_btn(pg, "s3")
    _press(pg, "Delete this slide here too")
    pg.evaluate("document.querySelector('#mg-go').click()")
    pg.wait_for_timeout(1500)
    assert [x["sid"] for x in _pres(pg)["slides"]] == ["s1", "s2", "s9", "s4"]


def test_the_doors_and_a_press_on_an_object(pg):
    # History, on a version of the other branch
    pg.evaluate("document.querySelector('#hm-history').click()")
    pg.wait_for_function("""()=>{const b=[...document.querySelectorAll(
      '#deck-history .dh-snap')].find(x=>x.textContent.includes(
      'Short version'));if(!b) return false;
      document.querySelectorAll('#dh-body>*').forEach(e=>e.dataset.was=1);
      b.click();return true;}""")
    # (the newest version is shown first, until this one is read)
    pg.wait_for_selector("#dh-body>:not([data-was]) .dh-mergefrom")
    _shot(pg, "history-door")
    pg.evaluate("""()=>[...document.querySelectorAll('#deck-history .dh-tab')]
      .find(b=>b.textContent==='Pictures').click()""")
    pg.wait_for_selector("#deck-history .dh-merge")
    _shot(pg, "history-pictures")
    pg.evaluate("document.querySelector('#deck-history .dh-merge').click()")
    pg.wait_for_selector("#deck-merge .mg-obj")
    assert not pg.evaluate("!!document.querySelector('#deck-history')")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.querySelector('#deck-merge')")
    # the page's own right-click menu
    xy = pg.evaluate("""()=>{const r=document.querySelector('.annot-layer')
      .getBoundingClientRect();return [r.x+r.width*.93,r.y+r.height*.1]}""")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(400)
    assert pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '.sh-menu button')].find(x=>x.textContent.includes(
      'Merge from another branch'));if(!b) return 0;b.click();return 1;}""")
    pg.wait_for_selector("#deck-merge .mg-obj")
    pg.wait_for_timeout(500)
    # a press on the picture in a frame goes to the picture's block
    xy = pg.evaluate("""()=>{const r=document.querySelector(
      '.mg-theirs .an-image').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}""")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    assert pg.evaluate("""()=>document.activeElement.closest('.mg-obj')
      .dataset.key""") == "pic"
    assert pg.evaluate("""()=>document.querySelectorAll('.mg-frames .mg-hi')
      .length""") == 3
    _shot(pg, "object")
    # a version of this same branch can be taken from as well
    pg.evaluate("""()=>{const s=document.querySelector('#mg-from');
      s.value='vbase';s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    pg.wait_for_function(
        "document.querySelector('.mg-theirs .mg-cap')"
        "&&document.querySelector('.mg-theirs .mg-cap').textContent"
        "!=='Short version'")
    pg.wait_for_timeout(500)
    sts = {r["st"] for r in _rows(pg)}
    assert sts <= {"Changed here only", "Deleted here"}, sts
    _pick(pg, "old/back", "take")
    _merge(pg)
    assert "old" in _by(_pres(pg)["slides"][0])


def test_it_fits_and_reads_at_1100_and_in_the_light_theme(pg):
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 720})
        _open_menu(pg)
        wide = pg.evaluate("""()=>{const o=document.querySelector('#deck-merge');
          const r=o.getBoundingClientRect();
          return {in:r.left>=0&&r.right<=innerWidth,
            list:document.querySelector('.mg-body').scrollWidth
              <=document.querySelector('.mg-body').clientWidth+1,
            cut:[...document.querySelectorAll('.mg-rowh')].filter(x=>
              x.scrollWidth>x.clientWidth+1).length,
            tools:document.querySelector('#mg-tools').clientHeight,
            frames:document.querySelector('#mg-frames').clientHeight}}""")
        assert wide["in"] and wide["list"] and not wide["cut"], (w, wide)
        assert wide["frames"] < 300
        _shot(pg, f"w{w}")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
    pg.evaluate("window.SemTheme.applyScheme('light')")
    _open_menu(pg)
    _shot(pg, "light")
    pg.keyboard.press("Escape")


def _m(pg, base, mine, theirs, pick, sid="s1", more=None):
    """one merge of three decks with no screen"""
    def deck(slides, which):
        d = {"name": "d", "slides": slides}
        d.update((more or {}).get(which, {}))
        return d
    return pg.evaluate("([v,sid,p])=>window.SemDeckMerge.merge(v,sid,p)", [
        {"base": deck(base, "base") if base is not None else None,
         "mine": deck(mine, "mine"), "theirs": deck(theirs, "theirs")},
        sid, pick])


def test_what_a_merge_makes(pg):
    """the pieces, one at a time, with no screen"""
    def one(*a, **k):
        return [_slide("s1", *a, **k)]
    A = _text("a", 10, 10, "One")
    B = _text("b", 10, 30, "Two")
    LINE = {"k": "arrow", "oid": "ln", "x1": 1, "y1": 1, "x2": 2, "y2": 2,
            "c1": {"i": 0}, "c2": {"i": 1}, "color": "#333333"}

    # a tied line is the same line though its object's number moved, and,
    # taken, it finds its object by what the object is
    got = _m(pg, one(A, B, LINE), one(B, {**LINE, "c1": {"i": 2},
                                          "c2": {"i": 0}}, A),
             one(A, B, LINE), {})
    assert [r["id"] for r in got["rows"]] == ["slide/order"]
    t = one(_text("n", 50, 50, "New"), A, B,
            {**LINE, "oid": "l2", "c1": {"i": 0}, "c2": {"i": 2}})
    got = _m(pg, one(A, B), one(B, A), t, "theirs")
    s = got["slide"]
    names = [x["oid"] for x in s["annots"]]
    ln = s["annots"][names.index("l2")]
    assert s["annots"][ln["c1"]["i"]]["oid"] == "n"
    assert s["annots"][ln["c2"]["i"]]["oid"] == "b"
    # taken without the object it was tied to, the end is let go
    got = _m(pg, one(A, B), one(B, A), t, {"l2/add": "take"})
    ln = next(x for x in got["slide"]["annots"] if x["oid"] == "l2")
    assert "c1" not in ln and ln["c2"]["i"] == 0

    # objects with no names in an older version are paired by what they are
    def bare(*xs):
        return one(*[{k: v for k, v in x.items() if k != "oid"} for x in xs])
    got = _m(pg, bare(A, B), one({**A, "x": 20}, B),
             one({**A, "oid": "z1"}, {**B, "oid": "z2", "text": "Two, there"}),
             "theirs")
    assert [(r["id"], r["st"]) for r in got["rows"]] == [
        ("a/place/mine", "mine"), ("b/words/0", "theirs")]
    assert [(x["oid"], x["text"], x["x"]) for x in got["slide"]["annots"]] == [
        ("a", "One", 20), ("b", "Two, there", 10)]

    # a group: what is taken joins its fellows, or makes a group of its own
    g = {"grp": 3}
    got = _m(pg, one({**A, **g}, {**B, **g}), one({**A, "grp": 7},
                                                  {**B, "grp": 7}),
             one({**A, **g}, {**B, **g}, _text("c", 1, 1, "Three", **g),
                 _text("d", 1, 1, "Four", grp=9), _text("e", 2, 2, "Five",
                                                        grp=9)), "theirs")
    grp = {x["oid"]: x.get("grp") for x in got["slide"]["annots"]}
    assert grp["a"] == grp["b"] == grp["c"] == 7
    assert grp["d"] == grp["e"] != 7 and grp["d"]

    # a caption taken finds its figure, which had none here
    fig = {"k": "image", "oid": "f", "x": 5, "y": 5, "w": 9, "h": 9,
           "src": SQUARE}
    got = _m(pg, one(fig), one({**fig, "x": 9}),
             one({**fig, "cap": "q1"}, _text("k", 5, 15, "Cap", capOf="q1")),
             {"k/add": "take"})
    by = _by(got["slide"])
    assert by["f"]["cap"] == "q1" and by["f"]["x"] == 9

    # a table's cells one by one, where its shape is the same
    tb = {"k": "table", "oid": "t", "x": 1, "y": 1, "w": 50,
          "rows": [["a", "b"], ["c", "d"]], "size": 2}
    got = _m(pg, one(tb), one({**tb, "rows": [["A", "b"], ["c", "here"]]}),
             one({**tb, "rows": [["a", "B"], ["c", "there"]]}), "theirs")
    assert {(r["st"], r["say"]) for r in got["rows"]} == {
        ("theirs", "1 cell"), ("mine", "1 cell"),
        ("both", "row 2, column 2")}
    assert got["slide"]["annots"][0]["rows"] == [["A", "B"], ["c", "here"]]

    # builds: after the click it followed there, though this slide has more
    an = lambda n: {"anim": {"type": "fade", "order": n}}   # noqa: E731
    got = _m(pg, one({**A, **an(0)}, {**B, **an(1)}),
             one({**A, **an(0)}, _text("x", 1, 1, "Here", **an(1)),
                 {**B, **an(2)}),
             one({**A, **an(0)}, _text("y", 1, 1, "There", **an(1)),
                 {**B, **an(2)}), "theirs")
    order = sorted(got["slide"]["annots"], key=lambda x: x["anim"]["order"])
    assert [x["oid"] for x in order] == ["a", "y", "x", "b"]
    assert len({x["anim"]["order"] for x in order}) == 4

    # a build put before another on one side moves its number, and nothing
    # is called changed but what was; a motion path keeps its place too
    way = {"paths": [{"at": 1, "k": "line", "pts": [[0, 0], [20, 0]]}]}
    far = {"paths": [{"at": 2, "k": "line", "pts": [[0, 0], [20, 0]]}]}
    got = _m(pg, one({**A, **an(0), **way}, {**B, **an(1)}),
             one(_text("x", 1, 1, "Here", **an(0)),
                 {**A, **an(1), **far}, {**B, **an(2)}),
             one({**A, **an(0), **way}, {**B, **an(1)},
                 _text("y", 1, 1, "There", **an(2))), "theirs")
    assert [r["id"] for r in got["rows"]] == ["y/add"]
    order = sorted(got["slide"]["annots"], key=lambda x: x["anim"]["order"])
    assert [x["oid"] for x in order] == ["x", "a", "b", "y"]
    assert _by(got["slide"])["a"]["paths"][0]["at"] == 2

    # one property on each side of one look is no conflict
    got = _m(pg, one(A), one({**A, "color": "#e5484d"}),
             one({**A, "size": 6, "color": "#16202b"}), "theirs")
    assert [r["st"] for r in got["rows"]] == ["theirs", "mine"]
    a = got["slide"]["annots"][0]
    assert a["color"] == "#e5484d" and a["size"] == 6

    # with no version in common everything that differs is offered, and
    # nothing is called a conflict
    got = _m(pg, None, one(A, B), one({**A, "x": 40}), {"a/place/diff": "take",
                                                        "b/del": "take"})
    assert {r["st"] for r in got["rows"]} == {"diff"}
    assert [(x["oid"], x["x"]) for x in got["slide"]["annots"]] == [("a", 40)]


def test_group_names_and_comments_are_taken_as_they_are_there(pg):
    def one(meta, cms, **k):
        return [_slide("s1", _text("a", 10, 10, "One", **k),
                       _text("b", 10, 30, "Two", **k),
                       grpmeta=meta, comments=cms)]
    asked = {"id": "c1", "t": T0, "text": "Is it so?", "oid": "a"}
    base = one({"3": {"name": "Pair"}}, [asked, {"id": "c2", "t": T0,
                                                 "text": "Old"}], grp=3)
    # the group has another number here, and one of its own was made
    mine = one({"7": {"name": "Pair"}, "3": {"name": "Mine"}},
               [asked, {"id": "c2", "t": T0, "text": "Old"}], grp=7)
    mine[0]["annots"] += [_text("x", 1, 1, "X", grp=3),
                          _text("y", 2, 2, "Y", grp=3)]
    theirs = one({"3": {"name": "Both", "color": "#a07be0"}},
                 [{**asked, "done": 1, "re": [{"t": T0 + 5, "text": "Yes"}]}],
                 grp=3)
    got = _m(pg, base, mine, theirs, "theirs")
    rows = {r["id"]: r for r in got["rows"]}
    assert (rows["slide/groups/theirs"]["say"],
            rows["slide/groups/theirs"]["a"],
            rows["slide/groups/theirs"]["t"]) == (
        "names and colours", "Pair", "Both")
    assert rows["slide/comments"]["say"] == ("1 answered, 1 marked done, "
                                             "1 deleted")
    s = got["slide"]
    assert s["grpmeta"] == {"7": {"name": "Both", "color": "#a07be0"},
                            "3": {"name": "Mine"}}
    assert [(c["id"], c.get("done"), [r["text"] for r in c.get("re", [])])
            for c in s["comments"]] == [("c1", 1, ["Yes"])]
    # left as they are here
    s = _m(pg, base, mine, theirs, {})["slide"]
    assert s["grpmeta"] == mine[0]["grpmeta"] and len(s["comments"]) == 2
    assert not s["comments"][0].get("done")


def test_a_slide_with_nothing_to_take_is_not_called_changed(open_deck):
    """its clicks numbered another way, which is no change to a reader"""
    def deck(there):
        d = _base()
        d[1]["annots"] = [
            _text("m1", 8, 10, "Methods", anim={"type": "fade", "order": 0}),
            _text("m2", 8, 30, "More", anim={"type": "fade",
                                             "order": 3 if there else 1})]
        if there:
            d[3]["annots"][0]["text"] = "The end, there"
        return d
    pg = open_deck([{"layout": "blank", "sid": "q", "annots": [PIC]}])
    _load(pg, _file(deck(0), deck(0), deck(1)))
    pg.evaluate("()=>SemDeckMerge.open({at:3})")
    pg.wait_for_selector(".mg-sl")
    pg.wait_for_timeout(400)
    assert pg.evaluate("""()=>[...document.querySelectorAll('.mg-sl')]
      .map(b=>b.dataset.sid+' '+b.querySelector('.mg-slw').textContent)"""
                       ) == ["s4 Changed on Short version"]
    # Ctrl+S saves from here, and the sheet stays
    pg.evaluate("""()=>{document.addEventListener('keydown',e=>{
      window.__s=[e.key,e.defaultPrevented]},{once:true})}""")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(300)
    assert pg.evaluate("()=>window.__s")[0] == "s"
    assert pg.evaluate("()=>!!document.getElementById('deck-merge')")


def test_what_a_slide_needs_of_its_deck_comes_along(pg):
    A = _text("a", 10, 10, "One")

    def one(*a, **k):
        return [_slide("s1", *a, **k)]
    M1 = {"name": "Ours", "bg": "#111111"}
    look = {"masters": {"m1": M1}}
    # the same master, changed there: this deck's own is worn
    got = _m(pg, one(A, mast="m1"), one(A, mast="m1"),
             one({**A, "x": 30}, mast="m1"), {"whole": 1},
             more={"base": look, "mine": look, "theirs": {"masters": {
                 "m1": {"name": "Ours", "bg": "#ff0000"}}}})
    assert got["slide"]["mast"] == "m1"
    assert got["deck"]["masters"] == {"m1": M1}
    # one made on each branch under one id is two
    got = _m(pg, one(A), one(A), one({**A, "x": 30}, mast="m1"), "theirs",
             more={"mine": look, "theirs": {"masters": {
                 "m1": {"name": "Theirs", "bg": "#00ff00"}}}})
    assert got["slide"]["mast"] == "m2"
    assert got["deck"]["masters"]["m1"] == M1
    assert got["deck"]["masters"]["m2"]["name"] == "Theirs"
    # a colour by name, a type, a script and a set of clones, where they are
    # not here
    got = _m(pg, one(A), one(A), one({
        **A, "color": "@brandy", "style": "x-quote", "cmp": "c1", "ci": 0,
        "cinst": "i1", "link": {"to": "script", "id": "sc1"}}), "theirs",
        more={"theirs": {
            "tokens": {"c": {"brandy": "#aa5500"}},
            "types": [{"id": "x-quote", "label": "Quoted", "size": 4}],
            "scripts": [{"id": "sc1", "name": "go.py", "text": "1"}],
            "components": {"c1": {"name": "Set", "w": 1, "h": 1,
                                  "items": [{"k": "text"}]}}}})
    d = got["deck"]
    assert d["tokens"]["c"]["brandy"] == "#aa5500"
    assert d["types"][0]["id"] == "x-quote"
    assert d["scripts"][0]["name"] == "go.py" and "c1" in d["components"]
    # a link to an object of another slide, found there by its name
    far = _slide("s2", {**BOX, "oid": "far", "lid": "lf"})
    near = {**A, "lnk": [{"of": "lf", "k": "w"}, {"of": "gone", "k": "h"}]}
    plain = _slide("s2", {k: v for k, v in far["annots"][0].items()
                          if k != "lid"})
    got = _m(pg, one(A) + [plain], one(A) + [plain], one(near) + [far],
             "theirs")
    assert got["slide"]["annots"][0]["lnk"] == [{"of": "lf", "k": "w"}]
    assert got["deck"]["slides"][1]["annots"][0]["lid"] == "lf"


def test_every_branch_is_kept_and_where_branches_parted(pg):
    """twenty saves on one branch do not drop the other"""
    got = pg.evaluate("""async()=>{
      const K=window.SemDeckVersions.key('trial');
      return (await window.SemDeckVersions.index(K)).ix.map(e=>e.id);}""")
    assert "vtheirs" in got and "vbase" in got
    for i in range(24):
        pg.evaluate("""i=>{const p=SemApp.deckPres();
          p.slides[3].annots[0].text='Turn '+i;
          document.querySelector('#hm-check').click();}""", i)
        pg.wait_for_selector("#ask-dlg:not([hidden])")
        # an ordinary version, not a checkpoint: the question is left
        pg.keyboard.press("Escape")
        pg.evaluate("window.SemDeckMerge.open({vid:'vtheirs'})")
        pg.wait_for_selector("#mg-rail .mg-sl")
        pg.evaluate("""()=>{document.querySelector(
          '#mg-rail .mg-sl[data-sid="s2"]').click();}""")
        pg.wait_for_timeout(120)
        pg.evaluate("""()=>{const b=[...document.querySelectorAll(
          '#mg-tools button')].find(x=>/whole/.test(x.textContent));
          b.click();document.querySelector('#mg-go').click();}""")
        pg.wait_for_function(
            "/Took|Kept/.test((document.querySelector('#mg-say')||{})"
            ".textContent||'')", timeout=20000)
        pg.wait_for_timeout(250)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(250)
        pg.keyboard.press("Escape")
        if i % 6 == 5:
            n = pg.evaluate("""async()=>{
              const K=window.SemDeckVersions.key('trial');
              return (await window.SemDeckVersions.index(K)).ix.length;}""")
            if n > 24:
                break
    ix = _index(pg)["ix"]
    ids = [e["id"] for e in ix]
    assert "vtheirs" in ids and "vbase" in ids
    assert len(ix) <= 26, len(ix)


def test_a_picture_a_version_does_not_hold_is_nobodys_change(open_deck):
    """a placeholder is not a picture somebody put there"""
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 9 9'>"
           "<rect width='9' height='9' fill='#2a7'/><!--" + "x" * 1500
           + "--></svg>")
    pic = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    n, b36 = len(pic), ""
    while n:
        n, r = divmod(n, 36)
        b36 = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + b36
    known = f"i{b36}-{hashlib.sha256(pic.encode()).hexdigest()}"
    nowhere = _gone("i" + b36 + "-" + "ab" * 32)
    mine, theirs, base = _mine(), _theirs(), _base()
    two = {"k": "image", "oid": "two", "x": 62, "y": 8, "w": 18, "h": 32}
    mine[0]["annots"].append({**two, "src": pic})
    theirs[0]["annots"].append({**two, "src": _gone(known)})
    base[0]["annots"].append({**two, "src": _gone(known)})
    for d, src in ((mine, SQUARE), (theirs, nowhere), (base, nowhere)):
        for a in d[0]["annots"]:
            if a["oid"] == "pic":
                a["src"] = src
    page = open_deck([{"layout": "blank", "sid": "q", "annots": [PIC]}])
    page.set_viewport_size({"width": 1300, "height": 820})
    _load(page, _file(base, mine, theirs))
    _open_menu(page)
    rows = _rows(page)
    assert not [r for r in rows if r["obj"] == "two"]
    # its place there is a change, the picture that is not kept is not
    assert [r["what"].split()[0] for r in rows if r["obj"] == "pic"] == ["Place"]
    _press(page, "Take the whole slide")
    _merge(page)
    a = _by(_pres(page)["slides"][0])
    assert a["pic"]["x"] == 70 and a["pic"]["src"] == SQUARE
    assert a["two"]["src"] == pic


def test_undo_moves_the_place_in_history_back_at_its_fifty_steps(pg):
    """with the steps full, the stack is as long after one as before"""
    pg.evaluate("""()=>{for(let i=0;i<56;i++)
      document.getElementById('film-add').click();}""")
    pg.wait_for_function("SemApp.deckPres().slides.length===60")
    pg.wait_for_timeout(600)
    _open_menu(pg)
    ids = {r["obj"]: r["id"] for r in _rows(pg) if r["what"].startswith("Place")}
    was = _by(_pres(pg)["slides"][0])["pic"]["x"]
    _pick(pg, ids["pic"], "take")
    _merge(pg)
    head = _index(pg)["ptr"]["h"]
    assert _by(_pres(pg)["slides"][0])["pic"]["x"] == 70
    # the sheet's own Undo is there, and is the merge's
    _press(pg, "Undo")
    pg.wait_for_timeout(900)
    assert _by(_pres(pg)["slides"][0])["pic"]["x"] == was
    assert _index(pg)["ptr"]["h"] != head
    assert pg.evaluate("document.querySelector('#mg-undo').hidden")
    assert len(_pres(pg)["slides"]) == 60
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(900)
    assert _index(pg)["ptr"]["h"] == head
