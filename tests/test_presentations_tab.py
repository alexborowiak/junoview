"""The Presentations tab, the talk's own slides under a heading, and a part
called a live copy whose making and embedding ask first.

The pure pieces (the strip's runs, the rule with the talk's own runs in it,
the questions, the tab grouping in app.js) run under the suite's JS
engine. The markup and the wiring are read as text. The same things used
by clicking are in test_presentations_tab_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body, src=None):
    from test_collections import _node
    whole = src or _deck()
    return _node("\n".join(lift_fn(whole, f) for f in fns) + "\n" + body)


def _lift_assign(src: str, head: str) -> str:
    """`APP.x=function(...){...};` cut out by brace depth, as lift_fn
    cuts a declaration."""
    i = src.index(head)
    j = src.index("{", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1] + ";"
    raise AssertionError(head)


# ---- the tab ------------------------------------------------------------

def test_the_tab_has_its_groups_in_words_and_icons():
    html = assets.deck_html()
    # no Parts tab: its three controls are Home's Sections
    assert 'id="rbn-tab-parts"' not in html and 'data-tab="parts"' not in html
    assert ">Parts</button>" not in html and ">Combine</button>" not in html
    assert ">Presentations</button>" not in html
    # File control, the binder's own tab, after Design, before Animation,
    # in the markup and in TABS
    assert html.index('id="rbn-tab-design"') < html.index(
        'id="rbn-tab-folder"') < html.index('id="rbn-tab-animation"')
    out = _deck()
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in out
    assert "{id:'folder',label:'File control'}," in out
    assert "{id:'parts'," not in out
    # no list of them on the ribbon
    assert 'id="pz-list"' not in html and 'id="pz-contents"' not in html
    for gone in ('id="pz-add"', 'id="pz-group"', 'id="pz-files"',
                 'id="pz-thumbs"', ">Show sections as<"):
        assert gone not in html, gone
    # Sections, on View: New section, New presentation (the section on
    # screen, a file of its own in the project), Split by size, Settings
    i = html.index('<span class="rbn-grp rbn-pzsec rbn-foldfirst" data-tab="view"')
    sec = html[i:html.index('<span class="rbn-lab">Sections</span>', i)]
    assert [b.split('"')[0] for b in sec.split('id="')[1:]] == [
        "pz-new", "hm-tofile", "pz-split", "pz-settings"]
    # after View's own views of the slides
    assert html.index('id="vw-versions"') < i
    # File control: four groups, each there only while its page is up (the
    # fourth, Selected, only while files are ticked). The settings are on
    # the page itself, each described, so there is no Show tab
    row = html[html.index('<span class="rbn-grp rbn-fcnew"'):]
    row = row[:row.index('<!-- Home, by what you do. New slide: the plain button, then '
                         'every')]
    fc = [g for g in row.split('<span class="rbn-grp')[1:]
          if 'data-tab="folder"' in g.split(">")[0]]
    assert len(fc) == 4
    assert 'data-tab="fshow"' not in html
    for gid, lab in (("fc-new", "New"), ("fc-files", "Files"),
                     ("fc-folder", "Project"), ("fc-sel", "Selected")):
        j = row.index(f'id="{gid}" hidden>')
        assert (f'<span class="rbn-lab">{lab}</span>' in row[j:j + 2400]
                or f'<span class="rbn-lab" id="{gid}-lab">{lab}</span>'
                in row[j:j + 2400]), gid
        assert "data-fold-ic=" in row[row.rindex('<span', 0, j):j], gid
    # every button on both is words plus an icon, saying what it does
    for bid, words in [("pz-new", "Add section"),
                       ("hm-tofile", "New presentation"),
                       ("pz-split", "Split by size"),
                       ("pz-settings", "Settings"),
                       ("fc-new-pres", "Presentation"),
                       ("fc-new-log", "Logbook"),
                       ("fc-new-star", "Starboard"),
                       ("fc-open", "Open"),
                       ("fc-copyall", "Copy linked files"),
                       ("fc-save-folder", "Save into folder"),
                       ("fc-new-folder", "Folder"),
                       ("fc-upload", "Add files"),
                       ("fc-sel-open", "Open selection"),
                       ("fc-sel-dup", "Duplicate"),
                       ("fc-sel-move", "Move to"),
                       ("fc-sel-group", "Into a new folder"),
                       ("fc-sel-del", "Delete selection"),
                       ("pz-join", "Join into one")]:
        j = html.index(f'id="{bid}"')
        btn = html[j:html.index("</button>", j)]
        assert "<i data-ic=" in btn and words in btn, bid
        ic = btn.split('<i data-ic="')[1].split('"')[0]
        assert ic in branding._ICON_PATHS, (bid, ic)
    # ("save to computer: isn't this already save to my computer?") --
    # where the binder saves is Save > Location
    assert 'id="fc-save"' not in html
    assert 'id="pz-settings"\n                aria-haspopup="dialog"' in html
    assert "on('pz-settings',pzSettings);" in out
    assert "if(tf) tf.addEventListener('click',folderMakeHere);" in out


def test_settings_is_a_dialog_with_a_sentence_for_each_choice():
    html = assets.deck_html()
    # inside #deck with the question it asks, under it (both z-indexed in
    # #deck's stacking context; at the page's top it sat over the question)
    i = html.index('  <div class="aa-dlg" id="pz-dlg"')
    assert i < html.index('  <div class="aa-dlg ask-dlg" id="ask-dlg"')
    d = html[i:]
    d = d[:d.index("<!-- Split: one presentation made into several, in this file")]
    assert '<span class="eq-t" id="pz-dlg-t">Sections</span>' in d
    legends = [x.split("</legend>")[0] for x in d.split("<legend>")[1:]]
    # the keys are a choice of three, in a set of their own. Where they
    # show, and the way into the next one, join them. Each set names what it
    # is about
    assert legends == [
        "Show the sections as",
        # where one ends and the next begins, and on every slide
        "Between sections", "On every slide",
        "Thumbnail headings, while you move between sections",
        "Moving to the next presentation while presenting",
        "Keyboard shortcut for the next presentation",
        "Linked presentations", "This group of presentations"]
    # every choice: a box or a dot, its words in bold, and a few more words
    # under it only where the bold ones leave a question
    for iid, kind, words, why in [
            ("pz-fold-always", "radio",
             "Expand only the section being edited",
             "The other sections collapse to their heading."),
            ("pz-fold-never", "radio", "Do not collapse automatically",
             "Each presentation stays as you expand or collapse it."),
            ("pz-fold-big", "radio", "Collapse large presentations", None),
            ("pz-keys-off", "radio", "None",
             "The arrow keys move one slide."),
            ("pz-show-thumbs", "checkbox", "Headings in the thumbnails",
             None),
            ("pz-xcard", "checkbox",
             "Show the section&rsquo;s name in the corner",
             "For a few seconds, as it begins."),
            ("pz-bplay", "checkbox", "Play straight through",
             "When presenting, each presentation runs on into the next.")]:
        i = d.index(f'id="{iid}"')
        lab = d[d.rindex('<label class="pz-opt', 0, i):d.index("</label>", i)]
        lab = " ".join(lab.split())
        assert f'type="{kind}"' in lab, iid
        assert f"<b>{words}</b>" in lab, iid
        if why:
            assert f'class="pz-why">{why}</span>' in lab, iid
            assert len(why) <= 60, iid
        else:
            assert "pz-why" not in lab, iid
    p = [x.split("</p>")[0] for x in d.split('<p class="pz-why"')[1:]]
    assert all(len(" ".join(x.split())) <= 90 for x in p), p
    # the limits, under the choice that reads them
    assert d.index('id="pz-fold-big"') < d.index('id="pz-lims"') < d.index(
        'id="pz-slides"') < d.index('id="pz-mb"')
    # the live copies' doors, words plus icons; the binder's own hidden
    for bid, words in [("pz-parts", "Contents"),
                       ("pz-update", "Discard edits made here"),
                       ("pz-embed", "Make a copy here"),
                       ("pz-bown", "Copy every presentation in")]:
        i = d.index(f'id="{bid}"')
        btn = d[i:d.index("</button>", i)]
        assert "<i data-ic=" in btn and words in btn, bid
    assert '<fieldset class="pz-set" id="pz-set-binder" hidden>' in d
    assert '<button class="dbtn primary" id="pz-done" type="button">Done' in d
    # the keys every dialog answers: Escape closes, Enter is Done
    out = _deck()
    assert "+'#pz-dlg,'    /* the Combine tab's Settings */" in out
    boot = lift_fn(out, "pzBoot")
    assert "['pz-close','pz-done'].forEach" in boot
    assert "if(e.target===d) pzSettingsClose();" in boot
    # a box says what it is now, never a flip of what it was
    assert "fn(i.checked)" in boot
    assert "tick('pz-keys-'+m,function(v){if(v) partKeysSet(m);});" \
        in boot


def test_copy_and_download_are_files():
    html = assets.deck_html()
    f = html[html.index('id="mi-unlinked"'):]
    assert f.index('>Copy with linked slides copied in</button>') < f.index(
        'id="mi-bdl" hidden')
    assert ">Download the project as one file</button>" in f
    out = _deck()
    assert "menuAction('#mi-bdl'," in lift_fn(out, "pzBoot")
    sync = lift_fn(out, "pzSync")
    assert "if(dl) dl.hidden=!bn;" in sync
    assert "if(bs) bs.hidden=!bn;" in sync
    # nothing else is on the tab any more
    for gone in ("pz-copy", "pz-badd", "pz-bdl"):
        assert f'id="{gone}"' not in html, gone


def test_the_tab_has_its_part_its_boot_and_its_colour():
    i = assets.DECK_PARTS.index
    assert i("57d-binders") < i("57e-presentations") < i("99-boot")
    out = _deck()
    assert "  pzBoot();" in out
    app = assets.load("js/app.js")
    assert ("var THEME_ZONES=['home','images','text','design','parts',"
            "'animation',") in app
    css = assets.load("css/core.css")
    assert 'body.th-colorful [data-theme-zone="parts"]{' in css
    assert 'body.th-colorful .rbn-grp[data-tab="parts"]{' in css


def test_settings_stays_on_the_combine_tab_not_the_sheet_bar():
    out = _deck()
    assert "function shtCfgPanel(" not in out
    assert "function pzOpenTab(" not in out
    assert "#sht-cfg" not in out
    assert "on('pz-settings',pzSettings);" in lift_fn(out, "pzBoot")
    # drawn fresh as it opens
    door = lift_fn(out, "pzSettings")
    assert "pzWas='';pzSync();" in door and "d.hidden=false;" in door
    html = assets.load("html/deck.html")
    assert '<i data-ic="settings"></i> Settings</button>' in html
    bar = html[html.index('id="deck-sheets"'):html.index('id="sht-hot"')]
    assert 'id="sht-cfg"' not in bar and 'id="sht-zoom"' in bar


def test_the_tab_follows_every_strip_build():
    out = _deck()
    ren = lift_fn(out, "shtRender")
    assert ren.index("pzSync()") < ren.index("var bar=$('#deck-sheets')")
    assert "pzSync()" in lift_fn(out, "partFoldControlsSync")
    assert "pzSync()" in lift_fn(out, "partKeysControlsSync")
    sync = lift_fn(out, "pzSync")
    # changed only when what it shows changed, and the ribbon refitted
    # only when a control came or went
    assert "if(sig===pzWas) return;" in sync
    assert "if(moved) syncRibbonGroups();" in sync


# ---- the settings -----------------------------------------------------

@needs_js
def test_where_they_show_defaults_and_is_this_browsers():
    out = _run(("pzCfg",), """
