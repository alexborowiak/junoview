"""A post-doc project as it is stored in the browser.

A loose "post-doc" of 33 slides that is edited every day: a heading
"work-and-future-organisation", eight slides with no heading named
"sea-ice" (the file's own name for them), then "era5-verification" and
"mean and var". A binder "post-doc folder" holds an older copy of it
("post-doc folder - post-doc", its first heading still "New section") and
the post-doc logbook. Opened from its tab, the loose one must show the
current Contents page, and + Add > Logbook on it must add to the binder
rather than making a new binder.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import copy
import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    answer_name,
    center,
    click,
    dblclick,
    deck,
    import_library,
    launch,
    library_file,
    peek_files,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _postdoc(name: str, first: str) -> dict:
    d = deck(name, 9)
    secs = ["w", "w", "w", None, None, "e", "e", "m", "m"]
    for i, s in enumerate(d["slides"]):
        s["sid"] = "pd" + str(i)
        if secs[i]:
            s["sec"] = secs[i]
    d["sections"] = {"w": {"name": first, "fold": 1},
                     "e": {"name": "era5-verification", "fold": 1},
                     "m": {"name": "mean and var"}}
    d["ownName"] = "sea-ice"
    return d


LOOSE = _postdoc("post-doc", "work-and-future-organisation")
COPY = _postdoc("post-doc folder - post-doc", "New section")
LOG = deck("post-doc folder - post-doc - logbook", 1)
LOG["kind"] = "logbook"
LOG["flow"] = {"k": "text", "text": "Notes from the post-doc"}
BINDER = {"name": "post-doc folder", "kind": "binder", "slides": [],
          "members": [{"deck": "post-doc folder - post-doc", "own": 1},
                      {"deck": "post-doc folder - post-doc - logbook"}],
          "at": "post-doc folder - post-doc", "play": "one"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[copy.deepcopy(x) for x in
                              (LOOSE, COPY, LOG, BINDER)])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1300, "height": 760})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    import_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _rec(pg, name):
    t = pg.evaluate("(n)=>SemApp.deckRecord(n)",
                    name)
    return json.loads(t) if t else None


def _binders(pg):
    return pg.evaluate("""()=>SemApp.deckNames().filter(n=>{
      const t=SemApp.deckRecord(n.name);
      return t&&JSON.parse(t).kind==="binder";}).map(n=>n.name)""")


def _tabs(pg):
    """the project's files, listed beside the editor by name; the bar under
    the slide is the file's own parts"""
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#pjt-list .pjt-deck .nm')].map(t=>t.textContent.trim())""")


def _top(pg):
    """the project's open files: its tabs along the top"""
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#top-tabstrip .top-pres-tab')].filter(t=>t.offsetWidth)
      .map(t=>t.textContent.trim())""")


def _rows(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.querySelector('.ct-nm')
      .textContent,r.querySelector('.ct-c-kind').textContent,
      parseInt(r.querySelector('.ct-c-n').textContent,10)])""")


SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")


def _shot(pg, name):
    if SHOTS:
        pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def _row(short):
    """a file's row in File control, by the name it reads as there"""
    return f'#deck-folder .fdp-row[data-deck="post-doc folder - {short}"] '


def _strip(pg):
    """the ribbon's tabs a person can see"""
    return pg.evaluate("""()=>[...document.querySelectorAll('#rbn-tabs .rbn-tab')]
      .filter(b=>b.offsetParent&&!b.classList.contains('rbn-tab-off'))
      .map(b=>b.textContent.trim())""")


