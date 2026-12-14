"""A tab group's own page, its filters, a tab's menu, and Open.

The group's filters run under the JS engine: a change made on the group's
page or in one of its notebooks reaches the rest, the tick box turns group
filtering off so filtering is per notebook, a notebook joining takes the
group's filters, and what counts as a notebook is checked. The page, the
menu, Open and their wiring are pinned as text.

The sanitizer balances the tags it lets through: an unclosed `<b>` in a note
otherwise bolds every card after it and breaks opening the notebook.
"""
from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.render.markdown import md_to_html
from junoview.render.sanitize import sanitize_html

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_LIFTED = ("tabList", "newF", "cloneF", "copyMap", "otVal", "sameMap",
           "sameF", "pruneF", "FDEFof", "tabKeyOfStem", "tgFind", "tgfNorm",
           "tgfSeed", "tgfSolo", "tgfHas", "tgfMembers", "tgfGroupOf",
           "tgfReach", "tgfJoin")

# three notebooks, a repository's tab and a collection in group g1, one
# notebook outside it; a Plot trace riding with notebook a
_WORLD = """
var CODE_CYCLE=['visible','collapsed','hidden'];
var APP={order:['a','b','c'],traces:['tr'],cols:['col'],shells:{
  a:{el:{},path:'nb/a.ipynb'},b:{el:{},path:'nb/b.ipynb'},
  c:{el:{},path:'nb/c.ipynb'},
  tr:{el:{},trace:true,source:'a'},
  col:{el:{},trace:true,collection:true,source:null},
  'repo::o/r':{el:{},trace:true,repo:'o/r'}}};
var LAY={order:[],groups:[{id:'g1',name:'G',colour:'blue',folded:false}],
  of:{'nb:nb/a.ipynb':'g1','nb:nb/b.ipynb':'g1','col':'g1',
      'repo::o/r':'g1'}};
APP.traces.push('repo::o/r');
function tabsLay(){return LAY;}
var defBy={},secF={},TGF={},saved=0,due=[];
function tgfAll(){return TGF;}
function tgfSave(){saved++;}
function tgfDue(s){due.push(s);}
"""


def _app() -> str:
    return assets.load("js/app.js")


def _run(body: str):
    from test_collections import _node
    src = _app()
    return _node("\n".join(lift_fn(src, n) for n in _LIFTED) + _WORLD
                 + body)


# ---- The group's filters, run ---------------------------------------------

@needs_js
def test_what_shares_a_groups_filters():
    got = _run("console.log(JSON.stringify({m:tgfMembers('g1'),"
               "a:tgfGroupOf('a'),c:tgfGroupOf('c'),tr:tgfGroupOf('tr'),"
               "rp:tgfGroupOf('repo::o/r'),col:tgfGroupOf('col'),"
               "own:tgfGroupOf('tg:g1'),gone:tgfGroupOf('tg:nope')}));")
    # the notebooks and the collection in it; not the repository's tab,
    # nor a Plot trace (it opens unfiltered, on purpose), nor c outside it
    assert got["m"] == ["a", "b", "col"]
    assert got["a"] == "g1" and got["col"] == "g1"
    assert got["c"] == got["tr"] == got["rp"] == ""
    # a group's own stem is its group's, while the group is there
    assert got["own"] == "g1" and got["gone"] == ""


@needs_js
def test_a_change_on_the_groups_page_reaches_every_notebook_in_it():
    got = _run("""
secF['b::s2']=cloneF(newF(false));secF['b::s2'].plot='hidden';
var fn=function(s){s.code='hidden';};
fn(FDEFof('tg:g1'));tgfReach('tg:g1',fn);
console.log(JSON.stringify({g:FDEFof('tg:g1').code,a:FDEFof('a').code,
  b:FDEFof('b').code,col:FDEFof('col').code,c:FDEFof('c').code,
  bs2:secF['b::s2'],due:due,saved:saved}));""")
    assert got["g"] == got["a"] == got["b"] == got["col"] == "hidden"
    assert got["c"] == "collapsed"          # not in the group: untouched
    # a section a notebook filtered on its own takes the change too, as
    # "every section" rewrites them in one notebook -- its own plot kept
    assert got["bs2"]["code"] == "hidden" and got["bs2"]["plot"] == "hidden"
    # the notebooks not on screen are filtered later, not on the click
    assert got["due"] == ["a", "b", "col"] and got["saved"] == 1


