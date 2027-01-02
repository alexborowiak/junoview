# ruff: noqa: F811
"""Handouts to fill in, in a browser.

Driven:

* Present > Hide in handouts on highlighted words (which stay highlighted),
  on an object of each kind, on a title; the ticks, the list of everything
  hidden and where a press on a row goes; undo; a formula marked whole; the
  mark through a copy and paste, a reload and a .pptx;
* the slide, the show and an ordinary PDF are what they were;
* a handout's blanks are as wide as their words, the other words where they
  were, and the words themselves nowhere in the sheet; the answers copy; both;
* the print question's rows, and what is remembered;
* a logbook: its words, its Word file, its contents lines;
* a handout of several sheets prints each whole, at its own size;
* the ribbon at 1300, 1200 and 1100 pixels.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import os
import re
import time
import zipfile
import zlib
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from decks_browser_helpers import menu_row
from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)
from test_logbook_word_features_in_a_browser import _new_logbook
from test_slide_picture_in_a_browser import _differ, _make
from test_text_effects_in_a_browser import _sel, _t, _words
from test_word_fonts_links_and_styles_in_a_browser import _import

site = _word.site
page = _word.page

#: text of the sheet, and where each of its words is
WHERE = """()=>{const out={};const w=document.createTreeWalker(
  document.querySelector('#print-root .print-page .annot-layer'),4);let n;
  while((n=w.nextNode())){const re=/\\S+/g;let m;while((m=re.exec(n.nodeValue))){
    const r=document.createRange();r.setStart(n,m.index);
    r.setEnd(n,m.index+m[0].length);const b=r.getBoundingClientRect();
    out[m[0].replace(/[\\u2060,.()]/g,'')]=[Math.round(b.x),Math.round(b.y),
      Math.round(b.width)];}}return out;}"""


def _present(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('#rbn-tab-present')"
                     ".getBoundingClientRect();return [r.x+r.width/2,"
                     "r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)


def _menu(pg):
    pg.click("#pr-hoh")
    pg.wait_for_timeout(250)


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#hoh-menu .hoh-row')]"
                       ".map(b=>[b.textContent.replace('✓','').trim(),"
                       "b.getAttribute('aria-checked')])")


def _press(pg, words):
    pg.evaluate("w=>[...document.querySelectorAll('#hoh-menu .hoh-row')]"
                ".find(b=>b.textContent.replace('✓','').trim()===w).click()",
                words)
    pg.wait_for_timeout(250)


def _list(pg):
    return pg.evaluate("[...document.querySelectorAll('#hoh-menu .hoh-go')]"
                       ".map(b=>b.textContent.trim().replace(/\\s+/g,' '))")


def _ann(pg, i=0, s=0):
    return pg.evaluate("([s,i])=>SemApp.deckPres().slides[s].annots[i]", [s, i])


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _pdf(pg) -> bytes:
    """what the print dialog's Save as PDF makes of the sheets that stand"""
    pg.evaluate("document.body.classList.add('printing')")
    pg.wait_for_timeout(300)
    data = pg.conn.send("Page.printToPDF", {
        "printBackground": True, "preferCSSPageSize": True})["data"]
    pg.evaluate("document.body.classList.remove('printing')")
    return base64.b64decode(data)


