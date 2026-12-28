"""One Update verb, and it asks where.

Update has one button with a menu: Just this slide / The whole presentation /
Where each one came from. They stay two mechanisms behind one button: a
figure re-reads its notebook through APP.reloadTab, a picture re-reads a File
System Access handle out of IndexedDB. What is merged is the question you ask
and the sentence you get back, so two verbs never race for the single
#deck-toast.

Driven at 1440x900 on the example deck: the group is "Update" and "Images";
the deck-wide run says "7 figures updated on the presentation" and the
slide-scoped run "1 figure updated on this slide"; and the third row opens the
Images pane.
"""

from __future__ import annotations

from junoview import assets


def test_the_two_tiles_are_one_door():
    html = assets.deck_html()
    assert 'id="hm-update"' in html and 'id="hm-upd-menu"' in html
    assert 'id="hm-refresh-figs"' not in html
    assert 'id="hm-refresh-img"' not in html
    # a caret, not an ellipsis: the press opens a menu
    assert "<span>Update &#9662;</span></button>" in html
    # the group keeps its name and its no-fold rule
    assert 'class="rbn-grp rbn-sources"' in html


def test_the_menu_offers_a_scope(out):
    # a file of one page has the one row, and no heading over it
    assert "      if(more) menuHead(hum,'update from sources');" in out
    assert "[['Just this slide',true," in out
    assert "       ['The whole presentation',false," in out
    # the inventory that answers which of these even has a source is the
    # Images button beside this one, so the menu has no row for it
    assert "ib.click();" not in out
    assert 'id="hm-images"' in assets.deck_html()


def test_both_halves_run_quiet_and_one_sentence_is_written(out):
    """There is one #deck-toast, so the two verbs must not race for it."""
    assert "  function updateFromSources(slideOnly){" in out
    assert "        ? resyncAllFigures(only,true)" in out
    assert "      pics.length ? refreshImagesReport(pics,true)" in out
    # one sentence builder (updSays), which the Check pane's Source freshness
    # uses too; it ends in a way back when figures were rewritten, as the
    # Check pane's does
    assert "      var msg=updSays(f,p,where),ms=" in out
    assert ("    else if(bits.length){\n      msg=bits.join(' and ')"
            "+' updated on '+where;") in out
    assert "      :'Kept the current figure copies';" in out
    # the trouble from both halves lands in the same sentence
    assert "    if(trouble.length) msg+='. '+trouble.join('. ');" in out


def test_the_scope_reaches_every_walker(out):
    """A scope that only reached half of them would silently do the whole
    deck for the other half."""
    for sig in ("function staleFigures(only){",
                "function refSourceStems(only){",
                "function chartResyncAll(only){",
                "function linkedImages(only){",
                "function resyncAllFigures(only,quiet){"):
        assert sig in out, sig
    # ...and each guards the same way, so -1/undefined is the whole deck
    assert out.count("if(only>=0&&si!==only) return;") >= 4


def test_the_empty_case_asks_the_right_question(out):
    """staleFigures answers "is anything here out of date", which is not
    "does anything here have a source". Asking the first would tell a slide
    whose figure is current that it has nothing to re-read."""
    assert ("        if(a&&!a.hide&&typeof provRef==='function'"
            "&&provRef(a)) figs++;});") in out
    # a third half, the project's pictures taken from a file or a notebook,
    # counts as having a source too
    assert "    if(!pics.length&&!figs&&!pfs.length){" in out


def test_the_no_pictures_sentence_is_suppressed_under_the_merged_verb(out):
    """"No pictures on this deck are linked to a file" is exactly the
    wrong thing to say on a deck that is all figures."""
    assert "      if(!quiet)" in out
    assert "  function refreshImagesReport(list,quiet){" in out
