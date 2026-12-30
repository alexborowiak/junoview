"""A slide taken from one file into another, in Chromium against the real app:
copied and pasted, moved in File control, and linked.

It has a named value, a source, a script behind a button, a style, a layout
and a custom show of its file's. In the other file it reads as it did, wears
its own style and layout though others of that number are there, and is in no
custom show; a linked presentation follows a value changed in its own file.

What each step does is in the plain twin of this file. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _text(oid, words, y=8, **more):
    return {"k": "text", "oid": oid, "x": 8, "y": y, "w": 60, "size": 4,
            "text": words, **more}


def _slide(sid, *annots, **more):
    return {"sid": sid, "layout": "blank", "panes": [],
            "annots": list(annots), **more}


ONE = {"name": "One", "slides": [
           _slide("a1", _text("o1", "First")),
           _slide("a2", _text("o2", "We had {{N}} ships [@smith]",
                              style="t1", slot="s1"),
                  {"k": "shape", "oid": "o3", "x": 8, "y": 50, "w": 20,
                   "h": 10, "text": "Run it",
                   "link": {"to": "script", "id": "sc1"}},
                  lay="my1", cuts=["k1"])],
       "vals": [{"n": "N", "v": "12"}],
       "bib": {"smith": {"type": "article", "author": "Smith, A",
                         "year": "2020", "title": "Ships"}},
       "cite": {"style": "num"},
       "scripts": [{"id": "sc1", "name": "helpers.py", "text": "print(1)\n"}],
       "types": [{"id": "t1", "label": "Big quote", "size": 6, "i": 1}],
       "cuts": {"k1": {"name": "Short"}},
       "layouts": [{"id": "my1", "label": "Mine", "items": [
           {"id": "s1", "k": "text", "x": 8, "y": 8, "w": 60}]}]}
# the same numbers name other things here
TWO = {"name": "Two", "slides": [_slide("b1", _text("p1", "There"),
                                        lay="my1")],
       "types": [{"id": "t1", "label": "Sign", "size": 2}],
       "cuts": {"k1": {"name": "Long"}},
       "layouts": [{"id": "my1", "label": "Theirs", "items": [
           {"id": "s1", "k": "text", "x": 40, "y": 70, "w": 20}]}]}
#: What the slide that came needs, in the file on screen, and how it reads.
CAME = """()=>{const d=SemApp.deckPres(),s=d.slides[d.slides.length-1],
  t=(d.types||[]).find(x=>x.id===s.annots[0].style)||{};
  return {words:document.querySelector('.annot-layer .an-text .an-tx')
      .textContent.replace(/\\s+/g,' ').trim(),
    style:t.label,lay:((d.layouts||[]).find(l=>l.id===s.lay)||{}).label,
    vals:(d.vals||[]).map(v=>v.v),bib:Object.keys(d.bib||{}),
    scripts:(d.scripts||[]).map(x=>x.name),cuts:s.cuts||[],
    here:d.slides[0].annots[0].text}}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _last(pg):
    pg.evaluate("()=>SemApp.deckGo(SemApp.deckPres().slides.length-1)")
    pg.wait_for_timeout(500)
    return pg.evaluate(CAME)


def _row(pg, i):
    """a thumbnail pressed, so the keys are for its slide"""
    pg.evaluate("i=>SemApp.deckGo(i)", i)
    pg.wait_for_timeout(300)
    pg.click(f'#film-list .film-row[data-idx="{i}"]')
    pg.wait_for_timeout(200)


def _open(pg, name):
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_function(f"SemApp.deckPres().name==={json.dumps(name)}")
    pg.wait_for_timeout(700)


def _ok(pg):
    pg.click("#ask-dlg:not([hidden]) #ask-ok")
    pg.wait_for_timeout(700)


