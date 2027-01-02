/* 30i-format-picture.js: the Format panel's pictures: ready looks, light and
   colour, recolouring, and how a picture sits in its frame. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a picture ----
     Light and colour are the picture's `pfx` (45e), over bytes that are
     never changed. A look is a whole set of them: choosing one replaces
     what there is, and leaves the see-through colour, which is about what
     the picture shows and not how it looks. Each tile is the picture
     itself, small, drawn with the look by what draws it on the page. */
  var FMI_LOOKS=[['none','As taken',{}],
    ['grey','Black and white',{g:1}],
    ['noir','Deep black',{g:1,c:42,b:-8},'Black and white, strong'],
    ['faded','Faded',{b:10,c:-28,s:70}],
    ['vivid','Vivid',{s:165,c:12}],
    ['warm','Warm',{ti:'#ff9a3c',ts:18}],
    ['cool','Cool',{ti:'#3c82ff',ts:18}],
    ['sepia','Sepia',{du:['#3b2a17','#f4e6cb']}],
    ['light','Light',{ti:'#ffffff',ts:60},'To have dark words over it'],
    ['dark','Dark',{ti:'#000000',ts:55},'To have white words over it'],
    ['soft','Blurred',{bl:8}],
    ['crisp','Crisp',{sh:50}],
    ['ink','Ink',{th:50},'Black and white only, no greys'],
    ['neg','Negative',{du:['#ffffff','#000000']},
      'Light for dark: a drawing on white, for a dark page'],
    ['duod','Accent, dark',{du:['#000000','@accent']}],
    ['duol','Accent, light',{du:['@accent','#ffffff']}]];
  /* (the settings a look leaves as they are) */
  function fmiOwn(k){return k==='tc'||k==='tt';}
  /* the picture of what the panel is about, as it came: a figure's is in
     its output, and a book's is its first page's */
  function fmiSrc(c){
    if(!c.a||c.lb||!/^(image|cell|flip)$/.test(c.a.k)) return '';
    var l=stage.querySelector('.annot-layer'),
      im=l&&l.querySelector('.an-item[data-idx="'+c.i+'"] '
        +'img:not(.an-crop-ghost)');
    return im?im.__pfx0||im.getAttribute('src')||'':'';
  }
  function fmiOn(c){return !!fmiSrc(c);}
  function fmiName(c){
    return c.a.k==='cell'?'Figure':c.a.k==='flip'?'Pictures':'Picture';}
  function fmiKey(src){
    return src.length+src.slice(0,40)+src.slice(-80)+tokVal('@accent');}
  function fmiNow(){var a=fmpCtx().a;return a&&a.pfx||{};}
  function fmiPut(fn,commit){picApply(fn,null,commit===false);fmpStale();}
  /* ---- The looks ---- */
  /* the picture small, and what each look makes of it, for the picture the
     panel is on and no other */
  var fmiKept={key:'',small:null,done:{}};
  function fmiSmall(src){
    var key=fmiKey(src);
    if(fmiKept.key!==key) fmiKept={key:key,done:{},
      small:spLoad(src).then(function(im){
        return shrinkImage(im,src,180);})};
    return fmiKept.small;
  }
  function fmiPic(to,x,src,wide){
    to.classList.add('fmi-pic');
    var K=fmiSmall(src),id=x[0],kept=fmiKept;
    function show(v){to.style.backgroundImage='url("'+v+'")';}
    if(kept.done[id]){show(kept.done[id]);return;}
    K.then(function(v){
      return id==='none'?v
        :pfxDraw(v,deep(x[2]),Math.min(wide,150),false,true);
    }).then(function(v){kept.done[id]=v;show(v);},function(){
      /* (one the browser will show and not let be read) */
      show(src);to.style.filter=pfxCssOf(x[2]);});
  }
  function fmiText(p){
    return JSON.stringify(Object.keys(p).filter(function(k){
      return !fmiOwn(k);}).sort().map(function(k){return [k,p[k]];}));}
  /* the look it has, '' for one of its own */
  function fmiWorn(){
    var w=fmiText(pfxTidy(deep(fmiNow()))),hit='';
    FMI_LOOKS.some(function(x){
      if(fmiText(pfxTidy(deep(x[2])))===w) hit=x[0];
      return !!hit;});
    return hit;
  }
  function fmiWear(id){
    var x=FMI_LOOKS.filter(function(q){return q[0]===id;})[0];
    fmiPut(function(p){
      Object.keys(p).forEach(function(k){if(!fmiOwn(k)) delete p[k];});
      Object.assign(p,deep(x[2]));},true);
  }
  /* ---- The section ---- */
  function fmiSig(c){
    var a=c.a,w=a.k==='image'&&a.win;
    return [fmiKey(fmiSrc(c)),a.k,fmiZooms(a)?1:0,w&&w.w<99.5?1:0,
      w&&w.h<99.5?1:0,(a.fside?2:0)+(a.fbtn?1:0)].join();}
  function fmiNum(K,k,o){
    var def=o.def||0;
    return K.range(Object.assign({step:1,unit:'%',words:'percent',
      get:function(){var v=fmiNow()[k];return v==null?def:v;},
      put:function(v,commit){fmiPut(function(p){p[k]=v;},commit);}},o));
  }
  function fmiBuild(host,c){
    var K=fmpKit(host,c),a=c.a,src=fmiSrc(c),wide=pfxWide(a,c.s),sat;
    K.tiles(FMI_LOOKS.map(function(x){
      return {id:x[0],name:x[1],title:x[3]||'',
        draw:function(to){fmiPic(to,x,src,wide);}};}),
      fmiWorn,fmiWear,'Look','fmi-looks');
    fmiNum(K,'b',{label:'Brightness',min:-100,max:100,
      tip:'0 is as taken'});
    fmiNum(K,'c',{label:'Contrast',min:-100,max:100,tip:'0 is as taken'});
    sat=[fmiNum(K,'s',{label:'Colour',aria:'How strong the colours are',
      def:100,min:0,max:200,most:400,tip:'0% is grey, and 100% is as taken'}),
    fmiNum(K,'hu',{label:'Hue',min:-180,max:180,unit:'\u00b0',
      words:'degrees',tip:'Every colour moved round the colour wheel'})];
    /* (black and white has no colour to change) */
    fxOnSync(sat[0].row,function(){
      var g=!!fmiNow().g;
      sat.forEach(function(r){r.row.hidden=g;});});
    fmiNum(K,'sh',{label:'Sharpen',min:0,max:100,
      tip:'Makes the edges in the picture stronger'});
    fmiNum(K,'bl',{label:'Blur',min:0,max:60,unit:'px',words:'pixels',
      tip:'0 is as taken'});
    var r=K.row(),back=K.btn(r,'As taken',function(){
      fmiPut(function(p){
        Object.keys(p).forEach(function(k){delete p[k];});},true);},
      {icon:'reset',title:'Take every change to its light and colour off'});
    fxOnSync(r,function(){r.hidden=!fmpCtx().a||!fmpCtx().a.pfx;});
    K.more('picture+col','Recolour',fmiColours,function(){
      var p=fmiNow(),l=[];
      if(p.du) l.push('two colours');
      if(p.ti) l.push('tint');
      if(p.th) l.push('ink');
      if(p.tc) l.push('see-through');
      return l.join(', ');});
    if(a.k!=='flip') K.more('picture+crop','Crop and frame',fmiCrop,
      function(){
        var x=fmpCtx().a||{},z=fmiZoom(fmpCtx()),l=[];
        if(x.crop) l.push(x.crop.path?'drawn'
          :x.crop.shape?fmiCutName(x.crop.shape):'trimmed');
        if(z>1.005) l.push(Math.round(z*100)+'%');
        return l.join(', ');});
    if(a.k==='flip') fmiBook(K);
    fmiDoors(K,a);
  }
  /* what is about the picture and has a window of its own */
  function fmiDoors(K,a){
    var r=K.row('fmi-doors');
    if(picCanChange(a)) K.btn(r,'Change picture',function(){
      picChange(fmpCtx().i);},{icon:'swap',
      title:'Another picture in the same place'});
    if(altable(a)) K.btn(r,'Alt text',function(){
      var l=altSelIdxs();if(l.length) setAltText(l);},
      {icon:'alttext',title:'Describe it for someone who cannot see it'});
    if(capTarget(a)) K.btn(r,'Caption',function(){$('#fmt-caption').click();},
      {icon:'caption',title:'A caption under it',on:function(){
        var x=fmpCtx();return !!x.a&&!!x.a.cap&&capOfFig(x.s,x.a)>=0;}});
    if(!r.children.length) r.remove();
  }
  /* ---- Recolouring ---- */
  function fmiDuo(p,i,v){
    if(!v){delete p.du;return;}
    var d=(p.du||['#000000','#ffffff']).slice();
    d[i]=v;p.du=d;
  }
  function fmiColours(K){
    function dye(o,fn){
      K.colour(Object.assign({none:'Take off',mut:function(v){
        return function(x){pfxSet(x,function(p){fn(p,v);});};}},o));}
    K.lab('In two colours');
    [['Dark','The dark parts are drawn in'],
      ['Light','The light parts are drawn in']].forEach(function(w,i){
      dye({label:w[0],head:w[1],auto:'As taken',
        from:i?'#ffffff':'#000000',none:i?'':'Take off',
        get:function(){var d=fmiNow().du;return d?d[i]:'';}},
        function(p,v){fmiDuo(p,i,v);});});
    var g=K.add('div','fmg-ready');
    g.setAttribute('role','group');g.setAttribute('aria-label','Two colours');
    pfxRecolours().forEach(function(q){
      var b=K.add('button','fmg-go',g);
      b.type='button';b.title=q[0];b.setAttribute('aria-label',q[0]);
      b.style.backgroundImage='linear-gradient(90deg,'+tokVal(q[1][0])+','
        +tokVal(q[1][1])+')';
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();
        fmiPut(function(p){p.du=q[1].slice();},true);});
    });
    K.lab('A colour over it');
    dye({label:'Colour',head:'Colour over the picture',from:'@accent',
      get:function(){return fmiNow().ti||'';}},function(p,v){
        if(v) p.ti=v; else delete p.ti;});
    var ts=fmiNum(K,'ts',{label:'Strength',def:PFX_TS,min:0,max:100,
      tip:'How much of the colour there is'});
    K.lab('Only black and white');
    K.check('No greys, as if printed in ink',function(){
      return !!fmiNow().th;},function(on){
      fmiPut(function(p){if(on) p.th=50; else delete p.th;},true);});
    var th=fmiNum(K,'th',{label:'Turns at',min:1,max:99,
      tip:'What is darker than this is black, and the rest is white'});
    K.lab('See-through colour');
    var r=K.row(),pick=K.btn(r,'Pick from the picture',pfxPick,
      {icon:'dropper',title:'Click a colour in the picture to make it '
        +'see-through'}),
      sw=K.add('span','shd-colsw fmi-clear',r),
      off=K.btn(r,'Take off',function(){
        fmiPut(function(p){delete p.tc;delete p.tt;},true);},
        {title:'Every colour shows'});
    var tt=fmiNum(K,'tt',{label:'Near',min:0,max:100,
      tip:'How close a colour has to be to go with it'});
    fxOnSync(r,function(){
      var p=fmiNow();
      ts.row.hidden=!p.ti;th.row.hidden=!p.th;
      sw.hidden=off.hidden=tt.row.hidden=!p.tc;
      sw.style.background=p.tc||'';
      pick.lastChild.textContent=p.tc?'Another':'Pick from the picture';});
  }
  /* ---- A picture in its frame ----
     The part of a picture its frame shows is its window (`win`, in percent
     of the picture). Zoom is how much nearer that is than the largest
     window of the same shape, and Across and Down are where it lies on
     what is left. */
  function fmiZooms(a){
    return !!a&&a.k==='image'&&!a.film&&!cropMode&&!(a.crop&&a.crop.path);}
  function fmiWin(a){
    var w=a.win;
    return w&&w.w>0&&w.h>0?{x:+w.x||0,y:+w.y||0,w:+w.w,h:+w.h}:null;}
  /* the largest window of its shape, [wide, high] */
  function fmiWhole(a,s){
    var w=fmiWin(a),r=w?w.w/w.h:1;
    if(!w&&!a.stretch){
      var l=stage.querySelector('.annot-layer'),
        im=l&&l.querySelector('.an-item[data-idx="'
          +(s.annots||[]).indexOf(a)+'"] .an-imgel'),b=fpBox(a,s);
      if(im&&im.naturalWidth&&im.naturalHeight&&b.h)
        r=(b.w/b.h)/(im.naturalWidth/im.naturalHeight);
      if(Math.abs(r-1)<0.015) r=1;
    }
    return r>=1?[100,100/r]:[100*r,100];
  }
  function fmiZoom(c){
    var w=c.a&&fmiWin(c.a);
    return w?fmiWhole(c.a,c.s)[0]/w.w:1;}
  /* `to`: {z: nearer by, x, y: -1 to 1 on what there is to move} */
  function fmiShow(a,s,to){
    var m=fmiWhole(a,s),w=fmiWin(a)||{x:(100-m[0])/2,y:(100-m[1])/2,
      w:m[0],h:m[1]},cx=w.x+w.w/2,cy=w.y+w.h/2;
    if(to.z){w.w=m[0]/to.z;w.h=m[1]/to.z;}
    if(to.x!=null) cx=w.w/2+(100-w.w)*(to.x+1)/2;
    if(to.y!=null) cy=w.h/2+(100-w.h)*(to.y+1)/2;
    w.x=Math.max(0,Math.min(100-w.w,cx-w.w/2));
    w.y=Math.max(0,Math.min(100-w.h,cy-w.h/2));
    if(w.w>99.99&&w.h>99.99){delete a.win;return;}
    Object.keys(w).forEach(function(k){w[k]=cropRound(w[k]);});
    a.win=w;
  }
  function fmiShowAll(to,commit){
    fmpObjs(fmiZooms,function(a){fmiShow(a,pres.slides[cur],to);},commit);}
  /* Nothing of it cut off: as large as the part shown was, or in the frame
     there is where that would be larger than the page. */
  function fmiUncut(){
    if(cropMode) setCropMode(false);
    fmpBoxes(function(a){
      var w=a.w,h=a.h,p=anchorPos(a,w,h),k;
      cropNone(a);
      if(a.k!=='image'||!(a.w>100||a.h>100)) return;
      k=Math.min(w/a.w,h/a.h);a.w=cropRound(a.w*k);a.h=cropRound(a.h*k);
      anchorSet(a,p.x+(w-a.w)/2,p.y+(h-a.h)/2,a.w,a.h);
    },true);
  }
  /* (a trim is on the whole picture, and is the frame when it ends) */
  function fmiRatio(r){
    var on=cropMode,a=fmpCtx().a;
    if(!on&&a&&a.k==='image') setCropMode(true);
    cropToRatio(r);
    if(!on&&cropMode) setCropMode(false);
    fmpStale();
  }
  function fmiCutName(v){
    var x=CROP_SHAPES.filter(function(q){return q[0]===v;})[0];
    return x?x[1].toLowerCase():'';}
  function fmiCrop(K){
    var a=fmpCtx().a;
    K.tiles(CROP_SHAPES.map(function(x){
      return {id:x[0],name:x[1],draw:function(to){
        to.classList.add('fmi-cut');to.appendChild(cropIcon(x[0]));}};}),
      function(){
        var x=(fmpCtx().a||{}).crop;
        return x&&x.path?'':x&&x.shape||'rect';},
      function(v){
        fmpObjs(function(x){return x.k==='image'||x.k==='cell';},
          function(x){cropShapeSet(x,v);},true);},'Cut to a shape');
    if(fmiZooms(a)){
      var w=fmiWin(a);
      K.range({label:'Zoom',aria:'Zoom in the frame',min:1,max:4,most:20,
        step:0.01,unit:'%',words:'percent',digits:0,
        tip:'The picture larger in the same frame',
        show:function(v){return v*100;},read:function(n){return n/100;},
        get:function(){return Math.max(1,fmiZoom(fmpCtx()));},
        put:function(v,commit){fmiShowAll({z:v},commit);}});
      var side=function(label,tip,k,d){
        K.range({label:label,aria:tip,tip:tip,min:-100,max:100,step:1,
          unit:'%',words:'percent',
          get:function(){
            var x=fmpCtx().a,q=x&&fmiWin(x);
            return q&&q[d]<99.99?Math.round((q[k]/(100-q[d])*2-1)*100):0;},
          put:function(v,commit){
            var o={};o[k]=v/100;fmiShowAll(o,commit);}});
      };
      if(w&&w.w<99.5) side('Across','Which part shows, across','x','w');
      if(w&&w.h<99.5) side('Down','Which part shows, down','y','h');
    }
    K.lab('Trim to');
    var f=K.row('fmp-seg');
    [['16:9',16/9],['3:2',1.5],['4:3',4/3],['1:1',1],['2:3',2/3]]
      .forEach(function(x){
        K.btn(f,x[0],function(){fmiRatio(x[1]);},
          {title:'Trim the edges so the frame is '+x[0]});});
    var r=K.row();
    K.btn(r,'Crop by hand',function(){$('#fmt-crop').click();},
      {icon:'crop',title:'Drag the edges on the picture',
        on:function(){return cropMode;}});
    K.btn(r,'Draw round it',armFreeCrop,
      {icon:'pen',title:'Drag around the part to keep'});
    var all=K.btn(r,'Show all of it',fmiUncut,
      {icon:'reset',title:'Remove the crop'});
    fxOnSync(all,function(){
      var x=fmpCtx().a;
      all.hidden=!(x&&(x.crop||(x.k==='image'&&x.win)));});
  }
  /* ---- A flip book ---- */
  function fmiBook(K){
    K.lab('Turned by');
    K.seg([['','Arrows','A bar with arrows under it'],
      ['btn','Buttons','A button for each picture'],
      ['side','Its sides','A click on the left or the right of it']],
      function(){
        var x=fmpCtx().a||{};return x.fside?'side':x.fbtn?'btn':'';},
      function(v){
        fmpObjs(function(x){return x.k==='flip';},
          function(x){flipNavSet(x,v);},true);},'How it is turned');
    var r=K.row();
    K.btn(r,'Pages',function(){showFlipPane(true,fmpCtx().i);},
      {icon:'pages',title:'The pictures in it, and their order'});
  }
