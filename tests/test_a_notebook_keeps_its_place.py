"""What a press on a notebook's page leaves where it was: the browser's Back
after a jump, the match Find starts at, the figure that is enlarged, the
notebook that stays in front, and the rows of Home.

The real functions, lifted out of app.js and the deck and run over small
stand-ins. The same presses are made in a browser in
test_a_notebook_keeps_its_place_in_a_browser.py.
"""

from __future__ import annotations

from junoview import assets
from test_gestures_do_only_what_shows import _deck, _run


def _app() -> str:
    return assets.app_js()


# --------------------------------------------------- Back after a jump


_HISTORY = """
var JUMP_RUN=3000,jumpT=-1e9,clock=0;
Date.now=function(){return clock;};
var window={scrollY:0};window.top=window;
var presenting=false,document={body:{classList:{
  contains:function(){return presenting;}}}};
var inside={contains:function(t){return !t.far;}};
var APP={active:'nb1',shells:{nb1:{el:inside}}};
function readingAt(){return {anchor:'c'+window.scrollY};}
/* the entries of the session's history, the last one current */
var H=[null];
var history={get state(){return H[H.length-1];},
  replaceState:function(s){H[H.length-1]=s;},
  pushState:function(s){H.push(s);}};
function jump(id,after,y){
  clock+=after;window.scrollY=y;jumpFrom({id:id});}
"""


def test_a_jump_leaves_an_entry_to_come_back_to():
    got = _run(_app(), ["jumpFrom"], _HISTORY, """
jump('card-a',10000,2600);
console.log(JSON.stringify(H));
""")
    assert got == [{"jump": "nb1", "at": {"anchor": "c2600"}, "y": 2600},
                   {"jump": "nb1", "to": "card-a"}]


def test_a_run_of_jumps_is_one_step_back():
    """Three headings tried in the outline, one after another: Back goes to
    what was being read, not to the heading before."""
    got = _run(_app(), ["jumpFrom"], _HISTORY, """
jump('a',9000,2600);jump('b',900,100);jump('c',900,200);
var run=H.slice();
/* ...and one a while later is a step of its own */
jump('d',5000,300);
console.log(JSON.stringify([run.map(function(s){return s.to||s.y;}),
  H.map(function(s){return s.to||s.y;})]));
""")
    assert got == [[2600, "c"], [2600, 300, "d"]]


def test_a_cell_stands_in_its_own_section_and_the_shallower_ones_over_it():
    """What a press that goes to a cell unfolds: a fold takes the deeper
    sections after it along, up to the next as shallow as itself."""
    got = _run(_app(), ["secsOver"], """
var secs=[],levels=[1,2,2,3,3,2,3];
levels.forEach(function(l,i){secs.push({n:i,dataset:{level:String(l)},
  previousElementSibling:secs[i-1]||null,
  classList:{contains:function(){return true;}},
  closest:function(){return secs[i];}});});
function card(i){return {closest:function(){return secs[i];}};}
function n(c){return secsOver(c).map(function(s){return s.n;});}
""", """
console.log(JSON.stringify([n(card(4)),n(card(6)),n(card(0)),
  n(secs[4]),n({closest:function(){return null;}})]));
""")
    assert got == [[4, 2, 0], [6, 5, 0], [0], [2, 0], []]


def test_a_jump_elsewhere_leaves_the_history_alone():
    """In a page inside another one, in a show, or to a card of another
    notebook there is nothing here to come back to."""
    got = _run(_app(), ["jumpFrom"], _HISTORY, """
function kept(){return H.length===1&&H[0]===null;}
var o=[];
clock=10000;jumpFrom(null);o.push(kept());
jumpFrom({id:'x',far:true});o.push(kept());
presenting=true;jumpFrom({id:'x'});o.push(kept());presenting=false;
window.top={};jumpFrom({id:'x'});o.push(kept());
console.log(JSON.stringify(o));
""")
    assert got == [True, True, True, True]


# --------------------------------------------------- where Find starts


