"""Dates by keys, code in a note, Markdown brought in, and lists, in a browser.

The keys stay on a note moved by Alt and an arrow, on the button that changed
the month and on a note of the graph; a bar that is not moved opens its note;
code keeps its brackets and its # signs; a Markdown file brings its pictures
and its code; a row of a checklist keeps the rows under it; Ctrl+Z takes a
note off the slide it was put on.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

from test_interactive_guides_in_a_browser import (  # noqa: F401
    _open,
    _side,
    chromium,
    site,
)
from test_small_windows_and_lost_presses_in_a_browser import _press

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# a red dot: 1 by 1, as Save as Markdown writes a picture
DOT = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAA"
       "DUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
MD = ("# Script\n\nRun this:\n\n```python\ndef f(x):\n    # a comment\n"
      "    return x  #todo\n```\n\n![the dot](" + DOT + ")\n")
FOCUS = ("()=>{const e=document.activeElement;return [e.dataset.id||'',"
         "[...e.classList].filter(c=>/^jn-/.test(c)).pop()||''];}")
MONTH = "()=>document.querySelector('.jn-dt-month').textContent"
OPEN = ("()=>(document.querySelector('.jn-modal .jn-ed')||{dataset:{}})"
        ".dataset.note||''")
ITEMS = ("p=>SemApp.notesOf(p)[0].items.map(i=>(i.l?'>':'')+(i.c?'x ':'')"
         "+i.t)")


def _page(page, notes: str) -> str:
    """A new notes page holding `notes` (a list, written in JavaScript that
    may call day(n), the day n days from today); its name."""
    _side(page, "notes")
    page.evaluate("()=>document.getElementById('welcome-newnotes').click()")
    page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
    name = page.evaluate("()=>document.getElementById('ask-in').value")
    page.keyboard.press("Enter")
    page.wait_for_selector("#deck-notes .jn-take-in", timeout=20000)
    page.wait_for_timeout(600)
    page.evaluate("""p=>{const day=n=>{const d=new Date();d.setHours(12);
      d.setDate(d.getDate()+n);return [d.getFullYear(),d.getMonth()+1,
      d.getDate()].map(x=>String(x).padStart(2,'0')).join('-');};
      window.__day=day;
      const l=""" + notes + """;
      SemApp.notesDo(p,l.reverse().map(n=>({k:'put',note:n})));}""", name)
    page.wait_for_selector("#deck-notes .jn-card", timeout=9000)
    page.wait_for_timeout(300)
    return name


def _dates(page, mode: str) -> None:
    page.evaluate("()=>document.getElementById('jn-vw-dates').click()")
    page.wait_for_selector(".jn-dt-mode", timeout=9000)
    page.evaluate("m=>document.querySelector('.jn-dt-mode[data-mode='+m+']')"
                  ".click()", mode)
    page.wait_for_timeout(500)


def _rows(page) -> dict:
    """Where each row of the open checklist, its tick and its × are."""
    return page.evaluate("""()=>Object.fromEntries([...document
      .querySelectorAll('.jn-ed .jn-it')].map(e=>{const at=s=>{
        const q=e.querySelector(s);if(!q) return null;
        const r=q.getBoundingClientRect();
        return [r.x+r.width/2,r.y+r.height/2];};
      return [e.querySelector('.jn-it-t').innerText.trim(),
        {grip:at('.jn-it-grip'),tick:at('.jn-ck'),gone:at('.jn-x'),
         text:at('.jn-it-t')}];}))""")


def test_a_note_moved_by_keys_keeps_the_keys(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'a',title:'Alpha',due:day(0)}]")
        _dates(page, "month")
        page.evaluate("()=>{const c=document.querySelector("
                      "'.jn-dt-chip[data-id=a]');c.focus();}")
        # as fast as a held key: each press reaches the note, and none the
        # browser, whose Back is Alt and Left
        for _ in range(4):
            page.keyboard.press("Alt+ArrowRight")
        for _ in range(6):
            page.keyboard.press("Alt+ArrowLeft")
        page.wait_for_timeout(400)
        got = page.evaluate("p=>[SemApp.notesOf(p)[0].due,window.__day(-2)]",
                            name)
        assert got[0] == got[1]
        assert page.evaluate(FOCUS)[0] == "a"
        assert errors == []
    finally:
        ctx.close()


def test_the_month_buttons_keep_the_keys(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _page(page, "[{id:'a',title:'Alpha',due:day(0)}]")
        _dates(page, "month")
        now = page.evaluate(MONTH)
        page.evaluate("()=>document.querySelector('.jn-dt-prev').focus()")
        seen = [now]
        for _ in range(2):
            page.keyboard.press("Enter")
            page.wait_for_timeout(300)
            seen.append(page.evaluate(MONTH))
            assert page.evaluate(FOCUS)[1] == "jn-dt-prev"
        assert len(set(seen)) == 3
        # Today is no month chosen: another month, it opens on that one
        page.evaluate("()=>document.querySelector('.jn-dt-today').click()")
        page.wait_for_timeout(300)
        assert page.evaluate(MONTH) == now
        assert not page.evaluate(
            "()=>localStorage.getItem('junoview:notes-dates-month')")
        # the calendar's two, and a day to go to in the month before
        page.evaluate("()=>document.getElementById('jn-cal').click()")
        page.wait_for_selector(".jn-cal-prev", timeout=9000)
        page.evaluate("()=>document.querySelector('.jn-cal-prev').focus()")
        for _ in range(2):
            page.keyboard.press("Enter")
            page.wait_for_timeout(300)
            assert page.evaluate(FOCUS)[1] == "jn-cal-prev"
        assert page.evaluate("()=>[...document.querySelectorAll('.jn-cal-d')]"
                             ".filter(d=>d.tabIndex===0).length") == 1
        assert errors == []
    finally:
        ctx.close()


def test_a_bar_that_is_not_moved_opens_its_note(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _page(page, "[{id:'a',title:'Alpha',due:day(3)},"
                    "{id:'b',title:'Beta',text:'x'}]")
        _dates(page, "timeline")
        page.evaluate("""()=>{const s=document.querySelector(
          'select.jn-dt-by,.jn-dt-by select');s.value='made';
          s.dispatchEvent(new Event('change',{bubbles:true}));}""")
        page.wait_for_timeout(500)
        assert "Drag" not in page.evaluate(
            "()=>{const b=document.querySelector('.jn-dt-bar[data-id=b]');"
            "return b.title||b.dataset.tip||'';}")
        # its day is today, and the line of today is over the bar
        _press(page, ".jn-dt-bar[data-id=b]")
        assert page.evaluate(OPEN) == "b"
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("()=>document.querySelector('.jn-dt-bar[data-id=a]')"
                      ".focus()")
        page.keyboard.press("Space")
        page.wait_for_timeout(400)
        assert page.evaluate(OPEN) == "a"
        assert errors == []
    finally:
        ctx.close()


def test_the_graph_keeps_the_note_the_keys_are_on(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'a',title:'Alpha'},{id:'b',title:'Beta'}]")
        page.evaluate("()=>document.getElementById('jn-vw-graph').click()")
        page.wait_for_function("()=>!!SemApp.notesGraph()", timeout=9000)
        page.wait_for_timeout(500)
        page.evaluate("()=>document.querySelector('#deck-notes canvas')"
                      ".focus()")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("()=>SemApp.notesGraph().key") == 0
        # a note comes in before it, and the graph is drawn again
        page.evaluate("p=>SemApp.notesDo(p,[{k:'put',note:{id:'z',"
                      "title:'Zed'}}])", name)
        page.wait_for_function("()=>SemApp.notesGraph().nodes===3",
                               timeout=9000)
        page.wait_for_timeout(300)
        assert page.evaluate("()=>SemApp.notesGraph().key") == 1
        page.keyboard.press("Enter")
        page.wait_for_timeout(400)
        assert page.evaluate(OPEN) == "a"
        assert errors == []
    finally:
        ctx.close()


def test_code_in_a_note_is_only_code(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'a',title:'Report',html:'<p>x</p>"
                           "<p data-st=\"pre\">y = 1</p>',text:'x\\ny = 1'}]")
        page.evaluate("()=>document.querySelector('#deck-notes .jn-card')"
                      ".click()")
        page.wait_for_selector(".jn-ed-body [data-st=pre]", timeout=9000)
        page.evaluate("""()=>{const b=document.querySelector('.jn-ed-body'),
          p=b.querySelector('[data-st=pre]');b.focus();
          const s=getSelection();s.selectAllChildren(p);s.collapseToEnd();}""")
        page.keyboard.type("; a = [[1, 2]] #todo ")
        page.wait_for_timeout(700)
        for _ in range(2):
            page.keyboard.press("Escape")
            page.wait_for_timeout(400)
        got = page.evaluate("p=>SemApp.notesOf(p)", name)
        assert [n["title"] for n in got] == ["Report"]
        assert "y = 1; a = [[1, 2]] #todo" in got[0]["text"]
        assert "data-jn" not in got[0]["html"]
        assert "labels" not in got[0]
        assert errors == []
    finally:
        ctx.close()


def test_markdown_brings_its_picture_and_its_code(
        chromium, site, tmp_path):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'a',title:'Old plan',bin:Date.now()},"
                           "{id:'k',title:'Kept'}]")
        (tmp_path / "script.md").write_text(MD, encoding="utf-8")
        (tmp_path / "other.md").write_text(
            "see [[Script]], [[Old plan]]\n", encoding="utf-8")
        with page.expect_file_chooser() as fc:
            page.evaluate("()=>document.getElementById('jn-imp-text').click()")
        fc.value.set_files([str(tmp_path / f)
                            for f in ("script.md", "other.md")])
        page.wait_for_timeout(1500)
        got = {n["title"]: n for n in page.evaluate(
            "p=>SemApp.notesOf(p)", name)}
        s = got["Script"]
        assert [p["alt"] for p in s["pics"]] == ["the dot"]
        assert "base64" not in s["text"] and "```" not in s["text"]
        assert ('<p data-st="pre" data-cb="python,,">    # a comment</p>'
                in s["html"])
        assert "labels" not in s
        # a link to the note brought in with it, none to one in the bin
        o = got["other"]
        assert o["text"] == "see Script, [[Old plan]]"
        assert o["html"].count("data-jn") == 1
        assert errors == []
    finally:
        ctx.close()


def test_rows_under_a_row_stay_under_it(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'l',title:'List',items:[['Milk'],['Bread'],"
                           "['Apples',1],['Red',1],['Pears']].map((x,i)=>({"
                           "id:'i'+i,t:x[0],l:x[1]||0}))}]")
        page.evaluate("()=>document.querySelector('#deck-notes .jn-card')"
                      ".click()")
        page.wait_for_selector(".jn-modal .jn-it-grip", timeout=9000)
        page.wait_for_timeout(300)

        def drag(a, b, dy):
            r = _rows(page)
            x, y = r[a]["grip"]
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + 3, y + 6, steps=3)
            page.mouse.move(x, r[b]["grip"][1] + dy, steps=8)
            page.mouse.up()
            page.wait_for_timeout(500)

        # let go among the rows under Bread, it is one of them
        drag("Pears", "Red", -10)
        assert page.evaluate(ITEMS, name) == [
            "Milk", "Bread", ">Apples", ">Pears", ">Red"]
        # and Ctrl+Z reaches the list
        page.keyboard.press("Control+z")
        page.wait_for_timeout(400)
        assert page.evaluate(ITEMS, name) == [
            "Milk", "Bread", ">Apples", ">Red", "Pears"]
        # Enter after Bread begins the first of the rows under it
        page.mouse.click(*_rows(page)["Bread"]["text"])
        page.keyboard.press("End")
        page.keyboard.press("Enter")
        page.keyboard.type("Butter")
        page.wait_for_timeout(700)
        assert page.evaluate(ITEMS, name) == [
            "Milk", "Bread", ">Butter", ">Apples", ">Red", "Pears"]
        # Bread gone, they are under no other row
        page.mouse.click(*_rows(page)["Bread"]["gone"])
        page.wait_for_timeout(500)
        assert page.evaluate(ITEMS, name) == [
            "Milk", "Butter", "Apples", "Red", "Pears"]
        assert errors == []
    finally:
        ctx.close()


def test_a_note_put_on_a_slide_is_taken_off_by_undo(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        name = _page(page, "[{id:'a',title:'Budget',text:'numbers'}]")
        page.evaluate("()=>document.getElementById('jn-vw-list').click()")
        page.evaluate("p=>SemApp.deckChoose(p)", "")
        _side(page, "pres")
        page.evaluate("()=>document.getElementById('welcome-new').click()")
        page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
        page.keyboard.press("Enter")
        page.wait_for_selector(".annot-layer", timeout=20000)
        page.wait_for_timeout(900)
        page.evaluate("()=>SemApp.notesPane(true)")
        page.wait_for_selector("#jnpane .jn-use button", timeout=9000)
        page.wait_for_timeout(400)
        n = "()=>document.querySelectorAll('.annot-layer .an-item').length"
        was = page.evaluate(n)
        _press(page, "#jnpane .jn-use button", wait=700)
        assert page.evaluate(n) == was + 1
        page.keyboard.press("Control+z")
        page.wait_for_timeout(500)
        assert page.evaluate(n) == was
        assert page.evaluate("p=>SemApp.notesOf(p).length", name) == 1
        assert errors == []
    finally:
        ctx.close()
