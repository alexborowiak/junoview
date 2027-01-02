/* 48q-marks.js: marks drawn on an object to point it out.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Marks ----
     Something drawn on an object to point it out, on a click of its own: a
     circle round it, a line under some of its words, a highlighter over
     them. A mark is a pen drawing (k 'draw', 10) that arrives with the Draw
     effect, so it prints, exports, undoes and moves in the click order as
     any object does. What makes it a mark is `mk`, what it was drawn for:

       f    which mark it is, one of MARKS
       on   the oid of the object it is on, or a list of them for one mark
            round several
       t    [from, to], the words marked, counted as mkUnits counts them,
            `w`, the words themselves, and `k`, the piece they are in, of a
            box that arrives in pieces
       c    [row, column, row, column], the cells of a table marked
       r    [x, y, w, h], the part marked, in shares of the object's box
       p    [x, y, w, h], where the mark itself was put by hand, in the same
            shares
       b    [x, y, w, h], where it was last drawn, in per cent of the page
       d    the side it is on, or comes from: l, r, t or b
       stay how many clicks it is there for: 0, or left out, is to the end of
            the slide
       n    what its unevenness is drawn from, so it is the same each time

     With none of t, c and r it is on the whole object, and on a text box
     that means its words.
     mkDraw draws one and mkFollow keeps each where its object is. */
  var MARKS=[
    /* id, its name, what a list calls one, what it does, its colour */
    ['circle','Circle','Circle','Draw a circle round the object','@warm'],
    ['under','Underline','Underline','Draw a line under the object','@warm'],
    ['hl','Highlight','Highlight','Run a highlighter over the object','#ffd43b'],
    ['box','Box','Box','Draw a box round the object','@warm'],
    ['arrow','Arrow','Arrow','Draw an arrow to the object','@warm'],
    ['brace','Bracket','Bracket','Draw a bracket along one side','@warm'],
    ['rays','Look here','Rays','Draw short lines all round the object','@warm'],
    ['tick','Tick','Tick','Put a tick beside the object','@calm'],
    ['wrong','Wrong','Cross','Put a small cross beside the object','@warm'],
    ['strike','Strike out','Line through','Draw a line through the object','@warm'],
    ['cross','Cross out','Crossing out','Draw a big cross over the object','@warm'],
    ['scrib','Scribble out','Scribble','Scribble over the object','@warm']];
  function mkDef(f){
    return MARKS.filter(function(m){return m[0]===f;})[0]||null;}
  /* the sides a mark can be on, or none */
  function mkSides(f){return /^(arrow|brace|tick|wrong)$/.test(f);}
  /* a drawing that is a mark, and is on something */
  function mkOf(a){
    var m=a&&a.k==='draw'&&a.mk;
    return m&&typeof m==='object'&&mkDef(m.f)?m:null;
  }
  function mkIds(m){
    return (Array.isArray(m.on)?m.on:[m.on]).filter(function(x){
      return typeof x==='string'&&x;});
  }
  /* ---- how each is drawn ----
     PURE. In a unit that is the same across and down, a hundredth of the
     page's height. `R` is what is marked, [{x, y, w, h}]: a box for each
     line of words, with the other words round them (`n`, see mkNear), or one
     for an object. `o`: {W: how wide the page is, line: they are lines of words,
     d: the side, n: the seed}. Returns
     {s: its strokes, [{p: [[x, y], ...], w: [pressure, ...]}], t: how thick
     a highlighter's are}. */
  function mkDraw(f,R,o){
    var W=o.W,H=100,out=[],thick=0;
    var seed=Math.imul((o.n|0)+1,2654435761)|0;
    function rnd(){
      seed=(seed+0x6D2B79F5)|0;
      var r=Math.imul(seed^(seed>>>15),1|seed);
      r=(r+Math.imul(r^(r>>>7),61|r))^r;
      return ((r^(r>>>14))>>>0)/4294967296;
    }
    function off(a){return (rnd()*2-1)*a;}
    function clamp(v,lo,hi){return Math.max(lo,Math.min(hi,v));}
    /* a slow unevenness along a stroke, never more than `amp` */
    function wave(amp,k){
      var a=rnd()*6.283,b=rnd()*6.283,c=k*(1.3+rnd()*0.6);
      return function(t){
        return amp*(0.62*Math.sin(6.283*k*t+a)+0.38*Math.sin(6.283*c*t+b));};
    }
    /* how hard the pen is pressed along a stroke: down, across, and lifted
       away. 0.5 is the line's own thickness. */
    function press(n,lift){
      var v=wave(0.05,1.2),w=[],i,t;
      for(i=0;i<n;i++){
        t=n>1?i/(n-1):0;
        w.push(+((0.54+v(t))*(0.62+0.38*Math.min(1,t/0.1))
          *(1-(lift==null?0.55:lift)*Math.max(0,1-(1-t)/0.18))).toFixed(3));
      }
      return w;
    }
    function put(p,lift){out.push({p:p,w:press(p.length,lift)});}
    /* a line drawn by hand from a to b, bowed to one side */
    function line(a,b,bow,amp){
      var dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,p=[],i,t,q;
      var n=clamp(Math.round(L/4),5,16),v=wave(amp,0.7);
      for(i=0;i<n;i++){
        t=i/(n-1);q=bow*Math.sin(Math.PI*t)+v(t)*Math.sin(Math.PI*t);
        p.push([a[0]+dx*t-dy/L*q,a[1]+dy*t+dx/L*q]);
      }
      return p;
    }
    /* evenly spaced along a path of many points */
    function even(P,n){
      var len=[0],i,j=1,out2=[],d,t;
      for(i=1;i<P.length;i++) len.push(len[i-1]
        +Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));
      for(i=0;i<n;i++){
        d=len[len.length-1]*i/(n-1);
        while(j<len.length-1&&len[j]<d) j++;
        t=len[j]>len[j-1]?(d-len[j-1])/(len[j]-len[j-1]):0;
        out2.push([P[j-1][0]+(P[j][0]-P[j-1][0])*t,
          P[j-1][1]+(P[j][1]-P[j-1][1])*t]);
      }
      return out2;
    }
    var U=R.reduce(function(u,q){
      var x=Math.min(u.x,q.x),y=Math.min(u.y,q.y);
      return {x:x,y:y,w:Math.max(u.x+u.w,q.x+q.w)-x,
        h:Math.max(u.y+u.h,q.y+q.h)-y};},R[0]);
    var cx=U.x+U.w/2,cy=U.y+U.h/2,last=R[R.length-1];
    /* Something round a box: half its width and its height, and how square
       it is. A true ellipse round a line of words is far too wide, so the
       longer the box the squarer. It stays on the page. */
    function round(pad){
      var lo=Math.max(0.5,Math.min(U.w,U.h)),k=Math.max(U.w,U.h)/lo;
      var e=(o.line?2.7:2.2)+Math.min(1.8,0.25*(k-1)),g=Math.pow(2,1/e)*(o.line?0.97:0.95);
      function half(s,c,S){
        var a=s/2*g+pad,room=Math.min(c,S-c)-0.7;
        return room>=s/2?Math.min(a,room):Math.min(a,s/2+pad);
      }
      return {a:half(U.w,cx,W),b:half(U.h,cy,H),e:e};
    }
    function onRound(q,t,far){
      var c=Math.cos(t),s=Math.sin(t);
      return [cx+(q.a+far)*(c<0?-1:1)*Math.pow(Math.abs(c),2/q.e),
        cy+(q.b+far)*(s<0?-1:1)*Math.pow(Math.abs(s),2/q.e)];
    }
    /* the other words round the ones that are marked, and the page's room */
    var N={l:0,r:0,t:R[0].n&&R[0].n.t,b:last.n&&last.n.b},
      room={r:W-U.x-U.w,l:U.x,t:U.y,b:H-U.y-U.h};
    R.forEach(function(q){
      if(!q.n) return;
      N.l=Math.max(N.l,U.x-q.x+q.n.l);
      N.r=Math.max(N.r,q.x+q.w+q.n.r-U.x-U.w);});
    /* no other words on that side, for `k` over them or under */
    function free(d,k){
      return d==='l'||d==='r'?N[d]<0.8*last.h:N[d]==null||N[d]>=k;}
    /* The side it is on: the one asked for, or one with room and no other
       words in the way */
    function side(){
      if(/^[lrtb]$/.test(o.d||'')) return o.d;
      var k=f==='arrow'?9:f==='brace'?3:7,c;
      function ok(d){return free(d,k)&&room[d]>=k;}
      if(f==='brace') return o.line&&R.length===1||U.w>2.2*U.h
        ?ok('b')||!ok('t')?'b':'t':ok('r')||!ok('l')?'r':'l';
      c=['r','l','t','b'].filter(ok);
      /* a tick in the middle of many words is after the whole line */
      if(f!=='arrow') return c[0]
        ||(last.x+last.w+(last.n?last.n.r:0)+k>W&&U.x>k?'l':'r');
      /* an arrow comes from where there is most, and rather through other
         lines than along its own */
      if(!c.length) c=last.n?['t','b']:['r','l','t','b'];
      return c.reduce(function(a,b){
        return room[b]*(/[tb]/.test(b)?0.9:1)
          >room[a]*(/[tb]/.test(a)?0.9:1)+4?b:a;});
    }
    /* the square a tick or a small cross is drawn in, beside it. Beside
       some of a line's words is clear of the rest. */
    function beside(){
      var q=o.line?last:U,d=side(),n=q.n||{l:0,r:0};
      var s=o.line?clamp(q.h*1.05,3.2,10):clamp(Math.min(U.w,U.h)*0.3,4,11);
      var x=d==='l'?q.x-n.l-s-1.4:d==='r'?q.x+q.w+n.r+1.4
        :q.x+q.w/2-s/2;
      var y=d==='t'?U.y-s-1:d==='b'?U.y+U.h+1:q.y+q.h/2-s/2;
      return {x:clamp(x,0.8,W-s-0.8),y:clamp(y,0.8,H-s-0.8),s:s};
    }
    if(f==='circle'){
      var q=round(o.line?0.7:1.3),dense=[],i,t,D=300;
      var from=-1.2+off(0.18),over=0.5+off(0.14);
      var gap=clamp(0.07*Math.min(q.a,q.b),0.45,1.5);
      var v=wave(clamp(0.014*(q.a+q.b),0.12,0.8),0.8);
      var tilt=Math.min(0.045,0.9/q.a);
      for(i=0;i<=D;i++){
        t=i/D;
        var z=onRound(q,from-(6.2832+over)*t,gap*(0.55-t*1.1)+v(t));
        dense.push([z[0],z[1]-(z[0]-cx)*tilt]);
      }
      put(even(dense,clamp(Math.round((q.a+q.b)*1.15),24,60)));
    } else if(f==='under'){
      R.forEach(function(q){
        var y=q.y+(o.line?q.h*0.95:q.h+1),s=off(0.25)-0.12;
        put(line([q.x-0.3,y-s],[q.x+q.w+0.6,y+s],
          clamp(q.w*0.008,0.08,0.4),clamp(q.w*0.01,0.1,0.45)));});
    } else if(f==='strike'){
      R.forEach(function(q){
        var y=q.y+q.h*(o.line?0.56:0.5),s=clamp(q.w*0.012,0.15,1.2);
        put(line([q.x-0.8,y+s+off(0.1)],[q.x+q.w+0.9,y-s+off(0.1)],
          off(0.3),clamp(q.w*0.008,0.08,0.4)));});
    } else if(f==='hl'){
      if(!o.line){
        var rows=[];
        R.forEach(function(q){
          var n=Math.max(1,Math.round(q.h/9)),h=q.h/n*1.08;
          for(var j=0;j<n;j++)
            rows.push({x:q.x,y:q.y+q.h/n*j-h*0.04,w:q.w,h:h});});
        R=rows;
      }
      R.forEach(function(q){
        thick=Math.max(thick,q.h*(o.line?0.84:1));});
      R.forEach(function(q,j){
        var y=q.y+q.h*(o.line?0.53:0.5),e=o.line?q.h*0.16:0.4;
        var a=[q.x-e+off(0.15),y+off(0.12)],b=[q.x+q.w+e+off(0.15),y+off(0.12)];
        /* a real one goes over a tall thing there and back */
        var p=line(!o.line&&j%2?b:a,!o.line&&j%2?a:b,off(0.06),0.06);
        var k=q.h*(o.line?0.84:1)/thick;
        out.push(k>0.88?{p:p}:{p:p,w:p.map(function(){
          return +((k-0.35)/1.3).toFixed(3);})});
      });
    } else if(f==='box'){
      var pd=o.line?0.8:1.3;
      var X0=Math.max(0.6,U.x-pd),X1=Math.min(W-0.6,U.x+U.w+pd);
      var Y0=Math.max(0.6,U.y-pd*(o.line?0.35:1)),
        Y1=Math.min(H-0.6,U.y+U.h+pd*(o.line?0.35:1));
      var C=[[X0-0.5,Y0+0.1],[X1+off(0.3),Y0+off(0.3)],
        [X1+off(0.3),Y1+off(0.3)],[X0+off(0.3),Y1+off(0.3)],
        [X0+0.1,Y0-1]],path=[];
      for(var c=0;c<4;c++){
        var A=C[c],B=C[c+1],L=Math.hypot(B[0]-A[0],B[1]-A[1])||1;
        /* a corner is turned in less than half a unit */
        var u=Math.min(0.45,L/4),ux=(B[0]-A[0])/L*u,uy=(B[1]-A[1])/L*u;
        var seg=line(c?[A[0]+ux,A[1]+uy]:A,c<3?[B[0]-ux,B[1]-uy]:B,
          off(clamp(L*0.006,0.05,0.35)),clamp(L*0.006,0.05,0.3));
        path=path.concat(seg);
        if(c<3) path.push([B[0],B[1]]);
      }
      put(path,0.4);
    } else if(f==='cross'){
      var ix=Math.min(U.w*0.03,1),iy=Math.min(U.h*0.03,1),bw=
        clamp(Math.hypot(U.w,U.h)*0.012,0.1,1);
      put(line([U.x+ix,U.y+iy],[U.x+U.w-ix,U.y+U.h-iy],bw,bw*0.6));
      put(line([U.x+U.w-ix,U.y+iy],[U.x+ix,U.y+U.h-iy],bw,bw*0.6));
    } else if(f==='scrib'){
      (o.line?R:[U]).forEach(function(q){
        var top=q.y+q.h*(o.line?0.16:0.04),low=q.y+q.h*(o.line?0.92:0.96);
        var step=Math.max(o.line?clamp(q.h*0.36,0.8,2.4)
          :clamp(q.h*0.1,1.4,4.5),q.w/40),p=[],x=q.x-0.3,up=0;
        while(x<q.x+q.w+0.3){
          p.push([x+off(step*0.18)+(up?step*0.55:0),
            (up?top:low)+off((low-top)*0.06)]);
          x+=step/2*(1+off(0.12));up=1-up;
        }
        put(p,0.3);
      });
    } else if(f==='tick'){
      var s=beside(),T=[[0,0.58],[0.16,0.72],[0.33,0.94],[0.36,0.94],
        [0.5,0.62],[0.7,0.3],[1,0]];
      out.push({p:T.map(function(q){
          return [s.x+(q[0]+off(0.015))*s.s,s.y+(q[1]+off(0.015))*s.s];}),
        w:[0.36,0.56,0.72,0.68,0.54,0.42,0.18]});
    } else if(f==='wrong'){
      var g=beside(),m=g.s*0.09;
      put(line([g.x+m,g.y+m],[g.x+g.s-m,g.y+g.s-m],g.s*0.05,0.05));
      put(line([g.x+g.s-m,g.y+m*0.7],[g.x+m,g.y+g.s-m*1.2],g.s*0.05,0.05));
    } else if(f==='arrow'){
      var d=side(),k=clamp((d==='r'?W-U.x-U.w:d==='l'?U.x
        :d==='t'?U.y:H-U.y-U.h)-2,6,19);
      var tip=d==='r'?[U.x+U.w+1.1,cy]:d==='l'?[U.x-1.1,cy]
        :d==='t'?[cx,U.y-0.9]:[cx,U.y+U.h+0.9];
      /* it comes in at a slant, and turns to face what it points at */
      var way=d==='r'?0:d==='l'?Math.PI:d==='t'?-Math.PI/2:Math.PI/2;
      var lean=(d==='r'||d==='b'?-1:1)*(0.52+off(0.06));
      /* (the other way at the edge of the page, or under other words) */
      if(/[tb]/.test(d)?tip[0]+k*0.5>W-1
        :tip[1]-k*0.5<1||!free('t',9)&&free('b',9)) lean=-lean;
      var tail=[clamp(tip[0]+Math.cos(way+lean)*k,0.8,W-0.8),
        clamp(tip[1]+Math.sin(way+lean)*k,0.8,H-0.8)];
      var mid=[tip[0]+Math.cos(way)*k*0.55,tip[1]+Math.sin(way)*k*0.55];
      var P=[],w=wave(0.1,0.8);
      for(var h1=0;h1<=9;h1++){
        var t1=h1/9,m1=1-t1;
        P.push([m1*m1*tail[0]+2*m1*t1*mid[0]+t1*t1*tip[0]+w(t1)*m1,
          m1*m1*tail[1]+2*m1*t1*mid[1]+t1*t1*tip[1]+w(t1)*m1]);
      }
      put(P,0);
      var at=Math.atan2(P[7][1]-tip[1],P[7][0]-tip[0]),l=clamp(k*0.24,1.9,4);
      var a1=at+0.5+off(0.05),a2=at-0.5+off(0.05);
      out.push({p:[[tip[0]+Math.cos(a1)*l,tip[1]+Math.sin(a1)*l],
          [tip[0]+Math.cos(a1)*l*0.45,tip[1]+Math.sin(a1)*l*0.45],tip,
          [tip[0]+Math.cos(a2)*l*0.45,tip[1]+Math.sin(a2)*l*0.45],
          [tip[0]+Math.cos(a2)*l,tip[1]+Math.sin(a2)*l]],
        w:[0.4,0.52,0.56,0.5,0.32]});
    } else if(f==='brace'){
      var e=side(),flat=e==='t'||e==='b',S=flat?U.w:U.h;
      var dp=clamp(S*0.09,1.5,3.6),vv=wave(Math.min(0.14,dp*0.05),0.9);
      var K=[[0,0],[0.02,0.3],[0.055,0.46],[0.13,0.51],[0.3,0.5],[0.42,0.53],
        [0.475,0.7],[0.5,1],[0.525,0.7],[0.58,0.53],[0.7,0.5],[0.87,0.51],
        [0.945,0.46],[0.98,0.3],[1,0]];
      put(K.map(function(q){
        var a=q[0]*S,b=0.7+q[1]*dp+vv(q[0]);
        return e==='r'?[U.x+U.w+b,U.y+a]:e==='l'?[U.x-b,U.y+a]
          :e==='b'?[U.x+a,U.y+U.h+b]:[U.x+a,U.y-b];}),0.3);
    } else if(f==='rays'){
      var y=round(o.line?1.1:1.9),ring=[],b;
      for(b=0;b<=240;b++) ring.push(onRound(y,-1.5708+6.2832*b/240,0));
      var many=clamp(Math.round((y.a+y.b)*4/8),8,18);
      var len=clamp(Math.min(U.w,U.h)*0.14+1.6,2.3,4.8),can={};
      /* none of them through the words beside it or on the next line */
      ['l','r','t','b'].forEach(function(d){can[d]=free(d,len+1);});
      if(!can.l&&!can.r&&!can.t&&!can.b) can.t=can.b=true;
      if(!can.l&&!can.r&&!(can.t&&can.b)) many=Math.round(many*1.6);
      even(ring,many+1).slice(0,many).forEach(function(q,j){
        /* they fan out: straight up over its middle, leaning at its ends */
        var nx=(q[0]-cx)/y.a,ny=(q[1]-cy)/y.b;
        var L=Math.hypot(nx,ny)||1,z=len*(j%2?0.66:1)*(1+off(0.08));
        nx/=L;ny/=L;
        if(!can[q[1]<U.y+0.06*U.h?'t':q[1]>U.y+0.94*U.h?'b'
          :nx<0?'l':'r']) return;
        out.push({p:[q,[q[0]+nx*z*0.5,q[1]+ny*z*0.5],
          [q[0]+nx*z,q[1]+ny*z]],w:[0.78,0.66,0.4]});
      });
    }
    return {s:out,t:thick};
  }
  /* ---- what a mark is on ----
     Objects are told apart by oid, which a slide keeps to itself, and are
     named here by their place in s.annots, as everywhere. */
  function mkHosts(s,a){
    var m=mkOf(a),ids=m?mkIds(m):[],out=[];
    if(ids.length) ((s&&s.annots)||[]).forEach(function(x,i){
      if(x&&x!==a&&ids.indexOf(x.oid)>=0&&!mkOf(x)) out.push(i);});
    return out;
  }
  /* the marks on an object */
  function mkOn(s,a){
    var out=[];
    if(a&&a.oid) ((s&&s.annots)||[]).forEach(function(x,i){
      var m=mkOf(x);
      if(m&&mkIds(m).indexOf(a.oid)>=0) out.push(i);});
    return out;
  }
  /* These objects and the marks that are on nothing else. What is copied,
     deleted, hidden or sent to another slide takes its marks with it. */
  function mkWith(s,idxs){
    var out=idxs.slice();
    ((s&&s.annots)||[]).forEach(function(x,i){
      if(!mkOf(x)||out.indexOf(i)>=0) return;
      var h=mkHosts(s,x);
      if(h.length&&h.every(function(j){return idxs.indexOf(j)>=0;}))
        out.push(i);
    });
    return out;
  }
  /* These objects without the marks that go where the rest of them take
     them, for what moves or lines up a selection. */
  function mkFree(s,idxs){
    return idxs.filter(function(i){
      var a=((s&&s.annots)||[])[i],h=mkOf(a)?mkHosts(s,a):[];
      return !(h.length&&h.every(function(j){return idxs.indexOf(j)>=0;}));});
  }
  /* PURE. These copies without the marks that came with what they are on:
     what was copied, to anything that asks what kind of thing it is. */
  function mkApart(list){
    return list.filter(function(a){
      var m=mkOf(a),on=m?mkIds(m):[];
      return !(on.length&&on.every(function(q){
        return list.some(function(x){return x&&x!==a&&x.oid===q;});}));});
  }
  /* the slide an object is on */
  function mkSlide(a){
    return [pres.slides[cur]].concat(pres.slides||[]).filter(function(s){
      return s&&(s.annots||[]).indexOf(a)>=0;})[0]||null;
  }
  /* PURE. What a mark is on by the names it has now: `was` is {old: new} */
  function mkRetie(a,was){
    var m=mkOf(a); if(!m) return;
    var on=mkIds(m).map(function(q){return was[q]||q;});
    m.on=on.length>1?on:on[0];
  }
  /* PURE. A mark without what was worked out from what it is on, for undo:
     how it was drawn, and its place as how far it is from there */
  function mkBare(a){
    var m=mkOf(a),b=m&&m.b,o;
    if(!m) return a;
    o=Object.assign({},a,{mk:Object.assign({},m)});
    ['pts','pw','more','rot','sw'].forEach(function(k){delete o[k];});
    ['b','q','s','t','k','w'].forEach(function(k){delete o.mk[k];});
    ['x','y','w','h'].forEach(function(k,i){
      o[k]=b?+((+a[k]||0)-b[i]).toFixed(2):0;});
    o.rot=+((+a.rot||0)-(m.q||0)).toFixed(1);
    o.sw=m.f!=='hl'?a.sw:m.s?+((+a.sw||0)/m.s).toFixed(2):1;
    return o;
  }
  /* what a list says of it: "Circle on Revenue" */
  function mkName(s,a){
    var on=mkWhat(s,mkHosts(s,a),a.mk);
    return mkDef(a.mk.f)[2]+(on?' on '+on:'');
  }
  /* what a mark is on, or a focus (15): the objects `h`, or its words, its
     cells or its part of the one */
  function mkWhat(s,h,m){
    var w=String(m.t&&m.w||'').replace(/\s+/g,' ').trim();
    var on=h.length>1?h.length+' objects':h.length?itemLabel(s,h[0]):'';
    return w?'\u201c'+labelCut(w,24)+'\u201d':!on?''
      :m.c?'cells of '+on:m.r?'part of '+on:on;
  }
  /* ---- when a mark is there ----
     It arrives on a click of its own, and is not there before what it is on
     is, nor after. */
  /* {a mark's place, or an object's and which of its focuses or its moves,
     or that it is what turns: [[the place of what it is on, which piece of
     it]]}, for tlMarks. Objects that move as one are on one list. */
  function mkTies(s){
    var out={},one={};
    ((s&&s.annots)||[]).forEach(function(a,i){
      var h=mkOf(a)?mkHosts(s,a):[];
      if(h.length) out[i]=h.map(function(j){return [j,a.mk.k|0];});
      if(a&&a.focus) animFocuses(a).forEach(function(q){
        out[i+'/'+q.j]=[[i,q.f.k|0]];});
      if(a&&a.paths) animPaths(a).forEach(function(q){
        var g=q.p.g,l=g?one[g]||(one[g]=[]):[];
        l.push([i,0]);out[i+'/path/'+q.j]=l;});
      if(a&&(a.states||a.k==='flip')) out[i+'/turn']=[[i,0]];});
    return out;
  }
  /* before an undo step: every mark, focus and move of the slide on a click
     it can have */
  function mkSettle(){
    var s=pres&&pres.slides&&pres.slides[cur],on,tl,to;
    if(s) mopLate(s);
    on=s?mkTies(s):{};
    if(!Object.keys(on).length) return;
    tl=timelineOf(s);to=tlMarks(tl,on);
    if(JSON.stringify(tl)!==JSON.stringify(to)) timelineWrite(s,to);
  }
  /* The stop it goes at. `own`: what its own way out says, null for none */
  function mkOutStop(s,a,own){
    var m=mkOf(a),at=own,st,c,h;
    if(!m) return at;
    function sooner(v){if(v!=null&&(at==null||v<at)) at=v;}
    if(+m.stay>0&&a.anim){
      st=slideBuildSteps(s).map[a.anim.order||0];
      if(st!=null){
        c=flipPlan(s).stop[st];
        sooner(stopClicks(s,c==null?st:c,+m.stay));
      }
    }
    h=mkHosts(s,a).map(function(i){return animOutStop(s,s.annots[i]);});
    if(h.length&&h.every(function(v){return v!=null;}))
      sooner(Math.max.apply(null,h));
    return at;
  }
  function mkShows(s,a){
    var h=mkOf(a)?mkHosts(s,a):[];
    return !h.length||h.some(function(i){
      var x=s.annots[i];
      return !x.hide&&stepShows(s,x);});
  }
  /* what moves an object along a path: its own, or, for a mark, those of
     the one object it is on */
  function mkRider(s,i){
    var a=(s.annots||[])[i],h=a&&!a.paths&&mkOf(a)?mkHosts(s,a):[];
    return h.length===1&&s.annots[h[0]].paths?h[0]:i;
  }
  /* ---- where that is ----
     Read off the page as it is drawn, in mkDraw's unit. */
  /* The characters a text box shows, [{n, a, b, c, p}]: a node, from where
     to where in it, the character, and `p` on the first of a paragraph after
     another. A formula is one, typeset or not, so a count made while the
     words are typed holds when they are drawn. */
  function mkUnits(tx){
    var out=[],para=0;
    function put(q){
      if(para&&out.length) q.p=1;
      para=0;out.push(q);
    }
    (function walk(n){
      [].forEach.call(n.childNodes,function(c){
        if(c.nodeType===3){
          var t=c.nodeValue,f=texFind(t),i=0;
          while(i<t.length){
            if(f.length&&f[0].at===i){
              put({n:c,a:i,b:f[0].end,c:'\ufffc'});
              i=f.shift().end;
            } else {put({n:c,a:i,b:i+1,c:t.charAt(i)});i++;}
          }
        } else if(c.nodeType===1){
          var own=/^(p|div|br|li|ul|ol|h[1-6]|pre|blockquote|t[rdh])$/i
            .test(c.nodeName);
          if(own) para=1;
          if(/^mjx-container$/i.test(c.nodeName)) put({n:c,c:'\ufffc'});
          else walk(c);
          if(own) para=1;
        }
      });
    })(tx);
    return out;
  }
  function mkText(u){return u.map(function(q){return q.c;}).join('');}
  /* the boxes the characters i to j are in on the screen, one for a line */
  function mkLines(u,i,j){
    var raw=[],out=[],r=document.createRange(),z;
    while(i<j&&/\s/.test(u[i].c)) i++;
    while(j>i&&/\s/.test(u[j-1].c)) j--;
    for(;i<j;i=z+1){
      z=i;
      if(u[i].n.nodeType===1){
        /* a formula on a line of its own is in a box as wide as the line */
        raw.push((u[i].n.querySelector('mjx-math')||u[i].n)
          .getBoundingClientRect());
        continue;
      }
      while(z+1<j&&u[z+1].n===u[i].n) z++;
      r.setStart(u[i].n,u[i].a);r.setEnd(u[i].n,u[z].b);
      raw=raw.concat([].slice.call(r.getClientRects()));
    }
    raw.filter(function(q){return q.width>0&&q.height>0;})
      .sort(function(p,q){return p.top-q.top||p.left-q.left;})
      .forEach(function(q){
        var l=out.filter(function(o){
          var by=Math.min(o.b,q.bottom)-Math.max(o.t,q.top);
          return by>=0.5*Math.min(o.b-o.t,q.height)
            &&q.left-o.r<2*q.height&&o.l-q.right<2*q.height;})[0];
        if(!l) out.push({l:q.left,r:q.right,t:q.top,b:q.bottom});
        else {l.l=Math.min(l.l,q.left);l.r=Math.max(l.r,q.right);
          l.t=Math.min(l.t,q.top);l.b=Math.max(l.b,q.bottom);}
      });
    return out;
  }
  /* PURE. The other words round some of a text's, `q` the box of theirs on
     one line and `all` the text's lines: {l, r: how much more of its line
     there is before it and after it, t, b: the gap to the line over it and
     to the one under it, left out where there is none}. `dot`: a list's dot
     or number is before that line. */
  function mkNear(q,all,dot){
    var n={l:0,r:0};
    all.forEach(function(l){
      var by=Math.min(l.y+l.h,q.y+q.h)-Math.max(l.y,q.y);
      if(by>0.5*Math.min(l.h,q.h)){
        n.l=Math.max(n.l,q.x-l.x);n.r=Math.max(n.r,l.x+l.w-q.x-q.w);
        return;
      }
      if(l.x>q.x+q.w||l.x+l.w<q.x) return;
      var k=l.y<q.y?'t':'b',g=Math.max(0,k==='t'?q.y-l.y-l.h:l.y-q.y-q.h);
      if(n[k]==null||g<n[k]) n[k]=g;
    });
    if(dot) n.l+=1.3*q.h;
    return n;
  }
  /* What a mark is on: {W: how wide the page is, o: the box of the object
     (or of them all), R: what is marked, line, hair: how far off its place a
     mark may be (mkPlace), turn: how far the object is turned}. {gone: 1}
     when it was on words, or cells, that are not there any more, with `off`
     when they are only not in this step of the object, and null when there is
     nothing to go by. `write`: the words are kept up with (mkFind, 48q2),
     those of `a.of` if the mark stands for a focus. */
  function mkBoxes(layer,s,a,write){
    var m=a.mk,lr=layer.getBoundingClientRect(),hs=mkHosts(s,a);
    if(!hs.length||!(lr.width>0&&lr.height>0)) return null;
    var K=100/lr.height,W=lr.width*K,R=[],line=0,turn=0,O=null,gone=0,off=0,
      soft=0;
    var over=/^(under|hl|strike|scrib)$/.test(m.f);
    function join(u,q){
      if(!u) return {x:q.x,y:q.y,w:q.w,h:q.h};
      var x=Math.min(u.x,q.x),y=Math.min(u.y,q.y);
      return {x:x,y:y,w:Math.max(u.x+u.w,q.x+q.w)-x,
        h:Math.max(u.y+u.h,q.y+q.h)-y};
    }
    var ok=hs.every(function(i){
      var h=s.annots[i],bx=annotBoxPct(layer,s,i),mine=[],isLine=0;
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(!bx) return false;
      if(m.c||annotMeasured(h,el)) soft=1;
      /* on its way in or out, or moving in the editor, it is not where it
         will be (one that is turning into its next step is: 47g) */
      if(el&&(/\b(an-pv|an-anim-|mop-going\b)/.test(el.className)
         ||el.hasAttribute('data-fx')||el._mopTr)) return false;
      var mv=el&&el._mop?mopNow(el):null,mx=mv?mv[0]*W/100:0,my=mv?mv[1]:0;
      if(mv&&!annotMeasured(h,el)) mx=my=0;
      var o={x:bx.l*W/100-mx,y:bx.t-my,w:(bx.r-bx.l)*W/100,h:bx.b-bx.t};
      if(h.crop&&!m.r){
        var c=h.crop;
        if(!c.path&&!c.shape) o={x:o.x+o.w*(+c.l||0)/100,
          y:o.y+o.h*(+c.t||0)/100,w:o.w*(1-((+c.l||0)+(+c.r||0))/100),
          h:o.h*(1-((+c.t||0)+(+c.b||0))/100)};
      }
      O=join(O,o);
      if(hs.length===1) turn=turnOf(h);
      if(mv){mx=mv[0]*W/100;my=mv[1];}
      function seen(l){
        return {x:(l.l-lr.left)*K-mx,y:(l.t-lr.top)*K-my,
          w:(l.r-l.l)*K,h:(l.b-l.t)*K};}
      /* a turned box is read as if it were straight */
      function straight(fn){
        var was=el.style.transform;
        if(turnOf(h)) el.style.transform='none';
        try{return fn();}finally{if(turnOf(h)) el.style.transform=was;}
      }
      if(m.r&&hs.length===1)
        mine.push({x:o.x+m.r[0]*o.w,y:o.y+m.r[1]*o.h,w:m.r[2]*o.w,
          h:m.r[3]*o.h});
      else if(m.c&&h.k==='table'&&el){
        straight(function(){
          for(var y=m.c[0];y<=m.c[2];y++){
            var row=null;
            for(var x=m.c[1];x<=m.c[3];x++){
              /* (one a merged cell covers is that) */
              var g=tableMergeAt(h,y,x),
                td=el.querySelector('[data-r="'+(g?g.r:y)
                  +'"][data-c="'+(g?g.c:x)+'"]');
              if(!td) continue;
              var tr=td.getBoundingClientRect(),q=[];
              /* the words in it, unless it is the cell that is marked */
              if(!/^(hl|box|brace)$/.test(m.f)){
                var u=mkUnits(td);q=mkLines(u,0,u.length);}
              (q.length?q:[{l:tr.left,r:tr.right,t:tr.top,b:tr.bottom}])
                .forEach(function(z){row=join(row,seen(z));});
            }
            if(row) mine.push(row);
          }});
        if(!mine.length){gone=1;return true;}
        if(m.f!=='hl'&&m.f!=='strike') mine=[mine.reduce(join,null)];
      } else if(h.k==='text'&&el&&(m.t||over||h.maths||!fxFace(h))){
        var tx=el.querySelector('.an-tx');
        if(tx) straight(function(){
          var u=mkUnits(tx),at=[0,u.length];
          if(m.t&&!h.maths){
            at=mkFind(layer,h,m,u,tx.isContentEditable,write,a.of||m);
            if(!at||at[1]<=at[0]){gone=1;off=at?0:1;return;}
            if(write&&at[2]){
              var pe=u[at[1]-1].n;
              pe=(pe.nodeType===1?pe:pe.parentNode).closest('[data-part]');
              pe=pe&&tx.contains(pe)?+pe.getAttribute('data-part')||0:0;
              if(pe) m.k=pe; else delete m.k;
            }
          }
          mine=mkLines(u,at[0],at[1]).map(seen);
          isLine=h.maths?0:1;
          /* some of its words, and the others round them */
          if(m.t&&isLine&&/^(arrow|brace|rays|tick|wrong)$/.test(m.f)){
            var all=mkLines(u,0,u.length).map(seen);
            var dots=[].map.call(tx.querySelectorAll('[data-list]'),
              function(p){return seen({t:p.getBoundingClientRect().top}).y;});
            mine.forEach(function(q){
              q.n=mkNear(q,all,dots.some(function(y){
                return Math.abs(q.y-y)<0.6*q.h;}));});
          }
        });
        if(gone) return true;
      }
      if(!mine.length) mine.push(o);
      if(hs.length>1) mine=[mine.reduce(join,null)];
      else line=isLine;
      R=R.concat(mine);
      return true;
    });
    return gone?{gone:1,off:off}:ok&&R.length
      ?{W:W,o:O,R:R,line:line,hair:soft?Math.max(0.2,1.5*K):0.02,turn:turn}
      :null;
  }
  /* ---- a mark as the pen drawing it is ----
     PURE. Its box in per cent of the page, and its strokes in shares of
     that. A highlighter's box is as tall as its ink; none is too thin to
     take hold of. */
  function mkShape(d,W){
    var l=1e9,t=1e9,r=-1e9,b=-1e9,half=(d.t||0)/2;
    d.s.forEach(function(q){q.p.forEach(function(p){
      l=Math.min(l,p[0]);r=Math.max(r,p[0]);
      t=Math.min(t,p[1]-half);b=Math.max(b,p[1]+half);});});
    if(r-l<1){l-=(1-(r-l))/2;r=l+1;}
    if(b-t<1){t-=(1-(b-t))/2;b=t+1;}
    function n(v,k){return +v.toFixed(k);}
    return {b:[n(l/W*100,3),n(t,3),n((r-l)/W*100,3),n(b-t,3)],
      s:d.s.map(function(q){
        var o={pts:q.p.map(function(p){
          return [n((p[0]-l)/(r-l),4),n((p[1]-t)/(b-t),4)];})};
        if(q.w) o.pw=q.w;
        return o;}),
      /* brushLook's highlighter is three times as thick as its line */
      sw:d.t?n(d.t*7.2/3,2):0};
  }
  /* where a box is once it has turned with what it is on */
  function mkTurned(b,o,deg,W){
    if(!deg) return b;
    var t=deg*Math.PI/180,c=Math.cos(t),n=Math.sin(t);
    var x=(b[0]+b[2]/2)*W/100-o.x-o.w/2,y=b[1]+b[3]/2-o.y-o.h/2;
    return [((x*c-y*n)+o.x+o.w/2)/W*100-b[2]/2,x*n+y*c+o.y+o.h/2-b[3]/2,
      b[2],b[3]];
  }
  /* What has to change for a mark to be where its object is: {b, g, turn},
     {gone: 1}, or null when it is there already. One put somewhere by hand
     keeps that place on the object instead (`p`). `at`: where it is drawn.
     Undefined when there is nothing to go by. Words, and a box as tall as
     what is in it, are a hair off in a window of another size: letters are
     whole pixels tall and an edge is one wide at any zoom. The mark on them
     stays. A hair by hand is one: the object is then where the mark was, and
     not where it is now. */
  function mkPlace(layer,s,a,write,at){
    var m=a.mk,B=mkBoxes(layer,s,a,write),g=null,b;
    if(!B||B.gone) return B||undefined;
    var W=B.W,o=B.o,ap=anchorPos(a,a.w,a.h);
    var cur=at||[ap.x,ap.y,+a.w||0,+a.h||0];
    function off(u,v){
      return u.reduce(function(n,x,j){
        return Math.max(n,Math.abs(x-v[j])*(j%2?1:W/100));},0);}
    var moved=write&&m.b&&off(cur,m.b)>0.004;
    if(m.p) b=[(o.x+m.p[0]*o.w)/W*100,o.y+m.p[1]*o.h,
      m.p[2]*o.w/W*100,m.p[3]*o.h];
    else {
      g=mkShape(mkDraw(m.f,B.R,{W:W,line:B.line,d:m.d,n:m.n}),W);
      b=g.b;
    }
    b=mkTurned(b,o,B.turn,W).map(function(v){return +v.toFixed(3);});
    if(m.b&&off(cur,b)<=B.hair&&(!moved||off(cur,b)<=off(m.b,b))
       &&B.turn===(m.q||0)){
      if(moved) m.b=cur;            /* it was taken along */
      return null;
    }
    if(moved){
      var un=mkTurned(cur,o,-B.turn,W);
      m.p=[(un[0]*W/100-o.x)/o.w,(un[1]-o.y)/o.h,un[2]*W/100/o.w,un[3]/o.h]
        .map(function(v){return +v.toFixed(5);});
      m.b=cur;
      return null;
    }
    return {b:b,g:g,turn:B.turn};
  }
  /* `q` (mkPlace) as the object has it */
  function mkTake(a,q){
    var m=a.mk,g=q.g;
    anchorSet(a,q.b[0],q.b[1],q.b[2],q.b[3]);
    a.w=q.b[2];a.h=q.b[3];
    m.b=q.b.slice();
    if(q.turn!==(m.q||0)){
      var r=((+a.rot||0)+q.turn-(m.q||0)+720)%360;
      if(r) a.rot=+r.toFixed(2); else delete a.rot;
      if(q.turn) m.q=q.turn; else delete m.q;
    }
    if(!g) return;
    a.pts=g.s[0].pts;
    if(g.s[0].pw) a.pw=g.s[0].pw; else delete a.pw;
    if(g.s.length>1) a.more=g.s.slice(1); else delete a.more;
    if(g.sw){
      /* a highlighter is as thick as what it is on, or as that times what
         it was made since */
      if(m.s&&a.sw&&a.sw!==m.s) m.z=+((m.z||1)*a.sw/m.s).toFixed(3);
      a.brush='hl';
      a.sw=m.s=+(g.sw*(m.z||1)).toFixed(2);
    }
  }
  /* Only the strokes of a mark take a press in the editor, or it would be
     over what it is on. They are thin, so each has a wider one under it
     that is not seen (deck.css, .mk-hit). */
  function mkSvg(a,layer,s){
    var svg=drawFreeSvg(a,layer,s);
    if(mode==='edit') drawStrokes(a).forEach(function(q){
      var p=document.createElementNS(SVGNS,'path');
      p.setAttribute('d',drawPathD(q.pts));
      p.setAttribute('class','mk-hit');
      p.setAttribute('vector-effect','non-scaling-stroke');
      svg.insertBefore(p,svg.firstChild);
    });
    return svg;
  }
  function mkPaint(layer,s,i,a){
    var el=layer.querySelector('.an-draw[data-idx="'+i+'"]');
    if(!el) return;
    var p=anchorPos(a,a.w,a.h),old=el.querySelector('svg.an-shape-svg');
    el.style.left=p.x+'%';el.style.top=p.y+'%';
    el.style.width=a.w+'%';el.style.height=a.h+'%';
    if(a.rot||el.style.transform)
      el.style.transform=a.rot?'rotate('+a.rot+'deg)':'';
    el.style.display='';
    if(old) el.replaceChild(mkSvg(a,layer,s),old);
    el._mk=[p.x,p.y,a.w,a.h];
  }
  /* ---- Following ----
     After a slide is drawn, and as an object is dragged or typed in: each
     mark where its object is now. In the editor the mark itself is changed.
     In a show, where the words can be another size, and in a small picture
     of an object that has steps, only what is drawn of it is. A mark whose
     object has gone is a drawing like any other. */
  function mkFollow(layer,s){
    var an=(s&&s.annots)||[],todo=[],on=[],lost=false;
    if(!layer||!mkAny(s)) return;
    var here=!!stage&&stage.contains(layer),pic=mode==='edit'&&!here;
    var may=mode==='edit'&&here?liveUpkeep():0,write=may>0;
    an.forEach(function(a,i){
      if(focusWords(a)&&on.indexOf(a)<0) on.push(a);
      if(!mkOf(a)) return;
      var h=mkHosts(s,a);
      if(!h.length){if(write) delete a.mk;return;}
      /* a thumbnail is as it is kept, but for what is not lit in it */
      if(pic&&!h.some(function(j){return stpOf(an[j])!==an[j];})) return;
      h.forEach(function(j){if(on.indexOf(an[j])<0) on.push(an[j]);});
      var el=layer.querySelector('.an-draw[data-idx="'+i+'"]');
      if(!el) return;
      var q=mkPlace(layer,s,a,write,write?null:el._mk);
      if(q) todo.push([a,i,q,el]);
      else if(el._mkOff){el.style.display='';el._mkOff=0;}
    });
    todo.forEach(function(t){
      var a=t[0],q=t[2],el=t[3],go=el._mkGo;
      if(q.gone&&el._mkOff&&go) return;     /* on its way out */
      el._mkOff=q.gone;el._mkGo=null;
      if(go) go.cancel();
      if(q.gone){
        el.style.display='none';
        if(!q.off) lost=true;
        return;
      }
      if(!write) a=Object.assign({},a,{mk:Object.assign({},a.mk)});
      mkTake(a,q);
      mkPaint(layer,s,t[1],a);
    });
    if(!write){
      if(layer._mopc) mkAlong(layer,s,layer._mopc);
      return;
    }
    an.forEach(function(a){if(mkOf(a)) mkHome(layer,s,a);});
    if(todo.length) histDrawn=true;
    if(focusKeep(layer,s,true).length) lost=true;
    on.forEach(function(h){
      if(h.k!=='text') return;
      var tx=layer.querySelector('.an-item[data-idx="'+an.indexOf(h)
        +'"] .an-tx');
      if(tx) mkSay(layer,h,mkRead(mkUnits(tx)),tx.isContentEditable);
    });
    if(lost&&may>1) mkSweepSoon(layer,s);
  }
  /* ...once what is being changed is on the page, for what changes it with
     no slide drawn: typing, a slider, a colour */
  /* is there anything on a slide that is on something else, or its words? */
  function mkAny(s){
    return ((s&&s.annots)||[]).some(function(a){
      return mkOf(a)||focusWords(a);});}
  var mkSoonT=0;
  function mkSoon(){
    var s=mode==='edit'&&pres&&pres.slides?pres.slides[cur]:null;
    if(mkSoonT||!s||!mkAny(s)) return;
    mkSoonT=requestAnimationFrame(function(){
      mkSoonT=0;
      var l=stage&&stage.querySelector('.annot-layer');
      if(l&&l._paintSlide&&l._paintSlide===pres.slides[cur])
        mkFollow(l,l._paintSlide);});
  }
  /* ...and once a slide's first equations are typeset, which waits for
     MathJax to be there: what is marked is measured */
  function mkMaths(layer,s){
    if(!mkAny(s)&&!(s.annots||[]).some(function(a){return a&&a.focus;}))
      return;
    Promise.resolve(typeset(layer)).then(function(){
      if(!layer.isConnected||layer._paintSlide!==s) return;
      mkFollow(layer,s);
      if(mode==='view') focusPaint(layer,s,focusOff(layer));});
  }
  /* A mark on words that were deleted goes with them, once the box they
     were in is left. It is no step of its own to undo: the one that took
     the words brings both back. */
  function mkSweepSoon(layer,s){
    setTimeout(function(){
      if(mode!=='edit'||pres.slides[cur]!==s||!layer.isConnected) return;
      if(liveTextEditable()) return;
      var an=s.annots||[],gone=an.filter(function(a){
        var q=mkOf(a)&&mkBoxes(layer,s,a,false);
        return q&&q.gone&&!q.off;}),off=focusKeep(layer,s,false);
      if(!gone.length&&!off.length) return;
      off.reverse().forEach(function(q){focusDrop(q.a,q.j);});
      mkDrop(s,gone);
      markDirty(true);
      renderAnnots(layer,s);paintSel(layer);
    },0);
  }
  /* objects taken off a slide, and the selection and the arrows' ties with
     what is left */
  function mkDrop(s,list){
    var was=s.annots,ends=tiedEnds(s);
    function to(i){return typeof i==='number'?s.annots.indexOf(was[i]):i;}
    s.annots=was.filter(function(a){return list.indexOf(a)<0;});
    retieAfter(s,was,ends);
    selSet=selSet.map(to).filter(function(i){return i!==-1;});
    selAnnot=to(selAnnot);
    if(selAnnot===-1) selAnnot=selSet.length?selSet[selSet.length-1]:null;
  }
  /* ---- A new one ----
     Marks that go on each thing by itself. The rest go round them all. */
  function mkEach(f){return /^(under|hl|strike|scrib|cross|tick|wrong)$/.test(f);}
  /* the last mark of the presentation like it (or like it in how it is
     drawn), whose colour and thickness the next one has */
  function mkLike(f){
    var was=null,hl=f==='hl';
    [].concat(pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        var m=mkOf(a);
        if(!m||(m.f==='hl')!==hl) return;
        if(m.f===f) was=a;
        else if(!was&&mkDef(m.f)[4]===mkDef(f)[4]&&!hl) was=a;});});
    return was;
  }
  /* Marks for what is picked, as objects that are on no slide yet: `t` is
     {s, idxs, t, c, r}, the slide, the places of the objects on it and the
     words, cells or part of the one of them (mkPick, 48r). */
  function mkNew(f,t){
    var like=mkLike(f);
    return (mkEach(f)?t.idxs.map(function(i){return [i];}):[t.idxs])
      .map(function(set){
        var on=set.map(function(i){
          var h=t.s.annots[i];
          if(!h.oid) h.oid=mintOid();
          return h.oid;});
        var a={k:'draw',x:0,y:0,w:1,h:1,pts:[[0,0],[1,1]],
          color:like&&like.color||mkDef(f)[4],
          mk:{f:f,on:on.length>1?on:on[0],n:Math.floor(Math.random()*997)}};
        if(like&&like.sw!=null&&f!=='hl') a.sw=like.sw;
        else if(f!=='hl') a.sw=4;
        else a.brush='hl';
        if(like&&like.mk.z) a.mk.z=like.mk.z;
        if(like&&like.mk.stay) a.mk.stay=like.mk.stay;
        if(set.length===1) ['t','c','r'].forEach(function(k){
          if(t[k]) a.mk[k]=t[k].slice();});
        if(a.mk.t) a.mk.w=t.w||'';
        a.anim={type:'draw',order:0};
        a.oid=mintOid();
        return a;
      });
  }
  /* PURE. How long a mark takes to draw: longer for a pen that goes further,
     though a long line is drawn faster. `asp`: the page, across over down */
  function mkLong(a,asp){
    var n=0;
    drawStrokes(a).forEach(function(q){
      q.pts.forEach(function(p,i){
        if(i) n+=Math.hypot((p[0]-q.pts[i-1][0])*a.w*asp,
          (p[1]-q.pts[i-1][1])*a.h);});});
    return Math.round(Math.max(0.3,Math.min(2.2,0.22+0.062*Math.sqrt(n)))
      *100)/100;
  }
  /* The copies of marks are on the copies of what they were on. One copied
     without that is a drawing of its own. Before they are on the slide. */
  function mkCopies(copies,s){
    if(!copies.some(mkOf)) return;
    var has={},to={};
    ((s&&s.annots)||[]).forEach(function(a){if(a&&a.oid) has[a.oid]=1;});
    copies.forEach(function(cp){
      if(!cp.oid||mkOf(cp)) return;
      var was=cp.oid;
      if(has[was]) cp.oid=mintOid();
      to[was]=cp.oid;
    });
    copies.forEach(function(cp){
      var m=mkOf(cp); if(!m) return;
      var on=mkIds(m).map(function(q){return to[q];}).filter(Boolean);
      if(!on.length){delete cp.mk;return;}
      m.on=on.length>1?on:on[0];
      delete m.b;                /* the copy is put somewhere else */
    });
  }
