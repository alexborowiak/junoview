"""The Combine tab and its Settings dialog, in a real Chromium.

The case is a talk "sea-ice" of seven slides with
"work-and-future-organisation", fourteen, linked in at its front, among
thirty-odd other presentations.

Linking one in asks first and says what it does. Both presentations head
the strip, each folding as you move into the other. The row is what you
reach for, in words. Combine's Settings opens one dialog, where Do not
collapse automatically runs the strip and the keys straight from one into
the next. The corner's Read only chip is whole. Make a copy here asks, from
Settings and the sheet tab's menu, and Ctrl+Z undoes it. The three places
they show each do what they say and undo what they did. A group's Add,
Settings and File are its own. The tab never wraps, nor does the dialog
leave the window, at a laptop's width and in Light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    center,
    click,
    contents_up,
    deck,
    import_library,
    launch,
    library_file,
    open_link_picker,
    open_page,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TALK, PART = "sea-ice", "work-and-future-organisation"
BINDER = {"name": "Term 1", "kind": "binder", "slides": [],
          "members": [{"deck": "Week 1 lecture"}, {"deck": "Week 2 lecture"}],
          "at": "Week 1 lecture", "play": "one"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck(TALK, 7), deck(PART, 14), BINDER])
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
    import_library(pg, lib)
    return pw, browser, pg, errors


def _ask(page):
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=10000)
    return page.evaluate("""() => ({t:document.getElementById('ask-t')
      .textContent,w:document.getElementById('ask-what').textContent,
      ok:document.getElementById('ask-ok').textContent,
      no:document.getElementById('ask-cancel').textContent})""")


def _owner_talk(page):
    """sea-ice, with work-and-future-organisation linked in
    through the sheet bar's Add and moved to its front."""
    page.evaluate("(n) => SemApp.deckChoose(n)", TALK)
    page.wait_for_function("document.querySelector('#sht-tabs .sht-tab.on')",
                           timeout=20000)
    time.sleep(0.6)
    # the sheet bar's Add makes files in a folder; linking a presentation
    # in as a part is the Combine tab's Link one in
    open_link_picker(page)
    page.wait_for_function("!!document.getElementById('deck-parts')",
                           timeout=5000)
    click(page, "#deck-parts .prt-row", 0, PART)
    q = _ask(page)
    click(page, "#ask-ok")
    contents_up(page)
    page.keyboard.press("Escape")
    page.wait_for_function("!document.getElementById('deck-parts')",
                           timeout=10000)
    time.sleep(0.5)
    return q


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    _owner_talk(pg)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _heads(page):
    """The strip's headings: name, the talk's own or not, folded, top in
    the strip's box, the live-copy door's words."""
    return page.evaluate("""() => {const l=document.getElementById(
      'film-list'),lr=l.getBoundingClientRect();
      return [...l.querySelectorAll('.film-sec')].map(h=>({
        t:h.querySelector('.film-sec-t').textContent,
        own:!!h.dataset.own,fold:h.classList.contains('folded'),
        y:Math.round(h.getBoundingClientRect().top-lr.top),
        chip:((h.querySelector('.film-sec-part')||{}).textContent||'')
          .trim()}));}""")


