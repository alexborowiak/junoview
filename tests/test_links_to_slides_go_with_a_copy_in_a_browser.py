"""Links to slides in what is copied into another presentation, in Chromium
against the real app.

* objects: a link to a slide that is not there is taken off, said once, and
  the words that had it stay; one to a web address stays; pasted back where
  they came from they go where they did;
* slides copied together: a link from one to the other goes on doing so;
* a slide cut and put back is still the one the links go to;
* Reuse slides, and a copy made in File control, do the same.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

ONE, TWO = "Climate - One", "Climate - Two"


def _box(words, y, **k):
    return {"k": "text", "x": 10, "y": y, "w": 50, "size": 5, "text": words,
            **k}


def _slide(sid, *annots):
    return {"layout": "blank", "panes": [], "sid": sid,
            "annots": list(annots)}


RECORDS = [
    {"name": "Climate", "kind": "binder", "slides": [],
     "members": [{"deck": ONE, "own": 1}, {"deck": TWO, "own": 1}]},
    {"name": ONE, "slides": [
        _slide("menu",
               _box("The plan", 10, link={"to": "slide", "sid": "plan"}),
               _box("See the plan here", 30,
                    html='See <a data-sid="plan">the plan</a> here'),
               _box("A page", 50, link={"to": "url",
                                        "href": "https://example.org/"})),
        _slide("plan", _box("Plan", 10)),
        _slide("last", _box("Last", 10,
                            link={"to": "slide", "sid": "plan"}))]},
    {"name": TWO, "slides": [_slide("two", _box("Mine", 80))]}]
#: every slide's name and, of what is on it, where its links go: a slide's
#: number, "?" for one that is not there, or a web address
GOES = """()=>{const p=SemApp.deckPres(),s=p.slides,
    n=sid=>{const i=s.findIndex(x=>x.sid===sid);return i<0?'?':i+1;};
  return s.map(x=>(x.annots||[]).flatMap(a=>{
    const l=a.link?[a.link.to==='slide'?n(a.link.sid):a.link.href]:[];
    const w=/data-sid="([^"]*)"/.exec(a.html||'');
    return l.concat(w?[n(w[1])]:[]);}));}"""
SAID = """()=>{const t=document.getElementById('deck-toast');
  return t.hidden?'':t.textContent;}"""
LEFT = "left out"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _open(pg, name):
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=name)
    pg.wait_for_selector("#deck-stage .annot-layer")
    pg.wait_for_timeout(500)


def _row(pg, i, *held):
    for k in held:
        pg.keyboard.down(k)
    pg.click(f"#film-list .film-row[data-idx='{i}']")
    for k in held:
        pg.keyboard.up(k)
    pg.wait_for_timeout(200)


def _key(pg, k):
    pg.keyboard.press(k)
    pg.wait_for_timeout(600)


def test_objects(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name=ONE) as pg:
        assert pg.evaluate(GOES) == [[2, 2, "https://example.org/"], [], [2]]
        pg.click("#deck-stage .an-item[data-idx='0']")
        _key(pg, "Control+a")
        _key(pg, "Control+c")
        _open(pg, TWO)
        _key(pg, "Control+v")
        assert pg.evaluate(GOES) == [["https://example.org/"]]
        words = pg.evaluate("SemApp.deckPres().slides[0].annots"
                            ".map(a=>a.html||a.text)")
        assert words == ["Mine", "The plan", "See the plan here", "A page"]
        said = pg.evaluate(SAID)
        assert "2 links were " + LEFT in said, said
        # what is on the clipboard still knows where it went
        _open(pg, ONE)
        _row(pg, 1)
        _key(pg, "Control+v")
        assert pg.evaluate(GOES)[1] == [2, 2, "https://example.org/"]


def test_slides_copied_together(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name=ONE) as pg:
        _row(pg, 0)
        _row(pg, 1, "Control")
        _key(pg, "Control+c")
        _open(pg, TWO)
        _row(pg, 0)
        _key(pg, "Control+v")
        assert pg.evaluate(GOES) == [[], [3, 3, "https://example.org/"], []]
        assert LEFT not in pg.evaluate(SAID)
        sids = pg.evaluate("SemApp.deckPres().slides.map(s=>s.sid)")
        assert sids[0] == "two" and "plan" not in sids and len(set(sids)) == 3
        # one by itself leaves its link behind
        _open(pg, ONE)
        _row(pg, 2)
        _key(pg, "Control+c")
        _open(pg, TWO)
        _row(pg, 0)
        _key(pg, "Control+v")
        assert pg.evaluate(GOES)[1] == []
        said = pg.evaluate(SAID)
        assert "A link was " + LEFT in said, said


def test_a_slide_cut_and_put_back(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name=ONE) as pg:
        _row(pg, 1)
        _key(pg, "Control+x")
        assert pg.evaluate(GOES) == [["?", "?", "https://example.org/"],
                                     ["?"]]
        _row(pg, 1)
        _key(pg, "Control+v")
        assert pg.evaluate(GOES) == [[3, 3, "https://example.org/"], [3], []]
        # pasted again it is another slide
        _key(pg, "Control+v")
        sids = pg.evaluate("SemApp.deckPres().slides.map(s=>s.sid)")
        assert len(set(sids)) == 4 and sids[2] == "plan"


def test_reuse_slides(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name=TWO) as pg:
        pg.evaluate("document.getElementById('hm-reuse').click()")
        pg.wait_for_selector("#rs-dlg:not([hidden])")
        pg.wait_for_timeout(500)
        pg.evaluate("""()=>[...document.querySelectorAll('#rs-dlg button')]
          .find(b=>/One/.test(b.textContent)).click()""")
        pg.wait_for_timeout(500)
        pg.evaluate("""()=>[...document.querySelectorAll('#rs-dlg button')]
          .find(b=>/^Pick all/.test(b.textContent.trim())).click()""")
        pg.wait_for_timeout(200)
        pg.click("#rs-insert")
        pg.wait_for_timeout(700)
        assert pg.evaluate(GOES) == [
            [], [3, 3, "https://example.org/"], [], [3]]


def test_a_copy_made_in_file_control(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Climate",
             wait="#deck-folder") as pg:
        pg.click("#fdp-pv-btn")
        pg.evaluate("""()=>{const b=document.querySelector(
          '#deck-folder .ct-row[data-key="d:Climate - One"] .ct-go')
          .getBoundingClientRect();window.__at=[b.x+40,b.y+b.height/2];}""")
        pg.mouse.click(*pg.evaluate("__at"))
        pg.wait_for_selector("#fdp-pv .fdp-tile")
        pg.click("#fdp-pv .fdp-tile >> nth=0")
        pg.keyboard.down("Shift")
        pg.click("#fdp-pv .fdp-tile >> nth=1")
        pg.keyboard.up("Shift")
        pg.wait_for_timeout(300)
        pg.evaluate("""()=>[...document.querySelectorAll(
          '#deck-folder .fdp-pick button')]
          .find(b=>/^Copy to/.test(b.textContent.trim())).click()""")
        pg.wait_for_timeout(300)
        pg.evaluate("""()=>[...document.querySelectorAll('.sh-menu .vw-opt')]
          .find(b=>/Two/.test(b.textContent)).click()""")
        pg.wait_for_timeout(700)
        _open(pg, TWO)
        assert pg.evaluate(GOES) == [
            [], [3, 3, "https://example.org/"], []]
        _open(pg, ONE)
        assert pg.evaluate(GOES) == [[2, 2, "https://example.org/"], [], [2]]
