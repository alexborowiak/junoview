"""A collection becomes a presentation, and back.

"Make slides" options: pick and order boxes, each becomes a slide;
view it as a deck and go back and forth between the two modes, the same
boxes underneath.

The logic lives in one deck part, 64b-collection-slides.js, and most of it
is pure over a deck and a collection. These tests lift it and run it under
node (the engine tests/test_js_contract.py already finds), with the
notebook's own slide builder (autoDeckBuild) doing the building, so what is
pinned is what Update does to a deck. The browser drive is
tests/test_collection_to_slides_in_a_browser.py.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var, refs_js, shapes_js
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations

PART = "js/deck/64b-collection-slides.js"

CPS_FNS = (
    "cpsHash", "cpsPlain", "cpsNoteParts", "cpsTitle", "cpsEmpty", "cpsWant",
    "cpsById", "cpsWanted", "cpsUnderNotes", "cpsSayOf", "cpsNotesOf",
    "cpsKnownIds", "cpsColSig",
    "cpsItemOf", "cpsTie", "cpsColOf", "cpsCome",
    "cpsSlideItem", "cpsShows", "cpsTextHash", "cpsCtSet", "cpsEdited",
    "cpsGeom",
    "cpsPartsOf", "cpsPartsWant", "cpsMetrics", "cpsSection", "cpsCellKind",
    "cpsSlidesFor", "cpsStamp", "cpsTitleSlide", "cpsBuildDeck",
    "cpsDiff", "cpsRankOf", "cpsOrdered", "cpsInsertAt", "cpsUnlinkBox",
    "cpsUnlinkSlide", "cpsUnlink", "cpsApply", "cpsReshape",
    "cpsSlideItemOfBoxes",
    "cpsBoxMd", "cpsPlainTitle", "cpsReading", "cpsFromDeck",
    "cpsLinkDeck",
    # text boxes, shapes and animations onto the slides, and back
    "cpsTransOf", "cpsFurnSlide", "cpsRideGeom", "cpsHostObj",
    "cpsRiderAnnot", "cpsRidersOnto", "cpsAnimSlides", "cpsRiderAnim",
    "cpsFurnFrom", "cpsPageAr", "cpsPicFrom",
)
#: what those ask of the collection's parts
COL_FNS = ("colId", "colRefsOf", "colCellTitle", "colKey", "colIsFurn",
           "colBoxMin", "colShapeIds", "colHex", "colAnimFxs", "colMotionIds")
TOOL_FNS = ("colRideMap", "colFurnSize", "colInkOn")


def _harness() -> str:
    """The pure half, with the notebook's own slide builder and the few deck
    helpers it reads. The DOM-bound ones are stubs that say "no kept copy
    here" (a kept copy is the deck's EMBED, not in node)."""
    cps = assets.load(PART)
    auto = assets.load("js/deck/11-autodeck.js")
    col = assets.load("js/deck/64-collections.js")
    marks = assets.load("js/deck/57a-part-changes.js")
    tools = assets.load("js/deck/64d-presentation-tools.js")
    ann = assets.load("js/deck/15-annotations.js")
    sel = assets.load("js/deck/25-selecting.js")
    sets = assets.load("js/deck/40-captions-and-components.js")
    out = [
        "var window={};",
        lift_fn(marks, "partHash"),
        refs_js(),
    ] + [lift_fn(col, n) for n in COL_FNS] + [
        lift_fn(tools, n) for n in TOOL_FNS] + [
        lift_var(col, "COL_PFX"),
        "var COL_W=464,COL_BODY_TOP=64,COL_SH_LINE='#ff6b57',SW_DEFAULT=3;",
        "function tokVal(v){return v;}",
        "function defaultLine(){return '#ff6b57';}",
        lift_fn(ann, "animOut"),
        # where an arrow's ends are drawn needs a page
        "function tiedEnds(){return [];}",
        lift_fn(sel, "tieAt"), lift_fn(sel, "retieAfter"),
        lift_fn(sets, "cmpMark"), lift_fn(sets, "cmpUnmark"),
        lift_var(auto, "AUTO_KINDS"),
        lift_fn(auto, "autoDeckBuild"),
        # the measured half needs a page; the builder's own estimate stands
        "function autoDeckMake(plan){return autoDeckBuild(plan);}",
        "function embedIfAbsent(a){}",
        "function cloneBody(){return null;}",
        "function normRef(r){return r;}",
        "function embFor(){return null;}",
        "function resolveRef(){return null;}",
        lift_var(cps, "CPS_UNDER"),
        lift_var(cps, "CPS_PART"),
        lift_var(cps, "CPS_LAY"),
        lift_var(cps, "CPS_OVER"),
    ]
    out += [lift_fn(cps, n) for n in CPS_FNS]
    out.append(
        "function cell(id,ref,title,extra){var o={id:id,k:'cell',ref:ref,"
        "src:ref.split('::')[0],title:title,meta:{kind:'figure'}};"
        "for(var k in (extra||{})) o[k]=extra[k];return o;}\n"
        "function note(id,md,extra){var o={id:id,k:'note',md:md};"
        "for(var k in (extra||{})) o[k]=extra[k];return o;}\n"
        "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
        "function make(model,ids,opts){var by=cpsById(model);"
        "return cpsBuildDeck(model,ids.map(function(i){return by[i];}),"
        "opts||{under:'notes',title:true});}\n"
        "function build(list){return cpsSlidesFor(list,false);}\n"
        "function byCi(d,id){return d.slides.filter(function(s){"
        "return s.ci===id;})[0];}\n"
        "function box(s,cr){return (s.annots||[]).filter(function(a){"
        "return a.cr===cr;})[0];}\n"
        "function cis(d){return d.slides.map(function(s){"
        "return s.ci||null;});}\n")
    return shapes_js() + "\n".join(out)


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_harness() + "\n" + body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith(("{", "["))][-1])


MODEL = """
var model={name:'blocking',kind:'collection',slides:[],items:[
  cell('a','nb::fig1','Mean Z500',{under:[note('a1','why it matters')]}),
  note('b','# Why _blocking_ matters\\n\\nBlocking highs **stall** the '
    +'westerlies.'),
  cell('c','nb::fig2','z500_anom field'),
  note('h','## Methods')]};
"""


# ---------------------------------------------------------------------------
# the part, its place and its doors
# ---------------------------------------------------------------------------

def test_a_chart_keeps_its_type_through_link_and_unlink():
    # a chart's ct is its type; the collection's word hash is a text box's
    out = _run("""
var deck={slides:[{annots:[
  {k:'chart',ct:'pie',ci:'a',cr:'body',cats:['x'],series:[]},
  {k:'text',text:'hi',ci:'b',cr:'body',ct:'zz'}]}]};
cpsCtSet(deck.slides[0].annots[0]);
var kept=deck.slides[0].annots[0].ct;
var edited=[cpsEdited(deck.slides[0].annots[0]),
  cpsEdited(deck.slides[0].annots[1])];
cpsUnlink(deck);
console.log(JSON.stringify({kept:kept,edited:edited,
  after:deck.slides[0].annots.map(function(a){return a.ct||null;})}));
""")
    assert out == {"kept": "pie", "edited": [False, True],
                   "after": ["pie", None]}


def test_a_box_speaker_notes_go_onto_its_slide():
    # a box's own speaker notes (written on the canvas) reach its slide,
    # before its linked items, and alone when those are left out
    out = _run(MODEL + """
model.items[0].say='Say this first';
model.items[2].say='Only words';
var d=make(model,['a','c']);
var e=make(model,['a','c'],{under:'none',title:false});
console.log(JSON.stringify({a:byCi(d,'a').notes,c:byCi(d,'c').notes,
  none:byCi(e,'a').notes,cs:byCi(e,'a').cs||null}));
""")
    assert out == {"a": "Say this first\n\nwhy it matters",
                   "c": "Only words", "none": "Say this first",
                   "cs": out["cs"]}
    # the slide remembers what it was given, so Update can keep it up
    assert out["cs"]


def test_speaker_notes_are_kept_up_wherever_the_linked_items_go():
    # a deck whose linked items are slides of their own, or left out, takes
    # a box's changed speaker notes, and gives an added box its own
    out = _run(MODEL + """
var got=['slides','none'].map(function(under){
  var m=deep(model);m.items[0].say='one';
  var d=make(m,['a'],{under:under,title:false});
  d.col.known=['a','a1'];
  m.items[0].say='one, changed';m.items[1].say='two';
  var diff=cpsDiff(d,m);
  cpsApply(d,m,diff,{add:true},build);
  return [byCi(d,'a').notes,byCi(d,'b').notes,byCi(d,'c').notes||null];
});
console.log(JSON.stringify(got));
""")
    assert out == [["one, changed", "two", None]] * 2


def test_an_arrow_stays_on_its_box_when_the_box_before_it_goes():
    # an arrow names its box by its place on the slide, which moves up when
    # the heading over the words is taken away
    out = _run(MODEL + """
var d=make(model,['b'],{under:'notes',title:false}),s=byCi(d,'b');
var at=s.annots.indexOf(box(s,'text'));
s.annots.push({k:'arrow',x1:1,y1:1,x2:2,y2:2,c1:{i:0},c2:{i:at}});
var m=deep(model);m.items[1].md='Blocking highs stall the westerlies.';
cpsApply(d,m,cpsDiff(d,m),{},build);
var w=s.annots.filter(function(a){return a.k==='arrow';})[0];
console.log(JSON.stringify({parts:s.annots.map(function(a){
  return a.cr||a.k;}),c1:w.c1||null,c2:w.c2,
  words:s.annots.indexOf(box(s,'text'))}));
""")
    assert "title" not in out["parts"]
    assert out["c2"] == {"i": out["words"]}
    # the end that was on the heading is free
    assert out["c1"] is None


def test_update_offers_a_new_order_when_nothing_else_changed():
    """The order row is offered ticked when the collection was put in
    another order since the last update. Slides in an order of your own,
    with the collection as it was, are up to date."""
    js = assets.load(PART)
    out = _run(lift_fn(js, "cpsUpdateAsk") + MODEL + """
var asked=null,said=[],now=model,cur=0;
var d=make(model,cpsKnownIds(model,'notes'),{under:'notes',title:false}),
  pres=d;
pres.col.name='blocking';pres.col.sig=cpsColSig(model);
pres.col.known=cpsKnownIds(model,'notes');
function flushTextEdits(){}
function stpBareFor(fn){return fn();}
function colModel(){return now;}
function colTitleOf(it){return it.id;}
function slideTitle(){return '';}
function slideNo(i){return i+1;}
function markDirty(){}
function toast(t){said.push(t);}
function toastActs(t){said.push(t);}
function askYes(o){asked=['yes'];}
function askText(o){asked=o.rows.map(function(r){return [r.k,r.value];});}
function ask(){asked=null;said=[];cpsUpdateAsk();return [asked,said];}
var out=[ask()];
pres.slides.reverse();out.push(ask());
pres.slides.reverse();
now=deep(model);now.items.reverse();out.push(ask());
console.log(JSON.stringify(out));
""")
    fine = [None, ["Up to date with “blocking”"]]
    assert out[0] == fine
    assert out[1] == fine
    assert out[2] == [[["order", True]], []]


def test_a_picture_goes_into_a_collection_as_its_slide_shows_it():
    out = _run("""
function picSrc(a){return a.src;}
var pic={k:'image',src:'data:image/png;base64,whole',x:10,y:10,w:40,h:40,
  win:{x:0,y:0,w:50,h:100}},deck={slides:[{annots:[pic]}]};
function srcs(seen){return cpsFromDeck(deck,function(){return {};},seen)
  .items.map(function(i){return i.src;});}
console.log(JSON.stringify([srcs(),
  srcs(new Map([[pic,'data:image/png;base64,part']]))]));
""")
    assert out == [["data:image/png;base64,whole"],
                   ["data:image/png;base64,part"]]