def _rows(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-row')].map(r=>+r.dataset.idx)""")


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _top_tabs(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '.top-pres-tab,.tg-head')].filter(e=>e.offsetParent).map(e=>
      (e.classList.contains('tg-head')?'group:':'')+e.textContent.trim()
        .replace(/\\u25be$/,''))""")


def test_both_presentations_head_the_strip_and_fold_as_you_move(site):
    pw, browser, pg, errors = _open(site)
    q = _owner_talk(pg)
    # linking asks first and says what it does: it is "linked", and read
    # only here until you say
    assert q["t"] == f"Link “{PART}” in?"
    assert "Its 14 slides go at the end" in q["w"]
    assert f"read only here and kept in step with “{PART}”" in q["w"]
    assert q["ok"] == "Link it in"
    h = _heads(pg)
    # both: the part, then the talk's own slides, each a heading
    assert [(x["t"], x["own"]) for x in h] == [(PART, False), (TALK, True)]
    assert h[0]["chip"] == "linked" and h[1]["chip"] == ""
    # standing in the part: it is open, the talk's own closed
    assert [x["fold"] for x in h] == [False, True]
    assert _rows(pg) == list(range(14))
    # a click on the talk's heading goes to its slides: the part closes,
    # the heading clicked stays in sight
    click(pg, "#film-list .film-talk")
    time.sleep(0.5)
    assert _slide(pg) == 14
    h = _heads(pg)
    assert [x["fold"] for x in h] == [True, False]
    lh = pg.evaluate("document.getElementById('film-list').clientHeight")
    assert 0 <= h[1]["y"] < lh
    # and its sheet tab is lit, the one named after the talk
    assert pg.evaluate("""() => document.querySelector('#sht-tabs .sht-tab.on')
      .textContent.trim()""") == TALK
    assert not errors, errors
    browser.close()
    pw.stop()


def _dlg_open(page):
    return page.evaluate("!document.getElementById('pz-dlg').hidden")


def _checked(page, iid):
    return page.evaluate("(id) => document.getElementById(id).checked", iid)


def _settings(page):
    """Home > Sections > Settings, open (by the button itself: on a
    narrow window Sections is a door)."""
    click(page, "#rbn-tab-home")
    page.evaluate("document.getElementById('pz-settings').click()")
    time.sleep(0.3)
    page.wait_for_function("!document.getElementById('pz-dlg').hidden",
                           timeout=5000)


def test_the_row_is_the_everyday_and_says_what_each_does(page):
    click(page, "#rbn-tab-home")
    # no Parts tab: Home's Sections have it. Nothing links another
    # presentation in, makes a binder or puts presentations in the
    # thumbnails; where the tabs show is File control's
    assert not page.evaluate("!!document.getElementById('rbn-tab-parts')")
    row = page.evaluate("""() => [...document.querySelectorAll(
      '.rbn-pzsec .rbn-row button')].map(b=>b.textContent.trim())""")
    assert row == ["New section", "New presentation", "Split by size",
                   "Settings"], row
    # outside a folder there is no File control tab in the strip
    assert page.evaluate("""() => document.getElementById('rbn-tab-folder')
      .classList.contains('rbn-tab-off')""")


def test_settings_is_a_dialog_and_keep_them_open_runs_straight_on(page):
    _settings(page)
    assert page.evaluate("""() => document.getElementById('rbn-tab-home')
      .getAttribute('aria-selected')""") == "true"
    assert _checked(page, "pz-fold-always")
    # a choice is made by its words
    click(page, "#pz-dlg label.pz-opt", 0, "Do not collapse")
    assert _checked(page, "pz-fold-never")
    assert not _checked(page, "pz-fold-always")
    click(page, "#pz-done")
    assert not _dlg_open(page)
    # one after another: every slide in the strip, both headings open
    assert _rows(page) == list(range(21))
    assert [x["fold"] for x in _heads(page)] == [False, False]
    # the last slide of the part, then the next: straight into the talk's
    # own, nothing closing
    click(page, "#film-list .film-row", 13)
    stage_click(page)
    page.keyboard.press("PageDown")
    time.sleep(0.5)
    assert _slide(page) == 14
    assert [x["fold"] for x in _heads(page)] == [False, False]
    # the limits come alive with Collapse large presentations, and are kept
    _settings(page)
    assert page.evaluate("document.getElementById('pz-slides').disabled")
    click(page, "#pz-fold-big")
    assert not page.evaluate("document.getElementById('pz-slides').disabled")
    page.fill("#pz-slides", "10")
    page.keyboard.press("Tab")
    time.sleep(0.4)
    assert '"slides":10' in page.evaluate(
        "localStorage.getItem('junoview:parts-fold')")
    # Escape closes it, as every dialog's
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert not _dlg_open(page)
    # the part has 14 slides, over 10: from the talk's own it is closed
    assert [x["fold"] for x in _heads(page)] == [True, False]


def test_embed_asks_from_every_door_and_ctrl_z_undoes_it(page):
    # on the talk's own slides there is nothing linked to copy
    click(page, "#film-list .film-talk")
    _settings(page)
    assert page.evaluate("document.getElementById('pz-embed').disabled")
    click(page, "#pz-done")
    click(page, "#film-list .film-sec.linked:not(.film-talk)")
    _settings(page)
    assert not page.evaluate("document.getElementById('pz-embed').disabled")
    click(page, "#pz-embed")
    q = _ask(page)
    # Embed is Make a copy here
    assert q["t"] == "Make a copy here?"
    assert "The 14 slides become this presentation’s own" in q["w"]
    assert f"“{PART}” stays as it is" in q["w"]
    assert (q["ok"], q["no"]) == ("Make a copy", "Keep it linked")
    # the question is over the dialog, not under it: at first its Cancel
    # was the box beneath, and the click ticked Hide the bottom tabs
    assert page.evaluate("""() => {const b=document.getElementById(
      'ask-cancel').getBoundingClientRect();return document.elementFromPoint(
      b.left+b.width/2,b.top+b.height/2).id;}""") == "ask-cancel"
    click(page, "#ask-cancel")
    # asked over the dialog, which stays, nothing in it changed
    assert _dlg_open(page)
    assert not _checked(page, "pz-autohide")
    click(page, "#pz-done")
    assert _heads(page)[0]["chip"] == "linked"
    # the sheet tab's menu: Make a copy here, asked
    c = center(page, "#sht-tabs .sht-tab", 0)
    page.mouse.click(c[0], c[1], button="right")
    time.sleep(0.4)
    click(page, ".sht-menu .vw-opt", 0, "Make a copy here")
    assert _ask(page)["t"] == "Make a copy here?"
    click(page, "#ask-cancel")
    # a divider has no remove, since it would merge two presentations: a
    # heading's one button is its Rename
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec.linked:not(.film-talk) .film-mini')].map(b=>
      b.title)""") == ["Rename this presentation"]
    assert _heads(page)[0]["chip"] == "linked"
    # yes, from Settings: the slides are the talk's own, nothing linked left
    _settings(page)
    click(page, "#pz-embed")
    _ask(page)
    click(page, "#ask-ok")
    time.sleep(0.5)
    # the dialog says there are none now
    assert page.evaluate("""() => [document.getElementById('pz-live-acts')
      .hidden,document.getElementById('pz-none').hidden]""") == [True, False]
    click(page, "#pz-done")
    h = _heads(page)
    # nothing linked is left: the section heads itself, and the talk's own
    # slides take no heading of their own, as beside any plain section
    assert [x["chip"] for x in h] == [""] and not h[0]["own"]
    stage_click(page)
    page.keyboard.press("Control+z")
    time.sleep(0.8)
    assert [(x["t"], x["chip"]) for x in _heads(page)] == [
        (PART, "linked"), (TALK, "")]


