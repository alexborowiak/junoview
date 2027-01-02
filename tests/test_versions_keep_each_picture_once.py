"""A presentation's versions keep each picture once in this browser, and a
file's versions carry no picture the presentation no longer has.

Before this, each version was a whole copy of the presentation, pictures and
all, up to twenty deep, and every Save read every stored version back.

A version is now its text, cut at each picture: the pieces between, and
each picture once for the presentation, named by its content. These tests
run the functions that ship (46b-version-store.js and the history in
45-images.js) under the suite's JS engine, over stand-ins for the two
databases (tests/versions_store_js.py):

* the text a reader gets back is character for character the text that
  was stored, for texts chosen to break a cut;
* two different pictures are never one record, and one picture is;
* eviction takes the pictures nobody names and leaves the ones somebody
  does; a rename takes the pictures along; a delete takes everything;
* the versions an older Junoview left are taken in: the same texts, in
  order of time, the pointer carried, each older record deleted only
  after its copy was compared; a move cut short, a full disk and an older
  tab still writing lose nothing;
* a save reads no version and no picture back;
* a file carries its versions one of three ways, each read back by this
  build and by the previous one.

What a browser does with all of it is driven in
tests/test_versions_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from helpers_js import lift_fn
from versions_store_js import run

ROOT = Path(__file__).resolve().parent.parent
#: the previous build, which the old-format tests are run against
OLD_BUILD = "5c167706"

HOSTILE = r"""
var out={},N=String.fromCharCode(0),K=vsKey('talk');
var P=pic(5000,7),Q=pic(5000,8);
/* two pictures of one length that differ in one character */
var R1=pic(9000,9),R2=R1.slice(0,4000)+(R1.charAt(4000)==='A'?'B':'A')
  +R1.slice(4001);
var texts={
  /* keys that look like numbers, in an order JSON.stringify would not
     write: the text is kept, not parsed and written again */
  intkeys:'{"b":1,"10":{"src":"'+P+'"},"2":"x","1":[3,2,1],"a":"'+Q+'"}',
  escapes:JSON.stringify({a:'line\nbreak\ttab \\ back "quote" \u2028 </scr'
    +'ipt>',b:P,c:'\u00e9\u00fc \u201ccurly\u201d \ud83d\ude00'}),
  /* a quote inside html, beside a picture */
  html:JSON.stringify({k:'text',html:'<p class="a">before <img alt="a '
    +'&quot;b&quot;" src="'+P+'"> after "words" <img src=\''+Q+'\'></p>'}),
  nul:JSON.stringify({a:N+'jvf3',b:N+N+'x',c:P,d:'tail'+N}),
  /* half an emoji, as itself in the text (no writer of JSON leaves one,
     but a text is a text) */
  surrogate:'{"a":"'+String.fromCharCode(0xd83d)+' lone","b":"'+P+'","c":"'
    +String.fromCharCode(0xde00)+'"}',
  /* 30 MB that is no picture */
  long:JSON.stringify({a:new Array(30*1024*1024+1).join('z'),b:P}),
  /* one picture five hundred times */
  many:JSON.stringify({s:new Array(500).fill(0).map(function(x,i){
    return {i:i,src:P};})}),
  near:JSON.stringify({a:R1,b:R2,c:R1}),
  /* a picture's string one character under the limit, at it, and over */
  under:JSON.stringify({a:pic(1023,3)}),
  at:JSON.stringify({a:pic(1024,3)}),
  over:JSON.stringify({a:pic(1025,3)}),
  /* what reads as a picture's start is the tail of an escape */
  esctail:'{"a":"\\u00data:image/png;base64,'+b64(3000,4)+'","b":1}',
  /* a picture in a key, and a text that already holds the token a
     file's writer puts where a picture was */
  key:'{"'+P+'":1,"b":"'+Q+'"}',
  token:JSON.stringify({a:N+'jvp'+'i3-'+new Array(65).join('0')+';',b:P}),
  notjson:'not json at all '+P+' "',
  empty:''
};
var ids={},n=0;
for(var k in texts){
  var id='v'+(n++),txt=texts[k];
  var pk=await vsPack(txt);
  await vsAdd(K,[{e:{id:id,at:n,n:0,len:txt.length},pk:pk}],{});
  ids[k]=id;
}
out.same={};out.cut={};out.len={};
var ix=(await vsIndex(K)).ix,byId={};
ix.forEach(function(e){byId[e.id]=e;});
for(var k2 in texts){
  var back=await vsText(K,ids[k2]);
  out.same[k2]=back===texts[k2];
  var rec=await vsRec(K,ids[k2]);
  out.cut[k2]=rec.p?rec.p.length:-1;
  out.len[k2]=byId[ids[k2]].len===texts[k2].length;
}
out.pics=names(VDB.pictures).length;
/* the names of the two near-equal pictures, and of the picture stored
   500 times */