def test_it_is_a_deck_part_right_after_collections():
    parts = assets.DECK_PARTS
    i = parts.index("64-collections")
    assert parts[i + 1] == "64b-collection-slides"
    assert "cpsBoot();" in assets.load("js/deck/99-boot.js")
    js = assets.load(PART)
    # declarations only: everything at load runs from the boot sequence
    assert "function cpsBoot(){" in js


def test_the_collection_carries_only_small_hooks():
    """64-collections.js carries only small hooks into the slides code: one
    control in the head's tool row, one in Add a note (the note's editor
    commits the fresh copy, which Back to the collection's stored-copy view
    needs), and one where a collection is stored outside its own tab
    (colCommit), which also reaches the project file. The menus' keys
    (colMenuClose and the keydown beside it) are fixed in place, being the
    code More's menu shares."""
    col = assets.load("js/deck/64-collections.js")
    # ...and a fourth: a collected cell with no `meta` is read the way
    # Make as collection reads one
    # ...and a fifth: Create slides on a collection's tab is its Make as
    # presentation
    assert col.count("cps") == 6
    assert ("if(typeof cpsMakeDialog==='function') cpsMakeDialog(name);"
            in col)
    assert "    var m=it.meta||cpsMetaOf(it.ref);" in col
    assert ("    cpsTools(tools,model);") in col
    assert "var m2=colModel(model.name)||model,w2=colWhere(m2,it.id);" in col
    assert "colEditNote(card,w2?w2.item:it,m2);" in col
    commit = lift_fn(col, "colCommit")
    assert "cpsColKept(model.name);" \
        in commit


def test_every_door_is_there_with_words():
    js = assets.load(PART)
    tools = lift_fn(js, "cpsTools")
    # the collection's head: icon and words, never an icon alone
    assert "colBtn(bic('newdeck'),'Make slides'" in tools
    assert "colBtn(bic('present'),'Open slides'" in tools
    deck = assets.deck_html()
    where = deck.split('id="deck-where"')[1].split("</span>\n")[0]
    # Back to the collection sits in the corner the deck already gives its
    # part chip, beside the slide count -- not a ribbon row of its own --
    # as the part chip does: an icon and one word on the count's line, the
    # whole sentence its name and its tip (fix round: a third line of the
    # 171px column cost the strip 28px on a 600px laptop)
    assert 'id="where-col"' in where and 'data-ic="newcol"' in where
    assert 'aria-label="Back to the collection"' in where
    assert ">Collection</span>" in where
    chip = lift_fn(js, "cpsChipSync")
    assert "var said=ok?('Back to the collection “'+c.name+'”')" in chip
    menu = deck.split('id="dc-menu"')[1].split('id="mi-del"')[0]
    assert 'id="mi-tocol"' in menu and "Make as collection" in menu
    assert 'id="mi-colupd" hidden' in menu
    boot = lift_fn(js, "cpsBoot")
    assert "menuAction('#mi-tocol',cpsToCollection);" in boot
    assert "menuAction('#mi-colupd',cpsUpdateAsk);" in boot
    # ...and the Home tab's Update menu, where a deck keeps up to date
    assert "cpsUpdMenu(hum);" in assets.load("js/deck/45-images.js")
    assert "if(typeof cpsChipSync==='function') cpsChipSync();" \
        in assets.load("js/deck/15-annotations.js")


def test_it_is_made_by_create_slides_own_path():
    js = assets.load(PART)
    # the notebook's slide builder, measured as Create slides measures
    assert "} else pr=autoDeckMake(plan);" in lift_fn(js, "cpsSlidesFor")
    auto = assets.load("js/deck/11-autodeck.js")
    assert "    var pr=autoDeckMake(plan);\n" in \
        lift_fn(auto, "autoDeckImport")
    # kept as every new deck is -- by the importer, under a free name (the
    # importer's own loop) -- and opened as any deck is
    keep = lift_fn(js, "cpsKeepMade")
    assert "while(savedByName(nm)||draftGet(nm)){k++;nm=base+'-'+k;}" in keep
    assert ("return importDeckText(JSON.stringify({presentations:[d]}),true)"
            "?nm:'';") in keep
    assert "try{openDeck('edit');}finally{deckOpenLight=false;}" in \
        lift_fn(js, "cpsShowMade")
    # ...and where this browser has no room, the importer's own way, which
    # opens it from the object in hand
    opened = lift_fn(js, "cpsOpenMade")
    assert ("if(!importDeckText(JSON.stringify({presentations:[deck]}),false,"
            "\n        'keep')) return 0;") in opened
    # its kept copies travel: every frame is captured as Create slides does
    assert "if(a&&a.k==='cell') embedIfAbsent(a);" in \
        lift_fn(js, "cpsSlidesFor")


def test_the_links_outlive_rename_delete_and_undo():
    save = assets.load("js/deck/60-saving-and-export.js")
    assert "var unlinked=cpsDeleted(nm);" in lift_fn(save, "deletePresByName")
    assert save.count("cpsRenamed(old,nm);") == 2
    decks = assets.load("js/deck/10-decks.js")
    norm = lift_fn(decks, "normPres")
    for keep in ("if(typeof s.ci==='string'&&s.ci) o.ci=s.ci;",
                 "if(typeof s.cs==='string'&&s.cs) o.cs=s.cs;",
                 "if(typeof p.col.sig==='string'&&p.col.sig) "
                 "out.col.sig=p.col.sig;",
                 "if(Array.isArray(p.col.known))"):
        assert keep in norm, keep
    # ...and the parts a slide's box gave it (fix round)
    assert "if(typeof s.cp==='string'&&o.ci) o.cp=s.cp;" in norm
    # Ctrl+Z puts a deck's link back as it was -- through what happened
    # to collections since the step was taken (fix round: an ordinary
    # Ctrl+Z after a rename put the old name back, "its collection is
    # gone", and after a delete linked the deck again)
    assert "      col:pres.col||null,\n" in lift_fn(decks, "histState")
    restore = lift_fn(decks, "histRestore")
    assert ("if(d.col) pres.col=d.col; else delete pres.col;\n"
            "    /* ...through what happened to collections since the step "
            "was taken:\n       renamed, the link names the new name; "
            "deleted, there is no link */\n"
            "    if(typeof cpsHistFix==='function') cpsHistFix();") in restore
    js = assets.load(PART)
    fix = lift_fn(js, "cpsHistFix")
    assert "c.name=cpsColNow(c.name);" in fix
    assert ("if(cpsGoneCols[c.name]&&!isColPres(presentationByName(c.name)))"
            in fix)
    assert "cpsRenames[old]=nm;" in lift_fn(js, "cpsRenamed")
    assert "cpsGoneCols[nm]=1;" in lift_fn(js, "cpsDeleted")


# ---------------------------------------------------------------------------
# the words a box takes
# ---------------------------------------------------------------------------

def test_a_notes_heading_is_its_title_and_a_name_keeps_its_underscore():
    out = _run("console.log(JSON.stringify(["
               "cpsNoteParts('# Why _this_ **matters**\\n\\nbody\\n'),"
               "cpsNoteParts('## z500_anom field ##\\nx'),"
               "cpsNoteParts('plain words'),"
               "cpsPlain('`code` and *em* and a * b * c')]));")
    assert out[0] == {"title": "Why this matters", "body": "body"}
    assert out[1] == {"title": "z500_anom field", "body": "x"}
    assert out[2] == {"title": "", "body": "plain words"}
    assert out[3] == "code and em and a * b * c"


# ---------------------------------------------------------------------------
# Make slides
# ---------------------------------------------------------------------------

def test_make_builds_one_slide_per_box_in_the_chosen_order():
    out = _run(MODEL + """
var d=make(model,['c','a','b','h'],{under:'notes',title:true});
console.log(JSON.stringify({col:d.col,cis:cis(d),
  title:d.slides[0].annots.map(function(a){return [a.text,a.cr||null];}),
  c:byCi(d,'c').annots.map(function(a){return [a.k,a.ci,a.cr,a.ref||null];}),
  b:byCi(d,'b').annots.map(function(a){return [a.k,a.cr,a.text,a.md||0];}),
  h:byCi(d,'h').annots.map(function(a){return [a.text,a.cr];}),
  notes:byCi(d,'a').notes,diff:cpsDiff(d,model)}));
""")
    # a title slide, then the boxes in the order chosen, one each
    assert out["cis"] == [None, "c", "a", "b", "h"]
    assert out["col"]["name"] == "blocking"
    assert out["col"]["under"] == "notes"
    assert out["col"]["known"] == ["a", "b", "c", "h"]
    assert out["title"][0] == ["blocking", "name"]
    # a cell: its title over its kept copy's frame, both naming the box
    assert ["text", "c", "title", None] in out["c"]
    assert ["cell", "c", "cell", "nb::fig2"] in out["c"]
    # a note: its heading the title, its words a Markdown box
    assert ["text", "title", "Why blocking matters", 0] in out["b"]
    assert ["text", "text", "Blocking highs **stall** the westerlies.", 1] \
        in out["b"]
    # a heading-only note is a section's opening slide
    assert out["h"] == [["Methods", "title"]]
    # what is linked under a box: its slide's speaker notes
    assert out["notes"] == "why it matters"
    # and straight after it is made, Update has nothing to take
    diff = out["diff"]
    assert diff["writes"] == [] and diff["notes"] == []
    assert diff["fresh"] == [] and diff["unshown"] == []
    assert diff["gone"] == [] and diff["changed"] == 0


def test_linked_items_can_be_their_own_slides_after_the_box():
    out = _run(MODEL + """
var d=make(model,['a','b'],{under:'slides',title:false});
console.log(JSON.stringify({cis:cis(d),known:d.col.known,
  diff:cpsDiff(d,model)}));
""")
    assert out["cis"] == ["a", "a1", "b"]
    # the boxes left out are known: Update will not call them new
    assert out["known"] == ["a", "a1", "b", "c", "h"]
    assert [i["id"] for i in out["diff"]["unshown"]] == ["c", "h"]
    assert out["diff"]["fresh"] == []


# ---------------------------------------------------------------------------
# Update from the collection
# ---------------------------------------------------------------------------

UPDATE = MODEL + """
var d=make(model,['a','b','c'],{under:'notes',title:true});
/* what you did to the slides */
box(byCi(d,'a'),'cell').x=40;
box(byCi(d,'a'),'cell').anim={type:'fade',order:0};
box(byCi(d,'b'),'title').text='My own title';
byCi(d,'c').annots.push({k:'text',x:5,y:80,w:30,h:8,text:'added by me'});
/* what changed in the collection */
var m2=deep(model);
m2.items[1].md='# Why _blocking_ matters\\n\\n'
  +'Blocking highs stall them for days.';
m2.items.splice(2,1);                                   /* c left */
m2.items.splice(1,0,cell('e','nb::fig3','New figure'));  /* e, after a */
m2.items.push(note('n','# Added later\\n\\nA late note.'));
var diff=cpsDiff(d,m2);
"""


