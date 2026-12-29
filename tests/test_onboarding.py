"""First contact: what someone sees before they have opened anything, and whose
name is on it. The welcome screen and its deferred players, the help
overlay's coverage, the open dialog's two explicit paths (local file and
URL), and the generator tag an exported page carries. Branding lives here
because this is where it is read: the PlotLine-to-Junoview rename is pinned
against the surfaces a newcomer actually looks at.
"""

from __future__ import annotations

import re

from helpers import _web_page
from helpers_js import run_fn
from junoview import assets
from junoview.render.page import render_page

# the repository URL, pinned here because the assertions below are about
# where it may be read, whatever the constants are called
_REPO_URL = "https://github.com/alexborowiak/junoview"


def test_web_mode_page_chrome_and_welcome_hero(out):
    """The browser build's chrome and its welcome screen.

    welcome screen: big wordmark, a real tagline, a narrative lead + a note
    a tight welcome hero: big logo, wordmark, one tagline, prominent buttons
    """
    web_page = render_page([], mode="web")
    assert '"mode": "web"' in web_page and 'id="fileinput"' in web_page
    assert 'id="helpdlg"' in web_page and 'id="help-btn"' in web_page
    assert "ko-fi.com/junoview" in web_page
    assert "ko-fi.com/plotline" not in web_page
    assert 'id="support-btn"' in web_page
    assert 'id="welcome-demo"' in web_page
    assert 'class="welcome-hero"' in web_page \
        and 'class="welcome-wordmark"' in web_page
    # the tagline leads with presenting; there is no tagline under the name
    assert 'class="welcome-tag"' not in web_page
    # The card grid became a concise Recent presentations + Notebooks
    # launcher; the full presentation library has its own Open button.
    assert 'class="welcome-jump"' in web_page \
        and 'id="welcome-open"' in web_page
    # ...and "New presentation" is the first section's door, ahead of both
    assert 'id="welcome-new"' in web_page and "'#welcome-new'" in out
    assert "APP.deckNew({askFirst:true})" in out
    # Open/Import, a folder's files in the library's dialog
    assert 'id="welcome-import"' in web_page
    assert 'id="presentation-hub-poster"' in web_page
    assert "APP.deckOpenFolder(dir)" in out
    # one Open for both open paths, local files and a link
    assert 'id="welcome-url"' not in web_page and "'#welcome-url'" not in out


def test_welcome_players_are_deferred_and_sized_by_their_column(out):
    """The welcome screen's feature players wait behind data-src, on the web
    build's Home, the only page that carries them (a rendered notebook must
    not ship all of them, hidden)."""
    web = _web_page()
    for page in (out, web):
        assert 'id="wtour"' not in page and 'id="wtour-toggle"' not in page
        assert 'data-src="gifs/' not in page
    assert "data-demo=" not in out and 'class="wquote"' not in out
    figs = re.findall(r'<figure class="hp" data-demo="([a-z]+)"', web)
    # one player per feature, including the Run code on the slide players and
    # those for Projects, Logbooks, Starboards and Notes
    assert len(figs) == len(set(figs)) == 21
    assert web.count('<img class="hp-img" data-src="demos/') == 21
    # no testimonial: nobody is quoted by name on the site
    assert 'class="wquote"' not in web
    # no stars: nobody gave a star rating
    assert '&#9733;' not in web and "wq-stars" not in web
    # never fetched eagerly: no still has a src until its player nears
    # the screen (app.js sets it)
    assert 'src="demos/' not in web.replace('data-src="demos/', "")
    assert "<img src=\"gifs/" not in web
    # sized by their column, never the viewport: a vw width inside a
    # rail-inset column overflowed left, under the fixed rail (the reel's
    # lesson) -- a player is a grid cell that may shrink to nothing
    assert ".hp{position:relative;margin:0;min-width:0;}" in out
    assert ".lp-feat{display:grid;grid-template-columns:minmax(0,5fr) " \
        "minmax(0,7fr);" in out
    # offered where the build put the stills beside the page (web.demos),
    # which it says instead of the page downloading one to find out
    assert "if(APP.mode!=='web'||!(APP.web&&APP.web.demos))" in out


