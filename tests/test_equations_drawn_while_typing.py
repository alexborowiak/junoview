"""Equations stay drawn while a box of paragraphs is typed in.

Only the line with the caret (or the lines a selection touches) shows its
equations as code; every other equation is an atom drawn as maths, with
its code kept underneath. What keeps the words safe is pinned here: the
sanitiser turns an atom back into its code, so a commit stores the code;
undo and redo run with every line open, since their records name the text
as typed; leaving the box opens every line; and the atoms are never a step
of the box's own undo. The behaviour itself was driven live in a logbook
and a slide's text box.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def _deck() -> str:
    return assets.deck_js()


def test_the_sanitiser_turns_an_atom_back_into_its_code():
    body = lift_fn(_deck(), "sanitizeRich")
    assert "querySelectorAll('span.an-eqat')" in body
    assert "rw?rw.textContent:''),q[j]);" in body


def test_undo_runs_with_every_line_open():
    body = lift_fn(_deck(), "edHistory")
    # opened before any record is put back, drawn again after
    assert body.index("eqOpenAll(el);") < body.index("j.mute++;")
    assert body.rindex("eqSoon();") > body.index("j.mute--;")


def test_leaving_the_box_opens_every_line():
    deck = _deck()
    end = deck.split("function endEdit(){")[1].split("\n    }")[0]
    assert end.lstrip().startswith("eqStop(el);")


def test_the_atoms_are_drawing_not_typing():
    quiet = lift_fn(_deck(), "eqQuiet")
    assert "j.mute++;" in quiet and "j.mo.takeRecords();" in quiet
    for fn in ("eqSync", "eqOpenAll", "eqStart"):
        assert "eqQuiet(el," in lift_fn(_deck(), fn), fn


def test_a_join_or_an_arrow_opens_the_line_it_reaches_first():
    body = lift_fn(_deck(), "eqKey")
    assert "eqQuiet(el,function(){eqOpen(O);});" in body
    keys = _deck().split("var EQ_KEYS=")[1].split(";")[0]
    for k in ("Backspace", "Delete", "ArrowUp", "ArrowDown",
              "ArrowLeft", "ArrowRight"):
        assert k in keys
