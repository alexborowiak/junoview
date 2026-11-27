"""Install app says where the install item is in this browser.

Chrome and Edge give a page one install prompt per visit, and only until
it is dismissed once; the others install from their own menu. Without a
prompt the button opens a dialog with the steps for the browser in use,
rather than a toast naming three menus in no particular browser.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

APP = assets.load("js/app.js")

UAS = {
    "edge": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0",
    "chrome": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36",
    "firefox": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) "
               "Gecko/20100101 Firefox/140.0",
    "safari": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 "
              "Safari/605.1.15",
    "iphone": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 "
              "Mobile/15E148 Safari/604.1",
    "android": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36",
}


def _steps(tmp_path) -> dict:
    engine = js_engine()
    if engine is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = engine
    fn = lift_fn(APP, "installSteps")
    runs = []
    for name, ua in UAS.items():
        runs.append(f"out[{json.dumps(name)}]=(function(navigator){{{fn}"
                    f"return installSteps();}})({{userAgent:{json.dumps(ua)},"
                    f"maxTouchPoints:0}});")
    # an iPad asking for the desktop site says Macintosh, with touch
    runs.append("out.ipad=(function(navigator){" + fn + "return installSteps();})"
                "({userAgent:" + json.dumps(UAS["safari"]) + ",maxTouchPoints:5});")
    script = tmp_path / "steps.js"
    script.write_text("var out={};" + "".join(runs)
                      + "console.log(JSON.stringify(out));", encoding="utf-8")
    res = subprocess.run(cmd + [str(script)], env=env, capture_output=True,
                         text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def test_each_browser_is_told_its_own_menu(tmp_path):
    got = {k: " ".join(v) for k, v in _steps(tmp_path).items()}
    assert "Apps, then Install Junoview" in got["edge"]
    assert "Install page as app" in got["chrome"]
    assert "Edge" not in got["chrome"]
    assert "does not install web apps" in got["firefox"]
    assert "Add to Dock" in got["safari"]
    assert "Add to Home Screen" in got["iphone"]
    assert "Add to Home Screen" in got["ipad"]
    assert "Add to Home screen" in got["android"]


def test_no_prompt_opens_the_steps_not_a_toast():
    click = APP[APP.index("if(wInst) wInst.addEventListener('click'"):]
    click = click[:click.index("window.addEventListener('beforeinstallprompt'")]
    assert "ev.prompt();" in click
    assert "showInstallSteps();" in click
    assert "browser\\u2019s menu: Install app" not in APP
    css = assets.load("css/app.css")
    assert "dialog.install-dlg{" in css