var store={},pzNow=null,PZ_KEY='junoview:presentations';
function lsGet(k){return store[k]||null;}
var a=pzCfg();
pzNow=null;store[PZ_KEY]='{"tabs":true,"thumbs":false}';
var b=pzCfg();
pzNow=null;store[PZ_KEY]='not json';
var c=pzCfg();
console.log(JSON.stringify([a,b,c]));
""")
    # the lines between presentations, and one at a time, off
    off = {"lines": False, "apart": False}
    assert out[0] == {"tabs": False, "thumbs": True, "bottom": True, **off}
    assert out[1] == {"tabs": True, "thumbs": False, "bottom": True, **off}
    assert out[2] == out[0]


@needs_js
def test_along_the_bottom_off_takes_the_bar_away():
    out = _run(("shtOff",), """
var pres={name:'t'},deckEl={hidden:false},mode='edit',bottom=true;
function isViewPres(){return false;}
function isColPres(){return false;}
function pageOf(){return {};}
function pzBottomOn(){return bottom;}
var on=shtOff();bottom=false;
console.log(JSON.stringify([on,shtOff()]));
""")
    assert out == [False, True]


# ---- the talk's own slides under a heading of their own ---------------

_STRIP = """
var pres={name:'sea-ice',slides:[{},{sec:'s1'}],sections:{s1:{}}},
  thumbs=true,poster=false,parts=['s1'];
