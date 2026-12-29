"""A permanent live server for anyone: the ready-made image, the workflow
that builds it, the Railway settings, and the Servers page's Get a
permanent server.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from helpers_js import ASSETS, lift_fn

ROOT = Path(__file__).resolve().parent.parent
DOCKERFILE = (ROOT / "deploy" / "live" / "Dockerfile").read_text("utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "live-image.yml").read_text(
    "utf-8")
RAILWAY = (ROOT / "deploy" / "live" / "RAILWAY.md").read_text("utf-8")
APP_JS = (ASSETS / "js" / "app.js").read_text(encoding="utf-8")
IMAGE = "ghcr.io/alexborowiak/junoview-live"


def _instructions(text: str) -> list[str]:
    return [ln.split()[0] for ln in text.splitlines()
            if ln.strip() and not ln.startswith((" ", "#"))]


def test_the_image_runs_on_a_host_that_brings_its_own_volume():
    ins = _instructions(DOCKERFILE)
    # Railway refuses an image whose Dockerfile names a volume
    assert "VOLUME" not in ins
    assert "ENV JUNOVIEW_LIVE_DATA=/data" in DOCKERFILE
    assert ('CMD ["junoview", "--live-server", "--host", "0.0.0.0", '
            '"--trust-proxy"]') in DOCKERFILE
    # the licence travels with the program
    assert "COPY pyproject.toml README.md LICENSE NOTICE ./" in DOCKERFILE


def test_the_workflow_builds_the_image_everyone_runs():
    assert "file: deploy/live/Dockerfile" in WORKFLOW
    assert f"{IMAGE}:latest" in WORKFLOW
    assert "packages: write" in WORKFLOW
    # built when asked, never on a push: every push would spend the
    # private repository's monthly Actions minutes
    triggers = WORKFLOW.split("\non:", 1)[1].split("\npermissions:", 1)[0]
    assert "workflow_dispatch:" in triggers
    assert "push:" not in triggers and "pull_request" not in triggers


def test_ci_runs_one_linux_job_per_push():
    """CI runs one Linux job per push.

    The full six-job matrix would use up a month's Actions minutes. A push
    runs one Linux job, docs/ alone runs nothing, and the full matrix is
    the Run workflow button's "everywhere"."""
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text("utf-8")
    assert 'paths-ignore:\n      - "docs/**"' in ci
    assert "cancel-in-progress: true" in ci
    assert "workflow_dispatch:" in ci and "everywhere:" in ci
    assert "|| '[\"ubuntu-latest\"]'" in ci
    assert "|| '[\"3.13\"]'" in ci
    assert "os: [ubuntu-latest, windows-latest, macos-latest]" not in ci


def test_the_railway_settings_are_the_servers_own():
    # the two variables the server reads (cli.py), and the volume
    cli = (ROOT / "src" / "junoview" / "cli.py").read_text("utf-8")
    for var in ("JUNOVIEW_PUBLIC_URL", "JUNOVIEW_LIVE_HOST_KEY"):
        assert var in RAILWAY
    assert 'env.get("JUNOVIEW_PUBLIC_URL"' in cli
    assert "${{secret(32)}}" in RAILWAY
    assert "https://${{RAILWAY_PUBLIC_DOMAIN}}" in RAILWAY
    assert "mount path `/data`" in RAILWAY
    assert f"{IMAGE}:latest" in RAILWAY


