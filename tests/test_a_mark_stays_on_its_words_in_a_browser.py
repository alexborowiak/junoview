"""A mark, or a zoom or glow, on some words of a text box stays on those words,
in Chromium against the real app.

* a box that turns into other words on its clicks: the mark is on its words
  wherever they are, and is not seen in a step that has none of them; what is
  saved and the small picture have it where it is as the box arrives;
* it goes along with the words as they change, in the show, the presenter's
  window, the preview and an exported page, and through steps that follow one
  another by themselves;
* PowerPoint has it once for each place it has, and it goes there when it
  does in the show;
* words that are deleted take it with them, words typed in their place keep
  it, and words typed beside them are not its;
* the first word of a paragraph or of a list's line is picked by itself.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from pathlib import Path

import pytest

import helpers_steps_pane as steps
from app_browser_helpers import (
    app,
    chromium,
    pptx_boxes,
    pptx_clicks,
    pptx_of,
    printed,
)
from test_linked_pictures_and_the_link_pop_up_in_a_browser import _click
from test_motion_paths_in_a_browser import _next, _present, _tab
from test_point_out_in_a_browser import _press, _tile, _word

STAGE = "#deck-stage .annot-layer"
FIRST = "Profit went up in March and stayed up"
SECOND = "In March the Profit was high again"
THIRD = "Costs fell by ten per cent"
#: the characters whose middle is under the mark, None when it is not seen
UNDER = """q=>{const l=document.querySelector(q);
  const m=l.querySelector('.an-draw'),
    t=l.querySelector('.an-item[data-idx="0"] .an-tx');
  if(!m||getComputedStyle(m).display==='none'
    ||getComputedStyle(m).opacity==='0') return null;
  const r=m.getBoundingClientRect(),w=document.createTreeWalker(t,4);
  let out='';
  for(let n;n=w.nextNode();) for(let i=0;i<n.data.length;i++){
    const g=document.createRange();g.setStart(n,i);g.setEnd(n,i+1);
    const b=g.getBoundingClientRect(),x=b.x+b.width/2,y=b.y+b.height/2;
    if(x>r.x&&x<r.right&&y>r.y-3&&y<r.bottom+3) out+=n.data[i];}
  return out.trim();}"""
#: while the words change: how far the mark's middle is from its word's, in
#: words' heights
APART = """([q,w])=>{const l=document.querySelector(q),
    mid=e=>{const r=e.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2,r.height];},
    word=[...l.querySelectorAll('.an-morph span')]
      .find(e=>e.textContent===w);
  if(!word) return null;
  const a=mid(l.querySelector('.an-draw')),b=mid(word);
  return Math.hypot(a[0]-b[0],a[1]-b[1])/b[2];}"""
#: ...looked at all through a change, into __far
WATCH = """q=>{window.__far=[];window.__eye=setInterval(()=>{
  const g=(APART)([q,'Profit']);if(g!=null) __far.push(g);},25);}""".replace(
      "APART", APART)
#: the slide's marks and focuses, as the file has them: what is on which words
KEPT = """()=>JSON.parse(JSON.stringify(SemApp.deckPres().slides[0]))
  .annots.flatMap(a=>a.mk?[a.mk.w]:a.focus?[a.focus.w]:[])"""
TEXT0 = "SemApp.deckPres().slides[0].annots[0].text"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _text(words, *turns, **k):
    a = {"k": "text", "oid": "t", "x": 10, "y": 20, "w": 60, "h": 20,
         "text": words, "size": 5, "bg": 0, **k}
    if turns:
        a["states"] = list(turns)
    return a


def _mark(words, where, form="hl", **k):
    return {"k": "draw", "oid": "m", "x": 10, "y": 25, "w": 10, "h": 8,
            "pts": [[0, 0.5], [1, 0.5]], "color": "#ffd43b",
            "mk": {"f": form, "on": "t", "t": where, "w": words, "n": 5}, **k}


def _deck(*annots):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "panes": [], "annots": list(annots)},
        {"layout": "blank", "panes": [], "annots": []}]}]


TURNS = _text(FIRST, {"text": SECOND, "y": 45}, {"text": THIRD})
ON_PROFIT = _mark("Profit", [0, 6])


def _file(pg):
    """the mark's place in what is saved: [left, top, width]"""
    return pg.evaluate("""()=>{const a=JSON.parse(JSON.stringify(
      SemApp.deckPres().slides[0])).annots.find(a=>a.mk);
      return [a.x,a.y,a.w].map(v=>+v.toFixed(1));}""")


