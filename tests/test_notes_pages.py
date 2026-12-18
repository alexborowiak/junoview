"""Notes pages: the notes, as data.

A notes page is a Google Keep style page, a fourth kind of file that can be a
part of a project. Notes can be pasted or linked into presentations and
logbooks, and File control has a notes view of the project's notes.

The pure pieces run under the JS engine: what a note is, checked as it comes
in (and the same from the same input in Python, notebook/notes_page.py),
every change to a page as a plain object, what a board shows and in what
order, reminders, notes from Google Keep and from text files. The wiring (the
fourth kind of file, its entry points, its ribbon, Paste in and Link in) is
pinned as text. tests/test_notes_pages_in_a_browser.py exercises it in a
browser.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets, branding
from junoview.notebook.notes_page import NOTE_COLORS, note_cards
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH",
        "jnAliasesOf", "jnLinkAttrs",
        "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnEmpty", "jnLive", "jnWords", "jnName",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnHasLink", "jnMatch", "jnPick", "jnSorted", "jnDueAt", "jnDayOf",
        "jnPad", "jnDueStr", "jnDueSay", "jnDueGone", "jnOp", "jnFromKeep",
        "jnFromText", "jnSig", "jnWash",
        # a note's properties and the page's types are checked too
        "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm", "jnTypesNorm", "jnTypeIcons",
        "jnPropKinds")
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + lift_var(js, "JN_KEEP") + "\n" + src + "\n" + body)


RAW = [
    {"id": "a", "title": "T", "text": "one\ntwo", "color": "red",
     "labels": [" Paper ", "Paper", ""], "pin": True, "made": 5, "at": 7,
     "due": "2026-11-30T09:00", "junk": 1},
    {"id": "b", "items": [{"id": "x", "t": "x", "c": 1}, {"id": "x", "t": "y"},
                          "no", {"id": "z", "t": "z", "l": 1}],
     "text": "gone", "color": "mauve", "due": "soon", "made": 5, "at": 5},
    {"id": "a", "title": "same id", "html": "<p><b>h</b></p>", "text": "h",
     "made": 5, "at": 5,
     "pics": [{"id": "p", "src": PNG, "w": 2.4, "h": 3},
              {"id": "q", "src": "javascript:alert(1)"}, {"src": 4}]},
    "not a note", None,
]


@needs_js
def test_a_note_is_checked_on_the_way_in():
    out = _run("var o={};jnNormCards({cards:" + json.dumps(RAW)
               + ",labels:['Second','Paper','Second']},o);"
               "console.log(JSON.stringify(o));")
    a, b, c = out["cards"]
    assert a == {"id": "a", "title": "T", "text": "one\ntwo", "color": "red",
                 "labels": ["Paper"], "pin": 1, "due": "2026-11-30T09:00",
                 "made": 5, "at": 7}
    # a checklist has items and no words; an id given twice is minted
    assert "text" not in b and "color" not in b and "due" not in b
    assert [i["t"] for i in b["items"]] == ["x", "y", "z"]
    assert len({i["id"] for i in b["items"]}) == 3
    assert b["items"][0]["c"] == 1 and b["items"][2]["l"] == 1
    # two notes of one id are two notes; only a picture is a picture
    assert c["id"] != "a" and c["html"] == "<p><b>h</b></p>"
    assert [(p["id"], p["w"], p["h"]) for p in c["pics"]] == [("p", 2, 3)]
    # the page's labels, then any a note wears that it did not list
    assert out["labels"] == ["Second", "Paper"]


@needs_js
def test_python_keeps_what_the_editor_keeps():
    js = _run("var o={};jnNormCards({cards:" + json.dumps(RAW[:2]).replace(
        '{"id": "x", "t": "y"}', '{"id": "y", "t": "y"}')
        + ",labels:['L']},o);console.log(JSON.stringify(o));")
    raw = json.loads(json.dumps(RAW[:2]).replace(
        '{"id": "x", "t": "y"}', '{"id": "y", "t": "y"}'))
    cards, labels = note_cards({"cards": raw, "labels": ["L"]})
    assert cards == js["cards"]
    assert labels == js["labels"] == ["L", "Paper"]
    names = re.findall(r"\['([a-z]+)','", lift_fn(assets.deck_js(), "jnColors"))
    assert tuple(names) == NOTE_COLORS
    # ...and the whole file, through the loader
    out = as_presentations([{"name": "N", "kind": "notes", "cards": raw,
                             "labels": ["L"], "slides": [{"layout": "blank",
                                                          "panes": []}]}])[0]
    assert out["kind"] == "notes" and out["cards"] == cards
    assert out["labels"] == labels and len(out["slides"]) == 1
    # never on any other kind
    other = as_presentations([{"name": "D", "cards": raw, "slides": []}])[0]
    assert "cards" not in other and "kind" not in other


SIZED = [
    {"id": "a", "title": "wide", "span": 2, "ht": 300.4, "made": 5, "at": 5},
    {"id": "b", "title": "page wide", "span": 6, "made": 5, "at": 5},
    {"id": "c", "title": "out of range", "span": 9, "ht": 99999,
     "made": 5, "at": 5},
    {"id": "d", "title": "not sizes", "span": "3", "ht": True,
     "made": 5, "at": 5},
    {"id": "e", "title": "one column", "span": 1, "ht": -4, "made": 5, "at": 5},
    {"id": "f", "title": "and a half", "span": 1.7, "made": 5, "at": 5},
    {"id": "g", "title": "two and a half", "span": 2.5, "made": 5, "at": 5},
]


@needs_js
def test_a_notes_size_is_kept_the_same_both_sides():
    js = _run("var o={};jnNormCards({cards:" + json.dumps(SIZED)
              + "},o);console.log(JSON.stringify(o));")["cards"]
    py, _ = note_cards({"cards": json.loads(json.dumps(SIZED))})
    assert py == js
    got = [(n.get("span"), n.get("ht")) for n in js]
    # columns from 1.5 to 6 in halves, a height clamped to 60-1600 px;
    # anything else is no size of its own
    assert got == [(2, 300), (6, None), (None, 1600), (None, None),
                   (None, None), (1.5, None), (2.5, None)]


@needs_js
def test_every_change_to_a_page_is_a_plain_object():
    out = _run("""
