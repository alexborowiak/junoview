"""A notebook's widgets, which Jupyter draws with its own scripts, are shown
as what they last said: a progress bar as tqdm prints one, and the figure
under an ``@interact`` with its controls. Nothing says
``interactive(children=(IntSlider(...`` at a reader."""

from __future__ import annotations

import base64
import json

import pytest

from junoview.notebook.parser import parse_notebook
from junoview.notebook.widgets import without_widgets

VIEW = "application/vnd.jupyter.widget-view+json"
STATE = "application/vnd.jupyter.widget-state+json"
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 60).decode()
ZERO = "  0%|          | 0/100 [00:00<?, ?it/s]"
SLIDER = ("interactive(children=(IntSlider(value=10, description='x', max=30, "
          "min=-10), Output()), _dom_classes=('widget-interact',))")


def _model(name: str, **state: object) -> dict:
    return {"model_name": name + "Model", "state": state,
            "model_module": "@jupyter-widgets/controls"}


BAR = {
    "bar": _model("HBox", children=["IPY_MODEL_a", "IPY_MODEL_b",
                                    "IPY_MODEL_c"]),
    "a": _model("HTML", value="Reading: 100%"),
    "b": _model("FloatProgress", max=100.0, value=100.0, bar_style="success"),
    "c": _model("HTML", value=" 100/100 [00:10&lt;00:00,  9.90it/s]"),
}
FIG = {"output_type": "display_data", "metadata": {},
       "data": {"image/png": PNG, "text/plain": "<Figure size 640x480>"}}
INTERACT = {
    "box": _model("VBox", _dom_classes=["widget-interact"], children=[
        "IPY_MODEL_s", "IPY_MODEL_d", "IPY_MODEL_t", "IPY_MODEL_o"]),
    "s": _model("IntSlider", description="x", max=30, min=-10, value=10),
    "d": _model("Dropdown", description="kind:", index=1,
                _options_labels=["line", "bar"]),
    "t": _model("Checkbox", description="grid"),
    "o": _model("Output", outputs=[FIG]),
}


def _view(ident: str, plain: str) -> dict:
    return {"output_type": "display_data", "metadata": {}, "data": {
        VIEW: {"model_id": ident, "version_major": 2, "version_minor": 0},
        "text/plain": plain}}


def _nb(outputs: list[dict], state: dict | None, source="x") -> dict:
    meta = {"widgets": {STATE: {"state": state, "version_major": 2,
                                "version_minor": 0}}} if state else {}
    return {"nbformat": 4, "nbformat_minor": 5, "metadata": meta, "cells": [
        {"cell_type": "code", "id": "c", "execution_count": 1,
         "metadata": {}, "source": source, "outputs": outputs}]}


def _outs(nb: dict) -> list[dict]:
    return without_widgets(nb)["cells"][0]["outputs"]


def _plain(out: dict) -> str:
    assert list(out["data"]) == ["text/plain"]
    return out["data"]["text/plain"]


def test_a_progress_bar_is_the_bar_it_ended_as():
    (out,) = _outs(_nb([_view("bar", ZERO)], BAR))
    assert _plain(out) == ("Reading: 100%|██████████| 100/100 "
                           "[00:10<00:00,  9.90it/s]")


def test_a_progress_bar_that_was_not_kept_is_left_out():
    """All the notebook has of it is that it began at 0%."""
    printed = {"output_type": "stream", "name": "stdout", "text": "done\n"}
    for plain in (ZERO, "Reading:   0%|          | 0/9 [00:00<?, ?it/s]",
                  "HBox(children=(HTML(value=''), FloatProgress(value=0.0)))",
                  "HBox(children=(IntProgress(value=0, max=3), HTML('')))",
                  "0it [00:00, ?it/s]"):
        assert _outs(_nb([_view("gone", plain), printed], None)) == [printed]


def test_an_interact_is_its_controls_and_the_figure_under_them():
    words, fig = _outs(_nb([_view("box", SLIDER)], INTERACT))
    assert _plain(words) == "x: 10\nkind: bar\ngrid: False"
    assert fig == FIG
    (sec,) = parse_notebook(_nb([_view("box", SLIDER)], INTERACT)).sections
    (item,) = sec.items
    assert item.kind == "figure"
    page = "".join(o.payload for o in item.outputs)
    assert "data:image/png" in page and "IntSlider" not in page


def test_a_widget_that_was_not_kept_says_what_it_was():
    (out,) = _outs(_nb([_view("gone", SLIDER)], None))
    assert _plain(out) == ("interactive: a Jupyter widget. What it showed was "
                           "not saved in the notebook.")


def test_a_matplotlib_widget_is_its_last_picture():
    canvas = {"fig": _model("MPLCanvas",
                            _data_url="data:image/png;base64," + PNG)}
    (out,) = _outs(_nb([_view("fig", "Canvas(toolbar=Toolbar(...))")], canvas))
    assert out["data"] == {"image/png": PNG}


@pytest.mark.parametrize("state", [
    {"box": _model("VBox", children=["IPY_MODEL_box", "IPY_MODEL_nobody"])},
    {"box": {"model_name": 3, "state": []}},
    {"box": _model("VBox", children="IPY_MODEL_s")},
    {"box": _model("Dropdown", index="a", _options_labels=[1, 2])},
    {"box": _model("FloatProgress", min=5, max=5, value="x")},
])
def test_a_state_that_makes_no_sense_does_no_harm(state):
    """It is a stranger's file: a box in itself, words where numbers go."""
    nb = _nb([_view("box", SLIDER)], state)
    assert parse_notebook(nb).sections
    assert "IPY_MODEL" not in json.dumps(_outs(nb))


def test_what_came_with_a_page_of_its_own_keeps_it():
    """Plotly's and Bokeh's widgets are stored with one."""
    out = _view("x", "FigureWidget()")
    out["data"]["text/html"] = "<p>a page</p>"
    nb = _nb([out], None)
    assert without_widgets(nb) is nb


def test_a_notebook_with_no_widgets_is_left_as_it_is():
    nb = _nb([FIG], INTERACT)
    assert without_widgets(nb) is nb


def test_raw_says_it_too():
    """Raw takes what a card shows from the card, and has no words of its
    own for it."""
    doc = parse_notebook(_nb([_view("bar", ZERO)], BAR))
    (out,) = doc.sections[0].items[0].outputs
    assert "9.90it/s" in out.payload
    assert f'data-jvout="{out.key}"' in doc.raw_html
    assert "0/100 [00:00" not in doc.raw_html + out.payload