@needs_js
def test_a_change_in_one_notebook_reaches_the_rest_of_its_group():
    got = _run("""
var fn=function(s){s.md='collapsed';};
fn(FDEFof('a'));tgfReach('a',fn);
console.log(JSON.stringify({g:FDEFof('tg:g1').md,a:FDEFof('a').md,
  b:FDEFof('b').md,c:FDEFof('c').md,due:due}));""")
    assert got["g"] == got["a"] == got["b"] == "collapsed"
    assert got["c"] == "visible"
    assert got["due"] == ["b", "col"]       # a is the one it was made on


@needs_js
def test_the_tick_box_gives_each_notebook_its_own_filters():
    got = _run("""
TGF.g1={solo:true};
var fn=function(s){s.out='hidden';};
fn(FDEFof('a'));tgfReach('a',fn);
console.log(JSON.stringify({grp:tgfGroupOf('a'),a:FDEFof('a').out,
  b:FDEFof('b').out,due:due,saved:saved}));""")
    assert got["grp"] == ""
    assert got["a"] == "hidden" and got["b"] == "visible"
    assert got["due"] == [] and got["saved"] == 0


@needs_js
def test_a_notebook_in_the_group_takes_its_filters():
    got = _run("""
TGF.g1={solo:false,f:{md:'visible',code:'hidden',plot:'visible',
  out:'collapsed',ck:{},ot:{},pt:{}}};
defBy.b=newF(false);
var first=tgfJoin('b'),again=tgfJoin('b'),out=tgfJoin('c');
console.log(JSON.stringify({first:first,again:again,out:out,
  b:FDEFof('b'),due:due}));""")
    assert got["first"] is True and got["again"] is False
    assert got["out"] is False              # c is in no group
    assert got["b"]["code"] == "hidden" and got["b"]["out"] == "collapsed"
    assert got["due"] == ["b"]


@needs_js
def test_a_groups_filters_are_first_its_first_notebooks():
    got = _run("""
defBy.a=newF(false);defBy.a.plot='collapsed';
var fromNb=FDEFof('tg:g1');
TGF.g2={f:{md:'hidden',code:'junk',ck:{imports:1,x:'collapsed',y:0}}};
LAY.groups.push({id:'g2',name:'H',colour:'red',folded:false});
var kept=tgfSeed('g2'),none=tgfSeed('g9');
console.log(JSON.stringify({fromNb:fromNb,kept:kept,none:none}));""")
    assert got["fromNb"]["plot"] == "collapsed"
    # a stored state whatever came back: a bad state is the default, an
    # old 1 is 'hidden', a type set to nothing goes
    assert got["kept"]["md"] == "hidden" and got["kept"]["code"] == "collapsed"
    assert got["kept"]["ck"] == {"imports": "hidden", "x": "collapsed"}
    assert got["none"]["code"] == "collapsed"


@needs_js
def test_a_rows_path_is_readable():
    from test_collections import _node
    src = _app()
    got = _node(lift_fn(src, "ghFromUrl") + lift_fn(src, "gpWhere")
                + "console.log(JSON.stringify([gpWhere('https://raw."
                "githubusercontent.com/o/r/main/archive/d.ipynb'),"
                "gpWhere('C:/work/x.ipynb'),gpWhere('')]));")
    assert got == ["o/r \u203a archive/d.ipynb", "C:/work/x.ipynb", ""]


# ---- The wiring -----------------------------------------------------------

