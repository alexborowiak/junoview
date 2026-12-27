# ruff: noqa: F811
"""The References tab on a presentation, in a browser: Add reference (a DOI
fills it in, kept where it is asked to be, Add and cite), Insert
citation's list, Bibliography, and Cross-reference by that name.

Journal article references are separate from the internal references of
Cross-reference, so the two are named differently.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set
``JUNOVIEW_SHOTS`` to a folder to keep a screenshot of each step.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_logbook_word_features_in_a_browser import (  # noqa: F401
    _new_logbook,
    page,
    site,
)
from test_references_by_hand_in_a_browser import src_fill

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 50, "h": 12, "size": 3,
     "text": "Ice is thinning"}]},
    {"layout": "blank", "sid": "s1", "annots": []}]

PRES = ("window.SemDeckParse(window.SemDeckFileHtml())"
        ".presentations[0]")

DOI_BIB = ("@article{Smith_2020, title={Sea ice in a warming world}, "
           "volume={33}, number={4}, journal={Journal of Climate}, "
           "author={Smith, Jane A. and Doe, John}, year={2020}, "
           "pages={101--120}, doi={10.1000/xyz123}}")

#: on a file of its own with no sources: New .bib file is a project's, and
#: Export .bib comes with the first source
TAB_DOORS = ["ref-add", "ref-import", "lb-refs-tab", "lb-cite", "lb-bib",
             "lb-ref"]


def shot(pg, name):
    where = os.environ.get("JUNOVIEW_SHOTS")
    if where:
        pg.screenshot(path=os.path.join(where, f"{name}.png"))


def shown(pg, ids):
    return pg.evaluate("(ids)=>ids.filter(i=>{const b=document."
                       "getElementById(i);return !!(b&&b.offsetWidth>0);})",
                       ids)


def select_box(pg, i):
    pg.evaluate("""(i)=>{const e=document.querySelector(
      '#deck-stage .annot-layer [data-idx="'+i+'"]');
      const r=e.getBoundingClientRect();
      for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])
        e.dispatchEvent(new MouseEvent(t,{bubbles:true,clientX:r.x+4,
          clientY:r.y+4}));}""", i)
    pg.wait_for_timeout(300)


def test_a_presentation_has_the_references_tab(open_deck):
    pg = open_deck(DECK)
    tab = pg.evaluate("(()=>{const t=document.getElementById('rbn-tab-lbrefs');"
                      "return t.offsetWidth>0?t.textContent.trim():''})()")
    assert tab == "References"
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(500)
    assert shown(pg, TAB_DOORS) == TAB_DOORS
    assert shown(pg, ["ref-file", "ref-export"]) == []
    # a logbook's own (Contents, Footnotes) stay a logbook's
    assert shown(pg, ["lb-toc", "lb-hnum", "lb-fn"]) == []
    # words on every button, and one row at a laptop's window
    words = pg.evaluate("(ids)=>ids.map(i=>document.getElementById(i)"
                        ".textContent.trim())", TAB_DOORS)
    assert words == ["Add reference", "Import .bib", "All references",
                     "Insert citation", "Bibliography", "Cross-reference"], words
    shot(pg, "1-references-tab")
    # its groups side by side: the ribbon never wraps (a group may stack
    # its buttons two high to use its room)
    tops = pg.evaluate("[...new Set([...document.querySelectorAll("
                       "'#edit-tools .rbn-grp[data-tab=lbrefs]')]"
                       ".filter(g=>g.offsetWidth>0).map(g=>Math.round("
                       "g.getBoundingClientRect().top)))]")
    assert len(tops) == 1, tops
    # Text's internal one is a Cross-reference too, never "Reference"
    assert pg.evaluate("document.querySelector('#tx-ref span')"
                       ".textContent") == "Cross-reference"
    shot(pg, "1-references-tab")


def test_add_source_by_doi_and_cite_it_where_you_were(open_deck):
    pg = open_deck(DECK)
    pg.route("**/api/doi*", lambda rt: rt.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"doi": "10.1000/xyz123", "bibtex": DOI_BIB})))
    # a box selected brings Style forward; References is pressed again
    select_box(pg, 1)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('ref-add').click()")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    # the kinds a source can be, Journal article first and pressed
    kinds = pg.evaluate("[...document.querySelectorAll('#src-types .src-type')]"
                        ".map(b=>[b.textContent,b.getAttribute('aria-checked')])")
    assert kinds[0] == ["Journal article", "true"], kinds
    assert [k[0] for k in kinds] == [
        "Journal article", "Book", "Chapter in a book", "Conference paper",
        "Thesis", "Report", "Web page", "Other"]
    # three places to keep it outside a project: none is a project's
    places = pg.evaluate("[...document.querySelectorAll('#src-where "
                         ".src-place')].map(l=>l.querySelector('.src-pl')"
                         ".textContent)")
    assert places == ["Only this presentation", "Global references"], places
    # its verbs in sight in a laptop's window, the fields scrolling
    assert pg.evaluate("(()=>{const r=document.getElementById('src-cite')"
                       ".getBoundingClientRect();return r.bottom<=innerHeight"
                       "&&r.height>0})()")
    shot(pg, "2-add-source")
    pg.fill("#src-find", "https://doi.org/10.1000/xyz123")
    pg.click("#src-find-go")
    pg.wait_for_function("document.getElementById('src-title').value"
                         "==='Sea ice in a warming world'")
    assert pg.evaluate("document.getElementById('src-author').value") \
        == "Smith, Jane A.\nDoe, John"
    assert pg.evaluate("document.getElementById('src-pages').value") \
        == "101–120"
    assert pg.evaluate("document.getElementById('src-key').value") \
        == "smith2020"
    shot(pg, "3-filled-from-doi")
    pg.click("#src-cite")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.getElementById('src-dlg').hidden")
    p = pg.evaluate(PRES)
    assert p["bib"]["smith2020"]["journal"] == "Journal of Climate"
    assert p["bib"]["smith2020"]["pages"] == "101--120"
    # Add and cite: at the end of the selected text box
    assert p["slides"][0]["annots"][1]["text"] \
        == "Ice is thinning [@smith2020]"
    shot(pg, "4-cited")


def test_insert_citation_picks_from_a_list_and_bibliography(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.bib={
      smith2020:{type:'article',author:'Smith, Jane',year:'2020',
        title:'Sea ice',journal:'Nature'},
      lee2019:{type:'book',author:'Lee, Ann and Park, Bo',year:'2019',
        title:'Salinity',publisher:'CUP'}};}""")
    select_box(pg, 1)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('lb-cite').click()")
    pg.wait_for_function("!document.getElementById('cite-pick').hidden")
    rows = pg.evaluate("[...document.querySelectorAll('#cite-pick .cp-row')]"
                       ".map(r=>r.querySelector('.cp-who').textContent)")
    assert rows == ["Lee & Park 2019", "Smith 2020"], rows
    # under the door, inside the window
    box = pg.evaluate("(()=>{const r=document.getElementById('cite-pick')"
                      ".getBoundingClientRect(),b=document.getElementById("
                      "'lb-cite').getBoundingClientRect();return [r.top-b.bottom,"
                      "r.left>=16,r.right<=innerWidth-16]})()")
    assert 0 <= box[0] <= 10 and box[1] and box[2], box
    shot(pg, "5-insert-citation")
    pg.fill("#cite-pick-q", "sea")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.querySelectorAll('#cite-pick .cp-row')"
                       ".length") == 1
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.getElementById('cite-pick').hidden")
    p = pg.evaluate(PRES)
    assert p["slides"][0]["annots"][1]["text"] \
        == "Ice is thinning [@smith2020]"
    # Bibliography: a box that fills itself; pressed again, the same one
    pg.evaluate("document.getElementById('lb-bib').click()")
    pg.wait_for_timeout(500)
    p = pg.evaluate(PRES)
    bibs = [a for a in p["slides"][0]["annots"] if a.get("bib")]
    assert len(bibs) == 1
    shot(pg, "6-bibliography")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('lb-bib').click()")
    pg.wait_for_timeout(500)
    p = pg.evaluate(PRES)
    assert sum(1 for s in p["slides"] for a in s.get("annots", [])
               if a.get("bib")) == 1
    assert pg.evaluate("SemApp.deckState().slide") == 0