var near=await vsRec(K,ids.near);
out.near=[near.p[0]!==near.p[1],near.p[0]===near.p[2],
  vsNameLen(near.p[0])===9000];
var many=await vsRec(K,ids.many);
out.many=many.p.every(function(x){return x===many.p[0];});
/* a picture is stored as its bytes, one a character */
var one=VDB.pictures.get(JSON.stringify([K,near.p[0]]));
out.bytes=[one instanceof Uint8Array,one.length];
/* ...and the same texts through the older form: stored whole under the
   older keys, taken in, read back */
var old=[];n=0;
for(var k3 in texts)
  old.push({e:{id:'w'+(n++),at:1000+n,n:0,len:texts[k3].length},
    txt:texts[k3]});
HIST_KEEP=100;
oldStore('older',old,{h:'w3',br:'alt'});
var ix2=await histIndexAt('older');
out.old={n:ix2.length,same:true,left:names(db).length,
  ptr:(await vsIndex(vsKey('older'))).ptr};
n=0;
for(var k4 in texts){
  var t2=await vsText(vsKey('older'),'w'+(n++));
  if(t2!==texts[k4]) out.old.same=k4;
}
done(out);
"""


def test_a_version_reads_back_character_for_character():
    got = run(HOSTILE, timeout=300)
    assert all(got["same"].values()), got["same"]
    assert all(got["len"].values()), got["len"]
    # what was cut out of each: its pictures, wherever they were
    assert got["cut"] == {
        "intkeys": 2, "escapes": 1, "html": 2, "nul": 1, "surrogate": 1,
        "long": 1, "many": 500, "near": 3, "under": 0, "at": 0, "over": 1,
        "esctail": 1, "key": 2, "token": 1, "notjson": 1, "empty": 0}
    # one record for each distinct picture: P, Q, the two near-equal
    # ones, the one over the limit and the one behind the escape's tail
    assert got["pics"] == 6
    assert got["near"] == [True, True, True]
    assert got["many"] is True
    assert got["bytes"] == [True, 9000]
    # the same texts, left by an older Junoview: every one came over as
    # it was, the pointer with them, and nothing is left under the older
    # keys
    assert got["old"] == {"n": 16, "same": True, "left": 0,
                          "ptr": {"h": "w3", "br": "alt"}}


STORE = r"""
var out={},K=vsKey('talk');
var A=pic(20000,1),B=pic(20000,2),C=pic(20000,3),D=pic(20000,4);
function cap(titles,pics){
  var txt=deck(titles,pics);
  return {name:'talk',txt:txt,n:titles.length,deck:pres,gen:++deckGen};
}
/* ---- nothing changed, nothing written, nothing read back ---- */
var c1=cap(['one','two'],[A,B]);
out.first=await snapTake('opened',c1);
var before={wrote:STAT.wrote,read:STAT.read};
STAT.gets=[];STAT.puts=[];
out.again=await snapTake('saved',c1);
await histOps;await tick();await histOps;
out.dedupe={wrote:STAT.wrote-before.wrote,pics:STAT.gets.indexOf('pictures'),
  puts:STAT.puts.filter(function(x){return x!=='index';}).length};
/* a checkpoint is taken even when nothing changed */
out.mark=await snapTake('checkpoint',c1,undefined,1);
/* ---- a save of a changed deck: one small version, no picture read ---- */
await histOps;await tick();await histOps;
STAT.gets=[];STAT.puts=[];
before={wrote:STAT.wrote,read:STAT.read};
var c2=cap(['one','two changed'],[A,B]);
out.second=await snapTake('saved',c2);
await histOps;await tick();await histOps;await tick();await histOps;
out.save={wrote:STAT.wrote-before.wrote,read:STAT.read-before.read,
  gets:STAT.gets.filter(function(x){return x!=='index';}),
  puts:STAT.puts.filter(function(x){return x==='pictures';}).length,
  txt:c2.txt.length};
out.ix=(await histIndexAt('talk')).map(function(e){
  return [e.why,e.mk||0,e.p?1:0];});
