"""The Move transition on a placed figure, driven in Chromium with motion on
against the real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
stand-in runs with reduced motion off, so ``motionOK()`` is true and the
transition really plays (headless Edge reports ``reduce``). The text pins run
in the ordinary suite (test_slide_sections.py).

Every deck is two slides with the same placed figure (same ``oid``, a stored
box 60% of the page tall), the second slide on Move, presented with the
Present button and stepped with ArrowRight, and every frame of the transition
sampled, in the layer's own coordinates.

1. The figure is aspect-fitted a frame or two after it is drawn, so the flip
   must measure the box it settles at: an unchanged figure stays put at every
   frame.
2. A real move starts at the old place, ends at the new one, never
   overshoots, and the card body stays exactly in its frame.
3. A text-size change animates: the body's zoom passes through values
   between the two.
4. A crop change animates its clip-path.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.loader import load_doc
from junoview.notebook.presentations import as_presentations
from junoview.render.page import deck_payload
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def _project(root: Path) -> None:
    nb = root / NB.name
    nb.write_bytes(NB.read_bytes())
    items = json.loads(deck_payload(load_doc(nb)))["items"]
    figs = [it["anchor"] for it in items if it.get("kind") == "figure"]
    ref = f"{nb.stem}::{figs[0]}"

    def cell(**kw):
        return {"k": "cell", "oid": "c1", "x": 6, "y": 20, "w": 50,
                "h": 60, "ref": ref, **kw}

    def deck(name, second):
        return {"name": name, "slides": [
            {"layout": "blank", "annots": [cell()]},
            {"layout": "blank", "trans": "move", "annots": [second]}]}

    decks = as_presentations([
        deck("same", cell()),
        deck("move", cell(x=40, y=10, w=40, h=40)),
        deck("zoom", cell(ts=2)),
        deck("crop", cell(crop={"t": 20, "r": 20, "b": 20, "l": 20}))])
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [str(nb)], "recent": [str(nb)]},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def app(browser, tmp_path):
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url}
    finally:
        srv.shutdown()
        srv.server_close()


# every frame: which slide is up, the figure's frame, its body, the
# body's zoom and clip-path
_SAMPLER = """(()=>{window.__fr=[];let n=0;const seen=new Set();
  (function s(){
    const sl=document.querySelector('#deck-stage .slide');
    if(sl&&!seen.has(sl)){seen.add(sl);sl.__id=seen.size;}
    const ly=document.querySelector('#deck-stage .annot-layer');
    const it=ly&&ly.querySelector('.an-item');
    const bd=it&&it.querySelector('.cardbody');
    const r=it&&it.getBoundingClientRect(),b=bd&&bd.getBoundingClientRect();
    const o=ly&&ly.getBoundingClientRect();
    // relative to the layer: the slide itself settles 8 px into place as
    // it arrives, and that is not the figure's move
    const q=x=>x&&[x.x-o.x,x.y-o.y,x.width,x.height];
    window.__fr.push({id:sl&&sl.__id,item:q(r),body:q(b),
      zoom:bd?parseFloat(getComputedStyle(bd).zoom):null,
      clip:bd?getComputedStyle(bd).clipPath:null});
    if(++n<90) requestAnimationFrame(s);})();})()"""


def _play(app, deck):
    ctx = app["b"].new_context(viewport={"width": 1366, "height": 700})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    pg.wait_for_selector(".nbshell .card")
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_timeout(600)
    pg.evaluate(f"SemApp.deckChoose('{deck}')")
    pg.wait_for_timeout(900)
    assert pg.evaluate("!matchMedia('(prefers-reduced-motion: reduce)')"
                       ".matches"), "motion is off here: nothing would play"
    pg.evaluate("document.querySelector('#dc-play').click()")
    pg.wait_for_timeout(1200)
    pg.evaluate(_SAMPLER)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1700)
    frames = pg.evaluate("window.__fr")
    assert errs == [], errs
    ctx.close()
    first = [f for f in frames if f["id"] == 1 and f["item"]]
    after = [f for f in frames if f["id"] == 2 and f["item"]]
    assert first and after, "the transition never ran"
    return first[-1], after


def _near(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b, strict=True))


def test_an_unchanged_figure_stays_put_through_a_move(app):
    old, frames = _play(app, "same")
    final = frames[-1]["item"]
    assert _near(old["item"], final, 2), (old["item"], final)
    for f in frames:
        # the settled box at every frame: no squash from the stored 420 px
        assert _near(f["item"], final, 2.5), (f["item"], final)
        # and the body is the frame, never moved or scaled inside it
        assert _near(f["body"], f["item"], 2.5), (f["body"], f["item"])


def test_a_real_move_runs_from_the_old_place_to_the_new_one(app):
    old, frames = _play(app, "move")
    final = frames[-1]["item"]
    assert not _near(old["item"], final, 20)       # it really moved
    # it starts where it was...
    assert _near(frames[0]["item"][:2], old["item"][:2], 6), (
        frames[0]["item"], old["item"])
    # ...arrives where it is going, without overshooting on the way
    xs = [f["item"][0] for f in frames]
    lo, hi = sorted((old["item"][0], final[0]))
    assert all(lo - 3 <= x <= hi + 3 for x in xs), xs
    assert any(lo + 20 < x < hi - 20 for x in xs), "never in between"
    # the body rides in its frame the whole way
    for f in frames:
        assert _near(f["body"], f["item"], 2.5), (f["body"], f["item"])


def test_a_text_size_change_animates(app):
    old, frames = _play(app, "zoom")
    z0, z1 = old["zoom"], frames[-1]["zoom"]
    assert z1 == pytest.approx(2 * z0, rel=0.02)
    mid = [f["zoom"] for f in frames if z0 * 1.1 < f["zoom"] < z1 * 0.9]
    assert len(mid) >= 3, [f["zoom"] for f in frames]
    # still in its frame at every step
    for f in frames:
        assert _near(f["body"], f["item"], 2.5), (f["body"], f["item"])


def test_a_crop_change_animates_its_clip_path(app):
    old, frames = _play(app, "crop")
    assert old["clip"] in ("none", "")
    assert frames[-1]["clip"] not in ("none", "")
    seen = {f["clip"] for f in frames}
    assert len(seen) >= 4, seen          # more than the two ends
