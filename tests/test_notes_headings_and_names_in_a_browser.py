"""Links to a heading, and other names for a note, in a browser.

[[Note#Heading]] links to a heading inside a note: the list after # offers
that note's headings, the link opens the note as a page at that heading, and
it keeps working when the heading is renamed (by an id on the heading). A
note can have other names (an Aliases line under its title): [[ and Go to
note find a note by any of them, Mentioned in looks for them too, and a link
may show the alias it was made with.

On a notes page of forty-five notes with long titles, Argo floats has the
headings Calibration and Drift and the other name Profiling floats:
[[Argo floats# lists its headings, narrowed as typed, and Enter links Drift
("Argo floats › Drift"), the heading given a label; [[Profil finds the note
by its other name and the link says that name; [[Argo floats#Calibration]]
and [[Profiling floats]] typed whole do the same. On the card the heading
link opens the note as a page at Drift. Drift renamed in the page keeps its
label: the link says the new name; Enter after it makes a line without the
label. Go to note finds the note by its other name; a note naming "profiling
floats" is under Mentioned in, and Link makes the naming a link that says it;
the Other names line under the title adds a name, which the board's search
finds. A checklist item links to a heading too. The links work after a
reload.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    deck,
    launch,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "Fieldwork - Notes"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[9].update(
        title="Argo floats", aliases=["Profiling floats"],
        text="Calibration\nSalinity drifts.\nDrift\nFloats drift at 1000 m.",
        html='<p data-st="h1">Calibration</p><p>Salinity drifts.</p>'
             '<p data-st="h2">Drift</p><p>Floats drift at 1000 m.</p>')
    cards[5].update(title="Cruise log",
                    text="The profiling floats were late this year.")
    cards.insert(0, {"id": "cl1", "title": "Field kit", "items": [
        {"id": "i1", "t": "Pack the CTD"}], "made": 5, "at": 5})
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, deck("sea-ice", 2)]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


def _boot(page):
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)


@pytest.fixture()
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 860})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    _boot(page)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", PAGE)
    time.sleep(1.5)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _note(pg, nid):
    return [n for n in pg.evaluate("n => SemApp.notesOf(n)", PAGE)
            if n["id"] == nid][0]


def _open(pg, nid):
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    time.sleep(.8)


def _end(pg, sel):
    pg.evaluate("""q => {const t=document.querySelector(q);t.focus();
      const s=getSelection();s.selectAllChildren(t);s.collapseToEnd();}""", sel)


ROWS = """[...document.querySelectorAll('.jn-ac .jn-ac-row')].map(r=>[
  r.querySelector('.jn-ac-t').textContent,
  (r.querySelector('.jn-ac-s')||{}).textContent||''])"""
LINKS = """q=>[...document.querySelectorAll(q+' a[data-jn]')].map(a=>[
  a.textContent,a.getAttribute('data-hd')||'',a.getAttribute('data-as')||''])"""


def _label(pg, heading):
    html = _note(pg, "k9")["html"]
    at = html.index(f">{heading}</p>")
    tag = html[html.rindex("<p", 0, at):at]
    return tag.split('data-lbl="')[1].split('"')[0] if "data-lbl" in tag else ""


def test_links_to_a_heading_and_by_another_name(pg):
    _open(pg, "k2")
    _end(pg, ".jn-modal .jn-ed-body")
    pg.keyboard.press("Enter")
    pg.keyboard.type("See [[Argo floats#")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('.jn-ac-h').textContent") == \
        "Link to a heading in “Argo floats”"
    assert pg.evaluate(ROWS) == [["Calibration", "Heading 1"],
                                 ["Drift", "Heading 2"]]
    pg.keyboard.type("dri")
    time.sleep(.3)
    assert pg.evaluate(ROWS) == [["Drift", "Heading 2"]]
    pg.keyboard.press("Enter")
    time.sleep(.5)
    drift = _label(pg, "Drift")
    assert drift                     # the heading got its label as linked
    # by another name: the note found, and the link says that name
    pg.keyboard.type("and [[Profil")
    time.sleep(.4)
    assert pg.evaluate(ROWS)[0] == ["Profiling floats",
                                    "Another name for “Argo floats”"]
    pg.keyboard.press("Enter")
    time.sleep(.4)
    # typed whole: a heading, and another name
    pg.keyboard.type("then [[Argo floats#Calibration]] and [[profiling floats]]")
    time.sleep(.6)
    calib = _label(pg, "Calibration")
    assert pg.evaluate(LINKS, ".jn-modal .jn-ed-body") == [
        ["Argo floats › Drift", drift, ""],
        ["Profiling floats", "", "Profiling floats"],
        ["Argo floats › Calibration", calib, ""],
        ["Profiling floats", "", "Profiling floats"]]
    pg.keyboard.press("Escape")
    time.sleep(.8)
    k2 = _note(pg, "k2")
    assert f'<a data-jn="k9" data-hd="{drift}">' in k2["html"]
    assert '<a data-jn="k9" data-as="Profiling floats">' in k2["html"]
    assert "See Argo floats › Drift and Profiling floats then" in k2["text"]
    # on the card: a press on the heading's link opens the note as a page
    # there, the heading lit
    pg.evaluate("""(()=>{const a=[...document.querySelectorAll(
      '#deck-notes .jn-card[data-id="k2"] a[data-hd]')][0];a.click();})()""")
    time.sleep(1.2)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-hd-lit')"
                       ".textContent") == "Drift"
    # the heading renamed where it stands keeps its label, and Enter after
    # it makes a line of words without it
    pg.evaluate("""(()=>{const h=document.querySelector(
      '.jn-pgv .jn-ed-body [data-st="h2"]');h.closest('.jn-ed-body').focus();
      const r=document.createRange();r.selectNodeContents(h);r.collapse(false);
      const s=getSelection();s.removeAllRanges();s.addRange(r);})()""")
    pg.keyboard.type(" and depth")
    pg.keyboard.press("Enter")
    pg.keyboard.type("A new line")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(1)
    html = _note(pg, "k9")["html"]
    assert html.count(f'data-lbl="{drift}"') == 1
    assert _label(pg, "Drift and depth") == drift
    assert pg.evaluate(LINKS, '#deck-notes .jn-card[data-id="k2"]')[0] == [
        "Argo floats › Drift and depth", drift, ""]
    time.sleep(.5)
    assert "Argo floats › Drift and depth" in _note(pg, "k2")["text"]
    # kept through a reload: the link still opens at its heading
    time.sleep(1.2)
    pg.reload()
    _boot(pg)
    pg.evaluate("n => SemApp.deckChoose(n)", PAGE)
    time.sleep(1.5)
    pg.evaluate("""(()=>{const a=[...document.querySelectorAll(
      '#deck-notes .jn-card[data-id="k2"] a[data-hd]')][1];a.click();})()""")
    time.sleep(1.2)
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-hd-lit')"
                       ".textContent") == "Calibration"


def test_other_names_are_found_everywhere(pg):
    # the line under the title says them, and takes another (a note with
    # headings opens as a page)
    # (in the middle of the window: the bottom of it may be under a toast)
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=k9]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.4)
    _open(pg, "k9")
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-ed-alias')"
                       ".value") == "Profiling floats"
    click(pg, ".jn-pgv .jn-ed-alias")
    pg.keyboard.press("End")
    pg.keyboard.type(", Floats, profiling FLOATS")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.8)
    assert _note(pg, "k9")["aliases"] == ["Profiling floats", "Floats"]
    # Go to note finds the note by another name
    pg.evaluate("document.querySelector('#deck-notes .jn-card').focus()")
    pg.keyboard.press("Control+o")
    time.sleep(.4)
    pg.keyboard.type("profiling")
    time.sleep(.3)
    assert pg.evaluate("""[...document.querySelectorAll('.jn-goto-row')]
      .map(r=>r.textContent)""")[0].startswith(
        "Argo floatsalso “Profiling floats”")
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # the board's search reads them
    ribbon_click(pg, "#jn-q")
    pg.keyboard.type("profiling")
    time.sleep(.5)
    shown = pg.evaluate("[...document.querySelectorAll('#deck-notes "
                        ".jn-card')].map(c=>c.dataset.id)")
    assert "k9" in shown and "k5" in shown
    pg.keyboard.press("Escape")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # Mentioned in: a note naming it by another name, and Link
    _open(pg, "k9")
    heads = pg.evaluate("[...document.querySelectorAll('.jn-pgv .jn-refs-h')]"
                        ".map(h=>h.textContent)")
    assert "Mentioned in1" in heads, heads
    click(pg, ".jn-pgv .jn-ref-link")
    time.sleep(.8)
    k5 = _note(pg, "k5")
    assert ('<a data-jn="k9" data-as="Profiling floats">profiling floats</a>'
            in k5["html"])
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert pg.evaluate(LINKS, '#deck-notes .jn-card[data-id="k5"]') == [
        ["Profiling floats", "", "Profiling floats"]]


def test_a_checklist_item_links_to_a_heading(pg):
    _open(pg, "cl1")
    item = '.jn-modal .jn-it[data-id="i1"] .jn-it-t'
    _end(pg, item)
    pg.keyboard.type(" and read [[Argo floats#Cal")
    time.sleep(.5)
    assert pg.evaluate(ROWS) == [["Calibration", "Heading 1"]]
    pg.keyboard.press("Enter")
    time.sleep(.4)
    pg.keyboard.press("Escape")
    time.sleep(.7)
    calib = _label(pg, "Calibration")
    it = _note(pg, "cl1")["items"][0]
    assert it["h"] == ('Pack the CTD and read <a data-jn="k9" '
                       f'data-hd="{calib}">Argo floats › Calibration</a> ')
    assert it["t"] == "Pack the CTD and read Argo floats › Calibration "


def test_a_heading_of_the_note_being_written(pg):
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=k9]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.4)
    _open(pg, "k9")
    _end(pg, ".jn-pgv .jn-ed-body")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Back up to [[#Cal")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('.jn-ac-h').textContent") == \
        "Link to a heading in this note"
    pg.keyboard.press("Enter")
    time.sleep(.5)
    calib = pg.evaluate("document.querySelector('.jn-pgv .jn-ed-body "
                        "[data-st=\"h1\"]').getAttribute('data-lbl')")
    assert calib
    assert pg.evaluate(LINKS, ".jn-pgv .jn-ed-body") == [
        ["Argo floats › Calibration", calib, ""]]
    pg.keyboard.press("Escape")
    time.sleep(1)
    assert _label(pg, "Calibration") == calib
    assert (f'<a data-jn="k9" data-hd="{calib}">Argo floats › '
            'Calibration</a>') in _note(pg, "k9")["html"]
