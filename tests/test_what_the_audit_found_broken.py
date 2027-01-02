"""Five deck-editor faults, each pinned here.

Each was confirmed against the code, and two were confirmed in a browser.
They are unrelated to each other; what they share is that substring checks
alone passed through all five.

1. **Save wrote back to the wrong file.** `openDeckFile` stored the
   handle it had just been given under the key `'deckFile'`, which
   nothing ever reads; the restore path reads `HKEY`. So the opened file was
   forgotten on the next visit, and any handle left under `HKEY` by an
   earlier Save-as was restored and became the live target while
   `saveTarget` was still `'file'`, so the first autosave after a reload
   wrote this deck into that other file.

2. **Undo deleted the masters.** `histRestore` carries `masters` in its
   delete-what-is-absent list, but `histState` never saved it, so
   `d.masters` was always undefined and every restore took the
   `delete pres.masters` branch. One Ctrl+Z after any edit destroyed the
   whole registry while every slide kept its `mast` tag pointing at
   nothing, and the loss went into the draft.

3. **Hovering a swatch collapsed a multi-selection.** `pvRender` (the
   live colour preview) called `selectAnnot(l,selAnnot)`, which with no
   additive flag does `selSet=groupMembers(s,idx)`, that is `[idx]` for
   anything ungrouped. Selecting three shapes and moving the pointer over a
   swatch dropped two of them, and the click that followed recoloured only
   the survivor.

4. **The ribbon gallery threw every time it opened.**
   `openRibbonGallery` called `rbnOverflowNotice(bar)` with `bar` never
   declared; the IIFE is strict, so it threw before its last two
   statements ran and neither listener was attached. Opening the gallery
   logged `Uncaught ReferenceError: bar is not defined` and Escape left
   all 9 cards on screen. Escape handling cannot live anywhere else, as
   the comment on `rbnGalleryKey` says.

5. **Recolouring text on page 2 overwrote page 1.** `colorSelection`
   assigned `a.text`/`a.html` directly while every other writer of a
   text box's words goes through `textPage`/`textPageSet` bound to
   `textAt(s,a)`, the page the box is turned to. Colouring a run on page
   two of a multi-page text box wrote page two's words over page one, and
   autosave persisted it.
"""

from __future__ import annotations

from junoview import assets


def test_an_opened_file_is_remembered_under_the_key_that_is_read():
    deck = assets.deck_js()
    # through bindFile, which writes HKEY for whichever entry point bound it
    assert "            bindFile(pres.name,h);" in deck
    assert ("    if(h){idbPut(HKEY,h).catch(function(){});"
            "lsSet(HNKEY,fileFor,true);}") in deck
    # the key nothing read is gone
    assert "idbPut('deckFile'" not in deck
    # ...and HKEY is still what the restore path reads
    assert "  var HKEY='deck:'+SCOPE;" in deck
    assert "idbGet(HKEY).then(function(h){" in deck


def test_undo_keeps_the_masters():
    deck = assets.deck_js()
    state = deck.split("  function histState(keys){")[1].split("\n  function ")[0]
    assert "masters:" in state, "histState must serialise the registry"
    # empty-is-null, like its neighbours: opening the Masters panel
    # creates pres.masters={} lazily and must not record a phantom step
    assert ("      masters:(pres.masters&&Object.keys(pres.masters).length)\n"
            "        ?pres.masters:null,") in deck
    # the restore side still clears what is absent -- that half was right
    restore = deck.split("  function histRestore(")[1].split("\n  function ")[0]
    assert "'masters'" in restore


def test_a_colour_preview_does_not_rewrite_the_selection():
    deck = assets.deck_js()
    pv = deck.split("  function pvRender(){")[1].split("\n  function ")[0]
    assert "selectAnnot(" not in pv, "selectAnnot rewrites selSet"
    assert "paintSel(l);" in pv
    assert "showFmt();" in pv
    # the same pair fmtApply uses when it has more than one target
    assert "  function paintSel(layer){" in deck
    assert "  function showFmt(){" in deck


def test_the_ribbon_gallery_resolves_its_own_bar():
    deck = assets.deck_js()
    assert "    rbnOverflowNotice($('#edit-tools'));" in deck
    gal = deck.split("  function openRibbonGallery(){")[1].split("\n  function ")[0]
    # other callers pass a `bar` they have actually declared; this one
    # never did, which is the whole bug
    assert "rbnOverflowNotice(bar)" not in gal
    # the two listeners that never got attached while it threw
    assert "window.addEventListener('resize',rbnGalleryPlace);" in gal
    assert "document.addEventListener('keydown',rbnGalleryKey,true);" in gal


def test_recolouring_a_run_writes_to_the_page_you_are_on():
    deck = assets.deck_js()
    fn = deck.split("  function colorSelection(col){")[1].split("\n  function ")[0]
    assert "paraCommit(a,n,el);" in fn
    # the direct page-one assignment is gone
    assert "a.text=el.innerText;" not in fn
    assert "var n=textAt(s,a); if(!(n>0)) n=0;" in fn
    # textAt is what the renderer binds the editor to, so the two agree
    assert "  function textAt(s,a){" in deck
    assert "  function textPageSet(a,n,t,h){" in deck
