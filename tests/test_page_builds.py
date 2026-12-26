"""What a built page is, once it exists. Covers the three page modes (static
export, the app shell, the client-side web build), what each one bakes in
versus defers, the multi-notebook bundle, and the behaviour the emitted page
performs on load -- reactivating the interactive outputs that were
neutralised at build time and drawing deferred plot specs.
"""

from __future__ import annotations

import json
import re
import tempfile
import zipfile
from pathlib import Path

from helpers import _demo_and_other
from junoview import assets
from junoview.notebook.loader import is_url, normalize_nb_url, stem_for
from junoview.render.page import render_page
from junoview.server.state import _list_dir
from junoview.server.vcs import _github_web_url
from junoview.web import build_web, web_parse


def test_multi_notebook_page_has_one_shell_per_notebook(nb):
    """multi-notebook page: two tabs, per-shell data, cross-notebook deck"""
    doc_a, doc_b = _demo_and_other(nb)
    page = render_page([doc_a, doc_b], app_cfg={
        "presentations": [{"name": "combo", "slides": [
            {"layout": "halves", "panes": ["demo::clim", "other::sst"]}]}],
    })
    assert page.count('class="shell nbshell"') == 2
    assert 'data-nb="demo"' in page and 'data-nb="other"' in page
    assert 'id="apptop"' in page and 'id="tabstrip"' in page
    assert '"mode": "static"' in page and "demo::clim" in page


def test_app_mode_page_carries_session_token_and_paths(nb):
    """app-mode page carries the session token and root for the GUI"""
    doc_a, _doc_b = _demo_and_other(nb)
    app_page = render_page([doc_a], mode="app", app_cfg={
        "token": "tok123", "root": "C:/proj", "paths": {"demo": "x.ipynb"},
        "recent": ["a.ipynb"],
    })
    assert '"mode": "app"' in app_page and "tok123" in app_page
    assert 'data-path="x.ipynb"' in app_page


def test_server_dir_listing_shape_and_stem_dedupe():
    """server helpers: directory listing shape + stem dedupe"""
    listing = _list_dir(str(Path(__file__).parent))
    assert {"dir", "parent", "dirs", "notebooks"} <= set(listing)
    assert stem_for(Path("a/nb.ipynb"), {"nb"}) == "nb-2"


def test_github_web_url_only_normalises_github_remotes():
    assert _github_web_url("git@github.com:alice/proj.git") \
        == "https://github.com/alice/proj"
    assert _github_web_url("https://github.com/alice/proj") \
        == "https://github.com/alice/proj"
    assert _github_web_url("https://gitlab.com/x/y") == ""


def test_github_urls_normalize_and_web_build_dedupes_stems(nb):
    """URLs: GitHub normalization + the client-side web build"""
    assert normalize_nb_url(
        "https://github.com/u/r/blob/main/d/nb.ipynb") \
        == "https://raw.githubusercontent.com/u/r/main/d/nb.ipynb"
    assert is_url("https://x/y.ipynb") and not is_url("C:/y.ipynb")
    shell = web_parse("demo.ipynb", json.dumps(nb), '["demo"]')
    assert 'data-nb="demo-2"' in shell


def _inline_runtime(idx: str) -> str:
    """The parsing bridge build_web writes into the page's <head>."""
    head = idx[:idx.index("</head>")]
    i = head.index("window.semPy=")
    start = head.rindex("<script>", 0, i) + len("<script>")
    return head[start:head.index("</script>", i)]


