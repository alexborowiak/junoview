"""A window that covers the page has the keyboard, in Chromium against the
real app:

* a key pressed in a sheet, in the list of files or in Help, or with nothing
  in hand while one of them is up, does nothing to the slide behind it; undo
  still goes past a sheet about the file;
* a key that opens a window opens it where it can be seen, over whatever was
  up: the list of files, Open, a quick note, Go to a note. An open menu, of
  the editor's or of the page's, goes;
* Help stands over every sheet and dialog, scrolls under Page Down, keeps Tab
  and Ctrl+F, gives the keyboard back, and its Escape shuts nothing else;
* F1 in a show lists the show's keys;
* a hover tip is seen over a sheet;
* the slide sorter's arrows go by rows, and Enter on one of its buttons
  presses it;
* a notebook's letter keys do nothing behind a window over it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str, n: int) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": f"t{i}", "x": 6, "y": 10, "w": 40,
             "text": f"Slide {i + 1}"},
            {"k": "rect", "oid": f"r{i}", "x": 60, "y": 50, "w": 20,
             "h": 20}]} for i in range(n)]}


NOTES = {"name": "Notes", "kind": "notes",
         "cards": [{"id": "k1", "title": "First", "text": "Some words",
                    "made": 5, "at": 5}],
         "slides": [{"layout": "blank", "panes": []}]}
RECORDS = [_talk("talk", 4), _talk("other", 2), NOTES]
DOT = base64.b64encode(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAA"
    "AADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")).decode()
NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {},
     "source": "# Sea ice\n\n" + "A long line of words. " * 400},
    {"cell_type": "code", "id": "b", "metadata": {}, "execution_count": 1,
     "source": "plt.plot(x)", "outputs": [
         {"output_type": "display_data", "metadata": {},
          "data": {"image/png": DOT}}]},
    {"cell_type": "markdown", "id": "c", "metadata": {},
     "source": "More. " * 900}]}

#: The sheets, by the button that opens each.
SHEETS = {"sorter": "#vw-sorter", "history": "#hm-history",
          "all text": "#dsg-alltext", "print check": "#vw-preflight",
          "new layout": "#hm-lay-new", "review": "#mi-review"}

#: The file's words and slides, the slide on screen and what is picked.
STATE = """()=>JSON.stringify([SemApp.deckPres(),location.hash,
  document.querySelectorAll('.annot-layer .an-item.sel').length])"""
#: Whether what has the keyboard is what is seen at its place.
SEEN = """()=>{const a=document.activeElement;
  if(!a||a===document.body) return null;
  const r=a.getBoundingClientRect(),
    h=document.elementFromPoint(r.left+Math.min(r.width/2,40),
      r.top+Math.min(r.height/2,10));
  return !!(h&&(a.contains(h)||h.contains(a)));}"""
#: The window over the middle of the page.
OVER = """()=>{const t=document.elementFromPoint(innerWidth/2,innerHeight/2),
  w=t&&t.closest('[role=dialog],dialog,.deck-overview,.deck-history,'
    +'.deck-design,.deck-review,.img-ov');return w?w.id||w.className:'';}"""
HELP = "()=>!document.getElementById('helpdlg').hidden"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _press(pg, sel: str) -> None:
    pg.evaluate("s=>document.querySelector(s).click()", sel)
    pg.wait_for_timeout(450)


def _pick(pg) -> None:
    """the rectangle of the slide, picked with a real press"""
    x, y = pg.evaluate("""()=>{const r=document.querySelector(
      '.annot-layer .an-item[data-idx="1"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(250)


@pytest.mark.parametrize("inside", [True, False])
@pytest.mark.parametrize("window", ["print check", "new layout", "files",
                                    "help"])
def test_no_key_of_a_window_acts_on_the_slide_behind(
        browser, tmp_path, window, inside):
    with app(browser, tmp_path, RECORDS) as pg:
        _pick(pg)
        if window == "files":
            pg.evaluate("()=>SemApp.deckHub()")
        elif window == "help":
            pg.evaluate("()=>SemApp.showHelp()")
        else:
            _press(pg, SHEETS[window])
        pg.wait_for_timeout(400)
        assert pg.evaluate(OVER), window
        was = pg.evaluate(STATE)
        for key in ("Delete", "ArrowRight", "PageDown", "End", "Control+d",
                    "Control+x", "Control+a", "Control+m",
                    "Control+Shift+ArrowRight"):
            pg.evaluate("""inside=>{const w=document.elementFromPoint(
              innerWidth/2,innerHeight/2).closest('[role=dialog],.img-ov'),
              b=[...w.querySelectorAll('button')].find(e=>e.offsetWidth
                &&!e.disabled&&!/close/i.test(e.id+e.textContent));
              if(inside) b.focus(); else document.activeElement.blur();}""",
                        inside)
            pg.keyboard.press(key)
            pg.wait_for_timeout(120)
            assert pg.evaluate(STATE) == was, key
        assert pg.evaluate(OVER), "the window is still up"


def test_undo_goes_past_a_sheet_about_the_file(browser, tmp_path):
    n = "()=>SemApp.deckPres().slides[0].annots.length"
    with app(browser, tmp_path, RECORDS) as pg:
        _pick(pg)
        pg.keyboard.press("Delete")
        pg.wait_for_timeout(300)
        assert pg.evaluate(n) == 1
        _press(pg, SHEETS["print check"])
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        assert pg.evaluate(n) == 2
        assert pg.evaluate(OVER)


@pytest.mark.parametrize("sheet", ["sorter", "history", "all text",
                                   "print check"])
def test_a_key_that_opens_a_window_opens_it_in_sight(
        browser, tmp_path, sheet):
    with app(browser, tmp_path, RECORDS) as pg:
        for key, has in (("Control+k", "#presentation-hub"),
                         ("Control+o", "#open-pop"),
                         ("Alt+Shift+N", "#jnpane"),
                         ("Alt+Shift+O", ".jn-goto")):
            _press(pg, SHEETS[sheet])
            assert pg.evaluate(OVER), sheet
            pg.keyboard.press(key)
            pg.wait_for_timeout(500)
            assert pg.evaluate("s=>!!document.activeElement.closest(s)",
                               has), (sheet, key)
            assert pg.evaluate(SEEN) is True, (sheet, key)
            for _ in range(3):
                pg.keyboard.press("Escape")
                pg.wait_for_timeout(80)
            pg.evaluate("()=>SemApp.deckOverShut()")


#: Menus and small panels, by what opens each; the first four are there on
#: any page, the last three on a slide.
MENUS = {
    "a tab's menu": """()=>{const t=[...document.querySelectorAll(
      '#top-tabstrip *,#tabstrip *')].find(e=>e.getClientRects().length
        &&/^(nb|talk)/.test(e.textContent.trim())),
      r=t.getBoundingClientRect();
      t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
        cancelable:true,clientX:r.left+20,clientY:r.top+8}));}""",
    "the colour schemes": """()=>{(document.body.classList.contains(
      'deck-open')?document.getElementById('deck-scheme')
      :document.getElementById('scheme-btn')).click();}""",
    "the Open panel": "()=>document.getElementById('tab-open').click()",
    "a ? note": """()=>[...document.querySelectorAll('.jv-q')].find(
      b=>b.getClientRects().length).click()""",
    "File": """()=>[...document.querySelectorAll('#dc-file,#app-file')].find(
      b=>b.getClientRects().length).click()""",
    "the guides": """()=>[...document.querySelectorAll('#deck button')].find(
      b=>b.getClientRects().length&&/guides/i.test(b.textContent)).click()""",
    "an object's menu": """()=>{const t=document.querySelector(
      '.annot-layer .an-item'),r=t.getBoundingClientRect();
      t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
        cancelable:true,clientX:r.left+9,clientY:r.top+9}));}"""}
MENU_UP = """()=>[...document.querySelectorAll('.tm-menu,.jv-scheme-menu,'
  +'#open-pop,.jv-qpop,#gd-list,.dc-menu,.canvas-menu,#canvas-menu')].filter(
    e=>e.getClientRects().length).map(e=>e.id||e.className)"""


@pytest.mark.parametrize("where", ["a slide", "a notebook"])
def test_a_key_that_opens_a_window_shuts_the_menus(browser, tmp_path, where):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        for menu, opens in list(MENUS.items())[:None if where == "a slide"
                                               else 5]:
            for key in ("Control+k", "Control+o", "Alt+Shift+N", "F1",
                        "Control+f"):
                if menu == "the Open panel" and key == "Control+o":
                    continue        # which shuts it, as its button does
                if where == "a slide":
                    pg.evaluate("()=>SemApp.deckChoose('talk')")
                else:
                    pg.evaluate("()=>{location.hash='#/doc/nb'}")
                pg.wait_for_timeout(350)
                pg.evaluate(opens)
                pg.wait_for_timeout(200)
                assert pg.evaluate(MENU_UP), menu
                pg.keyboard.press(key)
                pg.wait_for_timeout(400)
                assert pg.evaluate(SEEN) is True, (menu, key)
                left = pg.evaluate(MENU_UP)
                assert left == (["open-pop"] if key == "Control+o"
                                else []), (menu, key)
                # (a quick note opened beside a slide stays there)
                pg.evaluate("()=>{SemApp.deckOverShut(true);"
                            "document.activeElement.blur();}")


def test_the_pages_menus_answer_the_arrows(browser, tmp_path):
    """File over a notebook and New at Home, as the editor's menus do; and a
    menu that a key shuts leaves the keyboard on its button."""
    at = """m=>{const rows=[...document.querySelectorAll(m+' :is(button,'
      +'a[href])')].filter(b=>b.getClientRects().length);
      return [rows.indexOf(document.activeElement),rows.length-1];}"""
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        for page, button, menu in (
                ("#/doc/nb", "app-file", "#app-file-menu"),
                ("#/home", "welcome-allnew", "#welcome-newmenu")):
            pg.evaluate("h=>{location.hash=h}", page)
            pg.wait_for_timeout(800)
            pg.evaluate("b=>document.getElementById(b).focus()", button)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(150)
            pg.keyboard.press("Home")
            pg.keyboard.press("ArrowUp")        # from the button, or the top
            last = pg.evaluate(at, menu)[1]
            assert last > 4
            assert pg.evaluate(at, menu) == [last, last], page
            for key, row in (("ArrowDown", 0), ("ArrowDown", 1),
                             ("End", last), ("Home", 0), ("ArrowDown", 1)):
                pg.keyboard.press(key)
                assert pg.evaluate(at, menu) == [row, last], (page, key)
            pg.keyboard.press("Control+k")
            pg.wait_for_timeout(400)
            assert pg.evaluate(SEEN) is True
            assert pg.evaluate(at, menu) == [-1, -1], page
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            assert pg.evaluate("()=>document.activeElement.id") == button


def test_a_note_key_in_a_dialogs_box_opens_nothing_behind_it(
        browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        pg.evaluate("()=>{const d=document.getElementById('eq-dlg');"
                    "d.hidden=false;d.querySelector('textarea').focus();}")
        pg.wait_for_timeout(200)
        for key in ("Alt+Shift+N", "Alt+Shift+O"):
            pg.keyboard.press(key)
            pg.wait_for_timeout(400)
            assert pg.evaluate("()=>!!document.activeElement"
                               ".closest('#eq-dlg')"), key
            assert pg.evaluate("()=>!document.querySelector('.jn-modal')")


@pytest.mark.parametrize("under", ["sorter", "history", "all text",
                                   "a dialog", "nothing"])
def test_help_stands_over_everything_and_shuts_alone(
        browser, tmp_path, under):
    with app(browser, tmp_path, RECORDS) as pg:
        if under == "a dialog":
            pg.evaluate("()=>{const d=document.getElementById('eq-dlg');"
                        "d.hidden=false;"
                        "d.querySelector('textarea').focus();}")
            pg.wait_for_timeout(200)
        elif under != "nothing":
            _press(pg, SHEETS[under])
        was = pg.evaluate(OVER)
        pg.keyboard.press("F1")
        pg.wait_for_timeout(300)
        assert pg.evaluate(HELP)
        assert pg.evaluate(OVER) == "helpdlg"
        assert pg.evaluate(SEEN) is True
        # Page Down reads on in Help, and the slide stays
        at = pg.evaluate("()=>location.hash")
        pg.keyboard.press("PageDown")
        pg.wait_for_timeout(400)
        assert pg.evaluate(
            "()=>document.querySelector('.help-body').scrollTop") > 200
        assert pg.evaluate("()=>location.hash") == at
        # Ctrl+F is its own Find's, and Tab stays in it
        pg.keyboard.press("Control+f")
        assert pg.evaluate("()=>document.activeElement.id") == "help-find"
        for _ in range(8):
            pg.keyboard.press("Shift+Tab")
            assert pg.evaluate("()=>!!document.activeElement"
                               ".closest('#helpdlg')")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        assert not pg.evaluate(HELP)
        assert pg.evaluate(OVER) == was
        if under == "a dialog":
            assert pg.evaluate("()=>!!document.activeElement"
                               ".closest('#eq-dlg')")
        elif under == "nothing":
            assert pg.evaluate("()=>document.activeElement.id") \
                == "deck-stage"


def test_a_window_opened_from_help_shuts_help(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        pg.keyboard.press("F1")
        pg.keyboard.press("Control+k")
        pg.wait_for_timeout(400)
        assert not pg.evaluate(HELP)
        pg.keyboard.type("other")
        pg.wait_for_timeout(250)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        assert pg.evaluate("()=>SemApp.deckPres().name") == "other"
        assert pg.evaluate(OVER) == ""


def test_f1_in_a_show_lists_its_keys(browser, tmp_path):
    keys = "()=>!!document.querySelector('.jv-keysbox')"
    with app(browser, tmp_path, RECORDS) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(700)
        pg.keyboard.press("F1")
        assert pg.evaluate(keys)
        assert not pg.evaluate(HELP)
        assert "F1" in pg.evaluate(
            "()=>document.querySelector('.jv-keys-list').textContent")
        pg.keyboard.press("F1")
        assert not pg.evaluate(keys)


def test_a_tip_is_seen_over_a_sheet(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _press(pg, SHEETS["sorter"])
        x, y = pg.evaluate("""()=>{const b=[...document.querySelectorAll(
          '#deck-overview .ovw-head button')].find(e=>/Duplicate/.test(
          e.textContent)),r=b.getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        pg.mouse.move(x, y)
        pg.wait_for_timeout(900)
        words, on_top = pg.evaluate("""()=>{
          const t=document.querySelector('.apptip'),
            r=t.getBoundingClientRect();
          t.style.pointerEvents='auto';
          const h=document.elementFromPoint(r.left+r.width/2,
            r.top+r.height/2);
          return [t.textContent,!!h&&t.contains(h)];}""")
        assert "picked slide" in words
        assert on_top


def test_the_sorters_arrows_go_by_rows(browser, tmp_path):
    picked = ("()=>[...document.querySelectorAll('.ovw-tile.pick')]"
              ".map(t=>+t.dataset.i)")
    with app(browser, tmp_path, [_talk("talk", 14)]) as pg:
        _press(pg, SHEETS["sorter"])
        row = pg.evaluate("""()=>{const t=[...document.querySelectorAll(
          '.ovw-tile')],y=t[0].getBoundingClientRect().top;
          return t.filter(e=>e.getBoundingClientRect().top===y).length;}""")
        assert 2 < row < 14
        for key, at in (("ArrowRight", 1), ("ArrowDown", 1 + row),
                        ("ArrowUp", 1), ("End", 13), ("ArrowRight", 13),
                        ("Home", 0), ("ArrowLeft", 0)):
            pg.keyboard.press(key)
            assert pg.evaluate(picked) == [at], key
        # Enter on a button at the top is that button's
        pg.evaluate("()=>[...document.querySelectorAll("
                    "'#deck-overview .ovw-head button')]"
                    ".find(e=>/Hide/.test(e.textContent)).focus()")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        assert pg.evaluate("()=>SemApp.deckPres().slides.filter(s=>s.hide)"
                           ".length") == 1
        assert pg.evaluate(OVER) == "deck-overview"
        # Ctrl+F is its own Find's
        pg.keyboard.press("Control+f")
        pg.keyboard.type("slide 7")
        pg.wait_for_timeout(200)
        assert pg.evaluate("()=>[...document.querySelectorAll('.ovw-tile')]"
                           ".filter(t=>t.getClientRects().length)"
                           ".map(t=>+t.dataset.i)") == [6]


def test_the_sorters_search_picks_only_what_it_shows(browser, tmp_path):
    seen = ("()=>[...document.querySelectorAll('.ovw-tile')]"
            ".filter(t=>t.getClientRects().length).map(t=>+t.dataset.i)")
    picked = ("()=>[...document.querySelectorAll('.ovw-tile.pick')]"
              ".map(t=>+t.dataset.i)")
    words = "()=>SemApp.deckPres().slides.map(s=>s.annots[0].text)"
    with app(browser, tmp_path, [_talk("talk", 14)]) as pg:
        _press(pg, SHEETS["sorter"])
        assert pg.evaluate(picked) == [0]
        pg.keyboard.press("Control+f")
        pg.keyboard.type("slide 1")
        pg.wait_for_timeout(200)
        # 1, and 10 to 14
        assert pg.evaluate(seen) == [0, 9, 10, 11, 12, 13]
        pg.keyboard.type("2")
        pg.wait_for_timeout(200)
        assert pg.evaluate(seen) == [11]
        # the slide picked before is put away, and is not picked any more
        assert pg.evaluate(picked) == []
        pg.evaluate("()=>document.querySelector('.ovw-tile:not([hidden])')"
                    ".focus()")
        pg.keyboard.press("Control+a")
        assert pg.evaluate(picked) == [11]
        pg.keyboard.press("Delete")
        pg.wait_for_timeout(300)
        left = pg.evaluate(words)
        assert len(left) == 13 and "Slide 12" not in left
        # the search let go: every slide again, and the one on screen picked
        pg.keyboard.press("Control+f")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(100)
        assert len(pg.evaluate(seen)) == 13
        assert len(pg.evaluate(picked)) == 1


@pytest.mark.parametrize("window", ["enlarged figure", "open", "files",
                                    "help", "create slides"])
def test_a_notebooks_letters_do_nothing_behind_a_window(
        browser, tmp_path, window):
    look = """()=>JSON.stringify([document.body.className,
      [...document.querySelectorAll('.nbshell .card')].filter(
        e=>e.offsetHeight).length,scrollY,
      (document.querySelector('#fig-size-val')||{}).textContent])"""
    door = {"enlarged figure": ".nbshell .fz-max", "open": "#op-nb-file",
            "help": "#help-btn", "create slides": "#doc-autoslides"}
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        pg.evaluate("()=>{location.hash='#/doc/nb'}")
        pg.wait_for_timeout(700)
        if window == "files":
            pg.evaluate("()=>SemApp.deckHub()")
            pg.wait_for_timeout(300)
        else:
            _press(pg, door[window])
        assert pg.evaluate(OVER), window
        was = pg.evaluate(look)
        for key in ("t", "r", "c", "p", "f", "Control+b", "Control+F1"):
            pg.evaluate("()=>document.activeElement.blur()")
            pg.keyboard.press(key)
            pg.wait_for_timeout(120)
            assert pg.evaluate(look) == was, key


def test_help_on_a_notebook_and_on_home(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        for where in ("#/doc/nb", "#/home"):
            pg.evaluate("h=>{location.hash=h}", where)
            pg.wait_for_timeout(700)
            pg.keyboard.press("F1")
            pg.wait_for_timeout(200)
            assert pg.evaluate(OVER) == "helpdlg", where
            y = pg.evaluate("()=>[scrollY,...[...document.querySelectorAll("
                            "'.welcome')].map(e=>e.scrollTop)]")
            pg.keyboard.press("PageDown")
            pg.wait_for_timeout(400)
            assert pg.evaluate("()=>document.querySelector('.help-body')"
                               ".scrollTop") > 200, where
            assert pg.evaluate(
                "()=>[scrollY,...[...document.querySelectorAll('.welcome')]"
                ".map(e=>e.scrollTop)]") == y, where
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(150)
            assert not pg.evaluate(HELP)
