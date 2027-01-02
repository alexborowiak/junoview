/* 30l-format-effects.js: the Format panel's effects: how solid an object is,
   how it mixes with what is under it, its shadow, glow, soft edges and
   reflection. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- The Format panel: effects ----
     A tile is a set to start from, which takes the place of what there was.
     Under them each effect is a tick, with its settings below it while it is
     on. The fields are `shadow` (20) and `glow`, `soft` and `refl` (45f). */
  var FME_PARTS=['shadow','glow','soft','refl'];
  var FME_LOOKS=[
    {id:'none',name:'None',w:{}},
    {id:'soft',name:'Soft shadow',w:{shadow:'soft'}},
    {id:'hard',name:'Hard shadow',w:{shadow:'hard'}},
    {id:'lift',name:'Lifted',w:{shadow:'lift'}},
    {id:'glow',name:'Glow',w:{glow:{b:16}}},
    {id:'neon',name:'Neon',w:{glow:{b:34,a:1}}},
    {id:'fade',name:'Soft edges',w:{soft:12}},
    {id:'mirror',name:'Reflected',w:{refl:{s:0.45}}}];
  /* what each is when it is ticked on */
  var FME_START={shadow:'soft',glow:{b:16},soft:12,refl:{s:0.45}};
  function fmeCan(k,a){
    return !!a&&(k==='shadow'?!!SHADOWABLE[a.k]:olkCan(k,a));}
  function fmeNow(k,a){
    return !a||!fmeCan(k,a)?null:k==='shadow'?shadowOf(a)
      :k==='glow'?olkGlow(a):k==='soft'?olkSoft(a)||null:olkRefl(a);}
  function fmePut(a,k,v){
    if(!fmeCan(k,a)) return;
    v=!v?null:k==='shadow'?shadowNorm(v):k==='glow'?olkGlowNorm(v)
      :k==='refl'?olkReflNorm(v):Math.round(v*10)/10;
    if(v) a[k]=v; else delete a[k];
  }
  function fmeOn(c){return !!c.a&&!c.lb&&!lbFlowIs(c.a);}
  function fmeSig(c){
    return FME_PARTS.map(function(k){
      return !fmeCan(k,c.a)?'':fmeNow(k,c.a)?2:1;}).join();}
  /* which tile it is wearing, '' for a mixture of its own */
  function fmeIs(){
    var a=fmpCtx().a,hit='';
    if(a) FME_LOOKS.some(function(x){
      if(!FME_PARTS.every(function(k){
        var w=x.w[k]||null,t={k:'rect',fill:1};
        if(w) t[k]=w;
        return JSON.stringify(fmeNow(k,a))===JSON.stringify(fmeNow(k,t));
      })) return false;
      hit=x.id;return true;});
    return hit;
  }
  function fmeBuild(host,c){
    var K=fmpKit(host,c),a=c.a,
      parts=FME_PARTS.filter(function(k){return fmeCan(k,a);});
    if(parts.length) K.tiles(FME_LOOKS.filter(function(x){
      return Object.keys(x.w).every(function(k){return fmeCan(k,a);});})
      .map(function(x){return {id:x.id,name:x.name,draw:fmeDraw(x.id),w:x.w};}),
      fmeIs,function(id,x){
        fmpBoxes(function(o){
          FME_PARTS.forEach(function(k){fmePut(o,k,deep(x.w[k]||null));});},
          true);},'Effect');
    K.range({label:'Opacity',aria:'Opacity of all of it',min:0,max:100,step:1,
      unit:'%',words:'percent',tip:'How solid all of it is',
      get:function(){
        var x=fmpCtx().a;return x&&x.op!=null?Math.round(x.op*100):100;},
      put:function(v,commit){
        fmpBoxes(function(x){
          if(v>=100) delete x.op; else x.op=v/100;},commit);}});
    K.list({label:'Blend',title:'How its colours mix with what is under it',
      fill:function(s){
        BLENDS.forEach(function(b){
          var o=K.add('option','',s);o.value=b[0];o.textContent=b[1];});},
      show:function(s){s.value=blendOf(fmpCtx().a);},
      set:function(v){
        fmpBoxes(function(x){if(v) x.blend=v; else delete x.blend;},true);}});
    parts.forEach(function(k){
      K.check(FME_WORDS[k][0],function(){return !!fmeNow(k,fmpCtx().a);},
        function(on){
          fmpObjs(function(x){return fmeCan(k,x);},function(x){
            fmePut(x,k,on?deep(FME_START[k]):null);},true);},
        FME_WORDS[k][1]);
      if(fmeNow(k,a)) fmeRows[k](fmpKit(K.add('div','fmp-in fme-in'),c));
    });
  }
  var FME_WORDS={shadow:['Shadow','What it casts on the page'],
    glow:['Glow','A halo round it'],
    soft:['Soft edges','Its edges fade into the page'],
    refl:['Reflection','Itself, upside down under it']};
  /* ---- The settings of each ---- */
  /* a length, px of a page 720 tall, shown in points of this page */
  function fmeLen(o){
    return Object.assign({min:0,step:0.5,digits:1,unit:'pt',words:'points',
      show:function(v){return v*tfxPagePt();},
      read:function(n){return n/tfxPagePt();}},o);}
  function fmePct(o){
    return Object.assign({min:0,max:100,step:1,unit:'%',words:'percent'},o);}
  /* one number of an effect, on each object that has the effect */
  function fmeSet(k,key,v,commit){
    fmpObjs(function(a){return !!fmeNow(k,a);},function(a){
      var o=Object.assign({},k==='shadow'?shadowNums(a):a[k]);
      o[key]=v;
      fmePut(a,k,o);},commit);}
  function fmeTint(K,k,from,auto,head){
    K.colour({label:'Colour',head:head,from:from,auto:auto,none:auto,
      get:function(){
        var a=fmpCtx().a,o=a&&a[k];
        return o&&typeof o==='object'&&o.c||'';},
      mut:function(v){return function(a){
        if(!fmeNow(k,a)) return;
        var o=Object.assign({},k==='shadow'?shadowNums(a):a[k]);
        if(v) o.c=v; else delete o.c;
        fmePut(a,k,o);};}});}
  var fmeRows={
    shadow:function(K){
      function num(key){var n=shadowNums(fmpCtx().a);return +n[key]||0;}
      fmeTint(K,'shadow','#000000','Black','Shadow colour');
      K.range(fmePct({label:'Opacity',aria:'Shadow opacity',min:1,
        tip:'How solid the shadow is',
        get:function(){return Math.round(num('a')*100);},
        put:function(v,commit){shadowSet('a',v/100,commit);}}));
      K.range(fmeLen({label:'Blur',aria:'Shadow blur',max:100,
        tip:'How soft the shadow\u2019s edge is',
        get:function(){return num('b');},
        put:function(v,commit){shadowSet('b',v,commit);}}));
      K.range(fmeLen({label:'Distance',aria:'Shadow distance',max:100,
        tip:'How far the shadow falls from the object',
        get:function(){return num('d');},
        put:function(v,commit){shadowSet('d',v,commit);}}));
      K.range({label:'Angle',aria:'Shadow angle',min:0,max:359,step:1,
        unit:'\u00b0',words:'degrees',tip:'Which way the shadow falls',
        get:function(){return ((num('ang')%360)+360)%360;},
        put:function(v,commit){shadowSet('ang',v,commit);}});
    },
    glow:function(K){
      function now(){return olkGlow(fmpCtx().a)||{b:0,a:1};}
      fmeTint(K,'glow',OLK_GLOW.c,TOKEN_LABELS.accent,'Glow colour');
      K.range(fmeLen({label:'Size',aria:'How far the glow reaches',min:1,
        max:OLK_MOST.glow,get:function(){return now().b;},
        put:function(v,commit){fmeSet('glow','b',v,commit);}}));
      K.range(fmePct({label:'Opacity',aria:'Glow opacity',min:1,
        get:function(){return Math.round(now().a*100);},
        put:function(v,commit){fmeSet('glow','a',v/100,commit);}}));
    },
    soft:function(K){
      K.range(fmeLen({label:'Size',aria:'How far the edges fade',min:1,
        max:OLK_MOST.soft,get:function(){return olkSoft(fmpCtx().a);},
        put:function(v,commit){
          fmpObjs(function(a){return !!fmeNow('soft',a);},
            function(a){fmePut(a,'soft',v);},commit);}}));
    },
    refl:function(K){
      function now(){return olkRefl(fmpCtx().a)||{s:0,a:0,d:0,b:0};}
      function put(key,k){
        return function(v,commit){fmeSet('refl',key,v/(k||1),commit);};}
      K.range(fmePct({label:'How much',aria:'How much of it is reflected',
        min:5,get:function(){return Math.round(now().s*100);},
        put:put('s',100)}));
      K.range(fmePct({label:'Opacity',aria:'Reflection opacity',min:1,
        get:function(){return Math.round(now().a*100);},put:put('a',100)}));
      K.range(fmeLen({label:'Gap',aria:'Gap above the reflection',max:60,
        most:OLK_MOST.gap,get:function(){return now().d;},put:put('d')}));
      K.range(fmeLen({label:'Blur',aria:'Reflection blur',
        max:OLK_MOST.blur,get:function(){return now().b;},put:put('b')}));
    }
  };
  /* (a tile's picture: a card with the effect on it, by deck.css) */
  function fmeDraw(id){
    return function(into){
      into.className+=' fme-pic';
      var b=document.createElement('i');
      b.className='fme-card fme-'+id;into.appendChild(b);
      if(id==='mirror'){
        var m=document.createElement('i');
        m.className='fme-card fme-under';into.appendChild(m);
      }
    };
  }
