"""Two files that show the same cell each keep their own picture, in Chromium.

The app and a real notebook that is run again between one step and the next:

* two files opened one after the other each show the figure they were saved
  with, and are saved with it again; so do two files of one project, whatever
  is saved meanwhile, and a file whose figures have short names, opened before
  its notebook is;
* a figure updated just before the window is closed comes back updated, and
  reaches the project's file;
* a live link follows the notebook and leaves the other files' copies alone,
  through Update, Put the old figure back, undo, redo and cutting the link; a
  slide, an object, a reused slide, a collection and a talk made of parts take
  the figure it shows as a kept copy;
* a cell put on a slide after its notebook was run again is the new figure,
  except in a file that shows the older one; so are the slides made from the
  notebook, and a page made again leaves the files kept with it alone;
* a file changed elsewhere only in its picture is another version of the file;
* two windows of one browser have every kept copy between them.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import re

import pytest

from app_browser_helpers import app, chromium
from decks_browser_helpers import INIT, ROOT, launch, serve
from junoview.notebook.loader import load_doc
from junoview.notebook.parser import parse_notebook
from junoview.render.page import deck_payload, render_page
from junoview.server.state import _PROJECT_FILE
from junoview.web import build_web

PICS = "ONE|TWO|THREE|FOUR"
SHOWN = ("()=>{const l=document.querySelector('#deck .annot-layer');"
         f"return ((l?l.innerHTML:'').match(/{PICS}/g)||[]).join()}}")
#: every slide's figures, and which are live links
REFS = """()=>{const p=SemApp.deckPres();return p.slides.map(s=>
  s.annots.filter(a=>a.ref).map(a=>[a.ref,!!(p.live||{})[a.ref]]))}"""
LISTED = "n=>SemApp.deckNames().some(d=>d.name===n)"


def _nb(word: str) -> dict:
    """A notebook with one figure: ``word``, drawn."""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">'
           f'<text x="10" y="50">{word}</text></svg>')
    return {"cells": [
        {"cell_type": "markdown", "id": "m1", "metadata": {},
         "source": "# Results"},
        {"cell_type": "code", "id": "c1", "metadata": {},
         "execution_count": 1, "source": "#| label: fig-a\nplot()",
         "outputs": [{"output_type": "display_data", "metadata": {}, "data": {
             "image/svg+xml": svg, "text/plain": "<Figure>"}}]}],
        "metadata": {"language_info": {"name": "python"}},
        "nbformat": 4, "nbformat_minor": 5}


@pytest.fixture(scope="module")
def anchor(tmp_path_factory):
    """What the figure's cell is called in its notebook."""
    p = tmp_path_factory.mktemp("nb") / "nb.ipynb"
    p.write_text(json.dumps(_nb("ONE")), encoding="utf-8")
    items = json.loads(deck_payload(load_doc(p)))["items"]
    return next(i["anchor"] for i in items if i.get("kind") == "figure")


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _text(n: str) -> dict:
    return {"k": "text", "oid": "t" + n, "x": 5, "y": 5, "w": 40, "h": 10,
            "text": "Words of " + n}


def _cell(n: str, ref: str) -> dict:
    return {"k": "cell", "oid": "o" + n, "x": 10, "y": 20, "w": 50, "h": 50,
            "ref": ref}


def _deck(name: str, *annots: dict, **more) -> dict:
    return {"name": name, "slides": [
        {"sid": "s" + name, "layout": "blank", "panes": [],
         "annots": [_text(name), *annots]}], **more}


def _kept(word: str) -> dict:
    return {"title": "Fig", "kind": "figure",
            "html": f'<div class="cardbody"><p class="kept">{word}</p></div>'}


def _file(name: str, ref: str, word: str) -> dict:
    """A presentation saved with its own copy of a cell."""
    return _deck(name, _cell(name, ref), emb={ref: _kept(word)})


