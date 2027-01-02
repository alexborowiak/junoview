/* 30g-format-shape.js: the Format panel's text shape: the curve, circle or
   wave a box's words follow and how its letters grow. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: the shape words follow ----
     A tile is a shape to start from (20c: a.warp), and the rows under them
     say how much of it, and turn it. A box being typed in is shown flat, so
     a shape chosen here leaves it, to be seen. */
  var FMS_LOOKS=[
    {id:'none',name:'Straight',w:null},
    {id:'arch',name:'Arch',w:{k:'arch',v:30}},
    {id:'valley',name:'Valley',w:{k:'arch',v:-30}},
    {id:'circle',name:'Circle',w:{k:'circle',v:100}},
    {id:'wave',name:'Wave',w:{k:'wave',v:60}},
    {id:'flag',name:'Flag',w:{k:'flag',v:60}},
    {id:'rise',name:'Rise',w:{k:'rise',v:35}},
    {id:'peak',name:'Peak',w:{k:'peak',v:45}},
    {id:'stairs',name:'Stairs',w:{k:'stairs',v:50}},
    {id:'bulge',name:'Bulge',w:{k:'bulge',v:70}},
    {id:'pinch',name:'Pinch',w:{k:'bulge',v:-70}},
    {id:'fan',name:'Fan',w:{k:'fan',v:70}},
    {id:'persp',name:'Far away',w:{k:'persp',v:60}},
    {id:'grow',name:'Growing',w:{gr:120}},
    {id:'shrink',name:'Shrinking',w:{gr:-60}},
    {id:'climb',name:'Growing up',w:{k:'rise',v:30,gr:120}}];
  /* what "how much" is called for each, and what it says it does */
  var FMS_MUCH={arch:['Bend','Under 0 it bends the other way'],
    circle:['Round','How much of the way round. Under 0 it goes inside'],
    wave:['Height','How high the waves are'],
    flag:['Height','How high the waves are'],
    rise:['Slope','Under 0 it goes down'],
    peak:['Height','Under 0 the middle is the lowest'],
    stairs:['Step','Under 0 it goes down'],
    bulge:['Bulge','Under 0 the middle is the smallest'],
    fan:['Spread','Under 0 the top is the narrow side'],
    persp:['Depth','Under 0 the foot is the far side']};
  function fmsOn(c){
    var a=c.a;
    return !!a&&a.k==='text'&&!c.lb&&!a.md&&!a.bib&&!isMaths(a)&&!hasMaths(a)
      &&!lbFlowIs(a);}
  function fmsNow(){return twpOf(fmpCtx().a);}
  function fmsIs(){
    var w=fmsNow(),hit='none';
    if(w) FMS_LOOKS.some(function(x){
      var q=x.w;
      if(!q||(q.k||'')!==w.k||!q.gr!==!w.gr) return false;
      if(q.k?(q.v>0)!==(w.v>0):(q.gr>0)!==(w.gr>0)) return false;
      hit=x.id;return true;});
    return w&&hit==='none'?'':hit;
  }
  function fmsLit(){return !!fmsNow();}
  function fmsSig(c){
    var w=twpOf(c.a);
    return [w?w.k||'0':'-',w&&w.p!=null?1:0,w&&w.gr?1:0,
      boxHasList(c.a)?1:0].join();}
  /* One setting of the shape each box selected has; null for as it comes. A
     slider taken through 0, where there is no shape, goes on from the one
     it began with. */
  var fmsHeld=null;                 /* a Map of each box's, while it moves */
  function fmsPut(k,v,commit){
    var was=fmsHeld||new Map();
    fmtApply(function(a){
      if(a.k!=='text') return;
      var w=was.get(a)||twpOf(a),o={}; if(!w) return;
      was.set(a,w);
      o[k]=v===null?undefined:v;
      twpPut(a,Object.assign({},w,o));
    },commit===false);
    fmsHeld=commit===false?was:null;
  }
  function fmsBuild(host,c){
    var K=fmpKit(host,c),w=fmsNow();
    K.tiles(FMS_LOOKS.map(function(x){
      return {id:x.id,name:x.name,draw:fmsDraw(x,K),w:x.w};}),fmsIs,
      function(id,x){
        twpApply(function(){return x.w&&Object.assign({},x.w);},true);
      },'Shape of the words');
    if(boxHasList(c.a)) K.add('div','fmp-note').textContent=
      'Words in a shape are no list: the marks come off';
    if(!w) return;
    function row(k,o,off){
      K.range(Object.assign({get:function(){
        var q=fmsNow();return q&&q[k]!=null?q[k]:off||0;},
        put:function(v,commit){fmsPut(k,v,commit);}},o));
    }
    if(w.k){
      var m=FMS_MUCH[w.k];
      row('v',{label:m[0],aria:m[0]+' of the shape',tip:m[1],min:-100,max:100,
        step:1,unit:'%',words:'percent'});
    }
    if(TWP_WAVES[w.k]) row('n',{label:'Waves',aria:'How many waves',min:0.5,
      max:8,step:0.5,digits:1,tip:'How many there are'},1);
    if(w.k==='circle') K.check('In the middle of the top',function(){
      var q=fmsNow();return !!q&&q.p==null;},function(on){
      fmsPut('p',on?null:270,true);});
    if(TWP_START[w.k]&&(w.k!=='circle'||w.p!=null))
      row('p',{label:'Starts at',aria:'Where it starts',min:0,max:359,step:1,
        unit:'\u00b0',words:'degrees',tip:w.k==='circle'
          ?'0\u00b0 is the top, 90\u00b0 the right'
          :'Moves the waves along the words'});
    if(TWP_UP[w.k]) K.check('Letters stay upright',function(){
      var q=fmsNow();return !!q&&!!q.up;},function(on){
      fmsPut('up',on?1:null,true);});
    K.lab('Letters that grow');
    row('gr',{label:'Grow by',aria:'How much the letters grow',min:-80,
      max:300,step:5,unit:'%',words:'percent',
      tip:'How much bigger the last letters are than the first. Under 0 they '
        +'shrink'});
    if(w.gr) row('ga',{label:'Towards',aria:'Which way the letters grow',min:0,
      max:359,step:5,unit:'\u00b0',words:'degrees',
      tip:'0\u00b0 is to the right, 90\u00b0 down, 180\u00b0 to the left'});
    row('sp',{label:'Spacing',aria:'Space between the letters',min:-0.3,
      max:1,most:2,step:0.01,unit:'%',words:'percent of their size',
      show:function(v){return v*100;},read:function(n){return n/100;}});
  }
  /* A tile's picture is the shape itself, drawn once (twpDraw measures the
     letters, so on the page) and kept. */
  var fmsPics={};
  function fmsDraw(x,K){
    return function(into){
      into.className+=' fmw-pic fms-pic';
      if(fmsPics[x.id]){into.innerHTML=fmsPics[x.id];return;}
      var ring=x.id==='circle'?' fms-ring':'',
        b=document.createElement('span'),t=document.createElement('span');
      b.className='fms-box'+ring;
      t.textContent=ring?'Words in a ring':'Words';
      b.appendChild(t);into.appendChild(b);
      if(!x.w) return;
      K.after(function(){
        twpDraw(b,t,{k:'text',text:t.textContent,warp:x.w},0.1);
        var v=b.querySelector('svg'); if(!v) return;
        $$('[fill^="rgb"]',v).forEach(function(e){
          e.setAttribute('fill','currentColor');});
        ['aria-label','role'].forEach(function(n){v.removeAttribute(n);});
        v.setAttribute('aria-hidden','true');
        into.innerHTML='<span class="fms-box an-arced'+ring+'">'
          +v.outerHTML+'</span>';
        fmsPics[x.id]=into.innerHTML;
      });
    };
  }
