"""Split: one presentation made into several, the reverse of Combine.

Cuts can be made by memory size (e.g. every 5 MB) or by number of slides
from the Combine tab, or from a thumbnail's right-click, which makes the
rest of the presentation a new one.

The pure pieces (where the cuts go, a slide and its versions as one, the
names, the one edit) run under the suite's JS engine; the entry points and
the dialog are read as text. The same things driven in a browser are in
test_split_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    whole = _deck()
    return _node("\n".join(lift_fn(whole, f) for f in fns) + "\n" + body)


# ---- where the cuts go ------------------------------------------------

@needs_js
def test_the_cuts_every_so_many_slides_and_every_so_many_mb():
    out = _run(("splitPlan",), """
function u(b,m){return {b:b,m:m||{}};}
function many(n,b){var a=[];for(var i=0;i<n;i++) a.push(u(b));return a;}
console.log(JSON.stringify([
  splitPlan(many(25,1),'slides',10),
  splitPlan(many(20,1),'slides',10),
  splitPlan(many(3,1),'slides',10),
  splitPlan(many(7,100),'mb',250),
  /* a clip two slides share is weighed once in a piece, again in the next */
  splitPlan([u(10,{a:200}),u(10,{a:200}),u(10,{b:200}),u(10,{a:200})],
    'mb',250),
  /* a slide bigger than the limit is a piece by itself */
  splitPlan([u(10),u(1000),u(10)],'mb',100),
  splitPlan([],'slides',10)]));
""")
    assert out[0] == [10, 10, 5]
    assert out[1] == [10, 10]
    assert out[2] == [3]
    assert out[3] == [2, 2, 2, 1]
    # a is shared with the first slide; in the last piece it is new again
    assert out[4] == [2, 1, 1]
    assert out[5] == [1, 1, 1]
    assert out[6] == []


@needs_js
def test_a_slide_and_its_versions_are_one_slide_weighed_together():
    out = _run(("splitUnits",), """
var pres={slides:[{n:0},{n:1,alt:'g'},{n:2,alt:'g'},{n:3,alt:'g'},{n:4}]};
function altRun(i){
  var s=pres.slides[i];
  return s&&s.alt?{at:1,n:3,gid:'g'}:null;}
function slideWeight(s){var m={};m['k'+s.n]=1000;return {b:10,m:m};}
var all=splitUnits({at:0,n:5});
/* a run that begins on the second version takes the rest of the group */
var part=splitUnits({at:2,n:3});
console.log(JSON.stringify([all.map(function(u){return [u.at,u.n,u.b,
  Object.keys(u.m).length];}),part.map(function(u){return [u.at,u.n];})]));
""")
    assert out[0] == [[0, 1, 10, 1], [1, 3, 30, 3], [4, 1, 10, 1]]
    assert out[1] == [[2, 2], [4, 1]]


@needs_js
def test_the_pieces_are_named_after_it_and_never_twice():
    out = _run(("splitNames",), """
var pres={sections:{s1:{name:'Results (2)'},s2:{name:'Methods'}}};
function splitRuns(){return [{name:'talk'},{name:'Results (2)'},
  {name:'talk (2)'}];}
console.log(JSON.stringify([splitNames('Results',3),
  splitNames('Results (2)',1),splitNames('talk',2),splitNames('',1)]));
""")
    assert out[0] == ["Results (3)", "Results (4)", "Results (5)"]
    # a piece of a piece counts on from the stem
    assert out[1] == ["Results (3)"]
    # "talk (2)" is the talk's second run of its own slides
    assert out[2] == ["talk (3)", "talk (4)"]
    assert out[3] == ["Part (2)"]


@needs_js
def test_the_split_is_one_edit_and_the_first_piece_keeps_its_place():
    out = _run(("splitApply", "splitPieces"), """
var pres={slides:[],sections:{s9:{name:'Results',trans:'fade',color:'#f00'}}};
for(var i=0;i<7;i++) pres.slides.push(i<2?{n:i}:{n:i,sec:'s9'});
var ids=0,edits=0,draws=0,normed=0;
function secId(){return 'n'+(++ids);}
function secMap(){return pres.sections;}
function normSections(){normed++;}
function markDirty(q){if(!q) edits++;}
function refresh(){draws++;}
var units=[];for(var j=2;j<7;j++) units.push({at:j,n:1,b:5,m:{}});
var pieces=splitPieces(units,[2,2,1]);
var n=splitApply({id:'s9',at:2,n:5},pieces,['Results (2)','Results (3)']);
console.log(JSON.stringify({n:n,pieces:pieces,secs:pres.slides.map(
  function(s){return s.sec||'';}),sections:pres.sections,
  edits:edits,draws:draws,normed:normed,
  none:splitApply({id:'s9',at:2,n:5},[pieces[0]],[])}));
