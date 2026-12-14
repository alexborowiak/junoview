"""A note opened as a page has enough room, in a browser.

A long note with headings, on a notes page of forty-five notes in a project,
opened as a page at 1300, 1100, 1000 and 800 px, with the project's files
down the side (they float over the editor, taking no room) and without them,
dark and light: the note's row of buttons over it (B
to Maths) and under it (Colour to Close) are each one line, and the note is
at least 560 px wide. Where there is not room for all three, the Outline
narrows, the side list folds, and last the Outline is a button over the note
whose menu goes to a heading. All notes goes back to the board with its side
list. Screenshots under the test's own folder.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, click, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE, _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LONG = ('<p data-st="h1">Field season plan</p><p>We go in May, from the '
        'harbour, with the mooring kit and everything the group needs for '
        'three weeks at sea, and we keep a log of every cast.</p>'
        '<p data-st="h2">Kit</p><p>Bring the CTD and spare cables.</p>'
        '<p data-st="quote">Pack the night before.</p>'
        '<p data-st="h2">Sums</p><p>The depth is 2000 m.</p>'
        '<p data-st="pre">for d in depths: cast(d)</p>'
        '<p data-st="h2">People and the long list of who does what on which '
        'day</p><p>Jan and Ola.</p>')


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


ROOM = """(()=>{const q=s=>document.querySelector(s);
  const w=s=>{const e=q(s);return e&&e.offsetParent?e.getBoundingClientRect().width:0;};
  // (the row under This note's buttons, which start a row of their own)
  const one=row=>{if(!row) return true;let ks=[...row.children];
    const b=ks.findIndex(k=>k.classList.contains('jn-ed-brk'));
    if(b>=0) ks=ks.slice(b+1);
    const m=ks.filter(k=>k.offsetParent).map(k=>{const r=k.getBoundingClientRect();
    return (r.top+r.bottom)/2;});return Math.max(...m)-Math.min(...m)<4;};
  return {note:w('.jn-pgv-main>.jn-ed'),side:w('#deck-notes .jn-side'),
    outline:w('.jn-pgv-side'),door:!!(q('.jn-pgv-oldoor')||{}).offsetParent,
    fmt:one(q('.jn-pgv .jn-ed-fmt')),acts:one(q('.jn-pgv .jn-ed-acts'))};})()"""


def _open_as_page(pg):
    pg.evaluate("h => SemApp.notesDo('" + PAGE + "',[{k:'set',ids:['k8'],"
                "f:{title:'Field season',html:h,text:'Field season plan',"
                "at:Date.now()}}])", LONG)
    time.sleep(.6)
    click(pg, '#deck-notes .jn-card[data-id="k8"] .jn-words')
    time.sleep(1.2)
    assert pg.evaluate("!!document.querySelector('.jn-pgv')")


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_a_note_as_a_page_has_its_room(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    seen = {}
    for files in (True, False):
        _files(pg, files)
        for w in (1300, 1100, 1000, 800):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.6)
            _open_as_page(pg)
            r = pg.evaluate(ROOM)
            seen[(files, w)] = r
            assert r["fmt"] and r["acts"] and r["note"] >= 560, (files, w, r)
            # the Outline is a column or a door, never neither
            assert bool(r["outline"]) != r["door"], (files, w, r)
            pg.screenshot(path=str(shots / f"page-{w}-{int(files)}.png"))
            click(pg, ".jn-pgv-top .jn-btn", text="Back to notes")
            time.sleep(.6)
            # back on the board, the side list is there again
            assert pg.evaluate("!document.querySelector('.jn-pgv')")
            assert pg.evaluate("!!document.querySelector('#deck-notes .jn-side')"
                               ".offsetParent")
    # the Files pane floats over the editor, so it takes no room
    for w in (1300, 1100, 1000, 800):
        assert {k: seen[(True, w)][k] for k in ("side", "outline", "door")} \
            == {k: seen[(False, w)][k] for k in ("side", "outline", "door")}, w
    # wide: the side list and the Outline both
    assert seen[(False, 1300)]["side"] and seen[(False, 1300)]["outline"]
    # narrower the side list folds first, then the Outline becomes a door
    assert not seen[(False, 1000)]["side"] and seen[(False, 1000)]["outline"]
    r = seen[(False, 800)]
    assert not r["side"] and r["door"] and r["note"] >= 700, r
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_the_outline_door_goes_to_a_heading(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=800)
    _open_as_page(pg)
    assert pg.evaluate(ROOM)["door"]
    click(pg, ".jn-pgv-oldoor")
    time.sleep(.4)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-pgv-olmenu .vw-opt')]"
                       ".map(x=>x.textContent.trim())")
    assert rows == ["Field season plan", "Kit", "Sums", "People and the long "
                    "list of who does what on which day"], rows
    # a level-two heading is set in under the first
    pads = pg.evaluate("[...document.querySelectorAll('.jn-pgv-olmenu .vw-opt')]"
                       ".map(x=>parseFloat(getComputedStyle(x).paddingLeft))")
    assert pads[1] > pads[0]
    click(pg, ".jn-pgv-olmenu .vw-opt", text="Sums")
    time.sleep(.4)
    assert pg.evaluate("""(()=>{const n=getSelection().anchorNode;
      const p=n&&(n.nodeType===1?n:n.parentNode).closest('[data-st]');
      return p?p.textContent:null;})()""") == "Sums"
    # wider, without the files: the Outline is a column again
    _files(pg, False)
    pg.set_viewport_size({"width": 1300, "height": 820})
    time.sleep(.8)
    r = pg.evaluate(ROOM)
    assert r["outline"] and not r["door"] and r["side"], r
    assert not errors, errors
    ctx.close()
