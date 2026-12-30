"""History names every change between two versions of a file.

What is different is listed by name: a box, the speaker notes, the page, a
setting of the file. A key of the format with no name would leave a version
that changed only that reading "no difference", so a key the format gains
needs one, or a reason here why not. These run the comparison itself.
"""

from __future__ import annotations

import json

from helpers_js import history_js, run_json
from junoview.notebook.deck_schema import DECK_KEYS, SLIDE_KEYS

#: The keys of a file that have no word of their own, and why not.
FILE_OTHERWISE = {
    "name": "what it is called", "kind": "what it is",
    "folder": "where it is filed", "group": "what it opens beside",
    "slides": "each is compared with itself",
    "cards": "a notes page is read note by note",
    "flow": "a logbook's words are read as words",
    "flows": "a logbook's words are read as words",
    "page": "the paper has words of its own",
    "lbm": "the paper has words of its own",
    "lbsp": "the paper has words of its own",
    "pageBg": "read as the theme's page colour",
    "emb": "what its boxes show", "media": "what its boxes play",
    "bibg": "copies of sources kept for every file",
    "col": "what it last took from its collection",
    "items": "a collection keeps no versions",
    "layout": "a collection keeps no versions",
    "play": "a collection keeps no versions",
    "nb": "a saved view keeps none", "style": "a saved view keeps none",
    "view": "a saved view keeps none", "filters": "a saved view keeps none",
}
#: ...and of a slide: what it is and where it came from, its boxes, and what
#: is said another way (hidden, the size of the page).
SLIDE_OTHERWISE = {"annots", "hide", "page", "sid", "lk", "ci", "cs", "cp",
                   "bibAuto"}

STUBS = """
function presKind(p){return p.kind||'';}
function pageById(v){return {label:v,mm:[1,1]};}
function secName(k){return k;}
function slideNoOf(p,i){return i+1;}
function slideTitle(s){return s.name||'';}
function jnName(n){return n.title||'';}
function chRole(a){return a.k;}
function chVal(k,v){return v;}
function chText(a){return a.text||'';}
function deckDiff(a,b){return {rows:a.slides.map(function(s,i){
  return {st:'changed',a:s,b:b.slides[i],ai:i,bi:i};})};}
function copy(o){return JSON.parse(JSON.stringify(o));}
function said(a,b){return deckChanges(a,b).map(chSentence);}
"""


def _run(script: str):
    return run_json("\n".join(
        [history_js(), STUBS, "var r={};", script,
         "console.log(JSON.stringify(r));"]))


def test_every_setting_of_a_file_is_named():
    named = sorted(set(DECK_KEYS) - set(FILE_OTHERWISE))
    got = _run(json.dumps(named) + """.forEach(function(k){
        var a={slides:[]},b={slides:[]};b[k]={x:1};
        r[k]=[said(a,b),said(b,a),said(b,copy(b))];
        b[k]={};                          /* an empty record is none */
        r[k].push(said(a,b));
      });""")
    for k in named:
        put, taken, kept, empty = got[k]
        assert len(put) == 1 and put[0].endswith(" changed"), (k, put)
        assert put == taken and kept == empty == [], (k, got[k])
    # none of the reasons is for a key that has a word after all
    assert not set(FILE_OTHERWISE) - set(DECK_KEYS)


def test_every_setting_of_a_slide_is_named():
    named = sorted(set(SLIDE_KEYS) - SLIDE_OTHERWISE)
    got = _run(json.dumps(sorted(set(SLIDE_KEYS) - {"annots"}))
               + """.forEach(function(k){
        var a={slides:[{annots:[]}]},b=copy(a);b.slides[0][k]=k==='page'?'a4p':1;
        r[k]=said(a,b);
      });""")
    for k in named:
        assert len(got[k]) == 1 and got[k][0].endswith(" changed"), (k, got[k])
    assert got["hide"] == ["slide hidden"]
    assert got["page"] == ["page size the file’s → a4p"]
    for k in ("sid", "lk", "ci", "cs", "cp", "bibAuto"):
        assert got[k] == [], k


def test_a_place_and_a_time_are_told_apart():
    """an `at` can be when something was made, which is no difference, or
    the corner a mark sits in and the click it comes with, which is one"""
    got = _run("""
      r.time=[chSig({at:1760000000000,b:1}),chSig({b:1})];
      r.corner=[chSig({at:'br'}),chSig({at:'tl'})];
      r.click=[chSig({at:2}),chSig({at:3})];
      r.none=[chSig({}),chSig([]),chSig({a:[],b:{c:''}}),chSig(null)];
      r.order=[chSig({a:1,b:2}),chSig({b:2,a:1})];
      r.kept=[chSig({_x:1,oid:'q',fold:1,sig:'z',b:0}),chSig({b:0})];""")
    assert got["time"][0] == got["time"][1]
    assert got["corner"][0] != got["corner"][1]
    assert got["click"][0] != got["click"][1]
    assert got["none"] == ["", "", "", ""]
    assert got["order"][0] == got["order"][1]
    assert got["kept"][0] == got["kept"][1] != ""


