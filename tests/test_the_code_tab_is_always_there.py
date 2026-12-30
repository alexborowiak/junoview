"""The Code tab is always on the ribbon, with Clear all output; code folds;
Appearance is on Style; the tabs a selection brings are visually separated
from the ones that are always there.

Pinned as text here, the fold helper run in the JS engine as it ships;
driven in Chromium in tests/test_code_tab_in_a_browser.py.
"""

from __future__ import annotations

import re

import pytest

from helpers_js import js_engine, lift_fn, run_json
from junoview import assets
from test_code_boxes import _run

NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

DECK_LEVEL = ("cb-runall", "cb-clearall", "cb-restart", "cb-share", "cb-data",
              "cb-btn", "cb-live", "cb-scripts", "cb-deftheme", "cb-themeto",
              # Style and Language, for the next code box with none selected
              "cb-themewrap", "cb-sizecell", "cb-bgbtn", "cb-bdbtn",
              "cb-langwrap")
BOX_LEVEL = ("cb-fold",)


def _tag(html: str, cid: str) -> str:
    i = html.index(f'id="{cid}"')
    return html[html.rindex("<", 0, i):html.index(">", i) + 1]


def test_the_code_groups_are_the_ribbons_own_not_the_selections():
    html = assets.load("html/deck.html")
    static = html[html.index('<div class="rbn-static">'):
                  html.index('<span class="et-fmt" id="et-fmt" hidden>')]
    fmt = html[html.index('<span class="et-fmt" id="et-fmt" hidden>'):]
    for cls in ("rbn-cb-cells", "rbn-cb-style", "rbn-cb-vars", "rbn-cb-files",
                "rbn-cb-opts",
                "rbn-cb-run", "rbn-cb-more"):
        # (the presentation's own Files and Presenting, and More, fold
        # first)
        assert (f'class="rbn-grp {cls}" data-tab="code"' in static
                or f'class="rbn-grp {cls} rbn-foldfirst" data-tab="code"'
                in static), cls
        assert f'class="rbn-grp {cls}"' not in fmt, cls
    # the size and the box are in Code > Style, not the Style tab, and the
    # Run button's two switches went with them
    for cls in ("rbn-cb-size", "rbn-cb-box"):
        assert cls not in html, cls
    style = html[html.index('class="rbn-grp rbn-cb-style"'):
                 html.index('<span class="rbn-lab">Style</span>')]
    for cid in ("cb-deftheme", "cb-size", "cb-bgbtn", "cb-bdbtn",
                "cb-themeto", "cb-btn", "cb-btnout"):
        assert f'id="{cid}"' in style, cid
    assert '<span class="cb-cap">Theme</span>' in style
    assert "Code colours" not in html
    # the language is Style's too, and Collapse is the selected code's
    assert 'id="cb-lang"' in style
    run = html[html.index('class="rbn-grp rbn-cb-run"'):
               html.index('<span class="rbn-lab">Selected code</span>')]
    assert 'id="cb-fold"' in run and 'id="cb-foldout"' in run
    for cls in ("rbn-cb-code", "rbn-cb-fold", "rbn-cb-theme"):
        assert cls not in html, cls


def test_the_presentations_controls_are_never_hidden_with_the_selection():
    html = assets.load("html/deck.html")
    for cid in DECK_LEVEL:
        assert " hidden" not in _tag(html, cid), cid
    for cid in ("cb-run", "cb-clear", "cb-exe", "cb-fold", "cb-runclick",
                "cb-sliders"):
        assert " hidden" in _tag(html, cid), cid
    deck = assets.deck_js()
    tables = deck[deck.index("  var FMT_KINDS={"):
                  deck.index("  function fmtAllIds(")]
    for cid in DECK_LEVEL:
        assert f"#{cid}" not in tables, cid
    for cid in BOX_LEVEL:
        assert f"#{cid}" in tables, cid
    # with nothing selected the Style group is the next box's
    assert "    if(cbSelCode()){fmtApply(cbCodeOnly(fn));return true;}" in deck
    assert "    CB_STYLE_KEYS.forEach(function(k){if(nx[k]!=null) a[k]=nx[k];});" \
        in deck
    assert "'#cb-exe':'code'" not in tables
    assert "#cb-run #cb-clear #cb-runclick #cb-sliders #cb-exe" in tables
    # ...and their pressed states follow the presentation on every pass
    assert "  function cbDeckSync(){" in deck
    assert deck.count("if(typeof cbDeckSync==='function') cbDeckSync();") == 2


