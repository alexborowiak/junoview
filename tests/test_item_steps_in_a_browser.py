# ruff: noqa: F811
"""An equation that turns into other equations on its clicks, a shape into
other shapes and a text box into other words, driven in Chromium against the
real app: the Steps pane, the slide while a step is lit, the ways of the
gallery and their code, and everywhere they are played or shown. A stand-in
draws the maths as MathJax does, a symbol at a time, with nothing downloaded.
A chart's own are in test_chart_steps_in_a_browser.py.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import re
import zipfile

import pytest

from decks_browser_helpers import menu_rows
from helpers_steps_pane import (
    BOX,
    cards,
    code,
    done,
    knob,
    made,
    press,
    says,
    shown,
    take,
    tile,
    type_code,
    ways,
)
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_chart_steps_in_a_browser import _ends
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)
from test_maths_in_a_browser import MJ_URL
from test_motion_paths_in_a_browser import (
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

# As MathJax's CHTML is: a box for each symbol, whose sign is in a rule that
# is written the first time it is drawn and stands under a padding, a line
# for a fraction, a bar over something put together of pieces, a strike that
# is a turned line. What has a brace too few is left as it was typed
MATHJAX = r"""
(function(){
  var have={},base=['mjx-math,mjx-mi,mjx-mn,mjx-mo,mjx-c{display:inline-block}',
    'mjx-c::before{display:block;padding-top:.137em}',
    'mjx-mo{margin:0 .25em}','mjx-frac{display:inline-block;'
      +'vertical-align:middle;text-align:center}',
    'mjx-num,mjx-den,mjx-line{display:block}',
    'mjx-line{border-top:2px solid}',
    'mjx-menclose{display:inline-block;position:relative}',
    'mjx-menclose>mjx-ustrike{display:inline-block;left:0;bottom:0;'
      +'position:absolute;border-top:2px solid;transform-origin:bottom left}',
    'mjx-mover{display:inline-block;text-align:left}',
    'mjx-over,mjx-base{display:block}',
    'mjx-stretchy-h{display:inline-table;width:100%}',
    'mjx-stretchy-h>mjx-ext{display:table-cell;width:100%;'
      +'overflow:clip visible}',
    'mjx-stretchy-h>mjx-ext>mjx-c{width:0}',
    'mjx-stretchy-h>mjx-ext>mjx-c::before{content:"\u2013";'
      +'transform:scalex(500)}',
    'mjx-mphantom{visibility:hidden}',
    'mjx-container[display="true"]{display:block;text-align:center}'];
  function rule(css){
    var s=document.getElementById('MJX-CHTML-styles');
    if(!s){s=document.createElement('style');s.id='MJX-CHTML-styles';
      document.head.appendChild(s);}
    s.sheet.insertRule(css,s.sheet.cssRules.length);
  }
  function add(to,tag){
    return to.appendChild(document.createElement('mjx-'+tag));}
  var round={
    cancel:function(to,tex){
      var e=add(to,'menclose'),b=add(e,'box'),s=add(e,'ustrike');
      b.style.cssText='display:inline-block;padding:.2em';draw(b,tex);
      s.style.cssText='width:1.4em;transform:rotate(-.7rad) translateY(.03em)';
    },
    overline:function(to,tex){
      var e=add(to,'mover'),s=add(add(e,'over'),'stretchy-h');
      s.className='mjx-c2013';add(add(s,'ext'),'c');draw(add(e,'base'),tex);
    },
    phantom:function(to,tex){draw(add(to,'mphantom'),tex);}};
  function draw(to,tex){
    var re=RegExp('\\\\frac\\{([^{}]*)\\}\\{([^{}]*)\\}'
      +'|\\\\textcolor\\{([^{}]*)\\}\\{(.)\\}'
      +'|\\\\(cancel|overline|phantom)\\{([^{}]*)\\}|\\S','g');
    for(var m;(m=re.exec(tex));){
      if(m[5]){round[m[5]](to,m[6]);continue;}
      if(m[1]!=null){
        var f=add(to,'frac');
        draw(add(f,'num'),m[1]);add(f,'line');draw(add(f,'den'),m[2]);
        continue;
      }
      var s=m[4]||m[0],hex=s.charCodeAt(0).toString(16).toUpperCase();
      if(!have[hex]){have[hex]=1;
        rule('mjx-c.mjx-c'+hex+'::before{content:"'+s+'"}');}
      var b=add(to,/\d/.test(s)?'mn':/\w/.test(s)?'mi':'mo');
      if(m[3]) b.style.color=m[3];
      add(b,'c').className='mjx-c'+hex;
    }
  }
  var MATHS=/(\$\$[^$]+\$\$|\$[^$]+\$|\\\([^]+?\\\))/;
  function setIn(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),ns=[];
    while(w.nextNode()) ns.push(w.currentNode);
    ns.forEach(function(n){
      if(!n.parentElement||n.parentElement.closest('pre,code,textarea,style,'
        +'script')||!MATHS.test(n.nodeValue)) return;
      var f=document.createDocumentFragment();
      n.nodeValue.split(MATHS).forEach(function(t,i){
        if(!(i%2)||t.split('{').length!==t.split('}').length){
          if(t) f.appendChild(document.createTextNode(t));return;}
        var c=f.appendChild(document.createElement('mjx-container'));
        if(/^\$\$/.test(t)) c.setAttribute('display','true');
        draw(add(c,'math'),t.replace(/^(\$+|\\\()|(\$+|\\\))$/g,''));
      });
      n.parentNode.replaceChild(f,n);
    });
  }
  base.forEach(rule);
  window.MathJax={
    startup:{promise:Promise.resolve(),document:{render:function(){}}},
    typeset:function(els){(els||[document.body]).forEach(setIn);},
    typesetPromise:function(els){this.typeset(els);return Promise.resolve();},
    typesetClear:function(){}
  };
})();
"""


def _cdn(rt):
    if rt.request.url == MJ_URL:
        rt.fulfill(status=200, body=MATHJAX,
                   headers={"content-type": "text/javascript"})
    else:
        rt.fulfill(status=404, body="")


@pytest.fixture
def deck(open_deck):  # noqa: F811
    def go(*boxes, more=(), **k):
        pg = open_deck([*_deck(*boxes, **k), *more], cdn=_cdn)
        if any(b.get("maths") for b in boxes):
            pg.wait_for_selector("#deck-stage mjx-c")
        return pg
    return go


def _eq(*lines, y=8, **k):
    """an equation and the lines it turns into"""
    first, *rest = [{"text": f"$$ {t} $$"} if isinstance(t, str) else t
                    for t in lines]
    return {"k": "text", "maths": 1, "x": 10, "y": y, "w": 60, "size": 6,
            "align": "center", **first, **({"states": rest} if rest else {}),
            **k}


def _box(x=10, y=55, **k):
    return _sh(x=x, y=y, **{"shape": "rect", **k})


def _words(text, x=10, y=75, **k):
    return {"k": "text", "x": x, "y": y, "w": 40, "size": 4, "text": text,
            **k}


def _a(pg, i=0):
    """item i as it is saved, whichever of its steps is on the slide"""
    return pg.evaluate("i=>JSON.parse(JSON.stringify("
                       "SemApp.deckPres().slides[0])).annots[i]", i)


SOLVE = ("2x+4=10", {"text": "$$ 2x=6 $$", "color": "#d0506b"},
         {"text": "$$ x=3 $$", "size": 9, "y": 4})
# a square, then a circle and a star, one after the other
SHAPES = [{"shape": "ellipse", "fillc": "#f3a712"},
          {"on": 1, "shape": "star5", "x": 60}]

# item i of the page in `area`, as it is seen: an equation's symbols, or
# whether a shape is a box or an outline; its colour; and whether it is on
# its way there
SEEN = r"""([area,i])=>{
  const e=[...document.querySelectorAll(area+' .an-item:not(.an-image)')]
    .filter(n=>!n.closest('[data-morph]'))[i];
  if(!e) return null;
  const hex=c=>/^#/.test(c)?c:'#'+c.match(/\d+/g).slice(0,3)
    .map(n=>(+n).toString(16).padStart(2,'0')).join('');
  const all=q=>[...e.querySelectorAll(q)].filter(
    n=>!n.closest('[data-morph]')),on=e.classList.contains('an-morphing');
  const cs=all('mjx-c'),p=all('.an-shape-svg path')[0];
  if(cs.length) return [cs.map(c=>String.fromCharCode(
      parseInt(c.className.slice(5),16))).join(''),
    hex(getComputedStyle(cs[0]).color),on];
  return [p?'outline':'box',hex(p?p.getAttribute('fill')
    :getComputedStyle(e).backgroundColor),on];}"""


def _seen(pg, i=0, area="#deck-stage"):
    return pg.evaluate(SEEN, [area, i])


def _pane(pg, i=0):
    """the steps of item i, by the tile on the Animation tab"""
    _click(pg, i)
    tile(pg)


def _line(pg, k):
    """the caret in line k of an equation's"""
    pg.click(f"#stppane .stp-line:nth-child({k + 1}) .stp-cell")
    pg.wait_for_function(
        f"document.activeElement.dataset.ck==='stl-{k}'")


