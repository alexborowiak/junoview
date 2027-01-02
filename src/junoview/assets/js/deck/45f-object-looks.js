/* 45f-object-looks.js holds an object's own looks: its corners, an outline,
   a glow, soft edges and a reflection.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An object's own looks ----
     What an object wears besides its fill and its shadow:
       rad    how round its corners are (a shape's are its own handle's,
              adj)
       bdc, bw, bds   an outline: its colour, weight and dash
       glow   {b, a, c}: a halo, how far it reaches, how solid, its colour
       soft   how far its edges fade into the page
       refl   {s, a, d, b}: itself upside down under it: how much of it
              shows, how solid it starts, the gap and its blur
     Lengths are px of a page 720 tall, as a shadow's are. Each is read
     through one function here, which checks it: a deck is a file anybody
     can write. What is left out is the default, and is never stored.
     An object with none of them is drawn as if this file were not here.

     An effect must not reach the handles an object has in the editor, so it
     goes on what the object is drawn with: a shape's svg, or a layer of its
     own inside the item (.an-ink), which an object has only while a look
     needs one. */
  var OLK_KINDS={
    rad:'text image cell table video flip chart code html web camera',
    edge:'image cell video flip chart html web camera',
    glow:'rect text image cell video flip chart code draw arrow',
    soft:'rect text image cell video flip',
    refl:'rect text image cell flip draw'};
  /* an outline's weight, a glow's and a reflection's numbers where the
     object does not say */
  var OLK_BW=2,OLK_GLOW={a:0.6,c:'@accent'},OLK_REFL={a:0.5,d:0,b:0};
  var OLK_MOST={rad:400,bw:100,glow:100,soft:100,gap:200,blur:40};
  /* a number of a file's, kept in range, or null */
  function olkNum(v,lo,hi){
    return (typeof v==='number'&&isFinite(v))
      ?Math.max(lo,Math.min(hi,v)):null;}
  /* does a shape crop give this picture or figure its outline */
  function olkCropped(a){
    var c=a&&a.crop;
    return !!(c&&((c.path&&c.path.length>2)||(c.shape&&c.shape!=='rect')));
  }
  /* whether an object, as it is now, can have a look */
  function olkCan(what,a){
    if(!a||(' '+OLK_KINDS[what]+' ').indexOf(' '+a.k+' ')<0) return false;
    /* a sound is a player with a name over it, and a mark (48q) is ink on
       something else */
    if(a.audio||(a.k==='draw'&&a.mk)) return false;
    /* (a copy of a film would stand still) */
    if(what==='refl'&&a.film) return false;
    /* a chart has no fill: its corners are its outline's */
    if(what==='rad'&&a.k==='chart') return !!olkEdge(a);
    if(what==='rad') return a.k==='text'?!a.shape:!olkCropped(a);
    if(what==='soft'&&(a.k==='rect'||a.k==='text')){
      /* only what is filled has an edge to fade */
      if(a.k==='text'&&!a.shape) return a.bg!==0;
      return !!(a.fill||a.grad)&&!SHAPE_OPEN[a.shape];
    }
    return true;
  }
  function olkRad(a){
    return olkCan('rad',a)?olkNum(a.rad,0,OLK_MOST.rad):null;}
  function olkDash(v){
    return (typeof v==='string'&&LINE_DASH[v])?v:'solid';}
  /* the outline of a kind that has none of its own to speak of: a picture,
     a figure, a clip, a book, a chart, a page */
  function olkEdge(a){
    if(!olkCan('edge',a)||typeof a.bdc!=='string'||!a.bdc||a.bdc==='none')
      return null;
    return {c:a.bdc,w:olkNum(a.bw,0.25,OLK_MOST.bw)||OLK_BW,st:olkDash(a.bds)};
  }
  function olkGlow(a){
    var g=a&&a.glow;
    if(!g||typeof g!=='object'||!olkCan('glow',a)) return null;
    var b=olkNum(g.b,0,OLK_MOST.glow),k=olkNum(g.a,0,1);
    if(!b||k===0) return null;
    return {b:b,a:k==null?OLK_GLOW.a:k,
      c:(typeof g.c==='string'&&g.c)?g.c:OLK_GLOW.c};
  }
  function olkSoft(a){
    return (a&&a.soft&&olkCan('soft',a)&&olkNum(a.soft,0,OLK_MOST.soft))||0;}
  function olkRefl(a){
    var r=a&&a.refl;
    if(!r||typeof r!=='object'||!olkCan('refl',a)) return null;
    var s=olkNum(r.s,0,1),k=olkNum(r.a,0,1),
      d=olkNum(r.d,0,OLK_MOST.gap),b=olkNum(r.b,0,OLK_MOST.blur);
    if(!s||k===0) return null;
    return {s:s,a:k==null?OLK_REFL.a:k,d:d||OLK_REFL.d,b:b||OLK_REFL.b};
  }
  /* a text box's gradient (a shape's is drawn by its shape) */
  function olkGrad(a){
    var g=a&&a.k==='text'&&!a.shape&&a.bg!==0?a.grad:null;
    if(!g||typeof g!=='object') return null;
    return (Array.isArray(g.stops)&&g.stops.length>1&&g.stops.every(
      function(q){return q&&typeof q.c==='string';}))||g.a?g:null;
  }
  /* ---- As they are kept ----
     what the panel and a .pptx give, in the stored form: in range, rounded,
     and what is the default left out. Null is none. */
  function olkR(v,p){var k=Math.pow(10,p||0);return Math.round(v*k)/k;}
  function olkGlowNorm(o){
    var g=olkGlow({k:'rect',glow:o});
    if(!g||!(olkR(g.b,1)>0)) return null;
    var out={b:olkR(g.b,1)};
    if(olkR(g.a,2)!==OLK_GLOW.a) out.a=olkR(g.a,2);
    if(g.c!==OLK_GLOW.c) out.c=g.c;
    return out.a===0?null:out;
  }
  function olkReflNorm(o){
    var r=olkRefl({k:'rect',refl:o});
    if(!r||!(olkR(r.s,2)>0)) return null;
    var out={s:olkR(r.s,2)};
    if(olkR(r.a,2)!==OLK_REFL.a) out.a=olkR(r.a,2);
    if(olkR(r.d,1)) out.d=olkR(r.d,1);
    if(olkR(r.b,1)) out.b=olkR(r.b,1);
    return out.a===0?null:out;
  }
  /* ---- Drawn ---- */
  function olkEl(tag,o){
    var n=document.createElementNS(SVGNS,tag);
    Object.keys(o||{}).forEach(function(k){n.setAttribute(k,o[k]);});
    return n;
  }
  function olkPx(v){return (Math.round(v*100)/100)+'px';}
  /* what a crop cuts a picture to, in percent of its box, as cropCss cuts
     it: a rectangle, an ellipse or points. Null when nothing is cut. */
  function olkCut(a,s){
    var c=a&&a.crop; if(!c) return null;
    if(c.path&&c.path.length>2) return {pts:c.path};
    var sh=c.shape||'rect',t=+c.t||0,r=+c.r||0,b=+c.b||0,l=+c.l||0;
    var w=100-l-r,h=100-t-b;
    if(w<=0||h<=0) return null;
    if(sh==='ellipse') return {el:[l+w/2,t+h/2,w/2,h/2]};
    if(sh==='circle'){
      var B=fpBox(a,s),m=(t||r||b||l)
        ?Math.min(w,h)/200*Math.sqrt((B.w*B.w+B.h*B.h)/2):Math.min(B.w,B.h)/2;
      return {el:[l+w/2,t+h/2,m/B.w*100,m/B.h*100]};
    }
    if(CROP_POLY[sh]) return {pts:CROP_POLY[sh].map(function(p){
      return [l+p[0]*w/100,t+p[1]*h/100];})};
    if(sh==='round') return {box:[l,t,w,h],c:Math.min(w,h)*0.14};
    return (t||r||b||l)?{box:[l,t,w,h],c:0}:null;
  }
  /* an outline as an svg laid over its box: along the box's edge with its
     corners `r` px round, or along what a crop leaves. `off` px of the edge
     stay clear of it, where the box cuts off what is outside it. */
  function olkLine(e,k,r,cut,off){
    var w=Math.max(0.5,e.w*k),n,sv=olkEl('svg',{'class':'an-outl',
      'aria-hidden':'true'});
    off=off||0;
    if(off) sv.style.cssText='left:'+olkPx(off)+';top:'+olkPx(off)+';width:calc(100% - '
      +olkPx(off*2)+');height:calc(100% - '+olkPx(off*2)+');';
    if(cut){
      sv.setAttribute('viewBox','0 0 100 100');
      sv.setAttribute('preserveAspectRatio','none');
      n=cut.el?olkEl('ellipse',{cx:cut.el[0],cy:cut.el[1],
          rx:cut.el[2],ry:cut.el[3]})
        :cut.pts?olkEl('polygon',{points:cut.pts.map(function(p){
          return olkR(p[0],2)+','+olkR(p[1],2);}).join(' ')})
        :olkEl('rect',{x:cut.box[0],y:cut.box[1],width:cut.box[2],
          height:cut.box[3],rx:cut.c,ry:cut.c});
      n.setAttribute('vector-effect','non-scaling-stroke');
    } else {
      n=olkEl('rect',{x:0,y:0,width:'100%',height:'100%'});
      if(r>off) n.setAttribute('rx',olkR(r-off,2));
    }
    n.setAttribute('fill','none');
    n.setAttribute('stroke',tokVal(e.c));
    n.setAttribute('stroke-width',olkR(w,2));
    n.setAttribute('stroke-linejoin',cut&&cut.pts?'round':'miter');
    if(LINE_DASH[e.st]){
      /* a heavier line has longer dashes */
      var m=k*Math.max(1,e.w/SW_DEFAULT);
      n.setAttribute('stroke-dasharray',LINE_DASH[e.st].split(' ')
        .map(function(v){return olkR(v*m,2);}).join(' '));
      if(e.st==='dot') n.setAttribute('stroke-linecap','round');
    }
    sv.appendChild(n);
    return sv;
  }
  /* soft edges, as a filter of its own: what is drawn, as solid as its
     outline is blurred, and nothing at all on the edge itself. It works on
     any outline, a star's or a cut-out's, and on a fill that is see-through
     (the outline is taken as solid before it is blurred). The filter lives
     inside what it softens. */
  var olkSeq=0;
  function olkSoften(node,px){
    var id='jv-soft-'+(++olkSeq),
      f=olkEl('filter',{id:id,x:'-25%',y:'-25%',width:'150%',height:'150%',
        'color-interpolation-filters':'sRGB'});
    function ramp(from,slope,cut){
      var t=olkEl('feComponentTransfer',from?{'in':from}:{});
      t.appendChild(olkEl('feFuncA',{type:'linear',slope:slope,
        intercept:cut}));
      f.appendChild(t);
    }
    ramp('SourceAlpha',20,0);
    f.appendChild(olkEl('feGaussianBlur',{stdDeviation:olkR(px/2,2)}));
    ramp('',2,-1);
    f.appendChild(olkEl('feComposite',{'in':'SourceGraphic',
      operator:'in'}));
    if(node.namespaceURI===SVGNS){
      var d=olkEl('defs');d.appendChild(f);node.insertBefore(d,node.firstChild);
    } else {
      var sv=olkEl('svg',{'class':'an-fxdef','aria-hidden':'true'});
      sv.appendChild(f);node.appendChild(sv);
    }
    node.setAttribute('data-soft',id);
  }
  /* a glow, round a box or round ink: two shadows with no offset reach as
     far, and are as strong, as the box's one that is wider than its box */
  function olkGlowCss(g,k,box){
    var c=shadowRgba(g.c,g.a);
    var f=function(v){return (v*k).toFixed(1)+'px';};
    var one='drop-shadow(0 0 '+f(g.b/2)+' '+c+')';
    return box?'0 0 '+f(g.b)+' '+f(g.b/3)+' '+c:one+' '+one;
  }
  /* the filter of what an object is drawn with: its edges, its glow, and
     its shadow `p` over both */
  function olkFilter(node,a,p,k){
    var id=node&&node.getAttribute('data-soft'),g=olkGlow(a);
    return [id?'url("#'+id+'")':'',g?olkGlowCss(g,k):'',
      p?shadowCss(p,k,false):''].filter(Boolean).join(' ');
  }
  /* a child of an item by what it is */
  function olkKid(el,sel){
    return [].filter.call(el.children,function(c){
      return c.matches&&c.matches(sel);})[0]||null;}
  /* what is the editor's in an item, and not the object */
  var OLK_CHROME='.an-cellhead,.an-cellpick,.an-resize,.an-rotate,.an-rotz,'
    +'.an-adj,.an-buildno,.an-verwait,.an-flippages,.an-crop-ghost,.an-refl';
  /* the layer an object's look goes on, with the object in it. `cut`: what
     is in it ends at its corners (a figure's card, which the item cut off
     before its look had to reach past it). */
  function olkInk(el,kids,cut){
    var ink=document.createElement('div'),at=kids[0];
    ink.className='an-ink';
    el.insertBefore(ink,at);
    var to=ink;
    if(cut){to=document.createElement('div');to.className='an-inkcut';
      ink.appendChild(to);}
    kids.forEach(function(n){to.appendChild(n);});
    el.classList.add('an-inked');
    return ink;
  }
  /* where a picture lies in a box that is not its shape, in percent of the
     box; null where it fills it */
  function olkPicRect(a,s,im){
    if(!im||a.crop||a.stretch||a.film||(a.win&&a.win.w>0)) return null;
    var nw=im.naturalWidth,nh=im.naturalHeight;
    if(!nw||!nh) return null;
    var B=fpBox(a,s),q=(nw/nh)/(B.w/B.h);
    if(Math.abs(q-1)<0.004) return null;
    var w=Math.min(1,q)*100,h=Math.min(1,1/q)*100;
    return [(100-w)/2,(100-h)/2,w,h];
  }
  /* a shape drawn again while its handle is dragged keeps what the one
     before it wore: the filter, its soft edges cut for the new outline, and
     the reflection */
  function olkAgain(el,old,nu,a,k){
    var f=old.style.filter,was=old.getAttribute('data-soft'),
      soft=olkSoft(a),ref=olkRefl(a);
    if(soft&&was){
      olkSoften(nu,soft*k);
      f=f.split(was).join(nu.getAttribute('data-soft'));
    }
    nu.style.filter=f;
    if(ref) olkMirror(el,a,ref,k);
  }
  /* A box whose fill and border are the item's own (a rectangle, a text
     box) with soft edges: both go to a layer under its words. */
  function olkUnder(el,mini){
    var u=document.createElement(mini?'span':'div'),st=el.style,i,n,bw;
    u.className='an-ink an-under';
    for(i=0;i<st.length;i++){
      n=st[i];
      if(/^(background|border)/.test(n))
        u.style.setProperty(n,st.getPropertyValue(n));}
    bw=mini?0:st.borderTopWidth===''?1:(parseFloat(st.borderTopWidth)||0);
    u.style.inset=olkPx(-bw);
    el.insertBefore(u,el.firstChild);
    el.classList.add('an-stripped');
    return u;
  }
  /* the border style a CSS box draws an outline's dash with, and the two a
     border cannot draw, which are laid over it */
  function olkBorder(v){
    v=olkDash(v);
    return v==='solid'?'solid':v==='dot'?'dotted':'dashed';}
  function olkBoxDash(a){
    var st=(a.k==='rect'||isShapeText(a))
      ?((!a.shape||a.shape==='rect'||a.shape==='ellipse')
        &&a.bdc!=='none'?olkDash(lineStyle(a)):'')
      :((a.k==='text'||a.k==='code')&&a.bdc&&a.bdc!=='none'
        ?olkDash(a.bds):'');
    return (st==='dashdot'||st==='lgdash')?st:'';
  }
  /* the object in a box being cropped is the picture itself */
  function olkTrimming(a,s){
    return !!cropMode&&mode==='edit'&&annotByIdx(s,selAnnot)===a;}
  /* One object's looks, put on its item before it joins the page. `k` is
     the page's scale (pageScale); a thumbnail's item has other parts and
     no handles, and is dressed by the same rules. */
  function olkDress(el,a,s,k){
    if(!el||!a) return;
    var r=olkRad(a),e=olkEdge(a),soft=olkSoft(a),ref=olkRefl(a),
      g=olkGlow(a),dd=olkBoxDash(a);
    if(r==null&&!e&&!soft&&!ref&&!g&&!dd) return;
    if(olkTrimming(a,s)) return;
    var px=r==null?null:r*k,rs=px==null?'':olkPx(px);
    var mini=!el.classList.contains('an-item');
    if(px!=null){
      if(!mini) el.style.setProperty('--tk-rad',rs);
      el.style.borderRadius=rs;
    }
    var kids,ink,cut=(a.k==='image'||a.k==='cell')?olkCut(a,s):null;
    if(a.k==='image'){
      kids=[].filter.call(el.children,function(c){
        return c.matches('.an-imgel,.an-imgwin,img,.mini-imgwin');});
      if(!kids.length) return;
      ink=olkInk(el,kids);
      var im=ink.querySelector('img'),fit=function(){
        var q=olkPicRect(a,s,im); if(!q) return;
        ['left','top','width','height'].forEach(function(n,i){
          ink.style[n]=olkR(q[i],3)+'%';});
        ink.style.right=ink.style.bottom='auto';
      };
      if(im.naturalWidth) fit();
      else im.addEventListener('load',function(){
        fit();
        if(ref&&olkKid(el,'.an-refl')) olkMirror(el,a,ref,k);
      },{once:true});
      if(px!=null||e){
        kids[0].style.borderRadius=rs||'0';
        /* a trim is cut with the corners it leaves */
        if(px&&cut&&kids[0].style.clipPath)
          kids[0].style.clipPath=kids[0].style.clipPath
            .replace(/\)$/,' round '+rs+')');
      }
      if(e) ink.appendChild(olkLine(e,k,px||0,cut));
      if(soft) olkSoften(ink,soft*k);
      return;
    }
    if(a.k==='cell'||a.k==='flip'||a.k==='video'){
      kids=[].filter.call(el.children,function(c){
        return a.k==='cell'?!c.matches(OLK_CHROME)
          :c.matches('.an-flipstage,.an-mediael,img');});
      if(px!=null&&a.k!=='cell') kids.forEach(function(c){
        c.style.borderRadius=rs;
        [].forEach.call(c.querySelectorAll('.an-flipimg'),function(m){
          m.style.borderRadius=rs;});});
      /* (a thumbnail of a clip is a box with a sign in it) */
      if(!kids.length){
        if(e&&mini) el.appendChild(olkLine(e,k,px||0));
        return;
      }
      if(!(e||soft||ref||(g&&a.crop))) return;
      ink=olkInk(el,kids,a.k==='cell');
      if(mini&&a.crop&&el.style.clipPath){
        ink.firstChild.style.clipPath=el.style.clipPath;
        el.style.clipPath=el.style.webkitClipPath='';
      }
      if(e){
        if(px==null) el.style.borderRadius='0';
        ink.appendChild(olkLine(e,k,px||0,cut));
      }
      if(soft) olkSoften(ink,soft*k);
      return;
    }
    if(a.k==='rect'||a.k==='text'||a.k==='code'){
      var sv=olkKid(el,'.an-shape-svg');
      if(sv){if(soft) olkSoften(sv,soft*k);return;}
      var box=soft?olkUnder(el,mini):el;
      if(dd&&!mini){
        var bw=parseFloat(box.style.borderTopWidth)||1,
          col=box.style.borderTopColor;
        box.style.borderColor='transparent';
        var rd=px==null?tokens().rad*1:px;
        box.appendChild(a.shape==='ellipse'
          ?olkLine({c:col,w:bw/k,st:dd},k,0,{el:[50,50,50,50]},-bw/2)
          :olkLine({c:col,w:bw/k,st:dd},k,rd,null,-bw/2));
      }
      if(soft) olkSoften(box,soft*k);
      return;
    }
    /* a table with round corners keeps its outer rules round them */
    if(a.k==='table'){
      if(px&&a.grid!==0){
        var ln=el.style.getPropertyValue('--tbl-line'),
          tw=parseFloat(el.style.getPropertyValue('--tbl-sw'))||1;
        if(ln) el.appendChild(olkLine({c:ln,w:tw/k,st:'solid'},k,px,null,tw/2));
      }
      return;
    }
    /* what is left: a chart's outline is on its edge; a web page, a box of
       HTML and a camera end at theirs, so it is just inside */
    if(a.k==='html'&&r!=null){
      var fr=olkKid(el,'.an-htmlframe');
      if(fr) fr.style.borderRadius=olkPx(r);   /* (its frame is scaled) */
    }
    if(e) el.appendChild(olkLine(e,k,px==null&&a.k!=='chart'&&a.k!=='html'
      ?tokens().rad*1:px||0,null,a.k==='chart'?0:Math.max(0.5,e.w*k)/2));
  }
  /* A glow and a shadow, cast from what an object is drawn with
     (shadowPaint). `p` is its shadow (shadowOf) or null. */
  function olkCast(el,a,p,k){
    var ink=olkKid(el,'.an-ink'),g=olkGlow(a),node=null,pre='',
      box=function(sh,gl){
        var l=[gl?olkGlowCss(gl,k,true):'',sh?shadowCss(sh,k,true):'']
          .filter(Boolean);
        if(l.length) el.style.boxShadow=l.join(', ');},
      cast=function(n,sh){
        var f=olkFilter(n,a,sh,k);
        n.style.filter=(pre?pre+' ':'')+f;};
    if(isShp(a)||a.k==='draw') node=olkKid(el,'.an-shape-svg')||ink;
    else if(a.k==='image'){
      node=ink||(a.crop?null:olkKid(el,'.an-imgwin')||olkKid(el,'.an-imgel'));
      if(a.crop){
        /* a crop would clip a shadow drawn inside it */
        if(p) el.style.filter=shadowCss(p,k,false);
        if(node) cast(node,null);
        return;
      }
      /* a picture's own corrections ride with its shadow */
      if(node&&node.classList.contains('an-imgel')) pre=node.style.filter;
      if(!node) node=el;
    } else if(a.k==='chart'&&!olkEdge(a)) node=olkKid(el,'.an-chartsvg');
    else if(a.k==='html'&&!olkEdge(a)){
      /* (its frame is laid out on a page 720 tall, and scaled) */
      node=olkKid(el,'.an-htmlframe');if(node) k=1;
    } else if(ink&&(ink.getAttribute('data-soft')||a.crop)) node=ink;
    if(a.k==='text'&&!isShapeText(a)){
      /* a box with no fill of its own casts the shadow of its words, and
         one with nothing round it glows from them */
      var own=a.bg!==0&&!!(a.bgc||olkGrad(a)),
        edged=a.bg!==0||(a.bdc&&a.bdc!=='none');
      if(node) cast(node,own?p:null); else box(own?p:null,edged?g:null);
      if((p&&!own)||(g&&!edged)) [].forEach.call(
        el.querySelectorAll('.an-tx'),function(t){
          t.style.filter=[g&&!edged?olkGlowCss(g,k):'',
            p&&!own?shadowCss(p,k,false):''].filter(Boolean).join(' ');});
      return;
    }
    if(node) cast(node,p); else box(p,g);
  }
  /* ---- A reflection ----
     A copy of what the object is drawn with, upside down under it and
     fading, last in the item so the copy is never the first of its kind a
     reader of the item finds. Drawn once everything else is. */
  function olkReflect(layer,s){
    if(!layer||!s) return;
    var k=null;
    (s.annots||[]).forEach(function(a,i){
      var o=olkRefl(a); if(!o||olkTrimming(a,s)) return;
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      if(!el) return;
      if(k===null) k=pageScale(layer);
      olkMirror(el,a,o,k);
    });
  }
  /* ...and copied again once a page is as it will be printed: with the words
     a handout leaves out gone from it too, and those drawn again for paper as
     they are now. The fade goes on a little past the object all round: some
     PDF readers draw what lies along its own edges. (Not far past: some have
     so many steps for a fade, however long it is.) */
  var olkFar=0;
  function olkOnPaper(root){
    olkFar=40;
    try{$$('.an-refl',root).forEach(function(h){
      if(h._olkAgain) h._olkAgain();});
    } finally{olkFar=0;}
  }
  var OLK_WORDS='.an-tx,.an-shape-svg,.an-eqno,.an-arcsvg,.an-hlsvg,.an-under,'
    +'.an-outl,.mini-wd';
  function olkMirror(el,a,o,k){
    var was=olkKid(el,'.an-refl'),ink=olkKid(el,'.an-ink:not(.an-under)'),
      sv=olkKid(el,'.an-shape-svg'),c,bw=0,e=olkEdge(a),L=0,T=0,W=100,H=100,
      ow=e?Math.max(0.5,e.w*k):0;
    if(was) was.remove();
    if(ink){
      c=ink.cloneNode(true);
      /* (its soft edges are a filter the one it copies still holds) */
      [].forEach.call(c.querySelectorAll('.an-fxdef'),function(n){n.remove();});
      if(ink.style.width){L=parseFloat(ink.style.left);
        T=parseFloat(ink.style.top);W=parseFloat(ink.style.width);
        H=parseFloat(ink.style.height);}
      var id=ink.getAttribute('data-soft');
      c.style.cssText=id?'filter:url("#'+id+'")':'';
    } else if((a.k==='rect'||a.k==='draw')&&sv){
      c=sv.cloneNode(true);
      id=sv.getAttribute('data-soft');
      c.style.filter=id?'url("#'+id+'")':'none';
      ow=Math.max(0.5,swOf(a)*k);
    } else {
      c=el.cloneNode(false);
      c.className=String(el.className).split(/\s+/).filter(function(n){
        return n&&!/^(an-item|sel|grpsel|an-(small|linked|offpage|locked|prebuild|pv|mix|spotlit)|an-(move|mo|fx)-.*|lb-.*)$/
          .test(n);}).join(' ');
      ['data-idx','data-link','data-href','data-sid','data-script','role',
        'tabindex','title','id','aria-label'].forEach(function(n){
        c.removeAttribute(n);});
      [].forEach.call(el.childNodes,function(n){
        if(n.nodeType===3||(n.matches&&n.matches(OLK_WORDS)))
          c.appendChild(n.cloneNode(true));});
      bw=el.clientTop||parseFloat(el.style.borderTopWidth)||0;
      c.style.cssText+=';position:absolute;left:0;top:0;right:auto;bottom:auto;'
        +'box-sizing:border-box;width:100%;height:100%;min-height:0;'
        +'max-width:none;margin:0;'
        +'transform:none;opacity:1;box-shadow:none;filter:none;'
        +'mix-blend-mode:normal;';
      [].forEach.call(c.querySelectorAll('[contenteditable]'),function(n){
        n.removeAttribute('contenteditable');});
      [].forEach.call(c.children,function(n){
        if(!n.matches('.an-under,.an-shape-svg')) return;
        var q=n.getAttribute('data-soft');
        n.style.filter=q?'url("#'+q+'")':'none';});
      if(sv) ow=Math.max(0.5,swOf(a)*k);
    }
    /* room for an outline that stands half outside, and for the blur */
    var m=Math.ceil(ow/2+o.b*k*2)+olkFar,h=document.createElement('div'),
      inn=document.createElement('div');
    h.className='an-refl';
    h.setAttribute('aria-hidden','true');h.setAttribute('inert','');
    h.style.left='calc('+olkR(L,3)+'% - '+olkPx(m+bw)+')';
    h.style.top='calc('+olkR(T+H,3)+'% + '+olkPx(bw+ow+o.d*k-m)+')';
    h.style.width='calc('+olkR(W,3)+'% + '+olkPx(2*(m+bw))+')';
    h.style.height='calc('+olkR(H,3)+'% + '+olkPx(2*(m+bw))+')';
    var mask='linear-gradient(to bottom,rgba(0,0,0,'+olkR(o.a,3)+') '+olkPx(m)
      +',rgba(0,0,0,0) calc('+olkPx(m)+' + (100% - '+olkPx(2*m)+') * '
      +olkR(o.s,3)+'))';
    h.style.webkitMaskImage=mask;h.style.maskImage=mask;
    inn.className='an-reflin';
    inn.style.inset=olkPx(m);
    if(o.b) inn.style.filter='blur('+olkPx(o.b*k)+')';
    inn.appendChild(c);h.appendChild(inn);
    h._olkAgain=function(){olkMirror(el,a,o,k);};
    el.appendChild(h);
  }
  /* ---- In a thumbnail ----
     the same looks at its scale, put on what miniDiagram draws an object
     with. A thumbnail has no handles, so what an item casts may come from
     the whole of its box. */
  function olkMini(el,a,s){
    var k=miniHNow/SW_REF_H,g=olkGlow(a),soft=olkSoft(a),ref=olkRefl(a),
      p=shadowOf(a),ink,sv,f;
    olkDress(el,a,s,k);
    ink=olkKid(el,'.an-ink');sv=olkKid(el,'.an-shape-svg');
    if(a.k==='image'||a.k==='rect'||a.k==='draw'||isShp(a)){
      /* its shadow is its picture's or its ink's, whatever its shape */
      var n=ink||sv||el;
      if(n!==el&&a.k==='image') el.style.filter=pfxCss(a);
      f=olkFilter(n,a,p,k);
      if(n===el) f=[pfxCss(a),f].filter(Boolean).join(' ');
      if(f) n.style.filter=f;
    } else if(a.k==='text'){
      var own=a.bg!==0&&!!(a.bgc||olkGrad(a)),
        edged=a.bg!==0||(a.bdc&&a.bdc!=='none');
      if(ink){f=olkFilter(ink,a,own?p:null,k);if(f) ink.style.filter=f;}
      else if(g&&edged||own&&p) el.style.boxShadow=[
        'inset 0 0 0 .5px var(--mini-edge,transparent)',
        g&&edged?olkGlowCss(g,k,true):'',own&&p?shadowCss(p,k,true):'']
        .filter(Boolean).join(', ');
      if(g&&!edged) el.style.filter=olkGlowCss(g,k);
    } else if(a.k==='chart'&&!olkEdge(a)){
      f=olkFilter(null,a,p,k);
      if(f) el.style.filter=f;
    } else if(g||p){
      f=ink&&ink.getAttribute('data-soft');
      if(f) ink.style.filter=olkFilter(ink,a,p,k);
      else el.style.boxShadow=[g?olkGlowCss(g,k,true):'',
        p?shadowCss(p,k,true):''].filter(Boolean).join(', ');
    }
    if(ref) olkMirror(el,a,ref,k);
  }
