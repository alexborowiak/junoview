/* 48q3-mark-steps.js: a mark on something that turns into something else:
   where it is at each step, and how it gets there.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A mark on something that has steps ----
     On the slide it is where the lit step has it, for the tools, as the
     object is that step (47f). A file, an undo step and a small picture of
     the slide have it where it is as the object arrives, whichever step was
     lit last: `_home` is that, and no loop over the mark comes across it. */
  var MK_PUT=['x','y','w','h','pts','pw','more','rot','sw'],
    MK_PUTM=['b','q','s','z'];
  /* A copy of the mark as it is with what it is on at other steps, `at` of
     each object: null when its words are in none of them, and undefined when
     there is no telling. They are drawn in a layer of their own. */
  function mkAt(layer,s,a,at){
    var on=mkHosts(s,a).map(function(i){return s.annots[i];}),
      c=Object.assign({},a,{mk:Object.assign({},a.mk)}),q;
    var sl=stpSheet(s,on.map(function(h){return stpHas(h)?stpAt(h,at(h)):h;}));
    sl.annots.forEach(function(v,i){if(on[i].anch) v.anch=on[i].anch;});
    stpBeside(layer,function(L){
      stpAlone(L,sl);
      if(sl.annots.some(function(v,i){return hasMaths(v)&&!L.querySelector(
        '.an-item[data-idx="'+i+'"] mjx-container');})) return;
      sl.annots.push(c);
      q=mkPlace(L,sl,c,false);
    });
    if(q&&!q.gone) mkTake(c,q);
    return q===undefined?q:q&&q.gone?null:c;
  }
  function mkHome(layer,s,a){
    var on=mkHosts(s,a).map(function(i){return s.annots[i];}),key,c;
    if(!on.some(function(h){
      return stpHas(h)&&(h.stp?h.stp.k:0)!==chsFirst(h);})){
      delete a._home;delete a.toJSON;
      return;
    }
    /* it is worked out again when either of the two has changed */
    key=JSON.stringify([on.map(function(h){return stpAt(h,chsFirst(h));}),
      mkBare(a),a.mk.t,a.mk.w]);
    if(a._home&&a._home.key===key) return;
    c=mkAt(layer,s,a,chsFirst);
    if(c===undefined) c=a._home&&a._home.c;
    [['_home',{key:key,c:c}],['toJSON',mkJson]].forEach(function(q){
      Object.defineProperty(a,q[0],{value:q[1],configurable:true,
        writable:true,enumerable:false});});
  }
  /* PURE. The mark `o` where its copy `c` is, and drawn as that */
  function mkPlaced(o,c){
    function put(to,from,keys){
      keys.forEach(function(k){
        if(k in from) to[k]=from[k]; else delete to[k];});
      return to;
    }
    o=put(Object.assign({},o),c,MK_PUT);
    o.mk=put(Object.assign({},o.mk),c.mk,MK_PUTM);
    return o;
  }
  function mkJson(key){          /* as stpJson, 47f */
    var c=key===''||!this._home?null:this._home.c;
    return c?mkPlaced(this,c):Object.assign({},this);
  }
  /* PURE. A mark in a small picture of its slide, where an object is the
     one it arrives as (stpArrives, 47f): not there when its words are not. */
  function mkSeen(s,a){
    var h=mkHosts(s,a),o=h.length===1&&a.mk.t?s.annots[h[0]]:null,v,now,r;
    if(o&&o.k==='text'&&!o.maths&&stpHas(o)&&chsOf(o).length){
      v=stpSeen(o);now=mkRaw(v.text);
      r=mkFindIn(mkTold(null,v,now,false),a.mk,now);
      if(!r||r[1]<=r[0]) return Object.assign({},a,{hide:true});
    }
    return a._home&&a._home.c?mkPlaced(a,a._home.c):a;
  }
  /* ---- A mark as its object turns into something else ----
     It goes from where it was to where the object now has it, as the object
     goes (itemTween, 47g) and by the same clock. One whose words are in only
     one of the two comes or goes. */
  /* where a mark is drawn: {b: its box, r: how far it is turned, off: it is
     not seen} */
  function mkSpot(el){
    var st=el.style;
    return {off:!!el._mkOff||st.display==='none',
      r:+(/rotate\(([-\d.]+)/.exec(st.transform)||[0,0])[1],
      b:[st.left,st.top,st.width,st.height].map(parseFloat)};
  }
  /* PURE. ...and where a copy of it would be (mkAt) */
  function mkSpotOf(c){
    var p=c&&anchorPos(c,c.w,c.h);
    return c?{off:false,r:+c.rot||0,b:[p.x,p.y,c.w,c.h]}:{off:true};
  }
  function mkSame(p,q,by){       /* PURE */
    return p.off||q.off?p.off===q.off:p.r===q.r&&p.b.every(function(v,j){
      return Math.abs(v-q.b[j])<(by||0.01);});
  }
  function mkEl(layer,s,a){
    return layer.querySelector('.an-draw[data-idx="'
      +((s&&s.annots)||[]).indexOf(a)+'"]');}
  /* ...and all of a slide's, by mark */
  function mkSpots(layer,s){
    var out=new Map();
    ((s&&s.annots)||[]).forEach(function(a){
      var el=mkOf(a)&&mkEl(layer,s,a);
      if(el) out.set(a,mkSpot(el));});
    return out;
  }
  /* The marks on object `i` alone that go somewhere as it makes the steps
     `g`: [[the mark, its element, where it is as each of them begins, how
     long each takes]]. `was`: where they were (mkSpots). */
  function mkMoves(layer,s,i,was,g){
    var out=[],o=s.annots[i],ms=chsMs(o,g),ks=chsFroms(g).slice(1);
    /* a chart is in the same place at every step */
    if(!stpHas(o)){ks=[];ms=[chsLong(o,g)*1000];}
    was.forEach(function(p,a){
      var h=mkHosts(s,a),el=h.length===1&&h[0]===i&&mkEl(layer,s,a),q,at;
      if(!el||/\ban-(prebuild|anim-)/.test(el.className)) return;
      q=mkSpot(el);
      at=[p].concat(ks.map(function(k){
        var c=mkAt(layer,s,a,function(){return k;});
        return c===undefined?q:mkSpotOf(c);}));
      if(at.some(function(x){return !mkSame(x,q);})) out.push([a,el,at,ms]);
    });
    return out;
  }
  /* One mark's way, `at` milliseconds into it: `was` is where it is as each
     change of object `on` begins, and `ms` how long each takes. The object
     knows best how far it is (`_morph`). It goes into an exported page as
     text (htmlPlayer), so it uses nothing round it. */
  function mkGo(el,was,ms,at,on){
    var st=el.style,lay=el.parentNode,op=st.opacity===''?1:+st.opacity;
    var W=el.ownerDocument.defaultView,all=0,t=0,k=[],an,b,seen,h;
    var to={off:st.display==='none',
      r:+(/rotate\(([-\d.]+)/.exec(st.transform)||[0,0])[1],
      b:[st.left,st.top,st.width,st.height].map(parseFloat)};
    ms.forEach(function(m){all+=m;});
    h=lay&&lay.querySelector('.an-item[data-idx="'+on+'"]');
    if(h&&h._morph) at=W.performance.now()-h._morph.t0;
    was=was.concat(to);
    seen=was.filter(function(q){return !q.off;});
    if(!el.animate||!lay||at>=all||!seen.length) return;
    b=seen[seen.length-1].b;
    /* gone at the end, it is where it was seen last until then */
    if(to.off) ['left','top','width','height'].forEach(function(q,j){
      st[q]=b[j]+'%';});
    function put(f,o,q){
      k.push({offset:f<all?f/all:1,opacity:o,transform:'translate('
        +((q.b[0]+q.b[2]/2-b[0]-b[2]/2)*lay.offsetWidth/100).toFixed(2)+'px,'
        +((q.b[1]+q.b[3]/2-b[1]-b[3]/2)*lay.offsetHeight/100).toFixed(2)
        +'px) rotate('+q.r.toFixed(2)+'deg) scale('
        +(q.b[2]/b[2]).toFixed(4)+','+(q.b[3]/b[3]).toFixed(4)+')'});
    }
    ms.forEach(function(m,j){
      var p=was[j],q=was[j+1],f=(j?1:0)+(j+1<ms.length?2:0),i,e;
      if(p.off||q.off){
        e=p.off?q.off?seen[0]:q:p;
        put(t,p.off?0:op,e);
        put(t+m*(p.off?0.65:0.35),0,e);
        put(t+m,q.off?0:op,e);
      } else for(i=0;i<=24;i++){
        e=i/24;                  /* itemTween's pace */
        e=f?3*e*e-2*e*e*e+(f&1?e*e*e-2*e*e+e:0)+(f&2?e*e*e-e*e:0)
          :0.5>e?4*e*e*e:1-Math.pow(2-2*e,3)/2;
        put(t+m*i/24,op,{r:p.r+(((q.r-p.r)%360+540)%360-180)*e,
          b:p.b.map(function(v,n){return v+(q.b[n]-v)*e;})});
      }
      t+=m;
    });
    st.display='';
    an=el._mkGo=el.animate(k,{duration:all});
    an.startTime=W.performance.now()-at;
    an.onfinish=an.oncancel=function(){
      if(el._mkGo!==an) return;
      el._mkGo=null;
      if(to.off) st.display='none';
    };
  }
  /* In a show. `ctx` is where what moves is kept (mopCtx, 48e): so is where
     the marks were and which are on their way, for a slide drawn again in
     the middle of it, and the presenter's copy, to go on from there. */
  function mkAlong(layer,s,ctx){
    var was=ctx.mkS===s?ctx.mkAt:null,by={},on=new Map();
    (s.annots||[]).forEach(function(h,i){
      var c=chsGoing(ctx,h,i);
      if(!c) return;
      by[i]=c.t0;                /* the change they were last told of */
      if(!was) return;
      if(ctx.mkBy[i]===c.t0) ctx.mkOn.forEach(function(g,a){
        if(g.i===i) on.set(a,g);});
      else mkMoves(layer,s,i,was,c.g).forEach(function(q){
        on.set(q[0],{was:q[2],ms:q[3],t0:c.t0,i:i});});
    });
    ctx.mkS=s;ctx.mkBy=by;ctx.mkOn=on;ctx.mkAt=mkSpots(layer,s);
    mkGoOn(layer,s,ctx);
  }
  function mkGoOn(layer,s,ctx){
    if(ctx.mkS===s) ctx.mkOn.forEach(function(g,a){
      var el=mkEl(layer,s,a);
      if(el&&!el._mkGo) mkGo(el,g.was,g.ms,performance.now()-g.t0,g.i);});
  }
  /* A frame of an exported page (chsMark, 47c): what the marks on object `i`
     do as it makes the steps `g`, from the frame before */
  function mkMark(page,s,i,g){
    var was=page.previousElementSibling,
      layer=page.querySelector('.annot-layer');
    if(was&&layer) mkMoves(layer,s,i,mkSpots(was,s),g).forEach(function(q){
      q[1].setAttribute('data-jv-h',JSON.stringify([q[2],q[3],i]));});
  }
  /* ---- In a .pptx ----
     A mark is put where the words it is on are, on a slide nobody has looked
     at since they changed too. What it is on is an object for each of its
     steps there (stpPptx, 47f), and the mark is one for each place that gives
     it. [[the mark there, what is said of it]], or null when there is no
     telling: a picture has its size only once it is loaded. The first comes
     as the mark does, and the last goes as it does. Without `clk` there are
     no clicks, and it is where they would leave it. */
  function mkPptx(s,a,plan,clk){
    var hs=mkHosts(s,a).map(function(i){return s.annots[i];}),
      st=a.anim?slideBuildSteps(s).map[a.anim.order||0]:null,
      from=st==null?-1:plan.stop[st]==null?st:plan.stop[st],
      to=animOutStop(s,a),at=[-1],out=[],pg=pageOf(s),h=540,tell=hs.length>0;
    hs.forEach(function(o){
      if(!/^(text|rect|chart|table|code|draw|arrow)$/.test(o.k)) tell=false;
      if(stpHas(o)) chsStops(s,o,plan).forEach(function(v){
        if(v!=null&&at.indexOf(v)<0) at.push(v);});});
    if(!tell) return null;
    at.sort(function(x,y){return x-y;});
    if(!clk){at=at.slice(-1);from=-1;to=null;}
    if(to==null) to=Infinity;
    stpAway(s,Math.round(h*pg.aw/pg.ah)||960,h,function(layer){
      at.forEach(function(v,n){
        var end=n+1<at.length?at[n+1]:Infinity,p=out[out.length-1],c;
        if(!tell||end<=from||v>=to) return;
        c=mkAt(layer,s,a,function(o){
          return chsAfterClick(o,chsStops(s,o,plan).filter(function(x){
            return x!=null&&x<=v;}).length);});
        if(c===undefined) tell=false;
        else if(c&&p&&p.to===v&&mkSame(mkSpotOf(p.c),mkSpotOf(c),0.15))
          p.to=end;
        else if(c) out.push({c:c,at:v,to:end});
      });
    });
    if(!tell) return null;
    return out.map(function(p,n){
      var on={own:a.name};
      if(out.length>1) on.name=(a.name||mkDef(a.mk.f)[2])+', place '+(n+1)
        +' of '+out.length;
      if(p.at>from){on.cwIn=p.at;on.cwAfter=autoAfter(s,p.at);}
      if(p.to<to) on.cwOut=p.to;
      return [p.c,on];
    });
  }
  /* ...and one shown on the scrolling page (chsFrame) */
  function mkFrame(root){
    $$('[data-jv-h]',root).forEach(function(el){
      var g=JSON.parse(el.getAttribute('data-jv-h'));
      mkGo(el,g[0],g[1],0,g[2]);});
  }