def _own(pg, src):
    """steps written as code of one's own"""
    take(pg, "own")
    code(pg)
    return type_code(pg, src)


def _drag(pg, i, dx, dy, wait=0):
    """how far that is, in percent of the slide; `wait` is a stop on the way,
    in milliseconds"""
    x, y, w, h = pg.evaluate("""i=>{const e=document.querySelector(
      '#deck-stage .an-item[data-idx="'+i+'"]'),r=e.getBoundingClientRect(),
      p=e.closest('.annot-layer').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2,p.width,p.height]}""", i)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + dx / 2, y + dy / 2, steps=4)
    pg.wait_for_timeout(wait)
    pg.mouse.move(x + dx, y + dy, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    return 100 * dx / w, 100 * dy / h


# --------------------------------------------------------------------------
# by hand


def test_an_equation_is_written_a_line_at_a_time(deck):
    pg = deck(_eq("2x+4=10"), _box(x=75, y=60))
    _pane(pg)
    assert pg.inner_text("#anim-steps").strip() == "Turn into"
    assert "Turn into the next line" in says(pg)
    assert "Press Enter in a line to write another" in says(pg)
    line = "#stppane [data-ck='stl-%d']"
    _line(pg, 0)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    # the caret is in the new line, and what is typed is on the slide
    pg.keyboard.type("2x=6")
    pg.wait_for_timeout(350)
    assert _seen(pg)[0] == "2x=6"
    pg.keyboard.press("Enter")
    pg.keyboard.type("x=3")
    pg.wait_for_timeout(350)
    _shot(pg, "equation-steps-pane")
    # the equation is as it was; its steps hold what is different
    a = _a(pg)
    assert a["text"] == "$$ 2x+4=10 $$"
    assert a["states"] == [{"text": "$$ 2x=6 $$"}, {"text": "$$ x=3 $$"}]
    # each has its number and how it comes; all but the one that is written
    # in are drawn as maths
    rows = pg.evaluate(r"""[...document.querySelectorAll('#stppane .stp-line')]
      .map(l=>[l.querySelector('.stp-no').innerText.trim().split(/\s+/),
        l.classList.contains('on'),
        !!l.querySelector('.stp-tx mjx-container')&&getComputedStyle(
          l.querySelector('.stp-tx')).position!=='absolute'])""")
    assert rows == [[["1", "arrives"], False, True],
                    [["2", "click"], False, True],
                    [["3", "click"], True, False]]
    # the line the caret goes to is the one on the slide
    pg.keyboard.press("ArrowUp")
    pg.keyboard.press("ArrowUp")
    pg.wait_for_timeout(200)
    assert _seen(pg)[0] == "2x+4=10"
    pg.keyboard.press("Escape")
    # a whole visit is one undo, and the pane follows
    _undo(pg)
    assert _a(pg)["states"] == [{"text": "$$ 2x=6 $$"}, {}]
    assert pg.input_value(line % 2) == "2x=6"
    # one that is not LaTeX yet says so, until it is
    _line(pg, 2)
    pg.fill(line % 2, "x=\\frac{6}{2")
    bad = "#stppane .stp-line:nth-child(3) .stp-bad"
    pg.wait_for_function("q=>!document.querySelector(q).hidden", arg=bad)
    assert "Not LaTeX yet: " in pg.inner_text(bad)
    assert pg.get_attribute(line % 2, "aria-invalid") == "true"
    pg.keyboard.type("}")
    pg.wait_for_function("q=>document.querySelector(q).hidden", arg=bad)
    assert pg.get_attribute(line % 2, "aria-invalid") == "false"
    # an empty line goes with Backspace
    pg.fill(line % 2, "")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(300)
    assert _a(pg)["states"] == [{"text": "$$ 2x=6 $$"}]
    assert pg.evaluate("document.activeElement.dataset.ck") == "stl-1"
    # and by the button
    press(pg, "chs-add")
    pg.keyboard.type("x=3")
    pg.wait_for_timeout(350)
    assert _a(pg)["states"][1] == {"text": "$$ x=3 $$"}


def test_a_derivation_is_pasted_a_line_to_a_step(deck):
    pg = deck(_eq("y"))
    _pane(pg)
    _line(pg, 0)
    pg.keyboard.press("Control+a")
    pg.evaluate(r"""()=>{const d=new DataTransfer();
      d.setData('text/plain','2x + 4 &= 10 \\\\\n$$2x = 6$$\n\n'
        +'x &= 3 \\\\[4pt]\n');
      document.activeElement.dispatchEvent(new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true}));}""")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert a["text"] == "$$ 2x + 4 = 10 $$"
    assert a["states"] == [{"text": "$$ 2x = 6 $$"}, {"text": "$$ x = 3 $$"}]


def test_a_shape_is_changed_on_the_slide_a_step_at_a_time(deck):
    pg = deck(_box(y=20), _eq("y", y=60))
    _pane(pg)
    assert "Turn into another shape" in says(pg)
    press(pg, "chs-add1")
    assert _a(pg)["states"] == [{}]
    assert ("Still the same as step 1. On the slide, change the shape’s "
            "outline, place, size or colour.") in says(pg)
    # another shape, from the gallery every shape comes from
    press(pg, "stp-shape")
    pg.click("#stp-shapes [data-opt-key='sp:star5']")
    pg.wait_for_timeout(300)
    assert _a(pg)["states"] == [{"shape": "star5"}]
    assert "What you change on the slide is step 2." in says(pg)
    # somewhere else, for this step alone
    _drag(pg, 0, 240, 0)
    st = _a(pg)["states"][0]
    assert _a(pg)["x"] == 10 and 35 < st["x"] < 50
    # the next begins as this one, and the first is as it was
    press(pg, "chs-add")
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]')"
                ".click()")
    assert _a(pg)["states"][1] == {}
    press(pg, "chs-0")
    assert _seen(pg) == ["box", "#9cc4ee", False]
    # each has its picture, cut alike: where it goes is seen
    pics = """[...document.querySelectorAll('#stppane .chs-card .pic')].map(
      p=>{const i=p.querySelector('.an-item');if(!i) return null;
        const r=i.getBoundingClientRect(),q=p.getBoundingClientRect();
        return [!!i.querySelector('path'),
          Math.round(100*(r.x+r.width/2-q.x)/q.width)];})"""
    pg.wait_for_function(f"{pics}.filter(Boolean).length===3")
    _shot(pg, "shape-steps-pane")
    got = pg.evaluate(pics)
    assert [p and p[0] for p in got] == [False, True, True, None]
    assert got[0][1] + 20 < got[1][1] == got[2][1], got
    # (and so has the small picture of the slide)
    assert pg.evaluate("document.querySelector('#film-list .is-shape path')"
                       ".getAttribute('d')") == "M1 1 H99 V99 H1 Z"
    # changed there, what the steps do not say goes along
    pg.evaluate("SemApp.deckPres().slides[0].annots[0].fillc='#ff0000'")
    press(pg, "chs-1")
    pg.wait_for_timeout(1100)
    assert _seen(pg) == ["outline", "#ff0000", False]
    # every step where this one is
    press(pg, "stp-here")
    assert _a(pg)["x"] == st["x"]
    assert _a(pg)["states"] == [{"shape": "star5"}, {}]
    for _ in range(4):
        _undo(pg)
    assert _a(pg)["states"] == [{}] and _a(pg)["x"] == 10
    assert len(cards(pg)) == 2


