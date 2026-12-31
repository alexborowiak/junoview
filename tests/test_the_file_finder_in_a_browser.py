"""Ctrl+K finds a file by its name and Enter opens it, in Chromium against the
real app:

* the file of that name comes first, then those that begin with what is
  typed, those with all its words in any order, and those that only have it
  on a slide; Enter opens the first and the preview shows it;
* the arrows go from row to row, Home and End to the ends, and Up from the
  first back to the words typed;
* a pointer that lies where the rows come takes nothing: the preview is the
  first row's until the pointer moves;
* a notebook is found by its name, open or closed, and an open one by its
  title;
* the files of a folder are found with the rest, and one that is slow to read
  does not take the preview from the row pointed at since;
* it is there on File control and on a picture's page of a project, and shut
  it leaves the keyboard on File control;
* a file that has no date is given none.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str, words: str = "Words", at: int = 0) -> dict:
    rec = {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t0", "x": 6, "y": 10, "w": 40,
             "text": words}]}]}
    if at:
        rec["at"] = rec["made"] = 1_700_000_000_000 + at * 1000
    return rec


#: The best answer to "results" is neither the newest nor the first.
RECORDS = [_talk("talk", at=9), _talk("Climate results draft", at=8),
           _talk("Other", "the results of the runs", 7),
           _talk("Results and plans", at=6), _talk("Results", at=2),
           _talk("Undated")]
NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {},
     "source": "# Sea ice\n\nSome words about ice."},
    {"cell_type": "code", "id": "b", "metadata": {}, "execution_count": 1,
     "source": "ice = 3", "outputs": []}]}

#: A folder of two files, as the browser's own picker would answer it. The
#: first takes most of a second to read.
FOLDER = """
window.showDirectoryPicker=async()=>({kind:'directory',name:'talks',
  queryPermission:async()=>'granted',requestPermission:async()=>'granted',
  values:async function*(){
    for(const f of FILES) yield {kind:'file',name:f[0],getFile:async()=>{
      const x=new File([f[1]],f[0],{type:'application/json',
        lastModified:1700000000000}),read=x.text.bind(x);
      x.text=()=>new Promise(ok=>setTimeout(()=>ok(read()),f[2]));
      return x;}};
  }});""".replace("FILES", json.dumps([
    [name + ".junoview", json.dumps({"presentations": [_talk(name, words)]}),
     slow] for name, words, slow in (
        ("Seminar", "all of the results", 700), ("Results", "Words", 0))]))

#: The rows on screen, by name; the row with the keyboard; the preview's file.
ROWS = """()=>[...document.querySelectorAll(
  '#presentation-hub .presentation-hub-row')].filter(
    r=>r.getClientRects().length).map(
    r=>r.querySelector('.presentation-hub-row-name').textContent)"""
AT = """()=>{const r=document.activeElement.closest('.presentation-hub-row');
  return r?r.querySelector('.presentation-hub-row-name').textContent
    :document.activeElement.id;}"""
PREVIEW = """()=>{const p=document.querySelector('#presentation-hub-pv '
  +'.pv-name');return p?p.textContent:'';}"""
#: ... and all it says of it
HEAD = """()=>document.querySelector('#presentation-hub-pv .pv-head')
  .textContent"""
OPEN = "()=>SemApp.deckPres().name"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _find(pg, words: str) -> None:
    pg.keyboard.press("Control+k")
    pg.wait_for_timeout(350)
    assert pg.evaluate(AT) == "presentation-hub-find"
    pg.keyboard.type(words)
    pg.wait_for_timeout(450)


@pytest.mark.parametrize("words,first", [
    ("results", "Results"), ("RESULTS ", "Results"),
    ("results a", "Results and plans"),
    ("draft climate", "Climate results draft"), ("runs", "Other")])
def test_the_best_answer_is_first_and_enter_opens_it(
        browser, tmp_path, words, first):
    with app(browser, tmp_path, RECORDS) as pg:
        _find(pg, words)
        assert pg.evaluate(ROWS)[0] == first
        assert pg.evaluate(PREVIEW) == first
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        assert pg.evaluate(OPEN) == first
        assert not pg.evaluate("()=>document.getElementById("
                               "'presentation-hub').getClientRects().length")


def test_those_with_it_only_on_a_slide_come_last(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _find(pg, "results")
        assert pg.evaluate(ROWS) == ["Results", "Results and plans",
                                     "Climate results draft", "Other"]


def test_the_arrows_go_from_row_to_row(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _find(pg, "results")
        for key, at in (("ArrowDown", "Results"),
                        ("ArrowDown", "Results and plans"),
                        ("End", "Other"), ("ArrowDown", "Other"),
                        ("Home", "Results"),
                        ("ArrowUp", "presentation-hub-find"),
                        ("ArrowDown", "Results"),
                        ("ArrowDown", "Results and plans")):
            pg.keyboard.press(key)
            pg.wait_for_timeout(120)
            assert pg.evaluate(AT) == at, key
        pg.wait_for_timeout(300)
        assert pg.evaluate(PREVIEW) == "Results and plans"
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        assert pg.evaluate(OPEN) == "Results and plans"


def test_a_pointer_that_does_not_move_takes_nothing(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        # where the third row will be
        _find(pg, "results")
        x, y = pg.evaluate("""()=>{const r=[...document.querySelectorAll(
          '#presentation-hub .presentation-hub-row')].filter(
            r=>r.getClientRects().length)[2].getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.mouse.move(x, y)
        pg.wait_for_timeout(200)
        _find(pg, "results")
        pg.wait_for_timeout(400)
        assert pg.evaluate(PREVIEW) == "Results"
        pg.mouse.move(x + 6, y + 2)
        pg.wait_for_timeout(500)
        assert pg.evaluate(PREVIEW) == "Climate results draft"


@pytest.mark.parametrize("words", ["nb", "sea ice"])
def test_a_notebook_is_found_open_or_closed(browser, tmp_path, words):
    here = ("()=>{const s=document.querySelector('.nbshell');return location"
            ".hash.indexOf('#/doc/nb')===0&&!!s&&s.offsetHeight>0;}")
    with app(browser, tmp_path, RECORDS, notebook=NB) as pg:
        assert not pg.evaluate(here)
        _find(pg, words)
        assert pg.evaluate(ROWS)[0] == "nb"
        assert "open now" in pg.evaluate(HEAD)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        assert pg.evaluate(here)
        if words != "nb":
            return
        pg.evaluate("()=>[...document.querySelectorAll('#top-tabstrip .tab,"
                    "#tabstrip .tab')].find(t=>/^nb/.test(t.textContent"
                    ".trim())).querySelector('.tab-b').click()")
        pg.wait_for_timeout(800)
        pg.evaluate("()=>SemApp.deckChoose('talk')")
        pg.wait_for_timeout(600)
        _find(pg, words)
        assert pg.evaluate(ROWS)[0] == "nb.ipynb"
        assert "open now" not in pg.evaluate(HEAD)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1500)
        assert pg.evaluate(here)


