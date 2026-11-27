"""The notes ribbon, in tabs, at the widths people work at.

A notes page's ribbon is Home (New, and a logbook's Font, Styles, Paragraph
and Clipboard for the text of the note being written), Insert, Organise and
View, as a logbook's ribbon has tabs. Import, Export and "Use notes in" are
File's.

Walked here over widths beside a project's files and without them: each tab is
one row inside the bar; on Insert, Organise and View every group has its row
at every width down to 1100 px; on Home, New keeps its row. Notes list on
Insert begins a note with a list in it. Screenshots of each tab at 1300,
1200 and 1100 px, dark and light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE as _PAGE
from test_notes_rows_in_a_browser import _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TABS = ("home", "images", "jnorg", "view")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


# the tab's groups on screen: folded or not, their width; and whether the
# row is one row inside the bar
GROUPS = """(()=>{const g=[...document.querySelectorAll('#edit-tools .rbn-grp')]
  .filter(x=>x.offsetParent);
  const out={};g.forEach(x=>{const k=(x.className.match(/rbn-[a-z]+/g)||[])
    .filter(c=>!/^rbn-(grp|folded|foldfirst|kindff|static)$/.test(c))[0]||'?';
    out[k]={folded:x.classList.contains('rbn-folded'),
      w:x.getBoundingClientRect().width};});
  const tops=g.map(x=>Math.round(x.getBoundingClientRect().top));
  out._one=!g.length||Math.max(...tops)-Math.min(...tops)<2;
  const bar=document.getElementById('edit-tools').getBoundingClientRect();
  out._inside=g.every(x=>x.getBoundingClientRect().right<=bar.right+1);
  return out;})()"""


def _tab(pg, t):
    pg.evaluate("t => document.querySelector('#rbn-tabs .rbn-tab[data-tab='"
                "+JSON.stringify(t)+']').click()", t)
    time.sleep(.35)


def _groups(pg, w, t):
    pg.set_viewport_size({"width": w, "height": 800})
    time.sleep(.6)
    _tab(pg, t)
    return pg.evaluate(GROUPS)


def test_each_tab_is_one_row_with_its_groups_on_it(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1520)
    tabs = pg.evaluate("[...document.querySelectorAll('#rbn-tabs .rbn-tab')]"
                       ".filter(b=>b.offsetParent).map(b=>b.dataset.tab)")
    assert [t for t in tabs if t in TABS] == list(TABS), tabs
    for files in (True, False):
        _files(pg, files)
        for w in range(1400, 1080, -40):
            for t in TABS:
                g = _groups(pg, w, t)
                assert g["_one"] and g["_inside"], (files, w, t, g)
                if t == "home":
                    assert not g["rbn-jnnew"]["folded"], (files, w, g)
                else:
                    folded = [k for k, v in g.items()
                              if isinstance(v, dict) and v["folded"]]
                    assert not folded, (files, w, t, g)
    assert not errors, errors
    ctx.close()


def test_the_ribbons_notes_list_puts_a_list_in(browser, site, tmp_path):
    """Notes list on Insert: with nothing being written, a new note is begun
    and asked what its list shows; Show puts the list in it, and the note is
    kept with the list."""
    ctx, pg, errors = _page(browser, site, tmp_path, w=1300)
    _tab(pg, "images")
    pg.evaluate("document.getElementById('jn-nq').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden"
                         "&&document.getElementById('ask-t').textContent"
                         "==='Live list of notes'", timeout=5000)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-take "
                       ".jn-ed-body .jn-nq')")
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function("!!document.querySelector('#deck-notes .jn-take "
                         ".jn-nq .jn-nq-say')", timeout=5000)
    pg.keyboard.press("Escape")
    time.sleep(1)
    kept = [n for n in pg.evaluate(f"SemApp.notesOf('{_PAGE}')")
            if "data-nq=" in (n.get("html") or "")]
    assert len(kept) == 1, kept
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_notes_ribbon_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    for files in (True, False):
        _files(pg, files)
        for w in (1300, 1200, 1100):
            for t in TABS:
                g = _groups(pg, w, t)
                assert g["_one"] and g["_inside"], (files, w, t, g)
                pg.screenshot(path=str(shots / f"ribbon-{t}-{w}-{int(files)}.png"),
                              clip={"x": 0, "y": 0, "width": w, "height": 130})
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
