# ruff: noqa: F811
"""Writing in a logbook as in any word processor, in Chromium.

* Page Down and Page Up take the caret a window along and back to the line it
  left; Ctrl+Up and Ctrl+Down go by paragraph.
* What is typed past the foot of a page is on a new page, on screen.
* The ribbon says what the caret is in: its alignment, raised or lowered.
* A double-click takes the word and not the space after it.
* A word dragged elsewhere leaves one space and takes one, in one undo, with
  changes tracked too.
* Pictures dropped together are one undo, and undoing a picture's move shows
  it where it is back.
* Bold by key goes on working after a size is chosen.
* "[] " at the start of a line begins a checklist, one undo gives it back.
* Find starts where the reader is and never types over the page.
* The list of headings says which one is being read.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from workspace_browser_helpers import (  # noqa: F401
    app,
    browser,
    logbook,
    press,
    rect,
    scroll,
    show,
    talk,
)

# the line the caret is in, its place in it, and how far down the window
CARET = """() => {const s=getSelection(),n=s.focusNode,
    p=(n.nodeType===1?n:n.parentElement).closest('p'),
    r=document.createRange();
  r.setStart(p,0);r.setEnd(n,s.focusOffset);
  const c=document.createRange();c.setStart(n,s.focusOffset);
  const b=c.getClientRects()[0]||p.getBoundingClientRect();
  return [p.textContent.split(' ').slice(0,2).join(' '),r.toString().length,
    Math.round(b.top)];}"""
TEXT = "document.querySelector('#deck-stage .lb-tx').innerText"


def _diary(app, rec=None):
    pg = app([rec or logbook("Diary")])
    show(pg, "Diary", ".lb-tx")
    return pg


def _put(pg, words, at=0):
    """A press that puts the caret in the paragraph that begins so."""
    x, y = pg.evaluate("""([w,at])=>{
      const p=[...document.querySelectorAll('#deck-stage .lb-tx p')]
        .find(p=>p.textContent.startsWith(w));
      p.scrollIntoView({block:'center',behavior:'instant'});
      const n=document.createTreeWalker(p,NodeFilter.SHOW_TEXT).nextNode(),
        r=document.createRange();r.setStart(n,at);r.setEnd(n,at+1);
      const b=r.getBoundingClientRect();return [b.left+1,b.top+b.height/2];}
      """, [words, at])
    pg.wait_for_timeout(250)
    x, y = pg.evaluate("""([w,at])=>{
      const p=[...document.querySelectorAll('#deck-stage .lb-tx p')]
        .find(p=>p.textContent.startsWith(w));
      const n=document.createTreeWalker(p,NodeFilter.SHOW_TEXT).nextNode(),
        r=document.createRange();r.setStart(n,at);r.setEnd(n,at+1);
      const b=r.getBoundingClientRect();return [b.left+1,b.top+b.height/2];}
      """, [words, at])
    pg.mouse.click(x, y)
    pg.wait_for_timeout(350)


def _keys(pg, *ks):
    for k in ks:
        pg.keyboard.press(k)
        pg.wait_for_timeout(160)


def test_page_down_and_up_go_and_come_back(app):
    pg = _diary(app)
    _put(pg, "Line 2.", 5)
    was = pg.evaluate(CARET)
    _keys(pg, "PageDown", "PageDown")
    far = pg.evaluate(CARET)
    assert int(far[0].split()[1].rstrip(".")) > 4, (was, far)
    _, top, _, h = rect(pg, "#deck-stage")
    assert top <= far[2] <= top + h, "the caret went off the window"
    _keys(pg, "PageUp", "PageUp")
    assert pg.evaluate(CARET)[:2] == was[:2]


def test_ctrl_up_and_down_go_by_paragraph(app):
    pg = _diary(app)
    _put(pg, "Line 3.", 30)
    _keys(pg, "Control+ArrowUp")
    first = pg.evaluate(CARET)
    _keys(pg, "Control+ArrowUp")
    before = pg.evaluate(CARET)
    _keys(pg, "Control+ArrowDown", "Control+ArrowDown")
    after = pg.evaluate(CARET)
    assert [first[:2], before[:2], after[:2]] == [
        ["Line 3.", 0], ["Line 2.", 0], ["Line 4.", 0]]


def test_what_is_typed_past_the_foot_is_on_a_page_in_view(app):
    pg = _diary(app, logbook("Diary", 1, 3))
    _put(pg, "Line 2.")
    _keys(pg, "Control+End")
    for i in range(22):
        pg.keyboard.press("Enter")
        pg.keyboard.type(f"More {i}")
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(500)
    _, top, _, h = rect(pg, "#deck-stage")
    y = pg.evaluate(CARET)[2]
    assert top < y < top + h - 10, (top, y, h)


ON = ("ids => ids.map(i=>document.getElementById(i)"
      ".getAttribute('aria-pressed')==='true')")


def test_the_ribbon_says_what_the_caret_is_in(app):
    rec = logbook("Diary", 1, 2)
    rec["flow"] = {
        "html": "<p>Plain here</p><p>In the middle</p>"
                "<p>Ten<sup>superscript</sup> and <b>bold words</b></p>",
        "text": "Plain here\nIn the middle\nTensuperscript and bold words"}
    pg = _diary(app, rec)
    ids = ["fmt-al-left", "fmt-al-center"]
    _put(pg, "In the", 3)
    press(pg, "#fmt-al-center")
    _put(pg, "Plain", 2)
    assert pg.evaluate(ON, ids) == [True, False]
    # by key as by the mouse
    _keys(pg, "ArrowDown")
    assert pg.evaluate(ON, ids) == [False, True]
    _put(pg, "Ten")
    _keys(pg, *["ArrowRight"] * 6)
    sup = pg.evaluate("""() => [...document.querySelectorAll(
      '[aria-pressed="true"]')].map(b=>b.id)""")
    assert any("sup" in i for i in sup), sup


def test_a_double_click_takes_the_word_alone(app):
    pg = _diary(app)
    _put(pg, "Line 2.", 9)
    x, y = pg.evaluate("""() => {const s=getSelection().getRangeAt(0)
      .getClientRects()[0];return [s.left+2,s.top+s.height/2];}""")
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    got = pg.evaluate("String(getSelection())")
    assert got and got == got.strip(), repr(got)


PICK = """w => {const e=document.activeElement,
    t=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let n;
  while((n=t.nextNode())){const i=n.nodeValue.indexOf(w);if(i<0) continue;
    const r=document.createRange(),s=getSelection();
    r.setStart(n,i);r.setEnd(n,i+w.length);
    s.removeAllRanges();s.addRange(r);return true;}
  return false;}"""


def _drag_word(pg, word, to):
    """The word, double-clicked and dragged to just before another."""
    at = """([w,k])=>{const t=document.createTreeWalker(
      document.querySelector('#deck-stage .lb-tx'),NodeFilter.SHOW_TEXT);
      let n;while((n=t.nextNode())){const i=n.nodeValue.indexOf(w);
        if(i<0) continue;const r=document.createRange();
        r.setStart(n,i);r.setEnd(n,i+w.length);
        const b=r.getBoundingClientRect();
        return [k?b.left+1:b.left+b.width/2,b.top+b.height/2];}}"""
    x, y = pg.evaluate(at, [word, 0])
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    x1, y1 = pg.evaluate(at, [to, 1])
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 6, y + 3, steps=3)
    pg.mouse.move(x1, y1, steps=12)
    pg.wait_for_timeout(250)
    pg.mouse.up()
    pg.wait_for_timeout(700)


# the line as written, with its tracked changes (the browser's own spans
# round dropped words never reach the file)
MOVED = ("document.querySelector('#deck-stage .lb-tx p').innerHTML"
         ".replace(/ data-[a-z]+=\"[^\"]*\"|<\\/?span[^>]*>/g,'')")


def test_a_word_dragged_is_one_step_with_changes_tracked_or_not(app):
    rec = logbook("Diary", 1, 1)
    words = "The first sentence has words. The second has others."
    rec["flow"] = {"html": f"<p>{words}</p>", "text": words}
    pg = _diary(app, rec)
    _put(pg, "The first")
    _drag_word(pg, "first", "others")
    assert pg.evaluate(MOVED) == (
        "The sentence has words. The second has first others.")
    _keys(pg, "Control+z")
    assert pg.evaluate(MOVED) == words
    press(pg, "#rbn-tab-lbreview")
    press(pg, "#lb-track")
    _put(pg, "The first")
    _drag_word(pg, "first", "others")
    assert pg.evaluate(MOVED) == (
        "The<del> first</del> sentence has words. "
        "The second has <ins>first </ins>others.")
    _keys(pg, "Control+z")
    assert pg.evaluate(MOVED) == words
    _keys(pg, "Control+y")
    assert "<ins>first </ins>others" in pg.evaluate(MOVED)


PICS = "#deck-stage .annot-layer .an-image"


def test_pictures_in_a_logbook_come_together_and_come_back_into_view(app):
    pg = _diary(app, logbook("Diary", 3, 6))
    _put(pg, "Line 2.")
    pg.evaluate("""async()=>{const dt=new DataTransfer();
      for(const n of ['a.png','b.png']){const c=document.createElement('canvas');
        c.width=300;c.height=200;c.getContext('2d').fillRect(0,0,300,200);
        const b=await new Promise(r=>c.toBlob(r,'image/png'));
        dt.items.add(new File([b],n,{type:'image/png'}));}
      const p=[...document.querySelectorAll('#deck-stage .lb-tx p')]
        .find(p=>p.textContent.startsWith('Line 3.')),
        b=p.getBoundingClientRect(),x=b.left+60,y=b.top+4;
      document.elementFromPoint(x,y).dispatchEvent(new DragEvent('drop',
        {bubbles:true,cancelable:true,clientX:x,clientY:y,dataTransfer:dt}));
      }""")
    pg.wait_for_function(f"document.querySelectorAll('{PICS}').length===2",
                         timeout=8000)
    pg.wait_for_timeout(900)
    _keys(pg, "Control+z")
    pg.wait_for_timeout(500)
    assert pg.evaluate(f"document.querySelectorAll('{PICS}').length") == 0
    _keys(pg, "Control+y")
    pg.wait_for_function(f"document.querySelectorAll('{PICS}').length===2",
                         timeout=8000)
    # one of them held at the foot of the window goes pages down; undone, it
    # is back in its place and in view there
    pg.wait_for_timeout(500)
    x, y, w, h = rect(pg, PICS)
    _, top, _, tall = rect(pg, "#deck-stage")
    pg.mouse.click(x + w / 2, y + h / 2)
    pg.wait_for_timeout(300)
    pg.mouse.move(x + w / 2, y + h / 2)
    pg.mouse.down()
    pg.mouse.move(x + w / 2 + 8, top + tall - 14, steps=12)
    pg.wait_for_timeout(1500)
    pg.mouse.move(x + w / 2 + 8, top + tall - 200, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(700)
    far = pg.evaluate("document.querySelector('#deck-stage').scrollTop")
    assert far > 500
    _keys(pg, "Control+z")
    pg.wait_for_timeout(700)
    _, y2, _, h2 = rect(pg, PICS + ".sel")
    assert top - h2 / 2 < y2 < top + tall - h2 / 2, (y2, top, tall)
    assert pg.evaluate("document.querySelector('#deck-stage').scrollTop") < far


def test_bold_by_key_lasts_after_a_size(app):
    """A size sets the browser's own switch to styles, and bold put on as a
    style is not kept: each is put on its own way, and both are there when
    the file is opened again."""
    rec = logbook("Diary", 1, 1)
    rec["flow"] = {"html": "<p>One two three four five</p>",
                   "text": "One two three four five"}
    pg = app([rec, talk("Talk", 1)])
    show(pg, "Diary", ".lb-tx")
    _put(pg, "One")
    for word, how in (("two", "#fmt-bigger"), ("four", "Control+b"),
                      ("five", "Control+i")):
        assert pg.evaluate(PICK, word)
        pg.wait_for_timeout(200)
        if how.startswith("#"):
            press(pg, how)
        else:
            _keys(pg, how)
    pg.wait_for_timeout(300)
    show(pg, "Talk")
    show(pg, "Diary", ".lb-tx")
    html = pg.evaluate("document.querySelector('#deck-stage .lb-tx p')"
                       ".innerHTML")
    assert "<b>four</b>" in html and "<i>five</i>" in html, html


def test_a_typed_box_begins_a_checklist(app):
    rec = logbook("Diary", 1, 1)
    rec["flow"] = {"html": "<p>To do</p>", "text": "To do"}
    pg = _diary(app, rec)
    _put(pg, "To do")
    _keys(pg, "End", "Enter")
    for words in ("[] milk", "bread"):
        pg.keyboard.type(words)
        _keys(pg, "Enter")
    # Enter on a line that is only a box ends it; Markdown's own way is one
    # of a checklist's lines too, and not of a list with a box in it
    _keys(pg, "Enter")
    pg.keyboard.type("- [x] tea")
    lines = """() => [...document.querySelectorAll('#deck-stage .lb-tx p')]
      .map(p=>[p.textContent.replace(/\\u00a0/g,' ').trim(),
        p.getAttribute('data-list')])"""
    assert pg.evaluate(lines) == [
        ["To do", None], ["\u2610 milk", None], ["\u2610 bread", None],
        ["\u2611 tea", None]]
    # one undo is what was typed, as for "- "
    _keys(pg, "Enter", "Enter")
    pg.keyboard.type("[] ")
    assert pg.evaluate(lines)[-1] == ["\u2610", None]
    _keys(pg, "Control+z")
    assert pg.evaluate(lines)[-1] == ["[]", None]


def test_a_checklist_keeps_up_with_quick_keys(app):
    """On a busy machine the next key comes before a timer does: the new
    line has its box by then, so the words go after it and a second Enter
    ends the list."""
    rec = logbook("Diary", 1, 1)
    rec["flow"] = {"html": "<p>To do</p><p>\u2610 milk</p>",
                   "text": "To do\n\u2610 milk"}
    pg = _diary(app, rec)
    _put(pg, "\u2610 milk", 3)
    _keys(pg, "End")
    pg.evaluate("""() => {const st=window.setTimeout.bind(window);
      window.setTimeout=(f,ms,...a)=>st(f,Math.max(+ms||0,150),...a);}""")
    pg.keyboard.press("Enter")
    pg.keyboard.type("bread")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("That is all.")
    pg.wait_for_timeout(600)
    assert pg.evaluate(
        "[...document.querySelectorAll('#deck-stage .lb-tx p')]"
        ".map(p=>p.textContent.replace(/\\u00a0/g,' '))") == [
        "To do", "\u2610 milk", "\u2610 bread", "That is all."]


def test_find_starts_where_the_reader_is_and_types_nothing(app):
    pg = _diary(app)
    was = pg.evaluate(TEXT)
    _put(pg, "Line 20.", 4)
    _keys(pg, "Control+f")
    pg.wait_for_timeout(400)
    pg.keyboard.type("record")
    pg.wait_for_timeout(600)
    _keys(pg, "Enter")
    pg.wait_for_timeout(300)
    at = pg.evaluate("""() => {const h=CSS.highlights.get('jv-find');
      if(!h) return null;
      const r=[...h][0];return [r.toString().toLowerCase(),+/Line (\\d+)/.exec(
        r.startContainer.parentElement.closest('p').textContent)[1]];}""")
    assert at and at[0] == "record" and at[1] >= 20, at
    assert pg.evaluate(TEXT) == was, "the words looked for were typed"


def test_the_headings_follow_the_scroll(app):
    pg = _diary(app)
    pg.evaluate("""() => {const b=[...document.querySelectorAll(
      '.pane-tab,.anim-tab,button')].find(b=>
      /^Headings/.test(b.textContent.trim())&&b.getClientRects().length);
      if(b) b.click();}""")
    pg.wait_for_timeout(500)
    here = """() => [...document.querySelectorAll('#lb-nav .lb-nav-i.here')]
      .map(b=>b.textContent.trim())"""
    seen = []
    for y in (0, 2200, 4600):
        scroll(pg, "#deck-stage", y)
        seen.append(pg.evaluate(here))
    assert all(len(x) == 1 for x in seen), seen
    assert len({x[0] for x in seen}) == 3, seen