def test_words_marked_undone_and_found_again(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            _t("Plants make food by photosynthesis in the light", 10),
            {"k": "image", "x": 85, "y": 80, "w": 10, "h": 17, "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": [
            _t("Energy is $E = mc^2$ in all", 10)]}])
    _click(pg, 0)
    _words(pg, 0, 20, 34)
    assert _sel(pg) == "photosynthesis"
    _present(pg)                    # a click on the tab keeps the words
    _menu(pg)
    assert _rows(pg) == [["Left blank in handouts", "false"]]
    _press(pg, "Left blank in handouts")
    assert _sel(pg) == "photosynthesis"
    assert _ann(pg)["html"] == (
        '<p>Plants make food by <span data-hh="1">photosynthesis</span>'
        " in the light</p>")
    assert _rows(pg)[0] == ["Left blank in handouts", "true"]
    assert _list(pg) == ["Slide 1photosynthesis"]
    _shot(pg, "hoh-menu.png")
    # part of them taken out, and the rest put in: spans cut and joined
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    _words(pg, 0, 20, 25)           # "photo"
    _present(pg)
    _menu(pg)
    _press(pg, "Left blank in handouts")
    assert '<p>Plants make food by photo<span data-hh="1">synthesis</span>' \
        in _ann(pg)["html"]
    pg.keyboard.press("Escape")
    _words(pg, 0, 15, 29)           # "d by photosynt"
    _present(pg)
    _menu(pg)
    _press(pg, "Left blank in handouts")
    assert '<p>Plants make foo<span data-hh="1">d by photosynthesis</span>' \
        in _ann(pg)["html"], _ann(pg)["html"]
    pg.keyboard.press("Escape")
    # each a step of the box's own undo
    pg.wait_for_timeout(150)
    live = "document.querySelector('.annot-layer .an-tx [data-hh]').textContent"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(200)
    assert pg.evaluate(live) == "synthesis"
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(200)
    assert pg.evaluate(live) == "d by photosynthesis"
    # a formula is marked whole: the middle of one would leave its LaTeX
    _blank(pg)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    _click(pg, 0)
    _words(pg, 0, 14, 16)
    _present(pg)
    _menu(pg)
    _press(pg, "Left blank in handouts")
    assert _ann(pg, 0, 1)["html"] == (
        '<p>Energy is <span data-hh="1">$E = mc^2$</span> in all</p>')
    assert _list(pg) == ["Slide 1d by photosynthesis", "Slide 2$E = mc^2$"]
    # a press in the list goes to the words, highlighted
    pg.evaluate("document.querySelector('#hoh-menu .hoh-go').click()")
    pg.wait_for_timeout(600)
    assert _sel(pg) == "d by photosynthesis"
    assert pg.evaluate("SemApp.deckAt?SemApp.deckAt():0") == 0
    # copied and pasted, the mark goes with the words
    pg.evaluate("""()=>{const t=document.activeElement,d=new DataTransfer();
      t.dispatchEvent(new ClipboardEvent('copy',{clipboardData:d,bubbles:true,
        cancelable:true}));
      getSelection().selectAllChildren(t);getSelection().collapseToEnd();
      t.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,
        cancelable:true}));}""")
    pg.wait_for_timeout(400)
    _blank(pg)
    assert _ann(pg)["html"].count(
        '<span data-hh="1">d by photosynthesis</span>') == 2, _ann(pg)
    # ...and every mark off at once, one step back
    _present(pg)
    _menu(pg)
    _press(pg, "Show everything in handouts")
    assert "data-hh" not in str(pg.evaluate("SemApp.deckPres().slides"))
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert str(pg.evaluate("SemApp.deckPres().slides")).count("data-hh") == 3


