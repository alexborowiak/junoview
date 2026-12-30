"""A talk goes on following a presentation linked in, in a real Chromium.

A slide of it hidden in the talk, and the linked file changed afterwards: the
talk shows the change and the slide stays hidden, whether the slides are read
only here or edited here, and typing on the talk's own slides leaves the
linked file as it is. An edit made here writes the one slide it is on, and
undone it gives the file back as it was, whatever is on its slides. With the
file open in another window, what is changed there comes in when the talk is
come back to, or before an edit made here is written, and a slide changed in
both is as it is here and as it was there in the file's History.

What is compared and how the two are put together is run in
tests/test_a_linked_presentation_is_followed.py.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import contextlib

import pytest

from app_browser_helpers import app, chromium, need_browser

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
WORDS = """n=>(n?JSON.parse(SemApp.deckRecord(n)):SemApp.deckPres()).slides
  .map(s=>((s.annots||[])[0]||{}).text+(s.hide?' (hidden)':''))"""


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _slide(sid: str, words: str, *more, **kw) -> dict:
    return {"layout": "blank", "panes": [], "sid": sid, "annots": [
        {"k": "text", "oid": "o" + sid, "x": 10, "y": 10, "w": 60, "size": 5,
         "text": words}, *more], **kw}


def _part(n: int = 3, **kw) -> dict:
    return {"name": "Part", "slides": [
        _slide(f"m{i}", f"Part {i}") for i in range(1, n + 1)], **kw}


def _talk(edit: bool, n: int = 3) -> dict:
    """a talk with Part linked in after a slide of its own"""
    link = {"deck": "Part", "sig": "", "at": 0, **({"edit": 1} if edit else {})}
    return {"name": "talk", "sections": {"s1": {"name": "Part", "link": link}},
            "slides": [_slide("t1", "Hello")] + [
                _slide(f"m{i}", f"Part {i}", sec="s1", lk="s1")
                for i in range(1, n + 1)]}


def _hide(pg, i: int) -> None:
    """Hide, on the thumbnail of slide ``i``"""
    # (its heading opens in the thumbnails as the talk reaches it)
    pg.evaluate("i=>SemApp.deckGo(i)", i)
    pg.wait_for_timeout(400)
    pg.click(f'#film-list .film-row[data-idx="{i}"]', button="right")
    pg.wait_for_timeout(400)
    pg.evaluate("""[...document.querySelectorAll('.vw-opt,.sh-menu button')]
      .find(b=>b.offsetWidth&&/^\\s*Hide/.test(b.textContent)).click()""")
    pg.wait_for_timeout(1200)


def _go(pg, name: str) -> None:
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_timeout(800)


def _box(pg, i: int) -> None:
    """the first box of slide ``i``, open for typing with its words picked"""
    pg.bring_to_front()
    pg.evaluate("i=>SemApp.deckGo(i)", i)
    pg.wait_for_timeout(400)
    at = pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.x+20,r.y+r.height/2];}""")
    pg.mouse.dblclick(*at)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a")


def _type(pg, i: int, words: str) -> None:
    _box(pg, i)
    pg.keyboard.type(words)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(1300)


def _back(pg) -> None:
    """the window come back to"""
    pg.bring_to_front()
    pg.evaluate("window.dispatchEvent(new Event('focus'))")
    pg.wait_for_timeout(500)


@contextlib.contextmanager
def _other_window(pg, name: str):
    """another window of the same browser, with ``name`` open in it"""
    b, errs = pg.context.new_page(), []
    b.on("pageerror", lambda e: errs.append(str(e)))
    b.goto(pg.url, wait_until="load")
    b.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    b.evaluate("SemApp.deckLoad()")
    b.wait_for_function("typeof SemApp.deckChoose==='function'",
                        timeout=60000)
    _go(b, name)
    try:
        yield b
        assert errs == [], errs
    finally:
        b.close()


@pytest.mark.parametrize("edit", [False, True], ids=["read only", "edited"])
def test_the_talk_follows_a_file_whose_slide_is_hidden_here(
        browser, tmp_path, edit):
    # a heading's arrival is on its slides here: no difference either
    part = _part(sections={"q": {"name": "One", "trans": "fade"}})
    for s in part["slides"]:
        s["sec"] = "q"
    with app(browser, tmp_path, [part, _talk(edit)]) as pg:
        _hide(pg, 1)
        # edited here, the slide is hidden in its own file too
        one = "Part 1 (hidden)" if edit else "Part 1"
        assert pg.evaluate(WORDS, "Part") == [one, "Part 2", "Part 3"]
        _go(pg, "Part")
        _type(pg, 0, "First")
        _type(pg, 2, "Third")
        _go(pg, "talk")
        shown = ["Hello", "First (hidden)", "Part 2", "Third"]
        assert pg.evaluate(WORDS) == shown
        # typing on the talk's own slide takes nothing back there
        there = pg.evaluate("SemApp.deckRecord('Part')")
        _type(pg, 0, "Hello again")
        assert pg.evaluate("SemApp.deckRecord('Part')") == there
        assert pg.evaluate(WORDS) == ["Hello again", *shown[1:]]


