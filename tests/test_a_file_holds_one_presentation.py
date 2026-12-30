"""A .junoview file holds one presentation.

A saved file carries the deck it was saved from, named after it. Opening a
file of a deck that is already here, unchanged, opens that deck instead of
minting a copy. A file of several decks (an older bundle) goes into the
library without binding to any of them. A single-deck file's stem names the
deck through the Open route too.

Driven with a fake File System Access API: Save writes a file of one deck,
opening it again mints nothing, and a two-deck bundle opened twice leaves the
library at the same two names, unbound.
"""

from __future__ import annotations


def test_the_file_is_this_deck_only(out):
    # the deck on screen unless another is named
    assert "  function filePresentations(d){" in out
    assert "    var cp=deep(d||pres);delete cp.origin;" in out
    # the list is built first, so the web page can leave the comments out of
    # it. The copies are looked up by the figures' whole refs, as the slide
    # on screen does, and the refs made short after that
    assert ("    var list=plainIfSingle(embedAssets("
            "filePresentations(d)));") in out
    assert "    var list=plainIfSingle(filePresentations(d));" in out
    # a list's file (a binder's download) is named after its last deck, and
    # one deck's after itself
    assert "    var main=Array.isArray(d)?d[d.length-1]:d;" in out
    assert "    var nm=main.name||APP.order[0]||'presentation';" in out
    assert "    var name=esc(nm);" in out
    assert "plainIfSingle(mergedPresentations())" not in out
    # the project file is still the whole library
    assert "    var merged=mergedPresentations(!silent);" in out


def test_the_same_deck_is_not_a_new_deck(out):
    assert "  function sameDeck(have,np,older){" in out
    # the one on screen is compared as it is there, not its kept copy
    assert "      if(clash&&sameDeck(evrHere(nm),np)\n" in out
    assert ("    return (pres&&pres.name===nm)?pres:"
            "(draftGet(nm)||savedByName(nm)||null);") in out
    assert "  function fileDeckCount(txt){" in out


def test_a_bundle_opens_into_the_browser_unbound(out):
    assert "  function bundleOpened(n,name){" in out
    assert "            if(bundleOpened(n,f.name||'')) return;" in out
    assert "        if(bundleOpened(n,nm)) return;" in out
    # ...and a remembered one is let go before an autosave can shrink it
    assert "  function dropBundleHandle(txt,forName){" in out
    assert "    if(dropBundleHandle(txt,forName)) return false;" in out
    assert ("          if(fileDeckCount(txt)>1){dropBundleHandle(txt,nm);"
            "return true;}") in out


def test_the_opened_file_names_the_deck(out):
    # openDeckHandles does the per-file work
    fn = out.split("  function openDeckHandles(hs){")[1].split("\n  }")[0]
    assert "            followFileName();" in fn


def test_reopening_a_file_is_the_same_deck_though_its_objects_got_ids():
    """Showing a deck gives each object an id (oid), a slide one that has
    none (sid), a picture a name (cap) and the deck its empty lists, so the
    copy in memory would no longer equal the file, and a style's record can
    be left with nothing in it. They are bookkeeping: sameDeck leaves them
    out and still tells a real change apart, so reopening a file does not
    ask whether to replace it or make two copies. A name a caption uses is
    what ties the two, and two slides with ids are two slides."""
    import json
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn, store_js
    from junoview import assets
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    script = (store_js() + "function normPres(p){return deep(p);}\n"
              + "\n".join(lift_fn(src, f) for f in
                          ("deckSaveSig", "histCapsUsed", "deckNoOids",
                           "mgBare", "histBare", "sameDeck"))
              + "\nvar file={name:'T',slides:[{annots:[{k:'text',text:'a'}]}]};"
              "\nvar here=deep(file);here.slides[0].annots[0].oid='o1x';"
              "\nhere.styles={};here.bib={};"
              "\nvar edited=deep(here);edited.slides[0].annots[0].text='b';"
              "\nvar cited=deep(here);cited.bib={a:{title:'A'}};"
              "\nvar bare=deep(here);bare.styles={title:{}};"
              "\nvar styled=deep(here);styled.styles={title:{b:1}};"
              "\nvar named=deep(here);named.slides[0].annots[0].cap='f1';"
              "\nvar tied=deep(named);"
              "tied.slides[0].annots.push({k:'text',capOf:'f1'});"
              "\nvar loose=deep(tied);delete loose.slides[0].annots[0].cap;"
              "\nvar shown=deep(here);shown.slides[0].sid='s1';"
              "\nvar other=deep(here);other.slides[0].sid='s2';"
              "\nconsole.log(JSON.stringify([sameDeck(here,file),"
              "sameDeck(edited,file),sameDeck(cited,file),"
              "sameDeck(bare,file),sameDeck(styled,file),"
              "sameDeck(named,file),sameDeck(tied,loose),"
              "sameDeck(shown,file),sameDeck(file,shown),"
              "sameDeck(shown,other)]));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, False, False, True, False, True, False, True, True, False]


def test_a_title_slide_is_read_with_the_places_of_its_texts():
    """Where a title and a subtitle stand, when the file does not say, is
    filled in as the file is read and not as the slide is drawn. So a file
    that was only looked at is still the same deck. Moving the title is a
    change."""
    import pytest

    from helpers_js import js_engine, lift_fn, lift_var, run_json, store_js
    from junoview import assets
    if js_engine() is None:
        pytest.skip("no node or VS Code Electron on this machine")
    src = assets.deck_js()
    got = run_json(store_js() + lift_var(src, "ANN_WORDS") + "\n".join(
        lift_fn(src, f) for f in (
            "normPres", "isObj", "fileObjs", "fileWords", "annRead",
            "advSec", "advAutoNorm", "titleProps", "deckSaveSig",
            "histCapsUsed", "deckNoOids", "mgBare", "histBare",
            "sameDeck")) + """
      var PRESETS={},BUILTIN_STYLE_IDS=[],LAYOUTBYID={},
        file={name:'T',slides:[{layout:'title',title:'Part two'},
          {layout:'title',title:'x',tprops:{x:20,y:30,size:4}}]},
        here=normPres(file),read=JSON.stringify(here);
      /* drawn */
      here.slides.forEach(function(s){titleProps(s,'t');titleProps(s,'s');});
      var moved=normPres(here);moved.slides[0].tprops.x=30;
      console.log(JSON.stringify([here.slides.map(function(s){
          return [s.tprops,s.sprops];}),JSON.stringify(here)===read,
        sameDeck(here,normPres(file)),sameDeck(moved,normPres(file))]));""")
    title, sub = {"x": 50, "y": 42, "size": 6}, {
        "x": 50, "y": 58, "size": 2.6, "color": "@quiet"}
    assert got[0] == [[title, sub], [{"x": 20, "y": 30, "size": 4}, sub]]
    assert got[1:] == [True, True, False]
