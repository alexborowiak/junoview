"""The File menu holds what only it can do.

Three sections and twelve visible rows. The page numbers and the refresh
images from files have buttons elsewhere, and History is on Home: Home has
a Saved versions group whose History tile opens the version screen and
whose Checkpoint button takes one.
"""

from __future__ import annotations

import re

from junoview import assets


def _menu() -> str:
    html = assets.deck_html()
    i = html.index('id="dc-menu"')
    return html[i:html.index("</div>", html.index('id="mi-del"'))]


def test_nothing_in_it_has_a_button_somewhere_else():
    menu = _menu()
    # slide numbers are Design > Page furniture > Numbers
    assert 'id="mi-nums"' not in menu
    assert 'id="dc-nums"' in assets.deck_html()
    # both refreshes are Home tiles
    for gone in ("mi-refresh-img", "mi-refresh-figs"):
        assert f'id="{gone}"' not in menu, gone
    for door in ("hm-update",):
        assert f'id="{door}"' in assets.deck_html(), door


def test_the_forwarding_became_a_call(out):
    """A Home button that clicks a File row is how one verb comes to
    have two buttons; with the rows gone they call the verb."""
    # the two forwarding tiles are one button onto one verb
    assert "  function updateFromSources(slideOnly){" in out
    assert "            overlayHide(hum);updateFromSources(r[1]);});" in out
    assert "  function toggleSlideNums(){" in out
    assert ("  if(numB) numB.addEventListener('click',function(){\n"
            "    toggleSlideNums();") in out
    # ...and the preflight card calls it too, instead of clicking a row
    assert "      function(){resyncAllFigures();}," in out


def test_auto_build_is_gone(out):
    """It replaced pres.slides wholesale -- the deck you had made, gone,
    to lay the notebook out again -- which is what a new presentation
    does from a clean start."""
    for gone in ("mi-auto-figs", "mi-auto-figdocs"):
        assert gone not in out, gone
    # the function it called is still what a NEW deck is built from
    assert "  function autoSlides(withDocs){" in out
    # defaultPres also captures the pixels of the refs autoSlides just
    # built, because the deck a first-time user is handed goes through none
    # of the four placement paths
    assert "    var p={name:'presentation',slides:autoSlides(false)};" in out


def test_history_and_checkpoint_are_home_buttons():
    html = assets.deck_html()
    assert 'id="mi-hist"' not in html and 'id="mi-check"' not in html
    assert '<span class="rbn-grp rbn-vers" data-tab="home"' in html
    assert '<span class="rbn-lab">Saved versions</span>' in html
    assert 'id="hm-history"' in html and 'id="hm-check"' in html
    out = assets.deck_js()
    assert "  function versionDoorsBoot(){" in out
    assert "  versionDoorsBoot();" in out
    assert "      e.stopPropagation();openHistory();});" in out
    assert "      e.stopPropagation();histCheckpoint(null);});" in out


def test_crop_marks_sit_with_the_export_they_are_for():
    menu = _menu()
    # under the row of exports, before Share
    for x in ('id="mi-pdf"', 'id="mi-pptx"', 'id="mi-html"', 'id="mi-review"'):
        assert menu.index(x) < menu.index('id="mi-crop"'), x
    assert menu.index('id="mi-crop"') < menu.index('>share</div>')
    heads = re.findall(r'class="dc-mhead[^"]*">([^<]+)<', menu)
    assert "page" not in heads, heads


def test_file_reads_as_headings_over_rows_of_choices():
    """The File menu reads as headings over rows of choices, so it is clear
    what is a heading and what are options."""
    import junoview.assets as A
    css = A.load("css/deck.css")
    # Save's and Present's headings take the same look
    assert ("#dc-menu .dc-mhead,#app-file-menu .dc-mhead,"
            "#target-menu .dc-mhead,\n#play-menu .dc-mhead{\n"
            "  color:color-mix(in srgb,var(--accent) 70%,") in css
    assert ".dc-mchips{display:flex;flex-wrap:wrap;gap:5px;" in css
    out = A.deck_js()
    head = out.split("  function cmdHeadOf(b){")[1].split("\n  }\n")[0]
    assert "if(par&&par.classList&&par.classList.contains('dc-mchips')) b=par;" \
        in head
    # Autosave is the Save button's, not a File row
    assert "      mi.hidden=true;" in out