def test_enable_edits_says_that_what_was_changed_here_goes_along(
        browser, tmp_path):
    def ask() -> str:
        pg.click("#where-part")
        pg.wait_for_timeout(300)
        pg.evaluate("""[...document.querySelectorAll('.sh-menu .vw-opt')]
          .find(b=>b.textContent.includes('Enable edits here')).click()""")
        pg.wait_for_selector("#ask-dlg:not([hidden])")
        return pg.inner_text("#ask-dlg")

    with app(browser, tmp_path, [_part(), _talk(False)]) as pg:
        pg.evaluate("SemApp.deckGo(1)")
        pg.wait_for_timeout(400)
        assert "changed on them already" not in ask()
        pg.keyboard.press("Escape")
        _hide(pg, 1)
        assert "changed on them already, such as a hidden slide" in ask()
        assert pg.evaluate(WORDS, "Part") == ["Part 1", "Part 2", "Part 3"]
        pg.click("#ask-ok")
        pg.wait_for_timeout(1300)
        assert pg.evaluate(WORDS, "Part") == [
            "Part 1 (hidden)", "Part 2", "Part 3"]


def _full() -> dict:
    """what a linked file can have on its slides that the talk's copies are
    drawn, locked and named differently for"""
    badge = {"k": "text", "cmp": "c1", "x": 5, "y": 60, "w": 20, "text": "B"}
    return {
        "name": "Part", "slides": [
            _slide("m1", "One", {**badge, "oid": "b1"}, sec="q", mast="m1",
                   lbl="slide:one", notes="Say this"),
            _slide("m2", "Two {val:rate} \\cite{smith} \\ref{slide:one}",
                   {**badge, "oid": "b2", "lock": "pos"},
                   {"k": "rect", "oid": "r2", "x": 50, "y": 50, "w": 9, "h": 9,
                    "lock": 1, "lbl": "fig:box", "color": "@kit-sea"},
                   sec="q", cuts=["k1"], opt=1, tdur=1.5),
            _slide("m3", "Three", {"k": "image", "oid": "p3", "x": 50, "y": 40,
                                   "w": 20, "h": 20, "src": PNG},
                   sec="r", alt="g1", label="Long"),
            _slide("m4", "Four", sec="r", alt="g1", label="Short", hide=1)],
        "sections": {"q": {"name": "One", "trans": "fade"},
                     "r": {"name": "Two"}},
        "masters": {"m1": {"name": "Dark", "bg": "#102030"}},
        "components": {"c1": {"name": "Badge", "base": {
            "k": "text", "w": 20, "text": "B"}}},
        "vals": [{"n": "rate", "v": "4.2 %"}],
        "tokens": {"c": {"kit-sea": "#0066aa"}},
        "bib": {"smith": {"title": "On things", "author": "Smith, A",
                          "year": "2020"}},
        "cuts": {"k1": {"name": "Short"}}}


def test_an_edit_here_writes_its_slide_and_undone_gives_the_file_back(
        browser, tmp_path):
    link = {"deck": "Part", "sig": "", "at": 0, "edit": 1}
    talk = {"name": "talk", "slides": [_slide("t1", "Hello")],
            "sections": {"s1": {"name": "Part", "link": link}}}
    talk["slides"].append({"layout": "blank", "panes": [], "sec": "s1",
                           "lk": "s1", "annots": []})
    with app(browser, tmp_path, [_full(), talk]) as pg:
        assert pg.evaluate(WORDS)[-4:] == [
            "One", "Two {val:rate} \\cite{smith} \\ref{slide:one}", "Three",
            "Four (hidden)"]
        rec = "JSON.parse(SemApp.deckRecord('Part')).slides"
        was = pg.evaluate(rec)
        # looked at, slide by slide, nothing is written
        for i in range(1, 5):
            pg.evaluate("i=>SemApp.deckGo(i)", i)
            pg.wait_for_timeout(250)
        _type(pg, 0, "Hello again")
        assert pg.evaluate(rec) == was
        _type(pg, 3, "Third")
        now = pg.evaluate(rec)
        assert [i for i in range(4) if now[i] != was[i]] == [2]
        assert now[2]["annots"][0]["text"] == "Third"
        assert now[2]["annots"][1] == was[2]["annots"][1]
        assert (now[2]["sec"], now[2]["label"]) == ("r", "Long")
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(1300)
        assert pg.evaluate(rec) == was
        # opened again there is nothing to say of it
        _go(pg, "Part")
        _go(pg, "talk")
        pg.click("#sht-contents")
        pg.wait_for_selector("#deck-parts")
        assert "changed here" not in pg.inner_text("#deck-parts")
        assert pg.evaluate(rec) == was