def test_post_doc_opens_as_its_binder_a_row_each(page):
    """Opened from its own tab, the loose post-doc is its binder's: the
    newer of the two copies kept, each heading a presentation of its own,
    the logbook beside them, five rows by name. + Add puts a logbook in that
    binder, never in a new one."""
    pg = page
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.5)
    assert _binders(pg) == ["post-doc folder"]
    want = ["era5-verification", "mean and var", "post-doc", "sea-ice",
            "work-and-future-organisation"]
    assert _tabs(pg) == want, _tabs(pg)
    b = _rec(pg, "post-doc folder")
    assert "post-doc" in b["gone"] and "post-doc folder - post-doc" in b["gone"]
    # the binder's page: up already (the binder opened on it), else
    # File control under the slide opens it
    if not pg.evaluate("!!document.getElementById('deck-folder')"):
        click(pg, "#sht-contents")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(0.6)
    rows = _rows(pg)
    assert [r[0] for r in rows] == want, rows
    assert [r[1] for r in rows] == ["Presentation", "Presentation", "Logbook",
                                    "Presentation", "Presentation"]
    assert [r[2] for r in rows] == [2, 2, 1, 2, 3], rows
    # one mark for every presentation
    marks = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row .ct-go .bic')].map(e=>e.outerHTML.length)""")
    assert len(set(marks[:2] + marks[3:])) == 1, marks
    # New files, folders and upload now live together on the ribbon.
    assert not pg.evaluate("!!document.querySelector('#deck-folder .fdp-add')")
    assert pg.evaluate("""() => ['fc-new-pres','fc-new-log','fc-new-star',
      'fc-new-folder','fc-open','fc-upload'].every(id=>
      !!document.getElementById(id))""")
    # the binder's own tabs, and only those
    assert _strip(pg) == ["File control", "Present"], _strip(pg)
    _shot(pg, "1-binder-page")
    # nothing of the editor shows through the page
    assert pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-folder .fdp-row').getBoundingClientRect();
      return document.elementFromPoint(r.left+130,r.bottom+3)
        .closest('#deck-folder')!==null;}""")
    # the columns stand apart: Slides' and Size's numbers, then Stored
    gap = pg.evaluate("""()=>{const h=document.querySelector(
      '#deck-folder .fdp-cols');const sz=h.querySelector('.ct-c-sz')
      .getBoundingClientRect(),st=h.querySelector('.ct-c-where')
      .getBoundingClientRect(),n=h.querySelector('.ct-c-n')
      .getBoundingClientRect();return [st.left+parseFloat(getComputedStyle(
      h.querySelector('.ct-c-where')).paddingLeft)-sz.right,
      sz.left-n.right];}""")
    # the columns are 12px apart, Storage's words 12px further in
    assert gap[0] >= 22 and gap[1] >= 12, gap
    # a row's Options: its name once, as it reads, then what the file's own
    # menu in the Files pane has
    click(pg, _row("sea-ice") + ".fdp-more")
    time.sleep(0.4)
    menu = pg.evaluate("""()=>[...document.querySelectorAll(
      '.sh-menu .hd-lab, .sh-menu .vw-opt')].filter(e=>e.offsetParent)
      .map(e=>e.innerText.trim())""")
    assert menu == ["“sea-ice”", "Open", "Open in a new window", "Present",
                    "Open without the project", "Rename", "Duplicate here",
                    "Save a copy elsewhere", "Take out of the project",
                    "Delete"], menu
    # an icon on every row
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '.sh-menu .vw-opt')].filter(e=>e.offsetParent).every(
      e=>e.querySelector('svg,.bic'))""")
    _shot(pg, "2-other-settings")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    # Escape shut the menu, and only the menu
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    # the settings under the files, folded away until asked for, a sentence
    # under each
    assert not pg.evaluate("document.querySelector('.fdp-set').open")
    # (the message that the project opened stands over this page's foot
    # for its few seconds, and the page's own may be over that)
    pg.evaluate("['deck-toast','doc-toast'].forEach(i=>{"
                "document.getElementById(i).hidden=true;})")
    click(pg, ".fdp-settings-title")
    time.sleep(0.3)
    boxes = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-set-g legend')].map(e=>e.textContent)""")
    assert boxes == ["Open project files", "Presentation sections",
                     "Automatically collapse sections"], boxes
    said = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-opt')].every(o=>o.querySelector('b'))""")
    assert said
    click(pg, "#deck-folder .fdp-opt", text="Section divider lines")
    time.sleep(0.4)
    assert pg.evaluate("document.getElementById('pz-lines').checked")
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-opt')].find(o=>o.textContent.indexOf(
      'Section divider lines')===0).querySelector('input').checked""")
    pg.evaluate("document.getElementById('deck-folder').scrollTop=9999")
    time.sleep(0.3)
    _shot(pg, "3-settings")
    pg.evaluate("document.getElementById('deck-folder').scrollTop=0")
    # no Show tab, no Save to computer
    assert _strip(pg) == ["File control", "Present"], _strip(pg)
    click(pg, "#rbn-tab-present")
    time.sleep(0.3)
    pr = pg.evaluate("""()=>[...document.querySelectorAll(
      '#edit-tools .rbn-grp[data-tab="present"]')].filter(g=>g.offsetParent)
      .map(g=>g.id)""")
    assert pr == ["pr-folder"], pr
    # a file that is open says so on its row, with a close of its own; the
    # list keeps its order
    click(pg, "#rbn-tab-folder")
    assert "sea-ice" not in _top(pg), _top(pg)
    assert not pg.evaluate("!!document.querySelector('#deck-folder .fdp-eye')")
    dblclick(pg, _row("sea-ice") + ".ct-go")
    pg.wait_for_function("!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(0.6)
    assert "sea-ice" in _top(pg), _top(pg)
    click(pg, "#sht-contents")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(0.6)
    assert pg.evaluate("(s)=>document.querySelector(s).textContent",
                       _row("sea-ice") + ".fdp-open-cell") == "Open\u00d7"
    click(pg, _row("sea-ice") + ".fdp-open-close")
    time.sleep(0.8)
    assert "sea-ice" not in _top(pg), _top(pg)
    assert [r[0] for r in _rows(pg)] == want, _rows(pg)
    # Delete asks, and offers taking it out of the project instead
    click(pg, "#deck-folder .fdp-row .fdp-more", 2)    # the logbook
    time.sleep(0.3)
    click(pg, "#pjt-menu .vw-opt", text="Delete")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    q = pg.evaluate("""()=>[document.querySelector('#ask-dlg .eq-t,#ask-t')
      .textContent,[...document.querySelectorAll('#ask-dlg button')]
      .filter(b=>b.offsetParent).map(b=>b.textContent.trim())]""")
    assert q[0] == "Delete \u201cpost-doc\u201d?", q
    assert "Take out of the project" in q[1] and "Delete" in q[1], q
    click(pg, "#ask-dlg button", text="Take out of the project")
    time.sleep(1.0)
    assert "post-doc" not in [r[0] for r in _rows(pg)], _rows(pg)
    # out of the binder, named as it read there ("post-doc" is taken by
    # the loose file the binder set aside)
    own = pg.evaluate("SemApp.deckRecord('post-doc 2')")
    assert own and '"kind":"logbook"' in own
    # ...and Delete, said yes to, deletes
    click(pg, _row("sea-ice") + ".fdp-more")
    time.sleep(0.3)
    click(pg, "#pjt-menu .vw-opt", text="Delete")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    click(pg, "#ask-dlg button", text="Delete")
    time.sleep(1.0)
    # sea-ice was the one deleted
    assert [r[0] for r in _rows(pg)] == [want[0], want[1], want[4]], _rows(pg)
    assert not pg.evaluate("SemApp.deckRecord('post-doc folder - sea-ice')")
    # + Add > Logbook: one more file in this binder
    click(pg, "#rbn-tab-folder")
    click(pg, "#fc-new-log")
    answer_name(pg)
    time.sleep(1.2)
    assert _binders(pg) == ["post-doc folder"]
    assert "Logbook" in _tabs(pg), _tabs(pg)
    assert _strip(pg)[0] != "File control"   # the page went: a logbook's
    # the save menu is the binder's
    click(pg, "#dc-target")
    time.sleep(0.4)
    sv = pg.evaluate("""()=>[document.getElementById('sv-name').value,
      document.getElementById('sv-ext').textContent,
      document.getElementById('sv-where').textContent,
      document.getElementById('tg-dhead').textContent,
      !!document.querySelector('#target-menu .dc-mhead#tg-head')]""")
    assert sv[:4] == ["post-doc folder", ".junoview", "This browser only",
                      "Default folder"], sv
    assert not sv[4]
    # a linked talk's two save rows are not a binder's: Save now saves it
    assert pg.evaluate("""()=>['sv-head','sv-this','sv-group'].every(
      i=>document.getElementById(i).hidden)&&!document.getElementById(
      'sv-now').hidden""")
    assert pg.evaluate(
        "document.getElementById('sv-alone').textContent"
    ) == "Save “Logbook” outside the project…"
    _shot(pg, "4-save-menu")
    pg.keyboard.press("Escape")
    # a reload opens on the binder again, never the file by itself
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(2.5)
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.2)
    assert _tabs(pg) == [want[0], "Logbook", want[1], want[4]], _tabs(pg)


def test_the_editor_boots_with_a_default_folder(page):
    """The editor boots with a default folder set: Save's Location must not
    name the deck's file before any deck is open, and Home's Binders must
    not stay on Loading..."""
    pg = page
    pg.evaluate("localStorage.setItem('semopts:web:/:savedirname',"
                "'09_teaching')")
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckFolders==='function'",
                         timeout=60000)
    time.sleep(1.0)
    pg.evaluate("SemApp.deckChoose('Course overview')")
    time.sleep(1.0)
    # booted: the menu says where the deck on screen is kept
    where = pg.evaluate("document.getElementById('sv-where').textContent")
    assert where, where


def test_a_presentation_on_its_own_has_no_contents_page(page):
    """A presentation in no binder has sections: no Contents door lists
    them as presentations; + Add makes the binder."""
    pg = page
    pg.evaluate("SemApp.deckChoose('Course overview')")
    time.sleep(1.2)
    assert pg.evaluate("document.getElementById('sht-contents').hidden")
    assert pg.evaluate("document.getElementById('film-contents').hidden")


def test_the_binders_tabs_never_wrap_at_the_owners_widths(page):
    """File control at about 1300 px and narrower: one row, nothing past the
    edge (a group folds rather than wraps)."""
    pg = page
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.5)
    if not pg.evaluate("!!document.getElementById('deck-folder')"):
        click(pg, "#sht-contents")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 760})
        time.sleep(0.8)
        for tab in ("folder",):
            pg.evaluate(f"document.getElementById('rbn-tab-{tab}').click()")
            time.sleep(0.6)
            got = pg.evaluate("""() => {const bar=document.getElementById(
              'edit-tools');const tops=new Set();
              [...bar.querySelectorAll('.rbn-grp')].filter(g=>g.offsetParent)
                .forEach(g=>tops.add(Math.round(g.getBoundingClientRect().top)));
              return {tops:[...tops],sw:bar.scrollWidth,cw:bar.clientWidth};}""")
            assert len(got["tops"]) == 1, (w, tab, got)
            assert got["sw"] <= got["cw"] + 1, (w, tab, got)
        _shot(pg, f"5-width-{w}")


def test_the_tabs_under_the_slide_are_whole(page):
    """The bar scrolled along with a tab cut in half under File control
    looked mangled. Only whole tabs show, the one on screen always among
    them; the rest are counted in N more. The bar is the project's open
    files and scrolls: with every file open the one on screen must have a
    tab in it; a wheel goes along them, whole."""
    pg = page
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.5)
    if pg.evaluate("!!document.getElementById('deck-folder')"):
        pg.keyboard.press("Escape")
        time.sleep(0.4)
    bar = """()=>{const h=document.getElementById('sht-tabs'),
      hr=h.getBoundingClientRect(),m=document.getElementById('sht-more'),
      b=document.getElementById('deck-sheets').getBoundingClientRect(),
      shown=[...h.querySelectorAll('.sht-tab')].filter(t=>!t.hidden),
      inside=e=>{const r=e.getBoundingClientRect();
        return r.width>0&&r.left>=hr.left-1&&r.right<=hr.right+1;};
      return {cut:shown.filter(t=>!inside(t)).length,
        shown:shown.map(t=>t.textContent.trim()),
        on:(h.querySelector('.sht-tab.on:not([hidden])')||{}).textContent,
        shuts:shown.every(t=>inside(t.parentNode.querySelector('.sht-close'))),
        hid:h.querySelectorAll('.sht-tab[hidden]').length,
        more:m.hidden?0:+m.querySelector('.sht-more-t').textContent
          .split(' ')[0],
        past:[...document.getElementById('deck-sheets').children].some(
          e=>e.offsetWidth&&e.getBoundingClientRect().right>b.right+1)};}"""

    def whole(*said):
        got = pg.evaluate(bar)
        assert got["cut"] == 0 and got["on"] and got["shuts"], (*said, got)
        assert got["more"] == got["hid"] and not got["past"], (*said, got)
        return got

    for w in (1300, 1000, 820):       # the one file it opened on
        pg.set_viewport_size({"width": w, "height": 760})
        time.sleep(0.8)
        assert whole(w)["hid"] == 0
    pg.set_viewport_size({"width": 1300, "height": 760})
    time.sleep(0.8)
    names = ["era5-verification", "mean and var", "post-doc", "sea-ice",
             "work-and-future-organisation"]
    def from_the_pane(n):
        """opened from its row in the Files pane, brought out for it"""
        peek_files(pg)
        at = center(pg, "#pjt-list .pjt-row", 0, n)
        pg.mouse.move(at[0], at[1], steps=3)
        pg.mouse.dblclick(at[0], at[1])
        time.sleep(0.8)
        pg.mouse.move(700, 400, steps=3)

    for n in names:
        from_the_pane(n)
        assert whole(n)["on"] == n
    for w in (1300, 1000):
        pg.set_viewport_size({"width": w, "height": 760})
        time.sleep(0.8)
        for n in names:
            from_the_pane(n)
            got = whole(w, n)
            assert got["on"] == n and got["hid"] > 0, (w, n, got)
        _shot(pg, f"6-tabs-{w}")
    # N more lists the ones out of sight, and goes to the one chosen
    pg.set_viewport_size({"width": 1300, "height": 760})
    time.sleep(0.8)
    out = pg.evaluate("""()=>[...document.querySelectorAll(
      '#sht-tabs .sht-tab[hidden]')].map(e=>e.textContent.trim()).sort()""")
    assert "sea-ice" in out, out
    click(pg, "#sht-more")
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '.sht-more-menu .sht-more-nm')].map(e=>e.textContent).sort()""") == out
    click(pg, ".sht-more-menu .vw-opt", text="sea-ice")
    time.sleep(0.8)
    assert whole("more")["on"] == "sea-ice"
    # the wheel, a notch a tab, as far as the last and back (where the
    # widest fits beside the one on screen)
    pg.set_viewport_size({"width": 1500, "height": 760})
    time.sleep(0.8)
    at = center(pg, "#sht-tabs .sht-tab.on")
    pg.mouse.move(at[0], at[1])
    seen = set(pg.evaluate(bar)["shown"])
    for step in (100, 100, 100, 100, 100, -100, -100, -100, -100, -100):
        pg.mouse.wheel(0, step)
        time.sleep(0.25)
        got = whole("wheel", step)
        assert got["on"] == "sea-ice"
        seen |= set(got["shown"])
    assert sorted(seen) == names, seen
    # more room: the ones put away come back
    pg.set_viewport_size({"width": 1900, "height": 760})
    time.sleep(0.8)
    assert len(whole(1900)["shown"]) > 2


