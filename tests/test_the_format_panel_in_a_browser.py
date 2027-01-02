# ruff: noqa: F811
"""The Format panel in Chromium: what it shows, what it changes, and undo.

Every setting of what is selected is in one panel, in parts, and a change
goes to the highlighted words, to the box, or to each thing selected. What
only a page can show is here: that a press leaves the caret and the
highlight where they were, that a slider is one step of undo, and that a
box's own undo and the file's go back together, whatever the order words and
box were changed in.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

ITEM = ".annot-layer .an-item[data-idx=\"{}\"]"


def _box(y, text, **more):
    return {"k": "text", "x": 8, "y": y, "w": 60, "size": 4, "bg": 0,
            "text": text, **more}


PIC = {"k": "image", "x": 74, "y": 6, "w": 20, "h": 35.5, "src": SQUARE}


def _deck(*things):
    return [{"layout": "blank", "sid": "s0", "annots": [*things, PIC]}]


def _annots(pg):
    at = pg.evaluate("SemApp.deckState().slide")
    return pg.evaluate("SemApp.deckPres().slides")[at]["annots"]


def _said(pg, i):
    """What the file says of object i, without the name a drawing gives."""
    a = dict(_annots(pg)[i])
    a.pop("oid", None)
    return a


def _at(pg, x, y):
    """A press at x, y percent of the page."""
    r = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document.querySelector("
                    "'.annot-layer').getBoundingClientRect())")
    pg.mouse.click(r[0] + r[2] * x / 100, r[1] + r[3] * y / 100)
    pg.wait_for_timeout(350)


def _mark(pg, i, start, end):
    """Into box i, with these of its letters highlighted."""
    if not pg.evaluate("!!document.querySelector('.annot-layer "
                       "[contenteditable=true]')"):
        _blank(pg)
        _click(pg, i)
        _click(pg, i)
    pg.evaluate("""([at,a,b])=>{const t=document.querySelector(
      at+' .an-tx');t.focus();
      const w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT),
        r=document.createRange();let n,p=0,on=0;
      while(n=w.nextNode()){const l=n.length;
        if(!on&&a<p+l){r.setStart(n,a-p);on=1;}
        if(b<=p+l){r.setEnd(n,b-p);break;}
        p+=l;}
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""",
                [ITEM.format(i), start, end])
    pg.wait_for_timeout(200)


def _open(pg):
    if not pg.evaluate("(e=>!!e&&!e.hidden)(document.getElementById"
                       "('fmtpane'))"):
        pg.click('.pane-tab[data-pane="fmtpane"]')
        pg.wait_for_timeout(250)


def _parts(pg):
    return pg.evaluate("[...document.querySelectorAll('.fmp-sec')]"
                       ".filter(e=>e.offsetHeight).map(e=>e.dataset.sec)")


def _unfold(pg, sec):
    at = f".fmp-sec[data-sec={sec}]"
    if pg.get_attribute(at + ">.fmp-h", "aria-expanded") != "true":
        pg.click(at + ">.fmp-h")
        pg.wait_for_timeout(200)
    return at


def _tile(pg, sec, name):
    """Press what says `name` in one part of the panel."""
    at = _unfold(pg, sec)
    xy = pg.evaluate("""([at,name])=>{const b=[...document.querySelectorAll(
      at+' button')].find(b=>b.getClientRects().length
        &&(b.querySelector('.fmp-name')||b).textContent.trim()===name);
      b.scrollIntoView({block:'center'});const r=b.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", [at, name])
    pg.mouse.click(*xy)
    pg.wait_for_timeout(250)


def _slider(pg, sec, name):
    at = _unfold(pg, sec)
    return pg.evaluate("""([at,name])=>{const s=[...document.querySelectorAll(
      at+' input[type=range]')].find(e=>(e.getAttribute('aria-label')||'')
        .startsWith(name));
      s.scrollIntoView({block:'center'});const r=s.getBoundingClientRect(),
        f=(+s.value-+s.min)/(+s.max-+s.min);
      return [r.x+8,r.y+r.height/2,r.width-16,f];}""", [at, name])


def _drag(pg, sec, name, to):
    """A slider's knob pulled to `to` of its way, in several moves."""
    x, y, w, f = _slider(pg, sec, name)
    pg.mouse.move(x + w * f, y)
    pg.mouse.down()
    for k in range(1, 6):
        pg.mouse.move(x + w * (f + (to - f) * k / 5), y)
        pg.wait_for_timeout(30)
    pg.mouse.up()
    pg.wait_for_timeout(250)


def _keys(pg, keys, n=1):
    for _ in range(n):
        pg.keyboard.press(keys)
        pg.wait_for_timeout(200)


def _steps(pg, i, *does):
    """Each change done, then undone one at a time, then done again: every
    state is the one that was there, and nothing takes two presses."""
    states = [_said(pg, i)]
    for do in does:
        do()
        states.append(_said(pg, i))
        assert states[-1] != states[-2]
    for was in reversed(states[:-1]):
        _keys(pg, "Control+z")
        assert _said(pg, i) == was
    for now in states[1:]:
        _keys(pg, "Control+y")
        assert _said(pg, i) == now
    return states


def test_what_is_selected_has_its_parts(open_deck):
    pg = open_deck(_deck(
        _box(6, "Some words"),
        {"k": "arrow", "x1": 10, "y1": 60, "x2": 40, "y2": 60},
        {"k": "rect", "shape": "star", "x": 50, "y": 50, "w": 16, "h": 28,
         "fill": 1, "fillc": "#9cc4ee"}))
    _click(pg, 0)
    # from the menu a right-click opens
    pg.click(ITEM.format(0), button="right")
    pg.wait_for_timeout(250)
    pg.evaluate("[...document.querySelectorAll('.cm-list .cm-w')]"
                ".find(b=>b.textContent==='Format').click()")
    pg.wait_for_timeout(300)
    words = _parts(pg)
    assert words[:5] == ["words", "shape", "para", "list", "highlight"]
    assert {"fill", "outline", "effects", "place"} <= set(words)
    _blank(pg)                  # (the small bar over the words goes)
    assert _parts(pg) == []
    _at(pg, 25, 60)
    assert _parts(pg) == ["outline", "ends", "effects", "place"]
    _click(pg, 2)
    assert _parts(pg) == ["form", "fill", "outline", "effects", "place"]
    _click(pg, 3)
    assert _parts(pg) == ["picture", "outline", "effects", "place"]


def _top(pg):
    """The part at the top of the panel's view, how far down its heading is,
    and how much of it has gone by."""
    return pg.evaluate("""()=>{const b=document.getElementById(
        'fmtpane-body').getBoundingClientRect().top,
      s=[...document.querySelectorAll('.fmp-sec')].find(
        e=>e.getBoundingClientRect().bottom>b+1);
      return [s.dataset.sec,Math.round(s.querySelector('.fmp-h')
        .getBoundingClientRect().top-b),
        Math.round(b-s.getBoundingClientRect().top)];}""")


def _wind(pg, sec, by):
    """The panel scrolled to this far into one of its parts."""
    pg.evaluate("""([sec,by])=>{const b=document.getElementById(
        'fmtpane-body');b.scrollTop+=document.querySelector(
        `.fmp-sec[data-sec=${sec}]`).getBoundingClientRect().top
        -b.getBoundingClientRect().top+by;}""", [sec, by])
    pg.wait_for_timeout(100)


def test_a_list_s_points_come_first(open_deck):
    """Of a list the points are the first thing in the panel. What the panel
    itself makes a list of keeps its parts where they are, under the pointer,
    for as long as it is selected."""
    pg = open_deck(_deck(
        _box(6, "One\nTwo", html='<p data-list="bullet">One</p>'
             '<p data-list="bullet">Two</p>'),
        _box(40, "Plain words"), _box(70, "More words")))
    _click(pg, 0)
    _open(pg)
    assert _parts(pg)[:3] == ["list", "words", "shape"]
    assert _top(pg) == ["list", 0, 0]
    _blank(pg)
    _click(pg, 1)
    plain = ["words", "shape", "para", "list"]
    assert _parts(pg)[:4] == plain
    points = ("Math.round(document.querySelector('.fmp-sec[data-sec=list]')"
              ".getBoundingClientRect().top)")
    _wind(pg, "list", -60)
    was = pg.evaluate(points)
    pg.mouse.click(*pg.evaluate(
        "(r=>[r.x+r.width/2,r.y+r.height/2])([...document.querySelectorAll("
        "'.fmp-sec[data-sec=list] .fmp-tile')].find(e=>/Ticks/.test("
        "e.textContent)).getBoundingClientRect())"))
    pg.wait_for_timeout(300)
    assert "data-list" in _said(pg, 1)["html"]
    assert pg.evaluate(points) == was
    _click(pg, 1)                       # into its words
    assert _parts(pg)[:4] == plain
    _blank(pg)
    _click(pg, 1)
    assert _parts(pg)[0] == "list"
    # the ribbon is not in the panel, so the points come up at once
    _blank(pg)
    _click(pg, 2)
    assert _parts(pg)[:4] == plain
    pg.mouse.move(400, 500)
    pg.evaluate("document.getElementById('fmt-bullets').click()")
    pg.wait_for_timeout(300)
    assert _parts(pg)[0] == "list"


def test_the_panel_stays_at_the_part_it_is_at(open_deck):
    """Another thing selected, or a part shut, leaves the same part at the
    top of the view, and a part's heading stays in view over its rows."""
    pg = open_deck(_deck(
        _box(6, "One", html='<p data-list="bullet">One</p>'),
        _box(84, "Plain words")))
    pg.set_viewport_size({"width": 1280, "height": 560})
    pg.wait_for_timeout(500)
    _click(pg, 0)
    _open(pg)
    _wind(pg, "fill", 30)
    assert _top(pg) == ["fill", 0, 30]
    _at(pg, 30, 87)                     # a box with no list in it
    assert _parts(pg)[0] == "words" and _top(pg) == ["fill", 0, 30]
    _blank(pg)
    assert _parts(pg) == []
    _click(pg, 0)
    assert _parts(pg)[0] == "list" and _top(pg) == ["fill", 0, 30]
    _blank(pg)
    _click(pg, 2)                       # a picture, which has no fill
    assert _top(pg) == ["picture", 0, 0]
    _wind(pg, "picture", 120)
    assert _top(pg) == ["picture", 0, 120]
    for shut in (True, False):
        pg.click(".fmp-sec[data-sec=picture]>.fmp-h")
        pg.wait_for_timeout(250)
        assert pg.evaluate("document.querySelector('.fmp-sec[data-sec=picture"
                           "]').classList.contains('shut')") == shut
        assert _top(pg) == ["picture", 0, 0]


@pytest.mark.parametrize("width", [1320, 1366, 1440])
def test_its_button_is_on_the_view_tab_of_a_laptop(open_deck, width):
    """View's panels are buttons on the row at a laptop's width, this one
    among them, and none of them gave its place up for it."""
    pg = open_deck(_deck(_box(6, "Some words")))
    pg.set_viewport_size({"width": width, "height": 768})
    pg.wait_for_timeout(500)
    pg.click("#rbn-tab-view")
    pg.wait_for_timeout(300)
    assert pg.evaluate("""()=>['vw-files','vw-format','objects-btn',
      'notes-btn','vw-linked-pane','comments-btn'].filter(
      id=>!document.getElementById(id).getClientRects().length)""") == []
    for up in (True, False):
        pg.click("#vw-format")
        pg.wait_for_timeout(300)
        assert pg.evaluate("!document.getElementById('fmtpane').hidden") == up
        assert pg.get_attribute("#vw-format", "aria-pressed") \
            == str(up).lower()


def test_a_slider_on_a_picture_is_one_step_of_undo(open_deck):
    pg = open_deck(_deck())
    _click(pg, 0)
    _open(pg)
    _drag(pg, "picture", "Brightness", .8)
    assert _said(pg, 0)["pfx"]["b"] > 20
    _keys(pg, "Control+z")
    assert "pfx" not in _said(pg, 0)


def test_several_things_take_a_change_together(open_deck):
    pg = open_deck(_deck(_box(6, "One"), _box(30, "Two")))
    _click(pg, 0)
    _click(pg, 1, shift=True)
    _open(pg)
    _tile(pg, "effects", "Soft shadow")
    assert [bool(_said(pg, i).get("shadow")) for i in range(3)] == [
        True, True, False]
    _keys(pg, "Control+z")
    assert not any(_said(pg, i).get("shadow") for i in range(3))


def test_undo_goes_back_a_change_at_a_time_through_words_and_box(open_deck):
    """Words and their box changed in turn, which is two lists of undo: the
    box's own while it is open, and the file's."""
    pg = open_deck(_deck(_box(6, "One two three four")))
    _mark(pg, 0, 4, 10)
    _open(pg)
    states = _steps(
        pg, 0,
        lambda: (_mark(pg, 0, 4, 10), pg.click("#fmt-bold"),
                 pg.wait_for_timeout(200)),
        # (a span inside the bold, and bold words left beside it)
        lambda: (_mark(pg, 0, 4, 7), _tile(pg, "highlight", "Pen")),
        # the whole box, which is drawn anew under the caret
        lambda: _tile(pg, "para", "Shrink words"),
        lambda: (_mark(pg, 0, 0, 7), _tile(pg, "words", "Neon")),
        lambda: (_keys(pg, "ArrowRight"), pg.keyboard.type("xy"),
                 pg.wait_for_timeout(1100)),
        lambda: _tile(pg, "para", "Right"))
    assert states[-1]["text"] == "One twoxy three four"
    assert states[2]["html"].count("<b>") == 2


def test_what_was_undone_in_the_box_stays_undone(open_deck):
    pg = open_deck(_deck(_box(6, "One two three")))
    _mark(pg, 0, 4, 7)
    _open(pg)
    was = _said(pg, 0)
    _tile(pg, "words", "Shadow")
    _keys(pg, "Control+z")
    assert _said(pg, 0) == was
    _tile(pg, "para", "Shrink words")
    _keys(pg, "Control+z", 3)
    assert _said(pg, 0) == was


def test_a_look_taken_off_words_that_have_none_is_no_step(open_deck):
    pg = open_deck(_deck(_box(6, "One two three")))
    _mark(pg, 0, 0, 3)
    _open(pg)
    was = _said(pg, 0)
    _tile(pg, "highlight", "Wavy")
    _mark(pg, 0, 8, 13)
    _tile(pg, "highlight", "None")
    _keys(pg, "Control+z")
    assert _said(pg, 0) == was


def test_bold_for_the_whole_box_takes_the_words_own_off(open_deck):
    pg = open_deck(_deck(_box(6, "One two three",
                              html="<p><b>One</b> two three</p>")))
    _mark(pg, 0, 6, 6)          # a caret, and nothing highlighted
    _open(pg)
    was = _said(pg, 0)
    _tile(pg, "words", "Bold")
    now = _said(pg, 0)
    assert now["b"] == 1 and "<b>" not in (now.get("html") or "")
    _blank(pg)                  # the box left: nothing of the old comes back
    assert _said(pg, 0) == now
    _keys(pg, "Control+z")
    assert _said(pg, 0) == was


@pytest.mark.parametrize("key,button,tag", [
    ("u", "#fmt-under", "u"), ("strike", "#fmt-strike", "s")])
def test_some_words_without_the_line_the_box_has(open_deck, key, button, tag):
    pg = open_deck(_deck(_box(6, "Under line here", **{key: 1})))
    _mark(pg, 0, 0, 5)
    states = _steps(pg, 0, lambda: (pg.click(button),
                                    pg.wait_for_timeout(250)))
    assert states[0][key] == 1
    assert not states[1].get(key)
    assert states[1]["html"] == f"<p>Under<{tag}> line here</{tag}></p>"


def test_a_list_s_first_number_is_one_step(open_deck):
    pg = open_deck(_deck(_box(
        6, "a\nb\nc", html="".join(
            f'<p data-list="number">{w}</p>' for w in "abc"))))
    _click(pg, 0)
    _open(pg)
    was = _said(pg, 0)
    at = _unfold(pg, "list")
    for said in ("4", "7"):
        pg.evaluate("""([at])=>{const n=[...document.querySelectorAll(
          at+' input[type=number]')].find(e=>/^Start/.test(
            e.getAttribute('aria-label')||''));
          n.scrollIntoView({block:'center'});n.select();n.focus();}""", [at])
        pg.keyboard.type(said)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(250)
        assert f'data-start="{said}"' in _said(pg, 0)["html"]
    _blank(pg)
    _keys(pg, "Control+z")
    assert 'data-start="4"' in _said(pg, 0)["html"]
    _keys(pg, "Control+z")
    assert _said(pg, 0) == was


def test_a_cell_stays_chosen_when_its_change_is_undone(open_deck):
    pg = open_deck(_deck({"k": "table", "x": 6, "y": 10, "w": 50, "head": 1,
                          "rows": [["a", "b"], ["1", "2"], ["3", "4"]]}))
    _click(pg, 0)
    _open(pg)
    xy = pg.evaluate("(r=>[r.x+r.width/2,r.y+r.height/2])([...document"
                     ".querySelectorAll('.annot-layer td')].find(e=>"
                     "e.textContent.trim()==='2').getBoundingClientRect())")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)
    assert "cells" in _parts(pg)
    was = _said(pg, 0)
    _tile(pg, "cells", "Bold")
    assert _said(pg, 0) != was
    _keys(pg, "Control+z")
    assert _said(pg, 0) == was
    assert "cells" in _parts(pg)