/* ---- eviction: the pictures nobody names go, the others stay ---- */
HIST_KEEP=3;
await snapTake('saved',cap(['a'],[C]));          /* drops the first */
await snapTake('saved',cap(['a','b'],[C,D]));    /* drops the changed one */
var st=await vsIndex(K);
out.kept=st.ix.map(function(e){return e.why+(e.mk?'*':'');});
out.picsAfter=names(VDB.pictures).length;
/* A and B are still named by the checkpoint: there. One more unmarked
   version and nothing of them would be if the checkpoint were not kept */
var live={};
st.ix.forEach(function(e){st.pv[e.id].p.forEach(function(nm){live[nm]=1;});});
out.named=Object.keys(live).length;
out.pvMatches=true;
for(var i=0;i<st.ix.length;i++){
  var rec=await vsRec(K,st.ix[i].id);
  if(JSON.stringify(rec.p)!==JSON.stringify(st.pv[st.ix[i].id].p))
    out.pvMatches=false;
}
out.orphans=names(VDB.versions).length===st.ix.length;
/* every listed version opens */
out.opens=true;
for(i=0;i<st.ix.length;i++)
  if(typeof (await vsText(K,st.ix[i].id))!=='string') out.opens=false;
/* the checkpoint taken out by hand: its pictures go with it */
var ck=st.ix.filter(function(e){return e.mk;})[0];
await vsRemove(K,[ck.id]);
out.afterRemove={pics:names(VDB.pictures).length,
  n:(await vsIndex(K)).ix.length,
  parents:(await vsIndex(K)).ix.every(function(e){return e.p!==ck.id;})};
/* ---- another tab wrote meanwhile: both versions are in the list ---- */
HIST_KEEP=20;
var stale=await histIndexAt('talk');
await vsAdd(K,[{e:{id:'vother',at:Date.now(),why:'other tab',n:1,len:2},
  pk:await vsPack('{}')}],{});
pres={name:'talk',slides:[]};
await snapWrite(cap(['mine'],[A]),stale,'saved',0,
  await vsPack(deck(['mine'],[A])));
out.both=(await vsIndex(K)).ix.map(function(e){return e.why;}).slice(-2);
/* ---- a rename takes the pictures along; a delete takes everything ---- */
var texts={};
var ixr=(await vsIndex(K)).ix;
for(i=0;i<ixr.length;i++) texts[ixr[i].id]=await vsText(K,ixr[i].id);
oldStore('moved',[{e:{id:'vz',at:1,n:1},txt:'{"old":1}'}],null);
out.renamed=await histRename('talk','moved');
await histOps;await tick();await histOps;
var K2=vsKey('moved');
out.rename={from:(await vsIndex(K)).ix.length,
  to:(await vsIndex(K2)).ix.length===ixr.length,same:true,
  stray:names(VDB.pictures).concat(names(VDB.versions)).filter(
    function(k){return JSON.parse(k)[0]!==K2;}).length,
  olderGone:!db.has('dhist:'+K2)&&!db.has('dhist:'+K2+':vz')};
for(i=0;i<ixr.length;i++)
  if((await vsText(K2,ixr[i].id))!==texts[ixr[i].id]) out.rename.same=false;
out.count=await vsCount('moved');
var had=[names(VDB.versions).length,names(VDB.pictures).length],
  at=(await vsIndex(K2)).ptr,going=histDrop('moved'),gone=histGone.moved;
out.dropped=await going;
out.empty=[names(VDB.index).length,names(VDB.versions).length,
  names(VDB.pictures).length];
/* ---- ...which an undo of the delete puts back, every one as it was,
   and only where the name has no versions of its own ---- */
out.back=[await histPutBack('there',gone),await histPutBack('there',gone)];
var K3=vsKey('there'),ixb=(await vsIndex(K3)).ix;
out.undone={n:ixb.length===ixr.length&&names(VDB.versions).length===had[0]
    &&names(VDB.pictures).length===had[1]&&had[1]>0,
  at:JSON.stringify((await vsIndex(K3)).ptr)===JSON.stringify(at)&&!!at,
  same:true};
for(i=0;i<ixb.length;i++)
  if((await vsText(K3,ixb[i].id))!==texts[ixb[i].id]) out.undone.same=false;
