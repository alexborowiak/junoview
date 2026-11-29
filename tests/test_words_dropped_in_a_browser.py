"""Words dragged onto a slide's text box, a slide, a logbook's page or a
field go in where they fall.

Every drag here is the browser's own: words highlighted on the page and
pulled with the mouse, the drag taken over DevTools (a headless browser
needs that to start one) and dropped where the test says. Bold red words
dropped on a slide's text box that is not open for typing: the box opens,
the words are at the end where they fell, in the page's colours, kept, and
Ctrl+Z takes them out. Two lines dropped on the title are two paragraphs.
Words dropped on the slide away from any box are a text box where they
fell. A slide dragged from the strip onto a box being typed in puts no
words in. A picture file dropped on the slide is still a picture there.
Lines dropped on a logbook's page are its paragraphs where they fell, and
undone. Words dropped in the speaker notes go in.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import struct
import time
import zlib

import pytest

from decks_browser_helpers import INIT, ROOT, click, deck, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TALK = "Field season talk"


def _png(w=40, h=24) -> bytes:
    """A small blue picture, as a file on the computer would be."""
    def chunk(t, b):
        return (struct.pack(">I", len(b)) + t + b
                + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF))
    rows = b"".join(b"\x00" + b"\x20\x60\xc0" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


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
    lib = tmp_path / "lib.json"
    lib.write_text(json.dumps({"junoview": 1, "presentations": [
        deck(TALK, 3), deck("Lab meeting", 2)]}), encoding="utf-8")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", TALK)
    time.sleep(1.5)
    page.tmp = tmp_path
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


RICH = '<b style="color:#c00">Bold red</b> <i>words</i>'
LINES = '<p>Sea ice minimum</p><p>Argo floats to 2000 m</p>'
BOX = '#deck-stage .annot-layer .an-item[data-idx="{}"] .an-tx'


def _words_at(pg, html):
    """Words on the page beside the slide, highlighted: where a drag of
    them starts."""
    pg.evaluate("""h=>{const d=document.createElement('div');d.id='rich';
      d.style.cssText='position:fixed;left:20px;top:150px;z-index:99999;'
        +'background:#fff;color:#000;padding:8px;font-size:18px';
      d.innerHTML=h;document.body.appendChild(d);
      const r=document.createRange();r.selectNodeContents(d);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""", html)
    return pg.evaluate("""(()=>{const r=document.querySelector('#rich')
      .firstElementChild.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];})()""")


def _drag(pg, a, b, files=None):
    """The browser's own drag, from `a` to `b`, taken over DevTools and
    dropped there; with `files`, files dragged in from the computer."""
    cdp = pg.context.new_cdp_session(pg)
    data: list = []
    if files:
        data.append({"items": [], "files": files, "dragOperationsMask": 1})
    else:
        cdp.on("Input.dragIntercepted", lambda p: data.append(p["data"]))
        cdp.send("Input.setInterceptDrags", {"enabled": True})

    def mouse(kind, x, y, **kw):
        cdp.send("Input.dispatchMouseEvent", dict(
            type=kind, x=x, y=y, button="left", **kw))

    if not files:
        mouse("mouseMoved", a[0], a[1], buttons=0)
        mouse("mousePressed", a[0], a[1], buttons=1, clickCount=1)
        for k in range(1, 13):
            mouse("mouseMoved", a[0] + (b[0] - a[0]) * k / 12,
                  a[1] + (b[1] - a[1]) * k / 12, buttons=1)
            time.sleep(.04)
            if data:
                break
        assert data, "the drag did not start"
    for kind in ("dragEnter", "dragOver", "drop"):
        cdp.send("Input.dispatchDragEvent", {"type": kind, "x": b[0],
                                             "y": b[1], "data": data[0]})
        time.sleep(.1)
    if not files:
        mouse("mouseReleased", b[0], b[1], buttons=0, clickCount=1)
        cdp.send("Input.setInterceptDrags", {"enabled": False})
    cdp.detach()
    pg.evaluate("(d=>d&&d.remove())(document.getElementById('rich'))")
    time.sleep(.6)


def _end_of(pg, sel):
    """Just inside the end of the words in `sel`."""
    return pg.evaluate("""q=>{const e=document.querySelector(q);
      const r=document.createRange();r.selectNodeContents(e);
      const b=[...r.getClientRects()].pop()||e.getBoundingClientRect();
      return [b.right-2,b.top+b.height/2];}""", sel)


def _annots(pg):
    return pg.evaluate("SemApp.deckPres().slides[0].annots")


def test_words_dropped_on_a_text_box_go_in_where_they_fall(pg):
    box = BOX.format(1)
    assert not pg.evaluate(f"document.querySelector('{box}')"
                           ".isContentEditable")
    _drag(pg, _words_at(pg, RICH), _end_of(pg, box))
    # the box opened at the drop, the words at its end, in its colours
    got = pg.evaluate(f"""(()=>{{const e=document.querySelector('{box}');
      return [e.isContentEditable,e.textContent,e.innerHTML];}})()""")
    assert got[0], got
    assert got[1].replace(" ", " ") == "Slide 1 of 3Bold red words", got
    assert "#c00" not in got[2] and "rgb(204" not in got[2], got
    pg.wait_for_function("SemApp.deckPres().slides[0].annots[1].text"
                         ".indexOf('Bold red words')>=0", timeout=5000)
    # one step of the box's own undo
    pg.keyboard.press("Control+z")
    time.sleep(.3)
    assert pg.evaluate(f"document.querySelector('{box}').textContent") \
        == "Slide 1 of 3"
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert _annots(pg)[1]["text"] == "Slide 1 of 3"


def test_two_lines_dropped_on_the_title_are_two_paragraphs(pg):
    box = BOX.format(0)
    _drag(pg, _words_at(pg, LINES), _end_of(pg, box))
    paras = pg.evaluate(f"""[...document.querySelectorAll('{box} p')]
      .map(p=>p.textContent)""")
    assert paras == [TALK + "Sea ice minimum", "Argo floats to 2000 m"], \
        paras
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert _annots(pg)[0]["text"] == \
        TALK + "Sea ice minimum\nArgo floats to 2000 m"


def test_words_dropped_on_the_slide_are_a_text_box_there(pg):
    at = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left+r.width*.3,r.top+r.height*.75,r.left,r.top,
              r.width,r.height];})()""")
    n = len(_annots(pg))
    _drag(pg, _words_at(pg, RICH), at[:2])
    a = _annots(pg)
    assert len(a) == n + 1, a
    assert a[-1]["k"] == "text" and a[-1]["text"] == "Bold red words"
    assert abs(a[-1]["x"] - 30) < 1 and abs(a[-1]["y"] - 75) < 1, a[-1]
    # where it fell on screen too
    r = pg.evaluate(f"""(()=>{{const e=document.querySelector(
      '#deck-stage .annot-layer .an-item[data-idx="{n}"]')
      .getBoundingClientRect();return [e.left,e.top];}})()""")
    assert abs(r[0] - at[0]) < 6 and abs(r[1] - at[1]) < 12, (r, at)


