"""A notes page's Home, a note's own fields, collapsing, and the board.

- With no note open, Home is New, Select (Select all, Collapse) and Filter
  (Label, Type, With, Colour, Clear), card management only: no Font, Styles,
  Paragraph or Clipboard. The selected notes' Pin, Colour, Labels and the
  rest are the bar over them on the page, and Filter makes way while notes
  are selected. A note open is its text; its own Pin, Colour, Labels, Date
  and Type are buttons along its foot.
- Collapse keeps a note to its heading on the board, and back.
- Insert's Field gives a note a field of its own, kept with what it says,
  and shown on its card.
- Board: a task dragged to Done is done, Alt+Right moves one a column,
  Ctrl+Z undoes it, New on a column begins a note in it, and with Priority
  as the rows, Alt+Up moves a task a row up.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, launch, notes_filter, notes_show, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE, _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TEXT = ("rbn-clip", "rbn-lbstyles", "rbn-fontgrp", "rbn-paragrp")
NOTES = ("rbn-jnfilt", "rbn-jnorder", "rbn-jnview", "rbn-jnsearch")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


SHOWN = """(()=>[...document.querySelectorAll('#edit-tools .rbn-grp')]
  .filter(x=>x.offsetParent).map(x=>(x.className.match(/rbn-[a-z]+/g)||[])
  .filter(c=>!/^rbn-(grp|folded|foldfirst|kindff|static)$/.test(c))[0]))()"""
# greyed
OFF = """(()=>Object.fromEntries([...document.querySelectorAll(
  '.rbn-jnpick button,.rbn-jnfilt button,.rbn-jnorder button')]
  .map(b=>[b.id,b.disabled])))()"""
# the buttons of a group that show
BTNS = """g => [...document.querySelectorAll('#edit-tools .'+g+' button')]
  .filter(b=>b.offsetParent).map(b=>b.id)"""


def _tab(pg, t):
    pg.evaluate("t => document.querySelector('#rbn-tabs .rbn-tab[data-tab='"
                "+JSON.stringify(t)+']').click()", t)
    time.sleep(.35)


def _press(pg, sel):
    pg.evaluate("s => document.querySelector(s).click()", sel)
    time.sleep(.5)


def _clear(pg):
    """the row over the notes has its Clear, there while they are filtered"""
    return pg.evaluate("!!(document.getElementById('jn-f-clear')||{})"
                       ".offsetParent")


def _notes(pg):
    return {n["id"]: n for n in pg.evaluate(f"SemApp.notesOf('{PAGE}')")}


def _cols(pg):
    return pg.evaluate("""[...document.querySelectorAll('#deck-notes .jn-kb-col')]
      .map(k=>[k.dataset.v,[...k.querySelectorAll('.jn-card')].map(c=>c.dataset.id)])""")


def test_home_is_the_notes_with_no_note_open(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    _tab(pg, "home")
    shown = pg.evaluate(SHOWN)
    assert "rbn-jnnew" in shown and all(g in shown for g in NOTES), shown
    assert not any(g in shown for g in TEXT), shown
    # nothing selected: no greyed Pin, Colour, Labels, Copy or Delete (the
    # selected notes' are the bar over them), and no filter is on to clear
    assert "rbn-jncards" not in shown, shown
    off = pg.evaluate(OFF)
    assert not off["jn-c-all"] and not off["jn-c-fold"]
    # (Clear is not there at all with nothing to clear)
    assert not _clear(pg)
    for gone in ("jn-c-col", "jn-c-arch", "jn-c-copy", "jn-c-del"):
        assert not pg.evaluate(f"!!document.getElementById('{gone}')"), gone
    # New's are a + and a word, as every New is
    assert pg.evaluate("[...document.querySelectorAll('.rbn-jnnew button')]"
                       ".map(b=>b.querySelector('svg').innerHTML)"
                       ".every((s,i,a)=>s===a[0])")
    # a note selected: its Pin, Colour, Labels... on the ribbon, in the
    # Selected group, once -- Filter's Label, Type and Colour make way, and
    # no bar over the notes says them again
    _press(pg, "#deck-notes .jn-card .jn-tick")
    shown = pg.evaluate(SHOWN)
    assert "rbn-jnsel" in shown and "rbn-jnfilt" not in shown, shown
    assert "rbn-jncards" not in shown, shown
    assert pg.evaluate("document.getElementById('jn-sel-lab').textContent"
                       ) == "1 selected"
    bar = pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                      ".map(b=>b.textContent.trim())")
    assert "Colour ▾" in bar and "Labels ▾" in bar and bar[-1] == "Unselect 1", bar
    assert pg.evaluate("document.querySelector('#deck-notes .jn-selbar')"
                       ".hidden")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert "rbn-jnfilt" in pg.evaluate(SHOWN)
    # a note being taken: its words' groups, not New or Filter; This note's
    # Pin, Colour, Labels, Date and Type are along the note's foot, and in
    # no group of the ribbon
    _press(pg, "#jn-new-note")
    pg.wait_for_function("document.getElementById('deck').classList"
                         ".contains('jn-oncard')", timeout=5000)
    time.sleep(.4)
    shown = pg.evaluate(SHOWN)
    assert "rbn-lbstyles" in shown and "rbn-fontgrp" in shown, shown
    assert "rbn-jnfilt" not in shown and "rbn-jnnew" not in shown, shown
    assert not pg.evaluate("!!document.querySelector('.rbn-jncards')")
    foot = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-take "
                       ".jn-ed-acts .jn-btn')].filter(b=>b.offsetParent)"
                       ".map(b=>b.textContent.trim())")
    assert foot[:9] == ["Add ▾", "This note ◂", "Pin", "Colour ▾", "Labels ▾",
                        "Reminder ▾", "Type ▾", "Collapse", "Other names"], foot
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.getElementById('deck').classList"
                         ".contains('jn-oncard')", timeout=5000)
    time.sleep(.4)
    shown = pg.evaluate(SHOWN)
    assert all(g in shown for g in NOTES) and not any(g in shown for g in TEXT)
    assert not errors, errors
    ctx.close()


def test_this_note_and_how_to_select(browser, site, tmp_path):
    """The pin, labels and dates must be reachable: with a note open, the
    Pin, Labels, Date and Type along its foot act on it; with notes selected,
    the bar over them pins them, not the ribbon."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    _tab(pg, "home")
    first = pg.evaluate("document.querySelector('#deck-notes .jn-card').dataset.id")
    was = bool(_notes(pg)[first].get("pin"))
    _press(pg, f"#deck-notes .jn-card[data-id='{first}'] .jn-tick")
    pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                ".find(b=>/^(Un)?[Pp]in$/.test(b.textContent.trim())).click()")
    time.sleep(.5)
    assert bool(_notes(pg)[first].get("pin")) != was
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # a note taken: pinned, dated, labelled and typed from its foot
    _press(pg, "#jn-new-note")
    pg.keyboard.type("Buy milk")
    # (no pause: the type is chosen before the words are kept, as a fast
    # hand does; they are not lost to the type's template)
    take = "#deck-notes .jn-take .jn-ed-acts "
    _press(pg, take + ".jn-o-pin")
    assert pg.evaluate("s => document.querySelector(s)"
                       ".getAttribute('aria-pressed')",
                       take + ".jn-o-pin") == "true"
    _press(pg, take + ".jn-o-due")
    pg.evaluate("[...document.querySelectorAll('.jn-due button')]"
                ".find(b=>/Tomorrow/.test(b.textContent)).click()")
    time.sleep(.4)
    assert pg.evaluate("s => document.querySelector(s)"
                       ".getAttribute('aria-pressed')",
                       take + ".jn-o-due") == "true"
    _press(pg, take + ".jn-o-labels")
    pg.fill(".jn-labels .jn-lab-q", "Errands")
    pg.keyboard.press("Enter")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    pg.evaluate("document.querySelector('#deck-notes .jn-take .jn-ed-body')"
                ".focus()")
    pg.keyboard.type(" today")
    pg.evaluate("s => document.querySelector(s).click()", take + ".jn-o-type")
    time.sleep(.1)
    pg.evaluate("[...document.querySelectorAll('.jn-typemenu button')]"
                ".find(b=>b.textContent.trim()==='Task').click()")
    time.sleep(.4)
    pg.evaluate("document.querySelector('#deck-notes .jn-take .jn-close')"
                ".click()")
    time.sleep(1)
    kept = [n for n in _notes(pg).values()
            if "Buy milk" in (n.get("text") or "")]
    assert "today" in kept[0]["text"], kept
    assert len(kept) == 1, kept
    n = kept[0]
    assert n.get("pin") == 1 and n.get("due", "").endswith("T09:00"), n
    assert n.get("labels") == ["Errands"] and n.get("type") == "task", n
    assert not errors, errors
    ctx.close()


