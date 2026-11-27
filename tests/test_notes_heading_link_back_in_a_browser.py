"""Back to the note after following a heading link from it.

On a notes page of forty-five notes with long titles, in a project: the note
"Depths and the September sea ice figure we chose for the reviewers" links to
Argo floats at its heading Drift. Opened over the board, a press on that link
opens Argo floats as a page at Drift, and its row has Back to the note it
came from (the long name ends in ..., the row one line); Back opens Depths
over the board again. Opened as a page, the same press opens Argo floats as a
page with Back, and Back opens Depths as a page again. Two steps: Argo
floats' page links to Mooring recovery, which opens over the board with Back
to Argo floats; Back opens Argo floats as a page with its own Back to Depths,
and that Back opens Depths. A link to a heading of the note it is in goes to
that heading where the note is, over the board or as a page, and nothing
shuts. The page's row is one line at 1300, 1200 and 1100 px wide, with and
without the project's files, dark and light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, INIT_LIGHT, ROOT, click, deck, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "post-doc - Notes"
DEPTHS = "Depths and the September sea ice figure we chose for the reviewers"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[9].update(
        title="Argo floats",
        text="Calibration\nSalinity drifts.\nDrift\nFloats drift at 1000 m."
             "\nSee Mooring recovery.",
        html='<p data-st="h1" data-lbl="cal">Calibration</p>'
             '<p>Salinity drifts.</p>'
             '<p data-st="h2" data-lbl="drift">Drift</p>'
             '<p>Floats drift at 1000 m.</p>'
             '<p>See <a data-jn="k11">Mooring recovery</a>.</p>')
    cards[11].update(title="Mooring recovery", text="In May.")
    cards[3].update(
        title=DEPTHS,
        text="See Argo floats › Drift for depth, and Field notes.",
        html='<p>See <a data-jn="k9" data-hd="drift">Argo floats › Drift</a>'
             ' for depth, and <a data-jn="k5">Field notes</a>.</p>')
    # (a note with headings opens as a page from the board; over the board
    # from a link)
    cards[5].update(
        title="Field notes",
        text="Go to Own below.\n" + "".join(
            f"Line {i} of the words.\n" for i in range(30))
        + "Own\nThe last words.",
        html='<p>Go to <a data-jn="k5" data-hd="own">Own</a> below.</p>'
             + "".join(f"<p>Line {i} of the words.</p>" for i in range(30))
             + '<p data-st="h1" data-lbl="own">Own</p><p>The last words.</p>')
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


def _start(site, tmp_path, w=1300, light=False):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": w, "height": 820})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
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
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-card')",
                           timeout=15000)
    time.sleep(1)
    return pw, browser, ctx, page, errors


@pytest.fixture()
def pg(site, tmp_path):
    pw, browser, ctx, page, errors = _start(site, tmp_path)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


OPEN = """(()=>{const m=document.querySelector('.jn-modal .jn-ed-title');
  const v=document.querySelector('#deck-notes .jn-pgv .jn-ed-title');
  return {over:m?m.value||m.textContent:null,page:v?v.value||v.textContent:null,
    back:[...document.querySelectorAll('.jn-pgv-back,.jn-ed-back .jn-btn')]
      .map(b=>b.textContent.trim())};})()"""


def _state(pg):
    return pg.evaluate(OPEN)


def _open(pg, nid):
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    pg.wait_for_function("!!document.querySelector('.jn-modal .jn-ed-body')",
                         timeout=5000)
    time.sleep(.4)


def _press_link(pg, where, nid, hd=""):
    sel = f'{where} .jn-ed-body a[data-jn="{nid}"]'
    if hd:
        sel += f'[data-hd="{hd}"]'
    click(pg, sel)
    time.sleep(.9)


def _lit_heading(pg, where):
    """The heading the caret is at, in the note `where`."""
    return pg.evaluate("""q=>{const s=getSelection();if(!s.rangeCount) return null;
      let n=s.getRangeAt(0).startContainer;n=n.nodeType===1?n:n.parentNode;
      const h=n.closest('[data-st]');
      return h&&document.querySelector(q).contains(h)?h.textContent:null;}""",
                       where)


def _back(pg):
    click(pg, ".jn-pgv-back, .jn-ed-back .jn-btn")
    time.sleep(.9)


def test_back_from_a_heading_link_followed_in_a_note_over_the_board(pg):
    _open(pg, "k3")
    _press_link(pg, ".jn-modal", "k9", "drift")
    st = _state(pg)
    assert st["over"] is None and st["page"] == "Argo floats", st
    assert st["back"] == [f"Back to “{DEPTHS}”"], st
    assert _lit_heading(pg, "#deck-notes .jn-pgv") == "Drift"
    _back(pg)
    st = _state(pg)
    assert st["over"] == DEPTHS and st["page"] is None, st
    # the note came back as it was: no Back of its own (opened from the board)
    assert st["back"] == [], st


def test_back_from_a_heading_link_followed_in_a_note_as_a_page(pg):
    _open(pg, "k3")
    click(pg, ".jn-modal .jn-ed-pgbtn")
    time.sleep(.9)
    assert _state(pg)["page"] == DEPTHS
    _press_link(pg, "#deck-notes .jn-pgv", "k9", "drift")
    st = _state(pg)
    assert st["page"] == "Argo floats" and st["over"] is None, st
    assert st["back"] == [f"Back to “{DEPTHS}”"], st
    _back(pg)
    st = _state(pg)
    assert st["page"] == DEPTHS and st["over"] is None, st


def test_back_two_steps(pg):
    _open(pg, "k3")
    _press_link(pg, ".jn-modal", "k9", "drift")
    # Argo floats' page links to Mooring recovery: over the board, Back
    _press_link(pg, "#deck-notes .jn-pgv", "k11")
    st = _state(pg)
    assert st["over"] == "Mooring recovery", st
    assert "Back to “Argo floats”" in st["back"], st
    click(pg, ".jn-modal .jn-ed-back .jn-btn")
    time.sleep(.9)
    st = _state(pg)
    assert st["page"] == "Argo floats" and st["over"] is None, st
    assert st["back"] == [f"Back to “{DEPTHS}”"], st
    _back(pg)
    st = _state(pg)
    assert st["over"] == DEPTHS, st


def test_a_heading_of_the_same_note_is_gone_to_where_the_note_is(pg):
    # Field notes over the board, opened from a link in Depths
    _open(pg, "k3")
    _press_link(pg, ".jn-modal", "k5")
    assert _state(pg)["over"] == "Field notes"
    _press_link(pg, ".jn-modal", "k5", "own")
    st = _state(pg)
    assert st["over"] == "Field notes" and st["page"] is None, st
    assert st["back"] == [f"Back to “{DEPTHS}”"], st
    assert _lit_heading(pg, ".jn-modal") == "Own"
    # in view in the note's words
    assert pg.evaluate("""(()=>{const h=document.querySelector(
      '.jn-modal .jn-ed-body [data-lbl="own"]').getBoundingClientRect();
      return h.top>=0&&h.bottom<=innerHeight;})()""")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    # as a page (a note with headings opens as one from the board)
    click(pg, '#deck-notes .jn-card[data-id="k5"] .jn-title')
    time.sleep(.9)
    assert _state(pg)["page"] == "Field notes"
    _press_link(pg, "#deck-notes .jn-pgv", "k5", "own")
    st = _state(pg)
    assert st["page"] == "Field notes" and st["back"] == [], st
    assert _lit_heading(pg, "#deck-notes .jn-pgv") == "Own"


ROW = """(()=>{const t=document.querySelector('#deck-notes .jn-pgv-top');
  const kids=[...t.children].filter(k=>k.offsetParent);
  const mids=kids.map(k=>{const r=k.getBoundingClientRect();
    return (r.top+r.bottom)/2;});
  const b=t.querySelector('.jn-pgv-back').getBoundingClientRect();
  const fp=document.getElementById('filespane');
  return {spread:Math.max(...mids)-Math.min(...mids),
    over:t.scrollWidth>t.clientWidth+1,back:b.width,
    cut:t.querySelector('.jn-pgv-back>span').scrollWidth
      >t.querySelector('.jn-pgv-back>span').clientWidth,
    pane:!!(fp&&!fp.hidden&&fp.offsetWidth)};})()"""


@pytest.mark.parametrize("light", [False, True])
def test_the_page_row_is_one_line_at_the_owners_widths(site, tmp_path,
                                                       light):
    for w in (1300, 1200, 1100):
        pw, browser, ctx, page, errors = _start(site, tmp_path, w, light)
        try:
            for pane in (True, False):
                page.evaluate(f"SemApp.filesPaneSet&&SemApp.filesPaneSet("
                              f"{'true' if pane else 'false'})")
                time.sleep(.8)
                _open(page, "k3")
                _press_link(page, ".jn-modal", "k9", "drift")
                got = page.evaluate(ROW)
                tag = f"{w}-{'light' if light else 'dark'}-" \
                      f"{'files' if pane else 'nofiles'}"
                page.screenshot(path=str(tmp_path / f"back-{tag}.png"))
                assert got["pane"] == pane, (tag, got)
                assert got["spread"] < 4 and not got["over"], (tag, got)
                # (a long name ends in ... where the row has no room for
                # all of it, and the button still says what it is)
                assert got["back"] >= 120, (tag, got)
                assert got["cut"] or got["back"] > 400, (tag, got)
                page.keyboard.press("Escape")
                time.sleep(.6)
            assert not errors, errors
        finally:
            ctx.close()
            browser.close()
            pw.stop()
