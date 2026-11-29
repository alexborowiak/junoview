# ruff: noqa: F811
"""A code walkthrough, line by line, in a browser.

Covers the pane (lines dragged over, lines highlighted in the code, words,
Use for this step, Earlier, Later, Delete, Output, Preview, the numbers
typed), one Ctrl+Z per change, and the steps following the code as it is
typed. Also the show (its clicks among the slide's builds, the output on its
own, the first step lit as the code arrives, back again), a long box's code
moving to what is lit, the story, a PDF with a page for each click, the
standalone page, a thumbnail, a .pptx, and that a board and a document have
no controls for it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

CODE = """import numpy as np

def mix(depth, k=1e-4):
    flux = -k * np.gradient(depth)
    return depth - np.gradient(flux)

column = np.linspace(20, 4, 50)
for step in range(100):
    column = mix(column)
print(column.mean())"""
LONG = "\n".join(f"def step_{i}(x):\n    return x + {i}\n"
                 for i in range(1, 13))
WALK = {"s": [{"l": "3-5", "t": "The function"}, {"l": "7-9"},
              {"o": 1, "t": "The mean is kept"}]}


@pytest.fixture
def open_deck(browser, tmp_path):
    made: list = []

    def go(slides, size=(1300, 820), **deck):
        d = tmp_path / f"p{len(made)}"
        d.mkdir()
        (d / _PROJECT_FILE).write_text(json.dumps({
            "presentations": as_presentations(
                [{"name": "talk", "slides": slides, **deck}]),
            "open": [], "recent": []}), encoding="utf-8")
        st = _AppState(d)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(
            viewport={"width": size[0], "height": size[1]},
            accept_downloads=True)
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        # an export is caught: never a file in the real Downloads folder
        ctx.route("**/api/export", lambda r: r.fulfill(
            status=200, body=json.dumps({"ok": True, "name": "x", "path": "x"}),
            headers={"Content-Type": "application/json"}))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
                  wait_until="load")
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        page.evaluate("SemApp.deckChoose('talk')")
        page.wait_for_selector(".annot-layer .an-code")
        page.wait_for_timeout(600)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


def _code(**k):
    return {"k": "code", "x": 6, "y": 12, "w": 56, "text": CODE,
            "lang": "python", "size": 2.6, **k}


def _deck(*boxes):
    return [{"layout": "blank", "sid": "s0", "annots": list(boxes)},
            {"layout": "blank", "sid": "s1", "annots": [
                {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Next"}]}]


def _select(pg, i=0):
    r = pg.evaluate("i=>{const r=document.querySelector('.annot-layer "
                    ".an-item[data-idx=\"'+i+'\"]').getBoundingClientRect();"
                    "return [r.x+r.width*.7,r.y+20]}", i)
    pg.mouse.click(*r)
    pg.wait_for_timeout(350)


def _pane(pg):
    _select(pg)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=code]').click()")
    pg.wait_for_timeout(400)
    # (runnable code's is under More at this width)
    pg.evaluate("document.getElementById('cb-walk').click()")
    pg.wait_for_timeout(500)


def _walk(pg):
    return pg.evaluate("SemApp.deckPres().slides[0].annots[0].walk||null")


def _at(pg, n):
    return pg.evaluate("""n=>{const e=document.querySelector(
      '.cw-cl[data-n="'+n+'"]');e.scrollIntoView({block:'nearest'});
      const r=e.getBoundingClientRect();return [r.x+80,r.y+r.height/2]}""", n)


def _lines(pg, a, b, ctrl=False):
    _at(pg, b)
    p = _at(pg, a)
    if ctrl:
        pg.keyboard.down("Control")
    pg.mouse.move(*p)
    pg.mouse.down()
    pg.mouse.move(*_at(pg, b), steps=6)
    pg.mouse.up()
    if ctrl:
        pg.keyboard.up("Control")
    pg.wait_for_timeout(300)


def _btn(pg, word, nth=0):
    pg.evaluate("([t,n])=>{const b=[...document.querySelectorAll("
                "'#cwpane button')].filter(b=>b.textContent.trim()===t)[n];"
                "if(!b) throw new Error('no '+t);b.click()}", [word, nth])
    pg.wait_for_timeout(450)


def _undo(pg):
    pg.evaluate("document.activeElement&&document.activeElement.blur&&"
                "document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(450)


def _lit(pg, root=".annot-layer"):
    """[lit lines, words, the output there, how far the code is moved]"""
    return pg.evaluate("""q=>{const e=document.querySelector(q+' .an-code');
      const o=e.querySelector('.an-code-out'),t=e.querySelector('.cw-t.on');
      return [e.classList.contains('cw-dim')?[...e.querySelectorAll(
        '.cw-ln.lit')].map(l=>+l.dataset.ln):'all',
        t?t.textContent:'',!!o&&getComputedStyle(o).display!=='none',
        parseFloat((e.querySelector('.an-code-pre').style.transform
          .match(/-?[\\d.]+/)||[0])[0])]}""", root)


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def test_the_steps_are_set_in_the_pane(open_deck):
    pg = open_deck(_deck(_code(run=1, out={"ok": 1, "t": "12.0\n"})))
    _pane(pg)
    assert pg.evaluate("document.getElementById('cb-walk')"
                       ".getAttribute('aria-pressed')") == "true"
    # nothing chosen: nothing added
    _btn(pg, "Add step")
    assert _walk(pg) is None
    _lines(pg, 3, 5)
    _btn(pg, "Add step")
    assert _walk(pg) == {"s": [{"l": "3-5"}]}
    assert _lit(pg)[0] == [3, 4, 5]                 # and up on the slide
    # Ctrl adds to the lines
    _lines(pg, 1, 1)
    _lines(pg, 7, 9, ctrl=True)
    _btn(pg, "Add step")
    assert _walk(pg)["s"][1] == {"l": "1, 7-9"}
    _lines(pg, 7, 8)
    _btn(pg, "Use for this step")
    assert _walk(pg)["s"] == [{"l": "3-5"}, {"l": "7-8"}]
    _btn(pg, "Output")
    _btn(pg, "All the code")
    assert _walk(pg)["s"][2:] == [{"o": 1}, {}]
    assert pg.evaluate("[...document.querySelectorAll('.cw-head')]"
                       ".map(h=>h.textContent)") == [
        "1Lines 3 to 5", "2Lines 7 to 8", "3Output", "4All the code"]
    # words, and lines typed
    pg.evaluate("document.querySelector('#cwpane .cw-row textarea').focus()")
    pg.keyboard.type("The function")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(500)
    assert _walk(pg)["s"][0] == {"l": "3-5", "t": "The function"}
    assert _lit(pg)[:2] == [[3, 4, 5], "The function"]
    pg.evaluate("""(e=>{e.focus();e.select()})(
      document.querySelectorAll('#cwpane .cw-row input')[1])""")
    pg.keyboard.type("9, 7")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert _walk(pg)["s"][1] == {"l": "7, 9"}
    _shot(pg, "walk-pane.png")
    # in another order, and one taken out; one step of Ctrl+Z each
    _btn(pg, "Later", 0)
    assert [x.get("l", "") for x in _walk(pg)["s"]] == ["7, 9", "3-5", "", ""]
    _btn(pg, "Earlier", 1)
    assert [x.get("l", "") for x in _walk(pg)["s"]] == ["3-5", "7, 9", "", ""]
    _btn(pg, "Delete", 3)
    assert len(_walk(pg)["s"]) == 3
    _undo(pg)
    assert len(_walk(pg)["s"]) == 4
    _undo(pg)
    assert [x.get("l", "") for x in _walk(pg)["s"]] == ["7, 9", "3-5", "", ""]
    # Preview goes through them on the slide and stops where it was
    _btn(pg, "Preview")
    assert _lit(pg)[0] == "all"
    seen = []
    for _ in range(14):
        pg.wait_for_timeout(500)
        now = _lit(pg)
        if not seen or seen[-1] != now:
            seen.append(now)
    assert [7, 9] in [s[0] for s in seen] and [3, 4, 5] in [s[0] for s in seen]
    assert any(s[0] == [] and s[2] for s in seen)          # the output's
    # closed, the code is at rest
    pg.click("#cwpane-close")
    pg.wait_for_timeout(400)
    assert _lit(pg)[0] == "all" and _lit(pg)[2]
    _pane(pg)
    _btn(pg, "Remove the walkthrough")
    assert _walk(pg) is None


def test_the_steps_follow_the_code_and_come_from_it(open_deck):
    pg = open_deck(_deck(_code(walk=json.loads(json.dumps(WALK)))))
    _pane(pg)
    at = pg.evaluate("""() => {const r=document.querySelector(
      '.annot-layer .cw-ln[data-ln="3"]').getBoundingClientRect();
      return [r.x+20,r.y+r.height/2]}""")
    pg.mouse.dblclick(*at)
    pg.wait_for_timeout(400)
    # (the point clicked is the line's own: the caret is on the third)
    assert pg.evaluate("""() => {const t=document.querySelector('.an-code-ta');
      return t.value.slice(0,t.selectionStart).split('\\n').length}""") == 3
    pg.evaluate("document.querySelector('.an-code-ta').setSelectionRange(0,0)")
    pg.keyboard.type("# one")
    pg.keyboard.press("Enter")
    pg.keyboard.type("# two")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    # while typing all of the code is there, undimmed
    assert pg.evaluate("document.querySelectorAll('.annot-layer .cw-ln')"
                       ".length") == 0
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert [x.get("l") for x in _walk(pg)["s"]] == ["5-7", "9-11", None]
    assert _lit(pg)[0] == [5, 6, 7]
    # highlighted in the code, then Add step: after the step that is up
    pg.mouse.dblclick(*at)
    pg.wait_for_timeout(300)
    pg.evaluate("""() => {const t=document.querySelector('.an-code-ta'),
      i=t.value.indexOf('column ='),j=t.value.indexOf('print(');
      t.focus();t.setSelectionRange(i,j+5)}""")
    r = pg.evaluate("""() => {const b=[...document.querySelectorAll(
      '#cwpane button')].find(b=>b.textContent.trim()==='Add step')
      .getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}""")
    pg.mouse.click(*r)
    pg.wait_for_timeout(600)
    assert [x.get("l") for x in _walk(pg)["s"]] == ["5-7", "9-12", "9-11", None]


NOTE = {"k": "text", "x": 66, "y": 40, "w": 28, "text": "A note", "size": 3,
        "anim": {"type": "fade", "order": 0}}


def _play(pg):
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1300)


def _key(pg, k="ArrowRight"):
    pg.keyboard.press(k)
    pg.wait_for_timeout(700)


def test_the_show_goes_through_them(open_deck):
    pg = open_deck(_deck(_code(walk=WALK, run=1,
                               out={"ok": 1, "t": "12.0\n"}), NOTE))
    _pane(pg)
    _play(pg)
    # the pane is the editor's: it does not lie over the show
    assert pg.evaluate("getComputedStyle(document.getElementById('cwpane'))"
                       ".display") == "none"
    assert _lit(pg) == ["all", "", False, 0]       # no output yet
    h = pg.evaluate("document.querySelector('.annot-layer .an-code')"
                    ".getBoundingClientRect().height")
    _key(pg)                                       # the note's own click
    assert _lit(pg)[0] == "all"
    el = pg.evaluate("window.__el=document.querySelector('.annot-layer "
                     ".an-code'),1")
    assert el
    _key(pg)
    assert _lit(pg)[:3] == [[3, 4, 5], "The function", False]
    # the light moves on the box that is there: the box is not drawn again,
    # and is no taller for the words
    assert pg.evaluate("window.__el===document.querySelector('.annot-layer "
                       ".an-code')&&window.__el.isConnected")
    assert abs(pg.evaluate("window.__el.getBoundingClientRect().height") - h
               ) < 1
    assert pg.evaluate("""() => {const o=n=>+getComputedStyle(
      window.__el.querySelector('.cw-ln[data-ln="'+n+'"]')).opacity;
      return [o(4),o(8)]}""") == [1, 0.28]
    _shot(pg, "walk-show.png")
    _key(pg)
    assert _lit(pg)[:3] == [[7, 8, 9], "", False]
    _key(pg)
    assert _lit(pg)[:3] == [[], "The mean is kept", True]
    # back again, and on to the next slide
    _key(pg, "ArrowLeft")
    assert _lit(pg)[:3] == [[7, 8, 9], "", False]
    _key(pg)
    _key(pg)
    assert "Next" in pg.evaluate("document.querySelector('.annot-layer')"
                                 ".textContent")


def test_the_first_step_lit_and_a_long_box(open_deck):
    pg = open_deck(_deck(
        _code(text=LONG, walk={"s": [{"l": "1-2"}, {"l": "28-29"},
                                     {"l": "16-17", "t": "Words"}],
                               "f": 1, "r": 8},
              anim={"type": "fade", "order": 0}), NOTE | {
                  "anim": {"type": "fade", "order": 1}}))
    tall = pg.evaluate("""() => {const e=document.querySelector(
      '.annot-layer .an-code'),s=e.querySelector('.an-code-src');
      return [s.getBoundingClientRect().height,
        e.querySelector('.an-code-pre').getBoundingClientRect().height]}""")
    # eight lines of thirty-six, in the editor as in the show
    assert tall[0] < tall[1] / 3
    _play(pg)
    assert pg.evaluate("document.querySelector('.annot-layer .an-code')"
                       ".classList.contains('an-prebuild')")
    _key(pg)                                       # arrives, lit
    assert _lit(pg)[:2] == [[1, 2], ""] and _lit(pg)[3] == 0
    _key(pg)
    lit, _, _, moved = _lit(pg)
    assert lit == [28, 29] and moved < -20
    # ...and what is lit is in what is shown, in the middle
    inside = """() => {const e=document.querySelector('.annot-layer .an-code'),
      w=e.querySelector('.an-code-src').getBoundingClientRect(),
      l=[...e.querySelectorAll('.cw-ln.lit')].map(x=>x.getBoundingClientRect());
      return [l[0].top-w.top,w.bottom-l[l.length-1].bottom]}"""
    up, down = pg.evaluate(inside)
    assert up > 0 and down > 0 and abs(up - down) < 60
    _key(pg)
    up, down = pg.evaluate(inside)
    assert _lit(pg)[:2] == [[16, 17], "Words"] and up > 0 and down > 0
    _key(pg)                                       # the note, after them
    assert _lit(pg)[0] == [16, 17]
    _key(pg)
    assert "Next" in pg.evaluate("document.querySelector('.annot-layer')"
                                 ".textContent")


def test_typing_in_a_short_box_shows_all_of_it(open_deck):
    pg = open_deck(_deck(_code(text=LONG, walk={"s": [{"l": "28-29"}],
                                                "r": 8})))
    r = pg.evaluate("""() => {const r=document.querySelector(
      '.annot-layer .cw-ln[data-ln="2"]').getBoundingClientRect();
      return [r.x+20,r.y+r.height/2]}""")
    pg.mouse.dblclick(*r)
    pg.wait_for_timeout(400)
    got = pg.evaluate("""() => {
      const e=document.querySelector('.annot-layer .an-code'),
        s=e.querySelector('.an-code-src'),t=e.querySelector('.an-code-ta');
      return [s.offsetHeight,t.offsetHeight,t.scrollHeight]}""")
    assert got[0] == got[1] and got[2] <= got[1] + 2
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelector('.annot-layer .an-code-src')"
                       ".offsetHeight") < got[0] / 3


def test_a_page_for_each_click_and_the_standalone_page(open_deck):
    pg = open_deck(_deck(_code(walk=WALK, run=1,
                               out={"ok": 1, "t": "12.0\n"}), NOTE))
    # a PDF of whole pages has the code whole
    whole = pg.evaluate("""() => {const r=window.SemDeckPrintRoot(),
      n=r&&r.querySelectorAll?r:document.getElementById('print-root');
      return [...n.querySelectorAll('.print-page .an-code')].map(e=>
        [e.classList.contains('cw-dim'),!!e.querySelector('.cw-t.on'),
         e.classList.contains('cw-no-out')])}""")
    assert whole == [[False, False, False]]
    # ...and one with a page a click, the steps and then the code whole
    steps = pg.evaluate("""() => {const r=window.SemDeckStepsRoot(),
      n=r&&r.querySelectorAll?r:document.getElementById('print-root');
      return [...n.querySelectorAll('.print-page')].map(p=>{
        const e=p.querySelector('.an-code');if(!e) return 'next';
        const t=e.querySelector('.cw-t.on');
        return [e.classList.contains('cw-dim')?[...e.querySelectorAll(
          '.cw-ln.lit')].map(l=>+l.dataset.ln):'all',t?t.textContent:'',
          !e.classList.contains('cw-no-out')]})}""")
    assert steps == [["all", "", False], ["all", "", False],
                     [[3, 4, 5], "The function", False],
                     [[7, 8, 9], "", False], [[], "The mean is kept", True],
                     ["all", "", True], "next"]
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = Path(os.environ.get("TMP", ".")) / "jv-walk-export.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1200)
    p2.click("#jv-present")
    p2.wait_for_selector("#jv-show")
    p2.wait_for_timeout(600)
    seen = []
    for _ in range(5):
        seen.append(_lit(p2, "#jv-show")[:3])
        p2.keyboard.press("ArrowRight")
        p2.wait_for_timeout(150)
        # the light is moving
        if len(seen) == 2:
            assert p2.evaluate("document.querySelector('#jv-show .an-code')"
                               ".getAnimations({subtree:true}).length") > 0
        p2.wait_for_timeout(700)
    assert seen == [["all", "", False], ["all", "", False],
                    [[3, 4, 5], "The function", False],
                    [[7, 8, 9], "", False], [[], "The mean is kept", True]]
    assert errs == []


def test_the_animation_pane_the_story_and_the_thumbnail(open_deck):
    pg = open_deck(_deck(_code(text=LONG, walk={**WALK, "r": 6}), NOTE))
    _select(pg)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]')"
                ".click()")
    pg.wait_for_timeout(500)
    # its door there, for code alone
    assert pg.evaluate("!document.getElementById('anim-walk').hidden")
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(700)
    words = pg.evaluate("document.getElementById('animpane').textContent")
    for w in ("Lines 3 to 5", "Lines 7 to 9", "Output"):
        assert w in words, words
    pg.evaluate("document.getElementById('anim-walk').click()")
    pg.wait_for_timeout(500)
    assert not pg.evaluate("document.getElementById('cwpane').hidden")
    _select(pg, 1)
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('anim-walk').hidden")
    assert "Select a code box" in pg.evaluate(
        "document.getElementById('cwpane').textContent")
    # a thumbnail is as short as the box
    mini = pg.evaluate("document.querySelector('.mini-code').textContent")
    assert "step_2" in mini and "step_9" not in mini
    pg.mouse.click(*pg.evaluate(
        "(r=>[r.x+r.width*.9,r.y+r.height*.9])(document.querySelector("
        "'.annot-layer').getBoundingClientRect())"))
    # the right-click menu
    r = pg.evaluate("(r=>[r.x+r.width*.7,r.y+20])(document.querySelector("
                    "'.annot-layer .an-code').getBoundingClientRect())")
    pg.mouse.click(*r)
    pg.wait_for_timeout(300)
    pg.mouse.click(*r, button="right")
    pg.wait_for_timeout(500)
    assert "Walkthrough" in pg.evaluate(
        "[...document.querySelectorAll('button')].filter(b=>b.offsetParent)"
        ".map(b=>b.textContent.trim())")


def test_a_pptx_has_a_box_a_step(open_deck):
    pg = open_deck(_deck(_code(walk=WALK, run=1,
                               out={"ok": 1, "t": "12.0\n"}), NOTE))
    data = base64.b64decode(pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "walk.pptx").write_bytes(data)
    x = zipfile.ZipFile(io.BytesIO(data)).read("ppt/slides/slide1.xml").decode()
    names = re.findall(r'<p:cNvPr id="(\d+)" name="(Python[^"]+)"', x)
    assert [n for _, n in names] == [
        "Python code, step 3 of 3", "Python code, step 2 of 3",
        "Python code, step 1 of 3", "Python code"]
    id3, id2, id1, rest = [i for i, _ in names]
    boxes = dict(re.findall(
        r'<p:cNvPr id="(\d+)" name="Python.*?(<p:txBody>.*?</p:txBody>)', x,
        re.S))
    # each has all of the code; the words and the output are their step's
    for i in (id1, id2, id3, rest):
        assert "np" in boxes[i] and "linspace" in boxes[i]
    assert "The function" in boxes[id1] and "The function" not in boxes[rest]
    assert "12.0" in boxes[id3] and "12.0" not in boxes[id2] + boxes[rest]
    # the same height, or their feet stand out under the one on top
    ext = re.findall(r'name="Python.*?<a:ext cx="\d+" cy="(\d+)"', x, re.S)
    assert len(ext) == 4 and len(set(ext)) == 1
    # the note's build, then a click a step: one comes, one goes
    order = re.findall(r'nodeType="(click|with)Effect".*?spid="(\d+)"', x)
    note = re.search(r'<p:cNvPr id="(\d+)" name="Text', x).group(1)
    assert order == [("click", note), ("click", id1), ("with", rest),
                     ("click", id2), ("with", id1), ("click", id3),
                     ("with", id2)]
    # a lit line keeps its colours, a dimmed one is mixed with the box's
    def colour(box, word):
        for run in re.findall(r"<a:r>.*?</a:r>", box):
            if f"<a:t>{word}" in run:
                return re.search(r'srgbClr val="(\w+)"', run).group(1)
        raise AssertionError(word)

    assert colour(boxes[id1], "def") == colour(boxes[rest], "def")
    assert colour(boxes[id2], "def") != colour(boxes[rest], "def")
    assert colour(boxes[id1], "for") == colour(boxes[id2], "def")
    assert colour(boxes[id2], "for") == colour(boxes[rest], "for")


def test_a_board_and_a_document_have_no_doors(open_deck):
    pg = open_deck(_deck(_code()))
    for door in ("pr-newstar", "pr-newlog"):
        pg.evaluate("d=>document.getElementById(d).click()", door)
        pg.wait_for_timeout(1800)
        pg.keyboard.press("Enter")      # the question a new file asks: Create
        pg.wait_for_timeout(250)
        for _ in range(3):
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
        assert pg.evaluate("""() => ['cb-walk','anim-walk'].every(i=>
          document.getElementById(i).offsetParent===null)""")