def _thumb(pg):
    """...and in the small picture of the slide, or None"""
    return pg.evaluate("""()=>{const e=[...document.querySelectorAll(
      '.deck-film .is-shape,.is-shape')].find(e=>e.offsetParent);
      return e?[e.style.left,e.style.top,e.style.width]
        .map(v=>+parseFloat(v).toFixed(1)):null;}""")


def test_it_is_on_its_words_at_every_step(browser, tmp_path):
    with app(browser, tmp_path, _deck(TURNS, ON_PROFIT)) as pg:
        assert pg.evaluate(UNDER, STAGE) == "Profit"
        at = _file(pg)
        assert _thumb(pg) == at
        _click(pg, 0)
        steps.tile(pg)
        seen = {}
        for k in (1, 2, 1, 0):
            steps.press(pg, f"chs-{k}", 500)
            seen[k] = pg.evaluate(UNDER, STAGE)
            # looking at a step changes nothing that is saved
            assert _file(pg) == at and pg.evaluate(KEPT) == ["Profit"]
        assert seen == {0: "Profit", 1: "Profit", 2: None}
        assert pg.evaluate("document.getElementById('dc-undo').disabled")
        # an edit made while another step is lit draws the picture again
        steps.press(pg, "chs-1", 400)
        pg.keyboard.press("Control+b")
        pg.wait_for_timeout(900)
        assert pg.evaluate(UNDER, STAGE) == "Profit"
        assert _thumb(pg) == at


def test_one_whose_words_come_later_waits_for_them(browser, tmp_path):
    late = _mark("ten", [14, 17], oid="m2")
    with app(browser, tmp_path, _deck(TURNS, late)) as pg:
        assert pg.evaluate(UNDER, STAGE) is None
        assert _thumb(pg) is None
        _present(pg)
        assert pg.evaluate(UNDER, STAGE) is None
        _next(pg, wait=1300)
        assert pg.evaluate(UNDER, STAGE) is None
        _next(pg, wait=1300)
        assert pg.evaluate(UNDER, STAGE) == "ten"


@pytest.mark.parametrize("form", ["hl", "circle", "under"])
def test_it_goes_along_with_them_in_the_show(browser, tmp_path, form):
    with app(browser, tmp_path,
             _deck(TURNS, _mark("Profit", [0, 6], form))) as pg:
        with pg.context.expect_page() as pi:
            _tab(pg, "present")
            pg.click("#pr-presenter")
        theirs = pi.value
        theirs.wait_for_timeout(600)
        _present(pg)
        _next(pg, wait=400)
        near = 0.8 if form == "under" else 0.25
        assert pg.evaluate(APART, [STAGE, "Profit"]) < near
        assert theirs.evaluate(
            APART, ["#jvp-now .annot-layer", "Profit"]) < near
        pg.wait_for_timeout(1000)
        if form != "under":
            assert pg.evaluate(UNDER, STAGE) == "Profit"
            assert theirs.evaluate(
                UNDER, "#jvp-now .annot-layer") == "Profit"
        _next(pg, wait=1300)
        assert pg.evaluate(UNDER, STAGE) is None
        _next(pg, "ArrowLeft", 300)
        if form != "under":
            assert pg.evaluate(UNDER, STAGE) == "Profit"
        theirs.close()


def _export(pg, tmp_path):
    """the exported page, with its show on"""
    to = tmp_path / "talk.html"
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dl.value.save_as(str(to))
    page = pg.context.new_page()
    page.goto(Path(to).as_uri())
    page.wait_for_timeout(700)
    page.click("#jv-present")
    page.wait_for_selector("#jv-show")
    page.wait_for_timeout(500)
    return page


