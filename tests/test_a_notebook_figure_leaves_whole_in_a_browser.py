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
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck]), "open": [str(nb)],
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