def test_a_hairs_nudge_is_a_move():
    """0.2% of the page is a press or two of an arrow key: small, but the
    whole difference between two versions when nothing else is. What has
    no word at all is still not "no difference"."""
    got = _run("""
      var a={slides:[{annots:[{oid:'1',k:'text',text:'t',x:10,y:5,w:20}]}]};
      function by(fn){var b=copy(a);fn(b.slides[0].annots[0]);
        return said(a,b);}
      r.x=by(function(o){o.x=10.2;});
      r.w=by(function(o){o.w=20.1;});
      r.wordless=by(function(o){o.x=10.001;});
      r.worded=by(function(o){o.x=10.2;o.text='other';});""")
    assert got == {"x": ["text moved"], "w": ["text resized"],
                   "wordless": ["slide changed"], "worded": ["text reworded"]}


def test_what_about_a_box_is_different_is_said():
    """each property a box can have, by the part of it that is changed:
    "changed" alone says nothing about where to look"""
    got = _run("""
      var KEYS={};
      [MG_PLACE,MG_ANIM,MG_LINK,MG_SET,MG_WORDS,MG_LOOKS].forEach(function(t){
        Object.keys(t).forEach(function(k){KEYS[k]=1;});});
      Object.keys(CMP_FINE_FIELDS).forEach(function(g){
        CMP_FINE_FIELDS[g].forEach(function(k){KEYS[k]=1;});});
      function by(k,p){
        var a={slides:[{annots:[{oid:'1',k:k,x:1,y:1,w:9,h:9}]}]},b=copy(a);
        b.slides[0].annots[0][p]=p==='x'||p==='y'||p==='w'||p==='h'?5:[1];
        return said(a,b);}
      r.bare=[];
      Object.keys(KEYS).forEach(function(p){
        var s=by('text',p);
        if(s.length!==1||s[0]==='text changed') r.bare.push([p,s]);});
      r.some=[by('text','bdc'),by('image','crop'),by('table','rows'),
        by('chart','series'),by('chart','states'),by('text','states'),
        by('code','text'),by('code','out'),by('text','out'),
        by('text','anim'),by('text','html'),by('image','alt'),
        by('text','dec'),by('arrow','x1'),by('image','flipH'),
        by('web','url'),by('image','src'),by('shape','shape'),
        by('chart','ct'),by('chart','stack'),by('text','ct')]
        .map(function(s){return s.join();});
      /* more than one thing is each said, and one thing once */
      var a={slides:[{annots:[{oid:'1',k:'text',text:'t',fillc:'red',
        html:'t',x:1,y:1}]}]},b=copy(a),o=b.slides[0].annots[0];
      o.fillc='blue';o.grad=[1];o.bdc='red';o.bw=2;o.text=o.html='u';o.hide=1;
      r.many=said(a,b);
      a={slides:[{annots:[{oid:'1',k:'table'},{oid:'2',k:'table'}]}]};
      b=copy(a);b.slides[0].annots[0].rows=[1];r.sum=[chSummary(
        deckChanges(a,b))];
      b.slides[0].annots[1].rows=[1];b.slides[0].annots[1].tsh={c:'#000'};
      r.sum.push(chSummary(deckChanges(a,b)));""")
    # the text that runs through a logbook's pages is its words, which are
    # read as words
    assert [p for p, _ in got["bare"]] == ["flow"]
    assert got["some"] == [
        "text border changed", "image crop changed", "table cells changed",
        "chart numbers changed", "chart numbers changed",
        "text animation changed", "code changed", "code result changed",
        "text animation changed", "text animation changed",
        "text formatting changed", "image alt text changed",
        "text settings changed", "arrow moved", "image flipped",
        "web address changed", "image changed", "shape changed",
        "chart type changed", "chart type changed", "text settings changed"]
    assert got["many"] == ["text fill red → blue", "text hidden",
                           "text reworded", "text border changed"]
    assert got["sum"] == ["1 cell change",
                          "2 cell changes, 1 text shadow change"]


def test_code_collapsed_and_a_folder_in_layers_are_told_apart():
    got = _run("""
      function by(x,y,k){
        var o={oid:'1',k:k||'code',text:'x'};
        return said({slides:[{annots:[Object.assign({},o,x)]}]},
          {slides:[{annots:[Object.assign({},o,y)]}]}).join();}
      r=[by({},{fold:1}),by({fold:1},{}),by({foldOut:1},{}),
        by({fold:'F'},{fold:'F',folds:[2]}),by({fold:1},{fold:'F',foldAll:1}),
        by({fold:'F'},{}),by({},{fold:'F',foldAll:1}),
        by({},{fold:'F'},'text'),chSummary([{verb:'changed',role:'code',
          field:'collapsed'}])];""")
    assert got == [
        "code collapsed", "code expanded", "code expanded", "code collapsed",
        "code folder changed", "code folder changed",
        "code collapsed,code folder changed", "text folder changed",
        "1 collapsed"]


