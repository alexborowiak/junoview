# ruff: noqa: F811
"""Something else on a click between two of the steps an object turns into
(47c, 47f; `at`, DECK-FORMAT.md), in Chromium against the real app:

* the Animation pane moves any row between any two, a step like the rest, and
  puts the steps back together; a row dragged; one Ctrl+Z each;
* the show, its presenter's window, the Story and an exported page have the
  clicks in that order, and with the animations skipped the steps are one
  after another;
* a mark put on while a step is lit comes before the next step;
* steps added, taken out and swapped, and steps made by code, keep the clicks
  there are; a copy has them too;
* PowerPoint has each on its click.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from app_browser_helpers import pptx_clicks, pptx_of
from helpers_steps_pane import (
    cards,
    code,
    made,
    press,
    says,
    take,
    tile,
    type_code,
)
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_chart_steps_in_a_browser import _chart, _seen
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _deck,
    _next,
    _present,
    _sh,
    _tab,
    _undo,
)
from test_the_story_builds_in_a_browser import _click as _on_stage

FADE = {"type": "fade"}
WORDS = {"k": "text", "oid": "w", "x": 60, "y": 12, "w": 34, "h": 10,
         "bg": 0, "text": "North is ahead", "anim": {**FADE, "order": 1}}
LINE, PIE = {"ct": "line", "dur": 0.1}, {"ct": "pie", "dur": 0.1}


def _slide(*more, states=(LINE, PIE), **k):
    """a chart that arrives, turns into a line and then a pie, and words
    after it"""
    return _deck(_chart(oid="c", anim={**FADE, "order": 0},
                        states=[dict(s) for s in states]),
                 dict(WORDS), *more, **k)


ROWS = """()=>[...document.querySelectorAll('#animpane-body .anim-step')]
  .map(r=>[r.querySelector('.anim-num').textContent,
    r.querySelector('.anim-name').textContent])"""


def _pane(pg):
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_selector("#animpane-body .anim-step")
    return _rows(pg)


def _rows(pg):
    """[the click, what happens on it] of each row"""
    return [f"{n} {w}" for n, w in pg.evaluate(ROWS)]


ROW = """const row=has=>[...document.querySelectorAll(
  '#animpane-body .anim-step')].find(x=>x.querySelector('.anim-name')
    .textContent.includes(has));
  const btn=(has,w)=>[...row(has).querySelectorAll('button')].find(
    b=>b.textContent.includes(w));"""


def _push(pg, has, word):
    """that button on the row that says so"""
    pg.evaluate("([has,w])=>{" + ROW + "const b=btn(has,w);"
                "if(!b||b.disabled) throw new Error('no '+w+' on '+has);"
                "b.click();}", [has, word])
    pg.wait_for_timeout(300)


def _dead(pg, has):
    """the buttons of that row that cannot be pressed"""
    return pg.evaluate("has=>{" + ROW + "return [...row(has)"
                       ".querySelectorAll('button')].filter(b=>b.disabled)"
                       ".map(b=>b.textContent.trim());}", has)


def _ats(pg, i=0):
    """the click each step of it names, None for one that names none"""
    return [s.get("at") for s in _a(pg, i)["states"]]


RUN = ["1 Chart: bar, 2 series", "2 Turns into: line", "3 Turns into: pie",
       "4 North is ahead"]
BETWEEN = ["1 Chart: bar, 2 series", "2 Turns into: line",
           "3 North is ahead", "4 Turns into: pie, Chart: bar, 2 series"]


def test_the_pane_moves_a_click_between_two_steps(open_deck):
    pg = open_deck(_slide())
    assert _pane(pg) == RUN
    # nothing to press that would change nothing: the first comes straight
    # after the chart, and two steps swapped are the same two steps
    assert _dead(pg, "Turns into: line") == ["↑ Earlier", "↓ Later",
                                             "⇈ With prev"]
    _push(pg, "North is ahead", "Earlier")
    assert _rows(pg) == BETWEEN
    assert _ats(pg) == [1, 3] and _a(pg, 1)["anim"]["order"] == 2
    # past the first step, and with it
    _push(pg, "North is ahead", "Earlier")
    assert _rows(pg)[1] == "2 North is ahead"
    _push(pg, "Turns into: line", "With prev")
    assert [r[:2] for r in _rows(pg)] == ["1 ", "2 ", "2 ", "3 "]
    _undo(pg)
    _undo(pg)
    assert _rows(pg) == BETWEEN
    # back where it was, the steps are what they were: no click is named
    _push(pg, "North is ahead", "Later")
    assert _rows(pg) == RUN and _ats(pg) == [None, None]
    # the steps move as well, and go back together in one press
    _push(pg, "Turns into: pie", "Later")
    assert _rows(pg) == BETWEEN
    _push(pg, "Turns into: line", "Steps back together")
    assert _rows(pg) == RUN and _ats(pg) == [None, None]
    # what arrives takes its steps along
    _push(pg, "Chart: bar", "Later")
    assert _rows(pg) == ["1 North is ahead", "2 Chart: bar, 2 series",
                         "3 Turns into: line", "4 Turns into: pie"]


def test_a_row_is_dragged_between_two_steps(open_deck):
    pg = open_deck(_slide())
    _pane(pg)

    def drag(has, onto, part):
        pg.evaluate("([a,b,f])=>{" + ROW + """
          const d=new DataTransfer(),p=row(a),q=row(b),
            r=q.getBoundingClientRect(),
            o={bubbles:true,cancelable:true,dataTransfer:d,
              clientX:r.x+20,clientY:r.y+r.height*f};
          p.dispatchEvent(new DragEvent('dragstart',o));
          q.dispatchEvent(new DragEvent('dragover',o));
          q.dispatchEvent(new DragEvent('drop',o));
          p.dispatchEvent(new DragEvent('dragend',o));}""",
                    [has, onto, part])
        pg.wait_for_timeout(300)
    drag("North is ahead", "Turns into: line", 0.9)
    assert _rows(pg) == BETWEEN
    # onto a step: on the same click as it
    drag("North is ahead", "Turns into: pie", 0.5)
    assert [r[:2] for r in _rows(pg)] == ["1 ", "2 ", "3 ", "3 "]
    # a step before the chart is there comes straight after it
    drag("Turns into: pie", "Chart: bar", 0.1)
    assert _rows(pg) == RUN


#: is that object there (yet), and what the chart is
THERE = """([a,q])=>{const e=[...document.querySelectorAll(a+' .an-item')]
  .find(e=>q?e.textContent.trim()===q:e.classList.contains('an-chart'));
  return !!e&&!e.classList.contains('an-prebuild');}"""


def _shows(pg, area="#deck-stage"):
    """[the chart, are the words there]"""
    return [pg.evaluate(THERE, [area, ""]) and _seen(pg, area)[1],
            pg.evaluate(THERE, [area, "North is ahead"])]


#: the words are on the click between the two steps
SPLIT = ({**LINE, "at": 1}, {**PIE, "at": 3})
ORDER = [[False, False], ["bars", False], ["line", False], ["line", True],
         ["pie", True]]


def _split(*more, **k):
    s = _slide(*more, states=SPLIT, **k)
    s[0]["annots"][1]["anim"] = {**FADE, "order": 2}
    return s


def test_the_show_plays_them_in_that_order(open_deck):
    pg = open_deck(_split())
    _present(pg)
    got = [_shows(pg)]
    for _ in range(4):
        _next(pg, wait=700)
        got.append(_shows(pg))
    assert got == ORDER
    back = []
    for _ in range(4):
        _next(pg, "ArrowLeft", 300)
        back.append(_shows(pg))
    assert back == ORDER[-2::-1]


def test_with_the_animations_skipped_the_steps_are_a_run(open_deck):
    """everything is there at once, and a click is only for what the chart
    turns into"""
    pg = open_deck([*_split(), {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 40, "text": "The end"}]}])
    _present(pg)
    _next(pg, "a", 300)
    got = [_shows(pg)]
    for _ in range(2):
        _next(pg, wait=700)
        got.append(_shows(pg))
    assert got == [["bars", True], ["line", True], ["pie", True]]
    _next(pg, wait=700)
    assert "The end" in pg.inner_text("#deck-stage")


def test_the_presenters_window_and_a_step_by_itself(open_deck):
    s = _split()
    s[0]["annots"][0]["states"][1]["after"] = 0.6
    pg = open_deck(s)
    _tab(pg, "present")
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    for k in range(3):
        _next(pg, wait=250)
        w.wait_for_timeout(150)
        assert _shows(w, "#jvp-now")[1] == ORDER[k + 1][1], k
    # the last comes by itself, that long after the words
    pg.wait_for_timeout(1500)
    assert _shows(pg) == ORDER[4] and _shows(w, "#jvp-now") == ORDER[4]
    w.close()


def _story(pg):
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_selector("#story-strip .story-stop[data-stop='4']")
    pg.wait_for_timeout(900)


def _says(pg):
    """what each click of the Story says happens on it"""
    return pg.evaluate("""[...document.querySelectorAll(
      '#story-strip .story-stop')].slice(2).map(
      c=>c.querySelector('.story-cap span').textContent)""")


def _card(pg, k, onto, part):
    """a card dragged onto another: left of it, onto it, right of it"""
    pg.evaluate("""([a,b,f])=>{const c=k=>document.querySelector(
      '#story-strip .story-stop[data-stop="'+k+'"]'),p=c(a),q=c(b),
      r=q.getBoundingClientRect(),d=new DataTransfer(),
      o={bubbles:true,cancelable:true,dataTransfer:d,
        clientX:r.x+r.width*f,clientY:r.y+20};
      p.dispatchEvent(new DragEvent('dragstart',o));
      q.dispatchEvent(new DragEvent('dragover',o));
      q.dispatchEvent(new DragEvent('drop',o));
      p.dispatchEvent(new DragEvent('dragend',o));}""", [k, onto, part])
    pg.wait_for_timeout(900)


def test_the_story_drags_a_click_between_two_steps(open_deck):
    pg = open_deck(_slide())
    _story(pg)
    said = _says(pg)
    assert "changes" in said[1] and "changes" in said[2], said
    _card(pg, 4, 3, 0.1)
    assert _says(pg) == [said[0], said[1], said[3], said[2]]
    assert _ats(pg) == [1, 3]
    stop = "#story-strip .story-stop[data-stop='%d']"
    assert [_shows(pg, stop % i) for i in range(5)] == ORDER
    # a step is a card like the rest
    _card(pg, 4, 3, 0.1)
    assert _says(pg) == said and _ats(pg) == [None, None]


def test_the_story_puts_something_on_the_click_of_a_step(open_deck):
    pg = open_deck(_slide(_sh(70, 60, oid="s")))
    _story(pg)
    pg.click("#story-strip .story-stop[data-stop='2']")
    pg.wait_for_timeout(400)
    _on_stage(pg, 2)
    pg.click("#story-in")
    pg.wait_for_timeout(500)
    # with the line, and the pie on the click after
    assert _ats(pg) == [1, 2]
    assert _a(pg, 2)["anim"]["order"] == 1
    assert _a(pg, 1)["anim"]["order"] == 3


def _point(pg, name):
    """that mark, put on what is selected from Animation > Point out"""
    _tab(pg, "animation")
    pg.click("#anim-point")
    pg.wait_for_timeout(250)
    pg.evaluate("n=>document.querySelector('#pto-pop [data-pto=\"'+n+'\"]')"
                ".click()", name)
    pg.wait_for_timeout(300)


def test_a_mark_put_on_at_a_step_comes_before_the_next(open_deck):
    """what is pointed out is what the slide shows: the line, before it has
    turned into a pie"""
    pg = open_deck(_slide())
    _click(pg, 0)
    tile(pg)
    press(pg, "chs-1", wait=700)
    _point(pg, "mk-circle")
    marks = [a for a in pg.evaluate("SemApp.deckPres().slides[0].annots")
             if a.get("mk")]
    assert [m["anim"]["order"] for m in marks] == [2]
    assert _ats(pg) == [1, 3] and _a(pg, 1)["anim"]["order"] == 4
    # with the last step lit it comes after it, and the steps stay as they are
    _undo(pg)
    assert _ats(pg) == [None, None]
    _click(pg, 0)
    tile(pg)
    press(pg, "chs-2", wait=700)
    _point(pg, "mk-circle")
    assert _ats(pg) == [None, None]
    assert [a["anim"]["order"] for a in pg.evaluate(
        "SemApp.deckPres().slides[0].annots") if a.get("mk")] == [4]


def test_steps_changed_in_their_pane_keep_the_clicks(open_deck):
    pg = open_deck(_split())
    _click(pg, 0)
    tile(pg)
    assert len(cards(pg)) == 3
    # one more after the line: straight after it, before the words
    press(pg, "chs-1", wait=700)
    press(pg, "chs-dup", wait=400)
    assert _ats(pg) == [1, 2, 4] and _a(pg, 1)["anim"]["order"] == 3
    # taken out again
    press(pg, "chs-del", wait=400)
    assert _ats(pg) == [1, 3] and _a(pg, 1)["anim"]["order"] == 2
    # swapped, the clicks are where they were: the pie is on the first now
    press(pg, "chs-2", wait=700)
    press(pg, "chs-up", wait=400)
    s = _a(pg)["states"]
    assert [x.get("ct") for x in s] == ["pie", "line"]
    assert [x.get("at") for x in s] == [1, 3]
    # joined to the one before, it goes with it, and nothing is between now
    press(pg, "chs-2", wait=700)
    pg.select_option(".selpane:not([hidden]) .chs-box [data-ck='chs-start']",
                     "after")
    pg.wait_for_timeout(300)
    s = _a(pg)["states"]
    assert s[1]["on"] == 1 and [x.get("at") for x in s] == [None, None]
    # ...and without steps, the chart has none
    press(pg, "chs-off", wait=400)
    assert "states" not in _a(pg)
    assert _pane(pg) == ["1 Chart: bar, 2 series", "2 North is ahead"]


def test_steps_made_by_code_keep_the_clicks(open_deck):
    s = _slide()
    del s[0]["annots"][0]["states"]
    pg = open_deck(s)
    _click(pg, 0)
    tile(pg)
    take(pg, "turn")
    assert [x["ct"] for x in _a(pg)["states"]] == ["line", "area"]
    assert _pane(pg)[3] == "4 North is ahead"
    _push(pg, "North is ahead", "Earlier")
    assert _ats(pg) == [1, 3]
    # which click a step is on is not a change to the step
    tile(pg)
    assert "Changed by hand" not in says(pg)
    # run again, the steps are on the clicks there were, and one more is
    # after the last
    code(pg)
    type_code(pg, "function steps(chart) {\n  return [chart, "
                  "{ type: 'line' }, { type: 'area' }, { title: 'Done' }];"
                  "\n}")
    made(pg)
    assert _ats(pg) == [1, 3, 4] and _a(pg, 1)["anim"]["order"] == 2
    # with one step the rest of the clicks are gone, and the words are not
    type_code(pg, "function steps(chart) {\n  return [chart, "
                  "{ type: 'line' }];\n}")
    made(pg)
    assert _pane(pg) == ["1 Chart: bar, 2 series", "2 Turns into: line",
                         "3 North is ahead"]


def test_a_copy_has_its_steps_between_other_clicks_too(open_deck):
    pg = open_deck(_split())
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    # after what was there, as a run: nothing is between the copy's own
    a = pg.evaluate("SemApp.deckPres().slides[0].annots")
    new = a[-1]
    assert new["k"] == "chart" and new["oid"] != "c"
    assert [s.get("at") for s in a[0]["states"]] == [1, 3]
    _pane(pg)
    rows = _rows(pg)
    assert rows[:4] == BETWEEN and len(rows) == 7, rows
    pg.evaluate("document.getElementById('dc-undo').click()")
    pg.wait_for_timeout(300)
    # and a slide copied whole has them as they are
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+d")
    pg.wait_for_timeout(500)
    two = pg.evaluate("SemApp.deckPres().slides.map(s=>s.annots)")
    assert len(two) == 2 and _clicks(two[1]) == _clicks(two[0]), two
    assert _rows(pg) == BETWEEN


def _clicks(annots):
    """{the click: what happens on it}, of a slide's objects"""
    out = {}
    for a in annots:
        at = [("arrives", (a.get("anim") or {}).get("order"))]
        at += [("step", s.get("at")) for s in a.get("states", [])]
        at += [("page", v) for v in a.get("pgAt", [])]
        for k, v in at:
            if v is not None:
                out.setdefault(v, []).append(a["oid"] + " " + k)
    return [sorted(out[v]) for v in sorted(out)]


