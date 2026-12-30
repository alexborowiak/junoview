"""A project's file opened from Home, in a real Chromium.

It opens by itself: no project tabs, no files pane, its own tab. The button
beside Save has the project's name, and opens the project with the file
still on screen. A reload keeps whichever way it was. Home's card for the
project lists its files as File control does.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import center
from test_projects_in_a_browser import click, page, site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

METHODS = "Climate - Methods"

AT = """()=>{const b=document.getElementById('qat-proj');
  return {project:SemApp.projOn(),file:(SemApp.deckState()||{}).name,
    button:b&&b.offsetParent?b.textContent.trim():'',
    files:[...document.querySelectorAll('.pane-tab[data-pane="filespane"]')]
      .some(b=>b.offsetParent&&b.textContent.trim()==='File control'),
    tabs:[...document.querySelectorAll('#top-tabstrip .top-pres-tab')]
      .filter(e=>e.offsetWidth).map(e=>(e.querySelector('.tab-t')||e)
        .textContent.trim())};}"""


def _home(pg):
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_function("document.body.classList.contains('welcoming')",
                         timeout=5000)
    time.sleep(0.6)


def _reload(pg):
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("SemApp.deckState&&(SemApp.deckState()||{}).name",
                         timeout=60000)
    time.sleep(1.2)


def _from_home(pg, side, name):
    """the row of a file on Home, pressed"""
    pg.evaluate("s=>SemApp.goHomeSide(s)", side)
    time.sleep(0.6)
    ok = pg.evaluate("""n=>{const r=[...document.querySelectorAll(
      '#welcome .recent-i')].find(e=>e.offsetParent&&!e.dataset.project
        &&e.textContent.indexOf(n)>=0);
      if(!r) return false;r.scrollIntoView({block:'center'});
      r.setAttribute('data-press','1');return true;}""", name)
    assert ok, name
    time.sleep(0.2)
    click(pg, "[data-press='1']")
    pg.wait_for_function("!document.body.classList.contains('welcoming')",
                         timeout=5000)
    time.sleep(0.8)


def test_a_file_from_home_opens_by_itself(page):   # noqa: F811
    pg = page
    assert pg.evaluate(AT)["button"] == ""      # in the project
    _home(pg)
    _from_home(pg, "pres", "Methods")
    at = pg.evaluate(AT)
    assert (at["project"], at["file"]) == ("", METHODS), at
    assert at["button"] == "Climate" and not at["files"], at
    assert "Methods" in at["tabs"], at
    # beside Save, on the same row
    y = pg.evaluate("""()=>['qat-proj','dc-target'].map(i=>
      document.getElementById(i).getBoundingClientRect()).map(r=>
      [r.top+r.height/2,r.left])""")
    assert abs(y[0][0] - y[1][0]) < 6 and y[0][1] < y[1][1], y
    # a reload keeps it by itself
    _reload(pg)
    at = pg.evaluate(AT)
    assert (at["project"], at["file"], at["button"]) == \
        ("", METHODS, "Climate"), at
    # its name alone, and a new one keeps it in the project
    click(pg, "#dc-target")
    time.sleep(0.4)
    assert pg.evaluate("document.getElementById('sv-name').value") \
        == "Methods"
    pg.keyboard.press("Escape")
    # the button opens the project around it
    click(pg, "#qat-proj")
    pg.wait_for_function("SemApp.projOn()==='Climate'", timeout=8000)
    time.sleep(0.6)
    at = pg.evaluate(AT)
    assert (at["project"], at["file"], at["button"]) == \
        ("Climate", METHODS, ""), at
    # ...and so does a reload from there
    _reload(pg)
    at = pg.evaluate(AT)
    assert (at["project"], at["file"]) == ("Climate", METHODS), at


def test_a_file_of_no_project_has_no_button(page):   # noqa: F811
    pg = page
    _home(pg)
    _from_home(pg, "pres", "Loose talk")
    at = pg.evaluate(AT)
    assert (at["project"], at["file"], at["button"]) == \
        ("", "Loose talk", ""), at


def test_the_button_gives_way_on_a_narrow_window(page):   # noqa: F811
    """The row of tabs, the project's name, Save and Present stays one row,
    with nothing over anything else."""
    pg = page
    _home(pg)
    _from_home(pg, "pres", "Methods")
    for w in (1320, 1100, 900, 760):
        pg.set_viewport_size({"width": w, "height": 800})
        time.sleep(0.5)
        got = pg.evaluate("""()=>{
          const row=document.querySelector('.rbn-tabs'),
            r=row.getBoundingClientRect();
          const b=[...row.querySelectorAll('button')].filter(
            e=>e.offsetWidth&&getComputedStyle(e).visibility!=='hidden')
            .map(e=>[e.id||e.textContent.trim(),e.getBoundingClientRect()])
            .sort((x,y)=>x[1].left-y[1].left);
          const bad=[];
          b.forEach(([n,q],i)=>{
            if(q.top<r.top-2||q.bottom>r.bottom+2) bad.push('off '+n);
            if(i&&b[i-1][1].right>q.left+2&&b[i-1][1].right<q.right)
              bad.push(b[i-1][0]+' over '+n);});
          return [bad,document.getElementById('qat-proj').offsetWidth>0];}""")
        assert got == [[], True], (w, got)


def test_homes_card_lists_the_projects_files(page):   # noqa: F811
    pg = page
    _home(pg)
    pg.evaluate("SemApp.goHomeSide('folder')")
    time.sleep(0.6)
    row = "#welcome-folders [data-project='Climate']"
    c = center(pg, row)
    pg.mouse.move(c[0] - 40, c[1], steps=4)
    pg.wait_for_function("(p=>p&&!p.hidden)(document.querySelector("
                         "'.pv-card'))", timeout=4000)
    got = pg.evaluate("""()=>{const p=document.querySelector('.pv-card');
      return {says:p.querySelector('.pv-sub').textContent,
        files:[...p.querySelectorAll('.pv-file')].map(r=>[
          r.querySelector('.pv-file-n').textContent,
          r.querySelector('.pv-file-c').textContent,
          !!r.querySelector('.rp-ic .bic'),
          parseInt(r.style.paddingLeft,10)])};}""")
    assert got["says"].startswith("5 files"), got
    files = got["files"]
    assert [f[:2] for f in files] == [
        ["chapters", "2 files"], ["Methods", "4 slides"],
        ["Results", "2 slides"], ["drafts", ""], ["images", "1 file"],
        ["map.png", "Image"], ["Intro", "3 slides"],
        ["references.bib", "References"]], files
    assert all(f[2] for f in files)
    # a folder's files step in under it
    assert files[1][3] > files[0][3] == files[6][3], files


def _tabs(pg):
    """the tabs along the top, but for the project's File control"""
    return [t for t in pg.evaluate(AT)["tabs"]
            if t not in ("File control", "Climate")]


