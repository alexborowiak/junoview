"""A tab's page while the mouse rests on the tab, in a real browser.

Hovering a bottom or top tab shows its page, and moving the mouse away
returns to the current one. The behaviour can be switched off in settings.

A project with a talk, a notes page, a logbook and a starboard, each
looked at from another with a real mouse; what is on screen, what is
stored and what is being typed are the same after a look as before it.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, center, deck, launch, serve
from junoview.notebook.loader import load_doc
from junoview.render.page import render_page
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

P = "Sea ice - "
NOW = 1764000000000
LINE = "The ocean takes up most of the extra heat. " * 6


def _records() -> list[dict]:
    talk = deck(P + "Talk", 6)
    log = {"name": P + "Logbook", "kind": "logbook", "page": "a4p",
           "flow": {"k": "text", "text": "Field notes\n" + LINE,
                    "html": '<p data-st="h1">Field notes</p>'
                            + f"<p>{LINE}</p>" * 12},
           "slides": [{"layout": "blank", "panes": [], "annots": [
               {"k": "text", "flow": 1, "x": 12, "y": 8, "w": 76, "h": 84,
                "text": ""}]}]}
    star = {"name": P + "Board", "kind": "starboard",
            "tokens": {"c": {"page": "#ffffff"}}, "sbl": {"grid": "dots"},
            "slides": [{"layout": "blank", "panes": [], "annots": [
                {"k": "text", "x": 10, "y": 10, "w": 40, "bg": 0,
                 "text": "Centre idea", "size": 5, "color": "#12355b"}]}]}
    notes = {"name": P + "Notes", "kind": "notes",
             "slides": [{"layout": "blank", "panes": [], "annots": []}],
             "cards": [{"id": f"n{i}", "title": f"Note {i}", "made": NOW,
                        "at": NOW, "text": "Look at the ice edge again."}
                       for i in range(5)]}
    members = [talk, log, star, notes]
    binder = {"name": "Sea ice", "kind": "binder", "slides": [],
              "members": [{"deck": d["name"], "own": 1} for d in members],
              "at": talk["name"], "play": "one"}
    return [deck("Loose talk", 4), *members, binder]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    two = render_page([load_doc(ROOT / "examples" / f"{n}.ipynb")
                       for n in ("example_climate_analysis", "example_widget")],
                      mode="web", app_cfg={"web": {}}, asset_base="")
    (out / "two.html").write_text(two, encoding="utf-8")
    lib = tmp_path_factory.mktemp("lib") / "library.junoview"
    lib.write_text(json.dumps({"junoview": 1, "presentations": _records()}),
                   encoding="utf-8")
    url, stop = serve(out)
    yield url, lib
    stop()


def _open(site, page_path=""):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site[0] + page_path)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(1)

    def done():
        ctx.close()
        browser.close()
        pw.stop()
        assert not errors, errors
    return pg, done


@pytest.fixture()
def project(site):
    """The project with all four files open, the talk on screen."""
    pg, done = _open(site)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(site[1]))
    time.sleep(3)
    pg.keyboard.press("Escape")
    pg.evaluate("SemApp.deckChoose('Sea ice')")
    time.sleep(2)
    for nm in ("Board", "Notes", "Logbook", "Talk"):
        if not pg.evaluate("!!document.getElementById('deck-folder')"):
            _click(pg, "#sht-contents")
            time.sleep(0.6)
        c = center(pg, f'#deck-folder .fdp-row[data-deck="{P}{nm}"] .ct-go')
        pg.mouse.dblclick(c[0], c[1])
        pg.wait_for_function(
            f"()=>SemApp.deckPres().name==={json.dumps(P + nm)}"
            "&&!document.getElementById('deck-folder')", timeout=10000)
        time.sleep(0.6)
    yield pg
    done()


@pytest.fixture()
def reader(site):
    """Two notebooks open, the first on screen."""
    pg, done = _open(site, "two.html")
    yield pg
    done()


def _click(pg, sel, text=None):
    c = center(pg, sel, 0, text)
    assert c, (sel, text)
    pg.mouse.move(c[0], c[1], steps=3)
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)


TOP = "#top-tabstrip .tab"
FOOT = "#deck-sheets .sht-tab"


def _tab(pg, sel, words):
    # a tab the title row's strip has scrolled out of sight is scrolled to,
    # as a person would before pointing at it
    c = pg.evaluate("""([s,t])=>{const e=[...document.querySelectorAll(s)]
      .filter(e=>e.getClientRects().length&&e.textContent.indexOf(t)>=0)[0];
      if(!e) return null;e.scrollIntoView({block:'nearest',inline:'nearest'});
      const r=e.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""", [sel, words])
    assert c, (sel, words)
    return c


def _rest(pg, sel, words, wait=1.2):
    c = _tab(pg, sel, words)
    pg.mouse.move(c[0], c[1] - 2)
    pg.mouse.move(c[0], c[1], steps=2)
    time.sleep(wait)
    return c


def _away(pg):
    pg.mouse.move(640, 420, steps=3)
    time.sleep(0.6)


def _look(pg):
    """The words of the look, or None with nothing looked at."""
    return pg.evaluate("""()=>{const e=document.getElementById('tab-look')
      ||document.querySelector('.tab-look-up');
      return e?e.textContent.replace(/\\s+/g,' '):null;}""")


def _state(pg):
    return pg.evaluate("""()=>{const ls={};
      for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);
        ls[k]=localStorage.getItem(k);}
      return JSON.stringify([SemApp.deckPres(),SemApp.deckState(),
        location.hash,SemApp.active,window.scrollY,ls,
        document.documentElement.scrollHeight]);}""")


def test_the_notes_seen_from_a_talk_and_back_to_the_typing(project):
    pg = project
    # a box being typed in on the talk
    box = center(pg, "#deck-stage .annot-layer .an-text")
    pg.mouse.click(box[0], box[1])
    time.sleep(0.3)
    pg.mouse.dblclick(box[0], box[1])
    pg.wait_for_function("!!document.querySelector('.an-tx[contenteditable=true]')")
    pg.keyboard.press("End")
    pg.keyboard.type(" one")
    time.sleep(0.4)
    _rest(pg, TOP, "Notes")
    words = _look(pg)
    assert words and "Note 3" in words and "Look at the ice edge again" in words
    assert pg.evaluate("document.querySelector('.tab.tab-looking .tab-t')"
                       ".textContent") == "Notes"
    # ...still the talk, still being typed in
    assert pg.evaluate("SemApp.deckPres().name") == P + "Talk"
    assert pg.evaluate("document.activeElement.isContentEditable")
    _away(pg)
    assert _look(pg) is None
    pg.keyboard.type(" two")
    time.sleep(0.3)
    assert " one two" in pg.evaluate(
        "document.querySelector('.an-tx[contenteditable=true]').textContent")


def test_each_kind_of_file_and_nothing_stored(project):
    pg = project
    _away(pg)
    time.sleep(1)
    was = _state(pg)
    for words, seen in (("Logbook", "Field notes"), ("Board", "Centre idea"),
                        ("Notes", "Note 4")):
        _rest(pg, TOP, words)
        assert seen in (_look(pg) or ""), words
    _away(pg)
    assert _look(pg) is None
    assert _state(pg) == was
    # from the bar under the slide too, and the talk from the notes
    _rest(pg, FOOT, "Board")
    assert "Centre idea" in (_look(pg) or "")
    _away(pg)
    assert _look(pg) is None
    c = _tab(pg, TOP, "Notes")
    pg.mouse.click(c[0], c[1])
    pg.wait_for_function(f"()=>SemApp.deckPres().name==={json.dumps(P + 'Notes')}")
    _away(pg)
    time.sleep(0.5)
    _rest(pg, TOP, "Talk")
    assert "of 6" in (_look(pg) or "")
    # the board's grid shows behind its things: the frame covers nothing
    _rest(pg, TOP, "Board")
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '.lk-board .print-page,.lk-board .slide')].every(e=>
      getComputedStyle(e).backgroundColor==='rgba(0, 0, 0, 0)')""")
    _away(pg)


