"""Your arrangement, remembered. Hidden cells, filter state, sizes and scroll
position are snapshotted per notebook and restored on the way back, by one
snapshot builder that also feeds custom views. Refreshing a notebook is the
hard case and one test straddles it deliberately: it must bust the CDN cache
to re-read the file and restore the view state across the swap, so the
URL-layer asserts sit here next to the state ones they exist to serve.
"""

from __future__ import annotations

import json
import re
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from junoview.notebook.loader import _cache_bust, deck_sidecars, load_doc
from junoview.notebook.sources import SOURCE_SUFFIXES
from junoview.server.state import _PROJECT_FILE, _AppState


def test_layout_snapshot_records_hidden_heads_and_feed_sizers(out):
    """Hidden headings are part of the saved layout, like every other
    view setting -- and so are the two feed-wide sizers."""
    # read off the notebook's index when it has one
    assert "secsHeadOff:secsWith('sec-headoff')" in out
    assert "(keep.secsHeadOff||[]).forEach" in out
    assert "st.secsHeadOff||[]" in out
    # the two feed-wide sizers are layout too
    assert "st.figall=APP.getFigAll?APP.getFigAll():1;" in out
    assert "st.mdall=APP.getMdAll?APP.getMdAll():1;" in out
    assert "if(APP.setFigAll) APP.setFigAll(st.figall||1);" in out
    assert "if(APP.setMdAll) APP.setMdAll(st.mdall||1);" in out
    # One snapshot builder feeds both the layout cache and a custom view
    assert "function layoutSnapshot" in out and "function applySnapshot" in out
    assert "APP.layoutSnapshot=layoutSnapshot;" in out
    assert "APP.applySnapshot=function(stem,st)" in out


def test_layout_and_tab_identity_remembered_per_notebook(out):
    """YOUR LAYOUT is remembered per notebook (hidden cells, hidden and
    collapsed sections, tree/raw mode, and the whole filter setup) --
    including the size you set on an individual figure.

    A tab opened at a commit keeps the notebook's name, with the short hash
    underneath -- not a "-2" suffix.
    """
    assert "function saveLayout" in out and "function loadLayout" in out
    assert "'junoview:layout:'" in out
    # …including the size you set on an individual figure
    assert "st.figs={}" in out and "c.style.setProperty('--fz'" in out
    assert "else loadLayout(shell,stem," in out
    assert "function scheduleSaveLayout" in out
    # a tab opened at a commit keeps the notebook's name, with the short
    # hash underneath — not a "-2" suffix
    assert "vs.className='tab-ver'" in out and ".tab-t.tab-t-ver" in out
    assert "sh.label||stem" in out


def test_refresh_busts_cdn_cache_and_preserves_view_state(out):
    """GitHub raw fetches bust the CDN cache (server + web builds; the raw
    CDN otherwise serves stale content for minutes), and a notebook
    refresh keeps the VIEW: hidden cells/sections, collapsed sections,
    tree/raw mode and scroll all survive the shell swap
    """
    assert _cache_bust("https://raw.githubusercontent.com/a/b/c.ipynb"
                       ).startswith(
        "https://raw.githubusercontent.com/a/b/c.ipynb?jvr=")
    assert _cache_bust("https://example.com/n.ipynb") \
        == "https://example.com/n.ipynb"
    assert "cache:'no-store'" in out and "jvr='+Date.now()" in out
    assert "function captureViewState" in out
    assert "function restoreViewState" in out
    assert "APP.mountShellHTML=mountShellHTML" in out


@pytest.mark.parametrize("tail,sent,section", [
    ("", "?jvr=N", ""),
    ("#section", "?jvr=N", "section"),
    ("?x=1", "?x=1&jvr=N", ""),
    ("?x=1#section", "?x=1&jvr=N", "section"),
    # a ? in the section is the section's, not a query
    ("#a?b", "?jvr=N", "a?b"),
])
def test_the_cache_is_busted_in_what_is_sent(tail, sent, section):
    """The cache-busting parameter goes in what is sent, not on the end of
    the whole address. After a #section it would be part of the section,
    which no request carries, and a refresh would keep getting the cached
    notebook."""
    base = "https://raw.githubusercontent.com/a/b/main/n.ipynb"
    got = urllib.parse.urlsplit(_cache_bust(base + tail))
    assert got.fragment == section
    assert re.sub(r"jvr=\d+", "jvr=N", got._replace(fragment="").geturl()) \
        == base + sent
    # what urllib puts in the request line
    asked = urllib.request.Request(_cache_bust(base + tail)).selector
    assert re.search(r"[?&]jvr=\d+$", asked)


