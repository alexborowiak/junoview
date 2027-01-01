"""A zoom carries the page as it stands and draws it once, when it stops.

While a zoom is moving the page's layers are scaled by a transform, which
costs nothing but a composite; drawing every object again at each step of
it is what made a zoom stutter. The pure halves are run here in a JS
engine on the code that ships (lifted out of the assembled editor); what
the browser shows at the end of a zoom is in
test_a_zoom_carries_the_page_in_a_browser.py.

The same care is taken of what a drag draws (the lines and bars that say
what it lines up with are moved, not taken out and put in), and of a notes
board (every card measured before any is written to).
"""

from __future__ import annotations

from helpers_js import lift_fn, lift_var
from test_gestures_do_only_what_shows import _deck, _run

_PAGE = """
var mode='edit',pres={slides:[{}]},cur=0;
function Layer(w,h){this.style={};this.w=w;this.h=h;}
Layer.prototype.getBoundingClientRect=function(){
  reads++;return {width:this.w,height:this.h};};
var reads=0,blend=false;
function page(){
  var l=new Layer(796,446),paper=new Layer(796,446),
    foot={style:{fontSize:'9.00px'}},bare={style:{}};
  l._zoomStamp='800px|450px|edit|1';
  return {l:l,paper:paper,foot:foot,
    style:{width:'800px',height:'450px'},children:[l,paper,foot,bare],
    classList:{contains:function(c){return c==='has-blend'&&blend;}},
    querySelector:function(){return l;}};
}
function $$(sel,sl){return [sl.l,sl.paper];}
"""
_CARRY = ["zoomPickUp", "zoomCarry", "zoomSetDown"]


def _zoom(body: str):
    src = _deck()
    return _run(src, _CARRY, "var zoomUp=false;\n"
                + lift_var(src, "ZOOM_LAYERS") + _PAGE, body)


def test_a_moving_zoom_scales_the_layers_it_was_drawn_as():
    got = _zoom("""
var p=page(),h0=p.style.height;
var took=zoomPickUp(p,p.style.width,h0);
p.style.width='1600px';p.style.height='900px';
zoomCarry(p,h0);
var one={t:p.l.style.transform,paper:p.paper.style.transform,
  w:p.l.style.width,foot:p.foot.style.fontSize,reads:reads};
/* the next step measures nothing more */
var h1=p.style.height;
zoomPickUp(p,p.style.width,h1);
p.style.width='400px';p.style.height='225px';
zoomCarry(p,h1);
var two={t:p.l.style.transform,foot:p.foot.style.fontSize,reads:reads};
console.log(JSON.stringify({took:took,one:one,two:two}));
""")
    assert got["took"] is True
    # the layer stands 4px inside the page at every size, so that is not
    # scaled with it
    k = (1600 - 4) / 796
    assert got["one"]["t"] == f"scale({k:.5f},{(900 - 4) / 446:.5f})"
    assert got["one"]["paper"] == got["one"]["t"]
    assert got["one"]["w"] == "796px"
    # words sized in px (the footer, the number) follow the page
    assert got["one"]["foot"] == "18.00px"
    assert got["two"]["foot"] == "4.50px"
    assert got["one"]["reads"] == got["two"]["reads"] == 2


def test_a_layer_set_down_keeps_nothing_of_the_carry():
    got = _zoom("""
var p=page();
zoomPickUp(p,'800px','450px');p.style.width='1000px';p.style.height='562px';
zoomCarry(p,'450px');
var held=Object.keys(p.l.style).filter(function(k){return p.l.style[k];});
zoomSetDown(p.l);
var left=Object.keys(p.l.style).filter(function(k){return p.l.style[k];});
console.log(JSON.stringify({held:held.length,left:left,
  carry:p.l._carry,again:zoomSetDown(p.l)===undefined}));
""")
    assert got["held"] >= 5 and got["left"] == []
    assert got["carry"] is None and got["again"] is True