def test_the_group_page_is_a_place_of_its_own():
    src = _app()
    assert ("function activeStem(){return atGroup?'tg:'+atGroup:"
            "(APP.active||'');}") in src
    fd = lift_fn(src, "FDEFof")
    assert "defBy[k]=tgfSeed(k.slice(3));" in fd
    # not Home, and it says so on <body> for the ribbon
    rc = lift_fn(src, "refreshChrome")
    assert "&&!repoOn&&!atGroup" in rc
    assert "document.body.classList.toggle('group-viewing',!!atGroup);" in rc
    # a tab leaves it -- unless it is a tab opened behind it
    act = lift_fn(src, "activate")
    assert "if(!behindNow) gpLeave();" in act and "tgfRefilter(stem);" in act
    ab = lift_fn(src, "activateBehind")
    assert "behindNow=true;" in ab and "behindNow=false;" in ab
    mount = lift_fn(src, "mountShellHTML")
    assert mount.index("tgfJoin(stem);") < mount.index("activateBehind(stem);")
    assert "if(behind&&(atGroup||(APP.active&&APP.active!==stem" in mount
    # its address
    assert ("if(atGroup){setHash('#/group/'+encodeURIComponent(atGroup));"
            "return;}") in lift_fn(src, "updateHash")
    ah = lift_fn(src, "applyHash")
    assert "if(parts[0]==='group'&&parts[1]){" in ah
    assert ("if(!open&&!atHome&&!atGroup&&!atServers&&!atRefs"
            "&&curStem===parts[1]) return;") in ah
    # a group's label opens it; its arrow folds it, along the top too, so a
    # folded group's tabs can come back
    boot = lift_fn(src, "tabsBoot")
    assert ("if(e.target.closest('.tg-chev'))\n"
            "          tgFold(h.dataset.tgHead);") in boot
    # but a talk's group label is its Contents
    assert ("else if(APP.tgLabelHook&&APP.tgLabelHook(h.dataset.tgHead)) "
            "return;\n") in boot
    # a repository's group is the repository; any other opens its page
    assert ("else if(tgRepoStem(h.dataset.tgHead)) tgRepoGo(h.dataset.tgHead);"
            "\n        else gpShow(h.dataset.tgHead);") in boot
    th = lift_fn(src, "tgHead")
    assert ("var on=(atGroup===g.id||(!!rs&&APP.active===rs&&!atHome&&!atGroup))"
            "\n      &&!document.body.classList") in th
    # one short sentence: what it is, then a click, its arrow and a
    # right-click
    assert ("'. Click to open its page; the arrow '\n"
            "      +(g.folded?'expands':'collapses')+' it; right-click to "
            "rename, '\n      +'recolour or ungroup.';") in th
    assert "ct=g.folded?'Expand the group':'Collapse the group';" in th
    # the arrow is inside the chip, so it reads as the chip's
    assert ("'<span class=\"tg-n\"></span>'\n"
            "        +'<span class=\"tg-chev\" aria-hidden=\"true\"></span>"
            "</span>'") in th
    # a group that went (ungrouped, its tabs closed) takes its page too
    assert "if(!g){gpOff();return;}" in lift_fn(src, "gpRender")
    assert "if(atGroup) gpRender();" in lift_fn(src, "tabsArrange")


def test_the_ribbon_over_it_is_the_groups_filters():
    src = _app()
    # the type menus count every notebook in the group
    for fn in ("presentCkTypes", "presentPtTypes", "presentOtTypes"):
        assert "menuShells().forEach(function(" in lift_fn(src, fn), fn
    # one change, every section in scope, reaches the group
    wf = lift_fn(src, "writeF")
    assert wf.index("tgfReach(stem,fn);") < wf.index("} else {")
    assert "tgfReach(stem,function(s){s[map]={};});" in lift_fn(
        src, "typeMenuReset")
    rs = lift_fn(src, "resetFilters")
    assert "if(stem!=='tg:'+g) resetOneF('tg:'+g);" in rs
    assert "if(s!==stem){resetOneF(s);tgfDue(s);}});" in rs
    # with the box ticked, the group's page stands its Filters down and
    # says why; in a notebook sharing them, the scope button says so
    tb = lift_fn(src, "renderTypeButtons")
    assert "var solo=!!atGroup&&tgfSolo(atGroup);" in tb
    assert "'Group filtering is off: each notebook has its own filters'" in tb
    assert "var lab=grp?'Whole group':" in lift_fn(src, "renderScopeBtn")
    # the tab behind's tree or repository controls are not its
    assert "var sh=!atGroup&&APP.active&&APP.shells[APP.active];" in lift_fn(
        src, "renderViewBtns")
    assert "if(!sh||atGroup) return [];" in lift_fn(src, "allSids")
    css = assets.app_css()
    hide = css.split("body.group-viewing #ab-tab-view,", 1)[1].split("{", 1)[0]
    for sel in ("#file-dock", "#nb-file-ident", "#sec-scope-btn",
                "#ab-saveview", "#doc-find", "#doc-present"):
        assert sel in hide, sel