def _tick(page, iid):
    page.evaluate("(id) => document.getElementById(id).click()", iid)
    time.sleep(0.5)


def test_where_they_show_each_does_what_it_says(page):
    # outside a folder, where the parts show is Settings' (File control's
    # Top tabs / Bottom tabs are a folder's)
    assert page.evaluate("!document.getElementById('deck-sheets').hidden")
    _settings(page)
    _tick(page, "pz-show-bottom")
    assert page.evaluate("document.getElementById('deck-sheets').hidden")
    assert page.evaluate("document.getElementById('pz-autohide').disabled")
    _tick(page, "pz-show-bottom")
    assert page.evaluate("!document.getElementById('deck-sheets').hidden")
    # Headings in the thumbnails: off, no headings at all and every slide
    # listed; on, both headings again
    _tick(page, "pz-show-thumbs")
    assert _heads(page) == []
    assert _rows(page) == list(range(21))
    _tick(page, "pz-show-thumbs")
    assert [x["t"] for x in _heads(page)] == [PART, TALK]
    # Tabs at the top: the part a tab of its own beside the talk, in a
    # group named after it; off, that tab and that group go
    before = _top_tabs(page)
    assert PART not in before
    _tick(page, "pz-show-tabs")
    time.sleep(0.4)
    tabs = _top_tabs(page)
    i = tabs.index("group:" + TALK)
    assert tabs[i + 1:i + 3] == [PART, TALK]    # as they run: PART first
    _tick(page, "pz-show-tabs")
    time.sleep(0.4)
    tabs = _top_tabs(page)
    assert PART not in tabs and "group:" + TALK not in tabs
    assert TALK in tabs
    click(page, "#pz-done")