def test_what_cannot_be_carried_is_drawn():
    """A page whose layer was drawn at another size than the one it has, a
    page with a crop under way, and one with something blended into what is
    under it: a scaled layer is a group of its own, and the colours would
    change for the length of the zoom."""
    got = _zoom("""
var out={};
var a=page();a.l._zoomStamp='700px|394px|edit|1';
out.stale=zoomPickUp(a,'800px','450px');
var b=page();b.l._fc={};out.crop=zoomPickUp(b,'800px','450px');
var c=page();blend=true;out.blend=zoomPickUp(c,'800px','450px');blend=false;
var d=page();d.l._zoomStamp=null;out.unstamped=zoomPickUp(d,'800px','450px');
out.touched=[a,b,c,d].some(function(p){
  return p.l._carry||Object.keys(p.l.style).length;});
console.log(JSON.stringify(out));
""")
    assert got == {"stale": False, "crop": False, "blend": False,
                   "unstamped": False, "touched": False}


def test_a_length_in_px_is_asked_of_the_size_the_layer_was_drawn_at():
    got = _run(_deck(), ["layerH"], "var printPageH=null,gets=0;", """
var l={getBoundingClientRect:function(){gets++;return {height:900};}};
var plain=layerH(l);
l._carry={w:796,h:446};
console.log(JSON.stringify([plain,layerH(l),gets]));
""")
    assert got == [900, 446, 1]


def test_the_page_is_drawn_when_the_zoom_stops_and_never_under_a_press():
    src = _deck()
    got = _run(src, ["zoomRestSoon", "zoomRest"], """
var zoomRestT=0,ZOOM_REST=120,zoomUp=true,svPointer=true,zoomFrame=0,
  sbGlideF=0,svIgnoreUntil=0,drawn=0,timers=[];
var stage={scrollLeft:40,scrollTop:300};
function setTimeout(f,ms){timers.push(f);return timers.length;}
function clearTimeout(){}
var performance={now:function(){return 0;}};
function applyZoom(){drawn++;zoomUp=false;stage.scrollTop=0;}
function tick(){timers.shift()();}
""", """
var out=[];
zoomRestSoon();tick();out.push(drawn);          /* pressed: not yet */
svPointer=false;zoomFrame=7;tick();out.push(drawn);  /* still gliding */
zoomFrame=0;tick();out.push(drawn,timers.length,stage.scrollTop);
zoomRest();out.push(drawn);                     /* nothing is carried */
console.log(JSON.stringify(out));
""")
    assert got == [0, 0, 1, 0, 300, 1]
    # a render of a layer sets it down first
    render = lift_fn(src, "renderAnnots")
    assert "if(layer._carry) zoomSetDown(layer);" in render[:400]


def test_the_scroll_views_pictures_are_carried_and_then_laid_out():
    got = _run(_deck(), ["svFit"], """
var zoomMoving=true,pageRoom=null,svW=1000,svH=562,pres={slides:[{},{}]};
function slot(){var pg={dataset:{pw:'2000'},style:{zoom:'0.4000',transform:''}};
  return {el:{style:{},firstElementChild:pg},pg:pg};}
""", """
var s=slot();svFit(s,1);
var moving={zoom:s.pg.style.zoom,t:s.pg.style.transform,w:s.el.style.width};
zoomMoving=false;svFit(s,1);
console.log(JSON.stringify({moving:moving,
  rest:{zoom:s.pg.style.zoom,t:s.pg.style.transform}}));
""")
    assert got["moving"] == {"zoom": "0.4000", "t": "scale(1.25000)",
                             "w": "1000px"}
    assert got["rest"] == {"zoom": "0.5000", "t": ""}


