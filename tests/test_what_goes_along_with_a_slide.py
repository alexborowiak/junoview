"""What a file keeps for a slide goes along when the slide goes into another
file.

The words of a slide name values and sources, a button runs a script, a box
wears a style and the slide is laid out with a layout, all of which its file
keeps. Pasted, moved or copied in File control, joined, reused, merged, put
back from History or linked, the slide brings those the other file has not
got; one that is there under the same name is worn as it is there. Style and
layout ids are counted (t1, my1), so the same id in two files is two things.

Run here, lifted out of the deck as it ships. The browser twin of this file
does it by hand.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import along_js, js_engine, lift_fn, lift_var, refs_js, run_json
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="needs Node")

STUBS = r"""
function deep(o){return o===undefined?undefined:JSON.parse(JSON.stringify(o));}
var synced=0;
function syncCustomTypes(){synced++;}
/* the file a slide comes from: a style that is a variation of another, one
   with a look of its own, one nobody wears; two layouts, two scripts */
var FROM={name:'From',slides:[],
  types:[{id:'t1',label:'Quote'},{id:'t2',label:'Quote, small',of:'t1'},
    {id:'t3',label:'Unused'}],
  styles:{t1:{color:'#a00'},t2:{size:2},title:{size:9}},
  scripts:[{id:'sc1',name:'fit.py',text:'a=1'},{id:'sc2',name:'x.py',text:''}],
  layouts:[{id:'my1',label:'Two boxes',items:[{x:1}]}],
  vals:[{n:'N',v:'42'},{n:'M',v:'7'}],
  bib:{smith:{title:'S'},other:{title:'O'}},bibg:{jones:{title:'J'}},
  slides:[{sid:'a1',lay:'my1',annots:[
    {k:'text',style:'title',text:'{{N}} ships [@smith; @jones]',
      states:[{style:'t2'}]},
    {k:'shape',link:{to:'script',id:'sc1'}}]}]};
function slide(){return deep(FROM.slides[0]);}
function worn(s){return s.annots.map(function(a){
  return [a.style||''].concat((a.states||[]).map(function(x){
    return x.style||'';}));});}