def test_save_target_picker_replaces_download_json(out):
    """SAVE location: a "Saved to:" picker (project / browser / a remembered
    .junoview file) instead of an unexplained "Download JSON".

    The friendlier names replaced the JSON-speak outright, so the old
    wording must not survive anywhere on the page.
    """
    assert 'id="dc-target"' in out and 'id="target-menu"' in out
    # it says where, and changes only the default folder
    assert 'id="sv-where"' in out and 'id="tg-folder"' in out
    assert "function renderTargetBtn" in out and "function setTarget" in out
    assert "showSaveFilePicker" in out and "'.junoview.html'" in out
    # the friendlier names replaced the JSON-speak
    assert "Download a copy" in out and "Open a .junoview" in out
    assert "Download JSON" not in out and "Load deck" not in out


def test_picked_save_file_remembered_across_visits(out):
    """The picked file is remembered across visits (handle in IndexedDB), and
    permission is re-asked rather than assumed."""
    assert "indexedDB.open('junoview'" in out and "function idbPut" in out
    assert "function permAsk" in out and "function saveToFile" in out


def test_sidecar_junoview_file_auto_loads(tmp_path):
    """A .junoview next to the notebook auto-loads like the old sidecar."""
    _p = tmp_path / "talk.ipynb"
    _p.write_text(json.dumps({"cells": [
        {"cell_type": "code", "source": "x=1", "outputs": []}]}),
        encoding="utf-8")
    _p.with_suffix(".junoview").write_text(json.dumps(
        {"junoview": 1, "presentations": [
            {"name": "from sidecar", "slides": []}]}),
        encoding="utf-8")
    _sc = load_doc(_p)
    assert [p["name"] for p in _sc.presentations] == ["from sidecar"]


def _deck_file(p, name):
    p.write_text(json.dumps({"junoview": 1, "presentations": [
        {"name": name, "slides": []}]}), encoding="utf-8")


def _source_file(p):
    p.write_text(json.dumps({"cells": [], "metadata": {}})
                 if p.suffix == ".ipynb" else "words\n", encoding="utf-8")


def test_a_source_does_not_load_another_sources_deck(tmp_path):
    """Every kind of source keeps its own deck.

    A deck is stored under the source's full name, so a.md beside b.md and
    b.junoview each open their own deck, and a deck named after itself
    still loads beside any of them."""
    for suffix in SOURCE_SUFFIXES:
        here = tmp_path / suffix[1:]
        here.mkdir()
        mine, theirs = here / "a.md", here / ("b" + suffix)
        _source_file(mine)
        _source_file(theirs)
        _deck_file(here / "b.junoview", "b's deck")
        assert deck_sidecars(mine) == ([], True), suffix
        assert deck_sidecars(theirs) == ([here / "b.junoview"], False)
        _deck_file(here / "Lab meeting.junoview", "Lab meeting")
        _deck_file(here / "Poster.junoview.html", "Poster")
        assert deck_sidecars(mine)[0] == [here / "Lab meeting.junoview",
                                          here / "Poster.junoview.html"]


def test_a_source_and_a_deck_of_one_name_are_each_others(tmp_path):
    """Two sources of one name share the deck of that name, as before:
    a.md is not "another source" to a.csv."""
    for n in ("a.md", "a.csv"):
        _source_file(tmp_path / n)
    _deck_file(tmp_path / "a.junoview", "a's deck")
    for n in ("a.md", "a.csv"):
        assert [p["name"] for p in load_doc(tmp_path / n).presentations] \
            == ["a's deck"]


def test_a_junoview_folder_is_not_a_deck_beside_a_notebook(tmp_path):
    """A .junoview may be a folder (a project). One named after the
    notebook, or named anything at all beside it, must not be read as a
    deck file or stop the notebook loading."""
    nb = tmp_path / "notes.ipynb"
    _source_file(nb)
    (tmp_path / "notes.junoview").mkdir()
    (tmp_path / "My project.junoview").mkdir()
    (tmp_path / "Old.junoview.html").mkdir()
    assert deck_sidecars(nb) == ([], True)
    assert load_doc(nb).presentations == []
    # and the next name the notebook's own deck may have is still looked
    # for, past the folder
    _deck_file(tmp_path / "notes.deck.json", "mine")
    assert [p["name"] for p in load_doc(nb).presentations] == ["mine"]