_MARKS = """
var made=0,put=0,taken=0,layer={kids:[],appendChild:function(n){
  put++;layer.kids.push(n);return n;}};
function El(){this.style={};this.className='';this.textContent='';}
El.prototype.remove=function(){taken++;var me=this;
  layer.kids=layer.kids.filter(function(k){return k!==me;});};
var document={createElement:function(){made++;return new El();}};
function $$(sel,l){var want=sel.split('.').filter(Boolean);
  return l.kids.filter(function(n){var has=n.className.split(' ');
    return want.every(function(c){return has.indexOf(c)>=0;});});}
function gapMm(v){return v.toFixed(1)+' mm';}
"""


def test_a_drag_moves_the_guides_it_drew():
    got = _run(_deck(), ["dragMark", "isPageLine", "drawSnapGuides"],
               _MARKS, """
for(var i=0;i<40;i++) drawSnapGuides(layer,20+i/4,null);
var line=layer.kids[0],along={made:made,put:put,taken:taken,
  at:line.style.left,cls:line.className};
drawSnapGuides(layer,50,10);
var both=layer.kids.map(function(n){return n.className;}),same=layer.kids[0]===line;
drawSnapGuides(layer,null,null);
console.log(JSON.stringify({along:along,both:both,same:same,
  left:layer.kids.length}));
""")
    assert got["along"] == {"made": 1, "put": 1, "taken": 0,
                            "at": "29.75%", "cls": "snapline snap-v"}
    # the same line, now on the page's own middle, and one across
    assert got["both"] == ["snapline snap-v snap-page", "snapline snap-h"]
    assert got["same"] is True and got["left"] == 0


def test_a_drag_moves_the_gap_bars_it_drew():
    got = _run(_deck(), ["dragMark", "drawGapMarks"], _MARKS, """
var two=function(d){return [{a:10,b:20+d,at:50,horiz:true},
  {a:30,b:40+d,at:50,horiz:true,ref:true}];};
for(var i=0;i<30;i++) drawGapMarks(layer,two(i/10));
var n={made:made,taken:taken,kids:layer.kids.length,
  say:layer.kids.map(function(k){return k.textContent;})};
drawGapMarks(layer,[{a:5,b:9,at:20,horiz:false}]);
var one=layer.kids.map(function(k){return k.className;});
drawGapMarks(layer,[]);
console.log(JSON.stringify({n:n,one:one,left:layer.kids.length}));
""")
    assert got["n"]["made"] == 4 and got["n"]["taken"] == 0
    assert got["n"]["kids"] == 4
    assert got["n"]["say"] == ["", "12.9 mm", "", "12.9 mm"]
    assert got["one"] == ["snapgap", "dragtag snapgap-lab"]
    assert got["left"] == 0


def test_steps_in_a_row_fit_the_ribbon_once():
    got = _run(_deck(), ["ribbonFitOnce", "ribbonFitRelease"], """
var ribbonFitHold=false,ribbonFitOwed=false,ribbonFitLater=false,fits=0;
function fitEditRibbon(){
  if(ribbonFitHold){ribbonFitOwed=true;return;}
  fits++;}
""", """
var got=ribbonFitOnce(function(){
  fitEditRibbon();
  ribbonFitOnce(fitEditRibbon);   /* a step that is such a row itself */
  fitEditRibbon();return 'done';});
var one=fits;
ribbonFitOnce(function(){});
var none=fits;
try{ribbonFitOnce(function(){fitEditRibbon();throw new Error('x');});}catch(e){}
console.log(JSON.stringify([got,one,none,fits,ribbonFitHold]));
""")
    # one for the row, none for a row that asked for none, and a step that
    # throws does not leave the ribbon held
    assert got == ["done", 1, 1, 2, False]


