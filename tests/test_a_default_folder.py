"""Saving is local by default, into a folder you pick once.

With a stubbed directory picker: choosing a folder creates
`<deck name>.junoview.html` in it, writes a real Junoview file and switches
the destination to the Talks folder. Every later autosave writes the file
without a dialog. Forgetting the folder restores the row and clears the
stored name.
"""

from __future__ import annotations

from junoview import assets


def test_the_folder_is_remembered_like_the_file(out):
    assert "  var DKEY='deckdir:'+SCOPE;" in out
    assert "  var DNKEY='semopts:'+SCOPE+':savedirname';" in out
    assert "  var canPickDir=!!window.showDirectoryPicker;" in out
    assert "  var deckDir=null,deckDirName=lsGet(DNKEY)||'';" in out
    assert "  function pickSaveFolder(){" in out
    assert ("    return window.showDirectoryPicker({mode:'readwrite',\n"
            "      id:'junoview-decks'}).then(function(d){") in out
    assert "      idbPut(DKEY,d).catch(function(){});" in out
    # restored on the next visit, whether or not the browser lets the handle
    # be written yet; it is kept only when readable, or a new browser
    # session would have no folder and Save would open a file dialog
    boot = out.split("    idbGet(DKEY).then(function(d){")[1] \
        .split("    }).catch(function(){});")[0]
    assert "      deckDir=d;deckDirName=d.name||deckDirName;" in boot
    assert "permReadOK" not in boot


def test_a_remembered_folder_makes_local_the_default(out):
    """The folder is the default save place for every deck that has none of
    its own. The deck on screen follows its own record.

    defaultSaveTarget reads the folder's remembered name instead of writing
    TGKEY when the handle comes back, which would override an explicit
    "This browser" choice."""
    assert ("    var t=lsGet(TGKEY)||(APP.mode==='app'?'project'\n"
            "      :deckDirName?'file':'browser');") in out
    assert "lsSet(TGKEY,'file')" not in out
    assert "      var home0=deckHomeOf((pres&&pres.name)||'');" in out


def test_junoview_makes_its_own_file_in_there(out):
    assert "  function deckFileName(nm){" in out
    assert ("    return (n?deviceSafe(n):'presentation')"
            "+'.junoview.html';") in out
    assert "  function folderFile(silent,nm){" in out
    # the file is named for the deck that asked
    assert "    var fn=deckFileName(nm);" in out
    assert "      return deckDir.getFileHandle(fn,{create:true})" in out
    # the handle source: the one it has, else the folder, else ask
    assert ("    var op=(fileHandle?Promise.resolve(fileHandle)\n"
            "      :(deckDir?folderFile(silent)\n"
            "        :(silent?Promise.resolve(null):pickSaveFile())))") in out
    # an autosave can create a file but never opens a dialog; it says why
    # on the readout before standing down
    assert ("    if(!fileHandle&&!deckDir&&silent){\n"
            "      fileWaits='pick';status();\n"
            "      return Promise.resolve(false);") in out
    assert ("    return (silent?permOK(deckDir):permAsk(deckDir))"
            ".then(function(ok){") in out


def test_a_new_folder_drops_the_old_file(out):
    """Otherwise the next save writes the file you just moved away from.
    Only a deck with no place of its own moves in; one with a file, or in
    the project file, stays (see test_where_this_file_saves_in_a_browser)."""
    # one binding call, which also forgets the remembered handle
    assert ("      bindFile(pres.name,null);\n"
            "      setTarget('file');") in out
    assert "    else {idbDel(HKEY).catch(function(){});lsDel(HNKEY);}" in out


def test_choosing_the_folder_has_one_implementation(out):
    """The first-run prompt shares chooseSaveFolder with the menu row's
    click handler instead of holding a second copy."""
    assert "  function chooseSaveFolder(none){" in out
    # Save's entry point to it
    assert ("if(fd) fd.addEventListener('click',function(){close();"
            "chooseSaveFolder();});") in out
    # the places a file may be kept are written once, and the folder among
    # them goes through chooseSaveFolder wherever it is picked: the
    # question asked on its own, and the one a new file asks
    assert ("if(canPickDir) l.push(['folder','A folder on this computer',"
            in out)
    assert "    else if(k==='folder') chooseSaveFolder(function(){" in out


def test_the_menu_names_the_folder_and_can_undo_it():
    html = assets.deck_html()
    # Save's menu says where the deck is saved, and its one change is the
    # default folder
    assert 'id="tg-folder"' in html and 'id="sv-where"' in html
    for gone in ("tg-folder-forget", "tg-folder-other", "tg-file",
                 "tg-pick", "tg-browser"):
        assert f'id="{gone}"' not in html, gone
    out = assets.deck_js()
    # rows of label, value and Change
    assert "var fdw=deckDirName?'Change':'Choose';" in out
    assert "var dsay=deckDirName||'None';" in out
    assert 'id="sv-name"' in html
    # the destination readout names it, since that is the useful half
    assert "      return deckDirName?('Your '+deckDirName+' folder')" in out


def test_the_full_browser_names_the_fix(out):
    """The toast states the fact and offers the one action that saves the
    work now. The folder is a row in the save-where prompt, and its "?"
    explains why."""
    assert ("      toast('Not saved: the browser is full. File \\u203a Download '"
            "\n        +'a copy',11000);") in out