var fold={};
function pageOf(){return {poster:poster};}
function partIds(){return parts;}
function partLink(id){return parts.indexOf(id)>=0?{deck:id}:null;}
function pzThumbsOn(){return thumbs;}
function partFoldNow(){return fold;}
function runs(){return [{id:'',at:0,n:2},{id:'s1',at:2,n:14,name:'w'},
  {id:'s2',at:16,n:1,name:'Mine'},{id:'',at:17,n:3}];}
"""


@needs_js
def test_the_talks_own_runs_head_themselves_named_as_the_sheet_tabs_are():
    out = _run(("partTalkHeads", "partTalkHasParts", "partStripRuns",
                "partOwnBase", "deckShownName"),
               _STRIP + """
fold[':1']=true;
var a=partStripRuns(runs());
thumbs=false;var b=partStripRuns(runs());
thumbs=true;pres.slides=[{},{}];var c=partStripRuns(runs());
console.log(JSON.stringify([a,b,c]));
""")
    a, b, c = out
    assert [(r.get("own"), r.get("name"), r.get("fold")) for r in a] == [
        (":0", "sea-ice", False), (None, "w", None), (None, "Mine", None),
        (":1", "sea-ice (2)", True)]
    # with In thumbnails off, or a talk with no others in it (linked or
    # saved here): no headings of its own
    assert all("own" not in r for r in b + c)


@needs_js
def test_the_own_key_of_a_slide_is_its_sheet_tabs():
    secs = ["", "", "s1", "s1", "s2", "", "", "s1x"]
    out = _run(("partOwnKeyAt", "shtTabs"), "var pres={slides:"
               + json.dumps(secs) + """.map(function(s){return {sec:s};})};