def test_update_takes_the_collections_changes_and_keeps_yours():
    out = _run(UPDATE + """
var did=cpsApply(d,m2,diff,{add:true,gone:'mark'},build);
console.log(JSON.stringify({
  diff:{writes:diff.writes.length,
    fresh:diff.fresh.map(function(i){return i.id;}),
    unshown:diff.unshown.map(function(i){return i.id;}),gone:diff.gone,
    ordered:diff.ordered},
  did:did,cis:cis(d),
  a:box(byCi(d,'a'),'cell'),
  bTitle:box(byCi(d,'b'),'title').text,bText:box(byCi(d,'b'),'text').text,
  c:d.slides[4],known:d.col.known,sig:d.col.sig===cpsColSig(m2),
  again:cpsDiff(d,m2)}));
""")
    # only the note's words changed in the collection, so only they are
    # written; the title you retyped was not changed there and stays yours
    assert out["diff"]["writes"] == 1
    assert out["bTitle"] == "My own title"
    assert out["bText"] == "Blocking highs stall them for days."
    # the frame you moved and animated is where you left it
    assert out["a"]["x"] == 40 and out["a"]["anim"]["type"] == "fade"
    # the new boxes come in at their place in the collection's order: e
    # straight after a, the late note at the end (after the slide whose
    # box left, which is now a slide of your own)
    assert out["diff"]["fresh"] == ["e", "n"]
    assert out["cis"] == [None, "a", "e", "b", None, "n"]
    assert out["did"]["added"] == 2 and out["did"]["marked"] == 1
    # the slide removed from the collection is kept, unlinked, with your added text and
    # a comment that says why
    c = out["c"]
    assert "ci" not in c
    assert not [a for a in c["annots"] if a.get("ci")]
    assert any(a.get("text") == "added by me" for a in c["annots"])
    assert "no longer in the collection" in c["comments"][-1]["text"]
    # the deck now knows what it took; asked again, nothing is left
    assert out["known"] == ["a", "e", "b", "h", "n"] and out["sig"]
    again = out["again"]
    assert again["writes"] == [] and again["fresh"] == []
    assert again["gone"] == [] and again["changed"] == 0


def test_a_slide_whose_box_left_can_go_instead():
    out = _run(UPDATE + """
cpsApply(d,m2,diff,{add:false,gone:'remove'},build);
console.log(JSON.stringify({cis:cis(d),unshown:cpsDiff(d,m2).unshown.map(
  function(i){return i.id;})}));
""")
    assert out["cis"] == [None, "a", "b"]
    # declined, the new boxes are known now: offered again as left out,
    # with the heading note the deck was made without
    assert out["unshown"] == ["e", "h", "n"]


def test_a_title_changed_on_both_sides_is_asked_about():
    """A title retyped on the slide, which the collection then changed too,
    is a clash: Update keeps the slide's words unless the collection's are
    taken."""
    out = _run(UPDATE + """
cpsApply(d,m2,diff,{add:true,gone:'keep'},build);
var m3=deep(m2);
m3.items[2].md='# Blocking, again\\n\\nBlocking highs stall them for days.';
var k=deep(d),t=deep(d);
var dk=cpsDiff(k,m3);cpsApply(k,m3,dk,{},build);
var dt=cpsDiff(t,m3);cpsApply(t,m3,dt,{mine:'take'},build);
console.log(JSON.stringify({writes:dk.writes.length,clash:dk.clash.length,
  kept:box(byCi(k,'b'),'title').text,taken:box(byCi(t,'b'),'title').text,
  again:cpsDiff(k,m3).clash.length,
  /* the collection's own change on a box you did not touch is written */
  untouched:(function(){var u=make(model,['b'],{under:'notes',title:false});
    var dd=cpsDiff(u,m3);cpsApply(u,m3,dd,{},build);
    return [dd.writes.length,dd.clash.length,box(byCi(u,'b'),'title').text];
  })()}));
""")
    assert out["clash"] == 1 and out["writes"] == 0
    assert out["kept"] == "My own title"
    assert out["taken"] == "Blocking, again"
    # seen: the next Update does not ask about it again
    assert out["again"] == 0
    assert out["untouched"] == [2, 0, "Blocking, again"]


def test_words_typed_into_a_linked_box_are_not_overwritten_silently():
    """The reviewer's case (n_conflict.py): words added to a note's box on
    the slide, and the note's words changed in the collection."""
    out = _run("""
var model={name:'C',kind:'collection',slides:[],items:[
  note('n','# Findings\\n\\nThe ridge persists.')]};
var deck=make(model,['n'],{under:'notes',title:false});
var b=box(deck.slides[0],'text');
b.text='The ridge persists. I add: see the 1983 case.';
model.items[0].md='# Findings\\n\\nThe ridge persists for a week.';
var d=cpsDiff(deck,model);
cpsApply(deck,model,d,{},build);
console.log(JSON.stringify({writes:d.writes.length,clash:d.clash.length,
  after:b.text}));
""")
    assert out == {"writes": 0, "clash": 1,
                   "after": "The ridge persists. I add: see the 1983 case."}


def test_order_follows_the_collection_only_when_asked():
    out = _run(MODEL + """
var d=make(model,['c','b','a'],{under:'notes',title:true});
/* a slide of your own after b's */
d.slides.splice(3,0,{layout:'blank',panes:[],annots:[{k:'text',text:'mine'}]});
var diff=cpsDiff(d,model);
var kept=cis(d);
cpsApply(deep(d),model,diff,{},build);
var o=deep(d);cpsApply(o,model,cpsDiff(o,model),{order:true},build);
console.log(JSON.stringify({ordered:diff.ordered,kept:kept,
  after:o.slides.map(function(s){
    return s.ci||(s.annots[0]||{}).text||null;})}));
""")
    assert out["ordered"] is False
    assert out["kept"] == [None, "c", "b", None, "a"]
    # the title slide stays first; your own slide travels with b's
    assert out["after"] == ["blocking", "a", "b", "mine", "c"]


def test_speaker_notes_you_wrote_are_not_taken_away():
    out = _run(MODEL + """
var d=make(model,['a','b'],{under:'notes',title:false});
var e=deep(d);
byCi(e,'a').notes='why it matters\\n\\nand a line of my own';
var m2=deep(model);m2.items[0].under[0].md='why it matters now';
var dd=cpsDiff(d,m2),de=cpsDiff(e,m2);
cpsApply(d,m2,dd,{},build);cpsApply(e,m2,de,{},build);
console.log(JSON.stringify({untouched:byCi(d,'a').notes,
  yours:byCi(e,'a').notes,added:de.notes[0].added}));
""")
    # notes still as the collection gave them are replaced...
    assert out["untouched"] == "why it matters now"
    # ...yours keep your words, and the collection's new ones come under
    assert out["yours"] == ("why it matters\n\nand a line of my own"
                            "\n\nwhy it matters now")
    assert out["added"] is True


def test_a_slide_whose_boxes_you_deleted_is_still_its_items_slide():
    out = _run(MODEL + """
var d=make(model,['a','b','c'],{under:'notes',title:false});
byCi(d,'b').annots=[];
var diff=cpsDiff(d,model);
console.log(JSON.stringify({fresh:diff.fresh.length,
  unshown:diff.unshown.length,
  gone:diff.gone,ordered:diff.ordered}));
""")
    assert out == {"fresh": 0, "unshown": 1, "gone": [], "ordered": True}


def test_a_clone_still_takes_the_words_of_its_box():
    # `ci` is the item a box shows and a clone's number in its set: on one
    # that is both the item is `cit`, and Update finds it there
    out = _run(MODEL + """
var d=make(model,['b','c'],{under:'notes',title:false}),s=byCi(d,'b');
var t=box(s,'title'),w=box(s,'text'),keys=[t,w].map(function(a){
  return Object.keys(a).sort().join();});
cmpMark(t,'c1',0,'i1');cmpMark(w,'c1',1,'i1');
var marked=[t.ci,t.cit,w.ci,w.cit,cpsPartsOf(s,'b')];
var same=cpsDiff(d,model),m=deep(model);
m.items[1].md='# Why now\\n\\nNew words.';
cpsApply(d,m,cpsDiff(d,m),{},build);
var took=[t.text,w.text,t.ci,w.ci];
/* its item goes: the box is yours, and still the clone it was */
var left=deep(d),m2=deep(model);m2.items.splice(1,1);
byCi(left,'b').annots.push({k:'cell',ref:'nb::fig2',ci:'c',cr:'cell'});
cpsApply(left,m2,cpsDiff(left,m2),{},build);
var a=left.slides[0].annots[1];
/* out of the set, it is the box it was */
[t,w].forEach(cmpUnmark);
console.log(JSON.stringify({marked:marked,quiet:[same.changed,
  same.deadBoxes.length,same.gone.length],took:took,
  left:[a.cmp,a.ci,a.cinst,a.cit||null,a.cr||null],
  out:[t.ci,w.ci,t.cmp||null,t.cit||null],
  same:[t,w].map(function(a){return Object.keys(a).sort().join();})
    .join()===keys.join()}));
""")
    assert out["marked"] == [0, "b", 1, "b", "tb"]
    assert out["quiet"] == [0, 0, 0]
    assert out["took"] == ["Why now", "New words.", 0, 1]
    assert out["left"] == ["c1", 1, "i1", None, None]
    assert out["out"] == ["b", "b", None, None] and out["same"] is True


def test_a_linked_presentations_slides_are_left_to_their_own_file():
    # they are copies of what another file shows: Update, Unlink and Make a
    # collection write nothing on them, and they stay together
    out = _run(MODEL + """
var other={name:'ocean',items:[note('m','# Sea\\n\\nSalt.')]};
var P=cpsBuildDeck(other,other.items,{under:'notes',title:true});
var d=make(model,['a','b'],{under:'notes',title:true});
/* one of them shows a box of this collection too */
P.slides.push(byCi(make(model,['c']),'c'));
P.slides.forEach(function(s){s.lk=s.sec='s1';});
d.slides=d.slides.slice(0,2).concat(P.slides,d.slides.slice(2));
d.col.known=['a','b','c','h'];
var was=JSON.stringify(P.slides);
var diff=cpsDiff(d,model),m=deep(model);
m.items[2].title='Changed';m.items[1].md='# B\\n\\nNew.';
m.items.splice(1,0,note('n','# New\\n\\nOne.'));
var dd=cpsDiff(d,m),
  got=cpsApply(d,m,dd,{add:true,gone:'remove',order:true},build);
var link=deep(d);
cpsLinkDeck(link,{name:'made',items:[note('z','# Z')]},
  [{si:2,id:'z',slide:1},{si:2,ai:0,id:'z',cr:'title'},
   {si:0,ai:0,id:'z',cr:'title'}]);
var off=deep(d);cpsUnlink(off);
function lk(x){return x.slides.filter(function(s){return s.lk;});}
function same(x){return JSON.stringify(lk(x))===was;}
console.log(JSON.stringify({diff:[diff.changed,diff.gone,
  diff.deadBoxes.length,diff.unshown.map(function(i){return i.id;}),
  diff.ordered],did:[got.removed,got.added,got.text],
  at:d.slides.map(function(s){return s.lk?'P':(s.ci||'-');}),
  kept:[same(d),same(link),same(off)],
  linked:link.slides[0].annots[0].ci,off:off.slides[1].ci||null}));
""")
    # "c" is shown, by one of theirs; only "h" is on no slide
    assert out["diff"] == [0, [], 0, ["h"], True]
    assert out["did"] == [0, 1, 2]
    # the new box's slide goes after them, not among them
    assert out["at"] == ["-", "a", "P", "P", "P", "n", "b"]
    assert out["kept"] == [True, True, True]
    assert out["linked"] == "z" and out["off"] is None