var d={cards:[]},r=[];
r.push(jnOp(d,{k:'put',note:{id:'a',title:'A',labels:['One'],made:1,at:1}}));
r.push(jnOp(d,{k:'put',note:{id:'b',title:'B',made:1,at:1}}));
r.push(jnOp(d,{k:'put',note:{id:'c',title:'C',made:1,at:1},at:1}));
var put=d.cards.map(function(n){return n.id;});
/* nothing changed is no change */
r.push(jnOp(d,{k:'set',ids:['b'],f:{title:'B'}}));
r.push(jnOp(d,{k:'set',ids:['a','b'],f:{pin:1,color:'red'}}));
r.push(jnOp(d,{k:'set',ids:['a'],f:{pin:null,labels:['Two']}}));
var set=deep(d.cards);
r.push(jnOp(d,{k:'order',ids:['a','b']}));
var order=d.cards.map(function(n){return n.id;});
r.push(jnOp(d,{k:'relabel',from:'Two',to:'Three'}));
var rel=[deep(d.labels),d.cards.map(function(n){return n.labels||null;})];
r.push(jnOp(d,{k:'relabel',from:'Three',to:''}));
var gone=[deep(d.labels||null),d.cards.map(function(n){return n.labels||null;})];
r.push(jnOp(d,{k:'labels',list:['  X ','X','']}));
r.push(jnOp(d,{k:'del',ids:['b','nope']}));
r.push(jnOp(d,{k:'what'}));
console.log(JSON.stringify({r:r,put:put,set:set,order:order,rel:rel,gone:gone,
  labels:d.labels,left:d.cards.map(function(n){return n.id;})}));
""")
    assert out["r"] == [True, True, True, False, True, True, True, True, True,
                        True, True, False]
    assert out["put"] == ["b", "c", "a"]          # the newest first, or at `at`
    by = {n["id"]: n for n in out["set"]}
    assert by["b"]["pin"] == 1 and by["b"]["color"] == "red"
    assert "pin" not in by["a"] and by["a"]["labels"] == ["Two"]
    # only the notes named change places: c stays where it is
    assert out["order"] == ["a", "c", "b"]
    assert out["rel"][0] == ["One", "Three"] and ["Three"] in out["rel"][1]
    assert out["gone"][0] == ["One"] and out["gone"][1] == [None, None, None]
    assert out["labels"] == ["X"] and out["left"] == ["a", "c"]


@needs_js
def test_what_a_board_shows_and_in_what_order():
    out = _run("""