_CARDS = """
var Node={DOCUMENT_POSITION_FOLLOWING:4};
function findBandTop(){return 100;}
/* cards down a page, with matches at y in them */
var cards=[],findRoot={},hits=[];
function Card(n,top,h){this.n=n;this.r={top:top,bottom:top+h,height:h};}
Card.prototype.getBoundingClientRect=function(){return this.r;};
Card.prototype.contains=function(m){return m.card===this;};
Card.prototype.compareDocumentPosition=function(m){
  return m.card.n>this.n?4:0;};
function Hit(card,y,unseen){this.card=card;this.y=y;this.unseen=unseen;}
Hit.prototype.getClientRects=function(){return this.unseen?[]:[1];};
Hit.prototype.getBoundingClientRect=function(){return {top:this.y};};
function $$(){return cards;}
"""


def test_find_starts_at_what_is_on_screen():
    """The first match at or under the header; one higher up in the same
    cell is not it, and with none further down the first of all is."""
    got = _run(_app(), ["findHere"], _CARDS, """
var a=new Card(0,-900,500),b=new Card(1,-200,600),c=new Card(2,420,300);
cards=[a,b,c];
var ha=new Hit(a,-700),b1=new Hit(b,-50),b2=new Hit(b,250),hc=new Hit(c,500);
console.log(JSON.stringify([findHere([ha,b1,b2,hc]),findHere([ha,b1,hc]),
  findHere([ha,b1]),findHere([ha,new Hit(b,0,true),hc])]));
""")
    assert got == [2, 2, 0, 1]


def test_find_takes_the_words_that_are_highlighted():
    """Only words of the page, on one line, and not a whole passage."""
    got = _run(_app(), ["findPicked"], """
var words='',where=true;
function El(){this.nodeType=1;}
El.prototype.closest=function(){return where?this:null;};
function getSelection(){
  return {rangeCount:1,isCollapsed:!words,toString:function(){return words;},
    getRangeAt:function(){return {commonAncestorContainer:new El()};}};}
var window={getSelection:getSelection};
function picked(t,out){words=t;where=!out;return findPicked();}
""", """
console.log(JSON.stringify([picked(' sea level '),picked('a'),
  picked('one\\ntwo'),picked('sea level',true),
  picked(new Array(90).join('x')),picked('')]));
""")
    assert got == ["sea level", "", "", "", "", ""]


def test_the_place_is_kept_over_filters_until_the_reader_moves():
    """Pressing a filter and pressing it again comes back to the cell that
    was being read: a scroll, a key that moves and a press on the page let
    go of it; the filters' own presses do not."""
    got = _run(_app(), ["viewMoved"], """
var viewAt=null;
function on(sel){return {closest:function(q){
  return q.indexOf(sel)>=0?this:null;}};}
function kept(e){viewAt={};viewMoved(e);return !!viewAt;}
""", """
console.log(JSON.stringify([
  kept({type:'wheel'}),
  kept({type:'keydown',key:'PageDown'}),kept({type:'keydown',key:' '}),
  kept({type:'pointerdown',target:on('#page')}),
  kept({type:'pointerdown',target:on('.ckfilter-menu')}),
  kept({type:'pointerdown',target:on('.rail')})]));
""")
    assert got == [False, False, True, False, True, True]


# ------------------------------------------------ the enlarged figure


def test_the_figures_an_enlarged_one_steps_through():
    """Those the page shows, in its order, a card's numbered ones each by
    itself; the one that was opened always, and nothing past either end."""
    got = _run(_app(), ["fmFigures", "fmStep"], """
function Fig(n,o){this.n=n;this.o=o||{};}
Fig.prototype.closest=function(s){
  var f=this;
  if(s==='.nbshell') return shell;
  return {getClientRects:function(){return f.o.away?[]:[1];}};};
Fig.prototype.matches=function(){return !!this.o.off;};
var shell={},figs=[new Fig(1),new Fig(2,{away:1}),new Fig(3,{pages:2}),
  new Fig(4,{off:1}),new Fig(5)];
function $$(s,el){
  if(s==='.cb-fig') return figs;
  var o=[];for(var i=0;i<(el.o.pages||0);i++) o.push('p'+(i+1));
  return o;}
var document=null,fmList=[],fmAt=0,drawn=[];
function fmDraw(f,p){drawn.push(f.n+(p||''));}
""", """
function say(l){return l.map(function(x){return x[0].n+(x[1]||'');});}
var o=[say(fmFigures(figs[0])),say(fmFigures(figs[3]))];
fmList=fmFigures(figs[0]);
fmStep(-1);fmStep(1);fmStep(1);fmStep(1);fmStep(1);fmStep(-1);
o.push(drawn,fmAt);
console.log(JSON.stringify(o));
""")
    assert got[0] == ["1", "3p1", "3p2", "5"]
    assert got[1] == ["1", "3p1", "3p2", "4", "5"]
    assert got[2] == ["3p1", "3p2", "5", "3p2"] and got[3] == 2