await new Promise(function(ok){setTimeout(ok,5);});
out.held=Object.keys(histGone).length;
await histDrop('never');
out.none=await histPutBack('there too',Promise.resolve(null));
done(out);
"""


def test_a_save_reads_nothing_back_and_eviction_clears_what_nobody_names():
    got = run(STORE)
    assert got["first"] is True and got["again"] is False
    # the same deck again: nothing but the pointer is written, and no
    # picture is read to find out
    assert got["dedupe"] == {"wrote": got["dedupe"]["wrote"], "pics": -1,
                             "puts": 0}
    assert got["dedupe"]["wrote"] < 600
    assert got["mark"] is True
    # a changed deck: its text without its pictures, and the list. No
    # version and no picture is read back (the last version's pieces are,
    # to see that the deck changed), and no picture is written again
    assert got["second"] is True
    assert got["save"]["gets"] in ([], ["versions"])
    assert got["save"]["puts"] == 0
    assert got["save"]["wrote"] < 3000 < got["save"]["txt"]
    assert got["save"]["read"] < 3000
    assert got["ix"] == [["opened", 0, 0], ["checkpoint", 1, 1],
                         ["saved", 0, 1]]
    # three kept, and the checkpoint is one of them however old
    assert got["kept"] == ["checkpoint*", "saved", "saved"]
    # A and B only the checkpoint names, C and D the two saves
    assert got["picsAfter"] == 4 and got["named"] == 4
    assert got["pvMatches"] is True and got["orphans"] is True
    assert got["opens"] is True
    assert got["afterRemove"] == {"pics": 2, "n": 2, "parents": True}
    assert got["both"] == ["other tab", "saved"]
    assert got["renamed"] is True
    assert got["rename"] == {"from": 0, "to": True, "same": True,
                             "stray": 0, "olderGone": True}
    # counted from what is stored: each picture's bytes once, and the
    # text of each version
    c = got["count"]
    assert c["mine"]["n"] == c["all"]["n"] == 4
    assert c["all"]["decks"] == 1
    assert 3 * 20000 < c["mine"]["bytes"] == c["all"]["bytes"] < 3 * 20000 + 3000
    assert c["old"] == {"decks": 0, "n": 0, "chars": 0}
    assert got["dropped"] is True and got["empty"] == [0, 0, 0]
    # the undo of the delete brings them all back, where it was in them
    # too; a name that has versions by now keeps its own, and what no undo
    # asked for is let go
    assert got["back"] == [True, False]
    assert got["undone"] == {"n": True, "at": True, "same": True}
    assert got["held"] == 0 and got["none"] is False


OLDER = r"""
var out={},K=vsKey('talk');
var A=pic(30000,1),B=pic(30000,2),C=pic(30000,3);
function ver(i,titles,pics,more){
  var e={id:'v'+('00'+i).slice(-3),at:1000+i,why:i?'saved':'opened',
    n:titles.length};
  if(i) e.p='v'+('00'+(i-1)).slice(-3);
  for(var k in (more||{})) e[k]=more[k];
  var txt=deck(titles,pics);
  e.len=txt.length;
  return {e:e,txt:txt};
}
/* twenty versions as an older Junoview kept them: every one whole */
var list=[];
for(var i=0;i<20;i++)
  list.push(ver(i,['t'+i,'second'],i<10?[A,B]:[A,C],
    i===4?{mk:1,nm:'Draft',br:'alt'}:null));
oldStore('talk',list,{h:'v019',br:''});
var whole=0;
db.forEach(function(v){whole+=v.length;});
out.before={keys:db.size,chars:whole};
out.count0=await vsCount('talk');

/* ---- a move cut short: the copy is durable, the older record still
   there (the page went before it was deleted) ---- */
var del=idbDel,dels=0;
idbDel=function(k){
  if(++dels===3) return Promise.reject(new Error('the page went'));
  return del(k);
};
var ix=await histIndexAt('talk');
out.cut={listed:ix.length,older:db.size,err:vsMove.err,
  bad:Object.keys(vsMove.bad).length};
idbDel=del;vsMove.bad={};vsMove.err='';vsMoveSt={};   /* a reload */
STAT.gets=[];
ix=await histIndexAt('talk');
out.resumed={n:ix.length,older:db.size,
  order:ix.every(function(e,j){return e.id===list[j].e.id;}),
  ents:JSON.stringify(ix)===JSON.stringify(list.map(function(v){
    return v.e;})),
  ptr:(await vsIndex(K)).ptr};
out.same=true;
for(i=0;i<20;i++)
  if((await vsText(K,list[i].e.id))!==list[i].txt) out.same=false;
out.pics=names(VDB.pictures).length;
out.count=await vsCount('talk');
var kept=0;
VDB.pictures.forEach(function(v){kept+=v.length;});
VDB.versions.forEach(function(v){
  v.t.forEach(function(s){kept+=s.length;});});
out.kept=kept;

