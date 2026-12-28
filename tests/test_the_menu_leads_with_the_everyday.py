"""The right-click menu leads with the everyday.

- One "Insert a reference to Figure n" row per figure made the menu long.
  One figure is still one row; more are one row, "Insert a reference to a
  figure...", that opens a picker naming each figure by its number and
  title. Every figure is still reachable.
- Paste stands with the Cut and Copy it belongs with, and with nothing of
  Junoview's copied it asks the clipboard, where a picture from another
  program may be: it is never greyed.
"""

from __future__ import annotations

from helpers_js import lift_fn


def test_one_row_and_a_picker_for_many_figures(out):
    rows = lift_fn(out, "cmCaptionRows")
    # one row, whatever the number of figures, opening Insert reference on
    # the figures and tables of the whole project (it names each by its
    # number and words)
    assert rows.count("'Insert a reference to a figure\\u2026'") == 1
    assert "refDlgOpen(null,{only:'figtab',idx:k});" in rows


def test_paste_sits_with_cut_and_copy(out):
    # an object's menu puts Paste in the section Cut and Copy are in
    edit = lift_fn(out, "cmEditRows")
    assert edit.index("'Ctrl+X'") < edit.index("'Ctrl+C'") \
        < edit.index("cmPasteRows(")
    paste = lift_fn(out, "cmPasteRows")
    assert "if(!clipBuf.length){" in paste
    assert "row('Paste','Ctrl+V',function(){clipBtn('paste');}" in paste
    assert "disabled" not in paste
