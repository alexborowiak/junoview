"""The clicks of a slide as they are arranged, in Chromium with a real mouse:

* "Order on this slide" is a list that can be read and pressed, clear of the
  ribbon and the tabs at the side; its arrows move the first click too, the
  Animation pane follows at once, and the panel is always of the slide on
  screen (undo, another slide, the show);
* One per click keeps how each object comes and what leaves as another
  arrives; Fade for an object that leaves lets it leave still, and a motion
  path or a zoom for it comes while it is there;
* Quick animate says the click the next thing comes on, Enter finishes it,
  and what it moved past its exit leaves all the same; while it is on, Undo
  and the effects in the ribbon are for what is pressed in it, also when
  something else has been deleted meanwhile;
* the Story strip stays where it was scrolled to and its pictures stay while
  they are drawn again, through an undo too, and it is back after a show.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _box(name, y, colour="#3366cc", x=10, **more):
    return {"k": "rect", "x": x, "y": y, "w": 20, "h": 18, "name": name,
            "color": colour, "fill": 1, **more}


def _in(order, kind="fade", **more):
    return {"type": kind, "order": order, **more}


def _deck(*slides, **more):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "panes": [], "annots": list(a)} for a in slides],
        **more}]


def _tab(pg, t):
    pg.click(f".rbn-tab[data-tab={t}]")
    pg.wait_for_timeout(250)


def _page_menu(pg, *names, at=(70, 92)):
    """right-click an empty part of the page, and walk the menu"""
    r = pg.locator("#deck-stage .annot-layer").first.bounding_box()
    pg.mouse.click(r["x"] + r["width"] * at[0] / 100,
                   r["y"] + r["height"] * at[1] / 100, button="right")
    for n in names:
        pg.locator("button:visible", has_text=n).last.click()
        pg.wait_for_timeout(250)


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#rd-order .rd-lab')]"
                       ".map(e=>e.textContent)")


def _pane(pg):
    """[click, what comes] of each row of the Animation pane"""
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#animpane .anim-step')].map(r=>[
      r.querySelector('.anim-num').textContent,
      r.querySelector('.anim-name').textContent])""")


BOXES = [_box("Blue", 10, anim=_in(0)), _box("Orange", 40, anim=_in(1)),
         _box("Green", 70, anim=_in(2))]


def test_the_order_panel_reads_and_its_arrows_move_the_clicks(
        browser, tmp_path):
    two = [_box("Violet", 10), _box("Yellow", 50)]
    with app(browser, tmp_path, _deck(BOXES, two)) as pg:
        _tab(pg, "animation")
        pg.click("#vw-anim")
        _page_menu(pg, "This slide", "Order on this slide")
        p = pg.locator("#rd-order").bounding_box()
        tabs = pg.locator("#pane-tabs .pane-tab").first.bounding_box()
        rib = pg.locator("#deck-stagewrap").bounding_box()
        assert p["y"] >= rib["y"] and p["x"] + p["width"] <= tabs["x"]
        # every row is its own line: its name is seen, its arrows at the end
        for r in pg.locator("#rd-order .rd-row").all():
            n = r.locator(".rd-lab").bounding_box()
            b = r.locator("button").first.bounding_box()
            assert n["width"] > 90 and n["x"] + n["width"] <= b["x"]
        assert _rows(pg) == ["Blue", "Orange", "Green"]
        assert _pane(pg) == [["1", "Blue"], ["2", "Orange"], ["3", "Green"]]
        assert "moves its click too" in pg.inner_text("#rd-order")

        down = pg.locator("#rd-order .rd-row").first.locator("button").last
        down.click()
        pg.wait_for_timeout(300)
        assert _rows(pg) == ["Orange", "Blue", "Green"]
        assert _pane(pg) == [["1", "Orange"], ["2", "Blue"], ["3", "Green"]]
        # the next row's arrow is not under "Back to automatic"
        pg.locator("#rd-order .rd-row").nth(1).locator("button").last.click()
        pg.wait_for_timeout(300)
        assert _rows(pg) == ["Orange", "Green", "Blue"]

        pg.keyboard.press("Control+z")
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(400)
        assert _rows(pg) == ["Blue", "Orange", "Green"]
        pg.keyboard.press("Control+y")
        pg.wait_for_timeout(300)
        pg.locator("#rd-order .rd-reset").click()
        pg.wait_for_timeout(300)
        assert _pane(pg) == [["1", "Blue"], ["2", "Orange"], ["3", "Green"]]
        assert not pg.locator("#rd-order .rd-reset:visible").count()
        pg.locator("#film-list .film-row").nth(1).click()
        pg.wait_for_timeout(400)
        assert _rows(pg) == ["Violet", "Yellow"]
        # nothing here comes on a click
        assert "click" not in pg.inner_text("#rd-order")
        pg.keyboard.press("F5")
        pg.wait_for_timeout(700)
        assert not pg.locator("#rd-order").count()


