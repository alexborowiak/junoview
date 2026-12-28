# ruff: noqa: F811
"""A reference added and edited by hand, and the library exported as
BibTeX, in a browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]}]

BIB = ("window.SemDeckParse("
       "window.SemDeckFileHtml())"
       ".presentations[0].bib")


def pane_button(pg, words, nth=0):
    pg.evaluate("([w,n])=>[...document.querySelectorAll('#citepane-body "
                "button')].filter(b=>b.textContent.trim()===w)[n].click()",
                [words, nth])
    pg.wait_for_timeout(300)


def src_fill(pg, ok="#src-ok", **fields):
    """The Add reference form: its kind pressed by name, its fields typed by
    BibTeX name, "Cite it as" last; then Add (or `ok`)."""
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    kind = fields.pop("kind", None)
    if kind:
        pg.evaluate("(t)=>[...document.querySelectorAll('#src-types "
                    ".src-type')].find(b=>b.textContent===t).click()", kind)
    key = fields.pop("key", None)
    # a new reference's DOI goes in the field at the top, the one that can
    # fill the rest in
    if "doi" in fields and pg.is_visible("#src-find"):
        pg.fill("#src-find", fields.pop("doi"))
    for name, value in fields.items():
        pg.fill(f"#src-{name}", value)
    if key is not None:
        pg.fill("#src-key", key)
    pg.click(ok)
    pg.wait_for_timeout(400)


def test_add_edit_and_export_a_reference(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('lb-refs-tab').click()")
    pg.wait_for_selector("#citepane-body")
    pane_button(pg, "Add reference")
    src_fill(pg, kind="Journal article", author="Smith, Jo\nDoe, Ann",
             title="Slides that think", year="2020",
             journal="Journal of Talks", doi="10.1000/xyz123",
             key="smith2020")
    lib = pg.evaluate(BIB)
    e = lib["smith2020"]
    assert e["type"] == "article" and e["journal"] == "Journal of Talks"
    assert e["doi"] == "10.1000/xyz123" and e["year"] == "2020"
    assert e["author"] == "Smith, Jo and Doe, Ann"
    # edit: the key stays, the title changes
    pane_button(pg, "Edit")
    # the key cannot be changed: every citation of it still finds it
    assert pg.evaluate("document.getElementById('src-key').readOnly")
    src_fill(pg, title="Slides that really think")
    assert pg.evaluate(BIB)["smith2020"]["title"] == "Slides that really think"
    # the .bib reads back in as the same entry
    bib = pg.evaluate("window.SemDeckBibText()")
    assert bib.startswith("@article{smith2020,")
    assert "title = {Slides that really think}" in bib
    assert "journal = {Journal of Talks}" in bib
    # a bad key is refused, and nothing is added
    pane_button(pg, "Add reference")
    src_fill(pg, kind="Other", title="A title", key="no spaces allowed")
    # said in the form, which stays open with what was typed
    assert "no spaces" in pg.inner_text("#src-warn")
    assert pg.evaluate("!document.getElementById('src-dlg').hidden")
    assert sorted(pg.evaluate(BIB)) == ["smith2020"]
    pg.keyboard.press("Escape")
    assert pg.evaluate("document.getElementById('src-dlg').hidden")
