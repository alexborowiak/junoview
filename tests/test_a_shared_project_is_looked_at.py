"""A project somebody shared opens to look at, and is nobody's file yet.

``#/learn/<project>`` on the site and ``#/open/<address>`` of a project's
file open the project's show (57z2) from memory (57z3-project-visit.js). The
names of what is visited end in a mark nothing else has, and every door to a
store asks for it, so none of it is written among the reader's own files.
Copy to my files does that.

The functions are called here. test_a_shared_project_in_a_browser.py follows
the links.
"""

from __future__ import annotations

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets

pytestmark = pytest.mark.quick

DECK = assets.deck_js()
APP = assets.app_js()

MARK = "\u2060\u2060"
NAMES = ("visitMark", "visitHas", "visitIs", "visitPlain", "visitOn")


def _run(names, script):
    return run_json("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                    "var visitSt=null,visitTaking=false,pres=null;\n"
                    + "\n".join(lift_fn(DECK, n) for n in NAMES + names)
                    + "\n" + script)


# ---- its names -----------------------------------------------------------

def test_a_visited_name_is_never_a_name_of_the_readers():
    got = _run(("visitNames", "binderShort"), """
      var to=visitNames('Reef',['Reef - Talk','Notes','Reef']);
      console.log(JSON.stringify({to:to,
        is:[visitIs(to['Reef - Talk']),visitIs('Reef - Talk'),visitIs(''),
          visitIs(null),visitHas('x:'+to.Notes+':y'),visitHas('Notes')],
        back:Object.keys(to).map(function(n){return visitPlain(to[n]);}),
        /* its tab says what it says in the project itself */
        tab:visitPlain(binderShort(to.Reef,{deck:to['Reef - Talk']}))}));""")
    assert got["to"] == {"Reef - Talk": f"Reef{MARK} - Talk{MARK}",
                         "Notes": f"Notes{MARK}", "Reef": f"Reef{MARK}"}
    assert got["is"] == [True, False, False, False, True, False]
    assert got["back"] == ["Reef - Talk", "Notes", "Reef"]
    assert got["tab"] == "Talk"


def test_its_record_names_the_visited_files_and_no_others():
    got = _run(("visitNames", "visitRec"), """
      var b={name:'Reef',kind:'binder',slides:[],at:'Reef - Talk',
          folder:'C:/reef',gone:['old'],about:'Three dives',look:'spot',
          members:[{deck:'Reef - Talk',own:1,src:'Talk',loc:'Talks'},
            {deck:'My own file'}],
          shows:[{name:'Short',runs:[{deck:'Reef - Talk'}]}]},
        was=JSON.stringify(b),
        r=visitRec(b,visitNames('Reef',['Reef - Talk']));
      console.log(JSON.stringify({r:r,same:JSON.stringify(b)===was}));""")
    r = got["r"]
    talk = f"Reef{MARK} - Talk{MARK}"
    # one it names and does not hold is marked too: a file of the reader's
    # that happens to be called so is not shown as the project's
    assert r["members"] == [{"deck": talk, "own": 1, "loc": "Talks"},
                            {"deck": f"My own file{MARK}"}]
    assert r["name"] == f"Reef{MARK}" and r["at"] == talk
    assert r["shows"][0]["runs"] == [{"deck": talk}]
    # how it looks is its own, and where it is saved is not the reader's
    assert (r["about"], r["look"]) == ("Three dives", "spot")
    assert "folder" not in r and "gone" not in r
    assert got["same"]


def test_a_visited_slide_follows_its_own_projects_note():
    got = _run(("visitNoted",), """
      var s=[{annots:[{k:'text',note:{id:'n1',p:'Reef - Survey',s:'x'}},
          {k:'text',note:{id:'n2'}},{k:'img',src:'a.png'},null]},
        {annots:[{k:'group',items:[{note:{id:'n3',p:'Kit'}}]}]}];
      visitNoted(s,function(n){return n+'!';});
      console.log(JSON.stringify(s));""")
    assert got[0]["annots"][0]["note"] == {
        "id": "n1", "p": "Reef - Survey!", "s": "x"}
    assert got[0]["annots"][1]["note"] == {"id": "n2"}
    assert got[1]["annots"][0]["items"][0]["note"]["p"] == "Kit!"