function none(){return '';}
"""


def _run(script: str, fns=(), variables=(), more=""):
    src = assets.deck_js()
    return run_json("\n".join(
        [refs_js(), along_js()] + [lift_var(src, v) for v in variables]
        + [lift_fn(src, f) for f in fns]
        + [STUBS, more, "var r={};", script,
           "console.log(JSON.stringify(r));"]))


def test_a_slide_brings_the_styles_it_wears_and_the_scripts_it_runs():
    got = _run("""
      var s=slide(),n=alongOf(FROM,s.annots),d={types:[],styles:{}};
      r.need=[Object.keys(n.types).sort(),n.scripts.map(function(x){return x.id;})];
      r.nothing=alongOf(FROM,[{k:'text',style:'title',text:'x'}]);
      alongPut(n,d,s.annots);
      r.worn=worn(s);r.types=d.types;r.styles=d.styles;
      r.scripts=d.scripts.map(function(x){return x.name;});
      alongPut(alongOf(FROM,slide().annots),d,slide().annots);
      r.twice=[d.types.length,d.scripts.length];
      r.from=FROM.types.length;""")
    # a style worn at a step, and the one it is a variation of
    assert got["need"] == [["t1", "t2"], ["sc1"]]
    assert got["nothing"] is None
    assert got["worn"] == [["title", "t2"], [""]]
    assert sorted(t["id"] for t in got["types"]) == ["t1", "t2"]
    assert got["styles"] == {"t1": {"color": "#a00"}, "t2": {"size": 2}}
    assert got["scripts"] == ["fit.py"] and got["twice"] == [2, 1]
    assert got["from"] == 3


def test_a_style_is_known_by_its_name_and_not_its_number():
    got = _run("""
      /* t1 and t2 are other styles there; "quote" is there as t7 */
      var d={types:[{id:'t1',label:'Sign'},{id:'t2',label:'Label'},
          {id:'t7',label:' quote '}],styles:{t7:{color:'#0a0'}},
        scripts:[{id:'zz',name:'fit.py',text:'b=2'}]},s=slide();
      alongPut(alongOf(FROM,s.annots),d,s.annots);
      r.worn=worn(s)[0][1];
      r.now=d.types.map(function(t){return [t.id,t.label,t.of||''];});
      r.styles=d.styles;
      r.scripts=d.scripts.map(function(x){return [x.id,x.name,x.text];});
      /* the same numbers in two versions of one file are the same styles */
      var e={types:[{id:'t1',label:'Quote, renamed'},{id:'t2',label:'Small'}]},
        q=slide();
      alongPut(alongOf(FROM,q.annots),e,q.annots,function(id){return id==='t2';});
      r.version=[worn(q)[0][1],e.types.length];
      var f={types:[{id:'t2',label:'Other'}]},l=slide();
      alongPut(alongOf(FROM,l.annots),f,l.annots,true);
      r.linked=[worn(l)[0][1],f.types.map(function(t){return t.id;})];
      f={types:[{id:'t1',label:'Other'}]};alongPut(alongOf(FROM,l.annots),f,
        l.annots,true);
      r.linked.push(f.types.map(function(t){return t.label+(t.of||'');}));""")
    assert got["worn"] == "t3"
    assert got["now"] == [["t1", "Sign", ""], ["t2", "Label", ""],
                          ["t7", " quote ", ""], ["t3", "Quote, small", "t7"]]
    assert got["styles"] == {"t7": {"color": "#0a0"}, "t3": {"size": 2}}
    # a script of the name there is another one, and its name says so
    assert got["scripts"][0] == ["zz", "fit.py", "b=2"]
    assert got["scripts"][1][0] == "sc1" and got["scripts"][1][2] == "a=1"
    assert got["scripts"][1][1] != "fit.py"
    assert got["version"] == ["t2", 2]
    # a linked presentation's objects keep their numbers whatever is there
    assert got["linked"] == ["t2", ["t2"], ["Other", "Quote, smallt1"]]


def test_a_layout_that_is_another_one_there_gets_a_number_of_its_own():
    got = _run("""
      function put(d,L,s,mast,same){alongLay(L,d,s,mast||none,same);
        return [s.lay||null,(d.layouts||[]).map(function(x){return x.id;})];}
      var L=alongLayOf(FROM,slide());
      r.none=alongLayOf(FROM,{lay:'title'});
      r.empty=put({},L,slide());
      r.same=put({layouts:[{id:'my4',label:'Two boxes',items:[{x:1}]}]},L,slide());
      r.other=put({layouts:[{id:'my1',label:'Mine',items:[]},
        {id:'my2',label:'Mine too',items:[]}]},L,slide());
      /* two versions of one file: my1 is that layout, changed since */
      r.version=put({layouts:[{id:'my1',label:'Changed',items:[]}]},L,slide(),
        none,function(){return true;});
      /* a layout its own file has lost is no layout elsewhere; one of the
         built-in ones is in every file */
      r.lost=put({layouts:[{id:'my9'}]},null,{lay:'my9'});
      r.built=put({},null,{lay:'title'});
      var M=Object.assign(deep(L),{mast:'m1'}),d={};
      put(d,M,slide(),function(id){return id==='m1'?'m5':'';});
      r.mast=d.layouts[0].mast;
      d={};put(d,M,slide());r.nomast=d.layouts[0].mast||null;""")
    assert got["none"] is None
    assert got["empty"] == ["my1", ["my1"]]
    assert got["same"] == ["my4", ["my4"]]
    assert got["other"] == ["my3", ["my1", "my2", "my3"]]
    assert got["version"] == ["my1", ["my1"]]
    assert got["lost"] == [None, ["my9"]] and got["built"] == ["title", []]
    assert got["mast"] == "m5" and got["nomast"] is None


def test_the_values_and_sources_its_words_name():
    got = _run("""
      var txt=JSON.stringify(slide()),d={vals:[{n:'N',v:'mine'}]};
      alongMarks(FROM,d,txt);r.kept=d;
      d={};alongMarks(FROM,d,txt);r.all=d;
      d={bib:{jones:{title:'Mine'}}};alongMarks(FROM,d,txt);r.own=d.bibg||null;
      d={vals:[]};for(var i=0;i<VAL_MOST;i++) d.vals.push({n:'v'+i,v:''});
      alongMarks(FROM,d,txt);r.full=d.vals.length===VAL_MOST;
      d.vals=null;alongMarks({},d,txt);r.nothing=d.vals;""")
    assert got["kept"]["vals"] == [{"n": "N", "v": "mine"}]
    assert got["all"] == {"vals": [{"n": "N", "v": "42"}],
                          "bib": {"smith": {"title": "S"}},
                          "bibg": {"jones": {"title": "J"}}}
    # a source of the file's own is the one it cites
    assert got["own"] is None and got["full"] is True
    assert got["nothing"] is None


def test_both_pieces_of_a_master_are_named():
    got = _run("""
      r.both=mastSets({bg:'#fff',cmp:'c1',cmp2:'c2'},function(id){return id+'x';});
      r.one=mastSets({cmp:'c1',cmp2:'c2'},function(id){return id==='c2'?'':id;});
      r.bare=mastSets({bg:'#000'},function(){throw new Error('none to name');});""")
    assert got == {"both": {"bg": "#fff", "cmp": "c1x", "cmp2": "c2x"},
                   "one": {"cmp": "c1"}, "bare": {"bg": "#000"}}


PASTE = ("slideCameFrom", "slideForThisDeck", "slideMastHere", "partMastBody",
         "cmpStore", "mastStore", "nextCmpId", "nextMastId")


def test_pasted_into_another_file():
    got = _run("""
      FROM.masters={m1:{name:'Dark',bg:'#123',cmp:'c1',cmp2:'c2'}};
      FROM.components={c1:{name:'Logo'},c2:{name:'Band'}};
      var s=FROM.slides[0];s.mast='m1';s.cuts=['k1'];
      pres=FROM;var from=slideCameFrom(s);
      pres={name:'To',slides:[],masters:{m1:{name:'Light',cmp:'c1'}},
        components:{c1:{name:'Other'}},types:[{id:'t2',label:'Mine'}],
        layouts:[{id:'my1',label:'Mine',items:[]}],cuts:{k1:{name:'Short'}}};
      var cp=slideForThisDeck(s,from),m=pres.masters[cp.mast];
      r.pieces=[pres.components[m.cmp].name,pres.components[m.cmp2].name];
      r.mast=[cp.mast,pres.masters.m1.name,pres.components.c1.name];
      /* the custom show k1 there is another one: it is in none of them */
      r.cuts=cp.cuts||null;
      r.lay=[cp.lay,pres.layouts.length];
      r.style=pres.types.filter(function(t){
        return t.id===worn(cp)[0][1];})[0].label;
      r.scripts=pres.scripts.length;
      r.need=from.need;
      /* the slide itself, and its file, are as they were */
      r.was=[s.lay,worn(s)[0][1],s.cuts,FROM.layouts.length];
      var again=slideForThisDeck(s,from);
      r.again=[again.mast===cp.mast,again.lay===cp.lay,
        worn(again)[0][1]===worn(cp)[0][1],Object.keys(pres.masters).length,
        pres.layouts.length,pres.types.length,Object.keys(pres.components).length];
      """, PASTE, more="var pres;function needsPut(){}"
                       "function marksNeed(s){return {vals:1};}")
    assert got["pieces"] == ["Logo", "Band"]
    assert got["mast"] == ["m2", "Light", "Other"]
    assert got["cuts"] is None and got["lay"] == ["my2", 2]
    assert got["style"] == "Quote, small" and got["scripts"] == 1
    assert got["need"] == {"vals": 1}
    assert got["was"] == ["my1", "t2", ["k1"], 1]
    # pasted twice, nothing comes in twice
    assert got["again"] == [True, True, True, 2, 2, 3, 3]


def test_moved_or_copied_in_file_control():
    got = _run("""
      FROM.masters={m1:{name:'Dark',cmp:'c1',cmp2:'c2'}};
      FROM.components={c1:{name:'Logo'},c2:{name:'Band'},c3:{name:'Spare'}};
      var s=slide();s.mast='m1';s.annots[1].cmp='c1';
      var lost=slide();lost.mast='m9';
      var d={masters:{m1:{name:'Light'}},components:{c1:{name:'Other'}},
        types:[{id:'t2',label:'Mine'}],layouts:[{id:'my1',items:[]}],
        vals:[{n:'M',v:'here'}]};
      folderCarry(FROM,d,[s,lost]);
      var m=d.masters[s.mast];
      r.mast=[s.mast,d.components[m.cmp].name,d.components[m.cmp2].name];
      r.set=d.components[s.annots[1].cmp].name;
      r.sets=Object.keys(d.components).length;
      r.lost=lost.mast||null;
      r.style=d.types.filter(function(t){return t.id===worn(s)[0][1];})[0].label;
      r.lay=[s.lay===lost.lay,s.lay,d.layouts.length];
      r.rest=[d.vals.map(function(v){return v.n;}),d.scripts.length,
        Object.keys(d.bib),Object.keys(d.bibg)];
      /* the draft and the saved file of one presentation each take them */
      var a=slide(),b=slide(),two={};
      a.mast=b.mast='m1';folderCarry(FROM,two,[a]);folderCarry(FROM,two,[b]);
      r.twice=[a.mast===b.mast,a.lay===b.lay,Object.keys(two.masters).length,
        Object.keys(two.components).length,two.layouts.length,
        two.types.length,two.scripts.length];""", ("folderCarry",))
    assert got["mast"] == ["m2", "Logo", "Band"] and got["set"] == "Logo"
    assert got["sets"] == 3 and got["lost"] is None
    assert got["style"] == "Quote, small"
    assert got["lay"] == [True, "my2", 2]
    assert got["rest"] == [["M", "N"], 1, ["smith"], ["jones"]]
    assert got["twice"] == [True, True, 1, 2, 1, 2, 1]


CARRY = ("mgCarry", "mgSame", "mgHas")


def _carry_env() -> str:
    """what a merge leans on for a slide's sources and colours, simplified"""
    return """
      var CUT_NONE='none',TOKENS_DEFAULT={c:{ink:1}};
      function citeTextsOf(s){return (s.annots||[]).map(function(a){
        return a.text||'';});}
      function citeKeysIn(t){return (t.match(/@(\\w+)/g)||[]).map(function(x){
        return x.slice(1);});}"""