def _import(pg, d: dict) -> None:
    pg.evaluate("t=>window.SemDeckImport(t)",
                json.dumps({"junoview": 1, "presentations": [d]}))
    pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=d["name"])


def _shows(pg, want: str) -> None:
    """The figures on the slide are ``want``, and stay so."""
    for _ in range(50):
        if pg.evaluate(SHOWN) == want:
            break
        pg.wait_for_timeout(100)
    pg.wait_for_timeout(350)
    assert pg.evaluate(SHOWN) == want


def _go(pg, name: str, want: str) -> None:
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=name)
    _shows(pg, want)


def _press(pg, key: str) -> None:
    pg.keyboard.press(key)
    pg.wait_for_timeout(600)


def _run_again(pg, folder, word: str) -> None:
    """The notebook run again, with another figure, and read again."""
    (folder / "nb.ipynb").write_text(json.dumps(_nb(word)), encoding="utf-8")
    pg.evaluate("()=>SemApp.reloadTab('nb')")
    pg.wait_for_function("""w=>[...document.querySelectorAll(
      '.nbshell:not(.coltab) .card')].some(c=>c.innerHTML.includes(w))""",
                         arg=word)
    pg.wait_for_timeout(500)


def _update(pg) -> None:
    """Update › every figure, and yes to the pictures it shows first."""
    pg.click("#hm-update")
    pg.wait_for_selector("#hm-upd-menu button")
    pg.evaluate("""()=>[...document.querySelectorAll('#hm-upd-menu button')]
      .find(b=>/every figure|whole pres/i.test(b.textContent)).click()""")
    pg.wait_for_selector("dialog.fig-review[open]", timeout=15000)
    pg.click(".fig-review .dbtn.primary")


def _project(folder) -> dict:
    """{presentation: {ref: the picture kept}} of the project's file."""
    d = json.loads((folder / _PROJECT_FILE).read_text(encoding="utf-8"))
    return {p["name"]: {r: (re.findall(PICS, json.dumps(e)) or ["?"])[0]
                        for r, e in (p.get("emb") or {}).items()}
            for p in d["presentations"]}


def _saved(pg, folder, ok) -> dict:
    """The project's file, saved now, once it is as ``ok`` says."""
    pg.evaluate("()=>{window.SemDeckConsolidate();}")
    got: dict = {}
    for _ in range(60):
        got = _project(folder)
        if ok(got):
            break
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(300)
    assert ok(_project(folder)), got
    return _project(folder)


def _pictures(kept: dict) -> list:
    return sorted(kept.values())


# ------------------------------------------------- opened from their files

def test_two_files_opened_in_turn_keep_their_own(browser, tmp_path):
    with app(browser, tmp_path, [_deck("start")], name="start") as pg:
        ref = "gone::cell:p3"
        for name, word in (("january", "ONE"), ("march", "TWO"),
                           ("april", "ONE")):
            _import(pg, _file(name, ref, word))
            _shows(pg, word)
            out = pg.evaluate(
                "window.SemDeckParse(window.SemDeckFileHtml())")
            [p] = [p for p in out["presentations"] if p["name"] == name]
            [(at, kept)] = p["emb"].items()
            assert kept["html"] == _kept(word)["html"]
            assert p["slides"][0]["annots"][1]["ref"] == at
        for name, word in (("january", "ONE"), ("march", "TWO"),
                           ("april", "ONE")):
            _go(pg, name, word)
        # one renamed, and all of it read again
        pg.evaluate("()=>{SemApp.deckRename('march');}")
        pg.wait_for_selector("#ask-dlg:not([hidden]) input")
        pg.fill("#ask-dlg input", "spring")
        pg.keyboard.press("Enter")
        pg.wait_for_function(LISTED, arg="spring")
        _go(pg, "spring", "TWO")
        pg.reload()
        pg.wait_for_function("window.SemApp && SemApp.deckLoad")
        pg.evaluate("SemApp.deckLoad()")
        pg.wait_for_function("typeof SemApp.deckChoose==='function'")
        pg.wait_for_timeout(900)
        for name, word in (("spring", "TWO"), ("january", "ONE")):
            _go(pg, name, word)


