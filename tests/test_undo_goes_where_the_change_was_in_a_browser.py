"""Undo shows the slide the change was on, and looking at a file is no
change to it, in a real Chromium.

A title slide's two texts are given their places, and a flip book's box is
fitted to its pictures, as they are drawn. Neither is an edit: a change
further on is undone where it was made, and so is a slide added there. A
change to many slides at once is undone and done again on the slide you are
looking at, and a slide that was moved is followed back. What is in the file
and on no slide (the scratchpad, the notes about the whole talk, how the show
goes from one presentation into the next) is undone like the rest. A file
opened, looked through (its Style system too) and opened again asks nothing.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import struct
import zlib

import pytest

from app_browser_helpers import app, chromium, need_browser
from decks_browser_helpers import ribbon_click


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _png(rgb: tuple[int, int, int]) -> str:
    """A square picture, 24 pixels a side."""
    def part(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    rows = b"".join(b"\0" + bytes(rgb) * 24 for _ in range(24))
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n"
        + part(b"IHDR", struct.pack(">IIBBBBB", 24, 24, 8, 2, 0, 0, 0))
        + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")).decode()


def _text(oid: str, says: str, **more) -> dict:
    return {"k": "text", "oid": oid, "x": 5, "y": 5, "w": 40, "text": says,
            "size": 5, **more}


def _slide(sid: str, *annots, **more) -> dict:
    return {"layout": "blank", "panes": [], "sid": sid,
            "annots": list(annots), **more}


#: a title slide as another program writes it: no places for its texts
TITLE = {"layout": "title", "panes": [], "sid": "s2", "title": "Part two",
         "sub": "", "annots": []}
#: a flip book in a box much wider than its pictures
BOOK = {"k": "flip", "oid": "book", "fid": "fb", "x": 10, "y": 10, "w": 60,
        "h": 30, "at": 0, "frames": [{"src": _png((200, 60, 40))},
                                     {"src": _png((20, 90, 200))}]}


def _talk(second: dict) -> list:
    return [{"name": "talk", "slides": [
        _slide("s1", _text("a", "One", style="title")), second,
        _slide("s3", _text("c", "Three")),
        _slide("s4", _text("d", "Four", style="title"))]}]


ON = "()=>SemApp.deckState().slide+1"
SIDS = "()=>SemApp.deckPres().slides.map(s=>s.sid)"
MIDDLE = """()=>{const r=document.querySelector(
  '#deck-stage .annot-layer>.an-item').getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2];}"""


def _go(pg, n: int) -> None:
    """To slide ``n``, with nothing picked on it."""
    pg.evaluate("n=>SemApp.deckGo(n-1)", n)
    pg.wait_for_timeout(500)


def _key(pg, key: str) -> None:
    pg.keyboard.press(key)
    pg.wait_for_timeout(400)


def _nudge(pg) -> float:
    """The first box of the slide on screen moved by an arrow key."""
    pg.mouse.click(*pg.evaluate(MIDDLE))
    pg.wait_for_timeout(200)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(900)
    return pg.evaluate("()=>SemApp.deckPres()"
                       ".slides[SemApp.deckState().slide].annots[0].x")


@pytest.mark.parametrize("second", [TITLE, _slide("s2", BOOK)],
                         ids=["a title slide", "a flip book"])
def test_drawing_a_slide_is_no_step_on_the_way(browser, tmp_path, second):
    with app(browser, tmp_path, _talk(second)) as pg:
        _go(pg, 2)
        _go(pg, 4)
        assert _nudge(pg) > 5
        _key(pg, "Control+z")
        assert pg.evaluate(ON) == 4
        assert pg.evaluate("()=>SemApp.deckPres().slides[3].annots[0].x") == 5
        # there was the one step: nothing more to undo
        assert pg.evaluate("()=>document.getElementById('dc-undo').disabled")


@pytest.mark.parametrize("second", [TITLE, _slide("s2", BOOK)],
                         ids=["a title slide", "a flip book"])
def test_a_slide_added_and_undone_leaves_you_where_you_were(
        browser, tmp_path, second):
    with app(browser, tmp_path, _talk(second)) as pg:
        for start in (4, 1):
            _go(pg, 2)
            _go(pg, start)
            ribbon_click(pg, "#hm-newslide")
            pg.wait_for_timeout(400)
            assert pg.evaluate(ON) == start + 1
            _key(pg, "Control+z")
            assert (pg.evaluate(ON), pg.evaluate(SIDS)) == (
                start, ["s1", "s2", "s3", "s4"])


def test_a_box_resized_by_hand_comes_back_as_it_was(browser, tmp_path):
    """Fitting the box after a resize is part of that step, and undoing the
    step gives the box from before it."""
    box = ("()=>{const a=SemApp.deckPres().slides[1].annots[0];"
           "return [a.x,a.y,a.w,a.h];}")
    with app(browser, tmp_path, _talk(_slide("s2", BOOK))) as pg:
        _go(pg, 2)
        fitted = pg.evaluate(box)
        assert fitted[2] < 30       # (it was 60)
        pg.mouse.click(*pg.evaluate(MIDDLE))
        pg.wait_for_timeout(300)
        x, y = pg.evaluate("""()=>{const r=document.querySelector(
          '#deck-stage .an-item.sel .an-resize').getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        pg.mouse.move(x, y)
        pg.mouse.down()
        for k in range(1, 7):
            pg.mouse.move(x + 12 * k, y + 12 * k)
        pg.mouse.up()
        pg.wait_for_timeout(900)
        resized = pg.evaluate(box)
        assert abs(resized[2] - fitted[2]) > 1
        _key(pg, "Control+z")
        assert pg.evaluate(box) == fitted
        _key(pg, "Control+y")
        assert pg.evaluate(box) == resized


def test_a_change_to_many_slides_is_undone_where_you_are(browser, tmp_path):
    sizes = ("()=>SemApp.deckPres().slides.flatMap(s=>s.annots||[])"
             ".filter(a=>a.style).map(a=>a.size)")
    with app(browser, tmp_path, _talk(TITLE), width=1700) as pg:
        _go(pg, 4)
        was = pg.evaluate(sizes)
        ribbon_click(pg, "#dsg-styles")
        pg.wait_for_timeout(300)
        pg.click("#dsg-scale-up")
        pg.wait_for_timeout(400)
        _key(pg, "Escape")
        bigger = pg.evaluate(sizes)
        assert all(b > a for a, b in zip(was, bigger, strict=True))
        for key, want in (("z", was), ("y", bigger), ("z", was)):
            _key(pg, f"Control+{key}")
            assert (pg.evaluate(ON), pg.evaluate(sizes)) == (4, want)
        # from a slide it did not touch, to the first it did
        _go(pg, 3)
        _key(pg, "Control+y")
        assert pg.evaluate(ON) == 1


@pytest.mark.parametrize("start,to", [(1, 3), (4, 2)],
                         ids=["further on", "further up"])
def test_a_slide_moved_and_undone_is_followed_back(
        browser, tmp_path, start, to):
    drag = """([a,b,up])=>{
      const row=n=>document.querySelector(
          '#film-list .film-row[data-idx="'+(n-1)+'"]'),
        s=row(a),t=row(b),dt=new DataTransfer(),r=t.getBoundingClientRect(),
        o={bubbles:true,cancelable:true,dataTransfer:dt,
          clientY:r.top+r.height*(up?0.2:0.8)};
      s.dispatchEvent(new DragEvent('dragstart',o));
      t.dispatchEvent(new DragEvent('dragover',o));
      t.dispatchEvent(new DragEvent('drop',o));
      s.dispatchEvent(new DragEvent('dragend',o));}"""
    ids = ["s1", "s2", "s3", "s4"]
    with app(browser, tmp_path, _talk(TITLE)) as pg:
        _go(pg, start)
        pg.evaluate(drag, [start, to, to < start])
        pg.wait_for_timeout(500)
        moved = [i for i in ids if i != ids[start - 1]]
        moved.insert(to - 1, ids[start - 1])
        assert (pg.evaluate(ON), pg.evaluate(SIDS)) == (to, moved)
        _key(pg, "Control+z")
        assert (pg.evaluate(ON), pg.evaluate(SIDS)) == (start, ids)
        _key(pg, "Control+y")
        assert (pg.evaluate(ON), pg.evaluate(SIDS)) == (to, moved)


def test_a_change_on_another_slide_is_shown(browser, tmp_path):
    with app(browser, tmp_path, _talk(TITLE)) as pg:
        _go(pg, 3)
        _nudge(pg)
        _go(pg, 1)
        _key(pg, "Control+z")
        assert pg.evaluate(ON) == 3


OPENS = """([t,n])=>{const d=new DataTransfer(),
    i=document.getElementById('deckfile');
  d.items.add(new File([t],n));i.files=d.files;
  i.dispatchEvent(new Event('change',{bubbles:true}));}"""
ASKED = """()=>{const d=document.getElementById('ask-dlg');
  return !d||d.hidden?'':d.querySelector('#ask-t').textContent;}"""


def test_a_file_that_was_only_looked_at_asks_nothing(browser, tmp_path):
    """Its title slide drawn and the Style system opened over a box with a
    style: the same file opened again is the one that is here. After a real
    change it asks."""
    rec = [{"name": "away", "slides": [_slide("w", _text("w", "Away"))]}]
    came = {**_talk(TITLE)[0], "name": "sent"}
    text = json.dumps({"junoview": 1, "presentations": [came]})

    def opened() -> str:
        pg.evaluate(OPENS, [text, "sent.junoview.html"])
        pg.wait_for_timeout(1300)
        return pg.evaluate(ASKED)

    with app(browser, tmp_path, rec, name="away", width=1700) as pg:
        assert opened() == ""
        _go(pg, 2)
        _go(pg, 1)
        pg.mouse.click(*pg.evaluate(MIDDLE))
        pg.wait_for_timeout(300)
        ribbon_click(pg, "#dsg-design-btn")
        pg.wait_for_selector("#deck-design .dg-ctrls")
        assert not pg.evaluate("()=>Object.keys(SemApp.deckPres().styles||{})"
                               ".length")
        _key(pg, "Escape")
        assert pg.evaluate("()=>document.getElementById('dc-undo').disabled")
        assert opened() == ""
        _nudge(pg)
        assert opened() == "“sent” is already here"


def test_a_style_changed_in_the_style_system_is_an_edit(browser, tmp_path):
    """Its record is made by the first change, goes with Undo, and is gone
    again when the style is put back as it started."""
    style = "()=>JSON.stringify((SemApp.deckPres().styles||{}).title||null)"
    press = """t=>[...document.querySelectorAll('#deck-design .dg-b')]
      .find(b=>b.textContent.trim()===t).click()"""
    with app(browser, tmp_path, _talk(TITLE), width=1700) as pg:
        pg.mouse.click(*pg.evaluate(MIDDLE))
        pg.wait_for_timeout(300)
        ribbon_click(pg, "#dsg-design-btn")
        pg.wait_for_selector("#deck-design .dg-ctrls")
        assert pg.evaluate(style) == "null"
        pg.evaluate(press, "Italic")
        pg.wait_for_timeout(400)
        assert pg.evaluate(style) == '{"i":1}'
        assert pg.evaluate("()=>SemApp.deckPres().slides[0].annots[0].i") == 1
        pg.evaluate(press, "Reset appearance")
        pg.wait_for_timeout(400)
        assert pg.evaluate(style) == "null"
        _key(pg, "Control+z")
        assert pg.evaluate(style) == '{"i":1}'
        _key(pg, "Control+z")
        assert pg.evaluate(style) == "null"
        assert pg.evaluate("()=>document.getElementById('dc-undo').disabled")


PAD = """()=>[SemApp.deckPres().pad||[],[...document.querySelectorAll(
  '#np-padlist .np-note')]].map(l=>l.map(n=>n.t?n.title+'/'+n.body
  :n.querySelector('.np-ntitle').value+'/'
   +n.querySelector('.np-nbody').value))"""
WORDS = "()=>SemApp.deckPres().slides[0].annots[0].x"


def test_a_note_of_the_scratchpad_comes_back(browser, tmp_path):
    with app(browser, tmp_path, _talk(_slide("s2", BOOK))) as pg:
        moved = _nudge(pg)
        pg.evaluate("()=>document.querySelector('#notes-btn').click()")
        pg.wait_for_selector("#np-tabs [data-np=pad]")
        pg.click("#np-tabs [data-np=pad]")
        pg.click("#np-addnote")
        pg.click("#np-padlist .np-ntitle")
        pg.keyboard.type("Ask")
        pg.click("#np-padlist .np-nbody")
        pg.keyboard.type("who has the clicker?")
        pg.click("#np-padlist .np-nx")
        pg.wait_for_timeout(300)
        assert pg.evaluate(PAD) == [[], []]
        # the note deleted, its words, its title, the note made: one each
        for left in ("Ask/who has the clicker?", "Ask/", "/", None):
            _key(pg, "Control+z")
            want = [] if left is None else [left]
            assert pg.evaluate(PAD) == [want, want], left
            assert pg.evaluate(WORDS) == moved, left
        # ...and only then the slide
        _key(pg, "Control+z")
        assert pg.evaluate(WORDS) == 5
        for left in ([], ["/"], ["Ask/"], ["Ask/who has the clicker?"], []):
            _key(pg, "Control+Shift+z")
            assert pg.evaluate(PAD) == [left, left], left


def test_the_notes_about_the_talk_are_one_step(browser, tmp_path):
    says = "()=>[SemApp.deckPres().notes||'',"\
           "document.querySelector('#np-decknotes').value]"
    with app(browser, tmp_path, _talk(_slide("s2", BOOK))) as pg:
        moved = _nudge(pg)
        pg.evaluate("()=>document.querySelector('#notes-btn').click()")
        pg.wait_for_selector("#np-tabs [data-np=deck]")
        pg.click("#np-tabs [data-np=deck]")
        pg.click("#np-decknotes")
        pg.keyboard.type("Cut the last part if late")
        pg.click("#np-tabs [data-np=deck]")
        _key(pg, "Control+z")
        assert pg.evaluate(says) == ["", ""]
        assert pg.evaluate(WORDS) == moved
        _key(pg, "Control+Shift+z")
        assert pg.evaluate(says) == ["Cut the last part if late"] * 2


def test_the_way_into_a_presentation_is_undone(browser, tmp_path):
    xfer = "()=>[SemApp.deckPres().xfer||null,"\
           "document.querySelector('#pz-xcard').checked]"
    with app(browser, tmp_path, _talk(_slide("s2", BOOK))) as pg:
        moved = _nudge(pg)
        ribbon_click(pg, "#pz-settings")
        pg.wait_for_selector("#pz-xcard", state="attached")
        pg.evaluate("()=>document.querySelector('#pz-xcard').click()")
        pg.wait_for_timeout(300)
        assert pg.evaluate(xfer) == [{"card": 1}, True]
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        _key(pg, "Control+z")
        assert (pg.evaluate(xfer), pg.evaluate(WORDS)) == (
            [None, False], moved)
        _key(pg, "Control+Shift+z")
        assert pg.evaluate(xfer) == [{"card": 1}, True]
