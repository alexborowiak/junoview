"""The notebook buttons say "From notebook", and open one when none is.

The Insert button is named for what it does, "From notebook", and so is
the drawing group's word for the tool. With no notebook open, it and the
flip book's "+ Figures" are not greyed, which was a button that did
nothing: a press says a notebook is needed and opens the way to one, and
their title says so; a notebook opening or closing re-judges the title.
"""

from __future__ import annotations

from helpers_js import lift_fn


def test_the_button_is_named_for_what_it_does(out):
    assert 'id="et-cell" data-tool="cell"' in out
    assert "<span>From notebook</span></button>" in out
    assert "        cell:'From notebook',flip:'Flip book',table:'Table'," in out
    assert "Notebook cell</button>" not in out


def test_the_doors_open_a_notebook_without_one(out):
    doors = out.split("  var NB_DOORS=[")[1].split("];")[0]
    assert "['#et-cell'," in doors and "['#fp-add-cells'," in doors
    assert "['#fmt-figures'," in doors
    sync = lift_fn(out, "nbDoorsSync")
    # never disabled: the title says what a press does
    assert "disabled" not in sync
    assert ("b.title=open?d[1]:('No notebook is open. Press to open a "
            "notebook');") in sync
    boot = lift_fn(out, "nbDoorsBoot")
    # before the tool the button arms, and nothing more happens
    assert "if(nbOpenNow()) return;" in boot
    assert "e.preventDefault();e.stopImmediatePropagation();" in boot
    assert "var tb=$('#tab-open');" in boot and "if(tb) tb.click();" in boot
    assert "},true);" in boot
    # re-judged as notebooks come and go, and once at boot
    assert ("  document.addEventListener('sem:shell',function(e){\n"
            "    if(typeof storyInvalidate==='function') storyInvalidate();\n"
            "    nbDoorsSync();") in out
    assert ("  document.addEventListener('sem:shellclosed',function(e){\n"
            "    if(typeof storyInvalidate==='function') storyInvalidate();\n"
            "    nbDoorsSync();") in out
    assert "  nbDoorsBoot();" in out