# ---- nothing of it is stored ---------------------------------------------

STORES = """
  function store(){var m={};return {m:m,
    getItem:function(k){return k in m?m[k]:null;},
    setItem:function(k,v){m[k]=String(v);},
    removeItem:function(k){delete m[k];}};}
  var localStorage=store(),sessionStorage=store(),lsFull=false;
  function lsWin(){return false;}
"""


def test_what_has_the_mark_stays_in_the_page():
    got = _run(("visitPut", "visitGot", "visitDrop", "lsGet", "lsSet",
                "lsDel", "ssGet", "ssSet"), STORES + """
      var M=visitMark(),out={};
      lsSet('last','Mine');lsSet('tabs','["Mine"]');
      visitSt={kept:{}};
      out.said=[lsSet('last','Reef'+M),lsSet('view:Reef'+M,'3')];
      ssSet('open','Reef'+M);
      /* read back as if it were stored */
      out.here=[lsGet('last'),lsGet('view:Reef'+M),ssGet('open'),
        lsGet('tabs')];
      out.kept=JSON.stringify([localStorage.m,sessionStorage.m]);
      /* deleted: the visit's own goes, and the reader's stays */
      lsDel('last');out.dropped=lsGet('last');
      lsDel('tabs');out.gone=lsGet('tabs');
      /* an ordinary value is written, visit or not */
      lsSet('view:Reef'+M,'4');lsSet('size','12');
      visitSt=null;
      out.after=[lsGet('last'),lsGet('view:Reef'+M),lsGet('size')];
      /* and with no visit on, one that has the mark is still not written */
      lsSet('last','Reef'+M);out.late=lsGet('last');
      console.log(JSON.stringify(out));""")
    assert got["said"] == [True, True]
    assert got["here"] == [f"Reef{MARK}", "3", f"Reef{MARK}", '["Mine"]']
    assert got["kept"] == '[{"last":"Mine","tabs":"[\\"Mine\\"]"},{}]'
    assert got["dropped"] == "Mine" and got["gone"] is None
    assert got["after"] == ["Mine", None, "12"]
    assert got["late"] == "Mine"


def test_a_visited_file_is_not_put_in_the_file_store():
    got = _run(("draftSet",), """
      var DRAFTS={},draftsUnsure={},draftsInLs={},draftsDbFull=false,put=[];
      function idbPut(k){put.push(k);return Promise.resolve();}
      function draftKey(n){return n;}
      function lsDel(){}
      var a=draftSet('Mine','{}'),b=draftSet('Reef'+visitMark(),'{}');
      console.log(JSON.stringify([a,b,put,Object.keys(DRAFTS).length,
        Object.keys(draftsUnsure)]));""")
    # in hand like any other, and with nothing waiting to be saved
    assert got == [True, True, ["Mine"], 2, ["Mine"]]


def test_its_figures_and_clips_are_held_by_the_visit():
    got = _run(("visitTakes", "visitHeld", "visitEmb", "visitEmbIs",
                "visitMedia"), """
      var EMBED={a:{html:'theirs'}},v=[visitEmb('a')];
      visitSt={emb:{},med:{}};visitTaking=true;
      v.push(visitEmb('a'),visitEmbIs('a'),visitMedia('m',{d:1}));
      visitTaking=false;
      v.push(visitEmb('b'));
      /* the reader's own, come to stand under the same key, is theirs */
      EMBED.a={html:'mine'};v.push(visitEmbIs('a'));
      /* a clip made while the reader's own file is in hand is theirs */
      pres={name:'Mine'};v.push(visitMedia('m2',{}));
      pres={name:'Talk'+visitMark()};v.push(visitMedia('m3',{}));
      console.log(JSON.stringify(v));""")
    assert got == [False, True, True, True, False, False, False, True]
    save = lift_fn(DECK, "embSaveSoon")
    assert "if(typeof visitEmbIs==='function'&&visitEmbIs(k)) return;" in save
    assert "visitMedia(key,rec)" in lift_fn(DECK, "mediaPut")


