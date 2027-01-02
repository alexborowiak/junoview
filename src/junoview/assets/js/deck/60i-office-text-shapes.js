/* 60i-office-text-shapes.js: words in a shape (20c-text-shapes.js) as
   PowerPoint bends words, and back. Part of the deck editor's single IIFE
   (see 00-page.js); it does not parse on its own. */
  /* ---- Words in a shape, to PowerPoint ----
     PowerPoint bends words with one of forty presets. Most of them stretch
     the words' tightest frame between a line over them and one under them,
     as wide and as tall as the shape; arches and circles leave the letters
     the size they are and set them round an ellipse in it. So a box goes out
     as the frame its drawn words fill, with the preset nearest to its shape
     bent as far as they are. Its own settings are kept beside it, for when
     the file is opened here again (twpFromPptx). */

  /* how much of its number a preset's wave goes, and the line spacing of a
     box that has none of its own */
  var TWP_CREST=0.962,TWP_LH=1.35;
  /* a letter's ink from its left end and its baseline: [left, top, right,
     foot], in px */
  function twpInk(q){
    var t=twpCase(q.t,q.r&&q.r.caps),o={},m=null;
    if(textCan()&&q.r&&q.r.font){
      q.r.font.forEach(function(p){o[p[0]]=p[1];});
      textPen.font=[o['font-style']==='italic'?'italic':'normal',
        /small/.test(o['font-variant-caps']||'')?'small-caps':'normal',
        o['font-weight']||400,q.f+'px',o['font-family']||'sans-serif']
        .join(' ');
      m=textPen.measureText(t);
    }
    return m&&isFinite(m.actualBoundingBoxAscent)
      ?[-m.actualBoundingBoxLeft,-m.actualBoundingBoxAscent,
        m.actualBoundingBoxRight,m.actualBoundingBoxDescent]
      :[0,-2*TWP_MID*q.f,q.w,/[gjpqy,;()Q]/.test(t)?0.21*q.f:0];
  }
  /* The preset nearest to a box's shape: {prst, adj, x, y, w, h, rot}, its
     frame in the px the words are drawn in, and how far it is turned beyond
     its box. PowerPoint bends all the lines as one block, so what is followed
     here is that block's edges: every line as long as the longest, from the
     top of the first one's tallest letter to the foot of the last one's
     lowest, bent the way the words are. */
  function twpPreset(D){
    var F=D.F,w=D.w,L=F.lines,Z=L.length-1,up=w.v>0,long=L[0].g,
      t=Infinity,b=-Infinity;
    if(TWP_ALONG[w.k]) return twpRound(D);
    function wide(g){var z=g[g.length-1];return z.x+z.w-g[0].x;}
    L.forEach(function(l){
      if(wide(l.g)>wide(long)) long=l.g;
      l.g.forEach(function(q){
        if(q.sp) return;
        var k=twpInk(q);
        t=Math.min(t,l.y+q.o+k[1]-L[0].y);
        b=Math.max(b,l.y+q.o+k[3]-L[Z].y);});
    });
    var B=twpBend(twpGrow({al:F.al,lines:L.map(function(l){
        return Object.assign({},l,{g:long});})},w),w),
      from=twpInk(long[0])[0],to=twpInk(long[long.length-1])[2];
    twpShift(B,D.out.k,D.out.dx,D.out.dy);
    function edge(l,v){
      var P=[];
      l.g.forEach(function(q,j){
        P.push(twpSpot(q,j?0:from,v),twpSpot(q,q.w/2,v));});
      P.push(twpSpot(l.g[l.g.length-1],to,v));
      return P;
    }
    /* how far apart the ends of a list of numbers are, and the first */
    function span(V){
      var lo=Math.min.apply(null,V);
      return [Math.max.apply(null,V)-lo,lo];
    }
    function ys(p){return p[1];}
    var T=edge(B.lines[0],t),S=edge(B.lines[Z],b),all=T.concat(S),
      x=span(all.map(function(p){return p[0];})),y=span(all.map(ys)),
      o={x:x[1],y:y[1],w:Math.max(1,x[0]),h:Math.max(1,y[0]),rot:0},
      z=T.length-1,r;
    function as(prst,v,name){
      o.prst='text'+prst;o.adj={};o.adj[name||'adj']=Math.round(v*1e5);
      return o;
    }
    /* The shape moves the letters by `d`, each way `both` times, and a preset
       by no more than `most` of its height: past that the letters keep their
       size and are moved less. */
    function held(d,most,both){
      if(d/o.h<=most) return d/o.h;
      var h=(o.h-both*d)/(1-both*most);
      o.y+=(o.h-h)/2;o.h=h;
      return most;
    }
    if(w.k==='rise'||w.k==='stairs'){
      r=Math.max(-0.95,Math.min(0.95,(T[0][1]-T[z][1])/o.h));
      return r<0?as('SlantDown',1+r):as('SlantUp',r);
    }
    if(w.k==='peak'){
      r=held(span(T.map(ys))[0],0.5,1);
      return up?as('Chevron',r):as('ChevronInverted',1-r);
    }
    if(TWP_WAVES[w.k]){
      var n=w.n||1,over=up===(Math.cos((w.p||0)*Math.PI/180)>=0);
      r=span(T.map(ys))[0];
      if(n<0.75){                            /* half a wave is a bow */
        r=held(r,1/3,1);
        return over?as('CanUp',1-r):as('CanDown',r);
      }
      /* (a preset's wave goes TWP_CREST of the way its number says) */
      r=held(r/2,TWP_CREST*(n>1.5?0.125:0.2),2)/TWP_CREST;
      return as(n>1.5?(over?'DoubleWave1':'Wave4')
        :over?'Wave1':'Wave2',r,'adj1');
    }
    if(w.k==='bulge'){
      r=span(T.map(function(p,i){return S[i][1]-p[1];}));
      r=(1-r[1]/(r[0]+r[1]))/2;
      return up?as('Inflate',Math.min(0.2,r)):as('Deflate',r);
    }
    /* Narrower at the top or the foot, or at one side. Of letters that only
       grow it is whichever is more; to one side, they are turned until their
       middle is level, as PowerPoint's is. */
    function far(p,q){return Math.hypot(p[0]-q[0],p[1]-q[1])||1;}
    function part(p,q){return Math.min(0.49,(1-Math.min(p,q)/Math.max(p,q))/2);}
    var ml=[(T[0][0]+S[0][0])/2,(T[0][1]+S[0][1])/2],
      mr=[(T[z][0]+S[z][0])/2,(T[z][1]+S[z][1])/2],wm=far(ml,mr),
      wt=far(T[0],T[z]),wb=far(S[0],S[z]),hl=tall(0),hr=tall(z);
    /* (an end's height is across the words, however much it leans) */
    function tall(i){
      return Math.abs((mr[0]-ml[0])*(S[i][1]-T[i][1])
        -(mr[1]-ml[1])*(S[i][0]-T[i][0]))/wm||1;}
    if(part(wt,wb)>=part(hl,hr))
      return as(wt<wb?'FadeUp':'FadeDown',part(wt,wb));
    o.w=wm;o.h=Math.max(hl,hr);
    o.x=(ml[0]+mr[0]-o.w)/2;o.y=(ml[1]+mr[1]-o.h)/2;
    o.rot=Math.atan2(mr[1]-ml[1],mr[0]-ml[0])*180/Math.PI;
    return as(hl<hr?'FadeLeft':'FadeRight',part(hl,hr));
  }
  /* Words round an ellipse, which touches the tops of an arch's letters, or
     the feet of a valley's, and is turned where a circle's are. They are in
     the middle of its top (or its foot) half, however wide PowerPoint's own
     letters come out, unless a circle has a place for them to start: then
     the path starts there. The preset's number is the angle it starts at,
     clockwise from the right (for a valley, where it ends). */
  function twpRound(D){
    var w=D.w,out=D.out,G=D.G,up=w.v>0,z=up?0:out.lines.length-1,
      l=out.lines[z],em=l.g[0].f*l.g[0].s,off=up?-0.85*em:0.21*em,half,
      o={prst:up?'textArchUp':'textArchDown',adj:{adj:up?180*60000:0},rot:0,
        al:w.p==null?'center':'left'};
    if(w.k==='circle'){
      var R=(out.R+(up?0:l.Y-out.lines[0].Y)+Math.abs(off))*(out.k||1);
      half=Math.max(90,Math.min(179,out.half*1.02*180/Math.PI));
      o.x=out.dx-R;o.y=out.dy-R;o.w=o.h=2*R;
      if(w.p!=null) o.rot=up?w.p+half:w.p-180-half;
      o.adj={adj:Math.round(60000*(up?270-half:(450-half)%360))};
      return o;
    }
    /* how far the middle of the curve is from, and over, the ends of the
       longest line */
    function spot(s){
      var p=twpAt(out.T[z],out.T[z][out.T[z].length-1].s/2+s);
      return [p[0]-Math.sin(p[2])*off,p[1]+Math.cos(p[2])*off];
    }
    var mid=spot(0),end=spot(out.fit*(G.hi-G.lo)/2),
      deep=Math.max(0.5,Math.abs(end[1]-mid[1])),
      tall=0.6*em*out.lines.length,A,B;
    half=end[0]-mid[0];
    /* as wide as the box, unless the words' ends would be on the ellipse's
       own, and never too low for its words */
    A=Math.max(D.F.W/2,half/0.85);B=deep/(1-Math.sqrt(1-half*half/A/A));
    if(B<tall){
      B=Math.max(tall,deep);
      A=half/Math.sqrt(1-Math.pow(1-deep/B,2));
    }
    o.x=mid[0]-A;o.w=2*A;o.h=2*B;o.y=up?mid[1]:mid[1]-2*B;
    return o;
  }
  /* A warp has no width to wrap its words in, so each line ends where it is
     drawn to, with a break of its own. `soft` is how many spaces it is
     there for, which it is again on the way back. What comes back is the
     same for words in html (twpFold): {letters before a break: spaces}. */
  function twpBare(t){return String(t||'').replace(/\s/g,'').length;}
  function twpBreaks(paras,F){
    var ends={},n=0,bare=twpBare,cuts={};
    F.lines.forEach(function(l){
      l.g.forEach(function(q){n+=bare(q.t);});ends[n]=1;});
    /* (not the words that were drawn) */
    if(paras.reduce(function(s,p){return p.runs.reduce(function(s,r){
      return s+(r.br?0:bare(r.t));},s);},0)!==n) return {};
    n=0;
    paras.forEach(function(p){
      var out=[],stop=n,cut=null;
      p.runs.forEach(function(r){if(!r.br) stop+=bare(r.t);});
      p.runs.forEach(function(r){
        var t=String(r.t||''),from=0,i;
        function put(to){
          if(to>from) out.push(Object.assign({},r,{t:t.slice(from,to)}));}
        if(r.br){                          /* the line ended here anyway */
          if(cut){out.splice(out.indexOf(cut),1);delete cuts[n];}
          cut=null;out.push(r);
          return;
        }
        for(i=0;i<t.length;i++){
          if(/\s/.test(t.charAt(i))){
            if(cut){cut.soft++;from=i+1;}
            continue;
          }
          cut=null;n++;
          if(!ends[n]||n>=stop) continue;
          put(i+1);from=i+1;
          cut={br:1,soft:0};out.push(cut);cuts[n]=cut;
        }
        put(t.length);
      });
      p.runs=out;
    });
    Object.keys(cuts).forEach(function(k){cuts[k]=cuts[k].soft;});
    return cuts;
  }
  /* A box's paragraphs as html (a list of them) with a break wherever `cuts`
     has one (twpBreaks), or without them again (`off`) */
  function twpFold(list,cuts,off){
    var n=0;
    return list.map(function(h){
      var t=document.createElement('template'),w,q,at=[];
      t.innerHTML=h;
      w=document.createTreeWalker(t.content,5);      /* elements and text */
      while((q=w.nextNode())){
        if(q.nodeType===1){
          if(off&&q.tagName==='BR'&&cuts[n]!=null) at.push([q,0,cuts[n]]);
          continue;
        }
        for(var i=0;i<q.data.length;i++){
          if(!twpBare(q.data.charAt(i))) continue;
          n++;
          if(!off&&cuts[n]!=null) at.push([q,i+1,cuts[n]]);
        }
      }
      if(!at.length) return h;
      at.reverse().forEach(function(c){
        var k=Math.max(0,Math.min(9,+c[2]||0)),x=c[0],s;
        if(off){x.replaceWith(document.createTextNode(' '.repeat(k)));return;}
        /* the break, in place of the spaces after it */
        x=x.splitText(c[1]);
        x.parentNode.insertBefore(document.createElement('br'),x);
        w=document.createTreeWalker(t.content,4);w.currentNode=x;
        for(;k>0&&x;x=w.nextNode()){
          s=Math.min(k,/^\s*/.exec(x.data)[0].length);
          k-=s;x.data=x.data.slice(s);
          if(x.data) break;
        }
      });
      return t.innerHTML;
    });
  }
  /* html whose words have `by` more room between their letters, where they
     say how much they have themselves */
  function twpSpaced(h,by){
    return String(h).replace(/(&quot;|")chs\1:(-?[\d.]+)/g,function(m,d,v){
      return d+'chs'+d+':'+Math.round((+v+by)*1000)/1000;});
  }
  /* A text item (pptxTextItem) whose words are in a shape, from the box as
     it is drawn (`el`). A box with a ground or a border keeps its own place
     and hands the frame over as the room round its words; any other is the
     frame. */
  function twpPptx(ti,a,s,el){
    var D=el&&el._twpOut,pg=pageOf(s),ar=pg.aw/pg.ah;
    if(!D||!ti.paras) return;
    var w=D.w,q=twpPreset(D),u=100/(SW_REF_H*D.k),h=D.h*u,
      b=pptxBox(Object.assign({},a,{h:h}),false),
      x=b.x+(D.F.bx+q.x)*u/ar,y=b.y+(D.F.by+q.y)*u,fw=q.w*u/ar,fh=q.h*u,
      look={w:w,b:[b.w,h].map(twpN),al:a.align||'',ins:a.ins||0,fh:a.fh||0,
        va:a.va||'',fit:a.fit||'',nw:a.nowrap?1:0,ind:a.ind||0,lh:a.lh||0};
    ti.y=b.y;ti.h=h;
    ti.warp={prst:q.prst,adj:q.adj,rot:0,look:look,
      al:q.al||'',sp:w.sp||0,cuts:twpBreaks(ti.paras,D.F)};
    /* (a logbook's text box is a rectangle in Word, drawn or not) */
    if(a.box?ti.fill||ti.line||ti.grad||ti.fp
      :ti.geom||ti.bgc||ti.bdc||ti.grad||ti.fp){
      var c=ti.geom?shpRect(a):[0,0,1,1];
      ti.ins=[(x-b.x-c[0]*b.w)*ar,y-b.y-c[1]*h,
        (b.x+c[2]*b.w-x-fw)*ar,b.y+c[3]*h-y-fh];
      ti.warp.rot=q.rot;
    } else {
      /* (the box is turned about its own middle, not the frame's) */
      look.o=[(x+fw/2-b.x-b.w/2)*ar,y+fh/2-b.y-h/2].map(twpN);
      look.r=twpN(q.rot);
      var m=twpOff(look.o,a.rot);
      ti.x=b.x+b.w/2+m[0]/ar-fw/2;ti.y=b.y+h/2+m[1]-fh/2;ti.w=fw;ti.h=fh;
      ti.rot=(((+a.rot||0)+q.rot)%360+360)%360;
      ti.ins=[0,0,0,0];
    }
    ti.va='';ti.fit='fixed';ti.ncol=0;ti.nowrap=1;ti.indEm=0;
    /* lines as far apart as the slide's: the frame is as tall as they are */
    ti.lh=+a.lh||TWP_LH;
    if(q.al) ti.align=q.al;
    ti.paras.forEach(function(p){
      p.marEm=p.hangEm=0;
      if(q.al) p.align='';
    });
    if(!w.sp) return;
    var was=ti.fx&&ti.fx.chs||0;
    ti.fx=Object.assign({},ti.fx,{chs:was+w.sp});
    ti.paras.forEach(function(p){p.runs.forEach(function(r){
      if(r.fx) r.fx=Object.assign({},r.fx,
        {chs:(r.fx.chs!=null?r.fx.chs:was)+w.sp});});});
  }
  /* a step (x, y) in a box's own directions, in the page's: it is turned by
     `deg` */
  function twpOff(o,deg){
    var t=(+deg||0)*Math.PI/180,x=+o[0]||0,y=+o[1]||0;
    return [x*Math.cos(t)-y*Math.sin(t),x*Math.sin(t)+y*Math.cos(t)];
  }
  /* Is a box's shape one that PowerPoint has? It moves no line of words by
     more than about its own height, turns letters only round an ellipse
     (each line in the middle of it), and does not make one wider than the
     next. */
  function twpSame(a){
    var w=twpOf(a);
    if(!w||!twpCan(a)) return true;
    if(w.up||w.gr||(w.k==='arch'&&a.align!=='center'&&/\n/.test(a.text)))
      return false;
    return /^(arch|circle|rise|fan)$/.test(w.k)
      ||(/^(flag|peak)$/.test(w.k)&&Math.abs(w.v)<=20
        &&[0.5,1,2].indexOf(w.n||1)>=0&&!((w.p||0)%180));
  }
  /* ---- ...and back ----
     `it.warp` is what the reader found: {prst, adj, look}, where `look` is
     there only while the shape is as our own file had it. */
  function twpFromPptx(a,it){
    var W=it.warp,q=W&&W.look;
    if(!W||a.k!=='text'||!twpCan(a)) return;
    if(!q||!Array.isArray(q.b)||!(q.b[0]>0)||!(q.b[1]>0)){
      twpFromArt(a,it,W);return;}
    if(Array.isArray(q.o)){
      var rot=(((+it.rot||0)-(+q.r||0))%360+360)%360,m=twpOff(q.o,rot);
      a.x=+twpN(it.x+it.w/2-m[0]/(W.ar||16/9)-q.b[0]/2);
      a.y=+twpN(it.y+it.h/2-m[1]-q.b[1]/2);
      a.w=+q.b[0];
      if(rot>0.005&&rot<359.995) a.rot=Math.round(rot*100)/100;
      else delete a.rot;
    }
    ['fh','va','fit','nowrap','ins','align','ind'].forEach(function(k){
      delete a[k];});
    if(a.shape||+q.fh>0) a.fh=+q.fh||+q.b[1]; else a.h=+q.b[1];
    if(q.va==='m'||q.va==='b') a.va=q.va;
    if(/^(shrink|fixed|grow)$/.test(q.fit)) a.fit=q.fit;
    if(q.nw) a.nowrap=1;
    if(pptIns(q.ins)) a.ins=pptIns(q.ins);
    if(/^(left|center|right|justify)$/.test(q.al)) a.align=q.al;
    if(+q.ind>0) a.ind=+q.ind;
    if(!q.lh&&Math.abs((+a.lh||0)-TWP_LH)<0.02) delete a.lh;
    twpPut(a,q.w);
    /* the room between a shape's letters went out as the words' own */
    var w=twpOf(a),sp=w&&w.sp;
    if(!sp) return;
    if(a.chs!=null){
      a.chs=Math.round((a.chs-sp)*1000)/1000;
      if(!a.chs) delete a.chs;
    }
    if(a.html) a.html=twpSpaced(a.html,-sp);
  }
  /* PowerPoint's own: the nearest shape here, and for words it stretches,
     letters of the size that fills the frame. Each preset gives how much of
     the frame's height its letters have and the shape, from its number `n`
     (within PowerPoint's limits), and the frame, W by H. */
  var TWP_ART=(function(){
    var T={};
    function on(name,key,def,lo,hi,fn){T['text'+name]=[key,def,lo,hi,fn];}
    function rise(r,W){return {k:'rise',v:100*Math.atan(r/W)/(Math.PI/4)};}
    function peak(r,W){return {k:'peak',v:100*Math.atan(2*r/W)/(Math.PI/4.5)};}
    function grow(w,by){w.gr=100*(by-1);return w;}
    function wave(n,d){return function(v,W,H){
      return [1-2*v,{k:'flag',n:n,v:d*n*TWP_CREST*v*H/W/0.0015}];};}
    function bow(r,W){return {k:'flag',n:0.5,v:0.5*r/W/0.0015};}
    function bulge(by){return {k:'bulge',v:100*Math.log(by)/Math.log(TWP_BULGE)};}
    function fan(d){return function(v,W,H){
      return [1,{k:'fan',v:d*200*v/Math.min(0.65,2*H/W)}];};}
    on('SlantUp','adj',0.55556,0,0.95,function(v,W,H){
      return [1-v,rise(v*H,W)];});
    on('SlantDown','adj',0.44444,0.05,1,function(v,W,H){
      return [v,rise((v-1)*H,W)];});
    on('CascadeUp','adj',0.44444,0.2857,1,function(v,W,H){
      var big=1-(1-v)/4;
      return [big,grow(rise((1-v)*0.625*H,W),v/big)];});
    on('CascadeDown','adj',0.44444,0.2857,1,function(v,W,H){
      var big=1-(1-v)/4;
      return [v,grow(rise((v-1)*0.625*H,W),big/v)];});
    on('CurveUp','adj',0.45977,0,0.56338,function(v,W,H){
      return [1-1.5*v,grow(rise(v*H/2,W),(1-v/2)/(1-1.5*v))];});
    on('CurveDown','adj',0.45977,0,0.56338,function(v,W,H){
      return [1-v/2,grow(rise(-v*H/2,W),(1-1.5*v)/(1-v/2))];});
    on('Chevron','adj',0.25,0,0.5,function(v,W,H){return [1-v,peak(v*H,W)];});
    on('ChevronInverted','adj',0.75,0.5,1,function(v,W,H){
      return [v,peak((v-1)*H,W)];});
    on('Triangle','adj',0.5,0,1,function(v,W,H){
      return [1-v/2,peak(v*H/2,W)];});
    on('TriangleInverted','adj',0.5,0,1,function(v,W,H){
      return [(1+v)/2,peak((v-1)*H/2,W)];});
    on('Wave1','adj1',0.125,0,0.2,wave(1,1));
    on('Wave2','adj1',0.125,0,0.2,wave(1,-1));
    on('DoubleWave1','adj1',0.0625,0,0.125,wave(2,1));
    on('Wave4','adj1',0.0625,0,0.125,wave(2,-1));
    on('CanUp','adj',0.85714,0.66667,1,function(v,W,H){
      return [v,bow((1-v)*H,W)];});
    on('CanDown','adj',0.14286,0,0.33333,function(v,W,H){
      return [1-v,bow(-v*H,W)];});
    on('Inflate','adj',0.1875,0,0.2,function(v){
      return [1,bulge(1/(1-2*v))];});
    on('InflateTop','adj',0.375,0,0.5,function(v){return [1,bulge(1/(1-v))];});
    on('InflateBottom','adj',0.625,0.6,1,function(v){return [1,bulge(1/v)];});
    on('Stop','adj',0.25,0.14286,0.5,function(v){return [1,bulge(1+2*v)];});
    on('Deflate','adj',0.1875,0,0.375,function(v){return [1,bulge(1-2*v)];});
    on('DeflateTop','adj',0.5,0.03,0.64,function(v){return [1,bulge(1-v)];});
    on('DeflateBottom','adj',0.5,0.36,1,function(v){return [1,bulge(v)];});
    on('FadeRight','adj',0.33333,0,0.4,function(v){
      return [1,grow({},1-2*v)];});
    on('FadeLeft','adj',0.33333,0,0.37,function(v){
      return [1-2*v,grow({},1/(1-2*v))];});
    on('FadeUp','adj',0.33333,0,0.49999,fan(-1));
    on('FadeDown','adj',0.33333,0,0.49999,fan(1));
    /* (and any other) */
    on('Plain','adj',0,0,1,function(){return [1,null];});
    return T;
  })();
  function twpFromArt(a,it,W){
    var ins=it.ins||[0,0,0,0],px=SW_REF_H/100,top=(ins[1]+ins[3])*px,
      w=(it.w*(W.ar||16/9)-ins[0]-ins[2])*px,h=it.h*px-top,size=a.size*px,
      wide=String(a.text||'').split('\n').map(function(t){
        return textEm(t,a.font);}),
      long=Math.max.apply(null,wide),adj=W.adj||{},v,got,
      /* (a shape, a ground or a border shows the box as it is) */
      bare=!a.shape&&!a.bg&&!a.bdc,
      m=/^text(Arch(Up|Down)|Circle|Button)(Pour)?$/.exec(W.prst);
    if(!(w>1&&h>1&&size>0&&long>0)) return;
    function keep(em,shape,va){
      a.size=Math.round(em/px*1000)/1000;
      a.h=it.h;a.fh=Math.round(it.h*100)/100;a.nowrap=1;
      delete a.fit;delete a.va;
      if(va) a.va=va;
      if(shape) twpPut(a,shape);
    }
    if(!m){
      var art=TWP_ART[W.prst]||TWP_ART.textPlain,n=wide.length,
        folds=!it.nowrap&&long*size>1.05*w;
      v=adj[art[0]];
      v=Math.max(art[2],Math.min(art[3],v==null?art[1]:v/1e5));
      got=art[4](v,w,h);
      /* words that fold at the box's width are as wide as it */
      if(folds) n=wide.reduce(function(s,t){
        return s+Math.max(1,Math.ceil(t*size/w));},0);
      /* letters that grow take more of the line than the first one does */
      var by=1+(got[1]&&got[1].gr||0)/100,
        mean=Math.abs(by-1)<0.01?1:(by-1)/Math.log(by);
      keep(Math.min(folds?size:w/(long*mean),got[0]*h/(1.2*(n-1)+0.93)),
        got[1],'m');
      if(folds) delete a.nowrap;
      if(n===1) a.align='center';
      return;
    }
    /* Round an ellipse: most of the way, a circle; else an arch. Words that
       are poured fill the whole of the way, and the rest keep their size. */
    var d=m[2]==='Down'?-1:1,A=w/2,B=h/2,turn=m[1]==='Circle',
      R=Math.sqrt((A*A+B*B)/2),all=turn?1:0.5,part,
      from=adj[m[3]?'adj1':'adj'],al=it.align||'left';
    from=from==null?(d>0?180:0):from/60000;
    if(m[3]){
      size=Math.min(0.55*R,2*Math.PI*0.75*R*all/long);al='center';}
    part=long*size/(2*Math.PI*Math.max(1,R-0.7*size));
    if(part>1){size/=part;part=1;}
    if(turn||(h>0.6*w&&part>0.2)){
      var c={k:'circle',v:d*100*part};
      /* where they start, clockwise from the top: at the preset's own
         angle, or as far before its middle as they go */
      if(al==='left') c.p=d>0?from+90:270-from;
      else if(turn) c.p=from+270-180*part;
      keep(size,c,turn?'m':d>0?'':'b');
      return;
    }
    var x=Math.min(1,long*size/w),
      deep=B*(1-Math.sqrt(1-x*x))/Math.max(0.05,x*x),tall=deep+1.6*size;
    if(!bare) tall=h;
    keep(size,{k:'arch',v:d*Math.max(2,Math.min(100,
      55*deep/Math.max(1,tall-1.6*size)))});
    if(!bare) return;
    /* an arch is at the foot of its box, so the box is no taller than it */
    a.h=(tall+top)/px;a.fh=Math.round(a.h*100)/100;
    if(d<0) a.y=it.y+it.h-a.h;
  }
