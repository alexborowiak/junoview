"""The section scope reads as a list of sections you tick.

- It opens with the headings expanded, so a ten-section notebook offers ten
  rows.
- Tick all and Untick all are bulk controls, so picking one section
  does not mean clicking every other one.
- The tick and the expander are separate targets.
- The button carries only the answer ("All sections", "None", "1 of 10"),
  under a group already headed "Apply to", and the menu opens with the tree
  and no explanatory heading, paragraph or count.
"""

from __future__ import annotations

from junoview import assets


def test_it_opens_showing_the_sections():
    app = assets.app_js()
    assert ("    nodes.forEach(function(n){\n"
            "      if(n.kids.length&&scopeOpen[n.id]===undefined)"
            " scopeOpen[n.id]=1;});") in app


def test_both_directions():
    app = assets.app_js()
    assert "    function bulkBtn(txt,tip,fn){" in app
    assert "    bulkBtn('Tick all',''," in app
    assert ("    bulkBtn('Untick all','',") in app


def test_the_tick_is_a_thing_you_can_see():
    app = assets.app_js()
    assert "      bx.className='scope-box';" in app
    css = assets.load("css/app.css")
    assert ".scope-box{flex:none;width:13px;height:13px;" in css
    assert ".scope-row.on .scope-box{background:var(--cyan-deep);" in css
    # ...and a heading whose children disagree says so
    assert ".scope-row.part .scope-box{border-color:var(--cyan-deep);" in css
    assert ".scope-row.part .scope-box::after{" in css


def test_the_menu_does_not_explain_itself():
    """The menu does not explain itself: the tree, the two bulk buttons and
    the count are the whole thing."""
    app = assets.app_js()
    assert "the filters act on these sections" not in app
    assert "ckf-why" not in app
    assert "so you can hide code in one chapter" not in app
    # what is left is the tree and the two ways to fill it
    assert "    bulkBtn('Tick all'," in app
    assert "    bulkBtn('Untick all'," in app


def test_the_scope_button_says_only_which():
    """The group is headed "Apply to" and the icon is a scope, so the button
    carries the answer and nothing else."""
    app = assets.app_js()
    assert "'Filters act on: '" not in app
    assert "    setBtnText(b,lab+' \u25be');" in app
    # (or, in a group sharing its filters, the group)
    assert "    var lab=grp?'Whole group':(!tot||n===tot)?'All sections'" in app
    assert "      :(n?(n+' of '+tot):'None');" in app