#: the versions kept of the presentation ``n``: [why, its words]
KEPT = """async n=>{
  const db=await new Promise((r,j)=>{const q=indexedDB.open(
    'junoview-versions');q.onsuccess=()=>r(q.result);
    q.onerror=()=>j(q.error);});
  const get=q=>new Promise((r,j)=>{q.onsuccess=()=>r(q.result);
    q.onerror=()=>j(q.error);});
  const t=db.transaction(['index','versions'],'readonly'),out=[];
  for(const k of await get(t.objectStore('index').getAllKeys())){
    if(!String(k[0]).endsWith(':'+n)&&!String(k[0]).endsWith(n)) continue;
    const rec=await get(t.objectStore('index').get(k));
    for(const e of rec.ix){
      const v=await get(t.objectStore('versions').get([k[0],e.id]));
      const d=JSON.parse(v.w||[].concat(v.t).join(''));
      out.push([e.why,d.slides.map(s=>s.annots[0].text)]);}}
  db.close();return out;}"""


def test_two_windows_changing_one_file_lose_nothing(browser, tmp_path):
    with app(browser, tmp_path, [_part(4), _talk(True, 4)]) as a:
        with _other_window(a, "Part") as b:
            _type(b, 1, "Two of B")
            _type(a, 4, "Four of A")
            both = ["Part 1", "Two of B", "Part 3", "Four of A"]
            assert a.evaluate(WORDS) == ["Hello", *both]
            assert b.evaluate(WORDS) == both
            assert a.evaluate(WORDS, "Part") == both
            # the same slide in both: as it is here, and B's in its History
            _type(b, 0, "One of B")
            _type(a, 1, "One of A")
            mine = ["One of A", *both[1:]]
            assert a.evaluate(WORDS) == ["Hello", *mine]
            assert b.evaluate(WORDS) == mine
            assert "changed in its own file too" in a.inner_text(
                ".deck-toast")
            kept = [w for why, w in a.evaluate(KEPT, "Part")
                    if why == "before the changes made in “talk”"]
            assert kept == [["One of B", *both[1:]]]
            # undone here, it is undone there
            a.bring_to_front()
            a.keyboard.press("Control+z")
            a.wait_for_timeout(1300)
            assert b.evaluate(WORDS)[0] != "One of A"
            assert b.evaluate(WORDS)[1:] == both[1:]


def test_a_change_made_in_another_window_shows_when_the_talk_is_back(
        browser, tmp_path):
    with app(browser, tmp_path, [_part(), _talk(False)]) as a:
        a.evaluate("SemApp.deckGo(2)")
        with _other_window(a, "Part") as b:
            _type(b, 1, "Two of B")
            was = ["Hello", "Part 1", "Part 2", "Part 3"]
            assert a.evaluate(WORDS) == was
            _back(a)
            now = ["Hello", "Part 1", "Two of B", "Part 3"]
            assert a.evaluate(WORDS) == now
            assert "Two of B" in a.inner_text("#deck-stage")
            assert "Updated from" in a.inner_text(".deck-toast")
            # one step, and it stays taken back while nothing changes there
            a.keyboard.press("Control+z")
            a.wait_for_timeout(600)
            assert a.evaluate(WORDS) == was
            _back(a)
            assert a.evaluate(WORDS) == was
            # never under words being typed
            _type(b, 2, "Three of B")
            _box(a, 0)
            a.keyboard.type("Being typed")
            _back(a)
            assert a.evaluate("document.activeElement.isContentEditable")
            a.keyboard.type(" still")
            a.keyboard.press("Escape")
            a.keyboard.press("Escape")
            a.wait_for_timeout(400)
            _back(a)
            assert a.evaluate(WORDS) == ["Being typed still", "Part 1",
                                         "Two of B", "Three of B"]


def test_what_came_in_is_no_step_where_it_would_go_back_into_the_file(
        browser, tmp_path):
    """edited here, a step back past it would write the older slides there"""
    with app(browser, tmp_path, [_part(), _talk(True)]) as a:
        with _other_window(a, "Part") as b:
            _type(b, 1, "Two of B")
            _back(a)
            assert a.evaluate(WORDS)[2] == "Two of B"
            _type(a, 3, "Three of A")
            for _ in range(4):
                a.keyboard.press("Control+z")
                a.wait_for_timeout(400)
            a.wait_for_timeout(1300)
            assert b.evaluate(WORDS) == ["Part 1", "Two of B", "Part 3"]
            assert a.evaluate(WORDS) == ["Hello", "Part 1", "Two of B",
                                         "Part 3"]
