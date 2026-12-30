"""A figure on a slide and the output of a code box say what is so.

A slide draws a notebook's figure from the copy kept with the file, or from
the notebook when the figure is a live link, and which of the two may change
by an undo or by opening another file. The Images pane lists the slide's
pictures as they are after an edit. A figure kept before its notebook was run
again is said to be the kept one. Code boxes run one after another, and one
that waits can be stopped without ending the one that runs. A page whose app
was closed or started again says that, whatever was asked of it.

The functions are lifted out of the shipped script and run in a JS engine
with small stand-ins for what they call (helpers_js).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, store_js
from junoview import assets
from junoview.notebook.outputs import _printed

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _js(names: list[str], probe: str, src: str = ""):
    """The named functions of the editor (or of ``src``), then ``probe``,
    which calls ``say(value)`` once with what the test compares."""
    src = src or assets.deck_js()
    body = "\n".join(lift_fn(src, n) for n in names)
    body += ("\nfunction say(v){console.log('@@'+JSON.stringify(v));}\n"
             + probe)
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("@@")][-1]
    return json.loads(line[2:])


# -- kept copies and live links ------------------------------------------

def test_a_live_link_undone_is_a_figure_drawn_again():
    got = _js(["liveMoved"], """
      say([liveMoved({'n::a':1,'n::b':1},{'n::b':1,'n::c':1}),
           liveMoved(null,{'n::a':1}),liveMoved({'n::a':1},undefined),
           liveMoved({'n::a':1},{'n::a':1})]);""")
    assert got == [["n::a", "n::c"], ["n::a"], ["n::a"], []]
    # an undo step puts the links back first and then draws those again
    step = lift_fn(assets.deck_js(), "histRestore")
    assert "var liveWas=pres.live||{};" in step
    assert (step.index("if(d[k]) pres[k]=d[k]; else delete pres[k];")
            < step.index("liveMoved(liveWas,pres.live)"
                         ".forEach(dropFrameCache);"))


def test_a_live_frame_is_not_lent_to_a_file_that_keeps_a_copy():
    got = _js(["framePart"], """
      var frameNodeCache={},live=true,built=[];
      function normRef(r){return r;}
      function embAt(r){return r;}
      function refIsLive(){return live;}
      function cellFacets(){return {figure:1};}
      function autoPart(){return 'figure';}
      function hasFacet(){return true;}
      function applyPartFilter(b){return b;}
      function plotFit(){return true;}
      function $$(){return [];}
      function cloneBody(){
        var from=live?'notebook':'kept copy';built.push(from);
        return {from:from,cloneNode:function(){return this;}};
      }
      var a=framePart('n::a').from;live=false;
      var b=framePart('n::a').from,again=framePart('n::a').from;
      say([a,b,again,built]);""")
    assert got == ["notebook", "kept copy", "kept copy",
                   ["notebook", "kept copy"]]


def test_the_images_pane_follows_an_edit():
    got = _js(["imgPaneSigOf", "imgPaneKeep"], """
      var imgPaneSig='',cur=0,drawn=0,pane={hidden:false};
      var annots=[{oid:'a',k:'cell',ref:'n::a'},{oid:'b',k:'cell',ref:'n::b'}];
      var live={};
      function $(){return pane;}
      function lockMode(a){return a.lock||'';}
      function refIsLive(r){return !!live[r];}
      function imgSurvey(){return annots.map(function(a,i){
        return {ai:i,a:a,fi:null,kind:'figure',ref:a.ref,from:'n',pic:'ok'};});}
      function renderImgPane(){drawn++;imgPaneSig=imgPaneSigOf(imgSurvey());}
      var log=[];
      function step(fn){fn();imgPaneKeep();log.push(drawn);}
      step(function(){});                          /* the list as opened */
      step(function(){});                          /* nothing changed */
      step(function(){annots.shift();});           /* a figure deleted */
      step(function(){annots[0].lock='pos';});     /* the other one locked */
      step(function(){live['n::b']=1;});           /* made a live link */
      step(function(){annots[0].x=9;});            /* only moved */
      step(function(){pane.hidden=true;annots.pop();});
      say(log);""")
    assert got == [1, 1, 2, 3, 4, 4, 4]
    # every edit of the person's own reaches it
    assert ("if(!quiet&&typeof imgPaneKeep==='function') imgPaneKeep();"
            in lift_fn(assets.deck_js(), "markDirty"))


def test_a_figure_placed_from_an_older_copy_says_so():
    got = _js(["figPlacedOld"], """
      var state='stale',live=false,said=[];
      function refIsLive(){return live;}
      function provOf(a){return a;}
      function provState(){return state;}
      function toastUndo(m,label){said.push([m,label]);}
      var a={k:'cell',ref:'n::a'},r=[figPlacedOld(a)];
      state='fresh';r.push(figPlacedOld(a));
      state='stale';live=true;r.push(figPlacedOld(a));
      live=false;r.push(figPlacedOld({k:'text'}),figPlacedOld(null));
      say([r,said]);""")
    assert got[0] == [True, False, False, False, False]
    assert got[1] == [["This figure is the copy kept before its notebook "
                       "was run again", "Use the new version"]]
    # every way to put one on a slide asks: the pick, the strip's click and
    # a paste
    deck = assets.deck_js()
    assert "figPlacedOld(placed);" in lift_fn(deck, "endPick")
    assert "figPlacedOld(target);" in deck
    assert "figPlacedOld(a)" in lift_fn(deck, "pasteCellClip")


def test_an_update_names_the_other_files_that_show_the_figure():
    got = _js(["figAlsoIn", "figAlsoSays"], store_js() + """
      function deck(n,ref,live){
        var d={name:n,slides:[{annots:[{k:'cell',ref:ref}]}]};
        if(live) d.live=live;
        return d;}
      var drafts={
        'Talk one':JSON.stringify(deck('Talk one','n::a')),
        'Talk two':JSON.stringify(deck('Talk two','n::ab')),
        /* the figure there is a live link, and a link of another figure */
        'Linked':JSON.stringify(deck('Linked','n::a',{'n::a':1})),
        'Both':JSON.stringify(deck('Both','n::a',{'n::z':1})),
        'Open':JSON.stringify(deck('Open','n::a'))};
      pres=deck('Open','n::a');projectPres=[deck('Talk one','n::a'),
        deck('Saved','n::a'),deck('Other','n::z'),
        /* another version of the cell, and a live link of it */
        deck('Older','n::a~v0k3x9qz'),deck('Follows','n::a',{'n::a':1})];
      function draftNames(){return Object.keys(drafts);}
      function draftGet(n){return drafts[n];}
      function loadDraft(n){return JSON.parse(drafts[n]);}
      ['n::a','n::a~v0k3x9qz'].forEach(function(r,i){
        embPut(r,{html:'<i>'+i+'</i>'});});
      var linked=deck('Open','n::a',{'n::a':1});
      say([figAlsoIn(['n::a']),figAlsoIn(['n::q']),
        figAlsoIn(['n::a~v0k3x9qz']),
        withDeck(linked,function(){return figAlsoIn(['n::a']);}),
        figAlsoSays([],1),figAlsoSays(['A'],1),figAlsoSays(['A','B'],2),
        figAlsoSays(['A','B','C','D','E'],1)]);""")
    assert got[:2] == [["Talk one", "Both", "Saved"], []]
    # one that keeps an older version of the cell keeps it, and a live link
    # is its own file's: neither changes with the other
    assert got[2] == ["Older"] and got[3] == []
    got = got[2:]
    assert got[2] == ""
    assert got[3] == (" \u201cA\u201d shows this figure too and changes "
                      "with the new version.")
    assert got[4] == (" \u201cA\u201d and \u201cB\u201d show these figures "
                      "too and change with the new versions.")
    assert got[5] == (" \u201cA\u201d, \u201cB\u201d, \u201cC\u201d and 2 "
                      "more show this figure too and change with the new "
                      "version.")


# -- code boxes ----------------------------------------------------------

PRINTED = [
    "plain\nlines\n",
    "step 0\rstep 1\rstep 2\r\n",
    "100%|####| 5/5\r 20%|#   | 1/5\ndone\n",
    "\x1b[31mred\x1b[0m word\n",
    "abc\b\bX\n",
    "\bstart\n",
    "long line\r\x1b[Kshort\n",
    "one\r\ntwo\r\n",
    "\x1b]8;;https://example.org\x07link\x1b]8;;\x07\n",
    "50%\x1b[2K\r100%\n",
]


def test_printed_text_is_kept_as_the_notebook_reader_keeps_it():
    got = _js(["cbPrinted"],
              f"say({json.dumps(PRINTED)}.map(cbPrinted));")
    assert got == [_printed(t) for t in PRINTED]
    assert got[1] == "step 2\n"
    # every run's answer goes through it, whatever its language
    assert ("out:cbPrinted((J.note?J.note+'\\n':'')+String(m.out||''))"
            in assets.deck_js())


#: a runner that keeps what it is sent; `answer` is the run ending
RUNNER = """
  var CB_RUNS={python:'Python',javascript:'JavaScript'},CB_LOAD_LIMIT=1e6;
  var CB_RUN_LIMIT=1e6,cbRunSerial=0,cbRunners={},pres={cbDir:null};
  var removed=0,sent=[],timers=0,realSet=setTimeout;
  setTimeout=function(f,ms){if(ms>=1e6){timers++;return 0;}
    return realSet(f,ms);};
  function cbBig(l){return l!=='javascript';}
  function cbPyMods(){return [];}
  function cbDataSaveOn(){return false;}
  var window={removeEventListener:function(){}};
  function cbRunnerFor(l){
    return cbRunners[l]||(cbRunners[l]={lang:l,jobs:{},line:{},warm:true,
      frame:{remove:function(){removed++;}}});}
  function cbPost(R,m){sent.push(m.type||m.src);}
  function answer(R,id,out){
    var J=R.jobs[id];delete R.jobs[id];J.resolve({ok:true,out:out});}
  function rest(){return new Promise(function(r){realSet(r,5);});}