def test_two_files_of_a_project_keep_their_own(browser, tmp_path):
    ref = "gone::cell:p3"
    decks = [_deck("talk"), _file("january", ref, "ONE"),
             _file("march", ref, "TWO")]
    with app(browser, tmp_path, decks) as pg:
        # the project saved with neither of them open, and after each was
        for name, word in (("talk", ""), ("march", "TWO"),
                           ("january", "ONE")):
            _go(pg, name, word)
            got = _saved(pg, tmp_path, lambda g: "january" in g)
            assert [_pictures(got[n]) for n in ("january", "march")] \
                == [["ONE"], ["TWO"]]


def test_a_file_from_one_notebook_opened_before_it(browser, tmp_path,
                                                   anchor):
    """Its figure has no notebook in its name. The notebook, opened after it,
    has been run again since: the file still shows what it was saved with."""
    with app(browser, tmp_path, [_deck("start")], name="start") as pg:
        _import(pg, _file("talk", anchor, "ONE"))
        _shows(pg, "ONE")
        nb = tmp_path / "nb.ipynb"
        nb.write_text(json.dumps(_nb("TWO")), encoding="utf-8")
        pg.evaluate("p=>SemApp.openPath(p)", str(nb))
        pg.wait_for_function("SemApp.order.includes('nb')")
        pg.wait_for_timeout(1200)
        for name, word in (("talk", "ONE"), ("start", ""), ("talk", "ONE")):
            _go(pg, name, word)
        # and it is the notebook's cell: Update has the new figure for it
        _update(pg)
        _shows(pg, "TWO")


def test_only_the_picture_has_changed(browser, tmp_path):
    """The same file from somewhere else, with another figure in it and not
    a word of difference, is another version: it is asked about."""
    asks = "()=>!document.getElementById('ask-dlg').hidden"
    ref = "gone::cell:p3"
    with app(browser, tmp_path, [_deck("start")], name="start") as pg:
        _import(pg, _file("talk", ref, "ONE"))
        _shows(pg, "ONE")

        def opened(word):
            f = tmp_path / "talk.junoview"
            f.write_text(json.dumps({"junoview": 1, "presentations": [
                _file("talk", ref, word)]}), encoding="utf-8")
            with pg.expect_file_chooser() as fc:
                pg.evaluate("document.getElementById('deckfile').click()")
            fc.value.set_files(str(f))
            pg.wait_for_timeout(1500)

        opened("ONE")
        assert not pg.evaluate(asks)
        opened("TWO")
        assert pg.evaluate(asks)
        pg.evaluate("""()=>[...document.querySelectorAll('#ask-dlg button')]
          .find(b=>b.textContent.trim()==='Replace your copy').click()""")
        _shows(pg, "TWO")
        names = [d["name"] for d in pg.evaluate("SemApp.deckNames()")]
        assert [n for n in names if n.startswith("talk")] == ["talk"]


# --------------------------------------------------- closed soon after

def test_an_update_just_before_the_window_closes_is_kept(browser, tmp_path,
                                                         anchor):
    ref = "nb::" + anchor
    with app(browser, tmp_path, [_deck("talk", _cell("talk", ref))],
             notebook=_nb("ONE")) as pg:
        _saved(pg, tmp_path, lambda g: _pictures(g["talk"]) == ["ONE"])
        (tmp_path / "nb.ipynb").write_text(json.dumps(_nb("TWO")),
                                           encoding="utf-8")
        _update(pg)
        _shows(pg, "TWO")
        # gone before the project's file had it
        url = pg.url.split("#")[0]
        pg.wait_for_timeout(1500)
        assert _pictures(_project(tmp_path)["talk"]) == ["ONE"]
        pg.goto("about:blank")
        pg.wait_for_timeout(500)
        pg.goto(url, wait_until="load")
        pg.wait_for_function("window.SemApp && SemApp.deckLoad")
        pg.evaluate("SemApp.deckLoad()")
        pg.wait_for_function("typeof SemApp.deckChoose==='function'")
        pg.wait_for_timeout(2000)
        _go(pg, "talk", "TWO")
        # it is saved now without being asked
        for _ in range(170):
            if _pictures(_project(tmp_path)["talk"]) == ["TWO"]:
                break
            pg.wait_for_timeout(200)
        assert _pictures(_project(tmp_path)["talk"]) == ["TWO"]