def test_no_list_of_the_readers_files_has_it():
    assert "!visitHeld()) add(pres.name);" in lift_fn(DECK, "libraryRows")


# ---- its address ---------------------------------------------------------

PROJECT = """
  var P='Reef'+visitMark(),T='Reef'+visitMark()+' - Talk'+visitMark(),
    N='Kit'+visitMark(),
    rec={name:P,members:[{deck:T},{deck:N}],
      files:[{id:'v_f1',path:'photos/dive.png'}],albums:[{id:'al',pics:[]}]};
  function binderRec(n){return n===P?rec:null;}
  function visits(from,ids){visitSt={nm:P,from:from,ids:ids,pf:{v_f1:'f1'}};}
"""


def test_every_tab_of_it_has_an_address_that_finds_it_again():
    got = _run(("visitPart", "visitKey"), PROJECT + """
      var keys=['d:'+T,'d:'+N,'f:v_f1','a:al','g:images','n:3:'+N],out={};
      visits({u:'https://x.org/reef.html'});
      out.parts=keys.map(visitPart);
      out.back=keys.map(function(k){return visitKey(visitPart(k))===k;});
      visits({id:'reef'},(function(){var o={};o[T]='reef-talk';return o;})());
      out.site=[visitPart('d:'+T),visitKey('reef-talk')==='d:'+T];
      out.none=[visitKey(''),visitKey('No such file'),visitKey('~f:zz')];
      console.log(JSON.stringify(out));""")
    # named as its people named it, with nothing of the visit in it
    assert got["parts"] == ["Reef - Talk", "Kit", "~f:f1", "~a:al",
                            "~g:images", "~n:3:Kit"]
    assert got["back"] == [True] * 6
    assert got["site"] == ["reef-talk", True]
    assert got["none"] == ["", "", ""]


def test_the_address_says_what_is_on_screen():
    got = _run(("visitPart", "visitWhere", "wlHash"), PROJECT + """
      var deckEl={hidden:false},projPageKey='',up=true,cur=2;
      pres={name:T};
      function $(q){return q==='#deck-folder'&&up?{}:null;}
      function binderOn(){return P;}
      function binderShort(b,m){return m.deck.split(' - ').pop();}
      function projTabWords(b,k){return {name:'dive.png'};}
      function at(){var w=visitWhere();return [w.hash,w.title];}
      var out=[];
      visits({u:"https://x.org/reef (1).html"});
      out.push(at());up=false;out.push(at());
      projPageKey='f:v_f1';out.push(at());
      projPageKey='empty';out.push(at());
      visits({id:'reef'},(function(){var o={};o[T]='reef-talk';return o;})());
      projPageKey='';out.push(at());up=true;out.push(at());
      deckEl.hidden=true;out.push(visitWhere());
      console.log(JSON.stringify(out));""")
    base = "#/open/https://x.org/reef %281%29.html"
    assert got == [
        [base, "Reef"],
        [base + "#Reef%20-%20Talk/s3", "Talk"],
        [base + "#~f%3Af1", "dive.png"],
        [base, "Reef"],
        ["#/learn/reef/reef-talk/s3", "Talk"],
        ["#/learn/reef", "Reef"],
        None]