def test_a_slide_that_came_from_another_files_collection_is_yours():
    out = _run(MODEL + """
var ocean={name:'ocean',items:[note('m','# Sea\\n\\nSalt.')]};
var P=cpsBuildDeck(ocean,ocean.items,{under:'notes',title:true});
var d=make(model,['a','b'],{under:'notes',title:false});
/* a file whose slides came before their ties were taken off */
d.slides.push(deep(P.slides[1]));
var diff=cpsDiff(d,model);
cpsApply(d,model,diff,{gone:'remove'},build);
var s=d.slides[2],sea=[box(s,'title').text,s.ci||null];
/* one that never kept what it knew is asked about, as it always was */
var old=make(model,['a']);delete old.col.known;
old.slides.push(deep(P.slides[1]));
var asked=cpsDiff(old,model).gone.length;
/* put into a file: tied where it is made from the same one, else not */
function ties(s){return [s.ci||null,s.cp||null].concat(s.annots.map(
  function(a){return [a.ci||null,a.cr||null,a.cs?1:0,a.ct?1:0];}));}
var to={name:'t',col:{name:'ocean'}},a=deep(P.slides[1]),b=deep(a),
  c=deep(P.slides[0]);
cpsCome(a,cpsColOf(P,a),to);cpsCome(b,cpsColOf(P,b),d);
cpsCome(c,cpsColOf(P,c),d);
/* a linked presentation's is tied by its own file */
var talk={name:'talk',col:{name:'blocking'},
  sections:{s1:{link:{deck:'P'}},s2:{link:{deck:'gone'}}}};
function partSource(n){return n==='P'?P:null;}
console.log(JSON.stringify({diff:[diff.gone,diff.deadBoxes.length,
  diff.changed],sea:sea,asked:asked,a:ties(a),b:ties(b),c:ties(c),
  of:[cpsColOf(talk,{}),cpsColOf(talk,{lk:'s1'}),cpsColOf(talk,{lk:'s2'}),
    cpsColOf({},{})]}));
""")
    assert out["diff"] == [[], 0, 0]
    assert out["sea"] == ["Sea", None]
    assert out["asked"] == 1
    assert out["a"] == ["m", "tb", ["m", "title", 1, 1], ["m", "text", 1, 1]]
    assert out["b"] == [None, None, [None, None, 0, 0], [None, None, 0, 0]]
    # a title slide's heading is no longer the collection's name
    assert all(x == [None, None, 0, 0] for x in out["c"][2:])
    assert out["of"] == ["blocking", "ocean", "", ""]


def test_a_new_slide_goes_under_the_heading_it_lands_in():
    # with none of its own it would take the slides after it out of theirs
    out = _run(MODEL + """
var d=make(model,['a','b','c'],{under:'notes',title:true});
d.slides.forEach(function(s,i){if(i) s.sec=i<3?'s1':'s2';});
var m=deep(model);
m.items.splice(1,0,note('n','# New\\n\\nOne.'));
m.items.unshift(note('f','# First\\n\\nOf all.'));
cpsApply(d,m,cpsDiff(d,m),{add:true},build);
console.log(JSON.stringify(d.slides.map(function(s){
  return [s.ci||null,s.sec||null];})));
""")
    assert out == [[None, None], ["f", None], ["a", "s1"], ["n", "s1"],
                   ["b", "s1"], ["c", "s2"]]


# ---------------------------------------------------------------------------
# Make as collection
# ---------------------------------------------------------------------------

DECK = """
var deck={name:'talk',slides:[
  {layout:'blank',panes:[],notes:'Say the big thing.',annots:[
    {k:'text',x:5,y:4,w:90,h:11,text:'Mean Z500',style:'h1'},
    {k:'cell',x:10,y:20,w:80,h:60,ref:'nb::fig1'}]},
  {layout:'blank',panes:[],annots:[
    {k:'text',x:5,y:4,w:90,h:11,text:'Why z500_anom',style:'title'},
    {k:'text',x:5,y:20,w:90,h:30,text:'one\\ntwo',list:'bullet'}]},
  {layout:'blank',panes:[],annots:[
    {k:'text',x:5,y:40,w:90,h:11,text:'Methods',style:'h1'}]},
  {layout:'blank',panes:[],annots:[
    {k:'text',x:5,y:30,w:90,h:30,md:1,
     text:'# A heading of its own\\n\\nwords'}]},
  {layout:'blank',panes:[],annots:[{k:'shape',x:1,y:1,w:5,h:5}]}]};
function meta(){return {kind:'figure',badge:'figure'};}
"""


def test_a_deck_becomes_a_collection_linked_back():
    out = _run(DECK + """
var built=cpsFromDeck(deck,meta);
var model={name:'talk — collection',kind:'collection',slides:[],
  items:built.items};
cpsLinkDeck(deck,model,built.links);
console.log(JSON.stringify({items:built.items.map(function(i){
    return [i.k,i.ref||i.md,i.title||null,
      (i.under||[]).map(function(u){return u.md;})];}),
  cis:deck.slides.map(function(s){return !!s.ci;}),
  crs:deck.slides.map(function(s){
    return s.annots.map(function(a){return a.cr||null;});}),
  col:deck.col,diff:cpsDiff(deck,model)}));
""")
    assert out["items"] == [
        # a frame is a collected cell, the slide's title its title, the
        # slide's speaker notes linked under it
        ["cell", "nb::fig1", "Mean Z500", ["Say the big thing."]],
        # words are a note, the slide's title its heading, a list a list
        ["note", "# Why z500_anom\n\n- one\n- two", None, []],
        # a slide that is only a title is a heading of its own
        ["note", "# Methods", None, []],
        # a box of words with no title is the whole note, heading and all
        ["note", "# A heading of its own\n\nwords", None, []],
    ]
    assert out["cis"] == [True, True, True, True, False]
    assert out["crs"][0] == ["title", "cell"]
    assert out["crs"][1] == ["title", "text"]
    assert out["crs"][3] == ["note"]
    assert out["col"]["name"] == "talk — collection"
    assert len(out["col"]["known"]) == 4
    # linked, and nothing for Update to write until the collection changes
    diff = out["diff"]
    assert diff["writes"] == [] and diff["notes"] == []
    assert diff["fresh"] == [] and diff["changed"] == 0


def test_a_live_link_is_collected_as_what_it_shows_and_stays_a_link():
    """The collection keeps a copy of what the link shows, not the copy of
    the cell another file keeps; and its Update leaves the link alone."""
    out = _run(DECK + """
function refIsLive(r){return !!(pres&&pres.live&&pres.live[r]);}
function embTaken(){return {html:'NEW'};}
function embKept(key,e){return key+'~v0000001';}
var pres=null;
deck.live={'nb::fig1':1};
var built=cpsFromDeck(deck,meta),ref=built.items[0].ref;
var model={name:'c',kind:'collection',slides:[],items:built.items};
cpsLinkDeck(deck,model,built.links);
var linked=cpsDiff(deck,model).writes;
deck.live={};
var cut=cpsDiff(deck,model).writes;
model.items[0].ref='nb::other';deck.live={'nb::fig1':1};
console.log(JSON.stringify([ref,linked,cut,
  cpsDiff(deck,model).writes.map(function(w){return w.ref;})]));
""")
    assert out[0] == "nb::fig1~v0000001"
    assert out[1] == []
    assert [w["ref"] for w in out[2]] == ["nb::fig1~v0000001"]
    # an item that is another cell now is written, link or no link
    assert out[3] == ["nb::other"]


def test_a_note_edited_in_the_collection_updates_its_slide():
    out = _run(DECK + """
var built=cpsFromDeck(deck,meta);
var model={name:'c',kind:'collection',slides:[],items:built.items};
cpsLinkDeck(deck,model,built.links);
var m2=deep(model);
m2.items[3].md='# A heading of its own\\n\\nnew words';
m2.items[1].md='# Why z500_anom\\n\\n- one\\n- two\\n- three';
var diff=cpsDiff(deck,m2);cpsApply(deck,m2,diff,{},build);
console.log(JSON.stringify([deck.slides[3].annots[0],
  deck.slides[1].annots[1]]));
""")
    whole, listed = out
    assert whole["text"] == "# A heading of its own\n\nnew words"
    # a list box that takes a note's words is Markdown from then on
    assert listed["text"] == "- one\n- two\n- three"
    assert listed["md"] == 1 and "list" not in listed


# ---------------------------------------------------------------------------
# the format: the link survives the project file
# ---------------------------------------------------------------------------

def test_the_link_rides_through_the_project_file():
    deck = {"name": "blocking — slides",
            "col": {"name": "blocking", "under": "notes", "sig": "1a.2b",
                    "known": ["a", "b", "", 7], "junk": 1},
            "slides": [{"layout": "blank", "panes": [], "ci": "a",
                        "cs": "9z.1c", "cp": "t", "notes": "why",
                        "annots": [{"k": "text", "text": "Mean Z500",
                                    "x": 5, "y": 4, "w": 90, "h": 11,
                                    "ci": "a", "cr": "title",
                                    "cs": "3k.9", "ct": "3k.9",
                                    "cg": "5.00,4.00,90.00,11.00,"},
                                   {"k": "cell", "ref": "nb::fig1",
                                    "x": 10, "y": 20, "w": 80, "h": 60,
                                    "ci": "a", "cr": "cell"}]}]}
    out = as_presentations({"presentations": [deck]})[0]
    assert out["col"] == {"name": "blocking", "under": "notes",
                          "sig": "1a.2b", "known": ["a", "b"]}
    s = out["slides"][0]
    assert s["ci"] == "a" and s["cs"] == "9z.1c"
    # the parts its box gave it (fix round: lost on every save, so a
    # title you deleted came back at the next Update) -- '' is an answer
    assert s["cp"] == "t"
    assert s["annots"][0]["ci"] == "a" and s["annots"][0]["cr"] == "title"
    assert s["annots"][0]["cs"] == "3k.9"
    # what it was given and where it was put: yours from theirs
    assert s["annots"][0]["ct"] == "3k.9"
    assert s["annots"][0]["cg"] == "5.00,4.00,90.00,11.00,"
    none = as_presentations({"presentations": [
        {"name": "y", "slides": [{"layout": "blank", "ci": "a", "cp": ""},
                                 {"layout": "blank", "cp": "t"}]}]})[0]
    assert none["slides"][0]["cp"] == ""
    assert "cp" not in none["slides"][1]   # no box, no parts
    assert s["annots"][1]["cr"] == "cell"
    # a link with no collection name is no link
    bare = as_presentations({"presentations": [
        {"name": "x", "col": {"under": "notes"}, "slides": []}]})[0]
    assert "col" not in bare
    # the schema knows every one of them: no unknown-key warnings (which
    # it does give a key it does not know -- the control)
    out["zz"] = 1
    probs = validate_deck(out)
    assert [p.path for p in probs] == ["[0].zz"], probs


def test_the_format_is_written_down():
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    for row in ("| `col` | dict | The collection this deck was made from",
                "| `ci` | str | The collection box this slide shows",
                "| `cp` | str | The parts of its box this slide was given",
                "| `ct` | str | A hash of the words this object was given",
                "| `cg` | str | Where Make or Update put this object",
                # (a number on a clone, which says its box in `cit`)
                "| `ci` | str or int | The collection box this object shows",
                "| `cit` | str | On a clone, the collection box it shows",
                "| `cr` | str | What of that box it shows",
                "| `cs` | str | A hash of the words this object last took"):
        assert row in fmt, row


def test_the_help_says_how():
    help_ = assets.load("html/help.html")
    col = help_.split("<h3>Collections:")[1].split("<h3>")[0]
    for words in ("<b>Make slides</b>",
                  "<b>back to the\ncollection</b>",
                  "<b><i data-ic=\"newcol\"></i> Collection</b>",
                  "<b>Open slides</b>",
                  "<b>Update from the\ncollection</b>",
                  "<b>Make a collection of the figures</b>"):
        assert words in col, words


# ---------------------------------------------------------------------------
# edge cases found in review
# ---------------------------------------------------------------------------

TWO_BOXES = """
var deck={name:'results',slides:[
  {layout:'blank',panes:[],notes:'Mention the 1983 event. Pause here.',
   annots:[
    {k:'text',x:5,y:4,w:90,h:11,text:'Results',style:'h1'},
    {k:'cell',x:10,y:20,w:50,h:60,ref:'nb::fig1'},
    {k:'text',x:62,y:30,w:33,h:20,text:'The ridge persists for a week.'}]}]};
function meta(){return {kind:'figure',badge:'figure'};}
var built=cpsFromDeck(deck,meta);
var model={name:'results — collection',kind:'collection',slides:[],
  items:built.items};
cpsLinkDeck(deck,model,built.links);
"""