def test_a_binder_has_its_own_add_settings_and_file(site):
    pw, browser, pg, errors = _open(site)
    pg.evaluate("(n) => SemApp.deckChoose(n)", "Term 1")
    time.sleep(1.5)
    # a folder opens on File control, where Parts (one presentation's)
    # rests: back to the slide first
    if pg.evaluate("!!document.getElementById('deck-folder')"):
        pg.keyboard.press("Escape")
        time.sleep(0.5)
    _settings(pg)
    sets = pg.evaluate("""() => [...document.querySelectorAll(
      '#pz-dlg fieldset')].filter(f=>!f.hidden).map(f=>f.querySelector(
      'legend').textContent)""")
    # its own, and nothing for live copies the member has not got. The
    # keys are a choice of three, in a set of their own.
    assert sets == ["Show the parts as", "Between presentations",
                    "On every slide",
                    "Thumbnail headings, while you move between presentations",
                    "Moving to the next presentation while presenting",
                    "Keyboard shortcut for the next presentation",
                    "This group of presentations"]
    assert not _checked(pg, "pz-bplay")
    # ticked is read back off the binder's own record (pzSync: binderRec)
    click(pg, "#pz-bplay")
    assert _checked(pg, "pz-bplay")
    click(pg, "#pz-bplay")
    assert not _checked(pg, "pz-bplay")
    click(pg, "#pz-done")
    # its one file is File's
    click(pg, "#dc-file")
    assert pg.evaluate("""() => {const m=document.getElementById('mi-bdl');
      return !m.hidden&&!!m.offsetParent&&m.textContent.trim();}""") == \
        "Download the project as one file"
    pg.keyboard.press("Escape")
    # the thumbnails are the file on screen alone, with no other file's
    # slides under headings of their own
    assert pg.evaluate("document.querySelectorAll('#film-list .bnd-block')"
                       ".length") == 0
    assert not errors, errors
    browser.close()
    pw.stop()


# the corner over the slide list: the Read only chip's box, its words', and
# the row. The count is not in it (View's Slide sorter is that button)
CORNER = """() => {const q=s=>document.querySelector(s);
  const r=e=>{if(!e||e.hidden||!e.offsetParent)return null;
    const b=e.getBoundingClientRect();
    return [b.left,b.top,b.right,b.bottom].map(v=>Math.round(v*2)/2)};
  /* how wide the words are laid out, against the box that shows them:
     scrollWidth rounds, and the owner's "Edit origi…" was 0.8px over */
  const over=e=>{if(!e)return 0;const g=document.createRange();
    g.selectNodeContents(e);return g.getBoundingClientRect().width
      -e.getBoundingClientRect().width};
  const w=q('#where-part-t');
  return {count:r(q('#where-btn')),part:r(q('#where-part')),words:r(w),
    row:r(q('#deck-where')),text:w.textContent,cut:over(w)>0.05,
    tip:q('#where-part').title}}"""


@pytest.mark.parametrize("light,w", [(False, 1366), (False, 1024),
                                     (True, 1280)])
def test_the_read_only_chip_fits_the_corner(site, light, w):
    """The Read only chip fits the corner: two words inside the column
    ("Edit original", or "Read only" since linked slides are read only),
    alone there. "Slide 1 of 21" and a long file name must not sit side by
    side over the thumbnails with the second cut off."""
    pw, browser, pg, errors = _open(site, light=light, w=w)
    _owner_talk(pg)
    pg.evaluate("SemApp.deckGo(0)")
    time.sleep(0.6)
    got = pg.evaluate(CORNER)
    assert got["text"] == "Read only", got
    assert f"“{PART}”" in got["tip"], got
    assert got["count"] is None and got["part"], got
    # all of it in the column, the chip's words whole, to the pixel
    assert got["part"][2] <= got["row"][2] + 0.5, got
    assert not got["cut"], got
    assert got["words"][2] <= got["part"][2], got
    # on the talk's own slides the chip goes
    pg.evaluate("SemApp.deckGo(15)")
    time.sleep(0.5)
    assert pg.evaluate(CORNER)["part"] is None
    assert not errors, errors
    browser.close()
    pw.stop()


@pytest.mark.parametrize("light,w", [(False, 1366), (False, 1024),
                                     (True, 1280)])