# ------------------------------------------------------------ a live link

def _refs(pg) -> list:
    """[[is a live link], ...] of the first slide's figures."""
    return [live for _, live in pg.evaluate(REFS)[0]]


def test_a_live_link_leaves_the_other_files_copies(browser, tmp_path,
                                                   anchor):
    ref = "nb::" + anchor
    decks = [_deck("keeps", _cell("keeps", ref)),
             _deck("linked", _cell("linked", ref), live={ref: 1})]
    with app(browser, tmp_path, decks, name="keeps",
             notebook=_nb("ONE")) as pg:
        _go(pg, "linked", "ONE")
        _saved(pg, tmp_path, lambda g: g["keeps"] and g["linked"])
        _run_again(pg, tmp_path, "TWO")
        _go(pg, "keeps", "ONE")
        _go(pg, "linked", "TWO")
        got = _saved(pg, tmp_path,
                     lambda g: _pictures(g["linked"]) == ["TWO"])
        assert _pictures(got["keeps"]) == ["ONE"]
        # Update makes what it shows a step of this file's: put back, it is
        # a kept copy of the older figure; done again, a link
        _run_again(pg, tmp_path, "THREE")
        _shows(pg, "THREE")
        _update(pg)
        _shows(pg, "THREE")
        for _ in range(2):
            pg.click("#dc-undo")
            _shows(pg, "TWO")
            assert _refs(pg) == [False]
            pg.click("#dc-redo")
            _shows(pg, "THREE")
            assert _refs(pg) == [True]
        # the link cut in the Images pane keeps what is on screen
        pg.click("#hm-images")
        pg.wait_for_selector("#imgpane .img-act")
        act = """w=>[...document.querySelectorAll('#imgpane .img-act')]
          .find(b=>b.textContent.includes(w)).click()"""
        pg.evaluate(act, "Live link")
        _shows(pg, "THREE")
        assert _refs(pg) == [False]
        _run_again(pg, tmp_path, "FOUR")
        _shows(pg, "THREE")
        pg.evaluate(act, "Kept")
        _shows(pg, "FOUR")
        assert _refs(pg) == [True]
        _go(pg, "keeps", "ONE")
        _saved(pg, tmp_path, lambda g: _pictures(g["linked"]) == ["FOUR"]
               and _pictures(g["keeps"]) == ["ONE"])
        # with the notebook closed it is what it last showed
        pg.evaluate("()=>SemApp.closeNotebook('nb')")
        pg.wait_for_function("!SemApp.order.includes('nb')")
        _go(pg, "linked", "FOUR")
        _go(pg, "keeps", "ONE")


def test_putting_the_old_figure_back_on_a_live_link(browser, tmp_path,
                                                    anchor):
    ref = "nb::" + anchor
    decks = [_deck("keeps", _cell("keeps", ref)),
             _deck("linked", _cell("linked", ref), live={ref: 1})]
    with app(browser, tmp_path, decks, name="keeps",
             notebook=_nb("ONE")) as pg:
        _go(pg, "linked", "ONE")
        _saved(pg, tmp_path, lambda g: g["keeps"] and g["linked"])
        _run_again(pg, tmp_path, "TWO")
        _update(pg)
        _shows(pg, "TWO")
        pg.evaluate("""()=>[...document.querySelectorAll('button')]
          .find(b=>/Put the old figure/.test(b.textContent)).click()""")
        _shows(pg, "ONE")
        assert _refs(pg) == [False]
        _go(pg, "keeps", "ONE")