def test_the_order_of_a_board_is_not_called_a_slides(browser, tmp_path):
    rec = {"name": "talk", "kind": "starboard", "slides": [
        {"layout": "blank", "panes": [], "annots": BOXES[:2]}]}
    with app(browser, tmp_path, [rec]) as pg:
        _page_menu(pg, "This board", "Order on the board", at=(60, 60))
        words = pg.inner_text("#rd-order")
        assert "Order on the board" in words and "slide" not in words
        assert "click" not in words and _rows(pg) == ["Blue", "Orange"]


def _stops(pg):
    """what is there after each press of Space, by the objects' places"""
    pg.keyboard.press("F5")
    pg.wait_for_timeout(700)
    got = []
    for _ in range(12):
        got.append(pg.evaluate("""()=>[...document.querySelectorAll(
          '#deck-stage .annot-layer .an-item')].filter(e=>{
          const c=getComputedStyle(e);
          return c.visibility!=='hidden'&&+c.opacity>0.5;})
          .map(e=>e.dataset.idx).join('')"""))
        end = pg.evaluate("""()=>{const e=document.querySelector('#show-end');
          return !!e&&!e.hidden;}""")
        if end:
            break
        pg.keyboard.press("Space")
        pg.wait_for_timeout(450)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    return got[:-1]


SWAP = [_box("Blue", 10, anim=_in(0), out=2), _box("Orange", 30, anim=_in(2)),
        _box("Green", 50, anim=_in(1, "wipe", dir="r", dur=0.3))]


def test_one_per_click_keeps_what_was_with_each(browser, tmp_path):
    with app(browser, tmp_path, _deck(SWAP)) as pg:
        _tab(pg, "animation")
        pg.click("#vw-anim")
        pg.evaluate("document.getElementById('anim-stagger').click()")
        pg.wait_for_timeout(300)
        # Blue leaves as Orange arrives, on the second click now
        assert _pane(pg) == [["1", "Blue"], ["2", "Blue"], ["2", "Orange"],
                             ["3", "Green"]]
        assert _stops(pg) == ["", "0", "1", "12"]
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        assert _pane(pg)[1] == ["2", "Green"]


def test_an_entrance_for_what_leaves_comes_before_it_goes(
        browser, tmp_path):
    one = [_box("Blue", 10, out=0), _box("Orange", 12, x=12, anim=_in(0))]
    with app(browser, tmp_path, _deck(one)) as pg:
        _tab(pg, "animation")
        pg.click("#vw-anim")
        r = pg.locator("#deck-stage .an-item[data-idx='0']").bounding_box()
        pg.mouse.click(r["x"] + 5, r["y"] + 5)
        pg.click("#anim-strip [data-effect=fade]")
        pg.wait_for_timeout(900)
        assert _stops(pg) == ["", "0", "1"]


@pytest.mark.parametrize("door, what", [
    ("#anim-mop", "Line"), ("#anim-point", "Zoom in")])