def test_notes_selected_collapsed_and_filtered(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    _tab(pg, "home")
    first = pg.evaluate("document.querySelector('#deck-notes .jn-card').dataset.id")
    _press(pg, f"#deck-notes .jn-card[data-id='{first}'] .jn-tick")
    off = pg.evaluate(OFF)
    assert not off["jn-c-all"] and not off["jn-c-fold"], off
    # Collapse: the selected note's heading only, kept on the note
    _press(pg, "#jn-c-fold")
    assert _notes(pg)[first].get("fold") == 1
    card = f"#deck-notes .jn-card[data-id='{first}']"
    assert pg.evaluate(f"""(()=>{{const c=document.querySelector("{card}");
      return c.classList.contains('is-fold')
        &&!c.querySelector('.jn-body,.jn-cl,.jn-pics')
        &&c.querySelectorAll('.jn-title').length===1}})()""")
    assert pg.evaluate("document.getElementById('jn-c-fold')"
                       ".getAttribute('aria-pressed')") == "true"
    # pressed again, the whole note
    _press(pg, "#jn-c-fold")
    assert "fold" not in _notes(pg)[first]
    # Pin, in the ribbon's Selected group, acts on the selection
    was = bool(_notes(pg)[first].get("pin"))
    pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                ".find(b=>/^(Un)?[Pp]in$/.test(b.textContent.trim())).click()")
    time.sleep(.5)
    assert bool(_notes(pg)[first].get("pin")) != was
    # Select all, and again none
    _press(pg, "#jn-c-all")
    n = pg.evaluate("document.querySelectorAll('#deck-notes .jn-card').length")
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card.is-sel')"
                       ".length") == n
    _press(pg, "#jn-c-all")
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card.is-sel')"
                       ".length") == 0
    # with none selected, Collapse is every note shown's
    _press(pg, "#jn-c-fold")
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card:not(.is-fold)')"
                       ".length") == 0
    _press(pg, "#jn-c-fold")
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card.is-fold')"
                       ".length") == 0
    # Filter: Colour, No colour; the search's chips say so; Clear
    _press(pg, "#jn-f-col")
    pg.evaluate("[...document.querySelectorAll('.jn-filtmenu button')]"
                ".find(b=>b.textContent.trim()==='No colour').click()")
    time.sleep(.5)
    assert pg.evaluate("document.getElementById('jn-f-col')"
                       ".getAttribute('aria-pressed')") == "true"
    assert _clear(pg)
    assert not pg.evaluate("document.querySelector('#deck-notes .jn-filt').hidden")
    _press(pg, "#jn-f-clear")
    assert not _clear(pg)
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card').length") == n
    assert not errors, errors
    ctx.close()


def test_a_field_of_a_notes_own(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    _tab(pg, "images")
    _press(pg, "#jn-ins-field")
    pg.wait_for_function("!!document.querySelector('.jn-fieldask')", timeout=5000)
    pg.keyboard.type("Mood")
    pg.evaluate("(()=>{const s=document.querySelector('.jn-fa-kind');"
                "s.value='choice';s.dispatchEvent(new Event('change'));"
                "document.querySelector('.jn-fa-opts').value='Good, Bad';})()")
    _press(pg, ".jn-fa-add")
    # the field, under the note's title, takes the keys
    time.sleep(.3)
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-take "
                       ".jn-prop-n')].map(x=>x.textContent)") == ["Mood"]
    assert pg.evaluate("document.activeElement.closest('.jn-prop-v')!==null")
    pg.evaluate("(()=>{const s=document.querySelector('#deck-notes .jn-take "
                ".jn-prop-v select');s.value='Good';"
                "s.dispatchEvent(new Event('change'));})()")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(1)
    kept = [n for n in _notes(pg).values() if n.get("fields")]
    assert len(kept) == 1, kept
    f = kept[0]["fields"][0]
    assert (f["name"], f["k"], f["opts"]) == ("Mood", "choice", ["Good", "Bad"])
    assert kept[0]["props"] == {f["id"]: "Good"}
    card = pg.evaluate("id=>document.querySelector('#deck-notes .jn-card[data-id='"
                       "+JSON.stringify(id)+']').textContent", kept[0]["id"])
    assert "Mood" in card and "Good" in card and "Empty note" not in card
    assert not errors, errors
    ctx.close()


def test_the_board(browser, site, tmp_path):
    # (wide enough for the four columns of a task's Status side by side)
    ctx, pg, errors = _page(browser, site, tmp_path, w=1700)
    _files(pg, False)
    pg.evaluate("""p=>SemApp.notesDo(p,['To do','To do','In progress','Done']
      .map((s,i)=>({k:'put',note:{id:'t'+i,title:'Task '+i,text:'',type:'task',
        props:{status:s},made:1,at:1}})))""", PAGE)
    time.sleep(.5)
    _press(pg, "#jn-views [data-view=board]")
    assert pg.evaluate("document.querySelector('.jn-kb-by').value") == "f:task:status"
    cols = dict(_cols(pg))
    assert sorted(cols["To do"]) == ["t0", "t1"] and cols["Done"] == ["t3"]
    # dragged to Done
    r = pg.evaluate("""(()=>{const c=document
        .querySelector('#deck-notes .jn-card[data-id=t0]').getBoundingClientRect();
      const k=[...document.querySelectorAll('#deck-notes .jn-kb-col')]
        .find(k=>k.dataset.v==='Done');
      const d=k.getBoundingClientRect();
      return [c.left+40,c.top+16,d.left+50,d.bottom-24];})()""")
    pg.mouse.move(r[0], r[1])
    pg.mouse.down()
    for i in range(1, 13):
        pg.mouse.move(r[0] + (r[2] - r[0]) * i / 12, r[1] + (r[3] - r[1]) * i / 12)
        time.sleep(.03)
    pg.mouse.up()
    time.sleep(.6)
    assert _notes(pg)["t0"]["props"]["status"] == "Done"
    assert "t0" in dict(_cols(pg))["Done"]
    # Alt+Right: a column along
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=t1]').focus()")
    pg.keyboard.press("Alt+ArrowRight")
    time.sleep(.6)
    assert _notes(pg)["t1"]["props"]["status"] == "In progress"
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert _notes(pg)["t1"]["props"]["status"] == "To do"
    # New in Done: a task, done
    pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-kb-head')]"
                ".find(k=>k.dataset.v==='Done').querySelector('.jn-kb-new').click()")
    time.sleep(.8)
    pg.keyboard.type("Shipped it")
    pg.keyboard.press("Escape")
    time.sleep(1)
    new = [n for n in _notes(pg).values()
           if "Shipped it" in (n.get("text") or "") + (n.get("title") or "")]
    assert len(new) == 1 and new[0]["type"] == "task"
    assert new[0]["props"] == {"status": "Done"}
    # Rows: Priority, as swimlanes; a note dropped in a row takes its value
    pg.evaluate("(()=>{const s=document.querySelector('.jn-kb-rows');"
                "s.value='priority';s.dispatchEvent(new Event('change'));})()")
    time.sleep(.5)
    lanes = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-kb-lane')]"
                        ".map(l=>l.dataset.r)")
    assert lanes == ["Low", "Medium", "High", "Urgent", ""], lanes
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=t2]').focus()")
    pg.keyboard.press("Alt+ArrowUp")
    time.sleep(.6)
    assert _notes(pg)["t2"]["props"] == {"status": "In progress",
                                         "priority": "Urgent"}
    pg.evaluate("(()=>{const s=document.querySelector('.jn-kb-rows');"
                "s.value='';s.dispatchEvent(new Event('change'));})()")
    time.sleep(.4)
    # Columns: Colour
    pg.evaluate("(()=>{const s=document.querySelector('.jn-kb-by');s.value='color';"
                "s.dispatchEvent(new Event('change'));})()")
    time.sleep(.5)
    assert _cols(pg)[0][0] == ""
    assert not errors, errors
    ctx.close()


