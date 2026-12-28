"""The slide strip's right-click menu is one readable column.

It must not inherit .sh-menu's three-column icon grid, which wraps every
label word by word into a tile beside its heading, and it has one "this
slide" heading, not three.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import lift_fn, run_json


def test_one_column_like_the_canvas_menu(out):
    # built by the right-click menus' own maker, so it looks as they do
    made = lift_fn(out, "filmMenuNew")
    assert "cmMenu('film-menu','film-menu')" in made


def test_everyday_slide_actions_come_first(out):
    menu = lift_fn(out, "openFilmMenu")
    # The normal slide-sorter verbs are the first rows, with their keys,
    # then the slide's two switches and its transition, one row each.
    # Sections, versions, layout and the rest each open beside one row.
    everyday = ["row('Cut'", "row('Copy'", "row('Paste after'",
                "row('Duplicate'", "row('Delete'"]
    at = [menu.index(verb) for verb in everyday]
    assert at == sorted(at)
    for key in ("'cut','Ctrl+X'", "'copy','Ctrl+C'", "'paste','Ctrl+V'",
                "'pages','Ctrl+D'", "'trash','Del'"):
        assert key in menu, key
    assert at[-1] < menu.index("row('Hide slide'") \
        < menu.index("row('Optional'") < menu.index("filmTransFly(b.m,i)") \
        < menu.index("filmVersionRows(b,i,ar,isAlt);")
    plan = menu[menu.index("cmLay("):]
    assert plan.index("['edit'],['show','trans']") \
        < plan.index("{fly:'Section'") < plan.index("{fly:'Versions'") \
        < plan.index("{fly:'Layout'")


def test_paste_is_a_row_only_with_a_slide_to_paste(out):
    menu = lift_fn(out, "openFilmMenu")
    assert "if(slideClip) row('Paste after'" in menu
    assert "disabled" not in menu


def _laid(out, secs, plan):
    """A menu laid out by its plan: the rows in sight, with a "-" between
    groups, and a flyout as [name, its rows]."""
    got = run_json(
        "var CM_HEADS={},m=[];\n"
        "function cmGroup(host,rows){if(!rows.length)return;"
        "if(host.length)host.push('-');rows.forEach(function(r){"
        "if(!r.shut)host.push(r.list?[r.name,r.list]:r);});}\n"
        "function cmFly(m,name){var l=[];l.shut=1;"
        "return [{name:name,list:l},l];}\n"
        + lift_fn(out, "cmLay")
        + f"\ncmLay(m,{json.dumps(secs)},{json.dumps(plan)});"
          "console.log(JSON.stringify(m));")
    if got is None:
        pytest.skip("no JS engine")
    return got


def test_a_menu_is_laid_out_by_its_plan(out):
    secs = {"edit": ["Cut", "Copy"], "order": ["Front", "Back"],
            "lock": ["Lock"], "pins": ["Corner"], "none": []}
    plan = [["edit"], [{"fly": "Arrange", "of": ["order", "lock"]},
                       {"fly": "More", "of": ["pins", "none"]},
                       {"fly": "Empty", "of": ["none"]}]]
    # a flyout with one row in it is that row, and one with none is not there
    assert _laid(out, secs, plan) == [
        "Cut", "Copy", "-", ["Arrange", ["Front", "Back", "-", "Lock"]],
        "Corner"]


def test_rows_the_plan_forgot_come_last(out):
    secs = {"edit": ["Cut"], "new": ["Something new"], "more": ["And more"]}
    assert _laid(out, secs, [["edit"]]) == [
        "Cut", "-", "Something new", "-", "And more"]


@pytest.mark.parametrize("plan", ["CM_ONE", "CM_SEVERAL", "CM_CELLS"])
def test_an_objects_plans_name_only_sections_there_are(out, plan):
    made = set(re.findall(r"\bsec\('([a-z]+)'", out)) \
        | set(re.findall(r"cmPasteRows\([^)]*'([a-z]+)'\)", out))
    body = out[out.index(f"  var {plan}=["):]
    body = body[:body.index(";")]
    named = {k for of in re.findall(r"\bof:\[(.*?)\]", body, re.S)
             for k in re.findall(r"'([a-z]+)'", of)}
    named |= set(re.findall(r"'([a-z]+)'",
                            re.sub(r"\{.*?\}", "", body, flags=re.S)))
    assert len(named) > 5 and named <= made, named - made