var L=[{id:'1',title:'Alpha',text:'sea ice',made:1,at:9,color:'red'},
 {id:'2',title:'',text:'see https://x.org/a',made:2,at:8,labels:['P']},
 {id:'3',title:'list',items:[{id:'i',t:'Sea'}],made:3,at:7,arch:1},
 {id:'4',title:'bin',text:'sea',made:4,at:6,bin:5},
 {id:'5',title:'beta',text:'',made:5,at:5,due:'2026-11-30',pics:[{src:'x'}]},
 {id:'6',title:'Zed',text:'',made:6,at:4,due:'2026-11-28T10:00'}];
function ids(st){return jnPick(L,st).map(function(n){return n.id;});}
console.log(JSON.stringify({notes:ids({view:'notes'}),arch:ids({view:'arch'}),
 bin:ids({view:'bin'}),due:ids({view:'due'}),lab:ids({view:'label',label:'P'}),
 q:ids({view:'notes',q:'SEA'}),q2:ids({view:'notes',q:'ice sea'}),
 list:ids({view:'notes',type:'list'}),pic:ids({view:'notes',type:'pic'}),
 link:ids({view:'notes',type:'link'}),red:ids({view:'notes',color:'red'}),
 title:jnSorted(L,'title').map(function(n){return n.id;}),
 edited:jnSorted(L,'edited').map(function(n){return n.id;}),
 made:jnSorted(L,'made').map(function(n){return n.id;}),
 soon:jnSorted(L,'due').map(function(n){return n.id;}).slice(0,2),
 mine:jnSorted(L,'mine').map(function(n){return n.id;}),
 words:jnWords({items:[{t:'a'},{t:'b',c:1},{t:'c',l:1}]}),
 names:[jnName({title:'T'}),jnName({text:'\\n  first\\nsecond'}),
   jnName({items:[{t:'one'}]}),jnName({pics:[{}]}),jnName({})]}));
""")
    assert out["notes"] == ["1", "2", "5", "6"]
    assert out["arch"] == ["3"] and out["bin"] == ["4"]
    assert out["due"] == ["5", "6"] and out["lab"] == ["2"]
    # a search reads the archived too, never the bin; every word is asked for
    assert out["q"] == ["1", "3"] and out["q2"] == ["1"]
    assert out["list"] == ["3"] and out["pic"] == ["5"]
    assert out["link"] == ["2"] and out["red"] == ["1"]
    assert out["title"] == ["1", "5", "4", "3", "2", "6"]
    assert out["edited"] == ["1", "2", "3", "4", "5", "6"]
    assert out["made"] == ["6", "5", "4", "3", "2", "1"]
    assert out["soon"] == ["6", "5"] and out["mine"] == list("123456")
    assert out["words"] == "☐ a\n☑ b\n    ☐ c"
    assert out["names"] == ["T", "first", "one", "Picture", "Empty note"]


@needs_js
def test_reminders_read_as_days_and_go_past():
    out = _run("""
var now=new Date(2026,10,24,12,0).getTime();
console.log(JSON.stringify({
 say:['2026-11-24T18:30','2026-11-25','2026-11-23T08:00'].map(function(d){
   return jnDueSay(d,now);}),
 far:jnDueSay('2027-01-05',now).indexOf('2027')>=0,
 gone:['2026-11-24T11:59','2026-11-24T12:01','2026-11-24','2026-11-23']
   .map(function(d){return jnDueGone(d,now);}),
 at:jnDueAt('2026-11-24')===new Date(2026,10,24,9,0).getTime(),
 str:[jnDueStr(now,true),jnDueStr(now,false)],bad:jnDueAt('tomorrow')}));
