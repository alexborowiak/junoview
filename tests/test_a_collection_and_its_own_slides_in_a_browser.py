"""Update from the collection and the slides it is for, in Chromium against
the real app.

A talk made from one collection shows slides of a presentation made from
another: linked in, and pasted. Update leaves them as they are. Making a
collection of a talk writes nothing on a linked presentation's slides. A new
slide goes under the heading it lands in, and boxes made into clones still
take the collection's words.

What Update compares and writes is in test_collection_to_slides.py. Opt-in
like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


def _note(iid, title, words):
    return {"k": "note", "id": iid, "md": f"# {title}\n\n{words}"}


CLIMATE = {"name": "climate", "kind": "collection", "items": [
    _note("n1", "One", "First."), _note("n2", "Two", "Second."),
    _note("n3", "Three", "Third.")]}
OCEAN = {"name": "ocean", "kind": "collection",
         "items": [_note("m1", "Sea", "Salt.")]}
TALK = {"name": "talk", "slides": [{"sid": "t1", "layout": "blank", "annots": [
    {"k": "text", "oid": "w1", "x": 5, "y": 5, "w": 60, "size": 5,
     "style": "title", "text": "Hello"},
    {"k": "text", "oid": "w2", "x": 5, "y": 30, "w": 60, "size": 3,
     "text": "Words here."}]}]}

#: each slide: a linked presentation's, its heading, its box of the
#: collection, how many comments it has, and its words
SLIDES = """()=>{const p=SemApp.deckPres();return p.slides.map(s=>[
  s.lk?'linked':'',((p.sections||{})[s.sec]||{}).name||'',s.ci||'',
  (s.comments||[]).length,s.annots.map(a=>a.text).join(' | ')])}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _press(pg, where, words):
    pg.evaluate("""([s,w])=>[...document.querySelectorAll(s)].find(b=>
      b.offsetWidth&&new RegExp(w).test(b.textContent.trim())).click()""",
                [where, words])
    pg.wait_for_timeout(600)


def _ok(pg):
    pg.click("#ask-dlg:not([hidden]) #ask-ok")
    pg.wait_for_timeout(800)


def _open(pg, name):
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=name)
    pg.wait_for_timeout(700)


def _make(pg, name):
    """slides from a collection; the name of their file"""
    pg.evaluate("n=>SemCollect.open(n)", name)
    pg.wait_for_timeout(700)
    _press(pg, ".col-tools .col-btn", "Make slides")
    pg.click(".cps-go")
    pg.wait_for_function("n=>SemApp.deckPres().name.startsWith(n+' ')",
                         arg=name)
    pg.wait_for_timeout(800)
    return pg.evaluate("()=>SemApp.deckPres().name")