def test_a_slide_of_two_boxes_keeps_its_speaker_notes():
    """The reviewer's s7: a slide holding a figure and a sentence, with
    speaker notes, made into a collection. Update, with nothing changed and
    with a note added, deleted the notes: the second box (no notes of its
    own) was read as 'the collection took them away'."""
    out = _run(TWO_BOXES + """
var d0=cpsDiff(deck,model);
var still=deep(deck);cpsApply(still,model,d0,{},build);
var m2=deep(model);m2.items.push(note('z','# Next steps\\n\\nMore runs.'));
var d2=cpsDiff(deck,m2);cpsApply(deck,m2,d2,{add:true},build);
console.log(JSON.stringify({kinds:built.items.map(function(i){return i.k;}),
  quiet:[d0.writes.length,d0.notes.length,d0.fresh.length,d0.gone.length,
    d0.deadBoxes.length,d0.changed],
  notesStill:still.slides[0].notes,
  notesAfter:deck.slides[0].notes,slides:deck.slides.length}));
""")
    assert out["kinds"] == ["cell", "note"]
    # Update straight after the link is not a step at all
    assert out["quiet"] == [0, 0, 0, 0, 0, 0]
    assert out["notesStill"] == "Mention the 1983 event. Pause here."
    # ...and one that adds a slide leaves this slide's notes alone
    assert out["notesAfter"] == "Mention the 1983 event. Pause here."
    assert out["slides"] == 2


def test_a_note_that_changes_shape_brings_its_words_and_never_a_blank():
    """The reviewer's s2/s2b: words added under a heading-only note never
    reached its slide; a heading added never appeared; a heading taken off
    wrote '' over the slide's title."""
    out = _run("""
var model={name:'C',kind:'collection',slides:[],items:[
  note('n1','# Heading only'),note('n2','Words without a heading.'),
  note('n4','# Results'),note('n5','# Kept\\n\\nWords.')]};
var deck=make(model,['n1','n2','n4','n5'],{under:'notes',title:false});
box(byCi(deck,'n5'),'title').text='My retyped title';
var m2=deep(model);
m2.items[0].md='# Heading only\\n\\nNow it has words.';
m2.items[1].md='# A heading now\\n\\nWords without a heading.';
m2.items[2].md='Results are in: blocking doubles.';
m2.items[3].md='Words.';
var d=cpsDiff(deck,m2);cpsApply(deck,m2,d,{},build);
function texts(id){return byCi(deck,id).annots.filter(function(a){
  return a.ci===id;}).map(function(a){return [a.cr,a.text];});}
console.log(JSON.stringify({n1:texts('n1'),n2:texts('n2'),n4:texts('n4'),
  n5:texts('n5'),shapes:d.shapes.length,again:cpsDiff(deck,m2).shapes.length,
  anyBlank:deck.slides.some(function(s){return s.annots.some(function(a){
    return a.ci&&a.k==='text'&&!String(a.text||'').trim();});})}));
""")
    assert ["text", "Now it has words."] in out["n1"]
    assert ["title", "Heading only"] in out["n1"]
    assert ["title", "A heading now"] in out["n2"]
    assert ["text", "Words without a heading."] in out["n2"]
    # the heading taken off: its box goes, the words arrive, nothing blank
    assert out["n4"] == [["text", "Results are in: blocking doubles."]]
    # a title you retyped is yours: kept, unlinked, never written as ''
    assert out["anyBlank"] is False
    assert ["title", ""] not in out["n5"]
    assert out["shapes"] == 4 and out["again"] == 0


def test_a_box_longer_than_its_slide_says_so():
    """The reviewer's clipped output: shrunk to 60% and still too long, it
    was cut at the frame's foot with nothing said. Its slide carries a
    comment now (and Make's toast counts them); one that fits does not."""
    long = "# Long\n\n" + "\n".join(
        f"- line {i} of a long printed table" for i in range(80))
    out = _run(f"""
var model={{name:'C',kind:'collection',slides:[],items:[
  note('long',{json.dumps(long)}),note('short','# Short\\n\\nfits')]}};
var deck=make(model,['long','short'],{{under:'notes',title:false}});
console.log(JSON.stringify(deck.slides.map(function(s){{
  return [s.ci,(s.comments||[]).map(function(c){{return c.text;}})];}})));
""")
    said = {ci: c for ci, c in out}
    assert said["short"] == []
    assert len(said["long"]) == 1 and said["long"][0].startswith(
        "Too long for the slide: shrunk to 60%")
    auto = assets.load("js/deck/11-autodeck.js")
    build = lift_fn(auto, "autoDeckBuild")
    assert "if(mneed*0.6>box.h+0.5) overflowed(it);" in build
    assert "if(ts<0.6) overflowed(it);" in build
    js = assets.load(PART)
    assert "' too long (see '" in lift_fn(js, "cpsMadeOpened")


def test_open_as_slides_shows_the_parked_editor():
    """The reviewer's 360-550 ms Open slides: Back parks the editor
    (laid out, not drawn: deck.css) and the way back, while nothing it
    shows has changed, only puts back what closing it took away."""
    css = assets.load("css/deck.css")
    assert (".deck.parked[hidden]{display:grid!important;"
            "content-visibility:hidden;\n  transform:translateX(-300vw);}"
            ) in css
    assert "@media print{.deck.parked[hidden]{display:none!important;}}" in css
    strip = assets.load("js/deck/55-sections-and-strip.js")
    open_ = lift_fn(strip, "openDeck")
    assert open_.index("if(typeof cpsResume==='function'&&cpsResume(m,resume)"
                       ") return;") < open_.index("deckEl.hidden=false;")
    close = lift_fn(strip, "closeDeck")
    assert "if(!deckEl.classList.contains('parked')){" in close
    js = assets.load(PART)
    assert ("cpsPark();\n      closeDeckQuiet=quiet;\n"
            "      try{closeDeck();}finally{closeDeckQuiet=false;}") in \
        lift_fn(js, "cpsShowCol")
    sig = lift_fn(js, "cpsParkSig")
    for k in ("deckGen", "deckViewGen", "filmGen", "cur", "deckZoom",
              "window.innerWidth", "window.innerHeight",
              "document.documentElement.className"):
        assert k in sig, k
    res = lift_fn(js, "cpsResume")
    # anything changed: the editor's own resume, which draws it again
    assert ("if(!resume||m!=='edit'||mode!=='edit'||!p||p.pres!==pres\n"
            "       ||p.sig!==cpsParkSig()) return false;") in res
    # nothing drawn again on the way back
    for redraw in ("renderSlide(", "renderCreate(", "refresh(", "setUIMode("):
        assert redraw not in res, redraw
    # ...but the decks' tabs, which Back drew with the editor down, are
    # marked as an open marks them: through the slide-change gate, after the
    # first frame and only while this deck is still the one up
    after = res[res.index("requestAnimationFrame(function(){idle("):]
    assert after.index("if(deckEl.hidden||pres!==back) return;") < \
        after.index("renderPresRow(true);") < after.index(
            "deckIsolate(true,true);")


def test_what_is_in_front_is_not_a_change_to_the_parked_editor():
    """<html> wears deck-on while the editor is up and col-canvas-on while
    a canvas is. Counted in what the parked editor is compared by, they
    made every way back from a collection a redraw: the editor is always
    up when it is parked and always down when it is asked for again."""
    out = _run_plain(
        "var deckGen=3,deckViewGen=28,filmGen=2,cur=2,deckZoom=0,"
        "window={innerWidth:1366,innerHeight:657,devicePixelRatio:1},"
        "document={documentElement:{className:''},"
        "body:{className:'files-top th-ink deck-open'}};\n"
        + lift_fn(assets.load(PART), "cpsParkSig") + "\n"
        "function at(c){document.documentElement.className=c;"
        "return cpsParkSig();}\n"
        "var up=at('deck-on');\n"
        "console.log(JSON.stringify([up===at(''),up===at('col-canvas-on'),"
        "up===at('deck-on big-type'),"
        # ...and the rest still counts: the slide, the window, the theme
        "(cur=3,up===at('deck-on')),"
        "(cur=2,window.innerWidth=1280,up===at('deck-on')),"
        "(window.innerWidth=1366,document.body.className='light',"
        "up===at('deck-on'))]));")
    assert out == [True, True, False, False, False, False]


def test_make_is_got_ready_while_the_dialog_is_open():
    """The reviewer's 586-793 ms first Make: the measuring, the editor's
    tools and its layout are done in the dialog's idle time, and Create
    keeps the deck, builds its strip and opens it in tasks of their own."""
    js = assets.load(PART)
    assert "cpsWarmStart(model);" in lift_fn(js, "cpsMakeDialog")
    assert "cpsDlgClose(true);" in lift_fn(js, "cpsMakeDialog")
    assert "if(!keepWarm) cpsWarmStop();" in lift_fn(js, "cpsDlgClose")
    warm = lift_fn(js, "cpsWarmStart")
    for step in ("autoDeckBuild({name:'',sections:[cpsSection(it,w)],",
                 "if(!editorToolsReady&&deckEl.hidden) initEditorTools();",
                 "deckEl.classList.add('parked');"):
        assert step in warm, step
    # ...and the build asks the measurer the idle time asked, its
    # answers kept (Create slides' own builder, measured)
    slides = lift_fn(js, "cpsSlidesFor")
    assert ("plan.measure=warm.measure;plan.measureWide=warm.measure.wide;"
            in slides)
    assert "} else pr=autoDeckMake(plan);" in slides
    soon = lift_fn(js, "cpsMakeSoon")
    assert "next(function(){cpsOpenMade(name,deck,next);});" in soon
    opened = lift_fn(js, "cpsOpenMade")
    assert "cpsPrepMade(nm);\n      step(function(){" in opened


def test_make_and_make_as_collection_are_ctrl_z_steps():
    decks = assets.load("js/deck/10-decks.js")
    undo = lift_fn(decks, "undo")
    assert "if(typeof cpsUnmake==='function') cpsUnmake();" in undo
    assert "if(typeof cpsHistAfter==='function') cpsHistAfter();" in \
        lift_fn(decks, "histRestore")
    js = assets.load(PART)
    un = lift_fn(js, "cpsUnmake")
    # only the deck as it was made: one you edited is yours
    assert "if(cpsMadeSig()!==e.sig){" in un
    # the collection made the current one first, so the delete opens no
    # other deck in this one's place (the reviewer's stray tab)
    back = lift_fn(js, "cpsUndoMake")
    assert back.index("openCollection(name);") < back.index(
        "deletePresByName(made);")
    # ...and its toast is the undo's, on the document side, not the
    # delete's in the hidden editor
    assert "cpsDeleteSay(made,'');\n    deletePresByName(made);" in back
    save = assets.load("js/deck/60-saving-and-export.js")
    assert ("var said=(typeof cpsDeleteSaid==='function')?cpsDeleteSaid(nm)"
            ":null;") in lift_fn(save, "deletePresByName")


def test_a_collection_away_from_its_tab_is_owed_to_the_file():
    js = assets.load(PART)
    assert "cpsColKept(v);" in lift_fn(js, "cpsToCollectionAs")
    save = assets.load("js/deck/60-saving-and-export.js")
    assert "return cpsColsInto(out);" in lift_fn(save, "mergedPresentations")
    # every deck owed elsewhere, a collection among them
    assert "if(n) return {name:n,where:'junoview_project.json',wait:false};" \
        in lift_fn(save, "owedElsewhere")
    assert "var o=owedElsewhere();\n    if(o) return o.where;" in \
        lift_fn(save, "unsavedWhere")
    assert "    cpsLeaving();\n" in lift_fn(save, "deckLeaving")
    decks = assets.load("js/deck/10-decks.js")
    assert "if(typeof deckLeaving==='function') deckLeaving(name);" in \
        lift_fn(decks, "loadPresentation")