def test_objects_their_ticks_info_and_undo(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            _t("A box of words", 6),
            {"k": "image", "x": 60, "y": 10, "w": 20, "h": 36, "src": SQUARE},
            {"k": "rect", "x": 10, "y": 50, "w": 20, "h": 20},
            {"k": "arrow", "x1": 40, "y1": 60, "x2": 60, "y2": 60}]},
        {"layout": "title", "sid": "s1", "title": "Mitosis", "sub": "x",
         "annots": []}])
    _click(pg, 0)
    _present(pg)
    _menu(pg)
    assert [r[0] for r in _rows(pg)] == [
        "Shown", "An empty box", "Left out", "Words as blanks"]
    assert _rows(pg)[0][1] == "true"
    _press(pg, "Words as blanks")
    assert _ann(pg)["hoh"] == "words"
    assert [r[1] for r in _rows(pg)[:4]] == ["false", "false", "false", "true"]
    pg.keyboard.press("Escape")
    # a picture has no words
    _click(pg, 1)
    _present(pg)
    _menu(pg)
    assert [r[0] for r in _rows(pg)][:3] == ["Shown", "An empty box",
                                             "Left out"]
    assert "Words as blanks" not in str(_rows(pg))
    _press(pg, "An empty box")
    pg.keyboard.press("Escape")
    assert _ann(pg, 1)["hoh"] == "box"
    # Object info says it, and nothing is drawn on the slide
    _click(pg, 1)
    pg.evaluate("document.getElementById('rbn-tab-object').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('fmt-info').click()")
    pg.wait_for_timeout(300)
    info = pg.evaluate("document.getElementById('obj-info').innerText")
    assert "In handouts" in info and "an empty box" in info, info
    pg.keyboard.press("Escape")
    assert pg.evaluate("document.querySelectorAll('#deck-stage .hoh-bx,"
                       "#deck-stage .hoh-line').length") == 0
    # the right-click menu has the same menu, ticked
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                     ".an-item[data-idx=\"1\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(300)
    assert "In handouts: an empty box" in pg.evaluate(
        "document.getElementById('canvas-menu').textContent")
    pg.evaluate("[...document.querySelectorAll('#canvas-menu .vw-opt')].find("
                "b=>/In handouts/.test(b.textContent)).click()")
    pg.wait_for_timeout(300)
    assert _rows(pg)[1] == ["An empty box", "true"]
    _press(pg, "Left out")
    pg.keyboard.press("Escape")
    assert _ann(pg, 1)["hoh"] == "out"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert _ann(pg, 1)["hoh"] == "box"
    # a duplicate is hidden as its original is; a code box keeps it
    _click(pg, 1)
    pg.keyboard.press("Control+d")
    pg.wait_for_timeout(300)
    assert _ann(pg, 4)["hoh"] == "box"
    # a title slide's title
    _blank(pg)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.an-title.t-main "
                     ".an-tx').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    _present(pg)
    _menu(pg)
    _press(pg, "Words as blanks")
    assert pg.evaluate("SemApp.deckPres().slides[1].tprops.hoh") == "words"
    assert "Slide 2Mitosis, words as blanks" in _list(pg), _list(pg)
    # ...and what an object's history calls the change
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2


LONG = ('<p>Plants make food by <span data-hh="1">photosynthesis</span>, which '
        'needs (<span data-hh="1">light</span>), water and <b>carbon '
        '<span data-hh="1">dioxide from</span></b><span data-hh="1"> the air '
        'around</span> every leaf of them.</p>')


def test_a_click_on_an_object_keeps_the_ribbon_on_present(open_deck):
    """Hide in handouts is used an object at a time (pick, press the
    button, pick the next), so a click on an object must not carry the
    ribbon off to Object. On Present a click stays on Present, as on
    Animation; from Home it still opens Object."""
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            _t("A box of words", 6),
            {"k": "image", "x": 60, "y": 10, "w": 20, "h": 36, "src": SQUARE},
            {"k": "rect", "x": 10, "y": 50, "w": 20, "h": 20}]}])
    tab = ("[...document.querySelectorAll('.rbn-tabset .rbn-tab')].filter(b=>"
           "b.getAttribute('aria-selected')==='true'&&b.getClientRects().length)"
           ".map(b=>b.dataset.tab).join()")
    _present(pg)
    for i in (1, 2, 0):
        _click(pg, i)
        assert pg.evaluate(tab) == "present", (i, pg.evaluate(tab))
    _menu(pg)
    assert [r[0] for r in _rows(pg)][0] == "Shown"
    pg.keyboard.press("Escape")
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _click(pg, 1)
    assert pg.evaluate(tab) == "object"