def test_a_link_to_a_file_of_it_is_read():
    """What comes after the address of the project's file."""
    got = _run(("wlOpen", "wlAddr", "wlTyped", "wlHash"), """
      var wlTurn=0,went=[],APP={};
      function learnCover(){}
      function toast(){}function toastAway(){}function askTell(x){
        went.push(x.what);}
      function visitAt(f){return !!f.u;}
      function visitGo(part,slide){went.push([part,slide]);}
      var at='https://x.org/reef.html';
      [at,at+'#Reef%20-%20Talk',at+'#Reef%20-%20Talk/s3',at+'#~f%3Af1',
        at+'#Kit/s2',at+'#100%25 sure','nothing'].forEach(wlOpen);
      console.log(JSON.stringify(went));""")
    assert got == [
        ["", None], ["Reef - Talk", None], ["Reef - Talk", 2],
        ["~f:f1", None], ["Kit", 1], ["100% sure", None],
        "The link does not hold the address of a file"]


def test_the_editor_says_where_it_is_and_the_address_follows():
    """The address is written from deckWhere before the file's own name, so
    a visit keeps its link and a project's show is the project's."""
    got = run_json("\n".join(lift_fn(APP, n) for n in (
        "routeParse", "deckHash", "updateHash")) + """
      var routeReady=true,routeGoing=false,routeOwed=false,pendingRoute=null,
        said=[],w=null,atServers=false,atRefs=false,atHome=false,atGroup='',
        APP={order:[],shells:{},active:'',deckWhere:function(){return w;},
          deckState:function(){return {name:'Reef - Talk',slide:1};}};
      function hashComing(){return false;}
      function setHash(h){said.push(h);}
      updateHash();
      w={name:'x',hash:'#/open/https://x.org/reef.html'};updateHash();
      w={name:'My reef',files:true};updateHash();
      w={name:'My reef',files:true,page:'f:a'};updateHash();
      /* on the way to an address nothing is written, and it is owed */
      routeGoing=true;updateHash();said.push(routeOwed);
      console.log(JSON.stringify(said));""")
    assert got == ["#/pres/Reef%20-%20Talk/s2",
                   "#/open/https://x.org/reef.html",
                   "#/pres/My%20reef/files",
                   "#/pres/My%20reef/files/f%3Aa", True]


def test_following_an_address_writes_it_once():
    """Opening a project goes through several files. The entry the browser
    came to stays the one it is, and Forward still has somewhere to go."""
    got = run_json(lift_fn(APP, "routeTo") + """
      var applyingRoute=false,routeGoing=false,routeOwed=false,
        routeWaits=false,log=[],what;
      function updateHash(){
        if(routeGoing){routeOwed=true;return;}
        log.push(['write',applyingRoute]);}
      function applyHash(h){log.push(h);what();}
      what=function(){updateHash();updateHash();updateHash();};
      routeTo('#/a');
      what=function(){};routeTo('#/b');
      /* it waits for what is still loading: written when that is here */
      what=function(){updateHash();routeWaits=true;};routeTo('#/c');
      routeWaits=false;
      what=function(){throw new Error('x');};
      try{routeTo('#/d');}catch(e){log.push('threw');}
      log.push([applyingRoute,routeGoing]);
      console.log(JSON.stringify(log));""")
    assert got == ["#/a", ["write", True], "#/b", "#/c", "#/d", "threw",
                   [False, False]]


# ---- its show ------------------------------------------------------------

def test_escape_on_its_files_leaves_it_open():
    """A visit has no editor to go back to: Escape and leaving full screen
    leave the project in the window."""
    end = lift_fn(DECK, "pjShowEnd")
    assert end.index("if(visitOn()){visitStay();return;}") \
        < end.index("pjShowDrop();")


def test_ink_is_not_asked_about_in_a_visit():
    """What was drawn over somebody's slides goes with the show: there is no
    file of the reader's to keep it in."""
    got = run_json(lift_fn(DECK, "inkLeave") + """
      var inkDeck=null,lecShow=null,inkTool='',inkSvg=null,inkStore,inkCur,
        inkPast,inkFuture,on=false,asked=0,pres={slides:[]};
      function visitOn(){return on;}
      function isStarboard(){return false;}
      function askYes(){asked++;}
      function lecDecks(){return [{deck:pres,wiped:0,keep:[[{},[1,2]]]}];}
      inkStore=new Map([[1,1]]);inkLeave();var mine=asked;
      on=true;inkStore=new Map([[1,1]]);inkLeave();
      console.log(JSON.stringify([mine,asked,inkStore.size]));""")
    assert got == [1, 1, 0]


