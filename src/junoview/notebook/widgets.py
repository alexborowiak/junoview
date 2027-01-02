"""What a saved widget last showed.

Jupyter draws a widget (a slider, ``@interact``, tqdm's bar) with its own
scripts, from a state it may keep in the notebook. Neither runs here, so a
widget becomes the ordinary outputs it stood for: what its output area held
(the figure under the sliders), its controls as ``name: value`` lines, a bar
as tqdm prints one. One whose state was not kept says what it was, unless it
was a progress bar, which would only ever say 0%.
"""

from __future__ import annotations

import html
import re
from typing import Any

from .outputs import as_dict, as_dicts, as_text

_VIEW = "application/vnd.jupyter.widget-view+json"
_STATE = "application/vnd.jupyter.widget-state+json"
_PNG = "data:image/png;base64,"
#: tqdm's words for a bar that has just been made, and an older one's repr
_BAR_RE = re.compile(r".*?\d+%\|.*\||.*\d+it \[\d\d:\d\d|"
                     r"\w+\(children=.*Progress\(", re.S)


def _words(value: object) -> str:
    """A label's words: it may hold HTML."""
    return html.unescape(re.sub(r"<[^>]*>", "", as_text(value)))


def _number(value: object) -> float:
    try:
        return float(value) if isinstance(value, (int, float)) else 0
    except OverflowError:
        return 0


def _bar(state: dict) -> str:
    low, high = _number(state.get("min")), _number(state.get("max", 100))
    part = (_number(state.get("value")) - low) / ((high - low) or 1)
    full = round(10 * min(1, max(0, part)))
    return f"|{'█' * full}{' ' * (10 - full)}|"


def _control(name: str, state: dict) -> str:
    """A control as ``name: value``. A value left at what it starts as is
    not in the state."""
    index, labels = state.get("index"), state.get("_options_labels")
    if isinstance(labels, list):
        value: Any = ", ".join(
            as_text(labels[i])
            for i in (index if isinstance(index, list) else [index])
            if isinstance(i, int) and 0 <= i < len(labels))
    else:
        value = state.get("value", 0 if re.match(r"Int|Float|Bounded", name)
                          else False if "Check" in name or "Toggle" in name
                          else "")
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
    label = _words(state.get("description")).strip().rstrip(":")
    return f"{label}: {value}" if label else str(value)


def _shown(ref: object, states: dict, seen: set[str]) -> list[str | dict]:
    """What the widget ``ref`` names was showing: lines of words, and
    outputs, in order."""
    key = as_text(ref).removeprefix("IPY_MODEL_")
    model = as_dict(states.get(key))
    name, state = as_text(model.get("model_name")), as_dict(model.get("state"))
    # (boxes stand in boxes, and never this many deep)
    if not name or key in seen or len(seen) > 300:
        return []
    seen.add(key)
    if name == "OutputModel":
        return list(as_dicts(state.get("outputs")))
    picture = state.get("_data_url")               # ipympl's canvas
    if isinstance(picture, str) and picture.startswith(_PNG):
        return [{"output_type": "display_data", "metadata": {},
                 "data": {"image/png": picture[len(_PNG):]}}]
    if isinstance(state.get("children"), list):
        got = [x for c in state["children"] for x in _shown(c, states, seen)]
        if name == "HBoxModel" and got and all(
                isinstance(x, str) for x in got):  # a row is one line
            bar = any(str(x).startswith("|") for x in got)
            return [("" if bar else "  ").join(str(x) for x in got)]
        return got
    if "Progress" in name:
        label = _words(state.get("description")).strip()
        return [f"{label} {_bar(state)}" if label else _bar(state)]
    if re.match(r"HTML|Label", name):
        words = _words(state.get("value"))
        return [words] if words.strip() else []
    if re.match(r"Int|Float|Bounded|Check|Toggle|Drop|Radio|Sel|Combo|Text|"
                r"Date|Color|Valid", name):
        return [_control(name, state)]
    return []


def _still(out: dict, states: dict) -> list[dict]:
    """A widget's view as ordinary outputs, or as what it was."""
    data = as_dict(out.get("data"))
    lines: list[str] = []
    made: list[dict] = []

    def said() -> None:
        if lines:
            made.append({"output_type": "display_data", "metadata": {},
                         "data": {"text/plain": "\n".join(lines)}})
            lines.clear()

    for x in _shown(as_dict(data.get(_VIEW)).get("model_id"), states, set()):
        if isinstance(x, str):
            lines.append(x)
        else:
            said()
            made.append(x)
    said()
    text = as_text(data.get("text/plain"))
    if made or _BAR_RE.match(text):
        return made
    kind = re.match(r"\w*", text.strip())
    return [{**out, "data": {"text/plain": (
        f"{kind.group() if kind and kind.group() else 'A control'}: a Jupyter "
        "widget. What it showed was not saved in the notebook.")}}]


def without_widgets(nb: dict) -> dict:
    """``nb`` with every widget's view as the ordinary outputs it stood for.
    A notebook with none comes back as it is, and a view that came with a
    picture or a page of its own is left to those."""
    meta = as_dict(as_dict(nb.get("metadata")).get("widgets"))
    states = as_dict(as_dict(meta.get(_STATE)).get("state"))
    cells: list[Any] = []
    had = False
    held = nb.get("cells")
    for cell in held if isinstance(held, list) else ():
        outs = as_dicts(as_dict(cell).get("outputs"))
        if any(as_dict(o.get("data")).keys() in (
                {_VIEW}, {_VIEW, "text/plain"}) for o in outs):
            had = True
            cell = {**cell, "outputs": [
                x for o in outs for x in (
                    _still(o, states) if as_dict(o.get("data")).keys() in (
                        {_VIEW}, {_VIEW, "text/plain"}) else [o])]}
        cells.append(cell)
    return {**nb, "cells": cells} if had else nb