def test_clear_all_output_sits_beside_run_all_in_words_and_an_icon():
    html = assets.load("html/deck.html")
    run = html[html.index('class="rbn-grp rbn-cb-cells"'):
               html.index('<span class="rbn-lab">Code cells</span>')]
    ids = re.findall(r'\bid="([a-z0-9-]+)"', run)
    # full-size tiles, Add code cell first; the selected code's own
    # controls are in a group of their own on the right, so selecting a
    # code cell moves nothing in this one
    assert ids == ["cb-add", "cb-runall", "cb-clearall"], ids
    assert 'class="fx-tile big-tile rbn-tall et" id="cb-add"' in run
    assert 'data-tool="runcode"' in run
    assert '<i data-ic="eraser"></i><span>Clear all output</span></button>' \
        in run
    deck = assets.deck_js()
    assert "if(ca) ca.addEventListener('click',function(){cbClearAll();});" \
        in deck
    clear = deck[deck.index("  function cbClearAll(){"):]
    clear = clear[:clear.index("\n  }\n")]
    # every slide, code that ran stays code that runs, one undo step
    assert "(pres.slides||[]).forEach(function(s,si){" in clear
    assert "        a.run=1;\n        delete a.out;" in clear
    assert clear.count("markDirty(") == 1
    assert "hit.forEach(function(si){refreshThumb(si);});" in clear
    assert "toast('No code output to clear');" in clear
    # and Run all with nothing to run says why
    assert "toast('No runnable code in this presentation yet" in deck


def test_the_code_tab_stands_before_the_two_a_selection_brings():
    deck = assets.deck_js()
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in deck
    # (Table, a logbook's, comes with the caret in one)
    assert ("{id:'code',label:'Code'},   /* always present */\n         "
            "   {id:'lbtable',label:'Table'},   /* a logbook's */\n"
            "            {id:'object',label:'Object'},{id:'style',label:'Style'}"
            "],") in deck
    html = assets.load("html/deck.html")
    assert 'class="rbn-tab rbn-ctx" id="rbn-tab-style"' in html
    assert 'class="rbn-tab rbn-ctx" id="rbn-tab-object"' in html
    assert 'class="rbn-tab" id="rbn-tab-code"' in html
    css = assets.load("css/deck.css")
    # a rule before the first that shows, and their names in the accent
    assert ".rbn-tabs .rbn-tab.rbn-ctx::before{content:\"\";" in css
    assert (".rbn-tabs .rbn-tab.rbn-ctx:not(.rbn-tab-off):not([hidden])"
            "~.rbn-ctx::before{\n  display:none;}") in css
    assert "color:color-mix(in srgb,var(--cyan) 62%,var(--chrome-ink));" in css


def test_a_selection_that_carried_you_to_code_takes_you_back():
    """Code no longer empties when the selection goes, so the empty-tab
    fall-back that returns from Style and Object never fires for it;
    showFmt asks where the selection carried you."""
    deck = assets.deck_js()
    assert "  var tabCarriedTo='';" in deck
    assert "    tabCarriedTo=transient?t:'';" in deck
    # a tab you click is chosen, even the one you are on
    assert ("      tabCarriedTo='';\n      /* a click on the tab you are "
            "already on") in deck
    assert ("      if(tabCarriedTo&&activeTab()===tabCarriedTo&&tabBeforeSel\n"
            "         &&TABS.indexOf(tabBeforeSel)>=0){\n"
            "        curTab=tabBeforeSel;lsSet(tabKey(),curTab);") in deck
    # carried on from Code to Style, the way back is still the tab chosen
    assert ("if(wantTab&&!ctxNow&&activeTab()!==tabCarriedTo) "
            "tabBeforeSel=activeTab();") in deck


def test_appearance_is_on_style():
    html = assets.load("html/deck.html")
    assert '<span class="rbn-grp rbn-appearance" data-tab="style"' in html


@NO_JS
def test_folded_code_shows_its_first_line_with_anything_on_it():
    got = _run("console.log(JSON.stringify(["
               "'', 'x = 1', 'x = 1\\n', 'a\\nb', '# load\\nx\\ny\\n',"
               "'\\n\\n  # c\\nx', '\\r\\nx\\r\\ny'].map(cbFoldOf)));")
    assert got == [None, None, None, {"at": 0, "more": 1},
                   {"at": 0, "more": 2}, {"at": 2, "more": 3},
                   {"at": 1, "more": 2}]


