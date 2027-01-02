"""``junoview`` in a terminal: one plain line for what it cannot do.

No traceback for a file that is not there, a folder, a damaged notebook or
an output that cannot be written; the line names the file; and nothing that
is being read is ever written over.
"""

from __future__ import annotations

import json

import pytest

from junoview import cli
from junoview.notebook.loader import DeckFileError, load_doc
from junoview.notebook.sources import doc_from_bytes

NB = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {},
     "source": ["# Hello"]}]}
DECK = {"junoview": 1, "presentations": [{"name": "Talk", "slides": [
    {"layout": "blank", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 50, "text": "Words"}]}]}]}


@pytest.fixture
def here(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "nb.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    (tmp_path / "talk.junoview.html").write_text(json.dumps(DECK),
                                                 encoding="utf-8")
    (tmp_path / "broken.ipynb").write_text('{"cells": [', encoding="utf-8")
    (tmp_path / "words.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "odd.json").write_text('{"x": 1}', encoding="utf-8")
    (tmp_path / "out").mkdir()
    return tmp_path


def _run(capsys, *args):
    code = cli.main([str(a) for a in args])
    got = capsys.readouterr()
    assert "Traceback" not in got.err
    return code, got.out.strip(), got.err.strip()


@pytest.mark.parametrize("args, says", [
    (["missing.ipynb"], "error: missing.ipynb not found"),
    (["out"], "error: out is a folder. To open it in the app: "
              "junoview --app out"),
    (["broken.ipynb"], "error: broken.ipynb could not be read: "
                       "Expecting value: line 1 column 12 (char 11)"),
    (["nb.ipynb", "broken.ipynb"], "error: broken.ipynb could not be read: "
                                   "Expecting value: line 1 column 12 "
                                   "(char 11)"),
    (["nb.ipynb", "--deck", "missing.json"],
     "error: missing.json could not be read: No such file or directory"),
    (["nb.ipynb", "--deck", "words.txt"],
     "error: words.txt could not be read: Expecting value: line 1 column 1 "
     "(char 0)"),
    (["nb.ipynb", "--deck", "odd.json"],
     "error: odd.json holds no presentation"),
    (["nb.ipynb", "-o", "nowhere/x.html"],
     "error: nowhere/x.html could not be written: No such file or "
     "directory"),
    (["--embed-deck", "missing.json", "nb.ipynb"],
     "error: missing.json could not be read: No such file or directory"),
])
def test_one_line_that_names_the_file(here, capsys, args, says):
    was = (here / "nb.ipynb").read_bytes()
    code, out, err = _run(capsys, *args)
    assert (code, out) == (1, "")
    assert err.replace("\\", "/") == says
    assert (here / "nb.ipynb").read_bytes() == was


def test_a_saved_presentation_is_not_written_over(here, capsys):
    """Its own name, with .html for its ending, is its own name."""
    talk = here / "talk.junoview.html"
    was = talk.read_bytes()
    code, _, err = _run(capsys, talk.name)
    assert code == 1 and "is a saved presentation, not a notebook" in err
    assert talk.read_bytes() == was
    # nor any other file that is being read, whatever its name
    page = here / "notes.html"
    page.write_text("# Some notes", encoding="utf-8")
    code, _, err = _run(capsys, page.name)
    assert code == 1 and "is one of the files being read" in err
    assert page.read_text(encoding="utf-8") == "# Some notes"
    deck = here / "nb.html"
    deck.write_bytes(was)
    code, _, err = _run(capsys, "nb.ipynb", "--deck", "nb.html")
    assert code == 1 and deck.read_bytes() == was


def test_a_folder_is_where_the_page_goes(here, capsys):
    code, out, _ = _run(capsys, "nb.ipynb", "-o", "out")
    assert code == 0 and out.startswith("wrote out")
    assert (here / "out" / "nb.html").is_file()
    assert not (here / "nb.html").exists()


def test_a_folder_opens_in_the_app_as_its_own(here, monkeypatch):
    """`junoview --app thesis` works in thesis, and opens no tab for it."""
    asked = []
    monkeypatch.setattr(cli, "run_app",
                        lambda root, pre, **kw: asked.append((root, pre)) or 0)
    assert cli.main(["--app", "out"]) == 0
    assert cli.main(["--app", "out", "nb.ipynb"]) == 0
    assert cli.main(["--app", "nb.ipynb"]) == 0
    roots = [(r.name, [p.name for p in pre]) for r, pre in asked]
    assert roots == [("out", []), ("out", ["nb.ipynb"]), ("", ["nb.ipynb"])]


def test_the_deck_file_at_fault_is_the_one_named(here):
    (here / "nb.deck.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(DeckFileError, match="nb.deck.json could not be"):
        load_doc(here / "nb.ipynb")


def test_what_only_looks_like_a_notebook_says_what_it_is():
    """GitHub's page for a notebook, saved in place of the notebook."""
    page = b"<!DOCTYPE html>\n<html lang='en'><body>...</body></html>"
    with pytest.raises(ValueError, match="this is a web page"):
        doc_from_bytes("n.ipynb", page)
    for other in (b"{}", b"[]", b'{"presentations": []}'):
        with pytest.raises(ValueError, match="this is not a notebook"):
            doc_from_bytes("n.ipynb", other)


def test_a_notebook_whose_cells_are_gone_still_opens():
    doc = doc_from_bytes("n.ipynb", json.dumps(
        {"nbformat": 4, "metadata": {}}).encode())
    assert doc.sections == [] or not any(s.items for s in doc.sections)