# --------------------------------------------------------- Home's rows


# ----------------------------------- which notebook is in front


_OPENING = """
var openWas={},openN=0,frontN=0,atHome=false,inDeck=false;
var APP={active:'a',shells:{a:{},b:{}}},styView=null;
var document={body:{classList:{contains:function(c){
  return c==='slide-editing'&&inDeck;}}}};
function $(){return null;}
function activate(s){APP.active=s;}
/* `x` has come from the server: where does it go? */
function came(x){
  APP.shells[x]={};
  var late=openMovedOn(x,x);
  if(!late){activate(x);openFront(x);}
  openCame(x);
  return late?'behind '+APP.active:'in front';
}
function start(){openWas={};openN=frontN=0;APP.active='a';
  atHome=inDeck=false;}
"""
_OPENS = ["openInDeck", "openFrom", "openAgain", "openCame", "openMovedOn",
          "openFront", "tabGo"]


def test_the_notebook_asked_for_last_is_the_one_in_front():
    got = _run(_app(), _OPENS, _OPENING, """
var r=[];
/* one after the other, and the first comes last */
openFrom('x');openFrom('y');r.push(came('y'),came('x'));
/* ...or first: each is shown as it comes */
start();openFrom('x');openFrom('y');r.push(came('x'),came('y'));
/* a tab pressed meanwhile stays */
start();openFrom('x');tabGo('b');r.push(came('x'));
/* the same one pressed again, after that tab: it is wanted after all */
start();openFrom('x');tabGo('b');openAgain('x');r.push(came('x'));
/* a sleeping tab being read again, and the reader gone on */
start();tabGo('x');openFrom('x','',true);tabGo('b');r.push(came('x'));
/* ...and waiting for it */
start();tabGo('x');openFrom('x','',true);r.push(came('x'));
/* one opened behind asks for nothing, and holds nothing back */
start();openFrom('x');openFrom('y','',false,true);r.push(came('x'));
/* on Home it is what was waited for */
start();openFrom('x');tabGo('b');atHome=true;r.push(came('x'));
/* a file opened meanwhile is not covered */
start();openFrom('x');inDeck=true;r.push(came('x'));
console.log(JSON.stringify(r));
""")
    assert got == ["in front", "behind y", "in front", "in front",
                   "behind b", "in front", "behind b", "in front",
                   "in front", "in front", "behind a"]


def test_the_folder_asked_for_last_is_the_one_listed():
    """A folder on a slow drive, and another one pressed before it came."""
    got = _run(_app(), ["listDir"], """
var dlgDir='',wait={},dlgPath={},up={dataset:{}},listAsk=0;
var dlgList={said:[],appendChild:function(d){this.said.push(d.textContent);}};
var document={createElement:function(){return {};}};
function $(){return up;}
function api(u){return new Promise(function(ok,no){
  wait[decodeURIComponent(u.split('dir=')[1])]={ok:ok,no:no};});}
function folder(d){return {dir:d,parent:'/',dirs:[],notebooks:[]};}
async function turn(){for(var i=0;i<9;i++) await Promise.resolve();}
""", """
(async function(){
  var r=[];
  listDir('/slow');listDir('/quick');
  wait['/quick'].ok(folder('/quick'));await turn();r.push(dlgDir);
  wait['/slow'].ok(folder('/slow'));await turn();r.push(dlgDir);
  listDir('/gone');listDir('/quick');
  wait['/quick'].ok(folder('/quick'));await turn();
  wait['/gone'].no(new Error('no such folder'));await turn();
  r.push(dlgPath.textContent,dlgList.said.length);
  console.log(JSON.stringify(r));
})();
""")
    assert got == ["/quick", "/quick", "/quick", 0]


