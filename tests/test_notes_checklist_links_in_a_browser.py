"""Ctrl+Z takes back an embed, and a checklist item holds a link to a note,
in a browser.

On a notes page of forty-five notes with long titles: ![[Argo floats]] typed
in a note's text is an embed; Ctrl+Z takes it back to the text it was typed
as (and leaves it text), Ctrl+Y puts it in again; picked from the list it
goes the same way. In a checklist, [[ in an item opens the list of notes,
Enter links the one picked, [[Name]] typed whole links that note, ![[ is a
link there too; Enter in the middle of an item and Backspace at the start of
the next keep the links on each side; the card shows the links, a press on
one opens its note, as a press in the item does. The linked note lists the
checklist under Linked from, the item's line with it; a checklist item that
names a note without a link is under Mentioned in, and Link makes the naming
a link. A renamed note's link shows its new name, and the links are there
after a reload.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, deck, launch, serve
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
    cards[7].update(title="Data sources", text="Where the data comes from.")
    cards[9].update(title="Argo floats", text="Profiles to 2000 m.")
    cards[11].update(title="Mooring recovery", text="In May.")
    cards.insert(0, {"id": "cl1", "title": "Field kit", "items": [
        {"id": "i1", "t": "Pack the CTD"},
        {"id": "i2", "t": "Plan the mooring recovery with Jan"}],
        "made": 5, "at": 5})
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    # (with a talk beside it: a file of one page is named after the file)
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
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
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
    # (by its title: the middle of its words may be a link, which opens the
    # note it links to)
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    time.sleep(.8)


def _end(pg, sel):
    pg.evaluate("""q => {const t=document.querySelector(q);t.focus();
      const s=getSelection();s.selectAllChildren(t);s.collapseToEnd();}""", sel)


def _press_link(pg, sel, text):
    """A real press on a link's first line (a link that wraps has its middle
    between its two lines, on what is beside it)."""
    at = pg.evaluate("""([q,t]) => {const a=[...document.querySelectorAll(q)]
      .find(x=>x.textContent===t);const r=a.getClientRects()[0];
      return [r.left+Math.min(8,r.width/2),r.top+r.height/2];}""", [sel, text])
    pg.mouse.move(at[0], at[1], steps=4)
    time.sleep(.1)
    pg.mouse.click(at[0], at[1])
    time.sleep(.5)


BODY = """(()=>{const b=document.querySelector('.jn-modal .jn-ed-body');
  const c=b.cloneNode(true);c.querySelectorAll('.jn-emb').forEach(e=>
    e.replaceWith('[embed '+e.getAttribute('data-jn')+']'));
  return c.textContent.replace(/ /g,' ');})()"""


def test_ctrl_z_takes_back_an_embed(pg):
    _open(pg, "k2")
    _end(pg, ".jn-modal .jn-ed-body")
    pg.keyboard.press("Enter")
    pg.keyboard.type("See ")
    pg.keyboard.type("![[Argo floats]]")
    time.sleep(.6)
    assert pg.evaluate(BODY).endswith("See [embed k9]")
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    # back to the words it was typed as, and they stay words
    assert pg.evaluate(BODY).endswith("See ![[Argo floats]]")
    time.sleep(.5)
    assert "[embed" not in pg.evaluate(BODY)
    pg.keyboard.press("Control+y")
    time.sleep(.5)
    assert pg.evaluate(BODY).endswith("See [embed k9]")
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    # the text is a logbook's editor, whose Ctrl+Z takes back what was typed a
    # run at a time, not a letter: the next one takes the typing
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    assert "Argo" not in pg.evaluate(BODY)
    # picked from the list, the same
    _end(pg, ".jn-modal .jn-ed-body")
    pg.keyboard.press("Enter")
    pg.keyboard.type("See ![[Mooring")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('.jn-ac-h').textContent"
                       ).startswith("Show a note in this note")
    pg.keyboard.press("Enter")
    time.sleep(.5)
    assert pg.evaluate(BODY).endswith("See [embed k11]")
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert pg.evaluate(BODY).endswith("See ![[Mooring")
    pg.keyboard.press("Escape")       # the list's
    pg.keyboard.press("Escape")       # the note's
    time.sleep(.6)
    assert "data-em" not in (_note(pg, "k2").get("html") or "")


def test_a_checklist_item_holds_links_to_notes(pg):
    _open(pg, "cl1")
    item = '.jn-modal .jn-it[data-id="i1"] .jn-it-t'
    _end(pg, item)
    pg.keyboard.type(" and read [[Argo")
    time.sleep(.5)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-ac-row .jn-ac-t')]"
                       ".map(x=>x.textContent)")
    assert rows[0] == "Argo floats"
    pg.keyboard.press("Enter")
    time.sleep(.4)
    pg.keyboard.type("first")
    time.sleep(.3)
    # the link is one thing in the item, saying the note's name
    assert pg.evaluate(f"document.querySelector('{item} a[data-jn]')"
                       ".getAttribute('contenteditable')") == "false"
    # [[Name]] typed whole, and ![[ (a link in an item, not an embed)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Check [[Data sources]] and ![[Mooring recovery]] too")
    time.sleep(.6)
    assert not pg.evaluate("!!document.querySelector('.jn-modal .jn-it .jn-emb')")
    pg.keyboard.press("Escape")
    time.sleep(.7)
    items = _note(pg, "cl1")["items"]
    assert items[0]["t"] == "Pack the CTD and read Argo floats first"
    assert items[0]["h"] == ('Pack the CTD and read <a data-jn="k9">Argo floats'
                             '</a> first')
    assert items[1]["t"] == "Check Data sources and Mooring recovery too"
    assert items[1]["h"] == ('Check <a data-jn="k7">Data sources</a> and '
                             '<a data-jn="k11">Mooring recovery</a> too')
    # on the card: the links, and a press on one opens its note
    card = '#deck-notes .jn-card[data-id="cl1"]'
    assert pg.evaluate(f"[...document.querySelectorAll('{card} a[data-jn]')]"
                       ".map(a=>a.textContent)") == [
        "Argo floats", "Data sources", "Mooring recovery"]
    _press_link(pg, f"{card} a[data-jn]", "Argo floats")
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo floats"
    # Linked from: the checklist, with the item's line
    lines = pg.evaluate("""[...document.querySelectorAll('.jn-modal .jn-ref')]
      .map(r=>[r.querySelector('.jn-ref-t').textContent,
        [...r.querySelectorAll('.jn-ref-l')].map(l=>l.innerHTML)])""")
    assert ["Field kit", ["Pack the CTD and read <b>Argo floats</b> first"]] \
        in lines
    assert "cl1" not in pg.evaluate("SemApp.notesLinksOf('k9')")
    assert pg.evaluate("SemApp.notesLinksOf('cl1')") == ["k9", "k7", "k11"]
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # Enter in the middle keeps a link on each side; Backspace joins them
    _open(pg, "cl1")
    pg.evaluate("""(()=>{const t=document.querySelector(
      '.jn-modal .jn-it[data-id="i1"] .jn-it-t');t.focus();
      const a=t.querySelector('a[data-jn]'),r=document.createRange();
      r.setStartAfter(a);r.collapse(true);const s=getSelection();
      s.removeAllRanges();s.addRange(r);})()""")
    pg.keyboard.press("Enter")
    time.sleep(.4)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-it-t')]"
                       ".map(x=>[x.textContent,x.querySelectorAll('a').length])")
    assert rows[:2] == [["Pack the CTD and read Argo floats", 1], [" first", 0]]
    pg.keyboard.press("Backspace")
    time.sleep(.4)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-it-t')]"
                       ".map(x=>[x.textContent,x.querySelectorAll('a').length])")
    assert rows[0] == ["Pack the CTD and read Argo floats first", 1]
    # a press on a link in an item follows it too
    _press_link(pg, '.jn-modal .jn-it[data-id="i1"] a[data-jn]', "Argo floats")
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo floats"
    pg.keyboard.press("Escape")
    time.sleep(.5)


def test_a_checklist_item_naming_a_note_is_a_mention(pg):
    # "Plan the mooring recovery with Jan" names Mooring recovery (k11)
    _open(pg, "k11")
    heads = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-refs-h')]"
                        ".map(h=>h.textContent)")
    assert "Mentioned in1" in heads, heads
    assert pg.evaluate("""[...document.querySelectorAll('.jn-modal .jn-ref')]
      .map(r=>r.querySelector('.jn-ref-t').textContent)""") == ["Field kit"]
    click(pg, ".jn-modal .jn-ref-link")
    time.sleep(.8)
    it = [i for i in _note(pg, "cl1")["items"] if i["id"] == "i2"][0]
    assert it["h"] == 'Plan the <a data-jn="k11">mooring recovery</a> with Jan'
    assert it["t"] == "Plan the mooring recovery with Jan"
    heads = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-refs-h')]"
                        ".map(h=>h.textContent)")
    assert "Linked from1" in heads and "Mentioned in1" not in heads, heads
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # a renamed note's link says its new name, on the card and in the item
    pg.evaluate("n => SemApp.notesDo(n,[{k:'set',ids:['k11'],"
                "f:{title:'Recover the mooring',at:Date.now()}}])", PAGE)
    time.sleep(.6)
    card = '#deck-notes .jn-card[data-id="cl1"]'
    assert pg.evaluate(f"document.querySelector('{card} a[data-jn=\"k11\"]')"
                       ".textContent") == "Recover the mooring"
    # kept through a reload
    time.sleep(1.2)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    it = [i for i in _note(pg, "cl1")["items"] if i["id"] == "i2"][0]
    # the rename reaches the item's text as kept
    assert it["h"] == ('Plan the <a data-jn="k11">Recover the mooring</a> '
                       'with Jan')
    assert it["t"] == "Plan the Recover the mooring with Jan"