def _paste_slide(pg, frm: str, to: str, shown: str) -> None:
    """The first slide of ``frm`` copied in the strip and pasted in ``to``."""
    _go(pg, frm, shown)
    pg.click("#film-list .film-row[data-idx='0']")
    _press(pg, "Control+c")
    pg.evaluate("n=>SemApp.deckChoose(n)", to)
    pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=to)
    pg.wait_for_timeout(500)
    pg.click("#film-list .film-row[data-idx='0']")
    _press(pg, "Control+v")


def test_a_live_link_goes_to_another_file_as_a_kept_copy(browser, tmp_path,
                                                         anchor):
    ref = "nb::" + anchor
    decks = [_deck("keeps", _cell("keeps", ref)),
             _deck("linked", _cell("linked", ref), live={ref: 1}),
             _deck("other"), _deck("third"),
             {"name": "talk", "slides": [
                 {"sid": "stalk", "layout": "blank", "panes": [],
                  "sec": "a", "annots": [_text("talk")]},
                 {"sid": "sp", "layout": "blank", "panes": [], "sec": "p",
                  "annots": [_text("part")]}],
              "sections": {"a": {"name": "Start"}, "p": {
                  "name": "Linked",
                  "link": {"deck": "linked", "sig": "", "at": 0}}}}]
    with app(browser, tmp_path, decks, name="keeps",
             notebook=_nb("ONE")) as pg:
        _saved(pg, tmp_path, lambda g: g["keeps"] and g["linked"])
        _run_again(pg, tmp_path, "TWO")
        # its slide, in another file and in its own
        _paste_slide(pg, "linked", "other", "TWO")
        _shows(pg, "TWO")
        [_, [(at, live)]] = pg.evaluate(REFS)
        assert at.startswith(ref + "~v") and not live
        _go(pg, "linked", "TWO")
        pg.click("#film-list .film-row[data-idx='0']")
        _press(pg, "Control+v")
        assert pg.evaluate(REFS) == [[[ref, True]], [[ref, True]]]
        _press(pg, "Control+z")
        # the figure alone
        pg.click("#deck-stage .an-item[data-idx='1']")
        _press(pg, "Control+c")
        _go(pg, "third", "")
        _press(pg, "Control+v")
        _shows(pg, "TWO")
        assert _refs(pg) == [False]
        # a talk that has the file as a part shows it as it is now
        _go(pg, "talk", "")
        _press(pg, "PageDown")
        _shows(pg, "TWO")
        assert [r[0][1] for r in pg.evaluate(REFS) if r] == [False]
        # none of that is the file that keeps the older figure
        _go(pg, "keeps", "ONE")
        # run again: the copies stay, the link and the part follow
        _run_again(pg, tmp_path, "THREE")
        _go(pg, "linked", "THREE")
        assert pg.evaluate(REFS) == [[[ref, True]]]
        for name in ("other", "third"):
            pg.evaluate("n=>SemApp.deckChoose(n)", name)
            pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=name)
            pg.evaluate("()=>{const r=document.querySelectorAll("
                        "'#film-list .film-row');r[r.length-1].click();}")
            _shows(pg, "TWO")
        # (it opens on the slide it was left on, the part's)
        _go(pg, "talk", "THREE")
        _go(pg, "keeps", "ONE")