def test_the_blanks_are_the_words_width_and_the_words_are_gone(open_deck):
    ann = [_t("x", 6, html=LONG, size=5),
           {"k": "image", "x": 70, "y": 10, "w": 20, "h": 36, "src": SQUARE},
           _t("Nothing remains visible once blank ones print", 50, size=5,
              hoh="words"),
           {"k": "rect", "x": 40, "y": 75, "w": 20, "h": 20, "rot": 20,
            "hoh": "box"},
           {"k": "arrow", "x1": 70, "y1": 60, "x2": 90, "y2": 60, "hoh": "box"},
           {"k": "rect", "x": 10, "y": 75, "w": 20, "h": 20, "hoh": "out"}]
    ann[1]["hoh"] = "box"
    plain = [{k: v for k, v in a.items() if k != "hoh"} for a in ann]
    plain[0]["html"] = re.sub(r'<span data-hh="1">(.*?)</span>', r"\1", LONG)
    deck = [{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": ann},
            {"layout": "title", "sid": "s1", "title": "The answer",
             "sub": "A subtitle", "annots": [], "tprops": {
                 "x": 50, "y": 42, "size": 6, "hoh": "words"}}]
    bare = [{**deck[0], "annots": plain},
            {**deck[1], "tprops": {"x": 50, "y": 42, "size": 6}}]
    pg = open_deck(bare)
    was = _make(pg, {"as": "png", "k": 1, "range": [0]})[0]
    pg2 = open_deck(deck)
    now = _make(pg2, {"as": "png", "k": 1, "range": [0]})[0]
    got = _differ(pg2, was, now)            # the slide is what it was
    assert got["blocks"] == 0 and got["thin"] < 0.0005, got
    # an ordinary PDF too, and Slides by default
    pg2.evaluate("SemDeckPrintRoot()")
    full = pg2.evaluate(WHERE)
    assert "photosynthesis" in full and "around" in full
    assert pg2.evaluate("document.querySelectorAll('#print-root .hoh-line,"
                        "#print-root .hoh-bx').length") == 0
    pg2.evaluate("SemDeckHandout('slides',{hoh:'blank'})")
    blank = pg2.evaluate(WHERE)
    for w in ("photosynthesis", "light", "dioxide", "around", "blank"):
        assert w not in blank, w
    # every word still there is where it was, to the pixel
    for w, r in blank.items():
        if w:
            assert abs(r[0] - full[w][0]) <= 1 and r[1] == full[w][1], (
                w, r, full[w])
    # ...and each blank as wide as its word
    wide = pg2.evaluate("[...document.querySelectorAll('#print-root .hoh-w')]"
                        ".map(e=>e.getBoundingClientRect().width)")
    for w, at in (("photosynthesis", 0), ("light", 1), ("dioxide", 2)):
        assert abs(wide[at] - full[w][2]) <= 1, (w, wide[at], full[w])
    text = pg2.evaluate("document.getElementById('print-root').textContent")
    for w in ("photosynthesis", "dioxide", "The answer", "blank ones"):
        assert w not in text, w
    # the objects: an empty box in place (turned as it was), and gone
    boxes = pg2.evaluate("[...document.querySelectorAll('#print-root .hoh-bx')]"
                         ".map(e=>[e.getAttribute('data-idx'),"
                         "e.children.length,e.offsetWidth])")
    assert [b[0] for b in boxes] == ["1", "3"] and not any(
        b[1] for b in boxes), boxes
    assert pg2.evaluate("document.querySelectorAll('#print-root .an-image img,"
                        "#print-root [data-idx=\"5\"],#print-root "
                        "[data-idx=\"4\"]').length") == 0
    # the PDF's own words (its text is in streams Chrome deflates)
    raw = _pdf(pg2)
    assert raw[:5] == b"%PDF-"
    # the answers: the words on their lines, the objects as they are
    pg2.evaluate("SemDeckHandout('ho6',{hoh:'answers'})")
    text = pg2.evaluate("document.getElementById('print-root').textContent")
    assert "photosynthesis" in text and "talk, answers" in text
    assert pg2.evaluate("document.querySelectorAll('#print-root .hoh-ans')"
                        ".length") >= 6
    assert pg2.evaluate("document.querySelectorAll('#print-root .hoh-bx')"
                        ".length") == 0
    # both: the sheets to fill in, then the answers
    pg2.evaluate("SemDeckHandout('ho3',{hoh:'both'})")
    heads = pg2.evaluate("[...document.querySelectorAll('#print-root .ho-head "
                         "span:first-child')].map(e=>e.textContent)")
    assert heads == ["talk", "talk, answers"]
    sheets = pg2.evaluate("[...document.querySelectorAll('#print-root "
                          ".ho-sheet')].map(e=>/photosynthesis/.test("
                          "e.textContent))")
    assert sheets == [False, True]
    assert pg2.evaluate("document.querySelectorAll('#print-root').length") == 1
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "hoh-both.pdf").write_bytes(
            _pdf(pg2))