def test_homes_binders_are_pinned_and_recent(page):
    """The binders on Home have Pinned and Recent, and a binder's preview
    does not cover the names."""
    pg = page
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.5)
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.6)
    click(pg, "#welcome-side-folder")
    time.sleep(0.5)
    # one list, its pinned rows first, no column names
    cols = pg.evaluate("""()=>[...document.querySelectorAll(
      '#wj-folder .wj-h')].map(e=>e.textContent.trim())""")
    assert cols == [], cols
    assert pg.evaluate("""()=>[...document.querySelector('#wj-folder .wj-list')
      .children].map(e=>e.id).join()""") == (
        "welcome-folders-pins,welcome-folders,wj-none-folder")
    recent = pg.evaluate("""()=>[...document.querySelectorAll(
      '#welcome-folders .recent-nm')].map(e=>e.textContent)""")
    assert recent[:1] == ["post-doc folder"], recent
    # pinned: it moves to Pinned
    click(pg, "#welcome-folders .recent-i .recent-pin", 0)
    time.sleep(0.5)
    pins = pg.evaluate("""()=>[...document.querySelectorAll(
      '#welcome-folders-pins .recent-nm')].map(e=>e.textContent)""")
    assert pins == ["post-doc folder"], pins
    # the preview keeps off the row's name
    pg.evaluate("""()=>document.querySelector('#welcome-folders-pins '
      +'.recent-i').dispatchEvent(new MouseEvent('mouseenter'))""")
    time.sleep(1.2)
    over = pg.evaluate("""()=>{const c=[...document.querySelectorAll(
      '.pv-card')].find(e=>!e.hidden&&e.getClientRects().length);
      if(!c) return 'none';const a=c.getBoundingClientRect(),
      n=document.querySelector('#welcome-folders-pins .recent-nm')
      .getBoundingClientRect();
      return a.right<=n.left||a.left>=n.right||a.bottom<=n.top
        ||a.top>=n.bottom;}""")
    assert over is True, over
    _shot(pg, "7-home-binders")