def _menu(pg, col, words):
    """A column's head menu, and the row of it with these words."""
    pg.evaluate("v => [...document.querySelectorAll('#deck-notes .jn-kb-head')]"
                ".find(h=>h.dataset.v===v).querySelector('.jn-kb-hb').click()", col)
    pg.wait_for_function("!!document.querySelector('.jn-kbmenu')", timeout=5000)
    time.sleep(.2)
    pg.evaluate("w => [...document.querySelectorAll('.jn-kbmenu button')]"
                ".find(b=>b.textContent.trim().startsWith(w)).click()", words)
    time.sleep(.5)


def _head(pg, col):
    return pg.evaluate("""v => {const h=[...document.querySelectorAll(
      '#deck-notes .jn-kb-head')].find(h=>h.dataset.v===v);
      return {n:h.querySelector('.jn-sec-n').textContent,
        over:h.classList.contains('is-over'),fold:h.classList.contains('is-fold')};}""",
                       col)


def test_a_columns_own(browser, site, tmp_path):
    """A column's head menu: a limit (its head "2 of 1" and marked, one
    Ctrl+Z step), its own order, folded and unfolded, and the notes not
    changed for two weeks put away under a line that shows them."""
    ctx, pg, errors = _page(browser, site, tmp_path, w=1700)
    _files(pg, False)
    pg.evaluate("""p=>{const old=Date.now()-20*86400000;
      SemApp.notesDo(p,[['Zeta','To do',1],['Alpha','To do',1],
        ['Mid','In progress',1],['Long gone','Done',old],
        ['Just done','Done',Date.now()]]
      .map((s,i)=>({k:'put',note:{id:'t'+i,title:s[0],text:'',type:'task',
        props:{status:s[1]},made:1,at:s[2]}})));}""", PAGE)
    time.sleep(.5)
    _press(pg, "#jn-views [data-view=board]")
    # a limit of 1 on In progress, and a second task moved in: over it
    _menu(pg, "In progress", "Set a limit")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    pg.fill("#ask-in", "1")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(.6)
    assert _head(pg, "In progress") == {"n": "1 of 1", "over": False, "fold": False}
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=t0]').focus()")
    pg.keyboard.press("Alt+ArrowRight")
    time.sleep(.6)
    assert _head(pg, "In progress") == {"n": "2 of 1", "over": True, "fold": False}
    # Ctrl+Z: the move, then the limit
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert _head(pg, "In progress")["n"] == "1 of 1"
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert _head(pg, "In progress")["n"] == "1"
    # To do in its own order: by title (Alpha, Zeta), and back to My order
    # (a note put in last is first)
    mine = dict(_cols(pg))["To do"]
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'order',ids:['t0','t1']}])", PAGE)
    time.sleep(.4)
    assert dict(_cols(pg))["To do"] == ["t0", "t1"] != mine
    _menu(pg, "To do", "Title, A to Z")
    assert dict(_cols(pg))["To do"] == ["t1", "t0"]
    _menu(pg, "To do", "Custom order")
    assert dict(_cols(pg))["To do"] == ["t0", "t1"]
    # Done: the old one put away, and shown again from its line
    _menu(pg, "Done", "Put away notes not changed")
    assert dict(_cols(pg))["Done"] == ["t4"]
    line = "[...document.querySelectorAll('#deck-notes .jn-kb-col')].find(k=>"\
        "k.dataset.v==='Done').querySelector('.jn-kb-old')"
    assert pg.evaluate(line + ".textContent.trim()") == "1 not changed for two weeks"
    pg.evaluate(line + ".click()")
    time.sleep(.5)
    assert sorted(dict(_cols(pg))["Done"]) == ["t3", "t4"]
    # Done folded to its name, and a press on it unfolds it
    _menu(pg, "Done", "Collapse the column")
    assert _head(pg, "Done")["fold"] and dict(_cols(pg))["Done"] == []
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-kb-head')]"
                       ".find(h=>h.dataset.v==='Done').getBoundingClientRect()"
                       ".width") < 60
    pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-kb-head')]"
                ".find(h=>h.dataset.v==='Done').querySelector('.jn-kb-hb').click()")
    time.sleep(.5)
    assert not _head(pg, "Done")["fold"]
    pg.screenshot(path=str(tmp_path / "board-columns.png"))
    assert not errors, errors
    ctx.close()


def test_an_empty_page_imports_and_says_where_imports_went(browser, site,
                                                          tmp_path):
    """A page with no notes keeps its imports on the ribbon (Home >
    Import), not on the page under the note being written; and the toast
    after an import says how many of the notes went to Archive and to Bin,
    as Keep had them."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}])", PAGE)
    time.sleep(.6)
    doors = "[...document.querySelectorAll('#deck-notes .jn-empty-in button')]" \
        ".map(b=>b.textContent.trim())"
    assert pg.evaluate(doors) == []
    assert pg.evaluate("[...document.querySelectorAll('.rbn-jnimport button')]"
                       ".map(b=>b.textContent.trim())") == [
                           "Google Keep", "Text files"]
    keep = [{"title": "Kept", "textContent": "a"},
            {"title": "Put away", "textContent": "b", "isArchived": True},
            {"title": "Thrown", "textContent": "c", "isTrashed": True}]
    n = pg.evaluate("""async ([p,ks])=>await SemApp.notesImport(ks.map((k,i)=>
      new File([JSON.stringify(k)],'n'+i+'.json',{type:'application/json'})),p)""",
                    [PAGE, keep])
    assert n == 3
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('deck-toast').textContent") == \
        "3 notes imported, 1 in Archive and 1 in Bin"
    # with a note on the page, no imports in the way
    assert pg.evaluate(doors) == []
    assert not errors, errors
    ctx.close()


# every animate() a note's card is given, by note: the properties of its
# keyframes (recorded as called, so a busy machine's late frame is not
# missed, nor an animation over before it is looked at)
REC = """(()=>{window.__jnAn={};const a=Element.prototype.animate;
  Element.prototype.animate=function(k,o){
    if(this.classList&&this.classList.contains('jn-card')){
      const l=window.__jnAn[this.dataset.id]=window.__jnAn[this.dataset.id]||[];
      (Array.isArray(k)?k:[k]).forEach(f=>Object.keys(f).forEach(x=>{
        if((x==='opacity'||x==='transform')&&l.indexOf(x)<0) l.push(x);}));}
    return a.call(this,k,o);};})()"""


def _anims(pg, nid):
    """What the card of the note nid was animated with since the last look."""
    pg.wait_for_function(f"!!(window.__jnAn||{{}})['{nid}']", timeout=5000)
    got = set(pg.evaluate(f"window.__jnAn['{nid}']"))
    pg.evaluate("window.__jnAn={}")
    return got


def test_a_note_that_moves_glides_or_fades(browser, site, tmp_path):
    """A note that moves (another pinned above it) glides to where it is now;
    where less motion is asked for, it fades in there instead of jumping. A
    new note fades in either way."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    ns = [{"id": f"m{i}", "title": f"Note {i}", "text": "words",
           "made": i, "at": i} for i in range(1, 5)]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.8)
    pg.evaluate(REC)
    for reduce in (False, True):
        pg.emulate_media(reduced_motion="reduce" if reduce else "no-preference")
        time.sleep(.2)
        assert pg.evaluate("matchMedia('(prefers-reduced-motion: reduce)')"
                           ".matches") is reduce
        ids = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                          ".map(c=>c.dataset.id)")
        pg.evaluate("window.__jnAn={}")
        # the last note pinned: the first note moves along one
        pg.evaluate("([p,id])=>SemApp.notesDo(p,[{k:'set',ids:[id],"
                    "f:{pin:1}}])", [PAGE, ids[-1]])
        got = _anims(pg, ids[0])
        assert got == ({"opacity"} if reduce else {"transform"}), (reduce, got)
        time.sleep(.5)
        pg.evaluate("([p,id])=>SemApp.notesDo(p,[{k:'set',ids:[id],"
                    "f:{pin:null}}])", [PAGE, ids[-1]])
        time.sleep(.5)
        nid = f"new{int(reduce)}"
        pg.evaluate("window.__jnAn={}")
        pg.evaluate("([p,id])=>SemApp.notesDo(p,[{k:'put',note:{id:id,"
                    "title:'Fresh',text:'',made:9,at:9}}])", [PAGE, nid])
        assert _anims(pg, nid) == {"opacity"}
        time.sleep(.5)
    assert not errors, errors
    ctx.close()