def test_through_steps_that_follow_by_themselves(browser, tmp_path):
    """one click and three changes: it is with its word in all of them"""
    run = _text(FIRST, {"text": SECOND, "y": 45, "dur": 0.6},
                {"text": "Now Profit is on the left", "y": 70, "on": 1,
                 "dur": 0.6},
                {"text": "The last of all is Profit", "y": 10, "on": 1,
                 "dur": 0.6})
    with app(browser, tmp_path, _deck(run, _mark("Profit", [0, 6]))) as pg:
        page = _export(pg, tmp_path)
        _present(pg)
        for p, q in ((pg, STAGE), (page, "#jv-show .annot-layer")):
            p.bring_to_front()
            p.evaluate(WATCH, q)
            _next(p, wait=2100)
            far = sorted(p.evaluate("clearInterval(__eye),__far"))
            # (a word that goes round another hops over it: 0.6 of its
            # height)
            assert len(far) > 20, (q, far)
            assert far[len(far) // 2] < 0.35 and far[-1] < 0.85, (q, far)
            assert p.evaluate(UNDER, q) == "Profit"


def test_it_is_gone_while_its_words_are(browser, tmp_path):
    there = _text(FIRST, {"text": THIRD, "dur": 0.8},
                  {"text": SECOND, "on": 1, "dur": 0.8})
    with app(browser, tmp_path, _deck(there, ON_PROFIT)) as pg:
        _present(pg)
        assert pg.evaluate(UNDER, STAGE) == "Profit"
        _next(pg, wait=780)
        assert pg.evaluate(UNDER, STAGE) is None
        pg.wait_for_timeout(1100)
        assert pg.evaluate(UNDER, STAGE) == "Profit"


def test_with_no_motion_it_is_simply_there(browser, tmp_path):
    with app(browser, tmp_path, _deck(TURNS, ON_PROFIT),
             reduced_motion="reduce") as pg:
        _present(pg)
        _next(pg, wait=60)
        assert pg.evaluate(UNDER, STAGE) == "Profit"
        _next(pg, wait=60)
        assert pg.evaluate(UNDER, STAGE) is None


def test_an_exported_page_and_the_paper(browser, tmp_path):
    with app(browser, tmp_path, _deck(TURNS, ON_PROFIT)) as pg:
        page = _export(pg, tmp_path)
        show = "#jv-show .annot-layer"
        assert page.evaluate(UNDER, show) == "Profit"
        _next(page, wait=400)
        assert page.evaluate(APART, [show, "Profit"]) < 0.25
        page.wait_for_timeout(1000)
        assert page.evaluate(UNDER, show) == "Profit"
        # it goes from where it was
        was = page.evaluate("document.querySelector('#jv-show .an-draw')"
                            ".getBoundingClientRect().y")
        _next(page, wait=120)
        assert page.evaluate(
            "document.querySelector('#jv-show .an-draw')"
            ".getBoundingClientRect().y") == pytest.approx(was, abs=2)
        page.wait_for_timeout(1200)
        assert page.evaluate(UNDER, show) is None
        page.close()
        # a page for each click, on paper
        pg.evaluate("""h=>{const d=document.createElement('div');d.id='pp';
          d.style.cssText='position:fixed;left:0;top:0;z-index:99999';
          d.innerHTML=h;document.body.appendChild(d);}""",
                    printed(pg, steps=True))
        assert [pg.evaluate(
            UNDER, f"#pp .print-page:nth-of-type({n}) .annot-layer")
            for n in (1, 2, 3)] == ["Profit", "Profit", None]


#: where a mark is in the show, in per cent of the page, as pptx_boxes has it
BOX = """i=>{const l=document.querySelector('#deck-stage .annot-layer'),
    q=l.getBoundingClientRect(),
    r=l.querySelector(`.an-draw[data-idx="${i}"]`).getBoundingClientRect();
  return [(r.x-q.x)/q.width,(r.y-q.y)/q.height,r.width/q.width,
    r.height/q.height].map(v=>v*100);}"""
FADE = {"type": "fade"}


def _near(p, q, by=0.6):
    return all(abs(a - b) < by for a, b in zip(p, q, strict=True))


def test_in_powerpoint_it_is_one_for_each_place(browser, tmp_path):
    with app(browser, tmp_path, _deck(TURNS, _mark(
            "Profit", [0, 6], anim={"type": "wipe", "order": 0}))) as pg:
        z = pptx_of(pg)
        one, two = "Highlight, place 1 of 2", "Highlight, place 2 of 2"
        # it comes, goes along with its words, and goes when they do
        assert [[c for c in k if "place" in c[1]] for k in pptx_clicks(z)] \
            == [[("entr", one)], [("exit", one), ("entr", two)],
                [("exit", two)]]
        at = pptx_boxes(z)
        assert len([n for n in at if n.startswith("Highlight")]) == 2, at
        # each of them where the show has it then
        _present(pg)
        _next(pg, wait=900)
        assert _near(at[one], pg.evaluate(BOX, 1)), at
        _next(pg, wait=1300)
        assert _near(at[two], pg.evaluate(BOX, 1)), at


def test_in_powerpoint_it_goes_when_it_does_in_the_show(browser, tmp_path):
    def slide(sid, words, mark, *more):
        return {"layout": "blank", "sid": sid, "panes": [],
                "annots": [words, mark, *more]}

    def click(oid, y, n):
        return _text("On a click", oid=oid, y=y, anim={**FADE, "order": n})
    come = {"anim": {"type": "wipe", "order": 0}}
    once = _mark("Profit", [0, 6], "circle", **come)
    once["mk"]["stay"] = 1
    slides = [
        slide("a", _text(FIRST), once, click("b", 50, 1), click("c", 70, 2)),
        slide("b", _text(FIRST, out=1), _mark("Profit", [0, 6], **come),
              click("c", 70, 2)),
        slide("c", _text(FIRST), _mark("Profit", [0, 6], **come),
              click("c", 70, 1))]
    with app(browser, tmp_path, [{"name": "talk", "slides": slides}]) as pg:
        z = pptx_of(pg)
        got = [[[c[0] for c in k if c[1].startswith("Drawing")]
                for k in pptx_clicks(z, f"ppt/slides/slide{n}.xml")]
               for n in (1, 2, 3)]
        # there for one click; gone with what it is on; there to the end
        assert got == [[["entr"], ["exit"], []], [["entr"], ["exit"], []],
                       [["entr"], []]]
        # and the slides nobody has looked at have it on their words
        first = [pptx_boxes(z, f"ppt/slides/slide{n}.xml") for n in (1, 3)]
        first = [next(v for k, v in b.items() if k.startswith("Drawing"))
                 for b in first]
        words = _near(first[0][:1], first[1][:1], 1.5)
        assert words and 5 < first[1][2] < 14, first


def test_the_preview_and_the_steps_played(browser, tmp_path):
    with app(browser, tmp_path, _deck(TURNS, ON_PROFIT)) as pg:
        _click(pg, 0)
        steps.tile(pg)
        pg.evaluate("""()=>{window.__far=[];
          const look=q=>{const l=document.querySelector(q);
            if(!l||!l.querySelector('.an-morph')) return;
            const g=(APART)([q,'Profit']);if(g!=null) __far.push([q,g]);};
          window.__eye=setInterval(()=>{look('STAGE');
            look('.story-slide .annot-layer');},40);}""".replace(
              "APART", APART).replace("STAGE", STAGE))
        pg.evaluate("""[...document.querySelectorAll('#stppane button')]
          .find(b=>b.textContent.trim()==='Play').click()""")
        pg.wait_for_timeout(2300)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('anim-preview').click()")
        pg.wait_for_timeout(2600)
        far = pg.evaluate("clearInterval(__eye),__far")
        for q in (STAGE, ".story-slide .annot-layer"):
            mine = sorted(g for w, g in far if w == q)
            assert len(mine) > 4, (q, mine)
            assert mine[len(mine) // 2] < 0.15 and mine[-1] < 0.5, (q, mine)


# --------------------------------------------------------------------------
# what is typed

WORDS = "Revenue grew in every region"
AT = ["Control+Home"] + ["ArrowRight"] * 8
OVER = AT + ["Shift+ArrowRight"] * 4
#: what is done to "grew" -> the box's words then, and what the mark is on
TYPED = {
    "deleted": (OVER + ["Delete"], "Revenue  in every region", None),
    "typed over": (OVER + ["=fell a lot"],
                   "Revenue fell a lot in every region", "fell a lot"),
    "a letter at a time": (AT + ["Delete"] * 4 + ["=fell"],
                           "Revenue fell in every region", "fell"),
    "a letter on its end": (AT + ["ArrowRight"] * 4 + ["=s"],
                            "Revenue grews in every region", "grews"),
    "a word after it": (AT + ["ArrowRight"] * 4 + ["= fast"],
                        "Revenue grew fast in every region", "grew"),
    "a word before it": (AT + ["=really "],
                         "Revenue really grew in every region", "grew"),
    "taken back in the box": (OVER + ["Delete", "Control+z"], WORDS, "grew"),
    "all of it replaced": (["Control+a", "=Something else, here and now"],
                           "Something else, here and now", None),
}


def _edit(pg, keys):
    pg.dblclick("#deck-stage .an-item[data-idx='0'] .an-tx")
    pg.wait_for_timeout(250)
    for k in keys:
        if k[0] == "=":
            pg.wait_for_timeout(120)
            pg.keyboard.type(k[1:])
        else:
            pg.keyboard.press(k)
    pg.wait_for_timeout(150)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(450)


@pytest.mark.parametrize("how", ["mark", "focus"])
def test_what_is_typed(browser, tmp_path, how):
    deck = _deck(_text(WORDS), _mark("grew", [8, 12])) if how == "mark" \
        else _deck(_text(WORDS, focus={"at": 0, "fx": "glow", "t": [8, 12],
                                       "w": "grew"}))
    with app(browser, tmp_path, deck) as pg:
        got, back = {}, {}
        for name, (keys, _words, _on) in TYPED.items():
            _edit(pg, keys)
            on = pg.evaluate(KEPT)
            got[name] = (pg.evaluate(TEXT0).replace("\xa0", " "),
                         on[0] if on else None)
            if how == "mark":
                assert pg.evaluate(UNDER, STAGE) == got[name][1], name
            if pg.evaluate(TEXT0) != WORDS:
                pg.keyboard.press("Control+z")
                pg.wait_for_timeout(300)
            back[name] = (pg.evaluate(TEXT0), pg.evaluate(KEPT))
        assert got == {n: (w, on) for n, (_k, w, on) in TYPED.items()}
        assert back == dict.fromkeys(TYPED, (WORDS, ["grew"]))


@pytest.mark.parametrize("how", ["plain", "list", "markdown"])
def test_the_first_word_of_a_line_is_picked_alone(browser, tmp_path, how):
    box = {"plain": _text("Alpha beta\nGamma delta\nEpsilon"),
           "list": _text("Alpha beta\nGamma delta\nEpsilon", list="bullet"),
           "markdown": _text("Alpha beta\n\nGamma delta\n\n- Epsilon\n- Zeta",
                             md=1)}[how]
    with app(browser, tmp_path, _deck(box)) as pg:
        _click(pg, 0)
        _tab(pg, "animation")
        for w in ("Gamma", "beta", "Epsilon"):
            _click(pg, 0)
            pg.click("#anim-point")
            pg.wait_for_timeout(250)
            pg.click("#pto-part")
            pg.wait_for_timeout(150)
            x, y, _wide = _word(pg, 0, w)
            _press(pg, x, y)
            pg.wait_for_timeout(150)
            _tile(pg, "mk-circle", 300)
            assert pg.evaluate(KEPT)[-1] == w
            pg.click("#pto-close")
            pg.wait_for_timeout(150)
