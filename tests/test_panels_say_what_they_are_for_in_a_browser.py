"""The editor's small panels are laid out to be read, and say what they are
for while there is nothing in them yet: the quick notes, the kept versions,
the paragraph settings, the kinds of text box, AutoCorrect's list and a
chart's series."""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium, need_browser
from decks_browser_helpers import ribbon_click
from objects_browser_helpers import talk, words

need_browser()

SHOWN = """q=>[...document.querySelectorAll(q)].some(
  e=>e.checkVisibility({visibilityProperty:true}))"""
TEXT = "q=>document.querySelector(q).innerText.replace(/\\s+/g,' ').trim()"
#: what of a panel stands past its own edge: its words, and by how much
PAST = """q=>{const p=document.querySelector(q),b=p.getBoundingClientRect();
  return [...p.querySelectorAll('button,input,select,span,label')]
    .map(e=>[e,e.getBoundingClientRect()])
    .filter(([e,r])=>r.width&&r.right>b.right+1)
    .map(([e,r])=>[(e.innerText||e.id||e.tagName).trim(),
      Math.round(r.right-b.right)]);}"""
CHART = {"k": "chart", "ct": "bar", "x": 10, "y": 10, "w": 70, "h": 70,
         "cats": ["A", "B", "C"], "series": [
             {"name": "Temperature in the upper ocean", "ys": [1, 2, 3]},
             {"name": "Salt", "ys": [3, 2, 1]}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _tab(pg, pane: str) -> None:
    pg.click(f'.pane-tab[data-pane="{pane}"]')
    pg.wait_for_timeout(500)


def test_quick_notes_say_how_to_begin_and_nothing_more(browser, tmp_path):
    """With no notes yet there is nothing to search and no graph to draw."""
    with app(browser, tmp_path, talk([words(10, 10, 60)])) as pg:
        _tab(pg, "jnpane")
        said = pg.evaluate(TEXT, "#jnpane")
        assert "No notes yet" in said
        assert "Add note writes one here" in said
        for gone in ('#jnpane input[type="search"]', "#jnpane .jn-graphb"):
            assert not pg.evaluate(SHOWN, gone), gone
        # the first note brings the search with it
        pg.locator("#jnpane button:has-text('Add note')").last.click()
        pg.wait_for_timeout(400)
        pg.keyboard.type("Ring the workshop")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(700)
        if not pg.evaluate(SHOWN, "#jnpane"):
            _tab(pg, "jnpane")
        assert "Ring the workshop" in pg.evaluate(TEXT, "#jnpane")
        assert pg.evaluate(SHOWN, "#jnpane input")


def test_the_only_version_is_called_that(browser, tmp_path):
    """One version is the file as it is: nothing to go back to, and nothing
    to read it against."""
    with app(browser, tmp_path, talk([words(10, 10, 60)])) as pg:
        # (a first change, so that there is a version to show)
        pg.evaluate("()=>document.getElementById('dc-save').click()")
        pg.wait_for_timeout(900)
        ribbon_click(pg, "#hm-history")
        pg.wait_for_selector("#deck-history")
        pg.wait_for_timeout(1200)
        n = pg.evaluate("()=>document.querySelectorAll('#dh-list .dh-snap')"
                        ".length")
        said = pg.evaluate(TEXT, "#deck-history")
        assert n == 1, said
        assert "This is the only version so far." in said
        assert "Go back" not in said


def test_a_checkpoint_is_shown_as_it_is_made(browser, tmp_path):
    """...against the version before it, and as where the file is: nothing
    of it is there to go back to or to bring over."""
    with app(browser, tmp_path, talk([words(10, 10, 60)])) as pg:
        pg.evaluate("()=>document.getElementById('dc-save').click()")
        pg.wait_for_timeout(900)
        pg.click('.annot-layer .an-item[data-idx="0"]')
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(300)
        ribbon_click(pg, "#hm-history")
        pg.wait_for_selector("#deck-history #dh-list .dh-snap")
        pg.click("#deck-history button:has-text('Save a checkpoint')")
        pg.wait_for_selector("#ask-dlg:not([hidden])")
        pg.keyboard.type("Before the talk")
        pg.keyboard.press("Enter")
        pg.wait_for_function("""()=>/Before the talk/.test(
          (document.querySelector('#deck-history .dh-head2')||{}).innerText
          ||'')""", timeout=8000)
        said = pg.evaluate(TEXT, "#deck-history .dh-head2")
        assert "Go back" not in said and "Merge" not in said, said
        on = pg.evaluate("()=>(document.querySelector('#dh-list .dh-snap."
                         "on,#dh-list .dh-snap[aria-selected=true]')||{})"
                         ".innerText||''")
        assert "Before the talk" in on


@pytest.mark.parametrize("width", [1300, 1000])
def test_the_paragraph_settings_stay_inside_their_window(browser, tmp_path,
                                                         width):
    with app(browser, tmp_path, talk([words(10, 10, 60)]), width=width) as pg:
        pg.click('.annot-layer .an-item[data-idx="0"]')
        pg.wait_for_timeout(300)
        ribbon_click(pg, "#fmt-para")
        pg.wait_for_selector("#fmt-para-menu:not([hidden])")
        assert pg.evaluate(PAST, "#fmt-para-menu") == []


def test_the_kinds_of_text_box_are_tiles_of_one_size(browser, tmp_path):
    with app(browser, tmp_path, talk([words(10, 10, 60)])) as pg:
        pg.click("#rbn-tab-text")
        pg.wait_for_timeout(300)
        pg.click("#tx-strip-more")
        pg.wait_for_selector("#tx-strip-all")
        pg.wait_for_timeout(300)
        wide = pg.evaluate("""()=>[...document.querySelectorAll(
          '#tx-strip-all .fx-strip>button')].filter(
          b=>b.getClientRects().length).map(
          b=>Math.round(b.getBoundingClientRect().width))""")
        assert len(wide) > 4
        assert max(wide) - min(wide) <= 1, wide
        assert pg.evaluate(PAST, "#tx-strip-all") == []


def test_autocorrect_shows_each_pair_whole(browser, tmp_path):
    with app(browser, tmp_path, talk([words(10, 10, 60)])) as pg:
        ribbon_click(pg, "#tx-autocorrect")
        pg.wait_for_selector(".ac-pop")
        pg.wait_for_timeout(300)
        cut = pg.evaluate("""()=>[...document.querySelectorAll(
          '.ac-pop .ac-pair>span')].filter(e=>e.clientWidth
          &&e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)""")
        assert cut == []
        # what is typed is shown as typed: -> is not drawn as an arrow
        assert pg.evaluate("""()=>getComputedStyle(document.querySelector(
          '.ac-pop .ac-pair')).fontVariantLigatures""") == "none"


def test_a_series_has_its_name_and_says_what_its_buttons_do(browser,
                                                            tmp_path):
    with app(browser, tmp_path, talk([CHART])) as pg:
        pg.click('.annot-layer .an-item[data-idx="0"]')
        pg.wait_for_timeout(300)
        if not pg.evaluate(SHOWN, "#chartpane"):
            ribbon_click(pg, "#fmt-chart")
            pg.wait_for_timeout(400)
        rows = pg.evaluate("""()=>[...document.querySelectorAll(
          '#chartpane .cp-series')].map(r=>({
            name:r.querySelector('.cp-name').getBoundingClientRect().width,
            top:r.querySelector('.cp-name').getBoundingClientRect().top,
            b:[...r.querySelectorAll('.cp-btn')].map(b=>[b.textContent.trim(),
              Math.round(b.getBoundingClientRect().top)])}))""")
        assert len(rows) == 2
        for r in rows:
            assert r["name"] >= 110, r
            assert [b[0] for b in r["b"]] == [
                "Shown", "Left axis", "As a line", "Trend line"]
            # Shown is beside the name; how it is drawn is on the next line
            assert abs(r["b"][0][1] - r["top"]) < 8
            assert r["b"][1][1] > r["top"] + 12
        assert pg.evaluate(PAST, "#chartpane") == []