def test_the_servers_page_offers_a_permanent_server():
    m = re.search(r"var SV_IMAGE='([^']+)';", APP_JS)
    assert m and m.group(1) == f"{IMAGE}:latest"
    assert re.search(r"var SV_RAILWAY='[^']*';", APP_JS)
    draw = lift_fn(APP_JS, "svOnlineDraw")
    assert "'Get a permanent server'" in draw and "svGuideDraw(B)" in draw
    guide = lift_fn(APP_JS, "svGuideDraw")
    # one button when the template is set, the settings by hand until then
    assert "'Deploy on Railway'" in guide and "if(SV_RAILWAY)" in guide
    assert "code('/data')" in guide
    assert "https://${{RAILWAY_PUBLIC_DOMAIN}}" in guide
    # by hand: a host key made here, both variables in one copy for
    # Railway's Raw Editor, and Railway's own menu names
    assert "svGuideKey()" in guide and "Raw Editor" in guide
    assert "JUNOVIEW_LIVE_HOST_KEY='+key" in guide
    assert "Generate Domain" in guide and "Volume" in guide
    # Railway holds the variables until Deploy is pressed: without it the
    # server has a key of its own, and the one filled in is refused
    assert guide.index("Raw Editor") < guide.index("'Press Deploy. ")
    # the plan is what costs, whatever is running on it
    assert "To stop paying, press Cancel Plan" in guide
    # and it ends at the door that already connects one, the key filled
    assert "server',svAddFromGuide" in guide
    fill = lift_fn(APP_JS, "svAddFromGuide")
    assert "svGuideKey()" in fill and "!SV_RAILWAY" in fill
    # no pointer to a file in a repository nobody else can read
    assert "LIVE-SERVER.md" not in guide
    # Live share with no server to share on opens these steps
    live = (ASSETS / "js" / "deck" / "66-live.js").read_text("utf-8")
    assert "APP.serversShow({guide:1})" in live
    assert "if(o&&o.guide){svGuide=true;" in lift_fn(APP_JS, "svShow")


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def test_get_a_permanent_server_in_a_browser(tmp_path):
    _need_browser()
    from playwright.sync_api import sync_playwright

    from junoview.server import live
    run = live.start_live_server(port=0, data=tmp_path, quiet=True)
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        pg = b.new_page()
        errs: list = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(run.url + "/", wait_until="load")
        pg.wait_for_function("window.SemApp&&window.SemApp.serversShow")
        pg.evaluate("window.SemApp.serversShow()")
        pg.wait_for_selector("#sv-online button")
        at = pg.evaluate(
            "(()=>{const b=[...document.querySelectorAll('#sv-online "
            "button')].find(x=>x.textContent.indexOf('Get a permanent "
            "server')>=0);const r=b.getBoundingClientRect();"
            "return [r.left+r.width/2,r.top+r.height/2]})()")
        pg.mouse.click(*at)
        pg.wait_for_selector(".sv-guide")
        text = pg.text_content(".sv-guide")
        assert "ghcr.io/alexborowiak/junoview-live:latest" in text
        assert "Raw Editor" in text and "JUNOVIEW_LIVE_HOST_KEY=" in text
        key = text.split("JUNOVIEW_LIVE_HOST_KEY=")[1][:24]
        assert re.fullmatch(r"[A-Za-z0-9]{24}", key)
        assert "Press Deploy" in text
        # the steps can be followed, and nothing says otherwise
        assert "Coming soon" not in pg.text_content("#sv-online")
        folder = os.environ.get("JUNOVIEW_LIVE_SHOTS")
        if folder:
            pg.evaluate("document.querySelector('.sv-guide').scrollIntoView()")
            pg.screenshot(path=os.path.join(folder, "servers-guide.png"))
        # the last step's button: the host key is already in its box
        pg.evaluate(
            "[...document.querySelectorAll('.sv-guide button')].find(x=>"
            "x.textContent.indexOf('Connect an online server')>=0).click()")
        pg.wait_for_selector("#sv-key")
        assert pg.eval_on_selector("#sv-key", "e=>e.value") == key
        # Cancel goes back to the steps
        pg.evaluate(
            "[...document.querySelectorAll('#sv-online button')].find(x=>"
            "x.textContent.trim()==='Cancel').click()")
        pg.wait_for_selector(".sv-guide")
        assert not errs, errs
        b.close()
    finally:
        pw.stop()
        run.stop()