def test_a_text_box_turns_into_other_words(deck):
    """typed on the slide, a step at a time; what both have goes along"""
    pg = deck(_words("Ask why", y=20))
    _pane(pg)
    assert "Turn into other words" in says(pg)
    press(pg, "chs-add1")
    assert "Still the same as step 1. On the slide, change the words" \
        in says(pg)
    x, y = pg.evaluate("""()=>{const r=document.querySelector('#deck-stage '
      +'.an-item[data-idx="0"]').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}""")
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Ask how")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert a["text"] == "Ask why" and a["states"][0]["text"] == "Ask how"
    _click(pg, 0)
    pg.wait_for_timeout(300)
    assert [c[:2] for c in cards(pg)] == [["1", "arrives"], ["2", "click"]]
    words = ("document.querySelector('#deck-stage .an-item[data-idx=\"0\"]"
             " .an-tx').innerText.trim()")
    _present(pg)
    assert pg.evaluate(words) == "Ask why"
    _next(pg, wait=1300)
    assert pg.evaluate(words) == "Ask how"


def test_the_pane_hears_of_a_drag(deck):
    """which ends with no slide drawn, and is a change to this step"""
    pg = deck(_box(states=[{}]))
    _pane(pg)
    press(pg, "chs-1")
    pg.wait_for_timeout(1100)
    assert "Still the same as step 1" in says(pg)
    assert not shown(pg, "[data-ck='stp-here']")
    _drag(pg, 0, 200, 0)
    assert "Step 2 of 2" in says(pg)
    assert "It still looks like" not in says(pg)
    assert shown(pg, "[data-ck='stp-here']") == 1


@pytest.mark.parametrize("wait", [20, 400])
def test_an_equation_is_dragged_right_after_typing(deck, wait):
    """The press is what ends the typing, and that draws the slide again:
    the drag is of the equation there is then."""
    pg = deck(_eq("2x+4=10", "2x=6"))
    _pane(pg)
    _line(pg, 1)
    pg.keyboard.press("End")
    pg.keyboard.type("+0")
    pg.wait_for_timeout(wait)
    _, down = _drag(pg, 0, 0, 150)
    a = _a(pg)
    assert a["y"] == 8 and a["states"][0].pop("y") == pytest.approx(
        8 + down, abs=2)
    assert a["states"] == [{"text": "$$ 2x=6+0 $$"}]


def test_a_change_to_it_ends_the_playing(deck):
    """and it is the step on the slide that moves"""
    pg = deck(_box(states=[{"fillc": "#f3a712"}, {"fillc": "#d0506b"}]))
    _pane(pg)
    press(pg, "chs-play")
    pg.wait_for_timeout(800)
    assert _seen(pg) == ["box", _seen(pg)[1], True]
    across, _ = _drag(pg, 0, 200, 0, wait=2000)
    st = _a(pg)["states"]
    assert st[0]["x"] == pytest.approx(10 + across, abs=1.5)
    # the one after it goes along, as with any change to a step
    assert st[1] == {"fillc": "#d0506b"} and _a(pg)["x"] == 10
    assert _seen(pg) == ["box", "#f3a712", False]
    play = BOX + "[data-ck='chs-play']"
    assert pg.inner_text(play).strip() == "Play"
    # any other change to it does the same
    press(pg, "chs-play")
    pg.wait_for_timeout(800)
    assert pg.inner_text(play).strip() == "Stop"
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(100)
    assert pg.inner_text(play).strip() == "Play"
    assert _a(pg)["states"][0]["x"] > st[0]["x"]