# ---------------------------------------------------------------------------
# more edge cases
# ---------------------------------------------------------------------------

def _run_plain(body: str):
    """``body`` under node, with no harness but what it brings"""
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
                       if ln.startswith(("{", "["))][-1])


def test_a_closed_deck_takes_a_link_change_in_its_own_home():
    """The reviewer's 'unsaved -- saving...' for good: a collection renamed
    or deleted while its deck was closed wrote a browser draft of that
    deck, and in the app a draft is changes not yet in the project file --
    the readout said so for ever and leaving the page asked, though the
    file held the change. closedDeckEdit (10-decks.js) changes the copy
    that is the deck's home: a deck the project holds, with no draft of
    its own, in place (the rename's or delete's own project write carries
    it); a draft where there is one; a notebook's deck by a draft, as
    before."""
    decks = assets.load("js/deck/10-decks.js")
    out = _run_plain("\n".join([
        "var APP={mode:'app'};",
        "function deep(o){return JSON.parse(JSON.stringify(o));}",
        "var drafts={},writes=[];",
        "function draftGet(n){return drafts[n]||null;}",
        "function draftSet(n,s){drafts[n]=s;writes.push(n);return true;}",
        lift_fn(decks, "savedRawByName"),
        lift_fn(decks, "closedDeckEdit"),
        """
var projectPres=[{name:'talk',col:{name:'tc'}},
  {name:'drafted',col:{name:'tc'}},{name:'other',col:{name:'zz'}}];
var nbPres=[{name:'nbdeck',origin:'notebook',col:{name:'tc'}}];
drafts.drafted=JSON.stringify({name:'drafted',col:{name:'tc'},more:1});
function ren(d){if(d.col&&d.col.name==='tc'){d.col.name='tc2';return true;}
  return false;}
var r={};
r.talk=closedDeckEdit('talk',ren);
r.drafted=closedDeckEdit('drafted',ren);
r.nbdeck=closedDeckEdit('nbdeck',ren);
r.other=closedDeckEdit('other',ren);
r.writes=writes.slice().sort();
r.projectTalk=projectPres[0].col.name;
r.projectDrafted=projectPres[1].col.name;
r.draftDrafted=JSON.parse(drafts.drafted);
r.nbSaved=nbPres[0].col.name;
r.nbDraft=JSON.parse(drafts.nbdeck||'null');
r.talkDraft=drafts.talk||null;
APP.mode='web';writes=[];
projectPres=[];nbPres=[{name:'page',origin:'page',col:{name:'tc'}}];
r.web=closedDeckEdit('page',ren);r.webWrites=writes.slice();
console.log(JSON.stringify(r));
"""]))
    # the project's deck with no draft: changed where it lives, no draft
    assert out["talk"] is True and out["projectTalk"] == "tc2"
    assert out["talkDraft"] is None and "talk" not in out["writes"]
    # a deck with changes not yet saved: its draft follows, and its saved
    # copy too, for the project write
    assert out["drafted"] is True
    assert out["draftDrafted"] == {"name": "drafted", "col": {"name": "tc2"},
                                   "more": 1}
    assert out["projectDrafted"] == "tc2"
    # a notebook's deck keeps its changes in a draft, as before
    assert out["nbdeck"] is True and out["nbSaved"] == "tc2"
    assert out["nbDraft"]["col"]["name"] == "tc2"
    # nothing to change, nothing written
    assert out["other"] is False
    assert out["writes"] == ["drafted", "nbdeck"]
    # outside the app (no project file) the draft is the home
    assert out["web"] is True and out["webWrites"] == ["page"]
    js = assets.load(PART)
    each = lift_fn(js, "cpsEachLinked")
    assert "closedDeckEdit(n,function(d){" in each
    assert "draftSet(" not in each
    parts = assets.load("js/deck/57-parts.js")
    assert "draftSet(" not in lift_fn(parts, "partRenamed")
    # ...before the project write that carries them, in both renames
    save = assets.load("js/deck/60-saving-and-export.js")
    for fn in ("renamePresentation", "renamePresByName"):
        body = lift_fn(save, fn)
        assert body.index("cpsRenamed(old,nm);") < body.index(
            "saveProject({from:old,to:nm});"), fn
        assert body.index("partRenamed(old,nm);") < body.index(
            "saveProject({from:old,to:nm});"), fn
    assert lift_fn(save, "deletePresByName").index("cpsDeleted(nm);") < \
        lift_fn(save, "deletePresByName").index("saveProject({drop:nm});")


def test_open_as_slides_is_asked_whenever_a_link_comes_or_goes():
    """The reviewer's missing door: Make slides, then Escape
    (edit, the docked editor, closed) showed the collection without the
    feed being drawn or shown again, and Open slides -- asked only
    then -- stayed hidden beside the very deck it opens. Every open
    collection's door is asked when a deck is made, linked, unlinked or
    taken back."""
    js = assets.load(PART)
    sync = lift_fn(js, "cpsToolsSyncOpen")
    assert "(A.cols||[]).forEach(function(key){" in sync
    assert "cpsToolsSync(sh.el.querySelector('.col-tools'),sh.el.dataset.col)" \
        in sync
    for fn in ("cpsMadeOpened", "cpsToCollectionAs", "cpsHistAfter",
               "cpsGoneAsk"):
        assert "cpsToolsSyncOpen();" in lift_fn(js, fn), fn
    # the toast is short and names no control: the Collection chip is not
    # drawn where Escape docks the editor beside the collection
    made = lift_fn(js, "cpsMadeOpened")
    assert "', linked to “'" in made
    assert "Collection, beside" not in made and "Open slides" not in made


def test_a_linked_decks_corner_keeps_its_count():
    """The reviewer's 'Slide 2 ...': on a linked deck the count shared its
    line with the Collection chip and gave way to an ellipsis. The word
    is a span of its own that a linked deck's corner drops: '2 of 14'
    beside the film icon, the whole phrase its tip and its text."""
    ann = assets.load("js/deck/15-annotations.js")
    where = lift_fn(ann, "syncWhere")
    assert "w.className='where-w';" in where
    # ...and what follows the count (a version, a section) is one of its
    # own, the only part that gives way: the count is whole
    assert "c.className='where-n';" in where
    assert "r.className='where-s';" in where
    # written only when it says something new
    assert "if(t._txt!==txt){" in where
    css = assets.load("css/deck.css")
    assert ".deck-where.has-col .where-w{display:none;}" in css
    assert ".deck-where.has-col .where-n{flex:none;}" in css
    assert ".deck-where.has-col .where-s{min-width:0;overflow:hidden;" in css


def test_a_parts_chip_beside_the_collection_chip_takes_its_own_line():
    """The reviewer's unreadable corner: three chips on a 171px line (the
    count, a part's "From ..." or "Part of ...", Collection) -- the part's
    words drawn over the Collection chip, the count cut to "1.". A state
    class, written where the Collection chip is, puts the part's chip on
    the line under the other two, its name ellipsized inside it."""
    js = assets.load(PART)
    chip = lift_fn(js, "cpsChipSync")
    assert ("var pt=$('#where-part'),both=on&&!!pt&&!pt.hidden,"
            "row=b.parentNode;") in chip
    # written on change, and before the early return, so it also clears
    assert chip.index("row.classList.toggle('has-part',both);") < \
        chip.index("if(!on) return;")
    # asked after the part's chip has been set, on every syncWhere
    ann = assets.load("js/deck/15-annotations.js")
    where = lift_fn(ann, "syncWhere")
    assert where.index("partChipSync();") < where.index("cpsChipSync();")
    css = assets.load("css/deck.css")
    for rule in (".deck-where.has-col.has-part{flex-wrap:wrap;}",
                 ".deck-where.has-col.has-part #where-btn{flex:1 1 0;}",
                 ".deck-where.has-col.has-part .where-part{order:1;"
                 "flex:1 1 100%;}",
                 ".deck-where.has-col .where-part #where-part-t{min-width:0;"
                 "overflow:hidden;\n  text-overflow:ellipsis;"
                 "white-space:nowrap;}"):
        assert rule in css, rule


def test_the_switches_do_only_what_they_must():
    """The reviewer's Back over 150 ms and Make's long tasks at 4x: the way
    back filters and draws the tabs only when it must; the document is not
    laid out again under the full editor; and a made deck or Open as
    slides is a light open -- the page made inert behind the editor, the
    keyboard's hand-over and the address follow its first frame."""
    js = assets.load(PART)
    back = lift_fn(js, "cpsShowCol")
    assert "if(drawn&&A.refilter) A.refilter(sh.el);" in back
    assert "if(!closed) renderPresTabs();" in back
    # the collection's tab the active one already: its activate (and the
    # address and chrome closeDeck leaves to it) follow the first frame
    assert ("var quiet=!deckEl.hidden&&A.active===key&&!!(A.shells&&"
            "A.shells[key]);") in back
    assert ("if(quiet) cpsAfterFrame(function(){\n      /* still here: "
            in back)
    assert "if(deckEl.hidden&&A.active===key&&A.activate) A.activate(key);" \
        in back
    assert "else if(A.activate) A.activate(key);" in back
    close = lift_fn(assets.load("js/deck/55-sections-and-strip.js"),
                    "closeDeck")
    assert close.index("renderPresTabs();") < close.index(
        "if(closeDeckQuiet) return;") < close.index("routeSync();")
    css = assets.load("css/deck.css")
    assert ("body.creating-docs:not(.slide-editing) .docs{\n"
            "  margin-left:min(var(--dc-w),94vw);}") in css
    assert "body.creating-docs .docs{" not in css
    strip = assets.load("js/deck/55-sections-and-strip.js")
    run = lift_fn(strip, "setUIModeRun")
    assert "var light=deckOpenLight&&full&&editing;" in run
    assert "if(light) deckAfterFrame(function(){deckIsolate(true,true);});" \
        in run
    assert "if(light) deckAfterFrame(deckFocusTake);" in run
    # every open into the editor is light, whatever control opened it
    od = lift_fn(strip, "openDeck")
    assert "if(toEdit) deckOpenLight=true;" in od
    assert "if(deckOpenLight&&toEdit) deckAfterFrame(routeSync);" in od
    after = lift_fn(strip, "deckAfterFrame")
    # a frame, then idle -- and nothing at all if the deck shut, another
    # opened or the mode changed meanwhile
    assert "requestAnimationFrame(function(){idle(function(){" in after
    assert "if(deckEl.hidden||pres!==back||mode!==m) return;" in after
    assert "try{choosePresentation(nm);}finally{deckOpenLight=false;}" in \
        lift_fn(js, "cpsOpenDeck")
    assert "try{openDeck('edit');}finally{deckOpenLight=false;}" in \
        lift_fn(js, "cpsShowMade")


def test_make_fits_the_ribbon_while_its_dialog_is_up():
    """The reviewer's 315-694 ms first Make: the ribbon's first fit (every
    group measured) ran inside the open. The dialog's idle time puts the
    parked editor's groups as the open puts them and fits it; the fit's
    key leaves out what the parked page and the open one differ in, so
    the open finds the fit made -- a key the lifted functions compute."""
    ribbon = assets.load("js/deck/05-figures-and-ribbon.js")
    out = _run_plain("\n".join([
        lift_fn(ribbon, "ribbonRungCls"), lift_fn(ribbon, "ribbonDeckVolatile"),
        lift_fn(ribbon, "ribbonBodyVolatile"), lift_fn(ribbon, "ribbonClsLess"),
        """
console.log(JSON.stringify([
  ribbonClsLess('deck editing parked erc1',ribbonDeckVolatile),
  ribbonClsLess('deck editing',ribbonDeckVolatile),
  ribbonClsLess('files-top light creating-docs slide-editing deck-open',
    ribbonBodyVolatile),
  ribbonClsLess('files-top light',ribbonBodyVolatile),
  ribbonClsLess('files-top light picking welcoming',ribbonBodyVolatile)]));
"""]))
    # parked or shown, the editor's mode on the page or not: the same key
    assert out[0] == out[1] == "deck editing"
    assert out[2] == out[3] == "files-top light"
    # ...and nothing else is left out
    assert out[4] == "files-top light picking welcoming"
    assert ("ribbonClsLess(document.body.className,ribbonBodyVolatile),"
            in lift_fn(ribbon, "ribbonFitInput"))
    js = assets.load(PART)
    warm = lift_fn(js, "cpsWarmStart")
    assert "if(editorToolsReady) cpsIdle(bar);" in warm
    assert "applyTab();showFmt();" in warm
    assert "cpsWarmEdit(fitEditRibbon);" in warm
    # never the ribbon of a deck parked by Back to the collection
    assert "&&!cpsParked" in lift_fn(js, "cpsWarmParked")
    assert "var was=mode;mode='edit';" in lift_fn(js, "cpsWarmEdit")
    assert "finally{mode=was;}" in lift_fn(js, "cpsWarmEdit")


