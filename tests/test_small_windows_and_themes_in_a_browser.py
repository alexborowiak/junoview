"""What the window's size, its scroll bars and its colours change.

A window that changes size keeps what is open inside it and the caret where
it was; a row that slides has no scroll bar over its words; a lit button can
be read, in a colour scheme and in Windows high contrast.

Scroll bars take room on Windows, and the browser these suites start hides
them: a test that needs them starts one that does not (``barred``).

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

from test_interactive_guides_in_a_browser import (  # noqa: F401
    _new,
    _open,
    chromium,
    site,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the middle of the button that says these words
AT = """([root,words])=>{const say=e=>(e.innerText||'')
    .replace(/\\s+/g,' ').trim(),
  all=[...document.querySelectorAll(root+' button')].filter(
    e=>e.getClientRects().length),
  b=all.find(e=>say(e)===words)||all.find(e=>say(e).startsWith(words));
  if(!b)return null;b.scrollIntoView({block:'nearest'});
  const r=b.getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2];}"""
# the last of these that is drawn: [left, top, right, bottom, is it inside
# the window]
BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(
  e=>e.getClientRects().length).pop();if(!e)return null;
  const r=e.getBoundingClientRect();
  return [r.left,r.top,r.right,r.bottom,r.left>=0&&r.top>=0
    &&r.right<=innerWidth+1&&r.bottom<=innerHeight+1];}"""
# how much taller than its content's room a row is: its border, and its bar
BAR = """s=>{const e=document.querySelector(s);
  return e.offsetHeight-e.clientHeight;}"""


@pytest.fixture
def barred(chromium):  # noqa: F811
    """The same browser with its scroll bars drawn, taking their room."""
    b = chromium.browser_type.launch(
        ignore_default_args=["--hide-scrollbars"])
    ctx = b.new_context()
    page = ctx.new_page()
    room = page.evaluate(
        "()=>{const d=document.createElement('div');d.style.cssText="
        "'width:90px;height:90px;overflow:scroll';document.body.append(d);"
        "return d.offsetWidth-d.clientWidth;}")
    ctx.close()
    if not room:
        b.close()
        pytest.skip("scroll bars here lie over the page")
    yield b
    b.close()


def _hit(page, root: str, words: str, wait: int = 400) -> None:
    at = page.evaluate(AT, [root, words])
    assert at, words
    page.mouse.click(at[0], at[1])
    page.wait_for_timeout(wait)


def _size(page, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.wait_for_timeout(500)


def _box(page, words: str, done: bool = True) -> None:
    """A text box on the slide with these words, picked when done."""
    _hit(page, "#rbn-tabs", "Text", 250)
    _hit(page, "#edit-tools", "Text box")
    page.keyboard.type(words)
    if done:
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)


def test_a_sliding_row_has_no_bar_and_the_wheel_moves_it(barred, site):  # noqa: F811
    ctx, page, errors = _open(barred, site, width=1300, height=760)
    _new(page)
    _size(page, 620, 700)
    row = page.evaluate(
        "()=>{const e=document.getElementById('rbn-tabs'),"
        "r=e.getBoundingClientRect();return [e.scrollWidth-e.clientWidth,"
        "r.left+r.width/2,r.top+r.height/2];}")
    assert row[0] > 20, row          # it is a window the tabs do not fit
    assert page.evaluate(BAR, "#rbn-tabs") <= 2
    assert page.evaluate(BAR, "#deck-qat") <= 2
    page.mouse.move(row[1], row[2])
    page.mouse.wheel(0, 900)
    page.wait_for_timeout(300)
    at = "()=>document.getElementById('rbn-tabs').scrollLeft"
    assert page.evaluate(at) >= row[0] - 2
    # fitted again, the row stays where it was slid
    _size(page, 610, 700)
    assert page.evaluate(at) >= row[0] - 2
    assert errors == []
    ctx.close()


@pytest.mark.parametrize("width", [1300, 390])
def test_a_logbooks_left_column_holds_its_head(barred, site, width):  # noqa: F811
    ctx, page, errors = _open(barred, site, width=1300, height=760)
    _new(page, "log")
    _size(page, width, 760)
    column = page.evaluate(
        "()=>{const n=document.getElementById('lb-nav'),"
        "x=n.querySelector('.dock-shut').getBoundingClientRect(),"
        "r=n.getBoundingClientRect();return {over:n.scrollWidth-"
        "n.clientWidth,past:x.right-(r.left+n.clientLeft+n.clientWidth)};}")
    assert column["over"] <= 0, column     # no bar along the column's foot
    assert column["past"] <= 0, column
    assert errors == []
    ctx.close()


def test_an_open_menu_follows_the_window(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page)
    _hit(page, "#rbn-tabs", "Text", 250)
    _hit(page, "#edit-tools", "Text styles")
    menu = ".sh-menu:not([hidden])"
    was = page.evaluate(BOX, menu)
    assert was and was[4], was
    _size(page, 800, 560)
    small = page.evaluate(BOX, menu)
    assert small and small[4], small
    _size(page, 1300, 760)
    back = page.evaluate(BOX, menu)
    assert back and abs(back[0] - was[0]) <= 2, (was, back)
    assert errors == []
    ctx.close()


