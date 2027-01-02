"""The rail lists what is open; Recents and the library are doors.

The rail is a tab list, like the notebook strip above it, not built from
every saved deck, draft and deck embedded in an open notebook. The folders
live in the library dialog.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_the_presentations_label_is_simple_and_has_the_two_doors():
    html = assets.page_template()
    assert '<div class="pr-label">Presentations</div>' in html
    # one button: Recents and All opened the same dialog, which every
    # button calls All presentations. (Recents' button is kept, never shown,
    # while the editor's part still wires it.)
    assert 'id="pr-library"' in html
    door = html[html.index('id="pr-library"'):]
    door = door[:door.index("</button>")]
    # words plus icons, never icon-only
    assert '<span class="pr-t">All presentations</span>' in door
    assert '<i data-ic="open"></i>' in door
    assert '<span class="pr-t">Recents</span>' not in html
    gone = html[html.index('id="pr-recent"'):]
    gone = gone[:gone.index("</button>")]
    assert " hidden" in gone and 'aria-hidden="true"' in gone
    assert "#pr-recent[hidden]{display:none!important;}" in \
        assets.load("css/app.css").replace(
            "#pr-servers[hidden],#pr-recent[hidden]",
            "#pr-recent[hidden]")


def test_the_open_list_is_per_tab_and_survives_a_reload(out):
    assert "  var OPEN_PRES_KEY='sempres-open:'+SCOPE;" in out
    assert "try{return sessionStorage.getItem(k);}" in lift_fn(out, "ssGet")
    assert "  function openPresentationNames(){" in out
    assert "  function noteSessionOpen(name){" in out
    assert "  function closeOpenPresentation(name){" in out
    # opening a deck or choosing any kind of presentation marks it open;
    # a rename follows it; a delete forgets it
    assert ("    noteSessionOpen(name);\n"
            "    if(typeof renderDeckPresentationDrawer") in out
    assert "    noteSessionOpen(nm);" in out
    assert "    renameOpenPresentation(oldName,newName);" in out
    assert ("    closeOpenPresentation(name);\n"
            "    if(typeof renderDeckPresentationDrawer") in out


def test_the_rail_is_built_from_the_open_list_not_the_library(out):
    # The shared row factory now also supplies the ordinary top tabs, so
    # its close path deliberately lives just before renderPresTabs().
    start = out.index("  function presentationTabNames(editing){")
    body = out[start:out.index("  var newFoldBtn=", start)]
    assert "openPresentationNames()" in body
    assert "draftNames()" not in body
    assert "explicitFolders()" not in body
    assert "draggable" not in body
    # the x closes the row; it does not delete the presentation
    assert "del.title='Close “'+lbl.textContent+'”';" \
        in body
    assert "closeOpenPresentation(nm);" in body
    assert "deletePresByName" not in body
    assert "none.textContent='nothing open';" in body


def test_the_library_took_the_folders_and_the_filing(out):
    assert "  function hubFolderHead(f,count){" in out
    assert "  function hubDropBoot(){" in out
    assert "    hubDropBoot();" in out
    start = out.index("  function renderPresentationHub(){")
    body = out[start:out.index("  function hubDropBoot(){", start)]
    assert ("explicitFolders().forEach(function(f){"
            "folders[f]=[];order.push(f);});") in body
    assert "allHost.appendChild(hubFolderHead(f,folders[f].length));" in body
    assert "b.draggable=true;" in body
    # the rail's Folder row opens the library's own form
    assert ("  if(newFoldBtn) newFoldBtn.addEventListener('click',function(){\n"
            "    if(window.SemApp&&window.SemApp.deckNewFolder)") in out


def test_the_presenting_drawer_lists_the_other_open_presentations(out):
    """The list is named first and then walked, so the deck's own name can
    lead it even before notePresentationOpen has run; the row that is not
    yours still switches to it."""
    start = out.index("  function renderDeckPresentationDrawer(){")
    body = out[start:out.index("  /* the dock menu:", start)]
    assert "    var names=!c.pres?[]:openPresentationNames()" in body
    assert ("    if(c.pres&&!bn&&pres&&pres.name&&names.indexOf(pres.name)<0)\n"
            "      names.unshift(pres.name);") in body
    assert "      names.forEach(function(nm){" in body
    assert ("mine?'You are in this file':drawerEnds(nm)\n"
            "            ?'End the show and go to “'+nm+'”'"
            ":'Switch to “'+nm+'”',") in body


def test_the_css_for_doors_and_library_folders(out):
    assert ".pr-door{color:#69788a;font-size:11.5px;padding:7px 10px;}" in out
    assert ".pr-none{padding:6px 10px;color:#4e5f70;font:11px var(--sans);" in out
    assert ".presentation-hub-folder{display:flex;align-items:center;gap:7px;" in out
    assert ".presentation-hub-folder.dropping{border-color:var(--cyan);" in out
    assert ".presentation-hub-list.dropping-root{outline:2px dashed" in out
    # the rail's folder styling went with the folders
    assert ".pr-folder{" not in out
    assert ".pr-fctrl" not in out
