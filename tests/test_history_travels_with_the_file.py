"""A deck's version history travels inside its file.

History keeps the last twenty versions in this browser's IndexedDB; a
saved file also carries the versions (packed: each distinct slide and
picture once), so the same file opened on another computer, in another
browser or after the site data was cleared still has its history.
Opening it puts back any this browser lacks, and History says where they
are kept.

These run the shipped functions under the suite's JS engine, over
stand-ins for IndexedDB (tests/versions_store_js.py). A version is kept
as its text cut at its pictures, and what a file carries is made when the
file is written (hfFor) from each version's split form (hfLean), so the
versions here go through the store, as a save's do. What a file carries
when its presentation no longer has a picture is in
tests/test_versions_keep_each_picture_once.py.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets
from versions_store_js import run

SETUP = r"""
var PIC='data:image/png;base64,'+'A'.repeat(20000);
function deckOf(titles,withPic){
  return JSON.stringify({name:'talk',theme:'dark',slides:titles.map(
    function(t,i){var s={sid:'s'+i,layout:'blank',annots:[
      {k:'text',text:t}]};
      if(withPic) s.annots.push({k:'image',src:PIC});return s;}),pad:''});
}
/* versions kept as a save keeps them, and what a file of the deck is
   written from made ready (hfLoad) */
async function keep(name,list,ptr){
  for(var i=0;i<list.length;i++)
    await vsAdd(vsKey(name),[{e:list[i].e,pk:await vsPack(list[i].txt)}],
      {sort:true});
  if(ptr) await vsEdit(vsKey(name),function(cur){cur.ptr=ptr;return true;});
}
async function ready(name){
  await hfLoad(name);await histOps;await tick();await histOps;
}
/* the `history` a file of `name` carries: every version, every picture */
function fileOf(name,deckNow){
  return JSON.parse(JSON.stringify(
    hfFor(name,deckNow||{name:name,slides:[]},'all',null)));
}
HIST='all';
"""


def test_versions_pack_small_and_come_back_as_the_same_text():
    got = run(SETUP + r"""
var v=[{e:{id:'va',at:1,why:'opened',n:3},txt:deckOf(['A','B','C'],true)},
       {e:{id:'vb',at:2,why:'saved',n:3,p:'va',mk:1,nm:'Draft'},
        txt:deckOf(['A','B2','C'],true)},
       {e:{id:'vc',at:3,why:'saved',n:4,p:'vb',br:'alt'},
        txt:deckOf(['A','B2','C','D'],true)}];
await keep('talk',v,{h:'vc',br:'alt'});
await ready('talk');
var pk=fileOf('talk',JSON.parse(v[2].txt));
var back=hfUnpack(JSON.parse(JSON.stringify(pk)));
var whole=v.reduce(function(n,x){return n+x.txt.length;},0);
done({pool:pk.pool.length,big:Object.keys(pk.big).length,
  head:pk.head,br:pk.br,same:back.map(function(x,i){return x.txt===v[i].txt;}),
  ents:back.map(function(x){return x.e;}),
  ratio:JSON.stringify(pk).length/whole});
""")
    # 3 deck shells are one; slides A, B, C, B2, D are five
    assert got["pool"] == 6
    assert got["big"] == 1                 # the picture, written once
    assert got["head"] == "vc" and got["br"] == "alt"
    assert got["same"] == [True, True, True]
    assert got["ents"][1]["mk"] == 1 and got["ents"][1]["nm"] == "Draft"
    assert got["ents"][2]["p"] == "vb" and got["ents"][2]["br"] == "alt"
    assert got["ents"][2]["n"] == 4
    assert got["ratio"] < 0.45             # far less than three decks


def test_a_damaged_history_gives_back_only_what_is_whole():
    got = run(SETUP + r"""
var ok={e:{id:'va',at:1,n:1},txt:deckOf(['A'])};
await keep('talk',[ok],null);
await ready('talk');
var pk=fileOf('talk');
pk.versions.push({e:{id:'vb',at:2},d:0,s:[99]});        /* no such slide */
pk.versions.push({e:{id:'../x',at:3},d:0,s:[1]});       /* not an id */
pk.versions.push({e:{id:'vc'},d:0,s:[1]});              /* no time */
pk.versions.push({e:{id:'va',at:4},d:0,s:[1]});         /* twice */
pk.versions.push({e:{id:'vd',at:5,evil:{x:1},why:{}},d:0,s:[1]});
var back=hfUnpack(pk);
done({ids:back.map(function(x){return x.e.id;}),
  keys:Object.keys(back[1].e).sort(),
  none:[hfUnpack(null).length,hfUnpack({versions:3}).length,
        hfUnpack('x').length],
  /* Asked for by id, before anything is put together */
  some:hfUnpack(pk,function(id){return id==='vd';}).map(
    function(x){return x.e.id;})});
