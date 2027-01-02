/* 47g-item-morph.js: one drawing of an equation, or of a shape, turning into
   another.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- One equation or shape into another ----
     The object as it is drawn at one step goes in, and as it is drawn at
     the next, and what comes out plays the way between them. An object is
     its outline, if it has one, and its symbols: the letters, digits, signs
     and rules of an equation, the words in a shape. The outline is bent
     from the one into the other. A symbol that both have travels from its
     old place to its new one; what only one has comes or goes with the
     symbols it stood beside.

     Which symbol is which is what they look like, not where they are (as
     Manim's TransformMatchingTex has it), the longest run of them first, so
     a term that crosses the equals sign is seen to cross it.

     Both functions are carried into an exported page as text (htmlPlayer),
     so each uses nothing from this closure, and has no "<" followed by "/".

     itemTween is the arithmetic, on plain lists: a test calls it
     (tests/test_item_steps.py). itemMorph reads the lists off the drawings
     and draws them again a frame at a time.

     A drawing is

       {box: {x, y, l, t, w, h, r}, op, parts, leaves}

     the box by its middle and its turn, and everything in it, its own left
     and top too, measured from that middle, before the turn. `parts` is the
     outline, as the pieces it is painted in: {r: [{p: [[x, y], ...], o: is
     it open}], f: the fill's [r, g, b, a], l: the line's, sw, dash, j: [its
     corners, how sharp they may be, its ends], x: is the fill a gradient, a
     pattern or a picture, e: how far past the outline the fill is seen: a
     box has it under all of its line, which may be clear or in dashes}. A
     leaf is one symbol: {t: what it is, c: its kind (a letter, n digit, r
     relation such as "=", o another sign, w word, l rule, b what is behind
     words, m a list's bullet or number), x, y, w, h, col, op}.

     `flow` is chartTween's: this change goes on from one before (1), one
     goes on from it (2), or both (3). */
  function itemTween(A,B,flow){
    function mix(a,b,k){return a+(b-a)*k;}
    function ramp(p,a,b){return Math.max(0,Math.min(1,(p-a)/(b-a)));}
    function ease(p){
      if(!flow) return p<0.5?4*p*p*p:1-Math.pow(2-2*p,3)/2;
      var q=p*p,c=q*p;
      return 3*q-2*c+(flow&1?c-2*q+p:0)+(flow&2?c-q:0);
    }
    /* between two colours; one that is not there is the other, clear */
    function hue(a,b,k){
      if(!a&&!b) return null;
      a=a||[b[0],b[1],b[2],0];b=b||[a[0],a[1],a[2],0];
      var al=mix(a[3],b[3],k);
      return [0,1,2].map(function(i){
        return al>0?mix(a[i]*a[3],b[i]*b[3],k)/al:b[i];}).concat(al);
    }

    /* ---- which symbol becomes which ----
       As [which of a, which of b, the first pair of the run it is in]. */
    function pairs(a,b){
      var ia=[],ib=[],ma=[],mb=[];
      a.forEach(function(q,i){(q.c==='m'?ma:ia).push(i);});
      b.forEach(function(q,i){(q.c==='m'?mb:ib).push(i);});
      var got=alike(ia.map(function(i){return a[i];}),
        ib.map(function(i){return b[i];})).map(function(p){
        return [ia[p[0]],ib[p[1]],p[2]];});
      /* A bullet goes with the word after it. A number stays, whatever is
         behind it now, and so does a bullet with new words. */
      var by={},ua={},ub={};
      got.forEach(function(p){by[p[0]]=p[1];});
      [1,0].forEach(function(words){ma.forEach(function(i){
        var j=mb.filter(function(j){
          return !ub[j]&&a[i].t===b[j].t&&(!words||by[i+1]===j+1);})[0];
        if(ua[i]||j==null) return;
        ua[i]=ub[j]=1;got.push([i,j,got.length]);
      });});
      return got;
    }
    function alike(a,b){
      var ua=[],ub=[],out=[],n={a:{},b:{}};
      /* what a run of them is worth: "the" is a sign, as "+" is, and "="
         is what the two sides of a line are read from */
      function worth(q){
        return q.c==='w'?(q.t.length>5?3:1):{a:3,r:3,n:2}[q.c]||1;}
      a.forEach(function(q){n.a['$'+q.t]=(n.a['$'+q.t]||0)+1;});
      b.forEach(function(q){n.b['$'+q.t]=(n.b['$'+q.t]||0)+1;});
      function same(i,j){
        return i<a.length&&j<b.length&&!ua[i]&&!ub[j]&&a[i].t===b[j].t;}
      /* every run of symbols that both have and nothing has yet claimed */
      function runs(){
        var all=[],was=[],i,j;
        for(i=0;i<a.length;i++){
          var row=[];
          for(j=0;j<b.length;j++){
            row[j]=same(i,j)?((j&&was[j-1])||0)+1:0;
            if(!row[j]||same(i+1,j+1)) continue;
            var r={i:i-row[j]+1,j:j-row[j]+1,n:row[j],w:0};
            for(var q=0;q<r.n;q++) r.w+=worth(a[r.i+q]);
            r.far=Math.abs(r.i/a.length-r.j/b.length);
            all.push(r);
          }
          was=row;
        }
        return all.sort(function(x,y){return y.w-x.w||x.far-y.far;});
      }
      function crosses(r){
        return out.some(function(p){return (p[0]<r.i)!==(p[1]<r.j);});}
      function every(r,fn){
        for(var q=0;q<r.n;q++) if(!fn(r.i+q,r.j+q,q)) return false;
        return true;}
      function free(r){
        return every(r,function(i,j){return !ua[i]&&!ub[j];});}
      function only(i){
        var t='$'+a[i].t;return n.a[t]===1&&n.b[t]===1;}
      /* a sign or a digit by itself says little about where it came from:
         it stays where it is among the rest, or is the only one there is */
      function fits(r){
        return r.w>=(r.n>1?4:3)||!crosses(r)||(r.n===1&&only(r.i));}
      /* The heaviest run is taken, and then the heaviest of what is left.
         What is left of a run weighs less than all of it did, so the runs
         are counted again only when that could be the next one. */
      function take(){
        var some=false,least=0,past=[];
        runs().some(function(r){
          if(r.w<=least) return true;
          if(!free(r)){least=r.w-1;return false;}
          if(!fits(r)){
            /* it may leave one that does */
            if(r.n>1&&!every(r,function(i){return !only(i);})) past.push(r);
            return false;
          }
          every(r,function(i,j,q){
            ua[i]=ub[j]=1;
            return out.push([i,j,out.length-q]);});
          some=true;
          return !past.every(free);
        });
        return some;
      }
      while(take());
      return out;
    }
    function leaves(a,b){
      var got=pairs(a,b),out=[],ofA={},ofB={},way={};
      function dx(p){return b[p[1]].x-a[p[0]].x;}
      function dy(p){return b[p[1]].y+b[p[1]].h/2-a[p[0]].y-a[p[0]].h/2;}
      got.forEach(function(p){ofA[p[0]]=p;ofB[p[1]]=p;});
      /* A run that changes sides with something goes round it: over it, or
         under what goes over it. The one that ends higher goes over. */
      function firsts(){
        return got.filter(function(p,i){
          return p[2]===i&&a[p[0]].c!=='m';});}
      firsts().sort(function(p,q){
        return Math.abs(dy(q))-Math.abs(dy(p))||Math.abs(dx(q))-Math.abs(dx(p));
      }).forEach(function(p){
        var met=firsts().filter(function(q){
          return (p[0]<q[0])!==(p[1]<q[1]);}),up=dy(p)>b[p[1]].h/4?-1:1;
        if(!met.some(function(q){return Math.abs(dx(q))<=Math.abs(dx(p));}))
          return;
        way[p[2]]=met.some(function(q){return way[q[2]]===up;})?-up:up;
      });
      got.forEach(function(p){
        var u=a[p[0]],v=b[p[1]],rule=v.c==='l'||v.c==='b';
        var up=way[p[2]]&&Math.abs(dy(p))<1.5*v.h
          ?0.6*way[p[2]]*Math.max(u.h,v.h):0;
        out.push({s:1,i:p[1],at:function(k){
          var o={x:mix(u.x,v.x,k),
            y:mix(u.y,v.y,k)-up*Math.sin(Math.PI*k),
            sx:1,sy:1,op:mix(u.op,v.op,k),col:hue(u.col,v.col,k)};
          if(rule){o.w=mix(u.w,v.w,k);o.h=mix(u.h,v.h,k);}
          else {
            if(u.w>0&&v.w>0) o.sx=mix(u.w/v.w,1,k);
            if(u.h>0&&v.h>0) o.sy=mix(u.h/v.h,1,k);
            /* one that is all height, or all width, keeps its shape */
            if(!(u.w>0&&v.w>0)) o.sx=o.sy;
          }
          return o;
        }});
      });
      /* what comes or goes keeps to the nearest symbol that stays; a word,
         to the nearest on its line */
      function beside(i,list,of){
        var q=list[i],line=/[wmb]/.test(q.c);
        function near(j){
          return of[j]&&!(line&&Math.abs(list[j].y-q.y)>q.h/2)?of[j]:null;}
        for(var d=1;d<list.length;d++){
          var p=near(i-d)||near(i+d);
          if(p) return [dx(p),dy(p)];
        }
        return [0,0];
      }
      function lone(list,of,s){
        list.forEach(function(q,i){
          if(of[i]) return;
          var by=beside(i,list,of),rule=q.c==='l';
          out.push({s:s,i:i,at:function(k,p){
            var t=s?k-1:k,f=s?ramp(p,0.5,1):1-ramp(p,0,0.45);
            var o={x:q.x+by[0]*t,y:q.y+by[1]*t,sx:1,sy:1,op:q.op*f,
              col:q.col};
            if(rule){           /* a rule is drawn from its middle out */
              o.w=q.w*f;o.h=q.h;o.x+=(q.w-o.w)/2;o.op=f>0?q.op:0;}
            return o;
          }});
        });
      }
      lone(a,ofA,0);lone(b,ofB,1);
      return out;
    }

    /* ---- one outline into another ----
       Two of as many points go point by point: a shape made longer, a
       rectangle whose corners are rounded until it is an ellipse. Any other
       two are walked round at an even pace, as they are in a square, from
       the points that lie nearest each other, and every corner of either is
       a point of what is drawn, so that each end is exactly the outline it
       is. */
    function area(p){
      return p.reduce(function(n,a,i){
        var b=p[(i+1)%p.length];return n+a[0]*b[1]-b[0]*a[1];},0)/2;}
    function walk(p,shut,by){    /* [[x, y, how far along: 0 to 1], ...] */
      var len=0,q=shut?p.concat([p[0]]):p,m=by||p;
      if(shut) m=m.concat([m[0]]);
      var out=q.map(function(a,i){
        if(i) len+=Math.sqrt(Math.pow(m[i][0]-m[i-1][0],2)
          +Math.pow(m[i][1]-m[i-1][1],2));
        return [a[0],a[1],len];});
      return out.map(function(a,i){
        return [a[0],a[1],len?a[2]/len:i/(out.length-1||1)];});
    }
    function along(w,t,shut){
      if(shut) t-=Math.floor(t);
      var lo=0,hi=w.length-1;
      while(hi-lo>1){var m=(lo+hi)>>1;if(w[m][2]<=t) lo=m;else hi=m;}
      var a=w[lo],b=w[hi]||a,d=b[2]-a[2],k=d>0?ramp(t,a[2],b[2]):0;
      return [mix(a[0],b[0],k),mix(a[1],b[1],k)];
    }
    /* there and back again: a line as an outline with nothing in it */
    function round(p){
      return p.concat(p.slice(1,-1).reverse());}
    function flat(p){            /* in a box of its own, 1 by 1 */
      var x=p.map(function(q){return q[0];}),y=p.map(function(q){return q[1];});
      var l=Math.min.apply(null,x),t=Math.min.apply(null,y),
        w=Math.max.apply(null,x)-l||1,h=Math.max.apply(null,y)-t||1;
      return p.map(function(q){return [(q[0]-l)/w,(q[1]-t)/h];});
    }
    function ring(a,b){
      var shut=!(a.o&&b.o),pa=a.p,pb=b.p,best=null,tries=[],i;
      if(shut){
        if(a.o) pa=round(pa);
        if(b.o) pb=round(pb);
        var turn=area(pa)*area(pb);
        if(turn<0||a.o||b.o) tries.push([pb.slice().reverse()]);
        if(turn>=0||a.o||b.o) tries.push([pb]);
      } else tries=[[pb],[pb.slice().reverse()]];
      if(pa.length===pb.length&&!a.o===!b.o){
        var u=flat(pa),n=u.length;
        tries.forEach(function(q){
          var v=flat(q[0]);
          for(i=0;i<(shut?n:1);i++){
            var gap=0;
            for(var j=0;j<n;j++) gap+=Math.pow(u[j][0]-v[(j+i)%n][0],2)
              +Math.pow(u[j][1]-v[(j+i)%n][1],2);
            if(!best||gap<best.gap-1e-9) best={gap:gap,p:q[0],u:i};
          }
        });
        return {o:!shut,at:function(k){return pa.map(function(q,i){
          var w=best.p[(i+best.u)%n];
          return [mix(q[0],w[0],k),mix(q[1],w[1],k)];});}};
      }
      var fa=walk(flat(pa),shut),N=36;
      tries.forEach(function(q){
        var fb=walk(flat(q[0]),shut),from=[0];
        if(shut){
          fb.forEach(function(v){from.push(v[2]);});
          for(i=1;i<N;i++) from.push(i/N);
        }
        from.forEach(function(u){
          var far=0;
          for(var j=0;j<N;j++){
            var t=j/(shut?N:N-1),x=along(fa,t,shut),y=along(fb,t+u,shut);
            far+=Math.pow(x[0]-y[0],2)+Math.pow(x[1]-y[1],2);
          }
          if(!best||far<best.far-1e-9) best={far:far,p:q[0],u:u};
        });
      });
      var wa=walk(pa,shut,flat(pa)),wb=walk(best.p,shut,flat(best.p)),ts=[];
      wa.forEach(function(v){ts.push(v[2]);});
      wb.forEach(function(v){
        var t=v[2]-best.u;ts.push(shut?t-Math.floor(t):t);});
      ts.sort(function(x,y){return x-y;});
      ts=ts.filter(function(t,i){return !i||t-ts[i-1]>1e-7;});
      if(shut&&ts[ts.length-1]>1-1e-7) ts.pop();
      var ends=ts.map(function(t){
        return [along(wa,t,shut),along(wb,t+best.u,shut)];});
      return {o:!shut,at:function(k){return ends.map(function(e){
        return [mix(e[0][0],e[1][0],k),mix(e[0][1],e[1][1],k)];});}};
    }
    /* a ring only one of them has opens from its own middle, or closes to
       it */
    function alone(r,s){
      var x=0,y=0,n=r.p.length;
      r.p.forEach(function(q){x+=q[0]/n;y+=q[1]/n;});
      return {o:r.o,at:function(k){
        var g=s?k:1-k;
        return r.p.map(function(q){
          return [x+(q[0]-x)*g,y+(q[1]-y)*g];});}};
    }
    function size(r){var w=walk(r.p,!r.o),n=0;
      w.forEach(function(q,i){if(i) n+=Math.sqrt(Math.pow(q[0]-w[i-1][0],2)
        +Math.pow(q[1]-w[i-1][1],2));});
      return n;}
    function rings(a,b){
      function big(l){return l.slice().sort(function(x,y){
        return size(y)-size(x);});}
      var p=big(a),q=big(b),out=[];
      for(var i=0;i<Math.max(p.length,q.length);i++)
        out.push(p[i]&&q[i]?ring(p[i],q[i]):p[i]?alone(p[i],0)
          :alone(q[i],1));
      return out;
    }
    function boxAt(k){
      var a=A.box,b=B.box,d=((b.r-a.r)%360+540)%360-180,o={r:a.r+d*k};
      ['x','y','l','t','w','h'].forEach(function(q){o[q]=mix(a[q],b[q],k);});
      return o;
    }
    /* how solid a picture is that is `k` of what is seen, under a colour
       that is the rest of it: the two are never both half gone */
    function share(k,c){return k>0?k/(1-(c?c[3]:0)*(1-k)):0;}
    function parts(a,b){
      var left={a:a.slice(),b:b.slice()},out=[];
      function pick(of){
        var i=0;
        while(left.a.filter(of).length&&left.b.filter(of).length&&i++<999){
          var u=left.a.filter(of)[0],v=left.b.filter(of)[0];
          left.a.splice(left.a.indexOf(u),1);
          left.b.splice(left.b.indexOf(v),1);
          both(u,v);
        }
      }
      function both(u,v){
        var g=rings(u.r,v.r);
        out.push({a:a.indexOf(u),b:b.indexOf(v),at:function(k,p){
          return {r:g.map(function(r){return {o:r.o,p:r.at(k)};}),
            f:hue(u.x?null:u.f,v.x?null:v.f,k),l:hue(u.l,v.l,k),
            sw:mix(u.l?u.sw:0,v.l?v.sw:0,k),e:mix(u.e||0,v.e||0,k),
            dash:p<0.5?u.dash:v.dash,
            j:p<0.5?u.j:v.j,op:1,
            xa:u.x?share(1-k,v.x?null:v.f):0,
            xb:v.x?share(k,u.x?null:u.f):0};
        }});
      }
      function one(u,s){
        var own=(s?B:A).box;
        out.push({a:s?-1:a.indexOf(u),b:s?b.indexOf(u):-1,at:function(k,p){
          var c=boxAt(k),sx=c.w/(own.w||1),sy=c.h/(own.h||1),
            f=s?ramp(p,0.55,1):1-ramp(p,0,0.45);
          return {r:u.r.map(function(r){return {o:r.o,p:r.p.map(function(q){
              return [q[0]*sx,q[1]*sy];})};}),
            f:u.x?null:u.f,l:u.l,sw:u.sw,e:u.e||0,dash:u.dash,j:u.j,op:f,
            xa:!s&&u.x?1:0,xb:s&&u.x?1:0};
        }});
      }
      pick(function(q){return !!(q.f||q.x);});    /* a face with a face */
      pick(function(q){return !(q.f||q.x);});     /* a line with a line */
      pick(function(){return true;});
      left.a.forEach(function(u){one(u,0);});
      left.b.forEach(function(u){one(u,1);});
      /* in the order they are painted */
      return out.sort(function(x,y){
        return (x.b<0?x.a:x.b)-(y.b<0?y.a:y.b);});
    }
    return {ease:ease,box:boxAt,
      op:function(k){return mix(A.op,B.op,k);},
      parts:parts(A.parts||[],B.parts||[]),
      leaves:leaves(A.leaves||[],B.leaves||[]),
      pairs:pairs};
  }

  /* The drawing. `el` is the object as it comes to rest, on the slide
     already; `olds` is what it was before, one for each change, each a
     drawing of the object by itself or a function that gives one. `ms`: how
     long each change takes. `at`: how far into them, milliseconds.

     It is played in an overlay inside `el`, so that whatever moves, turns
     or fades the object goes on doing it. The object is only hidden: when
     the overlay is taken away it is there as it was. */
  function itemMorph(el,olds,ms,at,TWEEN){
    var doc=el.ownerDocument,W=doc.defaultView||window,layer=el.parentNode;
    var NS='http://www.w3.org/2000/svg',MANY=420;
    var pen=doc.createElement('canvas').getContext('2d');
    function css(n){return W.getComputedStyle(n);}
    function px(v){v=parseFloat(v);return isFinite(v)?v:0;}
    function hue(c){             /* a colour as [r, g, b, a], or null */
      c=String(c||'');
      if(!c||c==='none'||c==='transparent'||/^url/.test(c)) return null;
      var n=c.match(/-?[\d.]+(?:e-?\d+)?%?/g)||[],v=null;
      if(/^rgb/.test(c)&&n.length>2) v=n.map(parseFloat);
      else if(/^color\(srgb /.test(c)&&n.length>2)
        v=n.map(function(q,i){return i<3?parseFloat(q)*255:parseFloat(q);});
      else if(pen){
        pen.clearRect(0,0,1,1);pen.fillStyle='#000';pen.fillStyle=c;
        pen.fillRect(0,0,1,1);
        var d=pen.getImageData(0,0,1,1).data;
        v=[d[0],d[1],d[2],d[3]/255];
      }
      if(!v) return null;
      if(v[3]==null) v[3]=1;
      return v[3]>0?v.slice(0,4):null;
    }
    function rgba(c){
      return 'rgba('+Math.round(c[0])+','+Math.round(c[1])+','
        +Math.round(c[2])+','+(+c[3].toFixed(3))+')';}

    /* ---- an outline, out of a path ---- */
    function arc(x0,y0,rx,ry,tilt,big,way,x,y,put){
      var f=tilt*Math.PI/180,c=Math.cos(f),s=Math.sin(f);
      rx=Math.abs(rx);ry=Math.abs(ry);
      if(!rx||!ry){put(x,y);return;}
      var ux=(c*(x0-x)+s*(y0-y))/2,uy=(c*(y0-y)-s*(x0-x))/2;
      var l=ux*ux/(rx*rx)+uy*uy/(ry*ry);
      if(l>1){rx*=Math.sqrt(l);ry*=Math.sqrt(l);}
      var q=Math.sqrt(Math.max(0,(rx*rx*ry*ry-rx*rx*uy*uy-ry*ry*ux*ux)
        /(rx*rx*uy*uy+ry*ry*ux*ux||1)))*(big===way?-1:1);
      var kx=q*rx*uy/ry,ky=-q*ry*ux/rx;
      var a=Math.atan2((uy-ky)/ry,(ux-kx)/rx),
        b=Math.atan2((-uy-ky)/ry,(-ux-kx)/rx),d=b-a;
      if(way&&d<0) d+=2*Math.PI;
      if(!way&&d>0) d-=2*Math.PI;
      var n=Math.max(4,Math.ceil(Math.abs(d)*16));
      for(var i=1;i<=n;i++){
        var t=a+d*i/n,px2=kx+rx*Math.cos(t),py2=ky+ry*Math.sin(t);
        put(c*px2-s*py2+(x0+x)/2,s*px2+c*py2+(y0+y)/2);
      }
    }
    function rings(d){
      var tok=String(d||'').match(/[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g)
        ||[],out=[],r=null,x=0,y=0,cmd='',i=0,last=null;
      function put(a,b){
        if(!r){r={p:[[x,y]],o:1};out.push(r);}
        var z=r.p[r.p.length-1];
        if(Math.abs(z[0]-a)+Math.abs(z[1]-b)>1e-6) r.p.push([a,b]);
        x=a;y=b;
      }
      function bend(p){          /* a cubic, or a quadratic, from here */
        var q=[[x,y]].concat(p),n=q.length-1,x0=q[n][0],y0=q[n][1];
        for(var j=1;j<=36;j++){
          var t=j/36,v=q;
          for(var m=n;m>0;m--) v=v.slice(0,-1).map(function(a,h){
            return [a[0]+(v[h+1][0]-a[0])*t,a[1]+(v[h+1][1]-a[1])*t];});
          put(j===36?x0:v[0][0],j===36?y0:v[0][1]);
        }
      }
      while(i<tok.length){
        if(/[a-zA-Z]/.test(tok[i])) cmd=tok[i++];
        else if(!cmd){i++;continue;}
        var C=cmd.toUpperCase(),rel=cmd!==C;
        if(C==='Z'){
          if(r){
            r.o=0;x=r.p[0][0];y=r.p[0][1];
            var z=r.p[r.p.length-1];
            if(r.p.length>1&&Math.abs(z[0]-x)+Math.abs(z[1]-y)<1e-6)
              r.p.pop();
          }
          r=null;cmd='';last=null;continue;
        }
        var need={M:2,L:2,H:1,V:1,C:6,S:4,Q:4,T:2,A:7}[C];
        if(!need||i+need>tok.length) break;
        var v=tok.slice(i,i+need).map(Number),bx=rel?x:0,by=rel?y:0;
        i+=need;
        if(v.some(function(q){return !isFinite(q);})) break;
        if(C==='A'){
          arc(x,y,v[0],v[1],v[2],!!v[3],!!v[4],v[5]+bx,v[6]+by,put);
          last=null;continue;
        }
        if(C==='H'){put(v[0]+bx,y);last=null;continue;}
        if(C==='V'){put(x,v[0]+by);last=null;continue;}
        var p=[];
        for(var j=0;j<v.length;j+=2) p.push([v[j]+bx,v[j+1]+by]);
        if(C==='M'){r=null;x=p[0][0];y=p[0][1];cmd=rel?'l':'L';last=null;}
        else if(C==='L'){put(p[0][0],p[0][1]);last=null;}
        else {
          if(C==='S'||C==='T') p.unshift(last&&last[2]===(C==='S'?'C':'Q')
            ?[2*x-last[0],2*y-last[1]]:[x,y]);
          last=p[p.length-2].concat(C==='S'||C==='C'?'C':'Q');
          bend(p);
        }
      }
      return out.filter(function(q){return q.p.length>1;});
    }
    /* the outline of a CSS box, along the middle of its border: of as many
       points whether its corners are square, round, or all there is */
    function boxRing(w,h,rx,ry){
      var x=w/2,y=h/2,p=[];
      rx=Math.max(0,Math.min(rx,x));ry=Math.max(0,Math.min(ry,y));
      [[x-rx,-y+ry,-90],[x-rx,y-ry,0],[-x+rx,y-ry,90],[-x+rx,-y+ry,180]]
        .forEach(function(c){
          for(var i=0;i<=20;i++){
            var t=(c[2]+4.5*i)*Math.PI/180;
            p.push([c[0]+rx*Math.cos(t),c[1]+ry*Math.sin(t)]);
          }});
      return p;
    }

    /* ---- a drawing, read ---- */
    var FONT=['fontFamily','fontSize','fontStyle','fontWeight','fontVariant',
      'fontStretch','fontFeatureSettings','letterSpacing','textTransform',
      'textShadow','webkitTextStroke'];
    function pin(n){             /* a symbol, taken out of its line */
      n.removeAttribute('id');
      n.style.position='absolute';n.style.left='0';n.style.top='0';
      n.style.margin='0';n.style.transformOrigin='0 0';
      n.style.whiteSpace='pre';
      return n;
    }
    function inks(n,cs){
      FONT.forEach(function(k){n.style[k]=cs[k];});
      return n;
    }
    /* `E` as it stands in the layer at its own place, with nothing moving
       or turning it */
    function read(E){
      var turn=/rotate\((-?[\d.]+)deg\)/.exec(E.style.transform||'');
      var op=E.style.opacity===''?1:px(E.style.opacity);
      E.classList.remove('an-morphing');
      [].forEach.call(E.querySelectorAll('template,[data-morph]'),
        function(n){n.remove();});
      [['visibility','hidden'],['animation','none'],['transition','none'],
        ['transform','none'],['rotate','none'],['scale','none'],
        ['translate','none'],['margin','0'],['opacity','1']]
        .forEach(function(q){E.style.setProperty(q[0],q[1],'important');});
      layer.appendChild(E);
      var out;
      try{out=take(E,turn?+turn[1]:0,op);}
      finally{E.remove();}
      return out;
    }
    /* Wherever a box is laid out, the page draws it from one whole pixel to
       another, a line of words from a whole one down, and what is in a thing
       it turns or moves from a whole one. So the overlay begins on a whole
       pixel, near the middle of the object, and what is in it is put where
       it is drawn: what stays as it was does not stir when the change
       begins, or when it is over. */
    var dpr=W.devicePixelRatio||1;
    function whole(v,o,z){return (Math.round((o+v*z)*dpr)/dpr-o)/z;}
    /* a place is so many 64ths of a pixel, and a hair off that where the
       page is drawn larger or smaller */
    function fine(v){return Math.round(v*dpr*64)/dpr/64;}
    function take(E,turn,op){
      var lr=layer.getBoundingClientRect(),K=lr.width/(layer.offsetWidth||1);
      if(!(K>0)) throw new Error('not on a page');
      /* the layer, in what is drawn as one with it: the page, or the
         nearest thing with a transform */
      var up=layer,z=K,o=[lr.left,lr.top];
      while(up&&css(up).transform==='none') up=up.parentElement;
      var ur=up&&up.getBoundingClientRect(),uk=ur&&ur.width/up.offsetWidth;
      if(uk>0){z=K/uk;
        o=[fine((lr.left-ur.left)/uk),fine((lr.top-ur.top)/uk)];}
      function rect(r){return {x:fine((r.left-lr.left)/K),
        y:fine((r.top-lr.top)/K),w:fine(r.width/K),h:fine(r.height/K)};}
      var b=rect(E.getBoundingClientRect());
      var on=[whole(b.x,o[0],z),whole(b.y,o[1],z)];
      var at=turn?on:[b.x,b.y];
      var mid=turn?[at[0]+b.w/2,at[1]+b.h/2]
        :[whole(b.x+b.w/2,o[0],z),whole(b.y+b.h/2,o[1],z)];
      /* a place in it, from there; and a box */
      function own(r){
        r=rect(r);r.x+=at[0]-b.x-mid[0];r.y+=at[1]-b.y-mid[1];
        return r;}
      function dot(v,i){
        var c=turn?mid[i]-at[i]:mid[i];
        return whole(v+c,turn?0:o[i],z)-c;}
      function box(r,by){       /* `by`: so much more on each side */
        r=own(r);by=by||[0,0,0,0];
        var x=dot(r.x-by[3],0),y=dot(r.y-by[0],1);
        return {x:x,y:y,w:dot(r.x+r.w+by[1],0)-x,
          h:dot(r.y+r.h+by[2],1)-y};}
      /* a line of words that begins `by` under the top of `r`, and `to`
         under it in the copy */
      function line(r,by,to){
        r=own(r);r.y=dot(r.y+by,1)-to;
        return r;}
      function kid(sel){
        return [].filter.call(E.children,function(c){
          return c.matches(sel);})[0]||null;}
      var sv=kid('.an-shape-svg'),tx=kid('.an-tx');
      var e=box(E.getBoundingClientRect());
      if(sv){e.w=b.w;e.h=b.h;}   /* (a picture keeps its size) */
      var X={box:{x:mid[0],y:mid[1],l:e.x,t:e.y,w:e.w,h:e.h,r:turn},op:op,
        from:[mid[0]-at[0],mid[1]-at[1]],off:[on[0]-b.x,on[1]-b.y],
        parts:[],leaves:[],nodes:[],paints:[],rest:null,
        /* its outline's shadow, and its words' own */
        shade:null,word:tx?shade(tx.style.filter,1):null};
      outline(E,X,sv);
      /* a list's marks, a table, a picture, words on a curve: as one */
      var one=E.querySelector('.an-arcsvg,.an-shape-svg text')
        ||(tx&&tx.querySelector('li,table,img,pre,svg,video'));
      if(!one){
        [tx,kid('.an-eqno')].forEach(function(n,i){
          if(!n) return;
          /* (a number stands on a whole pixel before it is moved up) */
          var up=/^matrix\(1, 0, 0, 1, \S+, (\S+)\)$/.exec(css(n).transform);
          up=up?+up[1]:0;
          symbols(n,X,own,function(r,by,to){
            return line(r,by-up,to-up);},box);
          /* (the words' shadow is not an equation number's) */
          if(!i) X.words=X.leaves.length;});
        one=X.leaves.length>MANY;
      }
      if(one){
        X.leaves=[];X.nodes=[];X.word=null;
        X.rest=rest(E,b,X);
      }
      return X;
    }
    function rest(E,b,X){
      var n=E.cloneNode(true);
      n.removeAttribute('data-idx');n.classList.add('an-morph-rest');
      ['visibility','opacity','transform','rotate','scale','translate']
        .forEach(function(k){n.style.removeProperty(k);});
      var sv=n.querySelector('.an-shape-svg');
      if(sv&&!sv.querySelector('text')) sv.remove();
      if(X.parts.length){        /* its box is one of the outlines */
        n.style.background='none';n.style.borderColor='transparent';
        n.style.boxShadow='none';}
      n.style.left=-X.from[0]+'px';n.style.top=-X.from[1]+'px';
      n.style.width=b.w+'px';n.style.height=b.h+'px';
      n.style.minHeight='0';
      return n;
    }
    /* a shadow, as a filter has it: its blur is half a box shadow's */
    function shade(v,g){
      var m=/(-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px/.exec(v||''),
        c=/rgba?\([^)]*\)/.exec(v||'');
      return m&&c?{x:+m[1],y:+m[2],b:+m[3]*g,c:hue(c[0])}:null;
    }
    function outline(E,X,sv){
      var w=X.box.w,h=X.box.h,cx=X.box.l+w/2,cy=X.box.t+h/2,cs=css(E);
      var mx=E.classList.contains('an-flh')?-1:1,
        my=E.classList.contains('an-flv')?-1:1;
      if(sv){
        if(sv.querySelector('text')) return;
        var vb=(sv.getAttribute('viewBox')||'0 0 100 100').split(/[ ,]+/)
          .map(Number),sx=w/vb[2],sy=h/vb[3],ox=0,oy=0;
        if(sv.getAttribute('preserveAspectRatio')!=='none'){
          sx=sy=Math.min(sx,sy);ox=(w-sx*vb[2])/2;oy=(h-sy*vb[3])/2;}
        X.shade=shade(sv.style.filter,1);
        [].forEach.call(sv.querySelectorAll('path'),function(p){
          if(p.closest('defs')) return;
          var a=function(k){return p.getAttribute(k)||'';};
          var f=a('fill'),l=hue(a('stroke')),fo=a('fill-opacity');
          var r=rings(a('d'));
          r.forEach(function(q){q.p=q.p.map(function(t){
            return [((t[0]-vb[0])*sx+ox-w/2)*mx+cx,
              ((t[1]-vb[1])*sy+oy-h/2)*my+cy];});});
          if(!r.length) return;
          var c=hue(f);
          if(c&&fo!=='') c[3]*=+fo;
          var fancy=/^url/.test(f);
          X.paints.push(fancy?svgPaint(sv,vb,f,fo,mx,my):null);
          X.parts.push({r:r,f:c,l:l,sw:l?px(a('stroke-width')):0,
            j:[a('stroke-linejoin')||'miter',a('stroke-miterlimit')||4,
              a('stroke-linecap')||'butt'],
            dash:a('stroke-dasharray'),x:fancy?1:0});
        });
        return;
      }
      var bw=cs.borderTopStyle==='none'?0:px(cs.borderTopWidth);
      var line=bw?hue(cs.borderTopColor):null,fill=hue(cs.backgroundColor);
      var sw=line?bw:0;          /* (under a clear line is the fill) */
      var pic=cs.backgroundImage&&cs.backgroundImage!=='none';
      var dot=cs.borderTopStyle==='dotted'&&bw>3,
        gaps=/dashed|dotted/.test(cs.borderTopStyle);
      X.shade=shade(E.style.boxShadow,0.5);
      if(X.shade) X.shade.out=1;       /* it falls only outside the box */
      if(!line&&!fill&&!pic&&!X.shade) return;
      var rad=String(cs.borderTopLeftRadius).split(' ').map(function(v,i){
        return /%/.test(v)?px(v)/100*(i?h:w):px(v);});
      if(rad.length<2) rad[1]=rad[0];
      X.paints.push(pic?cssPaint(cs,bw):null);
      X.parts.push({r:[{o:0,p:boxRing(w-sw,h-sw,rad[0]-sw/2,rad[1]-sw/2)
          .map(function(q){return [q[0]+cx,q[1]+cy];})}],
        f:fill,l:line,sw:sw,e:line&&(gaps||line[3]<1)?sw/2:0,x:pic?1:0,
        /* a line thicker than its corners are round */
        j:[rad[0]>bw/4&&rad[0]<=bw/2?'round':'miter',8,dot?'round':'butt'],
        /* (as the browser spaces them) */
        dash:cs.borderTopStyle==='dashed'?(bw<3?bw*3+' '+bw*2:bw*2+' '+bw)
          :dot?'0 '+bw*2:cs.borderTopStyle==='dotted'?bw+' '+bw:''});
    }
    /* a fill that is not one colour, as a box of its own to cut the outline
       out of */
    function svgPaint(sv,vb,f,fo,mx,my){
      var n=sv.cloneNode(true),r=doc.createElementNS(NS,'rect');
      [].slice.call(n.childNodes).forEach(function(c){
        if(c.nodeName!=='defs') c.remove();});
      ['x','y','width','height'].forEach(function(k,i){
        r.setAttribute(k,vb[i]);});
      /* by a name of its own: the object's is hidden while this plays, and a
         pattern or a picture is hidden with what it is in */
      [].forEach.call(n.querySelectorAll('[id]'),function(q){q.id+='-m';});
      r.setAttribute('fill',f.replace(/(["']?\))$/,'-m$1'));
      if(fo!=='') r.setAttribute('fill-opacity',fo);
      n.appendChild(r);
      n.style.filter='none';
      n.style.transform='scale('+mx+','+my+')';
      return n;
    }
    function cssPaint(cs,bw){
      var n=doc.createElement('div');
      ['backgroundColor','backgroundImage','backgroundSize','backgroundRepeat',
        'backgroundPosition','backgroundOrigin'].forEach(function(k){
        n.style[k]=cs[k];});
      n.style.position='absolute';n.style.inset='0';
      n.style.border=bw+'px solid transparent';
      return n;
    }
    /* what is drawn in `host`, a symbol at a time, in reading order: `op`
       is how solid each is there */
    function symbols(host,X,own,line,box){
      /* what a line of words may begin with, and where that ends: an
         equation among them, or a word with the room it is given */
      var count=0,tops=[].map.call(host.querySelectorAll('mjx-math'),
        function(n){
          var r=own(n.getBoundingClientRect());return [r.y,r.y+r.h];});
      (function each(n){
        if(n.nodeType!==3){
          if(!/^(mjx-|script|style)/.test(n.localName||''))
            [].forEach.call(n.childNodes,each);
          return;
        }
        var g=doc.createRange(),lead=px(css(n.parentElement).lineHeight);
        g.selectNodeContents(n);
        [].forEach.call(g.getClientRects(),function(c){
          var r=own(c);
          if(r.w>0) tops.push([
            r.y-(lead?Math.floor((lead-r.h)/2):0),r.y+r.h]);});
      })(host);
      function put(t,c,r,n,col,op){
        if(X.leaves.length>MANY) return;
        X.leaves.push({t:t,c:c,x:r.x,y:r.y,w:r.w,h:r.h,col:col,op:op});
        X.nodes.push(n);
      }
      function words(n,op){
        var re=/\S+/g,m,p=n.parentElement,cs=null,under=[];
        while((m=re.exec(n.nodeValue))){
          var g=doc.createRange(),end=m.index+m[0].length,gap='';
          g.setStart(n,m.index);g.setEnd(n,end);
          var at=g.getBoundingClientRect(),r=own(at);
          if(!(r.w>0)) continue;
          if(!cs){
            cs=css(p);
            /* a line under or through it may be the whole object's */
            for(var q=p;q&&q!==layer;q=q.parentElement)
              css(q).textDecorationLine.split(' ').forEach(function(d){
                if(d!=='none'&&under.indexOf(d)<0) under.push(d);});
          }
          if(under.length&&end<n.nodeValue.length){  /* ...and goes on */
            g.setStart(n,end);g.setEnd(n,end+1);
            var s=own(g.getBoundingClientRect());
            if(s.w>0&&Math.abs(s.y-r.y)<1) gap=' ';
          }
          /* its line begins with the highest thing in it */
          var by=tops.reduce(function(y,c){
            return c[1]>r.y+r.h/2?Math.min(y,c[0]-r.y):y;},1e9);
          r=line(at,by,by);
          var e=pin(inks(doc.createElement('span'),cs));
          e.textContent=m[0]+gap;
          e.style.lineHeight=r.h+'px';
          if(under.length) e.style.textDecoration=under.join(' ');
          put('w:'+m[0],'w',r,e,hue(cs.color),op);
        }
      }
      /* a bullet, or a number: its paragraph again, with its words not
         shown. It stands where the words begin. */
      function mark(n,cs,op){
        var v=/list-item (-?\d+)/.exec(cs.counterSet||''),
          col=hue(W.getComputedStyle(n,'::marker').color);
        count=v?+v[1]:count+1;
        if(cs.listStyleType==='none'||!col) return;
        /* a bullet is a box, a number is text */
        var r=n.getBoundingClientRect(),back=cs.direction==='rtl',
          size=px(cs.fontSize),lh=px(cs.lineHeight)/size,
          e=pin(inks(n.cloneNode(false),cs)),s=doc.createElement('span');
        r=/^(disc|circle|square)$/.test(cs.listStyleType)?box(r):line(r,0,0);
        [].forEach.call(n.childNodes,function(c){
          s.appendChild(c.cloneNode(true));});
        s.style.visibility='hidden';
        e.appendChild(s);
        ['whiteSpace','textAlign','textIndent','direction',
          'listStyleType','listStylePosition'].forEach(function(k){
          e.style[k]=cs[k];});
        /* (in proportion: a mark of another size has a line of its own) */
        e.style.lineHeight=lh>0?lh:'normal';
        e.style.boxSizing='border-box';e.style.width=r.w+'px';
        e.style.background='none';
        e.style.setProperty('counter-set','list-item '+count);
        e.style.setProperty('--an-lc','currentColor');
        if(back){r.x+=r.w;e.style.left=-r.w+'px';
          e.style.transformOrigin='100% 0';}
        r.w=0;r.h=size;
        put('m:'+cs.listStyleType+(/^(disc|circle|square|["'])/
          .test(cs.listStyleType)?'':count),'m',r,e,col,op);
      }
      function glyph(n,op){
        var c=n.getAttribute('class')||'',m=/mjx-c([0-9A-F]+)/.exec(c);
        var u=m?parseInt(m[1],16):0,cs=css(n);
        /* the same sign made taller is the same sign */
        var face=c.replace(/mjx-c[0-9A-F]+/,'').split(/\s+/)
          .filter(function(q){return q&&!/^TEX-(S\d|LO|SO|MAIN)$/.test(q);})
          .sort().join(' ');
        var kind=u>47&&u<58||u>=0x1D7CE&&u<=0x1D7FF?'n'
          :u>64&&u<91||u>96&&u<123||u>=0x1D400||u>=0x370&&u<=0x3FF
            ||u===0x210E||u===0x2202||u===0x221E?'a'
          :u>59&&u<63||u>=0x2190&&u<=0x21FF||u>=0x2208&&u<=0x220D
            ||u===0x221D||u>=0x223C&&u<=0x228B||u>=0x27F5&&u<=0x27FC?'r':'o';
        var e=pin(inks(n.cloneNode(true),cs));
        e.style.lineHeight=cs.lineHeight;
        /* (its letter is in its ::before, under a padding) */
        var pad=px(W.getComputedStyle(n,'::before').paddingTop);
        put('g:'+(m?m[1]:c)+' '+face,kind,line(n.getBoundingClientRect(),pad,
          Math.round(pad*dpr)/dpr),e,hue(cs.color),op);
      }
      /* a tall bracket, a wide brace: as one. `e`, a copy of `n`, stands in
         a box that comes to rest on a whole pixel, as far from its corner
         (`_in`) as it is on the page, so that all there is in it is drawn as
         it is there. */
      function block(n,t,op,e){
        var cs=css(n),b=n.getBoundingClientRect(),r=own(b),q=box(b),
          s=pin(doc.createElement('span'));
        e=pin(inks(e||n.cloneNode(true),cs));
        e.style.lineHeight=cs.lineHeight;e.style.boxSizing='border-box';
        e.style.width=r.w+'px';e.style.height=r.h+'px';
        e.style.left=r.x-q.x+'px';e.style.top=r.y-q.y+'px';
        s.appendChild(e);s._in=[r.x-q.x,r.y-q.y];
        put(t,'o',r,s,hue(cs.color),op);
      }
      /* what is drawn round or through something: a strike, an arrow, a
         ring. The box it is in, without what is in that. */
      function round(n,op){
        var e=n.cloneNode(true),names=[];
        [].slice.call(e.children).forEach(function(c){
          if(c.localName==='mjx-box') c.remove();
          else names.push(c.localName);});
        if(names.length) block(n,'e:'+names.join(' '),op,e);
      }
      /* a thing's own box: a fraction's bar, a root's, a frame; and what is
         behind words, a box for each line of them */
      function rule(n,cs,op){
        var sides=[],col=null,bg=hue(cs.backgroundColor),
          /* (cells that share their lines have them on their edges) */
          by=['Top','Right','Bottom','Left'].map(function(s){
            var w=px(cs['border'+s+'Width']),st=cs['border'+s+'Style'];
            if(!w||st==='none'||st==='hidden') return 0;
            col=col||hue(cs['border'+s+'Color']);
            sides.push(['border'+s,w+'px '+st+' currentColor']);
            return cs.display==='table-cell'&&cs.borderCollapse==='collapse'
              ?w/2:0;
          });
        /* (a highlight with a style, 20d, is a picture, not a colour) */
        var fx=n.classList.contains('hl-fx')&&n.getAttribute('data-hs');
        if(fx) bg=hue(cs.color);
        if(!col&&!bg) return;
        /* (its first line next to its first word) */
        [].slice.call(n.getClientRects()).reverse().forEach(function(c){
          var r=box(c,by),e=pin(doc.createElement('span'));
          if(!(r.w>0)) return;
          if(fx){
            e.style.display='block';e.style.fontSize=cs.fontSize;
            e.style.width=r.w+'px';e.style.height=r.h+'px';
            ['borderImage','backgroundImage','backgroundSize',
              'backgroundRepeat'].forEach(function(k){
              e.style[k]=n.style[k];});
            put('l:'+fx,'b',r,e,bg,op);
            return;
          }
          e.style.boxSizing='border-box';e.style.display='block';
          e.style.width=r.w+'px';e.style.height=r.h+'px';
          e.style.borderRadius=cs.borderRadius;
          if(col) sides.forEach(function(q){e.style[q[0]]=q[1];});
          if(bg) e.style.background=col?rgba(bg):'currentColor';
          put('l:'+n.localName,bg?'b':'l',r,e,col||bg,op);
        });
      }
      function walk(n,op){
        if(n.nodeType===3){words(n,op);return;}
        if(n.nodeType!==1) return;
        var t=n.localName;
        if(t==='mjx-assistive-mml'||t==='mjx-mphantom'||t==='script'
           ||t==='style') return;
        if(t==='mjx-c'){glyph(n,op);return;}
        if(t.indexOf('mjx-stretchy')===0){   /* (put together of pieces) */
          var g=/mjx-c([0-9A-F]+)/.exec(n.getAttribute('class')||'');
          block(n,'g:'+(g?g[1]:t)+' ',op);return;}
        if(t.indexOf('mjx-')===0
           &&(n.querySelector(':scope>svg')||t==='mjx-utext')){
          block(n,'b:'+t+n.textContent,op);return;}
        var cs=css(n);
        op*=+cs.opacity;
        if(cs.display==='list-item') mark(n,cs,op);
        rule(n,cs,op);
        if(t==='mjx-menclose'){
          walk(n.querySelector('mjx-box'),op);round(n,op);return;}
        [].forEach.call(n.childNodes,function(c){walk(c,op);});
      }
      walk(host,1);
    }

    /* ---- played ---- */
    var T=doc.createElement('div'),was=el.style.opacity,seg=-1,over=false;
    var live=null,read1=[],home=null;
    T.className='an-morph';T.setAttribute('data-morph','1');
    T.setAttribute('aria-hidden','true');
    function self(){
      var e=el.cloneNode(true);
      e.style.opacity=was;
      return read(e);
    }
    function drawing(i){
      if(read1[i]) return read1[i];
      if(i===olds.length) return (read1[i]=self());
      var o=typeof olds[i]==='function'?olds[i]():olds[i];
      if(!o) throw new Error('not drawn');
      return (read1[i]=read(doc.importNode(o,true)));
    }
    function pane(host,node){
      var n=doc.createElement('div');
      n.style.cssText='position:absolute;left:0;top:0';
      if(node) n.appendChild(node);
      host.appendChild(n);
      return n;
    }
    function says(n,at){
      Object.keys(at).forEach(function(k){n.setAttribute(k,at[k]);});
      return n;
    }
    function bit(host,name,at){  /* a piece of a drawing */
      return host.appendChild(says(doc.createElementNS(NS,name),at||{}));}
    function drawn(host){        /* an outline: {sv, p} */
      var sv=bit(host,'svg',{width:1,height:1});
      sv.style.cssText='position:absolute;left:0;top:0;overflow:visible';
      return {sv:sv,p:bit(sv,'path')};
    }
    /* a box's shadow: the outline again, blurred, with the box cut out of
       it */
    function cast(host){
      var o=drawn(host),id='an-morph-'+(W._anMorphs=(W._anMorphs|0)+1),
        m=bit(o.sv,'mask',{id:id,maskUnits:'userSpaceOnUse'}),
        f=bit(o.sv,'filter',{id:id+'-b',filterUnits:'userSpaceOnUse',
          'color-interpolation-filters':'sRGB'});
      o.all=[m,f,bit(m,'rect',{fill:'#fff'})];
      o.cut=bit(m,'path',{stroke:'#000'});
      o.blur=bit(f,'feGaussianBlur');o.id=id;
      bit(o.sv,'g',{mask:'url(#'+id+')'}).appendChild(o.p);
      return o;
    }
    function ready(i){
      var A=drawing(i),B=drawing(i+1);
      read1[i]=null;
      T.textContent='';
      var M=TWEEN(A,B,(i?1:0)+(i+2<=olds.length?2:0)),L={M:M,rest:[]};
      var many=M.parts.some(function(q){
        return (q.a<0?0:A.parts[q.a].r.length)>1
          ||(q.b<0?0:B.parts[q.b].r.length)>1;});
      /* All of the outlines cast one shadow, and so do all of the words. */
      L.shade=[A.shade,B.shade];L.word=[A.word,B.word];
      L.out=L.shade.map(function(q){return q&&q.out?cast(T):null;});
      L.g=pane(T);
      L.parts=M.parts.map(function(q){
        var n=pane(L.g),pa=q.a<0?null:A.paints[q.a],
          pb=q.b<0?null:B.paints[q.b];
        var xa=pa&&pane(n,pa),xb=pb&&pane(n,pb),o=drawn(n);
        o.f=o.sv.insertBefore(o.p.cloneNode(),o.p);   /* the fill, below */
        o.p.setAttribute('fill','none');
        if(xa&&xb){                /* (and two pictures add up) */
          n.style.isolation='isolate';
          xb.style.mixBlendMode='plus-lighter';}
        o.n=n;o.at=q.at;o.xa=xa;o.xb=xb;
        return o;
      });
      L.parts.concat(L.out).forEach(function(o){
        [o&&o.p,o&&o.f,o&&o.cut].forEach(function(n){
          if(n) n.setAttribute('fill-rule',many?'evenodd':'nonzero');});});
      [A,B].forEach(function(X,s){
        if(!X.rest) return;
        T.appendChild(X.rest);L.rest.push([X.rest,s]);});
      L.w=pane(T);
      L.leaves=M.leaves.map(function(q){
        var X=q.s?B:A;
        return {n:X.nodes[q.i],at:q.at,was:{},b:X.leaves[q.i].c==='b',
          w:q.i<X.words};
      });
      /* what is behind the words first */
      [true,false].forEach(function(b){L.leaves.forEach(function(q){
        if(q.b===b) (q.w?L.w:T).appendChild(q.n);});});
      live=L;
    }
    function d(list,ox,oy){
      return list.map(function(r){
        return 'M'+r.p.map(function(q){
          return (q[0]+ox).toFixed(2)+' '+(q[1]+oy).toFixed(2);}).join('L')
          +(r.o?'':'Z');}).join('');
    }
    /* the outlines `list` with the first, which goes round the others, `by`
       further out, its corners as a line's are that joins them so (none
       sharper than a box's) */
    function grown(list,by,join){
      if(!(by>0)) return list;
      var out=[],p=list[0].p.filter(function(q,i,l){
          var o=l[i?i-1:l.length-1];
          return Math.abs(q[0]-o[0])+Math.abs(q[1]-o[1])>1e-6;}),n=p.length;
      function next(i){return p[(i+1)%n];}
      if(p.reduce(function(s,q,i){
        return s+q[0]*next(i)[1]-next(i)[0]*q[1];},0)<0) by=-by;
      /* the way out of each side, as an angle */
      var way=p.map(function(q,i){
        return Math.atan2(q[0]-next(i)[0],next(i)[1]-q[1]);});
      p.forEach(function(q,i){
        var a=way[i?i-1:n-1],t=way[i]-a;
        t-=Math.round(t/Math.PI/2)*Math.PI*2;
        var m=join==='round'?Math.ceil(Math.abs(t)/.2):0,
          f=m?by:by/Math.max(.7,Math.cos(t/2));
        for(var j=0;j<=m;j++){
          var g=a+(m?t*j/m:t/2);
          out.push([q[0]+Math.cos(g)*f,q[1]+Math.sin(g)*f]);
        }
      });
      return [{o:0,p:out}].concat(list.slice(1));
    }
    function joins(p,j){
      ['join','miterlimit','cap'].forEach(function(n,i){
        if(j[i]) p.setAttribute(i===1?'stroke-'+n:'stroke-line'+n,j[i]);});
    }
    function set(it,k,v){
      if(it.was[k]===v) return;
      it.was[k]=v;it.n.style[k]=v;
    }
    /* the middle of `el` is where it rests; the overlay is put from there,
       in the turned page `el` is */
    function stand(b){
      if(!home){
        var e=read1[olds.length]||(read1[olds.length]=self()),cs=css(el);
        /* one that nothing turns or moves may begin between two pixels */
        var off=['transform','translate','rotate','scale'].every(function(q){
          return !cs[q]||cs[q]==='none';})?e.off:[0,0];
        T.style.left=off[0]+'px';T.style.top=off[1]+'px';
        home={x:e.box.x,y:e.box.y,r:e.box.r,
          l:e.from[0]-px(cs.borderLeftWidth)-off[0],
          t:e.from[1]-px(cs.borderTopWidth)-off[1]};
      }
      var f=-home.r*Math.PI/180,x=b.x-home.x,y=b.y-home.y;
      T.style.transform='translate('
        +(home.l+x*Math.cos(f)-y*Math.sin(f)).toFixed(6)+'px,'
        +(home.t+x*Math.sin(f)+y*Math.cos(f)).toFixed(6)+'px) rotate('
        +(b.r-home.r).toFixed(3)+'deg)';
    }
    /* the shadows of the two: one goes as the other comes, and one they both
       have stays */
    function shades(two,k){
      var same=JSON.stringify(two[0])===JSON.stringify(two[1]);
      return two.map(function(q,s){
        var f=same?s:s?k:1-k;
        return q&&q.c&&f>0?{x:q.x,y:q.y,b:q.b,
          c:[q.c[0],q.c[1],q.c[2],q.c[3]*f]}:null;
      });
    }
    function drop(list){
      return list.map(function(q){return q?'drop-shadow('+q.x+'px '+q.y+'px '
        +q.b+'px '+rgba(q.c)+')':'';}).join(' ').trim()||'none';}
    /* `u`, the shadow of the outlines `all`, whose widest line is `wide` */
    function throws(o,u,all,wide){
      o.sv.style.display=u?'':'none';
      if(!u) return;
      var way=d(all,0,0),c=rgba([u.c[0],u.c[1],u.c[2],1]),r=[1e9,1e9,-1e9,-1e9],
        /* (as far as it is seen: a sharp corner is 4 lines long at most) */
        by=Math.abs(u.x)+Math.abs(u.y)+u.b*3+wide.sw*4+2;
      all.forEach(function(g){g.p.forEach(function(q){
        r=[Math.min(r[0],q[0]),Math.min(r[1],q[1]),
          Math.max(r[2],q[0]),Math.max(r[3],q[1])];});});
      o.all.forEach(function(n){says(n,{x:r[0]-by,y:r[1]-by,
        width:r[2]-r[0]+by*2,height:r[3]-r[1]+by*2});});
      [o.cut,o.p].forEach(function(n){
        joins(says(n,{d:way,'stroke-width':wide.sw}),wide.j);});
      says(o.p,{transform:'translate('+u.x+' '+u.y+')',fill:c,stroke:c,
        opacity:u.c[3],filter:u.b?'url(#'+o.id+'-b)':'none'});
      o.blur.setAttribute('stdDeviation',u.b);
    }
    function paint(p){
      var k=live.M.ease(p),b=live.M.box(k),sh=shades(live.shade,k),all=[],
        wide={sw:0,j:[]};
      stand(b);
      el.style.opacity=+live.M.op(k).toFixed(3);
      live.g.style.filter=drop(sh.map(function(q,s){
        return live.out[s]?null:q;}));
      live.w.style.filter=drop(shades(live.word,k));
      live.parts.forEach(function(q){
        var o=q.at(k,p),face=grown(o.r,o.e,o.j[0]);
        all=all.concat(o.r);
        if(o.l&&o.sw>wide.sw) wide=o;
        q.f.setAttribute('d',d(face,0,0));
        q.f.setAttribute('fill',o.f?rgba(o.f):'none');
        q.p.setAttribute('d',d(o.r,0,0));
        q.p.setAttribute('stroke',o.l&&o.sw>0?rgba(o.l):'none');
        q.p.setAttribute('stroke-width',+o.sw.toFixed(3));
        if(o.dash) q.p.setAttribute('stroke-dasharray',o.dash);
        else q.p.removeAttribute('stroke-dasharray');
        joins(q.p,o.j);
        q.n.style.opacity=o.op;
        [[q.xa,o.xa],[q.xb,o.xb]].forEach(function(x){
          if(!x[0]) return;
          var n=x[0].style;
          n.left=b.l+'px';n.top=b.t+'px';
          n.width=b.w+'px';n.height=b.h+'px';
          n.opacity=x[1];
          n.clipPath='path(evenodd,"'+d(face,-b.l,-b.t)+'")';
        });
      });
      live.out.forEach(function(q,s){if(q) throws(q,sh[s],all,wide);});
      live.rest.forEach(function(q){
        q[0].style.opacity=q[1]?Math.max(0,p*2-1):Math.max(0,1-p*2);});
      live.leaves.forEach(function(q){
        var o=q.at(k,p),f=q.n._in||[0,0];
        /* (a place is a 64th of a pixel, or some of them) */
        set(q,'transform','translate('+(o.x-f[0]*o.sx).toFixed(6)+'px,'
          +(o.y-f[1]*o.sy).toFixed(6)+'px) scale('+o.sx.toFixed(4)+','
          +o.sy.toFixed(4)+')');
        set(q,'opacity',String(+o.op.toFixed(3)));
        if(o.col) set(q,'color',rgba(o.col));
        if(o.w!=null){set(q,'width',o.w.toFixed(2)+'px');
          set(q,'height',o.h.toFixed(2)+'px');}
      });
      /* where it is, for an arrow tied to it (mopRect), and when it began,
         for a mark on it (mkGo) */
      el._morph={x:b.x+b.l,y:b.y+b.t,w:b.w,h:b.h,t0:t0};
    }
    function end(){
      if(over) return;
      over=true;
      el.classList.remove('an-morphing');
      el.style.opacity=was;
      el._morph=null;
      if(T.parentNode) T.parentNode.removeChild(T);
    }
    var t0=W.performance.now()-(at||0);
    function frame(){
      if(over) return false;
      var t=W.performance.now()-t0,i=0;
      while(i<ms.length&&t>=ms[i]){t-=ms[i];i++;}
      if(i>=ms.length){end();return false;}
      if(i!==seg){seg=i;ready(i);}
      paint(Math.max(0,t)/ms[i]);
      return true;
    }
    function go(){
      if(!T.isConnected){end();return;}
      if(frame()) W.requestAnimationFrame(go);
    }
    try{
      if(!frame()) return {end:end};
    }catch(e){end();throw e;}
    el.classList.add('an-morphing');
    el.appendChild(T);
    W.requestAnimationFrame(go);
    /* a window nobody is looking at draws no frames, and has to come to the
       end all the same */
    W.setTimeout(end,ms.reduce(function(a,b){return a+b;},0)-(at||0)+200);
    return {end:end};
  }