def test_a_click_put_in_before_others_is_no_change_to_them():
    """nor is a box put under a line another end is tied to: what an object
    is on, and what it is tied to, are read as the merge reads them"""
    got = _run("""
      function timelineOf(s){
        var by={};
        s.annots.forEach(function(a,i){if(a.anim)
          (by[a.anim.order]=by[a.anim.order]||[]).push({i:i,k:'in'});});
        return Object.keys(by).sort().map(function(k){return by[k];});}
      var a={slides:[{annots:[
        {oid:'1',k:'text',text:'a',anim:{order:0,type:'fade'}},
        {oid:'2',k:'text',text:'b',anim:{order:1,type:'fade'}},
        {oid:'3',k:'arrow',c1:{i:0,end:'r'},c2:{i:1,end:'l'}}]}]};
      function by(fn){var b=copy(a);fn(b.slides[0].annots);return said(a,b);}
      r.none=by(function(){});
      r.before=by(function(l){
        l[0].anim.order=1;l[1].anim.order=2;l[2].c1.i=1;l[2].c2.i=2;
        l.unshift({oid:'9',k:'image',anim:{order:0,type:'fade'}});});
      r.swapped=by(function(l){l[0].anim.order=1;l[1].anim.order=0;});
      r.tied=by(function(l){l[2].c2.i=0;});
      r.how=by(function(l){l[1].anim.type='wipe';});""")
    assert got == {
        "none": [], "before": ["image added"],
        "swapped": ["text animation changed", "text animation changed"],
        "tied": ["arrow moved"], "how": ["text animation changed"]}


def test_a_notes_page_is_read_note_by_note():
    got = _run("""
      var a={kind:'notes',slides:[],labels:['x'],cards:[
        {id:'1',title:'One',text:'words',at:5},{id:'2',title:'Two',text:'w'},
        {id:'3',title:'Three',text:'w'},{id:'4',title:'Binned',bin:9}]};
      function by(fn){var b=copy(a);fn(b.cards,b);
        return deckChanges(a,b).map(function(c){
          return (c.name?c.name+': ':'')+chSentence(c);});}
      r.none=by(function(c){c[0].at=1760000000000;});
      r.words=by(function(c){c[0].text='other';});
      r.pin=by(function(c){c[1].pin=1;});
      r.both=by(function(c){c[1].pin=1;c[1].color='amber';});
      r.arch=by(function(c){c[2].arch=1;});
      r.binned=by(function(c){c[2].bin=8;});
      r.back=by(function(c){delete c[3].bin;});
      r.made=by(function(c){c.push({id:'5',title:'Five'});});
      r.order=by(function(c){c.reverse();});
      r.labels=by(function(c,d){d.labels=['y'];});
      var b=copy(a);b.cards[0].pin=1;b.cards[1].color='x';b.cards[2].text='q';
      r.sum=chSummary(deckChanges(a,b));""")
    assert got == {
        "none": [], "words": ["One: note reworded"],
        "pin": ["Two: note pin changed"],
        "both": ["Two: note colour changed", "Two: note pin changed"],
        "arch": ["Three: note archived"], "binned": ["Three: note removed"],
        "back": ["Binned: note added"], "made": ["Five: note added"],
        "order": ["order of the notes changed"], "labels": ["labels changed"],
        "sum": "2 changed, 1 reworded"}


def test_a_count_of_changes_reads_as_words():
    """One is said in the singular, where the word has one."""
    got = _run("""
    function sum(list){return chSummary(list.map(function(f){
      return {role:'box',verb:'changed',field:f};}));}
    r=[sum(['address']),sum(['address','address']),
      sum(['settings','text effects','corrections','colours']),
      sum(['settings','settings','spacing and lists','columns'])];""")
    assert got == [
        "1 address change", "2 address changes",
        "1 setting change, 1 text effect change, 1 correction change, "
        "1 colour change",
        "2 setting changes, 1 spacing and lists change, 1 column change"]


def test_the_page_of_a_logbook_and_a_board_are_called_that():
    got = _run("""
      ['','logbook','starboard'].forEach(function(k){
        var a={kind:k,slides:[{annots:[],hide:1}]},b=copy(a);
        delete b.slides[0].hide;
        r[k||'deck']=said(a,b);});""")
    assert got == {"deck": ["slide shown"], "logbook": ["page shown"],
                   "starboard": ["board shown"]}