""")
    assert got["ids"] == ["va", "vd"]
    assert got["keys"] == ["at", "id", "len", "n"]
    assert got["none"] == [0, 0, 0]
    assert got["some"] == ["vd"]


def test_dropping_a_run_of_ancestors_keeps_the_tree_joined():
    got = run(r"""
HIST_KEEP=3;
var next=[{id:'a',at:1},{id:'b',at:2,p:'a'},{id:'c',at:3,p:'b'},
          {id:'k',at:4,p:'c',mk:1},{id:'d',at:5,p:'c'},{id:'e',at:6,p:'d'}];
var drop=histEvict(next);
done({drop:drop.map(function(d){return d.id;}),
  next:next.map(function(e){return e.id+'<'+(e.p||'');})});
""")
    assert got["drop"] == ["a", "b", "c"]
    # the checkpoint stays though it is old; nothing names a dropped id
    assert got["next"] == ["k<", "d<", "e<d"]


ADOPT = SETUP + r"""
var out={};
function ids(name){return vsIndex(vsKey(name)).then(function(r){
  return r.ix.map(function(e){return e.id+'<'+(e.p||'');});});}
function ptr(name){return vsIndex(vsKey(name)).then(function(r){
  return r.ptr;});}
function fresh(){
  var was=VDB;
  VDB={index:new Map(),versions:new Map(),pictures:new Map()};
  hfParts={};hfFiles={};
  return was;
}
var a=[{e:{id:'va',at:1,n:1},txt:deckOf(['A'])},
       {e:{id:'vb',at:2,n:1,p:'va'},txt:deckOf(['B'])}];
await keep('talk',a,{h:'vb',br:''});
await ready('talk');
var file=fileOf('talk');
/* a browser with none: every version, and where the deck is */
fresh();
out.fresh=await hfAdopt('talk',file);
await histOps;await tick();await histOps;
out.ix=await ids('talk');
out.ptr=await ptr('talk');
out.text=(await vsText(vsKey('talk'),'vb'))===a[1].txt;
/* the same file again adds nothing */
out.again=await hfAdopt('talk',file);
out.seeded=histHead;
/* this browser went on (vc); the file then came back from another
   computer that went on from vb too (vd, newer): both are kept, and
   the deck that opens -- the file's -- is where the pointer goes */
await keep('talk',[{e:{id:'vc',at:3,n:1,p:'vb'},txt:deckOf(['C'])}],
  {h:'vc',br:''});
var mine=fresh();
var b=a.concat([{e:{id:'vd',at:4,n:1,p:'vb',br:'laptop'},txt:deckOf(['D'])}]);
await keep('talk',b,{h:'vd',br:'laptop'});
await ready('talk');
file=fileOf('talk');
VDB=mine;hfParts={};hfFiles={};
out.merged=await hfAdopt('talk',file);
await histOps;await tick();await histOps;
out.ix2=await ids('talk');
out.ptr2=await ptr('talk');
/* an older file does not move a newer pointer */
await keep('other',[{e:{id:'vz',at:9,n:1},txt:deckOf(['Z'])}],
  {h:'vz',br:''});
await hfAdopt('other',file);
await histOps;await tick();await histOps;
out.ptr3=(await ptr('other')).h;
/* past twenty, the oldest go, here and from the file alike */
HIST_KEEP=3;
await keep('full',[{e:{id:'v1',at:10,n:1},txt:deckOf(['1'])}],null);
out.full=await hfAdopt('full',file);
await histOps;await tick();await histOps;
out.ix4=await ids('full');
var K=vsKey('full');
out.gone=[VDB.versions.has(JSON.stringify([K,'va'])),
          VDB.versions.has(JSON.stringify([K,'v1']))];