# ---------------------------------------------------------------------------
# collections written outside their tab
# ---------------------------------------------------------------------------

def test_a_collection_written_outside_its_tab_goes_lean_and_its_copies_follow():
    """The reviewer's long task in the first Make: a collection left with
    edits (Make slides is a switch away from it) was written to
    the project file a second and a half later with every box's kept copy
    -- each cloned and serialised, a request megabytes long: 160-270 ms at
    4x, in the middle of whatever came next. The write is lean now and
    waits for idle; the copies the file may lack follow twenty seconds
    after the last such write, at idle, as a deck's own consolidation
    does -- and not at all when a save of the deck on screen has sent
    them meanwhile. The writer itself, lifted, against a fake server."""
    js = assets.load(PART)
    lifted = [lift_var(js, "cpsColOwed"), lift_var(js, "cpsColCopies")] + [
        lift_fn(js, n) for n in (
            "cpsColStored", "cpsColPaid", "cpsColKept", "cpsColSoon",
            "cpsColIdle", "cpsColCopiesSoon", "cpsColWrite")]
    out = _run_plain("\n".join([
        """
var APP={mode:'app'},calls=[],embeds=[],T=[],I=[];
var projectPres=[{name:'deck',slides:[]}],projectRev=1,projSaving=null;
var deckGen=7,embLoaded=true,autosaveOn=true,pres={name:'deck',slides:[]};
var DR={};
function draftGet(n){return (n in DR)?DR[n]:null;}
function draftDel(n){delete DR[n];}
function isColPres(p){return !!p&&p.kind==='collection';}
function normPres(p){return JSON.parse(JSON.stringify(p));}
var held={};
function embNeedsSend(p){return !held[p.name];}
function embNoteHeld(p,g){held[p.name]=g;}
function shallowDeck(p){return Object.assign({},p);}
function embedAssets(list){if(!embLoaded) return list;
  list.forEach(function(p){embeds.push(p.name);
  p.emb={'nb::1':'<figure>'};});return list;}
function status(){}
function adoptUnknownPresentations(){}
setTimeout=function(f,ms){T.push({f:f,ms:ms});return T.length;};
clearTimeout=function(){};
var requestIdleCallback=function(f,o){I.push(f);};
APP.api=function(u,b){calls.push(JSON.parse(JSON.stringify(b)));
  return Promise.resolve({rev:projectRev+calls.length});};
"""] + lifted + ["""
function fire(ms){var t=T.filter(function(x){return x.ms===ms;});
  T=T.filter(function(x){return x.ms!==ms;});t.forEach(function(x){x.f();});}
function idle(){var i=I.splice(0);i.forEach(function(f){f();});
  return cpsColBusy||Promise.resolve();}
function colIn(c){return (c.presentations.filter(function(p){
  return p.name==='col';})[0])||null;}
(async function(){
  var r={};
  DR.col=JSON.stringify({name:'col',kind:'collection',slides:[],
    items:[{id:'a',k:'cell',ref:'nb::1'},{id:'b',k:'note',md:'hi'}]});
  cpsColKept('col');
  r.timers=T.map(function(x){return x.ms;});
  fire(1500);
  /* the timer only asks for idle: nothing written inside it */
  r.beforeIdle=[calls.length,I.length];
  await idle();
  r.lean=[calls.length,!!colIn(calls[0]),'emb' in colIn(calls[0]),
    embeds.slice(),Object.keys(cpsColOwed),('col' in DR),
    Object.keys(cpsColCopies)];
  r.copiesTimer=T.map(function(x){return x.ms;});
  /* twenty seconds on, with the project's copies not yet come (the page
     boots without them): none to send, so still owed, and asked again
     twenty seconds on */
  embLoaded=false;
  fire(20000);await idle();
  r.notYet=[calls.length,embeds.length,Object.keys(cpsColCopies),
    T.filter(function(x){return x.ms===20000;}).length];
  embLoaded=true;
  /* ...and then, at idle: the copies, from the file's own lean copy of
     the collection (the browser's went when it was paid) */
  fire(20000);await idle();
  r.copies=[calls.length,colIn(calls[2]).emb?1:0,embeds.slice(),
    Object.keys(cpsColCopies),held.col===7,T.filter(function(x){
      return x.ms===20000;}).length];
  /* edited again: lean again, and with its copies already in the file
     nothing more is owed */
  DR.col=JSON.stringify({name:'col',kind:'collection',slides:[],
    items:[{id:'a',k:'cell',ref:'nb::1'}]});
  cpsColKept('col');fire(1500);await idle();
  r.again=[calls.length,'emb' in colIn(calls[3]),embeds.length,
    Object.keys(cpsColCopies),T.filter(function(x){
      return x.ms===20000;}).length];
  console.log(JSON.stringify(r));
})();
"""]))
    assert out["timers"] == [1500]
    assert out["beforeIdle"] == [0, 1]
    # lean: the collection is in the file's list, with no copies, nothing
    # embedded; paid (its browser copy gone); its copies still owed
    assert out["lean"] == [1, True, False, [], [], False, ["col"]]
    assert out["copiesTimer"] == [20000]
    # the project's copies not come yet: a write with none, still owed,
    # asked again
    assert out["notYet"] == [2, 0, ["col"], 1]
    # the copies: embedded once, sent, and owed no more
    assert out["copies"] == [3, 1, ["col"], [], True, 0]
    # the file has them: the next lean write owes nothing
    assert out["again"] == [4, False, 1, [], 0]


def test_back_restyles_only_what_it_must():
    """The first Back after a Make, 150-185 ms at 4x: its frame restyled
    every card's contents (the docked editor's copy cursor, inherited,
    came off them though no card can be pointed at under the full
    editor) and the whole page behind as it was made live again. The
    cursor is the docked editor's alone now, and Back with the
    collection's tab already active makes the page live -- and gives it
    the keyboard -- after its first frame, never under an editor shown
    again meanwhile."""
    css = assets.load("css/deck.css")
    assert "body.creating-docs:not(.slide-editing) .card{cursor:copy;}" in css
    assert "body.creating-docs:not(.slide-editing) .card:hover{" in css
    assert "body.creating-docs .card" not in css
    strip = assets.load("js/deck/55-sections-and-strip.js")
    close = lift_fn(strip, "closeDeck")
    assert ("if(closeDeckQuiet&&typeof cpsAfterFrame==='function')\n"
            "      cpsAfterFrame(function(){\n"
            "        if(!deckEl.hidden) return;\n"
            "        deckIsolate(false);deckReturnFocus();\n"
            "      });\n"
            "    else {deckIsolate(false);deckReturnFocus();}") in close
    # a frame, then idle: what a switch's first frame does not show
    after = lift_fn(assets.load(PART), "cpsAfterFrame")
    assert "requestAnimationFrame(function(){" in after
    assert "requestIdleCallback(fn,{timeout:250});" in after


# ---------------------------------------------------------------------------
# the head's tool row: one row at every width
# ---------------------------------------------------------------------------

# the six doors as Chromium measured them (1366x657, the app's own font):
# long words, short words, the More door and the gap. Make slides and
# Open slides have no shorter word: they fold, last.
ROW_M = {"L": [104.234375, 104.234375, 177.078125, 77.75, 110.859375,
               110.859375],
         "S": [64.5, 64.5, 77.75, 77.75, 110.859375, 110.859375],
         "M": 64.5, "gap": 6}
ROW_WORDS = ["Add a note", "Add a cell", "Update from notebooks", "Rename",
             "Make slides", "Open slides"]


def _decide(widths, m=None, ranks=None):
    js = assets.load(PART)
    words = lift_var(js, "CT_WORDS")
    body = (lift_fn(js, "ctDecide") + "\n" + words + "\n"
            + "var M=" + json.dumps(m or ROW_M) + ";\n"
            + "var W=" + json.dumps(ROW_WORDS) + ";\n"
            + "var R=" + json.dumps(ranks) + ";\n"
            + "var doors=W.map(function(w,i){return {tagName:'BUTTON',"
            "_ct:{rank:R?R[i]:CT_WORDS[w][1]}};});\n"
            + "console.log(JSON.stringify(" + json.dumps(widths)
            + ".map(function(x){var s=ctDecide(M,doors,x);"
            "var tot=0,n=0;W.forEach(function(w,i){if(s.fold[i])return;"
            "tot+=s.sh[i]?M.S[i]:M.L[i];n++;});"
            "if(s.fold.indexOf(true)>=0){tot+=M.M;n++;}"
            "tot+=M.gap*Math.max(0,n-1);"
            "return {w:x,tot:tot,sh:W.filter(function(w,i){return s.sh[i]"
            "&&!s.fold[i];}),fold:W.filter(function(w,i){"
            "return s.fold[i];})};})));")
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
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_heads_row_takes_short_words_then_folds_into_more():
    """The reviewer's widths: 864 (on top, beside nothing), 779 (docked
    beside the editor at 1280x600), 689 (tabs at the side, docked, at
    1366x657), 603 (both, at 1280x600) -- and narrower than any laptop
    gives it. Short words go a rank at a time, the least used first and
    Add a note with Add a cell; then doors fold, Open slides last."""
    got = {g["w"]: g for g in _decide([864, 794, 779, 689, 603, 423, 283,
                                       143])}
    assert got[864]["sh"] == [] and got[864]["fold"] == []
    assert got[794]["sh"] == [] and got[794]["fold"] == []
    assert got[779]["sh"] == []
    assert got[689]["sh"] == ["Update from notebooks"]
    assert got[603]["sh"] == ["Add a note", "Add a cell",
                              "Update from notebooks"]
    for w in (779, 689, 603):
        assert got[w]["fold"] == [], got[w]
    assert got[423]["fold"] == ["Add a cell", "Update from notebooks",
                                "Rename"]
    assert "Open slides" not in got[283]["fold"]
    assert got[143]["fold"] == ROW_WORDS
    for g in got.values():
        assert g["tot"] <= g["w"] + 0.5 or g["fold"] == ROW_WORDS, g


def test_the_heads_row_fits_every_width_and_folds_in_rank_order():
    """Every width from a phone's to a wide screen: the row's sum is
    never more than it has (unless every door is in More), a narrower row
    never shows a door a wider one folded, and doors fold in rank order."""
    ws = list(range(60, 900, 3))
    got = _decide(ws)
    rank = ["Rename", "Update from notebooks", "Add a cell", "Add a note",
            "Make slides", "Open slides"]
    prev = None
    for g in got:
        assert g["tot"] <= g["w"] + 0.5 or g["fold"] == ROW_WORDS, g
        assert sorted(g["fold"], key=rank.index) == rank[:len(g["fold"])], g
        if prev is not None:
            assert set(g["fold"]) <= set(prev["fold"]), (prev, g)
        prev = g
    # ...and a door that says nothing about itself (data-fold, a rank in
    # CT_WORDS) folds at 3, among the rest
    r = _decide([500], ranks=[3, 3, 3, 3, 3, 3])[0]
    assert r["tot"] <= 500.5 and "Open slides" in r["fold"]