/* ---- an older tab goes on writing the older form ---- */
var late=ver(20,['late'],[B]);
oldStore('talk',[late],{h:'v020',br:''});
ix=await histIndexAt('talk');
out.late={n:ix.length,last:ix[ix.length-1].id,
  first:ix[0].id,older:db.size,
  same:(await vsText(K,'v020'))===late.txt,
  ptr:(await vsIndex(K)).ptr.h};

/* ---- the same id, another text: both are kept ---- */
var twin={e:{id:'v019',at:5000,why:'saved',n:1},txt:deck(['twin'],[A])};
oldStore('talk',[twin],null);
ix=await histIndexAt('talk');
out.twin={ids:ix.filter(function(e){return /^v019/.test(e.id);})
  .map(function(e){return e.id;}),
  both:(await vsText(K,'v019'))===list[19].txt
    &&(await vsText(K,'v019x'))===twin.txt,older:db.size};

/* ---- a full disk: the move stops, everything where it was ---- */
var D=pic(30000,9);
var other=[ver(0,['x'],[D]),ver(1,['y'],[D])];
oldStore('other',other,{h:'v001',br:''});
var olderWas=db.size,storeWas=[names(VDB.index).length,
  names(VDB.versions).length,names(VDB.pictures).length];
FAIL_PUT=1;
var ixo=await histIndexAt('other');
FAIL_PUT=0;
out.full={listed:ixo.length,err:vsMove.err,older:db.size===olderWas,
  store:JSON.stringify([names(VDB.index).length,names(VDB.versions).length,
    names(VDB.pictures).length])===JSON.stringify(storeWas),
  texts:JSON.parse(db.get('dhist:'+vsKey('other')+':v000'))===other[0].txt};
/* File size's button starts it again once there is room */
out.oldCount=await vsOldCount();
await vsMoveNow();
out.after={err:vsMove.err,older:db.size,
  n:(await vsIndex(vsKey('other'))).ix.length,
  same:(await vsText(vsKey('other'),'v001'))===other[1].txt};

/* ---- a copy that does not read back as it was written is not kept,
   and the older record is not deleted ---- */
oldStore('third',[ver(0,['z'],[pic(30000,11)])],null);
var str=vsStr;
vsStr=function(b){var s=str(b);
  return typeof s==='string'?s.slice(0,-1)+'!':s;};
var ix3=await histIndexAt('third');
vsStr=str;
out.bad={listed:ix3.length,older:db.has('dhist:'+vsKey('third')+':v000'),
  err:vsMove.err,pics:names(VDB.pictures).filter(function(k){
    return JSON.parse(k)[0]===vsKey('third');}).length};

/* ---- which keys are lists ---- */
out.lists=vsOldLists(['dhist:a:talk','dhist:a:talk:head',
  'dhist:a:talk:v12345678abc','dhist:b:gone:vabcdefgh123',
  'dhist:c:x:head','dhist:proj:C:\\p:name with: colons',
  'dhist:proj:C:\\p:name with: colons:vmh0abc12xyz']);