def _link(pg, name):
    pg.evaluate("document.getElementById('sht-contents').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('prt-add').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("n=>[...document.querySelectorAll('.prt-row')].find(b=>"
                "b.textContent.includes(n)).click()", name)
    pg.wait_for_timeout(300)
    _ok(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def _update(pg):
    """what Update from the collection says, or asks"""
    pg.evaluate("document.getElementById('mi-colupd').click()")
    pg.wait_for_timeout(700)
    return pg.evaluate("""()=>document.querySelector('#ask-dlg').hidden
      ?document.querySelector('#deck-toast').textContent.split(',')[0]
      :document.querySelector('#ask-dlg').textContent""")


def _row(pg, i):
    pg.evaluate("i=>SemApp.deckGo(i)", i)
    pg.wait_for_timeout(300)
    pg.click(f'#film-list .film-row[data-idx="{i}"]')
    pg.wait_for_timeout(200)


def test_a_linked_presentations_slides_are_not_updated(browser, tmp_path):
    with app(browser, tmp_path, [CLIMATE, OCEAN, TALK], "talk") as pg:
        sea, talk = _make(pg, "ocean"), _make(pg, "climate")
        _open(pg, talk)
        _link(pg, sea)
        was = pg.evaluate(SLIDES)
        assert [s[0] for s in was] == [""] * 4 + ["linked"] * 2
        assert was[4][4].startswith("ocean | ") and was[5][2] == "m1"
        assert _update(pg) == "Up to date with “climate”"
        assert pg.evaluate(SLIDES) == was


def test_a_pasted_slide_is_this_files_own(browser, tmp_path):
    with app(browser, tmp_path, [CLIMATE, OCEAN, TALK], "talk") as pg:
        sea, talk = _make(pg, "ocean"), _make(pg, "climate")
        for i in (0, 1):
            _open(pg, sea)
            _row(pg, i)
            pg.keyboard.press("Control+c")
            _open(pg, talk)
            _row(pg, pg.evaluate("()=>SemApp.deckPres().slides.length-1"))
            pg.keyboard.press("Control+v")
            pg.wait_for_timeout(700)
        was = pg.evaluate(SLIDES)
        assert [s[4].split(" | ")[0] for s in was[4:]] == ["ocean", "Sea"]
        assert [s[2] for s in was] == ["", "n1", "n2", "n3", "", ""]
        assert _update(pg) == "Up to date with “climate”"
        assert pg.evaluate(SLIDES) == was
        # the file it was copied from follows its collection as before
        _open(pg, sea)
        assert [s[2] for s in pg.evaluate(SLIDES)] == ["", "m1"]


def test_a_collection_made_of_a_talk_leaves_its_linked_slides(browser,
                                                              tmp_path):
    part = {"name": "Methods", "slides": [
        {"sid": "p1", "layout": "blank", "annots": [
            {**TALK["slides"][0]["annots"][0], "oid": "q1",
             "text": "Method"}]}]}
    with app(browser, tmp_path, [part, TALK], "talk") as pg:
        _open(pg, "talk")
        _link(pg, "Methods")
        pg.evaluate("document.getElementById('mi-tocol').click()")
        pg.wait_for_timeout(600)
        _ok(pg)
        _open(pg, "talk")
        got = pg.evaluate(SLIDES)
        assert got[0][2] and got[1][:3] == ["linked", "Methods", ""]
        # both slides' words are in the collection
        assert len(pg.evaluate("()=>SemApp.deckPres().col.known")) == 2
        pg.evaluate("document.getElementById('sht-contents').click()")
        pg.wait_for_timeout(600)
        rows = pg.evaluate("()=>[...document.querySelectorAll('#deck-parts "
                           ".ct-row,#deck-parts .ct-tile')]"
                           ".map(r=>r.textContent)")
        assert any("Methods" in r for r in rows)
        assert not any("changed here" in r for r in rows)


def test_a_new_slide_goes_under_the_heading_it_lands_in(browser, tmp_path):
    with app(browser, tmp_path, [CLIMATE, TALK], "talk") as pg:
        _make(pg, "climate")
        pg.evaluate("()=>SemApp.deckGo(1)")
        pg.wait_for_timeout(300)
        pg.click("#film-sec")
        pg.wait_for_timeout(400)
        pg.fill("#ask-dlg:not([hidden]) input", "Results")
        _ok(pg)
        # a note put second in the collection
        pg.click("#where-col")
        pg.wait_for_timeout(700)
        _press(pg, ".coltab:not([hidden]) button", "Add a note")
        pg.fill(".coltab:not([hidden]) .col-edit textarea",
                "# Extra\n\nNew one.")
        _press(pg, ".coltab:not([hidden]) .col-edit .col-btn", "Save|Add")
        for _ in (0, 1):
            pg.evaluate("""()=>[...[...document.querySelectorAll(
              '.coltab:not([hidden]) .card')].find(c=>/New one/.test(
              c.textContent)).querySelectorAll('button')].find(b=>
              /^Earlier/.test(b.textContent.trim())).click()""")
            pg.wait_for_timeout(400)
        _press(pg, ".col-tools .col-btn", "Open slides")
        pg.wait_for_timeout(500)
        assert "Add 1 new slide" in _update(pg)
        _ok(pg)
        assert [[s[1], s[4].split(" | ")[0]]
                for s in pg.evaluate(SLIDES)] == [
            ["", "climate"], ["Results", "One"], ["Results", "Extra"],
            ["Results", "Two"], ["Results", "Three"]]


def test_boxes_made_into_clones_still_take_its_words(browser, tmp_path):
    with app(browser, tmp_path, [CLIMATE, TALK], "talk") as pg:
        _make(pg, "climate")
        _row(pg, 1)
        for i in (0, 1):
            pg.evaluate("""i=>{const e=document.querySelector(
              `.annot-layer .an-item[data-idx="${i}"]`),
              r=e.getBoundingClientRect();window.__at=[r.x+r.width/2,
              r.y+r.height/2]}""", i)
            if i:
                pg.keyboard.down("Shift")
            pg.mouse.click(*pg.evaluate("()=>__at"))
            pg.keyboard.up("Shift")
            pg.wait_for_timeout(200)
        pg.click('.pane-tab[data-pane="linkpane"]')
        pg.wait_for_timeout(300)
        _press(pg, "#linkpane button", "^Make clones")
        _press(pg, "#linkpane button", "Add a clone")
        boxes = """()=>SemApp.deckPres().slides[1].annots.map(a=>
          [a.text,a.ci,a.cinst!==undefined])"""
        got = pg.evaluate(boxes)
        assert [b[1:] for b in got] == [[0, True], [1, True]] * 2
        # its words change in the collection
        pg.click("#where-col")
        pg.wait_for_timeout(700)
        pg.evaluate("""()=>[...[...document.querySelectorAll(
          '.coltab:not([hidden]) .card')].find(c=>/First/.test(c.textContent))
          .querySelectorAll('.col-btn')].find(b=>/^Edit/.test(
          b.textContent.trim())).click()""")
        pg.wait_for_timeout(300)
        pg.fill(".coltab:not([hidden]) .col-edit textarea",
                "# One, again\n\nNew words.")
        _press(pg, ".coltab:not([hidden]) .col-edit .col-btn", "Save")
        _press(pg, ".col-tools .col-btn", "Open slides")
        pg.wait_for_timeout(500)
        assert "takes the collection’s words" in _update(pg)
        _ok(pg)
        assert pg.evaluate(boxes) == [
            ["One, again", 0, True], ["New words.", 1, True]] * 2