def test_the_slide_you_left_is_the_one_shown_and_the_wheel_reads_on(project):
    pg = project
    pg.evaluate("SemApp.deckGo(3)")
    time.sleep(0.6)
    c = _tab(pg, TOP, "Notes")
    pg.mouse.click(c[0], c[1])
    time.sleep(1)
    _away(pg)
    _rest(pg, TOP, "Talk")
    # the fourth slide is the one in view
    at = """()=>{const h=document.getElementById('tab-look'),
      H=h.getBoundingClientRect();
      return [...h.querySelectorAll('.lk-pic')].findIndex(e=>{
        const r=e.getBoundingClientRect();
        return (r.top+r.bottom)/2>H.top&&(r.top+r.bottom)/2<H.bottom;});}"""
    assert pg.evaluate(at) == 3
    assert "Slide 4 of 6" in _look(pg)
    pg.mouse.wheel(0, 700)
    time.sleep(0.6)
    assert pg.evaluate(at) == 4
    _away(pg)
    assert pg.evaluate("SemApp.deckPres().name") == P + "Notes"


def test_the_files_and_the_notes_beside_it_stay(project):
    """A look covers what belongs to the open file. The project's own lists
    at the side, its files and Quick note, stay beside it; the thumbnails
    are the open file's, and nothing of them stands out round it."""
    pg = project
    said = """()=>{const k=document.getElementById('tab-look')
      .getBoundingClientRect(),p=[...document.querySelectorAll(
        '#filespane,#jnpane,#deck-create')].filter(e=>
        e.getClientRects().length).map(e=>e.getBoundingClientRect());
      const add=document.getElementById('film-adds');
      return {look:Math.round(k.left),panel:p.map(b=>Math.round(b.right)),
        add:!!add&&add.getClientRects().length>0
          &&getComputedStyle(add).visibility!=='hidden'};}"""
    for pane, beside in (("film", False), ("filespane", True),
                         ("jnpane", True)):
        on = pg.evaluate("p=>{const b=document.querySelector("
                         "'.pane-tab[data-pane=\"'+p+'\"]');"
                         "return b.getAttribute('aria-pressed')==='true';}",
                         pane)
        if not on:
            _click(pg, f'.pane-tab[data-pane="{pane}"]')
        _rest(pg, TOP, "Logbook")
        got = pg.evaluate(said)
        if beside:
            assert got["look"] >= max(got["panel"]) - 1, (pane, got)
        else:
            assert got["look"] <= 1 and not got["add"], (pane, got)
        _away(pg)
        assert _look(pg) is None