def test_files_open_by_themselves_are_the_projects_tabs_once_it_opens(
        page):   # noqa: F811
    pg = page
    _home(pg)
    _from_home(pg, "pres", "Methods")
    _home(pg)
    _from_home(pg, "pres", "Intro")
    _home(pg)
    _from_home(pg, "pres", "Loose talk")
    assert pg.evaluate(AT)["project"] == ""
    assert sorted(_tabs(pg)) == ["Intro", "Loose talk", "Methods"]
    _home(pg)
    _from_home(pg, "pres", "Intro")
    # from one of them: it stays on screen, and the other keeps its tab
    click(pg, "#qat-proj")
    pg.wait_for_function("SemApp.projOn()==='Climate'", timeout=8000)
    time.sleep(0.8)
    at = pg.evaluate(AT)
    assert (at["project"], at["file"]) == ("Climate", "Climate - Intro"), at
    assert sorted(_tabs(pg)) == ["Intro", "Loose talk", "Methods"], at
    # ...which opens it in the project
    pg.evaluate("""()=>{const t=[...document.querySelectorAll(
      '#top-tabstrip .top-pres-tab')].find(e=>/Methods/.test(e.textContent));
      (t.querySelector('.tab-t')||t).click();}""")
    time.sleep(0.8)
    at = pg.evaluate(AT)
    assert (at["project"], at["file"]) == ("Climate", METHODS), at
    # on Home the project is one tab again, with its files under it
    _home(pg)
    assert _tabs(pg) == ["Loose talk"], pg.evaluate(AT)


def test_a_project_opened_from_home_shows_its_open_files_as_tabs(
        page):   # noqa: F811
    pg = page
    _home(pg)
    pg.evaluate("SemApp.presClose&&SemApp.presClose('Climate')")
    _from_home(pg, "pres", "Methods")
    _home(pg)
    pg.evaluate("SemApp.deckOpen('Climate')")
    pg.wait_for_function("SemApp.projOn()==='Climate'"
                         "&&!!document.getElementById('deck-folder')",
                         timeout=8000)
    time.sleep(0.8)
    # on File control, with the file still a tab
    assert "Methods" in _tabs(pg), pg.evaluate(AT)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