def test_put_back_from_history_with_what_was_deleted_since():
    """both sides of the merge are the old version: a thing that is still
    here is the same thing, changed since, and one that is gone comes back"""
    got = _run("""
      FROM.masters={m1:{name:'Dark',cmp:'c1'}};
      FROM.components={c1:{name:'Logo'}};
      FROM.tokens={c:{brand:'#c00',ink:'#111'}};
      var s=slide();s.mast='m1';s.annots[1].bg='@brand';
      var d={types:[{id:'t2',label:'Renamed since'}],masters:{},
        layouts:[{id:'my1',label:'Changed since',items:[]}]};
      mgCarry({base:FROM,theirs:FROM},d,s);
      r.mast=[s.mast,d.masters.m1.name,d.components.c1.name];
      r.style=[worn(s)[0][1],d.types.map(function(t){return t.label;})];
      r.lay=[s.lay,d.layouts.length];
      r.colour=d.tokens.c;
      r.rest=[d.vals.map(function(v){return v.n;}),d.scripts.length,
        Object.keys(d.bib),Object.keys(d.bibg)];
      /* another branch's: its style t2 was made there, so it is another */
      var q=slide(),e={types:[{id:'t2',label:'Ours'}],slides:[]};
      mgCarry({base:{types:[]},theirs:FROM},e,q);
      r.branch=e.types.filter(function(t){return t.id===worn(q)[0][1];})[0].label;
      """, CARRY, more=_carry_env())
    assert got["mast"] == ["m1", "Dark", "Logo"]
    assert got["style"] == ["t2", ["Renamed since"]]
    assert got["lay"] == ["my1", 1]
    assert got["colour"] == {"brand": "#c00"}
    assert got["rest"] == [["N"], 1, ["smith"], ["jones"]]
    assert got["branch"] == "Quote, small"


