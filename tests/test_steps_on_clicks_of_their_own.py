"""Other things on clicks between two of the steps an object turns into
(47c, 47f), run in Node with no page: the list of clicks with every run of
steps opened (timelineAll), what is written back from it (`at` on the first
step of each click, or none where they are a run again), and how a click is
moved, by the pane and by the Story."""

from __future__ import annotations

from helpers_chart_steps import chart
from helpers_clicks import clicks

FADE = {"type": "fade"}
SEE = """
/* the list the pane has, each claim as what:kind and which of them */
function see(s,l){return (l||timelineAll(s).tl).map(function(c){
  return c.map(function(q){return (s.annots[q.i].oid||q.i)+':'+q.k
    +(q.j==null?'':q.j);}).sort().join('+');});}
/* what each step says it is on */
function ats(s){var o={};s.annots.forEach(function(a){
  if(a.states) o[a.oid]=a.states.map(function(x){
    return x.at==null?null:x.at;});});return o;}
function runs(o){function names(l){return l.map(function(p){
    return p.a.oid+(p.open?' open':'');});}
  function all(m){var r={};Object.keys(m).forEach(function(k){
    r[k]=names(m[k]);});return r;}
  return {pre:all(o.pre),anch:all(o.anch),tail:names(o.tail)};}
"""


def tl(expr, *annots, **k):
    return clicks(expr, pre=SEE, s={"annots": [dict(a) for a in annots]}, **k)


def turns(oid, *states, order=None, **k):
    """a chart that turns into each of them"""
    a = chart(states=[dict(s) for s in states], **k)
    a["oid"] = oid
    if order is not None:
        a["anim"] = {**FADE, "order": order, **a.get("anim", {})}
    return a


def words(oid, order=None, text="x", **k):
    a = {"k": "text", "oid": oid, "text": text, **k}
    if order is not None:
        a["anim"] = {**FADE, "order": order}
    return a


def book(oid, n=3, order=None, **k):
    a = {"k": "flip", "oid": oid, "fid": "f" + oid,
         "frames": [{"src": "x"}] * n, **k}
    if order is not None:
        a["anim"] = {**FADE, "order": order}
    return a


LINE, PIE, RED = {"ct": "line"}, {"ct": "pie"}, {"title": "Red"}


def test_a_run_of_steps_is_a_click_each_in_the_list():
    s = (turns("c", LINE, PIE, order=0), words("w", 1))
    assert tl("see(s)", *s) == ["c:in", "c:step0", "c:step1", "w:in"]
    # they are the stops they were before anything opened them
    assert tl("[flipPlan(s).turns,flipPlan(s).stop,timelineAll(s).stop]",
              *s) == [{"0": [1, 2]}, [0, 3], [0, 1, 2, 3]]
    # one there from the start changes after everything else, and one that
    # leaves then, before it does
    assert tl("see(s)", turns("c", LINE, PIE), words("w", 0)) == [
        "w:in", "c:step0", "c:step1"]
    assert tl("see(s)", turns("c", LINE, PIE, out=1), words("w", 0)) == [
        "w:in", "c:step0", "c:step1", "c:out"]


def test_what_is_a_run_still_is_kept_out_of_the_list():
    # a chart's own series come before it turns into anything
    s = turns("c", LINE, order=0)
    s["anim"]["by"] = "series"
    assert tl("[see(s),runs(timelineAll(s)).anch,timelineAll(s).stop]", s) == [
        ["c:in", "c:step0"], {"0": ["c open"]}, [0, 3]]
    # a flip book's pages on the same click: what is before them in the show
    # stays a run, for no list of clicks could say it
    assert tl("[see(s),runs(timelineAll(s)).anch]",
              turns("c", LINE, order=0), book("f", order=0)) == [
        ["c:in+f:in"], {"0": ["c", "f"]}]
    assert tl("[see(s),runs(timelineAll(s)).anch]",
              book("f", order=0), turns("c", LINE, order=0)) == [
        ["c:in+f:in", "c:step0"], {"0": ["f"]}]


def test_only_what_comes_between_two_steps_is_written_down():
    s = (turns("c", LINE, PIE, order=0), words("w", 1))
    put = ("(timelineWrite(s,tlMove(timelineAll(s).tl,3,0,{},'before')),"
           "[see(s),ats(s),s.annots[1].anim.order])")
    assert tl(put.format(2), *s) == [
        ["c:in", "c:step0", "w:in", "c:step1"], {"c": [1, 3]}, 2]
    assert tl(put.format(1), *s) == [
        ["c:in", "w:in", "c:step0", "c:step1"], {"c": [2, 3]}, 1]
    # after both it is a run: nothing is said of the clicks
    back = put.format(2)[:-1] + (
        ",timelineWrite(s,tlMove(timelineAll(s).tl,2,0,3,'after')),"
        "[see(s),ats(s)])")
    assert tl(back, *s) == [["c:in", "c:step0", "c:step1", "w:in"],
                            {"c": [None, None]}]
    # and a run nobody has moved is never given any
    assert tl("(timelineWrite(s,timelineAll(s).tl),ats(s))", *s) == {
        "c": [None, None]}