""")
    assert out["n"] == 3
    assert out["pieces"] == [{"at": 2, "n": 2, "bytes": 10},
                             {"at": 4, "n": 2, "bytes": 10},
                             {"at": 6, "n": 1, "bytes": 5}]
    # the talk's own slides untouched, the run's first piece still s9
    assert out["secs"] == ["", "", "s9", "s9", "n1", "n1", "n2"]
    # named, arriving as the run's slides did; a colour is the cycle's
    assert out["sections"]["n1"] == {"name": "Results (2)", "trans": "fade"}
    assert out["sections"]["n2"] == {"name": "Results (3)", "trans": "fade"}
    # one undo entry, one draw; one piece changes nothing
    assert (out["edits"], out["draws"], out["normed"]) == (1, 1, 1)
    assert out["none"] == 0


# ---- the doors ----------------------------------------------------------

def test_split_is_on_the_combine_row_in_words_and_an_icon():
    # Home's Sections; there is no Parts tab
    html = assets.deck_html()
    i = html.index('<span class="rbn-grp rbn-pzsec rbn-foldfirst" data-tab="view"')
    row = html[i:html.index('<span class="rbn-lab">Sections</span>', i)]
    assert 'data-fold-ic="cut"' in row
    assert '<i data-ic="cut"></i> Split by size</button>' in row
    assert "cut" in branding._ICON_PATHS
    # after Add, before Settings
    assert row.index('id="pz-new"') < row.index('id="pz-split"') \
        < row.index('id="pz-settings"')
    deck = _deck()
    # it drops out where the deck is no deck, as the rest of the row does
    assert "'pz-new','hm-tofile','pz-split'," in deck
    assert "var b=splEl('pz-split');" in lift_fn(deck, "splitBoot")
    # the command search finds it by the words people ask with
    assert "'pz-split':'split presentation divide break up" in deck


def test_the_fragment_and_its_boot_are_wired():
    from junoview.assets import DECK_PARTS
    assert DECK_PARTS.index("57f-split") == DECK_PARTS.index(
        "57e-presentations") + 1
    boot = assets.load("js/deck/99-boot.js")
    assert boot.index("pzBoot();") < boot.index("splitBoot();")


def test_the_dialog_says_what_it_will_make_before_it_makes_it():
    html = assets.deck_html()
    i = html.index('  <div class="aa-dlg" id="spl-dlg"')
    # inside #deck with the question, under it
    assert html.index('id="pz-dlg"') < i < html.index(
        '  <div class="aa-dlg ask-dlg" id="ask-dlg"')
    d = html[i:html.index("<!-- The editor's own question dialog, used instead of the b"
                          "rowser's")]
    for part in ('id="spl-which"', 'id="spl-by-slides"', 'id="spl-by-mb"',
                 'id="spl-slides"', 'id="spl-mb"', 'id="spl-says"',
                 'id="spl-list"', 'id="spl-cancel"', 'id="spl-close"',
                 'class="dbtn primary" id="spl-ok"'):
        assert part in d, part
    assert ("<b>By number of\n            slides</b>" in d
            and "<b>By size</b>" in d)
    deck = _deck()
    # Escape is Cancel, Enter is Split
    assert "+'#spl-dlg,'   /* Split */" in deck
    draw = lift_fn(deck, "splDraw")
    # the verb says how many, and is off when there is nothing to split
    assert "ok.disabled=n<2;" in draw
    assert "'Split into '+n" in draw and "bic('cut')" in draw
    assert "it stays one section." in draw
    assert "partFmtBytes(pc.bytes)" in draw
    # a number typed is that way chosen, and kept
    boot = lift_fn(deck, "splitBoot")
    assert "var o={by:by};o[by]=v;splCfgSet(o);" in boot
    assert "splTick('spl-by-'+by,true);splDraw();" in boot
    cfg = lift_fn(deck, "splCfg")
    assert "slides:(sl>=1&&sl<=9999)?sl:10,mb:(mb>0&&mb<=10000)?mb:5" in cfg


def test_never_a_linked_one_or_a_version():
    deck = _deck()
    why = lift_fn(deck, "splitRefusal")
    # a poster's slides split as a deck's do
    assert "pageOf().poster" not in why
    assert "if(t.part) return '“'+t.name+'” is linked from “'+t.deck" in why
    here = lift_fn(deck, "splitHere")
    assert "if(!why&&s&&partOfSlide(s)) why=partSays(partOfSlide(s));" in here
    assert "if(!why&&i===t.at) why=" in here
    # the dialog opens on a presentation that can be split
    op = lift_fn(deck, "splitOpen")
    assert "if(!t||t.part) t=runs.filter(function(r){return !r.part;})[0]||t;" \
        in op
    assert "o.disabled=!!r.part;" in op


def test_a_thumbnail_a_heading_and_a_bottom_tab_each_split():
    deck = _deck()
    menu = lift_fn(deck, "openFilmMenu")
    # the thumbnail's: "Start a section here" said it the old way
    assert "row('§ Start a section here'" not in menu
    assert ("var run0=!isAlt?splitRunAt(i):null,own=run0&&!run0.part;"
            in menu)
    assert "if(own&&i>run0.at)" in menu
    # a section is a part of one presentation; a new presentation is a
    # file of its own in the binder. Both are offered from here
    assert "row('New section from here',function(){" \
        "splitHere(i);}," in menu
    assert "row('Make a new presentation from here',function(){" in menu
    assert ("folderMakeFrom(ix,'',(i===run0.at&&run0.id)?run0.id:'');},"
            in menu)
    # with the everyday verbs, not under versions and matching
    assert menu.index("row('Delete',function(){delSlide(i);}") \
        < menu.index("'New section from here'") \
        < menu.index("'Make a new presentation from here'") \
        < menu.index("filmVersionRows(b,i,ar,isAlt);")
    # a heading's: a new presentation in the binder
    head = lift_fn(deck, "filmRunMenu")
    assert "row('Move to a new presentation'," in head
    assert "folderMakeSection(id);}," in head
    # a heading's: this section, into several
    assert "row('Split this section',function(){splitOpen(run.at);}," in head
    # a bottom tab's
    sm = lift_fn(deck, "shtMenu")
    assert ("shtMenuRow(m,t.id||all.length>1?'Split this section'\n"
            "        :'Split this presentation',function(){splitOpen(t.at);},"
            ) in sm
    # and the section taken out, its slides kept
    assert "'Remove the section, keep the slides'" in sm
    # the new one is on screen, named as you split it
    here = lift_fn(deck, "splitHere")
    assert "title:'New section from here'" in here
    assert "cur=i;activePane=-1;selAnnot=null;selSet=[];" in here
    assert "Ctrl+Z puts it back" in here