_CARDS = """
var log=[];
function El(name,cls,over){var c=cls.slice();this.name=name;this.over=over;
  this.parentNode={insertBefore:function(n){log.push('w');}};
  this.classList={contains:function(x){return c.indexOf(x)>=0;},
    toggle:function(x,on){log.push('w');
      c=c.filter(function(y){return y!==x;});if(on) c.push(x);}};
  this.has=function(x){return c.indexOf(x)>=0;};}
Object.defineProperty(El.prototype,'scrollHeight',{get:function(){
  log.push('r');return this.over?300:100;}});
Object.defineProperty(El.prototype,'clientHeight',{get:function(){return 100;}});
El.prototype.remove=function(){log.push('w');};
function jnEl(t,c,x){return {say:x};}
function card(over,ht,was){
  var b=new El('b',was&&!ht?['is-cut']:[],over),w=new El('w',[],over),
    s=was?new El('s',[],0):null;
  return {b:b,w:w,classList:{contains:function(){return !!ht;}},
    querySelector:function(q){return q==='.jn-body'?b:q==='.jn-words'?w:s;}};}
"""


def test_every_note_is_measured_before_any_is_written_to():
    got = _run(_deck(), ["jnCutSay"], _CARDS, """
var cs=[card(true,false,false),card(false,false,true),card(true,true,false),
  card(false,false,false),card(true,false,true)];
jnCutSay(cs);
console.log(JSON.stringify({log:log.join(''),
  body:cs.map(function(c){return c.b.has('is-cut');}),
  words:cs.map(function(c){return c.w.has('is-cut');})}));
""")
    # what last time left comes off, then every card is read, then written
    assert "r" in got["log"]
    first, last = got["log"].index("r"), got["log"].rindex("r")
    assert set(got["log"][first:last + 1]) == {"r"}
    assert got["body"] == [True, False, False, False, True]
    assert got["words"] == [False, False, True, False, False]


def test_a_notes_grid_is_measured_empty():
    """A card's width is worked out from its grid's, so the grids are
    measured before the cards are in them."""
    got = _run(_deck(), ["gridsFill"], """
var log=[],list={};
function G(n){this.n=n;this._in={n:n};}
Object.defineProperty(G.prototype,'clientWidth',{get:function(){
  log.push('measure '+this.n);return 900;}});
G.prototype.appendChild=function(c){log.push('fill '+c.n);};
var a=new G('a'),b=new G('b'),c=new G('c');c._in=null;
function $$(){return [a,b,c];}
""", """
gridsFill();var once=log.slice();gridsFill();
console.log(JSON.stringify({once:once,all:log.length,w:[a._W,b._W]}));
""")
    assert got == {"once": ["measure a", "measure b", "fill a", "fill b"],
                   "all": 4, "w": [900, 900]}


def test_one_saved_file_is_copied_not_the_library():
    """Asked for by name, a saved file is found among the rest and only it
    is copied: a copy of every saved file for each row of a list is what
    made a project slow to open."""
    got = _run(_deck(), ["savedByName", "savedRawByName"], """
var copies=0;
function deep(o){copies++;return JSON.parse(JSON.stringify(o));}
var mine={name:'A',slides:[1]},
  nb1={name:'A',origin:'one.ipynb',slides:[2]},
  nb2={name:'B',origin:'one.ipynb',slides:[3]},
  nb3={name:'A',origin:'one.ipynb',slides:[4]};
var projectPres=[mine],nbPres=[nb1,nb2,nb3];
""", """
var out={own:savedByName('A')===mine,copiesOwn:copies};
var t=savedByName('A (one.ipynb)'),b=savedByName('B');
out.twin=t;out.b=b;out.copies=copies;out.same=b===nb2;
out.none=savedByName('C');
console.log(JSON.stringify(out));
""")
    # the project's own record is the record itself; a notebook's is a copy,
    # called what the lists call it
    assert got["own"] is True and got["copiesOwn"] == 0
    assert got["twin"] == {"name": "A (one.ipynb)", "origin": "one.ipynb",
                           "slides": [2]}
    assert got["b"]["slides"] == [3] and got["same"] is False
    assert got["copies"] == 2 and got["none"] is None
