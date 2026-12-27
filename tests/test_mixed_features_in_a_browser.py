"""One feature after another, across kinds of file, in Chromium against the
real app server: a chart's numbers left half typed, objects copied off a
slide and pasted into a logbook's words, slides with captioned figures
copied, and a ribbon that describes the slide on screen.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import struct
import threading
import zlib
from contextlib import contextmanager
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import PNG, browser  # noqa: F401

# ---- the files ----


def _png(w, h):
    """a plain picture of this many pixels"""
    def part(name, body):
        return (struct.pack(">I", len(body)) + name + body
                + struct.pack(">I", zlib.crc32(name + body)))
    rows = zlib.compress((b"\0" + b"\xc8\x3c\x32" * w) * h, 9)
    size = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n" + part(b"IHDR", size) + part(b"IDAT", rows)
        + part(b"IEND", b"")).decode()


def _box(x, y, text, **more):
    return {"k": "text", "shape": "rect", "x": x, "y": y, "w": 24, "h": 12,
            "fh": 12, "size": 2.6, "text": text, "bw": 2, **more}


LISTED = ('<p>Plain <b>bold</b></p><p data-list="bullet">first</p>'
          '<p data-list="bullet">second</p>')
TALK = [
    {"layout": "blank", "sid": "s0", "trans": "fade", "adv": 4, "annots": [
        _box(6, 10, "One", oid="o0"),
        _box(50, 10, "Plain bold\nfirst\nsecond", oid="o1", html=LISTED),
        {"k": "text", "x": 6, "y": 50, "w": 50, "size": 3,
         "text": "See \\autoref{fig:red}", "oid": "o2"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 5, "y": 4, "w": 90, "text": "Title", "size": 5,
         "ph": 1, "style": "h1", "oid": "p0"},
        {"k": "image", "x": 5, "y": 22, "w": 30, "h": 40, "src": PNG,
         "fname": "red.png", "cap": "fig1", "lbl": "fig:red", "oid": "p1"},
        {"k": "text", "x": 5, "y": 66, "w": 30, "size": 2, "style": "caption",
         "text": "Figure {fig}. A reed bed", "capOf": "fig1", "oid": "p2"},
        {"k": "chart", "ct": "bar", "x": 50, "y": 22, "w": 40, "h": 40,
         "cats": ["A", "B", "C"], "oid": "p3",
         "series": [{"name": "Nests", "ys": [3, 5, 2]}]}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "table", "x": 6, "y": 10, "w": 50, "h": 30, "thead": 1,
         "grid": 1, "size": 2.2, "oid": "q0",
         "rows": [["Site", "Share"], ["North", "12"]]},
        {"k": "text", "x": 6, "y": 60, "w": 50, "h": 8, "size": 2.6,
         "text": "[@smith2020]", "oid": "q1"}]},
]
BIB = {"smith2020": {"type": "article", "author": "Smith, Jane A.",
                     "title": "On things", "year": "2020"}}
RUNNING = {"k": "text", "flow": 1, "x": 12.095238095238095,
           "y": 8.552188552188552, "w": 75.80952380952381, "h": 0,
           "fh": 82.8956228956229, "size": 1.31, "bg": 0, "lock": "pos",
           "text": "", "lh": 1.3, "paft": 0.55}


def _book(name, html, *annots):
    return {"name": name, "kind": "logbook", "page": "a4p",
            "flow": {"k": "text", "text": "x", "html": html},
            "slides": [{"layout": "blank", "panes": [],
                        "annots": [dict(RUNNING), *annots]}]}


# A picture in line with the words and, close by, one they go round on both
# sides: the line of the first would cross the second, so it goes below it,
# and that puts it on the next page. (The places are to the last decimal, as
# the editor writes them: a page a hair longer or shorter settles anyway.)
NEAR = _book(
    "near",
    "".join(f"<p>{w}</p>" for w in ("One", "Two", "Three", "", "", "Four",
                                    "Five"))
    + '<p data-al="c" data-obj="n1">\u200b</p><p></p><p>Six</p>',
    {"k": "image", "x": 26.5, "y": 26.341, "w": 47, "h": 52.14,
     "src": _png(320, 200), "oid": "n1", "wrap": "inline", "cap": "c1"},
    {"k": "text", "x": 26.5, "y": 79.481, "w": 47, "size": 1.2,
     "style": "caption", "text": "Figure {fig}. ", "capOf": "c1",
     "oid": "n3"},
    {"k": "image", "x": 35, "y": 43.371, "w": 30, "h": 13.258,
     "src": _png(320, 200), "oid": "n2", "cap": "c2"})
NEAR["slides"].append({"layout": "blank", "panes": [],
                       "annots": [dict(RUNNING)]})


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    """opens a page of the app on one of the files"""
    decks = as_presentations([
        {"name": "talk", "slides": TALK, "bib": BIB},
        _book("book", "<p>Before</p>"), NEAR,
        {"name": "other", "slides": [{"layout": "blank", "annots": []}]},
        {"name": "pad", "kind": "notes", "cards": [],
         "slides": [{"layout": "blank", "panes": [], "annots": []}]}])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{srv.server_address[1]}"

    @contextmanager
    def opened(name):
        ctx = browser.new_context(viewport={"width": 1600, "height": 950})
        ctx.grant_permissions(["clipboard-read", "clipboard-write"],
                              origin=root)
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(f"{root}/?t={st.token}", wait_until="load")
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        _open(page, name)
        try:
            yield page
            assert errs == [], errs
        finally:
            ctx.close()

    try:
        yield opened
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def pg(app):
    with app("talk") as page:
        yield page


# ---- the pointer and the keys ----


def _open(pg, name):
    pg.evaluate(f"SemApp.deckChoose('{name}')")
    pg.wait_for_function(f"SemApp.deckPres()&&SemApp.deckPres().name"
                         f"==='{name}'")
    pg.wait_for_timeout(900)


def _slides(pg):
    return pg.evaluate("SemApp.deckPres().slides")


def _at(pg):
    return pg.evaluate("SemApp.deckState().slide")


def _mid(pg, css):
    xy = pg.evaluate(
        "(q=>{const e=[...document.querySelectorAll(q)].find(e=>e.offsetWidth"
        "||e.getClientRects().length);if(!e) return null;"
        "e.scrollIntoView({block:'nearest'});"
        "const r=e.getBoundingClientRect();"
        "return [r.x+Math.min(r.width/2,60),r.y+r.height/2]})", css)
    assert xy, css
    return xy


def _click(pg, css, wait=350):
    pg.mouse.click(*_mid(pg, css))
    pg.wait_for_timeout(wait)


def _row(pg, i, *, shift=False):
    """a thumbnail pressed in the strip"""
    if shift:
        pg.keyboard.down("Shift")
    _click(pg, f'#film-list .film-row[data-idx="{i}"] .film-lbl'
           if pg.evaluate("!!document.querySelector('#film-list .film-lbl')")
           else f'#film-list .film-row[data-idx="{i}"]')
    if shift:
        pg.keyboard.up("Shift")


def _keys(pg, *keys, wait=350):
    for k in keys:
        pg.keyboard.press(k)
        pg.wait_for_timeout(wait)


def _item(i):
    return f'#deck-stage .annot-layer .an-item[data-idx="{i}"]'


def _pick(pg, slide, *idx):
    """the objects of a slide pressed one after another, Shift for the rest"""
    _row(pg, slide)
    _keys(pg, "Escape", wait=120)
    for n, i in enumerate(idx):
        if n:
            pg.keyboard.down("Shift")
        _click(pg, _item(i), wait=150)
        if n:
            pg.keyboard.up("Shift")


def _copy(pg, slide, *idx):
    _pick(pg, slide, *idx)
    _keys(pg, "Control+c", wait=450)


def _press(pg, words, box, wait=350):
    """a real press on the button of `box` with these words"""
    xy = pg.evaluate(
        "(([w,q])=>{const b=[...document.querySelectorAll(q+' button')].find("
        "e=>e.textContent.trim()===w&&e.offsetWidth);if(!b) return null;"
        "b.scrollIntoView({block:'nearest'});"
        "const r=b.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", [words, box])
    assert xy, words
    pg.mouse.click(*xy)
    pg.wait_for_timeout(wait)


def _said(pg):
    return pg.evaluate(
        "['doc-toast','deck-toast'].map(i=>document.getElementById(i))"
        ".map(e=>e&&!e.hidden?e.textContent:'').join(' ')")


def _do(pg, css, wait=450):
    """a control reached by its id, wherever the ribbon has folded it"""
    pg.evaluate("(q=>document.querySelector(q).click())", css)
    pg.wait_for_timeout(wait)


# ---- a chart's numbers ----


def _numbers(pg, slide=1):
    return [s["ys"] for a in _slides(pg)[slide]["annots"]
            if a["k"] == "chart" for s in a["series"]]


def _type_a_number(pg, v):
    """the chart's numbers window, with `v` typed over its first number"""
    _pick(pg, 1, 3)
    _do(pg, "#fmt-chart")
    if not pg.evaluate("!!document.querySelector('#chart-data')"):
        _press(pg, "Edit numbers", "body")
    xy = pg.evaluate(
        "(()=>{const t=document.querySelectorAll('#chart-data table tr')[1],"
        "e=t.children[1].querySelector('input,textarea')||t.children[1],"
        "r=e.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    _keys(pg, "Control+a", wait=80)
    pg.keyboard.type(v)
    pg.wait_for_timeout(200)


def _window(pg):
    return pg.evaluate("!!document.querySelector('#chart-data')")


def test_a_number_typed_for_a_chart_is_kept_when_its_slide_is_left(pg):
    was = _numbers(pg)
    assert was == [[3, 5, 2]]
    _type_a_number(pg, "30")
    assert _window(pg)
    _row(pg, 0)
    assert _at(pg) == 0 and not _window(pg)
    assert _numbers(pg) == [[30, 5, 2]]
    _keys(pg, "Control+z")
    assert _numbers(pg) == was
    # another file's tab, and the show
    _type_a_number(pg, "31")
    _open(pg, "other")
    assert not _window(pg)
    _open(pg, "talk")
    assert _numbers(pg) == [[31, 5, 2]]
    _type_a_number(pg, "32")
    _do(pg, "#dc-play", wait=1200)
    assert not _window(pg)
    _keys(pg, "Escape", wait=800)
    assert _numbers(pg) == [[32, 5, 2]]


def test_the_chart_window_left_as_it_was_makes_no_undo_step(pg):
    _pick(pg, 0, 0)
    _keys(pg, "ArrowRight")
    moved = _slides(pg)[0]["annots"][0]["x"]
    _pick(pg, 1, 3)
    _do(pg, "#fmt-chart")
    if not _window(pg):
        _press(pg, "Edit numbers", "body")
    assert _window(pg)
    _row(pg, 0)
    assert not _window(pg)
    _keys(pg, "Control+z")
    assert _slides(pg)[0]["annots"][0]["x"] != moved


# ---- copied off a slide, pasted among words ----


def _paste_in_book(pg):
    """the open logbook's last line, a new one under it, and the clipboard"""
    _open(pg, "book")
    _click(pg, ".lb-live .lb-tx")
    _keys(pg, "Control+End", "Enter", wait=120)
    _keys(pg, "Control+v", wait=1100)
    _keys(pg, "Control+s", wait=300)
    p = pg.evaluate("SemApp.deckPres()")
    return p["flow"].get("html") or p["flow"].get("text") or "", p


def test_a_picture_with_its_caption_goes_on_a_logbook_page_in_line(pg):
    _copy(pg, 1, 1, 2)
    words, p = _paste_in_book(pg)
    things = [a for s in p["slides"] for a in s["annots"]
              if not a.get("flow")]
    pic = next(a for a in things if a["k"] == "image")
    cap = next(a for a in things if a.get("capOf"))
    assert pic["wrap"] == "inline" and f'data-obj="{pic["oid"]}"' in words
    assert cap["capOf"] == pic["cap"] and "A reed bed" in cap["text"]
    assert "red.png" not in words and "A reed bed" not in words


def test_a_chart_goes_on_a_logbook_page_in_line(pg):
    _copy(pg, 1, 3)
    words, p = _paste_in_book(pg)
    ch = next(a for s in p["slides"] for a in s["annots"]
              if a["k"] == "chart")
    assert ch["series"][0]["ys"] == [3, 5, 2]
    assert f'data-obj="{ch["oid"]}"' in words


@pytest.mark.parametrize("what", [(1, 1), (1, 3)], ids=["picture", "chart"])
def test_words_typed_just_before_a_paste_are_a_step_of_their_own(pg, what):
    _copy(pg, *what)
    _open(pg, "book")
    _click(pg, ".lb-live .lb-tx")
    _keys(pg, "Control+End", wait=1200)
    pg.keyboard.type(" typed")
    _keys(pg, "Control+v", wait=1100)

    def now():
        p = pg.evaluate("SemApp.deckPres()")
        flow = p["flow"]
        return ("Before typed" in (flow.get("html") or flow["text"]),
                len(p["slides"][0]["annots"]) - 1)
    assert now() == (True, 1)
    _keys(pg, "Control+z", wait=600)
    assert now() == (True, 0)
    _keys(pg, "Control+z", wait=600)
    assert now() == (False, 0)
    _keys(pg, "Control+y", "Control+y", wait=600)
    assert now() == (True, 1)


def test_a_table_is_a_table_in_a_logbook(pg):
    _copy(pg, 2, 0)
    words, _ = _paste_in_book(pg)
    assert words.count("data-tbl=") == 2
    for w in ("Site", "Share", "North", "12"):
        assert f">{w}</span>" in words, w


def test_a_caption_and_a_citation_among_a_logbooks_words(pg):
    _copy(pg, 1, 2)
    words, _ = _paste_in_book(pg)
    assert "Figure 1. A reed bed" in words
    _open(pg, "talk")
    _copy(pg, 2, 1)
    words, p = _paste_in_book(pg)
    assert "[@smith2020]" in words
    assert p["bib"]["smith2020"]["title"] == "On things"


def test_a_box_keeps_its_bold_and_its_list_in_a_logbook(pg):
    _copy(pg, 0, 1)
    words, _ = _paste_in_book(pg)
    assert "<b>bold</b>" in words
    assert words.count('data-list="bullet"') == 2


def test_a_slide_pasted_in_a_logbook_gives_the_words_on_it(pg):
    _row(pg, 1)
    _keys(pg, "Escape", wait=120)
    _row(pg, 1)
    _keys(pg, "Control+c", wait=450)
    words, _ = _paste_in_book(pg)
    assert "Figure 1. A reed bed" in words
    assert "Title" not in words and "red.png" not in words


def test_a_slide_with_no_words_leaves_a_logbooks_words_alone(pg):
    _open(pg, "other")
    _row(pg, 0)
    _keys(pg, "Control+c", wait=450)
    words, _ = _paste_in_book(pg)
    assert "Junoview" not in words and "Before" in words


def _notes(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.jn-card')].map(e=>"
        "[e.innerText.replace(/\\s+/g,' ').trim(),"
        "e.querySelectorAll('img').length])")


def test_things_pasted_on_a_notes_page(pg):
    """a picture with its caption is a note with both; a chart, which a note
    does not hold, is not a note of made-up words"""
    _copy(pg, 1, 1, 2)
    _open(pg, "pad")
    _keys(pg, "Control+v", wait=900)
    assert _notes(pg) == [["Figure 1. A reed bed", 1]]
    _open(pg, "talk")
    _copy(pg, 1, 3)
    _open(pg, "pad")
    _keys(pg, "Control+v", wait=600)
    assert _notes(pg) == [["Figure 1. A reed bed", 1]]
    assert "What you copied has no words to paste here" in _said(pg)


def test_things_pasted_in_a_note_being_written(pg):
    _copy(pg, 1, 1, 2)
    _open(pg, "pad")
    _press(pg, "Take a note", "body", wait=600)
    pg.keyboard.type("Seen ")
    _keys(pg, "Control+v", wait=900)
    _keys(pg, "Escape", wait=600)
    assert _notes(pg) == [["Seen Figure 1. A reed bed", 1]]


def test_a_chart_pasted_while_typing_on_a_slide_goes_on_the_slide(pg):
    _copy(pg, 1, 3)
    _row(pg, 0)
    _keys(pg, "Escape", wait=120)
    x, y = _mid(pg, _item(0))
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    _keys(pg, "Control+End", wait=80)
    pg.keyboard.type(" more")
    _keys(pg, "Control+v", wait=900)
    got = _slides(pg)[0]["annots"]
    assert [a["k"] for a in got].count("chart") == 1
    assert got[0]["text"] == "One more"
    _keys(pg, "Control+z", wait=500)
    got = _slides(pg)[0]["annots"]
    assert [a["k"] for a in got] == ["text"] * 3
    assert got[0]["text"] == "One more"


# ---- a logbook page that has to come to rest ----


def test_a_picture_in_line_near_one_the_words_go_round_comes_to_rest(app):
    look = ("(()=>{const t=document.querySelector('.lb-live .lb-tx');"
            "return [t?t.innerText.replace(/\\s+/g,' ').trim():null,"
            "SemApp.deckPres().slides.map(s=>s.annots.map(a=>"
            "[a.oid||a.k,Math.round(a.y*10)]))]})()")
    with app("near") as pg:
        pg.wait_for_timeout(1000)
        words, at = pg.evaluate(look)
        assert words == "One Two Three Four Five Six"
        # the picture in line is on the page after the other one
        assert [[a[0] for a in s if a[0] in ("n1", "n2")] for s in at] \
            == [["n2"], ["n1"]]
        pg.wait_for_timeout(600)
        assert pg.evaluate(look) == [words, at]


# ---- slides with a captioned figure, copied ----


def _captions(pg):
    """what the captions say, slide by slide, as they are drawn"""
    out = []
    for i in range(len(_slides(pg))):
        pg.evaluate(f"SemApp.deckGo({i})")
        pg.wait_for_timeout(250)
        out += pg.evaluate(
            "[...document.querySelectorAll('#deck-stage .annot-layer .an-tx')]"
            ".map(e=>e.innerText.trim()).filter(t=>/^(Figure|See)/.test(t))")
    return out


REST = ["See Figure 1", "Figure 1. A reed bed"]


def test_a_duplicated_slides_figure_has_a_number_of_its_own(pg):
    assert _captions(pg) == REST
    _row(pg, 1)
    _keys(pg, "Escape", wait=120)
    _row(pg, 1)
    _keys(pg, "Control+d", wait=500)
    assert _captions(pg) == [*REST, "Figure 2. A reed bed"]
    a, b = (next(x for x in s["annots"] if x.get("cap"))
            for s in _slides(pg)[1:3])
    assert a["cap"] != b["cap"] and not b.get("lbl")
    _keys(pg, "Control+z")
    assert _captions(pg) == REST


def test_a_slide_copied_and_pasted_and_one_cut_and_pasted(pg):
    _row(pg, 1)
    _keys(pg, "Escape", wait=120)
    _row(pg, 1)
    _keys(pg, "Control+c", "Control+v", wait=500)
    assert _captions(pg) == [*REST, "Figure 2. A reed bed"]
    _keys(pg, "Control+z")
    _row(pg, 1)
    _keys(pg, "Control+x", wait=500)
    _row(pg, 0)
    _keys(pg, "Control+v", wait=500)
    assert _captions(pg) == REST


def test_several_thumbnails_duplicated_at_once(pg):
    _row(pg, 0)
    _row(pg, 2, shift=True)
    _keys(pg, "Control+d", wait=600)
    s = _slides(pg)
    assert len(s) == 6
    assert _captions(pg) == [*REST, "See Figure 1", "Figure 2. A reed bed"]
    lbls = [a["lbl"] for x in s for a in x["annots"] if a.get("lbl")]
    assert lbls == ["fig:red"]
    _keys(pg, "Control+z")
    assert len(_slides(pg)) == 3 and _captions(pg) == REST


def test_a_new_version_of_a_slide_keeps_its_figures_number(pg):
    _row(pg, 1)
    _keys(pg, "Escape", wait=120)
    _row(pg, 1)
    _press(pg, "New version", "#edit-tools", wait=600)
    s = _slides(pg)
    assert len(s) == 4 and s[1]["alt"] == s[2]["alt"]
    assert _captions(pg) == [*REST, "Figure 1. A reed bed"]


# ---- the ribbon says what the slide on screen has ----


def test_the_animation_tab_follows_the_slide_on_screen(pg):
    look = ("(()=>[document.querySelector('#adv-s').value,"
            "[...document.querySelectorAll('[id^=\"trans-\"]"
            "[aria-pressed=\"true\"]')].map(e=>e.id).join(' ')])()")
    _row(pg, 1)
    _keys(pg, "Escape", wait=120)
    for i, want in ((0, ["4", "trans-fade"]), (1, ["", "trans-cut"]),
                    (0, ["4", "trans-fade"]), (2, ["", "trans-cut"])):
        _row(pg, i)
        assert pg.evaluate(look) == want, i