def test_build_web_emits_a_pyodide_bundle():
    """The static web build ships Pyodide and the renderer source.

    The renderer source is ``junoview.zip``, handed to Pyodide's
    ``unpackArchive``, which is still one HTTP request.
    """
    with tempfile.TemporaryDirectory() as td:
        build_web(Path(td))
        root = Path(__file__).resolve().parent.parent
        idx = (Path(td) / "index.html").read_text(encoding="utf-8")
        runtime = _inline_runtime(idx)
        worker = (Path(td) / "web-worker.js").read_text(encoding="utf-8")
        assert "pyodide" in worker and "sem:pyready" in runtime
        # the bridge is inside the page: as its own file it would be a
        # parser-blocking request in <head>
        assert 'src="web-runtime.js"' not in idx
        assert not (Path(td) / "web-runtime.js").exists()
        # the bridge is installed before app.js runs -- app.js is a
        # content-hashed file beside the page now (render/static.py)
        app_js = re.search(r'<script src="(app\.[0-9a-f]{16}\.js)"', idx)
        assert app_js, "index.html does not load app.js"
        assert idx.index("window.semPy=") < app_js.start()
        assert "window.SemApp" in (Path(td) / app_js.group(1)).read_text(
            encoding="utf-8")
        assert 'id="deck"' in idx
        assert "document.write" not in runtime
        archive = Path(td) / "junoview.zip"
        assert archive.exists()
        with zipfile.ZipFile(archive) as bundled:
            for name in ("LICENSE", "NOTICE"):
                assert bundled.read(name).decode() == (root / name).read_text(
                    encoding="utf-8")
        for name in ("LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.html"):
            assert (Path(td) / name).is_file()
        notices = (Path(td) / "THIRD_PARTY_NOTICES.html").read_text(
            encoding="utf-8")
        assert "Pyodide 0.26.4" in notices
        assert "MathJax 3" in notices
        assert "Plotly.js 2.35.2" in notices
        assert 'href="https://junoview.com/THIRD_PARTY_NOTICES.html"' in idx


def test_client_reactivates_outputs_and_draws_plotly_specs(out):
    """The client re-activates neutralised scripts + draws plotly specs."""
    assert "function activateOutputs" in out and "window.SemActivate" in out
    assert 'text/plotline-embed' in out and "cdn.plot.ly" in out
    assert ".ckf-dot.ot-sw-numeric" in out \
        and ".ckf-dot.ot-sw-dataframe" in out


def test_build_web_emits_the_offline_installable_app():
    """The web build is a PWA: one visit, then it works with no internet.

    ``build_web`` writes a service worker (version-stamped with the package
    hash so a new build retires the old cache, and deterministic so an
    unchanged build produces no diff), a manifest and an icon. The offline
    cache is filled after the parsing worker's critical downloads, and its
    heavy half is requested by the page once Python is up. The complete
    offline asset set is kept, with Plotly cached the first time a page
    uses it.
    """
    with tempfile.TemporaryDirectory() as td:
        build_web(Path(td))
        sw = (Path(td) / "sw.js").read_text(encoding="utf-8")
        assert "__JV_VERSION__" not in sw, "version token never replaced"
        assert "junoview.zip" in sw and "pyodide" in sw
        assert "LICENSE" in sw and "NOTICE" in sw
        assert "THIRD_PARTY_NOTICES.html" in sw
        # The parser and offline cache must use the same Python runtime.
        idx = (Path(td) / "index.html").read_text(encoding="utf-8")
        runtime = _inline_runtime(idx)
        worker = (Path(td) / "web-worker.js").read_text(encoding="utf-8")
        pin = "pyodide/v0.26.4/full/"
        assert pin in sw and pin in worker
        assert "serviceWorker" in runtime and "manifest.webmanifest" in idx
        assert "beforeinstallprompt" in runtime
        # the page carries its bridge inline, so the worker caches the
        # page ('./') and the parser's script -- not a third copy
        core = sw[sw.index("var CORE = ["):]
        core = core[:core.index("];")]
        assert "'web-worker.js'" in core and "web-runtime.js" not in core
        # a newer build announces itself: the first visit after a deploy
        # boots the previous build from the worker's cache while the new
        # worker takes over, so the loader shows a Reload button and stamps
        # the build so a screenshot can name it
        version = sw.split("var VERSION = '")[1].split("'")[0]
        assert len(version) == 12
        assert "__JV_VERSION__" not in idx
        assert f'<meta name="junoview-build" content="{version}">' in idx
        assert f"window.__jvBuild='{version}';" in runtime
        assert "addEventListener('controllerchange'" in runtime
        assert "if(!hadWorker){hadWorker=true;return;}" in runtime
        assert "window.__jvUpdateBar=function(says){" in runtime
        assert "bar.id='jv-newbuild';" in runtime
        # ...and app boot shows an update that arrived before the body
        from junoview import assets
        assert ("if(window.__jvNewBuild&&window.__jvUpdateBar) "
                "window.__jvUpdateBar();") in assets.app_js()
        man = json.loads((Path(td) / "manifest.webmanifest")
                         .read_text(encoding="utf-8"))
        assert man["display"] == "standalone"
        assert man["icons"][0]["src"] == "icon.svg"
        assert (Path(td) / "icon.svg").read_text(
            encoding="utf-8").startswith("<svg")
        # determinism, same rule as the zip: rebuild -> identical worker
        with tempfile.TemporaryDirectory() as td2:
            build_web(Path(td2))
            assert (Path(td2) / "sw.js").read_text(encoding="utf-8") == sw
            for name in ("index.html", "web-worker.js",
                         "junoview.zip", "LICENSE", "NOTICE",
                         "THIRD_PARTY_NOTICES.html"):
                assert (Path(td2) / name).read_bytes() == \
                    (Path(td) / name).read_bytes()