def test_list_is_one_column_under_take_a_note(browser, site, tmp_path):
    """Design pass 25: in List the notes, and Pinned and Others over them,
    have Take a note's edges."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'put',note:{id:'lp',title:'Pinned one',"
                "text:'',pin:1,made:1,at:1}}])", PAGE)
    time.sleep(.5)
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.textContent.trim()==='List').click()")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('#deck-notes')"
                       ".classList.contains('is-list')")
    take, card, head = pg.evaluate("""['.jn-take','.jn-card','.jn-sec-t'].map(s=>{
      const r=document.querySelector('#deck-notes '+s).getBoundingClientRect();
      return [Math.round(r.left),Math.round(r.right)];})""")
    assert abs(card[0] - take[0]) <= 1 and abs(card[1] - take[1]) <= 1, (take, card)
    assert abs(head[0] - take[0]) <= 1, (take, head)
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.textContent.trim()==='Grid').click()")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_the_keys_on_a_note_do_not_look_like_selected(browser, site, tmp_path):
    """Design pass 26: a note the keys are on has a ring a gap away from it;
    a selected note the ring on it. Neither looks like the other."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'fa',title:'A',text:'',made:1,at:1}},"
                "{k:'put',note:{id:'fb',title:'B',text:'',made:2,at:2}}])", PAGE)
    time.sleep(.6)
    card = "id=>document.querySelector('#deck-notes .jn-card[data-id=\"'+id+'\"]')"
    pg.evaluate(f"({card})('fa').querySelector('.jn-tick').click()")
    time.sleep(.3)
    pg.keyboard.press("Shift")
    pg.evaluate(f"({card})('fb').focus()")
    time.sleep(.3)
    look = f"""id=>{{const c=({card})(id),s=getComputedStyle(c);
      return [c.matches(':focus-visible'),c.classList.contains('is-sel'),
        s.outlineStyle,s.outlineOffset,s.boxShadow!=='none'&&/ 0px 0px 0px 2px/
        .test(s.boxShadow),s.outlineColor,s.borderTopColor];}}"""
    foc = pg.evaluate(f"({look})('fb')")
    assert foc[:5] == [True, False, "solid", "3px", False], foc
    sel = pg.evaluate(f"({look})('fa')")
    assert sel[:2] == [False, True] and sel[2] == "none" and sel[4], sel
    # not the selected note's colour either
    assert foc[5] != sel[6], (foc, sel)
    assert not errors, errors
    ctx.close()