def test_a_deck_nobody_can_read_does_not_stop_the_notebook(
        tmp_path, monkeypatch):
    """A stray deck file is skipped when it is broken; one that cannot be
    READ (a sync client's placeholder, no permission) is skipped too. The
    one asked for by name still says so."""
    nb = tmp_path / "notes.ipynb"
    _source_file(nb)
    _deck_file(tmp_path / "Lab meeting.junoview", "Lab meeting")
    _deck_file(tmp_path / "Locked.junoview", "Locked")
    real = Path.read_text

    def locked(self, *a, **kw):
        if self.name == "Locked.junoview":
            raise PermissionError(13, "Permission denied")
        return real(self, *a, **kw)
    monkeypatch.setattr(Path, "read_text", locked)
    assert [p["name"] for p in load_doc(nb).presentations] \
        == ["Lab meeting"]
    with pytest.raises(ValueError, match="^Locked.junoview could not be "
                                         "read: Permission denied$"):
        load_doc(nb, deck_path=tmp_path / "Locked.junoview")


def test_saved_file_is_a_browser_openable_html_wrapper(out, tmp_path):
    """The saved file is a real HTML page with the JSON inside it.

    A bare-JSON .junoview is a dead end on disk: double-clicking asks the
    OS to pick an app and nothing says what the file is. Saved as
    name.junoview.html the OS opens a browser, and the page identifies
    itself: the Junoview logo, the name, what it holds, how to open it.

    Checked against the browser's actual output: the captured download
    parses through deck_json, and a talk.junoview.html sidecar auto-loads
    next to talk.ipynb.
    """
    from junoview.notebook.loader import deck_json

    assert "function junoviewFileHtml(d,fname,how){" in out
    assert "function parseDeckText(txt){" in out
    # Both writers write the wrapper; the project save stays raw JSON.  The
    # picker freezes its text before the asynchronous write so history can
    # record exactly the bytes that reached disk.
    picker = out[out.index("function saveToFile(silent){"):
                 out.index("/* Says where the save goes, never which file. The filename"
                           " is the")]
    assert "fileText=junoviewFileHtml(undefined,undefined,{member:member});" in picker
    assert "w.write(fileText)" in picker
    assert picker.index(
        "fileText=junoviewFileHtml(undefined,undefined,{member:member});"
    ) < picker.index(
        "w.write(fileText)"
    )
    assert "new Blob([junoviewFileHtml()],{type:'text/html'});" in out
    # the download and the picker both carry the openable double suffix
    assert "+'.junoview.html';" in out
    assert "+'.junoview.html'," in out
    # `<` is escaped inside the JSON so no saved text, even a text box that
    # literally says </script>, can close the data block early. Only where
    # it could (deckScriptSafe: before "/", "!" and "script"), not six
    # bytes for every "<"; tests/test_a_saved_file_writes_each_picture_once.py
    # runs it
    assert ":deckFileText(fszOpts({hist:1,safe:1,swap:swap}),d);" in out
    assert ("return safe?deckScriptSafe(head)+deckScriptSafe(tail)"
            ":head+tail;") in out
    assert "return safe?deckScriptSafe(text):text;" in out
    assert ("return json.replace(/<" + chr(92) + "//g,'<" + 2 * chr(92)
            + "/')") in out
    assert (".replace(/<(?=!|script)/gi,'" + 2 * chr(92)
            + "u003c');") in out
    # the importer unwraps before parsing, so both forms open
    assert "var obj=parseDeckText(txt);" in out
    # ...and the Python loader does the same, probing the new sidecar
    # name first
    assert deck_json(json.dumps({"junoview": 1, "presentations": []}))
    _nb = tmp_path / "talk.ipynb"
    _nb.write_text(json.dumps({"cells": [
        {"cell_type": "code", "source": "x=1", "outputs": []}]}),
        encoding="utf-8")
    (tmp_path / "talk.junoview.html").write_text(
        '<!doctype html><html><body>'
        '<script type="application/json" id="junoview-data">'
        + json.dumps({"junoview": 1, "presentations": [
            {"name": "from html sidecar", "slides": []}]})
        + '</script></body></html>', encoding="utf-8")
    _doc = load_doc(_nb)
    assert [p["name"] for p in _doc.presentations] == ["from html sidecar"]


def test_legacy_project_filenames_still_load():
    """Project file renamed to junoview_project.json, but an existing
    plotline_project.json (or older semantic_project.json) still loads."""
    assert _PROJECT_FILE == "junoview_project.json"
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "plotline_project.json").write_text(
            '{"presentations": [{"name": "legacy", "slides": []}]}',
            encoding="utf-8")
        proj = _AppState(Path(td))
        assert [p["name"] for p in proj.presentations] == ["legacy"]