var keys=pres.slides.map(function(s,i){return partOwnKeyAt(i);});
var tabs=shtTabs([{id:'',at:0,n:2},{id:'s1',at:2,n:2},{id:'s2',at:4,n:1},
  {id:'',at:5,n:2},{id:'s1x',at:7,n:1}],0,'t');
console.log(JSON.stringify([keys,tabs.map(function(t){return t.key;})]));
""")
    keys, tabs = out
    # the talk's own slides carry the key their sheet tab has
    assert keys[0] == keys[1] == ":0" == tabs[0]
    assert keys[5] == keys[6] == ":1" == tabs[3]


@needs_js
def test_the_rule_opens_the_one_you_reach_and_closes_the_talks_own_too():
    """The rule opens the one you reach and closes the other. A talk with a
    part at its front and its own slides after: in the part, the talk's own
    close; in the talk's own, the part closes. A section of the talk's is a
    presentation of it too, and folds the same way."""
    deck = _deck()
    src = deck + "\n" + assets.load("js/deck/50-review-and-overview.js")
    body = """
var pres={name:'sea-ice',sections:{p:{name:'w',link:{deck:'w'}},
  m:{name:'Mine'}},slides:[]};
var i;for(i=0;i<14;i++) pres.slides.push({sec:'p'});
for(i=0;i<3;i++) pres.slides.push({});
pres.slides.push({sec:'m'});pres.slides.push({});
var cur=0,partFoldAt={},partFoldSess={},store={};
function lsGet(k){return store[k]||null;}
function pageOf(){return {};}
function pzThumbsOn(){return true;}
function partIds(){return ['p'];}
function partLink(id){var d=pres.sections[id];return d&&d.link||null;}
function secName(id){return pres.sections[id].name;}
function secFolded(id){return false;}
var out=[];
function step(at){cur=at;partAutoFold();
  out.push(JSON.parse(JSON.stringify(partFoldNow())));}
