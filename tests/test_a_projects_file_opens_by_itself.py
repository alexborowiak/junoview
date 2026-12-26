"""A project's file opened from outside the project opens by itself.

Home, Open and search open the one file asked for, without the project's
tabs, files pane and File control. A button beside Save has the project's
name and opens the project with the file still on screen. The file keeps the
use of its project's pictures, references and brand kit.

binderTakes, projMine and projNameSync run under the JS engine. The live
check is tests/test_a_projects_file_opens_by_itself_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    js = _deck()
    return _node("\n".join(lift_fn(js, f) for f in fns) + "\n" + body)


@needs_js
def test_when_a_projects_file_opens_in_the_project():
    out = _run(("binderTakes",), """
var ON='',HOME=false,OPEN=[];
var document={body:{classList:{contains:function(){return HOME;}}}};
function binderOn(){return ON;}
function presFacts(){return {own:['P - a','P - b']};}
function rawOpenNames(){return OPEN;}
function t(on,home,open,nm,back){ON=on;HOME=home;OPEN=open;
  return binderTakes('P',nm,back);}
console.log(JSON.stringify({
  inside:t('P',false,['P'],'P - a'),
  home:t('P',true,['P'],'P - a'),
  other:t('Q',false,['Q','P'],'P - a'),
  none:t('',false,[],'P - a'),
  gone:t('',false,[],'a'),
  reloadIn:t('',false,['P'],'P - a',true),
  reloadAlone:t('',false,['P - a'],'P - a',true),
  reloadBoth:t('',false,['P','P - a'],'P - a',true)}));
""")
    assert out == {
        # a press in the project: the project shows it
        "inside": True,
        # from Home, from another project, with nothing open: by itself
        "home": False, "other": False, "none": False,
        # a name the project took over is only in the project
        "gone": True,
        # a reload and an address open it the way its tabs were left
        "reloadIn": True, "reloadAlone": False, "reloadBoth": False}


_NAME_PRE = """
function El(){this.attrs={};this.dataset={};this.hidden=true;
  this.title='';this.n={textContent:''};}
El.prototype.setAttribute=function(k,v){this.attrs[k]=v;};
El.prototype.querySelector=function(){return this.n;};
var B=new El(),ON='',IN={},pres={name:''},projMineMemo={nm:'',bn:'',at:0};
function $(){return B;}
function projOn(){return ON;}
function folderOf(n){return (IN[n]||[]).map(function(x){return x[0];});}
function binderOwnOf(n){
  var o=(IN[n]||[]).filter(function(x){return x[1];})[0];
  return o?o[0]:'';}
function presFacts(b){return {own:Object.keys(IN).filter(function(n){
  return IN[n].some(function(x){return x[0]===b&&x[1];});})};}
function say(nm,on){pres={name:nm};ON=on||'';projNameSync();
  return [B.hidden,B.hidden?'':B.n.textContent,projMine(),projAlone()];}
"""


@needs_js
def test_the_button_says_whose_file_it_is():
    out = _run(("projMine", "projAlone", "projNameSync"), _NAME_PRE + """
IN={'P - a':[['P',true]],shared:[['Q',false],['P',true]],
  linked:[['Q',false]]};
var out={alone:say('P - a'),title:B.title,label:B.attrs['aria-label'],
  inside:say('P - a','P'),loose:say('loose'),shared:say('shared'),
  linked:say('linked')};
/* taken out of its project while on screen */
say('P - a');IN={};out.out=say('P - a');
console.log(JSON.stringify(out));
""")
    assert out["alone"] == [False, "P", "P", "P"]
    assert out["title"] == ("In the project “P”. Open “P” with this file on "
                            "screen")
    assert out["label"] == out["title"]
    # in the project its tabs say so, and a file of no project says nothing
    assert out["inside"] == [True, "", "P", ""]
    assert out["loose"] == [True, "", "", ""]
    # the project that keeps it comes first; one it is only linked into is
    # named, and lends it nothing
    assert out["shared"] == [False, "P +1", "P", "P"]
    assert out["linked"] == [False, "Q", "", ""]
    assert out["out"][0] is True


def test_the_button_stands_beside_save():
    html, js = assets.load("html/deck.html"), _deck()
    assert html.index('id="qat-proj"') < html.index("qat-savegrp")
    assert "projNameSync();" in lift_fn(js, "syncQatName")
    assert "folderOpenNamed(bn,pres.name);" in lift_fn(js, "projNameOpen")


def test_what_the_file_uses_of_its_project_follows_it():
    """Its pictures and references are the project's whichever way it was
    opened."""
    js = _deck()
    for fn in ("projPicProject", "projBibFiles", "projBibPut", "projBibDrop",
               "fszHome", "svSaveAlone"):
        assert "projMine()" in lift_fn(js, fn), fn