def _folder(pg) -> None:
    pg.keyboard.press("Control+k")
    pg.wait_for_timeout(350)
    pg.evaluate("()=>document.getElementById('presentation-hub-dirbtn')"
                ".click()")
    pg.wait_for_timeout(500)


def _point(pg, name: str) -> None:
    x, y = pg.evaluate("""n=>{const r=[...document.querySelectorAll(
      '#presentation-hub .presentation-hub-row')].filter(
        r=>r.getClientRects().length&&r.querySelector(
          '.presentation-hub-row-name').textContent===n)[0]
        .getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""", name)
    # (the first move in a page says that it moved by nothing)
    pg.mouse.move(x - 3, y)
    pg.mouse.move(x, y)


def test_a_folders_files_are_found_with_the_rest(browser, tmp_path):
    records = [_talk("talk", at=9), _talk("Results of mine", at=8)]
    with app(browser, tmp_path, records, init=FOLDER) as pg:
        _folder(pg)
        pg.click("#presentation-hub-find")
        pg.keyboard.type("results")
        pg.wait_for_timeout(1200)
        # the folder's own column is first, the best answer on top in each
        assert pg.evaluate(ROWS) == ["Results", "Seminar", "Results of mine"]
        assert pg.evaluate(PREVIEW) == "Results"
        for key, at in (("ArrowDown", "Results"), ("ArrowDown", "Seminar"),
                        ("ArrowDown", "Results of mine")):
            pg.keyboard.press(key)
            pg.wait_for_timeout(300)
            assert pg.evaluate(AT) == pg.evaluate(PREVIEW) == at, key