def test_every_column_of_the_board_before_the_calendar(browser, site, tmp_path):
    """At 1300 px with the calendar on, a Board of four columns must not show
    only three and part of Done beside the calendar. The calendar steps aside
    (Calendar on the bar) while a Board's columns want its room, and on Dates,
    a month of its own; Grid has it back. The columns share the room there
    is."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    sts = ["To do", "In progress", "In review", "Done"]
    ns = [{"id": f"k{i}", "title": f"Task {i}", "text": "", "type": "task",
           "props": {"status": sts[i % 4]}, "made": i, "at": i} for i in range(8)]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    cal = "(()=>{const c=document.querySelector('#deck-notes .jn-cal');" \
        "return !!c&&!c.hidden&&c.offsetWidth>0;})()"
    seg = "v=>[...document.querySelectorAll('#jn-views [data-view]')]" \
        ".find(b=>b.dataset.view===v).click()"
    assert pg.evaluate(cal), "the calendar shows beside Grid"
    pg.evaluate(f"({seg})('board')")
    time.sleep(.9)
    assert not pg.evaluate(cal)
    fit = pg.evaluate("""(()=>{
      const s=document.querySelector('#deck-notes .jn-kb-scroll'),
      r=s.getBoundingClientRect(),ks=[...s.querySelectorAll('.jn-kb-col')];
      return [ks.length,ks.every(k=>k.getBoundingClientRect().right<=r.right+1),
        s.scrollWidth<=s.clientWidth+1,Math.round(ks[0].getBoundingClientRect().width)];})()""")
    assert fit[:3] == [4, True, True], fit
    assert fit[3] > 248, fit   # the room shared out
    pg.evaluate(f"({seg})('dates')")
    time.sleep(.9)
    assert not pg.evaluate(cal)
    # (a Table's columns, every one, have the room they need: the calendar
    # is beside them only where they all fit)
    notes_filter(pg, "#jn-f-type", "Task")
    time.sleep(.6)
    pg.evaluate(f"({seg})('table')")
    time.sleep(.9)
    assert pg.evaluate("(()=>{const s=document.querySelector('#deck-notes "
                       ".jn-tbl-scroll');return s.scrollWidth<=s.clientWidth+4;"
                       "})()")
    pg.evaluate(f"({seg})('grid')")
    time.sleep(.9)
    assert pg.evaluate(cal)
    assert not errors, errors
    ctx.close()


def test_daily_notes_is_a_journal(browser, site, tmp_path):
    """Design pass 34: Daily notes is one day under another, newest first,
    an untitled day headed by its day; Grid chosen there is kept there and
    not given to the other notes, which keep theirs."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    ns = [{"id": f"dd{d}", "title": "", "text": f"Day {d}.",
           "day": f"2026-11-{d:02d}", "made": d, "at": d} for d in (3, 4, 5)]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,ns.map(n=>({k:'put',note:n})))",
                [PAGE, ns])
    time.sleep(.6)
    lst = "document.querySelector('#deck-notes').classList.contains('is-list')"
    seg = "v=>[...document.querySelectorAll('#jn-views [data-view]')]" \
        ".find(b=>b.dataset.view===v).click()"
    assert not pg.evaluate(lst)
    notes_show(pg, "days")
    time.sleep(.7)
    assert pg.evaluate(lst)
    heads = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                        ".map(c=>c.querySelector('.jn-title').textContent)")
    assert heads[:3] == ["Thursday 5 November 2026", "Wednesday 4 November 2026",
                         "Tuesday 3 November 2026"], heads
    assert not pg.evaluate("document.querySelector('#deck-notes .jn-chip-day')")
    pg.evaluate(f"({seg})('grid')")
    time.sleep(.6)
    assert not pg.evaluate(lst)
    notes_show(pg, "notes")
    time.sleep(.6)
    assert not pg.evaluate(lst)
    pg.evaluate(f"({seg})('list')")
    time.sleep(.6)
    notes_show(pg, "days")
    time.sleep(.6)
    assert not pg.evaluate(lst), "Grid, chosen in Daily notes, kept there"
    pg.evaluate(f"({seg})('list')")
    time.sleep(.4)
    notes_show(pg, "notes")
    time.sleep(.4)
    pg.evaluate(f"({seg})('grid')")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_reminders_due_together_are_said_together(browser, site, tmp_path):
    """Design pass 35: three reminders due at one time were three toasts,
    each in the place of the one before -- one of them said. They are one
    toast now, naming them, and Show reminders opens Reminders."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    due = pg.evaluate("(()=>{const d=new Date(Date.now()-60000);"
                      "const p=n=>String(n).padStart(2,'0');return d.getFullYear()"
                      "+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())"
                      "+':'+p(d.getMinutes());})()")
    ns = [{"id": f"r{i}", "title": t, "text": "", "due": due, "made": i, "at": i}
          for i, t in enumerate(("Call the dentist", "Send the draft", "Book travel"))]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,ns.map(n=>({k:'put',note:n})))",
                [PAGE, ns])
    time.sleep(.5)
    pg.evaluate("SemApp.notesTick()")
    time.sleep(.4)
    say = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert say.startswith("3 reminders: ") and "Call the dentist" in say \
        and "Send the draft" in say and "Book travel" in say, say
    pg.evaluate("[...document.querySelectorAll('#deck-toast .toast-act')]"
                ".find(b=>b.textContent==='Show reminders').click()")
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('jn-p-due')"
                       ".getAttribute('aria-pressed')") == "true"
    # said once: the next tick says nothing more
    pg.evaluate("document.getElementById('deck-toast').hidden=true")
    pg.evaluate("SemApp.notesTick()")
    time.sleep(.3)
    assert pg.evaluate("document.getElementById('deck-toast').hidden")
    assert not errors, errors
    ctx.close()


def test_the_outline_marks_the_heading_being_read(browser, site, tmp_path):
    """Design pass 36: a long note opened as a page -- the Outline marks the
    heading being read, the first at the top, the last at the foot, and
    the one a press in the Outline goes to."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    secs = ["Background", "Data", "Method", "Results"]
    para = "<p>" + "A line of words that goes on. " * 12 + "</p>"
    html = "".join(f'<p data-st="h1">{h}</p>' + para * 3 for h in secs)
    text = "\n".join(sum(([h] + ["A line of words that goes on. " * 12] * 3
                           for h in secs), [])).replace(" \n", "\n")
    pg.evaluate("([p,h,t])=>SemApp.notesDo(p,[{k:'put',note:{id:'ol1',"
                "title:'Draft',text:t,html:h,made:1,at:1}}])", [PAGE, html, text])
    time.sleep(.6)
    pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                ".find(c=>c.dataset.id==='ol1').querySelector('.jn-title').click()")
    time.sleep(1)
    # a long note opens as a page of itself; a shorter one from its Open as
    # page
    if not pg.evaluate("!!document.querySelector('.jn-pgv-out')"):
        pg.evaluate("[...document.querySelectorAll('.jn-modal button')]"
                    ".find(b=>/Open as page/.test(b.textContent)).click()")
        time.sleep(1.2)
    here = "(document.querySelector('.jn-pgv-out button.is-here')||{})" \
        ".textContent"
    assert pg.evaluate(here) == "Background"
    pg.evaluate("(()=>{const s=document.querySelector('.jn-pgv-main .jn-ed-in');"
                "s.scrollTop=s.scrollHeight;})()")
    time.sleep(.5)
    assert pg.evaluate(here) == "Results"
    pg.evaluate("[...document.querySelectorAll('.jn-pgv-out button')]"
                ".find(b=>b.textContent==='Data').click()")
    time.sleep(.5)
    assert pg.evaluate(here) == "Data"
    assert pg.evaluate("document.querySelectorAll('.jn-pgv-out "
                       "[aria-current]').length") == 1
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_templates_says_where_and_has_no_board(browser, site, tmp_path):
    """Design pass 37: Templates with none of the page's own says where to
    begin without a "here", offers Task among the starting templates, and
    has no Board on the bar (a Board cannot be of templates)."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    board = "!(document.querySelector('#jn-views [data-view=board]')" \
        "||{hidden:true}).hidden"
    assert pg.evaluate(board)
    notes_show(pg, "tpl")
    time.sleep(.7)
    assert not pg.evaluate(board)
    words = pg.evaluate("document.querySelector('#deck-notes .jn-empty p')"
                        ".textContent")
    assert words.startswith("No templates yet") and "here" not in words
    starts = pg.evaluate("document.querySelector('#deck-notes .jn-main')"
                         ".innerText")
    assert "Task" in starts.split("Starting templates", 1)[1], starts
    notes_show(pg, "notes")
    time.sleep(.5)
    assert pg.evaluate(board)
    assert not errors, errors
    ctx.close()


def test_the_bin_says_when_and_archive_says_what(browser, site, tmp_path):
    """Design pass 38: a note in the bin says when it is deleted; Archive
    says what it is and how a note comes back, as the bin does."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    now = pg.evaluate("Date.now()")
    ns = [{"id": "a1", "title": "Old", "text": "x", "arch": 1, "made": 1, "at": 1},
          {"id": "b1", "title": "Gone soon", "text": "y", "made": 2, "at": 2,
           "bin": now - 86400000 * 27 - 3600000},
          {"id": "b2", "title": "Just binned", "text": "z", "made": 3, "at": 3,
           "bin": now - 60000}]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,ns.map(n=>({k:'put',note:n})))",
                [PAGE, ns])
    time.sleep(.5)
    notes_show(pg, "bin")
    time.sleep(.6)
    when = pg.evaluate("Object.fromEntries([...document.querySelectorAll("
                       "'#deck-notes .jn-card')].map(c=>[c.dataset.id,"
                       "(c.querySelector('.jn-binwhen')||{}).textContent]))")
    assert when.get("b1") == "Deleted in 3 days", when
    assert when.get("b2") == "Deleted in 30 days", when
    notes_show(pg, "arch")
    time.sleep(.6)
    say = pg.evaluate("document.querySelector('#deck-notes .jn-binbar')"
                      ".textContent")
    assert say.startswith("Archived notes are kept out of Notes") \
        and "Unarchive" in say, say
    assert not errors, errors
    ctx.close()


def test_a_long_label_filter_has_a_find_field(browser, site, tmp_path):
    """Design pass 39: twenty labels in the Label filter were a column to
    scroll; it has a find field, and Enter takes the first label found."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    labs = ["Paper", "Figures", "Talk", "Reading", "Thesis", "Chapter 1",
            "Chapter 2", "Chapter 3", "Admin", "Travel", "Teaching", "Reviews"]
    ns = [{"id": f"lb{i}", "title": f"About {x}", "text": "", "labels": [x],
           "made": i, "at": i} for i, x in enumerate(labs)]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,ns.map(n=>({k:'put',note:n})))",
                [PAGE, ns])
    time.sleep(.6)
    pg.evaluate("document.getElementById('jn-f-lab').click()")
    time.sleep(.5)
    assert pg.evaluate("document.activeElement.placeholder") == "Find a label"
    pg.keyboard.type("chap")
    time.sleep(.3)
    shown = pg.evaluate("[...document.querySelectorAll('.jn-filtmenu button')]"
                        ".filter(b=>b.style.display!=='none'&&b.offsetParent)"
                        ".map(b=>b.textContent.trim())")
    assert shown == ["Any label", "Chapter 1", "Chapter 2", "Chapter 3"], shown
    pg.keyboard.press("Enter")
    time.sleep(.6)
    titles = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card "
                         ".jn-title')].map(t=>t.textContent)")
    assert titles == ["About Chapter 1"], titles
    pg.evaluate("document.getElementById('jn-f-clear').click()")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_a_task_made_into_a_slide_says_its_fields(browser, site, tmp_path):
    """Design pass 40: a presentation made of notes gave a task a title and
    nothing more; its slide says its type and key and its fields."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'tk',title:'Draft methods',text:'',type:'task',"
                "num:2,props:{status:'In progress',priority:'High'},made:1,at:1}}])",
                PAGE)
    time.sleep(.6)
    pg.evaluate("document.getElementById('mi-jn-todeck').click()")
    time.sleep(.6)
    pg.evaluate("[...document.querySelectorAll('#ask-dlg button')]"
                ".find(b=>b.textContent.trim()==='Paste in').click()")
    time.sleep(2)
    texts = [a.get("text", "") for a in pg.evaluate("SemApp.deckAnnots()")
             if a.get("k") == "text"]
    assert "Draft methods" in texts, texts
    assert any("Task TASK-2" in t and "Status: In progress" in t
               and "Priority: High" in t for t in texts), texts
    assert not errors, errors
    ctx.close()


