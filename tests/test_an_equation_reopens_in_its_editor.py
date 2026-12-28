"""An equation goes back into the equation editor.

A double-click on a maths box opens the equation editor on it
(SemDeckEquation(idx), the dialog's own open with the box's LaTeX unwrapped
and "Update it" on the button), and the right-click menu offers the same
under "equation". The Edit equation button on the Text tab is the other way
in.

Driven: an equation put on the slide and double-clicked comes back in the
dialog with its LaTeX, and Update it rewrites the box.
"""

from __future__ import annotations


def test_a_double_click_opens_the_editor(out):
    fn = out.split("    el.addEventListener('dblclick',function(e){")[1] \
        .split("\n    });")[0]
    assert ("      if(typeof idx==='number'&&ag&&typeof isMaths==='function'\n"
            "         &&isMaths(ag)&&window.SemDeckEquation){\n"
            "        window.SemDeckEquation(idx);return;\n"
            "      }") in fn
    # the dialog reopens on the box's own LaTeX; a new equation starts
    # empty, and is inline when it goes into the words you are typing
    assert ("      var u=a?eqUnwrap(a.text):{tex:'',"
            "display:!inlineAt};") in out
    assert ("      $('#eq-ok').textContent=(editIdx!=null||(inlineAt&&inlineAt.rep))"
            "\n        ?'Update'") in out


def test_the_right_click_menu_offers_it(out):
    from helpers_js import lift_fn
    rows = lift_fn(out, "cmEquationRows")
    assert "c.row('Edit the equation','',function(){" in rows
    assert "window.SemDeckEquation(c.sel[0]);}," in rows
