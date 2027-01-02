/* 30e-format-gradient.js: the Format panel's gradient: its colours on a
   strip, to drag, add and take off. Part of the deck editor's single IIFE
   (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a gradient ----
     The strip shows the gradient from one end to the other, with a handle
     for each of its colours. One handle is the selected one: the colour and
     the place under the strip are its. A handle is dragged along the strip
     or moved with the arrow keys, a press between two puts a colour there,
     and Delete takes the selected one off.

     fmgRows(K,o) makes the rows, with the kit K of the section they are in:
       id      whose gradient it is, so another's selected handle is not its
       get()   {a: degrees, s: [[place 0 to 100, colour], ...]}, in order
       put(g,commit)  makes it so; commit false while it is being dragged
       mut(g)  the same as what it does to an object, for the picker to try
       most    how many colours it can have
       see     whether one of them can be see-through
       turn    what its direction is called, '' where it has none */
  var FMG_READY=[['Accent to warm',['@accent','@warm']],
    ['Accent to calm',['@accent','@calm']],
    ['Warm to lift',['@warm','@lift']],
    ['Text to accent',['@ink','@accent']],
    ['Accent, lift, warm',['@accent','@lift','@warm']],
    ['Sunset',['#ffd166','#ff7a59','#c44b8f']],
    ['Sea',['#9ef0e0','#2f9fd0','#3b4cc0']],
    ['Rainbow',['#ff5d5d','#ffb340','#f2e14c','#4cd07d','#4aa8ff',
      '#b46cff']]];
  var fmgSel={id:'',i:0};
  function fmgAt(o,g){
    return fmgSel.id===o.id?Math.max(0,Math.min(g.s.length-1,fmgSel.i)):0;}
  /* colours evenly along it */
  function fmgEven(l){
    return l.map(function(c,i){
      return [Math.round(i*1000/(l.length-1))/10,c];});}
  /* The gradient with fn(its stops, the selected one) done to it, in order
     again. The same stop is the selected one after, or the one fn says. */
  function fmgWith(o,fn){
    var g=o.get(); if(!g) return null;
    var s=g.s.map(function(q){return q.slice();}),q=s[fmgAt(o,g)];
    q=fn(s,q)||q;
    s=s.map(function(x,i){return [x,i];}).sort(function(x,y){
      return x[0][0]-y[0][0]||x[1]-y[1];}).map(function(x){return x[0];});
    fmgSel={id:o.id,i:Math.max(0,s.indexOf(q))};
    return Object.assign({},g,{s:s});
  }
  /* a colour more: at a place, or in the middle of the widest gap */
  function fmgAdd(o,at){
    return fmgWith(o,function(s){
      var k=0,i;
      if(at==null){
        for(i=1;i<s.length-1;i++)
          if(s[i+1][0]-s[i][0]>s[k+1][0]-s[k][0]) k=i;
        at=Math.round((s[k][0]+s[k+1][0])/2);
      } else while(k<s.length-2&&s[k+1][0]<at) k++;
      var p=s[k],q=s[k+1],t=(at-p[0])/((q[0]-p[0])||1),
        n=[at,gradLerp(p[1],q[1],t)];
      s.push(n);
      return n;
    });
  }
  function fmgRows(K,o){
    var bar=K.add('div','fmg-bar'),most=o.most||6;
    bar.setAttribute('role','group');
    bar.setAttribute('aria-label','Colours of the gradient');
    bar.title='Drag a colour along. Press between two to add one';
    function put(g,commit){
      if(!g) return;
      o.put(g,commit!==false);
      paint();
    }
    function paint(){
      var g=o.get(); if(!g) return;
      var l=bar.querySelectorAll('.fmg-stop'),n=fmgAt(o,g),i;
      bar.style.setProperty('--fmg',tfxGradCss({a:0,s:g.s}));
      for(i=g.s.length;i<l.length;i++) l[i].remove();
      g.s.forEach(function(q,i){
        var b=l[i];
        if(!b){
          b=K.add('button','fmg-stop',bar);b.type='button';
          b.dataset.ck='stop '+i;b.dataset.i=i;
        }
        b.style.left=q[0]+'%';
        b.style.setProperty('--c',tokVal(q[1]));
        b.setAttribute('aria-pressed',String(i===n));
        b.setAttribute('aria-label','Colour '+(i+1)+' of '+g.s.length
          +', at '+q[0]+'%');
      });
    }
    function focusSel(){
      var g=o.get(),b=g&&bar.querySelectorAll('.fmg-stop')[fmgAt(o,g)];
      if(b) b.focus({preventScroll:true});
    }
    function place(e){
      var r=bar.getBoundingClientRect();
      return Math.round(Math.max(0,Math.min(1,
        (e.clientX-r.left)/(r.width||1)))*100);
    }
    bar.addEventListener('pointerdown',function(e){
      var g=o.get(),b=e.target.closest('.fmg-stop'),x0=e.clientX,moved=false;
      if(!g||e.button) return;
      e.preventDefault();fxSettle();
      if(b) fmgSel={id:o.id,i:+b.dataset.i};
      else if(g.s.length<most) put(fmgAdd(o,place(e)));
      else return;
      fxSyncAll();
      bar.setPointerCapture(e.pointerId);
      function move(v){
        if(!moved&&Math.abs(v.clientX-x0)<3) return;
        moved=fxDrag=true;
        put(fmgWith(o,function(s,q){q[0]=place(v);}),false);
      }
      function up(){
        bar.removeEventListener('pointermove',move);
        bar.removeEventListener('pointerup',up);
        bar.removeEventListener('pointercancel',up);
        fxDrag=false;
        if(moved) put(fmgWith(o,function(){}));
        fxSyncAll();focusSel();
      }
      bar.addEventListener('pointermove',move);
      bar.addEventListener('pointerup',up);
      bar.addEventListener('pointercancel',up);
    });
    bar.addEventListener('click',function(e){e.stopPropagation();});
    bar.addEventListener('focusin',function(e){
      if(!e.target.dataset.i) return;
      fmgSel={id:o.id,i:+e.target.dataset.i};fxSyncAll();
    });
    bar.addEventListener('keydown',function(e){
      var d={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1}[e.key],g=o.get();
      if(e.ctrlKey||e.metaKey||e.altKey||!g) return;
      if(d) put(fmgWith(o,function(s,q){
        q[0]=Math.max(0,Math.min(100,q[0]+d*(e.shiftKey?10:1)));}));
      else if(/^(Delete|Backspace)$/.test(e.key)){
        if(g.s.length<3) return;
        put(fmgLess(o));
      } else return;
      e.preventDefault();e.stopPropagation();focusSel();
    });
    fxOnSync(bar,paint);paint();
    /* the selected colour */
    function shown(){var g=o.get();return g&&g.s[fmgAt(o,g)];}
    function dyed(v){return fmgWith(o,function(s,q){q[1]=v;});}
    K.colour({label:'Colour',head:'Colour in the gradient',see:o.see,
      from:'@accent',get:function(){var q=shown();return q?q[1]:'';},
      set:function(v){put(dyed(v));},
      mut:function(v){return o.mut(dyed(v));}});
    K.range({label:'Place',aria:'Place of the colour',min:0,max:100,step:1,
      unit:'%',words:'percent',tip:'0% is where the gradient starts',
      get:function(){var q=shown();return q?q[0]:0;},
      put:function(v,commit){
        put(fmgWith(o,function(s,q){q[0]=v;}),commit);}});
    if(o.turn!=='') K.range({label:o.turn||'Angle',aria:'Angle of the gradient',
      min:0,max:359,step:1,unit:'\u00b0',words:'degrees',
      tip:'0\u00b0 goes across, 90\u00b0 goes down',
      get:function(){var g=o.get();return g?g.a:0;},
      put:function(v,commit){
        var g=o.get();
        if(g) put(Object.assign({},g,{a:v}),commit);}});
    var r=K.row(),add=K.btn(r,'Add',function(){put(fmgAdd(o));},
      {icon:'plus',title:'Add a colour'}),
      less=K.btn(r,'Take off',function(){put(fmgLess(o));},
      {icon:'trash',title:'Take the selected colour off'});
    K.btn(r,'Turn round',function(){
      put(fmgWith(o,function(s){
        s.forEach(function(q){q[0]=Math.round((100-q[0])*10)/10;});}));},
      {icon:'swap',title:'The last colour first'});
    fxOnSync(r,function(){
      var g=o.get(),n=g?g.s.length:0;
      add.hidden=n>=most;less.hidden=n<3;});
    /* ready ones, which keep its direction */
    var l=K.add('div','fmg-ready');
    l.setAttribute('role','group');l.setAttribute('aria-label','Ready gradients');
    FMG_READY.forEach(function(x){
      if(x[1].length>most) return;
      var b=K.add('button','fmg-go',l);
      b.type='button';b.title=x[0];b.setAttribute('aria-label',x[0]);
      b.style.backgroundImage=tfxGradCss({a:0,s:fmgEven(x[1])});
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();
        var g=o.get(); if(!g) return;
        fmgSel={id:o.id,i:0};
        put(Object.assign({},g,{s:fmgEven(x[1])}));});
    });
  }
  function fmgLess(o){
    return fmgWith(o,function(s,q){
      var i=s.indexOf(q);
      if(s.length>2) s.splice(i,1);
      return s[Math.max(0,i-1)];
    });
  }