def test_a_task_made_into_a_logbook_says_its_fields(browser, site, tmp_path):
    """Design pass 41: a logbook made of notes, as a slide (pass 40), says a
    task's type and key and its fields after its title."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'tl',title:'Draft methods',text:'Words.',"
                "type:'task',num:3,props:{status:'Done'},made:1,at:1}}])", PAGE)
    time.sleep(.6)
    pg.evaluate("document.getElementById('mi-jn-tolog').click()")
    time.sleep(.6)
    pg.evaluate("[...document.querySelectorAll('#ask-dlg button')]"
                ".find(b=>b.textContent.trim()==='Paste in').click()")
    time.sleep(2.5)
    words = pg.evaluate("(document.querySelector('.lb-flow')||{}).innerText||''")
    lines = [x.strip() for x in words.split("\n") if x.strip()]
    assert lines[:4] == ["Draft methods", "Task TASK-3", "Status: Done",
                         "Words."], lines
    assert not errors, errors
    ctx.close()


def test_a_search_says_how_many_and_marks_the_words(browser, site, tmp_path):
    """Design pass 42: typed, a search's row says how many notes were found
    (the chips over them gone), and the words are marked in each note."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    ns = [{"id": f"s{i}", "title": f"Note {i}", "labels": ["Paper"],
           "text": "Book the room on Wednesday." if i % 2 else "Nothing here.",
           "made": i, "at": i} for i in range(6)]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    pg.evaluate("document.querySelector('#jn-q').focus()")
    time.sleep(.3)
    pg.keyboard.type("wednesday")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('#deck-notes .jn-fsay').textContent") \
        == "3 notes"
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-fchip')]"
                       ".map(b=>b.textContent)") == ["“wednesday” ×"]
    marks = pg.evaluate("[...document.querySelectorAll('#deck-notes mark.jn-hit')]"
                        ".map(m=>m.textContent)")
    assert marks == ["Wednesday"] * 3, marks
    assert not errors, errors
    ctx.close()


def test_a_card_says_what_it_shows(browser, site, tmp_path):
    """Design pass 46: a card's name for a screen reader was its title alone;
    it says pinned, its type and key, a checklist's ticks and its labels,
    the pin mark is not read twice, and a section's list is named by its
    heading."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'s1',title:'Sea ice figure',text:'x',pin:1,"
                "labels:['Paper','Figures'],made:1,at:1}},"
                "{k:'put',note:{id:'s2',title:'Groceries',items:[{id:'a',t:'Milk',c:1},"
                "{id:'b',t:'Tea'}],made:2,at:2}},"
                "{k:'put',note:{id:'s3',title:'Draft',text:'',type:'task',num:2,"
                "made:3,at:3}}])", PAGE)
    time.sleep(.6)
    say = pg.evaluate("Object.fromEntries([...document.querySelectorAll("
                      "'#deck-notes .jn-card')].map(c=>[c.dataset.id,"
                      "c.getAttribute('aria-label')]))")
    assert say["s1"] == "Sea ice figure, pinned, labelled Paper and Figures", say
    assert say["s2"] == "Groceries, 1 of 2 ticked", say
    assert say["s3"] == "Draft, Task TASK-2", say
    assert pg.evaluate("document.querySelector('#deck-notes .jn-pinned')"
                       ".getAttribute('aria-hidden')") == "true"
    assert pg.evaluate("(()=>{const g=document.querySelector('#deck-notes .jn-grid');"
                       "return document.getElementById(g.getAttribute("
                       "'aria-labelledby')).textContent;})()") == "Pinned"
    assert not errors, errors
    ctx.close()


def test_a_notes_page_read_only_in_a_second_window(browser, site, tmp_path):
    """Design pass 47: the notes page open in a second window -- the bar that
    says it is read only there sat over the top of the notes; it has room of
    its own now, the notes under it, Take a note is not offered, and Edit
    here gives the page back as it was."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    p2 = ctx.new_page()
    p2.goto(site)
    p2.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    p2.evaluate("SemApp.deckLoad()")
    p2.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(2)
    p2.evaluate("n => SemApp.deckChoose(n)", PAGE)
    p2.wait_for_function("!!document.querySelector('#deck-notes .jn-take')",
                         timeout=15000)
    time.sleep(1.5)
    got = p2.evaluate("""(()=>{const b=document.getElementById('win-bar'),
      l=document.querySelector('#deck-notes .jn-list'),
      t=document.querySelector('#deck-notes .jn-take');
      return [!!b&&!b.hidden,b?Math.round(b.getBoundingClientRect().bottom):0,
        Math.round(l.getBoundingClientRect().top),!!(t&&t.offsetParent)];})()""")
    shown, bar_bottom, notes_top, take = got
    assert shown and notes_top >= bar_bottom, got
    assert not take, got
    p2.evaluate("document.getElementById('win-bar-take').click()")
    time.sleep(2)
    after = p2.evaluate("""(()=>{const b=document.getElementById('win-bar'),
      t=document.querySelector('#deck-notes .jn-take');
      return [!!b&&!b.hidden,document.querySelector('#deck-notes .jn-main')
        .style.paddingTop,!!(t&&t.offsetParent)];})()""")
    assert after == [False, "", True], after
    p2.close()
    assert not errors, errors
    ctx.close()


def test_a_graph_of_no_links_says_how_to_link(browser, site, tmp_path):
    """Design pass 48: the Graph of notes with no link among them was a
    scatter of names; its line says how a link is made."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'g1',title:'One',text:'a',made:1,at:1}},"
                "{k:'put',note:{id:'g2',title:'Two',text:'b',made:2,at:2}}])", PAGE)
    time.sleep(.5)
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.dataset.view==='graph'||/Graph/.test(b.textContent))"
                ".click()")
    time.sleep(1.5)
    assert pg.evaluate("document.querySelector('.jn-gsay').textContent") == \
        "2 notes, no links"
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.dataset.view==='grid').click()")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_a_dragged_note_carries_no_tick(browser, site, tmp_path):
    """Design pass 49: the note being dragged in Grid had its tick's ring on
    it under the pointer; it carries no tick or buttons."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p).map(n=>n.id)},"
                "{k:'put',note:{id:'d1',title:'One',text:'a',made:1,at:1}},"
                "{k:'put',note:{id:'d2',title:'Two',text:'b',made:2,at:2}},"
                "{k:'put',note:{id:'d3',title:'Three',text:'c',made:3,at:3}}])", PAGE)
    time.sleep(.6)
    box = pg.evaluate("id=>{const r=document.querySelector('#deck-notes .jn-card"
                      "[data-id=\"'+id+'\"]').getBoundingClientRect();"
                      "return [r.left+r.width/2,r.top+20];}", "d3")
    pg.mouse.move(box[0], box[1])
    pg.mouse.down()
    for k in range(1, 9):
        pg.mouse.move(box[0] + 40 * k, box[1] + 6 * k)
        time.sleep(.05)
    time.sleep(.3)
    got = pg.evaluate("(()=>{const g=document.querySelector('.jn-card.ghost');"
                      "if(!g) return null;const t=g.querySelector('.jn-tick');"
                      "return !t||getComputedStyle(t).display==='none';})()")
    pg.mouse.up()
    time.sleep(.5)
    assert got is True, got
    assert not errors, errors
    ctx.close()