# ---- copied --------------------------------------------------------------

def test_the_copy_opens_or_it_says_why_not():
    """One of the site's. The address follows again either way."""
    got = _run(("visitCopy",), """
      var visitSt,visitHolds,mine='',full=false,out=[],
        APP={updateHash:function(){out.push('address');}};
      function visitMine(){return mine;}
      function closeDeck(){out.push('closed '+visitHolds);}
      function learnTakeProject(){
        if(full) throw new Error('no room');return 'xarray';}
      function projOpenOn(n){out.push('open '+n);}
      function deckOpenFail(n,e){return 'why: '+e.message;}
      function toast(m){out.push(m);}
      function go(){visitSt={from:{id:'xarray'}};visitCopy();
        out.push(visitHolds);return out.splice(0);}
      var r=[go()];mine='xarray (2)';r.push(go());
      mine='';full=true;r.push(go());
      console.log(JSON.stringify(r));""")
    said = "Copied to your files. Change what you like"
    assert got == [
        ["closed true", "open xarray", said, "address", False],
        ["closed true", "open xarray (2)", "address", False],
        ["closed true", "why: no room", "address", False]]


# ---- shared from here ----------------------------------------------------

def test_the_copy_online_is_told_from_the_project():
    """File > Share a link reads what is at the address: the project as it is
    now, an older state of it, or something else."""
    got = run_json("\n".join(lift_fn(DECK, n) for n in ("wlSameProject",))
                   + """
      var mine=[{name:'A',n:1},{name:'B',n:2},{name:'P',kind:'binder',sig:7}];
      function binderFileList(){return Promise.resolve(mine.slice());}
      function binderSig(b){return b.sig;}
      function sameDeck(a,b){return a.n===b.n;}
      function normPres(p){return p;}
      function f(list){return {deck:list[list.length-1],list:list};}
      var P=mine[2],A=mine[0],B=mine[1];
      Promise.all([f([A,B,P]),f([B,A,P]),f([A,P]),f([A,B,A,P]),
        f([A,{name:'B',n:3},P]),f([A,{name:'C',n:2},P]),
        f([A,B,{name:'P',kind:'binder',sig:8}])].map(function(x){
          return wlSameProject('P',x);})).then(function(r){
        mine=[];
        return wlSameProject('P',f([P])).then(function(no){
          console.log(JSON.stringify(r.concat(no)));});});""")
    assert got == [True, True, False, False, False, False, False, False]


def test_a_project_is_shared_from_its_own_page():
    html = assets.deck_html()
    row = html[html.index('id="mi-weblink"') - 60:][:140]
    # File control hides the rows of the file loaded under it (.dc-mfile)
    assert 'class="dc-mi" id="mi-weblink"' in row
    assert 'id="pr-weblink"' in html
    share = lift_fn(DECK, "wlShare")
    assert "projUp()?projOn():''" in share
    assert "liveNoCopy(m.deck)" in share
    assert "binderDownload(bn)" in share


def test_the_projects_file_and_what_is_compared_are_one_list():
    """binderFileText writes what binderFileList says."""
    got = run_json(lift_fn(DECK, "binderFileText") + """
      var list=[{name:'A'},{name:'P',kind:'binder'}],loaded=[];
      function binderFileList(nm){return Promise.resolve(nm==='P'?list:[]);}
      function hfLoad(n){loaded.push(n);return Promise.resolve();}
      function junoviewFileHtml(l){return l.map(function(p){
        return p.name;}).join('+');}
      Promise.all([binderFileText('P'),binderFileText('none')]).then(
        function(r){console.log(JSON.stringify([r,loaded]));});""")
    assert got == [["A+P", ""], ["A"]]
