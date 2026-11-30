"""Junoview Desktop has a Windows installer, and the web version's Servers
page links to it on Windows (elsewhere it says the desktop app is Windows
only for now).

The installer is built by windows/build.py (it needs PyInstaller, so the
suite does not build it); what is pinned here is that its parts agree.
"""

from __future__ import annotations

from pathlib import Path

from junoview import assets
from test_files_pane import lift_fn

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / "windows"


def test_the_servers_page_links_windows_to_the_installer():
    draw = lift_fn(assets.app_js(), "svLocalDraw")
    assert "/Windows/.test(navigator.userAgent)" in draw
    assert "'https://junoview.com/download/JunoviewSetup.exe'" in draw
    # not PyPI elsewhere: its only release, 0.1.0, has no live server,
    # repositories or groups, so the page states the truth
    assert "pypi.org" not in draw
    assert "'Desktop app: Windows only for now.'" in draw
    # unsigned, so Windows warns first, and the page says what to press
    assert "More info, then Run anyway" in draw
    # how to get an online server is the Servers page's Get a permanent
    # server, not a card saying the server cannot be downloaded, nor
    # "junoview --live-server" or a file in a private repository
    page = assets.page_template()
    assert "sv-how" not in page
    assert "not available to download yet" not in page
    guide = lift_fn(assets.app_js(), "svGuideDraw")
    assert "--live-server" not in guide and "LIVE-SERVER.md" not in guide
    for need in ("HTTPS", "a disk at /data", "a university server"):
        assert need in guide, need


def test_the_build_puts_the_installer_where_the_link_points():
    build = (WIN / "build.py").read_text(encoding="utf-8")
    assert 'ROOT / "docs" / "download" / "JunoviewSetup.exe"' in build
    # the setup program finds the two files the build adds beside it
    assert "'app.zip'};." in build and "'version.txt'};." in build
    setup = (WIN / "junoview_setup.py").read_text(encoding="utf-8")
    assert 'bundled("app.zip")' in setup and 'bundled("version.txt")' in setup
    assert (WIN / "junoview.ico").stat().st_size > 1000


def _build():
    """windows/build.py as a module (it needs PyInstaller only to build)"""
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("jv_windows_build",
                                                  WIN / "build.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path[:] = path          # it puts src/ on its own path
    return mod


def test_the_build_stops_on_an_app_without_the_packages_files(tmp_path):
    """The first installer went out with the program and none of its
    stylesheets, scripts or templates. --collect-data skips, with a
    warning, a package the build's own Python cannot import, and a build
    does not start what it builds: the app started and drew no page."""
    import shutil

    import pytest

    text = (WIN / "build.py").read_text(encoding="utf-8")
    # the package where --collect-data can find it, and the app checked
    # before it is zipped into the setup program
    assert "sys.path.insert(0, str(SRC))" in text
    assert text.index("check_app(app)") < text.index(
        'zipfile.ZipFile(WORK / "app.zip"')
    build = _build()
    data = build.package_data()
    for need in ("assets/css/core.css", "assets/html/page.html",
                 "assets/js/app.js", "assets/js/deck/00-page.js"):
        assert need in data, need
    assert not [n for n in data if n.endswith(".py") or "__pycache__" in n]
    # an app with none of them, as that one was
    app = tmp_path / "Junoview"
    (app / "_internal").mkdir(parents=True)
    with pytest.raises(SystemExit) as stop:
        build.check_app(app)
    assert f"without {len(data)} of the package's files" in str(stop.value)
    # all of them, each as it is in src/: built
    shutil.copytree(ROOT / "src" / "junoview",
                    app / "_internal" / "junoview",
                    ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    build.check_app(app)
    # ...and one that is not
    one = app / "_internal" / "junoview" / "assets" / "css" / "core.css"
    one.write_bytes(one.read_bytes() + b" ")
    with pytest.raises(SystemExit) as stop:
        build.check_app(app)
    assert "without 1 of" in str(stop.value)
    assert "assets/css/core.css" in str(stop.value)


def test_installed_it_always_starts_the_app():
    desk = (WIN / "junoview_desktop.py").read_text(encoding="utf-8")
    assert 'main(["--app", *argv])' in desk
    assert 'main(["--app", "--root", str(documents())])' in desk


def _smoke():
    import importlib.util

    spec = importlib.util.spec_from_file_location("jv_windows_smoke",
                                                  WIN / "smoke.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _free_port() -> int:
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_the_app_is_started_and_asked_for_its_page(monkeypatch):
    """What a build never does. Run here on the desktop app's own entry
    from source, as the installer's workflow runs it on the app the setup
    program has put in place."""
    import os
    import sys

    import pytest

    smoke = _smoke()
    monkeypatch.setenv("PYTHONPATH", str(ROOT / "src") + os.pathsep
                       + os.environ.get("PYTHONPATH", ""))
    said = smoke.check([sys.executable, "-u",
                        str(WIN / "junoview_desktop.py")], port=_free_port())
    assert said.startswith("page ") and " editor " in said
    # a program that gives no address is said to have given none
    monkeypatch.setattr(smoke, "START", 5)
    with pytest.raises(SystemExit) as stop:
        smoke.check([sys.executable, "-c", "print('no app here')", "--"],
                    port=_free_port())
    assert "printed no address" in str(stop.value)
    assert "no app here" in str(stop.value)


def test_the_workflow_builds_installs_and_starts():
    flow = (ROOT / ".github" / "workflows" / "windows-installer.yml"
            ).read_text(encoding="utf-8")
    assert "runs-on: windows-latest" in flow
    # when the installer's own files change, and from the Actions tab
    assert '- "windows/**"' in flow and "workflow_dispatch:" in flow
    build = flow.index("python windows/build.py")
    install = flow.index('-ArgumentList "--quiet"')
    start = flow.index("python windows/smoke.py "
                       '"$env:LOCALAPPDATA\\Programs\\Junoview\\Junoview.exe"')
    assert build < install < start
    # the setup program takes --quiet, and puts the app where that says
    setup = (WIN / "junoview_setup.py").read_text(encoding="utf-8")
    assert 'quiet = "--quiet" in argv' in setup
    assert '/ "Programs" / "Junoview"' in setup
