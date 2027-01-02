"""Six controls that looked live and did nothing.

The common shape: the button is there, the click lands, and nothing happens
or something says it happened.

* **The eye on a pinned cell.** The pinned short-circuit must not strip
  `cell-off` along with the filter classes, or the pass after a press takes
  it off again. A pin is about the filters; the eye is a deliberate press.
* **Undo of a custom slide layout.** `histRestore`'s key list must include
  `pres.layouts`, which `histState` snapshots, or Ctrl+Z cannot undo making
  or deleting a layout.
* **`validate_deck` and layouts.** `layouts` is written by the layout
  builder, carried by `normPres` and named by `as_presentations`, so it
  must be in `DECK_KEYS` or the schema calls a first-class key unknown.
* **The autosave menu's closer.** It must not test an undeclared `wrap` in a
  strict IIFE. `overlayShow` already registers the menu with the single
  overlay owner, which closes it on an outside click and on Escape.
* **Import success.** `lsSet` returns a boolean so that `importDeckText`
  can tell when nothing was stored. Once the draft budget is full the toast
  must not claim the presentations were kept, or switch to a deck that is
  not stored.
* **Opening a deck in Firefox or Safari.** The `<input type=file>` fallback
  must not set `saveTarget='file'` on the promise that the first Save asks
  where: asking requires a save picker, which those browsers lack, so Save
  and autosave would do nothing and say nothing.
"""

from __future__ import annotations

from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS


def test_the_eye_still_works_on_a_pinned_cell():
    app = assets.app_js()
    pinned = app.split("        if(c.classList.contains('is-pinned')")[1]
    pinned = pinned.split("          return;")[0]
    assert "var poff=c.classList.contains('cell-off');" in pinned
    assert "c.classList.toggle('is-hidden',poff);" in pinned
    # the filter classes are still cleared, which is the point of the
    # short-circuit (filt-gone marks a card a filter removed)
    assert "c.classList.remove('collapsed','expanded','filt-gone');"         in pinned
    assert "'cell-off','collapsed'" not in pinned


def test_undo_reaches_a_custom_slide_layout():
    deck = assets.deck_js()
    state = deck.split("  function histState(keys){")[1].split("\n  function ")[0]
    assert "layouts:pres.layouts||[]" in state
    restore = deck.split("  function histRestore(")[1].split("\n  function ")[0]
    assert "'layouts'" in restore, "histRestore must read back what it saves"


def test_the_schema_knows_about_layouts():
    assert "layouts" in DECK_KEYS
    kind, blurb = DECK_KEYS["layouts"]
    assert kind is list
    assert "layout" in blurb.lower()
    # the table in DECK-FORMAT.md and the code agree -- there is a test
    # for that pairing already; this just pins that the row exists
    import pathlib
    doc = (pathlib.Path(__file__).resolve().parents[1] / "DECK-FORMAT.md"
           ).read_text(encoding="utf-8")
    assert "| `layouts` | list |" in doc


def test_the_autosave_menu_has_no_dead_outside_click_closer():
    deck = assets.deck_js()
    assert "if(!menu.hidden&&wrap&&!wrap.contains(e.target)) close();});" not in deck
    # the overlay owner it delegates to is still how it opens
    assert "build();overlayShow(btn,menu);floatMenu(btn,menu);" in deck


def test_import_counts_only_what_was_actually_stored():
    deck = assets.deck_js()
    fn = deck.split("  function importDeckText(")[1].split("\n  function ")[0]
    # the store's answer is still read, and a deck that did not fit is not
    # counted as stored: it opens from the object in hand instead of being
    # refused, and the toast says which happened
    assert "var kept=draftSet(nm,JSON.stringify(np),true);" in fn
    assert "var imported=0,dropped=0,first=null,loose=null;" in fn
    assert ("if(!silent&&!quiet&&!loose){\n"
            "        loose={name:nm,pres:np,kept:false};imported++;}") in fn
    # ...and says so rather than reporting a clean success
    assert "did not fit in " in fn
    assert "This browser is full." in fn
    assert "toast('Opened “'+first.name+'”'" in fn


def test_a_browser_with_no_save_picker_is_not_told_it_has_one():
    deck = assets.deck_js()
    fallback = deck.split("    fi.addEventListener('change',function(){")[1]
    fallback = fallback.split("  })();")[0]
    assert "        if(canPickFile){" in fallback
    assert "          setTarget('file');" in fallback
    assert "          setTarget('browser');" in fallback
    assert "toast('Opened. Kept only in this browser. File › " in fallback
    # the guard that made saveTarget='file' unreachable but silent now
    # lives in the default, and in each deck's home
    assert "    if(t==='file'&&!canPickFile) t='browser';" in deck
    assert "    if(m==='file'&&!canPickFile&&!fileHandles[nm]) m='';" in deck