def test_a_linked_file_s_values_read_as_what_they_say():
    """in the copies of a linked presentation a named value is its words, so
    the file it is linked into needs no value of that name, and a change of
    it there is a change of the copy"""
    got = _run("""
      var L=[{n:'N',v:'42'},{n:'M',v:''}],S=[slide(),{annots:[
        {k:'text',text:'{{N}} and {{N}}, not {{Q}}{{M}}'}]}];
      valFlat(S,L);
      r.said=S.map(function(s){return s.annots[0].text;});
      var T=[slide()];valFlat(T,null);valFlat(T,[]);
      r.none=T[0].annots[0].text;r.pres=pres.name;""",
        ("valFlat", "valSwap", "valFind"), ("VAL_NAME", "VAL_RE"), more="""
      var pres={name:'Here'};
      function valFields(){var out=[];pres.slides.forEach(function(s){
        s.annots.forEach(function(a){if(a.text!=null) out.push({
          get:function(){return a.text;},
          rep:function(at,n,w){a.text=a.text.slice(0,at)+w+a.text.slice(at+n);}
        });});});return out;}""")
    assert got["said"] == ["42 ships [@smith; @jones]", "42 and 42, not {{Q}}"]
    assert got["none"].startswith("{{N}}") and got["pres"] == "Here"


