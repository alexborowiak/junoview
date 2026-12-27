/* 48e-motion-path.js: an object that moves along a path on a click.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Motion paths ----
     An object moves along a line, curve, arc, circle, loop or hand-drawn
     path on a click, and stays where the path ends for the rest of the
     slide. It is a peer of the entrance, as the exit and the focus are:
     `a.paths` is a list, each

       {at, k, pts, dur, ease, back, rep, dl, after}

     `at` is the build order it claims a click with (as `a.out` is); `k`
     the kind; `pts` the points, in percent of the page from where the
     object is when the path starts (its own place, or where the previous
     path left it), so a path goes with its object. The first point is [0,0]
     unless it was dragged off the object, which then jumps there first, as
     in PowerPoint. `dur` is seconds (2), `ease` a CSS easing (slow at both
     ends), `back` plays there and back, `rep` is the repeat count (1; 0
     until the slide ends), `dl` is seconds after its click, and `after`
     is a stop that runs by itself (animAfterSec).

     A path of kind `code` is a move, worked out by code its object carries
     (48g-code-motion.js). `pts` are where it is at moments evenly spaced
     in time, not along its length, and `tr` how it turns, grows and fades
     at the same moments.

     Position is layout, and how it got there is animation. Once its click
     has been taken the renderer places the object at the path's end (a
     margin on the box; left and top stay the model's) and the movement
     plays over that, added to any other movement. So a still of any click
     (the PDF with a page per click, the Story, an exported page's frame, a
     reader who asked for less motion) has the object where it ends up. */
  var MOP_KINDS=[
    ['line','Line','In a straight line'],
    ['curve','Curve','Along a curve through its points'],
    ['arc','Arc','Over an arch, from one end to the other'],
    ['circle','Circle','All the way round, back to where it started'],
    ['loop','Loop','Along a line with a loop in the middle'],
    ['free','Draw a path','Draw where it goes: drag for a curve, or click '
      +'each corner']];
  /* what a path is called: its kind, or the move it is (48g2) */
  function mopName(p){
    var w='';
    if(p&&p.k==='code') return cdmName(p);
    MOP_KINDS.forEach(function(m){if(p&&m[0]===p.k) w=m[1];});
    return w||'Drawn path';
  }
  var MOP_EASE=[['','Slow at both ends'],['linear','Steady'],
    ['ease-in','Slow to start'],['ease-out','Slow to stop'],
    ['cubic-bezier(.34,1.56,.64,1)','Springy']];
  /* a path the rest of the code can trust, whoever wrote the file */
  function mopOk(p){
    if(!p||typeof p!=='object'||!Array.isArray(p.pts)) return false;
    if(typeof p.at!=='number'||!isFinite(p.at)||p.at<0) return false;
    if(!p.pts.every(function(q){
      return Array.isArray(q)&&typeof q[0]==='number'&&isFinite(q[0])
        &&typeof q[1]==='number'&&isFinite(q[1]);})) return false;
    var n=p.pts.length;
    if(n<2||n>2000) return false;
    if(p.k==='line'||p.k==='poly'||p.k==='curve') return true;
    if(p.k==='arc'||p.k==='circle') return n===3;
    if(p.k==='loop') return n===4;
    if(p.k==='code') return mopTrOk(p.tr,n);
    return p.k==='bez'&&n>=4&&(n-1)%3===0;
  }
  /* PURE. A code path's `tr`: {turn, sx, sy, op}, each absent or a number
     for every point -- degrees, how many times as wide and as tall, and
     how solid */
  var MOP_TR={turn:0,sx:1,sy:1,op:1};
  function mopTrOk(tr,n){
    if(tr==null) return true;
    if(typeof tr!=='object'||Array.isArray(tr)) return false;
    return Object.keys(tr).every(function(c){
      return Object.prototype.hasOwnProperty.call(MOP_TR,c)&&Array.isArray(tr[c])&&tr[c].length===n
        &&tr[c].every(function(v){
          return typeof v==='number'&&isFinite(v);});});
  }
  /* PURE. How it is turned, sized and faded at its i-th point */
  function mopTrAt(p,i){
    var o={};
    Object.keys(MOP_TR).forEach(function(c){
      o[c]=(p.k==='code'&&p.tr&&p.tr[c])?p.tr[c][i]:MOP_TR[c];});
    return o;
  }
  /* PURE. ...and where the path ends, or began when it comes back */
  function mopTrRest(p){return mopTrAt(p,p.back?0:p.pts.length-1);}
  /* PURE. One change after another: turns add, sizes and fades multiply */
  function mopTrThen(a,b){
    return {turn:a.turn+b.turn,sx:a.sx*b.sx,sy:a.sy*b.sy,op:a.op*b.op};
  }
  /* what the paths before the j-th leave an object at, its own opacity
     among it (that of `x`, a mark they take along) */
  function mopTrBase(a,j,x){
    var w=x||a,past=false,
      o={turn:0,sx:1,sy:1,op:(w&&w.op!=null&&w.op<1)?+w.op:1};
    animPaths(a).forEach(function(q){
      if(q.j===j) past=true;
      if(!past) o=mopTrThen(o,mopTrRest(q.p));});
    return o;
  }
  /* the paths an object has, [{j: its place in a.paths, p}], in the order
     they happen. One before its object arrives moves nothing (animFocuses'
     rule); a line whose end is joined to something goes where that goes. */
  function animPaths(a){
    if(!a||!Array.isArray(a.paths)||!a.paths.length||a.flow) return [];
    if(a.k==='arrow'&&(a.c1||a.c2)) return [];
    var o0=a.anim?(a.anim.order||0):-1,out=[];
    a.paths.forEach(function(p,j){
      /* a move that brings its object in is on the click it arrives on,
         wherever that goes */
      if(p&&p.in&&a.anim) p.at=o0;
      if(mopOk(p)&&p.at>=o0) out.push({j:j,p:p});});
    return out.sort(function(x,y){return x.p.at-y.p.at||x.j-y.j;});
  }
  function mopNum(v,d,lo,hi){
    v=parseFloat(v);
    return isFinite(v)?Math.max(lo,Math.min(hi,v)):d;
  }
  function mopOpt(p){
    return {dur:mopNum(p.dur,2,0.1,60),
      ease:MOP_EASE.some(function(e){return e[0]===p.ease;})?p.ease:'',
      back:!!p.back,
      rep:p.rep==null?1:Math.round(mopNum(p.rep,1,0,50)),
      dl:mopNum(p.dl,0,0,60),after:animAfterSec(p.after)};
  }
  /* a value that is the default is not stored */
  function mopPut(p,key,val){
    var def={dur:2,ease:'',back:0,rep:1,dl:0,after:0}[key];
    if(val===def) delete p[key]; else p[key]=val;
  }
  /* ---- the shape of it: one description every reader draws from -------- */
  /* PURE. The path as lines and cubics, from pts[0]. A circle and an arch
     are halves and quarters of the ellipse through their points, whatever
     its tilt: two conjugate half-diameters, which is what three points
     say, so nothing here needs to know the page's shape. */
  function mopSegs(p){
    var q=p.pts,n=q.length,out=[],i;
    function L(a){out.push(['L',a[0],a[1]]);}
    function C(a,b,c){out.push(['C',a[0],a[1],b[0],b[1],c[0],c[1]]);}
    function to(a,v,k){return [a[0]+v[0]*k,a[1]+v[1]*k];}
    function vec(a,b){return [b[0]-a[0],b[1]-a[1]];}
    function neg(v){return [-v[0],-v[1]];}
    function mid(a,b){return [(a[0]+b[0])/2,(a[1]+b[1])/2];}
    var K=0.5522847498;
    function quarter(c,u,v){
      C(to(to(c,u,1),v,K),to(to(c,v,1),u,K),to(c,v,1));
    }
    if(p.k==='arc'||p.k==='circle'){
      var c=mid(q[0],q[2]),u=vec(c,q[0]),v=vec(c,q[1]);
      quarter(c,u,v);quarter(c,v,neg(u));
      if(p.k==='circle'){quarter(c,neg(u),neg(v));quarter(c,neg(v),u);}
    } else if(p.k==='loop'){
      var b=mid(q[0],q[3]),lc=mid(b,q[1]),lv=vec(lc,q[1]),lw=vec(lc,q[2]);
      L(b);
      quarter(lc,neg(lv),lw);quarter(lc,lw,lv);
      quarter(lc,lv,neg(lw));quarter(lc,neg(lw),neg(lv));
      L(q[3]);
    } else if(p.k==='bez'){
      for(i=1;i+2<n;i+=3) C(q[i],q[i+1],q[i+2]);
    } else if(p.k==='curve'&&n>2){
      /* a curve through its points; one whose ends meet is smooth there */
      var shut=Math.abs(q[0][0]-q[n-1][0])+Math.abs(q[0][1]-q[n-1][1])<0.01;
      for(i=0;i<n-1;i++){
        var p0=i?q[i-1]:(shut?q[n-2]:q[0]);
        var p3=i+2<n?q[i+2]:(shut?q[1]:q[n-1]);
        C(to(q[i],vec(p0,q[i+1]),1/6),to(q[i+1],vec(q[i],p3),-1/6),q[i+1]);
      }
    } else for(i=1;i<n;i++) L(q[i]);
    return out;
  }
  function mopEnd(p){
    var s=mopSegs(p),l=s[s.length-1];
    return [l[l.length-2],l[l.length-1]];
  }
  /* where the object stays when it is over: a path that comes back ends
     where it began */
  function mopRest(p){return p.back?[p.pts[0][0],p.pts[0][1]]:mopEnd(p);}
  /* PURE. The path as an SVG path; x and y scaled and moved */
  function mopD(p,sx,sy,ox,oy){
    function X(v){return +(v*(sx||1)+(ox||0)).toFixed(3);}
    function Y(v){return +(v*(sy||1)+(oy||0)).toFixed(3);}
    var d='M'+X(p.pts[0][0])+' '+Y(p.pts[0][1]);
    mopSegs(p).forEach(function(g){
      d+=g[0];
      for(var i=1;i<g.length;i+=2) d+=(i>1?' ':'')+X(g[i])+' '+Y(g[i+1]);
    });
    return d;
  }
  /* PURE. The path walked at a steady pace: [[x, y, how far along], ...],
     how far as a share of its length on a page `asp` times as wide as it
     is tall. A corner is one of them, so it stays a corner. */
  function mopWalk(p,asp){
    if(p.k==='code') return p.pts.map(function(q,i){
      return [q[0],q[1],i/(p.pts.length-1)];});
    var at=p.pts[0],out=[[at[0],at[1],0]],len=0;
    function go(x,y){
      len+=Math.hypot((x-at[0])*asp,y-at[1]);
      out.push([x,y,len]);at=[x,y];
    }
    mopSegs(p).forEach(function(g){
      if(g[0]==='L'){go(g[1],g[2]);return;}
      var a=at;
      for(var i=1;i<=24;i++){
        var t=i/24,m=1-t;
        go(m*m*m*a[0]+3*m*m*t*g[1]+3*m*t*t*g[3]+t*t*t*g[5],
           m*m*m*a[1]+3*m*m*t*g[2]+3*m*t*t*g[4]+t*t*t*g[6]);
      }
    });
    out.forEach(function(o,i){
      o[2]=len>0?o[2]/len:(i?1:0);});
    out[out.length-1][2]=1;
    return out;
  }
  /* where it is a share `t` of the way along a walk */
  function mopAlong(k,t){
    if(t<=0||k.length<2) return k[0];
    for(var i=1;i<k.length;i++){
      var a=k[i-1],b=k[i];
      if(t<=b[2]||i===k.length-1){
        var f=b[2]>a[2]?(t-a[2])/(b[2]-a[2]):1;
        return [a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];
      }
    }
  }
  function mopAsp(s){
    var m=(typeof pageOf==='function'&&pageOf(s)&&pageOf(s).mm)||[16,9];
    return m[0]/m[1];
  }
  /* ---- how it plays ----------------------------------------------------- */
  /* what an element is moved by, from where it comes to rest: the points,
     and the timing the platform's own animations are given. Plain numbers,
     since an exported page carries it (data-jv-p). A path that turns, sizes
     or fades its object has those too: `t` turns from where it comes to
     rest, `s` sizes and `o` opacities as they are, over what the object has
     already (`base`, mopTrBase). */
  function mopSpec(p,asp,from,base){
    var o=mopOpt(p),r=from||mopRest(p),m=mopSpecAt(p,asp,o,r),tr=p.tr;
    if(p.k!=='code'||!tr) return m;
    var b=base||{turn:0,sx:1,sy:1,op:1},t0=from?0:mopTrRest(p).turn;
    var all=p.pts.map(function(q,i){return mopTrAt(p,i);});
    if(tr.turn) m.t=all.map(function(v){return +(v.turn-t0).toFixed(2);});
    if(tr.sx||tr.sy) m.s=all.map(function(v){
      return [+(v.sx*b.sx).toFixed(4),+(v.sy*b.sy).toFixed(4)];});
    if(tr.op) m.o=all.map(function(v){return +(v.op*b.op).toFixed(3);});
    return m;
  }
  function mopSpecAt(p,asp,o,r){
    return {k:mopWalk(p,asp).map(function(q){
        return [+(q[0]-r[0]).toFixed(3),+(q[1]-r[1]).toFixed(3),
          +q[2].toFixed(5)];}),
      d:Math.round(o.dur*1000),e:o.ease||'ease-in-out',n:o.rep,
      b:o.back?1:0,w:Math.round(o.dl*1000)};
  }
  /* how long that takes, milliseconds; Infinity goes on until the slide
     ends */
  function mopLen(m){return m.n?m.w+m.d*m.n*(m.b?2:1):Infinity;}
  /* The movement. On its own feet: the exported page's player runs this
     very function, as text. `at`: milliseconds into it. Added to what moves
     the element already (an entrance, a Wobble), but a size or an opacity
     stands in for the element's own: opacities do not add up. */
  function mopMove(el,m,W,H,at){
    var fs=m.k.map(function(q,i){
      var f={offset:q[2],translate:(q[0]*W/100).toFixed(2)+'px '
        +(q[1]*H/100).toFixed(2)+'px'};
      if(m.t) f.rotate=m.t[i]+'deg';
      return f;});
    if(m.s||m.o) m.k.forEach(function(q,i){
      var f={offset:q[2],composite:'replace'};
      if(m.s) f.scale=m.s[i][0]+' '+m.s[i][1];
      if(m.o) f.opacity=m.o[i];
      fs.push(f);});
    fs.sort(function(a,b){return a.offset-b.offset;});
    var x=el.animate(fs,
      {duration:m.d,delay:m.w,easing:m.e,direction:m.b?'alternate':'normal',
        iterations:m.n?m.n*(m.b?2:1):Infinity,fill:'backwards',
        composite:'add'});
    if(at>0) x.currentTime=at;
    return x;
  }
  /* the stop a path is on, as everything else on the slide counts them */
  function mopStop(steps,plan,p){
    var st=steps.map[p.at];
    if(st==null) return null;
    var sp=plan.stop[st];
    return sp==null?st:sp;
  }
  /* how many clicks have been taken in what is being drawn; null in the
     editor and in a page drawn whole, where every object is at its own
     place -- but the last of a slide's pages when there is one for each
     click (mopWhole) is after every one of them */
  var mopWhole=false;
  function mopClicks(){
    if(printAll) return mopWhole?99999:null;
    if(mode==='view') return revealCount>9999?null:revealCount;
    return (typeof storyAt==='number')?storyAt:null;
  }
  /* What is moving, for the show and for the Story while it plays. A
     path's start is kept rather than the animation, so a click that
     redraws its object, a resized window and the presenter's copy all pick
     it up where it is. */
  var mopLive={s:null,rc:-1,on:{}};
  function mopId(a,i,j){return (a.oid||('#'+i))+':'+j;}
  function mopCtx(layer){
    if(mode!=='view'||mopClicks()==null||!layer) return null;
    if(typeof storyPaint!=='undefined'&&storyPaint) return null;
    if(stage&&stage.contains(layer)) return mopLive;
    var r=(typeof storyPlayRun!=='undefined')?storyPlayRun:null;
    if(r&&r.ov&&r.ov.contains(layer))
      return r.mop||(r.mop={s:null,rc:-1,on:{},full:1});
    return null;
  }
  /* before a slide is drawn: which paths this click starts, and which a
     step back has taken away. Arriving on a slide starts none; nor does a
     step back, or a reader who asked for less motion (except that Play
     the story is a press that plays). */
  function mopBegin(layer,s,steps,plan){
    layer._mopc=null;
    if(mode==='edit'&&stage&&stage.contains(layer)) mopLive.s=null;
    var ctx=mopCtx(layer);
    if(!ctx) return;
    layer._mopc=ctx;
    var rc=revealCount;
    if(ctx.s!==s){ctx.s=s;ctx.on={};ctx.rc=rc;return;}
    var go=rc>ctx.rc&&(ctx.full||motionOK()),now=performance.now();
    (s.annots||[]).forEach(function(a,i){
      if(!a||!a.paths||a.hide) return;
      animPaths(a).forEach(function(o){
        var sp=mopStop(steps,plan,o.p),id=mopId(a,i,o.j);
        if(sp==null||sp>=rc){delete ctx.on[id];return;}
        if(!go||sp!==rc-1||sp<ctx.rc) return;
        ctx.on[id]=now;
        /* a step that comes by itself comes when it has stopped */
        var len=mopLen(mopSpec(o.p,1));
        if(isFinite(len)&&typeof cascTail==='number'&&len/1000>cascTail)
          cascTail=len/1000;
      });
    });
    chsBegin(s,ctx,rc,go,now,plan);   /* what turns into another, 47c */
    ctx.rc=rc;
  }
  /* What moves an object: its own paths, or, for a mark (48q), those of
     what it is on. {a, i} is whose they are. */
  function mopBy(s,i){
    var j=typeof mkRider==='function'?mkRider(s,i):i;
    return {a:(s.annots||[])[j],i:j,mark:j!==i};
  }
  /* A mark turns and grows about the middle of what it is on, and is turned
     itself, if it is, about its own. `turns`: something not kept yet has it
     turn or grow. */
  function mopRide(el,s,i,by,turns){
    var a=s.annots[i],h=el.parentNode&&by.mark
      ?annotRectPct(el.parentNode,s,by.i):null;
    if(!h||!(a.w>0&&a.h>0)||!turns&&!animPaths(by.a).some(function(o){
      return o.p.k==='code'&&o.p.tr;})) return;
    var p=anchorPos(a,a.w,a.h),x=((h.l+h.r)/2-p.x)/a.w*100,
      y=((h.t+h.b)/2-p.y)/a.h*100;
    el.style.transformOrigin=x.toFixed(2)+'% '+y.toFixed(2)+'%';
    if(a.rot) el.style.transform='translate('+(50-x).toFixed(2)+'%,'
      +(50-y).toFixed(2)+'%) rotate('+a.rot+'deg) translate('
      +(x-50).toFixed(2)+'%,'+(y-50).toFixed(2)+'%)';
  }
  /* one element at its place at this click, and moving if it is. Asked of a
     node that is kept too (a film, a web page and a looping movement are not
     started again by a click that moves them): what is moving goes on, what
     is not any more stops, and what starts starts. */
  function mopPlace(layer,s,i,el,steps,plan){
    var a=(s.annots||[])[i],c=mopClicks(),by=mopBy(s,i);
    if(!el||!a||(!by.a.paths&&!el._mop)) return;
    var x=0,y=0,asp=mopAsp(s),ctx=layer._mopc,want={};
    var tr={turn:0,sx:1,sy:1,op:1};
    if(by.mark&&c!=null) mopRide(el,s,i,by);
    if(c!=null) animPaths(by.a).forEach(function(o){
      var sp=mopStop(steps,plan,o.p);
      if(sp==null||sp>=c) return;
      var r=mopRest(o.p);
      x+=r[0];y+=r[1];
      tr=mopTrThen(tr,mopTrRest(o.p));
      var id=mopId(by.a,by.i,o.j),t0=ctx?ctx.on[id]:null;
      if(t0==null) return;
      var m=mopSpec(o.p,asp,null,mopTrBase(by.a,o.j,a)),at=performance.now()-t0;
      if(at<mopLen(m)) want[id+JSON.stringify(m)]={m:m,at:at};
    });
    var was=el._mop?el._mop.a:[];
    mopTrSet(el,a,tr);
    /* a line turns and grows about its own middle. Not transform-box: its
       translate counts in shares of the page (mopSet). */
    if(el.namespaceURI===AN_NS&&animPaths(a).some(function(o){
      return o.p.k==='code';})) try{
      var bb=el.getBBox();
      el.style.transformOrigin=(bb.x+bb.width/2)+'px '
        +(bb.y+bb.height/2)+'px';
    }catch(e){}
    el._mop={x:x,y:y,a:was.filter(function(r){
      if(want[r.id]){delete want[r.id];return true;}
      try{r.an.cancel();}catch(e){}
      return false;
    })};
    mopSet(el,x,y,asp);
    Object.keys(want).forEach(function(id){
      var r=want[id];
      try{el._mop.a.push({id:id,m:r.m,
        an:mopMove(el,r.m,layer.clientWidth,layer.clientHeight,r.at)});}
      catch(e){}
    });
  }
  /* a box by its margins, which are shares of the page's width; an arrow's
     stroke, which has none, by a translate, whose shares are the page's */
  function mopSet(el,x,y,asp){
    if(el.namespaceURI===AN_NS){
      el.style.translate=(x||y)?(+x.toFixed(4)+'% '+(+y.toFixed(4))+'%'):'';
      return;
    }
    el.style.marginLeft=x?(+x.toFixed(4))+'%':'';
    el.style.marginTop=y?(+(y/asp).toFixed(4))+'%':'';
  }
  /* how a code path leaves an object turned, sized and faded. An element
     none has touched is left alone. */
  function mopTrSet(el,a,tr){
    var on=tr.turn!==0||tr.sx!==1||tr.sy!==1||tr.op!==1;
    if(!on&&!el._mopTr) return;
    el._mopTr=on;
    var own=(a.op!=null&&a.op<1)?+a.op:1;
    el.style.rotate=tr.turn?(+tr.turn.toFixed(2))+'deg':'';
    el.style.scale=(tr.sx!==1||tr.sy!==1)
      ?(+tr.sx.toFixed(4))+' '+(+tr.sy.toFixed(4)):'';
    el.style.opacity=(own*tr.op)<1?String(+(own*tr.op).toFixed(3)):'';
  }
  function mopPlaceArrows(layer,s,idxs,steps,plan){
    idxs.forEach(function(i){
      var a=(s.annots||[])[i];
      if(!a||!a.paths) return;
      $$('.an-arrow-line[data-idx="'+i+'"],.an-arrow-hit[data-idx="'+i+'"]',
        layer).forEach(function(el){mopPlace(layer,s,i,el,steps,plan);});
    });
  }
  /* how far an element is from its own place, right now */
  function mopNow(el){
    var m=el&&el._mop; if(!m) return null;
    var x=m.x,y=m.y;
    m.a.forEach(function(r){
      var t=null;
      try{t=r.an.effect.getComputedTiming().progress;}catch(e){}
      if(t==null) return;
      var q=mopAlong(r.m.k,t);
      x+=q[0];y+=q[1];
    });
    return [x,y];
  }
  /* the box an arrow is tied to, where it is now (tiedRect): the stored one
     is the object's own place; a measured one has moved already. One that
     is turning into another (47g) says itself where it is. */
  function mopRect(layer,s,i,r){
    var a=(s.annots||[])[i];
    if(!r||!a||!layer||!(a.paths||a.states)) return r;
    var el=layer.querySelector('.an-item[data-idx="'+i+'"]'),
      m=el&&el._morph;
    if(!el||(!m&&(!el._mop||annotMeasured(a,el)))) return r;
    var q=mopNow(el)||[0,0],W=layer.offsetWidth/100,H=layer.offsetHeight/100;
    if(m) r={l:m.x/W,r:(m.x+m.w)/W,t:m.y/H,b:(m.y+m.h)/H};
    return {l:r.l+q[0],r:r.r+q[0],t:r.t+q[1],b:r.b+q[1]};
  }
  /* An arrow tied to a moving object follows it, a frame at a time, for as
     long as it moves, or is turning into another */
  function mopFollow(layer,s){
    if(layer._mopRaf) return;
    var moving={},tied=false;
    function live(el){
      return !!el._morph||!!el._mop&&el._mop.a.some(function(r){
        return r.an.playState==='running';});
    }
    $$('.an-item[data-idx]',layer).forEach(function(el){
      if(live(el)) moving[el.getAttribute('data-idx')]=el;});
    (s.annots||[]).forEach(function(a){
      if(a&&a.k==='arrow'&&[a.c1,a.c2].some(function(c){
        return c&&moving[c.i];})) tied=true;});
    if(!tied) return;
    function tick(){
      layer._mopRaf=0;
      if(!layer.isConnected||layer._paintSlide!==s) return;
      var on=Object.keys(moving).some(function(k){
        return moving[k].isConnected&&live(moving[k]);});
      redrawArrows(layer,s);
      if(on) layer._mopRaf=requestAnimationFrame(tick);
    }
    layer._mopRaf=requestAnimationFrame(tick);
  }
  /* a picture of this slide in another window (the presenter's), drawn at
     rest: what is moving in the room moves in it too */
  function mopCopy(root,s,W,H){
    if(mopLive.s!==s) return;
    var asp=mopAsp(s);
    (s.annots||[]).forEach(function(x,i){
      var by=mopBy(s,i),a=by.a;
      if(!x||!a.paths) return;
      animPaths(a).forEach(function(o){
        var t0=mopLive.on[mopId(a,by.i,o.j)];
        if(t0==null) return;
        var m=mopSpec(o.p,asp,null,mopTrBase(a,o.j,x)),
          at=performance.now()-t0;
        if(at>=mopLen(m)) return;
        [].forEach.call(root.querySelectorAll('.an-item[data-idx="'+i+'"],'
          +'.an-arrow-line[data-idx="'+i+'"]'),function(el){
          try{mopMove(el,m,W,H,at);}catch(e){}});
      });
    });
    chsCopy(root,s);
  }
  /* a frame of an exported page (printFrames): what moves on the click it
     is for, on the thing that moves */
  function mopMark(page,s,k){
    var steps=slideBuildSteps(s),plan=flipPlan(s),asp=mopAsp(s);
    (s.annots||[]).forEach(function(x,i){
      var a=mopBy(s,i).a;
      if(!x||!a.paths||x.hide) return;
      var ms=animPaths(a).filter(function(o){
        return mopStop(steps,plan,o.p)===k-1;})
        .map(function(o){return mopSpec(o.p,asp,null,mopTrBase(a,o.j,x));});
      if(!ms.length) return;
      /* one of it carries it: an arrow has its stroke and its grab path */
      var el=page.querySelector((x.k==='arrow'?'.an-arrow-line':'.an-item')
        +'[data-idx="'+i+'"]');
      if(el) el.setAttribute('data-jv-p',JSON.stringify(ms));
    });
    chsMark(page,s,k,plan);
  }
  function mopAny(s){
    return ((s&&s.annots)||[]).some(function(a){
      return a&&!a.hide&&animPaths(a).length>0;});
  }
  /* ...and one shown on the scrolling page: what it starts, what was still
     moving in the frame before, and how long the longest of them takes,
     seconds. `on` is the page's list, [{i, m, t0}]. */
  function mopFrame(root,on){
    var lay=root.querySelector('.annot-layer'),now=performance.now(),mx=0;
    if(!lay) return 0;
    $$('[data-jv-p]',root).forEach(function(el){
      var ms=[];
      try{ms=JSON.parse(el.getAttribute('data-jv-p'))||[];}catch(e){}
      ms.forEach(function(m){
        on.push({i:el.getAttribute('data-idx'),m:m,t0:now});
        var len=mopLen(m);
        if(isFinite(len)&&len>mx) mx=len;
      });
    });
    on.forEach(function(r){
      if(now-r.t0>=mopLen(r.m)) return;
      $$('[data-idx="'+r.i+'"]',root).forEach(function(el){
        try{mopMove(el,r.m,lay.offsetWidth,lay.offsetHeight,now-r.t0);}
        catch(e){}});
    });
    return Math.max(mx/1000,chsFrame(root));
  }
  /* ---- PowerPoint's p:animMotion ---------------------------------------- */
  /* PURE. A path as PowerPoint writes one: shares of the slide, from the
     object's own place on it -- so a later path, which starts where the one
     before ended, is written from there (`base`) */
  function mopPptx(p,base){
    var b=base||[0,0];
    function n(v){
      var t=(v/100).toFixed(5).replace(/0+$/,'').replace(/\.$/,'');
      return t==='-0'?'0':t;
    }
    var d='M '+n(p.pts[0][0]+b[0])+' '+n(p.pts[0][1]+b[1]);
    mopSegs(p).forEach(function(g){
      d+=' '+g[0];
      for(var i=1;i<g.length;i+=2) d+=' '+n(g[i]+b[0])+' '+n(g[i+1]+b[1]);
    });
    return d+' E';
  }
  /* PURE. ...and one read back, as {k, pts}: the kind it is if it is one of
     ours, else its own curves. Null for a path that goes nowhere. */
  function mopFromPptx(d,base){
    var b=base||[0,0],tok=String(d||'')
      .match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[MLCZEmlcze]/g)
      ||[];
    var at=[0,0],start=null,segs=[],cmd='',i=0;
    function num(){return parseFloat(tok[i++]);}
    while(i<tok.length){
      if(/^[A-Za-z]$/.test(tok[i])) cmd=tok[i++];
      else if(!cmd){i++;continue;}
      var C=cmd.toUpperCase(),rel=cmd!==C;
      if(C==='E') break;
      if(C==='Z'){
        if(start) segs.push(['L',start[0],start[1]]);
        at=start||at;cmd='';continue;
      }
      var need=C==='C'?6:2,v=[];
      for(var k=0;k<need;k++){
        var w=num();
        if(!isFinite(w)) break;
        v.push(w*100+(rel?at[k%2]:0));
      }
      if(v.length<need) break;
      at=[v[need-2],v[need-1]];
      if(C==='M'){if(!start) start=at;cmd=rel?'l':'L';}
      else segs.push([C].concat(v));
    }
    if(!start) start=[0,0];
    var prev=start;
    segs=segs.filter(function(g){
      var e=[g[g.length-2],g[g.length-1]];
      var same=g[0]==='L'&&Math.hypot(e[0]-prev[0],e[1]-prev[1])<0.01;
      prev=e;
      return !same;
    });
    if(!segs.length) return null;
    function off(q){return [+(q[0]-b[0]).toFixed(2),+(q[1]-b[1]).toFixed(2)];}
    var ends=[start].concat(segs.map(function(g){
      return [g[g.length-2],g[g.length-1]];}));
    var kinds=segs.map(function(g){return g[0];}).join('');
    if(!/C/.test(kinds))
      return {k:segs.length===1?'line':'poly',pts:ends.map(off)};
    /* is it one of ours: the same lines and cubics from a few of its ends */
    function like(k,pts){
      var mine=mopSegs({k:k,pts:pts}),big=0,bad=0;
      if(mine.length!==segs.length) return false;
      ends.forEach(function(e){
        big=Math.max(big,Math.hypot(e[0]-start[0],e[1]-start[1]));});
      mine.forEach(function(g,n){
        if(g[0]!==segs[n][0]){bad=1e9;return;}
        for(var m=1;m<g.length;m++) bad=Math.max(bad,Math.abs(g[m]-segs[n][m]));
      });
      return bad<=Math.max(0.05,big*0.03);
    }
    var tries=[];
    if(kinds==='CCCC') tries.push(['circle',[ends[0],ends[1],ends[2]]]);
    if(kinds==='CC') tries.push(['arc',[ends[0],ends[1],ends[2]]]);
    if(kinds==='LCCCCL') tries.push(['loop',[ends[0],ends[3],ends[2],ends[6]]]);
    if(/^CC+$/.test(kinds)) tries.push(['curve',ends]);
    for(var q=0;q<tries.length;q++)
      if(like(tries[q][0],tries[q][1]))
        return {k:tries[q][0],pts:tries[q][1].map(off)};
    var pts=[off(start)],p0=start;
    segs.forEach(function(g){
      var e=[g[g.length-2],g[g.length-1]];
      if(g[0]==='C') pts.push(off([g[1],g[2]]),off([g[3],g[4]]),off(e));
      else pts.push(off([p0[0]+(e[0]-p0[0])/3,p0[1]+(e[1]-p0[1])/3]),
        off([p0[0]+(e[0]-p0[0])*2/3,p0[1]+(e[1]-p0[1])*2/3]),off(e));
      p0=e;
    });
    return {k:'bez',pts:pts};
  }
  /* PURE. Numbers at moments evenly spaced in time, as the few of them that
     straight lines between come within `off` of all the others:
     [[share of the time, number], ...] */
  function mopFew(v,off){
    var n=v.length-1,keep=[0,n],todo=[[0,n]],q,i,d,far,at;
    while(todo.length){
      q=todo.pop();far=off;at=-1;
      for(i=q[0]+1;i<q[1];i++){
        d=Math.abs(v[i]-v[q[0]]-(v[q[1]]-v[q[0]])*(i-q[0])/(q[1]-q[0]));
        if(d>far){far=d;at=i;}
      }
      if(at>0){keep.push(at);todo.push([q[0],at],[at,q[1]]);}
    }
    return keep.sort(function(x,y){return x-y;}).map(function(k){
      return [+(k/n).toFixed(5),v[k]];});
  }
  /* PURE. A CSS easing as a function: how far along at a share of the time */
  function mopPace(e){
    var c=/\(([^)]*)\)/.exec(e||''),
      b=c?c[1].split(',').map(Number):{linear:[0,0,1,1],'ease-in':[0.42,0,1,1],
        'ease-out':[0,0,0.58,1]}[e||'']||[0.42,0,0.58,1];
    function at(p,q,u){return 3*(1-u)*(1-u)*u*p+3*(1-u)*u*u*q+u*u*u;}
    return function(t){
      var lo=0,hi=1,u,i;
      if(t<=0||t>=1) return t<=0?0:1;
      for(i=0;i<30;i++){u=(lo+hi)/2;if(at(b[0],b[2],u)<t) lo=u; else hi=u;}
      return at(b[1],b[3],u);
    };
  }
  /* PURE. A move for the .pptx writer: what it does to its object from
     moment to moment, {x, y, turn, w, h, op}, each as mopFew has it and
     there only when it does something -- shares of the page from the object's
     own place, degrees, times its size, and how solid. `base` and `was` are
     where the paths before it left the object, and the pace it is given
     (`ease`) is in the numbers. Null for one that does nothing. */
  function mopPptxKeys(p,base,was){
    var n=p.pts.length-1,tr=p.tr||{},pace=mopPace(p.ease),
      N=p.ease==='linear'?n:Math.max(n,60),out={};
    function put(k,get,off,digits){
      var v=[],i,at,j,f;
      for(i=0;i<=N;i++){
        /* past an end, on as the last two were going */
        at=p.ease==='linear'?i:pace(i/N)*n;
        j=Math.max(0,Math.min(n-1,Math.floor(at)));f=at-j;
        v.push(+(get(j)+(get(j+1)-get(j))*f).toFixed(digits));
      }
      out[k]=mopFew(v,off);
    }
    function any(l,is){
      return !!l&&l.some(function(q){return Math.abs(q-is)>1e-6;});}
    [['x',0],['y',1]].forEach(function(q){
      if(any(p.pts.map(function(z){return z[q[1]];}),0)) put(q[0],function(i){
        return (p.pts[i][q[1]]+base[q[1]])/100;},0.0004,5);});
    if(any(tr.turn,0)) put('turn',function(i){
      return tr.turn[i]+was.turn;},0.15,2);
    [['w','sx'],['h','sy']].forEach(function(q){
      if(any(tr[q[1]],1)) put(q[0],function(i){
        return tr[q[1]][i]*was[q[1]];},0.002,4);});
    if(any(tr.op,1)) put('op',function(i){
      return Math.max(0,Math.min(1,tr.op[i]*was.op));},0.006,3);
    return Object.keys(out).length?out:null;
  }
  /* an object's paths for the .pptx writer: each with the step it is on (a
     slide's, bsteps) and its place from the object's own. A move goes as
     what it does from moment to moment. What was made on a click before
     `from` is over: `left` is how that left the object, {x, y, turn, sx, sy,
     op}, and what comes after goes on from there. */
  function mopPptxList(a,bsteps,bstop,from){
    var base=[0,0],was=mopTrThen(MOP_TR,MOP_TR),list=[];
    animPaths(a).forEach(function(o){
      var st=bsteps[o.p.at],v=mopOpt(o.p),code=o.p.k==='code',
        stop=st!=null&&bstop&&bstop[st]!=null?bstop[st]:st,r=mopRest(o.p);
      if(stop!=null&&stop<(from||0)){
        var l=list.left||Object.assign({x:0,y:0},MOP_TR);
        list.left=Object.assign({x:l.x+r[0],y:l.y+r[1]},
          mopTrThen(l,mopTrRest(o.p)));
        return;
      }
      var keys=code?mopPptxKeys(o.p,base,was):null;
      if(st!=null&&(!code||keys)){
        list.push({step:st,stop:stop,
          k:o.p.k,d:code?'':mopPptx(o.p,base),dur:v.dur,
          ease:code?'linear':v.ease,back:v.back?1:0,rep:v.rep,
          dl:v.dl,after:v.after});
        if(keys){
          list[list.length-1].keys=keys;
          list[list.length-1].eg=o.p.eg||'';
        }
      }
      base=[base[0]+r[0],base[1]+r[1]];
      was=mopTrThen(was,mopTrRest(o.p));
    });
    return list;
  }
  /* PURE. A move from the reader's {keys, rel, dur, eg} (pptx_read.py): its
     moments, from where the paths before it left the object, and code that
     says the same. Null for one that does nothing. */
  function mopFromKeys(x,base,was){
    var n=cdmCount(x.dur),rel=[].concat(x.rel||[]),got={},
      from={x:base[0]/100,y:base[1]/100,turn:was.turn,w:was.sx,h:was.sy,
        op:was.op},p={k:'code',pts:[]},tr={},i;
    function all(v){return typeof v==='number'&&isFinite(v);}
    Object.keys(from).forEach(function(c){
      var l=x.keys[c],times=/^(w|h|op)$/.test(c),is=times?1:0;
      if(!Array.isArray(l)||!l.length||l.length>2000||!l.every(function(q){
        return Array.isArray(q)&&all(q[0])&&all(q[1]);})) return;
      l=l.map(function(q){
        return [q[0],+(rel.indexOf(c)>=0?q[1]:!times?q[1]-from[c]
          :from[c]?q[1]/from[c]:q[1]).toFixed(5)];});
      if(l.some(function(q){return Math.abs(q[1]-is)>1e-4;})) got[c]=l;
    });
    if(!Object.keys(got).length) return null;
    function at(c,t,is,digits){
      var l=got[c],j=1;
      if(!l) return is;
      while(j<l.length-1&&t>l[j][0]) j++;
      var a=l[j-1]||l[0],b=l[j]||a,f=b[0]>a[0]?(t-a[0])/(b[0]-a[0]):1;
      return +(a[1]+(b[1]-a[1])*Math.max(0,Math.min(1,f))).toFixed(digits);
    }
    for(i=0;i<n;i++) p.pts.push([+(at('x',i/(n-1),0,6)*100).toFixed(3),
      +(at('y',i/(n-1),0,6)*100).toFixed(3)]);
    [['turn','turn',0,2],['sx','w',1,4],['sy','h',1,4],['op','op',1,3]]
      .forEach(function(q){
        if(got[q[1]]) tr[q[0]]=p.pts.map(function(_,k){
          var v=at(q[1],k/(n-1),q[2],q[3]);
          return q[0]==='op'?Math.max(0,Math.min(1,v)):v;});});
    if(Object.keys(tr).length) p.tr=tr;
    return Object.assign(p,cdmFromKeys(x.eg,got));
  }
  /* ...and from the reader's: [{step, d, dur, accel, decel, bounce, back,
     rep, dl, after}], or `keys` for `d` */
  function mopFromList(list){
    var base=[0,0],was=mopTrThen(MOP_TR,MOP_TR),out=[];
    (Array.isArray(list)?list:[]).forEach(function(x){
      var code=!!(x&&x.keys&&typeof x.keys==='object'),
        g=code?mopFromKeys(x,base,was):mopFromPptx(x&&x.d,base);
      if(!g||typeof x.step!=='number') return;
      var p=Object.assign({at:x.step},g);
      mopPut(p,'dur',Math.round(mopNum(x.dur,2,0.1,60)*100)/100);
      mopPut(p,'ease',x.bounce?MOP_EASE[4][0]:(x.accel&&x.decel)?''
        :x.accel?'ease-in':x.decel?'ease-out':'linear');
      if(x.back) p.back=1;
      if(x.rep!=null) mopPut(p,'rep',Math.round(mopNum(x.rep,1,0,50)));
      mopPut(p,'dl',Math.round(mopNum(x.dl,0,0,60)*100)/100);
      if(animAfterSec(x.after)) p.after=animAfterSec(x.after);
      out.push(p);
      var r=mopRest(p);
      base=[base[0]+r[0],base[1]+r[1]];
      was=mopTrThen(was,mopTrRest(p));
    });
    return out;
  }