""")
    assert out["say"] == ["Today, 18:30", "Tomorrow", "Yesterday, 08:00"]
    assert out["far"] is True
    # a date with no time is past when its day is
    assert out["gone"] == [True, False, False, True]
    assert out["at"] is True and out["bad"] == 0
    assert out["str"] == ["2026-11-24T12:00", "2026-11-24"]


@needs_js
def test_notes_from_google_keep_and_from_text_files():
    keep = {"color": "CERULEAN", "isPinned": True, "isArchived": True,
            "isTrashed": False, "title": "T", "textContent": "words",
            "labels": [{"name": "Ideas"}],
            "createdTimestampUsec": 1690000000000000,
            "userEditedTimestampUsec": 1700000000000000,
            "attachments": [{"filePath": "pic.jpeg"}, {"filePath": "no.png"}]}
    lst = {"title": "", "listContent": [{"text": "a", "isChecked": True},
                                        {"text": "b"}]}
    out = _run("console.log(JSON.stringify([jnFromKeep(" + json.dumps(keep)
               + ",{'pic.jpg':{id:'p',src:'x'}}),jnFromKeep(" + json.dumps(lst)
               + "),jnFromKeep({version:1}),jnFromKeep([1]),"
               "jnFromText('plan.md','# My plan\\r\\n\\r\\nfirst\\r\\n- x\\r\\n'),"
               "jnFromText('todo.md','- [ ] one\\n  - [x] two\\n'),"
               "jnFromText('a.txt','hello')]));")
    k, li, none1, none2, md, todo, txt = out
    assert k["color"] == "indigo" and k["pin"] == 1 and k["arch"] == 1
    assert k["labels"] == ["Ideas"] and k["text"] == "words"
    assert k["made"] == 1690000000000 and k["at"] == 1700000000000
    # Takeout names a .jpg's attachment .jpeg
    assert k["pics"] == [{"id": "p", "src": "x"}]
    assert [(i["t"], i.get("c")) for i in li["items"]] == [("a", 1), ("b", None)]
    assert none1 is None and none2 is None
    assert md["title"] == "My plan" and md["text"] == "first\n- x"
    assert [(i["t"], i.get("c"), i.get("l")) for i in todo["items"]] == [
        ("one", None, None), ("two", 1, 1)]
    assert txt["title"] == "a" and txt["text"] == "hello"


@needs_js
def test_a_link_keep_showed_under_a_note_comes_in():
    """Design pass 23: a web link Keep showed under a note, and not in its
    words, is a line of them; one already in the words is not doubled."""
    url = "https://nsidc.org/data/seaice_index"
    a = [{"source": "WEBLINK", "title": "NSIDC", "url": url}]
    out = _run("console.log(JSON.stringify([" + ",".join(
        "jnFromKeep(" + json.dumps(k) + ").text" for k in (
            {"title": "Link", "textContent": "Look at this", "annotations": a},
            {"title": "Link", "textContent": url, "annotations": a},
            {"title": "Link", "textContent": "", "annotations": a})) + "]));")
    assert out == ["Look at this\n" + url, url, url]


@needs_js
def test_a_linked_notes_words_are_known_by_what_they_say():
    out = _run("""
var n={title:'T',text:'x'},s=jnSig(n);
console.log(JSON.stringify({same:jnSig({title:'T',text:'x',color:'red',
  labels:['L'],pin:1})===s,title:jnSig({title:'U',text:'x'})!==s,
 list:jnSig({title:'T',items:[{t:'x'}]})!==s,
 tick:jnSig({title:'',items:[{t:'x'}]})!==jnSig({title:'',items:[{t:'x',c:1}]}),
 wash:jnWash('yellow'),none:jnWash('')}));
