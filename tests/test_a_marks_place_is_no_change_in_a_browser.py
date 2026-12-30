"""A mark is where the thing it is on is, in Chromium against the real app, so
its place is no change of its own.

* a window of another size moves none, and the file stays as it is;
* a hair by hand is kept and undone, and is not by hand with its object;
* the same file drawn in two windows is one file: opened again it asks
  nothing, merging offers nothing, and History has no difference;
* what somebody did to a mark is offered and named, and one that is taken
  comes as it is drawn there;
* taken words bring the mark, and the focus, on them to the same ones.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import copy
import json

import pytest

from app_browser_helpers import app, chromium
from test_history_names_every_change_in_a_browser import _checkpoint, _history


def _text(oid, y, words, **k):
    return {"k": "text", "oid": oid, "x": 10, "y": y, "w": 50, "size": 5,
            "text": words, **k}


def _mark(oid, on, form="circle", **k):
    return {"k": "draw", "oid": oid, "x": 1, "y": 1, "w": 5, "h": 5,
            "pts": [[0, .5], [1, .5]], "color": "#e03131",
            "mk": {"f": form, "on": on, "n": 5, **k}}


#: marks on a whole box, on a word, on a table and on a shape
MARKS = [
    _text("box", 8, "Costs fell\nin every\nregion"),
    _text("say", 45, "Revenue grew in every region", bg=0),
    {"k": "table", "oid": "tab", "x": 64, "y": 8, "w": 28, "size": 3,
     "rows": [["Region", "N"], ["North", "19"], ["South", "16"]]},
    {"k": "rect", "oid": "sq", "x": 66, "y": 60, "w": 20, "h": 20,
     "color": "#1f5fa8"},
    _mark("mbox", "box"), _mark("msay", "say", t=[0, 7], w="Revenue"),
    _mark("mtab", "tab", "box"), _mark("msq", "sq", "under")]
FILE = """()=>JSON.parse(JSON.stringify(SemApp.deckPres()))"""
MERGE = """([v,p])=>{const r=SemDeckMerge.merge(v,'s1',p);return {
  rows:r.rows.filter(w=>w.st!=='same').map(w=>[w.id,w.say,w.a||'',w.t||'']),
  annots:Object.fromEntries(r.slide.annots.map(a=>[a.oid,a]))};}"""


def _deck(annots, **k):
    return {"name": "talk", "slides": [
        {"sid": "s1", "layout": "blank", "panes": [],
         "annots": copy.deepcopy(annots)}], **k}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _by(deck):
    return {a["oid"]: a for a in deck["slides"][0]["annots"]}


def _merge(pg, base, mine, theirs, pick="theirs"):
    return pg.evaluate(MERGE, [
        {"base": base, "mine": mine, "theirs": theirs}, pick])


def _size(pg, w, h):
    pg.set_viewport_size({"width": w, "height": h})
    pg.wait_for_timeout(700)


def _done(pg, js):
    """The file once ``js`` was done to its objects, by name, and the page
    was drawn again."""
    pg.evaluate("j=>{const by={};SemApp.deckPres().slides[0].annots"
                ".forEach(a=>{by[a.oid]=a;});(0,eval)('('+j+')')(by);}", js)
    _size(pg, 1310, 820)
    _size(pg, 1300, 820)
    return pg.evaluate(FILE)


def test_a_window_of_another_size_moves_none(browser, tmp_path):
    with app(browser, tmp_path, [_deck(MARKS)]) as pg:
        was = pg.evaluate(FILE)
        assert all("b" in _by(was)[m]["mk"] for m in
                   ("mbox", "msay", "mtab", "msq"))
        for w, h in ((1024, 700), (1500, 900), (1180, 760), (1300, 820)):
            _size(pg, w, h)
            assert pg.evaluate(FILE) == was, (w, h)


@pytest.mark.parametrize("mark, on", [("mbox", "box"), ("msay", "say"),
                                      ("msq", "sq")])
def test_a_hair_by_hand_is_kept_and_undone(browser, tmp_path, mark, on):
    press = """ids=>{const l=document.querySelector('#deck-stage .annot-layer'),
        an=SemApp.deckPres().slides[0].annots;
      ids.forEach((o,j)=>{const e=l.querySelector('.an-item[data-idx="'
          +an.findIndex(a=>a.oid===o)+'"]'),t=e.querySelector('.mk-hit')||e,
          r=e.getBoundingClientRect();
        ['mousedown','mouseup','click'].forEach(k=>t.dispatchEvent(
          new MouseEvent(k,{bubbles:true,cancelable:true,shiftKey:j>0,
            clientX:r.x+2,clientY:r.y+2})));});}"""
    with app(browser, tmp_path, [_deck(MARKS)]) as pg:
        was = _by(pg.evaluate(FILE))
        pg.evaluate(press, [mark])
        pg.keyboard.press("Control+ArrowRight")      # a tenth of a per cent
        pg.wait_for_timeout(600)
        now = _by(pg.evaluate(FILE))
        assert abs(now[mark]["x"] - was[mark]["x"] - 0.1) < 0.002
        assert now[mark]["mk"]["p"] and now[on] == was[on]
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(400)
        assert _by(pg.evaluate(FILE))[mark] == was[mark]
        # by its object it goes along, and is nowhere of its own
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        pg.evaluate(press, [on, mark])
        for _ in range(4):
            pg.keyboard.press("Control+ArrowRight")
        pg.wait_for_timeout(600)
        now = _by(pg.evaluate(FILE))
        assert abs(now[on]["x"] - was[on]["x"] - 0.4) < 0.002
        assert abs(now[mark]["x"] - was[mark]["x"] - 0.4) < 0.21
        assert "p" not in now[mark]["mk"]


def test_drawn_in_two_windows_it_is_one_file(browser, tmp_path):
    with app(browser, tmp_path, [_deck(MARKS)]) as pg:
        wide = pg.evaluate(FILE)
    with app(browser, tmp_path, [_deck(MARKS)], width=1024, height=700) as pg:
        low = pg.evaluate(FILE)
        # (they are drawn a hair apart, or there is nothing to see here)
        assert _by(low)["mbox"]["mk"]["b"] != _by(wide)["mbox"]["mk"]["b"]
        for base, mine, theirs in ((wide, wide, low), (low, wide, low),
                                   (None, low, wide)):
            assert _merge(pg, base, mine, theirs)["rows"] == []
        # opened again, the file of the other window is the one here
        pg.evaluate("""b=>{const d=new DataTransfer(),
            i=document.getElementById('deckfile');
          d.items.add(new File([Uint8Array.from(atob(b),
            c=>c.charCodeAt(0))],'talk.json'));
          i.files=d.files;
          i.dispatchEvent(new Event('change',{bubbles:true}));}""",
                    base64.b64encode(json.dumps(wide).encode()).decode())
        pg.wait_for_timeout(1200)
        assert pg.evaluate("""()=>{const d=document.getElementById('ask-dlg');
          return !d||d.hidden;}""")
        assert pg.evaluate("SemApp.deckNames().map(d=>d.name)") == ["talk"]
        # and History has no difference
        _checkpoint(pg)
        pg.evaluate("a=>{SemApp.deckPres().slides[0].annots=a;}",
                    wide["slides"][0]["annots"])
        assert _history(pg) == []


#: what is done to a mark, what the merge says of it (and the words it was on
#: and is on, where those changed), and what History calls it
DONE = [
    ("o=>{o.msay.x+=8;o.msay.y+=5;}", ["msay/words/theirs", "moved", "", ""],
     "circle moved"),
    ("o=>{o.msay.mk.t=[16,21];o.msay.mk.w='every';}",
     ["msay/words/theirs", "", "Revenue", "every"], "circle changed"),
    ("o=>{o.mbox.mk.f='hl';o.mbox.color='#ffd43b';}",
     ["mbox/words/theirs", "", "", ""],
     "highlight colour red \N{RIGHTWARDS ARROW} #ffd43b"),
    ("o=>{o.mbox.color='#1f5fa8';}",
     ["mbox/look/theirs", "colour red \N{RIGHTWARDS ARROW} #1f5fa8", "", ""],
     "circle colour red \N{RIGHTWARDS ARROW} #1f5fa8"),
    ("o=>{o.mbox.mk.stay=1;}", ["mbox/words/theirs", "", "", ""],
     "circle changed")]


def test_what_is_done_to_a_mark_is_offered_and_named(browser, tmp_path):
    with app(browser, tmp_path, [_deck(MARKS)]) as pg:
        base = pg.evaluate(FILE)
        _checkpoint(pg)
        for js, row, said in DONE:
            theirs = _done(pg, js)
            got = _merge(pg, base, base, theirs)
            assert row in got["rows"], (js, got["rows"])
            assert {r[0].split("/")[0] for r in got["rows"]} == {
                row[0].split("/")[0]}
            # taken, it is as it is drawn there
            assert got["annots"] == _by(theirs), js
            assert any(said in line for line in _history(pg)), (
                said, _history(pg))
            pg.keyboard.press("Escape")
            _done(pg, "o=>{SemApp.deckPres().slides[0].annots="
                  + json.dumps(base["slides"][0]["annots"]) + ";}")
        # its words or its box moved it: that is what is offered
        theirs = _done(pg, "o=>{o.say.text='The whole '+o.say.text;"
                       "o.box.x=20;o.box.y=20;}")
        assert _by(theirs)["mbox"]["mk"]["b"] != _by(base)["mbox"]["mk"]["b"]
        got = _merge(pg, base, base, theirs)
        assert [r[0] for r in got["rows"]] == [
            "box/place/theirs", "say/words/0"]


def test_words_that_are_taken_bring_what_is_on_them(browser, tmp_path):
    deck = _deck([
        _text("t", 20, "profit up, profit down", bg=0, w=70,
              focus={"type": "zoom", "order": 0, "t": [11, 17],
                     "w": "profit"}),
        _mark("m", "t", t=[11, 17], w="profit")])
    with app(browser, tmp_path, [deck]) as pg:
        base = pg.evaluate(FILE)
        assert _by(base)["m"]["mk"]["t"] == [11, 17]
        # on the second of the two, with a lot put in before it
        theirs = _done(pg, "o=>{o.t.text='In the second half of the year, '"
                       "+o.t.text;}")
        assert _by(theirs)["m"]["mk"]["t"] == [43, 49]
        mine = copy.deepcopy(base)
        _by(mine)["t"]["x"] = 15
        got = _merge(pg, base, mine, theirs)["annots"]
        assert got["t"]["x"] == 15 and got["t"]["text"].startswith("In the")
        assert got["m"]["mk"]["t"] == got["t"]["focus"]["t"] == [43, 49]
        # the words here kept, they are where they were
        got = _merge(pg, base, mine, theirs, {})["annots"]
        assert got["m"]["mk"]["t"] == got["t"]["focus"]["t"] == [11, 17]
