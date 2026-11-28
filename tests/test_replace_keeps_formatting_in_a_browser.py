# ruff: noqa: F811
"""Find & replace changes the words and nothing else.

Replacing a word must not rebuild its whole paragraph as plain text and
lose a bold word, a coloured word, a highlight, a word size or a link
anywhere in that paragraph. The replacement lands in the paragraph's own
markup; the markup around it is untouched, and the new words wear the look
of the first word they replace.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    open_deck,
)

HTML = ('<p>Make the <b>sea</b> <span style="color:#e5484d">much warmer</span>'
        ' today</p><p>Second <i>line</i> here</p>')
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 50, "html": HTML,
     "text": "Make the sea much warmer today\nSecond line here"},
    {"k": "text", "x": 10, "y": 50, "w": 50,
     "text": "Page one words", "pg": [{"t": "Page two sea words"}]}]}]

MODEL = "(i=>SemApp.deckPres().slides[0].annots[i])"


def _same_colours(html):
    """The browser writes a kept colour back as rgb(); it is the same one."""
    return html.replace("color: rgb(229, 72, 77);", "color:#e5484d")


def _replace_all(pg, find, rep):
    pg.keyboard.press("Control+f")
    pg.wait_for_timeout(400)
    pg.fill("#find-q", find)
    pg.fill("#find-r", rep)
    pg.wait_for_timeout(250)
    pg.click("#find-repall")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)


def test_replace_all_keeps_bold_colour_and_italic(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    before = pg.evaluate(MODEL + "(1).html")
    _replace_all(pg, "sea", "ocean")          # a whole bold word
    _replace_all(pg, "warmer", "hotter")      # inside a coloured run
    _replace_all(pg, "Second", "Next")        # plain words beside italic
    a = pg.evaluate(MODEL + "(1)")
    assert a["text"] == "Make the ocean much hotter today\nNext line here"
    want = (before.replace("sea", "ocean").replace("warmer", "hotter")
            .replace("Second", "Next"))
    assert _same_colours(a["html"]) == _same_colours(want), a["html"]


def test_a_replacement_across_two_runs_takes_the_first_ones_look(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _replace_all(pg, "sea much", "big")       # bold "sea" + coloured "much"
    a = pg.evaluate(MODEL + "(1)")
    assert a["text"].startswith("Make the big warmer today")
    assert "<b>big</b>" in a["html"], a["html"]
    # the space between the runs went with them; the rest keeps its colour
    assert "> warmer</span>" in a["html"], a["html"]


def test_later_pages_of_a_box_are_found_and_replaced(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _replace_all(pg, "sea", "ocean")
    a = pg.evaluate(MODEL + "(2)")
    assert a["pg"][0]["t"] == "Page two ocean words"
    assert a["text"] == "Page one words"


def test_find_opens_again_after_escape_and_from_the_search_box(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    shown = "!document.getElementById('find-pop').hidden"
    for _ in range(2):
        pg.keyboard.press("Control+f")
        pg.wait_for_function(shown, timeout=5000)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        assert not pg.evaluate(shown)
        # Escape does not leave the keys in the Search box, nor its list open
        assert pg.evaluate("document.activeElement.id") != "rbn-search-in"
        assert pg.evaluate(
            "document.getElementById('rbn-search-list').hidden")
    # Ctrl+F typed in the Search box is Find with the words typed there
    pg.click("#rbn-search-in")
    pg.keyboard.type("warmer", delay=0)
    pg.keyboard.press("Control+f")
    pg.wait_for_function(shown, timeout=5000)
    assert pg.evaluate("document.getElementById('find-q').value") == "warmer"
    assert pg.evaluate("document.getElementById('rbn-search-in').value") == ""
    assert pg.evaluate("document.activeElement.id") == "find-q"