step(0);step(15);step(17);
console.log(JSON.stringify(out));
"""
    out = _run(("partFoldCfg", "partFoldPlan", "partAutoFold",
                "partTalkHeads", "partTalkHasParts", "partOwnKeyAt",
                "partFoldNow",
                "sectionRuns"), body, src)
    in_part, in_own, in_section = out
    assert in_part == {"p": False, ":0": True, ":1": True, "m": True}
    assert in_own == {"p": True, ":0": False, ":1": True, "m": True}
    # in the talk's own section "Mine": it opens, everything else closes
    assert in_section == {"p": True, ":0": True, ":1": True, "m": False}


def test_the_strip_draws_the_heading_and_goes_to_it():
    out = _deck()
    assert ("if(!r.id&&r.own&&typeof partTalkRow==='function') "
            "return partTalkRow(r);") in lift_fn(out, "secRow")
    film = out[out.index("  function renderFilm(){"):]
    assert "partStripRuns(runs);" in film
    assert "if(r.id||r.own) head[r.at]=r;" in film
    row = lift_fn(out, "partTalkRow")
    assert "el.className='film-sec linked film-talk'" in row
    assert "partTalkFold(r.own,!r.fold)" in row and "filmSecGo(r)" in row
    assert "mem[r.own||r.id]" in lift_fn(out, "filmSecGo")
    # the heading clicked stays put when the rule folds the others
    assert ".film-talk[data-own=" in lift_fn(out, "filmAnchorSel")
    # a part's heading and a section's are kept apart by In thumbnails
    assert "'\\u0001plain'" in lift_fn(out, "filmSecRowKept")
    css = assets.load("css/deck.css")
    assert ".film-sec.film-talk{--part-c:var(--chrome-ink-3);" in css


# ---- a live copy, and both ways asking first ---------------------------

_ASK = """
var asked=[],answer=true,did=[];
function askYes(o,cb){asked.push(o);cb(answer);}
var pres={slides:[{lk:'s1'},{lk:'s1'},{}],name:'sea-ice'};
function partLink(id){return id==='s1'?{deck:'work-and-future-organisation'}
  :null;}
function partUnlink(id){did.push('unlink '+id);}
function partRefusal(n){return n==='bad'?'no':'';}
function partSource(n){return {slides:[1,2,3,4]};}
function partAdd(n){did.push('add '+n);return '';}
function partRelink(id,n){did.push('relink '+id+' '+n);return '';}
"""


@needs_js
def test_embedding_asks_what_changes_and_that_it_undoes():
    out = _run(("partCount", "partEmbedAsk"), _ASK + """
answer=false;partEmbedAsk('s1');
answer=true;var after=0;partEmbedAsk('s1',function(){after++;});
partEmbedAsk('s1',null,{title:'T',ok:'Remove and embed',
  what:'The slides join the section above. ',
  run:function(id){did.push('remove '+id);}});
