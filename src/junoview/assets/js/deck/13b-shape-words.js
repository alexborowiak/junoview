/* 13b-shape-words.js: words inside a shape, and a shape's handles.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A shape with words in it ----
     One object, not a text box laid over a shape. A shape with no words is
     k:'rect'. Once text is typed in, it becomes a text box that wears the
     shape: k:'text' with `shape`, so everything words do (the Style tab,
     styles, lists, AutoFit, effects, find and replace, spelling,
     references, bullet builds, .pptx paragraphs) uses the words' own code.
     What belongs to the shape keeps the shape's keys: `fill`, `fillc`,
     `grad` and `bgop` its fill, `adj` its handles, `flipH`/`flipV`. Its
     outline is `bdc` and `bw`, which a text box's border already is, and
     `bds`, the dash (`style` is the name of a text style on a text box).
     Its height is `fh`, the height a text box keeps. With its words
     removed it goes back to being a plain shape. */
  function isShapeText(a){
    return !!a&&a.k==='text'&&typeof a.shape==='string'&&a.shape!=='';
  }
  function isShp(a){return !!a&&(a.k==='rect'||isShapeText(a));}
  /* a shape that can hold words: not a line icon and not a letter */
  function shpTakesWords(a){
    return !!a&&a.k==='rect'&&!SHAPE_GLYPH[a.shape]
      &&!(typeof lineIcon==='function'&&lineIcon(a.shape));
  }
  /* PowerPoint's insets, 0.1 and 0.05 inches of a 7.5 inch page, in percent
     of the page's height: left, top, right, bottom */
  var SHP_INS=[1.333,0.667,1.333,0.667];
  /* what is an outline's colour when none was chosen, whichever it is */
  function shpLineCol(a){
    var c=isShapeText(a)?a.bdc:(a&&a.color);
    return (c&&c!=='none')?c:defaultLine(a);
  }
  /* the shape's outline, its dash or its weight, set where each keeps it */
  function shpLineSet(a,key,v){
    if(!isShapeText(a)){
      if(key==='style') delete a.dash;
      a[key]=v;return;
    }
    if(key==='style'){if(v&&v!=='solid') a.bds=v; else delete a.bds;}
    else if(key==='sw') a.bw=v;
  }
  /* a shape becomes the text box that wears it */
  function shpWords(a){
    if(!shpTakesWords(a)) return false;
    var shape=a.shape||'rect',ls=lineStyle(a),sw=swOf(a),c=a.color;
    a.k='text';a.shape=shape;a.fh=Math.round((+a.h||10)*100)/100;
    delete a.h;delete a.color;delete a.style;delete a.dash;delete a.sw;
    if(c) a.bdc=c;
    a.bw=sw;
    if(ls!=='solid') a.bds=ls;
    a.bg=0;
    if(!('text' in a)) a.text='';
    if(a.size==null) a.size=2.6;
    if(a.align==null) a.align='center';
    if(a.va==null) a.va='m';
    if(a.fit==null) a.fit='shrink';
    if(a.states) stpKind(a,true);
    return true;
  }
  /* ...and back, when nothing was left in it: what only words have goes */
  var SHP_WORDKEYS=('text html pg size font b i u strike align color style list '
    +'lh pspace paft ind arc bg bgc bdc bw bds fh fit va ins ncol cgap nowrap '
    +'tab mar tmar mind lcol lsz lstart md maths ph txop chs tol tsh tgl lbl '
    +'capOf bib').split(' ');
  function shpBare(a){
    if(!isShapeText(a)) return false;
    var h=a.fh,c=a.bdc,sw=a.bw>0?a.bw:SW_DEFAULT,ls=a.bds,shape=a.shape;
    SHP_WORDKEYS.forEach(function(k){delete a[k];});
    if(a.anim){delete a.anim.by;delete a.anim.hl;delete a.anim.casc;
      delete a.anim.gap;}
    a.k='rect';a.h=h;
    if(shape==='rect') delete a.shape;
    if(c) a.color=c;
    a.sw=sw;
    if(ls) a.style=ls;
    if(a.states) stpKind(a,false);
    return true;
  }
  function shpNoWords(a){
    return !String(a&&a.text||'').trim()&&!(Array.isArray(a.pg)&&a.pg.length>1);
  }
  /* ---- Typed in ---------------------------------------------------------
     A double-click, Enter or F2, a letter typed with the shape selected:
     the same as a text box. Nothing is a change until something is typed:
     a shape opened and left is as it was, with no step of undo. */
  function shpOpen(layer,idx){
    var s=pres.slides[cur],a=s&&typeof idx==='number'?(s.annots||[])[idx]:null;
    if(!shpTakesWords(a)||lockedAll(a)||a.note) return false;
    var keep=deep(a);
    if(!shpWords(a)) return false;
    renderAnnots(layer,s);selectAnnot(layer,idx);
    focusText(layer,idx);
    var tx=layer.querySelector('.an-item[data-idx="'+idx+'"] .an-tx');
    if(tx) tx._shpWas=keep;
    return true;
  }
  /* opened and nothing typed: exactly the shape it was, where it is now */
  function shpAsIt(a,was){
    if(!was||was.oid!==a.oid) return false;
    var now={x:a.x,y:a.y,w:a.w,h:a.fh,rot:a.rot};
    Object.keys(a).forEach(function(k){delete a[k];});
    Object.keys(was).forEach(function(k){a[k]=was[k];});
    ['x','y','w','h'].forEach(function(k){
      if(Math.abs((+now[k]||0)-(+a[k]||0))>0.02) a[k]=now[k];});
    return true;
  }
  /* fn with the file as it is once the box is left: a shape with every word
     taken back out of it is a shape, and the undo step before them */
  function shpAsLeft(el,idx,fn){
    var s=pres.slides[cur],a=s&&typeof idx==='number'?(s.annots||[])[idx]:null,
      held=a&&el._shpWas&&isShapeText(a)&&shpNoWords(a)?Object.assign({},a):null;
    if(!held||!shpAsIt(a,el._shpWas)) return fn();
    try{return fn();}
    finally{
      Object.keys(a).forEach(function(k){delete a[k];});
      Object.assign(a,held);
    }
  }
  /* called as a box is left (editableText's blur): a shape with nothing in
     it is a shape again. The slide is drawn again once the press that left
     it is over -- a redraw under a press would take the thing pressed
     from under the pointer. */
  function shpLeft(layer,idx,el){
    var s=pres.slides[cur],a=s&&typeof idx==='number'?(s.annots||[])[idx]:null;
    if(!isShapeText(a)||!shpNoWords(a)) return false;
    if(!shpAsIt(a,el&&el._shpWas)) shpBare(a);
    var go=function(){
      if(mode!=='edit'||pres.slides[cur]!==s||!layer.isConnected) return;
      if(liveTextEditable()) return;
      renderAnnots(layer,s);
      if(selAnnot===idx) selectAnnot(layer,idx); else paintSel(layer);
    };
    if(shpPressed) document.addEventListener('mouseup',function up(){
      document.removeEventListener('mouseup',up,true);setTimeout(go,0);},true);
    else setTimeout(go,0);
    return true;
  }
  var shpPressed=false;
  function shpBoot(){
    document.addEventListener('mousedown',function(){shpPressed=true;},true);
    document.addEventListener('mouseup',function(){shpPressed=false;},true);
    shpAdjBoot();
  }
  /* ---- Drawn ------------------------------------------------------------ */
  /* the box's two sides in its own units, the shorter 100 */
  function shpBoxOf(a){
    var pg=pageOf(paintSlide),w=+a.w||0,h=isShapeText(a)?+a.fh:+a.h;
    if(!(w>0&&h>0&&pg&&pg.mm)) return {W:100,H:100};
    var ar=Math.max(0.002,Math.min(500,(w*pg.mm[0])/(h*pg.mm[1])));
    return ar>=1?{W:100*ar,H:100}:{W:100,H:100/ar};
  }
  function shpGeoOf(shp,a){
    var b=shpBoxOf(a),g=shpGeo(shp,a&&a.adj,b.W,b.H);
    if(!g) return null;
    g.W=b.W;g.H=b.H;
    return g;
  }
  /* the paths, as PowerPoint paints one: every fill, then every line */
  function shpPaths(svg,geo,p,fillVal,a,shp){
    svg.setAttribute('viewBox','0 0 '+Math.round(geo.W*100)/100+' '
      +Math.round(geo.H*100)/100);
    p.setAttribute('stroke-linejoin',SHP_LINES[shp]?'round':'miter');
    p.setAttribute('stroke-miterlimit','8');
    if(SHP_LINES[shp]) p.setAttribute('stroke-linecap','round');
    var op=(a&&a.bgop!=null&&+a.bgop<1)?Math.max(0,+a.bgop||0):1;
    var fills=geo.paths.filter(function(q){return !/N/.test(q.f);});
    var one=fills.length===1&&!/S/.test(fills[0].f);
    function node(d,fill,line){
      var n=p.cloneNode(false);
      n.setAttribute('d',d);
      n.setAttribute('fill',fill?fillVal:'none');
      if(fill&&op<1) n.setAttribute('fill-opacity',String(op));
      if(!line){n.setAttribute('stroke','none');
        n.removeAttribute('stroke-dasharray');}
      svg.appendChild(n);
      return n;
    }
    if(one){node(fills[0].d,true,true);}
    else if(fillVal!=='none') fills.forEach(function(q){
      var n=node(q.d,true,false);
      var sh=/L/.test(q.f)?[255,0.4]:/l/.test(q.f)?[255,0.2]
        :/D/.test(q.f)?[0,0.4]:/d/.test(q.f)?[0,0.2]:null;
      if(!sh) return;
      /* a lighter or a darker face is the fill mixed with white or black,
         as solid as the fill is; over a gradient, white or black laid on */
      var c=/^url/.test(fillVal)?null:parseColor(fillVal);
      function mix(v){return v+(sh[0]-v)*sh[1];}
      if(c){n.setAttribute('fill',toStr({r:mix(c.r),g:mix(c.g),b:mix(c.b),
        a:c.a}));return;}
      var o=node(q.d,true,false);
      o.setAttribute('fill',sh[0]?'#fff':'#000');
      o.setAttribute('fill-opacity',String(Math.round(sh[1]*op*1000)/1000));
    });
    geo.paths.forEach(function(q){
      if(/S/.test(q.f)||(one&&q===fills[0])) return;
      node(q.d,false,true);
    });
  }
  /* the words' rectangle, as fractions of the box: left, top, right, bottom.
     PowerPoint's for its shapes; the older ones have one that stays inside
     their outline. A mirrored shape's is mirrored with it. */
  var SHP_OLDRECT={triangle:[0.28,0.5,0.72,0.9],diamond:[0.27,0.27,0.73,0.73],
    pentagon:[0.24,0.28,0.76,0.92],hexagon:[0.19,0.1,0.81,0.9],
    star:[0.34,0.38,0.66,0.72],cross:[0.07,0.37,0.93,0.63],
    arrow:[0.06,0.37,0.84,0.63],heart:[0.2,0.36,0.8,0.66],
    cloud:[0.2,0.4,0.8,0.78],bubble:[0.09,0.09,0.91,0.65],
    lightning:[0.38,0.34,0.66,0.66],langle:[0.4,0.06,1,0.94],
    rangle:[0,0.06,0.6,0.94],lbracket:[0.3,0.06,1,0.94],
    rbracket:[0,0.06,0.7,0.94],lbrace:[0.62,0.06,1,0.94],
    rbrace:[0,0.06,0.38,0.94]};
  function shpRect(a){
    var id=a.shape||'rect',r;
    if(shpHas(id)){
      var b=shpBoxOf(a),g=shpGeo(id,a.adj,b.W,b.H);
      r=[g.rect[0]/b.W,g.rect[1]/b.H,g.rect[2]/b.W,g.rect[3]/b.H];
    } else r=SHP_OLDRECT[id]||[0,0,1,1];
    if(a.flipH) r=[1-r[2],r[1],1-r[0],r[3]];
    if(a.flipV) r=[r[0],1-r[3],r[2],1-r[1]];
    return r;
  }
  /* the words' colour when none was chosen: the slide's own ink where it
     reads on the fill, and white or the dark ink where it does not */
  function shpInk(a,s){
    if(!a||a.color) return '';
    if(!a.fill&&!a.grad) return '';
    var c=fpOf(a)?fpFlat(fpOf(a))
      :a.grad?(gradStops(tokenGradient(a.grad,strokeCol(a,s)))[0]||{}).c
      :(tokVal(a.fillc)||shapeFill(strokeCol(a,s),0x2b/255));
    var p=parseColor(tokVal(c));
    if(!p) return '';
    var look=slideLook(s||paintSlide||pres.slides[cur]);
    var on=shpGround(a,s||paintSlide||pres.slides[cur]);
    if(!on) return '';
    var ink=(a.style&&isHeadingStyle(a.style))?look.heading:look.ink;
    if((contrast(ink,on)||0)>=4.5) return '';
    return (contrast('#ffffff',on)||0)>=(contrast('#16222c',on)||0)
      ?'#ffffff':'#16222c';
  }
  /* what those words stand on, for the two checks that judge them: the
     fill as it is drawn over the page, or '' where the page is */
  function shpGround(a,s){
    if(!isShapeText(a)||(!a.fill&&!a.grad)) return '';
    var c=fpOf(a)?fpFlat(fpOf(a))
      :a.grad?(gradStops(tokenGradient(a.grad,strokeCol(a,s)))[0]||{}).c
      :(tokVal(a.fillc)||shapeFill(strokeCol(a,s),0x2b/255));
    var p=parseColor(tokVal(c)); if(!p) return '';
    var k=p.a*((a.bgop!=null&&+a.bgop<1)?+a.bgop:1)*(a.op!=null?+a.op:1);
    var bg=parseColor(tokVal(pageBgOf(s)))||{r:255,g:255,b:255};
    return toHex({r:p.r*k+bg.r*(1-k),g:p.g*k+bg.g*(1-k),b:p.b*k+bg.b*(1-k)});
  }
  /* the box a shape with words is drawn as, over what paintAnnots has made
     of it as a text box: the shape behind, the words in its rectangle */
  function shpTextPaint(layer,s,a,i,el){
    el.classList.add('an-shaped');
    el.classList.remove('an-inset');
    el.style.minHeight='';
    el.style.height=(+a.fh||10)+'%';
    if(a.va==='m'||a.va==='b') el.classList.add('an-va-'+a.va);
    if(!a.color){
      var ink=shpInk(a,s);
      if(ink) el.style.color=ink;
    }
    var col=strokeCol(a,s);
    if(a.shape==='rect'||a.shape==='ellipse'){
      /* the two that are a CSS box on the slide are one here too, so a
         shape does not move under its first word */
      el.classList.add('an-shbox');
      el.style.borderColor=col;
      el.style.borderWidth=(a.bdc==='none'?0:strokePx(a,layer))+'px';
      el.style.borderStyle=dashFor(a)
        ?(lineStyle(a)==='dot'?'dotted':'dashed'):'solid';
      if(fpOf(a)) fpPut(el,fpOf(a),pageScale(layer),a.bgop);
      else el.style.background=cssFill(a,col);
      if(a.shape==='ellipse') el.style.borderRadius='50%';
    } else {
      el.style.borderWidth='0';
      el.insertBefore(drawShapeSvg(a.shape,col,strokePx(a,layer),a,i,layer),
        el.firstChild);
    }
    shpPad(layer,s,a,el);
  }
  function shpPad(layer,s,a,el){
    var pg=pageOf(s),LH=layerH(layer)||600,LW=LH*(pg.mm[0]/(pg.mm[1]||1));
    var W=(+a.w||10)/100*LW,H=(+a.fh||10)/100*LH,r=shpRect(a);
    var ins=(Array.isArray(a.ins)&&a.ins.length===4)?a.ins:SHP_INS;
    var bw=(a.shape==='rect'||a.shape==='ellipse')&&a.bdc!=='none'
      ?strokePx(a,layer):0;
    var pL=r[0]*W+(+ins[0]||0)*LH/100,pT=r[1]*H+(+ins[1]||0)*LH/100,
      pR=(1-r[2])*W+(+ins[2]||0)*LH/100,pB=(1-r[3])*H+(+ins[3]||0)*LH/100;
    el.style.padding=[pT,pR,pB,pL].map(function(v){
      return Math.max(0,v-bw).toFixed(2)+'px';}).join(' ');
  }
  /* drawn again in place, in the middle of a drag: the outline, the words'
     rectangle and the handles follow without the slide being rebuilt */
  function shpLive(layer,s,a,el){
    if(!el||!isShp(a)) return;
    if(isShapeText(a)){el.style.height=(+a.fh||10)+'%';el.style.minHeight='';}
    var old=null;
    [].forEach.call(el.children,function(c){
      if(c.matches('.an-shape-svg')) old=c;});
    if(old&&shpHas(a.shape)){
      var f=old.style.filter;
      var idx=el.getAttribute('data-idx');
      var nu=drawShapeSvg(a.shape,strokeCol(a,s),strokePx(a,layer),a,idx,layer);
      nu.style.filter=f;
      el.replaceChild(nu,old);
    }
    if(isShapeText(a)) shpPad(layer,s,a,el);
    shpHandlesPlace(a,el);
  }
  /* ---- What fits --------------------------------------------------------
     Shrink is how words typed in a shape start: they stay in it. Fixed lets
     them run over, as PowerPoint's does; Grow makes the shape as tall as
     they need. Measured on the words themselves, since a box whose words
     sit in its middle overflows at both ends. */
  function shpFit(layer,a,el){
    var tx=null;
    [].forEach.call(el.children,function(c){
      if(c.classList.contains('an-tx')) tx=c;});
    if(!tx) return;
    el.style.removeProperty('--an-fit');
    var cs=getComputedStyle(el);
    function room(){
      return el.clientHeight-(parseFloat(cs.paddingTop)||0)
        -(parseFloat(cs.paddingBottom)||0);}
    function need(){
      /* the words, not the box they are laid in */
      var last=tx.lastElementChild;
      if(!last) return tx.scrollHeight;
      return Math.max(tx.scrollHeight&&tx.clientHeight<tx.scrollHeight
        ?tx.scrollHeight:0,tx.offsetHeight);
    }
    var r=room(),n=need();
    if(!(n>r+1)) return;
    if(a.fit==='shrink'){
      var lo=FIT_MIN,hi=1,k;
      for(var j=0;j<7;j++){
        k=(lo+hi)/2;
        el.style.setProperty('--an-fit',k.toFixed(3));
        if(need()>room()+0.5) hi=k; else lo=k;
      }
      el.style.setProperty('--an-fit',lo.toFixed(3));
    } else if(a.fit==='grow'){
      var LH=layerH(layer)||600,was=a.fh,s=paintSlide||pres.slides[cur];
      for(var q=0;q<8&&need()>room()+0.5;q++){
        a.fh=Math.round((a.fh+(need()-room())/LH*100+0.05)*100)/100;
        shpLive(layer,s,a,el);
      }
      if(mode!=='edit'||!stage.contains(layer)) a.fh=was;
    }
  }
  /* ---- The handles ------------------------------------------------------
     PowerPoint's yellow ones: one for each value a person can drag. */
  function shpHandles(a,el){
    var d=isShp(a)?shpDef(a.shape):null;
    if(!d||!d.hands.length) return;
    d.hands.forEach(function(h,n){
      var g=document.createElement('span');
      g.className='an-adj';g.dataset.adj=String(n);
      var ptr=/^(wedge|cloudCallout|.*[cC]allout[123]$)/.test(a.shape);
      g.title=ptr?'Drag to aim the speech bubble'
        :'Drag to change the '+(shpHandName(d,h)||'shape');
      el.appendChild(g);
    });
    shpHandlesPlace(a,el);
  }
  function shpHandName(d,h){
    var out='';
    h.m.forEach(function(m){d.nums.forEach(function(q){
      if(q.v===m.v&&!out) out=q.name.toLowerCase();});});
    return out;
  }
  function shpHandlesPlace(a,el){
    var gs=[].filter.call(el.children,function(c){
      return c.classList.contains('an-adj');});
    if(!gs.length) return;
    var geo=shpGeoOf(a.shape,a); if(!geo) return;
    gs.forEach(function(g){
      var p=geo.hands[+g.dataset.adj]; if(!p) return;
      var x=p[0]/geo.W,y=p[1]/geo.H;
      if(a.flipH) x=1-x;
      if(a.flipV) y=1-y;
      g.style.left=(x*100).toFixed(2)+'%';g.style.top=(y*100).toFixed(2)+'%';
    });
  }
  function shpStartAdj(layer,s,i,hi,ev0){
    ev0.preventDefault();ev0.stopPropagation();
    var a=annotByIdx(s,i);
    if(!isShp(a)||lockedAll(a)) return;
    var el=layer.querySelector('.an-item[data-idx="'+i+'"]'); if(!el) return;
    var lr=layer.getBoundingClientRect(),er=el.getBoundingClientRect();
    var bw=(+a.w||10)/100*lr.width,
      bh=(isShapeText(a)?+a.fh:+a.h||10)/100*lr.height;
    var cx=er.left+er.width/2,cy=er.top+er.height/2;
    /* the box's middle, whatever is drawn outside it (a callout's pointer
       is not in its box, and a turned box's outline is another shape) */
    var t=(turnOf(a)||0)*Math.PI/180,co=Math.cos(-t),si=Math.sin(-t);
    function local(ev){
      var dx=ev.clientX-cx,dy=ev.clientY-cy;
      var x=dx*co-dy*si+bw/2,y=dx*si+dy*co+bh/2;
      if(a.flipH) x=bw-x;
      if(a.flipV) y=bh-y;
      return [x/bw,y/bh];
    }
    var geo0=shpGeoOf(a.shape,a),p0=geo0.hands[hi],g0=local(ev0);
    var off=[p0[0]/geo0.W-g0[0],p0[1]/geo0.H-g0[1]];
    var was=JSON.stringify(a.adj||null),moved=false,was0=deep(a);
    function mm(ev){
      var q=local(ev),b=shpBoxOf(a);
      var n=shpAdjNorm(a.shape,shpDrag(a.shape,a.adj,b.W,b.H,hi,
        (q[0]+off[0])*b.W,(q[1]+off[1])*b.H));
      if(n) a.adj=n; else delete a.adj;
      moved=true;
      shpLive(layer,s,a,el);
      shpAdjSync(a);
    }
    function mu(){
      if(!moved||JSON.stringify(a.adj||null)===was) return;
      markDirty();
      renderAnnots(layer,s);selectAnnot(layer,i);
    }
    dragHold(mm,mu,function(){
      if(!moved) return;
      dragPut(a,was0);dragUndone(layer,s);shpAdjSync(a);});
  }
  /* ---- The numbers, on the Object tab ----
     Corners: the corner radius of a shape that has one, beside the fill and
     the outline, and of a rectangle, which becomes a rounded one when a
     number is typed. Adjust: every value the shape has, by name. */
  /* what Corners is about: the first of these a shape has */
  var SHP_CORNERN={'Corner radius':1,'Corner':1,'Top corners':1,
    'Rounded corner':1,'Top left corner':1};
  function shpCornerNum(a){
    var d=isShp(a)?shpDef(a.shape):null,out=null;
    if(d) d.nums.forEach(function(q){
      if(!out&&SHP_CORNERN[q.name]) out=q;});
    return out;
  }
  function shpIsRect(a){return isShp(a)&&(!a.shape||a.shape==='rect');}
  function shpNumShow(q,v){
    return Math.round(q.deg?v/6000:v/100)/10;
  }
  function shpNumSet(a,q,n){
    var b=shpBoxOf(a),lim=shpLimits(a.shape,a.adj,b.W,b.H,q.v);
    var v=Math.round(n*(q.deg?60000:1000));
    v=Math.max(lim[0],Math.min(lim[1],v));
    var adj={};
    Object.keys(a.adj||{}).forEach(function(k){adj[k]=a.adj[k];});
    adj[q.v]=v;
    var nn=shpAdjNorm(a.shape,adj);
    if(nn) a.adj=nn; else delete a.adj;
  }
  function shpAdjVal(a,q){
    var v=a.adj&&a.adj[q.v];
    return (typeof v==='number')?v:q.d;
  }
  /* shown for the selection, with its values (showFmt) */
  function shpAdjShow(a,show,isNum){
    var d=(isNum&&isShp(a))?shpDef(a.shape):null;
    var cor=isNum&&(shpIsRect(a)||!!shpCornerNum(a));
    show('#fmt-radcell',!!cor);
    show('#fmt-adjwrap',!!(d&&d.nums.length));
    show('#fmt-adj',!!(d&&d.nums.length));
    if(cor||d) shpAdjSync(a);
  }
  function shpAdjSync(a){
    var inp=$('#fmt-rad');
    if(inp&&document.activeElement!==inp){
      var q=shpCornerNum(a);
      var v=q?String(shpNumShow(q,shpAdjVal(a,q))):'';
      if(inp.value!==v) inp.value=v;
      inp.placeholder=shpIsRect(a)?'theme':'';
    }
    var m=$('#fmt-adj-menu');
    if(m&&!m.hidden) $$('input[data-adj]',m).forEach(function(n){
      if(document.activeElement===n) return;
      var d=shpDef(a.shape),qq=null;
      if(d) d.nums.forEach(function(x){if(x.v===n.dataset.adj) qq=x;});
      if(qq) n.value=String(shpNumShow(qq,shpAdjVal(a,qq)));
    });
  }
  function shpAdjBoot(){
    var inp=$('#fmt-rad');
    if(inp){
      inp.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'){e.preventDefault();inp.blur();}
        if(e.key==='Escape'){e.preventDefault();inp.value='';inp.blur();}
      });
      /* emptied, or left with Escape, it says the corner there is */
      inp.addEventListener('blur',function(){
        var a=annotByIdx(pres.slides[cur],selAnnot);
        if(a&&isShp(a)) shpAdjSync(a);
      });
      inp.addEventListener('change',function(){
        var n=parseFloat(inp.value);
        if(!isFinite(n)) return;
        fmtApply(function(a){
          if(shpIsRect(a)){
            /* (0 makes them square: a rectangle has the theme's) */
            if(n<0) return;
            a.shape='roundRect';delete a.adj;
          }
          var q=shpCornerNum(a);
          if(q) shpNumSet(a,q,n);
        });
      });
    }
    var w=wireMenuToggle('fmt-adjwrap','fmt-adj','fmt-adj-menu');
    if(!w) return;
    w.btn.addEventListener('click',function(){
      var a=annotByIdx(pres.slides[cur],selAnnot),d=a&&shpDef(a.shape);
      w.menu.innerHTML='';
      if(!d) return;
      menuHead(w.menu,d.name);
      d.nums.forEach(function(q){
        var row=document.createElement('div');row.className='adj-row';
        var n=optNum(row,q.name,q.deg?'°':'%',shpNumShow(q,shpAdjVal(a,q)),
          -1000,3600,'any','',function(v){
            fmtApply(function(x){
              var dx=isShp(x)?shpDef(x.shape):null;
              if(!dx) return;
              dx.nums.forEach(function(p){
                if(p.name===q.name) shpNumSet(x,p,v);});
            });
            shpAdjSync(annotByIdx(pres.slides[cur],selAnnot));
          });
        n.dataset.adj=q.v;
        w.menu.appendChild(row);
      });
      var b=document.createElement('button');
      b.type='button';b.className='dbtn adj-reset';
      b.innerHTML=bic('reset')+' Reset shape';
      b.title='Put every handle back where it started';
      b.addEventListener('click',function(e){
        e.stopPropagation();
        fmtApply(function(x){if(isShp(x)) delete x.adj;});
        overlayHide(w.menu);
      });
      w.menu.appendChild(b);
    },true);
  }
  /* ---- Another shape ----------------------------------------------------
     The same gallery from the Object tab: every shape drawn, in its groups,
     and a box to find one by its name or by the words for it. Built when it
     is first opened. */
  function shpNameOf(id){
    var n='';
    if(id==='langle') return 'Angle ‹';
    if(id==='rangle') return 'Angle ›';
    if(id==='exclaim') return 'Exclamation mark';
    if(id==='question') return 'Question mark';
    if(id==='free') return 'Freeform';
    n=shpName(id);
    var ic=!n&&typeof lineIcon==='function'&&lineIcon(id);
    if(ic) return ic[1];
    if(!n) SHAPE_LIST.forEach(function(p){if(p[0]===id) n=p[1];});
    return n||'Shape';
  }
  var SHP_FINDMORE={langle:'angle chevron bracket less than',
    rangle:'angle chevron bracket greater than',
    exclaim:'exclamation warning alert letter',question:'question help letter'};
  function shpFindWords(id){
    var d=shpDef(id);
    return shpNameOf(id)+' '+(d?d.find:SHP_FINDMORE[id]||'');
  }
  function shpGroupOf(id){
    var d=shpDef(id);
    return d?d.group:'brk';
  }
  /* put a shape on what is selected: a shape, one with words, a text box */
  function shpPick(a,id){
    if(a.k==='rect'){
      if(id==='rect') delete a.shape; else a.shape=id;
      delete a.adj;
    } else if(isShapeText(a)){
      a.shape=id;delete a.adj;
    }
  }
  function shpGalleryFill(menu,btn){
    if(menu._filled) return;
    menu._filled=1;
    var f=document.createElement('input');
    f.type='search';f.className='strip-find shp-find';
    f.placeholder='Find a shape';
    f.setAttribute('aria-label','Find a shape by name');
    menu.appendChild(f);
    var none=document.createElement('div');
    none.className='strip-find-none';none.hidden=true;menu.appendChild(none);
    var heads=[];
    SHP_GROUPS.forEach(function(g){
      var h=menuHead(menu,g[1]),row=menuRow(menu,'shp-row'),opts=[];
      shpIds().forEach(function(id){
        if(shpGroupOf(id)!==g[0]) return;
        /* (an option shuts the menu it was made in, so it is made in the
           menu and moved to its row) */
        var o=drawnOpt(menu,btn,shpNameOf(id),shapeIcon(id),'sp:'+id,
          function(){fmtApply(function(a){shpPick(a,id);});});
        o.dataset.find=shpFindWords(id).toLowerCase();
        row.appendChild(o);opts.push(o);
      });
      heads.push([h,row,opts]);
    });
    function apply(){
      var q=f.value.trim().toLowerCase(),n=0;
      heads.forEach(function(x){
        var k=0;
        x[2].forEach(function(o){
          var hit=!q||q.split(/\s+/).every(function(w){
            return o.dataset.find.indexOf(w)>=0;});
          o.hidden=!hit;if(hit){k++;n++;}
        });
        x[0].hidden=!k;x[1].hidden=!k;
      });
      none.hidden=n>0;
      none.textContent='No shape called “'+q+'”';
    }
    f.addEventListener('input',apply);
    f.addEventListener('click',function(e){e.stopPropagation();});
    f.addEventListener('keydown',function(e){
      if(e.key==='Escape') return;
      keysHeld(e);
      if(e.key!=='Enter') return;
      var first=null;
      heads.forEach(function(x){x[2].forEach(function(o){
        if(!first&&!o.hidden) first=o;});});
      if(first){e.preventDefault();first.click();}
    });
    if(window.MutationObserver) new MutationObserver(function(){
      if(menu.hidden&&f.value){f.value='';apply();}
    }).observe(menu,{attributes:true,attributeFilter:['hidden']});
  }
  /* ---- To PowerPoint ----
     The same preset with the same values. Each older shape is drawn
     somewhere inside its box, so it goes out as the nearest preset, on the
     part of the box it occupies (left, top, right, bottom), with the values
     that make the preset match that drawing (adj2 of an arrow is a share of
     the shorter side, so it is worked out for the box). */
  var SHP_OLDX={triangle:[0.05,0.06,0.95,0.92],diamond:[0.04,0.04,0.96,0.96],
    pentagon:[0.05,0.05,0.95,0.93],hexagon:[0.03,0.06,0.97,0.94],
    star:[0.03,0.03,0.97,0.95],cross:[0.05,0.05,0.95,0.95],
    arrow:[0.05,0.18,0.96,0.82],heart:[0.09,0.28,0.91,0.9],
    cloud:[0.08,0.2,0.94,0.82],bubble:[0.08,0.08,0.92,0.66],
    lightning:[0.2,0.04,0.82,0.96]};
  function shpPptx(a,box,s){
    var id=a.shape||'rect',pg=pageOf(s);
    if(shpHas(id)&&id!=='rect'&&id!=='ellipse')
      return {prst:shpPrst(id),adj:shpAdjAll(id,a.adj),box:box,
        join:SHP_LINES[id]?'round':''};
    if(SHAPE_GLYPH[id]){
      /* a letter is a letter there too, and its words can be changed */
      var side=Math.min(box.w/100*pg.mm[0],box.h/100*pg.mm[1]);
      return {text:{t:'text',x:box.x,y:box.y,w:box.w,h:box.h,rot:a.rot,
        op:a.op,name:a.name||'',text:SHAPE_GLYPH[id],b:1,align:'center',
        va:'m',fit:'fixed',color:strokeCol(a,s),
        sizePct:side/pg.mm[1]*104,font:fontPpt('sans')}};
    }
    var r=SHP_OLDX[id]; if(!r) return null;
    var nb={w:box.w*(r[2]-r[0]),h:box.h*(r[3]-r[1])};
    /* where its middle is, from the box's: mirrored and turned with it */
    var dx=((r[0]+r[2])/2-0.5)*box.w/100*pg.mm[0]*(a.flipH?-1:1),
      dy=((r[1]+r[3])/2-0.5)*box.h/100*pg.mm[1]*(a.flipV?-1:1),
      t=(+a.rot||0)*Math.PI/180;
    var mx=(dx*Math.cos(t)-dy*Math.sin(t))/pg.mm[0]*100,
      my=(dx*Math.sin(t)+dy*Math.cos(t))/pg.mm[1]*100;
    nb.x=box.x+box.w/2+mx-nb.w/2;nb.y=box.y+box.h/2+my-nb.h/2;
    var W=nb.w/100*pg.mm[0],H=nb.h/100*pg.mm[1],ss=Math.min(W,H)||1;
    var adj=id==='arrow'?{adj1:43750,adj2:Math.round(0.3956*W/ss*100000)}
      :id==='cross'?{adj:35556}
      :id==='hexagon'?{adj:Math.round(0.255*W/ss*100000)}
      :id==='bubble'?{adj1:-30952,adj2:91379}:null;
    return {prst:shpPrst(shpNow(id)),adj:shpAdjAll(shpNow(id),adj),box:nb,
      join:'round'};
  }
  /* every value of a shape that has changed any: PowerPoint takes a list
     with one of them missing as a damaged file (found over COM) */
  function shpAdjAll(id,adj){
    var n=shpAdjNorm(id,adj),out={};
    if(!n) return null;
    shpDef(id).av.forEach(function(p){
      out[p[0]]=(p[0] in n)?n[p[0]]:p[1];});
    return out;
  }
  function shpPptxWords(ti,a,s,box){
    var g=shpPptx(a,box,s)||{prst:shpPrst(shpNow(a.shape)),
      adj:shpAdjAll(shpNow(a.shape),a.adj),join:'round'};
    /* (the words of an older shape are in the whole box's rectangle) */
    ti.geom=g.prst;ti.adj=g.adj;ti.join=g.join;
    /* a merged shape (35b) has no preset: it goes as its own outline */
    if(a.shape==='free'){ti.geom='rect';ti.adj=null;ti.rings=a.rings;}
    var col=strokeCol(a,s);
    ti.grad=tokenGradient(a.grad,col);
    ti.fill=ti.grad?'':a.fill?(fpOf(a)?fpFlat(fpOf(a))
      :tokVal(a.fillc)||shapeFill(col,0x2b/255)):'';
    ti.bgop=a.bgop;
    ti.line=a.bdc==='none'?null:{color:col,swPct:swOf(a)/SW_REF_H*100,
      dash:LINE_PPT[lineStyle(a)]};
    ti.ins=(Array.isArray(a.ins)&&a.ins.length===4)?a.ins:SHP_INS;
    ti.flipH=a.flipH;ti.flipV=a.flipV;ti.nowrap=a.nowrap;
    ti.bgc='';ti.bdc='';
    ti.va=(a.va==='m'||a.va==='b')?a.va:'';
    ti.fit=a.fit==='shrink'?'shrink':a.fit==='grow'?'grow':'fixed';
    if(!a.color){var ink=shpInk(a,s);if(ink) ti.color=ink;}
  }
  /* ...and back: what the reader found, as the editor keeps it */
  function shpFromPptx(a,it){
    if(!it.shape||!(it.h>0)) return;
    a.shape=shpHas(it.shape)?it.shape:'rect';
    a.fh=Math.round(it.h*100)/100;delete a.h;
    a.bg=0;delete a.bgc;
    if(it.anchor==='ctr') a.va='m';
    else if(it.anchor==='b') a.va='b';
    else delete a.va;
    if(it.fit==='shrink'||it.fit==='grow') a.fit=it.fit; else delete a.fit;
    var ifp=fpNorm(it.fp);
    if(it.grad){a.fill=1;a.grad=it.grad;}
    else if(ifp){a.fill=1;a.fp=ifp;}
    else if(it.fill){a.fill=1;a.fillc=it.fill;}
    if(it.bgop!=null&&it.bgop<1) a.bgop=it.bgop;
    if(it.line){
      a.bdc=it.line.color||'#000000';a.bw=pptSw(it.line.swPct);
      var st=PPT_DASH[it.line.dash];
      if(st&&st!=='solid') a.bds=st;
    } else a.bdc='none';
    var adj=shpAdjNorm(a.shape,it.adj);
    if(adj) a.adj=adj;
    if(it.flipH) a.flipH=1;
    if(it.flipV) a.flipV=1;
  }
  /* ---- One look, two kinds ----
     A shape and a shape with words keep their outline under different keys,
     so whatever copies a look between them (Paint style, Match, a link, a
     set of clones) is handed the source as the target would keep it. What
     only one of the two has belongs to the target. */
  var SHP_SAME=['fill','fillc','grad','fp','blend','bgop','op','shadow','rot','w','flipH',
    'flipV'];
  function shpAs(from,to){
    if(!from||!to||from===to) return from;
    if(to.k==='text'&&!isShapeText(to)&&isShapeText(from)){
      /* ...and a plain box takes a shape's as its ground and its edge */
      var v=deep(from);
      ['fill','fillc','grad','bds'].forEach(function(k){delete v[k];});
      if(from.fill&&(from.fillc||from.fp)){
        v.bg=1;
        if(from.fillc) v.bgc=from.fillc; else delete v.bgc;
      }
      else {v.bg=0;delete v.bgc;delete v.fp;}
      return v;
    }
    if(!isShp(to)) return from;
    if(isShapeText(to)&&from.k==='rect'){
      var t=deep(to);
      SHP_SAME.concat(['x','y','anch']).forEach(function(k){
        if(from[k]===undefined) delete t[k]; else t[k]=deep(from[k]);});
      t.fh=from.h;t.h=from.h;
      if(from.color) t.bdc=from.color; else delete t.bdc;
      t.bw=swOf(from);
      var ls=lineStyle(from);
      if(ls!=='solid') t.bds=ls; else delete t.bds;
      return t;
    }
    if(to.k==='rect'&&isShapeText(from)){
      var r=deep(to);
      SHP_SAME.concat(['x','y','anch']).forEach(function(k){
        if(from[k]===undefined) delete r[k]; else r[k]=deep(from[k]);});
      r.h=from.fh;
      if(from.bdc) r.color=from.bdc; else delete r.color;
      r.sw=swOf(from);
      if(from.bds) r.style=from.bds; else delete r.style;
      return r;
    }
    if(isShapeText(to)&&from.k==='text'){
      /* a plain box's ground and edge are a shape's fill and outline */
      var q=deep(from);
      if(!isShapeText(from)){
        delete q.fill;delete q.fillc;delete q.grad;
        if(from.bg!==0&&from.bgc){q.fill=1;q.fillc=from.bgc;}
        if(from.bg!==0&&from.fp) q.fill=1; else delete q.fp;
        if(!from.bdc) q.bdc='none';
        q.bg=0;delete q.bgc;
        q.fh=from.fh||to.fh;
      }
      return q;
    }
    return from;
  }
  /* the fields a look is copied in, as the target keeps them */
  function shpWant(to,want,src){
    if(!isShp(to)) return want;
    var w={};
    Object.keys(want).forEach(function(k){w[k]=want[k];});
    if(isShapeText(to)){
      if(src&&src.k==='rect'){
        if(w.color) w.bdc=1;
        if(w.sw) w.bw=1;
        if(w.style) w.bds=1;
        delete w.color;delete w.style;
      }
    } else {
      if(w.bdc) w.color=1;
      if(w.bw) w.sw=1;
      if(w.bds) w.style=1;
    }
    return w;
  }
  /* a link of content, or an exact clone: the target becomes what the
     source is, words or none, keeping what is its own */
  function shpKind(to,from){
    if(isShapeText(from)&&to.k==='rect'&&shpTakesWords(to)) shpWords(to);
    else if(from.k==='rect'&&isShapeText(to)) shpBare(to);
  }