def test_a_slider_leaves_the_words_to_the_ribbon(open_deck):
    """A slider closes the box being typed in. The ribbon and the small
    toolbar, pressed next, find the highlighted words as they were, and
    Escape goes back to them; only a press on the page is the whole box's."""
    pg = open_deck(_deck(_box(6, "One two three")))
    _mark(pg, 0, 4, 7)
    _open(pg)
    _drag(pg, "words", "Size of the words", 0.3)
    assert not pg.evaluate("!!document.querySelector('.annot-layer "
                           "[contenteditable=true]')")
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(200)
    assert pg.evaluate("getSelection().toString()") == "two"
    pg.click("#fmt-bold")
    pg.wait_for_timeout(250)
    _drag(pg, "words", "Size of the words", 0.5)
    _keys(pg, "Escape")
    assert pg.evaluate("getSelection().toString()") == "two"
    _blank(pg)
    said = _said(pg, 0)
    assert not said.get("b") and said["html"].count("<b>") == 1
    words = said["html"].replace("</span>", "").replace("</b>", "|")
    assert words.startswith("<p>One ") and words.endswith("two| three</p>")


def test_the_bar_over_the_words_opens_it(open_deck):
    """Format, on the bar that floats by highlighted words, opens the panel
    for those words, and is gone while the panel is there. So is the bubble
    the bar comes from, which says Format too."""
    pg = open_deck(_deck(_box(10, "One two three")))
    bub = pg.locator("#mini-bubble")
    pg.evaluate("localStorage.removeItem('jv-mini-pin')")
    _mark(pg, 0, 4, 7)
    assert bub.is_visible()
    pg.click("#mini-bubble")
    pg.click(".mini-all")
    pg.wait_for_timeout(400)
    assert not bub.is_visible()
    assert pg.inner_text(".fmp-sec[data-sec=words] .fmp-note").endswith(
        "\u201ctwo\u201d")
    _tile(pg, "words", "Bold")
    assert pg.locator(".mini-all").is_visible() is False
    _blank(pg)
    assert "One <b>two</b> three" in _said(pg, 0)["html"]
    _click(pg, 0)
    assert not bub.is_visible()
    pg.click("#fmtpane-close")
    pg.wait_for_timeout(400)
    assert bub.is_visible()


