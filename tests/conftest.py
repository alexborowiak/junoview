"""Shared fixtures.

The demo notebook below is the one the old ``--self-test`` built inline: small,
but shaped to exercise the awkward cases -- a figure with a caption and a
declared dependency, a cell whose output is a repr *and* an image, a figure with
two panels, a function definition with no output, and a markdown cell carrying
hostile HTML.

The fixtures are named ``nb``, ``doc`` and ``out`` because the assertions that
became this suite were written against exactly those names.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import socketserver
import sys
from pathlib import Path

import pytest

from junoview.notebook.parser import parse_notebook
from junoview.render.page import render_html

# The opt-in browser suites import playwright.sync_api. Where Playwright is
# not installed, tests/pwshim stands in for it over CDP and a local Edge or
# Chrome; where it is installed, it wins.
PWSHIM = Path(__file__).with_name("pwshim")
if (os.environ.get("JUNOVIEW_BROWSER_TESTS") == "1"
        and importlib.util.find_spec("playwright") is None):
    sys.path.insert(0, str(PWSHIM))

# The browser suites' own little servers: Windows refuses a connection past
# the five Python lets wait, and a page that loses one of its scripts that
# way has no editor
socketserver.TCPServer.request_queue_size = 128

# The quick tier, `pytest -m quick`: about half a minute that says whether
# anything is gone (every control still there, every script parses) and
# whether the core still holds (the notebook read, the page drawn, the
# deck's file format, saving and undo). Everything else is the full run,
# `pytest`; the browser suites are the thorough run (CONTRIBUTING.md).
QUICK = {
    "test_features_are_still_there.py",
    "test_js_contract.py",
    "test_characterization.py",
    "test_packaging.py",
    "test_design_rules.py",
    "test_deck_schema.py",
    "test_deck_schema_parity.py",
    "test_cell_classification.py",
    "test_directive_shorthand.py",
    "test_provenance.py",
    "test_slide_editor.py",
    "test_editor_correctness.py",
    "test_the_obvious_thing_happens.py",
    "test_nothing_behind_two_clicks.py",
    "test_saving_does_only_what_changed.py",
    "test_undo_stays_with_its_file.py",
    "test_cross_references.py",
}


def pytest_ignore_collect(collection_path, config):
    """With -m quick, do not even import the other files: collecting all
    of them takes longer than running the quick ones."""
    if (config.getoption("markexpr", "") == "quick"
            and collection_path.suffix == ".py"
            and collection_path.name.startswith("test_")
            and collection_path.name not in QUICK):
        return True
    return None


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.path.name in QUICK:
            item.add_marker(pytest.mark.quick)


_DEMO_NOTEBOOK = {
    "metadata": {"semantic": {"presentations": [
        {"name": "demo", "slides": [
            {"layout": "halves", "panes": ["clim", "cell:md1"]},
        ]},
    ]}},
    "cells": [
        {"cell_type": "markdown", "source": "# Demo analysis"},
        {"cell_type": "markdown", "source": "## Dataset"},
        {"cell_type": "markdown", "id": "md1",
         "source": "The anomaly is $z' = z - \\bar{z}$.\n\n- point one\n- point **two**"},
        {"cell_type": "code", "id": "c-load",
         "source": "#| display: metric\n#| id: load\n#| title: Load grid\nprint('shape (40, 80)')",
         "outputs": [{"output_type": "stream", "name": "stdout",
                      "text": "shape (40, 80)\n"}]},
        {"cell_type": "code", "id": "c-clim",
         "source": "#| display: figure\n#| id: clim\n#| depends: load\n#| title: Climatology\n#| caption: Note the ridge.\nplot()",
         "outputs": []},
        {"cell_type": "code", "id": "c-mixed",
         "source": "#| id: mixed\n#| title: Repr then plot\nds",
         "outputs": [
             {"output_type": "display_data",
              "data": {"text/html": "<div class='xr-a'>xarray</div>"}},
             {"output_type": "display_data",
              "data": {"image/png": "aGk="}}]},
        {"cell_type": "code", "id": "c-prep",
         "source": "#| title: Open dataset\nds = open_thing()",
         "outputs": []},
        {"cell_type": "code", "id": "c-fig2",
         "source": "#| display: figure\n#| id: fig2\n#| title: Second figure\nplot(ds)",
         "outputs": []},
        {"cell_type": "code", "id": "c-two",
         "source": "#| display: figure\n#| id: two\n#| title: Two panels\nplot(); plot()",
         "outputs": [
             {"output_type": "display_data",
              "data": {"image/png": "aGk="}},
             {"output_type": "display_data",
              "data": {"image/png": "aGk="}}]},
        {"cell_type": "code", "id": "c-fn",
         "source": "def rescale(arr):\n    return arr / arr.max()",
         "outputs": []},
        {"cell_type": "code", "id": "c-one",
         "source": "result = rescale(data)",
         "outputs": []},
        {"cell_type": "markdown", "id": "md-html",
         "source": "<h1 style='color:cyan'> Universal </h1>\n\n"
                   "plain paragraph\n\n"
                   "<div style='color:cyan'>styled block</div>\n\n"
                   "<script>alert(1)</script>\n\n"
                   "<a href='javascript:alert(2)'>x</a>"},
    ],
}


@pytest.fixture(autouse=True)
def _exports_stay_out_of_downloads(tmp_path_factory, monkeypatch):
    """The app's server writes an export into the Downloads folder of whoever
    runs it, so a test that presses an export would leave a file there. A
    server a test starts is in this process: it writes to a folder of the
    test's own."""
    routes = sys.modules.get("junoview.server.routes")
    if routes is None:
        from junoview.server import routes
    kept: list = []

    def folder():
        if not kept:
            kept.append(tmp_path_factory.mktemp("exports"))
        return kept[0]

    monkeypatch.setattr(routes, "export_folder", folder)


@pytest.fixture
def nb() -> dict:
    """The demo notebook, fresh each test -- several tests mutate it."""
    return copy.deepcopy(_DEMO_NOTEBOOK)


@pytest.fixture
def doc(nb):
    """The demo notebook parsed into a Document."""
    return parse_notebook(nb)


@pytest.fixture
def out(doc) -> str:
    """A full rendered page for the demo notebook."""
    return render_html(doc, source_name="demo")


@pytest.fixture
def items(doc) -> list:
    """Every card in the demo document, in reading order."""
    return [item for section in doc.sections for item in section.items]
