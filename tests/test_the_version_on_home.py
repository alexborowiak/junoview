"""The version on Home, with when it was last updated on hover.

Beside the wordmark: "v0.2.0 build 879", and over it "Last updated 9 Oct
2026 at 12:17 (commit 70c3964)". Only the app server and the web build
carry it: a rendered notebook's bytes must not depend on git.

Driven at 1366x657 against the app server: the pill sits on the wordmark's
line and its tooltip names the date and the commit.
"""

from __future__ import annotations

import pytest

from junoview import __version__, build_info
from junoview.render.page import render_page


@pytest.fixture
def fresh():
    build_info.build_info.cache_clear()
    build_info.build_badge.cache_clear()
    yield build_info
    build_info.build_info.cache_clear()
    build_info.build_badge.cache_clear()


def test_a_rendered_notebook_carries_no_stamp():
    page = render_page([], mode="static")
    assert '<div class="welcome-wordmark">Junoview</div>' in page
    assert 'class="welcome-ver"' not in page


@pytest.mark.parametrize("mode", ["app", "web"])
def test_the_app_and_the_web_build_carry_it_beside_the_name(mode):
    page = render_page([], mode=mode)
    word = page.split('<div class="welcome-wordmark">Junoview')[1] \
        .split("</div>")[0]
    assert word.startswith('<span class="welcome-ver" title="')
    assert f">v{__version__}" in word
    if mode == "web":
        # the site's first screen hides the app's lockup (body.jv-site), so
        # the version is in its top right corner there, not far down in the
        # footer
        assert '<span class="lp-ver"><span class="welcome-ver" title="' \
            in page


def test_the_stamp_from_git(fresh, monkeypatch):
    answers = {
        "log": "70c3964aaaa 70c3964 2026-10-09T12:17:59+01:00",
        "rev-list": "879",
        "rev-parse": "false",
        "status": "",
    }
    seen = []

    def git(*args):
        seen.append(args)
        return answers[args[0]]

    monkeypatch.setattr(fresh, "_git", git)
    # the count is what git gives, on top of the builds before the
    # repository's first commit
    monkeypatch.setattr(fresh, "EARLIER_BUILDS", 0)
    info = fresh.build_info()
    assert info == {"version": __version__, "build": "879",
                    "commit": "70c3964", "date": "2026-10-09T12:17:59+01:00"}
    # the package's newest commit, and the history up to it -- never
    # HEAD, so a docs/ or test-only commit leaves the stamp alone
    assert seen[0] == ("log", "-1", "--format=%H %h %cI", "--", ".")
    assert seen[1] == ("rev-list", "--count", "70c3964aaaa")
    assert fresh.build_badge() == (
        '<span class="welcome-ver" title="Last updated 9 Oct 2026 at 12:17 '
        '(commit 70c3964)">v0.2.0 build 879</span>')


def test_the_build_number_carries_on(fresh, monkeypatch):
    answers = {"log": "f00 f00 2026-01-02T03:04:05+00:00", "rev-list": "1",
               "rev-parse": "false", "status": ""}
    monkeypatch.setattr(fresh, "_git", lambda *a: answers[a[0]])
    monkeypatch.setattr(fresh, "EARLIER_BUILDS", 2009)
    assert fresh.build_info()["build"] == "2010"


def test_a_shallow_clone_does_not_count_its_few_commits(fresh, monkeypatch):
    answers = {"log": "f00 f00 2026-01-02T03:04:05+00:00", "rev-list": "50",
               "rev-parse": "true", "status": ""}
    monkeypatch.setattr(fresh, "_git", lambda *a: answers[a[0]])
    assert fresh.build_info() == {
        "version": __version__, "commit": "f00",
        "date": "2026-01-02T03:04:05+00:00"}
    badge = fresh.build_badge()
    assert f">v{__version__}</span>" in badge
    assert "Last updated 2 Jan 2026 at 03:04 (commit f00)" in badge


def test_a_working_copy_says_it_has_uncommitted_changes(fresh, monkeypatch):
    answers = {"log": "f00 f00 2026-01-02T03:04:05+00:00", "rev-list": "12",
               "rev-parse": "false",
               "status": " M src/junoview/assets/css/app.css"}
    monkeypatch.setattr(fresh, "_git", lambda *a: answers[a[0]])
    assert fresh.build_info()["modified"] == "1"
    assert ("Last updated 2 Jan 2026 at 03:04 (commit f00, with changes "
            "not yet committed)") in fresh.build_badge()


def test_no_git_is_the_version_alone(fresh, monkeypatch, tmp_path):
    # a folder that is no repository, as an installed copy is
    monkeypatch.setattr(fresh, "_PKG", tmp_path)
    assert fresh.build_info() == {"version": __version__}
    badge = fresh.build_badge()
    assert f">v{__version__}</span>" in badge
    assert "no git history" in badge

    def boom(*a):
        raise NotImplementedError("no processes here")   # Pyodide

    build_info.build_info.cache_clear()
    monkeypatch.setattr(fresh, "_git", boom)
    assert fresh.build_info() == {"version": __version__}


def test_it_is_plain_words_in_the_corner():
    from junoview import assets
    css = assets.app_css()
    # in the top-right corner, out of the lockup's flow, with no pill round
    # the words
    rule = css[css.index("\n.welcome-ver{"):]
    rule = rule[:rule.index("}")]
    assert ("position:absolute;top:14px;right:18px;"
            "display:inline-block;") in rule
    assert "border" not in rule
    assert "font:500 12px/1.5 var(--sans);letter-spacing:0;color:var(--ink-3);" \
        in css