done(out);
"""


def test_an_older_junoviews_versions_are_taken_in_and_nothing_is_lost():
    got = run(OLDER)
    # twenty whole texts, a list and a pointer
    assert got["before"]["keys"] == 22
    assert got["count0"]["old"] == {
        "decks": 1, "n": 20, "chars": got["count0"]["old"]["chars"]}
    assert got["count0"]["old"]["chars"] > 20 * 60000
    # cut short at the third older record: what came over is listed, the
    # rest is still under the older keys, and nothing was deleted that
    # had not been compared
    assert got["cut"]["listed"] == 3
    assert got["cut"]["older"] == 22 - 2
    assert got["cut"]["err"] == "failed" and got["cut"]["bad"] == 1
    # the next look goes on: every version once, in order of time, each
    # entry as it was, the pointer carried, the older keys empty
    assert got["resumed"] == {"n": 20, "older": 0, "order": True,
                              "ents": True, "ptr": {"h": "v019", "br": ""}}
    assert got["same"] is True
    assert got["pics"] == 3
    c = got["count"]
    assert c["mine"]["n"] == 20 and c["old"]["n"] == 0
    # what is stored is counted, not guessed: the three pictures' bytes
    # and the text of each version
    assert c["mine"]["bytes"] == got["kept"]
    assert 90000 < c["mine"]["bytes"] < 90000 + 20 * 400
    assert c["mine"]["bytes"] * 12 < got["before"]["chars"]
    # a version an older tab wrote afterwards is taken in the same way;
    # the list is twenty again, by the rule every history follows
    assert got["late"] == {"n": 20, "last": "v020", "first": "v001",
                           "older": 0, "same": True, "ptr": "v020"}
    assert got["twin"] == {"ids": ["v019", "v019x"], "both": True,
                           "older": 0}
    # a write the browser refuses: stopped, and said; nothing moved
    assert got["full"] == {"listed": 0, "err": "full", "older": True,
                           "store": True, "texts": True}
    assert got["oldCount"]["n"] == 2 and got["oldCount"]["decks"] == 1
    assert got["after"] == {"err": "", "older": 0, "n": 2, "same": True}
    assert got["bad"] == {"listed": 0, "older": True, "err": "failed",
                          "pics": 0}
    # a pointer or a version of a list that is there is that list's; a
    # key that only looks like a version of a list that is not there is
    # listed -- a presentation may be named like a version ("v2draft1")
    # -- and a version nobody lists is then found to be no list (its
    # value is a text) and left alone
    assert got["lists"] == ["a:talk", "b:gone:vabcdefgh123", "c:x:head",
                            "proj:C:\\p:name with: colons"]


#: the build before this one's reader of a file's versions, to the letter
#: (45-images.js at 5c167706)
OLD_UNPACK = r"""function hfUnpack(h){
    if(!h||typeof h!=='object'||!Array.isArray(h.versions)
       ||!Array.isArray(h.pool)) return [];
    var big=(h.big&&typeof h.big==='object')?h.big:{};
    var has=Object.prototype.hasOwnProperty;
    function back(x){
      return JSON.parse(JSON.stringify(x),function(k,v){
        return (typeof v==='string'&&v.charAt(0)===HF_NUL
          &&has.call(big,v.slice(1)))?String(big[v.slice(1)]):v;});
    }
    var out=[],seen={};
    h.versions.forEach(function(v){
      var e=v&&v.e;
      if(!e||typeof e!=='object'||typeof e.id!=='string'
         ||!/^v[0-9a-z]{1,24}$/.test(e.id)||seen[e.id]
         ||typeof e.at!=='number'||!isFinite(e.at)) return;
      var d=h.pool[v.d];
      if(!d||typeof d!=='object'||Array.isArray(d)||!Array.isArray(v.s))
        return;
      try{
        var o=back(d);
        o.slides=v.s.map(function(i){
          var sl=h.pool[i];
          if(!sl||typeof sl!=='object') throw new Error('no slide');
          return back(sl);
        });
        var txt=JSON.stringify(o),ent={};
        /* only the plain fields an entry has: id, at, why, n, len, p,
           br, mk, nm */
        Object.keys(e).forEach(function(k){
          var x=e[k];
          if(/^(id|at|why|n|p|br|mk|nm)$/.test(k)
             &&(typeof x==='string'||typeof x==='number')) ent[k]=x;
        });
        ent.len=txt.length;ent.n=o.slides.length;
        seen[e.id]=1;
        out.push({e:ent,txt:txt});
      }catch(err){}
    });
    return out;
  }"""


def test_the_older_reader_kept_here_is_that_builds_own():
    """Where this repository's history is at hand, the copy above is held
    to the commit it was taken from."""
    r = subprocess.run(
        ["git", "show",
         f"{OLD_BUILD}:src/junoview/assets/js/deck/45-images.js"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        pytest.skip(f"commit {OLD_BUILD} is not in this checkout")
    assert lift_fn(r.stdout, "hfUnpack") == OLD_UNPACK


FILES = r"""
var out={},K=vsKey('talk');
var A=pic(20000,1),B=pic(20000,2),S=pic(3000,3),
  F=pic(12000,4,'font/woff2'),G=pic(9000,5);
/* the versions: A and B on slides; and in the first alone S (short of
   `big`) in a text box's html, a font beside it, G the deck's own
   background */
function make(t,pics,extra){
  var o={name:'talk',theme:'dark',bg:extra&&extra.bg||'',slides:t.map(
    function(x,i){var s={sid:'s'+i,layout:'blank',annots:[
      {k:'text',x:8,y:8,w:50,text:x}]};
      if(pics[i]) s.annots.push({k:'image',src:pics[i],x:10,y:20,w:30,
        h:40,crop:{l:5,t:6},rot:3});
      return s;}),pad:''};
  if(extra&&extra.html) o.slides[0].annots.push({k:'text',x:1,y:2,w:3,
    html:extra.html});
  return o;
}
var HTML='<p>words <img src="'+S+'" width="40"> and a face '
  +'<style>@font-face{src:url('+F+')}</style></p>';
var v=[make(['one','two'],[A,B],{html:HTML,bg:G}),
       make(['one','two!'],[A,B],null),
       make(['one','two!','three'],[A,B,A],null)];
