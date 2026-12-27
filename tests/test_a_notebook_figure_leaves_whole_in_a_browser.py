"""A notebook figure's build step and flip reach the .pptx, in Chromium.

A placed notebook figure that fades in on the first click and is mirrored
left to right leaves as a picture with flipH="1" on its xfrm, and the
slide's timing names that picture, because the post-pass runs for it. The
arithmetic is pinned in test_a_notebook_figure_leaves_whole.py.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import re
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_a_theme_reaches_everything_in_a_browser import (  # noqa: F401
    NB,
    _open,
    _page,
    _pptx,
    browser,
)


def _project(root: Path) -> None:
    nb = root / NB.name
    nb.write_bytes(NB.read_bytes())
    stem = nb.stem
    deck = {"name": "fig", "slides": [{"layout": "blank", "sid": "a",
        "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "A figure",
             "size": 3},
            {"k": "cell", "x": 40, "y": 30, "w": 40, "h": 40,
             "ref": f"{stem}::clim_map", "part": "output",
             "anim": {"type": "fade", "order": 1}, "flipH": 1,
             "shadow": "soft"}]}]}
    fig = {"k": "cell", "y": 5, "w": 40, "h": 40,
           "ref": f"{stem}::clim_map", "part": "output"}
    crops = {"name": "crops", "slides": [{"layout": "blank", "sid": "a",
        "annots": [
            dict(fig, x=2, crop={"l": 10, "t": 20, "r": 30, "b": 0}),
            dict(fig, x=50, crop={"shape": "ellipse", "l": 0, "t": 0,
                                  "r": 0, "b": 0})]}]}
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck, crops]), "open": [str(nb)],
         "recent": [str(nb)]}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url, "tmp": tmp_path}
    finally:
        srv.shutdown()
        srv.server_close()


def test_a_figure_keeps_its_build_and_its_flip(app):
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "fig")
    # the figure is drawn as a picture on the canvas: the export lifts it
    pg.wait_for_function(
        "!!document.querySelector('.annot-layer .an-item[data-idx=\"1\"] "
        "img[src^=\"data:\"]')", timeout=20000)
    z = _pptx(ctx, pg)
    xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    pics = re.findall(r"<p:pic>.*?</p:pic>", xml, re.S)
    assert pics, xml[:2000]
    flipped = [p for p in pics if re.search(r'<a:xfrm[^>]*flipH="1"', p)]
    assert len(flipped) == 1, pics
    spid = re.search(r'<p:cNvPr id="(\d+)"', flipped[0]).group(1)
    timing = re.search(r"<p:timing>.*?</p:timing>", xml, re.S)
    assert timing, "the slide has no build"
    assert f'spid="{spid}"' in timing.group(0)
    # ...and its shadow, which rode on the same post-pass
    assert "<a:outerShdw " in flipped[0]
    assert not errs, errs
    ctx.close()


def test_a_cropped_figure_leaves_cropped(app):
    """What the crop shows on the slide is what the .pptx shows: the figure
    fills its box, and the crop is of that."""
    ctx, pg, errs = _page(app, "dark")
    _open(pg, "crops")
    pg.wait_for_function(
        "[0,1].every(i=>!!document.querySelector('.annot-layer "
        ".an-item[data-idx=\"'+i+'\"] img[src^=\"data:\"]'))",
        timeout=20000)
    nw, nh = pg.evaluate("(()=>{const m=document.querySelector('.annot-layer "
                         "img');return [m.naturalWidth,m.naturalHeight];})()")
    z = _pptx(ctx, pg)
    xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    w, h = map(int, re.search(r'sldSz cx="(\d+)" cy="(\d+)"', z.read(
        "ppt/presentation.xml").decode("utf-8")).groups())
    square, oval = re.findall(r"<p:pic>.*?</p:pic>", xml, re.S)
    at = [int(v) for v in re.search(
        r'<a:off x="(\d+)" y="(\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>',
        square).groups()]
    assert [round(at[0] / w * 100), round(at[1] / h * 100),
            round(at[2] / w * 100), round(at[3] / h * 100)] == [6, 13, 24, 32]
    # the box is narrower than the figure, whose sides run over its edges
    shown = (w / h) / (nw / nh)
    assert shown < 0.95
    side = (1 - shown) / 2

    def cut(pic):
        return [int(v) / 1000 for v in re.search(
            r'<a:srcRect l="(\d+)" t="(\d+)" r="(\d+)" b="(\d+)"/>',
            pic).groups()]
    assert cut(square) == pytest.approx(
        [100 * (side + 0.1 * shown), 20, 100 * (side + 0.3 * shown), 0],
        abs=0.1)
    assert cut(oval) == pytest.approx([100 * side, 0, 100 * side, 0], abs=0.1)
    assert 'prst="ellipse"' in oval
    assert not errs, errs
    ctx.close()
