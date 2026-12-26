"""Two windows on one project, and the guard that stops one eating the
other.

Every tab autosaves its entire view of every presentation 1.2s after each
keystroke. Without the revision check that is a whole-array replace with no
version, so a second window left open on the same project continuously
overwrites the first: a deck created or renamed in tab A vanishes the
moment tab B types a character, and a delete in one tab is resurrected by
the other depending on typing order.

This is pure Python (no browser, no JS, no fixture bigger than a dict).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from junoview.server.state import _PROJECT_FILE, StaleWrite, _AppState


def _deck(name: str) -> dict:
    return {"name": name, "slides": [{"annots": []}]}


def test_a_first_save_takes_and_bumps_the_revision(tmp_path: Path):
    st = _AppState(tmp_path)
    assert st.revision == 0
    assert st.save_presentations([_deck("a")], rev=0) == 1
    assert [p["name"] for p in st.presentations] == ["a"]


def test_a_stale_save_is_refused_rather_than_applied(tmp_path: Path):
    """The whole point: the second window must not win by being second."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("from tab A")], rev=0)

    with pytest.raises(StaleWrite):
        st.save_presentations([_deck("from tab B")], rev=0)

    assert [p["name"] for p in st.presentations] == ["from tab A"]
    assert st.revision == 1


def test_the_refusal_carries_what_is_actually_stored(tmp_path: Path):
    """A 409 that only said "no" would leave the client with nothing to
    merge against, so the exception hands back the current revision and
    the current presentations -- which is exactly what the route puts in
    the body."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("winner")], rev=0)

    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([_deck("loser")], rev=0)

    assert caught.value.revision == 1
    assert [p["name"] for p in caught.value.presentations] == ["winner"]
    assert "stale write" in str(caught.value)


def test_a_client_that_re_reads_can_then_write(tmp_path: Path):
    """The recovery path. Refusing forever would be its own bug."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("a")], rev=0)
    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([_deck("b")], rev=0)
    assert st.save_presentations([_deck("b")], rev=caught.value.revision) == 2
    assert [p["name"] for p in st.presentations] == ["b"]


def test_a_page_that_never_reloaded_still_saves(tmp_path: Path):
    """`rev` absent means "do not check", deliberately: an older page
    still sitting in a tab kept its previous behaviour rather than being
    broken by the fix."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("a")], rev=0)
    assert st.save_presentations([_deck("b")], rev=None) == 2
    assert [p["name"] for p in st.presentations] == ["b"]


def test_every_accepted_write_reaches_the_project_file(tmp_path: Path):
    """And a refused one does not. The file is the thing that survives a
    restart, so a guard that only protected memory would protect
    nothing."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("kept")], rev=0)
    with pytest.raises(StaleWrite):
        st.save_presentations([_deck("dropped")], rev=0)

    saved = json.loads((tmp_path / _PROJECT_FILE).read_text(encoding="utf-8"))
    names = [p["name"] for p in saved.get("presentations", [])]
    assert names == ["kept"]


def test_the_revision_survives_nothing_but_the_process(tmp_path: Path):
    """The revision is per-run session state, not a file field: two
    windows of one app are what it arbitrates, and a restart has no other
    window to disagree with. Pinned because reading it back would look
    like an improvement and would reject the first save after a restart.
    """
    st = _AppState(tmp_path)
    st.save_presentations([_deck("a")], rev=0)
    assert st.revision == 1

    again = _AppState(tmp_path)
    assert again.revision == 0
    assert [p["name"] for p in again.presentations] == ["a"]
    assert again.save_presentations([_deck("b")], rev=0) == 1


def test_the_route_answers_409_and_hands_the_merge_material_back():
    """The wire half, read rather than driven.

    The /api/save branch is four lines inline in do_POST, which needs a
    live socket to call; extracting it purely to test it would be a
    refactor this task did not ask for. So this pins the shape instead
    and says so: a 409 rather than a silent overwrite, carrying `rev` and
    `presentations`, and `rev` absent meaning "do not check". The
    behaviour those four lines wrap is covered above, against the real
    object.
    """
    src = (Path(__file__).resolve().parent.parent / "src" / "junoview"
           / "server" / "routes.py").read_text(encoding="utf-8")
    assert "except StaleWrite as stale:" in src
    assert ('{"error": "stale", "rev": stale.revision,' in src
            and '"presentations": stale.presentations,' in src
            and '"changed": stale.changed}' in src)
    assert "409" in src
    assert "rev if isinstance(rev, int) else None" in src


def _outside(tmp_path: Path, *names: str) -> None:
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": [_deck(n) for n in names], "open": [],
         "recent": []}), encoding="utf-8")


def test_a_project_file_changed_outside_is_merged_not_written_over(
        tmp_path: Path):
    """A synced folder or a git pull changes the file under the app."""
    st = _AppState(tmp_path)
    rev = st.save_presentations([_deck("mine")], rev=0)
    _outside(tmp_path, "mine", "from the other laptop")
    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([_deck("mine"), _deck("new")], rev=rev)
    assert [p["name"] for p in caught.value.presentations] == [
        "mine", "from the other laptop"]
    # opening a notebook writes the file too, and keeps what is in it
    _outside(tmp_path, "a third")
    st.note_open(tmp_path / "x.ipynb")
    d = json.loads((tmp_path / _PROJECT_FILE).read_text(encoding="utf-8"))
    assert [p["name"] for p in d["presentations"]] == ["a third"]