def test_the_steps_come_in_their_own_order():
    """each click is the next of them, whatever orders are written down"""
    a = turns("c", {**LINE, "at": 5}, {**PIE, "at": 2}, order=0)
    assert tl("[see(s),flipPlan(s).turns]", a, words("w", 3)) == [
        ["c:in", "c:step0", "w:in", "c:step1"], {"0": [1, 3]}]
    # one that names none has a click of its own straight after the one
    # before it, and the first one, before the rest
    a = turns("c", {**LINE, "at": 1}, PIE, {**RED, "at": 3}, order=0)
    assert tl("see(s)", a, words("w", 2)) == [
        "c:in", "c:step0", "c:step1", "w:in", "c:step2"]
    a = turns("c", LINE, {**PIE, "at": 2}, order=0)
    assert tl("see(s)", a, words("w", 1)) == [
        "c:in", "w:in", "c:step0", "c:step1"]
    # what is no number says nothing
    a = turns("c", {**LINE, "at": "soon"}, {**PIE, "at": -3}, order=0)
    assert tl("[see(s),stepSplit(s.annots[0])]", a) == [
        ["c:in", "c:step0", "c:step1"], False]


def test_two_steps_put_on_one_click_are_joined():
    a = turns("c", LINE, PIE, order=0)
    got = tl("(timelineWrite(s,tlMove(timelineAll(s).tl,2,0,1,'with')),"
             "[see(s),s.annots[0].states])", a, words("w", 1))
    assert got == [["c:in", "c:step0", "w:in"], [LINE, {**PIE, "on": 1}]]


def test_a_step_is_after_the_object_and_before_it_goes():
    def move(c, to, how, *s):
        return tl(f"(timelineWrite(s,tlMove(timelineAll(s).tl,{c},0,{to},"
                  f"'{how}')),see(s))", *s)
    s = (words("v", 0), turns("c", LINE, PIE, order=1, out=2), words("w", 3))
    assert tl("see(s)", *s) == ["v:in", "c:in", "c:step0", "c:step1",
                                "c:out", "w:in"]
    # before it is there, onto it, and after it is gone
    same = tl("see(s)", *s)
    assert move(2, 0, "before", *s) == same
    assert move(2, 1, "with", *s) == same
    assert move(3, 5, "after", *s) == same
    # it leaves sooner, and all it turns into comes before that
    assert move(4, 2, "before", *s) == same
    assert move(4, 0, "before", *s) == same
    # a flip book's pages too: the first page is not turned before anyone
    # has seen it
    s = (words("v", 0), book("f", order=1, pgAt=[2, 3]))
    assert tl("see(s)", *s) == ["v:in", "f:in", "f:page0", "f:page1"]
    assert move(2, 1, "before", *s) == tl("see(s)", *s)


def test_an_arrival_takes_its_steps_along():
    s = (turns("c", LINE, PIE, order=0), words("v", 1), words("w", 2))

    def moved(c, x, to, how, *s):
        return tl(f"see(s,tlMoveRun(timelineAll(s).tl,{c},{x},{to},'{how}'))",
                  *s)
    assert moved(0, 0, 3, "after", *s) == ["v:in", "c:in", "c:step0",
                                           "c:step1", "w:in"]
    # a whole click, as a card of the Story
    assert moved(0, "null", 4, "after", *s) == ["v:in", "w:in", "c:in",
                                                "c:step0", "c:step1"]
    assert moved(0, 0, 4, "with", *s) == ["v:in", "c:in+w:in", "c:step0",
                                          "c:step1"]
    # onto one of its own: it stays where it is
    assert moved(0, 0, 2, "after", *s) == tl("see(s)", *s)
    # only those that come straight after it
    s = (turns("c", {**LINE, "at": 1}, {**PIE, "at": 3}, order=0),
         words("v", 2), words("w", 4))
    assert moved(0, 0, 4, "after", *s) == ["v:in", "c:step1", "w:in", "c:in",
                                           "c:step0"]


def test_the_story_brings_the_steps_with_what_arrives():
    s = (words("v", 0), turns("c", LINE, PIE, order=1), words("w", 2))
    put = "see(s,storyPut(timelineAll(s).tl,{},[1],'in',{{}}))"
    assert tl(put.format(0), *s) == ["c:in+v:in", "c:step0", "c:step1",
                                     "w:in"]
    assert tl(put.format(4), *s) == ["v:in", "c:in+w:in", "c:step0",
                                     "c:step1"]
    # on the click it is on already, nothing moves
    assert tl(put.format(1), *s) == tl("see(s)", *s)