@pytest.mark.parametrize("wait", [20, 400])
def test_a_button_is_heard_right_after_typing(deck, wait):
    """The press is what ends the typing, and that draws the pane again: the
    button has to be there still when it is let go. 20 ms after its last key
    a line is not on the slide yet; 400 ms after it, it is."""
    pg = deck(_eq("2x+4=10", "2x=6"))
    _pane(pg)
    play = BOX + "[data-ck='chs-play']"

    def typed():
        _line(pg, 1)
        pg.keyboard.press("End")
        pg.keyboard.type("+0")
        pg.wait_for_timeout(wait)

    def hold(key, ms=80):
        x, y = pg.evaluate("""q=>{const e=document.querySelector(q);
          e.scrollIntoView({block:'nearest'});const r=
          e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""",
                           f"{BOX}[data-ck='{key}']")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.wait_for_timeout(ms)
        pg.mouse.up()
        pg.wait_for_timeout(300)

    def at():
        pg.wait_for_timeout(200)
        return pg.evaluate("document.activeElement.dataset.ck")
    typed()
    hold("chs-add")
    assert _a(pg)["states"] == [{"text": "$$ 2x=6+0 $$"}, {}]
    typed()
    hold("chs-dup")
    assert _a(pg)["states"][:2] == [{"text": "$$ 2x=6+0+0 $$"}, {}]
    assert len(_a(pg)["states"]) == 3
    # and the caret goes where it was sent
    typed()
    pg.keyboard.press("Tab")
    assert at() == "chs-2"
    typed()
    pg.keyboard.press("ArrowUp")
    assert at() == "stl-0"
    typed()
    _line(pg, 2)
    assert at() == "stl-2"
    # Stop, held down while the steps go on
    hold("chs-play")
    assert pg.inner_text(play).strip() == "Stop"
    hold("chs-play", 1800)
    assert pg.inner_text(play).strip() == "Play"
    lit = "document.querySelector('#stppane .stp-no.on').dataset.ck"
    was = pg.evaluate(lit)
    pg.wait_for_timeout(1900)
    assert pg.evaluate(lit) == was


def test_what_is_saved_is_the_first_and_what_is_different(deck):
    """whichever step is on the slide when it is"""
    a = _eq(*SOLVE)
    pg = deck(a, _box(x=75, y=60, states=SHAPES))
    _pane(pg)
    press(pg, "chs-2")
    pg.wait_for_timeout(1100)
    assert _seen(pg)[0] == "x=3"
    saved = pg.evaluate("JSON.parse(JSON.stringify(SemApp.deckPres()))"
                        ".slides[0].annots")
    assert saved[0]["text"] == a["text"] and saved[0]["y"] == 8
    assert "stp" not in saved[0] and "color" not in saved[0]
    assert saved[0]["states"] == a["states"]
    assert saved[1]["states"] == SHAPES and saved[1]["x"] == 75


def test_how_a_step_comes_and_in_what_order(deck):
    pg = deck(_eq(*SOLVE))
    _pane(pg)
    press(pg, "chs-2")
    assert "Step 3 of 3" in says(pg)
    start = BOX + "[data-ck='chs-start']"
    wait = f"{BOX}.kn-num[aria-label='Seconds to wait']"
    assert not pg.is_visible(wait)
    pg.select_option(start, "after")
    pg.wait_for_timeout(200)
    assert _a(pg)["states"][1]["on"] == 1
    pg.fill(wait, "1")
    pg.press(wait, "Enter")
    pg.wait_for_timeout(200)
    assert _a(pg)["states"][1]["after"] == 1
    assert "on" not in _a(pg)["states"][1]
    pg.select_option(start, "click")
    pg.wait_for_timeout(200)
    press(pg, "chs-up")
    st = _a(pg)["states"]
    # what each looks like went with it
    assert [s["text"] for s in st] == ["$$ x=3 $$", "$$ 2x=6 $$"]
    assert (st[0]["size"], st[1]["size"], st[1]["y"]) == (9, 6, 8)
    press(pg, "chs-del")
    assert [s["text"] for s in _a(pg)["states"]] == ["$$ 2x=6 $$"]
    press(pg, "chs-play")
    pg.wait_for_timeout(900)
    assert _seen(pg)[2] and pg.inner_text(
        BOX + "[data-ck='chs-play']").strip() == "Stop"
    pg.wait_for_timeout(1500)
    assert _seen(pg) == ["2x=6", "#d0506b", False]


def test_the_right_click_menu_opens_them(deck):
    """the ways there are for what has none, and its steps for what has"""
    pg = deck(_eq("2x=6"), _box(x=75, y=60, states=SHAPES),
              _words("Words"))
    for i, words, had in (
            (0, "Turn into another equation on a click", 0),
            (1, "Steps (3)", 1),
            (2, "Turn into other words on a click", 0)):
        x, y = pg.evaluate("""i=>{const r=document.querySelector(
          '#deck-stage .an-item[data-idx="'+i+'"]').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2]}""", i)
        pg.mouse.click(x, y, button="right")
        pg.wait_for_timeout(300)
        row = pg.locator(f"#canvas-menu button:has-text('{words}')")
        assert row.count() == 1, words
        row.evaluate("b=>b.click()")
        pg.wait_for_timeout(400)
        assert pg.is_visible("#stppane")
        assert pg.is_visible("#wpk-dlg") == (not had)
        if not had:
            pg.click("#wpk-dlg [data-dlg-cancel]")
            pg.wait_for_timeout(200)
            assert "states" not in _a(pg, i) and "gen" not in _a(pg, i)


