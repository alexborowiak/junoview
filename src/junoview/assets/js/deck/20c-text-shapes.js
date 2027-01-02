/* 20c-text-shapes.js: words in a shape -- on a curve, round a circle, in
   waves, growing as they go. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- Words in a shape ----
     A text box's words can follow a shape, kept in a.warp:

       k   the shape (TWP_KINDS), '' when its letters only grow
       v   how much of it, -100 to 100: under 0 it goes the other way (a
           valley, a pinch, stairs down)
       n   how many waves
       p   where a wave or a circle starts, in degrees
       up  1: each letter stays upright
       gr  how much bigger the letters are at the far end, in percent
       ga  which way they grow, in degrees: 0 is to the right, 90 down
       sp  space added between the letters, in em

     A plain arch or valley is a.arc alone, its v, which is the one shape
     an older build draws. twpOf reads either and twpPut writes the right
     one, so a box never has both.

     The flat words stay in the box, hidden, because they carry the caret,
     the selection and what is stored. The drawing is made from them:
     twpFlat measures every letter where the flat layout puts it, twpGrow
     and twpBend give each one a matrix of its own, and twpDraw writes them
     out as SVG. So each word keeps its size, colour, effects, underline
     and highlight, and lines break and align as they do flat. */
  var TWP_KINDS=['arch','circle','wave','flag','rise','peak','stairs','bulge',
    'fan','persp'];
  /* which settings do something for which shape */
  var TWP_WAVES={wave:1,flag:1},TWP_START={wave:1,flag:1,circle:1},
    TWP_UP={arch:1,circle:1,wave:1,flag:1,rise:1};
  /* the middle of a capital, above its baseline, in em */
  var TWP_MID=0.36;
  /* how much bigger than its ends the middle of a full bulge is */
  var TWP_BULGE=2.8;
  function twpTurn(v){
    v=tfxNum(v,-3600,3600,1);
    return v===null?null:Math.round((((v%360)+360)%360)*10)/10;
  }
  /* what a box says, checked; null for plain words */
  function twpOf(a){
    if(!a) return null;
    var w=a.warp,o={},q;
    if(!w||typeof w!=='object'){
      q=tfxNum(a.arc,-100,100,1);
      return q?{k:'arch',v:q}:null;
    }
    q=tfxNum(w.v,-100,100,1);
    o.k=(q&&TWP_KINDS.indexOf(w.k)>=0)?w.k:'';
    if(o.k) o.v=q;
    if(TWP_WAVES[o.k]){
      q=tfxNum(w.n,0.5,8,1);
      if(q!==null&&q!==1) o.n=q;
    }
    if(TWP_START[o.k]){
      q=twpTurn(w.p);
      if(q!==null&&(q||o.k==='circle')) o.p=q;
    }
    if(TWP_UP[o.k]&&w.up) o.up=1;
    q=tfxNum(w.gr,-80,300,1);
    if(q){
      o.gr=q;
      q=twpTurn(w.ga);
      if(q) o.ga=q;
    }
    if(!o.k&&!o.gr) return null;
    q=tfxNum(w.sp,-0.3,2,3);
    if(q) o.sp=q;
    return o;
  }
  function twpPut(a,w){
    var q=w?twpOf({warp:w}):null;
    delete a.arc;delete a.warp;
    if(!q) return;
    if(q.k==='arch'&&!q.up&&!q.gr&&!q.sp) a.arc=q.v;
    else a.warp=q;
  }
  /* A shape is lines of words: a list's markers, a formula and a
     bibliography have no place in one. */
  function twpCan(a){
    return !!a&&a.k==='text'&&!a.bib&&!boxHasList(a)
      &&!(typeof hasMaths==='function'&&hasMaths(a));
  }
  function twpOn(a){return !!twpOf(a)&&twpCan(a);}
  /* The selected text boxes given a shape: `fn` makes it from the one each
     has, or {}. A list has markers and no one line to follow, and words in
     a shape run in no columns, so both come off rather than nothing
     happening. */
  function twpApply(fn,commit){
    var cols=false;
    fmtApply(function(a){
      if(a.k!=='text') return;
      var w=fn(Object.assign({},twpOf(a)));
      if(w&&twpOf({warp:w})){
        if(boxHasList(a)) parasEdit(a,function(p){paraListSet(p,'');});
        if(a.ncol>1){delete a.ncol;delete a.cgap;cols=true;}
      }
      twpPut(a,w);
    },!commit);
    if(cols) toast('Columns turned off: words in a shape are in one column',
      4000);
  }
  /* ---- letters grow -------------------------------------------------------
     F, the flat words: {al, lines:[{y: the baseline, t, b: its top and foot
     from there, g:[{x, w, f: the type size, o: a raised letter's own
     baseline from the line's, wd: which word}]}]}, every length in px.

     The letters are `gr` bigger at the far end of the way `ga` points than
     at the near one. Their sizes go up by the same share with every step,
     so the line along their tops is straight, and the way one line of them
     runs stays straight whatever the angle. The edge that stays level is
     the one they grow away from: the baseline when they grow up, the tops
     when they grow down, and the middle when they grow along.

     Each letter comes back with the place of its middle (X, Y), its size
     `s`, and how far its sides and its feet lean (xy, yx). */
  function twpGrow(F,w){
    var L=F.lines.map(function(l){
      return {y:l.y,t:l.t,b:l.b,g:l.g.map(function(q){
        return {x:q.x,w:q.w,f:q.f,o:q.o||0,wd:q.wd||0};})};});
    var x0=Infinity,x1=-Infinity,top=0,big=0,along=TWP_ALONG[w.k];
    L.forEach(function(l,i){
      var n=l.g.length,add=0;
      if(w.sp) l.g.forEach(function(q){q.x+=add;add+=w.sp*q.f;});
      if(add) add-=w.sp*l.g[n-1].f;
      var by=F.al==='right'?add:F.al==='center'?add/2:0;
      l.g.forEach(function(q){
        q.x-=by;big=Math.max(big,q.f);
        if(!i) top=Math.max(top,q.f*2*TWP_MID);});
      x0=Math.min(x0,l.g[0].x);
      x1=Math.max(x1,l.g[n-1].x+l.g[n-1].w);
    });
    var y0=L[0].y-top,y1=L[L.length-1].y,
      th=(w.ga||0)*Math.PI/180,ux=Math.cos(th),uy=Math.sin(th),
      far=Math.log(1+(w.gr||0)/100)
        /(Math.abs(ux)*(x1-x0)+Math.abs(uy)*(y1-y0)||1),
      kx=far*ux,ky=far*uy,
      nx=ux>=0?x0:x1,ny=uy>=0?y0:y1,
      xa=F.al==='right'?x1:F.al==='center'?(x0+x1)/2:x0,
      /* one long line that grows down would lay its end letters flat */
      lean=(0.3+0.35*uy*uy)/(F.al==='center'?(x1-x0)/2:x1-x0),
      ya=along?L[0].y
        :(y0+y1)/2-Math.max(-1,Math.min(1,2*uy))*(y1-y0)/2;
    ky=Math.max(-lean,Math.min(lean,ky));
    function run(k,d){return Math.abs(k)<1e-9?d:(Math.exp(k*d)-1)/k;}
    L.forEach(function(l){
      l.g.forEach(function(q){
        var x=q.x+q.w/2,y=l.y+q.o-(along?0:TWP_MID*q.f),
          sx=Math.exp(kx*(x-nx)),sy=Math.exp(ky*(y-ny));
        q.s=sx*sy;
        q.X=xa+sy*Math.exp(kx*(xa-nx))*run(kx,x-xa);
        q.Y=ya+sx*Math.exp(ky*(ya-ny))*run(ky,y-ya);
        q.xy=ky*(q.X-xa);q.yx=kx*(q.Y-ya);
      });
      /* every line lines up again, now that its letters are wider */
      var a=l.g[0],z=l.g[l.g.length-1],
        lo=a.X-a.s*a.w/2,hi=z.X+z.s*z.w/2,
        by=F.al==='right'?xa-hi:F.al==='center'?xa-(lo+hi)/2:0;
      l.Y=a.Y-a.yx*(a.X-xa)-(along?a.o:0);
      l.g.forEach(function(q){q.X+=by;});
      l.lo=lo+by;l.hi=hi+by;
    });
    var G={lines:L,al:F.al,xa:xa,big:0,y0:Infinity,y1:-Infinity,
      lo:Infinity,hi:-Infinity};
    L.forEach(function(l){
      G.lo=Math.min(G.lo,l.lo);G.hi=Math.max(G.hi,l.hi);
      l.g.forEach(function(q){
        var m=along?0:TWP_MID;
        G.big=Math.max(G.big,q.f*q.s);
        G.y0=Math.min(G.y0,q.Y-(2*TWP_MID-m)*q.f*q.s);
        G.y1=Math.max(G.y1,q.Y+m*q.f*q.s);});
    });
    return G;
  }
  /* ---- a curve ------------------------------------------------------------
     as places along it: {x, y, a: the way it runs, s: how far along} */
  function twpTable(fn,n){
    var T=[],s=0,p=null;
    for(var i=0;i<=n;i++){
      var q=fn(i/n);
      if(p) s+=Math.hypot(q[0]-p[0],q[1]-p[1]);
      T.push({x:q[0],y:q[1],a:q[2],s:s});
      p=q;
    }
    return T;
  }
  function twpAt(T,s){
    var lo=0,hi=T.length-1,e=s<=0?T[0]:T[hi];
    if(s<=0||s>=T[hi].s){       /* past an end it goes straight on */
      var d=s-e.s;
      return [e.x+Math.cos(e.a)*d,e.y+Math.sin(e.a)*d,e.a];
    }
    while(hi-lo>1){
      var m=(lo+hi)>>1;
      if(T[m].s<=s) lo=m; else hi=m;
    }
    var A=T[lo],B=T[hi],f=(s-A.s)/((B.s-A.s)||1);
    return [A.x+(B.x-A.x)*f,A.y+(B.y-A.y)*f,A.a+(B.a-A.a)*f];
  }
  /* The arch in a box W by H, the line `deep` under the first: a bow as
     deep as the box has room for. Curved the other way in, a line under
     the first has less and less curve to go round, so many lines are held
     to what they can all follow. */
  function twpArch(W,H,big,v,all,deep){
    var pad=big*0.3,room=Math.max(0,H-big-2*pad-all),
      bow=room*Math.min(1,Math.abs(v)/55)*(v>0?1:-1),c=W-2*pad;
    if(v>0&&all>0) bow=Math.min(bow,0.6*c*c/(8*all));
    var y=v>0?H-pad-all:pad+big*0.85;
    return twpTable(function(t){
      var a=Math.atan2(4*bow*(2*t-1),c);
      return [pad+c*t-Math.sin(a)*deep,
        y-4*bow*t*(1-t)+Math.cos(a)*deep,a];
    },200);
  }
  /* how tall a box has to be to hold an arch */
  function twpArchH(G,v){
    var L=G.lines;
    return G.big*(1.25+Math.abs(v)/26)+Math.max(0,L[L.length-1].Y-L[0].Y);
  }
  /* ---- letters take the shape ---------------------------------------------
     `box`, for an arch, is the room it is drawn in, [W, H]: the curve is
     the box's, each line's own one in `T`. Every other shape is made in the
     words' own px and comes back with its edges {x0, y0, x1, y1}. Each
     letter gets its matrix `m`, which draws it from its own left end on its
     own baseline. */
  var TWP_ALONG={arch:1,circle:1};
  function twpBend(G,w,box){
    var L=G.lines,v=w.v||0,X0=G.lo,XW=(G.hi-G.lo)||1,xc=(G.lo+G.hi)/2,
      Y0=G.y0,YH=(G.y1-G.y0)||1,up=!!w.up,out={lines:L};
    /* A letter with its middle at (q.X, q.Y) goes to (x, y); there the
       shape turns what ran along into (a, b) and what ran down into
       (c, d). `h` is its middle, over its baseline. */
    function put(q,x,y,a,b,c,d,h,s){
      var sx=q.s*(s||1),ma,mb,mc,md;
      if(up){ma=md=sx;mb=mc=0;}
      else {
        ma=a*q.s+c*q.yx;mb=b*q.s+d*q.yx;
        mc=a*q.xy+c*q.s;md=b*q.xy+d*q.s;
      }
      q.m=[ma,mb,mc,md,x-ma*q.w/2+mc*h*q.f,y-mb*q.w/2+md*h*q.f];
    }
    /* `fn` gives the place and the two ways at a point of the flat words */
    function plane(fn){
      L.forEach(function(l,i){
        l.g.forEach(function(q){
          var r=fn(q.X,q.Y,q,l,i);
          put(q,r[0],r[1],r[2],r[3],r[4],r[5],TWP_MID,r[6]);});});
    }
    /* How far apart upright letters sit where the line runs at angle `a`:
       their width where it is level, their height where it stands. */
    function step(d,f,a){
      var c=Math.abs(Math.cos(a)),n=Math.abs(Math.sin(a)),h=0.86*f;
      return Math.max(Math.hypot(d*c,h*n),
        Math.min(c>1e-3?d/c:Infinity,n>1e-3?h/n:Infinity));
    }
    /* along a curve: `at` gives [x, y, angle] so far along a line */
    function along(l,start,at,h){
      var s=start,was=null;
      l.g.forEach(function(q){
        if(!up) s=start+q.X-l.lo;
        else if(was){
          var d=q.X-was.X,r=at(s+d/2);
          s+=step(d,(q.f*q.s+was.f*was.s)/2,r[2]);
        } else s=start+q.X-l.lo;
        was=q;q.at=s;
        var p=at(s),c=Math.cos(p[2]),n=Math.sin(p[2]),
          off=q.Y-l.Y;       /* a raised letter, and one of a leaning line */
        put(q,p[0]-(up?0:n*off),p[1]+(up?off:c*off),c,n,-n,c,h);
      });
      return s+(was?was.s*was.w/2:0)-start;
    }
    if(w.k==='arch'){
      var W=box[0],H=box[1],deep=Math.max(0,L[L.length-1].Y-L[0].Y),
        T=L.map(function(l){
          return twpArch(W,H,G.big,v,deep,l.Y-L[0].Y);}),
        fit=1;
      L.forEach(function(l,i){
        fit=Math.min(fit,T[i][T[i].length-1].s/(l.hi-l.lo));});
      if(fit<1) L.forEach(function(l){     /* longer than its curve */
        l.g.forEach(function(q){
          q.X=xc+(q.X-xc)*fit;q.s*=fit;q.xy*=fit;q.yx*=fit;
          q.Y=l.Y+(q.Y-l.Y)*fit;});
        l.lo=xc+(l.lo-xc)*fit;l.hi=xc+(l.hi-xc)*fit;});
      L.forEach(function(l,i){
        var t=T[i],mid=t[t.length-1].s/2,at=function(s){return twpAt(t,s);},
          s0=mid+l.lo-xc,long=l.hi-l.lo;
        for(var k=0;k<(up?4:1);k++){
          var got=along(l,s0,at,0);
          s0+=(long-got)/2;long=got;
        }
      });
      out.fit=fit;out.T=T;
      return out;
    }
    if(w.k==='circle'){
      twpRing(L,w,along,out);
      return twpEdges(out,1);
    }
    if(w.k==='wave'&&!up){
      /* the letters run along the wave, so it is as long as they are */
      var n=w.n||1,ph=(w.p||0)*Math.PI/180,amp=0.19*v/100/n,
        wave=function(z,y){return twpTable(function(t){
          var q=2*Math.PI*n*t+ph;
          return [t*z,y-amp*z*Math.sin(q),
            Math.atan(-amp*2*Math.PI*n*Math.cos(q))];
        },Math.round(60*n+40));},
        one=wave(1,0),z=XW/one[one.length-1].s;
      L.forEach(function(l){
        var t=wave(z,l.Y);
        l.g.forEach(function(q){
          var p=twpAt(t,q.X-X0),c=Math.cos(p[2]),s=Math.sin(p[2]),
            off=q.Y-l.Y;
          put(q,X0+p[0]-s*off,p[1]+c*off,c,s,-s,c,TWP_MID);});
      });
      return twpEdges(out);
    }
    if(w.k==='wave'||w.k==='flag'){
      var fn=w.n||1,fp=(w.p||0)*Math.PI/180,fa=0.15*v/100/fn*XW;
      plane(function(X,Y){
        var q=2*Math.PI*fn*(X-X0)/XW+fp;
        return [X,Y-fa*Math.sin(q),1,-fa*2*Math.PI*fn/XW*Math.cos(q),0,1];});
    } else if(w.k==='rise'){
      var tan=Math.tan(v/100*Math.PI/4);
      plane(function(X,Y){return [X,Y-tan*(X-X0),1,-tan,0,1];});
    } else if(w.k==='peak'){
      var pk=Math.tan(v/100*Math.PI/4.5);
      plane(function(X,Y){
        return [X,Y-pk*(XW/2-Math.abs(X-xc)),1,X<xc?-pk:pk,0,1];});
    } else if(w.k==='stairs'){
      /* a word is a step, or a letter when there is one word */
      var most=0,ones;
      L.forEach(function(l){
        most=Math.max(most,l.g[l.g.length-1].wd-l.g[0].wd);});
      ones=!most;
      if(ones) L.forEach(function(l){most=Math.max(most,l.g.length-1);});
      var st=v/100*Math.min((ones?0.5:1.1)*G.big,0.6*XW/(most||1));
      L.forEach(function(l){
        /* lines under each other climb together, so each word goes up by
           where it is and not by how many came before it */
        var at={};
        if(L.length>1&&!ones) l.g.forEach(function(q){
          var e=at[q.wd]=at[q.wd]||[q.X,q.X];e[1]=q.X;});
        l.g.forEach(function(q,i){
          var e=at[q.wd];
          q.up=st*(e?most*((e[0]+e[1])/2-X0)/XW:ones?i:q.wd-l.g[0].wd);});
      });
      plane(function(X,Y,q){return [X,Y-q.up,1,0,0,1];});
    } else if(w.k==='bulge'){
      /* bigger in the middle and smaller at the ends, or the other way, in
         the width the words have */
      var be=Math.log(TWP_BULGE)*v/100,N=200,sum=[0],ym=Y0+YH/2;
      function size(u){return Math.exp(be*(1-(2*u-1)*(2*u-1)));}
      for(var i=0;i<N;i++) sum.push(sum[i]+size((i+0.5)/N)/N);
      plane(function(X,Y){
        var u=Math.max(0,Math.min(1,(X-X0)/XW)),
          j=Math.min(N-1,Math.floor(u*N)),s=size(u)/sum[N],
          x=(sum[j]+(sum[j+1]-sum[j])*(u*N-j))/sum[N];
        return [X0+x*XW,ym+(Y-ym)*s,s,
          (Y-ym)*s*be*-4*(2*u-1)/XW,0,s,s];});
    } else if(w.k==='fan'){
      /* as wide as they are on one side, narrower on the other */
      var nar=Math.min(0.65,2*YH/XW)*Math.abs(v)/100;
      plane(function(X,Y){
        var t=(Y-Y0)/YH;
        if(v<0) t=1-t;
        return [xc+(X-xc)*(1-nar*t),Y,1-nar*t,0,
          (X-xc)*(v<0?nar:-nar)/YH,1];});
    } else if(w.k==='persp'){
      /* laid back: the far side is narrower and its lines closer, and all
         of it drawn taller, or the far lines would be too flat to read */
      var far=Math.min(1.2,2*YH/XW)*Math.abs(v)/100,base=v>0?Y0+YH:Y0,
        tall=Math.pow(1+far,0.7);
      plane(function(X,Y){
        var h=Math.abs(base-Y),z=1+far*h/YH,dir=v>0?1:-1;
        return [xc+(X-xc)/z,base-dir*tall*h/z,1/z,0,
          dir*(X-xc)*far/YH/(z*z),tall/(z*z)];});
    } else plane(function(X,Y){return [X,Y,1,0,0,1];});
    return twpEdges(out);
  }
  /* Round a circle. `v` is how much of the way round the longest line
     goes: over the top, clockwise, its feet to the middle; under 0 along
     the foot, left to right, its heads to the middle. `p` is where it
     starts, clockwise from the top; not given, it is centred at the top
     (or the foot). Every line has a circle of its own. `out` is told the
     first one's radius, R, and half of how far round the longest line goes. */
  function twpRing(L,w,along,out){
    var c=Math.abs(w.v)/100,dir=w.v>0?1:-1,up=!!w.up,R=0,i,
      /* the circle's own gap, between the end and the start of all the way
         round */
      gap=Math.max(0,(c-0.9)/0.1)*0.3;
    function rad(l){return R-dir*(l.Y-L[0].Y);}
    /* the letters are spaced where they are closest: at their feet over
       the top, half way up along the foot */
    function in_(l){return dir>0||up?0:TWP_MID*l.g[0].f*l.g[0].s;}
    L.forEach(function(l){
      l.len=l.hi-l.lo+gap*l.g[0].f*l.g[0].s;
      R=Math.max(R,l.len/(2*Math.PI*c)+dir*(l.Y-L[0].Y)+in_(l),
        1.1*l.g[0].f*l.g[0].s+dir*(l.Y-L[0].Y));});
    function go(){
      var most=0;
      out.R=R;out.half=0;
      L.forEach(function(l){
        var r=Math.max(1,rad(l)-in_(l)),a0,rest=gap*l.g[0].f*l.g[0].s;
        /* the middle of the longest line is the middle of them all */
        if(w.p==null) a0=(rest-l.len)/r/2;
        else a0=(dir>0?w.p:180-w.p)*Math.PI/180;
        var got=along(l,a0*r,function(s){
          var t=s/r,rr=rad(l);
          return dir>0?[rr*Math.sin(t),-rr*Math.cos(t),t]
            :[rr*Math.sin(t),rr*Math.cos(t),-t];
        },up?TWP_MID:0);
        l.got=got+rest;
        out.half=Math.max(out.half,got/r/2);
        most=Math.max(most,l.got/(2*Math.PI*c)+dir*(l.Y-L[0].Y)+in_(l));
      });
      return most;
    }
    /* upright letters need more room at the sides, so more circle */
    for(i=0;i<(up?8:1);i++){
      var need=go();
      if(!up) break;
      R=Math.max(need,1);L.forEach(function(l){l.len=l.got;});
    }
  }
  /* the edges of what is drawn: each letter with its line's own room over
     and under it, or (`ink`) only as tall as a letter */
  function twpEdges(out,ink){
    out.x0=out.y0=Infinity;out.x1=out.y1=-Infinity;
    out.lines.forEach(function(l){
      l.g.forEach(function(q){
        var m=q.m,t=ink?-0.8*q.f:l.t-q.o,b=ink?0.24*q.f:l.b-q.o;
        [[0,t],[q.w,t],[0,b],[q.w,b]].forEach(function(p){
          var x=m[0]*p[0]+m[2]*p[1]+m[4],y=m[1]*p[0]+m[3]*p[1]+m[5];
          out.x0=Math.min(out.x0,x);out.x1=Math.max(out.x1,x);
          out.y0=Math.min(out.y0,y);out.y1=Math.max(out.y1,y);});});});
    return out;
  }
  /* all of it `k` times the size and moved by (dx, dy) */
  function twpShift(out,k,dx,dy){
    out.k=k;out.dx=dx;out.dy=dy;
    out.lines.forEach(function(l){
      l.g.forEach(function(q){
        q.m=q.m.map(function(n,i){
          return n*k+(i===4?dx:i===5?dy:0);});});});
  }
  /* ---- measured ----------------------------------------------------------- */
  /* scripts whose letters join are kept a word at a time */
  var TWP_JOIN=new RegExp('[\\u0600-\\u07ff\\u0840-\\u08ff\\u0900-\\u0dff'
    +'\\u1000-\\u109f\\u1800-\\u18af\\ufb50-\\ufdff\\ufe70-\\ufefc]');
  var twpSeg=null;
  function twpLetters(t){
    var out=[];
    (t.match(/\s|\S+/g)||[]).forEach(function(wd){
      if(wd.length<2||TWP_JOIN.test(wd)){out.push(wd);return;}
      if(typeof Intl!=='undefined'&&Intl.Segmenter){
        twpSeg=twpSeg||new Intl.Segmenter(undefined,{granularity:'grapheme'});
        for(var q of twpSeg.segment(wd)) out.push(q.segment);
      } else out.push.apply(out,wd.match(/\P{M}\p{M}*|\p{M}+/gu));
    });
    return out;
  }
  /* what the words in one element wear. Backgrounds and underlines are
     said by the element that has them, not the one the words are in. */
  var TWP_CLEAR=/^(transparent|rgba\(.*, 0\))$/;
  function twpWear(el,tx,box){
    var cs=getComputedStyle(el),r={el:el,n:0,f:parseFloat(cs.fontSize)||16,
      lh:parseFloat(cs.lineHeight)||0,col:cs.webkitTextFillColor||cs.color,
      caps:cs.textTransform,
      font:[['font-family',cs.fontFamily],['font-size',cs.fontSize],
        ['font-weight',cs.fontWeight],['font-style',cs.fontStyle],
        ['font-stretch',cs.fontStretch],
        ['font-variant-caps',cs.fontVariantCaps],
        ['font-variant-position',cs.fontVariantPosition]],
      line:[],bg:null,op:1,fx:{}};
    for(var u=el;u&&u.nodeType===1;u=u.parentElement){
      var q=u===el?cs:getComputedStyle(u);
      /* (a line with no colour of its own has the letters' gradient) */
      if(/line/.test(q.textDecorationLine||'')) r.line.push({el:u,
        k:q.textDecorationLine,st:q.textDecorationStyle||'solid',
        c:!u.style.textDecorationColor&&TWP_CLEAR.test(q.webkitTextFillColor)
          ?'transparent':q.textDecorationColor||q.color,
        f:parseFloat(q.fontSize)||16,
        th:parseFloat(q.textDecorationThickness)||0});
      if(u._tfx&&!r.say){r.say=u;r.fx=u._tfx;}
      /* whose gradient they wear: an own colour has none of it */
      if(!r.gel&&r.fx.tgr&&TWP_CLEAR.test(r.col)
         &&(u===tx||/"tgr"/.test(u.getAttribute('data-tfx')||''))) r.gel=u;
      if(u===box) break;
      if(u===tx||tx.contains(u)===false) continue;
      if(!r.bg&&u.classList.contains('hl-fx')){
        var hs=hlsOf(u.getAttribute('data-hs'));
        if(hs&&!hs.c) hs.c=u.style.backgroundColor;
        if(hs&&hs.c) r.bg={el:u,hs:hs,f:parseFloat(q.fontSize)||16,
          cut:u.__hlsCut||[0,0]};
      }
      if(!r.bg&&!TWP_CLEAR.test(q.backgroundColor))
        r.bg={el:u,c:q.backgroundColor};
      r.op*=+q.opacity;
      /* a handout's line to write on (51b) */
      if(!r.hoh&&u.classList.contains('hoh-line'))
        r.hoh={el:u,c:q.color,f:parseFloat(q.fontSize)||16};
    }
    return r;
  }
  /* The flat words, measured. `one`: every paragraph on one line, however
     long. The box's own turn is off while it runs (twpDraw). */
  function twpFlat(box,tx,one){
    var st=tx.style,was=[st.whiteSpace,st.fontVariantLigatures],F=null;
    if(one) st.whiteSpace='pre';
    /* letters drawn one by one make no ligature */
    st.fontVariantLigatures='none';
    try{F=twpRead(box,tx);}
    finally{st.whiteSpace=was[0];st.fontVariantLigatures=was[1];}
    return F;
  }
  function twpRead(box,tx){
    var R=box.getBoundingClientRect(),bs=getComputedStyle(box),
      z=box.offsetWidth>0?R.width/box.offsetWidth:1;
    if(!(R.width>0)) return null;
    if(Math.abs(z-1)<0.02) z=1;
    var ox=R.left+(parseFloat(bs.borderLeftWidth)||0)*z,
      oy=R.top+(parseFloat(bs.borderTopWidth)||0)*z;
    var wear=new Map(),all=[],rg=document.createRange(),
      tw=document.createTreeWalker(tx,NodeFilter.SHOW_ALL,null),n,wd=0;
    while((n=tw.nextNode())){
      /* (a word taken out of a handout has left its room, a few letters'
         worth of nothing) */
      var gone=n.nodeType===1&&n.classList.contains('hoh-gone');
      if(n.nodeType!==3&&!gone) continue;
      var r=wear.get(n.parentElement),at=0;
      if(!r){r=twpWear(n.parentElement,tx,box);wear.set(n.parentElement,r);}
      if(gone){
        var o=n.getBoundingClientRect(),
          many=Math.max(1,Math.round(o.width/z/r.f*2)),i=0;
        for(;i<many;i++) all.push({t:'',x:(o.left-ox+o.width*i/many)/z,
          base:(o.bottom-oy)/z,w:o.width/many/z,f:r.f,r:r,wd:wd});
        continue;
      }
      twpLetters(n.nodeValue).forEach(function(t){
        rg.setStart(n,at);at+=t.length;rg.setEnd(n,at);
        var q=rg.getBoundingClientRect(),sp=/^\s/.test(t);
        if(sp) wd++;
        if(!(q.width>0)&&(sp||!q.height)) return;
        r.h=q.height/z;
        all.push({t:t,sp:sp,x:(q.left-ox)/z,top:(q.top-oy)/z,w:q.width/z,
          f:r.f,r:r,wd:wd});
      });
    }
    if(!all.length) return null;
    twpFeet(box,wear,z);
    var T=tx.getBoundingClientRect(),cs=getComputedStyle(tx),
      al=cs.textAlign,il=parseFloat(cs.paddingLeft)||0;
    function px(k){return parseFloat(bs[k])||0;}
    var F={al:al==='center'?al:/^(right|end)$/.test(al)?'right':'left',
      z:z,l:(T.left-ox)/z+il,w:T.width/z-il,top:px('paddingTop'),
      /* its border, and its padding, over and under */
      bx:px('borderLeftWidth'),by:px('borderTopWidth'),
      edge:px('borderTopWidth')+px('borderBottomWidth'),
      over:px('paddingTop')+px('paddingBottom'),
      W:R.width/z-px('borderLeftWidth')-px('borderRightWidth'),
      lines:[],words:tx.textContent};
    /* A letter that sits much lower or higher than the line so far begins
       another. (A raised one, such as a power, does not sit so far off.) */
    var cur=null;
    all.forEach(function(q){
      q.y=q.t?q.top+q.r.asc:q.base;
      if(!cur||Math.abs(q.y-cur.y)>0.45*Math.max(q.f,cur.f)){
        cur={y:q.y,f:q.f,g:[]};F.lines.push(cur);}
      cur.f=Math.max(cur.f,q.f);
      cur.g.push(q);
    });
    F.lines=F.lines.filter(function(l){
      while(l.g.length&&l.g[l.g.length-1].sp) l.g.pop();
      while(l.g.length&&l.g[0].sp) l.g.shift();
      if(!l.g.length) return false;
      var most={};
      l.g.forEach(function(q){
        var k=Math.round(q.y*4)/4;most[k]=(most[k]||0)+q.w*q.f;});
      l.y=+Object.keys(most).sort(function(a,b){return most[b]-most[a];})[0];
      l.t=0;l.b=0;
      l.g.sort(function(a,b){return a.x-b.x;});
      l.g.forEach(function(q){
        var gap=((q.r.lh||q.r.h)-q.r.h)/2;
        q.o=Math.abs(q.y-l.y)<0.3?0:q.y-l.y;
        l.t=Math.min(l.t,q.o-q.r.asc-gap);
        l.b=Math.max(l.b,q.o+q.r.h-q.r.asc+gap);});
      return true;
    });
    return F.lines.length?F:null;
  }
  /* how far under the top of its line each typeface's baseline is */
  function twpFeet(box,wear,z){
    var seen={},put=[];
    wear.forEach(function(r){
      var k=r.font.map(function(p){return p[1];}).join('|');
      if(!seen[k]){
        var s=document.createElement('span'),i=document.createElement('span');
        s.style.cssText='position:absolute;left:0;top:0;visibility:hidden;'
          +'white-space:pre;line-height:normal;letter-spacing:0';
        r.font.forEach(function(p){s.style.setProperty(p[0],p[1]);});
        i.style.cssText='display:inline-block;width:0;height:0';
        s.textContent='x';s.appendChild(i);
        box.appendChild(s);
        seen[k]={s:s,i:i};put.push(seen[k]);
      }
      r.key=k;
    });
    put.forEach(function(q){
      var rg=document.createRange();rg.selectNodeContents(q.s.firstChild);
      q.asc=(q.i.getBoundingClientRect().bottom
        -rg.getBoundingClientRect().top)/z;});
    put.forEach(function(q){q.s.remove();});
    wear.forEach(function(r){r.asc=seen[r.key].asc;r.h=r.h||r.f*1.2;});
  }
  /* ---- drawn -------------------------------------------------------------- */
  /* `k`: px for each px of a page 720 tall (pageScale). Left flat, when
     there is nothing to draw it from or the box is being typed in. */
  function twpDraw(box,tx,a,k){
    var w=twpOf(a),svg=null,tr=box.style.transform,tall=a.fh?a.fh+'%':'';
    [].slice.call(box.children).forEach(function(n){
      if(n.classList.contains('an-arcsvg')) n.remove();});
    box.classList.remove('an-arced','an-warped');
    if(!w||!twpCan(a)
       ||tx.querySelector('ul,ol,table,pre,img,svg,video')) return;
    box._twp=function(){twpDraw(box,tx,a,k);};
    box._twpOut=null;
    box.style.transform='none';
    box.style.minHeight=tall;
    try{svg=twpMake(box,tx,a,w,k,tall);}
    finally{box.style.transform=tr;}
    if(!svg) return;
    box.classList.add('an-arced');
    if(a.warp) box.classList.add('an-warped');
    box.appendChild(svg);
  }
  function twpMake(box,tx,a,w,k,tall){
    var F=twpFlat(box,tx),G=F&&twpGrow(F,w),out=null,H;
    if(!G) return null;
    /* the box made at least so tall inside; how tall it is then */
    function room(px){
      px=(px+F.edge).toFixed(2)+'px';
      box.style.minHeight=tall&&a.warp?'max('+tall+','+px+')':px;
      return box.getBoundingClientRect().height/F.z-F.edge;
    }
    /* a paragraph the flat box breaks may yet fit its curve on one line,
       and round a circle each is one line anyhow */
    if(TWP_ALONG[w.k]&&F.lines.length>1){
      var F1=twpFlat(box,tx,true),G1=F1&&twpGrow(F1,w);
      if(G1&&F1.lines.length<F.lines.length){
        if(w.k==='arch')
          out=twpBend(G1,w,[F.W,room(twpArchH(G1,w.v)-F.edge)]);
        if(!out||out.fit===1){F=F1;G=G1;} else out=null;
      }
    }
    if(w.k==='arch'){
      /* (an arch's height is the whole box's, its border in it) */
      H=room(twpArchH(G,w.v)-F.edge);
      if(!out) out=twpBend(G,w,[F.W,H]);
    } else {
      out=twpBend(G,w);
      /* never wider than the box: all of it smaller, if it has to be */
      var s=Math.min(1,F.w/((out.x1-out.x0)||1)),need;
      if(tall&&a.fit==='shrink') s=Math.min(s,Math.max(0.05,
        (k*SW_REF_H*a.fh/100-F.edge-F.over)/((out.y1-out.y0)||1)));
      need=(out.y1-out.y0)*s;
      H=room(need+F.over);
      var x=w.k==='circle'?F.l+F.w/2-s*(out.x0+out.x1)/2
        :F.al==='right'?G.hi-s*out.x1
        :F.al==='center'?(G.lo+G.hi)/2-s*(out.x0+out.x1)/2:G.lo-s*out.x0;
      x=Math.max(F.l-s*out.x0,Math.min(x,F.l+F.w-s*out.x1));
      var spare=Math.max(0,H-F.over-need);
      twpShift(out,s,x,F.top-s*out.y0
        +(!a.fh?0:a.va==='b'?spare:a.va==='m'?spare/2:0));
    }
    /* for twpPptx, which may ask once the box is off the page */
    box._twpOut={F:F,G:G,out:out,w:w,k:k,
      h:box.getBoundingClientRect().height/F.z};
    return twpSvg(F,out,[F.W,H],k,tx);
  }
  function twpEl(tag,at){
    var e=document.createElementNS(SVGNS,tag);
    Object.keys(at||{}).forEach(function(k){e.setAttribute(k,at[k]);});
    return e;
  }
  function twpN(v){return String(Math.round(v*1000)/1000);}
  /* `u` along a letter and `v` under its line's baseline, as drawn */
  function twpSpot(q,u,v){
    var m=q.m;v-=q.o;
    return [m[0]*u+m[2]*v+m[4],m[1]*u+m[3]*v+m[5]];
  }
  /* A strip along letters side by side, from `t` to `b` under their line's
     baseline: its two edges as points, [[over, under], ...]. It goes by the
     letters' middles, which are on the curve where their ends are not.
     Where the letters part (a stair) it is another strip. */
  function twpStrips(cells,t,b){
    var out=[],cur=null,was=null;
    function at(q,u){return [twpSpot(q,u,t),twpSpot(q,u,b)];}
    cells.forEach(function(q){
      var A=at(q,0),z=was&&at(was,was.w);
      if(!z||Math.hypot(z[0][0]-A[0][0],z[0][1]-A[0][1])>0.5*q.f
         ||Math.hypot(z[1][0]-A[1][0],z[1][1]-A[1][1])>0.5*q.f){
        if(z) cur.push(z);
        cur=[A];out.push(cur);
      }
      cur.push(at(q,q.w/2));was=q;
    });
    if(was) cur.push(at(was,was.w));
    return out;
  }
  /* a smooth line through points, as a path's data; `on`: carrying on */
  function twpLine(P,on){
    function pt(x,y){return twpN(x)+' '+twpN(y);}
    var n=P.length-1,a=P[0],z=P[n],d=(on?'L':'M')+pt(a[0],a[1]),
      dx=z[0]-a[0],dy=z[1]-a[1],far=Math.hypot(dx,dy)||1;
    if(P.every(function(p){
      return Math.abs((p[0]-a[0])*dy-(p[1]-a[1])*dx)/far<0.08;}))
      return d+'L'+pt(z[0],z[1]);
    for(var i=0;i<n;i++){
      var p=P[i?i-1:0],q=P[i],r=P[i+1],s=P[i+2]||r;
      d+='C'+pt(q[0]+(r[0]-p[0])/6,q[1]+(r[1]-p[1])/6)+' '
        +pt(r[0]-(s[0]-q[0])/6,r[1]-(s[1]-q[1])/6)+' '+pt(r[0],r[1]);
    }
    return d;
  }
  function twpFill(strip){
    return twpLine(strip.map(function(p){return p[0];}))
      +twpLine(strip.map(function(p){return p[1];}).reverse(),1)+'Z';
  }
  /* a line under or through the words, in the browser's own places for it:
     [the paths' data, the stroke they are drawn with or null for a fill] */
  function twpRule(cells,d,through,k){
    var r=cells[0].r,th=d.th||Math.max(1,d.f/10),
      gap=Math.max(1,Math.ceil(th/2)),
      t=through?-r.asc/3-th/2:gap,out=[];
    if(d.st==='double'){
      [t,t+2*th].forEach(function(y){
        twpStrips(cells,y,y+th).forEach(function(s){out.push(twpFill(s));});});
      return [out,null];
    }
    if(!/^(dotted|dashed|wavy)$/.test(d.st)){
      twpStrips(cells,t,t+th).forEach(function(s){out.push(twpFill(s));});
      return [out,null];
    }
    var m=cells[0].m,z=Math.sqrt(Math.abs(m[0]*m[3]-m[1]*m[2]))||1,w=th*z;
    twpStrips(cells,t,t+(d.st==='wavy'?3*th:th)).forEach(function(s){
      var P=s.map(function(p){
        return [(p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2];});
      out.push(twpLine(d.st==='wavy'?twpWavy(P,w):P));
    });
    return [out,d.st==='dotted'?{w:w,dash:'0 '+twpN(2*w),cap:'round'}
      :d.st==='dashed'?{w:w,dash:twpN(3*w)+' '+twpN(2*w)}:{w:w}];
  }
  function twpWavy(P,w){
    var out=[],s=0,i=0,long=0,on=[0],step=w*0.8;
    for(i=1;i<P.length;i++){
      long+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]);on.push(long);}
    for(i=0;s<=long;s+=step){
      while(i<P.length-2&&on[i+1]<s) i++;
      var a=P[i],b=P[i+1]||a,l=(on[i+1]-on[i])||1,f=(s-on[i])/l,
        y=w*Math.sin(s/w*Math.PI/3.2);
      out.push([a[0]+(b[0]-a[0])*f-(b[1]-a[1])/l*y,
        a[1]+(b[1]-a[1])*f+(b[0]-a[0])/l*y]);
    }
    return out.length>1?out:P;
  }
  /* PURE. A path's data (M L C S Q T Z, their places whole, not steps) with
     every point where `spot` puts it, in short straight lines. What is past
     `w` along, or before 0, is cut off; `line`: it is a line, which is left
     open there. */
  function twpBent(d,spot,w,line){
    var out='',p=[0,0],p0=p,c=p,was='',off=null;
    function at(k,x,y){
      var q=spot(Math.max(0,Math.min(w,x)),y);
      out+=k+twpN(q[0])+' '+twpN(q[1]);}
    function put(k,q){
      var past=line&&(q[0]<0||q[0]>w);
      if(past){if(!off&&k==='L') at(k,q[0],q[1]);off=q;return;}
      if(off&&k==='L') at('M',off[0],off[1]);
      off=null;at(k,q[0],q[1]);
    }
    function go(P,n){
      var far=0,i,t,Q;
      function mid(q,j){
        return [Q[j][0]+(q[0]-Q[j][0])*t,Q[j][1]+(q[1]-Q[j][1])*t];}
      for(i=1;i<P.length;i++)
        far+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]);
      n=Math.max(n,Math.ceil(far/(n>1?0.06:0.12)));
      for(i=1;i<=n;i++){
        for(t=i/n,Q=P;Q.length>1;) Q=Q.slice(1).map(mid);
        put('L',Q[0]);
      }
      p=P[P.length-1];
    }
    (d.match(/[MLCSQTZ][^MLCSQTZ]*/g)||[]).forEach(function(w){
      var k=w.charAt(0),v=(w.match(/-?[\d.]+/g)||[]).map(Number),P=[p],i;
      if(k==='Z'){go([p,p0],1);if(!line) out+='Z';was='';return;}
      if(k==='M'){p=p0=[v[0],v[1]];put(k,p);was='';return;}
      if(k==='S'||k==='T') P.push(was===(k==='S'?'C':'Q')
        ?[2*p[0]-c[0],2*p[1]-c[1]]:p);
      for(i=0;i<v.length;i+=2) P.push([v[i],v[i+1]]);
      c=P[P.length-2];
      go(P,k==='L'?1:6);
      was=k==='S'?'C':k==='T'?'Q':k;
    });
    return out;
  }
  /* A highlight with a style (20d) on letters side by side: what it is on
     flat words, with every point of it where the letters have gone. Where
     they part, as on a stair, it goes on in another piece. */
  function twpHigh(cells,bg,id){
    var f=bg.f,a=hlsAll(bg.hs),all=twpEl('g'),parts=[],was=null;
    cells.forEach(function(q){
      var A=twpSpot(q,0,0),z=was&&twpSpot(was,was.w,0);
      if(!z||Math.hypot(z[0]-A[0],z[1]-A[1])>0.5*q.f) parts.push([]);
      parts[parts.length-1].push(q);was=q;});
    parts.forEach(function(c,i){
      var r=c[0].r,n=c.length,m=c[n>>1].m,at=[],w=0,g=twpEl('g'),
        cut=[i?1:bg.cut[0],i<parts.length-1?1:bg.cut[1]],
        l=cut[0]?0:a.r,e=cut[1]?0:a.r,
        z=f*Math.sqrt(Math.abs(m[0]*m[3]-m[1]*m[2]));
      c.forEach(function(q){at.push(w);w+=q.w;});
      /* (between the middles of two letters it is part one's, part the
         other's: their ends do not meet on a curve) */
      function spot(x,y){
        var X=(x-l)*f,v=y*r.h/HLS_H-r.asc,k=0,A,B,t;
        while(k<n-1&&X>at[k+1]+c[k+1].w/2) k++;
        A=twpSpot(c[k],X-at[k],v);
        t=X-at[k]-c[k].w/2;
        if(k===n-1||t<=0) return A;
        t/=(c[k].w+c[k+1].w)/2;
        B=twpSpot(c[k+1],X-at[k+1],v);
        return [A[0]+(B[0]-A[0])*t,A[1]+(B[1]-A[1])*t];
      }
      function each(s,fn){[].forEach.call(g.querySelectorAll(s),fn);}
      function set(o,at){
        Object.keys(at).forEach(function(k){o.setAttribute(k,twpN(at[k]));});}
      w=w/f+l+e;
      g.innerHTML=hlsInk(a,w,hlsInkCol(bg.hs),cut);
      each('[stroke-width]',function(o){
        set(o,{'stroke-width':o.getAttribute('stroke-width')*z});});
      each('circle',function(o){
        var q=spot(+o.getAttribute('cx'),+o.getAttribute('cy'));
        set(o,{cx:q[0],cy:q[1],r:o.getAttribute('r')*z});});
      each('linearGradient',function(o){
        var p=spot(0,HLS_H/2),q=spot(w,HLS_H/2);
        set(o,{x1:p[0],y1:p[1],x2:q[0],y2:q[1]});
        o.id=id+'-'+i;});
      each('path',function(o){
        var fill=o.getAttribute('fill')||'';
        o.setAttribute('d',twpBent(o.getAttribute('d'),spot,w,fill==='none'));
        if(/^url/.test(fill)) o.setAttribute('fill','url(#'+id+'-'+i+')');});
      all.appendChild(g);
    });
    return all;
  }
  /* A gradient across what is drawn, x0 to y1. A letter has a matrix of
     its own, so it is handed the gradient turned back by it. */
  function twpGrad(defs,id,g,e,m){
    var r=g.a*Math.PI/180,c=Math.cos(r),s=Math.sin(r),
      x=(e.x0+e.x1)/2,y=(e.y0+e.y1)/2,
      l=(Math.abs(c)*(e.x1-e.x0)+Math.abs(s)*(e.y1-e.y0))/2,
      at={id:id,gradientUnits:'userSpaceOnUse',x1:twpN(x-c*l),y1:twpN(y-s*l),
        x2:twpN(x+c*l),y2:twpN(y+s*l)};
    if(m){
      var d=(m[0]*m[3]-m[1]*m[2])||1e-6,
        n=function(v){return String(+v.toFixed(6));};
      at.gradientTransform='matrix('+[m[3]/d,-m[1]/d,-m[2]/d,m[0]/d,
        (m[2]*m[5]-m[3]*m[4])/d,(m[1]*m[4]-m[0]*m[5])/d].map(n).join(' ')+')';
    }
    var el=twpEl('linearGradient',at);
    g.s.forEach(function(q){
      el.appendChild(twpEl('stop',{offset:q[0]+'%',
        'stop-color':tokVal(q[1])}));});
    defs.appendChild(el);
    return 'url(#'+id+')';
  }
  var twpSeq=0;
  /* Drawn for a PDF. Letters filled with a gradient come out as nothing, or
     as a block of colour, in some PDF readers; there the gradient is a
     rectangle, cut to the letters' shape. (The mask's own edges are far off
     the page, as tfxOnPaper's are.) */
  var twpPaper=false;
  function twpOnPaper(root){
    twpPaper=true;
    try{
      $$('.an-arced',root).forEach(function(el){
        if(el._twp&&el.querySelector('.an-arcsvg linearGradient')) el._twp();});
    } finally{twpPaper=false;}
  }
  function twpCut(defs,id,g,fill,e,line){
    var b=(e.y1-e.y0)*0.4,at={x:twpN(e.x0-b),y:twpN(e.y0-b),
        width:twpN(e.x1-e.x0+2*b),height:twpN(e.y1-e.y0+2*b)},
      cut=twpEl('mask',{id:id,maskUnits:'userSpaceOnUse',
        x:-6000,y:-6000,width:12000,height:12000}),
      to=g.cloneNode(true);
    to.setAttribute('fill','#fff');
    to.removeAttribute('stroke');
    [g,to].forEach(function(x){[].forEach.call(x.childNodes,function(t){
      t.removeAttribute('fill');});});
    cut.appendChild(to);
    defs.appendChild(cut);
    g.parentNode.insertBefore(twpEl('rect',
      Object.assign({fill:fill,mask:'url(#'+id+')'},at)),g);
    /* (its outline is a colour, and drawn over it) */
    if(line) g.setAttribute('fill','none'); else g.remove();
  }
  function twpCase(t,how){
    return how==='uppercase'?t.toLocaleUpperCase()
      :how==='lowercase'?t.toLocaleLowerCase():t;
  }
  function twpSvg(F,out,size,k,tx){
    var id='twp'+(++twpSeq),n=0,
      svg=twpEl('svg',{'class':'an-arcsvg',viewBox:'0 0 '+twpN(size[0])+' '
        +twpN(size[1]),width:twpN(size[0]),height:twpN(size[1]),role:'img',
        'aria-label':F.words.replace(/\s+/g,' ').trim()}),
      defs=twpEl('defs'),back=twpEl('g'),parts=new Map(),edge=new Map();
    svg.appendChild(defs);svg.appendChild(back);
    if(tx.style.opacity) svg.style.opacity=tx.style.opacity;
    /* each letter drawn and the one measured, together */
    var lines=F.lines.map(function(l,i){
      return l.g.map(function(q,j){
        var p=out.lines[i].g[j];
        return {t:q.t,sp:q.sp,r:q.r,m:p.m,w:p.w,f:p.f,o:p.o};});});
    /* how far each run of gradient words goes */
    lines.forEach(function(l){l.forEach(function(q){
      var g=q.r.gel; if(!g) return;
      var e=edge.get(g);
      if(!e) edge.set(g,e={x0:Infinity,y0:Infinity,x1:-Infinity,y1:-Infinity});
      [[0,-0.8],[q.w,-0.8],[0,0.22],[q.w,0.22]].forEach(function(p){
        var s=twpSpot(q,p[0],p[1]*q.f+q.o);
        e.x0=Math.min(e.x0,s[0]);e.x1=Math.max(e.x1,s[0]);
        e.y0=Math.min(e.y0,s[1]);e.y1=Math.max(e.y1,s[1]);});});});
    function ink(r,m){
      if(!r.gel) return r.col;
      return twpGrad(defs,id+'g'+(++n),r.fx.tgr,edge.get(r.gel),m);
    }
    /* words with one shadow or glow are one group, which casts it */
    function part(r){
      var key=tfxDrop(r.fx,k),p=parts.get(key);
      if(!p){
        p={g:twpEl('g'),under:twpEl('g'),over:twpEl('g'),runs:new Map()};
        if(key) p.g.style.filter=key;
        p.g.appendChild(p.under);
        parts.set(key,p);
      }
      return p;
    }
    /* letters side by side for which `of` says the same thing */
    function runs(l,of,fn){
      var cur=[],was=null;
      l.concat([null]).forEach(function(q){
        var now=q?of(q):null;
        if(now!==was&&cur.length){if(was) fn(cur,was);cur=[];}
        was=now;if(q) cur.push(q);});
    }
    lines.forEach(function(l){
      runs(l,function(q){return q.r.bg&&q.r.bg.el;},function(c){
        var r=c[0].r;
        if(r.bg.hs){back.appendChild(twpHigh(c,r.bg,id+'h'+(++n)));return;}
        twpStrips(c,-r.asc,r.h-r.asc).forEach(function(s){
          back.appendChild(twpEl('path',{d:twpFill(s),fill:r.bg.c}));});});
      runs(l,function(q){return q.r.hoh&&q.r.hoh.el;},function(c){
        var r=c[0].r,b=r.h-r.asc;
        twpStrips(c,b-Math.max(1.5,r.hoh.f*0.06),b).forEach(function(s){
          back.appendChild(twpEl('path',{d:twpFill(s),fill:r.hoh.c}));});});
      l.forEach(function(q){
        if(q.sp||!q.t) return;
        var p=part(q.r),g=p.runs.get(q.r);
        if(!g){
          g=twpEl('g');
          q.r.font.forEach(function(f){
            if(f[1]&&!/^(normal|100%)$/.test(f[1]))
              g.style.setProperty(f[0],f[1]);});
          if(!q.r.gel) g.setAttribute('fill',q.r.col);
          if(q.r.fx.tol){
            g.setAttribute('stroke',tokVal(q.r.fx.tol.c));
            g.setAttribute('stroke-width',twpN(q.r.fx.tol.w*k));
          }
          if(q.r.op<1) g.setAttribute('opacity',twpN(q.r.op));
          p.runs.set(q.r,g);p.g.appendChild(g);
        }
        var t=twpEl('text',{transform:'matrix('+q.m.map(twpN).join(' ')+')'});
        if(q.r.gel) t.setAttribute('fill',ink(q.r,q.m));
        t.textContent=twpCase(q.t,q.r.caps);
        g.appendChild(t);
      });
      [0,1].forEach(function(through){
        var word=through?'line-through':'underline';
        function has(q){
          return q.r.line.filter(function(d){
            return d.k.indexOf(word)>=0;})[0];}
        runs(l,function(q){var d=has(q);return d&&d.el;},function(c){
          var d=has(c[0]),r=c[0].r,rule=twpRule(c,d,through,k),
            col=r.gel&&TWP_CLEAR.test(d.c)?ink(r):d.c;
          rule[0].forEach(function(data){
            var at=rule[1]?{d:data,fill:'none',stroke:col,
              'stroke-width':twpN(rule[1].w)}:{d:data,fill:col};
            if(rule[1]&&rule[1].dash) at['stroke-dasharray']=rule[1].dash;
            if(rule[1]&&rule[1].cap) at['stroke-linecap']=rule[1].cap;
            part(r)[through?'over':'under']
              .appendChild(twpEl('path',at));});});
      });
    });
    if(twpPaper) parts.forEach(function(p){p.runs.forEach(function(g,r){
      if(r.gel) twpCut(defs,id+'c'+(++n),g,ink(r),edge.get(r.gel),r.fx.tol);
    });});
    parts.forEach(function(p,key){
      p.g.appendChild(p.over);
      /* one shadow for all of them is the drawing's own */
      if(key&&parts.size===1&&!back.firstChild){
        p.g.style.filter='';svg.style.filter=key;}
      svg.appendChild(p.g);
    });
    return svg;
  }
  /* shaped words drawn again: their own words, or a typeface, have come */
  function twpAgain(root){
    [].forEach.call((root||document).querySelectorAll('.an-text'),function(el){
      if(el._twp&&el.isConnected&&!el.contains(document.activeElement))
        el._twp();});
  }
  function twpBoot(){
    if(document.fonts&&document.fonts.addEventListener)
      document.fonts.addEventListener('loadingdone',function(){twpAgain();});
  }
