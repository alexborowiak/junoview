"""Search the commands (Alt+Q).

The index is the ribbon read live: every worded control in the editing
tools, folded buttons and the shelf included, plus the File menu, the
Present menu and the top bar, less anything the selection has hidden or
disabled. Running a hit switches to its tab, opens a folded group, presses
the real control and outlines it for a moment. PowerPoint's names find ours
through a short alias list.

Driven: Alt+Q with the title selected focused the box; "format painter"
listed Copy look (Home > Clipboard); "page numbers" + Enter switched to
Design and turned numbers on; "fade" + Enter opened the Entrance shelf and
gave the title Fade.
"""

from __future__ import annotations

from junoview import assets


def test_the_field_is_in_the_strip_markup():
    """The field sits in the middle of the title row, between the two
    springs in the markup, with its list floating free of any row."""
    html = assets.deck_html()
    qat = html.split('<div class="deck-qat" id="deck-qat"')[1] \
        .split('<div class="rbn-tabs" id="rbn-tabs"')[0]
    assert 'id="rbn-search-in"' in qat
    # the key is in the tooltip, not the words
    assert 'placeholder="Search"' in qat
    assert ('title="Search the commands, or the words in this file (Alt+Q)"'
            in qat)
    # ...and Advanced, Find & replace in the slides with what is typed
    assert 'id="rbn-search-adv"' in qat
    assert (qat.index('id="qat-name"') < qat.index('id="rbn-search"')
            < qat.index('id="deck-status"'))
    assert 'id="rbn-search"' not in html.split(
        '<div class="rbn-tabs" id="rbn-tabs"')[1].split(
        '<div class="edit-tools ribbon"')[0]
    assert "58-command-search" in assets.DECK_PARTS


def test_the_index_is_the_ribbon_read_live(out):
    idx = out.split("  function cmdIndex(){")[1].split("\n  }\n")[0]
    assert "$$('button',bar).concat($$('#rbn-shelf button'))" in idx
    assert "$$('#dc-menu .dc-mi')" in idx
    assert "$$('#play-menu .dc-mi')" in idx
    live = out.split("  function cmdLive(b){")[1].split("\n  }\n")[0]
    assert "if(b.hidden||b.disabled) return false;" in live
    assert "a.classList.contains('rbn-grp')" in live
    assert "'hm-copylook':'format painter copy formatting'," in out


def test_running_shows_where_it_lives(out):
    run = out.split("  function cmdRun(c){")[1].split("\n  }\n")[0]
    assert "if(c.tab&&typeof setTab==='function') setTab(c.tab);" in run
    assert "var door=g.querySelector('.rbn-foldbtn');" in run
    assert "b.classList.add('cmd-found');" in run
    assert "e.altKey&&!e.ctrlKey&&!e.metaKey&&(e.key==='q'" in out
    assert "    cmdSearchBoot();" in out