def test_edited_steps_stay_on_their_clicks():
    a = turns("c", {**LINE, "at": 1}, {**PIE, "at": 3}, order=0)
    s = (a, words("w", 2))

    def keep(fn, *s):
        return tl("(chsKeep(s,s.annots[0],function(){var t=s.annots[0]"
                  f".states;{fn}}}),[see(s),ats(s).c])", *s)
    # one more after the first is on a click straight after it; one more
    # after the last, after that
    assert keep("t.splice(1,0,{title:'A'});", *s) == [
        ["c:in", "c:step0", "c:step1", "w:in", "c:step2"], [1, 2, 4]]
    assert keep("t.push({title:'A'});", *s) == [
        ["c:in", "c:step0", "w:in", "c:step1", "c:step2"], [1, 3, 4]]
    # one out leaves the other where it was
    assert keep("t.splice(0,1);", *s) == [["c:in", "w:in", "c:step0"], [2]]
    assert keep("t.splice(1,1);", *s) == [["c:in", "c:step0", "w:in"],
                                          [None]]
    # what is only about the object comes before it is something else again
    m = {"k": "draw", "oid": "m", "mk": {"f": "circle", "on": "c"},
         "anim": {**FADE, "order": 2}}
    s = (a, {**words("w", 4)}, m)
    s[0]["states"] = [{**LINE, "at": 1}, {**PIE, "at": 3}]
    assert keep("t.splice(1,0,{title:'A'});", *s)[0] == [
        "c:in", "c:step0", "m:in", "c:step1", "c:step2", "w:in"]
    # its first ones, where there were none, follow it
    s = (turns("c", order=0), words("w", 1))
    assert keep("s.annots[0].states=[{ct:'line'},{ct:'pie'}];", *s) == [
        ["c:in", "c:step0", "c:step1", "w:in"], [None, None]]


def test_which_click_a_step_is_on_is_no_change_to_it():
    """steps that code made are still what it made"""
    a, b = [{**LINE, "at": 1}, {**PIE, "at": 3}], [LINE, PIE]
    assert clicks("[chcHashOf(a)===chcHashOf(b),chcHashOf(b)===chcHashOf("
                  "[b[1],b[0]])]", a=a, b=b) == [True, False]


def test_new_clicks_come_after_the_steps_that_name_theirs():
    a = turns("c", {**LINE, "at": 1}, {**PIE, "at": 7}, order=0)
    assert tl("nextAnimOrder(s)", a, words("w", 2)) == 8
    # a copy's clicks are as far apart as they were
    assert tl("(animOrders(s.annots,function(v){return v+10;}),"
              "[ats(s).c,s.annots[0].anim.order])", a) == [[11, 17], 10]


def test_in_a_show_that_skips_the_animations_they_are_a_run():
    s = (turns("c", {**LINE, "at": 1}, {**PIE, "at": 3}, order=0),
         words("w", 2), book("f", order=4, pgAt=[5, 6]))
    got = tl("(talkNoBuilds=1,mode='view',[flipPlan(s).count,"
             "flipPlan(s).turns,flipSplit(s.annots[2])])", *s)
    assert got == [4, {"0": [0, 1]}, False]


# --------------------------------------------------------------------------
# any slide, any move