""")
    assert out["same"] and out["title"] and out["list"] and out["tick"]
    assert re.fullmatch(r"#[0-9a-f]{6}", out["wash"]) and out["none"] == ""


# ---- the wiring ------------------------------------------------------------

def test_a_notes_page_is_the_fourth_kind_of_file():
    deck = assets.deck_js()
    kinds = assets.load("js/deck/57g-kinds.js")
    assert ("return (k==='logbook'||k==='starboard'||k==='notes')?k:'';"
            in lift_fn(deck, "presKind"))
    assert ":k==='notes'?'notes page':'';" in lift_fn(deck, "kindWord")
    assert "if(k==='notes') return bic('notes');" in lift_fn(deck, "kindIconOf")
    # its ribbon is its own groups and a logbook's Clipboard, Font and
    # Paragraph, and AutoCorrect, in tabs: Home, Insert, Organise, View
    assert "KIND_LABELS.notes={images:'Insert'};" in kinds
    assert ("KIND_TABS.notes=[['.rbn-fontgrp','home'],['.rbn-colourgrp',"
            "'home'],\n    ['.rbn-paragrp','home'],['.rbn-typing','images']"
            "];") in kinds
    assert ("var JN_TEXT_GRPS='.rbn-clip,.rbn-fontgrp,.rbn-colourgrp,"
            ".rbn-paragrp,'\n    +'.rbn-typing';") in kinds
    html = assets.deck_html()
    for grp, tab in (("rbn-jnnew", "home"), ("rbn-jnins", "images"),
                     ("rbn-jnlinks", "images"), ("rbn-jnfind", "jnorg"),
                     ("rbn-jntypes", "jnorg"), ("rbn-jnlabs", "jnorg"),
                     ("rbn-jnshow", "view"), ("rbn-jnpanes", "view")):
        at = html.index(f'class="rbn-grp {grp}"')
        assert f'data-tab="{tab}"' in html[at:at + 160], grp
        assert 'data-kinds="notes"' in html[at:at + 160], grp
    assert 'data-tab="home"\n            data-kinds="logbook notes"' in html
    # Import and a presentation or a logbook of notes are File's
    for mi in ("mi-jn-keep", "mi-jn-text", "mi-jn-todeck", "mi-jn-tolog"):
        assert f'id="{mi}" data-kinds="notes"' in html, mi
    for gone in ("rbn-jnuse", "rbn-jnfile", "rbn-jnout"):
        assert gone not in html, gone
    css = assets.deck_css()
    assert ('.deck.kind-notes #edit-tools .rbn-grp:not([data-kinds~="notes"])'
            ':not(.rbn-lay)') in css
    # it is never shown as a talk, joined into one, or linked in as a part
    assert "&&presKind(pres)==='notes') m='edit';" in deck
    assert "p.kind!=='notes'" in lift_fn(deck, "partSource")
    assert "presKind(x.d)!=='notes'" in lift_fn(deck, "folderJoin")
    # undo reaches a note, and only a notes page's snapshot holds notes
    assert "cards:(pres.kind==='notes'&&pres.cards)||undefined," in deck
    for icon in ("notes", "checklist", "archive"):
        assert icon in branding._ICON_PATHS
    for name in ("59-notes", "59b-notes-board", "59c-notes-page", "59d-notes-in"):
        assert name in assets.DECK_PARTS
    assert "jnBoot();" in assets.load("js/deck/99-boot.js")


def test_every_place_that_makes_a_file_makes_a_notes_page():
    html, page = assets.deck_html(), assets.page_template()
    for pid, words in (("mi-newnotes", "Notes"), ("fc-new-notes", "Notes")):
        at = html.index(f'id="{pid}"')
        assert words in html[at:html.index("</button>", at)], pid
    for pid, words in (("pr-newnotes", "New notes page"),
                       ("welcome-newnotes", "New notes page"),
                       ("presentation-hub-notes", "New notes page"),
                       ("pj-newnotes", "Notes")):
        at = page.index(f'id="{pid}"')
        assert words in page[at:page.index("</button>", at)], pid
    deck = assets.deck_js()
    assert "'sht-new-notes',bic('notes'),'Notes'" in deck
    assert "id='pjt-new-notes'" in deck
    # the reader's Home opens the editor for it, as for the other kinds
    app = assets.app_js()
    assert "'#welcome-newlog,#welcome-newstar,#welcome-newnotes,#welcome-keep,'" in app


def test_paste_in_and_link_in_are_the_owners_words():
    js = assets.load("js/deck/59d-notes-in.js")
    for verb in ("'Paste in'", "'Link in'"):
        assert verb in js, verb
    # the pane's two buttons under every note, and the new-document question
    assert "jnPutIn([{page:page,id:n.id}],false);" in js
    assert "jnPutIn([{page:page,id:n.id}],true);" in js
    assert "ok:'Paste in',alt:'Link in'" in js
    html = assets.deck_html()
    at = html.index('id="et-notes"')
    assert "From notes" in html[at:html.index("</button>", at)]
    # a linked box is not typed in, and nothing marks it on the slide
    deck = assets.deck_js()
    assert "jnEditsNote(idx)" in deck
    assert "if(a.note) return false;" in lift_fn(deck, "textClickArm")
    # a logbook's linked paragraphs carry the note's id, and only an id
    assert "put('data-nt',(p.nt&&/^[A-Za-z0-9_-]{1,40}$/.test(p.nt))?p.nt:'');" \
        in deck
    # followed as a document is opened, as a note changes, and after an undo
    assert "jnLinksOnLoad();" in lift_fn(deck, "histReset")
    assert "jnLinksFollow();" in lift_fn(deck, "histRestore")
    assert "jnLinksFollow();" in lift_fn(deck, "jnChanged")


def test_file_control_has_the_projects_notes_between_the_files_and_settings():
    """Every project has the project's notes in File control between the
    files and settings, in List and in Large icons. The page has no back to
    file button, the saved location is on hover over the title, and the add
    files button is in the ribbon."""
    deck, html = assets.deck_js(), assets.deck_html()
    draw = lift_fn(deck, "folderPageDraw")
    foot = draw[draw.index("function foot(){"):]
    assert (foot.index("col.appendChild(jnControl(nm));")
            < foot.index("col.appendChild(fdpSettings());"))
    assert draw.count("foot();") == 2
    # a note being written there is not drawn over
    assert "if(typeof jnControlBusy==='function'&&jnControlBusy(nm)){" in draw
    # the board makes a project its notes page as the first note is kept
    assert "lazy:function(){return jnProjNewPage(nm);}," in lift_fn(
        deck, "jnControl")
    assert "if(!page) page=(o.makePage&&o.makePage())||'';" in lift_fn(
        deck, "jnEditor")
    # List and Large icons, and no third view to find the notes in
    assert "'notes'" not in lift_fn(deck, "fdpViewBar")
    # said on hover over the title, with the project's counts; nothing of
    # either on the page
    assert "h.title=fdpCountWords(b)+'\\n'+kept+" in draw
    assert "fdpEl('div','fdp-sub')" not in draw
    for gone in ("Back to file", "fdp-location", "fdpAddHereBtn",
                 "fdp-pastehint", "fdp-addbtn"):
        assert f"'{gone}" not in deck and f"{gone}(" not in deck, gone
    at = html.index('id="fc-upload"')
    assert "Add files" in html[at:html.index("</button>", at)]


def test_file_controls_ribbon_is_there_whatever_file_is_open():
    """With a notes page open, File control's own tab must still have its
    buttons (a notes page puts every group but its own away)."""
    deck, css = assets.deck_js(), assets.deck_css()
    assert "!n.closest('.rbn-fcnew,.rbn-fcfiles,.rbn-fcfolder')" in lift_fn(
        deck, "kindHides")
    assert (".deck.kind-notes #edit-tools .rbn-grp:not([data-kinds~=\"notes\"])"
            ":not(.rbn-lay):not([data-tab=\"folder\"])" in css)
    # a Present tab with nothing on it is not in the strip
    assert "tabHasContent('present')" in lift_fn(deck, "syncTabStrip")


def test_a_press_is_heard_while_a_note_is_being_written():
    """Pressing anything else while a note is being written must not close
    the note and draw the page again under the press, which would need the
    press twice."""
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    assert "document.addEventListener('click',outside,true);" in board
    assert "if(drawT||jnAfterPress(B.drawSoon)) return;" in board
    assert "jnPressBoot();" in lift_fn(deck, "jnBoot")
    # Keep in moves the note being written, which goes on being written
    assert "if(B.take) B.take.setPage(s.value);" in board


def test_speaker_notes_say_so():
    """Notes is the notes pages now; what the presenter reads is Speaker
    notes, in all three places that open the pane."""
    html = assets.deck_html()
    for door in ('id="notes-btn"', 'id="hm-notes"', 'data-pane="notespane"'):
        at = html.index(door)
        words = re.sub(r"<[^>]+>", " ", html[at:html.index("</button>", at)])
        assert "Speaker notes" in re.sub(r"\s+", " ", words.split(">", 1)[1]), door