def test_a_types_fields_can_be_put_in_order(browser, site, tmp_path):
    """Design pass 50: a type's fields could not be put in another order --
    the first three are what a card shows. Alt+Down in a field's name moves
    it down; dragging its grip moves it."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=jnorg]').click()")
    time.sleep(.4)
    pg.evaluate("[...document.querySelectorAll('#edit-tools button')]"
                ".find(b=>/Edit types/.test(b.textContent)&&b.offsetParent).click()")
    time.sleep(.8)
    names = "[...document.querySelectorAll('.jn-types .jn-type-pn')].map(i=>i.value)"
    first = pg.evaluate(names)
    assert first[:3] == ["Role", "Organisation", "Email"], first
    pg.evaluate("document.querySelector('.jn-types .jn-type-pn').focus()")
    pg.keyboard.press("Alt+ArrowDown")
    time.sleep(.5)
    assert pg.evaluate(names)[:3] == ["Organisation", "Role", "Email"]
    # the keys stay in the field moved
    assert pg.evaluate("document.activeElement.value") == "Role"
    # the last field's grip dragged above the first
    g = pg.evaluate("(()=>{const gs=[...document.querySelectorAll('.jn-types "
                    ".jn-type-grip')],a=gs[gs.length-1].getBoundingClientRect(),"
                    "b=gs[0].getBoundingClientRect();return [a.left+a.width/2,"
                    "a.top+a.height/2,b.top-6];})()")
    pg.mouse.move(g[0], g[1])
    pg.mouse.down()
    pg.mouse.move(g[0], g[2], steps=6)
    pg.mouse.up()
    time.sleep(.5)
    assert pg.evaluate(names)[:3] == ["Email", "Organisation", "Role"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert not errors, errors
    ctx.close()


def test_a_notes_right_click_menu_is_inside_the_window(browser, site, tmp_path):
    """Design pass 51: a note's right-click menu, nineteen rows, was held to
    72% of the window and scrolled within itself, Delete under its fold with
    room above; it is shown whole where the window has the room."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    for y_off in (40, 300):
        r = pg.evaluate("o=>{const c=document.querySelector('#deck-notes .jn-card');"
                        "const b=c.getBoundingClientRect();return [b.left+b.width/2,"
                        "Math.min(innerHeight-20,b.top+o)];}", y_off)
        pg.mouse.click(r[0], r[1], button="right")
        time.sleep(.6)
        got = pg.evaluate("""(()=>{const m=[...document.querySelectorAll('.jn-menu')]
          .filter(x=>!x.hidden&&x.isConnected).pop();if(!m) return null;
          const d=[...m.querySelectorAll('button')].pop();
          const r=m.getBoundingClientRect(),q=d.getBoundingClientRect();
          return [Math.round(r.top),Math.round(r.bottom),innerHeight,
            Math.round(q.bottom),d.textContent.trim(),
            m.scrollHeight<=m.clientHeight+1];})()""")
        assert got and got[0] >= 0 and got[1] <= got[2], got
        assert got[3] <= got[1] and got[4].startswith("Delete") and got[5], got
        pg.keyboard.press("Escape")
        time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_the_panes_paste_in_and_link_in_are_quiet(browser, site, tmp_path):
    """Design pass 52: Paste in and Link in, filled under every card of the
    Notes pane, were the pane's loudest thing; they are quiet (no fill)
    until the card is pointed at or has the keys, their words there."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(2)
    pg.evaluate("document.getElementById('et-notes').click()")
    time.sleep(1.2)
    got = pg.evaluate("""(()=>{
      const b=document.querySelector('#jnpane .jn-use .jn-btn');
      return b?[b.textContent.trim(),getComputedStyle(b).backgroundColor]:null;})()""")
    assert got and got[0] == "Paste in", got
    assert got[1] in ("rgba(0, 0, 0, 0)", "transparent"), got
    pg.evaluate("document.querySelector('#jnpane .jn-card').focus()")
    time.sleep(.3)
    assert pg.evaluate("getComputedStyle(document.querySelector('#jnpane .jn-use "
                       ".jn-btn')).backgroundColor") not in ("rgba(0, 0, 0, 0)",
                                                             "transparent")
    assert not errors, errors
    ctx.close()


def test_the_timeline_fills_and_does_not_cut_names(browser, site, tmp_path):
    """Design pass 53: a sprint's timeline stopped at two thirds of the
    width, and short bars said "Rer..." beside the names in full; the days
    fill the width, and a bar too short for its name says none."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    day = pg.evaluate("(()=>{const d=new Date();const p=n=>String(n).padStart(2,'0');"
                      "return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'"
                      "+p(d.getDate());})()")
    ns = [{"id": "t1", "title": "Rerun the trends with ERA5 and JRA-55", "text": "",
           "type": "task", "props": {"start": day, "due": day}, "made": 1, "at": 1}]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.dataset.view==='dates').click()")
    time.sleep(.8)
    pg.evaluate("[...document.querySelectorAll('#deck-notes button')]"
                ".find(b=>b.textContent.trim()==='Timeline').click()")
    time.sleep(1)
    got = pg.evaluate("""(()=>{
      const s=document.querySelector('#deck-notes .jn-dt-scroll'),
      t=document.querySelector('#deck-notes .jn-dt-track'),
      b=document.querySelector('#deck-notes .jn-dt-bar-t');
      return [Math.round(t.getBoundingClientRect().width),s.clientWidth,
        b.hidden||b.scrollWidth<=b.clientWidth+1];})()""")
    assert got[0] >= got[1] - 2, got
    assert got[2], got
    pg.evaluate("[...document.querySelectorAll('#deck-notes button')]"
                ".find(b=>b.textContent.trim()==='Month').click()")
    time.sleep(.4)
    pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                ".find(b=>b.dataset.view==='grid').click()")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_an_open_note_begins_with_its_title_and_the_days_are_plain(
        browser, site, tmp_path):
    """Design pass 57 (a calm page): Open as page stood alone in a row over
    an open note, its title pushed down; it is in the row of buttons under
    the note. The calendar's day numbers were bold in the first ink, the
    loudest thing on the page; they are plain, a day with a note bold."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    ns = [{"id": "z1", "title": "Reviewer 2 comments", "text": "Wants the "
           "baseline justified.", "made": 1, "at": 1}]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    pg.evaluate("document.querySelector('#deck-notes .jn-card').click()")
    time.sleep(1)
    got = pg.evaluate("""(()=>{const m=document.querySelector('.jn-modal');
      if(!m) return null;
      const b=m.querySelector('.jn-ed-pgbtn'),e=m.querySelector('.jn-ed');
      return [!!m.querySelector('.jn-ed-top'),!!(b&&b.closest('.jn-ed-acts')),
        Math.round(m.querySelector('.jn-ed-title').getBoundingClientRect().top
          -e.getBoundingClientRect().top)];})()""")
    assert got and not got[0] and got[1] and got[2] < 30, got
    pg.evaluate("document.querySelector('.jn-modal .jn-ed-pgbtn').click()")
    time.sleep(1)
    assert pg.evaluate("!!document.querySelector('.jn-pgv-main .jn-ed-pg')")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    got = pg.evaluate("""(()=>{
      const d=[...document.querySelectorAll('#deck-notes .jn-cal-d')].find(x=>
        !/\\b(out|is-today|on|has-note)\\b/.test(x.className));
      const h=document.querySelector('#deck-notes .jn-cal-h');
      return d&&h?[getComputedStyle(d).fontWeight,getComputedStyle(d).color,
        getComputedStyle(h).color]:null;})()""")
    assert got and got[0] == "400" and got[1] != got[2], got
    assert not errors, errors
    ctx.close()


def test_the_views_are_calm(browser, site, tmp_path):
    """Design pass 59 (a calm page, every view): the month is lines, not 42
    grey tiles; a table's rows read as words, their choices' arrows on the
    row pointed at; a board column's New is quiet; and where there are no
    cards to select (Dates, a table) Select makes way, not two greyed
    buttons."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    day = pg.evaluate("(()=>{const d=new Date();const p=n=>String(n).padStart(2,'0');"
                      "return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'"
                      "+p(d.getDate());})()")
    ns = [{"id": f"c{i}", "title": t, "text": "", "type": "task",
           "props": {"status": st, "due": day}, "made": 9 - i, "at": 9 - i}
          for i, (t, st) in enumerate([("Rerun the trends", "To do"),
                                       ("Send the draft", "Done")])]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    _tab(pg, "home")

    def view(v):
        pg.evaluate("v=>[...document.querySelectorAll('#jn-views [data-view]')]"
                    ".find(b=>b.dataset.view===v).click()", v)
        time.sleep(.9)

    def selects():                  # Organise has Select
        _tab(pg, "jnorg")
        s = "rbn-jnpick" in pg.evaluate(SHOWN)
        _tab(pg, "home")
        return s

    view("dates")
    got = pg.evaluate("""(()=>{
      const c=document.querySelector('#deck-notes .jn-dt-cell'),
      g=document.querySelector('#deck-notes .jn-dt-grid'),s=getComputedStyle(c);
      return [s.backgroundColor,s.borderTopWidth,getComputedStyle(g).columnGap];})()""")
    assert got[0] in ("rgba(0, 0, 0, 0)", "transparent") and got[1] == "1px", got
    assert got[2] in ("0px", "normal"), got
    assert not selects()
    view("board")
    assert selects()
    assert pg.evaluate("getComputedStyle(document.querySelector('#deck-notes "
                       ".jn-kb-new')).backgroundColor") in ("rgba(0, 0, 0, 0)",
                                                           "transparent")
    view("grid")
    notes_filter(pg, "#jn-f-type", "Task")
    time.sleep(.6)
    pg.evaluate("document.querySelector('#jn-views [data-view=table]')"
                ".click()")
    time.sleep(.9)
    # a table's rows are selected as cards are: Select is there
    assert selects()
    pg.mouse.move(5, 790)
    time.sleep(.3)
    sel = "#deck-notes .jn-tbl tbody tr .rbn-sel.jn-prop-sel"
    assert pg.evaluate(f"getComputedStyle(document.querySelector('{sel}'))"
                       ".appearance") == "none"
    r = pg.evaluate(f"(()=>{{const b=document.querySelector('{sel}')"
                    ".closest('tr').getBoundingClientRect();"
                    "return [b.left+40,b.top+b.height/2];})()")
    pg.mouse.move(r[0], r[1])
    time.sleep(.3)
    assert pg.evaluate(f"getComputedStyle(document.querySelector('{sel}'))"
                       ".appearance") != "none"
    pg.evaluate("document.querySelector('#jn-views [data-view=grid]')"
                ".click()")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_a_note_taken_over_a_board_is_on_the_board(browser, site, tmp_path):
    """Design pass 60: over a board of the tasks' Status, a note taken with
    Take a note was a plain note, which that board does not show -- it went
    from sight as it was kept. Take a note there says the first column, and
    the note is a task in it."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    ns = [{"id": f"b{i}", "title": t, "text": "", "type": "task",
           "props": {"status": st}, "made": 9 - i, "at": 9 - i}
          for i, (t, st) in enumerate([("Rerun the trends", "To do"),
                                       ("Send the draft", "Done")])]
    pg.evaluate("([p,ns])=>SemApp.notesDo(p,[{k:'del',ids:SemApp.notesOf(p)"
                ".map(n=>n.id)}].concat(ns.map(n=>({k:'put',note:n}))))", [PAGE, ns])
    time.sleep(.6)
    seg = ("v=>[...document.querySelectorAll('#jn-views [data-view]')]"
           ".find(b=>b.dataset.view===v).click()")
    pg.evaluate(seg, "board")
    time.sleep(1)
    take = "document.querySelector('#deck-notes .jn-take-in')"
    first = pg.evaluate("document.querySelector('#deck-notes .jn-kb-head .jn-sec-t')"
                        ".textContent.trim()")
    assert pg.evaluate(f"{take}.textContent") == f"Take a note in \u201c{first}\u201d"
    pg.evaluate(f"{take}.click()")
    time.sleep(.6)
    pg.keyboard.type("Ring the printer")
    time.sleep(.6)
    pg.keyboard.press("Escape")
    time.sleep(1)
    kept = [n for n in _notes(pg).values() if "printer" in (n.get("text") or "")]
    assert len(kept) == 1 and kept[0].get("type") == "task", kept
    cols = dict((v, ids) for v, ids in _cols(pg))
    assert any(kept[0]["id"] in ids for ids in cols.values()), cols
    pg.evaluate(seg, "grid")
    time.sleep(.8)
    assert pg.evaluate(f"{take}.textContent") == "Take a note"
    assert not errors, errors
    ctx.close()


def test_show_lists_only_the_places_in_use(browser, site, tmp_path):
    """Home's Show has a place once it holds a note, with how many; with
    one place there is nothing to choose, and no Show."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    shown = """()=>[...document.querySelectorAll('#jn-places [data-place]')]
      .filter(b=>b.getClientRects().length).map(b=>b.dataset.place)"""
    pg.evaluate("document.querySelector('#rbn-tabs [data-tab=home]').click()")
    time.sleep(.3)
    before = pg.evaluate(shown)
    assert "arch" not in before and "bin" not in before, before
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'put',note:{id:'a1',title:'Old',"
                "text:'x',arch:1,made:1,at:1}}])", PAGE)
    time.sleep(.6)
    now = pg.evaluate(shown)
    assert "notes" in now and "arch" in now and "bin" not in now, now
    notes_show(pg, "arch")
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                       ".map(c=>c.dataset.id)") == ["a1"]
    assert not errors, errors
    ctx.close()


def test_cut_and_paste_on_the_ribbon_are_the_words_being_written(
        browser, site, tmp_path):
    """in the note, in an item of its list, and with no words highlighted:
    never the slide a notes page keeps under it, which Undo stuck on"""
    ctx, pg, errors = _page(browser, site, tmp_path)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"],
                          site.rstrip("/"))
    old = set(_notes(pg))
    _files(pg, False)
    pg.keyboard.press("l")
    time.sleep(.5)
    pg.keyboard.type("milk eggs")
    pg.keyboard.press("Control+Shift+ArrowLeft")
    _press(pg, "#hm-cut")
    item = "document.querySelector('#deck-notes .jn-ed .jn-it-t').textContent"
    assert pg.evaluate(item).strip() == "milk"
    _press(pg, "#hm-paste")
    pg.wait_for_function(f"{item}==='milk eggs'", timeout=5000)
    # nothing highlighted: said, and nothing taken
    pg.keyboard.press("End")
    _press(pg, "#hm-cut")
    assert "Highlight words" in pg.inner_text("#deck-toast")
    assert pg.evaluate(item) == "milk eggs"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert len(set(_notes(pg)) - old) == 1
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert set(_notes(pg)) == old
    pg.keyboard.press("Control+y")
    time.sleep(.5)
    assert len(set(_notes(pg)) - old) == 1
    assert not errors, errors


def test_size_and_clear_with_only_a_caret_in_a_note(browser, site, tmp_path):
    """A+ takes the word the caret is in and typing goes on after it; at a
    word's end and between words the size is for what is typed next; Clear
    takes its line back."""
    _ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    pg.keyboard.press("c")
    pg.wait_for_function("""() => document.activeElement.matches(
      '#deck-notes .jn-ed .an-tx')""", timeout=15000)
    pg.keyboard.type("ice one")
    pg.keyboard.press("ArrowLeft")
    _press(pg, "#fmt-bigger")
    pg.keyboard.press("End")
    pg.keyboard.type(" two")
    pg.keyboard.press("Enter")
    _press(pg, "#fmt-bigger")
    pg.keyboard.type("three")
    big = """() => [...document.querySelectorAll('#deck-notes .jn-ed .an-tx p')]
      .map(p => [p.textContent, [...p.querySelectorAll('span')]
        .filter(s => s.style.fontSize).map(s => s.textContent).join('')])"""
    assert pg.evaluate(big) == [["ice one two", "one two"],
                                ["three", "three"]]
    _press(pg, "#fmt-clear")
    assert pg.evaluate(big) == [["ice one two", "one two"], ["three", ""]]
    _press(pg, "#fmt-bigger")
    pg.keyboard.type(" four")
    assert pg.evaluate(big) == [["ice one two", "one two"],
                                ["three four", " four"]]
    assert not errors, errors
