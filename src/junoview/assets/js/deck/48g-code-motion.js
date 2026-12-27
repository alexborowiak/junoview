/* 48g-code-motion.js: how an object moves, written as JavaScript or Python.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Code animation ----
     A motion path of kind `code` (48e): the object carries the code that
     moves it, and what the code said. The code is one function,

       frame(t, o)

     asked where the object is at moments from the start (t is 0) to the
     end (1). It answers with any of x, y, turn, scale, scaleX, scaleY and
     opacity.

     The code runs once, on Run, and never in a show. It runs where a code
     box's does (53c: a worker in a sandboxed frame with no origin of the
     app's), and what comes back is read as numbers and kept on the object
     (`pts` and `tr`). Everything that plays a path plays those: the show, a
     saved page, the presenter's copy. So a presentation someone sends moves
     without running anything of theirs, one written in Python presents with
     no Python, and a movement made of random numbers is the same each time.

     p = {at, k:'code', lang, src, pts, tr, dur, ease, back, rep, dl,
     after}: `lang` is `javascript` or `python`, `src` the code. */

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
    'function num(v,k,t){var n=typeof v==="boolean"?NaN:Number(v);',
    '  if(v===null||!isFinite(n)) throw new Error(k+" is not a number at t = "+Number(t.toFixed(3))+": "+String(v));',
    '  return Number(n.toFixed(4));}',
    'var all=J.on.map(function(b){var rows=[];',
    '  for(var i=0;i<J.count;i++){',
    '    var t=i/(J.count-1),o=Object.assign({},b,{dur:J.dur,time:t*J.dur,aspect:J.aspect});',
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
    '    import json, math, sys, types',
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
    '    out = []',
    '    for b in J["on"]:',
    '        rows = []',
    '        for i in range(J["count"]):',
    '            t = i / (J["count"] - 1)',
    '            v = f(t, types.SimpleNamespace(dur=J["dur"], time=t * J["dur"], aspect=J["aspect"], **b))',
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
    var j={keys:CDM_KEYS,mark:CDM_MARK,count:job.count,dur:job.dur,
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

  /* ---- Examples to start from ----
     [id, name, seconds, times (0: until the slide ends), what it does,
     JavaScript, Python] */
  var CDM_EG=[
    ['bounce','Bounce',2.5,1,'Bounces across, lower each time',
     ['// t goes from 0 to 1. x and y are percent of the slide',
      'function frame(t, o) {',
      '  const hop = Math.abs(Math.sin(4 * Math.PI * t));',
      '  return {',
      '    x: 40 * t,',
      '    y: -30 * hop * (1 - t),',
      '    scaleY: 0.85 + 0.15 * Math.min(1, 4 * hop + t)',
      '  };','}'],
     ['from math import pi, sin','',
      '# t goes from 0 to 1. x and y are percent of the slide',
      'def frame(t, o):',
      '    hop = abs(sin(4 * pi * t))',
      '    return dict(x=40 * t,',
      '                y=-30 * hop * (1 - t),',
      '                scaleY=0.85 + 0.15 * min(1, 4 * hop + t))']],
    ['orbit','Orbit',5,0,'Round and round, always the same way up',
     ['function frame(t, o) {',
      '  const a = 2 * Math.PI * t, r = 16;',
      '  // o.aspect keeps the circle round on a wide slide',
      '  return { x: r * Math.sin(a) / o.aspect, y: r * (1 - Math.cos(a)) };',
      '}'],
     ['from math import cos, pi, sin','',
      'def frame(t, o):',
      '    a, r = 2 * pi * t, 16',
      '    # o.aspect keeps the circle round on a wide slide',
      '    return dict(x=r * sin(a) / o.aspect, y=r * (1 - cos(a)))']],
    ['pendulum','Pendulum',6,1,'Swings from a point above it, and settles',
     ['function frame(t, o) {',
      '  const length = 40;',
      '  const angle = 0.7 * Math.sin(8 * Math.PI * t) * Math.exp(-3 * t);',
      '  return {',
      '    x: length * Math.sin(angle) / o.aspect,',
      '    y: length * (Math.cos(angle) - 1),',
      '    turn: -angle * 180 / Math.PI','  };','}'],
     ['from math import cos, degrees, exp, pi, sin','',
      'def frame(t, o):',
      '    length = 40',
      '    angle = 0.7 * sin(8 * pi * t) * exp(-3 * t)',
      '    return dict(x=length * sin(angle) / o.aspect,',
      '                y=length * (cos(angle) - 1),',
      '                turn=-degrees(angle))']],
    ['spring','Spring',1.6,1,'Springs up to its size from nothing',
     ['function frame(t, o) {',
      '  const s = 1 - Math.exp(-6 * t) * Math.cos(16 * t);',
      '  // exactly its own size at the end',
      '  return { scale: t < 1 ? s : 1, opacity: Math.min(1, 6 * t) };',
      '}'],
     ['from math import cos, exp','',
      'def frame(t, o):',
      '    s = 1 - exp(-6 * t) * cos(16 * t)',
      '    # exactly its own size at the end',
      '    return dict(scale=s if t < 1 else 1, opacity=min(1, 6 * t))']],
    ['wave','Wave',3,0,'Select several objects: each follows the one before',
     ['function frame(t, o) {',
      '  // o.i is which of the selected objects this is, o.n how many',
      '  const a = 2 * Math.PI * (t - o.i / o.n);',
      '  return { y: -6 * Math.sin(a), turn: 5 * Math.cos(a) };',
      '}'],
     ['from math import cos, pi, sin','',
      'def frame(t, o):',
      '    # o.i is which of the selected objects this is, o.n how many',
      '    a = 2 * pi * (t - o.i / o.n)',
      '    return dict(y=-6 * sin(a), turn=5 * cos(a))']],
    ['spiral','Spiral in',2.5,1,'Spins in to its place',
     ['function frame(t, o) {',
      '  const r = 45 * (1 - t), a = 5 * Math.PI * (1 - t);',
      '  return {',
      '    x: r * Math.cos(a) / o.aspect,',
      '    y: r * Math.sin(a),',
      '    turn: 360 * (t - 1),',
      '    scale: 0.2 + 0.8 * t,',
      '    opacity: Math.min(1, 3 * t)','  };','}'],
     ['from math import cos, pi, sin','',
      'def frame(t, o):',
      '    r, a = 45 * (1 - t), 5 * pi * (1 - t)',
      '    return dict(x=r * cos(a) / o.aspect,',
      '                y=r * sin(a),',
      '                turn=360 * (t - 1),',
      '                scale=0.2 + 0.8 * t,',
      '                opacity=min(1, 3 * t))']],
    ['throw','Throw',2,1,'Thrown up and away, turning as it falls',
     ['function frame(t, o) {',
      '  const across = 45, up = 120, gravity = 260;',
      '  return {',
      '    x: across * t,',
      '    y: -up * t + gravity * t * t / 2,',
      '    turn: 540 * t,',
      '    opacity: Math.min(1, 5 * (1 - t))','  };','}'],
     ['def frame(t, o):',
      '    across, up, gravity = 45, 120, 260',
      '    return dict(x=across * t,',
      '                y=-up * t + gravity * t * t / 2,',
      '                turn=540 * t,',
      '                opacity=min(1, 5 * (1 - t)))']],
    ['walk','Random walk',6,1,'A new walk each time it is run',
     ['let x = 0, y = 0;','',
      '// frame is asked in order, from t = 0, for each object',
      'function frame(t, o) {',
      '  if (t === 0) { x = 0; y = 0; }',
      '  x += 1.5 * (Math.random() - 0.5);',
      '  y += 1.5 * (Math.random() - 0.5) * o.aspect;',
      '  return { x: x, y: y };','}'],
     ['from random import gauss','',
      'x = y = 0','',
      '# frame is asked in order, from t = 0, for each object',
      'def frame(t, o):',
      '    global x, y',
      '    if t == 0:',
      '        x = y = 0',
      '    x += gauss(0, 0.45)',
      '    y += gauss(0, 0.45) * o.aspect',
      '    return dict(x=x, y=y)']],
    ['heart','Heartbeat',1.2,0,'Two quick beats, then a rest',
     ['function beat(t, at) {',
      '  return Math.exp(-(((t - at) / 0.06) ** 2));','}','',
      'function frame(t, o) {',
      '  return { scale: 1 + 0.18 * beat(t, 0.2) + 0.1 * beat(t, 0.45) };',
      '}'],
     ['from math import exp','',
      'def beat(t, at):',
      '    return exp(-(((t - at) / 0.06) ** 2))','',
      'def frame(t, o):',
      '    return dict(scale=1 + 0.18 * beat(t, 0.2) + 0.1 * beat(t, 0.45))']]];
  function cdmEg(id){
    return CDM_EG.filter(function(g){return g[0]===id;})[0]||null;
  }
  function cdmEgSrc(g,lang){return g[lang==='python'?6:5].join('\n')+'\n';}
  /* the example this code still is, letter for letter */
  function cdmIs(src,lang){
    return CDM_EG.filter(function(g){
      return cdmEgSrc(g,lang).trim()===String(src||'').trim();})[0]||null;
  }

  /* ---- Giving it to an object ----
     An edit and a run both outlive the selection they began on (Python is
     downloaded the first time), so each names what it is for, {s, sid,
     on: [[object's id, its path's place], ...]}, and looks it up again when
     it has something to write. */
  var cdmLang='javascript';
  /* an object's code path, {j, p}: the one looked at, or its first */
  function cdmOf(a){
    var mine=animPaths(a).filter(function(o){return o.p.k==='code';});
    return mine.filter(function(o){return o.j===mopAt[a.oid];})[0]
      ||mine[0]||null;
  }
  function cdmSel(t){return t?cdmOf(t.a):null;}
  function cdmFor(t){
    ensureOids(t.s);
    var on=[];
    t.idxs.forEach(function(i){
      var a=t.s.annots[i],o=a&&cdmOf(a);
      if(o) on.push([a.oid,o.j]);});
    return {s:t.s,sid:t.s.sid,on:on};
  }
  function cdmSlide(w){
    var hit=null;
    ((pres&&pres.slides)||[]).forEach(function(s){
      if(!hit&&(s===w.s||(w.sid&&s.sid===w.sid))) hit=s;});
    return hit;
  }
  /* [{a, i, p}], in the order the objects were selected in */
  function cdmFind(w){
    var s=w&&cdmSlide(w),out=[];
    if(s) w.on.forEach(function(q,n){
      (s.annots||[]).forEach(function(a,i){
        var p=a&&a.oid===q[0]&&Array.isArray(a.paths)?a.paths[q[1]]:null;
        if(p&&p.k==='code') out.push({a:a,i:i,p:p,n:n});});});
    return out;
  }
  /* an example, on the selection: in the code path it has, or in a new one
     on a click of its own. One undo step, made when its run is over. */
  function cdmTake(g,fresh){
    var t=mopSel(); if(!t) return;
    if(typeof histSettle==='function') histSettle();
    var src=cdmEgSrc(g,cdmLang),at=nextAnimOrder(t.s);
    ensureOids(t.s);
    var w={s:t.s,sid:t.s.sid,on:[]};
    t.idxs.forEach(function(i){
      var a=t.s.annots[i]; if(!mopMovable(a)) return;
      var had=fresh?null:cdmOf(a),p=had&&had.p,j=had?had.j:0;
      if(!p){
        p={at:at,k:'code',pts:[[0,0],[0,0]],ease:'linear'};
        if(!Array.isArray(a.paths)) a.paths=[];
        j=a.paths.push(p)-1;
      }
      p.lang=cdmLang;p.src=src;
      mopPut(p,'dur',g[2]);mopPut(p,'rep',g[3]);
      mopAt[a.oid]=j;w.on.push([a.oid,j]);
    });
    if(!w.on.length) return;
    cdmSig='';
    cdmRun(w);
  }
  /* ---- Run ----
     cdmJob is the run in the pane: {w, id, lang, busy, ok, t}. */
  var cdmJob=null;
  function cdmStop(){
    var J=cdmJob,R=J&&J.busy&&cbRunners[J.lang];
    if(R&&R.jobs[J.id]) cbRunnerStop(R,J.id,'Stopped.');
  }
  function cdmRun(w){
    var on=cdmFind(w); if(!on.length) return;
    var s=cdmSlide(w),lang=on[0].p.lang==='python'?'python':'javascript';
    var src=String(on[0].p.src||''),dur=mopOpt(on[0].p).dur;
    var layer=stage&&stage.querySelector('.annot-layer');
    var was=on.map(function(o){return o.n;});   /* whose answers are which */
    function r2(v){return +(+v||0).toFixed(2);}
    var job={count:cdmCount(dur),dur:dur,aspect:+mopAsp(s).toFixed(4),
      on:on.map(function(o,n){
        var r=(layer&&annotRectPct(layer,s,o.i))
          ||{l:o.a.x||0,t:o.a.y||0,r:o.a.x||0,b:o.a.y||0};
        return {i:n,n:on.length,x:r2(r.l),y:r2(r.t),w:r2(r.r-r.l),
          h:r2(r.b-r.t)};})};
    cdmStop();
    var J=cdmJob={w:w,lang:lang,busy:true,
      t:lang==='python'?'Starting Python\u2026':'Running\u2026'};
    function say(text){if(cdmJob===J){J.t=text;cdmPaintOut();}}
    /* a fresh namespace: a frame() left by another run is not this one's */
    var run=cbRunCode(lang,cdmProgram(lang,src,job),function(){
      say('Running\u2026');},'',say);
    J.id=run.id;
    cdmRender(true);
    run.done.then(chsThen(function(r){
      var got=cdmRead(r.out,job.on.length,job.count,
        src.split('\n').length);
      J.busy=false;J.ok=!!(r.ok&&got.rows);
      J.t=got.said;
      if(J.ok&&!J.t) J.t='Done. The movement is kept with the object, so '
        +'presenting it runs no code.';
      if(!J.ok&&!J.t) J.t='The code said nothing about where to go.';
      /* the objects may have changed while it ran: only one that still has
         this code takes its answers */
      var now=cdmFind(w).filter(function(o){return o.p.src===src;});
      if(J.ok) now.forEach(function(o){
        var tk=cdmTrack(got.rows[was.indexOf(o.n)]);
        o.p.pts=tk.pts;
        if(tk.tr) o.p.tr=tk.tr; else delete o.p.tr;
      });
      if(now.length) mopCommit();
      cdmPaintOut();
      var t=mopSel();
      if(J.ok&&t&&now.some(function(o){return o.a===t.a;})
         &&mode==='edit') mopPreview(true);
    }));
  }
  /* the other language: an example is written in both, and anything else
     stays as it was typed */
  function cdmLangSet(lang){
    cdmFlush();
    cdmLang=lang;
    var t=mopSel(),had=cdmSel(t);
    if(!had||had.p.lang===lang){cdmRender(true);return;}
    var g=cdmIs(had.p.src,had.p.lang);
    if(typeof histSettle==='function') histSettle();
    cdmFind(cdmFor(t)).forEach(function(o){
      o.p.lang=lang;
      if(g) o.p.src=cdmEgSrc(g,lang);});
    markDirty();
    cdmRender(true);
  }

  /* ---- The pane ----
     The examples, then the code of the selected object, its Run and what
     the run said. Built again only when it is about something else, never
     under the caret. */
  var cdmSig='';
  function cdmPane(){return $('#cdmpane');}
  /* what has been typed and not yet kept */
  function cdmFlush(){
    var ta=$('#cdmpane .scr-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
  }
  /* `another`: a movement was asked for, and true, a new one */
  function cdmOpen(another){
    var p=cdmPane(),t=mopSel(); if(!p||!t) return;
    var had=cdmSel(t);
    paneShow('cdmpane');
    if(another!=null) chcOn[t.a.oid]=false;
    if(had&&another){cdmTake(cdmEg('bounce'),true);return;}
    if(had) cdmFor(t).on.forEach(function(q){mopAt[q[0]]=q[1];});
    cdmRender(true);
    mopPaint();
  }
  function cdmClose(){
    var p=cdmPane(); if(!p||p.hidden) return;
    cdmFlush();
    paneHide('cdmpane');
  }
  /* the ribbon's button and the pane, after every change of selection */
  function cdmSync(t,can){
    var b=$('#anim-code');
    if(b){
      b.disabled=!can&&!chcSel(t);
      b.title=chcSel(t)?'Say how this moves, or what it turns into, in '
        +'JavaScript or Python'
        :can?'Say how this moves in JavaScript or Python'
        :(t?'This cannot be moved by code'
          :'Select something on the slide first');
    }
    cdmRender(false);
  }
  function cdmRender(force){
    var pane=cdmPane(),body=$('#cdmpane-body');
    if(!pane||!body) return;
    if(pane.hidden){cdmSig='';return;}
    /* a chart's steps (47e), or how what is selected moves */
    var t=mopSel(),steps=chcHere(t),can=!!t&&mopMovable(t.a);
    var had=can&&!steps?cdmSel(t):null;
    var code=steps?t.a.gen:had&&had.p;
    var mine=t&&(steps?chcKeyOf(t.a):had?t.a.oid+':'+had.j:'');
    var sig=!t?'none':JSON.stringify([t.idxs.map(function(i){
      return t.s.annots[i].oid;}),mine,can,code&&[code.lang,code.src]]);
    var ta=body.querySelector('.scr-ta');
    if(!force&&(sig===cdmSig||(ta&&ta===document.activeElement
       &&mine&&ta.__cdmFor===mine))) return;
    cdmSig=sig;
    body.innerHTML='';
    function note(text){
      var p=document.createElement('p');p.className='scr-note';
      p.textContent=text;body.appendChild(p);
    }
    if(!t){
      note('Select something on the slide to say how it moves.');
      return;
    }
    if(code) cdmLang=code.lang==='python'?'python':'javascript';
    var who=document.createElement('div');who.className='cdm-h';
    who.textContent=itemLabel(t.s,t.i)
      +(t.idxs.length>1?' and '+(t.idxs.length-1)+' more':'');
    body.appendChild(who);
    chcTabs(body,t);
    if(steps){chcRender(body,t);return;}
    if(!can){
      note('This stays where it is: it is locked, or it is attached to '
        +'something else.');
      return;
    }
    cdmLangs(body,cdmLangSet);
    var h=document.createElement('div');h.className='cdm-h';
    h.textContent='Start from an example';body.appendChild(h);
    var eg=document.createElement('div');eg.className='cdm-eg';
    var is=had?cdmIs(had.p.src,cdmLang):null;
    CDM_EG.forEach(function(g){
      cfgChip(eg,'',g[1],g===is,g[4],function(){cdmTake(g,false);});});
    body.appendChild(eg);
    if(!had){
      note('Pick one and it plays on the slide, with its code here to change.');
      return;
    }
    var w=cdmFor(t);
    var acts=document.createElement('div');acts.className='scr-acts';
    var run=scrBtn('play','Run','Run the code and play the movement '
      +'(Shift+Enter while typing in it)',function(){
      if(cdmBusy(w)) cdmStop(); else{cdmFlush();cdmRun(w);}});
    run.classList.add('scr-run');
    acts.appendChild(run);
    acts.appendChild(scrBtn('exit','Remove','Take this movement off. The '
      +'object stays on the slide',function(){mopRemove(had.j);}));
    body.appendChild(acts);
    var ed=scrTextarea({value:had.p.src,lang:cdmLang,
      label:'How it moves, '+(cdmLang==='python'?'Python':'JavaScript')
        +' code',
      hint:cdmLang==='python'?'def frame(t, o): return dict(x=20 * t)'
        :'function frame(t, o) { return { x: 20 * t }; }',
      keep:function(v){
        var on=cdmFind(w);
        on.forEach(function(o){o.p.src=v;});
        return on.length>0;
      },
      key:function(e,box){cdmKey(e,box,function(){cdmRun(w);});}});
    ed.querySelector('.scr-ta').__cdmFor=mine;
    body.appendChild(ed);
    var out=document.createElement('div');out.className='scr-out';
    out.setAttribute('role','status');
    body.appendChild(out);
    cdmPaintOut();
    var ref=document.createElement('p');ref.className='cdm-ref';
    ref.innerHTML='<code>frame(t, o)</code> says where the object is as '
      +'<code>t</code> goes from 0 to 1. Return any of <code>x</code> and '
      +'<code>y</code> (percent of the slide, from its own place), '
      +'<code>turn</code> (degrees), <code>scale</code>, '
      +'<code>scaleX</code>, <code>scaleY</code> and <code>opacity</code>. '
      +'<code>o</code> has its box (<code>x y w h</code>), its place among '
      +'the selected objects (<code>i</code> of <code>n</code>), '
      +'<code>time</code> and <code>dur</code> in seconds, and '
      +'<code>aspect</code>, the slide\u2019s width over its height.';
    body.appendChild(ref);
  }
  function cdmBusy(w){
    var J=cdmJob;
    return !!(J&&J.busy&&String(J.w.on)===String(w.on));
  }
  /* the language, as two chips */
  function cdmLangs(body,set){
    var lg=document.createElement('div');lg.className='cdm-lang';
    lg.setAttribute('role','group');lg.setAttribute('aria-label','Language');
    [['javascript','JavaScript'],['python','Python']].forEach(function(l){
      cfgChip(lg,'',l[1],cdmLang===l[0],l[0]==='python'
        ?'Python is downloaded the first time it runs (about 7 MB)':'',
        function(){set(l[0]);});});
    body.appendChild(lg);
  }
  function cdmKey(e,ta,go,flush){
    flush=flush||cdmFlush;
    var mod=e.ctrlKey||e.metaKey;
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();ta.blur();return;}
    if(mod&&!e.altKey&&(e.key==='s'||e.key==='S')){
      e.preventDefault();e.stopPropagation();flush();
      var sb=$('#dc-save'); if(sb) sb.click();
      return;
    }
    keysHeld(e);
    if(e.key==='Enter'&&(e.shiftKey||mod)&&!e.altKey){
      e.preventDefault();flush();go();return;}
    scrTypeKey(e,ta,cdmLang);
  }
  /* what the last run said, when it was this object's */
  function cdmPaintOut(){
    var t=mopSel();
    if(!cdmSel(t)||chcHere(t)) return;
    cdmShow(cdmJob&&String(cdmJob.w.on)===String(cdmFor(t).on)?cdmJob:null);
  }
  /* a run {busy, ok, t} in the pane, or null for none */
  function cdmShow(J){
    var body=$('#cdmpane-body'),out=body&&body.querySelector('.scr-out');
    if(!out) return;
    var run=body.querySelector('.scr-run'),busy=!!J&&J.busy;
    if(run){
      run.innerHTML=bic(busy?'stop':'play')+' '+(busy?'Stop':'Run');
      run.classList.toggle('busy',busy);
    }
    out.hidden=!J;
    out.className='scr-out'+(busy?' busy':(J&&!J.ok?' bad':''));
    out.innerHTML='';
    if(!J) return;
    var pre=document.createElement('pre');pre.className='scr-out-tx';
    pre.textContent=J.t;
    out.appendChild(pre);
  }
  function cdmBoot(){
    var b=$('#anim-code'),c=$('#cdmpane-close');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var p=cdmPane();
      if(p&&!p.hidden) cdmClose(); else cdmOpen();
    });
    if(c) c.addEventListener('click',cdmClose);
  }
