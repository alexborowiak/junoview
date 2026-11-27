"""A list of notes that keeps itself up to date, in a browser.

A project's notes page of forty-five notes with long titles and three books:
in a note opened as a page, Notes list on the page's row asks what the list
shows; Book as a table shows the three books with Author, Year and Read;
Change makes it cards by Year, the other way; a book renamed and a book added
are in the list at once, on the page and on the card; a press on a book opens
it; /list and Enter asks too, and Cancel leaves no list and no /list; Ctrl+Z
takes an inserted list back. The list is kept as a line of the note's text and
drawn again after a reload; Paste in on a slide puts the list of books there
as it is. 1300, 1200 and 1100 px, dark and light.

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
    INIT_LIGHT,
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

PAGE = "post-doc - Notes"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[3].update(title="Dune", type="book", at=2003,
                    props={"author": "Herbert", "year": 1965, "read": 1})
    cards[4].update(title="Foundation", type="book", at=2004,
                    props={"author": "Asimov", "year": 1951})
    cards[5].update(title="Hyperion", type="book", at=2005,
                    props={"author": "Simmons", "year": 1989, "read": 1})
    cards[9].update(title="Reading", text="Reading\nBooks this year.",
                    html='<p data-st="h1">Reading</p><p>Books this year.</p>')
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = deck("sea-ice", 2)
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in ("sea-ice", PAGE)]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, talk, proj]}), encoding="utf-8")
    return path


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


def _boot(page):
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)


def _page(browser, site, tmp_path, light=False, w=1300):
    ctx = browser.new_context(viewport={"width": w, "height": 860})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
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
    return ctx, page, errors


def _note(pg, nid):
    return [n for n in pg.evaluate("n => SemApp.notesOf(n)", PAGE)
            if n["id"] == nid][0]


def _open_page(pg, nid="k9"):
    pg.evaluate(f"document.querySelector('#deck-notes .jn-card[data-id={nid}]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.4)
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    time.sleep(1)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")


def _end(pg):
    pg.evaluate("""(()=>{const b=document.querySelector('.jn-pgv .jn-ed-body');
      b.focus();const s=getSelection();s.selectAllChildren(b);
      s.collapseToEnd();})()""")


def _ask(pg, v):
    """The question's rows, by their labels, set to these values."""
    pg.evaluate("""v => {for(const [k,val] of Object.entries(v)){
      const l=[...document.querySelectorAll('#ask-rows .ask-row-lab')]
        .find(x=>x.textContent===k);
      const el=document.getElementById(l.htmlFor);
      if(el.type==='checkbox') el.checked=!!val; else el.value=val;
      el.dispatchEvent(new Event('change'));}}""", v)
    time.sleep(.2)


BOX = """q=>{const b=document.querySelector(q);if(!b) return null;
  return {say:b.querySelector('.jn-nq-say').textContent,
    n:b.querySelector('.jn-nq-n').textContent,
    head:[...b.querySelectorAll('th')].map(x=>x.textContent),
    rows:[...b.querySelectorAll('tbody tr')].map(r=>[...r.children]
      .map(c=>c.textContent)),
    cards:[...b.querySelectorAll('.jn-nq-card .jn-nq-ct')].map(c=>c.textContent),
    list:[...b.querySelectorAll('.jn-nq-list .jn-nq-a')].map(c=>c.textContent)};}"""


