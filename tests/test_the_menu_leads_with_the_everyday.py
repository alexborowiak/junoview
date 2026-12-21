"""The right-click menu leads with the everyday.

- One "Insert a reference to Figure n" row per figure made the menu long.
  One figure is still one row; more are one row, "Insert a reference to a
  figure...", that opens a picker naming each figure by its number and
  title. Every figure is still reachable.
- Paste follows the first section, beside the Cut and Copy it belongs
  with, and with nothing of Junoview's copied it asks the clipboard, where
  a picture from another program may be: it is never greyed.

Repeat on slides and make-default stay above More, and "shows with" stays.

Driven: the title's menu reads this object / paste / repeat on slides /
where it goes / refer to a figure (one row) / flip book / make default, then
More; the picker lists all seven figures and inserts the chosen one.
"""

from __future__ import annotations


def test_one_row_and_a_picker_for_many_figures(out):
    menu = out[out.index("function openCanvasMenu(layer,s,ev,dry){"):]
    menu = menu[:menu.index("function deleteSel(){")]
    # one row, whatever the number of figures, opening Insert reference on
    # the figures and tables of the whole project (it names each by its
    # number and words, as the picker did)
    assert "row('Insert a reference to a figure\\u2026','',function(){" \
        in menu
    assert "refDlgOpen(null,{only:'figtab',idx:capSel[0]});" in menu
    assert "fbox" not in menu


def test_paste_sits_with_cut_and_copy(out):
    fn = out.split("  function cmPasteUp(m){")[1].split("\n  }\n")[0]
    assert "if(!/^this object$|objects$/.test(first)) return;" in fn
    # in that first section, with no heading of its own
    assert ("    ph.remove();\n"
            "    block.forEach(function(k){m.insertBefore(k,to);});") in fn
    assert "    cmPasteUp(m);\n    cmFold(m," in out
    assert "      } else if(!clipBuf.length){" in out
    assert "row('Paste','Ctrl+V',function(){clipBtn('paste');}," in out
    assert "title='Nothing copied yet'" not in out