def test_with_no_sources_the_list_says_how_to_add_one(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.evaluate("document.getElementById('lb-cite').click()")
    pg.wait_for_function("!document.getElementById('cite-pick').hidden")
    assert pg.inner_text("#cite-pick .cp-none").strip() == "No sources yet."
    assert "Add reference" in pg.inner_text("#cite-pick-add")
    pg.evaluate("document.getElementById('cite-pick-add').click()")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    assert pg.evaluate("document.getElementById('cite-pick').hidden")
    src_fill(pg, kind="Book", author="Lee, Ann", title="Salinity",
             publisher="CUP", year="2019", ok="#src-ok")
    p = pg.evaluate(PRES)
    assert p["bib"]["lee2019"] == {"type": "book", "author": "Lee, Ann",
                                   "title": "Salinity", "publisher": "CUP",
                                   "year": "2019"}


TRIP_NOTES = {"name": "Trip - notes", "slides": [
    {"layout": "blank", "sid": "t0", "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 60, "h": 12, "size": 3,
         "text": "Ponds"}]}]}
TRIP = {"name": "Trip", "kind": "binder", "slides": [],
        "members": [{"deck": "Trip - notes", "own": 1}],
        "at": "Trip - notes"}


@pytest.fixture
def project(browser, tmp_path):  # noqa: F811
    decks = as_presentations([TRIP_NOTES, TRIP])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('junoview:intro','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def test_references_file_makes_the_projects_and_add_source_keeps_there(
        project):
    """References › New .bib file: named, made, and shown in the References
    pane rather than opened automatically as a tab. Add reference offers it
    first."""
    pg = project
    pg.evaluate("SemApp.deckFolderOpen('Trip','Trip - notes')")
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Trip'",
                         timeout=20000)
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemApp.projFiles().length") == 0
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('ref-file').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.click("#ask-ok")
    pg.wait_for_timeout(800)
    files = pg.evaluate("SemApp.projFiles().map(f=>[f.id,f.path])")
    assert [f[1] for f in files] == ["references.bib"], files
    assert pg.evaluate("SemApp.projPage()") != "f:" + files[0][0]
    assert not pg.evaluate("document.getElementById('citepane').hidden")
    shot(pg, "7-references-file")
    # Add reference: the project's references file is the first place
    pg.evaluate("document.getElementById('ref-add').click()")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    places = pg.evaluate("[...document.querySelectorAll('#src-where "
                         ".src-place')].map(l=>[l.querySelector('.src-pl')"
                         ".textContent,l.querySelector('input').checked])")
    assert places[0] == ["This project’s references file", True], places
    src_fill(pg, kind="Thesis", author="Ng, Tui", title="Melt ponds",
             school="Otago", year="2021")
    text = pg.evaluate("SemApp.projFiles()[0].text")
    assert "@phdthesis{ng2021," in text and "school = {Otago}" in text, text


