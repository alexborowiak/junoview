"""Saving says what is true.

Discard edits made here must do something in the case it is offered for;
Save > All the open presentations
together says "Saved" only when something was written;
toasts and tooltips do not name removed Save-menu rows; a deleted
presentation's versions do not become the history of the next one given its
name; and a rename does not add a key listener that is never removed.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets
from test_one_talk_made_of_parts import _TALK, _run


def test_discard_edits_made_here_reverts_a_part_changed_only_here():
    got = _run(_TALK + """
      pres.slides[1].annots[0].text='mine';
      console.log(JSON.stringify([partsRefresh(false),words(),
        partsRefresh(true),words()]));""")
    assert got == [[], ["title", "*mine", "*m2", "questions"],
                   ["Methods"], ["title", "*m1", "*m2", "questions"]]
    out = assets.deck_js()
    # one action, one name, in Contents and in Combine's Settings
    assert "partBtn('reload','Discard edits made here'," in out
    assert "'Undo changes here'" not in out
    assert out.count(":'Nothing to discard'") == 2


def test_a_deleted_presentation_takes_its_history_with_it():
    out = assets.deck_js()
    drop = lift_fn(out, "histDrop")
    # the versions, their pictures and the list in one transaction of the
    # version store, and what an older Junoview left under the name
    for step in ("vsOldDrop(K)", "vsDropAll(K)"):
        assert step in drop
    every = lift_fn(out, "vsDropAll")
    for step in ("s.del('index',[K])", "s.wipe('versions',K)",
                 "s.wipe('pictures',K)"):
        assert step in every
    assert "return histRun(function(){" in drop
    assert "histDrop(nm);" in lift_fn(out, "deletePresByName")


def test_no_message_names_a_save_row_that_is_gone():
    out = assets.deck_js()
    html = assets.deck_html()
    for gone in ("A file on your '", "A file on your computer",
                 "Switch to a file", "beside Save to keep",
                 "Download .junoview"):
        assert gone not in out, gone
    assert "Download .junoview" not in html
    assert '<button class="dc-mi" id="mi-dl"' in html
    assert '>Download a copy</button>' in html
    # the chevron names the menu it opens, which is not only "where"
    assert 'aria-label="Save options"' in html
    assert "Choose where this is saved" not in html


def test_the_save_menu_has_one_rule_between_its_parts():
    html = assets.deck_html()
    menu = html[html.index('id="target-menu"'):html.index('id="sv-auto"')]
    menu = re.sub(r"<!--.*?-->", "", menu, flags=re.S)
    assert not re.search(r'<div class="dc-msep"></div>\s*'
                         r'<div class="dc-msep"></div>', menu)


def test_a_rename_takes_its_listeners_off_when_it_ends():
    fn = lift_fn(assets.deck_js(), "startQatRename")
    assert "inp.removeEventListener('blur',onBlur);" in fn
    assert "inp.removeEventListener('keydown',onKey);" in fn
    assert "{once:true}" not in fn