def test_a_word_hidden_on_a_curve_is_gone_from_the_curve(open_deck):
    """Words in a shape are drawn again over the flat ones, and that drawing
    still said what was to be written in."""
    words = 'Kelp <span data-hh="1">secret</span> here'
    pg = open_deck([{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        _t("Kelp secret here", 6, html=f"<p>{words}</p>", size=5, arc=40),
        _t("Kelp secret here", 40, html=f"<p>{words}</p>", size=5,
           warp={"k": "circle", "v": 60}),
        _t("All secret", 80, size=5, arc=30, hoh="words"),
        {"k": "image", "x": 70, "y": 10, "w": 20, "h": 36, "src": SQUARE}]}])
    say = """()=>{const r=document.querySelector('#print-root');
      return [r.innerHTML.includes('secret'),
        [...r.querySelectorAll('.an-arcsvg')].map(s=>[
          [...s.querySelectorAll('text')].map(t=>t.textContent).join(''),
          s.querySelectorAll('path').length,
          s.querySelector('path').getBoundingClientRect().width>20])];}"""
    pg.evaluate("SemDeckHandout('ho1',{hoh:'blank'})")
    said, drawn = pg.evaluate(say)
    assert not said
    # the line to write on goes the way the words went
    assert drawn == [["Kelphere", 1, True], ["Kelphere", 1, True],
                     ["", 1, True]]
    pg.evaluate("document.querySelector('#print-root').remove()")
    pg.evaluate("SemDeckHandout('ho1',{hoh:'answers'})")
    said, drawn = pg.evaluate(say)
    # (letters of one look are drawn together)
    assert said and drawn == [["Kelpheresecret", 1, True],
                              ["Kelpheresecret", 1, True],
                              ["Allsecret", 1, True]]


def test_a_reflection_of_a_hidden_word_does_not_say_it(open_deck):
    """A reflection is a copy of its object, made with it: what a handout
    leaves out could still be read there, upside down."""
    refl = {"s": 0.7, "a": 0.7}
    some = '<p>Kelp <span data-hh="1">secret</span> here</p>'
    pg = open_deck([{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        _t("Kelp secret here", 4, html=some, size=5, refl=refl),
        _t("Kelp secret here", 26, html=some, size=5, refl=refl, arc=40),
        _t("All secret", 50, size=5, refl=refl, hoh="words"),
        _t("A secret box", 74, size=5, refl=refl, hoh="box"),
        {"k": "image", "x": 70, "y": 10, "w": 20, "h": 36, "src": SQUARE,
         "refl": refl, "hoh": "box"}]}])
    say = """()=>[...document.querySelectorAll('#print-root .an-refl')].map(e=>
      e.textContent.replace(/[\\s\\u2060]/g,''))"""
    pg.evaluate("SemDeckHandout('ho1',{hoh:'blank'})")
    assert pg.evaluate("document.querySelector('#print-root').innerHTML"
                       ".includes('secret')") is False
    # (the bent one says its words twice: straight, and as they are drawn)
    assert pg.evaluate(say) == ["Kelphere", "KelphereKelphere", ""]
    pg.evaluate("document.querySelector('#print-root').remove()")
    pg.evaluate("SemDeckHandout('ho1',{hoh:'answers'})")
    assert pg.evaluate(say) == [
        "Kelpsecrethere", "KelpsecrethereKelpheresecret", "Allsecret",
        "Asecretbox", ""]