var txts=v.map(function(o){return JSON.stringify(o);});
for(var i=0;i<3;i++){
  var e={id:'va'+i,at:10+i,why:'saved',n:v[i].slides.length,
    len:txts[i].length};
  if(i) e.p='va'+(i-1);
  if(i===1){e.mk=1;e.nm='Draft';}
  await vsAdd(K,[{e:e,pk:await vsPack(txts[i])}],{ptr:function(){
    return {h:e.id,br:i===2?'alt':''};}});
}
/* THE PRESENTATION AS IT IS NOW: B, the picture in the text box, the
   font and the background are gone from it; A is still there */
var now=make(['one','two!','three'],[A,null,A],null);
pres=now;
function loaded(how){
  HIST=how;hfFiles={};
  return hfLoad('talk').then(function(){return histOps;}).then(tick)
    .then(function(){return histOps;});
}
function carried(h,unpack){
  var back=unpack(JSON.parse(JSON.stringify(h)));
  return back.map(function(x){return x.txt;});
}
var gone=hfGoneRe(),old=new Function('HF_NUL','return '+OLD_UNPACK)(HF_NUL);
out.how={};
var keep={};
for(const how of ['all','lean','none']){
  STAT.gets=[];
  await loaded(how);
  var read=STAT.gets.filter(function(x){return x==='pictures';}).length;
  var h=hfFor('talk',JSON.parse(JSON.stringify(now)),how,null);
  if(!h){out.how[how]={none:true,read:read};continue;}
  keep[how]=h;
  var mine=carried(h,hfUnpack),theirs=carried(h,old);
  var o={read:read,n:mine.length,sameReader:JSON.stringify(mine)
    ===JSON.stringify(theirs),head:h.head,br:h.br,
    ents:JSON.stringify(h.versions.map(function(x){return x.e;}))
      ===JSON.stringify((await vsIndex(K)).ix),
    exact:mine.every(function(t,j){return t===txts[j];}),
    size:JSON.stringify(h).length,
    has:{A:mine[0].indexOf(A)>=0,B:mine[0].indexOf(B)>=0,
      S:mine[0].indexOf(S)>=0,F:mine[0].indexOf(F)>=0,
      G:mine[0].indexOf(G)>=0},
    placeholders:(mine[0].match(gone)||[]).length};
  /* everything that is not a picture is as it was: put each placeholder's
     picture back by its name and the text is the stored text */
  var byName={};
  [A,B,S,F,G].forEach(function(p){byName[vsNameNow(p)]=p;});
  o.restores=mine.every(function(t,j){
    return t.replace(hfGoneRe(),function(m,n){return byName[n];})
      ===txts[j];});
  out.how[how]=o;
}
/* the placeholder: an image, short of the store's limit, with words */
var ph=hfGone(vsNameNow(B));
out.ph={len:ph.length,head:ph.slice(0,23),
  svg:atob(hfGoneBody()).indexOf('Picture not kept with')>0
    &&atob(hfGoneBody()).indexOf('this version of the file')>0,
  under:ph.length<=vsLong()};
/* each box of a version that lost its picture keeps its place, size,
   crop and words */
var lean=carried(keep.lean,hfUnpack).map(function(t){return JSON.parse(t);});
var box=lean[0].slides[1].annots[1],was=v[0].slides[1].annots[1];
out.box={x:box.x===was.x,y:box.y===was.y,w:box.w===was.w,h:box.h===was.h,
  crop:JSON.stringify(box.crop)===JSON.stringify(was.crop),rot:box.rot,
  src:box.src===ph,words:lean[0].slides[1].annots[0].text};

/* ---- the file opened in a browser with nothing: placeholders stay ---- */
var here={index:VDB.index,versions:VDB.versions,pictures:VDB.pictures};
VDB={index:new Map(),versions:new Map(),pictures:new Map()};
hfParts={};hfFiles={};pres={name:'elsewhere',slides:[]};
out.fresh=await hfAdopt('talk',JSON.parse(JSON.stringify(keep.lean)));
await histOps;await tick();await histOps;
var t0=await vsText(K,'va0');
out.elsewhere={ph:(t0.match(hfGoneRe())||[]).length,A:t0.indexOf(A)>=0,
  B:t0.indexOf(B)>=0,len:(await vsIndex(K)).ix[0].len===t0.length,
  ptr:(await vsIndex(K)).ptr};
/* ...and in the browser that wrote it: no version is taken from the
   file, and none is so much as put together */