def test_the_heads_row_is_fitted_once_per_change_and_never_wraps():
    """The fit is the ribbons' (fitRibbon, fitEditRibbon): measured when
    the row's width or its doors change -- a ResizeObserver and a
    MutationObserver, never a loop of frames -- with the widths kept, and
    the row one line by CSS so a fit never resizes what it observes."""
    js = assets.load(PART)
    tools = lift_fn(js, "cpsTools")
    assert "ctWatch(tools);" in tools
    watch = lift_fn(js, "ctWatch")
    assert "new ResizeObserver(" in watch and "new MutationObserver(" in watch
    fit = lift_fn(js, "ctFit")
    assert "requestAnimationFrame" not in fit
    assert "if(!m||m.sig!==sig){" in fit
    assert "ctMO.takeRecords()" in fit
    # More: an icon and its word, like every door; a door folded into it
    # hangs its own menu from More
    more = lift_fn(js, "ctMore")
    assert "colBtn(bic('menu'),'More'," in more
    opens = lift_fn(js, "cpsOpenSlides")
    assert "var at=ctAnchor(btn),r=at.getBoundingClientRect();" in opens
    # ...and Escape gives the keyboard back there (colMenuClose's _back)
    assert "m._back=at;" in opens
    app = assets.load("css/app.css")
    i = app.index(".col-tools{display:flex;flex-wrap:wrap;")
    j = app.index(".col-tools{flex-wrap:nowrap;}")
    assert j > i   # this rule comes after collections' own and wins
    assert ".col-tools>.col-btn.ct-fold{display:none;}" in app
    assert ".col-tools>.ct-sh>.ct-short{display:inline;}" in app
    # every short word is a word (never an icon alone)
    words = lift_var(js, "CT_WORDS")
    for long in ROW_WORDS:
        assert f"'{long}':[" in words


# ---------------------------------------------------------------------------
# a new deck is written soon
# ---------------------------------------------------------------------------

def test_a_new_deck_is_written_soon_by_both_makers():
    """The reviewer's high finding: a deck made by Make slides
    with nothing else edited never reached junoview_project.json -- no
    edit marked it, so no write was armed (Create slides' decks were
    written only because ensureSids happened to mint their slide ids). A
    new deck is a change now, one door for both makers: marked edited,
    and the autosave brought forward to two seconds, at idle -- never put
    back, never armed when autosave is off. Lifted and run."""
    decks = assets.load("js/deck/10-decks.js")
    save = assets.load("js/deck/60-saving-and-export.js")
    auto = assets.load("js/deck/11-autodeck.js")
    js = assets.load(PART)
    assert "deckMadeNew();" in lift_fn(js, "cpsMadeOpened")
    assert "if(n) deckMadeNew();" in lift_fn(auto, "autoDeckImport")
    out = _run_plain("\n".join([
        """
var window={},T=[],I=[],now=1000,saves=[],ticks=0,ids=0;
Date.now=function(){return now;};
setTimeout=function(f,ms){T.push({f:f,ms:ms,id:++ids});return ids;};
clearTimeout=function(id){T=T.filter(function(x){return x.id!==id;});};
window.requestIdleCallback=function(f,o){I.push([f,o&&o.timeout]);};
var autosaveOn=true,autoSecs=15,saveTarget='project',APP={mode:'app'};
var autoMode='time',autoEdits=0,autoEditsN=10,AUTO_BACKSTOP_MS=120000;
var autoTimer=null,autoDue=0,autoTick=null,embedTimer=null;
var projAsked=0,projAnswered=0;
var pres={name:'made',slides:[]},source='saved',editsThisVisit=false;
var editedDecks={},deckGen=0,said=0;
function deckChanged(){deckGen++;}
function scheduleDraftWrite(){}
function status(){said++;}
function cancelAutosave(){clearTimeout(autoTimer);autoTimer=null;autoDue=0;}
function renderAutoTick(){ticks++;}
function clearInterval(){}
function presenting(){return false;}
function holdSave(){}
function saveToProject(silent,embed){saves.push([silent,!!embed]);}
function autoSaveNow(){autoTimer=null;autoDue=0;saves.push('auto');}
""", lift_fn(save, "scheduleAutosave"), lift_fn(save, "embedSoon"),
        lift_fn(decks, "deckMadeNew"), """
function fire(ms){var t=T.filter(function(x){return x.ms===ms;});
  T=T.filter(function(x){return x.ms!==ms;});t.forEach(function(x){x.f();});}
var r={};
deckMadeNew();
r.made=[source,editsThisVisit,editedDecks.made===1,deckGen,said,
  T.map(function(x){return x.ms;}).sort(function(a,b){return a-b;})];
fire(2000);
r.idle=[saves.length,I.length,I[0][1]];
I.splice(0)[0][0]();
r.saved=saves.slice();
/* a countdown already running, due later: brought forward */
saves=[];T=[];I=[];autoTimer=null;
scheduleAutosave();
r.armed=T.map(function(x){return x.ms;});
scheduleAutosave(2000);
r.forward=[T.filter(function(x){return x.ms===2000;}).length,
  T.filter(function(x){return x.ms===15000;}).length,autoDue-now];
/* ...one due sooner is not put back */
T=[];autoTimer=null;scheduleAutosave();autoDue=now+1000;
scheduleAutosave(2000);
r.sooner=T.filter(function(x){return x.ms===2000;}).length;
/* a Save meanwhile cancelled the countdown: the idle write does not run */
T=[];I=[];autoTimer=null;saves=[];
scheduleAutosave(2000);fire(2000);cancelAutosave();
I.splice(0)[0][0]();
r.cancelled=saves.length;
/* autosave off: nothing armed */
T=[];autoTimer=null;autosaveOn=false;
deckMadeNew();
r.off=T.length;
console.log(JSON.stringify(r));
"""]))
    # edited as far as the readout, the close guard and the autosave know;
    # the soon timer beside the consolidation's twenty seconds
    assert out["made"] == ["draft", True, True, 1, 1, [2000, 20000]]
    # the timer only asks for idle (two seconds at most); idle writes
    assert out["idle"] == [0, 1, 2000]
    assert out["saved"] == ["auto"]
    assert out["armed"] == [15000, 20000]
    assert out["forward"] == [1, 0, 2000]
    assert out["sooner"] == 0
    assert out["cancelled"] == 0
    assert out["off"] == 0


def test_a_collection_owed_while_open_is_still_written():
    """...and the collection under it: made a moment before and opened at
    once, its own write skipped it while it was open ("its autosave's to
    write" -- but nothing was edited, so no autosave was armed) and leaving
    it unedited wrote nothing: owed for good, "unsaved -- saving..." for
    good. Now the open one is skipped only once an edit has armed its own
    write; and a collection left while owed is written on its own."""
    js = assets.load(PART)
    lifted = [lift_var(js, "cpsColOwed"), lift_var(js, "cpsColCopies")] + [
        lift_fn(js, n) for n in (
            "cpsColStored", "cpsColPaid", "cpsColKept", "cpsColSoon",
            "cpsColIdle", "cpsColCopiesSoon", "cpsColWrite", "cpsLeaving",
            "cpsColsSaved", "cpsColItemsSig")]
    out = _run_plain("\n".join([
        """
var APP={mode:'app'},calls=[],T=[],I=[];
var projectPres=[],projectRev=1,projSaving=null;
var deckGen=7,embLoaded=true,autosaveOn=true,source='draft';
var DR={},editedDecks={},cancelled=0;
function draftGet(n){return (n in DR)?DR[n]:null;}
function draftDel(n){delete DR[n];}
function cancelDraftWrite(){cancelled++;}
function isColPres(p){return !!p&&p.kind==='collection';}
function normPres(p){return JSON.parse(JSON.stringify(p));}
function deep(o){return JSON.parse(JSON.stringify(o));}
function embNeedsSend(p){return false;}
function embNoteHeld(p,g){}
function shallowDeck(p){return Object.assign({},p);}
function embedAssets(list){return list;}
function status(){}
function adoptUnknownPresentations(){}
function deckEdited(){return !!(pres&&editedDecks[pres.name]);}
setTimeout=function(f,ms){T.push({f:f,ms:ms});return T.length;};
clearTimeout=function(){};
var requestIdleCallback=function(f,o){I.push(f);};
APP.api=function(u,b){calls.push(JSON.parse(JSON.stringify(b)));
  return Promise.resolve({rev:projectRev+calls.length});};
var COL={name:'col',kind:'collection',slides:[],
  items:[{id:'a',k:'note',md:'hi'}]};
var pres=null;
"""] + lifted + ["""
function fire(ms){var t=T.filter(function(x){return x.ms===ms;});
  T=T.filter(function(x){return x.ms!==ms;});t.forEach(function(x){x.f();});}
function idle(){var i=I.splice(0);i.forEach(function(f){f();});
  return cpsColBusy||Promise.resolve();}
function colIn(c){return (c.presentations.filter(function(p){
  return p.name==='col';})[0])||null;}
(async function(){
  var r={};
  /* made (owed), then opened at once, unedited: its write still goes */
  DR.col=JSON.stringify(COL);
  cpsColKept('col');
  pres=JSON.parse(DR.col);source='draft';
  fire(1500);await idle();
  r.open=[calls.length,!!colIn(calls[0]),Object.keys(cpsColOwed),
    ('col' in DR),source,cancelled];
  /* owed again while open AND edited: its own autosave writes it */
  DR.col=JSON.stringify(COL);source='draft';editedDecks.col=1;
  cpsColKept('col');fire(1500);await idle();
  r.edited=[calls.length,Object.keys(cpsColOwed)];
  /* left still owed (the switch to a new deck): written on its own */
  editedDecks={};T=[];
  cpsLeaving();
  r.leaving=T.map(function(x){return x.ms;});
  pres={name:'made',slides:[]};
  fire(1500);await idle();
  r.left=[calls.length,!!colIn(calls[1]),Object.keys(cpsColOwed),
    ('col' in DR)];
  /* a deck's own save that carried the open one exactly: its browser
     copy gone, so it is paid -- not owed for good */
  pres=normPres(COL);cpsColOwed.col=1;
  cpsColsSaved([pres]);
  r.saved=Object.keys(cpsColOwed);
  console.log(JSON.stringify(r));
})();
"""]))
    # written though open (it was never edited): paid, its browser copy
    # gone, the open collection reads saved
    assert out["open"] == [1, True, [], False, "saved", 1]
    # edited while open: its own autosave's, still owed meanwhile
    assert out["edited"] == [1, ["col"]]
    # left while owed: written on its own a moment later
    assert out["leaving"] == [1500]
    assert out["left"] == [2, True, [], False]
    assert out["saved"] == []


def test_the_collection_menus_move_by_the_arrows():
    """More's menu (and the Collect menu, which shares the code) takes the
    arrows, and Escape gives the keyboard back. The arrows move between the
    rows, wrapping round, as the scheme menu's do. Escape, or a row chosen,
    returns the keyboard to the opener (`_back`, else `_for`). This is in
    64-collections.js's own menu code."""
    col = assets.load("js/deck/64-collections.js")
    close = lift_fn(col, "colMenuClose")
    assert "var m=colMenuEl,b=m._back||m._for;" in close
    assert "var had=m.contains(document.activeElement);" in close
    assert "b.focus({preventScroll:true})" in close
    i = col.index("function colMenuClose(")
    keys = col[i:col.index("function colMenu(anchor,o){")]
    assert "/^(ArrowDown|ArrowUp|Home|End)$/.test(k)" in keys
    assert ":k==='ArrowDown'?(at+1)%n:(at-1+n)%n;" in keys
    assert "e.preventDefault();e.stopPropagation();" in keys