@NO_JS
def test_a_line_that_opens_a_block_folds_it():
    # as a notebook's arrows do: `if x:` and `else:` each fold the lines
    # indented under them; the first line, opening none, collapses the whole
    # code
    src = "x = 4\\n\\nif x > 3:\\n    print(x)\\nelse:\\n    pass\\n"
    got = _run("var a={k:'code',text:'" + src + "'};"
               "var b=cbBlocks(a.text),v=cbVis(a);"
               "a.folds=[2];var w=cbVis(a);"
               "console.log(JSON.stringify([b,v.rows,cbArrowAt(a,v,0),"
               "cbArrowAt(a,v,2),cbArrowAt(a,v,3),w.rows,w.shut,"
               "cbVisToSrc(w,13),cbVisToSrc(w,17)]));")
    assert got == [{"2": 3, "4": 5}, [0, 1, 2, 3, 4, 5], "whole", "block", "",
                   [0, 1, 2, 4, 5], {"2": 1}, 13, 30]


@NO_JS
def test_collapsed_and_in_a_folder_are_two_things():
    """a folder of Layers is a name in `fold`, on code too, and code
    collapsed is a number there, which is where every version reads it. A box
    that is both says the second in `foldAll`"""
    js = assets.deck_js()
    got = run_json(
        "\n".join(lift_fn(js, f) for f in (
            "layFolder", "layFolderPut", "folderNames", "cbShut",
            "cbShutPut")) + """
      var a={k:'code'},b={k:'text',fold:'Plots'},out=[];
      function now(){out.push([a.fold===undefined?null:a.fold,
        a.foldAll||0,layFolder(a),cbShut(a),folderNames({annots:[a,b]})]);}
      cbShutPut(a,true);now();
      layFolderPut(a,'Code');now();
      layFolderPut(a,'Python');now();
      cbShutPut(a,false);now();
      cbShutPut(a,true);layFolderPut(a,'');now();
      cbShutPut(a,false);now();
      layFolderPut(b,'');layFolderPut(null||{},'');out.push(b);
      console.log(JSON.stringify(out));""")
    assert got == [
        [1, 0, "", True, ["Plots"]],
        ["Code", 1, "Code", True, ["Code", "Plots"]],
        ["Python", 1, "Python", True, ["Python", "Plots"]],
        ["Python", 0, "Python", False, ["Python", "Plots"]],
        [1, 0, "", True, ["Plots"]],
        [None, 0, "", False, ["Plots"]],
        {"k": "text"}]


def test_folding_is_drawn_everywhere_the_box_is():
    deck = assets.deck_js()
    # the face: the lines kept, each coloured as it is in the whole source,
    # with the arrows' column where the box can be worked on
    assert "  function cbFace(a,editing,gut){" in deck
    assert "      if(v.shut[n]!=null) h+=cbMoreHtml(v.shut[n],n,gut);" in deck
    assert "    if(gut) cbFoldWire(code,a);" in deck
    # a folded line ends in a short ⋯, never a line of words
    assert "cbFoldBar" not in deck
    assert ("      var fb=cbOutMore(a,cbOutWords(t,figs.length,tabs.length),"
            "live);") in deck
    # the arrows are in a column inside the box, as in Jupyter
    assert "    b.className='an-code-chev an-code-chev-out'+(on?' shut':'');" \
        in deck
    assert "    b.setAttribute('aria-expanded',String(!on));" in deck
    assert "an-code-foldbtn" not in deck and "cbGutSync" not in deck
    # the ribbon's Collapse code, every selected code box, one undo step
    assert "        cbShutPut(x,on&&!!cbFoldOf(x.text));}));" in deck
    assert "    if(fd) fd.setAttribute('aria-pressed',String(cbShut(a)));" \
        in deck
    # the thumbnail and the .pptx, as the slide
    assert "    if(cbVis(a).cut) t.innerHTML=cbFace(a,false);" in deck
    # (those of them a walkthrough's step shows)
    assert "vr=v.cut?v.rows.slice()" in deck
    assert "      lines=vr.map(function(n){" in deck
    # typing shows every line: the caret lands where you pointed, and a
    # change to the words lets the folds go
    assert "    if(v0&&v0.cut) at=cbVisToSrc(v0,at);" in deck
    assert "      delete a.folds;" in deck
    css = assets.load("css/deck.css")
    assert ".an-code-more::after{content:'\\22ef';}" in css
    assert ".an-code-gt{display:inline-block;position:relative;width:.8em;" in css
    html = assets.load("html/deck.html")
    assert '<i data-ic="collapse"></i> Collapse code</button>' in html
