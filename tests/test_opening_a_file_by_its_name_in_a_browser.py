"""The library (Ctrl+K) and the Open pop-up (Ctrl+O), in Chromium against the
real app: a project's file goes by its name there, with its project said
beside it; Find stays where it is while the list grows and shrinks; the rows'
own buttons keep the keyboard's place, and the message that says what they did
is over the library, where its Undo can be pressed; and a path that did not
open stays in its box. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40,
             "text": "words"}]}]}


def _project(name: str, *files: str) -> list[dict]:
    own = [f"{name} - {f}" for f in files]
    return [_talk(n) for n in own] + [
        {"name": name, "kind": "binder", "slides": [], "at": "",
         "members": [{"deck": n, "own": 1} for n in own]}]


RECORDS = [_talk(f"Talk {i}") for i in range(1, 15)] + _project(
    "Paper", "Draft") + _project("Thesis", "Talk")
NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {}, "source": "# Ice"}]}

#: The rows on screen: the name and what is said at their right.
ROWS = """()=>[...document.querySelectorAll(
  '#presentation-hub .presentation-hub-row')].filter(
    r=>r.getClientRects().length).map(r=>
    [r.querySelector('.presentation-hub-row-name').textContent,
     r.querySelector('.presentation-hub-row-kind').textContent])"""
#: What has the keyboard: the row, and what the button there does.
AT = """()=>{const a=document.activeElement,
  r=a.closest('.presentation-hub-row');
  return r?[r.querySelector('.presentation-hub-row-name').textContent,
    a===r?'':a.title.split(' ')[0]]:[a.id,''];}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / "ice melt.ipynb").write_text(json.dumps(NB), "utf-8")
    with app(browser, tmp_path, RECORDS, name="Talk 1", width=1440,
             height=900) as page:
        yield page


def _find(pg, words: str) -> list:
    pg.focus("#presentation-hub-find")
    pg.keyboard.press("Control+A")
    pg.keyboard.type(words)
    pg.wait_for_timeout(450)
    return pg.evaluate(ROWS)


def _ask(pg, keys: list[str], words: str = ""):
    """The keys that ask a question, and its first button."""
    for k in keys:
        pg.keyboard.press(k)
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    said = pg.evaluate("document.getElementById('ask-t').textContent")
    if words:
        pg.keyboard.type(words)
        pg.keyboard.press("Enter")
    else:
        pg.click("#ask-ok")
    pg.wait_for_selector("#ask-dlg", state="hidden")
    pg.wait_for_timeout(500)
    return said


def test_the_library_names_a_projects_file_as_its_project_does(pg):
    """It read "Paper - Draft", a name the file has nowhere else, and came
    after every loose file that had the word."""
    pg.keyboard.press("Control+k")
    pg.wait_for_timeout(400)
    box = "document.getElementById('presentation-hub-find')" \
          ".getBoundingClientRect().top"
    top = pg.evaluate(box)
    assert _find(pg, "talk")[0] == ["Talk", "in “Thesis”"]
    # as many rows as fit, one, and none: what is typed stays in its place
    assert pg.evaluate(box) == top
    assert _find(pg, "draft") == [["Draft", "in “Paper”"]]
    assert pg.evaluate(box) == top
    assert _find(pg, "paper") == [["Paper", "project"],
                                  ["Draft", "in “Paper”"]]
    assert _find(pg, "nothing at all") == []
    assert pg.evaluate(box) == top


def test_the_rows_own_buttons_keep_the_keyboards_place(pg):
    """Each left the keyboard on Close, and the message was under the
    library: a press on its Undo shut that instead."""
    pg.keyboard.press("Control+k")
    pg.wait_for_timeout(400)
    _find(pg, "talk 1")
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate(AT)[0] == "Talk 1"
    # renamed, a project's file too: by the name it has there
    assert _ask(pg, ["Tab", "Tab", "Enter"], "Talk 1b") == "Rename “Talk 1”"
    assert pg.evaluate(AT) == ["Talk 1b", ""]
    _find(pg, "draft")
    pg.keyboard.press("ArrowDown")
    assert _ask(pg, ["Tab", "Tab", "Enter"], "Final") == "Rename “Draft”"
    assert pg.evaluate("()=>SemApp.deckFolderOf('Paper - Final')") == [
        "Paper"]
    # pinned and not, where it is
    _find(pg, "final")
    for _ in "aTTTT":
        pg.keyboard.press("ArrowDown" if _ == "a" else "Tab")
    assert pg.evaluate(AT) == ["Final", "Keep"]
    pg.keyboard.press("Enter")
    assert pg.evaluate(AT) == ["Final", "Unpin"]
    pg.keyboard.press("Enter")
    assert pg.evaluate(AT) == ["Final", "Keep"]
    # deleted, and brought back from the message over the library
    _ask(pg, ["Shift+Tab", "Enter"])
    assert pg.evaluate(ROWS) == []
    pg.mouse.click(*pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-toast .toast-act').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}"""))
    pg.wait_for_timeout(600)
    assert pg.evaluate(ROWS) == [["Final", "in “Paper”"]]


def test_the_open_pop_up_says_which_project_a_file_is_in(pg):
    pg.evaluate("SemApp.deckChoose('Thesis - Talk')")
    pg.wait_for_timeout(700)
    pg.click("#ot-home")
    pg.keyboard.press("Control+o")
    pg.click("#op-tab-pres")
    row = "#op-pres .op-row:has(.op-nm:text-is('Talk'))"
    assert pg.inner_text(row + " .op-sub").startswith("in “Thesis”, 1 slide")


def test_a_path_that_did_not_open_stays_to_be_put_right(pg, tmp_path):
    """The pop-up shut behind the message, and a file's path as a file://
    link was looked for as a folder of that name."""
    pg.click("#ot-home")
    pg.keyboard.press("Control+o")
    pg.wait_for_selector("#op-nb-in")
    pg.keyboard.type("ice mlt.ipynb")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.click("#ask-ok")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.activeElement.id") == "op-nb-in"
    assert pg.input_value("#op-nb-in") == "ice mlt.ipynb"
    pg.keyboard.press("Control+A")
    pg.keyboard.type((tmp_path / "ice melt.ipynb").as_uri())
    pg.keyboard.press("Enter")
    pg.wait_for_function("location.hash.indexOf('#/doc/ice')===0")
    assert not pg.is_visible("#open-pop")