def test_a_cell_is_collected_as_it_is_now(browser, tmp_path, anchor):
    """A cell collected after its notebook was run again is the new figure in
    the collection, and what a presentation keeps is not touched."""
    ref = "nb::" + anchor
    with app(browser, tmp_path, [_deck("keeps", _cell("keeps", ref))],
             name="keeps", notebook=_nb("ONE")) as pg:
        _saved(pg, tmp_path, lambda g: g["keeps"])
        _run_again(pg, tmp_path, "TWO")
        pg.evaluate("()=>SemApp.activate('nb')")
        pg.wait_for_timeout(500)
        pg.evaluate("""()=>[...document.querySelectorAll(
          '.nbshell:not(.coltab) .card')].find(c=>c.innerHTML.includes('TWO'))
          .querySelector('.cell-collect').click()""")
        pg.click(".col-menu .col-menu-new")
        pg.wait_for_selector("#ask-dlg:not([hidden]) input")
        pg.fill("#ask-dlg input", "Figures")
        pg.keyboard.press("Enter")
        pg.wait_for_function("SemCollect.names().length===1")
        pg.evaluate("()=>SemCollect.open(SemCollect.names()[0])")
        pg.wait_for_function("""()=>[...document.querySelectorAll(
          '.coltab .card')].some(c=>c.innerHTML.includes('TWO'))""")
        _go(pg, "keeps", "ONE")
        col = pg.evaluate("SemCollect.names()[0]")
        got = _saved(pg, tmp_path, lambda g: g.get(col))
        assert _pictures(got[col]) == ["TWO"]
        assert _pictures(got["keeps"]) == ["ONE"]


def _place(pg, word: str) -> None:
    """Insert, Image, From notebook, and the figure that is ``word``."""
    pg.click("#rbn-tab-images")
    pg.click("#et-image")
    pg.click("#pic-src [data-src=notebook]")
    pg.wait_for_function("document.body.classList.contains('picking')")
    pg.evaluate("()=>SemApp.activate('nb')")
    pg.evaluate("""w=>[...document.querySelectorAll(
      '.nbshell:not(.coltab) .card')].find(c=>c.innerHTML.includes(w))
      .querySelector('.cardbody').click()""", word)
    pg.wait_for_function("!document.body.classList.contains('picking')")


def test_a_cell_new_to_a_file_is_the_notebook_as_it_is_now(browser, tmp_path,
                                                           anchor):
    """Not the copy another file keeps from before the notebook was run
    again, whether it is put on a slide or the slides are made from it."""
    decks = [_deck("keeps", _cell("keeps", "nb::" + anchor)), _deck("fresh")]
    with app(browser, tmp_path, decks, name="keeps",
             notebook=_nb("ONE")) as pg:
        _saved(pg, tmp_path, lambda g: g["keeps"])
        _run_again(pg, tmp_path, "TWO")
        _go(pg, "fresh", "")
        _place(pg, "TWO")
        _shows(pg, "TWO")
        # the file that shows the older one has that again, and is told
        _go(pg, "keeps", "ONE")
        _place(pg, "TWO")
        _shows(pg, "ONE,ONE")
        assert "the copy kept before its notebook was run again" in \
            pg.inner_text("#deck-toast")
        pg.evaluate("()=>{SemApp.deckClose();SemApp.activate('nb');}")
        pg.click("#doc-autoslides")
        pg.click("#auto-slides-create")
        pg.wait_for_function("SemApp.deckPres().name==='Results'")
        _shows(pg, "TWO")
        got = _saved(pg, tmp_path, lambda g: g.get("Results"))
        assert {n: _pictures(got[n]) for n in got} == {
            "keeps": ["ONE"], "fresh": ["TWO"], "Results": ["TWO"]}


#: {ref: the picture} of every copy this browser keeps
STORED = f"""()=>new Promise((yes,no)=>{{
  const q=indexedDB.open('junoview');q.onerror=()=>no(q.error);
  q.onsuccess=()=>{{const db=q.result,t=db.transaction('handles'),
    s=t.objectStore('handles'),k=s.getAllKeys(),v=s.getAll();
    t.oncomplete=()=>{{const o={{}};k.result.forEach((n,i)=>{{
      if(String(n).startsWith('emb:')) Object.keys(v.result[i]).forEach(r=>
        o[r]=(v.result[i][r].html.match(/{PICS}/)||['?'])[0]);}});
      db.close();yes(o);}};}};}})"""