def test_a_logbook_on_the_site_finds_a_doi_and_cites_it(page):
    """The website has no app server: Find it by its DOI asks doi.org
    itself. A logbook's References tab keeps its Contents and Footnotes
    beside the Sources, on one row."""
    pg, ctx, _ = page
    pg.route("https://doi.org/**", lambda rt: rt.fulfill(
        status=200, content_type="application/x-bibtex", body=DOI_BIB))
    _new_logbook(pg)
    pg.keyboard.type("Ice is thinning", delay=0)
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(500)
    assert shown(pg, TAB_DOORS + ["lb-toc", "lb-fn"]) \
        == TAB_DOORS + ["lb-toc", "lb-fn"]
    tops = pg.evaluate("[...new Set([...document.querySelectorAll("
                       "'#edit-tools .rbn-grp[data-tab=lbrefs]')]"
                       ".filter(g=>g.offsetWidth>0).map(g=>Math.round("
                       "g.getBoundingClientRect().top)))]")
    assert len(tops) == 1, tops
    shot(pg, "8-logbook-references-tab")
    pg.evaluate("document.getElementById('ref-add').click()")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    pg.fill("#src-find", "10.1000/xyz123")
    pg.click("#src-find-go")
    pg.wait_for_function("document.getElementById('src-title').value"
                         "==='Sea ice in a warming world'")
    assert pg.evaluate("document.getElementById('src-key').value") \
        == "smith2020"
    pg.click("#src-cite")
    pg.wait_for_timeout(900)
    assert pg.evaluate("[...document.querySelectorAll('.lb-live .lb-cite')]"
                       ".map(s=>s.dataset.show)") == ["[1]"]
    assert pg.evaluate("SemApp.deckPres().bib.smith2020.doi") \
        == "10.1000/xyz123"


def test_typing_then_the_mouse_cites_where_the_caret_was(open_deck):
    """The way a person does it: the caret in a box's words, then the
    References tab and Insert citation pressed with the mouse."""
    pg = open_deck(DECK)
    pg.evaluate("""()=>{const p=SemApp.deckPres();p.bib={
      smith2020:{type:'article',author:'Smith, Jane',year:'2020',
        title:'Sea ice',journal:'Nature'}};}""")
    pg.dblclick("#deck-stage .annot-layer [data-idx='1'] .an-tx")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Home")
    for _ in range(3):
        pg.keyboard.press("ArrowRight")     # "Ice| is thinning"
    pg.wait_for_timeout(200)
    pg.click("#rbn-tab-lbrefs")
    pg.wait_for_timeout(300)
    pg.click("#lb-cite")
    pg.wait_for_function("!document.getElementById('cite-pick').hidden")
    pg.click("#cite-pick .cp-row")
    pg.wait_for_timeout(600)
    p = pg.evaluate(PRES)
    assert p["slides"][0]["annots"][1]["text"] \
        == "Ice [@smith2020] is thinning", p["slides"][0]["annots"][1]
