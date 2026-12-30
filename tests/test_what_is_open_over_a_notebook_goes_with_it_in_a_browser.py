"""What is open over a notebook goes with it, in Chromium against the real app:

* Back, and a file chosen by the keyboard alone, leave none of it over the
  page that comes: the enlarged figure, a cell's label menu, the menus of the
  ribbon, Create slides, a tab's own menu and the note window, whose words
  are there when it is opened again;
* a window opened with a key comes up in sight, not behind the enlarged
  figure;
* the enlarged figure takes the keyboard and gives it back;
* Find and Variables wait for their notebook: neither stands over Home or a
  presentation, and both are up again with it;
* Ctrl+F at Home is left to the browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from app_browser_helpers import app, chromium

DOT = base64.b64encode(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAA"
    "AADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")).decode()
NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {},
     "source": "# Sea ice\n\nSome words about ice."},
    {"cell_type": "code", "id": "b", "metadata": {}, "execution_count": 1,
     "source": "ice = 3\nplt.plot(ice)", "outputs": [
         {"output_type": "display_data", "metadata": {},
          "data": {"image/png": DOT}}]}]}


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t0", "x": 6, "y": 10, "w": 40,
             "text": name}]}]}


RECORDS = [_talk("talk"), _talk("other")]

#: What stands over the page, by id or class.
UP = """()=>[...document.querySelectorAll('body *')].filter(e=>{
   const c=getComputedStyle(e);
   return c.position==='fixed'&&+c.zIndex>5&&e.offsetWidth&&e.offsetHeight
     &&c.visibility!=='hidden'&&e.id!=='deck'&&!e.closest('#deck');})
  .map(e=>e.id||e.className).sort()"""
#: The first of these on screen, pressed.
PRESS = """s=>{const b=[...document.querySelectorAll(s)].find(
   b=>b.getClientRects().length);
  b.scrollIntoView({block:'center'});b.click();}"""
SAYS = """t=>[...document.querySelectorAll('button')].find(
   b=>b.getClientRects().length&&b.textContent.trim().indexOf(t)===0)
  .click()"""
#: Whether what has the keyboard is what is seen at its place.
SEEN = """()=>{const a=document.activeElement;
  if(!a||a===document.body) return null;
  const r=a.getBoundingClientRect(),
    h=document.elementFromPoint(r.left+Math.min(r.width/2,40),
      r.top+Math.min(r.height/2,10));
  return !!(h&&(a.contains(h)||h.contains(a)));}"""

WINDOWS = ["the enlarged figure", "a cell's label menu", "the note window",
           "Info", "Which plots", "Export view", "Create slides",
           "a tab's menu"]


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _go(pg, where: str) -> None:
    pg.evaluate("h=>{location.hash=h}", where)
    pg.wait_for_timeout(700)


def _open(pg, which: str) -> list:
    """opens one of the notebook's windows; the names of what came up"""
    was = pg.evaluate(UP)
    if which == "a tab's menu":
        x, y = pg.evaluate("""()=>{const t=[...document.querySelectorAll(
          '#top-tabstrip *,#tabstrip *')].find(e=>e.getClientRects().length
            &&/^nb/.test(e.textContent.trim())),
          r=t.getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        pg.mouse.click(x, y, button="right")
    elif which == "the enlarged figure":
        pg.evaluate(PRESS, ".nbshell .fz-max")
    elif which == "a cell's label menu":
        pg.evaluate(PRESS, ".nbshell .cell-mark")
    elif which == "the note window":
        pg.evaluate(PRESS, ".nbshell .card-addnote")
    else:
        pg.evaluate(SAYS, which)
    pg.wait_for_timeout(450)
    up = [x for x in pg.evaluate(UP) if x not in was]
    assert up, f"{which} did not open"
    return up


@pytest.mark.parametrize("how", ["Back", "the keyboard"])
def test_none_of_it_is_left_over_the_next_page(browser, tmp_path, how):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        for which in WINDOWS:
            _go(pg, "#/home")
            _go(pg, "#/doc/nb")
            up = _open(pg, which)
            if how == "Back":
                pg.evaluate("()=>history.back()")
                pg.wait_for_timeout(800)
                assert pg.evaluate("()=>location.hash") == "#/home", which
            else:
                pg.keyboard.press("Control+k")
                pg.wait_for_timeout(400)
                assert pg.evaluate(SEEN) is True, which
                pg.keyboard.type("other")
                pg.wait_for_timeout(300)
                pg.keyboard.press("Enter")
                pg.wait_for_timeout(900)
                assert pg.evaluate("()=>SemApp.deckPres().name") == "other"
            left = [x for x in pg.evaluate(UP) if x in up]
            assert left == [], which


def test_the_words_of_a_note_are_kept(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        _go(pg, "#/home")
        _go(pg, "#/doc/nb")
        _open(pg, "the note window")
        pg.keyboard.type("zebra")
        pg.evaluate("()=>history.back()")
        pg.wait_for_timeout(800)
        _go(pg, "#/doc/nb")
        _open(pg, "the note window")
        assert pg.evaluate(
            "()=>document.getElementById('note-dlg-src').value") == "zebra"


@pytest.mark.parametrize("key", ["Control+k", "Control+o", "Alt+Shift+N",
                                 "F1", "Control+f"])
def test_a_key_opens_nothing_behind_the_enlarged_figure(
        browser, tmp_path, key):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        _go(pg, "#/doc/nb")
        _open(pg, "the enlarged figure")
        pg.keyboard.press(key)
        pg.wait_for_timeout(600)
        assert pg.evaluate("()=>document.activeElement!==document.body")
        assert pg.evaluate(SEEN) is True
        assert not pg.evaluate("()=>!!document.activeElement"
                               ".closest('#figmax')")


def test_the_enlarged_figure_has_the_keyboard(browser, tmp_path):
    inside = "()=>!!document.activeElement.closest('#figmax')"
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        _go(pg, "#/doc/nb")
        pg.evaluate("()=>{const b=[...document.querySelectorAll("
                    "'.nbshell .fz-max')].find(b=>b.getClientRects().length);"
                    "b.focus();}")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        assert pg.evaluate(inside)
        for _ in range(9):
            pg.keyboard.press("Tab")
            assert pg.evaluate(inside)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        assert pg.evaluate("()=>document.getElementById('figmax').hidden")
        assert pg.evaluate("()=>document.activeElement.classList"
                           ".contains('fz-max')")


def test_find_and_variables_wait_for_their_notebook(browser, tmp_path):
    shown = ("()=>['docfind','varspane'].filter(i=>document"
             ".getElementById(i).getClientRects().length)")
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        _go(pg, "#/doc/nb")
        pg.keyboard.press("Control+f")
        pg.keyboard.type("ice")
        pg.evaluate("()=>document.getElementById('vars-btn').click()")
        pg.wait_for_timeout(300)
        assert pg.evaluate(shown) == ["docfind", "varspane"]
        _go(pg, "#/home")
        assert pg.evaluate(shown) == []
        pg.evaluate("()=>SemApp.deckChoose('other')")
        pg.wait_for_timeout(700)
        assert pg.evaluate(shown) == []
        _go(pg, "#/doc/nb")
        assert pg.evaluate(shown) == ["docfind", "varspane"]
        assert pg.evaluate("()=>document.querySelector("
                           "'#docfind input').value") == "ice"


def test_ctrl_f_at_home_is_the_browsers(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        pg.evaluate("()=>{window.__held=[];addEventListener('keydown',e=>{"
                    "if(e.key==='f') __held.push(e.defaultPrevented);});}")
        for where, taken in (("#/home", False), ("#/doc/nb", True)):
            _go(pg, where)
            pg.keyboard.press("Control+f")
            pg.wait_for_timeout(150)
            assert pg.evaluate("()=>__held.pop()") is taken, where