def test_the_rest_of_a_double_click_stays_off_the_file_it_opened():
    """A row opens at the first click; the second of a double-click lands on
    the file that came up, where it would select or type."""
    got = _run(_app(), ["homeOpened"], """
var on={},later=null;
var window={addEventListener:function(t,f){on[t]=f;},
  removeEventListener:function(t){delete on[t];}};
function setTimeout(f){later=f;}
function sent(t,n){
  var stopped=false;
  if(on[t]) on[t]({detail:n,preventDefault:function(){},
    stopImmediatePropagation:function(){stopped=true;}});
  return stopped;}
""", """
homeOpened({detail:1});
var o=[sent('mousedown',2),sent('click',2),sent('dblclick',2),
  sent('click',1)];
later();o.push(Object.keys(on).length);
/* opened by Enter, which is no click, there is no second one to come */
homeOpened({detail:0});o.push(Object.keys(on).length);
console.log(JSON.stringify(o));
""")
    assert got == [True, True, True, False, 0, 0]


_RECENT = """
var PRESENT_RECENT_KEY='k',kept={k:JSON.stringify(['C','B','A'])};
function lsGet(k){return kept[k];}
function lsSet(k,v){kept[k]=v;}
function list(){return JSON.parse(kept.k);}
"""


def test_a_file_taken_off_homes_list_goes_back_where_it_was():
    got = _run(_deck(), ["dropRecentPresentation"], _RECENT, """
var back=dropRecentPresentation('B'),o=[list()];
back();o.push(list());
/* asked for twice, or opened again in between, it is there once */
back();o.push(list());
back=dropRecentPresentation('A');kept.k=JSON.stringify(['A','C','B']);
back();o.push(list());
/* one that was not in the list is not put there */
dropRecentPresentation('Z')();o.push(list());
console.log(JSON.stringify(o));
""")
    assert got == [["C", "A"], ["C", "B", "A"], ["C", "B", "A"],
                   ["A", "C", "B"], ["A", "C", "B"]]


def test_a_notebook_taken_off_the_list_goes_back_where_it_was():
    got = _run(_app(), ["recentDrop", "recentPut"], "", """
console.log(JSON.stringify([recentPut(['a','b','c'],'b'),
  recentPut(['a','c'],'b',1),recentPut(['b','c'],'a',0),
  recentPut(['a'],'z',5),recentPut(null,'a',0),
  recentPut(['b','a','c'],'b',2)]));
""")
    assert got == [["a", "c"], ["a", "b", "c"], ["a", "b", "c"], ["a", "z"],
                   ["a"], ["a", "c", "b"]]


def test_the_server_puts_it_back_at_its_place(tmp_path):
    from junoview.server.state import _AppState
    state = _AppState(tmp_path)
    for name in ("c", "b", "a"):
        state.note_open(name)
    state.note_unrecent("b")
    assert state.recent == ["a", "c"]
    state.note_recent_again("b", 1)
    assert state.recent == ["a", "b", "c"]
    # written down with the rest, and never there twice
    state.note_recent_again("b", 0)
    assert _AppState(tmp_path).recent == ["b", "a", "c"]


def test_a_copy_of_a_projects_file_is_made_in_the_project():
    """Only a file the project owns: one that is only linked there is copied
    as any other file is."""
    got = _run(_deck(), ["fileOwnProject", "fileDuplicate"], """
var P={Climate:{members:[{deck:'Talk',own:1},{deck:'Linked'}]}};
function folderOf(n){return Object.keys(P).filter(function(b){
  return P[b].members.some(function(m){return m.deck===n;});});}
function binderRec(b){return P[b];}
function projDupDeck(b,n){return b+'/'+n+' copy';}
function duplicatePresentation(n){return n+' copy';}
""", """
console.log(JSON.stringify(['Talk','Linked','Alone'].map(fileDuplicate)));
""")
    assert got == ["Climate/Talk copy", "Linked copy", "Alone copy"]
