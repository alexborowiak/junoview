"""Words dropped on any page of a logbook, anywhere on a starboard and on
any slide of the scroll view go in where they fall.

Only the page being typed in is a live page; the others are pictures of
themselves (54b), which take no drop, and the page's own drop leaves a
board and a logbook alone.

Every drag here is the browser's own, as in test_words_dropped_in_a
_browser: words highlighted beside the page and pulled with the mouse,
taken over DevTools and dropped where the test says. A logbook of two
sections, zoomed out until both pages are in view: words dropped on the
first section's page while the second is being typed in go in where they
fell, that page is the one being typed in after, and Ctrl+Z takes them
out; lines dropped in the empty foot of the other page go in after its
last line; words dropped in a page's margin go beside the nearest line.
A board: words dropped on the empty board are a text box where they fell,
off the frame too; words dropped on a box on it go into the box. The
scroll view: words dropped on a slide below the one being edited go into
that slide's box, and on its empty part are a text box there.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, deck, launch, serve
from junoview.web import build_web
from test_words_dropped_in_a_browser import LINES, RICH, _drag, _words_at

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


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
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    time.sleep(1)
    board = deck("Ocean board", 1)
    board["kind"] = "starboard"
    lib = tmp_path / "lib.json"
    lib.write_text(json.dumps({"junoview": 1, "presentations": [
        deck("Field season talk", 3), board]}), encoding="utf-8")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    time.sleep(2)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _open(pg, name):
    pg.evaluate("n => SemApp.deckChoose(n)", name)
    time.sleep(1.5)


def _text_end(pg, root, words, after=1):
    """Just past the end of `words`, a text inside `root` (a selector)."""
    return pg.evaluate("""([q,w,a])=>{const root=document.querySelector(q);
      const it=document.createTreeWalker(root,4);let t;
      while((t=it.nextNode())) if(t.nodeValue.indexOf(w)>=0) break;
      const r=document.createRange();r.selectNodeContents(t);
      const b=[...r.getClientRects()].pop();
      return [b.right+a,b.top+b.height/2];}""", [root, words, after])


def _flows(pg):
    return pg.evaluate("""(()=>{const p=SemApp.deckPres(),seen=[];
      p.slides.forEach(s=>{if(seen.indexOf(s.sec)<0) seen.push(s.sec);});
      return seen.map(id=>(p.flows[id].text||'').replace(/\\u00a0/g,' '));
      })()""")


def _zoom_out_to_see_every_page(pg):
    """Zoomed out until every page of the column is inside the stage."""
    for _ in range(12):
        if pg.evaluate("""(()=>{const s=document.getElementById('deck-stage')
          .getBoundingClientRect();return [...document.querySelectorAll(
          '#deck-stage .sv-pic, #deck-stage .slide.sv-live')]
          .filter(p=>p.offsetParent!==null).every(p=>{
            const r=p.getBoundingClientRect();
            return r.top>=s.top&&r.bottom<=s.bottom;});})()"""):
            break
        pg.evaluate("document.getElementById('zoom-out').click()")
        time.sleep(.4)
    time.sleep(.6)


def _live_words(pg):
    return pg.evaluate("""[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')].map(p=>p.textContent
      .replace(/\\u00a0/g,' ')).filter(t=>t)""")


def test_words_dropped_on_any_page_of_a_logbook_go_in(pg):
    pg.evaluate("document.getElementById('pr-newlog').click()")
    time.sleep(2)
    pg.keyboard.press("Enter")       # the question a new file asks: Create
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    c = pg.evaluate("""() => {const r=document.querySelector('.lb-body.lb-live')
      .getBoundingClientRect();return [r.left+40,r.top+10];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(.3)
    pg.keyboard.type("Method")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Next section words.")
    pg.keyboard.press("Home")
    time.sleep(.4)
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(1.5)
    assert _flows(pg) == ["Method", "Next section words."]
    # zoomed out until both pages are in view, out of the words
    _zoom_out_to_see_every_page(pg)
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    time.sleep(.4)
    # the second section is being typed in; the first page is a picture
    assert _live_words(pg) == ["Next section words."]
    pic = "#deck-stage .sv-pic[data-si='0']"
    assert pg.evaluate(f"!!document.querySelector(\"{pic}\")")
    _drag(pg, _words_at(pg, RICH), _text_end(pg, pic, "Method"))
    # in where they fell, and that page is the one being typed in now
    assert _live_words(pg) == ["MethodBold red words"]
    pg.wait_for_function("""(()=>{const p=SemApp.deckPres();
      return (p.flows[p.slides[0].sec].text||'')
        .indexOf('Bold red words')>=0;})()""", timeout=8000)
    assert _flows(pg) == ["MethodBold red words", "Next section words."]
    # undone in one step
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert _live_words(pg) == ["Method"]
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    time.sleep(.4)
    # two lines dropped in the empty foot of the other section's page:
    # after its last line, as its paragraphs
    foot = pg.evaluate("""(()=>{const p=document.querySelector(
      "#deck-stage .sv-pic[data-si='1']").getBoundingClientRect();
      return [p.left+p.width*.6,p.top+p.height*.7];})()""")
    _drag(pg, _words_at(pg, LINES), foot)
    assert _live_words(pg) == ["Next section words.Sea ice minimum",
                               "Argo floats to 2000 m"]
    pg.wait_for_function("""(()=>{const p=SemApp.deckPres();
      return (p.flows[p.slides[1].sec].text||'')
        .indexOf('Argo floats')>=0;})()""", timeout=8000)
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    time.sleep(.4)
    # words dropped in the left margin of the page being typed in, level
    # with its first line, go in at that line's start
    m = pg.evaluate("""(()=>{const b=document.querySelector(
      '.lb-body.lb-live').getBoundingClientRect(),l=document.querySelector(
      '.slide.sv-live').getBoundingClientRect(),r=document.createRange();
      const t=document.querySelector('.lb-body.lb-live .lb-tx p').firstChild;
      r.selectNodeContents(t);const q=r.getClientRects()[0];
      return [(l.left+b.left)/2,q.top+q.height/2];})()""")
    _drag(pg, _words_at(pg, "<span>Ship log:</span>"), m)
    assert _live_words(pg)[0] == "Ship log:Next section words.Sea ice minimum"
    pg.wait_for_function("""(()=>{const p=SemApp.deckPres();
      return (p.flows[p.slides[1].sec].text||'')
        .indexOf('Ship log:')===0;})()""", timeout=8000)
    assert _flows(pg)[0] == "Method"


def test_words_dropped_anywhere_on_a_starboard_go_in(pg):
    _open(pg, "Ocean board")
    annots = pg.evaluate("SemApp.deckPres().slides[0].annots.length")
    lay = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left,r.top,r.width,r.height];})()""")
    # on the empty board, inside the frame: a text box where they fell
    at = [lay[0] + lay[2] * .3, lay[1] + lay[3] * .75]
    _drag(pg, _words_at(pg, RICH), at)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert len(a) == annots + 1, a
    assert a[-1]["k"] == "text" and a[-1]["text"] == "Bold red words"
    assert abs(a[-1]["x"] - 30) < 1 and abs(a[-1]["y"] - 75) < 1, a[-1]
    # zoomed out, beyond the frame: there too, where no slide would be
    for _ in range(3):
        pg.evaluate("document.getElementById('zoom-out').click()")
        time.sleep(.4)
    time.sleep(.6)
    lay = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left,r.top,r.width,r.height];})()""")
    st = pg.evaluate("""(()=>{const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left,r.top,r.width,r.height];})()""")
    off = [(st[0] + lay[0]) / 2, (st[1] + lay[1]) / 2 + 20]
    assert off[0] < lay[0] and off[1] < lay[1], (off, lay)
    _drag(pg, _words_at(pg, "<span>Gulf Stream</span>"), off)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert len(a) == annots + 2, a
    assert a[-1]["text"] == "Gulf Stream", a[-1]
    want = [100 * (off[0] - lay[0]) / lay[2], 100 * (off[1] - lay[1]) / lay[3]]
    assert want[0] < 0 and want[1] < 0, want
    assert abs(a[-1]["x"] - want[0]) < 1 and abs(a[-1]["y"] - want[1]) < 1, \
        (a[-1], want)
    r = pg.evaluate(f"""(()=>{{const e=document.querySelector(
      '#deck-stage .annot-layer .an-item[data-idx="{annots + 1}"]')
      .getBoundingClientRect();return [e.left,e.top];}})()""")
    assert abs(r[0] - off[0]) < 6 and abs(r[1] - off[1]) < 12, (r, off)
    # on a box on the board: into the box
    box = "#deck-stage .annot-layer .an-item[data-idx='1'] .an-tx"
    _drag(pg, _words_at(pg, "<span>and drifters</span>"),
          _text_end(pg, box, "Slide 1 of 1", 3))
    assert pg.evaluate(f"document.querySelector(\"{box}\").textContent") \
        .replace("\u00a0", " ") == "Slide 1 of 1and drifters"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots")
    assert a[1]["text"].replace("\u00a0", " ") == "Slide 1 of 1and drifters"
    assert len(a) == annots + 2


