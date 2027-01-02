/* 20d-highlights.js: the styles a highlight on words can have.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Highlight styles ----
     A highlight is a span marked data-hl, its colour behind it. One with a
     style of its own says so beside that, on data-hs, as JSON of what is
     not as it comes (HLS_KINDS):

       k  what is drawn: '' a marker's band; 'pen' and 'brush', the same
          with a hand's edges; 'fade', one that runs out to the right;
          'box', a line round the words; 'hatch', slanting lines; 'dbl',
          'wave', 'dash' and 'dot', lines under them
       c  its colour, or a deck colour's name, which the span's own style
          has as it was then, for a build that knows no styles
       o  how strong, 0 to 1; nothing said is all it can be that the
          words can be read on (hlsSeen)
       i  the colour of the words on it: 'own' for the one they have, and
          nothing said where that can be read on it (hlsSeen)
       t  how thick, and y, where its middle is: per cent of the letters'
          height, from their top
       r  how far it reaches past the words, em of them
       n  how round its corners are, per cent
       s  how far its ends lean, degrees
       w  how thick the line of a box or of the hatching is, per cent of
          the letters' height
       g  the gap between two lines or two hatches, or the length of one
          wave or dash, em

     It is all CSS on the span: a band is a border image, cut in three so
     that its ends keep their shape and only the middle stretches, and the
     lines are a tile repeated behind the words. So it follows them as they
     are typed, goes on with them onto the next line, and is the same in a
     show, a PDF and a picture of the slide. hlsInk draws one; the SVG
     export (60c) uses it at the size each line really is. */
  var HLS_H=1.2;           /* the letters' height: most faces' box, em */
  var HLS_KINDS={
    '':{t:100,y:50,r:0,n:0,s:0},
    pen:{t:86,y:55,r:0.12},
    brush:{t:94,y:54,r:0.2},
    fade:{t:100,y:50,r:0.06,n:0,s:0},
    box:{t:100,y:50,r:0.12,n:40,s:0,w:5},
    hatch:{t:100,y:50,r:0.04,w:4,g:0.2},
    dbl:{t:5,y:101,r:0,g:0.1},
    wave:{t:6,y:102,r:0,g:0.38},
    dash:{t:8,y:101,r:0,g:0.34},
    dot:{t:10,y:102,r:0,g:0.24}};
  var HLS_LIM={t:[1,160,0],y:[-40,140,0],r:[0,1.5,2],n:[0,100,0],s:[-45,45,0],
    w:[1,30,1],g:[0.05,2,2]};
  /* what is drawn as a tile repeated, not a band */
  function hlsTiled(k){return /^(hatch|wave|dash|dot)$/.test(k||'');}
  /* a line, not something behind the words: too faint in a marker's pale
     colour, and a build that knows no styles draws it paler */
  function hlsThin(f){
    return /^(dbl|wave|dash|dot|box|hatch)$/.test(f.k||'')
      ||(!f.k&&f.t!=null&&f.t<=25);
  }
  /* a style made safe: {k, c, ...} of what is not as it comes, or null */
  function hlsOf(v){
    if(typeof v==='string'){
      if(!v) return null;
      try{v=JSON.parse(v);}catch(e){return null;}
    }
    if(!v||typeof v!=='object') return null;
    var o={},d=Object.prototype.hasOwnProperty.call(HLS_KINDS,v.k||'')
      ?HLS_KINDS[v.k||'']:null,c=typeof v.c==='string'?v.c.trim():'';
    if(!d) return null;
    if(v.k) o.k=v.k;
    if(TFX_COL.test(c)) o.c=c;
    var a=tfxNum(v.o,0.05,1,2);
    if(a!==null) o.o=a;
    var i=typeof v.i==='string'?v.i.trim():'';
    if(i==='own'||TFX_COL.test(i)) o.i=i;
    Object.keys(d).forEach(function(q){
      var l=HLS_LIM[q],n=tfxNum(v[q],l[0],l[1],l[2]);
      if(n!==null&&n!==d[q]) o[q]=n;});
    return o;
  }
  /* ...as it is kept: '' for a plain marker in a colour of its own, which
     the span's own style says */
  function hlsAttr(v){
    var f=hlsOf(v);
    return f&&f.c&&(Object.keys(f).length>1||tokRef(f.c))?JSON.stringify(f):'';
  }
  /* ...with everything said */
  function hlsAll(f){
    var o={o:1},d=HLS_KINDS[f.k||''],q;
    for(q in d) o[q]=d[q];
    for(q in f) o[q]=f[q];
    return o;
  }
  /* the highlight an element says, or null */
  function hlsGet(el){
    if(el.getAttribute('data-hl')!=='1') return null;
    var f=hlsOf(el.getAttribute('data-hs')),
      bg=el.style?el.style.backgroundColor:'';
    if(f&&f.c) return f;
    return bg&&!/transparent|rgba\(0, 0, 0, 0\)/.test(bg)?{c:bg}:null;
  }
  function hlsAbove(n,root){
    for(n=n.parentNode;n&&n!==root;n=n.parentNode)
      if(n.nodeType===1&&n.getAttribute('data-hl')==='1') return hlsGet(n);
    return null;
  }
  /* the colour behind the words where there are no styles: an older build,
     a file of another program's */
  function hlsBack(f){
    var a=(f.o==null?1:f.o)*(hlsThin(f)?0.35:1),
      p=parseColor(tokVal(f.c));
    if(!p) return '';
    a=Math.round(p.a*a*100)/100;
    return a<1?'rgba('+p.r+', '+p.g+', '+p.b+', '+a+')'
      :'rgb('+p.r+', '+p.g+', '+p.b+')';
  }
  function hlsPut(el,f){
    var at=hlsAttr(f);
    el.setAttribute('data-hl','1');
    el.style.backgroundColor=hlsBack(f);
    if(at) el.setAttribute('data-hs',at); else el.removeAttribute('data-hs');
  }
  /* ---- Words that can be read on it ----
     White words on a pale marker cannot, so a highlight that would hide its
     words says what colour they are on it: the dark or the white of these
     two, whichever is the clearer. Taken off, it leaves them as they were.
     Behind part of them only, it is let through instead, as they stand on
     the page too. */
  var HLS_DARK='#16222c',HLS_WHITE='#ffffff';
  /* `g`: {ink: the words' own colour, page: what they stand on} */
  function hlsOver(f,g){
    var c=hlsInkCol(f),p=parseColor(c.c),
      b=parseColor(tokVal(g.page))||{r:255,g:255,b:255},k=c.a;
    return toHex({r:p.r*k+b.r*(1-k),g:p.g*k+b.g*(1-k),b:p.b*k+b.b*(1-k)});
  }
  function hlsReads(f,g){return (contrast(g.ink,hlsOver(f,g))||21)>=3;}
  /* whether the words are all on it, not their lower half or their
     beginning only */
  function hlsWhole(f){
    var z=hlsSpan(hlsAll(f));
    return f.k!=='fade'&&z.top<=0.25&&z.bot>=HLS_H-0.25;
  }
  function hlsSeen(f,g){
    var o={},q;
    for(q in f) if(q!=='i'||(f.i!==HLS_DARK&&f.i!==HLS_WHITE)) o[q]=f[q];
    if(!g||o.i||!o.c||hlsThin(o)||hlsReads(o,g)) return o;
    if(!hlsWhole(o)){
      if(o.o==null) [0.8,0.6,0.45,0.3].some(function(v){
        o.o=v;return hlsReads(o,g);});
      return o;
    }
    var on=hlsOver(o,g);
    o.i=contrast(HLS_WHITE,on)>=contrast(HLS_DARK,on)?HLS_WHITE:HLS_DARK;
    return o;
  }
  /* ...for words in an editor, and for a box of slide `s` */
  function hlsEyes(el){
    for(var n=el,bg='';n&&n.nodeType===1;n=n.parentNode){
      bg=getComputedStyle(n).backgroundColor;
      if(!/transparent|^rgba\(.*, 0\)$/.test(bg)) break;
    }
    return {ink:getComputedStyle(el).color,page:bg};
  }
  function hlsGround(a,s){
    var look=slideLook(s);
    return {ink:tokVal(a.color)||(isShapeText(a)&&shpInk(a,s))
        ||(a.style&&isHeadingStyle(a.style)?look.heading:look.ink),
      page:shpGround(a,s)||(a.bg!==0&&tokVal(a.bgc))||look.page};
  }
  /* ---- Drawing one ---- */
  function hlsN(v){return String(Math.round(v*1000)/1000);}
  /* a closed path through `pts`, each corner rounded by up to `r` */
  function hlsPoly(pts,r){
    var n=pts.length;
    return pts.map(function(v,i){
      function to(q){
        var x=q[0]-v[0],y=q[1]-v[1],L=Math.hypot(x,y)||1,k=Math.min(r,L/2)/L;
        return [v[0]+x*k,v[1]+y*k];
      }
      function pt(q){return hlsN(q[0])+' '+hlsN(q[1]);}
      function near(q){return [q[0]+(v[0]-q[0])*0.5523,q[1]+(v[1]-q[1])*0.5523];}
      if(!(r>0)) return (i?'L':'M')+pt(v);
      var a=to(pts[(i+n-1)%n]),b=to(pts[(i+1)%n]);
      return (i?'L':'M')+pt(a)+'C'+pt(near(a))+' '+pt(near(b))+' '+pt(b);
    }).join('')+'Z';
  }
  /* how high it goes and how low, em from the top of the letters' box */
  function hlsSpan(a){
    var y=a.y/100*HLS_H,t=a.t/100*HLS_H,h=t/2;
    if(a.k==='dbl') h=a.g/2+t;
    if(a.k==='wave') h=hlsWaveH(a)+t/2;
    return {y:y,t:t,top:y-h,bot:y+h};
  }
  function hlsWaveH(a){return Math.min(0.14,a.g*0.17);}
  /* PURE. One line's piece as SVG, in em of the words: x from 0 to `w`, the
     piece's width with what reaches past the words, y from the top of the
     letters' box. `a`: hlsAll's; `col`: {c: '#rrggbb', a: how solid};
     `cut`: [left, right], the sides on which it goes on into the next
     piece and has no end. `tile`: one tile of it, for CSS to repeat. */
  function hlsInk(a,w,col,cut,tile){
    var z=hlsSpan(a),t=z.t,top=z.top,bot=z.bot,k=a.k||'';
    var fill=' fill="'+col.c+'"'+(col.a<1?' fill-opacity="'+hlsN(col.a)+'"':''),
      line=function(s){return ' fill="none" stroke="'+col.c+'" stroke-width="'
        +hlsN(s)+'"'+(col.a<1?' stroke-opacity="'+hlsN(col.a)+'"':'');};
    /* (past the picture's own edge: nothing of the end shows) */
    var x0=cut&&cut[0]?-2:0,x1=w+(cut&&cut[1]?2:0);
    function band(u,v,q,more){
      var dx=more?0:(v-u)*Math.tan((a.s||0)*Math.PI/180);
      var l=Math.max(0,dx),r=Math.max(0,-dx);
      return hlsPoly([[x0+l,u],[x1-r,u],[x1-l,v],[x0+r,v]],q);
    }
    /* em along it: from the left end, or back from the right one */
    function X(v){return hlsN(v<0?x1+v:x0+v);}
    function Y(v){return hlsN(top+v*t);}
    if(k==='pen'){
      return '<path'+fill+' d="M'+X(0.04)+' '+Y(0.17)
        +'C'+X(0.1)+' '+Y(0.03)+' '+X(0.28)+' '+Y(0.06)+' '+X(0.5)+' '+Y(0.06)
        +'S'+X(-0.62)+' '+Y(0)+' '+X(-0.42)+' '+Y(0.01)
        +'S'+X(-0.04)+' '+Y(-0.02)+' '+X(-0.03)+' '+Y(0.2)
        +'S'+X(-0.07)+' '+Y(0.52)+' '+X(-0.01)+' '+Y(0.72)
        +'S'+X(-0.12)+' '+Y(0.96)+' '+X(-0.34)+' '+Y(0.93)
        +'S'+X(0.72)+' '+Y(1)+' '+X(0.56)+' '+Y(0.97)
        +'S'+X(0.14)+' '+Y(1.03)+' '+X(0.06)+' '+Y(0.89)
        +'S'+X(0.07)+' '+Y(0.56)+' '+X(0.02)+' '+Y(0.44)
        +'S'+X(0)+' '+Y(0.26)+' '+X(0.04)+' '+Y(0.17)+'Z"/>'
        /* where the ink went on twice */
        +'<path fill="#000" fill-opacity="'+hlsN(0.05*col.a)+'" d="M'
        +X(0.05)+' '+Y(0.62)+'C'+X(0.3)+' '+Y(0.57)+' '+X(-0.5)+' '+Y(0.66)
        +' '+X(-0.04)+' '+Y(0.6)+'S'+X(-0.01)+' '+Y(0.8)+' '+X(-0.1)+' '+Y(0.9)
        +'S'+X(0.6)+' '+Y(0.97)+' '+X(0.1)+' '+Y(0.95)
        +'S'+X(0.02)+' '+Y(0.66)+' '+X(0.05)+' '+Y(0.62)+'Z"/>';
    }
    if(k==='brush'){
      /* bristles: how far short of each end every one of them is */
      var L=[0.2,0.07,0.13,0.02,0.05,0,0.1,0.04,0.17],
        R=[0.46,0.16,0.3,0.05,0.13,0,0.22,0.08,0.38],N=L.length,i,d;
      d='M'+X(L[0]+0.03)+' '+Y(0)+'L'+X(-R[0]-0.05)+' '+Y(0.01);
      for(i=0;i<N;i++) d+='Q'+X(-R[i]-0.001)+' '+Y((i+0.1)/N)+' '
        +X(-R[i]-0.01)+' '+Y((i+0.5)/N)+'T'
        +X(-Math.max(R[i],R[Math.min(N-1,i+1)])-0.07)+' '+Y((i+1)/N);
      for(i=N-1;i>=0;i--) d+='L'+X(Math.max(L[i],L[Math.min(N-1,i+1)])+0.04)
        +' '+Y((i+1)/N)+'Q'+X(L[i]+0.001)+' '+Y((i+0.9)/N)+' '
        +X(L[i]+0.01)+' '+Y((i+0.5)/N);
      d+='Z';
      /* ...and the paper showing between them as the paint runs out */
      [[0.12,0.62,2],[0.3,0.86,5],[0.16,0.5,7]].forEach(function(q){
        d+='M'+X(-q[1])+' '+Y(q[2]/N)+'Q'+X(-(q[0]+q[1])/2)+' '
          +Y((q[2]-0.16)/N)+' '+X(-q[0])+' '+Y((q[2]+0.04)/N)+'Q'
          +X(-(q[0]+q[1])/2)+' '+Y((q[2]+0.24)/N)+' '+X(-q[1])+' '+Y(q[2]/N)+'Z';});
      return '<path fill-rule="evenodd"'+fill+' d="'+d+'"/>';
    }
    /* (one that goes on into the next piece runs out there) */
    if(k==='fade'&&!(cut&&cut[1])){
      var id='f'+hlsN(w).replace('.','_')+col.c.slice(1);
      return '<defs><linearGradient id="'+id+'" gradientUnits="userSpaceOnUse" x1="0"'
        +' y1="0" x2="'+hlsN(w)+'" y2="0"><stop offset="0.1" stop-color="'+col.c
        +'" stop-opacity="'+hlsN(col.a)+'"/><stop offset="1" stop-color="'+col.c
        +'" stop-opacity="0"/></linearGradient></defs><path fill="url(#'+id
        +')" d="'+band(top,bot,a.n/100*t/2)+'"/>';
    }
    if(k==='box'){
      var h=a.w/100*HLS_H/2,q=Math.max(0,a.n/100*t/2-h);
      top+=h;bot-=h;x0+=h;x1-=h;
      return '<path'+line(2*h)+' stroke-linejoin="round" d="'+band(top,bot,q)+'"/>';
    }
    if(k==='dbl')
      return '<path'+fill+' d="'+band(top,top+t,t/2,true)
        +band(bot-t,bot,t/2,true)+'"/>';
    if(hlsTiled(k)){
      /* as many whole ones as fit, so none is cut at an end */
      var n=tile?1:Math.max(1,Math.round(w/a.g)),g=tile?w:w/n,p='',j,y=z.y;
      if(k==='dot'){
        for(j=0;j<n;j++) p+='<circle cx="'+hlsN((j+0.5)*g)+'" cy="'+hlsN(y)
          +'" r="'+hlsN(t/2)+'"/>';
        return '<g'+fill+'>'+p+'</g>';
      }
      if(k==='dash'){
        for(j=0;j<n;j++) p+=hlsPoly([[(j+0.18)*g,y-t/2],[(j+0.82)*g,y-t/2],
          [(j+0.82)*g,y+t/2],[(j+0.18)*g,y+t/2]],Math.min(t/2,g*0.3));
        return '<path'+fill+' d="'+p+'"/>';
      }
      if(k==='wave'){
        var m=hlsWaveH(a),e=tile?1:0;
        p='M'+hlsN(-e*g)+' '+hlsN(y);
        for(j=-e;j<n+e;j++) p+='Q'+hlsN((j+0.25)*g)+' '+hlsN(y-2*m)+' '
          +hlsN((j+0.5)*g)+' '+hlsN(y)+'Q'+hlsN((j+0.75)*g)+' '+hlsN(y+2*m)
          +' '+hlsN((j+1)*g)+' '+hlsN(y);
        return '<path'+line(t)+' stroke-linecap="round" d="'+p+'"/>';
      }
      /* hatching: every line whole in a tile, whose edge cuts it; cut here
         where there is none */
      for(j=-Math.ceil(t/g)-1;j<=n+1;j++){
        var ax=j*g,bx=ax+t,u=0,v=1;
        if(!tile){
          u=Math.max(0,-ax/t);v=Math.min(1,(w-ax)/t);
          if(v<=u) continue;
        }
        p+='M'+hlsN(ax+u*t)+' '+hlsN(bot-u*t)+'L'+hlsN(ax+(bx-ax)*v)+' '
          +hlsN(bot-v*t);
      }
      return '<path'+line(a.w/100*HLS_H)+' d="'+p+'"/>';
    }
    return '<path'+fill+' d="'+band(top,bot,a.n/100*t/2)+'"/>';
  }
  /* how much of each end keeps its shape while the middle stretches, em */
  function hlsEnds(a){
    if(a.k==='pen') return 0.5;
    if(a.k==='brush') return 0.9;
    var z=hlsSpan(a);
    return Math.ceil((Math.abs(z.t*Math.tan((a.s||0)*Math.PI/180))
      +(a.k==='dbl'?z.t:(a.n||0)/100*z.t/2)
      +(a.k==='box'?a.w/100*HLS_H:0))*100)/100;
  }
  /* ...and how far above and below the letters' box it is drawn, em */
  function hlsOut(a){
    var z=hlsSpan(a);
    return [Math.max(0,0.02-z.top),Math.max(0,z.bot+0.02-HLS_H)];
  }
  /* one line's piece as SVG where it stands: `b` the words' box there and
     `em` the words' size, in the picture's units (60c). One that goes on
     into the next piece is cut off where that begins. */
  var hlsSeq=0;
  function hlsAt(f,b,em,cut){
    var a=hlsAll(f),o=hlsOut(a),l=cut&&cut[0]?0:a.r,r=cut&&cut[1]?0:a.r,
      sy=(b.h+(o[0]+o[1])*em)/(HLS_H+o[0]+o[1]),w=b.w/em+l+r,
      id=cut&&(cut[0]||cut[1])?'hl'+(++hlsSeq):'';
    return (id?'<clipPath id="'+id+'"><rect x="'+(cut[0]?0:-1)+'" y="-1" width="'
        +hlsN(w+(cut[0]?0:1)+(cut[1]?0:1))+'" height="4"/></clipPath>':'')
      +'<g transform="translate('+hlsN(b.x-l*em)+' '
      +hlsN(b.y+o[0]*(sy-em))+') scale('+hlsN(em)+' '+hlsN(sy)+')"'
      +(id?' clip-path="url(#'+id+')"':'')+'>'
      +hlsInk(a,w,hlsInkCol(f),cut)+'</g>';
  }
  function hlsInkCol(f){
    var p=parseColor(tokVal(f.c))||{r:0,g:0,b:0,a:1};
    return {c:'#'+[p.r,p.g,p.b].map(function(v){
      return ('0'+Math.round(v).toString(16)).slice(-2);}).join(''),
      a:p.a*(f.o==null?1:f.o)};
  }
  /* the CSS of one, as [[property, value], ...]; `cut` as hlsInk's */
  var hlsCssKept=new Map();
  function hlsCss(f,cut){
    var a=hlsAll(f),col=hlsInkCol(f),
      key=JSON.stringify([a,col,cut&&cut[0]?1:0,cut&&cut[1]?1:0]),
      css=hlsCssKept.get(key);
    if(css) return css;
    var ov=hlsOut(a)[0],un=hlsOut(a)[1],H=HLS_H+ov+un;
    function pic(w,tile){
      return 'url("data:image/svg+xml,'+encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="'+hlsN(w*100)
        +'" height="'+hlsN(H*100)+'" viewBox="0 '+hlsN(-ov)+' '+hlsN(w)+' '
        +hlsN(H)+'" preserveAspectRatio="none">'+hlsInk(a,w,col,cut,tile)
        +'</svg>')+'")';
    }
    function em(v){return v?hlsN(v)+'em':'0';}
    var l=cut&&cut[0]?0:a.r,r=cut&&cut[1]?0:a.r;
    if(hlsTiled(a.k)) css=[['backgroundImage',pic(a.g,true)],
      ['backgroundSize',em(a.g)+' 100%'],['backgroundRepeat','round no-repeat'],
      ['padding',[em(ov),em(r),em(un),em(l)].join(' ')],
      ['margin','0 '+em(-r)+' 0 '+em(-l)]];
    else {
      var e=hlsEnds(a);
      css=[['borderImage',pic(2*e+1)+' 0 '+hlsN(e*100)+' fill / 0 '+em(e)
        +' / '+[em(ov),em(r),em(un),em(l)].join(' ')+' stretch']];
    }
    if(hlsCssKept.size>400) hlsCssKept.clear();
    hlsCssKept.set(key,css);
    return css;
  }
  var HLS_PROPS=['borderImage','backgroundImage','backgroundSize',
    'backgroundRepeat','padding','margin'];
  /* (class hl-fx: it is drawn. An undo puts back the element as it stood,
     class and all, so that is what says there is something to take off.) */
  function hlsDraw(el,f,cut){
    var was=el.classList.contains('hl-fx'),ink=f&&f.i&&f.i!=='own'?tokVal(f.i):'';
    if(ink) el.style.setProperty('--hl-ink',ink);
    else el.style.removeProperty('--hl-ink');
    el.classList.toggle('hl-ink',!!ink);
    /* (nothing behind its words, so they keep a gradient of theirs) */
    el.classList.toggle('hl-line',!!f&&!ink&&f.k!=='hatch'&&hlsThin(f));
    var css=f?hlsCss(f,cut):[],by={};
    css.forEach(function(x){by[x[0]]=x[1];});
    HLS_PROPS.forEach(function(p){
      if(by[p]) el.style[p]=by[p];
      else if(was) el.style[p]='';});
    el.classList.toggle('hl-fx',!!f);
    if(!el.getAttribute('class')) el.removeAttribute('class');
    el.__hlsCut=cut||null;
  }
  /* every highlight in `host` drawn in its style. One that the next goes on
     from (the words of a link, or of a comment, have a span of their own)
     has no end there. */
  function hlsRuns(host){
    if(txIsNote(host)) return;   /* as its card shows them */
    var list=[].map.call(host.querySelectorAll('[data-hl="1"]'),function(el){
      var at=el.getAttribute('data-hs');
      return {el:el,f:at?hlsOf(at):null,cut:[0,0]};});
    function drawn(x){return x.el.classList.contains('hl-fx');}
    if(!list.some(function(x){return x.f||drawn(x);})) return;
    list.forEach(function(x,i){
      var n=list[i+1];
      if(!x.f||!n||!n.f||x.el.contains(n.el)
         ||x.el.getAttribute('data-hs')!==n.el.getAttribute('data-hs')
         ||hlsHost(x.el,host)!==hlsHost(n.el,host)) return;
      var r=document.createRange();
      r.setStartAfter(x.el);r.setEndBefore(n.el);
      if(r.toString()===''&&!r.cloneContents().querySelector('br'))
        x.cut[1]=n.cut[0]=1;
    });
    list.forEach(function(x){
      if(x.f&&!x.f.c) x.f.c=x.el.style.backgroundColor;
      if(x.f&&x.f.c) hlsDraw(x.el,x.f,x.cut);
      else if(drawn(x)) hlsDraw(x.el,null);
    });
  }
  /* ---- On paper ----
     A PDF has a repeated tile as a coarse picture, with a trace of its foot
     along its top. So on a page to be printed each line's piece is drawn as
     what it is (hlsAt), all of a box's in one drawing behind its words. */
  function hlsPaper(root){
    $$('.an-text,.an-tbl td,.an-tbl th',root).forEach(function(box){
      var els=$$('.hl-fx',box).filter(function(el){
        var cs=getComputedStyle(el);
        /* (a reflection's are copied from these, olkOnPaper) */
        return cs.backgroundImage!=='none'&&cs.visibility!=='hidden'
          &&!el.closest('.an-refl');});
      if(!els.length) return;
      var turn=box.style.transform,ink='',tx=$('.an-tx',box);
      box.style.transform='none';
      var R=box.getBoundingClientRect(),z=R.width/box.offsetWidth||1,
        bs=getComputedStyle(box);
      els.forEach(function(el){
        var f=hlsOf(el.getAttribute('data-hs')),cs=getComputedStyle(el),
          p=['Left','Top','Right','Bottom'].map(function(k){
            return parseFloat(cs['padding'+k])||0;});
        if(!f) return;
        if(!f.c) f.c=el.style.backgroundColor;
        [].forEach.call(el.getClientRects(),function(r){
          var b={x:(r.left-R.left)/z-parseFloat(bs.borderLeftWidth)+p[0],
            y:(r.top-R.top)/z-parseFloat(bs.borderTopWidth)+p[1],
            w:r.width/z-p[0]-p[2],h:r.height/z-p[1]-p[3]};
          if(b.w>0&&b.h>0)
            ink+=hlsAt(f,b,parseFloat(cs.fontSize),el.__hlsCut);});
        el.style.backgroundImage='none';
      });
      box.style.transform=turn;
      if(!ink) return;
      var svg=document.createElementNS(SVGNS,'svg');
      svg.setAttribute('class','an-hlsvg');
      svg.setAttribute('aria-hidden','true');
      if(tx&&tx.style.opacity) svg.style.opacity=tx.style.opacity;
      svg.innerHTML=ink;
      box.classList.add('has-hlsvg');
      box.appendChild(svg);
    });
  }
  /* ---- In other programs ----
     The nearest PowerPoint and Word have to one, on a page of this colour:
     {hl: the colour behind the words, ul: the kind of line under them, as
     PowerPoint names it, and lc, its colour, st: a line through them, ink:
     the words' colour}. What they have no line for is the colour behind
     them, pale. */
  var HLS_UL={dbl:['dbl','dbl'],wave:['wavy','wavyHeavy'],
    dash:['dash','dashHeavy'],dot:['dotted','dottedHeavy']};
  function hlsPlain(f,page){
    var k=f.k||'',a=hlsAll(f),g={page:page},o={},thin=hlsThin(f);
    if(f.i&&f.i!=='own') o.ink=hlsOver({c:f.i},g);
    if(HLS_UL[k]) o.ul=HLS_UL[k][a.t>7?1:0];
    else if(thin&&!k&&a.y>=85) o.ul=a.t>6?'heavy':'sng';
    else if(thin&&!k&&a.y>=30) o.st=1;
    else o.hl=hlsOver(thin?{c:f.c,o:a.o*0.35}:f,g);
    if(o.ul) o.lc=hlsOver(f,g);
    return o;
  }
  /* whether that is all there is to see of it: a plain band, or a line */
  function hlsSame(f){
    var a=hlsAll(f);
    return !!HLS_UL[f.k||'']||(!f.k&&(hlsThin(f)
      ||(a.t>=90&&a.t<=130&&!a.r&&!a.n&&!a.s)));
  }
  /* ...of an element's highlight, on the slide being written */
  function hlsPlainOf(el){
    var f=hlsGet(el);
    return f?hlsPlain(f,pageBgOf(paintSlide||pres.slides[cur])):{};
  }
  /* ---- Writing one ----
     The words from one character to another have one span round them, the
     outermost there can be, so a bold word in the middle does not end it:
     a tag that is only a look is cut in two where the highlight begins or
     ends. What is a thing of its own (a link, a comment's words, a change)
     is never cut, and the words in it have a span there. */
  function hlsHost(n,root){
    for(var u=n.parentNode;u&&u!==root;u=u.parentNode)
      if(u.nodeType===1&&(/^(P|LI|DIV|UL|OL)$/.test(u.tagName)
         ||u.hasAttribute('data-td')||u.hasAttribute('data-tp'))) return u;
    return root;
  }
  function hlsCuts(n){
    return (/^(B|STRONG|I|EM|U|S|FONT|SUB|SUP|SPAN)$/.test(n.tagName))
      &&[].every.call(n.attributes,function(x){
        return /^(style|class|color|data-(hl|hs|tfx|font|cs))$/.test(x.name);});
  }
  /* the characters s to e of `root`: fn(the highlight there, or null) is
     the one there should be, or null for none. `g`: what its words are
     read by (hlsSeen), or nothing to leave their colour alone. */
  function hlsWrap(root,s,e,fn,g){
    /* words that say it already are left alone: taking a highlight off
       words that have none is no step of the undo */
    function say(f){return f&&f.c?JSON.stringify(f):'';}
    if(hohUnits(root).every(function(u){
      if(u.e<=s||u.s>=e) return true;
      var was=hlsAbove(u.n,root),now=hlsOf(fn(was));
      return say(was)===say(now&&g?hlsSeen(now,g):now);})) return false;
    [e,s].forEach(function(at){
      hohUnits(root).some(function(u){
        if(!u.t||at<=u.s||at>=u.e) return false;
        u.n.splitText(at-u.s);
        return true;});});
    var list=hohUnits(root).map(function(u){
      var f=hlsAbove(u.n,root),on=u.e>s&&u.s<e;
      if(on) f=hlsOf(fn(f));
      if(on&&f&&g) f=hlsSeen(f,g);
      return {n:u.n,h:hlsHost(u.n,root),on:on,f:f};
    });
    var hosts=[];
    function host(h){if(hosts.indexOf(h)<0) hosts.push(h);}
    list.forEach(function(u){if(u.on) host(u.h);});
    /* (a span round more than one of them is taken off all of them) */
    if($$('[data-hl]',root).some(function(x){
      return hosts.some(function(h){return h!==x&&x.contains(h);});}))
      list.forEach(function(u){host(u.h);});
    hosts.forEach(function(h){
      $$('[data-hl]',h).forEach(function(x){
        if(hlsHost(x,root)===h||x.contains(h)) hlsOff(x);});
      var run=[],was='';
      function end(){if(run.length&&was) hlsRound(h,run,JSON.parse(was));run=[];}
      list.forEach(function(u){
        if(u.h!==h) return;
        var key=u.f&&u.f.c?JSON.stringify(u.f):'';
        if(key!==was){end();was=key;}
        run.push(u.n);
      });
      end();
      h.normalize();
    });
    return true;
  }
  /* an element with no highlight; a span that said nothing else goes */
  function hlsOff(x){
    hlsDraw(x,null);
    x.removeAttribute('data-hl');x.removeAttribute('data-hs');
    x.style.backgroundColor='';
    if(!x.getAttribute('style')) x.removeAttribute('style');
    if(x.tagName!=='SPAN'||x.attributes.length||!x.parentNode) return;
    while(x.firstChild) x.parentNode.insertBefore(x.firstChild,x);
    x.parentNode.removeChild(x);
  }
  /* one span round `run`, text that follows on, all of it in `h` */
  function hlsRound(h,run,f){
    if(!run.length) return;
    var T=null;
    run.some(function(n){
      for(var p=n.parentNode;p&&p!==h;p=p.parentNode)
        if(!hlsCuts(p)&&!hohUnits(p).every(function(u){
          return run.indexOf(u.n)>=0;})) T=p;
      return !!T;});
    if(T){
      var i=0,j=run.length;
      while(!T.contains(run[i])) i++;
      while(!T.contains(run[j-1])) j--;
      hlsRound(h,run.slice(0,i),f);
      hlsRound(T,run.slice(i,j),f);
      hlsRound(h,run.slice(j),f);
      return;
    }
    var a=hlsEdge(run[0],h,true),b=hlsEdge(run[run.length-1],h,false),
      sp=document.createElement('span');
    hlsPut(sp,f);
    h.insertBefore(sp,a);
    while(sp.nextSibling&&sp.lastChild!==b) sp.appendChild(sp.nextSibling);
  }
  /* what `n` is in right under `h`, cut so that it begins (ends) with n */
  function hlsEdge(n,h,first){
    while(n.parentNode!==h){
      var p=n.parentNode,q=p.cloneNode(false);
      if(first){
        while(p.firstChild!==n) q.appendChild(p.firstChild);
        if(q.firstChild) p.parentNode.insertBefore(q,p);
      } else {
        while(n.nextSibling) q.appendChild(n.nextSibling);
        if(q.firstChild) p.parentNode.insertBefore(q,p.nextSibling);
      }
      n=p;
    }
    return n;
  }
  /* ---- The words it is put on ---- */
  /* The style the next highlight has: the last marker's chosen, until the
     page is closed (not a line's: the highlighter's colours are a marker's).
     A colour picked for words that have one leaves its style. */
  var hlsNext={};
  function hlsAgain(f,col){
    var o={},from=f||hlsNext,q;
    for(q in from) o[q]=from[q];
    o.c=col;
    return o;
  }
  /* the characters `o` of the box being typed in, as one step of its undo;
     `back` is the highlight or the caret to leave there, `o` itself if not.
     `as`: the words' colour is what fn says, readable or not. */
  function hlsLive(el,o,fn,back,as){
    var nt=txIsNote(el),g=as||nt?null:hlsEyes(el);
    function plain(f){
      f=hlsOf(fn(f));
      return f&&f.c?{c:hlsBack(f)}:null;
    }
    edOp(el,function(){if(hlsWrap(el,o.s,o.e,nt?plain:fn,g)) hlsRuns(el);});
    if(document.activeElement===el) runRestore(el,back||o);
  }
  /* ...and the stored words of page n of a box of slide `s` */
  function hlsStored(a,s0,n,o,fn,as){
    var ps=parasOf(a,n),pos=0,g=as?null:hlsGround(a,s0);
    ps.forEach(function(p){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      var len=t.content.textContent.length,s=Math.max(0,o.s-pos),
        e=Math.min(len,o.e-pos);
      pos+=len;
      if(!(e>s)) return;
      hlsWrap(t.content,s,e,fn,g);
      p.h=t.innerHTML;
    });
    parasStore(a,n,ps);
  }
  /* the highlights of a box, [{n: the page, s, e, f}], from its first */
  function hlsListIn(a,n,out){
    var pos=0;
    parasOf(a,n).forEach(function(p){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      out.push.apply(out,hlsList(t.content).map(function(q){
        return {n:n,s:q.s+pos,e:q.e+pos,f:q.f};}));
      pos+=t.content.textContent.length;
    });
  }
  /* ...of an element: the pieces that say the same and follow on are one */
  function hlsList(root){
    var out=[],was=null;
    hohUnits(root).forEach(function(u){
      var f=hlsAbove(u.n,root),k=f?JSON.stringify(f):'',h=hlsHost(u.n,root);
      if(was&&was.k===k&&was.e===u.s&&was.h===h){was.e=u.e;return;}
      was=k?{k:k,h:h,s:u.s,e:u.e,f:f}:null;
      if(was) out.push(was);
    });
    return out;
  }
  function hlsAllOf(a){
    var out=[];
    textPages(a).forEach(function(pg,n){
      if(String(pg.h||'').indexOf('data-hl')>=0) hlsListIn(a,n,out);});
    return out;
  }