def test_its_table_names_each_file_where_it_is_from_and_refreshes_it():
    page = assets.page_template()
    gp = page.split('id="group-page"', 1)[1].split('id="open-pop"', 1)[0]
    for need in ('id="gp-name"', 'id="gp-count"', 'id="gp-solo"',
                 "Turn off\n        group filtering", 'id="gp-rows"',
                 '<th scope="col">File</th><th scope="col">Path</th>',
                 '<i data-ic="reload"></i> Refresh all',
                 '<i data-ic="group"></i> Name and colour'):
        assert need in gp, need
    src = _app()
    rf = lift_fn(src, "gpRefresh")
    # each kind refreshed its own way, the page left where it is
    assert "openPath(sh.path,true,true)" in rf
    assert "openRepo(sh.repo,{refresh:true,behind:true})" in rf
    assert "APP.deckUpdateFigures(r.name)" in rf
    assert "APP.colUpdateNamed(r.name)" in rf
    lab = lift_fn(src, "gpLabel")
    assert "'Refreshing'" in lab and "'Refreshed':'Refresh'" in lab
    deck = assets.deck_js()
    assert "window.SemApp.deckUpdateFigures=function(nm){" in deck
    assert "window.SemApp.colUpdateNamed=function(nm){" in deck
    # a phone: the path under the name, nothing scrolls sideways
    css = assets.app_css()
    assert ".grouppage{position:fixed;left:var(--presrail-w,0);" in css
    assert ".gp-table td.gp-where{grid-column:1;grid-row:2;}" in css


def test_open_is_where_group_was_a_faint_outline_with_every_kind():
    page = assets.page_template()
    btn = page.split('id="ot-plus"', 1)[1].split("</button>", 1)[0]
    assert '<i data-ic="plus"></i><span class="btxt">Open</span>' in btn
    assert 'aria-controls="open-pop"' in btn
    assert page.index('id="top-tabstrip"') < page.index('id="ot-plus"')
    side = page.split('id="pr-plus"', 1)[1].split("</button>", 1)[0]
    assert '<span class="pr-t">Open</span>' in side
    assert page.index('id="tabstrip"') < page.index('id="pr-plus"')
    pop = page.split('id="open-pop"', 1)[1].split(
        "<!-- A single presentation library", 1)[0]
    # a tab per kind, each with its ways to open and its lists
    for need in ('id="op-tab-nb"', 'id="op-tab-pres"', 'id="op-tab-repo"',
                 'data-for="ot-open"', 'data-for="pr-new"', 'id="op-nb"',
                 'id="op-pres"', 'id="op-repo"'):
        assert need in pop, need
    # File keeps its own Open rows
    assert 'id="ot-open"' in page and 'id="file-repo"' in page
    css = assets.app_css()
    assert ".open-tabs-row .ot-plus,\n.ot-files-at.jv-files-to{" in css
    assert ".pr-door.pr-plus{" in css
    src = _app()
    fill = lift_fn(src, "opFill")
    assert "APP.deckRecentNames()" in fill and "repoRecent()" in fill
    assert "if(open&&APP.shells[open]){opShut(false);activate(open);" in fill
    op = lift_fn(src, "opOpen")
    assert "jvDeck.then(function(){if(!p.hidden) opFill();});" in op
    assert "var real=$('#'+b.dataset.for);" in lift_fn(src, "opBoot")


# ---- Notes and sanitising ----

def test_a_note_cannot_reach_past_itself():
    # draft_02's own words: a slash forgotten
    assert sanitize_html("<b> Interpretation <b>") \
        == "<b> Interpretation <b></b></b>"
    assert sanitize_html("<div><b>x</div>y") == "<div><b>x</b></div>y"
    assert sanitize_html("</div>stray") == "stray"        # it closed a card
    assert sanitize_html("<b><i>x</b></i>") == "<b><i>x</i></b>"
    assert sanitize_html("<div/>x") == "<div></div>x"     # a browser's div
    # what a browser closes by itself it is left to
    assert sanitize_html("<p>a<p>b") == "<p>a<p>b"
    assert sanitize_html("<ul><li>a<li>b</ul>") == "<ul><li>a<li>b</ul>"
    assert sanitize_html("<br>") == "<br/>"
    md = md_to_html("<b> Interpretation <b>\n\n- During winter\n- summer")
    assert md.startswith("<b> Interpretation <b></b></b><ul>")


def test_a_cards_buttons_go_beside_its_own_pin():
    src = lift_fn(_app(), "wireCardButtons")
    assert "head.insertBefore(hb,head.querySelector(':scope>.cell-pin'));" \
        in src
    assert "head.querySelector(':scope>.cell-eye'));" in src