console.log(JSON.stringify({asked:asked,did:did,after:after}));
""")
    q = out["asked"][0]
    # Make a copy here, in a sentence
    assert q["title"] == "Make a copy here?"
    assert q["what"] == ("The 2 slides become this presentation’s own. "
                         "“work-and-future-organisation” stays as it is.")
    assert q["ok"] == "Make a copy" and q["cancel"] == "Keep it linked"
    # no on the first, yes on the next two: the verb ran only then
    assert out["did"] == ["unlink s1", "remove s1"] and out["after"] == 1
    assert out["asked"][2]["what"].startswith("The slides join the section")


@needs_js
def test_adding_a_live_copy_asks_first():
    out = _run(("partCount", "partAddAsk"), _ASK + """
var said=[];
answer=false;partAddAsk('Methods',function(w){said.push(w);});
answer=true;partAddAsk('Methods',function(w){said.push(w);});
partAddAsk('bad',function(w){said.push(w);});
partAddAsk('Other',function(w){said.push(w);},'s1');
console.log(JSON.stringify({asked:asked,did:did,said:said}));
""")
    q = out["asked"][0]
    # linking in
    assert q["title"] == "Link “Methods” in?"
    assert q["what"] == ("Its 4 slides go at the end, read only here. "
                         "It updates from “Methods”.")
    assert q["ok"] == "Link it in"
    relink = out["asked"][2]
    assert relink["title"] == ("Link “Other” in place of "
                               "“work-and-future-organisation”?")
    # declined: null; refused: the reason, unasked; yes: done
    assert out["said"] == [None, "", "no", ""]
    assert out["did"] == ["add Methods", "relink s1 Other"]


def test_every_door_that_links_or_embeds_asks():
    out = _deck()
    pick = lift_fn(out, "renderPartsPicker")
    assert "partAddAsk(c.name,function(why){" in pick
    assert "partRelink(relink,c.name):partAdd(c.name)" not in pick
    # Contents' chip is the tab's menu, whose Make a copy asks
    grp = lift_fn(out, "partContents")
    assert "shtMenu(t,null,chip)" in grp and "'Unlink'" not in grp
    menu = lift_fn(out, "shtMenu")
    assert "'Make a copy here'" in menu
    assert "function(){partEmbedAsk(t.id);}" in menu
    # no divider to remove, from the strip's button or its menu (it would
    # merge two presentations in one click)
    assert "function secRemoveDivider(" not in out
    assert "Remove the divider" not in lift_fn(out, "openFilmMenu")
    assert "partEmbedAsk(pid," in lift_fn(out, "pzBoot")


def test_a_part_says_live_copy_and_no_arrows_say_refresh():
    """The update arrows are only on a live copy that updates. A
    presentation shows its mark where one is shown, and a pen where the
    click edits."""
    out = _deck()
    sec = lift_fn(out, "secRow")
    assert "pb.className='film-sec-part film-part-kind';" in sec
    # "linked", and where it is kept is never on its hover
    assert "pb.textContent='linked';" in sec
    assert "bic('reload')" not in sec
    tab = lift_fn(out, "shtTab")
    # every tab wears its file's mark: a presentation's, never the update
    # arrows
    assert "ic.innerHTML=shtIconOf(t);" in tab
    assert "bic('reload')" not in lift_fn(out, "shtIconOf")
    assert "'Linked from “'+t.deck+'”'" in tab and "where" not in \
        tab.split("b.title=(t.part")[1]
    grp = lift_fn(out, "partContents")
    assert "bic(t.member?'folder':t.part?'newdeck':" in grp
    # where its slides are kept is said; Other settings opens
    assert "whereW.textContent=partWhere(t);" in grp
    assert "chip.textContent='Other settings ';" in grp
    chip = lift_fn(out, "partChipSync")
    # two words that fit the column; the heading under it and its tip name
    # the live copy, and the count beside it is the number alone while it
    # shows (deck.css, .part-on)
    assert "txt=l.edit?'Editing here':'Read only';ic='newdeck';" in chip
    assert "row.classList.toggle('part-on',!!txt);" in chip
    css = assets.load("css/deck.css")
    assert ".deck-where.part-on .where-n{flex:none;}" in css
    assert ".deck-where.part-on .where-w,.deck-where.part-on .where-s" \
        "{display:none;}" in css
    assert ".deck-where.part-on .where-part{flex:none;}" in css
    assert "bi.innerHTML=bic(ic);" in chip
    html = assets.deck_html()
    btn = html[html.index('id="where-part"'):]
    assert btn.index('<span class="wp-ic" data-ic=""></span>') < btn.index(
        "</button>")
    assert ">Copy with linked slides copied in</button>" in html
    assert "' (embedded)'" in lift_fn(out, "partsUnlinkedCopy")


# ---- As tabs: the group in app.js --------------------------------------

@needs_js
def test_as_tabs_groups_the_talk_with_its_parts_and_takes_it_away():
    app = assets.load("js/app.js")
    fns = "\n".join(lift_fn(app, f) for f in (
        "tabsNorm", "tabsNewGroup", "tabsSetGroup", "tabsJoin",
        "tabsUngroup"))
    group = _lift_assign(app, "APP.tabsGather=function(")
    back = _lift_assign(app, "APP.tabsPutBack=function(")
    ungroup = _lift_assign(app, "APP.tabsUngroup=function(")
    from test_collections import _node
    out = _node(fns + """