def test_a_control_of_another_kind_of_file_is_no_command():
    """"indent" in a presentation listed the logbook's Code block (its
    tooltip says Tab indents) above Indent, and Enter pressed it. What the
    ribbon puts away for this kind of file is not listed, live or greyed."""
    import json
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn

    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.load("js/deck/58-command-search.js")
    body = (
        "var document={body:{}};function kindHides(n){return !!n.off;}\n"
        + lift_fn(js, "cmdOtherKind") + "\n"
        "var tools={id:'edit-tools',parentNode:document.body},"
        "grp={parentNode:tools},row={parentNode:grp},b={parentNode:row},"
        "out=[cmdOtherKind(b,grp)];\n"
        # its group is put away, or the control alone (a group of mixed use)
        "grp.off=1;out.push(cmdOtherKind(b,null),cmdOtherKind(b,grp));"
        "grp.off=0;b.off=1;out.push(cmdOtherKind(b,grp));b.off=0;\n"
        # the bar itself is never asked
        "tools.off=1;out.push(cmdOtherKind(b,grp));\n"
        # a row moved to the shelf answers by the group it belongs to
        "var shelf={parentNode:document.body},s={parentNode:shelf};"
        "out.push(cmdOtherKind(s,{off:1}),cmdOtherKind(s,{}));\n"
        "console.log(JSON.stringify(out));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        False, True, True, True, False, True, False]
    # asked of every ribbon control before it is listed
    idx = js.split("  function cmdIndex(){")[1].split("\n  }\n")[0]
    assert idx.index("var g=cmdGroupOf(b);") < idx.index(
        "if(cmdOtherKind(b,g)) return;") < idx.index("||!cmdLive(b)){")


def _run(names, body):
    """the search's own functions, over small stand-ins"""
    import json
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn

    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.load("js/deck/58-command-search.js")
    code = "\n".join(lift_fn(js, n) for n in names) + "\n" + body
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_button_with_a_sign_on_it_goes_by_its_name():
    """Bold's button says B and Superscript's x2: a sign that short is no
    name to search for, so the name is what a screen reader is told, or the
    start of the button's tip"""
    got = _run(["cmdLabel"], """
      function $$(){return [];}
      function b(t,title,aria){return {title:title||'',
        getAttribute:function(){return aria||null;},
        cloneNode:function(){return {textContent:t};}};}
      console.log(JSON.stringify([
        b('B','Bold'),b('A+','Bigger text'),
        b('x2','Superscript: raise the highlighted characters (Ctrl+Shift+=)'),
        b('','Rotate right (Ctrl+R)'),b('','Undo (Ctrl+Z)','Undo'),
        b('Flip \u25be','Flip or turn it'),b('90'),b('Table\u2026','x')
      ].map(cmdLabel)));""")
    assert got == ["Bold", "Bigger text", "Superscript", "Rotate right",
                   "Undo", "Flip", "90", "Table"]


def test_what_people_type_finds_the_command():
    """"add a table" is Insert's Table, words side by side rank above the
    same words apart, and Undo with nothing to undo stays first, greyed, so
    that Enter never runs the next one found"""
    got = _run(["cmdNear", "cmdFuzzy", "cmdMatch"], """
      function c(lab,where,words,need){return {label:lab,lab:lab.toLowerCase(),
        where:where,need:need||'',
        hay:(lab+' '+where+' '+(words||'')).toLowerCase()};}
      var idx=[c('Table','Text','insert table'),c('Chart','Insert'),
        c('Match slide','Design','copy the layout to a slide'),
        c('Duplicate','Home','duplicate slide copy slide'),
        c('Clear all output','Code','undo puts it back'),
        c('Undo','Bottom bar','','Nothing to undo'),
        c('The page','View')];
      console.log(JSON.stringify(['add a table','insert the chart',
        'make a chart','copy slide','undo','the'].map(function(q){
          return cmdMatch(q,idx).map(function(h){return h.label;});})));""")
    assert got[0] == ["Table"]
    assert got[1][0] == got[2][0] == "Chart"
    assert got[3][:2] == ["Duplicate", "Match slide"]
    assert got[4][0] == "Undo"
    # a small word alone is still looked for
    assert "The page" in got[5]


def test_other_words_for_the_same_thing_find_it():
    """The other spelling, the other verb and a name said in full find the
    command; a word met only inside another comes last; a command named
    exactly brings no guesses."""
    got = _run(["cmdNear", "cmdFuzzy", "cmdMatch"], """
      function c(lab,where,words,need,also){return {label:lab,
        lab:lab.toLowerCase(),where:where,need:need||'',also:also||[],
        hay:(lab+' '+where+' '+(words||'')).toLowerCase()};}
      var idx=[c('Image','Insert','','',['picture','photo']),
        c('Picture','Object','','Select a flip book first'),
        c('Text colour','Home'),c('Page numbers','Design'),
        c('Draw','Insert','pen pencil','',['pen','pencil']),
        c('Open','File'),c('Right arrow','Insert'),
        c('Add row','Object','','Select an object first'),
        c('Remove row','Object','','Select an object first'),
        c('Insert caption','References','picture')];
      console.log(JSON.stringify(['picture','insert picture','text color',
        'add page numbers','pen','insert row','delete row'].map(function(q){
          return cmdMatch(q,idx).map(function(h){return h.label;});})));""")
    assert got[0][0] == got[1][0] == "Image"
    assert got[2][0] == "Text colour"
    assert got[3] == ["Page numbers"]
    assert got[4] == ["Draw", "Open"]
    assert got[5].index("Add row") < got[5].index("Right arrow")
    assert got[6] == ["Remove row"]


def test_every_search_word_belongs_to_a_control_that_exists():
    """words listed for a button that does not exist find nothing"""
    import re

    js = assets.load("js/deck/58-command-search.js")
    ids = re.findall(r"^\s*'([\w-]+)':|',\s*'([\w-]+)':",
                     js.split("var CMD_ALIASES={")[1].split("\n  };")[0], re.M)
    there = (assets.deck_html() + assets.load("html/page.html")
             + assets.deck_js().split("var CMD_ALIASES={")[0])
    gone = [a or b for a, b in ids if (a or b) not in there]
    assert not gone
