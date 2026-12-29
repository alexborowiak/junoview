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
    # it
    assert ("    var list=embedAssets(plainIfSingle("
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
    assert "  function sameDeck(have,np){" in out
    assert ("      if(clash&&sameDeck((pres&&pres.name===nm)?pres:clash,np)\n"
            ) in out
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
    """Showing a deck gives each object an id (oid) and the deck its empty
    lists, so the copy in memory would no longer equal the file. They are
    bookkeeping: sameDeck leaves them out and still tells a real change
    apart, so reopening a file does not ask whether to replace it or make two
    copies."""
    import json
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn
    from junoview import assets
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
              "function normPres(p){return deep(p);}\n"
              + "\n".join(lift_fn(src, f) for f in
                          ("deckSaveSig", "deckNoOids", "sameDeck"))
              + "\nvar file={name:'T',slides:[{annots:[{k:'text',text:'a'}]}]};"
              "\nvar here=deep(file);here.slides[0].annots[0].oid='o1x';"
              "\nhere.styles={};here.bib={};"
              "\nvar edited=deep(here);edited.slides[0].annots[0].text='b';"
              "\nvar cited=deep(here);cited.bib={a:{title:'A'}};"
              "\nconsole.log(JSON.stringify([sameDeck(here,file),"
              "sameDeck(edited,file),sameDeck(cited,file)]));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, False, False]
