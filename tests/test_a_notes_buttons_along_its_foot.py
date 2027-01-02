"""This note's options are buttons along the foot of an open note.

Add (a link, a field, a picture, a drawing, checkboxes), then This note:
Pin, Colour, Labels, Date, Type, Collapse and Other names, each a button
that says what the note has. This note puts them away and brings them
back. What the buttons are is a function over the note, run here; the
foot, the Format bar on a note's words and the ribbon's colours are driven
in a real browser (JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import center, click
from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from test_notes_rows_in_a_browser import PAGE, _files, _page

# the same site and browser as the notes' rows suite (its fixtures, by name)
site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DOWN, LEFT, RIGHT = chr(0x25BE), chr(0x25C2), chr(0x25B8)


def _run(expr: str, pref: str = ""):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    deck = assets.deck_js()
    # the colours, and what the browser was last told, stand in for the page
    script = ("function jnDueSay(d){return 'on '+d;}\n"
              "function jnPref(k,d){return " + json.dumps(pref) + "||d||'';}\n"
              + lift_fn(deck, "jnColors") + "\n" + lift_fn(deck, "jnColor")
              + "\n" + lift_fn(deck, "jnOptRows") + "\n"
              + lift_var(deck, "JN_OPTS_ROOM") + "\n"
              + lift_fn(deck, "jnOptsOpen")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_the_buttons_say_what_the_note_has():
    rows = _run("jnOptRows({id:'a',title:'T'},true)")
    assert [r[0] for r in rows] == ["pin", "color", "labels", "due", "type",
                                    "fold", "names"]
    assert [r[2] for r in rows] == [
        "Pin", "Colour " + DOWN, "Labels " + DOWN,
        "Reminder " + DOWN,
        "Type " + DOWN, "Collapse", "Other names"]
    # Pin, Reminder and Collapse are switches, off on a plain note
    assert [r[3] for r in rows] == [False, None, None, False, None, False,
                                    None]
    assert rows[1][4] == "A colour for this note"
    # a note with a pin, a colour, a date, collapsed
    rows = _run("jnOptRows({id:'a',pin:1,color:'green',due:'2030-01-02',"
                "fold:1},true)")
    assert [r[3] for r in rows] == [True, None, None, True, None, True, None]
    assert rows[0][4].startswith("This note is pinned to the top.")
    assert rows[1][4] == ("This note is green. Click to change the colour of the note")
    assert "on 2030-01-02" in rows[3][4]
    assert rows[5][4].startswith("Show the whole note on the board")
    # a page with no types to give has no Type
    assert [r[0] for r in _run("jnOptRows({id:'a'},false)")] == [
        "pin", "color", "labels", "due", "fold", "names"]


def test_the_buttons_are_out_where_there_is_room_until_one_is_chosen():
    # nothing chosen yet: out, except on a note too narrow for a row of them
    assert _run("[jnOptsOpen(0),jnOptsOpen(720),jnOptsOpen(330)]") == [
        True, True, False]
    # what was chosen stands, whatever the width
    assert _run("[jnOptsOpen(720),jnOptsOpen(330)]", "shut") == [False, False]
    assert _run("[jnOptsOpen(720),jnOptsOpen(330)]", "open") == [True, True]


def test_the_foot_and_where_the_ribbon_stands():
    deck = assets.deck_js()
    acts = lift_fn(deck, "jnEditor")
    # Add first, then This note and its buttons, then a row of its own
    assert "function(b){addMenu(b);},'jn-ed-add'));" in acts
    assert "function(){act('opts');},'jn-ed-opts');" in acts
    assert "acts.appendChild(jnEl('span','jn-ed-brk'));" in acts
    # a pin redraws the foot, so its button says so
    assert "commit(true);drawActs();" in lift_fn(acts, "togglePin")
    css = assets.deck_css()
    assert ".jn-ed-brk{flex:0 0 100%;height:0;}" in css
    # the ribbon has no group for the open note, and stands over its shade
    assert "rbn-jncards" not in assets.load("html/deck.html")
    # (that note's shade alone: Edit types and a drawing wear its class,
    # and cover the ribbon, over the note too)
    assert (".deck.editing:has(>#jn-modal):not(:has(>.jn-modal~.jn-modal))\n"
            "  >:is(.edit-tools,.strip-all){z-index:220;}") in css
    # Text style and Highlight are a note's words' too
    assert "'#fmt-txcolwrap'," in lift_var(deck, "JN_TX_CTL")
    # ...in Colour, which a note's Home has beside Font
    assert (".deck:is(.kind-logbook,.kind-notes) #edit-tools "
            ".rbn-colourgrp{order:1;}") in css
    assert "#fmt-highlightwrap,#fmt-hlquick{display:none;}" not in css
    assert ".deck.kind-notes .mini-tb{display:none!important;}" not in css
    # the deck's Link is not a note's words'
    assert "if(lk) lk.hidden=miniOwn;" in lift_fn(deck, "miniSync")


def test_a_cell_comes_with_the_buttons_in_it():
    """showFmt hides a cell of the ribbon as well as its buttons, so what
    brings Outdent back while a note is written brings its cell too."""
    deck = assets.deck_js()
    ids = re.findall(r"'#([\w-]+)'", lift_var(deck, "JN_TX_CTL"))
    assert "fmt-outdent" in ids and len(ids) > 30
    html = assets.deck_html()
    cells = re.findall(r'<span class="rbn-cell[^"]*" id="([\w-]+)"', html)
    assert "tx-list-levels" in cells
    for cell in cells:
        inside = html.split(f'id="{cell}"')[1].split("</span>")[0]
        mine = set(re.findall(r'id="([\w-]+)"', inside)) & set(ids)
        if mine and f"show('#{cell}'" in deck:
            assert cell in ids, (cell, sorted(mine))


FOOT = """() => [...document.querySelectorAll('.jn-modal .jn-ed-acts .jn-btn')]
  .filter(b=>b.offsetParent).map(b=>b.textContent.trim())"""
TOPS = """() => {const o={};document.querySelectorAll('.jn-modal .jn-ed-acts .jn-btn')
  .forEach(b=>{if(b.offsetParent) o[b.textContent.trim()]=Math.round(
    b.getBoundingClientRect().top);});return o;}"""
BODY = "document.querySelector('.jn-modal .jn-ed-body').innerHTML"
# highlight a word of the open note's text, by the word
PICK = """(word) => {const b=document.querySelector('.jn-modal .jn-ed-body');
  if(b._beginEdit&&!b.isContentEditable) b._beginEdit();b.focus();
  const w=document.createTreeWalker(b,4);let n;
  while((n=w.nextNode())){const i=n.nodeValue.indexOf(word);
    if(i<0) continue;
    const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+word.length);
    const s=getSelection();s.removeAllRanges();s.addRange(r);return true;}
  return false;}"""
# is the thing at the middle of `sel` itself, or under something else?
ON_TOP = """(sel) => {const e=document.querySelector(sel);
  if(!e||!e.getClientRects().length) return false;
  const r=e.getBoundingClientRect();
  const t=document.elementFromPoint(r.left+r.width/2,r.top+Math.min(
    r.height/2,40));
  return !!t&&e.contains(t);}"""


def _notes(pg):
    return {n["id"]: n for n in pg.evaluate(f"SemApp.notesOf('{PAGE}')")}


def _open_note(pg, nid):
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    pg.wait_for_function("!!document.querySelector('.jn-modal .jn-ed-body')",
                         timeout=5000)
    time.sleep(.5)


def _pick(pg, word):
    assert pg.evaluate(PICK, word), word
    time.sleep(.6)


@in_a_browser
def test_this_notes_buttons_are_along_its_foot(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    _open_note(pg, "k1")
    assert pg.evaluate(FOOT) == [
        "Add " + DOWN, "This note " + LEFT, "Pin", "Colour " + DOWN,
        "Labels " + DOWN,
        "Reminder " + DOWN, "Type " + DOWN, "Collapse",
        "Other names", "Archive", "Copy or delete " + DOWN,
        "Open as page", "Close"]
    # the buttons are a column down the note's right, beside its words, in
    # that order from the top, Close at the foot
    tops = pg.evaluate(TOPS)
    order = ["Add " + DOWN, "Pin", "Other names", "Archive", "Close"]
    assert [tops[k] for k in order] == sorted(tops[k] for k in order), tops
    assert pg.evaluate("""() => {
      const a=document.querySelector('.jn-modal .jn-ed-acts'),
        w=document.querySelector('.jn-modal .jn-ed-in');
      return a.getBoundingClientRect().left>=w.getBoundingClientRect().right-1;
    }""")
    # the note's colour, from its own button, which wears it
    click(pg, ".jn-modal .jn-o-color")
    click(pg, '.jn-colors .jn-sw[title="Green"]')
    assert _notes(pg)["k1"].get("color") == "green"
    assert pg.evaluate("getComputedStyle(document.querySelector('.jn-modal "
                       ".jn-o-color .jn-o-sw')).backgroundColor") \
        == "rgb(79, 168, 90)"
    assert "This note is green" in pg.evaluate(
        "document.querySelector('.jn-modal .jn-o-color').title")
    # Pin and Collapse say so
    click(pg, ".jn-modal .jn-o-pin")
    click(pg, ".jn-modal .jn-o-fold")
    pressed = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-o"
                          "[aria-pressed]')].map(b=>b.textContent.trim()+':'"
                          "+b.getAttribute('aria-pressed'))")
    assert pressed == ["Pin:true", "Reminder " + DOWN + ":false",
                       "Collapse:true"]
    n = _notes(pg)["k1"]
    assert n.get("pin") == 1 and n.get("fold") == 1, n
    # Other names: the line under the title, with the keys in it
    click(pg, ".jn-modal .jn-o-names")
    assert pg.evaluate("(e=>!e.hidden&&document.activeElement===e)("
                       "document.querySelector('.jn-modal .jn-ed-alias'))")
    # Add holds what is put in the note, and nothing else
    click(pg, ".jn-modal .jn-ed-add")
    rows = pg.evaluate("[...document.querySelectorAll('.jn-addmenu button')]"
                       ".map(b=>b.textContent.trim())")
    assert rows == ["Link to note", "Field", "Picture", "Drawing",
                    "Checkboxes"]
    whole = pg.evaluate("(m=>m.scrollHeight<=m.clientHeight+1)("
                        "document.querySelector('.jn-addmenu'))")
    assert whole, "Add's rows are cut off"
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # This note puts its buttons away: a shorter column, and the next note opened
    # has them away too
    click(pg, ".jn-modal .jn-ed-opts")
    shut = ["Add " + DOWN, "This note " + RIGHT, "Archive",
            "Copy or delete " + DOWN, "Open as page", "Close"]
    assert pg.evaluate(FOOT) == shut
    tops = pg.evaluate(TOPS)
    assert [tops[k] for k in shut] == sorted(set(tops.values())), tops
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-opts')"
                       ".getAttribute('aria-expanded')") == "false"
    pg.keyboard.press("Escape")
    time.sleep(.6)
    _open_note(pg, "k2")
    assert pg.evaluate(FOOT) == shut
    click(pg, ".jn-modal .jn-ed-opts")
    assert pg.evaluate(FOOT)[2:4] == ["Pin", "Colour " + DOWN]
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_a_notes_words_take_the_format_bar_and_every_colour(
        browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    # (the bubble first, as a browser new to Junoview has it)
    pg.evaluate("localStorage.removeItem('jv-mini-pin')")
    _open_note(pg, "k2")
    # the ribbon: Text style and Highlight for the words, no group for the
    # note
    _pick(pg, "words")
    shown = pg.evaluate("['fmt-txcol-btn','fmt-highlight','fmt-txquick',"
                        "'fmt-hlquick'].filter(i=>document.getElementById(i)"
                        ".getClientRects().length)")
    assert shown == ["fmt-txcol-btn", "fmt-highlight", "fmt-txquick",
                     "fmt-hlquick"]
    # highlighted words bring the Format bubble, over the note; it opens
    # the bar, the words still highlighted
    assert pg.evaluate(ON_TOP, "#mini-bubble")
    click(pg, "#mini-bubble")
    assert pg.evaluate(ON_TOP, "#mini-tb")
    assert pg.evaluate("String(getSelection())") == "words"
    assert pg.evaluate("document.querySelector('#mini-tb .mini-link').hidden")
    assert not pg.evaluate("document.querySelector('#mini-tb .mini-lbrow')"
                           ".hidden")
    click(pg, "#mini-tb .mini-b")
    assert "<b>words</b>" in pg.evaluate(BODY)
    # a size typed for words that are already a run of their own (bold):
    # the run keeps what it is, and the words stay highlighted
    c = center(pg, "#mini-tb .mini-szin")
    pg.mouse.dblclick(c[0], c[1])
    time.sleep(.3)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("22")
    pg.keyboard.press("Enter")
    time.sleep(.6)
    assert '<b><span style="font-size: 2em;">words</span></b>' \
        in pg.evaluate(BODY)
    assert pg.evaluate("String(getSelection())") == "words"
    assert not pg.evaluate("document.getElementById('mini-tb').hidden")
    # the ribbon's menus open over the note's shade: every text colour...
    _pick(pg, "another")
    click(pg, "#fmt-txcol-btn")
    assert pg.evaluate(ON_TOP, "#fmt-txcol-menu")
    click(pg, '#fmt-txcol-menu .sw[title="Red"]')
    assert '<span style="color: rgb(229, 72, 77);">another</span>' \
        in pg.evaluate(BODY)
    # ...and Highlight, which opens on Highlight
    _pick(pg, "line")
    click(pg, "#fmt-highlight")
    tabs = pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu "
                       ".sw-target')].map(b=>b.textContent+(b.classList"
                       ".contains('on')?'*':''))")
    assert tabs == ["Text", "Highlight*"]
    click(pg, '#fmt-txcol-menu .sw[title="Amber"]')
    amber = re.compile(r'<span data-hl="1" style="background-color: '
                       r'rgb\(240, 168, 72\);">line</span>')
    assert amber.search(pg.evaluate(BODY)), pg.evaluate(BODY)
    # a theme colour is that colour from then on: a note is in no
    # presentation, whose theme could change it
    _pick(pg, "of")
    click(pg, "#fmt-highlight")
    click(pg, "#fmt-txcol-menu .sw-tok")
    _pick(pg, "And")
    click(pg, "#fmt-case-btn")
    assert pg.evaluate(ON_TOP, "#fmt-case-menu")
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.keyboard.press("Escape")
    time.sleep(.8)
    kept = _notes(pg)["k2"].get("html", "")
    assert "font-size: 2em" in kept and amber.search(kept), kept
    # both are plain markers, as the note's card draws them
    assert kept.count('data-hl="1"') == 2, kept
    assert "data-hs" not in kept and "@" not in kept, kept
    assert pg.evaluate(
        "[...document.querySelectorAll('#deck-notes .jn-card[data-id=k2] "
        "[data-hl]')].map(e=>e.textContent+getComputedStyle(e)"
        ".backgroundColor)")[0] == "linergb(240, 168, 72)"
    assert not errors, errors
    ctx.close()
