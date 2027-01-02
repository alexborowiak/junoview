/* 30j-format-fill.js: the Format panel's fill: a colour, a gradient, a
   picture or a pattern behind what an object holds. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a fill ----
     Each kind of object keeps its fill in fields of its own: a shape's is
     `fill`, `fillc`, `grad` and `fp`, a text box's `bg`, `bgc`, `grad` and
     `fp`, a code box's `bgc` and a notebook's note's `bgcol`. fmbKind says
     which sort of fill it is and fmbTo makes it another, starting from the
     colour it had. */
  var FMB_KINDS=[['none','None'],['flat','Colour'],['grad','Gradient'],
    ['pic','Picture'],['pat','Pattern']];
  function fmbOn(c){return !!c.a&&!c.lb&&takesFill(c.a)&&!lbFlowIs(c.a);}
  /* what can have more than one colour: a bracket, a letter or an icon
     cannot, and nor can a box of code or a note */
  function fmbRich(a){
    return !!a&&(isShp(a)?gradDrawn(a):a.k==='text');}
  function fmbKind(a){
    if(!a) return '';
    if(fmbRich(a)){
      var fp=fpOf(a);
      if(fp) return fp.k;
      if(isShp(a)?a.grad:olkGrad(a)) return 'grad';
    }
    if(a.k==='cell') return a.bgcol==='none'?'none':'flat';
    if(a.k==='code') return a.bgc==='none'?'none':'flat';
    return (isShp(a)?a.fill||a.grad:a.bg!==0)?'flat':'none';
  }
  /* its one colour, '' for the one it has unsaid: a shape's is a tint of its
     outline, and the rest have the theme's */
  function fmbFlat(a){
    return (a.k==='cell'?a.bgcol:isShp(a)?a.fillc:a.bgc)||'';}
  function fmbFlatSet(a,v){
    if(!takesFill(a)) return;
    if(a.k==='cell'){if(v) a.bgcol=v; else delete a.bgcol;return;}
    if(a.k==='code'){
      delete a.bg;if(v) a.bgc=v; else delete a.bgc;
      return;
    }
    delete a.grad;delete a.fp;
    if(isShp(a)){a.fill=1;if(v) a.fillc=v; else delete a.fillc;}
    else {a.bg=1;if(v) a.bgc=v; else delete a.bgc;}
  }
  /* the colour another sort of fill starts from */
  function fmbBase(a){
    var k=fmbKind(a),g=k==='grad'&&gradStops(a.grad)[0].c;
    return g||(k==='pat'&&a.fp.b)||fmbFlat(a)
      ||(isShp(a)?shpLineCol(a):'@accent');
  }
  function fmbGradSet(a,g){
    if(isShp(a)){gradSet(a,g);return;}
    /* (a text box's: the same stops, in the fields a text box has) */
    var x={};
    gradSet(x,g);
    a.bg=1;a.grad=x.grad;delete a.bgc;delete a.fp;
  }
  function fmbTo(a,kind){
    if(!takesFill(a)||kind===fmbKind(a)) return;
    var c=fmbBase(a);
    if(kind==='none'){
      delete a.fp;delete a.grad;
      if(a.k==='cell') a.bgcol='none';
      else if(a.k==='code'){delete a.bg;a.bgc='none';}
      else if(isShp(a)){a.fill=0;delete a.fillc;}
      else a.bg=0;
    } else if(kind==='flat'){
      if(a.k==='cell'||a.k==='code') fmbFlatSet(a,'');
      else fmbFlatSet(a,isShp(a)||fmbKind(a)!=='none'?c:fmbFlat(a));
    } else if(!fmbRich(a)) return;
    else if(kind==='grad')
      fmbGradSet(a,{type:'linear',ang:90,stops:[{o:0,c:c},{o:1,
        c:tokVal(c)===tokVal('@accent')?'@calm':'@accent'}]});
    else if(kind==='pat') fmbPaint(a,{k:'pat',p:'wdUpDiag',f:'@accent',
      b:tokVal(c)===tokVal('@accent')?'@page':c});
  }
  /* a picture or a pattern, which the fill block of the ribbon's menu puts
     on the same way */
  function fmbPaint(a,fp){
    fp=fpNorm(fp);
    if(!fp||!fmbRich(a)) return;
    a.fp=fp;
    if(isShp(a)){a.fill=1;delete a.grad;} else {a.bg=1;delete a.grad;}
  }
  /* ---- The section ---- */
  function fmbSig(c){
    var a=c.a,k=fmbKind(a),g=k==='grad'&&a.grad;
    return [a.k,isShp(a)?1:0,fmbRich(a)?1:0,k,g?g.type||'':'',
      k==='pic'&&a.fp.t?1:0].join();}
  function fmbBuild(host,c){
    var K=fmpKit(host,c),a=c.a,k=fmbKind(a),rich=fmbRich(a);
    K.tiles(FMB_KINDS.filter(function(x){
      return rich||x[0]==='none'||x[0]==='flat';}).map(function(x){
      return {id:x[0],name:x[1],draw:function(into){
        into.className+=' fmb-pic fmb-'+x[0];
        if(x[0]==='pic') into.innerHTML=bic('image');}};}),
      function(){return fmbKind(fmpCtx().a);},
      function(v){
        if(v==='pic'){if(fmbKind(fmpCtx().a)!=='pic') fmbAsk(host);return;}
        fmpObjs(takesFill,function(x){fmbTo(x,v);},true);},'Fill',
      'fmo-three');
    if(k==='flat') K.colour({label:'Colour',head:'Fill colour',see:true,
      from:tokVal(fmbBase(a)),auto:isShp(a)?'A tint':'As the theme',
      none:isShp(a)?'Tint':'As the theme',
      noneTitle:isShp(a)?'A faint wash of the outline\u2019s colour':'',
      get:function(){var x=fmpCtx().a;return x?fmbFlat(x):'';},
      mut:function(v){return function(x){fmbFlatSet(x,v);};}});
    if(k==='grad') fmbGrad(K,a,c);
    if(k==='pic') fmbPic(K,host,!!a.fp.t);
    if(k==='pat') fmbPat(K);
    if(k!=='none'&&a.k!=='code') K.range({label:'Opacity',
      aria:'Opacity of the fill',min:0,max:100,step:1,unit:'%',
      words:'percent',tip:'How solid the fill is, whatever is in front of it',
      get:function(){
        var x=fmpCtx().a||{};
        return x.bgop!=null?Math.round(x.bgop*100):fmbSolid(x);},
      put:function(v,commit){
        fmpObjs(function(x){return takesFill(x)&&x.k!=='code';},function(x){
          if(v===fmbSolid(x)) delete x.bgop; else x.bgop=v/100;},commit);}});
  }
  /* (the theme's own box lets the page through a little) */
  function fmbSolid(a){
    return a.k==='text'&&!isShp(a)&&fmbKind(a)==='flat'&&!a.bgc?85:100;}
  /* ---- A gradient ----
     Its strip is fmgRows'. From a point, it has a middle and no angle. */
  function fmbNow(){
    var a=fmpCtx().a;
    return a&&fmbKind(a)==='grad'?a.grad:null;}
  function fmbEach(fn){
    return function(a){
      if(fmbKind(a)!=='grad') return;
      var g=deep(a.grad);fn(g);fmbGradSet(a,g);};}
  function fmbGrad(K,a,c){
    var round=a.grad.type==='radial';
    function strip(q){return fmbEach(function(g){
      g.ang=q.a;
      g.stops=q.s.map(function(x){return {o:x[0]/100,c:x[1]};});});}
    K.seg([['linear','Straight across'],['radial','Out from a point']],
      function(){
        var g=fmbNow();return g&&g.type==='radial'?'radial':'linear';},
      function(v){
        fmpBoxes(fmbEach(function(g){g.type=v;}),true);},'Which way it runs');
    fmgRows(K,{id:'fill '+c.i+' '+cur,most:GRAD_MAX,see:true,
      turn:round?'':'Angle',
      get:function(){
        var g=fmbNow();
        return g&&{a:(((+g.ang||0)%360)+360)%360,
          s:gradStops(g).map(function(q){
            return [Math.round((+q.o||0)*1000)/10,q.c];})};},
      put:function(q,commit){fmpBoxes(strip(q),commit);},mut:strip});
    if(round) [['Across','cx','Its middle, from the left'],
      ['Down','cy','Its middle, from the top']].forEach(function(r){
      K.range({label:r[0],aria:r[2],tip:r[2],min:0,max:100,step:1,unit:'%',
        words:'percent',
        get:function(){
          var g=fmbNow();return g&&g[r[1]]!=null?+g[r[1]]:50;},
        put:function(v,commit){
          fmpBoxes(fmbEach(function(g){
            if(v===50) delete g[r[1]]; else g[r[1]]=v;}),commit);}});});
  }
  /* ---- A picture, a pattern ---- */
  function fmbFp(){var a=fmpCtx().a;return a&&fpOf(a);}
  /* fn(the fill) to each that has the sort of fill the first has */
  function fmbFpEach(k,fn,commit){
    fmpObjs(function(a){var f=fmbRich(a)&&fpOf(a);return !!f&&f.k===k;},
      function(a){var f=deep(a.fp);fn(f);a.fp=fpNorm(f)||a.fp;},commit);}
  function fmbAsk(host){
    fpAskPicture(host,function(v){
      fmpObjs(fmbRich,function(a){
        var was=fpOf(a),f=Object.assign({},v);
        if(was&&was.k==='pic'){
          if(was.t) f.t=1;
          if(was.s) f.s=was.s;
        }
        fmbPaint(a,f);},true);});
  }
  function fmbPic(K,host,tiled){
    K.btn(K.row(),'Another picture',function(){fmbAsk(host);},
      {icon:'image',title:'Pick another picture'});
    K.seg([['','Crop to fit','Fill it and cut off the rest'],
      ['1','Tile','Repeat the picture']],function(){
        var f=fmbFp();return f&&f.t?'1':'';},function(v){
        fmbFpEach('pic',function(f){
          if(v) f.t=1; else {delete f.t;delete f.s;}
          delete f.x;delete f.y;},true);},'How it fills');
    function num(label,k,min,max,def,tip){
      K.range({label:label,aria:tip,tip:tip,min:min,max:max,
        most:k==='s'?800:max,step:1,unit:'%',words:'percent',
        get:function(){var f=fmbFp();return f&&f[k]!=null?f[k]:def;},
        put:function(v,commit){
          fmbFpEach('pic',function(f){f[k]=v;},commit);}});}
    if(tiled) num('Size','s',5,300,100,'How large each tile is');
    num('Across','x',-100,100,0,tiled?'Move the tiles across'
      :'Which part shows, across');
    num('Down','y',-100,100,0,tiled?'Move the tiles down'
      :'Which part shows, down');
  }
  function fmbPat(K){
    var g=K.add('div','fp-pats');
    g.setAttribute('role','group');g.setAttribute('aria-label','Patterns');
    FP_PATTERNS.forEach(function(p){
      var b=K.add('button','fp-pat',g),was='';
      b.type='button';b.title=p[1];b.setAttribute('aria-label',p[1]);
      b.dataset.ck='pattern '+p[0];
      fxOnSync(b,function(){
        var f=fmbFp();
        if(!f||f.k!=='pat') return;
        b.setAttribute('aria-pressed',String(f.p===p[0]));
        b.classList.toggle('on',f.p===p[0]);
        if(was===f.f+f.b) return;
        was=f.f+f.b;
        fpPut(b,{k:'pat',p:p[0],f:f.f,b:f.b},1,1);});
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();
        fmbFpEach('pat',function(f){f.p=p[0];},true);});
    });
    [['Lines','f','The colour the pattern is drawn in'],
      ['Ground','b','The colour behind it']].forEach(function(r){
      K.colour({label:r[0],head:r[2],from:r[1]==='f'?'@accent':'@page',
        get:function(){var f=fmbFp();return f&&f.k==='pat'?f[r[1]]:'';},
        mut:function(v){return function(a){
          var f=fmbRich(a)&&fpOf(a);
          if(!f||f.k!=='pat') return;
          f=deep(f);f[r[1]]=v;a.fp=fpNorm(f)||a.fp;};}});});
  }