def test_what_is_done_to_something_that_leaves_is_seen(
        browser, tmp_path, door, what):
    """given to two at once, one of which leaves: one click, for both"""
    two = [_box("Blue", 10, anim=_in(0), out=1),
           _box("Orange", 10, x=50, anim=_in(0)),
           _box("Green", 60, anim=_in(2))]
    with app(browser, tmp_path, _deck(two)) as pg:
        _tab(pg, "animation")
        pg.click("#vw-anim")
        for i, how in ((0, []), (1, ["Shift"])):
            r = pg.locator(f"#deck-stage .an-item[data-idx='{i}']")
            r.click(position={"x": 9, "y": 9}, modifiers=how)
        pg.click(door)
        pg.locator("button:visible", has_text=what).last.click()
        pg.wait_for_timeout(1500)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        assert _pane(pg) == [
            ["1", "Blue"], ["1", "Orange"], ["2", "Blue"], ["2", "Orange"],
            ["3", "Blue"], ["4", "Green"]]


def test_quick_animate_says_the_click_and_loses_no_exit(browser, tmp_path):
    swap = [*SWAP, _box("Violet", 70)]
    with app(browser, tmp_path, _deck(swap)) as pg:
        _tab(pg, "animation")
        pg.click("#anim-seq")
        pg.wait_for_timeout(300)

        def says():
            return pg.inner_text("#animpane .cfg-seqwhat")

        def press(i):
            pg.click(f"#deck-stage .an-item[data-idx='{i}']")
            pg.wait_for_timeout(200)
        # three clicks are there: the next is the fourth
        assert says() == "Press what appears on click 4"
        press(3)
        assert says() == "Press what appears on click 5"
        # Blue, which left as Orange came, comes after it
        press(0)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        assert not pg.locator("#animpane .cfg-seqwhat").count()
        rows = [["1", "Green"], ["2", "Orange"], ["3", "Violet"],
                ["4", "Blue"], ["5", "Blue"]]
        assert _pane(pg) == rows
        assert _stops(pg) == ["", "2", "12", "123", "0123", "123"]


CUT = """s=>[...document.querySelectorAll(s)].filter(e=>
  e.getClientRects().length&&e.scrollWidth>e.clientWidth)
  .map(e=>e.textContent)"""


def test_quick_animate_has_undo_and_the_ribbon_to_itself(browser, tmp_path):
    three = [_box("Blue", 10), _box("Orange", 40), _box("Green", 70)]
    with app(browser, tmp_path, _deck(three)) as pg:
        def press(i):
            pg.click(f"#deck-stage .an-item[data-idx='{i}']",
                     position={"x": 9, "y": 9})
            pg.wait_for_timeout(200)

        def undo():
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(400)

        def blue():
            """how far along the page it is, in hundredths"""
            page, it = (pg.locator(q).first.bounding_box() for q in (
                "#deck-stage .annot-layer",
                "#deck-stage .an-item[data-idx='0']"))
            return round((it["x"] - page["x"]) / page["width"] * 100, 1)
        was = blue()
        press(0)
        pg.keyboard.press("Shift+ArrowRight")      # an edit of its own
        pg.wait_for_timeout(900)
        moved = blue()
        assert moved > was
        _tab(pg, "animation")
        pg.click("#anim-seq")
        pg.wait_for_timeout(300)
        # no chip's name is cut short
        assert pg.locator("#animpane .cfg-chip").count() > 9
        assert pg.evaluate(CUT, "#animpane .cfg-chip>span") == []
        # an effect of the ribbon is the next one's, not the selection's
        pg.click("#anim-strip [data-effect=rise]")
        pg.wait_for_timeout(300)
        assert _pane(pg) == []
        press(1)
        press(2)
        assert _pane(pg) == [["1", "Orange"], ["2", "Green"]]
        assert pg.locator("#animpane .anim-tag").all_inner_texts() == [
            "Float in", "Float in"]
        # Undo takes back the last press and nothing before it
        undo()
        assert _pane(pg) == [["1", "Orange"]] and blue() == moved
        press(0)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        assert _pane(pg) == [["1", "Orange"], ["2", "Blue"]]
        # finished, it is one step (what it changed is selected: a row
        # with no click, to animate it from)
        undo()
        assert all(n == "\u2013" for n, _ in _pane(pg)) and blue() == moved
        # with nothing pressed, Undo ends it
        pg.click("#anim-seq")
        pg.wait_for_timeout(300)
        undo()
        assert not pg.locator("#animpane .cfg-seqwhat").count()
        assert blue() == moved
        undo()
        assert blue() == was