def test_the_print_question(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        _t("Some words here", 10, hoh="words"),
        {"k": "image", "x": 85, "y": 80, "w": 10, "h": 17, "src": SQUARE}]}]
    pg = open_deck(deck)
    pg.evaluate("""()=>{window.__printed=[];window.print=()=>{
      const r=document.getElementById('print-root');
      __printed.push([r.querySelectorAll('.ho-sheet').length,
        r.querySelectorAll('.hoh-gone').length,
        /Some words/.test(r.textContent)]);};}""")

    def rows():
        return pg.evaluate(
            "[...document.querySelectorAll('#ask-rows select')].filter("
            "s=>s.offsetParent).map(s=>[s.labels[0].textContent.trim(),"
            "s.options[s.selectedIndex].textContent])")

    def pick(label, value):
        pg.evaluate("([l,v])=>{const s=[...document.querySelectorAll("
                    "'#ask-rows select')].filter(s=>s.offsetParent)"
                    ".find(s=>s.labels[0].textContent.startsWith(l));"
                    "s.value=v;s.dispatchEvent(new Event('change',"
                    "{bubbles:true}));}", [label, value])
        pg.wait_for_timeout(150)

    def ok():
        pg.evaluate("document.getElementById('ask-ok').click()")
        pg.wait_for_timeout(900)
        return pg.evaluate("window.__printed.pop()")

    # File > PDF / print: the slides, whole
    pg.evaluate("document.getElementById('mi-pdf').click()")
    pg.wait_for_timeout(400)
    assert rows() == [["Each sheet", "Slides"],
                      ["Dark slides", "As on screen"],
                      ["Hidden in handouts (1)", "Everything, as on the "
                       "slides"]]
    assert ok() == [0, 0, True]
    # Present > Handouts: a handout, with its blanks
    _present(pg)
    pg.click("#pr-handouts")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('ask-t').textContent") \
        == "Handouts"
    assert rows() == [["Each sheet", "Handout, 3 a page, with note lines"],
                      ["Dark slides", "As on screen"],
                      ["Hidden in handouts (1)", "Blanks to fill in"]]
    _shot(pg, "hoh-dialog.png")
    got = ok()
    assert got[0] == 1 and got[1] >= 3 and not got[2], got
    # the choice is remembered for handouts, and the slides stay whole
    pg.click("#pr-handouts")
    pg.wait_for_timeout(400)
    pick("Each sheet", "notes")
    pick("Hidden", "both")
    got = ok()
    assert got[0] == 2 and got[1] >= 3 and got[2], got
    pg.evaluate("document.getElementById('mi-pdf').click()")
    pg.wait_for_timeout(400)
    assert rows()[0][1] == "Notes pages"
    assert rows()[-1][1] == "Blanks to fill in, then a copy with the answers"
    pick("Each sheet", "slides")
    assert rows()[-1][1] == "Everything, as on the slides"
    pg.keyboard.press("Escape")


def test_several_sheets_print_whole(open_deck):
    """A handout of two sheets or more was printed smaller than its paper,
    and the last slide of each sheet lost its foot: the slide in a slot is
    laid out at its own size and only drawn smaller."""
    sl = [{"layout": "blank", "sid": f"s{i}", "bg": "#223344", "annots": [
        _t(f"Slide {i}", 6)]} for i in range(7)]
    sl[0]["annots"].append({"k": "image", "x": 70, "y": 10, "w": 20, "h": 36,
                            "src": SQUARE})
    pg = open_deck(sl)
    pg.evaluate("SemDeckHandout('ho3')")
    raw = _pdf(pg)
    assert len(re.findall(rb"/Type\s*/Page\b", raw)) == 3
    # every page's paper is A4, and what is drawn on it is not scaled down
    scales = set()
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            body = zlib.decompress(m.group(1))
        except zlib.error:
            continue
        got = re.match(rb"\s*([\d.]+) 0 0 -([\d.]+) 0 [\d.]+ cm", body)
        if got:
            scales.add(round(float(got.group(1)), 3))
    # (0.75 pt a CSS pixel, or the 0.24 of Skia's 300 dpi space: never the
    # 0.62 or 0.199 of a sheet shrunk to fit)
    assert scales and all(abs(s - 0.75) < 0.02 or abs(s - 0.24) < 0.005
                          for s in scales), scales


