"""deep() copies a value as a round trip through JSON would.

The editor copies slides, objects and whole presentations with deep(). It
walks the value and keeps each string as it is, since writing a picture's
megabytes out as JSON and reading them back costs too much to do at every
step. Everything else must come out as that round trip gives it, or a copy
made for undo, for a save or for a paste would differ from what it copied.
"""
from __future__ import annotations

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets

pytestmark = pytest.mark.quick

HARNESS = r"""
function old(o){return JSON.parse(JSON.stringify(o));}
/* the same value, the same keys in the same order, all the way down */
function same(a,b){
  if(a===b) return a!==0||1/a===1/b;
  if(typeof a!=='object'||typeof b!=='object'||!a||!b) return false;
  if(Array.isArray(a)!==Array.isArray(b)) return false;
  if(Object.getPrototypeOf(a)!==Object.getPrototypeOf(b)) return false;
  var ka=Object.keys(a),kb=Object.keys(b);
  if(ka.length!==kb.length) return false;
  for(var i=0;i<ka.length;i++){
    if(ka[i]!==kb[i]) return false;
    if(!Object.prototype.hasOwnProperty.call(b,ka[i])) return false;
    if(!same(a[ka[i]],b[ka[i]])) return false;
  }
  return true;
}
function thrown(f){try{f();return '';}catch(e){return e.name;}}
"""


def _run(script: str):
    src = assets.deck_js()
    return run_json(HARNESS + lift_fn(src, "deep") + "\n" + script)


def test_plain_values_come_out_as_json_writes_them():
    got = _run(r"""
    var sparse=[1,,3];sparse[6]='x';
    var cases={
      text:'a string',
      zero:-0,
      num:[1.5,-2,0,-0,1e21,NaN,Infinity,-Infinity],
      flags:[true,false,null],
      nested:{a:{b:{c:[{d:1},{e:[2,3]}]}},list:[[],[[]],{}]},
      left_out:{u:undefined,f:function(){},s:Symbol('s'),kept:1},
      in_a_list:[undefined,function(){},Symbol('s'),1],
      sparse:sparse,
      order:{b:1,2:'two',a:2,1:'one'},
      date:{at:new Date(86400000)},
      boxed:{n:new Number(3),s:new String('s'),b:new Boolean(false),
        nan:new Number(NaN)},
      bare:Object.assign(Object.create(null),{k:1}),
      other:{m:new Map([[1,2]]),r:/x/g,t:new Uint8Array([7,8])},
      made:(function(){function P(){this.x=1;}P.prototype.y=2;
        return {p:new P()};})(),
      proto:JSON.parse('{"__proto__":{"evil":1},"ok":2}'),
      empty_key:{'':{'':1}}
    };
    var out={};
    Object.keys(cases).forEach(function(k){
      out[k]=same(deep(cases[k]),old(cases[k]));});
    console.log(JSON.stringify(out));
    """)
    assert got and all(got.values()), got


def test_the_copy_shares_no_object_with_what_it_copies():
    got = _run(r"""
    var a={list:[{n:1}],inner:{deepest:{v:1}}};
    var c=deep(a);
    c.list[0].n=2;c.list.push(9);c.inner.deepest.v=5;c.added=1;
    console.log(JSON.stringify([a,c!==a,c.list!==a.list,
      c.inner.deepest!==a.inner.deepest]));
    """)
    assert got == [{"list": [{"n": 1}], "inner": {"deepest": {"v": 1}}},
                   True, True, True]


def test_a_key_named_proto_is_a_key_and_never_the_prototype():
    got = _run(r"""
    var c=deep(JSON.parse('{"__proto__":{"evil":1}}'));
    console.log(JSON.stringify([c.evil===undefined,
      Object.getPrototypeOf(c)===Object.prototype,
      Object.keys(c),({}).evil===undefined]));
    """)
    assert got == [True, True, ["__proto__"], True]


def test_tojson_is_asked_with_the_key_json_gives_it():
    """An object shown as one of its steps writes itself by toJSON, and
    tells a copy of itself alone (the key '') from itself inside a slide."""
    got = _run(r"""
    var seen=[];
    function mk(tag){
      var o={tag:tag};
      Object.defineProperty(o,'toJSON',{value:function(key){
        seen.push(tag+':'+JSON.stringify(key));
        return key===''?{alone:tag}:{inside:tag,kid:{toJSON:function(k){
          seen.push('kid:'+JSON.stringify(k));return 'kid';}}};
      },enumerable:false});
      return o;
    }
    var mine=[],theirs=[];
    var a=deep(mk('a'));mine=seen;seen=[];
    var b=old(mk('a'));theirs=seen;seen=[];
    var c=deep({annots:[mk('x'),mk('y')],one:mk('z')});
    var m2=seen;seen=[];
    var d=old({annots:[mk('x'),mk('y')],one:mk('z')});
    var t2=seen;
    console.log(JSON.stringify([same(a,b),mine,theirs,same(c,d),m2,t2,
      same(deep({d:{toJSON:function(){return undefined;}},k:1}),
           old({d:{toJSON:function(){return undefined;}},k:1}))]));
    """)
    assert got[0] is True and got[1] == got[2] == ['a:""']
    assert got[3] is True and got[4] == got[5]
    assert got[4] == ['x:"0"', 'kid:"kid"', 'y:"1"', 'kid:"kid"',
                      'z:"one"', 'kid:"kid"']
    assert got[6] is True


def test_what_json_cannot_write_is_refused_the_same_way():
    got = _run(r"""
    var loop={};loop.me=loop;
    console.log(JSON.stringify([
      thrown(function(){deep(undefined);}),thrown(function(){old(undefined);}),
      thrown(function(){deep(function(){});}),
      thrown(function(){deep({n:BigInt(1)});}),
      thrown(function(){old({n:BigInt(1)});}),
      thrown(function(){deep(loop);})!=='',thrown(function(){old(loop);})!=='',
      deep(null),deep(0),deep('s'),deep(false),deep(NaN)]));
    """)
    assert got == ["SyntaxError", "SyntaxError", "SyntaxError", "TypeError",
                   "TypeError", True, True, None, 0, "s", False, None]
