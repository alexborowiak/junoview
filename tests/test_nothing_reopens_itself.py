"""What you had open is not reopened for you, and Home does not offer to.

Home has no "Reopen N notebooks" button: Recent beside it lists the same
notebooks one by one. The list of what is open is still kept, because the web
build's early reveal reads it to know a visitor has been here.
"""

from __future__ import annotations

from junoview import assets
from junoview.render.page import WELCOME_REVEAL


def test_nothing_opens_itself_on_load():
    app = assets.app_js()
    assert "      open.forEach(function(u){webOpenUrl(u,true);});" not in app
    # the offer that replaced it is gone with its button
    for gone in ("APP.lastSession", "APP.openLastSession",
                 "function renderLastSession(", "function restoreWebSession("):
        assert gone not in app, gone


def test_home_has_no_reopen_button():
    page = assets.load("html/page.html")
    assert 'id="welcome-last"' not in page
    css = assets.load("css/app.css")
    assert ".wj-last" not in css


def test_the_open_list_is_still_kept_for_the_reveal():
    app = assets.app_js()
    assert "localStorage.setItem(WEBKEY+':open',JSON.stringify(open));" in app
    assert "w+'open'" in WELCOME_REVEAL