def test_words_dropped_on_a_slide_of_the_scroll_view_go_in(pg):
    _open(pg, "Field season talk")
    pg.evaluate("document.getElementById('vw-scroll').click()")
    time.sleep(1.2)
    _zoom_out_to_see_every_page(pg)
    pic = "#deck-stage .sv-pic[data-si='1']"
    # on the second slide's box, a picture until the drop
    _drag(pg, _words_at(pg, "<span>and floats</span>"),
          _text_end(pg, pic, "Slide 2 of 3", 3))
    # the second slide is the one being edited now, no longer a picture
    assert not pg.evaluate(f"""(()=>{{const p=document.querySelector(
      "{pic}");return !!p&&p.isConnected&&p.offsetParent!==null;}})()""")
    box = "#deck-stage .slide.sv-live .an-item[data-idx='1'] .an-tx"
    assert pg.evaluate(f"document.querySelector(\"{box}\").textContent") \
        .replace("\u00a0", " ") == "Slide 2 of 3and floats"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    s = pg.evaluate("SemApp.deckPres().slides")
    assert s[1]["annots"][1]["text"].replace("\u00a0", " ") \
        == "Slide 2 of 3and floats"
    assert s[0]["annots"][1]["text"] == "Slide 1 of 3"
    # on the empty part of the third slide: a text box there
    _zoom_out_to_see_every_page(pg)
    pic3 = "#deck-stage .sv-pic[data-si='2']"
    at = pg.evaluate(f"""(()=>{{const r=document.querySelector("{pic3}")
      .getBoundingClientRect();return [r.left+r.width*.3,r.top+r.height*.8];
      }})()""")
    _drag(pg, _words_at(pg, RICH), at)
    s = pg.evaluate("SemApp.deckPres().slides")
    assert len(s[2]["annots"]) == 3, s[2]["annots"]
    a = s[2]["annots"][-1]
    assert a["text"] == "Bold red words"
    assert abs(a["x"] - 30) < 1.5 and abs(a["y"] - 80) < 1.5, a