"""


def test_a_run_is_sent_when_the_one_before_it_is_answered():
    got = _js(["cbRunCode", "cbRunnerStop"], RUNNER + """
      (async function(){
        var said=[],log=[];
        var a=cbRunCode('python','A',null,'deck:t'),
          b=cbRunCode('python','B',null,'deck:t',function(t){said.push(t);});
        await rest();
        log.push(sent.slice(),timers,said.slice());
        answer(cbRunners.python,a.id,'a');
        await rest();
        log.push(sent.slice(),timers,said.slice());
        say(log);
      })();""")
    # the second one's time to start is not counted while it waits
    assert got == [["A"], 1, ["Waiting its turn\u2026"],
                   ["A", "B"], 2, ["Waiting its turn\u2026", ""]]


def test_stopping_a_run_that_waits_leaves_the_one_that_runs():
    got = _js(["cbRunCode", "cbRunnerStop"], RUNNER + """
      (async function(){
        var out={};
        function keep(n,j){j.done.then(function(r){out[n]=[r.ok,r.out];});}
        var a=cbRunCode('python','A',null,'deck:t'),
          b=cbRunCode('python','B',null,'deck:t'),
          c=cbRunCode('python','C',null,'deck:t');
        keep('a',a);keep('b',b);keep('c',c);
        await rest();
        cbRunnerStop(cbRunners.python,b.id,'Stopped.');
        await rest();
        var first=[Object.assign({},out),removed];
        answer(cbRunners.python,a.id,'a');
        await rest();
        first.push(sent.slice());
        /* the one that runs now ends the runner, as before */
        cbRunnerStop(cbRunners.python,c.id,'Stopped.');
        await rest();
        say(first.concat([out,removed]));
      })();""")
    assert got[:3] == [{"b": [False, "Stopped."]}, 0, ["A", "C"]]
    assert got[3]["a"] == [True, "a"]
    assert got[3]["c"][1].startswith("Stopped. Python")
    assert got[4] == 1


def test_javascript_has_a_line_for_each_presentation():
    got = _js(["cbRunCode", "cbRunnerStop"], RUNNER + """
      (async function(){
        cbRunCode('javascript','A',null,'deck:one');
        cbRunCode('javascript','B',null,'deck:two');
        cbRunCode('javascript','C',null,'deck:one');
        cbRunCode('javascript','D',null,'');
        cbRunCode('javascript','E',null,'');
        await rest();
        say(sent);
      })();""")
    assert got == ["A", "B", "D", "E"]


def test_restart_answers_the_javascript_it_ends():
    got = _js(["cbRunCode", "cbRunnerStop", "cbRestart"], RUNNER + """
      function cbNs(){return 'deck:t';}
      (async function(){
        var out={};
        function keep(n,j){j.done.then(function(r){out[n]=r.out;});}
        keep('a',cbRunCode('javascript','A',null,'deck:t'));
        keep('b',cbRunCode('javascript','B',null,'deck:t'));
        keep('c',cbRunCode('javascript','C',null,'deck:other'));
        await rest();
        cbRestart();
        await rest();
        say([out,sent]);
      })();""")
    assert got == [{"a": "Stopped by Restart."}, ["A", "C", "reset", "B"]]


# -- the local app -------------------------------------------------------

def test_a_page_whose_app_is_gone_says_so():
    got = _js(["api"], """
      var APP={token:'k'},reply=null;
      function fetch(){return reply();}
      function sends(status,body){return function(){
        return Promise.resolve({ok:status===200,status:status,
          json:function(){return Promise.resolve(body);}});};}
      function ask(r){reply=r;return api('/api/open',{path:'a'}).then(
        function(j){return ['ok',j];},
        function(e){return [e.message,e.status||0];});}
      (async function(){
        say([await ask(sends(200,{html:'x'})),
          await ask(sends(403,{error:'bad token'})),
          await ask(sends(403,{error:'Wrong host key'})),
          await ask(sends(404,{error:'a.ipynb not found'})),
          await ask(function(){
            return Promise.reject(new TypeError('Failed to fetch'));})]);
      })();""", assets.app_js())
    assert got == [
        ["ok", {"html": "x"}],
        # the status stays on the error: a save reads it
        ["Junoview was started again. Carry on in the window it opened.",
         403],
        ["Wrong host key", 403],
        ["a.ipynb not found", 404],
        ["Junoview is not running. Start it again.", 0]]


def test_a_long_path_wraps_inside_the_open_dialog():
    css = assets.load("css/app.css")
    rule = css[css.index(".odlg-empty{"):]
    # a path has no spaces to break at, and its end is the file's name
    assert "overflow-wrap:anywhere;" in rule[:rule.index("}")]