def test_copied_and_pasted(browser, tmp_path):
    with app(browser, tmp_path, [ONE, TWO], "One") as pg:
        _row(pg, 1)
        pg.keyboard.press("Control+c")
        _open(pg, "Two")
        _row(pg, 0)
        pg.keyboard.press("Control+v")
        pg.wait_for_timeout(700)
        assert _last(pg) == {
            "words": "We had 12 ships [1]", "style": "Big quote",
            "lay": "Mine", "vals": ["12"], "bib": ["smith"],
            "scripts": ["helpers.py"], "cuts": [], "here": "There"}
        # once is enough
        pg.keyboard.press("Control+v")
        pg.wait_for_timeout(700)
        now = pg.evaluate("()=>{const d=SemApp.deckPres();return ["
                          "d.slides,d.vals,d.scripts,d.types,d.layouts]"
                          ".map(x=>x.length)}")
        assert now == [3, 1, 1, 2, 2]
        # and it is the file's: a value changed here is changed there alone
        pg.evaluate("document.getElementById('lb-vals').click()")
        pg.wait_for_timeout(300)
        pg.fill(".val-say", "13")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
        assert _last(pg)["words"] == "We had 13 ships [1]"
        _open(pg, "One")
        pg.evaluate("()=>SemApp.deckGo(1)")
        pg.wait_for_timeout(400)
        assert pg.evaluate("()=>document.querySelector('.annot-layer .an-tx')"
                           ".textContent").startswith("We had 12 ships")


def _mouse(pg, sel, at=0):
    x, y = pg.evaluate("""([s,i])=>{const r=document.querySelectorAll(s)[i]
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}""",
                       [sel, at])
    pg.mouse.click(x, y)
    pg.wait_for_timeout(400)


def test_moved_in_file_control(browser, tmp_path):
    a, b = json.loads(json.dumps([ONE, TWO]))
    a["name"], b["name"] = "Trip - a", "Trip - b"
    trip = {"name": "Trip", "kind": "binder", "slides": [], "at": "Trip - a",
            "members": [{"deck": "Trip - a", "own": 1},
                        {"deck": "Trip - b", "own": 1}]}
    with app(browser, tmp_path, [a, b, trip], "Trip - a") as pg:
        _open(pg, "Trip - a")
        pg.evaluate("()=>SemApp.deckChoose('Trip')")
        pg.wait_for_selector("#deck-folder .fdp-row")
        pg.wait_for_timeout(500)
        pg.click("#fdp-pv-btn")
        pg.wait_for_timeout(300)
        _mouse(pg, "#deck-folder .fdp-row[data-deck='Trip - a'] .ct-go")
        pg.wait_for_timeout(500)
        _mouse(pg, "#fdp-pv .fdp-tile", 1)
        pg.evaluate("()=>[...document.querySelectorAll('#deck-folder "
                    ".fdp-pick button')].find(b=>/Move to/.test("
                    "b.textContent)).click()")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>[...document.querySelectorAll('.sh-menu .vw-opt')]"
                    ".find(b=>/\\bb\\b/.test(b.textContent)).click()")
        pg.wait_for_timeout(600)
        _open(pg, "Trip - b")
        assert _last(pg) == {
            "words": "We had 12 ships [1]", "style": "Big quote",
            "lay": "Mine", "vals": ["12"], "bib": ["smith"],
            "scripts": ["helpers.py"], "cuts": [], "here": "There"}


def test_linked_and_changed_in_its_own_file(browser, tmp_path):
    """the copies are read only, so a value is what it says there, and the
    file it is linked into keeps none of that name"""
    two = {**TWO, "types": [], "layouts": []}
    two["slides"] = [_slide("b1", _text("p1", "There"))]
    with app(browser, tmp_path, [ONE, two], "Two") as pg:
        pg.evaluate("document.getElementById('sht-contents').click()")
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('prt-add').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>[...document.querySelectorAll('.prt-row')]"
                    ".find(b=>/One/.test(b.textContent)).click()")
        pg.wait_for_timeout(300)
        _ok(pg)
        pg.keyboard.press("Escape")
        got = _last(pg)
        assert got["words"] == "We had 12 ships [1]"
        assert got["style"] == "Big quote" and got["vals"] == []
        assert got["scripts"] == ["helpers.py"] and got["bib"] == ["smith"]
        assert got["cuts"] == []
        _open(pg, "One")
        pg.evaluate("document.getElementById('lb-vals').click()")
        pg.wait_for_timeout(300)
        pg.fill(".val-say", "15")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1200)
        _open(pg, "Two")
        assert _last(pg)["words"] == "We had 15 ships [1]"