ANY = r"""
/* the same numbers every time */
var seed=7;
function ri(n){seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff;
  return (seed>>>8)%n;}
function some(l){return l.slice(0,1+ri(l.length));}
function thing(i,n){
  return [{k:'text',text:'T'},{k:'text',text:'one\ntwo\nthree',by:'para'},
    {k:'chart',ct:'bar',cats:['a','b'],by:ri(3)?0:'series',
      series:[{name:'N',ys:[1,2]},{name:'S',ys:[2,3]}],
      states:some([{ct:'line'},{ct:'pie'},{title:'x'}])},
    {k:'rect',shape:'rect',w:10,h:10,
      states:some([{shape:'ellipse'},{shape:'star5'}])},
    {k:'flip',fid:'f'+i,frames:[{src:'a'},{src:'b'},{src:'c'}]},
    {k:'draw',pts:[],mk:{f:'circle',on:'o'+ri(n)}}][ri(6)];}
function anySlide(){
  var s={annots:[]},n=2+ri(4),on=[[],[],[],[],[]],i,a;
  function put(q){on[ri(on.length)].push(q);}
  for(i=0;i<n;i++){
    a=thing(i,n);a.oid='o'+i;s.annots.push(a);
    if(ri(4)||a.by) a.anim={type:'fade',order:0};
    if(a.anim&&a.by) a.anim.by=a.by;
    delete a.by;
    if(a.states&&a.states[1]&&!ri(4)) a.states[1].on=1;
    if(!ri(5)) a.out=0;
    if(!ri(6)) a.focus={at:0,fx:'glow'};
    if(!ri(6)&&a.k!=='draw')
      a.paths=[{at:0,k:'line',pts:[[0,0],[5,5]]}];
  }
  s.annots.forEach(function(a,i){
    var n=a.anim?pieceCount(a):0,j;
    if(n>1) for(j=0;j<n;j++) put({i:i,k:'p',j:j});
    else if(n) put({i:i,k:'in'});
    if(a.out!=null) put({i:i,k:'out'});
    if(a.focus) put({i:i,k:'focus',j:0});
    if(a.paths) put({i:i,k:'path',j:0});});
  timelineWrite(s,on.filter(function(c){return c.length;}));
  return s;
}
/* the runs a list leaves as runs: {an object's number: 1}, and their stops */
function closed(all){
  var on={},n=0;
  [all.pre,all.anch,{t:all.tail}].forEach(function(m){
    Object.keys(m).forEach(function(k){m[k].forEach(function(p){
      n+=p.open?chsLead(p.a):stopsFor(all.s,p.a);
      if(!p.open) on[p.i]=1;});});});
  return {on:on,n:n};
}
/* a list with no word of those, nor which step or page each claim is: they
   go in their own order, whatever was moved */
function said(l,not){
  return l.map(function(c){
    var had={};
    return c.filter(function(q){
      var again=q.k==='step'&&had[q.i];
      if(q.k==='step') had[q.i]=1;
      return !again&&!(q.k==='step'&&not[q.i]);
    }).map(function(q){return q.i+q.k+(/^(step|page)$/.test(q.k)||q.j==null
      ?'':q.j);}).sort().join('+');
  }).filter(function(c){return c;}).join(' ');
}
/* what has clicks of its own, whatever their numbers are */
function split(s){return JSON.stringify(s.annots.map(function(a){
  return [flipSplit(a)].concat((a.states||[]).map(function(x){
    return x.at!=null;}));}));}
/* what is wrong with a slide: nothing */
function wrong(s){
  var all=timelineAll(s),x=JSON.parse(JSON.stringify(s)),w=[],y;
  all.s=s;
  if(all.tl.length+closed(all).n!==flipPlan(s).count) w.push('count');
  if(all.stop.some(function(v,i){return i&&v<=all.stop[i-1];}))
    w.push('order');
  timelineWrite(x,all.tl);
  if(tlSeen(x)!==tlSeen(s)) w.push('written back, the show is another');
  if(split(x)!==split(s)) w.push('written back, a run is none any more');
  y=JSON.stringify(x);
  timelineWrite(x,timelineAll(x).tl);
  if(JSON.stringify(x)!==y) w.push('written back twice, it changed again');
  return w;
}
var bad=[],moves=0,apart=0;
for(var t=0;t<400&&!bad.length;t++){
  var s=anySlide(),w=wrong(s);
  if(w.length) bad.push([w,s]);
  for(var m=0;m<8&&!bad.length;m++){
    var all=timelineAll(s),tl=all.tl;
    if(!tl.length) break;
    var c=ri(tl.length),to=ri(tl.length),how=['before','with','after'][ri(3)];
    if(how==='with'&&to===c) continue;
    var was=JSON.stringify(s),not=closed((all.s=s,all)).on;
    var next=(ri(2)?tlMoveRun:tlMove)(tl,c,ri(tl[c].length),to,how);
    var want=tlRight(next,mkTies(s));
    timelineWrite(s,next);
    moves++;
    if(s.annots.some(stepSplit)) apart++;
    var got=timelineAll(s);got.s=s;
    var out=closed(got).on;
    Object.keys(out).forEach(function(i){not[i]=1;});
    w=wrong(s);
    if(said(want,not)!==said(got.tl,not)) w.push('moved to another place');
    if(w.length) bad.push([w,JSON.parse(was),[c,to,how],s]);
  }
}
"""


def test_whatever_is_moved_the_list_the_show_and_the_file_agree():
    """any slide of bullets, charts, shapes, books and marks, and any click
    of it taken anywhere: the show has the clicks the list says, a click goes
    where it was put or as near as it may, and writing the list back again
    changes nothing"""
    got = clicks("{bad:bad,moves:moves,apart:apart}", pre=ANY)
    assert not got["bad"], got["bad"][0]
    # (and they were slides worth trying)
    assert got["moves"] > 2000 and got["apart"] > 200, got