def test_a_notes_list_kept_up_to_date(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _open_page(pg)
    _end(pg)
    pg.keyboard.press("Enter")
    # Insert's Notes list; the page has no row of its own
    click(pg, "#rbn-tab-images")
    ribbon_click(pg, "#jn-nq")
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('ask-t').textContent") == \
        "Live list of notes"
    _ask(pg, {"Type": "book", "Show as": "table"})
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    b = pg.evaluate(BOX, ".jn-pgv .jn-nq")
    assert b["say"] == "Books, by when edited" and b["n"] == "3 notes"
    assert b["head"] == ["Title", "Author", "Year", "Read", "Edited"]
    assert [r[:4] for r in b["rows"]] == [["Hyperion", "Simmons", "1989", "Yes"],
                                          ["Foundation", "Asimov", "1951", ""],
                                          ["Dune", "Herbert", "1965", "Yes"]]
    # Change: cards, by Year, the other way
    click(pg, ".jn-pgv .jn-nq .jn-nq-ch")
    time.sleep(.6)
    _ask(pg, {"Show as": "cards", "In the order of": "year",
              "The other way": True})
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    b = pg.evaluate(BOX, ".jn-pgv .jn-nq")
    assert b["cards"] == ["Hyperion", "Dune", "Foundation"]
    assert b["say"] == "Books, by Year, the other way"
    # a book renamed, and a book added: in the list at once
    pg.evaluate("window.__box=document.querySelector('.jn-pgv .jn-nq')")
    pg.evaluate("p => SemApp.notesDo(p,[{k:'set',ids:['k4'],"
                "f:{title:'Foundation and Empire'}},{k:'put',note:{id:'nb',"
                "title:'Solaris',type:'book',props:{year:1961},text:'',made:3,"
                "at:3}}])", PAGE)
    time.sleep(.8)
    assert pg.evaluate(BOX, ".jn-pgv .jn-nq")["cards"] == [
        "Hyperion", "Dune", "Solaris", "Foundation and Empire"]
    assert pg.evaluate("window.__box===document.querySelector('.jn-pgv .jn-nq')")
    # kept as a line of the note's words
    pg.keyboard.press("Escape")
    time.sleep(1)
    html = _note(pg, "k9")["html"]
    assert '<a data-nq="t=book&amp;s=year&amp;r=1&amp;w=cards">Notes list</a>' \
        in html
    # on the card too
    assert pg.evaluate(BOX, '#deck-notes .jn-card[data-id="k9"] .jn-nq')[
        "cards"] == ["Hyperion", "Dune", "Solaris", "Foundation and Empire"]
    # a press on a book opens it
    pg.evaluate("""(()=>{const c=[...document.querySelectorAll(
      '#deck-notes .jn-card[data-id="k9"] .jn-nq-card')].find(x=>
      x.textContent.startsWith('Dune'));c.scrollIntoView({block:'center'});})()""")
    time.sleep(.3)
    click(pg, '#deck-notes .jn-card[data-id="k9"] .jn-nq-card', text="Dune")
    time.sleep(.8)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Dune"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # kept through a reload
    time.sleep(1.2)
    pg.reload()
    _boot(pg)
    pg.evaluate("n => SemApp.deckChoose(n)", PAGE)
    time.sleep(1.5)
    assert pg.evaluate(BOX, '#deck-notes .jn-card[data-id="k9"] .jn-nq')[
        "n"] == "4 notes"
    assert not errors, errors
    ctx.close()


def test_slash_list_cancel_and_ctrl_z(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _open_page(pg)
    _end(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("/list")
    pg.keyboard.press("Enter")
    time.sleep(.6)
    assert pg.evaluate("!document.getElementById('ask-dlg').hidden")
    pg.evaluate("document.getElementById('ask-cancel').click()")
    time.sleep(.5)
    assert not pg.evaluate("!!document.querySelector('.jn-pgv .jn-nq')")
    assert "/list" not in pg.evaluate("document.querySelector('.jn-pgv "
                                      ".jn-ed-body').textContent")
    # again, answered: a list; Ctrl+Z takes it back
    _end(pg)
    pg.keyboard.type("/list")
    pg.keyboard.press("Enter")
    time.sleep(.6)
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    b = pg.evaluate(BOX, ".jn-pgv .jn-nq")
    assert b["say"] == "Notes, by when edited" and len(b["list"]) >= 40
    _end(pg)
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert not pg.evaluate("!!document.querySelector('.jn-pgv .jn-nq')")
    pg.keyboard.press("Escape")
    time.sleep(.8)
    assert "data-nq" not in (_note(pg, "k9").get("html") or "")
    assert not errors, errors
    ctx.close()


def test_paste_in_carries_the_list_as_it_is(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    pg.evaluate("p => SemApp.notesDo(p,[{k:'set',ids:['k9'],f:{html:"
                "'<p>Books:</p><p><a data-nq=\"t=book&amp;s=title\">Notes list"
                "</a></p>',text:'Books:\\nNotes list'}}])", PAGE)
    time.sleep(.5)
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.5)
    pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=images]')"
                ".click()")
    time.sleep(.4)
    click(pg, "#et-notes")
    time.sleep(.8)
    pg.evaluate("document.querySelector('#jnpane .jn-card[data-id=\"k9\"]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.3)
    click(pg, '#jnpane .jn-card[data-id="k9"] .jn-use .jn-btn', text="Paste in")
    time.sleep(.8)
    boxes = [a for a in pg.evaluate("SemApp.deckAnnots()")
             if "Books:" in (a.get("text") or "")]
    assert boxes, pg.evaluate("SemApp.deckAnnots()")
    assert boxes[0]["text"].split("\n")[-3:] == ["Dune", "Foundation",
                                                 "Hyperion"]
    assert boxes[0]["html"].count('data-jn="') == 3
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_list_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    pg.evaluate("p => SemApp.notesDo(p,[{k:'set',ids:['k9'],f:{html:"
                "'<p data-st=\"h1\">Reading</p><p><a data-nq=\"t=book&amp;"
                "w=table\">Notes list</a></p>',text:'Reading\\nNotes list'}}])",
                PAGE)
    time.sleep(.5)
    shots = tmp_path / "shots"
    shots.mkdir()
    for files in (True, False):
        pg.evaluate("on => SemApp.filesPaneSet(on)", files)
        time.sleep(.6)
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 860})
            time.sleep(.6)
            _open_page(pg)
            r = pg.evaluate("""(()=>{const b=document.querySelector(
              '.jn-pgv .jn-nq'),h=b.querySelector('.jn-nq-h');
              const k=[...h.children].filter(x=>x.offsetParent);
              const m=k.map(x=>{const r=x.getBoundingClientRect();
                return (r.top+r.bottom)/2;});
              return {one:Math.max(...m)-Math.min(...m)<4,
                inside:b.getBoundingClientRect().right<=
                  b.parentNode.getBoundingClientRect().right+1,
                rows:b.querySelectorAll('tbody tr').length};})()""")
            assert r["one"] and r["inside"] and r["rows"] == 3, (files, w, r)
            pg.screenshot(path=str(shots / f"list-{w}-{int(files)}.png"))
            pg.keyboard.press("Escape")
            time.sleep(.6)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