def test_the_open_pop_up_stays_in_the_window(barred, site):  # noqa: F811
    ctx, page, errors = _open(barred, site, width=1300, height=760)
    _hit(page, "body", "Open ▾")
    _hit(page, "body", "Notebook, .md, .tex or .csv", 600)
    for width, height in ((1300, 760), (760, 700), (390, 780)):
        _size(page, width, height)
        box = page.evaluate(BOX, "#open-pop")
        assert box and box[4], (width, box)
        assert page.evaluate(BAR, ".op-tabs") <= 2, width
        # every kind of file can be pressed
        assert page.evaluate(
            "()=>{const p=document.getElementById('open-pop')"
            ".getBoundingClientRect();return [...document.querySelectorAll("
            "'#open-pop .op-tab')].filter(e=>e.getClientRects().length)"
            ".every(e=>{const r=e.getBoundingClientRect();return "
            "r.left>=p.left&&r.right<=p.right;});}"), width
    page.keyboard.press("Escape")
    assert page.evaluate(BOX, "#open-pop") is None
    assert errors == []
    ctx.close()


def test_the_caret_stays_when_the_window_changes_size(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page)
    _box(page, "one three", done=False)
    for _ in range(5):
        page.keyboard.press("ArrowLeft")
    _size(page, 1000, 640)
    page.keyboard.type("two ")
    page.wait_for_timeout(200)
    assert page.evaluate("()=>(document.activeElement.innerText||'')"
                         ".trim()") == "one two three"
    assert errors == []
    ctx.close()


def test_the_theme_list_scrolls_down_in_a_low_window(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page)
    _size(page, 867, 507)
    _hit(page, "body", "File ▾")
    _hit(page, ".dc-menu", "Theme")
    menu = page.evaluate(
        "()=>{const m=document.querySelector('.jv-scheme-menu'),"
        "o=[...m.querySelectorAll('.jv-scheme-opt')].pop();"
        "const sideways=m.scrollWidth-m.clientWidth;"
        "m.scrollTop=m.scrollHeight;const r=o.getBoundingClientRect(),"
        "b=m.getBoundingClientRect();return {sideways,last:"
        "r.left>=b.left&&r.right<=b.right&&r.bottom<=b.bottom};}")
    assert menu == {"sideways": 0, "last": True}
    assert page.evaluate(BOX, ".jv-scheme-menu")[4]
    assert errors == []
    ctx.close()


def test_a_phones_menu_keeps_its_keys_in_their_buttons(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page)
    _box(page, "Some words")
    _size(page, 390, 780)
    at = page.evaluate(BOX, "#deck-stage .an-item.sel")
    page.mouse.click((at[0] + at[2]) / 2, (at[1] + at[3]) / 2,
                     button="right")
    page.wait_for_timeout(400)
    menu = page.evaluate(
        "()=>{const m=[...document.querySelectorAll('#canvas-menu')].filter("
        "e=>e.getClientRects().length).pop();return {sideways:m.scrollWidth"
        "-m.clientWidth,keys:m.querySelectorAll('kbd').length,past:["
        "...m.querySelectorAll('button')].filter(b=>{const k=b"
        ".querySelector('kbd');return k&&k.getBoundingClientRect().right>"
        "b.getBoundingClientRect().right+1;}).map(b=>b.innerText)};}")
    assert menu["keys"] > 3, menu
    assert menu["past"] == [] and menu["sideways"] <= 0, menu
    assert errors == []
    ctx.close()


def test_a_lit_button_is_read_in_colourful(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page, "log")
    page.evaluate("()=>SemTheme.applyScheme('colourful')")
    page.wait_for_timeout(400)
    told = page.evaluate("""()=>{
      const px=c=>{const x=document.createElement('canvas').getContext('2d');
        x.fillStyle=c;x.fillRect(0,0,1,1);
        return [...x.getImageData(0,0,1,1).data].slice(0,3);},
      lum=p=>{const v=p.map(n=>{n/=255;return n<=.03928?n/12.92
        :((n+.055)/1.055)**2.4;});
        return .2126*v[0]+.7152*v[1]+.0722*v[2];};
      return [...document.querySelectorAll('.edit-tools .rbn-seg>.dbtn'
        +'[aria-pressed="true"]')].filter(e=>e.getClientRects().length)
        .map(e=>{const c=getComputedStyle(e),a=lum(px(c.color)),
          b=lum(px(c.backgroundColor));
          return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);});}""")
    assert told and min(told) >= 4.5, told
    assert errors == []
    ctx.close()


def test_high_contrast_tells_what_is_lit_and_keeps_swatches(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    page.emulate_media(forced_colors="active")
    _new(page)
    _box(page, "Some words")
    _hit(page, "#rbn-tabs", "Text box", 300)
    tabs = page.evaluate(
        "()=>[...document.querySelectorAll('#rbn-tabs [role=tab]')].filter("
        "e=>e.getClientRects().length).map(e=>[e.getAttribute("
        "'aria-selected'),getComputedStyle(e).outlineStyle])")
    assert [line for on, line in tabs if on == "true"] == ["solid"], tabs
    assert {line for on, line in tabs if on != "true"} == {"none"}, tabs
    colours = page.evaluate(
        "()=>[...new Set([...document.querySelectorAll('#edit-tools .qk-sw')]"
        ".filter(e=>e.getClientRects().length).map(e=>getComputedStyle(e)"
        ".backgroundColor))]")
    assert len(colours) > 3, colours
    assert errors == []
    ctx.close()


def test_scroll_bars_are_drawn_for_a_dark_and_a_light_ground(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=760)
    _new(page)
    seen = page.evaluate(
        "()=>['html','.film-row','#deck-stage'].map(s=>getComputedStyle("
        "document.querySelector(s)).scrollbarColor)")
    assert len(set(seen)) == 1 and seen[0] != "auto", seen
    assert errors == []
    ctx.close()
