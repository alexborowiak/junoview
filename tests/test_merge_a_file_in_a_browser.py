# ruff: noqa: F811
"""Merging a file into the copy of it that is here, in a browser.

A presentation, a logbook and a notes page are each here with changes of
their own, and a file of the same one with other changes is opened:

* the question offers Merge; a file that only shares the name has none;
* a presentation opens the merge screen in the file's words, and "Merge every
  slide" takes what only the file changed, slides added and deleted too, and
  leaves what both changed to be picked;
* a logbook and a notes page are merged at once, with what both changed kept
  both ways;
* Ctrl+Z takes each of them back, and a file merged once has nothing more.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import os

import pytest

import test_notes_rows_in_a_browser as _rows
import test_slide_merge_in_a_browser as _slides
from decks_browser_helpers import INIT

site = _rows.site
browser = _rows.browser

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

T0 = 1_790_000_000_000


def _file(deck, versions, head):
    """A saved file of ``deck`` carrying versions: (id, parent, deck)."""
    pool: list = []
    out = []

    def add(o):
        pool.append(o)
        return len(pool) - 1

    for i, (vid, parent, d) in enumerate(versions):
        d = json.loads(json.dumps(d))
        slides = d.pop("slides")
        d["slides"] = 0
        e = {"id": vid, "at": T0 + i * 60_000, "why": "saved",
             "n": len(slides)}
        if parent:
            e["p"] = parent
        out.append({"e": e, "d": add(d), "s": [add(s) for s in slides]})
    f = {"junoview": 1, "presentations": [deck]}
    if versions:
        f["history"] = {deck["name"]: {
            "v": 1, "head": head, "br": "", "versions": out, "pool": pool,
            "big": {}}}
    return json.dumps(f)


def _two(base, mine, theirs):
    """What is here, and the file: both from one version."""
    return (_file(mine, [("vbase", "", base), ("vmine", "vbase", mine)],
                  "vmine"),
            _file(theirs, [("vbase", "", base),
                           ("vtheirs", "vbase", theirs)], "vtheirs"))


@pytest.fixture()
def page(browser, site, tmp_path):
    """The web build with ``here`` in it, and ``open_file(text)``."""
    ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                              reduced_motion="reduce")
    ctx.add_init_script(
        INIT + "window.showDirectoryPicker=undefined;"
        "window.showSaveFilePicker=undefined;"
        "try{localStorage.setItem('junoview:intro','1');}catch(e){}")
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(site, wait_until="load")
    pg.wait_for_function("typeof window.SemDeckImport==='function'")
    pg.wait_for_timeout(500)

    def here(text):
        pg.evaluate("t=>{window.SemDeckImport(t,false);}", text)
        pg.wait_for_timeout(1000)

    def open_file(text, press="#ask-ok"):
        f = tmp_path / "from a colleague.json"
        f.write_text(text, encoding="utf-8")
        with pg.expect_file_chooser() as fc:
            pg.evaluate("document.getElementById('deckfile').click()")
        fc.value.set_files(str(f))
        pg.wait_for_selector("#ask-dlg:not([hidden])")
        asks = pg.evaluate(
            "[...document.querySelectorAll('#ask-dlg button')].filter(b=>"
            "!b.hidden&&b.offsetWidth).map(b=>b.textContent.trim())"
            ".filter(Boolean)")
        pg.click(press)
        return asks

    pg.here, pg.open_file = here, open_file
    yield pg
    ctx.close()
    assert errs == [], errs


def _deck(pg):
    return pg.evaluate("JSON.parse(JSON.stringify(SemApp.deckPres()))")


def _toast(pg, words):
    pg.wait_for_function(
        "w=>{const t=document.getElementById('deck-toast');"
        "return !t.hidden&&t.textContent.includes(w);}", arg=words,
        timeout=15_000)


def _rail(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#deck-merge .mg-slw')]"
        ".map(b=>b.textContent)")


def test_a_presentation_opens_the_merge_screen(page):
    pg = page
    d = lambda slides, **k: {"name": "Ice talk", "slides": slides, **k}  # noqa: E731,E501
    here, there = _two(d(_slides._base()), d(_slides._mine()),
                       d(_slides._theirs(), bib=_slides.BIB))
    pg.here(here)
    assert pg.open_file(there) == [
        "Replace your copy", "Keep both", "Cancel", "Merge"]
    pg.wait_for_selector("#deck-merge .mg-sl")
    pg.wait_for_timeout(600)
    assert pg.inner_text("#mg-t") == "Merge the file into “Ice talk”"
    assert _rail(pg) == ["Changed in both", "Changed in the file",
                         "Only in the file", "Deleted in the file",
                         "Changed here only"]
    before = _deck(pg)
    pg.click("#mg-all")
    pg.wait_for_function(
        "/^Took/.test(document.querySelector('#mg-say').textContent)")
    pg.wait_for_timeout(600)
    got = _deck(pg)
    assert [s["sid"] for s in got["slides"]] == ["s1", "s2", "s9", "s4"]
    one = {a["oid"]: a for a in got["slides"][0]["annots"]}
    # what both changed is as it was here, and what only the file changed is
    # the file's
    assert one["title"]["text"] == "Ice loss since 1990"
    assert one["box"]["fillc"] == "#f0a848" and one["box"]["x"] == 10
    assert one["pic"]["x"] == 70 and one["body"]["size"] == 5
    assert got["slides"][1]["annots"][0]["text"] == "Methods, rewritten"
    assert got["slides"][3]["annots"][0]["text"] == "The end, here"
    assert "smith2020" in got["bib"]
    # only the slide with conflicts is left to settle
    assert _rail(pg) == ["Changed in both", "Changed here only"]
    # one step takes all of it back
    pg.click("#mg-undo")
    pg.wait_for_timeout(900)
    assert _deck(pg)["slides"] == before["slides"]


def test_paragraphs_side_by_side_both_come_in(page):
    """one changed the first paragraph and the other the next: nothing to
    settle, in a box and in the speaker notes"""
    pg = page

    def d(one, two, *notes, end="End"):
        return {"name": "Ice talk", "slides": [
            {"sid": sid, "layout": "blank", "notes": said, "annots": [
                {"oid": "a", "k": "text", "x": 5, "y": 5, "w": 60,
                 "text": words}]}
            for sid, words, said in (
                ("s1", f"{one}\n{two}\nThe end", "\n".join(notes)),
                ("s2", end, ""))]}

    here, there = _two(
        d("Ice", "Sea", "Say hi", "Wait"),
        d("Ice, here", "Sea", "Say hi", "Wait, here"),
        d("Ice", "Sea, there", "Say hi, there", "Wait", end="End, there"))
    pg.here(here)
    pg.open_file(there)
    pg.wait_for_selector("#deck-merge .mg-sl")
    pg.wait_for_timeout(600)
    assert _rail(pg) == ["Changed in both", "Changed in the file"]
    pg.click("#mg-all")
    pg.wait_for_function(
        "/^Took/.test(document.querySelector('#mg-say').textContent)")
    pg.wait_for_timeout(600)
    s = _deck(pg)["slides"][0]
    assert s["annots"][0]["text"] == "Ice, here\nSea, there\nThe end"
    assert s["notes"] == "Say hi, there\nWait, here"
    assert _rail(pg) == ["Changed here only"]


def test_what_code_printed_comes_with_the_code(page):
    """new code over the old result says something that was never so; its
    plots are the file's and come too"""
    pg = page
    png = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
           "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")

    def d(first, second, x=5, **k):
        return {"name": "Ice talk", "slides": [
            {"sid": sid, "layout": "blank", "annots": [
                {"oid": "a", "k": "code", "lang": "python", "x": at, "y": 5,
                 "w": 60, "text": text, "run": 1, "out": out}]}
            for sid, at, (text, out) in (("s1", x, first),
                                         ("s2", 5, second))], **k}

    one, two = {"ok": True, "t": "1"}, {"ok": True, "t": "2"}
    plot = {"ok": True, "t": "", "img": [{"k": "mTheirs"}]}
    here, there = _two(
        d(("print(1)", one), ("draw()", one)),
        d(("print(1)", one), ("draw()", one), x=9),
        d(("print(2)", two), ("draw()", plot),
          media={"mTheirs": {"src": png, "mime": "image/png"}}))
    pg.here(here)
    pg.open_file(there)
    pg.wait_for_selector("#deck-merge .mg-sl")
    pg.wait_for_timeout(600)
    pg.click("#deck-merge .mg-sl[data-sid='s2']")
    pg.wait_for_function(
        "/what the code printed/.test("
        "document.querySelector('#mg-list').textContent)")
    pg.click("#mg-all")
    pg.wait_for_function(
        "/^Took/.test(document.querySelector('#mg-say').textContent)")
    pg.wait_for_timeout(600)
    a, b = (s["annots"][0] for s in _deck(pg)["slides"])
    assert (a["text"], a["out"], a["x"]) == ("print(2)", two, 9)
    assert (b["text"], b["out"]) == ("draw()", plot)
    pg.click("#mg-close")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_function(
        "s=>[...document.querySelectorAll('.annot-layer img')]"
        ".some(i=>i.src===s&&i.naturalWidth>0)", arg=png)