def test_paragraphs_dropped_on_the_slide_are_lines_with_none_between(pg):
    """The drag's text/plain has a blank line between paragraphs, so two
    paragraphs would make a box with an empty line between them; its markup
    is read instead, and an empty paragraph stays a line."""
    at = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left+r.width*.3,r.top+r.height*.6,
              r.left+r.width*.3,r.top+r.height*.92];})()""")
    n = len(_annots(pg))
    _drag(pg, _words_at(pg, LINES), at[:2])
    a = _annots(pg)
    assert len(a) == n + 1, a
    assert a[-1]["text"] == "Sea ice minimum\nArgo floats to 2000 m", a[-1]
    _drag(pg, _words_at(pg, "<p>Methods</p><p><br></p><p>Results</p>"),
          at[2:])
    a = _annots(pg)
    assert len(a) == n + 2, a
    assert a[-1]["text"] == "Methods\n\nResults", a[-1]


def test_words_dragged_within_a_box_move(pg):
    box = BOX.format(1)
    pg.evaluate(f"document.querySelector('{box}')._beginEdit()")
    time.sleep(.3)
    # "Slide" highlighted, pulled to the end of the box's words
    a = pg.evaluate(f"""(()=>{{const e=document.querySelector('{box}');
      const w=document.createTreeWalker(e,4),t=w.nextNode();
      const r=document.createRange();r.setStart(t,0);r.setEnd(t,5);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      const b=r.getBoundingClientRect();
      return [b.left+b.width/2,b.top+b.height/2];}})()""")
    _drag(pg, a, _end_of(pg, box))
    got = pg.evaluate(f"document.querySelector('{box}').textContent")
    got = got.replace(" ", " ").strip()
    assert got.count("Slide") == 1 and got.endswith("Slide"), got
    assert got.startswith("1 of 3"), got
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert _annots(pg)[1]["text"].strip().endswith("Slide")


def test_a_slide_dragged_from_the_strip_puts_no_words_in(pg):
    box = BOX.format(1)
    pg.evaluate(f"document.querySelector('{box}')._beginEdit()")
    time.sleep(.3)
    thumb = pg.evaluate("""(()=>{const r=document.querySelectorAll(
      '#film-list .film-row')[2].getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];})()""")
    _drag(pg, thumb, _end_of(pg, box))
    assert pg.evaluate(f"document.querySelector('{box}').textContent") \
        == "Slide 1 of 3"
    names = [s["annots"][1]["text"]
             for s in pg.evaluate("SemApp.deckPres().slides")]
    assert names == ["Slide 1 of 3", "Slide 2 of 3", "Slide 3 of 3"], names


def test_a_picture_file_dropped_on_the_slide_is_still_a_picture(pg):
    png = pg.tmp / "floats.png"
    png.write_bytes(_png())
    at = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left+r.width*.5,r.top+r.height*.8];})()""")
    n = len(_annots(pg))
    _drag(pg, at, at, files=[str(png)])
    pg.wait_for_function(f"SemApp.deckPres().slides[0].annots.length>{n}",
                         timeout=8000)
    assert _annots(pg)[-1]["k"] in ("img", "image"), _annots(pg)[-1]


