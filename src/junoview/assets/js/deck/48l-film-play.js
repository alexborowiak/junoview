/* 48l-film-play.js: an animated drawing on a slide, still and playing.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An animated drawing on a slide ----
     A picture (`image`) with a `film` (48h; not the film strip, which is
     the row of slides):

       lang, src    the code that drew it, and its language
       eg           the drawing of the gallery it began as
       dur          seconds from one end to the other
       rep          how many times (0: until its slide is left)
       back         1: and back again each time
       hold         1: it waits for a click before it begins
       still        the moment that stands for it, 0 to 1
       stops        where wait() stops it for a click, 0 to 1
       n, h, s, d   how many moments, its height, its words, the moments
       pal, of      what the picture's `src` is drawn in, and its length

     The picture's own `src` is one moment as an SVG, so whatever knows
     nothing of films (a thumbnail, a PDF, a .pptx, an older Junoview) has a
     picture. `of` tells one put in its place, whose film this is not.

     Code ran once, when it was made. Nothing here runs any. */
  var FLM=null;
  function flmKit(){return FLM||(FLM=filmKit());}
  function isFilm(a){
    var f=a&&a.k==='image'&&a.film;
    return !!(f&&typeof f==='object'&&typeof f.d==='string'&&f.d
      &&Array.isArray(f.s)&&f.n>0
      &&(!a.src||f.of===a.src.length||/;jvp=/.test(a.src.slice(0,60))));
  }
  /* PURE. Its settings, whatever a file says they are */
  function flmOpt(f){
    var stops=(Array.isArray(f.stops)?f.stops:[]).map(Number)
      .filter(function(v,i,all){return v>=0&&v<1&&all.indexOf(v)===i;})
      .sort(function(a,b){return a-b;}).slice(0,60);
    if(f.hold&&stops[0]!==0) stops.unshift(0);
    return {dur:mopNum(f.dur,6,0.1,120),still:mopNum(f.still,0.5,0,1),
      rep:Math.round(mopNum(f.rep,0,0,1000)),back:f.back?1:0,
      h:mopNum(f.h,5625,50,1e6),stops:stops};
  }
  /* how many clicks it takes on its slide (extraStops) */
  function flmClicks(a){return isFilm(a)?flmOpt(a.film).stops.length:0;}
  /* what its click number `c` does, 1 the first */
  function flmSay(a,c){
    var o=flmOpt(a.film),n=o.stops.length;
    if(o.stops[0]===0){
      if(c<2) return 'starts';
      c--;n--;}
    return 'part '+(c+1)+' of '+(n+1);
  }

  /* The films last read, the newest first. Found by their text: undo, a
     copy and a layout's objects are new objects of the same film. */
  var flmBooks=[],FLM_KEEP=12e6;
  function flmKept(f){
    var i,e,all=0;
    for(i=0;i<flmBooks.length;i++) if(flmBooks[i].n===f.n&&flmBooks[i].d===f.d){
      e=flmBooks.splice(i,1)[0];
      flmBooks.unshift(e);
      return e;
    }
    e={d:f.d,n:f.n,F:[],size:0,stills:{}};
    try{e.F=flmKit().read(f.d,Math.max(1,Math.min(4000,f.n|0)));}
    catch(x){}                      /* a damaged one is its still */
    e.F.forEach(function(fr){fr.forEach(function(c){e.size+=c.length;});});
    flmBooks.unshift(e);
    flmBooks=flmBooks.filter(function(b,j){
      all+=b.size;
      return !j||(all<FLM_KEEP&&j<60);});
    return e;
  }

  /* ---- Still ---- */
  /* the colours and the typeface of slide s */
  function flmPal(s){
    var p=mmdPal(s);
    p.font=mmdFont();
    return p;
  }
  function flmPalKey(pal){
    var t=JSON.stringify(pal),h=5381;
    for(var i=0;i<t.length;i++) h=(h*33^t.charCodeAt(i))>>>0;
    return h.toString(36);
  }
  /* one moment of it as a picture */
  function flmPicture(f,k,pal){
    var K=flmKit(),o=flmOpt(f);
    return mmdUriOf(K.svg(K.at(flmKept(f).F,k,o.dur),o.h,f.s,
      K.inks(f.s,pal)));
  }
  /* what stands for picture `a` on slide s (picSrc): its `src`, or that
     moment in the slide's colours when they are not the ones it is in */
  function flmStill(a,s){
    var f=a.film,pal=flmPal(s),key=flmPalKey(pal);
    if(a.src&&f.pal===key) return a.src;
    var e=flmKept(f),id=key+' '+flmOpt(f).still;
    if(!e.F.length) return a.src||'';
    return e.stills[id]||(e.stills[id]=flmPicture(f,flmOpt(f).still,pal));
  }

  /* ---- Playing ----
     filmShow(K) puts a canvas over a film's picture and draws on it, as
     often as the screen does, for as long as there is something to show. A
     run {part, t0, rest} says which part of the film plays, since when,
     and whether it only stands at the end of it; several canvases may
     follow one (the room's and the presenter's). `m` is what plays:
     {F the moments, s words, pal inks(), h, dur, rep, back, stops, still}.

     A film waits for a click at each of its stops, so it is as many parts
     and one more. Part -1 is all of it, straight through.

     Carried into the exported page as text, as filmKit is: it uses nothing
     from this closure, and has no "<" followed by "/". */
  function filmShow(K){
    var on=[],going=[],pad=null,within=null;
    /* how far through is a run, `now` in milliseconds: {k, over} */
    function where(m,run,now){
      var n=m.stops.length,p=Math.min(n,run.part),last=p===n||p<0,
        a=p>0?m.stops[p-1]:0,b=last?1:m.stops[p];
      if(run.at!=null) return {k:run.at,over:true};
      if(run.rest) return {k:!last?b:m.rep&&!m.back?1:Math.max(a,m.still),
        over:true};
      if(b<=a) return {k:b,over:true};
      return K.when({dur:m.dur,from:a,to:b,rep:last?m.rep:1,
        back:last?m.back:0},(now-run.t0)/1000);
    }
    /* how long a part takes, in seconds: 0 when it goes on for ever */
    function lasts(m,part){
      var n=m.stops.length,last=part>=n||part<0,a=part>0?m.stops[part-1]:0;
      if(last&&!m.rep) return 0;
      return ((last?1:m.stops[part])-a)*m.dur
        *(last?m.rep*(m.back?2:1):1);
    }
    /* The runs once a click has been taken: `seen` is what is on the slide,
       [{id, part, late}]. One whose part is the same goes on, one gone back
       to stands where its part ended, and any other starts. */
    function runs(was,seen,now,still){
      var out={};
      seen.forEach(function(x){
        var r=was[x.id];
        out[x.id]=r&&r.part===x.part?r:{part:x.part,t0:now+(x.late||0)*1000,
          rest:!!still||!!r&&r.part>x.part};
      });
      return out;
    }
    /* as many pixels as it covers on this screen. Asked a few times a
       second: a slide on its way in is not yet the size it will be. */
    function size(cv,f){
      var v=cv.ownerDocument.defaultView,r=cv.getBoundingClientRect(),
        up=cv.closest('.slide')||cv.parentNode,a=K.W/f.m.h,
        w=cv.offsetWidth,h=cv.offsetHeight,u=up.getBoundingClientRect();
      f.seen=r.bottom>0&&r.right>0&&v.innerHeight>r.top&&v.innerWidth>r.left;
      if(!w||!h){if(f.px) return;w=640;h=w/a;}
      var fits=v.getComputedStyle(cv).objectFit==='contain',
        k=up.offsetWidth&&u.width?u.width/up.offsetWidth:1,
        px=Math.round(Math.max(2,Math.min(2560,(fits?Math.min(w,h*a)
          :Math.max(w,h*a))*k*(v.devicePixelRatio||1))));
      if(f.px&&0.08>Math.abs(px/f.px-1)) return;
      f.px=px;f.k=-1;
      cv.width=px;cv.height=Math.max(2,Math.round(px/a));
    }
    function draw(cv,now){
      var f=cv._film,p=where(f.m,f.run,now);
      if(!f.px||now-f.asked>250){f.asked=now;size(cv,f);}
      if(p.k===f.k) return p.over;
      f.k=p.k;
      var g=cv.getContext('2d');
      if(!g) return true;
      g.clearRect(0,0,cv.width,cv.height);
      K.paint(g,K.at(f.m.F,p.k,f.m.dur),cv.width/K.W,f.m.s,f.m.pal,
        function(w,h){
          if(!pad) pad=cv.ownerDocument.createElement('canvas');
          if(w>pad.width) pad.width=w;
          if(h>pad.height) pad.height=h;
          return pad;
        });
      return p.over;
    }
    /* a window's own turn at drawing, while any film in it has not ended */
    function go(v){
      if(!v||going.indexOf(v)>=0) return;
      going.push(v);
      v.requestAnimationFrame(function turn(){
        var now=performance.now(),busy=false,seen=false;
        on=on.filter(function(cv){return cv.isConnected;});
        on.forEach(function(cv){
          if(cv.ownerDocument.defaultView!==v
            ||within&&!within.contains(cv)) return;
          try{if(draw(cv,now)) return;}catch(e){return;}
          busy=true;
          if(cv._film.seen) seen=true;
        });
        if(!busy) going.splice(going.indexOf(v),1);
        else if(seen) v.requestAnimationFrame(turn);
        else v.setTimeout(turn,200);
      });
    }
    /* film `m` over picture `img`, as `run` says */
    function mount(img,m,run){
      var cv=img._film,d=img.ownerDocument;
      if(!cv||cv.parentNode!==img.parentNode){
        cv=img._film=d.createElement('canvas');
        cv.className=img.className+' an-film';
        cv.style.cssText=img.style.cssText;
        cv.setAttribute('role','img');
        cv.setAttribute('aria-label',img.alt||'');
        if(img.getAttribute('aria-hidden')) cv.setAttribute('aria-hidden','true');
        img.parentNode.insertBefore(cv,img.nextSibling);
        img.style.display='none';
      }
      cv._film={m:m,run:run,k:-1,asked:0};
      if(0>on.indexOf(cv)) on.push(cv);
      try{draw(cv,performance.now());}catch(e){}
      go(d.defaultView);
      return cv;
    }
    /* wherever film `of` plays, `m` in its place and at the same moment */
    function swap(of,m){
      on.forEach(function(cv){
        var f=cv._film;
        if(f.of!==of) return;
        if(f.m.h!==m.h) f.px=0;
        f.m=m;f.k=-1;
        go(cv.ownerDocument.defaultView);
      });
    }
    /* the picture again; `root` may be a copy, which has the canvas and
       nothing on it */
    function off(root){
      [].forEach.call(root.querySelectorAll('canvas.an-film'),function(cv){
        var img=cv.previousElementSibling;
        if(img){img.style.display='';img._film=null;}
        cv.remove();
      });
    }
    /* only those in `el` are drawn, until it is null again: a show over the
       page they are on */
    function only(el){
      within=el;
      on.forEach(function(cv){go(cv.ownerDocument.defaultView);});
    }
    return {where:where,lasts:lasts,runs:runs,mount:mount,swap:swap,off:off,
      only:only};
  }
  var FLMS=null;
  function flmShow(){return FLMS||(FLMS=filmShow(flmKit()));}
  /* what filmShow plays of a film on slide s, or what a slider on the slide
     has made of it (48t); null when it cannot be read */
  function flmPlays(f,s){
    var F=sldFilm(f)?null:flmKept(f).F;
    return F?F.length?flmModel(f,s,{f:F,s:f.s,h:flmOpt(f).h}):null
      :sldFilm(f);
  }
  /* ...and of moments that have just been drawn with its code */
  function flmModel(f,s,raw){
    var o=flmOpt(f);
    return {F:raw.f,s:raw.s,h:raw.h,dur:o.dur,rep:o.rep,back:o.back,
      stops:o.stops,still:o.still,pal:flmKit().inks(raw.s,flmPal(s))};
  }

  /* ---- In the show ----
     On the stage and in the Story while it plays. What is running is kept
     by object, so a click that draws the slide again does not start it
     again. */
  var flmLive={on:{},back:{}};
  function flmCtx(layer){
    if(mode!=='view'||printAll||!layer) return null;
    if(typeof storyPaint!=='undefined'&&storyPaint) return null;
    if(stage&&stage.contains(layer)) return flmLive;
    var r=typeof storyPlayRun!=='undefined'?storyPlayRun:null;
    return r&&r.ov&&r.ov.contains(layer)
      ?r.flm||(r.flm={on:{},back:{},asked:1}):null;
  }
  /* the part a film is on once the slide's clicks so far are taken */
  function flmPart(plan,i,a){
    var n=flmClicks(a),b=plan&&plan.base[i];
    return n&&b!=null?Math.max(0,Math.min(n,revealCount-b)):n&&!plan?-1:0;
  }
  /* the films drawn in `layer`: [{id, a, el, img, part, late}] */
  function flmDrawn(layer,s,plan,pre){
    var out=[];
    (s.annots||[]).forEach(function(a,i){
      if(!isFilm(a)||a.hide) return;
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]'),
        img=el&&el.querySelector('img.an-imgel');
      if(!img||el.classList.contains('an-prebuild')) return;
      out.push({id:pre?pre+i:a.oid||'#'+i,a:a,el:el,img:img,
        part:flmPart(plan,i,a),late:+(a.anim&&a.anim.delay)||0});
    });
    return out;
  }
  /* a slide has been drawn (paintAnnots), or a click taken on it */
  function flmPaint(layer,s,plan){
    if(mode==='edit'){
      if(stage&&stage.contains(layer)){
        flmLive={on:{},back:{}};
        flmTryPaint(layer,s);
      }
      return;
    }
    var ctx=flmCtx(layer);
    if(!ctx){flmStand(layer,s,plan);return;}
    var seen=flmDrawn(layer,s,plan),S=flmShow(),was=ctx.on;
    ctx.on=S.runs(was,seen,performance.now(),!ctx.asked&&!motionOK());
    flmMount(seen,ctx.on,s);
    /* what comes by itself after a part that a click began comes when the
       part has ended */
    seen.forEach(function(x){
      var r=ctx.on[x.id];
      if(r===was[x.id]||r.rest||x.part<1||typeof cascTail!=='number') return;
      cascTail=Math.max(cascTail,S.lasts(flmOpt(x.a.film),x.part));
    });
    if(ctx===flmLive) flmNext(s);
  }
  /* A still copy of a slide as it is after some of its clicks (the Story's
     pictures, a page for each click, the presenter's next): each drawing at
     the moment it waits at there. One with everything on it has what stands
     for the drawing, unless it is the last of a page for each click. */
  var flmWhole=false;
  function flmStand(layer,s,plan){
    if(!flmWhole&&(printAll||revealCount>9999)
      ||!layer.classList.contains('annot-layer')) return;
    flmDrawn(layer,s,plan).forEach(function(x){
      var f=x.a.film,o=flmOpt(f),n=o.stops.length;
      if(n) x.img.src=flmPicture(f,flmShow().where(o,
        {part:flmWhole?n:x.part,rest:1},0).k,flmPal(s));
    });
  }
  function flmMount(seen,on,s){
    seen.forEach(function(x){
      var r=on[x.id],cv=x.img._film;
      if(cv&&cv.isConnected&&cv._film.run===r&&cv._film.of===x.a.film) return;
      var m=flmPlays(x.a.film,s);
      if(m) flmShow().mount(x.img,m,r)._film.of=x.a.film;
    });
  }
  /* the slide's layout's own, behind it: they go on from slide to slide */
  function flmBack(slideEl,s){
    var lay=slideEl&&slideEl.querySelector('.slide-mast'),ctx=flmCtx(lay);
    if(!ctx){if(mode==='view'&&slideEl&&stage.contains(slideEl))
      flmLive.back={};return;}
    var mm=mastOf(s),syn=mm&&mastSynth(mm);
    if(!syn) return;
    var seen=flmDrawn(lay,syn,null,s.mast+':');
    ctx.back=flmShow().runs(ctx.back,seen,performance.now(),
      !ctx.asked&&!motionOK());
    flmMount(seen,ctx.back,s);
  }
  /* the films of the slide after this one, read while nothing happens:
     reading a long one is a tenth of a second */
  var flmNextT=0;
  function flmNext(s){
    clearTimeout(flmNextT);
    flmNextT=setTimeout(function(){
      if(mode!=='view'||!pres) return;
      var n=pres.slides[nextShown(pres.slides.indexOf(s),1)];
      ((n&&n.annots)||[]).forEach(function(a){
        if(isFilm(a)&&!a.hide) flmKept(a.film);});
    },700);
  }
  /* a copy of what is in the room: the presenter's slide (mopCopy), and one
     blown up. The same runs, so they are at the same moment. */
  function flmCopy(root,s){
    var lay=root.querySelector('.annot-layer'),mast=root.querySelector('.slide-mast'),
      mm=mast&&mastOf(s),syn=mm&&mastSynth(mm);
    if(lay) flmMount(flmDrawn(lay,s,flipPlan(s)).filter(function(x){
      return flmLive.on[x.id];}),flmLive.on,s);
    if(syn) flmMount(flmDrawn(mast,syn,null,s.mast+':')
      .filter(function(x){return flmLive.back[x.id];}),flmLive.back,s);
  }
  function flmTwin(from,to){
    var a=from.querySelectorAll('img.an-imgel');
    flmShow().off(to);
    [].forEach.call(to.querySelectorAll('img.an-imgel'),function(img,i){
      var cv=a[i]&&a[i]._film;
      if(cv&&cv._film)
        flmShow().mount(img,cv._film.m,cv._film.run)._film.of=cv._film.of;
    });
  }

  /* ---- On a page made of frames ----
     An exported page and the scrolling page are drawn once for every click
     (printFrames). A film's picture on each says which film it is, a place
     in the list `flmOut`, and which part plays: data-jv-d "3 1". */
  var flmOut=[];
  function flmMark(page,s,k){
    var lay=page.querySelector('.annot-layer'),
      mast=page.querySelector('.slide-mast'),mm=mast&&mastOf(s),
      syn=mm&&mastSynth(mm),was=revealCount,seen=[];
    try{
      revealCount=k==null?99999:k;
      if(lay) seen=flmDrawn(lay,s,k==null?null:flipPlan(s));
      if(syn) seen=seen.concat(flmDrawn(mast,syn,null,'m'));
    } finally {revealCount=was;}
    seen.forEach(function(x){
      var pal=flmPal(s),key=flmPalKey(pal),n=-1;
      flmOut.forEach(function(o,i){
        if(o.d===x.a.film.d&&o.key===key&&o.id===x.id) n=i;});
      if(n<0){
        var o=flmOpt(x.a.film);
        n=flmOut.push({id:x.id,key:key,d:x.a.film.d,n:x.a.film.n,s:x.a.film.s,
          pal:pal,h:o.h,dur:o.dur,rep:o.rep,back:o.back,stops:o.stops,
          still:o.still,late:x.late})-1;
      }
      x.img.setAttribute('data-jv-d',n+' '+x.part);
    });
  }
  /* The films on one page or frame, played from it: `root` drawn, `was` the
     runs of the one before it, `films` the list, `inks` what makes colours
     of a film's words. Hands back the runs. Text in the exported page. */
  function filmFrame(root,was,films,K,S,still,on){
    var seen=[];
    [].forEach.call(root.querySelectorAll('img[data-jv-d]'),function(img){
      var v=img.getAttribute('data-jv-d').split(' '),f=films[+v[0]];
      if(f) seen.push({id:v[0],part:+v[1],late:f.late,img:img,f:f});
    });
    var now=S.runs(was,seen,performance.now(),still);
    seen.forEach(function(x){
      if(!x.f.m){
        try{
          x.f.m={F:K.read(x.f.d,x.f.n),s:x.f.s,pal:K.inks(x.f.s,x.f.pal),
            h:x.f.h,dur:x.f.dur,rep:x.f.rep,back:x.f.back,stops:x.f.stops,
            still:x.f.still};
        }catch(e){x.f.m={F:[]};}
      }
      if(x.f.m.F.length&&(!on||on(x.img))) S.mount(x.img,x.f.m,now[x.id]);
    });
    return now;
  }

  /* ...and on the scrolling page (54): {on: the runs, secs: how long until
     the last that waits for a click has got there} */
  function flmScroll(root,was){
    var S=flmShow(),on=filmFrame(root,was,flmOut,flmKit(),S,false),secs=0;
    Object.keys(on).forEach(function(n){
      var f=flmOut[+n],r=on[n];
      if(r!==was[n]&&f.stops.length>r.part&&r.part>=0)
        secs=Math.max(secs,S.lasts(f,r.part)+f.late);
    });
    return {on:on,secs:secs};
  }

  /* ---- Tried on the slide while editing ----
     The drawing whose pane is open moves where it stands: {oid, m, run}. */
  var flmTry=null;
  function flmTryPaint(layer,s){
    var T=flmTry;
    if(!T) return;
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.oid!==T.oid||a.k!=='image') return;
      var img=layer.querySelector('.an-item[data-idx="'+i+'"] img.an-imgel');
      if(img&&T.m) flmShow().mount(img,T.m,T.run);
    });
  }
  function flmTryShow(){
    var l=stage&&stage.querySelector('.annot-layer'),s=pres&&pres.slides[cur];
    if(mode==='edit'&&l&&s) flmTryPaint(l,s);
  }
  function flmTryStop(){
    if(!flmTry) return;
    flmTry=null;
    if(stage) flmShow().off(stage);
  }
