/* 48s2-part-pick.js: picking a part of something, on the slide.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Just a part of it ----
     A press on a word, a cell, a bar, a symbol or a line of code is that; a
     drag is everything from one to another; and in anything else a drag goes
     round what is meant. What is picked is a part as a mark has it (48q):
     {t, w} words, {c} cells or {r} a box, in shares of the object's own.

     Everything here is on the screen, with the object as if it were straight:
     a box is {l, t, r, b}, a point {x, y} (and {rx, ry}, where it really is).
     What can be picked in an object is {say: what to do, at(p, q, far)}: what
     there is from one point to another as {part, box: [its boxes]}, or null.
     `far`: it was a drag. */
  var prtArm=null;
  /* PURE. How far a point is from a box, a line above or below being further
     than a word along */
  function prtFar(b,x,y){
    return Math.max(b.l-x,0,x-b.r)+3*Math.max(b.t-y,0,y-b.b);}
  /* PURE. which of a list, each a box or with several ({box}), a point is on
     or nearest to */
  function prtNear(list,p){
    var best=-1,d=1e9;
    list.forEach(function(q,n){
      (q.box||[q]).forEach(function(b){
        var v=prtFar(b,p.x,p.y);
        if(v<d){d=v;best=n;}});});
    return best;
  }
  /* PURE. the box round some boxes */
  function prtJoin(l){
    return l.reduce(function(p,q){
      return {l:Math.min(p.l,q.l),t:Math.min(p.t,q.t),r:Math.max(p.r,q.r),
        b:Math.max(p.b,q.b)};});
  }
  /* PURE. A box, with `pad` round it, as a part of the object whose box is
     `O`; null when next to nothing of it is in there */
  function prtOf(O,b,pad){
    var w=O.r-O.l,h=O.b-O.t,g=pad||0,
      x=Math.max(0,(b.l-g-O.l)/w),y=Math.max(0,(b.t-g-O.t)/h),
      r=Math.min(1,(b.r+g-O.l)/w),z=Math.min(1,(b.b+g-O.t)/h);
    return r-x<0.004||z-y<0.004?null
      :{part:{r:[x,y,r-x,z-y].map(function(v){return +v.toFixed(4);})},
        box:[{l:O.l+x*w,t:O.t+y*h,r:O.l+r*w,b:O.t+z*h}]};
  }
  /* PURE. The words of `txt` from a to b without the marks round them: a
     bracket or a quote before, a full stop after */
  function prtTrim(txt,a,b){
    var x=a,y=b;
    while(x<y&&/[\s(\[{"'\u201c\u2018]/.test(txt.charAt(x))) x++;
    while(y>x&&/[\s,.;:!?)\]}"'\u201d\u2019\u2026]/.test(txt.charAt(y-1))) y--;
    return x<y?[x,y]:[a,b];
  }
  /* an element's box, or the object turned straight while it is read */
  function prtRect(n){
    var r=n.getBoundingClientRect();
    return {l:r.left,t:r.top,r:r.right,b:r.bottom};}
  function prtStraight(el,fn){
    var was=el.style.transform;
    if(was) el.style.transform='none';
    try{return fn();}finally{if(was) el.style.transform=was;}
  }
  /* ---- what there is to pick ---- */
  function prtCells(o){
    var list=$$('[data-r][data-c]',o.el).map(function(td){
      return Object.assign(prtRect(td),{y:+td.dataset.r,x:+td.dataset.c});});
    return !list.length?null:{say:'Press a cell, or drag over several',
      at:function(p,q){
        var m=list[prtNear(list,p)],n=list[prtNear(list,q)],
          c=tblGrow(o.a,Math.min(m.y,n.y),Math.min(m.x,n.x),
            Math.max(m.y,n.y),Math.max(m.x,n.x));
        return {part:{c:c},box:[prtJoin(list.filter(function(b){
          return b.y>=c[0]&&b.y<=c[2]&&b.x>=c[1]&&b.x<=c[3];}))]};
      }};
  }
  /* The words of a text box. A code box's are its lines, and those are a box
     round them, as what stands on a line is somewhere else once the code is
     collapsed or typed in. */
  function prtWords(o){
    var code=o.a.k==='code',tx=o.el.querySelector(code?'.an-code-pre'
        :'.an-tx'),re=code?/[^\n]*\S[^\n]*/g:/\S+/g,list=[],u,txt,all,f,n;
    if(!tx) return null;
    /* (the arrows in front of the lines are the editor's) */
    u=mkUnits(tx).filter(function(q){
      return !q.n.parentNode.closest('.an-code-gt');});
    txt=mkText(u);all=code?txt:mkRead(u);
    while((f=re.exec(all))){
      n=code?f.index:mkCount(all,f.index);
      list.push({a:n,b:n+f[0].length,box:mkLines(u,n,n+f[0].length)});
    }
    list=list.filter(function(q){return q.box.length;});
    return !list.length?null:{say:code?'Press a line, or drag over several'
      :'Press a word, or drag over several',at:function(p,q){
        var m=prtNear(list,p),n=prtNear(list,q),
          on=list.slice(Math.min(m,n),Math.max(m,n)+1),t;
        if(code) return prtOf(o.O,prtJoin(on.map(function(l){
          return prtJoin(l.box);})),3);
        t=prtTrim(txt,on[0].a,on[on.length-1].b);
        return {part:{t:t,w:txt.slice(t[0],Math.min(t[1],t[0]+60))},
          box:prtStraight(o.el,function(){return mkLines(u,t[0],t[1]);})};
      }};
  }
  function prtSymbols(o){
    var list=$$('mjx-mi,mjx-mn,mjx-mo,mjx-mtext,mjx-ms',o.el).map(prtRect)
      .filter(function(b){return b.r-b.l>0.5&&b.b-b.t>0.5;});
    return !list.length?null:{say:'Press a symbol, or drag over several',
      at:function(p,q,far){
        var x=Math.min(p.x,q.x),r=Math.max(p.x,q.x),
          y=Math.min(p.y,q.y),b=Math.max(p.y,q.y),
          on=!far?[list[prtNear(list,q)]]:list.filter(function(l){
            return l.l<r&&l.r>x&&l.t<b&&l.b>y;});
        return on.length?prtOf(o.O,prtJoin(on),1):null;
      }};
  }
  /* a drag round anything at all */
  function prtBox(o){
    return {say:'Drag round the part you mean',at:function(p,q,far){
      return far?prtOf(o.O,prtJoin([p,q].map(function(v){
        return {l:v.x,t:v.y,r:v.x,b:v.y};}))):null;}};
  }
  /* what a chart is drawn with, or a drag */
  function prtDrawn(o){
    var list=$$('.an-chartsvg g[data-series] :is(rect,path,circle,ellipse,'
      +'polygon,text),.an-chartsvg [data-part=skeleton] text',o.el)
      .map(function(n){
        var b=prtRect(n);
        b.n=n;b.size=(b.r-b.l)*(b.b-b.t);
        return b;})
      .filter(function(b){return b.r-b.l>0.5||b.b-b.t>0.5;})
      .sort(function(x,y){return x.size-y.size;}),any=prtBox(o);
    /* what the point is on, or the smallest it is beside */
    function on(q){
      return list.filter(function(b){
        var n=b.n,v;
        if(!n.isPointInFill) return false;
        v=new DOMPoint(q.rx,q.ry).matrixTransform(n.getScreenCTM().inverse());
        return getComputedStyle(n).fill!=='none'&&n.isPointInFill(v)
          ||n.isPointInStroke(v);
      })[0]||list.filter(function(b){return prtFar(b,q.x,q.y)<6;})[0];
    }
    return !list.length?any
      :{say:'Press a bar, a point or a line, or drag round what you mean',
        at:function(p,q,far){
          var b=far?null:on(q);
          return far?any.at(p,q,far):b?prtOf(o.O,b,Math.max(2,
            0.03*(o.O.b-o.O.t)-Math.min(b.r-b.l,b.b-b.t)/2)):null;
        }};
  }
  function prtPicks(o){
    var a=o.a;
    return (a.k==='table'?prtCells(o)
      :a.k==='text'&&a.maths?prtSymbols(o)
      :a.k==='text'||a.k==='code'?prtWords(o)
      :a.k==='chart'?prtDrawn(o):null)||prtBox(o);
  }
  /* ---- picking it ----
     `done` is given the part, or null when there is none after all. False
     when the object is not on the page. */
  function prtStart(s,i,done){
    var host=stage&&stage.querySelector(':scope>.slide'),
      layer=host&&host.querySelector('.annot-layer'),
      el=layer&&layer.querySelector('.an-item[data-idx="'+i+'"]'),
      b=el&&annotBoxPct(layer,s,i);
    if(!b) return false;
    prtEnd(null);
    var L=layer.getBoundingClientRect(),a=s.annots[i],turn=turnOf(a),
      O={l:L.left+b.l/100*L.width,t:L.top+b.t/100*L.height,
        r:L.left+b.r/100*L.width,b:L.top+b.b/100*L.height},
      cx=(O.l+O.r)/2,cy=(O.t+O.b)/2,from=null,far=false,hit=null,
      P=prtStraight(el,function(){return prtPicks({a:a,el:el,O:O});});
    var over=document.createElement('div'),edge=document.createElement('div'),
      box=document.createElement('div');
    over.className='mop-over mop-drawing pto-over';
    edge.className='pto-edge';box.className='pto-it';
    over.appendChild(edge);over.appendChild(box);
    function draw(d,list){
      prtBoxes(d,list.map(function(q){
        return [(q.l-L.left)/L.width*100,(q.t-L.top)/L.height*100,
          (q.r-q.l)/L.width*100,(q.b-q.t)/L.height*100];}),turn,
        [(cx-L.left)/L.width*100,(cy-L.top)/L.height*100]);}
    function at(e){
      var t=-turn*Math.PI/180,x=e.clientX-cx,y=e.clientY-cy;
      return {rx:e.clientX,ry:e.clientY,x:cx+x*Math.cos(t)-y*Math.sin(t),
        y:cy+x*Math.sin(t)+y*Math.cos(t)};}
    function show(q){
      hit=P.at(from||q,q,far);
      draw(box,hit?hit.box:[]);
    }
    draw(edge,[O]);
    ['mousedown','dblclick'].forEach(function(k){
      over.addEventListener(k,function(e){e.stopPropagation();});});
    over.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      e.preventDefault();e.stopPropagation();
      try{over.setPointerCapture(e.pointerId);}catch(err){}
      far=false;from=at(e);show(from);});
    over.addEventListener('pointermove',function(e){
      var q=at(e);
      if(from&&Math.hypot(q.x-from.x,q.y-from.y)>4) far=true;
      show(q);});
    over.addEventListener('pointerleave',function(){
      if(!from) draw(box,[]);});
    over.addEventListener('pointercancel',function(){from=null;far=false;});
    over.addEventListener('pointerup',function(e){
      if(!from) return;
      e.stopPropagation();
      show(at(e));from=null;
      /* A press is over with its click, which must find this still here:
         what opens next would be closed by it. A finger that has moved
         makes none. */
      if(far&&e.pointerType!=='mouse'&&hit) prtEnd(hit.part);
    });
    over.addEventListener('click',function(e){
      e.stopPropagation();
      if(hit&&!from) prtEnd(hit.part);
      far=false;});
    prtArm={s:s,over:over,done:done,key:function(e){
      if(e.key!=='Escape') return;
      e.preventDefault();e.stopImmediatePropagation();
      prtEnd(null);}};
    host.appendChild(over);
    document.addEventListener('keydown',prtArm.key,true);
    $('#pto-what').textContent=P.say;
    $('#ptobar').hidden=false;
    deckEl.classList.add('mop-armed');
    return true;
  }
  /* boxes drawn in `d`, in per cent of the page, turned with what they are
     in about its middle */
  function prtBoxes(d,list,turn,mid){
    d.innerHTML='';
    d.style.transformOrigin=mid[0]+'% '+mid[1]+'%';
    d.style.transform=turn?'rotate('+turn+'deg)':'';
    list.forEach(function(b){
      var e=document.createElement('span');
      ['left','top','width','height'].forEach(function(k,n){
        e.style[k]=b[n].toFixed(3)+'%';});
      d.appendChild(e);});
  }
  function prtEnd(part){
    var A=prtArm; if(!A) return;
    prtArm=null;
    document.removeEventListener('keydown',A.key,true);
    A.over.remove();
    $('#ptobar').hidden=true;
    deckEl.classList.remove('mop-armed');
    miniSoon();
    A.done(part);
  }
  /* over when another slide is there, or the slide was drawn afresh */
  function prtSync(){
    if(prtArm&&(!prtArm.over.isConnected||pres.slides[cur]!==prtArm.s))
      prtEnd(null);}
  function prtBoot(){
    var b=$('#pto-cancel');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();prtEnd(null);});
  }