def test_a_file_that_only_shares_the_name_is_not_merged(page):
    pg = page
    mine = {"name": "Ice talk", "slides": _slides._mine()}
    pg.here(_file(mine, [("vmine", "", mine)], "vmine"))
    other = {"name": "Ice talk", "slides": [{"sid": "z1", "title": "Other"}]}
    assert pg.open_file(_file(other, [], ""), "#ask-cancel") == [
        "Keep both", "Cancel", "Replace your copy"]
    # an older copy of it can be, and there is nothing in it to take
    base = {"name": "Ice talk", "slides": _slides._base()}
    here, _ = _two(base, mine, mine)
    pg.here(here.replace("Ice talk", "Sea talk"))
    pg.open_file(_file(base, [("vbase", "", base)], "vbase")
                 .replace("Ice talk", "Sea talk"))
    _toast(pg, "Nothing to merge")
    assert pg.query_selector("#deck-merge") is None


def test_a_copy_that_is_replaced_stays_in_history(page):
    pg = page
    d = lambda text: {"name": "Ice talk", "slides": [  # noqa: E731
        {"sid": "s1", "annots": [{"oid": "a", "k": "text", "x": 5, "y": 5,
                                  "w": 30, "text": text}]}]}
    here, there = _two(d("One"), d("One here"), d("One there"))
    pg.here(here)
    # a change since, which no version of it has yet
    pg.evaluate("SemApp.deckPres().slides[0].annots[0].text='One here now'")
    pg.open_file(there, "#ask-alt2")
    pg.wait_for_function("SemApp.deckPres().slides[0].annots[0].text"
                         "==='One there'")
    pg.evaluate("document.querySelector('#hm-history').click()")
    pg.wait_for_selector("#deck-history .dh-snap")
    row = ("[...document.querySelectorAll('#deck-history .dh-snap')].find("
           "e=>e.innerText.includes('before opening from a colleague.json,'))")
    pg.wait_for_function("!!" + row, timeout=15_000)
    # and it can be put back (the button there now is another version's)
    pg.wait_for_selector("#deck-history .dh-all")
    pg.evaluate("document.querySelector('#deck-history .dh-all').remove();"
                + row + ".click()")
    pg.wait_for_selector("#deck-history .dh-all:not(.dh-branch)")
    pg.click("#deck-history .dh-all:not(.dh-branch)")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.click("#ask-ok")
    pg.wait_for_function("SemApp.deckPres().slides[0].annots[0].text"
                         "==='One here now'", timeout=15_000)