def test_a_board_has_no_clicks_and_no_steps(deck):
    pg = deck(_box(states=[{"first": 1, "shape": "ellipse"}, *SHAPES]))
    pg.evaluate("SemApp.deckPres().kind='starboard'")
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(500)
    # it is the shape it arrives as, and the menu has nothing of them
    assert pg.evaluate("getComputedStyle(document.querySelector('#deck-stage "
                       ".an-item[data-idx=\"0\"]')).borderRadius") == "50%"
    x, y = pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}""")
    pg.mouse.click(x, y, button="right")
    pg.wait_for_timeout(300)
    menu = menu_rows(pg)
    assert "Duplicate" in menu
    assert not [r for r in menu if r.startswith("Steps") or "on a click" in r], \
        menu


# --------------------------------------------------------------------------
# played


def test_the_symbols_both_have_go_to_their_new_places(deck):
    pg = deck(_eq("2x+4=10", {"text": "$$ 2x=6 $$", "dur": 6}))
    # [symbol, middle, how much of it is seen] of those that match
    at = r"""q=>[...document.querySelectorAll('#deck-stage '+q)].map(c=>{
      const r=c.getBoundingClientRect();let seen=1;
      for(let p=c;!p.matches('.an-item');p=p.parentElement)
        seen*=getComputedStyle(p).opacity;
      return [String.fromCharCode(parseInt(
        c.className.match(/mjx-c([0-9A-F]+)/)[1],16)),r.x+r.width/2,seen];})"""
    still = ".an-tx mjx-c"
    _present(pg)
    was = {s: x for s, x, _ in pg.evaluate(at, still)}
    _next(pg, wait=2700)
    mid = pg.evaluate(at, ".an-morph mjx-c")
    now = {s: x for s, x, _ in pg.evaluate(at, still)}
    # those both have, once each and on their way; and the others, which go
    # or come where they are
    assert sorted(s for s, _, _ in mid) == sorted("2x+4=106"), mid
    for s, x, seen in mid:
        if s in "2x=":
            lo, hi = sorted((was[s], now[s]))
            assert lo + 1 < x < hi - 1 and seen == 1, (s, was, mid, now)
        else:
            assert seen < 0.7, (s, mid)
    pg.wait_for_timeout(3700)
    assert _seen(pg)[0] == "2x=6" and not _seen(pg)[2]


def test_the_show_plays_each_step(deck):
    pg = deck(_eq(*SOLVE), _box(h=30, states=SHAPES),
              more=[{"layout": "blank", "sid": "s1", "annots": [
                  {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Next"}]}])
    _present(pg)
    assert _seen(pg)[0] == "2x+4=10" and not _seen(pg)[2]
    _next(pg, wait=300)
    assert _seen(pg) == ["2x=6", "#d0506b", True]
    pg.wait_for_timeout(1000)
    assert _seen(pg) == ["2x=6", "#d0506b", False]
    # the next click does not wait for this one's change
    _next(pg, wait=250)
    _next(pg, wait=1700)
    assert _seen(pg) == ["x=3", "#d0506b", False]
    # two of the shape's in one click, and then it rests on the last, whose
    # corners it had on the way
    assert _seen(pg, 1) == ["outline", "#f3a712", True]
    assert pg.evaluate("""()=>{const e=document.querySelector(
      '#deck-stage .an-item[data-idx="1"]');return [
        '.an-morph path[stroke]',':scope>.an-shape-svg path'].map(q=>
          e.querySelector(q).getAttribute('stroke-linejoin'))}""") == [
              "miter", "miter"]
    pg.wait_for_timeout(900)
    assert _seen(pg, 1) == ["outline", "#f3a712", False]
    assert pg.evaluate("!document.querySelector('#deck-stage [data-morph]')")
    # a step back is at once
    _next(pg, "ArrowLeft", 80)
    assert _seen(pg, 1) == ["box", "#9cc4ee", False]
    _next(pg, "ArrowLeft", 80)
    assert _seen(pg) == ["2x=6", "#d0506b", False]
    pg.keyboard.press("Home")
    pg.wait_for_timeout(120)
    assert _seen(pg)[0] == "2x+4=10"
    # the slide goes on being the deck's own: nothing of the show is kept
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert _a(pg)["text"] == "$$ 2x+4=10 $$" and _a(pg, 1)["x"] == 10


# every frame for `ms`, how solid the slide and what is beside the object are
SOLID = """ms=>new Promise(ok=>{const t0=performance.now(),low=[];
  (function f(){
    const st=document.getElementById('deck-stage');
    [st.querySelector('.slide'),st.querySelector('.an-item[data-idx="1"]')]
      .forEach(e=>{if(e&&getComputedStyle(e).opacity!=='1')
        low.push(getComputedStyle(e).opacity);});
    if(performance.now()-t0<ms) requestAnimationFrame(f); else ok(low);
  })();})"""


def test_nothing_else_moves_while_a_step_is_played(deck):
    """A slide comes in when it is gone to. Drawn again where it is, for an
    edit or for the next step, it stays as it was: it does not fade."""
    pg = deck(_box(states=[{"x": 60}, {"x": 20}]), _box(x=70, y=10))
    pg.wait_for_timeout(500)
    _pane(pg)
    pg.click("#stppane [data-ck='chs-play']")
    assert pg.evaluate(SOLID, 1200) == []
    _present(pg)
    pg.wait_for_timeout(500)
    _next(pg, wait=0)
    assert pg.evaluate(SOLID, 700) == []


def test_a_picture_it_is_filled_with_comes_in_with_the_change(deck):
    """and not all at once when it is over: a drawn shape's picture is as
    hidden as the shape is while its change plays"""
    pg = deck(_box(fillc="#cc2200", states=[{"shape": "star5", "dur": 4,
              "fp": {"k": "pic", "src": SQUARE, "w": 1, "h": 1,
                     "c": "#000000"}}]))
    _present(pg)

    def middle():
        x, y = pg.evaluate("""()=>{const r=document.querySelector(
          '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2]}""")
        dot = {"x": x, "y": y, "width": 1, "height": 1}
        return pg.evaluate("""async b=>{const i=new Image();
          i.src='data:image/png;base64,'+b;await i.decode();
          const c=document.createElement('canvas').getContext('2d');
          c.drawImage(i,0,0);
          return [...c.getImageData(0,0,1,1).data].slice(0,3)}""",
                           base64.b64encode(pg.screenshot(clip=dot)).decode())

    def far(a, b):
        return sum(abs(p - q) for p, q in zip(a, b, strict=True))
    first = middle()
    _next(pg, wait=2600)
    late, moving = middle(), _seen(pg)[2]
    pg.wait_for_timeout(2200)
    last = middle()
    assert moving and far(first, last) > 100
    assert far(late, last) < far(late, first) / 2, (first, late, last)


SHADE = {"ang": 45, "d": 6, "b": 8, "a": .5, "c": "#000000"}
SUNSET = {"type": "linear", "ang": 90,
          "stops": [{"o": 0, "c": "#ff8800"}, {"o": 1, "c": "#0044ff"}]}
AT_REST = {
    "a list": {"html": '<p data-list="bullet">One</p><p data-list="number">'
                       'Two</p><p data-list="check" data-lc="#cc0000" '
                       'data-ls="1.6">Three</p>'},
    "marked words": {"html": '<p>Some <span data-hl="1" style="background-'
                             'color:#ffee00">marked</span> words</p>'},
    "lines of code": {"html": '<p data-st="pre">x = 1</p><p data-st="pre">'
                              'y = 2</p>'},
    "struck out": {"text": "Struck out", "strike": 1, "size": 6},
    "on a curve": {"text": "Curved words", "arc": 40, "size": 5},
    "a quiet line": {"html": '<p data-st="subtitle">Quiet</p>', "size": 6},
    "a star and its shadow": {"shape": "star5", "grad": SUNSET, "bgop": .5,
                              "shadow": SHADE},
    "a picture and its shadow": {
        "shape": "heart", "shadow": SHADE,
        "fp": {"k": "pic", "src": SQUARE, "w": 1, "h": 1, "c": "#000000"}},
    "an empty box and its shadow": {"shape": "rect", "fill": 0,
                                    "shadow": SHADE},
    "an empty box, turned": {"shape": "rect", "fill": 0, "rot": 15,
                             "shadow": SHADE},
    "nothing but a shadow": {"shape": "rect", "fill": 0, "color": "none",
                             "shadow": SHADE},
    "words and their shadow": {"text": "Words", "size": 6, "shadow": SHADE},
    "a card whose line is half clear": {"text": "Card", "bg": 1, "bw": 8,
                                        "bgc": "#cfe4ff", "bdc": "#1f3b5755"},
    "a gradient under such a line": {
        "shape": "rect", "sw": 12, "color": "#1f3b5755", "grad": {
            "type": "linear", "ang": 0, "stops": [{"o": 0, "c": "#bfe0ff"},
                                                  {"o": 1, "c": "#ffe0c0"}]}},
    "a thick line": {"shape": "rect", "sw": 14},
    "one that is turned": {"shape": "arrow", "rot": 30},
    "an equation": {"maths": 1, "text": "$$ \\frac{a}{b}=2 $$", "size": 6},
    "an equation and its shadow": {"maths": 1, "text": "$$ a+b=c $$",
                                   "size": 6, "shadow": SHADE},
    "a term that is cancelled": {"maths": 1, "size": 6,
                                 "text": "$$ \\cancel{x}+y $$"},
    "a bar over two letters": {"maths": 1, "size": 6,
                               "text": "$$ \\overline{ab}=c $$"},
    "a letter that is not shown": {"maths": 1, "size": 6,
                                   "text": "$$ \\phantom{x}y $$"},
    "words beside an equation": {"maths": 1,
                                 "text": "So $\\frac{a}{b}$ is it"},
    "a numbered equation": {"maths": 1, "eqn": 1, "text": "$$ a=b $$"},
    "powers and indices": {"html": "<p>m<sup>2</sup> CO<sub>2</sub></p>"},
}


def _saved(pg, to):
    """the web page saved from it, opened, and what goes wrong in it"""
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = to / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    # (a window that is full screen cannot be given another size)
    p2.add_init_script("Element.prototype.requestFullscreen=undefined")
    p2.goto(f.as_uri())
    p2.wait_for_timeout(700)
    return p2, errs


@pytest.mark.parametrize("where", ["the show", "a saved page"])
def test_nothing_goes_missing_when_it_begins_or_when_it_is_over(
        deck, tmp_path, where):
    """Its first moment and its last are drawn as it is drawn at rest: what
    is left out while it changes would go, and come back, all at once. In a
    saved page each click puts up another copy of the slide, and what is on
    its way goes on in it."""
    boxes = []
    for i, k in enumerate(AT_REST.values()):
        x, y = 2 + i % 5 * 19, 2 + i // 5 * 19
        k = {"color": "#1f3b57", **k, "x": x, "y": y,
             "states": [{"x": x + .02, "dur": 4}]}
        boxes.append({**_sh(), "w": 15, "h": 14, **k} if "shape" in k
                     else {"k": "text", "w": 17, "size": 3.4, "text": "a",
                           **k})
    pg, area = deck(*boxes), "#deck-stage"
    if where == "the show":
        _present(pg)
    else:
        (pg, errs), area = _saved(pg, tmp_path), "#jv-show"
        pg.evaluate("document.getElementById('jv-present').click()")
        pg.add_style_tag(content=".jv-num{display:none}")
        pg.wait_for_timeout(500)
    # a few at an edge are the browser's own smoothing. (The last object is
    # the picture every slide here has.)
    assert not {k: n for k, n in zip([*AT_REST, "the picture"], _ends(
        pg, len(boxes), area), strict=True) if max(n) > 150}
    assert where == "the show" or not errs


@pytest.mark.parametrize("off", ["the computer's", "the show's"])
def test_with_no_motion_they_still_change(deck, off):
    pg = deck(_eq(*SOLVE), _box(states=SHAPES))
    if off == "the computer's":
        pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    if off == "the show's":
        _next(pg, "a", 200)
    _next(pg, wait=60)
    assert _seen(pg) == ["2x=6", "#d0506b", False]
    _next(pg, wait=60)
    _next(pg, wait=60)
    assert _seen(pg, 1) == ["outline", "#f3a712", False]


def test_a_shape_takes_words_and_what_is_tied_to_it_follows(deck):
    pg = deck(_box(y=40, states=[
        {"k": "text", "text": "Hi", "h": None, "fh": 20, "color": "#101010",
         "bdc": "#1f5fa8", "sw": None, "bw": 2, "size": 4,
         "align": "center", "x": 50, "dur": 0.4}]),
        {"k": "arrow", "x1": 22, "y1": 50, "x2": 30, "y2": 95,
         "c1": {"i": 0}, "color": "#333333", "sw": 2})
    _present(pg)
    end = """document.querySelector('#deck-stage .an-arrow-line[data-idx="1"]')
      .getBoundingClientRect().right"""
    was = pg.evaluate(end)
    _next(pg, wait=900)
    assert "Hi" in pg.inner_text("#deck-stage .an-item[data-idx='0']")
    assert pg.evaluate(end) > was + 100
    _next(pg, "ArrowLeft", 100)
    assert pg.evaluate(end) == pytest.approx(was, abs=1)


def test_the_presenters_window_has_every_symbol(deck):
    """a rule MathJax writes once the window is open is its as well"""
    pg = deck(_eq(*SOLVE), _box(states=SHAPES))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    _present(pg)
    w.wait_for_timeout(300)
    drawn = r"""area=>[...document.querySelectorAll(area+' mjx-c')]
      .map(c=>getComputedStyle(c,'::before').content).join('')"""
    assert _seen(w, 0, "#jvp-now")[0] == "2x+4=10"
    assert w.evaluate(drawn, "#jvp-next") == '"2""x""=""6"'
    _next(pg, wait=300)
    assert _seen(w, 0, "#jvp-now") == ["2x=6", "#d0506b", True]
    pg.wait_for_timeout(1100)
    assert _seen(w, 0, "#jvp-now") == ["2x=6", "#d0506b", False]
    assert w.evaluate(drawn, "#jvp-next") == '"x""=""3"'
    _next(pg, wait=1300)
    assert _seen(w, 1, "#jvp-next") == ["outline", "#f3a712", False]
    w.close()


def test_the_story_and_the_scrolling_page(deck):
    pg = deck(_eq(*SOLVE), _box(states=SHAPES))
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(1200)
    stop = "#story-strip .story-stop[data-stop='%d']"
    assert [_seen(pg, 0, stop % i)[0] for i in range(4)] == [
        "2x+4=10", "2x=6", "x=3", "x=3"]
    assert [_seen(pg, 1, stop % i)[0] for i in range(4)] == [
        "box", "box", "box", "outline"]
    pg.evaluate("s=>document.querySelector(s).click()", stop % 1)
    pg.wait_for_timeout(700)
    assert _seen(pg)[0] == "2x=6"
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('pr-scroll').click()")
    page = ".deck-scroll-body .print-page"
    pg.wait_for_selector(page)
    seen = []
    for _ in range(14):
        pg.wait_for_timeout(450)
        seen.append([_seen(pg, 0, page), _seen(pg, 1, page)])
    assert ["2x=6", "#d0506b", True] in [s[0] for s in seen], seen
    assert seen[-1] == [["x=3", "#d0506b", False],
                        ["outline", "#f3a712", False]], seen


# --------------------------------------------------------------------------
# out of the app


def test_a_saved_page_plays_them(deck, tmp_path):
    p2, errs = _saved(deck(_eq(*SOLVE), _box(states=SHAPES)), tmp_path)
    page, show = "#print-root>.print-page", "#jv-show"
    # read and printed, they are the last
    assert _seen(p2, 0, page) == ["x=3", "#d0506b", False]
    assert _seen(p2, 1, page) == ["outline", "#f3a712", False]
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(500)
    assert _seen(p2, 0, show)[0] == "2x+4=10"
    assert _seen(p2, 1, show) == ["box", "#9cc4ee", False]
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert _seen(p2, 0, show) == ["2x=6", "#d0506b", True]
    # the slide is fitted to a window of another size, and it goes on
    wide = "document.querySelector('#jv-show .print-page')" \
           ".getBoundingClientRect().width"
    was = p2.evaluate(wide)
    p2.set_viewport_size({"width": 700, "height": 900})
    p2.wait_for_timeout(120)
    assert _seen(p2, 0, show)[2] and p2.evaluate(wide) < was
    p2.wait_for_timeout(1100)
    assert _seen(p2, 0, show) == ["2x=6", "#d0506b", False]
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(200)
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert _seen(p2, 1, show)[2]
    p2.wait_for_timeout(2200)
    assert _seen(p2, 1, show) == ["outline", "#f3a712", False]
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(150)
    assert _seen(p2, 1, show) == ["box", "#9cc4ee", False]
    p2.close()
    assert not errs, errs


def test_a_pdf_and_a_page_for_each_click(deck):
    pg = deck(_eq(*SOLVE))
    got = pg.evaluate(r"""()=>{const r=SemDeckStepsRoot();
      const out=[...r.querySelectorAll(':scope>.print-page')].map(p=>
        [...p.querySelectorAll('mjx-c')].map(c=>String.fromCharCode(
          parseInt(c.className.slice(5),16))).join(''));
      r.remove();return out;}""")
    assert got == ["2x+4=10", "2x=6", "x=3"]


def test_powerpoint_has_an_object_for_each(deck):
    pg = deck(_eq(*SOLVE), _box(states=SHAPES))
    pg.evaluate("window.__p=window.SemDeckPptx();0")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert ("3 equation or shape steps (one replaces another, all at once"
            in pg.inner_text("#ask-dlg"))
    pg.click("#ask-ok")
    data = base64.b64decode(pg.evaluate("""async () => {
      const r = await window.__p;
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))
    slide = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()
    names = re.findall(r'<p:cNvPr id="\d+" name="([^"]*)"', slide)
    assert [n for n in names if "step" in n] == [
        "Equation, step 1 of 3", "Equation, step 2 of 3",
        "Equation, step 3 of 3", "Shape, step 1 of 2", "Shape, step 2 of 2"]
    # the first of each there from the start, and each of the others brought
    # by a click that takes the one before away
    assert re.findall(r'presetClass="(\w+)"', slide) == ["exit", "entr"] * 3
    assert slide.count('nodeType="clickEffect"') == 3
    assert 'prst="star5"' in slide and 'prst="ellipse"' not in slide


# --------------------------------------------------------------------------
# what else is done with them


def test_a_copy_has_its_steps_and_its_own_place_in_them(deck):
    pg = deck(_eq(*SOLVE))
    _pane(pg)
    press(pg, "chs-1")
    pg.wait_for_timeout(1100)
    pg.keyboard.press("Escape")
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    a, b = _a(pg), _a(pg, 2)
    assert b["text"] == a["text"] and b["y"] == a["y"] + 3
    assert b.get("oid") != a.get("oid")
    # beside the first at every step
    a["states"][1]["y"] += 3
    assert b["states"] == a["states"]


def test_find_and_replace_reaches_every_step(deck):
    pg = deck(_eq(*SOLVE))
    n = pg.evaluate("""()=>{const s=SemApp.deckPres().slides[0];
      return JSON.stringify(s).split('x').length-1;}""")
    assert n
    pg.keyboard.press("Control+h")
    pg.wait_for_timeout(400)
    boxes = pg.evaluate("""()=>[...document.querySelectorAll('input')]
      .filter(e=>e.offsetParent&&/find|replace/i.test(e.placeholder
        +(e.getAttribute('aria-label')||''))).map(e=>{
          e.id=e.id||'q'+Math.random().toString(36).slice(2);
          return [e.id,e.placeholder,e.getAttribute('aria-label')]})""")
    assert len(boxes) >= 2, boxes
    pg.fill("#" + boxes[0][0], "=")
    pg.fill("#" + boxes[1][0], "\\approx")
    pg.wait_for_timeout(500)
    pg.evaluate("""()=>[...document.querySelectorAll('button')].find(b=>
      b.offsetParent&&/^Replace all/i.test(b.textContent.trim())).click()""")
    pg.wait_for_timeout(500)
    a = _a(pg)
    assert "approx" in a["text"]
    assert all("approx" in s["text"] for s in a["states"]), a


# --------------------------------------------------------------------------
# the ways of the gallery, and their code


def test_an_equation_is_written_as_code(deck):
    pg = deck(_eq("a+b=c"))
    _pane(pg)
    said = _own(pg, "const steps = eq => [eq, 'b=c-a', "
                    "{tex: 'a=c-b', color: 'accent'}, eq];")
    assert "Done. The equations are kept with it" in said, said
    a = _a(pg)
    assert a["states"] == [
        {"text": "$$ b=c-a $$"}, {"text": "$$ a=c-b $$", "color": "@accent"},
        {"text": "$$ a+b=c $$"}]
    assert a["gen"]["lang"] == "javascript"
    # played at once, so that it is seen
    assert pg.inner_text(BOX + "[data-ck='chs-play']").strip() == "Stop"
    _shot(pg, "equation-steps-code")
    # what is wrong is said, and what it had is kept
    said = type_code(pg, "const steps = eq => [eq, {latex: 'x'}];")
    assert '"latex" is not something an equation has' in said, said
    assert _a(pg)["states"] == a["states"]
    # with its code folded away, the slip is still there to be read
    press(pg, "chs-fold")
    assert "is not something an equation has" in pg.inner_text(
        BOX + ".fpn-bad")
    press(pg, "chs-fold")
    type_code(pg, "const steps = eq => [eq, 'b=c-a'];")
    assert "has changed since" not in says(pg)
    # its steps are out of date once it is another equation
    pg.evaluate("SemApp.deckPres().slides[0].annots[0].text='$$ a=b $$'")
    pg.keyboard.press("Escape")
    _pane(pg)
    assert "the equation it starts from has changed since" in says(pg)


def test_a_shape_is_written_as_code(deck):
    pg = deck(_box())
    _pane(pg)
    said = _own(pg, "function steps(shape) { return [shape, "
                    "{type: 'star', x: shape.x + 20}, "
                    "[{type: 'circle', fill: null}, {text: 'Hi'}]]; }")
    assert "Done. The shapes are kept with it" in said, said
    st = _a(pg)["states"]
    assert st[0] == {"shape": "star5", "x": 30}
    assert st[1] == {"shape": "ellipse", "fill": 0, "fillc": None}
    assert st[2]["on"] == 1 and st[2]["k"] == "text" and st[2]["fh"] == 20
    # the steps off, and its code with them
    press(pg, "chs-off")
    assert "gen" not in _a(pg) and "states" not in _a(pg)
    assert "Turn into another shape" in says(pg)
    _undo(pg)
    assert _a(pg)["states"] == st


def test_an_answer_waits_until_it_is_let_go(deck):
    pg = deck(_box())
    _pane(pg)
    take(pg, "card")
    code(pg)
    press(pg, "chs-0")
    pg.fill(BOX + ".scr-ta", "async function steps(shape) {\n"
            "  await new Promise(go => setTimeout(go, 700));\n"
            "  return [shape, {type: 'circle'}];\n}")
    pg.press(BOX + ".scr-ta", "Shift+Enter")
    across, _ = _drag(pg, 0, 200, 0, wait=1500)
    assert "Done." in done(pg)
    a = _a(pg)
    assert a["states"] == [{"shape": "ellipse"}]
    assert a["x"] == pytest.approx(10 + across, abs=1.5)


def test_the_ways_there_are_for_each(deck):
    """An equation, a shape and a text box each have their own, played on the
    object itself; a pick makes steps that are kept, and Cancel makes none."""
    # (clear of the text pop-up, which is pinned open under the equation)
    pg = deck(_eq("2x+4=10"), _box(x=78, shape="star5"),
              _words("42 people"))
    want = {0: {"write", "light", "solve", "own"},
            1: {"grow", "card", "gear", "own"},
            2: {"count", "letters", "say", "own"}}
    for i, some in want.items():
        _pane(pg, i)
        had = set(ways(pg)) | {"own"}
        assert some <= had, (i, had)
        # its own words, or its own outline, is what the tiles play
        pg.wait_for_function("document.querySelectorAll('#wpk-dlg .fpk-tile "
                             ".an-item').length>2")
        _shot(pg, f"ways-{i}")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        assert not pg.is_visible("#wpk-dlg")
        assert "gen" not in _a(pg, i) and "states" not in _a(pg, i)
    _pane(pg, 2)
    take(pg, "count")
    a = _a(pg, 2)
    assert a["gen"]["eg"] == "count" and a["text"] == "42 people"
    counts = [s["text"] for s in a["states"] if "text" in s]
    assert len(set(counts)) > 5 and counts[-1] == "42 people"
    # a long run in one click is one picture, with a slider through it
    assert len(cards(pg)) < 5
    press(pg, "chs-play")                            # (it was playing)
    press(pg, f"chs-{len(a['states'])}")
    at = pg.locator(BOX + ".kn-range[data-ck='chs-at']")
    assert at.count() == 1
    at.evaluate("e=>{e.value=2;e.dispatchEvent(new Event('input',"
                "{bubbles:true}));}")
    pg.wait_for_timeout(300)
    said = pg.evaluate("document.querySelector('#deck-stage .an-item"
                       "[data-idx=\"2\"] .an-tx').innerText.trim()")
    assert re.match(r"\d+ people$", said) and said != "42 people"
    _undo(pg)
    assert "states" not in _a(pg, 2)


def test_the_animation_panel_has_a_way_to_them(deck):
    """What it turns into is with the rest of its animation: a way to pick
    one, and to play, change and take off what it has."""
    pg = deck(_box(shape="star5"), _box(x=60, y=20))
    _click(pg, 0)
    _tab(pg, "animation")
    panel = "#animpane-cfg"

    def act(words, wait=400):
        pg.click(f"{panel} button:has-text('{words}')")
        pg.wait_for_timeout(wait)

    def back():
        pg.evaluate("document.getElementById('vw-anim').click()")
        pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
        pg.wait_for_timeout(400)
        return pg.inner_text(panel)
    back()
    act("Pick a way")
    pg.click("#wpk-dlg .fpk-tile[data-way=card]")
    made(pg)
    assert _a(pg)["gen"]["eg"] == "card" and pg.is_visible("#stppane")
    pg.wait_for_timeout(2500)
    says = back()
    assert "Turns into something else" in says
    assert "Turn it over. 1 click." in says, says
    act("Play here", 850)
    assert _seen(pg)[2] is True
    pg.wait_for_timeout(2500)
    act("Change the steps")
    assert pg.is_visible("#stppane") and len(cards(pg)) == 4
    back()
    act("Remove the steps")
    assert "states" not in _a(pg) and "gen" not in _a(pg)
    assert "Pick a way" in pg.inner_text(panel)
    _undo(pg)
    assert _a(pg)["gen"]["eg"] == "card"
    # two things at once are not one that turns into another
    _click(pg, 1, shift=True)
    pg.wait_for_timeout(400)
    assert "Turns into something else" not in pg.inner_text(panel)


def test_a_slider_of_it_makes_its_steps_anew(deck):
    pg = deck(_box(shape="star5"))
    _pane(pg)
    take(pg, "pie")
    one = _a(pg)
    states = "JSON.stringify(SemApp.deckPres().slides[0].annots[0].states)"
    pg.evaluate(f"window.was={states}")
    k = knob(pg, "to")
    assert k.count() == 1, says(pg)
    k.evaluate("e=>{e.value=30;e.dispatchEvent(new Event('input',"
               "{bubbles:true}));e.dispatchEvent(new Event('change',"
               "{bubbles:true}));}")
    pg.wait_for_function(f"{states}!==window.was")
    pg.wait_for_timeout(300)
    assert "30" in _a(pg)["gen"]["src"]
    _undo(pg)
    assert _a(pg)["states"] == one["states"]


def test_every_way_runs(deck):
    """on an equation, a shape and a text box, and does something"""
    pg = deck(_eq("2x+4=10"), _box(x=78), _words("42 people"))
    for i in range(3):
        _pane(pg, i)
        for n, way in enumerate(ways(pg)):
            if n:
                ways(pg)
            pg.click(f"#wpk-dlg .fpk-tile[data-way={way}]")
            made(pg)
            a = _a(pg, i)
            assert a["gen"]["eg"] == way and a["states"], (i, way)
            assert not shown(pg, ".fpn-bad"), (way, says(pg))
        press(pg, "chs-off")
