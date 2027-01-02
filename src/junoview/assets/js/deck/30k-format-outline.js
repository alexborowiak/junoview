/* 30k-format-outline.js: the Format panel's outline or line (its dash,
   colour, weight and corners), a line's ends and the way it runs, and which
   shape a shape is, with its own numbers. Part of the deck editor's single
   IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: an outline, or a line ----
     A line, a drawing and a shape keep theirs in `color`, `style` and `sw`,
     and everything else in `bdc`, `bds` and `bw`. With nothing said, a line's
     and a shape's is drawn all the same, a box of words or of code has the
     theme's hairline, and the rest have none (45f). The hairline takes a dash
     and a weight only once it has a colour, so it is given the theme's. */
  var FMO_EDGE='@line';
  function fmoInk(a){return !!a&&(a.k==='arrow'||a.k==='draw');}
  function fmoOwn(a){return fmoInk(a)||(!!a&&a.k==='rect');}
  function fmoFits(a){
    return !!a&&(fmoOwn(a)||a.k==='text'||a.k==='code'||olkCan('edge',a));}
  function fmoOn(c){return fmoFits(c.a)&&!c.lb&&!lbFlowIs(c.a);}
  function fmoName(c){return fmoInk(c.a)?'Line':'Outline';}
  /* whether the theme draws one where the object says nothing: a box of
     words filled its own way has none until it is given one */
  function fmoThemed(a){
    if(fmoOwn(a)||isShapeText(a)) return true;
    if(a.k==='code') return a.bw!==0;
    return a.k==='text'&&a.bg!==0&&!a.bgc&&!a.grad&&!fpOf(a)&&!a.ins;
  }
  /* its dash, 'none' for no outline */
  function fmoStyle(a){
    if(!a) return '';
    var c=fmoOwn(a)?a.color:a.bdc;
    if(c==='none'||(!c&&!fmoThemed(a))) return 'none';
    return olkDash(fmoOwn(a)||isShapeText(a)?lineStyle(a):c&&a.bds);
  }
  function fmoStyleSet(a,v){
    var key=fmoOwn(a)?'color':'bdc',mine=fmoOwn(a)||isShapeText(a);
    if(v==='none'){
      if(fmoInk(a)) return;
      if(olkCan('edge',a)) delete a.bdc; else a[key]='none';
      return;
    }
    if(a[key]==='none') delete a[key];
    if(!mine&&!a.bdc&&(v!=='solid'||!fmoThemed(a))) a.bdc=FMO_EDGE;
    if(mine) shpLineSet(a,'style',v);
    else if(v==='solid') delete a.bds; else a.bds=v;
    if(v==='solid'&&fmoOwn(a)) delete a.style;
  }
  function fmoCol(a){
    var v=a&&(fmoOwn(a)?a.color:a.bdc);
    return v&&v!=='none'?v:'';}
  function fmoColSet(a,v){
    if(!fmoFits(a)) return;
    var key=fmoOwn(a)?'color':'bdc';
    if(v) a[key]=v;
    else if(olkCan('edge',a)) a[key]=FMO_EDGE;
    else delete a[key];
  }
  /* a weight is px of a page 720 tall, and is shown in printed points */
  function fmoW(a){
    if(fmoOwn(a)||isShapeText(a)) return swOf(a);
    return a.bw>0?a.bw:olkCan('edge',a)?OLK_BW:1;}
  function fmoWSet(a,v){
    if(fmoStyle(a)==='none') return;
    v=Math.round(v*1000)/1000;
    if(fmoOwn(a)||isShapeText(a)){shpLineSet(a,'sw',v);return;}
    if(!a.bdc) a.bdc=FMO_EDGE;
    a.bw=v;
  }
  /* ---- Corners ----
     What they are where the object does not say: the theme's on a box of
     its own, square on a picture. */
  function fmoRadOf(a){
    var r=olkRad(a);
    return r!=null?r
      :/^(image|flip|video|table|chart|html)$/.test(a.k)?0:+tokens().rad||0;
  }
  function fmoSig(c){
    var a=c.a;
    return [a.k,isShp(a)?a.shape||'rect':'',fmoStyle(a)==='none'?0:1,
      fmoThemed(a)?1:0,olkCan('rad',a)?1:0].join();}
  function fmoBuild(host,c){
    var K=fmpKit(host,c),a=c.a,ink=fmoInk(a),what=ink?'line':'outline',
      none=fmoStyle(a)==='none';
    if(!SHAPE_GLYPH[a.shape]) K.tiles((ink?[]
      :[{id:'none',name:'None',draw:function(into){fmoPic(into,fmoNone());}}])
      .concat(LINE_STYLES.map(function(x){
        return {id:x.id,name:x.label,draw:function(into){
          fmoPic(into,styleIcon(x.id));}};})),
      function(){return fmoStyle(fmpCtx().a);},
      function(v){
        fmpObjs(fmoFits,function(x){fmoStyleSet(x,v);},true);},
      'Kind of '+what,'fmo-three');
    if(!none) K.colour({label:'Colour',
      head:ink?'Line colour':'Outline colour',see:true,
      from:fmoOwn(a)||isShapeText(a)?tokVal(shpLineCol(a)):tokVal(FMO_EDGE),
      auto:'As the theme',none:fmoThemed(a)?'As the theme':'',
      get:function(){return fmoCol(fmpCtx().a);},
      mut:function(v){return function(x){fmoColSet(x,v);};}});
    if(!none&&!SHAPE_GLYPH[a.shape]) K.range({label:'Thickness',
      aria:'Thickness of the '+what,min:0.25,
      max:Math.max(6,Math.round(16*tfxPagePt())),most:200,step:0.25,
      digits:2,unit:'pt',words:'points',show:swShow,
      get:function(){
        var x=fmpCtx().a;return x?fmoW(x)*tfxPagePt():1;},
      put:function(v,commit){
        fmpObjs(fmoFits,function(x){fmoWSet(x,v/tfxPagePt());},commit);}});
    if(a.k==='draw'&&!a.mk){
      K.lab('Drawn with');
      K.tiles(FMO_BRUSH.map(function(x){
        return {id:x[0],name:x[1],draw:function(into){
          fmoPic(into,fmoStroke(x[0]));}};}),
        function(){return brushOf(fmpCtx().a);},
        function(v){
          fmpObjs(function(x){return x.k==='draw'&&!x.mk;},function(x){
            if(v==='pen') delete x.brush; else x.brush=v;},true);},
        'Drawn with');
    }
    if(!olkCan('rad',a)) return;
    K.range({label:'Corners',aria:'How round the corners are',min:0,
      max:60,most:OLK_MOST.rad,step:1,digits:1,unit:'pt',words:'points',
      tip:'How round the corners are',
      show:function(v){return v*tfxPagePt();},
      read:function(n){return n/tfxPagePt();},
      get:function(){var x=fmpCtx().a;return x?fmoRadOf(x):0;},
      put:function(v,commit){
        fmpObjs(function(x){return olkCan('rad',x);},
          function(x){x.rad=Math.round(v*100)/100;},commit);}});
    var r=K.row(),back=K.btn(r,'Corners as the theme',function(){
      fmpObjs(function(x){return x.rad!=null;},
        function(x){delete x.rad;},true);},{icon:'reset'});
    fxOnSync(r,function(){
      var x=fmpCtx().a;r.hidden=back.hidden=!(x&&x.rad!=null);});
  }
  /* ---- Drawn ---- */
  function fmoPic(into,node){
    into.className+=' fmo-pic';into.appendChild(node);}
  function fmoNone(){
    var s=svgBox('ln-prev','0 0 110 16',110,16),
      l=strokeLine(47,15,63,1,1.6,'');
    l.setAttribute('opacity','.55');s.appendChild(l);
    return s;
  }
  var FMO_BRUSH=[['pen','Pen'],['pencil','Pencil'],['marker','Marker'],
    ['hl','Highlight']];
  function fmoStroke(b){
    var s=svgBox('ln-prev','0 0 60 24',60,24),p=SVG_('path'),
      k=brushLook(b);
    p.setAttribute('d','M5 17 C13 2 21 3 26 12 S39 24 55 7');
    p.setAttribute('fill','none');p.setAttribute('stroke','currentColor');
    p.setAttribute('stroke-width',String(3*k.k));
    p.setAttribute('stroke-opacity',String(k.op));
    p.setAttribute('stroke-linecap',k.cap);
    s.appendChild(p);
    return s;
  }
  /* ---- A line's ends, and the way it runs ---- */
  function fmoArrow(a){return !!a&&a.k==='arrow';}
  function fmoEndsOn(c){return fmoArrow(c.a)&&!c.lb;}
  var FMO_ROUTE={straight:'Straight',curve:'Curved','curve-':'Curved back',
    h:'Elbow','v':'Elbow down'};
  /* ...'own' once points of its own have been dragged into it */
  function fmoRoute(a){
    return !a?'':arrowMids(a).length?'own'
      :a.bend||(a.curve>0?'curve':a.curve<0?'curve-':'straight');}
  function fmoRouteSet(a,v){
    delete a.mid;delete a.bend;
    if(v==='curve'||v==='curve-')
      a.curve=(v==='curve'?1:-1)*(Math.abs(+a.curve||0)||14);
    else {delete a.curve;if(v!=='straight') a.bend=v;}
  }
  function fmoEndsSig(c){
    var a=c.a;
    return [fmoRoute(a),headEnd(a)==='none'&&headStart(a)==='none'?0:1]
      .join();}
  function fmoEndsBuild(host,c){
    var K=fmpKit(host,c),a=c.a,route=fmoRoute(a);
    function ends(say,start){
      K.lab(say);
      K.tiles(HEADS.map(function(h){
        return {id:h.id,name:h.label,draw:function(into){
          fmoPic(into,headIcon(h.id,start));}};}),
        function(){
          var x=fmpCtx().a;
          return !fmoArrow(x)?'':start?headStart(x):headEnd(x);},
        function(v){
          fmpObjs(fmoArrow,function(x){
            if(!start){x.head=v;delete x.nohead;}
            else if(v==='none') delete x.tail; else x.tail=v;},true);},
        say,'fmo-ends');
    }
    ends('Start',true);ends('End',false);
    if(headEnd(a)!=='none'||headStart(a)!=='none'){
      K.seg(HEAD_SIZES.map(function(z){return [z.id,z.label];}),
        function(){
          var x=fmpCtx().a;return fmoArrow(x)?headSize(x).id:'';},
        function(v){
          fmpObjs(fmoArrow,function(x){x.hsz=v;delete x.hmul;},true);},
        'How large the ends are');
      if(headEnd(a)!==headStart(a)) K.btn(K.row(),'Swap the ends',function(){
        fmpObjs(fmoArrow,function(x){
          var s=headStart(x),e=headEnd(x);
          delete x.nohead;x.head=s;
          if(e==='none') delete x.tail; else x.tail=e;},true);},
        {icon:'swap'});
    }
    K.lab('The way it runs');
    K.tiles(ROUTES.map(function(r){
      return {id:r.id,name:FMO_ROUTE[r.id],title:r.label,
        draw:function(into){fmoPic(into,routeIcon(r.d));}};}),
      function(){return fmoRoute(fmpCtx().a);},
      function(v){
        fmpObjs(fmoArrow,function(x){fmoRouteSet(x,v);},true);},
      'The way it runs','fmo-three');
    if(route==='curve'||route==='curve-') K.range({label:'Curve',
      aria:'How far it curves',min:-60,max:60,most:200,step:1,unit:'%',
      words:'percent',tip:'Under 0 it curves the other way',
      get:function(){var x=fmpCtx().a;return +(x&&x.curve)||0;},
      put:function(v,commit){
        fmpObjs(function(x){return fmoArrow(x)&&!x.bend&&!arrowMids(x).length;},
          function(x){if(v) x.curve=v; else delete x.curve;},commit);}});
    K.btn(K.row(),'Bend it by hand',function(){lineBendToggle(fmpCtx().i);
      fxSyncAll();},{icon:'route',
      title:'Drag points on the line to bend it where you like',
      on:function(){return lineBendFor===fmpCtx().a;}});
    if(route==='own') K.check('Round the bends',function(){
      var x=fmpCtx().a;return !!x&&!x.sharp;},function(on){
      fmpObjs(fmoArrow,function(x){if(on) delete x.sharp; else x.sharp=1;},
        true);});
  }
  /* ---- Which shape it is ----
     The ones used most, all of them in a menu, and the numbers the shape has:
     how round its corners are, how deep its points, how long its arrow. */
  var FMO_SHAPES=[['rect','Rectangle'],['roundRect','Rounded'],
    ['ellipse','Ellipse'],['isoTriangle','Triangle'],['rhombus','Diamond'],
    ['hexagonReg','Hexagon'],['star5','Star'],['rightArrow','Arrow'],
    ['wedgeRectCallout','Speech'],['cloudShape','Cloud'],
    ['heartShape','Heart'],['donut','Ring']];
  function fmoShapeOn(c){return isShp(c.a)&&!c.lb;}
  function fmoShapeSig(c){return shpNow(c.a.shape)+(c.a.adj?1:0);}
  function fmoShapeBuild(host,c){
    var K=fmpKit(host,c),a=c.a,d=shpDef(a.shape),now=shpNow(a.shape);
    K.tiles(FMO_SHAPES.map(function(x){
      return {id:x[0],name:x[1],title:shpNameOf(x[0]),draw:function(into){
        fmoPic(into,shapeIcon(x[0]));}};}),
      function(){var x=fmpCtx().a;return isShp(x)?shpNow(x.shape):'';},
      function(v){fmpObjs(isShp,function(x){shpPick(x,v);},true);},
      'Shape','fmo-shapes');
    var r=K.row(),all=K.btn(r,'All shapes',function(){
      var m=document.createElement('div');
      m.className='sh-menu shape-menu';
      shpGalleryFill(m,all);
      $$('.sh-opt',m).forEach(function(o){
        o.setAttribute('aria-pressed',String(o.dataset.optKey==='sp:'+now));});
      overlayMount(all,m);},{icon:'shapes'});
    all.setAttribute('aria-haspopup','true');
    if(!FMO_SHAPES.some(function(x){return x[0]===now;}))
      K.add('span','fmp-note',r).textContent='Now: '+shpNameOf(a.shape);
    /* a plain rectangle's corners are the theme's until they are given a
       number, which makes it a rounded one */
    if(shpIsRect(a)) fmoNum(K,shpDef('roundRect').nums[0],function(x){
      if(!shpIsRect(x)) return false;
      x.shape='roundRect';delete x.adj;return true;});
    if(d) d.nums.forEach(function(q){fmoNum(K,q);});
    if(a.adj) K.btn(K.row(),'As the shape comes',function(){
      fmpObjs(function(x){return isShp(x)&&!!x.adj;},
        function(x){delete x.adj;},true);},{icon:'reset'});
  }
  /* one of its numbers, on every shape selected that has it; `make` turns
     what has none into one that does */
  function fmoNum(K,q,make){
    function its(a){
      var d=isShp(a)?shpDef(a.shape):null;
      return d&&d.nums.filter(function(x){return x.name===q.name;})[0];}
    var a=fmpCtx().a,box=shpBoxOf(a),u=q.deg?60000:1000,
      lim=shpLimits(make?'roundRect':a.shape,a.adj,box.W,box.H,q.v);
    K.range({label:q.name,aria:q.name,min:Math.round(lim[0]/u),
      max:Math.round(lim[1]/u),step:q.deg?1:0.5,digits:1,
      unit:q.deg?'\u00b0':'%',words:q.deg?'degrees':'percent',
      get:function(){
        var x=fmpCtx().a,m=its(x);
        return m?shpNumShow(m,shpAdjVal(x,m)):0;},
      put:function(v,commit){
        fmpObjs(isShp,function(x){
          if(make&&!its(x)) make(x);
          var m=its(x);
          if(m) shpNumSet(x,m,v);},commit);}});
  }