def test_the_tab_never_wraps_and_settings_fits(site, light, w):
    pw, browser, pg, errors = _open(site, light=light, w=w)
    _owner_talk(pg)
    click(pg, "#rbn-tab-home")
    time.sleep(0.6)
    got = pg.evaluate("""() => {const bar=document.getElementById(
      'edit-tools');const tops=new Set();
      [...bar.querySelectorAll('.rbn-grp')].filter(g=>g.offsetParent)
        .forEach(g=>tops.add(Math.round(g.getBoundingClientRect().top)));
      return {tops:[...tops],sw:bar.scrollWidth,cw:bar.clientWidth,
        folded:[...bar.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.offsetParent).map(g=>g.className.split(' ')[1])};}""")
    assert len(got["tops"]) == 1, got
    assert got["sw"] <= got["cw"] + 1, got
    # Home, at the owner's width and wider: at most Sections folds
    # (rbn-foldfirst), never This slide or Save version. Narrower, Home
    # folds as usual; nothing wraps.
    if w >= 1280:
        assert got["folded"] in ([], ["rbn-pzsec"]), got
    # the dialog sits in the window
    _settings(pg)
    box = pg.evaluate("""() => {const r=document.querySelector(
      '#pz-dlg .aa-box').getBoundingClientRect();
      return [r.left,r.top,r.right,r.bottom,innerWidth,innerHeight];}""")
    assert box[0] >= 0 and box[1] >= 0, box
    assert box[2] <= box[4] and box[3] <= box[5], box
    assert not errors, errors
    browser.close()
    pw.stop()


def test_contents_drags_a_row_by_its_handle_and_a_slide_into_place(page):
    """Contents' two drags (a row by its handle, a slide into a row) use the
    browser's own HTML5 drag, which the stand-in did not drive
    (contents_up uses the row's menu). DevTools drives it
    (Input.setInterceptDrags and dispatchDragEvent, as for words dropped),
    with real mouse moves."""
    from test_words_dropped_in_a_browser import _drag
    page.evaluate("document.getElementById('film-contents').click()")
    page.wait_for_function("document.querySelectorAll('#deck-parts .ct-row')"
                           ".length>=2", timeout=8000)
    time.sleep(0.4)
    keys = "[...document.querySelectorAll('#deck-parts .ct-row')]" \
        ".map(r=>r.dataset.key)"
    before = page.evaluate(keys)
    grip = page.evaluate("""(()=>{const g=document.querySelector(
      '#deck-parts .ct-row .ct-grip').getBoundingClientRect();
      return [g.x+g.width/2,g.y+g.height/2];})()""")
    last = page.evaluate("""(()=>{const rs=document.querySelectorAll(
      '#deck-parts .ct-row');const r=rs[rs.length-1].querySelector('.ct-hd')
      .getBoundingClientRect();return [r.x+r.width/2,r.y+r.height*0.8];})()""")
    _drag(page, grip, last)
    page.wait_for_function(f"(()=>{{const k={keys};return k[k.length-1]"
                           f"==={before[0]!r};}})()", timeout=5000)
    assert page.evaluate(keys) == before[1:] + before[:1]
    # a slide dragged onto the third slide of its row goes in before it
    row = page.evaluate("""(()=>{const rs=[...document.querySelectorAll(
      '#deck-parts .ct-row')];const i=rs.findIndex(r=>{const b=r.querySelector(
      '.ct-ex');return b&&!b.disabled&&!r.querySelector('.ct-where-w.ro')
      &&+r.querySelector('.ct-c-n').textContent>=3;});return i;})()""")
    assert row >= 0
    page.evaluate(f"document.querySelectorAll('#deck-parts .ct-row')[{row}]"
                  ".querySelector('.ct-ex').click()")
    page.wait_for_function(f"document.querySelectorAll('#deck-parts .ct-row')"
                           f"[{row}].querySelectorAll('.ct-tile').length>=3",
                           timeout=5000)
    page.evaluate(f"document.querySelectorAll('#deck-parts .ct-row')[{row}]"
                  ".querySelector('.ct-tiles').scrollIntoView({block:'center'})")
    time.sleep(0.3)
    tiles = page.evaluate(f"""(()=>[...document.querySelectorAll(
      '#deck-parts .ct-row')[{row}].querySelectorAll('.ct-tile')].map(t=>{{
      const r=t.getBoundingClientRect();return [+t.dataset.i,r.x+r.width/2,
      r.y+r.height/2];}}))()""")
    sids = "SemApp.deckPres().slides.map(s=>s.sid||s.title||'')"
    was = page.evaluate(sids)
    a, b = tiles[0], tiles[2]
    _drag(page, a[1:], b[1:])
    now = page.evaluate(sids)
    want = was[:]
    moved = want.pop(a[0])
    want.insert(b[0] - 1, moved)
    assert now == want, (was, now)