def test_a_logbook_is_merged_a_paragraph_at_a_time(page):
    pg = page

    def log(*lines):
        return {"name": "Field log", "kind": "logbook",
                "slides": [{"sid": "p1", "layout": "blank", "annots": []}],
                "flow": {"text": "\n".join(lines)}}

    here, there = _two(log("One", "Two", "Three", "Four"),
                       log("One, here", "Two", "Three", "Four"),
                       log("One", "Two", "Three", "Four, there", "Five"))
    pg.here(here)
    assert pg.open_file(there)[-1] == "Merge"
    _toast(pg, "Merged the file. Ctrl+Z takes the merge back")
    assert _deck(pg)["flow"]["text"] \
        == "One, here\nTwo\nThree\nFour, there\nFive"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(700)
    assert _deck(pg)["flow"]["text"] == "One, here\nTwo\nThree\nFour"


def test_a_notes_page_is_merged_a_note_at_a_time(page):
    pg = page

    def note(nid, text, at=1, **k):
        return {"id": nid, "title": nid.upper(), "text": text, "made": 1,
                "at": at, **k}

    def notes(*cards):
        return {"name": "My notes", "kind": "notes",
                "slides": [{"sid": "n1"}], "cards": list(cards)}

    here, there = _two(
        notes(note("a", "one"), note("b", "two"), note("d", "three")),
        notes(note("a", "one, here", 5), note("b", "two, here", 5),
              note("d", "three")),
        notes(note("t", "there", 6), note("a", "one"),
              note("b", "two, there", 6)))
    pg.here(here)
    assert pg.open_file(there)[-1] == "Merge"
    _toast(pg, "1 note changed in both, so both versions are kept")

    def says():
        return [n["text"] for n in _deck(pg)["cards"]]

    merged = ["there", "one, here", "two, here", "two, there"]
    assert says() == merged
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(700)
    assert says() == ["one, here", "two, here", "three"]