def test_lines_dropped_on_a_logbook_page_are_its_paragraphs(pg):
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
    pg.keyboard.type("Results follow.")
    time.sleep(.4)
    # out of the words, as after reading them: the page opens at the drop
    pg.evaluate("document.activeElement.blur()")
    time.sleep(.4)
    tx = ".lb-body.lb-live .lb-tx"
    end = pg.evaluate("""q=>{const p=document.querySelectorAll(q+' p')[0];
      const r=document.createRange();r.selectNodeContents(p);
      const b=[...r.getClientRects()].pop();
      return [b.right-1,b.top+b.height/2];}""", tx)
    _drag(pg, _words_at(pg, LINES), end)
    paras = pg.evaluate(f"""[...document.querySelectorAll('{tx} p')]
      .map(p=>p.textContent.replace(/\\u00a0/g,' '))""")
    assert paras[:3] == ["MethodSea ice minimum", "Argo floats to 2000 m",
                         "Results follow."], paras
    pg.wait_for_function("(SemApp.deckPres().flow.text||'')"
                         ".indexOf('Argo floats')>=0", timeout=8000)
    # undone in one step
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    paras = pg.evaluate(f"""[...document.querySelectorAll('{tx} p')]
      .map(p=>p.textContent.replace(/\\u00a0/g,' '))""")
    assert paras[:2] == ["Method", "Results follow."], paras


def test_words_dropped_in_the_speaker_notes_go_in(pg):
    # (the notes' tab down the edge of the slide: Home has no tile for them
    # while that tab is on screen)
    click(pg, ".pane-tab[data-pane=notespane]")
    pg.wait_for_function("!document.getElementById('notespane').hidden",
                         timeout=5000)
    ta = "#np-notes"
    pg.fill(ta, "Say ")
    c = pg.evaluate("""q=>{const r=document.querySelector(q)
      .getBoundingClientRect();return [r.left+r.width-12,r.top+12];}""", ta)
    _drag(pg, _words_at(pg, RICH), c)
    assert pg.evaluate(f"document.querySelector('{ta}').value") \
        == "Say Bold red words"