var APP={},lay=tabsNorm(null);
function tgColours(){return ['blue','red','green'];}
function tabsLay(){return lay;}
function tabsChange(l){lay=l;}
""" + group + back + ungroup + """
/* X is in a group of yours, alone */
lay=tabsNewGroup(lay,'pres:x','gX');
lay=tabsSetGroup(lay,'gX',{name:'Mine',colour:'green'});
var got=APP.tabsGather(['pres:sea-ice','pres:w'],'sea-ice'),made=got.made;
var one=JSON.parse(JSON.stringify(lay));
var again=APP.tabsGather(['pres:sea-ice','pres:w','pres:x'],'sea-ice');
var two=JSON.parse(JSON.stringify(lay));
APP.tabsPutBack(again.moved);APP.tabsUngroup(made);
console.log(JSON.stringify({made:made,one:one,again:again,two:two,
  three:lay}));
""")
    one = out["one"]
    assert out["made"] and one["groups"][1]["name"] == "sea-ice"
    assert one["of"]["pres:sea-ice"] == out["made"]
    assert one["of"]["pres:w"] == out["made"]
    # the talk's group is used again, nothing new is made, and the part in
    # a group of yours is gathered into it rather than left there with the
    # talk in a group alone
    assert out["again"]["made"] == ""
    assert out["two"]["of"]["pres:x"] == out["made"]
    assert out["again"]["moved"] == {
        "pres:x": {"id": "gX", "name": "Mine", "colour": "green"}}
    # off: back in its own group, made again though it had gone empty,
    # and the group it made is gone
    three = out["three"]
    assert [g["name"] for g in three["groups"]] == ["Mine"]
    assert three["of"] == {"pres:x": "gX"}


def test_as_tabs_opens_the_parts_behind_and_closes_only_its_own():
    out = _deck()
    sync = lift_fn(out, "pzTabsSync")
    # the talk's tab in a group of its name, with a tab in it for each
    # presentation the bottom tabs have, and nothing opened behind it
    assert "var runs=shtList().map(" in sync
    assert "noteSessionOpen(n);" not in sync
    assert "if(sig===pzTabsWas){pzRunTabsLit();return;}" in sync
    assert "APP.tabsGather(['pres:'+lead],lead)" in sync
    assert "mine.groups.push(got.made)" in sync
    close = lift_fn(out, "pzTabsClose")
    assert "if(!pres||n!==pres.name) closeOpenPresentation(n);" in close
    assert "APP.tabsUngroup(g)" in close
    assert close.index("APP.tabsPutBack(mine.moved)") < close.index(
        "APP.tabsUngroup(g)")
    cfg = lift_fn(out, "pzCfgSet")
    assert "if(!c.tabs) pzTabsClose();" in cfg