VDB=here;hfParts={};hfFiles={};
var trap=JSON.parse(JSON.stringify(keep.lean)),touched=0;
trap.pool=new Proxy(trap.pool,{get:function(t,k){
  if(k!=='length'&&typeof k==='string'&&/^[0-9]+$/.test(k)) touched++;
  return t[k];}});
out.again=await hfAdopt('talk',trap);
out.touched=touched;
out.mine=(await vsText(K,'va0'))===txts[0];
/* ---- a version this browser has lost, in a file that left its
   pictures out: where the store still holds a picture of that name,
   the version has the picture again ---- */
await vsRemove(K,['va0']);
out.before=names(VDB.pictures).length;
out.back=await hfAdopt('talk',JSON.parse(JSON.stringify(keep.lean)));
await histOps;await tick();await histOps;
var t1=await vsText(K,'va0');
out.restored={B:t1.indexOf(B)>=0,F:t1.indexOf(F)>=0,
  /* S and G were named by va0 alone: gone with it, a placeholder now */
  ph:(t1.match(hfGoneRe())||[]).length,
  len:(await vsIndex(K)).ix[0].len===t1.length,
  order:(await vsIndex(K)).ix.map(function(e){return e.id;})};
done(out);
"""


def test_a_file_carries_its_versions_one_of_three_ways():
    got = run("var OLD_UNPACK=" + json.dumps(OLD_UNPACK) + ";" + FILES)
    how = got["how"]
    # every version with every picture: the exact texts, with the pictures
    # the presentation no longer has read from the store to be written
    a = how["all"]
    assert a["n"] == 3 and a["exact"] is True and a["sameReader"] is True
    assert a["has"] == {"A": True, "B": True, "S": True, "F": True,
                        "G": True}
    assert a["placeholders"] == 0 and a["read"] == 4
    assert a["head"] == "va2" and a["br"] == "alt" and a["ents"] is True
    # without the pictures that are no longer in the presentation: A is the
    # presentation's own; B, the picture in the text box and the background
    # are placeholders; the font is not a picture and stays. Only the font
    # is read from the store.
    b = how["lean"]
    assert b["n"] == 3 and b["sameReader"] is True
    assert b["has"] == {"A": True, "B": False, "S": False, "F": True,
                        "G": False}
    assert b["placeholders"] == 3 and b["read"] == 1
    assert b["exact"] is False and b["restores"] is True
    assert b["ents"] is True
    # the file's versions are that much smaller: three pictures less,
    # four placeholders more (the second slide is in the versions twice,
    # with other words)
    assert a["size"] - b["size"] > 20000 + 3000 + 9000 - 4 * 800
    assert how["none"] == {"none": True, "read": 0}
    assert got["ph"] == {"len": got["ph"]["len"],
                         "head": "data:image/svg+xml;jvp=", "svg": True,
                         "under": True}
    assert got["box"] == {"x": True, "y": True, "w": True, "h": True,
                          "crop": True, "rot": 3, "src": True,
                          "words": "two"}
    # another browser: the three versions, placeholders where the
    # pictures were, the place in the list as the file had it
    assert got["fresh"] == 3
    assert got["elsewhere"] == {"ph": 3, "A": True, "B": False,
                                "len": True,
                                "ptr": {"h": "va2", "br": "alt"}}
    # the browser that wrote it: nothing taken, nothing unpacked, its
    # own version whole
    assert got["again"] == 0 and got["touched"] == 0
    assert got["mine"] is True
    assert got["back"] == 1
    assert got["restored"] == {"B": True, "F": True, "ph": 2, "len": True,
                               "order": ["va0", "va1", "va2"]}


WHERE = r"""
var out={};
['all','lean','none'].forEach(function(h){
  HIST=h;out[h]={};
  ['file','browser','project'].forEach(function(t){
    saveTarget=t;out[h][t]=histWhere();});
});
done(out);
"""


def test_history_says_what_the_file_carries():
    got = run(WHERE)
    keep = ("The last 20 versions, every checkpoint and the newest "
            "version of each branch ")
    for how in got.values():
        for words in how.values():
            assert words.startswith(keep)
            # (the thing is named: no "them", no "it")
            assert " them" not in words and " it " not in words
    assert ("each save writes the versions into the file, without "
            "removed pictures" in got["lean"]["file"])
    assert "into the file, with every picture" in got["all"]["file"]
    assert ("Make this file smaller writes no versions into the file"
            in got["none"]["file"])
    for h in ("all", "lean", "none"):
        assert got[h]["project"].endswith(
            "in this browser only, not in the project’s file.")
        assert "Saved to a file, the versions go inside the file" in got[
            h]["browser"]