LONG = [_box(f"Box {i + 1}", 20 + i // 11 * 30, x=4 + 8 * (i % 11),
             anim=_in(i)) for i in range(12)]
ROW = """()=>{const r=document.querySelector('.story-row'),
  on=r.querySelector('.story-stop.on');
  return [Math.round(r.scrollLeft),on&&on.dataset.stop];}"""


def _story(pg, stop, far=0):
    """the Story strip, scrolled along, with a click lit"""
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_selector("#story-strip .story-stop[data-stop='1']")
    pg.evaluate("x=>{document.querySelector('.story-row').scrollLeft=x;}",
                far)
    pg.wait_for_timeout(400)
    pg.click(f"#story-strip .story-stop[data-stop='{stop}']")
    pg.wait_for_timeout(400)


def test_the_story_stays_where_it_was(browser, tmp_path):
    with app(browser, tmp_path, _deck(LONG, BOXES)) as pg:
        _story(pg, 8, far=900)
        was = pg.evaluate(ROW)
        assert was[0] > 600 and was[1] == "8"
        pg.click("#deck-stage .an-item[data-idx='7']", position={
            "x": 9, "y": 9})
        # how many of the cards in sight have no picture, frame by frame
        pg.evaluate("""()=>{window.__bare=0;const t=performance.now();
          (function f(){const r=document.querySelector('.story-row'),
            w=r.getBoundingClientRect();
            window.__bare=Math.max(window.__bare,[...r.children].filter(c=>{
              const b=c.getBoundingClientRect();
              return b.right>w.left&&b.left<w.right
                &&!c.querySelector('.story-pic').firstChild;}).length);
            if(performance.now()-t<1200) requestAnimationFrame(f);})();}""")
        pg.click("#story-out")
        pg.wait_for_timeout(1300)
        assert pg.evaluate(ROW) == was
        # (the click it leaves on is a new card, drawn a frame later)
        assert pg.evaluate("window.__bare") <= 1
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(900)
        assert pg.evaluate(ROW) == was


def test_the_story_comes_back_after_a_show_and_is_only_its_slides(
        browser, tmp_path):
    with app(browser, tmp_path, _deck(BOXES, SWAP)) as pg:
        _story(pg, 2)
        assert pg.evaluate(CUT, ".story-whole .story-cap span") == []
        pg.keyboard.press("F5")
        pg.wait_for_timeout(700)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(700)
        assert pg.evaluate(ROW)[1] == "2"
        # another slide is shown whole, and the stage says so
        pg.locator("#film-list .film-row").nth(1).click()
        pg.wait_for_timeout(600)
        assert pg.evaluate(ROW)[1] == "whole"
        assert not pg.locator(".deck.storying").count()


def test_the_story_does_not_speak_of_what_is_hidden(browser, tmp_path):
    some = [_box("Blue", 10, anim=_in(0), out=1, hide=1),
            _box("Orange", 40, anim=_in(0)), _box("Green", 70, anim=_in(1))]
    with app(browser, tmp_path, _deck(some)) as pg:
        _story(pg, 1)
        assert pg.evaluate("""()=>[...document.querySelectorAll(
          '#story-strip .story-stop')].slice(2).map(
          c=>c.querySelector('.story-cap span').textContent)""") == [
            "Orange arrives", "Green arrives"]
