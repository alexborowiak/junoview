"""The deck's look as a matplotlib style and a Plotly template.

The deck's fonts and colours can be exported as a matplotlib style or a
Plotly template, from a button on the consistency check. The files are
read back by matplotlib itself (and by Plotly, where it is installed), so
a line either library would refuse fails here.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    deck,
    import_library,
    launch,
    library_file,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LOOK = deck("Look talk", 1)
LOOK["tokens"] = {"c": {"page": "#fdf6e3", "ink": "#222222",
                        "accent": "#cc3300", "warm": "#ffaa00"}}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[LOOK])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1300, "height": 760})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    import_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def test_the_deck_look_as_matplotlib_and_plotly(page, tmp_path):
    pg = page
    pg.evaluate("SemApp.deckChoose('Look talk')")
    time.sleep(1.2)
    out = pg.evaluate("SemDeckFigStyle()")
    mpl = out["mpl"]
    assert 'plt.style.use("Look talk.mplstyle")' in mpl
    assert "figure.facecolor: fdf6e3" in mpl
    assert "text.color: 222222" in mpl
    # the series colours the deck's charts wear, its accent first
    assert "axes.prop_cycle: cycler('color', ['cc3300', 'ffaa00'" in mpl
    # matplotlib reads it as a style
    mpl_mod = pytest.importorskip("matplotlib")
    f = tmp_path / "look.mplstyle"
    f.write_text(mpl, encoding="utf-8")
    rc = mpl_mod.rc_params_from_file(str(f), use_default_template=False)
    assert mpl_mod.colors.to_hex(rc["figure.facecolor"]) == "#fdf6e3"
    cyc = [c["color"] for c in rc["axes.prop_cycle"]]
    assert mpl_mod.colors.to_hex(cyc[0]) == "#cc3300", cyc
    # the buttons are on Check consistency's own view
    assert pg.evaluate("""()=>['std-ov-mpl','std-ov-plotly'].every(
      i=>document.getElementById(i))""")
    tpl = json.loads(out["plotly"])
    assert tpl["layout"]["paper_bgcolor"] == "#fdf6e3"
    assert tpl["layout"]["colorway"][:2] == ["#cc3300", "#ffaa00"]
    try:
        import plotly.graph_objects as go  # type: ignore
    except ImportError:
        return
    go.layout.Template(tpl)
