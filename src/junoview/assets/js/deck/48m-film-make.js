/* 48m-film-make.js: an animated drawing made from its code.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Run ----
     The code runs in the sandbox a code box runs in (53c), once, and only
     when somebody asks: it is placed, a slider is moved, Run is pressed.
     What comes back is numbers and words, held to being that. */

  /* PURE. What a run said it drew, or null when it is not a film: whatever
     is kept is read by the player on other people's screens. */
  function flmSound(raw){
    var FIX=[0,0,3,6,5,7,1,6],words;
    if(!raw||!Array.isArray(raw.f)||!raw.f.length||!Array.isArray(raw.s)
       ||!(raw.h>0)) return null;
    words=raw.s.map(String);
    var ok=raw.f.every(function(fr){
      return Array.isArray(fr)&&fr.every(function(c){
        if(!Array.isArray(c)||!(c[0]>=1&&c[0]<=7)||c.length<6+FIX[c[0]])
          return false;
        for(var i=0;i<c.length;i++)
          if(!(c[i]>=-1e7&&c[i]<=1e7)||c[i]!==Math.round(c[i])) return false;
        return true;
      });
    });
    return ok?{h:Math.round(raw.h),s:words,f:raw.f,
      c:(Array.isArray(raw.c)?raw.c:[]).map(Number).filter(function(v){
        return v>=0&&v<=1;})}:null;
  }
  var flmRuns=0;
  /* how many moments are enough for a look at one of `dur` seconds, so that
     it comes at once */
  function flmLook(dur){
    return Math.min(flmCount(dur),Math.max(31,Math.round(dur*10)));}
  /* job {lang, src, dur, aspect, count (how many moments, or all of them)};
     `say` hears how it is getting on. {done, stop}: done has {raw, said,
     ms}, raw null when nothing was drawn and `said` says why. */
  function flmRun(job,say){
    var lang=job.lang==='python'?'python':'javascript',
      ns='film:'+(++flmRuns),lines=String(job.src).split('\n').length,
      dur=mopNum(job.dur,6,0.1,120);
    var parts=flmProgram(lang,String(job.src),{dur:dur,
      aspect:+(job.aspect||16/9).toFixed(4),count:job.count||flmCount(dur)});
    var a=cbRunCode(lang,parts[0],null,ns,say),
      b=cbRunCode(lang,parts[1],function(){if(say) say('Drawing\u2026');},ns,say),
      R=cbRunners[lang];
    return {stop:function(){if(R&&R.jobs[b.id]) cbRunnerStop(R,b.id,'Stopped.');},
      done:Promise.all([a.done,b.done]).then(function(r){
        if(cbRunners[lang]) cbPost(cbRunners[lang],{type:'reset',ns:ns});
        var got=cdmSaid((r[0].ok?'':r[0].out+'\n')+r[1].out,FLM_MARK,lines),
          raw=r[1].ok&&got.ans?flmSound(got.ans):null;
        /* what a drawing word says is wrong needs no "Error:" before it */
        got.said=got.said.replace(/^(?:Value)?Error: (?=At t = )/m,'');
        if(raw&&!raw.f.some(function(fr){return fr.length;})){
          raw=null;
          got.said+=(got.said?'\n':'')+'It ran, and drew nothing. Call circle, '
            +'line, path or text inside draw.';
        }
        return {raw:raw,stopped:!!r[1].stopped,ms:r[1].ms||0,
          said:got.said||(raw?'':'The code drew nothing.')};
      })};
  }

  /* ---- Kept ---- */
  var FLM_BIG=600000,FLM_TOO_BIG=2000000;
  /* PURE but for the kit. A run's moments as a film keeps them: {n, d}. A
     heavy one keeps every other moment, and the player goes between them. */
  function flmPack(raw){
    var f=raw.f,d=flmKit().pack({f:f});
    for(var i=0;i<2&&d.length>FLM_BIG&&f.length>40;i++){
      var m=Math.ceil(f.length/2),was=f;
      f=[];
      for(var j=0;j<m;j++) f.push(was[Math.round(j*(was.length-1)/(m-1))]);
      d=flmKit().pack({f:f});
    }
    return {n:f.length,d:d};
  }
  /* what was drawn, on picture `a` of slide s, with the settings in `set`.
     False, and nothing changed, when it is more than a presentation should
     carry. */
  function flmPut(a,raw,set,s){
    var p=flmPack(raw),f={},was=a.film||{};
    if(p.d.length>FLM_TOO_BIG) return false;
    ['lang','src','eg','dur','rep','back','hold','still'].forEach(function(k){
      var v=set&&set[k]!==undefined?set[k]:was[k];
      if(v||v===0&&(k==='rep'||k==='still')) f[k]=v;
    });
    if(raw.c.length) f.stops=raw.c.slice().sort(function(x,y){return x-y;});
    f.n=p.n;f.h=raw.h;f.s=raw.s;f.d=p.d;
    a.film=f;
    flmDrawStill(a,s);
    /* it is no longer a picture from somewhere else */
    ['mmd','pf','fkey','fname','okey','psrc','ppath'].forEach(function(k){
      delete a[k];});
    return true;
  }
  /* the picture that stands for it, drawn again: another moment, or other
     colours */
  function flmDrawStill(a,s){
    var f=a.film,pal=flmPal(s);
    a.src=flmPicture(f,flmOpt(f).still,pal);
    f.pal=flmPalKey(pal);
    f.of=a.src.length;
  }

  /* ---- Placed ---- */
  function flmEg(id){
    return FLM_EG.concat([FLM_OWN]).filter(function(e){return e[0]===id;})[0];}
  function flmEgSrc(e,lang){return e[lang==='python'?9:8].join('\n');}
  /* the drawing of the gallery that a film's code still is, but for where
     its sliders are; null when it has been written in */
  function flmEgOf(f){
    var e=flmEg(f.eg);
    return e&&knobsLike(f.src,flmEgSrc(e,f.lang),f.lang)?e:null;
  }
  /* a box of [w, h] hundredths of a 16:9 slide, on slide s: the same shape,
     as large as there is room for */
  function flmBox(box,s){
    var pg=pageOf(s),ar=box[0]*16/(box[1]*9),pr=pg.aw/pg.ah,
      w=box[0],h=w*pr/ar,k=Math.min(1,92/h,isLogbook()?70/w:1);
    return {w:+(w*k).toFixed(2),h:+(h*k).toFixed(2)};
  }
  /* how much wider than high picture `a` is, as it lies on slide s */
  function flmAspect(a,s){
    var pg=pageOf(s),w=a.w||30,h=a.h||24;
    if(a.win&&a.win.w>0&&a.win.h>0){w=w*100/a.win.w;h=h*100/a.win.h;}
    return Math.max(0.05,Math.min(40,w*pg.aw/(h*pg.ah)));
  }
  /* A drawing of the gallery on the slide on screen, run first: in
     JavaScript, whose drawing its Python draws too. It is put in place of
     `over`, a drawing already there, whose place and animations stay.
     Resolves to the picture, or null. */
  function flmPlace(e,lang,over){
    var s=pres.slides[cur],src=flmEgSrc(e,lang),z=flmBox(e[5],s),
      was=over&&flmEg(over.film.eg);
    return flmRun({lang:'javascript',src:flmEgSrc(e),dur:e[3],
      aspect:e[5][0]*16/(e[5][1]*9)}).done.then(function(r){
      if(pres.slides[cur]!==s||mode!=='edit') return null;
      if(!r.raw){toast('This could not be drawn. '+r.said,8000);return null;}
      var set={lang:lang,src:src,eg:e[0],dur:e[3],rep:e[4],still:e[6],
          back:0,hold:0},a=over,box;
      if(a&&(s.annots||[]).indexOf(a)>=0){
        /* the middle stays, and so does its size, near enough */
        box=anchorPos(a,a.w,a.h);
        var k=Math.sqrt((a.w||30)*(a.h||24)/(z.w*z.h));
        k=Math.min(k,100/z.w,100/z.h);
        if(!flmPut(a,r.raw,set,s)){flmTooBig();return null;}
        delete a.win;delete a.crop;delete a.stretch;
        delete a.sliders;   /* another drawing's */
        if(!a.anch){
          a.x=box.x+((a.w||30)-z.w*k)/2;a.y=box.y+((a.h||24)-z.h*k)/2;}
        a.w=z.w*k;a.h=z.h*k;
      } else {
        a={k:'image',x:50-z.w/2,w:z.w,h:z.h,lockar:1};
        a.y=Math.max(2,(isLogbook()?50:54)-z.h/2);
        if(a.y+a.h>98) a.y=Math.max(0,(100-a.h)/2);
        if(!flmPut(a,r.raw,set,s)){flmTooBig();return null;}
        s.annots=s.annots||[];
        /* in an empty panel's place, as large as it fits there */
        var p=isLogbook()?null:panelWaiting('picture'),
          at=p?s.annots.indexOf(p):-1;
        if(at>=0){
          var kk=Math.min(p.w/a.w,p.h/a.h),pp=anchorPos(p,p.w,p.h);
          a.w*=kk;a.h*=kk;
          a.x=pp.x+(p.w-a.w)/2;a.y=pp.y+(p.h-a.h)/2;
          panelInto(a,p);
          s.annots[at]=a;
        } else s.annots.push(a);
      }
      if(!a.anch){a.x=+a.x.toFixed(2);a.y=+a.y.toFixed(2);}
      a.w=+a.w.toFixed(2);a.h=+a.h.toFixed(2);
      /* its name and what it shows, unless they have been written */
      if(!a.name||was&&a.name===was[1]) a.name=e[1];
      if(!a.alt||was&&a.alt===was[7]) a.alt=e[7];
      markDirty();
      setTool('select');
      renderSlide();
      var l=stage.querySelector('.annot-layer');
      if(l) selectAnnot(l,s.annots.indexOf(a));
      if(typeof renderFilm==='function') renderFilm();
      return a;
    });
  }
  function flmTooBig(){
    toast('This drawing is too big to keep. Draw fewer points, or make it '
      +'shorter',8000);}