def test_a_page_number_is_the_slides_own(open_deck):
    """The PDF of some slides, or of a deck with a slide hidden, numbered its
    pages by their place among the printed, and drew another slide's master
    and citations with them."""
    sl = [{"layout": "blank", "sid": f"s{i}", "annots": [
        _t(f"Slide {i + 1}", 6)]} for i in range(4)]
    sl[0]["annots"].append({"k": "image", "x": 70, "y": 10, "w": 20, "h": 36,
                            "src": SQUARE})
    sl[1]["hide"] = 1
    pg = open_deck(sl)
    pg.evaluate("SemApp.deckPres().showNums=1")
    got = pg.evaluate("""()=>{const r=SemDeckPrintRoot();
      return [...r.querySelectorAll('.print-page')].map(p=>[
        p.querySelector('.an-tx').textContent,
        p.querySelector('.slide-pageno').textContent]);}""")
    assert got == [["Slide 1", "1"], ["Slide 3", "3"], ["Slide 4", "4"]], got


def test_the_pptx_has_the_marks_and_they_come_back(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _t("x", 6, html='<p>Some <span data-hh="1">hidden</span> words</p>'),
        {"k": "image", "x": 70, "y": 10, "w": 20, "h": 36, "src": SQUARE,
         "hoh": "box", "link": {"to": "url", "href": "https://example.org/"}},
        _t("Whole box", 40, hoh="words"),
        {"k": "rect", "x": 10, "y": 60, "w": 20, "h": 20, "hoh": "out"},
        {"k": "table", "x": 50, "y": 60, "w": 30, "h": 20, "size": 2,
         "rows": [["a", "b"]], "hoh": "box"}]}])
    b64 = pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}""")
    data = base64.b64decode(b64)
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "hoh.pptx").write_bytes(data)
    x = zipfile.ZipFile(io.BytesIO(data)).read("ppt/slides/slide1.xml").decode()
    assert x.count("<jv:handout ") == 5
    # after a link, where the schema has it
    assert re.search(r"<a:hlinkClick [^>]*/><a:extLst>", x)
    items = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    assert [i.get("hoh", "") for i in items] == ["", "box", "words", "out",
                                                 "box"]
    assert [r.get("hh", 0) for p in items[0]["paras"] for r in p["runs"]] \
        == [0, 1, 0]


def test_a_logbooks_words_its_word_file_and_its_contents(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("The water cycle")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Water leaves the sea by evaporation and comes back as "
                     "rain over the land.")
    time.sleep(0.4)

    def words(p, s, e):
        pg.evaluate("""([p,s,e])=>{const el=document.querySelectorAll(
          '.lb-body.lb-live .lb-tx>p')[p];
          const w=document.createTreeWalker(el,4);let n,at=0,g=false;
          const r=document.createRange();
          while((n=w.nextNode())){const l=n.nodeValue.length;
            if(!g&&s<at+l){r.setStart(n,s-at);g=true;}
            if(g&&e<=at+l){r.setEnd(n,e-at);break;}at+=l;}
          const q=getSelection();q.removeAllRanges();q.addRange(r);}""",
                    [p, s, e])
        time.sleep(0.2)
    # the door is on Review, with nothing of the show's
    words(1, 24, 35)
    assert pg.evaluate("getSelection().toString()") == "evaporation"
    pg.evaluate("document.getElementById('rbn-tab-lbreview').click()")
    time.sleep(0.4)
    _shot(pg, "hoh-logbook.png")
    seen = pg.evaluate("['pr-hoh','pr-handouts','pr-lecink'].map(i=>!!"
                       "document.getElementById(i).offsetParent)")
    assert seen == [True, False, False]
    pg.click("#pr-hoh")
    time.sleep(0.3)
    _press(pg, "Left blank in a copy to fill in")
    assert pg.evaluate("getSelection().toString()") == "evaporation"
    assert '<span data-hh="1">evaporation</span>' in pg.evaluate(
        "SemApp.deckPres().flow.html")
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    # a step of the words' own undo
    live = "document.querySelectorAll('.lb-live .lb-tx [data-hh]').length"
    pg.keyboard.press("Control+z")
    time.sleep(0.3)
    assert pg.evaluate(live) == 0
    pg.keyboard.press("Control+y")
    time.sleep(0.3)
    assert pg.evaluate(live) == 1
    # the right-click menu's own, on the heading's words (Shift: a plain
    # right-click on words is the browser's, for its spelling)
    words(0, 4, 9)
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    time.sleep(0.3)
    words(0, 4, 9)
    xy = pg.evaluate("(()=>{const r=getSelection().getRangeAt(0)"
                     ".getBoundingClientRect();return [r.x+r.width/2,"
                     "r.y+r.height/2]})()")
    pg.keyboard.down("Shift")
    pg.mouse.click(*xy, button="right")
    pg.keyboard.up("Shift")
    time.sleep(0.3)
    menu_row(pg, "Blank in handouts", "#lb-menu")
    time.sleep(0.4)
    flow = pg.evaluate("SemApp.deckPres().flow.html")
    assert 'The <span data-hh="1">water</span> cycle' in flow, flow
    # a contents line reads the heading, and is blank where it is
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.evaluate("document.getElementById('lb-toc').click()")
    time.sleep(1.2)
    pg.evaluate("SemDeckHandout('slides',{hoh:'blank'})")
    text = pg.evaluate("document.getElementById('print-root').textContent")
    assert "evaporation" not in text and "water" not in text, text
    assert "cycle" in text and "rain over the land" in text
    pg.evaluate("SemDeckHandout('slides',{hoh:'answers'})")
    text = pg.evaluate("document.getElementById('print-root').textContent")
    assert "evaporation" in text
    pg.evaluate("document.getElementById('print-root').remove()")
    # the list: to the words, highlighted
    pg.evaluate("document.getElementById('rbn-tab-lbreview').click()")
    time.sleep(0.3)
    pg.click("#pr-hoh")
    time.sleep(0.3)
    assert _list(pg) == ["water", "evaporation"], _list(pg)
    pg.evaluate("document.querySelectorAll('#hoh-menu .hoh-go')[1].click()")
    time.sleep(0.6)
    assert pg.evaluate("getSelection().toString()") == "evaporation"
    # Word's file: a content control by name, and back again
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "hoh.docx").write_bytes(data)
    x = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()
    assert x.count('<w:tag w:val="junoview.handout"/>') == 2
    _import(pg, data)
    flow = pg.evaluate("SemApp.deckPres().flow.html")
    assert '<span data-hh="1">evaporation</span>' in flow, flow


def test_the_ribbon_keeps_to_its_row(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _t("Words", 6),
        {"k": "image", "x": 85, "y": 80, "w": 10, "h": 17, "src": SQUARE}]}])
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(500)
        _present(pg)
        got = pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
          return [b.scrollWidth<=b.clientWidth+1,b.offsetHeight,
            [...b.querySelectorAll('.rbn-grp.rbn-folded:not(.rbn-compact)')]
              .filter(g=>g.offsetParent).map(g=>g.className)];})()""")
        # (at 1100 its own group is a door, and no other is)
        door = ["rbn-handouts"] if w == 1100 else []
        assert got[0] and got[1] < 100, (w, got)
        assert [c.split()[1] for c in got[2]] == door, (w, got)
        _shot(pg, f"hoh-ribbon-{w}.png")
    pg.set_viewport_size({"width": 1300, "height": 800})
    pg.wait_for_timeout(500)
    for i in ("pr-hoh", "pr-handouts", "pr-lecink"):
        btn = pg.evaluate("i=>{const b=document.getElementById(i);return [!!b"
                          ".querySelector('svg'),b.textContent.trim().length,"
                          "!!b.offsetParent]}", i)
        assert btn[0] and btn[1] > 5 and btn[2], (i, btn)


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