def test_a_page_made_again_leaves_a_talks_figure_alone(browser, tmp_path,
                                                       anchor):
    """A page of a notebook opens on slides of its figures when it has none
    of its own. They are the notebook's as the page has it, however often it
    is made, with no copy kept of those before; a talk made in the page keeps
    the figure it has."""
    page = tmp_path / "report.html"
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    def made(word):
        page.write_text(render_page([parse_notebook(_nb(word))]),
                        encoding="utf-8")
        pg.goto("about:blank")
        pg.goto(page.as_uri())
        pg.wait_for_function("window.SemApp && SemApp.deckLoad",
                             timeout=60000)
        pg.evaluate("SemApp.deckLoad()")
        pg.wait_for_function("typeof SemApp.deckState==='function'",
                             timeout=60000)
        pg.wait_for_timeout(1200)

    for word in ("ONE", "TWO", "THREE"):
        made(word)
        pg.evaluate("SemApp.deckOpen(SemApp.deckPres().name)")
        _shows(pg, word)
        pg.wait_for_timeout(1300)
        assert _pictures(pg.evaluate(STORED)) == [word]
    ref = pg.evaluate(REFS)[0][0][0]
    assert ref.endswith("::" + anchor)
    _import(pg, _deck("talk", _cell("talk", ref)))
    _shows(pg, "THREE")
    pg.wait_for_timeout(1500)
    for _ in range(2):
        made("FOUR")
        _go(pg, "talk", "THREE")
    assert _pictures(pg.evaluate(STORED)) == ["THREE"]
    assert errs == []
    ctx.close()


# ----------------------------------------------------------- two windows

@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


def test_two_windows_have_every_kept_copy_between_them(site, tmp_path):
    """Each opens a file with a figure the other has not. The other shows it,
    and the next visit finds both."""
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    br = launch(pw)
    if br is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = br.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errs: list = []

    def window():
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(site)
        pg.wait_for_function("window.SemApp && SemApp.deckLoad",
                             timeout=60000)
        pg.evaluate("SemApp.deckLoad()")
        pg.wait_for_function("typeof SemApp.deckState==='function'"
                             "&&typeof SemApp.winState==='function'",
                             timeout=60000)
        pg.wait_for_timeout(1200)
        return pg

    def opens(pg, d):
        f = tmp_path / (d["name"] + ".junoview")
        f.write_text(json.dumps({"junoview": 1, "presentations": [d]}),
                     encoding="utf-8")
        pg.bring_to_front()
        with pg.expect_file_chooser() as fc:
            pg.evaluate("document.getElementById('deckfile').click()")
        fc.value.set_files(str(f))
        pg.wait_for_function(LISTED, arg=d["name"])
        pg.wait_for_timeout(900)

    def shows(pg, name, want):
        pg.bring_to_front()
        pg.wait_for_function(LISTED, arg=name)
        pg.evaluate("n=>SemApp.deckOpen(n)", name)
        pg.wait_for_function("n=>SemApp.deckPres().name===n", arg=name)
        _shows(pg, want)

    try:
        a = window()
        opens(a, _deck("start"))
        b = window()
        opens(a, _file("alpha", "gone::cell:p3", "ONE"))
        shows(a, "alpha", "ONE")
        shows(b, "alpha", "ONE")
        shows(b, "start", "")
        opens(b, _file("beta", "gone::cell:p4", "TWO"))
        # a second picture of the first one's cell, too
        opens(b, _file("gamma", "gone::cell:p3", "THREE"))
        shows(b, "beta", "TWO")
        for name, word in (("beta", "TWO"), ("gamma", "THREE"),
                           ("alpha", "ONE")):
            shows(a, name, word)
        a.wait_for_timeout(1500)
        a.close()
        b.close()
        c = window()
        for name, word in (("alpha", "ONE"), ("beta", "TWO"),
                           ("gamma", "THREE")):
            shows(c, name, word)
        assert errs == []
    finally:
        br.close()
        pw.stop()
