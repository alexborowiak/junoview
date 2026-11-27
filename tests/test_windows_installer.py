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


def test_installed_it_always_starts_the_app():
    desk = (WIN / "junoview_desktop.py").read_text(encoding="utf-8")
    assert 'main(["--app", *argv])' in desk
    assert 'main(["--app", "--root", str(documents())])' in desk
