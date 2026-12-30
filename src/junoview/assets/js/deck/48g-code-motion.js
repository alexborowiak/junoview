/* 48g-code-motion.js: a move, which is how an object goes about as worked
   out by code: run, read and kept.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Moves ----
     A motion path of kind `code` (48e): the object carries the code that
     moves it, and what the code said. The code is one function,

       frame(t, o)

     asked where the object is at moments from the start (t is 0) to the
     end (1). It answers with any of x, y, turn, scale, scaleX, scaleY and
     opacity. Most are picked from a gallery (48g2) and set with sliders
     (48k); the code is there for who wants it (48g3, the pane).

     The code runs once, on Run, and never in a show. It runs where a code
     box's does (53c: a worker in a sandboxed frame with no origin of the
     app's), and what comes back is read as numbers and kept on the object
     (`pts` and `tr`). Everything that plays a path plays those: the show, a
     saved page, the presenter's copy. So a presentation someone sends moves
     without running anything of theirs, one written in Python presents with
     no Python, and a movement made of random numbers is the same each time.

     p = {at, k:'code', lang, src, eg, g, in, pts, tr, dur, ease, back, rep,
     dl, after}: `lang` is `javascript` or `python`, `src` the code, `eg` the
     move of the gallery it began as. Objects given one together share `g`,
     and are worked out together again when one of them is changed. `in`, and
     the object's entrance is the move's: it is not there before it. */

  /* ---- The code, run and read (pure: tests/test_code_motion.py) -------- */
  var CDM_KEYS=['x','y','turn','scaleX','scaleY','opacity'];
  var CDM_MARK='@@junoview-motion:';
  /* how many moments: 30 a second, within what a file should carry */
  function cdmCount(dur){
    return Math.max(31,Math.min(481,Math.round(mopNum(dur,2,0.1,60)*30)+1));
  }
  /* What is run after the code: it asks frame() for every moment of every
     object and prints the answers as JSON on a line of its own. Both are
     text, since they run in another realm. A name it cannot use is said
     rather than ignored, or a typing slip would look like an animation that
     does nothing. */
  var CDM_JS=[
    ';(function(J){',
    'if(typeof frame!=="function")',
    '  throw new Error("Write a function called frame: function frame(t, o) { return { x: 20 * t }; }");',
    'var K=J.keys,NO={x:0,y:0,turn:0,scaleX:1,scaleY:1,opacity:1};',
    'var every=J.on.map(function(b){return {x:b.x,y:b.y,w:b.w,h:b.h};});',
    'function num(v,k,t){var n=typeof v==="boolean"?NaN:Number(v);',
    '  if(v===null||!isFinite(n)) throw new Error(k+" is not a number at t = "+Number(t.toFixed(3))+": "+String(v));',
    '  return Number(n.toFixed(4));}',
    'var all=J.on.map(function(b){var rows=[];',
    '  for(var i=0;i<J.count;i++){',
    '    var t=i/(J.count-1),o=Object.assign({},b,{all:every.slice(),dur:J.dur,time:t*J.dur,aspect:J.aspect});',
    '    var v=frame(t,o);',
    '    if(Array.isArray(v)) v={x:v[0],y:v[1]};',
    '    if(!v||typeof v!=="object") throw new Error("frame returned "+String(v)+" at t = "+Number(t.toFixed(3))+". Return something like { x: 20, y: 0 }");',
    '    Object.keys(v).forEach(function(k){if(K.indexOf(k)<0&&k!=="scale")',
    '      throw new Error("frame returned \\""+k+"\\". It can return x, y, turn, scale, scaleX, scaleY and opacity");});',
    '    rows.push(K.map(function(k){',
    '      if(v[k]!==undefined) return num(v[k],k,t);',
    '      if(v.scale!==undefined&&k.indexOf("scale")===0) return num(v.scale,"scale",t);',
    '      return NO[k];}));',
    '  }return rows;});',
    'console.log(J.mark+JSON.stringify(all));',
    '})('].join('\n');
  var CDM_PY=[
    'def _jv_motion(J):',
    '    import inspect, json, math, sys, types',
    '    f = globals().get("frame")',
    '    if not callable(f):',
    '        raise NameError("Write a function called frame: def frame(t, o): return dict(x=20 * t)")',
    '    K = J["keys"]',
    '    no = dict(x=0, y=0, turn=0, scaleX=1, scaleY=1, opacity=1)',
    '    def num(v, k, t):',
    '        try:',
    '            n = float("nan") if v is None or isinstance(v, (bool, str)) else float(v)',
    '        except (TypeError, ValueError):',
    '            n = float("nan")',
    '        if not math.isfinite(n):',
    '            raise ValueError("%s is not a number at t = %g: %r" % (k, round(t, 3), v))',
    '        return round(n, 4)',
    '    try:                    # def frame(t) will do',
    '        two = bool(inspect.signature(f).bind(0, None))',
    '    except Exception:',
    '        two = False',
    '    box = types.SimpleNamespace',
    '    every = [box(x=b["x"], y=b["y"], w=b["w"], h=b["h"]) for b in J["on"]]',
    '    out = []',
    '    for b in J["on"]:',
    '        rows = []',
    '        for i in range(J["count"]):',
    '            t = i / (J["count"] - 1)',
    '            o = box(all=list(every), dur=J["dur"], time=t * J["dur"], aspect=J["aspect"], **b)',
    '            v = f(t, o) if two else f(t)',
    '            if isinstance(v, (tuple, list)) and len(v) == 2:',
    '                v = dict(x=v[0], y=v[1])',
    '            if not isinstance(v, dict):',
    '                raise TypeError("frame returned %r at t = %g. Return something like dict(x=20, y=0)" % (v, round(t, 3)))',
    '            for k in v:',
    '                if k not in K and k != "scale":',
    '                    raise ValueError("frame returned %r. It can return x, y, turn, scale, scaleX, scaleY and opacity" % (k,))',
    '            rows.append([num(v[k], k, t) if k in v',
    '                         else num(v["scale"], "scale", t) if "scale" in v and k.startswith("scale")',
    '                         else no[k] for k in K])',
    '        out.append(rows)',
    '    getattr(sys.stdout, "whole", print)(chr(10) + J["mark"] + json.dumps(out))',
    '_jv_motion(__import__("json").loads('].join('\n');
  function cdmProgram(lang,src,job){
    var j={keys:CDM_KEYS,mark:job.mark||CDM_MARK,count:job.count,dur:job.dur,
      aspect:job.aspect,on:job.on};
    /* JSON in a string is a Python string too: no escape of one means
       something else in the other */
    return String(src)+'\n\n'+(lang==='python'
      ?CDM_PY+JSON.stringify(JSON.stringify(j))+'))'
      :CDM_JS+JSON.stringify(j)+');');
  }
  /* What a run printed, as {ans, said}: the answer, which follows `mark` on
     a line of its own, and whatever the code printed itself. An error's
     lines past the `lines` of the code are this file's and nobody's to
     read, so they are left out. */
  function cdmSaid(out,mark,lines){
    var said=[],ans=null,ours=false;
    String(out||'').split('\n').forEach(function(l){
      var at=/^\s+File "<code box>", line (\d+)/.exec(l);
      if(at&&+at[1]>lines) return;
      if(at) ours=true;
      l=l.replace(/ \(line (\d+)\)$/,function(m,k){return +k>lines?'':m;});
      if(l.indexOf(mark)!==0){said.push(l);return;}
      try{ans=JSON.parse(l.slice(mark.length));}catch(e){ans=null;}
    });
    if(!ours) said=said.filter(function(l){return !/^Traceback \(/.test(l);});
    return {ans:ans,said:said.join('\n').replace(/\n+$/,'')};
  }
  /* ...and as {rows, said}: the answers for `n` objects, held to being
     numbers. rows is null when they are not there. */
  function cdmRead(out,n,count,lines){
    var got=cdmSaid(out,CDM_MARK,lines),rows=got.ans;
    var ok=Array.isArray(rows)&&rows.length===n&&rows.every(function(r){
      return Array.isArray(r)&&r.length===count&&r.every(function(v){
        return Array.isArray(v)&&v.length===CDM_KEYS.length
          &&v.every(function(x){
            return typeof x==='number'&&isFinite(x);});});});
    return {rows:ok?rows:null,said:got.said};
  }
  /* One object's answers as a path keeps them, {pts, tr}. What never
     changed from how the object is anyway is not kept. */
  function cdmTrack(rows){
    function lim(v,lo,hi,d){return +Math.max(lo,Math.min(hi,v)).toFixed(d);}
    var pts=rows.map(function(r){
      return [lim(r[0],-1000,1000,2),lim(r[1],-1000,1000,2)];});
    var tr={};
    [['turn',2,-36000,36000,1],['sx',3,-50,50,3],['sy',4,-50,50,3],
     ['op',5,0,1,3]].forEach(function(c){
      var col=rows.map(function(r){return lim(r[c[1]],c[2],c[3],c[4]);});
      if(col.some(function(v){return v!==MOP_TR[c[0]];})) tr[c[0]]=col;
    });
    return Object.keys(tr).length?{pts:pts,tr:tr}:{pts:pts};
  }

  /* ---- Whose it is ----
     An edit and a run both outlive the selection they began on (Python is
     downloaded the first time), so each names what it is for, {s, sid,
     on: [[object's id, its path's place], ...]}, and looks it up again when
     it has something to write. */
  var cdmLang='javascript';
  function cdmIsMove(o){return o.p.k==='code';}
  /* an object's move, {j, p}: the one looked at, or its first */
  function cdmOf(a){
    var mine=animPaths(a).filter(cdmIsMove);
    return mine.filter(function(o){return o.j===mopAt[a.oid];})[0]
      ||mine[0]||null;
  }
  function cdmSel(t){return t?cdmOf(t.a):null;}
  /* the selected objects' moves, and those they were given together with */
  function cdmFor(t){
    ensureOids(t.s);
    var on=[],g={},mine={};
    t.idxs.forEach(function(i){
      var a=t.s.annots[i],o=a&&cdmOf(a);
      if(!o) return;
      mine[a.oid+':'+o.j]=1;
      if(o.p.g) g[o.p.g]=1;});
    (t.s.annots||[]).forEach(function(a){
      animPaths(a).filter(cdmIsMove).forEach(function(o){
        if(mine[a.oid+':'+o.j]||g[o.p.g]) on.push([a.oid,o.j]);});});
    return {s:t.s,sid:t.s.sid,on:on};
  }
  function cdmSlide(w){
    var hit=null;
    ((pres&&pres.slides)||[]).forEach(function(s){
      if(!hit&&(s===w.s||(w.sid&&s.sid===w.sid))) hit=s;});
    return hit;
  }
  /* [{a, i, j, p}], those that are still there */
  function cdmFind(w){
    var s=w&&cdmSlide(w),out=[];
    if(s) w.on.forEach(function(q){
      (s.annots||[]).forEach(function(a,i){
        var p=a&&a.oid===q[0]&&Array.isArray(a.paths)?a.paths[q[1]]:null;
        if(p&&p.k==='code') out.push({a:a,i:i,j:q[1],p:p});});});
    return out;
  }
  /* PURE. Objects with their boxes, [{r: {x, y, w, h}}], in the order they
     stand in: from the left, or from the top when they are more above each
     other than side by side */
  function cdmRow(on,asp){
    var ms=on.map(function(o){
      return [(o.r.x+o.r.w/2)*asp,o.r.y+o.r.h/2].map(Math.round);});
    function wide(c){
      var v=ms.map(function(m){return m[c];});
      return Math.max.apply(null,v)-Math.min.apply(null,v);}
    var c=on.length&&wide(1)>wide(0)?1:0;
    return on.map(function(o,n){return [ms[n][c],ms[n][1-c],n,o];})
      .sort(function(p,q){return p[0]-q[0]||p[1]-q[1]||p[2]-q[2];})
      .map(function(v){return v[3];});
  }

  /* where they go, each from its own place, as one line of an <svg> */
  function cdmWays(t,layer){
    return cdmFind(cdmFor(t)).map(function(o){
      var r=annotRectPct(layer,t.s,o.i),b=mopBase(o.a,o.j);
      return r?mopD(o.p,1,1,(r.l+r.r)/2+b[0],(r.t+r.b)/2+b[1]):'';
    }).join(' ');
  }

  /* ---- Given and taken ----
     A move that brings its object in is the object's entrance: one click,
     one row in the Order list, and off together. */
  function cdmIn(a){
    return a&&a.anim&&(a.paths||[]).filter(function(p){
      return p&&p.in&&mopOk(p);})[0]||null;
  }
  function cdmBring(a,p,at){
    p.in=1;p.at=at;
    a.anim=Object.assign(a.anim||{},{type:'appear',order:at});
    delete a.anim.parts;delete a.anim.dur;
  }
  /* it is not the entrance any more, so there is none */
  function cdmBringNot(a,p){
    if(!p.in) return;
    delete p.in;
    if(a.anim&&a.anim.type==='appear') delete a.anim;
  }
  /* an object's entrance is taken off */
  function animGoes(a){
    delete a.anim;
    if(!Array.isArray(a.paths)) return;
    a.paths=a.paths.filter(function(p){return !(p&&p.in);});
    if(!a.paths.length) delete a.paths;
    delete mopAt[a.oid];
  }
  /* PURE. A move as it is picked for objects in these boxes: one that would
     take them off the near side of the slide goes the other way */
  function cdmFit(src,lang,e,boxes){
    var k=knobsOf(src,lang).filter(function(x){return x.name===e[5].flip;})[0];
    if(!k||!boxes.length) return src;
    var c=e[5].flip==='high'?['y','h']:['x','w'],mid=boxes.reduce(function(n,b){
      return n+b[c[0]]+b[c[1]]/2;},0)/boxes.length;
    return mid>(c[0]==='y'?60:58)?knobSet(src,lang,k.name,-k.value):src;
  }
  /* A move of the gallery, on the selection: in place of the one looked at,
     and of the ones that go with it, or a new one on a click of its own.
     One undo step, made when its run is over. `o`: {at, after, lang}, the
     click a new one goes on, how long after it, and the language. With no
     click it goes on one of its own: the last, or before what it is on
     turns into its next step. */
  function cdmTake(e,fresh,o){
    var t=mopSel(),lang=o&&o.lang||cdmLang; if(!t) return;
    if(typeof histSettle==='function') histSettle();
    ensureOids(t.s);
    var at=o&&o.at!=null?o.at:nextAnimOrder(t.s),on=[],seen={},
      had=!fresh&&!!cdmSel(t);
    if(had) cdmFind(cdmFor(t)).forEach(function(o){
      seen[o.a.oid]=1;on.push(o);});
    t.idxs.forEach(function(i){
      var a=t.s.annots[i],p;
      if(!mopMovable(a)||seen[a.oid]) return;
      if(!Array.isArray(a.paths)) a.paths=[];
      /* what comes in comes in once */
      if(e[5].in) p=cdmIn(a);
      if(!p){
        p={at:had?on[0].p.at:at,k:'code',pts:[[0,0],[0,0]],ease:'linear'};
        if(!had&&o&&o.after) p.after=o.after;
        a.paths.push(p);
      }
      on.push({a:a,i:i,j:a.paths.indexOf(p),p:p});
    });
    if(!on.length) return;
    var g=on.length>1?'m'+Math.random().toString(36).slice(2,8):'',
      src=cdmFit(cdmEgSrc(e,lang),lang,e,cdmBoxes(t.s,on));
    if(e[5].in) at=cdmDoor(t.s,on,had?on[0].p.at:at);
    on.forEach(function(o){
      var p=o.p;
      p.lang=lang;p.src=src;p.eg=e[0];p.ease='linear';
      mopPut(p,'dur',e[3]);mopPut(p,'rep',e[4]);
      mopPut(p,'back',e[5].back?1:0);
      if(g) p.g=g; else delete p.g;
      if(e[5].in) cdmBring(o.a,p,at); else cdmBringNot(o.a,p);
      mopAt[o.a.oid]=o.j;
    });
    if(!had&&!e[5].in&&!(o&&o.at!=null)) chsBefore(t.s,on.map(function(q){
      return q.i;}),function(x){return x.k==='path'&&on.some(function(q){
        return q.i===x.i&&q.j===x.j;});});
    cdmRun({s:t.s,sid:t.s.sid,on:on.map(function(o){return [o.a.oid,o.j];})});
  }
  /* The click on which a move brings them in: the one the first of them
     arrives on, or one of its own before anything else they do */
  function cdmDoor(s,on,at){
    var first=Infinity;
    on.forEach(function(o){
      if(o.a.anim) at=Math.min(at,o.a.anim.order||0);});
    on.forEach(function(o){
      if(o.a.anim) return;
      animOrders([Object.assign({},o.a,{paths:(o.a.paths||[]).filter(
        function(p){return p!==o.p;}).map(function(p){
          return Object.assign({},p);}),
        focus:o.a.focus&&deep(o.a.focus)})],function(v){
          first=Math.min(first,v);return v;});});
    if(first>at) return at;
    animOrders(s.annots,function(v){return v<first?v:v+1;});
    return first;
  }
  /* taken off: the ones selected, and what they brought with them */
  function cdmOff(){
    var t=mopSel(),o=cdmSel(t);
    if(o) mopRemove(o.j);
  }

  /* ---- Run ----
     cdmJob is the run going on, or the last one: {w, id, lang, busy, look,
     ok, t}. One at a time, and the latest asked for after it (cdmAsk), so a
     slider that is dragged is never behind by more than one. */
  var cdmJob=null,cdmNext=null;
  function cdmStop(){
    var J=cdmJob,R=J&&J.busy&&cbRunners[J.lang];
    cdmNext=null;
    if(R&&R.jobs[J.id]) cbRunnerStop(R,J.id,'Stopped.');
  }
  /* `look`: only to see where it would go; nothing is kept as an edit */
  function cdmAsk(w,look){
    cdmNext={w:w,look:!!look};
    if(!(cdmJob&&cdmJob.busy)) cdmGo();
  }
  function cdmGo(){
    var n=cdmNext;
    cdmNext=null;
    if(n) cdmRun(n.w,n.look);
  }
  /* where each object is as its move begins: its own place, or where the
     path before it left it */
  function cdmBoxes(s,on){
    var layer=stage&&stage.querySelector('.annot-layer');
    return on.map(function(o){
      var a=o.a,r=(layer&&annotRectPct(layer,s,o.i))
        ||{l:a.x||0,t:a.y||0,r:(a.x||0)+(a.w||0),b:(a.y||0)+(a.h||0)},
        b=mopBase(a,o.j);
      function r2(v){return +(+v||0).toFixed(2);}
      return {x:r2(r.l+b[0]),y:r2(r.t+b[1]),w:r2(r.r-r.l),h:r2(r.b-r.t)};
    });
  }
  /* What the code is told of objects [{a, i, j}], one after another as they
     stand: {on, job} */
  function cdmTell(s,on,dur){
    var asp=mopAsp(s);
    cdmBoxes(s,on).forEach(function(r,n){on[n].r=r;});
    on=cdmRow(on,asp);
    return {on:on,job:{count:cdmCount(dur),dur:dur,aspect:+asp.toFixed(4),
      on:on.map(function(o,n){
        return {i:n,n:on.length,x:o.r.x,y:o.r.y,w:o.r.w,h:o.r.h};})}};
  }
  /* A move of the gallery on objects that do not have it, to be looked at:
     worked out for where they are and played, and nothing of it kept. `ok`
     says whether it is still wanted by then. */
  var cdmTried={key:'',rows:null};
  function cdmTry(e,idxs,ok){
    var s=pres.slides[cur],asp=mopAsp(s),lang='javascript',on=[],w,src,key;
    idxs.forEach(function(i){
      var a=s.annots[i],first=animPaths(a)[0];
      if(mopMovable(a)) on.push({a:a,i:i,j:first?first.j:0});});
    if(!on.length) return;
    w=cdmTell(s,on,e[3]);
    src=cdmFit(cdmEgSrc(e,lang),lang,e,w.on.map(function(o){return o.r;}));
    key=JSON.stringify([src,w.job]);
    function play(){
      if(!ok()) return;
      mopTry(w.on.map(function(o,n){
        var p=Object.assign({k:'code',ease:'linear',dur:e[3],rep:e[4],
          back:e[5].back?1:0},cdmTrack(cdmTried.rows[n]));
        return {i:o.i,m:mopSpec(p,asp,[0,0],mopTrBase(o.a,o.j))};}));
    }
    if(cdmTried.key===key){play();return;}
    cbRunCode(lang,cdmProgram(lang,src,w.job)).done.then(function(r){
      var got=cdmRead(r.out,w.job.on.length,w.job.count,1e9);
      if(!r.ok||!got.rows) return;
      cdmTried={key:key,rows:got.rows};
      play();
    });
  }
  function cdmRun(w,look){
    var on=cdmFind(w); if(!on.length) return;
    var s=cdmSlide(w),lang=on[0].p.lang==='python'?'python':'javascript';
    var src=String(on[0].p.src||'');
    /* those that are moved by the same code, one after another as they
       stand */
    var tell=cdmTell(s,on.filter(function(o){return o.p.src===src;}),
      mopOpt(on[0].p).dur),job=tell.job,which={};
    tell.on.forEach(function(o,n){which[o.a.oid+':'+o.j]=n;});
    var after=cdmNext;
    cdmStop();
    cdmNext=after;
    var J=cdmJob={w:w,lang:lang,busy:true,look:!!look,
      t:lang==='python'?'Starting Python\u2026':'Running\u2026'};
    function say(text){if(cdmJob===J){J.t=text;cdmPaintOut();}}
    /* a fresh namespace: a frame() left by another run is not this one's */
    var run=cbRunCode(lang,cdmProgram(lang,src,job),function(){
      say('Running\u2026');},'',say);
    J.id=run.id;
    if(!look) cdmRender();
    run.done.then(chsThen(function(r){
      var got=cdmRead(r.out,job.on.length,job.count,
        src.split('\n').length);
      J.busy=false;J.ok=!!(r.ok&&got.rows);
      J.t=got.said;
      if(J.ok&&!J.t&&!look) J.t='Done. The movement is kept with the object, '
        +'so presenting it runs no code.';
      if(!J.ok&&!J.t) J.t='The code said nothing about where to go.';
      /* the objects may have changed while it ran: only one that still has
         this code takes its answers */
      var now=cdmFind(w).filter(function(o){return o.p.src===src;});
      if(J.ok) now.forEach(function(o){
        var n=which[o.a.oid+':'+o.j];
        if(n==null) return;
        var tk=cdmTrack(got.rows[n]);
        o.p.pts=tk.pts;
        if(tk.tr) o.p.tr=tk.tr; else delete o.p.tr;
      });
      if(now.length){if(look) mopPaint(); else mopCommit();}
      cdmPaintOut();
      var t=mopSel();
      if(J.ok&&!look&&!cdmNext&&t&&mode==='edit'
         &&now.some(function(o){return o.a===t.a;})) mopPreview();
      if(cdmJob===J) cdmGo();
    }));
  }
