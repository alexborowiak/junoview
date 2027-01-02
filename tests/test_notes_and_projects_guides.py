"""The interactive guides to notes pages and to projects.

The Notes guide takes a note on a practice notes page, gives it a type and
a field, and shows it on the board and in the table. The Projects guide
makes a project (a practice one, with no folder), makes a file in it, opens
the file and comes back to File control; the practice project and the
files made in it are put away as the guide ends, unless kept.
tests/test_interactive_guides.py keeps the two lists of guides the same.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _part() -> str:
    return assets.load("js/deck/67-interactive-guides.js")


def _guide(gid: str) -> str:
    part = _part()
    at = part.index("{id:'" + gid + "',")
    nxt = part.find("\n    {id:'", at + 1)
    end = part.index("}]}", at) if nxt < 0 else nxt
    return part[at:end]


def _run(body: str) -> dict:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_a_notes_page_has_guides_and_a_practice_page():
    part = _part()
    kind = lift_fn(part, "gdKindOf")
    assert "k==='notes'?'notes'" in kind
    # a notes page of its own, never the one open (own)
    assert "{id:'notes',kind:'notes',name:'Notes',own:1," in part
    assert "d={kind:'notes',cards:[],slides:[emptySlide()]};" in lift_fn(
        part, "gdScratchOpen")
    notes = _guide("notes")
    for sel in ("'#deck-notes .jn-take-in'", "'.jn-ed-title'",
                "'.jn-o-type'", "gdJnTypeRow('Idea')", "'.jn-prop-new'",
                "'.jn-fieldask .jn-fa-add'", "gdJnFieldEl", "'.jn-close'",
                "gdJnFiltRow", "'#jn-vw-board'", "'#jn-vw-table'"):
        assert sel in notes, sel
    # the selectors are the notes page's own
    deck = assets.load("html/deck.html")
    assert 'id="jn-vw-board"' in deck and 'id="jn-vw-table"' in deck
    board = assets.load("js/deck/59b-notes-board.js")
    for cls in ("'jn-take-in'", "'jn-ed-title an-tx'", "'jn-close'"):
        assert cls in board, cls
    types = assets.load("js/deck/59h-notes-types.js")
    for cls in ("jnMenu('jn-typemenu')", "jnMenu('jn-fieldask')",
                "'jn-prop-new'", "'jn-fa-add'",
                "var id='jnp-'+p.id+'-'+n.id;"):
        assert cls in types, cls
    # a press on the sign (its Next) does not close the note being taken
    assert "+'#gd-layer');" in lift_fn(board, "jnBoard")
    # the view a guide changes is put back as it ends
    assert "jnPrefSet('view',was.jnv);jnBoardsDraw();" in lift_fn(
        part, "gdPutBack")


def test_the_doors_to_the_two_guides():
    app = assets.app_js()
    menu = app[app.index("  var GUIDE_MENU=["):]
    menu = menu[:menu.index("]];") + 3]
    assert "['notes','notes','notes','Notes'," in menu
    assert "['project','proj','folder','Projects'," in menu
    # Home's Notes side shows Interactive guides, and opens notes' guides
    assert '#wj-pres[data-kind="notes"] #welcome-guides' not in \
        assets.load("css/app.css")
    assert "if(sd==='notes'){guidePanel(wGd,'notes');return;}" in app
    # the Projects side has a door of its own
    page = assets.load("html/page.html")
    side = page[page.index('id="wj-folder"'):]
    side = side[:side.index("</section>")]
    row = side[side.index('<div class="wj-introrow">'):]
    row = row[:row.index("</div>")]
    assert 'id="welcome-guides-proj"' in row
    assert "Interactive guides</button>" in row
    assert "guidePanel(wGp,'proj');" in app
    # beside the editor's Search on a notes page too
    assert ".kind-notes .rbn-guides{display:none;}" not in \
        assets.load("css/deck.css")


def test_a_practice_project_has_no_folder_and_is_put_away():
    folders = assets.load("js/deck/57v-folders.js")
    new = lift_fn(folders, "folderNew")
    assert "var gp=!withDeck&&typeof gdProjPractice==='function'" in new
    assert "ok:gp||here?'Create':'Choose location'," in new
    practice = new[new.index("if(gp){"):
                   new.index("/* Never overwrite a project")]
    assert "showDirectoryPicker" not in practice
    assert "gdProjMade(v);" in practice
    # the files made in it are the guide's, and go with it
    assert "if(typeof gdProjFile==='function') gdProjFile(bn,name);" in \
        lift_fn(assets.load("js/deck/57w-projects.js"), "projNewMake")
    assert "if(typeof gdProjFile==='function') gdProjFile(nm,name);" in \
        lift_fn(assets.load("js/deck/59c-notes-page.js"), "jnProjNewPage")
    part = _part()
    stop = lift_fn(part, "gdStop")
    assert "if(run.proj&&!run.keep) gdProjAway(run);" in stop
    away = lift_fn(part, "gdProjAway")
    # a project renamed or deleted meanwhile is left alone
    assert "if(!bn||!projRec(bn)) return;" in away
    assert "var gone=(run.made||[]).concat([bn]);" in away
    assert "deletePresByName(n)" in away
    assert "'Keep this project'" in lift_fn(part, "gdEnd")
    # it goes on in the project made from the practice presentation
    assert "run.guide.here&&run.guide.here(run)" in lift_fn(part, "gdHere")
    proj = _guide("project")
    for sel in ("'#dc-file'",
                "'#dc-menu .dc-mi[data-for=\"welcome-newfolder\"]'",
                "gdAsked('New project')", "'#fc-new-pres'",
                "gdAsked('New presentation')", "gdProjRow", "gdProjOpen",
                "'#sht-contents'"):
        assert sel in proj, sel
    deck = assets.load("html/deck.html")
    assert 'id="fc-new-pres"' in deck
    assert 'data-for="welcome-newfolder"' in deck


GROWN = """
var start=[{id:'idea',props:[{id:'stage'}]}];
var got={
  none:gdJnGrown({id:'n'},null,start),
  own:gdJnGrown({id:'n',fields:[{id:'f1'}]},null,start),
  same:gdJnGrown({id:'n',type:'idea'},{id:'idea',props:[{id:'stage'}]},start),
  more:gdJnGrown({id:'n',type:'idea'},
    {id:'idea',props:[{id:'stage'},{id:'owner'}]},start),
  made:gdJnGrown({id:'n',type:'mine'},{id:'mine',props:[{id:'a'}]},start),
  bare:gdJnGrown({id:'n',type:'mine'},{id:'mine',props:[]},start)};
