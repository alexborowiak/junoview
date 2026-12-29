# ruff: noqa: F811
"""Code walkthrough follow-ups, driven in a browser.

* A walkthrough's .pptx opened again comes back as the code box with its
  steps (and any code box of ours comes back a code box, with its source,
  colours and output).
* At 1300 px, a code box that can run has Walkthrough as a tile beside Run
  as animation, not under More on the Code tab (also at 1280).
* At 1200 px a logbook's Insert tab folds Links first, keeping the Text
  group for the Diagram tile.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import zipfile

import pytest

from app_browser_helpers import app, chromium, pptx_of

CODE = {"k": "code", "x": 10, "y": 10, "w": 50, "lang": "python",
        "cth": "monokai", "run": 1, "name": "Loop",
        "text": "for i in range(3):\n    print(i)\ntotal = 3\n",
        "out": {"ok": True, "t": "0\n1\n2\n"},
        "walk": {"s": [{"l": "1", "t": "The loop"}, {"l": "2"},
                       {"o": 1, "t": "What it prints"}]}}
PLAIN = {"k": "code", "x": 10, "y": 60, "w": 40, "lang": "r",
         "text": "x <- c(1, 2)\nmean(x)\n"}
TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
                                    "annots": [CODE, PLAIN]}]}
LOG = {"name": "lb", "kind": "logbook",
       "flow": {"k": "text", "text": "x", "html": "<p>Words here.</p>"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6}]}]}
FOLDED = """sel=>{const g=document.querySelector(sel);
  return !!g&&g.classList.contains('rbn-folded');}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _rezip(z):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as w:
        for n in z.namelist():
            w.writestr(z.getinfo(n), z.read(n))
    return out.getvalue()


def test_a_walkthrough_comes_back_from_its_pptx(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        z = pptx_of(pg)
        xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
        # in PowerPoint: the code at rest and a box a step, as before
        assert xml.count("<jv:code ") == 5 and xml.count('step="1"') == 3
        n = pg.evaluate("""async b=>{const s=atob(b),u=new Uint8Array(s.length);
          for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
          const n=await window.SemDeckImportPptxFiles([new File([u],
            'back.pptx')]);await new Promise(r=>setTimeout(r,1200));
          return n;}""", base64.b64encode(_rezip(z)).decode())
        assert n == 1
        got = pg.evaluate("SemApp.deckPres().slides[0].annots")
        codes = [a for a in got if a["k"] == "code"]
        assert len(got) == 2 and len(codes) == 2, [a["k"] for a in got]
        a, b = codes
        for k in ("text", "lang", "cth", "walk"):
            assert a[k] == CODE[k], k
        assert a.get("run") == 1 and a["out"]["t"] == CODE["out"]["t"]
        assert "anim" not in a and "out" in a and isinstance(a["out"], dict)
        assert b["text"] == PLAIN["text"] and b["lang"] == "r"
        # and it plays as it did: three clicks
        pg.wait_for_timeout(500)
        assert pg.evaluate("document.querySelectorAll('.annot-layer .an-code')"
                           ".length") == 2


@pytest.mark.parametrize("width", [1320, 1300, 1280])
def test_walkthrough_is_on_the_code_tab_at_the_owners_size(browser, tmp_path,
                                                           width):
    with app(browser, tmp_path, [TALK], width=width) as pg:
        xy = pg.evaluate("""()=>{const r=document.querySelector(
          '.annot-layer [data-idx="0"]').getBoundingClientRect();
          return [r.x+30,r.y+12];}""")
        pg.mouse.click(*xy)
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=code]')"
                    ".click()")
        pg.wait_for_timeout(800)
        assert pg.evaluate("!!document.getElementById('cb-walk')"
                           ".offsetParent")
        # and Sliders beside it
        assert pg.evaluate("!!document.getElementById('cb-sliders')"
                           ".offsetParent")
        assert not pg.evaluate(FOLDED, ".rbn-cb-run")
        assert pg.evaluate("document.querySelector('.rbn-cb-run>.rbn-lab')"
                           ".textContent") == "Run"
        # (a row whose last group ends a part of a pixel past the bar
        # counts as a whole pixel wider, and is one that fits: the fitter's
        # own rule, ribbonFitDecide)
        assert pg.evaluate("""()=>{const r=document.getElementById(
          'edit-tools');return r.scrollWidth<=r.clientWidth+1;}""")
        pg.screenshot(path=str(tmp_path / f"code-{width}.png"))
        pg.evaluate("document.getElementById('cb-walk').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate("!document.getElementById('cwpane').hidden")


def test_code_that_does_not_run_has_its_walkthrough_under_animation(
        browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        xy = pg.evaluate("""()=>{const r=document.querySelector(
          '.annot-layer [data-idx="1"]').getBoundingClientRect();
          return [r.x+30,r.y+10];}""")
        pg.mouse.click(*xy)
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=code]')"
                    ".click()")
        pg.wait_for_timeout(800)
        assert pg.evaluate("document.querySelector('.rbn-cb-run>.rbn-lab')"
                           ".textContent") == "Animation"
        assert pg.evaluate("!!document.getElementById('cb-walk')"
                           ".offsetParent")
        assert not pg.evaluate("!!document.getElementById('cb-run')"
                               ".offsetParent")


@pytest.mark.parametrize("width", [1300, 1200])
def test_a_logbooks_insert_keeps_its_text_group(browser, tmp_path, width):
    with app(browser, tmp_path, [LOG], name="lb", width=width) as pg:
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=images]')"
                    ".click()")
        pg.wait_for_timeout(800)
        assert not pg.evaluate(FOLDED, ".rbn-lbins")
        assert pg.evaluate("!!document.getElementById('dc-diagram')"
                           ".offsetParent")
        assert pg.evaluate(FOLDED, ".rbn-links") == (width < 1300)
        pg.screenshot(path=str(tmp_path / f"lb-{width}.png"))