def test_the_words_of_a_look_are_the_size_they_are_on_the_slide(project):
    """The look draws the slide at its own size and then zooms it to the
    window, so in a small window its words are small with it, no smaller."""
    pg = project
    pg.set_viewport_size({"width": 1000, "height": 620})
    time.sleep(0.8)
    share = """q=>{const t=[...document.querySelectorAll(q+' .an-text')]
        .filter(e=>e.getClientRects().length&&/Slide 1 of 6/
          .test(e.textContent))[0];
      const w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT);let n;
      while((n=w.nextNode())&&!/Slide 1/.test(n.nodeValue));
      const r=document.createRange();r.selectNodeContents(n);
      return 100*r.getClientRects()[0].height
        /t.closest('.slide').getBoundingClientRect().height;}"""
    slide = pg.evaluate(share, "#deck-stage")
    c = _tab(pg, TOP, "Logbook")
    pg.mouse.click(c[0], c[1])
    pg.wait_for_function(
        f"()=>SemApp.deckPres().name==={json.dumps(P + 'Logbook')}")
    _away(pg)
    time.sleep(0.5)
    _rest(pg, TOP, "Talk")
    assert "Slide 1 of 6" in (_look(pg) or "")
    look = pg.evaluate(share, "#tab-look")
    assert abs(look - slide) < 0.15, (look, slide)
    _away(pg)


def test_passing_over_a_press_and_a_key(project):
    pg = project
    _away(pg)
    # the mouse on its way along the tabs shows nothing
    for words in ("Board", "Notes", "Logbook"):
        c = _tab(pg, TOP, words)
        pg.mouse.move(c[0], c[1], steps=3)
        time.sleep(0.12)
        assert _look(pg) is None, words
    _away(pg)
    # the tab on screen needs no look
    _rest(pg, TOP, "Talk")
    assert _look(pg) is None
    # a key ends the look, and goes where it always goes
    _rest(pg, TOP, "Notes")
    assert _look(pg)
    pg.keyboard.press("PageDown")
    time.sleep(0.4)
    assert _look(pg) is None
    _away(pg)
    # a click opens the tab, with no look left over it
    c = _rest(pg, TOP, "Notes")
    assert _look(pg)
    pg.mouse.click(c[0], c[1])
    time.sleep(1.2)
    assert pg.evaluate("SemApp.deckPres().name") == P + "Notes"
    assert _look(pg) is None