console.log(JSON.stringify(got));
"""


def test_a_field_counts_once_it_is_on_the_note_or_its_type():
    got = _run(lift_fn(_part(), "gdJnGrown") + GROWN)
    assert got == {"none": False, "own": True, "same": False, "more": True,
                   "made": True, "bare": False}


PRACTICE = """
var GD_PROJ_KEY='k',store={},away=[],gdRun=null,got={};
function ssSet(k,v){store[k]=v;}
function ssGet(k){return store[k]==null?null:store[k];}
function gdProjAway(rec){away.push(rec.proj,rec.made);}
got.idle=gdProjPractice();
gdRun={guide:{id:'project'},ended:false,proj:'',made:[]};
got.waits=gdProjPractice();
gdProjFile('Project','Project - Presentation');
got.before=gdRun.made.length;
gdProjMade('Project');
got.proj=gdRun.proj;got.after=gdProjPractice();
gdProjFile('Project','Project - Presentation');
gdProjFile('Other','Other - Logbook');
got.made=gdRun.made;
gdProjLeft();got.running=away.length;
gdRun=null;gdProjLeft();gdProjLeft();got.away=away;
gdRun={guide:{id:'notes'},ended:false,proj:'',made:[]};
got.other=gdProjPractice();
console.log(JSON.stringify(got));
"""


def test_only_the_projects_guide_makes_a_practice_project():
    part = _part()
    got = _run("\n".join(lift_fn(part, f) for f in (
        "gdProjPractice", "gdProjNote", "gdProjLeft", "gdProjMade",
        "gdProjFile")) + PRACTICE)
    assert got == {"idle": False, "waits": True, "before": 0,
                   "proj": "Project", "after": False,
                   "made": ["Project - Presentation"], "other": False,
                   # reloaded in the middle of the guide: put away, once
                   "running": 0,
                   "away": ["Project", ["Project - Presentation"]]}
    boot = lift_fn(part, "gdBoot")
    assert "draftsReady().then(gdProjLeft);" in boot
