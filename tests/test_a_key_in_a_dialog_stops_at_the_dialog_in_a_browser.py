# ruff: noqa: F811
"""A key pressed in an open dialog does nothing behind the shade, in a real
Chromium.

Editor shortcuts (Delete, the arrows, PageDown, Ctrl+D, Ctrl+Z) pressed on a
dialog's button must not reach the editor: a key pressed on a dialog is
handled only by the dialog, since the editor's shortcuts stand down only for
a field.

For every dialog that answers the shared keys (``DLG_KEYED``, read from the
page's own script), a battery of shortcuts is pressed on a button of the open
dialog. The presentation, the slide on screen and the selection must be
unchanged, and no listener on the document or window may have heard a key.
Then the dialogs' own keys are checked: Tab, Space and Enter on a button,
Escape, the arrows in a list of choices and in a drop-down, typing in a
field, and Ctrl+Z in the chart's numbers.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import re

from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 30, "y": 26, "w": 20, "h": 35.56, "src": SQUARE},
        {"k": "text", "x": 8, "y": 8, "w": 50, "size": 3, "text": "Title"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 10, "y": 20, "w": 20, "h": 35.56,
         "src": SQUARE}]},
    {"layout": "blank", "sid": "s2", "annots": []}]

#: the editor's shortcuts that act on the slide, the selection or the
#: presentation -- and two that are heard in capture on the document
#: (Ctrl+Alt+M, a comment; Alt+Q, the command search)
KEYS = ["Delete", "Backspace", "ArrowDown", "ArrowRight", "ArrowUp",
        "ArrowLeft", "PageDown", "PageUp", "Home", "End", "Control+d",
        "Control+z", "Control+y", "Control+Shift+z", "Control+c",
        "Control+v", "Control+x", "Control+g", "Control+a", "Control+s",
        "Control+Alt+m", "Alt+q", "g", "t", "b", "Shift+ArrowRight",
        "Control+ArrowUp"]

#: what must not change: the presentation, the slide on screen, what is
#: selected -- and what the document and the window heard
STATE = """(()=>JSON.stringify({pres:SemApp.deckPres(),
  at:SemApp.deckState().slide,
  sel:[...document.querySelectorAll('.annot-layer .sel')]
    .map(e=>e.getAttribute('data-idx')),
  cmt:document.querySelectorAll('.cmt-new,.cmt-pop:not([hidden])').length
}))()"""
WATCH = """(()=>{window.__heard=[];
  document.addEventListener('keydown',e=>window.__heard.push(e.key));
  window.addEventListener('keydown',e=>window.__heard.push('w:'+e.key));
})()"""


def _dialogs() -> list[str]:
    """Every dialog the shared keys answer for, from the script itself."""
    js = assets.deck_js()
    body = js.split("var DLG_KEYED=")[1].split(";")[0]
    ids = re.findall(r"#([a-z-]+)", re.sub(r"/\*.*?\*/", "", body))
    assert "fsz-dlg" in ids and "dgm-dlg" in ids and len(ids) >= 15, ids
    return ids


def _make_the_late_ones(pg, turn=True):
    """Some of the dialogs are made the first time they open. Each is opened
    through its door once and cancelled, so it is in the page like the
    dialogs that are there from the start: the Mermaid window (Diagram, then
    Mermaid text), the gallery of animated drawings, the ways a text box can
    turn into something else (`turn`: nothing does where there are no
    clicks), and the pages of a PDF (a file handed over as a drop hands it;
    the library that reads it is not reached here, and the window says so
    and stays up)."""
    pg.evaluate("document.getElementById('dc-diagram').click()")
    pg.wait_for_selector("#dgm-dlg .dgm-mmd")
    pg.evaluate("document.querySelector('#dgm-dlg .dgm-mmd').click()")
    pg.wait_for_selector("#mmd-dlg:not([hidden])")
    assert pg.evaluate("document.getElementById('dgm-dlg').hidden")
    pg.evaluate("document.querySelector('#mmd-dlg .aa-head button').click()")
    pg.wait_for_function("document.getElementById('mmd-dlg').hidden")
    pg.evaluate("document.getElementById('et-film').click()")
    pg.wait_for_selector("#fpk-dlg:not([hidden])")
    pg.evaluate("document.querySelector('#fpk-dlg [data-dlg-cancel]')"
                ".click()")
    pg.wait_for_function("document.getElementById('fpk-dlg').hidden")
    if turn:
        _click(pg, 1)
        pg.evaluate("document.getElementById('anim-steps').click()")
        pg.wait_for_selector("#stppane [data-ck='chs-pick']")
        pg.evaluate("document.querySelector(\"#stppane [data-ck='chs-pick']"
                    "\").click()")
        pg.wait_for_selector("#wpk-dlg:not([hidden])")
        pg.evaluate("document.querySelector('#wpk-dlg [data-dlg-cancel]')"
                    ".click()")
        pg.wait_for_function("document.getElementById('wpk-dlg').hidden")
        pg.evaluate("document.getElementById('stppane-close').click()")
    pg.evaluate("""()=>{window.__pdf=undefined;
      SemApp.deckImportPdf(new File([new Uint8Array([37,80,68,70])],'a.pdf',
        {type:'application/pdf'})).then(x=>{window.__pdf=!!x;},
        ()=>{window.__pdf=false;});}""")
    pg.wait_for_function("window.__pdf!==undefined", timeout=30000)
    assert not pg.evaluate("document.getElementById('pdfin-dlg').hidden")
    pg.evaluate(
        "document.querySelector('#pdfin-dlg [data-dlg-cancel]').click()")
    pg.wait_for_function("document.getElementById('pdfin-dlg').hidden")
    pg.evaluate("document.activeElement.blur()")
    pg.wait_for_timeout(200)


def _ready(pg):
    """The picture selected and moved once -- so there is something to
    delete, to move and to undo -- and the listeners that must hear
    nothing in place."""
    # (a text box still selected has its pop-up over the picture)
    pg.keyboard.press("Escape")
    _click(pg, 0)
    pg.wait_for_timeout(200)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    x = pg.evaluate("SemApp.deckAnnots()[0].x")
    assert x > 30, x                       # the move is there to be undone
    pg.evaluate(WATCH)
    return pg.evaluate(STATE)


def _battery(pg, where):
    for key in KEYS:
        pg.keyboard.press(key)
        pg.wait_for_timeout(40)
        # the focus has not left the dialog (Alt+Q takes it to the search)
        assert pg.evaluate(where), key
    pg.wait_for_timeout(250)


def test_no_shortcut_reaches_the_slide_from_a_button_of_any_dialog(open_deck):
    pg = open_deck(DECK)
    _make_the_late_ones(pg)
    was = _ready(pg)
    done = []
    for dlg in _dialogs():
        if dlg == "chart-data":
            continue          # made when it opens: its own test, below
        # the dialog up, as its door would put it, and the focus on one
        # of its buttons
        got = pg.evaluate("""(id)=>{const d=document.getElementById(id);
          if(!d) return {missing:true};
          d.hidden=false;
          const r=d.getBoundingClientRect();
          const b=[...d.querySelectorAll('button')].find(x=>{
            const q=x.getBoundingClientRect();
            return q.width>0&&q.height>0&&!x.disabled;});
          if(b) b.focus();
          return {shown:r.width>0&&r.height>0,button:!!b,
            on:document.activeElement===b,
            tag:document.activeElement.tagName};}""", dlg)
        assert got == {"shown": True, "button": True, "on": True,
                       "tag": "BUTTON"}, (dlg, got)
        pg.wait_for_timeout(150)
        pg.evaluate("""(id)=>{const d=document.getElementById(id);
          const b=[...d.querySelectorAll('button')].find(x=>{
            const q=x.getBoundingClientRect();
            return q.width>0&&q.height>0&&!x.disabled;});
          b.focus();window.__heard=[];}""", dlg)
        _battery(pg, f"document.getElementById({json.dumps(dlg)})"
                     ".contains(document.activeElement)")
        now = pg.evaluate(STATE)
        assert now == was, (dlg, _diff(was, now))
        assert pg.evaluate("window.__heard") == [], dlg
        assert not pg.evaluate(
            f"document.getElementById({json.dumps(dlg)}).hidden"), dlg
        pg.evaluate("(id)=>{document.getElementById(id).hidden=true;}", dlg)
        pg.wait_for_timeout(100)
        done.append(dlg)
    assert len(done) >= 15, done
    # ...and with no dialog open, the same keys are the editor's again
    _click(pg, 0)
    pg.wait_for_timeout(200)
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    assert len(pg.evaluate("SemApp.deckAnnots()")) == 1


def _diff(a: str, b: str) -> str:
    x, y = json.loads(a), json.loads(b)
    out = {k: (x[k], y[k]) for k in ("at", "sel", "cmt") if x[k] != y[k]}
    if x["pres"] != y["pres"]:
        sa, sb = x["pres"]["slides"], y["pres"]["slides"]
        out["slides"] = (len(sa), len(sb))
        out["annots"] = ([len(s.get("annots", [])) for s in sa],
                         [len(s.get("annots", [])) for s in sb])
        if sa and sb and sa[0].get("annots") and sb[0].get("annots"):
            out["first"] = (sa[0]["annots"][0].get("x"),
                            sb[0]["annots"][0].get("x"))
    return json.dumps(out)


def _open_file_size(pg):
    pg.click("#dc-file")
    pg.wait_for_timeout(250)
    pg.click("#sv-size")
    pg.wait_for_selector("#fsz-dlg:not([hidden])")
    pg.wait_for_function("!!(window.SemDeckFileSize()||{}).whole")
    pg.evaluate("document.getElementById('fsz-more').open=true")
    pg.wait_for_timeout(150)


def test_file_size_from_its_own_door_keeps_the_slide_and_its_own_keys(
        open_deck):
    """The case the review drove: Save's arrow, File size, and the keys
    with the focus where the dialog puts it."""
    pg = open_deck(DECK)
    was = _ready(pg)
    _open_file_size(pg)
    assert pg.evaluate("document.activeElement.id") == "fsz-done"
    pg.evaluate("window.__heard=[]")
    _battery(pg, "document.getElementById('fsz-dlg')"
                 ".contains(document.activeElement)")
    assert pg.evaluate(STATE) == was, _diff(was, pg.evaluate(STATE))
    assert pg.evaluate("window.__heard") == []
    assert not pg.evaluate("document.getElementById('fsz-dlg').hidden")
    # the dialog's own keys: Tab walks its controls in order and Shift+Tab
    # walks back
    pg.focus("#fsz-close")
    order = pg.evaluate("""[...document.querySelectorAll(
      '#fsz-dlg button,#fsz-dlg input,#fsz-dlg select,#fsz-dlg summary')]
      .filter(e=>e.getClientRects().length&&!e.disabled&&e.id
        &&!(e.type==='radio'&&!e.checked))
      .map(e=>e.id)""")
    assert order[:5] == ["fsz-close", "fsz-small", "fsz-moresum", "fsz-once",
                         "fsz-indent"], order
    assert order[-2:] == ["fsz-refresh", "fsz-done"], order
    n = len(order) - 1
    seen = []
    for key in ["Tab"] * n + ["Shift+Tab"] * 2:
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
        seen.append(pg.evaluate("document.activeElement.id"))
    assert seen == order[1:] + [order[-2], order[-3]], seen
    # Space on a switch is the switch's
    pg.focus("#fsz-indent")
    pg.keyboard.press("Space")
    pg.wait_for_function("(window.SemDeckFileSize()||{}).indent===true")
    assert pg.evaluate("document.querySelector('#fsz-indent').checked")
    assert pg.evaluate("document.activeElement.id") == "fsz-indent"
    pg.keyboard.press("Space")
    pg.wait_for_function("(window.SemDeckFileSize()||{}).indent===false")
    # ...and Delete or an arrow on the switch is nothing behind the shade
    pg.evaluate("window.__heard=[]")
    for key in ("Delete", "ArrowDown", "PageDown", "Control+d", "Control+z"):
        pg.keyboard.press(key)
        pg.wait_for_timeout(40)
    assert pg.evaluate(STATE) == was, _diff(was, pg.evaluate(STATE))
    assert pg.evaluate("window.__heard") == []
    # Space on a button presses the button (Refresh weighs again)
    pg.evaluate("window.__weighed=window.SemDeckFileSize()")
    pg.focus("#fsz-refresh")
    pg.keyboard.press("Space")
    pg.wait_for_function(
        "!!window.SemDeckFileSize()"
        "&&window.SemDeckFileSize()!==window.__weighed")
    # Enter on Done closes; opened again, Escape closes
    pg.focus("#fsz-done")
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.getElementById('fsz-dlg').hidden")
    _open_file_size(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.getElementById('fsz-dlg').hidden")
    assert pg.evaluate(STATE) == was, _diff(was, pg.evaluate(STATE))


#: where a Starboard's board is, and whether Space is held for panning
BOARD = """(()=>{const s=document.querySelector('#deck-stage>.slide')
  .getBoundingClientRect();
  return JSON.stringify({at:[Math.round(s.left),Math.round(s.top),
    Math.round(s.width)],
    space:document.getElementById('deck').classList.contains('sb-space')});
})()"""


def test_on_a_starboard_a_dialogs_keys_are_not_the_boards(open_deck):
    """A Starboard hears its keys in capture on the document, before a
    dialog's button hears the key, so it must ignore keys pressed in an open
    dialog. With File size open, Home on Done must not reset the board and
    Space must press Done rather than pan. The battery above uses an ordinary
    presentation and listens after the dialog, so it would not catch this."""
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('pr-newstar').click()")
    pg.wait_for_timeout(2000)
    pg.keyboard.press("Enter")       # the question a new file asks: Create
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "document.getElementById('deck').dataset.kind") == "starboard"
    _make_the_late_ones(pg, turn=False)
    # the board moved away from its starting point
    home = pg.evaluate(BOARD)
    pg.evaluate("""(()=>{const g=document.getElementById('deck-stage');
      const r=g.getBoundingClientRect();
      for(let i=0;i<3;i++) g.dispatchEvent(new WheelEvent('wheel',
        {deltaY:240,deltaX:160,clientX:r.left+r.width/2,
         clientY:r.top+r.height/2,bubbles:true,cancelable:true}));})()""")
    pg.wait_for_timeout(900)
    moved = pg.evaluate(BOARD)
    assert moved != home, (home, moved)
    # (the board's own keys, with no dialog: Home goes to the start)
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Home")
    pg.wait_for_timeout(1200)
    assert pg.evaluate(BOARD) == home
    pg.evaluate("""(()=>{const g=document.getElementById('deck-stage');
      const r=g.getBoundingClientRect();
      for(let i=0;i<3;i++) g.dispatchEvent(new WheelEvent('wheel',
        {deltaY:240,deltaX:160,clientX:r.left+r.width/2,
         clientY:r.top+r.height/2,bubbles:true,cancelable:true}));})()""")
    pg.wait_for_timeout(900)
    moved = pg.evaluate(BOARD)
    assert moved != home, (home, moved)

    # File size, from its own door, the focus on Done
    _open_file_size(pg)
    assert pg.evaluate("document.activeElement.id") == "fsz-done"
    for key in ("Home", "End", "ArrowLeft", "ArrowDown", "Delete", "0",
                "+", "-"):
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(1200)           # (the board glides to its start)
    assert pg.evaluate(BOARD) == moved
    assert not pg.evaluate("document.getElementById('fsz-dlg').hidden")
    # Space on a switch is the switch's, and nothing is held for panning
    pg.focus("#fsz-indent")
    pg.keyboard.press("Space")
    pg.wait_for_function("(window.SemDeckFileSize()||{}).indent===true")
    pg.keyboard.press("Space")
    pg.wait_for_function("(window.SemDeckFileSize()||{}).indent===false")
    assert pg.evaluate(BOARD) == moved
    # Space on Done presses Done: the dialog closes
    pg.focus("#fsz-done")
    pg.keyboard.press("Space")
    pg.wait_for_function("document.getElementById('fsz-dlg').hidden")
    assert pg.evaluate(BOARD) == moved

    # every other dialog of the shared keys, on a button of it
    done = []
    for dlg in _dialogs():
        if dlg in ("chart-data", "fsz-dlg", "wpk-dlg"):
            continue
        ok = pg.evaluate("""(id)=>{const d=document.getElementById(id);
          if(!d) return false;
          d.hidden=false;
          const b=[...d.querySelectorAll('button')].find(x=>{
            const q=x.getBoundingClientRect();
            return q.width>0&&q.height>0&&!x.disabled;});
          if(b) b.focus();
          return !!b&&document.activeElement===b;}""", dlg)
        assert ok, dlg
        for key in ("Home", "ArrowRight", "0"):
            pg.keyboard.press(key)
            pg.wait_for_timeout(40)
        # Space is the button's: it is not held for panning the board
        pg.keyboard.down("Space")
        pg.wait_for_timeout(60)
        held = pg.evaluate(BOARD)
        pg.evaluate("(id)=>{document.getElementById(id).hidden=true;}", dlg)
        pg.keyboard.up("Space")
        pg.wait_for_timeout(1000)
        assert json.loads(held)["space"] is False, dlg
        assert pg.evaluate(BOARD) == moved, dlg
        done.append(dlg)
    assert len(done) >= 14, done
    # ...and with no dialog open, the keys are the board's again
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.down("Space")
    pg.wait_for_timeout(100)
    assert json.loads(pg.evaluate(BOARD))["space"] is True
    pg.keyboard.up("Space")
    pg.keyboard.press("Home")
    pg.wait_for_timeout(1200)
    assert pg.evaluate(BOARD) == home


def test_split_and_new_presentation_keep_the_slide_and_their_own_keys(
        open_deck):
    pg = open_deck(DECK)
    was = _ready(pg)
    # SPLIT: a list of choices, a number and a drop-down
    pg.evaluate("document.getElementById('pz-split').click()")
    pg.wait_for_function("!document.getElementById('spl-dlg').hidden")
    pg.wait_for_timeout(300)
    # the arrows move between the choices, as a list of choices does
    radios = "[...document.querySelectorAll('#spl-dlg input[name=spl-by]')]"
    pg.evaluate(f"{radios}[0].focus()")
    first = pg.evaluate(f"{radios}.map(r=>r.checked)")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(120)
    moved = pg.evaluate(f"{radios}.map(r=>r.checked)")
    assert moved != first and moved.count(True) == 1, (first, moved)
    assert pg.evaluate(
        f"{radios}.indexOf(document.activeElement)") == moved.index(True)
    # typing in a field is the field's, and so is Ctrl+Z there
    pg.evaluate("""(()=>{const n=document.getElementById('spl-slides');
      n.disabled=false;n.focus();n.select();})()""")
    pg.keyboard.type("7")
    assert pg.evaluate("document.getElementById('spl-slides').value") == "7"
    # the arrows in a drop-down choose in the drop-down
    sel = pg.evaluate("""(()=>{const s=document.getElementById('spl-which');
      const row=s.closest('[hidden]');if(row) row.hidden=false;
      while(s.options.length<3)
        s.add(new Option('choice '+s.options.length,'c'+s.options.length));
      s.selectedIndex=0;s.focus();
      return document.activeElement===s;})()""")
    assert sel
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(120)
    assert pg.evaluate(
        "document.getElementById('spl-which').selectedIndex") == 1
    # ...and none of that moved the picture or the slide behind
    assert pg.evaluate(STATE) == was, _diff(was, pg.evaluate(STATE))
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.getElementById('spl-dlg').hidden")
    assert pg.evaluate(STATE) == was

    # New presentation: the new file, and over it the one question it asks,
    # the keys in its name. From a card of what it starts as, no key
    # reaches the slide behind
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.activeElement.id") == "ask-in"
    pg.evaluate("document.querySelector('#ask-dlg .tpl-card"
                "[aria-pressed=true]').focus()")
    new = pg.evaluate(STATE)
    pg.evaluate("window.__heard=[]")
    _battery(pg, "document.getElementById('ask-dlg')"
                 ".contains(document.activeElement)")
    assert pg.evaluate(STATE) == new, _diff(new, pg.evaluate(STATE))
    assert pg.evaluate("window.__heard") == []
    # Cancel makes no file: the presentation that was on screen is back,
    # its slides as they were and the same one on screen
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden")
    pg.wait_for_timeout(600)
    back, old = json.loads(pg.evaluate(STATE)), json.loads(was)
    assert back["pres"] == old["pres"] and back["at"] == old["at"], \
        _diff(was, pg.evaluate(STATE))


def test_the_charts_numbers_keep_their_own_undo_and_the_chart(open_deck):
    """The chart's numbers sit beside the canvas, not over it: keys typed
    in them are their own -- Ctrl+Z in a cell undoes the typing in the
    cell -- and a key on one of their buttons does not reach the chart
    they are the numbers of."""
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('.annot-layer').click()")
    pg.evaluate("document.getElementById('dc-chart').click()")
    # the gallery of types, then the numbers
    pg.wait_for_selector("#chart-gallery .ck-tile")
    pg.click("#chart-gallery .ck-tile[data-kind='bar']")
    pg.wait_for_function("!!document.getElementById('chart-data')")
    pg.wait_for_timeout(500)
    annots = pg.evaluate("SemApp.deckAnnots()")
    assert annots[-1]["k"] == "chart"
    n = len(annots)
    cell = "#chart-data .cd-in:not([disabled]):not(.cd-head)"
    pg.click(cell)
    was = pg.evaluate(f"document.querySelector({json.dumps(cell)}).value")
    pg.keyboard.press("End")
    pg.keyboard.type("x")
    assert pg.evaluate(
        f"document.querySelector({json.dumps(cell)}).value") == was + "x"
    # Ctrl+Z here is the cell's: the letter goes, the chart stays
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(250)
    assert pg.evaluate(
        f"document.querySelector({json.dumps(cell)}).value") == was
    assert len(pg.evaluate("SemApp.deckAnnots()")) == n
    assert pg.evaluate("!!document.getElementById('chart-data')")
    # a key on a button of the numbers stops there
    pg.evaluate(WATCH)
    state = pg.evaluate(STATE)
    pg.evaluate("document.querySelector('#chart-data .cd-mode').focus()")
    assert pg.evaluate("document.activeElement.tagName") == "BUTTON"
    for key in ("Delete", "Backspace", "ArrowDown", "PageDown", "Control+d",
                "Control+z"):
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(250)
    assert pg.evaluate(STATE) == state, _diff(state, pg.evaluate(STATE))
    assert pg.evaluate("window.__heard") == []
    assert len(pg.evaluate("SemApp.deckAnnots()")) == n
    # Escape closes the numbers
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.evaluate("!!document.getElementById('chart-data')"
                           "&&!document.getElementById('chart-data').hidden")
