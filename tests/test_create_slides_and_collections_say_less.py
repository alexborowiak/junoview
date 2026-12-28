"""The collection text and Create slides use fewer words.

The product has one voice: sentence-case labels, toasts of about eight
words, one-line empty states, the longer story behind a "?". This covers the
collection text (New collection's sentence, the Collect menu, the Collect
showing toast) and the notebook's Create slides dialog (no "presentation"
kicker, one Cancel, no sentence of copy, no sub-line under every choice, and
a short toast).

These run the builders (the Collect menu, Collect showing, New collection,
the dialog's summary and the import's toast) with the DOM stood in for, and
read what they say; and read the dialog's markup.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

DOM = r"""
function fake(tag){return {tag:tag,kids:[],style:{},attrs:{},title:'',
  textContent:'',innerHTML:'',className:'',offsetHeight:100,offsetWidth:220,
  classList:{add:function(){},toggle:function(){},
    contains:function(){return false;}},
  setAttribute:function(k,v){this.attrs[k]=String(v);},
  getAttribute:function(k){return k in this.attrs?this.attrs[k]:null;},
  appendChild:function(c){this.kids.push(c);return c;},
  querySelector:function(){return fake('q');},
  addEventListener:function(){},focus:function(){},
  getBoundingClientRect:function(){
    return {left:900,top:40,right:1020,bottom:70,width:120,height:30};}};}
var document={createElement:function(t){return fake(t);},body:fake('body'),
  addEventListener:function(){}};
