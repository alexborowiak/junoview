"""Open, as a tab per kind, in a real Chromium.

With notebooks, presentations and repositories already opened and one
notebook pinned: one tab shows at a time, the last one chosen is shown
again, and Left/Right move between them. A pin moves a row from Recent to
Pinned, for a presentation as for a notebook. A repository address that is
not valid says so in place. New presentation opens the template dialog, and
the panel fits in the window at a laptop's width and in Light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    click,
    deck,
    import_library,
    launch,
    library_file,
    open_page,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

G = "https://github.com/alexborowiak/ExtAnt-initial"
NBS = [G + "/blob/main/calc_03a_era5_moment_test.ipynb",
       G + "/blob/main/plot_04_slides.ipynb",
       G + "/blob/main/calc_04_sea_ice.ipynb"]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck("post-doc", 5),
                              deck("work-and-future-organisation", 14)])
    yield url, lib
    stop()


def _open(site, light=False, w=1366):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx, pg, errors = open_page(browser, url, light=light, w=w)
    pg.evaluate("""(a) => {const K='semweb:'+location.pathname;
      localStorage.setItem(K+':recent',JSON.stringify(a.nbs));
      localStorage.setItem(K+':pinned-nb',JSON.stringify([a.nbs[2]]));
      localStorage.setItem(K+':recent-repos',JSON.stringify([a.g]));}""",
                {"nbs": NBS, "g": G})
    pg.reload()
    time.sleep(2)
    import_library(pg, lib)
    # a presentation opened and left: the tabs' row, Open after it
    pg.evaluate("(n) => SemApp.deckChoose(n)", "post-doc")
    time.sleep(1.5)
    pg.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    return pw, browser, pg, errors


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _state(page):
    return page.evaluate("""() => {const p=document.getElementById('open-pop');
      const names=id=>[...document.querySelectorAll('#'+id+' .op-item')]
        .map(i=>i.querySelector('.op-nm').textContent
          +(i.querySelector('.op-pin.on')?' *':''));
      return {open:!p.hidden,
        tab:[...p.querySelectorAll('.op-tab')].filter(t=>
          t.getAttribute('aria-selected')==='true').map(t=>t.dataset.op),
        panels:[...p.querySelectorAll('.op-panel')].filter(x=>!x.hidden)
          .map(x=>x.id),
        focus:document.activeElement&&document.activeElement.id,
        nbPins:names('op-nb-pins'),nb:names('op-nb'),
        presPins:names('op-pres-pins'),pres:names('op-pres'),
        repoPins:names('op-repo-pins'),repo:names('op-repo')};}""")


def _pop(page):
    page.evaluate("SemApp.openPop()")
    page.wait_for_function("!document.getElementById('open-pop').hidden",
                           timeout=5000)
    time.sleep(0.6)


def test_a_tab_at_a_time_remembered_and_keyed(page):
    _pop(page)
    s = _state(page)
    # one layer: a tab, its panel, the link box ready to paste into
    assert s["tab"] == ["nb"] and s["panels"] == ["op-p-nb"]
    assert s["focus"] == "op-nb-in"
    assert s["nbPins"] == ["calc_04_sea_ice.ipynb *"]
    assert s["nb"] == ["calc_03a_era5_moment_test.ipynb",
                       "plot_04_slides.ipynb"]
    assert s["repo"] == ["alexborowiak/ExtAnt-initial"]
    click(page, "#op-tab-pres")
    s = _state(page)
    assert s["tab"] == ["pres"] and s["panels"] == ["op-p-pres"]
    assert "post-doc" in s["pres"]
    # Left and Right, as a tab list's keys
    page.evaluate("document.getElementById('op-tab-pres').focus()")
    page.keyboard.press("ArrowRight")
    time.sleep(0.3)
    assert _state(page)["tab"] == ["logbook"]
    page.keyboard.press("ArrowRight")
    time.sleep(0.3)
    assert _state(page)["tab"] == ["starboard"]
    page.keyboard.press("ArrowLeft")
    time.sleep(0.3)
    assert _state(page)["tab"] == ["logbook"]
    # Escape closes; the last tab is the next one shown
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert not _state(page)["open"]
    _pop(page)
    s = _state(page)
    assert s["tab"] == ["logbook"] and s["panels"] == ["op-p-pres"]


def test_a_pin_moves_a_row_to_pinned(page):
    _pop(page)
    click(page, "#op-nb .op-pin", 0)
    time.sleep(0.4)
    s = _state(page)
    assert s["nbPins"] == ["calc_03a_era5_moment_test.ipynb *",
                           "calc_04_sea_ice.ipynb *"]
    assert s["nb"] == ["plot_04_slides.ipynb"]
    # and back
    click(page, "#op-nb-pins .op-pin", 0)
    time.sleep(0.4)
    assert _state(page)["nbPins"] == ["calc_04_sea_ice.ipynb *"]
    # a presentation's, the editor's own pin
    click(page, "#op-tab-pres")
    assert _state(page)["presPins"] == []
    click(page, "#op-pres .op-pin", 0)
    time.sleep(0.5)
    s = _state(page)
    assert len(s["presPins"]) == 1 and s["presPins"][0].endswith(" *")
    assert s["presPins"][0][:-2] not in s["pres"]
    # a repository's, as a notebook's
    click(page, "#op-tab-nb")
    click(page, "#op-show-repos")
    click(page, "#op-repo .op-pin", 0)
    time.sleep(0.4)
    assert _state(page)["repoPins"] == ["alexborowiak/ExtAnt-initial *"]


def test_a_repository_address_that_is_not_one_says_so(page):
    _pop(page)
    click(page, "#op-tab-nb")
    click(page, "#op-show-repos")
    page.fill("#op-repo-in", "not a repository")
    page.keyboard.press("Enter")
    time.sleep(0.4)
    err = page.evaluate("""() => {const e=document.getElementById(
      'op-repo-err');return e.hidden?'':e.textContent;}""")
    assert err.startswith("That is not the address of a GitHub repository")
    assert _state(page)["open"]


def test_new_presentation_is_the_one_question(page):
    _pop(page)
    click(page, "#op-tab-pres")
    click(page, "#op-p-pres .op-acts .dbtn", 0, "New presentation")
    # its name, what it starts as and where it is kept, in one question
    page.wait_for_function(
        "!document.getElementById('ask-dlg').hidden&&document"
        ".getElementById('ask-t').textContent==='New presentation'",
        timeout=15000)
    assert page.evaluate("!!document.querySelector('#ask-dlg .tpl-card"
                         "[data-tpl=blank][aria-pressed=true]')")
    assert not _state(page)["open"]


@pytest.mark.parametrize("light,w", [(False, 1024), (True, 1280)])
def test_it_sits_in_the_window(site, light, w):
    pw, browser, pg, errors = _open(site, light=light, w=w)
    _pop(pg)
    for t in ("nb", "project", "pres", "logbook", "starboard"):
        click(pg, f"#op-tab-{t}")
        box = pg.evaluate("""() => {const r=document.getElementById(
          'open-pop').getBoundingClientRect();
          return [r.left,r.top,r.right,r.bottom,innerWidth,innerHeight];}""")
        assert box[0] >= 0 and box[1] >= 0, (t, box)
        assert box[2] <= box[4] and box[3] <= box[5], (t, box)
    # the category tabs stay on one line
    tops = pg.evaluate("""() => [...document.querySelectorAll('.op-tab:not([hidden])')]
      .map(t=>Math.round(t.getBoundingClientRect().top))""")
    assert len(set(tops)) == 1, tops
    assert not errors, errors
    browser.close()
    pw.stop()


def test_open_categories_and_repository_close(page):
    pg = page
    pg.evaluate("SemApp.openPop()")
    assert pg.evaluate("""() => [...document.querySelectorAll(
      '#open-pop .op-tab:not([hidden])')].map(x=>x.dataset.op)""") == [
          'nb', 'project', 'pres', 'logbook', 'starboard', 'notes']
    click(pg, '#op-tab-nb')
    click(pg, '#op-show-repos')
    assert pg.evaluate("!document.getElementById('op-p-repo').hidden")
    pg.keyboard.press('Escape')
    pg.evaluate("() => {SemApp.openRepo('https://github.com/example/repository');}")
    pg.wait_for_function("document.querySelector('#top-tabstrip .tg-repo-close')",
                         timeout=10000)
    click(pg, '#top-tabstrip .tg-repo-close')
    assert not pg.evaluate("!!document.querySelector('#top-tabstrip .tg-repo-close')")