# ------------------------------------------------ and what does not go along


def test_a_template_keeps_nothing_private():
    """a template is given to others and starts other files: the notes about
    this talk, its scratchpad and what was drawn in its lectures stay"""
    own = {"notes": "Ask about the budget", "pad": [{"id": "p", "text": "x"}],
           "lecs": [{"id": "l1"}], "talkMins": 20, "folder": "Work",
           "group": ["B"], "name": "Talk"}
    got = _run("var own=" + json.dumps(own) + """,
        d=Object.assign({slides:[{sid:'s1',annots:[],notes:'Say hi',
        comments:[{id:'c'}]}],styles:{title:{size:9}},xfer:{tr:'fade'}},own);
      function normPres(p){return deep(p);}
      function embedAssets(){}
      var t=tplOf(d),l=lbTplOf(d);
      r.talk=t;r.log=l;r.kept=Object.keys(own).every(function(k){return !!d[k];});
      """, ("tplOf", "lbTplOf"))
    # what it is a template for: the slides with what is said on each, and
    # the look
    assert got["talk"] == {"slides": [{"annots": [], "notes": "Say hi"}],
                           "styles": {"title": {"size": 9}}}
    assert got["log"]["styles"] == {"title": {"size": 9}}
    assert not set(own) & set(got["log"])
    assert got["kept"] is True


def test_a_section_moved_to_its_own_file_leaves_the_talks_own_things():
    got = _run("""
      pres={name:'Talk',slides:[{}],notes:'n',pad:[1],lecs:[{id:'l'}],
        talkMins:9,cuts:{},sections:{},live:{'nb::a':1,'nb::b':1},
        styles:{title:{size:9}},vals:[{n:'N',v:'1'}]};
      r=partNewDeck('Methods',[{annots:[{k:'cell',ref:'nb::a'}]}]);
      """, ("partNewDeck",), ("PART_NOT_TAKEN",), more="var pres;")
    assert got == {"name": "Methods", "live": {"nb::a": 1},
                   "slides": [{"annots": [{"k": "cell", "ref": "nb::a"}]}],
                   "styles": {"title": {"size": 9}},
                   "vals": [{"n": "N", "v": "1"}]}