def test_welcome_open_button_and_getting_started_steps(out):
    """The open-local-files call to action survives HTML reflow, and the
    getting-started steps moved to the bottom (seen on scroll)."""
    # the formats are on the Notebooks section's button, instead of a line of
    # prose under it
    flat = re.sub(r"\s+", " ", out)
    assert 'class="wj-new" id="welcome-open"' in out
    assert 'title="Open a notebook, .md, .tex or .csv file"' in flat
    web_page = _web_page()
    # the "how it works" steps are Help's "What this is"; the web build's
    # lower half is the feature trail
    assert ('class="welcome-more"' in web_page
            and 'class="welcome-steps"' not in web_page)
    help_html = re.sub(r"\s+", " ", assets.help_html())
    # "What this is" leads with slides and posters, and opening a notebook is
    # part of its Notebooks line. Slides catch up when you press Update, never
    # by themselves
    for step in ("<li><b>Notebooks</b>, from files or a GitHub link:",
                 "Re-run the notebook, reload the notebook in Junoview and "
                 "press <b>Home &rsaquo; Update</b>: the figures on your "
                 "slides catch up"):
        assert step in help_html, step


def test_guided_tour_and_help_content(out):
    """Guided tour (skippable, shown once) + entry points, and help
    content covering the new model + what Support funds.

    The stored flag is still ``plotline-tour``: the id predates the
    PlotLine -> Junoview rename and is kept so the tour is not re-shown
    to everyone who already skipped it.
    """
    # _HELP_HTML is now assets.help_html()
    help_html = assets.help_html()
    assert 'id="tour"' in out and "var TOUR_STEPS" in out
    # Home's tour is the wordmark's play button; Help keeps Take a tour
    assert 'id="welcome-tour"' not in out and 'id="help-tour"' in out
    assert "function tourShow" in out and "plotline-tour" in out
    # help content covers the new model + what Support funds
    assert "Support this project" in out and "hosted" in help_html
    assert "Filtering what you see" in help_html and "Plot trace" in help_html


def test_rebrand_plotline_to_junoview(out):
    """Rebrand: PlotLine -> Junoview, with the peacock-eye ocellus mark."""
    web_page = _web_page()
    web_loader = assets.web_loader()
    assert "Junoview" in out and "PlotLine" not in out
    assert out.count('class="jv-logo"') >= 2   # welcome hero + presrail brand
    assert 'rel="icon"' in out and "data:image/svg+xml," in out
    assert "<title>Junoview" in web_page
    assert ('content="Junoview"' in web_loader
            and "PlotLine" not in web_loader)


def test_a_problem_is_reported_from_help(out):
    """The one place the site names the GitHub repository is Help's Report
    a problem, and it goes to a new issue. A rendered notebook is its
    author's page, and names nobody else's GitHub."""
    web_page = _web_page()
    assert web_page.count(_REPO_URL) == 1
    link = re.search(r'<a class="dbtn" id="help-report"[^>]*>', web_page)
    assert link and f'href="{_REPO_URL}/issues/new"' in link.group(0)
    assert 'target="_blank" rel="noopener"' in link.group(0)
    head = web_page[web_page.index('<div class="help-head">'):]
    assert head.index('id="help-report"') < head.index('class="help-nav"')
    assert _REPO_URL not in out and 'id="help-report"' not in out
    # the version and the browser are written in, and nothing about a file
    body = run_fn(assets.app_js(), "helpReportBody",
                  [["v0.2.0 build 7", "web", "Chrome 9"], ["", "app", "X"]])
    if body is not None:
        assert "Junoview v0.2.0 build 7, the website\nChrome 9" in body[0]
        assert "(version not known), the app on my computer\nX" in body[1]


def test_the_cell_directives_are_documented_in_help():
    assert "#| title:" in _web_page()


def test_exported_page_names_the_generator(out):
    """Every exported page names the tool.

    A generator tag, not a fake description of someone else's notebook.
    """
    assert '<meta name="generator" content="Junoview' in out
    assert "https://junoview.com" in out


def test_welcome_screen_hides_the_ribbon(out):
    """With nothing open the welcome owns the window.

    Every filter, size and view control acts on a document, so with none
    open the ribbon is a row of dead controls -- and Open is already on the
    welcome screen itself, twice (local files and URL).
    """
    assert "body.welcoming .apptop{display:none;}" in out
    assert "body.welcoming{padding-top:0;}" in out
    # driven from the same place that decides to show the welcome
    assert "classList.toggle('welcoming',welcoming)" in out
    # ...and the welcome starts at the top, rather than leaving the hidden
    # ribbon's reserved band as an empty strip above the hero
    assert "body.welcoming .welcome{top:0;}" in out
    assert "body.welcoming .welcome-top{min-height:calc(100vh - 30px);}" in out
    # a short window makes the hero taller than its box; plain `center`
    # overflows it equally both ways and slices the logo off the top, where
    # a scroll container cannot reach it
    assert "justify-content:safe center;}" in out