def test_a_title_has_only_what_works_on_it(open_deck):
    """A title slide's own title is as big as its words and has no lock, no
    place in a pile and nothing to line up by: none of those is shown."""
    pg = open_deck([{"layout": "title", "sid": "s0", "title": "A talk",
                     "sub": "By me", "annots": [PIC]}])
    _open(pg)
    for idx, name in (("t", "Title"), ("s", "Subtitle")):
        _blank(pg)
        _click(pg, idx)
        assert pg.inner_text("#fmtpane-who") == name
        assert _parts(pg) == ["words", "effects", "place"]
        at = _unfold(pg, "place")
        assert pg.evaluate(
            "at=>[...document.querySelectorAll(at+' input,'+at+' button')]"
            ".filter(e=>!e.closest('.fmp-h')&&e.getClientRects().length)"
            ".map(e=>e.getAttribute('aria-label')||e.textContent)", at) == [
                "Angle", "Angle, in degrees"]


def test_words_in_a_shape_are_typed_flat(open_deck):
    """A double-click on words that bend lays them flat to type in, and they
    bend again once the box is left."""
    pg = open_deck(_deck(
        _box(10, "Round we go", arc=40),
        _box(40, "Up and down", warp={"k": "wave", "v": 50})))
    for i, said in ((0, "Round we go on"), (1, "Up and down on")):
        _blank(pg)
        r = pg.locator(ITEM.format(i)).bounding_box()
        pg.mouse.dblclick(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        pg.wait_for_timeout(300)
        flat = pg.evaluate("at=>getComputedStyle(document.querySelector("
                           "at+' .an-tx')).visibility", ITEM.format(i))
        assert flat == "visible"
        pg.keyboard.press("End")
        pg.keyboard.type(" on")
        _blank(pg)
        assert _said(pg, i)["text"] == said
        assert pg.evaluate("at=>document.querySelector(at+' .an-arcsvg')"
                           ".textContent.replace(/\\s+/g,'')",
                           ITEM.format(i)) == said.replace(" ", "")


def test_a_press_in_the_panel_ends_the_picking_of_a_colour(open_deck):
    """Waiting for a colour to be pointed at in the picture, a press on
    another setting is for that setting."""
    pg = open_deck(_deck(_box(10, "One")))
    _open(pg)
    _click(pg, 1)
    at = _unfold(pg, "picture")
    pg.click(at + " .fmp-more:has-text('Recolour')")
    pg.wait_for_timeout(200)
    _tile(pg, "picture", "Pick from the picture")
    assert pg.locator(".pfx-picking").count() == 1
    _tile(pg, "picture", "Sepia")
    assert pg.locator(".pfx-picking").count() == 0
    assert _said(pg, 1)["pfx"]["du"]


def test_the_panel_comes_back_when_a_pane_over_it_closes(open_deck):
    """A chart's steps and a flip book's pages open in the panel's place and
    give it back. A press on another tab, or the panel's own way out, is for
    good."""
    pg = open_deck(_deck(
        {"k": "chart", "ct": "bar", "x": 5, "y": 8, "w": 30, "h": 40,
         "cats": ["a", "b"], "series": [{"name": "Heat", "ys": [3, 5]}]},
        {"k": "flip", "fid": "f1", "x": 40, "y": 8, "w": 25, "h": 40,
         "at": 0, "frames": [{"k": "image", "src": SQUARE},
                             {"k": "image", "src": SQUARE}]}))

    def up():
        return pg.evaluate("[...document.querySelectorAll('.selpane')].filter("
                           "e=>e.offsetWidth).map(e=>e.id)")

    def over(i, sec, name):
        _blank(pg)
        _click(pg, i)
        _tile(pg, sec, name)

    _open(pg)
    for i, sec, name, pane in ((0, "chart", "What it turns into",
                                "chartpane"),
                               (1, "picture", "Pages", "flippane")):
        over(i, sec, name)
        assert up() == [pane]
        pg.click(f"#{pane}-close")
        pg.wait_for_timeout(250)
        assert up() == ["fmtpane"]
    over(0, "chart", "What it turns into")
    pg.click('.pane-tab[data-pane="selpane"]')
    pg.wait_for_timeout(250)
    assert up() == ["selpane"]
    pg.click('.pane-tab[data-pane="selpane"]')
    pg.wait_for_timeout(250)
    assert up() == []
    _open(pg)
    assert up() == ["fmtpane"]
    pg.click("#fmtpane-close")
    pg.wait_for_timeout(250)
    assert up() == []
