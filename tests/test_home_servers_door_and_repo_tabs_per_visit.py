"""Home has a Live servers button, and a repository's tab (with its
group) comes back after a refresh but not on a new visit.

The button is a small one beside New and Open, not a third big door
beside the two sides."""
from __future__ import annotations

from junoview import assets
from junoview.render.page import render_page
from test_files_pane import lift_fn


def _app() -> str:
    return assets.app_js()


def test_live_servers_is_a_small_button_on_the_presentations_side():
    web = render_page([], mode="web")
    pick = web[web.index('<div class="wk-pick"'):web.index('class="wj-side"')]
    # the big doors are the two sides and nothing else
    assert "welcome-servers" not in pick
    side = web[web.index('id="wj-pres"'):web.index('id="wj-nb"')]
    row = side[side.index('<div class="wj-doors">'):side.index('<div class="wj-list">')]
    btn = row[row.index('id="welcome-servers"'):]
    btn = btn[:btn.index("</button>")]
    # after New, Open and Showcase, the same box, words plus an icon
    assert row.index('id="welcome-showcase"') < row.index('id="welcome-servers"')
    assert '<button class="wj-new" id="welcome-servers"' in row
    assert 'class="bic"' in btn and "Live servers" in btn
    # the links row has no second copy: one button for one page
    links = web[web.index('<div class="welcome-links">'):]
    links = links[:links.index("</div>")]
    assert "welcome-servers" not in links
    # svBoot wires it; svTabSync shows it only where there are servers
    app = _app()
    assert "'#welcome-servers'" in lift_fn(app, "svBoot")
    sync = lift_fn(app, "svTabSync")
    assert "w.hidden=!svPlace()" in sync and "nextElementSibling" not in sync


def test_the_doors_are_two_and_a_hidden_button_stays_hidden():
    css = assets.load("css/app.css")
    assert "wk-go" not in css
    # the kinds are one row of filters, scrolling sideways when narrow;
    # Live servers is never one of them
    doors = css[css.index(".wk-pick{"):css.index(".wj-side{")]
    assert ".wk-pick{display:flex;" in doors
    # .wj-new's display:inline-flex would otherwise beat [hidden]
    assert ".wj-new[hidden]{display:none;}" in css


def test_repository_tabs_are_kept_for_a_refresh_not_a_new_visit():
    app = _app()
    kept, rem = lift_fn(app, "rpKept"), lift_fn(app, "rpRemember")
    assert "sessionStorage.getItem(rpKeptKey())" in kept
    assert "sessionStorage.setItem(rpKeptKey()" in rem
    assert "localStorage" not in kept and "localStorage" not in rem
    # the list kept for every visit before is let go
    assert "localStorage.removeItem(rpKeptKey())" in lift_fn(app, "rpRestore")