var window={innerWidth:1366,innerHeight:657};
var localStorage={getItem:function(){return null;},setItem:function(){}};
var TOAST=[],ASK=[];
function bic(){return '';}
function colToast(m){TOAST.push(m);}
function toast(m){TOAST.push(m);}
function askText(o){ASK.push(o);}
var colMenuEl=null; function colMenuClose(){}
var COLS=['col'];
function colNames(){return COLS;}
function colItemFromCard(){return null;} function colAdd(){return 0;}
function colSaid(){} function openCollection(){}
function presentationByName(){return false;}
function draftSet(){} function deckMetaSet(){}
"""


def _run(src: str, names: tuple, body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    script = DOM + "\n".join(lift_fn(src, n) for n in names) + "\n" + body
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def _words(s: str) -> int:
    return len([w for w in s.split() if w not in ("—", "-")])


# ---- the collection text ------------------------------------------------

def test_the_collect_menus_say_less():
    out = _run(assets.deck_js(),
               ("colMenu", "colCollectShowing", "newCollection"), r"""
      var colShowingCards=null,menus=[];
      function last(){var m=document.body.kids[document.body.kids.length-1];
        return {head:m.kids[0].textContent,
          chip:m.kids[1]&&m.kids[1].className==='col-menu-chip'
            ?[m.kids[1].innerHTML.trim(),m.kids[1].title]:null};}
      // a figure's Collect: the head and the With its code chip
      colMenu(fake('b'),{code:true,pick:function(){}});
      menus.push(last());
      // Collect showing with 27 cells and with 1 showing...
      function showing(n){colShowingCards=function(){
        return n<0?null:{stem:'nb',cards:new Array(n+1).join(',').split(',')
          .slice(0,n)};};}
      showing(27);colCollectShowing(fake('b'));menus.push(last());
      showing(1);colCollectShowing(fake('b'));menus.push(last());
      // ...and with no notebook open (a collection's tab is the active one)
      showing(-1);colCollectShowing(fake('b'));
      newCollection(function(){});
      // with no collection made yet: one row, and no heading over it
      function rows(){var m=document.body.kids[document.body.kids.length-1];
        return m.kids.map(function(k){
          return [k.className,k.innerHTML||k.textContent];});}
      COLS=[];var none=[];
      colMenu(fake('b'),{pick:function(){}});none.push(rows());
      showing(27);colCollectShowing(fake('b'));none.push(rows());
      console.log(JSON.stringify({menus:menus,toast:TOAST,ask:ASK,none:none}));
    """)
    assert out["none"] == [
        [["col-menu-row col-menu-new",
          "<span>Add to a new collection\u2026</span>"]],
        [["col-menu-row col-menu-new",
          "<span>Add 27 cells to a new collection\u2026</span>"]]]
    fig, many, one = out["menus"]
    assert fig["head"] == "Add to a collection"
    assert fig["chip"][0] == "With its code"
    assert _words(fig["chip"][1]) <= 12, fig["chip"]
    assert fig["chip"][1] == "Also collect the cells that make this figure"
    assert many == {"head": "Add 27 cells to", "chip": None}
    assert one["head"] == "Add 1 cell to"
    assert out["toast"] == [
        "Collect showing adds the cells a notebook is showing"]
    # New collection: what a collection is lives behind the title's "?"
    (ask,) = out["ask"]
    assert ask["title"] == "New collection"
    assert "what" not in ask
    assert ask["label"] == "Name"
    assert ask["help"].startswith("A collection gathers cells from your "
                                  "notebooks")
    assert ask["ok"] == "Create"


def test_the_collect_menu_never_runs_past_the_window():
    """The Collect showing heading must not run past the window's edge at
    1366. The menu is clamped to the window by its measured width, and is
    also never wider than the window"""
    css = assets.load("css/app.css")
    rule = css.split(".col-menu{", 1)[1].split("}", 1)[0]
    assert "max-width:min(320px,calc(100vw - 12px));" in rule
    menu = lift_fn(assets.deck_js(), "colMenu")
    assert "-mw-6)))" in menu and "window.innerWidth" in menu


def test_a_question_hides_what_it_does_not_ask_wherever_it_is_asked():
    """New collection's sentence moved behind its "?", leaving it a
    question with no `what` -- and asked from the reader, the dialog is on
    the page body (askHost), out of reach of `.deck [hidden]`, where
    .aa-what's display:flex beat the browser's own [hidden]: an empty box
    under the title (main drew it for every label-only question asked
    from the reader or the library, 432x18 at 1366x657). The question
    carries its own rule now."""
    host = lift_fn(assets.deck_js(), "askHost")
    assert "var host=(deckEl&&!deckEl.hidden)?deckEl:document.body;" in host
    css = assets.load("css/deck.css")
    assert ".ask-dlg [hidden]{display:none!important;}" in css
    assert ".aa-what{position:relative;" in css   # the rule it must beat
    ask = lift_fn(assets.deck_js(), "askText")
    assert "what.textContent=o.what||'';what.hidden=!o.what;" in ask


def test_help_names_the_chip_as_the_menu_does():
    help_html = assets.help_html()
    assert "<b>With its code</b>" in help_html
    assert "With the code that makes it" not in help_html
    assert "With the code that makes it" not in assets.deck_js()


# ---- Create slides --------------------------------------------------------

def _dialog() -> str:
    page = assets.page_template()
    # from the end of its own opening tag
    return page.split('<div class="auto-slides-dialog"', 1)[1].split(
        ">", 1)[1].split('<nav class="presrail"', 1)[0]


def test_the_create_slides_dialog_says_less():
    d = _dialog()
    # no kicker, one Cancel (the foot's), no copy paragraph
    assert "auto-slides-kicker" not in d and "presentation</div>" not in d
    assert 'id="auto-slides-close"' not in d
    assert d.count(">Cancel<") == 1 and 'id="auto-slides-cancel"' in d
    assert "auto-slides-copy" not in d
    css = assets.load("css/app.css")
    for gone in (".auto-slides-kicker", ".auto-slides-close",
                 ".auto-slides-copy"):
        assert gone not in css, gone
    assert "#auto-slides-close" not in assets.app_js()
    # the how-to is behind the title's "?"
    head = d.split('<div class="auto-slides-head">', 1)[1].split("</div>")[0]
    assert re.search(r'<h2 id="auto-slides-title">Create slides</h2>\s*'
                     r'<button type="button" class="jv-q"', head)
    assert 'aria-label="Help: Create slides"' in head
    q = re.search(r'data-q="([^"]*)"', head).group(1)
    assert "heading the title" in q and "new presentation" in q
    assert "Animations brings each slide" in q
    # "From", and a sub-line only where the name alone does not say it
    assert "<legend>From</legend>" in d
    smalls = re.findall(r"<small[^>]*>([^<]*)</small>", d)
    assert smalls == ["", "Pinned or labelled"], smalls
    # what shows, outside the "?": about two lines of a dialog
    shown = re.sub(r"<!--.*?-->", " ", d, flags=re.S)
    shown = re.sub(r"<[^>]*>", " ", shown)
    words = re.findall(r"[A-Za-z]+", shown)
    assert len(words) <= 30, (len(words), " ".join(words))
    # the door's tooltip says what it does, the dialog says how
    door = assets.page_template().split('id="doc-autoslides"', 1)[1]
    title = re.search(r'title="([^"]*)"', door).group(1)
    assert title == "Make slides from this notebook"


def test_the_summary_counts_sections_in_a_word():
    out = _run(assets.app_js(), ("autoSlidesDialogSummary",), r"""
      var SUM={textContent:''},SCOPE='all',N=9;
      function $(s){return s==='#auto-slides-summary'?SUM
        :s.indexOf(':checked')>=0?{value:SCOPE}:null;}
      var autoDialogStem='nb',autoDialogSection='s1';
      var autoExtra={table:false,code:false};
      function autoPlan(stem,scope,sid,countOnly){
        var ss=[];for(var i=0;i<N;i++) ss.push({items:[1,2]});
        return N<0?null:{sections:ss};}
      var said=[];
      [[9,'all'],[1,'section'],[0,'marks'],[-1,'all']].forEach(function(c){
        N=c[0];SCOPE=c[1];autoSlidesDialogSummary();said.push(SUM.textContent);});
      console.log(JSON.stringify({said:said}));
    """)
    assert out["said"] == ["9 sections, 18 cells", "1 section, 2 cells",
                           "No cell is pinned or labelled",
                           "Nothing to make slides from"]


def test_the_toast_after_create_is_short():
    out = _run(assets.deck_js(), ("autoDeckImport",), r"""
      var N=14;
      function autoDeckMake(){var s=[];for(var i=0;i<N;i++) s.push({annots:[]});
        return {slides:s};}
      function embedIfAbsent(){} function deckMadeNew(){}
      function importDeckText(){return 1;}
      function animRuleForNew(){return 1;} function animRuleOfDeck(){return {};}
      autoDeckImport({scopeLabel:'the whole notebook'});
      autoDeckImport({scopeLabel:'the section “Dataset”',
        animations:true,animRuleFrom:'Talk'});
      N=1;autoDeckImport({scopeLabel:'the cells you marked'});
      N=0;autoDeckImport({scopeLabel:'the whole notebook'});
      console.log(JSON.stringify({toast:TOAST}));
    """)
    assert out["toast"] == [
        "14 slides from the whole notebook",
        "14 slides from the section “Dataset”, animated by “Talk”’s rule",
        "1 slide from the cells you marked",
        "No markdown or figures in the whole notebook",
    ]
    for t in out["toast"]:
        assert _words(t) <= 10, t