/* what a file of the deck is written from follows */
await ready('talk');
out.cached=!!hfFiles.talk&&fileOf('talk').versions.length;
done(out);
"""


def test_opening_a_file_puts_back_the_versions_this_browser_lacks():
    got = run(ADOPT)
    assert got["fresh"] == 2
    assert got["ix"] == ["va<", "vb<va"]
    assert got["ptr"] == {"h": "vb", "br": ""}
    assert got["text"] is True
    assert got["again"] == 0
    assert got["seeded"] == "vb"            # the deck on screen re-read it
    assert got["merged"] == 1
    assert got["ix2"] == ["va<", "vb<va", "vc<vb", "vd<vb"]
    assert got["ptr2"] == {"h": "vd", "br": "laptop"}
    assert got["ptr3"] == "vz"
    assert got["full"] == 2                 # va went; vb and vd came
    assert got["ix4"] == ["vb<", "vd<vb", "v1<"]
    assert got["gone"] == [False, True]
    assert got["cached"] == 4


def test_a_saved_file_carries_the_history_and_an_export_does_not():
    js = assets.deck_js()
    text = lift_fn(js, "deckFileText")
    assert "if(opts&&opts.hist){" in text
    # made when the file is, against the presentation as it is written,
    # the way File size's choice of versions has them
    assert "var hist=hfHistory(list,fszHist(),null);" in text
    assert "if(hist) out.history=hist;" in text
    html = lift_fn(js, "junoviewFileHtml")
    # a file writer also asks how this browser writes files (each picture
    # once, indented or not) and for script-safe text
    assert "deckFileText(fszOpts({hist:1,safe:1,swap:swap}),d)" in html
    # exports and live share keep calling without it
    assert "deckFileText(fszOpts({noComments:1,safe:1}))" in js
    assert "deckFileText(null,pres)" in js
    # decks written while not on screen load theirs first, with the
    # presentation the file is written for, whose pictures the versions'
    # are judged against
    assert "return hfLoad(nm,d).then(function(){return true;});" in js
    assert "return hfLoad(nm,d).then(function(){" in js
    assert ("Promise.all(decks.map(function(d){return hfLoad(d.name,d);}))"
            in js)
    assert "return hfLoad(m.deck,folderDeck(m.deck));})" in js
    # the store keeps what a file is written from in step
    assert "hfLoad(name);   /* what a file save of it carries */" in js
    assert ".catch(function(){}).then(function(){hfLoad(name);});" in js
    assert "delete hfFiles[oldName];hfLoad(newName);" in js
    assert "delete hfFiles[name];delete vsMoveSt[K];return true;});" in js
    assert "var drop=histEvict(next),gone={},byId={};" in lift_fn(js, "vsAdd")
    # a version this page wrote is known from the pieces it was written
    # from: no version is read back to save a file
    assert "hfNote(id,pk);" in lift_fn(js, "snapWrite")


def test_opening_a_file_adopts_under_the_name_it_opens_as():
    imp = lift_fn(assets.deck_js(), "importDeckText")
    assert "hfAdopt(to,hist[base])" in imp
    # every way a deck of the file is kept: already here, the same deck,
    # replaced, and a new name
    assert imp.count("adopt(nm)") == 4


def test_history_says_where_the_versions_are_kept():
    got = run(r"""
var out=[];
HIST='all';
['file','browser','project'].forEach(function(t){saveTarget=t;
  out.push(histWhere());});
done(out);
""")
    # the words name the versions and the file (no "them", no "it") and
    # say what the file carries of the versions
    assert "each save writes the versions into the file as well" in got[0]
    assert "anyone you send the file to can see the versions" in got[0]
    assert "kept in this browser only. Saved to a file" in got[1]
    assert "the project file does not carry the versions" in got[2]
    for t in got:
        # and every branch
        assert t.startswith("The last 20 versions, every checkpoint and the "
                            "newest version of each branch ")
    head = lift_fn(assets.deck_js(), "openHistory")
    # History's head says it in a line, and the whole of it is behind the
    # head's "?"
    assert 'id="dh-where">\'+esc(histWhereLine())' in head
    assert "+'\\n\\n'+histWhere()" in head
    lines = run(r"""
var out=[];
['all','none'].forEach(function(h){HIST=h;saveTarget='file';
  out.push(histWhereLine());});
['browser','project'].forEach(function(t){saveTarget=t;
  out.push(histWhereLine());});
done(out);
""")
    assert lines == [
        "Versions are kept in this browser and written into the file with "
        "each save.",
        "Versions are kept in this browser only: File size writes none into "
        "the file.",
        "Versions are kept in this browser only. Saved to a file, the "
        "versions go inside the file.",
        "Versions are kept in this browser only: the project file does not "
        "carry the versions."]
    assert all(len(t.split()) <= 20 for t in lines)