def test_a_damaged_project_file_is_kept_beside_the_new_one(tmp_path: Path):
    (tmp_path / _PROJECT_FILE).write_text('{"presentations": [{"na',
                                          encoding="utf-8")
    st = _AppState(tmp_path)
    st.save_presentations([_deck("new")], rev=0)
    kept = tmp_path / "junoview_project.damaged.json"
    assert kept.read_text(encoding="utf-8") == '{"presentations": [{"na'


def test_half_an_emoji_does_not_empty_the_project_file(tmp_path: Path):
    """Text cut in the middle of an emoji is something UTF-8 cannot hold."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("a"), _deck("cut \ud83d")], rev=0)
    again = _AppState(tmp_path)
    assert [p["name"] for p in again.presentations] == ["a", "cut \ud83d"]


def _refuse(monkeypatch, tmp_path: Path) -> None:
    def refuse(path, text):
        raise PermissionError(13, "held by something else", str(path))
    monkeypatch.setattr("junoview.server.state.replace_text", refuse)


def test_a_save_that_failed_is_not_taken_for_one_that_landed(
        tmp_path: Path, monkeypatch):
    st = _AppState(tmp_path)
    rev = st.save_presentations([_deck("a")], rev=0)
    with monkeypatch.context() as m:
        _refuse(m, tmp_path)
        for _ in range(2):      # the second is the page trying again
            with pytest.raises(PermissionError):
                st.save_presentations([_deck("b")], rev=rev)
        # a notebook still opens and closes
        st.note_open("x.ipynb")
        assert st.open == ["x.ipynb"]
        st.note_close("x.ipynb")
    st.save_presentations([_deck("b")], rev=rev)
    assert [p["name"] for p in _AppState(tmp_path).presentations] == ["b"]


def test_a_project_file_held_when_the_app_starts_is_read_before_a_write(
        tmp_path: Path, monkeypatch):
    first = _AppState(tmp_path)
    first.save_presentations([_deck("kept")], rev=0)
    first.note_open("x.ipynb")
    real = Path.read_bytes

    def held(self):
        if self.name == _PROJECT_FILE:
            raise PermissionError(13, "held")
        return real(self)
    monkeypatch.setattr(Path, "read_bytes", held)
    st = _AppState(tmp_path)
    with pytest.raises(PermissionError):
        st.save_presentations([_deck("new")], rev=0)
    monkeypatch.setattr(Path, "read_bytes", real)
    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([_deck("new")], rev=0)
    assert [p["name"] for p in caught.value.presentations] == ["kept"]
    assert st.recent == ["x.ipynb"]


def test_a_project_file_broken_while_open_is_kept(tmp_path: Path):
    """A git pull that stops on a conflict leaves its marks in the file."""
    st = _AppState(tmp_path)
    rev = st.save_presentations([_deck("a")], rev=0)
    for n, name in enumerate(("junoview_project.damaged.json",
                              "junoview_project.damaged-2.json")):
        broken = f"<<<<<<< HEAD {n}"
        (tmp_path / _PROJECT_FILE).write_text(broken, encoding="utf-8")
        rev = st.save_presentations([_deck(f"b{n}")], rev=rev)
        assert (tmp_path / name).read_text(encoding="utf-8") == broken
        assert st.notes[n].endswith("It is kept as " + name)
    assert [p["name"] for p in _AppState(tmp_path).presentations] == ["b1"]


def test_a_refusal_says_which_presentations_changed_and_when(tmp_path: Path):
    """What tells a presentation two windows have both changed from one
    only the window asking has."""
    st = _AppState(tmp_path)
    st.save_presentations([_deck("a"), _deck("b")], rev=0)
    b2 = {**_deck("b"), "notes": "x"}
    st.save_presentations([_deck("a"), b2], rev=1)
    # the figures' copies, sent later, are no change to what it says
    st.save_presentations([{**_deck("a"), "emb": {"r": {"html": "x"}}}, b2],
                          rev=2)
    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([], rev=0)
    assert caught.value.changed == {"a": 1, "b": 2}
    # one changed in the file from outside
    _outside(tmp_path, "a", "c")
    with pytest.raises(StaleWrite) as caught:
        st.save_presentations([], rev=3)
    assert caught.value.changed == {"a": 1, "b": 2, "c": 4}


def test_a_deck_with_half_an_emoji_goes_into_its_notebook(tmp_path: Path):
    from junoview.notebook.presentations import embed_deck
    nb, deck = tmp_path / "n.ipynb", tmp_path / "d.json"
    nb.write_text('{"cells": [], "metadata": {}}', encoding="utf-8")
    deck.write_text(json.dumps({"presentations": [
        {"name": "cut \ud83d", "slides": [{"title": "t"}]}]}),
        encoding="utf-8")
    embed_deck(nb, deck)
    held = json.loads(nb.read_text(encoding="utf-8"))
    assert held["metadata"]["semantic"]["presentations"][0]["name"] == (
        "cut \ud83d")