def test_a_shared_link_shows_a_picture():
    """Reddit, Slack, X and LinkedIn draw a shared link from og:image, so
    the page needs one. The card is copied beside the page from the repo
    root and is not in junoview.zip, which every visitor downloads to run
    Python.
    """
    root = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory() as td:
        build_web(Path(td))
        idx = (Path(td) / "index.html").read_text(encoding="utf-8")
        card = (Path(td) / "social-card.png").read_bytes()
        with zipfile.ZipFile(Path(td) / "junoview.zip") as bundled:
            zipped = bundled.namelist()
    assert ('<meta property="og:image" '
            'content="https://junoview.com/social-card.png">') in idx
    assert '<meta name="twitter:card" content="summary_large_image">' in idx
    assert card == (root / "social-card.png").read_bytes()
    # the size the page declares is the size of the picture
    assert card[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = (int.from_bytes(card[16:20], "big"),
                     int.from_bytes(card[20:24], "big"))
    assert f'<meta property="og:image:width" content="{width}">' in idx
    assert f'<meta property="og:image:height" content="{height}">' in idx
    assert not [n for n in zipped if n.endswith(".png")]


def test_a_failed_silent_restore_never_forgets_the_notebook():
    """Opening the app offline must not erase the remembered session.

    The web build silently restores the last session's URL notebooks on
    boot. A fetch that never reached a server rejects with no ``status``;
    only the server saying the file is not there (404/410) may retire a
    URL.
    """
    js = render_page([], mode="web")
    assert "if(e&&(e.status===404||e.status===410)) webUnnote(url);" in js
    assert "else noteRestoreMiss();" in js
    # the status has to be on the error for that test to ever be true
    assert "he.status=r.status;throw he;" in js
    # and a kept-but-unreachable notebook says so, rather than vanishing
    assert "could not reopen" in js and "kept for later" in js


def test_no_session_restore_waits_on_pyready():
    """There is no session restore left to lose a race.

    The loader writes the whole app page with ``document.write()``, which
    wipes the document and every listener on it, then fires
    ``sem:pyready`` at once. A restore that only listened for the event
    would never run, so none is left.
    """
    js = render_page([], mode="web")
    assert "restoreWebSession" not in js


def test_the_worker_never_serves_a_stale_notebook():
    """Notebooks are data, not app shell.

    A notebook served from our own origin is same-origin and would be
    cached like a stylesheet -- re-run it, reopen it, and you would get
    yesterday's figures. It may only ever come from the cache as an
    offline fallback.
    """
    sw = assets.sw_js()
    assert "DATA_RE" in sw and r"\.(ipynb|junoview)(\.html)?$" in sw
    assert "return fetch(req).catch(function(){" in sw


def test_the_manifest_reaches_the_APP_page_not_just_the_loader():
    """The running app must declare the manifest, or it is not installable.

    The loader hands over with ``document.write()``, which replaces the
    document and takes its ``<link rel="manifest">`` with it, so the app
    page declares the manifest itself.

    Static exports and the local app server ship no manifest file, so they
    must not reference one.
    """
    web = render_page([], mode="web")
    assert '<link rel="manifest" href="manifest.webmanifest">' in web
    # the site's own ink, as its Home is painted
    assert '<meta name="theme-color" content="#15130f">' in web
    for other in (render_page([], mode="static"), render_page([], mode="app")):
        assert "manifest.webmanifest" not in other
