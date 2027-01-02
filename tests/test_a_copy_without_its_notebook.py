"""Duplicate without the notebook link: the copy names no notebook, and
keeps everything that never came from one."""

from __future__ import annotations

import junoview.assets as assets
from helpers_js import lift_fn, run_json


def _strip(annot):
    src = assets.load("js/deck/30-format-bar.js")
    return run_json("\n".join(lift_fn(src, f) for f in
                              ("hasContext", "stripContext"))
                    + "\nvar a=" + annot + """;
console.log(JSON.stringify({has:hasContext(a),
  left:stripContext(JSON.parse(JSON.stringify(a)))}));""")


def test_a_figure_frame_is_emptied_and_keeps_its_box():
    got = _strip('{k:"cell",ref:"run::c3",part:"1",x:10,y:20,w:40,h:30}')
    assert got == {"has": True,
                   "left": {"k": "cell", "x": 10, "y": 20, "w": 40, "h": 30}}


def test_a_flip_book_of_pictures_has_no_notebook_to_leave():
    """It is not offered, and the command's key copies the book whole."""
    got = _strip('{k:"flip",at:1,frames:[{src:"data:a"},'
                 '{src:"data:b",label:"After"}]}')
    assert got["has"] is False
    assert got["left"] == {"k": "flip", "at": 1, "frames": [
        {"src": "data:a"}, {"src": "data:b", "label": "After"}]}


def test_a_mixed_flip_book_keeps_its_pictures_on_their_pages():
    got = _strip('{k:"flip",at:2,frames:[{ref:"run::c1",label:"Before"},'
                 '{src:"data:b"},{ref:"run::c2"}]}')
    assert got["has"] is True
    assert got["left"]["frames"] == [
        {"own": 1, "label": "Before"}, {"src": "data:b"}, {"own": 1}]
    assert got["left"]["at"] == 2


def test_a_flip_book_of_notebook_figures_is_the_empty_book():
    got = _strip('{k:"flip",at:1,frames:[{ref:"run::c1"},{ref:"run::c2"}]}')
    assert got["left"] == {"k": "flip", "at": 0, "frames": []}