def test_two_versions_of_a_slide_are_merged_with_their_clicks(open_deck):
    pg = open_deck(_slide())
    shape = _sh(70, 60, oid="s", states=[{"shape": "ellipse"},
                                         {"shape": "star"}],
                anim={**FADE, "order": 0})
    words = {**WORDS, "anim": {**FADE, "order": 1}}
    book = {"k": "flip", "oid": "f", "fid": "f", "x": 5, "y": 60, "w": 20,
            "h": 20, "frames": [{"src": WIDE}, {"src": SQUARE},
                                {"src": WIDE}], "anim": {**FADE, "order": 2}}

    def split(a, *at):
        return {**a, "states": [{**s, "at": v} for s, v in
                                zip(a["states"], at, strict=True)]}

    def on(a, n):
        return {**a, "anim": {**a["anim"], "order": n}}

    def merged(base, mine, theirs, pick="theirs"):
        got = pg.evaluate(
            "([v,p])=>window.SemDeckMerge.merge(v,'s1',p)",
            [{w: {"name": "d", "slides": [{"sid": "s1", "layout": "blank",
                                           "annots": x}]}
              for w, x in (("base", base), ("mine", mine),
                           ("theirs", theirs))}, pick])
        return ([r["id"] for r in got["rows"]],
                _clicks(got["slide"]["annots"]))
    base = [shape, words, book]
    # there, the words came between the two steps, and two pages of the book
    # before and after what is new
    new = {**WORDS, "oid": "n", "y": 30, "text": "New"}
    theirs = [split(shape, 1, 3), on(words, 2),
              {**on(book, 4), "pgAt": [5, 7]}, on(new, 6)]
    rows, got = merged(base, base, theirs)
    assert rows == ["s/anim/theirs", "f/anim/theirs", "n/add"]
    assert got == [["s arrives"], ["s step"], ["w arrives"], ["s step"],
                   ["f arrives"], ["f page"], ["n arrives"], ["f page"]]
    # something put before them here moves every number, and none of that is
    # a change to them
    was = [split(shape, 1, 3), on(words, 2), {**on(book, 4), "pgAt": [5, 6]}]
    mine = [on(new, 0), on(split(shape, 2, 4), 1), on(words, 3),
            {**on(book, 5), "pgAt": [6, 7]}]
    rows, got = merged(was, mine, was)
    assert not [r for r in rows if not r.startswith("n/")], rows
    assert got == [["n arrives"], ["s arrives"], ["s step"], ["w arrives"],
                   ["s step"], ["f arrives"], ["f page"], ["f page"]]
    # put back together there, they are here
    rows, got = merged([split(shape, 1, 3), on(words, 2)],
                       [split(shape, 1, 3), on(words, 2)],
                       [shape, on(words, 1)])
    assert rows == ["s/anim/theirs"]
    assert got == [["s arrives"], ["w arrives"]]


def test_an_exported_page_has_the_clicks_in_that_order(open_deck, tmp_path):
    pg = open_deck(_split())
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(f.as_uri())
    p2.wait_for_timeout(700)
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(500)
    got = [_shows(p2, "#jv-show")]
    for _ in range(4):
        p2.keyboard.press("ArrowRight")
        p2.wait_for_timeout(700)
        got.append(_shows(p2, "#jv-show"))
    p2.close()
    assert not errs, errs
    assert got == ORDER


def test_powerpoint_has_each_on_its_click(open_deck):
    pg = open_deck(_split())
    # the chart as it is on each click, and the words between two of them
    assert pptx_clicks(pptx_of(pg)) == [
        [("entr", "Chart 2")],
        [("exit", "Chart 2"), ("entr", "Chart 3")],
        [("entr", "Text 5")],
        [("exit", "Chart 3"), ("entr", "Chart 4")]]