def test_it_can_be_turned_off(project):
    pg = project
    _click(pg, "#rbn-tab-view")
    assert pg.evaluate("document.getElementById('vw-tablook')"
                       ".getAttribute('aria-pressed')") == "true"
    _click(pg, "#sht-contents")
    time.sleep(0.6)
    _click(pg, "#rbn-tab-fcset")
    look = ("document.getElementById('fc-set-look')"
            ".getAttribute('aria-pressed')")
    assert pg.evaluate(look) == "true"
    _click(pg, "#fc-set-look")
    assert pg.evaluate(look) == "false"
    time.sleep(0.4)
    assert pg.evaluate("localStorage.getItem('junoview:tab-look')") == "0"
    assert pg.evaluate("document.getElementById('vw-tablook')"
                       ".getAttribute('aria-pressed')") == "false"
    _rest(pg, TOP, "Notes")
    assert _look(pg) is None
    _away(pg)
    # and on again, from the tab's own menu
    c = _tab(pg, TOP, "Notes")
    pg.mouse.click(c[0], c[1], button="right")
    time.sleep(0.4)
    row = pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '.tm-row,.sh-menu .vw-opt')].find(b=>b.offsetParent
        &&b.textContent.indexOf('page on hover')>=0);
      const say=b.textContent.trim();b.click();return say;}""")
    assert row == "Show a tab’s page on hover"      # no tick: it is off
    _away(pg)
    _rest(pg, TOP, "Notes")
    assert "Note 1" in (_look(pg) or "")


def test_a_notebook_seen_from_a_notebook_and_from_the_editor(reader):
    pg = reader
    # every figure in first: one that loads late makes the page longer
    pg.evaluate("document.querySelectorAll('img[loading=lazy]')"
                ".forEach(i=>{i.loading='eager';})")
    time.sleep(1.2)
    pg.evaluate("window.scrollTo(0,900)")
    time.sleep(0.8)
    was = _state(pg)
    _rest(pg, TOP, "example_widget")
    assert pg.evaluate("[...document.querySelectorAll('.tab-look-up')]"
                       ".map(e=>e.dataset.nb)") == ["example_widget"]
    pg.mouse.wheel(0, 500)
    time.sleep(0.4)
    assert pg.evaluate("document.querySelector('.tab-look-up').scrollTop") > 300
    assert pg.evaluate("window.scrollY") == 900
    _away(pg)
    assert _look(pg) is None and _state(pg) == was
    # the one the editor is open over, where it was being read
    pg.evaluate("document.getElementById('pr-newstar').click()")
    time.sleep(2)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    time.sleep(0.3)
    for _ in range(2):
        pg.keyboard.press("Escape")
        time.sleep(0.3)
    # the card at the top of the window and where it stands: the page's whole
    # height is an estimate until each card has been drawn, so a look may
    # settle it, but what is being read must not move
    place = """()=>{const c=[...document.querySelectorAll('.content .card')]
      .find(e=>e.getBoundingClientRect().bottom>0);
      return c?[c.id,c.textContent.slice(0,40),
        Math.round(c.getBoundingClientRect().top)]:null;}"""
    at = pg.evaluate(place)
    assert at
    _rest(pg, TOP, "example_climate_analysis")
    assert abs(pg.evaluate("document.querySelector('.tab-look-up').scrollTop")
               - 900) < 3
    _away(pg)
    assert pg.evaluate(place) == at
    assert pg.evaluate("window.scrollY") == 900
    assert pg.evaluate("document.getElementById('deck').dataset.kind") == "starboard"
    # and the board, from the notebook
    pg.evaluate("SemApp.activate(SemApp.order[0])")
    time.sleep(1)
    _away(pg)
    _rest(pg, TOP, "starboard")
    assert pg.evaluate("!!document.querySelector('#tab-look.tab-look-board')")
    _away(pg)
    assert _look(pg) is None and pg.evaluate("window.scrollY") == 900


def test_a_notebook_put_to_sleep_stays_asleep(reader):
    pg = reader
    pg.evaluate("""()=>{SemApp.shells['example_widget'].path='x/w.ipynb';
      return SemApp.napShell('example_widget');}""")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.shells['example_widget'].asleep===true")
    _rest(pg, TOP, "example_widget")
    assert "Click the tab to load this notebook again" in (_look(pg) or "")
    _away(pg)
    assert _look(pg) is None
    assert pg.evaluate("SemApp.shells['example_widget'].asleep===true")
