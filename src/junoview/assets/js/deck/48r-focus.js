/* 48r-focus.js: an object, or a part of one, being the point of a click.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Focus, drawn ----
     What FOCUS_FX (15) says: the page moves in on something, a larger copy
     of it floats over the slide, the rest blurs, it glows, a light goes
     across it. It is drawn once a slide is painted, when everything is where
     it will be, and as it looks when it is there: a page of a PDF, a picture
     in the Story and the presenter's window need no more. focusGo has it
     come and go, in the show, on the scrolling page and in an exported page.

     The zoom is on the page itself (.slide), in shares of it, so it is the
     same at every size. focusOff takes it off before a slide is painted
     again: what is measured is never a page that is zoomed. */
  /* is it on a part of its object? */
  function focusPart(f){return !!(f.t||f.c||f.r);}
  function focusIcon(fx){
    if(fx==='zoom') return bic('expand');
    if(fx==='lens') return bic('find');
    if(fx==='spot') return bic('eye');
    if(fx==='glow') return bic('glow');
    if(fx==='shine') return bic('shine');
    return bic('play');
  }
  /* What one is on, measured as a mark's is (mkBoxes, 48q): {W: how wide the
     page is, R: a box for each line of it, o: the object's box, turn, at:
     how far its moves have taken it, u: the box all of it is in as it is
     seen}. In hundredths of the page's height, where the object comes to
     rest on this click. */
  function focusBox(layer,s,q){
    var f=q.f,a=q.a,i=s.annots.indexOf(a),W=100*mopAsp(s),B=null,o,r;
    var el=layer.querySelector('.an-item[data-idx="'+i+'"]'),st=el&&el.style;
    if(a.oid) B=mkBoxes(layer,s,{k:'draw',mk:{f:'box',on:a.oid,t:f.t,w:f.w,
      c:f.c,r:f.r}},false);
    if(!B||B.gone){
      /* on its way in, or changed by a move: by its layout, which neither
         touches, and which has where the moves took it */
      r=annotRectPct(layer,s,i);
      if(el&&el.offsetWidth&&layer.clientWidth)
        r={l:el.offsetLeft/layer.clientWidth*100,
          r:(el.offsetLeft+el.offsetWidth)/layer.clientWidth*100,
          t:el.offsetTop/layer.clientHeight*100,
          b:(el.offsetTop+el.offsetHeight)/layer.clientHeight*100};
      if(!r) return null;
      o={x:r.l*W/100,y:r.t,w:(r.r-r.l)*W/100,h:r.b-r.t};
      B={W:W,o:o,R:[f.r?{x:o.x+f.r[0]*o.w,y:o.y+f.r[1]*o.h,w:f.r[2]*o.w,
        h:f.r[3]*o.h}:o],turn:turnOf(a),at:[0,0]};
    } else B.at=el&&el._mop?[el._mop.x*B.W/100,el._mop.y]:[0,0];
    var grow=String(st&&st.scale||'1').split(' ').map(Number);
    var deg=(B.turn+(parseFloat(st&&st.rotate)||0))*Math.PI/180;
    var c=Math.cos(deg),n=Math.sin(deg),x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    var mx=B.o.x+B.o.w/2,my=B.o.y+B.o.h/2;
    B.R.forEach(function(b){
      [[0,0],[1,0],[0,1],[1,1]].forEach(function(p){
        var x=(b.x+p[0]*b.w-mx)*(grow[0]||1),
          y=(b.y+p[1]*b.h-my)*(grow[1]||grow[0]||1);
        var X=mx+B.at[0]+x*c-y*n,Y=my+B.at[1]+x*n+y*c;
        x0=Math.min(x0,X);x1=Math.max(x1,X);
        y0=Math.min(y0,Y);y1=Math.max(y1,Y);});});
    B.u={x:x0,y:y0,w:Math.max(0.5,x1-x0),h:Math.max(0.5,y1-y0)};
    return B;
  }
  /* PURE. How the page moves in on the box `u` of a page `W` by 100: {k, x,
     y}, k times as large and moved by hundredths of its size. The box is in
     the middle, or as near to it as the edges of the page let it be. `big`:
     how large at most. */
  function focusZoom(u,W,big){
    var k=Math.max(1.15,Math.min(big,0.84*W/u.w,84/u.h));
    function to(c,S){return Math.max(S-k*S,Math.min(0,S/2-k*c));}
    return {k:+k.toFixed(4),x:+(to(u.x+u.w/2,W)/W*100).toFixed(3),
      y:+to(u.y+u.h/2,100).toFixed(3)};
  }
  /* PURE. Where a copy of the box `u` goes, up to `big` times as large: {x,
     y, w, h, k}. In the middle of the page; when it would hide what it is a
     copy of there, beside that if there is room (`by`: the side of it). */
  function focusLens(u,W,big){
    var m=2,gap=3,k,j,best=null;
    var top=Math.max(1.25,Math.min(big,0.8*W/u.w,80/u.h));
    function hits(q){
      return q.x<u.x+u.w+1&&q.x+q.w>u.x-1&&q.y<u.y+u.h+1&&q.y+q.h>u.y-1;}
    function put(k,x,y,by){
      var w=u.w*k,h=u.h*k;
      return {x:Math.max(m,Math.min(W-m-w,x)),y:Math.max(m,Math.min(100-m-h,y)),
        w:w,h:h,k:k,by:by};
    }
    for(j=0;j<7;j++){
      k=top*(1-j*0.07);
      if(k<1.25) break;
      var w=u.w*k,h=u.h*k,mid=put(k,(W-w)/2,(100-h)/2,'');
      if(!hits(mid)) return mid;
      [put(k,u.x+u.w+gap,(100-h)/2,'r'),put(k,u.x-gap-w,(100-h)/2,'l'),
        put(k,(W-w)/2,u.y+u.h+gap,'b'),put(k,(W-w)/2,u.y-gap-h,'t')]
        .forEach(function(q){
          q.far=Math.hypot(q.x-mid.x,q.y-mid.y);
          if(!hits(q)&&(!best||q.far<best.far)) best=q;});
      if(best) return best;
    }
    return put(top,(W-u.w*top)/2,(100-u.h*top)/2,'');
  }
  /* PURE. The part of an object that is in the boxes R, as a shape to clip
     it by, in shares of its own box `o`. `pad`: how far round each. `out`:
     all of it but that. Lines of words that are close share what is between
     them, for the one shape to be the other's hole. */
  function focusClip(R,o,pad,out){
    function p(x,y){return ((x-o.x)/o.w*100).toFixed(2)+'% '
      +((y-o.y)/o.h*100).toFixed(2)+'%';}
    var l=R.map(function(b){
      return {l:b.x-pad,r:b.x+b.w+pad,t:b.y-pad,b:b.y+b.h+pad};});
    l.forEach(function(q,i){
      var n=l[i+1],m=n&&(q.b+n.t)/2;
      if(n&&n.t<q.b&&n.b>m&&q.t<m) q.b=n.t=m;});
    var pts=out?['-50% -50%','150% -50%','150% 150%','-50% 150%','-50% -50%']
      :[],home=out?pts[0]:p(l[0].l,l[0].t);
    l.forEach(function(q){
      pts.push(p(q.l,q.t),p(q.r,q.t),p(q.r,q.b),p(q.l,q.b),p(q.l,q.t),home);});
    return 'polygon(evenodd,'+pts.join(',')+')';
  }
  /* PURE. is a mark (`m`, 48q) on some of the part a focus is on? */
  function focusSame(m,f){
    function meet(a,b){
      return a[0]<b[0]+b[2]&&b[0]<a[0]+a[2]&&a[1]<b[1]+b[3]&&b[1]<a[1]+a[3];}
    if(f.t) return !!m.t&&m.t[0]<f.t[1]&&f.t[0]<m.t[1];
    if(f.c) return !!m.c&&m.c[0]<=f.c[2]&&f.c[0]<=m.c[2]
      &&m.c[1]<=f.c[3]&&f.c[1]<=m.c[3];
    return !!m.r&&meet(m.r,f.r);
  }
  /* PURE. A glow in `col`, as a filter: `v` is how bright, from 0 to 1, and
     nothing at -0.6. `px`: a hundredth of the page's height. */
  function focusGlow(col,px,v){
    return 'drop-shadow(0 0 '+(px*(0.35+0.5*v)).toFixed(2)+'px '+col
      +') drop-shadow(0 0 '+(px*(0.9+1.5*v)).toFixed(2)+'px '+col+')';}
  /* ---- copies ----
     An object as it looks, to be drawn once more: what a canvas shows is
     drawn on the copy's, and what the editor put on it is left behind. */
  function focusCopy(el){
    var c=el.cloneNode(true),to=c.querySelectorAll('canvas');
    $$('canvas',el).forEach(function(cv,j){
      try{to[j].getContext('2d').drawImage(cv,0,0);}catch(e){}});
    clsCut(c,/\b(sel|grpsel|an-prebuild|an-ingrp|an-spot|an-rowhot|an-offpage|an-mark)\b/g);
    c.classList.add('an-copy');
    c.removeAttribute('data-idx');c.removeAttribute('data-jv-o');
    [c].concat($$('[data-fx],[data-fc]',c)).forEach(function(n){
      n.removeAttribute('data-fx');n.removeAttribute('data-fc');});
    $$('.an-resize,.an-handle,.an-rotate,.an-rotz,.an-adj,.an-buildno,'
      +'.an-readno,.an-cellbtn,.cellparts,.an-endpt,.mk-hit',c)
      .forEach(function(n){n.parentNode.removeChild(n);});
    return c;
  }
  /* The part of the slide in the box `u`, `k` times as large, as an element
     whose box is `at`. In it is a page of its own, the size of the slide,
     with the copies `list` where they are on that. */
  function focusWin(cls,u,at,k,W,list){
    var d=document.createElement('div'),p=document.createElement('div');
    d.className='an-fc '+cls;p.className='an-fc-page';
    d.style.cssText='left:'+(at.x/W*100).toFixed(3)+'%;top:'
      +at.y.toFixed(3)+'%;width:'+(at.w/W*100).toFixed(3)+'%;height:'
      +at.h.toFixed(3)+'%;';
    p.style.cssText='left:'+(-u.x*k/at.w*100).toFixed(3)+'%;top:'
      +(-u.y*k/at.h*100).toFixed(3)+'%;width:'+(W/at.w*100).toFixed(3)
      +'%;height:'+(10000/at.h).toFixed(3)+'%;'
      +(k===1?'':'transform:scale('+k.toFixed(4)+');');
    list.forEach(function(c){p.appendChild(c);});
    d.appendChild(p);
    return d;
  }
  /* what is drawn of an object: its element (an arrow's is its stroke) */
  function focusEl(layer,i){
    return layer.querySelector('.an-arrow-line[data-idx="'+i+'"]')
      ||layer.querySelector('.an-item[data-idx="'+i+'"]');}
  /* The copies of an object, and of the marks on it that are there. An
     arrow's stroke needs an svg round it, with what its ends are drawn
     from. */
  function focusCopies(layer,s,q,bare){
    var el=focusEl(layer,q.i),out=[];
    if(!el) return out;
    if(el.ownerSVGElement){
      var v=el.ownerSVGElement.cloneNode(false),
        d=el.ownerSVGElement.querySelector('defs');
      v.setAttribute('class','an-svgtop');
      if(d) v.appendChild(d.cloneNode(true));
      v.appendChild(focusCopy(el));
      out.push(v);
    } else out.push(focusCopy(el));
    if(!bare) mkOn(s,q.a).forEach(function(j){
      var m=focusEl(layer,j);
      if(m&&!/\ban-(prebuild|anim-out)\b/.test(m.getAttribute('class')||''))
        out.push(focusCopy(m));});
    return out;
  }
  /* something of the slide drawn once more over itself: the object, or only
     the words, the cells or the part a focus is on. A glow round cells or a
     part is a frame. */
  function focusLit(layer,s,o,W){
    var box=o.f.fx==='glow'&&!o.f.t,p=1.5,u=o.B.u,w;
    u={x:u.x-p,y:u.y-p,w:u.w+2*p,h:u.h+2*p};
    var c=box?[]:focusCopies(layer,s,o.q,true);
    if(o.part&&c[0]) c[0].style.clipPath=focusClip(o.B.R,o.B.o,
      o.f.t?0.25:0);
    w=focusWin('an-lit',u,u,1,W,c);
    if(box) o.B.R.forEach(function(b){
      var d=document.createElement('div');
      d.style.cssText='left:'+(b.x+o.B.at[0])/W*100+'%;top:'+(b.y+o.B.at[1])
        +'%;width:'+b.w/W*100+'%;height:'+b.h+'%;'
        +(o.B.turn?'transform:rotate('+o.B.turn+'deg);':'');
      w.firstChild.appendChild(d);});
    return w;
  }
  /* ---- on a layer ----
     `list`: focuses as focusNow has them; `fresh(q)`: is it only now that it
     comes? What is drawn is kept on the layer (_fc) for focusOff. What is to
     be played says how in data-fc, for focusGo, and data-fk is the same for
     one thing from click to click. */
  function focusDraw(layer,s,list,fresh){
    var page=layer.closest('.slide'),W=100*mopAsp(s),px=layerH(layer)/100;
    var on=[],zoom=null,secs=0,view={x:0,y:0,w:W,h:100};
    var K=layer._fc={page:page,box:[],lit:[],spot:[],own:[],cut:[],zoom:'',
      go:[]};
    if(!page) return K;
    page.removeAttribute('data-fz');
    list.forEach(function(q){
      var B=q.f.fx==='run'?null:focusBox(layer,s,q);
      if(B) on.push({q:q,f:q.f,B:B,el:focusEl(layer,q.i),
        key:q.i+'/'+q.j+'/'+q.f.fx,part:focusPart(q.f)});});
    function of(fx){return on.filter(function(o){return o.f.fx===fx;});}
    function put(n,o,mark){
      n.setAttribute('data-fk',o.key);
      if(mark) n.setAttribute('data-fc',mark);
      layer.appendChild(n);K.box.push(n);
      return n;
    }
    /* the page moves in: on all of them, if there are several */
    of('zoom').forEach(function(o){
      var u=o.B.u,big=o.f.r?8:o.part?4:3;
      if(zoom){
        var x=Math.min(zoom.u.x,u.x),y=Math.min(zoom.u.y,u.y);
        u={x:x,y:y,w:Math.max(zoom.u.x+zoom.u.w,u.x+u.w)-x,
          h:Math.max(zoom.u.y+zoom.u.h,u.y+u.h)-y};
        big=Math.max(zoom.big,big);
      }
      zoom={u:u,big:big};
      if(+o.f.dur>0) secs=+o.f.dur;
    });
    if(zoom){
      var z=focusZoom(zoom.u,W,zoom.big);
      K.zoom='translate('+z.x+'%,'+z.y+'%) scale('+z.k+')';
      view={x:-z.x/100*W/z.k,y:-z.y/z.k,w:W/z.k,h:100/z.k};
      page.setAttribute('data-fz',Math.round((secs||0.8)*1000));
    }
    /* The rest blurs, each object of it. So does one with a part that is the
       point, less that part: a copy of it is in the hole. (A blur of what is
       behind something would do for both, but browsers draw one wrong on a
       page that is scaled, and do not print it.) */
    var sp=of('spot');
    layer.style.setProperty('--fc-soft',(px*0.42).toFixed(2)+'px');
    sp.forEach(function(o){
      var part=o.part&&o.el&&!o.el.ownerSVGElement;
      (part?[]:[o.q.i]).concat(mkOn(s,o.q.a).filter(function(i){
        return !part||focusSame(s.annots[i].mk,o.f);})).forEach(function(i){
          $$('[data-idx="'+i+'"]',layer).forEach(function(el){
            el.classList.add('an-spot');K.spot.push(el);});});
      if(!part) return;
      var w=focusLit(layer,s,o,W);
      w.classList.add('an-sharp');
      put(w,o,'');
      if(getComputedStyle(o.el).clipPath!=='none') return;
      o.el.style.clipPath=focusClip(o.B.R,o.B.o,o.f.t?0.25:0,true);
      K.cut.push(o.el);
    });
    if(sp.length){
      layer.classList.add('an-spotlit');
      /* a filter an object has of its own stays under this one */
      $$('.an-item[data-idx]:not(.an-spot)',layer).forEach(function(el){
        if(!el.style||!el.style.filter) return;
        el.style.setProperty('--fc-own',el.style.filter);K.own.push(el);});
    }
    of('lens').forEach(function(o){
      var u=o.B.u,p=o.f.r?0:o.B.line?1:0.6,now=fresh(o.q);
      u={x:u.x-p,y:u.y-p,w:u.w+2*p,h:u.h+2*p};
      /* on what can be seen of the page */
      var e=view.h/100,at=focusLens({x:(u.x-view.x)/e,y:(u.y-view.y)/e,
        w:u.w/e,h:u.h/e},W,o.part?5:2.4),k=at.k,by=at.by;
      at={x:view.x+at.x*e,y:view.y+at.y*e,w:at.w*e,h:at.h*e};
      if(o.f.r){
        /* a part of a picture has a frame, and lines to its copy */
        var g=document.createElementNS(AN_NS,'svg'),R=u.x+u.w,D=u.y+u.h,
          T=at.x+at.w,L=at.y+at.h;
        by=by||(at.x>=R?'r':T<=u.x?'l':at.y>=D?'b':L<=u.y?'t':'');
        g.setAttribute('class','an-fc an-lens-from');
        g.setAttribute('viewBox','0 0 '+W.toFixed(3)+' 100');
        g.setAttribute('preserveAspectRatio','none');
        g.innerHTML='<path vector-effect="non-scaling-stroke" d="'
          +[[u.x,u.y,R,u.y,R,D,u.x,D,u.x,u.y]].concat({
            r:[[R,u.y,at.x,at.y],[R,D,at.x,L]],
            l:[[u.x,u.y,T,at.y],[u.x,D,T,L]],
            b:[[u.x,D,at.x,at.y],[R,D,T,at.y]],
            t:[[u.x,u.y,at.x,L],[R,u.y,T,L]]}[by]||[]).map(function(l){
              return 'M'+l.map(function(v){return v.toFixed(2);}).join(' ');
            }).join('')+'"/>';
        put(g,o,now?'from':'');
      }
      var w=focusWin('an-lens'+(o.f.r?' an-lens-part':''),u,at,k,W,
        focusCopies(layer,s,o.q));
      w.style.setProperty('--fc-page',pageBgOf(s));
      /* where it comes out of, and goes back to */
      w.setAttribute('data-fl','translate('+((u.x-at.x)/at.w*100).toFixed(2)
        +'%,'+((u.y-at.y)/at.h*100).toFixed(2)+'%) scale('
        +(1/k).toFixed(4)+')');
      put(w,o,now?'lens':'');
    });
    /* it glows: itself, or a copy of just the words, or a frame that does */
    of('glow').forEach(function(o){
      var col=tokVal(o.f.color||'@lift'),el=o.el,own='',mark;
      if(!o.part){
        if(!el) return;
        own=el.style.filter||'';
        K.lit.push({el:el,fi:own});
        el.setAttribute('data-fk',o.key);
      } else {
        el=put(focusLit(layer,s,o,W),o,'');
        if(!o.f.t){el.style.setProperty('--fc-col',col);
          el.classList.add('an-lit-box');}
      }
      mark=['glow',own].concat([-0.6,0,1].map(function(v){
        return focusGlow(col,px,v);})).join('|');
      el.setAttribute('data-fc',mark);
      el.style.filter=(own?own+' ':'')+focusGlow(col,px,0.5);
    });
    /* a band of light: a white copy, seen through a slit that goes across,
       over a dark one, as what is white already gets no lighter. They are
       there only while it does */
    of('shine').forEach(function(o){
      if(!fresh(o.q)) return;
      ['dim','shine'].forEach(function(k){
        var w=focusLit(layer,s,o,W);
        w.classList.add('an-'+k);
        put(w,o,k);});
    });
    if(K.zoom) page.classList.add('slide-stays');
    page.style.transformOrigin=K.zoom?'0 0':'';
    page.style.transform=K.zoom;
    return K;
  }
  /* Everything drawn on a layer taken off it, for it to be painted again.
     Returns how it was, for focusGo: {zoom: the page's transform, part of
     the way there if it is still moving, soft: the rest is blurred, spot:
     {whose is not}, box: what was drawn, lit: {how one that glowed looked},
     at: {how far a glow had come}}. */
  function focusOff(layer){
    var K=layer._fc,was={zoom:'none',soft:false,spot:{},box:[],lit:{},at:{}};
    layer._fc=null;
    if(!K||!K.page) return was;
    if(K.zoom||K.go.some(function(an){
      return an.id==='fc/zoom'&&an.playState==='running';}))
      was.zoom=getComputedStyle(K.page).transform||'none';
    K.lit.forEach(function(q){
      was.lit[q.el.getAttribute('data-idx')]=getComputedStyle(q.el).filter;});
    K.go.forEach(function(an){
      was.at[an.id]=an.currentTime;
      try{an.cancel();}catch(e){}});
    K.page.style.transform='';K.page.style.transformOrigin='';
    was.soft=layer.classList.contains('an-spotlit');
    layer.classList.remove('an-spotlit');
    K.spot.forEach(function(el){
      was.spot[el.getAttribute('data-idx')]=1;
      el.classList.remove('an-spot');});
    K.cut.forEach(function(el){el.style.clipPath='';});
    K.own.forEach(function(el){el.style.removeProperty('--fc-own');});
    K.lit.forEach(function(q){
      q.el.style.filter=q.fi;
      q.el.removeAttribute('data-fc');q.el.removeAttribute('data-fk');});
    K.box.forEach(function(n){
      if(n.parentNode) n.parentNode.removeChild(n);
      was.box.push(n);});
    return was;
  }
  /* The same of a page that was drawn once for each click (printFrames),
     which is left as it is. It goes into an exported page as text, as
     focusGo does. */
  function focusWas(page){
    var was={zoom:getComputedStyle(page).transform||'none',soft:false,
      spot:{},box:[],lit:{},at:{}};
    var lay=page.querySelector('.annot-layer');
    function all(q){return [].slice.call(lay.querySelectorAll(q));}
    if(!lay) return was;
    was.soft=lay.classList.contains('an-spotlit');
    all('.an-spot').forEach(function(el){
      was.spot[el.getAttribute('data-idx')]=1;});
    all('[data-idx][data-fc]').forEach(function(el){
      was.lit[el.getAttribute('data-idx')]=getComputedStyle(el).filter;});
    all('.an-fc').forEach(function(n){was.box.push(n);});
    try{
      page.getAnimations({subtree:true}).forEach(function(an){
        if(an.id.slice(0,3)==='fc/') was.at[an.id]=an.currentTime;});
    }catch(e){}
    return was;
  }
  /* is anything pointed out on such a page? */
  function focusShown(page){
    return page.hasAttribute('data-fz')
      ||!!page.querySelector('.an-fc,.an-spotlit,[data-fc]');}
  /* ...and all of it taken off, for it to be read. Was there any? */
  function focusOver(page){
    if(!focusShown(page)) return false;
    try{
      page.getAnimations({subtree:true}).forEach(function(an){
        if(an.id.slice(0,3)==='fc/') an.cancel();});
    }catch(e){}
    page.style.transform='';page.style.transformOrigin='';
    page.removeAttribute('data-fz');
    $$('.an-spotlit',page).forEach(function(l){
      l.classList.remove('an-spotlit');});
    $$('.an-spot',page).forEach(function(el){el.classList.remove('an-spot');});
    $$('.an-item[data-idx]',page).forEach(function(el){
      if(/evenodd/.test(el.style.clipPath)) el.style.clipPath='';});
    $$('.an-fc',page).forEach(function(n){n.parentNode.removeChild(n);});
    $$('[data-fc]',page).forEach(function(el){
      el.style.filter=el.getAttribute('data-fc').split('|')[1]||'';
      el.removeAttribute('data-fc');});
    return true;
  }
  /* ---- played ----
     From how a page was to how it is drawn now. `was`: null when it was not
     there. `rest`: what is new on it is simply there, for a step back,
     though the page still moves. Returns what is moving. It goes into an
     exported page as text (60), so it uses nothing of the editor's. */
  function focusGo(page,was,rest){
    var ease='cubic-bezier(.35,.05,.2,1)',out=[];
    var lay=page.querySelector('.annot-layer');
    function go(el,k,ms,o,id){
      try{
        var an=el.animate(k,Object.assign({duration:ms,easing:ease},o||{}));
        an.id='fc/'+(id||'');
        out.push(an);
        return an;
      }catch(e){return null;}
    }
    function gone(n){if(n.parentNode) n.parentNode.removeChild(n);}
    var to=getComputedStyle(page).transform||'none';
    if(was&&was.zoom!==to) go(page,[{transform:was.zoom,transformOrigin:'0 0'},
      {transform:to,transformOrigin:'0 0'}],
      +page.getAttribute('data-fz')||800,null,'zoom');
    if(!lay) return out;
    /* what blurs, and what comes back. The style sheet's own rule is over
       any animation, so it is a transition from how each was */
    var soft=lay.classList.contains('an-spotlit'),turn=[];
    if(was&&(soft||was.soft)) [].forEach.call(
      lay.querySelectorAll('.an-item[data-idx],.an-arrow-line[data-idx]'),
      function(el){
        var a=was.soft&&!was.spot[el.getAttribute('data-idx')],
          b=soft&&!el.classList.contains('an-spot');
        if(!a===!b||/\ban-(prebuild|anim-)/.test(el.getAttribute('class')))
          return;
        turn.push(el);
        el.style.setProperty('transition','none','important');
        el.classList.add(a?'an-soft-was':'an-soft-not');});
    if(turn.length){
      turn.forEach(function(el){void getComputedStyle(el).filter;});
      turn.forEach(function(el){
        el.style.setProperty('transition','filter .4s ease','important');
        el.classList.remove('an-soft-was');
        el.classList.remove('an-soft-not');});
      setTimeout(function(){turn.forEach(function(el){
        el.style.removeProperty('transition');});},450);
      out.push({id:'fc/soft',cancel:function(){}});
    }
    [].forEach.call(lay.querySelectorAll('[data-fc]'),function(el){
      var q=el.getAttribute('data-fc').split('|'),k=q[0],
        id=el.getAttribute('data-fk');
      if(k==='glow'){
        /* it goes on from click to click as it was going */
        var on=was&&was.at['fc/'+id],own=q[1]?q[1]+' ':'';
        if(on==null&&!rest) go(el,[{filter:own+q[2]},{filter:own+q[4]}],450,
          {easing:'ease-out'});
        var an=go(el,[{filter:own+q[4]},{filter:own+q[3]}],850,
          {iterations:Infinity,direction:'alternate',easing:'ease-in-out',
            delay:450},id);
        if(an&&(on!=null||rest)) an.currentTime=on!=null?on:450;
        return;
      }
      if(rest) return;
      if(k==='lens') go(el,[
        {opacity:0,transform:el.getAttribute('data-fl')},
        {opacity:1,offset:0.3},{opacity:1,transform:'none'}],550);
      else if(k==='from') go(el,[{opacity:0},{opacity:0,offset:0.5},
        {opacity:1}],650,{easing:'ease'});
      else if(k==='shine') go(el,[{opacity:1,maskPosition:'100% 0',
          webkitMaskPosition:'100% 0'},
        {opacity:1,maskPosition:'0% 0',webkitMaskPosition:'0% 0'}],1200,
        {easing:'cubic-bezier(.45,.05,.4,1)'});
      else if(k==='dim') go(el,[{opacity:0},{opacity:0.5,offset:0.25},
        {opacity:0.5,offset:0.7},{opacity:0}],1200,{easing:'linear'});
    });
    if(!was) return out;
    /* one that glowed does not any more */
    Object.keys(was.lit).forEach(function(i){
      [].forEach.call(lay.querySelectorAll('[data-idx="'+i+'"]:not([data-fc])'),
        function(el){
          go(el,[{filter:was.lit[i]},{filter:getComputedStyle(el).filter}],350,
            {easing:'ease'});});});
    /* what was floating over the slide goes, unless it is there still */
    was.box.forEach(function(n){
      var c=n.getAttribute('class'),id=n.getAttribute('data-fk');
      if(/\ban-(shine|dim)\b/.test(c)||[].some.call(
        lay.querySelectorAll('.an-fc'),function(e){
          return e.getAttribute('data-fk')===id
            &&e.getAttribute('class')===c;})) return;
      n.removeAttribute('data-fc');n.removeAttribute('data-fk');
      lay.appendChild(n);
      /* (what was sharp is there until what it is a copy of is again) */
      var back=n.getAttribute('data-fl'),stay=/\ban-sharp\b/.test(c);
      var an=go(n,back?[{opacity:1,transform:'none'},
          {opacity:0,transform:back}]:[{opacity:1},{opacity:stay?1:0}],
        stay?400:300,{easing:'ease',fill:'forwards'});
      if(an) an.onfinish=an.oncancel=function(){gone(n);}; else gone(n);
    });
    return out;
  }
  /* ---- in the show ----
     At the end of a paint (20). `was`: what focusOff said as it began. A page
     that is zoomed is kept within where it was: the bands beside it are as
     they are. */
  function focusPaint(layer,s,was){
    var here=!!stage&&stage.contains(layer),live=here&&mode==='view'&&!fxStill();
    var l=mode==='view'?focusNow(s):[],page=layer.closest('.slide'),K,z;
    if(!page) return;
    was=was||{zoom:'none',soft:false,spot:{},box:[],lit:{},at:{}};
    z=was.zoom!=='none'||l.some(function(q){return q.f.fx==='zoom';});
    if(here&&!fxStill()) focusEdge(page,live&&z);
    if(live) l.forEach(function(q){
      if(q.f.fx==='run') cbShowRun(q.a);});
    if(!l.length&&!z&&!was.soft&&!was.box.length&&!Object.keys(was.lit).length)
      return;
    K=focusDraw(layer,s,l,function(q){return revealCount===q.at+1;});
    l.forEach(function(q){
      if(revealCount===q.at+1&&!fxRest) fxTail(focusSecs(q.f));});
    if(live&&motionOK()) K.go=focusGo(page,was,fxRest);
  }
  function focusEdge(page,on){
    var a=page.getBoundingClientRect(),p=page.parentNode,b;
    if(!on){if(p.style.clipPath) p.style.clipPath='';return;}
    b=p.getBoundingClientRect();
    p.style.clipPath='inset('+[a.top-b.top,b.right-a.right,b.bottom-a.bottom,
      a.left-b.left].map(function(v){
        return Math.max(0,v).toFixed(2)+'px';}).join(' ')+')';
  }
  /* PURE. how long one takes to be there, in seconds */
  function focusSecs(f){
    return f.fx==='zoom'?(+f.dur>0?+f.dur:0.8)
      :{lens:0.55,spot:0.4,glow:0.45,shine:1.2}[f.fx]||0;}
  /* ---- tried in the editor ----
     On the objects themselves, for a moment, whatever the machine asks of a
     show: it is asked for. `list`: [{i, f}]. */
  var focusTryT=0,focusTryOn=null;
  function focusTrySecs(f){
    return focusSecs(f)+({zoom:1.2,shine:0.05,glow:2.1}[f.fx]||1.4);}
  function focusTryStop(){
    var l=focusTryOn,was,page;
    if(focusTryT){clearTimeout(focusTryT);focusTryT=0;}
    focusTryOn=null;
    if(!l) return;
    was=focusOff(l);page=l.closest('.slide');
    l.classList.remove('an-trying');
    if(!l.isConnected||!page) return;
    focusGo(page,was,true);
    setTimeout(function(){
      if(!focusTryOn&&page.isConnected&&mode==='edit') focusEdge(page);},850);
  }
  function focusTry(list,then){
    var s=pres.slides[cur],l=stage&&stage.querySelector('.annot-layer'),
      secs=0,was,page;
    if(focusTryT){clearTimeout(focusTryT);focusTryT=0;}
    if(!s||!l||mode!=='edit'){if(then) then();return;}
    was=focusOff(l);page=l.closest('.slide');
    focusTryOn=l;l.classList.add('an-trying');
    focusEdge(page,true);
    var K=focusDraw(l,s,list.map(function(q,j){
      return {i:q.i,a:s.annots[q.i],j:j,f:q.f,at:0};}).filter(function(q){
        secs=Math.max(secs,focusTrySecs(q.f));
        return q.a;}),function(){return true;});
    K.go=focusGo(page,was,false);
    focusTryT=setTimeout(function(){focusTryStop();if(then) then();},
      secs*1000);
  }
  /* several, those on one click together and one click after another. How
     long they take, in milliseconds */
  function focusTryEach(list){
    var at=[],ms=0;
    list.forEach(function(q){if(at.indexOf(q.f.at)<0) at.push(q.f.at);});
    at=at.sort(function(x,y){return x-y;}).map(function(o){
      return list.filter(function(q){return q.f.at===o;});});
    at.forEach(function(l){
      ms+=Math.max.apply(null,l.map(function(q){
        return focusTrySecs(q.f);}))*1000;});
    (function next(){if(at.length) focusTry(at.shift(),next);})();
    return ms;
  }
  /* ---- kept up with ----
     The words a focus is on, as those of a mark are (mkFollow, 48q), while
     they are typed in. */
  function focusWords(a){
    return !!a&&a.k==='text'&&!!a.focus&&!!a.oid
      &&[].concat(a.focus).some(function(f){return f&&Array.isArray(f.t);});}
  /* Returns the ones on words that are gone, [{a, j}]. `write`: the rest are
     told where theirs are now. */
  function focusKeep(layer,s,write){
    var lost=[];
    (s.annots||[]).forEach(function(a){
      if(focusWords(a)) [].concat(a.focus).forEach(function(f,j){
        if(!f||!Array.isArray(f.t)) return;
        var m={f:'box',on:a.oid,t:f.t,w:f.w,k:f.k},
          B=mkBoxes(layer,s,{k:'draw',mk:m},write);
        if(B&&B.gone) lost.push({a:a,j:j});
        if(!B||B.gone||!write||f.t[0]===m.t[0]&&f.t[1]===m.t[1]
          &&f.w===m.w&&f.k===m.k) return;
        f.t=m.t;f.w=m.w;histDrawn=true;
        if(m.k) f.k=m.k; else delete f.k;
      });
    });
    return lost;
  }
  /* PURE. An object without where its focuses' words are now, for undo:
     that follows from what is typed */
  function focusBare(a){
    if(![].concat(a.focus||[]).some(function(f){return f&&f.t;})) return a;
    var l=[].concat(a.focus).map(function(f){
      if(!f||!f.t) return f;
      f=Object.assign({},f,{t:1});
      delete f.w;delete f.k;
      return f;});
    return Object.assign({},a,{focus:Array.isArray(a.focus)?l:l[0]});
  }