def test_a_file_slow_to_read_takes_the_preview_from_no_other(
        browser, tmp_path):
    records = [_talk("talk", at=9), _talk("Other", at=8)]
    with app(browser, tmp_path, records, init=FOLDER) as pg:
        _folder(pg)
        _point(pg, "Seminar")
        pg.wait_for_timeout(250)
        _point(pg, "Other")
        pg.wait_for_timeout(1100)
        assert pg.evaluate(PREVIEW) == "Other"
        _point(pg, "Seminar")
        pg.wait_for_timeout(300)
        assert pg.evaluate(PREVIEW) == "Seminar"


def test_a_file_with_no_date_is_given_none(browser, tmp_path):
    with app(browser, tmp_path, RECORDS) as pg:
        _find(pg, "undated")
        assert pg.evaluate(ROWS) == ["Undated"]
        assert "1970" not in pg.evaluate(
            "()=>document.getElementById('presentation-hub').textContent")


#: a project of two files and a picture
PROJECT = [
    _talk("Reef - Diary", at=3), _talk("Reef - Talk", at=2),
    {"name": "Reef", "kind": "binder", "slides": [], "at": "Reef - Talk",
     "members": [{"deck": "Reef - Diary", "own": 1},
                 {"deck": "Reef - Talk", "own": 1}],
     "files": [{"id": "f1", "path": "dive.png", "type": "image/png",
                "data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAA"
                        "ABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAA"
                        "BJRU5ErkJggg=="}]}]


def test_a_file_is_found_from_file_control(browser, tmp_path):
    up = "()=>!!document.getElementById('deck-folder')"
    with app(browser, tmp_path, RECORDS + PROJECT, name="Reef") as pg:
        pg.wait_for_function(up)
        pg.wait_for_timeout(500)
        _find(pg, "results")
        assert pg.evaluate(ROWS)[0] == "Results"
        # shut, the list under it has the keyboard, not the slide it covers
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        assert pg.evaluate("document.activeElement.id") == "fdp-col"
        assert pg.evaluate(up)
        # a notebook's own dialog comes too, and a picture's page has both
        for page in ("File control", "a picture"):
            if page == "a picture":
                c = pg.evaluate("""()=>{const r=document.querySelector(
                  '#deck-folder [data-key="f:f1"]').getBoundingClientRect();
                  return [r.left+90,r.top+r.height/2];}""")
                pg.mouse.dblclick(c[0], c[1])
                pg.wait_for_function(
                    "()=>{const p=document.getElementById('deck-pfile');"
                    "return !!p&&!p.hidden;}")
                pg.wait_for_timeout(300)
                assert not pg.evaluate(up)
            pg.keyboard.press("Control+o")
            pg.wait_for_timeout(400)
            assert pg.evaluate("()=>document.getElementById('open-pop')"
                               ".getClientRects().length>0"), page
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
        _find(pg, "diary")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(900)
        assert pg.evaluate(OPEN) == "Reef - Diary"
